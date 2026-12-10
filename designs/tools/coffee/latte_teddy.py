"""latte-teddy: a teddy bear, poured and etched in close-up. A glossy black
cup stands on a hammered copper café counter beside a bear-shaped biscuit.
The pitcher comes in from the right and free-pours a round face, then an ear
at each side and a smaller round muzzle low in the face, which leaves a thin
ring of crema around it. The pitcher lifts away and a steel etching pick,
tipped with crema, dabs in the eyes, the nose and the mouth and the middle
of each ear. The pick goes, the bear holds, then turns a little, softens and
sinks into the crema. The art version sets a honey dipper on a little dish
of honey where the clock was."""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coffee_kit as ck  # noqa: E402
import latte_kit as lk  # noqa: E402
from coffee_kit import M  # noqa: E402

SLUG = 'latte-teddy'
N = 32
SETTLE = 26
META = {"title": "Latte Teddy", "category": "everyday",
        "description": "A teddy bear of steamed milk is poured and etched into a latte in a black cup on a "
                       "copper counter. #coffee #latteart #pixelart"}

CUP = lk.Cup(31, 44, r=14.4, glaze='onyx', lip_step=4.4, handle=140)
DRINK = lk.Drink(CUP)
AXIS = (1, 0.3)
PICK = (0.72, 0.7)

# The bear, about the drink's centre: poured shapes, then the pixels the pick etches.
FACE = (0.0, 2.2, 8.8)
EARS = ((-7.4, -5.4, 3.5), (7.4, -5.4, 3.5))
MUZZLE = (0.0, 5.6, 4.4, 3.2)
ETCH = [  # in the order the pick dabs them: (name, pixels about the centre)
    ('left eye', [(-4, 0), (-3, 0), (-4, 1), (-3, 1)]),
    ('right eye', [(3, 0), (4, 0), (3, 1), (4, 1)]),
    ('nose', [(-1, 4), (0, 4), (1, 4), (0, 5)]),
    ('mouth', [(-2, 6), (0, 6), (2, 6), (-1, 7), (1, 7)]),
    ('left ear', [(-8, -6), (-7, -6), (-8, -5), (-7, -5)]),
    ('right ear', [(7, -6), (8, -6), (7, -5), (8, -5)]),
]


def poured(U, V, face=1.0, ears=(0.0, 0.0), muzzle=0.0):
    fx, fy, fr = FACE
    sd = lk.circle(U, V, fx, fy, fr * face)
    for (ex, ey, er), g in zip(EARS, ears):
        if g > 0:
            sd = np.minimum(sd, lk.cut(lk.circle(U, V, ex, ey, er * g), lk.circle(U, V, fx, fy, fr), 1.0))
    if muzzle > 0:
        mx, my, rx, ry = MUZZLE
        m = lk.ellipse(U, V, mx, my, rx * muzzle, ry * muzzle)
        sd = np.minimum(lk.cut(sd, m, 0.9), m)
    return lk.cover(sd, 0.3)


def etched(U, V, count):
    """The first `count` etched features, as pixel squares (so the settle can turn them)."""
    if count <= 0:
        return None
    sd = np.full(U.shape, 9.0)
    for _, px in ETCH[:count]:
        for (x, y) in px:
            sd = np.minimum(sd, np.maximum(np.abs(U - x), np.abs(V - y)) - 0.5)
    return lk.cover(sd, 0.25)


def final(U, V):
    return poured(U, V, 1.0, (1.0, 1.0), 1.0), etched(U, V, len(ETCH))


def build(k):
    U, V = DRINK.U, DRINK.V
    cx, cy = DRINK.cx, DRINK.cy

    def jug(p):
        return lambda d: lk.pitcher(d, p, AXIS, drink=DRINK)

    def pick(p):
        return lambda d: lk.pick(d, p, PICK)
    if k == 0:
        return np.zeros((64, 64)), None, None
    if k == 1:
        return np.zeros((64, 64)), None, jug((cx + 13, cy + 3))
    if k <= 4:          # the face
        g = (0.42, 0.74, 1.0)[k - 2]
        return poured(U, V, g), None, jug((cx + 0.5, cy + FACE[1] - 2))
    if k <= 6:          # an ear at each side
        ears = (1.0, 0.0) if k == 5 else (1.0, 1.0)
        ex, ey, _ = EARS[k - 5]
        return poured(U, V, 1.0, ears), None, jug((cx + ex, cy + ey + 1))
    if k <= 8:          # the muzzle, low in the face
        g = 0.6 if k == 7 else 1.0
        return poured(U, V, 1.0, (1.0, 1.0), g), None, jug((cx, cy + MUZZLE[1] - 1))
    milk = poured(U, V, 1.0, (1.0, 1.0), 1.0)
    if k == 9:          # the pitcher lifts away
        return milk, None, jug((cx + 17, cy + 12))
    n = k - 9
    if n <= len(ETCH):  # the pick dabs one feature a frame
        px = ETCH[n - 1][1]
        tip = (cx + max(x for x, _ in px), cy + max(y for _, y in px))
        return milk, etched(U, V, n), pick(tip)
    if k == 16:         # the pick goes
        return milk, etched(U, V, len(ETCH)), pick((cx + 17, cy + 15))
    return milk, etched(U, V, len(ETCH)), None


