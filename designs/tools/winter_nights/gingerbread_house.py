"""gingerbread-house: a gingerbread house on a cake plate on the kitchen table, two
nights before Christmas. It is seen from the front and a little to the side: its
gable end facing the candle, with an arched door, a wreath, a peppermint either
side and a round window, and its long side with two windows of melted-candy glass
that glow and waver from a tealight inside. Piped icing runs along the roof's
edges, the corners, the windows and the base; the roof is shingled in gingerbread
under a lumpy cap of sugar snow, and five gumdrops along the eave light up in turn
like a string of Christmas lights, each throwing its colour on the icing around it.
Sugar snow fills the plate and banks against the walls, glinting here and there;
a gingerbread person stands in it, stepping stones lead to the door, and a candy
cane hooks over the corner of the eave. A red taper in a brass candlestick at the
left flickers and lights the gable, the plate, the tiles and the wall, so the
house throws a blue shadow to the right. A sprig of holly, a glass of milk and two
cookies wait on the table, an iced star cookie hangs in the corner, and snow falls
past the kitchen window. The art version hangs a pine garland across the top,
its lights chasing, with red bows and three star cookies on ribbons, and gives
the house its chimney."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winter_kit as wk  # noqa: E402
from winter_kit import M, C, noise  # noqa: E402

SLUG = 'gingerbread-house'
N = 16
SPEED = 150
META = {"title": "Gingerbread House", "category": "holiday",
        "description": "A gingerbread house on a cake plate by candlelight, gumdrop lights blinking along "
                       "its icing eaves. #gingerbread #christmas #pixelart"}

# ---- where things are

TABLE_Y = 45            # the wall meets the table
EDGE_Y = 61             # the table's front edge
PLATE = (31.0, 52.5, 25.5, 6.0)     # cx, cy, rx, ry of the plate's top

# The house: the gable end faces front-left, the long side front-right, its roof
# slab running back from the gable's right slope.
PEAK_X = 20
RIDGE_Y = 26            # top of the roof's icing edge
EAVE_Y = 37             # the slab's eave row
SLAB_LEN = 20
BASE_Y = 51             # the walls' bottom row
GABLE = (12, 28)        # the gable wall's columns
SIDE = (29, 49)         # the side wall's columns
DOOR = (17, 23, 42)     # x0, x1, top row of the arched door
WINDOWS = [(31, 37, 40, 46), (41, 47, 40, 46)]   # x0, x1, y0, y1 (frame included)
ROUND = (20, 32)        # the gable's round window

DRIPS = [32, 35, 39, 42, 46, 49]                # icing drips under the eave
DRIFT_PEAKS = (13, 14, 27, 28, 29, 41, 42, 49)  # where the snow banks highest against the walls
CHIMNEY = (40, 43)       # its columns (the art version only)
MAN_AT = (30, 47)        # the gingerbread person's top-left
STONES = [(20, 52, 2), (17, 54, 3), (13, 56, 4)]   # stepping stones: x, y, width
SPARKLES = [(9, 51), (16, 57), (25, 55), (38, 55), (45, 56), (53, 49), (27, 29), (36, 30), (43, 53), (32, 57)]

SPLASH_Y = 34            # the top of the tiled backsplash
CANDLE = (2, 4, 33, 47)  # x0, x1 of the taper, its top row, its bottom row
FLAME_AT = (3, 32)       # the wick
MILK = (56, 62, 44, 57)  # x0, x1, rim row, base row
WINDOW_K = (55, 63, 2, 22)   # the kitchen window in the corner: x0, x1, y0, y1

# Candy that gives light rather than takes it: (highlight, body, shade) lit, and dim.
GUMDROPS = {
    'red':   (('#FFB0A0', '#FF3A34', '#C01826'), ('#A0444A', '#741C24', '#4E1018')),
    'green': (('#C8FFB0', '#46E25A', '#1C9A34'), ('#4C8250', '#24562C', '#16381C')),
    'gold':  (('#FFF6C0', '#FFCC2E', '#D08A10'), ('#9C8048', '#6E5418', '#4A3810')),
    'blue':  (('#C8F0FF', '#40B4FF', '#1A6ED8'), ('#4E6C94', '#22406E', '#162A4A')),
}
GLOW_TINT = {'red': '#5A0E0A', 'green': '#0E4414', 'gold': '#5A3E06', 'blue': '#0A2A5A'}
CHAIN = ['red', 'green', 'gold', 'blue']

wk.register_ramps({'milk': ['#2E2C30', '#46424A', '#625E66', '#827E86', '#A29EA6', '#C2BEC4', '#DCD8DC', '#EEEAEC',
                            '#FAF8F8', '#FFFFFF']})


def slab_x(y):
    """The roof slab's left and right columns on row y."""
    xl = PEAK_X + (y - RIDGE_Y)
    return xl, xl + SLAB_LEN


def gable_x(y):
    """The gable triangle's columns on row y (inside its icing edges)."""
    hw = y - RIDGE_Y - 2
    return PEAK_X - hw, PEAK_X + hw


