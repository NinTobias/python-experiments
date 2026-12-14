"""Three ways to approximate pi.

    strip_bounds(n)    area under the unit circle in n strips -> lower/upper bound
    viete(n)           Viete's nested-square-root product, n factors
    monte_carlo(n)     throw n random darts at the unit square
    print_pi_banner()  the ASCII-art pi from the very first version

Run the file for a comparison table.
"""

from __future__ import annotations

import decimal
import random
from math import sqrt
from time import sleep

# --------------------------------------------------------------------------
# ASCII-art banner
# --------------------------------------------------------------------------

PI_BANNER = (
    "      ~~~THE APPROXIMATION OF PI~~~",
    "",
    "MMMMMMNKOxolccddddddddddddddddddddddddddM",
    "MMMNOl,..                              ;M",
    "MMXl.                                  ,M",
    "MXc  .,:cll:.  .:lllclll:.    .:cccccccdM",
    "Wo.'oKNMMMMK,  ;XMMMMMMMX;    cNMMMMMMMMM",
    "k':KMMMMMMM0'  cNMMMMMMM0'    oWMMMMMMMMM",
    "0kXMMMMMMMMk.  oWMMMMMMMO.   .dMMMMMMMMMM",
    "MMMMMMMMMMWo  .xMMMMMMMMx.   .kMMMMMMMMMM",
    "MMMMMMMMMMX:  .OMMMMMMMWo    '0MMMMMMMMMM",
    "MMMMMMMMMWk.  ,KMMMMMMMN:    ;XMMMMMMMMMM",
    "MMMMMMMMMK;   :XMMMMMMMK,    cNMMMMMMMMMM",
    "MMMMMMMMNl    lWMMMMMMMO.    oWMMMMMMMMMM",
    "MMMMMMMNd.   .dMMMMMMMMk.    oWMMMMMMMMMM",
    "MMMMMMNo.    .OMMMMMMMMd.    lWMMMMMMWKKM",
    "MMMMW0:      ;KMMMMMMMWo     ,KMMMMMM0;cM",
    "MMMNx.       lWMMMMMMMWo      :ONWWXO;.dM",
    "MMWd.       .OMMMMMMMMMk.      .',,.  cXM",
    "MMNl       .dWMMMMMMMMMNo.          .cXMM",
    "MMMK:.    'xNMMMMMMMMMMMWO:.      .:kNMMM",
    "MMMMNkc;:dKWMMMMMMMMMMMMMMN0dc;;cd0WMMMMM",
)


def print_pi_banner(delay: float = 0.05) -> None:
    """Print the banner line by line, `delay` seconds apart."""
    for line in PI_BANNER:
        print(line)
        sleep(delay)
    print("\n")


# --------------------------------------------------------------------------
# 1. Strips under the quarter circle
# --------------------------------------------------------------------------


def strip_bounds(n: int) -> tuple[float, float]:
    """Lower and upper bound for pi from n strips of width 1/n.

    The quarter circle y = sqrt(1 - x^2) is decreasing, so strips whose height
    is taken at the right edge undershoot the area and strips taken at the left
    edge overshoot it.  Multiplying by 4 gives bounds for pi; the gap is 4/n.
    """
    heights = sum(sqrt(1 - (k / n) ** 2) for k in range(1, n + 1))  # right edges
    lower = 4 * heights / n
    upper = 4 * (heights + 1) / n  # left edges: add the height 1 at x=0, drop x=1
    return lower, upper


def strip_estimate(n: int) -> float:
    """Average of the two bounds (this is the trapezoid rule)."""
    lower, upper = strip_bounds(n)
    return (lower + upper) / 2


# --------------------------------------------------------------------------
# 2. Viete's product:  2/pi = prod_k  sqrt(2 + sqrt(2 + ...)) / 2
# --------------------------------------------------------------------------


def viete(n: int, digits: int = 50) -> decimal.Decimal:
    """Approximate pi with the first n factors of Viete's product."""
    with decimal.localcontext() as ctx:
        ctx.prec = digits + 10
        nested = decimal.Decimal(0)  # sqrt(2 + sqrt(2 + ...)), k levels
        product = decimal.Decimal(1)
        for _ in range(n):
            nested = (2 + nested).sqrt()
            product *= nested / 2
        return 2 / product


def reference_pi(digits: int = 50) -> decimal.Decimal:
    """pi from Machin's formula: 16*atan(1/5) - 4*atan(1/239)."""
    with decimal.localcontext() as ctx:
        ctx.prec = digits + 10

        def arctan_inv(x: int) -> decimal.Decimal:
            term = total = decimal.Decimal(1) / x
            x2, k, sign = x * x, 1, 1
            while abs(term) > decimal.Decimal(10) ** -(digits + 5):
                term /= x2
                k += 2
                sign = -sign
                total += sign * term / k
            return total

        return 16 * arctan_inv(5) - 4 * arctan_inv(239)


def correct_decimals(value, digits: int = 50) -> int:
    """How many decimal places of `value` agree with pi."""
    a, b = str(value), str(reference_pi(digits))
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]:
        i += 1
    return max(i - 2, 0)  # skip the leading "3."


# --------------------------------------------------------------------------
# 3. Monte Carlo
# --------------------------------------------------------------------------


def monte_carlo(darts: int) -> float:
    """Share of random points in the unit square that land inside the circle, times 4."""
    inside = sum(
        1 for _ in range(darts) if random.random() ** 2 + random.random() ** 2 < 1
    )
    return 4 * inside / darts


if __name__ == "__main__":
    print_pi_banner()
    random.seed(0)
    print(
        f"{'n':>9} | {'strips (lower .. upper)':^30} | {'Viete':^12} | {'Monte Carlo'}"
    )
    for n in (10, 100, 1_000, 10_000):
        lo, hi = strip_bounds(n)
        v = viete(min(n, 30))
        print(
            f"{n:>9} | {lo:.6f} .. {hi:.6f}  | {float(v):.8f} | {monte_carlo(n * 10):.4f}"
        )
    print("\nViete: correct decimals after k factors")
    for k in (5, 10, 20, 30):
        print(f"  k={k:<3} {correct_decimals(viete(k))}")
