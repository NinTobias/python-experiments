"""Two classic iterative approximations.

    babylonian(x, n)            sqrt(x) after n Babylonian (Heron) steps
    babylonian_scaled(m, x)     |m|*sqrt(x) with a modified step, same idea
    approximate_ln(x)           ln(x) from its alternating power series

The "scaled" step replaces the factor 1/2 by c = m^2 / (m^2 + 1).  The fixed
point g = c * (x/g + g) then satisfies g^2 = m^2 * x, i.e. g = |m|*sqrt(x).

Run the file for an interactive demo of babylonian_scaled().
"""
from __future__ import annotations

import math


def babylonian(x: float, n: int = 30) -> float:
    """Approximate sqrt(x) with n steps of  g <- (x/g + g) / 2, starting at 1."""
    if x < 0:
        raise ValueError("x must not be negative")
    guess = 1.0
    for _ in range(n):
        guess = 0.5 * (x / guess + guess)
    return guess


def scaling_factor(m: float) -> float:
    """The factor c(m) = m^2 / (m^2 + 1) that replaces 1/2 in the scaled method."""
    return (m * m) / (m * m + 1)


def babylonian_scaled(m: float, x: float, n: int = 100_000) -> float:
    """Approximate |m| * sqrt(x) with up to n steps of  g <- c(m) * (x/g + g).

    Unlike the plain method this converges only linearly (quadratically for
    m = 1), and slower the larger |m| is, so it stops early once g settles.
    """
    if x < 0:
        raise ValueError("x must not be negative")
    c = scaling_factor(m)
    guess = 1.0
    for _ in range(n):
        new = c * (x / guess + guess)
        if abs(new - guess) <= 1e-15 * abs(new):
            return new
        guess = new
    return guess


def approximate_ln(x: float, terms: int = 1000) -> float:
    """ln(x) = sum_{n>=1} (-1)^(n+1) (x-1)^n / n, valid for 0 < x <= 2."""
    if not 0 < x <= 2:
        raise ValueError("the series only converges for 0 < x <= 2")
    return sum((-1) ** (n + 1) * (x - 1) ** n / n for n in range(1, terms + 1))


if __name__ == "__main__":
    for x in (2, 10, 144):
        print(f"sqrt({x}) ~ {babylonian(x)}   (math.sqrt: {math.sqrt(x)})")
    for x in (0.5, 1, 1.5, 2):
        print(f"ln({x}) ~ {approximate_ln(x)}   (math.log: {math.log(x)})")

    print("\nScaled method - enter m and x (Ctrl+C to quit)")
    while True:
        try:
            m = float(input("m: "))
            x = float(input("x: "))
            if m == 0 or x == 0:
                print("  Then the answer is 0.\n")
            elif x < 0:
                print("  x must not be negative.\n")
            else:
                print(f"  {m} * sqrt({x}) ~ {babylonian_scaled(m, x)}\n")
        except (KeyboardInterrupt, EOFError):
            break
        except ValueError:
            print("  Please enter numbers.\n")
