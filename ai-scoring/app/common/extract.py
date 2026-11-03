"""Ekstraksi teks PDF dan pembersihan teks untuk dokumen K3LL.

Engine bawaan `pymupdf_tables` merender tabel (JSA hampir selalu berbentuk tabel) sebagai baris
`sel | sel | sel` supaya isi satu baris langkah kerja tetap berdampingan, lalu teks di luar tabel
disisipkan menurut posisi vertikalnya.
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import fitz  # PyMuPDF

ENGINES = ("pymupdf", "pymupdf_tables", "pdfplumber")
DEFAULT_ENGINE = "pymupdf_tables"

# Halaman dengan karakter di bawah batas ini dianggap tidak punya lapisan teks.
MIN_CHARS_PER_PAGE = 30
SCANNED_EMPTY_PAGE_RATIO = 0.5


@dataclass
class PageText:
    number: int
    text: str


@dataclass
class ExtractedDocument:
    engine: str
    pages: list[PageText]
    page_count: int
    table_count: int = 0
    warnings: list[str] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "\n\n".join(
            f"=== Halaman {page.number} ===\n{page.text}" for page in self.pages if page.text
        )

    @property
    def char_count(self) -> int:
        return sum(len(page.text) for page in self.pages)

    @property
    def empty_pages(self) -> list[int]:
        return [page.number for page in self.pages if len(page.text) < MIN_CHARS_PER_PAGE]

    @property
    def is_scanned(self) -> bool:
        if self.page_count == 0:
            return True
        return len(self.empty_pages) / self.page_count > SCANNED_EMPTY_PAGE_RATIO


class ExtractionError(Exception):
    pass


def extract_pdf(source: str | Path | bytes, engine: str = DEFAULT_ENGINE) -> ExtractedDocument:
    if engine not in ENGINES:
        raise ValueError(f"Engine tidak dikenal: {engine}")

    try:
        if engine == "pdfplumber":
            pages, tables = _extract_pdfplumber(source)
        else:
            pages, tables = _extract_pymupdf(source, with_tables=engine == "pymupdf_tables")
    except ExtractionError:
        raise
    except Exception as exc:  # berkas rusak, terenkripsi, bukan PDF
        raise ExtractionError(f"PDF tidak dapat dibaca: {exc}") from exc

    document = ExtractedDocument(
        engine=engine,
        pages=clean_pages(pages),
        page_count=len(pages),
        table_count=tables,
    )

    if document.is_scanned:
        document.warnings.append(
            "Sebagian besar halaman tidak memiliki lapisan teks (kemungkinan hasil scan); OCR belum didukung."
        )
    elif document.empty_pages:
        document.warnings.append(
            "Halaman tanpa teks: " + ", ".join(str(n) for n in document.empty_pages)
        )

    return document


def _open_pymupdf(source: str | Path | bytes) -> fitz.Document:
    if isinstance(source, bytes):
        return fitz.open(stream=source, filetype="pdf")
    return fitz.open(str(source))


def _extract_pymupdf(source: str | Path | bytes, with_tables: bool) -> tuple[list[PageText], int]:
    pages: list[PageText] = []
    table_count = 0

    with _open_pymupdf(source) as doc:
        if doc.needs_pass:
            raise ExtractionError("PDF terkunci kata sandi")

        for index, page in enumerate(doc, start=1):
            if not with_tables:
                pages.append(PageText(index, page.get_text("text", sort=True)))
                continue

            try:
                tables = page.find_tables().tables
            except Exception:
                tables = []

            table_count += len(tables)
            table_rects = [fitz.Rect(table.bbox) for table in tables]
            items: list[tuple[float, str]] = []

            for table in tables:
                rows = table.extract()
                rendered = [_render_row(row) for row in rows]
                rendered = [row for row in rendered if row]
                if rendered:
                    items.append((table.bbox[1], "\n".join(rendered)))

            for block in page.get_text("blocks", sort=True):
                x0, y0, x1, y1, text, _, block_type = block[:7]
                if block_type != 0 or not text.strip():
                    continue
                rect = fitz.Rect(x0, y0, x1, y1)
                if any(_mostly_inside(rect, table_rect) for table_rect in table_rects):
                    continue
                items.append((y0, text.strip()))

            items.sort(key=lambda item: item[0])
            pages.append(PageText(index, "\n".join(text for _, text in items)))

    return pages, table_count


def _extract_pdfplumber(source: str | Path | bytes) -> tuple[list[PageText], int]:
    import io

    import pdfplumber

    stream = io.BytesIO(source) if isinstance(source, bytes) else str(source)
    pages: list[PageText] = []
    table_count = 0

    with pdfplumber.open(stream) as pdf:
        for index, page in enumerate(pdf.pages, start=1):
            table_count += len(page.find_tables())
            pages.append(PageText(index, page.extract_text() or ""))

    return pages, table_count


def _render_row(row: list[str | None]) -> str:
    cells = [re.sub(r"\s+", " ", cell).strip() for cell in row if cell]
    cells = [cell for cell in cells if cell]
    return " | ".join(cells)


def _mostly_inside(inner: fitz.Rect, outer: fitz.Rect) -> bool:
    area = inner.get_area()
    if area == 0:
        return outer.contains(inner.tl)
    return (inner & outer).get_area() / area > 0.6


_PAGE_NUMBER_LINE = re.compile(
    r"^(hal(aman)?\.?|page|pg\.?)?\s*\d{1,4}(\s*(dari|of|/)\s*\d{1,4})?$", re.IGNORECASE
)
_HYPHEN_BREAK = re.compile(r"(?<=[a-z])-\n(?=[a-z])")
_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")


def clean_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = text.replace(" ", " ").replace("\t", " ")
    text = _CONTROL_CHARS.sub("", text)
    text = _HYPHEN_BREAK.sub("", text)

    lines = []
    for line in text.split("\n"):
        line = re.sub(r" {2,}", " ", line).strip()
        if _PAGE_NUMBER_LINE.match(line):
            continue
        lines.append(line)

    text = "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _line_signature(line: str) -> str:
    return re.sub(r"\d+", "#", line.lower()).strip()


def clean_pages(pages: list[PageText]) -> list[PageText]:
    """Bersihkan tiap halaman lalu buang header/footer berulang.

    Baris pendek yang muncul di lebih dari separuh halaman dianggap header/footer. Kemunculan
    pertamanya tetap disimpan karena header tabel JSA ("Langkah Kerja | Bahaya | ...") ikut terdeteksi
    sebagai baris berulang dan masih berguna sebagai konteks.
    """
    cleaned = [PageText(page.number, clean_text(page.text)) for page in pages]
    if len(cleaned) < 3:
        return cleaned

    counts: Counter[str] = Counter()
    for page in cleaned:
        signatures = {_line_signature(line) for line in page.text.split("\n") if 0 < len(line) <= 120}
        counts.update(signatures)

    threshold = len(cleaned) / 2
    repeated = {signature for signature, count in counts.items() if count > threshold}
    if not repeated:
        return cleaned

    seen: set[str] = set()
    result = []
    for page in cleaned:
        kept = []
        for line in page.text.split("\n"):
            signature = _line_signature(line)
            if signature in repeated:
                if signature in seen:
                    continue
                seen.add(signature)
            kept.append(line)
        result.append(PageText(page.number, "\n".join(kept).strip()))
    return result
