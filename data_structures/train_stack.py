"""A train as a stack: wagons are coupled and uncoupled at the front (LIFO).

The stack is a singly linked list.  Each wagon type knows how to draw itself,
so printing a train is just asking every wagon to describe() itself.

    train = Train()
    train.push(TankWagon(mass=10, volume=15000))
    train.push(PassengerCar(mass=30, seats=120))
    train.show()                # front wagon first
    train.pop()                 # uncouple the front wagon
    len(train), train.total_mass(), train.length_m()

Run the file for a small example.
"""
from __future__ import annotations

from typing import Iterator

WAGON_LENGTH_M = 14  # every wagon is 14 m long


class Wagon:
    """Base class: every wagon has a mass and knows how to draw itself."""

    roof = ""
    name = "Wagon"

    def __init__(self, mass: int):
        self.mass = mass

    def details(self) -> list[str]:
        return [f"Mass = {self.mass}"]

    def describe(self) -> str:
        lines = [self.roof, "|= O   O =|", f"{self.name}===============", *self.details(),
                 "tschu tschuuuuu!=========="]
        return "\n".join(lines)


class TankWagon(Wagon):
    roof = " (|||||||) "
    name = "Tank wagon"

    def __init__(self, mass: int, volume: int):
        super().__init__(mass)
        self.volume = volume

    def details(self) -> list[str]:
        return [*super().details(), f"Volume = {self.volume}"]


class FlatWagon(Wagon):
    roof = " [-|-|-|-] "
    name = "Flat wagon"

    def __init__(self, mass: int, max_mass: int, max_load_height: int):
        super().__init__(mass)
        self.max_mass = max_mass
        self.max_load_height = max_load_height

    def details(self) -> list[str]:
        return [*super().details(), f"Max mass = {self.max_mass}",
                f"Max load height = {self.max_load_height}"]


class PassengerCar(Wagon):
    roof = " [o|o|0|o] "
    name = "Passenger car"

    def __init__(self, mass: int, seats: int):
        super().__init__(mass)
        self.seats = seats

    def details(self) -> list[str]:
        return [*super().details(), f"Seats = {self.seats}"]


class _Link:
    def __init__(self, wagon: Wagon, next: "_Link | None"):
        self.wagon = wagon
        self.next = next


class Train:
    """A stack of wagons; the most recently coupled wagon is at the front."""

    def __init__(self) -> None:
        self._front: _Link | None = None
        self._count = 0

    def push(self, wagon: Wagon) -> None:
        self._front = _Link(wagon, self._front)
        self._count += 1

    def pop(self) -> Wagon | None:
        """Uncouple and return the front wagon, or None if the train is empty."""
        if self._front is None:
            return None
        link = self._front
        self._front = link.next
        self._count -= 1
        return link.wagon

    def peek(self) -> Wagon | None:
        return self._front.wagon if self._front else None

    def __iter__(self) -> Iterator[Wagon]:
        link = self._front
        while link:
            yield link.wagon
            link = link.next

    def __len__(self) -> int:
        return self._count

    def is_empty(self) -> bool:
        return self._count == 0

    def total_mass(self) -> int:
        return sum(wagon.mass for wagon in self)

    def length_m(self) -> int:
        return len(self) * WAGON_LENGTH_M

    def show(self) -> None:
        for wagon in self:
            print(wagon.describe())


if __name__ == "__main__":
    train = Train()
    print("empty:", train.is_empty())
    train.push(TankWagon(mass=10, volume=15000))
    train.push(FlatWagon(mass=20, max_mass=140, max_load_height=130))
    train.push(PassengerCar(mass=30, seats=120))
    print(f"{len(train)} wagons, {train.length_m()} m, {train.total_mass()} t\n")
    train.show()

    print("\nUncoupling the front wagon...\n")
    train.pop()
    train.show()
    print(f"\n{len(train)} wagons, {train.length_m()} m, {train.total_mass()} t")
