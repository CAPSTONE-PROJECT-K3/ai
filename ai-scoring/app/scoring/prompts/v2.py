"""Prompt v2: v1 + aturan kalibrasi per kriteria dari analisis error Sprint 3 (split dev).

Perubahan terhadap v1 (lihat eval/reports/PROMPT_CHANGELOG.md):
- E1 Kelengkapan: kolom/field yang tersedia tetapi kosong dihitung ADA; model wajib menulis hitungan elemen.
- E2 Identifikasi bahaya: uraian metode IBPR/HIRADC atau rujukan ke lampiran yang tidak disertakan bukan
  identifikasi bahaya.
- E3 Tanggap darurat: sarana saja (APAR, P3K, fire blanket) tanpa kontak/evakuasi/prosedur = 25.
- E4 Kepatuhan: persyaratan administratif umum (izin kerja, SOP/standar klien tanpa nomor, inspeksi/tagging) = 50.
"""

from __future__ import annotations

from app.scoring.match import ContextSelection
from app.scoring.prompts import v1
from app.scoring.rubric import Criterion

VERSION = "v2"
SYSTEM = v1.SYSTEM
retry_message = v1.retry_message

CALIBRATION = {
    "kelengkapan_dokumen": [
        "Hitung elemen wajib satu per satu dan tulis hasil hitungannya di justification (contoh: '6/7 elemen').",
        "Elemen dihitung ADA bila bagian, kolom, atau field-nya tersedia di dokumen, walaupun isinya kosong atau "
        "belum ditandatangani. Contoh: kolom 'Disusun/Diperiksa/Disetujui' tanpa nama tetap ada; header identitas "
        "dengan nama pekerjaan tetapi tanggal/lokasi kosong tetap ada.",
        "Elemen dihitung TIDAK ADA hanya bila tidak ada jejaknya sama sekali, atau hanya dirujuk ke lampiran yang "
        "tidak disertakan.",
    ],
    "identifikasi_bahaya_risiko": [
        "Uraian metode/prosedur IBPR, HIRADC, atau JSA, maupun rujukan ke lampiran yang tidak disertakan, BUKAN "
        "identifikasi bahaya. Bila dokumen tidak menuliskan satu pun bahaya pekerjaan secara nyata, skornya 0.",
        "Bahaya yang hanya tersirat dari daftar APD/alat pengaman atau daftar bahaya umum tanpa kaitan ke langkah "
        "kerja bernilai paling tinggi 25.",
        "Kolom 'Risiko' atau 'Akibat' yang hanya berisi konsekuensi bukan penilaian tingkat risiko. Penilaian risiko "
        "berarti ada nilai/tingkat (misalnya kemungkinan x keparahan, matriks, H/M/L).",
    ],
    "pengendalian_risiko_apd": [
        "Pada HSE Plan, pengendalian boleh disajikan per aktivitas, per lokasi, atau dalam matriks APD/alat "
        "pengaman; nilai kespesifikannya, bukan bentuk tabelnya.",
    ],
    "kepatuhan_regulasi_standar": [
        "Persyaratan administratif umum tanpa nomor regulasi (izin kerja/PTW, SOP atau aturan klien, inspeksi dan "
        "tagging alat, 'personel kompeten') bernilai 50, bukan 0.",
        "Skor 0 hanya bila tidak ada rujukan regulasi, standar, prosedur, maupun persyaratan kompetensi apa pun.",
        "Standar yang disebut namanya (misalnya ISO 45001, OHSAS 18001, standar ANSI/EN) dihitung sebagai rujukan "
        "spesifik.",
    ],
    "tanggap_darurat": [
        "Bila dokumen hanya menyebut sarana (APAR, P3K/first aid kit, fire blanket, tabung cadangan) tanpa kontak "
        "darurat, evakuasi/titik kumpul, peran, atau langkah penanganan, skornya 25.",
        "Skor 50 membutuhkan minimal dua jenis elemen selain sarana (misalnya kontak darurat dan titik kumpul) "
        "tetapi tanpa prosedur yang jelas.",
    ],
}


def render_criterion(criterion: Criterion, document_types: list[str]) -> str:
    text = v1.render_criterion(criterion, document_types)
    rules = CALIBRATION.get(criterion.key or "")
    if not rules:
        return text
    return text + "\nAturan kalibrasi:\n" + "\n".join(f"- {rule}" for rule in rules)


def build_messages(criteria: list[Criterion], selection: ContextSelection, documents: list[dict]) -> list[dict]:
    return v1.build_messages(criteria, selection, documents, criterion_renderer=render_criterion)
