# Three clocks, nine passing examples

What makes a clock show **8:60 PM**? The old implementation added 30 minutes without carrying the hour. We replayed this and two other documented bugs with [CasePeel 0.1.0](https://github.com/caimingshuo/casepeel/releases/tag/v0.1.0).

<details>
<summary>Watch the 25-second animated replay</summary>

![PyBot misses a carry, Babel reads midnight as noon, Arrow raises at a year boundary. An independent sweep checks 81 inputs before and after the fixes.](clocks.webp)

</details>

We picked three known issues and wrote a small adapter, input domain and independent reference for each. All nine starting inputs passed on both revisions. CasePeel then tried nearby values until it found a mismatch in each older revision. The film condenses these traces. The runtime for the search itself has no model or external service.

| Project | Passing inputs | First discrepancy | After reduction | Old result | Expected |
| --- | --- | --- | --- | --- | --- |
| [PyBot](pybot.md) | Minutes 0, 10, 20 | 3:40 pm | 3:30 pm | `8.60pm` | `9pm` |
| [Babel](https://github.com/python-babel/babel/pull/1366) | 2, 4, 6 AM | 12 AM | Same input | `12:00` | `00:00` |
| [Arrow](https://github.com/arrow-py/arrow/blob/1.4.0/CHANGELOG.rst#L445) | 1, 2, 4 nines | 8 nines | 7 nines | `ValueError` | Midnight on Jan 1, 2027 |

## How we checked the answers

The independent sweep ran **after** each search and checked all inputs in three small domains. Each of the 81 inputs ran once on each side. The 34 mismatches are instances of three known problems. These counts do not estimate how often the projects fail on real traffic.

| Project | Earlier version | With fix | What varied |
| --- | --- | --- | --- |
| PyBot | [7d63c7f](https://github.com/huggingface/pybot/commit/7d63c7fbebb44c7e466e5c8b5c1f341ab767929e) · 30/60 | [Proposed patch #31](https://github.com/huggingface/pybot/pull/31) · 0/60 | Every minute of the 3 pm hour in UK winter, converted to Delhi. Python datetime plus 5 hours 30 minutes supplied the answer. |
| Babel | 2.18.0 · 1/12 | 2.19.0 · 0/12 | Each whole AM hour in en_US, formatted on the 24-hour clock. The reference uses hour modulo 12. |
| Arrow | 0.14.5 · 3/9 | 0.14.6 · 0/9 | One to nine repeated 9s after 2026-12-31T23:59:59. The reference rounds to the nearest microsecond using Decimal, then adds that duration with datetime. |

[Search and sweep code](../examples/clock_replay.py) · [Original traces](clocks/before.json) · [Patched traces](clocks/after.json)

## Reproduce with Python 3.11 and uv

From a checkout of CasePeel on macOS or Linux, review the pinned code first. These commands install historical dependencies in separate temporary environments and run each version in its own process.

```sh
demo="$(mktemp -d)"
git clone https://github.com/huggingface/pybot.git "$demo/pybot"
git -C "$demo/pybot" fetch origin refs/pull/31/head

uv venv --python 3.11 "$demo/before"
uv venv --python 3.11 "$demo/after"
uv pip install --python "$demo/before/bin/python" . Babel==2.18.0 arrow==0.14.5 python-dateutil==4.0.0
uv pip install --python "$demo/after/bin/python" . Babel==2.19.0 arrow==0.14.6 python-dateutil==4.0.0

git -C "$demo/pybot" switch --detach 7d63c7fbebb44c7e466e5c8b5c1f341ab767929e
PYTHONPATH="$demo/pybot" "$demo/before/bin/python" examples/clock_replay.py before > "$demo/before.json"

git -C "$demo/pybot" switch --detach 6f191eddbcfd1d43fe2c9fed1080586900c0b0f8
PYTHONPATH="$demo/pybot" "$demo/after/bin/python" examples/clock_replay.py after > "$demo/after.json"

diff -u docs/clocks/before.json "$demo/before.json"
diff -u docs/clocks/after.json "$demo/after.json"
```

Both diffs should be empty. The trace records valid calls in execution order. Inputs excluded by the domain predicate count toward `skipped` and never reach the target function. The sweep records every mismatch separately.
