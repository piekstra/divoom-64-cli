"""flowers-for-mom: Flowers for Mom, Days to Mark (Mother's Day in the US, 9 May 2027).

A bouquet picked by a child and a parent, in a sky-blue enamel jug on a kitchen table: two big
peonies and a bud, coral and yellow tulips, daisies and a sprig of lilac. A home-made card with a
crayon heart leans on the jug, with a cup of tea, a corner of gingham cloth and the crayons
(and, in the art version, a lopsided pancake). No people, no words.

The loop (48 frames at 200 ms, 9.6 s) is one visit of the morning sun. A window out of view on
the left throws its panes of light on the wall and the table; the patch slides across and swells
and the flowers brighten as it reaches them. The peony bud opens in three steps and a petal of
the big peony drops and settles on the cloth. Then the light eases back, the bud closes, the
petal fades and the peony is whole again. The tea steams all through.

Every pixel of the still picture is a colour with a kind: `wall` and `table` catch the hard-edged
panes of light, `thing` (flowers, jug, cup) a soft one, so nothing in the bouquet is cut by an
edge. Light is a mix from the colour in the cool room to the colour in the sun, in LEVELS steps.

The face leaves x 12-52, y 4-24 as plain wall, with the lilac in the left column and the light
starting under the date. Frames are composed whole, fitted to one palette and calmed, then
pressed into a still scene and one moving layer. The checks, press() and the review views are
copied from carp_streamers.py and calm() from cave_explorer.py (this series has no kit).
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'landscape'))
from night_kit import rgb, hexc, mix, contrast, fit_palette  # noqa: E402
from landkit import DESIGNS  # noqa: E402
from lib import render_frames  # noqa: E402
import paint_kit  # noqa: E402
from paint_kit import N, C, near_calm, finish  # noqa: E402

SLUG = 'flowers-for-mom'
FRAMES = 48
SPEED = 200
META = {"title": "Flowers for Mom", "category": "holiday",
        "description": "Morning sun crosses a kitchen table and a peony opens in a bouquet for Mom, beside a "
                       "hand-drawn card. #mothersday #flowers #pixelart"}

# Clock in deep ink, date in berry, on a pale sage wall.
TEXT = ('#1C2850', '#8A1248')
MIN_TEXT_CONTRAST = 4.5

# The comfort rule: no pixel brightens and dims faster than this; no pixel goes on, off and on
# again (each change >= FLICKER_DELTA luma) in under FLICKER_SECONDS; no more than FLASH_SHARE
# of the panel jumps 20 L* in one step.
MAX_HZ = 2.0
FLICKER_DELTA = 12
FLICKER_SECONDS = 0.5
FLASH_SHARE = 0.05


def luma(c):
    r, g, b = rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


# ---- the light

WALL = '#C3D6BC'               # the wall in the cool room, also behind the clock
COOL = (0.91, 0.92, 0.97)      # what the room's own light does to a colour
SUN_IN, SUN_OUT = (3, 20), (31, 46)     # the frames the sun takes to come and to go
LEVELS = 6                     # steps of light on a thing


def sun(k):
    """How far the sun has come, 0 (a sliver at the left) to 1."""
    return ease((k - SUN_IN[0]) / (SUN_IN[1] - SUN_IN[0])) * (1 - ease((k - SUN_OUT[0]) / (SUN_OUT[1] - SUN_OUT[0])))


def patch(k, art):
    """The patch's left and right edge on the wall's lowest row."""
    s = sun(k)
    return -30 + 21 * s, 3 + (51 if art else 53) * s


# the rows of the patch on the wall: its top, the window's cross bar; and where the table begins
PANES = {False: {'top': 29, 'bar': (99, 99), 'table': 50}, True: {'top': 3, 'bar': (22, 23), 'table': 47}}


def pane(x, y, k, art, soft):
    """The sun at a pixel, 0..1. The patch leans: its upper part lies further right, and on the
    table it spreads toward us. soft: how many pixels its side edges take (1: crisp)."""
    g = PANES[art]
    a, b = patch(k, art)
    if y < g['table']:
        x0 = x - (0.30 if soft <= 1 else 0.10) * (g['table'] - y)
    else:
        x0 = x - 0.55 * (y - g['table'])
    if soft <= 1:
        if y < g['top'] + 0.12 * max(0, x - 20) or g['bar'][0] <= y <= g['bar'][1]:
            return 0.0
        mid = (a + b) / 2
        if abs(x0 - mid) < 1.2:
            return 0.0
        return 1.0 if a <= x0 <= b else 0.0
    return max(0.0, min(1.0, (x0 - a + soft / 2) / soft)) * max(0.0, min(1.0, (b - x0 + soft / 2) / soft))


def cool(c):
    return hexc([v * m for v, m in zip(rgb(c), COOL)])


def warm(c):
    """A colour in the sun: lifted, and a little to gold."""
    r, g, b = rgb(c)
    return hexc([min(255, r * 1.04 + 8), min(255, g * 1.02 + 5), min(255, b * 0.99)])


SUNLIT_WALL = '#FBEAB0'


def lit(c, kind, s):
    if kind == 'wall':
        return mix(c, SUNLIT_WALL, s)
    if kind == 'table':
        return mix(cool(c), warm(hexc([v * 1.10 for v in rgb(c)])), s)
    return mix(cool(c), warm(c), round(s * LEVELS) / LEVELS)


# ---- stamps

def stamp(rows, pal, x0, y0, flip=False):
    """{(x, y): colour} of rows of letters with their top left at (x0, y0)."""
    out = {}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row[::-1] if flip else row):
            if ch not in '. ':
                out[(x0 + i, y0 + j)] = pal[ch]
    return out


PINK = {'o': '#A0245C', 'd': '#D24480', 'p': '#EE74A4', 'l': '#FFA6C6', 'h': '#FFDCE8', 'y': '#FFCE48', 'Y': '#E89A2C',
        'g': '#5CA84C', 'G': '#2F7A40'}
BLUSH = {'o': '#B84A78', 'd': '#E57CA4', 'p': '#FBA4C0', 'l': '#FFC8DA', 'h': '#FFF0F2', 'y': '#FFCE48', 'Y': '#E89A2C',
         'g': '#5CA84C', 'G': '#2F7A40'}


def peony(cx, cy, r, pal, turn=0.0, drop=False):
    """An open peony: broad ruffled petals round a bowl of paler ones, with a golden heart. Each
    petal is dark at its root and light at its rim, with a crease round it. drop: the low left
    petal has fallen."""
    out = {}
    rings = ((7, 0.64, 0.42, 'dpl'), (6, 0.36, 0.30, 'plh'))
    for n, dist, size, tones in rings:
        order = sorted(range(n), key=lambda i: math.sin(turn + 2 * math.pi * i / n))
        for i in order:
            a = turn + 2 * math.pi * i / n + (0.25 if size < 0.4 else 0)
            px, py = cx + dist * r * math.cos(a), cy + 0.90 * dist * r * math.sin(a)
            q = size * r
            if drop and i == FALLEN and size > 0.4:
                continue
            spot, rim = {}, {}
            for y in range(int(py - q - 2), int(py + q + 3)):
                for x in range(int(px - q - 2), int(px + q + 3)):
                    d = math.hypot(x - px, y - py)
                    t = ((x - px) * math.cos(a) + (y - py) * math.sin(a)) / q
                    if d <= q:
                        spot[(x, y)] = pal[tones[2] if t > 0.42 else tones[1] if t > -0.35 else tones[0]]
                    elif d <= q + 0.95:
                        rim[(x, y)] = pal['o' if size > 0.4 else 'd']
            for p, c in rim.items():
                if p in out:
                    out[p] = c
            out.update(spot)
    w = max(1.4, 0.19 * r)
    for y in range(int(cy - 3), int(cy + 4)):
        for x in range(int(cx - 4), int(cx + 5)):
            if math.hypot((x - cx) / 1.25, y - cy) <= w:
                out[(x, y)] = pal['y'] if (x + y) % 2 == 0 or y < cy else pal['Y']
    return out


FALLEN = 3

TULIP = ["l..l..d", "ll.lpdd", "lllppdd", "llpppdo", "llpppdo", "llppddo", "lpppddo", ".lpddo.", "..ooo.."]
TULIP_BIG = ["l...l...d", "ll.ll..dd", "lllllp.dd", "lllpppddo", "llpppppdo", "llpppppdo", "llppppddo", "llppppddo",
             "lpppppddo", ".lpppddo.", "..oooo..."]
CORAL = {'l': '#FF9C7A', 'p': '#F8684C', 'd': '#DA4438', 'o': '#A82C34'}
YELLOW = {'l': '#FFF08C', 'p': '#FFD23C', 'd': '#F2A828', 'o': '#C47A1C'}
DAISY = ["...ww....", ".w.ww.ww.", ".wwvwvww.", "..vyyyv..", "wwwyyYwww", "wwvyYYvww", "..wvwvw..", ".ww.ww.w.",
         ".w..ww..."]
DAISY_SMALL = ["..w.w..", ".wwvww.", "wvyyvww", ".wyYYw.", "wwvYvww", ".wwvww.", "..w.w.."]
WHITE = {'w': '#FFFFFF', 'v': '#CFDCEA', 'y': '#FFCB38', 'Y': '#E8962A'}
BUDS = [
    ["...l...", "..lpd..", ".llpdd.", "llpppdd", "lpppddd", "glppddg", ".gGdGg.", "..GGG.."],
    ["...l.l...", "..lpolp..", ".lppopld.", "llppopldd", "lppplpodd", "lpplppodd", ".gpplpdg.", "..gGdGg..",
     "...GGG..."],
    ["...ll.ll...", ".lllhlhlll.", "lllphhhplld", "llphdhhdppd", "lpdhhdhhpdd", "lppdhhhdppd", ".lpppdhppd.",
     ".gppppppdg.", "..gGppdGg..", "....GGG...."],
]
BUD_OPEN = (17, 21, 25)        # the frames it takes each step open
BUD_CLOSE = (35, 39, 43)       # and each step back


def bud_pose(k):
    return sum(k >= f for f in BUD_OPEN) - sum(k >= f for f in BUD_CLOSE)


def bud(x, y, pose):
    """The bud whose stem ends at (x, y): tight, loosening, a cup, and open."""
    if pose == 3:
        return peony(x, y - 6, 7.4, PINK, 0.35)
    rows = BUDS[pose]
    return stamp(rows, PINK, x - len(rows[0]) // 2, y - len(rows) + 1)


LILAC = {'h': '#E6D2FF', 'l': '#C49CF4', 'p': '#A070DC', 'd': '#7448B4', 'o': '#50308A'}


def lilac(clumps):
    """A lilac's lumpy cone, as clumps (x, y, radius) from its tip to its root: each clump is lit on
    its upper left and dark below, and set with small four-petalled flowers."""
    out = {}
    for n, (cx, cy, q) in enumerate(clumps):
        spot = {(x, y) for y in range(int(cy - q), int(cy + q) + 2) for x in range(int(cx - q), int(cx + q) + 2)
                if math.hypot(x - cx, y - cy) <= q}
        for x, y in spot:
            t = ((x - cx) + 1.4 * (y - cy)) / q
            tones = 'hlp' if t < -0.2 else 'lpd' if t < 0.9 else 'pdo'
            i, j = (x + 2 * (y // 3 % 2)) % 4, y % 3                # crosses in a brick pattern
            out[(x, y)] = LILAC[tones[0] if (i, j) == (1, 1) else tones[1] if i == 1 or (j == 1 and i < 3) else tones[2]]
    return out


LEAF = {'h': '#A8DC6C', 'l': '#6CBC50', 'p': '#459A46', 'd': '#2A7040', 'o': '#1C5036'}


def leaf(a, b, wide, bend=0.0):
    """A pointed leaf from its foot a to its tip b: one half lighter, with a rib."""
    (x0, y0), (x1, y1) = a, b
    long = math.hypot(x1 - x0, y1 - y0)
    out = {}
    for y in range(N):
        for x in range(-2, N + 2):
            u = ((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / long ** 2
            if not -0.02 <= u <= 1.02:
                continue
            v = ((x - x0) * (y1 - y0) - (y - y0) * (x1 - x0)) / long - bend * math.sin(math.pi * u)
            half = wide * math.sin(math.pi * min(1, max(0, 0.12 + 0.88 * u)) ** 0.85)
            if abs(v) <= max(0.5, half):
                out[(x, y)] = LEAF['d' if abs(v) < 0.5 and half > 1.4 else 'l' if v > 0 else 'p']
    return out


def stem(a, b, bend=0.0):
    out = {}
    for i in range(101):
        u = i / 100
        x = a[0] + (b[0] - a[0]) * u + bend * math.sin(math.pi * u)
        y = a[1] + (b[1] - a[1]) * u
        out[(int(round(x)), int(round(y)))] = LEAF['p']
    return out


# ---- the jug, the card and what else is on the table

JUG = {'h': '#E4F6FF', 'l': '#9CD8FA', 'p': '#5CB4EC', 'd': '#3A8CD0', 'o': '#24609E', 'n': '#1E3C74'}
# half the jug's width, row by row from its rim: a flared lip, a neck, a round belly, a foot
JUG_SHAPE = {False: (7, 6, 5, 5, 6, 8, 9, 9, 9, 9, 9, 8, 7, 6, 6),
             True: (7, 6, 5, 5, 5, 6, 7, 8, 9, 9, 10, 10, 9, 9, 8, 7, 6, 6)}


def jug(cx, top, shape):
    """An enamel milk jug: navy rim and foot, a lip to pour from on the right, a loop of a handle on
    the left."""
    out = {}
    # the handle, a loop from the neck to the belly
    for x, y in ((-6, 2), (-7, 1), (-8, 1), (-9, 1), (-10, 2), (-11, 3), (-12, 4), (-12, 5), (-12, 6), (-12, 7),
                 (-11, 8), (-11, 9), (-10, 10), (-9, 10)):
        out[(cx + x, top + y)] = JUG['n']
        out[(cx + x + (1 if 3 <= y <= 9 else 0), top + y + (0 if 3 <= y <= 9 else 1))] = JUG['d']
    for j, half in enumerate(shape):
        for x in range(-half, half + 1):
            u = (x + half) / (2 * half)
            c = 'l' if u < 0.30 else 'p' if u < 0.66 else 'd' if u < 0.90 else 'o'
            if j >= len(shape) - 1 or j == 0:
                c = 'n'
            elif 0.14 < u < 0.28 and 5 <= j <= len(shape) - 6:
                c = 'h'
            out[(cx + x, top + j)] = JUG[c]
    for x, y, c in ((8, 0, 'n'), (9, -1, 'n'), (7, 1, 'd'), (8, 1, 'n'), (6, 2, 'n')):     # the pouring lip
        out[(cx + x, top + y)] = JUG[c]
    return out


CARD = {'c': '#FFF6DC', 's': '#E6D2A4', 'e': '#B89864', 'r': '#E8304C', 'R': '#FF7C88', 'g': '#3C9C4C', 'b': '#3C70D8',
        'y': '#F8B020', 'w': '#FFFFFF'}
# the card's front: a crayon heart, coloured in unevenly, on a wavy line of grass with a small flower
CARD_FRONT = [
    "wwwwwwwwwwwww",
    "wcccccccccccc",
    "wccrrcccrrccc",
    "wcrrRrcrrrrcc",
    "wcrRrrrrRrrcc",
    "wcrrrRrrrrrcc",
    "wccrrrrRrrccc",
    "wcccrrrrrcccc",
    "wccccrrrccccc",
    "wcccccrcccycc",
    "wccccccccyryc",
    "wcccccccccycc",
    "wcgccgcccgccg",
    "wgcggcggcggcc",
    "wcccccccccccc",
]


def card(x0, y0):
    """The card, standing with its top leaned back on the jug: each few rows one pixel nearer it."""
    out = {}
    n = len(CARD_FRONT)
    for j, row in enumerate(CARD_FRONT):
        dx = (j + 1) // 5
        for i, ch in enumerate(row):
            out[(x0 + i + dx, y0 + j)] = CARD[ch]
        out[(x0 + len(row) + dx, y0 + j)] = CARD['s']            # the back leaf, open behind
        out[(x0 + len(row) + 1 + dx, y0 + j)] = CARD['e']
    for i in range(len(CARD_FRONT[0]) + 1):
        out[(x0 + i + n // 5, y0 + n)] = CARD['e']
    return out


CUP = ["..wwwwwwwww...",
       ".wttTTTTtttw..",
       ".wwtttttttwwvv",
       ".wwwwwwwwvvv.v",
       ".wwppwppwvvv.v",
       ".wwppwppwvvvv.",
       "..wwwwwvvvv...",
       "s..wwvvvv..s..",
       "sssssssssssss.",
       ".dddddddddddd."]
CUP_PAL = {'w': '#FFFFFF', 'v': '#C6CFE0', 't': '#B4622C', 'T': '#D88C44', 'p': '#F49AB4', 's': '#F2F2F4', 'd': '#A8AFC6'}

PLATE = ["......eeeee........",
         "...eebbbbbbbee.....",
         ".webbbbyyybbbbee.w.",
         "wwebbbyYYyybbbbekww",
         "wwkebbbyyysbbbekkww",
         "wvwkkeebbbsseekkwvw",
         ".vwwwkkkkksskkwwwv.",
         "..vvwwwwwwwwwwwvv..",
         "....vvvvvvvvvvv...."]
PLATE_PAL = {'k': '#A05C24', 'e': '#D08C3C', 'b': '#F2BC64', 's': '#B86418', 'y': '#FFF3A8', 'Y': '#FFDC60',
             'w': '#FFFFFF', 'v': '#BCC6DC'}
CRAYON = ["...llkllllllkl", "bbbbbkbbbbbbkb", "...ddkddddddkd"]


RED = {'l': '#FF8A7C', 'b': '#EC3C48', 'd': '#B42440', 'k': '#8A1834'}
GREEN = {'l': '#98E078', 'b': '#44B454', 'd': '#26803E', 'k': '#1A5C38'}

CLOTH = {'w': '#F6F4F4', 'm': '#A9BCEC', 'b': '#6C88D8', 'e': '#4C64B4'}


def cloth(corner):
    """The corner of a gingham cloth that covers the table's near left: checks of 3 pixels, white, half
    blue and blue, inside a hem, its side edge running toward us."""
    x1, y0 = corner
    out = {}
    for y in range(y0, N):
        lean = (y - y0) // 2
        for x in range(0, x1 - lean + 1):
            a, b = (x1 - 2 - lean - x) // 3 % 2, (y - y0 - 1) // 3 % 2
            out[(x, y)] = CLOTH['b' if a and b else 'm' if a or b else 'w']
            if x >= x1 - lean - 1 or y == y0:
                out[(x, y)] = CLOTH['w']
        out[(x1 - lean + 1, y)] = WOOD[3]
    return out


WOOD = ('#E9C48C', '#DFB67C', '#C99A62', '#B5834E')


def table_colour(x, y, top):
    """Pale boards running across, their joins closer together further off."""
    if y == top:
        return '#F6DCAC'
    d = y - top
    if d in (5, 12):
        return WOOD[2]
    grain = math.sin(x * 0.23 + d * 2.1) + math.sin(x * 0.11 - d * 1.3)
    return WOOD[1] if grain > 0.75 else WOOD[0]


# ---- where everything stands

PLAN = {
    False: {
        'jug': (22, 46),
        'lilac': [[(7, 22, 2.3), (1, 22, 2.6), (4, 24, 3.0), (6, 18, 3.2), (2, 17, 3.2), (5, 12, 3.4), (3, 8, 2.6), (3, 5, 1.5)]],
        'stems': [((20, 46), (5, 24), -2), ((30, 46), (46, 42), 0)],
        'leaves': [((8, 32), (0, 26), 2.4, 1), ((5, 32), (9, 25), 1.8, 0), ((15, 42), (1, 40), 2.8, -1),
                   ((30, 42), (47, 36), 2.4, 1), ((26, 40), (32, 28), 2.2, 1), ((16, 38), (12, 28), 2.2, 0)],
        'tulips': [(TULIP, CORAL, 18, 28, False), (TULIP, YELLOW, 33, 28, True), (TULIP, YELLOW, 0, 31, False)],
        'peonies': [(14, 39, 7.6, PINK, 0.2, True), (28, 39, 7.2, BLUSH, 0.55, False)],
        'daisies': [(DAISY_SMALL, 18, 41), (DAISY_SMALL, 35, 38)],
        'bud': (46, 41),
        'card': (33, 45),
        'cup': (50, 50),
        'steam': (56, 48, 31),
        'cloth': (19, 55),
        'plate': None,
        'crayons': [(RED, 28, 61)],
        'petal': ((7, 44), (6, 59)),
    },
    True: {
        'jug': (29, 42),
        'lilac': [[(19, 20, 3.4), (9, 22, 3.4), (14, 23, 4.2), (12, 19, 3.0), (16, 15, 4.0), (8, 16, 4.0), (12, 11, 4.2), (7, 8, 3.2), (5, 4, 2.2)]],
        'stems': [((26, 42), (15, 20), -2), ((30, 42), (52, 25), 3), ((29, 42), (29, 8), 0), ((32, 42), (43, 12), 2)],
        'leaves': [((20, 34), (1, 22), 3.4, 1), ((24, 42), (3, 40), 3.2, -1), ((38, 38), (58, 30), 3.0, 1),
                   ((30, 24), (22, 11), 2.8, 1), ((38, 20), (52, 9), 2.6, -1), ((36, 42), (51, 39), 2.8, 1)],
        'tulips': [(TULIP_BIG, CORAL, 25, 4, False), (TULIP_BIG, YELLOW, 38, 7, True), (TULIP_BIG, YELLOW, 3, 25, False),
                   (TULIP, CORAL, 42, 30, True)],
        'peonies': [(20, 29, 10.0, PINK, 0.2, True), (37, 24, 9.2, BLUSH, 0.55, False)],
        'daisies': [(DAISY, 18, 13), (DAISY, 28, 32), (DAISY_SMALL, 11, 36)],
        'bud': (54, 29),
        'card': (40, 40),
        'cup': (1, 46),
        'steam': (6, 44, 33),
        'cloth': (24, 53),
        'plate': (46, 54),
        'crayons': [(RED, 20, 61), (GREEN, 34, 60)],
        'petal': ((12, 36), (15, 58)),
    },
}


def lay(scene, layer, rim=None, kind='thing'):
    """Put a layer over the scene; rim: the share of dark its edge throws on the things behind it."""
    if rim:
        for x, y in layer:
            for p in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if p not in layer and p in scene and scene[p][1] == 'thing' and p not in scene.get('rimmed', ()):
                    scene[p] = (mix(scene[p][0], rim, 0.55), 'thing')
    for p, c in layer.items():
        if 0 <= p[0] < N and 0 <= p[1] < N:
            scene[p] = (c, kind)


DARK = '#163A34'


def still(art, pose, dropped):
    """The picture without its light, steam and falling petal: {(x, y): (colour, kind)}."""
    g, top = PLAN[art], PANES[art]['table']
    f = {(x, y): (WALL, 'wall') if y < top else (table_colour(x, y, top), 'table') for y in range(N) for x in range(N)}
    for x in range(N):
        f[(x, top - 1)] = (mix(WALL, '#5C7460', 0.45), 'wall')
    lay(f, cloth(g['cloth']), kind='table')
    cx, jt = g['jug']
    foot = jt + len(JUG_SHAPE[art])

    def shade(x, y, rx, ry, dark):
        for b in range(N):
            for a in range(N):
                if b >= top and ((a - x) / rx) ** 2 + ((b - y) / ry) ** 2 <= 1 and f[(a, b)][1] == 'table':
                    f[(a, b)] = (mix(f[(a, b)][0], '#6A4A5C', dark), 'table')
    shade(cx + 2, foot - 0.5, 11, 1.6, 0.45)
    shade(g['card'][0] + 11, g['card'][1] + len(CARD_FRONT), 11, 1.3, 0.4)
    shade(g['cup'][0] + 7, g['cup'][1] + 9, 8, 1.6, 0.4)
    if g['plate']:
        shade(g['plate'][0] + 9, g['plate'][1] + 7, 10, 2.4, 0.4)
    for s in g['stems']:
        lay(f, stem(*s))
    for q in g['leaves']:
        lay(f, leaf(*q), DARK)
    for q in g['lilac']:
        lay(f, lilac(q), DARK)
    for rows, pal, x, y, flip in g['tulips']:
        lay(f, stamp(rows, pal, x, y, flip), DARK)
    bx, by = g['bud']
    lay(f, bud(bx, by, pose), DARK)
    lay(f, jug(cx, jt, JUG_SHAPE[art]), DARK)
    for x, y, r, pal, turn, loses in reversed(g['peonies']):
        lay(f, peony(x, y, r, pal, turn, loses and dropped), '#501C44')
    for rows, x, y in g['daisies']:
        lay(f, stamp(rows, WHITE, x, y), DARK)
    lay(f, card(*g['card'][:2]), DARK)
    if g['plate']:
        lay(f, stamp(PLATE, PLATE_PAL, *g['plate']))
    lay(f, stamp(CUP, CUP_PAL, *g['cup']))
    for q in g['crayons']:
        lay(f, stamp(CRAYON, *q))
    return f


# ---- the petal

PETAL_OFF, PETAL_DOWN = 22, 30        # it lets go, and has settled
PETAL_FADE = (36, 46)                 # it fades as the light goes
PETALS = [["llp.", ".ppd"], [".lp", "lpd", "pd."], [".llp", "lppd", ".dd."]]


def petal(art, k):
    """The falling petal: it rocks from side to side on its way, then lies still."""
    (x0, y0), (x1, y1) = PLAN[art]['petal']
    u = max(0.0, min(1.0, (k - PETAL_OFF) / (PETAL_DOWN - PETAL_OFF)))
    x = x0 + (x1 - x0) * u - 3.0 * math.sin(2 * math.pi * u) * (1 - 0.4 * u)
    y = y0 + (y1 - y0) * u ** 1.25
    rows = PETALS[2] if u >= 1 else PETALS[(k - PETAL_OFF) // 2 % 3]
    return stamp(rows, PINK, int(round(x)), int(round(y)))


def fading(k):
    """How far the fallen petal has gone and the flower is whole again, 0 to 1."""
    return round(ease((k - PETAL_FADE[0]) / (PETAL_FADE[1] - PETAL_FADE[0])) * 6) / 6


# ---- the steam

def steam(art, k):
    """One curl of steam, three slow waves a loop, {(x, y): how white}."""
    x0, low, high = PLAN[art]['steam']
    out = {}
    for y in range(high, low + 1):
        u = (low - y) / (low - high)
        x = x0 + (0.6 + 2.2 * u) * math.sin(2 * math.pi * (y / 11.0 + 2 * k / FRAMES))
        a = 0.7 * round(4 * min(1, 5 * u + 0.35) * (1 - u) ** 0.5) / 4
        for d, w in ((0, 1.0), (1, 0.5)):
            p = (int(round(x)) + d, y)
            out[p] = max(out.get(p, 0), a * w)
    return out


# ---- the picture

_STILL = {}


def picture(art, pose, dropped):
    key = (art, pose, dropped)
    if key not in _STILL:
        _STILL[key] = still(*key)
    return _STILL[key]


def shadowed(art):
    """The wall and the table the sun never reaches: the bouquet's shadow, down and to the right,
    and what the jug, the card and the cup throw on the table."""
    f = picture(art, 0, False)
    top = PANES[art]['table']
    things = {p for p, (c, kind) in f.items() if kind == 'thing'}
    out = {(x + 5, y + 3) for x, y in things if y + 3 < top - 1}
    cx, jt = PLAN[art]['jug']
    foot = jt + len(JUG_SHAPE[art]) - 1
    for y in range(top, foot + 1):
        for x in range(N):
            if cx <= x <= cx + 13 + (foot - y) * 1.6:
                out.add((x, y))
    return {p for p in out if f.get(p, (0, 'thing'))[1] != 'thing'}


def frames_of(art):
    dark = shadowed(art)
    out = []
    for k in range(FRAMES):
        pose = bud_pose(k)
        loose = PETAL_OFF <= k < PETAL_FADE[1]
        f = picture(art, pose, loose)
        back = fading(k) if loose else 0
        whole = picture(art, pose, False)
        fallen = petal(art, k) if loose else {}
        curl = steam(art, k)
        g = {}
        for p, (c, kind) in f.items():
            if back and whole[p][0] != c:
                c = mix(c, whole[p][0], back)
                kind = 'thing'
            if p in fallen:
                c = mix(fallen[p], c, back)
            x, y = p
            kk = 0 if not art and near_calm(x, y) else k
            s = pane(x, y, kk, art, 14 if kind == 'thing' else 1)
            if p in dark and kind != 'thing':
                s *= 0.35
            c = lit(c, kind, s)
            if p in curl:                                  # the cup stands in front of the flowers
                c = mix(c, '#FFFFFF', curl[p])
            g[p] = c
        out.append(g)
    return out


def calm(frames, step=6):
    """Where a pixel would turn lighter, darker and lighter again (or the other way) in three
    frames running, by `step` luma or more each time, one of them takes the colour it has a
    frame before or after, or a neighbour's: the choice that looks most like the pixels round it,
    so that no stray dot is left. (From cave_explorer.py.)"""
    n, held = len(frames), 0

    def alike(k, p, c):
        here = rgb(c)
        near = [frames[k].get((p[0] + i, p[1] + j)) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]
        return sum(sum(abs(a - b) for a, b in zip(here, rgb(q))) < 70 for q in near if q)

    def bad(seq):
        lum = [luma(c) for c in seq]
        turn = [lum[(k + 1) % n] - lum[k] for k in range(n)]
        return [k for k in range(n) if min(abs(turn[(k + i) % n]) for i in range(3)) >= step
                and turn[k] * turn[(k + 1) % n] < 0 and turn[(k + 1) % n] * turn[(k + 2) % n] < 0]
    for p in frames[0]:
        for _ in range(12):
            seq = [f[p] for f in frames]
            now = bad(seq)
            if not now:
                break
            k = now[0]
            best = None
            for to in range(4):
                a = (k + to) % n
                beside = [frames[a].get((p[0] + i, p[1] + j)) for i, j in ((-1, 0), (1, 0), (0, -1), (0, 1))]
                for c in [seq[(a - 1) % n], seq[(a + 1) % n]] + [q for q in beside if q]:
                    trial = seq[:a] + [c] + seq[a + 1:]
                    score = (-len(bad(trial)), alike(a, p, c) - alike(a, p, seq[a]))
                    if c != seq[a] and (best is None or score > best[0]):
                        best = (score, a, c)
            frames[best[1]][p] = best[2]
            held += 1
    return held


_FITTED = {}


def all_frames():
    """Both versions' frames, fitted to one set of colours and then calmed, in that order."""
    if not _FITTED:
        for art in (False, True):
            _FITTED[art] = frames_of(art)
        fit_palette(_FITTED[False] + _FITTED[True], 236, keep={WALL.upper()})
        for art, frames in _FITTED.items():
            print('art' if art else 'face', 'pixels held back:', calm(frames, 10))
    return _FITTED


