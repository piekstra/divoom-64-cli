"""rainy-day-beats: Rainy Day Beats, Music I: Late Night Radio's lo-fi night.

The lo-fi genre's own cozy room at night, as a still life, with no one in it. A wooden record
player stands on a low walnut sideboard in front of a big window: a teak plinth, a black
record turning on its chrome platter, an orange label with a cream wedge, a cool sheen
across the vinyl, and the tone arm resting in the groove. At the left a table lamp with a
fabric shade throws a pool of gold light along the sideboard, and beside it a monstera in a
terracotta pot catches the lamp; the leaf in front of the shade glows through it, its veins
dark. At the right three record sleeves in plain red, teal and mustard stand against the
turntable, a record half out of the front one. On a teal cushion at the foot of the
sideboard a ginger dog sleeps curled up, its head on its front paws, its cream-blazed face
toward us and its ears hanging either side. Behind, rain runs down the glass in front of a
blurred blue city: the dark shapes of the buildings across the street and their lights out
of focus, still drops clinging to the pane. The window's blue falls faintly on the far side
of everything, the lamp's gold on the near side. On the face the window's dark top is the
series' calm dark behind the clock, rain runs only in the columns beside it and below the
date, and the window's slim frame stands at the panel's edges.

The loop is one bar of the tune: 20 frames of 160 ms, 3.2 s at 75 bpm. The record turns once:
the label's wedge and a glint on the grooves sweep round clockwise, about two pixels a
frame, so it never strobes. The dog breathes once, its side rising through frames 0-10 and
settling through 10-19, and its right ear twitches in frames 13 and 14. Drops run down the
glass, each in its own column, stopping and starting, a lap a loop. The lamp glows steady.
No pixel changes faster than twice a second.

The art version shows the whole window: rain across all of the glass, three tall towers in
the blurred city with more lights, and the window's head across the top under a strip of
the room's wall and its picture rail.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import music_kit as mk  # noqa: E402
from music_kit import M, C, N, near_calm, mix, smoothstep  # noqa: E402

SLUG = 'rainy-day-beats'
FRAMES = 20
SPEED = 160          # 20 frames of 160 ms: 3.2 s, one bar of the tune at 75 bpm
META = {"title": "Rainy Day Beats", "category": "creative",
        "description": "A record turns on a wooden turntable by a rain-streaked window while a dog sleeps "
                       "in the lamplight beside a monstera. #lofi #vinyl #pixelart"}


def ramp11(stops):
    """An 11-step ramp through (step, colour) stops."""
    return [mk.stops_colour(stops, i).upper() for i in range(11)]


mk.register_ramps({
    # the turntable's plinth: a warm teak, lighter than the cabinet's walnut
    'rdb_teak': ramp11([(0, '#0E0806'), (3, '#2E1A10'), (6, '#6E4226'), (10, '#E0A464')]),
    # monstera leaves
    'rdb_leaf': ramp11([(0, '#030C08'), (3, '#0E2E1A'), (6, '#2A6A36'), (10, '#A8E07C')]),
    # a terracotta pot
    'rdb_clay': ramp11([(0, '#100606'), (3, '#3A1A12'), (6, '#8A4428'), (10, '#F4A878')]),
    # the dog: a golden ginger coat, darker ears, a cream blaze, muzzle and paws
    'rdb_fur': ramp11([(0, '#160C06'), (3, '#5A3012'), (6, '#C07A30'), (10, '#FFE6B4')]),
    'rdb_ear': ramp11([(0, '#100704'), (3, '#40200C'), (6, '#8E4E1E'), (10, '#E0A468')]),
    'rdb_cream': ramp11([(0, '#1A120C'), (3, '#524030'), (6, '#BC9E78'), (10, '#FFF8E6')]),
    # the dog's cushion and the lamp's glazed base: a dusty teal
    'rdb_teal': ramp11([(0, '#041012'), (3, '#103438'), (6, '#2C6E6E'), (10, '#9CD8CC')]),
})

# ---- the window: the night beyond the glass, its top the series' calm dark

SKY_RAIN = mk.SKY_TOP + [(30, '#1C1E46'), (36, '#26305E'), (44, '#2E3C6C'), (63, '#2E3C6C')]
CITY_DARK = '#0A0C22'
WINDOW_LIGHT = '#1E3070'      # the city's blue through the glass, on what stands before it

# blurred buildings across the street: (x0, x1, top row)
BUILDINGS = [(-4, 6, 29), (7, 15, 32), (15, 24, 30), (24, 33, 33), (33, 41, 29), (41, 50, 32), (50, 57, 28),
             (57, 68, 31)]
ART_TOWERS = [(15, 24, 12), (33, 41, 7), (50, 57, 15)]
# lights in the city, out of focus: (x, y, colour, radius, strength)
BOKEH = [(8, 27, '#FFB45A', 2.6, 0.55), (15, 33, '#BFD8FF', 1.4, 0.7), (19, 28, '#FFC870', 1.2, 0.8),
         (24, 30, '#5EE0D8', 2.4, 0.4), (31, 27, '#FFB45A', 1.4, 0.75), (37, 29, '#FF7AAE', 2.2, 0.45),
         (44, 27, '#FFC870', 1.6, 0.7), (47, 35, '#BFD8FF', 2.2, 0.5), (54, 30, '#FFB45A', 2.0, 0.55),
         (60, 27, '#5EE0D8', 1.4, 0.6), (13, 40, '#FFC870', 2.0, 0.5), (3, 22, '#BFD8FF', 1.4, 0.55),
         (60, 16, '#FFC870', 1.6, 0.5), (8, 12, '#FF7AAE', 1.4, 0.4), (58, 41, '#FF7AAE', 1.8, 0.5),
         (27, 31, '#FFE0A0', 1.0, 0.6)]
ART_BOKEH = [(19, 16, '#FFC870', 1.6, 0.55), (37, 11, '#BFD8FF', 1.6, 0.5), (36, 19, '#FFB45A', 1.8, 0.6),
             (53, 20, '#FFC870', 1.6, 0.5), (22, 23, '#5EE0D8', 1.5, 0.45)]


def window_view(v):
    """The night through the glass: the calm dark at the top, a blue haze lower down over
    the blurred shapes of the buildings across the street and their lights, out of focus."""
    mk.backdrop(v, SKY_RAIN)
    blds = BUILDINGS + (ART_TOWERS if v.art else [])
    for y in range(N):
        for x in range(N):
            if not v.art and near_calm(x, y):
                continue
            cov = 0.0
            for (x0, x1, top) in blds:
                a = smoothstep((x + 0.5 - x0) / 2.0 + 0.5) * smoothstep((x1 - x - 0.5) / 2.0 + 0.5)
                b = smoothstep((y + 0.5 - top) / 2.5 + 0.3)
                cov = max(cov, a * b)
            if cov > 0:
                p = v.back.get(x, y)
                v.back.put(x, y, C(mix(p[1], CITY_DARK, 0.8 * cov)))
    for (x0, y0, col, r, s) in BOKEH + (ART_BOKEH if v.art else []):
        mk.halo(v, x0 + 0.5, y0 + 0.5, r + 1.2, col, strength=s)


# ---- the window's frame, and in the art version the wall above it

STILES = ((0, 1), (62, 63))     # the frame's sides, at the panel's edges
HEAD = 6                        # the art version: the frame's head, under a strip of wall


def frame(v):
    """The window's slim painted frame: its sides at the panel's edges, the inner edge of each
    catching a little light; in the art version its head across the top, and above it the
    room's wall with a picture rail."""
    top = HEAD if v.art else 0
    for (x0, x1) in STILES:
        for y in range(top, SILL[0]):
            for x in range(x0, x1 + 1):
                inner = (x == x1) if x0 == 0 else (x == x0)
                mk.put(v, x, y, M('wood', 3.2 if inner else 1.8, 0.8))
    if v.art:
        for x in range(N):
            for y in range(HEAD - 3):
                mk.put(v, x, y, M('wall', 2.2 + 0.3 * y, 0.8))
            mk.put(v, x, 1, M('wood', 3.0, 0.8))             # the picture rail
            mk.put(v, x, HEAD - 3, M('wood', 1.4, 0.6))
            mk.put(v, x, HEAD - 2, M('wood', 2.2, 0.7))
            mk.put(v, x, HEAD - 1, M('wood', 1.6, 0.6))
            mk.put(v, x, HEAD, M('wood', 3.4, 0.9))           # the head's lit underside


