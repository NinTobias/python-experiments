"""CMA-ES search for a ball layout whose shadows cover as much of the D as possible.

    python optimize.py                               # 21 balls, all inside the D, random start
    python optimize.py --region table                # balls may lie anywhere on the table
    python optimize.py --balls 22 --start layouts/d_22_balls_99.9665.npy --seconds 600

The legal layout with the highest coverage so far is saved to best_layout.npy.  Layouts above
SAVE_THRESHOLD % are also archived in layouts/ (as auto_<region>_<n>_balls_<coverage>.npy)
whenever they improve by SAVE_STEP.  Stop with Ctrl+C - the best layout is kept.

Besides the coverage, the objective has a small "fragmentation" term: near full
coverage it prefers one connected hole over many separate ones, because a
single hole is easier to close than a dust of tiny gaps.  --no-fragmentation
turns it off.
"""
from __future__ import annotations

import argparse
import os
import time

import cma
import numpy as np

from geometry import (
    DEFAULT_BALLS,
    HERE,
    LAYOUT_DIR,
    REGIONS,
    SEMICIRCLE,
    coverage_percent,
    coverage_union,
    describe_layout,
    load_layout,
    overlap_penalty,
    random_layout,
    region_penalty,
    save_layout,
)

OVERLAP_PENALTY = 1e6
POPULATION_SIZE = 64

BEST_LAYOUT = os.path.join(HERE, "best_layout.npy")
SAVE_THRESHOLD = 99.5
SAVE_STEP = 0.01

FRAGMENTATION_ACTIVATION_COVERAGE = 99.0  # %, the penalty is fully on from here
FRAGMENTATION_RAMP_WIDTH = 0.5            # %, coverage span over which it ramps up from 0
FRAGMENTATION_MAX_CONTRIBUTION = 0.5      # largest possible penalty, in coverage percentage points
FRAGMENTATION_SQUASH_K = 10.0             # half-saturation point, in "effective holes"


# ----------------------------------------------------------------------------
# Fragmentation penalty
# ----------------------------------------------------------------------------

def fragmentation_ramp(coverage: float) -> float:
    """0 below (activation - ramp width), 1 at the activation coverage, linear in between.

    A smooth ramp instead of an on/off switch: with a hard cliff the penalty added
    by crossing the threshold can outweigh the coverage gained by crossing it, and
    the search then happily stalls just below it.
    """
    low = FRAGMENTATION_ACTIVATION_COVERAGE - FRAGMENTATION_RAMP_WIDTH
    if coverage <= low:
        return 0.0
    if coverage >= FRAGMENTATION_ACTIVATION_COVERAGE:
        return 1.0
    return (coverage - low) / FRAGMENTATION_RAMP_WIDTH


def effective_holes(union, coverage: float) -> float:
    """Effective number of uncovered pieces: 1 / sum(share_i^2), the inverse Simpson index.

    Exactly 1 for a single hole of any shape, k for k equal holes, 0 if nothing is
    left uncovered.  A few specks next to one big hole count as barely more than 1.
    """
    if coverage <= FRAGMENTATION_ACTIVATION_COVERAGE - FRAGMENTATION_RAMP_WIDTH:
        return 0.0  # far from full coverage the signal is meaningless: skip the geometry work
    uncovered = SEMICIRCLE.difference(union)
    if uncovered.is_empty:
        return 0.0
    pieces = [uncovered] if uncovered.geom_type == "Polygon" else list(uncovered.geoms)
    areas = [p.area for p in pieces if p.area > 1e-9]
    total = sum(areas)
    if total <= 1e-9:
        return 0.0
    return 1.0 / sum((a / total) ** 2 for a in areas)


def fragmentation_contribution(holes: float, ramp: float) -> float:
    """Bounded penalty from the effective number of holes, scaled by the ramp.

    One consolidated hole costs nothing; the penalty saturates at
    FRAGMENTATION_MAX_CONTRIBUTION so it can never outweigh a larger coverage gain.
    """
    if ramp <= 0.0 or holes <= 1.0:
        return 0.0
    excess = holes - 1.0
    return ramp * excess / (excess + FRAGMENTATION_SQUASH_K) * FRAGMENTATION_MAX_CONTRIBUTION


# ----------------------------------------------------------------------------
# Objective (to be minimised)
# ----------------------------------------------------------------------------

def evaluate(flat, n: int, region: str = "d", fragmentation: bool = True):
    """(score to minimise, coverage in %, constraint penalty) of a flat position vector."""
    positions = np.asarray(flat).reshape(n, 2)
    union, coverage = coverage_union(positions)
    penalty = overlap_penalty(positions) + region_penalty(positions, region)

    score = -coverage + OVERLAP_PENALTY * penalty
    if fragmentation and penalty < 1e-6:
        ramp = fragmentation_ramp(coverage)
        if ramp > 0.0:
            score += fragmentation_contribution(effective_holes(union, coverage), ramp)
    return score, coverage, penalty


