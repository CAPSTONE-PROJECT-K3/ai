"""Hitung metrik satu run evaluasi terhadap label referensi dan tulis laporan JSON + Markdown."""

from __future__ import annotations

import json
from pathlib import Path
from statistics import mean

from app.scoring.rubric import SCALE, load_rubric
from eval.data import REPORTS_DIR, criterion_keys, load_labels
from eval.metrics import agreement, cohen_kappa, confusion, interpret_kappa, mae, percentile

LEVELS = ["REJECTED", "CONDITIONAL", "QUALIFIED"]


def _round(value: float | None, digits: int = 2) -> float | None:
    return None if value is None else round(value, digits)


def compute_metrics(results: list[dict], labels: dict[str, dict], meta: dict) -> dict:
    keys = criterion_keys()
    names = {entry["key"]: entry["name"] for entry in load_rubric()["criteria"]}
    ok = [r for r in results if r["ok"]]
    paired = [(r, labels[r["file_name"]]) for r in ok if r["file_name"] in labels]

    per_criterion = {}
    for key in keys:
        ai = [r["scores"][key] for r, _ in paired]
        ref = [label["scores"][key] for _, label in paired]
        per_criterion[key] = {
            "name": names[key],
            "mae": mae(ai, ref),
            "qwk": cohen_kappa(ai, ref, list(SCALE), "quadratic") if paired else None,
            "exact_agreement": agreement(ai, ref),
            "within_25": agreement([abs(a - b) <= 25 for a, b in zip(ai, ref)], [True] * len(ai)),
            "bias": _round(mean(a - b for a, b in zip(ai, ref))) if paired else None,
            "mean_ai": _round(mean(ai)) if ai else None,
            "mean_label": _round(mean(ref)) if ref else None,
        }

    ai_total = [r["weighted_score"] for r, _ in paired]
    ref_total = [label["weighted_score"] for _, label in paired]
    ai_level = [r["recommendation_level"] for r, _ in paired]
    ref_level = [label["recommendation_level"] for _, label in paired]

    by_category = {}
    for category in ("jsa", "hse_plan"):
        subset = [(r, label) for r, label in paired if r["category"] == category]
        by_category[category] = {
            "documents": len(subset),
            "mae_weighted": mae([r["weighted_score"] for r, _ in subset], [l["weighted_score"] for _, l in subset]),
            "bias_weighted": _round(mean(r["weighted_score"] - l["weighted_score"] for r, l in subset)) if subset else None,
            "level_agreement": agreement(
                [r["recommendation_level"] for r, _ in subset], [l["recommendation_level"] for _, l in subset]
            ),
        }

    attempts = [len(r["raw_response"]["attempts"]) for r in ok]
    first_valid = [r["raw_response"]["attempts"][0]["errors"] == [] for r in ok]
    durations = [r["duration_sec"] for r in ok]
    llm_latency = [r["raw_response"]["llm_latency_sec"] for r in ok]
    prompt_tokens = [r["raw_response"]["usage"].get("prompt_tokens", 0) for r in ok]
    completion_tokens = [r["raw_response"]["usage"].get("completion_tokens", 0) for r in ok]
    truncated = [r for r in ok if r["raw_response"]["context"]["truncated"]]

    cost = None
    if meta.get("price_input_per_mtok") is not None and meta.get("price_output_per_mtok") is not None:
        cost = round(
            sum(prompt_tokens) / 1e6 * meta["price_input_per_mtok"]
            + sum(completion_tokens) / 1e6 * meta["price_output_per_mtok"],
            4,
        )

    level_kappa = cohen_kappa(ai_level, ref_level, LEVELS) if paired else None
    return {
        "meta": meta,
        "label_source": sorted({label.get("labeler", "") for _, label in paired}),
        "documents": len(results),
        "scored": len(ok),
        "failed": [{"file_name": r["file_name"], "error": r["error"]} for r in results if not r["ok"]],
        "paired_with_labels": len(paired),
        "per_criterion": per_criterion,
        "weighted_score": {
            "mae": mae(ai_total, ref_total),
            "bias": _round(mean(a - b for a, b in zip(ai_total, ref_total))) if paired else None,
            "mean_ai": _round(mean(ai_total)) if ai_total else None,
            "mean_label": _round(mean(ref_total)) if ref_total else None,
        },
        "recommendation_level": {
            "agreement": agreement(ai_level, ref_level),
            "cohen_kappa": level_kappa,
            "cohen_kappa_interpretation": interpret_kappa(level_kappa),
            "qwk": cohen_kappa(ai_level, ref_level, LEVELS, "quadratic") if paired else None,
            "confusion_rows_label_cols_ai": confusion(ai_level, ref_level, LEVELS),
        },
        "by_category": by_category,
        "reliability": {
            "json_valid_first_attempt": agreement(first_valid, [True] * len(first_valid)),
            "success_rate": _round(len(ok) / len(results), 4) if results else None,
            "mean_attempts": _round(mean(attempts)) if attempts else None,
            "mean_evidence_verified_ratio": _round(mean(r["raw_response"]["evidence_verified_ratio"] for r in ok), 4)
            if ok
            else None,
            "dropped_evidence_total": sum(len(r["raw_response"]["dropped_evidence"]) for r in ok),
            "mean_confidence": _round(mean(r["confidence"] for r in ok), 4) if ok else None,
        },
        "latency": {
            "inference_duration_sec": {
                "mean": _round(mean(durations)) if durations else None,
                "p50": percentile(durations, 0.5),
                "p95": percentile(durations, 0.95),
                "max": _round(max(durations)) if durations else None,
            },
            "llm_latency_sec": {"p50": percentile(llm_latency, 0.5), "p95": percentile(llm_latency, 0.95)},
            "tokens": {
                "prompt_mean": _round(mean(prompt_tokens)) if prompt_tokens else None,
                "completion_mean": _round(mean(completion_tokens)) if completion_tokens else None,
                "prompt_total": sum(prompt_tokens),
                "completion_total": sum(completion_tokens),
            },
            "estimated_cost_usd": cost,
            "truncated_documents": len(truncated),
            "mean_coverage_truncated": _round(mean(r["raw_response"]["context"]["coverage"] for r in truncated), 4)
            if truncated
            else None,
        },
    }


