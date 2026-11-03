# Analisis Error `2026-11-03_dev_v1`

Dokumen berpasangan dengan label: 62

## Arah kesalahan per kriteria (AI − label)

| Kriteria | Terlalu tinggi | Terlalu rendah | Tepat | Bias | Bias JSA | Bias HSE Plan |
|---|---|---|---|---|---|---|
| Kelengkapan Dokumen | 3 | 37 | 22 | -15.73 | -21.88 | -4.55 |
| Identifikasi Bahaya & Penilaian Risiko | 11 | 7 | 44 | 1.61 | -3.12 | 10.23 |
| Pengendalian Risiko & APD | 2 | 10 | 50 | -3.23 | -3.12 | -3.41 |
| Kepatuhan Regulasi & Standar | 7 | 12 | 43 | -2.82 | -8.12 | 6.82 |
| Kesiapsiagaan Tanggap Darurat | 6 | 3 | 53 | 1.21 | 2.5 | -1.14 |

## Segmen dokumen

| Segmen | Dokumen | MAE agregat | Bias |
|---|---|---|---|
| teks_bersih | 12 | 6.35 | -0.52 |
| halaman_tanpa_teks_atau_rusak | 50 | 6.33 | -4.58 |
| konteks_dipangkas | 5 | 4.0 | -2.5 |
| konteks_utuh | 57 | 6.54 | -3.9 |

## Error validasi keluaran LLM

- bukti_tidak_ditemukan: 2

## Kasus selisih terbesar per kriteria

### Kelengkapan Dokumen

- `jsa_dev_009__jsa-2-4.pdf` (jsa): AI 50 vs label 100
  - AI: Sebagian besar elemen inti JSA tersedia, tetapi identitas pekerjaan tidak mencantumkan lokasi/tanggal/nomor dokumen, penanggung jawab belum diidentifikasi, dan kolom persetujuan tidak terisi. Sesuai anchor, sekitar 5 dari 7 elemen terpenuhi. | kurang: Lokasi serta tanggal atau nomor dokumen JSA; Nama penanggung jawab atau pelaksana pekerjaan yang ditetapkan; Tanda tangan/persetujuan aktual dari penyusun, pemeriksa, dan penyetuju
  - Label: 7/7 elemen ada: header JSA (nama pekerjaan bongkar muat dari container/loose cargo, kontraktor PT Mourante Karya Utama; kolom tanggal, nomor, halaman kosong), 5 kelompok langkah kerja, kolom potensi bahaya & kerugian, kolom pengendalian, daftar PPE standar, kontraktor/ketua tim analis sebagai pelaksana, dan kolom Ketua Tim Analis/Diperiksa/Disahkan (kosong, tetap dihitung ada). Identitas dan penan
- `jsa_dev_018__jsa-instalasi-overhead-crane-station-dumai-dan-station-duri.pdf` (jsa): AI 50 vs label 100
  - AI: Sebagian besar elemen JSA terlihat: identitas pekerjaan, langkah, bahaya, pengendalian, dan APD. Nama penanggung jawab serta persetujuan aktual tidak terisi; sesuai anchor, sekitar 5 dari 7 elemen tersedia. | kurang: Nama penanggung jawab atau pelaksana pekerjaan yang terisi; Tanda tangan/persetujuan aktual dari penyusun, pemeriksa, dan penyetuju
  - Label: 7/7 elemen ada: Job activity Instalasi Overhead Crane Station Dumai dan Station Duri, proyek EPC penggantian pipa minyak, nomor dokumen PMRK-EPC-00-HSE-JSA (tanggal kosong); 14 langkah; bahaya, risiko, akibat; tindakan pengendalian termasuk daftar APD; Person in charge/SPV; kolom Prepared by, Review by, Approved by (CM, Client Reps).
