from pathlib import Path
import json

from sentence_transformers import SentenceTransformer


INPUT_FILE = Path("plagiarism/data/processed/chunks.json")
OUTPUT_FILE = Path("plagiarism/data/processed/embeddings.json")

MODEL_NAME = "all-MiniLM-L6-v2"


def create_embeddings(chunks):

    if not chunks:
        return []

    print()
    print(f"Memuat model: {MODEL_NAME}")

    model = SentenceTransformer(MODEL_NAME)

    texts = [
        chunk["text"]
        for chunk in chunks
    ]

    print()
    print("Membuat embedding...")

    embeddings = model.encode(
        texts,
        show_progress_bar=True,
        normalize_embeddings=True
    )

    results = []

    for chunk, embedding in zip(chunks, embeddings):

        result = {
            "chunk_id": chunk["chunk_id"],
            "document_id": chunk["document_id"],
            "document_type": chunk["document_type"],
            "page": chunk["page"],
            "text": chunk["text"],
            "embedding": embedding.tolist()
        }

        results.append(result)

    return results


def main():

    print("Membaca chunks...")

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        chunks = json.load(file)

    print(f"Jumlah chunk: {len(chunks)}")

    if not chunks:
        print("Tidak ada chunk untuk diproses.")
        return

    results = create_embeddings(chunks)

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(
            results,
            file,
            ensure_ascii=False,
            indent=2
        )

    embedding_dimension = len(results[0]["embedding"])

    print()
    print("========================================")
    print("EMBEDDING SELESAI")
    print("========================================")
    print(f"Model              : {MODEL_NAME}")
    print(f"Jumlah chunk       : {len(results)}")
    print(f"Dimensi embedding  : {embedding_dimension}")
    print(f"Output              : {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
