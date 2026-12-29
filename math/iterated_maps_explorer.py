"""Live explorer for the map f(x) = c * e^(a*x) * ln|x|.

The window shows three plots:

    top left    bifurcation diagram over c, for the a chosen with the slider
    top right   bifurcation diagram over a, for the c chosen with the slider
    bottom      the orbits x, f(x), f(f(x)), ... for the current a and c

Moving the a slider redraws the left diagram, moving the c slider redraws the
right one.  The orange lines mark the current values.

Two orbits are followed everywhere, because they can end up in different places:

    green       starts at the critical point, the top of the hill of f on the left (x < 0)
    blue        starts at a fixed value (0.554, or --start)

Where both end up in the same place, only green is visible.  In the red areas
the green orbit runs off to infinity.

Controls:

    sliders           change a and c
    click a diagram   jump to that value of c (left) or a (right)
    left / right      change a by 0.001 (with shift: 0.01)
    up / down         change c by 0.001 (with shift: 0.01)
    toolbar zoom      zoom into a diagram; it is recomputed in full detail
    r                 back to the full view

Run it:

    python iterated_maps_explorer.py
    python iterated_maps_explorer.py --a 0.5 --c 0.3 --start -0.5

Special cases: a = 1, c = 1 is e^x * ln|x|, and a = 0, c = 1 is ln|x|.
"""
from __future__ import annotations

import argparse

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_rgb
from matplotlib.widgets import Slider

DARK = {"line": "#04B404", "axes": "#FFFFFF", "face": "#303030", "figure": "#303030",
        "second": "#4FC3F7", "marker": "#FFA500", "escape": "#5A2E2E", "track": "#505050"}

A_RANGE = (0.0, 2.5)
C_RANGE = (0.001, 1.0)      # not 0: there f is constant
X_RANGE = (-3.0, 1.0)       # visible x values in the diagrams

MAX_COLUMNS = 900           # most columns in a diagram
TRANSIENT = 500             # steps thrown away before drawing; fewer is faster
KEEP = 300                  # steps that are drawn
ORBIT_STEPS = 200           # steps shown in the bottom plot


def exp_log_map(x, a, c):
    """c * e^(a*x) * ln|x|; works for numbers and for whole arrays."""
    return c * np.exp(a * x) * np.log(np.abs(x))


def orbit(a: float, c: float, start: float, iterations: int) -> np.ndarray:
    """[start, f(start), f(f(start)), ...] with `iterations` applications of f."""
    values = np.empty(iterations + 1)
    values[0] = start
    with np.errstate(all="ignore"):
        for i in range(iterations):
            values[i + 1] = exp_log_map(values[i], a, c)
    return values


def critical_point(a):
    """The maximum of f for x < 0: x = -t with t * ln(t) = 1/a, by Newton's method.

    For a = 0 there is no such point (it moves to minus infinity), so very
    small a are treated like a = 0.001.
    """
    target = 1 / np.maximum(a, 0.001)
    t = 1 + target
    for _ in range(30):
        t = (t + target) / (np.log(t) + 1)
    return -t


def visits(a, c, start, x_range: tuple[float, float], rows: int):
    """Iterate one orbit per column and count how often it visits each pixel.

    a, c and start are numbers or arrays with one value per column.  Also
    returns, for each column, whether the orbit has run off to infinity.
    """
    a, c, x = np.broadcast_arrays(a, c, start)
    columns = x.size
    kept = np.empty((KEEP, columns))
    with np.errstate(all="ignore"):
        for _ in range(TRANSIENT):
            x = exp_log_map(x, a, c)
        for i in range(KEEP):
            x = exp_log_map(x, a, c)
            kept[i] = x
        low, high = x_range
        row = (kept - low) / (high - low) * rows
        inside = (row >= 0) & (row < rows)      # also False for nan and inf

    column = np.broadcast_to(np.arange(columns), row.shape)
    pixel = row[inside].astype(int) * columns + column[inside]
    counts = np.bincount(pixel, minlength=rows * columns).reshape(rows, columns)
    return counts, ~np.isfinite(x)


