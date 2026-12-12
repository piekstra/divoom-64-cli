"""baobab-avenue: Avenue of Baobabs, a design of Wild Places (2027-04-24).

The picture. Giant baobabs line a red-earth track in Madagascar at sunset. Their trunks are
smooth, swollen pillars with flat crowns of short limbs right at the top. Two near giants
tower at the sides, gold and copper toward the sun and deep plum away from it, with folds and
faint rings in their bark; smaller ones stand in pairs down the avenue to a big, low sun at
its end. The sky runs from gold and coral through rose to a deep violet-blue. Long shadows
reach toward us over dry grass and earth, and a still pool at the right-hand giant's foot
holds its trunk, a smaller tree and the sky.

The loop, 48 frames at 200 ms (9.6 s). An oxcart crosses the avenue once, from behind the
left giant to behind the right one: a pale humped zebu in the shafts, a slatted wooden cart on
two big wheels (the near one hides the far one) with a load of hay, and its driver seated at
the front in a straw hat. It moves 4 px
every second frame, so each position is held for 0.4 s, with four poses of the zebu's legs
and a glint that runs round the wheel's tyre as it turns; that hold is what keeps any pixel from going on, off and on
again in under 0.8 s. A little dust rises behind it and fades once at each pixel. The sun's
light eases warmer and back once, the pool's reflection sways once, and two far birds glide
past. The avenue is empty at the start and the end.

The face. The clock and date sit on the deep sky over x 12-52, y 4-24, which stays still. The
near giants fill the side columns and their crowns spread only along rows 0-2 above the clock.
On the art version the giants stand whole, crowns and all, and the next pair is taller.
"""
import math
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wild_kit as wk  # noqa: E402
from wild_kit import N, mix, noise, vnoise  # noqa: E402

SLUG = 'baobab-avenue'
FRAMES = 48
SPEED = 200
META = {"title": "Avenue of Baobabs", "category": "nature",
        "description": "An oxcart crosses an avenue of giant baobabs as the sun goes down in "
                       "Madagascar. #baobab #sunset #pixelart"}

# The sky is deep behind the clock, so the clock and date are a warm, pale pair.
TEXT = ('#FFF2D6', '#FFC98A')

HORIZON = 44                        # the first row of the plain
VX = 33.0                           # where the track meets the horizon, under the sun
SUN_AT = (33.0, 37.5)
SUN_R = 5.6

STOPS = [(0, '#211C4E'), (10, '#2B2158'), (20, '#432A68'), (26, '#6A3474'), (31, '#A84672'),
         (35, '#DC6466'), (39, '#F48C58'), (42, '#FFB45C'), (44, '#FFCC74')]
GLOW = ['#FFD88A', '#FFC070', '#FF9E62']           # rings of light round the sun, inside out
WARM = '#FF8A3C'                    # what the light eases toward once a loop
HAZE = '#E88460'

# a smooth baobab trunk: plum in shadow, rose, copper, a gold edge to the sun
TRUNK = ['#26143A', '#3E1C46', '#642A4C', '#96404C', '#C8603F', '#EC8C4C', '#FFC27A']
LEAF = {'F': '#2A1B3C', 'G': '#57344A', 'L': '#B8703F'}
LIMB = {'b': '#34193F', 'c': '#C05E42', 'm': '#743048'}
SHADOW = '#3A1A3E'


def smooth01(t):
    return wk.smoothstep(t)


def step_colour(cols, s):
    s = max(0.0, min(len(cols) - 1.0, s))
    i = min(len(cols) - 2, int(s))
    return mix(cols[i], cols[i + 1], s - i)


# ---- the trees
# side: +1 when the sun is to the tree's right (the left row), -1 for the right row

CROWNS = {
    5: ["....FFFF...FFFG..",
        ".FFFFFGG.FFFFGGL.",
        "FFFFF.b..FFF.mGGL",
        "..bbb.b.b.m.mc...",
        ".FFF.bbbb.mmc.GGL",
        "....bbbbbbmmcccc.",
        "......bbbmmc....."],
    4: ["..FFFF..FGG...",
        ".FFFFG.FFGGGL.",
        "FFF.b..b.mGGGL",
        "..bbb.bb.mc...",
        "....bbbmmcc...",
        ".....bbmc....."],
    3: ["..FFF.FGG..",
        "FFFFG.FGGGL",
        "..bb.b.cc..",
        "...bbmcc..."],
    2: [".FFGG.",
        "FFbcGL"],
    1: ["FGL"],
}


