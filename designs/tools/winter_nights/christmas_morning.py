"""christmas-morning: Christmas morning in the living room. The low sun slants in
through a tall frosted window, warms the wall round it and throws the window's panes in
gold down the mantel front, into the cold firebox and across the box and the rug, dust
turning in the beam; the tree's lights are still on in the corner, soft in the daylight. In the
middle of it all a gift box stands with its lid pushed half off, and a beagle puppy
pops its head up out of it, ducks back down, wags, and pops up again. The art
version adds a pine garland across the top of the wall and a wreath over the mantel."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winter_kit as wk  # noqa: E402
from winter_kit import M, C, noise  # noqa: E402

SLUG = 'christmas-morning'
N = 20
SPEED = 160
META = {"title": "Christmas Morning", "category": "holiday",
        "description": "Low morning sun slants across the presents and a beagle puppy pops up out of "
                       "its gift box by the tree. #christmas #puppy #pixelart"}

# ---- where things are

FLOOR_Y = 47                      # the first row of floor
WIN_X = (-1, 5, 11)               # the window's left jamb (off the panel), mullion and right jamb
WIN_Y = (3, 16, 29, 42)           # its head, its glazing bars and its bottom rail
MANTEL = (16, 44, 28)             # the mantel shelf: x0, x1 and its top row
PILLARS = ((17, 19), (41, 43))
FIREBOX = (20, 40, 35)            # the opening: x0, x1 and its top row
TREE_X, TREE_TOP, TREE_BASE = 59, 3, 52
BOX = (14, 38, 52, 62)            # the puppy's box: front x0, x1, the front rim row, the bottom row
PUP_X, PUP_Y = 16, 38             # the puppy's sprite, top-left, all the way up

# The low sun comes through the window's lower panes and runs down to the right, the glazing
# bar between them throwing a line of shadow along the shaft.
SUN_ROWS = ((23, 28), (30, 41))
SLOPE = 0.6
SUNLIGHT = '#7A5214'
DAYLIGHT = '#28303C'              # the snow's bright daylight, thrown in round the window
WARMTH = '#3C2A10'                # the low sun's warmth on everything on the window's side
# Where the sun lands: the window's panes and bars thrown as a skewed patch of gold down
# the mantel front, across the firebox, the box and the rug: its top row, bottom row, left
# edge on the top row, width, and how far right it leans each row down.
PATCH = (30, 63, 21, 14, 0.35)
PATCH_BARS = (11, 22)             # rows down the patch where the glazing bars fall
PATCH_MULLION = 6                 # the column across it where the mullion falls
PATCHLIGHT = '#6A4410'
# The wall behind the clock stays deep; out from it the morning wall goes from a cool
# blue-grey to warm cream toward the window and the floor.
DEEP = (10, 0, 54, 26)
COOL_WALL, WARM_WALL = '#46506C', '#AE9474'
SHADE = '#34507E'                 # what the shadow side of a thing turns toward

wk.register_ramps({'navy': ['#0C1020', '#11162A', '#161C34', '#1B2340', '#212A4A', '#273254', '#2F3B60', '#38466C',
                            '#43527A', '#505F88']})
wk.register_ramps({'cream': ['#2A2622', '#3C3630', '#524A42', '#6C6256', '#887C6C', '#A49684', '#C0B29C', '#D8CCB4',
                             '#ECE2CC', '#FAF4E4', '#FFFFF6']})
wk.register_ramps({'tan': ['#1C0E06', '#2C160A', '#40200E', '#562C12', '#6E3A16', '#88481A', '#A2581E', '#BC6C26',
                           '#D2843A', '#E4A052', '#F2BC74']})
wk.register_ramps({'blue': ['#080E22', '#0E1834', '#142448', '#1C325E', '#244276', '#2E548E', '#3A68A6', '#4C80BE',
                            '#6698D0', '#88B4E0']})


def put(v, x, y, p):
    if v.free(x, y) and 0 <= x < wk.N and 0 <= y < wk.N:
        v.base.put(x, y, p)


def sunlit(x, y):
    """How much of the low sun reaches (x, y): traced back up the shaft to the window, is it
    a pane (1), a pane's edge (0.5) or a glazing bar (0)?"""
    if x <= WIN_X[2]:
        return 0.0
    y0 = y - (x - 6) * SLOPE
    best = 0.0
    for (a, b) in SUN_ROWS:
        if a + 0.5 <= y0 <= b - 0.5:
            return 1.0
        if a - 0.5 <= y0 <= b + 0.5:
            best = 0.5
    return best


def in_patch(x, y):
    top, bottom, x0, w, lean = PATCH
    c = x - (x0 + lean * (y - top))
    return top <= y <= bottom and -0.5 <= c <= w - 0.5


