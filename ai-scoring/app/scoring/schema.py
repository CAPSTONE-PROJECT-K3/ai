"""Skema keluaran LLM dan skema API layanan auto-scoring."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class Evidence(BaseModel):
    chunk_id: str
    quote: str


class LlmCriterionResult(BaseModel):
    criterion_id: int
    score: int
    confidence: float
    justification: str
    missing_elements: list[str] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)


class LlmFinding(BaseModel):
    severity: str
    description: str


class LlmScoringOutput(BaseModel):
    criteria: list[LlmCriterionResult]
    summary: str
    findings: list[LlmFinding] = Field(default_factory=list)


# --- API ---


class CriterionIn(BaseModel):
    criterion_id: int
    name: str = Field(min_length=1)
    weight: float = Field(gt=0, le=100)
    description: str | None = None


class DocumentIn(BaseModel):
    document_id: str | int
    document_type: str = Field(description="hse_plan, jsa, atau jenis dokumen lain dari document_types")
    file_name: str
    content_base64: str = Field(min_length=1)


class ScoreRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    submission_id: int | None = None
    template_id: int | None = None
    criteria: list[CriterionIn] = Field(min_length=1)
    documents: list[DocumentIn] = Field(min_length=1)


class DetailOut(BaseModel):
    criterion_id: int
    score: int
    note: str
    risk_flag: str


class ResultOut(BaseModel):
    """Bentuk persis argumen `$result` untuk EvaluationResultService::saveAiDraft."""

    confidence: float
    recommendation: str
    details: list[DetailOut]


class ScoreResponse(BaseModel):
    result: ResultOut
    raw_response: dict
    model_name: str
    model_version: str
    inference_duration_sec: float
    score: float
    recommendation_level: str
