"""latte-heart: a classic heart, poured in close-up. A white porcelain cup on
its saucer stands on black marble with pale veins; a teaspoon lies beside it.
A steel pitcher comes in from the right and pours a round blob of milk into
the crema, then draws through it so the blob becomes a heart with a fine
tail; the pitcher lifts away and the heart holds, then slowly turns, softens
and sinks into the crema before the next pour. The art version lays a red
rose and a few coffee beans on the marble where the clock was."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coffee_kit as ck  # noqa: E402
import latte_kit as lk  # noqa: E402
from coffee_kit import M  # noqa: E402

SLUG = 'latte-heart'
N = 28
SETTLE = 22
META = {"title": "Latte Heart", "category": "everyday",
        "description": "A heart of steamed milk is poured into a latte in a white cup on black marble. "
                       "#coffee #latteart #pixelart"}

CUP = lk.Cup(31, 45, r=14.2, glaze='porcelain', lip_step=7.2, handle=-28, saucer=19.4)
DRINK = lk.Drink(CUP)
AXIS = (1, 0.35)

# The heart: standing on its point near the drink's lower edge, lobes up.
TIP, SX, SY = 9.6, 17.5, 16.0
BLOB_C = -1.2                 # where the round blob sits before the pull-through
BLOB_R = 8.2


def final_heart(U, V):
    sd = lk.heart(U, V, 0.0, TIP, SX, SY)
    top = TIP - 1.1 * SY
    notch = lk.capsule(U, V, [(0, top + 4.6), (0, top - 1)], 0.42)
    sd = lk.cut(sd, notch)
    tail = lk.capsule(U, V, [(0, TIP - 1.0), (0, TIP + 2.4)], 0.42)
    return lk.cover(np.minimum(sd, tail)), None


def blob(U, V, r, cy, k):
    a = np.arctan2(V - cy, U)
    return np.hypot(U, V - cy) - (r + 0.3 * np.sin(3 * a + k * 1.7))


def build(k):
    U, V = DRINK.U, DRINK.V
    cx, cy = DRINK.cx, DRINK.cy

    def at(p):
        return lambda d: lk.pitcher(d, p, AXIS, drink=DRINK)
    if k == 0:
        return np.zeros((64, 64)), None, None
    if k == 1:          # the pitcher comes in over the rim
        return np.zeros((64, 64)), None, at((cx + 12, cy - 3))
    if k <= 7:          # the blob grows where the milk goes in
        t = (k - 2) / 5
        r = 2.0 + (BLOB_R - 2.0) * t ** 0.75
        c = BLOB_C - 1.0 + 1.0 * t
        tip = (cx + 0.5, cy + c - r * 0.35 + (0.6 if k % 2 else 0.0))
        return lk.cover(blob(U, V, r, c, k)), None, at(tip)
    if k <= 10:         # the pull-through: down the middle, the blob turns into the heart
        a = (k - 7) / 3
        top = BLOB_C - BLOB_R
        pulled = blob(U, lk.drag(U, V, 0.0, top, TIP + 2, 2.5, 1.2, a), BLOB_R, BLOB_C, k)
        sd = (1 - a) * pulled + a * lk.heart(U, V, 0.0, TIP, SX, SY)
        y_now = top + (TIP + 2.4 - top) * a
        sd = np.minimum(sd, lk.capsule(U, V, [(0, top + 4), (0, y_now)], 0.42))
        m = final_heart(U, V)[0] if a >= 1.0 else lk.cover(sd)
        return m, None, at((cx, cy + y_now))
    m, _ = final_heart(U, V)
    return m, None, (at((cx + 15, cy + 9)) if k == 11 else None)     # k 11: the pitcher lifts away


def marble(v):
    """Black marble: near-black stone with soft grey clouding and a few jagged white veins
    that fork and fade, the clock's space left plain."""
    pl = v.back
    for y in range(64):
        for x in range(64):
            g = lk.smooth_noise(x, y, 71, 9.0) - 0.5
            amp = 0.25 if lk.quiet(v, x, y, 2) else 1.2
            pl.put(x, y, M('nero', 2.7 + amp * g, 0.8))
    veins = [  # control points, seed, brightness, how rough
        ([(-2, 2), (5, 14), (9, 24), (14, 32)], 1, 5.4, 0.28),
        ([(5, 14), (-2, 24)], 2, 3.6, 0.35),
        ([(66, 10), (58, 24), (60, 38), (54, 50), (58, 66)], 3, 5.0, 0.28),
        ([(60, 38), (66, 46)], 4, 3.4, 0.35),
        ([(-2, 36), (4, 40), (9, 39)], 5, 3.0, 0.4),
        ([(54, 50), (48, 66)], 6, 3.2, 0.35),
    ]
    if v.art:
        veins += [([(5, 14), (18, 15), (30, 16), (42, 8), (58, 24)], 7, 4.2, 0.25),
                  ([(30, 16), (34, 26)], 8, 3.0, 0.35)]
    for ctrl, seed, st, rough in veins:
        px = lk.walk(lk.crack(ctrl, seed, rough * 0.55, 3), 0.4)
        for j, (x, y) in enumerate(px):
            if lk.quiet(v, x, y, 1) or not (0 <= x < 64 and 0 <= y < 64):
                continue
            fade = lk.smooth_noise(j, seed, 73, 9.0)
            s = st - 2.4 * (1 - fade) ** 2
            pl.put(x, y, M('vein', s, 0.8))
            if fade > 0.62:                           # where the vein is strongest it glows a little
                for (dx, dy) in ((1, 0), (0, 1), (-1, 0)):
                    q = pl.get(x + dx, y + dy)
                    if q and q[1] == 'nero' and not lk.quiet(v, x + dx, y + dy, 1):
                        pl.put(x + dx, y + dy, M('nero', q[2] + 1.6, 0.8))


