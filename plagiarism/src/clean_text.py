from pathlib import Path
import json
import re

INPUT_FILE = Path("plagiarism/data/processed/documents.json")
OUTPUT_FILE = Path("plagiarism/data/processed/documents_clean.json")


def clean_text(text):
    text = text.replace("\n", " ")
    text = re.sub(r"\s+", " ", text)
    text = text.strip()

    return text


def main():
    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        documents = json.load(file)

    for document in documents:
        for page in document["pages"]:
            page["text"] = clean_text(page["text"])

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(
            documents,
            file,
            ensure_ascii=False,
            indent=2
        )

    print("Cleaning selesai.")
    print(f"Output: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