# ---- composed frames into a version (from carp_streamers.py)

def still_and_moving(frames):
    keys = set().union(*frames)
    still = {p: frames[0][p] for p in keys if all(p in f and f[p] == frames[0][p] for f in frames)}
    moving = [{p: c for p, c in f.items() if p not in still} for f in frames]
    return still, moving


def press(v, frames, name='motion', role='anim'):
    """Pixels the same in every frame go into the still scene as fixed colours, the ones that
    change into one layer `name`. On the face nothing is printed in the clock's space, and a
    changing pixel beside it (paint_kit.near_calm) is refused."""
    still, moving = still_and_moving(frames)
    for (x, y), c in still.items():
        if v.free(x, y):
            v.base.put(x, y, C(c))
    if not v.art:
        near = sorted({p for f in moving for p in f if near_calm(*p)})
        if near:
            raise ValueError(f'{name}: {len(near)} pixels change beside the clock on the face, e.g. {near[:6]}')
    if any(moving):
        v.anim(name, moving, role=role, lit=False)
    return still, moving


def paint(v):
    """The face's backdrop is the plain wall over the whole panel (the clock's space shows only it);
    everything else is pressed over it. The art version has no backdrop."""
    frames = all_frames()[v.art]
    if not v.art:
        for y in range(N):
            for x in range(N):
                v.back.put(x, y, C(WALL))
                if paint_kit.in_calm(x, y):
                    assert all(f[(x, y)] == WALL.upper() for f in frames), (x, y)
    press(v, frames, name='morning')


