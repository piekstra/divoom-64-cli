"""cafe-counter: the café opens on a rainy morning. The pastry case is the
picture: a long brass-framed glass case lit warm from inside, two croissants
and three muffins on its glass shelf, a berry tart, a chocolate layer cake with
a slice gone and two rows of macarons below. Behind it, cream cups warm upside
down on top of the espresso machine, by its gauge and amber lamp. The back
wall is a chalkboard with a cup chalked low at the left; a neon OPEN sign hangs
in that corner, and in the other a brass pendant lamp over a small window
where rain falls past the houses across the road. The story: the sign goes
dark, sputters and comes on again, its red light spreading over the board,
while the rain runs down the glass. The art version opens the window to the
ceiling behind the lamp and writes the day's menu on the board where the clock
was."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coffee_kit as ck  # noqa: E402
from coffee_kit import M, C, mix, rgb, hexc  # noqa: E402

SLUG = 'cafe-counter'
N = 20
META = {"title": "Morning Café", "category": "everyday",
        "description": "A café opens on a rainy morning: the pastry case glows, cups warm on the machine and the "
                       "OPEN sign flickers on. #coffee #cafe #pixelart"}

ck.register_ramps({
    # chalk on the board, berries, chocolate sponge, cream icing, a muffin's paper case
    'chalk':  ['#2C3230', '#46504C', '#66706A', '#8A928A', '#AEB4AA', '#CCD0C4', '#E4E6DA', '#F6F6EC'],
    'berry':  ['#1E0408', '#3A0810', '#5C0E18', '#841A22', '#AC2A2C', '#D0443A', '#EE6A50', '#FF9C78'],
    'cocoa':  ['#0C0504', '#170A07', '#24110B', '#331910', '#442316', '#58301E', '#6E3F28', '#885034'],
    'icing':  ['#3A3230', '#5C504A', '#82746A', '#A89886', '#CCBCA6', '#E8DAC2', '#F8EEDA', '#FFFAEE'],
    'liner':  ['#2A2422', '#423834', '#5E504A', '#7C6C62', '#9C8A7C', '#BCA896', '#D8C6B0', '#EEE0CA'],
})

# The chalkboard wall: near black slate at the ceiling, a little lighter low down by the case.
WALL = ('#111514', '#262620')
BG = {"gradient": list(WALL)}

# ---- where things stand

CASE_X = (2, 61)          # the pastry case, end to end
CASE_TOP = 38             # its curved glass top's bright edge
SHELF_Y = 47              # the glass shelf
FLOOR_Y = 57              # the case's floor
RAIL_Y = 58               # the brass rail under the glass
CAB_Y = 59                # the walnut cabinet below

MACHINE_X = (14, 50)
WARMER_Y = 31             # the cup warmer's tray
CUPS = (19, 28, 37, 46)   # the upturned cups' middles

# The window at the right: x0 (its jamb), y0 (its head), x1, y1 (its last row of glass), and the row of
# its muntin. On the face it starts below the date, so the rain stays under it; the art version opens
# it to the ceiling.
WIN_FACE = (53, 24, 63, 35, None)
WIN_ART = (53, 1, 63, 35, 17)
LAMP = (58, 13)           # the pendant lamp: its middle column, the row of its shade's rim

SIGN_X = 3                # the neon letters' first column
SIGN_Y = (3, 9, 15, 21)   # each letter's top row: O, P, E, N


# ---- the story: the sign comes on

START = 12                # the story's frame the loop opens on: the sign lit, the moment a still shows


def story(k):
    """The story's own frame for frame k of the loop."""
    return (k + START) % N


def neon_level(k):
    """How bright the OPEN sign is in frame k, 0..1. In the story's own frames: off, a sputter, then on."""
    return {0: 0.0, 1: 0.0, 2: 1.0, 3: 0.1, 4: 0.6, 5: 0.15, 6: 1.0, 7: 0.75}.get(story(k), 1.0)


# ---- light

def case_glow(x, y, k=None):
    """The case's own light, from the strip under its top: strong high up inside, less at the floor."""
    x0, x1 = CASE_X
    if x0 + 2 <= x <= x1 - 2 and CASE_TOP < y < FLOOR_Y + 1:
        t = (y - CASE_TOP) / (FLOOR_Y - CASE_TOP)
        return 2.6 - 1.4 * t
    return 0.0


