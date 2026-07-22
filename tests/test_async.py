import pytest
from prompttest.types import Assertion, AssertionType, TestCase, Verdict
from prompttest.runner import arun_test, arun_suite


async def async_echo(prompt: str) -> str:
    return prompt


async def async_error(prompt: str) -> str:
    raise ValueError("async boom")


@pytest.mark.asyncio
class TestAsyncRunner:
    async def test_passing_async_test(self):
        test = TestCase(name="async-pass", prompt="hello", assertions=[
            Assertion(type=AssertionType.CONTAINS, value="hello"),
        ])
        result = await arun_test(async_echo, test)
        assert result.verdict == Verdict.PASS

    async def test_failing_async_test(self):
        test = TestCase(name="async-fail", prompt="hello", assertions=[
            Assertion(type=AssertionType.CONTAINS, value="missing"),
        ])
        result = await arun_test(async_echo, test)
        assert result.verdict == Verdict.FAIL

    async def test_error_async_test(self):
        test = TestCase(name="async-err", prompt="hello", assertions=[
            Assertion(type=AssertionType.CONTAINS, value="x"),
        ])
        result = await arun_test(async_error, test)
        assert result.verdict == Verdict.ERROR
        assert "async boom" in result.error

    async def test_async_suite(self):
        tests = [
            TestCase(name="t1", prompt="hello", assertions=[
                Assertion(type=AssertionType.CONTAINS, value="hello"),
            ]),
            TestCase(name="t2", prompt="world", assertions=[
                Assertion(type=AssertionType.CONTAINS, value="missing"),
            ]),
        ]
        result = await arun_suite(async_echo, "async-suite", tests)
        assert result.passed == 1
        assert result.failed == 1