def put(v, x, y, p):
    if v.free(x, y):
        v.base.put(x, y, p)


# ---- the room

def wall(v):
    """A dark warm plaster wall, a shade darker at the ceiling, over a backsplash of
    glazed tiles behind the table that catch the candle's light."""
    for y in range(0, TABLE_Y):
        for x in range(wk.N):
            if y >= SPLASH_Y:
                ty = y - SPLASH_Y - 1
                if y == SPLASH_Y:
                    p = M('timber', 2.6, 0.8)
                elif ty % 4 == 3 or x % 4 == 3:
                    p = M('plaster', 1.2, 0.5)
                else:
                    p = M('plaster', 2.4 + (0.6 if ty % 4 == 0 else 0), 1.0)
            else:
                p = M('plaster', 1.6 + 0.9 * y / TABLE_Y, 0.8)
            v.back.put(x, y, p)



def table(v):
    """A pine kitchen table: the top running back to the wall, long grain, then its front edge."""
    for y in range(TABLE_Y, EDGE_Y):
        d = (y - TABLE_Y) / (EDGE_Y - TABLE_Y)
        for x in range(wk.N):
            board = (x + 3 * (y // 6)) // 11
            g = (noise(board, y // 6, 5) - 0.5) * 0.8
            streak = noise(x // 6 + y * 7, y, 9) < 0.14
            st = 3.0 + 1.6 * d + g - (0.9 if streak else 0)
            if y == TABLE_Y:
                st = 1.6
            put(v, x, y, M('timber', st, 0.8))
    for x in range(wk.N):
        put(v, x, EDGE_Y, M('timber', 6.6, 0.9))
        put(v, x, EDGE_Y + 1, M('timber', 3.6, 0.6))
        for y in range(EDGE_Y + 2, wk.N):
            put(v, x, y, M('timber', 2.4, 0.4))


def window_k(v):
    """The kitchen window in the corner: the snowy night outside, a frame, a sill with snow.
    Returns the glass pixels (where the snow falls)."""
    x0, x1, y0, y1 = WINDOW_K
    glass = []
    mid = (y0 + y1) // 2
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if x in (x0, x1) or y in (y0, y1) or y == mid or x == 59:
                v.base.put(x, y, M('timber', 3.4 if x == x0 or y == y0 else 2.4, 0.6))
            else:
                sky = wk.stops_colour(wk.SKY_NIGHT, 6 + (y - y0) * 1.6)
                v.base.put(x, y, C(sky))
                glass.append((x, y))
    # snowy hills and a lit window far off in the lower panes
    for x in range(x0 + 1, x1):
        if x == 59:
            continue
        top = y1 - 3 + (1 if x in (56, 57, 62) else 0)
        for y in range(top, y1):
            v.base.put(x, y, C('#9AA8CC' if y == top else '#6474A4'))
    v.base.put(61, y1 - 4, C('#FFD27A'))
    # frost in the corners of the panes
    for (x, y) in ((56, y0 + 1), (58, y0 + 1), (60, y0 + 1), (62, y0 + 1), (56, mid + 1), (62, mid + 1)):
        v.base.put(x, y, C('#B6C4DE'))
    for x in range(x0 - 1, x1 + 1):
        v.base.put(x, y1 + 1, M('timber', 5.0, 0.9))
        v.base.put(x, y1 + 2, M('timber', 2.0, 0.5))
    for x in range(x0, x1 + 1):
        v.base.put(x, y1, M('snow', 9.5 if x < 60 else 8.5, 0.6))
    return [(x, y) for (x, y) in glass if y < y1 - 3]


def snow_shadow(x, y):
    """Ramp steps of shade on the plate's snow: the candle is at the left, so the house,
    the gingerbread person and the candy cane each throw a shadow to their right."""
    s = 0.0
    if SIDE[1] < x <= SIDE[1] + 9 and 45 <= y <= BASE_Y:
        s = max(s, 2.2 * (1 - (x - SIDE[1] - 1) / 9))
    mx, my = MAN_AT
    if my + 6 <= y <= my + 7 and mx + 7 <= x <= mx + 10:
        s = max(s, 1.6 - 0.3 * (x - mx - 7))
    if 54 <= y <= 55 and 54 <= x <= 56:
        s = max(s, 1.4)
    return s


def plate(v):
    """A cream cake plate seen from above and in front: its rim, a lip, a shadow under it;
    sugar snow fills it, in drifts against the house."""
    cx, cy, rx, ry = PLATE
    for y in range(int(cy - ry) - 1, int(cy + ry) + 4):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            d = math.hypot((x - cx) / rx, (y - cy) / ry)
            dl = math.hypot((x - cx) / rx, (y - cy - 1.6) / ry)
            ds = math.hypot((x - cx - 1) / rx, (y - cy - 2.8) / ry)
            if d <= 1.0:
                if d > 0.86:
                    st = 7.4 if (x < cx and y < cy) else 6.2 if y < cy else 6.8
                    put(v, x, y, M('ceramic', st, 0.8))
                else:
                    # snow on the plate
                    u = (x - cx) / rx
                    w = 0.5 * math.sin(x / 3.3 + y * 1.3) * (0.5 + noise(x // 4, y // 2, 8))
                    st = 5.4 + w - 0.8 * max(0, u) + (0.5 if d > 0.74 else 0) - snow_shadow(x, y)
                    put(v, x, y, M('icing', st, 0.8 - 0.4 * min(1.0, snow_shadow(x, y))))
            elif dl <= 1.0:
                put(v, x, y, M('ceramic', 5.8 if x < cx - 6 else 4.8, 0.6))
            elif ds <= 1.0 and y > cy:
                p = v.base.get(x, y)
                if p and p[1] == 'timber':
                    put(v, x, y, M('timber', p[2] - 1.6, p[3]))


# ---- the house

def house(v):
    """The walls, roof, icing and candy of the house."""
    gx0, gx1 = GABLE
    sx0, sx1 = SIDE
    # the side wall: facing front, away from the candle, darker under the eave
    for y in range(EAVE_Y + 1, BASE_Y + 1):
        for x in range(sx0, sx1 + 1):
            st = 4.4 - 0.05 * (y - EAVE_Y) - (1.4 if y == EAVE_Y + 1 else 0.5 if y == EAVE_Y + 2 else 0)
            put(v, x, y, M('gingerbread', st, 0.45))
    # the gable end: facing the candle
    for y in range(RIDGE_Y + 2, BASE_Y + 1):
        a, b = gable_x(y) if y <= EAVE_Y - 1 else (gx0, gx1)
        for x in range(a, b + 1):
            put(v, x, y, M('gingerbread', 4.6 - (0.6 if x >= b - 1 and y < EAVE_Y else 0), 1.0))
    roof(v)
    # piped corners and a shell border along the base
    for y in range(EAVE_Y, BASE_Y + 1):
        put(v, gx0, y, M('icing', 7.4 - (1.0 if y % 2 else 0), 0.9))
        put(v, gx1 + 1, y, M('icing', 6.6 - (1.0 if y % 2 else 0), 0.7))
        put(v, sx1, y, M('icing', 5.0 - (0.8 if y % 2 else 0), 0.5))
    for x in range(gx0, sx1 + 1):
        put(v, x, BASE_Y, M('icing', (7.0 if x <= gx1 else 5.8) - (1.0 if x % 2 else 0), 0.7))
    door(v)
    for w in WINDOWS:
        house_window(v, *w)
    round_window(v)
    chimney(v)
    gable_trim(v)
    drifts(v)


def gable_trim(v):
    """Piped lace under the gable's roof edges: a bead on every other row."""
    for y in range(RIDGE_Y + 5, EAVE_Y, 2):
        a, b = gable_x(y)
        put(v, a + 1, y, M('icing', 6.8, 0.8))
        put(v, b - 1, y, M('icing', 5.8, 0.7))


def drifts(v):
    """Sugar snow banked against the walls, left clear in front of the door."""
    x0, x1, _ = DOOR
    for x in range(GABLE[0] - 1, SIDE[1] + 2):
        if x0 - 1 <= x <= x1 + 1:
            continue
        h = 1 + (1 if wk.noise(x // 3, 2, 23) > 0.45 else 0) + (1 if x in DRIFT_PEAKS else 0)
        for r in range(h):
            y = BASE_Y - r
            put(v, x, y, M('icing', (7.6 if r == h - 1 else 6.4) - (0.9 if x > SIDE[0] + 3 else 0), 0.8))



def roof(v):
    """The near slope: courses of gingerbread shingles, a cap of sugar snow along the
    ridge, an icing eave with drips; the roof's edges over both gables, piped."""
    for y in range(RIDGE_Y, EAVE_Y + 1):
        xl, xr = slab_x(y)
        e = EAVE_Y - 1 - y
        course, q = e // 3, e % 3      # q: 0 the tile's lit lower edge, 2 the shadow under the course above
        for x in range(xl, xr + 1):
            u = x - xl
            joint = (u + 2 * course) % 4 == 0 and q > 0
            st = (6.2, 4.9, 3.4)[q] - 0.04 * u - (1.6 if joint else 0)
            put(v, x, y, M('gingerbread', st, 0.7))
    # sugar snow along the ridge, lumpy at its lower edge, its shadow side bluer
    for u in range(0, SLAB_LEN + 1):
        depth = 3 + (1 if wk.noise(u // 3, 1, 17) > 0.5 else 0) + (1 if u in (5, 6, 14) else 0)
        for r in range(depth):
            y = RIDGE_Y + r
            x = slab_x(y)[0] + u
            if x > slab_x(y)[1]:
                continue
            st = 8.0 - 0.06 * u - (1.6 if r == depth - 1 else 0.5 * r)
            put(v, x, y, M('icing', st, 0.7))
    # the roof's edges over the gable: piped icing, a bead every other row
    for y in range(RIDGE_Y, EAVE_Y + 2):
        hw = y - RIDGE_Y
        put(v, PEAK_X - hw, y, M('icing', 7.8 - (0.8 if y % 2 else 0), 0.9))
        put(v, PEAK_X - hw + 1, y, M('icing', 6.2, 0.8))
        xl, _ = slab_x(y)
        if y <= EAVE_Y:
            put(v, xl, y, M('icing', 7.2 - (0.8 if y % 2 else 0), 0.8))
            put(v, xl - 1, y, M('icing', 5.8, 0.7))
    for y in range(RIDGE_Y + 2, EAVE_Y + 1):
        put(v, slab_x(y)[1], y, M('icing', 5.4 - (0.8 if y % 2 else 0), 0.6))
    # the eave: a fat icing edge with drips hanging off it
    el, er = slab_x(EAVE_Y)
    for x in range(el, er + 1):
        put(v, x, EAVE_Y, M('icing', 7.0 if (x % 2) else 6.2, 0.6))
    for x in DRIPS:
        put(v, x, EAVE_Y + 1, M('icing', 5.6, 0.5))
        if x in DRIPS[::2]:
            put(v, x, EAVE_Y + 2, M('icing', 4.6, 0.5))



def door(v):
    """An arched door of darker gingerbread in a piped frame, a wreath and a gumdrop knob."""
    x0, x1, top = DOOR
    for y in range(top, BASE_Y):
        for x in range(x0, x1 + 1):
            if y == top and x in (x0, x1):
                continue
            if x in (x0, x1) or y == top or (y == top + 1 and x in (x0 + 1, x1 - 1)):
                put(v, x, y, M('icing', 7.6 if (x <= x0 + 1 or y == top) else 6.2, 0.9))
            else:
                plank = (x - x0) % 2 == 0
                put(v, x, y, M('gingerbread', 2.2 - (0.7 if plank else 0) + (0.6 if y == top + 1 else 0), 0.8))
    cx, cy = (x0 + x1) // 2, top + 4
    for (dx, dy) in ((-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1)):
        put(v, cx + dx, cy + dy, M('green', 7.6 if dx < 0 or dy < 0 else 5.4, 0.8))
    put(v, cx, cy + 1, C('#F0342E'))
    put(v, x1 - 1, top + 7, C('#FFCC2E'))
    # a peppermint either side of the door
    for (px, py) in ((x0 - 3, top + 2), (x1 + 3, top + 2)):
        for (dx, dy, c) in PEPPERMINT:
            put(v, px + dx, py + dy, M('red', 7.8, 0.7) if c == 'r' else M('icing', 8.0 if dx + dy < 1 else 7.0, 0.8))


def house_window(v, x0, x1, y0, y1):
    """An icing frame, a cross of icing muntins, panes left for the candy glass."""
    mx, my = (x0 + x1) // 2, (y0 + y1) // 2
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if x in (x0, x1) or y in (y0, y1):
                put(v, x, y, M('icing', 6.8 if (y == y0 or x == x0) else 5.6, 0.6))
            elif x == mx or y == my:
                put(v, x, y, M('icing', 5.8, 0.5))
    # a sill of snow and a swag of piping over it
    for x in range(x0 - 1, x1 + 2):
        put(v, x, y1 + 1, M('icing', 7.0 if x < mx else 6.2, 0.6))
    for x in range(x0, x1 + 1):
        put(v, x, y0 - 1, M('icing', 6.0, 0.5) if (x - x0) % 3 != 1 else None)


def window_panes():
    """The candy-glass panes: (x, y, how far from the window's middle)."""
    out = []
    for (x0, x1, y0, y1) in WINDOWS:
        mx, my = (x0 + x1) // 2, (y0 + y1) // 2
        for y in range(y0 + 1, y1):
            for x in range(x0 + 1, x1):
                if x != mx and y != my:
                    out.append((x, y, math.hypot((x - mx) / 3, (y - my) / 3)))
    rx, ry = ROUND
    for (dx, dy) in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)):
        out.append((rx + dx, ry + dy, 0.2 + 0.3 * abs(dx + dy)))
    return out


def round_window(v):
    """A piped ring around the gable's round window."""
    rx, ry = ROUND
    for (dx, dy) in ((-1, -1), (1, -1), (-1, 1), (1, 1), (0, -2), (0, 2), (-2, 0), (2, 0)):
        put(v, rx + dx, ry + dy, M('icing', 7.4 if dx <= 0 and dy <= 0 else 6.2, 0.9))


def chimney(v):
    """The art version's chimney: gingerbread bricks in icing mortar, rising from the roof
    past the ridge, with a cap of snow and its shadow on the shingles below."""
    if not v.art:
        return
    x0, x1 = CHIMNEY
    top, bottom = 18, 31
    for y in range(top + 1, bottom + 1):
        r = y - top - 1
        for x in range(x0, x1 + 1):
            side = x == x1
            mortar = r % 3 == 2 or (x - x0 + (r // 3) * 2) % 4 == 3
            if mortar:
                put(v, x, y, M('icing', 4.0 if side else 5.0, 0.6))
            else:
                put(v, x, y, M('gingerbread', 3.0 if side else 6.0 if x == x0 else 5.0, 0.7))
    for x in range(x0 - 1, x1 + 2):
        put(v, x, top, M('icing', 8.0 if x < x1 else 6.4, 0.7))
    for x in range(x0, x1):
        put(v, x, top - 1, M('icing', 7.6, 0.7))
    for x in (x0 - 1, x0 + 2):
        put(v, x, top + 1, M('icing', 6.4, 0.6))
    for y in range(bottom - 3, bottom + 2):
        x = x1 + 1 + (y - bottom + 3) // 2
        p = v.base.get(x, y)
        if p and p[0] == 'm' and p[1] == 'gingerbread':
            put(v, x, y, M(p[1], p[2] - 1.8, p[3]))


MAN = ["...hhh...",
       "..hEhEh..",
       "..hhmhh..",
       "aBBBBBBBa",
       "...BbB...",
       "...BbB...",
       "..BB.BB..",
       "..ff.ff.."]


def candy(v):
    """A candy-cane post at the corner, a path to the door, a gingerbread person in the snow."""
    # the candy cane: red and white stripes winding up it, its hook over the snow
    px = 52
    for y in range(41, 56):
        for i, x in enumerate((px, px + 1)):
            stripe = ((y + i) // 2) % 2 == 0
            put(v, x, y, M('red', 7.6 - 1.6 * i, 0.6) if stripe else M('icing', 7.6 - 1.4 * i, 0.6))
    for (x, y, s) in ((px, 40, 1), (px, 39, 0), (px - 1, 38, 0), (px - 2, 38, 1), (px - 3, 39, 0), (px - 3, 40, 1)):
        put(v, x, y, M('red', 7.4, 0.6) if s == 0 else M('icing', 7.4, 0.6))
    put(v, px + 1, 39, M('red', 5.6, 0.5))
    put(v, px + 1, 40, M('icing', 6.0, 0.5))
    # stepping stones of gingerbread from the door to the front of the plate
    for (x, y, w) in STONES:
        for dx in range(w):
            put(v, x + dx, y, M('gingerbread', 7.6 if dx < w - 1 else 6.6, 0.9))
            if w > 2:
                put(v, x + dx, y + 1, M('gingerbread', 4.6 if 0 < dx < w - 1 else 3.6, 0.7))
    # the gingerbread person, iced eyes, smile and cuffs, gumdrop buttons
    ox, oy = MAN_AT
    for dy, row in enumerate(MAN):
        for dx, ch in enumerate(row):
            if ch == '.':
                continue
            x, y = ox + dx, oy + dy
            lit = dx < 4
            if ch in 'hBf':
                put(v, x, y, M('gingerbread', (7.6 if lit else 6.4) - (1.2 if ch == 'f' else 0), 0.9))
            elif ch == 'm':
                put(v, x, y, M('gingerbread', 4.6, 0.9))
            elif ch in 'aE':
                put(v, x, y, M('icing', 8.0, 0.8))
            elif ch == 'b':
                put(v, x, y, C('#FF3A34' if dy == 4 else '#46E25A'))


PEPPERMINT = [(0, -1, 'r'), (1, -1, 'w'), (-1, 0, 'w'), (0, 0, 'r'), (1, 0, 'r'), (-1, 1, 'r'), (0, 1, 'w')]


def candle(v):
    """A red taper, lit down its left side, in a brass candlestick on the table."""
    x0, x1, top, bottom = CANDLE
    for y in range(top, bottom + 1):
        for x in range(x0, x1 + 1):
            st = 7.0 if x == x0 else 5.6 if x < x1 else 3.8
            put(v, x, y, M('red', st - 0.06 * (y - top), 0.8))
    put(v, x0, top + 2, M('red', 8.6, 0.8))
    put(v, x0, top + 3, M('red', 8.2, 0.8))
    # a brass candlestick: cup, stem, a wide dish on the table
    for x in range(x0 - 1, x1 + 2):
        put(v, x, bottom + 1, M('brass', 6.4 if x < x1 else 4.4, 0.8))
    for y in (bottom + 2, bottom + 3):
        put(v, x0 + 1, y, M('brass', 5.4, 0.7))
        put(v, x0, y, M('brass', 6.6, 0.8))
    for x in range(x0 - 2, x1 + 3):
        put(v, x, bottom + 4, M('brass', 6.8 if x < x0 + 1 else 5.0, 0.8))
        put(v, x, bottom + 5, M('brass', 3.4, 0.6))


def milk(v):
    """A glass of milk filled near the brim: a thin rim, the milk's bright surface,
    clear glass walls, a highlight down the left, a thick glass foot."""
    x0, x1, rim, base = MILK
    for x in range(x0 + 1, x1):
        put(v, x, rim, M('glass', 7.4 if x < x0 + 3 else 6.0, 0.7))
        put(v, x, rim + 1, M('milk', 9.4 if x < x1 - 2 else 8.2, 0.6))
    for y in range(rim + 1, base - 1):
        put(v, x0, y, M('glass', 6.8, 0.7))
        put(v, x1, y, M('glass', 4.4, 0.6))
        for x in range(x0 + 1, x1):
            if y == rim + 1:
                continue
            st = 7.6 if x == x0 + 2 else 7.0 if x < x0 + 4 else 6.0 if x < x1 - 1 else 4.8
            put(v, x, y, M('milk', st - 0.06 * (y - rim), 0.6))
        if y > rim + 2 and y % 5 != 0:
            put(v, x0 + 1, y, M('milk', 9.0, 0.6))
    for x in range(x0, x1 + 1):
        put(v, x, base - 1, M('glass', 6.0 if x < x1 - 1 else 4.4, 0.6))
        put(v, x, base, M('glass', 7.0 if x < x0 + 3 else 5.0, 0.7))


def cookie(v):
    """Milk and cookies at the right: a gingerbread round piped around its edge and,
    in front of it, a sugar cookie iced white with red and green sprinkles."""
    def disc(cx, cy, rx, ry, top, edge):
        for y in range(int(cy - ry) - 1, int(cy + ry) + 3):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                d = math.hypot((x - cx) / rx, (y - cy) / ry)
                de = math.hypot((x - cx) / rx, (y - cy - 1) / ry)
                if d <= 1.0:
                    put(v, x, y, top(x, y, d))
                elif de <= 1.0:
                    put(v, x, y, edge(x, y))
    disc(59.5, 57.6, 3.8, 1.8,
         lambda x, y, d: M('icing', 7.0 if x < 59 else 5.8, 0.8) if d > 0.6 else M('gingerbread', 6.6, 0.8),
         lambda x, y: M('gingerbread', 3.4, 0.6))
    disc(53.0, 58.6, 4.2, 1.9,
         lambda x, y, d: M('icing', 8.0 - (1.4 if d > 0.6 and x > 53 else 0), 0.8) if d < 0.92 else
         M('gingerbread', 7.0, 0.8),
         lambda x, y: M('gingerbread', 4.0, 0.6))
    for (x, y, c) in ((51, 58, '#F0342E'), (54, 57, '#46E25A'), (53, 59, '#F0342E'), (55, 59, '#46E25A')):
        put(v, x, y, C(c))


HOLLY = ["......gg.....",
         "....gGGg.....",
         "..gGGgg......",
         ".gGgg.rR.....",
         "gg...rRrR....",
         "......rr.gg..",
         ".......gGGg..",
         ".......ggGGg.",
         ".........ggg."]


def holly(v):
    """A sprig of holly on the table at the front left: two leaves, a cluster of berries."""
    ox, oy = 1, 52
    for dy, row in enumerate(HOLLY):
        for dx, ch in enumerate(row):
            x, y = ox + dx, oy + dy
            if ch == 'g':
                put(v, x, y, M('green', 4.4 if dx > 6 else 5.0, 0.8))
            elif ch == 'G':
                put(v, x, y, M('green', 7.6, 0.8))
            elif ch == 'r':
                put(v, x, y, M('red', 5.6, 0.8))
            elif ch == 'R':
                put(v, x, y, M('red', 8.6, 0.9))


STAR_BIG = ["....X....",
            "...XXX...",
            "XXXXXXXXX",
            ".XXXXXXX.",
            "..XXXXX..",
            ".XXX.XXX.",
            ".XX...XX."]
STAR_SMALL = ["...X...",
              "..XXX..",
              "XXXXXXX",
              ".XXXXX.",
              ".XX.XX.",
              ".X...X."]


def cookie_star(v, cx, top, shape, ribbon_from=None):
    """A gingerbread star cookie hanging on a red ribbon, piped around its edge."""
    w = len(shape[0])
    pts = {(cx - w // 2 + dx, top + dy) for dy, row in enumerate(shape) for dx, ch in enumerate(row) if ch == 'X'}
    if ribbon_from is not None:
        for y in range(ribbon_from, top):
            put(v, cx, y, M('red', 6.4, 0.7))
        put(v, cx - 1, top - 1, M('red', 5.0, 0.7))
        put(v, cx + 1, top - 1, M('red', 4.4, 0.7))
    for (x, y) in pts:
        edge = any((x + dx, y + dy) not in pts for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        lit = (x - 1, y) not in pts or (x, y - 1) not in pts
        if edge:
            put(v, x, y, M('icing', 7.6 if lit else 5.6, 0.8))
        else:
            put(v, x, y, M('gingerbread', 7.0 if x <= cx else 5.8, 0.8))


# ---- the art version: a garland of lights and cookie stars on ribbons

def garland_y(x):
    """The garland's lower edge: two swags from hooks at x 0, 32 and 63."""
    u = (x % 32) / 32.0 if x < 63 else 0.0
    return 3.0 + 5.0 * math.sin(math.pi * u)


def garland(v):
    """A pine garland in two swags across the top, a red bow at each hook, and three
    cookie stars hanging from it."""
    for x in range(wk.N):
        yb = int(round(garland_y(x)))
        for y in range(yb - 3, yb + 1):
            d = yb - y
            leaf = noise(x, y, 31)
            if d == 3 and leaf < 0.5:
                continue
            if d == 0 and leaf < 0.3:
                continue
            st = (3.6, 5.2, 6.4, 7.2)[d] - 0.8 * leaf
            put(v, x, y, M('pine', st, 0.7))
    for bx in (0, 32, 63):
        bow(v, bx, 1)
    for (sx, sy) in ((16, 12), (32, 9), (48, 12)):
        cookie_star(v, sx, sy, STAR_SMALL, ribbon_from=int(round(garland_y(sx))) + 1)


def bow(v, cx, cy):
    """A small red ribbon bow: two loops, a knot, two tails."""
    for (dx, dy, st) in ((-2, 0, 7.0), (-1, 0, 6.0), (-2, 1, 5.4), (-1, 1, 4.6), (0, 0, 8.4), (0, 1, 7.4),
                         (1, 0, 6.6), (2, 0, 5.6), (1, 1, 5.0), (2, 1, 4.2), (-1, 2, 6.0), (1, 2, 4.6),
                         (-1, 3, 5.0), (1, 3, 3.8)):
        put(v, cx + dx, cy + dy, M('red', st, 0.8))


def garland_bulbs():
    """Lights hanging under the garland, every five columns, clear of the bows and ribbons."""
    out = []
    for x in range(4, 61, 5):
        if any(abs(x - b) < 3 for b in (0, 16, 32, 48, 63)):
            continue
        out.append((x, int(round(garland_y(x))) + 1))
    return out


# ---- light and movement

CANDLE_FLICKER = wk.flicker(N, seed=1)
TEALIGHT = wk.flicker(N, seed=7, depth=0.7)


def gumdrop_spots():
    """The gumdrops along the eave, left to right as the lights run:
    (x, y of the dome's top, colour)."""
    return [(x, EAVE_Y - 3, CHAIN[i % len(CHAIN)]) for i, x in enumerate(range(32, 49, 4))]


GUMDROP_3 = [(0, 0, 'h'), (-1, 1, 'h'), (0, 1, 'b'), (1, 1, 'b'), (-1, 2, 'b'), (0, 2, 'b'), (1, 2, 's')]


CHASE = [1, 2, 2, 2, 1] + [0] * 11
TWINKLE = [1, 2, 2, 1, 0, 0, 0, 0]


def chase(i, k):
    """How lit gumdrop i is in frame k (0 dim, 1 glowing, 2 full): one light runs along
    the eave, left to right, a gumdrop every three frames, once a loop."""
    return CHASE[(k - 3 * i) % len(CHASE)]


def twinkle(i, k):
    """The garland's lights: a repeating chase, every fourth bulb lit, two runs a loop."""
    return TWINKLE[(k - 2 * i) % len(TWINKLE)]


def gumdrop_frames(spots):
    """The gumdrops per frame, lit, glowing or dim as the light runs along the eave."""
    out = []
    for k in range(N):
        d = {}
        for i, (x, y, col) in enumerate(spots):
            lv = chase(i, k)
            lit, dim = GUMDROPS[col]
            shades = lit if lv == 2 else (lit[1], lit[2], dim[1]) if lv == 1 else dim
            pal = dict(zip('hbs', shades))
            for (dx, dy, c) in GUMDROP_3:
                d[(x + dx, y + dy)] = pal[c]
        out.append(d)
    return out


def gumdrop_tints(spots):
    """Each lit gumdrop throws a little of its colour on the icing and gingerbread around it."""
    out = []
    for i, (gx, gy, col) in enumerate(spots):
        def f(x, y, k, i=i, gx=gx, gy=gy + 1.5):
            if k is None:
                return 0.0
            lv = chase(i, k)
            if lv == 0:
                return 0.0
            d = math.hypot(x - gx, (y - gy) * 1.2)
            if d > 3.6:
                return 0.0
            return (1.0 if lv == 2 else 0.45) * (1 - d / 3.6)
        out.append((f, GLOW_TINT[col]))
    return out


def pane_frames():
    """The panes per frame: gold at the middle, amber at the edges, dimming as the tealight wavers."""
    out = []
    panes = window_panes()
    for k in range(N):
        f = TEALIGHT(k)
        d = {}
        for (x, y, r) in panes:
            idx = 1 + r * 1.6 + (0.86 - f) * 9
            d[(x, y)] = wk.LAMP[max(0, min(len(wk.LAMP) - 1, int(round(idx))))]
        out.append(d)
    return out


# The flame over the wick, a pose per frame: (dx, dy, FLAME index), tip first.
FLAME_STILL = [(0, -4, 3), (0, -3, 1), (0, -2, 0), (0, -1, 0), (-1, -1, 4), (1, -1, 4), (0, 0, 2)]
FLAME_POSES = [
    FLAME_STILL,
    [(0, -5, 4), (0, -4, 2), (0, -3, 1), (0, -2, 0), (0, -1, 0), (-1, -1, 4), (1, -1, 4), (0, 0, 2)],
    [(1, -4, 3), (0, -3, 1), (0, -2, 0), (0, -1, 0), (-1, -1, 4), (1, -2, 4), (0, 0, 2)],
    FLAME_STILL,
    [(0, -3, 2), (0, -2, 0), (0, -1, 0), (-1, -1, 4), (1, -1, 4), (0, 0, 2)],
    [(-1, -4, 3), (0, -3, 1), (0, -2, 0), (0, -1, 0), (-1, -2, 4), (1, -1, 4), (0, 0, 2)],
    [(0, -5, 4), (0, -4, 2), (0, -3, 1), (0, -2, 0), (0, -1, 0), (-1, -1, 4), (1, -1, 4), (0, 0, 2)],
    FLAME_STILL,
]


def flame_frames():
    """The candle flame per frame, never the same pose twice running."""
    x, y = FLAME_AT
    out = []
    for k in range(N):
        d = {}
        for (dx, dy, c) in FLAME_POSES[(k * 5) % len(FLAME_POSES)]:
            d[(x + dx, y + dy)] = wk.FLAME[c]
        out.append(d)
    return out


def sparkles(points, seed=5):
    """Each glint flashes once a loop at its own time: a point, a small cross, a point."""
    rnd = wk.random.Random(seed)
    out = [dict() for _ in range(N)]
    starts = list(range(0, N, max(1, N // len(points))))
    rnd.shuffle(starts)
    for (x, y), s in zip(points, starts):
        out[s % N][(x, y)] = '#E8EEFF'
        out[(s + 1) % N].update({(x, y): '#FFFFFF', (x - 1, y): '#C8D2EE', (x + 1, y): '#C8D2EE',
                                 (x, y - 1): '#C8D2EE', (x, y + 1): '#C8D2EE'})
        out[(s + 2) % N][(x, y)] = '#E8EEFF'
    return out


def paint(v):
    wall(v)
    table(v)
    glass = window_k(v)
    plate(v)
    house(v)
    candy(v)
    candle(v)
    milk(v)
    cookie(v)
    holly(v)
    if v.art:
        garland(v)
    else:
        cookie_star(v, 5, 6, STAR_BIG, ribbon_from=0)
    fx, fy = FLAME_AT
    v.lights.append(wk.glow(fx, fy - 1, 36, 3.2, CANDLE_FLICKER))
    v.tints.append((wk.glow(fx, fy - 1, 22, 0.55, CANDLE_FLICKER), wk.LAMPLIGHT))
    # the tealight inside spills through the windows onto the snow in front
    for (x0, x1, y0, y1) in WINDOWS:
        v.tints.append((wk.glow((x0 + x1) / 2, y1 + 4, 6, 0.6, TEALIGHT, squash=1.6), wk.LAMPLIGHT))
    spots = gumdrop_spots()
    v.tints.extend(gumdrop_tints(spots))
    # The kit's light layer draws above the scene, so a flickering wall pixel hidden
    # behind the house would paint over it: hold the hidden wall still.
    for (x, y), p in list(v.back.px.items()):
        if (x, y) in v.base.px and p[0] == 'm':
            v.back.px[(x, y)] = C(v.colour(p, x, y, 0))
    v.anim('panes', pane_frames(), role='light', lit=False)
    v.anim('gumdrops', gumdrop_frames(spots), role='light', lit=False)
    flame = flame_frames()
    v.anim('flame', flame, lit=False)
    snow = wk.snowfall(N, (WINDOW_K[0] + 1, WINDOW_K[2] + 1, WINDOW_K[1] - 1, WINDOW_K[3] - 4), 5, seed=4,
                       speed=1, sway=0.4)
    snow = [{p: c for p, c in f.items() if p in set(glass)} for f in snow]
    v.anim('snowfall', snow, lit=False)
    v.anim('sparkles', sparkles(SPARKLES), lit=False)
    if v.art:
        bulbs = garland_bulbs()
        fr = []
        for k in range(N):
            d = {}
            for i, (x, y) in enumerate(bulbs):
                lit, dim = GUMDROPS[CHAIN[i % 4]]
                lv = twinkle(i, k)
                d[(x, y)] = lit[0] if lv == 2 else lit[1] if lv == 1 else dim[1]
                d[(x, y + 1)] = lit[1] if lv == 2 else lit[2] if lv == 1 else dim[2]
            fr.append(d)
        v.anim('garland lights', fr, role='light', lit=False)


if __name__ == '__main__':
    wk.build(SLUG, paint, META, n=N, speed_ms=SPEED, background={"gradient": ['#1C1318', '#2F2125']})