def copper(v):
    """A hammered copper café counter: a broad sheen of the window's light across the metal,
    overlapping hammer marks (each shaded on its side toward the light and bright on the
    far side) that fade out around the clock, and the counter's rolled front edge."""
    pl = v.back
    rnd = random.Random(7)
    marks = [(rnd.uniform(-3, 67), rnd.uniform(-3, 63), rnd.uniform(2.6, 3.6)) for _ in range(260)]
    for y in range(61):
        for x in range(64):
            sheen = 2.2 * math.exp(-((x - y * 0.9 - 4) / 14.0) ** 2) - 0.3
            sheen += (lk.smooth_noise(x, y, 131, 11.0) - 0.5) * 0.6
            best, shade = 9.0, 0.0
            for (mx, my, mr) in marks:
                d = math.hypot(x - mx, y - my) / mr
                if d < best:
                    best, shade = d, ((x - mx) + (y - my)) / (mr * 1.4)
            f = lk.calm_fade(v, x, y, 5.0)
            st = 3.4 + f * (sheen + 1.1 * shade * min(1.0, best * 1.4))
            pl.put(x, y, M('copper', st, 0.8))
    for x in range(64):
        pl.put(x, 61, M('copper', 6.6, 0.9))
        pl.put(x, 62, M('copper', 4.4, 0.7))
        pl.put(x, 63, M('copper', 2.2, 0.5))


def glaze_shine(v):
    """The black glaze's glossy highlight: a bright arc along the lip toward the light."""
    for (x, y), p in list(v.base.px.items()):
        if p[0] == 'm' and p[1] == 'onyx' and CUP.r + CUP.wall + 0.3 < CUP.d(x, y) <= CUP.r_out - 0.4:
            f = CUP.f(x, y)
            if f > 0.8:
                v.base.put(x, y, M('onyx', 8.6, 0.6))
            elif f > 0.55:
                v.base.put(x, y, M('onyx', 6.8, 0.6))


def bear_biscuit(v, cx, cy):
    """A bear-shaped shortbread biscuit: a round face, two ears, chocolate eyes and nose."""
    pl = v.base
    pts = {}
    for y in range(cy - 7, cy + 6):
        for x in range(cx - 7, cx + 7):
            face = math.hypot((x - cx) / 4.9, (y - cy) / 4.5) <= 1.0
            ear = min(math.hypot(x - cx + 3.6, y - cy + 4.2), math.hypot(x - cx - 3.6, y - cy + 4.2)) <= 1.8
            if face or ear:
                pts[(x, y)] = face
    for (x, y) in pts:
        q = (x + 1, y + 2)
        b = v.back.get(*q)
        if q not in pts and b:
            v.back.put(q[0], q[1], M(b[1], b[2] - 1.6, b[3]))
    for (x, y), face in pts.items():
        edge = any((x + dx, y + dy) not in pts for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)))
        lit = -(x - cx) * 0.25 - (y - cy) * 0.25
        st = 6.2 + lit - (1.2 if edge else 0.0)
        pl.put(x, y, M('pastry', st, 0.8))
    for (x, y) in ((cx - 2, cy - 1), (cx + 2, cy - 1), (cx, cy + 1), (cx - 1, cy + 1), (cx + 1, cy + 1)):
        pl.put(x, y, M('coffee', 2.4, 0.6))


def honey(v, cx, cy):
    """A little glass dish of honey with a wooden honey dipper resting in it."""
    pl = v.base
    for y in range(cy - 6, cy + 7):
        for x in range(cx - 6, cx + 7):
            d = math.hypot(x - cx, y - cy)
            if d > 5.6:
                continue
            f = -math.cos(math.atan2(y - cy, x - cx) + math.pi / 4)
            if d > 4.4:
                pl.put(x, y, M('glass', 6.4 + 1.2 * f, 0.8))
            else:
                glint = 1.6 if math.hypot(x - cx + 1.5, y - cy + 1.5) < 1.2 else 0.0
                pl.put(x, y, M('honey', 6.0 - 0.8 * f + glint, 0.8))
    for i in range(18):                                  # the dipper's handle, out to the right
        x, y = cx + 2 + i, cy - 3 - int(i * 0.45)
        pl.put(x, y, M('bamboo', 6.6 if i % 6 else 7.4, 0.8))
        pl.put(x, y + 1, M('bamboo', 3.8, 0.6))
    for (dx, dy) in ((-2, -1), (-1, -1), (0, -2), (1, -2), (-2, 0), (-1, 0), (0, -1), (1, -1), (2, -2),
                     (-1, 1), (0, 0), (1, 0), (2, -1)):   # its grooved head, resting in the honey
        st = 5.6 if (dx + dy) % 2 else 7.2
        pl.put(cx + dx, cy + dy, M('bamboo', st, 0.8))


def paint(v):
    v.lights.append(lk.daylight(0.9))
    copper(v)
    CUP.draw(v)
    glaze_shine(v)
    bear_biscuit(v, 7, 34)
    if v.art:
        honey(v, 24, 14)
    v.anim('pour', lk.pour_frames(DRINK, N, build, final, SETTLE))


if __name__ == '__main__':
    ck.build(SLUG, paint, META, n=N, speed_ms=150)
