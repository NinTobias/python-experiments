"""How slow is naive recursive Fibonacci - and what does caching change?

    fibonacci(n)         textbook recursion, exponential time
    fibonacci_cached(n)  same recursion with functools.lru_cache, linear time
    plot_runtimes(k)     time both for n = 0 .. k-1 and plot the result
    fibonacci_spiral_length(q)  arc length of a Fibonacci spiral after q quarter turns

fibonacci_naive_runtime.png is a real measurement of the naive version up to
n = 49 (the last value took about an hour).
"""
from __future__ import annotations

import math
import time
from functools import lru_cache


def fibonacci(n: int) -> int:
    """Naive recursion: F(0) = 0, F(1) = 1."""
    if n < 2:
        return n
    return fibonacci(n - 2) + fibonacci(n - 1)


@lru_cache(maxsize=None)
def fibonacci_cached(n: int) -> int:
    if n < 2:
        return n
    return fibonacci_cached(n - 1) + fibonacci_cached(n - 2)


def fibonacci_spiral_length(quarter_turns: int) -> float:
    """Length of a spiral of quarter circles with radii F(1), F(2), ..., F(q)."""
    return sum(0.5 * math.pi * fibonacci_cached(i) for i in range(1, quarter_turns + 1))


def time_call(f, n: int) -> float:
    start = time.perf_counter()
    f(n)
    return time.perf_counter() - start


def plot_runtimes(k: int = 30, save_path: str | None = None, show: bool = True) -> None:
    import matplotlib.pyplot as plt

    ns = list(range(k))
    naive = [time_call(fibonacci, n) for n in ns]
    fibonacci_cached.cache_clear()
    cached = [time_call(fibonacci_cached, n) for n in ns]

    ratios = [b / a for a, b in zip(naive, naive[1:]) if a > 0]
    if ratios:
        print(f"Naive version: each step takes on average {sum(ratios) / len(ratios):.2f}x longer")
    print(f"Total time  naive: {sum(naive):.3f}s   cached: {sum(cached):.6f}s")

    plt.plot(ns, naive, "o-", label="naive recursion")
    plt.plot(ns, cached, "s-", label="with lru_cache")
    plt.yscale("log")
    plt.xlabel("n")
    plt.ylabel("time in seconds (log scale)")
    plt.grid(visible=True, which="major", color="#666666", linestyle="-")
    plt.legend()
    if save_path:
        plt.savefig(save_path, dpi=150)
    if show:
        plt.show()


if __name__ == "__main__":
    plot_runtimes(30)
