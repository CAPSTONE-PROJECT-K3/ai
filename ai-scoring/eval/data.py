"""Pemuat dataset untuk evaluasi: manifest, teks hasil ekstraksi (cache), dan label referensi."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

from app.common.extract import PageText
from app.scoring.rubric import load_rubric

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT.parent / "dataset"
TEXT_DIR = ROOT / "cache" / "text"
LABEL_RAW_DIR = ROOT / "labels" / "raw"
LABEL_CSV = ROOT / "labels" / "labels.csv"
RUNS_DIR = ROOT / "eval" / "runs"
REPORTS_DIR = ROOT / "eval" / "reports"

_PAGE_MARKER = re.compile(r"^=== Halaman (\d+) ===$", re.MULTILINE)


def criterion_keys() -> list[str]:
    return [entry["key"] for entry in load_rubric()["criteria"]]


def load_manifest(split: str = "all") -> list[dict]:
    entries = json.loads((DATASET / "manifest.json").read_text(encoding="utf-8"))
    return [entry for entry in entries if split == "all" or entry["split"] == split]


def stem(file_name: str) -> str:
    return Path(file_name).stem


def load_pages(file_name: str) -> list[PageText]:
    text = (TEXT_DIR / f"{stem(file_name)}.txt").read_text(encoding="utf-8")
    parts = _PAGE_MARKER.split(text)
    # parts = ["", "1", "isi", "2", "isi", ...]
    return [PageText(int(parts[i]), parts[i + 1].strip()) for i in range(1, len(parts) - 1, 2)]


def load_labels() -> dict[str, dict]:
    if not LABEL_CSV.exists():
        return {}
    with LABEL_CSV.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    keys = criterion_keys()
    return {
        row["file_name"]: {
            **row,
            "scores": {key: int(row[key]) for key in keys},
            "weighted_score": float(row["weighted_score"]),
        }
        for row in rows
    }
