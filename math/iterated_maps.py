"""Iterating functions and plotting the orbit x, f(x), f(f(x)), ...

Three maps are included:

    log_map(x)       ln|x|
    exp_log_map(x)   e^x * ln|x|
    logistic(r)(x)   r * x * (1 - x)   (the classic population model)

plot_orbit() draws the orbit of any function; plot_logistic_curve() draws the
logistic parabola itself.  Run the file for a demo.
"""
from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np

DARK = {"line": "#04B404", "axes": "#FFFFFF", "face": "#303030", "figure": "#303030"}


def log_map(x: float) -> float:
    return np.log(np.abs(x))


def exp_log_map(x: float) -> float:
    return np.exp(x) * np.log(np.abs(x))


def logistic(r: float):
    """Return the logistic map x -> r*x*(1-x) for a fixed r."""
    return lambda x: r * x * (1 - x)


def orbit(f, start: float, iterations: int) -> list[float]:
    """[start, f(start), f(f(start)), ...] with `iterations` applications of f."""
    values = [start]
    for _ in range(iterations):
        values.append(f(values[-1]))
    return values


def _apply_theme(fig, ax, theme: dict | None) -> None:
    if theme is None:
        return
    fig.patch.set_facecolor(theme["figure"])
    ax.set_facecolor(theme["face"])
    for spine in ax.spines.values():
        spine.set_color(theme["axes"])
    ax.tick_params(colors=theme["axes"])


def plot_orbit(f, start: float, iterations: int, theme: dict | None = DARK,
               animate: bool = False, delay: float = 0.01):
    """Plot the orbit of f; with animate=True the curve is drawn step by step."""
    values = orbit(f, start, iterations)
    fig, ax = plt.subplots(figsize=(10, 5))
    _apply_theme(fig, ax, theme)
    color = theme["line"] if theme else None
    ax.grid(color="white" if theme else "gray", axis="y", linewidth=0.5, alpha=0.5)

    if animate:
        for i in range(1, len(values) + 1):
            ax.clear()
            _apply_theme(fig, ax, theme)
            ax.grid(color="white" if theme else "gray", axis="y", linewidth=0.5, alpha=0.5)
            ax.plot(values[:i], color=color)
            plt.pause(delay)
    else:
        ax.plot(values, color=color)
    return fig, ax


def plot_logistic_curve(r: float, theme: dict | None = DARK):
    """Plot the parabola x -> r*x*(1-x) on [0, 1], with the diagonal y = x."""
    xs = np.linspace(0, 1, 400)
    fig, ax = plt.subplots(figsize=(6, 6))
    _apply_theme(fig, ax, theme)
    ax.plot(xs, logistic(r)(xs), color=theme["line"] if theme else None)
    ax.plot(xs, xs, color="gray", linestyle="--")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, max(1, r / 4))
    return fig, ax


if __name__ == "__main__":
    plot_orbit(logistic(3.45), start=0.5, iterations=100)   # settles into a cycle
    plot_orbit(log_map, start=0.554, iterations=200)        # ln|x| iterated
    plot_logistic_curve(3.45)
    plt.show()
