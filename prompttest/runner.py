from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Callable

from prompttest.assertions import check_assertion
from prompttest.metrics import check_latency, check_cost
from prompttest.types import (
    AssertionResult,
    AssertionType,
    LLMCallable,
    SuiteResult,
    TestCase,
    TestResult,
    Verdict,
)

RUNTIME_ASSERTION_TYPES = {AssertionType.LATENCY_MAX, AssertionType.COST_MAX}


def run_test(llm_fn: LLMCallable, test: TestCase, cost_usd: float = 0.0) -> TestResult:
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
        if assertion.type == AssertionType.LATENCY_MAX:
            assertion_results.append(check_latency(assertion, elapsed))
        elif assertion.type == AssertionType.COST_MAX:
            assertion_results.append(check_cost(assertion, cost_usd))
        else:
            assertion_results.append(check_assertion(assertion, response))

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
    parallel: int = 1,
) -> SuiteResult:
    start = time.perf_counter()

    filtered = tests
    if tags:
        tag_set = set(tags)
        filtered = [t for t in tests if tag_set.intersection(t.tags)]

    if parallel > 1:
        results = _run_parallel(llm_fn, filtered, parallel, on_result)
    else:
        results = _run_sequential(llm_fn, filtered, on_result)

    total_ms = (time.perf_counter() - start) * 1000
    return SuiteResult(name=name, results=results, total_ms=total_ms)


def _run_sequential(llm_fn, tests, on_result) -> list[TestResult]:
    results = []
    for test in tests:
        result = run_test(llm_fn, test)
        results.append(result)
        if on_result:
            on_result(result)
    return results


def _run_parallel(llm_fn, tests, max_workers, on_result) -> list[TestResult]:
    results_map: dict[int, TestResult] = {}

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(run_test, llm_fn, test): idx
            for idx, test in enumerate(tests)
        }
        for future in as_completed(futures):
            idx = futures[future]
            result = future.result()
            results_map[idx] = result
            if on_result:
                on_result(result)

    return [results_map[i] for i in range(len(tests))]


async def arun_test(llm_fn, test: TestCase, cost_usd: float = 0.0) -> TestResult:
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
        if assertion.type == AssertionType.LATENCY_MAX:
            assertion_results.append(check_latency(assertion, elapsed))
        elif assertion.type == AssertionType.COST_MAX:
            assertion_results.append(check_cost(assertion, cost_usd))
        else:
            assertion_results.append(check_assertion(assertion, response))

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
