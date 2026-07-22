from __future__ import annotations

import json
import sys
from typing import TextIO

from prompttest.types import SuiteResult, TestResult, Verdict


def report_text(suite: SuiteResult, out: TextIO = sys.stdout, verbose: bool = False) -> None:
    out.write(f"\n{'=' * 60}\n")
    out.write(f" {suite.name}\n")
    out.write(f"{'=' * 60}\n\n")

    for result in suite.results:
        icon = _verdict_icon(result.verdict)
        out.write(f"  {icon} {result.test.name}")
        out.write(f"  ({result.elapsed_ms:.0f}ms)\n")

        if result.verdict == Verdict.ERROR:
            out.write(f"     ERROR: {result.error}\n")

        if result.verdict == Verdict.FAIL or verbose:
            for ar in result.assertion_results:
                status = "PASS" if ar.passed else "FAIL"
                out.write(f"     [{status}] {ar.assertion.type.value}")
                if ar.message:
                    out.write(f" -- {ar.message}")
                out.write("\n")

        out.write("\n")

    out.write(f"{'─' * 60}\n")
    out.write(f"  {suite.passed} passed, {suite.failed} failed")
    if suite.errored:
        out.write(f", {suite.errored} errors")
    if suite.skipped:
        out.write(f", {suite.skipped} skipped")
    out.write(f" ({suite.total} total, {suite.total_ms:.0f}ms)\n")
    out.write(f"  Pass rate: {suite.pass_rate:.1%}\n")
    out.write(f"{'─' * 60}\n\n")


def report_json(suite: SuiteResult) -> str:
    data = {
        "suite": suite.name,
        "total": suite.total,
        "passed": suite.passed,
        "failed": suite.failed,
        "errored": suite.errored,
        "pass_rate": round(suite.pass_rate, 4),
        "total_ms": round(suite.total_ms, 1),
        "results": [_result_to_dict(r) for r in suite.results],
    }
    return json.dumps(data, indent=2)


def report_junit(suite: SuiteResult) -> str:
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<testsuite name="{_xml_escape(suite.name)}" tests="{suite.total}" '
        f'failures="{suite.failed}" errors="{suite.errored}" '
        f'time="{suite.total_ms / 1000:.3f}">',
    ]

    for result in suite.results:
        lines.append(
            f'  <testcase name="{_xml_escape(result.test.name)}" '
            f'time="{result.elapsed_ms / 1000:.3f}">'
        )

        if result.verdict == Verdict.FAIL:
            messages = [ar.message for ar in result.assertion_results if not ar.passed and ar.message]
            lines.append(f'    <failure message="{_xml_escape("; ".join(messages))}" />')

        if result.verdict == Verdict.ERROR:
            lines.append(f'    <error message="{_xml_escape(result.error)}" />')

        lines.append("  </testcase>")

    lines.append("</testsuite>")
    return "\n".join(lines)


def _verdict_icon(verdict: Verdict) -> str:
    return {"pass": "PASS", "fail": "FAIL", "error": "ERR!", "skip": "SKIP"}[verdict.value]


def _result_to_dict(result: TestResult) -> dict:
    return {
        "name": result.test.name,
        "verdict": result.verdict.value,
        "elapsed_ms": round(result.elapsed_ms, 1),
        "response_preview": result.response[:200] if result.response else "",
        "assertions": [
            {
                "type": ar.assertion.type.value,
                "passed": ar.passed,
                "actual": _safe_serialize(ar.actual),
                "message": ar.message,
            }
            for ar in result.assertion_results
        ],
        "error": result.error or None,
    }


def _safe_serialize(value) -> str | None:
    if value is None:
        return None
    try:
        json.dumps(value)
        return value
    except (TypeError, ValueError):
        return str(value)


def _xml_escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )
