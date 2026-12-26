"""Uniform input contract: original prompt stays intact; prior output is explicit."""

import json
from dataclasses import dataclass

from ..config import Settings
from ..errors import BudgetError, ProviderError, RateLimitError
from ..prompts import load_prompt
from ..providers.base import Provider
from ..schemas import RoutePlan, Skill, SkillResult, TextReply
from ..trace import Trace


@dataclass(frozen=True)
class SkillInput:
    prompt: str
    plan: RoutePlan
    index: int
    prior_output: str | None

    def payload(self) -> str:
        return json.dumps(
            {
                "original_user_request": self.prompt,
                "current_skill": self.plan.skills[self.index],
                "execution_mode": self.plan.mode,
                "response_language": self.plan.language,
                "dependency_output": self.prior_output,
            },
            ensure_ascii=False,
        )


def generate_reply(
    provider: Provider, settings: Settings, prompt_name: str, task: SkillInput, schema, trace: Trace
):
    system = load_prompt(prompt_name)
    try:
        return provider.generate(system, task.payload(), schema, trace, model=settings.llm_model)
    except (RateLimitError, BudgetError):
        raise
    except ProviderError as exc:
        trace.diagnostics.errors.append(exc.code)
        fallback = settings.llm_fallback_model
        if not fallback or fallback == settings.llm_model:
            raise
        return provider.generate(system, task.payload(), schema, trace, model=fallback)


def text_skill(
    skill: Skill, provider: Provider, settings: Settings, task: SkillInput, trace: Trace
) -> SkillResult:
    reply = generate_reply(provider, settings, skill.value, task, TextReply, trace)
    return SkillResult(skill=skill, status=reply.status, text=reply.text)
