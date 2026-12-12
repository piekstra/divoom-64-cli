"""pi-day: a golden lattice-top cherry pie cools on a kitchen windowsill in
soft spring morning light (Days to Mark, for 14 March). The pie is the
picture: a crimped rim round a woven lattice, dark cherry showing through
the gaps, in a cornflower-blue dish. Behind it a cream sash window looks out
on a pale spring sky, a hedge, and a cherry branch in blossom; a red gingham
tea towel lies folded by the pie and hangs over the sill, and two cherries
wait beside it. The story: the steam rising from the pie curls up into a
pale, soft pi sign, holds it for a moment, then drifts apart into wisps and
gathers again. The steam fades in and out smoothly: every pixel's light is
smoothed over time so none goes dark and lights again within a few frames.
The art version opens the window to the ceiling, so the branch reaches
across the top and the pi forms higher above the pie."""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coffee_kit as ck  # noqa: E402
from coffee_kit import M, C, mix, rgb, hexc  # noqa: E402

SLUG = 'pi-day'
N = 20
SPEED_MS = 200
META = {"title": "Pi Day", "category": "everyday",
        "description": "A golden lattice cherry pie cools on a spring windowsill, and its steam curls into a "
                       "pi sign. #piday #pie #pixelart"}

ck.register_ramps({
    # the window's cream paint, the pie dish's cornflower glaze, the cherry filling
    'sash':   ['#1E1A19', '#2E2826', '#423A36', '#5A504A', '#766A60', '#948678', '#B2A492', '#CCBFAA',
               '#E2D6C0', '#F2E8D4'],
    'dish':   ['#0E1424', '#16203A', '#1E2C52', '#283C6C', '#344E88', '#4462A2', '#5A7CBA', '#7898CE',
               '#9CB6DE', '#C4D4EC'],
    'cherry': ['#1A0408', '#2C060C', '#420A12', '#5C0E18', '#7A1420', '#9A1C26', '#BC2C30', '#DA4A40',
               '#F07858'],
    'gingham': ['#2A1416', '#4C1E22', '#78262A', '#A43232', '#C84440', '#E06A62', '#EC9A92', '#F6CCC4',
                '#FFF0EA'],
})

# The kitchen wall: a dim warm umber, dark at the ceiling, warmer down by the window.
WALL = ('#1C1517', '#3A2A23')
BG = {"gradient": list(WALL)}

# ---- where things stand

PIE_X = 32                     # the pie's middle column
PIE_CY = 49                    # the middle row of its top, seen as an ellipse
PIE_RX, PIE_RY = 14.0, 5.5
SILL_Y = 56                    # the sill's top surface, rows 56-58; its nose 59-60
FRAME_X = (6, 57)              # the window's outer jambs
MULLIONS = (23, 40)            # the glazing bars: three panes, the middle one behind the pie
GLASS_BOTTOM = 54              # the last row of glass; the bottom rail is row 55
HEAD = {False: 27, True: 3}    # the frame's head row, on the face and in the art version
PI_AT = {False: (28, 32), True: (28, 18)}   # the pi's top-left pixel
STEAM_FROM = 46                # where the steam leaves the pie

# The pi as the steam draws it: a bar with its left end curling down, a left leg leaning out at its
# foot, and a straight right leg whose foot turns out to the right.
PI_GLYPH = ['.########',
            '#..#...#.',
            '...#...#.',
            '...#...#.',
            '...#...#.',
            '..#....#.',
            '..#....#.',
            '.#.....##']
STEAM_INK = '#F6F3EC'

# The loop: the pi is whole in frames 0-5, drifts apart in 6-12, and gathers again in 13-19.
HOLD = range(0, 6)
DRIFT = range(6, 13)
FORM = range(13, 20)


# ---- the window and what it looks out on

def sky(y, top, horizon):
    """The spring sky between the glass's top row and the horizon: soft blue, paling to the hills."""
    t = max(0.0, min(1.0, (y - top) / max(1, horizon - top)))
    stops = [(0.0, '#7EA6D2'), (0.45, '#9CBEE0'), (0.8, '#C6DAEA'), (1.0, '#E6EEEE')]
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if t <= b:
            return mix(ca, cb, (t - a) / (b - a))
    return stops[-1][1]


