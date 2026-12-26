"""Model output is data, never a dispatch instruction until validated."""

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Skill(StrEnum):
    SUMMARIZER = "summarizer"
    TRANSLATOR = "translator"
    CALCULATOR = "calculator"
    GENERAL_CHAT = "general_chat"


class Mode(StrEnum):
    NONE = "none"
    SINGLE = "single"
    INDEPENDENT = "independent"
    CHAINED = "chained"


class Status(StrEnum):
    READY = "ready"
    CLARIFY = "clarify"
    UNSUPPORTED = "unsupported"
    TOO_MANY = "too_many"


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RouteCandidate(StrictModel):
    """Raw intent classification; may detect >2 intents, never execute them."""

    skills: list[Skill] = Field(max_length=4)
    mode: Mode
    status: Status
    language: Literal["fa", "en"]

    @model_validator(mode="after")
    def unique(self):
        if len(set(self.skills)) != len(self.skills):
            raise ValueError("Duplicate skill")
        return self


class RoutePlan(StrictModel):
    skills: list[Skill] = Field(max_length=2)
    mode: Mode
    status: Status
    language: Literal["fa", "en"]

    @model_validator(mode="after")
    def coherent(self):
        n = len(self.skills)
        if len(set(self.skills)) != n:
            raise ValueError("Duplicate skill")
        if self.status == Status.READY:
            if not (
                n == 1
                and self.mode == Mode.SINGLE
                or n == 2
                and self.mode in (Mode.CHAINED, Mode.INDEPENDENT)
            ):
                raise ValueError("Inconsistent execution plan")
        elif self.mode != Mode.NONE:
            raise ValueError("Non-ready route must not dispatch")
        if self.status in (Status.UNSUPPORTED, Status.TOO_MANY) and n:
            raise ValueError("Unsupported requests cannot select executable skills")
        return self


class TextReply(StrictModel):
    status: Literal["ok", "clarify"]
    text: str = Field(min_length=1, max_length=32_000)

    @model_validator(mode="after")
    def nonblank(self):
        if not self.text.strip():
            raise ValueError("Empty text")
        return self


class ExpressionReply(StrictModel):
    status: Literal["ok", "clarify"]
    expression: str = Field(max_length=256)
    question: str = Field(max_length=500)

    @model_validator(mode="after")
    def coherent(self):
        if self.status == "ok" and not self.expression.strip():
            raise ValueError("Missing expression")
        if self.status == "clarify" and (not self.question.strip() or self.expression.strip()):
            raise ValueError("Invalid clarification")
        return self


class SkillResult(StrictModel):
    skill: Skill
    status: Literal["ok", "clarify"]
    text: str
    numeric_result: str | None = None


class Diagnostics(StrictModel):
    router_mode: str
    used_router: str = ""
    routing_fallback: bool = False
    model_ids: list[str] = Field(default_factory=list)
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    reported_cost: float | None = None
    routing_ms: float = 0
    total_ms: float = 0
    selected_scores: dict[str, float] = Field(default_factory=dict)
    errors: list[str] = Field(default_factory=list)


class AgentResponse(StrictModel):
    plan: RoutePlan
    detected_skills: list[Skill]
    status: Literal["ok", "clarify", "unsupported", "too_many"]
    response: str
    results: list[SkillResult] = Field(default_factory=list)
    diagnostics: Diagnostics
