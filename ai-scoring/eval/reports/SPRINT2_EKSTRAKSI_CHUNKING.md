# Sprint 2: Ekstraksi Teks PDF dan Chunking

Tanggal: 31 Oktober 2026. Data mentah: `sprint2_extraction_comparison.json` dan
`sprint2_extraction_cache_stats.json`.

## 1. Perbandingan engine ekstraksi

Sampel 16 dokumen (8 JSA, 8 HSE Plan), dipilih merata dari manifest.

| Engine | Detik/halaman | Total karakter | Rasio baris tabel JSA* | Gagal |
|---|---|---|---|---|
| `pymupdf` (teks biasa, `sort=True`) | 0,025 | 593.267 | 0,001 | 0 |
| `pymupdf_tables` (tabel → `sel \| sel \| sel`) | 0,683 | 610.033 | **0,351** | 0 |
| `pdfplumber` (`extract_text`) | 0,249 | 590.258 | 0,001 | 0 |

\* Proporsi baris JSA yang terbaca sebagai satu baris tabel utuh (langkah, bahaya, risiko, dan pengendalian
berada pada satu baris).

**Keputusan: `pymupdf_tables`** menjadi engine bawaan. Engine ini satu-satunya yang menjaga satu langkah kerja
JSA tetap berdampingan dengan bahaya dan pengendaliannya. Dua engine lain menghasilkan teks per sel yang
tercerai-berai, sehingga LLM tidak bisa tahu pengendalian mana yang milik bahaya mana. Padahal hubungan ini inti
kriteria *Identifikasi Bahaya* dan *Pengendalian Risiko*.

Contoh hasilnya (JSA hydrotest, dataset dev):

```
NO | SequenceofBasicJob Steps Tahapanpekerjaan | Hazard Bahaya | Risk Resiko | ... | Recommendationaction TindakanPengendalian
1 | Persiapan:Peralatan , Material | Areakerjayang buruk | -Tergelincir -Tersandung -Terjatuh | -Terkilir | 3 | 3 | 9 | -Lakukan toolbox meeting ...
```

**Konsekuensinya:** engine ini 27× lebih lambat daripada `pymupdf` biasa, karena deteksi tabel memakan
±0,7 detik per halaman. HSE Plan 60 halaman butuh sekitar 40 detik hanya untuk ekstraksi. Ini dicatat sebagai
target optimasi Sprint 5, dengan beberapa opsi:

1. Deteksi tabel hanya pada dokumen JSA atau halaman yang punya garis tabel.
2. Cache hasil ekstraksi berdasarkan SHA-1 berkas, karena PDF yang sama tidak perlu diekstrak ulang.
3. Ekstraksi paralel per halaman.

Kata yang menempel tanpa spasi (`PTJurongengineeringlestari`) berasal dari PDF sumbernya sendiri dan terjadi di
semua engine.

## 2. Hasil ekstraksi seluruh dataset (engine terpilih)

| Ukuran | Nilai |
|---|---|
| Dokumen terekstrak | 96/96 (0 gagal) |
| Dokumen yang terdeteksi sebagai hasil scan | 0 |
| Dokumen dengan ≥ 1 halaman tanpa teks | 11 (contoh: `jsa_test_015` 6 dari 32 halaman) |
| Total karakter | 2.120.461 |
| Median ukuran JSA | ±6.900 karakter (≈ 2.300 token) |
| Median ukuran HSE Plan | ±32.000 karakter (≈ 10.800 token) |
| Rata-rata rasio baris tabel JSA | 0,388 |

**Keterbatasan:** halaman yang berisi gambar hasil scan tetapi masih punya header/footer berteks tidak
terdeteksi sebagai "halaman tanpa teks". Contohnya `hse_plan_dev_015`, yang 9 dari 22 halamannya (tabel IBPR
dan pakta komitmen) hanya berupa gambar. Isi halaman seperti ini tidak terbaca oleh pipeline, karena OCR berada
di luar scope. Labeler referensi justru melihat PDF aslinya, jadi selisih skor pada dokumen seperti ini berasal
dari ekstraksi, bukan dari prompt (lihat analisis error Sprint 4).

## 3. Chunking dan chunk matching

- **Chunking** (`app/common/chunk.py`): batas 350 token per chunk dengan overlap 40 token. Chunk baru dimulai
  di heading (bab/sub-bab bernomor atau baris kapital pendek). Baris tabel tidak pernah dipotong. Setiap chunk
  menyimpan halaman awal dan akhirnya. Hasilnya median 17 chunk per dokumen, maksimum 248.
- **Chunk matching** (`app/scoring/match.py`): skor leksikal setiap chunk terhadap kata kunci tiap kriteria
  (`rubric/criteria.json`). Dokumen yang muat dalam anggaran `MAX_CONTEXT_TOKENS` (24.000) dikirim utuh dan
  matching hanya dipakai sebagai petunjuk chunk relevan di prompt. Dokumen yang lebih panjang dipangkas: chunk
  pertama (identitas dokumen) selalu diambil, lalu chunk terbaik tiap kriteria dipilih bergiliran.
- Dengan anggaran 24.000 token, **7 dari 96 dokumen terpangkas**, semuanya HSE Plan (cakupan 41–94%). Anggaran
  ini bisa dinaikkan karena konteks model (GPT-6 Luna, ±1 juta token) jauh lebih besar, dengan imbalan biaya dan latensi. Keputusannya masuk
  Sprint 5.

## 4. Validator skema

`app/scoring/validate.py` menolak respons LLM bila:

1. JSON rusak atau tidak sesuai skema.
2. Ada kriteria yang hilang, tidak dikenal, atau duplikat.
3. Skor di luar {0, 25, 50, 75, 100}, atau `confidence` di luar 0–1.
4. Justifikasi kosong.
5. Skor ≥ 50 tanpa satu pun kutipan bukti yang benar-benar ada di dokumen. Kutipan dicocokkan setelah
   normalisasi spasi dan tanda baca, dengan toleransi fuzzy ≥ 90.

Kutipan yang tidak ditemukan dibuang dan dicatat. `chunk_id` yang salah diperbaiki otomatis. Respons yang gagal
dikirim ulang ke LLM bersama daftar kesalahannya, maksimal 2 kali. Kalau tetap gagal, layanan mengembalikan
error eksplisit tanpa skor tebakan.

## 5. Tes

`tests/` berisi 35 tes (ekstraksi, chunking, matching, validator, pipeline, API, klien LLM dengan transport
tiruan, metrik, laporan). Semuanya lolos, dan tidak ada tes yang memanggil API berbayar.