# ---- checks (from carp_streamers.py)

def lightness(frames):
    a = np.stack(frames).astype(float) / 255.0
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    y = lin @ np.array([0.2126, 0.7152, 0.0722])
    f = np.where(y > 216 / 24389, np.cbrt(y), (24389 / 27 * y + 16) / 116)
    return 116 * f - 16


def _peaks(seq, swing):
    n = len(seq)
    if seq.max() - seq.min() < swing:
        return []
    i0 = int(np.argmin(seq))
    peaks = []
    rising, ext, ext_s = True, seq[i0], 0
    for s in range(1, n + 1):
        val = seq[(i0 + s) % n]
        if rising:
            if val > ext:
                ext, ext_s = val, s
            elif val < ext - swing:
                peaks.append(ext_s)
                rising, ext, ext_s = False, val, s
        else:
            if val < ext:
                ext, ext_s = val, s
            elif val > ext + swing:
                rising, ext, ext_s = True, val, s
    return peaks


def blink_report(scene, frames, swing=8.0):
    """How fast the pixels blink (one over the shortest time between two peaks of `swing` L*),
    how many are over MAX_HZ, and the biggest share of the panel that jumps 20 L* in a step."""
    n = len(frames)
    step = scene.get('speed_ms', 150) / 1000.0
    L = lightness(frames)
    rates = np.zeros((N, N))
    for y in range(N):
        for x in range(N):
            pk = _peaks(L[:, y, x], swing)
            if len(pk) >= 2:
                gaps = [b - a for a, b in zip(pk, pk[1:])] + [n - pk[-1] + pk[0]]
                rates[y, x] = 1.0 / (min(gaps) * step)
            elif pk:
                rates[y, x] = 1.0 / (n * step)
    jumps = [float((np.abs(L[(k + 1) % n] - L[k]) >= 20).mean()) for k in range(n)]
    changes = [float(np.any(frames[(k + 1) % n] != frames[k], axis=2).mean()) for k in range(n)]
    y, x = np.unravel_index(int(np.argmax(rates)), rates.shape)
    return {'fastest_hz': float(rates[y, x]), 'where': (int(x), int(y)) if rates[y, x] else None,
            'over': int((rates > MAX_HZ + 1e-9).sum()), 'flash': max(jumps), 'step': max(changes)}


