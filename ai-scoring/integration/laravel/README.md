# Integrasi Auto-Scoring ke Backend Laravel

Panduan ini untuk **Backend (Dimas)**, dengan satu bagian untuk **Frontend (Michael)**. Folder `backend/`
sengaja tidak diubah langsung oleh AI1. Semua perubahan ada di patch ini.

## Isi patch

`ai-scoring-integration.patch` menambah dan mengubah file berikut:

| File | Perubahan |
|---|---|
| `app/Http/Controllers/Api/AiEvaluationController.php` | Baru. `POST /api/submissions/{id}/evaluations/ai` |
| `app/Services/AiScoring/AiScoringClient.php` | Baru. Klien HTTP ke layanan `ai-scoring` |
| `app/Services/AiScoring/AiScoringException.php` | Baru |
| `app/Services/AiScoring/SubmissionDocumentSource.php` | Baru. Interface sumber PDF pengajuan |
| `app/Services/AiScoring/ErdSubmissionDocumentSource.php` | Baru. Implementasi berdasarkan tabel ERD (lihat "Ketergantungan") |
| `app/Providers/AppServiceProvider.php` | Binding `SubmissionDocumentSource` |
| `config/services.php` | Blok `ai_scoring` |
| `routes/api.php` | Satu route baru |
| `.env.example` | `AI_SERVICE_URL`, `AI_SERVICE_SECRET`, `AI_SERVICE_TIMEOUT`, `AI_SERVICE_DOCUMENT_DISK` |
| `tests/Feature/AiEvaluationTest.php` | 5 tes Pest (`Http::fake`, tanpa memanggil AI sungguhan) |

Tidak ada dependensi Composer baru, dan `EvaluationResultService::saveAiDraft` tidak diubah.

Status verifikasi (3 Nov 2026): patch diterapkan ke salinan `backend/`, lalu seluruh suite Pest dijalankan dan
**36/36 lolos** (30 tes lama + 6 tes baru). Pint juga lolos. Layanan `ai-scoring` sudah diuji ujung-ke-ujung
lewat HTTP dengan satu PDF JSA asli: 200 OK, 39,5 detik.

## Cara menerapkan

Dari folder `backend/`:

```bash
patch -p1 < ../ai-scoring/integration/laravel/ai-scoring-integration.patch
```

Kalau sudah memakai git, bisa juga:

```bash
git apply -p1 ../ai-scoring/integration/laravel/ai-scoring-integration.patch
```

Lalu tambahkan ke `.env` backend. Nilai secret harus sama dengan `AI_SERVICE_SECRET` di `ai-scoring/.env`.

```env
AI_SERVICE_URL=http://127.0.0.1:8001
AI_SERVICE_SECRET=<string acak panjang>
AI_SERVICE_TIMEOUT=300
AI_SERVICE_DOCUMENT_DISK=public
```

Jalankan layanan AI (dari folder `ai-scoring/`):

```bash
.venv/Scripts/python.exe -m uvicorn app.main:app --port 8001
```

## Alur endpoint

`POST /api/submissions/{id}/evaluations/ai`, tanpa body, dipanggil oleh Petugas Safety yang ditugaskan:

0. Endpoint memakai `Cache::lock` per pengajuan. Klik ganda selagi penilaian berjalan mendapat 409, sehingga
   LLM tidak dipanggil dua kali. Endpoint juga menaikkan `set_time_limit` ke `AI_SERVICE_TIMEOUT + 30` detik.
   Cache store harus mendukung lock (`file`, `database`, dan `redis` mendukung).
1. 401 bila belum login. 403 bila bukan `auditor` atau tidak punya penugasan aktif (`PENDING`/`IN_PROGRESS`)
   pada pengajuan itu. 404 bila pengajuan tidak ada. 409 bila status pengajuan bukan `EVALUATION`.
2. Mengambil template aktif (versi tertinggi) untuk `job_type_id` pengajuan, lalu kriterianya beserta bobot
   (`evaluation_template_criteria` + `evaluation_criteria`).
3. Mengambil PDF versi terbaru tiap dokumen pengajuan lewat `SubmissionDocumentSource`.
4. Memanggil `POST {AI_SERVICE_URL}/v1/score` dengan header `X-AI-Service-Secret`.
5. Menyimpan hasil lewat `EvaluationResultService::saveAiDraft(...)` sebagai `DRAFT`, lengkap dengan audit log
   `AI_SCORING`.
6. Mengembalikan 201 dengan `evaluation_id`, `score`, `confidence` (0–1), `recommendation`, dan `details[]`.

Error dari layanan AI diteruskan dengan pesan yang jelas: 503 bila layanan belum dikonfigurasi atau tidak bisa
dihubungi, 422 bila dokumen tidak terbaca (misalnya hasil scan), 502 bila keluaran LLM tetap tidak valid.

Persetujuan tetap lewat endpoint yang sudah ada: `PUT /api/evaluations/{id}/approve`.

## Ketergantungan yang perlu diselesaikan Backend

