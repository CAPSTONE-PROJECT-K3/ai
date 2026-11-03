"""Gabungkan label referensi per dokumen (labels/raw/*.json) menjadi labels/labels.csv dan validasi isinya."""

from __future__ import annotations

import csv
import json
from collections import Counter

from app.scoring.rubric import SCALE, default_criteria, recommendation_level, weighted_score
from eval.data import LABEL_CSV, LABEL_RAW_DIR, criterion_keys, load_manifest, stem


def main() -> None:
    keys = criterion_keys()
    criteria = default_criteria()
    manifest = {entry["file_name"]: entry for entry in load_manifest()}
    rows, problems = [], []

    for file_name, entry in manifest.items():
        path = LABEL_RAW_DIR / f"{stem(file_name)}.json"
        if not path.exists():
            problems.append(f"{file_name}: belum ada label")
            continue
        label = json.loads(path.read_text(encoding="utf-8"))
        scores = label.get("scores", {})
        invalid = [key for key in keys if scores.get(key) not in SCALE]
        if invalid:
            problems.append(f"{file_name}: skor tidak valid untuk {invalid}")
            continue
        if label.get("category") != entry["category"]:
            problems.append(f"{file_name}: kategori label {label.get('category')} != manifest {entry['category']}")

        total = weighted_score({c.criterion_id: scores[key] for c, key in zip(criteria, keys)}, criteria)
        rows.append(
            {
                "file_name": file_name,
                "split": entry["split"],
                "category": entry["category"],
                **{key: scores[key] for key in keys},
                "weighted_score": total,
                "recommendation_level": recommendation_level(total),
                "text_quality": label.get("text_quality", ""),
                "labeler": label.get("labeler", ""),
            }
        )

    LABEL_CSV.parent.mkdir(parents=True, exist_ok=True)
    with LABEL_CSV.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]) if rows else ["file_name"])
        writer.writeheader()
        writer.writerows(rows)

    print(f"{len(rows)} label ditulis ke {LABEL_CSV}")
    for split in ("dev", "test"):
        subset = [row for row in rows if row["split"] == split]
        print(split, len(subset), dict(Counter(row["recommendation_level"] for row in subset)))
    for key in keys:
        print(key, dict(sorted(Counter(row[key] for row in rows).items())))
    if problems:
        print(f"\n{len(problems)} masalah:")
        print("\n".join(problems))


if __name__ == "__main__":
    main()
