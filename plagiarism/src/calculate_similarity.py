from pathlib import Path
import json
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity


INPUT_FILE = Path("plagiarism/data/processed/embeddings.json")
OUTPUT_FILE = Path("plagiarism/data/processed/similarity_checks.json")

LOW_THRESHOLD = 0.50
HIGH_THRESHOLD = 0.75


def get_risk_flag(score):
    if score >= HIGH_THRESHOLD:
        return "HIGH"
    elif score >= LOW_THRESHOLD:
        return "MEDIUM"
    else:
        return "LOW"

def compare_embeddings(chunks_a, chunks_b):

    if not chunks_a or not chunks_b:
        return []

    embeddings_a = np.array([
        item["embedding"]
        for item in chunks_a
    ])

    embeddings_b = np.array([
        item["embedding"]
        for item in chunks_b
    ])

    print()
    print("Menghitung cosine similarity...")

    similarity_matrix = cosine_similarity(
        embeddings_a,
        embeddings_b
    )

    results = []

    for i, current_item in enumerate(chunks_a):

        best_score = -1.0
        best_match_index = None

        for j, score in enumerate(similarity_matrix[i]):

            if score > best_score:
                best_score = float(score)
                best_match_index = j

        if best_match_index is not None:
            matched_item = chunks_b[best_match_index]

            risk_flag = get_risk_flag(best_score)

            result = {
                "chunk_id": current_item["chunk_id"],
                "document_id": current_item["document_id"],
                "document_type": current_item["document_type"],
                "page": current_item["page"],
                "text": current_item["text"],

                "matched_chunk_id": matched_item["chunk_id"],
                "matched_document_id": matched_item["document_id"],
                "matched_document_type": matched_item["document_type"],
                "matched_page": matched_item["page"],
                "matched_text": matched_item["text"],

                "similarity_score": round(best_score, 6),
                "risk_flag": risk_flag
            }

            results.append(result)

    return results


def main():
    print("Membaca embeddings...")

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    if not data:
        print("Tidak ada embedding untuk diproses.")
        return

    print(f"Jumlah chunk: {len(data)}")

    embeddings = np.array([
        item["embedding"]
        for item in data
    ])

    print()
    print("Menghitung cosine similarity...")

    similarity_matrix = cosine_similarity(embeddings)

    results = []

    for i, current_item in enumerate(data):

        best_score = -1.0
        best_match_index = None

        for j, score in enumerate(similarity_matrix[i]):

            if i == j:
                continue

            if current_item["document_id"] == data[j]["document_id"]:
                continue

            if score > best_score:
                best_score = float(score)
                best_match_index = j

        if best_match_index is not None:
            matched_item = data[best_match_index]

            risk_flag = get_risk_flag(best_score)

            result = {
                "chunk_id": current_item["chunk_id"],
                "document_id": current_item["document_id"],
                "document_type": current_item["document_type"],
                "page": current_item["page"],
                "text": current_item["text"],

                "matched_chunk_id": matched_item["chunk_id"],
                "matched_document_id": matched_item["document_id"],
                "matched_document_type": matched_item["document_type"],
                "matched_page": matched_item["page"],
                "matched_text": matched_item["text"],

                "similarity_score": round(best_score, 6),
                "risk_flag": risk_flag
            }

            results.append(result)

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(
            results,
            file,
            ensure_ascii=False,
            indent=2
        )

    print()
    print("========================================")
    print("COSINE SIMILARITY SELESAI")
    print("========================================")
    print(f"Jumlah pemeriksaan : {len(results)}")
    print(f"Low threshold     : {LOW_THRESHOLD}")
    print(f"High threshold    : {HIGH_THRESHOLD}")
    print(f"Output             : {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
