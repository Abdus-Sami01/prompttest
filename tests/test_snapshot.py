import json
import pytest
from prompttest.types import (
    Assertion, AssertionType, PromptTestCase, PromptTestResult,
    SuiteResult, Verdict,
)
from prompttest.snapshot import save_snapshot, load_snapshot, snapshot_exists


def _make_suite() -> SuiteResult:
    test = PromptTestCase(name="t1", prompt="hello", assertions=[
        Assertion(type=AssertionType.CONTAINS, value="hello"),
    ])
    result = PromptTestResult(
        test=test,
        verdict=Verdict.PASS,
        response="hello world",
        assertion_results=[],
        elapsed_ms=5.0,
    )
    return SuiteResult(name="snap-suite", results=[result], total_ms=5.0)


class TestSnapshot:
    def test_save_and_load(self, tmp_path):
        path = tmp_path / "snapshot.json"
        suite = _make_suite()
        save_snapshot(suite, path)

        loaded = load_snapshot(path)
        assert loaded.name == "snap-suite"
        assert loaded.total == 1
        assert loaded.results[0].test.name == "t1"
        assert loaded.results[0].verdict == Verdict.PASS
        assert loaded.results[0].response == "hello world"

    def test_snapshot_exists(self, tmp_path):
        path = tmp_path / "missing.json"
        assert not snapshot_exists(path)

        save_snapshot(_make_suite(), path)
        assert snapshot_exists(path)

    def test_snapshot_creates_dirs(self, tmp_path):
        path = tmp_path / "sub" / "dir" / "snap.json"
        save_snapshot(_make_suite(), path)
        assert path.exists()

    def test_snapshot_file_valid_json(self, tmp_path):
        path = tmp_path / "snap.json"
        save_snapshot(_make_suite(), path)
        with open(path) as f:
            data = json.load(f)
        assert data["suite"] == "snap-suite"
        assert data["passed"] == 1
        assert data["pass_rate"] == 1.0
