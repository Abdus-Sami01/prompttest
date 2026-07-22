from __future__ import annotations

from dataclasses import dataclass

from prompttest.types import SuiteResult


@dataclass(frozen=True)
class Regression:
    test_name: str
    was: str
    now: str


@dataclass(frozen=True)
class ComparisonResult:
    baseline_pass_rate: float
    current_pass_rate: float
    regressions: list[Regression]
    improvements: list[Regression]

    @property
    def has_regressions(self) -> bool:
        return len(self.regressions) > 0


def compare(baseline: SuiteResult, current: SuiteResult) -> ComparisonResult:
    baseline_map = {r.test.name: r.verdict.value for r in baseline.results}
    current_map = {r.test.name: r.verdict.value for r in current.results}

    regressions = []
    improvements = []

    all_names = set(baseline_map.keys()) | set(current_map.keys())
    for name in sorted(all_names):
        old = baseline_map.get(name)
        new = current_map.get(name)

        if old is None or new is None:
            continue
        if old == new:
            continue

        change = Regression(test_name=name, was=old, now=new)
        if old == "pass" and new != "pass":
            regressions.append(change)
        elif old != "pass" and new == "pass":
            improvements.append(change)

    return ComparisonResult(
        baseline_pass_rate=baseline.pass_rate,
        current_pass_rate=current.pass_rate,
        regressions=regressions,
        improvements=improvements,
    )
