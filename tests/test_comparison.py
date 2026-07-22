import pytest
from prompttest.types import (
    Assertion, AssertionType, SuiteResult, TestCase, TestResult, Verdict,
)
from prompttest.comparison import compare


def _result(name: str, verdict: Verdict) -> TestResult:
    return TestResult(
        test=TestCase(name=name, prompt="p", assertions=[]),
        verdict=verdict,
        response="",
        assertion_results=[],
        elapsed_ms=1.0,
    )


class TestComparison:
    def test_no_changes(self):
        baseline = SuiteResult("s", [_result("t1", Verdict.PASS)], 1.0)
        current = SuiteResult("s", [_result("t1", Verdict.PASS)], 1.0)
        c = compare(baseline, current)
        assert not c.has_regressions
        assert len(c.improvements) == 0

    def test_regression_detected(self):
        baseline = SuiteResult("s", [_result("t1", Verdict.PASS)], 1.0)
        current = SuiteResult("s", [_result("t1", Verdict.FAIL)], 1.0)
        c = compare(baseline, current)
        assert c.has_regressions
        assert len(c.regressions) == 1
        assert c.regressions[0].test_name == "t1"
        assert c.regressions[0].was == "pass"
        assert c.regressions[0].now == "fail"

    def test_improvement_detected(self):
        baseline = SuiteResult("s", [_result("t1", Verdict.FAIL)], 1.0)
        current = SuiteResult("s", [_result("t1", Verdict.PASS)], 1.0)
        c = compare(baseline, current)
        assert not c.has_regressions
        assert len(c.improvements) == 1

    def test_mixed_changes(self):
        baseline = SuiteResult("s", [
            _result("t1", Verdict.PASS),
            _result("t2", Verdict.FAIL),
            _result("t3", Verdict.PASS),
        ], 1.0)
        current = SuiteResult("s", [
            _result("t1", Verdict.FAIL),
            _result("t2", Verdict.PASS),
            _result("t3", Verdict.PASS),
        ], 1.0)
        c = compare(baseline, current)
        assert len(c.regressions) == 1
        assert len(c.improvements) == 1
        assert c.regressions[0].test_name == "t1"
        assert c.improvements[0].test_name == "t2"

    def test_new_test_ignored(self):
        baseline = SuiteResult("s", [_result("t1", Verdict.PASS)], 1.0)
        current = SuiteResult("s", [
            _result("t1", Verdict.PASS),
            _result("t2", Verdict.FAIL),
        ], 1.0)
        c = compare(baseline, current)
        assert not c.has_regressions

    def test_pass_rates(self):
        baseline = SuiteResult("s", [
            _result("t1", Verdict.PASS),
            _result("t2", Verdict.FAIL),
        ], 1.0)
        current = SuiteResult("s", [
            _result("t1", Verdict.PASS),
            _result("t2", Verdict.PASS),
        ], 1.0)
        c = compare(baseline, current)
        assert c.baseline_pass_rate == 0.5
        assert c.current_pass_rate == 1.0
