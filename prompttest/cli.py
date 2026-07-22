from __future__ import annotations

import argparse
import sys
from pathlib import Path

from prompttest.loader import load_suite, load_suites_from_dir
from prompttest.reporter import report_json, report_junit, report_text
from prompttest.runner import run_suite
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
        result = run_suite(llm_fn, suite_name, tests, tags=args.tags)

        if args.format == "json":
            print(report_json(result))
        elif args.format == "junit":
            print(report_junit(result))
        else:
            report_text(result, verbose=args.verbose)

        if result.failed > 0 or result.errored > 0:
            exit_code = 1
        if args.fail_under > 0 and result.pass_rate < args.fail_under:
            exit_code = 1

    return exit_code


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