def crown(width, side):
    """A small tree's crown as {(dx, dy): letter}: dx from the trunk's left column, dy up from
    its top row (so -1 is the row above it)."""
    rows = CROWNS[width]
    w = len(rows[0])
    left = (w - width) // 2
    out = {}
    for j, r in enumerate(rows):
        for i, ch in enumerate(r):
            if ch != '.':
                x = i if side > 0 else w - 1 - i
                out[(x - left, j - len(rows))] = ch
    return out


def small_tree(x0, base, height, width, side, air=0.0):
    """A whole baobab: a smooth, swollen pillar `width` wide at its neck, its left column x0
    there and its foot on row `base`, `height` rows to its neck, with a flat crown of short
    limbs on top."""
    out = {}
    top = base - height + 1
    for y in range(top, base + 1):
        t = (y - top) / max(1, height - 1)
        grow = (1 if t > 0.22 else 0) if width >= 4 else 0       # its belly
        foot = 1 if width >= 4 and t > 0.93 else 0
        xl, xr = x0 - grow - foot, x0 + width - 1 + grow + foot
        for x in range(xl, xr + 1):
            u = (x - xl + 0.5) / (xr - xl + 1)
            u = u if side > 0 else 1 - u
            c = 5.6 * u ** 1.1 + (0.5 * (vnoise(x, y * 0.3, 1.5, 12) - 0.5) if width > 2 else 0)
            out[(x, y)] = step_colour(TRUNK, 5.6 if width > 2 and x == (xr if side > 0 else xl) else c)
    for (dx, dy), ch in crown(width, side).items():
        out[(x0 + dx, top + dy)] = LEAF.get(ch) or LIMB[ch]
    if air:
        out = {q: mix(c, HAZE, air) for q, c in out.items()}
    return out


