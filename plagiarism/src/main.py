
import os
import secrets
import tempfile
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile

load_dotenv(
    Path(__file__).resolve().parents[1] / ".env"
)

from compare_with_corpus import (
    process_candidate_document,
    compare_candidate_with_corpus
)
from reference_manager import load_reference_index

app = FastAPI(
    title="Plagiarism Detection API",
    description="API untuk pemeriksaan indikasi kemiripan dokumen HSE Plan.",
    version="1.0.0"
)

AI_SERVICE_SECRET = os.getenv("AI_SERVICE_SECRET")

MODEL_NAME = "all-MiniLM-L6-v2"
MODEL_VERSION = "v1"


def verify_service_secret(secret):
    if not AI_SERVICE_SECRET:
        raise HTTPException(
            status_code=500,
            detail="AI_SERVICE_SECRET belum dikonfigurasi."
        )

    if not secret or not secrets.compare_digest(
        secret,
        AI_SERVICE_SECRET
    ):
        raise HTTPException(
            status_code=401,
            detail="Service authentication gagal."
        )


def build_result_summary(llm_analysis):
    substantive_results = [
        item for item in llm_analysis
        if item["analysis"].get("substantive_similarity") is True
    ]

    if substantive_results:
        return (
            f"Ditemukan {len(substantive_results)} bagian dengan "
            "kemiripan substantif yang memerlukan pemeriksaan petugas."
        )

    if llm_analysis:
        return (
            "Analisis AI menemukan kemiripan pada beberapa bagian, "
            "tetapi belum mengidentifikasi kesamaan substantif. "
            "Keputusan akhir tetap dilakukan oleh petugas penilai."
        )

    return (
        "Tidak ditemukan bagian yang mencapai threshold indikasi. "
        "Hasil ini bukan jaminan bahwa dokumen bebas plagiarisme."
    )


@app.get("/health")
def health_check():
    try:
        reference_index = load_reference_index()

        return {
            "success": True,
            "status": "READY",
            "model_name": MODEL_NAME,
            "model_version": MODEL_VERSION,
            "reference_documents": reference_index["total_documents"],
            "reference_chunks": reference_index["total_chunks"]
        }

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Plagiarism service belum siap: {str(error)}"
        )


@app.post("/v1/plagiarism/check")
def plagiarism_check(
    file: UploadFile = File(...),
    plagiarism_check_id: int = Form(...),
    version_id: int = Form(...),
    authorization: str | None = Header(default=None),
    x_ai_service_secret: str = Header(
        default=None,
        alias="X-AI-Service-Secret"
    )
):
    bearer = authorization[7:] if authorization and authorization.startswith("Bearer ") else None
    verify_service_secret(x_ai_service_secret or bearer)

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="File yang diterima harus berupa PDF."
        )

    temporary_path = None

    try:
        with tempfile.NamedTemporaryFile(
            suffix=".pdf",
            delete=False
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)

            while True:
                content = file.file.read(1024 * 1024)

                if not content:
                    break

                temporary_file.write(content)

        if temporary_path.stat().st_size == 0:
            raise HTTPException(
                status_code=400,
                detail="File PDF kosong."
            )

        candidate_embeddings = process_candidate_document(
            temporary_path
        )

        results = compare_candidate_with_corpus(
            candidate_embeddings
        )

        indicated_sections = results["indicated_sections"]
        llm_analysis = results["llm_analysis"]

        is_risk_flagged = len(indicated_sections) > 0

        matched_documents = results["matched_documents"]

        best_match = (
            matched_documents[0]
            if matched_documents
            else None
        )

        matched = None

        if best_match:
            matched = {
                "version_id": None,
                "reference_document_id": best_match["document_id"],
                "document_type": "HSE Plan",
                "contractor_name": None,
                "submission_no": None
            }

        return {
            "success": True,
            "message": "Pemeriksaan plagiarisme selesai.",
            "data": {
                "plagiarism_check_id": plagiarism_check_id,
                "matched_version_id": None,
                "version_id": version_id,
                "status": "COMPLETED",
                "similarity_score": results["similarity_score"],
                "is_risk_flagged": is_risk_flagged,
                "matched": matched,
                "result_summary": build_result_summary(llm_analysis),
                "model_name": MODEL_NAME,
                "model_version": MODEL_VERSION,
                "total_reference_documents": results[
                    "total_reference_documents"
                ],
                "indicated_chunk_count": results[
                    "indicated_chunk_count"
                ],
                "indicated_sections": indicated_sections,
                "matched_documents": matched_documents,
                "llm_analysis": llm_analysis
            }
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Pemeriksaan plagiarisme gagal: {str(error)}"
        )

    finally:
        if temporary_path and temporary_path.exists():
            temporary_path.unlink()

        file.file.close()
