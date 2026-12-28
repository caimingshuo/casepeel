"""Replay an existing PyBot timezone regression on a local checkout.

Point PYTHONPATH at a trusted PyBot checkout and the CasePeel repository root.
This demo pins the winter offset and compares the formatted response to datetime.
"""

from datetime import datetime, timedelta
from unittest.mock import patch

from bot.knowledge import travel

from casepeel import check
from casepeel.render import text_report


def expected(minute):
    local = datetime(2026, 1, 1, 15, minute) + timedelta(hours=5, minutes=30)
    hh = local.hour % 12 or 12
    mm = f".{local.minute:02}" if local.minute else ""
    return f"3:{minute:02}pm here is {hh}{mm}pm in Delhi."


def ask(minute):
    text = f"what time is it in delhi when it's 3:{minute:02}pm here?"
    with patch.object(travel, "_uk_summer", return_value=False):
        return travel._time_zone({}, {"clean": text})


if __name__ == "__main__":
    report = check(expected, ask, [(0,), (10,), (20,)], valid=lambda m: 0 <= m < 60)
    print(text_report(report))
