from pathlib import Path
import json
import re

INPUT_FILE = Path("plagiarism/data/processed/documents_clean.json")
OUTPUT_FILE = Path("plagiarism/data/processed/documents_filtered.json")

DISCLAIMER_PATTERNS = [
    r"in preparing any country program or strategy",
    r"asian development bank does not intend",
    r"does not intend to make any judgments",
    r"the views expressed herein do not necessarily represent",
    r"your attention is directed to the .*terms of use",
    r"important note about your report",
    r"the sole purpose of this report",
    r"jacobs has relied upon",
    r"jacobs has not attempted to verify",
    r"no other warranty or guarantee",
    r"no responsibility is accepted by jacobs",
]

HEADER_FOOTER_PATTERNS = [
    r"doc\.?\s*no\.?\s*:?",
    r"document\s+no\.?\s*:?",
    r"rev\.?\s*no\.?\s*:?",
    r"revision\s+no\.?\s*:?",
    r"page\s+\d+\s+of\s+\d+",
    r"page\s*\|\s*\d+",
    r"\bpage\s+\d+\b",
    r"official use only",
]

TOC_PATTERNS = [
    r"table\s+of\s+contents",
    r"contents",
]

def normalize_text(text):
    text = text.lower()

    text = re.sub(r"\s+", " ", text)

    return text.strip()

def is_disclaimer(text):
    normalized = normalize_text(text)

    matched_patterns = []

    for pattern in DISCLAIMER_PATTERNS:
        if re.search(pattern, normalized):
            matched_patterns.append(pattern)

    return matched_patterns

def remove_header_footer(text):
    cleaned = text

    for pattern in HEADER_FOOTER_PATTERNS:
        cleaned = re.sub(
            pattern,
            " ",
            cleaned,
            flags=re.IGNORECASE
        )

    cleaned = re.sub(r"\s+", " ", cleaned)

    return cleaned.strip()

def is_table_of_contents(text):
    normalized = normalize_text(text)

    for pattern in TOC_PATTERNS:
        if re.search(pattern, normalized):
            return True

    dot_leader = len(re.findall(r"\.{3,}\s*\d+", text))

    if dot_leader >= 3:
        return True

    return False

def is_empty_or_noise(text):
    normalized = normalize_text(text)

    if not normalized:
        return True

    alphanumeric = re.sub(r"[^a-zA-Z]", "", normalized)

    if len(alphanumeric) < 20:
        return True

    return False

def filter_page(text):

    if is_empty_or_noise(text):
        return None, "empty_or_noise"

    disclaimer_matches = is_disclaimer(text)

    if disclaimer_matches:
        return None, "disclaimer"

    if is_table_of_contents(text):
        return None, "table_of_contents"

    cleaned_text = remove_header_footer(text)

    if is_empty_or_noise(cleaned_text):
        return None, "administrative_text"

    return cleaned_text, None

def main():

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        documents = json.load(file)

    filtered_documents = []

    statistics = {
        "total_pages": 0,
        "kept_pages": 0,
        "removed_pages": 0,
        "reasons": {}
    }

    for document in documents:

        filtered_pages = []

        for page in document["pages"]:

            statistics["total_pages"] += 1

            page_number = page["page"]
            original_text = page["text"]

            filtered_text, reason = filter_page(original_text)

            if filtered_text is not None:

                filtered_pages.append({
                    "page": page_number,
                    "text": filtered_text
                })

                statistics["kept_pages"] += 1

            else:

                statistics["removed_pages"] += 1

                if reason not in statistics["reasons"]:
                    statistics["reasons"][reason] = 0

                statistics["reasons"][reason] += 1

        if filtered_pages:

            filtered_document = {
                "document_id": document["document_id"],
                "file_name": document["file_name"],
                "document_type": document["document_type"],
                "pages": filtered_pages
            }

            filtered_documents.append(filtered_document)

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(
            filtered_documents,
            file,
            ensure_ascii=False,
            indent=2
        )

    print()
    print("========================================")
    print("FILTERING SELESAI")
    print("========================================")

    print(f"Total halaman     : {statistics['total_pages']}")
    print(f"Halaman disimpan  : {statistics['kept_pages']}")
    print(f"Halaman dihapus   : {statistics['removed_pages']}")

    print()
    print("Alasan halaman dihapus:")

    if statistics["reasons"]:

        for reason, count in statistics["reasons"].items():
            print(f"- {reason}: {count}")

    else:
        print("- Tidak ada")

    print()
    print(f"Output: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
