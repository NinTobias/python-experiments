"""Interactive snooker-D coverage viewer.

Drag balls around the semicircular "D" and watch two live coverage numbers:
  - Small circles  : how much of the D the balls themselves cover
  - Shadow circles : how much of the D the radius-doubled shadows cover
                     (100 % would leave no legal spot for the cue ball)

    python viewer.py                        # 21 balls at random positions
    python viewer.py layouts/some_file.npy  # start from a saved layout (the ball count comes from the file)
    python viewer.py --balls 22

Controls
    left-drag a ball        move it
    left-drag empty space   pan the view
    scroll wheel            zoom
    1 / 2                   save / load layout.npy (next to this script)
    3                       load the optimizer's best_layout.npy
    4                       load the best bundled layout for this ball count (layouts/)
"""

from __future__ import annotations

import argparse
import os
import time

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Rectangle
from matplotlib.ticker import AutoLocator, AutoMinorLocator
from shapely.ops import unary_union

from geometry import (
    BALL_RADIUS,
    DEFAULT_BALLS,
    HERE,
    SEMICIRCLE,
    SEMICIRCLE_AREA,
    SEMICIRCLE_RADIUS,
    SHADOW_SCALE,
    ball_polygon,
    curated_layouts,
    load_layout,
    random_point_in_d,
    save_layout,
    shadow_polygon,
)

SCRATCH_LAYOUT = os.path.join(HERE, "layout.npy")
OPTIMIZER_LAYOUT = os.path.join(HERE, "best_layout.npy")

# 15 reds, then the 6 colours; any further ball is white (like the cue ball)
BALL_COLORS = ["red"] * 15 + ["yellow", "green", "brown", "blue", "pink", "black"]
OVERFLOW_COLOR = "white"

PANEL_BG = "#2b2b2b"
PANEL_BORDER = "#555555"
AXES_BG = "#0d0d0d"  # not pure black, so a black-edged ball stays visible
GRID_MAJOR = "#21647e"
GRID_MINOR = "#444444"

# (upper bound in %, colour) for the progress bar, checked in order
COVERAGE_BANDS = [
    (50, "#c0392b"),
    (80, "#f1c40f"),
    (95, "#2ecc71"),
    (float("inf"), "#00d5f6"),
]

FRAME_INTERVAL = 1 / 60  # redraw at most ~60 times per second while panning

AX_LEFT, AX_BOTTOM, AX_WIDTH, AX_HEIGHT = 0.25, 0.10, 0.72, 0.82
PANEL_RECT = (
    0.02,
    0.50,
    0.20,
    0.40,
)  # stats panel: left, bottom, width, height (figure fractions)

# Layout inside the stats panel (panel coordinates 0..1), top to bottom
TITLE_Y, RULE_Y, BODY_TOP = 0.96, 0.86, 0.80
BAR_X, BAR_Y, BAR_W, BAR_H = 0.05, 0.10, 0.90, 0.10

# Largest font sizes (points); they shrink with the window so nothing overlaps
TITLE_SIZE, BODY_SIZE, LABEL_SIZE, HINT_SIZE = 14, 11, 12, 11
MONO_WIDTH = 0.62  # width of a monospace character relative to the font size
LINE_HEIGHT = 1.25  # height of a text line relative to the font size


def coverage_color(percent: float) -> str:
    for threshold, color in COVERAGE_BANDS:
        if percent < threshold:
            return color
    return COVERAGE_BANDS[-1][1]


def ball_color(index: int) -> str:
    return BALL_COLORS[index] if index < len(BALL_COLORS) else OVERFLOW_COLOR


