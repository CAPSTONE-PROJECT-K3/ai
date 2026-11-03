"""Chunk matching: memetakan chunk ke kriteria dan memilih konteks yang muat di anggaran token.

Pencocokan bersifat leksikal (kata kunci rubrik + kata dari nama/deskripsi kriteria), deterministik, dan
tanpa model embedding. Dokumen yang muat di anggaran dikirim utuh; dokumen panjang dipangkas dengan
mengambil chunk terbaik per kriteria secara bergiliran.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

from app.common.chunk import Chunk
from app.scoring.rubric import Criterion

_STOPWORDS = {
    "yang", "dan", "atau", "dengan", "untuk", "dari", "pada", "dalam", "secara", "serta", "tiap", "setiap",
    "sesuai", "bila", "relevan", "misalnya", "tidak", "ada", "the", "and", "for",
}
TOP_HINTS_PER_CRITERION = 3


@dataclass
class ContextSelection:
    chunks: list[Chunk]
    hints: dict[int, list[str]]
    total_tokens: int
    selected_tokens: int

    @property
    def coverage(self) -> float:
        return 1.0 if self.total_tokens == 0 else round(self.selected_tokens / self.total_tokens, 4)

    @property
    def truncated(self) -> bool:
        return self.selected_tokens < self.total_tokens


def criterion_keywords(criterion: Criterion) -> list[str]:
    words = re.findall(r"[a-zA-Z0-9]{4,}", f"{criterion.name} {criterion.description}".lower())
    derived = [word for word in words if word not in _STOPWORDS]
    return list(dict.fromkeys([*criterion.keywords, *derived]))


def relevance(chunk: Chunk, keywords: list[str]) -> float:
    text = chunk.text.lower()
    hits = sum(min(text.count(keyword), 3) for keyword in keywords)
    if hits == 0:
        return 0.0
    return hits / math.sqrt(max(chunk.tokens, 1))


def rank_chunks(chunks: list[Chunk], criteria: list[Criterion]) -> dict[int, list[tuple[Chunk, float]]]:
    ranking = {}
    for criterion in criteria:
        keywords = criterion_keywords(criterion)
        scored = [(chunk, relevance(chunk, keywords)) for chunk in chunks]
        ranking[criterion.criterion_id] = sorted(
            [item for item in scored if item[1] > 0], key=lambda item: item[1], reverse=True
        )
    return ranking


def select_context(chunks: list[Chunk], criteria: list[Criterion], max_tokens: int) -> ContextSelection:
    ranking = rank_chunks(chunks, criteria)
    hints = {
        criterion_id: [chunk.chunk_id for chunk, _ in ranked[:TOP_HINTS_PER_CRITERION]]
        for criterion_id, ranked in ranking.items()
    }
    total = sum(chunk.tokens for chunk in chunks)

    if total <= max_tokens:
        return ContextSelection(chunks=list(chunks), hints=hints, total_tokens=total, selected_tokens=total)

    selected: dict[str, Chunk] = {}
    used = 0

    def take(chunk: Chunk) -> bool:
        nonlocal used
        if chunk.chunk_id in selected:
            return True
        if used + chunk.tokens > max_tokens:
            return False
        selected[chunk.chunk_id] = chunk
        used += chunk.tokens
        return True

    # Chunk pertama tiap dokumen biasanya berisi judul, identitas pekerjaan, dan nomor dokumen.
    for document_id in dict.fromkeys(chunk.document_id for chunk in chunks):
        take(next(chunk for chunk in chunks if chunk.document_id == document_id))

    queues = {criterion_id: [chunk for chunk, _ in ranked] for criterion_id, ranked in ranking.items()}
    progress = True
    while progress:
        progress = False
        for queue in queues.values():
            while queue:
                chunk = queue.pop(0)
                if chunk.chunk_id in selected:
                    continue
                if take(chunk):
                    progress = True
                break

    ordered = [chunk for chunk in chunks if chunk.chunk_id in selected]
    return ContextSelection(chunks=ordered, hints=hints, total_tokens=total, selected_tokens=used)