- `jsa_dev_027__jsa-pemancangan-hspd.pdf` (jsa): AI 50 vs label 100
  - AI: Sebagian besar elemen JSA tersedia, tetapi identitas lokasi serta tanggal/nomor dokumen tidak terisi dan kolom persetujuan tidak menunjukkan nama atau tanda tangan; sekitar 5/7 elemen terpenuhi. | kurang: Lokasi pekerjaan tidak terisi.; Tanggal atau nomor dokumen tidak terisi.; Nama/tanda tangan pihak yang menyusun, memeriksa, dan menyetujui tidak tercantum.
  - Label: 7/7 elemen ada: nama pekerjaan (Pemancangan pile HSPD) dan proyek (field nomor/tanggal/lokasi tersedia tetapi kosong), 13 langkah, kolom bahaya dan konsekuensi, rekomendasi keselamatan, daftar APD, Person In Charge (Robby F, Project Manager), serta blok Dibuat oleh/Diperiksa/Disetujui oleh dengan kolom Tanda Tangan.
- `jsa_dev_028__jsa-pemancangan-hspd-3.pdf` (jsa): AI 50 vs label 100
  - AI: Elemen utama JSA tersedia, termasuk langkah kerja, bahaya, pengendalian, dan APD. Namun, identitas pekerjaan tidak lengkap terisi, penanggung jawab tidak ditetapkan secara jelas, dan persetujuan/tanda tangan belum terisi; sesuai anchor kurang dua sampai tiga elemen. | kurang: Tanggal dan area kerja tidak terisi; Penanggung jawab pekerjaan yang ditetapkan secara jelas; Tanda tangan/persetujuan aktual dari penyusun, pemeriksa, atau penyetuju
  - Label: 7/7 elemen. Nama pekerjaan ada (kolom tanggal/proyek/area kosong), langkah-bahaya-risiko-pengendalian dalam tabel, APD khusus (sarung tangan las, apron las, kedok las), kolom 'Dibuat Oleh', persetujuan Pemimpin/HSE dan tanda tangan pelaksana tersedia tetapi kosong (dihitung ada). Halaman 4-8 adalah templat PJHA berbahasa Inggris yang kosong.
