"""kite-day: Kite Day, the second design of Spring Arrives (2027-03-16).

The picture. A windy green hill on a bright spring morning. Four small figures stand
along its crest, seen from a distance, each flying a kite into a soft blue sky with
white clouds: a red and yellow diamond with a long bowed tail, a blue box kite with two
streamers, a striped delta and an orange fish kite with a forked tail and ribbons. The
wind blows from the left, so the kites ride to the right of their flyers, their strings
sag gently down to the flyers' raised hands, and their tails stream to the right. At
the left edge of the hill stands a bare tree just coming into bud, and a small teal
diamond kite is caught in its branches, tilted, its string snagged, its tail hanging
down. Behind the crest, hazy far hills with hedgerows; on the near slope, fresh grass
combed by the wind and dandelions.

The loop, 20 frames at 200 ms (4 s), calm and seamless. Each kite rides a pixel to and
fro on the wind and rests between moves (spring_kit.glide and bob, each kite on its own
phase), its string following. The tails ripple slowly: a wave travels along each tail
once a loop with soft two-level weights, so each pixel brightens and fades once a pass.
The clouds drift a pixel or so and back, at sub-pixel places. A few dandelion seeds blow
across the meadow (spring_kit.drift_frames). Nothing else moves.

The face. The clock and date sit on the morning sky over x 12-52, y 4-24, with nothing
there and nothing moving beside it. The diamond kite flies tall in the right column, its
tail streaming down the edge; the tree and the caught kite stand in the left column; the
delta, the box kite and the fish fly low over the far hills, below row 28.

The art version flies every kite high across the whole sky on long strings, with more
clouds, the sun's soft glow at the upper left and more seeds on the wind.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import spring_kit as sk  # noqa: E402
from spring_kit import N, mix, noise, hexof  # noqa: E402

SLUG = 'kite-day'
FRAMES = 20
SPEED = 200
META = {"title": "Kite Day", "category": "nature",
        "description": "Kites of every shape fly over a windy green hill on a spring morning, their tails "
                       "fluttering, while one is caught in a budding tree. #kites #spring #pixelart"}

STOPS = sk.SKY_MORNING

# ---- this picture's own materials: kite cloth

sk.paint_kit.register_ramps({
    # orange kite cloth (the fish)
    'sp_kd_orange': sk.make_ramp(['#4A1A0C', '#9A3A12', '#E8701E', '#FFA84A', '#FFE0A8']),
    # violet kite cloth (the delta's outer panels)
    'sp_kd_violet': sk.make_ramp(['#24163E', '#4A2E7A', '#7A56B8', '#AE8EE0', '#E4D8F8']),
    # cobalt kite cloth (the box kite)
    'sp_kd_cobalt': sk.make_ramp(['#0E1A3E', '#1E3A84', '#3466C8', '#76A2EC', '#CCE0FC']),
})

CLOUD = '#FFFFFF'
CLOUD_SHADE = '#DCE6F2'
SEED = '#FFFFF6'            # a dandelion seed's fluff
SEED_EDGE = '#F2F0E2'
SKIN = '#E8B48E'
HAIR = '#3A2618'
HAIR_FAIR = '#C08A44'
TROUSERS = '#3A3E52'


def sky_at(x, y, glow_at=None):
    c = sk.sky_colour(STOPS, y)
    if glow_at:
        gx, gy, gr, gc = glow_at
        d = math.hypot(x - gx, (y - gy) * 1.4)
        if d < gr:
            c = mix(c, gc, 0.7 * (1 - d / gr) ** 1.6)
    return c


# ---- the land

def crest(x):
    """The near hill's top at column x: a broad crest a little left of centre, falling to
    both edges, with a slight unevenness."""
    return 46.0 + 6.5 * ((x - 30) / 32.0) ** 2 + 0.5 * math.sin(x / 3.1)


def far_top(x, layer):
    if layer == 0:
        return 38.5 + 2.2 * math.sin(x / 9.0 + 0.6) + 0.8 * math.sin(x / 3.7)
    return 42.5 + 1.8 * math.sin(x / 7.0 + 2.4) + 0.7 * math.sin(x / 2.9 + 1)


def land(f):
    """The far hills in the haze, the near hill and its grass, the dandelions."""
    for x in range(N):
        # the farthest hills: blue-green, pale with distance
        t0 = int(round(far_top(x, 0)))
        for y in range(t0, N):
            f[(x, y)] = mix(hexof('sp_leaf', 5.6 - 0.3 * (y - t0)), sky_at(x, 40), 0.55)
        # nearer fields: fresher, with hedgerows along their folds
        t1 = int(round(far_top(x, 1)))
        for y in range(t1, N):
            c = mix(hexof('sp_grass', 6.6 - 0.25 * (y - t1)), sky_at(x, 44), 0.3)
            f[(x, y)] = c
        for hy in (t1, t1 + 3):
            if noise(x // 2, hy, 31) > 0.25:
                f[(x, hy)] = mix(hexof('sp_leaf', 3.0), sky_at(x, 44), 0.35)
    # a few round trees on the far fields
    for (tx, ty) in ((18, 42), (21, 42), (46, 43), (57, 41)):
        for (dx, dy, s) in ((0, -1, 4.4), (-1, 0, 3.6), (0, 0, 3.4), (1, 0, 3.0), (0, 1, 2.6)):
            f[(tx + dx, ty + dy)] = mix(hexof('sp_leaf', s), sky_at(tx, 44), 0.3)
    # the near hill
    for x in range(N):
        top = crest(x)
        y0 = int(math.floor(top + 0.5))
        for y in range(y0, N):
            d = y - top
            # lit from the upper left: palest along the crest, deeper down the slope and to the right
            step = 7.6 - 0.16 * d - 0.012 * x
            blade = noise(x // 2 + (y % 3), y, 7) - 0.5
            step += 0.9 * blade
            if d < 1.0:
                step += 0.8                         # the crest's lit rim
            f[(x, y)] = hexof('sp_grass', step)
    # wind-combed streaks: short strokes leaning right
    rnd = random.Random(12)
    for _ in range(46):
        x = rnd.randint(0, N - 3)
        y = rnd.randint(int(crest(x)) + 3, N - 1)
        lit = rnd.random() < 0.55
        for i in range(rnd.randint(2, 3)):
            q = (x + i, y - (1 if i == 2 else 0))
            if q in f and q[1] >= crest(q[0]) + 2:
                f[q] = hexof('sp_grass', 8.4 if lit else 4.4)
    # dandelions and a few white daisies, more near the front
    rnd = random.Random(5)
    for _ in range(26):
        x = rnd.randint(1, N - 2)
        y = rnd.randint(int(crest(x)) + 4, N - 1)
        if rnd.random() < 0.7:
            f[(x, y)] = hexof('sp_daffodil', 8.2)
            if y + 1 < N:
                f[(x, y + 1)] = hexof('sp_leaf', 3.4)
        else:
            f[(x, y)] = hexof('sp_wool', 9.6)


# ---- the tree and the caught kite

def stroke(f, pts, r0, r1, seed):
    """A trunk or branch along a polyline, r0 thick at its start and r1 at its end, lit on
    its upper-left edge."""
    seg = []
    for (a, b) in zip(pts, pts[1:]):
        L = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) * 3))
        for i in range(L):
            seg.append((a[0] + (b[0] - a[0]) * i / L, a[1] + (b[1] - a[1]) * i / L))
    seg.append(pts[-1])
    area = {}
    for i, (cx, cy) in enumerate(seg):
        r = r0 + (r1 - r0) * i / max(1, len(seg) - 1)
        for y in range(int(cy - r - 1), int(cy + r + 2)):
            for x in range(int(cx - r - 1), int(cx + r + 2)):
                dx, dy = x + 0.5 - cx, y + 0.5 - cy
                if math.hypot(dx, dy) <= max(r, 0.5) + 0.15:
                    s = (-dx - dy) / max(0.8, r)
                    area[(x, y)] = max(area.get((x, y), -9), s)
    for (x, y), s in area.items():
        step = 3.0 + 2.4 * max(-1.0, min(1.0, s)) + (0.5 if noise(x, y // 2, seed) > 0.8 else 0)
        f[(x, y)] = hexof('sp_bark', step)


TREE_TRUNK = [(9.0, 64), (9.5, 56), (8.5, 48), (9.5, 40), (8.4, 32), (9.0, 24), (7.8, 16), (8.2, 9), (7.0, 2)]
# limbs and twigs: (polyline, thickness at its start, at its end)
TREE_BRANCHES = [
    ([(9.2, 41), (11.5, 37), (13, 35), (14, 34)], 1.0, 0.4),
    ([(13.0, 35.5), (14, 32), (14.5, 30)], 0.5, 0.4),
    ([(11.5, 37.5), (13.5, 38.5), (15.5, 39)], 0.5, 0.4),
    ([(8.6, 36), (6, 33), (4, 31.5), (2, 31)], 0.9, 0.4),
    ([(5.0, 32.5), (3.5, 35), (2, 36.5)], 0.5, 0.4),
    ([(9.0, 28), (10.5, 25.5), (11, 23), (11, 21)], 0.7, 0.4),
    ([(8.6, 24), (6, 22.5), (4.5, 22.5)], 0.6, 0.4),
    ([(7.9, 17), (10, 14), (11, 11), (11, 8)], 0.6, 0.4),
    ([(7.8, 13), (5, 11), (3, 10), (1, 10)], 0.6, 0.4),
    ([(7.8, 7), (9.5, 4), (10.5, 2), (11, 0)], 0.5, 0.4),
    ([(7.4, 4), (5, 1.5), (4, 0)], 0.5, 0.4),
    ([(9.0, 47), (6, 44.5), (4, 43.5)], 0.7, 0.4),
]
# where the buds are: twig tips and along the branches
TREE_BUDS = [(14, 33), (15, 34), (14, 29), (15, 39), (2, 30), (1, 31), (2, 37), (11, 20), (12, 22), (4, 22),
             (11, 7), (12, 10), (0, 10), (11, 0), (10, 1), (4, 0), (5, 2), (4, 43), (12, 25), (6, 12),
             (3, 32), (12, 36), (10, 15), (11, 3), (14, 34), (1, 9)]


def tree(f):
    """The bare tree at the left edge, just in bud: a dark trunk swelling at its foot,
    limbs that fork into thin twigs, fresh green buds at the twig tips and a few pink ones."""
    stroke(f, TREE_TRUNK, 1.7, 0.5, 3)
    for (x, y) in ((6, 61), (5, 62), (11, 60), (12, 61), (13, 62)):
        f[(x, y)] = hexof('sp_bark', 2.6)                     # the roots' flare
    for i, (pts, r0, r1) in enumerate(TREE_BRANCHES):
        stroke(f, pts, r0, r1, 10 + i)
    # the trunk's shade on the grass, falling to the lower right
    for x in range(12, 20):
        for y in (61 + (x - 12) // 3, 62 + (x - 12) // 3):
            if (x, y) in f:
                f[(x, y)] = mix(f[(x, y)], hexof('sp_grass', 2.0), 0.35)
    for i, q in enumerate(TREE_BUDS):
        f[q] = hexof('sp_leaf', 8.8) if i % 4 else hexof('sp_blossom', 7.4)


CAUGHT = dict(cx=4.0, cy=15.0, angle=-0.25, w=3.8, ht=3.6, hb=6.0)


def diamond_px(cx, cy, w, ht, hb, angle=0.0):
    """The pixels of a diamond kite centred on its spar's crossing (cx, cy): half-width w,
    ht above the spar and hb below, turned by `angle` (radians). {(x, y): (u, v)}, where
    (u, v) is the pixel's place across and along the kite (u < 0 left, v < 0 top)."""
    out = {}
    ca, sa = math.cos(angle), math.sin(angle)
    r = int(max(w, ht, hb)) + 2
    for y in range(int(cy) - r, int(cy) + r + 1):
        for x in range(int(cx) - r, int(cx) + r + 1):
            dx, dy = x - cx, y - cy
            u = dx * ca + dy * sa
            v = -dx * sa + dy * ca
            a = abs(u) / (w + 0.5) + (-v / (ht + 0.5) if v < 0 else v / (hb + 0.5))
            if a <= 1.0:
                out[(x, y)] = (u, v)
    return out


