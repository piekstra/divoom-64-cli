"""poppy-field: Poppy Field, Days to Mark (Memorial Day, 31 May 2027).

A field of red poppies at first light, and one slow breath of wind. Four large poppies and a nodding
bud stand in the foreground on thin hairy stems; behind them the field runs back through green and
straw-coloured grass, with a loose band of small far poppies, to a low line of trees in the mist.
The sky is pale: grey-blue, rose and cream. Far off, on a low rise, a small flag hangs at half-staff,
its pole going on well above it. There is nothing else.

The loop (48 frames at 200 ms, 9.6 s) is still at both ends. The wind crosses from left to right
(gust, leaning): the grass and the far poppies lighten by a close tone, the large poppies lean by
one or two pixels in held poses and come upright, and the flag lifts and settles. A warm light grows
along the horizon and eases (dawn). One loose petal lets go of the nearest poppy, drifts down the
wind, rests in the grass and fades there while the flower is slowly given it back (petal).

The face has the poppies low, one in the left side column, and the flag in the right one; the art
version has a wider sky with one tall poppy against it. Frames are composed whole, fitted to one
palette and calmed, then pressed into a still scene and one moving layer. The checks, calm(), settle(),
press() and the review views are copied from sea_turtle.py and flowers_for_mom.py (this series has no kit).
"""
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'landscape'))
from night_kit import rgb, mix, contrast, fit_palette  # noqa: E402
from landkit import DESIGNS  # noqa: E402
from lib import render_frames  # noqa: E402
import paint_kit  # noqa: E402
from paint_kit import N, C, near_calm, finish  # noqa: E402

SLUG = 'poppy-field'
FRAMES = 48
SPEED = 200
META = {"title": "Poppy Field", "category": "holiday",
        "description": "Red poppies lean in a slow breath of wind under a pale dawn sky, with a small flag at "
                       "half-staff far off. #memorialday #poppies #pixelart"}

# Clock in deep ink blue, date in deep wine, on the pale sky.
TEXT = ('#1C2444', '#5A1230')
MIN_TEXT_CONTRAST = 4.5

# The comfort rule: no pixel brightens and dims faster than this; no pixel goes on, off and on
# again (each change >= FLICKER_DELTA luma) in under FLICKER_SECONDS; no more than FLASH_SHARE
# of the panel jumps 20 L* in one step.
MAX_HZ = 2.0
FLICKER_DELTA = 12
FLICKER_SECONDS = 0.5
FLASH_SHARE = 0.05


def luma(c):
    r, g, b = rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def swell(k, a, b, c, d):
    """0 before frame a, up to 1 at b, held to c, back to 0 at d."""
    return ease((k - a) / (b - a)) * (1 - ease((k - c) / (d - c)))


def ramp(keys, t):
    """The colour at t (0..1) of a list of (t, colour) keys."""
    t = max(0.0, min(1.0, t))
    for (a, p), (b, q) in zip(keys, keys[1:]):
        if t <= b:
            return mix(p, q, (t - a) / (b - a))
    return keys[-1][1]


def grain(i, j=0, s=0):
    """A steady pseudo-random number, 0..1, for a place."""
    v = math.sin(i * 127.1 + j * 311.7 + s * 74.7) * 43758.5453
    return v - math.floor(v)


# ---- the wind and the light

HORIZON = {False: 35, True: 38}


def gust(x, k):
    """The breath of wind at column x in frame k: 0, up to 1 as it passes, and 0 again."""
    front = -20 + (k - 7) * 3.1
    return ease(1 - abs(x - front) / 19)


def leaning(x, k):
    """How many pixels a flower at column x leans: held poses, 0 1 2 1 0."""
    start = 10 + round(x / 5.2)
    for at, px in ((15, 0), (10, 1), (4, 2), (0, 1)):
        if k >= start + at:
            return px
    return 0


def dawn(k):
    """The soft light along the horizon: it grows as the wind passes, and eases."""
    return swell(k, 8, 23, 27, 43)


# ---- the sky

SKY = [(0.00, '#A7BACF'), (0.26, '#BECAD6'), (0.48, '#D9D0D4'), (0.66, '#EDD3CC'), (0.82, '#F9E2CC'), (1.00, '#FFF1D6')]
# long thin clouds: middle column and row, half length, half thickness, how light (or how grey, below 0)
CLOUDS = {
    False: [(8, 3.0, 17, 1.3, 0.5), (55, 8.0, 15, 1.6, 0.45), (4, 14.5, 12, 1.3, 0.35), (30, 27.4, 22, 0.9, 0.4),
            (62, 22, 12, 1.2, 0.4), (2, 24, 12, 1.0, -0.3)],
    True: [(14, 5.5, 20, 1.8, 0.55), (20, 7.4, 17, 0.9, -0.5), (52, 11.5, 17, 1.7, 0.6), (57, 13.2, 13, 0.8, -0.5),
           (33, 18.5, 15, 1.0, 0.4), (3, 21.5, 12, 1.2, 0.5), (60, 23.5, 14, 1.0, 0.45), (30, 27.5, 18, 0.9, 0.4)]}


