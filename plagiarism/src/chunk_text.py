from pathlib import Path
import json
import re

INPUT_FILE = Path("plagiarism/data/processed/documents_filtered.json")
OUTPUT_FILE = Path("plagiarism/data/processed/chunks.json")

SENTENCES_PER_CHUNK = 3


def split_into_chunks(text, sentences_per_chunk=SENTENCES_PER_CHUNK):

    sentences = re.split(r"(?<=[.!?])\s+", text)

    chunks = []
    current_chunk = []

    for sentence in sentences:
        sentence = sentence.strip()

        if not sentence:
            continue

        current_chunk.append(sentence)

        if len(current_chunk) >= sentences_per_chunk:
            chunks.append(" ".join(current_chunk))
            current_chunk = []

    if current_chunk:
        chunks.append(" ".join(current_chunk))

    return chunks


def main():

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        documents = json.load(file)

    all_chunks = []
    chunk_number = 1

    for document in documents:

        document_id = document["document_id"]
        document_type = document["document_type"]

        for page in document["pages"]:

            page_number = page["page"]
            text = page["text"]

            chunks = split_into_chunks(text)

            for chunk_text in chunks:

                chunk = {
                    "chunk_id": f"{document_id}_{chunk_number:04d}",
                    "document_id": document_id,
                    "document_type": document_type,
                    "page": page_number,
                    "text": chunk_text
                }

                all_chunks.append(chunk)
                chunk_number += 1

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(
            all_chunks,
            file,
            ensure_ascii=False,
            indent=2
        )

    print()
    print("========================================")
    print("CHUNKING SELESAI")
    print("========================================")
    print(f"Jumlah dokumen : {len(documents)}")
    print(f"Jumlah chunk   : {len(all_chunks)}")
    print(f"Output         : {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
