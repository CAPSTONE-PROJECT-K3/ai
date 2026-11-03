<?php

namespace App\Services\AiScoring;

interface SubmissionDocumentSource
{
    /**
     * Dokumen PDF versi terbaru milik sebuah pengajuan.
     *
     * @return list<array{
     *     document_id: int|string,
     *     document_type: string,
     *     file_name: string,
     *     contents: string
     * }>
     */
    public function forSubmission(int $submissionId): array;
}
