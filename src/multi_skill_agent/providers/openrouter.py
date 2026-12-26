"""Two explicit OpenRouter interfaces sharing a bounded HTTP transport."""

import json
import time
from decimal import Decimal
from threading import Lock
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from ..config import CHAT_MODELS, DECISION_MODELS, Settings
from ..errors import InvalidResponse, ProviderError, ProviderUnavailable, RateLimitError
from ..trace import Trace

T = TypeVar("T", bound=BaseModel)


class OpenRouter:
    def __init__(self, settings: Settings, client: httpx.Client | None = None):
        settings.require_key()
        self.settings = settings
        self.client = client or httpx.Client(
            base_url=settings.openrouter_base_url.rstrip("/") + "/",
            headers={
                "Authorization": f"Bearer {settings.openrouter_api_key.get_secret_value()}",
                "X-Title": "Multi-Skill Agent Assessment",
            },
            follow_redirects=False,
            limits=httpx.Limits(max_connections=8, max_keepalive_connections=4),
        )
        self._owns_client = client is None
        self._catalog: dict[str, dict[str, Any]] = {}
        self._catalog_lock = Lock()

    def close(self) -> None:
        if self._owns_client:
            self.client.close()

    def _json_request(
        self,
        method: str,
        path: str,
        *,
        payload: dict | None = None,
        timeout: float,
        limit: int,
        trace: Trace | None = None,
        model: str = "",
    ) -> dict:
        attempts = 1 + (self.settings.transient_retries if trace else 0)
        for i in range(attempts):
            if trace:
                trace.consume(model)
            attempt_timeout = min(timeout, trace.remaining()) if trace else timeout
            try:
                with self.client.stream(
                    method, path, json=payload, timeout=attempt_timeout
                ) as response:
                    if response.status_code == 429:
                        # Shared daily cap; never spin or move to a paid endpoint.
                        raise RateLimitError("Free provider rate limit reached. Try later.")
                    if response.status_code in (408, 500, 502, 503, 504):
                        raise ProviderUnavailable("Upstream service temporarily unavailable.")
                    if response.status_code != 200:
                        raise ProviderError(f"Provider returned HTTP {response.status_code}.")
                    chunks = bytearray()
                    for chunk in response.iter_bytes():
                        if trace:
                            trace.remaining()
                        chunks.extend(chunk)
                        if len(chunks) > limit:
                            raise InvalidResponse("Provider response exceeded size limit.")
                    try:
                        data = json.loads(chunks)
                    except (ValueError, UnicodeError) as exc:
                        raise InvalidResponse("Provider returned invalid JSON.") from exc
                    if not isinstance(data, dict) or data.get("error"):
                        raise InvalidResponse("Unexpected provider response.")
                    if trace:
                        trace.usage(data)
                    return data
            except RateLimitError:
                raise
            except (httpx.TimeoutException, httpx.TransportError, ProviderUnavailable):
                if i + 1 == attempts:
                    raise ProviderUnavailable("Provider connection or timeout failure.") from None
                time.sleep(0.25)
        raise ProviderUnavailable("Provider unavailable.")  # defensive

    def _verify_free(self, model: str, *, decision: bool) -> dict:
        allowlist = DECISION_MODELS if decision else CHAT_MODELS
        if model not in allowlist or allowlist[model] > 35_000_000_000:
            raise ProviderError("Model is not in the approved size and pricing policy.")
        key = "decisions" if decision else "chat"
        with self._catalog_lock:
            if key not in self._catalog:
                path = "models?output_modalities=decisions" if decision else "models"
                result = self._json_request(
                    "GET", path, timeout=self.settings.router_timeout_seconds, limit=10_000_000
                )
                entries = result.get("data")
                if not isinstance(entries, list):
                    raise InvalidResponse("Invalid model catalog.")
                self._catalog[key] = {
                    m["id"]: m
                    for m in entries
                    if isinstance(m, dict) and isinstance(m.get("id"), str)
                }
            entry = self._catalog[key].get(model)
            if not entry:
                raise ProviderUnavailable("Approved free model is not in the current catalog.")
            pricing = entry.get("pricing")
            try:
                if not isinstance(pricing, dict) or not {"prompt", "completion"} <= pricing.keys():
                    raise ValueError
                if any(Decimal(str(v)) != 0 for v in pricing.values()):
                    raise ValueError
            except (ArithmeticError, ValueError, TypeError):
                raise ProviderError("Catalog does not confirm zero pricing.") from None
            return entry

    @staticmethod
    def _check_model(data: dict, model: str, entry: dict) -> None:
        # Some responses report canonical release slugs rather than the requested variant.
        canonical = entry.get("canonical_slug")
        allowed = {model, model.removesuffix(":free")}
        if isinstance(canonical, str):
            allowed |= {canonical, canonical + ":free"}
        reported = data.get("model")
        if reported is not None and (not isinstance(reported, str) or reported not in allowed):
            raise InvalidResponse("Provider reported an unexpected model.")

    def generate(
        self,
        system: str,
        user: str,
        schema: type[T],
        trace: Trace,
        *,
        model: str,
        routing: bool = False,
    ) -> T:
        entry = self._verify_free(model, decision=False)
        if "response_format" not in entry.get("supported_parameters", []):
            raise ProviderError("Model catalog lacks JSON response support.")
        # Gemma free endpoint accepts JSON object but not guaranteed strict JSON schema.
        # The schema is also provided as instructions and validated locally.
        payload = {
            "model": model,
            "messages": [
                {
                    "role": "system",
                    "content": system
                    + "\nReturn only one JSON object. Schema:\n"
                    + json.dumps(schema.model_json_schema(), ensure_ascii=False),
                },
                {"role": "user", "content": user},
            ],
            "temperature": 0.1 if routing else 0.2,
            "max_tokens": self.settings.max_output_tokens,
            "response_format": {"type": "json_object"},
        }
        if "reasoning" in entry.get("supported_parameters", []):
            payload["reasoning"] = {"enabled": False}
        data = self._json_request(
            "POST",
            "chat/completions",
            payload=payload,
            timeout=self.settings.router_timeout_seconds
            if routing
            else self.settings.llm_timeout_seconds,
            limit=512_000,
            trace=trace,
            model=model,
        )
        self._check_model(data, model, entry)
        try:
            choice = data["choices"][0]
            message = choice["message"]
            if choice.get("finish_reason") in ("length", "content_filter") or message.get(
                "refusal"
            ):
                raise ValueError("Incomplete or refused")
            return schema.model_validate_json(message["content"])
        except (KeyError, IndexError, TypeError, ValidationError, ValueError, AttributeError):
            raise InvalidResponse("Chat response did not satisfy its output contract.") from None

    def decide(self, state: str, questions: dict, trace: Trace) -> dict:
        model = self.settings.decision_model
        entry = self._verify_free(model, decision=True)
        data = self._json_request(
            "POST",
            "decisions",
            payload={
                "model": model,
                "state": state,
                "questions": questions,
            },
            timeout=self.settings.router_timeout_seconds,
            limit=512_000,
            trace=trace,
            model=model,
        )
        self._check_model(data, model, entry)
        if not isinstance(data.get("answers"), dict):
            raise InvalidResponse("Decisions response lacks typed answers.")
        return data["answers"]
