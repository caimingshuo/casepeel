"""Small deterministic edits. Iterators keep the search lazy and reproducible."""

from itertools import islice


def interleave(streams):
    live = [iter(stream) for stream in streams]
    while live:
        active = []
        for stream in live:
            try:
                value = next(stream)
            except StopIteration:
                continue
            active.append(stream)
            yield value
        live = active


def _deletions(x):
    # Try halves first, then finer chunks. Skip the empty case (already tried).
    width = len(x) // 2
    while width:
        for pos in range(0, len(x), width):
            yield x[:pos] + x[pos + width :]
        width //= 2


def _edit(x, shrinking=False):
    if x is None:
        return
    if type(x) is bool:
        yield not x
    elif type(x) in (int, float):
        for value in (0, 1, -1):
            yield type(x)(value)
        if not shrinking:
            yield x - 1
            yield x + 1
            if type(x) is float:
                yield x - 0.01
                yield x + 0.01
        if type(x) is int:
            if not shrinking:
                yield 2 * x
            sign = 1 if x >= 0 else -1
            step = abs(x) // 2
            while step:
                yield x - sign * step
                if not shrinking:
                    break
                step //= 2
        elif abs(x) >= 1:
            yield x / 2
    elif type(x) is str:
        yield ""
        if not shrinking:
            mid = len(x) // 2
            yield x[:mid] + " " + x[mid:]
            yield x.swapcase()
            yield x + " "
            yield "é"
        yield x[:1]
        yield x[-1:]
        yield from _deletions(x)
    elif type(x) in (list, tuple):
        yield x[:0]
        if x:
            if not shrinking:
                yield x[::-1]
                yield x + x[:1]
            yield x[:1]
            yield x[-1:]
            yield from _deletions(x)
            for i, item in enumerate(x):
                for replacement in islice(_edit(item, shrinking), 16):
                    yield x[:i] + type(x)([replacement]) + x[i + 1 :]
    elif type(x) is dict:
        yield {}
        for key in x:
            yield {k: v for k, v in x.items() if k != key}
            for replacement in islice(_edit(x[key], shrinking), 16):
                yield {**x, key: replacement}


def variants(args, shrinking=False):
    def edits(i):
        for value in _edit(args[i], shrinking):
            yield args[:i] + (value,) + args[i + 1 :]

    yield from interleave(edits(i) for i in range(len(args)))


def magnitude(x):
    """Prefer smaller integers when two literals occupy the same space."""
    if type(x) is int:
        return abs(x)
    if type(x) is dict:
        x = tuple(x.values())
    if type(x) in (tuple, list):
        return sum(map(magnitude, x))
    return 0
