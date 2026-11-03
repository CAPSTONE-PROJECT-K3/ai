import json

import pytest

from app.common.chunk import chunk_document
from app.common.extract import PageText
from app.scoring.match import select_context
from app.scoring.rubric import build_criterion, default_criteria, recommendation_level, risk_flag, weighted_score
from app.scoring.validate import OutputValidationError, parse_json, validate_output
from tests.helpers import JSA_PAGES, valid_llm_output


@pytest.fixture
def chunks():
    return chunk_document("d1", JSA_PAGES)


def test_build_criterion_maps_db_name_to_rubric():
    criterion = build_criterion(42, "Manajemen Risiko", 25)
    assert criterion.key == "identifikasi_bahaya_risiko"
    custom = build_criterion(43, "Kriteria Khusus Klien", 10, "deskripsi khusus")
    assert custom.key is None and custom.anchors["0"]


def test_weighted_score_matches_backend_formula():
    criteria = default_criteria()
    scores = {1: 100, 2: 75, 3: 50, 4: 25, 5: 0}
    # (100*20 + 75*25 + 50*25 + 25*15 + 0*15) / 100
    assert weighted_score(scores, criteria) == 55.0
    assert recommendation_level(55.0) == "CONDITIONAL"
    assert recommendation_level(75.0) == "QUALIFIED"
    assert recommendation_level(49.99) == "REJECTED"
    assert risk_flag(0) == "CRITICAL" and len(risk_flag(100)) <= 20


def test_select_context_sends_everything_when_it_fits(chunks):
    selection = select_context(chunks, default_criteria(), max_tokens=10_000)
    assert not selection.truncated and selection.coverage == 1.0
    assert selection.hints[2]  # identifikasi bahaya punya chunk yang cocok


def test_select_context_truncates_long_documents():
    pages = [PageText(i, f"Judul dokumen halaman {i}\n" + "teks umum tanpa kata kunci. " * 80) for i in range(1, 30)]
    pages.append(PageText(30, "Prosedur tanggap darurat: evakuasi ke titik kumpul, APAR, P3K."))
    long_chunks = chunk_document("d1", pages)
    selection = select_context(long_chunks, default_criteria(), max_tokens=1500)

    assert selection.truncated
    assert selection.selected_tokens <= 1500
    assert selection.chunks[0].chunk_id == "d1-c001"
    assert any("titik kumpul" in chunk.text for chunk in selection.chunks)


def test_parse_json_accepts_code_fence_and_rejects_garbage():
    assert parse_json('```json\n{"a": 1}\n```') == {"a": 1}
    with pytest.raises(OutputValidationError):
        parse_json("bukan json")
    with pytest.raises(OutputValidationError):
        parse_json("[1, 2]")


def test_validate_output_accepts_valid_response(chunks):
    validated = validate_output(json.loads(valid_llm_output()), default_criteria(), chunks)
    assert validated.verified_ratio == 1.0
    assert [item.criterion_id for item in validated.output.criteria] == [1, 2, 3, 4, 5]


def test_validate_output_reports_missing_and_out_of_scale(chunks):
    data = json.loads(valid_llm_output())
    data["criteria"].pop()
    data["criteria"][0]["score"] = 80
    with pytest.raises(OutputValidationError) as error:
        validate_output(data, default_criteria(), chunks)
    messages = " ".join(error.value.errors)
    assert "tidak dinilai: [5]" in messages
    assert "score 80" in messages


def test_validate_output_fixes_wrong_chunk_id_and_tolerates_whitespace(chunks):
    data = json.loads(valid_llm_output(chunk_id="d1-c999", quote="gunakan  full body HARNESS double lanyard"))
    validated = validate_output(data, default_criteria(), chunks)
    assert validated.output.criteria[0].evidence[0].chunk_id == "d1-c001"


def test_validate_output_rejects_fabricated_evidence_for_high_score(chunks):
    data = json.loads(valid_llm_output(quote="Perusahaan memiliki sertifikat ISO 45001 dan audit SMK3 emas"))
    with pytest.raises(OutputValidationError) as error:
        validate_output(data, default_criteria(), chunks)
    assert "kutipan bukti" in error.value.errors[0]


def test_validate_output_allows_low_score_without_evidence(chunks):
    data = json.loads(valid_llm_output(score=25, quote="kutipan karangan yang tidak ada di dokumen"))
    validated = validate_output(data, default_criteria(), chunks)
    assert validated.verified_ratio == 0.0
    assert len(validated.dropped_evidence) == 5
