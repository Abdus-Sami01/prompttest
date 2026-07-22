from __future__ import annotations

import importlib
from pathlib import Path

import pytest

from prompttest.loader import load_suite
from prompttest.runner import run_test
from prompttest.types import Verdict


def pytest_addoption(parser):
    group = parser.getgroup("prompttest")
    group.addoption(
        "--prompttest-llm",
        action="store",
        default=None,
        help="Python import path to LLM callable (module:function)",
    )
    group.addoption(
        "--prompttest-dir",
        action="store",
        default=None,
        help="Directory containing prompt test YAML files",
    )
    group.addoption(
        "--prompttest-tags",
        action="store",
        default=None,
        help="Comma-separated tags to filter prompt tests",
    )


def pytest_collect_file(parent, file_path):
    config = parent.config
    llm_path = config.getoption("--prompttest-llm")
    test_dir = config.getoption("--prompttest-dir")

    if llm_path is None:
        return None

    if test_dir:
        test_dir = Path(test_dir).resolve()
        if not str(file_path).startswith(str(test_dir)):
            return None

    if file_path.suffix in (".yaml", ".yml") and file_path.name.startswith("prompt"):
        return PromptTestFile.from_parent(parent, path=file_path)

    return None


class PromptTestFile(pytest.File):
    def collect(self):
        config = self.config
        tag_str = config.getoption("--prompttest-tags")
        tags = tag_str.split(",") if tag_str else None

        suite_name, tests = load_suite(self.path)

        if tags:
            tag_set = set(tags)
            tests = [t for t in tests if tag_set.intersection(t.tags)]

        for test in tests:
            yield PromptTestItem.from_parent(
                self,
                name=test.name,
                test_case=test,
            )


class PromptTestItem(pytest.Item):
    def __init__(self, name, parent, test_case):
        super().__init__(name, parent)
        self._test_case = test_case

    def runtest(self):
        llm_path = self.config.getoption("--prompttest-llm")
        llm_fn = _import_callable(llm_path)
        result = run_test(llm_fn, self._test_case)

        if result.verdict == Verdict.ERROR:
            raise PromptTestError(f"LLM error: {result.error}")
        if result.verdict == Verdict.FAIL:
            failures = [
                f"  [{ar.assertion.type.value}] {ar.message}"
                for ar in result.assertion_results
                if not ar.passed
            ]
            raise PromptTestFailure(
                f"Prompt test failed:\n" + "\n".join(failures)
            )

    def repr_failure(self, excinfo):
        if isinstance(excinfo.value, (PromptTestFailure, PromptTestError)):
            return str(excinfo.value)
        return super().repr_failure(excinfo)

    def reportinfo(self):
        return self.path, None, f"prompttest: {self.name}"


class PromptTestFailure(Exception):
    pass


class PromptTestError(Exception):
    pass


def _import_callable(dotted_path: str):
    module_path, _, attr_name = dotted_path.rpartition(":")
    if not module_path:
        module_path, _, attr_name = dotted_path.rpartition(".")
    module = importlib.import_module(module_path)
    return getattr(module, attr_name)
