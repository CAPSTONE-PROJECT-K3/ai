from pathlib import Path
import json
import random

from sklearn.metrics.pairwise import cosine_similarity
import numpy as np


INPUT_FILE = Path("plagiarism/data/processed/embeddings.json")
OUTPUT_FILE = Path("plagiarism/data/evaluation/labeled_pairs.json")

HIGH_COUNT = 20
MEDIUM_COUNT = 20
LOW_COUNT = 20

HIGH_THRESHOLD = 0.75
MEDIUM_LOW_THRESHOLD = 0.50

RANDOM_SEED = 42


def main():

    print("========================================")
    print("CREATE EVALUATION DATASET")
    print("========================================")
    print()

    print("Membaca embeddings...")

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    if not data:
        print("ERROR: embeddings.json kosong.")
        return

    print(f"Jumlah chunk: {len(data)}")
    print()

    embeddings = np.array([
        item["embedding"]
        for item in data
    ])

    print("Menghitung cosine similarity...")
    similarity_matrix = cosine_similarity(embeddings)

    candidates = []

    print("Mencari pasangan antar-dokumen...")

    for i in range(len(data)):

        for j in range(i + 1, len(data)):

            item_a = data[i]
            item_b = data[j]

            if item_a["document_id"] == item_b["document_id"]:
                continue

            score = float(similarity_matrix[i][j])

            candidates.append({
                "chunk_id_a": item_a["chunk_id"],
                "chunk_id_b": item_b["chunk_id"],
                "document_id_a": item_a["document_id"],
                "document_id_b": item_b["document_id"],
                "page_a": item_a["page"],
                "page_b": item_b["page"],
                "text_a": item_a["text"],
                "text_b": item_b["text"],
                "similarity_score": round(score, 6)
            })

    print(f"Jumlah pasangan antar-dokumen: {len(candidates)}")
    print()

    high = [
        item for item in candidates
        if item["similarity_score"] >= HIGH_THRESHOLD
    ]

    medium = [
        item for item in candidates
        if MEDIUM_LOW_THRESHOLD <= item["similarity_score"] < HIGH_THRESHOLD
    ]

    low = [
        item for item in candidates
        if item["similarity_score"] < MEDIUM_LOW_THRESHOLD
    ]

    print("Distribusi kandidat:")
    print(f"- HIGH   : {len(high)}")
    print(f"- MEDIUM : {len(medium)}")
    print(f"- LOW    : {len(low)}")
    print()

    random.seed(RANDOM_SEED)

    random.shuffle(high)
    random.shuffle(medium)
    random.shuffle(low)

    selected = []

    selected.extend(high[:HIGH_COUNT])
    selected.extend(medium[:MEDIUM_COUNT])
    selected.extend(low[:LOW_COUNT])

    random.shuffle(selected)

    results = []

    for index, item in enumerate(selected, start=1):

        results.append({
            "pair_id": f"PAIR_{index:03d}",
            "chunk_id_a": item["chunk_id_a"],
            "chunk_id_b": item["chunk_id_b"],
            "document_id_a": item["document_id_a"],
            "document_id_b": item["document_id_b"],
            "page_a": item["page_a"],
            "page_b": item["page_b"],
            "text_a": item["text_a"],
            "text_b": item["text_b"],
            "similarity_score": item["similarity_score"],
            "label": None
        })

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
            results,
            file,
            ensure_ascii=False,
            indent=2
        )

    print("========================================")
    print("DATASET EVALUASI BERHASIL DIBUAT")
    print("========================================")
    print(f"Jumlah pasangan : {len(results)}")
    print(f"Output          : {OUTPUT_FILE}")
    print()
    print("Label masih None.")
    print("Isi label berdasarkan penilaian manusia:")
    print("1 = plagiarisme")
    print("0 = bukan plagiarisme")


if __name__ == "__main__":
    main()
