# ai-scoring: Layanan Auto-Scoring Dokumen K3LL (AI1)

Layanan Python (FastAPI) yang menilai HSE Plan dan JSA kontraktor memakai LLM (GPT-6 Luna lewat OpenRouter) berdasarkan rubrik
`rubric/RUBRIK.md`. Layanan ini dipanggil oleh backend Laravel, dan hasilnya disimpan sebagai draft evaluasi AI
yang harus disetujui Petugas Safety (human-in-the-loop). Panduan untuk agen/kontributor ada di `AGENTS.md`.

## Menyiapkan

```bash
py -3.12 -m venv .venv
```

```bash
.venv/Scripts/python.exe -m pip install -r requirements.txt
```

Salin `.env.example` menjadi `.env`, lalu isi `LLM_API_KEY` (key OpenRouter) dan `AI_SERVICE_SECRET` (string acak,
nilainya sama dengan `AI_SERVICE_SECRET` di `.env` backend).

## Menjalankan layanan

```bash
.venv/Scripts/python.exe -m uvicorn app.main:app --port 8001
```

- `GET /health`: status, model, dan versi prompt.
- `POST /v1/score`: header `X-AI-Service-Secret`; body `{submission_id, template_id, criteria[], documents[]}`.
  Hasilnya `result` (bentuk persis argumen `saveAiDraft`), `raw_response`, `model_name`, `model_version`,
  `inference_duration_sec`, `score`, dan `recommendation_level`. Skema lengkap ada di `app/scoring/schema.py`
  dan di `/docs` (Swagger) saat layanan berjalan.

Integrasi ke Laravel ada di `integration/laravel/README.md`.

## Tes

```bash
.venv/Scripts/python.exe -m pytest -q
```

Tes tidak memanggil API berbayar. LLM diganti `FakeLlmClient` dan HTTP diganti `httpx.MockTransport`.

## Evaluasi pada dataset

```bash
.venv/Scripts/python.exe -m scripts.extract_dataset --save
```

```bash
.venv/Scripts/python.exe -m scripts.build_labels
```

```bash
.venv/Scripts/python.exe -m eval.run_eval --split dev --prompt v1
```

```bash
.venv/Scripts/python.exe -m eval.error_analysis --run <nama-run>
```

Laporan ditulis ke `eval/reports/`. Label referensi dibuat oleh sub-agent Claude Sonnet, bukan penilai HSE
manusia. Lihat `labels/LABELING_GUIDE.md`.
