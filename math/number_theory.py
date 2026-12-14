"""Small number-theory experiments.

    sieve(n)                              primes up to n
    triangular_numbers(n)                 first n triangular numbers
    triangular_multiples(n, b)            ... of those, the ones divisible by b
    pentagonal(n) / pentagonal_recursive  1, 5, 12, 22, ...
    pascals_triangle(rows)
    largest_divisor_not_divisible_by(n, p)

Run the file for a few examples.
"""
from __future__ import annotations

from math import comb, isqrt


def sieve(n: int) -> list[int]:
    """Sieve of Eratosthenes: crossing out starts at i*i and stops at sqrt(n)."""
    if n < 2:
        return []
    is_prime = bytearray([1]) * (n + 1)
    is_prime[0] = is_prime[1] = 0
    for i in range(2, isqrt(n) + 1):
        if is_prime[i]:
            is_prime[i * i::i] = bytes(len(range(i * i, n + 1, i)))
    return [i for i, flag in enumerate(is_prime) if flag]


def triangular_numbers(n: int) -> list[int]:
    return [i * (i + 1) // 2 for i in range(1, n + 1)]


def triangular_multiples(n: int, b: int) -> list[int]:
    """Those of the first n triangular numbers that are divisible by b."""
    return [t for t in triangular_numbers(n) if t % b == 0]


def plot_triangular_multiples(n: int, bases) -> None:
    """One curve per base: the k-th triangular multiple of b against k."""
    import matplotlib.pyplot as plt

    for b in bases:
        values = triangular_multiples(n, b)
        plt.plot(range(1, len(values) + 1), values, label=f"base {b}")
    plt.xlabel("k-th triangular number divisible by b")
    plt.ylabel("value")
    plt.grid(True)
    plt.legend()
    plt.show()


def pentagonal(n: int) -> int:
    """P(n) = (3n^2 + 5n + 2) / 2  ->  1, 5, 12, 22, 35, ..."""
    return (3 * n * n + 5 * n + 2) // 2


def pentagonal_recursive(n: int) -> int:
    """Same sequence via P(n) = P(n-1) + 3n + 1, P(0) = 1."""
    return 1 if n <= 0 else pentagonal_recursive(n - 1) + 3 * n + 1


def pascals_triangle(rows: int) -> list[list[int]]:
    return [[comb(i, j) for j in range(i + 1)] for i in range(rows)]


def divisors(n: int) -> list[int]:
    small = [d for d in range(1, isqrt(n) + 1) if n % d == 0]
    return sorted(set(small + [n // d for d in small]))


def to_base(n: int, base: int) -> str:
    digits = ""
    while n:
        n, r = divmod(n, base)
        digits = "0123456789abcdefghijklmnopqrstuvwxyz"[r] + digits
    return digits or "0"


def largest_divisor_not_divisible_by(n: int, p: int) -> int:
    """Largest divisor of n that p does not divide (1 always qualifies)."""
    return max(d for d in divisors(n) if d % p != 0)


if __name__ == "__main__":
    primes = sieve(1_000_000)
    print(f"{len(primes)} primes below 1,000,000, the last is {primes[-1]}")
    print("triangular numbers divisible by 10:", triangular_multiples(40, 10))
    print("pentagonal:", [pentagonal(i) for i in range(8)],
          "| recursive agrees:", all(pentagonal(i) == pentagonal_recursive(i) for i in range(30)))
    for row in pascals_triangle(6):
        print(" ".join(map(str, row)).center(20))

    print("\nn | a(n) = largest divisor not divisible by 3 | n in base 3 | #ones | running sum")
    total = 0
    for n in range(1, 21):
        a = largest_divisor_not_divisible_by(n, 3)
        total += a
        base3 = to_base(n, 3)
        print(f"{n:>2} | {a:>3} | {base3:>5} | {base3.count('1')} | {total}")
