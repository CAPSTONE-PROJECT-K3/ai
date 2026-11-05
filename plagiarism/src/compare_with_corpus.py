
import json
from pathlib import Path

from extract_text import extract_pdf_text
from clean_text import clean_text
from filter_text import filter_page
from chunk_text import split_into_chunks
from create_embeddings import create_embeddings
from calculate_similarity import compare_embeddings
from llm_analysis import analyze_match
from reference_manager import load_reference_index


INDICATION_THRESHOLD = 0.80
LLM_THRESHOLD = 0.70

OUTPUT_FILE = Path(
    "plagiarism/data/evaluation/corpus_comparison_results.json"
)


def process_candidate_document(pdf_path):
    pdf_path = Path(pdf_path)

    pages = extract_pdf_text(pdf_path)

    chunks = []
    chunk_number = 1

    for page in pages:
        text = clean_text(page["text"])
        filtered_text, _reason = filter_page(text)

        if filtered_text is None:
            continue

        page_chunks = split_into_chunks(filtered_text)

        for text in page_chunks:
            chunks.append({
                "chunk_id": f"{pdf_path.stem}_{chunk_number:04d}",
                "document_id": pdf_path.stem,
                "document_type": "HSE_PLAN",
                "page": page["page"],
                "text": text
            })

            chunk_number += 1

    if not chunks:
        raise ValueError(
            f"Tidak ada chunk yang dapat diproses dari {pdf_path.name}"
        )

    print(f"Jumlah chunk kandidat: {len(chunks)}")

    return create_embeddings(chunks)


def compare_candidate_with_corpus(candidate_embeddings):
    reference_index = load_reference_index()
    reference_embeddings = reference_index["chunks"]

    print()
    print("========================================")
    print("MEMBANDINGKAN DENGAN KORPUS REFERENSI")
    print("========================================")
    print(f"Dokumen referensi : {reference_index['total_documents']}")
    print(f"Chunk referensi   : {len(reference_embeddings)}")

    similarity_results = compare_embeddings(
        candidate_embeddings,
        reference_embeddings
    )

    if not similarity_results:
        raise ValueError("Tidak ada hasil perbandingan.")

    indication_results = [
        result
        for result in similarity_results
        if result["similarity_score"] >= INDICATION_THRESHOLD
    ]

    llm_results = []

    print()
    print("Menjalankan analisis LLM...")

    for index, result in enumerate(similarity_results, start=1):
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
            "matched_document_id": result["matched_document_id"],
            "similarity_score": result["similarity_score"],
            "analysis": analysis
        })

        print(
            f"Analisis LLM selesai: "
            f"{len(llm_results)}"
        )

    indication_percentage = (
        len(indication_results)
        / len(similarity_results)
        * 100
    )

    document_statistics = {}

    for result in similarity_results:
        document_id = result["matched_document_id"]

        if document_id not in document_statistics:
            document_statistics[document_id] = {
                "matched_chunk_count": 0,
                "indicated_chunk_count": 0,
                "total_similarity": 0.0
            }

        stats = document_statistics[document_id]
        stats["matched_chunk_count"] += 1
        stats["total_similarity"] += result["similarity_score"]

        if result["similarity_score"] >= INDICATION_THRESHOLD:
            stats["indicated_chunk_count"] += 1

    matched_documents = []

    for document_id, stats in document_statistics.items():
        average_similarity = (
            stats["total_similarity"]
            / stats["matched_chunk_count"]
        )

        matched_documents.append({
            "document_id": document_id,
            "matched_chunk_count": stats["matched_chunk_count"],
            "indicated_chunk_count": stats["indicated_chunk_count"],
            "average_similarity": round(average_similarity, 6)
        })

    matched_documents.sort(
        key=lambda item: (
            item["indicated_chunk_count"],
            item["matched_chunk_count"],
            item["average_similarity"]
        ),
        reverse=True
    )

    return {
        "total_candidate_chunks": len(candidate_embeddings),
        "total_reference_documents": reference_index["total_documents"],
        "total_reference_chunks": len(reference_embeddings),
        "indication_threshold": INDICATION_THRESHOLD,
        "llm_threshold": LLM_THRESHOLD,
        "similarity_score": round(indication_percentage, 2),
        "indicated_chunk_count": len(indication_results),
        "indicated_sections": indication_results,
        "matched_documents": matched_documents,
        "llm_analysis": llm_results
    }


def main():
    import sys

    if len(sys.argv) != 2:
        print(
            "Penggunaan: python plagiarism/src/compare_with_corpus.py "
            '"path/dokumen_kandidat.pdf"'
        )
        return

    candidate_path = Path(sys.argv[1])

    if not candidate_path.exists():
        print(f"File tidak ditemukan: {candidate_path}")
        return

    print("========================================")
    print("PLAGIARISM CHECK")
    print("========================================")
    print(f"Dokumen kandidat: {candidate_path.name}")

    print()
    print("Memproses dokumen kandidat...")

    candidate_embeddings = process_candidate_document(
        candidate_path
    )

    results = compare_candidate_with_corpus(
        candidate_embeddings
    )

    output = {
        "candidate_document": candidate_path.name,
        **results
    }

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(
            output,
            file,
            ensure_ascii=False,
            indent=2
        )

    print()
    print("========================================")
    print("PLAGIARISM CHECK SELESAI")
    print("========================================")
    print(f"Similarity Score : {results['similarity_score']}%")
    print(
        f"Bagian terindikasi: "
        f"{results['indicated_chunk_count']}"
    )
    print(
        f"Dokumen pembanding: "
        f"{results['total_reference_documents']}"
    )
    print(f"Output JSON      : {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
