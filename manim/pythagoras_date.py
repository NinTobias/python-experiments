"""Vertical (9:16) manim animation: a date that is a Pythagorean triple.

Shows 24.10.26 as the triple 10, 24, 26 (10^2 + 24^2 = 26^2) with the three
squares on a right triangle, then explains that it is the last such date this
century and when the next one comes.  The video text itself is German.

    manim -qh pythagoras_date.py PythagorasDatum

The script sets the 1080x1920 portrait format itself.  The year is always the
hypotenuse (day^2 + month^2 = year^2); the dates in the video can be checked
with math/pythagorean_dates.py.

Requires manim (Community Edition) and its system dependencies (ffmpeg, Cairo, Pango).
"""
from manim import *
import numpy as np

# ---------- Portrait format for Instagram (9:16, 1080x1920) ----------
config.pixel_width = 1080
config.pixel_height = 1920
config.frame_width = 9
config.frame_height = 16
config.background_color = "#0f172a"

BLAU, GRUEN, ROT, GELB, GRAU = "#60a5fa", "#4ade80", "#f87171", "#facc15", "#94a3b8"


def txt(s, size=40, color=WHITE):
    """Centered multi-line text that is guaranteed to fit the portrait frame."""
    zeilen = [Text(z, font_size=size * 1.25, color=color) for z in s.split("\n")]
    t = VGroup(*zeilen).arrange(DOWN, buff=0.18)
    if t.width > 8.2:
        t.scale_to_fit_width(8.2)
    return t


def gleichung(teile, size=44):
    """Equation built from (text, color) pairs, each piece colored separately."""
    g = VGroup(
        *[Text(t, font_size=size * 1.2, color=c) for t, c in teile]
    ).arrange(RIGHT, buff=0.25)
    if g.width > 8.2:
        g.scale_to_fit_width(8.2)
    return g


def haken():
    h = VMobject(color=GELB, stroke_width=12)
    h.set_points_as_corners(
        [np.array([-0.3, 0.0, 0]), np.array([-0.1, -0.25, 0]), np.array([0.35, 0.3, 0])]
    )
    return h


def figur(h, v, k, s, mitte, seitenlabels=True):
    """Right triangle (legs: h horizontal, v vertical; hypotenuse k) with the
    three squares on its sides. s = scale, mitte = center (x, y)."""
    off = np.array([mitte[0], mitte[1], 0]) - np.array([h * s / 2, v * s / 2, 0])

    def P(x, y):
        return np.array([x * s, y * s, 0]) + off

    C, B, A = P(0, 0), P(h, 0), P(0, v)
    dreieck = Polygon(C, B, A, color=WHITE, stroke_width=4)
    winkel = RightAngle(Line(C, B), Line(C, A), length=0.2, quadrant=(1, 1))

    sq_h = Polygon(C, B, P(h, -h), P(0, -h), color=BLAU, fill_opacity=0.35, stroke_width=3)
    sq_v = Polygon(C, A, P(-v, v), P(-v, 0), color=GRUEN, fill_opacity=0.35, stroke_width=3)
    sq_k = Polygon(B, A, P(v, v + h), P(h + v, h), color=ROT, fill_opacity=0.35, stroke_width=3)

    def flaeche(sq, zahl, farbe, seite):
        fs = int(np.clip(seite * s * 26, 22, 48))
        return Text(str(zahl), font_size=fs, color=farbe).move_to(sq.get_center())

    flaechen = VGroup(
        flaeche(sq_v, v * v, GRUEN, v),
        flaeche(sq_h, h * h, BLAU, h),
        flaeche(sq_k, k * k, ROT, k),
    )

    labels = None
    if seitenlabels:
        lab_h = Text(str(h), font_size=36, color=BLAU).next_to(P(h * 0.25, 0), UP, buff=0.08)
        lab_v = Text(str(v), font_size=36, color=GRUEN).next_to(P(0, v / 2), RIGHT, buff=0.12)
        inward = -np.array([v, h, 0]) / k
        lab_k = Text(str(k), font_size=36, color=ROT).move_to((A + B) / 2 + inward * 0.32)
        labels = (lab_h, lab_v, lab_k)

    return dreieck, winkel, VGroup(sq_v, sq_h, sq_k), flaechen, labels


