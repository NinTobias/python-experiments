"""Shared geometry for the snooker "D" coverage project.

The D is a semicircle (radius 292.1 mm) whose flat side is the baulk line.  We
look at the "shadow" of every ball: a disk of twice the ball radius around its
centre.  A cue ball whose centre lies inside a shadow would overlap that ball,
so if the shadows of all balls cover the whole D, there is no legal spot left
to place the cue ball.

Coordinates are in millimetres with the origin at the middle of the baulk
line: x runs along it, y points up the table.

    python geometry.py layouts/some_layout.npy      # validate and describe layouts
"""
from __future__ import annotations

import glob
import os
import re
import sys
import time

import numpy as np
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

SEMICIRCLE_RADIUS = 292.1
BALL_TOLERANCE = 0.025
BALL_RADIUS = 26.25 + BALL_TOLERANCE
SHADOW_SCALE = 2
SHADOW_RADIUS = SHADOW_SCALE * BALL_RADIUS
DEFAULT_BALLS = 21  # 15 reds + 6 colours: the cue ball is in hand, so it is not on the table
ARC_RESOLUTION = 256
BUFFER_RESOLUTION = 24

# Approximate official table dimensions (mm), in the coordinates above:
# the playing surface is about 1778 mm wide, the baulk line is about 737 mm
# from the baulk cushion and the table is about 3569 mm long.
TABLE_HALF_WIDTH = 889.0
TABLE_BEHIND_BAULK = 737.0
TABLE_BEYOND_BAULK = 3569.0 - 737.0

REGIONS = ("d", "table")  # where ball centres may be: fully inside the D, or anywhere on the table

HERE = os.path.dirname(os.path.abspath(__file__))
LAYOUT_DIR = os.path.join(HERE, "layouts")


# ----------------------------------------------------------------------------
# The D and the balls
# ----------------------------------------------------------------------------

def make_semicircle(radius: float = SEMICIRCLE_RADIUS, n_arc_points: int = ARC_RESOLUTION) -> Polygon:
    """The D as a shapely polygon, flat side on the x-axis."""
    theta = np.linspace(0, np.pi, n_arc_points)
    arc = [(radius * np.cos(t), radius * np.sin(t)) for t in theta]
    return Polygon([(radius, 0)] + arc + [(-radius, 0)])


SEMICIRCLE = make_semicircle()
SEMICIRCLE_AREA = SEMICIRCLE.area


def ball_polygon(x: float, y: float, resolution: int = BUFFER_RESOLUTION) -> Polygon:
    return Point(x, y).buffer(BALL_RADIUS, resolution=resolution)


def shadow_polygon(x: float, y: float, resolution: int = BUFFER_RESOLUTION) -> Polygon:
    return Point(x, y).buffer(SHADOW_RADIUS, resolution=resolution)


# ----------------------------------------------------------------------------
# Coverage
# ----------------------------------------------------------------------------

def coverage_union(positions):
    """(union of all shadows, percentage of the D that they cover)."""
    union = unary_union([shadow_polygon(x, y) for x, y in positions])
    covered = union.intersection(SEMICIRCLE).area
    return union, 100.0 * covered / SEMICIRCLE_AREA


def coverage_percent(positions) -> float:
    return coverage_union(positions)[1]


# ----------------------------------------------------------------------------
# Constraints (all penalties are 0 for a legal layout)
# ----------------------------------------------------------------------------

def overlap_penalty(positions) -> float:
    """Sum of squared overlaps between balls (balls must be at least 2r apart)."""
    p = np.asarray(positions, dtype=float)
    if len(p) < 2:
        return 0.0
    diff = p[:, None, :] - p[None, :, :]
    dist = np.hypot(diff[..., 0], diff[..., 1])
    gap = 2 * BALL_RADIUS - dist[np.triu_indices(len(p), 1)]
    return float(np.sum(np.maximum(gap, 0.0) ** 2))


def region_penalty(positions, region: str = "d") -> float:
    """How far balls stick out of the allowed region (squared).

    region "d":     every ball lies completely inside the D
    region "table": every ball lies on the table (it may leave the D)
    """
    p = np.asarray(positions, dtype=float)
    x, y, r = p[:, 0], p[:, 1], BALL_RADIUS
    if region == "d":
        too_low = np.maximum(0.0, r - y)
        too_far = np.maximum(0.0, np.hypot(x, y) - (SEMICIRCLE_RADIUS - r))
        return float(np.sum(too_low**2 + too_far**2))
    if region == "table":
        side = np.maximum(0.0, np.abs(x) - (TABLE_HALF_WIDTH - r))
        below = np.maximum(0.0, -(TABLE_BEHIND_BAULK - r) - y)
        above = np.maximum(0.0, y - (TABLE_BEYOND_BAULK - r))
        return float(np.sum(side**2 + below**2 + above**2))
    raise ValueError(f"region must be one of {REGIONS}, not {region!r}")