def _fmt(value) -> str:
    if value is None:
        return "-"
    if isinstance(value, float):
        return f"{value:.3f}".rstrip("0").rstrip(".") if abs(value) < 1 else f"{value:.2f}"
    return str(value)


def render_markdown(metrics: dict) -> str:
    meta = metrics["meta"]
    lines = [
        f"# Laporan Evaluasi `{meta['run_name']}`",
        "",
        f"- Split: **{meta['split']}**, prompt **{meta['prompt_version']}**, model `{meta['model']}` ({meta['provider']})",
        f"- Dokumen: {metrics['documents']}, berhasil dinilai: {metrics['scored']}, "
        f"dipasangkan dengan label: {metrics['paired_with_labels']}",
        f"- Sumber label: {', '.join(metrics['label_source']) or '-'} "
        "(label buatan Claude, **bukan** penilai HSE manusia)",
        "",
        "## Skor per kriteria",
        "",
        "| Kriteria | MAE | QWK | Sama persis | Selisih ≤ 25 | Bias (AI − label) | Rata-rata AI | Rata-rata label |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for item in metrics["per_criterion"].values():
        lines.append(
            f"| {item['name']} | {_fmt(item['mae'])} | {_fmt(item['qwk'])} | {_fmt(item['exact_agreement'])} | "
            f"{_fmt(item['within_25'])} | {_fmt(item['bias'])} | {_fmt(item['mean_ai'])} | {_fmt(item['mean_label'])} |"
        )

    ws, rl, rel, lat = (
        metrics["weighted_score"],
        metrics["recommendation_level"],
        metrics["reliability"],
        metrics["latency"],
    )
    lines += [
        "",
        "## Skor agregat dan rekomendasi",
        "",
        f"- MAE skor agregat: **{_fmt(ws['mae'])}** (bias {_fmt(ws['bias'])}; rata-rata AI {_fmt(ws['mean_ai'])}, "
        f"label {_fmt(ws['mean_label'])})",
        f"- Agreement rate rekomendasi: **{_fmt(rl['agreement'])}**",
        f"- Cohen's Kappa rekomendasi: **{_fmt(rl['cohen_kappa'])}** ({rl['cohen_kappa_interpretation']}), "
        f"QWK {_fmt(rl['qwk'])}",
        "",
        "Matriks konfusi (baris = label, kolom = AI):",
        "",
        "| Label \\ AI | " + " | ".join(LEVELS) + " |",
        "|---|" + "---|" * len(LEVELS),
    ]
    for level, row in rl["confusion_rows_label_cols_ai"].items():
        lines.append(f"| {level} | " + " | ".join(str(row[col]) for col in LEVELS) + " |")

    lines += ["", "Per kategori:", "", "| Kategori | Dokumen | MAE agregat | Bias | Agreement |", "|---|---|---|---|---|"]
    for category, item in metrics["by_category"].items():
        lines.append(
            f"| {category} | {item['documents']} | {_fmt(item['mae_weighted'])} | {_fmt(item['bias_weighted'])} | "
            f"{_fmt(item['level_agreement'])} |"
        )

    lines += [
        "",
        "## Keandalan keluaran",
        "",
        f"- JSON valid pada percobaan pertama: {_fmt(rel['json_valid_first_attempt'])}",
        f"- Tingkat keberhasilan (setelah retry): {_fmt(rel['success_rate'])}, rata-rata percobaan {_fmt(rel['mean_attempts'])}",
        f"- Rasio kutipan bukti terverifikasi: {_fmt(rel['mean_evidence_verified_ratio'])} "
        f"(kutipan dibuang: {rel['dropped_evidence_total']})",
        f"- Rata-rata confidence: {_fmt(rel['mean_confidence'])}",
        "",
        "## Latensi dan biaya",
        "",
        f"- Durasi inferensi: rata-rata {_fmt(lat['inference_duration_sec']['mean'])} s, "
        f"p50 {_fmt(lat['inference_duration_sec']['p50'])} s, p95 {_fmt(lat['inference_duration_sec']['p95'])} s, "
        f"maks {_fmt(lat['inference_duration_sec']['max'])} s",
        f"- Token per dokumen: prompt {_fmt(lat['tokens']['prompt_mean'])}, keluaran {_fmt(lat['tokens']['completion_mean'])} "
        f"(total {lat['tokens']['prompt_total']} / {lat['tokens']['completion_total']})",
        f"- Estimasi biaya: {_fmt(lat['estimated_cost_usd'])} USD"
        + ("" if lat["estimated_cost_usd"] is not None else " (harga belum diatur di .env)"),
        f"- Dokumen yang konteksnya dipangkas: {lat['truncated_documents']} "
        f"(rata-rata cakupan {_fmt(lat['mean_coverage_truncated'])})",
    ]

    if metrics["failed"]:
        lines += ["", "## Dokumen gagal", ""]
        lines += [f"- `{item['file_name']}`: {item['error'][:300]}" for item in metrics["failed"]]
    return "\n".join(lines) + "\n"


def write_report(run_dir: Path, meta: dict, stems: list[str]) -> Path:
    results = []
    for name in stems:
        path = run_dir / f"{name}.json"
        if path.exists():
            results.append(json.loads(path.read_text(encoding="utf-8")))

    metrics = compute_metrics(results, load_labels(), meta)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (REPORTS_DIR / f"{meta['run_name']}.json").write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    markdown_path = REPORTS_DIR / f"{meta['run_name']}.md"
    markdown_path.write_text(render_markdown(metrics), encoding="utf-8")
    return markdown_path
