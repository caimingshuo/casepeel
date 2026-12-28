import unittest

from casepeel import check, same
from casepeel.example import SEEDS, original, refactor


def identity(x):
    return x


class Checks(unittest.TestCase):
    def test_seed_then_mutate_then_reduce(self):
        r = check(original, refactor, SEEDS)
        self.assertEqual(r.status, "different")
        self.assertEqual(r.seeds_checked, 3)
        self.assertEqual(r.seed, SEEDS[0])
        self.assertEqual(r.first.args, ([42],))
        self.assertEqual(r.difference.args, ([0],))
        self.assertEqual(r.difference.expected, [0])
        self.assertEqual(r.difference.actual, [0, 0])
        self.assertGreater(r.reductions, 0)
        self.assertEqual(r, check(original, refactor, SEEDS))

    def test_same(self):
        self.assertFalse(same([1], [True]))
        self.assertFalse(same(1, 1.0))
        self.assertFalse(same([1], (1,)))
        self.assertTrue(same(dict(x=None, y=[1]), dict(y=[1], x=None)))
        self.assertFalse(same(dict(a=[1]), dict(a=[1.0])))

    def test_budget_is_hard_limit(self):
        for n in range(3, 30):
            r = check(original, refactor, SEEDS, budget=n)
            self.assertLessEqual(r.tried, n)
        self.assertEqual(check(original, refactor, SEEDS, budget=3).status, "no_difference")

    def test_bad_inputs_fail_loudly(self):
        for bad in [[], [1], [(set(),)], [(float("inf"),)], [({5: 1},)]]:
            with self.assertRaises((ValueError, TypeError)):
                check(identity, identity, bad)
        with self.assertRaises(TypeError):
            check(identity, lambda x: object(), [(1,)])
        with self.assertRaises(ValueError):
            check(identity, identity, [(1,), (2,)], budget=1)

    def test_all_rejected(self):
        r = check(identity, identity, [(4,)], valid=lambda x: False)
        self.assertEqual(r.status, "inconclusive")
        self.assertEqual(r.skipped, 1)
        self.assertEqual(check(lambda x: 1 / 0, identity, [(1,)]).status, "inconclusive")

    def test_shrink_can_be_disabled(self):
        r = check(original, refactor, SEEDS, shrink=False)
        self.assertEqual(r.difference, r.first)
        self.assertEqual(r.reductions, 0)

    def test_predicate_applies_to_search_and_reduction(self):
        r = check(identity, lambda x: x - 1, [(100,)], valid=lambda x: x >= 10)
        self.assertGreaterEqual(r.difference.args[0], 10)
        self.assertLess(r.difference.args[0], 100)

    def test_separate_copies(self):
        a = ([3, 2, 1],)

        def sort_in_place(x):
            x.sort()
            return x

        self.assertEqual(check(sort_in_place, sorted, [a]).status, "no_difference")
        self.assertEqual(a, ([3, 2, 1],))

    def test_exception_preserved(self):
        def bad(x):
            if x < 1:
                raise RuntimeError()
            raise KeyError()

        r = check(identity, bad, [(200,)])
        self.assertEqual(r.difference.error, "KeyError")
        self.assertEqual(r.difference.args, (1,))

    def test_multiple_args_and_duplicate_seeds(self):
        r = check(lambda a, b: a + b, lambda a, b: a + abs(b), [(1, 1), (1, 1)])
        self.assertEqual(r.seeds_checked, 1)
        self.assertEqual(r.difference.args[1], -1)

    def test_nested_edits(self):
        arg = ({"active": (True,)},)
        r = check(identity, lambda x: {} if x.get("active") == (False,) else x, [arg])
        self.assertEqual(r.difference.args, ({"active": (False,)},))

    def test_whitespace(self):
        r = check(identity, lambda x: x.strip(), [("hello",)])
        self.assertEqual(r.difference.args, (" ",))

    def test_no_args(self):
        r = check(lambda: 0, lambda: 1, [()])
        self.assertEqual(r.difference.args, ())

    def test_float_boundary(self):
        r = check(identity, lambda x: x if x != 1.99 else 0, [(2.0,)])
        self.assertEqual(r.difference.args, (1.99,))

    def test_integer_boundary(self):
        r = check(identity, lambda x: x if x < 30 else x + 1, [(20,)])
        self.assertEqual(r.first.args, (40,))
        self.assertEqual(r.difference.args, (30,))
