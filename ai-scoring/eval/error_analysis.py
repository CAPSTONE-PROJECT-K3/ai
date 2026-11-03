"""Sprint 4: analisis error sebuah run (dipakai pada split dev, bukan test).

Pemakaian:
    python -m eval.error_analysis --run 2026-10-31_dev_v1
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from statistics import mean

from app.scoring.rubric import load_rubric
from eval.data import LABEL_RAW_DIR, REPORTS_DIR, RUNS_DIR, criterion_keys, load_labels, stem

TOP_N = 6


def _validation_error_type(message: str) -> str:
    patterns = {
        "json_rusak": r"bukan JSON|harus berupa objek",
        "skema": r"^Field ",
        "kriteria_hilang": r"tidak dinilai",
        "kriteria_asing": r"tidak dikenal|duplikat",
        "skala_skor": r"harus salah satu dari",
        "bukti_tidak_ditemukan": r"kutipan bukti",
        "confidence": r"confidence",
    }
    for name, pattern in patterns.items():
        if re.search(pattern, message):
            return name
    return "lainnya"


def load_run(run: str) -> list[dict]:
    return [json.loads(path.read_text(encoding="utf-8")) for path in sorted((RUNS_DIR / run).glob("*.json"))]


def analyze(results: list[dict], labels: dict[str, dict]) -> dict:
    keys = criterion_keys()
    names = {entry["key"]: entry["name"] for entry in load_rubric()["criteria"]}
    stats = json.loads((REPORTS_DIR / "sprint2_extraction_cache_stats.json").read_text(encoding="utf-8"))
    empty_pages = {row["file_name"] for row in stats["rows"] if row["empty_pages"]}

    paired = []
    for result in results:
        if not result["ok"] or result["file_name"] not in labels:
            continue
        raw_label_path = LABEL_RAW_DIR / f"{stem(result['file_name'])}.json"
        raw_label = json.loads(raw_label_path.read_text(encoding="utf-8")) if raw_label_path.exists() else {}
        paired.append((result, labels[result["file_name"]], raw_label))

    errors_by_criterion = defaultdict(list)
    for result, label, raw_label in paired:
        ai_items = {item["criterion_id"]: item for item in result["raw_response"]["llm_output"]["criteria"]}
        for index, key in enumerate(keys, start=1):
            diff = result["scores"][key] - label["scores"][key]
            errors_by_criterion[key].append(
                {
                    "file_name": result["file_name"],
                    "category": result["category"],
                    "ai": result["scores"][key],
                    "label": label["scores"][key],
                    "diff": diff,
                    "ai_justification": ai_items[index]["justification"],
                    "ai_missing": ai_items[index].get("missing_elements", []),
                    "label_note": raw_label.get("notes", {}).get(key, ""),
                }
            )

    def segment(predicate) -> dict:
        subset = [(r, l) for r, l, _ in paired if predicate(r, l)]
        if not subset:
            return {"documents": 0}
        return {
            "documents": len(subset),
            "mae_weighted": round(mean(abs(r["weighted_score"] - l["weighted_score"]) for r, l in subset), 2),
            "bias_weighted": round(mean(r["weighted_score"] - l["weighted_score"] for r, l in subset), 2),
        }

    validation_errors = Counter()
    for result in results:
        attempts = result.get("raw_response", {}).get("attempts") or result.get("attempts") or []
        for attempt in attempts:
            for message in attempt.get("errors", []):
                validation_errors[_validation_error_type(message)] += 1

    direction = {}
    for key, items in errors_by_criterion.items():
        direction[key] = {
            "name": names[key],
            "over": sum(item["diff"] > 0 for item in items),
            "under": sum(item["diff"] < 0 for item in items),
            "exact": sum(item["diff"] == 0 for item in items),
            "bias": round(mean(item["diff"] for item in items), 2) if items else None,
            "bias_jsa": round(mean(i["diff"] for i in items if i["category"] == "jsa"), 2)
            if any(i["category"] == "jsa" for i in items)
            else None,
            "bias_hse_plan": round(mean(i["diff"] for i in items if i["category"] == "hse_plan"), 2)
            if any(i["category"] == "hse_plan" for i in items)
            else None,
        }

    return {
        "paired": len(paired),
        "direction": direction,
        "segments": {
            "teks_bersih": segment(lambda r, l: r["file_name"] not in empty_pages and l.get("text_quality") == "baik"),
            "halaman_tanpa_teks_atau_rusak": segment(
                lambda r, l: r["file_name"] in empty_pages or l.get("text_quality") != "baik"
            ),
            "konteks_dipangkas": segment(lambda r, l: r["raw_response"]["context"]["truncated"]),
            "konteks_utuh": segment(lambda r, l: not r["raw_response"]["context"]["truncated"]),
        },
        "validation_errors": dict(validation_errors),
        "worst": {
            key: sorted(items, key=lambda item: abs(item["diff"]), reverse=True)[:TOP_N]
            for key, items in errors_by_criterion.items()
        },
    }


def render(run: str, analysis: dict) -> str:
    lines = [
        f"# Analisis Error `{run}`",
        "",
        f"Dokumen berpasangan dengan label: {analysis['paired']}",
        "",
        "## Arah kesalahan per kriteria (AI − label)",
        "",
        "| Kriteria | Terlalu tinggi | Terlalu rendah | Tepat | Bias | Bias JSA | Bias HSE Plan |",
        "|---|---|---|---|---|---|---|",
    ]
    for item in analysis["direction"].values():
        lines.append(
            f"| {item['name']} | {item['over']} | {item['under']} | {item['exact']} | {item['bias']} | "
            f"{item['bias_jsa']} | {item['bias_hse_plan']} |"
        )
    lines += ["", "## Segmen dokumen", "", "| Segmen | Dokumen | MAE agregat | Bias |", "|---|---|---|---|"]
    for name, item in analysis["segments"].items():
        lines.append(f"| {name} | {item['documents']} | {item.get('mae_weighted', '-')} | {item.get('bias_weighted', '-')} |")
    lines += ["", "## Error validasi keluaran LLM", ""]
    lines += [f"- {name}: {count}" for name, count in analysis["validation_errors"].items()] or ["- tidak ada"]
    lines += ["", "## Kasus selisih terbesar per kriteria", ""]
    for key, items in analysis["worst"].items():
        lines += [f"### {analysis['direction'][key]['name']}", ""]
        for item in items:
            if item["diff"] == 0:
                continue
            lines += [
                f"- `{item['file_name']}` ({item['category']}): AI {item['ai']} vs label {item['label']}",
                f"  - AI: {item['ai_justification'][:400]}"
                + (f" | kurang: {'; '.join(item['ai_missing'])[:200]}" if item["ai_missing"] else ""),
                f"  - Label: {item['label_note'][:400]}",
            ]
        lines.append("")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", required=True)
    args = parser.parse_args()

    analysis = analyze(load_run(args.run), load_labels())
    (REPORTS_DIR / f"{args.run}_error_analysis.json").write_text(
        json.dumps(analysis, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    path = REPORTS_DIR / f"{args.run}_error_analysis.md"
    path.write_text(render(args.run, analysis), encoding="utf-8")
    print(path)


if __name__ == "__main__":
    main()
