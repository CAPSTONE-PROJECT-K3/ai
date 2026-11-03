from __future__ import annotations

import json
from dataclasses import replace

import fitz

from app.common.extract import PageText
from app.config import Settings
from app.scoring.rubric import default_criteria

JSA_PAGES = [
    PageText(
        1,
        "JOB SAFETY ANALYSIS\n"
        "Pekerjaan : Pemasangan Scaffolding | Lokasi : Area Tangki 3 | Tanggal : 02 Oktober 2025\n"
        "No | Langkah Kerja | Potensi Bahaya | Pengendalian\n"
        "1 | Persiapan material | Tersandung material | Housekeeping area kerja, gunakan safety shoes\n"
        "2 | Merakit scaffolding | Terjatuh dari ketinggian | Gunakan full body harness double lanyard, "
        "scaffolder bersertifikat Kemnaker\n"
        "3 | Inspeksi scaffolding | Struktur roboh | Scaffold tag hijau sebelum dipakai\n"
        "Keadaan darurat: hubungi ERT di nomor 112 dan menuju titik kumpul.\n"
        "Disusun oleh: Supervisor | Diperiksa oleh: HSE Officer | Disetujui oleh: Site Manager",
    )
]


def settings(**overrides) -> Settings:
    base = Settings(
        service_secret="rahasia-tes",
        llm_provider="fake",
        llm_base_url="https://llm.test",
        llm_model="fake-model",
        llm_api_key="kunci-tes",
        llm_timeout_sec=5,
        llm_max_retries=2,
        llm_temperature=0,
        llm_max_output_tokens=8000,
        max_context_tokens=24000,
        max_validation_retries=2,
        price_input_per_mtok=None,
        price_output_per_mtok=None,
    )
    return replace(base, **overrides)


def valid_llm_output(score: int = 75, chunk_id: str = "d1-c001", quote: str = "Gunakan full body harness double lanyard") -> str:
    return json.dumps(
        {
            "criteria": [
                {
                    "criterion_id": criterion.criterion_id,
                    "score": score,
                    "confidence": 0.8,
                    "justification": f"Penilaian {criterion.name}",
                    "missing_elements": [],
                    "evidence": [{"chunk_id": chunk_id, "quote": quote}],
                }
                for criterion in default_criteria()
            ],
            "summary": "Dokumen JSA cukup baik.",
            "findings": [],
        }
    )


def make_pdf(text: str | None) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    if text:
        page.insert_text((50, 72), text, fontsize=10)
    data = doc.tobytes()
    doc.close()
    return data
