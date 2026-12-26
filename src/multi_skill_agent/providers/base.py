from typing import Any, Protocol, TypeVar

from pydantic import BaseModel

from ..trace import Trace

T = TypeVar("T", bound=BaseModel)


class Provider(Protocol):
    def generate(
        self,
        system: str,
        user: str,
        schema: type[T],
        trace: Trace,
        *,
        model: str,
        routing: bool = False,
    ) -> T: ...

    def decide(self, state: str, questions: dict[str, Any], trace: Trace) -> dict: ...
