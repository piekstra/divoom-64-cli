"""egg-hunt: Egg Hunt, the last design of Spring Arrives (2027-03-26).

The picture. A spring garden on a sunny morning, set for an egg hunt. A clipped hedge runs
across the back of the lawn under a soft blue sky; an old apple tree in blossom stands at
the left, its roots gripping the grass; a wooden garden bench stands before the hedge at
the right. In front of it all a flower bed of daffodils and tulips curves across the lawn,
and a small wicker basket, half full, waits on the grass beside a blue watering can.
Painted eggs (dotted, striped, zig-zag, in pastels and brights) hide everywhere, small and
partly hidden: in tufts of grass, among the daffodils and the tulips, in the shade under
the hedge, in the crook of a root, one on the bench and one peeking out of the watering
can. A white garden rabbit, drawn as a real rabbit, sits in the tulip bed.

The loop, 20 frames at 200 ms (4 s), calm and seamless. The rabbit peeks out of the tulips
(ears and face over the flowers), twitches its nose, sits up tall, twitches again, crouches,
takes one small hop and settles back among the tulips; each pose is held 2-3 frames. The
egg under the hedge glints once: a soft shine that crosses it slowly. A few tulips and
daffodils nod, and an orange-tip butterfly drifts over the bed at sub-pixel places, its
wings opening and closing in held poses. Nothing else moves.

The face. The clock and date sit on the morning sky (SKY_MORNING) over x 12-52, y 4-24,
with nothing in front of it. The apple tree climbs the left column (x 0-10) and the sun's
soft glow sits in the right column; the hedge's top is below row 28, and everything that
moves is below row 34.

The art version spreads the apple tree's blossom over the upper left, lets a cherry tree
in blossom rise behind the hedge, shows the sun at the upper right and two soft clouds,
and sends the butterfly a little higher.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import random  # noqa: E402

import spring_kit as sk  # noqa: E402
from spring_kit import N, mix, noise, hexof  # noqa: E402

SLUG = 'egg-hunt'
FRAMES = 20
SPEED = 200
META = {"title": "Egg Hunt", "category": "holiday",
        "description": "Painted eggs hide all over a sunny spring garden, in the grass, the tulips, "
                       "under the hedge and on the bench, while a white rabbit peeks out of the "
                       "flowers. #egghunt #spring #pixelart"}

STOPS = sk.SKY_MORNING
HEDGE_BASE = 37             # the lawn starts under the hedge
GROUND = 52                 # the rabbit's feet, on the bed's soil

# ---- colours that are this picture's own

INK = '#2A1C24'             # an eye, a butterfly's body
WHITE = '#FFFFFF'
SHADE_TONE = '#3A3456'      # the cool shadow an egg's lower left takes
ORANGE = '#F08A2C'          # the butterfly's wing tips
WICKER = ['#4A2E18', '#7A5230', '#A87A48', '#D2A868', '#ECCE92']   # shadow .. lit straw

# Each egg's ground and pattern: pastels and brights.
EGG = {
    'pink':     ('#F7A8C0', '#E2457A'),
    'yellow':   ('#FFE27A', '#F08A2C'),
    'blue':     ('#9CD0F4', '#3A72D0'),
    'lilac':    ('#C8AEF0', '#7A4CC8'),
    'mint':     ('#A8EAC4', '#2E9E6A'),
    'coral':    ('#FF8A6A', '#FFF0A0'),
    'violet':   ('#8A5CD6', '#FFD24A'),
    'aqua':     ('#5CCAD6', '#FFFFFF'),
    'red':      ('#E8384E', '#FFE27A'),
    'peach':    ('#FFC89A', '#3AA0D8'),
    'teal':     ('#2EA6A0', '#FFC0D0'),
}


def wick(t):
    return sk.make_ramp(WICKER)[max(0, min(10, int(round(t))))]


# ---- eggs

EGG_SHAPES = {
    'small': [".x.", "xxx", "xxx", ".x."],
    'mid':   [".x.", "xxx", "xxx", "xxx", ".x."],
    'big':   [".xx.", "xxxx", "xxxx", "xxxx", ".xx."],
}


def egg_pixels(x0, y0, size, colours, pattern):
    """An egg's pixels {(x, y): colour}, top-left at (x0, y0): its ground, its pattern (dots,
    a stripe, two bands, a zig-zag), lit from the upper right (a pale top-right pixel), the
    lower left in cool shade."""
    ground, mark = colours
    rows = EGG_SHAPES[size]
    h, w = len(rows), len(rows[0])
    out = {}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != 'x':
                continue
            on = False
            if pattern == 'stripe':
                on = j == h // 2
            elif pattern == 'bands':
                on = j in (1, h - 2) if h >= 5 else j == 2
            elif pattern == 'dots':
                on = (i + j) % 2 == 1 and 0 < j < h - 1
            elif pattern == 'zig':
                mid = h // 2
                on = (j == mid and i % 2 == 0) or (j == mid + 1 and i % 2 == 1) if w >= 4 else \
                     (j == mid - 1 and i != 1) or (j == mid and i == 1)
            c = mark if on else ground
            # light from the upper right: the left column and the bottom in shade
            shade = (i == 0 and j > 0) + (j == h - 1)
            if shade:
                c = mix(c, SHADE_TONE, 0.22 * shade)
            if i == w - 1 - (1 if rows[j][-1] == '.' else 0) and j == 1 and not on:
                c = mix(c, WHITE, 0.45)
            out[(x0 + i, y0 + j)] = c
    return out


def egg(f, x0, y0, size, name, pattern, shade=0.0):
    """Paint an egg into f; shade (0..1) darkens it where it sits in shadow. Returns its pixels."""
    px = egg_pixels(x0, y0, size, EGG[name], pattern)
    for q, c in px.items():
        f[q] = mix(c, '#1A2A30', shade) if shade else c
    return px


# ---- the lawn and the hedge

def lawn(f):
    """The lawn from under the hedge to the panel's foot: fresh green, paler and hazier toward
    the hedge, with soft mowing stripes and short blades of texture."""
    for y in range(HEDGE_BASE - 1, N):
        t = (y - HEDGE_BASE) / (N - HEDGE_BASE)
        for x in range(N):
            stripe = 0.35 if ((x + 2 * y) // 14) % 2 else -0.15
            blade = 0.9 * (noise(x, y // 2 + (x % 3), 9) - 0.5)
            step = 6.9 - 1.0 * t + stripe + blade
            f[(x, y)] = hexof('sp_grass', step)


def hedge(f, art):
    """The clipped hedge across the back: a soft scalloped top lit by the morning sun, leafy
    clumps, deeper toward its foot, and a band of shade on the grass under it."""
    for x in range(N):
        top = 29.0 + 0.9 * math.sin(x / 2.3) + 0.6 * math.sin(x / 5.1 + 1.0)
        if not art and 12 <= x <= 52:
            top = max(top, 28.0)
        for y in range(int(round(top)), HEDGE_BASE):
            depth = (y - top) / (HEDGE_BASE - top)
            clump = noise(x // 2, (y + x % 2) // 2, 31) - 0.5
            step = 6.6 - 3.6 * depth + 1.6 * clump
            if y == int(round(top)):
                step += 1.4
            f[(x, y)] = hexof('sp_leaf', step)
    for x in range(N):
        for y in (HEDGE_BASE, HEDGE_BASE + 1):
            a = 0.5 if y == HEDGE_BASE else 0.22
            f[(x, y)] = mix(f[(x, y)], hexof('sp_leaf', 1.2), a)


# ---- the apple tree

def stroke(f, pts, r0, r1, seed, mask=None):
    """A trunk, branch or root along a polyline, r0 thick at its start and r1 at its end:
    grey-brown bark, lit on its right (the sun's side), darker on its left, a few knots."""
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
                if math.hypot(dx, dy) <= r + 0.15:
                    s = (dx - 0.6 * dy) / max(0.8, r)
                    area[(x, y)] = max(area.get((x, y), -9), s)
    for (x, y), s in area.items():
        if mask and not mask(x, y):
            continue
        step = 4.0 + 2.4 * s + (0.6 if noise(x, y // 2, seed) > 0.8 else 0)
        if noise(x, y, seed + 3) < 0.03 and s < 0.3:
            step = 2.2
        f[(x, y)] = hexof('sp_bark', step)


def canopy(f, cx, cy, rx, ry, seed, mask=None):
    """A cloud of fresh leaves and apple blossom: a deep green hollow, then small round puffs
    lit from the upper right, each with blossom scattered over its lit side (white, flushed
    pink), so it reads as a tree in flower."""
    rnd = random.Random(seed)
    for y in range(int(cy - ry - 1), int(cy + ry + 2)):
        for x in range(int(cx - rx - 1), int(cx + rx + 2)):
            u, v = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            if u * u + v * v < 0.9 and (not mask or mask(x, y)):
                f[(x, y)] = hexof('sp_leaf', 3.0 + 0.8 * (noise(x, y, seed + 5) - 0.5))
    puffs = []
    for _ in range(int(rx * ry * 0.55) + 3):
        a, r = rnd.random() * 2 * math.pi, math.sqrt(rnd.random())
        puffs.append((cy + math.sin(a) * r * (ry - 1.0), cx + math.cos(a) * r * (rx - 1.2),
                      1.4 + rnd.random() * 1.0))
    puffs.sort()
    for (py, px, pr) in puffs:
        whole = 0.5 * (px - cx) / rx - 0.9 * (py - cy) / ry
        for y in range(int(py - pr - 1), int(py + pr + 2)):
            for x in range(int(px - pr - 1), int(px + pr + 2)):
                dx, dy = x + 0.5 - px, y + 0.5 - py
                d2 = dx * dx + dy * dy
                if d2 > pr * pr or (mask and not mask(x, y)):
                    continue
                own = (dx - dy) / pr
                step = 5.6 + 0.9 * own + 1.2 * whole
                if d2 > (pr - 0.8) ** 2 and dy - dx > 0.3:
                    step -= 1.1
                c = hexof('sp_leaf', step)
                cluster = noise(x // 2, y // 2, seed + 11)
                if cluster > 0.62 and own > -0.3 and noise(x, y, seed + 12) > 0.3:
                    c = hexof('sp_blossom', 9.2 if own > 0.4 else 7.4)
                f[(x, y)] = c


FACE_TREE = dict(
    trunk=([(4.5, 64), (5.0, 54), (4.0, 44), (5.0, 34), (4.0, 22), (3.0, 10), (3.5, -2)], 2.8, 1.4),
    branches=[([(4.5, 34), (9, 30), (14, 28.5)], 1.0, 0.5), ([(4.0, 22), (8, 17), (9, 12)], 0.9, 0.4)],
    canopy=[(3, 2, 6.5, 5.0, 21), (7, 9, 4.5, 4.0, 22), (2, 13, 4.5, 4.5, 23), (6, 20, 5.0, 4.0, 24),
            (3, 26, 4.5, 3.6, 25), (11, 28.5, 5.5, 3.0, 26)],
)
ART_TREE = dict(
    trunk=([(4.5, 64), (5.0, 54), (4.0, 44), (5.5, 34), (7.0, 24), (10.0, 15), (14.0, 6)], 2.8, 1.2),
    branches=[([(4.5, 34), (9, 30), (14, 28.5)], 1.0, 0.5), ([(7.0, 22), (14, 17), (21, 14)], 1.0, 0.5),
              ([(9.5, 16), (6, 10), (3, 5)], 0.9, 0.4)],
    canopy=[(4, 3, 7.5, 6.0, 21), (15, 4, 7.0, 5.0, 22), (25, 6, 5.5, 4.0, 27), (3, 15, 5.0, 4.5, 23),
            (12, 13, 5.5, 4.2, 28), (21, 13, 4.5, 3.2, 29), (6, 21, 5.0, 4.0, 24), (3, 26, 4.5, 3.6, 25),
            (11, 28.5, 5.5, 3.0, 26)],
)


def face_mask(x, y):
    """On the face the tree keeps to the left column above row 27."""
    return y >= 27 or x <= 10


def tree(f, T, art):
    mask = None if art else face_mask
    # the tree's dappled shade on the lawn, falling to the lower left of the trunk
    for y in range(HEDGE_BASE + 1, N):
        for x in range(0, 22):
            if ((x - 6) / 14.0) ** 2 + ((y - 58) / 6.0) ** 2 < 1.0 and noise(x // 2, y // 2, 66) > 0.25:
                f[(x, y)] = mix(f[(x, y)], hexof('sp_grass', 1.8), 0.38)
    pts, r0, r1 = T['trunk']
    stroke(f, pts, r0, r1, 11, mask)
    for k, (pts, a, b) in enumerate(T['branches']):
        stroke(f, pts, a, b, 13 + k, mask)
    for (cx, cy, rx, ry, seed) in T['canopy']:
        canopy(f, cx, cy, rx, ry, seed, mask)


def roots(f):
    """The roots gripping the lawn at the trunk's foot, and in the crook between the trunk and
    the long root to the right an egg, the root's lip over its foot."""
    stroke(f, [(6.5, 55), (10, 59.5), (14, 61.5), (18, 62.5)], 1.7, 0.5, 41)
    stroke(f, [(3.5, 56), (1.5, 61), (0, 63)], 1.6, 0.8, 42)
    stroke(f, [(5.5, 58), (6.5, 62), (7.5, 64)], 1.6, 0.9, 43)
    egg(f, 9, 55, 'mid', 'violet', 'stripe', shade=0.1)
    for (x, y) in ((9, 59), (10, 59), (11, 60)):
        f[(x, y)] = hexof('sp_bark', 5.6)


# ---- the bench

def bench(f):
    """A wooden garden bench before the hedge, seen from the front: two back rails, a seat of
    two lit boards, four legs, its shadow on the grass; an egg sits on the seat."""
    x0, x1 = 45, 62
    for x in range(x0 + 2, x1 + 3):
        for y in (45, 46):
            if (x, y) in f:
                f[(x, y)] = mix(f[(x, y)], hexof('sp_grass', 1.6), 0.45 if y == 45 else 0.25)
    for x in (x0 + 1, x1 - 1):
        for y in range(31, 45):
            f[(x, y)] = hexof('sp_wood', 4.6)
            f[(x + 1, y)] = hexof('sp_wood', 6.8)
    for y, lit in ((32, 8.4), (33, 6.2), (35, 8.0), (36, 5.8)):
        for x in range(x0, x1 + 1):
            f[(x, y)] = hexof('sp_wood', lit + 0.5 * (noise(x // 3, y, 5) - 0.5))
    egg(f, 51, 36, 'mid', 'coral', 'dots')
    for y, lit in ((40, 9.0), (41, 6.6), (42, 4.4)):
        for x in range(x0 - 1, x1 + 2):
            f[(x, y)] = hexof('sp_wood', lit + 0.4 * (noise(x // 4, y, 6) - 0.5))
    for x in (x0 + 1, x1 - 1):
        for y in range(43, 46):
            f[(x, y)] = hexof('sp_wood', 3.6)
            f[(x + 1, y)] = hexof('sp_wood', 5.6)


# ---- the flower bed

def bed_front(x):
    """The bed's front edge at column x: a gentle curve toward us."""
    return 54.0 + 1.6 * math.sin((x - 12) / 30.0 * math.pi)


def bed(f):
    """The bed's dark, crumbly soil from x 12 to 42, its edge softened into the grass."""
    for x in range(11, 44):
        top = 50.0 - 1.2 * math.sin((x - 11) / 33.0 * math.pi)
        bot = bed_front(x)
        for y in range(int(top), int(bot) + 1):
            edge = min(x - 11, 43 - x)
            if edge == 0 and (y < top + 1 or y > bot - 1):
                continue
            step = 4.6 - 1.2 * (y - top) / max(1, bot - top) + 1.0 * (noise(x, y, 51) - 0.5)
            f[(x, y)] = hexof('sp_soil', step)


TULIP_COL = {
    'r': ('sp_rose', 5.6, 7.6),         # red-pink: shade, lit
    'p': ('sp_rose', 7.6, 9.4),         # pale pink
    'w': ('sp_wool', 7.4, 9.6),         # white
}


def tulip(f, x, y, kind, stem=5, dx=0):
    """A tulip, its cup's top-left at (x + dx, y): a stem and one leaf, then a cup of three
    petals with a notched top, lit on the right."""
    for j in range(stem):
        f[(x + 1, y + 3 + j)] = hexof('sp_leaf', 4.0 if j < stem - 1 else 3.2)
    f[(x + 2, y + 3 + stem // 2)] = hexof('sp_leaf', 5.4)
    f[(x + 2, y + 2 + stem // 2)] = hexof('sp_leaf', 6.2)
    if kind == 'v':
        lo, hi = '#6A3CA8', '#A07AE0'
    else:
        ramp, a, b = TULIP_COL[kind]
        lo, hi = hexof(ramp, a), hexof(ramp, b)
    cup = {(0, 0): lo, (2, 0): hi, (0, 1): lo, (1, 1): mix(lo, hi, 0.5), (2, 1): hi,
           (0, 2): mix(lo, SHADE_TONE, 0.2), (1, 2): lo, (2, 2): mix(lo, hi, 0.5)}
    for (i, j), c in cup.items():
        f[(x + dx + i, y + j)] = c


def daffodil(f, x, y, stem=5, dx=0):
    """A daffodil, its head's top-left at (x + dx, y), facing us: pale petals round an
    orange-yellow trumpet, on a green stem with a blade beside it."""
    for j in range(stem):
        f[(x + 1, y + 3 + j)] = hexof('sp_leaf', 4.2 if j < stem - 1 else 3.2)
    f[(x, y + 4)] = hexof('sp_leaf', 5.6)
    f[(x, y + 5)] = hexof('sp_leaf', 4.6)
    head = {(1, 0): hexof('sp_daffodil', 9.4), (0, 1): hexof('sp_daffodil', 8.6),
            (1, 1): hexof('sp_daffodil', 6.0), (2, 1): hexof('sp_daffodil', 9.6),
            (1, 2): hexof('sp_daffodil', 7.6)}
    for (i, j), c in head.items():
        f[(x + dx + i, y + j)] = c


# The back row of the bed (still) and the front row (some nod; drawn over the rabbit):
# (kind, x, top, stem, nods). 'd' a daffodil, else a tulip's colour.
BACK = [('d', 12, 44, 6, None), ('d', 16, 43, 7, None), ('d', 20, 45, 5, None), ('r', 24, 43, 7, None),
        ('v', 36, 42, 8, None), ('r', 40, 43, 7, None)]
FRONT = [('d', 13, 47, 5, 0.1), ('d', 17, 48, 4, None), ('d', 21, 47, 5, 0.55), ('p', 24, 48, 4, None),
         ('r', 33, 48, 4, None), ('p', 37, 47, 5, 0.3), ('v', 41, 48, 4, 0.8)]


def flowers(f, row, nod):
    for (kind, x, y, stem, ph) in row:
        dx = nod[ph] if (ph is not None and nod) else 0
        if kind == 'd':
            daffodil(f, x, y, stem, dx)
        else:
            tulip(f, x, y, kind, stem, dx)


def leaves(f):
    """The bed's foliage in front: broad grey-green tulip leaves and the daffodils' straps,
    arching out of the soil in a low band, lit on their upper right. It hides the rabbit's
    body when it crouches."""
    for x in range(12, 44):
        top = 49.4 + 1.2 * noise(x // 2, 7, 81) + (0.8 if x in (12, 43) else 0)
        bot = bed_front(x) - 1.6
        daff = x < 24
        for y in range(int(round(top)), int(bot) + 1):
            u = (y - top) / max(1.0, bot - top)
            vein = noise(x, 3, 82 + (y - int(top)) // 2)
            step = 6.0 - 2.8 * u + (0.9 if (x + y) % 3 == 0 else 0) + 0.8 * (vein - 0.5)
            c = hexof('sp_leaf', step)
            if not daff:
                c = mix(c, '#7AA0A0', 0.22)       # tulip leaves have a grey bloom
            f[(x, y)] = c
        # the leaf tips curl out over the soil's edge
        if noise(x, 1, 83) > 0.6:
            f[(x, int(round(top)) - 1)] = hexof('sp_leaf', 6.6)


# ---- the basket and the watering can

def basket(f):
    """A small wicker basket on the lawn, half full: a woven body, a rim, a tall arched
    handle, three eggs showing over the rim, its shadow on the grass."""
    x0, y0 = 38, 56            # the rim's left end
    for x in range(x0 + 1, x0 + 11):
        f[(x, y0 + 7)] = mix(f[(x, y0 + 7)], hexof('sp_grass', 1.4), 0.5)
    for x in range(x0 - 1, x0 + 1):
        f[(x, y0 + 6)] = mix(f[(x, y0 + 6)], hexof('sp_grass', 1.6), 0.3)
    egg_box = set(egg(f, x0 + 1, y0 - 3, 'small', 'pink', 'stripe'))
    egg_box |= set(egg(f, x0 + 4, y0 - 4, 'mid', 'aqua', 'dots'))
    egg_box |= set(egg(f, x0 + 7, y0 - 3, 'small', 'yellow', 'bands'))
    # handle: an arch from rim end to rim end
    for (x, y) in sk.line(x0 + 1, y0 - 1, x0 + 2, y0 - 4) + sk.line(x0 + 2, y0 - 4, x0 + 4, y0 - 6) + \
            sk.line(x0 + 4, y0 - 6, x0 + 6, y0 - 6) + sk.line(x0 + 6, y0 - 6, x0 + 8, y0 - 4) + \
            sk.line(x0 + 8, y0 - 4, x0 + 9, y0 - 1):
        if (x, y) in egg_box:
            continue
        f[(x, y)] = wick(4.0 if x < x0 + 5 else 3.2)
        if y < y0 - 5:
            f[(x, y - 1)] = wick(8.0)              # the sun along its top
    for i in range(11):
        f[(x0 + i, y0)] = wick(8.6 if i > 3 else 7.2)
    for j in range(1, 6):
        for i in range(j // 4, 11 - j // 4):
            weave = (i + j) % 2
            f[(x0 + i, y0 + j)] = wick(5.6 + 1.6 * weave - 0.45 * j + (0.6 if i > 6 else -0.3 if i < 2 else 0))


# A watering can seen from the side, spout to the left. B its painted body (shaded by column
# in watering_can), R its rolled rim, H the handle, S the spout, r the spout's rose, o the
# dark inside of the open top, b the body's shaded foot.
CAN = ["...........HHH.",
       "r.........H...H",
       "rS.....RRRRR..H",
       ".S....RooooR..H",
       "..S..BBBBBBBBH.",
       "...SSBBBBBBBB..",
       "....SBBBBBBBB..",
       ".....BBBBBBBB..",
       ".....BBBBBBBB..",
       ".....bbbbbbbb.."]


def watering_can(f):
    """A blue-green painted watering can standing on the lawn at the right: a round-shouldered
    body lit down its sunny right side, a long spout reaching up to the left with its rose, a
    handle arching over the back; an egg peeks out of its open top."""
    x0, y0 = 49, 47            # the sprite's top-left
    for x in range(x0 + 4, x0 + 16):
        q = (x, y0 + 10)
        if q in f:
            f[q] = mix(f[q], hexof('sp_grass', 1.4), 0.45)
    for j, row in enumerate(CAN):
        for i, ch in enumerate(row):
            q = (x0 + i, y0 + j)
            if ch == 'B':
                u = (i - 5) / 7.0
                step = 4.4 + 3.4 * u - 0.15 * j
                if i == 11 and 4 < j < 9:
                    step += 1.8                   # a highlight down its sunny side
                f[q] = hexof('sp_water', step + 0.6)
            elif ch == 'b':
                f[q] = hexof('sp_water', 2.6 + 0.2 * (i - 5))
            elif ch == 'R':
                f[q] = hexof('sp_water', 7.6 if i > 8 else 6.4)
            elif ch == 'H':
                f[q] = hexof('sp_water', 5.4 if j < 2 else 4.4)
            elif ch == 'S':
                f[q] = hexof('sp_water', 4.8 if (i + j) % 2 else 5.6)
            elif ch == 'r':
                f[q] = hexof('sp_water', 7.0 if j == 1 else 5.0)
            elif ch == 'o':
                f[q] = hexof('sp_water', 0.8)
    # the egg peeks out of the open top, its lower half inside the can
    px = egg_pixels(x0 + 7, y0 - 1, 'mid', EGG['red'], 'zig')
    for (x, y), c in px.items():
        if y < y0 + 2:
            f[(x, y)] = c


# ---- tufts of grass

def tuft(f, x, y, egg_args=None, width=4):
    """A tuft of longer, deeper green grass, blades fanning up from its foot at (x, y), an egg
    nestled in it if given: the back blades behind the egg, the front ones across it."""
    blades = []
    for dx in range(-width, width + 1):
        h = 3 + int(3 * noise(dx, y, 91) * (1 - abs(dx) / (width + 1))) + (1 if dx % 2 else 0)
        blades.append((dx, h))
    def blade(dx, h, front):
        lean = 1 if dx > 1 else -1 if dx < -1 else 0
        for j in range(h):
            px = x + dx + (lean if j >= h - 2 else 0)
            step = (3.0 if front else 2.4) + 0.8 * j + (0.6 if dx > 0 else 0)
            f[(px, y - j)] = hexof('sp_leaf', step)
    for dx, h in blades:
        if dx % 2 == 0:
            blade(dx, h, False)
    if egg_args:
        egg(f, *egg_args)
    for dx, h in blades:
        if dx % 2:
            blade(dx, min(h, 3 if egg_args else h), True)


# ---- art-only: the cherry tree behind the hedge, clouds

def cherry_behind(f):
    """A cherry tree in full bloom behind the hedge, in the middle of the art version: a short
    trunk and a soft cloud of pink."""
    stroke(f, [(32, 31), (31.5, 24), (33, 18)], 1.4, 0.8, 71)
    stroke(f, [(31.6, 24), (26, 19)], 0.8, 0.4, 72)
    stroke(f, [(32.5, 22), (38, 17)], 0.8, 0.4, 73)
    rnd = random.Random(74)
    puffs = sorted((15 + 5 * math.sin(a) * rnd.random() ** 0.5 - 1, 32 + 11 * math.cos(a) * rnd.random() ** 0.5,
                    1.8 + rnd.random()) for a in [rnd.random() * 6.283 for _ in range(34)])
    for (py, px, pr) in puffs:
        for y in range(int(py - pr - 1), int(py + pr + 2)):
            for x in range(int(px - pr - 1), int(px + pr + 2)):
                dx, dy = x + 0.5 - px, y + 0.5 - py
                if dx * dx + dy * dy > pr * pr:
                    continue
                step = 6.6 + 0.9 * (dx - dy) / pr - 0.9 * (py - 15) / 5
                if dx * dx + dy * dy > (pr - 0.8) ** 2 and dy - dx > 0.3:
                    step -= 1.0
                f[(x, y)] = mix(hexof('sp_blossom', step), sk.sky_colour(STOPS, 28), 0.18)


def clouds(v):
    """Two soft fair-weather clouds in the art version's sky."""
    for (cx, cy, rx, ry) in ((38, 6, 7.0, 2.2), (45, 4.5, 5.0, 2.0)):
        for y in range(int(cy - ry - 1), int(cy + ry + 2)):
            for x in range(int(cx - rx - 1), int(cx + rx + 2)):
                d = ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2
                if d < 1.0 and 0 <= x < N:
                    base = v.back.get(x, y)
                    if base:
                        a = 0.75 * (1 - d) ** 0.5 * (1.0 - 0.35 * max(0.0, (y + 0.5 - cy) / ry))
                        v.back.put(x, y, sk.C(mix(base[1], '#FFFFFF', a)))


# ---- the rabbit

# Facing left; the bottom row stands on GROUND. W white in the sun, w its soft shade, g deep
# shade underneath, i the ears' pink, k the eye, n the nose, t the tail's bright tuft.
RABBIT = {
    # crouched among the tulips, peeking out: ears up, face over the leaves
    'peek': ["....W.W....",
             "...Wi.Wi...",
             "...Wi.Wi...",
             "...WiWWi...",
             "...wWWW....",
             "..wWWWWW...",
             ".wWkWWWWWW.",
             "nWWWWWWWWWW",
             ".wwWWWWWWWW",
             "..wwWWWWWWt",
             "...gwwwwww."],
    # the same, its nose twitched up and the muzzle drawn in
    'peek2': ["....W.W....",
              "...Wi.Wi...",
              "...Wi.Wi...",
              "...WiWWi...",
              "...wWWW....",
              "..wWWWWW...",
              "nwWkWWWWWW.",
              ".WWWWWWWWWW",
              ".wwWWWWWWWW",
              "..wwWWWWWWt",
              "...gwwwwww."],
    # halfway up
    'rise': ["...W.W....",
             "..Wi.Wi...",
             "..Wi.Wi...",
             "..Wi.Wi...",
             "..WiWWi...",
             "..wWWW....",
             ".wWWWWW...",
             "wWkWWWWW..",
             "nWWWWWWW..",
             ".wwWWWWWW.",
             "...wWWWWWW",
             "...gWWWWWW",
             "..wwWWWWWt",
             "..gwwwwww."],
    # sitting up tall on its haunches, forepaws tucked to its chest
    'sit': ["...W.W....",
            "..Wi.Wi...",
            "..Wi.Wi...",
            "..Wi.Wi...",
            "..WiWWi...",
            "..wWWW....",
            ".wWWWWW...",
            "wWkWWWWW..",
            "nWWWWWWW..",
            ".wwWWWWW..",
            "..wWWWWW..",
            "..gwWWWWW.",
            "...wWWWWW.",
            "..wwWWWWWW",
            "..gwWWWWWt",
            ".ggwwwwww."],
    'sit2': ["...W.W....",
             "..Wi.Wi...",
             "..Wi.Wi...",
             "..Wi.Wi...",
             "..WiWWi...",
             "..wWWW....",
             ".wWWWWW...",
             "nWkWWWWW..",
             ".WWWWWWW..",
             ".wwWWWWW..",
             "..wWWWWW..",
             "..gwWWWWW.",
             "...wWWWWW.",
             "..wwWWWWWW",
             "..gwWWWWWt",
             ".ggwwwwww."],
    # crouched, ears laid back along its shoulders, ready to spring
    'crouch': [".....WWWi..",
               "...wWWWi...",
               "..wWWWW....",
               ".wWkWWWWWW.",
               "nWWWWWWWWWW",
               ".wwWWWWWWWW",
               "..wwWWWWWWt",
               "..ggwwwwww."],
    # in the air: stretched out, forepaws reaching down, hind feet trailing
    'hop': ["......WWWi...",
            "....wWWWi....",
            "..wWWWW......",
            ".wWkWWWWWWW..",
            "nWWWWWWWWWWWt",
            ".wwWWWWWWWWw.",
            "..ww..wwwgg..",
            "..g.......gg."],
}
RABBIT_LEGEND = {'W': hexof('sp_wool', 9.6), 'w': hexof('sp_wool', 7.6), 'g': hexof('sp_wool', 5.4),
                 'i': hexof('sp_blossom', 5.6), 'k': INK, 'n': hexof('sp_rose', 7.4), 't': WHITE}

# Each frame's pose: peek, twitch, rise, sit up, twitch, crouch, hop, land, settle back.
RABBIT_X = 28
SCHEDULE = (['peek'] * 3 + ['peek2'] * 2 + ['rise'] * 2 + ['sit'] * 3 + ['sit2'] * 2 +
            ['crouch'] * 2 + ['hop'] * 2 + ['crouch'] * 2 + ['peek'] * 2)
LIFT = {'hop': 3}
SHIFT = {'hop': -1}


def rabbit(f, k):
    pose = SCHEDULE[k]
    rows = RABBIT[pose]
    x0 = RABBIT_X + SHIFT.get(pose, 0)
    y0 = GROUND - len(rows) + 1 - LIFT.get(pose, 0)
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in RABBIT_LEGEND:
                f[(x0 + i, y0 + j)] = RABBIT_LEGEND[ch]


# ---- the butterfly

# Wing poses round the body (0, 0): O the orange tips, W white, w the hind wings' soft shade,
# b the body.
WINGS = {
    'open':  [(-2, -1, 'O'), (-1, -1, 'W'), (1, -1, 'W'), (2, -1, 'O'), (-1, 0, 'W'), (0, 0, 'b'),
              (1, 0, 'W'), (-1, 1, 'w'), (1, 1, 'w')],
    'half':  [(-1, -2, 'O'), (1, -2, 'O'), (-1, -1, 'W'), (1, -1, 'W'), (0, 0, 'b'), (-1, 0, 'w'),
              (1, 0, 'w')],
    'shut':  [(0, -2, 'O'), (0, -1, 'W'), (1, -1, 'W'), (0, 0, 'b')],
}
WING_COL = {'O': ORANGE, 'W': '#FFFCF0', 'w': '#E6E8D8', 'b': INK}
# Held states: (frames, pose). Its place changes only when its pose does, so every pixel it
# touches changes at most once in each held state.
BUTTERFLY = [(3, 'open'), (2, 'half'), (3, 'shut'), (2, 'half'), (3, 'open'), (2, 'half'), (3, 'shut'),
             (2, 'half')]


def butterfly_state(k):
    t = 0
    for i, (d, pose) in enumerate(BUTTERFLY):
        if k < t + d:
            return i, t, pose
        t += d
    raise ValueError(k)


def butterfly_path(i, art):
    """The butterfly's body centre in held state i: a slow lazy loop over the bed, a little
    more than half a pixel a step."""
    t = i / len(BUTTERFLY)
    cx, cy = (20.0, 33.6) if not art else (21.0, 30.6)
    return (cx + 2.2 * math.sin(2 * math.pi * t), cy + 0.9 * math.sin(4 * math.pi * t + 0.6))


def butterfly(f, k, art, behind):
    """Lay the butterfly over frame f at its sub-pixel place: each wing pixel covers the panel
    pixels under it by area; a pixel mostly covered takes the wing's colour, one partly
    covered the wing's colour half over what is behind."""
    i, _, pose = butterfly_state(k)
    bx, by = butterfly_path(i, art)
    acc = {}
    for (dx, dy, ch) in WINGS[pose]:
        cx, cy = bx + dx, by + dy
        for ox in (math.floor(cx), math.floor(cx) + 1):
            for oy in (math.floor(cy), math.floor(cy) + 1):
                w = max(0.0, 1 - abs(cx - ox)) * max(0.0, 1 - abs(cy - oy))
                if w > 0:
                    a = acc.setdefault((ox, oy), [0.0, {}])
                    a[0] += w
                    a[1][ch] = a[1].get(ch, 0) + w
    for q, (w, chs) in acc.items():
        ch = max(chs, key=chs.get)
        c = WING_COL[ch]
        under = f.get(q) or behind(*q)
        if w >= 0.55:
            f[q] = c
        elif w >= 0.25:
            f[q] = mix(under, c, 0.5)


# ---- the glint on the egg under the hedge

HIDDEN = (38, 34)           # the hedge egg's top-left
GLINT_AT = 9                # the frame its shine peaks


def glint(f, k, px):
    """A soft shine crossing the egg under the hedge once a loop, from its upper right to its
    lower left, each pixel brightening and fading over several frames; at its height a faint
    sparkle on the leaves beside it."""
    for (x, y), c in px.items():
        d = (x - HIDDEN[0]) * -0.8 + (y - HIDDEN[1]) * 0.6
        u = (k - GLINT_AT - 0.9 * d) / 2.2
        w = max(0.0, 1 - u * u)
        if w > 0:
            f[(x, y)] = mix(f[(x, y)], WHITE, 0.6 * w)
    s = max(0.0, 1 - ((k - GLINT_AT) / 2.6) ** 2)
    if s > 0:
        for (x, y) in ((HIDDEN[0] + 3, HIDDEN[1] - 1), (HIDDEN[0] + 4, HIDDEN[1] - 2),
                       (HIDDEN[0] + 5, HIDDEN[1] - 1), (HIDDEN[0] + 4, HIDDEN[1])):
            f[(x, y)] = mix(f[(x, y)], '#FFFBE0', 0.45 * s if (x, y) != (HIDDEN[0] + 4, HIDDEN[1] - 1) else 0)
        f[(HIDDEN[0] + 4, HIDDEN[1] - 1)] = mix(f[(HIDDEN[0] + 4, HIDDEN[1] - 1)], '#FFFBE0', 0.75 * s)


# ---- the versions

def compose_still(art):
    """The still picture, flat colours in painter's order; the sky is left to the backdrop."""
    f = {}
    lawn(f)
    if art:
        cherry_behind(f)
    hedge(f, art)
    hidden = egg(f, *HIDDEN, 'mid', 'pink', 'zig', shade=0.18)
    # the hedge's lowest leaves droop over the egg's top
    for (x, y) in ((HIDDEN[0], HIDDEN[1]), (HIDDEN[0] + 1, HIDDEN[1] - 1 + 1), (HIDDEN[0] + 2, HIDDEN[1])):
        f[(x, y)] = hexof('sp_leaf', 2.6)
    for q in [(HIDDEN[0], HIDDEN[1]), (HIDDEN[0] + 1, HIDDEN[1]), (HIDDEN[0] + 2, HIDDEN[1])]:
        hidden.pop(q, None)
    bench(f)
    tree(f, ART_TREE if art else FACE_TREE, art)
    roots(f)
    bed(f)
    flowers(f, BACK, None)
    egg(f, 19, 47, 'small', 'blue', 'dots')        # among the daffodils
    egg(f, 39, 46, 'small', 'mint', 'zig')        # among the tulips
    leaves(f)
    basket(f)
    watering_can(f)
    tuft(f, 25, 62, (23, 57, 'big', 'yellow', 'zig'), width=5)
    tuft(f, 15, 63)
    tuft(f, 59, 63, (58, 58, 'mid', 'teal', 'dots'), width=4)
    tuft(f, 33, 63, (32, 59, 'small', 'peach', 'stripe'), width=3)
    hidden = {q: f[q] for q in hidden}
    return {p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N}, hidden


def paint(v):
    n = v.n
    art = v.art
    glow_at = (56, 6, 22, '#FFF6DC')
    sk.sky(v, STOPS, glow_at=glow_at)
    if art:
        clouds(v)
        for y in range(2, 11):
            for x in range(51, 62):
                d = math.hypot(x + 0.5 - 56.5, y + 0.5 - 6.5)
                if d < 3.2:
                    v.back.put(x, y, sk.C(sk.SUN[0] if d < 2.2 else sk.SUN[1]))
    still, hidden = compose_still(art)
    nods = {ph: sk.glide(n, 1, offset=ph, speed_ms=SPEED) for ph in (0.1, 0.3, 0.55, 0.8)}
    behind = lambda x, y: (v.back.get(x, y) or (None, sk.sky_colour(STOPS, y)))[1]   # noqa: E731
    frames = []
    for k in range(n):
        f = dict(still)
        glint(f, k, hidden)
        rabbit(f, k)
        leaves(f)
        flowers(f, FRONT, {ph: g[k] for ph, g in nods.items()})
        butterfly(f, k, art, behind)
        frames.append({p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N})
    sk.press(v, frames, 'garden', role='anim')


if __name__ == '__main__':
    sk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    sk.review(SLUG, face_keys=(0, 5, 8, 15), art_keys=(0, 5, 8, 15))
    sk.crop_view(SLUG, (10, 30, 50, 56), range(0, 20, 2), 'face', scale=8, name='crop-face.png')
