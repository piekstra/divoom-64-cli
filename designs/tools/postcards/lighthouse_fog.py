"""lighthouse-fog: Lighthouse, the second design of Summer Postcards (2027-05-29).

The picture. A tall lighthouse in broad red and white bands stands on a headland of dark wet
rocks, with a gallery rail, a glowing lantern room and a small dark dome. Beside it are a low
white keeper's cottage with one warm window, sea grass, pink thrift and a short flight of
steps. The sun has set: a band of apricot lies on the horizon under periwinkle and slate blue,
fog in lilac, blue-grey and pale peach rolls in low over the sea, and a small sailing boat is
on its way home. The tower is our own, drawn from no real one.

The loop, 48 frames at 200 ms (9.6 s). The lantern brightens, the beam comes up to the left of
the tower, swings away from us over the sea, and goes behind the tower as the lantern eases
back. A beam that points away from us runs down towards the horizon, so as it turns it dips,
crosses the boat's sails once, and slides along the horizon to the headland. A wave breaks
softly on the rocks before the beam and another as it leaves.

The face. The tower stands at the right with its lantern at row 30, just below the clock's
space, and the beam starts level and only dips, so it never comes near the clock and nothing
is cut. In the art version the tower is nearly the panel's height, and the beam starts a
little above level and crosses the whole sky.

Flicker. The beam turns one way, so it crosses a pixel once. The fog rolls without ever
jumping: each bank is two drifting shapes that take turns, one thinning as the other thickens,
so a pixel's fog changes slowly. The beam brightens fog more than clear air, but always adds
light in one rise and one fall.
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import postcards_kit as pk  # noqa: E402
from postcards_kit import N, mix, shade, stops_colour, hold, make_ramp, smoothstep  # noqa: E402

SLUG = 'lighthouse-fog'
META = {"title": "Lighthouse", "category": "nature",
        "description": "A striped lighthouse on the rocks sweeps its beam through the evening fog as a "
                       "small boat sails home. #lighthouse #summer #pixelart"}

# The clock sits on a deep evening sky, so it is cream and the date pale apricot.
TEXT = ('#FFF6DC', '#FFE2B4')

pk.register_ramps({
    # wet rock after sunset: ink blue, slate, and a warm edge where it faces the afterglow
    'sp_lh_rock': make_ramp(['#12162E', '#262B4A', '#434870', '#7C7796', '#E0B4A0']),
    # the tower's red
    'sp_lh_red': make_ramp(['#561440', '#951F42', '#D4343E', '#F25A48', '#FF9C80']),
    # its white, lilac in shade
    'sp_lh_white': make_ramp(['#5C5A90', '#9490BE', '#D2C8DE', '#F8EDE6', '#FFFCF0']),
    # sea grass at dusk
    'sp_lh_grass': make_ramp(['#14303C', '#24504A', '#467A56', '#82A664', '#CFCF88']),
})

SKY_FACE = [(0, '#33427E'), (12, '#3F4F8E'), (25, '#56619F'), (31, '#7A78B2'), (36, '#AE8FB4'),
            (41, '#E6A898'), (46, '#FFC588')]
SKY_ART = [(0, '#33427E'), (10, '#42528F'), (20, '#5C68A6'), (28, '#8480B6'), (34, '#B592B4'),
           (39, '#E8AA98'), (44, '#FFC588')]

FACE = dict(
    sky=SKY_FACE, horizon=47, tower=(56, 22, 57, 3.6, 6.6), sun=13, boat=(9, 38),
    start=-0.135, end=-1.42,
    ground=[(12, 63), (17, 60), (23, 59), (29, 57), (34, 55), (64, 55)],
    cottage=(33, 45), steps=[(45, 63), (46, 62), (47, 61), (49, 60), (50, 59), (52, 58)],
    hill=[(0, 3), (5, 2), (10, 1), (15, 0)], clouds=[(0, 7, 12), (1, 5, 13), (0, 9, 22), (0, 5, 23)],
    thrift=[(31, 56), (39, 56), (43, 57), (62, 56)])
ART = dict(
    sky=SKY_ART, horizon=45, tower=(39, 2, 53, 4.6, 8.4), sun=11, boat=(6, 35),
    start=0.16, end=-1.40,
    ground=[(9, 63), (13, 60), (19, 58), (24, 55), (29, 52), (64, 51)],
    cottage=(49, 41), steps=[(30, 63), (31, 62), (32, 61), (34, 60), (35, 59), (36, 58), (37, 57), (38, 56), (39, 55)],
    hill=[(0, 3), (5, 2), (9, 1), (13, 0)],
    clouds=[(0, 13, 7), (3, 10, 8), (50, 63, 14), (53, 60, 15), (0, 6, 21), (54, 63, 25)],
    thrift=[(24, 56), (28, 54), (48, 53), (56, 54), (61, 53)])

BEAM = (9, 39)                 # the frames it is turning over
WARM = '#FFE2B0'


def lamp(k, n):
    return round(hold(k, n, (4, 13), (34, 45)) * 10) / 10


def add(f, x, y, c, a):
    a = round(min(1.0, a) * 16) / 16
    if (x, y) in f and a > 0:
        f[(x, y)] = mix(f[(x, y)], c, a)


def ground_at(L, x):
    g = L['ground']
    if x < g[0][0]:
        return 99
    for (a, ya), (b, yb) in zip(g, g[1:]):
        if a <= x < b:
            return ya + (yb - ya) * (x - a) / (b - a)
    return g[-1][1]


# ---- the fog: each bank two sets of puffs that drift and take turns

YY, XX = np.mgrid[0:N, 0:N] + 0.5


def puffs(y0, h, seed, shift):
    """A bank's thickness 0..1: overlapping flat puffs along row y0, h rows tall."""
    rnd = random.Random(seed)
    out = np.zeros((N, N))
    x = -30.0
    while x < N + 30:
        m = rnd.uniform(8, 12)                               # a mound: a tall puff among lower ones
        for i in (-1.5, -0.8, 0, 0.7, 1.4):
            r = h * (1.15 - 0.3 * abs(i)) * rnd.uniform(0.85, 1.1)
            w = r * rnd.uniform(1.25, 1.6)
            dy = YY - y0
            dy = np.where(dy > 0, dy * 1.3, dy)              # flat underneath, round on top
            d = np.hypot((XX - x - i * m * 0.55 - shift) / w, dy / r)
            out = np.maximum(out, np.clip((1 - d) / 0.42, 0, 1))
        x += m * rnd.uniform(2.0, 2.9)
    return out * out * (3 - 2 * out)