def objective(flat, n: int, region: str = "d", fragmentation: bool = True) -> float:
    return evaluate(flat, n, region, fragmentation)[0]


# ----------------------------------------------------------------------------
# Search
# ----------------------------------------------------------------------------

def optimize(n: int = DEFAULT_BALLS, region: str = "d", start: str | None = None,
             sigma: float | None = None, popsize: int = POPULATION_SIZE,
             seconds: float | None = None, max_generations: int | None = None,
             fragmentation: bool = True, seed: int | None = None, verbose: bool = True):
    """Run CMA-ES; returns (best layout, its coverage in %, generations run)."""
    if start:
        initial = load_layout(start, n)
        sigma = 2.0 if sigma is None else sigma
    else:
        initial = random_layout(n, region, np.random.default_rng(seed))
        sigma = 50.0 if sigma is None else sigma

    options = {"popsize": popsize, "verbose": -9}
    if seed is not None:
        options["seed"] = seed
    es = cma.CMAEvolutionStrategy(initial.ravel(), sigma, options)

    # The search is steered by the score (coverage minus the fragmentation penalty),
    # but what we keep is the legal layout with the highest coverage seen so far.
    _, best_coverage, penalty = evaluate(initial.ravel(), n, region, fragmentation)
    best = initial.copy()
    if penalty >= 1e-6:
        best_coverage = float("-inf")  # an illegal start layout never counts as "best"
    last_archived = best_coverage
    generation, started = 0, time.time()

    if verbose:
        print(f"start coverage {coverage_percent(initial):.6f}% | {n} balls | region: {region} | sigma {sigma} | population {popsize}")
    try:
        while not es.stop():
            if seconds is not None and time.time() - started >= seconds:
                break
            if max_generations is not None and generation >= max_generations:
                break
            generation += 1
            solutions = es.ask()
            results = [evaluate(s, n, region, fragmentation) for s in solutions]
            es.tell(solutions, [score for score, _, _ in results])

            improved = False
            for s, (_, coverage, penalty) in zip(solutions, results):
                if penalty < 1e-6 and coverage > best_coverage:
                    best, best_coverage, improved = s.reshape(n, 2).copy(), coverage, True
            if improved:
                save_layout(BEST_LAYOUT, best)
                if verbose:
                    holes = effective_holes(*coverage_union(best))
                    print(f"\rgeneration {generation:5d} | coverage {best_coverage:.10f}% | effective holes {holes:6.2f}",
                          end="", flush=True)
                if best_coverage >= SAVE_THRESHOLD and best_coverage >= last_archived + SAVE_STEP:
                    os.makedirs(LAYOUT_DIR, exist_ok=True)
                    name = f"auto_{region}_{n}_balls_{best_coverage:.6f}.npy"
                    save_layout(os.path.join(LAYOUT_DIR, name), best)
                    last_archived = best_coverage
    except KeyboardInterrupt:
        if verbose:
            print("\ninterrupted - keeping the best layout so far")

    save_layout(BEST_LAYOUT, best)
    return best, best_coverage, generation


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description="CMA-ES search for a layout whose shadows cover the D.")
    parser.add_argument("--balls", type=int, default=DEFAULT_BALLS, help=f"number of balls (default {DEFAULT_BALLS})")
    parser.add_argument("--region", choices=REGIONS, default="d",
                        help="d: balls fully inside the D (default); table: balls anywhere on the table")
    parser.add_argument("--start", metavar="FILE", help="start from this layout (.npy) instead of a random one")
    parser.add_argument("--sigma", type=float, help="initial step size (default 2 from a file, 50 from random)")
    parser.add_argument("--popsize", type=int, default=POPULATION_SIZE, help="CMA-ES population size")
    parser.add_argument("--seconds", type=float, help="stop after this many seconds")
    parser.add_argument("--generations", type=int, help="stop after this many generations")
    parser.add_argument("--seed", type=int, help="random seed (for reproducible runs)")
    parser.add_argument("--no-fragmentation", action="store_true", help="optimise the coverage only")
    args = parser.parse_args(argv)

    try:
        best, coverage, generations = optimize(
            args.balls, args.region, args.start, args.sigma, args.popsize, args.seconds,
            args.generations, not args.no_fragmentation, args.seed)
    except (OSError, ValueError) as error:
        parser.error(str(error))

    info = describe_layout(best)
    print(f"\n{generations} generations | best coverage {coverage:.10f}% | saved to {BEST_LAYOUT}")
    print(f"closest pair {info['min_distance']:.2f} mm | uncovered {info['uncovered_area']:.2f} mm² "
          f"in {info['uncovered_pieces']} piece(s) | balls outside the D: {info['balls_outside_d']}")
    for i, (x, y) in enumerate(best, start=1):
        print(f"ball {i:2d}: ({x:9.3f}, {y:9.3f})")


if __name__ == "__main__":
    main()