# ---- the cabinet, the floor

CAB_BACK, CAB_LIP = 47, 51      # its top surface, back edge to the lit front edge
CAB_FOOT = 58                   # the bottom of its front
LEGS = (3, 59)
SILL = (44, 46)                 # the window sill, behind the cabinet


def cabinet(v):
    """A low walnut sideboard running off both edges: its top catching the lamp, a lit lip,
    door panels with small brass pulls, short tapered legs, and the floor under it; the
    window's sill just behind it."""
    for y in range(SILL[0], SILL[1] + 1):
        for x in range(N):
            mk.put(v, x, y, M('wood', 4.2 if y == SILL[0] else 2.0, 0.7))
    for y in range(CAB_BACK, CAB_LIP):
        for x in range(N):
            mk.put(v, x, y, M('wood', 2.6 + 0.4 * (y - CAB_BACK), 0.9))
    for x in range(N):
        mk.put(v, x, CAB_LIP, M('wood', 5.4, 1.0))
        mk.put(v, x, CAB_LIP + 1, M('wood', 2.0, 0.6))
    doors = ((-3, 20), (22, 41), (43, 66))
    for y in range(CAB_LIP + 2, CAB_FOOT + 1):
        for x in range(N):
            step = 0.8
            for (d0, d1) in doors:
                if d0 <= x <= d1:
                    # each door a raised frame round a sunken panel, lit along its top and left
                    inset = d0 + 2 <= x <= d1 - 2 and CAB_LIP + 4 <= y <= CAB_FOOT - 2
                    rim = (y == CAB_LIP + 3 or x == d0 + 1) and not inset
                    step = 1.8 if inset else (3.4 if rim else 2.6)
                    if (y == CAB_LIP + 4 and inset) or (x == d0 + 2 and inset):
                        step = 1.2
            mk.put(v, x, y, M('wood', step, 0.7))
    for px in (18, 46):
        mk.put(v, px, 55, M('brass', 4.6, 1.0))
    for y in range(CAB_FOOT + 1, N):
        for x in range(N):
            mk.put(v, x, y, M('wood', 1.4 + 0.2 * (y - CAB_FOOT), 0.6))
    for lx in LEGS:
        for y in range(CAB_FOOT + 1, CAB_FOOT + 4):
            mk.put(v, lx, y, M('wood', 3.0, 0.8))
            mk.put(v, lx + 1, y, M('wood', 1.6, 0.5))


