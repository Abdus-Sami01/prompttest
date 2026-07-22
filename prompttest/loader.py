from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml

from prompttest.types import Assertion, AssertionType, TestCase


def load_suite(path: str | Path) -> tuple[str, list[TestCase]]:
    path = Path(path)
    with open(path) as f:
        data = yaml.safe_load(f)

    suite_name = data.get("name", path.stem)
    defaults = data.get("defaults", {})
    global_vars = data.get("vars", {})

    tests = []
    for test_data in data.get("tests", []):
        test = _parse_test(test_data, defaults, global_vars)
        tests.append(test)

    return suite_name, tests


def load_suites_from_dir(directory: str | Path, pattern: str = "*.yaml") -> list[tuple[str, list[TestCase]]]:
    directory = Path(directory)
    suites = []
    for path in sorted(directory.glob(pattern)):
        suites.append(load_suite(path))
    for path in sorted(directory.glob("*.yml")):
        if not any(s_path.stem == path.stem for s_path, _ in [(p, None) for p in directory.glob(pattern)]):
            suites.append(load_suite(path))
    return suites


def _parse_test(data: dict, defaults: dict, global_vars: dict) -> TestCase:
    name = data["name"]
    prompt_template = data["prompt"]

    local_vars = {**global_vars, **data.get("vars", {})}
    prompt = _interpolate(prompt_template, local_vars)

    raw_assertions = data.get("assertions", data.get("assert", []))
    assertions = [_parse_assertion(a, defaults) for a in raw_assertions]

    tags = data.get("tags", [])
    description = data.get("description", "")

    return TestCase(
        name=name,
        prompt=prompt,
        assertions=assertions,
        tags=tags,
        vars=local_vars,
        description=description,
    )


def _parse_assertion(data: dict | str, defaults: dict) -> Assertion:
    if isinstance(data, str):
        return Assertion(type=AssertionType.CONTAINS, value=data)

    assertion_type = AssertionType(data["type"])
    value = data.get("value", data.get("expected"))
    threshold = data.get("threshold", defaults.get("threshold", 0.8))
    weight = data.get("weight", defaults.get("weight", 1.0))

    return Assertion(
        type=assertion_type,
        value=value,
        threshold=threshold,
        weight=weight,
    )


def _interpolate(template: str, vars: dict[str, str]) -> str:
    def replacer(match: re.Match) -> str:
        key = match.group(1)
        return str(vars.get(key, match.group(0)))

    return re.sub(r"\{\{(\w+)\}\}", replacer, template)
