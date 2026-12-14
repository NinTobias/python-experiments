"""Nested fractions built from the coefficients 1..n.

Each function evaluates a continued fraction of n terms; they differ in the
order the numerators are picked:

    paired_coefficients(n)       y <- (n-x) / ((n-x) + y)
    complement_coefficients(n)   y <- (x+1) / ((n-x) + y)
    random_coefficients(n)       numerators 1..n drawn in random order

average_random_coefficients() estimates the mean of the random version, and
plot_average_random_coefficients() shows how that mean depends on n.
"""
from __future__ import annotations

import decimal
import random

import matplotlib.pyplot as plt

PRECISION = 15


def paired_coefficients(n: int) -> decimal.Decimal:
    with decimal.localcontext() as ctx:
        ctx.prec = PRECISION
        y = decimal.Decimal(1)
        for x in range(1, n):
            y = decimal.Decimal(n - x) / (n - x + y)
        return y


def complement_coefficients(n: int) -> decimal.Decimal:
    with decimal.localcontext() as ctx:
        ctx.prec = PRECISION
        y = decimal.Decimal(1) / n
        for x in range(1, n):
            y = decimal.Decimal(x + 1) / (n - x + y)
        return y


def random_coefficients(n: int) -> decimal.Decimal:
    with decimal.localcontext() as ctx:
        ctx.prec = PRECISION
        numerators = list(range(1, n + 1))
        random.shuffle(numerators)
        y = decimal.Decimal(numerators.pop()) / n
        for x in range(1, n):
            y = decimal.Decimal(numerators.pop()) / (n - x + y)
        return y


def average_random_coefficients(samples: int, n: int) -> decimal.Decimal:
    """Mean of `samples` evaluations of random_coefficients(n)."""
    total = decimal.Decimal(0)
    for _ in range(samples):
        total += random_coefficients(n)
    return total / samples


def plot_average_random_coefficients(samples: int, max_n: int) -> None:
    """Plot the sampled average for n = 1 .. max_n."""
    ns = list(range(1, max_n + 1))
    averages = [float(average_random_coefficients(samples, n)) for n in ns]
    plt.plot(ns, averages)
    plt.xlabel("n (number of coefficients)")
    plt.ylabel(f"average over {samples} samples")
    plt.grid(True)
    plt.show()


if __name__ == "__main__":
    for n in (5, 10, 50):
        print(f"n={n:<3} paired={paired_coefficients(n)}  complement={complement_coefficients(n)}")
    plot_average_random_coefficients(samples=2_000, max_n=30)