# ---- the turntable

PLINTH = (22, 50, 32, 47)       # its top surface: x0, x1, y0, y1
PLINTH_FRONT = 3                # rows of its front face
REC = (35.0, 39.6)              # the record's middle
RX, RY = 10.6, 6.3
LABEL = 0.34                    # the label's radius, a share of the record's
SHEEN = math.radians(-150)      # the bow-tie sheen's axis, toward the lamp


def plinth(v):
    """The turntable's teak plinth: its top, lit along the front and left edges, its front
    face, a speed knob and a start button."""
    x0, x1, y0, y1 = PLINTH
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            edge = x == x0 or y == y1
            mk.put(v, x, y, M('rdb_teak', 4.8 if edge else 3.8 + 0.06 * (y - y0), 0.9))
    for y in range(y1 + 1, y1 + 1 + PLINTH_FRONT):
        for x in range(x0, x1 + 1):
            mk.put(v, x, y, M('rdb_teak', 2.2 if y > y1 + 1 else 3.2, 0.7))
    # the speed knob and the start button, front right
    mk.put(v, x1 - 2, y1 - 1, M('chrome', 6.0, 1.0))
    mk.put(v, x1 - 4, y1 - 1, M('chrome', 3.0, 0.8))


def ell(x, y, cx, cy, rx, ry):
    """Where (x, y)'s centre sits in an ellipse: (r, angle), r 1 on its edge."""
    u = (x + 0.5 - cx) / rx
    w = (y + 0.5 - cy) / ry
    return math.hypot(u, w), math.atan2(w, u)


VINYL = '#101016'
LABEL_C = ('#D8642C', '#F2E2C0')     # the label, and the wedge of it that shows it turning