class DraggableCircle:
    """A ball plus its faded shadow circle (SHADOW_SCALE times the radius).

    The shadow follows the ball through the `center` setter and is not draggable itself.
    """

    def __init__(self, ax, x, y, label, color):
        self.label = label
        self.shadow = Circle(
            (x, y),
            SHADOW_SCALE * BALL_RADIUS,
            facecolor="grey",
            edgecolor="none",
            alpha=0.4,
            zorder=3,
        )
        self.circle = Circle(
            (x, y),
            BALL_RADIUS,
            facecolor=color,
            edgecolor="black",
            linewidth=2,
            zorder=4,
        )
        ax.add_patch(self.shadow)
        ax.add_patch(self.circle)
        self.press = None  # (centre x, centre y, mouse x, mouse y) while dragging

    @property
    def center(self):
        return self.circle.center

    @center.setter
    def center(self, value):
        self.circle.center = value
        self.shadow.center = value

    def set_highlighted(self, highlighted: bool) -> None:
        self.circle.set_edgecolor("white" if highlighted else "black")
        self.circle.set_linewidth(4 if highlighted else 2)
        self.circle.set_zorder(5 if highlighted else 4)

    def set_animated(self, animated: bool) -> None:
        """Animated patches are left out of a cached background bitmap."""
        self.circle.set_animated(animated)
        self.shadow.set_animated(animated)

    def draw(self, renderer) -> None:
        self.shadow.draw(renderer)
        self.circle.draw(renderer)

    def contains(self, event) -> bool:
        return self.circle.contains(event)[0]


