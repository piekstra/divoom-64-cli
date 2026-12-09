"""@hearth-christmas: the Hearth room decked for Christmas. The room and its
firelight are hearth_kit's; this adds a garland of lights along the mantel,
two stockings, red candles and a poinsettia, a small lit tree with presents in
the corner, lights along the beam and snow falling past the window, and, in
the art version, a wreath over the mantel."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hearth_kit as hk  # noqa: E402
from hearth_kit import M, C, FRAMES, MANTEL  # noqa: E402

SLUG = 'hearth-christmas'
TEXT = ('#FFE6C2', '#E89A7A')
META = {"title": "Christmas Hearth", "category": "holiday",
        "description": "Stockings hung by a crackling fire, a little tree aglow in the corner and snow "
                       "falling past the window, while the cat sleeps on the rug. "
                       "#christmas #fireplace #cozy #pixelart"}

BULBS = [  # dim, mid, bright
    ('#6A1A1A', '#C8302A', '#FF6A50'),
    ('#6A4A10', '#D89A20', '#FFE070'),
    ('#183A5A', '#3A7AC8', '#8AC8FF'),
    ('#1A4A22', '#3AA04A', '#8AE880'),
    ('#6A5A40', '#D8C8A0', '#FFF6DA'),
]


def twinkle(spots, seed=1, cycles=(1, 2)):
    """Bulbs that brighten and dim, each at its own phase: spots are (x, y, colour index)."""
    rnd = random.Random(seed)
    phases = [(rnd.random(), cycles[i % len(cycles)]) for i in range(len(spots))]
    out = []
    for k in range(FRAMES):
        d = {}
        for (x, y, ci), (ph, cyc) in zip(spots, phases):
            v = 0.5 + 0.5 * math.cos(2 * math.pi * (cyc * k / FRAMES + ph))
            d[(x, y)] = BULBS[ci % len(BULBS)][2 if v > 0.66 else 1 if v > 0.25 else 0]
        out.append(d)
    return out


# ---- the window: snow on a hill, a cottage lit within

SKY = ['#161C3C', '#1A2244', '#1F284C', '#252F54', '#2C365C', '#333E64', '#3A466A']


def snowy_view(pl, glass):
    ys = [y for (_, y) in glass]
    y0, y1 = min(ys), max(ys)
    for (x, y) in glass:
        pl.put(x, y, C(SKY[min(len(SKY) - 1, (y - y0) * len(SKY) // (y1 - y0 + 1))]))
    ground = set()
    for x in range(2, 11):
        top = 24 + (1 if x < 4 else 0) - (1 if 6 < x < 10 else 0)
        for y in range(top, y1 + 1):
            if (x, y) in glass:
                pl.put(x, y, C('#DCE4F4' if y == top else '#A4B0CE' if y < top + 2 else '#8290B4'))
                ground.add((x, y))
    # a snowy pine on the left, a cottage with a lit window on the right
    for (x, y, c) in ((3, 19, '#E8EEF8'), (3, 20, '#16302A'), (2, 21, '#E8EEF8'), (3, 21, '#16302A'),
                      (4, 21, '#16302A'), (2, 22, '#16302A'), (3, 22, '#E8EEF8'), (4, 22, '#16302A'),
                      (3, 23, '#2A1E18')):
        pl.put(x, y, C(c))
    for (x, y, c) in ((8, 20, '#E8EEF8'), (9, 20, '#E8EEF8'), (10, 20, '#E8EEF8'), (9, 19, '#E8EEF8'),
                      (8, 21, '#3A2C34'), (9, 21, '#FFC870'), (10, 21, '#3A2C34'),
                      (8, 22, '#3A2C34'), (9, 22, '#3A2C34'), (10, 22, '#3A2C34')):
        pl.put(x, y, C(c))
    return {p for p in glass if pl.get(*p) and pl.get(*p)[1] not in SKY}


def window_snow(glass, solid, flakes=9, seed=4):
    """Flakes falling a pixel a frame through the panes, hidden by the bars and the hill;
    each path is 16 rows long, so the loop closes."""
    rnd = random.Random(seed)
    sky = set(glass) - set(solid)
    ys = [y for (_, y) in glass]
    y0, y1 = min(ys), max(ys)
    cols = [x for x in range(2, 11) if any((x, y) in glass for y in ys)]
    paths = []
    for i in range(flakes):
        x = cols[(i * 5) % len(cols)]
        top = y0 - 6 + rnd.randint(0, y1 - y0)
        paths.append((x, top, rnd.randrange(FRAMES), rnd.random(), i % 3 == 0))
    out = []
    for k in range(FRAMES):
        d = {}
        for (x, top, ph, sp, big) in paths:
            t = (k + ph) % FRAMES
            y = top + t
            xx = x + (1 if math.sin(2 * math.pi * (t / FRAMES * 2 + sp)) > 0.6 else 0)
            if (xx, y) in sky and not any((xx + dx, y + dy) in d for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                d[(xx, y)] = '#F4F8FF' if big else '#B8C6E0'
        out.append(d)
    return out


# ---- the tree in the corner, its presents

TREE_X, TREE_TOP, TREE_BASE = 6, 33, 48


def tree(pl):
    """A small spruce in a brass pot: three tiers, lit from the fire on its right."""
    tiers = [(TREE_TOP, 38, 0.4, 3.0), (37, 43, 1.6, 4.6), (42, TREE_BASE, 2.4, 6.2)]
    pts = {}
    for (ya, yb, w0, w1) in tiers:
        for y in range(ya, yb + 1):
            t = (y - ya) / max(1, yb - ya)
            hw = w0 + (w1 - w0) * t
            for x in range(int(round(TREE_X - hw)), int(round(TREE_X + hw)) + 1):
                pts[(x, y)] = y == yb
    for (x, y), lower in pts.items():
        if x < 0:
            continue
        side = (x - TREE_X) / 6.0
        tone = 2.2 + 0.8 * side + (0.6 if hk.noise(x, y, 4) > 0.6 else 0) - (0.8 if lower else 0)
        pl.put(x, y, M('pine', tone, 0.6 + 0.3 * max(0, side), 'obj'))
    # baubles
    for (x, y, r) in ((5, 36, 'red'), (8, 40, 'brass'), (3, 41, 'slate'), (7, 45, 'red'), (2, 46, 'brass'),
                      (10, 46, 'slate')):
        pl.put(x, y, M(r, 3.6, 0.9, 'obj'))
    # trunk and pot
    pl.put(TREE_X, TREE_BASE + 1, M('oak', 1.4, 0.6, 'obj'))
    for y in range(TREE_BASE + 2, TREE_BASE + 5):
        w = 3 if y < TREE_BASE + 4 else 2
        for x in range(TREE_X - w, TREE_X + w + 1):
            pl.put(x, y, M('brass', 2.8 if y == TREE_BASE + 2 else 2.0, 0.7 + 0.1 * (x - TREE_X), 'obj'))
    glow = (TREE_X, 40, 9, 0.22, 1)       # the tree lights warm the wall around it
    if glow not in hk.LAMPS:
        hk.LAMPS.append(glow)


TREE_LIGHTS = [(6, 35, 4), (4, 37, 0), (7, 38, 1), (5, 40, 2), (9, 41, 4), (2, 43, 1), (6, 43, 3), (10, 44, 0),
               (4, 46, 4), (8, 47, 1), (1, 47, 2), (11, 47, 3)]


def tree_star():
    out = []
    for k in range(FRAMES):
        v = 0.5 + 0.5 * math.cos(2 * math.pi * k / FRAMES)
        c = '#FFF4B0' if v > 0.5 else '#FFD860'
        e = '#E0A830' if v > 0.5 else '#A87820'
        out.append({(TREE_X, TREE_TOP - 2): c, (TREE_X - 1, TREE_TOP - 1): e, (TREE_X + 1, TREE_TOP - 1): e,
                    (TREE_X, TREE_TOP - 1): c, (TREE_X, TREE_TOP - 3): e})
    return out


def presents(pl):
    """Two parcels at the foot of the tree."""
    box = [
        "rrGrr",
        "rrGrr",
        "GGGGG",
        "rrGrr",
    ]
    pl.blit(box, 0, 49, {'r': M('red', 2.8, 0.7, 'obj'), 'G': M('brass', 3.6, 0.8, 'obj')})
    pl.put(1, 48, M('brass', 3.8, 0.8, 'obj'))
    pl.put(3, 48, M('brass', 3.8, 0.8, 'obj'))
    small = [
        "gRgg",
        "RRRR",
        "gRgg",
    ]
    pl.blit(small, 9, 50, {'g': M('pine', 3.6, 0.9, 'obj'), 'R': M('red', 3.8, 0.9, 'obj')})
    for x in range(0, 13):
        pl.shade(x, 53, 0.55)


# ---- the mantel: garland, stockings, candles, a poinsettia

HOOKS = [12, 22, 32, 42, 52]


def garland_y(x):
    for a, b in zip(HOOKS, HOOKS[1:]):
        if a <= x <= b:
            return MANTEL[2] + 1 + 2.4 * math.sin(math.pi * (x - a) / (b - a))
    return MANTEL[2] + 1


def garland(pl):
    spots = []
    for x in range(MANTEL[0], MANTEL[1] + 1):
        y = int(round(garland_y(x)))
        for dy in (-1, 0):
            tone = 2.4 + (0.9 if hk.noise(x, y + dy, 8) > 0.55 else 0) - (0.7 if dy == 0 else 0)
            pl.put(x, y + dy, M('pine', tone, 0.8, 'obj'))
        if hk.noise(x, 2, 9) > 0.72:
            pl.put(x, y + 1, M('pine', 1.8, 0.7, 'obj'))
        if (x - MANTEL[0]) % 4 == 2:
            spots.append((x, y, (x // 4) % len(BULBS)))
    for x in HOOKS[1:-1]:
        pl.put(x, MANTEL[2] + 1, M('red', 3.4, 0.9, 'obj'))
        pl.put(x + 1, MANTEL[2] + 1, M('red', 2.6, 0.9, 'obj'))
    return spots


STOCKING = [
    "WWWWW",
    "wwwww",
    ".RRR.",
    ".SSS.",
    ".RRR.",
    ".RRRR",
    ".RRRRR",
    "..RRRR",
]


def stocking(pl, x, y, body, stripe, flip=False):
    """A knit stocking with a white cuff; flip turns its toe to the left."""
    rows = [r.ljust(6, '.')[::-1] for r in STOCKING] if flip else STOCKING
    leg = {'W': M('snow', 3.0, 0.7, 'obj'), 'w': M('snow', 2.0, 0.6, 'obj'),
           'R': M(body, 2.6, 0.8, 'obj'), 'S': M(stripe, 3.4, 0.8, 'obj')}
    pl.blit(rows, x - (1 if flip else 0), y, leg)


def poinsettia(pl):
    for y in (29, 30):
        for x in range(44, 48):
            pl.put(x, y, M('brass', 3.0 if x < 46 else 2.2, 0.8, 'obj'))
    for x in range(43, 49):
        pl.put(x, 28, M('brass', 3.6, 0.8, 'obj'))
    for (x, y) in ((43, 27), (48, 27), (44, 25), (47, 25)):
        pl.put(x, y, M('pine', 3.0, 0.8, 'obj'))
    for (x, y) in ((44, 26), (45, 25), (46, 26), (47, 26), (45, 27), (46, 27), (44, 27), (47, 27), (46, 25)):
        pl.put(x, y, M('red', 3.6 if (x + y) % 2 else 2.8, 0.9, 'obj'))
    pl.put(45, 26, M('mustard', 4.0, 0.9, 'obj'))


# ---- the beam and the wreath

def beam_lights():
    return [(x, 3, i % len(BULBS)) for i, x in enumerate(range(3, 62, 6))]


def wreath(pl):
    """A wreath over the mantel (art version): needles, berries, a red bow."""
    cx, cy = 32, 14.5
    spots = []
    for y in range(5, 25):
        for x in range(22, 43):
            d = math.hypot(x - cx, (y - cy) * 1.05)
            if 3.6 <= d <= 7.6:
                a = math.atan2(y - cy, x - cx)
                lit = 0.5 + 0.5 * math.sin(a)      # the lower half faces the fire
                tone = 2.0 + 1.2 * lit + (0.8 if hk.noise(x, y, 12) > 0.6 else 0) - (0.7 if d > 7 or d < 4.2 else 0)
                pl.put(x, y, M('pine', tone, 0.8, 'obj'))
    for (x, y) in ((26, 10), (27, 10), (37, 9), (38, 10), (25, 16), (39, 17), (28, 20), (36, 20), (32, 7)):
        pl.put(x, y, M('red', 4.2, 0.9, 'obj'))
    bow = [
        "RR...RR",
        "RRRkRRR",
        ".RRkRR.",
        "..R.R..",
        ".R...R.",
    ]
    pl.blit(bow, 29, 19, {'R': M('red', 3.4, 0.9, 'obj'), 'k': M('red', 1.8, 0.8, 'obj')})
    for y in range(3, 7):
        pl.put(32, y, M('red', 2.4, 0.6, 'obj'))
    for i in range(10):
        a = 2 * math.pi * (i + 0.5) / 10 - math.pi / 2
        x, y = int(round(cx + 5.6 * math.cos(a))), int(round(cy + 5.4 * math.sin(a)))
        if not (28 <= x <= 36 and y >= 19):
            spots.append((x, y, i % len(BULBS)))
    return spots


def decorate(v, pl, glass, art):
    solid = snowy_view(pl, glass)
    tree(pl)
    presents(pl)
    flames = [hk.candle(pl, 14, 27, ramp='red'), hk.candle(pl, 18, 28, ramp='red')]
    poinsettia(pl)
    lights = garland(pl)
    stocking(pl, 16, 35, 'pine', 'snow')
    stocking(pl, 43, 35, 'red', 'snow', flip=True)
    for x in range(1, 63):
        pl.put(x, 2, M('pine', 0.6, 0.3))
    v.anim('snow', window_snow(glass, solid))
    v.anim('candles', hk.candle_flames(flames))
    v.anim('tree lights', twinkle(TREE_LIGHTS, seed=3))
    v.anim('star', tree_star())
    v.anim('garland', twinkle(lights, seed=7))
    v.anim('beam lights', twinkle(beam_lights(), seed=11))
    if art:
        v.anim('wreath lights', twinkle(wreath(pl), seed=5))


def rooms():
    """The face and the art version, to look at without writing them."""
    return hk.rooms(decorate) + (TEXT,)


if __name__ == '__main__':
    hk.build(SLUG, decorate, TEXT, META)
