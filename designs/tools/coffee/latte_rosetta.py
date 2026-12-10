"""latte-rosetta: a rosetta, poured in close-up. A speckled cream stoneware
cup stands on a walnut table beside a chocolate-chip cookie. The pitcher
comes in from the right and wiggles from the far side of the cup back toward
the middle, leaving leaf after leaf of milk stacked up the crema; it drops a
small heart at the top and pulls straight through, which turns the curved
leaves into a fern of Vs along a fine stem. The pitcher lifts away, the
rosetta holds, then turns a little, softens and sinks into the crema. The
art version adds a notebook with a pencil and a few beans where the clock
was."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coffee_kit as ck  # noqa: E402
import latte_kit as lk  # noqa: E402
from coffee_kit import M  # noqa: E402

SLUG = 'latte-rosetta'
N = 30
SETTLE = 24
META = {"title": "Latte Rosetta", "category": "everyday",
        "description": "A rosetta of steamed milk is poured leaf by leaf into a latte on a walnut table. "
                       "#coffee #latteart #pixelart"}

CUP = lk.Cup(32, 44, r=14.6, glaze='ceramic', lip_step=6.8, handle=205, speckle=0.10)
DRINK = lk.Drink(CUP)

BOTTOM, TOP = 12.5, -10.5            # the rosetta's wide end and its tip, down the cup's middle
PATH = [(0.0, BOTTOM), (0.0, TOP)]
LENGTH = BOTTOM - TOP
WIDTH = lk.leaf_width(11.5, 0.42, 1.2)
SPACING, CURVE, SCALLOP = 4.0, 0.07, 0.45
AXIS = (1, 0.2)


def leaves(U, V, upto=None):
    return lk.rosetta(U, V, PATH, WIDTH, SPACING, CURVE, SCALLOP, upto=upto, line=0.6)


def pulled(U, V, reach, head=2.3):
    """The leaves and the small heart at the top, pulled through as far as `reach`, and the stem it leaves."""
    Vd = lk.drag(U, V, 0.0, TOP - 2, BOTTOM + 2, 2.0, 1.4, reach, top_width=0.84)
    sd = np.minimum(leaves(U, Vd), lk.circle(U, Vd, 0, TOP + 0.3, head))
    y_now = TOP + 1 + (BOTTOM + 2.2 - TOP - 1) * reach
    if reach > 0:
        sd = np.minimum(sd, lk.capsule(U, V, [(0, TOP + 1), (0, y_now)], 0.42))
    return sd, y_now


def final(U, V):
    sd, _ = pulled(U, V, 1.0)
    return lk.cover(sd), None


def build(k):
    U, V = DRINK.U, DRINK.V
    cx, cy = DRINK.cx, DRINK.cy

    def at(p):
        return lambda d: lk.pitcher(d, p, AXIS, drink=DRINK)
    if k == 0:
        return np.zeros((64, 64)), None, None
    if k == 1:
        return np.zeros((64, 64)), None, at((cx + 13, cy + 6))
    if k <= 10:         # the wiggle: leaves stack up from the far side toward the tip
        upto = 3.0 + (LENGTH - 2.0) * ((k - 2) / 8) ** 0.9
        w = float(WIDTH(np.array(min(1.0, upto / LENGTH))))
        tip = (cx + (0.4 * w if k % 2 else -0.4 * w), cy + BOTTOM - upto + 1)
        return lk.cover(leaves(U, V, upto)), None, at(tip)
    if k == 11:         # the small heart dropped at the top
        sd = np.minimum(leaves(U, V), lk.circle(U, V, 0, TOP + 0.6, 2.0))
        return lk.cover(sd), None, at((cx, cy + TOP))
    if k <= 13:         # the pull-through, down the middle
        sd, y_now = pulled(U, V, (k - 11) / 2)
        return lk.cover(sd), None, at((cx, cy + y_now))
    m, _ = final(U, V)
    return m, None, (at((cx + 16, cy + 12)) if k == 14 else None)     # k 14: the pitcher lifts away


SEAMS = (2, 47)


def walnut(v):
    """Walnut planks running across, oiled: long grain streaks and a darker figure that
    fade out around the clock; dark joints."""
    pl = v.back
    for y in range(64):
        plank = sum(1 for s in SEAMS if s <= y)
        tone = 3.3 + (lk.noise(plank, 0, 81) - 0.5) * 0.8
        for x in range(64):
            if y in SEAMS and not lk.quiet(v, x, y, 0):
                pl.put(x, y, M('walnut', 1.2, 0.4))
                continue
            f = lk.calm_fade(v, x, y)
            wave = math.sin(x * 0.16 + y * 0.9 + 2.0 * lk.smooth_noise(x, y, 83, 8.0))
            figure = (lk.smooth_noise(x * 0.35, y * 2.2, 84, 3.0) - 0.5) * 1.4
            st = tone + f * (0.45 * wave * (lk.smooth_noise(x, y, 85, 10.0) > 0.45) + figure)
            pl.put(x, y, M('walnut', st, 0.8))


def cookie(v, cx, cy, r=6.3):
    """A chocolate-chip cookie: a golden-brown round with a darker cracked rim, chips
    pressed into it, crumbs beside it, and its shadow."""
    pl = v.base
    pts = {}
    for y in range(int(cy - r) - 1, int(cy + r) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            a = math.atan2(y - cy, x - cx)
            rr = r + 0.45 * math.sin(5 * a + 1.3) + 0.3 * math.sin(9 * a)
            d = math.hypot(x - cx, y - cy)
            if d <= rr:
                pts[(x, y)] = (d, rr, a)
    for (x, y) in pts:
        q = (x + 1, y + 2)
        b = v.back.get(*q)
        if q not in pts and b:
            v.back.put(q[0], q[1], M(b[1], b[2] - 1.6, b[3]))
    for (x, y), (d, rr, a) in pts.items():
        f = -math.cos(a + math.pi / 4)
        st = 5.4 + 0.9 * (lk.smooth_noise(x, y, 91, 2.5) - 0.5)
        if d > rr - 1.2:
            st = 4.2 + 1.0 * f
        if lk.noise(x, y, 92) < 0.08:
            st -= 1.4                                   # a crack in the top
        pl.put(x, y, M('pastry', st, 0.8))
    for (dx, dy) in ((-3, -2), (1, -3), (2, 1), (-2, 2), (-1, -1), (4, -1), (0, 4)):
        pl.put(cx + dx, cy + dy, M('coffee', 3.6, 0.6))
        pl.put(cx + dx + 1, cy + dy, M('coffee', 2.2, 0.5))
    for (x, y) in ((cx + 8, cy - 3), (cx + 7, cy + 4), (cx - 1, cy - 9)):
        pl.put(x, y, M('pastry', 4.6, 0.8))


def notebook(v, x0, y0):
    """A small notebook open on the table, a rosetta sketched on its right page, and a pencil across it."""
    pl = v.base
    w, h = 9, 13
    for side in (0, 1):
        for y in range(y0, y0 + h):
            for x in range(x0 + side * w, x0 + side * w + w):
                lx, ly = x - x0 - side * w, y - y0
                edge = ly in (0, h - 1) or (side == 0 and lx == 0) or (side == 1 and lx == w - 1)
                gutter = (side == 0 and lx == w - 1) or (side == 1 and lx == 0)
                st = 5.0 if edge else 5.6 if gutter else (7.4 if side == 0 else 6.8)
                if side == 0 and 2 <= lx <= w - 3 and ly % 2 == 1 and 2 <= ly <= h - 3:
                    st = 5.4                              # lines of writing
                pl.put(x, y, M('paper', st, 0.8))
    sx, sy = x0 + w + 4, y0 + 2
    for i in range(9):                                    # the sketch: a stem and leaves in pencil
        pl.put(sx, sy + i, M('graphite', 5.0, 0.6))
        if i % 2 == 1 and 1 <= i <= 7:
            spread = 1 + (i >= 5)
            pl.put(sx - spread, sy + i - 1, M('graphite', 5.4, 0.6))
            pl.put(sx + spread, sy + i - 1, M('graphite', 5.4, 0.6))
    for i in range(16):                                   # the pencil
        x, y = x0 + 2 + i, y0 + h + 2 - i // 3
        st = 7.0 if i > 2 else 0.0
        if i <= 1:
            pl.put(x, y, M('graphite', 2.0 if i == 0 else 7.0, 0.6))
            continue
        if i == 2:
            pl.put(x, y, M('pastry', 7.4, 0.8))
            continue
        if i >= 14:
            pl.put(x, y, M('rose', 7.0, 0.8))
            continue
        if i == 13:
            pl.put(x, y, M('chrome', 6.6, 0.8))
            continue
        pl.put(x, y, M('honey', st, 0.8))
        pl.put(x, y + 1, M('honey', 4.6, 0.6))


def paint(v):
    v.lights.append(lk.daylight(0.9))
    walnut(v)
    CUP.draw(v)
    cookie(v, 8, 56)
    if v.art:
        notebook(v, 15, 6)
        for (x, y, f) in ((43, 8, False), (48, 14, True), (40, 18, False), (51, 6, True)):
            lk.bean(v, x, y, f)
    v.anim('pour', lk.pour_frames(DRINK, N, build, final, SETTLE))


if __name__ == '__main__':
    ck.build(SLUG, paint, META, n=N, speed_ms=150)
