import time
import pytest
from prompttest.types import Assertion, AssertionType, PromptTestCase, Verdict
from prompttest.runner import run_suite


def slow_echo(prompt: str) -> str:
    time.sleep(0.05)
    return prompt


class TestParallelExecution:
    def test_parallel_results_match_sequential(self):
        tests = [
            PromptTestCase(name=f"t{i}", prompt=f"hello{i}", assertions=[
                Assertion(type=AssertionType.CONTAINS, value=f"hello{i}"),
            ])
            for i in range(6)
        ]
        seq = run_suite(slow_echo, "seq", tests, parallel=1)
        par = run_suite(slow_echo, "par", tests, parallel=3)

        assert seq.passed == par.passed
        assert seq.failed == par.failed
        for s, p in zip(seq.results, par.results):
            assert s.test.name == p.test.name
            assert s.verdict == p.verdict

    def test_parallel_faster_than_sequential(self):
        tests = [
            PromptTestCase(name=f"t{i}", prompt=f"hello{i}", assertions=[
                Assertion(type=AssertionType.CONTAINS, value=f"hello{i}"),
            ])
            for i in range(6)
        ]
        seq = run_suite(slow_echo, "seq", tests, parallel=1)
        par = run_suite(slow_echo, "par", tests, parallel=6)
        assert par.total_ms < seq.total_ms

    def test_parallel_preserves_order(self):
        tests = [
            PromptTestCase(name=f"test_{i}", prompt=f"p{i}", assertions=[
                Assertion(type=AssertionType.CONTAINS, value=f"p{i}"),
            ])
            for i in range(10)
        ]
        result = run_suite(slow_echo, "ordered", tests, parallel=4)
        names = [r.test.name for r in result.results]
        assert names == [f"test_{i}" for i in range(10)]

    def test_parallel_on_result_called(self):
        calls = []
        tests = [
            PromptTestCase(name="t1", prompt="hello", assertions=[
                Assertion(type=AssertionType.CONTAINS, value="hello"),
            ]),
        ]
        run_suite(slow_echo, "cb", tests, parallel=2, on_result=lambda r: calls.append(r))
        assert len(calls) == 1
