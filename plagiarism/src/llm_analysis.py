from pathlib import Path
import json
import os

from dotenv import load_dotenv
from openai import OpenAI

LLM_MODEL_NAME = "openai/gpt-5.6"

OUTPUT_FILE = Path(
    "plagiarism/data/evaluation/llm_analysis.json"
)

load_dotenv()

API_KEY = os.getenv(
    "OPENROUTER_API_KEY"
)

if not API_KEY:
    raise ValueError(
        "OPENROUTER_API_KEY tidak ditemukan. "
    )


client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=API_KEY
)


def build_prompt(
    chunk_a,
    chunk_b,
    similarity_score
):

    return f"""
Anda adalah sistem analisis pendukung untuk deteksi
indikasi plagiarisme pada dokumen HSE/K3.

Tugas Anda adalah menganalisis apakah kemiripan antara
dua potongan teks merupakan kemiripan substantif atau
hanya kemiripan yang umum terjadi pada dokumen HSE/K3.

Anda TIDAK menentukan keputusan akhir plagiarisme.
Keputusan akhir tetap dilakukan oleh petugas penilai.

Nilai cosine similarity:
{similarity_score:.4f}

========================
DOKUMEN A
========================

Document ID:
{chunk_a["document_id"]}

Halaman:
{chunk_a["page"]}

Teks:
{chunk_a["text"]}


========================
DOKUMEN B
========================

Document ID:
{chunk_b["document_id"]}

Halaman:
{chunk_b["page"]}

Teks:
{chunk_b["text"]}


========================
KLASIFIKASI
========================

Gunakan salah satu kategori berikut:

substantive:
Kesamaan isi atau redaksi sangat spesifik dan
mengindikasikan kemungkinan penyalinan langsung.

standardized_regulatory:
Kesamaan berasal dari peraturan, standar,
ketentuan resmi, atau redaksi yang memang
bersifat standar.

common_hse_content:
Kesamaan berasal dari praktik atau topik HSE/K3
yang umum, misalnya APD, JSA, toolbox meeting,
housekeeping, pelaporan kecelakaan, dan sebagainya.

unrelated:
Tidak terdapat kesamaan substantif yang berarti.

========================
ATURAN
========================

1. Similarity tinggi tidak otomatis berarti plagiarisme.

2. Perhatikan konteks HSE/K3.

3. Jangan menganggap istilah atau prosedur HSE umum
   sebagai penyalinan.

4. Jika teks memiliki kesamaan redaksi yang spesifik,
   struktur yang sangat mirip, dan isi yang sama,
   gunakan "substantive".

5. Jika classification adalah "substantive",
   substantive_similarity harus true.

6. Jika classification bukan "substantive",
   substantive_similarity harus false.

7. Jika substantive_similarity true,
   requires_human_review harus true.

8. Jika bukan substantive, requires_human_review
   biasanya false.

9. Berikan alasan singkat dalam bahasa Indonesia.

Kembalikan hanya JSON dengan format:

{{
    "classification": "...",
    "substantive_similarity": true,
    "requires_human_review": true,
    "reason": "..."
}}
"""


def analyze_match(
    chunk_a,
    chunk_b,
    similarity_score
):

    prompt = build_prompt(
        chunk_a,
        chunk_b,
        similarity_score
    )

    response = client.chat.completions.create(
        model=LLM_MODEL_NAME,
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0,
        max_tokens=1000
    )

    content = (
        response.choices[0]
        .message
        .content
    )

    if not content:
        raise ValueError(
            "LLM tidak mengembalikan response."
        )

    content = content.strip()

    if content.startswith("```"):

        content = content.replace(
            "```json",
            ""
        )

        content = content.replace(
            "```",
            ""
        )

        content = content.strip()

    result = json.loads(
        content
    )

    return result


def main():

    print(
        "========================================"
    )
    print(
        "OPENROUTER LLM PLAGIARISM ANALYSIS"
    )
    print(
        "========================================"
    )

    print()
    print(
        f"Model : {LLM_MODEL_NAME}"
    )

    print()
    print(
        "File ini sekarang berfungsi sebagai modul"
    )
    print(
        "LLM dan dapat dipanggil oleh "
        "compare_documents.py."
    )


if __name__ == "__main__":
    main()