def bank(n, y0, h, seed, drift=12.0, phase=0.0):
    out = []
    for k in range(n):
        a = np.zeros((N, N))
        for j in (0, 1):
            t = (k / n + phase + j / 2) % 1.0
            a += math.sin(math.pi * t) ** 2 * puffs(y0, h, seed + 50 * j, drift * (t - 0.5))
        out.append(a)
    return out


# ---- the beam

def beam(v, L, k, n):
    """How bright the beam is at every pixel of frame k: a wedge from the lantern, soft at its
    edges, that thins out with distance and ends in the haze on the horizon."""
    a, b = BEAM
    if not a <= k <= b:
        return np.zeros((N, N))
    t = (k - a) / (b - a)
    turn = t * 0.75 + 0.25 * smoothstep(t)
    ang = L['start'] + (L['end'] - L['start']) * turn        # 0 level to the left, below it negative
    on = smoothstep((k - a + 1.5) / 7.5) * (1 - smoothstep((k - b + 6) / 7))
    cx, top = L['tower'][:2]
    ly = lantern_row(L)
    dx, dy = cx + 0.5 - XX, YY - ly
    ux, uy = math.cos(ang), -math.sin(ang)
    along, across = dx * ux + dy * uy, -dx * uy + dy * ux
    half = 1.6 + 0.13 * np.clip(along, 0, None)
    w = np.clip((1 - np.abs(across) / half) / 0.6, 0, 1)
    w = w * w * (3 - 2 * w) * np.clip(1 - along / (78 if v.art else 74), 0, 1) ** 0.28 * (along > 0)
    return on * w * np.clip(1 - (YY - L['horizon']) / 7, 0, 1)


