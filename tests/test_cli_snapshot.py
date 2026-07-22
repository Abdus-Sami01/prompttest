import json
import pytest
from prompttest.cli import main


SUITE_YAML = """
name: snap-test
tests:
  - name: echo
    prompt: hello
    assertions:
      - type: contains
        value: hello
"""

LLM_MODULE = """
def echo(prompt):
    return prompt
"""


class TestCliSnapshot:
    def _setup(self, tmp_path):
        suite = tmp_path / "suite.yaml"
        suite.write_text(SUITE_YAML)
        llm = tmp_path / "snap_llm.py"
        llm.write_text(LLM_MODULE)
        import sys
        sys.path.insert(0, str(tmp_path))
        return suite

    def test_save_snapshot(self, tmp_path):
        suite = self._setup(tmp_path)
        snap_path = str(tmp_path / "baseline.json")
        main([str(suite), "--llm", "snap_llm:echo", "--save-snapshot", snap_path])
        with open(snap_path) as f:
            data = json.load(f)
        assert data["passed"] == 1

    def test_diff_no_changes(self, tmp_path, capsys):
        suite = self._setup(tmp_path)
        snap_path = str(tmp_path / "baseline.json")
        main([str(suite), "--llm", "snap_llm:echo", "--save-snapshot", snap_path])
        code = main([str(suite), "--llm", "snap_llm:echo", "--diff", snap_path])
        captured = capsys.readouterr()
        assert "No changes" in captured.out
        assert code == 0

    def test_diff_with_regression(self, tmp_path, capsys):
        suite = self._setup(tmp_path)
        snap_path = str(tmp_path / "baseline.json")
        main([str(suite), "--llm", "snap_llm:echo", "--save-snapshot", snap_path])

        failing_suite = tmp_path / "suite.yaml"
        failing_suite.write_text("""
name: snap-test
tests:
  - name: echo
    prompt: hello
    assertions:
      - type: contains
        value: missing
""")
        code = main([
            str(failing_suite), "--llm", "snap_llm:echo",
            "--diff", snap_path, "--fail-on-regression",
        ])
        captured = capsys.readouterr()
        assert "REGRESSIONS" in captured.out
        assert code == 1
