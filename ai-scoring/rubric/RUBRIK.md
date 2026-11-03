# Rubrik Auto-Scoring Dokumen K3LL (v1)

Rubrik ini dipakai oleh **pipeline auto-scoring** dan oleh **penilai referensi (label)**. Versi mesin ada di
`criteria.json`. Kalau ada perubahan, ubah keduanya dan naikkan versi.

Rubrik menilai **isi dokumen yang tertulis** pada HSE Plan dan JSA. Rubrik ini tidak menilai kondisi
lapangan, pengalaman proyek, ataupun reputasi kontraktor; hal-hal itu dinilai lewat form penilaian manual
Petugas Safety.

## Skala

Setiap kriteria diberi salah satu dari lima nilai berikut:

| Nilai | Makna umum |
|---|---|
| 100 | Sangat baik: semua yang diharapkan ada, spesifik terhadap pekerjaan, konsisten |
| 75 | Baik: hampir semua ada, sebagian kecil generik atau kurang detail |
| 50 | Cukup: elemen inti ada, tetapi banyak yang generik, tidak lengkap, atau tidak terhubung dengan pekerjaan |
| 25 | Kurang: hanya sebagian kecil, sangat generik |
| 0 | Tidak ada bukti di dokumen |

Anchor spesifik tiap kriteria (di bawah) didahulukan daripada makna umum ini.

## Kriteria dan bobot

| Kunci | Kriteria | Bobot |
|---|---|---|
| `kelengkapan_dokumen` | Kelengkapan Dokumen | 20% |
| `identifikasi_bahaya_risiko` | Identifikasi Bahaya & Penilaian Risiko | 25% |
| `pengendalian_risiko_apd` | Pengendalian Risiko & APD | 25% |
| `kepatuhan_regulasi_standar` | Kepatuhan Regulasi & Standar | 15% |
| `tanggap_darurat` | Kesiapsiagaan Tanggap Darurat | 15% |

**Skor agregat** = Σ(skor × bobot) / 100. Rumusnya sama dengan `EvaluationResultService::saveAiDraft`.

**Rekomendasi** dari skor agregat:

| Skor agregat | `recommendation_level` | Label UI |
|---|---|---|
| ≥ 75 | `QUALIFIED` | Lulus |
| 50 sampai < 75 | `CONDITIONAL` | Lulus Bersyarat |
| < 50 | `REJECTED` | Belum Layak |

**`risk_flag` per kriteria** diturunkan dari skor: 0 → `CRITICAL`, 25 → `HIGH`, 50 → `MEDIUM`, 75 → `LOW`,
100 → `NONE`.

### 1. Kelengkapan Dokumen (20%)

Kriteria ini menilai **keberadaan** elemen wajib, bukan kualitas isinya. Kualitas isi dinilai di kriteria lain.

Elemen HSE Plan (8):
1. Identitas proyek/kontraktor dan ruang lingkup pekerjaan
2. Kebijakan K3/HSE yang ditandatangani pimpinan
3. Organisasi K3 beserta tugas dan tanggung jawab
4. Identifikasi bahaya dan penilaian risiko (HIRADC/IBPR/HIRA)
5. Program K3 (induction, toolbox meeting, inspeksi, pelatihan)
6. APD dan peralatan keselamatan
7. Prosedur tanggap darurat
8. Pelaporan/investigasi insiden atau pemantauan kinerja K3 (KPI)

Elemen JSA (7):
1. Identitas pekerjaan (nama pekerjaan, lokasi, tanggal atau nomor dokumen)
2. Urutan langkah kerja
3. Potensi bahaya per langkah
4. Pengendalian per bahaya
5. APD yang dibutuhkan
6. Penanggung jawab atau pelaksana pekerjaan
7. Tanda tangan/persetujuan (disusun, diperiksa, disetujui)

| Nilai | HSE Plan | JSA |
|---|---|---|
| 100 | 8/8 | 7/7 |
| 75 | 7/8 | 6/7 |
| 50 | 5–6/8 | 4–5/7 |
| 25 | 3–4/8 | 2–3/7 |
| 0 | ≤ 2/8, atau bukan HSE Plan | ≤ 1/7, atau bukan JSA |

Kolom tanda tangan yang tersedia tetapi kosong tetap dihitung **ada** (elemen 7 JSA). Untuk elemen 2 HSE
Plan, kebijakan yang tidak ditandatangani juga dihitung ada.

### 2. Identifikasi Bahaya & Penilaian Risiko (25%)

