"""Genuine LangGraph with explicit skill nodes and bounded dispatch."""

from functools import partial
from time import perf_counter
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from .config import Settings
from .providers.base import Provider
from .routing.router import Router
from .schemas import AgentResponse, Mode, RoutePlan, Skill, SkillResult, Status
from .skills import calculator, general_chat, summarizer, translator
from .skills.common import SkillInput
from .trace import Trace


class State(TypedDict, total=False):
    prompt: str
    trace: Trace
    route_only: bool
    plan: RoutePlan
    detected_skills: list[Skill]
    index: int
    results: list[SkillResult]
    final: AgentResponse


EXECUTORS = {
    Skill.SUMMARIZER: summarizer.execute,
    Skill.TRANSLATOR: translator.execute,
    Skill.CALCULATOR: calculator.execute,
    Skill.GENERAL_CHAT: general_chat.execute,
}


def dispatch(state: State) -> str:
    plan = state["plan"]
    if state.get("route_only"):
        return "route_end"
    if (
        plan.status != Status.READY
        or state["index"] >= len(plan.skills)
        or any(r.status == "clarify" for r in state["results"])
    ):
        return "finalize"
    return plan.skills[state["index"]].value


def skill_node(state: State, *, skill: Skill, provider: Provider, settings: Settings):
    index, plan = state["index"], state["plan"]
    if index >= 2 or plan.skills[index] != skill:
        raise RuntimeError("Graph dispatch invariant violated.")
    prior = state["results"][-1].text if index and plan.mode == Mode.CHAINED else None
    task = SkillInput(state["prompt"], plan, index, prior)
    result = EXECUTORS[skill](provider, settings, task, state["trace"])
    return {"results": [*state["results"], result], "index": index + 1}


def finalize(state: State):
    plan, results = state["plan"], state["results"]
    fa = plan.language == "fa"
    if plan.status == Status.CLARIFY:
        status = "clarify"
        text = (
            "لطفاً درخواست، متن یا زبان مقصد را دقیق‌تر مشخص کنید."
            if fa
            else "Please clarify the request, provide the source text, or specify the target language."
        )
    elif plan.status == Status.TOO_MANY:
        status = "too_many"
        text = (
            "لطفاً در هر درخواست حداکثر دو مهارت انتخاب کنید."
            if fa
            else "Please request no more than two distinct skills at a time."
        )
    elif plan.status == Status.UNSUPPORTED:
        status = "unsupported"
        text = (
            "می‌توانم خلاصه‌سازی، ترجمه، محاسبه و گفت‌وگوی عمومی انجام دهم."
            if fa
            else "I can summarize, translate, calculate, and answer general questions."
        )
    else:
        status = "clarify" if any(r.status == "clarify" for r in results) else "ok"
        labels = {
            "summarizer": "خلاصه",
            "translator": "ترجمه",
            "calculator": "محاسبه",
            "general_chat": "پاسخ",
        }
        if plan.mode == Mode.INDEPENDENT or status == "clarify":
            text = "\n\n".join(
                f"{labels[r.skill.value] if fa else r.skill.value}: {r.text}" for r in results
            )
        else:
            text = results[-1].text
            # Preserve the actual numeric result if a downstream generator was requested.
            if len(results) == 2 and results[0].numeric_result is not None:
                label = "محاسبه تأییدشده" if fa else "Verified calculation"
                text = f"{label}: {results[0].numeric_result}\n\n{text}"
    final = AgentResponse(
        plan=plan,
        detected_skills=state["detected_skills"],
        status=status,
        response=text,
        results=results,
        diagnostics=state["trace"].finish(),
    )
    return {"final": final}


def build_graph(provider: Provider, settings: Settings):
    router = Router(provider, settings)

    def route(state: State):
        start = perf_counter()
        candidate, plan = router.route(state["prompt"], state["trace"])
        state["trace"].diagnostics.routing_ms = round((perf_counter() - start) * 1000, 3)
        return {"plan": plan, "detected_skills": candidate.skills}

    graph = StateGraph(State)
    graph.add_node("route", route)
    graph.add_node("finalize", finalize)
    mapping = {s.value: s.value for s in Skill} | {"finalize": "finalize", "route_end": END}
    graph.add_edge(START, "route")
    for skill in Skill:
        graph.add_node(
            skill.value, partial(skill_node, skill=skill, provider=provider, settings=settings)
        )
        graph.add_conditional_edges(
            skill.value,
            dispatch,
            {k: v for k, v in mapping.items() if k not in (skill.value, "route_end")},
        )
    graph.add_conditional_edges("route", dispatch, mapping)
    graph.add_edge("finalize", END)
    return graph.compile()