def record_frame(k):
    """{(x, y): colour or material} for the platter's rim, the record and its label in frame
    k. The record is drawn in fixed colours: black vinyl with a cool sheen toward the lamp,
    and a glint that sweeps round with it once a loop."""
    cx, cy = REC
    turn = 2 * math.pi * k / FRAMES          # one turn a loop, clockwise seen from above
    out = {}
    for y in range(int(cy - RY) - 2, int(cy + RY) + 3):
        for x in range(int(cx - RX) - 2, int(cx + RX) + 3):
            r, a = ell(x, y, cx, cy, RX, RY)
            rp, _ = ell(x, y, cx, cy + 0.9, RX + 0.5, RY + 0.5)
            if r > 1.0:
                if rp <= 1.0:
                    out[(x, y)] = M('chrome', 5.0, 0.9)
                continue
            if r < 0.08:
                out[(x, y)] = '#E6E6EE'
                continue
            if r < LABEL:
                rel = (a - turn) % (2 * math.pi)
                c = LABEL_C[1] if rel < math.pi / 2 else LABEL_C[0]
                out[(x, y)] = mix(c, '#000000', 0.25 * max(0.0, math.cos(a + 2.4)))
                continue
            sheen = max(0.0, math.cos(2 * (a - SHEEN))) ** 6 * smoothstep((r - LABEL) / 0.25)
            ga = (a - (turn + 2.6)) % (2 * math.pi)
            ga = min(ga, 2 * math.pi - ga)
            glint = math.exp(-(ga * r * 8.5 / 1.5) ** 2) * math.exp(-((r - 0.68) / 0.12) ** 2)
            c = mix(VINYL, '#545470', 0.75 * sheen)
            if r > 0.94:
                c = mix(c, '#3A3A4C', 0.6)
            elif abs(r - 0.55) < 0.035 or abs(r - 0.8) < 0.035:
                c = mix(c, '#000000', 0.35)
            out[(x, y)] = mix(c, '#F4F0FF', min(1.0, 1.1 * glint))
    return out


# the tone arm: its pivot at the plinth's back right, the arm resting on the record
PIVOT = (47, 34)
STYLUS = (41, 42)


def tonearm():
    """{(x, y): material} of the tone arm, its base, counterweight and rest."""
    out = {}
    px, py = PIVOT
    sx, sy = STYLUS
    for (dx, dy, s) in ((-1, 0, 3.0), (0, 0, 4.5), (1, 0, 3.0), (-1, 1, 1.6), (0, 1, 2.2), (1, 1, 1.6)):
        out[(px + dx, py + dy)] = M('chrome', s, 0.8)
    out[(px + 1, py - 1)] = M('vinyl', 3.4, 0.6)       # the counterweight
    out[(px + 2, py - 2)] = M('vinyl', 2.4, 0.6)
    pts = [(px, py - 0.4), (px - 1.2, py + 3.5), (sx + 1.2, sy - 1.6)]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        n = int(max(abs(bx - ax), abs(by - ay)) * 2) + 1
        for i in range(n + 1):
            t = i / n
            out[(int(round(ax + (bx - ax) * t)), int(round(ay + (by - ay) * t)))] = M('chrome', 6.5, 1.0)
    out[(sx + 1, sy - 1)] = M('chrome', 4.6, 0.9)      # the headshell
    out[(sx, sy - 1)] = M('chrome', 3.4, 0.8)
    out[(sx, sy)] = M('vinyl', 1.6, 0.5)
    out[(49, 41)] = M('chrome', 4.0, 0.8)              # the arm rest
    out[(49, 42)] = M('chrome', 2.0, 0.6)
    return out


# ---- the lamp

SHADE_TOP, SHADE_FOOT = 27, 36
LAMP_X = 6.5
BULB = (LAMP_X, SHADE_FOOT + 0.5)