# ----------------------------------------------------------------------------
# Random legal layouts
# ----------------------------------------------------------------------------

def random_point_in_d(rng, radius: float = BALL_RADIUS):
    """A centre such that a ball of this radius lies completely inside the D."""
    max_r = SEMICIRCLE_RADIUS - radius
    while True:
        theta = rng.uniform(0, np.pi)
        r = max_r * np.sqrt(rng.uniform())
        x, y = r * np.cos(theta), r * np.sin(theta)
        if y >= radius:
            return x, y


def random_layout(n: int, region: str = "d", rng=None) -> np.ndarray:
    """n non-overlapping balls placed at random in the allowed region."""
    rng = np.random.default_rng() if rng is None else rng
    reach = SEMICIRCLE_RADIUS + SHADOW_RADIUS  # for "table": a disc around the D
    positions, attempts = [], 0
    while len(positions) < n:
        attempts += 1
        if attempts > 50000:
            raise RuntimeError("could not generate a legal layout")
        if region == "d":
            candidate = np.array(random_point_in_d(rng))
        else:
            angle, radius = rng.uniform(0, 2 * np.pi), reach * np.sqrt(rng.uniform())
            candidate = np.array([radius * np.cos(angle), radius * np.sin(angle)])
            if region_penalty([candidate], "table") > 0:
                continue
        if all(np.hypot(*(candidate - other)) >= 2 * BALL_RADIUS for other in positions):
            positions.append(candidate)
    return np.array(positions)


# ----------------------------------------------------------------------------
# Layout files
# ----------------------------------------------------------------------------

def save_layout(filename: str, positions) -> None:
    """Save a layout; retries on permission errors (a synced folder such as OneDrive can lock files)."""
    for _ in range(10):
        try:
            np.save(filename, positions)
            return
        except PermissionError:
            time.sleep(0.2)
    raise PermissionError(f"could not save {filename}")


def load_layout(filename: str, n: int | None = None) -> np.ndarray:
    """Load a layout; if n is given, it must contain exactly n balls."""
    positions = np.load(filename)
    if positions.ndim != 2 or positions.shape[1] != 2 or (n is not None and len(positions) != n):
        expected = f"({n}, 2)" if n is not None else "(n, 2)"
        raise ValueError(f"expected an array of shape {expected}, got {positions.shape}")
    return positions


def curated_layouts(n: int) -> list[tuple[float, str]]:
    """Bundled layouts for n balls as (coverage, path), best first.

    The coverage is read from the end of the file name, e.g. table_21_balls_99.7232.npy.
    """
    found = []
    for path in glob.glob(os.path.join(LAYOUT_DIR, f"*_{n}_balls_*.npy")):
        match = re.search(r"_(\d+\.\d+)\.npy$", path)
        if match and not os.path.basename(path).startswith("auto_"):
            found.append((float(match.group(1)), path))
    return sorted(found, reverse=True)


def describe_layout(positions) -> dict:
    """Validation facts about a layout."""
    p = np.asarray(positions, dtype=float)
    union, coverage = coverage_union(p)
    uncovered = SEMICIRCLE.difference(union)
    pieces = [] if uncovered.is_empty else ([uncovered] if uncovered.geom_type == "Polygon" else list(uncovered.geoms))
    diff = p[:, None, :] - p[None, :, :]
    dist = np.hypot(diff[..., 0], diff[..., 1])[np.triu_indices(len(p), 1)]
    return {
        "balls": len(p),
        "coverage": coverage,
        "uncovered_area": SEMICIRCLE_AREA * (1 - coverage / 100),
        "uncovered_pieces": len([q for q in pieces if q.area > 1e-9]),
        "min_distance": float(dist.min()) if len(dist) else float("inf"),
        "overlapping_pairs": int(np.sum(dist < 2 * BALL_RADIUS - 1e-9)),
        "balls_outside_d": int(sum(region_penalty([c], "d") > 1e-9 for c in p)),
        "balls_off_table": int(sum(region_penalty([c], "table") > 1e-9 for c in p)),
    }


def print_report(path: str) -> None:
    info = describe_layout(load_layout(path))
    print(f"{os.path.basename(path)}")
    print(f"  balls: {info['balls']}   coverage of the D: {info['coverage']:.6f}%   "
          f"uncovered: {info['uncovered_area']:.2f} mm² in {info['uncovered_pieces']} piece(s)")
    print(f"  closest pair of centres: {info['min_distance']:.2f} mm (balls touch at {2 * BALL_RADIUS:.2f})   "
          f"overlapping pairs: {info['overlapping_pairs']}")
    print(f"  balls not fully inside the D: {info['balls_outside_d']}   balls off the table: {info['balls_off_table']}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for pattern in sys.argv[1:]:
        for file in glob.glob(pattern) or [pattern]:  # expand wildcards ourselves (PowerShell does not)
            print_report(file)