def patch(x, y):
    """The window's shape where the sun lands: 1 in a pane, 0.5 at the patch's edge, 0 in the
    shadow of a bar or outside it."""
    top, bottom, x0, w, lean = PATCH
    if not in_patch(x, y):
        return 0.0
    r = y - top
    c = x - (x0 + lean * r)
    if r in PATCH_BARS or PATCH_MULLION - 0.25 <= c < PATCH_MULLION + 0.75:
        return 0.0
    return 0.5 if c < 0.5 or c > w - 1.5 or r == bottom - top else 1.0


# ---- the room

def deep(x, y):
    """How far (x, y) is from the deep wall behind the clock, in pixels (0 inside it)."""
    x0, y0, x1, y1 = DEEP
    dx = max(x0 - x, 0, x - x1)
    dy = max(y0 - y, 0, y - y1)
    return math.hypot(dx, dy)


def wall(v):
    """A deep blue wall in the morning's shade behind the clock, the skirting board along its
    foot. morning_wall() lights the rest of it once the light is known."""
    for y in range(FLOOR_Y):
        for x in range(wk.N):
            if y >= FLOOR_Y - 2:
                v.back.put(x, y, M('cream', 6.0 if y == FLOOR_Y - 2 else 4.2, 0.8))
            else:
                v.back.put(x, y, M('navy', 3.0 + 1.6 * y / FLOOR_Y, 0.6))


def morning_wall(v):
    """Out from the deep band behind the clock the wall warms: a cool blue-grey, then warm
    cream toward the window and the floor, with the light that falls on it."""
    for (x, y), p in list(v.back.px.items()):
        if y >= FLOOR_Y - 2 or p[0] != 'm':
            continue
        t = min(1.0, deep(x, y) / 9.0) * max(0.0, min(1.0, (y - 12) / 12))
        if t <= 0:
            continue
        warm = max(0.0, min(1.0, 0.7 * (1 - (x - 12) / 34) + 0.45 * (y - 26) / 20))
        c = wk.mix(wk.ramp_colour(p[1], p[2]), wk.mix(COOL_WALL, WARM_WALL, warm), t)
        v.back.px[(x, y)] = C(v.tinted(c, x, y, 0, 0.6))


def shade(ramp, st, amount=0.42):
    """The shadow side of a thing, away from the window: its colour gone cool."""
    return C(wk.mix(wk.ramp_colour(ramp, st), SHADE, amount))


