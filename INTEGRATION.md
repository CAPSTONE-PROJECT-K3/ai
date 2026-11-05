# Menjalankan frontend, backend, dan AI (lokal)

Alur: React → Laravel → scoring/plagiarisme. Browser tidak menerima secret AI atau API key.

## Konfigurasi

- `ai-scoring/.env`: salin `.env.example`; isi `LLM_API_KEY` dan `AI_SERVICE_SECRET`.
- `plagiarism/.env`: salin `.env.example`; isi `OPENROUTER_API_KEY` dan `AI_SERVICE_SECRET`.
- `backend/.env`: `SCORING_AI_ENDPOINT=http://127.0.0.1:8002/v1/score`,
  `PLAGIARISM_AI_ENDPOINT=http://127.0.0.1:8001/v1/plagiarism/check`.
  Masing-masing `SCORING_AI_TOKEN` / `PLAGIARISM_AI_TOKEN` harus sama dengan secret layanan terkait.
- `frontend/.env`: salin `.env.example` bila API tidak memakai alamat default `http://localhost:8000/api`.
- Untuk antrean database: `QUEUE_CONNECTION=database`, `DB_QUEUE_RETRY_AFTER=450`
  (harus lebih besar dari timeout job plagiarisme 400 detik).

## Layanan (terminal terpisah, dari root workspace)

```bash
cd ai/ai-scoring
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8002
```

```bash
cd ai/plagiarism
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m uvicorn main:app --app-dir src --host 127.0.0.1 --port 8001
```

Model embedding membutuhkan unduhan pertama. Kedua layanan menyediakan `/health`;
health bukan bukti bahwa akses provider LLM berhasil.

```bash
cd backend
php artisan config:clear
php artisan serve --host=127.0.0.1 --port=8000
```

```bash
cd backend
php artisan queue:work --timeout=400
```

```bash
cd frontend
npm run dev
```

## Uji alur

1. Login sebagai auditor yang ditugaskan. Buka Penilaian AI (`/hse/pengajuan/ai`).
2. Pengajuan harus berada di tahap `EVALUATION`, mempunyai template aktif berbobot total 100,
   dan memenuhi validasi dokumen backend. Tekan Jalankan AI.
3. Hasil tersimpan sebagai DRAFT. Buka hasil, cek skor/kriteria, lalu setujui sebagai auditor.
   Persetujuan AI bukan keputusan kelayakan akhir.
4. Dari daftar yang sama, buka Plagiarisme, pilih dokumen, lalu Periksa Dokumen.
   Halaman mengambil status PENDING/PROCESSING hingga COMPLETED atau FAILED.
5. Uji layanan mati/secret salah: UI harus menampilkan error, bukan hasil contoh.

Backend membuat record pengecekan terlebih dahulu, lalu mengirim multipart `plagiarism_check_id`,
`version_id`, dan `file` ke AI. AI wajib mengembalikan kedua ID sebagai integer di `data`;
backend menolak hasil jika ID hilang atau tidak cocok. Deploy backend dan AI bersama
serta restart queue worker karena kontrak ini wajib di kedua layanan.

Plagiarisme masih membandingkan korpus lima HSE Plan. `matched_version_id` bernilai null
karena dokumen korpus tidak mempunyai ID versi database. UI menampilkan hanya ringkasan
hasil yang disimpan backend, bukan temuan contoh. Halaman manual yang dibuka dari hasil AI memakai draft backend. Integrasi halaman lain dijelaskan di `frontend/docs/integration-status.md`.

## Tes tanpa API berbayar

```bash
node --test frontend/tests/aiService.test.mjs
python3 -m unittest discover -s ai/plagiarism/tests -v
cd backend
php artisan test --filter='AiScoringApiTest|PlagiarismAiClientTest|PlagiarismCheckApiTest'
```

Tes Python kontrak memakai pengganti dependensi; tes ini tidak membuktikan runtime
FastAPI, ekstraksi PDF, model embedding, atau koneksi provider berfungsi.

## Review AI dan evaluasi manual

Sebelum memakai tombol Tolak Hasil AI / Kirim ke Evaluasi Manual, jalankan dari `backend`:

```bash
php artisan migrate --path=database/migrations/2026_11_06_000001_add_ai_rejection_to_evaluations.php --force
```

Penolakan membutuhkan alasan dan disimpan di `rejected_at` / `rejection_note`, dengan
jejak audit `REJECT_AI_SCORING`. Evaluasi tersebut tetap draft yang tidak dapat disetujui;
skornya tidak ikut skor final. Penilaian ulang AI akan mengganti draft dan menghapus tanda
penolakan lama, sementara jejak audit tetap tersimpan.
Kedua tombol membuka draft HUMAN kosong atau melanjutkan draft milik auditor yang sama.
Nilai manual tidak disalin dari AI. Halaman manual menyimpan skor melalui endpoint update,
dan tombol Selesaikan memindahkan pengajuan ke FINAL_REVIEW setelah validasi backend.
