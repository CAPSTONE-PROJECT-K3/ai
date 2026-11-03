"""Layanan HTTP auto-scoring. Dipanggil oleh backend Laravel, bukan langsung oleh frontend."""

from __future__ import annotations

import base64
import binascii
import hmac
import time
from functools import lru_cache

from fastapi import Depends, FastAPI, Header, HTTPException

from app.common.extract import ExtractionError, extract_pdf
from app.common.llm_client import LlmClient, LlmError, create_client
from app.config import Settings, get_settings
from app.scoring.pipeline import DocumentInput, ScoringFailed, score_documents
from app.scoring.prompts import LATEST
from app.scoring.rubric import build_criterion
from app.scoring.schema import ScoreRequest, ScoreResponse

MAX_DOCUMENT_BYTES = 20 * 1024 * 1024

app = FastAPI(title="CSMS AI Auto-Scoring", version="1.0.0")


@lru_cache
def _shared_client(settings: Settings) -> LlmClient:
    # Satu klien (dan connection pool httpx) dipakai bersama oleh semua request.
    return create_client(settings)


def get_llm(settings: Settings = Depends(get_settings)) -> LlmClient:
    try:
        return _shared_client(settings)
    except LlmError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


def verify_secret(
    x_ai_service_secret: str | None = Header(default=None), settings: Settings = Depends(get_settings)
) -> None:
    if not settings.service_secret:
        raise HTTPException(status_code=503, detail="AI_SERVICE_SECRET belum diatur")
    if not x_ai_service_secret or not hmac.compare_digest(x_ai_service_secret, settings.service_secret):
        raise HTTPException(status_code=401, detail="Secret layanan tidak valid")


@app.get("/health")
def health(settings: Settings = Depends(get_settings)) -> dict:
    return {"status": "ok", "provider": settings.llm_provider, "model": settings.llm_model, "prompt_version": LATEST}


@app.post("/v1/score", response_model=ScoreResponse, dependencies=[Depends(verify_secret)])
def score(
    request: ScoreRequest,
    settings: Settings = Depends(get_settings),
    llm: LlmClient = Depends(get_llm),
) -> ScoreResponse:
    criterion_ids = [criterion.criterion_id for criterion in request.criteria]
    if len(set(criterion_ids)) != len(criterion_ids):
        raise HTTPException(status_code=422, detail="criterion_id duplikat pada daftar kriteria")

    started = time.perf_counter()
    documents: list[DocumentInput] = []
    skipped: list[dict] = []

    for index, document in enumerate(request.documents, start=1):
        try:
            content = base64.b64decode(document.content_base64, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise HTTPException(status_code=422, detail=f"content_base64 {document.file_name} tidak valid") from exc
        if len(content) > MAX_DOCUMENT_BYTES:
            raise HTTPException(status_code=413, detail=f"{document.file_name} melebihi 20 MB")

        try:
            extracted = extract_pdf(content)
        except ExtractionError as exc:
            skipped.append({"file_name": document.file_name, "reason": str(exc)})
            continue
        if extracted.is_scanned:
            skipped.append({"file_name": document.file_name, "reason": extracted.warnings[0]})
            continue

        documents.append(
            DocumentInput(
                document_id=f"d{index}",
                source_id=document.document_id,
                document_type=document.document_type,
                file_name=document.file_name,
                pages=extracted.pages,
                warnings=extracted.warnings,
            )
        )

    if not documents:
        raise HTTPException(
            status_code=422,
            detail={"message": "Tidak ada dokumen yang teksnya dapat dibaca", "skipped_documents": skipped},
        )
    extraction_sec = round(time.perf_counter() - started, 3)

    criteria = [
        build_criterion(item.criterion_id, item.name, item.weight, item.description) for item in request.criteria
    ]

    try:
        outcome = score_documents(
            documents,
            criteria,
            llm,
            max_context_tokens=settings.max_context_tokens,
            max_validation_retries=settings.max_validation_retries,
        )
    except LlmError as exc:
        raise HTTPException(status_code=504 if "batas waktu" in str(exc) else 502, detail=str(exc)) from exc
    except ScoringFailed as exc:
        raise HTTPException(status_code=502, detail={"message": str(exc), "attempts": exc.attempts}) from exc

    outcome.raw_response["submission_id"] = request.submission_id
    outcome.raw_response["template_id"] = request.template_id
    outcome.raw_response["skipped_documents"] = skipped
    outcome.raw_response["extraction_sec"] = extraction_sec

    return ScoreResponse(
        result=outcome.result,
        raw_response=outcome.raw_response,
        model_name=outcome.model_name,
        model_version=outcome.model_version,
        inference_duration_sec=round(outcome.inference_duration_sec + extraction_sec, 3),
        score=outcome.score,
        recommendation_level=outcome.recommendation_level,
    )