def caught_tail_start():
    """The caught kite's bottom tip, where its tail hangs from."""
    c = CAUGHT
    return (c['cx'] - c['hb'] * math.sin(c['angle']) + 0.5, c['cy'] + c['hb'] * math.cos(c['angle']) + 0.5)


def caught_kite(f):
    """The small red and white diamond caught in the tree, tipped over against the trunk,
    its string snagged round the limb above it."""
    c = CAUGHT
    px = diamond_px(c['cx'], c['cy'], c['w'], c['ht'], c['hb'], c['angle'])
    for (x, y), (u, v) in px.items():
        if (u < 0) == (v < 0):
            col = hexof('sp_rose', 6.6 if v < 0 else 5.4)
        else:
            col = hexof('sp_wool', 9.8 if v < 0 else 8.4)
        if abs(u) < 0.5 or abs(v) < 0.5:
            col = hexof('sp_wood', 5.6)                      # the spars
        f[(x, y)] = col
    # the snagged string: from its middle up over the limb above, hanging in a short loop
    for q in ((5, 13), (6, 12), (6, 11), (7, 11)):
        f[q] = mix(f.get(q, sky_at(*q)), '#F4F0E6', 0.75)


# ---- kites

def diamond_kite(f, cx, cy, w=4, ht=4, hb=7, a='sp_rose', b='sp_daffodil'):
    """A classic diamond: quartered in two colours, lit from the upper left, its spars dark
    across it. Returns its bridle point (where the string ties on)."""
    for (x, y), (u, v) in diamond_px(cx, cy, w, ht, hb).items():
        if u < 0 and v < 0:
            col = hexof(a, 7.0)
        elif v < 0:
            col = hexof(b, 7.6)
        elif u < 0:
            col = hexof(b, 6.2)
        else:
            col = hexof(a, 5.0)
        if u == 0 or v == 0:
            col = hexof('sp_wood', 3.0)
        f[(x, y)] = col
    return (cx, cy + 1)


