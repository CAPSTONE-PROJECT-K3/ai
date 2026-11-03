"""Chunking teks dokumen menjadi segmen kontekstual dengan batas token.

Chunk baru dimulai saat bertemu heading (bab/sub-bab bernomor atau baris kapital pendek) supaya satu
chunk sebisa mungkin berisi satu topik. Baris tabel (`a | b | c`) tidak pernah dipotong di tengah.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

from app.common.extract import PageText

DEFAULT_MAX_TOKENS = 350
DEFAULT_OVERLAP_TOKENS = 40

_NUMBERED_HEADING = re.compile(r"^(bab\s+[ivx\d]+|\d+(\.\d+){0,3}\.?|[ivx]+\.|[a-h]\.)\s+\S", re.IGNORECASE)


@dataclass
class Chunk:
    chunk_id: str
    document_id: str
    page_start: int
    page_end: int
    text: str
    tokens: int


def estimate_tokens(text: str) -> int:
    # Teks Bahasa Indonesia rata-rata ~3 karakter per token pada tokenizer BPE; dibuat konservatif.
    return max(1, math.ceil(len(text) / 3))


def is_heading(line: str) -> bool:
    if not line or len(line) > 90 or " | " in line:
        return False
    if _NUMBERED_HEADING.match(line) and len(line.split()) <= 12:
        return True
    letters = [char for char in line if char.isalpha()]
    return len(letters) >= 4 and sum(char.isupper() for char in letters) / len(letters) > 0.8


def _split_long_line(line: str, max_tokens: int) -> list[str]:
    limit = max_tokens * 3
    if len(line) <= limit:
        return [line]
    parts, current = [], ""
    for word in line.split(" "):
        if current and len(current) + len(word) + 1 > limit:
            parts.append(current)
            current = word
        else:
            current = f"{current} {word}".strip()
    if current:
        parts.append(current)
    return parts


def chunk_document(
    document_id: str,
    pages: list[PageText],
    max_tokens: int = DEFAULT_MAX_TOKENS,
    overlap_tokens: int = DEFAULT_OVERLAP_TOKENS,
) -> list[Chunk]:
    lines: list[tuple[int, str]] = []
    for page in pages:
        for raw in page.text.split("\n"):
            for part in _split_long_line(raw.strip(), max_tokens):
                lines.append((page.number, part))

    chunks: list[Chunk] = []
    current: list[tuple[int, str]] = []
    current_tokens = 0
    fresh_lines = 0

    def flush(carry_overlap: bool) -> None:
        nonlocal current, current_tokens, fresh_lines
        fresh_lines = 0
        body = [item for item in current if item[1]]
        if body:
            text = "\n".join(line for _, line in body)
            chunks.append(
                Chunk(
                    chunk_id=f"{document_id}-c{len(chunks) + 1:03d}",
                    document_id=document_id,
                    page_start=body[0][0],
                    page_end=body[-1][0],
                    text=text,
                    tokens=estimate_tokens(text),
                )
            )

        carried: list[tuple[int, str]] = []
        if carry_overlap and body:
            budget = overlap_tokens
            for item in reversed(body):
                cost = estimate_tokens(item[1])
                if cost > budget:
                    break
                carried.insert(0, item)
                budget -= cost
        current = carried
        current_tokens = sum(estimate_tokens(line) for _, line in carried)

    for page_number, line in lines:
        if not line:
            current.append((page_number, line))
            continue

        cost = estimate_tokens(line)
        heading = is_heading(line)

        if heading and fresh_lines == 0:
            # Overlap dari chunk sebelumnya milik topik lama; heading memulai topik baru.
            current, current_tokens = [], 0
        elif heading and current_tokens > max_tokens * 0.3:
            flush(carry_overlap=False)
        elif current_tokens + cost > max_tokens and current_tokens > 0:
            flush(carry_overlap=True)

        current.append((page_number, line))
        current_tokens += cost
        fresh_lines += 1

    flush(carry_overlap=False)
    return chunks
