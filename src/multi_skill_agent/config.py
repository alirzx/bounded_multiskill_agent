"""Explicit, fail-closed model policy and runtime settings."""

from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from .errors import ConfigurationError

# Public catalog and publisher metadata checked 2026-12-26.
# Counts are published totals or public safetensors totals, not active MoE counts.
CHAT_MODELS = {
    "google/gemma-4-31b-it:free": 30_700_000_000,
    "google/gemma-4-26b-a4b-it:free": 25_200_000_000,
    # Qwen free slugs had public pages but no live catalog entry; optional only.
    "qwen/qwen3.8-27b:free": 27_781_427_952,
    "qwen/qwen3-32b:free": 32_800_000_000,
}
DECISION_MODELS = {
    "perplexity/pplx-decider-flash-v1.3:free": 4_539_265_536,
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    openrouter_api_key: SecretStr = SecretStr("")
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    llm_model: str = "google/gemma-4-31b-it:free"
    llm_fallback_model: str = "google/gemma-4-26b-a4b-it:free"
    decision_model: str = "perplexity/pplx-decider-flash-v1.3:free"
    router_mode: Literal["decision", "llm"] = "decision"
    allow_paid_models: Literal[False] = False
    router_threshold: float = Field(0.70, gt=0.5, lt=1)
    router_margin: float = Field(0.10, ge=0, le=0.3)
    router_timeout_seconds: float = Field(20, ge=1, le=90)
    llm_timeout_seconds: float = Field(40, ge=1, le=120)
    request_timeout_seconds: float = Field(120, ge=10, le=300)
    max_input_chars: int = Field(12_000, ge=100, le=40_000)
    max_output_tokens: int = Field(1000, ge=128, le=4096)
    max_skills: Literal[2] = 2
    transient_retries: int = Field(1, ge=0, le=1)
    max_calls_per_request: int = Field(8, ge=3, le=12)
    verify_catalog: Literal[True] = True
    api_enabled: bool = False
    api_host: Literal["127.0.0.1", "0.0.0.0"] = "127.0.0.1"
    api_port: int = Field(8000, ge=1024, le=65535)

    @field_validator("allow_paid_models", "verify_catalog", "max_skills", mode="before")
    @classmethod
    def parse_env_literals(cls, value):
        # pydantic-settings supplies environment values as strings for Literal fields.
        if isinstance(value, str):
            return {"false": False, "true": True, "2": 2}.get(value.lower(), value)
        return value

    @model_validator(mode="after")
    def check_policy(self):
        if self.openrouter_base_url.rstrip("/") != "https://openrouter.ai/api/v1":
            raise ValueError("Only the verified OpenRouter HTTPS endpoint is permitted")
        for model in (self.llm_model, self.llm_fallback_model):
            if model and model not in CHAT_MODELS:
                raise ValueError("Chat model is outside the verified free-size allowlist")
        if not self.llm_model or self.decision_model not in DECISION_MODELS:
            raise ValueError("Select an approved chat and decision model")
        return self

    def require_key(self) -> None:
        if not self.openrouter_api_key.get_secret_value().strip():
            raise ConfigurationError("Set OPENROUTER_API_KEY to an authorized free-tier key.")
