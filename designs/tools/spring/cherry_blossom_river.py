"""cherry-blossom-river: Blossom River, the first design of Spring Arrives (2027-03-15).

The picture. A calm river runs away from us under two old cherry trees in full bloom, on a
soft spring morning. Their dark trunks rise from the green banks at either side and lean
in; their branches arch over the river and meet in a garland of pale pink blossom, with a
few weeping strands hanging below it. Through the arch, far off, a small stone bridge
crosses the river between banks of blossoming trees in the haze, and a stone lantern
stands on the right bank. The river is a blue-green that pales to the sky's colour toward
the bridge and takes the blossom's pink along its banks, with drifts of fallen petals
floating at its edges. A small wooden boat drifts on it: a passenger sits under a
daffodil-yellow paper parasol, and the boatman stands at the stern with his pole. The
banks are fresh green, scattered with fallen petals and a few dandelions.

The loop, 20 frames at 200 ms (4 s), calm and seamless. The boat glides a pixel downstream
and back, resting at each end, its reflection with it. Petals fall from the trees on a
slow swaying slant (spring_kit.drift_frames: sub-pixel places, soft edges), land on the
water and float away on the current. The water shimmers: short pale glints drift down the
river, each pixel lit once a loop. Nothing else moves.

The face. The clock and date sit on the soft blue morning sky (SKY_MORNING) over x 12-52,
y 4-24. The trees climb the side columns (x 0-10, 54-63) and their blossom arch crosses the
middle below row 26, so the sky above it is open; petals fall only in the side columns and
below row 28.

The art version arches the canopy right over the top of the panel, with the sky showing
through in a dome above the bridge and the morning sun glowing softly at the
upper left of the open sky; more petals fall through it.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import random  # noqa: E402

import spring_kit as sk  # noqa: E402
from spring_kit import N, mix, noise, hexof  # noqa: E402

SLUG = 'cherry-blossom-river'
FRAMES = 20
SPEED = 200
META = {"title": "Blossom River", "category": "nature",
        "description": "A small wooden boat drifts along a calm river under arching cherry trees in full "
                       "bloom, as petals fall and float on the water. #cherryblossom #spring #pixelart"}

H = 38                      # the far bank's waterline under the bridge
STOPS = sk.SKY_MORNING

# ---- colours that are this picture's own

PETAL = '#FBDCE4'           # a falling or floating petal
PETAL_EDGE = '#F2A6BE'      # its half-covered pixel, laid over what is behind
SKIN = '#E8B48E'
HAIR = '#2A1C1C'
COAT = '#2E3E66'            # the boatman's indigo jacket
COAT_LT = '#4A5E8E'
DRESS = '#3E6E9C'           # the passenger's blue
DRESS_LT = '#6A98C4'
STRAW = '#D6BC7E'
STRAW_DK = '#A88A50'
GLINT = '#EAF6F4'


def haze(c, t):
    """A colour pushed toward the sky's haze at the horizon by t (0..1): far things are paler."""
    return mix(c, sk.sky_colour(STOPS, H), t)


# ---- the river and its banks

def river_edges(y):
    """The river's left and right edges at row y (y >= H): as wide as the bridge's arch
    under it, widening evenly toward us along a gentle bend, its grassy edge a little uneven."""
    t = (y - H) / (N - 1 - H)
    cx = 32.0 - 2.4 * math.sin(t * 2.6) * t
    w = 5.5 + 21.5 * t ** 1.1
    return (cx - w + 0.6 * (noise(1, y, 3) - 0.5), cx + w + 0.6 * (noise(2, y, 4) - 0.5))


def on_river(x, y):
    if y < H:
        return False
    xl, xr = river_edges(y)
    return xl <= x + 0.5 <= xr