def shade_px():
    """{(x, y): colour} of the lampshade, lit from inside: brightest low down where the bulb
    is, its top edge in shadow and its bottom rim white-hot."""
    out = {}
    for y in range(SHADE_TOP, SHADE_FOOT + 1):
        t = (y - SHADE_TOP) / (SHADE_FOOT - SHADE_TOP)
        hw = 4.0 + 2.2 * t
        for x in range(int(LAMP_X - hw) - 1, int(math.ceil(LAMP_X + hw)) + 1):
            d = (x + 0.5 - LAMP_X) / hw
            if abs(d) > 1.0:
                continue
            glow = 0.3 + 0.7 * t
            c = mix(mk.LAMP[5], mk.LAMP[1], glow * (1 - 0.3 * d * d) * (1 - 0.15 * max(0.0, d)))
            if y == SHADE_TOP:
                c = mix(c, mk.LAMP[6], 0.55)
            if y == SHADE_FOOT:
                c = mk.LAMP[0] if abs(d) < 0.8 else mk.LAMP[2]
            out[(x, y)] = c
    return out


def lamp(v):
    """A table lamp at the left of the cabinet: a fabric shade lit from inside, a brass neck
    and a round glazed base."""
    for (x, y), c in shade_px().items():
        mk.put(v, x, y, C(c))
    for y in range(SHADE_FOOT + 1, 41):
        mk.put(v, int(LAMP_X), y, M('brass', 6.0, 1.0))
    base = ["..aaa..", ".abbba.", "abBbbca", "abBbbca", "abbbbca", ".abbca.", "..aaa.."]
    leg = {'a': M('rdb_teal', 3.0, 0.7), 'b': M('rdb_teal', 4.6, 1.0), 'B': M('rdb_teal', 6.4, 1.0),
           'c': M('rdb_teal', 3.2, 0.6)}
    mk.rows(v, int(LAMP_X) - 3, 41, base, leg)
    mk.halo(v, LAMP_X, 32, 12, '#FFC878', strength=0.3)


# ---- the record sleeves, standing against the turntable

SLEEVES_AT = (51, 34)
# three sleeves in plain colours standing against the turntable's right side, the front one
# with a record half out of it: R/r red, T/t teal, Y/y mustard (lit edge, face), g the front
# sleeve's shadowed edge, K/k the record's lit rim and its black
SLEEVES = [
    ".......KKK...",
    "......KkskK..",
    "RRR..KkkskkK.",
    "rRTTTkkkkkkkk",
    "rRtTYYYYYYYYY",
    "rRtTYyyyyyyyg",
    "rRtTYyyyyyyyg",
    "rRtTYyyyyyyyg",
    "rRtTYyyyyyyyg",
    "rRtTYyyyyyyyg",
    "rRtTYyyyyyyyg",
    "rRtTYyyyyyyyg",
    "rRtTYyyyyyyyg",
    "rRtTYyyyyyyyg",
]
SLEEVE_LEGEND = {'R': M('lacquer', 5.0, 0.9), 'r': M('lacquer', 3.4, 0.8), 'T': M('rdb_teal', 5.6, 0.9),
                 't': M('rdb_teal', 4.0, 0.8), 'Y': M('brass', 7.0, 0.9), 'y': M('brass', 5.4, 0.8),
                 'g': M('brass', 3.4, 0.7), 'K': C('#8E8EAA'), 'k': C('#0C0C12'), 's': C('#3C3C50')}


def sleeves(v):
    """The sleeves and the record half out of the front one."""
    mk.rows(v, SLEEVES_AT[0], SLEEVES_AT[1], SLEEVES, SLEEVE_LEGEND)


# ---- the plant: a monstera in a terracotta pot

POT = (13, 40)       # the pot's top-left
POT_ROWS = [
    "RRRRRRRRRR",
    "rrrrrrrrrq",
    ".PPPPPPpp.",
    ".PPPPPPpp.",
    ".PPPPPppq.",
    "..PPPPpq..",
    "..PPPPpq..",
    "..pPPppq..",
]
POT_LEGEND = {'R': M('rdb_clay', 5.4, 1.0), 'r': M('rdb_clay', 2.6, 0.6), 'q': M('rdb_clay', 1.6, 0.4),
              'P': M('rdb_clay', 4.2, 0.9), 'p': M('rdb_clay', 2.8, 0.7)}