def great_tree(T):
    """A near giant: a swollen pillar with folds in its bark, thick limbs spreading from its
    shoulders, and flat clumps of leaves at their ends."""
    cx, top, base, half, side, seed = (T[k] for k in ('cx', 'top', 'base', 'half', 'side', 'seed'))
    out = {}
    for pts, w0, w1 in T['limbs']:
        segs = []
        for a, b in zip(pts, pts[1:]):
            m = max(2, int(3 * math.hypot(b[0] - a[0], b[1] - a[1])))
            segs += [(a[0] + (b[0] - a[0]) * i / m, a[1] + (b[1] - a[1]) * i / m) for i in range(m + 1)]
        for i, (px, py) in enumerate(segs):
            r = (w0 + (w1 - w0) * i / len(segs)) / 2
            for y in range(int(py - r - 1), int(py + r + 2)):
                for x in range(int(px - r - 1), int(px + r + 2)):
                    d = math.hypot(x + 0.5 - px, y + 0.5 - py)
                    if d <= max(0.55, r):
                        # the low sun lights the limbs from the side and from below
                        l_ = ((x + 0.5 - px) * side * 0.8 + (y + 0.5 - py) * 0.6) / max(0.6, r)
                        out[(x, y)] = step_colour(TRUNK, 2.0 + 2.4 * l_)
    H = base - top
    for y in range(top, base + 1):
        t = (y - top) / H
        h = half * (0.74 + 0.26 * smooth01(t / 0.3)) * (1 + 0.05 * math.sin(math.pi * t))
        h *= (0.82, 0.93)[y - top] if y - top < 2 else 1        # its shoulders
        h += 2.2 * smooth01((t - 0.86) / 0.14)
        xl, xr = cx - h, cx + h
        for x in range(math.floor(xl), math.ceil(xr)):
            if not xl <= x + 0.5 <= xr:
                continue
            u = (x + 0.5 - xl) / (xr - xl)
            u = u if side > 0 else 1 - u              # 0 in shadow .. 1 to the sun
            s = 0.2 + 5.2 * u ** 1.15
            s += 1.1 * (vnoise(x * 1.0, y * 0.16, 1.3, seed) - 0.5)       # long folds
            if (y + int(1.6 * math.sin(x * 0.9 + seed))) % 9 == seed % 9 and 0.2 < u < 0.9 \
                    and noise(x // 3, y // 9, seed) > 0.35:
                s -= 0.5                              # a ring in the bark
            edge = (xr - x - 0.5) if side > 0 else (x + 0.5 - xl)
            if edge < 1.0:
                s = 5.7
            out[(x, y)] = step_colour(TRUNK, s)
    for (ax, ay, rx) in T['leaves']:
        for x in range(int(ax - rx), int(ax + rx) + 1):
            e = 1 - abs(x - ax) / (rx + 0.5)
            up = 1 if e > 0.3 and noise(x, ay, seed) > 0.3 else 0
            dn = 1 if e > 0.55 and noise(x, ay + 9, seed) > 0.45 else 0
            for y in range(ay - up, ay + dn + 1):
                lit = (x - ax) * side > rx * 0.35
                ch = 'L' if lit and y == ay + dn and noise(x, y, seed + 2) > 0.45 else 'G' if lit or y == ay + dn else 'F'
                out[(x, y)] = LEAF[ch]
    return out


FACE = dict(
    trees=[  # left column, foot row, rows to the neck, width, side, air
        (30, 45, 4, 1, 1, 0.42), (37, 45, 5, 1, -1, 0.42),
        (26, 46, 7, 2, 1, 0.24), (39, 46, 8, 2, -1, 0.24),
        (22, 48, 10, 3, 1, 0.1), (43, 48, 11, 3, -1, 0.1)],
    front=[(14, 52, 20, 5, 1, 0.0), (48, 51, 18, 4, -1, 0.0)],
    great=[
        dict(cx=3.6, top=8, base=60, half=6.6, side=1, seed=4,
             limbs=[([(5, 11), (8, 7), (10, 4), (12, 2), (17, 1.2)], 4.2, 1.2),
                    ([(3, 10), (4, 5), (6, 1)], 3.6, 1.4), ([(1, 10), (-1, 5)], 3.4, 1.6)],
             leaves=[(15, 1, 3), (20, 1, 2), (6, 1, 3), (0, 3, 2)]),
        dict(cx=60.6, top=10, base=56, half=5.0, side=-1, seed=7,
             limbs=[([(60, 12), (57, 8), (55, 4), (53, 2), (49, 1.2)], 3.6, 1.2),
                    ([(61, 11), (61, 6), (59, 2)], 3.2, 1.3), ([(62, 11), (64, 7)], 3, 1.5)],
             leaves=[(50, 1, 3), (58, 1, 2), (62, 4, 2)])],
    birds=(30, 23, 43))

ART = dict(
    trees=FACE['trees'],
    front=[(17, 52, 26, 5, 1, 0.0), (46, 51, 22, 4, -1, 0.0)],
    great=[
        dict(cx=6.4, top=15, base=60, half=6.6, side=1, seed=4,
             limbs=[([(8, 18), (12, 13), (16, 10), (21, 8)], 4.4, 1.2),
                    ([(7, 17), (9, 10), (12, 5), (16, 3)], 4.0, 1.2),
                    ([(5, 17), (5, 9), (3, 4)], 4.0, 1.3), ([(3, 17), (0, 12)], 3.6, 1.6)],
             leaves=[(23, 7, 5), (17, 3, 6), (9, 2, 4), (2, 4, 4), (14, 9, 3), (0, 11, 3)]),
        dict(cx=58.2, top=19, base=56, half=5.8, side=-1, seed=7,
             limbs=[([(56, 22), (52, 17), (48, 14), (44, 13)], 3.8, 1.2),
                    ([(57, 21), (55, 14), (51, 9)], 3.6, 1.2),
                    ([(58, 21), (60, 13), (59, 8)], 3.4, 1.3), ([(60, 21), (63, 16)], 3, 1.4)],
             leaves=[(43, 12, 5), (49, 8, 5), (57, 6, 5), (62, 9, 3), (51, 13, 3), (63, 15, 2)])],
    birds=(24, 24, 41))


# ---- the ground

def track(y):
    """The avenue's red-earth track at row y: (left, right), from the horizon to our feet."""
    t = (y - HORIZON + 0.6) / (N - HORIZON)
    return VX - 0.6 - 18.5 * t, VX + 1.6 + 7.0 * t


def ground(x, y):
    t = (y - HORIZON) / (N - 1.0 - HORIZON)
    xl, xr = track(y)
    near_sun = max(0.0, 1 - abs(x - VX - 1) / (5.0 + 16 * t))
    wob = 0.9 * (noise(x // 2, y, 41) - 0.5)
    earth = step_colour(['#F08A50', '#CC5A3C', '#AC4A3A', '#923E3A', '#7A3340'], 4.2 * t ** 0.8)
    earth = mix(earth, '#FFB468', 0.5 * near_sun * (1 - t) ** 0.8)
    grass = step_colour(['#F0A85C', '#C87C40', '#A86040', '#8C4E3C', '#743E42'], 4.2 * t ** 0.75)
    if y >= HORIZON + 2:
        tuft = vnoise(x * 1.0, y * 2.2, 2.6, 23)
        grass = mix(grass, '#F0B860' if tuft > 0.5 else '#4A2438', 0.36 * abs(tuft - 0.5) * 2)
    lane = 50 <= y <= 53                                # the cart's way across the avenue
    if xl + wob <= x + 0.5 <= xr + wob:
        rut = abs((x + 0.5 - xl) / (xr - xl) - 0.5)
        return mix(earth, SHADOW, 0.16) if 0.2 < rut < 0.3 and y > 47 else earth
    if lane:
        return mix(earth, grass, 0.25)
    return grass


def shadows(L):
    """Each tree's long shadow, from its foot toward us, away from the sun's foot."""
    out = {}
    trees = [(x + w / 2, b, w / 2, 14) for (x, b, h, w, s, a) in L['trees'] + L['front'] if w > 1]
    for (cx, base, half, ln) in trees:
        dx = (cx - VX) / max(2.0, base - HORIZON + 4.0)
        for y in range(base, min(N, base + ln)):
            j = y - base
            c, h = cx + dx * j, half * (1 + 0.05 * j)
            for x in range(N):
                if abs(x + 0.5 - c) <= h:
                    out[(x, y)] = max(out.get((x, y), 0), 0.72 * (1 - j / (ln + 3.0)))
    return out


# ---- the pool, at the foot of the right-hand giant

POOL = {57: (43, 63), 58: (38, 63), 59: (35, 63), 60: (33, 63), 61: (32, 63), 62: (34, 63), 63: (36, 63)}


def pool_frames(L, n):
    """Still water: the gold and rose of the low sky, with the trees standing in it upside
    down, each row easing a pixel aside and back once a loop."""
    still = {}
    for y in range(57, 64):
        for x in range(-2, N + 3):
            still[(x, y)] = step_colour(['#FFD080', '#FBA662', '#E4746A', '#B45070', '#7A3C74', '#54306E', '#3E2A66'],
                                        (y - 57) * 0.95)
    g = L['great'][1]
    for y in range(57, 64):
        for x in range(N + 3):
            u = (x + 0.5 - (g['cx'] - g['half'])) / (2 * g['half'])
            if 0 <= u <= 1.3:
                still[(x, y)] = mix(step_colour(TRUNK, 5.6 * (1 - u)), still[(x, y)], 0.25)
    # the tree beside it, whole, crown down
    tx = L['front'][1][0]
    for (dx, dy), ch in crown(3, -1).items():
        still[(tx + dx, 61 - dy)] = mix(LEAF.get(ch) or LIMB[ch], '#B45070', 0.15)
    for y in range(57, 62):
        for i, st in enumerate((5.0, 3.0, 1.0)):
            still[(tx + i, y)] = mix(step_colour(TRUNK, st), still[(tx + 5, y)], 0.15)
    out = []
    for k in range(n):
        f = {}
        for y, (x0, x1) in POOL.items():
            d = 0.8 * math.sin(2 * math.pi * (k // 2 * 2 / n + y * 0.17))
            for x in range(x0, x1 + 1):
                i = math.floor(d)
                f[(x, y)] = mix(still.get((x + i, y), still[(x, y)]), still.get((x + i + 1, y), still[(x, y)]), d - i)
        out.append(f)
    return out


# ---- the oxcart

GROUND = 56                         # the row the wheel and hooves stand on, just above the pool
DARK = '#2A1430'
ZEBU_C = {'C': '#D8C6B8', 'M': '#B4949A', 'S': '#7A4A66', 'r': '#FFCB70', 'h': '#341634', 'e': '#341634',
          'i': '#FFE6BC', 'm': '#6E3E54', 't': '#9A6A74', 'N': '#C4A8A2', 'F': '#6C3C58', 'k': '#341634'}
# a pale zebu: hump over the shoulder, deep chest, head lowered before it, horns swept up
ZEBU = ["........rr...i...i",
        ".......rCCr..h...h",
        "..rrrrrCCCCr.hh.hh",
        ".rCCCCCCCCCCr.hhh.",
        "t.CCCCCCCCCCCrCCr.",
        "t.MCCCCCCCCCMCCeCr",
        "t.MMMMMMMMMMM.MCCC",
        "t..SSSSSSSSM...MCm"]
LEGS = [["..NFS...SNF..", "..N.F....N.F.", "..N.F....N.F.", "..N.F....N.F.", "..k.k....k.k."],
        ["..NFS...SNF..", "..N.F....NF..", ".N..F....N.F.", ".N...F..N..F.", ".k...k..k..k."],
        ["..FNS...SFN..", "..FN.....FN..", "..FN.....FN..", "..FN.....FN..", "..kk.....kk.."],
        ["..FNS...SFN..", "..F.N....FN..", ".F..N....F.N.", ".F...N..F..N.", ".k...k..k..k."]]
CART_C = {'w': '#C98A52', 'b': '#B4764A', 'v': '#8A5238', 'f': '#A0623C', 'g': '#FFD684', 'G': '#DC9A46', 'o': '#A8683A',
          'y': '#A8683A', 'u': '#FFDC98', 's': '#5A2C34', 'l': '#D88C5A',
          'c': '#2E6474', 'a': '#4A8A90', 'R': '#FFCE8A', 'p': '#3A3A5E', 'q': '#5E5E82'}
# the bed, its slatted side and its load of hay; then the driver at its front
BED = ["..gggg......",
       ".gGGGGg.....",
       "gGGoGGGg....",
       "wwwwwwwwwwww",
       "bvbvbvbvbvbv",
       "bvbvbvbvbvbv",
       "ffffffffffff"]
DRIVER = ["...uu...",
          "..uyyu..",
          ".yyyyyy.",
          "..sssl..",
          "..sssl..",
          "..ccaR..",
          "..cccaal",
          "..ccaR..",
          "..ppqqq.",
          "......q.",
          "......q.",
          "......ss"]


def cart(px, pose):
    """The cart, its driver and its zebu in one held pose: px is the wheel's hub column."""
    f = {}
    hub = GROUND - 4

    def grid(x0, y0, rows, pal):
        for j, r in enumerate(rows):
            for i, ch in enumerate(r):
                if ch in pal:
                    f[(x0 + i, y0 + j)] = pal[ch]

    for x in range(px + 6, px + 13):                    # the shaft, at the height of its chest
        f[(x, hub - 2)] = '#6A3A34'
    grid(px + 9, GROUND - 12, ZEBU, ZEBU_C)
    grid(px + 9, GROUND - 4, LEGS[pose], ZEBU_C)
    grid(px - 6, hub - 10, BED, CART_C)
    grid(px, hub - 16, DRIVER, CART_C)
    # A thick rim with diagonal spokes in every pose (upright ones read as a cross in a ring,
    # leaning ones as bent arms); a dim glint goes a quarter round it each step as it turns.
    ring = {(x, y): math.hypot(x, y) for x in range(-4, 5) for y in range(-4, 5)}
    gx, gy = ((2.4, -2.9), (2.9, 2.4), (-2.4, 2.9), (-2.9, -2.4))[pose]
    gaps = set()
    for (dx, dy), d in ring.items():
        q = (px + dx, hub + dy)
        if d > 4.5:
            continue
        f.pop(q, None)
        if d >= 3.1:
            f[q] = '#9A5446' if math.hypot(dx - gx, dy - gy) < 1.2 else DARK
        elif abs(dx) == abs(dy) or d <= 1:              # the spokes and a stout hub
            f[q] = '#A8643E' if d == 0 else DARK
        else:
            gaps.add(q)
    return f, gaps


X0, DX = -22, 4                     # the hub's column at the start, and its stride


def cart_frames(n):
    """Per frame: (the cart's pixels, the gaps in its wheel, its hub column)."""
    out = []
    for k in range(n):
        s = k // 2
        px = X0 + DX * s
        f, g = cart(px, s % 4)
        out.append((f, g, px))
    return out


def dust(n):
    """A little dust where the wheels have passed: each pixel rises and fades once."""
    env = [0.0, 0.28, 0.42, 0.24, 0.1]
    out = [dict() for _ in range(n)]
    for x in range(N):
        s0 = math.ceil((x - X0 + 6) / DX)
        for y in range(GROUND - 4, GROUND + 1):
            up = GROUND - y
            a = smooth01((49 - x) / 6) * (1 - up / 5.0) * (0.5 + 0.9 * vnoise(x, y, 2.4, 61))
            for j, e in enumerate(env):
                for k in (2 * (s0 + j + up // 2), 2 * (s0 + j + up // 2) + 1):
                    if k < n and a * e > 0.03:
                        out[k][(x, y)] = min(0.6, a * e)
    return out


# clumps of dry grass: first column, foot row, and the height of each blade
GRASS = [(0, 63, (4, 6, 3, 5, 7, 4, 5, 3, 4, 2, 3, 1)), (30, 63, (1, 3, 2, 4, 2, 1)), (59, 63, (1, 3, 2, 4, 5))]


# ---- the picture

def paint(v):
    L = ART if v.art else FACE
    n = v.n

    def heat(k):
        return round(4 * wk.swell(k, n)) / 4           # in quarters, so the fit keeps its colours

    def sky_pixel(x, y, h):
        c = wk.sky_colour(STOPS, y)
        dx, dy = x + 0.5 - SUN_AT[0], y + 0.5 - SUN_AT[1]
        if math.hypot(dx, dy) <= SUN_R:
            return mix(mix('#FFF4CC', '#FFD880', smooth01((y - 34) / 9.0)), '#FFC870', 0.16 * h)
        for i, (rx, ry) in enumerate(((8.0, 7.2), (12.5, 8.6), (19.0, 9.6))):
            if math.hypot(dx / rx, dy / ry) < 1:
                return mix(mix(c, GLOW[i], (0.7, 0.42, 0.2)[i]), WARM, 0.14 * h)
        return c

    shade_ = shadows(L)
    trees = {}
    for T in L['trees']:
        trees.update(small_tree(*T))
    for T in L['front']:
        trees.update(small_tree(*T))
    front = {}
    for G in L['great']:
        front.update(great_tree(G))
    # far baobabs on the plain, and dry grass at our feet
    far = {}
    for (x, h) in ((2, 3), (12, 4), (17, 3), (52, 4), (57, 3)):
        for j in range(h):
            far[(x, HORIZON - j)] = mix(TRUNK[2], HAZE, 0.5)
        for dx in (-1, 0, 1):
            far[(x + dx, HORIZON - h)] = mix(LEAF['F'], HAZE, 0.45)
    tufts = {}
    for (x0, yb, hs) in GRASS:
        for i, ht in enumerate(hs):
            for j in range(ht):
                top_ = ht - 1 - j
                tufts[(x0 + i, yb - j)] = '#FFCE7A' if top_ == 0 and ht > 2 else '#D8904C' if top_ <= 1 else \
                    '#9C5440' if j > 0 else '#6A3440'
    clouds = {}
    for (x0, x1, y, c) in ((11, 25, 29, '#E06C6C'), (14, 30, 30, '#F08A68'), (38, 55, 32, '#F48E64'), (43, 52, 31, '#D8606C')):
        for x in range(x0, x1 + 1):
            clouds[(x, y)] = mix(wk.sky_colour(STOPS, y), c, 0.6 * min(1, (x - x0 + 1) / 3, (x1 - x + 1) / 3))

    pool = pool_frames(L, n)
    carts = cart_frames(n)
    dusts = dust(n)
    by, b0, b1 = L['birds']
    frames = []
    for k in range(n):
        h = heat(k)
        f = {(x, y): sky_pixel(x, y, h) for y in range(HORIZON) for x in range(N)}
        for q, c in clouds.items():
            if math.hypot(q[0] - SUN_AT[0], (q[1] - SUN_AT[1]) * 1.25) > 12.5:
                f[q] = c
        bx = b0 - 3 + k // 2                               # two birds, far off
        for ox, oy in ((0, 0), (-5, -1)):
            for dx, dy in ((-1, -1), (0, 0), (1, -1)):
                q = (bx + ox + dx, by + oy + dy)
                if b0 <= q[0] <= b1:
                    f[q] = '#5A2A56'
        for y in range(HORIZON, N):
            for x in range(N):
                c = ground(x, y)
                a = shade_.get((x, y))
                f[(x, y)] = mix(c, SHADOW, a) if a else c
        f.update(far)
        f.update(trees)
        cf, gaps, px = carts[k]
        for x in range(px - 5, px + 25):                   # its shadow, toward us
            for y, a in ((GROUND + 1, 0.55), (GROUND + 2, 0.4), (GROUND + 3, 0.2)):
                if 0 <= x < N:
                    f[(x, y)] = mix(f[(x, y)], SHADOW, a)
        for q, a in dusts[k].items():
            f[q] = mix(f[q], '#F4AE74', a)
        for q in gaps:
            if 0 <= q[0] < N:
                f[q] = mix(f[q], '#F09A5C', 0.35)
        f.update({q: c for q, c in cf.items() if 0 <= q[0] < N})
        f.update(front)
        f.update(pool[k])
        f.update(tufts)
        frames.append({q: c for q, c in f.items() if 0 <= q[0] < N and 0 <= q[1] < N})
    if not v.art:
        sky = {(x, y): wk.sky_colour(STOPS, y) for y in range(4, 26) for x in range(12, 53)}
        for f in frames:
            f.update(sky)
    still, moving = wk.still_and_moving(frames)
    for (x, y), c in still.items():
        v.back.put(x, y, wk.C(c))
    if not v.art and any(wk.near_calm(*q) for f in moving for q in f):
        raise ValueError('pixels change beside the clock')
    v.anim('scene', moving, role='anim', lit=False)


if __name__ == '__main__':
    # this sky is deep behind the clock, so the text is checked against it, not the light skies
    wk.SKIES = {'avenue at sunset': STOPS}
    _, problems, code = wk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, text=TEXT,
                                  keep=sorted(set(CART_C.values()) | set(ZEBU_C.values())),
                                  background={"gradient": [STOPS[0][1], STOPS[2][1]]})
    wk.review(SLUG, face_keys=(0, 14, 22, 30), art_keys=(0, 14, 22, 30))
    # under the empty avenue in panel.png, the same views with the cart mid-road
    top = Image.open(os.path.join(wk.DESIGNS, SLUG, 'panel.png'))
    mid = Image.open(wk.panel_view(SLUG, 24, name='panel-cart.png'))
    both = Image.new('RGB', (top.width, 2 * top.height))
    both.paste(top, (0, 0))
    both.paste(mid, (0, top.height))
    both.save(os.path.join(wk.DESIGNS, SLUG, 'panel.png'))
    wk.crop_view(SLUG, (10, 36, 53, 58), range(18, 30, 2), 'art', scale=8, name='crop-cart.png')
    wk.finish(problems, code)