class Viewer:
    def __init__(self, n_balls: int = DEFAULT_BALLS, layout=None):
        self.n_balls = n_balls
        self.rng = np.random.default_rng()
        self.selected = None
        self.dragging = None
        self.panning = False
        self.pan_start = None
        self._background = None
        self._last_pan_draw = 0.0

        self._build_axes()
        # Matplotlib only keeps *weak* references to bound-method callbacks, so without
        # this the viewer would be garbage-collected and every mouse/key handler would
        # silently stop working.
        self.fig._snooker_viewer = self
        self._build_balls()
        self._build_panel()
        self._connect_events()

        if layout is not None:
            self.set_layout(layout)
        self.update_info()
        self.fit_fonts()

    # ---- construction ----------------------------------------------------

    def _build_axes(self) -> None:
        self.fig = plt.figure(figsize=(14, 7))
        self.fig.patch.set_facecolor("#000000")
        self.ax = self.fig.add_axes([AX_LEFT, AX_BOTTOM, AX_WIDTH, AX_HEIGHT])
        ax = self.ax
        ax.set_facecolor(AXES_BG)
        ax.set_xlim(-350, 350)
        ax.set_ylim(-100, 350)
        ax.set_aspect("equal")

        # "nice number" ticks that adapt when you zoom, instead of a fixed step
        ax.xaxis.set_major_locator(AutoLocator())
        ax.yaxis.set_major_locator(AutoLocator())
        ax.xaxis.set_minor_locator(AutoMinorLocator())
        ax.yaxis.set_minor_locator(AutoMinorLocator())

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#bbbbbb")
        ax.spines["bottom"].set_color("#bbbbbb")
        ax.tick_params(colors="#bbbbbb")
        ax.grid(which="major", color=GRID_MAJOR, alpha=0.7, linewidth=2)
        ax.grid(which="minor", color=GRID_MINOR, alpha=0.5, linewidth=1)

        # on the figure rather than on ax, so panning does not redraw it
        self.hint_text = self.fig.text(
            AX_LEFT + AX_WIDTH / 2,
            AX_BOTTOM + AX_HEIGHT + 0.02,
            "Drag balls | scroll to zoom | drag empty space to pan "
            "| 1 save | 2 load | 3 optimizer result | 4 best bundled",
            color="#bbbbbb",
            fontsize=HINT_SIZE,
            family="monospace",
            ha="center",
        )

        sx, sy = SEMICIRCLE.exterior.xy
        ax.fill(sx, sy, facecolor="darkgreen", edgecolor="black", linewidth=2, zorder=2)

    def _build_balls(self) -> None:
        self.circles = []
        for i in range(self.n_balls):
            x, y = random_point_in_d(self.rng)
            self.circles.append(
                DraggableCircle(self.ax, x, y, f"C{i + 1}", ball_color(i))
            )

    def _build_panel(self) -> None:
        self.stats_ax = stats_ax = self.fig.add_axes(list(PANEL_RECT))
        stats_ax.set_facecolor(PANEL_BG)
        stats_ax.set_xlim(0, 1)
        stats_ax.set_ylim(0, 1)
        stats_ax.set_xticks([])
        stats_ax.set_yticks([])
        for spine in stats_ax.spines.values():
            spine.set_color(PANEL_BORDER)

        self.stats_title = stats_ax.text(
            0.05,
            TITLE_Y,
            f"Coverage ({self.n_balls} balls)",
            color="white",
            fontsize=TITLE_SIZE,
            family="monospace",
            va="top",
        )
        stats_ax.plot([0.05, 0.95], [RULE_Y, RULE_Y], color="white", linewidth=2)
        self.stats_text = stats_ax.text(
            0.05,
            BODY_TOP,
            "",
            color="white",
            fontsize=BODY_SIZE,
            va="top",
            family="monospace",
        )

        stats_ax.add_patch(
            Rectangle(
                (BAR_X, BAR_Y),
                BAR_W,
                BAR_H,
                transform=stats_ax.transAxes,
                facecolor="#444444",
                edgecolor="white",
                linewidth=1,
            )
        )
        self.progress_fill = Rectangle(
            (BAR_X, BAR_Y),
            0.0,
            BAR_H,
            transform=stats_ax.transAxes,
            facecolor="#2ecc71",
            edgecolor="none",
        )
        stats_ax.add_patch(self.progress_fill)
        self.progress_label = stats_ax.text(
            BAR_X + BAR_W / 2,
            BAR_Y + BAR_H / 2,
            "",
            color="white",
            fontsize=LABEL_SIZE,
            family="monospace",
            ha="center",
            va="center",
            weight="bold",
        )

        self.selected_text = self.ax.text(
            0.98,
            0.98,
            "",
            transform=self.ax.transAxes,
            ha="right",
            va="top",
            fontsize=14,
            color="white",
            bbox=dict(facecolor=PANEL_BG, alpha=0.95, edgecolor=PANEL_BORDER, pad=8),
        )

    def _connect_events(self) -> None:
        canvas = self.fig.canvas
        canvas.mpl_connect("button_press_event", self.on_press)
        canvas.mpl_connect("motion_notify_event", self.on_motion)
        canvas.mpl_connect("button_release_event", self.on_release)
        canvas.mpl_connect("scroll_event", self.on_scroll)
        canvas.mpl_connect("resize_event", self.on_resize)
        canvas.mpl_connect("key_press_event", self.on_key)

    # ---- coverage numbers --------------------------------------------------

    @staticmethod
    def _coverage(polygons):
        covered = unary_union(polygons).intersection(SEMICIRCLE).area
        return covered, SEMICIRCLE_AREA - covered, 100 * covered / SEMICIRCLE_AREA

    def update_info(self) -> None:
        small_covered, small_missing, _ = self._coverage(
            [ball_polygon(*c.center) for c in self.circles]
        )
        shadow_covered, shadow_missing, shadow_pct = self._coverage(
            [shadow_polygon(*c.center) for c in self.circles]
        )

        self.progress_fill.set_width(0.90 * shadow_pct / 100)
        self.progress_fill.set_facecolor(coverage_color(shadow_pct))
        self.progress_label.set_text(f"{shadow_pct:.10f}%")
        self.stats_text.set_text(
            f"Small circles\n"
            f"  Covered:  {small_covered:,.0f} mm²\n"
            f"  Missing:  {small_missing:,.0f} mm²\n\n"
            f"Shadow circles ({SHADOW_SCALE}x radius)\n"
            f"  Covered:  {shadow_covered:,.0f} mm²\n"
            f"  Missing:  {shadow_missing:,.0f} mm²\n"
            f"  Coverage Percent:"
        )

    # ---- scaling with the window ----------------------------------------------

    def fit_fonts(self) -> None:
        """Shrink the text so it always fits its box.

        Font sizes are in points and do not change when the window does, while the
        panel (a fraction of the figure) does - so on a small window the text would
        spill over the progress bar.  Every size is the largest one that still fits.
        """
        width_pt, height_pt = (inches * 72 for inches in self.fig.get_size_inches())
        panel_w, panel_h = PANEL_RECT[2] * width_pt, PANEL_RECT[3] * height_pt

        def fit(maximum, chars=0, box_w=0.0, lines=0, box_h=0.0):
            size = maximum
            if chars:
                size = min(size, box_w / (chars * MONO_WIDTH))
            if lines:
                size = min(size, box_h / (lines * LINE_HEIGHT))
            return max(size, 3.0)

        self.stats_title.set_fontsize(
            fit(
                TITLE_SIZE,
                len(self.stats_title.get_text()),
                0.90 * panel_w,
                1,
                (TITLE_Y - RULE_Y) * panel_h,
            )
        )
        body = self.stats_text.get_text() or "x"
        body_lines = body.split("\n")
        self.stats_text.set_fontsize(
            fit(
                BODY_SIZE,
                max(map(len, body_lines)),
                0.90 * panel_w,
                len(body_lines),
                (BODY_TOP - BAR_Y - BAR_H - 0.04) * panel_h,
            )
        )
        self.progress_label.set_fontsize(
            fit(
                LABEL_SIZE, 15, 0.88 * BAR_W * panel_w * 0.92, 1, 0.85 * BAR_H * panel_h
            )
        )
        # the hint is centred on the plot, not on the window, so only the nearer edge counts
        x_centre = self.hint_text.get_position()[0]
        self.hint_text.set_fontsize(
            fit(
                HINT_SIZE,
                len(self.hint_text.get_text()),
                0.96 * 2 * min(x_centre, 1 - x_centre) * width_pt,
            )
        )

    # ---- layouts -------------------------------------------------------------

    def positions(self) -> np.ndarray:
        return np.array([c.center for c in self.circles])

    def set_layout(self, positions) -> None:
        positions = np.asarray(positions, dtype=float)
        if positions.shape != (self.n_balls, 2):
            raise ValueError(f"expected {(self.n_balls, 2)}, got {positions.shape}")
        for circle, position in zip(self.circles, positions):
            circle.center = tuple(position)
        self.update_info()
        self.fig.canvas.draw_idle()

    def load_from(self, path: str, what: str) -> None:
        """Load a layout file, printing a message instead of failing."""
        if not os.path.exists(path):
            print(f"No {what} found ({os.path.basename(path)}).")
            return
        try:
            self.set_layout(load_layout(path, self.n_balls))
            print(f"Loaded {what}: {os.path.basename(path)}")
        except ValueError as error:
            print(f"Could not load {os.path.basename(path)}: {error}")

    # ---- fast redraws ----------------------------------------------------------
    #
    # Dragging a ball: the view does not change, so everything except that ball is
    # cached once as a bitmap; each motion event restores the bitmap and paints only
    # the moving ball (and the stats panel) on top.
    # Panning: the whole axes really has to be repainted, but only `ax` is redrawn
    # (not the stats panel) and at most once per FRAME_INTERVAL, so a burst of mouse
    # events cannot pile up into a queue of slow redraws.

    def _capture_background(self, circle_to_exclude=None) -> None:
        if circle_to_exclude is not None:
            circle_to_exclude.set_animated(True)
        self.fig.canvas.draw()
        self._background = self.fig.canvas.copy_from_bbox(self.ax.bbox)
        if circle_to_exclude is not None:
            circle_to_exclude.set_animated(False)

    def _blit_circle(self, circle) -> None:
        if self._background is None:
            self._capture_background(circle_to_exclude=circle)
        renderer = self.fig.canvas.get_renderer()
        self.fig.canvas.restore_region(self._background)
        circle.draw(renderer)
        self.stats_ax.draw(renderer)
        self.fig.canvas.blit(self.ax.bbox)
        self.fig.canvas.blit(self.stats_ax.bbox)

    def _redraw_pan_view(self, force: bool = False) -> None:
        now = time.perf_counter()
        if not force and now - self._last_pan_draw < FRAME_INTERVAL:
            return
        self.ax.draw(self.fig.canvas.get_renderer())
        self.fig.canvas.blit(self.ax.bbox)
        self._last_pan_draw = time.perf_counter()

    # ---- interaction -------------------------------------------------------------

    def select_circle(self, circle) -> None:
        self.selected = circle
        for c in self.circles:
            c.set_highlighted(c is circle)
        self.selected_text.set_text(f"\u25cf {circle.label}" if circle else "")

    def on_press(self, event) -> None:
        if event.inaxes != self.ax or event.button != 1:
            return

        hits = [c for c in self.circles if c.contains(event)]
        if hits:
            # of overlapping balls, the one drawn on top wins
            circle = max(
                hits,
                key=lambda c: (
                    c.circle.get_zorder(),
                    list(self.ax.patches).index(c.circle),
                ),
            )
            self.select_circle(circle)
            self.dragging = circle
            circle.press = (*circle.center, event.xdata, event.ydata)
            self._capture_background(circle_to_exclude=circle)
            self._blit_circle(circle)
            return

        self.select_circle(None)
        self.panning = True
        self.pan_start = (event.x, event.y, self.ax.get_xlim(), self.ax.get_ylim())
        self.fig.canvas.draw_idle()

    def on_motion(self, event) -> None:
        if event.inaxes != self.ax:
            return

        if self.dragging is not None:
            x0, y0, x_press, y_press = self.dragging.press
            self.dragging.center = (
                x0 + event.xdata - x_press,
                y0 + event.ydata - y_press,
            )
            self.update_info()
            self._blit_circle(self.dragging)

        elif self.panning:
            x0, y0, xlim0, ylim0 = self.pan_start
            width, height = xlim0[1] - xlim0[0], ylim0[1] - ylim0[0]
            dx = (event.x - x0) * width / self.ax.bbox.width
            dy = (event.y - y0) * height / self.ax.bbox.height
            # limits update on every event (cheap); only the repaint is throttled
            self.ax.set_xlim(xlim0[0] - dx, xlim0[1] - dx)
            self.ax.set_ylim(ylim0[0] - dy, ylim0[1] - dy)
            self._redraw_pan_view()

    def on_release(self, event) -> None:
        was_panning = self.panning
        self.dragging = None
        self.panning = False
        if was_panning:
            self._redraw_pan_view(
                force=True
            )  # the last throttled frame may have been skipped
        else:
            self.fig.canvas.draw_idle()  # blitting never touches the stats panel's final state

    def on_scroll(self, event) -> None:
        if event.inaxes != self.ax or event.xdata is None or event.ydata is None:
            return
        zoom = 0.9 if event.button == "up" else 1.1
        xlim, ylim = self.ax.get_xlim(), self.ax.get_ylim()
        new_width, new_height = (xlim[1] - xlim[0]) * zoom, (ylim[1] - ylim[0]) * zoom
        relx = (xlim[1] - event.xdata) / (xlim[1] - xlim[0])
        rely = (ylim[1] - event.ydata) / (ylim[1] - ylim[0])
        self.ax.set_xlim(
            event.xdata - new_width * (1 - relx), event.xdata + new_width * relx
        )
        self.ax.set_ylim(
            event.ydata - new_height * (1 - rely), event.ydata + new_height * rely
        )
        self.fig.canvas.draw_idle()

    def on_resize(self, event) -> None:
        self._background = None  # a cached bitmap of the old size would be wrong
        self.fit_fonts()
        self.fig.canvas.draw_idle()

    def on_key(self, event) -> None:
        if event.key == "1":
            save_layout(SCRATCH_LAYOUT, self.positions())
            print(f"Saved layout to {os.path.basename(SCRATCH_LAYOUT)}")
        elif event.key == "2":
            self.load_from(SCRATCH_LAYOUT, "saved layout")
        elif event.key == "3":
            self.load_from(OPTIMIZER_LAYOUT, "optimizer result")
        elif event.key == "4":
            bundled = curated_layouts(self.n_balls)
            if bundled:
                self.load_from(bundled[0][1], f"best bundled layout ({bundled[0][0]}%)")
            else:
                print(f"No bundled layout for {self.n_balls} balls.")


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(
        description="Interactive snooker-D coverage viewer."
    )
    parser.add_argument("layout", nargs="?", help="layout (.npy) to start from")
    parser.add_argument(
        "--balls",
        type=int,
        default=DEFAULT_BALLS,
        help=f"number of balls when no layout is given (default {DEFAULT_BALLS})",
    )
    args = parser.parse_args(argv)

    layout = None
    n_balls = args.balls
    if args.layout:
        try:
            layout = load_layout(args.layout)
        except (OSError, ValueError) as error:
            parser.error(str(error))
        n_balls = len(layout)

    viewer = Viewer(n_balls, layout)  # keep a reference while the window is open
    plt.show()
    del viewer


if __name__ == "__main__":
    main()