def spoon(v, bowl, end):
    """A teaspoon lying on the stone: its bowl at `bowl`, the handle running out to `end`,
    and its shadow down and to the right."""
    pl = v.base
    x0, y0 = bowl
    L = math.hypot(end[0] - x0, end[1] - y0)
    ux, uy = (end[0] - x0) / L, (end[1] - y0) / L
    pts = {}
    for y in range(int(min(y0, end[1])) - 4, int(max(y0, end[1])) + 5):
        for x in range(int(min(x0, end[0])) - 4, int(max(x0, end[0])) + 5):
            rx, ry = x - x0, y - y0
            t = rx * ux + ry * uy
            n = -rx * uy + ry * ux
            if math.hypot(t / 3.3, n / 2.3) <= 1.0:
                lit = -(rx + ry)
                st = 7.6 if lit > 1.5 else 3.6 if lit < -1.5 else 5.0
                if math.hypot(t / 1.8, n / 1.1) <= 1.0:
                    st = 3.0 if lit > 0 else 6.4               # the hollow: lit on its far side
                pts[(x, y)] = st
    for i in range(3, int(L) + 1):
        x, y = int(round(x0 + ux * i)), int(round(y0 + uy * i))
        pts[(x, y)] = 7.2
        if i > L - 4:
            pts[(int(round(x - uy)), int(round(y + ux)))] = 4.6
    for (x, y) in pts:
        q = (x + 1, y + 2)
        b = v.back.get(*q)
        if q not in pts and b:
            v.back.put(q[0], q[1], M(b[1], b[2] - 1.5, b[3]))
    for (x, y), st in pts.items():
        pl.put(x, y, M('chrome', st, 0.8))


def rose(v, cx, cy):
    """A red rose lying on the stone, seen from above, its stem and two leaves running off
    to the right."""
    pl = v.base
    for i in range(14):
        x = int(round(cx + 4 + i * 0.95))
        y = int(round(cy + 2 + i * 0.5))
        pl.put(x, y, M('leaf', 4.6 if i % 3 else 5.6, 0.8))
        pl.put(x, y + 1, M('leaf', 2.6, 0.5))
    for (lx, ly, flip) in ((cx + 8, cy + 3, -1), (cx + 13, cy + 6, 1)):
        for (dx, dy, st) in ((0, 0, 5.4), (1, 0, 6.2), (2, 0, 5.4), (1, -1 * flip, 4.6), (2, -1 * flip, 5.8),
                             (3, -1 * flip, 4.4), (3, -2 * flip, 4.0)):
            pl.put(lx + dx, ly + dy, M('leaf', st, 0.8))
    for y in range(cy - 5, cy + 6):
        for x in range(cx - 5, cx + 6):
            r = math.hypot(x - cx, y - cy)
            if r > 4.6:
                continue
            a = math.atan2(y - cy, x - cx)
            f = -math.cos(a + math.pi / 4)
            swirl = math.sin(2 * a + r * 1.9)
            st = 4.4 + 1.6 * (r / 4.6) + 1.3 * swirl + 0.8 * f
            if r < 1.3:
                st = 2.6
            pl.put(x, y, M('rose', st, 0.8))


def paint(v):
    v.lights.append(lk.daylight(0.9))
    marble(v)
    CUP.draw(v)
    spoon(v, (9, 52), (2, 63))
    if v.art:
        rose(v, 19, 12)
        for (x, y, f) in ((40, 6, False), (46, 12, True), (38, 16, False), (50, 19, False), (31, 7, True),
                          (14, 21, True)):
            lk.bean(v, x, y, f)
    v.anim('pour', lk.pour_frames(DRINK, N, build, final_heart, SETTLE))


if __name__ == '__main__':
    ck.build(SLUG, paint, META, n=N, speed_ms=150)
