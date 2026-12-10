"""latte-tulip: a stacked tulip, poured in close-up. A sage-glazed cup
stands on dark slate beside a paper sugar packet. The pitcher comes in from
the right and pushes four blobs of milk into the crema, one above the other:
each new blob presses into the one before and bends it into a bowl around
itself, and the last stays a small round head. Then the pitcher cuts down
through them all, which notches each bowl and draws a fine stem below. It
lifts away, the tulip holds, then turns a little, softens and sinks into the
crema. The art version lays a pink tulip and two sugar cubes on the slate
where the clock was."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coffee_kit as ck  # noqa: E402
import latte_kit as lk  # noqa: E402
from coffee_kit import M  # noqa: E402

SLUG = 'latte-tulip'
N = 30
SETTLE = 24
META = {"title": "Latte Tulip", "category": "everyday",
        "description": "Four pushes of steamed milk stack into a tulip in a latte in a sage cup on slate. "
                       "#coffee #latteart #pixelart"}

CUP = lk.Cup(31, 44, r=14.4, glaze='sage', lip_step=6.4, handle=212)
DRINK = lk.Drink(CUP)
AXIS = (1, 0.25)

# The pushes, first to last: centre down the cup's middle and radius. Each bends the one before into a bowl.
BLOBS = [(4.0, 9.4), (-0.6, 7.6), (-4.8, 5.8), (-8.4, 4.0)]
GAP = 1.25
TOP = BLOBS[-1][0] - BLOBS[-1][1]
BOT = BLOBS[0][0] + BLOBS[0][1]
# Frame by frame: how big each push has grown (0: not poured yet).
GROWTH = {2: (0.4,), 3: (0.72,), 4: (1.0,),
          5: (1.0, 0.45), 6: (1.0, 0.8), 7: (1.0, 1.0),
          8: (1.0, 1.0, 0.55), 9: (1.0, 1.0, 1.0),
          10: (1.0, 1.0, 1.0, 0.6), 11: (1.0, 1.0, 1.0, 1.0)}


def stack(U, V, grown):
    sd = None
    for j, g in enumerate(grown):
        c, r = BLOBS[j]
        dj = lk.circle(U, V, 0, c, r * g)
        if j + 1 < len(grown):
            c2, r2 = BLOBS[j + 1]
            dj = lk.cut(dj, lk.circle(U, V, 0, c2, r2 * grown[j + 1]), GAP)
        sd = dj if sd is None else np.minimum(sd, dj)
    return sd


def pulled(U, V, reach):
    Vd = lk.drag(U, V, 0.0, TOP - 1, BOT + 2, 2.0, 1.3, reach, top_width=0.8)
    sd = stack(U, Vd, (1.0,) * len(BLOBS))
    y_now = TOP + 2 + (BOT + 2.4 - TOP - 2) * reach
    if reach > 0:
        sd = np.minimum(sd, lk.capsule(U, V, [(0, TOP + 2), (0, y_now)], 0.42))
    return sd, y_now


def final(U, V):
    sd, _ = pulled(U, V, 1.0)
    return lk.cover(sd, 0.35), None


def build(k):
    U, V = DRINK.U, DRINK.V
    cx, cy = DRINK.cx, DRINK.cy

    def at(p):
        return lambda d: lk.pitcher(d, p, AXIS, drink=DRINK)
    if k == 0:
        return np.zeros((64, 64)), None, None
    if k == 1:
        return np.zeros((64, 64)), None, at((cx + 13, cy + 4))
    if k in GROWTH:     # the pushes
        grown = GROWTH[k]
        c, r = BLOBS[len(grown) - 1]
        tip = (cx + (0.5 if k % 2 else -0.5), cy + c - r * grown[-1] * 0.35)
        return lk.cover(stack(U, V, grown), 0.35), None, at(tip)
    if k <= 13:         # the cut, down the middle
        sd, y_now = pulled(U, V, (k - 11) / 2)
        return lk.cover(sd, 0.35), None, at((cx, cy + y_now))
    m, _ = final(U, V)
    return m, None, (at((cx + 16, cy + 12)) if k == 14 else None)     # k 14: the pitcher lifts away


def slate(v):
    """Dark slate: matte blue-grey stone in faint layers, a few pale cleavage lines and
    a chipped edge, quiet around the clock."""
    pl = v.back
    for y in range(64):
        for x in range(64):
            f = lk.calm_fade(v, x, y)
            layer = (lk.smooth_noise(x * 0.25, y * 1.6, 101, 2.5) - 0.5) * 0.9
            grain = (lk.noise(x, y, 102) - 0.5) * 0.35
            pl.put(x, y, M('slate', 3.0 + 0.15 * layer + f * (layer * 0.7 + grain), 0.8))
    lines = [([(-1, 30), (6, 31), (12, 29)], 1, 5.2), ([(51, 27), (58, 29), (65, 28)], 2, 4.8),
             ([(48, 60), (56, 58), (65, 59)], 3, 4.4), ([(-1, 44), (4, 45)], 4, 4.4)]
    if v.art:
        lines += [([(-1, 12), (9, 14), (18, 13)], 5, 4.6), ([(46, 3), (56, 5), (65, 4)], 6, 4.4)]
    for ctrl, seed, st in lines:
        for j, (x, y) in enumerate(lk.walk(lk.crack(ctrl, seed, 0.12, 3))):
            if 0 <= x < 64 and 0 <= y < 64 and not lk.quiet(v, x, y, 1):
                pl.put(x, y, M('slate', st - 1.6 * (j % 5 == 4), 0.8))
                q = pl.get(x, y + 1)
                if q and q[1] == 'slate':
                    pl.put(x, y + 1, M('slate', q[2] - 0.9, 0.8))


def sugar_packet(v, x0, y0, w=8, h=12, tilt=0.3):
    """A paper sugar packet lying flat, turned a little: white paper with crimped ends, a
    terracotta band printed across it with a white mark, and its shadow."""
    pl = v.base
    pts = {}
    ca, sa = math.cos(tilt), math.sin(tilt)
    for y in range(y0 - 4, y0 + h + 5):
        for x in range(x0 - 4, x0 + w + 5):
            u = (x - x0) * ca + (y - y0) * sa
            t = -(x - x0) * sa + (y - y0) * ca
            if 0 <= u < w and 0 <= t < h:
                pts[(x, y)] = (u, t)
    for (x, y) in pts:
        for q in ((x + 1, y + 2), (x + 1, y + 1)):
            b = v.back.get(*q)
            if q not in pts and b and b[1] == 'slate':
                v.back.put(q[0], q[1], M('slate', 1.4, b[3]))
    for (x, y), (u, t) in pts.items():
        if t < 1.5 or t > h - 1.5:
            st = 7.8 if (int(u) + int(t)) % 2 else 6.2                    # crimped ends
            pl.put(x, y, M('paper', st, 0.8))
        elif 4.0 <= t <= 7.6:
            mark = 2.5 <= u <= w - 3.5 and 5.2 <= t <= 6.4
            pl.put(x, y, M('paper', 8.8, 0.8) if mark else M('terracotta', 6.6 if t < 5.4 else 5.6, 0.8))
        else:
            pl.put(x, y, M('paper', 9.0 - (1.4 if u > w - 1.4 else 0.0) - (0.6 if u < 0.8 else 0.0), 0.8))


def tulip_flower(v, bx, by):
    """A cut pink tulip lying on the slate, pointing left: a closed cup of three petals with
    pointed tips at (bx, by), its stem running away to the right with one long leaf."""
    pl = v.base
    L = 9
    for i in range(18):                                   # the stem
        x, y = bx + L + i, by + int(i * 0.3)
        pl.put(x, y, M('leaf', 6.2 if i % 4 else 7.0, 0.8))
        pl.put(x, y + 1, M('leaf', 3.4, 0.5))
    for i in range(14):                                   # the leaf, alongside the stem
        x = bx + L + 3 + i
        half = 1.7 * math.sin(math.pi * i / 13)
        yc = by - 2 + i * 0.2 - 0.8 * half
        for y in range(int(math.floor(yc - half)), int(math.ceil(yc + half)) + 1):
            if abs(y - yc) <= half + 0.25:
                pl.put(x, y, M('leaf', 5.2 + (1.4 if y < yc else -0.6), 0.8))
    for x in range(bx, bx + L + 1):                       # the bloom
        u = (x - bx) / L                                  # 0 at the petal tips .. 1 at the stem
        half = 3.3 * math.sin(math.pi * (0.18 + 0.82 * u)) ** 0.6 if u < 0.98 else 1.0
        for y in range(by - 4, by + 5):
            dy = y - by
            if abs(dy) > half + 0.2:
                continue
            if u < 0.25:                                  # three pointed tips at the open end
                if (abs(dy) < 1.0 and u < 0.12) or (1.2 < abs(dy) < 2.2 and u < 0.2):
                    continue
            seam = abs(abs(dy) - 1.4 * (1 - u * 0.6)) < 0.45 and 0.15 < u < 0.85
            st = 8.0 - 0.9 * (dy + 3) / 3 - (1.8 if seam else 0.0) - (1.0 if abs(dy) > half - 0.8 else 0.0)
            pl.put(x, y, M('rose', st, 0.8))


def sugar_cube(pl, x, y):
    for (dx, dy, st) in ((0, 0, 9.0), (1, 0, 8.4), (2, 0, 7.6), (0, 1, 8.2), (1, 1, 7.8), (2, 1, 6.6),
                         (0, 2, 7.4), (1, 2, 6.4), (2, 2, 5.6)):
        pl.put(x + dx, y + dy, M('paper', st, 0.8))


def paint(v):
    v.lights.append(lk.daylight(0.9))
    slate(v)
    CUP.draw(v)
    sugar_packet(v, 5, 46)
    if v.art:
        tulip_flower(v, 17, 11)
        sugar_cube(v.base, 48, 8)
        sugar_cube(v.base, 44, 15)
    v.anim('pour', lk.pour_frames(DRINK, N, build, final, SETTLE))


if __name__ == '__main__':
    ck.build(SLUG, paint, META, n=N, speed_ms=150)
