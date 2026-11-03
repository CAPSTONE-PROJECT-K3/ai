<?php

namespace App\Services\AiScoring;

use Illuminate\Http\Client\ConnectionException;
use Illuminate\Support\Facades\Http;

class AiScoringClient
{
    /**
     * @param  list<array{
     *     criterion_id: int,
     *     name: string,
     *     weight: float,
     *     description: string|null
     * }>  $criteria
     * @param  list<array{
     *     document_id: int|string,
     *     document_type: string,
     *     file_name: string,
     *     contents: string
     * }>  $documents
     * @return array{
     *     result: array{
     *         confidence: float,
     *         recommendation: string,
     *         details: list<array{criterion_id: int, score: int, note: string, risk_flag: string}>
     *     },
     *     raw_response: array<string, mixed>,
     *     model_name: string,
     *     model_version: string,
     *     inference_duration_sec: float,
     *     score: float,
     *     recommendation_level: string
     * }
     */
    public function score(
        int $submissionId,
        int $templateId,
        array $criteria,
        array $documents
    ): array {
        $url = config('services.ai_scoring.url');
        $secret = config('services.ai_scoring.secret');

        if (blank($url) || blank($secret)) {
            throw new AiScoringException(
                'Layanan AI belum dikonfigurasi',
                503
            );
        }

        $payload = [
            'submission_id' => $submissionId,
            'template_id' => $templateId,
            'criteria' => $criteria,
            'documents' => array_map(
                fn (array $document): array => [
                    'document_id' => $document['document_id'],
                    'document_type' => $document['document_type'],
                    'file_name' => $document['file_name'],
                    'content_base64' => base64_encode($document['contents']),
                ],
                $documents
            ),
        ];

        try {
            $response = Http::baseUrl($url)
                ->withHeaders([
                    'X-AI-Service-Secret' => $secret,
                ])
                ->timeout((int) config('services.ai_scoring.timeout', 300))
                ->acceptJson()
                ->post('/v1/score', $payload);
        } catch (ConnectionException $exception) {
            throw new AiScoringException(
                'Layanan AI tidak dapat dihubungi',
                503,
                $exception
            );
        }

        if ($response->failed()) {
            $detail = $response->json('detail');
            $message = is_array($detail)
                ? ($detail['message'] ?? null)
                : $detail;

            throw new AiScoringException(
                is_string($message) && $message !== ''
                    ? $message
                    : 'Layanan AI gagal memproses dokumen',
                $response->status() === 422 ? 422 : 502
            );
        }

        return $response->json();
    }
}