| Nilai | Anchor |
|---|---|
| 100 | Bahaya spesifik untuk setiap langkah/aktivitas, kategori bahaya utama pekerjaan tercakup, ada penilaian risiko terukur (matriks/nilai/tingkat) **dan** risiko sisa |
| 75 | Bahaya spesifik untuk sebagian besar langkah dan ada penilaian risiko, tetapi risiko sisa tidak ada atau beberapa bahaya utama terlewat |
| 50 | Bahaya teridentifikasi tetapi banyak yang generik/berulang di semua langkah, **atau** tidak ada penilaian tingkat risiko sama sekali |
| 25 | Hanya daftar bahaya umum tanpa kaitan dengan langkah kerja dan tanpa penilaian risiko |
| 0 | Tidak ada identifikasi bahaya |

"Bahaya utama" artinya bahaya yang pasti ada pada jenis pekerjaan itu. Contohnya jatuh pada kerja ketinggian,
kebakaran pada hot work, tertimpa beban pada lifting, dan tersengat listrik pada pekerjaan kelistrikan.

### 3. Pengendalian Risiko & APD (25%)

| Nilai | Anchor |
|---|---|
| 100 | Setiap bahaya punya pengendalian spesifik yang dapat dilaksanakan, memakai lebih dari satu tingkat hierarki (rekayasa/administratif **dan** APD), APD disebut spesifik sesuai bahaya, izin kerja/prosedur khusus (PTW, LOTO, gas test) disebut bila relevan |
| 75 | Sebagian besar bahaya punya pengendalian spesifik; hierarki dipakai tetapi tidak konsisten, atau sebagian APD masih generik |
| 50 | Pengendalian ada tetapi sebagian besar generik ("hati-hati", "gunakan APD lengkap") atau hanya mengandalkan APD |
| 25 | Pengendalian sangat minim, hanya untuk sebagian kecil bahaya |
| 0 | Tidak ada pengendalian |

### 4. Kepatuhan Regulasi & Standar (15%)

Contoh regulasi/standar: UU 1/1970, PP 50/2012 (SMK3), Permenaker (misalnya kerja ketinggian, listrik, pesawat
angkat), Permen PUPR tentang SMKK, ISO 45001/OHSAS 18001, dan standar/prosedur klien. Contoh kompetensi:
Ahli K3, operator ber-SIO, rigger/juru ikat bersertifikat, alat dengan riksa uji/SIA.

| Nilai | Anchor |
|---|---|
| 100 | Rujukan regulasi/standar spesifik (nomor atau nama) yang relevan **dan** persyaratan kompetensi/sertifikasi personel atau peralatan yang spesifik |
| 75 | Salah satu dari keduanya spesifik; yang lain hanya umum atau tidak ada |
| 50 | Hanya pernyataan umum ("sesuai peraturan yang berlaku", "personel kompeten") tanpa rujukan spesifik |
| 25 | Hanya disinggung sekilas (misalnya satu kata "sesuai SOP") tanpa konteks |
| 0 | Tidak ada rujukan regulasi, standar, maupun persyaratan kompetensi |

### 5. Kesiapsiagaan Tanggap Darurat (15%)

HSE Plan: prosedur tanggap darurat, tim/struktur darurat, kontak darurat, jalur evakuasi dan titik kumpul,
P3K/APAR/fasilitas medis, latihan (drill), dan skenario darurat sesuai pekerjaan.
JSA: instruksi darurat terkait pekerjaan, misalnya rescue plan kerja ketinggian, APAR untuk hot work, kontak
darurat, atau titik kumpul.

| Nilai | Anchor |
|---|---|
| 100 | Prosedur darurat dengan skenario yang relevan dengan pekerjaan, sarana (kontak, evakuasi/titik kumpul, P3K/APAR), dan peran/penanggung jawab |
| 75 | Prosedur dan sebagian besar sarana ada, tetapi skenario kurang spesifik terhadap pekerjaan |
| 50 | Hanya beberapa elemen (misalnya APAR dan titik kumpul) tanpa prosedur yang jelas |
| 25 | Hanya disebut sekilas ("siapkan P3K") |
| 0 | Tidak ada aspek tanggap darurat |

## Aturan penilaian

1. Nilai hanya yang **tertulis** di dokumen. Jangan menebak dari nama perusahaan atau jenis proyek.
2. Isi berbahasa Inggris dihitung sama dengan Bahasa Indonesia.
3. Jangan memberi nilai lebih karena dokumen panjang. Pengulangan teks generik tidak menaikkan nilai.
4. Tata letak yang berantakan karena ekstraksi PDF (kolom tabel tergabung) bukan alasan untuk menurunkan nilai.
   Nilai isinya.
5. Setiap nilai ≥ 50 harus didukung minimal satu kutipan bukti dari dokumen.
6. Kalau dokumen mencampur beberapa jenis (misalnya HSE Plan yang memuat JSA), nilai sebagai jenis utama
   (kategori di manifest) dan hitung isi lampirannya sebagai bukti.
