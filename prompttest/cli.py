from __future__ import annotations

import argparse
import sys
from pathlib import Path

from prompttest.comparison import compare
from prompttest.loader import load_suite, load_suites_from_dir
from prompttest.reporter import report_json, report_junit, report_text
from prompttest.runner import run_suite
from prompttest.snapshot import load_snapshot, save_snapshot
from prompttest.types import LLMCallable


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="prompttest",
        description="Regression testing framework for LLM prompts",
    )
    parser.add_argument(
        "paths",
        nargs="+",
        help="YAML test suite files or directories",
    )
    parser.add_argument(
        "--llm",
        required=True,
        help="Python import path to LLM callable (module:function)",
    )
    parser.add_argument(
        "--format",
        choices=["text", "json", "junit"],
        default="text",
        help="Output format (default: text)",
    )
    parser.add_argument(
        "--tags",
        nargs="*",
        help="Only run tests with these tags",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Show all assertion results, not just failures",
    )
    parser.add_argument(
        "--fail-under",
        type=float,
        default=0.0,
        help="Fail if pass rate drops below this threshold (0.0-1.0)",
    )
    parser.add_argument(
        "--save-snapshot",
        type=str,
        default=None,
        help="Save results as baseline snapshot to this path",
    )
    parser.add_argument(
        "--diff",
        type=str,
        default=None,
        help="Compare against a saved baseline snapshot",
    )
    parser.add_argument(
        "--fail-on-regression",
        action="store_true",
        help="Return exit code 1 if regressions detected vs baseline",
    )
    parser.add_argument(
        "--parallel", "-j",
        type=int,
        default=1,
        help="Number of parallel workers for test execution (default: 1)",
    )

    args = parser.parse_args(argv)
    llm_fn = _import_callable(args.llm)

    all_suites = []
    for path_str in args.paths:
        path = Path(path_str)
        if path.is_dir():
            all_suites.extend(load_suites_from_dir(path))
        else:
            all_suites.append(load_suite(path))

    exit_code = 0
    for suite_name, tests in all_suites:
        result = run_suite(llm_fn, suite_name, tests, tags=args.tags, parallel=args.parallel)

        if args.format == "json":
            print(report_json(result))
        elif args.format == "junit":
            print(report_junit(result))
        else:
            report_text(result, verbose=args.verbose)

        if args.save_snapshot:
            save_snapshot(result, args.save_snapshot)
            print(f"  Snapshot saved: {args.save_snapshot}")

        if args.diff:
            baseline = load_snapshot(args.diff)
            diff = compare(baseline, result)
            _print_diff(diff)
            if args.fail_on_regression and diff.has_regressions:
                exit_code = 1

        if result.failed > 0 or result.errored > 0:
            exit_code = 1
        if args.fail_under > 0 and result.pass_rate < args.fail_under:
            exit_code = 1

    return exit_code


def _print_diff(diff) -> None:
    print(f"\n  Baseline: {diff.baseline_pass_rate:.1%} -> Current: {diff.current_pass_rate:.1%}")

    if diff.regressions:
        print(f"  REGRESSIONS ({len(diff.regressions)}):")
        for r in diff.regressions:
            print(f"    {r.test_name}: {r.was} -> {r.now}")

    if diff.improvements:
        print(f"  IMPROVEMENTS ({len(diff.improvements)}):")
        for r in diff.improvements:
            print(f"    {r.test_name}: {r.was} -> {r.now}")

    if not diff.regressions and not diff.improvements:
        print("  No changes detected.")
    print()


def _import_callable(dotted_path: str) -> LLMCallable:
    module_path, _, attr_name = dotted_path.rpartition(":")
    if not module_path:
        module_path, _, attr_name = dotted_path.rpartition(".")

    if not module_path or not attr_name:
        print(f"error: --llm must be module:function (got {dotted_path!r})", file=sys.stderr)
        sys.exit(2)

    import importlib
    module = importlib.import_module(module_path)
    fn = getattr(module, attr_name)
    return fn


if __name__ == "__main__":
    sys.exit(main())
