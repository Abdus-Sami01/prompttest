import pytest
import tempfile
from pathlib import Path

from prompttest.loader import load_suite, _interpolate
from prompttest.types import AssertionType


BASIC_YAML = """
name: basic-suite
tests:
  - name: greeting test
    prompt: "Say hello"
    assertions:
      - type: contains
        value: hello
  - name: exact test
    prompt: "Reply OK"
    assertions:
      - type: exact
        value: OK
"""

VARS_YAML = """
name: vars-suite
vars:
  language: Python
tests:
  - name: templated test
    prompt: "What is {{language}}?"
    vars:
      topic: programming
    assertions:
      - type: contains
        value: "{{language}}"
"""

DEFAULTS_YAML = """
name: defaults-suite
defaults:
  threshold: 0.9
  weight: 2.0
tests:
  - name: semantic test
    prompt: "Describe a cat"
    assertions:
      - type: semantic
        value: "A small furry animal"
"""

SHORTHAND_YAML = """
name: shorthand-suite
tests:
  - name: shorthand test
    prompt: "Say hello"
    assertions:
      - "hello"
      - "world"
"""

TAGS_YAML = """
name: tagged-suite
tests:
  - name: fast test
    prompt: "Quick"
    tags: [fast, smoke]
    assertions:
      - type: contains
        value: quick
  - name: slow test
    prompt: "Slow"
    tags: [slow]
    assertions:
      - type: contains
        value: slow
"""


class TestLoadSuite:
    def test_basic_load(self, tmp_path):
        f = tmp_path / "test.yaml"
        f.write_text(BASIC_YAML)
        name, tests = load_suite(f)
        assert name == "basic-suite"
        assert len(tests) == 2
        assert tests[0].name == "greeting test"
        assert tests[0].assertions[0].type == AssertionType.CONTAINS

    def test_variable_interpolation(self, tmp_path):
        f = tmp_path / "test.yaml"
        f.write_text(VARS_YAML)
        name, tests = load_suite(f)
        assert "Python" in tests[0].prompt

    def test_defaults_applied(self, tmp_path):
        f = tmp_path / "test.yaml"
        f.write_text(DEFAULTS_YAML)
        _, tests = load_suite(f)
        assert tests[0].assertions[0].threshold == 0.9
        assert tests[0].assertions[0].weight == 2.0

    def test_shorthand_assertions(self, tmp_path):
        f = tmp_path / "test.yaml"
        f.write_text(SHORTHAND_YAML)
        _, tests = load_suite(f)
        assert len(tests[0].assertions) == 2
        assert tests[0].assertions[0].type == AssertionType.CONTAINS
        assert tests[0].assertions[0].value == "hello"

    def test_tags_loaded(self, tmp_path):
        f = tmp_path / "test.yaml"
        f.write_text(TAGS_YAML)
        _, tests = load_suite(f)
        assert tests[0].tags == ["fast", "smoke"]
        assert tests[1].tags == ["slow"]

    def test_name_from_filename(self, tmp_path):
        f = tmp_path / "my_suite.yaml"
        f.write_text("tests:\n  - name: t\n    prompt: p\n    assertions:\n      - type: contains\n        value: x\n")
        name, _ = load_suite(f)
        assert name == "my_suite"


class TestInterpolate:
    def test_simple(self):
        assert _interpolate("Hello {{name}}", {"name": "World"}) == "Hello World"

    def test_missing_var_kept(self):
        assert _interpolate("Hello {{missing}}", {}) == "Hello {{missing}}"

    def test_multiple_vars(self):
        result = _interpolate("{{a}} and {{b}}", {"a": "X", "b": "Y"})
        assert result == "X and Y"
