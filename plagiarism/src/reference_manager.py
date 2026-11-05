
from pathlib import Path
import json


ROOT = Path(__file__).resolve().parents[1]
INPUT_FILE = ROOT / "data/processed/embeddings.json"

OUTPUT_FILE = ROOT / "data/reference_index/reference_embeddings.json"

MODEL_NAME = "all-MiniLM-L6-v2"

EXPECTED_REFERENCE_IDS = {
    "ADB-50182-001_udZaryl",
    "Dokumen-Contoh-HSE-PLAN",
    "P16053312e8a4f0c197701bda4bffe8780",
    "P170664-10408eb2-cb1e-48f0-b1ba-33363fd756e4",
    "pdfcoffee.com_hse-plan-subcontractor-3-1docx-pdf-free"
}


def build_reference_index():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"File tidak ditemukan: {INPUT_FILE}"
        )

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        embeddings = json.load(file)

    if not embeddings:
        raise ValueError("File embeddings.json kosong.")

    found_ids = {
        item["document_id"]
        for item in embeddings
    }

    missing_ids = EXPECTED_REFERENCE_IDS - found_ids
    unexpected_ids = found_ids - EXPECTED_REFERENCE_IDS

    if missing_ids or unexpected_ids:
        raise ValueError(
            "Dokumen dalam embeddings.json tidak sesuai dengan "
            "lima dokumen referensi yang ditentukan.\n"
            f"Dokumen hilang: {sorted(missing_ids)}\n"
            f"Dokumen tidak dikenal: {sorted(unexpected_ids)}"
        )

    documents = []

    for document_id in sorted(EXPECTED_REFERENCE_IDS):
        document_chunks = [
            item for item in embeddings
            if item["document_id"] == document_id
        ]

        documents.append({
            "document_id": document_id,
            "file_name": f"{document_id}.pdf",
            "document_type": "HSE_PLAN",
            "chunk_count": len(document_chunks)
        })

    reference_index = {
        "schema_version": 1,
        "model_name": MODEL_NAME,
        "total_documents": len(documents),
        "total_chunks": len(embeddings),
        "documents": documents,
        "chunks": embeddings
    }

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(
            reference_index,
            file,
            ensure_ascii=False,
            indent=2
        )

    print()
    print("========================================")
    print("REFERENCE INDEX SELESAI")
    print("========================================")
    print(f"Jumlah dokumen : {len(documents)}")
    print(f"Jumlah chunk   : {len(embeddings)}")
    print(f"Model          : {MODEL_NAME}")
    print(f"Output         : {OUTPUT_FILE}")


def load_reference_index():
    if not OUTPUT_FILE.exists():
        raise FileNotFoundError(
            "Reference index belum tersedia. "
            "Jalankan reference_manager.py terlebih dahulu."
        )

    with open(OUTPUT_FILE, "r", encoding="utf-8") as file:
        reference_index = json.load(file)

    if reference_index.get("model_name") != MODEL_NAME:
        raise ValueError(
            "Model embedding pada reference index tidak sesuai."
        )

    if reference_index.get("total_documents") != 5:
        raise ValueError(
            "Reference index harus berisi lima dokumen."
        )

    return reference_index


if __name__ == "__main__":
    build_reference_index()