1. **Tabel dokumen belum ada.** `ErdSubmissionDocumentSource` membaca `submission_documents`, `document_types`,
   dan `document_versions` sesuai ERD proposal (kolom `submission_document_id`, `document_type_id`, `name`,
   `category`, `version_no`, `file_name`, `file_path`). Kalau migrasinya nanti berbeda, cukup ubah kelas itu.
   Interface-nya tidak perlu diubah.
2. **Kriteria AI perlu diisi sebagai master data.** Layanan AI mengenali 5 kriteria rubrik berdasarkan namanya
   (lihat `ai-scoring/rubric/RUBRIK.md`). Template AI untuk tiap jenis pekerjaan sebaiknya berisi kelima
   kriteria ini dengan bobot totalnya 100:

   ```sql
   INSERT INTO evaluation_criteria (name, evaluation_type, description, is_active) VALUES
   ('Kelengkapan Dokumen', 'AI', 'Keberadaan elemen wajib HSE Plan/JSA', true),
   ('Identifikasi Bahaya & Penilaian Risiko', 'AI', 'Bahaya spesifik per langkah dan penilaian risiko', true),
   ('Pengendalian Risiko & APD', 'AI', 'Hierarki pengendalian, APD sesuai bahaya, izin kerja', true),
   ('Kepatuhan Regulasi & Standar', 'AI', 'Rujukan regulasi/standar dan sertifikasi personel', true),
   ('Kesiapsiagaan Tanggap Darurat', 'AI', 'Prosedur dan sarana tanggap darurat', true);
   -- bobot di evaluation_template_criteria: 20, 25, 25, 15, 15
   ```

   Kriteria dengan nama lain tetap dinilai memakai nama dan deskripsinya, tetapi dengan skala umum yang kurang
   presisi.
3. **`saveAiDraft` mewajibkan semua kriteria template.** Kalau satu template mencampur kriteria `HUMAN`
   (misalnya pengamatan lapangan) dengan kriteria AI, AI ikut diminta menilai kriteria lapangan itu. Pilihannya:
   pisahkan template AI dan manual, atau ubah `saveAiDraft` agar hanya memakai kriteria `evaluation_type` `AI`
   atau `NULL` (bobotnya dinormalisasi ulang). Keputusannya ada di Backend.
4. **Request lama.** Satu dokumen butuh ±28–40 detik. Endpoint sudah memanggil `set_time_limit`, tetapi
   timeout di depan PHP juga harus cukup panjang: `proxy_read_timeout` atau `fastcgi_read_timeout` di Nginx,
   timeout axios di frontend, dan timeout Supabase pooler bila ada. Solusi jangka panjang (Sprint 5) adalah queue
   job. Saat itu `saveAiDraft` perlu menerima ID pengguna secara eksplisit, karena `audit_logs.user_id` NOT NULL
   dan `auth()->id()` bernilai kosong di dalam job.

## Untuk Frontend (Michael)

Saat ini `frontend/src/services/aiService.js` memanggil `POST /api/ai/evaluate` dan
`/submissions/{id}/ai-approval`, padahal kedua route itu tidak ada. Gantinya:

| Aksi | Endpoint |
|---|---|
| Jalankan AI | `POST /api/submissions/{submissionId}/evaluations/ai` |
| Lihat hasil | `GET /api/evaluations/{evaluationId}` (tambahkan `?include_raw=1` untuk temuan & bukti) |
| Setujui | `PUT /api/evaluations/{evaluationId}/approve` dengan body `{ "note": "..." }` |
| Tolak / kirim ke manual | Belum ada endpoint. Sepakati dengan Backend |

Pemetaan ke UI `DetailPenilaianAI.jsx`:

- `confidence` bernilai 0–1. Tampilkan sebagai `Math.round(confidence * 100) + "%"`.
- `details[]` menjadi kartu aspek: `name`, `score`, `note` (deskripsi), dan label status dari skor
  (100 Sangat Baik, 75 Baik, 50 Cukup, 25 Kurang, 0 Tidak Ada).
- Temuan dan kutipan bukti ada di `raw_response.llm_output.findings` dan `raw_response.llm_output.criteria[].evidence`
  (butuh `include_raw=1`).
- Sejak 7 Nov 2026, `note` setiap kriteria di bawah 100 (termasuk skor 75) berisi
  `"Agar mencapai 100, perbaiki: (1) …; (2) …."`, dan `recommendation` menyebut semua kriteria < 100 beserta
  potensi kenaikan poinnya. Versi terstruktur ada di `raw_response.improvement_plan[]`
  (`criterion_id`, `name`, `score`, `weight`, `potential_gain`, `issues[]`, `target`), sudah urut dari dampak
  terbesar.
- **Usulan untuk Frontend:** `aiService.js` (`findings`) saat ini hanya memasukkan `risk_flag` selain `NONE`/`LOW`,
  jadi kriteria bernilai 75 tidak muncul di "Temuan & Anomali Utama AI". Ganti filternya menjadi `item.score < 100`
  supaya semua kekurangan tampil. Halaman hasil kontraktor (`SubmissionResults`) juga belum menampilkan `details[].note`.
- Hapus fallback ke data mock saat request gagal. Kalau dibiarkan, UI terlihat berhasil padahal backend mati.
