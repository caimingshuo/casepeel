# Finding the minute that breaks a clock

This is a retrospective replay of [PyBot issue #30](https://github.com/huggingface/pybot/issues/30). The issue and [proposed fix #31](https://github.com/huggingface/pybot/pull/31) predate CasePeel.

The example holds the UK in winter and asks for the time in Delhi. A small wrapper compares PyBot's answer to Python's `datetime` plus five hours and thirty minutes. Only the minute varies, from 0 through 59.

![Trace of the minute carry](trace.svg)

The passing seeds are 0, 10 and 20. Doubling 20 produces the first mismatch at 40. Shrinking takes it to 30, where the extra half hour first needs to carry into the hour field.

## Reproduce it

From the CasePeel root on Linux or macOS, use a separate clone for the two revisions. Review the example and both revisions before executing them. This example uses the internal `_time_zone` function and expects the pinned source layout.

```sh
demo_dir="$(mktemp -d)"
git clone https://github.com/huggingface/pybot.git "$demo_dir/pybot"
git -C "$demo_dir/pybot" switch --detach 7d63c7fbebb44c7e466e5c8b5c1f341ab767929e
PYTHONPATH=".:$demo_dir/pybot" python3 examples/pybot_replay.py
```

Expected output includes the following two lines.

```text
Reference              '3:30pm here is 9pm in Delhi.'
Candidate              '3:30pm here is 8.60pm in Delhi.'
```

To check the proposed fix in the same temporary clone, fetch the PR and pin the tested commit.

```sh
git -C "$demo_dir/pybot" fetch origin refs/pull/31/head
git -C "$demo_dir/pybot" switch --detach 6f191eddbcfd1d43fe2c9fed1080586900c0b0f8
PYTHONPATH=".:$demo_dir/pybot" python3 examples/pybot_replay.py
```

The fixed version produced no difference in this bounded search. The example exercises one route in the time converter and makes no claim about the rest of the chatbot.