def lantern_row(L):
    return L['tower'][1] + (8.5 if L is FACE else 11.0)


# ---- the sky and the sea

def backdrop(v, L):
    f = {}
    H, sx = L['horizon'], L['sun']
    for y in range(N):
        for x in range(N):
            if y < H:
                c = stops_colour(L['sky'], y)
                if y >= 28:
                    g = math.hypot((x - sx) / 24, (y - H) / 13)
                    c = mix(c, '#FFE0A0', round(0.6 * max(0, 1 - g) * 10) / 10)
            else:
                t = (y - H) / (N - H)
                c = mix('#6E76AE', '#1F3A6C', min(1, t * 1.5))
                c = mix(c, '#FFBE90', 0.65 * max(0, 1 - t * 2.4) * max(0.25, 1 - abs(x - sx) / 30))
            f[(x, y)] = c
    for (x0, x1, y) in L['clouds']:
        for x in range(x0, x1 + 1):
            add(f, x, y, '#A48CC0', 0.4 if x in (x0, x1) else 0.6)
    for (x0, x1), (ya, yb) in zip([(a[0], b[0]) for a, b in zip(L['hill'], L['hill'][1:])],
                                  [(a[1], b[1]) for a, b in zip(L['hill'], L['hill'][1:])]):
        for x in range(x0, x1):
            h = ya
            for y in range(H - h, H):
                f[(x, y)] = '#A884A8'
    rnd = random.Random(4)                                   # long low swells
    for y in range(H + 2, N, 2):
        x = rnd.randint(-4, 4)
        while x < N:
            ln = rnd.randint(4, 9)
            for i in range(x, x + ln):
                add(f, i, y, '#B4A4CC' if y < H + 8 else '#6E86B4', 0.35)
            x += ln + rnd.randint(4, 10)
    return f


BOAT = ["....m...",
        "...sm...",
        "...smj..",
        "..ssmj..",
        "..ssmjj.",
        ".sssmjj.",
        ".sssmjjj",
        "....m...",
        "hhhhhhhh",
        ".hhhhhh."]


def boat(f, L, k, n, lit, clear):
    x0, y0 = L['boat']
    y = y0 + round(0.6 * math.sin(2 * math.pi * (k / n + 0.1)) * 4) / 4
    leg = {'s': mix('#8C7CA8', '#FFFEF2', lit), 'j': mix('#A890B4', '#FFF0D0', lit),
           'm': mix('#5A4C7C', '#8E6A74', lit), 'h': mix('#453C6C', '#74506A', lit)}
    pk.lay_part(f, pk.part_cover(BOAT, leg, x0, y, levels=4), round(clear * 12) / 12)


# ---- the headland

def boulders(L, seed=3):
    """Rocks back to front: (cx, cy, rx, ry, corner, tilt), their tops along the ground line
    first, the nearer ones larger."""
    rnd = random.Random(seed)
    out = []
    for row in range(0, 4):
        x = L['ground'][0][0] + rnd.uniform(-1, 1) + row * 2.5
        while x < N + 5:
            g = ground_at(L, min(63, x))
            rx = rnd.uniform(3.0, 5.2) + 0.6 * row
            ry = rnd.uniform(2.6, 4.0) + 0.3 * row
            out.append((x, g + ry + row * 4.0 + rnd.uniform(-1.0, 0.8), rx, ry, rnd.uniform(1.5, 2.6),
                        rnd.uniform(-0.25, 0.35)))
            x += rx * rnd.uniform(1.35, 1.8)
    return out


