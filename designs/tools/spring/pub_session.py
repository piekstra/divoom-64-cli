"""pub-session: Pub Session, the third design of Spring Arrives (2027-03-17, St Patrick's Day).

The picture. A traditional music session round a small table in a pub on a spring
evening, warm and close. Three players sit round a dark round table, small and seen
side-on: at the left a fiddler in a moss-green jumper, the fiddle under his chin and the
bow across it; behind the table a whistle player in a cream knitted jumper, her tin
whistle angled down from her lips; at the right, in front of the hearth, a drummer in a
rust jumper with a frame drum upright on her knee. On the table stand a pint of dark
stout and a pint of amber ale (plain glasses, no marks) and a little jug of shamrock with
a primrose in it. Behind them the wall is dark wood panelling below and pale cream lime
wash above; a brass wall lamp with a warm shade lights the upper left. At the right a
stone hearth holds a turf fire: dark sods stacked on a bed of embers, low flames along
them, its light warm on the stone, the drummer, the panelling and the flagstone floor.

The loop, 20 frames at 180 ms (3.6 s), calm and seamless. The fire breathes: its embers
brighten and dim once a loop and its low flames rise and fall slowly, each on its own
phase; the firelight on the room swells with it. The fiddle bow moves in two long
strokes held at each end. The whistle player's fingers shift between three held
fingerings. The drummer's hand taps the skin three times, each pose held 3-4 frames.
Nothing else moves.

The face. The clock and date sit on the cream lime-washed wall (x 12-52, y 4-24), which
runs off the top and sides of the panel; the panelling's rail is at row 27. The lamp is
in the left column; the chimney breast, lime-washed above the mantel with a small framed
landscape on it, rises in the right column (x 54-63).

The art version is the full room: a small-paned window in the middle of the wall shows
the spring dusk (spring_kit SKY_DUSK) over dark hills, a jug of daffodils on its sill, and
a ceiling beam crosses the top.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spring_kit as sk  # noqa: E402
from spring_kit import N, mix, noise, rgb, hexc, contrast  # noqa: E402

SLUG = 'pub-session'
FRAMES = 20
SPEED = 180
META = {"title": "Pub Session", "category": "holiday",
        "description": "Fiddle, tin whistle and frame drum play round a pub table by a glowing turf fire "
                       "on a spring evening. #stpatricksday #tradmusic #pixelart"}

RAIL = 27                    # the panelling's top rail
FLOOR = 55                   # the flagstones start here
LAMP = (5, 14)               # the wall lamp's shade
FIRE = (56, 48)              # the heart of the turf fire
OPEN = (51, 40, 61, 53)      # the hearth's opening, x0 y0 x1 y1

# ---- this picture's own colours

WALL_TOP = '#D9CDB0'         # lime wash high on the wall, out of the lamp
WALL_LOW = '#E6DBBF'         # lime wash low on the wall, warmed by the room
WALL_LAMP = '#F7EED6'        # where the lamp falls on it
SHADE = ['#FFF2C8', '#FFD88A', '#E8A850', '#A86A2C']   # the lamp's shade, bright to its rim
BRASS = ['#5A4020', '#9A7434', '#D8B060']
FLAME = ['#FFF4C0', '#FFD25A', '#FF9C2C', '#E0601C', '#9A2E14']   # core .. tip
EMBER = ['#3A140C', '#7A2610', '#C2481A', '#F07A28', '#FFB050']
TURF = ['#1E1210', '#36221A', '#523426', '#6E4A34']
SOOT = '#1A1312'
FIRE_TINT = (78, 38, 8)      # what the fire's swell adds, at most

SKIN = '#E2A27C'
SKIN_SH = '#B6745A'


def rampc(ramp, s):
    """A kit ramp's colour at a fractional step, mixed between its two nearest steps."""
    r = sk.paint_kit.RAMPS[ramp]
    s = max(0.0, min(len(r) - 1.0, s))
    i = min(len(r) - 2, int(math.floor(s)))
    return mix(r[i], r[i + 1], s - i)


def lamp_light(x, y):
    d = math.hypot(x - LAMP[0], (y - LAMP[1]) * 1.2)
    return 0.0 if d > 34 else 1.6 * (1 - d / 34) ** 1.5