def bifurcation_image(a, c, start: float, x_range: tuple[float, float], rows: int):
    """The finished diagram as a picture; one of a and c has one value per column."""
    green, escaped = visits(a, c, critical_point(a), x_range, rows)
    blue, _ = visits(a, c, start, x_range, rows)
    picture = np.empty((*green.shape, 3), dtype=np.float32)
    picture[:] = to_rgb(DARK["face"])
    picture[:, escaped] = to_rgb(DARK["escape"])
    for counts, name in ((blue, "second"), (green, "line")):
        hit = counts > 0
        # Rare visits are drawn darker, frequent ones in full colour.
        strength = np.minimum(1, 0.45 + counts[hit] / 12)[:, np.newaxis]
        picture[hit] += strength * (np.array(to_rgb(DARK[name])) - picture[hit])
    return (picture * 255).astype(np.uint8)


def describe(a: float, c: float, start: float) -> str:
    """Say in a few words where the orbit ends up."""
    values = orbit(a, c, start, 5000)
    if not np.isfinite(values[-1]):
        return "runs off to infinity"
    for period in range(1, 65):
        tail = values[-2 * period:]
        if np.allclose(tail[period:], tail[:period], rtol=0, atol=1e-7):
            return "settles on a fixed point" if period == 1 else f"settles into a {period}-cycle"
    return "no short cycle found (chaotic?)"


class Diagram:
    """One bifurcation diagram: a picture and a marker for the current value."""

    def __init__(self, ax, name: str, limits: tuple[float, float]):
        self.ax, self.name = ax, name
        self.image = ax.imshow(np.zeros((1, 1, 3)), origin="lower", aspect="auto",
                               interpolation="nearest", extent=(*limits, *X_RANGE))
        self.marker = ax.axvline(limits[0], color=DARK["marker"], linewidth=1, alpha=0.7)
        ax.set(xlim=limits, ylim=X_RANGE, xlabel=name, ylabel="x")
        ax.autoscale(False)

    def redraw(self, other: float, start: float) -> None:
        """Recompute the visible part; `other` is the parameter held fixed."""
        left, right = self.ax.get_xlim()
        x_range = self.ax.get_ylim()
        box = self.ax.get_window_extent()           # one column per screen pixel
        columns = int(np.clip(box.width, 50, MAX_COLUMNS))
        rows = int(np.clip(box.height / 2, 50, MAX_COLUMNS))
        half = (right - left) / columns / 2
        values = np.linspace(left + half, right - half, columns)
        a, c = (other, values) if self.name == "c" else (values, other)
        self.image.set_data(bifurcation_image(a, c, start, x_range, rows))
        self.image.set_extent((left, right, *x_range))
        fixed = "a" if self.name == "c" else "c"
        self.ax.set_title(f"over {self.name}, with {fixed} = {other:.4f}", color=DARK["axes"])