def in_glass(x, y, art):
    if not (FRAME_X[0] + 2 <= x <= FRAME_X[1] - 2 and HEAD[art] + 2 <= y <= GLASS_BOTTOM):
        return False
    if x in MULLIONS:
        return False
    if art and y == TRANSOM:
        return False
    return True


# Soft clouds in the side panes, kept away from where the pi forms: (x, y, half-width).
CLOUDS = {False: [(14, 37, 6.0)], True: [(14, 22, 7.0), (12, 9, 5.0), (50, 40, 5.5)]}
TRANSOM = 15                   # the art version's transom bar, above the pi


def view(v):
    """The morning outside: sky, a soft warm haze low at the left, far hills, a hedge with blossom."""
    pl = v.base
    art = v.art
    top = HEAD[art] + 2
    for y in range(top, GLASS_BOTTOM + 1):
        for x in range(64):
            if not in_glass(x, y, art):
                continue
            c = sky(y, top, 50)
            warm = max(0.0, 1 - math.hypot((x - 10) / 16, (y - 48) / 14))
            c = mix(c, '#FBE6C4', 0.55 * warm ** 1.4)
            for (qx, qy, qw) in CLOUDS[art]:
                cl = max(0.0, 1 - math.hypot((x - qx) / qw, (y - qy) / (qw * 0.28)))
                if cl > 0:
                    c = mix(c, '#F4F6F6' if y < qy else '#DCE6EE', min(0.85, cl * 1.8))
            hill = 48.5 + 1.2 * math.sin(x * 0.19 + 1.0) + 0.6 * math.sin(x * 0.53)
            hedge = 51.2 + 0.8 * math.sin(x * 0.9 + 2.0) + 0.5 * math.sin(x * 0.37)
            if y >= hedge:
                d = y - hedge
                c = '#6E9A5A' if d < 1 else '#55804A' if d < 2.2 else '#40683C'
                if (x * 7 + y * 3) % 11 == 0 and d < 2.5:
                    c = '#F2D2DA'
            elif y >= hill:
                c = '#A8C4B4' if y < hill + 1 else '#93B4A2'
            pl.put(x, y, C(c))
    branch(v)


BARK = ('#3A2420', '#5A3A2E', '#7A5444')
PETAL = ('#FFF0F2', '#F8C8D4', '#EC9CB4', '#C86C8C')


def branch(v):
    """A cherry branch in blossom reaching in from the right: dark twigs, clusters of pink flowers.
    On the face it fills the right pane's top; in the art version it also reaches across the top."""
    pl = v.base
    art = v.art
    if art:
        limbs = [((58, 9), (47, 11), (38, 9), (30, 10)), ((47, 11), (44, 16), (45, 22)),
                 ((38, 9), (35, 6)), ((58, 20), (50, 24), (46, 30))]
        flowers = [(31, 9), (34, 11), (35, 5), (38, 7), (41, 11), (44, 9), (46, 14), (43, 18), (46, 21),
                   (49, 12), (52, 9), (55, 11), (47, 28), (50, 26), (52, 22), (54, 25), (44, 30)]
    else:
        limbs = [((58, 33), (50, 35), (44, 34)), ((50, 35), (47, 40), (48, 44)), ((55, 34), (53, 31))]
        flowers = [(44, 33), (46, 36), (49, 33), (52, 30), (53, 36), (47, 41), (49, 44), (56, 38)]
    for pts in limbs:
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = max(abs(x1 - x0), abs(y1 - y0))
            for i in range(n + 1):
                x = round(x0 + (x1 - x0) * i / n)
                y = round(y0 + (y1 - y0) * i / n)
                if in_glass(x, y, art):
                    pl.put(x, y, C(BARK[0]))
                    if in_glass(x, y - 1, art) and pl.get(x, y - 1) and pl.get(x, y - 1)[1] not in BARK:
                        pl.put(x, y - 1, C(BARK[1]))
    for (fx, fy) in flowers:
        for (dx, dy, i) in ((0, 0, 0), (-1, 0, 1), (1, 0, 1), (0, -1, 1), (0, 1, 2), (1, 1, 3), (-1, 1, 2)):
            if in_glass(fx + dx, fy + dy, art):
                pl.put(fx + dx, fy + dy, C(PETAL[i]))


