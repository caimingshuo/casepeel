"""Replay three known time-handling bugs. See docs/clocks.md for pinned environments."""

import argparse
import hashlib
import json
import warnings
from dataclasses import asdict
from datetime import datetime, timedelta
from decimal import Decimal
from importlib.metadata import version
from pathlib import Path
from unittest.mock import patch

import arrow
from babel.dates import parse_time
from bot.knowledge import travel
from casepeel import check

VERSIONS = {
    "before": (
        "2.18.0",
        "0.14.5",
        "7d63c7fbebb44c7e466e5c8b5c1f341ab767929e",
        "93af8415c36eee7b2c171ded948d506cf90de27321996d8f8ea484d4fc8d26e3",
    ),
    "after": (
        "2.19.0",
        "0.14.6",
        "6f191eddbcfd1d43fe2c9fed1080586900c0b0f8",
        "eded0a3c6a06e83db30c528dc907cf3000eee8fba97029169e22eece38ab6c8d",
    ),
}


def delhi(minute):
    stamp = datetime(2026, 1, 1, 15, minute) + timedelta(hours=5, minutes=30)
    minutes = f".{stamp.minute:02}" if stamp.minute else ""
    return f"3:{minute:02}pm here is {stamp.hour % 12}{minutes}pm in Delhi."


def pybot_answer(minute):
    question = f"what time is it in delhi when it's 3:{minute:02}pm here?"
    with patch.object(travel, "_uk_summer", return_value=False):
        return travel._time_zone({}, {"clean": question})


def hour24(hour):
    return f"{hour % 12:02}:00"


def babel_answer(hour):
    return parse_time(f"{hour}:00 AM", locale="en_US").strftime("%H:%M")


def rounded_timestamp(digits):
    micros = round(Decimal("0." + "9" * digits) * 1_000_000)
    result = datetime(2026, 12, 31, 23, 59, 59) + timedelta(microseconds=micros)
    return result.isoformat(timespec="microseconds")


def arrow_answer(digits):
    # Both old Arrow versions warn about a future change in 0.15.0.
    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore", message=r"The .get.. parsing method without a format.*"
        )
        result = arrow.get("2026-12-31T23:59:59." + "9" * digits)
    return result.naive.isoformat(timespec="microseconds")


def replay(reference, candidate, seeds, domain):
    trace = []

    def observed(x):
        item = {"input": x}
        trace.append(item)
        try:
            item["actual"] = candidate(x)
            return item["actual"]
        except Exception as exc:
            item["exception"] = type(exc).__name__
            raise

    found = check(reference, observed, [(x,) for x in seeds], valid=domain.__contains__)
    for item in trace:
        item["expected"] = reference(item["input"])
    # Independently check every value, including ones the bounded search did not visit.
    mismatches = []
    for x in domain:
        expected = reference(x)
        try:
            outcome = {"actual": candidate(x)}
        except Exception as exc:
            outcome = {"exception": type(exc).__name__}
        if outcome.get("actual") != expected:
            mismatches.append({"input": x, "expected": expected, **outcome})
    if any(row["input"] in seeds for row in mismatches):
        raise RuntimeError("A supplied seed failed")
    if bool(found.difference) != bool(mismatches):
        raise RuntimeError("Search and independent sweep disagree")
    return dict(
        seeds=seeds,
        search=asdict(found),
        trace=trace,
        sweep=dict(
            start=domain.start,
            stop_exclusive=domain.stop,
            count=len(domain),
            differences=mismatches,
        ),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=VERSIONS)
    phase = parser.parse_args().phase
    babel_version, arrow_version, commit, digest = VERSIONS[phase]
    requirements = {"babel": babel_version, "arrow": arrow_version, "casepeel": "0.1.0"}
    for package, expected in requirements.items():
        if version(package) != expected:
            raise SystemExit(f"Expected {package}=={expected} for {phase}")
    source = Path(travel.__file__).read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(source).hexdigest() != digest:
        raise SystemExit(f"Check your PyBot checkout. Expected travel.py from {commit}")
    runs = {
        "PyBot": replay(delhi, pybot_answer, [0, 10, 20], range(60)),
        "Babel": replay(hour24, babel_answer, [2, 4, 6], range(1, 13)),
        "Arrow": replay(rounded_timestamp, arrow_answer, [1, 2, 4], range(1, 10)),
    }
    print(
        json.dumps(
            {"phase": phase, "versions": dict(requirements, pybot=commit), "runs": runs},
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
