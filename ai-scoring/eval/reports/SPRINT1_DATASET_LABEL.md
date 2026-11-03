# Sprint 1: Dataset, Rubrik, dan Label Referensi

Tanggal selesai: 1 November 2026.

## 1. Dataset

96 PDF dokumen operasional asli perusahaan berbahasa Indonesia, dikumpulkan 21 Oktober 2026 (lihat
`dataset/REPORT.md`):

| Split | JSA | HSE Plan | Total | Halaman |
|---|---|---|---|---|
| dev | 40 | 22 | 62 | 942 |
| test | 22 | 12 | 34 | 560 |

Split dikelompokkan per perusahaan/proyek, sehingga perusahaan yang sama tidak muncul di dev dan test.
"Pembersihan" dataset di Sprint 1 berupa normalisasi teks hasil ekstraksi (Unicode, tanda hubung, nomor
halaman, header/footer berulang). Hasilnya ada di `cache/text/`, dan detail ekstraksinya di laporan Sprint 2.

## 2. Rubrik v1

Rubrik `rubric/RUBRIK.md` (versi mesin: `rubric/criteria.json`) menilai isi tertulis HSE Plan dan JSA dengan
5 kriteria berbobot dan skala anchor {0, 25, 50, 75, 100}:

| Kriteria | Bobot |
|---|---|
| Kelengkapan Dokumen (hitungan elemen wajib: HSE Plan 8, JSA 7) | 20% |
| Identifikasi Bahaya & Penilaian Risiko | 25% |
| Pengendalian Risiko & APD | 25% |
| Kepatuhan Regulasi & Standar | 15% |
| Kesiapsiagaan Tanggap Darurat | 15% |

Rubrik ini sengaja berbeda dari form penilaian manual di frontend (`PenilaianManual.jsx`). Dua kriteria di form
itu, Kepatuhan K3 lapangan dan Pengalaman Proyek, tidak bisa dibuktikan dari isi dokumen. Rekomendasi
diturunkan dari skor agregat: ≥ 75 Lulus (`QUALIFIED`), 50–74 Lulus Bersyarat (`CONDITIONAL`), < 50 Belum
Layak (`REJECTED`).

## 3. Proses pelabelan

> **Label ini dibuat oleh Claude (sub-agent Sonnet), bukan oleh penilai HSE manusia.** Ini keputusan user.
> Metrik di Sprint 3–4 karenanya mengukur kesesuaian LLM penilai (GPT-6 Luna) dengan label Claude, dan tidak boleh disebut
> sebagai agreement dengan admin HSE.

- Setiap dokumen dinilai oleh satu sub-agent yang membaca teks penuh dengan mengikuti
  `labels/LABELING_GUIDE.md`. Sub-agent tidak bisa melihat prompt maupun hasil pipeline.
- Kalau ragu di antara dua anchor, penilai memilih anchor yang lebih rendah.
- Setiap skor ≥ 50 wajib disertai kutipan bukti. Para sub-agent memverifikasi kutipannya sendiri dengan skrip,
  dan semua kutipan ditemukan persis di teks.
- Penilai boleh membuka PDF asli bila teks rusak. Karena itu, untuk beberapa dokumen label memuat informasi
  yang tidak terlihat oleh pipeline. Contohnya halaman tabel IBPR yang berupa gambar scan (`hse_plan_dev_015`),
  form JSA lebar yang terpotong per halaman (`jsa_test_015`, `jsa_dev_003`), dan diagram alir darurat
  (`hse_plan_dev_022`).
- Pelabelan sempat terhenti beberapa kali karena limit sesi dan limit mingguan. Dokumen yang sudah dilabeli
  dilewati saat dilanjutkan, sehingga setiap dokumen hanya dinilai sekali.

## 4. Hasil

96/96 dokumen berlabel, 0 masalah format (`python -m scripts.build_labels`).

Sebaran skor per kriteria (jumlah dokumen):

| Kriteria | 0 | 25 | 50 | 75 | 100 |
|---|---|---|---|---|---|
| Kelengkapan Dokumen | 0 | 0 | 10 | 15 | 71 |
| Identifikasi Bahaya & Penilaian Risiko | 3 | 6 | 65 | 17 | 5 |
| Pengendalian Risiko & APD | 0 | 1 | 35 | 55 | 5 |
| Kepatuhan Regulasi & Standar | 2 | 12 | 26 | 44 | 12 |
| Kesiapsiagaan Tanggap Darurat | 20 | 34 | 29 | 13 | 0 |

Rekomendasi:

| Split | Lulus | Lulus Bersyarat | Belum Layak |
|---|---|---|---|
| dev (62) | 9 | 47 | 6 |
| test (34) | 2 | 30 | 2 |

Rata-rata skor agregat: JSA 63,6 dan HSE Plan 61,8. Kualitas teks menurut penilai: 24 baik, 69 sebagian rusak,
3 rusak.

## 5. Pola dan catatan untuk evaluasi

1. **Kelas timpang.** 88% dokumen test berlabel Lulus Bersyarat. Cohen's Kappa rekomendasi di test akan tidak
   stabil (satu dokumen bisa menggeser Kappa jauh), dan agreement rate bisa tinggi hanya dengan selalu menebak
   "Lulus Bersyarat". Gunakan MAE dan QWK per kriteria sebagai metrik utama, lalu laporkan Kappa bersama
   matriks konfusinya.
2. **Identifikasi bahaya di JSA cenderung 50.** Sebagian besar JSA tidak punya penilaian tingkat risiko
   (matriks atau kemungkinan × keparahan), sehingga menurut anchor tertahan di 50. LLM yang menganggap kolom
   "Risiko/akibat" sebagai penilaian risiko akan memberi skor terlalu tinggi.
3. **Tanggap darurat rendah pada JSA**, karena JSA umumnya hanya menyebut APAR/P3K (25) atau tidak sama sekali (0).
4. **Isi berupa lampiran yang tidak disertakan.** Banyak HSE Plan hanya merujuk ke HIRADC, kebijakan, atau
   prosedur darurat di lampiran yang tidak ada di PDF. Penilai memberi skor rendah karena isinya tidak tertulis.
5. **Kolom tanda tangan atau penanggung jawab yang kosong dihitung ada** (aturan rubrik). Penilai mencatat
   beberapa keputusan batas di `notes` tiap label.

## 6. Saran

Sebelum hasil Sprint 3–4 dipakai di laporan capstone, minta satu personel HSE (atau anggota tim yang memahami
SMK3) memeriksa ulang sebagian label, misalnya 10 dokumen test. Tambahkan hasilnya sebagai label dengan
`labeler` berbeda, supaya ada pembanding manusia.
