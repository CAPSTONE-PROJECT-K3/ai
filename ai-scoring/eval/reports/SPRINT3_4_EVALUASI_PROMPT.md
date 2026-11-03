# Sprint 3–4: Baseline Prompt v1 dan Tuning Prompt v2

Tanggal: 3 November 2026. Model: `openai/gpt-6-luna` lewat OpenRouter, temperature 0,
`MAX_CONTEXT_TOKENS` 24.000. Laporan per run: `2026-11-03_{dev,test}_{v1,v2}.md`. Analisis error:
`2026-11-03_dev_v1_error_analysis.md`.

> Label referensi dibuat oleh Claude Sonnet (lihat `SPRINT1_DATASET_LABEL.md`), bukan oleh penilai HSE manusia.
> Semua angka di bawah adalah kesesuaian GPT-6 Luna dengan label Claude.

## 1. Ringkasan

| Metrik | dev v1 | dev v2 | **test v1** | **test v2** |
|---|---|---|---|---|
| Dokumen berhasil dinilai | 62/62* | 62/62 | 34/34 | 34/34 |
| MAE skor agregat | 6,33 | 4,36 | 5,92 | **3,57** |
| Bias skor agregat | −3,79 | +0,32 | −3,93 | −0,26 |
| Agreement rate rekomendasi | 0,758 | 0,774 | 0,706 | **0,853** |
| Cohen's Kappa rekomendasi | 0,377 | 0,426 | 0,056 | **0,384** |
| JSON valid percobaan pertama | 0,968 | 0,984 | 1,00 | 1,00 |
| Kutipan bukti terverifikasi | 0,962 | 0,957 | 0,986 | 0,982 |
| Durasi inferensi p50 / p95 (detik) | 27,9 / 37,6 | 31,3 / 42,1 | 27,7 / 35,3 | 27,5 / 37,1 |
| Biaya run (USD) | 0,141 | 0,153 | 0,070 | 0,074 |

\* Di run pertama, 1 dokumen gagal karena batas 4.000 token keluaran ikut terpakai oleh token reasoning. Batas
dinaikkan menjadi 8.000 (`LLM_MAX_OUTPUT_TOKENS`), lalu dokumen itu dinilai ulang dan berhasil. Perbaikan ini
infrastruktur, bukan prompt.

MAE per kriteria (test):

| Kriteria | v1 | v2 | Keterangan |
|---|---|---|---|
| Kelengkapan Dokumen | 19,12 | **7,35** | Target utama v2 (E1) |
| Identifikasi Bahaya & Penilaian Risiko | 0,74 | 2,94 | Sedikit memburuk, masih sangat kecil |
| Pengendalian Risiko & APD | 3,68 | 4,41 | Hampir sama |
| Kepatuhan Regulasi & Standar | 4,41 | 8,09 | **Memburuk**: AI terlalu tinggi (bias +8,1) |
| Kesiapsiagaan Tanggap Darurat | 5,15 | 11,77 | **Memburuk**: kecocokan persis turun 0,79 → 0,53 |

**Keputusan:** v2 dijadikan prompt produksi (`LATEST = "v2"`), karena MAE agregat, agreement, dan Kappa membaik
di dev maupun test. Dua kriteria yang memburuk dicatat sebagai target v3 (lihat §4). Test hanya dijalankan
sekali per versi prompt, dan isi dokumen test tidak dipakai untuk tuning.

## 2. Taksonomi error baseline v1 (dev)

| Kode | Pola | Bukti di dev v1 |
|---|---|---|
| E1 | Kolom identitas atau tanda tangan yang ada tetapi kosong dianggap elemen hilang. Aturan rubrik ini tidak ikut ke prompt v1 | Kelengkapan: 37 dokumen terlalu rendah, bias JSA −21,9 |
| E2 | Uraian metode IBPR/HIRADC atau rujukan ke lampiran yang tidak disertakan dianggap sebagai identifikasi bahaya | Identifikasi: bias HSE Plan +10,2 |
| E3 | Sarana saja (APAR, P3K) sudah diberi 50 pada tanggap darurat | 6 JSA terlalu tinggi |
| E4 | Persyaratan izin kerja atau SOP klien tanpa nomor diberi 0 pada kepatuhan | bias JSA −8,1 |
| E5 | Informasi yang hanya ada di gambar atau tabel terpotong. Labeler membuka PDF, pipeline tidak bisa | Misalnya `hse_plan_dev_015`, `hse_plan_dev_022`; tidak bisa diperbaiki dengan prompt |
| E6 | Validasi: kutipan bukti tidak ditemukan | 2 kali, semuanya pulih setelah retry |

## 3. Perubahan prompt v2

Detail ada di `PROMPT_CHANGELOG.md`. Ringkasnya: v2 = v1 + "aturan kalibrasi" per kriteria (E1–E4), tanpa
contoh few-shot dan tanpa isi dokumen test.

## 4. Sisa masalah dan saran v3

1. **Tanggap darurat memburuk di test.** Aturan E3 ("hanya sarana = 25") kemungkinan diterapkan terlalu keras
   pada dokumen yang punya satu elemen tambahan (misalnya kontak darurat), yang di label diberi 50. Untuk v3,
   rumuskan ambang 50 sebagai "sarana + minimal satu elemen lain".
2. **Kepatuhan terlalu tinggi (bias +8).** Aturan E4 menaikkan skor dokumen yang hanya punya persyaratan umum
   sampai melewati 50. Untuk v3, tegaskan bahwa 75 membutuhkan rujukan bernomor/bernama atau sertifikasi
   spesifik.
3. **Kappa rekomendasi tetap terbatas** karena 88% dokumen test berlabel Lulus Bersyarat (hanya 4 dokumen kelas
   lain). Satu kesalahan saja menggeser Kappa jauh. Laporkan MAE dan QWK per kriteria sebagai metrik utama.
4. **E5 (gambar/scan)** butuh OCR, yang di luar scope saat ini.
5. **Validasi manusia.** Angka di atas belum bisa disebut "agreement dengan admin HSE" sebelum ada label manusia.

## 5. Latensi (bahan Sprint 5)

Sekitar 28 detik per dokumen (p95 ±37 detik), hampir semuanya waktu LLM (model reasoning, ±2.700 token keluaran).
Ekstraksi tabel menambah ±0,7 detik per halaman bila dilakukan di request (laporan Sprint 2). Biaya
±$0,002 per dokumen. Angka "Instan (<2s)" di desain UI tidak realistis; perlu diubah, atau proses dijalankan
asinkron (queue).
