# CasePeel

**Find a small input that breaks your Python refactor.** CasePeel reads examples from your tests, tries nearby inputs against both versions, and writes a regression test you can keep.

[中文说明](docs/zh.md) · [How it works](#how-it-works) · [Contributing](CONTRIBUTING.md) · [MIT](LICENSE)

<p align="center">
  <a href="docs/clocks.md"><img src="docs/clocks.webp" width="510" alt="Three clock bug replays. Old PyBot produces 8.60pm, Babel reads midnight as noon and Arrow fails to round into a new year."></a>
</p>

[**Replay the three clock bugs**](docs/clocks.md) · We started with nine passing examples. CasePeel reproduced known issues in older versions of PyBot, Babel and Arrow. See the exact inputs, reference functions and results before and after the fixes.

## Try it in 30 seconds

Python 3.9+ and the standard library are enough to run the checkout.

```sh
git clone https://github.com/caimingshuo/casepeel.git
cd casepeel
python3 -m casepeel demo
```

The demo swaps the first and last items of a list. When the list has just one item, the shorter implementation duplicates it.

```text
CasePeel  /  Behavior changed

  Seed                   ([42, 17, 5, 23],)
  First difference       ([42],)
  Reduced arguments      ([0],)
  Reference              [0]
  Candidate              [0, 0]
```

Install the CLI in a virtual environment with `python -m pip install .` or run it directly from GitHub with `uvx --from git+https://github.com/caimingshuo/casepeel@v0.1.0 casepeel demo`.

## Use your existing tests

Suppose you edited `discount` in a single file. Compare the working copy to the last commit and turn any difference into a test.

```sh
casepeel check pricing.py:discount --against HEAD \
  --from-tests tests/test_pricing.py \
  --write-test tests/test_discount_regression.py
```

The test reader looks for literal positional calls such as `assert discount(100) == 5`. It parses the files without importing them. The reference function supplies the expected output. Calls using variables, keyword arguments or fixtures are skipped.

### Run a complete example

From this checkout, compare two functions in [the same file](examples/pricing.py). Each full dollar earns a five-cent discount. Both functions pass the [three existing examples](examples/test_pricing.py).

```sh
python3 -m casepeel check examples/pricing.py:discount \
  --against examples/pricing.py:original \
  --valid examples/pricing.py:valid \
  --from-tests examples/test_pricing.py \
  --html report.local.html --write-test test_discount.py
```

CasePeel finds a difference at 99 cents and reduces it to **51 cents**. The refactor gives a five-cent discount too early. The command exits with status 1 for this intentional difference.

Run `python3 test_discount.py`. Change the implementation of `discount` to `return (cents // 100) * 5` and run the test again. It should now pass. The generated test uses only the standard library and the file under test.

### Supply inputs directly

Choose one input source per run.

| Option | Meaning |
| --- | --- |
| `--seed '[100]'` | Call the function with one integer. Repeat the option for more examples. |
| `--seed '[[3, 7], 2]'` | Call it with a list and an integer. |
| `--seeds examples/prices.json` | Load a JSON array of argument arrays. |
| `--from-tests test_a.py test_b.py` | Collect literal calls in Python `assert` statements by function name. |

Use `--json` for machine-readable results, `--html report.html` for an offline report and `--budget 100` to cap search and reduction together. Output files must be new. `check` exits with **0** for no difference found, **1** for a difference and **2** for an error or no usable reference calls. A successful `demo` exits with 0.

## Python API

```python
from casepeel import check

result = check(
    reference=lambda n: (n // 100) * 5,
    candidate=lambda n: round(n / 100) * 5,
    seeds=[(100,), (200,), (300,)],
    valid=lambda n: n >= 0,
    budget=128,
)
assert result.difference.args == (51,)
assert result.difference.expected == 0
assert result.difference.actual == 5
```

## How it works

1. Run the supplied positional arguments first. Each function gets its own deep copy.
2. Rotate through seeds and argument positions. Try deterministic edits such as adjacent integers, a doubled value, inserted whitespace, dropped keys, or shorter lists.
3. On the first difference, try smaller inputs while preserving the kind of failure. Prefer shorter Python representations, breaking ties by integer magnitude. Use `--no-shrink` to stop immediately.
4. Review the reference result before adopting it. A behavior change can be intentional.

### Boundaries

- Run **trusted, synchronous, deterministic code**. Target modules and Git revisions execute in the current Python process, with the same permissions as your shell. There is no timeout or sandbox. Reports and generated tests contain the inputs and outputs.
- The Git mode reads a single historical file. Both versions use current dependencies. Use the Python API with wrappers for package-relative imports or complex setup.
- Supported inputs and outputs are finite floats, integers, strings, booleans, `None`, lists, tuples and string-keyed dictionaries. Comparison is recursive and type-sensitive. Wrap functions that mutate inputs in place to return the data you want to compare.
- A rejected input or an exception from the reference counts as a skip. A candidate exception on a valid input counts as a difference. Check the skip count. Use `--valid` to constrain the domain.
- The default budget is 256 distinct inputs, including skips and reductions. Search is local and greedy. It can miss bugs and does not guarantee the globally smallest counterexample.

## Background

While trying [HL-Code](https://gist.github.com/yitianlian/6025e9b20f884d1d9cb5fa85ba52a996) on [MBPP](https://github.com/google-research/google-research/tree/master/mbpp), we saw a generated list swap pass all three supplied tests and fail on a singleton. That observation inspired the demo. CasePeel runs locally without a model, API key, or runtime dependencies.
