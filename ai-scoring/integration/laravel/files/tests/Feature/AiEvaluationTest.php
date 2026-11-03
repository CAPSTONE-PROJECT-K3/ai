<?php

use App\Models\EvaluationCriterion;
use App\Models\EvaluationTemplate;
use App\Models\JobType;
use App\Models\User;
use App\Services\AiScoring\SubmissionDocumentSource;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Http\Client\Request;
use Illuminate\Support\Facades\Cache;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Http;

uses(RefreshDatabase::class);

beforeEach(function () {
    $this->admin = User::factory()->admin()->create();
    $this->auditor = User::factory()->auditor()->create();
    $this->otherAuditor = User::factory()->auditor()->create();
    $job = JobType::create(['name' => 'Kerja ketinggian', 'is_active' => true]);
    $this->hazard = EvaluationCriterion::create(['name' => 'Identifikasi Bahaya & Penilaian Risiko', 'evaluation_type' => 'AI', 'is_active' => true]);
    $this->control = EvaluationCriterion::create(['name' => 'Pengendalian Risiko & APD', 'evaluation_type' => 'AI', 'is_active' => true]);
    $this->template = EvaluationTemplate::create(['name' => 'Template AI', 'job_type_id' => $job->job_type_id, 'version' => 1, 'is_active' => true]);
    DB::table('evaluation_template_criteria')->insert([
        ['template_id' => $this->template->template_id, 'criterion_id' => $this->hazard->criterion_id, 'weight' => 60, 'sort_order' => 1],
        ['template_id' => $this->template->template_id, 'criterion_id' => $this->control->criterion_id, 'weight' => 40, 'sort_order' => 2],
    ]);
    DB::table('contractors')->insert(['contractor_id' => 1, 'company_name' => 'PT Uji']);
    DB::table('submissions')->insert(['submission_id' => 1, 'submission_no' => 'AI-1', 'contractor_id' => 1, 'job_type_id' => $job->job_type_id, 'status' => 'SUBMITTED', 'submitted_at' => now()]);

    $this->actingAs($this->admin)->postJson('/api/submissions/1/assignments', ['auditor_id' => $this->auditor->user_id])->assertCreated();
    DB::table('submissions')->where('submission_id', 1)->update(['status' => 'EVALUATION']);

    $this->documents = [['document_id' => 10, 'document_type' => 'jsa', 'file_name' => 'jsa.pdf', 'contents' => '%PDF-1.4 isi']];
    app()->instance(SubmissionDocumentSource::class, new class($this) implements SubmissionDocumentSource
    {
        public function __construct(private $test) {}

        public function forSubmission(int $submissionId): array
        {
            return $this->test->documents;
        }
    });

    config(['services.ai_scoring.url' => 'http://ai.test', 'services.ai_scoring.secret' => 'rahasia']);
});

function aiServiceResponse($test): array
{
    return [
        'result' => [
            'confidence' => 0.82,
            'recommendation' => 'Rekomendasi AI: Lulus Bersyarat (skor 72.0/100).',
            'details' => [
                ['criterion_id' => $test->hazard->criterion_id, 'score' => 75, 'note' => 'Bahaya spesifik per langkah.', 'risk_flag' => 'LOW'],
                ['criterion_id' => $test->control->criterion_id, 'score' => 50, 'note' => 'Pengendalian masih generik.', 'risk_flag' => 'MEDIUM'],
            ],
        ],
        'raw_response' => ['prompt_version' => 'v1'],
        'model_name' => 'openai/gpt-6-luna',
        'model_version' => 'openai/gpt-6-luna+prompt-v2',
        'inference_duration_sec' => 12.5,
        'score' => 65.0,
        'recommendation_level' => 'CONDITIONAL',
    ];
}

it('creates an AI draft from the scoring service and lets the auditor approve it', function () {
    Http::fake(['ai.test/v1/score' => Http::response(aiServiceResponse($this))]);

    $id = $this->actingAs($this->auditor)->postJson('/api/submissions/1/evaluations/ai')
        ->assertCreated()
        ->assertJsonPath('data.status', 'DRAFT')
        ->assertJsonPath('data.score', 65)
        ->assertJsonPath('data.details.1.risk_flag', 'MEDIUM')
        ->json('data.evaluation_id');

    Http::assertSent(function (Request $request) {
        return $request->hasHeader('X-AI-Service-Secret', 'rahasia')
            && $request['submission_id'] === 1
            && count($request['criteria']) === 2
            && $request['criteria'][0]['name'] === 'Identifikasi Bahaya & Penilaian Risiko'
            && base64_decode($request['documents'][0]['content_base64']) === '%PDF-1.4 isi';
    });
    $this->assertDatabaseHas('evaluations', ['evaluation_id' => $id, 'type' => 'AI', 'model_name' => 'openai/gpt-6-luna']);
    $this->assertDatabaseHas('audit_logs', ['action' => 'AI_SCORING', 'user_id' => $this->auditor->user_id]);

    $this->putJson("/api/evaluations/{$id}/approve")->assertOk()->assertJsonPath('data.status', 'COMPLETED');
    $this->postJson('/api/submissions/1/evaluations/ai')->assertConflict();
});

it('rejects auditors who are not assigned to the submission', function () {
    Http::fake();
    $this->actingAs($this->otherAuditor)->postJson('/api/submissions/1/evaluations/ai')->assertForbidden();
    Http::assertNothingSent();
});

it('returns a clear error when the scoring service fails', function () {
    Http::fake(['ai.test/v1/score' => Http::response(['detail' => ['message' => 'Keluaran LLM tetap tidak valid']], 502)]);

    $this->actingAs($this->auditor)->postJson('/api/submissions/1/evaluations/ai')
        ->assertStatus(502)
        ->assertJsonPath('message', 'Keluaran LLM tetap tidak valid');
    $this->assertDatabaseCount('evaluations', 0);
});

it('requires documents and service configuration', function () {
    Http::fake();
    $this->documents = [];
    $this->actingAs($this->auditor)->postJson('/api/submissions/1/evaluations/ai')->assertUnprocessable();

    $this->documents = [['document_id' => 10, 'document_type' => 'jsa', 'file_name' => 'jsa.pdf', 'contents' => 'x']];
    config(['services.ai_scoring.secret' => null]);
    $this->postJson('/api/submissions/1/evaluations/ai')->assertStatus(503);
    Http::assertNothingSent();
});

it('rejects AI results that do not cover every template criterion', function () {
    $response = aiServiceResponse($this);
    array_pop($response['result']['details']);
    Http::fake(['ai.test/v1/score' => Http::response($response)]);

    $this->actingAs($this->auditor)->postJson('/api/submissions/1/evaluations/ai')->assertUnprocessable();
    $this->assertDatabaseCount('evaluations', 0);
});

it('rejects a second run while scoring is still in progress', function () {
    Http::fake();
    $lock = Cache::lock('ai-scoring:submission:1', 600);
    $lock->get();

    $this->actingAs($this->auditor)->postJson('/api/submissions/1/evaluations/ai')->assertConflict();
    Http::assertNothingSent();
    $lock->release();
});
