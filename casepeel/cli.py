"""Command line interface."""

import argparse
import json
import sys
from contextlib import ExitStack, redirect_stdout
from pathlib import Path

from . import __version__, check, example
from .render import html_report, json_report, regression_test, text_report
from .seeds import from_tests
from .targets import load_function, split_target


def parser():
    root = argparse.ArgumentParser(
        prog="casepeel",
        description="Find small changes in the behavior of trusted Python functions.",
    )
    root.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    modes = root.add_subparsers(dest="mode", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true", help="print a machine-readable report")
    common.add_argument(
        "--html", type=Path, metavar="FILE", help="save an offline report to a new file"
    )
    common.add_argument(
        "--budget",
        type=int,
        default=256,
        help="maximum unique inputs including reductions (default 256)",
    )
    common.add_argument("--no-shrink", action="store_true", help="stop at the first difference")
    modes.add_parser("demo", parents=[common], help="try the bundled list example")
    p = modes.add_parser(
        "check",
        parents=[common],
        help="compare a function to a reference",
        description="Runs both files locally. Use only trusted, deterministic code.",
    )
    p.add_argument("target", metavar="FILE.py:FUNCTION")
    p.add_argument(
        "--against",
        required=True,
        metavar="REF",
        help="Git revision, e.g. HEAD, or another FILE.py:FUNCTION",
    )
    seeds = p.add_mutually_exclusive_group(required=True)
    seeds.add_argument(
        "--seed",
        action="append",
        metavar="JSON",
        help="one JSON array of positional arguments, repeatable",
    )
    seeds.add_argument(
        "--seeds",
        type=Path,
        metavar="FILE",
        help="JSON file containing an array of argument arrays",
    )
    seeds.add_argument(
        "--from-tests",
        type=Path,
        nargs="+",
        metavar="TEST.py",
        help="collect literal positional arguments from assert statements",
    )
    p.add_argument(
        "--valid", metavar="FILE.py:FUNCTION", help="predicate defining legal arguments"
    )
    p.add_argument(
        "--write-test",
        type=Path,
        metavar="FILE",
        help="write a new standalone unittest if behavior differs",
    )
    return root


def _check(opts):
    path, name = split_target(opts.target)
    if opts.from_tests:
        seeds = from_tests(opts.from_tests, name)
    elif opts.seed:
        seeds = [json.loads(s) for s in opts.seed]
    else:
        seeds = json.loads(opts.seeds.read_text(encoding="utf8"))
    if not isinstance(seeds, list) or not all(isinstance(s, list) for s in seeds):
        raise ValueError("each seed must be a JSON array of positional arguments")
    with ExitStack() as stack, redirect_stdout(sys.stderr):
        reference = stack.enter_context(
            load_function(*split_target(opts.against))
            if ":" in opts.against
            else load_function(path, name, opts.against)
        )
        candidate = stack.enter_context(load_function(path, name))
        valid = (
            stack.enter_context(load_function(*split_target(opts.valid)))
            if opts.valid
            else None
        )
        result = check(
            reference,
            candidate,
            seeds,
            budget=opts.budget,
            valid=valid,
            shrink=not opts.no_shrink,
        )
    if opts.write_test and result.difference:
        code = regression_test(result.difference, path, name, opts.write_test)
        with opts.write_test.open("x", encoding="utf8") as f:
            f.write(code)
    return result


def main(argv=None):
    opts = parser().parse_args(argv)
    try:
        if opts.mode == "demo":
            target = "demo / swap first and last"
            result = check(
                example.original,
                example.refactor,
                example.SEEDS,
                budget=opts.budget,
                shrink=not opts.no_shrink,
            )
        else:
            target = opts.target
            result = _check(opts)
        if opts.html:
            with opts.html.open("x", encoding="utf8") as f:
                f.write(html_report(result, target))
        print(json_report(result) if opts.json else text_report(result))
        if result.status == "inconclusive":
            return 2
        return int(opts.mode == "check" and result.status == "different")
    except Exception as exc:
        print(f"casepeel: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
