"""Bounded differential checks for trusted, deterministic Python functions."""

from copy import deepcopy
from dataclasses import dataclass
from itertools import islice
from math import isfinite
from typing import Optional

from .mutations import interleave, magnitude, variants


def _validate(x):
    if type(x) in (tuple, list):
        for v in x:
            _validate(v)
    elif type(x) is dict:
        for k, v in x.items():
            if type(k) is not str:
                raise TypeError("dictionary keys must be strings")
            _validate(v)
    elif type(x) is float and not isfinite(x):
        raise TypeError("expected a finite float")
    elif type(x) not in (int, float, str, bool, type(None)):
        raise TypeError(f"unsupported value type: {type(x).__name__}")


def same(a, b):
    """Type-aware recursive equality for the supported Python literals."""
    if type(a) is not type(b):
        return False
    if isinstance(a, (tuple, list)):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(same(v, b[k]) for k, v in a.items())
    return a == b


@dataclass(frozen=True)
class Difference:
    args: tuple
    expected: object
    actual: object
    error: Optional[str] = None


@dataclass(frozen=True)
class Result:
    tried: int
    skipped: int
    seeds_checked: int
    seed: Optional[tuple] = None
    first: Optional[Difference] = None
    difference: Optional[Difference] = None
    reductions: int = 0

    @property
    def status(self):
        if self.difference is not None:
            return "different"
        return "no_difference" if self.tried > self.skipped else "inconclusive"


def check(reference, candidate, seeds, *, budget=256, valid=None, shrink=True):
    """Check a sequence of argument tuples. The budget includes rejected cases and shrinking."""
    if type(budget) is not int or budget < 1:
        raise ValueError("budget must be a positive integer")
    seeds = list(islice(seeds, budget + 1))
    if not seeds or len(seeds) > budget:
        raise ValueError("provide at least one seed and enough budget to check all seeds")
    if not all(type(s) in (list, tuple) for s in seeds):
        raise TypeError("each seed must be a list or tuple of positional arguments")
    seeds = [tuple(s) for s in seeds]
    _validate(seeds)
    seen = set()
    skipped = checked = 0
    accepted = []

    def run(args):
        nonlocal skipped
        seen.add(repr(args))
        if valid is not None and not valid(*deepcopy(args)):
            skipped += 1
            return None
        try:
            expected = reference(*deepcopy(args))
        except Exception:
            skipped += 1
            return None
        _validate(expected)
        try:
            actual = candidate(*deepcopy(args))
        except Exception as exc:
            return Difference(args, expected, None, type(exc).__name__)
        _validate(actual)
        if not same(expected, actual):
            return Difference(args, expected, actual)
        return None

    def trials():
        nonlocal checked
        for seed in seeds:
            if repr(seed) in seen:
                continue
            before = skipped
            d = run(seed)
            if skipped == before:
                checked += 1
                accepted.append(seed)
            yield seed, d

        def stream(seed):
            for args in variants(seed):
                yield seed, args

        for seed, args in interleave(stream(s) for s in accepted):
            if len(seen) >= budget:
                break
            if repr(args) not in seen:
                yield seed, run(args)

    for seed, first in trials():
        if first is None:
            continue
        diff = first
        steps = 0
        while shrink and len(seen) < budget:
            current_cost = (len(repr(diff.args)), magnitude(diff.args))
            for smaller in variants(diff.args, shrinking=True):
                if len(seen) >= budget:
                    break
                key = repr(smaller)
                if key in seen or (len(key), magnitude(smaller)) >= current_cost:
                    continue
                found = run(smaller)
                if found is not None and found.error == first.error:
                    diff = found
                    steps += 1
                    break
            else:
                break
        return Result(len(seen), skipped, checked, seed, first, diff, steps)
    return Result(len(seen), skipped, checked)