def sky(x, y, k, art):
    h = HORIZON[art]
    t = y / h
    t += 0.018 * math.sin(x * 0.09 + y * 1.9) + 0.012 * math.sin(x * 0.21 - y * 1.3)      # long brush strokes
    c = ramp(SKY, round(t * 22) / 22)
    for cx, cy, half, thick, light in CLOUDS[art]:
        u = (x - cx) / half
        bow = cy + 0.9 * math.sin(u * 2.6 + cx)
        d = u * u + ((y - bow) / thick) ** 2
        if d < 1:
            s = 0.9 if d < 0.45 else 0.5
            c = mix(c, '#FFEFE0' if light > 0 else '#B9AFC4', abs(light) * s)
    low = ease((y - (28 if not art else 22)) / (h - (28 if not art else 22)))
    if low > 0:
        wide = math.exp(-((x - 34) / 26.0) ** 2)
        c = mix(c, '#FFE3A4', round(low * (0.25 + 0.75 * wide) * 0.75 * dawn(k) * 12) / 12)
    return c


# ---- the far land: trees in the mist, a low rise, the flag

FLAG_X = {False: 56, True: 46}
POLE = {False: 15, True: 17}        # how far the pole goes up from the rise


def rise(x, art):
    """The top row of the low rise the flag stands on."""
    return HORIZON[art] - 2.6 * math.exp(-((x - FLAG_X[art]) / 9.0) ** 2) + 0.2


def crowns():
    """The far trees: round crowns of different sizes, some apart, most overlapping."""
    rnd = random.Random(5)
    x, out = -2.0, []
    while x < 68:
        wide = rnd.uniform(2.4, 4.6)
        out.append((x, wide, rnd.uniform(2.2, 5.2)))
        x += wide * rnd.choice((0.9, 1.2, 1.3, 1.9))
    return out


CROWNS = crowns()


def trees(x, art):
    """The top row of the far trees: a low line of round crowns, lower behind the flag."""
    tall = max([1.2] + [t * math.sqrt(1 - ((x - c) / w) ** 2) for c, w, t in CROWNS if abs(x - c) < w])
    return HORIZON[art] - tall * (1 - 0.75 * math.exp(-((x - FLAG_X[art] - 2) / 8.0) ** 2))


FLAG = {'r': '#B4444C', 'R': '#963440', 'w': '#FFFBF2', 'W': '#DCD6DC', 'b': '#3E4C7C', 'B': '#333E68'}
# the flag hanging, stirred and lifted: rows from the pole to the fly
CLOTH = {
    0: ['bbBr.', 'bbBwW', 'bbBrR', 'wwWwW', 'rrRrR', '..RrR', '...R.'],
    1: ['bbBrr.', 'bbBwwW', 'bbBrrR', 'wwWwwW', 'rrRrrR', '..RrR.'],
    2: ['bbBrr..', 'bbBwwWw', 'bbBrrRr', 'wwWwwWw', 'rrRrrRr', '.....Rr'],
}


