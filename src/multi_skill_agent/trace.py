"""Request-local metadata and a bounded inference budget."""

from dataclasses import dataclass, field
from decimal import Decimal
from threading import Lock
from time import perf_counter

from .errors import BudgetError, ProviderUnavailable
from .schemas import Diagnostics


@dataclass
class CallBudget:
    limit: int
    count: int = 0
    lock: Lock = field(default_factory=Lock)

    def consume(self) -> None:
        with self.lock:
            if self.count >= self.limit:
                raise BudgetError("Live evaluation request budget exhausted.")
            self.count += 1


@dataclass
class Trace:
    diagnostics: Diagnostics
    limit: int
    global_budget: CallBudget | None = None
    deadline_seconds: float = 120
    start: float = field(default_factory=perf_counter)
    cost: Decimal = Decimal(0)
    cost_reports: int = 0

    def remaining(self) -> float:
        remaining = self.deadline_seconds - (perf_counter() - self.start)
        if remaining <= 0:
            raise ProviderUnavailable("Request deadline exceeded.")
        return remaining

    def consume(self, model: str) -> None:
        self.remaining()
        if self.diagnostics.calls >= self.limit:
            raise BudgetError("Per-request inference budget exhausted.")
        if self.global_budget:
            self.global_budget.consume()
        self.diagnostics.calls += 1
        self.diagnostics.model_ids.append(model)

    def usage(self, data: dict) -> None:
        usage = data.get("usage")
        if not isinstance(usage, dict):
            return
        for keys, target in [
            (("prompt_tokens", "input_tokens"), "input_tokens"),
            (("completion_tokens", "output_tokens"), "output_tokens"),
        ]:
            for key in keys:
                value = usage.get(key)
                if type(value) is int and value >= 0:
                    setattr(self.diagnostics, target, getattr(self.diagnostics, target) + value)
                    break
        try:
            cost = Decimal(str(usage["cost"]))
            if cost.is_finite() and cost >= 0:
                self.cost += cost
                self.cost_reports += 1
        except (KeyError, ArithmeticError, ValueError):
            pass
        self.diagnostics.reported_cost = float(self.cost) if self.cost_reports else None

    def finish(self) -> Diagnostics:
        self.diagnostics.total_ms = round((perf_counter() - self.start) * 1000, 3)
        return self.diagnostics.model_copy(deep=True)