def spill(x, y, k=None):
    """The case's light thrown up over its top onto the front of the machine behind it."""
    if not (MACHINE_X[0] <= x <= MACHINE_X[1] and WARMER_Y < y < CASE_TOP):
        return 0.0
    return ((y - WARMER_Y) / (CASE_TOP - WARMER_Y)) ** 1.5


SPILL = '#3A2008'


def ceiling(x, y, k=None):
    """Warm light from the lamps over the counter, out of the picture."""
    d = math.hypot((x - 32) / 40, (y - 20) / 22)
    return max(0.0, 1.0 - d) * 1.6


def window_cool(x, y, k=None):
    """The grey morning through the window: a cool wash on what stands near it."""
    d = math.hypot((x - 62) / 16, (y - 30) / 22)
    return max(0.0, 1.0 - d) * 1.3


def neon_reach(x, y):
    """How much of the sign's light falls at (x, y): round the column of letters, reaching down to
    the corner of the case below it."""
    dy = 0 if 3 <= y <= 25 else (3 - y if y < 3 else (y - 25) * 0.7)
    d = math.hypot(x - SIGN_X - 1.5, dy)
    return max(0.0, 1 - d / 10.0) ** 1.3


def neon_tint(x, y, k):
    """The sign's red on what it lights (the chains, the chalk), as bright as the sign in frame k."""
    if k is None:
        return 0.0
    return neon_reach(x, y) * neon_level(k) * 1.2


NEON_TINT = '#6A1C0C'
COOL_TINT = '#0C1626'


# ---- the wall

def wall_colour(x, y, art):
    """The chalkboard: slate, dark at the ceiling, warmed by the case below it and round the lamp."""
    t = min(1.0, y / 40)
    g = [a + (b - a) * t for a, b in zip(rgb(WALL[0]), rgb(WALL[1]))]
    warm = max(0.0, 1 - math.hypot((x - 32) / 42, (y - 40) / 19)) ** 1.2
    g = [g[0] + 44 * warm, g[1] + 22 * warm, g[2] + 6 * warm]
    cx, rim = LAMP
    lamp = max(0.0, 1 - math.hypot((x - cx) / 7, (y - rim - 2) / 9)) ** 1.5
    if y < rim - 4:
        lamp *= 0.4
    g = [g[0] + 40 * lamp, g[1] + 24 * lamp, g[2] + 8 * lamp]
    return hexc([round(v / 2) * 2 for v in g])


def wall(v):
    """The board as the backdrop, the clock's space with it: it runs off every edge of the panel."""
    for y in range(0, CASE_TOP + 1):
        for x in range(64):
            v.back.put(x, y, C(wall_colour(x, y, v.art)))


def neon_wall(v):
    """The sign's red light on the board, frame by frame (only where it changes)."""
    out = [dict() for _ in range(N)]
    for y in range(0, CASE_TOP):
        for x in range(0, 12):
            if v.base.get(x, y) is not None or ck.in_calm(x, y):
                continue
            a = neon_reach(x, y)
            if a <= 0:
                continue
            base = wall_colour(x, y, v.art)
            for k in range(N):
                lv = neon_level(k)
                if lv > 0:
                    out[k][(x, y)] = mix(base, '#D8402A', round(min(0.6, a * lv * 0.7) * 12) / 12)
    return out


# ---- the neon sign

FONT = {
    'O': [".##.", "#..#", "#..#", "#..#", ".##."],
    'P': ["###.", "#..#", "###.", "#...", "#..."],
    'E': ["####", "#...", "###.", "#...", "####"],
    'N': ["#..#", "##.#", "#.##", "#..#", "#..#"],
}
NEON_ON = ('#F0624A', '#FF9C7C')       # the tube half lit, and full
NEON_DIM = '#A23A2A'                   # catching, in the sputter
NEON_OFF = '#4A2620'                   # dark glass


def neon_pixels():
    """The tubes of the letters O, P, E, N, one under the other."""
    px = []
    for ch, y0 in zip('OPEN', SIGN_Y):
        for j, row in enumerate(FONT[ch]):
            for i, c in enumerate(row):
                if c == '#':
                    px.append((SIGN_X + i, y0 + j))
    return px