class PythagorasDatum(Scene):
    def construct(self):
        self.einfuehrung()
        self.datum()
        self.besonderheit()
        self.naechstes_mal()

    def clear(self):
        self.play(FadeOut(*self.mobjects), run_time=0.8)

    # ---------- 1. What is a Pythagorean triple? ----------
    def einfuehrung(self):
        titel = txt("Was ist ein\npythagoreisches\nZahlentripel?", 54, GELB).move_to(UP * 4.5)
        t1 = txt("Drei natürliche Zahlen a, b, c,\ndie zusammen diese\nGleichung erfüllen:", 36)
        t1.move_to(UP * 1.7)
        g = gleichung([("a²", GRUEN), ("+", WHITE), ("b²", BLAU), ("=", WHITE), ("c²", ROT)], 80)
        g.move_to(DOWN * 0.3)
        t2 = txt("Das bekannteste Beispiel:", 36, GRAU).move_to(DOWN * 1.7)
        g2 = gleichung([("3²", GRUEN), ("+", WHITE), ("4²", BLAU), ("=", WHITE), ("5²", ROT)], 56)
        g2.move_to(DOWN * 2.8)
        g3 = gleichung([("9", GRUEN), ("+", WHITE), ("16", BLAU), ("=", WHITE), ("25", ROT)], 56)
        g3.move_to(DOWN * 3.9)

        self.play(Write(titel), run_time=1.5)
        self.wait(0.5)
        self.play(FadeIn(t1, shift=UP * 0.3))
        self.play(Write(g))
        self.wait(1.5)
        self.play(FadeIn(t2))
        self.play(Write(g2))
        self.play(Write(g3))
        self.wait(2)
        self.clear()

    # ---------- 2. Today's date ----------
    def datum(self):
        kopf = txt("Heute, am 24. Oktober 2026", 36, GRAU).move_to(UP * 5.0)
        a = Text("24", font_size=110, color=BLAU)
        p1 = Text(".", font_size=110)
        b = Text("10", font_size=110, color=GRUEN)
        p2 = Text(".", font_size=110)
        c = Text("26", font_size=110, color=ROT)
        datum = VGroup(a, p1, b, p2, c).arrange(RIGHT, buff=0.15, aligned_edge=DOWN)
        datum.move_to(UP * 2.8)
        caps = VGroup(
            Text("Tag", font_size=36, color=BLAU).next_to(a, DOWN, buff=0.3),
            Text("Monat", font_size=36, color=GRUEN).next_to(b, DOWN, buff=0.3),
            Text("Jahr", font_size=36, color=ROT).next_to(c, DOWN, buff=0.3),
        )

        self.play(FadeIn(kopf, shift=DOWN * 0.2))
        self.play(Write(datum), run_time=1.5)
        self.play(FadeIn(caps))
        self.wait(1.5)
        self.play(FadeOut(kopf), FadeOut(caps), FadeOut(p1), FadeOut(p2))

        dreieck, winkel, squares, flaechen, (lab_h, lab_v, lab_k) = figur(
            24, 10, 26, 0.15, (0, 1.5)
        )
        self.play(
            Create(dreieck),
            Create(winkel),
            ReplacementTransform(a, lab_h),
            ReplacementTransform(b, lab_v),
            ReplacementTransform(c, lab_k),
            run_time=2,
        )
        self.play(FadeIn(squares), run_time=1.5)
        self.play(Write(flaechen))
        self.wait(0.5)

        eq1 = gleichung(
            [("10²", GRUEN), ("+", WHITE), ("24²", BLAU), ("=", WHITE), ("26²", ROT)], 46
        ).move_to(DOWN * 3.6)
        eq2 = gleichung(
            [("100", GRUEN), ("+", WHITE), ("576", BLAU), ("=", WHITE), ("676", ROT)], 46
        ).move_to(DOWN * 4.7)
        check = haken().next_to(eq2, RIGHT, buff=0.4)

        self.play(Write(eq1))
        self.play(Write(eq2))
        self.play(Create(check))
        self.wait(2.5)
        self.clear()

    # ---------- 3. The last time this century ----------
    def besonderheit(self):
        c1 = txt("Das ist das\nletzte Mal in\ndiesem Jahrhundert!", 56, GELB).move_to(UP * 4.0)
        c2 = txt(
            "Bis zum Jahr 2100 gibt es kein\nweiteres Datum TT.MM.JJ,\ndas ein Tripel bildet.",
            34,
        ).move_to(UP * 0.9)
        c3 = txt("Das vorherige war am 24.07.25:\n24² + 7² = 25²", 30, GRAU).move_to(DOWN * 2.0)

        self.play(Write(c1), run_time=1.5)
        self.wait(0.5)
        self.play(FadeIn(c2, shift=UP * 0.3))
        self.wait(2.5)
        self.play(FadeIn(c3))
        self.wait(2.5)
        self.clear()

    # ---------- 4. The next time ----------
    def naechstes_mal(self):
        n1 = txt("Das nächste Mal:", 44, GRAU).move_to(UP * 5.2)
        n2 = txt("4. März 2105", 72, GELB).move_to(UP * 3.8)
        n3 = txt("04.03.05", 48).move_to(UP * 2.5)
        n4 = gleichung(
            [("4²", BLAU), ("+", WHITE), ("3²", GRUEN), ("=", WHITE), ("5²", ROT)], 44
        ).move_to(UP * 1.3)
        dreieck, winkel, squares, flaechen, _ = figur(4, 3, 5, 0.35, (0, -1.6), seitenlabels=False)
        n5 = txt("Und 24.10.26 kehrt\nim Jahr 2126 wieder.", 30, GRAU).move_to(DOWN * 4.5)

        self.play(FadeIn(n1))
        self.play(Write(n2), run_time=1.5)
        self.play(FadeIn(n3))
        self.play(Write(n4))
        self.play(Create(dreieck), Create(winkel), FadeIn(squares), run_time=1.5)
        self.play(Write(flaechen))
        self.wait(1.5)
        self.play(FadeIn(n5))
        self.wait(3)