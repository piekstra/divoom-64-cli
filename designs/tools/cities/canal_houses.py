"""canal-houses: Canal Houses, Cities after Dark.

A canal at blue hour in an old northern-European canal city of our own. Across the water
the tall, narrow houses stand shoulder to shoulder along the quay, each with its own gable
(a step gable, a bell, a neck, a spout), in deep red, brown and charcoal brick, with white
window frames, white sandstone trim and a hoisting beam under each top. Many of their
windows are lit. Between the two rows of houses a side canal runs away from us, and an
arched brick bridge carries the quay over it, its arch outlined in warm bulbs, a string of
lights swagged across above it between the two corner houses, and two bicycles leaning on
its iron railing. A houseboat lies moored against the quay on the left, green with white
trim, pots on its roof. The canal is calm and holds all of it upside down: the houses dark,
their windows and the bulbs warm, the arch and its bulbs closing into a ring with their own
reflection.

The loop's small story (20 frames at 200 ms, 4 s): slow shimmer bands drift across the
reflections toward us, three on the water at a time, each pixel dimmed once a loop by a
soft band and brightened back, so nothing flickers. Someone in the tall step-gabled house
on the left turns a lamp off (frames 3-7) and on again (13-17); on the houseboat a lamp
comes on (8-12) and goes off again (17-19, 0). The string lights breathe a little, once a
loop. Nothing else moves.

The face keeps the deep blue behind the clock and the date: the tall gables stand in the
two side columns, the houses between them low enough that their roofs sit under row 26.
The art version raises the middle houses' gables into that sky and adds, beyond the
bridge, small hazy houses at the end of the side canal and a church tower with a lantern
stage and a copper spire, and a crescent moon.

Places: a city of our own, no named street, house or church, no signs and no words.

Helpers of this design's own: gable_insets() (each gable's outline row by row), house()
(a canal house from its brick, gable and windows), far_houses() (the art version's view
beyond the bridge), deck(), bridge() and railing() (the arched bridge), bicycle(),
houseboat(), arch_bulbs() and string_lights(), keyed() (a level from keyframes, eased),
band() (the drifting shimmer bands) and canal_reflection() (the calm water holding the
picture, broken by still ripples and the shimmer).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cities_kit as ck  # noqa: E402
from cities_kit import M, C, mix, put, noise, rgb  # noqa: E402

SLUG = 'canal-houses'
FRAMES = 20
SPEED = 200
META = {"title": "Canal Houses", "category": "nature",
        "description": "Tall gabled canal houses lean shoulder to shoulder over still water at blue hour, their "
                       "windows lit, string lights swagged over an old brick bridge. #canalcity #nightcity "
                       "#pixelart"}

# The design's own materials: oxblood, brown and charcoal brick, the white paint of the window
# frames, the dark green of doors and the houseboat.
ck.register_ramps({
    'ch_oxblood': ck.make_ramp(['#0C0607', '#2C1012', '#6A2222', '#A44234', '#D2735A']),
    'ch_brown':   ck.make_ramp(['#0B0807', '#26170F', '#5A3620', '#925E3A', '#C48E5E']),
    'ch_char':    ck.make_ramp(['#07080B', '#18191F', '#383A44', '#60626C', '#90909A']),
    'ch_white':   ck.make_ramp(['#0E1016', '#363E4E', '#828CA0', '#CCD2DE', '#FFFFFF']),
    'ch_green':   ck.make_ramp(['#040807', '#0E1C17', '#1E3A30', '#3C6450', '#6E9878']),
})

# ---- the layout, in panel pixels

GROUND = 44         # the houses' lowest row (their doorsteps)
STREET = 45         # the quay's cobbles
COPING = 46         # the quay's stone edge
QWALL = 47          # the quay wall
WATER = 48          # the canal's first row
STOREYS = [39, 33, 27, 21, 15, 9, 3]   # where each storey starts, the ground floor first
MIRROR = 1.25       # rows of the picture to a row of water

# The houses, left to right: (x0, x1, top on the face, top in the art version, gable, brick,
# seed). On the face only the tall ones in the side columns rise above row 26.
HOUSES = [
    (-3, 3, 13, 13, 'bell', 'ch_brown', 1),
    (4, 10, 4, 4, 'step', 'brick', 2),
    (11, 19, 28, 15, 'neck', 'ch_oxblood', 3),
    (20, 24, 27, 10, 'spout', 'ch_char', 4),
    (41, 49, 28, 18, 'bell', 'ch_brown', 5),
    (50, 54, 27, 11, 'step', 'brick', 6),
    (55, 61, 6, 6, 'neck', 'ch_char', 7),
    (62, 68, 14, 14, 'spout', 'ch_oxblood', 8),
]

# Each storey's windows by the house's width: b brick, G glass, w a white mullion.
PATTERN = {5: 'bGwGb', 7: 'bGGbGGb', 8: 'bGGbbGGb', 9: 'bGwGbGwGb'}

# ---- the sky

SKY = ck.blue_hour_sky(horizon=42)


def sky(v):
    ck.sky(v, SKY, stars=8 if v.art else 3, seed=11, star_y=20)
    if v.art:
        ck.moon(v, 44, 7, 2.6, crescent=0.55, halo=3)


def sky_at(y):
    return ck.stops_colour(SKY, y)


# ---- the houses

def gable_insets(kind, w, gh):
    """How far in from each side the gable's outline sits, row by row from its top: a step
    gable climbing in steps, a spout gable's straight slopes to a narrow spout, a bell gable's
    curve flaring out at its foot, and a neck gable's tall neck with its pediment on top and
    a claw piece at each shoulder."""
    narrow = 3 if w % 2 else 2
    top = (w - narrow) // 2
    out = []
    for j in range(gh):
        if kind == 'step':
            ins = top - int(j * (top + 1) / gh)
        elif kind == 'spout':
            ins = top if j < 2 else int(round(top * (1 - (j - 1) / max(1, gh - 2))))
        elif kind == 'bell':
            ins = top if j == 0 else int(round(top * (1 - ((j - 1) / max(1, gh - 2)) ** 2.4)))
        else:  # neck
            if j == 0:
                ins = (w - 1) // 2 if w % 2 else w // 2 - 1
            elif j == 1:
                ins = max(0, top - 1)
            elif j == gh - 1:
                ins = 0
            elif j == gh - 2:
                ins = max(0, top - 1)
            else:
                ins = top
        out.append(max(0, min(ins, (w - 1) // 2)))
    return out


def window_colour(seed, i, s, j):
    """A lit window's glass at row j of its rows: warm lamplight, brighter in the middle of
    the house's room, a few with a cooler screen's light."""
    r = noise(seed * 7 + i, s, 51)
    pal = ck.WINDOW
    if r > 0.9:
        return [ck.COOL[2], ck.COOL[3], ck.COOL[3]][j]
    if r > 0.55:
        return [pal[2], pal[1], pal[2]][j]
    if r > 0.25:
        return [pal[3], pal[2], pal[3]][j]
    return [pal[4], pal[3], pal[3]][j]


def dark_glass(x, y):
    """An unlit window: dark glass holding the evening sky."""
    return mix(ck.ramp_colour('glass', 2.2), sky_at(max(0, y - 20)), 0.25)


def house(v, x0, x1, top_face, top_art, kind, ramp, seed):
    """A canal house from x0 to x1: brick in courses, lit a little on its left by the sky,
    its gable with white sandstone trim, a hoisting beam over the loft hatch, a storey of
    white-framed windows every six rows and a ground floor with its door. Returns its lit
    windows as (x0, y0, x1, y1) boxes."""
    top = top_art if v.art else top_face
    w = x1 - x0 + 1
    gmin = 4 if w <= 5 else 5
    starts = [s for s in STOREYS if s >= top + gmin]
    gb = starts[-1]                                   # the gable's foot
    gh = gb - top
    ins = gable_insets(kind, w, gh)
    shape = {}
    for j in range(gh):
        for x in range(x0 + ins[j], x1 - ins[j] + 1):
            shape[(x, top + j)] = j
    for y in range(gb, GROUND + 1):
        for x in range(x0, x1 + 1):
            shape[(x, y)] = None
    # brick in courses
    for (x, y) in shape:
        st = 2.6 + 0.35 * (noise(x, y, seed + 30) - 0.5) + (0.15 if y % 2 else 0)
        if x == x0:
            st += 0.5
        elif x == x1:
            st -= 0.6
        put(v, x, y, M(ramp, st, 0.8))
    # sandstone trim along the gable's outline and a cap on its top
    for (x, y), j in shape.items():
        if j is None:
            continue
        edge = (x - 1, y) not in shape or (x + 1, y) not in shape or (x, y - 1) not in shape
        if edge:
            lit = x <= (x0 + x1) / 2
            put(v, x, y, M('stone', 5.4 if lit else 4.2, 0.9))
    # a white cornice band under the gable
    for x in range(x0, x1 + 1):
        put(v, x, gb, M('ch_white', 5.0 if x < x1 else 4.2, 0.8))
    lit = []
    # the loft hatch and the hoisting beam over it
    cx = x0 + (w - 1) // 2
    hw = 1 if w <= 5 else 2
    hx0 = cx
    bx = cx + (1 if hw == 2 and w % 2 == 0 else 0)
    hy1 = gb - 1
    hy0 = gb - 2
    hatch_lit = noise(seed, 1, 77) > 0.5
    for x in range(hx0, hx0 + hw):
        for y in range(hy0, hy1 + 1):
            if hatch_lit:
                put(v, x, y, C(ck.WINDOW[3] if y == hy0 else ck.WINDOW[4]))
            else:
                put(v, x, y, M('ch_green', 2.6, 0.8))
    if hatch_lit:
        lit.append((hx0, hy0, hx0 + hw - 1, hy1))
    by = max(top + 1, hy0 - 2)
    put(v, bx, by, M('wood', 1.2, 0.9))           # the beam's end
    put(v, bx, by - 1, M('wood', 4.4, 0.9))       # its lit top
    put(v, bx, by + 1, M('metal', 3.4, 0.9))      # the hook
    # the storeys' windows
    pat = PATTERN[w]
    for s in starts:
        ground = s == STOREYS[0]
        groups = []
        i = 0
        while i < len(pat):
            if pat[i] in 'Gw':
                j = i
                while j < len(pat) and pat[j] in 'Gw':
                    j += 1
                groups.append((i, j - 1))
                i = j
            else:
                i += 1
        door = None
        if ground:
            door = groups[0] if noise(seed, 2, 5) > 0.5 else groups[-1]
        for gi, (a, b) in enumerate(groups):
            on = noise(seed * 3 + gi, s, 61) > (0.42 if not ground else 0.3)
            if (a, b) == door:
                # the door: dark green, a lit fanlight over it, a stone step
                for x in range(x0 + a, x0 + b + 1):
                    put(v, x, s, M('ch_white', 5.0, 0.8))
                    put(v, x, s + 1, C(ck.WINDOW[3]) if on else M('glass', 2.0, 0.8))
                    for y in range(s + 2, s + 5):
                        put(v, x, y, M('ch_green', 2.4 + (0.8 if x == x0 + a else 0), 0.8))
                    put(v, x, s + 5, M('stone', 4.2, 0.9))
                if on:
                    lit.append((x0 + a, s + 1, x0 + b, s + 1))
                continue
            for x in range(x0 + a, x0 + b + 1):
                put(v, x, s, M('ch_white', 5.6 if x == x0 + a else 5.0, 0.8))
                put(v, x, s + 4, M('ch_white', 5.4, 0.8))
                for j, y in enumerate(range(s + 1, s + 4)):
                    if pat[x - x0] == 'w':
                        put(v, x, y, M('ch_white', 5.0, 0.8))
                    elif on:
                        put(v, x, y, C(window_colour(seed, gi, s, j)))
                    else:
                        put(v, x, y, C(dark_glass(x, y)))
            if on:
                lit.append((x0 + a, s + 1, x0 + b, s + 3))
    return lit


# The art version's church tower beyond the bridge, top to bottom: m its finial, S and s
# the copper spire's lit and shaded sides, r and R a stone cornice lit and in shadow, L the
# open lantern stage's pillars with lamplight (w) between them, B, b and d its brick lit,
# plain and in shadow, W the belfry's louvres with a little light behind them.
TOWER = ['....m....',
         '....S....',
         '...Ss....',
         '...Ss....',
         '...Sss...',
         '..SSsss..',
         '..rrrRR..',
         '..LwLwL..',
         '..LwLwL..',
         '.rrrrrRR.',
         '.Bbbbbbd.',
         '.BbWbWbd.',
         '.BbWbWbd.',
         '.Bbbbbbd.',
         'rrrrrrRRR',
         'Bbbbbbbbd',
         'BbbWbbbbd',
         'BbbWbbbbd',
         'Bbbbbbbbd',
         'Bbbbbbbbd',
         'Bbbbbbbbd',
         'Bbbbbbbbd',
         'Bbbbbbbbd',
         'Bbbbbbbbd',
         'Bbbbbbbbd',
         'Bbbbbbbbd',
         'Bbbbbbbbd',
         'Bbbbbbbbd',
         'Bbbbbbbbd',
         'Bbbbbbbbd',
         'Bbbbbbbbd',
         'Bbbbbbbbd']
TOWER_AT = (28, 10)


def far_houses(v):
    """The houses at the end of the side canal beyond the bridge: small gables, hazy in the
    last of the light, a few windows lit; in the art version a church tower of brick with a
    lantern stage and a spire rises behind them."""
    if v.art:
        legend = {'m': ('metal', 5.0), 'S': ('ch_green', 5.6), 's': ('ch_green', 3.4), 'r': ('stone', 4.6),
                  'R': ('stone', 3.2), 'L': ('stone', 3.8), 'B': ('brick', 4.2), 'b': ('brick', 3.0),
                  'd': ('brick', 2.0)}
        for j, row in enumerate(TOWER):
            y = TOWER_AT[1] + j
            for i, ch in enumerate(row):
                x = TOWER_AT[0] + i
                if ch == 'w':
                    c = ck.WINDOW[3] if j % 2 else ck.WINDOW[2]
                elif ch == 'W':
                    c = ck.WINDOW[5]
                elif ch in legend:
                    c = ck.ramp_colour(*legend[ch])
                else:
                    continue
                put(v, x, y, C(mix(c, sky_at(y), 0.3)))
    if not v.art:
        return
    xs = [(23, 27, 37), (28, 30, 39), (34, 37, 38), (38, 41, 36)]
    for i, (a, b, top) in enumerate(xs):
        w = b - a + 1
        cx = (a + b) / 2
        for y in range(top, 43):
            for x in range(a, b + 1):
                dy = y - top
                if dy < 3 and abs(x - cx) > dy + 0.6:
                    continue
                st = 2.6 + (0.8 if x == a else 0) + 0.5 * (noise(x, y, 70 + i) - 0.5)
                c = ck.ramp_colour(['ch_brown', 'brick', 'ch_char', 'ch_oxblood'][i], st)
                if dy >= 3 and (y - top) % 2 == 1 and 0 < x - a < w - 1 and (x - a) % 2 == 1:
                    c = ck.WINDOW[3] if noise(x, y, 80 + i) > 0.45 else mix(dark_glass(x, y), '#000000', 0.2)
                    put(v, x, y, C(mix(c, sky_at(y), 0.22)))
                    continue
                put(v, x, y, C(mix(c, mix(sky_at(y), '#8A92C0', 0.4), 0.3)))


# ---- the bridge

BX0, BX1 = 21, 43            # the bridge's ends, where it meets the quay
HUMP = 5                     # how much higher its road is over the arch than at its ends
ARCH = (32, 48.0, 7.4, 6.2)  # the arch's opening: its middle at the waterline, half its width, its rise


def deck(x):
    """The bridge's road at column x: level with the quay at its ends, HUMP rows higher over
    the arch."""
    t = (x - 32) / (BX1 - 32 + 0.5)
    return int(round(STREET - HUMP * max(0.0, 1 - t * t) ** 0.6))


def bridge(v):
    """The arched brick bridge over the side canal: its body in brick, a stone coping along
    its road, the arch ringed in voussoirs of brick and stone, and the dark water under it
    seen through the arch. Returns the arch's opening."""
    ax, ay, rx, ry = ARCH
    opening = set()
    for x in range(BX0, BX1 + 1):
        d = deck(x)
        for y in range(d, WATER):
            e = ((x - ax) / rx) ** 2 + ((y - ay) / ry) ** 2
            if e < 1:
                opening.add((x, y))
                # through the arch: the side canal under the bridge, dark, a far light on it
                c = mix('#020409', '#101A30', max(0.0, (y - 42) / 6.0) * 0.7)
                if x in (29, 35) and y >= WATER - 2:
                    c = mix(c, ck.WINDOW[4], 0.3)
                put(v, x, y, C(c))
            elif e < 1.5 and y > d:
                vous = (int(math.degrees(math.atan2(y - ay, (x - ax) * ry / rx)) + 180) // 20) % 2
                put(v, x, y, M('stone', 4.6, 0.9) if vous else M('brick', 3.8, 0.9))
            elif y == d:
                put(v, x, y, M('stone', 5.6 if x < 34 else 4.8, 0.9))
            else:
                st = 2.3 + 0.35 * (noise(x, y, 9) - 0.5) + (0.15 if y % 2 else 0)
                put(v, x, y, M('brick', st - (0.6 if x in (BX0, BX1) else 0), 0.8))
    return opening


def railing(v):
    """The bridge's iron railing: a top rail three rows over the road, a baluster every third
    column."""
    for x in range(BX0 + 2, BX1 - 1):
        d = deck(x)
        put(v, x, d - 3, M('metal', 4.2 if x < 34 else 3.4, 1.0))
        if x % 3 == 0:
            put(v, x, d - 2, M('ink', 3.0, 1.0))
            put(v, x, d - 1, M('ink', 3.0, 1.0))


# A bicycle seen from the side, front wheel on the right: s its saddle, h its handlebar,
# f the frame's paint, o its tyres, m the metal of the stem and seat post.
BIKE = ['..ss...hh.',
        '...m...m..',
        '.oofffffo.',
        'o..of.fo.o',
        'o..o.f.o.o',
        '.oo....oo.']


def bicycle(v, x0, y0, paint, step, flip=False):
    leg = {'s': M('ink', 1.0, 1.0), 'h': M('metal', 7.0, 1.0), 'm': M('metal', 7.6, 1.0),
           'f': M(paint, step, 1.0), 'o': M('ink', 0.6, 1.0)}
    rows = [r[::-1] for r in BIKE] if flip else BIKE
    ck.sprite(v, x0, y0, rows, leg)


# ---- the houseboat

# A houseboat moored at the quay: l leaves of the pots (p) on its roof, r the roof's edge,
# R the roof, c the cabin's painted planks, W its big window (lit by the story), w a small
# lit window, d its door, g the gunwale's pale stripe, h the hull, k the hull at the water.
BOAT = ['..l....l.l........',
        '..p....ppp........',
        '.rRRRRRRRRRRRRRRr.',
        '.cWWWWccwwcdccwwc.',
        '.cWWWWccwwcdccwwc.',
        'gggggggggggggggggg',
        'hhhhhhhhhhhhhhhhhh',
        '.kkkkkkkkkkkkkkkk.']
BOAT_AT = (0, 40)


def houseboat(v):
    """The houseboat: its pixels painted; returns its story window's pixels."""
    x0, y0 = BOAT_AT
    leg = {'l': M('leaf', 6.4, 1.0), 'p': M('terracotta', 5.6, 1.0), 'r': M('ch_white', 5.4, 1.0),
           'R': M('ch_char', 3.4, 1.0), 'c': M('ch_green', 5.4, 0.9), 'd': M('ch_oxblood', 4.4, 0.9),
           'g': M('ch_white', 4.8, 1.0), 'h': M('ink', 2.6, 0.9), 'k': M('ink', 1.4, 0.9)}
    story = []
    for j, row in enumerate(BOAT):
        for i, ch in enumerate(row):
            x, y = x0 + i, y0 + j
            if ch == 'W':
                story.append((x, y))
                put(v, x, y, C(STORY_OFF))
            elif ch == 'w':
                put(v, x, y, C(ck.WINDOW[2] if j == 3 else ck.WINDOW[3]))
            elif ch in leg:
                put(v, x, y, leg[ch])
    return story


def boat_pixels():
    x0, y0 = BOAT_AT
    return {(x0 + i, y0 + j) for j, row in enumerate(BOAT) for i, ch in enumerate(row) if ch != '.'}


# ---- the quay

def quay(v):
    for x in range(64):
        st = 2.0 + 0.8 * (noise(x // 2, 1, 15) - 0.5)
        put(v, x, STREET, M('cobbles', st, 1.0))
        put(v, x, COPING, M('stone', 4.4 if x % 6 else 3.6, 0.9))
        put(v, x, QWALL, M('brick', 1.8 + 0.5 * (noise(x, 2, 16) - 0.5), 0.8))


# ---- the story

STORY_OFF = '#2A2630'        # the houseboat's window with its lamp off: a dim room


def keyed(keys, k, n=FRAMES):
    """A level at frame k from keyframes [(frame, level)], eased between them, looping."""
    keys = sorted(keys)
    ext = [(f - n, lv) for f, lv in keys] + keys + [(f + n, lv) for f, lv in keys]
    for (f0, a), (f1, b) in zip(ext, ext[1:]):
        if f0 <= k <= f1:
            return a if f1 == f0 else a + (b - a) * ck.smoothstep((k - f0) / (f1 - f0))
    return keys[0][1]


# the tall house's window that goes dark and comes back, and the houseboat's that lights
STORY_PANE = (5, 22, 6, 24)
HOUSE_KEYS = [(0, 1), (3, 1), (7, 0), (13, 0), (17, 1)]
BOAT_KEYS = [(0, 0.15), (8, 0), (12, 1), (16, 1), (20, 0.15)]


# ---- string lights

def arch_bulbs():
    """Where the bulbs outlining the bridge's arch sit: along its outer ring, every other
    pixel, from the waterline on one side over the crown to the other."""
    ax, ay, rx, ry = ARCH
    pts = []
    for i in range(121):
        t = math.pi * i / 120
        p = (int(round(ax - (rx + 1.2) * math.cos(t))), int(round(ay - (ry + 1.1) * math.sin(t))))
        if p[1] < WATER - 1 and p not in pts:
            pts.append(p)
    return pts[::2]


def string_lights(v):
    """Warm bulbs on a wire swagged across the side canal between the two corner houses,
    and a row of bulbs outlining the bridge's arch, all breathing a little once a loop.
    Returns the bulbs' frames (with their halo) for a light layer and the bulbs' places."""
    bulbs = []
    pts = ck.catenary(24, 28, 40, 28, 2.6)
    for i, (x, y) in enumerate(pts):
        put(v, x, y, M('ink', 2.6, 1.0))
        if i % 2 == 0 and 0 < i < len(pts) - 1:
            bulbs.append((x, y + 1))
    bulbs += arch_bulbs()
    br = ck.breath(FRAMES, depth=1.0, cycles=1, speed_ms=SPEED)
    frames = []
    for k in range(FRAMES):
        b = 0.5 + 0.5 * (br(k) - 1.0)          # 0 .. 1, once a loop
        f = {}
        for i, (x, y) in enumerate(bulbs):
            warm = ['#FFE7B0', '#FFD08A', '#FFE7B0', '#FFC27A'][i % 4]
            f[(x, y)] = mix(mix(warm, '#B07038', 0.3), warm, 0.65 + 0.35 * b)
        frames.append(f)
    return ck.halo(v, frames, '#FFD08A', strength=0.2), bulbs


# ---- the water

def water_base(x, y):
    """The canal's own colour: the evening sky's blue on the far water, darkening toward us."""
    d = (y - WATER) / (63 - WATER)
    return mix('#1C3358', '#060C18', d ** 0.8)


def band(x, y, k, n=FRAMES, bands=3):
    """How much a slow shimmer band lies over (x, y) in frame k, 0..1: `bands` soft bands on
    the water at a time, closer together far off, bending gently across it, each drifting
    toward us one spacing a loop, so each pixel is dimmed once a loop by a smooth rise and
    fall and never flickers."""
    d = y - WATER
    u = bands * ((d + 0.5) / (64 - WATER)) ** 0.8
    ph = (u - k / n + 0.07 * math.sin(x / 6.5 + 0.4 * d)) % 1.0
    half = 0.24
    if abs(ph - 0.5) >= half:
        return 0.0
    return 0.5 + 0.5 * math.cos(math.pi * (ph - 0.5) / half)


def canal_reflection(v, source, region):
    """The calm canal holding the picture above it upside down, MIRROR rows of the picture
    to a row of water, softened a little across: the houses as dark shapes, their windows,
    the lamps and the bulbs as warm light, the arch closing into a ring. Still ripples break
    it: some rows shifted a pixel aside, some broken into darker dashes. A bright light runs
    a little longer down the water. The drifting shimmer bands (band()) dim it softly as
    they pass. source(k, x, y): the picture's colour above the water. Returns n frames for
    a light layer."""
    out = []
    jit = {}
    for y in range(WATER, 64):
        d = y - WATER
        r = noise(3, y, 91)
        jit[y] = 0 if d < 4 or 0.25 < r < 0.75 else (1 if r >= 0.75 else -1)

    def seen(k, x, sy):
        cs = [source(k, x + dx, sy) for dx in (-1, 0, 1)]
        if cs[1] is None:
            return None
        cs = [c or cs[1] for c in cs]
        soft = mix(mix(cs[0], cs[2], 0.5), cs[1], 0.6)
        top = max(cs, key=lambda c: max(rgb(c)))
        # a light keeps its own colour; walls and roofs run together
        return mix(soft, top, 0.7) if max(rgb(top)) > 170 and top == cs[1] else soft

    for k in range(FRAMES):
        f = {}
        for (x, y) in region:
            d = y - WATER
            sy = WATER - 1 - int(d * MIRROR)
            sx = x + jit[y]
            c = seen(k, sx, sy)
            up = seen(k, sx, sy - 1)
            if c is not None and up is not None and max(rgb(c)) < 170:
                c = mix(c, up, 0.35)
            # a light runs a little longer down the water
            for dy in (1, 2):
                c2 = source(k, sx, sy + dy)
                if c2 is not None and max(rgb(c2)) > 215 and (c is None or max(rgb(c)) < max(rgb(c2)) - 40):
                    c = mix(c2, c or c2, 0.35 * dy)
            wb = water_base(x, y)
            if c is None:
                f[(x, y)] = wb
                continue
            g = max(rgb(c)) / 255.0
            lightish = max(0.0, min(1.0, (g - 0.5) / 0.35))
            refl = mix(mix(c, '#08111F', 0.45), c, lightish)
            a = (0.6 + 0.3 * lightish) * (1 - 0.3 * d / 15)
            # still ripples: every third row broken into darker dashes
            if d % 3 == 2 and noise((x + 5 * d) // 4, d, 93) < 0.4:
                a *= 0.72
            a *= 1 - 0.55 * band(x, y, k)
            f[(x, y)] = mix(wb, refl, a)
        out.append(f)
    return out


# ---- the picture

def paint(v):
    sky(v)
    far_houses(v)
    lit = []
    for h in HOUSES:
        lit += house(v, *h)
    quay(v)
    bridge(v)
    railing(v)
    bicycle(v, 31, deck(36) - 6, 'glass', 8.0, flip=True)
    bicycle(v, 24, deck(29) - 6, 'terracotta', 8.0)
    story_boat = houseboat(v)

    # the story's window in the tall step-gabled house: its fourth storey's left pane, lit
    # warm; the frames fade it out and back
    wx0, wy0, wx1, wy1 = STORY_PANE
    story_house = {}
    for x in range(wx0, wx1 + 1):
        for j, y in enumerate(range(wy0, wy1 + 1)):
            on = [ck.WINDOW[2], ck.WINDOW[1], ck.WINDOW[2]][j]
            put(v, x, y, C(on))
            story_house[(x, y)] = (on, mix(dark_glass(x, y), '#000000', 0.1))

    def house_on(k):
        return keyed(HOUSE_KEYS, k)

    def boat_on(k):
        return keyed(BOAT_KEYS, k)

    # light: every lit window on the brick round it, the story's two windows, the bulbs
    for (x0, y0, x1, y1) in lit:
        if x0 <= wx1 and x1 >= wx0 and y0 <= wy1 and y1 >= wy0:
            continue
        ck.window_light((x0 + x1) / 2, (y0 + y1) / 2, 3.0, 0.7, box=(x0, y0, x1, y1), tint=0.25).apply(v)
    ck.window_light((wx0 + wx1) / 2, (wy0 + wy1) / 2, 3.0, 0.7, box=(wx0, wy0, wx1, wy1), tint=0.25,
                    fl=house_on, where=lambda x, y: x < 10).apply(v)
    bx = sum(p[0] for p in story_boat) / len(story_boat)
    by = sum(p[1] for p in story_boat) / len(story_boat)
    ck.window_light(bx, by, 4.0, 0.9, box=(min(p[0] for p in story_boat), 43, max(p[0] for p in story_boat), 44),
                    tint=0.4, fl=boat_on).apply(v)

    bulbs, bulb_px = string_lights(v)
    for (x, y) in bulb_px[::3]:
        ck.Light(x, y, 3.0, 0.5, tint=0.25, colour=ck.LAMP_TINT).apply(v)

    windows = []
    for k in range(FRAMES):
        f = {}
        a = house_on(k)
        for p, (on, off) in story_house.items():
            f[p] = mix(off, on, a)
        b = boat_on(k)
        for (x, y) in story_boat:
            on = ck.WINDOW[2] if y == BOAT_AT[1] + 3 else ck.WINDOW[3]
            f[(x, y)] = mix(STORY_OFF, on, b)
        windows.append(f)
    v.anim('windows', windows, role='light', lit=False)
    v.anim('string-lights', bulbs, role='light', lit=False)

    boat = boat_pixels()
    region = {(x, y) for x in range(64) for y in range(WATER, 64)} - boat

    cache = {}

    def source(k, x, y):
        if not (0 <= x < 64 and 0 <= y < WATER):
            return None
        key = (k, x, y)
        if key in cache:
            return cache[key]
        c = windows[k].get((x, y)) or bulbs[k].get((x, y))
        if c is None:
            p = v.base.get(x, y) or v.back.get(x, y)
            c = v.colour(p, x, y, k) if p else None
        cache[key] = c
        return c

    v.anim('reflections', canal_reflection(v, source, region), role='light', lit=False)


if __name__ == '__main__':
    ck.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
