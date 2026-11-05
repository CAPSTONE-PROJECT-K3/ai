import sys
import json
from pathlib import Path

from extract_text import extract_pdf_text
from clean_text import clean_text
from filter_text import filter_page
from chunk_text import split_into_chunks
from create_embeddings import create_embeddings
from calculate_similarity import compare_embeddings
from llm_analysis import analyze_match


INDICATION_THRESHOLD = 0.80
LLM_THRESHOLD = 0.70

OUTPUT_FILE = Path(
    "plagiarism/data/evaluation/comparison_results.json"
)


def process_document(pdf_path):
    pdf_path = Path(pdf_path)

    pages = extract_pdf_text(pdf_path)

    filtered_pages = []

    for page in pages:

        text = clean_text(page["text"])

        text, reason = filter_page(text)

        if text is not None:

            filtered_pages.append({
                "page": page["page"],
                "text": text
            })

    chunks = []

    document_id = pdf_path.stem

    chunk_number = 1

    for page in filtered_pages:

        page_chunks = split_into_chunks(
            page["text"]
        )

        for text in page_chunks:

            chunks.append({
                "chunk_id": f"{document_id}_{chunk_number:04d}",
                "document_id": document_id,
                "document_type": "HSE_PLAN",
                "page": page["page"],
                "text": text
            })

            chunk_number += 1

    return create_embeddings(chunks)


def analyze_pair(embeddings_a, embeddings_b):

    similarity_results = compare_embeddings(
        embeddings_a,
        embeddings_b
    )

    indication_results = [
        result
        for result in similarity_results
        if result["similarity_score"] >= INDICATION_THRESHOLD
    ]

    llm_results = []

    for result in similarity_results:

        if result["similarity_score"] < LLM_THRESHOLD:
            continue

        chunk_a = {
            "document_id": result["document_id"],
            "page": result["page"],
            "text": result["text"]
        }

        chunk_b = {
            "document_id": result["matched_document_id"],
            "page": result["matched_page"],
            "text": result["matched_text"]
        }

        analysis = analyze_match(
            chunk_a,
            chunk_b,
            result["similarity_score"]
        )

        llm_results.append({
            "chunk_id": result["chunk_id"],
            "matched_chunk_id": result["matched_chunk_id"],
            "similarity_score": result["similarity_score"],
            "analysis": analysis
        })

    indication_percentage = (
        len(indication_results)
        / len(similarity_results)
        * 100
        if similarity_results
        else 0
    )

    return {
        "indication_percentage": round(
            indication_percentage,
            2
        ),
        "indicated_sections": indication_results,
        "llm_analysis": llm_results
    }


def main():

    pdf_paths = sys.argv[1:]

    if len(pdf_paths) < 2:

        print("Minimal 2 dokumen.")
        return

    documents = []

    for pdf_path in pdf_paths:

        print(
            f"Memproses: {Path(pdf_path).name}"
        )

        documents.append({
            "file_name": pdf_path,
            "embeddings": process_document(
                pdf_path
            )
        })

    results = []

    for i in range(len(documents)):

        for j in range(i + 1, len(documents)):

            document_a = documents[i]
            document_b = documents[j]

            print(
                f"Membandingkan: "
                f"{Path(document_a['file_name']).name} "
                f"<-> "
                f"{Path(document_b['file_name']).name}"
            )

            comparison = analyze_pair(
                document_a["embeddings"],
                document_b["embeddings"]
            )

            results.append({
                "document_a": Path(
                    document_a["file_name"]
                ).name,
                "document_b": Path(
                    document_b["file_name"]
                ).name,
                **comparison
            })

    output = {
        "total_documents": len(documents),
        "total_comparisons": len(results),
        "indication_threshold": INDICATION_THRESHOLD,
        "llm_threshold": LLM_THRESHOLD,
        "comparisons": results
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
    print("PERBANDINGAN SELESAI")
    print("========================================")
    print(
        f"Jumlah dokumen     : {len(documents)}"
    )
    print(
        f"Jumlah perbandingan: {len(results)}"
    )
    print(
        f"Output JSON        : {OUTPUT_FILE}"
    )


if __name__ == "__main__":
    main()
