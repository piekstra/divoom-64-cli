"""holi-colours: Holi, the eighth design of Spring Arrives (2027-03-22).

The picture. A sunny courtyard at midday on Holi. Its back wall is warm sandstone, with a
scalloped parapet along the top and two pointed arched doorways in shade; a garland of
marigolds hangs across it in two swags. On the left a palash tree (flame of the forest),
bare-branched and covered in orange-red flowers, leans over the wall; on the right a
sandstone house rises with a small domed pavilion on its roof and a jharokha balcony,
where someone leans out. The paving is dusted pink, yellow, green and violet. Four small
figures in white, already splashed with colour, play at a distance: one throws pink
gulal, a child throws yellow, one throws green while a friend sprays her with water from a
brass pichkari, and the one on the balcony sprinkles violet down the wall.

The loop, 20 frames at 200 ms (4 s), seamless. Each thrower winds up and throws, holding
each pose three frames, and the powder leaves the hand as a small bright puff that billows
up and out along the throw, a plume of lumpy puffs growing bigger and paler as they go; then
the cloud settles over its thrower and whoever is near and thins away, its speckled edge
first and its core last. The four throws start five frames apart. Every pixel of a bloom
brightens once and fades once (bloom() forces each pixel's level to rise and fall once),
and where two clouds would light one pixel too close in time only the stronger keeps it
(separate()), so the powder never flickers. The pichkari's jet is a pale
arc of water with bright droplets running along it, spaced so a pixel is relit only
every ten frames. Nothing else moves.

The face. The clock and date sit on the midday sky (SKY_MIDDAY) over x 12-52, y 4-24.
The tree fills the left column and the house the right; the parapet and garland start at
row 27. Each cloud stays within about 12 px of its thrower, below row 28 in the middle and in
the side columns only.

The art version has the same courtyard with the sky open over it: the palash spreads
its flowers across the top left, the house's pavilion stands taller, the sun glows in the
upper left, and the powder clouds billow up high into the sky.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spring_kit as sk  # noqa: E402
from spring_kit import N, mix, noise, hexof  # noqa: E402

SLUG = 'holi-colours'
FRAMES = 20
SPEED = 200
META = {"title": "Holi", "category": "holiday",
        "description": "Clouds of pink, yellow, green and violet powder burst over a sunny sandstone courtyard "
                       "as friends play Holi under a marigold garland. #holi #spring #pixelart"}

STOPS = sk.SKY_MIDDAY
WALL_TOP = 29        # the parapet's top row on the face
GROUND = 47          # the first row of paving

# ---- this picture's own materials

sk.register_ramps({
    # warm Rajasthani sandstone: walls, the house, the paving
    'sp_holi_sandstone': sk.make_ramp(['#3A2226', '#7A4636', '#BC7A56', '#E4AA7C', '#FCDCB4']),
    # marigolds, the garland
    'sp_holi_marigold': sk.make_ramp(['#4A1A08', '#A43E0C', '#EE7A14', '#FFAA2C', '#FFE28A']),
    # palash flowers: flame orange-red
    'sp_holi_palash': sk.make_ramp(['#3E0C0E', '#8A1E14', '#D6401C', '#FF7430', '#FFC07A']),
})

# The powders: (light, core) per colour. A cloud's pixel is a mix of the two, paler on the
# upper left where the sun catches it.
POWDER = {
    'pink':   ('#FFC2DE', '#EE3E92'),
    'yellow': ('#FFF4A8', '#FFC414'),
    'green':  ('#C8F4A8', '#36B85A'),
    'violet': ('#E0CCFF', '#8656DC'),
}
SKINS = ['#9A5C3A', '#B87650', '#7A4A30', '#C48A60', '#A46A44']
HAIR = '#1E1418'
CLOTH = '#FAF6EE'           # white cotton in the sun
CLOTH_SH = '#C8C4D4'        # in shade, a cool lilac grey
BRASS = '#E0A848'
BRASS_DK = '#9A6A24'
WATER_ARC = '#C4F0FF'
DROP = '#FFFFFF'
DROP_EDGE = '#BCE8FF'


def stone(step):
    return hexof('sp_holi_sandstone', step)


# ---- the courtyard

def arch_half(y, top, spring, half):
    """The half-width of a pointed (Mughal) arch at row y: `half` below the spring line,
    narrowing to a point at `top`."""
    if y >= spring:
        return half
    t = (spring - y) / max(1, spring - top)
    return half * math.sqrt(max(0.0, 1 - t ** 1.6))


def wall(f, art):
    """The back wall: a scalloped parapet, a cornice, faint courses, two pointed doorways in
    shade with lit sandstone frames and a carved medallion over each."""
    top = WALL_TOP
    for y in range(top, GROUND):
        for x in range(N):
            step = 6.6 - 0.04 * (y - top) + 0.6 * (noise(x // 2, y, 31) - 0.5)
            if (y - top) % 4 == 3:
                step -= 0.6                                  # a course line
            if (y - top) % 4 == 3 or (x + 3 * ((y - top) // 4)) % 7 != 0:
                pass
            else:
                step -= 0.35                                 # a joint between blocks
            f[(x, y)] = stone(step)
    # the parapet: rounded merlons on top of a lit coping
    for x in range(N):
        f[(x, top)] = stone(8.8)
        f[(x, top + 1)] = stone(5.2)                          # the cornice's shadow under it
        m = x % 5
        if m in (1, 2, 3):
            f[(x, top - 1)] = stone(8.2 if m != 3 else 7.0)
        if m == 2:
            f[(x, top - 2)] = stone(8.6)
    # two pointed doorways
    for cx in (21.5, 42.5):
        dtop, spring, half = 35, 39, 3.6
        for y in range(dtop - 1, GROUND):
            hw = arch_half(y, dtop, spring, half)
            for x in range(int(cx - half - 2), int(cx + half + 3)):
                d = abs(x + 0.5 - cx)
                if d <= hw - 0.2 and y >= dtop:
                    depth = (y - dtop) / (GROUND - dtop)
                    c = stone(1.6 + 0.9 * depth)
                    if x + 0.5 < cx - hw + 1.6:
                        c = stone(1.2 + 0.6 * depth)          # the reveal's deeper shade
                    f[(x, y)] = c
                elif d <= hw + 1.1 and y >= dtop - 1:
                    f[(x, y)] = stone(8.4 if x + 0.5 < cx else 7.4)   # the frame, lit on its left
        # the step at the threshold
        for x in range(int(cx - half - 1), int(cx + half + 2)):
            f[(x, GROUND - 1)] = stone(7.8)
        # a carved round medallion above
        mx, my = int(cx), dtop - 3
        for (dx, dy, s) in ((0, 0, 4.4), (-1, 0, 7.8), (1, 0, 5.6), (0, -1, 8.4), (0, 1, 5.0)):
            f[(mx + dx, my + dy)] = stone(s)
    # a small niche between the doorways with a brass pot of flowers
    nx = 32
    for y in range(38, 43):
        for x in range(nx - 1, nx + 2):
            f[(x, y)] = stone(3.0)
    f[(nx - 1, 38)] = stone(6.0)
    f[(nx + 1, 38)] = stone(6.0)
    f[(nx, 37)] = stone(7.6)
    f[(nx - 1, 42)] = BRASS
    f[(nx, 42)] = BRASS
    f[(nx + 1, 42)] = BRASS_DK
    f[(nx, 41)] = hexof('sp_holi_marigold', 7.0)
    f[(nx - 1, 40)] = hexof('sp_holi_marigold', 8.4)
    f[(nx + 1, 40)] = hexof('sp_rose', 6.6)


def ground(f):
    """The paving: large pale sandstone flags in perspective, a soft shade under the wall, and
    the day's powder dusted over it in soft patches of every colour."""
    vx, vy = 32, 18
    for y in range(GROUND, N):
        t = (y - GROUND) / (N - GROUND)
        for x in range(N):
            step = 7.6 + 0.8 * t + 0.5 * (noise(x // 2, y, 41) - 0.5)
            if y < GROUND + 2:
                step -= 1.0 - 0.5 * (y - GROUND)             # the wall's foot in shade
            f[(x, y)] = stone(step)
    # joints: rows spaced wider toward us, and lines running to the vanishing point
    for y in (49, 52, 56, 61):
        for x in range(N):
            f[(x, y)] = mix(f[(x, y)], stone(4.6), 0.35)
    for x0 in range(-40, 110, 12):
        for y in range(GROUND, N):
            x = int(round(vx + (x0 - vx) * (y - vy) / (N - vy)))
            if 0 <= x < N:
                f[(x, y)] = mix(f[(x, y)], stone(4.6), 0.3)
    # powder dust: soft patches
    rnd = random.Random(7)
    patches = [(10, 54, 7, 'pink'), (6, 60, 5, 'violet'), (24, 61, 6, 'yellow'), (34, 54, 5, 'green'),
               (47, 61, 6, 'pink'), (57, 55, 6, 'yellow'), (42, 50, 4, 'violet'), (19, 50, 4, 'green'),
               (60, 49, 3, 'violet'), (30, 49, 3, 'pink')]
    for (cx, cy, r, col) in patches:
        light, core = POWDER[col]
        for y in range(cy - r, cy + r + 1):
            for x in range(cx - r - 2, cx + r + 3):
                if (x, y) not in f or y < GROUND + 1:
                    continue
                d = math.hypot((x - cx) / 1.6, y - cy) / r
                a = (1 - d) * (0.55 + 0.6 * (noise(x, y, cx + cy) - 0.5))
                if a > 0.12:
                    f[(x, y)] = mix(f[(x, y)], mix(core, light, 0.35), min(0.6, a))
    # a few brighter flecks
    for _ in range(12):
        x, y = rnd.randint(0, N - 1), rnd.randint(GROUND + 2, N - 1)
        col = rnd.choice(list(POWDER))
        f[(x, y)] = mix(f[(x, y)], POWDER[col][1], 0.55)


def garland(f, anchors, sag):
    """A marigold garland in swags between anchors: beads of orange and gold, a leaf here and
    there, lit on top. Each swag hangs as a curve `sag` rows deep."""
    for (x0, y0), (x1, y1) in zip(anchors, anchors[1:]):
        steps = int(abs(x1 - x0) * 3)
        pts = set()
        for i in range(steps + 1):
            u = i / steps
            x = x0 + (x1 - x0) * u
            y = y0 + (y1 - y0) * u + sag * 4 * u * (1 - u)
            pts.add((int(round(x)), int(round(y))))
        for (x, y) in sorted(pts):
            tone = 'or' if (x // 2) % 2 == 0 else 'gold'
            if noise(x, y, 51) > 0.86:
                f[(x, y)] = hexof('sp_leaf', 5.0)
                continue
            f[(x, y)] = hexof('sp_holi_marigold', 6.4 if tone == 'or' else 8.0)
            if (x, y - 1) not in pts:
                f[(x, y - 1)] = mix(f.get((x, y - 1), stone(6.6)), hexof('sp_holi_marigold', 8.8), 0.55)
            if (x, y + 1) not in pts:
                f[(x, y + 1)] = mix(f.get((x, y + 1), stone(6.6)), hexof('sp_holi_marigold', 4.2), 0.6)
    for (x, y) in anchors[1:-1]:
        # a tassel hangs where two swags meet
        for j, s in enumerate((7.2, 6.0, 8.6)):
            f[(x, y + 1 + j)] = hexof('sp_holi_marigold', s)


def tree(f, art):
    """The palash on the left: a dark gnarled trunk and bare branches carrying dense clusters
    of flame-orange flowers, lit from the upper left."""
    trunk = [(4.5, 64), (5.0, 54), (3.5, 44), (5.5, 34), (4.0, 22), (6.0, 10), (4.0, -1)]
    branches = [[(5.0, 36), (9, 31), (13, 28)], [(4.5, 24), (8, 19), (10, 14)],
                [(5.5, 12), (8, 6), (9, 1)], [(4.0, 30), (1, 25)]]
    if art:
        branches += [[(6.0, 10), (12, 6), (19, 4), (24, 3)], [(5.0, 22), (12, 18), (17, 15)]]
    mask = None if art else (lambda x, y: x <= 10 or y >= 26)
    _stroke(f, trunk, 2.4, 1.2, 11, mask)
    for i, b in enumerate(branches):
        _stroke(f, b, 1.0, 0.4, 12 + i, mask)
    clusters = [(3, 3, 4.5, 3.2), (9, 6, 3.6, 2.8), (2, 12, 3.6, 3.0), (8, 15, 3.6, 3.0), (3, 21, 3.4, 2.8),
                (9, 22, 3.0, 2.4), (1, 28, 3.4, 2.6), (12, 28, 3.6, 2.4), (8, 31, 3.0, 2.2)]
    if art:
        clusters += [(15, 4, 4.0, 2.8), (22, 3, 3.6, 2.4), (14, 11, 3.4, 2.6), (18, 15, 3.0, 2.2),
                     (27, 2, 2.6, 1.8)]
    for i, (cx, cy, rx, ry) in enumerate(clusters):
        _flowers(f, cx, cy, rx, ry, 60 + i, mask)


def _stroke(f, pts, r0, r1, seed, mask):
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
                    s = (-dx - dy) / max(0.8, r)
                    area[(x, y)] = max(area.get((x, y), -9), s)
    for (x, y), s in area.items():
        if mask and not mask(x, y):
            continue
        f[(x, y)] = hexof('sp_bark', 2.4 + 2.0 * s + (0.6 if noise(x, y // 2, seed) > 0.8 else 0))


def _flowers(f, cx, cy, rx, ry, seed, mask):
    """A cluster of palash flowers: a deep red hollow with small lit florets packed over it."""
    rnd = random.Random(seed)
    for y in range(int(cy - ry - 1), int(cy + ry + 2)):
        for x in range(int(cx - rx - 1), int(cx + rx + 2)):
            u, v = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            if u * u + v * v < 0.85 and (not mask or mask(x, y)) and noise(x, y, seed) > 0.18:
                f[(x, y)] = hexof('sp_holi_palash', 3.2 + 0.8 * noise(x, y, seed + 1))
    for _ in range(int(rx * ry * 0.8) + 2):
        a, r = rnd.random() * 2 * math.pi, math.sqrt(rnd.random())
        px, py = cx + math.cos(a) * r * (rx - 0.8), cy + math.sin(a) * r * (ry - 0.6)
        whole = -(0.5 * (px - cx) / rx + 0.8 * (py - cy) / ry)
        for (dx, dy, s) in ((0, 0, 0.6), (-1, 0, 0.9), (0, -1, 1.2), (1, 0, -0.4), (0, 1, -0.8)):
            x, y = int(px) + dx, int(py) + dy
            if mask and not mask(x, y):
                continue
            if (dx, dy) != (0, 0) and rnd.random() < 0.35:
                continue
            f[(x, y)] = hexof('sp_holi_palash', 6.4 + s + 1.2 * whole)


def house(f, art):
    """The sandstone house on the right: its wall in the side column with a jharokha balcony
    (a curved canopy, a dark opening, a bracketed base) and, on the roof, a small domed
    pavilion (chhatri). The art version's pavilion is taller."""
    x0 = 55 if not art else 53
    roof = 9
    for y in range(roof, GROUND):
        for x in range(x0, N):
            step = 6.0 + 0.6 * (noise(x // 2, y, 71) - 0.5) - (0.9 if x == x0 else 0)
            if (y - roof) % 5 == 4:
                step -= 0.5
            f[(x, y)] = stone(step)
    for x in range(x0 - 1, N):
        f[(x, roof)] = stone(8.6)
        f[(x, roof + 1)] = stone(4.8)
    # the chhatri: a dome on two slender pillars over a little platform
    cx = 59.5 if not art else 58.5
    dome_r = 3.2 if not art else 4.2
    base = roof - 1
    pil = 3 if not art else 4
    for y in range(base - pil, base + 1):
        f[(int(cx - dome_r + 1), y)] = stone(8.2)
        f[(int(cx + dome_r - 1), y)] = stone(6.2)
    for x in range(int(cx - dome_r), int(cx + dome_r) + 1):
        f[(x, base - pil - 1)] = stone(8.0)                       # the eave
    dy0 = base - pil - 2
    for y in range(dy0 - int(dome_r) - 1, dy0 + 1):
        for x in range(int(cx - dome_r - 1), int(cx + dome_r + 2)):
            u, v = (x + 0.5 - cx) / dome_r, (y + 0.5 - dy0 - 0.5) / (dome_r + 0.6)
            if u * u + v * v < 1.0 and y <= dy0:
                lit = -(u + v)
                f[(x, y)] = stone(7.0 + 1.6 * lit)
    f[(int(cx), dy0 - int(dome_r) - 1)] = BRASS                    # the finial
    f[(int(cx), dy0 - int(dome_r) - 2)] = BRASS_DK
    # the jharokha: canopy rows 15-16, opening 17-22, base 23-25
    jx0, jx1 = x0 + 1, N - 1
    for x in range(jx0 - 1, jx1 + 1):
        f[(x, 15)] = stone(8.8)
        f[(x, 16)] = stone(6.4)
    for x in range(jx0, jx1 + 1):
        f[(x, 14)] = stone(7.8) if x % 2 == 0 else stone(7.0)
    for y in range(17, 23):
        for x in range(jx0, jx1):
            f[(x, y)] = stone(2.0 + 0.2 * (y - 17))
        f[(jx0, y)] = stone(7.6)                                   # the pillars
        f[(jx1, y)] = stone(6.6)
    for x in range(jx0 - 1, jx1 + 1):
        f[(x, 23)] = stone(8.4)
        f[(x, 24)] = stone(5.6)
    for x in (jx0, jx0 + 3, jx0 + 6):
        if x <= jx1:
            f[(x, 25)] = stone(4.6)                               # brackets
    # a little lattice under the balcony and a doorway at the house's foot
    for y in range(36, GROUND):
        for x in range(x0 + 3, x0 + 7):
            if y >= 38 or abs(x + 0.5 - (x0 + 5)) < 1.2:
                f[(x, y)] = stone(1.8 + 0.06 * (y - 36))
        f[(x0 + 2, y)] = stone(8.0)
        f[(x0 + 7, y)] = stone(7.0)


# ---- the figures

# Figures are small and far off: white clothes stained with colour, skin, black hair.
# Letters: h hair, s skin, S skin in shade, w cloth lit, W cloth shade, 1/2/3 colour stains,
# l legs (cloth shade), f feet. A pose adds arms (a list of (dx, dy, letter)) to a body.
ADULT = ["..hhh.",
         ".hhss.",
         "..ssS.",
         ".wwwW.",
         ".w1wW.",
         ".wwWW.",
         ".wwW3.",
         ".w2WW.",
         ".wwWW.",
         "..l.l.",
         "..l.l.",
         ".ff.ff"]
CHILD = [".hhh",
         ".hss",
         ".wwW",
         "w1WW",
         "wwW2",
         ".wWW",
         ".l.l",
         "ff.f"]

# Arms for a right-hand thrower (mirrored for a left-hand one): the hand is 'H' (skin with
# powder on it), the arm 's'.
ADULT_ARMS = {
    'rest':  [(0, 4, 's'), (0, 5, 'S'), (5, 4, 's'), (5, 5, 's'), (5, 6, 'H')],
    'wind':  [(0, 4, 's'), (0, 5, 'S'), (5, 4, 's'), (6, 5, 's'), (6, 6, 's'), (7, 7, 'H')],
    'throw': [(0, 4, 's'), (0, 5, 'S'), (5, 3, 's'), (6, 2, 's'), (6, 1, 's'), (7, 0, 'H')],
}
CHILD_ARMS = {
    'rest':  [(0, 3, 's'), (4, 3, 's'), (4, 4, 'H')],
    'wind':  [(0, 3, 's'), (4, 3, 's'), (5, 4, 's'), (5, 5, 'H')],
    'throw': [(0, 3, 's'), (4, 2, 's'), (5, 1, 's'), (5, 0, 'H')],
}


def figure(f, x0, y0, rows, arms, skin, stains, powder, mirror=False):
    """Paint a figure with its top-left at (x0, y0); arms per its pose; mirror: it faces left.
    A soft shadow falls to its lower right (the sun is upper left)."""
    w = len(rows[0])
    legend = {'h': HAIR, 's': skin, 'S': mix(skin, '#3A2030', 0.3), 'w': CLOTH, 'W': CLOTH_SH,
              'l': CLOTH_SH, 'f': '#5A3A30', 'H': mix(skin, powder, 0.6),
              '1': stains[0], '2': stains[1], '3': stains[2]}
    # shadow on the paving
    fy = y0 + len(rows)
    for i in range(-1, w + 3):
        for j in (0, 1):
            x, y = x0 + i + j, fy - 1 + j
            if (x, y) in f and y >= GROUND and not (j == 1 and i in (-1, w + 2)):
                f[(x, y)] = mix(f[(x, y)], stone(3.0), 0.32)
    pts = []
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in legend:
                pts.append((i, j, ch))
    pts += list(arms)
    for (i, j, ch) in pts:
        x = x0 + (w - 1 - i if mirror else i)
        f[(x, y0 + j)] = legend[ch]


def hand_at(x0, y0, w, arms, mirror=False):
    i, j, _ = next(a for a in arms if a[2] == 'H')
    return (x0 + (w - 1 - i if mirror else i) + 0.5, y0 + j + 0.5)


def pichkari_figure(f, x0, y0, skin, stains):
    """The one with the water pump: both hands at the chest on a brass pichkari pointing up to
    the right. Returns the nozzle's place."""
    figure(f, x0, y0, ADULT, [(0, 4, 's'), (0, 5, 's')], skin, stains, '#88CCEE')
    for (i, j, c) in ((4, 5, skin), (5, 5, BRASS_DK), (6, 4, BRASS_DK), (6, 5, skin), (7, 4, BRASS),
                      (8, 3, BRASS), (9, 2, '#F4D088')):
        f[(x0 + i, y0 + j)] = c
    return (x0 + 10.0, y0 + 2.0)


def balcony_figure(f, x0, y0, skin, pose):
    """The one on the balcony: head and shoulders in the jharokha's opening, the left arm out
    over the rail to sprinkle violet down the wall."""
    pts = [(1, 0, HAIR), (2, 0, HAIR), (1, 1, HAIR), (2, 1, skin), (0, 2, CLOTH_SH), (1, 2, CLOTH),
           (2, 2, CLOTH), (3, 2, CLOTH_SH), (0, 3, CLOTH), (1, 3, POWDER['violet'][0]), (2, 3, CLOTH),
           (3, 3, CLOTH_SH)]
    if pose == 'throw':
        pts += [(-1, 2, skin), (-2, 2, mix(skin, POWDER['violet'][1], 0.6))]
    for (i, j, c) in pts:
        f[(x0 + i, y0 + j)] = c


def poses(n, start):
    """A thrower's pose each frame: wind up for 3 frames, throw (held 3 frames) as its cloud
    begins at `start`, then rest."""
    out = []
    for k in range(n):
        t = (k - start) % n
        out.append('throw' if t < 3 else 'wind' if t >= n - 3 else 'rest')
    return out


# ---- the powder clouds

def bloom(n, hand, target, spread, colour, start, seed, life=14, grow=5, sink=0.28, keep=None):
    """One throw of powder over a loop of n frames, cause and effect: it leaves the thrower's
    `hand` as a small bright puff and billows out along the throw toward `target`, each puff
    born at the hand a moment after the one before and travelling out as it swells, so for the
    first frames a plume joins hand and cloud. Puffs farther along the throw are bigger, and
    the powder is deepest and brightest at the hand, paler as it spreads. Then the cloud
    settles: it sinks `sink` px a frame and spreads a little, over its thrower and whoever is
    near, and thins away pixel by pixel, its speckled edge first and its dense core last.
    The outline is lumpy: many round puffs of different sizes, each lit on its upper left
    with a deeper rim, and a sparse speckle where the cloud is thin. Each pixel's colour is
    fixed for the bloom; its strength rises once and falls once (forced) in five levels.
    Returns n frames of {(x, y): (alpha, colour)}. keep(x, y): where it may show."""
    rnd = random.Random(seed)
    hx, hy = hand
    tx, ty = target
    L = math.hypot(tx - hx, ty - hy)
    ux, uy = (tx - hx) / L, (ty - hy) / L
    nx, ny = -uy, ux                                     # across the throw
    puffs = [(hx, hy, 1.3, 0.0, 0.0)]                    # the bright puff in the hand
    for i in range(int(7 + spread * 1.6)):
        u = min(1.0, rnd.random() ** 0.75 * 1.1)
        side = (rnd.random() * 2 - 1) * (0.8 + spread * u * 1.05)
        fx = hx + ux * L * u + nx * side + (rnd.random() - 0.5)
        fy = hy + uy * L * u + ny * side + (rnd.random() - 0.5)
        r = 0.8 + spread * 0.36 * u + rnd.random() * (0.6 + 0.9 * u)
        puffs.append((fx, fy, r, u * grow * 0.55, u))
    puffs.sort(key=lambda p: p[1])
    light, core = POWDER[colour]
    deep = mix(core, '#5A2850', 0.22)
    pad = int(spread + 6)
    xs = range(int(min(hx, tx) - pad), int(max(hx, tx) + pad + 1))
    ys = range(int(min(hy, ty) - pad), int(max(hy, ty) + pad + sink * life + 2))

    def state(x, y, t):
        d_all, front, near = 1.0, None, 1.0
        settle = max(0, t - grow)
        for (fx, fy, r, born, u) in puffs:
            g = sk.smoothstep((t + 1 - born) / 2.2)
            if g <= 0:
                continue
            qx = hx + (fx - hx) * g
            qy = hy + (fy - hy) * g + sink * settle * (0.5 + u)
            rr = r * (0.35 + 0.65 * g) * (1 + 0.025 * settle)
            dx, dy = x + 0.5 - qx, y + 0.5 - qy
            d = math.hypot(dx, dy)
            c = max(0.0, min(1.0, (rr + 0.7 - d) / 1.5))
            if c > 0:
                d_all *= 1 - 0.85 * c
                if d < rr:
                    front, near = (dx / rr, dy / rr, d / rr), min(near, u)
        return 1 - d_all, front, near

    frames = [dict() for _ in range(n)]
    for y in ys:
        for x in xs:
            if not (0 <= x < N and 0 <= y < N) or (keep and not keep(x, y)):
                continue
            st = [state(x, y, t) for t in range(life)]
            seq = [s[0] for s in st]
            if max(seq) < 0.12:
                continue
            k_pk = max(range(life), key=lambda i: seq[i])
            peak, front, near = st[k_pk]
            grain = noise(x, y, seed + 3)
            if peak < 0.6 and grain < 0.5:
                continue                                  # the thin edge is a speckle
            if front:
                fx_, fy_, fd = front
                own, rim = -(fx_ + fy_) * 0.7, fd > 0.62 and fx_ + fy_ > 0.1
            else:
                own, rim = -0.2, True
            # deep and bright at the hand, paler where it has spread
            tone = 0.12 + 0.45 * near + 0.42 * own + 0.12 * (grain - 0.5)
            col = mix(core, light, max(0.0, min(1.0, tone)))
            if rim:
                col = mix(col, deep, 0.42)
            when = 0.3 + 0.4 * min(1.0, peak) + 0.15 * near + 0.4 * (noise(x, y // 2, seed + 7) - 0.5)
            end = grow + 1 + max(0.0, min(1.0, when)) * (life - grow - 2)
            s = [seq[t] * max(0.0, min(1.0, (end - t) / 3.0)) for t in range(life)]
            pk = max(range(life), key=lambda i: s[i])
            for i in range(1, pk + 1):
                s[i] = max(s[i], s[i - 1])
            for i in range(pk + 1, life):
                s[i] = min(s[i], s[i - 1])
            for t in range(life):
                q = math.floor(min(s[t], 1.0) * 5.0 + 0.3) / 5.0
                if q > 0:
                    frames[(start + t) % n][(x, y)] = (min(0.92, q), col)
    return frames


def separate(clouds, n, gap=4):
    """Where two blooms light the same pixel too close in time (overlapping, or the second
    within `gap` frames of the first going dark), keep that pixel only in the one that is
    strongest there: a pixel never fades in one cloud and brightens in the next at once."""
    lit = []
    for cl in clouds:
        d = {}
        for k, fr in enumerate(cl):
            for q, (a, _) in fr.items():
                d.setdefault(q, {})[k] = a
        lit.append(d)

    def close(a, b):
        return any(min((i - j) % n, (j - i) % n) <= gap for i in a for j in b)

    for q in set().union(*lit):
        have = sorted((i for i in range(len(clouds)) if q in lit[i]), key=lambda i: -max(lit[i][q].values()))
        kept = []
        for i in have:
            if any(close(lit[i][q], lit[j][q]) for j in kept):
                for k in lit[i][q]:
                    clouds[i][k].pop(q, None)
            else:
                kept.append(i)
    return clouds


def lay_powder(f, clouds, behind):
    """Lay each cloud's frame over a composed frame: its colour mixed in by its alpha."""
    for cl in clouds:
        for q, (a, col) in cl.items():
            under = f.get(q) or behind(*q)
            f[q] = mix(under, col, a)
    return f


# ---- the water jet

def arc_points(p0, apex, p1, steps=200):
    """Points along a smooth arc from p0 up through apex and down to p1 (two parabolas)."""
    pts = []
    for i in range(steps + 1):
        u = i / steps
        if u < 0.5:
            t = u / 0.5
            x = p0[0] + (apex[0] - p0[0]) * t
            y = apex[1] + (p0[1] - apex[1]) * (1 - t) ** 2
        else:
            t = (u - 0.5) / 0.5
            x = apex[0] + (p1[0] - apex[0]) * t
            y = apex[1] + (p1[1] - apex[1]) * t ** 2
        pts.append((x, y))
    return pts


def jet(n, p0, apex, p1, spacing=7.0, speed=0.7):
    """The pichkari's jet: a pale arc of water (still) and bright droplets running along it,
    `spacing` px apart at `speed` px a frame, so a pixel is relit every spacing/speed frames.
    Returns (arc pixels {(x, y): weight}, drift_frames() output, lit)."""
    pts = arc_points(p0, apex, p1)
    cum = [0.0]
    for a, b in zip(pts, pts[1:]):
        cum.append(cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    L = cum[-1]

    def at(s):
        i = max(0, min(len(cum) - 2, next((j for j in range(len(cum) - 1) if cum[j + 1] >= s), len(cum) - 2)))
        u = (s - cum[i]) / max(1e-6, cum[i + 1] - cum[i])
        return (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * u, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * u)

    arc = {}
    for (x, y) in pts:
        q = (int(math.floor(x)), int(math.floor(y)))
        arc[q] = 1.0
    lx, ly = int(math.floor(p1[0])), int(math.floor(p1[1]))
    for (dx, dy, w) in ((1, -1, 0.6), (2, 0, 0.45), (1, 1, 0.4), (-1, 1, 0.35), (2, -2, 0.3)):
        arc.setdefault((lx + dx, ly + dy), w)
    life = int(L / speed) + 1
    period = int(round(spacing / speed))
    places = [at(min(L, i * speed)) for i in range(life)]
    # one droplet's pass: each pixel's level per frame of its life, two levels as the kit's
    # particles have, then forced to rise once and fall once (the arc's curve can graze a
    # pixel's corner twice)
    seen = {}
    size = 1.1
    for i, (cx, cy) in enumerate(places):
        for ox in range(math.floor(cx - size / 2), math.floor(cx + size / 2) + 1):
            for oy in range(math.floor(cy - size / 2), math.floor(cy + size / 2) + 1):
                w = sk.cover(cx, ox, size) * sk.cover(cy, oy, size)
                lv = 1.0 if w >= 0.6 else 0.5 if w >= 0.2 else 0.0
                if lv:
                    seen.setdefault((ox, oy), [0.0] * life)[i] = lv
    for q, s in seen.items():
        pk = max(range(life), key=lambda i: s[i])
        on = [i for i in range(life) if s[i]]
        for i in range(on[0], on[-1] + 1):
            s[i] = max(s[i], 0.5)                       # no dark frame inside a pass
        for i in range(on[0] + 1, pk + 1):
            s[i] = max(s[i], s[i - 1])
        for i in range(pk + 1, on[-1] + 1):
            s[i] = min(s[i], s[i - 1])
    out = [dict() for _ in range(n)]
    lit = {}
    for s0 in range(0, n, period):
        for q, s in seen.items():
            for i, lv in enumerate(s):
                if lv and 0 <= q[0] < N and 0 <= q[1] < N:
                    k = (s0 + i) % n
                    if lv > out[k].get(q, (0,))[0]:
                        out[k][q] = (lv, DROP, DROP_EDGE)
                        lit.setdefault(q, {})[k] = lv
    return arc, out, lit


# ---- layout

FACE = dict(
    garland=([(9, 31), (32, 30), (55, 31)], 4),
    throwers=[
        # (body, x0, y0, skin, stains, powder, mirror, where the throw goes, its spread, start, seed)
        ('adult', 9, 45, 0, ('#FFA8D0', '#F6E060', '#9AE0A0'), 'pink', True, (14, 35.5), 5.4, 0, 105),
        ('child', 50, 52, 1, ('#9AE0A0', '#FFA8D0', '#FFA8D0'), 'yellow', False, (53, 44.5), 3.8, 15, 102),
        ('adult', 39, 44, 2, ('#88CCEE', '#F6E060', '#C8A8F0'), 'green', False, (49, 35), 4.6, 10, 103),
    ],
    pichkari=(18, 46, 3, ('#FFA8D0', '#9AE0A0', '#F6E060')),
    jet_to=((34.2, 39.2), (41.6, 46.2)),      # the arc's apex and where it lands, on the green thrower
    balcony=(58, 17, 4, 'violet', (59, 29), 3.2, 5, 104),
)
ART = dict(
    garland=([(9, 31), (32, 30), (55, 31)], 4),
    throwers=[
        ('adult', 9, 45, 0, ('#FFA8D0', '#F6E060', '#9AE0A0'), 'pink', True, (17, 26), 7.5, 0, 105),
        ('child', 50, 52, 1, ('#9AE0A0', '#FFA8D0', '#FFA8D0'), 'yellow', False, (50, 42), 5.0, 15, 102),
        ('adult', 39, 44, 2, ('#88CCEE', '#F6E060', '#C8A8F0'), 'green', False, (46, 24), 7.5, 10, 103),
    ],
    pichkari=(18, 46, 3, ('#FFA8D0', '#9AE0A0', '#F6E060')),
    jet_to=((34.2, 39.2), (41.6, 46.2)),
    balcony=(58, 17, 4, 'violet', (58, 32), 4.2, 5, 104),
)


def compose_still(L, art):
    f = {}
    wall(f, art)
    ground(f)
    house(f, art)
    tree(f, art)
    garland(f, *L['garland'])
    return {p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N}


def paint(v):
    L = ART if v.art else FACE
    n = v.n
    glow_at = (16, 6, 22, '#FFF8E0') if v.art else None
    sk.sky(v, STOPS, glow_at=glow_at)
    still = compose_still(L, v.art)
    for (x, y) in list(still):
        if not v.free(x, y):
            del still[(x, y)]

    def keep(x, y):
        return v.art or not sk.near_calm(x, y)

    clouds = []
    hands = []
    for (body, x0, y0, si, stains, colour, mirror, target, spread, start, seed) in L['throwers']:
        rows = ADULT if body == 'adult' else CHILD
        arms = ADULT_ARMS if body == 'adult' else CHILD_ARMS
        origin = hand_at(x0, y0, len(rows[0]), arms['throw'], mirror)
        clouds.append(bloom(n, origin, target, spread, colour, start, seed, keep=keep))
        hands.append((rows, arms, x0, y0, SKINS[si], stains, colour, mirror, poses(n, start)))
    bx, by, bsi, bcol, btarget, bspread, bstart, bseed = L['balcony']
    clouds.append(bloom(n, (bx - 1.5, by + 2.5), btarget, bspread, bcol, bstart, bseed, sink=0.1, keep=keep))
    bposes = poses(n, bstart)
    separate(clouds, n)
    px0, py0, psi, pstains = L['pichkari']
    apex, land = L['jet_to']
    probe = {}
    nozzle = pichkari_figure(probe, px0, py0, SKINS[psi], pstains)
    arc, drops, lit = jet(n, nozzle, apex, land)
    bad = sk.spacing_problems(lit, n)
    if bad:
        raise ValueError(f"{'art' if v.art else 'face'}: the jet breaks the spacing rule: {bad[:6]}")

    behind = lambda x, y: v.back.get(x, y)[1]       # noqa: E731
    frames = []
    for k in range(n):
        f = dict(still)
        for (rows, arms, x0, y0, skin, stains, colour, mirror, ps) in hands:
            figure(f, x0, y0, rows, arms[ps[k]], skin, stains, POWDER[colour][1], mirror)
        pichkari_figure(f, px0, py0, SKINS[psi], pstains)
        balcony_figure(f, bx, by, SKINS[bsi], bposes[k])
        lay_powder(f, [c[k] for c in clouds], behind)
        for q, w in arc.items():
            f[q] = mix(f.get(q) or behind(*q), WATER_ARC, 0.72 * w)
        f = sk.lay(f, drops[k], behind=behind)
        frames.append({p: c for p, c in f.items() if v.free(*p)})
    sk.press(v, frames, 'courtyard', role='anim')


if __name__ == '__main__':
    sk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    sk.review(SLUG, face_keys=(0, 3, 6, 10, 15), art_keys=(0, 3, 6, 10, 15))
    sk.crop_view(SLUG, (0, 26, 63, 63), range(0, 20, 2), 'face', scale=5, name='crop-face.png')
    sk.crop_view(SLUG, (0, 0, 63, 63), range(0, 20, 2), 'art', scale=4, name='crop-art.png')