- `jsa_dev_035__jsa-penggalian.pdf` (jsa): AI 50 vs label 100
  - AI: Elemen inti JSA tersedia, tetapi identitas tidak lengkap, penanggung jawab tidak diisi, dan kolom persetujuan hanya berupa format tanpa tanda tangan. Sekitar 4–5 dari 7 elemen terpenuhi. | kurang: Lokasi, tanggal, atau nomor dokumen yang terisi; Nama penanggung jawab/pelaksana dan verifikator safeguard; Tanda tangan dan tanggal persetujuan yang telah diisi
  - Label: 7/7 elemen ada (template JSA gaya operator migas): deskripsi tugas Penggalian, organisasi PT UGMBMS (lokasi, tanggal, nomor PPHA/PTW masih kosong); langkah 1-3; bahaya; safeguard/mitigasi; APD yang diperlukan; kolom pekerja penanggung jawab pelaksanaan dan verifikasi safeguard, Company/Contractor Rep, Person Managing Control of Work, pernyataan anggota tim; kolom tanda tangan (kosong tetapi tersed
- `hse_plan_dev_006__hse-plan-8.pdf` (hse_plan): AI 75 vs label 50
  - AI: Sebagian besar elemen HSE Plan tercantum: identitas dan lingkup, organisasi serta tanggung jawab, program K3, APD/peralatan, tanggap darurat, dan pelaporan. HIRA disebutkan tetapi rincian/dokumen pendukung tidak terlihat; kebijakan K3L yang ditandatangani pimpinan juga tidak disertakan sebagai isi dokumen. | kurang: Teks kebijakan K3L yang ditandatangani pimpinan; Dokumen atau rincian HIRADC/HIRA yang dirujuk
  - Label: 6/8. Ada lembar pengesahan dan data proyek fitting out kantor PEPC, struktur organisasi HSE beserta tugas dan tanggung jawab, program (induksi, toolbox, HSE talk, inspeksi, kegiatan K3L, simulasi), APD dan APK, bagian tanggap darurat, serta pelaporan kecelakaan dan near miss dengan form NCR. Kebijakan K3L dan HIRADC hanya dirujuk sebagai lampiran A dan C yang tidak ada di dokumen (PDF hanya 10 hal

### Identifikasi Bahaya & Penilaian Risiko

- `hse_plan_dev_002__3e-rkk-rencana-keselamatan-kerja.pdf` (hse_plan): AI 75 vs label 50
  - AI: Bahaya diuraikan untuk banyak aktivitas dan disertai penilaian kemungkinan/keparahan serta tingkat risiko. Namun, risiko sisa tidak dicantumkan dan beberapa identifikasi masih berulang atau generik. | kurang: Penilaian risiko sisa setelah pengendalian; Identifikasi bahaya yang lebih spesifik untuk beberapa aktivitas
  - Label: Ada penilaian risiko terukur (kekerapan x keparahan, matriks E/H/M/L) di Tabel 1, tetapi bahaya sangat berulang ('Pekerja terkena alat-alat/benda tajam' hampir di semua baris) dan butir pekerjaan memuat item tidak relevan untuk gudang (cofferdam, pintu pengurasan, tebang pohon sawit, saluran). Tabel kedua lebih spesifik per pekerjaan (galian longsor, tersengat listrik, terjatuh dari ketinggian) te
- `hse_plan_dev_006__hse-plan-8.pdf` (hse_plan): AI 25 vs label 0
  - AI: Dokumen hanya menyatakan bahwa potensi bahaya perlu diidentifikasi dan HIRA dibuat terpisah. Tidak terlihat identifikasi bahaya spesifik per langkah kerja maupun penilaian risiko terukur dan risiko sisa. | kurang: Bahaya spesifik untuk langkah atau aktivitas pekerjaan; Matriks atau tingkat risiko kemungkinan x keparahan; Penilaian risiko sisa
  - Label: Tidak ada satu pun bahaya pekerjaan yang diuraikan. Bagian 5.1 hanya menyatakan bahaya terbesar akan diidentifikasi (lihat lampiran C) dan HIRA didokumentasikan terpisah; lampiran tidak ada. Anchor 0 (tidak ada bukti identifikasi bahaya di dokumen).
- `hse_plan_dev_007__hse-plan-k3-dyahpdf.pdf` (hse_plan): AI 25 vs label 0
  - AI: Dokumen hanya menyatakan bahwa potensi bahaya akan diidentifikasi dan rincian HIRADC dibuat terpisah. Tidak ditemukan bahaya spesifik per langkah kerja maupun penilaian tingkat risiko atau risiko sisa; ini paling sesuai dengan anchor identifikasi umum tanpa penilaian risiko. | kurang: Daftar bahaya spesifik yang terkait dengan langkah atau aktivitas pekerjaan.; Penilaian risiko terukur, misalnya matriks kemungkinan dan keparahan atau tingkat risiko.; Penilaian risiko sisa.
  - Label: Tidak ada identifikasi bahaya atau penilaian risiko yang tertulis. Bagian 5.1 hanya menyatakan bahaya terbesar harus diidentifikasi dan dituangkan dalam HIRADC terpisah (lampiran C, tidak disertakan). Bahaya hanya tersirat dari daftar APK dan APD. Sesuai anchor 0. Bila pembaca menganggap daftar APK per lokasi sebagai indikasi bahaya umum, bisa dibaca 25, tetapi tidak ada daftar bahaya yang eksplis
- `hse_plan_dev_009__hse-plan-pt-amka-persero.pdf` (hse_plan): AI 50 vs label 25
  - AI: Dokumen menjelaskan proses dan persyaratan IBPR/JSA serta menyebut penilaian probabilitas dan konsekuensi. Namun, cuplikan tidak menunjukkan contoh identifikasi bahaya per langkah kerja, matriks atau nilai risiko, maupun risiko sisa; penilaian aktual tidak dapat diverifikasi. | kurang: Identifikasi bahaya aktual yang spesifik untuk setiap langkah atau aktivitas; Matriks atau nilai/tingkat risiko untuk bahaya yang dinilai; Penilaian risiko sisa
  - Label: Dokumen hanya menjelaskan metode IBPR (probabilitas dan konsekuensi, langkah kerja dasar) dan merujuk 'Daftar Risiko' tetapi register IBPR proyek tidak dilampirkan. Tidak ada bahaya per langkah/aktivitas dan tidak ada penilaian risiko, matriks, atau risiko sisa. Bahaya hanya muncul tersirat sebagai daftar umum dalam aturan dan daftar pelanggaran (ketinggian, dekat air, alat berat, scaffolding, gal
- `hse_plan_dev_011__hse-plan-rencana-k3ll-pt-dian-bahari-sejati.pdf` (hse_plan): AI 50 vs label 25
  - AI: Dokumen menjelaskan proses identifikasi bahaya dan penilaian risiko, tetapi tidak menyajikan hasil penilaian spesifik untuk setiap langkah kerja dengan tingkat risiko terukur dan risiko sisa. Sesuai anchor, identifikasi masih berupa kerangka umum tanpa hasil penilaian risiko yang terlihat. | kurang: Bahaya dan penilaian risiko spesifik untuk tiap langkah/aktivitas; Matriks atau nilai tingkat risiko kemungkinan x keparahan; Penilaian risiko sisa
  - Label: Bab Analisis Bahaya hanya menjelaskan prosedur (partisipasi kru, risk levelling, hierarki pengendalian) tanpa satu pun daftar bahaya, penilaian risiko, atau matriks di badan dokumen (isi ada di Lampiran 10.x yang tidak tersedia). Hanya ada pernyataan umum bahwa setiap pekerjaan penuh bahaya dan daftar jenis pekerjaan ber-PTW. Skor 25.
- `hse_plan_dev_015__rencana-keselamatan-kerja-rkk-4.pdf` (hse_plan): AI 50 vs label 75
  - AI: Bahaya dan parameter likelihood serta severity dijelaskan, tetapi identifikasi yang terlihat tidak dirinci per langkah kerja dan tidak memuat hasil penilaian risiko terukur maupun risiko sisa. | kurang: Identifikasi bahaya spesifik untuk setiap langkah atau aktivitas pekerjaan.; Hasil penilaian risiko aktual berupa nilai atau tingkat risiko.; Penilaian risiko sisa.
  - Label: Berdasarkan PDF (hal. 5-8): Tabel B.1 memuat 12 aktivitas (pengukuran, mobilisasi, bowplank, galian, geomembran, pengecoran, pembesian, bekisting, lapis pondasi, pipa, listrik) dengan bahaya per aktivitas, dampak, kekerapan x keparahan = tingkat risiko, dan skala prioritas. Sebagian besar spesifik (longsor galian, papan acuan pengecoran tidak kuat, tertimpa besi), namun beberapa generik ('Pengguna

### Pengendalian Risiko & APD

- `hse_plan_dev_007__hse-plan-k3-dyahpdf.pdf` (hse_plan): AI 50 vs label 75
  - AI: Terdapat pengendalian berupa daftar APD, APK, pemeriksaan alat, dan persyaratan izin kerja. Namun, pengendalian tersebut tidak dipetakan secara konsisten ke bahaya spesifik per aktivitas, sehingga belum menunjukkan penerapan hierarki pengendalian untuk tiap bahaya. | kurang: Pemetaan pengendalian spesifik terhadap setiap bahaya dan langkah kerja.; Penerapan hierarki pengendalian yang ditunjukkan secara konsisten, termasuk pengendalian rekayasa dan administratif.; Penentua
  - Label: Pengendalian konkret dan berlapis walau tidak dipetakan per bahaya: matriks APD per kelompok pekerjaan (struktur, finishing, M/E; body harness, masker las, ear muff, sarung tangan las), matriks alat pengaman kerja per lokasi (railing, penutup lubang dan shaft, poly net, wing net, scaffolding akses, APAR), sertifikasi operator alat angkat, pengelolaan B3 (MSDS, rambu, spillage control), izin bekerj
- `hse_plan_dev_008__hse-plan-pekerjaan-pagar-pengaman-belakang-banua-patra-pertamina-ru-v-balikpapan.pdf` (hse_plan): AI 50 vs label 75
  - AI: Pengendalian tersedia, termasuk beberapa tindakan spesifik seperti pemeriksaan genset, gas test, dan APAR. Namun sebagian besar kontrol berupa imbauan umum; hierarki pengendalian tidak diterapkan secara konsisten dan APD tidak selalu dipasangkan secara spesifik dengan bahaya. | kurang: Pengendalian teknis/rekayasa dan eliminasi atau substitusi yang ditetapkan per bahaya; Penerapan hierarki pengendalian yang konsisten; Penetapan APD spesifik yang konsisten untuk tiap bahaya
  - Label: Kolom pencegahan memberi tindakan per bahaya: izin kerja disetujui HSSE RU V, JSA di toolbox meeting, fit to work/MCU, pemeriksaan alat oleh HSSE, gas test sebelum pengelasan, APAR di area cutting/las/genset, pengecekan kabel listrik dan optik bawah tanah sebelum menggali, jarak aman, didampingi safetyman, istirahat untuk kelelahan dan paparan panas, pemilahan limbah. APD dicantumkan per tahap (co
- `hse_plan_dev_009__hse-plan-pt-amka-persero.pdf` (hse_plan): AI 50 vs label 75
  - AI: Terdapat hierarki pengendalian, ketentuan APD untuk beberapa bahaya, dan kewajiban izin kerja. Namun, cuplikan tidak memperlihatkan pengendalian yang dipetakan secara konsisten ke setiap bahaya dan langkah pekerjaan; beberapa ketentuan masih berupa standar umum. | kurang: Pengendalian spesifik yang dipetakan untuk setiap bahaya dalam tiap langkah kerja; Prosedur khusus seperti LOTO atau gas test bila relevan dengan aktivitas
  - Label: Hierarki pengendalian dijabarkan (eliminasi, substitusi, engineering, administratif, APD) dan banyak kontrol spesifik: izin kerja wajib, full body harness di atas 1,8 m, life jacket dekat air, jarak aman alat berat, scaffolding berlabel/diinspeksi, flashback arrestor asetilen, penopang galian, pemantauan ruang terbatas, MSDS, batas kecepatan 15 km/jam, APD per bahaya (mata, kaki, tangan). Kekurang
- `hse_plan_dev_014__rencana-k3-7.pdf` (hse_plan): AI 75 vs label 50
  - AI: Sebagian besar bahaya yang ditampilkan memiliki tindakan pengendalian yang cukup spesifik, termasuk administratif, pengamanan lokasi, dan APD. Namun hierarki pengendalian tidak diterapkan secara konsisten, APD kadang hanya disebut umum, dan persyaratan izin kerja khusus tidak dijelaskan. | kurang: Penerapan hierarki pengendalian secara konsisten pada tiap bahaya; APD spesifik untuk seluruh bahaya yang relevan; Persyaratan izin kerja/prosedur khusus bila relevan
  - Label: Ada pengendalian per bahaya pada tabel (pelampung, tali pengaman, rambu, pagar pengaman, lampu) namun APD sebagian besar generik ('APD lengkap'), beberapa bahaya (tertimbun, terperosok, tertimpa, tertabrak truck mixer) tanpa kontrol yang terbaca, dan izin kerja khusus hanya disebut sebagai daftar generik. Anchor 50.
- `hse_plan_dev_015__rencana-keselamatan-kerja-rkk-4.pdf` (hse_plan): AI 50 vs label 75
  - AI: Terdapat beberapa pengendalian yang spesifik dan hierarki pengendalian dijabarkan, tetapi pengendalian tidak dipetakan secara konsisten untuk setiap bahaya dan sebagian masih berfokus pada APD. | kurang: Pengendalian spesifik dan dapat dilaksanakan untuk setiap bahaya atau langkah kerja.; Persyaratan izin kerja/prosedur khusus seperti PTW atau LOTO bila relevan.
  - Label: Berdasarkan PDF: kolom pengendalian Tabel B.1 per aktivitas, mencakup rekayasa/administratif (pagar pengaman, rambu, petugas pengatur lalu lintas, pelindung gigi/rantai mixer, tangga di samping galian) dan APD (helm, sepatu bot, sarung tangan, kacamata, masker, safety rope), serta hirarki pengendalian dijelaskan di hal. 9. Pengendalian spesifik pada galian, pengecoran, pembesian, bekisting, tetapi
- `jsa_dev_001__027jsa-hydrotest-rev.pdf` (jsa): AI 75 vs label 100
  - AI: Sebagian besar pengendalian dapat dilaksanakan dan mencakup tindakan administratif, pengamanan area, serta APD spesifik. Pengendalian tidak konsisten untuk semua bahaya dan hierarki pengendalian tidak diterapkan secara jelas pada tiap bahaya. | kurang: Penerapan hierarki pengendalian yang konsisten dan jelas untuk setiap bahaya; Pengendalian spesifik untuk beberapa bahaya yang belum teruraikan dengan memadai
  - Label: Pengendalian spesifik per bahaya dan multi tingkat: gas test, fire blanket dan APAR, LOTO valve, palu tembaga non-spark, tools diikat di ketinggian, platform dengan handrail, training kerja ketinggian dan full body harness, 3 point contact, standby saat pengisian air dengan pressure gauge, barikade dan radius aman saat pressurize, earmuff saat venting, debriefing manual handling, material diturunk

### Kepatuhan Regulasi & Standar

- `jsa_dev_008__jsa-034-pemasangan-scaffolding-9.pdf` (jsa): AI 0 vs label 50
  - AI: Tidak ditemukan rujukan regulasi atau standar spesifik maupun persyaratan kompetensi atau sertifikasi personel/peralatan. | kurang: Rujukan regulasi atau standar K3 yang spesifik; Persyaratan kompetensi atau sertifikasi personel/peralatan
  - Label: Tidak ada rujukan regulasi atau standar. Hanya persyaratan ijin bekerja di ketinggian dan inspeksi serta tagging (KIP) body harness; tidak ada persyaratan kompetensi personel spesifik. Dinilai 50 (persyaratan administratif umum tanpa rujukan spesifik).
- `jsa_dev_023__jsa-land-clearing-area.pdf` (jsa): AI 0 vs label 50
  - AI: Tidak ditemukan rujukan regulasi atau standar yang spesifik maupun persyaratan kompetensi atau sertifikasi personel dan peralatan. | kurang: Rujukan regulasi atau standar yang relevan; Persyaratan kompetensi atau sertifikasi personel/peralatan
  - Label: Tidak ada rujukan regulasi atau standar bernomor. Hanya rujukan umum ke 'aturan pekerjaan di area onshore COPI', PTW/PJSM, dan 'sesuai KIUR'; tidak ada persyaratan kompetensi/sertifikasi personel atau alat yang spesifik.
- `hse_plan_dev_002__3e-rkk-rencana-keselamatan-kerja.pdf` (hse_plan): AI 100 vs label 75
  - AI: Dokumen merujuk regulasi secara spesifik, termasuk PP No. 50 Tahun 2012, dan mensyaratkan tenaga kerja bersertifikat serta operator memiliki Surat Izin Operasi.
  - Label: Rujukan regulasi spesifik dan relevan (UU 2/2017, UU 13/2003, PP 50/2012, Permenaker PER.05/MEN/1996, Permen PU 05/PRT/M/2014). Kompetensi hanya sebagian spesifik (SIO operator alat berat, SIM driver, 'tenaga kerja kompeten bersertifikat'); bagian Kompetensi (C.2) kosong dan tidak ada persyaratan Ahli K3. Karena ragu antara 75 dan 100, dipilih 75.
- `hse_plan_dev_005__draft-hsse-plan-rev-2-2019-rahma-mandiri.pdf` (hse_plan): AI 75 vs label 50
  - AI: Ada rujukan spesifik pada ISO 45001:2018 dalam daftar pelatihan dan kompetensi Ahli K3 Umum/Operator HSE Migas. Namun, tidak terlihat daftar regulasi yang menjadi acuan kepatuhan atau persyaratan sertifikasi yang ditetapkan secara spesifik untuk pekerjaan/peralatan. | kurang: Rujukan kepatuhan yang jelas pada regulasi/standar seperti UU 1/1970, PP 50/2012, atau standar klien; Persyaratan sertifikasi/kompetensi personel dan peralatan yang ditetapkan secara spesifik
  - Label: Tidak ada rujukan regulasi bernomor. Hanya kompetensi petugas HSSE (Ahli K3 Umum, sertifikasi Pusdiklat Migas) dan sebutan ISO 45001 sebagai judul pelatihan; kompetensi pekerja lain generik; tidak ada SIO/riksa uji alat (50).
- `hse_plan_dev_008__hse-plan-pekerjaan-pagar-pengaman-belakang-banua-patra-pertamina-ru-v-balikpapan.pdf` (hse_plan): AI 75 vs label 50
  - AI: Persyaratan kompetensi disebut spesifik melalui pelatihan/sertifikat AK3 Umum. Namun, rujukan regulasi atau standar K3 dengan nomor/nama spesifik tidak ditemukan. | kurang: Rujukan spesifik seperti UU 1/1970, PP 50/2012, Permenaker, ISO 45001, atau standar klien; Persyaratan sertifikasi/riksa uji peralatan secara spesifik
  - Label: Tidak ada rujukan regulasi bernomor atau bernama (UU, PP, Permenaker) selain pernyataan umum 'mematuhi segala peraturan dan perundangan' dan acuan umum 'peraturan perundangan Tata Cara Pengemasan Limbah B3'. Ada acuan ke standar klien (standar PT Pertamina RU V, SIKA, MCU/DCU, form KK2 ke Depnaker 2x24 jam) dan sertifikat Ahli K3 Umum petugas HSE di CV, tetapi tidak sebagai persyaratan kompetensi/
- `hse_plan_dev_010__hse-plan-pt-bgm.pdf` (hse_plan): AI 100 vs label 75
  - AI: Dokumen menyebut standar secara spesifik dan mensyaratkan sertifikat kompetensi yang masih berlaku bagi personel terkait. Persyaratan kelayakan peralatan juga dinyatakan, meskipun jenis sertifikat peralatan tidak dirinci. | kurang: Jenis sertifikasi atau riksa uji peralatan tertentu tidak disebut secara spesifik.
  - Label: Standar disebut spesifik (OHSAS 18001:2007, AS/NZS 4360:2004, ANSI/ISEA Z89.1, ASTM F2413, EN ISO 20345, EN 166). Tidak ada UU 1/1970, PP 50/2012, atau Permenaker. Persyaratan kompetensi dan sertifikasi bersifat umum ('sertifikat kompetensi yang masih berlaku', SIM sesuai unit, defensive driving), dan Lampiran 4 kosong. Maka satu sisi spesifik dan sisi lain umum: 75.

### Kesiapsiagaan Tanggap Darurat

- `hse_plan_dev_011__hse-plan-rencana-k3ll-pt-dian-bahari-sejati.pdf` (hse_plan): AI 75 vs label 50
  - AI: Prosedur mencakup skenario darurat yang relevan bagi kapal, latihan terjadwal, peninjauan setelah latihan, serta rujukan kontak dan rumah sakit. Namun, rincian sarana dan pengaturan di lokasi seperti titik kumpul, jalur evakuasi, APAR, dan P3K tidak dijelaskan secara memadai. | kurang: Jalur evakuasi dan titik kumpul yang ditentukan; Rincian ketersediaan atau penempatan APAR dan P3K untuk tanggap darurat
  - Label: Ada daftar skenario yang relevan dengan operasi kapal (kebakaran, meninggalkan kapal, orang jatuh ke laut, evakuasi medis, SAR, pencemaran), jadwal latihan yang disetujui DPA/CSO dengan review Nakhoda, peran HSE Officer untuk organisasi darurat dan tim pemadam, serta peralatan medis dan rumah sakit rujukan. Namun langkah prosedur, nomor kontak, evakuasi/titik kumpul tidak diuraikan (hanya rujukan 
- `hse_plan_dev_019__rencana-keselematan-kerja-rkk.pdf` (hse_plan): AI 50 vs label 75
  - AI: Terdapat prosedur penanganan kecelakaan dan kebakaran, P3K, APAR, serta penyebutan fungsi kedaruratan. Namun, sarana dan pengaturan penting lainnya belum tampak, sehingga belum memenuhi anchor prosedur dengan sebagian besar sarana kesiapsiagaan. | kurang: Kontak darurat; Jalur evakuasi dan titik kumpul; Latihan atau drill tanggap darurat; Skenario darurat spesifik pekerjaan dan peran tim yang terperinci
  - Label: Ada flow chart safety plan (kecelakaan ringan/berat/meninggal), langkah penanganan kecelakaan dan kebakaran, tabel penanganan P3K per jenis cedera (perdarahan, keracunan, luka bakar, gigitan ular, sengatan lebah, panas), unit P3K/Emergency/Kebakaran di bagan organisasi, isi kotak P3K, APAR, life jacket, alat komunikasi. Tidak ada kontak darurat bernomor (hanya contoh rambu 119), jalur evakuasi/tit
- `hse_plan_dev_022__rk3k-57.pdf` (hse_plan): AI 50 vs label 75
  - AI: Ada penanggung jawab kedaruratan, tugas koordinasi, rencana tanggap darurat, diagram alir bahaya kebakaran, serta program pelatihan tanggap darurat dan P3K. Namun, sarana dan instruksi operasional darurat yang terlihat belum mencakup sebagian besar rincian yang diharapkan. | kurang: Kontak darurat; Jalur evakuasi dan titik kumpul; APAR atau sarana pemadam yang disebut secara spesifik; Skenario dan instruksi rescue yang spesifik terhadap pekerjaan
  - Label: Ada tim Emergency/Kedaruratan, P3K, dan Kebakaran dengan tugas dan tanggung jawab, rasio kotak P3K 1 per 25 pekerja, jadwal pelatihan Tanggap Darurat, serta dua diagram alir keadaan darurat (kebakaran dan kecelakaan) pada hal. 10 yang berupa gambar dan tidak ada di teks ekstraksi (alarm, pemadaman dengan APAR, rumah sakit/klinik, pelaporan formulir). Kekurangan: skenario generik (belum spesifik ja
- `jsa_dev_014__jsa-fabrikasi-support.pdf` (jsa): AI 50 vs label 25
  - AI: Ada beberapa instruksi terkait kejadian tertentu, seperti penyediaan APAR untuk pengelasan dan penanganan iritasi mata. Namun, tidak ada prosedur tanggap darurat, peran, kontak, jalur evakuasi, titik kumpul, atau latihan. | kurang: Prosedur dan peran tanggap darurat; Kontak darurat, jalur evakuasi, dan titik kumpul; Rencana penyelamatan atau drill; Instruksi darurat khusus untuk risiko tabung gas dan kebakaran
  - Label: Hanya APAR dan karung goni saat pengelasan/pengecatan, serta instruksi pertolongan pertama mata perih dan menghirup udara segar. Tidak ada kontak darurat, titik kumpul, P3K, atau prosedur darurat. Anchor 25.
- `jsa_dev_021__jsa-install-pipe-rack.pdf` (jsa): AI 50 vs label 25
  - AI: Ada sarana pencegahan kebakaran seperti APAR, fire hose, dan fire blanket, tetapi tidak ditemukan prosedur tanggap darurat atau pengaturan peran dan evakuasi. | kurang: Prosedur tanggap darurat dan skenario darurat spesifik pekerjaan; Kontak darurat, jalur evakuasi, dan titik kumpul; Tim/peran penanggung jawab darurat dan latihan (drill); Instruksi rescue plan atau r
  - Label: Hanya perlengkapan pemadam untuk kerja panas (fire blanket, fire hose terhubung hydrant, APAR berfungsi) dan area radiografi dikosongkan. Tidak ada kontak darurat, titik kumpul, rescue plan, atau prosedur darurat. Anchor 25.
- `jsa_dev_022__jsa-install-shelter.pdf` (jsa): AI 50 vs label 25
  - AI: Ada penyebutan sarana pertolongan pertama dan APAR, tetapi prosedur tanggap darurat, kontak darurat, jalur atau titik kumpul, peran tim, dan instruksi rescue terkait pekerjaan tidak ditemukan. | kurang: Prosedur tanggap darurat dan skenario sesuai pekerjaan; Kontak darurat, jalur evakuasi, dan titik kumpul; Peran atau penanggung jawab tanggap darurat serta rencana rescue atau drill
  - Label: Hanya disinggung sekilas: 'Standby Peralatan First Aid di area kerja', 'Sediakan First Aid Kit dan paramedic', dan kotak FIRE EXTINGUISHER dicentang. Tidak ada rescue plan kerja ketinggian, kontak darurat, atau titik kumpul. Anchor 25.

