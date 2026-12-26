from ..config import Settings
from ..prompts import load_prompt
from ..providers.base import Provider
from ..schemas import RouteCandidate
from ..trace import Trace


class LLMRouter:
    def __init__(self, provider: Provider, settings: Settings):
        self.provider, self.settings = provider, settings

    def route(self, prompt: str, trace: Trace, *, model: str | None = None) -> RouteCandidate:
        return self.provider.generate(
            load_prompt("router_v2"),
            prompt,
            RouteCandidate,
            trace,
            model=model or self.settings.llm_model,
            routing=True,
        )