def flicker_report(scene, frames, delta=FLICKER_DELTA, seconds=FLICKER_SECONDS):
    """The library's flicker.py rule: every pixel whose luma goes on, off and on again, each
    change at least `delta`, in under `seconds`, round the loop. Empty is a pass."""
    dt = scene.get('speed_ms', 150) / 1000.0
    lum_ = [0.299 * f[..., 0].astype(float) + 0.587 * f[..., 1] + 0.114 * f[..., 2] for f in frames]
    n = len(lum_)
    steps = np.stack([lum_[(k + 1) % n] - lum_[k] for k in range(n)])
    out = {}
    ys, xs = np.nonzero(np.abs(steps).max(axis=0) >= delta)
    for y, x in zip(ys, xs):
        turns = []
        for k in range(n):
            d = steps[k, y, x]
            if abs(d) >= delta and (not turns or turns[-1][1] != np.sign(d)):
                turns.append((k, np.sign(d)))
        if len(turns) >= 2 and turns[0][1] == turns[-1][1]:
            turns = turns[1:]
        if len(turns) < 3:
            continue
        ks = [k for k, _ in turns] + [k + n for k, _ in turns]
        best = min((ks[i + 2] - ks[i]) * dt for i in range(len(turns)))
        if best < seconds:
            out[(int(x), int(y))] = best
    return out