def headland(f, L):
    """Wet boulders in three planes: a lit top, a face to the afterglow, and a side in shade."""
    for (cx, cy, rx, ry, p, tilt) in boulders(L):
        for y in range(max(0, int(cy - ry - 1)), min(N, int(cy + ry + 5))):
            for x in range(max(0, int(cx - rx - 1)), min(N, int(cx + rx + 2))):
                u, w = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
                if abs(u) ** p + (abs(w) ** p if w < 0 else 0) > 1 or y < ground_at(L, x) - 1:
                    continue
                if w < -0.42 + tilt * u:
                    s = 7.8 if u < -0.15 else 5.8
                elif u < -0.05 + 0.4 * w + tilt:
                    s = 4.2 if w < 0.35 else 3.2
                else:
                    s = 2.0 if w < 0.5 else 1.2
                if u > 0.8 or w > 1.1:
                    s = 0.6
                f[(x, y)] = shade('sp_lh_rock', s)


def turf(f, L):
    g0 = [x for x in range(N) if ground_at(L, x) <= ground_at(L, 63) + 2.2]
    for x in g0:
        g = round(ground_at(L, x))
        depth = 2 + int(2.4 * pk.vnoise(x, 1, 4, 8))
        for y in range(g, min(N, g + depth + 1)):
            f[(x, y)] = shade('sp_lh_grass', 7 if y == g else 5 if y < g + depth - 1 else 3)
        if pk.noise(x, 3, 5) > 0.62:
            f[(x, g - 1)] = shade('sp_lh_grass', 6.5)
    for (x, y) in L['thrift']:
        for dx, dy, c in ((0, -1, '#FFC0D2'), (1, -1, '#FF94B8'), (0, 0, '#D8608E')):
            if x + dx < N:
                f[(x + dx, y + dy)] = c


def steps(f, L):
    for i, (x, y) in enumerate(L['steps']):
        for dx in range(5 if y > 60 else 4):
            if x + dx < N and y < N:
                f[(x + dx, y)] = shade('sp_stone', (6.6 if dx < 2 else 5.4) if i % 2 else (3.6 if dx < 2 else 2.8))


def cottage(f, L, k, n):
    x0, y0 = L['cottage']
    W = 14
    for j in range(4):                                        # a slate roof, its left hip lit
        for x in range(x0 + 1 + (3 - j), x0 + W - 1 - (3 - j) + 0):
            f[(x, y0 + 1 + j)] = '#8E86AE' if j == 0 else ('#6C6898' if (x + j) % 4 else '#5C5888')
    for x in range(x0, x0 + W):
        f[(x, y0 + 5)] = '#3C3C66'
    for y in range(y0 - 1, y0 + 3):                           # chimney
        for x in (x0 + 9, x0 + 10):
            f[(x, y)] = shade('sp_lh_white', 2) if y == y0 - 1 else shade('sp_lh_white', 6.5 if x == x0 + 9 else 4)
    for y in range(y0 + 6, y0 + 11):
        for x in range(x0 + 1, x0 + W - 1):
            f[(x, y)] = shade('sp_lh_white', (7.6 if x < x0 + 6 else 6.4 if x < x0 + 10 else 5) - (1.2 if y == y0 + 6 else 0))
    for y in range(y0 + 7, y0 + 10):                          # one warm window, the door
        for x in range(x0 + 3, x0 + 6):
            f[(x, y)] = '#FFE890' if y < y0 + 9 else '#FFC860'
    for y in range(y0 + 7, y0 + 11):
        for x in (x0 + 8, x0 + 9):
            f[(x, y)] = '#2E6276' if x == x0 + 8 else '#244C62'


# ---- the tower

