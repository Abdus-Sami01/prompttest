from __future__ import annotations

from dataclasses import dataclass

from prompttest.runner import run_suite
from prompttest.types import LLMCallable, SuiteResult, TestCase


@dataclass(frozen=True)
class ModelConfig:
    name: str
    llm_fn: LLMCallable


@dataclass(frozen=True)
class MultiModelResult:
    results: dict[str, SuiteResult]

    @property
    def model_names(self) -> list[str]:
        return list(self.results.keys())

    def best_model(self) -> str:
        return max(self.results, key=lambda m: self.results[m].pass_rate)

    def worst_model(self) -> str:
        return min(self.results, key=lambda m: self.results[m].pass_rate)

    def summary_table(self) -> list[dict]:
        rows = []
        for name, result in self.results.items():
            rows.append({
                "model": name,
                "passed": result.passed,
                "failed": result.failed,
                "total": result.total,
                "pass_rate": round(result.pass_rate, 4),
                "total_ms": round(result.total_ms, 1),
            })
        return sorted(rows, key=lambda r: r["pass_rate"], reverse=True)


def run_multi_model(
    models: list[ModelConfig],
    suite_name: str,
    tests: list[TestCase],
    tags: list[str] | None = None,
) -> MultiModelResult:
    results = {}
    for model in models:
        result = run_suite(model.llm_fn, suite_name, tests, tags=tags)
        results[model.name] = result
    return MultiModelResult(results=results)
