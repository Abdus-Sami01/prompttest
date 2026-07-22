import json
import io
import pytest
from prompttest.types import (
    Assertion, AssertionResult, AssertionType,
    SuiteResult, TestCase, TestResult, Verdict,
)
from prompttest.reporter import report_text, report_json, report_junit


def _make_result(name: str, verdict: Verdict, elapsed: float = 10.0) -> TestResult:
    test = TestCase(name=name, prompt="p", assertions=[])
    return TestResult(
        test=test,
        verdict=verdict,
        response="resp",
        assertion_results=[],
        elapsed_ms=elapsed,
    )


def _make_suite(name: str = "test-suite") -> SuiteResult:
    return SuiteResult(
        name=name,
        results=[
            _make_result("passing", Verdict.PASS),
            _make_result("failing", Verdict.FAIL, 20.0),
        ],
        total_ms=30.0,
    )


class TestTextReport:
    def test_output_contains_suite_name(self):
        buf = io.StringIO()
        report_text(_make_suite("my-suite"), out=buf)
        output = buf.getvalue()
        assert "my-suite" in output

    def test_output_contains_pass_fail(self):
        buf = io.StringIO()
        report_text(_make_suite(), out=buf)
        output = buf.getvalue()
        assert "1 passed" in output
        assert "1 failed" in output

    def test_output_contains_pass_rate(self):
        buf = io.StringIO()
        report_text(_make_suite(), out=buf)
        output = buf.getvalue()
        assert "50.0%" in output


class TestJsonReport:
    def test_valid_json(self):
        output = report_json(_make_suite())
        data = json.loads(output)
        assert data["passed"] == 1
        assert data["failed"] == 1
        assert data["pass_rate"] == 0.5

    def test_contains_results(self):
        output = report_json(_make_suite())
        data = json.loads(output)
        assert len(data["results"]) == 2


class TestJunitReport:
    def test_valid_xml_structure(self):
        output = report_junit(_make_suite("junit-test"))
        assert '<?xml version="1.0"' in output
        assert 'testsuite name="junit-test"' in output
        assert "<testcase" in output

    def test_failure_element(self):
        test = TestCase(name="fail-test", prompt="p", assertions=[
            Assertion(type=AssertionType.CONTAINS, value="x"),
        ])
        result = TestResult(
            test=test,
            verdict=Verdict.FAIL,
            response="resp",
            assertion_results=[
                AssertionResult(
                    assertion=Assertion(type=AssertionType.CONTAINS, value="x"),
                    passed=False,
                    actual="resp",
                    message="missing x",
                )
            ],
            elapsed_ms=5.0,
        )
        suite = SuiteResult(name="s", results=[result], total_ms=5.0)
        output = report_junit(suite)
        assert "<failure" in output
        assert "missing x" in output

    def test_error_element(self):
        result = TestResult(
            test=TestCase(name="err-test", prompt="p", assertions=[]),
            verdict=Verdict.ERROR,
            response="",
            assertion_results=[],
            elapsed_ms=1.0,
            error="boom",
        )
        suite = SuiteResult(name="s", results=[result], total_ms=1.0)
        output = report_junit(suite)
        assert "<error" in output
        assert "boom" in output

    def test_xml_escaping(self):
        result = TestResult(
            test=TestCase(name='test "with" <special> &chars', prompt="p", assertions=[]),
            verdict=Verdict.PASS,
            response="",
            assertion_results=[],
            elapsed_ms=1.0,
        )
        suite = SuiteResult(name="suite & <more>", results=[result], total_ms=1.0)
        output = report_junit(suite)
        assert "&amp;" in output
        assert "&lt;" in output
        assert "&quot;" in output
