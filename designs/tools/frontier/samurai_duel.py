"""samurai-duel: Duel in the Grass, Film II: Frontier and Adventure (2027-04-05).

The picture. A field of tall pampas grass at sundown, seen from within it. The sky is a
deep red-orange, wine-dark overhead, and a large pale sun stands low on a far ridge
between two swordsmen who face each other across the field, thigh-deep in the grass,
dark against the light with a hot rim along the edges that face it. On the left a man in
a wide shallow straw hat, a dark jacket and wide trousers, his hand on the hilt of the
sheathed sword at his hip, the scabbard angled out behind him. On the right a bareheaded
man with his hair tied up in a topknot and a red cloth band whose ends trail in the wind,
his sword drawn but held low in both hands, its point toward the grass. Nothing has
happened yet: this is the stillness before. The grass's feathery plumes, lit from behind,
stand above the field in clumps: a hazy line of small ones along the ridge, a few behind
the men, and tall clumps close to us at the panel's edges and between them. Thin bars of
cloud cross the sun. No crest, mark or letter anywhere; generic dress, no film's figures
or shot.

The loop, 48 frames at 200 ms (9.6 s), calm and seamless. The wind blows left to right.
A gust crosses the field once a loop, left to right: each clump's plumes bend a pixel
downwind at their tips as it passes, hold, and rise again, so the wave is seen travelling
across the field and no pixel blinks. The right man's headband ends and the left man's
sleeve stir a pixel in held poses. A few pale petals drift across at sub-pixel speed,
spaced so no pixel lights twice in quick succession. The men stand still.

The face. The clock and date sit on the wine-dark sky over x 12-52, y 4-24, which is
still. The ridge, the sun, the men and the field sit below row 26; only the tall clumps
at the panel's edges (x 0-9, 55-63) rise higher.

The art version is the same moment closer in: a bigger sun, taller men, and long thin
bars of cloud across the whole sky.

Helpers of this design that the kit could take: plume() (a curved, feathered, anti-aliased
stalk drawn at sub-pixel places, for grass, reeds and banners' tassels) and draw_backlit()
(a figure's silhouette with its rim on the side facing the light, worked out from the
sprite's own edges).
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frontier_kit as fk  # noqa: E402
from frontier_kit import N, mix, noise  # noqa: E402

SLUG = 'samurai-duel'
FRAMES = 48
SPEED = 200
META = {"title": "Duel in the Grass", "category": "creative",
        "description": "Two swordsmen face each other across a field of wind-blown pampas grass under a "
                       "deep red sky and a low pale sun. #samurai #film #pixelart"}

# ---- the sky: the kit's sunset pushed redder

# Each stop of SKY_SUNSET mixed toward red: the violet zenith to wine, the plum behind the
# text to crimson (as deep as the kit's, for the clock's contrast), the fire orange and
# gold horizon to a hot red-orange.
REDDEN = {0: ('#2A0612', 0.75), 10: ('#3C0816', 0.75), 25: ('#7A1020', 0.65), 31: ('#C01A1E', 0.45),
          40: ('#E0301C', 0.4), 50: ('#F04A1C', 0.4), 63: ('#F86A24', 0.45)}
STOPS = [(y, mix(c, *REDDEN[y])) for y, c in fk.SKY_SUNSET]

# The sun's centre and radius in each version (False: the face, True: the art version).
SUN = {False: (32.5, 41.0, 9.5), True: (32.5, 37.5, 14.5)}
HORIZON = 46            # the back of the field
SUN_CORE = '#FFF6E0'
SUN_EDGE = '#FFD9A0'
GLOW = '#FF9A4E'
CLOUD = '#7E1426'
CLOUD_LIT = '#F07040'


def sky_glow(art):
    sx, sy, r = SUN[art]
    # on the face the glow stays below row 26, clear of the text
    return (sx, sy, r * 2.1 if art else 18.0, GLOW)


def sky_at(x, y, art):
    """The sky's colour at (x, y), the sun's glow in it: what fk.sky() paints."""
    c = fk.sky_colour(STOPS, y)
    gx, gy, gr, gc = sky_glow(art)
    d = math.hypot(x - gx, (y - gy) * 1.3)
    if d < gr:
        c = mix(c, gc, 0.75 * (1 - d / gr) ** 1.6)
    return c


# ---- the sun, the clouds, the far ridges

def sun(f, art):
    """The pale disc, a little warmer at its rim, crossed by thin bars of cloud."""
    sx, sy, r = SUN[art]
    for y in range(int(sy - r - 1), int(sy + r + 2)):
        for x in range(int(sx - r - 1), int(sx + r + 2)):
            d = math.hypot(x + 0.5 - sx, y + 0.5 - sy) / r
            if d <= 1.0:
                f[(x, y)] = mix(SUN_CORE, SUN_EDGE, d ** 2.5)
            elif d <= 1.0 + 0.9 / r:
                f[(x, y)] = mix(sky_at(x, y, art), SUN_EDGE, 0.45)
    bars = ((-0.5, 0.55), (-0.12, 0.95), (0.22, 0.7)) if art else ((-0.28, 0.8), (0.12, 0.6))
    for (fy, half) in bars:
        y = int(round(sy + fy * r))
        x0, x1 = sx - (half + 0.55) * r, sx + (half + 0.3) * r
        for x in range(int(x0), int(x1) + 1):
            t = min(1.0, max(0.0, (x - x0) / max(1, x1 - x0)))
            a = math.sin(math.pi * t) ** 0.6
            under = f.get((x, y)) or sky_at(x, y, art)
            f[(x, y)] = mix(under, CLOUD, 0.8 * a)
            below = f.get((x, y + 1)) or sky_at(x, y + 1, art)
            if a > 0.4:
                f[(x, y + 1)] = mix(below, CLOUD_LIT, 0.3 * a)


def clouds(f):
    """Art only: long thin streaks of cloud across the upper sky, thickest in the middle and
    tapering at both ends, wine-dark on top and lit hot underneath, the more so nearer the sun."""
    for (x0, y, ln, thick) in ((-8, 7, 34, 2), (34, 4, 36, 1), (10, 12, 22, 1), (40, 14, 30, 2), (-4, 19, 18, 1),
                               (50, 22, 16, 1)):
        for i in range(ln):
            x = x0 + i
            if not 0 <= x < N:
                continue
            u = (i + 0.5) / ln
            a = math.sin(math.pi * u) ** 0.5
            rows = thick if 0.2 < u < 0.8 else 1
            step = 1 if u > 0.65 else 0          # the streak steps up a row toward its downwind end
            for j in range(rows):
                yy = y - step - j
                f[(x, yy)] = mix(sky_at(x, yy, True), '#3A0A1C', (0.7 if j == 0 else 0.45) * a)
            near_sun = max(0.0, 1 - abs(x - SUN[True][0]) / 40.0)
            yy = y - step + 1
            f[(x, yy)] = mix(sky_at(x, yy, True), '#FF7A44', (0.15 + 0.3 * near_sun) * a)


def ridges(f, art):
    """Two low ridges at the horizon, hazy in the glow: the sun stands on the nearer."""
    for x in range(N):
        far = 42.0 + 1.5 * math.sin(x / 9.0 + 1.0) + 0.7 * math.sin(x / 4.0)
        near = 44.0 + 1.0 * math.sin(x / 13.0 + 2.5) + 0.5 * math.sin(x / 5.0)
        for y in range(int(round(far)), HORIZON + 1):
            f[(x, y)] = mix('#7A1428', sky_at(x, y, art), 0.5)
        for y in range(int(round(near)), HORIZON + 1):
            f[(x, y)] = mix('#4E0E22', sky_at(x, y, art), 0.3)


# ---- the field

def field_colour(x, y, art):
    """The grass mass: warm and hazy at the back where the low sun catches its tops, deeper
    and redder toward us, with faint upright blades."""
    t = (y - HORIZON) / (N - 1 - HORIZON)
    sx = SUN[art][0]
    lit = max(0.0, 1 - abs(x - sx) / 24.0) ** 1.5 * max(0.0, 1 - t * 2.5)
    c = mix('#8E2834', '#220A18', min(1.0, t ** 0.8 * 1.2))
    c = mix(c, '#E0703C', 0.5 * lit)
    blade = noise(x, y // 5 + (x % 3), 5) - 0.5
    return mix(c, '#12060E' if blade < 0 else '#B44A36', min(0.3, abs(blade) * 0.45))


def field(f, art):
    for x in range(N):
        top = HORIZON + (1 if noise(x, 0, 7) < 0.4 else 0)
        for y in range(top, N):
            f[(x, y)] = field_colour(x, y, art)
        if noise(x, 1, 8) > 0.5:
            f[(x, top - 1)] = mix(field_colour(x, top, art), sky_at(x, top - 1, art), 0.35)


def _hash(x, seed):
    """A fixed pseudo-random number in 0..1 for column x."""
    return ((x * 73856093) ^ (seed * 19349663)) % 1000 / 1000.0


def near_top(x):
    return 55 + int(round(0.9 * math.sin(x / 7.0 + 1.3) + 0.8 * math.sin(x / 3.3)))


def near_grass(f, art):
    """The grass in front of the men: a darker band from about row 55, its top edge lit by
    the sun behind, with thin blades standing up out of it here and there, leaning downwind."""
    for x in range(N):
        top = near_top(x)
        for y in range(top, N):
            t = (y - top) / max(1, N - 1 - top)
            blade = noise(x, y // 4 + (x % 2), 11) - 0.5
            c = mix('#561A28', '#180812', t ** 0.8)
            f[(x, y)] = mix(c, '#0E040C' if blade < 0 else '#9A3C34', min(0.3, abs(blade) * 0.45))
        f[(x, top)] = mix(f[(x, top)], '#E06A3C', 0.4)
        h = _hash(x, 3)
        if h > 0.55:
            tall = 1 + int((h - 0.55) / 0.45 * 4)
            for i in range(1, tall + 1):
                q = (x + (1 if i >= 3 else 0), top - i)
                under = f.get(q) or sky_at(q[0], q[1], art)
                f[q] = mix(under, '#C85A3C' if i < tall else '#F08A50', 0.75)


# ---- pampas plumes: curved feathered stalks drawn at sub-pixel places

SS = 4      # supersampling: each panel pixel is SS x SS samples


def plume(bx, by, height, lean, head, width, bend=0.0, stem_w=0.35):
    """Coverage of one plume: a stalk from its foot (bx, by) rising `height` px and curving
    `lean` px downwind at its tip (more as it rises), its top `head` px a feathered head up
    to `width` px across, widest a third of the way up and tapering to a fine tip. bend: how
    far the gust pushes the tip further downwind (it moves the top of the stalk most and the
    foot not at all). Returns (stem, head): two N x N coverage arrays, 0..1."""
    G = N * SS
    stem = np.zeros((G, G), bool)
    hd = np.zeros((G, G), bool)
    steps = int(height * SS * 2) + 2
    yy, xx = np.mgrid[0:G, 0:G]
    for i in range(steps + 1):
        s = i / steps
        x = bx + (lean + bend) * s * s
        y = by - height * s
        u = (s * height - (height - head)) / head          # 0 at the head's foot, 1 at its tip
        if u >= 0:
            r = width / 2 * (0.55 + 0.45 * u / 0.33 if u < 0.33 else 1.0 - 0.85 * (u - 0.33) / 0.67)
            target = hd
        else:
            r = stem_w / 2
            target = stem
        r = max(r, 0.18)
        cx, cy, rr = x * SS, y * SS, r * SS
        x0, x1 = int(max(0, cx - rr - 1)), int(min(G, cx + rr + 2))
        y0, y1 = int(max(0, cy - rr - 1)), int(min(G, cy + rr + 2))
        if x0 >= x1 or y0 >= y1:
            continue
        sub = (xx[y0:y1, x0:x1] + 0.5 - cx) ** 2 + (yy[y0:y1, x0:x1] + 0.5 - cy) ** 2 <= rr * rr
        target[y0:y1, x0:x1] |= sub
    stem &= ~hd

    def pool(a):
        return a.reshape(N, SS, N, SS).mean(axis=(1, 3))
    return pool(stem), pool(hd)


class Clump:
    """A clump of plumes rising from one foot, bending together when the gust reaches it.
    stalks: (dx, height, lean, head, width) for each, dx its foot's offset. depth: 0 far
    (hazy, faded toward the sky), 1 behind the men, 2 close to us."""

    def __init__(self, x, y, stalks, depth):
        self.x, self.y, self.stalks, self.depth = x, y, stalks, depth
        self._cov = {}

    def coverage(self, bent):
        if bent not in self._cov:
            st = np.zeros((N, N))
            hd = np.zeros((N, N))
            for (dx, h, lean, head, w) in self.stalks:
                a, b = plume(self.x + dx, self.y, h, lean, head, w, bend=bent * (1.0 if h > 6 else 0.8))
                st = np.maximum(st, a)
                hd = np.maximum(hd, b)
            self._cov[bent] = (st, hd)
        return self._cov[bent]


def head_colour(x, y, art, depth):
    """A plume lit from behind: pale gold where the sun is behind it, rose further off; far
    plumes faded toward the haze."""
    sx, sy, r = SUN[art]
    near_sun = max(0.0, 1 - math.hypot(x - sx, (y - sy) * 0.8) / 34.0)
    c = mix('#D88A74', '#FFE6BC', near_sun ** 0.8)
    if depth == 0:
        c = mix(c, sky_at(x, y, art), 0.35)
    return c


STEM = {0: '#6A1A2A', 1: '#4A1222', 2: '#2E0C18'}


def lay_clump(f, clump, bent, art):
    """Lay a clump over a composed frame: its stalks dark, its heads pale, each pixel mixed
    over what is there by how much the plume covers it (quantised, so a pixel holds a level)."""
    st, hd = clump.coverage(bent)
    ys, xs = np.nonzero((st > 0) | (hd > 0))
    for y, x in zip(ys, xs):
        q = (int(x), int(y))
        under = f.get(q) or sky_at(q[0], q[1], art)
        c = under
        a = round(min(1.0, st[y, x] * 1.6) * 4) / 4
        if a:
            c = mix(c, STEM[clump.depth], a * 0.85)
        a = round(min(1.0, hd[y, x] * 1.5) * 4) / 4
        if a:
            c = mix(c, head_colour(q[0], q[1], art, clump.depth), a)
        f[q] = c


def clumps(art):
    """Back to front: small plumes along the ridge, a few clumps behind the men, then tall
    clumps near us at the edges and a low one between the men."""
    far = []
    for i, x in enumerate((2, 7, 12, 16, 22, 27, 30, 35, 39, 44, 49, 53, 58, 62)):
        h = 3 + (i * 7) % 3
        far.append(Clump(x, HORIZON + 2 + (i % 2), [(0, h, 0.6, 2, 1.0)], 0))
    mid = [Clump(x, y, st, 1) for (x, y, st) in (
        (25, 53, [(0, 9, 1.0, 4, 1.4), (2, 7, 1.2, 3, 1.2)]),
        (38, 53, [(0, 8, 1.0, 4, 1.4), (-2, 6, 0.8, 3, 1.2)]),
        (56, 53, [(0, 10, 1.2, 4, 1.5)]),
    )]
    if art:
        near = [Clump(x, y, st, 2) for (x, y, st) in (
            (0, 66, [(0, 40, 2.0, 9, 2.6), (2, 34, 2.4, 8, 2.4), (4, 26, 1.8, 7, 2.2), (-1, 22, 1.5, 6, 2.0)]),
            (61, 66, [(0, 44, 2.0, 10, 2.6), (-2, 36, 1.8, 8, 2.4), (2, 30, 1.6, 7, 2.2), (-3, 24, 1.4, 6, 2.0)]),
            (27, 66, [(0, 14, 1.6, 6, 2.2), (3, 11, 1.8, 5, 2.0), (-3, 10, 1.2, 5, 1.8)]),
        )]
    else:
        near = [Clump(x, y, st, 2) for (x, y, st) in (
            (0, 66, [(0, 46, 2.0, 9, 2.6), (2, 38, 2.4, 8, 2.4), (4, 28, 1.8, 7, 2.2), (-1, 24, 1.5, 6, 2.0)]),
            (61, 66, [(0, 50, 2.0, 10, 2.6), (-2, 40, 1.8, 8, 2.4), (2, 32, 1.6, 7, 2.2), (-3, 26, 1.4, 6, 2.0)]),
            (27, 66, [(0, 13, 1.6, 6, 2.2), (3, 10, 1.8, 5, 2.0), (-3, 9, 1.2, 5, 1.8)]),
        )]
    return far + mid, near


GUST_HOLD = 10      # frames each clump stays bent while the gust passes (2 s)


def gust_start(clump, n):
    """The frame the gust reaches a clump: it crosses the field left to right once a loop,
    a little later in the near grass than the far."""
    return int(round((clump.x / 64.0 * 0.75 + 0.05 * clump.depth) * n)) % n


def clump_poses(cl, n):
    start = gust_start(cl, n)
    return fk.held(n, [1, 0], [GUST_HOLD, n - GUST_HOLD], offset=start, speed_ms=SPEED)


# ---- the men, dark against the light with a hot rim

# H straw hat, A hair, F skin, J jacket, j a fold in it (an arm against the body), O sash,
# P trousers, p a fold in them, B scabbard and hilt, L blade, W headband cloth.
FACE_LEFT = [
    ".........HH.........",
    ".......HHHHHH.......",
    ".....HHHHHHHHHH.....",
    "..HHHHHHHHHHHHHHHH..",
    "......AAFFF.........",
    "......AAFFFF........",
    ".......AFFF.........",
    "........FF..........",
    "......JJJJJ.........",
    ".....JJJJJJJ........",
    "....JJJJJJJJJ.......",
    "....JJJJJJJJJJ......",
    "....JJJJJJJJjJJ.....",
    "....JJJJJJJJJjJ.....",
    "....JJJJJJJJJjJ.....",
    "....JJJJJJJJJJFF.B..",
    "...JJJJJJJJJJJFFB...",
    "..BOOOOOOOOOOOBB....",
    ".B..PPPPPPPPPP......",
    "B...PPPPPPPPPPP.....",
    "...PPPPPPPPPPPPP....",
    "...PPPPPPPpPPPPP....",
    "..PPPPPPPPpPPPPPP...",
    "..PPPPPPP..PPPPPP...",
    ".PPPPPPP....PPPPPP..",
    ".PPPPPP.....PPPPPP..",
    "PPPPPP.......PPPPPP.",
    "PPPPP.........PPPPP.",
    "PPPP..........PPPPP.",
    "PPPP...........PPPP.",
]
FACE_RIGHT = [
    "...........AA.........",
    "..........AAAWW.......",
    ".........AAAAA.WWW....",
    "........AAAAAAA..W....",
    "........FAAAAAAA......",
    ".......FFFFAAAAA......",
    "........FFFFAAA.......",
    ".........FFFA.........",
    "..........FF..........",
    "........JJJJJ.........",
    ".......JJJJJJJ........",
    "......JJJJJJJJJ.......",
    "......JjJJJJJJJJ......",
    "......JjJJJJJJJJ......",
    "......jJJJJJJJJJ......",
    ".....FJJJJJJJJJJ......",
    "....BFFJJJJJJJJJ......",
    "....LOOOOOOOOOOO......",
    "...L..PPPPPPPPPP......",
    "...L..PPPPPPPPPPP.....",
    "..L..PPPPPPPPPPPPP....",
    "..L..PPPPPPpPPPPPP....",
    ".L..PPPPPPPpPPPPPPP...",
    ".L..PPPPPP..PPPPPPP...",
    "L..PPPPPP....PPPPPPP..",
    "L..PPPPPP.....PPPPPP..",
    "..PPPPPP.......PPPPPP.",
    "..PPPPP.........PPPPP.",
    ".PPPPP..........PPPPP.",
    ".PPPP............PPPP.",
]
# pose 1: the wind lifts the left man's front sleeve and the right man's band ends
FACE_LEFT_WIND = {'+': {(15, 12): 'J', (15, 13): 'J'}, '-': set()}
FACE_RIGHT_WIND = {'+': {(18, 2): 'W'}, '-': {(17, 3)}}

FACE_AT = {'left': (4, 27), 'right': (40, 27)}

ART_LEFT = [
    "...........HHH............",
    ".........HHHHHHH..........",
    ".......HHHHHHHHHHH........",
    ".....HHHHHHHHHHHHHHH......",
    "..HHHHHHHHHHHHHHHHHHHHH...",
    "...HHHHHHHHHHHHHHHHHHH....",
    "........AAAFFFF...........",
    "........AAAFFFFF..........",
    "........AAAFFFF...........",
    ".........AAFFF............",
    "...........FFF............",
    ".........JJJJJJ...........",
    "........JJJJJJJJ..........",
    ".......JJJJJJJJJJ.........",
    "......JJJJJJJJJJJJ........",
    "......JJJJJJJJJJJJJ.......",
    "......JJJJJJJJJJjJJJ......",
    "......JJJJJJJJJJJjJJ......",
    "......JJJJJJJJJJJjJJ......",
    "......JJJJJJJJJJJJjJ......",
    "......JJJJJJJJJJJJJFF..B..",
    ".....JJJJJJJJJJJJJFFFB....",
    ".....JJJJJJJJJJJJJFFB.....",
    "...BBOOOOOOOOOOOOOOB......",
    "..B...PPPPPPPPPPPPP.......",
    ".B....PPPPPPPPPPPPPP......",
    "B....PPPPPPPPPPPPPPP......",
    ".....PPPPPPPPpPPPPPPP.....",
    "....PPPPPPPPPpPPPPPPP.....",
    "....PPPPPPPPPpPPPPPPPP....",
    "...PPPPPPPPP..PPPPPPPP....",
    "...PPPPPPPP....PPPPPPPP...",
    "..PPPPPPPP......PPPPPPP...",
    "..PPPPPPP........PPPPPPP..",
    ".PPPPPPP.........PPPPPPP..",
    ".PPPPPP...........PPPPPP..",
    "PPPPPP............PPPPPPP.",
    "PPPPP..............PPPPPP.",
]
ART_RIGHT = [
    "..............AAA...........",
    ".............AAAAWW.........",
    "............AAAAA.WWW.......",
    "...........AAAAAAA...WW.....",
    "..........AAAAAAAAA.........",
    ".........FAAAAAAAAA.........",
    "........FFFFAAAAAAA.........",
    ".......FFFFFAAAAAA..........",
    "........FFFFFAAAA...........",
    ".........FFFFAA.............",
    "...........FFF..............",
    "..........JJJJJJ............",
    ".........JJJJJJJJ...........",
    "........JJJJJJJJJJ..........",
    ".......JJJJJJJJJJJJ.........",
    ".......JJJJJJJJJJJJJ........",
    ".......JjJJJJJJJJJJJ........",
    ".......JjJJJJJJJJJJJ........",
    ".......jJJJJJJJJJJJJ........",
    "......JjJJJJJJJJJJJJ........",
    "......FJJJJJJJJJJJJJ........",
    ".....BFFJJJJJJJJJJJJ........",
    "....BFFFJJJJJJJJJJJJ........",
    "....LBOOOOOOOOOOOOOO........",
    "...LL..PPPPPPPPPPPPP........",
    "...L...PPPPPPPPPPPPPP.......",
    "..LL..PPPPPPPPPPPPPPP.......",
    "..L...PPPPPPPPpPPPPPPP......",
    ".LL..PPPPPPPPPpPPPPPPP......",
    ".L...PPPPPPPPPpPPPPPPPP.....",
    "LL..PPPPPPPPP..PPPPPPPP.....",
    "L...PPPPPPPP....PPPPPPPP....",
    "...PPPPPPPP......PPPPPPP....",
    "...PPPPPPP........PPPPPPP...",
    "..PPPPPPP.........PPPPPPP...",
    "..PPPPPP...........PPPPPP...",
    ".PPPPPP............PPPPPPP..",
    ".PPPPP..............PPPPPP..",
]
ART_LEFT_WIND = {'+': {(20, 16): 'J', (20, 17): 'J'}, '-': set()}
ART_RIGHT_WIND = {'+': {(21, 2): 'W', (22, 2): 'W'}, '-': {(21, 3), (22, 3)}}
ART_AT = {'left': (1, 20), 'right': (36, 20)}

LEFT_COLOURS = {'H': ('#3E2016', '#F4AC5C'), 'A': ('#140A10', '#8A3A30'), 'F': ('#44201E', '#EE9462'),
                'J': ('#1C1426', '#B85A4A'), 'j': ('#120C1A', '#B85A4A'), 'O': ('#4A1420', '#D0603E'),
                'P': ('#221626', '#A04E44'), 'p': ('#160E1A', '#A04E44'), 'B': ('#0E080A', '#904636'),
                'L': ('#D8B8AC', '#FFF0DC'), 'W': ('#8A1A20', '#F87050')}
RIGHT_COLOURS = dict(LEFT_COLOURS, J=('#30141A', '#D8663C'), j=('#200C12', '#D8663C'),
                     P=('#1E121C', '#A85040'), p=('#140A12', '#A85040'))


def figure_pixels(rows, at, wind, pose):
    x0, y0 = at
    px = {(x0 + i, y0 + j): ch for j, row in enumerate(rows) for i, ch in enumerate(row) if ch != '.'}
    if pose:
        for (i, j), ch in wind['+'].items():
            px[(x0 + i, y0 + j)] = ch
        for (i, j) in wind['-']:
            px.pop((x0 + i, y0 + j), None)
    return px


def draw_backlit(f, px, colours, toward, behind):
    """A figure against the light: each material dark, the edge facing the sun (toward = +1:
    the sun to its right) in that material's hot rim colour, the tops of its shapes a little
    warmed. Against the sun's bright disc (behind(x, y) light) an edge stays dark, a crisp
    silhouette. The blade catches the sky instead: pale, its upper edge brightest."""
    for (x, y), ch in px.items():
        dark, rim = colours[ch]
        if ch == 'L':
            f[(x, y)] = rim if (x - toward, y) not in px else dark
            continue
        if (x + toward, y) not in px:
            c = rim if fk._luma(f.get((x + toward, y)) or behind(x + toward, y)) < 170 else dark
        elif (x + 2 * toward, y) not in px:
            c = mix(dark, rim, 0.3)
        elif (x, y - 1) not in px:
            c = mix(dark, rim, 0.2)
        else:
            c = dark
        f[(x, y)] = c


# ---- the petals

def petal_paths(n):
    """Four pale petals blown left to right across the low sky and the men, sub-pixel, each
    sinking a little, at evenly spread times and places."""
    out = []
    for (start, x, y, dx, dy, life) in ((0, -1.0, 34.0, 0.82, 0.07, 40), (12, 16.0, 30.0, 0.78, 0.09, 40),
                                        (24, 28.0, 39.0, 0.85, 0.05, 38), (36, 4.0, 44.0, 0.8, 0.08, 40)):
        out.append(fk.particle_path(start, x, y, [(life, dx, dy)], '#FFEEE2', edge='#F0B0A4',
                                    size=(1.5, 1.1), fade=2))
    return out


# ---- the versions

def compose_still(art):
    f = {}
    ridges(f, art)
    sun(f, art)
    if art:
        clouds(f)
    field(f, art)
    return {p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N}


def paint(v):
    n, art = v.n, v.art
    fk.sky(v, STOPS, glow_at=sky_glow(art))
    still = compose_still(art)
    back, front = clumps(art)
    poses = {id(c): clump_poses(c, n) for c in back + front}
    if art:
        lrows, rrows, lwind, rwind, at = ART_LEFT, ART_RIGHT, ART_LEFT_WIND, ART_RIGHT_WIND, ART_AT
    else:
        lrows, rrows, lwind, rwind, at = FACE_LEFT, FACE_RIGHT, FACE_LEFT_WIND, FACE_RIGHT_WIND, FACE_AT
    lat, rat = at['left'], at['right']
    left_pose = fk.held(n, [0, 1], [26, 22], offset=6, speed_ms=SPEED)
    right_pose = fk.held(n, [0, 1], [26, 22], offset=30, speed_ms=SPEED)
    keep = (lambda x, y: True) if art else (lambda x, y: not fk.near_calm(x, y))
    drift, lit = fk.drift_frames(petal_paths(n), n, keep=keep)
    bad = fk.spacing_problems(lit, n)
    if bad:
        raise ValueError(f"{'art' if art else 'face'}: petals break the spacing rule: {bad[:4]}")

    frames = []
    for k in range(n):
        f = dict(still)
        for c in back:
            lay_clump(f, c, poses[id(c)][k], art)
        draw_backlit(f, figure_pixels(lrows, lat, lwind, left_pose[k]), LEFT_COLOURS, 1, lambda x, y: sky_at(x, y, art))
        draw_backlit(f, figure_pixels(rrows, rat, rwind, right_pose[k]), RIGHT_COLOURS, -1, lambda x, y: sky_at(x, y, art))
        near_grass(f, art)
        f = fk.lay(f, drift[k], behind=lambda x, y: sky_at(x, y, art))
        for c in front:
            lay_clump(f, c, poses[id(c)][k], art)
        frames.append({p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N})
    fk.press(v, frames, 'field', role='anim')


if __name__ == '__main__':
    _, problems, code = fk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    print('text on this sky:', fk.text_contrast(skies={'samurai': STOPS}))
    fk.review(SLUG, face_keys=(0, 12, 24, 36), art_keys=(0, 12, 24, 36))
    fk.crop_view(SLUG, (0, 24, 63, 63), (0, 24), 'face', scale=8, name='crop-figures.png')
    fk.crop_view(SLUG, (0, 16, 63, 63), (0, 24), 'art', scale=8, name='crop-figures-art.png')
    fk.crop_view(SLUG, (0, 14, 63, 63), range(0, FRAMES, 4), 'face', scale=3, name='crop-gust.png')
    fk.finish(problems, code)
