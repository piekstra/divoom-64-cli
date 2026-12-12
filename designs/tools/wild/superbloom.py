"""superbloom: Superbloom, the first design of Wild Places to be posted (2027-04-03).

The picture. A desert after rain, carpeted in flowers. A few large poppies stand close to us,
glowing orange with dark hearts, on slender stems over feathery leaves, among spikes of purple
lupine. Behind them the carpet runs away in bands of orange, violet and yellow, finer and paler
with distance, up the folds of rounded dry hills; a sandy wash winds down between them, an
ocotillo and a yucca stand in the middle distance, and blue mountains lie far off. The last of
the rain leaves on the left as a soft grey-violet shower, and clean low light comes from the
right.

The loop, 48 frames at 200 ms (9.6 s): one thing happens, once, with quiet before and after. The
cloud moves off to the left and the light follows it across the hills from right to left, so
each band of flowers brightens and dims once. The breeze goes with it: each near poppy leans 1 px
for a while, the right ones first. A pale yellow butterfly leaves the right-hand poppy as the
light comes, flutters to the left-hand one, rests there, and goes back as the light fades. The
carpet's texture never moves; only the light on it changes.

The face. The clock and date sit on clear sky; the mountains begin at row 26, the shower stays in the
left column and the tallest poppy rises in the right one. The art version looks from lower among
the flowers, with much larger poppies standing against the sky.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wild_kit as wk  # noqa: E402
from wild_kit import N, mix, noise, shade, vnoise, smoothstep, make_ramp  # noqa: E402

SLUG = 'superbloom'
FRAMES = 48
SPEED = 200
META = {"title": "Superbloom", "category": "nature",
        "description": "Orange poppies and purple lupines carpet the desert after rain, as the light "
                       "crosses the hills and a butterfly visits. #desert #flowers #pixelart"}

wk.register_ramps({
    'wp_poppy':  make_ramp(['#5E1408', '#B0320C', '#EC6410', '#FF961E', '#FFD668']),
    'wp_lupine': make_ramp(['#231650', '#46308C', '#7450BE', '#A682DE', '#E2CCF6']),
    'wp_gold':   make_ramp(['#6E4A10', '#B07E18', '#E6B428', '#F8D84E', '#FFF2A8']),
    'wp_leaf':   make_ramp(['#0E2A2A', '#1E4A3A', '#3C744A', '#74A25C', '#C0D48A']),
})

STOPS = [(0, '#86ACE0'), (10, '#9AB6E2'), (20, '#BCC2E0'), (27, '#E2CCD4'), (34, '#FADCBC'), (63, '#FFE6C0')]
SUN_GLOW = (70, 30, 36, '#FFE9BC')
HAZE = '#CFC4DC'
RAIN = '#8E88AE'
SHADE = '#4C4880'           # what the cloud's shadow mixes into the land
SUNLIT = '#FFDC8E'          # what the sun adds
REST = 0.48                 # how lit the land is while nothing happens

FACE = dict(
    horizon=32,
    far=[(-2, 26.5, 11), (12, 28, 8), (27, 27.5, 9), (36, 27, 9), (53, 27, 10), (67, 26, 9)],
    # rounded hills, back to front: (centre x, crest row, half-width, distance, seed, band height)
    hills=[(20, 28.5, 13, 0.62, 3, 2.3), (44, 29.5, 13, 0.55, 5, 2.4), (-1, 32, 22, 0.34, 8, 3.0),
           (64, 33, 22, 0.28, 12, 3.0)],
    floor=41,
    wash=[(32, 35, 0.6), (33, 38, 1.0), (38, 41, 1.6), (33, 45, 2.2), (21, 49, 3.2), (19, 54, 4.0)],
    near=51,
    ocotillo=(26, 42, 10), yucca=(43, 38),
    # poppies, back to front: (head x, head row, half-width, kind, tilt, foot x, when it leans)
    poppies=[(57.0, 36.0, 6.0, 'open', -0.22, 59, 14), (10.5, 41.0, 7.0, 'open', 0.2, 8, 20),
             (46.0, 46.5, 5.6, 'cup', 0.12, 49, 16), (29.5, 51.5, 6.6, 'open', -0.08, 32, 18)],
    lupines=[(2, 46, 17), (20, 50, 14), (38, 49, 16), (54, 46, 18), (61, 45, 19)],
    tufts=[(6, 8), (15, 7), (25, 6), (36, 8), (46, 6), (55, 8)],
    small=[(0, 58, 'wp_poppy'), (10, 58, 'wp_gold'), (12, 61, 'wp_poppy'), (19, 59, 'wp_lupine'), (22, 60, 'wp_poppy'),
           (28, 60, 'wp_gold'), (40, 58, 'wp_poppy'), (43, 60, 'wp_lupine'), (50, 60, 'wp_poppy'), (62, 59, 'wp_lupine')],
    shower=(3, -2, 10),
    fly=((57.0, 30.0), (11.0, 34.0), -4.0, 0.9),
)

ART = dict(
    horizon=32,
    far=[(-2, 25, 11), (12, 27, 8), (27, 26.5, 9), (37, 25.5, 9), (53, 27, 10), (67, 26, 9)],
    hills=[(22, 28.5, 13, 0.62, 3, 2.3), (43, 29.5, 13, 0.55, 5, 2.4), (-1, 32, 22, 0.34, 8, 3.0),
           (64, 33, 22, 0.28, 12, 3.0)],
    floor=41,
    wash=[(33, 35, 0.6), (34, 38, 1.0), (39, 41, 1.6), (41, 45, 2.2), (36, 49, 2.8), (33, 54, 3.4)],
    near=51,
    ocotillo=(29, 41, 10), yucca=(41, 38),
    poppies=[(47.5, 16.0, 10.2, 'open', -0.2, 58, 14), (13.5, 30.0, 9.0, 'open', 0.2, 7, 20),
             (52.0, 41.0, 7.8, 'cup', 0.12, 53, 16), (29.0, 49.0, 8.6, 'open', -0.08, 32, 18)],
    lupines=[(3, 39, 25), (19, 47, 17), (40, 46, 18), (61, 32, 32)],
    tufts=[(6, 8), (15, 7), (25, 6), (36, 8), (46, 6), (55, 8)],
    small=[(0, 58, 'wp_poppy'), (10, 58, 'wp_gold'), (12, 61, 'wp_poppy'), (19, 59, 'wp_lupine'), (22, 60, 'wp_poppy'),
           (28, 60, 'wp_gold'), (40, 58, 'wp_poppy'), (43, 60, 'wp_lupine'), (50, 60, 'wp_poppy'), (62, 59, 'wp_lupine')],
    shower=(13, 2, 17),
    fly=((47.0, 5.5), (13.5, 20.5), 1.5, 0.6),
)


def sky_at(x, y):
    return wk.sky_at(STOPS, x, y, SUN_GLOW)


# ---- the shower

def shower(L, x, y):
    """How much rain cloud or falling rain hides the sky at (x, y): heaped puffs of cloud high up
    with slanting curtains of rain under them, the whole thinning to nothing at its edges."""
    cx, top, half = L['shower']
    base = top + 9
    cloud = 0.0
    for (dx, dy, rx, ry) in ((-0.55, 6.0, 0.5, 4.0), (-0.1, 4.6, 0.46, 5.0), (0.38, 6.2, 0.42, 3.8), (0.8, 7.6, 0.3, 2.2)):
        d = math.hypot((x - cx - dx * half) / (rx * half), (y - top - dy) / ry)
        cloud = max(cloud, smoothstep((1.08 - d) / 0.3))
    if y > base:
        cloud *= max(0.0, 1 - (y - base) / 2.0)
    curtain = 0.0
    if y >= base - 2:
        xx = x + 0.34 * (y - base)                                # the rain leans with the wind
        u = abs(xx - cx) / (half * 0.95)
        curtain = smoothstep((1.0 - u) / 0.6) * (0.5 + 0.5 * vnoise(xx, 0, 2.2, 92))
        curtain *= smoothstep((y - base + 3) / 4.0) * 0.7
    return max(0.85 * cloud, curtain)


def shower_colour(L, x, y):
    """Grey-violet under, its heaped tops still holding the sun, the rain paler toward the hills."""
    cx, top, half = L['shower']
    bulge = 1.6 * math.cos((x - cx) / half * 7.0)
    lit = smoothstep((top + 6.0 - bulge - y) / 4.0) * 0.6
    return mix(mix(RAIN, '#BCAECC', smoothstep((y - top - 9) / 16.0)), '#F6E8E8', round(lit * 4) / 4)


# ---- the land

BANDS = ['wp_poppy', 'wp_gold', 'wp_lupine', 'wp_poppy', 'wp_lupine', 'wp_gold', 'wp_lupine']
LEVEL = {'wp_poppy': 5.9, 'wp_lupine': 5.2, 'wp_gold': 5.8, 'sand': 7.2}


def crest(h, x):
    """A rounded hill's top row at x."""
    cx, top, half = h[:3]
    u = (x + 0.5 - cx) / half
    return top + 5.2 * u * u + 0.7 * u ** 4


