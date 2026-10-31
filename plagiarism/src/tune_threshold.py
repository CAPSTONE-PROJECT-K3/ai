from pathlib import Path
import json
import numpy as np
from sklearn.metrics import (
    confusion_matrix,
    precision_score,
    recall_score,
    f1_score,
    cohen_kappa_score
)

INPUT_FILE = Path("plagiarism/data/evaluation/labeled_pairs.json")
OUTPUT_FILE = Path("plagiarism/data/evaluation/threshold_results.json")

THRESHOLD_START = 0.50
THRESHOLD_END = 0.95
THRESHOLD_STEP = 0.01


def load_data():
    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        pairs = json.load(file)

    valid_pairs = []

    for pair in pairs:
        label = pair.get("label")
        similarity = pair.get("similarity_score")

        if label in (0, 1) and isinstance(similarity, (int, float)):
            valid_pairs.append(pair)

    return valid_pairs


def calculate_metrics(y_true, similarity_scores, threshold):
    y_pred = (similarity_scores >= threshold).astype(int)

    tn, fp, fn, tp = confusion_matrix(
        y_true,
        y_pred,
        labels=[0, 1]
    ).ravel()

    precision = precision_score(
        y_true,
        y_pred,
        zero_division=0
    )

    recall = recall_score(
        y_true,
        y_pred,
        zero_division=0
    )

    f1 = f1_score(
        y_true,
        y_pred,
        zero_division=0
    )

    kappa = cohen_kappa_score(
        y_true,
        y_pred
    )

    false_positive_rate = (
        fp / (fp + tn)
        if (fp + tn) > 0
        else 0
    )

    return {
        "threshold": round(float(threshold), 2),
        "tp": int(tp),
        "fp": int(fp),
        "tn": int(tn),
        "fn": int(fn),
        "precision": round(float(precision), 4),
        "recall": round(float(recall), 4),
        "f1_score": round(float(f1), 4),
        "cohen_kappa": round(float(kappa), 4),
        "false_positive_rate": round(
            float(false_positive_rate),
            4
        )
    }


def main():
    print("Membaca data evaluasi...")

    pairs = load_data()

    if not pairs:
        print("Tidak ada data evaluasi yang valid.")
        return

    y_true = np.array([
        pair["label"]
        for pair in pairs
    ])

    similarity_scores = np.array([
        pair["similarity_score"]
        for pair in pairs
    ])

    if len(np.unique(y_true)) < 2:
        print("Error: data harus memiliki label 0 dan 1.")
        return

    print(f"Jumlah pasangan : {len(pairs)}")
    print(f"Label 1         : {np.sum(y_true == 1)}")
    print(f"Label 0         : {np.sum(y_true == 0)}")
    print()

    results = []

    thresholds = np.arange(
        THRESHOLD_START,
        THRESHOLD_END + THRESHOLD_STEP,
        THRESHOLD_STEP
    )

    print("Menguji threshold...")

    for threshold in thresholds:
        result = calculate_metrics(
            y_true,
            similarity_scores,
            threshold
        )

        results.append(result)

    best_f1 = max(
        results,
        key=lambda result: (
            result["f1_score"],
            -result["false_positive_rate"]
        )
    )

    minimum_fp = min(
        result["fp"]
        for result in results
    )

    best_low_fp = max(
        [
            result
            for result in results
            if result["fp"] == minimum_fp
        ],
        key=lambda result: (
            result["f1_score"],
            result["recall"]
        )
    )

    output = {
        "total_pairs": len(pairs),
        "positive_labels": int(np.sum(y_true == 1)),
        "negative_labels": int(np.sum(y_true == 0)),
        "threshold_range": {
            "start": THRESHOLD_START,
            "end": THRESHOLD_END,
            "step": THRESHOLD_STEP
        },
        "best_f1": best_f1,
        "best_low_false_positive": best_low_fp,
        "results": results
    }

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        OUTPUT_FILE,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            output,
            file,
            ensure_ascii=False,
            indent=2
        )

    print()
    print("========================================")
    print("THRESHOLD TUNING SELESAI")
    print("========================================")

    print()
    print("Threshold terbaik berdasarkan F1:")
    print(f"  Threshold : {best_f1['threshold']}")
    print(f"  Precision : {best_f1['precision']}")
    print(f"  Recall    : {best_f1['recall']}")
    print(f"  F1-Score  : {best_f1['f1_score']}")
    print(f"  Kappa     : {best_f1['cohen_kappa']}")
    print(f"  FP        : {best_f1['fp']}")

    print()
    print("Threshold dengan False Positive terendah:")
    print(f"  Threshold : {best_low_fp['threshold']}")
    print(f"  Precision : {best_low_fp['precision']}")
    print(f"  Recall    : {best_low_fp['recall']}")
    print(f"  F1-Score  : {best_low_fp['f1_score']}")
    print(f"  Kappa     : {best_low_fp['cohen_kappa']}")
    print(f"  FP        : {best_low_fp['fp']}")

    print()
    print(f"Output: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
