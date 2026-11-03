from eval.data import criterion_keys
from eval.report import compute_metrics, render_markdown


def fake_result(file_name, category, scores, weighted, level, truncated=False):
    return {
        "file_name": file_name,
        "split": "dev",
        "category": category,
        "ok": True,
        "scores": dict(zip(criterion_keys(), scores)),
        "weighted_score": weighted,
        "recommendation_level": level,
        "confidence": 0.8,
        "duration_sec": 10.0,
        "raw_response": {
            "attempts": [{"errors": []}],
            "llm_latency_sec": 9.0,
            "usage": {"prompt_tokens": 1000, "completion_tokens": 200},
            "evidence_verified_ratio": 1.0,
            "dropped_evidence": [],
            "context": {"truncated": truncated, "coverage": 0.5 if truncated else 1.0},
        },
    }


def fake_label(scores, weighted, level):
    return {
        "scores": dict(zip(criterion_keys(), scores)),
        "weighted_score": weighted,
        "recommendation_level": level,
        "labeler": "claude-sonnet-subagent",
    }


def test_compute_metrics_and_render():
    results = [
        fake_result("a.pdf", "jsa", [75, 75, 75, 50, 50], 67.5, "CONDITIONAL"),
        fake_result("b.pdf", "hse_plan", [100, 75, 75, 75, 75], 80.0, "QUALIFIED", truncated=True),
        {"file_name": "c.pdf", "split": "dev", "category": "jsa", "ok": False, "error": "gagal", "attempts": []},
    ]
    labels = {
        "a.pdf": fake_label([75, 50, 75, 50, 25], 57.5, "CONDITIONAL"),
        "b.pdf": fake_label([100, 75, 75, 50, 75], 76.25, "QUALIFIED"),
    }
    meta = {"run_name": "tes", "split": "dev", "prompt_version": "v1", "model": "m", "provider": "p",
            "price_input_per_mtok": 0.5, "price_output_per_mtok": 1.0}

    metrics = compute_metrics(results, labels, meta)

    assert metrics["scored"] == 2 and metrics["paired_with_labels"] == 2
    assert metrics["per_criterion"]["identifikasi_bahaya_risiko"]["mae"] == 12.5
    assert metrics["weighted_score"]["mae"] == round((10 + 3.75) / 2, 3)
    assert metrics["recommendation_level"]["agreement"] == 1.0
    assert metrics["latency"]["truncated_documents"] == 1
    assert metrics["latency"]["estimated_cost_usd"] == round(2000 / 1e6 * 0.5 + 400 / 1e6 * 1.0, 4)
    assert len(metrics["failed"]) == 1

    markdown = render_markdown(metrics)
    assert "bukan** penilai HSE manusia" in markdown
    assert "| Identifikasi Bahaya & Penilaian Risiko | 12.50 |" in markdown
