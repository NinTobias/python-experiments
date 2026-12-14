"""Brute-force solutions to three maths-contest problems.

    digit_swap_numbers()      3-digit numbers that pass a chain of divisibility tests
    letter_assignments()      assignments of 1..6 to M, A, H, E, K, I making a quotient whole
    digit_transform_sequence  repeatedly cut off the last digit and add 4x it

Run the file to print all three.
"""
from __future__ import annotations

from itertools import permutations


def swap_digits(number: int, i: int, j: int) -> int:
    """Swap the digits at positions i and j of a 3-digit number (0 = leftmost)."""
    digits = list(f"{number:03d}")
    digits[i], digits[j] = digits[j], digits[i]
    return int("".join(digits))


def passes_chain(number: int) -> bool:
    """number divisible by 3; after swapping digits 0,1 by 4; after swapping 1,2 by 5."""
    if number % 3:
        return False
    second = swap_digits(number, 0, 1)
    if second % 4:
        return False
    third = swap_digits(second, 1, 2)
    return third % 5 == 0


def digit_swap_numbers() -> list[int]:
    return [n for n in range(100, 1000) if passes_chain(n)]


def letter_assignments() -> list[tuple[tuple[int, ...], int]]:
    """All (assignment, quotient) with  M^2 * A^2 * H * E / (K * I)  a whole number.

    An assignment is a permutation of 1..6 for the letters (M, A, H, E, K, I).
    Results are sorted by quotient, smallest first.
    """
    found = []
    for m, a, h, e, k, i in permutations(range(1, 7)):
        numerator = m**2 * a**2 * h * e
        if numerator % (k * i) == 0:
            found.append(((m, a, h, e, k, i), numerator // (k * i)))
    return sorted(found, key=lambda item: item[1])


def digit_transform_sequence(n: int, steps: int) -> list[int]:
    """Cut off the last digit and add four times it, `steps` times.

    The map  10a + b -> a + 4b  keeps divisibility by 13 (the difference
    4*(10a + b) - (a + 4b) is 39a), so the sequence is a divisibility test.
    """
    sequence = []
    for _ in range(steps):
        n = n // 10 + 4 * (n % 10)
        sequence.append(n)
    return sequence


if __name__ == "__main__":
    print("digit swap numbers:", digit_swap_numbers())
    print("\nletter assignments (M, A, H, E, K, I) -> quotient:")
    for assignment, quotient in letter_assignments()[:5]:
        print(" ", assignment, quotient)
    print("\ndigit transform of 1001:", digit_transform_sequence(1001, 10))
