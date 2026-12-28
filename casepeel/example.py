"""A small refactor that passes the example suite."""


def original(items):
    result = items.copy()
    result[0], result[-1] = result[-1], result[0]
    return result


def refactor(items):
    return items[-1:] + items[1:-1] + items[:1]


SEEDS = [([42, 17, 5, 23],), ([8, 3],), ([2, 4, 8],)]