def neon_frames():
    """The letters, frame by frame: dark glass, catching, half lit or full."""
    px = neon_pixels()
    out = []
    for k in range(N):
        lv = neon_level(k)
        d = {}
        for (x, y) in px:
            if lv >= 0.8:
                d[(x, y)] = NEON_ON[1]
            elif lv >= 0.5:
                d[(x, y)] = NEON_ON[0]
            elif lv > 0:
                d[(x, y)] = NEON_DIM
            else:
                d[(x, y)] = NEON_OFF
        out.append(d)
    return out


def sign_hangers(v):
    """Two fine chains from the ceiling to the sign."""
    pl = v.base
    for x in (SIGN_X, SIGN_X + 3):
        for y in range(0, SIGN_Y[0]):
            pl.put(x, y, M('steel', 3.0 if y % 2 else 4.4, 0.5))


# ---- the window and the rain

# The rainy morning outside, top to bottom: low grey cloud, paler toward the roofs.
SKY = ['#3A4458', '#3F495C', '#454E60', '#4C5466', '#545A6A', '#5E626E', '#686A74', '#727078']
HOUSE = ('#202636', '#2C3244')       # the houses across the road, and their roofs' edge
LIT = '#E8A850'                       # a window lit across the road


def win(art):
    """The window's frame and muntin in the face or the art version."""
    return WIN_ART if art else WIN_FACE


def glass_pixels(art):
    """The window's panes, pixel by pixel."""
    x0, y0, x1, y1, bar = win(art)
    return [(x, y) for y in range(y0 + 1, y1 + 1) for x in range(x0 + 1, x1 + 1) if y != bar]


