"""Partition a list of 0s and 1s in place: all zeros first, then all ones.

This is the partition step of quicksort for two possible values (Lomuto style:
the last element of the range acts as the pivot).  Anything that is not 0 is
treated as a 1.

    data = [1, 0, 1, 1, 0]
    boundary = binary_partition(data)     # data is now [0, 0, 1, 1, 1], boundary == 2

The range is half-open, like in range(): binary_partition(a, left, right)
only touches a[left:right].  The return value is the index of the first 1
(or `right` if there is none).

Run the file for an example and a self-test.
"""
from __future__ import annotations

import random


def binary_partition(a: list, left: int = 0, right: int | None = None) -> int:
    """Move all zeros of a[left:right] to the front; return the index of the first 1."""
    if right is None:
        right = len(a)
    if right <= left:  # empty range: nothing to do
        return left

    i = left  # invariant: a[left:i] are all zeros, a[i:j] are all ones
    for j in range(left, right - 1):
        if a[j] == 0:
            a[i], a[j] = a[j], a[i]
            i += 1

    a[right - 1], a[i] = a[i], a[right - 1]  # the pivot (last element) goes to the boundary
    return i + 1 if a[i] == 0 else i


if __name__ == "__main__":
    data = [1, 0, 1, 1, 0, 0, 1, 0]
    print("before:", data)
    boundary = binary_partition(data)
    print("after: ", data, "| first 1 at index", boundary)

    random.seed(0)
    for _ in range(2000):
        a = [random.randint(0, 1) for _ in range(random.randint(0, 12))]
        left = random.randint(0, len(a))
        right = random.randint(left, len(a))
        before, part = a[:], a[left:right]
        boundary = binary_partition(a, left, right)
        assert a[left:right] == sorted(part), (before, left, right, a)   # partitioned
        assert a[:left] == before[:left] and a[right:] == before[right:]  # outside untouched
        assert all(x == 0 for x in a[left:boundary]) and all(x != 0 for x in a[boundary:right])
    print("self-test passed (2000 random ranges, including empty ones)")