def hills(f, L):
    """The folded hills, back to front: rounded slopes with the flowers lying in drifts that
    follow their shape, sand showing along the crests and between, and soft gullies running down
    in shade. Paler with distance, brighter on the side that faces the light."""
    for (cx, top, half, dist, seed, band) in L['hills']:
        h = (cx, top, half)
        for x in range(N):
            t = crest(h, x)
            if t > L['floor'] + 3:
                continue
            for y in range(int(round(t)), L['floor'] + 4):
                d = y - t
                u = (x + 0.5 - cx) / half
                gully = math.sin((x - cx) * (6.4 / half) * (1 + 0.02 * d) + seed)     # ribs fanning down
                face = 1.1 * u * 0.7 + (0.6 if gully > 0 else -0.5)
                q = (d - 0.9 + 2.6 * (vnoise(x, 0, 5.0, seed) - 0.5) + 0.7 * gully) / band
                kind = BANDS[(int(q) + seed) % len(BANDS)] if q > 0 else 'sand'
                if kind != 'sand' and vnoise(x, d * 2.0, 4.2, seed + 4) > 0.74:
                    kind = 'sand'                                                     # a bare patch
                if kind == 'sand':
                    c = mix(shade('wp_sand', LEVEL[kind] + face), shade('wp_clay', 6.0), 0.3)
                else:
                    c = shade(kind, LEVEL[kind] + face + 0.5 * (noise(x, y, seed + 6) - 0.5))
                f[(x, y)] = wk.aerial(c, dist, HAZE, 0.48)


