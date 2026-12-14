"""Dates (DD.MM.YY) whose day, month and two-digit year form a Pythagorean triple.

Two rules are supported:

    "year"  day^2 + month^2 = year^2     the year is the hypotenuse
            (24.10.26:  10^2 + 24^2 = 26^2)
    "any"   any one of the three numbers may be the hypotenuse

    python pythagorean_dates.py            # rule "year"
    python pythagorean_dates.py --any      # rule "any"
"""
from __future__ import annotations

import argparse
from datetime import date, timedelta


def is_triple(day: int, month: int, yy: int, rule: str = "year") -> bool:
    if min(day, month, yy) <= 0:
        return False
    if rule == "year":
        return day * day + month * month == yy * yy
    a, b, c = day, month, yy
    return a * a + b * b == c * c or a * a + c * c == b * b or b * b + c * c == a * a


def dates_between(start: date, end: date, rule: str = "year"):
    """Every date in [start, end] that forms a triple."""
    current = start
    while current <= end:
        if is_triple(current.day, current.month, current.year % 100, rule):
            yield current
        current += timedelta(days=1)


def next_after(day: date, rule: str = "year", years: int = 400) -> date | None:
    return next(dates_between(day + timedelta(days=1), date(day.year + years, 12, 31), rule), None)


def previous_before(day: date, rule: str = "year", years: int = 400) -> date | None:
    found = list(dates_between(date(day.year - years, 1, 1), day - timedelta(days=1), rule))
    return found[-1] if found else None


def short(d: date) -> str:
    return f"{d.day:02d}.{d.month:02d}.{d.year % 100:02d}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--any", action="store_true", help='use the rule "any" instead of "year"')
    rule = "any" if parser.parse_args().any else "year"

    all_dates = list(dates_between(date(2001, 1, 1), date(2100, 12, 31), rule))
    print(f'Rule "{rule}": {len(all_dates)} dates in 2001-2100:')
    print("  " + ", ".join(short(d) for d in all_dates))

    today = date(2026, 10, 24)
    print(f"\nbefore {short(today)}: {short(previous_before(today, rule))}")
    after = next_after(today, rule)
    print(f"after  {short(today)}: {short(after)}  ({after.isoformat()})")
