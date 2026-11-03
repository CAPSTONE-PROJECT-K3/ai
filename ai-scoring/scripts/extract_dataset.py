"""Sprint 2: ekstrak PDF dataset, bandingkan engine ekstraksi, dan simpan teks engine terpilih ke cache.

Pemakaian:
    python -m scripts.extract_dataset --save              # ekstrak 96 PDF dengan engine bawaan ke cache/text
    python -m scripts.extract_dataset --compare --sample 16
    python -m scripts.extract_dataset --stats             # statistik dari cache tanpa ekstraksi ulang
"""

from __future__ import annotations

import argparse
import json
import statistics
import time
from pathlib import Path

from app.common.extract import DEFAULT_ENGINE, ENGINES, MIN_CHARS_PER_PAGE, ExtractionError, extract_pdf
from eval.data import DATASET, REPORTS_DIR, TEXT_DIR, load_manifest, load_pages, stem


def table_row_ratio(text: str) -> float:
    lines = [line for line in text.split("\n") if line.strip() and not line.startswith("=== Halaman")]
    return round(sum(" | " in line for line in lines) / len(lines), 3) if lines else 0.0


def extract_entries(entries: list[dict], engine: str, save: bool) -> list[dict]:
    rows = []
    for entry in entries:
        started = time.perf_counter()
        try:
            document = extract_pdf(DATASET.parent / entry["path"], engine=engine)
        except ExtractionError as exc:
            rows.append({"file_name": entry["file_name"], "engine": engine, "error": str(exc)})
            continue
        if save:
            TEXT_DIR.mkdir(parents=True, exist_ok=True)
            (TEXT_DIR / f"{stem(entry['file_name'])}.txt").write_text(document.text, encoding="utf-8")
        rows.append(
            {
                "file_name": entry["file_name"],
                "category": entry["category"],
                "engine": engine,
                "pages": document.page_count,
                "chars": document.char_count,
                "tables": document.table_count,
                "table_row_ratio": table_row_ratio(document.text),
                "empty_pages": len(document.empty_pages),
                "is_scanned": document.is_scanned,
                "seconds": round(time.perf_counter() - started, 3),
            }
        )
    return rows


def summarize(rows: list[dict]) -> dict:
    ok = [row for row in rows if "error" not in row]
    jsa = [row for row in ok if row["category"] == "jsa"]
    return {
        "documents": len(rows),
        "failed": len(rows) - len(ok),
        "scanned": sum(row["is_scanned"] for row in ok),
        "total_seconds": round(sum(row["seconds"] for row in ok), 1),
        "seconds_per_page": round(sum(row["seconds"] for row in ok) / max(sum(row["pages"] for row in ok), 1), 3),
        "total_chars": sum(row["chars"] for row in ok),
        "jsa_table_row_ratio_mean": round(statistics.mean(row["table_row_ratio"] for row in jsa), 3) if jsa else None,
    }


def sample_entries(entries: list[dict], size: int) -> list[dict]:
    picked = []
    for category in ("jsa", "hse_plan"):
        pool = [entry for entry in entries if entry["category"] == category]
        step = max(len(pool) // (size // 2), 1)
        picked += pool[::step][: size // 2]
    return picked


def cache_stats(entries: list[dict]) -> dict:
    rows = []
    for entry in entries:
        pages = load_pages(entry["file_name"])
        empty = [page.number for page in pages if len(page.text) < MIN_CHARS_PER_PAGE]
        rows.append(
            {
                "file_name": entry["file_name"],
                "category": entry["category"],
                "pages_manifest": entry["pages"],
                "pages_with_text": len(pages) - len(empty),
                "chars": sum(len(page.text) for page in pages),
                "empty_pages": empty,
                "table_row_ratio": table_row_ratio("\n".join(page.text for page in pages)),
            }
        )
    return {
        "documents": len(rows),
        "total_chars": sum(row["chars"] for row in rows),
        "documents_with_empty_pages": [row["file_name"] for row in rows if row["empty_pages"]],
        "jsa_table_row_ratio_mean": round(
            statistics.mean(row["table_row_ratio"] for row in rows if row["category"] == "jsa"), 3
        ),
        "rows": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", default=DEFAULT_ENGINE, choices=ENGINES)
    parser.add_argument("--save", action="store_true")
    parser.add_argument("--compare", action="store_true")
    parser.add_argument("--sample", type=int, default=16)
    parser.add_argument("--stats", action="store_true")
    args = parser.parse_args()

    entries = load_manifest()
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    if args.save:
        rows = extract_entries(entries, args.engine, save=True)
        print(json.dumps(summarize(rows)))

    if args.compare:
        sample = sample_entries(entries, args.sample)
        report = {"sample": [entry["file_name"] for entry in sample], "engines": {}}
        for engine in ENGINES:
            rows = extract_entries(sample, engine, save=False)
            report["engines"][engine] = {"summary": summarize(rows), "documents": rows}
            print(engine, json.dumps(report["engines"][engine]["summary"]))
        (REPORTS_DIR / "sprint2_extraction_comparison.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    if args.stats:
        stats = cache_stats(entries)
        (REPORTS_DIR / "sprint2_extraction_cache_stats.json").write_text(
            json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        print({key: value for key, value in stats.items() if key != "rows"})


if __name__ == "__main__":
    main()