def text_contrast(text=TEXT):
    """The clock's and the date's contrast with the wall behind them."""
    return tuple(contrast(rgb(t), rgb(WALL)) for t in text)


def build(n=FRAMES, speed_ms=SPEED):
    bg = WALL
    path, problems, code = paint_kit.build(SLUG, paint, META, TEXT, bg, n=n, speed_ms=speed_ms)
    found = []
    cl, dt = text_contrast()
    print(f'text on the wall: clock {TEXT[0]} {cl:.2f}:1, date {TEXT[1]} {dt:.2f}:1')
    if min(cl, dt) < MIN_TEXT_CONTRAST:
        found.append(f'text contrast {min(cl, dt):.2f}:1 under {MIN_TEXT_CONTRAST}:1')
    for name, rel in (('face', 'scene.json'), ('art', os.path.join('art', 'scene.json'))):
        with open(os.path.join(DESIGNS, SLUG, rel)) as fh:
            sc = json.load(fh)
        fr = render_frames(dict(sc, device_text=[]))
        r = blink_report(sc, fr)
        print(f"{name} blinks: fastest {r['fastest_hz']:.2f} Hz at {r['where']}, {r['over']} px over {MAX_HZ:g} Hz; "
              f"biggest step {100 * r['step']:.1f}% of the panel changes, {100 * r['flash']:.1f}% jumps 20 L*")
        if r['over']:
            found.append(f"{name}: {r['over']} px blink faster than {MAX_HZ:g} Hz")
        if r['flash'] > FLASH_SHARE:
            found.append(f"{name}: {100 * r['flash']:.0f}% of the panel jumps in one step (a flash)")
        fl = flicker_report(sc, fr)
        if fl:
            worst = min(fl, key=fl.get)
            found.append(f'{name}: {len(fl)} px flicker on-off-on in under {FLICKER_SECONDS:g} s, worst {worst}')
        print(f'{name} flicker:', f'{len(fl)} px' if fl else 'none')
    print('flowers for mom checks:', found or 'clean')
    return path, problems + found, code


