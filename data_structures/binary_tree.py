"""A binary tree with the three classic depth-first traversals plus level order.

    BinaryTree(root_node)
        .preorder()     node, left, right
        .inorder()      left, node, right
        .postorder()    left, right, node
        .level_order()  level by level, top to bottom
        len(tree)       number of nodes
        .height()       number of levels (an empty tree has height 0)

Every traversal is a generator, so you can loop over it or wrap it in list().
The example tree is a small network of locations, each with a value:

                         Coburg
                       /        \\
                 München        Stuttgart
                /       \\       /
          Garmisch     Wien   Brüssel
                          \\
                           Graz

Run the file to print the traversals of this tree.
"""
from __future__ import annotations

from collections import deque
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any


@dataclass
class Site:
    """The data stored in the example tree."""
    location: str
    value: float

    def __str__(self) -> str:
        return f"{self.location} ({self.value})"


class Node:
    def __init__(self, data: Any, left: Node | None = None, right: Node | None = None):
        self.data = data
        self.left = left
        self.right = right


def _preorder(node: Node | None) -> Iterator[Any]:
    if node:
        yield node.data
        yield from _preorder(node.left)
        yield from _preorder(node.right)


def _inorder(node: Node | None) -> Iterator[Any]:
    if node:
        yield from _inorder(node.left)
        yield node.data
        yield from _inorder(node.right)


def _postorder(node: Node | None) -> Iterator[Any]:
    if node:
        yield from _postorder(node.left)
        yield from _postorder(node.right)
        yield node.data


def _height(node: Node | None) -> int:
    return 0 if node is None else 1 + max(_height(node.left), _height(node.right))


class BinaryTree:
    def __init__(self, root: Node | None = None):
        self.root = root

    def preorder(self) -> Iterator[Any]:
        return _preorder(self.root)

    def inorder(self) -> Iterator[Any]:
        return _inorder(self.root)

    def postorder(self) -> Iterator[Any]:
        return _postorder(self.root)

    def level_order(self) -> Iterator[Any]:
        queue = deque([self.root] if self.root else [])
        while queue:
            node = queue.popleft()
            yield node.data
            queue.extend(child for child in (node.left, node.right) if child)

    def __len__(self) -> int:
        return sum(1 for _ in self.preorder())

    def height(self) -> int:
        return _height(self.root)


def example_tree() -> BinaryTree:
    graz = Node(Site("Graz", 0.0013))
    wien = Node(Site("Wien", 0.0043), None, graz)
    garmisch = Node(Site("Garmisch", 0.0033))
    muenchen = Node(Site("München", 0.006), garmisch, wien)
    bruessel = Node(Site("Brüssel", 0.002))
    stuttgart = Node(Site("Stuttgart", 0.0018), bruessel, None)
    return BinaryTree(Node(Site("Coburg", 0.01), muenchen, stuttgart))


if __name__ == "__main__":
    tree = example_tree()
    print(f"{len(tree)} nodes, {tree.height()} levels\n")
    for name in ("preorder", "inorder", "postorder", "level_order"):
        print(f"{name + ':':<13}", ", ".join(site.location for site in getattr(tree, name)()))
