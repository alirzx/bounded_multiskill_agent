from ..config import Settings
from ..errors import BudgetError, ProviderError, RateLimitError
from ..providers.base import Provider
from ..trace import Trace
from .decision_router import DecisionRouter
from .llm_router import LLMRouter
from .policy import validate_candidate


class Router:
    def __init__(self, provider: Provider, settings: Settings):
        self.settings = settings
        self.decision = DecisionRouter(provider, settings)
        self.llm = LLMRouter(provider, settings)

    def route(self, prompt: str, trace: Trace):
        mode = self.settings.router_mode
        trace.diagnostics.used_router = mode
        try:
            candidate = (
                self.decision.route(prompt, trace)
                if mode == "decision"
                else self.llm.route(prompt, trace)
            )
            return candidate, validate_candidate(candidate)
        except (BudgetError, RateLimitError):
            raise
        except ProviderError as exc:
            trace.diagnostics.errors.append(exc.code)
            if mode == "decision":
                fallback = self.settings.llm_model
            else:
                fallback = self.settings.llm_fallback_model
                if not fallback or fallback == self.settings.llm_model:
                    raise
            trace.diagnostics.routing_fallback = True
            trace.diagnostics.used_router = "llm"
            candidate = self.llm.route(prompt, trace, model=fallback)
            return candidate, validate_candidate(candidate)
