import time
import pytest
from prompttest.types import Assertion, AssertionType, PromptTestCase, Verdict
from prompttest.runner import run_test


def slow_echo(prompt: str) -> str:
    time.sleep(0.05)
    return prompt


def fast_echo(prompt: str) -> str:
    return prompt


class TestLatencyAssertionInRunner:
    def test_latency_pass(self):
        test = PromptTestCase(name="fast", prompt="hello", assertions=[
            Assertion(type=AssertionType.LATENCY_MAX, value=5000),
            Assertion(type=AssertionType.CONTAINS, value="hello"),
        ])
        result = run_test(fast_echo, test)
        assert result.verdict == Verdict.PASS

    def test_latency_fail(self):
        test = PromptTestCase(name="slow", prompt="hello", assertions=[
            Assertion(type=AssertionType.LATENCY_MAX, value=1),
            Assertion(type=AssertionType.CONTAINS, value="hello"),
        ])
        result = run_test(slow_echo, test)
        assert result.verdict == Verdict.FAIL
        latency_results = [
            ar for ar in result.assertion_results
            if ar.assertion.type == AssertionType.LATENCY_MAX
        ]
        assert len(latency_results) == 1
        assert latency_results[0].passed is False

    def test_cost_pass(self):
        test = PromptTestCase(name="cheap", prompt="hello", assertions=[
            Assertion(type=AssertionType.COST_MAX, value=0.10),
        ])
        result = run_test(fast_echo, test, cost_usd=0.05)
        assert result.verdict == Verdict.PASS

    def test_cost_fail(self):
        test = PromptTestCase(name="expensive", prompt="hello", assertions=[
            Assertion(type=AssertionType.COST_MAX, value=0.001),
        ])
        result = run_test(fast_echo, test, cost_usd=0.01)
        assert result.verdict == Verdict.FAIL