def window(v):
    """A walnut sash with the street outside: grey cloud, the houses across the road with a lit window
    or two, a street lamp still on, its light lying on the wet road."""
    pl = v.base
    x0, y0, x1, y1, bar = win(v.art)
    for y in range(y0, y1 + 1):
        pl.put(x0, y, M('walnut', 3.6, 0.6))
    for x in range(x0, x1 + 1):
        pl.put(x, y0, M('walnut', 3.0, 0.5))
        if bar:
            pl.put(x, bar, M('walnut', 4.0, 0.6))
    for x in range(x0 - 1, x1 + 1):
        pl.put(x, y1 + 1, M('walnut', 5.4, 0.8))
        pl.put(x, y1 + 2, M('walnut', 2.4, 0.5))
    glass = set(glass_pixels(v.art))
    top = y0 + 1
    for (x, y) in glass:
        t = (y - 2) / 33 if v.art else 0.6 + 0.4 * (y - top) / (y1 - top)
        pl.put(x, y, C(SKY[min(len(SKY) - 1, int(t * len(SKY)))]))
    # the houses: their roofs (rows above the road) and lit windows, lower in the face's short window
    drop = 0 if v.art else 9
    roofs = {54: 12, 55: 13, 56: 14, 57: 14, 58: 13, 59: 12, 60: 10, 61: 10, 62: 10, 63: 10}
    road = 32
    for x, h in roofs.items():
        rt = road - h + drop
        for y in range(rt, road + 1):
            if (x, y) in glass:
                pl.put(x, y, C(HOUSE[1] if y == rt else HOUSE[0]))
    if (55, road - 14 + drop) in glass:
        pl.put(55, road - 14 + drop, C(HOUSE[0]))
    for (x, h) in ((56, 10), (57, 10), (62, 7), (63, 7), (56, 6), (57, 6)):
        if not v.art and h != 6:
            continue
        y = road - h + (drop // 2 if h < 8 else drop)
        if (x, y) in glass:
            pl.put(x, y, C(LIT))
    lamp_y = road - 10 + drop
    for y in range(lamp_y + 1, road + 1):
        pl.put(60, y, C('#141824'))
    pl.put(59, lamp_y, C('#141824'))
    pl.put(60, lamp_y, C('#141824'))
    pl.put(59, lamp_y + 1, C('#FFE6A8'))
    for x in range(54, 64):
        for y in range(road + 1, y1 + 1):
            pl.put(x, y, C('#262C3C' if y == road + 1 else '#303646'))
    for y in range(road + 1, y1 + 1):
        pl.put(59, y, C('#9A7A56' if y % 2 == 0 else '#6A5444'))


RAIN = ('#C8D2E0', '#9CA8BC', '#7C889E', '#626E84')


def rain_frames(art):
    """Rain falling past the window, and drops running down the glass. The streaks fall 4 rows a frame
    and drift a column every fourth row, so in 20 frames they fall four 20-row tiles and drift two
    widths of the glass: the loop closes."""
    glass = set(glass_pixels(art))
    out = [dict() for _ in range(N)]
    streaks = ((0, 0), (6, 7), (3, 14), (8, 3), (1, 10), (5, 17))
    for k in range(N):
        d = out[k]
        for (sx, sy) in streaks:
            for tile in range(-20, 41, 20):
                y = (sy + 4 * k) % 20 + tile
                for j in range(5):
                    yy = y - j
                    x = 54 + (sx - k + (j + (sy + 4 * k) % 4) // 4) % 10
                    if (x, yy) in glass:
                        d[(x, yy)] = RAIN[min(3, j)]
    # drops running down the glass, a trail behind each
    x0, y0, x1, y1, bar = win(art)
    runners = ((57, 0.0), (61, 0.5)) if art else ((61, 0.3),)
    for k in range(N):
        d = out[k]
        for (rx, ph) in runners:
            y = y0 + 1 + int(((k / N + ph) % 1.0) * (y1 - y0))
            x = rx + (1 if (y // 7) % 2 else 0)
            if (x, y) in glass:
                d[(x, y)] = '#F0F4F8'
                for t in (1, 2, 3):
                    if (x, y - t) in glass:
                        d[(x, y - t)] = RAIN[t]
    return out


def pendant(v):
    """A brass dome lamp hanging on its cord in the corner, the bulb lit under it."""
    pl = v.base
    cx, rim = LAMP
    for y in range(0, rim - 4):
        pl.put(cx, y, M('graphite', 4.0 if y % 3 else 5.0, 0.6))
    rows = {rim - 4: (-1, 1), rim - 3: (-2, 2), rim - 2: (-3, 3), rim - 1: (-4, 4)}
    for y, (a, b) in rows.items():
        for x in range(cx + a, cx + b + 1):
            st = 5.6 if x < cx - 1 else 4.0 if x < cx + 2 else 2.6
            if y == rim - 4:
                st += 0.8
            pl.put(x, y, M('brass', st, 0.6))
    for x in range(cx - 4, cx + 5):
        pl.put(x, rim, C('#FFD27A') if abs(x - cx) < 3 else M('brass', 6.8, 0.8))
    pl.put(cx - 1, rim + 1, C('#FFD898'))
    pl.put(cx, rim + 1, C('#FFF6DA'))
    pl.put(cx + 1, rim + 1, C('#FFD898'))
    pl.put(cx, rim + 2, C('#FFE6A8'))


def lamp_glow(x, y, k=None):
    """The pendant's light: round the bulb, and a cone falling from it."""
    cx, rim = LAMP
    if y <= rim:
        return 0.0
    d = math.hypot(x - cx, (y - rim) * 0.7)
    cone = abs(x - cx) <= 2 + (y - rim) * 0.45
    return (max(0.0, 1 - d / 20) * (1.0 if cone else 0.45)) * 2.4


# ---- the machine behind the case

def machine(v):
    """The top of the espresso machine behind the case: cups upside down on its warmer, a rail round
    them, and the polished front with a pressure gauge and an amber lamp."""
    pl = v.base
    x0, x1 = MACHINE_X
    for x in range(x0, x1 + 1):
        pl.put(x, WARMER_Y, M('chrome', 7.0 if x < 24 else 5.6 if x < 40 else 4.2, 0.7))
        pl.put(x, WARMER_Y + 1, M('chrome', 1.4, 0.3))
        for y in range(WARMER_Y + 2, CASE_TOP):
            t = (y - WARMER_Y - 2) / max(1, CASE_TOP - WARMER_Y - 3)
            st = 5.0 - 1.6 * t
            if x == x0:
                st = 6.2 - t
            elif x == x1:
                st = 2.0
            elif x == x1 - 1:
                st = 3.0
            pl.put(x, y, M('steel', st, 0.6))
    for x in (x0, x1):
        for y in range(WARMER_Y - 3, WARMER_Y):
            pl.put(x, y, M('chrome', 6.6 if x == x0 else 3.6, 0.7))
        pl.put(x, WARMER_Y - 4, M('chrome', 7.8, 0.8))
    # the gauge: a chrome ring, a cream face, a needle
    gx, gy = 44, 35
    for y in range(gy - 2, gy + 3):
        for x in range(gx - 2, gx + 3):
            d = math.hypot(x - gx, y - gy)
            if d <= 1.3:
                pl.put(x, y, M('ceramic', 6.6, 0.6))
            elif d <= 2.6:
                pl.put(x, y, M('chrome', 7.0 if (x < gx and y < gy) else 2.6, 0.7))
    pl.put(gx, gy, M('graphite', 0.6, 0.0))
    pl.put(gx + 1, gy - 1, C('#B83A22'))
    pl.put(19, 35, C('#FFC060'))
    pl.put(20, 35, C('#D07A28'))
    for cx in CUPS:
        ck.cup_upturned(pl, cx, WARMER_Y - 1)


def chalk_cup(v):
    """A cup drawn in chalk on the board, low at the left, steam curling over it."""
    pl = v.base
    rows = ["...a..a...",
            "..a..a....",
            "...a..a...",
            "..........",
            "bbbbbbb...",
            "b.....bbb.",
            "b.....b.b.",
            ".b...b.bb.",
            "..bbb.....",
            "bbbbbbbbb."]
    sprite(pl, 2, 27, rows, {'a': M('chalk', 1.6, 0.5), 'b': M('chalk', 2.6, 0.5)})


# ---- the pastry case

def case_body(v):
    """The case: its dim inside, the light strip under the glass top, the glass shelf, the floor and
    the brass ends and rail."""
    pl = v.base
    x0, x1 = CASE_X
    # inside, behind the pastries: the dim back of the case, lit from the strip above
    for y in range(CASE_TOP + 1, FLOOR_Y):
        for x in range(x0 + 2, x1 - 1):
            pl.put(x, y, M('walnut', 2.2 - (y - CASE_TOP) * 0.06, 0.4))
    # the light strip under the top
    for x in range(x0 + 2, x1 - 1):
        pl.put(x, CASE_TOP + 1, C('#FFE6B0') if 4 <= x <= 59 else M('brass', 4.0, 0.5))
    # the curved glass top: a bright edge, the glass under it
    for x in range(x0 + 1, x1):
        pl.put(x, CASE_TOP, M('glass', 7.6 if x < 24 else 6.4 if x < 44 else 5.2, 0.8))
    # the glass shelf
    for x in range(x0 + 2, x1 - 1):
        pl.put(x, SHELF_Y, M('glass', 6.0, 0.6))
        pl.put(x, SHELF_Y + 1, M('glass', 3.0, 0.4))
    # the floor, mirror-bright where the light lands
    for x in range(x0 + 2, x1 - 1):
        pl.put(x, FLOOR_Y, M('brass', 4.6, 0.6))
    # brass ends
    for y in range(CASE_TOP, RAIL_Y + 1):
        pl.put(x0, y, M('brass', 5.8, 0.8))
        pl.put(x0 + 1, y, M('brass', 3.8, 0.6))
        pl.put(x1 - 1, y, M('brass', 3.6, 0.6))
        pl.put(x1, y, M('brass', 2.4, 0.5))
    for x in range(x0, x1 + 1):
        pl.put(x, RAIL_Y, M('brass', 6.4 if x < 30 else 5.0, 0.8))


def cabinet(v):
    """The walnut cabinet under the case, in three sunk panels."""
    pl = v.base
    x0, x1 = CASE_X
    for y in range(CAB_Y, 64):
        for x in range(x0, x1 + 1):
            st = 3.0
            panel = (y in range(CAB_Y + 1, 63)) and ((x - x0) % 20 not in (0, 1))
            if panel:
                st = 2.2
                if y == CAB_Y + 1:
                    st = 1.4
                if (x - x0) % 20 == 2:
                    st = 1.6
            pl.put(x, y, M('walnut', st, 0.5))
    for x in range(0, 64):
        if x < x0 or x > x1:
            for y in range(CAB_Y, 64):
                pl.put(x, y, M('walnut', 1.4, 0.3))


def sprite(pl, x0, y0, rows, legend):
    """Paint a little sprite: rows of characters, each a key of legend (a material); '.' is left alone."""
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            if c in legend:
                pl.put(x0 + i, y0 + j, legend[c])


CROISSANT = ["....hHHh....",
             "..hHdHHHdh..",
             ".hHdHHHHHdm.",
             "hHdHMMMMMmdm",
             "Hdm......mdm",
             "dm........ms"]


def croissant(pl, x0, base):
    """A croissant, 12 wide, seen a little from above: a fat middle roll, its horns curling down."""
    lg = {'H': M('pastry', 6.4, 0.7), 'h': M('pastry', 5.4, 0.7), 'M': M('pastry', 4.6, 0.6),
          'm': M('pastry', 3.8, 0.6), 'd': M('pastry', 2.0, 0.5), 's': M('pastry', 1.4, 0.4)}
    sprite(pl, x0, base - len(CROISSANT) + 1, CROISSANT, lg)


MUFFIN = [".hHHHh.",
          "hHHbHHm",
          "hHbHHmm",
          "dmmmmmd",
          ".pqpqp.",
          ".pqpqp.",
          ".rrrrr."]


def muffin(pl, x0, base, berry=True):
    """A muffin, 7 wide: a domed brown top, blueberries in it, over a pleated paper case."""
    lg = {'H': M('pastry', 4.4, 0.7), 'h': M('pastry', 3.6, 0.7), 'm': M('pastry', 2.6, 0.6),
          'd': M('pastry', 1.6, 0.5), 'b': M('ube', 3.0, 0.5) if berry else M('pastry', 4.4, 0.7),
          'p': M('liner', 5.6, 0.6), 'q': M('liner', 3.8, 0.6), 'r': M('liner', 2.4, 0.5)}
    sprite(pl, x0, base - len(MUFFIN) + 1, MUFFIN, lg)


TART = ["..cCCCCCCCCc..",
        ".cRrRrRRrRrRc.",
        "cRrRRrRrRRrRrc",
        "cCrRrRRrRrRrCc",
        ".fFfFfFfFfFfF.",
        "..sssssssssss."]


def tart(pl, x0, base):
    """A berry tart, 14 wide, a little from above: a golden fluted crust heaped with red berries."""
    lg = {'c': M('pastry', 4.6, 0.7), 'C': M('pastry', 5.8, 0.7), 'R': M('berry', 5.0, 0.7),
          'r': M('berry', 3.2, 0.6), 'f': M('pastry', 4.4, 0.6), 'F': M('pastry', 2.8, 0.5),
          's': M('pastry', 1.2, 0.4)}
    sprite(pl, x0, base - len(TART) + 1, TART, lg)
    for (dx, dy) in ((3, 1), (7, 2), (10, 1)):
        pl.put(x0 + dx, base - len(TART) + 1 + dy, M('berry', 7.0, 0.8))


CAKE = ["....kk.......",
        "..iIIIIIIi...",
        ".iIIIIIIIIiS.",
        "pPpPpPpPpPpSL",
        "cCCCCCCCCCcLS",
        "cCCCCCCCCCcSL",
        "cCCCCCCCCCcLS",
        ".cCCCCCCCCcSL",
        "ddddddddddddd",
        ".....gGg....."]


def cake(pl, x0, base):
    """A chocolate layer cake on a glass stand, a slice gone at the right, its layers showing in the cut."""
    lg = {'i': M('icing', 3.4, 0.7), 'I': M('icing', 4.4, 0.7), 'k': M('berry', 5.0, 0.8),
          'p': M('icing', 3.0, 0.6), 'P': M('icing', 5.0, 0.7),
          'C': M('cocoa', 4.4, 0.6), 'c': M('cocoa', 2.6, 0.5),
          'L': M('icing', 3.2, 0.5), 'S': M('cocoa', 6.0, 0.5), 'd': M('glass', 5.0, 0.7),
          'g': M('glass', 3.0, 0.6), 'G': M('glass', 4.4, 0.6)}
    sprite(pl, x0, base - len(CAKE) + 1, CAKE, lg)


MACARON = ["sSSs",
           "ffff",
           ".tt."]
MAC_COLOURS = {'rose': ('#E89AA6', '#C87482', '#A85A68'), 'pist': ('#C4D88E', '#9CB46C', '#7A9050'),
               'lemon': ('#F6DE8A', '#D8BA62', '#B09444'), 'lilac': ('#C8AEE0', '#A48CC0', '#806AA0')}


def macaron(pl, x0, base, kind):
    """A macaron, 4 wide: two pastel shells and the cream between them."""
    a, b, c = MAC_COLOURS[kind]
    lg = {'S': C(a), 's': C(b), 'f': M('icing', 5.4, 0.6), 't': C(c)}
    sprite(pl, x0, base - 2, MACARON, lg)


def pastries(v):
    """Croissants and muffins on the shelf; the tart, the cake and the macarons on the floor."""
    pl = v.base
    s = SHELF_Y - 1
    croissant(pl, 5, s)
    croissant(pl, 17, s)
    for x0 in (32, 40, 48):
        muffin(pl, x0, s, berry=x0 != 40)
    f = FLOOR_Y - 1
    tart(pl, 5, f)
    cake(pl, 21, f + 1)
    for i, kind in enumerate(('rose', 'pist', 'lemon')):
        macaron(pl, 42 + i * 5, f - 3, kind)
    for i, kind in enumerate(('lilac', 'rose', 'pist', 'lemon')):
        macaron(pl, 40 + i * 5, f, kind)


# ---- the art version: the day's menu on the board

CHALK_FONT = {
    'C': [".##", "#..", "#..", "#..", ".##"],
    'O': [".#.", "#.#", "#.#", "#.#", ".#."],
    'F': ["###", "#..", "##.", "#..", "#.."],
    'E': ["###", "#..", "##.", "#..", "###"],
}


def chalk_text(pl, x, y, text, step):
    """Chalk capitals, 3 wide with a column between: a little uneven, as a hand writes them."""
    for n, ch in enumerate(text):
        for j, row in enumerate(CHALK_FONT[ch]):
            for i, c in enumerate(row):
                if c == '#':
                    pl.put(x + i, y + j, M('chalk', step - (0.8 if (i + j + n) % 4 == 0 else 0), 0.5))
        x += 4


def menu(v):
    """The day's menu written on the board where the clock was: a heading, a flourish, four lines of
    chalk scrawl with a price at the end of each."""
    pl = v.base
    chalk_text(pl, 21, 3, 'COFFEE', 5.2)
    for x in range(17, 47):
        y = 10 if (x - 17) % 10 < 5 else 11
        if x in (31, 32):
            continue
        pl.put(x, y, M('chalk', 2.8, 0.5))
    pl.put(31, 9, M('chalk', 3.6, 0.5))
    pl.put(32, 10, M('chalk', 3.6, 0.5))
    words = ((5, 3, 4), (4, 6), (3, 5, 3), (6, 4))
    for i, ws in enumerate(words):
        y = 14 + i * 3
        x = 15
        for w in ws:
            for j in range(w):
                pl.put(x + j, y + (1 if (x + j) % 3 == 1 else 0), M('chalk', 3.8, 0.5))
            x += w + 1
        for j in range(x + 1, 41):
            if j % 2 == 0:
                pl.put(j, y + 1, M('chalk', 1.6, 0.5))
        for (dx, dy) in ((0, 0), (1, 1), (2, 0), (4, 0), (4, 1), (5, 1)):
            pl.put(43 + dx, y + dy, M('chalk', 4.4, 0.5))


def paint(v):
    """Paint the face (v.art False) or the art version into v."""
    wall(v)
    sign_hangers(v)
    window(v)
    pendant(v)
    chalk_cup(v)
    machine(v)
    case_body(v)
    pastries(v)
    cabinet(v)
    if v.art:
        menu(v)
    v.lights.append(case_glow)
    v.lights.append(ceiling)
    v.lights.append(lamp_glow)
    v.tints.append((window_cool, COOL_TINT))
    v.tints.append((neon_tint, NEON_TINT))
    v.tints.append((spill, SPILL))
    v.anim('neonwall', neon_wall(v), role='light', lit=False)
    v.anim('neon', neon_frames(), lit=False)
    v.anim('rain', rain_frames(v.art), lit=False)


if __name__ == '__main__':
    ck.build(SLUG, paint, META, n=N, speed_ms=170, background=BG)
