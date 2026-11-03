# Changelog Prompt Auto-Scoring

## v2 (3 Nov 2026) — prompt produksi

File: `app/scoring/prompts/v2.py`. Berbasis v1, ditambah blok "Aturan kalibrasi" per kriteria. Dasarnya
analisis error dev v1 (`2026-11-03_dev_v1_error_analysis.md`).

| Error | Aturan yang ditambahkan |
|---|---|
| E1 Kelengkapan | Hitung elemen satu per satu dan tulis hitungannya. Kolom/field yang tersedia tetapi kosong dihitung ada. Elemen hanya dihitung tidak ada bila tidak ada jejaknya atau hanya dirujuk ke lampiran yang tidak disertakan |
| E2 Identifikasi bahaya | Uraian metode atau rujukan lampiran bukan identifikasi (0). Bahaya tersirat atau daftar umum maksimal 25. Kolom "akibat" bukan penilaian tingkat risiko |
| Pengendalian | Pada HSE Plan, pengendalian per aktivitas/lokasi atau dalam matriks APD dinilai dari kespesifikannya |
| E4 Kepatuhan | Persyaratan administratif umum = 50, bukan 0. Skor 0 hanya bila tidak ada rujukan apa pun. Standar yang disebut namanya dihitung spesifik |
| E3 Tanggap darurat | Sarana saja = 25. Skor 50 membutuhkan minimal dua jenis elemen selain sarana |

Hasil: MAE agregat dev 6,33 → 4,36 dan test 5,92 → 3,57. Agreement test 0,706 → 0,853. Kappa test 0,056 → 0,384.
Kemunduran: tanggap darurat (MAE test 5,15 → 11,77) dan kepatuhan (bias test +8,1).

## v1 (31 Okt 2026) — baseline

File: `app/scoring/prompts/v1.py`. Zero-shot, persona auditor K3LL senior (SMK3 PP 50/2012, ISO 45001), rubrik
dengan anchor 0–100, isi dokumen dibungkus `<dokumen>` sebagai data, kutipan bukti wajib untuk skor ≥ 50,
keluaran JSON.