def tower(f, v, L, k, n):
    cx, top, base, rt, rb = L['tower']
    e = lamp(k, n)
    big = v.art
    c0 = cx + 0.5
    dome, glass = (5, 6) if big else (5, 5)                   # rows of dome and of lantern glass
    gl = top + 2 + dome
    gal = gl + glass                                          # the gallery's row
    body = gal + 2
    R = rt - 1.1                                              # the lantern room's half-width
    # the shaft: red and white bands, curved a little, light from the left
    bands = 6 if big else 5
    for y in range(body, base + 1):
        t = (y - body) / (base - body)
        r = rt + (rb - rt) * (0.8 * t + 0.2 * t * t)
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            u = (x + 0.5 - c0) / (r + 0.01)
            cover = round(min(1.0, r + 0.5 - abs(x + 0.5 - c0)) * 4) / 4
            if cover <= 0 or x >= N:
                continue
            u = max(-1.0, min(1.0, u))
            b = (y - body + 1.1 * math.sqrt(max(0, 1 - u * u)) - 0.6) / (base - body + 1) * bands
            red = int(max(0, b)) % 2 == 0
            s = 8.3 - 1.4 * abs(u + 0.5) if u < -0.1 else 7.6 - 5.2 * (u + 0.1)
            if u > 0.78:
                s += 0.5
            if y - body < 2:                                  # under the gallery
                s -= 2.2 - (y - body)
            c = shade('sp_lh_red' if red else 'sp_lh_white', round(s * 2) / 2 - (0.6 if red else 0))
            f[(x, y)] = mix(f[(x, y)], c, cover)
    # small dark windows up the shaft, and the door
    for (wy, wx) in ([(body + 7, cx - 1), (body + 18, cx + 1)] if big else [(body + 6, cx)]):
        for y in range(wy, wy + 3):
            f[(wx, y)] = '#3A3462'
            f[(wx + 1, y)] = '#FFC868' if big and wy > body + 10 else '#524A7C'
    dw = 1
    for y in range(base - (5 if big else 4), base + 1):
        for x in range(cx - dw, cx + dw + 1):
            f[(x, y)] = shade('sp_lh_white', 3.5) if y == base - (5 if big else 4) else '#2E6276' if x < cx + dw else '#1E3C54'
    # the lantern room: glass between dark posts
    for y in range(gl, gal):
        for x in range(math.ceil(cx - R), int(cx + R) + 1):
            u = (x - cx) / R
            w = (y - gl + 0.5) / glass
            core = max(0.0, 1 - math.hypot(u * 0.9, (w - 0.5) * 1.6))
            rest = mix('#D07C50', '#FFCE74', min(1, core * 1.5))
            full = mix('#FFD070', '#FFFBE4', min(1, core * 2.0))
            c = mix(rest, full, e)
            if abs(x - cx) == int(R):
                c = mix('#4A3A60', '#A87C58', e)
            f[(x, y)] = c
    # gallery: a deck with a rail
    g = rt + 1.4
    for x in range(math.ceil(cx - g), int(cx + g) + 1):
        if x >= N:
            continue
        f[(x, gal)] = '#4A4674' if x < cx + 1 else '#363460'
        f[(x, gal + 1)] = shade('sp_lh_white', 7.5 if x < cx else 5)
        out = abs(x - cx) > R
        f[(x, gal - 2)] = shade('sp_lh_white', 8 if x < cx else 6) if out else mix(f[(x, gal - 2)], '#6A4A60', 0.5)
        if (x - cx) % 2 == int(g) % 2:
            f[(x, gal - 1)] = shade('sp_lh_white', 6 if x < cx else 4) if out else mix(f[(x, gal - 1)], '#6A4A60', 0.5)
    # the dome and its finial
    for j, w in enumerate((1, 2, 3, 4, 4) if big else (1, 2, 3, 3)):
        for x in range(cx - w, cx + w + 1):
            lit = -0.8 < (x - cx + 0.1 * j) / w < -0.2 and j
            f[(x, gl - (5 if big else 4) + j)] = '#7672A4' if lit else '#454272' if x <= cx + w // 3 else '#2E2C56'
    for y in ((top, top + 1) if big else (top + 1, top + 2)):
        f[(cx, y)] = '#5A5688'


def halo(f, v, L, k, n):
    """The lantern's own glow: flat and low on the face, so it fades out below the clock."""
    e = lamp(k, n)
    cx, ly = L['tower'][0] + 0.5, lantern_row(L)
    rx, ry = (11, 8) if v.art else (9, 3.0)
    for y in range(int(ly - ry), int(ly + ry) + 1):
        for x in range(int(cx - rx), min(N, int(cx + rx) + 1)):
            if not v.art and pk.near_calm(x, y):
                continue
            d = math.hypot((x + 0.5 - cx) / rx, (y + 0.5 - ly) / ry)
            add(f, x, y, '#FFD890', (0.12 + 0.48 * e) * max(0, 1 - d) ** 0.9)