def floor(v):
    """Oak boards running back to the wall."""
    for y in range(FLOOR_Y, wk.N):
        row = (y - FLOOR_Y) // 3
        for x in range(wk.N):
            joint = (y - FLOOR_Y) % 3 == 2
            seam = (x + row * 9) % 14 == 0
            st = 3.6 + 1.6 * (y - FLOOR_Y) / (wk.N - FLOOR_Y) + 0.5 * (noise(row, (x + row * 9) // 14, 6) - 0.5)
            put(v, x, y, M('timber', st - (1.0 if joint or seam else 0), 0.9))


def rug(v):
    """An oval braided rug: cream with a green ring and a red one."""
    cx, cy, rx, ry = 27.0, 57.5, 22.0, 6.4
    for y in range(FLOOR_Y + 3, wk.N):
        for x in range(wk.N):
            d = math.hypot((x - cx) / rx, (y - cy) / ry)
            if d > 1.0:
                continue
            ring = min(6, int(d * 7))
            braid = (x + 2 * y) % 4 == 0
            if ring == 5:
                p = M('red', 5.6, 0.9)
            elif ring == 3:
                p = M('green', 6.0, 0.9)
            else:
                p = M('cream', (6.6 if ring % 2 == 0 else 6.0) - (0.7 if braid else 0), 0.9)
            put(v, x, y, p)


# ---- the window

SKY = [(4, '#6A98D4'), (15, '#8CB2E2'), (25, '#B8CCE6'), (31, '#ECD6B4'), (35, '#FFDC9C')]
SUN = (2, 34)


def window(v):
    """A tall sash window, white-painted: the bright snowy morning outside with the sun just
    up over the trees, frost in crisp ferns at the corners of the panes."""
    xl, xm, xr = WIN_X
    head, *bars, bottom = WIN_Y
    panes = []
    for top, bot in zip([head] + bars, bars + [bottom]):
        for x0, x1 in ((xl + 1, xm - 1), (xm + 1, xr - 1)):
            panes.append((x0, top + 1, x1, bot - 1))
    for y in range(head - 1, bottom + 1):
        for x in range(0, xr + 1):
            put(v, x, y, M('cream', 6.6 if x == xr else 7.8, 0.8))
        if y >= 26:
            put(v, xr + 1, y, M('navy', 1.6, 0.3))      # the jamb's shadow on the wall
    for x in range(0, xr + 2):
        put(v, x, head - 1, M('cream', 9.0, 0.8))
        put(v, x, bottom + 1, M('cream', 9.4, 0.8))     # the sill
        put(v, x, bottom + 2, M('cream', 5.6, 0.8))
    for p in panes:
        outside(v, p)
        frost(v, p)


def outside(v, pane):
    x0, y0, x1, y1 = pane
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            c = wk.stops_colour(SKY, y)
            d = math.hypot(x - SUN[0], (y - SUN[1]) * 1.1)
            if d < 1.6:
                c = '#FFFDF2'
            elif d < 3.0:
                c = wk.mix(c, '#FFF2C4', 0.8)
            elif d < 7:
                c = wk.mix(c, '#FFE8B0', 0.5 * (7 - d) / 4.0)
            # a far line of snowy spruces against the sun, the lawn under deep snow
            ridge = 36 - (3 if x % 4 == 1 else 2 if x % 4 in (0, 2) else 1)
            if ridge <= y <= 36:
                c = '#E8EEF8' if y == ridge else '#56708C' if x > SUN[0] + 1 else '#8C8C98'
            if y >= 37:
                c = '#FFF6E0' if y == 37 else '#F4F6FA' if y < 40 else '#E2E8F2'
            put(v, x, y, C(c))


FROST_HI, FROST_LO = '#F6F9FF', '#D2E0F4'


def frost(v, pane):
    """Crisp frost: a fern in each bottom corner, a touch in each top corner, the bottom
    edge rimed right across."""
    x0, y0, x1, y1 = pane
    for (dx, dy, hi) in ((0, 0, 1), (1, 0, 1), (2, 0, 1), (0, 1, 1), (1, 1, 0), (0, 2, 1), (0, 3, 0), (1, 4, 0)):
        for x in (x0 + dx, x1 - dx):
            put(v, x, y1 - dy, C(FROST_HI if hi else FROST_LO))
    for x in range(x0, x1 + 1):
        put(v, x, y1, C(FROST_HI))
    for (dx, dy, hi) in ((0, 0, 1), (1, 0, 0), (0, 1, 0)):
        for x in (x0 + dx, x1 - dx):
            put(v, x, y0 + dy, C(FROST_HI if hi else FROST_LO))


# ---- the fireplace and stockings

def fireplace(v):
    """A white-painted mantel with no fire this morning: a cold brick firebox, two logs
    on the grate."""
    mx0, mx1, my = MANTEL
    fx0, fx1, fy = FIREBOX
    for (a, b) in PILLARS:
        for y in range(my + 2, FLOOR_Y):
            for x in range(a, b + 1):
                if x == b:
                    put(v, x, y, shade('cream', 6.0))
                else:
                    put(v, x, y, M('cream', 8.4 if x == a else 7.2, 0.7))
    for y in range(my + 2, fy):
        for x in range(PILLARS[0][1] + 1, PILLARS[1][0]):
            put(v, x, y, M('cream', 6.2 if y > my + 2 else 5.0, 0.7))
    for x in range(fx0, fx1 + 1):
        put(v, x, fy, M('cream', 4.6, 0.6))
    for y in range(fy + 1, FLOOR_Y + 1):
        for x in range(fx0, fx1 + 1):
            depth = min(x - fx0, fx1 - x, y - fy - 1)
            brick = (y - fy) % 3 == 0 or (x + 3 * ((y - fy) // 3)) % 6 == 0
            put(v, x, y, M('brick', 0.6 + 0.4 * min(depth, 3) + (0 if brick else 0.7), 0.4))
    # two logs on the grate, cold
    for (x0, x1, y) in ((24, 37, 43), (21, 32, 45)):
        for x in range(x0, x1 + 1):
            for dy in (0, 1):
                st = (4.0 if dy == 0 else 2.6) + (0.6 if noise(x, y, 81) > 0.7 else 0)
                put(v, x, y + dy, M('timber', st, 0.5))
        put(v, x0, y, M('tan', 5.6, 0.5))
        put(v, x0, y + 1, M('tan', 4.4, 0.5))
    for x in range(23, 39, 3):
        put(v, x, FLOOR_Y, M('stone', 2.0, 0.4))
    for x in range(mx0, mx1 + 1):
        put(v, x, my, M('cream', 9.6, 0.8) if x < mx1 - 1 else shade('cream', 8.0))
        put(v, x, my + 1, M('cream', 6.4, 0.6) if x < mx1 else shade('cream', 6.0))
    for x in range(mx0 + 1, mx1):
        put(v, x, my + 2, shade('cream', 5.0, 0.3 + 0.3 * (x - mx0) / (mx1 - mx0)))


STOCKING = ["WWWW..",
            "wwww..",
            ".RRR..",
            ".RSR..",
            ".RRR..",
            ".RSRR.",
            ".RRRRR",
            "..RRRR"]
STOCKINGS = ((17, 'red', 'cream', True), (33, 'green', 'cream', False), (38, 'red', 'green', False))


def stockings(v):
    y0 = MANTEL[2] + 2
    for (x0, body, stripe, flip) in STOCKINGS:
        for dy, row in enumerate(STOCKING):
            if flip:
                row = row[::-1]
            for dx, ch in enumerate(row):
                if ch == '.':
                    continue
                if ch == 'W':
                    p = M('cream', 9.4 if dx < 2 else 8.4, 0.7)
                elif ch == 'w':
                    p = M('cream', 6.8, 0.7)
                elif ch == 'S':
                    p = M(stripe, 8.0 if stripe == 'cream' else 7.0, 0.7)
                else:
                    shade = (dx < 2 if flip else dx > 3) or dy == len(STOCKING) - 1
                    p = M(body, (7.6 if body == 'green' else 7.0) - (1.2 if shade else 0), 0.7)
                put(v, x0 + dx, y0 + dy, p)


# ---- the tree

def tree_width(y):
    t = (y - TREE_TOP) / (TREE_BASE - TREE_TOP)
    tier = (y - TREE_TOP) % 8
    return 0.8 + 14.0 * t ** 1.05 * (0.78 + 0.22 * tier / 7), tier


def tree(v):
    """A tall spruce in the corner, tiers drooping, the window's light on its left side."""
    pts = {}
    for y in range(TREE_TOP + 1, TREE_BASE + 1):
        hw, tier = tree_width(y)
        for x in range(int(round(TREE_X - hw)), wk.N):
            if x <= TREE_X + hw:
                pts[(x, y)] = tier
    for (x, y), tier in pts.items():
        edge = (x, y + 1) not in pts or tier == 7
        side = (x - TREE_X) / 12.0
        st = 3.2 - 1.6 * side + (0.7 if tier < 3 else 0) - (1.3 if edge else 0)
        put(v, x, y, M('pine', st + (0.6 if noise(x, y, 4) > 0.72 else 0), 0.8))
    return pts


BAUBLE = {'red': ('#FF9A8A', '#D8282C', '#7A1018'), 'gold': ('#FFF2B0', '#E8B030', '#8A5E10'),
          'blue': ('#C8E4FF', '#3A78D8', '#163A7A')}
BAUBLES = [(58, 13, 'red'), (61, 19, 'gold'), (56, 24, 'blue'), (61, 28, 'red'), (54, 31, 'gold'),
           (58, 36, 'blue'), (51, 41, 'red'), (56, 44, 'gold'), (62, 41, 'blue'), (48, 48, 'blue'),
           (60, 49, 'red')]


def baubles(v):
    for (x, y, c) in BAUBLES:
        hi, body, lo = BAUBLE[c]
        put(v, x, y, C(hi))
        put(v, x + 1, y, C(body))
        put(v, x, y + 1, C(body))
        put(v, x + 1, y + 1, C(lo))


# ---- presents, the puppy's box, the paper on the rug

def present(v, x0, x1, y0, y1, paper, ribbon, lid=2):
    mid = (x0 + x1) // 2
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if y < y0 + lid:
                p = M(ribbon, 8.4, 0.9) if x == mid or y == y0 else M(paper, 7.4 if x < x1 else 6.0, 0.9)
                if y == y0 and x != mid:
                    p = M(paper, 8.0, 0.9)
            elif x == mid:
                p = M(ribbon, 7.0 if y < y1 else 5.6, 0.9)
            else:
                p = M(paper, 5.8 - 0.08 * (y - y0), 0.9)
            if x == x1:
                p = shade(p[1], p[2])
            put(v, x, y, p)


def presents(v):
    present(v, 0, 8, 49, 58, 'green', 'red')
    present(v, 2, 7, 45, 48, 'brass', 'red', lid=1)
    present(v, 54, 63, 48, 58, 'cream', 'red')
    present(v, 44, 52, 52, 61, 'blue', 'cream')
    present(v, 52, 59, 57, 63, 'red', 'brass', lid=1)


def puppy_box(v):
    """The puppy's box: red paper with white spots and a gold ribbon, open at the top."""
    x0, x1, rim, bottom = BOX
    mid = (x0 + x1) // 2
    for y in range(rim + 1, bottom + 1):
        for x in range(x0, x1 + 1):
            if x in (mid, mid + 1):
                p = M('brass', 7.2 if x == mid else 5.8, 0.9)
            elif (x - x0 + 2 * ((y - rim) // 3)) % 5 == 2 and (y - rim) % 3 == 2:
                p = M('cream', 8.6 if x < mid else 7.4, 0.9)
            else:
                p = M('red', 6.0 - 0.08 * (y - rim), 0.9) if x < x1 else shade('red', 5.4)
            put(v, x, y, p)
    for x in range(x0 + 1, x1 + 2):
        put(v, x, rim - 2, M('red', 6.4, 0.9))           # the back rim
        put(v, x, rim - 1, M('red', 1.0, 0.4))           # the dark inside
    put(v, x1 + 1, rim - 1, M('red', 4.0, 0.8))
    for x in range(x0, x1 + 1):
        put(v, x, rim, M('red', 7.8 if x < x1 else 6.2, 0.9))
    put(v, mid, rim, M('brass', 8.4, 0.9))
    put(v, mid + 1, rim, M('brass', 7.0, 0.9))
    for y in range(rim - 1, bottom):
        put(v, x1 + 1, y + 1, shade('red', 3.6, 0.5))    # its right side, in shade


LID = (33, 47, 48)                # the lid, slid off to the right: x0, x1 and its top row
BOW = [".OOO...OOO.",
       "OLLLO.OLLLO",
       "OLllLOLllLO",
       "OLlllKlllLO",
       ".OLLLKLLLO.",
       "...OTKTO...",
       "..OTTOTTO..",
       "..TT...TT.."]


def lid(v):
    """The lid pushed half off: slid over to the right, its far end tipping down past the
    box's side, a big gold bow on it."""
    x0, x1, top = LID
    mid = (x0 + x1) // 2 + 1
    for x in range(x0, x1 + 1):
        y = top + (1 if x > BOX[1] + 2 else 0) + (1 if x > BOX[1] + 6 else 0)
        rib = x == mid
        put(v, x, y, M('brass' if rib else 'red', 8.6 if rib else 8.2, 0.9))
        for dy in (1, 2, 3):
            st = (7.0 - dy * 0.6) if rib else (6.6 - dy * 0.8)
            p = M('brass' if rib else 'red', st, 0.9) if x < x1 else shade('red', st)
            if dy == 2 and not rib and (x - x0) % 5 == 2:
                p = M('cream', 8.0, 0.9)
            put(v, x, y + dy, p)
    for dy, row in enumerate(BOW):
        for dx, ch in enumerate(row):
            x, y = mid - 5 + dx, top - 8 + dy
            if ch == 'L':
                put(v, x, y, M('brass', 7.8 if dx < 5 else 6.8, 0.9))
            elif ch == 'l':
                put(v, x, y, M('brass', 4.4, 0.8))
            elif ch == 'K':
                put(v, x, y, M('brass', 8.6, 0.9))
            elif ch == 'T':
                put(v, x, y, M('brass', 6.4, 0.9))
            elif ch == 'O':
                put(v, x, y, M('brass', 3.2, 0.6))


SCRAPS = [   # torn wrapping paper: (x0, y0, rows, ramp); a capital is the paper's face,
             # a small letter a fold in it
    (1, 59, ["..BBb.", ".BBBbB", "BbBBB.", ".bB..."], 'blue'),
    (40, 59, [".GGg..", "GGgGG.", ".GGGgG", "..gG.."], 'green'),
]
CURLS = [((9, 61), 'red'), ((40, 56), 'brass'), ((17, 63), 'brass')]


def scraps(v):
    """Torn wrapping paper crumpled on the floor and the rug, curls of ribbon."""
    for (x0, y0, rows, ramp) in SCRAPS:
        for dy, row in enumerate(rows):
            for dx, ch in enumerate(row):
                if ch != '.':
                    put(v, x0 + dx, y0 + dy, M(ramp, 7.4 if ch.isupper() else 5.2, 0.9))
        put(v, x0 + 2, y0 + 1, M('cream', 8.6, 0.9))
    for ((x, y), ramp) in CURLS:
        for (dx, dy) in ((0, 0), (1, -1), (2, 0), (3, -1), (4, 0)):
            put(v, x + dx, y + dy, M(ramp, 8.2 if dy else 6.8, 0.9))


# ---- the puppy: a beagle, tan with a white blaze and muzzle, long brown ears

HEAD = [".......TTTTt.......",
        ".....TTTTWTTTt.....",
        "....TTTTTWTTTTt....",
        "...TTTTTWWWTTTTt...",
        "...TTTTTWWWTTTTt...",
        "...TTTgETWTgETTt...",
        "...TTTEETWTEETTt...",
        "...TTTTWWWWWTTTt...",
        "....TTWWNNNWWTt....",
        "....tWWWWKWWWWt....",
        ".....wWWWPWWWw.....",
        "......wWWWWWw......",
        ".....TTTWWWTTt.....",
        "....TTTTWWWTTTt....",
        "....TTTTWWWTTTt...."]
EARS = {   # the left ear as (dx, dy) cells; the right ear mirrors it
    'down': [(3, 2), (4, 2), (2, 3), (3, 3), (4, 3)] + [(x, y) for y in range(4, 11) for x in (1, 2, 3)]
            + [(2, 11), (3, 11)],
    'mid': [(3, 2), (4, 2), (1, 3), (2, 3), (3, 3), (4, 3), (0, 4), (1, 4), (2, 4), (3, 4), (0, 5), (1, 5),
            (2, 5), (1, 6)],
    'up': [(4, 1), (5, 1), (3, 0), (4, 0), (5, 0), (2, -1), (3, -1), (4, -1), (1, -2), (2, -2), (3, -2), (1, -3),
           (2, -3)],
}
PAWS = [(5, 'W'), (6, 'W'), (7, 'w'), (11, 'W'), (12, 'W'), (13, 'w')]
BASE = [(28, 50), (29, 50), (28, 49), (29, 49)]
TAIL = [   # the tail wagging up out of the box while the puppy hides, leaning left, upright
           # and right: its stem, then its white tip
    (BASE + [(27, 48), (27, 47), (26, 46)], [(26, 45), (25, 45), (25, 44), (26, 44)]),
    (BASE + [(28, 48), (28, 47), (28, 46)], [(28, 45), (29, 45), (28, 44), (29, 44)]),
    (BASE + [(29, 48), (30, 47), (30, 46)], [(30, 45), (31, 45), (31, 44), (32, 44)])]

# Over the loop: up and looking, a blink, a crouch, a duck into the box, a wag of the tail
# while it hides, then a pop back up that flings its ears.
DROP = [0, 0, 0, 0, 0, 0, 1, 3, 7, 11, 15, 15, 15, 15, 9, 3, -1, 0, 0, 0]
EAR = ['down', 'down', 'down', 'down', 'down', 'down', 'down', 'mid', 'up', 'up', 'up', 'up', 'up', 'up',
       'down', 'down', 'up', 'mid', 'down', 'down']
BLINK = {3}
WAG = {10: 1, 11: 0, 12: 2, 13: 0}
LONG_TONGUE = {0, 1, 4, 5, 18, 19}    # panting while it looks about

HEAD_COL = {'T': ('tan', 8.2), 't': ('tan', 6.8), 'W': ('cream', 9.4), 'w': ('cream', 7.4)}
EAR_COL = ('tan', 5.8)


def puppy_frames(v):
    v.soft_sun = True       # it is lit, but not so hard that its face washes out
    rim = BOX[2]
    out = []
    for k in range(N):
        d = {}
        y0 = PUP_Y + DROP[k]

        def px(x, y, c):
            if y < rim:
                d[(x, y)] = c

        for dy, row in enumerate(HEAD):
            for dx, ch in enumerate(row):
                if ch == '.':
                    continue
                x, y = PUP_X + dx, y0 + dy
                if ch in HEAD_COL:
                    ramp, st = HEAD_COL[ch]
                    c = v.colour(M(ramp, st, 0.8), x, y, k)
                elif ch in 'Eg':
                    if k in BLINK:     # the lid down, a dark lash line under it
                        c = '#4A2812' if dy == 6 else v.colour(M('tan', 8.2, 0.8), x, y, k)
                    else:
                        c = '#FFFFFF' if ch == 'g' else '#1A0E0A'
                elif ch == 'N':
                    c = '#4A3A36' if dx == 8 else '#1A100E'
                elif ch == 'K':
                    c = '#5A2A22'
                elif ch == 'P':
                    c = '#F27A8A'
                px(x, y, c)
        for (ex, ey) in EARS[EAR[k]]:
            for (x, shade) in ((PUP_X + ex, ex <= 1), (PUP_X + len(HEAD[0]) - 1 - ex, ex >= 3)):
                st = EAR_COL[1] - (0.8 if shade else 0) + (0.6 if ey <= 3 and EAR[k] == 'down' else 0)
                px(x, y0 + ey, v.colour(M(EAR_COL[0], st, 0.8), x, y0 + ey, k))
        if DROP[k] <= 1:
            for (dx, ch) in PAWS:
                x = PUP_X + dx
                d[(x, rim)] = v.colour(M('cream', 9.4 if ch == 'W' else 7.6, 0.8), x, rim, k)
        if k in WAG:
            stem, tip = TAIL[WAG[k]]
            for (x, y) in stem:
                lit = x == stem[0][0] or (x, y + 1) not in stem
                d[(x, y)] = v.colour(M('tan', 8.2 if lit else 6.6, 0.8), x, y, k)
            for (x, y) in tip:
                d[(x, y)] = v.colour(M('cream', 9.8 if y == tip[0][1] else 8.6, 0.8), x, y, k)
        if k in LONG_TONGUE:
            d[(PUP_X + 9, y0 + 11)] = '#E86478'
        out.append(d)
    v.soft_sun = False
    return out


# ---- light and movement

def motes(area, avoid, count=10, seed=4):
    """Dust turning slowly in the sunlight: a speck lights where the shaft catches it."""
    rnd = random.Random(seed)
    x0, y0, x1, y1 = area
    out = [dict() for _ in range(N)]
    placed = 0
    while placed < count:
        cx, cy = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        if sunlit(int(cx), int(cy)) < 1:
            continue
        placed += 1
        rx, ry = rnd.uniform(1.5, 3.0), rnd.uniform(1.0, 2.0)
        ph, tw = rnd.random(), rnd.random()
        for k in range(N):
            u = k / N + ph
            x = int(round(cx + rx * math.cos(2 * math.pi * u)))
            y = int(round(cy + ry * math.sin(2 * math.pi * u)))
            if sunlit(x, y) < 1 or wk.near_calm(x, y):
                continue
            if any((x + dx, y + dy) in avoid[k] for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                continue
            if any((x + dx, y + dy) in out[k] for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                continue
            b = 0.5 + 0.5 * math.cos(2 * math.pi * (k / N + tw))
            if b > 0.15:
                out[k][(x, y)] = '#FFFDEE' if b > 0.6 else '#FFE4A4'
    return out


LIGHTS = ['#FFE6A0', '#FF9C8C', '#A8D0FF', '#B8EAA0', '#FFC8F0']


def tree_lights(pts):
    """Small lights on the tree, softer in the daylight, each breathing at its own pace."""
    rnd = random.Random(12)
    spots = []
    for (x, y), tier in sorted(pts.items(), key=lambda p: (p[0][1], p[0][0])):
        if tier in (5, 6) and noise(x, y, 51) < 0.45 and not wk.near_calm(x, y) and x < 63:
            if all(abs(x - a) + abs(y - b) > 3 for a, b in spots) and \
                    all(abs(x - a) > 1 or abs(y - b) > 2 for a, b, _ in BAUBLES):
                spots.append((x, y))
    out = [dict() for _ in range(N)]
    for i, (x, y) in enumerate(spots):
        ph = rnd.randrange(N)
        c = LIGHTS[i % len(LIGHTS)]
        for k in range(N):
            b = 0.5 + 0.5 * math.cos(2 * math.pi * (k + ph) / N)
            out[k][(x, y)] = wk.mix(c, '#2E5034', 0.3 if b > 0.45 else 0.62)
    return out


STAR = [(0, -2), (-1, -1), (0, -1), (1, -1), (-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0), (-1, 1), (1, 1)]


def star_frames():
    """The star on the tree top: it catches the light once a loop."""
    x, y = TREE_X, TREE_TOP
    out = []
    for k in range(N):
        d = {(x + dx, y + dy): ('#FFE070' if dx <= 0 and dy <= 0 else '#D8A030') for (dx, dy) in STAR}
        if k in (6, 7):
            d[(x, y)] = '#FFFFFF'
            d[(x, y - 2)] = '#FFFBE0'
            if k == 6:
                d[(x - 2, y)] = '#FFF6C0'
                d[(x + 2, y)] = '#FFF6C0'
        out.append(d)
    return out


# ---- the art version's extras

def garland_y(x):
    return 3 + int(round(3.2 * abs(math.sin(math.pi * (x - 12) / 20))))


def garland(v):
    """A pine garland swagged across the top of the wall, between the window and the tree."""
    for x in range(12, 53):
        y = garland_y(x)
        for dy in (-1, 0, 1):
            st = 5.6 - 1.2 * dy + (1.0 if noise(x, y + dy, 61) > 0.6 else 0)
            put(v, x, y + dy, M('pine', st, 0.6))
    for x in (12, 32, 52):
        bow(v, x, garland_y(x) - 1)


def bow(v, cx, cy):
    for (dx, dy, st) in ((-2, 0, 6.4), (-1, 0, 7.4), (1, 0, 7.4), (2, 0, 6.4), (-2, 1, 5.2), (2, 1, 5.2),
                         (0, 0, 8.2), (-1, 2, 6.0), (1, 2, 6.0)):
        put(v, cx + dx, cy + dy, M('red', st, 0.8))


def wreath(v):
    """A wreath on the wall over the mantel, lit from the window's side, holly berries
    in threes and a red bow at its foot."""
    cx, cy = 31, 15
    for y in range(cy - 8, cy + 9):
        for x in range(cx - 8, cx + 9):
            d = math.hypot(x - cx, y - cy)
            if not 4.0 <= d <= 7.6:
                continue
            face = ((cx - x) * 0.7 + (cy - y) * 0.7) / d          # toward the light, -1..1
            body = 1.0 - abs(d - 5.8) / 1.8                       # the rounded bough
            tuft = 0.5 if (int(math.atan2(y - cy, x - cx) / (math.pi / 8)) % 2 and d > 5.8) else 0
            put(v, x, y, M('pine', 5.0 + 1.6 * face + 1.4 * body + tuft, 0.6))
    for (bx, by) in ((25, 10), (37, 11), (24, 18), (36, 20)):
        for (dx, dy, st) in ((0, 0, 8.0), (1, 0, 6.8), (0, 1, 6.4)):
            put(v, bx + dx, by + dy, M('red', st, 0.8))
    for (dx, dy, st) in ((-3, 0, 7.0), (-2, 0, 7.8), (-1, 0, 7.0), (1, 0, 7.0), (2, 0, 7.8), (3, 0, 7.0),
                         (-3, 1, 5.6), (3, 1, 5.6), (0, 0, 8.6), (0, 1, 7.0), (-1, 2, 6.4), (1, 2, 6.4),
                         (-2, 3, 5.6), (2, 3, 5.6)):
        put(v, cx + dx, cy + 7 + dy, M('red', st, 0.8))


def garland_lights():
    pts = [(x, garland_y(x) + 1) for x in range(15, 52, 4)]
    out = [dict() for _ in range(N)]
    for i, (x, y) in enumerate(pts):
        c = LIGHTS[i % len(LIGHTS)]
        for k in range(N):
            b = 0.5 + 0.5 * math.cos(2 * math.pi * (k / N + i * 0.37))
            out[k][(x, y)] = c if b > 0.45 else wk.mix(c, '#24402A', 0.5)
    return out


def paint(v):
    wall(v)
    floor(v)
    rug(v)
    ground = dict(v.base.px)
    window(v)
    fireplace(v)
    stockings(v)
    pts = tree(v)
    baubles(v)
    room = dict(v.base.px)
    presents(v)
    puppy_box(v)
    lid(v)
    scraps(v)
    things = {xy for xy, p in v.base.px.items() if room.get(xy) is not p}
    if v.art:
        garland(v)
        wreath(v)

    v.soft_sun = False
    daylight = wk.glow(8, 34, 26, 0.9, squash=0.9)
    warmth = wk.glow(2, 40, 44, 0.5, squash=0.8)

    def beam(x, y, k):
        """The shaft: a haze in the air before the wall, less on what it lands on."""
        s = sunlit(x, y)
        if not s or deep(x, y) == 0 or in_patch(x, y):
            return 0.0
        if v.soft_sun:
            return 0.25 * s
        if (x, y) in things or v.base.px.get((x, y)) is ground.get((x, y), 0):
            return 0.25 * s
        fx0, fx1, fy = FIREBOX
        if fx0 <= x <= fx1 and fy < y <= FLOOR_Y:
            return 0.3 * s       # the cold firebox: keep it dark round the patch of sun
        return 0.7 * s

    def landing(x, y, k):
        s = patch(x, y)
        return s * (0.35 if v.soft_sun else 0.8 if (x, y) in things else 1.0)

    def lit_side(x, y, k):
        return 0.0 if deep(x, y) == 0 else warmth(x, y, k)

    def day(x, y, k):
        return 0.0 if deep(x, y) == 0 else daylight(x, y, k)

    v.tints += [(beam, SUNLIGHT), (landing, PATCHLIGHT), (lit_side, WARMTH), (day, DAYLIGHT)]
    morning_wall(v)
    # The kit puts a flickering backdrop pixel in the light layer even where the scene
    # covers it; hold those still so nothing shows through.
    for (x, y), p in list(v.back.px.items()):
        if (x, y) in v.base.px and p[0] == 'm':
            v.back.px[(x, y)] = C(v.colour(p, x, y, 0))
    pup = puppy_frames(v)
    v.anim('puppy', pup, lit=False)
    v.anim('tree lights', tree_lights(pts), role='light', lit=False)
    v.anim('star', star_frames(), lit=False)
    v.anim('motes', motes((13, 28, 50, 62), pup, count=16), lit=False)
    if v.art:
        v.anim('garland lights', garland_lights(), role='light', lit=False)


if __name__ == '__main__':
    wk.build(SLUG, paint, META, n=N, speed_ms=SPEED, background={"gradient": ['#1B2340', '#2F3B60']})
