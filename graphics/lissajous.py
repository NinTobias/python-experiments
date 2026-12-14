"""Draw a curve point by point with turtle graphics.

    python lissajous.py

The default curve is
    x = A * cos(pi*t) * cos(t)        y = A * cos(sqrt(2)*t) * sin(t)
sampled at whole numbers t = 1, 2, 3, ...  Because pi and sqrt(2) are irrational
the points never repeat and slowly fill a disc.  `classic` draws a regular
Lissajous figure instead.
"""
from __future__ import annotations

import math


def fancy(t: float, size: float = 200) -> tuple[float, float]:
    return (math.cos(t * math.pi) * math.cos(t) * size,
            math.cos(t * math.sqrt(2)) * math.sin(t) * size)


def classic(t: float, a: int = 1, b: int = 2, delta: float = math.pi / 2,
            width: float = 200, height: float = 300) -> tuple[float, float]:
    """Lissajous figure x = W*sin(a*t + delta), y = H*sin(b*t)."""
    return width * math.sin(a * t + delta), height * math.sin(b * t)


def draw(curve=fancy, points: int = 10_000, step: float = 1.0, color: str = "#AA00AA") -> None:
    import turtle

    screen = turtle.Screen()
    screen.bgcolor("#FFFFFF")
    screen.tracer(0)  # draw off-screen and refresh in batches: much faster
    pen = turtle.Turtle()
    pen.hideturtle()
    pen.pensize(3)
    pen.color(color)
    pen.penup()

    for i in range(1, points + 1):
        pen.goto(*curve(i * step))
        pen.pendown()
        if i % 100 == 0:
            screen.update()
    screen.update()
    screen.mainloop()


if __name__ == "__main__":
    draw(curve=classic)
