"""caravan: Caravan, the seventh design of Film II: Frontier and Adventure (2027-04-07).

The picture. A desert night under a deep blue sky, seen from low among the dunes. A large
moon hangs at the upper right with a soft halo, and a scatter of stars runs across the
sky. Far off on the horizon at the left stands a walled oasis city of our own: a long
crenellated wall in moonlit stone with a gate, domes and flat-roofed houses behind it, a
tall square tower and a broad dome at its left end, and a few windows warm with lamplight;
a stand of date palms leans beside it at the oasis's edge. Below the city a far
dune sweeps up in one smooth curve from the left to a shoulder against the sky at the
right, its knife-edge crest bright and its face turned to the moon, pale silver-blue
easing softer toward its foot. In front of it the caravan walks left toward the city along
a second crest, one smooth shallow arc with a lit edge, its near side dropping into deep
blue shadow: camels in side view, dark against the pale dune, each with its hump, long
neck and head carried forward, a lead rope hanging from its muzzle; by turns a camel with
a rider sitting on the hump, in a robe of a warmer dark rimmed by the moon and a pale
headcloth, and a pack camel loaded with rolled bundles and a hanging waterskin, their
backs and loads rimmed in moonlight. In the foreground a nearer dune sweeps up to the right, its
crest bright, and the wind lifts a little sand off it. Nothing is from a film: the
caravan, its riders and the city are the genre's, drawn our own way, with no script on
any wall and no real city's skyline.

The loop, 48 frames at 200 ms (9.6 s), calm and seamless. The caravan is a band that
repeats every PERIOD (32) px and walks left that far a loop in whole-pixel steps: a pixel,
a one-frame hold, a pixel, a two-frame hold (walked()), 2 px every 3 frames, with a little of
a camel's rolling lurch in the cadence. The pack camels step a frame after the riders'
camels, so only half the caravan changes at once, and each camel rises and dips with the
crest's arc on its own steps. Each camel's legs step between two poses (a stride,
the legs passing) held three frames, the two camels of a period out of step; the riders
sway forward and back in poses held twelve frames. Every change in the band falls on a
step frame, so no pixel can go on, off and on again in under 0.6 s. The lamplit windows
breathe once a loop, each at its own time. Wisps of sand lift off the near crest and drift
left, each pixel rising and fading once (fk.veil_problems). Six stars outside the clock's
space dim and recover once a loop; the rest are still.

The face. The clock and date sit on the deep navy sky over x 12-52, y 4-24, with a few
still, faint stars. The moon sits in the right column (x 54-63); the city's tower and big
dome rise only in the left column (x 0-10); its walls, small domes and the palms top out at
row 26 or below. The caravan's riders' heads reach row 34.

The art version opens the whole sky: a bigger moon higher in the middle right with a wide
halo and a thin cloud under it, more stars, and the city taller, its tower, domes and
gatehouse rising high over the wall.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frontier_kit as fk  # noqa: E402
from frontier_kit import N, mix, noise, hexof  # noqa: E402

SLUG = 'caravan'
FRAMES = 48
SPEED = 200
META = {"title": "Caravan", "category": "creative",
        "description": "A caravan of camels and riders crosses moonlit dunes toward a walled oasis city "
                       "with lamplit windows and date palms under a large moon. #desert #film #pixelart"}

HORIZON = 33            # the far horizon, where the city stands
PERIOD = 32             # the caravan band repeats every PERIOD px and slides that far a loop

# The sky: the kit's moonlit night down to row 25 (deep enough for the text), then a pale
# moon-haze toward the horizon below the text.
STOPS = [(0, '#060A1C'), (14, '#0C1430'), (25, '#16224A'), (29, '#1E2E5A'), (HORIZON, '#3A5484')]


# ---- colours of our own

def sand(step):
    """Moonlit sand: the kit's moonlit blue with a little of the sand's warmth in it, mixed
    between the ramps' steps so a long slope eases smoothly rather than in bands."""
    lo = max(0, min(9, int(math.floor(step))))
    t = max(0.0, min(1.0, step - lo))
    def at(i):
        return mix(hexof('fr_moon', i), hexof('fr_sand', i), 0.16)
    return mix(at(lo), at(lo + 1), t)