# a monstera leaf, tip up, the stem at the foot of its midrib: A the face toward the lamp,
# B and b the far half, v the midrib; the slits run in from its edges along the veins
LEAF_BIG = [
    "....AAAB.....",
    "...AAAABBB...",
    "..AAAAAvBBB..",
    ".A.AAAAvBBb.b",
    "AAA.AAAvBB.bb",
    ".AAA.AAvB.bbb",
    "AA.AAAAvBBBb.",
    "AAA.AAAvBBb.b",
    ".AAAA.AvB.bb.",
    "..AAA..v..b..",
]
LEAF_MID = [
    "...AAB...",
    "..AAAvBB.",
    ".A.AAvBb.",
    "AAA.AvB.b",
    ".AAAAvBbb",
    "AA.AAvBb.",
    ".AAA.vBb.",
    "...A.v...",
]
LEAF_STEP = {'A': 5.0, 'B': 3.9, 'b': 3.1, 'v': 2.4}
BACKLIT = {'A': '#BCDC64', 'v': '#5E7A26'}
# (sprite, left x, top y, mirrored): the leaves fan out of the pot, the big ones high
LEAVES = [(LEAF_MID, 9, 29, True), (LEAF_BIG, 13, 26, False), (LEAF_MID, 18, 33, False)]


