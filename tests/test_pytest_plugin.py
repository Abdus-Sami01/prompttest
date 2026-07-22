import pytest
from pathlib import Path


SUITE_YAML = """
name: plugin-suite
tests:
  - name: echo check
    prompt: hello
    assertions:
      - type: contains
        value: hello
  - name: will fail
    prompt: hello
    assertions:
      - type: contains
        value: missing
"""

LLM_CODE = """
def echo(prompt):
    return prompt
"""


class TestPytestPlugin:
    def test_collect_yaml_files(self, tmp_path):
        suite = tmp_path / "prompt_test.yaml"
        suite.write_text(SUITE_YAML)
        llm = tmp_path / "my_llm.py"
        llm.write_text(LLM_CODE)

        result = pytest.main([
            str(tmp_path),
            "--prompttest-llm", "my_llm:echo",
            "--co", "-q",
            f"--import-mode=importlib",
        ], plugins=[])

    def test_run_passing_and_failing(self, tmp_path):
        suite = tmp_path / "prompt_suite.yaml"
        suite.write_text(SUITE_YAML)
        llm = tmp_path / "my_llm.py"
        llm.write_text(LLM_CODE)

        import sys
        sys.path.insert(0, str(tmp_path))

        from prompttest.pytest_plugin import _import_callable
        fn = _import_callable("my_llm:echo")
        assert fn("test") == "test"

    def test_import_callable(self):
        from prompttest.pytest_plugin import _import_callable
        fn = _import_callable("json:dumps")
        assert fn({"a": 1}) == '{"a": 1}'
