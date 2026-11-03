"""Adapter API LLM untuk endpoint yang kompatibel dengan OpenAI Chat Completions (OpenRouter, DeepSeek, dll.)."""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Protocol

import httpx

from app.config import Settings

RETRYABLE_STATUS = {408, 409, 429, 500, 502, 503, 504}


class LlmError(Exception):
    def __init__(self, message: str, retryable: bool = False, status: int | None = None):
        super().__init__(message)
        self.retryable = retryable
        self.status = status


@dataclass
class LlmResponse:
    content: str
    model: str
    latency_sec: float
    usage: dict = field(default_factory=dict)
    request_id: str | None = None


class LlmClient(Protocol):
    provider: str
    model: str

    def complete(self, messages: list[dict]) -> LlmResponse: ...


class OpenAICompatibleClient:
    def __init__(
        self,
        settings: Settings,
        sleep: Callable[[float], None] = time.sleep,
        transport: httpx.BaseTransport | None = None,
    ):
        if not settings.llm_api_key:
            raise LlmError("LLM_API_KEY belum diatur di .env")
        self.provider = settings.llm_provider
        self.model = settings.llm_model
        self._settings = settings
        self._sleep = sleep
        self._http = httpx.Client(
            base_url=settings.llm_base_url.rstrip("/"),
            timeout=httpx.Timeout(settings.llm_timeout_sec, connect=10),
            headers={"Authorization": f"Bearer {settings.llm_api_key}"},
            transport=transport,
        )

    def complete(self, messages: list[dict]) -> LlmResponse:
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": self._settings.llm_temperature,
            "max_tokens": self._settings.llm_max_output_tokens,
            "response_format": {"type": "json_object"},
        }
        attempts = self._settings.llm_max_retries + 1
        last_error: LlmError | None = None

        for attempt in range(attempts):
            started = time.perf_counter()
            try:
                response = self._http.post("/chat/completions", json=payload)
            except httpx.TimeoutException:
                last_error = LlmError("Permintaan ke API LLM melebihi batas waktu", retryable=True)
            except httpx.HTTPError as exc:
                last_error = LlmError(f"Gagal terhubung ke API LLM: {exc}", retryable=True)
            else:
                if response.status_code == 200:
                    return self._parse(response, time.perf_counter() - started)
                last_error = LlmError(
                    f"API LLM mengembalikan status {response.status_code}: {response.text[:300]}",
                    retryable=response.status_code in RETRYABLE_STATUS,
                    status=response.status_code,
                )
                if last_error.retryable and attempt < attempts - 1:
                    self._sleep(self._retry_delay(response, attempt))
                    continue

            if not last_error.retryable or attempt == attempts - 1:
                break
            self._sleep(2**attempt)

        raise last_error

    @staticmethod
    def _retry_delay(response: httpx.Response, attempt: int) -> float:
        retry_after = response.headers.get("retry-after")
        if retry_after and retry_after.isdigit():
            return min(float(retry_after), 30)
        return float(2**attempt)

    @staticmethod
    def _parse(response: httpx.Response, latency: float) -> LlmResponse:
        body = response.json()
        try:
            choice = body["choices"][0]
            content = choice["message"]["content"] or ""
        except (KeyError, IndexError, TypeError) as exc:
            raise LlmError(f"Format respons API LLM tidak dikenal: {str(body)[:300]}") from exc
        if choice.get("finish_reason") == "length":
            raise LlmError("Respons LLM terpotong karena batas token keluaran", retryable=False)
        return LlmResponse(
            content=content,
            model=body.get("model", ""),
            latency_sec=round(latency, 3),
            usage=body.get("usage") or {},
            request_id=body.get("id"),
        )


class FakeLlmClient:
    """LLM tiruan untuk tes: mengembalikan respons berurutan dan merekam pesan yang diterima."""

    provider = "fake"

    def __init__(self, responses: list[str | Exception], model: str = "fake-model"):
        self.model = model
        self._responses = list(responses)
        self.calls: list[list[dict]] = []

    def complete(self, messages: list[dict]) -> LlmResponse:
        self.calls.append(messages)
        response = self._responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return LlmResponse(
            content=response,
            model=self.model,
            latency_sec=0.01,
            usage={"prompt_tokens": 100, "completion_tokens": 50},
        )


def create_client(settings: Settings) -> LlmClient:
    return OpenAICompatibleClient(settings)