# ---- review views (from carp_streamers.py)

def _frames(version):
    rel = 'scene.json' if version == 'face' else os.path.join('art', 'scene.json')
    with open(os.path.join(DESIGNS, SLUG, rel)) as fh:
        return render_frames(json.load(fh))


def _label(im, text, x, y):
    ImageDraw.Draw(im).text((x, y), text, fill=(200, 200, 200))


def key_frames(keys, version='face', scale=8, name=None, frames=None):
    """The listed frames side by side at `scale`, numbered, as keys-<version>.png."""
    fr = frames or _frames(version)
    side = N * scale
    sheet = Image.new('RGB', (len(keys) * (side + 8) - 8, side + 16), (36, 36, 36))
    for i, k in enumerate(keys):
        im = Image.fromarray(fr[k % len(fr)].astype('uint8')).resize((side, side), Image.NEAREST)
        sheet.paste(im, (i * (side + 8), 16))
        _label(sheet, f'{version} frame {k % len(fr)}', i * (side + 8) + 2, 2)
    out = os.path.join(DESIGNS, SLUG, name or f'keys-{version}.png')
    sheet.save(out)
    return out


def seam_view(version='face', scale=8):
    fr = _frames(version)
    n = len(fr)
    return key_frames([n - 2, n - 1, 0, 1], version, scale, f'seam-{version}.png', fr)


