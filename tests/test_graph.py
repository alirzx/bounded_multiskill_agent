from concurrent.futures import ThreadPoolExecutor

import pytest
from conftest import FakeProvider, answers, candidate
from pydantic import ValidationError

from multi_skill_agent.errors import InputError, InvalidResponse, RateLimitError
from multi_skill_agent.routing.decision_router import questions
from multi_skill_agent.schemas import RoutePlan
from multi_skill_agent.service import AgentService


@pytest.mark.parametrize("skill", ["summarizer", "translator", "calculator", "general_chat"])
def test_explicit_node_dispatch(settings, skill):
    fake = FakeProvider(candidate([skill]))
    service = AgentService(settings, fake)
    result = service.run("an independent request")
    assert result.plan.skills == [skill]
    assert [r.skill for r in result.results] == [skill]
    assert [x[0] for x in fake.calls] == ["route", skill]
    if skill == "calculator":
        assert result.response == "20"
        assert result.results[0].numeric_result == "20"


@pytest.mark.parametrize("order", [["summarizer", "translator"], ["translator", "summarizer"]])
def test_dependency_order(settings, order):
    fake = FakeProvider(
        candidate(order, "chained"),
        outputs=[
            {"status": "ok", "text": "first output"},
            {"status": "ok", "text": "second output"},
        ],
    )
    result = AgentService(settings, fake).run("original")
    assert result.response == "second output"
    assert fake.calls[1][1]["dependency_output"] is None
    assert fake.calls[2][1]["dependency_output"] == "first output"
    assert fake.calls[2][1]["original_user_request"] == "original"
    assert [r.skill for r in result.results] == order


def test_independent_inputs(settings):
    fake = FakeProvider(candidate(["translator", "calculator"], "independent"))
    result = AgentService(settings, fake).run("Translate 'test'; calculate 5*4")
    assert len(result.results) == 2 and "20" in result.response
    assert fake.calls[2][1]["dependency_output"] is None


def test_real_direct_tool_without_generation(settings):
    fake = FakeProvider(candidate(["calculator"], language="fa"))
    result = AgentService(settings, fake).run("۲۵×۴")
    assert result.response == "100"
    assert len(fake.calls) == 1


def test_calc_error_no_guessed_answer(settings):
    fake = FakeProvider(candidate(["calculator"]))
    result = AgentService(settings, fake).run("1/0")
    assert result.status == "clarify"
    assert result.results[0].numeric_result is None


def test_calculated_value_preserved_in_chain(settings):
    fake = FakeProvider(
        candidate(["calculator", "translator"], "chained"),
        outputs=[
            {"status": "ok", "expression": "7*6", "question": ""},
            {"status": "ok", "text": "Forty-two."},
        ],
    )
    result = AgentService(settings, fake).run("calculate then translate")
    assert "42" in result.response and fake.calls[2][1]["dependency_output"] == "42"


@pytest.mark.parametrize(
    ("data", "status"),
    [
        (candidate(["summarizer"], "none", "clarify", "fa"), "clarify"),
        (candidate([], "none", "unsupported"), "unsupported"),
        (candidate(["calculator", "translator", "summarizer"], "none", "too_many"), "too_many"),
        (candidate(["calculator", "translator", "summarizer"], "chained", "ready"), "too_many"),
    ],
)
def test_non_execution(settings, data, status):
    fake = FakeProvider(data)
    result = AgentService(settings, fake).run("input")
    assert result.status == status
    assert result.results == []
    assert len(fake.calls) == 1


def test_stop_after_skill_clarification(settings):
    fake = FakeProvider(
        candidate(["translator", "summarizer"], "chained"),
        outputs=[{"status": "clarify", "text": "Which language?"}],
    )
    result = AgentService(settings, fake).run("input")
    assert result.status == "clarify" and len(result.results) == 1


def test_router_only_no_execution(settings):
    fake = FakeProvider(candidate(["calculator"]))
    report = AgentService(settings, fake).route("request")
    assert report.plan.skills == ["calculator"]
    assert fake.calls == [("route", "request")]


def test_fresh_state_and_concurrency(settings):
    fake = FakeProvider(candidate(["general_chat"]))
    service = AgentService(settings, fake)
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(service.run, ["one", "two", "three", "four"]))
    assert all(len(r.results) == 1 and r.diagnostics.calls == 2 for r in results)
    assert len({id(r.diagnostics) for r in results}) == 4


def test_input_limits(settings):
    service = AgentService(settings, FakeProvider(candidate(["general_chat"])))
    for prompt in (" ", "a" * (settings.max_input_chars + 1)):
        with pytest.raises(InputError):
            service.run(prompt)


@pytest.mark.parametrize(
    "data",
    [
        candidate(["calculator", "calculator"], "chained"),
        candidate(["calculator", "translator", "summarizer"], "chained"),
        candidate(["calculator"], "independent"),
        candidate([], "single"),
        candidate(["unknown"]),
        candidate(["calculator"], "single", "clarify"),
    ],
)
def test_plan_validation(data):
    with pytest.raises(ValidationError):
        RoutePlan.model_validate(data)


def test_decider_chained_order(settings):
    settings = settings.model_copy(update={"router_mode": "decision"})
    response = answers(["summarizer", "translator"], mode="chained", first="translator")
    fake = FakeProvider(candidate(["general_chat"]), answers=response)
    result = AgentService(settings, fake).route("input")
    assert result.plan.skills == ["translator", "summarizer"]
    assert result.diagnostics.used_router == "decision"
    assert set(questions()) >= {"translator", "calculator", "general_chat", "summarizer"}


@pytest.mark.parametrize(
    "bad",
    [
        None,
        {"type": "refusal"},
        {"type": "noul", "noul": -1},
        {"type": "noul", "noul": float("nan")},
        {"type": "noul", "noul": 0.65},
    ],
)
def test_decider_fallback_invalid_or_borderline(settings, bad):
    settings = settings.model_copy(update={"router_mode": "decision"})
    response = answers(["translator"])
    response["calculator"] = bad
    fake = FakeProvider(candidate(["translator"]), answers=response)
    result = AgentService(settings, fake).route("input")
    assert result.plan.skills == ["translator"]
    assert result.diagnostics.routing_fallback
    assert [c[0] for c in fake.calls] == ["decision", "route"]


def test_decider_rate_limit_not_retried(settings):
    settings = settings.model_copy(update={"router_mode": "decision"})
    fake = FakeProvider(candidate(["general_chat"]), answers=RateLimitError("quota"))
    with pytest.raises(RateLimitError):
        AgentService(settings, fake).route("hi")
    assert len(fake.calls) == 1


def test_malformed_coherent_plan_fails_after_one_fallback(settings):
    fake = FakeProvider(candidate(["translator"], "chained"))
    with pytest.raises(InvalidResponse):
        AgentService(settings, fake).route("input")
    assert len(fake.calls) == 2
