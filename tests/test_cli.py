import json
import pytest
from pathlib import Path
from prompttest.cli import main


BASIC_SUITE = """
name: cli-test
tests:
  - name: echo test
    prompt: "hello"
    assertions:
      - type: contains
        value: hello
"""

FAILING_SUITE = """
name: cli-fail
tests:
  - name: will fail
    prompt: "hello"
    assertions:
      - type: contains
        value: missing
"""

LLM_MODULE = """
def echo(prompt):
    return prompt
"""


class TestCli:
    def _setup(self, tmp_path, suite_yaml, llm_code=LLM_MODULE):
        suite_file = tmp_path / "suite.yaml"
        suite_file.write_text(suite_yaml)

        llm_file = tmp_path / "my_llm.py"
        llm_file.write_text(llm_code)

        import sys
        sys.path.insert(0, str(tmp_path))
        return suite_file

    def test_passing_suite_returns_zero(self, tmp_path):
        suite_file = self._setup(tmp_path, BASIC_SUITE)
        code = main([str(suite_file), "--llm", "my_llm:echo"])
        assert code == 0

    def test_failing_suite_returns_one(self, tmp_path):
        suite_file = self._setup(tmp_path, FAILING_SUITE)
        code = main([str(suite_file), "--llm", "my_llm:echo"])
        assert code == 1

    def test_json_output(self, tmp_path, capsys):
        suite_file = self._setup(tmp_path, BASIC_SUITE)
        main([str(suite_file), "--llm", "my_llm:echo", "--format", "json"])
        captured = capsys.readouterr()
        data = json.loads(captured.out)
        assert data["passed"] == 1

    def test_junit_output(self, tmp_path, capsys):
        suite_file = self._setup(tmp_path, BASIC_SUITE)
        main([str(suite_file), "--llm", "my_llm:echo", "--format", "junit"])
        captured = capsys.readouterr()
        assert "<testsuite" in captured.out

    def test_fail_under_threshold(self, tmp_path):
        suite_file = self._setup(tmp_path, BASIC_SUITE)
        code = main([str(suite_file), "--llm", "my_llm:echo", "--fail-under", "0.5"])
        assert code == 0

    def test_fail_under_not_met(self, tmp_path):
        suite_file = self._setup(tmp_path, FAILING_SUITE)
        code = main([str(suite_file), "--llm", "my_llm:echo", "--fail-under", "0.9"])
        assert code == 1
