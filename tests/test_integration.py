import json
import pytest
from pathlib import Path
from prompttest.loader import load_suite
from prompttest.runner import run_suite
from prompttest.types import Verdict


SUITE_YAML = """
name: integration-suite
vars:
  name: Alice
tests:
  - name: greeting contains name
    prompt: "Hello, my name is {{name}}"
    assertions:
      - type: contains
        value: Alice

  - name: exact echo
    prompt: "ECHO"
    assertions:
      - type: exact
        value: ECHO

  - name: regex phone
    prompt: "My number is 555-1234"
    assertions:
      - type: regex
        value: "\\\\d{3}-\\\\d{4}"

  - name: length bounds
    prompt: "short"
    assertions:
      - type: length_min
        value: 3
      - type: length_max
        value: 100

  - name: starts and ends
    prompt: "Hello World"
    assertions:
      - type: starts_with
        value: Hello
      - type: ends_with
        value: World

  - name: not contains
    prompt: "This is safe"
    assertions:
      - type: not_contains
        value: "dangerous"

  - name: schema validation
    prompt: '{"name": "Bob", "age": 25}'
    assertions:
      - type: schema
        value:
          type: object
          properties:
            name:
              type: string
            age:
              type: integer
          required:
            - name
            - age

  - name: shorthand contains
    prompt: "python is great"
    assertions:
      - "python"
      - "great"
"""


def echo_llm(prompt: str) -> str:
    return prompt


class TestIntegration:
    def test_full_suite_from_yaml(self, tmp_path):
        f = tmp_path / "suite.yaml"
        f.write_text(SUITE_YAML)
        name, tests = load_suite(f)
        result = run_suite(echo_llm, name, tests)
        assert result.total == 8
        assert result.passed == 8
        assert result.failed == 0
        assert result.pass_rate == 1.0

    def test_tag_filtering(self, tmp_path):
        yaml_content = """
name: tagged
tests:
  - name: fast
    prompt: hello
    tags: [smoke]
    assertions:
      - type: contains
        value: hello
  - name: slow
    prompt: world
    tags: [full]
    assertions:
      - type: contains
        value: world
"""
        f = tmp_path / "tagged.yaml"
        f.write_text(yaml_content)
        name, tests = load_suite(f)
        result = run_suite(echo_llm, name, tests, tags=["smoke"])
        assert result.total == 1
        assert result.results[0].test.name == "fast"

    def test_deliberate_failure(self, tmp_path):
        yaml_content = """
name: fail-suite
tests:
  - name: will fail
    prompt: "hello"
    assertions:
      - type: contains
        value: "goodbye"
"""
        f = tmp_path / "fail.yaml"
        f.write_text(yaml_content)
        name, tests = load_suite(f)
        result = run_suite(echo_llm, name, tests)
        assert result.failed == 1
        assert result.results[0].verdict == Verdict.FAIL
