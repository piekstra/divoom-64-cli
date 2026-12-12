"""spring-lambs: Spring Lambs, the fourth design of Spring Arrives (2027-03-18).

The picture. A green field on a fresh spring morning, crossed by a dry-stone wall of grey
stones of every size, flecked with lichen and capped with a row of upright coping stones.
Clumps of daffodils, yellow and gold, grow along the foot of the wall. Beyond it lie a
paler field, a hawthorn hedge just flecked with white, rolling hazy hills and a small
whitewashed farmhouse with a slate roof. Overhead the soft blue morning sky, with a few
soft white clouds.

In the field a ewe grazes, her woolly fleece shaded in soft cream, her black face down in
the grass. Her lamb, small and white with a black face and legs, stands at her flank with
its head tucked under her, its tail wagging. A second lamb springs straight up in the
middle of the field, all four stiff legs off the ground and its ears flying up, the joyful
spring jump. A third lamb has climbed onto the wall at the right and stands on its top,
looking out over the field as if it owns it.

The loop, 20 frames at 150 ms (3 s), calm and seamless. The bouncing lamb rests, then
rises (held two frames), hangs at the top of its jump with its ears up (held three
frames), comes down (held two frames) and lands: one bounce a loop, each body pixel left
once. Its shadow on the grass fades softly as it rises and darkens as it lands. The ewe
lifts her head slowly to watch the jump, then dips it to graze again. The nuzzling lamb
wags its tail twice. The daffodil heads nod a pixel in the breeze, each clump on its own
time. The clouds drift a pixel or so at sub-pixel places. Nothing else moves.

The face. The clock and date sit on the morning sky over x 12-52, y 4-24, with nothing
there and nothing moving beside it. Two clouds drift in the side columns; the far hills,
the farmhouse and everything else lie below row 26.

The art version raises a long hill on the left with a lone tree on it and a far wall
across its slope, the morning sun's glow at the upper right, and clouds across the sky.

Kit candidates: fleece(), a woolly body as a lumpy ellipse shaded from the upper left with
curls; wall(), a dry-stone wall of random stones with lichen and coping; clouds() with
drift() (from Kite Day).
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import spring_kit as sk  # noqa: E402
from spring_kit import N, mix, noise, hexof  # noqa: E402

SLUG = 'spring-lambs'
FRAMES = 20
SPEED = 150
META = {"title": "Spring Lambs", "category": "nature",
        "description": "Lambs play in a green field by a dry-stone wall lined with daffodils, one springing "
                       "into the air while the ewe grazes. #lambs #spring #pixelart"}

STOPS = sk.SKY_MORNING

# ---- this picture's own material: the ewe's soft cream fleece

sk.paint_kit.register_ramps({
    'sp_lambs_cream': sk.make_ramp(['#5A4C46', '#978670', '#CEBC9C', '#EEE0C2', '#FFF8E4']),
})

CLOUD = '#FFFFFF'
CLOUD_SHADE = '#DCE6F2'
FACE_BLACK = '#1C161A'       # a black face and legs
FACE_LIT = '#3C3238'         # the lit side of a black face
LEG_FAR = '#40363C'          # a far leg, a little lighter: it is in the air between
EYE = '#D8D0C8'
EAR_PINK = '#C47C80'
LICHEN = ['#B8B860', '#D0C070', '#98A458']
ROOF = '#4A4C5A'
ROOF_LT = '#6A6E80'
WALLS = '#EEEAE0'
WALLS_SH = '#BCB8B4'


def sky_at(x, y, glow_at=None):
    c = sk.sky_colour(STOPS, y)
    if glow_at:
        gx, gy, gr, gc = glow_at
        d = math.hypot(x - gx, (y - gy) * 1.4)
        if d < gr:
            c = mix(c, gc, 0.7 * (1 - d / gr) ** 1.6)
    return c


# ---- the land: hills, hedge, farmhouse, the field

def far_top(x, layer, art):
    if layer == 0:
        t = 30.5 + 1.6 * math.sin(x / 8.0 + 0.4) + 0.7 * math.sin(x / 3.3)
        if art:
            # a long hill rising on the left
            t = min(t, 16.5 + 15.0 * ((x + 4) / 40.0) ** 2 + 0.4 * math.sin(x / 2.9))
        return t
    return 34.5 + 1.2 * math.sin(x / 6.0 + 2.0) + 0.5 * math.sin(x / 2.5 + 1)


def wall_top(x):
    """The dry-stone wall's top (under its coping) at column x: lower and nearer on the
    left, a little farther on the right."""
    return 40.6 - 2.6 * x / 63.0


def wall_foot(x):
    return wall_top(x) + 7.6 - 1.6 * x / 63.0


def land(f, art, glow_at):
    """The far hills in the haze with hedgerows, the hawthorn hedge, the field behind the
    wall and the near field's grass."""
    for x in range(N):
        t0 = int(round(far_top(x, 0, art)))
        for y in range(t0, N):
            f[(x, y)] = mix(hexof('sp_leaf', 5.8 - 0.25 * (y - t0)), sky_at(x, 40, glow_at), 0.55)
        t1 = int(round(far_top(x, 1, art)))
        for y in range(t1, N):
            f[(x, y)] = mix(hexof('sp_grass', 6.4 - 0.25 * (y - t1)), sky_at(x, 44, glow_at), 0.32)
    if art:
        # a patchwork of fields on the long hill, parted by hedgerows that follow its curve
        for x in range(0, 40):
            top = far_top(x, 0, art)
            for y in range(int(round(top)), int(round(far_top(x, 1, art)))):
                d = y - top
                patch = (1 if d > 4 + 0.08 * x else 0) + (1 if x > 18 + 0.4 * d else 0)
                if patch == 1:
                    f[(x, y)] = mix(hexof('sp_grass', 6.6 - 0.15 * d), sky_at(x, 40, glow_at), 0.5)
                elif patch == 2:
                    f[(x, y)] = mix(hexof('sp_leaf', 5.4 - 0.15 * d), sky_at(x, 40, glow_at), 0.5)
            for y in (int(round(top + 4 + 0.08 * x)),):
                if y < far_top(x, 1, art) - 1 and noise(x // 2, 5, 41) > 0.15:
                    f[(x, y)] = mix(hexof('sp_leaf', 3.0), sky_at(x, 40, glow_at), 0.42)
    # hedgerows along the far fields' folds
    for x in range(N):
        t0 = int(round(far_top(x, 0, art)))
        hy = t0 + 2
        if hy < int(round(far_top(x, 1, art))) and noise(x // 2, 3, 31) > 0.3:
            f[(x, hy)] = mix(hexof('sp_leaf', 3.4), sky_at(x, 40, glow_at), 0.45)
    # the hawthorn hedge behind the wall: a dark green band with a few white flecks
    for x in range(N):
        base = far_top(x, 1, art) + 2.2
        top = base - 1.0 - 1.0 * noise(x // 2, 7, 33) - 0.6 * noise(x, 1, 34)
        for y in range(int(round(top)), int(round(base)) + 2):
            lit = 4.4 + 1.0 * (noise(x, y, 35) - 0.5) - 0.7 * (y - top)
            f[(x, y)] = mix(hexof('sp_leaf', lit), sky_at(x, 44, glow_at), 0.2)
        if noise(x, 2, 36) > 0.8 and noise(x - 1, 2, 36) <= 0.8:
            q = (x, int(round(top)) + x % 2)
            f[q] = mix(f[q], hexof('sp_wool', 9.4), 0.45)       # a fleck of blossom
    # the field between the hedge and the wall: fresh and pale
    for x in range(N):
        y0 = int(round(far_top(x, 1, art) + 3.2))
        for y in range(y0, N):
            step = 7.2 + 0.25 * (y - y0) - 0.6 * (noise(x // 3, y, 37) - 0.5)
            f[(x, y)] = mix(hexof('sp_grass', step), sky_at(x, 44, glow_at), 0.12)
    # the near field, below the wall: lit from the upper left, deeper toward us
    for x in range(N):
        y0 = int(math.floor(wall_foot(x)))
        for y in range(y0, N):
            d = y - y0
            step = 7.0 - 0.09 * d - 0.008 * x + 0.8 * (noise(x // 2 + (y % 3), y, 7) - 0.5)
            f[(x, y)] = hexof('sp_grass', step)
    # grass strokes, a few lit, a few in shade, leaning a little with the breeze
    rnd = random.Random(12)
    for _ in range(54):
        x = rnd.randint(0, N - 2)
        y = rnd.randint(int(wall_foot(x)) + 5, N - 1)
        lit = rnd.random() < 0.55
        f[(x, y)] = hexof('sp_grass', 8.6 if lit else 4.4)
        if rnd.random() < 0.6 and y - 1 > wall_foot(x + 1) + 4:
            f[(x + 1, y - 1)] = hexof('sp_grass', 8.0 if lit else 4.8)
    # daisies scattered in the grass
    for _ in range(16):
        x = rnd.randint(1, N - 2)
        y = rnd.randint(int(wall_foot(x)) + 7, N - 1)
        f[(x, y)] = hexof('sp_wool', 10.0)


def farmhouse(f, x0, y0, glow_at):
    """A small whitewashed farmhouse far off: slate roof, a chimney, two dark windows, a
    door, and a lean-to barn beside it. (x0, y0) is its roof's top-left."""
    rows = ["...c........",
            "..RRRRRRR...",
            ".RRrrrrrrR..",
            "RrrrrrrrrrRb",
            ".WwWWwWWsBBb",
            ".WwWWdWWsBBB",
            ".WWWWdWWsBBB"]
    legend = {'c': ROOF, 'R': ROOF_LT, 'r': ROOF, 'W': WALLS, 's': WALLS_SH, 'w': '#4A4A58', 'd': '#5A3A30',
              'B': hexof('sp_stone', 6.0), 'b': hexof('sp_stone', 4.2)}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in legend:
                f[(x0 + i, y0 + j)] = mix(legend[ch], sky_at(x0, 34, glow_at), 0.22)
    # a round tree behind the barn's end
    for (dx, dy, s) in ((13, 2, 4.6), (12, 3, 4.0), (13, 3, 3.6), (14, 3, 3.2), (13, 4, 3.0), (14, 4, 2.6),
                        (12, 4, 3.4), (13, 5, 2.2)):
        f[(x0 + dx, y0 + dy)] = mix(hexof('sp_leaf', s), sky_at(x0, 34, glow_at), 0.3)


def lone_tree(f, x, y, glow_at):
    """The art version's lone tree on the long hill: a short trunk under a round crown just
    coming into leaf."""
    for j in range(3):
        f[(x, y - j)] = mix(hexof('sp_bark', 3.4), sky_at(x, 20, glow_at), 0.3)
    for dy in range(-7, -1):
        for dx in range(-4, 5):
            d = (dx / 4.2) ** 2 + ((dy + 4.5) / 3.0) ** 2
            if d < 1.0 - 0.25 * noise(x + dx, y + dy, 51):
                lit = 5.4 - 1.6 * (dx + dy + 4.5) / 4 + 0.6 * (noise(x + dx, y + dy, 52) - 0.5)
                f[(x + dx, y + dy)] = mix(hexof('sp_leaf', lit), sky_at(x, 20, glow_at), 0.35)


# ---- the dry-stone wall

def wall(f, perch=(52, 62)):
    """The dry-stone wall across the field: courses of grey stones of varied sizes, each lit
    on its top edge, shaded on its underside and its right, set off from its neighbours by
    a dark joint with rounded corners; a few stones warmer, some flecked with lichen; and a
    row of upright coping stones along its top, a level run of them under the lamb that
    stands on it (perch: x0, x1). Returns {x: the coping's top row} for the perch."""
    rnd = random.Random(23)
    owner = {}
    stones = []
    # courses of stones two (now and then three) rows high, laid from the foot up
    y = max(int(math.ceil(wall_foot(x))) for x in range(N))
    rows = []
    while y > min(int(math.floor(wall_top(x))) for x in range(N)) - 1:
        h = 3 if rnd.random() < 0.2 else 2
        rows.append((y - h + 1, y))
        y -= h
    for (ya, yb) in rows:
        x = -rnd.randint(0, 4)
        while x < N:
            w = rnd.choice((3, 4, 4, 5, 5, 6, 7)) + (yb - ya - 1)
            sid = len(stones)
            stones.append(dict(x0=x, x1=x + w - 2, y0=ya, y1=yb,
                               tone=6.4 + 2.0 * (rnd.random() - 0.5),
                               lichen=rnd.random() < 0.35, warm=rnd.random() < 0.3))
            for xx in range(x, x + w):
                for yy in range(ya, yb + 1):
                    owner[(xx, yy)] = sid
            x += w
    for (x, y), sid in owner.items():
        if not (0 <= x < N) or y < wall_top(x) - 0.5 or y > wall_foot(x) - 0.5:
            continue
        s = stones[sid]
        corner = (x in (s['x0'], s['x1'])) + (y in (s['y0'], s['y1']))
        if x > s['x1']:
            step = 2.2                                     # the joint between stones
        elif corner == 2:
            step = 3.4                                     # a rounded corner
        else:
            step = s['tone']
            if y == s['y0']:
                step += 1.5                                # its lit top edge
            elif y == s['y1']:
                step -= 1.0                                # its underside
            if x == s['x1']:
                step -= 0.8                                # its right side, away from the light
        step -= 0.8 * (y - wall_top(x)) / 6.0              # the foot is a little in shade
        c = hexof('sp_stone', step)
        if s['warm']:
            c = mix(c, '#B49478', 0.14)
        if s['lichen'] and step > 5.0 and x > s['x0'] and noise(x, y, 26 + sid % 3) > 0.6:
            c = mix(c, LICHEN[sid % 3], 0.7)
        f[(x, y)] = c
    # the coping: upright stones along the top, of uneven heights, with gaps between
    perch_top = {}
    x = 0
    while x < N:
        on = perch[0] <= x <= perch[1]
        w = 1 if on else rnd.choice((1, 2, 2))
        h = 2 if on else rnd.choice((1, 2, 2, 2))
        top = int(math.floor(wall_top(x) + 0.5))
        for i in range(w):
            if x + i >= N:
                continue
            for j in range(1, h + 1):
                if on:
                    lit = (7.8, 6.6, 5.4)[(x + i) % 3] + (0.6 if j == h else -0.4)
                else:
                    lit = 7.4 + (1.0 if i == 0 else -0.6) + (0.8 if j == h else 0)
                f[(x + i, top - j)] = hexof('sp_stone', lit)
            if perch[0] <= x + i <= perch[1]:
                perch_top[x + i] = top - h
        x += w
        if not on and rnd.random() < 0.55:
            x += 1                                         # a gap between coping stones
    # the wall's shadow on the near grass, along its foot
    for x in range(N):
        y = int(math.ceil(wall_foot(x) - 0.5))
        if (x, y) in f:
            f[(x, y)] = mix(f[(x, y)], hexof('sp_grass', 1.6), 0.45)
    return perch_top


# ---- daffodils

DAFF_CLUMPS = [  # (x, foot row offset below the wall's foot, heads [(dx, height)], phase)
    (1, 2, [(0, 4), (2, 5)], 0.65),
    (22, 2, [(0, 4), (2, 5), (4, 3)], 0.0),
    (28, 3, [(0, 5), (2, 3), (3, 6), (5, 4)], 0.3),
    (37, 2, [(0, 3), (2, 5)], 0.9),
    (44, 3, [(0, 4), (2, 6), (4, 4)], 0.55),
    (51, 2, [(0, 5), (2, 3), (3, 6)], 0.8),
    (57, 3, [(0, 4), (2, 6), (4, 3), (5, 5)], 0.15),
]


def daffodil_still(f, clumps):
    """The daffodils' stems and strap leaves, still: the heads are drawn per frame."""
    for (cx, off, heads, ph) in clumps:
        foot = int(math.floor(wall_foot(cx + 2))) + off
        for (dx, h) in heads:
            x = cx + dx
            for j in range(1, h - 1):
                f[(x, foot - j)] = hexof('sp_leaf', 4.0 + 0.3 * (j % 2))
        # strap leaves fanning from the foot
        for (lx, lh, s) in ((-1, 3, 5.6), (1, 4, 6.4), (3, 3, 5.0), (len(heads) + 1, 3, 6.0), (2, 2, 3.4)):
            for j in range(lh):
                xx = cx + lx + (1 if j == lh - 1 and lx > 2 else 0) - (1 if j == lh - 1 and lx < 0 else 0)
                f[(xx, foot - j)] = hexof('sp_leaf', s - 0.4 * j)
        f[(cx + 1, foot + 1)] = mix(f.get((cx + 1, foot + 1), hexof('sp_grass', 5)), hexof('sp_grass', 2.0), 0.4)


def daffodil_heads(f, clumps, k, n):
    """Each clump's heads at frame k: a pale yellow ring of petals round a deep gold
    trumpet facing the viewer's right, the head nodding a pixel with the breeze."""
    for (cx, off, heads, ph) in clumps:
        nod = sk.glide(n, 1, offset=ph)[k]
        foot = int(math.floor(wall_foot(cx + 2))) + off
        for i, (dx, h) in enumerate(heads):
            x, y = cx + dx + nod, foot - h
            # the bend at the stem's top follows the nod
            f[(x, y + 1)] = hexof('sp_leaf', 4.8)
            f[(x, y - 1)] = hexof('sp_daffodil', 9.2)        # petals, lit from above
            f[(x - 1, y)] = hexof('sp_daffodil', 8.0)
            f[(x, y)] = hexof('sp_daffodil', 6.6)            # the trumpet's mouth
            f[(x + 1, y)] = hexof('sp_daffodil', 5.0) if i % 2 else hexof('sp_daffodil', 5.6)


# ---- sheep

def fleece(f, cx, cy, rx, ry, ramp, seed, base=6.6):
    """A woolly body: an ellipse with a lumpy edge, lit from the upper left, deeper underneath,
    with small curls of shade in it."""
    out = {}
    for y in range(int(cy - ry - 2), int(cy + ry + 2)):
        for x in range(int(cx - rx - 2), int(cx + rx + 2)):
            dx, dy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            ang = math.atan2(dy, dx)
            lump = 0.10 * math.sin(ang * 7 + seed) + 0.05 * math.sin(ang * 13 + 2 * seed)
            r = math.hypot(dx, dy)
            if r > 1.0 + lump:
                continue
            step = base + 2.4 * (-0.55 * dx - 0.85 * dy) - 1.2 * max(0.0, r - 0.75)
            if noise(x, y, seed) > 0.78 and r < 0.9:
                step -= 1.3                                     # a curl's shade
            elif noise(x, y, seed + 1) > 0.84:
                step += 0.8                                     # a curl's light
            out[(x, y)] = hexof(ramp, step)
    f.update(out)
    return out


# A lamb facing right, feet on the last row. W/w/s wool lit, mid, shade; K the black face,
# k its lit side, o the eye's glint, e an ear, p the ear's pink, L a near leg, l a far leg.
LAMB_STAND = ["........e...",
              ".WWWW..kKKK.",
              "WWWWWW.KKoKK",
              "WWWWWWWWKKK.",
              "wWwWWWWwe...",
              ".swwwwws....",
              "..ss.sss....",
              "..lL..lL....",
              "..lL..lL...."]
# rising: legs stretched down, ears lifting
LAMB_RISE = ["........e...",
             ".WWWW..kKKKe",
             "WWWWWW.KKoKK",
             "WWWWWWWWKKK.",
             "wWwWWWWw....",
             ".swwwwws....",
             "..ss.sss....",
             "..lL..lL....",
             "..lL..lL....",
             "..lL..lL...."]
# the top of the jump: back arched, legs stiff and splayed, both ears flying up
LAMB_TOP = [".......e..e.",
            "..WWWW.eKKe.",
            ".WWWWWWkKKK.",
            "WWWWWWW.KoKK",
            "wWwWWWWwKKK.",
            ".swwwwws....",
            "..ss..ss....",
            ".lL....lL...",
            ".lL....lL...",
            "lL......lL.."]
# The lamb on the wall, facing left, its head lowered on a short neck toward the field as it
# watches the jump: ears out to each side, one bright eye; its four legs on the coping.
LAMB_PERCH = [".....WWWW...",
              "...wWWWWWWW.",
              "...WWWWWWWWW",
              "eKKKeWWWWWWw",
              ".KoKKwWWWwws",
              ".KKKkswwwws.",
              "..Kk..ss.ss.",
              "......lL.lL.",
              "......lL.lL."]
LAMB_LEGEND = {'W': hexof('sp_wool', 9.8), 'w': hexof('sp_wool', 8.4), 's': hexof('sp_wool', 6.6),
               'K': FACE_BLACK, 'k': FACE_LIT, 'o': EYE, 'e': FACE_BLACK, 'p': EAR_PINK,
               'L': FACE_BLACK, 'l': LEG_FAR}


def mirror(rows):
    return [r[::-1] for r in rows]


def draw(f, x0, y0, rows, legend):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in legend:
                f[(x0 + i, y0 + j)] = legend[ch]


def shadow(f, x0, x1, y, depth):
    """A soft shadow on the grass from x0 to x1 on row y (its ends lighter), `depth` 0..1."""
    for x in range(int(x0), int(x1) + 1):
        end = min(x - x0 + 1, x1 - x + 1)
        a = depth * (0.55 if end <= 1 else 0.8 if end <= 2 else 1.0)
        if (x, y) in f and a > 0:
            f[(x, y)] = mix(f[(x, y)], hexof('sp_grass', 1.4), 0.5 * a)


# The bounce, frame by frame: (pose, rows up). One bounce a loop, each pose held.
BOUNCE = (['stand'] * 10 + ['rise'] * 2 + ['top'] * 3 + ['rise'] * 2 + ['stand'] * 3)
LIFT = {'stand': 0, 'rise': 2, 'top': 5}
SHADOW = {'stand': 1.0, 'rise': 0.8, 'top': 0.6}
# The ewe's head, frame by frame: grazing, then lifting slowly to watch the jump, then back.
EWE_HEAD = (['down'] * 6 + ['mid'] * 3 + ['up'] * 6 + ['mid'] * 3 + ['down'] * 2)
# The nuzzling lamb's tail: two wags a loop, each pose held.
TAIL = (['up'] * 3 + ['down'] * 3 + ['up'] * 3 + ['down'] * 3 + ['down'] * 8)


# The ewe, facing left: her body (A brightest cream .. E deepest), her legs (L near, l far).
EWE_BODY = ["....AAAAA.AAAA...",
            "..AAAAAAAAAAAAAB.",
            ".AAAABAAAAABAAABB",
            "AAABAAAABAAAABBBC",
            "ABBBBBBBBBBBBBBCC",
            "BBCBBBBCBBBBCBCCC",
            "CBCCCBCCCCBCCCCCD",
            ".CCDCCCCDCCCDCCD.",
            "..DD.......DD....",
            "..l.L......l.L...",
            "..l.L......l.L...",
            "..l.L......l.L...",
            "..l.L......l.L..."]
# Her head on its neck in three places, each placed by (dx, dy) from the body's top-left:
# c cream wool (neck and poll), K the black face, k its lit side, o the eye, e an ear.
EWE_HEADS = {
    'down': ((-6, 4), ["....cccc",
                       "...ccccc",
                       "..cKKKKe",
                       ".KKKoKK.",
                       ".KKKKK..",
                       "KKKKk...",
                       "KKKk....",
                       ".Kk....."]),
    'mid': ((-6, 3), ["....cccc",
                      ".eKKeccc",
                      ".KKKKccc",
                      "KoKKKnc.",
                      "KKKkn...",
                      ".Kk.....",]),
    # lifted no higher than the wall's foot: level, looking across at the jump
    'up': ((-6, 1), [".eKKe.cc",
                     ".KKKKccc",
                     "KoKKKccc",
                     "KKKKnccc",
                     "KKk.nn..",]),
}
EWE_LEGEND = {'A': hexof('sp_lambs_cream', 9.2), 'B': hexof('sp_lambs_cream', 7.9),
              'C': hexof('sp_lambs_cream', 6.6), 'D': hexof('sp_lambs_cream', 5.2),
              'c': hexof('sp_lambs_cream', 8.4), 'n': hexof('sp_lambs_cream', 5.6), 'K': FACE_BLACK, 'k': FACE_LIT, 'o': EYE,
              'e': '#4A3C42', 'L': FACE_BLACK, 'l': LEG_FAR}


def ewe(f, x0, y0, head):
    """The ewe, facing left: a soft cream fleece with curls of shade in it, lit from the upper
    left, on black legs, and her black face on a woolly neck at one of three places (down in
    the grass, half up, up and watching). (x0, y0): her body's top-left; feet at y0 + 12."""
    shadow(f, x0 + 2, x0 + 17, y0 + 13, 1.0)
    (dx, dy), rows = EWE_HEADS[head]
    draw(f, x0 + dx, y0 + dy, rows, EWE_LEGEND)
    legend = dict(EWE_LEGEND)
    for j, row in enumerate(EWE_BODY):
        for i, ch in enumerate(row):
            if ch not in legend:
                continue
            c = legend[ch]
            if ch in 'ABCD' and 0 < i < 16 and 0 < j < 8:
                if noise(x0 + i, y0 + j, 17) > 0.8:
                    c = mix(c, hexof('sp_lambs_cream', 4.6), 0.35)     # a curl's shade
                elif noise(x0 + i, y0 + j, 18) > 0.86:
                    c = mix(c, hexof('sp_lambs_cream', 10.0), 0.6)     # a curl's light
            f[(x0 + i, y0 + j)] = c
    hx, hy = x0 + dx, y0 + dy
    if head == 'down':
        # tufts of grass round her muzzle
        for (gx, gy) in ((-1, 7), (1, 7), (2, 6)):
            f[(hx + gx, hy + gy)] = hexof('sp_grass', 8.2)
    else:
        # she has come up with a daffodil in her mouth
        mx, my = (hx, hy + 4) if head == 'up' else (hx + 1, hy + 5)
        f[(mx - 1, my)] = hexof('sp_leaf', 5.0)
        f[(mx - 2, my - 1)] = hexof('sp_daffodil', 9.0)
        f[(mx - 3, my)] = hexof('sp_daffodil', 7.8)
        f[(mx - 2, my)] = hexof('sp_daffodil', 6.0)


# The lamb at its mother's flank, facing left, head tipped up under her; t marks its tail's
# root (the tail is drawn per frame).
LAMB_NUZZLE = [".KK.........",
               "KKKe........",
               "KoKK.WWWW...",
               ".KkKWWWWWWW.",
               "...WWWWWWWWW",
               "...wWWWWWwWw",
               "....wwwwwws.",
               "....sss.ss..",
               "....lL..lL..",
               "....lL..lL.."]


def lamb(f, x0, feet, rows, face_left=False, shade=0.0):
    """A lamb sprite with its feet on row `feet`."""
    r = mirror(rows) if face_left else rows
    legend = dict(LAMB_LEGEND)
    if shade:
        legend.update({c: mix(legend[c], '#7A8090', shade) for c in 'Wws'})
    draw(f, x0, feet - len(r) + 1, r, legend)


# ---- clouds (Kite Day's soft drifting clouds)

CLOUDS_FACE = [
    (1.5, 9.0, [(-3, 0.4, 2.0), (0, -0.5, 2.6), (3.0, 0.3, 1.8)], 1.2, 0.0),
    (61.5, 5.0, [(-3, 0.4, 1.9), (0, -0.5, 2.5), (3.5, 0.4, 2.0)], 1.2, 0.5),
]
CLOUDS_ART = [
    (17.0, 6.0, [(-5, 0.6, 2.0), (-2, -0.6, 2.8), (1.5, -0.8, 3.0), (5, 0.3, 2.2), (7.5, 0.8, 1.4)], 1.5, 0.1),
    (44.0, 14.0, [(-4, 0.5, 2.0), (-1, -0.5, 2.6), (2.5, 0, 2.3), (5.5, 0.6, 1.5)], 1.5, 0.6),
    (60.0, 24.0, [(-3, 0.4, 1.8), (0, -0.4, 2.2), (3.0, 0.4, 1.6)], 1.2, 0.35),
]


def drift(amp, phase, k, n):
    return amp * 0.5 * (1 - math.cos(2 * math.pi * (k / n + phase)))


def clouds(f, specs, k, n, glow_at, keep):
    """Soft white clouds at sub-pixel places: round puffs, white on top, a cool shade on
    their flat base, in two levels of cover so a drift moves them smoothly."""
    for (cx, cy, puffs, amp, phase) in specs:
        ox = drift(amp, phase, k, n)
        for y in range(int(cy - 6), int(cy + 5)):
            for x in range(int(cx - 12), int(cx + 13)):
                if not (0 <= x < N and 0 <= y < N) or not keep(x, y):
                    continue
                a = 0.0
                for (dx, dy, r) in puffs:
                    d = math.hypot(x + 0.5 - (cx + dx + ox), (y + 0.5 - (cy + dy)) * 1.25)
                    a = max(a, min(1.0, max(0.0, (r - d) / 1.1 + 0.5)))
                if a <= 0.05 or y + 0.5 > cy + 2.0:
                    continue
                shade = max(0.0, min(1.0, (y + 0.5 - (cy - 2.0)) / 3.4))
                col = mix(CLOUD, CLOUD_SHADE, shade)
                a = 1.0 if a >= 0.7 else 0.5 if a >= 0.3 else 0.0
                if a:
                    f[(x, y)] = mix(sky_at(x, y, glow_at), col, a * 0.9)


# ---- the picture

EWE_AT = (10, 47)              # her body's top-left; feet at row 59
NUZZLE_AT = (18, 61)          # the nuzzling lamb's left edge and feet row (it faces left)
BOUNCE_AT = (37, 60)          # the bouncing lamb's left edge and feet row at rest
WALL_LAMB_AT = 52             # the lamb on the wall's left edge (it faces left)


def paint(v):
    n = v.n
    art = v.art
    glow_at = (52, 6, 22, '#FFF8E4') if art else None
    sk.sky(v, STOPS, glow_at=glow_at)
    behind = lambda x, y: v.back.get(x, y)[1]     # noqa: E731

    still = {}
    land(still, art, glow_at)
    if art:
        lone_tree(still, 9, int(round(far_top(9, 0, art))) + 2, glow_at)
    farmhouse(still, 25, int(round(far_top(28, 0, art))) - 3 if not art else 27, glow_at)
    wx = WALL_LAMB_AT
    perch = wall(still, (wx + 1, wx + 10))
    daffodil_still(still, DAFF_CLUMPS)
    # the lamb on the wall: feet on the coping, looking out over the field
    draw(still, wx, min(perch.values()) - len(LAMB_PERCH), LAMB_PERCH, LAMB_LEGEND)

    def cloud_keep(x, y):
        return art or not sk.near_calm(x, y)

    frames = []
    for k in range(n):
        f = {}
        clouds(f, CLOUDS_ART + CLOUDS_FACE if art else CLOUDS_FACE, k, n, glow_at, cloud_keep)
        f.update(still)
        daffodil_heads(f, DAFF_CLUMPS, k, n)
        # the ewe and her lamb at her flank
        ewe(f, EWE_AT[0], EWE_AT[1], EWE_HEAD[k])
        nx, nf = NUZZLE_AT
        shadow(f, nx + 1, nx + 11, nf + 1, 1.0)
        draw(f, nx, nf - len(LAMB_NUZZLE) + 1, LAMB_NUZZLE, LAMB_LEGEND)
        for q in (((nx + 12, nf - 7), (nx + 12, nf - 6)) if TAIL[k] == 'up' else ((nx + 12, nf - 5), (nx + 12, nf - 4))):
            f[q] = hexof('sp_wool', 7.6)
        # the bouncing lamb and its soft shadow
        pose = BOUNCE[k]
        bx, bfeet = BOUNCE_AT
        shadow(f, bx + 1, bx + 10, bfeet + 1, SHADOW[pose])
        rows = {'stand': LAMB_STAND, 'rise': LAMB_RISE, 'top': LAMB_TOP}[pose]
        lamb(f, bx, bfeet - LIFT[pose] + (len(rows) - len(LAMB_STAND)) * (pose == 'rise'), rows)
        f = {q: c for q, c in f.items() if 0 <= q[0] < N and 0 <= q[1] < N}
        frames.append(f)
    sk.press(v, frames, 'field', role='anim')


if __name__ == '__main__':
    sk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    sk.review(SLUG, face_keys=(0, 7, 11, 13), art_keys=(0, 7, 11, 13))
    sk.crop_view(SLUG, (30, 40, 54, 63), range(8, 20), 'face', scale=8, name='crop-bounce.png')
    sk.crop_view(SLUG, (0, 40, 32, 63), (0, 4, 7, 10, 16, 18), 'face', scale=8, name='crop-ewe.png')
