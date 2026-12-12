"""robin-nest: Robin's Nest, the fifth design of Spring Arrives (2027-03-19).

The picture. A close-up still life on a spring morning: a robin's nest of woven twigs and
dry grass sits in the fork of an apple branch in blossom. The cup is lined with fine grass,
and in it lie three American-robin eggs, a clear turquoise-blue, lit softly from the upper
left. White apple blossom with pink-edged petals, deep pink buds and fresh green leaves
grow along the branches, and behind them the soft blue morning sky carries a gentle bokeh
of distant blossom, out of focus.

The loop, 20 frames at 200 ms (4 s), a small story told slowly and held at each beat: the
eggs rest; a hairline crack fades into the front egg's shell; the cap of shell above it
lifts a pixel; a chick's head pushes up under it, wearing the cap like a hat: pink-grey,
eyes closed, a wide yellow-edged beak, which opens once and is held; then the chick tucks
back down, the cap settles and the crack fades away, so the loop closes on the whole egg.
Besides the story two blossom sprigs sway a pixel and back, and one petal drifts down
(spring_kit.drift_frames). The crack comes and goes in two soft steps, never a blink.

The face. The clock and date sit on the open morning sky over x 12-52, y 4-24. The nest
sits low, below row 30; the apple branch reaches in from the left edge under it and forks
round it, and blossoming twigs climb the side columns (x 0-10, 54-63) to the top.

The art version brings the nest closer, filling the panel, and arches a branch of blossom
across the top through the sky, with more bokeh and the morning sun glowing softly at the
upper right.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spring_kit as sk  # noqa: E402
from spring_kit import N, mix, noise, hexof  # noqa: E402

SLUG = 'robin-nest'
FRAMES = 20
SPEED = 200
META = {"title": "Robin's Nest", "category": "nature",
        "description": "Three sky-blue robin eggs lie in a woven nest on a blossoming apple branch, and one "
                       "cracks as a tiny chick peeps out. #robin #spring #pixelart"}

STOPS = sk.SKY_MORNING

# ---- this picture's own materials

sk.paint_kit.register_ramps({
    # American-robin egg: a clear turquoise-blue, soft teal in shade, almost white where lit
    'sp_robin_egg': sk.make_ramp(['#1C4652', '#2E7C8A', '#58B6BE', '#98DAD6', '#E4FAF4']),
    # the nest's dry grass and twigs: deep umber in the weave's shadow, straw where lit
    'sp_robin_nest': sk.make_ramp(['#20160E', '#4A341E', '#7C5C34', '#B08E58', '#E0CA92']),
})

# the chick: bare pink-grey skin, closed eyes, a wide beak with yellow flanges, a warm gape
CHICK = {'H': '#E2B8B2', 'h': '#C8989A', 's': '#9C7480', 'd': '#7A5A66', 'E': '#5A4060',
         'w': '#B8B0B8', 'Y': '#FFE46A', 'y': '#F2C23A', 'f': '#E8A42C', 'o': '#F0783E', 'O': '#D85A34'}
INNER_SHELL = '#F2F6EE'     # the inside of the shell, seen at a broken edge
CRACK = '#2E6670'           # the hairline crack, a deep teal on the shell
PETAL = '#FBE4EA'
PETAL_EDGE = '#F0AEC2'


# ---- where everything is, for each version; nest sizes scale with S

FACE = dict(
    S=1.15, nest=(32, 44),
    eggs=[(-6.6, -1.2, 3.5, 4.4, 31), (6.6, -1.6, 3.5, 4.4, 32)],
    front=(0.4, 1.4, 3.8, 4.8),
    limbs=[([(-3, 60), (8, 58.5), (18, 57.5), (27, 57)], 2.4, 1.8, 11),               # into the fork
           ([(27, 57), (38, 55), (48, 49), (56, 42), (66, 38)], 1.7, 1.1, 12),         # the back fork
           ([(5, 59), (4, 50), (6, 40), (4, 30), (6, 20), (3, 10), (5, -2)], 1.4, 0.7, 13),
           ([(57, 42), (59, 32), (58, 22), (60, 12), (58, 2)], 1.0, 0.6, 14)],
    front_limbs=[([(26, 57), (36, 59), (48, 61), (66, 64)], 1.9, 1.3, 15)],
    clusters=[(4, 3, 4.5, 41), (7, 13, 4.0, 42), (3, 22, 4.0, 43), (60, 4, 4.5, 44), (57, 14, 4.0, 45),
              (61, 23, 4.0, 46), (12, 52, 4.0, 47), (51, 46, 4.5, 48), (57, 33, 4.0, 49), (5, 36, 4.0, 50)],
    front_clusters=[(44, 60, 4.5, 51), (20, 60, 3.5, 52)],
    sway=[(4, 46, 3.5, 53, 0.0), (59, 52, 3.5, 54, 0.5)],
    bokeh=[(5, 31, 3.4, 0), (59, 28, 3.0, 1), (14, 31.5, 3.0, 1), (50, 31.5, 3.2, 0), (23, 30.5, 2.6, 2),
           (42, 30.5, 2.6, 1), (60, 60, 3.0, 1), (4, 8, 3.0, 1), (60, 18, 2.8, 0)],
    petals=[(2, 58.5, 26.0, [(30, -0.05, 0.42)])],
)

ART = dict(
    S=1.55, nest=(32, 41),
    eggs=[(-6.6, -1.2, 3.5, 4.4, 31), (6.6, -1.6, 3.5, 4.4, 32)],
    front=(0.4, 1.4, 3.8, 4.8),
    limbs=[([(-3, 61), (10, 60), (22, 59.5), (28, 60)], 2.8, 2.0, 11),
           ([(28, 60), (40, 57), (52, 50), (60, 44), (67, 40)], 2.0, 1.3, 12),
           ([(-3, 14), (8, 10), (20, 8), (32, 6.5), (44, 7), (56, 5), (67, 2)], 1.6, 1.0, 13),
           ([(20, 8), (24, 13), (25, 17)], 0.7, 0.4, 14),
           ([(44, 7), (41, 12), (42, 16)], 0.7, 0.4, 16),
           ([(5, 61), (3, 50), (4, 40), (2, 32)], 1.2, 0.6, 17)],
    front_limbs=[([(27, 60), (38, 62), (50, 63), (66, 66)], 2.2, 1.5, 15)],
    clusters=[(4, 9, 5.0, 41), (14, 6, 4.5, 42), (26, 4, 4.5, 43), (37, 5, 4.5, 44), (50, 3, 5.0, 45),
              (61, 6, 4.5, 46), (25, 16, 3.5, 47), (42, 15, 3.5, 48), (3, 32, 4.0, 49), (60, 38, 4.0, 50),
              (9, 18, 3.5, 55), (56, 14, 3.5, 56)],
    front_clusters=[(46, 61, 4.5, 51), (14, 59, 4.0, 52)],
    sway=[(4, 46, 3.5, 53, 0.0), (61, 50, 3.5, 54, 0.5)],
    bokeh=[(10, 26, 3.6, 0), (54, 24, 3.4, 1), (32, 18, 3.0, 2), (18, 21, 3.0, 1), (46, 19, 3.0, 0),
           (3, 40, 3.0, 1), (61, 30, 3.2, 0), (26, 25, 2.6, 1), (58, 58, 2.8, 2)],
    petals=[(2, 33.0, 17.0, [(16, 0.04, 0.42)]), (12, 56.0, 18.0, [(30, -0.05, 0.42)])],
)

BOKEH_COLOURS = ['#FBE6EE', '#FFF8F2', '#D8ECC4']


# ---- small helpers

def put(f, x, y, c):
    x, y = int(x), int(y)
    if 0 <= x < N and 0 <= y < N:
        f[(x, y)] = c


def bokeh(f, L, behind):
    """Soft out-of-focus discs of distant blossom (and a green leaf or two) over the sky:
    faint, round, a little brighter at the rim, as a lens sees them."""
    for (cx, cy, r, ci) in L['bokeh']:
        col = BOKEH_COLOURS[ci]
        for y in range(int(cy - r - 1), int(cy + r + 2)):
            for x in range(int(cx - r - 1), int(cx + r + 2)):
                d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
                if d > r:
                    continue
                a = 0.22 + 0.08 * smooth_rim(d / r)
                if d > r - 0.7:
                    a *= 0.55
                under = f.get((x, y)) or behind(x, y)
                put(f, x, y, mix(under, col, a))


def smooth_rim(t):
    return max(0.0, (t - 0.6) / 0.4)


def stroke(f, pts, r0, r1, seed, ramp='sp_bark'):
    """A branch along a polyline, r0 thick at its start and r1 at its end: grey-brown apple
    bark lit on its upper-left edge, darker underneath, with a few knots."""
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
                    s = (-0.6 * dx - dy) / max(0.8, r)
                    area[(x, y)] = max(area.get((x, y), -9), s)
    for (x, y), s in area.items():
        step = 4.0 + 2.6 * s + (0.6 if noise(x, y // 2, seed) > 0.8 else 0)
        if noise(x, y, seed + 3) < 0.03 and s < 0.3:
            step = 2.2
        put(f, x, y, hexof(ramp, step))


def flower(f, x, y, big, seed):
    """An apple blossom: five white petals blushed pink at their edges and in shade, a small
    yellow-green heart. big: about 5 px across; otherwise a 3 px star."""
    rnd = random.Random(seed)
    if not big:
        for (dx, dy, st) in ((0, -1, 9.6), (-1, 0, 9.2), (1, 0, 7.8), (0, 1, 7.0)):
            put(f, x + dx, y + dy, hexof('sp_blossom', st))
        put(f, x, y, '#E6DC86')
        return
    a0 = rnd.random() * 2 * math.pi
    cx, cy = x + 0.5, y + 0.5
    petals = [(cx + 1.35 * math.cos(a0 + i * 2 * math.pi / 5), cy + 1.35 * math.sin(a0 + i * 2 * math.pi / 5))
              for i in range(5)]
    for py in range(y - 3, y + 4):
        for px in range(x - 3, x + 4):
            qx, qy = px + 0.5, py + 0.5
            d = math.hypot(qx - cx, qy - cy)
            if d < 0.75:
                put(f, px, py, '#E2D070')
                continue
            if not any(math.hypot(qx - a, qy - b) < 1.25 for (a, b) in petals) or d > 2.6:
                continue
            lit = -((qx - cx) + (qy - cy)) / 2.6
            step = 8.6 + 1.3 * lit
            if d > 2.0:
                step -= 1.6                      # the pink blush at the petal's edge
            put(f, px, py, hexof('sp_blossom', step))


def leaf(f, x, y, ang, length, seed):
    """A fresh leaf from (x, y) along `ang`: its upper half lit, its lower half in shade."""
    ca, sa = math.cos(ang), math.sin(ang)
    for j in range(int(length * 3) + 1):
        t = j / (length * 3)
        w = 1.25 * math.sin(math.pi * min(1.0, t * 1.1)) + 0.2
        for side in (-1, 1):
            for k in range(0, int(w * 3) + 1):
                o = side * k / 3
                px = x + ca * t * length - sa * o
                py = y + sa * t * length + ca * o
                step = 6.6 + (1.4 if side * (ca - sa) < 0 else -1.2) + 0.5 * (noise(j, side, seed) - 0.5)
                put(f, px, py, hexof('sp_leaf', step))


def cluster(f, cx, cy, r, seed, dx=0):
    """A spray of apple blossom: a few leaves behind, three to six flowers, a bud or two."""
    rnd = random.Random(seed)
    for _ in range(rnd.randint(2, 3)):
        a = rnd.random() * 2 * math.pi
        leaf(f, cx + dx + math.cos(a) * r * 0.3, cy + math.sin(a) * r * 0.3, a, r * 0.95 + 1, seed + 7)
    n = max(3, int(r * 1.3))
    spots = []
    for _ in range(n):
        a, d = rnd.random() * 2 * math.pi, math.sqrt(rnd.random()) * r * 0.65
        spots.append((cy + math.sin(a) * d, cx + math.cos(a) * d))
    spots.sort()
    for i, (py, px) in enumerate(spots):
        flower(f, int(px + dx), int(py), big=(i % 3 != 2), seed=seed + i)
    for _ in range(rnd.randint(1, 2)):
        a = -math.pi / 2 + (rnd.random() - 0.5) * 2.2
        bx, by = int(cx + dx + math.cos(a) * r * 0.9), int(cy + math.sin(a) * r * 0.9)
        put(f, bx, by, hexof('sp_rose', 7.6))
        put(f, bx, by + 1, hexof('sp_rose', 5.6))
        put(f, bx, by + 2, hexof('sp_leaf', 5.0))


# ---- the nest

class Nest:
    """The nest's shape at a place and scale: the cup's opening (an ellipse seen a little from
    above), the rim round it and the bowl under it."""

    def __init__(self, L):
        self.cx, self.cy = L['nest']
        self.S = S = L['S']
        self.orx, self.ory = 13.0 * S, 5.2 * S        # the opening
        self.rx, self.rtop, self.rbot = 18.5 * S, 8.4 * S, 13.0 * S

    def opening(self, x, y):
        return ((x + 0.5 - self.cx) / self.orx) ** 2 + ((y + 0.5 - self.cy) / self.ory) ** 2 <= 1.0

    def inside(self, x, y):
        u = (x + 0.5 - self.cx) / self.rx
        dy = y + 0.5 - self.cy
        v = dy / (self.rtop if dy < 0 else self.rbot)
        rough = 0.07 * (noise(x, y, 81) - 0.5) + 0.05 * (noise(x // 2, y // 2, 82) - 0.5)
        return abs(u) ** 2.3 + abs(v) ** 2.0 <= 1.0 + rough

    def bowl_depth(self, x, y):
        """0 at the front lip, 1 at the bowl's bottom: lines of the weave follow it."""
        u = (x + 0.5 - self.cx) / self.rx
        top = self.cy + self.ory * math.sqrt(max(0.0, 1 - ((x + 0.5 - self.cx) / self.orx) ** 2)) \
            if abs(x + 0.5 - self.cx) < self.orx else self.cy
        bot = self.cy + self.rbot * max(0.0, 1 - abs(u) ** 2.3) ** 0.5
        return (y + 0.5 - top) / max(1.0, bot - top)

    def twig_colour(self, x, y, depth, seed):
        """The weave: rows of dry grass and twigs following the bowl's curve, each strand broken
        into short lengths of its own shade, with dark gaps between the rows. Lit from the upper
        left, the bowl darkening toward its bottom and right."""
        S = self.S
        rows = 2.1 * S
        a = (y + 0.5 - self.cy) / rows + 0.6 * (noise(x // 3, 0, seed) - 0.5) \
            + 0.35 * math.sin((x - self.cx) / (3.5 * S))
        band = math.floor(a)
        fr = a - band
        seg = math.floor((x + band * 3.7 + 7) / (3.0 * S + 2 * noise(band, 1, seed)))
        h = noise(seg, band, seed + 1)
        u = (x + 0.5 - self.cx) / self.rx
        light = 6.2 - 2.4 * u - 3.0 * max(0.0, depth) ** 1.2
        if h < 0.3:
            step = light - 1.6                          # a darker twig
        elif h > 0.8:
            step = light + 1.1                          # a bright stem of grass
        else:
            step = light + 0.4 * (h - 0.5)
        if fr < 0.32:
            step -= 1.7                                 # the shadow between rows
        return hexof('sp_robin_nest', step)

    def back(self, f):
        """The back rim and the lined cup inside it."""
        for y in range(int(self.cy - self.rtop - 2), int(self.cy + 2)):
            for x in range(int(self.cx - self.rx - 2), int(self.cx + self.rx + 3)):
                if not self.inside(x, y) or y + 0.5 > self.cy:
                    continue
                if self.opening(x, y):
                    continue
                d = (self.cy - y - 0.5) / self.rtop
                c = self.twig_colour(x, y, -0.3, 83)
                # the rim's lit top, the light coming from the upper left
                if d > 0.7:
                    c = mix(c, hexof('sp_robin_nest', 8.6), 0.35)
                put(f, x, y, c)
        # the lining: fine dark grass, its streaks following the cup; deeper toward the bottom
        for y in range(int(self.cy - self.ory - 1), int(self.cy + self.ory + 2)):
            for x in range(int(self.cx - self.orx - 1), int(self.cx + self.orx + 2)):
                if not self.opening(x, y):
                    continue
                t = (y + 0.5 - (self.cy - self.ory)) / (2 * self.ory)
                u = (x + 0.5 - self.cx) / self.orx
                step = 4.4 - 2.2 * t + 1.2 * u + 0.8 * (noise(x // 2, y, 84) - 0.5)
                if t < 0.18:
                    step = 3.0                          # just under the back rim, in its shade
                put(f, x, y, hexof('sp_robin_nest', step))

    def front(self, f):
        """The front of the bowl over the eggs' lower halves: its lip lit, the weave below,
        a few stray stems and twigs sticking out of its outline."""
        x0, x1 = int(self.cx - self.rx - 2), int(self.cx + self.rx + 3)
        for y in range(int(self.cy - 1), int(self.cy + self.rbot + 2)):
            for x in range(x0, x1):
                if not self.inside(x, y) or y + 0.5 <= self.cy or self.opening(x, y):
                    continue
                depth = self.bowl_depth(x, y)
                c = self.twig_colour(x, y, depth, 85)
                if depth < 0.12 * (2.0 / self.S) and abs(x + 0.5 - self.cx) < self.orx:
                    c = mix(c, hexof('sp_robin_nest', 8.8), 0.45)      # the lip, lit from above
                put(f, x, y, c)
        rnd = random.Random(86)
        for _ in range(int(16 * self.S)):
            a = rnd.random() * math.pi * 2
            ex = self.cx + math.cos(a) * self.rx * 0.98
            ey = self.cy + math.sin(a) * (self.rbot if math.sin(a) > 0 else self.rtop) * 0.98
            if ey < self.cy - self.rtop * 0.4:
                continue
            ln = (1.5 + rnd.random() * 3.0) * self.S
            tang = a + math.pi / 2 + (rnd.random() - 0.5) * 0.9
            ox, oy = ex + math.cos(a) * 0.6, ey + math.sin(a) * 0.6
            st = 6.6 if rnd.random() < 0.6 else 3.6
            for (px, py) in sk.line(ox, oy, ox + math.cos(tang) * ln, oy + math.sin(tang) * ln):
                put(f, px, py, hexof('sp_robin_nest', st + (1.0 if py < self.cy else -0.8)))


# ---- the eggs

def egg_shape(cx, cy, rx, ry):
    """{(x, y): (u, v)} for the pixels of an egg standing on end, narrower at the top."""
    out = {}
    for y in range(int(math.floor(cy - ry - 1)), int(math.ceil(cy + ry + 1))):
        for x in range(int(math.floor(cx - rx - 1)), int(math.ceil(cx + rx + 1))):
            v = (y + 0.5 - cy) / ry
            w = rx * (1 - 0.16 * max(0.0, -v)) * (1 + 0.03 * max(0.0, v))
            u = (x + 0.5 - cx) / w
            if u * u + v * v <= 1.0:
                out[(x, y)] = (u, v)
    return out


def egg_colour(u, v):
    """Soft turquoise shading lit from the upper left, a gentle sheen, a warm bounce from the
    nest along the bottom."""
    nz = math.sqrt(max(0.0, 1 - u * u - v * v))
    lam = max(0.0, -0.5 * u - 0.6 * v + 0.62 * nz)
    step = 2.6 + 6.2 * lam
    c = hexof('sp_robin_egg', step)
    if lam > 0.97:
        c = hexof('sp_robin_egg', 9.6)
    if v > 0.5:
        c = mix(c, hexof('sp_robin_nest', 5.0), 0.18 * (v - 0.5) / 0.5)
    return c


def draw_egg(f, nest, e, S):
    cx, cy = nest.cx + e[0] * S, nest.cy + e[1] * S
    for (x, y), (u, v) in egg_shape(cx, cy, e[2] * S, e[3] * S).items():
        put(f, x, y, egg_colour(u, v))


def crack_line(px, S):
    """The crack's row at each column of the front egg: a zigzag across its upper third."""
    zig = [0, -1, 0, 1, 1, 0, -1, -1, 0, 1, 0, -1, 0, 1, 1, 0]
    return {x: zig[(x * 3 // max(1, int(round(S * 2)))) % len(zig)] for x in px}


# Chick sprites, the head in profile facing left toward the light, beak closed and open.
# H lit skin, h skin, s shade, d deep shade, E the closed eye, w wisps of down, Y/y/f the
# beak's yellow flanges (lit, deeper, the corner), o/O the warm gape.
CHICK_FACE = {
    'closed': [".....w.w..",
               "....hHHh..",
               "...hHHHhhs",
               "..YhEEhhhs",
               "YYyfhhhhss",
               ".yyfhhhsd.",
               "...hhhsd..",
               "...hhssd.."],
    'open':   [".....w.w..",
               "Y...hHHh..",
               "Yy.hHHHhhs",
               "oOyhEEhhhs",
               "oOOfhhhhss",
               "yyyfhhhsd.",
               "...hhhsd..",
               "...hhssd.."],
}
CHICK_ART = {
    'closed': [".......w.w.w....",
               "......hHHHHh....",
               ".....hHHHHHhhs..",
               "....hHHHHhhhhss.",
               "....hHHhhhhhhss.",
               "...YhhEEEhhhhhss",
               "..YYyhhEhhhhhhss",
               "YYYYyfhhhhhhhssd",
               ".yyyyfhhhhhhhssd",
               "...yyfhhhhhhssd.",
               "....hhhhhhhssdd.",
               "....hhhhhhsssd..",
               "....hhhhhsssdd.."],
    'open':   [".......w.w.w....",
               "Y.....hHHHHh....",
               "YY...hHHHHHhhs..",
               ".Yy.hHHHHhhhhss.",
               "oOyy.HHhhhhhhss.",
               "oOOyfhEEEhhhhhss",
               "ooOOfhhEhhhhhhss",
               "yyyyyfhhhhhhhssd",
               ".yyyyfhhhhhhhssd",
               "...yyfhhhhhhssd.",
               "....hhhhhhhssdd.",
               "....hhhhhhsssdd.",
               "....hhhhhsssdd.."],
}

# The story, frame by frame: crack (0, half, full), how far the cap is lifted (rows) and
# shifted (columns), how far the chick's head has risen (rows) and whether its beak is open.
STORY = [
    (0.0, 0, 0, 0, 0), (0.0, 0, 0, 0, 0), (0.0, 0, 0, 0, 0),     # the eggs rest
    (0.5, 0, 0, 0, 0), (1.0, 0, 0, 0, 0),                        # a hairline crack fades in
    (1.0, 1, 0, 0, 0), (1.0, 1, 0, 0, 0),                        # the cap lifts a pixel
    (1.0, 3, 0, 3, 0), (1.0, 3, 0, 3, 0),                        # the head pushes up under it
    (1.0, 5, 1, 5, 0), (1.0, 5, 1, 5, 0),                        # out, wearing the cap
    (1.0, 5, 1, 5, 1), (1.0, 5, 1, 5, 1), (1.0, 5, 1, 5, 1),     # the beak opens once, held
    (1.0, 5, 1, 5, 0), (1.0, 5, 1, 5, 0),
    (1.0, 3, 0, 3, 0), (1.0, 3, 0, 3, 0),                        # it tucks back down
    (1.0, 0, 0, 0, 0), (0.5, 0, 0, 0, 0),                        # the cap settles, the crack fades
]


def story_egg(f, nest, L, k):
    """The front egg at frame k: whole, cracked, its cap lifted, or the chick out under it."""
    S = L['S']
    crack, lift, shift, rise, beak = STORY[k]
    e = L['front']
    cx, cy, rx, ry = nest.cx + e[0] * S, nest.cy + e[1] * S, e[2] * S, e[3] * S
    shape = egg_shape(cx, cy, rx, ry)
    cols = sorted({x for (x, _) in shape})
    zig = crack_line(cols, S)
    base = int(round(cy - ry * 0.32))
    cr = {x: base + zig[x] for x in cols}
    lift, shift, rise = int(round(lift * S)), int(round(shift * S)), int(round(rise * S))
    upper = {p: uv for p, uv in shape.items() if p[1] < cr[p[0]]}
    lower = {p: uv for p, uv in shape.items() if p[1] >= cr[p[0]]}
    opened = lift > 0
    # inside the egg, where the cap has lifted: the chick's shadowed down
    if opened:
        for (x, y) in upper:
            put(f, x, y, CHICK['d'])
    # the chick's head, risen `rise` rows above where it lay
    if rise > 0:
        spr = (CHICK_ART if S > 1.2 else CHICK_FACE)['open' if beak else 'closed']
        w, h = len(spr[0]), len(spr)
        hx = int(round(cx)) - w // 2 - (1 if S <= 1.2 else 2)
        hy = base - rise - 1
        for j, row in enumerate(spr):
            for i, ch in enumerate(row):
                if ch in CHICK:
                    put(f, hx + i, hy + j, CHICK[ch])
    # the cap, lifted and shifted
    for (x, y), (u, v) in upper.items():
        put(f, x + shift, y - lift, egg_colour(u, v))
    # the lower shell, its broken edge showing the shell's white inside when the cap is off
    for (x, y), (u, v) in lower.items():
        c = egg_colour(u, v)
        if y == cr[x]:
            if opened:
                c = INNER_SHELL
            elif crack:
                c = mix(c, CRACK, 0.5 if crack < 1 else 0.9)
        put(f, x, y, c)
    # where the zigzag steps, the crack joins up with a vertical pixel
    if crack and not opened:
        for x in cols[1:]:
            if x - 1 in cr and cr[x - 1] != cr[x] and (x, min(cr[x], cr[x - 1])) in shape:
                q = (x, min(cr[x], cr[x - 1]))
                if q[1] < cr[x]:
                    put(f, *q, mix(egg_colour(*shape[q]), CRACK, 0.5 if crack < 1 else 0.9))


# ---- the picture

def compose(L, art, k, sway, back_fn):
    nest = Nest(L)
    f = {}
    bokeh(f, L, back_fn)
    for pts, r0, r1, seed in L['limbs']:
        stroke(f, pts, r0, r1, seed)
    for (cx, cy, r, seed) in L['clusters']:
        cluster(f, cx, cy, r, seed)
    for i, (cx, cy, r, seed, off) in enumerate(L['sway']):
        cluster(f, cx, cy, r, seed, dx=sway[i][k])
    nest.back(f)
    for e in L['eggs']:
        draw_egg(f, nest, e, L['S'])
    story_egg(f, nest, L, k)
    nest.front(f)
    for pts, r0, r1, seed in L['front_limbs']:
        stroke(f, pts, r0, r1, seed)
    for (cx, cy, r, seed) in L['front_clusters']:
        cluster(f, cx, cy, r, seed)
    return f


def paint(v):
    L = ART if v.art else FACE
    n = v.n
    glow_at = (50, 10, 22, '#FFF6DC') if v.art else None
    sk.sky(v, STOPS, glow_at=glow_at)
    back_fn = lambda x, y: v.back.get(x, y)[1]                       # noqa: E731
    sway = [sk.glide(n, 1, cycles=1, offset=off, speed_ms=SPEED) for (*_, off) in L['sway']]
    frames = [compose(L, v.art, k, sway, back_fn) for k in range(n)]

    def keep(x, y):
        if not v.art and sk.near_calm(x, y):
            return False
        return (x, y) not in frames[0] or frames[0][(x, y)] == back_fn(x, y)

    parts = [sk.particle_path(s, x, y, legs, PETAL, PETAL_EDGE, size=(1.7, 1.0), fade=2, sway=(0.35, 12))
             for (s, x, y, legs) in L['petals']]
    pf, lit = sk.drift_frames(parts, n, keep)
    bad = sk.spacing_problems(lit, n)
    if bad:
        raise ValueError(f"{'art' if v.art else 'face'}: petals break the spacing rule: {bad[:6]}")
    out = []
    for k in range(n):
        f = {p: c for p, c in frames[k].items() if v.free(*p)}
        out.append(sk.lay(f, pf[k], behind=back_fn))
    # a pixel the frames leave to the sky in some frames and not others gets the sky's colour
    keys = set().union(*out)
    for f in out:
        for p in keys:
            if p not in f:
                f[p] = back_fn(*p)
    sk.press(v, out, 'nest', role='anim')


if __name__ == '__main__':
    sk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    sk.review(SLUG, face_keys=(0, 5, 7, 10, 13, 17), art_keys=(0, 5, 7, 10, 13, 17))
    sk.crop_view(SLUG, (16, 28, 48, 50), range(0, 20), 'face', scale=6, name='crop-face.png')
    sk.crop_view(SLUG, (10, 16, 54, 52), range(0, 20, 2), 'art', scale=6, name='crop-art.png')
