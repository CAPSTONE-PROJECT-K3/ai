from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]


def _float_or_none(value: str | None) -> float | None:
    return float(value) if value not in (None, "") else None


@dataclass(frozen=True)
class Settings:
    service_secret: str
    llm_provider: str
    llm_base_url: str
    llm_model: str
    llm_api_key: str
    llm_timeout_sec: float
    llm_max_retries: int
    llm_temperature: float
    llm_max_output_tokens: int
    max_context_tokens: int
    max_validation_retries: int
    price_input_per_mtok: float | None
    price_output_per_mtok: float | None


@lru_cache
def get_settings() -> Settings:
    load_dotenv(ROOT / ".env")
    return Settings(
        service_secret=os.getenv("AI_SERVICE_SECRET", ""),
        llm_provider=os.getenv("LLM_PROVIDER", "openrouter"),
        llm_base_url=os.getenv("LLM_BASE_URL", "https://openrouter.ai/api/v1"),
        llm_model=os.getenv("LLM_MODEL", "openai/gpt-6-luna"),
        llm_api_key=os.getenv("LLM_API_KEY", ""),
        llm_timeout_sec=float(os.getenv("LLM_TIMEOUT_SEC", "120")),
        llm_max_retries=int(os.getenv("LLM_MAX_RETRIES", "2")),
        llm_temperature=float(os.getenv("LLM_TEMPERATURE", "0")),
        # Model reasoning (mis. GPT-6 Luna) menghitung token reasoning sebagai token keluaran.
        llm_max_output_tokens=int(os.getenv("LLM_MAX_OUTPUT_TOKENS", "8000")),
        max_context_tokens=int(os.getenv("MAX_CONTEXT_TOKENS", "24000")),
        max_validation_retries=int(os.getenv("MAX_VALIDATION_RETRIES", "2")),
        price_input_per_mtok=_float_or_none(os.getenv("LLM_PRICE_INPUT_PER_MTOK")),
        price_output_per_mtok=_float_or_none(os.getenv("LLM_PRICE_OUTPUT_PER_MTOK")),
    )
