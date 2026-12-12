"""first-planting: First Planting, the tenth design of Spring Arrives (2027-03-25).

The picture. A wooden window box stands on a deep cream-painted sill in the early spring
sun, inside an open window. In its dark soil grow rows of young seedlings: a clump of
violas in flower at the left end, then pea shoots with paired
leaves and curling tendrils, a row of radish seedlings with heart-shaped leaves on pink
stems (a radish shoulder or two pink at the soil), and two lettuce rosettes, one green and
one red-edged. Each row has a small plant marker: a pale stick with a coloured tip and a
tiny drawn leaf, no writing. On the sill lie what the planting needed: a galvanised
watering can at the right, its long spout rising to a rose; a trowel in front of
the box; a pair of coral gardening gloves at the left, one hanging over the sill's edge;
and a seed packet leaning against the box, its picture a viola, with no words.

Behind it the window is open: a soft yellow linen curtain is tied back at the left, the
right-hand casement stands open into the room, its panes holding the sky's light. Through
it lies the garden: the soft blue morning sky (SKY_MORNING), pale far hills, a blossoming
cherry tree, and a deep green hedge that the seedlings stand out against.

The loop, 20 frames at 200 ms (4 s), calm and seamless. A bumblebee comes in from the
upper left on a smooth curve, slowing as it nears the violas, hovers over them, settles on
a flower, lifts off, and leaves the way it came. It is drawn at sub-pixel places with soft
weights; its wings are a steady pale haze that never blinks, and it holds each pose of the
visit for several frames. A drop of water gathers under the can's rose, falls to the
sill and soaks away. The tops of the peas and the radish leaves sway a pixel in the breeze from the
window, one after another. Nothing else moves.

The face. The clock and date sit on the morning sky over x 12-52, y 4-24, which runs off
the top of the panel; the curtain and the casement fill the side columns. The garden's
tree and hedge, the box and everything on the sill are below row 26, and the bee keeps
to the side column and below row 30.

The art version adds a large cherry tree in blossom across the upper right of the sky and
the morning sun's soft glow at the upper left.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spring_kit as sk  # noqa: E402
from spring_kit import N, mix, noise, hexof, rgb, hexc  # noqa: E402

SLUG = 'first-planting'
FRAMES = 20
SPEED = 200
META = {"title": "First Planting", "category": "everyday",
        "description": "Seedlings grow in a window box on a sunny sill beside a watering can, a trowel and "
                       "a seed packet, as a bumblebee visits. #spring #gardening #pixelart"}

STOPS = sk.SKY_MORNING

# ---- this picture's own materials

sk.paint_kit.register_ramps({
    # galvanised metal: a watering can, a trowel's blade
    'sp_planting_tin': sk.make_ramp(['#262C34', '#4E5A66', '#8A96A0', '#BCC6CC', '#F2F6F4']),
    # viola petals
    'sp_planting_viola': sk.make_ramp(['#1E0E30', '#3E1E66', '#6A3CA0', '#A07ACC', '#E2D2F4']),
})

LINEN = ['#5A4C2E', '#8C7A4E', '#C8B47A', '#EEDDA4', '#FFF4D2']    # the curtain, by eye: shade .. lit
WALL = '#6E8A74'                                                    # the sage wall under the sill
SUN_WARM = '#FFF2D0'

# ---- where things stand

JAMB_L, JAMB_R = 7, 56          # the window opening's inner edges (garden between them)
RAIL = 44                       # the bottom rail, rows 44-45
SILL = 46                       # the sill's top, rows 46-57; its nose 58-59
NOSE = 58
BOX = (13, 48)                  # the box's ends
SOIL = 40                       # soil rows 40-41; front plank's top edge row 42
BOX_BOTTOM = 52
HEDGE_TOP = 35


def P(f, x, y, c):
    if 0 <= x < N and 0 <= y < N and c:
        f[(int(x), int(y))] = c


def sprite(f, x0, y0, rows, legend):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in legend:
                P(f, x0 + i, y0 + j, legend[ch])


# ---- the garden through the window

def haze(c, t, y=30):
    return mix(c, sk.sky_colour(STOPS, y), t)


def garden(f, art):
    """Far hills, a blossoming tree or two, the hedge and a strip of lawn, between the jambs."""
    for x in range(JAMB_L, JAMB_R + 1):
        top = 29.6 + 1.3 * math.sin(x / 7.0 + 0.6) + 0.6 * math.sin(x / 3.1)
        for y in range(int(round(top)), RAIL):
            c = hexof('sp_grass', 6.6 + 0.5 * (y - top) / 4 + 0.6 * (noise(x // 3, y, 2) - 0.5))
            P(f, x, y, haze(c, 0.5))
    # the cherry tree (big in the art version), and a small one far off at the left
    if art:
        tree(f, 44, 36, [(44, 14, 13, 9), (34, 20, 8, 6), (53, 22, 7, 7), (42, 26, 11, 6),
                         (30, 27, 6, 4), (55, 9, 6, 6), (47, 5, 8, 4)],
             trunk=[(44, 37), (44, 27)],
             limbs=[[(44, 27), (40, 23), (36, 19), (33, 16)],
                    [(45, 27), (49, 23), (52, 18), (54, 14)],
                    [(44, 26), (44, 20), (45, 13), (46, 8)]],
             over=[(33, 15.5, 2.2), (54.5, 13, 2.2), (46.5, 7.5, 2.4), (40.5, 16.5, 1.6), (49.5, 16, 1.5)])
        tree(f, 15, 36, [(15, 30, 6, 4.5)], trunk=[(15, 37), (15, 33)], far=True)
    else:
        def mask(x, y):
            return y >= 26 or x <= 11 or x >= 53
        tree(f, 45, 36, [(45, 30, 9, 4.6), (38, 31.5, 5, 3.4), (52, 31, 5, 4.5)],
             trunk=[(45, 37), (45, 33)], mask=mask)
        tree(f, 16, 36, [(16, 31, 5.5, 4)], trunk=[(16, 37), (16, 33)], mask=mask, far=True)
    # the hedge: deep green, lit along its top, clumped
    for x in range(JAMB_L, JAMB_R + 1):
        top = HEDGE_TOP + 0.9 * math.sin(x / 2.3 + 1.0) + 0.7 * (noise(x // 2, 1, 7) - 0.5)
        for y in range(int(round(top)), 42):
            d = y - top
            st = 3.4 - 0.35 * d + 1.1 * (noise(x // 2, (y + x % 2) // 2, 8) - 0.5)
            if d < 1:
                st += 1.8
            P(f, x, y, hexof('sp_leaf', st))
    for x in range(JAMB_L, JAMB_R + 1):
        for y in (42, 43):
            P(f, x, y, hexof('sp_grass', 7.6 - 0.8 * (y - 42) + 0.6 * (noise(x, y, 9) - 0.5)))


def puff(f, px, py, pr, whole, fade, ok):
    """One cluster of blossom: lit on its upper left, its lower-right rim in shade."""
    for y in range(int(py - pr - 1), int(py + pr + 2)):
        for x in range(int(px - pr - 1), int(px + pr + 2)):
            dx, dy = x + 0.5 - px, y + 0.5 - py
            if dx * dx + dy * dy > pr * pr or not ok(x, y):
                continue
            st = 6.9 + 0.9 * (-(dx + dy) / pr) + 1.2 * whole
            if dx * dx + dy * dy > (pr - 0.8) ** 2 and dx + dy > 0.3:
                st -= 1.0
            P(f, x, y, haze(hexof('sp_blossom', st), fade))


def tree(f, tx, ty, crowns, trunk, limbs=(), over=(), mask=None, far=False):
    """A cherry in blossom. Its trunk (a polyline, two pixels wide) rises from behind the
    hedge into crowns of small lit puffs over a mauve shade. limbs: polylines from the
    fork drawn over the crowns as continuous one-pixel lines that pale toward their tips,
    as if seen through gaps in the blossom; over: blossom clusters (x, y, r) laid over
    them, where the limbs run back into the canopy. A tree with no limbs shows only its
    trunk under the crown."""
    ok = mask or (lambda x, y: True)
    for a, b in zip(trunk, trunk[1:]):
        for (x, y) in sk.line(*a, *b):
            for dx in ((0, 1) if not far else (0,)):
                if ok(x + dx, y):
                    P(f, x + dx, y, haze(hexof('sp_bark', 3.2 if dx else 4.4), 0.25 if far else 0.1))
    rnd = random.Random(tx * 7 + ty)
    fade = 0.45 if far else 0.15
    for (cx, cy, rx, ry) in crowns:
        for y in range(int(cy - ry - 1), int(cy + ry + 2)):
            for x in range(int(cx - rx - 1), int(cx + rx + 2)):
                u, v = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
                if u * u + v * v < 0.9 - 0.25 * (noise(x, y, 31) - 0.5) and ok(x, y):
                    P(f, x, y, haze(hexof('sp_blossom', 4.0 + 0.8 * (noise(x, y, 5) - 0.5)), fade))
        puffs = []
        for _ in range(int(rx * ry * 0.55) + 2):
            a, r = rnd.random() * 2 * math.pi, math.sqrt(rnd.random())
            puffs.append((cy + math.sin(a) * r * (ry - 1), cx + math.cos(a) * r * (rx - 1),
                          1.3 + rnd.random() * 0.9))
        puffs.sort()
        for (py, px, pr) in puffs:
            puff(f, px, py, pr, -(0.5 * (px - cx) / rx + 0.9 * (py - cy) / ry), fade, ok)
    # the trunk again up to the fork, then the limbs, continuous, thinning (paler) outward
    for a, b in zip(trunk, trunk[1:]) if limbs else ():
        for (x, y) in sk.line(*a, *b):
            P(f, x, y, haze(hexof('sp_bark', 4.4), 0.1))
            P(f, x + 1, y, haze(hexof('sp_bark', 3.0), 0.1))
    for pts in limbs:
        line = []
        for a, b in zip(pts, pts[1:]):
            line += [q for q in sk.line(*a, *b) if not line or q != line[-1]]
        for i, (x, y) in enumerate(line):
            t = i / max(1, len(line) - 1)
            if ok(x, y):
                P(f, x, y, haze(hexof('sp_bark', 3.4 + 1.6 * t), 0.1 + 0.25 * t))
    for (px, py, pr) in over:
        puff(f, px, py, pr, 0.3, fade, ok)


# ---- the window: reveal, curtain, open casement, bottom rail

def cream(st):
    return hexof('sp_wool', st)


def window(f, art):
    # the reveals either side of the opening, painted cream, in the room's shade
    for y in range(0, RAIL):
        for x in range(0, JAMB_L):
            st = 6.2 + 0.25 * x + (1.6 if x == JAMB_L - 1 else 0)
            P(f, x, y, cream(st))
        for x in range(JAMB_R + 1, N):
            st = 5.6 + (1.8 if x == JAMB_R + 1 else 0) - 0.15 * (x - JAMB_R)
            P(f, x, y, cream(st))
    # the bottom rail, its top lit by the sky
    for x in range(N):
        P(f, x, RAIL, cream(9.2 if JAMB_L - 1 <= x <= JAMB_R + 1 else 7.4))
        P(f, x, RAIL + 1, cream(6.4))
    curtain(f)
    casement(f)


def curtain_edge(y):
    """The curtain's right edge at row y: full at the top, gathered at the tie-back (row 30),
    flaring to the sill."""
    if y < 30:
        return 5.6 - 2.6 * sk.smoothstep((y - 12) / 18)
    return 3.0 + 3.6 * sk.smoothstep((y - 30) / 15)


def curtain(f):
    for y in range(0, SILL + 1):
        e = curtain_edge(y)
        for x in range(0, int(math.floor(e)) + 1):
            # folds: soft vertical pleats that follow the gather
            u = x / max(1.0, e)
            fold = math.sin(u * 3.0 * math.pi + 0.4)
            st = 2.4 + 0.9 * fold - 0.3 * (1 - u)
            if x == int(math.floor(e)):
                st += 0.5
            c = sk.mix(*(LINEN[int(min(3, max(0, st)))], LINEN[int(min(4, max(0, st) + 1))]),
                       max(0.0, st) % 1.0)
            P(f, x, y, c)
    # the tie-back: a sage ribbon round the gather, its bow's tail
    for (x, y) in [(0, 30), (1, 30), (2, 30), (3, 30), (0, 31), (1, 31), (2, 31), (3, 31), (4, 32), (4, 33)]:
        P(f, x, y, '#7FA07A' if y == 30 else '#5E7E5C')
    P(f, 3, 30, '#A4C49A')


def casement(f):
    """The right-hand casement, opened into the room against the reveal: a cream frame,
    its panes holding the sky's light with a soft sheen."""
    x0, x1, y0, y1 = 58, 63, 0, 37
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            frame = x in (x0, x1) or y in (y1, 12, 25) or y == y1 - 1
            if frame:
                st = 8.6 if x == x0 else 6.8 if y not in (y1,) else 5.8
                P(f, x, y, cream(st))
            else:
                t = y / 41
                c = mix(sk.sky_colour(STOPS, 6 + y // 2), hexof('sp_sky', 5.2), 0.35 + 0.25 * t)
                if (x + y // 2) % 9 in (0, 1) and y < y1 - 2:
                    c = mix(c, '#FFFFFF', 0.35)         # a diagonal sheen
                P(f, x, y, c)
    for y in range(y0, y1 + 1):                          # its shadow on the reveal
        P(f, x0 - 1, y, cream(4.6))


# ---- the sill, the wall under it

def sill(f):
    for y in range(SILL, NOSE):
        for x in range(N):
            d = (y - SILL) / (NOSE - SILL)
            st = 8.0 + 0.8 * d + 0.3 * (noise(x // 5, y // 3, 12) - 0.5)
            c = cream(st)
            # the sun's warm patch through the opening, falling a little to the right
            sun = max(0.0, 1 - abs((x - 34 - 0.6 * (y - SILL)) / 30) ** 3)
            c = mix(c, SUN_WARM, 0.35 * sun)
            P(f, x, y, c)
    for x in range(N):
        P(f, x, NOSE, cream(9.8))
        P(f, x, NOSE + 1, cream(7.6))
        P(f, x, NOSE + 2, mix(WALL, '#26302A', 0.55))
        for y in range(NOSE + 3, N):
            P(f, x, y, mix(WALL, '#2E3A32', 0.25 - 0.06 * (y - NOSE - 3)))


def shade(f, pts, t=0.22):
    """Darken sill pixels: a cast shadow."""
    for (x, y) in pts:
        if (x, y) in f:
            f[(x, y)] = mix(f[(x, y)], '#5A5060', t)


# ---- the window box

def box(f):
    x0, x1 = BOX
    # cast shadow to the lower right on the sill
    shade(f, [(x, BOX_BOTTOM + 1) for x in range(x0 + 2, x1 + 3)], 0.26)
    shade(f, [(x1 + 1, y) for y in range(SILL + 1, BOX_BOTTOM + 2)], 0.26)
    # the back edge (inside of the far plank), then the soil
    for x in range(x0 + 1, x1):
        P(f, x, SOIL - 1, hexof('sp_wood', 3.0))
    for y in (SOIL, SOIL + 1):
        for x in range(x0 + 1, x1):
            st = 3.4 + (0.8 if y == SOIL + 1 else 0) + 1.4 * (noise(x, y, 41) - 0.5)
            if noise(x, y, 42) > 0.86:
                st += 1.4                                   # a crumb in the sun
            P(f, x, y, hexof('sp_soil', st))
    for y in (SOIL - 1, SOIL, SOIL + 1):                    # the end planks' tops
        P(f, x0, y, hexof('sp_wood', 7.2))
        P(f, x1, y, hexof('sp_wood', 5.4))
    # the front plank: its lit top edge, two boards, posts at the ends, nail heads
    for x in range(x0, x1 + 1):
        P(f, x, SOIL + 2, hexof('sp_wood', 9.0 if x < x1 else 7.6))
    for y in range(SOIL + 3, BOX_BOTTOM + 1):
        for x in range(x0, x1 + 1):
            t = (x - x0) / (x1 - x0)
            st = 6.9 - 0.9 * t + 0.6 * (noise(x // 4, y, 43) - 0.5)
            if y == 47:
                st = 4.2                                    # the seam between the boards
            elif y == 48:
                st -= 0.6
            if y == BOX_BOTTOM:
                st -= 1.4
            if x in (x0, x0 + 1):
                st = 7.8 if x == x0 else 6.6                # the corner post, lit side
            if x in (x1 - 1, x1):
                st = 5.0 if x == x1 - 1 else 4.0
            if noise(x // 7, y // 2, 44) > 0.8 and y not in (47, 48) and x0 + 2 < x < x1 - 1:
                st -= 0.6                                   # grain
            P(f, x, y, hexof('sp_wood', st))
    for (x, y) in ((x0 + 3, 45), (x0 + 3, 50), (x1 - 3, 45), (x1 - 3, 50)):
        P(f, x, y, hexof('sp_bark', 3.0))


# ---- the plants

LEAF = lambda s: hexof('sp_leaf', s)        # noqa: E731


def violas(f):
    """A low clump of viola leaves with two flowers open: two deep purple upper petals,
    lilac lower ones round a yellow eye."""
    for (x, y, s) in [(14, 39, 4.6), (15, 39, 6.0), (16, 39, 5.0), (17, 39, 6.4), (18, 39, 4.8),
                      (19, 39, 5.6), (14, 38, 6.8), (15, 38, 7.6), (17, 38, 7.0), (18, 38, 7.8),
                      (19, 38, 6.0), (20, 39, 4.6), (13, 39, 5.2)]:
        P(f, x, y, LEAF(s))
    V = lambda s: hexof('sp_planting_viola', s)     # noqa: E731
    flower(f, 16, 36, V)
    # a second, smaller, turned to the right
    sprite(f, 19, 35, ["Pp", "lY", ".l"], {'P': V(4.2), 'p': V(2.8), 'l': V(7.2),
                                             'Y': hexof('sp_daffodil', 8.4)})


def flower(f, x, y, V):
    """A viola face with its eye at (x, y): 5 wide, 3 tall."""
    sprite(f, x - 2, y - 1, [".PpP.", "lLYLl", ".lLl."],
           {'P': V(4.4), 'p': V(2.8), 'L': V(8.0), 'l': V(6.2), 'Y': hexof('sp_daffodil', 8.6)})


def pea(f, x, top, sw, flip=False):
    """A pea shoot from the soil (row SOIL) up to `top`: a stem, two pairs of round leaflets,
    a folded bud and a tendril curling up. Rows in its upper half shift `sw`."""
    base = SOIL
    h = base - top
    mid = top + h // 2
    d = -1 if flip else 1

    def at(px, py, c):
        P(f, px + (sw if py <= mid else 0), py, c)
    for y in range(top + 1, base):
        at(x, y, LEAF(7.0 if y < base - 2 else 5.6))
    for ly in (top + h - 3, top + 3):
        at(x - 1, ly, LEAF(9.0))
        at(x - 2, ly, LEAF(9.6))
        at(x - 2, ly - 1, LEAF(8.6))
        at(x + 1, ly, LEAF(7.0))
        at(x + 2, ly, LEAF(7.6))
        at(x + 2, ly - 1, LEAF(6.6))
    at(x, top, LEAF(9.8))                                   # the folded bud
    at(x - d, top + 1, LEAF(8.4))
    at(x + d, top - 1, LEAF(10.0))                          # the tendril curling up
    at(x + 2 * d, top - 2, LEAF(9.4))
    at(x + 2 * d, top - 3, LEAF(8.4))


def radish(f, x, top, sw, shoulder):
    """A radish seedling: a pink stem and two heart-shaped seed leaves; the leaves shift `sw`."""
    for y in range(top + 2, SOIL):
        P(f, x, y, hexof('sp_rose', 7.0 if y < SOIL - 1 else 5.8))
    sprite(f, x - 2 + sw, top, ["LL.LL", "lLsLl"],
           {'L': LEAF(9.2), 'l': LEAF(7.0), 's': hexof('sp_rose', 7.4)})
    P(f, x - 2 + sw, top, LEAF(10.0))
    if shoulder:
        P(f, x, SOIL, hexof('sp_rose', 7.8))
        P(f, x + 1, SOIL, hexof('sp_rose', 6.2))


def lettuce(f, cx, red):
    """A lettuce rosette: frilly leaves round a pale heart; `red` edges them in wine red."""
    rows = [".e.e.",
            "eLHLe",
            "lLHLl",
            "dlLld"]
    edge = hexof('sp_rose', 5.0) if red else LEAF(10.0)
    lg = {'e': edge, 'L': LEAF(8.8), 'H': LEAF(10.0), 'l': LEAF(7.2), 'd': LEAF(5.0)}
    if red:
        lg['l'] = mix(LEAF(7.0), hexof('sp_rose', 4.4), 0.5)
        lg['d'] = hexof('sp_rose', 3.6)
    sprite(f, cx - 2, SOIL - 4, rows, lg)


def marker(f, x, top, tip, leaf=None):
    """A plant marker: a pale wooden label on a stick, its tip dipped in colour and, on some,
    a tiny leaf drawn on it. No writing."""
    for y in range(top + 3, SOIL + 1):
        P(f, x, y, hexof('sp_wood', 8.6))
    P(f, x - 1, top + 1, hexof('sp_wool', 9.6))
    P(f, x - 1, top + 2, hexof('sp_wool', 9.2))
    P(f, x, top + 1, hexof('sp_wool', 9.0))
    P(f, x, top + 2, leaf or hexof('sp_wool', 8.2))
    P(f, x - 1, top, tip)
    P(f, x, top, tip)


def plants(f, k, sways):
    marker(f, 21, 34, hexof('sp_planting_viola', 5.6))
    violas(f)
    marker(f, 30, 33, LEAF(7.6), LEAF(4.6))
    for i, (x, top, fl) in enumerate(((24, 32, False), (28, 31, True))):
        pea(f, x, top, sways[i][k], fl)
    marker(f, 41, 33, hexof('sp_rose', 6.0), LEAF(5.4))
    for i, (x, top, sh) in enumerate(((32, 35, False), (35, 36, True), (38, 35, False))):
        radish(f, x, top, sways[2 + i][k], sh)
    lettuce(f, 43, False)
    lettuce(f, 46, True)


# ---- on the sill

def can(f):
    """A galvanised watering can on the sill at the right: a ribbed cylinder lit from the
    upper left, its arched top handle, a back handle, and a long spout rising to the right
    to a rose. Returns the rose's lip, where a drop gathers."""
    x0, x1, y0, y1 = 50, 58, 46, 56
    shade(f, [(x, y) for y in (y1 + 1,) for x in range(x0 + 1, x1 + 4)], 0.28)
    shade(f, [(x1 + 1, y) for y in range(y0 + 3, y1 + 1)], 0.2)
    T = lambda s: hexof('sp_planting_tin', s)       # noqa: E731
    # the back handle, at the left
    for (x, y) in [(49, 47), (48, 48), (48, 49), (48, 50), (48, 51), (49, 52)]:
        P(f, x, y, T(6.4 if y < 50 else 4.4))
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            u = (x - x0) / (x1 - x0)
            st = 5.0 + 2.8 * math.cos((u - 0.25) * 2.8) - 2.0 * u
            if y in (49, 53):
                st += 1.0                                   # a rolled rib catches the light
            elif y in (50, 54):
                st -= 1.2
            if y == y1:
                st -= 1.4
            if (x, y) in ((x0, y1), (x1, y1)):
                continue
            P(f, x, y, T(st))
    for x in range(x0, x1 + 1):                             # the top rim
        P(f, x, y0 - 1, T(8.8 if x < x0 + 4 else 6.4))
    # the top handle: an arch from back to front
    for (x, y) in [(51, 44), (51, 43), (52, 42), (53, 41), (54, 41), (55, 41), (56, 42), (57, 43), (57, 44)]:
        P(f, x, y, T(7.6 if y < 43 or x < 53 else 5.0))
    # the spout: from low on the front, up and out to the right
    for (x, y) in sk.line(58, 53, 62, 44):
        P(f, x, y, T(6.2))
        P(f, x + 1, y, T(3.0))
    # the rose: a flared cap, tilted down
    sprite(f, 60, 41, [".rR.", "rRRr", ".dd."], {'r': T(6.0), 'R': T(8.6), 'd': T(3.4)})
    return (63.5, 44.0)


def trowel(f):
    """A trowel lying on the sill in front of the box: a turned wooden handle, a steel
    ferrule, a pointed blade lit along its scoop."""
    W = lambda s: hexof('sp_wood', s)               # noqa: E731
    T = lambda s: hexof('sp_planting_tin', s)       # noqa: E731
    shade(f, [(x, 57) for x in range(23, 40)], 0.22)
    rows = [".HHHHh..bBBBBBb...",
            "hHhhhhfbBBBBBBBBBb",
            "hhhhhhfbbbbbbbbb..",
            "........bbbbb....."]
    sprite(f, 22, 54, rows, {'h': W(4.8), 'H': W(7.6), 'f': T(3.4), 'B': T(8.6), 'b': T(5.4)})


def gloves(f):
    """A pair of coral gardening gloves lying at the left of the sill, fingers away from us:
    each a ribbed sage cuff, a palm, a thumb out to the side and four fingers with the sill
    showing between them. The back glove, in shade, lies to the left; the front one, in the
    sun, overlaps its right side."""
    R = lambda s: hexof('sp_rose', s)               # noqa: E731
    back = ["...F.F...",
            "..F.F.F.F",
            "..F.F.F.F",
            "..FPFPFPF",
            "TTPPPPPPp",
            "TTPPPPPPp",
            ".TPPPPPpp",
            "..cCcCcCc",
            "..CcCcCcC"]
    front = ["....F.F...",
             "...F.F.F.F",
             "...F.F.F.F",
             "...FPFPFPF",
             ".oTPPPPPPp",
             "oTTPPPPPPp",
             ".ooPPPPPpp",
             "...cCcCcCc",
             "...CcCcCcC"]
    shade(f, [(x, y) for y in (58,) for x in range(2, 16)], 0.22)
    sprite(f, 0, 51, back, {'F': R(5.4), 'P': R(4.8), 'p': R(3.8), 'T': R(4.4),
                             'c': '#5E7E5C', 'C': '#6E8E6A'})
    sprite(f, 4, 52, front, {'F': R(7.8), 'P': R(7.0), 'p': R(5.8), 'T': R(8.6), 'o': R(3.0),
                             'c': '#7FA07A', 'C': '#9CBC92'})


def seed_packet(f):
    """A seed packet leaning against the box's end: cream paper, a sage band at its crimped
    top, a picture of a viola on a pale sky with a leaf, a little colour bar below. No words."""
    x0, y0 = 5, 39
    V = lambda s: hexof('sp_planting_viola', s)     # noqa: E731
    rows = ["wWwWwWw.",
            "gggggggs",
            "WkkkkkWs",
            "WkPkPkWs",
            "WkpYpkWs",
            "WllLllWs",
            "WkklLkWs",
            "WkLlkkWs",
            "WkkKkkWs",
            "WWWWWWWs",
            "WrWdWyWs",
            "WWWWWWWs",
            "wwwwwwws"]
    lg = {'w': hexof('sp_wool', 8.4), 'W': hexof('sp_wool', 9.6), 's': hexof('sp_wool', 6.4),
          'g': '#7FA07A', 'k': mix(hexof('sp_sky', 8.4), '#FFFFFF', 0.2), 'P': V(4.4), 'p': V(7.4),
          'L': LEAF(6.6), 'l': V(6.0), 'Y': hexof('sp_daffodil', 8.6), 'K': LEAF(4.6),
          'r': hexof('sp_rose', 6.4), 'd': '#7FA07A', 'y': hexof('sp_daffodil', 7.4)}
    sprite(f, x0, y0, rows, lg)
    shade(f, [(x0 + 8, y) for y in range(y0 + 7, y0 + 13)] + [(x0 + 9, y) for y in range(y0 + 9, y0 + 13)], 0.2)


# ---- the bee

# Facing right: wings (haze) over its thorax; a buff tail, yellow, black, yellow bands and a
# dark head; dark fur and legs under it. The anchor is the thorax at column 2, row 1.
BEE = ["..ww..",
       "tYKYH.",
       ".kkk.."]
BEE_C = {'t': '#F2E4C4', 'Y': '#F2BE2E', 'K': '#2C2226', 'H': '#1C1618', 'k': '#3E3032',
         'w': '#FFFFFF'}
BEE_A = {'w': 0.6}

# Where the bee is at each frame: (x, y) of its thorax, or None when it is off the panel,
# and which way it faces. It comes down from the upper left, slows to a hover over the
# violas, settles on a flower, lifts, and goes back out at the left.
BEE_PATH = [None, (-4.6, 21.0), (0.4, 27.2), (6.0, 31.2), (10.6, 32.6), (16.0, 32.0),
            (16.0, 32.0), (16.0, 32.0), (16.0, 32.0), (16.0, 32.0),
            (16.0, 34.0), (16.0, 34.0), (16.0, 34.0),
            (16.0, 32.0), (16.0, 32.0), (16.0, 32.0),
            (11.4, 31.8), (5.6, 30.0), (0.2, 24.6), (-5.0, 18.0)]
BEE_FACE = [1] * 16 + [-1] * 4


def bee_cells(cx, cy, facing):
    """The bee's pixels at a sub-pixel place: each sprite pixel is a unit square laid over
    the grid, so a pixel takes the colours of what covers it weighted by how much.
    Returns {(x, y): (colour, weight)}."""
    acc = {}
    rows = BEE if facing > 0 else [r[::-1] for r in BEE]
    ax = 2 if facing > 0 else len(BEE[0]) - 3
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch not in BEE_C:
                continue
            a = BEE_A.get(ch, 1.0)
            sx, sy = cx + i - ax, cy + j - 1
            for X in (math.floor(sx), math.floor(sx) + 1):
                for Y in (math.floor(sy), math.floor(sy) + 1):
                    w = sk.cover(sx + 0.5, X, 1.0) * sk.cover(sy + 0.5, Y, 1.0) * a
                    if w <= 0.02:
                        continue
                    r = acc.setdefault((X, Y), [0.0, 0.0, 0.0, 0.0])
                    c = rgb(BEE_C[ch])
                    for q in range(3):
                        r[q] += c[q] * w
                    r[3] += w
    return {q: (hexc([v / r[3] for v in r[:3]]), min(1.0, r[3])) for q, r in acc.items()}


def bee(f, k, back):
    pos = BEE_PATH[k]
    if pos is None:
        return
    for (x, y), (c, w) in bee_cells(pos[0], pos[1], BEE_FACE[k]).items():
        if not (0 <= x < N and 0 <= y < N):
            continue
        under = f.get((x, y)) or back(x, y)
        f[(x, y)] = mix(under, c, w)


# ---- the drop

def drop(lip):
    x, y = lip
    p = sk.particle_path(4, x, y, [(4, 0.0, 0.0), (6, 0.0, 1.75), (3, 0.0, 0.0)],
                         '#7FB8E2', '#A8D0EC', size=(1.0, 1.4), fade=2)
    return sk.drift_frames([p], FRAMES)


# ---- the versions

def sways(n):
    """Each swaying plant's offset per frame: one pixel, the breeze passing left to right."""
    return [sk.glide(n, 1, 1, offset=-0.07 * i, speed_ms=SPEED) for i in range(5)]


def compose(v, k, sw):
    f = {}
    garden(f, v.art)
    window(f, v.art)
    sill(f)
    box(f)
    plants(f, k, sw)
    seed_packet(f)
    gloves(f)
    trowel(f)
    lip = can(f)
    return f, lip


def paint(v):
    n = v.n
    glow_at = (14, 10, 22, '#FFF6DC') if v.art else None
    sk.sky(v, STOPS, glow_at=glow_at)
    back = lambda x, y: v.back.get(x, y)[1]          # noqa: E731
    sw = sways(n)
    lip = None
    frames = []
    for k in range(n):
        f, lip = compose(v, k, sw)
        frames.append(f)
    df, lit = drop(lip)
    bad = sk.spacing_problems(lit, n)
    if bad:
        raise ValueError(f'the drop breaks the spacing rule: {bad[:4]}')
    out = []
    for k in range(n):
        f = sk.lay(frames[k], df[k], behind=back)
        bee(f, k, back)
        out.append({p: c for p, c in f.items() if v.free(*p)})
    sk.press(v, out, 'garden', role='anim')


if __name__ == '__main__':
    sk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    sk.review(SLUG, face_keys=(0, 4, 8, 11, 16), art_keys=(0, 4, 8, 11, 16))
    sk.crop_view(SLUG, (0, 24, 34, 44), range(0, 20, 1), 'face', scale=6, name='crop-bee.png')
    sk.crop_view(SLUG, (36, 26, 52, 44), range(0, 20, 2), 'face', scale=8, name='crop-drop.png')