def box_kite(f, x0, y0, w=5, h=11):
    """A box kite seen a little from the side: two cloth cells, a front face lit (a white
    band round each) and a side face in shade, the open middle crossed by its corner sticks."""
    cell = h * 4 // 11
    for j in range(h):
        for i in range(w):
            x, y = x0 + i, y0 + j
            front = i < w - 2
            if j < cell or j >= h - cell:
                jj = j if j < cell else j - (h - cell)
                if front:
                    col = hexof('sp_kd_cobalt', 7.4 - 0.5 * jj)
                    if jj == 1:
                        col = hexof('sp_wool', 9.6)             # the white band
                else:
                    col = hexof('sp_kd_cobalt', 4.4 - 0.3 * jj)
                    if jj == 1:
                        col = hexof('sp_wool', 6.6)
                f[(x, y)] = col
            elif i in (0, w - 2):
                f[(x, y)] = hexof('sp_wool', 7.6 if i == 0 else 5.6)   # the sticks, pale
    return (x0, y0 + h // 2)


def delta_kite(f, cx, y0, hw=6, h=7):
    """A delta: a wide triangle, its point up, in bands of violet, rose and daffodil from
    its edges in to its spine, the right half a step in shade; a small keel under it."""
    for j in range(h):
        half = 0.6 + hw * j / (h - 1)
        for x in range(int(cx - half - 1), int(cx + half + 2)):
            u = x - cx
            if abs(u) > half + 0.1:
                continue
            if j == h - 1 and 1 < abs(u) < half - 0.8:
                continue                                       # the trailing edge's notches
            r = abs(u) / max(1.0, half)
            if abs(u) < 0.5:
                col = hexof('sp_wood', 3.4)                    # the spine
            elif r > 0.62:
                col = hexof('sp_kd_violet', 6.4)
            elif r > 0.3:
                col = hexof('sp_rose', 7.4)
            else:
                col = hexof('sp_daffodil', 8.2)
            if u > 0:
                col = mix(col, '#283060', 0.2)
            f[(x, int(y0 + j))] = col
    f[(int(cx), int(y0 + h))] = hexof('sp_kd_violet', 4.0)    # the keel
    return (cx, y0 + h)


FISH = ["..ooOO.....",
        ".oOOOOOo..t",
        "eoOoOoOoott",
        "obbbbbbbo.t",
        "..bbbbb...."]
FISH_TAIL_TIPS = ((10, 1), (10, 3))


def fish_kite(f, x0, y0):
    """An orange fish kite heading into the wind: a round head with an eye, scales marked on
    its back, a pale belly and a forked tail. Returns its bridle point."""
    legend = {'o': hexof('sp_kd_orange', 5.6), 'O': hexof('sp_kd_orange', 7.2), 'b': hexof('sp_daffodil', 9.0),
              'e': '#1E1420', 't': hexof('sp_kd_orange', 4.6)}
    for j, row in enumerate(FISH):
        for i, ch in enumerate(row):
            if ch in legend:
                f[(x0 + i, y0 + j)] = legend[ch]
    f[(x0 + 1, y0 + 2)] = '#FFF8EE'                     # the eye's light
    f[(x0 + 0, y0 + 2)] = '#1E1420'
    return (x0 + 3, y0 + 4)


# ---- tails, strings, figures

def tail_pixels(start, direction, length, amp, wavelength, k, n, lag_offset=None, sag=0.0, width=1.0):
    """A ribbon tail as two-level soft pixels: {(x, y): (level, s)}. It runs from `start` along
    `direction` (dx, dy per pixel of length), sagging by sag * s^2, and a wave travels down
    it once a loop: its sideways offset at distance s is amp(s) * sin(2 pi (k/n - s/wavelength)).
    lag_offset(s) adds the kite's own movement reaching down the tail late and softly.
    Each pixel's cover is the most any point of the tail gives it; >= 0.6 is full, >= 0.25
    half, so a pixel brightens once and fades once as a crest passes."""
    dx, dy = direction
    L = math.hypot(dx, dy)
    dx, dy = dx / L, dy / L
    px, py = -dy, dx                               # across the tail
    cells = {}
    s = 0.0
    while s <= length:
        a = amp(s) if callable(amp) else amp
        off = a * math.sin(2 * math.pi * (k / n - s / wavelength))
        cx = start[0] + dx * s + px * off
        cy = start[1] + dy * s + py * off + sag * s * s
        if lag_offset:
            ox, oy = lag_offset(s)
            cx, cy = cx + ox, cy + oy
        for ox_ in range(math.floor(cx - width / 2), math.floor(cx + width / 2) + 1):
            for oy_ in range(math.floor(cy - 0.5), math.floor(cy + 0.5) + 1):
                w = sk.cover(cx, ox_, width) * sk.cover(cy, oy_, 1.0)
                if w > cells.get((ox_, oy_), (0, 0))[0]:
                    cells[(ox_, oy_)] = (w, s)
        s += 0.2
    out = {}
    for q, (w, s) in cells.items():
        lv = 1.0 if w >= 0.6 else 0.5 if w >= 0.25 else 0.0
        if lv:
            out[q] = (lv, s)
    return out


def lay_tail(f, cells, colour, behind, colour2=None, every=3):
    """Paint a tail's soft pixels: full in its colour (alternating with colour2 every `every`
    pixels down the tail, a striped ribbon), half mixed with what is behind."""
    for q, (lv, s) in cells.items():
        if not (0 <= q[0] < N and 0 <= q[1] < N):
            continue
        c = colour
        if colour2 and int(s / every) % 2:
            c = colour2
        under = f.get(q) or behind(*q)
        f[q] = c if lv >= 1.0 else mix(under, c, 0.5)


def sag_line(a, b, sag):
    """A kite string from a to b, sagging by `sag` pixels at its middle: 1-pixel steps."""
    pts = []
    L = max(abs(b[0] - a[0]), abs(b[1] - a[1]))
    steps = int(L * 2) + 2
    for i in range(steps + 1):
        t = i / steps
        x = a[0] + (b[0] - a[0]) * t
        y = a[1] + (b[1] - a[1]) * t + sag * 4 * t * (1 - t)
        q = (int(round(x)), int(round(y)))
        if not pts or pts[-1] != q:
            pts.append(q)
    return pts


def string(f, a, b, sag, behind):
    for q in sag_line(a, b, sag):
        if 0 <= q[0] < N and 0 <= q[1] < N:
            under = f.get(q) or behind(*q)
            f[q] = mix(under, '#4A4458', 0.3)


ADULT = [".h.",
         ".sk",
         "jJ.",
         "jJ.",
         ".p.",
         "p.p"]
CHILD = [".h.",
         ".sk",
         "jJ.",
         "p.p"]


def figure(f, x, rows, jacket, hair=HAIR):
    """A small figure on the crest seen from far off, facing the wind with a hand raised
    to the string; feet on the crest at column x. Returns the hand."""
    h = len(rows)
    feet = int(math.floor(crest(x + 1) + 0.5))
    y0 = feet - h + 1
    legend = {'h': hair, 's': SKIN, 'k': SKIN, 'j': mix(jacket, '#000000', 0.25), 'J': jacket, 'p': TROUSERS}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in legend:
                f[(x + i, y0 + j)] = legend[ch]
    return (x + 2, y0 + 1)


# Layouts. Kites: kind, place, its flyer's (column, build, jacket, hair), the motion's phases.
FACE = dict(
    kites=dict(diamond=(59, 7), delta=(21, 29), box=(32, 29), fish=(41, 30)),
    flyers=dict(diamond=(52, ADULT, hexof('sp_rose', 6.0), HAIR),
                delta=(13, ADULT, hexof('sp_daffodil', 7.4), HAIR_FAIR),
                box=(25, CHILD, hexof('sp_kd_cobalt', 6.0), HAIR),
                fish=(35, ADULT, hexof('sp_leaf', 4.4), HAIR)),
    seeds=[(0, 14.0, 52.0, 19, 0.4, -0.06), (7, 30.0, 58.0, 19, 0.4, -0.04), (13, 44.0, 51.0, 18, 0.38, -0.08),
           (3, 2.0, 60.0, 19, 0.42, -0.05)],
)

ART = dict(
    kites=dict(diamond=(22, 8), delta=(37, 16), box=(55, 5), fish=(44, 30)),
    flyers=dict(diamond=FACE['flyers']['delta'], delta=FACE['flyers']['box'], fish=FACE['flyers']['fish'],
                box=FACE['flyers']['diamond']),
    seeds=FACE['seeds'] + [(10, 20.0, 46.0, 19, 0.4, -0.05), (16, 40.0, 60.5, 18, 0.4, 0.0)],
)

# clouds: (cx, cy, puffs [(dx, dy, r)], drift amplitude, phase)
CLOUDS_FACE = [
    (25.0, 36.2, [(-4, 0.4, 2.0), (-1, -0.6, 2.6), (2.5, 0, 2.2), (5, 0.6, 1.5)], 1.5, 0.0),
    (59.0, 34.4, [(-3, 0.4, 2.0), (0, -0.4, 2.6), (3.5, 0.4, 2.0)], 1.5, 0.35),
]
CLOUDS_ART = [
    (13.0, 26.0, [(-5, 0.6, 2.0), (-2, -0.6, 2.8), (1.5, -1, 3.0), (5, 0.3, 2.2), (7.5, 0.8, 1.4)], 1.5, 0.1),
    (34.0, 6.0, [(-4, 0.5, 2.2), (-1, -0.6, 2.8), (2.5, 0, 2.4), (5.5, 0.6, 1.6)], 1.5, 0.45),
    (57.0, 26.0, [(-4, 0.4, 2.0), (-1, -0.6, 2.8), (2.5, 0.2, 2.2), (5, 0.6, 1.5)], 1.5, 0.7),
] + CLOUDS_FACE


def drift(amp, phase, k, n):
    """A cloud's drift at frame k: out to amp and back once a loop, eased, sub-pixel."""
    return amp * 0.5 * (1 - math.cos(2 * math.pi * (k / n + phase)))


def clouds(f, specs, k, n, glow_at):
    """Soft white clouds over the sky, at sub-pixel places: each a cluster of round puffs,
    white on top, a cool shade underneath, the edge soft so a drift moves it smoothly."""
    for (cx, cy, puffs, amp, phase) in specs:
        ox = drift(amp, phase, k, n)
        for y in range(int(cy - 6), int(cy + 5)):
            for x in range(int(cx - 12), int(cx + 13)):
                a = 0.0
                for (dx, dy, r) in puffs:
                    d = math.hypot(x + 0.5 - (cx + dx + ox), (y + 0.5 - (cy + dy)) * 1.25)
                    a = max(a, min(1.0, max(0.0, (r - d) / 1.1 + 0.5)))
                if a <= 0.05 or not (0 <= x < N and 0 <= y < N):
                    continue
                flat = cy + 1.4                        # the cloud's flat, shaded base
                if y + 0.5 > flat + 0.6:
                    continue
                shade = max(0.0, min(1.0, (y + 0.5 - (cy - 2.0)) / 3.2))
                col = mix(CLOUD, CLOUD_SHADE, shade)
                # two levels, as the particles: soft without a smear of colours
                a = 1.0 if a >= 0.7 else 0.5 if a >= 0.3 else 0.0
                if a:
                    f[(x, y)] = mix(sky_at(x, y, glow_at), col, a * 0.92)


def kite_motion(n, phase):
    gx = sk.glide(n, 1, offset=phase, speed_ms=SPEED)
    gy = sk.bob(n, 1, offset=phase + 0.3, speed_ms=SPEED)

    def smooth(t):
        u = (t / n + phase) % 1.0
        v = (t / n + phase + 0.3) % 1.0
        return (0.5 * (1 - math.cos(2 * math.pi * u)), 0.5 * (1 - math.cos(2 * math.pi * v)))
    return gx, gy, smooth


def tail_lag(k, gx, gy, smooth, lag=0.35, reach=3.0):
    """How a kite's movement reaches down its tail: exact at the kite, then softly and late."""
    def f(s):
        w = min(1.0, s / reach)
        sx, sy = smooth(k - s * lag)
        return ((1 - w) * gx[k] + w * sx, (1 - w) * gy[k] + w * sy)
    return f


PHASES = dict(diamond=0.0, delta=0.55, box=0.25, fish=0.8)


def paint(v):
    L = ART if v.art else FACE
    n = v.n
    glow_at = (8, 2, 22, '#FFF8E4') if v.art else None
    sk.sky(v, STOPS, glow_at=glow_at)
    behind = lambda x, y: v.back.get(x, y)[1]     # noqa: E731

    still = {}
    land(still)
    hands = {}
    for name, (fx, rows, jacket, hair) in L['flyers'].items():
        hands[name] = figure(still, fx, rows, jacket, hair)
    tree(still)
    caught_kite(still)
    motion = {name: kite_motion(n, PHASES[name]) for name in L['kites']}

    def keep(x, y):
        return v.art or not sk.near_calm(x, y)

    seeds = [sk.particle_path(s, x, y, [(fr, dx, dy)], SEED, SEED_EDGE, size=(1.3, 1.0), fade=2)
             for (s, x, y, fr, dx, dy) in L['seeds']]
    pf, lit = sk.drift_frames(seeds, n, keep)
    bad = sk.spacing_problems(lit, n)
    if bad:
        raise ValueError(f"{'art' if v.art else 'face'}: seeds break the spacing rule: {bad[:6]}")

    frames = []
    for k in range(n):
        f = {}
        clouds(f, CLOUDS_ART if v.art else CLOUDS_FACE, k, n, glow_at)
        f.update(still)
        bk = lambda x, y: f.get((x, y)) or behind(x, y)    # noqa: E731
        # the caught kite's tail: it hangs, and only its lower half sways a little
        ct = tail_pixels(caught_tail_start(), (0.1, 1.0), 11.0, lambda s: 0.7 * min(1.0, s / 5), 9.0, k, n)
        lay_tail(f, ct, hexof('sp_daffodil', 8.4), bk, hexof('sp_kd_cobalt', 6.4), every=2)
        # the strings first, then the kites over their ends, then the tails
        drawn = {}
        for name, (kx, ky) in L['kites'].items():
            gx, gy, smooth = motion[name]
            x, y = kx + gx[k], ky + gy[k]
            drawn[name] = (x, y, gx, gy, smooth)
        bridles = {}
        tmp = {}
        for name, (x, y, *_ ) in drawn.items():
            if name == 'diamond':
                bridles[name] = diamond_kite(tmp, x, y, w=4 if v.art else 3)
            elif name == 'box':
                bridles[name] = box_kite(tmp, x, y)
            elif name == 'delta':
                bridles[name] = delta_kite(tmp, x, y)
            else:
                bridles[name] = fish_kite(tmp, x, y)
        for name in L['kites']:
            hx, hy = hands[name]
            bx, by = bridles[name]
            span = math.hypot(bx - hx, by - hy)
            string(f, (hx, hy), (bx, by), min(3.0, 0.08 * span), bk)
        # tails, behind the kites
        for name, (x, y, gx, gy, smooth) in drawn.items():
            lagf = tail_lag(k, gx, gy, smooth)
            kx, ky = L['kites'][name]
            if name == 'diamond':
                cells = tail_pixels((kx + 0.0, ky + 8.0), (0.35, 1.0), 16.0 if not v.art else 17.0,
                                    lambda s: 0.9 * min(1.0, s / 5), 9.0, k, n, lagf, sag=0.0)
                lay_tail(f, cells, hexof('sp_rose', 6.6), bk, hexof('sp_daffodil', 8.6), every=3)
            elif name == 'delta':
                cells = tail_pixels((kx + 0.0, ky + 8.0), (1.0, 0.45), 9.0,
                                    lambda s: 0.8 * min(1.0, s / 4), 8.0, k, n, lagf)
                lay_tail(f, cells, hexof('sp_kd_violet', 6.0), bk)
            elif name == 'box':
                for dxs in (1.0, 3.0):
                    cells = tail_pixels((kx + dxs, ky + 11.0), (0.6, 1.0), 6.0,
                                        lambda s: 0.6 * min(1.0, s / 3), 7.0, k, n, lagf)
                    lay_tail(f, cells, hexof('sp_rose', 7.0) if dxs < 2 else hexof('sp_daffodil', 8.4), bk)
            else:
                for (tx, ty), col in zip(FISH_TAIL_TIPS, (hexof('sp_daffodil', 8.4), hexof('sp_rose', 7.0))):
                    cells = tail_pixels((kx + tx + 1.0, ky + ty), (1.0, 0.25), 6.0,
                                        lambda s: 0.6 * min(1.0, s / 3), 7.0, k, n, lagf)
                    lay_tail(f, cells, col, bk)
        f.update(tmp)
        f = sk.lay(f, pf[k], behind=behind)
        f = {q: c for q, c in f.items() if 0 <= q[0] < N and 0 <= q[1] < N}
        frames.append(f)
    sk.press(v, frames, 'kites', role='anim')


if __name__ == '__main__':
    sk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    sk.review(SLUG, face_keys=(0, 5, 10, 15), art_keys=(0, 5, 10, 15))
    sk.crop_view(SLUG, (40, 0, 63, 30), range(0, 20, 2), 'face', scale=8, name='crop-diamond.png')
    sk.crop_view(SLUG, (0, 4, 20, 34), range(0, 20, 2), 'face', scale=8, name='crop-tree.png')
    sk.crop_view(SLUG, (10, 26, 60, 50), range(0, 20, 4), 'face', scale=6, name='crop-face.png')
    sk.crop_view(SLUG, (0, 0, 63, 63), range(0, 20, 4), 'art', scale=6, name='crop-art.png')
