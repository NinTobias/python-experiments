"""Spiral patterns from repeatedly nudging a polygon's corners by a unit vector.

Start with a polygon.  Every new point is an old corner moved by the unit
vector of the side that was added before it:

    1. take the previous side vector u(n-1) and shrink it to length 1  ->  e(n)
    2. new point  p(n) = p(n - c) + e(n)       (c = number of corners)
    3. new side   u(n) = p(n - c + 1) - p(n)

Joining all points in order gives a spiral of nested lines that slowly
collapses onto a curve.  With many steps the lines get so dense that the shape
looks filled in - around k = 40 is nicest for a triangle.

History: the first versions computed every new point from angles (atan2).
That needed sign fixes, only worked for triangles and broke after about 50
steps.  Describing each step with side vectors instead works for any polygon
and any number of steps.  polygon_spiral_example.png comes from the angle-based
version (a triangle, 60 steps).

    python polygon_spiral.py                  # triangle, k = 40
    python polygon_spiral.py star -k 80
    python polygon_spiral.py pentagon --save pentagon.png
"""
from __future__ import annotations

import argparse

import matplotlib.pyplot as plt
import numpy as np

PRESETS = {
    "triangle": [[-1, 0], [1, 0], [0, 1]],
    "pentagon": [[0, 0], [4, 0], [5.2360, 3.80422], [2, 6.1553], [-1.23606, 3.80422]],
    "dodecagon": [
        [0, 0], [1, -0.267949], [2, 0], [2.732050, 0.732052], [3, 1.73205],
        [2.732050, 2.732050], [2, 3.46410], [1, 3.73205], [0, 3.464101],
        [-0.732050, 2.732050], [-1, 1.732050], [-0.732050, 0.732050],
    ],
    "star": [
        [0, 0], [1, 0.726542], [2, 0], [1.618033, 1.1755705], [2.618033, 1.902113],
        [1.381966, 1.902113], [1, 3.077683], [0.6180339, 1.902113],
        [-0.618033, 1.902113], [0.381966, 1.17557],
    ],
}

DARK = {"line": "#04B404", "background": "#303030"}


def polygon_spiral(k: int, base=PRESETS["triangle"]) -> np.ndarray:
    """Corners of the base polygon followed by k new points, as an (n, 2) array."""
    points = [np.array(p, dtype=float) for p in base]
    c = len(points)
    sides = [points[(i + 1) % c] - points[i] for i in range(c)]  # u0 .. u(c-1), closing the polygon

    for n in range(c, k + c):
        unit = sides[n - 1] / np.linalg.norm(sides[n - 1])
        points.append(points[n - c] + unit)
        sides.append(points[n - c + 1] - points[n])
    return np.array(points)


def plot_polygon_spiral(k: int = 40, base="triangle", theme: dict | None = DARK,
                        save_path: str | None = None, show: bool = True):
    """Plot the spiral.  `base` is a preset name or a list of [x, y] corners."""
    corners = PRESETS[base] if isinstance(base, str) else base
    points = polygon_spiral(k, corners)

    fig, ax = plt.subplots(figsize=(6, 6))
    ax.plot(points[:, 0], points[:, 1], color=theme["line"] if theme else None, linewidth=1)
    ax.set_aspect("equal")
    ax.axis("off")
    if theme:
        fig.patch.set_facecolor(theme["background"])
    if save_path:
        fig.savefig(save_path, dpi=150, facecolor=fig.get_facecolor())
    if show:
        plt.show()
    return fig, ax


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("preset", nargs="?", default="triangle", choices=PRESETS)
    parser.add_argument("-k", type=int, default=40, help="number of new points (default 40)")
    parser.add_argument("--save", metavar="FILE", help="save the picture instead of only showing it")
    args = parser.parse_args()
    plot_polygon_spiral(args.k, args.preset, save_path=args.save)
