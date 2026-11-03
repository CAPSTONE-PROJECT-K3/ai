from pathlib import Path

import pytest

from app.common.chunk import chunk_document, estimate_tokens, is_heading
from app.common.extract import ExtractionError, PageText, clean_pages, clean_text, extract_pdf
from tests.helpers import make_pdf

DATASET = Path(__file__).resolve().parents[2] / "dataset"


def test_clean_text_removes_page_numbers_and_joins_hyphenation():
    text = "Pengendalian kese-\nlamatan kerja\nHalaman 3 dari 10\n12\nAPD  wajib dipakai"
    assert clean_text(text) == "Pengendalian keselamatan kerja\nAPD wajib dipakai"


def test_clean_pages_keeps_first_repeated_header_only():
    header = "Langkah Kerja | Bahaya | Pengendalian"
    bodies = ["Persiapan material", "Merakit scaffolding", "Inspeksi scaffolding", "Membongkar scaffolding"]
    pages = [PageText(i, f"PT Contoh Rev {i}\n{header}\n{body}") for i, body in enumerate(bodies, start=1)]
    cleaned = clean_pages(pages)
    joined = "\n".join(page.text for page in cleaned)
    assert joined.count(header) == 1
    assert joined.count("PT Contoh Rev") == 1
    assert cleaned[3].text == "Membongkar scaffolding"


def test_extract_pdf_detects_scanned_document():
    document = extract_pdf(make_pdf(None))
    assert document.is_scanned
    assert "scan" in document.warnings[0]


def test_extract_pdf_rejects_non_pdf():
    with pytest.raises(ExtractionError):
        extract_pdf(b"bukan pdf")


@pytest.mark.skipif(not (DATASET / "dev" / "jsa").exists(), reason="folder dataset/ tidak tersedia")
def test_extract_dataset_jsa_renders_table_rows():
    pdf = next((DATASET / "dev" / "jsa").glob("jsa_dev_001__*.pdf"))
    document = extract_pdf(pdf)
    assert not document.is_scanned
    assert document.table_count > 0
    assert any(" | " in line for line in document.text.split("\n"))


def test_is_heading():
    assert is_heading("BAB II KEBIJAKAN K3")
    assert is_heading("3.2 Identifikasi Bahaya")
    assert not is_heading("1 | Persiapan | Tersandung | Housekeeping")
    assert not is_heading("Pekerja wajib memakai APD selama bekerja di area proyek.")


def test_chunk_document_respects_token_limit_and_tracks_pages():
    lines = "\n".join(f"Baris isi dokumen nomor {i} tentang pengendalian bahaya kerja." for i in range(120))
    pages = [PageText(1, lines), PageText(2, "2. TANGGAP DARURAT\nHubungi ERT di nomor 112.")]
    chunks = chunk_document("d1", pages, max_tokens=120, overlap_tokens=20)

    assert len(chunks) > 3
    assert all(chunk.tokens <= 120 + 25 for chunk in chunks)
    assert chunks[0].chunk_id == "d1-c001"
    assert chunks[-1].page_end == 2
    assert "2. TANGGAP DARURAT" in chunks[-1].text


def test_heading_starts_new_chunk_after_substantial_content():
    body = "\n".join(f"Pengendalian bahaya pekerjaan panas langkah {i} dengan APAR dan izin kerja." for i in range(5))
    pages = [PageText(1, f"{body}\n2. TANGGAP DARURAT\nHubungi ERT di nomor 112.")]
    chunks = chunk_document("d1", pages, max_tokens=200)

    assert len(chunks) == 2
    assert chunks[1].text.startswith("2. TANGGAP DARURAT")


def test_chunk_document_overlap_repeats_trailing_line():
    lines = "\n".join(f"Kalimat ke-{i} tentang APD dan izin kerja." for i in range(60))
    chunks = chunk_document("d1", [PageText(1, lines)], max_tokens=80, overlap_tokens=20)
    last_line_first_chunk = chunks[0].text.split("\n")[-1]
    assert chunks[1].text.split("\n")[0] == last_line_first_chunk


def test_estimate_tokens_is_positive():
    assert estimate_tokens("") == 1
    assert estimate_tokens("a" * 30) == 10
