"""nowruz-table: Nowruz, the sixth design of Spring Arrives (2027-03-20; Nowruz is 2027-03-21).

The picture. A haft-sin table set with care before a window on a soft spring morning. The
table wears an embroidered cloth in the termeh manner: a crimson ground worked with rows of
small gold paisleys (boteh) and ivory dots, and a deeper crimson border that hangs down the
front, patterned in gold between gold lines, with a fringe. Under the window's sill is a pale
plaster wall. Sheer linen curtains are tied back at either side of the window, through which
the morning sky shows over a far garden in blossom. Light comes in from the upper left, warm
on the cloth.

On the table, from the back:
- a violet hyacinth (sonbol) in a turquoise pot, at the left;
- two ivory candles in brass candlesticks, flanking
- a mirror in an ornate gilded frame with an arched crest, its glass holding the pale sky;
- serkeh, vinegar, in a little glass bottle with a cork, at the right.
In the middle, small dishes in their own colours:
- samanu, a bowl of brown wheat pudding with a few nuts on it;
- senjed, dried oleaster fruit, tan-red ovals in a small dish;
- sir, a garlic bulb, ivory with mauve streaks;
- somaq, a small cobalt dish heaped with brick-red sumac.
At the front:
- sabzeh, wheatgrass sprouted in a turquoise dish, tied round with a red ribbon;
- three hand-painted eggs on a plate, rose, sky blue and daffodil, each with a band in
  another colour and dots;
- three red apples (seeb) on a plate;
- a round glass bowl with a goldfish.
No writing anywhere, and no figures or books.

The loop, 20 frames at 200 ms (4 s), calm and seamless. The goldfish circles its bowl once
a loop at sub-pixel places (about 0.8 px a frame), bright as it passes the front and paler
through the water at the back, so each pixel it crosses brightens once and fades once. The
candle flames breathe: their tips and the warm light they throw on what is near swell and
ease once a loop, never blinking. A soft band of light glints once across the mirror's
glass. The wheatgrass sways a little, its tips leaning a fraction of a pixel and back.

The face. The clock and date sit on the morning sky (SKY_MORNING) through the window; that
sky runs off the panel's top, between the curtains, which hang in the side columns. The
table and everything on it stand below row 26; only the hyacinth and the curtains rise in
the side columns. Nothing moves above row 28 near the clock.

The art version paints the whole window: a pointed walnut arch with a fan of coloured glass
(an orosi) in ruby, cobalt, amber and green over a transom, a soft sun glow at the left of
the clear glass and a branch of cherry blossom outside it at the right, over the same table.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import spring_kit as sk  # noqa: E402
import paint_kit  # noqa: E402
from spring_kit import N, mix, noise, hexof, make_ramp, rgb  # noqa: E402

SLUG = 'nowruz-table'
FRAMES = 20
SPEED = 200
META = {"title": "Nowruz", "category": "holiday",
        "description": "A haft-sin table set by a spring window: wheatgrass, painted eggs, apples, a mirror, "
                       "candles, hyacinth and a goldfish circling its bowl. #nowruz #haftsin #pixelart"}

STOPS = sk.SKY_MORNING

# ---- this design's own materials, shadow .. full light

paint_kit.register_ramps({
    # gilding and brass: the mirror's frame, the candlesticks
    'sp_nowruz_gold':    make_ramp(['#2E1E0E', '#6A4818', '#A87C2C', '#DDB252', '#FFEAA8']),
    # turquoise glaze (firuzeh): the dishes and the hyacinth's pot
    'sp_nowruz_turq':    make_ramp(['#0C2A30', '#18585E', '#2E9294', '#72C8C0', '#D2F2EA']),
    # the cloth's crimson border
    'sp_nowruz_crimson': make_ramp(['#22080E', '#521424', '#8C2434', '#C04A4C', '#EE9A88']),
    # the cloth's ivory ground, plates, the garlic
    'sp_nowruz_ivory':   make_ramp(['#4A3E36', '#8E8070', '#C8B89C', '#EADCC0', '#FFF8E8']),
    # red apples
    'sp_nowruz_apple':   make_ramp(['#2A080A', '#681214', '#B0221E', '#E2483A', '#FFB09A']),
    # the hyacinth's florets
    'sp_nowruz_violet':  make_ramp(['#22163A', '#4E3478', '#8462B8', '#BBA0E2', '#F2E8FC']),
    # candle wax
    'sp_nowruz_wax':     make_ramp(['#5A5048', '#9A8E80', '#D6CAB6', '#F2E8D6', '#FFFCF2']),
    # samanu, sumac and senjed: warm browns to brick red
    'sp_nowruz_brown':   make_ramp(['#1E0E08', '#42220E', '#6E4020', '#9A6638', '#C8986A']),
})


def r(ramp, step):
    return hexof('sp_nowruz_' + ramp if not ramp.startswith('sp_') else ramp, step)


FLAME = ['#FFF8DC', '#FFE48A', '#FFB848', '#F08A30']      # core .. tip
FISH = ['#FFB24A', '#F07A1E', '#C2501A']                   # lit, body, shade
WATER = '#A6D6D2'
WARM = '#FFC870'            # the candles' light, added where it falls
SUN_WARM = '#FFE6B0'        # the morning sun's warmth on the cloth

SILL = 29                   # the sill's lit top; under it the wall, then the table
CLOTH_TOP = 36
CLOTH_FRONT = 57            # the last row of the table's top; the border hangs below
CANDLES = (18, 45)          # the candles' columns
FLAME_Y = 28                # the flame's tip row: below the clock's space
BOWL = (53.0, 50.5, 8.2, 6.6)   # the goldfish bowl's centre and radii
MIRROR = (23, 40)           # the mirror frame's outer columns


# ---- painting helpers on a flat frame {(x, y): colour}

def ellipse(f, cx, cy, rx, ry, colour, mask=None):
    """Fill the pixels whose centres fall inside an ellipse; colour(u, v) gets each pixel's place
    in it (-1..1 across and down)."""
    for y in range(int(math.floor(cy - ry)) - 1, int(math.ceil(cy + ry)) + 1):
        for x in range(int(math.floor(cx - rx)) - 1, int(math.ceil(cx + rx)) + 1):
            u, v = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            if u * u + v * v <= 1.0 and (mask is None or mask(x, y)):
                c = colour(u, v)
                if c:
                    f[(x, y)] = c


def round_lit(u, v):
    """How lit a round thing is at (u, v): +1 at its upper left, -1 at its lower right."""
    return -(0.62 * u + 0.78 * v)


def shade(f, cx, cy, rx, ry, a=0.35, colour='#5A4030'):
    """A soft shadow on the cloth: an ellipse darker toward its middle, laid to the front right."""
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            d = math.hypot((x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry)
            if d < 1 and (x, y) in f:
                f[(x, y)] = mix(f[(x, y)], colour, a * (1 - d) ** 0.7)


# ---- window, curtains, sill

def sky_at(x, y, art):
    c = sk.sky_colour(STOPS, y)
    if art:
        d = math.hypot(x - 18, (y - 17) * 1.3)
        if d < 18:
            c = mix(c, '#FFF6DE', 0.7 * (1 - d / 18) ** 1.6)
    return c


def garden(f, art):
    """Far off through the glass, under the sky: a soft line of trees in blossom and leaf over a
    pale lawn, in the haze; on the face it starts below the date's row."""
    for x in range(N):
        top = 24.6 + 0.9 * math.sin(x / 4.3 + 0.7) + 0.6 * math.sin(x / 1.9)
        for y in range(int(round(top)), SILL):
            t = (y - top) / 4.0
            if noise(x // 2, y, 81) < 0.32 and y < top + 2.2:
                c = r('sp_blossom', 7.6 - t)
            else:
                c = r('sp_leaf', 6.6 - 1.2 * t + 0.6 * (noise(x, y, 82) - 0.5))
            f[(x, y)] = mix(c, sky_at(x, 26, art), 0.45)


def branch(f):
    """The art version's cherry branch reaching in at the upper right outside the glass."""
    limbs = [((53, 14), (48, 16), (42, 17), (37, 16)), ((48, 16), (46, 20), (46, 22)), ((42, 17), (40, 14))]
    for pts in limbs:
        for a, b in zip(pts, pts[1:]):
            for (x, y) in sk.line(*a, *b):
                f[(x, y)] = r('sp_bark', 3.4)
                if (x, y - 1) in f and f[(x, y - 1)] != r('sp_bark', 3.4):
                    f[(x, y - 1)] = r('sp_bark', 5.0)
    rnd = random.Random(5)
    for (fx, fy) in [(38, 16), (41, 14), (43, 18), (46, 16), (49, 18), (47, 21), (51, 15), (40, 13),
                     (44, 15), (52, 17)]:
        for (dx, dy, st) in ((0, 0, 9.4), (-1, 0, 7.6), (1, 0, 7.0), (0, -1, 8.2), (0, 1, 6.2), (1, 1, 5.0)):
            if rnd.random() < 0.9 or (dx, dy) == (0, 0):
                f[(fx + dx, fy + dy)] = r('sp_blossom', st)


def curtain_edge(y, side):
    """The curtain's inner edge at row y: hanging straight from the top, drawn in to its tie at
    row 21, flaring out again to the sill."""
    if y <= 21:
        w = 9.5 - 3.2 * sk.smoothstep(y / 21)
    else:
        w = 6.3 + 2.4 * sk.smoothstep((y - 21) / 8)
    return w if side < 0 else N - 1 - w


def curtains(f, art):
    """Sheer linen curtains in the side columns, tied back with a crimson band knotted on the
    outside: soft vertical folds, warm where the morning light comes through, the sky faint
    through the thinnest of them, a shaded hem along the inner edge."""
    for y in range(0, SILL + 1):
        for side in (-1, 1):
            e = curtain_edge(y, side)
            xs = range(0, int(e) + 1) if side < 0 else range(int(math.ceil(e)), N)
            for x in xs:
                inner = abs(x - e)
                o = x if side < 0 else N - 1 - x
                fold = math.sin(o * 1.35 + 0.4)
                st = 7.4 + 1.3 * fold - (0.7 if side > 0 else 0)
                c = mix(r('sp_wool', st), '#FFF0D8', 0.25 if side < 0 else 0.12)
                c = mix(c, sky_at(x, y, art), 0.12)
                if inner < 1.0:
                    c = mix(c, r('sp_wool', 4.4), 0.45)          # the hem's shaded fold
                f[(x, y)] = c
    for side in (-1, 1):
        e = curtain_edge(21, side)
        xs = range(0, int(e) + 1) if side < 0 else range(int(math.ceil(e)), N)
        for x in xs:
            f[(x, 21)] = r('crimson', 6.2 if side < 0 else 5.4)
            f[(x, 22)] = r('crimson', 4.0)
        knot = 1 if side < 0 else N - 2
        f[(knot, 23)] = r('crimson', 4.6)                     # the knot's tail, at the outside


def orosi(f):
    """The art version's window top: a pointed arch of walnut framing, the plaster wall above it,
    and under the arch a fan of coloured glass (an orosi) over a transom: eight panes in ruby,
    cobalt, amber and green between thin radial bars, an inner ring of paler panes round a
    small hub, all lit by the sky behind; clear glass below."""
    cx, half, top, foot = 31.5, 21.5, 2.0, 13
    base = foot - 1                                   # the transom's row; the fan stands on it

    def arch(x):
        a = min(1.0, abs(x + 0.5 - cx) / half)
        h = 0.5 * (math.sqrt(1 - a * a) + (1 - a))  # two arcs meeting at a point
        return base - (base - top) * h

    glass = ['#D8445A', '#3C6CC8', '#F0B040', '#4AA060', '#4AA060', '#F0B040', '#3C6CC8', '#D8445A']
    for x in range(N):
        if abs(x + 0.5 - cx) > half + 1.5:
            continue
        a = arch(x)
        for y in range(0, foot + 1):
            if y < a - 1.2:
                f[(x, y)] = mix(r('ivory', 8.2), '#F2E2C8', 0.3)                    # wall above the arch
            elif y < a + 0.4:
                f[(x, y)] = r('sp_wood', 4.0 if x > cx else 5.4)                    # the arch's frame
            elif y >= base:
                f[(x, y)] = r('sp_wood', 6.0 if y == base else 3.6)                # the transom
            else:
                X, Y = (x + 0.5 - cx) / half, (base - (y + 0.5)) / (base - top)
                ang = math.atan2(Y, X)
                seg = min(7, int(ang / math.pi * 8))
                ring = math.hypot(X, Y)
                c = glass[seg]
                if ring < 0.5:
                    c = mix(c, '#FFF6E0', 0.45)                                    # the inner ring, paler
                f[(x, y)] = mix(c, '#FFF6E0', 0.2 + 0.15 * (noise(x, y, 91) > 0.8))
    # the bars: seven radial bars from the hub to the arch, the ring, the hub
    for i in range(1, 8):
        t = i * math.pi / 8
        ex, ey = cx + half * math.cos(t), base - (base - top) * math.sin(t)
        for (x, y) in sk.line(cx - 0.5, base - 0.5, ex - 0.5, ey):
            if y < base and y >= arch(x) + 0.4:
                f[(x, y)] = r('sp_wood', 3.2)
    for i in range(60):
        t = math.pi * (i + 0.5) / 60
        x, y = int(cx + 0.5 * half * math.cos(t)), int(round(base - 0.5 - 0.5 * (base - top) * math.sin(t)))
        if y < base:
            f[(x, y)] = r('sp_wood', 3.6)
    for (dx, dy) in ((-2, -1), (-1, -1), (0, -1), (1, -1), (-1, -2), (0, -2)):
        f[(int(cx) + dx, base + dy)] = r('gold', 6.4 if dy == -2 else 5.0)
    for y in range(foot + 1, SILL):
        for x in (int(cx - half) - 1, int(cx + half) + 1):
            f[(x, y)] = r('sp_wood', 5.4 if x < cx else 3.8)                         # the jambs


def sill(f):
    """The window's sill, lit along its top, and the pale plaster wall under it down to the
    table, a little shaded just above the cloth."""
    for x in range(N):
        f[(x, SILL)] = r('ivory', 9.2)
        f[(x, SILL + 1)] = r('ivory', 7.4)
        f[(x, SILL + 2)] = r('ivory', 5.0)
        for y in range(SILL + 3, CLOTH_TOP):
            t = (y - SILL - 3) / max(1, CLOTH_TOP - SILL - 4)
            f[(x, y)] = mix(r('ivory', 8.0 - 1.2 * t - 0.012 * x), '#F2E2C8', 0.25)


# ---- the cloth

BOTEH = ["..a",
         ".ab",
         "abb",
         ".b."]


def cloth(f):
    """The termeh: a crimson ground worked with rows of small gold paisleys and ivory dots in a
    lattice between them, nearer rows wider apart; along the front a gold line, then the border
    hangs down, deeper crimson with a row of gold paisleys between gold lines, and a fringe."""
    rows = []                                  # (row, spacing, offset): the paisley rows, back to front
    y, sp, gap = CLOTH_TOP + 1, 6, 4
    i = 0
    while y < CLOTH_FRONT - 3:
        rows.append((y, sp, (i * 3) % sp))
        y += gap
        sp += 1
        gap += 1
        i += 1
    for y in range(CLOTH_TOP, CLOTH_FRONT + 1):
        t = (y - CLOTH_TOP) / (CLOTH_FRONT - CLOTH_TOP)
        for x in range(N):
            st = 4.6 + 0.8 * t + 0.25 * (noise(x, y, 31) - 0.5)
            f[(x, y)] = r('crimson', st)
    for x in range(N):
        f[(x, CLOTH_TOP)] = r('crimson', 3.6)          # the cloth's back edge, against the wall
    for i, (y0, sp, off) in enumerate(rows):
        for j, x0 in enumerate(range(off - sp, N, sp)):
            for dy, row in enumerate(BOTEH):
                for dx, ch in enumerate(row):
                    q = (x0 + dx, y0 + dy)
                    if q in f and ch != '.':
                        f[q] = mix(f[q], r('gold', 7.4 if ch == 'a' else 5.6), 0.42)
            # an ivory dot halfway to the next paisley, a teal one between the rows
            for q, c, a in (((x0 + sp // 2 + 1, y0 + 1), r('ivory', 8.6), 0.4),):
                if q in f and q[1] < CLOTH_FRONT - 1:
                    f[q] = mix(f[q], c, a)
    for x in range(N):
        f[(x, CLOTH_FRONT - 1)] = r('gold', 6.4)
        f[(x, CLOTH_FRONT)] = r('crimson', 3.0)
    # the hanging border
    for y in range(CLOTH_FRONT + 1, N):
        for x in range(N):
            j = y - CLOTH_FRONT - 1
            st = 3.8 - 0.3 * j + 0.3 * (noise(x, y, 32) - 0.5)
            f[(x, y)] = r('crimson', st)
    for x in range(N):
        f[(x, CLOTH_FRONT + 1)] = r('gold', 5.8)
        f[(x, N - 2)] = r('gold', 4.4)
        f[(x, N - 1)] = r('gold', 5.0) if x % 2 == 0 else r('crimson', 1.6)
    for k, x0 in enumerate(range(-2, N, 5)):
        for (dx, dy, st) in ((2, 0, 7.2), (1, 1, 6.4), (2, 1, 5.6), (1, 2, 4.8)):
            f[(x0 + dx, CLOTH_FRONT + 2 + dy)] = r('gold', st)
        f[(x0 + 4, CLOTH_FRONT + 3)] = r('ivory', 6.0)


def sunlight(f):
    """The morning sun through the window, warm on the cloth from the left, fading to the right."""
    for (x, y), c in list(f.items()):
        if y < CLOTH_TOP:
            continue
        a = 0.26 * max(0.0, 1 - math.hypot((x - 4) / 50, (y - 42) / 34))
        f[(x, y)] = mix(c, SUN_WARM, a)


# ---- the back row

def hyacinth(f):
    """A violet hyacinth in a turquoise pot at the back left: strap leaves, a dense spike of
    star florets lit on the left."""
    # pot
    for y in range(36, 43):
        j = y - 36
        half = 4.0 - 0.35 * j
        for x in range(int(5.5 - half), int(5.5 + half) + 1):
            u = (x + 0.5 - 5.5) / half
            st = 6.6 - 2.4 * u - (0.8 if y == 42 else 0)
            if j == 0:
                st = 8.6
            elif j == 1:
                st = 3.6
            f[(x, y)] = r('turq', st)
    # leaves: strap leaves fanning from the pot
    for pts, st in ((((4, 35), (2, 31), (1, 26)), 5.0), (((7, 35), (9, 31), (10, 27)), 4.2),
                    (((5, 35), (4, 30), (3, 27)), 6.4), (((6, 35), (7, 31), (8, 28)), 5.6)):
        for a, b in zip(pts, pts[1:]):
            for (x, y) in sk.line(*a, *b):
                f[(x, y)] = r('sp_leaf', st)
    # the stem under the florets
    for y in range(29, 36):
        f[(5, y)] = r('sp_leaf', 4.6)
        f[(6, y)] = r('sp_leaf', 3.4)
    # the flower spike: floret clusters stacked up the stem
    cx, top, bot = 5.6, 15.5, 29.0
    for y in range(int(top), int(bot) + 1):
        t = (y - top) / (bot - top)
        half = 1.6 + 2.2 * math.sin(math.pi * min(1.0, 0.25 + 0.85 * t)) ** 0.7
        for x in range(int(cx - half - 1), int(cx + half) + 2):
            u = (x + 0.5 - cx) / half
            if abs(u) > 1.0:
                continue
            gap = (x + y * 2) % 3 == 0 and abs(u) > 0.3
            st = 6.4 - 2.6 * u - 1.2 * t + (1.4 if (x + y) % 2 == 0 else 0)
            if gap:
                st -= 2.6
            f[(x, y)] = r('violet', st)
    for (x, y) in ((4, 17), (3, 21), (4, 24), (3, 27), (5, 19)):
        f[(x, y)] = r('violet', 9.6)            # the brightest floret tips


def candlestick(f, cx):
    """A brass candlestick and its ivory candle, standing at the back: the flame is drawn with the
    light, per frame."""
    for (dx, y, st) in [(-2, 42, 5.0), (-1, 42, 6.4), (0, 42, 6.0), (1, 42, 4.8), (2, 42, 3.6),
                        (-1, 41, 7.6), (0, 41, 6.8), (1, 41, 5.0),
                        (0, 40, 6.2), (0, 39, 7.4), (-1, 39, 6.0), (1, 39, 4.4), (0, 38, 5.4),
                        (-2, 37, 7.0), (-1, 37, 8.6), (0, 37, 7.6), (1, 37, 6.2), (2, 37, 4.4)]:
        f[(cx + dx, y)] = r('gold', st)
    for y in range(32, 37):
        f[(cx - 1, y)] = r('wax', 8.6)
        f[(cx, y)] = r('wax', 7.6)
        f[(cx + 1, y)] = r('wax', 5.8)
    f[(cx - 1, 32)] = r('wax', 9.6)
    f[(cx, 32)] = r('wax', 9.2)
    f[(cx + 1, 33)] = r('wax', 7.0)             # a drip
    f[(cx, 31)] = r('sp_bark', 2.0)             # the wick


MIRROR_ROWS = ["......cCCCCc......",
               "....cCgGGGGgCc....",
               "..cCgGgsssSgGgCc..",
               ".cCgGgsssssSSgGgCc",
               "cCgGgssssssSSSgGgC",
               "CgGgsssssssSSSSgGC",
               "GgGgsssssssSSSSgGc",
               "GgGgsssssssSSSSgGc",
               "CgGgsssssssSSSSgGc",
               "GgGgsssssssSSSSgGc",
               "GgGgsssssssSSSSgGc",
               "CgGgsssssssSSSSgGc",
               "GgGgsssssssSSSSgGc",
               "CgGggggggggggggggc",
               ".CGcCGcCGcCGcCGcc.",
               "......gGGGGg......",
               ".....gGGGGGGg....."]
MIRROR_TOP = 26


def mirror(f, art):
    """The mirror in its gilded frame: an arched crest of beading, a double moulding round the
    glass, a beaded base and a foot. The glass holds the pale sky, warmer toward the bottom."""
    legend = {'c': r('gold', 4.2), 'C': r('gold', 7.4), 'g': r('gold', 5.4), 'G': r('gold', 8.6)}
    x0 = MIRROR[0]
    for j, row in enumerate(MIRROR_ROWS):
        y = MIRROR_TOP + j
        for i, ch in enumerate(row):
            x = x0 + i
            if ch in legend:
                f[(x, y)] = legend[ch]
            elif ch in 'sS':
                f[(x, y)] = glass(x, y, art)


def glass(x, y, art):
    """The mirror's glass: the window's sky reflected, paler and warmer toward the bottom, a soft
    shade at its right edge."""
    t = (y - 28) / 11
    c = mix(sk.sky_colour(STOPS, 6 + 10 * t), '#EADFCC', 0.25 + 0.4 * t)
    if x >= MIRROR[0] + 11:
        c = mix(c, '#7C8CA0', 0.12 + 0.05 * (x - MIRROR[0] - 11))
    return c


def in_glass(x, y):
    j, i = y - MIRROR_TOP, x - MIRROR[0]
    return 0 <= j < len(MIRROR_ROWS) and 0 <= i < len(MIRROR_ROWS[j]) and MIRROR_ROWS[j][i] in 'sS'


def bottle(f):
    """Serkeh: vinegar in a little glass bottle with a cork, at the back right."""
    rows = ["..kk..",
            "..kK..",
            "..nN..",
            "..nN..",
            ".nhNn.",
            "nhvvVn",
            "nhvvVn",
            "nhvvVn",
            "nhvvVn",
            "nhvvVn",
            ".nnnn."]
    legend = {'k': r('sp_soil', 6.0), 'K': r('sp_soil', 8.0), 'n': '#9CB4B0', 'N': '#C8DCD8',
              'h': '#F2F8F4', 'v': '#9A3A1E', 'V': '#6A2412'}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in legend:
                f[(54 + i, 32 + j)] = legend[ch]
    f[(56, 37)] = '#C25A30'                     # the vinegar's lit surface


# ---- the middle row: small dishes

def dish(f, cx, cy, rx, glaze='turq', ry=None):
    """A small round dish seen from a little above: its lit rim and its side in shade under it."""
    ry = ry or max(1.2, rx * 0.4)
    ellipse(f, cx, cy, rx, ry, lambda u, v: hexof(glaze, 7.6 - 2.0 * u + (1.0 if v < -0.3 else 0)))
    for x in range(int(round(cx - rx)) + 1, int(round(cx + rx))):
        f[(x, int(cy + ry))] = hexof(glaze, 4.6 if x > cx else 5.8)


def samanu(f, cx=20.5, cy=44.0):
    """Samanu: a turquoise bowl of glossy brown wheat pudding, two pale nuts on it."""
    for y in range(int(cy) + 1, int(cy) + 4):
        j = y - int(cy) - 1
        half = 3.4 - 0.6 * j
        for x in range(int(round(cx - half)), int(round(cx + half))):
            u = (x + 0.5 - cx) / half
            f[(x, y)] = r('turq', 6.6 - 2.2 * u - 0.9 * j)
    ellipse(f, cx, cy + 0.3, 3.5, 1.1, lambda u, v: r('turq', 8.8) if abs(v) > 0.55 or abs(u) > 0.8 else None)
    ellipse(f, cx, cy + 0.3, 2.7, 0.8, lambda u, v: r('brown', 4.8 - 1.4 * u))
    f[(int(cx) - 1, int(cy))] = r('ivory', 9.0)
    f[(int(cx) + 1, int(cy))] = r('brown', 7.0)


def senjed(f, cx=27.0, cy=45.0):
    """Senjed: dried oleaster, small rust-tan ovals heaped in a little ivory dish."""
    dish(f, cx, cy + 1.4, 3.2, 'sp_nowruz_ivory', 1.3)
    fruit = mix(r('brown', 6.6), r('apple', 5.0), 0.3)
    for (dx, dy, st) in ((-2, 0, 0.0), (-1, 0, 0.6), (0, -1, 0.8), (1, 0, 0.0), (2, 0, -0.6), (0, 0, -0.4),
                         (-1, -1, 1.2), (1, -1, 0.2)):
        f[(int(cx) + dx, int(cy) + dy)] = mix(fruit, '#FFE8C8' if st > 0.7 else '#3A1608', 0.3 * abs(st))


def garlic(f, cx=32, cy=47):
    """Sir: a whole garlic bulb sitting on the cloth, ivory with mauve streaks, its papery tip
    and a tuft of roots."""
    rows = ["..t..",
            ".aAm.",
            "aAAab",
            "aAmab",
            ".abb.",
            "..r.."]
    legend = {'t': r('ivory', 7.4), 'a': r('ivory', 8.4), 'A': r('ivory', 9.8), 'b': r('ivory', 6.0),
              'm': '#B08AA8', 'r': r('ivory', 5.0)}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in legend:
                f[(cx - 2 + i, cy - 5 + j)] = legend[ch]


def somaq(f, cx=38.0, cy=44.4):
    """Somaq: a small cobalt dish seen from a little above, its pale rim round a heap of brick-red
    sumac that rises just over it."""
    ellipse(f, cx, cy + 1.2, 3.5, 1.7, lambda u, v: hexof('sp_sky', 8.6 - 1.6 * u) if (u * u + v * v > 0.45 or v > 0.2)
            else hexof('sp_sky', 4.0))
    for x in range(int(round(cx - 2.5)), int(round(cx + 2.5))):
        f[(x, int(cy + 2.8))] = hexof('sp_sky', 4.4 if x > cx else 5.6)
    sumac = ['#6A2420', '#94382A', '#B8543A', '#D8785A']
    ellipse(f, cx, cy + 0.9, 2.3, 1.3, lambda u, v: sumac[max(0, min(3, int(round(2.0 - 1.4 * u - 1.4 * v))))]
            if v < 0.6 else None)


# ---- the front row

def sabzeh_grass(art):
    """The wheatgrass as a texture, before swaying: {(x, y): colour}. A dense stand of blades,
    nearly upright, fanning out a little from the ribbon. Each column is a blade: lit ones and
    shaded ones in turn, deep green at the roots, fresh yellow-green up to the tips, the stand
    brighter on its left where the window's light falls; their tips make a ragged, spiky top."""
    tex = {}
    rnd = random.Random(47)
    heights = {}
    for x in range(1, 16):
        u = (x + 0.5 - 8.0) / 7.0
        heights[x] = 12.0 - 2.6 * u * u + (1.6 if x % 2 == 0 else -0.4) + rnd.uniform(-1.0, 1.0)
    for x in range(1, 16):
        u = (x + 0.5 - 8.0) / 7.0
        h = heights[x]
        lit = (x % 2 == 0)
        for j in range(int(h) + 1):
            y = 49 - j
            t = j / h
            st = 2.8 + 4.8 * t ** 0.8 - 1.3 * u + (0.9 if lit else -0.7)
            if j == int(h):
                st = 8.4 - 0.8 * u if lit else 6.8 - 0.8 * u                 # the tip
            tex[(x, y)] = r('sp_leaf', st)
    return tex


def sabzeh_dish(f):
    """The turquoise dish under the wheatgrass and the red ribbon tied round the clump."""
    ellipse(f, 8.0, 53.6, 7.4, 3.2, lambda u, v: r('turq', 6.8 - 2.6 * u - 1.6 * v) if v > -0.25 else None)
    for x in range(1, 15):
        f[(x, 52)] = r('turq', 8.8 - 0.25 * x)
    # the ribbon: a band round the grass, a bow at the front
    for x in range(2, 15):
        f[(x, 50)] = r('sp_nowruz_apple', 6.8 - 0.25 * x)
        f[(x, 51)] = r('sp_nowruz_apple', 4.8 - 0.2 * x)
    for (x, y, st) in ((6, 49, 7.6), (5, 49, 6.4), (9, 49, 6.0), (10, 49, 5.0), (7, 50, 8.4), (8, 50, 7.0),
                       (6, 52, 5.0), (5, 53, 4.4), (9, 52, 4.6), (10, 53, 3.8)):
        f[(x, y)] = r('sp_nowruz_apple', st)


EGG = [".aa.",
       "aAaa",
       "aaaa",
       "bbbb",
       "aaaa",
       ".dd."]


def eggs(f):
    """Three hand-painted eggs on an ivory plate, each a colour with a band across it in another
    and dots at its foot: rose banded gold, sky blue banded white, daffodil banded leaf green."""
    ellipse(f, 23.0, 55.5, 6.8, 1.8, lambda u, v: r('ivory', 8.8 - 1.6 * u - 1.4 * v))
    for x in range(18, 29):
        f[(x, 57)] = r('ivory', 5.2)
    paints = [  # (x, y, body, band, dot)
        (17, 50, 'sp_rose', 'sp_nowruz_gold', 'sp_wool'),
        (21, 49, 'sp_sky', 'sp_wool', 'sp_nowruz_gold'),
        (25, 50, 'sp_daffodil', 'sp_leaf', 'sp_rose'),
    ]
    for (x0, y0, body, band, dot) in paints:
        for j, row in enumerate(EGG):
            for i, ch in enumerate(row):
                if ch == '.':
                    continue
                lit = 7.6 - 1.2 * i - 0.4 * j
                if ch == 'A':
                    c = hexof(body, 9.6)
                elif ch == 'b':
                    c = hexof(band, (8.4 if band == 'sp_wool' else 6.6) - 0.8 * i)
                elif ch == 'd':
                    c = hexof(dot, 8.0 - 1.4 * (i - 1))
                else:
                    c = hexof(body, lit)
                f[(x0 + i, y0 + j)] = c
        f[(x0 + 4, y0 + 4)] = mix(f.get((x0 + 4, y0 + 4), r('ivory', 8)), hexof(body, 2.0), 0.6)   # its shadow


def apples(f):
    """Three red apples on an ivory plate, lit on their upper left, each with a deep rim on its
    shaded side so the three keep apart, a shine, a stalk, and a leaf."""
    ellipse(f, 37.0, 55.5, 6.8, 1.8, lambda u, v: r('ivory', 8.6 - 1.6 * u - 1.4 * v))
    for x in range(32, 43):
        f[(x, 57)] = r('ivory', 5.2)

    def apple(u, v):
        d = u * u + v * v
        st = 5.8 + 2.4 * round_lit(u, v)
        if d > 0.62 and (u + v > -0.2):
            st = 2.4                                         # the rim in shade
        return r('apple', st)
    for (cx, cy, rad) in ((34.0, 51.2, 3.0), (40.0, 51.2, 3.0), (37.0, 53.8, 3.2)):
        ellipse(f, cx, cy, rad, rad * 0.95, apple)
        f[(int(cx) - 1, int(cy) - 1)] = r('apple', 9.8)        # the shine
        f[(int(cx) - 2, int(cy))] = r('apple', 8.4)
        f[(int(cx), int(cy - rad) + 1)] = r('sp_bark', 2.0)      # the stalk's dimple
        f[(int(cx), int(cy - rad))] = r('sp_bark', 4.4)
    f[(41, 48)] = r('sp_leaf', 6.4)
    f[(42, 47)] = r('sp_leaf', 7.6)
    f[(42, 48)] = r('sp_leaf', 5.0)


def bowl_inside(x, y):
    cx, cy, rx, ry = BOWL
    return ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1.0


WATER_TOP = 45


def bowl_water(x, y):
    """The water's colour at (x, y): pale aqua, deeper at the bottom and the right, the cloth's
    warmth faint through it at the foot."""
    cx, cy, rx, ry = BOWL
    u, v = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
    c = mix(WATER, '#5E9EA0', max(0.0, 0.25 + 0.35 * u + 0.3 * v))
    if v > 0.75:
        c = mix(c, r('ivory', 7.0), 0.3)
    return c


def bowl(f):
    """The round glass bowl: the water within, the glass's rim and its light on the upper left,
    a few pebbles and a sprig of weed on the bottom. The fish is drawn per frame."""
    cx, cy, rx, ry = BOWL
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            if not bowl_inside(x, y):
                continue
            u, v = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            if y < WATER_TOP:
                c = mix(f.get((x, y), r('ivory', 7.0)), '#E8F4F2', 0.45)      # empty glass above the water
            else:
                c = bowl_water(x, y)
            d = u * u + v * v
            if d > 0.74:
                c = mix(c, '#E4F4F2' if u < 0.1 and v < 0.4 else '#4E7C80', 0.55)   # the glass's thickness
            f[(x, y)] = c
    # the water's surface and the rim
    for x in range(int(cx - rx) + 1, int(cx + rx)):
        if bowl_inside(x, WATER_TOP):
            f[(x, WATER_TOP)] = mix(bowl_water(x, WATER_TOP), '#E8FAF6', 0.5)
    ellipse(f, cx, cy - ry + 0.9, 4.2, 1.0, lambda u, v: '#F0FAF8' if abs(v) > 0.2 else '#C8E2DE')
    # light on the glass at the upper left
    for (x, y) in ((47, 47), (47, 48), (48, 46), (47, 49), (49, 45)):
        f[(x, y)] = '#F8FFFC'
    # pebbles and weed on the bottom
    for (x, st) in ((50, 6.0), (51, 7.2), (52, 5.0), (53, 6.6), (54, 4.8), (55, 6.2), (56, 5.4), (57, 7.0)):
        f[(x, 55)] = mix(r('sp_stone', st), r('sp_soil', st), 0.3)
    for (x, y, st) in ((56, 54, 5.2), (56, 53, 6.0), (57, 52, 6.4), (56, 51, 5.6), (55, 54, 4.6)):
        f[(x, y)] = r('sp_leaf', st)


def shadows(f):
    """Each thing's soft shadow on the cloth, to the front right, away from the window's light."""
    for (cx, cy, rx, ry, a) in ((7.5, 43.6, 5.0, 1.4, 0.45), (19.5, 43.2, 3.2, 1.0, 0.4),
                                (33.0, 43.2, 9.5, 1.3, 0.4), (46.5, 43.2, 3.2, 1.0, 0.4),
                                (58.0, 43.6, 3.5, 1.2, 0.4), (22.0, 48.0, 3.6, 1.0, 0.35),
                                (28.0, 47.6, 3.4, 1.0, 0.35), (33.5, 47.4, 2.4, 0.9, 0.35),
                                (39.0, 47.6, 3.4, 1.0, 0.35), (10.0, 56.6, 8.0, 1.2, 0.45),
                                (25.0, 56.8, 6.5, 0.9, 0.35), (39.0, 56.8, 6.5, 0.9, 0.35),
                                (55.5, 56.8, 8.5, 1.2, 0.5)):
        shade(f, cx, cy, rx, ry, a, '#2A0810')


# ---- the moving parts

def breath(k, n, offset=0.0):
    """A candle's slow breath: 0..1, once a loop, eased."""
    return 0.5 - 0.5 * math.cos(2 * math.pi * (k / n + offset))


def flames(f, k, n):
    """Each candle's flame: a steady bright core, its tip and its halo swelling and easing with
    the breath."""
    for i, cx in enumerate(CANDLES):
        b = breath(k, n, 0.37 * i)
        f[(cx, 30)] = FLAME[0]
        f[(cx, 29)] = mix(FLAME[1], FLAME[0], 0.3 * b)
        f[(cx, FLAME_Y)] = mix(f[(cx, FLAME_Y)], FLAME[2], 0.45 + 0.4 * b)
        for dx in (-1, 1):
            f[(cx + dx, 29)] = mix(f[(cx + dx, 29)], FLAME[3], 0.18 + 0.14 * b)
            f[(cx + dx, 30)] = mix(f[(cx + dx, 30)], FLAME[2], 0.28 + 0.14 * b)


def candle_light(f, k, n, sky):
    """The candles' warm light on what is near them, breathing with their flames. Nothing in the
    clock's neighbourhood changes (it keeps frame 0's light); the sky takes none."""
    out = dict(f)
    for (x, y), c in f.items():
        if (x, y) in sky:
            continue
        kk = 0 if sk.near_calm(x, y) else k
        a = 0.0
        for i, cx in enumerate(CANDLES):
            d = math.hypot(x - cx, (y - 29.5) * 1.2)
            if d < 9 and d > 0.8:
                a += 0.22 * (1 - d / 9) ** 1.5 * (0.8 + 0.2 * breath(kk, n, 0.37 * i))
        if a > 0:
            out[(x, y)] = mix(c, WARM, min(0.5, a))
    return out


def fish(f, k, n):
    """The goldfish circling its bowl once a loop: at the front it swims left, full and bright;
    at the back it swims right, paler through the water. It is drawn at sub-pixel places as one
    smooth shape (an ellipse, long side-on and short as it turns), coloured from its bright head
    to its deeper tail, so a pixel it crosses darkens once and clears once: two levels of
    coverage, full and a half laid over the water."""
    cx, cy = BOWL[0] + 0.3, 51.2
    th = 2 * math.pi * k / n
    px, py = cx + 3.0 * math.cos(th), cy + 1.5 * math.sin(th)
    hx = -math.sin(th)                                                    # its heading, left or right
    side = abs(math.sin(th))
    near = 0.5 + 0.5 * math.sin(th)                                       # 1 at the front, 0 at the back
    rx, ry = 1.2 + 1.0 * side, 1.0
    S = 4
    for y in range(int(py) - 2, int(py) + 3):
        for x in range(int(px) - 3, int(px) + 4):
            if not bowl_inside(x, y) or y <= WATER_TOP:
                continue
            cov, along = 0, 0.0
            for sy in range(S):
                for sx in range(S):
                    qx, qy = x + (sx + 0.5) / S, y + (sy + 0.5) / S
                    if ((qx - px) / rx) ** 2 + ((qy - py) / ry) ** 2 <= 1:
                        cov += 1
                        along += (qx - px) * hx
            if cov == 0:
                continue
            along /= cov
            cov /= S * S
            if cov < 0.22:
                continue
            body = FISH[1] if along > -0.5 * rx else FISH[2]                # the tail half deeper
            water = bowl_water(x, y)
            c = body if cov >= 0.55 else mix(water, body, 0.5)
            f[(x, y)] = mix(c, water, 0.35 * (1 - near))


def glint(f, k, n):
    """One soft band of light crossing the mirror's glass from upper left to lower right, over
    frames 4 to 17; at rest otherwise."""
    t0, t1 = 4, 17
    if not t0 <= k <= t1:
        return
    lo, hi = MIRROR[0] + 4 + 28, MIRROR[0] + 15 + 40
    c = lo - 2 + (hi - lo + 4) * (k - t0) / (t1 - t0)
    for (x, y) in list(f):
        if in_glass(x, y):
            w = max(0.0, 1 - abs(x + y - c) / 1.7)
            if w > 0:
                f[(x, y)] = mix(f[(x, y)], '#FFFFF4', 0.7 * w)


# ---- the picture

def compose_still(art):
    f = {}
    sky = set()
    for y in range(0, SILL):
        for x in range(N):
            f[(x, y)] = sky_at(x, y, art)
            sky.add((x, y))
    garden(f, art)
    if art:
        branch(f)
        orosi(f)
    for q in list(sky):
        if f[q] != sky_at(*q, art):
            sky.discard(q)
    curtains(f, art)
    for q in list(sky):
        if f[q] != sky_at(*q, art):
            sky.discard(q)
    sill(f)
    cloth(f)
    sunlight(f)
    shadows(f)
    hyacinth(f)
    candlestick(f, CANDLES[0])
    candlestick(f, CANDLES[1])
    mirror(f, art)
    bottle(f)
    samanu(f)
    senjed(f)
    garlic(f)
    somaq(f)
    eggs(f)
    apples(f)
    bowl(f)
    sabzeh_dish(f)
    return f, sky


def sway(tex, k, n):
    """The wheatgrass leaning a fraction of a pixel and back once a loop, more at its tips: each
    row samples the texture shifted, mixing neighbouring columns, so it moves softly."""
    s = 0.7 * math.sin(2 * math.pi * k / n)
    out = {}
    rows = {}
    for (x, y), c in tex.items():
        rows.setdefault(y, {})[x] = c
    for y, cols in rows.items():
        lean = s * max(0.0, (49 - y) / 13) ** 1.4
        for x in range(min(cols) - 1, max(cols) + 2):
            src = x - lean
            x0 = math.floor(src)
            t = src - x0
            a, b = cols.get(x0), cols.get(x0 + 1)
            if a and b:
                out[(x, y)] = mix(a, b, t)
            elif a and t < 0.5:
                out[(x, y)] = (a, 1 - 2 * t)
            elif b and t > 0.5:
                out[(x, y)] = (b, 2 * t - 1)
    return out


def paint(v):
    n = v.n
    art = v.art
    sk.sky(v, STOPS, glow_at=(18, 17, 18, '#FFF6DE') if art else None)
    still, sky = compose_still(art)
    tex = sabzeh_grass(art)
    frames = []
    for k in range(n):
        f = dict(still)
        for q, c in sway(tex, k, n).items():
            if q not in f:
                continue
            if isinstance(c, tuple):
                col, a = c
                f[q] = mix(f[q], col, a) if a < 1 else col
            else:
                f[q] = c
        sabzeh_dish(f)                    # the ribbon and dish over the grass's foot
        fish(f, k, n)
        glint(f, k, n)
        f = candle_light(f, k, n, sky)
        flames(f, k, n)
        frames.append({p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N})
    sk.press(v, frames, 'table', role='anim')


if __name__ == '__main__':
    sk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    sk.review(SLUG, face_keys=(0, 5, 10, 15), art_keys=(0, 5, 10, 15))
    sk.crop_view(SLUG, (40, 26, 63, 58), range(0, 20, 2), 'face', scale=8, name='crop-bowl.png')
    sk.crop_view(SLUG, (0, 26, 40, 58), range(0, 20, 4), 'face', scale=8, name='crop-left.png')
    sk.crop_view(SLUG, (0, 24, 63, 63), [0], 'face', scale=12, name='crop-table.png')