# ---- the waves on the rocks

SPRAY = [(-5.5, 1.7, 0.2), (-2.6, 2.5, 0.9), (0.8, 3.1, 1.9), (3.8, 2.3, 1.5), (6.2, 1.5, 0.8)]


def foam(f, L, k, n):
    """Two waves a loop: each swells up the rocks as a few round puffs of spray, and sinks."""
    x0 = L['ground'][0][0]
    for (rise, fall, dx, big) in (((1, 9), (9, 20), 0, 1.0), ((28, 37), (37, 47), 3, 0.85)):
        e = hold(k, n, rise, fall)
        if e <= 0:
            continue
        for y in range(52, N):
            for x in range(max(0, x0 + dx - 9), min(N, x0 + dx + 11)):
                a, light = 0.0, 0.0
                for (px, pr, up) in SPRAY:
                    cx = x0 + dx + px
                    pr = pr * big * (0.55 + 0.45 * e)
                    cy = min(62.5, ground_at(L, cx) if cx >= x0 else 62.5) + 1.5 - (up + 1.2) * e * big
                    d = math.hypot(x + 0.5 - cx, (y + 0.5 - cy) * 1.1)
                    q = min(1, max(0, (pr + 0.6 - d) / 1.3))
                    if q > a:
                        a, light = q, (cy - y - 0.5) / pr - 0.3 * (x + 0.5 - cx) / pr
                add(f, x, y, '#FBF2F0' if light > 0.1 else '#C6C4E0' if light > -0.5 else '#9C9ECC', 0.9 * e * a)


def paint(v):
    L = ART if v.art else FACE
    n, H = v.n, L['horizon']
    base = backdrop(v, L)
    far = bank(n, H + 1, 6.0, 11, 10, 0.97)
    mid = bank(n, H + 8, 5.2, 23, 14, 0.35)
    near = bank(n, 62.5, 3.6, 37, 15, 0.6)
    cold = [(x, y) for y in range(28 if not v.art else 0, N) for x in range(N)]
    frames = []
    for k in range(n):
        f = dict(base)
        B = beam(v, L, k, n)
        bx, by = L['boat'][0] + 3, L['boat'][1] + 4
        for (x, y) in cold:
            a = float(far[k][y, x])
            m = float(mid[k][y, x])
            add(f, x, y, '#F6D2C6' if y < H - 2 else '#E2C2CE' if y < H + 1 else '#C0B0D0', 0.78 * a)
        # the boat fades into the bank around it as a whole, so it keeps its shape
        thick = float(far[k][by + 2:by + 6, bx - 3:bx + 5].mean())
        boat(f, L, k, n, 0, 1 - 0.6 * thick)
        for (x, y) in cold:
            a = float(far[k][y, x])
            m = float(mid[k][y, x])
            add(f, x, y, '#D2C8E0' if y < H + 6 else '#AEB0D4' if y < H + 9 else '#8E9AC6', 0.8 * m)
            b = float(B[y, x])
            if b > 0:
                add(f, x, y, WARM, b * min(0.9, 0.74 + 0.25 * max(a, m)))
        lit = min(1, 1.3 * float(B[by, bx]))                 # its sails catch the beam
        if lit > 0:
            boat(f, L, k, n, 1, 0.92 * lit)
        halo(f, v, L, k, n)
        headland(f, L)
        turf(f, L)
        steps(f, L)
        cottage(f, L, k, n)
        tower(f, v, L, k, n)
        foam(f, L, k, n)
        for (x, y) in cold:
            if y > 52:
                edge = min(1, max(0, (30 - x) / 20))          # it thins out as it meets the land
                add(f, x, y, '#C6C0DC', 0.7 * float(near[k][y, x]) * (0.1 + 0.9 * edge))
        frames.append(f)
    pk.press(v, frames, 'evening')


if __name__ == '__main__':
    _, problems, code = pk.build(SLUG, paint, META, text=TEXT, skies={'evening': SKY_FACE})
    pk.review(SLUG, keys=(0, 14, 22, 30))
    pk.finish(problems, code)