def panel_view(frames=(0, 20)):
    """The face and the art version at 1x and 2x on a dark ground."""
    face, art = _frames('face'), _frames('art')
    rows = len(frames)
    w = 2 * (N + 16) + 2 * (2 * N + 16) + 16
    sheet = Image.new('RGB', (w, rows * (2 * N + 24) + 24), (24, 24, 24))
    for r, k in enumerate(frames):
        x, top = 16, 24 + r * (2 * N + 24)
        for scale in (1, 2):
            for im in (face[k], art[k]):
                sheet.paste(Image.fromarray(im.astype('uint8')).resize((N * scale, N * scale), Image.NEAREST), (x, top))
                x += N * scale + 16
        _label(sheet, f'frame {k}', 16, top - 12)
    _label(sheet, '1x face, art   2x face, art', 16, 2)
    out = os.path.join(DESIGNS, SLUG, 'panel.png')
    sheet.save(out)
    return out


def crop_view(box, frames, version='face', scale=8, name=None):
    fr = _frames(version)
    x0, y0, x1, y1 = box
    w, h = (x1 - x0 + 1) * scale, (y1 - y0 + 1) * scale
    sheet = Image.new('RGB', (len(frames) * (w + 8) - 8, h + 16), (36, 36, 36))
    for i, k in enumerate(frames):
        crop = Image.fromarray(fr[k % len(fr)][y0:y1 + 1, x0:x1 + 1].astype('uint8'))
        sheet.paste(crop.resize((w, h), Image.NEAREST), (i * (w + 8), 16))
        _label(sheet, f'{version} {k % len(fr)}', i * (w + 8) + 2, 2)
    out = os.path.join(DESIGNS, SLUG, name or f'crop-{version}.png')
    sheet.save(out)
    return out


def every_frame(version='face', scale=3, across=8):
    fr = _frames(version)
    side = N * scale + 4
    sheet = Image.new('RGB', (across * side, -(-len(fr) // across) * (side + 12)), (36, 36, 36))
    for k, im in enumerate(fr):
        x, y = k % across * side, k // across * (side + 12)
        sheet.paste(Image.fromarray(im.astype('uint8')).resize((N * scale, N * scale), Image.NEAREST), (x, y + 12))
        _label(sheet, str(k), x + 2, y)
    out = os.path.join(DESIGNS, SLUG, f'frames-{version}.png')
    sheet.save(out)
    return out


KEYS = (0, 14, 26, 38)


def review():
    out = [key_frames(KEYS, 'face'), key_frames(KEYS, 'art'), seam_view('face'), seam_view('art'),
           every_frame('face'), every_frame('art'), panel_view((0, 14, 28))]
    print('review:', ', '.join(out))
    return out


if __name__ == '__main__':
    _, problems, code = build()
    review()
    finish(problems, code)