def water_colour(x, y):
    """The still water at (x, y): one teal family, a little lighter and greyer with distance,
    the blossom's pink soft along the banks where the trees lean over, faint horizontal
    streaks; no outline at the banks, only a slightly deeper tone close in under them."""
    t = (y - H) / (N - 1 - H)
    xl, xr = river_edges(y)
    c = hexof('sp_water', 5.6 - 2.4 * t ** 0.8)
    c = mix(c, sk.sky_colour(STOPS, 34), 0.22 * (1 - t) ** 2)
    edge = min(x + 0.5 - xl, xr - x - 0.5)
    pink = max(0.0, 1 - edge / (3.0 + 6.0 * t)) * (0.12 + 0.35 * t)
    c = mix(c, hexof('sp_blossom', 6.8), pink)
    if edge < 1.6 and t > 0.25:
        c = mix(c, hexof('sp_water', 2.4), 0.18 * (1.6 - edge) / 1.6)   # the bank's soft shade
    # long faint horizontal streaks
    if noise(x // 6, y, 5) < 0.25 and edge > 2:
        c = mix(c, hexof('sp_water', 3.2), 0.12)
    return c


def reflect(f, rows=8):
    """The far reach mirrors what stands above the waterline, row for row: the hazy blossom of
    the far banks as a pink smear, and the bridge's arch, which with its reflection makes a
    ring. Each mirrored row is smeared sideways and fades with distance from the waterline."""
    src = dict(f)
    for j in range(rows):
        y, sy = H + j, H - 1 - j
        a = 0.55 * (1 - j / rows) ** 0.8
        for x in range(N):
            if not on_river(x, y):
                continue
            cs = [src.get((xx, sy)) for xx in (x - 1, x, x + 1)]
            cs = [c for c in cs if c]
            if not cs:
                continue
            avg = mix(mix(cs[0], cs[-1], 0.5), cs[len(cs) // 2], 0.5)
            f[(x, y)] = mix(water_colour(x, y), avg, a if j % 3 != 2 else a * 0.6)


def bank(f, art):
    """The two green banks from the horizon down: pale and hazy far off, fresher and deeper
    near, in short streaks of grass, a soft reed shade along the water, fallen petals under the
    trees and a few dandelions. Grass meets the water with no lit lip."""
    for y in range(H - 1, N):
        xl, xr = river_edges(max(y, H))
        t = (y - H + 1) / (N - H)
        for x in range(N):
            if xl <= x + 0.5 <= xr and y >= H:
                continue
            d = min(abs(x + 0.5 - xl), abs(x + 0.5 - xr))
            blade = noise(x, y // 2 + (x % 3), 9) - 0.5
            step = 7.0 - 2.2 * t + 1.0 * blade
            if x > xr:
                step -= 0.7                                # the right bank is a little in shade
            if d < 1.2 and y >= H + 4:
                step -= 0.9                                # a soft line of reed shade at the water
            c = haze(hexof('sp_grass', step), max(0.0, 0.5 - t * 1.5))
            f[(x, y)] = c
    # the trees' dappled shade on the grass, falling to the lower right of each trunk
    for (sx, sy, rx, ry) in ((11, 59, 9, 4.5), (60, 55, 6, 5)):
        for y in range(int(sy - ry), N):
            for x in range(int(sx - rx), min(N, int(sx + rx) + 1)):
                if (x, y) not in f or on_river(x, y):
                    continue
                if ((x - sx) / rx) ** 2 + ((y - sy) / ry) ** 2 < 1.0 and noise(x // 2, y // 2, 66) > 0.3:
                    f[(x, y)] = mix(f[(x, y)], hexof('sp_grass', 1.6), 0.4)
    # tufts of taller grass along the near banks
    for y in range(H + 8, N):
        xl, xr = river_edges(y)
        for x in (int(xl) - 2, int(xl) - 3, int(xr) + 2, int(xr) + 3):
            if noise(x, y, 67) < 0.18 and (x, y) in f and not on_river(x, y):
                f[(x, y)] = hexof('sp_leaf', 4.2)
                if (x, y - 1) in f and not on_river(x, y - 1):
                    f[(x, y - 1)] = hexof('sp_leaf', 5.6)
    # fallen petals on the grass, thicker under the trees
    rnd = random.Random(61)
    for i in range(60):
        side = rnd.random() < 0.5
        x = int(abs(rnd.gauss(0, 7))) if side else N - 1 - int(abs(rnd.gauss(0, 7)))
        y = rnd.randint(H + 2, N - 1)
        if (x, y) in f and not on_river(x, y):
            f[(x, y)] = hexof('sp_blossom', 8.8) if rnd.random() < 0.6 else hexof('sp_blossom', 7.2)
    for (x, y) in [(13, 53), (10, 60), (52, 54), (56, 61), (18, 45), (47, 47)]:
        if (x, y) in f and not on_river(x, y) and not on_river(x, y + 1):
            f[(x, y)] = hexof('sp_daffodil', 8.4)
            f[(x, y + 1)] = hexof('sp_leaf', 3.6)


# ---- far off: hills, trees, the bridge, the lantern

def far(f):
    """The far bank in the haze: low blue-green hills, a line of blossoming trees, and a
    small stone bridge arching over the river, its ring closed by its reflection."""
    for x in range(N):
        top = 32.0 + 1.6 * math.sin(x / 6.5 + 1.0) + 1.0 * math.sin(x / 2.7)
        for y in range(int(round(top)), H):
            f[(x, y)] = haze(hexof('sp_leaf', 4.6 + 0.6 * (y - top) / 4), 0.6)
    # blossoming trees along the far banks, pale with distance
    for (cx, cy, rx, ry, s) in [(2, 33, 4.5, 2.8, 1), (10, 34, 3.8, 2.4, 2), (18, 34.5, 3.6, 2.3, 3),
                                (46, 34.5, 3.6, 2.3, 4), (54, 34, 4.0, 2.6, 5), (62, 33, 4.5, 2.8, 6),
                                (24, 35.5, 2.2, 1.6, 7), (41, 35.5, 2.2, 1.6, 8)]:
        for y in range(int(cy - ry - 1), int(cy + ry + 2)):
            for x in range(int(cx - rx - 1), int(cx + rx + 2)):
                d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
                if d < 1.0 - 0.3 * (noise(x, y, s) - 0.4) and y < H:
                    lit = 7.4 - 1.5 * (y - cy) / ry + 0.8 * (noise(x, y, s + 9) - 0.5)
                    f[(x, y)] = haze(hexof('sp_blossom', lit), 0.4)
        for y in range(int(cy + ry - 0.5), H):
            f[(int(cx), y)] = haze(hexof('sp_bark', 2.4), 0.45)
    # the stone bridge: a deck rising gently to the middle, a round arch under it
    bx, rx, ry = 32, 3.9, 2.9
    for x in range(22, 43):
        u = (x - bx) / 10.5
        deck = int(round(32.6 + 1.8 * u * u))
        f[(x, deck)] = haze(hexof('sp_stone', 9.8), 0.1)            # the parapet's lit top
        if abs(x - bx) in (3, 7) and abs(u) < 1:
            f[(x, deck - 1)] = haze(hexof('sp_stone', 8.6), 0.1)    # its posts
        for y in range(deck + 1, H):
            a = ((x + 0.5 - bx) / rx) ** 2 + ((y + 0.5 - H) / ry) ** 2
            if a < 1.0:
                # through the arch: the river's far reach, pale, in shade just under the arch
                top = ((x + 0.5 - bx) / rx) ** 2 + ((y - 0.5 - H) / ry) ** 2 >= 1.0
                f[(x, y)] = haze(hexof('sp_water', 4.2), 0.35) if top else haze(hexof('sp_water', 7.4), 0.5)
            elif a < 1.6:
                f[(x, y)] = haze(hexof('sp_stone', 5.0), 0.1)       # the arch's ring of stones
            else:
                f[(x, y)] = haze(hexof('sp_stone', 7.8 if x < bx else 6.6), 0.1)

def stone_lantern(f, x, y):
    """A small stone lantern on the bank, its base on row y: a cap, a firebox with a dark
    window, a post on a base."""
    rows = ["..C..",
            ".CCc.",
            "CCccc",
            ".sws.",
            ".sSs.",
            "..p..",
            ".bbb."]
    legend = {'C': hexof('sp_stone', 8.6), 'c': hexof('sp_stone', 6.4), 's': hexof('sp_stone', 7.0),
              'S': hexof('sp_stone', 5.6), 'w': hexof('sp_bark', 1.6), 'p': hexof('sp_stone', 5.8),
              'b': hexof('sp_stone', 5.0)}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in legend:
                f[(x - 2 + i, y - len(rows) + 1 + j)] = legend[ch]


# ---- the cherry trees

def stroke(f, pts, r0, r1, seed, mask=None):
    """A trunk or branch along a polyline, r0 thick at its start and r1 at its end: plum-brown
    bark, lit on its upper-left edge, darker underneath, a few knots."""
    seg = []
    for (a, b) in zip(pts, pts[1:]):
        L = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) * 3))
        for i in range(L):
            seg.append((a[0] + (b[0] - a[0]) * i / L, a[1] + (b[1] - a[1]) * i / L))
    seg.append(pts[-1])
    total = len(seg)
    area = {}
    for i, (cx, cy) in enumerate(seg):
        r = r0 + (r1 - r0) * i / max(1, total - 1)
        for y in range(int(cy - r - 1), int(cy + r + 2)):
            for x in range(int(cx - r - 1), int(cx + r + 2)):
                dx, dy = x + 0.5 - cx, y + 0.5 - cy
                d = math.hypot(dx, dy)
                if d <= r + 0.15:
                    s = (-dx - dy) / max(0.8, r)          # +1 on the upper-left (lit) side
                    area[(x, y)] = max(area.get((x, y), -9), s)
    for (x, y), s in area.items():
        if mask and not mask(x, y):
            continue
        step = 2.6 + 2.2 * s + (0.6 if noise(x, y // 2, seed) > 0.8 else 0)
        if noise(x, y, seed + 3) < 0.025 and s < 0.3:
            step = 1.6                                     # a knot
        f[(x, y)] = hexof('sp_bark', step)


def cloud(f, cx, cy, rx, ry, seed, mask=None, lift=0.0):
    """A cloud of blossom: a mauve hollow of shade, then many small round puffs packed into
    an ellipse over it, the upper ones first so the lower ones sit in front. Each puff is lit
    from the upper left (a pale pink, almost white crown) and has a deeper rim on its lower
    right; the cloud as a whole is paler on its upper left and deeper underneath. Between
    the puffs the shade shows, so it reads as clusters of flowers, not one flat shape."""
    rnd = random.Random(seed)
    for y in range(int(cy - ry - 1), int(cy + ry + 3)):
        for x in range(int(cx - rx - 1), int(cx + rx + 2)):
            u, v = (x + 0.5 - cx - 0.4) / (rx - 0.4), (y + 0.5 - cy - 0.6) / (ry - 0.3)
            if u * u + v * v < 0.92 and (not mask or mask(x, y)):
                f[(x, y)] = hexof('sp_blossom', 3.6 + 0.8 * (noise(x, y, seed + 5) - 0.5))
    puffs = []
    count = int(rx * ry * 0.6) + 3
    for _ in range(count):
        a, r = rnd.random() * 2 * math.pi, math.sqrt(rnd.random())
        px, py = cx + math.cos(a) * r * (rx - 1.2), cy + math.sin(a) * r * (ry - 1.0)
        puffs.append((py, px, 1.5 + rnd.random() * 1.1))
    puffs.sort()
    for (py, px, pr) in puffs:
        whole = -(0.5 * (px - cx) / rx + 0.9 * (py - cy) / ry)     # the cloud's own light
        for y in range(int(py - pr - 1), int(py + pr + 2)):
            for x in range(int(px - pr - 1), int(px + pr + 2)):
                dx, dy = x + 0.5 - px, y + 0.5 - py
                d2 = dx * dx + dy * dy
                if d2 > pr * pr:
                    continue
                if mask and not mask(x, y):
                    continue
                own = -(dx + dy) / pr                               # the puff's light
                step = 6.8 + 0.9 * own + 1.3 * whole + lift
                if d2 > (pr - 0.8) ** 2 and dx + dy > 0.3:
                    step -= 1.1                                     # its rim in shade
                if noise(x, y, seed) > 0.88:
                    step += 1.0                                     # a single bright flower
                f[(x, y)] = hexof('sp_blossom', step)


def strands(f, tops, mask=None):
    """Weeping strands hanging from the arch: (x, y, length), a line of blossom deepening
    toward its tip, which catches the light."""
    for (x, y, ln) in tops:
        for j in range(ln):
            if mask and not mask(x, y + j):
                continue
            f[(x, y + j)] = hexof('sp_blossom', 7.4 - 0.6 * j + (1.4 if j == ln - 1 else 0))


# Trees: trunks (polyline, base thickness, top thickness), branches, clouds and strands, for
# each version. The face keeps the middle above row 26 open: its arch is a garland below it.
FACE = dict(
    trunks=[([(4.5, 66), (5.5, 56), (4.0, 46), (5.5, 36), (4.0, 24), (5.0, 10), (3.0, -2)], 2.6, 1.3, 11),
            ([(59.5, 66), (58.5, 56), (60.0, 46), (58.5, 36), (59.5, 22), (58.5, 8), (61.0, -2)], 2.5, 1.3, 12)],
    branches=[([(5.0, 37), (10, 33), (17, 30.5), (24, 29), (32, 28.2)], 1.3, 0.5, 13),
              ([(59.0, 36), (54, 33), (47, 30.5), (40, 29), (32, 28.2)], 1.2, 0.5, 14),
              ([(4.5, 20), (8, 16), (9, 10)], 0.9, 0.4, 15),
              ([(59.5, 18), (56, 14), (55, 8)], 0.9, 0.4, 16)],
    clouds=[(3, 2, 7.0, 5.5, 21), (7, 10, 4.5, 3.6, 22), (2, 14, 4.5, 4.0, 40), (6, 21, 5.0, 4.0, 23),
            (9, 30.5, 5.0, 4.0, 24),
            (16, 30.5, 5.0, 3.4, 25), (24, 29.0, 5.0, 2.8, 26), (32, 28.4, 4.6, 2.4, 27),
            (40, 29.0, 5.0, 2.8, 28), (48, 30.5, 5.0, 3.4, 29), (55, 30.5, 5.0, 4.0, 30),
            (58, 20, 5.0, 4.0, 31), (62, 13, 4.5, 4.0, 41), (57, 9, 4.5, 3.6, 32), (61, 2, 7.0, 5.5, 33),
            (2, 33, 4.0, 3.0, 34), (62, 33, 4.0, 3.0, 35)],
    strands=[(14, 33, 3), (20, 32, 4), (27, 31, 2), (37, 31, 3), (44, 32, 4), (50, 33, 3)],
    boat=(20, 43),             # the boat's top-left (bow) at rest
    lantern=(48, 45),
)

ART = dict(
    trunks=[([(4.5, 66), (5.5, 56), (4.0, 46), (5.5, 36), (6.0, 24), (10.0, 13), (17.0, 5)], 2.7, 1.1, 11),
            ([(59.5, 66), (58.5, 56), (60.0, 46), (58.5, 36), (57.5, 24), (53.0, 13), (46.0, 5)], 2.6, 1.1, 12)],
    branches=[([(10, 14), (18, 9), (26, 6), (32, 5)], 1.2, 0.5, 13),
              ([(53, 14), (45, 9), (38, 6), (32, 5)], 1.1, 0.5, 14),
              ([(5.5, 30), (12, 28), (18, 27.5)], 0.9, 0.4, 15),
              ([(58.5, 30), (52, 28), (46, 27.5)], 0.9, 0.4, 16)],
    clouds=[(4, 4, 7.5, 6.0, 21), (16, 3, 7.0, 4.5, 22), (28, 2, 7.0, 3.8, 23), (40, 2, 7.0, 3.8, 24),
            (51, 3, 7.0, 4.5, 25), (60, 4, 7.5, 6.0, 26), (3, 15, 5.5, 5.0, 27), (61, 15, 5.5, 5.0, 28),
            (10, 11, 4.5, 3.2, 29), (54, 11, 4.5, 3.2, 30), (22, 7.5, 4.0, 2.4, 31), (42, 7.5, 4.0, 2.4, 32),
            (32, 6.5, 3.5, 2.0, 33), (4, 25, 5.0, 4.0, 34), (60, 25, 5.0, 4.0, 35), (14, 28, 4.2, 2.4, 36),
            (50, 28, 4.2, 2.4, 37), (2, 33, 4.0, 3.0, 38), (62, 33, 4.0, 3.0, 39)],
    strands=[(18, 10, 4), (25, 9, 5), (31, 9, 3), (38, 9, 5), (45, 10, 4), (13, 14, 3), (51, 14, 3),
             (19, 30, 3), (45, 30, 3)],
    boat=(20, 43),
    lantern=(48, 45),
)


def face_mask(x, y):
    """On the face the trees keep to the side columns above row 26."""
    return y >= 26 or x <= 10 or x >= 54


def trees(f, L, art):
    mask = None if art else face_mask
    for pts, r0, r1, seed in L['trunks']:
        stroke(f, pts, r0, r1, seed, mask)
    for pts, r0, r1, seed in L['branches']:
        stroke(f, pts, r0, r1, seed, mask)
    for (cx, cy, rx, ry, seed) in L['clouds']:
        cloud(f, cx, cy, rx, ry, seed, mask)
    strands(f, L['strands'], mask)


# ---- the boat

# Bow on the left. y/Y parasol shade/lit, | its stick, h/H straw hat, s skin, e hair, b/B the
# passenger's blue, c/C the boatman's indigo, R/r the gunwale lit/shade, w the hull's side,
# v its plank line, d its shadowed bottom.
BOAT = ["......yYYYy.........",
        ".....yYYYYYy....hHh.",
        ".......es|.......s..",
        "......bBB|......cC..",
        "......bBBB......cc..",
        "R..................R",
        "RRrrrrrrrrrrrrrrrrRR",
        ".wwwwwwwwwwwwwwwwww.",
        "..vvvvvvvvvvvvvvvv..",
        "...dddddddddddddd..."]
BOAT_LEGEND = {'y': hexof('sp_daffodil', 6.0), 'Y': hexof('sp_daffodil', 8.6), '|': hexof('sp_wood', 2.6),
               'h': STRAW_DK, 'H': STRAW, 's': SKIN, 'e': HAIR, 'b': DRESS, 'B': DRESS_LT, 'c': COAT,
               'C': COAT_LT, 'R': hexof('sp_wood', 8.8), 'r': hexof('sp_wood', 7.6), 'w': hexof('sp_wood', 6.0),
               'v': hexof('sp_wood', 4.8), 'd': hexof('sp_wood', 3.2)}
BOAT_W = len(BOAT[0])


def boat(f, x0, y0):
    """The boat with its two figures and the boatman's pole, top-left at (x0, y0), and its
    marks on the water: a short dark waterline, a faint wake off the bow, and a darker,
    broken reflection under the hull with the parasol's yellow faint in it. They are laid
    over the still water, so the ripples' glints do not show through them."""
    # the pole: held at the boatman's shoulder, slanting back past the stern into the water
    for (x, y) in sk.line(x0 + 14, y0 - 3, x0 + 22, y0 + 11):
        if y >= y0 + 10:
            if on_river(x, y):
                f[(x, y)] = mix(f[(x, y)], hexof('sp_wood', 2.6), 0.45)
            continue
        f[(x, y)] = hexof('sp_wood', 5.0)
    for j, row in enumerate(BOAT):
        for i, ch in enumerate(row):
            if ch in BOAT_LEGEND:
                f[(x0 + i, y0 + j)] = BOAT_LEGEND[ch]
    # the hull sits in the water: a short dark waterline along it, a faint wake off the bow
    for i in range(2, BOAT_W - 2):
        x, y = x0 + i, y0 + 10
        if (x, y) in f and on_river(x, y):
            f[(x, y)] = mix(water_colour(x, y), hexof('sp_water', 0.6), 0.6)
    for (i, j) in ((1, 9), (0, 10), (-1, 10), (-2, 11), (-3, 11)):
        x, y = x0 + i, y0 + j
        if (x, y) in f and on_river(x, y):
            f[(x, y)] = mix(water_colour(x, y), GLINT, 0.35)
    # reflection under the hull
    for j in range(1, 4):
        for i in range(2 + j, BOAT_W - 2 - j):
            x, y = x0 + i, y0 + 10 + j
            if (x, y) in f and on_river(x, y) and (i + 2 * j) % 5 != 0:
                f[(x, y)] = mix(water_colour(x, y), hexof('sp_wood', 2.0), 0.5 - 0.12 * j)
    for i in range(7, 11):
        x, y = x0 + i, y0 + 13
        if (x, y) in f and on_river(x, y):
            f[(x, y)] = mix(water_colour(x, y), hexof('sp_daffodil', 7.0), 0.3)


def boat_box(x0, y0):
    """Where the boat, its pole and its reflection are, grown by two pixels: petals keep out."""
    return (x0 - 5, y0 - 5, x0 + 25, y0 + 15)


# ---- the petals

def petals(art):
    """Petals: (start frame, x, y, legs). Falling legs are 0.45 px a frame down with a slight
    drift; once on the water a petal floats 0.15 px a frame down-river and away from the
    middle, then sinks (fades) in place."""
    fall = lambda fr, dx=0.08: (fr, dx, 0.45)                  # noqa: E731
    out = [
        # the side columns: from the trees down to the banks (they fade on the grass)
        (0, 2.5, 8.0, [fall(26, 0.06)]),
        (10, 7.5, 14.0, [fall(26, -0.06)]),
        (5, 61.0, 9.0, [fall(26, -0.06)]),
        (15, 56.5, 16.0, [fall(24, 0.05)]),
        # from the arch down onto the water, then floating away
        (2, 15.0, 31.0, [fall(16, 0.05), (20, -0.08, 0.15)]),
        (12, 26.0, 31.0, [fall(14, 0.0), (22, -0.04, 0.16)]),
        (7, 40.0, 31.0, [fall(16, -0.02), (22, 0.06, 0.15)]),
        (17, 49.0, 32.0, [fall(14, -0.05), (20, 0.1, 0.16)]),
        # petals already on the water, floating near the banks
        (4, 18.5, 54.0, [(26, -0.1, 0.14)]),
        (14, 47.0, 54.0, [(26, 0.1, 0.14)]),
        (9, 33.0, 38.0, [(28, 0.0, 0.17)]),
    ]
    if art:
        out += [
            # through the open sky under the canopy
            (3, 24.0, 10.0, [fall(36, 0.05), (10, 0.0, 0.15)]),
            (13, 39.0, 10.0, [fall(36, -0.05), (10, 0.0, 0.15)]),
            (8, 31.0, 8.0, [fall(22, 0.06)]),
            (18, 12.0, 16.0, [fall(26, 0.06)]),
            (0, 52.0, 16.0, [fall(26, -0.04)]),
        ]
    return [sk.particle_path(s, x, y, legs, PETAL, PETAL_EDGE, size=(1.7, 1.0), fade=2, sway=(0.35, 12))
            for (s, x, y, legs) in out]


# ---- the versions

def compose_still(L, art):
    """The still picture, flat colours in painter's order: sky (left to the backdrop), far
    bank and bridge, water, banks, the lantern, the trees."""
    f = {}
    for y in range(H, N):
        for x in range(N):
            if on_river(x, y):
                f[(x, y)] = water_colour(x, y)
    far(f)
    reflect(f)
    # drifts of fallen petals floating at the river's edges, in little clusters
    rnd = random.Random(71)
    for i in range(10):
        y = rnd.randint(H + 5, N - 2)
        xl, xr = river_edges(y)
        left = i % 2 == 0
        x = int(xl + 1.5 + rnd.random() * 2) if left else int(xr - 1.5 - rnd.random() * 2)
        for (dx, dy, full) in ((0, 0, True), (1, 0, False), (-1, 1, False), (1, 1, True)):
            q = (x + dx, y + dy)
            if on_river(*q) and rnd.random() < 0.8:
                f[q] = PETAL if full else mix(f[q], PETAL_EDGE, 0.6)
    bank(f, art)
    stone_lantern(f, *L['lantern'])
    trees(f, L, art)
    return {p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N}


def paint(v):
    L = ART if v.art else FACE
    n = v.n
    glow_at = (20, 15, 20, '#FFF8E4') if v.art else None
    sk.sky(v, STOPS, glow_at=glow_at)
    still = compose_still(L, v.art)
    water = [(y, int(math.ceil(river_edges(y)[0])), int(river_edges(y)[1])) for y in range(H + 2, N)]
    bx0, by0 = L['boat']
    glide = sk.glide(n, 1, speed_ms=SPEED)
    box = boat_box(bx0, by0)
    in_box = lambda x, y: box[0] <= x <= box[2] + 1 and box[1] <= y <= box[3]   # noqa: E731
    ripples = sk.ripple_rows(n, water, water_colour, lambda x, y: mix(water_colour(x, y), GLINT, 0.8),
                             period=lambda y: 3.0 + 0.16 * (y - H), seed=5, density=0.35,
                             keep=lambda x, y: on_river(x, y) and still.get((x, y)) == water_colour(x, y))

    def keep(x, y):
        if in_box(x, y):
            return False
        if not v.art and sk.near_calm(x, y):
            return False
        return True

    pf, lit = sk.drift_frames(petals(v.art), n, keep)
    bad = sk.spacing_problems(lit, n)
    if bad:
        raise ValueError(f"{'art' if v.art else 'face'}: petals break the spacing rule: {bad[:6]}")
    frames = []
    for k in range(n):
        f = dict(still)
        f.update(ripples[k])
        boat(f, bx0 + glide[k], by0)
        f = sk.lay(f, pf[k], behind=lambda x, y: v.back.get(x, y)[1])
        frames.append(f)
    sk.press(v, frames, 'river', role='anim')


if __name__ == '__main__':
    sk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    sk.review(SLUG, face_keys=(0, 5, 10, 15), art_keys=(0, 5, 10, 15))
    sk.crop_view(SLUG, (0, 26, 63, 63), range(0, 10, 2), 'face', scale=6, name='crop-face.png')
    sk.crop_view(SLUG, (0, 0, 63, 63), range(0, 10, 2), 'art', scale=6, name='crop-art.png')
