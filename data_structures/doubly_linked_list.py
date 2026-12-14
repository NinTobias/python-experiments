"""A doubly linked list with indexing from whichever end is closer.

    add_first / add_last / remove_first / remove_last
    first / last / len() / iteration / list[i]  (negative indices work too)
    steps_to(i)   how many links list[i] has to follow

Because the list knows its length, list[i] walks from the head for the first
half and from the tail for the second half, so it never takes more than n/2 steps.

Run the file for the timing experiment (5000 elements, indices near the middle
are the slowest).
"""
from __future__ import annotations

import timeit
from typing import Any, Iterator


class Node:
    def __init__(self, element: Any = None, prev: "Node | None" = None, next: "Node | None" = None):
        self.element = element
        self.prev = prev
        self.next = next


class DoublyLinkedList:
    def __init__(self) -> None:
        # Two empty sentinel nodes, so inserting and removing never needs special cases.
        self.head = Node()
        self.tail = Node()
        self.head.next = self.tail
        self.tail.prev = self.head
        self._length = 0

    def __len__(self) -> int:
        return self._length

    def __iter__(self) -> Iterator[Any]:
        node = self.head.next
        while node is not self.tail:
            yield node.element
            node = node.next

    def __repr__(self) -> str:
        return f"DoublyLinkedList({list(self)})"

    # -- inserting and removing -------------------------------------------

    def add_first(self, element: Any) -> "DoublyLinkedList":
        node = Node(element, self.head, self.head.next)
        self.head.next.prev = node
        self.head.next = node
        self._length += 1
        return self

    def add_last(self, element: Any) -> "DoublyLinkedList":
        node = Node(element, self.tail.prev, self.tail)
        self.tail.prev.next = node
        self.tail.prev = node
        self._length += 1
        return self

    def remove_first(self) -> Any:
        if not self._length:
            raise IndexError("remove_first from an empty list")
        node = self.head.next
        self.head.next = node.next
        node.next.prev = self.head
        self._length -= 1
        return node.element

    def remove_last(self) -> Any:
        if not self._length:
            raise IndexError("remove_last from an empty list")
        node = self.tail.prev
        self.tail.prev = node.prev
        node.prev.next = self.tail
        self._length -= 1
        return node.element

    # -- reading -----------------------------------------------------------

    @property
    def first(self) -> Any:
        if not self._length:
            raise IndexError("the list is empty")
        return self.head.next.element

    @property
    def last(self) -> Any:
        if not self._length:
            raise IndexError("the list is empty")
        return self.tail.prev.element

    def _normalize(self, index: int) -> int:
        if not -self._length <= index < self._length:
            raise IndexError("list index out of range")
        return index + self._length if index < 0 else index

    def _find(self, index: int) -> tuple[Node, int]:
        """Return (node, steps taken) for a normalized index."""
        if index <= self._length // 2:
            node, steps = self.head.next, 0
            while steps < index:
                node, steps = node.next, steps + 1
        else:
            node, steps = self.tail.prev, 0
            for _ in range(self._length - 1 - index):
                node, steps = node.prev, steps + 1
        return node, steps

    def __getitem__(self, index: int) -> Any:
        return self._find(self._normalize(index))[0].element

    def steps_to(self, index: int) -> int:
        """Number of links followed to reach list[index]."""
        return self._find(self._normalize(index))[1]


if __name__ == "__main__":
    animals = DoublyLinkedList()
    for animal in ("dog", "cat", "mouse", "horse", "donkey"):
        animals.add_first(animal)
    animals.add_last("ant")
    print(animals, "| first:", animals.first, "| last:", animals.last, "| animals[4]:", animals[4])

    big = DoublyLinkedList()
    for _ in range(5000):
        big.add_first(1)

    print(f"\n{'index':>6} | {'steps':>5} | time")
    for index in (7, -355, 1869, 2501, -2501, 3600, -4000, 4999):
        seconds = timeit.timeit(lambda: big[index], number=1000) / 1000
        print(f"{index:>6} | {big.steps_to(index):>5} | {seconds * 1e6:.1f} us")