class Explorer:
    def __init__(self, a: float, c: float, start: float):
        self.start = start
        self.fig = plt.figure("c * e^(a*x) * ln|x|", figsize=(12, 8), facecolor=DARK["figure"])
        grid = self.fig.add_gridspec(2, 2, height_ratios=(2, 1), left=0.07, right=0.97,
                                     top=0.95, bottom=0.19, hspace=0.38, wspace=0.16)
        self.over_c = Diagram(self.fig.add_subplot(grid[0, 0]), "c", C_RANGE)
        self.over_a = Diagram(self.fig.add_subplot(grid[0, 1]), "a", A_RANGE)

        self.orbit_ax = self.fig.add_subplot(grid[1, :])
        self.orbit_lines = [
            self.orbit_ax.plot([], [], color=DARK[name], linewidth=1, marker=".", markersize=4)[0]
            for name in ("line", "second")]
        self.orbit_ax.set(xlim=(0, ORBIT_STEPS), xlabel="step", ylabel="x")
        self.orbit_ax.grid(color="white", axis="y", linewidth=0.5, alpha=0.3)
        for ax in (self.over_c.ax, self.over_a.ax, self.orbit_ax):
            self._apply_theme(ax)

        self.a_slider = self._slider(0.075, "a", A_RANGE, a)
        self.c_slider = self._slider(0.03, "c", C_RANGE, c)

        # Events only note what is out of date.  The timer then redraws it once,
        # so fast slider movements do not pile up.
        self.outdated = {"over c", "over a", "orbit"}
        self.a_slider.on_changed(lambda _: self.outdated.update({"over c", "orbit"}))
        self.c_slider.on_changed(lambda _: self.outdated.update({"over a", "orbit"}))
        for diagram, key in ((self.over_c, "over c"), (self.over_a, "over a")):
            for event in ("xlim_changed", "ylim_changed"):
                diagram.ax.callbacks.connect(event, lambda _, key=key: self.outdated.add(key))
        self.fig.canvas.mpl_connect("resize_event",
                                    lambda _: self.outdated.update({"over c", "over a"}))
        self.fig.canvas.mpl_connect("button_press_event", self._on_click)
        self.fig.canvas.mpl_connect("key_press_event", self._on_key)
        self.update()
        self.timer = self.fig.canvas.new_timer(interval=30)
        self.timer.add_callback(self.update)
        self.timer.start()

    @staticmethod
    def _apply_theme(ax) -> None:
        ax.set_facecolor(DARK["face"])
        for spine in ax.spines.values():
            spine.set_color(DARK["axes"])
        ax.tick_params(colors=DARK["axes"])
        ax.xaxis.label.set_color(DARK["axes"])
        ax.yaxis.label.set_color(DARK["axes"])

    def _slider(self, bottom: float, name: str, limits: tuple[float, float], value: float):
        ax = self.fig.add_axes((0.1, bottom, 0.78, 0.03))
        slider = Slider(ax, name, *limits, valinit=value, valfmt="%.4f",
                        color=DARK["line"], track_color=DARK["track"], initcolor="none")
        slider.drawon = False                       # update() does the drawing
        for text in (slider.label, slider.valtext):
            text.set(color=DARK["axes"], fontsize=12)
        return slider

    def _on_click(self, event) -> None:
        toolbar = self.fig.canvas.toolbar
        if event.button != 1 or (toolbar is not None and toolbar.mode):
            return                                  # zoom or pan is active
        if event.inaxes is self.over_c.ax:
            self.c_slider.set_val(event.xdata)
        elif event.inaxes is self.over_a.ax:
            self.a_slider.set_val(event.xdata)

    def _on_key(self, event) -> None:
        *modifier, key = (event.key or "").split("+")
        step = 0.01 if "shift" in modifier else 0.001
        if key in ("left", "right"):
            self.a_slider.set_val(self.a_slider.val + (step if key == "right" else -step))
        elif key in ("up", "down"):
            self.c_slider.set_val(self.c_slider.val + (step if key == "up" else -step))

    def update(self) -> None:
        """Redraw whatever is out of date."""
        if not self.outdated:
            return
        outdated, self.outdated = self.outdated, set()
        a, c = self.a_slider.val, self.c_slider.val
        if "over c" in outdated:
            self.over_c.redraw(a, self.start)
        if "over a" in outdated:
            self.over_a.redraw(c, self.start)
        if "orbit" in outdated:
            self._redraw_orbit(a, c)
        self.over_c.marker.set_xdata([c, c])
        self.over_a.marker.set_xdata([a, a])
        self.fig.canvas.draw_idle()

    def _redraw_orbit(self, a: float, c: float) -> None:
        shown = []
        for line, start in zip(self.orbit_lines, (float(critical_point(a)), self.start)):
            values = orbit(a, c, start, ORBIT_STEPS)
            values[~(np.abs(values) < 1e6)] = np.nan    # leave out what has run off
            line.set_data(np.arange(len(values)), values)
            line.set_label(f"start {start:.4f}: {describe(a, c, start)}")
            shown.extend(values[1:][np.isfinite(values[1:])])
        low, high = (min(shown), max(shown)) if shown else (-1, 1)
        margin = 0.05 * (high - low) + 1e-3
        self.orbit_ax.set_ylim(max(low - margin, -20), min(high + margin, 20))
        self.orbit_ax.legend(loc="lower left", bbox_to_anchor=(0, 1), ncol=2, frameon=False,
                             borderaxespad=0.2, labelcolor=DARK["axes"])


def main() -> None:
    parser = argparse.ArgumentParser(description="Live explorer for c * e^(a*x) * ln|x|")
    parser.add_argument("--a", type=float, default=1.0, help="first value of a (default 1)")
    parser.add_argument("--c", type=float, default=0.21, help="first value of c (default 0.21)")
    parser.add_argument("--start", type=float, default=0.554,
                        help="where the blue orbit starts (default 0.554)")
    args = parser.parse_args()
    if args.start == 0:
        parser.error("--start must not be 0, because ln|0| does not exist")

    # The arrow keys belong to the sliders here, not to the toolbar history.
    for action, key in (("keymap.back", "left"), ("keymap.forward", "right")):
        if key in plt.rcParams[action]:
            plt.rcParams[action].remove(key)

    explorer = Explorer(args.a, args.c, args.start)     # keep a reference: the sliders need it
    plt.show()
    del explorer


if __name__ == "__main__":
    main()
