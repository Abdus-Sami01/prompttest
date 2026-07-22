from __future__ import annotations

import json
from pathlib import Path

from prompttest.types import SuiteResult


def save_snapshot(result: SuiteResult, path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    data = {
        "suite": result.name,
        "total": result.total,
        "passed": result.passed,
        "failed": result.failed,
        "pass_rate": round(result.pass_rate, 4),
        "total_ms": round(result.total_ms, 1),
        "results": [
            {
                "name": r.test.name,
                "verdict": r.verdict.value,
                "response": r.response,
                "elapsed_ms": round(r.elapsed_ms, 1),
            }
            for r in result.results
        ],
    }

    with open(path, "w") as f:
        json.dump(data, f, indent=2)


def load_snapshot(path: str | Path) -> SuiteResult:
    path = Path(path)
    with open(path) as f:
        data = json.load(f)

    from prompttest.types import PromptTestCase, PromptTestResult, Verdict

    results = []
    for r in data["results"]:
        test = PromptTestCase(name=r["name"], prompt="", assertions=[])
        result = PromptTestResult(
            test=test,
            verdict=Verdict(r["verdict"]),
            response=r.get("response", ""),
            assertion_results=[],
            elapsed_ms=r.get("elapsed_ms", 0),
        )
        results.append(result)

    return SuiteResult(
        name=data["suite"],
        results=results,
        total_ms=data.get("total_ms", 0),
    )


def snapshot_exists(path: str | Path) -> bool:
    return Path(path).exists()