SIL = '#0C1024'          # the caravan in silhouette
SIL_RIM = '#4A6294'      # its top edges catching the moon
LEG_FOOT = '#323C5C'
ROBE = '#3A2C44'          # a warmer dark than the camel
ROBE_RIM = '#8A82A8'
CLOTH = '#4E5C86'        # headcloth, pale cloth in the moon
CLOTH_RIM = '#AFC2E2'
PACK = '#241C2C'         # bundles: dark, a little warm
PACK_RIM = '#6E6C92'
SKIN_BAG = '#2E2228'     # the waterskin
ROPE = '#1A2038'
LAMP_DIM = '#B0642A'     # a window's lamplight at its lowest
LAMP_HI = '#FFD27A'      # and its fullest
PALM = '#0E1426'
PALM_RIM = '#3C5684'
PALM_TRUNK = '#1A1E34'


# ---- the sky: stars and the moon

def star_list(art):
    """Stars as (x, y, brightness 0..1, twinkles). On the face those in the clock's space are
    few, faint and still; the side columns hold the twinklers."""
    rnd = random.Random(7)
    out = []
    for _ in range(85 if art else 90):
        x, y = rnd.randrange(N), rnd.randrange(0, HORIZON - 4)
        b = rnd.random() ** 2.2
        out.append([x, y, b, False])
    fixed = [(3, 3, 0.95), (61, 21, 0.8), (8, 12, 0.7), (56, 26, 0.6), (2, 23, 0.75), (60, 1, 0.7)]
    for (x, y, b) in fixed:
        out.append([x, y, b, True])
    keep = []
    seen = set()
    for (x, y, b, tw) in out:
        if (x, y) in seen or any((x + dx, y + dy) in seen for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
            continue
        if not art and 10 <= x <= 54 and y <= 27:
            # the face's calm space: only a few faint stars, away from the text's rows
            if tw or b < 0.45 or y in range(4, 25) and not (12 <= y <= 15 or y <= 2) or (x * 7 + y) % 3:
                continue
            b = min(b, 0.55)
        seen.add((x, y))
        keep.append((x, y, b, tw))
    return keep


def star_colour(sky, b):
    return mix(sky, '#F2F0E0', 0.25 + 0.7 * b)


def moon(f, art):
    """The moon: a pale disc with soft grey seas, lit full; its halo is in the sky."""
    cx, cy, r = MOON_AT[art]
    for y in range(int(cy - r - 1), int(cy + r + 2)):
        for x in range(int(cx - r - 1), int(cx + r + 2)):
            d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            if d > r + 0.35:
                continue
            u, w = (x + 0.5 - cx) / r, (y + 0.5 - cy) / r
            c = fk.MOON[0]
            limb = d / r
            if limb > 0.78:
                c = fk.MOON[1]
            # seas: two soft grey patches
            a, b = u + w, u - w            # one long sea lying aslant, one small round one
            sea = (math.exp(-((a + 0.35) ** 2 / 0.08 + (b + 0.05) ** 2 / 0.35)) +
                   0.9 * math.exp(-((u - 0.35) ** 2 + (w - 0.3) ** 2) / 0.04))
            if sea > 0.5:
                c = mix(fk.MOON[1], fk.MOON[2], 0.7)
            elif sea > 0.3:
                c = fk.MOON[1]
            if d > r - 0.35:
                c = mix(c, fk.sky_colour(STOPS, y), 0.45)
            f[(x, y)] = c


MOON_AT = {False: (58.5, 10.5, 4.7), True: (47.5, 13.0, 8.2)}


def sky_with_halo(x, y, art):
    """The sky's colour at (x, y) with the moon's halo."""
    c = fk.sky_colour(STOPS, y)
    cx, cy, r = MOON_AT[art]
    d = math.hypot(x + 0.5 - cx, (y + 0.5 - cy) * 1.1)
    reach = r * (2.6 if art else 2.0)
    if d < reach and d > r:
        t = 1 - (d - r) / (reach - r)
        c = mix(c, '#7A92C4', 0.42 * t ** 2.0)
    return c


def cloud(f):
    """Art only: a thin wisp of cloud under the moon, lit on its upper edge."""
    for (x0, y0, ln, a) in ((30, 21, 26, 0.32), (36, 23, 18, 0.22), (24, 25, 12, 0.14)):
        for i in range(ln):
            x, y = x0 + i, y0 + (1 if i < ln * 0.2 else 0)
            w = a * math.sin(math.pi * (i + 0.5) / ln) ** 0.8
            if (x, y) in f:
                f[(x, y)] = mix(f[(x, y)], '#9AB0D8', w)
                if (x, y + 1) in f and i % 3:
                    f[(x, y + 1)] = mix(f[(x, y + 1)], '#3A4A78', w * 0.8)


# ---- the dunes: two sweeping curves and the near dune, each with a knife-edge crest

def far_crest(x):
    """The far dune's crest, behind the caravan: low and level under the city at the left,
    sweeping up in one smooth curve to a shoulder against the sky at the right."""
    return 38.0 - 6.2 * fk.smoothstep((x - 12) / 50)


def road(x):
    """The caravan's crest: one smooth, shallow arc, highest a little right of the middle."""
    return 50.4 + 3.2 * ((x - 38) / 38) ** 2


def far_band(f):
    """The farthest desert under the city: a low hazy band between the horizon and the far
    dune's crest."""
    for x in range(N):
        for y in range(HORIZON, int(math.ceil(far_crest(x))) + 1):
            d = y - HORIZON
            c = sand(3.4 + 0.3 * d + (0.9 if d == 0 else 0))
            f[(x, y)] = mix(c, fk.sky_colour(STOPS, HORIZON), 0.45 - 0.06 * d)


def dunes(f):
    """The far dune's face, turned to the moon: pale silver-blue, brightest along its knife-
    edge crest and easing smoothly darker toward its foot, with two faint ripple lines. The
    caravan walks across it, dark on light."""
    far_band(f)
    for x in range(N):
        top = far_crest(x)
        for y in range(int(math.floor(top)), N):
            d = y + 1 - top
            if d <= 0:
                continue
            if d < 1.0:
                f[(x, y)] = mix(f[(x, y)], sand(9.0), d)
                continue
            # brightest at the crest, easing down to a softer silver at the caravan's feet
            s = 8.0 - 3.1 * fk.smoothstep((d - 1) / max(4.0, road(x) - top - 1))
            for (rd, w) in ((5.5, 0.35), (10.5, 0.3)):          # ripple lines along the face
                ry = top + rd + 0.6 * math.sin(x / 7.0 + rd)
                if abs(y + 0.5 - ry) < 0.5 and (x // 9 + int(rd)) % 3:
                    s -= w * 1.6
            f[(x, y)] = sand(s)


def fore_crest(x):
    """The foreground dune's crest: low at the left, sweeping up to the right."""
    if x < 18:
        return 99
    t = (63 - x) / 45
    return 56.6 + 8.0 * t ** 1.6


def foreground(f):
    """The caravan's crest, a knife edge catching the moon, its near side dropping into deep
    shadow; and the nearer dune sweeping up at the lower right, its crest bright and its
    lit slope easing darker in a gentle gradient."""
    for x in range(N):
        top = road(x)
        for y in range(int(math.floor(top)), N):
            d = y + 1 - top
            if d <= 0:
                continue
            if d < 1.0:
                f[(x, y)] = mix(f[(x, y)], sand(8.4), d)
            elif d < 2.0:
                f[(x, y)] = sand(6.6)                                # the knife edge
            else:
                s = 1.2 + 0.9 * fk.smoothstep((d - 2) / 10)
                ry = top + 6.5 + 0.7 * math.sin(x / 8.0)
                if abs(y + 0.5 - ry) < 0.5 and x % 11 < 7:
                    s += 0.5                                          # one soft ripple
                f[(x, y)] = sand(s)
    for x in range(N):
        top = fore_crest(x)
        for y in range(int(math.floor(top)), N):
            d = y + 1 - top
            if d <= 0:
                continue
            if d < 1.0:
                f[(x, y)] = mix(f[(x, y)], sand(9.0), d)
                continue
            s = 8.2 - 2.6 * fk.smoothstep((d - 1) / 9) - 0.8 * fk.smoothstep((40 - x) / 22)
            f[(x, y)] = sand(s)


# ---- the city

def stone(s, lit=False):
    """The city's stone far off at night: blue-grey in the moon's shadow; where it faces the
    moon (right faces, roof edges, the right of a dome) a paler stone with a little of the
    adobe's warmth; all of it paled a little toward the horizon's haze."""
    c = mix(hexof('fr_stone', s), hexof('fr_moon', s), 0.5)
    if lit:
        c = mix(c, hexof('fr_adobe', s), 0.25)
    return fk.aerial(c, STOPS, HORIZON, 0.22)


def block(f, x0, x1, y0, y1, s=1.8, lit_s=4.4):
    """A flat-roofed house: its front in shadow, its roof's edge and its right face lit."""
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            if x == x1:
                f[(x, y)] = stone(lit_s, True)
            elif y == y0:
                f[(x, y)] = stone(lit_s - 0.6, True)
            else:
                f[(x, y)] = stone(s)


def dome(f, cx, base, r, drum=0, finial=True):
    """A dome on a short drum: shadowed on its left, lit on its right where it faces the
    moon, its crown catching the light. base: the row under the dome's rim."""
    for y in range(base, base + drum):
        for x in range(int(math.floor(cx - r + 0.5)), int(math.ceil(cx + r - 0.5))):
            u = (x + 0.5 - cx) / r
            f[(x, y)] = stone(4.6, True) if u > 0.5 else stone(1.4 if y == base else 2.2)
    for y in range(int(math.floor(base - r)), base):
        for x in range(int(math.floor(cx - r)), int(math.ceil(cx + r)) + 1):
            dx, dy = x + 0.5 - cx, (y + 0.5 - base) / 0.92
            if dx * dx + dy * dy <= r * r:
                u = dx / r
                lit = u + 0.3 * (-dy / r) > 0.0
                edge = (x - 1 + 0.5 - cx) ** 2 + dy * dy > r * r or (x + 0.5 - cx) ** 2 + ((y - 0.5 - base) / 0.92) ** 2 > r * r
                f[(x, y)] = stone(5.6 if lit else (3.6 if edge else 2.6), lit)
    if finial:
        f[(int(math.floor(cx)), int(math.floor(base - r)) - 1)] = stone(4.6, True)


def city(f, art):
    """The walled oasis city on the horizon at the left, far off: a long wall with a coping
    and merlons along its top, a gatehouse with lamplight in its arch and a corner bastion,
    flat-roofed houses and domes behind, and at its left end a tall square tower and a broad
    dome. Everything over x 11 stays at row 26 or below on the face. Returns its lamplit
    windows as [(x, y, phase)]."""
    wt = HORIZON - 4 - (2 if art else 0)       # the wall walk's row
    up = 5 if art else 0                        # the art city's houses stand taller
    x1 = 31
    windows = []
    # houses behind the wall, stepping up and down
    for (a, b, top) in ((11, 14, 27), (15, 17, 26), (23, 25, 27), (26, 28, 26)):
        block(f, a, b, top - up + (1 if art and a == 23 else 0), wt - 1)
    if art:
        block(f, 13, 16, 21, wt - 1)
        dome(f, 15.0, 21, 2.2, drum=0)
    # domes
    dome(f, 20.5, 28 - up, 2.3 if not art else 3.4, drum=0 if not art else 1)
    if art:
        dome(f, 27.0, 21, 2.0, drum=1)
    # the wall: a coping lit along its top, merlons above it, its face in shadow
    for x in range(0, x1 + 1):
        for y in range(wt, HORIZON + 1):
            s = 2.6 - 0.2 * (y - wt) + 0.35 * (noise(x // 3, y // 2, 5) - 0.5)
            f[(x, y)] = stone(s)
        f[(x, wt)] = stone(4.6, True)
        if x % 3 != 2:
            f[(x, wt - 1)] = stone(4.0, True) if x % 3 == 1 else stone(2.6)
    # the gatehouse over the gate, a little taller than the wall
    gx = 21
    gt = wt - 2 - (3 if art else 0)
    for x in range(gx - 2, gx + 3):
        for y in range(gt, wt):
            f[(x, y)] = stone(4.8, True) if x == gx + 2 else stone(2.4 + (2.0 if y == gt else 0), y == gt)
        if x in (gx - 2, gx, gx + 2):
            f[(x, gt - 1)] = stone(4.6, True) if x > gx else stone(2.8)
    for y in range(HORIZON - 3, HORIZON + 1):          # the arch, lamplight deep inside
        for x in range(gx - 1, gx + 2):
            if y == HORIZON - 3 and x != gx:
                continue
            f[(x, y)] = '#140F1C'
    windows.append((gx, HORIZON - 1, 0.1))
    # the corner bastion at the right, its right face lit
    for x in range(x1 - 2, x1 + 2):
        for y in range(wt - 2, HORIZON + 1):
            f[(x, y)] = stone(5.4, True) if x >= x1 else stone(2.6 + (2.0 if y == wt - 2 else 0), y == wt - 2)
        if x in (x1 - 2, x1, x1 + 1):
            f[(x, wt - 3)] = stone(5.2, True) if x >= x1 else stone(3.0)
    # the tall square tower at the left end, in the side column, its right face lit
    tx0, tx1 = 7, 10
    ttop = 14 if not art else 6
    for x in range(tx0, tx1 + 1):
        for y in range(ttop, wt):
            f[(x, y)] = stone(5.2, True) if x == tx1 else stone(2.0 + 0.3 * (x - tx0))
    for x in range(tx0 - 1, tx1 + 2):
        f[(x, ttop)] = stone(5.4, True) if x >= tx1 else stone(3.6)
        if (x - tx0 + 1) % 2 == 0:
            f[(x, ttop - 1)] = stone(5.4, True) if x >= tx1 else stone(3.0)
    windows.append((tx0 + 1, ttop + 3, 0.45))
    if art:
        windows.append((tx0 + 1, ttop + 9, 0.8))
    # the broad dome beside it, on a drum
    dome(f, 3.0, wt - 3 - (4 if art else 0), 3.0 if not art else 3.6, drum=3 + (3 if art else 0))
    # lamplit windows in the houses (on the face, clear of the clock's space)
    windows += [(13, wt + 2, 0.25), (26, wt + 2, 0.6), (16, wt + 3, 0.9), (3, wt - 2, 0.75)]
    if art:
        windows += [(24, 24, 0.7), (16, 25, 0.35), (12, 24, 0.55)]
    return windows


# A date palm's crown, around the trunk's top (T): fronds arching out and drooping at their
# tips; f a frond, its top edges lit by the moon where open above.
CROWN_S = ["..f.f..",
           ".ffTff.",
           "f..T..f"]
CROWN_L = ["...ff.ff...",
           ".ffffTffff.",
           "ff..fTf..ff",
           "f..f.T.f..f"]


def palm(f, bx, by, h, lean, crown):
    """A date palm: a slim ringed trunk curving up from (bx, by), `h` tall, and its crown."""
    top = (bx, by)
    for i in range(h):
        x = int(round(bx + lean * (i / max(1, h - 1)) ** 2))
        f[(x, by - i)] = PALM if i % 2 else PALM_TRUNK
        top = (x, by - i)
    tx, ty = top
    cy = max(j for j, row in enumerate(crown) if 'T' in row)
    cx = crown[cy].index('T')
    pts = {(tx + i - cx, ty + j - cy) for j, row in enumerate(crown) for i, ch in enumerate(row) if ch in 'fT'}
    for q in pts:
        f[q] = PALM_RIM if (q[0], q[1] - 1) not in pts and q[0] >= tx else PALM


def palms(f, art):
    """Date palms beside the city at the oasis's edge."""
    if art:
        for (bx, by, h, lean) in ((35, HORIZON, 11, 1), (41, HORIZON + 1, 8, -1), (46, HORIZON, 6, 1)):
            palm(f, bx, by, h, lean, CROWN_L)
    else:
        for (bx, by, h, lean) in ((35, HORIZON, 6, 1), (40, HORIZON + 1, 5, -1), (45, HORIZON, 4, 1)):
            palm(f, bx, by, h, lean, CROWN_S)


# ---- the caravan

def parse(rows):
    return {(i, j): ch for j, row in enumerate(rows) for i, ch in enumerate(row) if ch not in '. '}


# A dromedary in side view facing left, without legs: H head, N neck, B body, T tail. The
# head is carried forward and a little low, the neck dipping from it to the chest; the hump
# rises from a level back.
CAMEL = parse([
    "........BB...",
    ".HH....BBBB..",
    "HHHH..BBBBBB.",
    "..NN.BBBBBBBB",
    "...NNBBBBBBBT",
    "....NBBBBBBBT",
    ".....BBBBBBBT",
])
BODY_BOTTOM = 6
LEG_ROWS = 6
# legs (top column, foot column) in two poses: a stride, and the legs passing. The near and
# far legs of a pair stay two columns apart or together, so no pixel sees a leg, sky, leg in
# under half a second as the band slides.
LEGS = [[(5, 3), (6, 6), (10, 9), (11, 12)], [(5, 4), (6, 5), (10, 10), (11, 11)]]
LEG_HOLD = 3

# A rider on the hump in three poses (upright, leaning forward, leaning back): w headcloth,
# W its trailing end, r robe. Its bottom row sits on the hump's top.
RIDER = [parse([".ww.",
                ".wwW",
                ".rr.",
                "rrrr"]),
         parse(["ww..",
                "wwW.",
                "rrr.",
                "rrrr"]),
         parse(["..ww",
                "..wwW",
                ".rrr",
                "rrrr"])]
RIDER_AT = (6, -3)          # its top-left relative to the camel's top-left
# A pack camel's load, slung low and wide over the hump: p a rolled carpet on top, P the
# bundles, S a waterskin hanging on the flank.
PACKS = parse(["..ppppp.",
               ".PPPPPPP",
               "PPPPPPPPP",
               "PS.....P",
               ".S......",
               ])
PACKS_AT = (4, -1)
SWAY = [0, 1, 0, 2]
SWAY_HOLD = 12

# The band: (kind, x in the band, leg phase in frames, sway offset in frames)
# (kind, x in the band, leg phase, sway offset, step lag in frames): each camel's leg poses
# and sway switch only on its own step frames
MEMBERS = [('rider', 0, 0, 2, 0), ('pack', 16, 2, 0, 1)]
CAMEL_W = 13


def camel_pixels(x0, kind, leg_pose, sway, foot):
    """One camel's pixels {(x, y): kind}, its feet on row foot."""
    top = foot - LEG_ROWS - BODY_BOTTOM
    out = {}
    for (i, j), ch in CAMEL.items():
        out[(x0 + i, top + j)] = 'B' if ch in 'HNBT' else ch
    for (a, b) in LEGS[leg_pose]:
        for (x, y) in fk.line(a, BODY_BOTTOM + 1, b, BODY_BOTTOM + LEG_ROWS):
            out[(x0 + x, top + y)] = 'L'
    if kind == 'rider':
        rx, ry = RIDER_AT
        for (i, j), ch in RIDER[sway].items():
            out[(x0 + rx + i, top + ry + j)] = ch
    else:
        px, py = PACKS_AT
        for (i, j), ch in PACKS.items():
            out[(x0 + px + i, top + py + j)] = ch
    return out


def draw_camel(f, px, foot):
    """Lay one camel: silhouette, with the top edges of its back and load catching the moon,
    and its rider in a robe of a warmer dark, rimmed on the moon's side."""
    for (x, y), ch in px.items():
        if not (0 <= x < N and 0 <= y < N):
            continue
        open_above = (x, y - 1) not in px
        open_right = (x + 1, y) not in px or px.get((x + 1, y)) not in 'rwW'
        if ch == 'L':
            # legs ease a little lighter toward the feet, as the far dune does toward its foot
            c = mix(SIL, LEG_FOOT, max(0, y - (foot - LEG_ROWS)) / LEG_ROWS)
        elif ch == 'B':
            c = SIL_RIM if open_above and y < foot - LEG_ROWS - 3 else SIL
        elif ch == 'r':
            c = ROBE_RIM if open_above or open_right else ROBE
        elif ch in 'wW':
            c = CLOTH_RIM if open_above or ch == 'W' else CLOTH
        elif ch == 'P':
            c = PACK_RIM if open_above else PACK
        elif ch == 'p':
            c = mix(PACK_RIM, '#A8A0B8', 0.3) if open_above else '#3A2E44'
        elif ch == 'S':
            c = SKIN_BAG
        else:
            c = SIL
        f[(x, y)] = c


def lead_rope(f, x0, foot):
    """The lead rope hanging from a camel's muzzle toward the camel ahead. It is drawn inside
    the camel's own span, so it moves only when that camel steps and the camels keep two
    clear columns between them."""
    top = foot - LEG_ROWS - BODY_BOTTOM
    for i, dy in ((0, 3), (1, 4)):
        q = (x0 + i, top + dy)
        if 0 <= q[0] < N:
            f[q] = ROPE


def band(f, k, n):
    """The caravan at frame k, tiled across the panel. Each camel stands on the crest where
    it is; the camel with the rider steps on the frames walked(k) steps on, the pack camel
    one frame later, so only half the caravan changes in any one step."""
    for (kind, bx, ph, sw, lag) in MEMBERS:
        shift = walked(k - lag)
        leg_pose = ((k + ph) // LEG_HOLD) % 2
        sway = SWAY[((k + sw) // SWAY_HOLD) % len(SWAY)] if kind == 'rider' else 0
        for rep in range(-2, N // PERIOD + 3):
            x0 = bx + shift + rep * PERIOD
            if -CAMEL_W - 4 < x0 < N + 3:
                foot = int(math.ceil(road(x0 + 7.5))) - 1
                lead_rope(f, x0, foot)
                draw_camel(f, camel_pixels(x0, kind, leg_pose, sway, foot), foot)


def walked(k):
    """How far a camel has walked by frame k, in whole pixels (negative: to the left). It
    steps a pixel, holds one frame, steps, holds two: 2 px every 3 frames, PERIOD px a loop,
    with a little of a camel's rolling lurch in the cadence. Every change to a camel (a
    step, a rise or dip along the crest, a leg pose, a rider's sway) falls on one of its
    step frames, never closer than 1 and 2 frames apart by turns, so no pixel can go on,
    off and on again in under 0.6 s, whatever the sprites hold."""
    return -(2 * (k // 3) + (1 if k % 3 else 0))


def caravan_frame(f, k, n):
    """The caravan at frame k laid over a copy of f."""
    out = dict(f)
    band(out, k, n)
    return out


# ---- what moves besides the caravan

def windows_at(f, windows, k, n):
    for (x, y, ph) in windows:
        t = 0.5 + 0.5 * math.cos(2 * math.pi * (k / n - ph))
        f[(x, y)] = mix(LAMP_DIM, LAMP_HI, round(t * 12) / 12)


def stars_at(f, stars, k, n, art):
    for (x, y, b, tw) in stars:
        if (x, y) in f and f[(x, y)] != sky_with_halo(x, y, art):
            continue
        sky = sky_with_halo(x, y, art)
        bb = b
        if tw:
            ph = (x * 0.137 + y * 0.071) % 1.0
            bb = b * (0.62 + 0.38 * (0.5 + 0.5 * math.cos(2 * math.pi * (k / n - ph))))
            bb = round(bb * 10) / 10
        f[(x, y)] = star_colour(sky, bb)


def spindrift(n):
    """Sand lifting off the foreground crest: thin wisps born along it at spread times,
    drifting left and a little up as they thin."""
    out = []
    xs = [28.5, 52.0, 40.0, 60.0, 34.0, 46.5]
    for j, x in enumerate(xs):
        start = j * n // len(xs)
        y = fore_crest(int(x)) - 0.6
        out.append(fk.puff(start, x, y, 18, 3.0, 0.8, vx=-0.45, vy=-0.09, grow=0.07, peak=0.55,
                           colour=sand(10)))
    return out


# ---- the versions

def compose_still(art):
    f = {}
    for y in range(N):
        for x in range(N):
            f[(x, y)] = sky_with_halo(x, y, art)
    moon(f, art)
    if art:
        cloud(f)
    dunes(f)
    windows = city(f, art)
    palms(f, art)
    foreground(f)
    return {p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N}, windows


def paint(v):
    n = v.n
    still, windows = compose_still(v.art)
    stars = star_list(v.art)
    fk.sky(v, STOPS)
    # the halo and the still stars go into the backdrop too, so the face's calm space has them
    for (x, y) in [(x, y) for y in range(N) for x in range(N)]:
        if not v.free(x, y):
            v.back.put(x, y, fk.C(sky_with_halo(x, y, v.art)))
    for (x, y, b, tw) in stars:
        if not v.free(x, y) and not tw:
            v.back.put(x, y, fk.C(star_colour(sky_with_halo(x, y, v.art), b)))

    drift = fk.veil_frames(spindrift(n), n, levels=5, keep=lambda x, y: y > road(x) + 2)
    bad = fk.veil_problems(drift, n)
    if bad:
        raise ValueError(f"{'art' if v.art else 'face'}: the sand breaks the veil rule: {bad[:4]}")

    frames = []
    for k in range(n):
        f = dict(still)
        stars_at(f, stars, k, n, v.art)
        windows_at(f, windows, k, n)
        f = caravan_frame(f, k, n)
        f = fk.lay_veil(f, drift[k])
        frames.append({p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N})
    fk.press(v, frames, 'caravan', role='anim')


if __name__ == '__main__':
    _, problems, code = fk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, background={"gradient": [STOPS[0][1], STOPS[2][1]]})
    fk.review(SLUG, face_keys=(0, 12, 24, 36), art_keys=(0, 12, 24, 36))
    fk.crop_view(SLUG, (0, 30, 63, 63), range(0, 12), 'face', scale=6, name='crop-caravan.png')
    fk.crop_view(SLUG, (0, 4, 44, 40), (0, 24), 'art', scale=8, name='crop-city.png')
    fk.finish(problems, code)
