"""overwater-huts: Overwater Huts, a design of Summer Postcards (2027-06-12).

The picture. Late morning over a lagoon. A big hut stands on slim stilts: a deep, shaggy
honey-coloured thatched roof with a ridge, seen from its corner so that its front lies in the
sun and its side in shade, dark wood walls, an open front with a pale curtain, and a small
deck with a ladder into the water. A wooden walkway swings out from the deck and curves back
past three more huts, each smaller. Behind them a steep green volcanic peak stands over the
reef's white line of surf, and two palms lean from a spit of sand. The water is so clear that
the sand shows: deep blue beyond the reef, then turquoise, then pale aqua, with soft dark
coral heads and the hut's shadow lying on the floor. The peak, the huts and the bay are our own.

The loop, 48 frames at 200 ms (9.6 s). The story: a spotted eagle ray, wider than it is long,
glides in from the lower left, rises under the hut's deck, behind its front stilts, and curves
down and out at the right. It is drawn at two headings, each held and each turned over for the way down,
and beats its wings slowly: the tips curl up and in, and the span narrows. Its shadow lies
below it on the sand. The lagoon is empty before and after it. A wide net of sunlight shifts
slowly on the sand, the surf swells once and the curtain stirs once.

The face. The hut's ridge is at row 27 and everything else keeps to the side columns: the peak
on the left, the palms on the right. The art version has the roof and the peak high in the sky.

Flicker. The ray is about two pixels a frame and eight long, so a pixel sees it for four
frames. Its body and wings are within 12 luma of each other, so the pattern does not blink as it
passes; its spots lie where few pixels would blink, and rest_spots() leaves out the rest. Its
tail follows the curve it has just swum, so each pixel goes from body to tail to clear water
and darkens once. The net of light changes by a few luma a frame.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import postcards_kit as pk  # noqa: E402
from postcards_kit import N, mix, noise, shade, stops_colour, hold, vnoise  # noqa: E402

SLUG = 'overwater-huts'
META = {"title": "Overwater Huts", "category": "nature",
        "description": "A spotted ray glides beneath thatched huts on stilts over a clear turquoise "
                       "lagoon. #lagoon #summer #pixelart"}

pk.register_ramps({
    'sp_thatch': pk.make_ramp(['#5A3234', '#96603A', '#D4963E', '#F4C466', '#FFEBAE']),
    'sp_hutwood': pk.make_ramp(['#24142A', '#452634', '#70423C', '#A06A4C', '#D09C6C']),
    'sp_peak': pk.make_ramp(['#1C4A66', '#23685E', '#3E9058', '#84BC60', '#CFE08A']),
})

SKY = [(0, '#4E9EE8'), (12, '#70B6F0'), (24, '#A0D2F4'), (31, '#D4EEF6')]
# The water, as (share of the way from the horizon to the panel's foot, colour)
WATER = [(0, '#1C62B0'), (9, '#1F7CC0'), (14, '#16A2BE'), (30, '#22BCC2'), (46, '#4CD2C6'),
         (62, '#84E2CC'), (80, '#AEEBD0'), (100, '#CBF0D2')]

ART = dict(
    horizon=31, surf=34,
    roof=dict(rl=(35, 8), rr=(44, 8), el=(24, 29), er=(50, 30), es=(58, 26)),
    wall=(27, 48, 56), floor=42, opening=(32, 42), deck=(19, 52, 59), stilts=(20, 30, 40, 50), water=51, foot=57, ladder=22,
    peak=[(-1, 24), (2, 21), (5, 17), (7, 11), (9, 7), (11, 5), (13, 6), (14, 9), (16, 11), (18, 16), (21, 19), (25, 25), (30, 29), (35, 33)],
    summit=11,
    clouds=[(28, 22, 1.2), (57, 6, 0.75)],
    palms=[((62, 34), (58, 12), 1.15)], spit=(55, 35),
    huts=[(8, 38, 13, 8), (19, 36, 9, 6), (25, 35, 5, 4)],
    walk=[(22, 43), (14, 43), (7, 42), (3, 40), (5, 38.5), (12, 37.5), (19, 36.5), (27, 35.5)],
    corals=[(5, 47, 5.0, 1.7), (12, 47, 2.6, 1.0), (61, 47, 4.0, 1.6), (19, 46, 1.8, 0.8)],
    path=((-10, 70), (14, 47), (48, 49), (77, 65)))
FACE = dict(
    horizon=31, surf=34,
    roof=dict(rl=(35, 27), rr=(43, 27), el=(26, 39), er=(49, 40), es=(56, 37)),
    wall=(29, 47, 54), floor=47, opening=(33, 42), deck=(21, 51, 57), stilts=(22, 31, 40, 49), water=54, foot=59, ladder=24,
    peak=[(-1, 24), (1, 21), (2, 17), (4, 13), (6, 12), (7, 14), (8, 18), (10, 23), (12, 27), (16, 29), (21, 31), (26, 33)],
    summit=5,
    clouds=[(20, 29, 0.55), (58, 29, 0.62)],
    palms=[((62, 36), (60, 17), 0.85)], spit=(55, 36),
    huts=[(8, 39, 12, 7), (18, 37, 8, 5), (24, 35, 5, 4)],
    walk=[(23, 48), (14, 47), (7, 45), (3, 42), (5, 40), (12, 38.5), (18, 37.5), (27, 36)],
    corals=[(5, 50, 4.6, 1.5), (15, 51, 2.6, 0.9), (61, 47, 3.6, 1.5), (18, 43, 2.0, 0.8)],
    path=((-10, 70), (13, 47), (48, 52), (77, 66)))


def put(f, x, y, c):
    if 0 <= x < N and 0 <= y < N:
        f[(x, y)] = c


def add(f, x, y, c, a):
    """Mix a colour over a pixel, in eighths, so the colours stay few."""
    a = round(a * 8) / 8
    if (x, y) in f and a > 0:
        f[(x, y)] = mix(f[(x, y)], c, min(1.0, a))


def along(pts, x):
    """y at x along a line of points."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return None