def plant(v):
    """A monstera in a tapered terracotta pot beside the lamp: three split leaves on long
    stems fanning out of it, lit on the side toward the lamp, the one in front of the shade
    glowing through."""
    px, py = POT
    foot = (px + 4, py)
    glow = shade_px()
    for (spr, x0, y0, mirrored) in LEAVES:
        w = len(spr[0])
        stem = (x0 + w // 2, y0 + len(spr) - 1)
        n = max(1, int(math.hypot(stem[0] - foot[0], stem[1] - foot[1])))
        for i in range(n + 1):
            t = i / n
            mk.put(v, int(round(foot[0] + (stem[0] - foot[0]) * t)), int(round(foot[1] + (stem[1] - foot[1]) * t)),
                   M('rdb_leaf', 2.6, 0.7))
    for depth, (spr, x0, y0, mirrored) in enumerate(LEAVES):
        cells = {}
        for j, row in enumerate(spr):
            row = row[::-1] if mirrored else row
            for i, ch in enumerate(row):
                if ch in LEAF_STEP:
                    cells[(x0 + i, y0 + j)] = {'A': 'b', 'b': 'A'}.get(ch, ch) if mirrored else ch
        for (x, y), ch in cells.items():
            edge = any((x + dx, y + dy) not in cells for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if (x, y) in glow:
                # in front of the lampshade the leaf glows through, its veins dark
                c = BACKLIT['v' if ch == 'v' or edge else 'A']
                mk.put(v, x, y, C(c))
                continue
            step = LEAF_STEP[ch] - 0.08 * (y - y0) - 0.5 * (len(LEAVES) - 1 - depth) - (1.0 if edge else 0.0)
            mk.put(v, x, y, M('rdb_leaf', step, 0.7))
    mk.rows(v, px, py, POT_ROWS, POT_LEGEND)


# ---- the dog, curled up asleep on its cushion

DOG = (17, 49)      # the top-left of its box
CUSHION = (32.0, 61.0, 16.0, 3.2)
LIGHT_DIR = (-0.62, -0.62, 0.48)


def cushion(v):
    """The dog's round teal cushion on the floor, its side dropping into shadow."""
    cx, cy, rx, ry = CUSHION
    for y in range(int(cy - ry) - 1, N):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            u, w = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            if u * u + w * w <= 1:
                mk.put(v, x, y, M('rdb_teal', 3.8 - 0.8 * w - 0.6 * u, 0.8))
            elif u * u + ((y + 0.5 - cy - 2) / ry) ** 2 <= 1 and y > cy:
                mk.put(v, x, y, M('rdb_teal', 1.8, 0.5))


def dog_cells(k):
    """{(x, y): material} of the dog in frame k: curled up with its head on its front paws,
    facing us, eyes shut. Its side rises and falls once a loop and its right ear twitches
    once (frames 13 and 14)."""
    b = 0.5 - 0.5 * math.cos(2 * math.pi * k / FRAMES)        # the breath: 0 out, 1 in
    tw = k in (13, 14)
    ln = math.sqrt(sum(c * c for c in LIGHT_DIR))
    L = tuple(c / ln for c in LIGHT_DIR)
    hx, hy = 8, 7
    parts = [('body', 15.0, 7.6, 11.6, 5.4 + 0.5 * b), ('haunch', 21.4, 7.6, 5.2, 4.4 + 0.3 * b),
             ('head', hx + 0.5, hy + 0.3, 5.0, 4.2)]
    cells, owner = {}, {}
    for (name, cx, cy, rx, ry) in parts:
        for y in range(-1, 14):
            for x in range(-1, 30):
                u, w = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
                d = u * u + w * w
                if d > 1 or y > 12:
                    continue
                lam = max(0.0, u * L[0] + w * L[1] + math.sqrt(1 - d) * L[2])
                cells[(x, y)] = ('rdb_fur', (3.6 + 4.0 * lam) if name == 'head' else (2.8 + 4.8 * lam))
                owner[(x, y)] = name
    for (x, y), nm in list(owner.items()):
        if nm in ('body', 'haunch'):
            for dx, dy in ((-1, 0), (1, 0), (0, -1)):
                o = owner.get((x + dx, y + dy))
                if o == 'head' or (o == 'haunch' and nm == 'body' and dx == 1):
                    r, s = cells[(x, y)]
                    cells[(x, y)] = (r, s - 1.6)
                    break
    # the tail, wrapped round the front to the paws, its tip cream
    for i in range(30):
        t = i / 29
        x = int(round(25.8 - 12.5 * t))
        y = int(round(10.2 + 1.4 * math.sin(math.pi * min(1, t * 1.3) / 2)))
        if owner.get((x, y)) == 'head':
            continue
        for dy in (0, 1):
            if y + dy <= 12:
                cells[(x, y + dy)] = ('rdb_cream', 6.8 - 1.6 * dy) if x <= 15 else ('rdb_fur', 5.0 - 1.6 * dy)
    # the ears hang either side of the face; the left one catches the lamp
    ear_l = [(-4, -2), (-5, -1), (-4, -1), (-5, 0), (-4, 0), (-5, 1), (-4, 1), (-5, 2), (-4, 2), (-4, 3)]
    ear_r = [(3, -2), (4, -1), (3, -1), (4, 0), (3, 0), (4, 1), (3, 1), (4, 2), (3, 2), (3, 3)]
    if tw:
        ear_r = [(3, -2), (4, -2), (4, -1), (5, -1), (3, -1), (4, 0), (5, 0), (3, 0), (4, 1), (3, 1), (3, 2)]
    for (dx, dy) in ear_l:
        cells[(hx + dx, hy + dy)] = ('rdb_ear', 5.0 if dy < 0 else 4.0)
    for (dx, dy) in ear_r:
        cells[(hx + dx, hy + dy)] = ('rdb_ear', 3.8 if dy < 0 else 2.8)
    # the cream blaze and muzzle, the shut eyes, the nose
    for (dx, dy, s) in ((-1, 1, 7.0), (0, 1, 7.4), (1, 1, 6.6), (-1, 2, 6.4), (0, 2, 6.6), (1, 2, 5.8),
                        (0, -1, 7.6), (0, 0, 7.2), (-2, 2, 5.6), (2, 2, 5.0)):
        cells[(hx + dx, hy + dy)] = ('rdb_cream', s)
    for (dx, dy) in ((-2, 0), (-3, 0), (2, 0), (1, 0)):
        cells[(hx + dx, hy + dy)] = ('rdb_fur', 1.0)
    cells[(hx, hy + 1)] = ('rdb_fur', 0.2)
    # the front paws, under the chin
    for (dx, dy, s) in ((-3, 4, 7.0), (-2, 4, 7.2), (-3, 5, 5.4), (-2, 5, 5.8), (1, 4, 6.4), (2, 4, 6.0),
                        (1, 5, 5.0), (2, 5, 4.6)):
        cells[(hx + dx, hy + dy)] = ('rdb_cream', s)
    ox, oy = DOG
    return {(ox + x, oy + y): M(r, s, 0.45) for (x, y), (r, s) in cells.items()}


# ---- rain running down the glass

def rain_frames(glass, count, seed=3, span=50, trail=5, stall=0.3):
    """Drops running down the pane: each on its own column, wavering a pixel as it goes,
    stopping now and then and starting again, a lap of `span` rows a loop, so every pixel
    sees a drop pass at most once a loop. A drop is a bright bead with a fading streak
    above it. Returns n frames of {(x, y): alpha}."""
    rnd = random.Random(seed)
    cols = sorted({x for x, _ in glass})
    out = [dict() for _ in range(FRAMES)]
    tracks = []
    for x in rnd.sample(cols, len(cols)):
        if len(tracks) < count and all(abs(x - t) >= 3 for t in tracks):
            tracks.append(x)
    for x0 in tracks:
        top = min(y for (x, y) in glass if x == x0)
        moves = [0 if rnd.random() < stall else 1 for _ in range(FRAMES)]
        moves[rnd.randrange(FRAMES)] = 1
        per = span / sum(moves)
        start = rnd.randrange(span)
        wob = rnd.random() * 6.3
        run = 0.0
        for k in range(FRAMES):
            head = top - trail + (start + run) % span
            run += moves[k] * per
            for t in range(trail + 1):
                y = int(head) - t
                x = x0 + (1 if math.sin(y * 0.5 + wob) > 0.8 else 0)
                if (x, y) in glass:
                    a = 0.95 if t == 0 else 0.55 * (1 - (t - 1) / trail)
                    out[k][(x, y)] = max(out[k].get((x, y), 0), a)
    # start the loop on the rain's quietest step, so the seam is no bigger than the others
    change = []
    for k in range(FRAMES):
        a, b = out[k], out[(k + 1) % FRAMES]
        change.append(sum(abs(a.get(p, 0) - b.get(p, 0)) for p in set(a) | set(b)))
    r = (change.index(min(change)) + 1) % FRAMES
    return out[r:] + out[:r]


def beads(v, glass, count, seed=4):
    """Still drops clinging to the pane, a pixel each, none touching, each catching the light
    behind it."""
    rnd = random.Random(seed)
    pts = sorted(glass)
    placed = []
    for _ in range(count * 40):
        if len(placed) >= count:
            break
        x, y = rnd.choice(pts)
        if all(abs(x - a) > 2 or abs(y - b) > 2 for a, b in placed):
            placed.append((x, y))
            p = v.back.get(x, y)
            v.back.put(x, y, C(mix(p[1], '#DCE8FF', 0.32)))
    return placed


# ---- the picture

def paint(v):
    """The room, its light and its moving things, into v (the face or the art version)."""
    window_view(v)
    frame(v)
    cabinet(v)
    plinth(v)
    lamp(v)
    sleeves(v)
    plant(v)
    cushion(v)
    mk.light(v, BULB[0], BULB[1], 50, 4.8, tint='lamp', tint_share=0.22)
    mk.light(v, 28, 58, 20, 1.2, tint='lamp', tint_share=0.2)        # its pool on the floor
    v.tints.append((lambda x, y, k: 0.22 * smoothstep((CAB_BACK - y) / 16.0) * smoothstep((x - 10) / 30.0),
                    WINDOW_LIGHT))

    # the record and the tone arm: still where nothing changes, moving where it turns
    arm = tonearm()
    frames = []
    for k in range(FRAMES):
        rec = record_frame(k)
        rec.update(arm)
        frames.append({p: (m if isinstance(m, str) else v.colour(m, p[0], p[1], k)) for p, m in rec.items()})
    still, moving = mk.still_and_moving(frames)
    for (x, y), c in still.items():
        mk.put(v, x, y, C(c))
    v.anim('record', moving, lit=False)

    dogs = [{p: v.colour(m, p[0], p[1], k) for p, m in dog_cells(k).items()} for k in range(FRAMES)]
    dstill, dmoving = mk.still_and_moving(dogs)
    for (x, y), c in dstill.items():
        mk.put(v, x, y, C(c))
    v.anim('dog', dmoving, lit=False)

    glass = {(x, y) for x in range(N) for y in range(N)
             if v.base.get(x, y) is None and v.back.get(x, y) and y < SILL[0]
             and (v.art or not near_calm(x, y))}
    beads(v, glass, 28 if v.art else 16)
    alpha = rain_frames(glass, 20 if v.art else 24)
    rain = [{p: mix(mk.under(v, p[0], p[1], k), '#C8DCF8', a) for p, a in f.items()} for k, f in enumerate(alpha)]
    v.anim('rain', rain, lit=False)


if __name__ == '__main__':
    mk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
