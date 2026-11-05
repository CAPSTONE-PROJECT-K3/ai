from pathlib import Path
from pypdf import PdfReader
import json


INPUT_DIR = Path("plagiarism/data/raw")
OUTPUT_FILE = Path("plagiarism/data/processed/documents.json")


def extract_pdf_text(pdf_path):
    reader = PdfReader(pdf_path)

    pages = []

    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text()

        if text:
            pages.append({
                "page": page_number,
                "text": text
            })

    return pages


def main():
    documents = []

    for pdf_file in INPUT_DIR.glob("*.pdf"):
        print(f"Memproses: {pdf_file.name}")

        pages = extract_pdf_text(pdf_file)

        document = {
            "document_id": pdf_file.stem,
            "file_name": pdf_file.name,
            "document_type": "HSE_PLAN",
            "pages": pages
        }

        documents.append(document)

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
            documents,
            file,
            ensure_ascii=False,
            indent=2
        )

    print()
    print("Ekstraksi selesai.")
    print(f"Jumlah dokumen: {len(documents)}")
    print(f"Output: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
