import json
from dataclasses import dataclass, field

import pytest

from multi_skill_agent.config import Settings
from multi_skill_agent.schemas import ExpressionReply, RouteCandidate, TextReply


@dataclass
class FakeProvider:
    candidate: dict
    answers: dict | Exception | None = None
    outputs: list[dict | Exception] = field(default_factory=list)
    calls: list[tuple] = field(default_factory=list)

    def generate(self, system, user, schema, trace, *, model, routing=False):
        trace.consume(model)
        if schema is RouteCandidate:
            self.calls.append(("route", user))
            return schema.model_validate(self.candidate)
        payload = json.loads(user)
        self.calls.append((payload["current_skill"], payload))
        response = self.outputs.pop(0) if self.outputs else None
        if isinstance(response, Exception):
            raise response
        if schema is ExpressionReply:
            return schema.model_validate(
                response or {"status": "ok", "expression": "5*4", "question": ""}
            )
        assert schema is TextReply
        return schema.model_validate(response or {"status": "ok", "text": "fake skill result"})

    def decide(self, state, questions, trace):
        trace.consume("perplexity/pplx-decider-flash-v1.3:free")
        self.calls.append(("decision", state))
        if isinstance(self.answers, Exception):
            raise self.answers
        return self.answers


def candidate(skills, mode="single", status="ready", language="en"):
    return {"skills": skills, "mode": mode, "status": status, "language": language}


def answers(skills, *, mode="single", status="ready", first=None, language="en"):
    values = {
        s: {"type": "noul", "noul": 0.95 if s in skills else 0.05}
        for s in ("summarizer", "translator", "calculator", "general_chat")
    }
    values.update(
        {
            k: {"type": "choice", "choice": v}
            for k, v in {
                "resolution": status,
                "mode": mode,
                "first": first or (skills[0] if skills else "none"),
                "language": language,
            }.items()
        }
    )
    return values


@pytest.fixture
def settings():
    return Settings(_env_file=None, router_mode="llm", openrouter_api_key="test-key")
