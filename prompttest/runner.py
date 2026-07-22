from __future__ import annotations

import time
from typing import Callable

from prompttest.assertions import check_assertion
from prompttest.types import (
    AssertionResult,
    LLMCallable,
    SuiteResult,
    TestCase,
    TestResult,
    Verdict,
)


def run_test(llm_fn: LLMCallable, test: TestCase) -> TestResult:
    start = time.perf_counter()
    try:
        response = llm_fn(test.prompt)
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return TestResult(
            test=test,
            verdict=Verdict.ERROR,
            response="",
            assertion_results=[],
            elapsed_ms=elapsed,
            error=str(e),
        )

    elapsed = (time.perf_counter() - start) * 1000

    assertion_results = []
    for assertion in test.assertions:
        result = check_assertion(assertion, response)
        assertion_results.append(result)

    all_passed = all(r.passed for r in assertion_results)
    verdict = Verdict.PASS if all_passed else Verdict.FAIL

    return TestResult(
        test=test,
        verdict=verdict,
        response=response,
        assertion_results=assertion_results,
        elapsed_ms=elapsed,
    )


def run_suite(
    llm_fn: LLMCallable,
    name: str,
    tests: list[TestCase],
    tags: list[str] | None = None,
    on_result: Callable[[TestResult], None] | None = None,
) -> SuiteResult:
    start = time.perf_counter()

    filtered = tests
    if tags:
        tag_set = set(tags)
        filtered = [t for t in tests if tag_set.intersection(t.tags)]

    results = []
    for test in filtered:
        result = run_test(llm_fn, test)
        results.append(result)
        if on_result:
            on_result(result)

    total_ms = (time.perf_counter() - start) * 1000

    return SuiteResult(name=name, results=results, total_ms=total_ms)


async def arun_test(llm_fn, test: TestCase) -> TestResult:
    start = time.perf_counter()
    try:
        response = await llm_fn(test.prompt)
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return TestResult(
            test=test,
            verdict=Verdict.ERROR,
            response="",
            assertion_results=[],
            elapsed_ms=elapsed,
            error=str(e),
        )

    elapsed = (time.perf_counter() - start) * 1000

    assertion_results = []
    for assertion in test.assertions:
        result = check_assertion(assertion, response)
        assertion_results.append(result)

    all_passed = all(r.passed for r in assertion_results)
    verdict = Verdict.PASS if all_passed else Verdict.FAIL

    return TestResult(
        test=test,
        verdict=verdict,
        response=response,
        assertion_results=assertion_results,
        elapsed_ms=elapsed,
    )


async def arun_suite(
    llm_fn,
    name: str,
    tests: list[TestCase],
    tags: list[str] | None = None,
    on_result: Callable[[TestResult], None] | None = None,
) -> SuiteResult:
    start = time.perf_counter()

    filtered = tests
    if tags:
        tag_set = set(tags)
        filtered = [t for t in tests if tag_set.intersection(t.tags)]

    results = []
    for test in filtered:
        result = await arun_test(llm_fn, test)
        results.append(result)
        if on_result:
            on_result(result)

    total_ms = (time.perf_counter() - start) * 1000

    return SuiteResult(name=name, results=results, total_ms=total_ms)
