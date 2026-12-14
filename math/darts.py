"""Which scores can be thrown with k darts?

A dartboard has the sectors 1..m as singles, doubles and triples, plus the
outer bull (25) and the bullseye (50).  A real board has m = 20.  This module
treats m as a parameter, so you can ask the same question for imaginary boards.

    omega(m)               all single-dart scores of a board with m sectors
    reachable_scores(k)    every score reachable with at most k darts
    find_throws(score, k)  the shortest way to reach a score
    impossible_scores(k)   scores that cannot be thrown with k darts

Run the file for a short demo.
"""
from __future__ import annotations

from functools import lru_cache
from math import floor

# --------------------------------------------------------------------------
# The board
# --------------------------------------------------------------------------


def omega(m: int = 20) -> list[int]:
    """All distinct single-dart scores on a board with m sectors, descending."""
    singles = set(range(1, m + 1))
    doubles = {2 * i for i in range(1, m + 1)}
    triples = {3 * i for i in range(1, m + 1)}
    bulls = {25, 50}
    return sorted(singles | doubles | triples | bulls, reverse=True)


def omega_size_exact(m: int) -> int:
    """|omega(m)| by inclusion-exclusion (checked against omega() for m < 200)."""
    size = 3 * m - floor(m / 2) - 2 * floor(m / 3) + floor(m / 6)
    return size + 2 if m < 25 else size  # 25 and 50 are new below m = 25


def omega_size_approx(m: int) -> int:
    """Simple estimate for |omega(m)|; off by at most 1."""
    return 2 * m + 2 if m < 25 else 2 * m


def label(value: int) -> str:
    """Name of a sector on a real board, e.g. 60 -> 'T20', 50 -> 'BULL'.

    If a score can be hit in several ways, single beats double beats triple.
    """
    if value == 50:
        return "BULL"
    if value == 25:
        return "25"
    if 1 <= value <= 20:
        return str(value)
    if value % 2 == 0 and value // 2 <= 20:
        return f"D{value // 2}"
    if value % 3 == 0 and value // 3 <= 20:
        return f"T{value // 3}"
    raise ValueError(f"{value} is not a score of a single dart")


# --------------------------------------------------------------------------
# Reachable scores
# --------------------------------------------------------------------------


def sumset(a, b, m: int = 20) -> set[int]:
    """All sums x + y (x in a, y in b), plus every single-dart score."""
    return {x + y for x in a for y in b} | set(omega(m))


@lru_cache(maxsize=None)
def reachable_scores(darts: int, m: int = 20) -> frozenset[int]:
    """Every score that can be thrown with at most `darts` darts."""
    singles = omega(m)
    result = set(singles)
    for _ in range(darts - 1):
        result = sumset(result, singles, m)
    return frozenset(result)


def is_throwable(score: int, darts: int, m: int = 20) -> bool:
    return score in reachable_scores(darts, m)


def impossible_scores(darts: int, m: int = 20) -> list[int]:
    """Scores between 1 and the maximum that cannot be thrown with `darts` darts."""
    highest = darts * max(omega(m))
    reachable = reachable_scores(darts, m)
    return [s for s in range(1, highest + 1) if s not in reachable]


def number_of_impossible_scores(darts: int, m: int) -> int:
    """Impossible scores in the top window ((3k-2)m, 3km), with k = darts.

    This is the quantity J(k, m) from the original experiments.  For k = 3 it
    equals 2*floor(m/3) + 1 for every m from 25 up to 79 (the range checked);
    for smaller m the board is too sparse and the formula does not apply.
    """
    reachable = reachable_scores(darts, m)
    low, high = (3 * darts - 2) * m + 1, 3 * darts * m
    return sum(1 for s in range(low, high) if s not in reachable)


# --------------------------------------------------------------------------
# Shortest throw
# --------------------------------------------------------------------------


def find_throws(score: int, darts: int, m: int = 20) -> list[int] | None:
    """Fewest single-dart scores (largest first) adding up to `score`.

    Returns None if the score cannot be reached with at most `darts` darts.
    """
    if score < 0 or darts <= 0:
        return None
    values = omega(m)
    memo: dict[tuple[int, int, int], list[int] | None] = {}

    def solve(target: int, left: int, idx: int) -> list[int] | None:
        if target == 0:
            return []
        if target < 0 or left <= 0 or idx >= len(values):
            return None
        key = (target, left, idx)
        if key in memo:
            return memo[key]

        best = None
        if values[idx] <= target:
            rest = solve(target - values[idx], left - 1, idx)
            if rest is not None:
                best = [values[idx]] + rest
        skip = solve(target, left, idx + 1)
        if best is None or (skip is not None and len(skip) < len(best)):
            best = skip
        memo[key] = best
        return best

    return solve(score, darts, 0)


def describe_throw(score: int, darts: int) -> str:
    """Human-readable answer for a real board, e.g. 'T20, T19, BULL'."""
    throw = find_throws(score, darts)
    if throw is None:
        return f"{score} is not possible with {darts} darts."
    return f"{score} with {darts} darts: " + ", ".join(label(v) for v in throw)


# --------------------------------------------------------------------------


if __name__ == "__main__":
    print(describe_throw(167, 3))
    print(describe_throw(179, 3))

    print("\nImpossible scores on a real board:")
    for k in range(1, 5):
        print(f"  {k} dart(s): {impossible_scores(k)}")

    print("\n|omega(m)|  exact vs. estimate:")
    for m in (5, 10, 20, 25, 50):
        print(f"  m={m:<3} exact={omega_size_exact(m):<4} approx={omega_size_approx(m)}")

    print("\nImpossible scores J(3, m) in the top window, vs. 2*floor(m/3)+1:")
    for m in (20, 30, 40, 50):
        print(f"  m={m:<3} J={number_of_impossible_scores(3, m):<3} term={2 * (m // 3) + 1}")
