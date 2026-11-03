"""Jalankan pipeline auto-scoring pada dataset dan bandingkan dengan label referensi.

Pemakaian:
    python -m eval.run_eval --split dev --prompt v1
    python -m eval.run_eval --split test --prompt v1 --workers 4
    python -m eval.run_eval --split dev --prompt v1 --limit 5 --run-name coba

Hasil per dokumen disimpan di eval/runs/<run-name>/ sehingga run yang terputus bisa dilanjutkan dengan
perintah yang sama. Laporan ditulis ke eval/reports/<run-name>.json dan .md.
"""

from __future__ import annotations

import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date

from app.common.llm_client import LlmClient, LlmError, create_client
from app.config import get_settings
from app.scoring.pipeline import DocumentInput, ScoringFailed, score_documents
from app.scoring.prompts import LATEST
from app.scoring.rubric import default_criteria
from eval.data import RUNS_DIR, criterion_keys, load_manifest, load_pages, stem
from eval.report import write_report


def score_entry(entry: dict, llm: LlmClient, prompt_version: str, max_context_tokens: int, retries: int) -> dict:
    criteria = default_criteria()
    keys = criterion_keys()
    document = DocumentInput(
        document_id="d1",
        document_type=entry["category"],
        file_name=entry["file_name"],
        pages=load_pages(entry["file_name"]),
    )
    base = {"file_name": entry["file_name"], "split": entry["split"], "category": entry["category"]}
    started = time.perf_counter()
    try:
        outcome = score_documents(
            [document],
            criteria,
            llm,
            max_context_tokens=max_context_tokens,
            max_validation_retries=retries,
            prompt_version=prompt_version,
        )
    except ScoringFailed as exc:
        return {**base, "ok": False, "error": str(exc), "attempts": exc.attempts,
                "duration_sec": round(time.perf_counter() - started, 3)}
    except LlmError as exc:
        return {**base, "ok": False, "error": f"LlmError: {exc}", "attempts": [],
                "duration_sec": round(time.perf_counter() - started, 3)}

    return {
        **base,
        "ok": True,
        "scores": {key: detail["score"] for key, detail in zip(keys, outcome.result["details"])},
        "weighted_score": outcome.score,
        "recommendation_level": outcome.recommendation_level,
        "confidence": outcome.result["confidence"],
        "result": outcome.result,
        "raw_response": outcome.raw_response,
        "model_version": outcome.model_version,
        "duration_sec": outcome.inference_duration_sec,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", default="dev", choices=["dev", "test", "all"])
    parser.add_argument("--prompt", default=LATEST)
    parser.add_argument("--run-name")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--retry-failed", action="store_true", help="ulangi dokumen yang gagal pada run sebelumnya")
    args = parser.parse_args()

    settings = get_settings()
    run_name = args.run_name or f"{date.today().isoformat()}_{args.split}_{args.prompt}"
    run_dir = RUNS_DIR / run_name
    run_dir.mkdir(parents=True, exist_ok=True)

    entries = load_manifest(args.split)
    if args.limit:
        entries = entries[: args.limit]

    pending = []
    for entry in entries:
        path = run_dir / f"{stem(entry['file_name'])}.json"
        if path.exists():
            previous = json.loads(path.read_text(encoding="utf-8"))
            if previous["ok"] or not args.retry_failed:
                continue
        pending.append(entry)

    print(f"{run_name}: {len(entries)} dokumen, {len(pending)} perlu diproses")
    if pending:
        llm = create_client(settings)
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = {
                pool.submit(
                    score_entry, entry, llm, args.prompt, settings.max_context_tokens, settings.max_validation_retries
                ): entry
                for entry in pending
            }
            for done, future in enumerate(as_completed(futures), start=1):
                result = future.result()
                (run_dir / f"{stem(result['file_name'])}.json").write_text(
                    json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
                )
                status = f"{result['weighted_score']:.1f} {result['recommendation_level']}" if result["ok"] else "GAGAL"
                print(f"[{done}/{len(pending)}] {result['file_name']}: {status} ({result['duration_sec']}s)")

    run_meta = {
        "run_name": run_name,
        "split": args.split,
        "prompt_version": args.prompt,
        "provider": settings.llm_provider,
        "model": settings.llm_model,
        "max_context_tokens": settings.max_context_tokens,
        "price_input_per_mtok": settings.price_input_per_mtok,
        "price_output_per_mtok": settings.price_output_per_mtok,
    }
    report_path = write_report(run_dir, run_meta, [stem(entry["file_name"]) for entry in entries])
    print(f"Laporan: {report_path}")


if __name__ == "__main__":
    main()
