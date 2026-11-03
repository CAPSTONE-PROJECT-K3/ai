<?php

namespace App\Services\AiScoring;

use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Storage;
use Illuminate\Support\Str;

/**
 * Membaca dokumen sesuai ERD proposal (submission_documents, document_types, document_versions).
 * Tabel-tabel ini belum ada di migrasi; sesuaikan nama kolom bila migrasinya berbeda dari ERD.
 */
class ErdSubmissionDocumentSource implements SubmissionDocumentSource
{
    public function forSubmission(int $submissionId): array
    {
        $disk = Storage::disk(
            config('services.ai_scoring.document_disk')
                ?? config('filesystems.default')
        );

        $documents = DB::table('submission_documents as sd')
            ->join(
                'document_types as dt',
                'dt.document_type_id',
                '=',
                'sd.document_type_id'
            )
            ->where('sd.submission_id', $submissionId)
            ->orderBy('sd.submission_document_id')
            ->get([
                'sd.submission_document_id',
                'dt.name',
                'dt.category',
            ]);

        $result = [];

        foreach ($documents as $document) {
            $version = DB::table('document_versions')
                ->where(
                    'submission_document_id',
                    $document->submission_document_id
                )
                ->orderByDesc('version_no')
                ->first([
                    'file_name',
                    'file_path',
                ]);

            if (
                $version === null
                || ! Str::endsWith(Str::lower($version->file_name), '.pdf')
                || ! $disk->exists($version->file_path)
            ) {
                continue;
            }

            $result[] = [
                'document_id' => $document->submission_document_id,
                'document_type' => $this->documentType(
                    $document->name,
                    $document->category
                ),
                'file_name' => $version->file_name,
                'contents' => $disk->get($version->file_path),
            ];
        }

        return $result;
    }

    private function documentType(
        string $name,
        ?string $category
    ): string {
        $label = Str::lower("{$name} {$category}");

        return match (true) {
            Str::contains($label, ['jsa', 'job safety']) => 'jsa',
            Str::contains($label, ['hse plan', 'hsse plan', 'rk3k', 'rkk', 'rencana k3', 'rencana keselamatan']) => 'hse_plan',
            default => Str::snake($name),
        };
    }
}