def window_frame(v):
    """The cream sash frame, in shade on the room's side: lit along its inner edges where the
    sky's light falls on them."""
    pl = v.base
    art = v.art
    x0, x1 = FRAME_X
    y0 = HEAD[art]
    for y in range(y0, GLASS_BOTTOM + 2):
        for x in range(x0, x1 + 1):
            if in_glass(x, y, art) or not v.free(x, y):
                continue
            outer = x in (x0, x1) or y == y0
            inner = (x in (x0 + 1, x1 - 1) or y == y0 + 1 or y == GLASS_BOTTOM + 1)
            if x in MULLIONS or (art and y == TRANSOM):
                st = 5.6 if (x in MULLIONS and y % 9 == 4) else 5.0
            elif outer:
                st = 3.4
            elif inner:
                st = 6.0
            else:
                st = 4.6
            pl.put(x, y, M('sash', st, 0.8))


def sill(v):
    """The deep painted sill: its top in the morning light, a rounded nose, a shadow under it."""
    pl = v.base
    for x in range(2, 62):
        g = (ck.noise(x // 6, 3, 5) - 0.5) * 0.4
        pl.put(x, SILL_Y, M('sash', 5.4 + g, 0.8))
        pl.put(x, SILL_Y + 1, M('sash', 6.6 + g, 0.9))
        pl.put(x, SILL_Y + 2, M('sash', 7.2 + g, 0.9))
        pl.put(x, SILL_Y + 3, M('sash', 8.0 if x > 2 else 6.0, 0.9))
        pl.put(x, SILL_Y + 4, M('sash', 4.4, 0.5))
        pl.put(x, SILL_Y + 5, M('sash', 1.6, 0.3))
    for x in (1, 62):
        for y in range(SILL_Y + 1, SILL_Y + 5):
            pl.put(x, y, M('sash', 3.0, 0.4))


def wall_colour(x, y):
    t = y / 63
    g = [a + (b - a) * t for a, b in zip(rgb(WALL[0]), rgb(WALL[1]))]
    # the window's light spilling onto the wall beside and below it
    d = max(0.0, 1 - math.hypot(max(0, abs(x - 32) - 24) / 8, max(0, y - 58) / 5 if y > 58 else 0))
    if y < 28:
        d *= max(0.0, (y - 20) / 8)
    g = [g[0] + 26 * d, g[1] + 16 * d, g[2] + 8 * d]
    return hexc([round(c / 2) * 2 for c in g])


def wall(v):
    for y in range(64):
        for x in range(64):
            if v.free(x, y) and not ck.near_calm(x, y):
                v.base.put(x, y, C(wall_colour(x, y)))


def rolling_pin(v):
    """A wooden rolling pin on two pegs, top left."""
    pl = v.base
    y = 11
    for x in range(1, 11):
        h = 3 <= x <= 8
        if h:
            pl.put(x, y - 1, M('bamboo', 6.4, 0.8))
            pl.put(x, y, M('bamboo', 5.2, 0.7))
            pl.put(x, y + 1, M('bamboo', 3.4, 0.5))
        else:
            pl.put(x, y, M('bamboo', 4.6, 0.6))
    for px in (2, 9):
        pl.put(px, y + 2, M('walnut', 3.0, 0.5))


# ---- the pie

def pie_top(x, y):
    """(u, v) of pixel (x, y) on the pie's top, as a unit disc seen from a little above."""
    return (x - PIE_X + 0.5) / PIE_RX, (y - PIE_CY) / PIE_RY


def pie(v):
    pl = v.base
    # the dish under the crust, narrowing to its foot on the sill
    for y in range(PIE_CY + 6, SILL_Y + 3):
        j = y - (PIE_CY + 6)
        half = PIE_RX - 0.2 - 0.7 * j
        for x in range(int(round(PIE_X - half)), int(round(PIE_X + half))):
            n = (x - PIE_X + 0.5) / half
            st = 7.0 if j == 0 else 5.8 if n < -0.4 else 4.8 if n < 0.45 else 3.6
            if abs(n) > 0.92:
                st -= 1.2
            if y == SILL_Y + 2:
                st -= 1.8
            pl.put(x, y, M('dish', st, 0.8))
    # a soft shadow on the sill at the dish's foot
    for x in range(PIE_X - 13, PIE_X + 14):
        for y in (SILL_Y + 2, SILL_Y + 3):
            p = pl.get(x, y)
            if p and p[1] == 'sash' and abs(x - PIE_X + 0.5) < (12.5 if y == SILL_Y + 2 else 10):
                pl.put(x, y, M('sash', 5.0 if y == SILL_Y + 2 else 6.4, 0.6))
    # the top: crimped rim, then the woven lattice over the cherries
    for y in range(int(PIE_CY - PIE_RY) - 1, int(PIE_CY + PIE_RY) + 2):
        for x in range(PIE_X - 15, PIE_X + 15):
            u, w = pie_top(x, y)
            r = math.hypot(u, w)
            if r > 1.0:
                continue
            if r > 0.8:
                a = math.atan2(w * PIE_RY, u * PIE_RX)
                i = int(math.floor((a + math.pi) / (2 * math.pi) * 30))
                back = w < 0
                st = (7.6 if back else 6.8) if i % 2 == 0 else (6.4 if back else 5.4)
                if r > 0.95:
                    st -= 1.2 if back else 1.8
                elif r < 0.85:
                    st -= 0.8
                pl.put(x, y, M('pastry', st, 0.9))
                continue
            pl.put(x, y, lattice(x, y, u, w))
    # the crust's crimped front lip, a row below the top's edge, scalloped
    for x in range(PIE_X - 14, PIE_X + 14):
        u = (x - PIE_X + 0.5) / PIE_RX
        if abs(u) > 0.97:
            continue
        y = int(math.floor(PIE_CY + PIE_RY * math.sqrt(1 - u * u) + 0.5)) + 1
        bump = (x - PIE_X) % 3
        pl.put(x, y, M('pastry', 6.2 if bump == 0 else 5.0 if bump == 1 else 3.6, 0.8))


STRIPS_X = (-7, -1, 5)                # the strips running away from us: their left columns, from the middle
STRIPS_Y = (-3, 0, 3)                 # the strips across, as rows from the middle


def lattice(x, y, u, w):
    dx = x - PIE_X
    dy = y - PIE_CY
    sx = [i for i, c in enumerate(STRIPS_X) if c <= dx <= c + 1]
    sy = [j for j, c in enumerate(STRIPS_Y) if dy == c]
    left = bool(sx) and dx == STRIPS_X[sx[0]]
    if sx and sy:
        if (sx[0] + sy[0]) % 2 == 0:
            return M('pastry', 7.6 if left else 6.6, 0.9)
        return M('pastry', 7.8 if w <= 0 else 7.2, 0.9)
    if sx:
        i = sx[0]
        # beside a strip it dips under, a shade darker
        under = any(abs(dy - c) == 1 for j, c in enumerate(STRIPS_Y) if (i + j) % 2)
        st = (7.2 if left else 5.6) - (1.0 if under else 0.0) - 0.4 * max(0.0, w)
        return M('pastry', st, 0.9)
    if sy:
        under = any(abs(dx - c - 0.5) <= 1.5 for i, c in enumerate(STRIPS_X) if (i + sy[0]) % 2 == 0)
        return M('pastry', (7.4 if w <= 0 else 6.8) - (1.0 if under else 0.0), 0.9)
    # the cherries between the strips: deep and glossy, a glint here and there
    st = 3.2 + 1.4 * max(0.0, -w) + (ck.noise(x, y, 31) - 0.5) * 1.6
    if any(dy == c + 1 for c in STRIPS_Y):
        st -= 1.0                       # in the strip's shadow
    if ck.noise(x, y, 44) > 0.88:
        st = 7.0
    return M('cherry', st, 0.7)


# ---- what lies beside it

def towel(v):
    """A red gingham tea towel, folded on the sill at the left of the pie and hanging over its nose."""
    pl = v.base

    def check(x, y):
        a = (x // 2) % 2 == 0
        b = (y // 2) % 2 == 0
        return 3 if (a and b) else 1 if (a or b) else 0     # 3 red, 1 pink, 0 white

    STEP = {3: 3.6, 1: 5.8, 0: 8.0}
    # lying on the sill: rows 55-58, a fold along its back edge
    for y in range(SILL_Y - 1, SILL_Y + 3):
        for x in range(5, 17):
            c = check(x, y)
            st = STEP[c] - (1.0 if y == SILL_Y - 1 else 0.0) + (0.4 if y == SILL_Y + 2 else 0)
            pl.put(x, y, M('gingham', st, 0.8))
    # hanging over the nose, its hem a little uneven, a fold down the middle in shade
    for y in range(SILL_Y + 3, 64):
        for x in range(7, 16):
            if y == 63 and x in (7, 15):
                continue
            c = check(x, y)
            st = STEP[c] - (1.4 if x in (11, 12) else 0.0) - (0.9 if y == SILL_Y + 3 else 0.0) - 0.4 * (y - 59) / 4
            pl.put(x, y, M('gingham', st, 0.7))


def cherries(v):
    """Two loose cherries on the sill, their stems joined."""
    pl = v.base
    for (cx, cy) in ((50, 57), (54, 57)):
        pl.put(cx, cy, M('cherry', 6.6, 0.8))
        pl.put(cx + 1, cy, M('cherry', 5.0, 0.7))
        pl.put(cx, cy + 1, M('cherry', 4.6, 0.7))
        pl.put(cx + 1, cy + 1, M('cherry', 3.4, 0.6))
        pl.put(cx - 1, cy + 1, M('cherry', 5.4, 0.7))
        pl.put(cx - 1, cy, M('cherry', 7.4, 0.8))
    for (x, y) in ((50, 56), (51, 55), (52, 54), (53, 55), (54, 56)):
        pl.put(x, y, M('leaf', 5.4, 0.8))
    pl.put(53, 54, M('leaf', 6.4, 0.8))
    pl.put(54, 53, M('leaf', 5.6, 0.8))
    for x in range(48, 57):
        p = pl.get(x, SILL_Y + 2)
        if p and p[1] == 'sash':
            pl.put(x, SILL_Y + 2, M('sash', 5.6, 0.6))


# ---- the steam and its pi

def pi_pixels(art):
    x0, y0 = PI_AT[art]
    return [(x0 + i, y0 + j) for j, row in enumerate(PI_GLYPH) for i, c in enumerate(row) if c == '#']


def smooth01(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def steam_field(art):
    """The steam's density, frame by frame: an array (N, 64, 64) in 0..1. Each pixel of the pi is a
    puff of the column of steam rising from the pie: the column curls up into the pi's place and
    sharpens, holds, then the pi drifts up and apart in long soft wisps as it fades. A faint
    wavering column keeps rising from the pie under it."""
    x0, y0 = PI_AT[art]
    cx = x0 + 4.0
    foot = y0 + len(PI_GLYPH)
    rise = 4.0 if art else 2.4
    rnd = random.Random(7)
    puffs = [(x, y, rnd.random(), rnd.random()) for (x, y) in pi_pixels(art)]
    yy, xx = np.mgrid[0:64, 0:64].astype(float)
    out = np.zeros((N, 64, 64))
    for k in range(N):
        acc = np.zeros((64, 64))
        for (tx, ty, ph, ph2) in puffs:
            if k in HOLD:
                px, py, sx, sy, wgt = tx, ty, 0.42, 0.42, 1.0
            elif k in DRIFT:
                s = (k - DRIFT[0] + 1) / len(DRIFT)
                e = s ** 1.1
                px = tx + (tx - cx) * 0.35 * e + 1.3 * e * math.sin(2 * math.pi * (ph + 0.3 * (ty - y0) / 8))
                py = ty - rise * e - 0.8 * e * ph2
                sx = 0.42 + 0.45 * e
                sy = 0.42 + 1.1 * e
                wgt = (1 - s) ** 1.2
            else:
                s = (k - FORM[0] + 1) / (len(FORM) + 1)
                e = 1 - (1 - s) ** 2
                # where it starts: somewhere up the column rising from the pie
                h = ph2
                cy0 = foot + 1 + h * (STEAM_FROM - foot - 2)
                cx0 = cx + 1.1 * math.sin(2 * math.pi * (h * 0.8 + 0.15)) + (tx - cx) * 0.15
                bend = math.sin(math.pi * e) * 1.2 * (1 if tx > cx else -1)
                px = cx0 + (tx - cx0) * e + bend
                py = cy0 + (ty - cy0) * e
                sx = 0.42 + 0.5 * (1 - e)
                sy = 0.42 + 1.2 * (1 - e)
                wgt = smooth01(s * 1.2) * (0.42 / sx) ** 0.5 * 0.95
            acc += wgt * np.exp(-((xx - px) ** 2 / (2 * sx * sx) + (yy - py) ** 2 / (2 * sy * sy)))
        # the column rising from the pie: faint, wavering slowly, stronger while it feeds the pi
        col = 0.24 if k in HOLD else 0.34
        for i in range(STEAM_FROM - foot + 1):
            y = STEAM_FROM - i
            h = i / max(1, STEAM_FROM - foot)
            x = cx + 0.9 * math.sin(2 * math.pi * (h * 0.8 - k / N)) - 0.3
            fade = smooth01(h * 3) * (1 - 0.35 * h)
            acc += col * fade * np.exp(-((xx - x) ** 2 + ((yy - y) * 1.6) ** 2) / (2 * 0.6 ** 2))
        out[k] = acc
    a = np.clip((out - 0.08) / 0.85, 0.0, 1.0)
    if not art:
        a[:, :HEAD[False] + 2, :] = 0.0      # on the face the steam stays on the glass, under the clock
    return settle(a)


def settle(a, r=3):
    """Close every pixel's light over time: a dip shorter than 2r+1 frames between two brighter moments
    is filled in, so no pixel goes dark and lights again within that time."""
    n = len(a)
    dil = np.stack([np.max([a[(k + d) % n] for d in range(-r, r + 1)], axis=0) for k in range(n)])
    clo = np.stack([np.min([dil[(k + d) % n] for d in range(-r, r + 1)], axis=0) for k in range(n)])
    return np.maximum(a, clo)


def steam_frames(v):
    """The steam as frames of colours over what lies behind it."""
    a = steam_field(v.art)
    behind = v.compose(v.base, 0)
    out = []
    for k in range(N):
        d = {}
        ys, xs = np.nonzero(a[k] > 0.05)
        for y, x in zip(ys, xs):
            x, y = int(x), int(y)
            if not v.art and ck.near_calm(x, y):
                continue
            q = round(min(0.95, a[k, y, x]) * 16) / 16
            if q <= 0:
                continue
            b = behind.get((x, y)) or wall_colour(x, y)
            d[(x, y)] = mix(b, STEAM_INK, q)
        out.append(d)
    return out


# ---- the picture

def paint(v):
    wall(v)
    if not v.art:
        rolling_pin(v)
        ck.wall_plant(v, 59, 17)
    view(v)
    window_frame(v)
    sill(v)
    pie(v)
    towel(v)
    cherries(v)
    # the morning light through the glass, warm on the sill, the pie's top and the towel
    v.tints.append((ck.sunbeam((18, 36), (0.45, 1.0), 26, 30, 0.9), ck.SUNLIGHT))
    v.anim('steam', steam_frames(v), lit=False)


if __name__ == '__main__':
    ck.build(SLUG, paint, META, n=N, speed_ms=SPEED_MS, background=BG)
