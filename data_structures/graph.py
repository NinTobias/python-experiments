"""A weighted, directed graph stored as an adjacency matrix.

Includes a worked example: the journey of Odysseus from Troy to Ithaca.

    python graph.py
"""
from __future__ import annotations

NO_EDGE = -1


class Graph:
    def __init__(self, capacity: int):
        self.capacity = capacity
        self.nodes: list[str] = []
        self.matrix = [[NO_EDGE] * capacity for _ in range(capacity)]

    def add_node(self, name: str) -> int:
        """Add a node and return its index."""
        if len(self.nodes) >= self.capacity:
            raise ValueError("the graph is full")
        self.nodes.append(name)
        return len(self.nodes) - 1

    def set_edge(self, source: int, target: int, weight: int) -> None:
        if not (0 <= source < len(self.nodes) and 0 <= target < len(self.nodes)):
            raise IndexError("both nodes must exist")
        self.matrix[source][target] = weight

    def total_weight(self) -> int:
        """Sum of all edge weights."""
        return sum(w for row in self.matrix for w in row if w != NO_EDGE)

    def edges(self) -> list[tuple[str, str, int]]:
        return [
            (self.nodes[i], self.nodes[j], w)
            for i, row in enumerate(self.matrix)
            for j, w in enumerate(row)
            if w != NO_EDGE
        ]


def odyssey() -> Graph:
    places = ["Troia", "Ismaros", "Lotus Eaters", "Cyclops", "Aeolia", "Telepylos",
              "Mt.Circeo", "Hades", "Mt.Cicero", "Whirlpool", "Thrinacia", "Phaeacians", "Ithaca"]
    graph = Graph(len(places))
    for place in places:
        graph.add_node(place)
    for source, target, weight in [
        (0, 1, 150), (1, 2, 1850), (2, 3, 950), (3, 4, 150), (4, 5, 375), (5, 6, 675),
        (6, 7, 1200), (8, 9, 300), (9, 10, 50), (10, 11, 675), (7, 6, 1200), (6, 8, 400),
        (11, 12, 175),
    ]:
        graph.set_edge(source, target, weight)
    return graph


if __name__ == "__main__":
    graph = odyssey()
    for source, target, weight in graph.edges():
        print(f"{source:>13} -> {target:<13} {weight}")
    print("\nTotal distance:", graph.total_weight())
