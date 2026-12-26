import json

import httpx
import pytest
from pydantic import ValidationError

from multi_skill_agent.config import Settings
from multi_skill_agent.errors import (
    InvalidResponse,
    ProviderError,
    ProviderUnavailable,
    RateLimitError,
)
from multi_skill_agent.providers.openrouter import OpenRouter
from multi_skill_agent.schemas import Diagnostics, TextReply
from multi_skill_agent.trace import Trace


def trace(settings):
    return Trace(Diagnostics(router_mode="llm"), settings.max_calls_per_request)


def catalog(settings, *, model=None, price="0"):
    return {
        "data": [
            {
                "id": model or settings.llm_model,
                "pricing": {"prompt": price, "completion": "0"},
                "supported_parameters": ["response_format", "reasoning"],
            }
        ]
    }


def client(handler):
    return httpx.Client(
        base_url="https://openrouter.ai/api/v1/", transport=httpx.MockTransport(handler)
    )


def test_json_adapter(settings):
    calls = []

    def handler(req):
        calls.append(req)
        if req.method == "GET":
            return httpx.Response(200, json=catalog(settings))
        body = json.loads(req.content)
        assert req.url.path == "/api/v1/chat/completions"
        assert body["model"] == settings.llm_model
        assert body["response_format"]["type"] == "json_object"
        return httpx.Response(
            200,
            json={
                "model": settings.llm_model,
                "choices": [
                    {
                        "message": {"content": '{"status":"ok","text":"سلام"}'},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {"prompt_tokens": 10, "completion_tokens": 4, "cost": 0},
            },
        )

    t = trace(settings)
    with client(handler) as c:
        provider = OpenRouter(settings, c)
        for _ in range(2):
            assert (
                provider.generate("system", "prompt", TextReply, t, model=settings.llm_model).text
                == "سلام"
            )
    assert len(calls) == 3 and t.diagnostics.calls == 2 and t.diagnostics.input_tokens == 20


def test_decisions_endpoint(settings):
    def handler(req):
        if req.method == "GET":
            assert "output_modalities=decisions" in str(req.url)
            return httpx.Response(200, json=catalog(settings, model=settings.decision_model))
        assert req.url.path == "/api/v1/decisions"
        assert json.loads(req.content)["questions"]["x"]["type"] == "noul"
        return httpx.Response(200, json={"answers": {"x": {"type": "noul", "noul": 0.9}}})

    with client(handler) as c:
        assert (
            OpenRouter(settings, c).decide("test", {"x": {"type": "noul"}}, trace(settings))["x"][
                "noul"
            ]
            == 0.9
        )


@pytest.mark.parametrize(
    "content", ["not json", '{"status":"ok","text":""}', '{"status":"ok","text":"a","x":1}']
)
def test_invalid_json_contract(settings, content):
    def handler(req):
        return httpx.Response(
            200,
            json=catalog(settings)
            if req.method == "GET"
            else {"choices": [{"message": {"content": content}}]},
        )

    with client(handler) as c:
        with pytest.raises(InvalidResponse):
            OpenRouter(settings, c).generate(
                "s", "u", TextReply, trace(settings), model=settings.llm_model
            )


def test_refusal(settings):
    def handler(req):
        return httpx.Response(
            200,
            json=catalog(settings)
            if req.method == "GET"
            else {"choices": [{"message": {"refusal": "no", "content": ""}}]},
        )

    with client(handler) as c:
        with pytest.raises(InvalidResponse):
            OpenRouter(settings, c).generate(
                "s", "u", TextReply, trace(settings), model=settings.llm_model
            )


def test_paid_or_missing_catalog_model(settings):
    for entries, error in (
        (catalog(settings, price=".001"), ProviderError),
        ({"data": []}, ProviderUnavailable),
    ):
        with client(lambda req: httpx.Response(200, json=entries)) as c:
            t = trace(settings)
            with pytest.raises(error):
                OpenRouter(settings, c).generate("s", "u", TextReply, t, model=settings.llm_model)
            assert t.diagnostics.calls == 0


@pytest.mark.parametrize(
    ("status", "count", "error"),
    [
        (429, 1, RateLimitError),
        (503, 2, ProviderUnavailable),
        (401, 1, ProviderError),
    ],
)
def test_bounded_http_errors(settings, status, count, error):
    def handler(req):
        if req.method == "GET":
            return httpx.Response(200, json=catalog(settings))
        return httpx.Response(status, json={"error": "secret upstream body"})

    t = trace(settings)
    with client(handler) as c:
        with pytest.raises(error, match="^(Free provider|Provider)"):
            OpenRouter(settings, c).generate("s", "u", TextReply, t, model=settings.llm_model)
    assert t.diagnostics.calls == count


def test_timeout(settings):
    def handler(req):
        if req.method == "GET":
            return httpx.Response(200, json=catalog(settings))
        raise httpx.ReadTimeout("private")

    t = trace(settings)
    with client(handler) as c:
        with pytest.raises(ProviderUnavailable):
            OpenRouter(settings, c).generate("s", "u", TextReply, t, model=settings.llm_model)
    assert t.diagnostics.calls == 2


@pytest.mark.parametrize(
    "kwargs",
    [
        {"llm_model": "openrouter/free"},
        {"llm_model": "google/gemma-4-31b-it"},
        {"allow_paid_models": True},
        {"max_skills": 3},
        {"openrouter_base_url": "https://example.org"},
        {"decision_model": "unverified"},
        {"verify_catalog": False},
    ],
)
def test_config_rejects(kwargs):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **kwargs)


def test_env_literals(monkeypatch):
    monkeypatch.setenv("ALLOW_PAID_MODELS", "false")
    monkeypatch.setenv("MAX_SKILLS", "2")
    monkeypatch.setenv("VERIFY_CATALOG", "true")
    s = Settings(_env_file=None)
    assert s.max_skills == 2 and not s.allow_paid_models and s.verify_catalog


def test_wrong_reported_model(settings):
    def handler(req):
        if req.method == "GET":
            return httpx.Response(200, json=catalog(settings))
        return httpx.Response(
            200,
            json={
                "model": "unapproved",
                "choices": [{"message": {"content": '{"status":"ok","text":"x"}'}}],
            },
        )

    with client(handler) as c:
        with pytest.raises(InvalidResponse):
            OpenRouter(settings, c).generate(
                "s", "u", TextReply, trace(settings), model=settings.llm_model
            )


def test_request_and_global_budget(settings):
    from multi_skill_agent.errors import BudgetError
    from multi_skill_agent.trace import CallBudget

    t = Trace(Diagnostics(router_mode="llm"), 2, CallBudget(1))
    t.consume(settings.llm_model)
    with pytest.raises(BudgetError):
        t.consume(settings.llm_model)
    t = Trace(Diagnostics(router_mode="llm"), 1)
    t.consume(settings.llm_model)
    with pytest.raises(BudgetError):
        t.consume(settings.llm_model)


def test_expired_deadline(settings):
    from time import perf_counter

    t = Trace(Diagnostics(router_mode="llm"), 2, deadline_seconds=1, start=perf_counter() - 3)
    with pytest.raises(ProviderUnavailable, match="deadline"):
        t.consume(settings.llm_model)