def flag(k, art):
    x0 = FLAG_X[art]
    foot = int(rise(x0, art))
    top = foot - POLE[art]
    out = {(x0, y): '#6C6672' if y > top else '#8C8488' for y in range(top, foot + 1)}
    pose = leaning(x0 - 6, k)
    for j, row in enumerate(CLOTH[pose]):
        for i, ch in enumerate(row):
            if ch != '.':
                out[(x0 + 1 + i, top + POLE[art] // 2 + j)] = FLAG[ch]
    return out


# ---- the field

GRASS = [(0.00, '#C9CDA6'), (0.12, '#AEBF86'), (0.28, '#8DAC64'), (0.50, '#668F4A'), (0.74, '#47743C'), (1.00, '#2C5232')]
STRAW = [(0.00, '#E2D6AC'), (0.30, '#D2C282'), (0.65, '#B4A75C'), (1.00, '#7E8444')]


def down(y, art):
    h = HORIZON[art]
    return (y - h) / (63 - h)


def meadow(k, art):
    """The grass from the horizon to the foot: short upright strokes, longer as they come nearer."""
    h = HORIZON[art]
    f = {}
    for y in range(h - 4, N):
        for x in range(N):
            if y < rise(x, art):
                continue
            d = max(0.0, down(y, art))
            tall = 1 + int(d * 7)
            stroke = grain(x, (y + int(grain(x, 3) * 9)) // tall, 5)
            patch = 0.5 + 0.5 * math.sin(x * 0.17 + y * 0.55 + 1.2 * math.sin(y * 0.3))
            tone = d + (stroke - 0.5) * (0.07 + 0.26 * d) - 0.05 * patch
            w = gust(x, k) * (1 - 0.5 * d)
            tone -= round(w * 3) / 3 * 0.09
            c = ramp(GRASS, round(tone * 26) / 26)
            if grain(x, (y + int(grain(x, 4) * 7)) // (tall + 1), 9) < (0.17 + 0.10 * patch) * (1 - 0.75 * ease((d - 0.35) / 0.4)):
                c = mix(c, ramp(STRAW, d), 0.55)
            mist = 1 - ease((y - h + 1) / 4)
            f[(x, y)] = mix(c, mix('#F3E6D4', '#FFE9BC', dawn(k) * 0.8), 0.55 * mist)
    return f


RED = [(0.00, '#D69A8C'), (0.15, '#D0706A'), (0.32, '#CC4C48'), (0.55, '#C83434'), (1.0, '#B82430')]


def dabs(art):
    """The far poppies: (x, y, width, height), small and broken up, in loose drifts, none touching."""
    rnd = random.Random(31)
    h = HORIZON[art]
    out, used = [], set()
    for y in range(h + 2, h + 14):
        d = down(y, art)
        for x in range(N):
            drift = 0.5 + 0.5 * math.sin(x * 0.13 + (y - h) * 0.62 + 0.8 * math.sin(x * 0.31))
            chance = (0.9 if d < 0.16 else 0.75 if d < 0.3 else 0.35) * drift ** 1.2
            if rnd.random() > chance:
                continue
            w, t = (2, 1) if d < 0.22 else (2, 2) if d < 0.36 else (3, 2)
            if d < 0.13:
                w = 1 + (rnd.random() < 0.5)
            cells = {(x + i, y + j) for i in range(w) for j in range(t)}
            close = any(math.hypot(x + w / 2 - fx, y + t / 2 - fy) < fr + (3.6 if fr > 7 and x > fx else 2.2)
                        for _, fx, fy, fr, _, _ in FLOWERS[art])
            if close or cells & used:
                continue
            used |= {(a + i, b + j) for a, b in cells for i in (-1, 0, 1) for j in (0, 1)}
            out.append((x, y, w, t))
    return out


def red_band(k, art):
    f = {}
    for x, y, w, t in DABS[art]:
        d = down(y, art)
        g = round(gust(x, k) * 3) / 3
        over = 1 if d > 0.2 and g > 0.5 else 0
        for j in range(t):
            for i in range(w):
                c = ramp(RED, d + 0.08)
                if j == t - 1 and t > 1:
                    c = mix(c, '#8A1C2C', 0.45)
                elif i == 0:
                    c = mix(c, '#FF9C84', 0.30)
                f[(x + i + over, y + j)] = mix(c, '#FFB49C', 0.22 * g)
        if t > 1 and w > 2:
            f[(x + 1 + over, y)] = mix(ramp(RED, d), '#5C1828', 0.6)
    return f


BLADE = {'l': '#8DB458', 'm': '#5F9044', 'd': '#3A6A38', 'D': '#244A30', 's': '#C8B668', 'S': '#E2D490'}


def blades():
    """Tall grass at the foot: (foot column, height, bend, colour)."""
    rnd = random.Random(12)
    out = []
    for i in range(46):
        x = rnd.uniform(-2, 66)
        kind = rnd.choice('DDddmml')
        out.append((x, rnd.uniform(5, 13) if kind in 'Dd' else rnd.uniform(5, 11), rnd.uniform(-3, 3), kind))
    return out


SEEDS = {False: [(26, 13, 1.5), (59, 10, 2)],
         True: [(23, 13, 1.5), (58, 11, 2)]}
BLADES = blades()


def blade(f, x, tall, bend, c, push, head=False):
    n = int(tall)
    for i in range(n + 1):
        u = i / n
        a, b = int(round(x + (bend + push) * u * u)), 63 - i
        f[(a, b)] = mix(c, '#22452E', 0.35 * (1 - u))
    if head:
        a, b = int(round(x + bend + push)), 63 - n
        side = 1 if bend > 0 else -1
        for i, (p, q, t) in enumerate([(0, 0, 'S'), (side, -1, 'S'), (side, -2, 'S'), (0, -1, 's'), (side, 0, 's'), (2 * side, -2, 's'),
                                       (2 * side, -3, 'S')]):
            f[(a + p, b + q)] = BLADE[t]


def near_grass(k):
    f = {}
    for x, tall, bend, kind in BLADES:
        blade(f, x, tall, bend, BLADE[kind], leaning(x, k) * 0.7)
    return f


def seed_grass(k, art):
    f = {}
    for x, tall, bend in SEEDS[art]:
        blade(f, x, tall, bend, '#A9A85C', leaning(x, k), True)
    return f


def leaves(k):
    """The poppies' own leaves at the foot: long, pale and toothed, arching to either side."""
    f = {}
    for x, tall, reach in LEAVES:
        push = 0.6 * leaning(x, k)
        for i in range(21):
            u = i / 20
            a = x + (reach + push) * u ** 1.3
            b = 64 - tall * math.sin(u * 1.9) / math.sin(min(1.57, 1.9))
            c = mix('#5E9450', '#9CC474', u)
            f[(int(round(a)), int(round(b)))] = c
            if i % 5 == 2 and u > 0.2:
                side = 1 if reach > 0 else -1
                f.setdefault((int(round(a)) + side, int(round(b)) + 1), '#4F8046')
                f.setdefault((int(round(a)) - side, int(round(b)) - 1), '#79AC5C')
    return f


LEAVES = [(8, 8, -7), (11, 10, 7), (26, 7, -6), (30, 9, -8), (36, 8, 9), (50, 10, -7), (53, 8, 8), (63, 7, -5)]


# ---- the poppies

POPPY = ['#4C0818', '#6E0E20', '#901626', '#AE1C2A', '#C8262C', '#DC3430', '#EA4638', '#F35C46', '#F97858', '#FF9874', '#FFBC9C']


def red(step):
    return POPPY[max(0, min(10, int(round(step))))]


# a poppy's petals, back to front: (middle across and down, half width, half height, turn), as shares of
# the flower's half width from its heart. 'open' looks up at the sky a little toward us, 'turned' and
# 'left' lean away to one side and the other.
PETALS = {
    'open': [(0.04, -0.42, 0.70, 0.52, 0.0), (-0.55, 0.04, 0.50, 0.50, -0.25), (0.56, 0.00, 0.48, 0.52, 0.25), (-0.02, 0.42, 0.66, 0.42, 0.05)],
    'turned': [(0.16, -0.50, 0.66, 0.50, 0.18), (0.56, 0.02, 0.46, 0.54, 0.2), (-0.54, -0.12, 0.50, 0.46, -0.5), (-0.12, 0.36, 0.70, 0.36, 0.14)],
    'left': [(-0.18, -0.48, 0.64, 0.50, -0.2), (-0.56, 0.04, 0.46, 0.54, -0.2), (0.54, -0.08, 0.50, 0.48, 0.45), (0.12, 0.40, 0.68, 0.38, -0.14)]}


def petals(kind, cx, cy, r, seed):
    """A poppy's four papery petals, lit from the upper left: broad, overlapping, each with a pale
    crumpled rim, a soft fold or two and a shadow where the next one lies over it."""
    label = {}
    R = int(r) + 3
    for y in range(int(cy) - R, int(cy) + R + 1):
        for x in range(int(cx) - R, int(cx) + R + 1):
            a, b = (x - cx) / r, (y - cy) / r
            for i, (px, py, w, t, turn) in enumerate(PETALS[kind]):
                u, v = a - px, b - py
                u, v = u * math.cos(turn) + v * math.sin(turn), -u * math.sin(turn) + v * math.cos(turn)
                ang = math.atan2(v / t, u / w)
                edge = 1 + 0.05 * math.sin(ang * 5 + i * 2.1 + seed) + 0.04 * math.sin(ang * 3 - seed + i)
                if math.hypot(u / w, v / t) <= edge:
                    label[(x, y)] = (i, math.hypot(u / w, v / t) / edge, math.atan2(b - 0.1, a), math.hypot(a, b))
    out = {}
    for (x, y), (i, rim, ang, far) in label.items():
        step = 3.6 + 3.7 * min(1.0, far) + 0.40 * math.cos(ang * 7 + seed * 2)         # folds fan from the heart
        step += -1.1 * (x - cx) / r - 0.6 * (y - cy) / r                               # light from the upper left
        step += (-0.4, 0.3, -0.5, 0.7)[i]
        near = [label.get(p, (-1,))[0] for p in ((x, y + 1), (x - 1, y), (x + 1, y), (x, y - 1))]
        if any(j > i for j in near):
            step -= 2.7
        elif any(0 <= j < i for j in near):
            step += 1.2
        elif -1 in near and (x < cx or y < cy):
            step += 0.6
        out[(x, y)] = red(step)
    return out


HEARTS = {  # the dark heart: blotches at the petals' feet, stamens, a pale green seed cap (its middle is the flower's)
    'open': ['.k.k.', 'kKKKk', '.KgK.', 'kKKKk', '.k.k.'],
    'turned': ['..kk.', '.KKKk', 'kKgKk', '.KKK.', '..k..'],
    'left': ['.kk..', 'kKKK.', 'kKgKk', '.KKK.', '..k..'],
    'small': ['.k.', 'KgK', 'kKk']}
DARK = {'K': '#26101F', 'k': '#5A1020', 'g': '#A9BC7C'}


def heart(kind, cx, cy, r):
    rows = HEARTS[kind if r >= 5.3 else 'small']
    h = len(rows) // 2
    w = len(rows[0]) // 2
    return {(cx + i - w, cy + j - h): DARK[ch] for j, row in enumerate(rows) for i, ch in enumerate(row) if ch != '.'}


LEAF = {'u': '#3F6C3A', 'l': '#83AC56', 'h': '#A9C878', 'k': '#2C5030'}


def stem(x0, y0, x1, lean, hook=0.0):
    """A thin hairy stem from its foot (x1, 64) to the head at (x0, y0); it bends with the lean."""
    f = {}
    n = 64 - int(y0)
    for i in range(n + 1):
        u = i / n
        x = x1 + (x0 - x1) * u ** 1.6 + lean * u ** 2 + hook * math.sin(math.pi * u)
        y = 64 - i
        a = int(round(x))
        f[(a, y)] = LEAF['l'] if u < 0.9 else LEAF['u']
        if i % 4 == 2 and 0.1 < u < 0.92:
            f.setdefault((a + (1 if i % 8 == 2 else -1), y), '#6E9450')
    return f


def bud(x, y, side):
    """A nodding bud: the stem's hook and the green hairy bud, split by a line of red."""
    rows = ['.ll..', 'l.ul.', 'l.hlu', '..hlu', '..hRu', '...R.']
    c = dict(LEAF, R='#D23430')
    return {(x + (i if side > 0 else 4 - i), y + j): c[ch] for j, r in enumerate(rows) for i, ch in enumerate(r) if ch != '.'}


# (kind, heart column and row, half width, seed, foot column), back to front
FLOWERS = {
    False: [('left', 3, 24, 5.4, 2.0, 8), ('turned', 55, 43, 5.8, 4.0, 50),
            ('open', 17, 43, 6.8, 1.0, 16), ('open', 37, 49, 7.4, 3.1, 35)],
    True: [('turned', 56, 43, 6.0, 4.0, 52), ('open', 17, 20, 7.6, 1.0, 13),
           ('left', 8, 45, 5.6, 2.0, 10), ('open', 35, 46, 7.6, 3.1, 34)]}
BUDS = {False: [(28, 33, 1, 24)], True: [(24, 31, 1, 22)]}


# the petal: it hangs loose under the right side of the last poppy, lets go, drifts down the wind, rests
# in the grass and fades there while the flower, upright again, is slowly given it back
LET_GO, LANDS = 23, 36
LOOSE = [(6, 1, '2455'), (6, 2, '24556'), (5, 3, '244556'), (5, 4, '23455'), (5, 5, '2344')]
FALLING = [['.565.', '34554', '.233.'], ['..55.', '.4564', '3443.', '.2...'], ['.4565', '23443'], ['455..', '34554', '..233']]
RESTING = ['.5565', '34443']
PETAL = {'2': 2, '3': 4, '4': 6, '5': 7, '6': 8}


def petal(k, art):
    """[(pixel, colour, share)] of the loose petal in frame k."""
    _, x, y, _, _, _ = FLOWERS[art][-1]
    out = []
    back = 1.0 if k < LET_GO else ease((k - 36) / 11)
    if back > 0:
        l = leaning(x, k)
        out += [((x + dx + l + i, y + dy), red(PETAL[ch]), back) for dx, dy, row in LOOSE for i, ch in enumerate(row) if ch != '.']
    if k >= LET_GO:
        u = min(1.0, (k - LET_GO + 1) / (LANDS - LET_GO))
        a = x + 6 + 9.0 * u + 1.2 * math.sin(u * 2 * math.pi)
        b = y + 2 + (60 - y - 2) * (0.25 * u + 0.75 * u * u)
        rows = RESTING if u >= 1 else FALLING[int(u * 5.2) % 4]
        here = 1 - ease((k - LANDS - 1) / 10)
        out += [((int(round(a)) + i, int(round(b)) + j), red(PETAL[ch]), here) for j, row in enumerate(rows)
                for i, ch in enumerate(row) if ch != '.']
    return out


def poppies(k, art):
    f = {}
    for x, y, side, foot in BUDS[art]:
        l = leaning(x, k)
        f.update(stem(x, y + 2, foot, l))
        f.update({(a + l, b): c for (a, b), c in bud(x, y, side).items()})
    for kind, x, y, r, seed, foot in FLOWERS[art]:
        l = leaning(x, k)
        if not art and y < 30:
            l = min(l, 1)                    # beside the clock: it keeps clear of it
        f.update(stem(x, y + 3, foot, l))
        bloom = petals(kind, x, y, r, seed)
        bloom.update(heart(kind, x, y, r))
        f.update({(a + l, b): c for (a, b), c in bloom.items()})
    return f


DABS = {art: dabs(art) for art in (False, True)}


# ---- the picture

def picture(k, art):
    f = {(x, y): sky(x, y, k, art) for y in range(N) for x in range(N)}
    h = HORIZON[art]
    for x in range(N):
        for y in range(int(round(trees(x, art))), h + 1):
            f[(x, y)] = mix('#93A5A4', f[(x, y)], 0.30 + 0.22 * ease((y - h + 4) / 4))
    grass = meadow(k, art)
    f.update(grass)
    for layer in (flag(k, art), red_band(k, art), near_grass(k), leaves(k), seed_grass(k, art)):
        f.update({p: c for p, c in layer.items() if p in f})
    blooms = poppies(k, art)
    f.update({p: c for p, c in blooms.items() if p in f})
    for p, c, share in petal(k, art):
        if p in f and share > 0 and p not in blooms:
            f[p] = mix(f[p], c, round(share * 10) / 10)
    return f


def frames_of(art):
    out = []
    for k in range(FRAMES):
        f = picture(k, art)
        if not art:
            still = out[0] if out else f
            moved = [p for p, c in f.items() if near_calm(*p) and c != still[p]]
            assert not moved, (k, moved[:6])
        out.append(f)
    return out


def calm(frames, step=6):
    """Where a pixel would turn lighter, darker and lighter again (or the other way) in three
    frames running, by `step` luma or more each time, one of them takes the colour it has a
    frame before or after, or a neighbour's: the choice that looks most like the pixels round it,
    so that no stray dot is left. (From cave_explorer.py.)"""
    n, held = len(frames), 0

    def alike(k, p, c):
        here = rgb(c)
        near = [frames[k].get((p[0] + i, p[1] + j)) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]
        return sum(sum(abs(a - b) for a, b in zip(here, rgb(q))) < 70 for q in near if q)

    def bad(seq):
        lum = [luma(c) for c in seq]
        turn = [lum[(k + 1) % n] - lum[k] for k in range(n)]
        return [k for k in range(n) if min(abs(turn[(k + i) % n]) for i in range(3)) >= step
                and turn[k] * turn[(k + 1) % n] < 0 and turn[(k + 1) % n] * turn[(k + 2) % n] < 0]
    for p in frames[0]:
        for _ in range(12):
            seq = [f[p] for f in frames]
            now = bad(seq)
            if not now:
                break
            k = now[0]
            best = None
            for to in range(4):
                a = (k + to) % n
                beside = [frames[a].get((p[0] + i, p[1] + j)) for i, j in ((-1, 0), (1, 0), (0, -1), (0, 1))]
                for c in [seq[(a - 1) % n], seq[(a + 1) % n]] + [q for q in beside if q]:
                    trial = seq[:a] + [c] + seq[a + 1:]
                    score = (-len(bad(trial)), alike(a, p, c) - alike(a, p, seq[a]))
                    if c != seq[a] and (best is None or score > best[0]):
                        best = (score, a, c)
            frames[best[1]][p] = best[2]
            held += 1
    return held


def settle(frames, swing=8.0):
    """Where a pixel would brighten twice, or go on, off and on, within FLICKER_SECONDS (a stem's edge,
    the petal's path), a frame there keeps the colour of the one before or after: the
    change that leaves the fewest such places. Returns how many."""
    n, held = len(frames), 0
    L = lightness([np.array([[rgb(f[(x, y)]) for x in range(N)] for y in range(N)]) for f in frames])

    def close(li):
        pk, i0 = _peaks(li, swing), int(np.argmin(li))        # peaks are counted from the darkest frame
        return [(a + i0) % n for a, b in zip(pk, pk[1:] + pk[:1]) if len(pk) > 1 and (b - a) % n * SPEED < 1000 / MAX_HZ]

    def alike(k, x, y, c):
        near = [frames[k].get((x + i, y + j)) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]
        return sum(sum(abs(a - b) for a, b in zip(rgb(c), rgb(q))) < 70 for q in near if q)

    def quick(seq):
        d = [luma(seq[(k + 1) % n]) - luma(seq[k]) for k in range(n)]
        s = [0 if abs(v) < FLICKER_DELTA - 1 else 1 if v > 0 else -1 for v in d]
        return [k for k in range(n) if s[k] and s[(k + 1) % n] == -s[k] and s[(k + 2) % n] == s[k]]
    for y in range(N):
        for x in range(N):
            for _ in range(10):
                seq, li = [f[(x, y)] for f in frames], L[:, y, x]
                at = close(li) + quick(seq)
                if not at:
                    break
                best = None
                for t in range(at[0] - 2, at[0] + 5):
                    for by in (t - 1, t + 1):
                        t_, by_ = t % n, by % n
                        if seq[t_] == seq[by_]:
                            continue
                        new, nl = list(seq), li.copy()
                        new[t_], nl[t_] = seq[by_], li[by_]
                        score = (len(close(nl)) + len(quick(new)), alike(t_, x, y, seq[t_]) - alike(t_, x, y, seq[by_]),
                                 abs(li[t_] - li[by_]))
                        if best is None or score < best[0]:
                            best = (score, t_, by_)
                if best is None:
                    break
                _, t_, by_ = best
                frames[t_][(x, y)] = seq[by_]
                L[t_, y, x] = li[by_]
                held += 1
    return held


_FITTED = {}


def all_frames():
    """Both versions' frames, fitted to one set of colours and then calmed, in that order."""
    if not _FITTED:
        for art in (False, True):
            _FITTED[art] = frames_of(art)
        fit_palette(_FITTED[False] + _FITTED[True], 236)
        for art, frames in _FITTED.items():
            print('art' if art else 'face', 'pixels held back:', calm(frames, 12), '+', settle(frames))
    return _FITTED


# ---- composed frames into a version (from flowers_for_mom.py)

def still_and_moving(frames):
    keys = set().union(*frames)
    still = {p: frames[0][p] for p in keys if all(p in f and f[p] == frames[0][p] for f in frames)}
    moving = [{p: c for p, c in f.items() if p not in still} for f in frames]
    return still, moving


def press(v, frames, name='motion', role='anim'):
    """Pixels the same in every frame go into the still scene as fixed colours, the ones that
    change into one layer `name`. On the face nothing is printed in the clock's space, and a
    changing pixel beside it (paint_kit.near_calm) is refused."""
    still, moving = still_and_moving(frames)
    for (x, y), c in still.items():
        if v.free(x, y):
            v.base.put(x, y, C(c))
    if not v.art:
        near = sorted({p for f in moving for p in f if near_calm(*p)})
        if near:
            raise ValueError(f'{name}: {len(near)} pixels change beside the clock on the face, e.g. {near[:6]}')
    if any(moving):
        v.anim(name, moving, role=role, lit=False)
    return still, moving


def paint(v):
    """The face's backdrop is its first frame over the whole panel (the clock's space shows only that sky); everything
    else is pressed over it. The art version has no backdrop."""
    frames = all_frames()[v.art]
    if not v.art:
        for p, c in frames[0].items():
            if paint_kit.in_calm(*p):
                assert all(f[p] == c for f in frames), p
            v.back.put(*p, C(c))
    press(v, frames, name='wind')


# ---- checks (from flowers_for_mom.py)

def lightness(frames):
    a = np.stack(frames).astype(float) / 255.0
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    y = lin @ np.array([0.2126, 0.7152, 0.0722])
    f = np.where(y > 216 / 24389, np.cbrt(y), (24389 / 27 * y + 16) / 116)
    return 116 * f - 16


def _peaks(seq, swing):
    n = len(seq)
    if seq.max() - seq.min() < swing:
        return []
    i0 = int(np.argmin(seq))
    peaks = []
    rising, ext, ext_s = True, seq[i0], 0
    for s in range(1, n + 1):
        val = seq[(i0 + s) % n]
        if rising:
            if val > ext:
                ext, ext_s = val, s
            elif val < ext - swing:
                peaks.append(ext_s)
                rising, ext, ext_s = False, val, s
        else:
            if val < ext:
                ext, ext_s = val, s
            elif val > ext + swing:
                rising, ext, ext_s = True, val, s
    return peaks


def blink_report(scene, frames, swing=8.0):
    """How fast the pixels blink (one over the shortest time between two peaks of `swing` L*),
    how many are over MAX_HZ, and the biggest share of the panel that jumps 20 L* in a step."""
    n = len(frames)
    step = scene.get('speed_ms', 150) / 1000.0
    L = lightness(frames)
    rates = np.zeros((N, N))
    for y in range(N):
        for x in range(N):
            pk = _peaks(L[:, y, x], swing)
            if len(pk) >= 2:
                gaps = [b - a for a, b in zip(pk, pk[1:])] + [n - pk[-1] + pk[0]]
                rates[y, x] = 1.0 / (min(gaps) * step)
            elif pk:
                rates[y, x] = 1.0 / (n * step)
    jumps = [float((np.abs(L[(k + 1) % n] - L[k]) >= 20).mean()) for k in range(n)]
    changes = [float(np.any(frames[(k + 1) % n] != frames[k], axis=2).mean()) for k in range(n)]
    y, x = np.unravel_index(int(np.argmax(rates)), rates.shape)
    return {'fastest_hz': float(rates[y, x]), 'where': (int(x), int(y)) if rates[y, x] else None,
            'over': int((rates > MAX_HZ + 1e-9).sum()), 'flash': max(jumps), 'step': max(changes)}


def flicker_report(scene, frames, delta=FLICKER_DELTA, seconds=FLICKER_SECONDS):
    """The library's flicker.py rule: every pixel whose luma goes on, off and on again, each
    change at least `delta`, in under `seconds`, round the loop. Empty is a pass."""
    dt = scene.get('speed_ms', 150) / 1000.0
    lum_ = [0.299 * f[..., 0].astype(float) + 0.587 * f[..., 1] + 0.114 * f[..., 2] for f in frames]
    n = len(lum_)
    steps = np.stack([lum_[(k + 1) % n] - lum_[k] for k in range(n)])
    out = {}
    ys, xs = np.nonzero(np.abs(steps).max(axis=0) >= delta)
    for y, x in zip(ys, xs):
        turns = []
        for k in range(n):
            d = steps[k, y, x]
            if abs(d) >= delta and (not turns or turns[-1][1] != np.sign(d)):
                turns.append((k, np.sign(d)))
        if len(turns) >= 2 and turns[0][1] == turns[-1][1]:
            turns = turns[1:]
        if len(turns) < 3:
            continue
        ks = [k for k, _ in turns] + [k + n for k, _ in turns]
        best = min((ks[i + 2] - ks[i]) * dt for i in range(len(turns)))
        if best < seconds:
            out[(int(x), int(y))] = best
    return out


def text_contrast(text=TEXT):
    """The clock's and the date's least contrast with the sky in their own rows."""
    f = all_frames()[False][0]
    return tuple(min(contrast(rgb(c), rgb(f[(x, y)])) for y in rows for x in range(12, 53))
                 for c, rows in zip(text, (range(5, 18), range(17, 25))))


def build(n=FRAMES, speed_ms=SPEED):
    bg = SKY[3][1]
    path, problems, code = paint_kit.build(SLUG, paint, META, TEXT, bg, n=n, speed_ms=speed_ms)
    found = []
    cl, dt = text_contrast()
    print(f'text on the sky: clock {TEXT[0]} {cl:.2f}:1, date {TEXT[1]} {dt:.2f}:1')
    if min(cl, dt) < MIN_TEXT_CONTRAST:
        found.append(f'text contrast {min(cl, dt):.2f}:1 under {MIN_TEXT_CONTRAST}:1')
    for name, rel in (('face', 'scene.json'), ('art', os.path.join('art', 'scene.json'))):
        with open(os.path.join(DESIGNS, SLUG, rel)) as fh:
            sc = json.load(fh)
        fr = render_frames(dict(sc, device_text=[]))
        r = blink_report(sc, fr)
        print(f"{name} blinks: fastest {r['fastest_hz']:.2f} Hz at {r['where']}, {r['over']} px over {MAX_HZ:g} Hz; "
              f"biggest step {100 * r['step']:.1f}% of the panel changes, {100 * r['flash']:.1f}% jumps 20 L*")
        if r['over']:
            found.append(f"{name}: {r['over']} px blink faster than {MAX_HZ:g} Hz")
        if r['flash'] > FLASH_SHARE:
            found.append(f"{name}: {100 * r['flash']:.0f}% of the panel jumps in one step (a flash)")
        fl = flicker_report(sc, fr)
        if fl:
            worst = min(fl, key=fl.get)
            found.append(f'{name}: {len(fl)} px flicker on-off-on in under {FLICKER_SECONDS:g} s, worst {worst}')
        print(f'{name} flicker:', f'{len(fl)} px' if fl else 'none')
    print('poppy field checks:', found or 'clean')
    return path, problems + found, code


# ---- review views (from flowers_for_mom.py)

def _frames(version):
    rel = 'scene.json' if version == 'face' else os.path.join('art', 'scene.json')
    with open(os.path.join(DESIGNS, SLUG, rel)) as fh:
        return render_frames(json.load(fh))


def _label(im, text, x, y):
    ImageDraw.Draw(im).text((x, y), text, fill=(200, 200, 200))


def key_frames(keys, version='face', scale=8, name=None, frames=None):
    """The listed frames side by side at `scale`, numbered, as keys-<version>.png."""
    fr = frames or _frames(version)
    side = N * scale
    sheet = Image.new('RGB', (len(keys) * (side + 8) - 8, side + 16), (36, 36, 36))
    for i, k in enumerate(keys):
        im = Image.fromarray(fr[k % len(fr)].astype('uint8')).resize((side, side), Image.NEAREST)
        sheet.paste(im, (i * (side + 8), 16))
        _label(sheet, f'{version} frame {k % len(fr)}', i * (side + 8) + 2, 2)
    out = os.path.join(DESIGNS, SLUG, name or f'keys-{version}.png')
    sheet.save(out)
    return out


def seam_view(version='face', scale=8):
    fr = _frames(version)
    n = len(fr)
    return key_frames([n - 2, n - 1, 0, 1], version, scale, f'seam-{version}.png', fr)


def panel_view(frames=(0, 20)):
    """The face and the art version at 1x and 2x on a dark ground."""
    face, art = _frames('face'), _frames('art')
    rows = len(frames)
    w = 2 * (N + 16) + 2 * (2 * N + 16) + 16
    sheet = Image.new('RGB', (w, rows * (2 * N + 24) + 24), (24, 24, 24))
    for r, k in enumerate(frames):
        x, top = 16, 24 + r * (2 * N + 24)
        for scale in (1, 2):
            for im in (face[k], art[k]):
                sheet.paste(Image.fromarray(im.astype('uint8')).resize((N * scale, N * scale), Image.NEAREST), (x, top))
                x += N * scale + 16
        _label(sheet, f'frame {k}', 16, top - 12)
    _label(sheet, '1x face, art   2x face, art', 16, 2)
    out = os.path.join(DESIGNS, SLUG, 'panel.png')
    sheet.save(out)
    return out


def crop_view(box, frames, version='face', scale=8, name=None):
    fr = _frames(version)
    x0, y0, x1, y1 = box
    w, h = (x1 - x0 + 1) * scale, (y1 - y0 + 1) * scale
    sheet = Image.new('RGB', (len(frames) * (w + 8) - 8, h + 16), (36, 36, 36))
    for i, k in enumerate(frames):
        crop = Image.fromarray(fr[k % len(fr)][y0:y1 + 1, x0:x1 + 1].astype('uint8'))
        sheet.paste(crop.resize((w, h), Image.NEAREST), (i * (w + 8), 16))
        _label(sheet, f'{version} {k % len(fr)}', i * (w + 8) + 2, 2)
    out = os.path.join(DESIGNS, SLUG, name or f'crop-{version}.png')
    sheet.save(out)
    return out


def every_frame(version='face', scale=3, across=8):
    fr = _frames(version)
    side = N * scale + 4
    sheet = Image.new('RGB', (across * side, -(-len(fr) // across) * (side + 12)), (36, 36, 36))
    for k, im in enumerate(fr):
        x, y = k % across * side, k // across * (side + 12)
        sheet.paste(Image.fromarray(im.astype('uint8')).resize((N * scale, N * scale), Image.NEAREST), (x, y + 12))
        _label(sheet, str(k), x + 2, y)
    out = os.path.join(DESIGNS, SLUG, f'frames-{version}.png')
    sheet.save(out)
    return out


KEYS = (0, 18, 25, 38)


def review():
    out = [key_frames(KEYS, 'face'), key_frames(KEYS, 'art'), seam_view('face'), seam_view('art'),
           every_frame('face'), every_frame('art'), panel_view((0, 20, 26))]
    print('review:', ', '.join(out))
    return out


if __name__ == '__main__':
    _, problems, code = build()
    review()
    finish(problems, code)
