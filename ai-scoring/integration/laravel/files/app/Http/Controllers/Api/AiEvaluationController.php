<?php

namespace App\Http\Controllers\Api;

use App\Models\EvaluationDetail;
use App\Services\AiScoring\AiScoringClient;
use App\Services\AiScoring\AiScoringException;
use App\Services\AiScoring\SubmissionDocumentSource;
use App\Services\EvaluationResultService;
use DomainException;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Cache;
use Illuminate\Support\Facades\DB;
use InvalidArgumentException;

class AiEvaluationController extends ApiController
{
    public function __construct(
        private readonly AiScoringClient $aiScoringClient,
        private readonly SubmissionDocumentSource $documentSource,
        private readonly EvaluationResultService $evaluationResultService
    ) {}

    public function store(
        Request $request,
        int $id
    ): JsonResponse {
        $user = $request->user();

        if ($user === null) {
            return $this->error(
                'Autentikasi diperlukan',
                [],
                401
            );
        }

        if ($user->role?->name !== 'auditor') {
            return $this->error(
                'Akses ditolak',
                [],
                403
            );
        }

        $submission = DB::table('submissions')
            ->where('submission_id', $id)
            ->first([
                'submission_id',
                'job_type_id',
                'status',
            ]);

        if ($submission === null) {
            return $this->error(
                'Pengajuan tidak ditemukan',
                [],
                404
            );
        }

        $isAssigned = DB::table('auditor_assignments')
            ->where('submission_id', $id)
            ->where('auditor_id', $user->getAuthIdentifier())
            ->whereIn('status', [
                'PENDING',
                'IN_PROGRESS',
            ])
            ->exists();

        if (! $isAssigned) {
            return $this->error(
                'Pengajuan bukan bagian dari tugas auditor',
                [],
                403
            );
        }

        if ($submission->status !== 'EVALUATION') {
            return $this->error(
                'Pengajuan belum berada pada tahap evaluasi',
                [],
                409
            );
        }

        $template = DB::table('evaluation_templates')
            ->where('job_type_id', $submission->job_type_id)
            ->where('is_active', true)
            ->orderByDesc('version')
            ->first(['template_id']);

        if ($template === null) {
            return $this->error(
                'Template evaluasi aktif untuk jenis pekerjaan ini belum ada',
                [],
                422
            );
        }

        $templateId = (int) $template->template_id;

        $criteria = DB::table('evaluation_template_criteria as etc')
            ->join(
                'evaluation_criteria as ec',
                'ec.criterion_id',
                '=',
                'etc.criterion_id'
            )
            ->where('etc.template_id', $templateId)
            ->orderBy('etc.sort_order')
            ->get([
                'ec.criterion_id',
                'ec.name',
                'ec.description',
                'etc.weight',
            ])
            ->map(fn (object $criterion): array => [
                'criterion_id' => (int) $criterion->criterion_id,
                'name' => $criterion->name,
                'weight' => (float) $criterion->weight,
                'description' => $criterion->description,
            ])
            ->all();

        $documents = $this->documentSource->forSubmission($id);

        if ($documents === []) {
            return $this->error(
                'Pengajuan tidak memiliki dokumen PDF untuk dinilai',
                [],
                422
            );
        }

        // Satu pengajuan hanya boleh dinilai sekali dalam satu waktu (mencegah klik ganda memanggil LLM dua kali).
        $lock = Cache::lock("ai-scoring:submission:{$id}", 600);

        if (! $lock->get()) {
            return $this->error(
                'Auto-scoring untuk pengajuan ini sedang berjalan',
                [],
                409
            );
        }

        // Penilaian LLM butuh puluhan detik; max_execution_time bawaan PHP (30 detik) terlalu pendek.
        set_time_limit((int) config('services.ai_scoring.timeout', 300) + 30);

        try {
            $response = $this->aiScoringClient->score(
                $id,
                $templateId,
                $criteria,
                $documents
            );

            $evaluation = $this->evaluationResultService->saveAiDraft(
                $id,
                $templateId,
                $response['result'],
                $response['raw_response'],
                $response['model_name'],
                $response['model_version'],
                (float) $response['inference_duration_sec']
            );
        } catch (AiScoringException $exception) {
            return $this->error(
                $exception->getMessage(),
                [],
                $exception->status
            );
        } catch (DomainException $exception) {
            return $this->error(
                $exception->getMessage(),
                [],
                409
            );
        } catch (InvalidArgumentException $exception) {
            return $this->error(
                $exception->getMessage(),
                [],
                422
            );
        } finally {
            $lock->release();
        }

        return $this->success(
            [
                'evaluation_id' => $evaluation->evaluation_id,
                'submission_id' => $evaluation->submission_id,
                'type' => $evaluation->type,
                'status' => $evaluation->status,
                'score' => (float) $evaluation->score,
                'confidence' => $evaluation->confidence !== null
                    ? (float) $evaluation->confidence
                    : null,
                'recommendation' => $evaluation->recommendation,
                'model_name' => $evaluation->model_name,
                'model_version' => $evaluation->model_version,
                'inference_duration_sec' => (float) $evaluation->inference_duration_sec,
                'details' => $evaluation->details
                    ->map(
                        fn (EvaluationDetail $detail): array => [
                            'criterion_id' => $detail->criterion_id,
                            'name' => $detail->criterion?->name,
                            'score' => (float) $detail->score,
                            'weight' => (float) $detail->weight,
                            'note' => $detail->note,
                            'risk_flag' => $detail->risk_flag,
                        ]
                    )
                    ->values()
                    ->all(),
            ],
            'Draft auto-scoring berhasil dibuat',
            201
        );
    }
}
