"""Framework-independent entry point; no state or history across requests."""

from langsmith import tracing_context
from pydantic import BaseModel

from .config import Settings
from .errors import AgentError, InputError
from .graph import build_graph
from .providers.base import Provider
from .providers.openrouter import OpenRouter
from .schemas import AgentResponse, Diagnostics, RoutePlan, Skill
from .trace import CallBudget, Trace


class RoutingReport(BaseModel):
    plan: RoutePlan
    detected_skills: list[Skill]
    diagnostics: Diagnostics


class AgentService:
    def __init__(
        self, settings: Settings, provider: Provider | None = None, budget: CallBudget | None = None
    ):
        self.settings = settings
        self.provider = provider if provider is not None else OpenRouter(settings)
        self._owns_provider = provider is None
        self.graph = build_graph(self.provider, settings)
        self.budget = budget

    def close(self):
        if self._owns_provider:
            self.provider.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def _invoke(self, prompt: str, *, route_only: bool):
        if not isinstance(prompt, str) or not prompt.strip():
            raise InputError("Prompt must not be empty.")
        if len(prompt) > self.settings.max_input_chars:
            raise InputError("Prompt exceeds configured character limit.")
        trace = Trace(
            Diagnostics(router_mode=self.settings.router_mode),
            self.settings.max_calls_per_request,
            self.budget,
            deadline_seconds=self.settings.request_timeout_seconds,
        )
        try:
            # Avoid external tracing even if an inherited environment enables it.
            with tracing_context(enabled=False):
                return self.graph.invoke(
                    {
                        "prompt": prompt,
                        "trace": trace,
                        "route_only": route_only,
                        "index": 0,
                        "results": [],
                    },
                    config={"recursion_limit": 8},
                )
        except AgentError as exc:
            trace.diagnostics.errors.append(exc.code)
            exc.diagnostics = trace.finish()
            raise

    def run(self, prompt: str) -> AgentResponse:
        return self._invoke(prompt, route_only=False)["final"]

    def route(self, prompt: str) -> RoutingReport:
        result = self._invoke(prompt, route_only=True)
        return RoutingReport(
            plan=result["plan"],
            detected_skills=result["detected_skills"],
            diagnostics=result["trace"].finish(),
        )
