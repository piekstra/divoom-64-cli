"""latte-swan: a swan, poured in close-up. A terracotta cup, glazed cream
inside, stands on indigo linen beside two cinnamon sticks. The pitcher comes
in from the right and wiggles a rosetta along a curve, from the raised wing's
tip down to the swan's body, so the leaves fan out like feathers; then it
draws a thin line up from the body in an S for the neck, drops a small round
head at the top and pulls it out into a beak. The pitcher lifts away, the
swan holds, then turns a little, softens and sinks into the crema. The art
version lays a white feather and two star anise on the linen where the clock
was."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coffee_kit as ck  # noqa: E402
import latte_kit as lk  # noqa: E402
from coffee_kit import M  # noqa: E402

SLUG = 'latte-swan'
N = 32
SETTLE = 26
META = {"title": "Latte Swan", "category": "everyday",
        "description": "A swan of steamed milk, a rosetta wing and a curved neck, is poured into a latte "
                       "in a terracotta cup. #coffee #latteart #pixelart"}

CUP = lk.Cup(31, 44, r=14.4, glaze='terracotta', lip_step=5.8, handle=148, inner='ceramic')
DRINK = lk.Drink(CUP)
AXIS = (1, 0.35)

# The swan in its own coordinates (facing left), placed in the cup at OFFSET and SCALE.
SCALE, OFFSET = 0.94, (0.6, 0.6)
WING = lk.spline([(8.0, -7.5), (8.0, -1.5), (4.8, 4.6), (0.0, 9.4)], 0.3)       # from the wing's tip to the body
WING_W = lk.leaf_width(6.6, 0.3, 0.8, 0.8)
NECK = lk.spline([(-1.0, 10.0), (-6.0, 7.5), (-8.0, 2.0), (-7.0, -4.0), (-3.0, -8.0), (-3.0, -11.0)], 0.3)
NECK_R = (1.5, 0.85)
HEAD, HEAD_R = (-5.6, -11.2), 2.1
BEAK = (-8.6, -9.2)
WING_LEN, NECK_LEN = lk.path_length(WING), lk.path_length(NECK)


def local(U, V):
    return (U - OFFSET[0]) / SCALE, (V - OFFSET[1]) / SCALE


def panel(p):
    return (DRINK.cx + OFFSET[0] + SCALE * p[0], DRINK.cy + OFFSET[1] + SCALE * p[1])


def wing(Us, Vs, upto=None):
    return lk.rosetta(Us, Vs, WING, WING_W, 3.6, 0.07, 0.45, upto=upto, line=0.6)


def neck(Us, Vs, reach=1.0):
    S, _, dist = lk.along(Us, Vs, NECK)
    r = NECK_R[0] + (NECK_R[1] - NECK_R[0]) * np.clip(S / NECK_LEN, 0, 1)
    sd = dist - r
    return np.where(S <= reach * NECK_LEN + 0.6, sd, 9.0)


def swan(U, V, wing_upto=None, neck_reach=0.0, head=0.0, beak=0.0):
    Us, Vs = local(U, V)
    sd = wing(Us, Vs, wing_upto)
    if neck_reach > 0:
        sd = np.minimum(sd, neck(Us, Vs, neck_reach))
    if head > 0:
        sd = np.minimum(sd, lk.circle(Us, Vs, HEAD[0], HEAD[1], HEAD_R * head))
    if beak > 0:
        end = (HEAD[0] + (BEAK[0] - HEAD[0]) * beak, HEAD[1] + (BEAK[1] - HEAD[1]) * beak)
        sd = np.minimum(sd, lk.capsule(Us, Vs, [HEAD, end], 0.5))
    return lk.cover(sd * SCALE, 0.4)


def final(U, V):
    return swan(U, V, None, 1.0, 1.0, 1.0), None


def build(k):
    U, V = DRINK.U, DRINK.V
    cx, cy = DRINK.cx, DRINK.cy

    def at(p):
        return lambda d: lk.pitcher(d, p, AXIS, drink=DRINK)
    if k == 0:
        return np.zeros((64, 64)), None, None
    if k == 1:
        return np.zeros((64, 64)), None, at((cx + 13, cy + 2))
    if k <= 9:          # the wing: the wiggle runs from its tip down to the body
        upto = 2.5 + (WING_LEN - 1.5) * ((k - 2) / 7) ** 0.9
        (px, py), (dx, dy) = lk.point_at(WING, min(upto, WING_LEN))
        side = 2.2 if k % 2 else -2.2
        tip = panel((px - dy * side, py + dx * side))
        return swan(U, V, upto), None, at(tip)
    if k <= 12:         # the neck, drawn up from the body
        reach = (k - 9) / 3
        (px, py), _ = lk.point_at(NECK, reach * NECK_LEN)
        return swan(U, V, None, reach), None, at(panel((px, py)))
    if k == 13:         # the head dropped at the top of the neck
        return swan(U, V, None, 1.0, 0.75), None, at(panel(HEAD))
    if k == 14:         # pulled out into the beak
        return swan(U, V, None, 1.0, 1.0, 1.0), None, at(panel(BEAK))
    m, _ = final(U, V)
    return m, None, (at((cx + 16, cy + 12)) if k == 15 else None)


def linen(v):
    """Indigo linen: a fine slubbed weave that fades out around the clock, a stitched hem
    down the left, and a soft fold across the lower right."""
    pl = v.back
    for y in range(64):
        for x in range(64):
            f = lk.calm_fade(v, x, y)
            weave = 0.32 * ((x + y) % 2) - 0.16
            slub = 0.5 * (lk.noise(x // 3, y, 111) > 0.86) - 0.35 * (lk.noise(x, y // 3, 112) > 0.9)
            st = 3.2 + (lk.smooth_noise(x, y, 113, 10.0) - 0.5) * 0.6 + f * (weave + slub)
            fold = (x - 40) * 0.55 - (y - 64) * 0.85
            if 0 <= fold < 1.6 and not lk.quiet(v, x, y, 1):
                st += 1.0
            elif -1.6 <= fold < 0 and not lk.quiet(v, x, y, 1):
                st -= 0.9
            pl.put(x, y, M('indigo', st, 0.8))
    for y in range(64):                               # the hem: a turned edge and its stitches
        if lk.quiet(v, 4, y, 1):
            continue
        pl.put(4, y, M('indigo', 2.0, 0.6))
        pl.put(5, y, M('indigo', 4.4, 0.8))
        if y % 3 == 0:
            pl.put(6, y, M('indigo', 5.6, 0.8))


def cinnamon(v, x0, y0, x1, y1):
    """A cinnamon stick lying on the cloth: a rolled quill from (x0, y0) to (x1, y1), lit on
    its upper side, the curl of bark showing at its near end, and its shadow."""
    pl = v.base
    L = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    pts = {}
    for y in range(int(min(y0, y1)) - 3, int(max(y0, y1)) + 4):
        for x in range(int(min(x0, x1)) - 3, int(max(x0, x1)) + 4):
            rx, ry = x - x0, y - y0
            t = rx * ux + ry * uy
            n = -rx * uy + ry * ux
            if -0.4 <= t <= L + 0.4 and abs(n) <= 1.45:
                pts[(x, y)] = (t, n)
    for (x, y) in pts:
        q = (x + 1, y + 2)
        b = v.back.get(*q)
        if q not in pts and b:
            v.back.put(q[0], q[1], M(b[1], b[2] - 1.4, b[3]))
    for (x, y), (t, n) in pts.items():
        up = n * (uy - ux)                              # > 0 on the side toward the upper left
        st = 5.0 + 1.6 * up - (1.4 if abs(n + 0.2) < 0.4 and int(t) % 5 else 0.0)
        if t > L - 1.2:
            st = 2.6 if abs(n) < 0.6 else 6.0           # the end: the rolled curl
        pl.put(x, y, M('cinnamon', st, 0.8))


def feather(v, x0, y0, x1, y1):
    """A small white feather lying on the cloth: a quill from (x0, y0) to (x1, y1) and soft
    barbs either side, wider toward the tip."""
    pl = v.base
    L = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    for y in range(int(min(y0, y1)) - 5, int(max(y0, y1)) + 6):
        for x in range(int(min(x0, x1)) - 5, int(max(x0, x1)) + 6):
            rx, ry = x - x0, y - y0
            t = rx * ux + ry * uy
            n = -rx * uy + ry * ux
            if not (2.5 <= t <= L):
                continue
            half = 3.0 * math.sin(math.pi * min(1.0, (t - 2.5) / (L - 1.5))) ** 0.7
            if abs(n) <= half:
                notch = lk.noise(int(t), 1 if n > 0 else 0, 121) > 0.75 and abs(n) > half - 1
                if notch:
                    continue
                st = 7.6 + (0.8 if n < 0 else -0.6) - (1.2 if abs(n) > half - 0.8 else 0.0)
                pl.put(x, y, M('milk', st, 0.8))
    for i in range(int(L) + 1):
        pl.put(int(round(x0 + ux * i)), int(round(y0 + uy * i)), M('linen', 5.4 if i > 2 else 4.2, 0.7))


def star_anise(pl, cx, cy):
    """A star anise: eight dark-brown pods round a centre, a pale seed in some."""
    for i in range(8):
        a = i * math.pi / 4
        for r in (1, 2):
            x, y = int(round(cx + r * math.cos(a))), int(round(cy + r * math.sin(a)))
            pl.put(x, y, M('cinnamon', 3.6 if r == 2 else 2.6, 0.8))
    for (dx, dy) in ((1, -1), (-2, 1)):
        pl.put(cx + dx, cy + dy, M('pastry', 6.6, 0.8))
    pl.put(cx, cy, M('cinnamon', 1.6, 0.6))


def paint(v):
    v.lights.append(lk.daylight(0.9))
    linen(v)
    CUP.draw(v)
    cinnamon(v, 47, 62, 61, 52)
    cinnamon(v, 50, 63, 63, 56)
    if v.art:
        feather(v, 16, 20, 34, 8)
        star_anise(v.base, 43, 10)
        star_anise(v.base, 49, 18)
    v.anim('pour', lk.pour_frames(DRINK, N, build, final, SETTLE))


if __name__ == '__main__':
    ck.build(SLUG, paint, META, n=N, speed_ms=150)
