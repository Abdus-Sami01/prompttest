import pytest
from prompttest.types import Assertion, AssertionType, TestCase, Verdict
from prompttest.runner import run_test, run_suite


def echo_llm(prompt: str) -> str:
    return prompt


def error_llm(prompt: str) -> str:
    raise RuntimeError("LLM exploded")


def make_test(name: str, prompt: str, assertions: list[Assertion]) -> TestCase:
    return TestCase(name=name, prompt=prompt, assertions=assertions)


class TestRunTest:
    def test_passing_test(self):
        test = make_test("pass", "hello world", [
            Assertion(type=AssertionType.CONTAINS, value="hello"),
        ])
        result = run_test(echo_llm, test)
        assert result.verdict == Verdict.PASS
        assert result.elapsed_ms > 0

    def test_failing_test(self):
        test = make_test("fail", "hello world", [
            Assertion(type=AssertionType.CONTAINS, value="goodbye"),
        ])
        result = run_test(echo_llm, test)
        assert result.verdict == Verdict.FAIL

    def test_error_test(self):
        test = make_test("err", "anything", [
            Assertion(type=AssertionType.CONTAINS, value="x"),
        ])
        result = run_test(error_llm, test)
        assert result.verdict == Verdict.ERROR
        assert "exploded" in result.error

    def test_multiple_assertions_all_pass(self):
        test = make_test("multi", "hello world", [
            Assertion(type=AssertionType.CONTAINS, value="hello"),
            Assertion(type=AssertionType.CONTAINS, value="world"),
        ])
        result = run_test(echo_llm, test)
        assert result.verdict == Verdict.PASS
        assert len(result.assertion_results) == 2

    def test_multiple_assertions_one_fails(self):
        test = make_test("multi-fail", "hello world", [
            Assertion(type=AssertionType.CONTAINS, value="hello"),
            Assertion(type=AssertionType.CONTAINS, value="missing"),
        ])
        result = run_test(echo_llm, test)
        assert result.verdict == Verdict.FAIL


class TestRunSuite:
    def test_suite_results(self):
        tests = [
            make_test("t1", "hello", [Assertion(type=AssertionType.CONTAINS, value="hello")]),
            make_test("t2", "world", [Assertion(type=AssertionType.CONTAINS, value="missing")]),
        ]
        result = run_suite(echo_llm, "test-suite", tests)
        assert result.passed == 1
        assert result.failed == 1
        assert result.total == 2
        assert result.total_ms > 0

    def test_suite_tag_filter(self):
        tests = [
            TestCase(name="t1", prompt="hello", assertions=[
                Assertion(type=AssertionType.CONTAINS, value="hello"),
            ], tags=["fast"]),
            TestCase(name="t2", prompt="world", assertions=[
                Assertion(type=AssertionType.CONTAINS, value="world"),
            ], tags=["slow"]),
        ]
        result = run_suite(echo_llm, "tagged", tests, tags=["fast"])
        assert result.total == 1
        assert result.results[0].test.name == "t1"

    def test_on_result_callback(self):
        calls = []
        tests = [
            make_test("t1", "hello", [Assertion(type=AssertionType.CONTAINS, value="hello")]),
        ]
        run_suite(echo_llm, "cb", tests, on_result=lambda r: calls.append(r.verdict))
        assert len(calls) == 1
        assert calls[0] == Verdict.PASS

    def test_empty_suite(self):
        result = run_suite(echo_llm, "empty", [])
        assert result.total == 0
        assert result.pass_rate == 0.0
