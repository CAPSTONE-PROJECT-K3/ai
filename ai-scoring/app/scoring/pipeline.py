"""Orkestrasi auto-scoring: chunking → chunk matching → prompt → LLM → validasi/retry → hasil saveAiDraft."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field

from app.common.chunk import chunk_document
from app.common.extract import PageText
from app.common.llm_client import LlmClient
from app.scoring.match import select_context
from app.scoring.prompts import LATEST, get_prompt
from app.scoring.rubric import Criterion, recommendation_level, risk_flag, weighted_score
from app.scoring.schema import LlmCriterionResult
from app.scoring.validate import OutputValidationError, ValidatedOutput, parse_json, validate_output

logger = logging.getLogger("ai_scoring")

LEVEL_LABELS = {"QUALIFIED": "Lulus", "CONDITIONAL": "Lulus Bersyarat", "REJECTED": "Belum Layak"}
TRUNCATION_CONFIDENCE_FACTOR = 0.9
TARGET_SCORE = 100


@dataclass
class DocumentInput:
    document_id: str
    document_type: str
    file_name: str
    pages: list[PageText]
    source_id: str | int | None = None
    warnings: list[str] = field(default_factory=list)


@dataclass
class ScoringOutcome:
    result: dict
    raw_response: dict
    model_name: str
    model_version: str
    inference_duration_sec: float
    score: float
    recommendation_level: str


class ScoringFailed(Exception):
    def __init__(self, message: str, attempts: list[dict]):
        super().__init__(message)
        self.attempts = attempts


def _sentence(text: str) -> str:
    text = text.strip()
    return text if not text or text.endswith((".", "!", "?")) else text + "."


def build_improvement_plan(
    criteria: list[Criterion], by_id: dict[int, LlmCriterionResult], scores: dict[int, int]
) -> list[dict]:
    """Semua kriteria di bawah 100 (bukan hanya yang <= 50), urut dari potensi kenaikan skor total terbesar.

    potential_gain = bobot x (100 - skor) / 100, sehingga jumlahnya sama dengan 100 - skor agregat.
    """
    plan = []
    for criterion in criteria:
        score = scores[criterion.criterion_id]
        if score >= TARGET_SCORE:
            continue
        issues = [issue.strip().rstrip(".;") for issue in by_id[criterion.criterion_id].missing_elements]
        plan.append(
            {
                "criterion_id": criterion.criterion_id,
                "name": criterion.name,
                "score": score,
                "weight": criterion.weight,
                "potential_gain": round((TARGET_SCORE - score) * criterion.weight / 100, 2),
                "issues": [issue for issue in issues if issue],
                "target": criterion.anchors[str(TARGET_SCORE)],
            }
        )
    plan.sort(key=lambda item: -item["potential_gain"])
    return plan


def improvement_note(item: dict) -> str:
    if item["issues"]:
        listed = "; ".join(f"({index}) {issue}" for index, issue in enumerate(item["issues"], start=1))
        return f"Agar mencapai 100, perbaiki: {listed}."
    # LLM tidak menyebut kekurangannya: pakai syarat anchor 100 dari rubrik sebagai target.
    return "Agar mencapai 100, penuhi syarat rubrik: " + _sentence(item["target"])


def _sum_usage(attempts: list[dict]) -> dict:
    total: dict[str, int] = {}
    for attempt in attempts:
        for key, value in (attempt.get("usage") or {}).items():
            if isinstance(value, int):
                total[key] = total.get(key, 0) + value
    return total


def score_documents(
    documents: list[DocumentInput],
    criteria: list[Criterion],
    llm: LlmClient,
    *,
    max_context_tokens: int,
    max_validation_retries: int = 2,
    prompt_version: str = LATEST,
) -> ScoringOutcome:
    started = time.perf_counter()
    prompt = get_prompt(prompt_version)

    chunks = [chunk for document in documents for chunk in chunk_document(document.document_id, document.pages)]
    if not chunks:
        raise ScoringFailed("Tidak ada teks yang dapat dinilai pada dokumen", [])

    selection = select_context(chunks, criteria, max_context_tokens)
    document_meta = [
        {"id": document.document_id, "type": document.document_type, "file_name": document.file_name}
        for document in documents
    ]
    messages = prompt.build_messages(criteria, selection, document_meta)

    attempts: list[dict] = []
    validated: ValidatedOutput | None = None
    response_model = llm.model

    for attempt_number in range(1, max_validation_retries + 2):
        response = llm.complete(messages)
        response_model = response.model or llm.model
        record = {
            "attempt": attempt_number,
            "latency_sec": response.latency_sec,
            "usage": response.usage,
            "request_id": response.request_id,
            "errors": [],
        }
        attempts.append(record)
        try:
            validated = validate_output(parse_json(response.content), criteria, selection.chunks)
            break
        except OutputValidationError as exc:
            record["errors"] = exc.errors
            record["response_excerpt"] = response.content[:500]
            logger.warning("Validasi keluaran LLM gagal (percobaan %s): %s", attempt_number, exc.errors)
            messages = [*messages, {"role": "assistant", "content": response.content}, prompt.retry_message(exc.errors)]

    if validated is None:
        raise ScoringFailed(
            f"Keluaran LLM tetap tidak valid setelah {len(attempts)} percobaan: " + "; ".join(attempts[-1]["errors"]),
            attempts,
        )

    by_id = validated.by_criterion()
    scores = {criterion.criterion_id: by_id[criterion.criterion_id].score for criterion in criteria}
    total = weighted_score(scores, criteria)
    level = recommendation_level(total)

    plan = build_improvement_plan(criteria, by_id, scores)
    plan_by_id = {item["criterion_id"]: item for item in plan}

    details = []
    for criterion in criteria:
        item = by_id[criterion.criterion_id]
        note = _sentence(item.justification)
        if criterion.criterion_id in plan_by_id:
            note += " " + improvement_note(plan_by_id[criterion.criterion_id])
        details.append(
            {"criterion_id": criterion.criterion_id, "score": item.score, "note": note, "risk_flag": risk_flag(item.score)}
        )

    mean_confidence = sum(item.confidence for item in validated.output.criteria) / len(validated.output.criteria)
    confidence = mean_confidence * validated.verified_ratio
    if selection.truncated:
        confidence *= TRUNCATION_CONFIDENCE_FACTOR

    recommendation = f"Rekomendasi AI: {LEVEL_LABELS[level]} (skor {total:.1f}/100)."
    if plan:
        listed = "; ".join(
            f"{item['name']} (skor {item['score']}, potensi +{item['potential_gain']:g} poin)" for item in plan
        )
        recommendation += (
            f" Agar mencapai 100, perbaiki {len(plan)} kriteria (urut dari dampak terbesar): {listed}."
            " Rincian kekurangan ada di catatan tiap kriteria."
        )
    else:
        recommendation += " Semua kriteria sudah bernilai 100."
    recommendation += " " + validated.output.summary.strip()

    duration = round(time.perf_counter() - started, 3)
    raw_response = {
        "prompt_version": prompt.VERSION,
        "provider": llm.provider,
        "model": response_model,
        "recommendation_level": level,
        "weighted_score": total,
        "improvement_plan": plan,
        "llm_output": validated.output.model_dump(),
        "dropped_evidence": validated.dropped_evidence,
        "evidence_verified_ratio": round(validated.verified_ratio, 4),
        "context": {
            "total_tokens": selection.total_tokens,
            "selected_tokens": selection.selected_tokens,
            "coverage": selection.coverage,
            "truncated": selection.truncated,
            "chunk_ids": [chunk.chunk_id for chunk in selection.chunks],
        },
        "documents": [
            {
                "document_id": document.document_id,
                "source_id": document.source_id,
                "document_type": document.document_type,
                "file_name": document.file_name,
                "pages": len(document.pages),
                "warnings": document.warnings,
            }
            for document in documents
        ],
        "attempts": attempts,
        "usage": _sum_usage(attempts),
        "llm_latency_sec": round(sum(attempt["latency_sec"] for attempt in attempts), 3),
    }

    return ScoringOutcome(
        result={"confidence": round(min(max(confidence, 0.0), 1.0), 4), "recommendation": recommendation, "details": details},
        raw_response=raw_response,
        model_name=llm.model,
        model_version=f"{response_model}+prompt-{prompt.VERSION}",
        inference_duration_sec=duration,
        score=total,
        recommendation_level=level,
    )