def valley(f, L):
    """The flat between the hills and us: long drifts of flowers lying across it, thin far off
    and broader toward us, each with a lit top edge and its own soft texture."""
    edges = [(0.0, 'wp_gold'), (2.2, 'wp_lupine'), (4.6, 'wp_poppy'), (7.6, 'wp_gold'), (8.8, 'wp_lupine')]
    for y in range(L['floor'], N):
        for x in range(N):
            if y < L['floor'] + 1.2 * math.sin(x * 0.16 + 1.0):
                continue
            q = y - L['floor'] + 1.5 * math.sin(x * 0.13 + 2.2) + 1.4 * (vnoise(x, y * 0.5, 6.0, 41) - 0.5)
            i = max(j for j, (e, _) in enumerate(edges) if q >= e or j == 0)
            kind = edges[i][1]
            step = LEVEL[kind] + (0.7 if q - edges[i][0] < 1 else 0) + 1.0 * (noise(x // 2, y, 42) - 0.5)
            f[(x, y)] = wk.aerial(shade(kind, step), max(0.0, 0.2 - 0.02 * (y - L['floor'])), HAZE, 0.48)


def wash(f, L):
    """The sandy wash: pale dry sand winding down, its left bank in shade."""
    pts = L['wash']
    for (x0, y0, w0), (x1, y1, w1) in zip(pts, pts[1:]):
        for y in range(int(y0), int(y1)):
            t = smoothstep((y - y0) / (y1 - y0))
            c, w = x0 + (x1 - x0) * t, w0 + (w1 - w0) * t
            for x in range(int(c - w - 1), int(c + w + 2)):
                if abs(x + 0.5 - c) <= w + 0.25 and 0 <= x < N:
                    left = x + 0.5 - c > w - 0.8                  # under the bank on the sun's side
                    col = mix(shade('wp_sand', 6.0 if left else 9.2 - 0.3 * (y % 2)), shade('wp_clay', 8), 0.6)
                    f[(x, y)] = wk.aerial(col, 0.2, HAZE, 0.5)


def ocotillo(x, y, h):
    """An ocotillo: a few thin thorny wands fanning wide from one foot, each tipped with red."""
    out = {}
    for dx, hh in ((-0.62, 0.72), (-0.28, 1.0), (0.12, 0.86), (0.6, 0.94)):
        last = None
        for i in range(int(h * hh) + 1):
            t = i / h
            last = (int(round(x + dx * h * t ** 1.25)), y - i)
            out[last] = shade('wp_leaf', 2.4 if dx < 0 else 3.4)
        out[last] = '#E04428'
        out[(last[0], last[1] + 1)] = '#B83428'
    return out


def yucca(x, y):
    """A yucca: a low burst of stiff blades and one tall spike of cream flowers."""
    out = {}
    for dx, dy, st in ((-3, -1, 2.4), (-2, 0, 2.0), (-2, -2, 2.6), (-1, -1, 2.2), (0, 0, 1.8), (0, -1, 2.4),
                       (1, -1, 3.6), (2, 0, 3.4), (2, -2, 4.4), (3, -1, 4.2)):
        out[(x + dx, y + dy)] = shade('wp_leaf', st)
    for i in range(2, 8):
        out[(x, y - i)] = shade('wp_clay', 9.0) if i > 3 else shade('wp_leaf', 4.0)
    out[(x + 1, y - 5)] = out[(x - 1, y - 6)] = shade('wp_clay', 7.0)
    return out


# ---- the near flowers

def in_ellipse(u, v, e):
    cx, cy, rx, ry, a = e
    du, dv = u - cx, v - cy
    c, s = math.cos(a), math.sin(a)
    p, q = (du * c + dv * s) / rx, (-du * s + dv * c) / ry
    return math.hypot(p, q)


OPEN = [(0.02, -0.36, 0.62, 0.50, 0.0), (-0.52, -0.04, 0.50, 0.46, 0.25), (0.52, -0.04, 0.50, 0.46, -0.25),
        (0.0, 0.36, 0.68, 0.42, 0.0)]


def cup_label(u, v):
    """Which petal of a cup seen from the side covers (u, v), or None: 0 the inside of the back
    petal, 1 and 2 the side petals flaring at the rim, 3 the broad front one."""
    if not -0.95 <= v <= 0.8:
        return None
    half = 0.22 + 0.84 * max(0.0, (0.8 - v) / 1.5) ** 0.55        # a goblet, wide at its rim
    if abs(u) > half:
        return None
    if v >= -0.60 + 0.5 * (u / 0.6) ** 2 and abs(u) < 0.56:
        return 3
    if v >= -0.88 + 0.6 * ((abs(u) - 0.62) / 0.4) ** 2:
        return 1 if u < 0 else 2
    return 0 if v >= -0.82 + 0.3 * (u / 0.5) ** 2 and abs(u) < 0.5 else None


def poppy(cx, cy, r, kind, tilt):
    """A poppy's head, half-width r, its four broad petals lit from the right: an open bowl seen
    from a little above, its dark heart ringed with yellow stamens, or a cup from the side.
    tilt turns the head on its stem."""
    lab, at = {}, {}
    R = int(r) + 2
    ox, oy = int(math.floor(cx)), int(math.floor(cy))
    ca, sa = math.cos(tilt), math.sin(tilt)
    for y in range(oy - R, oy + R + 1):
        for x in range(ox - R, ox + R + 1):
            a, b = (x + 0.5 - cx) / r, (y + 0.5 - cy) / r
            u, v = a * ca + b * sa, -a * sa + b * ca
            at[(x, y)] = (u, v)
            if kind == 'cup':
                i = cup_label(u, v)
                if i is not None:
                    lab[(x, y)] = i
                continue
            for i, e in enumerate(OPEN):
                if in_ellipse(u, v, e) <= 1.0:
                    lab[(x, y)] = i
    out = {}
    for q, i in lab.items():
        (x, y), (u, v) = q, at[q]
        if kind == 'open':
            step = 3.5 + 4.4 * min(1.0, math.hypot(u, v * 1.15)) + 0.9 * u + (0.5 if i == 3 else -0.4 if i == 0 else 0)
        else:
            step = (2.6 if i == 0 else 5.9 + 1.5 * u - 1.9 * v + (0.5 if i == 3 else 0))
        around = [lab.get(p, -1) for p in ((x, y + 1), (x - 1, y), (x + 1, y), (x, y - 1))]
        if any(j > i for j in around):
            step -= 1.5 if i else 0.6                             # in the next petal's shadow
        elif any(0 <= j < i for j in around):
            step += 0.9                                           # a petal's lit rim over the one behind
        out[q] = shade('wp_poppy', round(step * 2) / 2)
    if kind == 'open':
        hx, hy = int(math.floor(cx)), int(math.floor(cy - 0.06 * r))
        big = r > 8
        for dy in range(-2, 3):
            for dx in range(-4, 5):
                if math.hypot(dx / (0.31 * r), dy / (0.24 * r)) <= 1.0:
                    out[(hx + dx, hy + dy)] = shade('wp_poppy', 0.8)
        dots = [(0, -1), (-1, 0), (0, 0), (1, 0)] if big else [(0, 0), (-1, -1), (1, -1)]
        for j, (dx, dy) in enumerate(dots):
            out[(hx + dx, hy + dy)] = shade('wp_gold', 5.5 + (j % 2) * 2)
    return out


def stem(x0, y0, x1, y1, wide):
    """A slender stem from a head at (x0, y0) down to its foot, curving."""
    out = {}
    for y in range(int(y0), int(y1) + 1):
        t = (y - y0) / max(1.0, y1 - y0)
        x = x0 + (x1 - x0) * (t * t * (1.6 - 0.6 * t))
        xi = int(math.floor(x))
        out[(xi, y)] = shade('wp_leaf', 6.6)
        if wide:
            out[(xi - 1, y)] = shade('wp_leaf', 3.6)
    return out


def feather(x, y, size, seed):
    """A tuft of feathery leaves: three thin fronds fanning from one foot, each with short barbs
    in pairs, blue-green and paler at the tips."""
    out = {}
    for j, a in enumerate((-0.75, 0.05, 0.8)):
        ln = int(size * (1.0 if j == 1 else 0.8) + noise(j, seed, 11))
        for i in range(ln):
            q = (int(round(x + math.sin(a) * i)), int(round(y - math.cos(a) * i)))
            st = 4.0 + 3.4 * i / ln
            if i % 2 == 1 and 1 < i < ln - 1:
                for s in (-1, 1):
                    out.setdefault((q[0] + s, q[1] - (1 if s * a >= 0 else 0)), shade('wp_leaf', st - 1.0))
            out[q] = shade('wp_leaf', st)
    return out


def lupine(x, top, h, wide):
    """A lupine: a tapering spike of florets in whorls, pale at the tip, over a green stalk."""
    out = {}
    spike = int(h * 0.68)
    for i in range(h):
        y = top + i
        if i >= spike:
            out[(x, y)] = shade('wp_leaf', 5.0)
            continue
        half = 0 if i < 2 else 1 if i < spike * (0.45 if wide else 2) else 2
        whorl = i % 3
        for dx in range(-half, half + 1):
            if half and abs(dx) == half and whorl == 2:
                continue                                          # a gap between whorls
            step = 6.6 - 2.4 * i / spike + 1.1 * dx / max(1, half) - (1.7 if whorl == 2 else 0)
            out[(x + dx, y)] = shade('wp_lupine', round(step * 2) / 2 + (0.8 if whorl == 0 and dx >= 0 else 0))
    return out


MINI = {
    'wp_poppy': ([" ab ", "abbc", " dd "], {'a': 5.4, 'b': 6.8, 'c': 7.8, 'd': 3.4}),
    'wp_gold': ([" a ", "bcb", " a "], {'a': 6.6, 'b': 7.6, 'c': 2.6}),
    'wp_lupine': ([" a", "bc", "bd", "e "], {'a': 8.0, 'b': 4.6, 'c': 6.4, 'd': 5.4, 'e': 3.6}),
}


def near_carpet(f, L):
    """The ground at our feet: dark leaves thick with small flowers, tiny and close together at
    the back, whole small poppies, lupines and daisies in front, with tufts of feathery green."""
    for y in range(L['near'] - 3, N):
        for x in range(N):
            if y < L['near'] + 2.4 * (vnoise(x, 1, 4.0, 51) - 0.5):
                continue
            f[(x, y)] = shade('wp_leaf', round(2 * (2.6 - 0.12 * (y - L['near']) + 1.4 * (vnoise(x, y, 4.0, 52) - 0.5))) / 2)
    for j, y in enumerate((52, 54, 56)):                          # tiny flowers in drifts
        for x in range((j * 2) % 4, N, 4):
            kind = ('wp_lupine', 'wp_poppy', 'wp_lupine', 'wp_gold')[int(3.99 * vnoise(x, y * 2, 7.0, 53))]
            if noise(x, y, 54) > 0.22:
                f[(x, y)] = shade(kind, 5.4)
                f[(x + 1, y)] = shade(kind, 6.4)
    for (x, size) in L['tufts']:
        f.update(feather(x, N - 1, size, x))
    for (x, y, ramp) in L['small']:
        rows, steps = MINI[ramp]
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch != ' ':
                    f[(x + i, y + j)] = shade(ramp, steps[ch])


# ---- the butterfly

WING, WING2, BODY = '#FFF6BE', '#F6CC4E', '#4A3450'
# held poses: wings spread (seen from above) and raised in flight, half open at rest. In flight the
# dark body hangs below the wings: between them it would blink as the butterfly passes.
POSES = {
    'spread': ["WW.WW", ".wWw.", "..B.."],
    'raised': ["WW...", ".WW..", "..B.."],
    'rest': ["W...W", "WWBWW", ".wBw."],
}


def butterfly(L, k):
    """Where the butterfly is in frame k and its pose: at rest on the right-hand poppy, over to
    the left-hand one, a rest there, and back."""
    a, b, lift, bob = L['fly']
    legs = ((10, 24, a, b), (33, 47, b, a))
    for (s, e, p, q) in legs:
        if s <= k < e:
            t = (k - s + 1) / (e - s + 1)
            x = p[0] + (q[0] - p[0]) * t
            y = p[1] + (q[1] - p[1]) * t - lift * math.sin(math.pi * t) + bob * math.sin(4 * math.pi * t)
            return x, y, 'spread' if ((k - s) // 3) % 2 == 0 else 'raised'
    return (*(b if 24 <= k < 33 else a), 'rest')


def butterfly_pixels(L, k, lean):
    x, y, pose = butterfly(L, k)
    rows = POSES[pose]
    x0 = int(round(x - len(rows[0]) / 2)) + (lean if pose == 'rest' else 0)
    y0 = int(round(y - len(rows) / 2))
    key = {'W': WING, 'w': WING2, 'B': BODY}
    return {(x0 + i, y0 + j): key[ch] for j, r in enumerate(rows) for i, ch in enumerate(r) if ch in key}


# ---- the light

def light(k, x, y):
    """How lit the land is at (x, y) in frame k: at REST, then one slow rise and fall as the gap
    behind the cloud passes from right to left, reaching the far hills a little before us."""
    centre = 15.0 + 17.0 * (1 - x / (N - 1)) + 0.10 * (y - 40)
    d = abs(k - centre) / 9.0
    return REST + (1 - REST) * (0.5 + 0.5 * math.cos(math.pi * d) if d < 1 else 0.0)


def lit(c, w):
    """A land colour with the light at w: violet and deep in the shadow, warm and full in the sun."""
    w = round(w * 10) / 10
    return mix(mix(c, SHADE, 0.36 * (1 - w)), SUNLIT, 0.2 * w * w)


def leaning(k, start):
    """Is a poppy leaning in frame k? One held pose once a loop."""
    return -1 if start <= k < start + 9 else 0


# ---- the versions

def paint(v):
    L = ART if v.art else FACE
    n = v.n
    for y in range(N):
        for x in range(N):
            c = sky_at(x, y)
            a = shower(L, x, y)
            if not v.art:
                a *= smoothstep((11 - x) / 5.0) if y < 27 else 1.0
            v.back.put(x, y, wk.C(mix(c, shower_colour(L, x, y), a) if a > 0.02 else c))

    land = {}
    for x in range(N):                                           # the far blue mountains
        t = wk.peaks(x, [(a, b, c * 0.55) for a, b, c in L['far']])
        t = max(t, 26.0 if not v.art else 0)
        for y in range(int(round(t)), 40):
            c = mix('#6C82BC', '#8E9ACC', smoothstep((y - t) / 5.0))
            if (x + y) % 7 < 3 and y - t < 3:
                c = mix(c, '#B8B4DC', 0.5)
            a = shower(L, x, min(y, 24)) if x < 22 else 0.0
            land[(x, y)] = mix(c, '#A8A0C4', 0.7 * a)
    ground = {}
    hills(ground, L)
    valley(ground, L)
    wash(ground, L)
    # the two desert plants keep one light: the butterfly crosses them as the sun does, and the
    # two changes together would flicker on the yucca's pale flowers
    plants = {**yucca(*L['yucca']), **ocotillo(*L['ocotillo'])}
    near = {}
    near_carpet(near, L)
    big = v.art
    for (x, top, h) in L['lupines']:
        near.update(lupine(x, top, h, big or h > 15))

    frames = []
    for k in range(n):
        f = dict(land)
        for (x, y), c in ground.items():
            f[(x, y)] = lit(c, light(k, x, y) if y > 27 else REST)
        f.update({q: lit(c, 0.7) for q, c in plants.items()})
        for (x, y), c in near.items():
            f[(x, y)] = lit(c, 0.72 + 0.4 * (light(k, x, y) - REST))
        for (x, y, r, kind, tilt, foot, when) in L['poppies']:
            dx = leaning(k, when)
            f.update(stem(x + dx, y + r * 0.6, foot, N - 1, big))
            f.update(poppy(x + dx, y, r, kind, tilt))
        f.update(butterfly_pixels(L, k, leaning(k, L['poppies'][1][6]) if 24 <= k < 33 else 0))
        frames.append({q: c for q, c in f.items() if 0 <= q[0] < N and 0 <= q[1] < N and (v.art or v.free(*q))})
    wk.press(v, frames, 'bloom', role='anim')


if __name__ == '__main__':
    wk.text_contrast(skies={'after rain': STOPS})
    _, problems, code = wk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED,
                                 background={"gradient": [STOPS[0][1], STOPS[2][1]]})
    keys = (0, 15, 24, 30)
    wk.review(SLUG, face_keys=keys, art_keys=keys)
    wk.crop_view(SLUG, (0, 24, 63, 44), (0, 12, 15, 18), 'face', scale=6, name='crop-face.png')
    wk.crop_view(SLUG, (6, 0, 60, 24), (0, 12, 15, 18), 'art', scale=6, name='crop-art.png')
    wk.finish(problems, code)
