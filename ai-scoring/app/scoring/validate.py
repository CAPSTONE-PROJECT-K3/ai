"""Validasi keluaran LLM: sintaks JSON, skema, kelengkapan kriteria, skala skor, dan bukti kutipan."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from pydantic import ValidationError
from rapidfuzz import fuzz

from app.common.chunk import Chunk
from app.scoring.rubric import SCALE, Criterion
from app.scoring.schema import Evidence, LlmCriterionResult, LlmScoringOutput

MIN_QUOTE_CHARS = 12
FUZZY_QUOTE_THRESHOLD = 90
MIN_SCORE_REQUIRING_EVIDENCE = 50


class OutputValidationError(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


@dataclass
class ValidatedOutput:
    output: LlmScoringOutput
    quotes_total: int
    quotes_verified: int
    dropped_evidence: list[dict] = field(default_factory=list)

    @property
    def verified_ratio(self) -> float:
        return 1.0 if self.quotes_total == 0 else self.quotes_verified / self.quotes_total

    def by_criterion(self) -> dict[int, LlmCriterionResult]:
        return {item.criterion_id: item for item in self.output.criteria}


def parse_json(content: str) -> dict:
    text = content.strip()
    fenced = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, re.DOTALL)
    if fenced:
        text = fenced.group(1)
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise OutputValidationError([f"Respons bukan JSON valid: {exc.msg} (baris {exc.lineno})"]) from exc
    if not isinstance(data, dict):
        raise OutputValidationError(["Respons JSON harus berupa objek"])
    return data


def normalize_for_match(text: str) -> str:
    text = text.lower().replace("|", " ")
    text = re.sub(r"[^\w\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def quote_found(quote: str, haystack_normalized: str) -> bool:
    needle = normalize_for_match(quote)
    if len(needle) < MIN_QUOTE_CHARS:
        return False
    if needle in haystack_normalized:
        return True
    return fuzz.partial_ratio(needle, haystack_normalized) >= FUZZY_QUOTE_THRESHOLD


def validate_output(data: dict, criteria: list[Criterion], chunks: list[Chunk]) -> ValidatedOutput:
    try:
        output = LlmScoringOutput.model_validate(data)
    except ValidationError as exc:
        errors = [
            f"Field {'.'.join(str(part) for part in error['loc'])}: {error['msg']}" for error in exc.errors()[:10]
        ]
        raise OutputValidationError(errors) from exc

    errors: list[str] = []
    expected = {criterion.criterion_id for criterion in criteria}
    returned = [item.criterion_id for item in output.criteria]

    duplicates = sorted({cid for cid in returned if returned.count(cid) > 1})
    missing = sorted(expected - set(returned))
    extra = sorted(set(returned) - expected)
    if duplicates:
        errors.append(f"criterion_id duplikat: {duplicates}")
    if missing:
        errors.append(f"criterion_id tidak dinilai: {missing}")
    if extra:
        errors.append(f"criterion_id tidak dikenal: {extra}")

    chunk_text = {chunk.chunk_id: normalize_for_match(chunk.text) for chunk in chunks}
    all_text = " ".join(chunk_text.values())
    quotes_total = 0
    quotes_verified = 0
    dropped: list[dict] = []

    for item in output.criteria:
        if item.score not in SCALE:
            errors.append(f"Kriteria {item.criterion_id}: score {item.score} harus salah satu dari {list(SCALE)}")
        if not 0 <= item.confidence <= 1:
            errors.append(f"Kriteria {item.criterion_id}: confidence {item.confidence} harus 0-1")
        if not item.justification.strip():
            errors.append(f"Kriteria {item.criterion_id}: justification kosong")

        verified: list[Evidence] = []
        for evidence in item.evidence:
            quotes_total += 1
            haystack = chunk_text.get(evidence.chunk_id)
            if haystack is not None and quote_found(evidence.quote, haystack):
                verified.append(evidence)
                continue
            # Kutipan benar tetapi chunk_id salah: perbaiki chunk_id-nya.
            if quote_found(evidence.quote, all_text):
                owner = next(
                    (cid for cid, text in chunk_text.items() if quote_found(evidence.quote, text)),
                    evidence.chunk_id,
                )
                verified.append(Evidence(chunk_id=owner, quote=evidence.quote))
                continue
            dropped.append({"criterion_id": item.criterion_id, **evidence.model_dump()})

        quotes_verified += len(verified)
        item.evidence = verified

        if item.score >= MIN_SCORE_REQUIRING_EVIDENCE and not verified:
            errors.append(
                f"Kriteria {item.criterion_id}: skor {item.score} membutuhkan minimal satu kutipan bukti yang "
                "tertulis persis di dokumen (salin teks apa adanya, jangan diparafrasekan)"
            )

    if errors:
        raise OutputValidationError(errors)

    output.criteria.sort(key=lambda item: [c.criterion_id for c in criteria].index(item.criterion_id))
    return ValidatedOutput(
        output=output, quotes_total=quotes_total, quotes_verified=quotes_verified, dropped_evidence=dropped
    )