def fire_light(x, y):
    d = math.hypot(x - FIRE[0], (y - FIRE[1]) * 1.25)
    return 0.0 if d > 40 else 3.2 * (1 - d / 40) ** 1.6


WARM_FIRE = (70, 30, 4)      # the fire's steady warmth on what is near it
WARM_LAMP = (26, 16, 2)


def warm(c, x, y, recv=1.0):
    """A colour warmed by the fire's and the lamp's steady light where they fall."""
    a = recv * min(1.0, fire_light(x, y) / 3.2)
    b = recv * min(1.0, lamp_light(x, y) / 1.6)
    r = rgb(c)
    return hexc([r[i] + WARM_FIRE[i] * a + WARM_LAMP[i] * b for i in range(3)])


def lit(ramp, base, x, y, recv=1.0):
    """A material at (x, y) in the room's steady light: the lamp from the upper left, the
    fire from the lower right, each adding steps and a warm cast."""
    return warm(rampc(ramp, base + recv * (lamp_light(x, y) + fire_light(x, y))), x, y, recv)


# ---- the wall: lime wash above, panelling below

def wall_colour(x, y):
    t = y / RAIL
    c = mix(WALL_TOP, WALL_LOW, t ** 0.8)
    d = math.hypot(x - LAMP[0], (y - LAMP[1] + 1) * 1.1)
    if d < 16:
        c = mix(c, WALL_LAMP, 0.85 * (1 - d / 16) ** 1.3)
    # the faintest mottle of lime wash, still
    c = mix(c, '#CFC3A6', 0.25 * max(0.0, noise(x // 3, y // 2, 41) - 0.55))
    return c


def panelling(f):
    """Dark wood panelling from the rail down to the floor: a lit cap rail, stiles and rails
    framing sunk panels with a lit top-left bevel and a shaded bottom-right one."""
    for y in range(RAIL, FLOOR):
        for x in range(0, 48):
            if y == RAIL:
                c = lit('sp_wood', 4.4, x, y)
            elif y == RAIL + 1:
                c = lit('sp_wood', 1.0, x, y)
            else:
                sx = min(((x - s) % 13) for s in (0,))
                in_stile = sx <= 1
                in_rail = y in (RAIL + 2, RAIL + 3, 41, 42, FLOOR - 2, FLOOR - 1)
                if in_stile or in_rail:
                    c = lit('sp_wood', 2.4 + 0.3 * (noise(x, y // 3, 7) - 0.5), x, y)
                else:
                    c = lit('sp_wood', 1.5 + 0.25 * (noise(x // 2, y, 8) - 0.5), x, y)
                    if sx == 2 or y in (RAIL + 4, 43):
                        c = lit('sp_wood', 3.0, x, y)            # the lit bevel
                    elif sx == 12 or y in (40, FLOOR - 3):
                        c = lit('sp_wood', 0.6, x, y)            # the shaded bevel
            f[(x, y)] = c


# ---- the floor

def floor(f):
    """Flagstones: big worn slabs with dark joints, the fire's light warm on the near right."""
    for y in range(FLOOR, N):
        row = (y - FLOOR) // 4
        off = (row * 7) % 11
        for x in range(N):
            joint = (y - FLOOR) % 4 == 3 or (x + off) % 11 == 0
            slab = (x + off) // 11 + row * 7
            base = 2.6 + 0.6 * (noise(slab, row, 12) - 0.5)
            s_ = (1.2 if joint else base) + 0.6 * (lamp_light(x, y) + fire_light(x, y))
            f[(x, y)] = warm(mix(rampc('sp_stone', s_), '#4A3226', 0.3), x, y, 0.8)


# ---- the hearth and its turf fire

def stones(f, x0, y0, x1, y1, base, seed, course=3):
    """Rough stone blocks in courses, a darker mortar between them."""
    for y in range(y0, y1 + 1):
        row = (y - y0) // course
        for x in range(x0, x1 + 1):
            joint = (y - y0) % course == course - 1 or (x + row * 2) % 5 == 0 and noise(x, row, seed) > 0.3
            blk = noise((x + row * 2) // 5, row, seed + 1)
            s = base + 0.9 * (blk - 0.5) + (0.5 if (y - y0) % course == 0 else 0)
            f[(x, y)] = lit('sp_stone', s - 1.4 if joint else s, x, y, 0.45)


def chimney_breast(f):
    """Above the mantel the chimney breast is lime-washed like the wall, its stones showing
    faintly through, its left edge in a little shade where it stands out from the wall; a
    small framed landscape hangs on it."""
    for y in range(0, 31):
        for x in range(54, N):
            row = y // 3
            joint = y % 3 == 2 or (x + row * 3) % 5 == 0
            c = mix(wall_colour(x, y), '#B8AA8C', 0.35 if joint else 0.1 * noise(x // 5, row, 23))
            if x == 54:
                c = mix(c, '#7A6A54', 0.5)
            elif x == 55:
                c = mix(c, '#9A8A70', 0.2)
            f[(x, y)] = c
    # the picture: a dark frame round green hills under a pale sky
    x0, y0, x1, y1 = 57, 8, 62, 14
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if x in (x0, x1) or y in (y0, y1):
                c = '#3A2418' if (x == x0 or y == y0) else '#2A180F'
            elif y <= 10:
                c = '#B4D4EE' if y == 9 else '#D6E8F0'
            elif y == 11:
                c = '#8EBE4A' if x < 60 else '#6A9A4A'
            else:
                c = '#4E8034' if (x + y) % 3 else '#3A5E36'
            f[(x, y)] = c
    f[(x1 + 1, y0 + 1)] = mix(wall_colour(x1 + 1, y0 + 1), '#6A5A44', 0.4)   # its shadow
    for y in range(y0 + 1, y1 + 2):
        if x1 + 1 < N:
            f[(x1 + 1, y)] = mix(wall_colour(x1 + 1, y), '#6A5A44', 0.35)
    for x in range(x0 + 1, x1 + 2):
        if x < N:
            f[(x, y1 + 1)] = mix(wall_colour(x, y1 + 1), '#6A5A44', 0.35)


def hearth(f):
    """The chimney breast up the right column, a dark oak mantel, a stone surround round an
    opening whose back is black with soot, and a hearth stone in front."""
    chimney_breast(f)
    stones(f, 47, 34, 63, FLOOR, 2.4, 22)
    # the mantel beam
    for x in range(46, N):
        f[(x, 31)] = lit('sp_wood', 4.6, x, 31)
        f[(x, 32)] = lit('sp_wood', 2.6, x, 32)
        f[(x, 33)] = lit('sp_wood', 1.4, x, 33)
    # the opening, its top corners rounded: soot, the back stones lit from the fire below
    for y in range(OPEN[1], OPEN[3] + 1):
        for x in range(OPEN[0], OPEN[2] + 1):
            if y == OPEN[1] and x in (OPEN[0], OPEN[2]):
                continue
            d = math.hypot(x - FIRE[0], (y - FIRE[1] - 3) * 1.1)
            back = SOOT
            if (y - OPEN[1]) % 3 == 2 or (x + (y - OPEN[1]) // 3 * 2) % 4 == 0:
                back = '#120D0D'                              # the back's soot-black joints
            f[(x, y)] = mix(back, EMBER[2], 0.62 * max(0.0, 1 - d / 11) ** 1.3)
    # the hearth stone in front of it
    for x in range(46, N):
        f[(x, FLOOR - 1)] = lit('sp_stone', 4.4, x, FLOOR - 1)
        f[(x, FLOOR)] = lit('sp_stone', 2.0, x, FLOOR)
    # on the mantel: a brown jug and a brass candlestick
    jug = ["..aa.", ".aAAa", "aAAaa", ".aaa."]
    for j, row in enumerate(jug):
        for i, ch in enumerate(row):
            if ch != '.':
                f[(59 + i, 27 + j)] = lit('sp_soil', 4.6 if ch == 'A' else 3.0, 59 + i, 27 + j)
    for y in range(27, 31):
        f[(56, y)] = BRASS[2] if y < 29 else BRASS[1]
    f[(56, 25)] = '#E8DCC0'                       # an unlit candle
    f[(56, 26)] = '#D4C6A8'
    f[(55, 30)] = BRASS[0]
    f[(57, 30)] = BRASS[0]


def breath(k, n, offset=0.0):
    """The fire's slow breath: 0..1, once a loop, eased."""
    return 0.5 - 0.5 * math.cos(2 * math.pi * (k / n + offset))


def fire(f, k, n):
    """The turf fire at frame k: a bed of embers, a low stack of dark sods leaning together
    with glowing seams, and soft low flames between them that rise and fall slowly, each on
    its own phase. Returns the pixels it lit (they give light, so no tint falls on them)."""
    b = breath(k, n)
    lit_px = set()

    def put(x, y, c):
        f[(x, y)] = c
        lit_px.add((x, y))
    x0, x1 = OPEN[0], OPEN[2]
    # the ember bed: brightest in the middle, under the sods
    for x in range(x0, x1 + 1):
        mid = 1 - abs(x - FIRE[0]) / 6.0
        put(x, OPEN[3] - 1, _ember(1.6 + 1.6 * mid + 0.7 * b))
        put(x, OPEN[3], _ember(0.8 + 1.2 * mid + 0.4 * b))
    # the flames behind the sods: (x, root y, width, base height, swing, phase)
    tongues = [(53.5, 49, 2, 2.0, 1.5, 0.0), (56.0, 47, 3, 3.2, 2.2, 0.35), (58.5, 48, 2, 2.4, 1.8, 0.7)]
    for (cx, root, w, h0, sw, ph) in tongues:
        h = h0 + sw * breath(k, n, ph)
        for j in range(int(math.ceil(h)) + 1):
            if h - j < 0.45:
                break
            u = j / h                                     # 0 at the root .. 1 at the tip
            half = (w / 2.0) * (1 - u) ** 0.8
            for x in range(int(math.floor(cx - half)), int(math.ceil(cx + half)) + 1):
                if abs(x + 0.5 - cx) > half + 0.25 and not (j and abs(x + 0.5 - cx) < 0.6):
                    continue
                core = abs(x + 0.5 - cx) < 0.6 and u < 0.5
                c = FLAME[0] if core and u < 0.25 else FLAME[1] if u < 0.45 else FLAME[2] if u < 0.75 else FLAME[3]
                put(x, root - j, c)
    # the sods: dark blocks leaning together, their lit edges and glowing seams
    sods = ["..ab..ba..",
            ".aab..baa.",
            ".aAbabAaa.",
            "aaAbaaAbaa",
            "aAAbaaAAba"]
    sx, sy = OPEN[0], OPEN[3] - 6
    for j, row in enumerate(sods):
        for i, ch in enumerate(row):
            x, y = sx + i, sy + j
            if ch == 'a':
                put(x, y, TURF[1] if (i + j) % 3 else TURF[2])
            elif ch == 'A':
                put(x, y, TURF[3])
            elif ch == 'b':
                put(x, y, _ember(1.2 + 1.8 * b * (0.7 + 0.3 * noise(i, j, 4)) + 0.3 * j))
    return lit_px


def _ember(e):
    """The ember ramp at a fractional step 0..4."""
    e = max(0.0, min(4.0, e))
    i = min(3, int(e))
    return mix(EMBER[i], EMBER[i + 1], e - i)


# ---- the lamp

def lamp(f):
    """A brass wall lamp with a warm cloth shade, glowing."""
    lx, ly = LAMP
    rows = ["..ooo..",
            ".oaaao.",
            ".aaaaa.",
            "oabbbao",
            "cccccccc"]
    leg = {'o': SHADE[2], 'a': SHADE[1], 'b': SHADE[0], 'c': SHADE[3]}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in leg:
                f[(lx - 3 + i, ly - 3 + j)] = leg[ch]
    for y in range(ly + 2, ly + 6):
        f[(lx, y)] = BRASS[1]
    f[(lx - 1, ly + 6)] = BRASS[0]
    f[(lx, ly + 6)] = BRASS[2]
    f[(lx + 1, ly + 6)] = BRASS[0]


# ---- the table and what is on it

TABLE = (31, 48, 13.5, 2.6)


def table(f):
    cx, cy, rx, ry = TABLE
    for y in range(int(cy - ry - 1), int(cy + ry + 3)):
        for x in range(int(cx - rx - 1), int(cx + rx + 2)):
            u, v = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            if u * u + v * v < 1.0:
                s = 3.4 + 1.0 * (-v) + 0.6 * (noise(x // 3, y, 14) - 0.5)
                f[(x, y)] = lit('sp_wood', s, x, y, 0.8)
            elif u * u + ((y - 1.5 + 0.5 - cy) / ry) ** 2 < 1.0 and y > cy:
                f[(x, y)] = lit('sp_wood', 1.8, x, y, 0.6)       # the top's thick edge
    # the pedestal and its foot
    for y in range(int(cy + ry + 2), FLOOR + 3):
        for x in (30, 31, 32):
            f[(x, y)] = lit('sp_wood', 1.0 + (0.8 if x == 30 else 0), x, y, 0.6)
    for x in range(27, 36):
        f[(x, FLOOR + 3)] = lit('sp_wood', 1.4, x, FLOOR + 3, 0.6)
    # its shadow on the flagstones
    for y in range(FLOOR + 2, FLOOR + 6):
        for x in range(20, 44):
            if ((x - 31.5) / 12) ** 2 + ((y - FLOOR - 3.5) / 2.2) ** 2 < 1 and (x, y) in f \
                    and not (27 <= x <= 35 and y <= FLOOR + 3):
                f[(x, y)] = mix(f[(x, y)], '#140E10', 0.35)


def pint(f, x0, y0, body, body_lt, head):
    """A plain pint glass, 3 wide and 6 tall, its foot at row y0 + 5: a creamy head, the
    drink, a lit edge on the left, no marks."""
    f[(x0, y0)] = head
    f[(x0 + 1, y0)] = head
    f[(x0 + 2, y0)] = mix(head, body, 0.3)
    for j in range(1, 6):
        f[(x0, y0 + j)] = body_lt
        f[(x0 + 1, y0 + j)] = body
        f[(x0 + 2, y0 + j)] = mix(body, '#000000', 0.25)
    f[(x0 - 1, y0)] = mix(head, '#000000', 0.15) if (x0 - 1, y0) not in f else mix(f[(x0 - 1, y0)], head, 0.25)


def table_things(f):
    """A pint of stout, a pint of ale, and a small jug of shamrock with a primrose."""
    pint(f, 21, 41, '#1C1012', '#3A2218', '#F2E6C8')              # stout: near black, a cream head
    pint(f, 35, 41, '#C67A1E', '#E6A440', '#FFF4DA')              # ale: amber, a pale head
    # the jug: pale cream earthenware, with shamrock and a primrose
    jug = [".jJj.", ".jJJj", ".jjJj", "..jj."]
    for j, row in enumerate(jug):
        for i, ch in enumerate(row):
            if ch != '.':
                f[(28 + i, 43 + j)] = '#B07A4A' if ch == 'J' else '#6E4228'
    leaves = [(28, 41, 1), (29, 40, 0), (30, 41, 1), (31, 40, 0), (32, 41, 1), (27, 40, 1), (33, 40, 0),
              (30, 39, 0), (29, 42, 1), (32, 42, 1)]
    for (x, y, dark) in leaves:
        f[(x, y)] = '#3C7A2C' if dark else '#6AAE3C'
    f[(30, 40)] = '#FFE680'                                       # a primrose
    f[(31, 39)] = '#F6D24A'


# ---- the players

# Fiddler, facing right. h/H hair, s/S skin, g/G/d jumper, t/T trousers, b boots,
# f/F the fiddle's body, n its neck, k the stool.
FIDDLER = [
    "......hhh...........",
    ".....hHHHh..........",
    ".....hHHsss.........",
    ".....hhssss.........",
    "......hssS..........",
    "......dsSfFf........",
    ".....dgfFFFfnn......",
    "....dggfffnnnnss....",
    "....dggGGgGGGGs.....",
    "....dggGGGg.........",
    "....dgggGGg.........",
    "....dgggGGgg........",
    "....ddggggg.........",
    "....dddggggtttttt...",
    ".....ttttttttttTTT..",
    "......kkkkkk...tTT..",
    "......k....k...tTT..",
    "......k....k...tTT..",
    "......k....k...tTT..",
    "......k....k...tTT..",
    "......k....k...tTT..",
    "......k....k...tTT..",
    "......k....k...tTT..",
    "......k....k...tTT..",
    "......k....k..bbbb..",
]
FIDDLER_AT = (2, 29)


def fiddler(f):
    leg = {'h': '#7E7870', 'H': '#B4ADA2', 's': SKIN, 'S': SKIN_SH, 'g': '#3E5A32', 'G': '#5E7E44',
           'd': '#26381F', 't': '#2E2A34', 'T': '#4A4454', 'b': '#1E1618', 'f': '#7E3216',
           'F': '#D07A30', 'n': '#1E120C', 'k': '#5A3622'}
    x0, y0 = FIDDLER_AT
    sk_sprite(f, x0, y0, FIDDLER, leg)


def sk_sprite(f, x0, y0, rows, leg):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in leg:
                f[(x0 + i, y0 + j)] = leg[ch]


# The bow's track: a steep line across the fiddle by its bridge; the bow is BOW_LEN of
# its pixels, sliding along it.
BOW_TRACK = sk.line(9, 45, 18, 29)
BOW_LEN = 11
# where the bow sits, frame by frame: two long strokes, each end held
BOW_AT = [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 3, 2, 2, 2, 1, 1, 1, 0]


def bow(f, k):
    i = BOW_AT[k]
    pts = BOW_TRACK[i:i + BOW_LEN]
    for j, (x, y) in enumerate(pts):
        f[(x, y)] = '#E6DCC4' if j < BOW_LEN - 1 else '#6A4A30'
    hx, hy = pts[0]
    f[(hx, hy)] = SKIN
    f[(hx + 1, hy)] = SKIN_SH


# Whistle player, facing left, behind the table. e/E hair, s/S skin, j/J/q knitted jumper.
WHISTLER = [
    "....eeee....",
    "...eEEEee.e.",
    "..ssEEeeeee.",
    "..sssEeeeE..",
    "...SsseeeE..",
    "....SsjjE...",
    "...jjJJjjj..",
    "..jJJJJJjjq.",
    "..jJJJJJjjq.",
    "..jJJJJJjjq.",
    ".jJJJJJjjjq.",
    ".jJJJJJjjjq.",
    ".jJJJJJjjqq.",
    ".jJJJJjjjqq.",
    ".jjjjjjjjqq.",
    ".jjjjjjjqqq.",
]
WHISTLER_AT = (24, 30)
# the whistle: from the lips down and to the left; the fingerings, held in turn
WHISTLE = sk.line(25, 34, 22, 40)
FINGERS = [((1, 2), (4, 5)), ((2,), (3, 5)), ((1, 2), (5,))]
FINGER_AT = [0] * 7 + [1] * 6 + [2] * 7


def whistler(f, k):
    leg = {'e': '#7A4428', 'E': '#B0703E', 's': SKIN, 'S': SKIN_SH, 'j': '#C8BA98', 'J': '#E8DEC2',
           'q': '#8E8270'}
    x0, y0 = WHISTLER_AT
    sk_sprite(f, x0, y0, WHISTLER, leg)
    for i, (x, y) in enumerate(WHISTLE):
        f[(x, y)] = '#2E5A3A' if i == 0 else '#C6CCCE' if i % 2 else '#9AA2A6'
    up, low = FINGERS[FINGER_AT[k]]
    for i in up + low:
        if i < len(WHISTLE):
            x, y = WHISTLE[i]
            f[(x - 1, y)] = SKIN if i in up else SKIN_SH
    # the near arm: the upper arm down from the shoulder, the forearm up to the whistle
    for (x, y, c) in [(29, 37, 'j'), (29, 38, 'j'), (29, 39, 'q'), (28, 40, 'q'), (27, 40, 'q'),
                      (26, 39, 'q'), (28, 39, 'J'), (27, 39, 'J'), (26, 38, 'J'), (25, 39, 'q')]:
        f[(x, y)] = leg[c]


# Drummer, facing left, in front of the hearth. y/Y hair, s/S skin, r/R/x jumper,
# t/T trousers, b boots, k stool.
DRUMMER = [
    ".....yyyy...",
    "....yyYYyy..",
    "....sYYyyyy.",
    "...sssyyyyy.",
    "....SssyyY..",
    ".....srrr...",
    "....rrrRRr..",
    "...rrrRRRRr.",
    "...rrrRRRRx.",
    "...rrrRRRxx.",
    "...rrrRRRxx.",
    "...rrrrRRxx.",
    "...rrrrrrxx.",
    "..tttttttTT.",
    ".TTtttttttT.",
    ".tTT..kkkkk.",
    ".tTT..k...k.",
    ".tTT..k...k.",
    ".tTT..k...k.",
    ".tTT..k...k.",
    ".tTT..k...k.",
    ".tTT..k...k.",
    ".tTT..k...k.",
    ".tTT..k...k.",
    "bbbb..k...k.",
]
DRUMMER_AT = (39, 29)
DRUM = (42.0, 40.0, 3.1, 5.6)      # the frame drum, upright, turned a little to us
# the tapping hand: up or on the skin, frame by frame (each pose held 3-4 frames)
TAP_AT = [0, 0, 0, 1, 1, 1, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1]


def drummer(f, k):
    leg = {'y': '#B08A4E', 'Y': '#D8B470', 's': SKIN, 'S': SKIN_SH, 'r': '#8A3424', 'R': '#B4502E',
           'x': '#5E2218', 't': '#2E2A34', 'T': '#4A4454', 'b': '#1E1618', 'k': '#5A3622'}
    x0, y0 = DRUMMER_AT
    sk_sprite(f, x0, y0, DRUMMER, leg)
    cx, cy, rx, ry = DRUM
    for y in range(int(cy - ry - 1), int(cy + ry + 2)):
        for x in range(int(cx - rx - 1), int(cx + rx + 2)):
            d = ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2
            if d < 1.0:
                inner = ((x + 0.5 - cx) / (rx - 1.0)) ** 2 + ((y + 0.5 - cy) / (ry - 1.0)) ** 2
                if inner < 1.0:
                    s = 0.5 + 0.5 * (-(x + 0.5 - cx) / rx - 0.5 * (y + 0.5 - cy) / ry)
                    f[(x, y)] = mix('#B89A6E', '#F0DEB4', max(0.0, min(1.0, s)))
                else:
                    f[(x, y)] = '#4A2A16' if x > cx else '#7A4A26'
    # the hand: raised beside the rim, or flat on the skin
    if TAP_AT[k]:
        f[(42, 39)] = SKIN
        f[(43, 39)] = SKIN_SH
        f[(44, 39)] = '#B4502E'
        f[(45, 38)] = '#8A3424'
    else:
        f[(44, 35)] = SKIN
        f[(45, 36)] = SKIN_SH
        f[(45, 37)] = '#B4502E'
        f[(46, 38)] = '#8A3424'


# ---- the art version's window

def window(v):
    """A small-paned window in the middle of the wall: the spring dusk over dark hills, a
    deep reveal, a dark frame, and a jug of daffodils on its sill. Into the backdrop."""
    x0, x1, y0, y1 = 22, 41, 6, 22
    for y in range(y0 - 1, y1 + 3):
        for x in range(x0 - 2, x1 + 3):
            v.back.put(x, y, sk.C(mix(wall_colour(x, y), '#8A7C64', 0.45)))
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            c = sk.sky_colour(sk.SKY_DUSK, int(6 + (y - y0) * 2.8))
            hill = 18.6 + 1.8 * math.sin(x / 4.5 + 0.8) + 0.5 * math.sin(x / 2.2)
            if y >= hill:
                c = mix('#4A4868', '#3A3A52', (y - hill) / 4)
            if (x - x0) in (6, 13) or (y - y0) in (8,):
                c = '#3A2418'
            if x in (x0, x1) or y in (y0, y1):
                c = '#2C1A12'
            v.back.put(x, y, sk.C(c))
    for x in range(x0 - 2, x1 + 3):
        v.back.put(x, y1 + 1, sk.C('#5A3A26'))
        v.back.put(x, y1 + 2, sk.C('#3A2418'))
    # a little jug of daffodils standing on the sill, in front of the glass
    for (x, y, c) in [(36, 21, '#E8D8B8'), (37, 21, '#D8C8A6'), (36, 22, '#C8B898'), (37, 22, '#B8A888'),
                      (35, 21, '#C8B898'), (35, 22, '#A89878'), (36, 20, '#4E8034'), (37, 19, '#4E8034'),
                      (35, 19, '#6AAE3C'), (34, 18, '#FFDC4A'), (36, 17, '#FFE680'), (37, 18, '#F6C02A'),
                      (38, 17, '#FFDC4A'), (36, 18, '#6AAE3C'), (35, 18, '#E6A422')]:
        v.back.put(x, y, sk.C(c))
    v.back.put(29, 9, sk.C('#FFF6DA'))         # the evening star


def beam(f):
    for x in range(N):
        f[(x, 0)] = lit('sp_wood', 1.6, x, 0)
        f[(x, 1)] = lit('sp_wood', 2.2, x, 1)
        f[(x, 2)] = lit('sp_wood', 3.4, x, 2)
        f[(x, 3)] = mix(wall_colour(x, 3), '#4A3828', 0.35)


# ---- the frames

def firelight(f, k, n, art, glowing):
    """The fire's swell on everything near it that is not itself alight: a warm tint that
    rises and falls once a loop, none beside the clock on the face."""
    b = breath(k, n)
    out = {}
    for (x, y), c in f.items():
        if (x, y) in glowing:
            out[(x, y)] = c
            continue
        if not art and sk.near_calm(x, y):
            out[(x, y)] = c
            continue
        d = math.hypot(x - FIRE[0], (y - FIRE[1]) * 1.25)
        m = 0.0 if d > 26 else (1 - d / 26) ** 1.5
        if m <= 0:
            out[(x, y)] = c
            continue
        a = m * (b - 0.5) * 0.7
        r = rgb(c)
        out[(x, y)] = hexc([r[i] + FIRE_TINT[i] * a for i in range(3)])
    return out


def compose(k, n, art):
    f = {}
    panelling(f)
    floor(f)
    hearth(f)
    lamp(f)
    if art:
        beam(f)
    glowing = set()
    glowing |= fire(f, k, n)
    glowing |= {(LAMP[0] + dx, LAMP[1] + dy) for dx in range(-4, 5) for dy in range(-4, 3)}
    fiddler(f)
    bow(f, k)
    drummer(f, k)
    whistler(f, k)
    table(f)
    table_things(f)
    f = firelight(f, k, n, art, glowing)
    return {p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N}


def paint(v):
    for y in range(N):
        for x in range(N):
            v.back.put(x, y, sk.C(wall_colour(x, y)))
    if v.art:
        window(v)
    frames = [compose(k, v.n, v.art) for k in range(v.n)]
    sk.press(v, frames, 'session', role='anim')


def wall_contrast():
    """The clock's and date's lowest contrast on the wall behind them (x 12-52, rows 4-25)."""
    cs = {wall_colour(x, y) for x in range(12, 53) for y in range(4, 26)}
    cl = min(contrast(rgb(sk.TEXT[0]), rgb(c)) for c in cs)
    dt = min(contrast(rgb(sk.TEXT[1]), rgb(c)) for c in cs)
    print(f'text on the lime-washed wall: clock {cl:.1f}:1, date {dt:.1f}:1')
    return cl, dt


if __name__ == '__main__':
    wall_contrast()
    sk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED,
             background={"gradient": [WALL_TOP, WALL_LOW]})
    sk.review(SLUG, face_keys=(0, 4, 10, 15), art_keys=(0, 4, 10, 15))
    sk.crop_view(SLUG, (2, 27, 49, 47), (0, 4, 9, 13), 'face', scale=8, name='crop-players.png')
    sk.crop_view(SLUG, (46, 36, 63, 56), (0, 5, 10, 15), 'face', scale=10, name='crop-fire.png')
