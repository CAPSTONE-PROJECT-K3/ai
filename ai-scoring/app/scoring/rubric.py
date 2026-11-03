"""Rubrik penilaian dan pemetaan kriteria dari database ke rubrik.

Laravel mengirim kriteria dari `evaluation_template_criteria` + `evaluation_criteria`. Kriteria yang
namanya cocok dengan rubrik (lihat `aliases` di `rubric/criteria.json`) memakai anchor rubrik; kriteria
lain tetap dinilai memakai nama dan deskripsinya dengan skala umum.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

RUBRIC_PATH = Path(__file__).resolve().parents[2] / "rubric" / "criteria.json"

SCALE = (0, 25, 50, 75, 100)
GENERIC_ANCHORS = {
    "100": "Sangat baik: semua yang diharapkan ada, spesifik terhadap pekerjaan, konsisten.",
    "75": "Baik: hampir semua ada, sebagian kecil generik atau kurang detail.",
    "50": "Cukup: elemen inti ada tetapi banyak yang generik, tidak lengkap, atau tidak terhubung dengan pekerjaan.",
    "25": "Kurang: hanya sebagian kecil, sangat generik.",
    "0": "Tidak ada bukti di dokumen.",
}


@dataclass(frozen=True)
class Criterion:
    criterion_id: int
    name: str
    weight: float
    description: str = ""
    key: str | None = None
    anchors: dict[str, str] = field(default_factory=lambda: dict(GENERIC_ANCHORS))
    elements: dict[str, list[str]] = field(default_factory=dict)
    keywords: tuple[str, ...] = ()


@lru_cache
def load_rubric() -> dict:
    return json.loads(RUBRIC_PATH.read_text(encoding="utf-8"))


def _normalize(name: str) -> str:
    return re.sub(r"\s+", " ", name.lower().replace("&", " & ")).strip()


def rubric_entry(name: str) -> dict | None:
    target = _normalize(name)
    for entry in load_rubric()["criteria"]:
        if target == _normalize(entry["name"]) or target in {_normalize(alias) for alias in entry["aliases"]}:
            return entry
    return None


def build_criterion(criterion_id: int, name: str, weight: float, description: str | None = None) -> Criterion:
    entry = rubric_entry(name)
    if entry is None:
        return Criterion(criterion_id=criterion_id, name=name, weight=weight, description=description or "")
    return Criterion(
        criterion_id=criterion_id,
        name=name,
        weight=weight,
        description=description or entry["description"],
        key=entry["key"],
        anchors=entry["anchors"],
        elements=entry.get("elements", {}),
        keywords=tuple(entry["keywords"]),
    )


def default_criteria() -> list[Criterion]:
    """Kriteria rubrik v1 dengan ID lokal 1..5, dipakai untuk evaluasi dataset."""
    return [
        build_criterion(index, entry["name"], entry["weight"])
        for index, entry in enumerate(load_rubric()["criteria"], start=1)
    ]


def weighted_score(scores: dict[int, float], criteria: list[Criterion]) -> float:
    """Rumus yang sama dengan EvaluationResultService::saveAiDraft: Σ(skor × bobot) / 100."""
    return round(sum(scores[c.criterion_id] * c.weight for c in criteria) / 100, 2)


def recommendation_level(score: float) -> str:
    thresholds = load_rubric()["recommendation_thresholds"]
    if score >= thresholds["QUALIFIED"]:
        return "QUALIFIED"
    if score >= thresholds["CONDITIONAL"]:
        return "CONDITIONAL"
    return "REJECTED"


def risk_flag(score: int) -> str:
    return load_rubric()["risk_flag_by_score"][str(score)]
