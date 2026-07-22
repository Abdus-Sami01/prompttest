from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Protocol


class LLMCallable(Protocol):
    def __call__(self, prompt: str) -> str: ...


class AsyncLLMCallable(Protocol):
    async def __call__(self, prompt: str) -> str: ...


class AssertionType(Enum):
    EXACT = "exact"
    CONTAINS = "contains"
    NOT_CONTAINS = "not_contains"
    REGEX = "regex"
    SEMANTIC = "semantic"
    SCHEMA = "schema"
    SENTIMENT = "sentiment"
    CUSTOM = "custom"
    LENGTH_MIN = "length_min"
    LENGTH_MAX = "length_max"
    STARTS_WITH = "starts_with"
    ENDS_WITH = "ends_with"
    COST_MAX = "cost_max"
    LATENCY_MAX = "latency_max"


class Verdict(Enum):
    PASS = "pass"
    FAIL = "fail"
    ERROR = "error"
    SKIP = "skip"


@dataclass(frozen=True)
class Assertion:
    type: AssertionType
    value: Any
    threshold: float = 0.8
    weight: float = 1.0


@dataclass(frozen=True)
class PromptTestCase:
    name: str
    prompt: str
    assertions: list[Assertion]
    tags: list[str] = field(default_factory=list)
    vars: dict[str, str] = field(default_factory=dict)
    description: str = ""


TestCase = PromptTestCase


@dataclass(frozen=True)
class AssertionResult:
    assertion: Assertion
    passed: bool
    actual: Any
    message: str = ""


@dataclass(frozen=True)
class PromptTestResult:
    test: PromptTestCase
    verdict: Verdict
    response: str
    assertion_results: list[AssertionResult]
    elapsed_ms: float
    error: str = ""


TestResult = PromptTestResult


@dataclass(frozen=True)
class SuiteResult:
    name: str
    results: list[TestResult]
    total_ms: float

    @property
    def passed(self) -> int:
        return sum(1 for r in self.results if r.verdict == Verdict.PASS)

    @property
    def failed(self) -> int:
        return sum(1 for r in self.results if r.verdict == Verdict.FAIL)

    @property
    def errored(self) -> int:
        return sum(1 for r in self.results if r.verdict == Verdict.ERROR)

    @property
    def skipped(self) -> int:
        return sum(1 for r in self.results if r.verdict == Verdict.SKIP)

    @property
    def total(self) -> int:
        return len(self.results)

    @property
    def pass_rate(self) -> float:
        if not self.results:
            return 0.0
        return self.passed / self.total