# ---- far things

PUFFS = [(-1.5, -2.6, 5.0), (-7, 2.0, 3.8), (5, 0.6, 4.6), (10.5, 3.8, 2.0), (-11.5, 4.6, 1.5), (-4, 2, 4)]


def clouds(f, v, L):
    for (cx, cy, s) in L['clouds']:
        base = cy + 5.4 * s
        for y in range(N):
            for x in range(N):
                if y > base or (not v.art and pk.in_calm(x, y)):
                    continue
                best = None
                for (px, py, r) in PUFFS:
                    dx, dy = x + 0.5 - cx - px * s, y + 0.5 - cy - py * s
                    if math.hypot(dx, dy) <= r * s:
                        lit = (-dx * 0.6 - dy) / (r * s)
                        best = lit if best is None else max(best, lit)
                if best is not None:
                    f[(x, y)] = '#FFFFFF' if best > 0.15 else '#EAF4FA' if best > -0.45 else '#C4DDF0'


RIDGES = [-30, -6.5, -3.6, 0.2, 2.6, 6.4, 9, 30]


def peak(f, v, L):
    H = L['horizon']
    top = L['summit']
    for x in range(N):
        y0 = along(L['peak'], x)
        if y0 is None:
            continue
        for y in range(round(y0), H):
            d = y - y0
            # ridges fan out from the summit, unevenly: each has its sunny flank on the left
            fan = (x - top + 2.2 * (vnoise(x, y, 5, 8) - 0.5)) / (0.9 + 0.12 * (y - L['peak'][4][1]))
            r = next(((fan - a) / (b - a) for a, b in zip(RIDGES, RIDGES[1:]) if a <= fan < b), 0.5)
            s = 6.2 if x <= top else 4.8
            s += -2.0 if r < 0.4 else 1.5 if r > 0.72 else 0
            s += 1.0 * round(2 * (vnoise(x * 1.6, y, 3.4, 15) - 0.5))        # trees in soft clumps
            if d < 1:
                s += 1.2 if x <= top else 0.3
            c = shade('sp_peak', s)
            f[(x, y)] = mix(c, '#A8D8EC', 0.16 + 0.22 * max(0, (y - H + 7) / 7))
    for x in range(N):                                    # the low green shore at its foot
        y0 = along(L['peak'], x)
        if y0 is not None:
            put(f, x, H - 1, shade('sp_leaf', 4.6 + 1.2 * noise(x // 2, 3, 1)))


def palm(f, foot, crown, s):
    (x0, y0), (x1, y1) = foot, crown
    for y in range(int(y1), int(y0) + 1):
        t = (y0 - y) / (y0 - y1)
        x = x0 + (x1 - x0) * (t ** 1.6) + 0.8 * math.sin(math.pi * t)
        put(f, int(x), y, shade('sp_timber', 7.6 if y % 3 else 5.6))
    for (dx, dy, droop, step) in ((-6.5, -0.5, 3.4, 4.6), (-5.0, -4.0, 2.2, 6.6), (-1.6, -5.0, 0.8, 7.4), (3.0, -4.6, 1.6, 6.0),
                                  (6.0, -1.8, 3.0, 4.8), (5.0, 2.0, 2.4, 3.6), (-4.0, 2.6, 2.2, 3.4)):
        m = 14
        for i in range(m + 1):
            t = i / m
            x = x1 + 0.5 + dx * s * t
            y = y1 + dy * s * math.sin(t * math.pi * 0.62) / math.sin(math.pi * 0.62) + droop * s * t ** 2.2
            put(f, int(math.floor(x)), int(math.floor(y)), shade('sp_leaf', step))
            if 0.2 < t < 0.85:
                put(f, int(math.floor(x)), int(math.floor(y)) + 1, shade('sp_leaf', step - 1.8))
    put(f, x1, y1 + 1, '#8A5A34')


def spit(f, L):
    x0, y = L['spit']
    for x in range(x0, N):
        put(f, x, y - 1, shade('sp_sand', 8 if x > x0 + 1 else 6.4))
        put(f, x, y, shade('sp_sand', 8.8) if x > x0 else '#8FE4D0')
        if x > x0 + 2:
            put(f, x, y + 1, shade('sp_sand', 6.8) if x > x0 + 4 else '#BFEFD8')
    for x in range(x0 + 4, N):
        put(f, x, y - 2, shade('sp_leaf', 5.6 if x % 3 else 4.2))


# ---- the lagoon

def coral(L, x, y):
    """How strongly a coral head darkens the floor here, 0..1."""
    best = 0.0
    for (cx, cy, rx, ry) in L['corals']:
        d = math.hypot((x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry) + 0.35 * (vnoise(x, y * 2, 2.6, 4) - 0.5)
        best = max(best, 1.0 if d < 0.75 else 0.5 if d < 1.12 else 0.0)
    return best


def net(x, y, k, n):
    """The net of sunlight on the sand, 0..1: the lines between two slow fields of soft cells,
    which go once round a small circle in a loop."""
    a = 2 * math.pi * k / n
    u, w = x + 1.6 * math.cos(a), (y + 0.7 * math.sin(a)) * 1.9
    p = vnoise(u + 40, w + 9, 8.0, 21) - vnoise(u + 3, w + 60, 7.0, 33)
    return max(0.0, 1.0 - abs(p) / 0.17)


def hut_shadow(L, x, y):
    """The shade on the sand below the hut: the sun is high on the left, so it lies a little right."""
    x0, x1, x2 = L['deck']
    top, low = L['water'] - 1, L['foot'] + 1
    if not top <= y <= low:
        return 0.0
    t = (y - top) / (low - top)
    left, right = x0 + 4 + 4 * t, x2 + 2 + 3 * t
    left += 1.6 * (noise(y, 2, 3) - 0.5)
    if y > low - 2 * noise(x // 2, 6, 3):
        return 0.0
    return 1.0 if left + 1 <= x <= right - 1 else 0.5 if left <= x <= right else 0.0


def lagoon(f, v, L, k):
    H, R = L['horizon'], L['surf']
    n = v.n
    s = hold(k, n, (4, 20), (24, 44))
    for y in range(H, N):
        for x in range(N):
            wob = 2.4 * (vnoise(x, y * 1.5, 9, 12) - 0.5) if y > R + 2 else 0
            t = 100 * (y + wob - H) / (N - 1 - H)
            t = round(t / 5) * 5 if y > R else t
            c = stops_colour(WATER, max(0, t))
            deep = (y - R) / (N - 1 - R)
            if deep > 0.12:
                w = net(x, y, k, n) * min(1.0, (deep - 0.12) / 0.4)
                c = mix(c, '#F6FFE2', 0.48 * round(w * 5) / 5)
                h = hut_shadow(L, x, y)
                if h:
                    c = mix(c, '#1C7C98', 0.46 * h)
                q = coral(L, x, y)
                if q:
                    lit = vnoise(x, y * 2, 2.2, 6) > 0.58 and q == 1
                    c = mix(c, '#2E8C92' if lit else '#1B6484', 0.75 * q)
            f[(x, y)] = c
    for x in range(N):                                     # the surf on the reef
        a = 0.62 + 0.38 * noise(x // 3, 5, 2)
        swell = round(s * 5) / 5
        add(f, x, R, '#FFFFFF', a)
        if noise(x // 4, 9, 2) > 0.35:
            add(f, x, R - 1, '#FFFFFF', 0.75 * swell)
        add(f, x, R + 1, '#D8FBF2', 0.35 + 0.3 * swell)


# ---- the walkway and the far huts

def walkway(f, L):
    pts = L['walk']
    seen = {}
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        m = int(max(abs(x1 - x0), abs(y1 - y0)) * 3) + 1
        for i in range(m + 1):
            t = i / m
            x, y = int(math.floor(x0 + (x1 - x0) * t)), int(math.floor(y0 + (y1 - y0) * t))
            near = (y - L['surf']) / (pts[0][1] - L['surf'])
            seen.setdefault((x, y), near)
    for (x, y), near in sorted(seen.items(), key=lambda a: a[0][1]):    # posts, back to front
        if x < pts[0][0] - 2 and x % (5 if near > 0.6 else 4) == 1 and (x, y + 1) not in seen:
            for j in range(1, 2 + round(3.4 * max(0, near))):
                put(f, x, y + j, shade('sp_hutwood', 3.4))
        elif near > 0.5 and (x, y + 1) not in seen:
            put(f, x, y + 1, shade('sp_hutwood', 3.6))
    for (x, y), near in seen.items():
        put(f, x, y, shade('sp_plank', 8.6 if x % 3 else 7.4))


def far_hut(f, cx, base, w, h):
    """A small hut on the walkway: a hipped roof with a ridge, a dark wall with an open front, stilts."""
    half = w / 2
    ridge = max(1, round(w * 0.24))
    wall = max(2, round(h * 0.45))
    eave = base - wall
    rise = max(2, round(h * 0.62))
    x0, x1 = int(cx - half), int(cx - half) + w - 1
    for y in range(eave, base):
        for x in range(x0 + 1, x1):
            side = x > x1 - max(2, w * 0.28)
            put(f, x, y, shade('sp_hutwood', 2.6 if side else 4.2))
    if w >= 8:
        for y in range(eave + 1, base):
            put(f, x0 + 3, y, '#F4E8DC')
            for x in range(x0 + 4, x0 + (7 if w > 9 else 5)):
                put(f, x, y, '#3A2238')
    for x in range(x0, x1 + 1):
        put(f, x, base, shade('sp_plank', 8))
    for j in range(rise + 1):
        t = j / rise
        a = round(ridge + (half - ridge) * t)
        for x in range(round(cx - 0.5) - a, round(cx - 0.5) + a + 1):
            side = x - (cx - 0.5) > ridge * 0.6 + (a - ridge) * 0.45
            step = (4.0 if side else 7.4) - (1.6 if j == rise else 0.9 if j == rise // 2 and w > 6 else 0)
            put(f, x, eave - rise + j, shade('sp_thatch', 5.0 if j == 0 else step))
    for x in range(x0 + 1, x1 + 1, 3 if w > 6 else 2):
        for y in range(base + 1, base + 1 + max(1, w // 4)):
            put(f, x, y, shade('sp_hutwood', 3))


# ---- the near hut

def thatch(f, v, L):
    r = L['roof']
    (lx, ly), (rx, ry), (ex, ey), (fx, fy), (sx, sy) = r['rl'], r['rr'], r['el'], r['er'], r['es']
    tall = ey - ly

    def edge(p, q, t, sag):
        """A hip of the roof: a line with a little sag, steeper at the top."""
        return p[0] + (q[0] - p[0]) * (t + sag * math.sin(math.pi * t)), p[1] + (q[1] - p[1]) * t
    for y in range(ly, max(ey, fy) + 3):
        for x in range(N):
            t = (y - ly) / tall
            # the front plane, between its two hips
            xl = edge((lx, ly), (ex, ey), min(1, t), -0.07)[0]
            xr = edge((rx, ry), (fx, fy), min(1, t), -0.05)[0]
            u = (x + 0.5 - xl) / max(1, xr - xl)
            if 0 <= u <= 1:
                low = ey + (fy - ey) * u
                fringe = 0.4 + 1.9 * noise(x, 4, 17)
                if y <= low + fringe:
                    straw = noise(int((u - 0.5) * (ex - fx) * -1.0 + 40), 2, 5)
                    s = 7.5 - 1.4 * t - 0.6 * u + 1.7 * (straw - 0.5)
                    band = (t * 3.0 + 0.10 * noise(x // 2, 7, 3)) % 1.0
                    if t > 0.1 and band < (0.14 if tall > 15 else 0.2):
                        s -= 1.7                            # the shade under each layer of thatch
                    elif band > 0.8:
                        s += 0.7
                    if y > low:
                        s = 4.6 + 2 * (straw - 0.5)
                    if y <= ly:
                        s = 8.6
                    f[(x, y)] = shade('sp_thatch', s)
                continue
            # the side plane, in shade, from the right hip to the far corner
            if x + 0.5 > xr:
                ts = (y - ry) / (sy - ry)
                xs = edge((rx, ry), (sx, sy), min(1, max(0, ts)), -0.06)[0]
                if x + 0.5 <= xs + 0.3:
                    q = (x + 0.5 - fx) / max(1, sx - fx)
                    low = fy + (sy - fy) * max(0, q)
                    if y <= low + 0.3 + 1.6 * noise(x, 8, 17):
                        s = 3.9 - 0.7 * t + 1.2 * (noise(x + y // 5, 2, 9) - 0.5)
                        if t > 0.1 and (t * 3.0) % 1.0 < 0.14:
                            s -= 0.9
                        f[(x, y)] = shade('sp_thatch', s)
    for x in range(lx - 1, rx + 1):                         # the ridge, bound with darker thatch
        put(f, x, ly, shade('sp_thatch', 6.4 if x % 3 else 4.2))
        if v.art:
            put(f, x, ly - 1, shade('sp_thatch', 8.6 if x % 3 else 7.2))


def near_hut(f, v, L, k):
    x0, x1, x2 = L['wall']
    D = L['floor']
    top = L['roof']['el'][1] - 1
    o0, o1 = L['opening']
    back = L['roof']['er'][1] - L['roof']['es'][1]
    d0, d1, d2 = L['deck']
    # walls: the front in boards, the side in shade, its foot rising away from us
    for x in range(x0, x2 + 1):
        lift = 0 if x <= x1 else round((x - x1) * 2 / max(1, x2 - x1))
        for y in range(top - (0 if x <= x1 else round(back * (x - x1) / (x2 - x1)) - 1), D - lift):
            if x <= x1:
                c = shade('sp_hutwood', 5.2 if (x - x0) % 2 else 4.2)
                if y <= top + 3:
                    c = shade('sp_hutwood', 2.6)           # the eave's shade
            else:
                c = shade('sp_hutwood', 2.8 if (x - x1) % 2 else 2.2)
            put(f, x, y, c)
    for x in (x0, x1):
        for y in range(top + 2, D):
            put(f, x, y, shade('sp_hutwood', 7))
    # the open front: a cool dim room with a low bed, framed in lighter wood
    for y in range(top + 2, D):
        for x in range(o0, o1 + 1):
            c = mix('#2A1C3C', '#5C3848', (y - top) / (D - top))
            put(f, x, y, c)
    for x in range(o0 + 3, o1):
        put(f, x, D - 2, '#F0DCD0')
        put(f, x, D - 1, '#E8705C')
    put(f, o1 - 1, D - 3, '#FFF2E4')
    put(f, o1 - 2, D - 3, '#E8D0CC')
    for y in range(top + 2, D):
        put(f, o0 - 1, y, shade('sp_hutwood', 7.4))
        put(f, o1 + 1, y, shade('sp_hutwood', 7.4))
    # a window in the shaded side
    wy = (top + D) // 2
    for x in range(x1 + 3, x2 - 1):
        put(f, x, wy - 1, '#6C5070')
        put(f, x, wy, '#4A3658')
    # the curtain, tied to the left of the opening, stirs once
    s = hold(k, v.n, (26, 31), (33, 40))
    H = D - top - 2
    for j in range(H):
        t = j / max(1, H - 1)
        w = 3.0 - 1.2 * math.sin(math.pi * min(1, t * 1.15)) + 1.9 * s * t ** 1.5
        for i in range(0, 6):
            a = min(1.0, max(0.0, w - i))
            if a > 0:
                c = '#FFF8EC' if i % 2 == 0 else '#E2D6DE'
                add(f, o0 + i, top + 2 + j, c, a)
    # deck: boards in the sun, a dark edge, its side running back
    for y in (D, D + 1):
        for x in range(d0, d2 + 1):
            if x > d1 + (y == D) * 2 and y == D + 1 and x > d1 + 2:
                continue
            put(f, x, y, shade('sp_plank', (9.0 if y == D else 7.8) - (1.3 if (x + y) % 4 == 0 else 0)
                               - (2.4 if x > d1 else 0)))
    for x in range(d0, d2 + 1):
        put(f, x, D + 2 - (1 if x > d1 + 2 else 0), shade('sp_hutwood', 3.0 if x <= d1 else 2.0))


def stilts(f, L, front):
    """The stilts. Above the water they are dark wood; under it they waver, pale and blue, to
    their feet on the sand. front: the row in front of the ray, else the back row."""
    D, W, F = L['floor'] + 3, L['water'], L['foot']
    for j, x in enumerate(L['stilts']):
        if front:
            for y in range(D, W):
                put(f, x, y, shade('sp_hutwood', 6.6 if y > D else 4))
            add(f, x - 1, W, '#F4FFF4', 0.75)
            add(f, x + 1, W, '#F4FFF4', 0.75)
            put(f, x, W, shade('sp_hutwood', 4.4))
            for y in range(W + 1, F + 1):
                add(f, x, y, '#2A5670', 0.75 - 0.3 * (y - W) / (F - W))
        elif x + 5 < L['deck'][2]:
            for y in range(D, W - 2):
                put(f, x + 5, y, shade('sp_hutwood', 2.4))
            for y in range(W - 2, F - 2):
                add(f, x + 5, y, '#1E5C78', 0.5)


def under_deck(f, L):
    """The shaded water seen below the deck, between the stilts."""
    d0, d1, d2 = L['deck']
    for y in range(L['floor'] + 3, L['water'] - 1):
        t = (y - L['floor'] - 3) / max(1, L['water'] - L['floor'] - 4)
        for x in range(d0 + 1 + (y - L['floor'] - 3) // 2, d2 + 1):
            add(f, x, y, '#14557A', 0.72 - 0.3 * t)


def ladder(f, L):
    x, D = L['ladder'], L['floor']
    for y in range(D - 2, L['water'] + 3):
        wet = y >= L['water']
        for i in (0, 3):
            c = shade('sp_plank', 8.6 if i == 0 else 7)
            if wet:
                add(f, x + i, y, '#4E8C98', 0.8)
            else:
                put(f, x + i, y, c)
        if (y - D) % 2 == 1 and y > D:
            for i in (1, 2):
                if wet:
                    add(f, x + i, y, '#5E9CA2', 0.7)
                else:
                    put(f, x + i, y, shade('sp_plank', 6.6))


# ---- the ray, seen from above through the water

RAY = {'b': '#194D6C', 'd': '#215773', 'm': '#4A8A9E', 's': '#B4E0D8', 't': '#35748C'}
START, GLIDES = 3, 42
# Two drawings, each gliding (wings out, tips a little back) and on the beat (tips curled up and
# in, the span two or three pixels shorter): b the body, from its rounded head to the tail,
# d the wings, m their lighter front edge, s a spot. One swims up to the right, one nearly
# level; turned upside down they swim down to the right.
CLIMB = (["mmm........",
          ".ddmm......",
          ".ddsddm.b..",
          "..ddddbbbb.",
          "..dsdbbbbb.",
          "...dbbbbdm.",
          "..bbbbddsm.",
          "..bbdddddm.",
          "....dsddm..",
          ".....ddsm..",
          "......ddm..",
          ".......dm..",
          ".......m..."],
         ["...........",
          ".mmmm......",
          ".ddsddm.b..",
          "..ddddbbbb.",
          "..dsdbbbbb.",
          "...dbbbbdm.",
          "..bbbbddsm.",
          "..bbdddddm.",
          "....dsddm..",
          ".....ddsm..",
          "......dm...",
          "......mm...",
          "..........."])
LEVEL = (["mm........",
          ".dm.......",
          ".ddm......",
          ".dsdm.....",
          "..dddm....",
          "..dsdddbb.",
          "..ddddbbbb",
          "..bbbbbbbb",
          ".bbddddsm.",
          "...dddddm.",
          "...dsddm..",
          "....dddm..",
          ".....dm...",
          ".....mm..."],
         ["..........",
          ".mm.......",
          ".ddm......",
          ".dsdm.....",
          "..dddm....",
          "..dsdddbb.",
          "..ddddbbbb",
          "..bbbbbbbb",
          ".bbddddsm.",
          "...dddddm.",
          "...dsddm..",
          "....dddm..",
          "....mm....",
          ".........."])
# the headings it holds: (from frame, drawing, turned upside down)
HEADINGS = [(0, CLIMB, False), (18, LEVEL, False), (25, LEVEL, True), (36, CLIMB, True)]


def drawn(k):
    """The ray at frame k, round its middle: {(x, y): letter}."""
    _, poses, down = [h for h in HEADINGS if h[0] <= k][-1]
    rows = poses[(k // 6) % 2]
    mx, my = 5, len(rows) // 2
    turn = -1 if down else 1
    return {(x - mx, turn * (y - my)): ch for y, row in enumerate(rows) for x, ch in enumerate(row) if ch != '.'}


def swum(L, k, back=0.0):
    """Where the ray's middle is at frame k, or was `back` pixels before: even steps along a wide curve."""
    def curve(t):
        (x0, y0), (x1, y1), (x2, y2), (x3, y3) = L['path']
        a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3
        return a * x0 + b * x1 + c * x2 + d * x3, a * y0 + b * y1 + c * y2 + d * y3
    if 'run' not in L:
        fine, run = [curve(i / 600) for i in range(601)], [0.0]
        for p, q in zip(fine, fine[1:]):
            run.append(run[-1] + math.dist(p, q))
        L['run'] = fine, run
    fine, run = L['run']
    want = run[-1] * (k - START) / GLIDES - back
    x, y = fine[min(range(601), key=lambda i: abs(run[i] - want))]
    return round(x), round(y)


def tail(L, k, body):
    """The tail at frame k: six pixels, one wide, along the curve the ray has just swum. A pixel
    goes from body to tail to clear water, so it darkens once."""
    out = []
    for i in range(60):
        q = swum(L, k, 2.5 + i / 4)
        if q not in body and q not in out:
            out.append(q)
    return out[:6]


def ray(f, L, k):
    """The ray over the sand, its soft shadow below it and its tail fading to the end."""
    if not START <= k <= START + GLIDES:
        return
    cx, cy = swum(L, k)
    body = {(cx + x, cy + y): ch for (x, y), ch in drawn(k).items()}
    for (x, y) in body:
        if (x + 1, y + 4) not in body:
            add(f, x + 1, y + 4, '#2C8C9C', 0.25)
    for q, a in zip(tail(L, k, body), (1, 1, 0.875, 0.75, 0.5, 0.375)):
        add(f, *q, RAY['t'], a)
    for (x, y), ch in body.items():
        put(f, x, y, RAY[ch])


def rest_spots(frames):
    """Where the ray's curve or a wing beat brings a spot back to a pixel too soon, leave that
    spot out for that frame: the spots stay crisp, and settle() has nothing to blur."""
    weights = [0.299, 0.587, 0.114]
    for _ in range(4):
        lum = np.array([[[sum(a * b for a, b in zip(weights, pk.rgb(f[(x, y)]))) for x in range(N)]
                         for y in range(40, N)] for f in frames])
        bad = pk._flickers(lum, pk.SPEED / 1000, pk.FLICKER_DELTA - 1, pk.FLICKER_SECONDS)
        for (x, y) in bad:
            for f in frames:
                if f[(x, y + 40)] == RAY['s']:
                    f[(x, y + 40)] = RAY['d']


def paint(v):
    L = ART if v.art else FACE
    base = {(x, y): stops_colour(SKY, y) for y in range(N) for x in range(N)}
    clouds(base, v, L)
    peak(base, v, L)
    frames = []
    for k in range(v.n):
        f = dict(base)
        lagoon(f, v, L, k)
        spit(f, L)
        for foot, crown, s in reversed(L['palms']):
            palm(f, foot, crown, s)
        under_deck(f, L)
        walkway(f, L)
        for h in reversed(L['huts']):
            far_hut(f, *h)
        stilts(f, L, False)
        ray(f, L, k)
        stilts(f, L, True)
        near_hut(f, v, L, k)
        thatch(f, v, L)
        ladder(f, L)
        frames.append(f)
    rest_spots(frames)
    pk.press(v, frames, 'lagoon')


if __name__ == '__main__':
    _, problems, code = pk.build(SLUG, paint, META, skies={'late morning': SKY})
    pk.review(SLUG, keys=(0, 15, 26, 34))
    for version in ('face', 'art'):
        pk.crop_view(SLUG, (0, 42, N - 1, N - 1), (13, 17, 26, 34), version, name=f'crop-ray-{version}.png')
    pk.finish(problems, code)
