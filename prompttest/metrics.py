from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from prompttest.types import Assertion, AssertionResult, AssertionType


@dataclass
class CallMetrics:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    cost_usd: float = 0.0
    model: str = ""
    latency_ms: float = 0.0


@dataclass
class MetricsCollector:
    calls: list[CallMetrics] = field(default_factory=list)

    def record(self, metrics: CallMetrics) -> None:
        self.calls.append(metrics)

    @property
    def total_tokens(self) -> int:
        return sum(c.total_tokens for c in self.calls)

    @property
    def total_cost(self) -> float:
        return sum(c.cost_usd for c in self.calls)

    @property
    def avg_latency(self) -> float:
        if not self.calls:
            return 0.0
        return sum(c.latency_ms for c in self.calls) / len(self.calls)

    def summary(self) -> dict:
        return {
            "calls": len(self.calls),
            "total_tokens": self.total_tokens,
            "total_cost_usd": round(self.total_cost, 6),
            "avg_latency_ms": round(self.avg_latency, 1),
        }


def check_latency(assertion: Assertion, elapsed_ms: float) -> AssertionResult:
    max_ms = float(assertion.value)
    passed = elapsed_ms <= max_ms
    return AssertionResult(
        assertion=assertion,
        passed=passed,
        actual=round(elapsed_ms, 1),
        message="" if passed else f"latency {elapsed_ms:.1f}ms > max {max_ms}ms",
    )


def check_cost(assertion: Assertion, cost_usd: float) -> AssertionResult:
    max_cost = float(assertion.value)
    passed = cost_usd <= max_cost
    return AssertionResult(
        assertion=assertion,
        passed=passed,
        actual=round(cost_usd, 6),
        message="" if passed else f"cost ${cost_usd:.6f} > max ${max_cost:.6f}",
    )
