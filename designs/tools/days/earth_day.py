"""earth-day: Earth Day, Days to Mark (22 April).

A little storybook planet in deep indigo space, with the world standing up all round its rim in
miniature: pine woods, a mountain with two snowy peaks, a town with blue solar roofs and a wind
turbine, a blue sea with a sailing boat and a whale's tail, a sandy corner with a cactus, and
at the very top, on a small meadow of its own, one bright green seedling. The lands are
invented. A few still stars and a small pale moon keep it company.

The loop (48 frames at 200 ms, 9.6 s) is one day going round the planet. The rim stands still
(turning it would make every small tree and mast shimmer); the light goes round the globe
instead, once, slowly while it is over the top and quicker round the far side, and the bands of
cloud drift by exactly one repeat. The loop opens with the plant in blossom in full light, so a
still of its first frame shows the best picture, and the story happens once: the plant stands a
while, and as dusk crosses the town its windows warm. In the night the blossom closes to a
golden seed, which drops into the soil at the plant's foot, and the plant folds back down to a
bud. The bud waits in the morning light, then unfolds in four held steps to blossom again. The
turbine turns two thirds of a circle a loop, in four poses drawn by hand and held 1.2 s each.
(The numbers in STORY and SEED count from the bud in the morning; OPENS says where the loop starts.)

The face raises the planet from the foot of the panel as a wide horizon, its top at row 37,
with the mountain, the woods, the seedling, the town and the turbine on it and the whale, the
boat and the cactus on the curve in front; x 12-52, y 4-24 is plain space. The art version is
the whole round planet with everything on its rim but the whale, whose tail rises from the sea
in the middle.

Things on the rim are drawn as small polygons in their own coordinates, standing upright where
the ground is near the top or the foot and straight out at the sides, each pixel taking the
colour that covers most of it, so no edge is blurred. The globe's edge cuts their feet, so its
outline stays a clean circle.
Light is a level from 0 (night) to 5 (full sun) at each pixel, so a pixel darkens once and
lightens once a loop. Everything is pressed into a still scene and one moving layer; press(),
the checks and the review views are copied from glitch.py and calm() from fishing_pier.py (this
series has no kit of its own).
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'landscape'))
from night_kit import rgb, mix, contrast  # noqa: E402
from landkit import DESIGNS  # noqa: E402
from lib import render_frames  # noqa: E402
import paint_kit  # noqa: E402
from paint_kit import N, CALM, C, near_calm, finish, stops_colour  # noqa: E402

SLUG = 'earth-day'
FRAMES = 48
SPEED = 200
META = {"title": "Earth Day", "category": "nature",
        "description": "A little planet with woods, a mountain, a sea and a town with solar roofs, and a seedling "
                       "that grows as the day goes round. #earthday #planet #pixelart"}

# Clock in warm cream, date in pale apricot, on deep indigo.
TEXT = ('#FFF1D2', '#FFC88C')
MIN_TEXT_CONTRAST = 4.5

# The comfort rule: no pixel brightens and dims faster than this; no pixel goes on, off and on
# again (each change >= FLICKER_DELTA luma) in under FLICKER_SECONDS; no more than FLASH_SHARE
# of the panel jumps 20 L* in one step.
MAX_HZ = 2.0
FLICKER_DELTA = 12
FLICKER_SECONDS = 0.5
FLASH_SHARE = 0.05

# ---- layout: the globe's centre and radius

GLOBE = {False: (32.0, 77.0, 40.0), True: (32.0, 36.0, 20.2)}
SEED_X = 32


def luma(c):
    r, g, b = rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


# ---- space

SKY = [(0, '#0D0E30'), (24, '#121338'), (44, '#191A48'), (63, '#12133A')]
STARS = {False: [(3, 4, 2), (7, 17, 1), (2, 24, 1), (61, 22, 2), (21, 1, 1), (45, 2, 1), (9, 31, 2)],
         True: [(20, 4, 2), (3, 20, 1), (24, 10, 1), (43, 4, 2), (57, 3, 1), (61, 24, 1), (4, 54, 2), (13, 61, 1),
                (58, 57, 2), (50, 61, 1), (2, 39, 1)]}
MOON = {False: (58, 8, 3.4), True: (8, 8, 4.2)}


def space(pic, art):
    for y in range(N):
        for x in range(N):
            pic[(x, y)] = stops_colour(SKY, y)
    for x, y, size in STARS[art]:
        pic[(x, y)] = '#FFF3D0' if size == 2 else '#8F93C8'
        if size == 2:
            for i, j in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                pic[(x + i, y + j)] = '#3C3F7C'
    mx, my, r = MOON[art]
    for y in range(N):
        for x in range(N):
            if math.hypot(x - mx, y - my) <= r:
                pic[(x, y)] = '#F2EBD4' if math.hypot(x - mx + 1.6, y - my + 1.2) <= r - 0.3 else '#B4AFBE'
    for i, j in ((-1, -1), (1, 1), (0, 1)) if art else ((-1, 0), (1, 1)):
        pic[(int(mx) + i, int(my) + j)] = '#CFC6BC'


# ---- the light: a day going round

def sun_angle(k):
    """Where the light comes from, clockwise from the top: over the top at frame 9, slow there
    and quicker round the far side."""
    u = (k - 9) / FRAMES
    return 2 * math.pi * (u - 0.66 / (2 * math.pi) * math.sin(2 * math.pi * u))


LEVELS = (-0.68, -0.38, -0.08, 0.24, 0.66)


AIR = (0.3, 0.38, 0.48, 0.6, 0.72, 0.8)             # the glow of air round the globe, by level


def level(nx, ny, nz, k):
    a = sun_angle(k)
    s = 0.95 * (nx * math.sin(a) - ny * math.cos(a)) + 0.3 * nz
    return sum(s > t for t in LEVELS)


def lit(c, lv):
    if lv == 5:
        return '#%02X%02X%02X' % tuple(min(255, int(v * 1.1 + 5)) for v in rgb(c))
    return c if lv == 4 else mix(c, '#1C1E5C', (0.58, 0.44, 0.28, 0.12)[lv])


# ---- small things, as polygons in their own upright coordinates (u along the ground, h up)

def inside(poly, u, h):
    hit = False
    j = len(poly) - 1
    for i in range(len(poly)):
        (x0, y0), (x1, y1) = poly[i], poly[j]
        if (y0 > h) != (y1 > h) and u < (x1 - x0) * (h - y0) / (y1 - y0) + x0:
            hit = not hit
        j = i
    return hit


def rect(u0, h0, u1, h1):
    return [(u0, h0), (u1, h0), (u1, h1), (u0, h1)]


def stand(shape, deg, globe, turn=None):
    """The pixels of a shape [(polygon, colour)] standing on the globe at `deg` clockwise from
    the top: each pixel half covered or more takes the colour that covers most of it. `turn` is
    how far it leans when that is not `deg`: the even steps (0, 26.565, 45 ...) keep its edges clean."""
    cx, cy, r = globe
    a = math.radians(deg)
    fx, fy = round(cx + r * math.sin(a)), round(cy - r * math.cos(a))
    a = math.radians(deg if turn is None else turn)
    out_, along = (math.sin(a), -math.cos(a)), (math.cos(a), math.sin(a))
    px = {}
    for y in range(max(0, int(fy) - 18), min(N, int(fy) + 19)):
        for x in range(max(0, int(fx) - 18), min(N, int(fx) + 19)):
            count = {}
            for i in range(5):
                for j in range(5):
                    dx, dy = x + (i - 2) / 5 - fx, y + (j - 2) / 5 - fy
                    u, h = dx * along[0] + dy * along[1], dx * out_[0] + dy * out_[1]
                    top = None
                    for poly, c in shape:
                        if inside(poly, u, h):
                            top = c
                    if top:
                        count[top] = count.get(top, 0) + 1
            if sum(count.values()) >= 12:
                px[(x, y)] = max(count, key=count.get)
    return px


def pine(w, h, trunk=1.6):
    """A pine in two tiers, its left half in the light."""
    t = h - trunk
    out = [(rect(-0.6, -1, 0.6, trunk + 0.5), '#7A4E34')]
    for lo, hi, half in ((trunk, trunk + 0.62 * t, w / 2), (trunk + 0.36 * t, h, w / 2 * 0.74)):
        out += [([(-half, lo), (half, lo), (0, hi)], '#1F7A52'),
                ([(-half, lo), (0.1, lo), (0, hi)], '#36A860')]
    return out


# The mountain's two peaks, the far one first: (place along the ground, height, half-width at the foot)
PEAKS = {False: [(5.5, 15.5, 10.5), (13, 12, 8)], True: [(1.5, 15, 12.5), (-8, 10.5, 9)]}
SNOW_EDGE = (0.0, 1.6, 0.4, 2.0)                # how far each column of the snow hangs down


def mountain(art, globe, foot):
    """Two snowy peaks on one broad foot, which the globe's edge cuts to its curve. They stand
    upright on the face; on the whole globe they stand straight out from its left side."""
    cx, cy, r = globe
    out = {}
    for y in range(N):
        for x in range(N):
            d = math.hypot(x - cx, y - cy)
            if d <= r + 0.2 or (art and x > cx - r / 2):
                continue
            u, h = (cy - y, foot - x) if art else (x, foot - y)
            for at, top, half in PEAKS[art]:
                if h > top * (1 - abs(u - at) / half):
                    continue
                sunny = u < at + (0.9 if int(h) % 4 < 2 else -0.4)
                if h > top * 0.6 - SNOW_EDGE[int(math.floor(u - at)) % 4] + 0.8:
                    out[(x, y)] = '#FFFFFF' if sunny else '#C2D0F2'
                else:
                    out[(x, y)] = '#A2A2CC' if sunny else '#706EA0'
    return out


def house(w, h, wall, foot=3, door=False):
    """A house from its long side, its whole roof blue solar panels with pale lines between."""
    e = w / 2
    out = [(rect(-e, -foot, e, h), wall), (rect(e - 1, -foot, e, h), mix(wall, '#8A6A7C', 0.45)),
           (rect(-e - 1, h, e + 1, h + 1), '#2A6CEC'), (rect(-e, h + 1, e, h + 2), '#2A6CEC'),
           (rect(-e + 1, h + 2, e - 1, h + 3), '#2A6CEC')]
    if door:
        out += [(rect(0.5, h - 4.5, 1.5, h - 1), '#A0603C')]
    for u in ((-1, 1) if w > 5 else (0,)):
        out += [(rect(u - 0.5, h, u + 0.5, h + 3), '#8CD0FF')]
    return out


def boat():
    """A sailing boat: a red hull with a pale rail, a white mainsail and an apricot jib."""
    return [([(-3.5, 0), (3.5, 0), (5.5, 3.5), (-5.5, 3.5)], '#E04A32'), (rect(-3.5, -1, 3.5, 0.5), '#E04A32'),
            (rect(-5.5, 2.5, 5.5, 3.5), '#FFE2B0'),
            (rect(-0.5, 3.5, 0.5, 11.5), '#8C5A3C'),
            ([(0.5, 4.5), (5.0, 4.5), (0.5, 11.5)], '#FFFFFF'),
            ([(-0.5, 4.5), (-4.0, 4.5), (-0.5, 10.0)], '#FFC07A')]


def whale(light='#3D54B0', dark='#26367E'):
    """A whale's tail above the water, with a little foam at its foot."""
    return [([(-2.6, -1), (2.6, -1), (1.4, 2.4), (0.8, 4.6), (-0.8, 4.6), (-1.4, 2.4)], light),
            ([(0.5, -1), (2.6, -1), (1.4, 2.4), (0.8, 4.6), (0.5, 4.6)], dark),
            ([(0, 3.4), (-3.2, 4.4), (-6.2, 8.4), (-3.2, 7.6), (-0.5, 5.6), (0, 5.6)], light),
            ([(0, 3.4), (3.2, 4.4), (6.2, 8.4), (3.2, 7.6), (0.5, 5.6), (0, 5.6)], dark),
            (rect(-3.5, -1, 3.5, 0.6), '#F2FBFF')]


def cactus(h=7.0):
    return [(rect(-1.5, -1, 1.5, h), '#58C868'), (rect(0.5, -1, 1.5, h), '#2F9052'),
            (rect(-3.5, 2, -1.5, 3), '#58C868'), (rect(-3.5, 2, -2.5, 5), '#58C868'),
            (rect(1.5, 3, 3.5, 4), '#2F9052'), (rect(2.5, 3, 3.5, 6), '#2F9052')]


def line(a, b):
    n = max(abs(b[0] - a[0]), abs(b[1] - a[1]))
    return [(int(round(a[0] + (b[0] - a[0]) * i / n)), int(round(a[1] + (b[1] - a[1]) * i / n))) for i in range(n + 1)]


# The turbine's held poses: where its three blades' tips are from the hub. Drawn by hand for a
# mast that stands upright (the face) and one that leans 45 degrees (the art version). There is
# none with a blade in line with the mast or flat across it: those look like a cross on a stick.
POSES_OF_BLADES = {
    False: [((2, -6), (4, 5), (-6, 2)), ((5, -5), (3, 6), (-6, -2)),
            ((-5, -5), (-3, 6), (6, -2)), ((-2, -6), (-4, 5), (6, 2))],
    True: [((6, -3), (0, 6), (-5, -4)), ((6, -1), (-2, 6), (-4, -5)),
           ((1, -6), (-6, 2), (5, 4)), ((3, -6), (-6, 0), (4, 5))]}
# (pose, frames held): a third of a turn
BLADE_STORY = ((0, 6), (1, 6), (2, 6), (3, 6))
BLADE, MAST, HUB = '#BCCBE4', '#7F8FB6', '#8E9DC2'


def blades(art, hub, pose):
    """Three blades at a third of a turn from each other, each one unbroken line from the hub."""
    out = {}
    for dx, dy in POSES_OF_BLADES[art][pose]:
        for x, y in line(hub, (hub[0] + dx, hub[1] + dy)):
            out[(x, y)] = BLADE
    out[hub] = HUB
    return out


def blade_pose(k):
    poses = [p for p, held in BLADE_STORY for _ in range(held)]
    return poses[k % len(poses)]


# ---- the globe's own surface

# The lands, as ellipses (x, y, across, down); surface() roughens their coasts a little.
LAND = {False: [(31, 37, 23, 10), (53, 43, 6, 5), (9, 45, 9, 7), (1, 58, 16, 9), (25, 45, 8, 4), (62, 66, 11, 5)],
        True: [(31, 18, 17, 8), (40, 25, 9, 6), (49, 29, 6, 8), (14, 33, 6, 14),
               (20, 26, 6, 5), (31, 56, 10, 6), (37, 51, 4, 3), (19, 48, 6, 5)]}


def ground_colour(art, x, y):
    """Land by where it is: meadow at the top, woods, rock under the mountain, sand."""
    cx, cy, r = GLOBE[art]
    rim = r - math.hypot(x - cx, y - cy)
    if art:
        if y > 48 and x > 23:
            return '#F8CC78' if rim > 2 else '#E8B460'
        if x < 17 and 26 < y < 47:
            return '#7CCB58' if rim < 2.2 else '#62BE50'
        if x < 26 and (y > 30 or x < 22):
            return '#3FA657' if rim < 3 else '#62BE50'
        return '#86DC58' if rim < 2.2 else '#62BE50'
    sand = math.hypot((x - 4) / 15, (y - 62) / 9)
    if sand < 1.1:
        return '#F8CC78' if sand < 0.96 else '#D8CC6C'
    if x < 9:
        return '#A49CB4' if rim < 3 else '#62BE50'
    return ('#3FA657' if x < 22 else '#86DC58') if rim < 3.2 else '#62BE50'


def surface(art):
    """{(x, y): colour} of the globe before light and cloud."""
    cx, cy, r = GLOBE[art]
    disc = [(x, y) for y in range(N) for x in range(N) if math.hypot(x - cx, y - cy) <= r + 0.2]
    land = {(x, y) for x, y in disc
            if any(math.hypot((x - a) / c, (y - b) / d) + 0.07 * math.sin(x * 1.1 + y * 0.6) <= 1
                   for a, b, c, d in LAND[art])}
    out = {}
    for x, y in disc:
        if (x, y) in land:
            c = ground_colour(art, x, y)
            if (x, y + 1) not in land and math.hypot(x - cx, y + 1 - cy) < r - 1:
                c = mix(c, '#F8E09A', 0.65)               # a beach on the shore toward us
            out[(x, y)] = c
            continue
        shallow = any((x + i, y + j) in land for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        out[(x, y)] = '#5CCBE8' if shallow else '#2E90E4'
    top = int(math.ceil(cy - r - 0.2))
    for x, y in [(SEED_X + i, top) for i in range(-4, 5)] + [(SEED_X + i, top + 1) for i in range(-2, 3)]:
        out[(x, y)] = '#8A5638'                           # the seedling's own patch of soil
    return out


# Cloud shapes as ellipses in degrees (along, across): each band is (across, repeats, start, ellipses).
CLOUDS = {False: [(7, 8, 30.0, [(0, 0, 12, 2.4), (-2, 2.2, 7, 2.2)])],
          True: [(14, 4, 12.0, [(0, 0, 19, 5.0), (6, 5, 10, 5.0), (-12, -1.0, 13, 4.0)]),
                 (-38, 4, 58.0, [(0, 0, 20, 5.0), (-5, 4.6, 10, 4.8)])]}
# How the bands lean on the globe, in degrees: (to the side, away from us: so they arch like the horizon)
BANDS = {False: (0, 22), True: (-9, 0)}


def clouds(art, k):
    """The bands of cloud, drifting round the globe by one repeat a loop, as {(x, y): colour}."""
    cx, cy, r = GLOBE[art]
    out = {}
    side, away = (math.radians(a) for a in BANDS[art])
    for y in range(N):
        for x in range(N):
            dx, dy = (x - cx) / r, (cy - y) / r
            d2 = dx * dx + dy * dy
            if d2 > 0.94:
                continue
            z = math.sqrt(1 - d2)
            sx, sy = dx * math.cos(side) - dy * math.sin(side), dx * math.sin(side) + dy * math.cos(side)
            sy, sz = sy * math.cos(away) - z * math.sin(away), sy * math.sin(away) + z * math.cos(away)
            lat = math.degrees(math.asin(max(-1, min(1, sy))))
            lon = math.degrees(math.atan2(sx, sz))
            for across, repeats, start, puffs in CLOUDS[art]:
                span = 360 / repeats
                u = (lon - start - span * k / FRAMES + span / 2) % span - span / 2
                v = lat - across

                def puff(v):
                    return any(((u - a) / ra) ** 2 + ((v - b) / rb) ** 2 <= 1 for a, b, ra, rb in puffs)
                if puff(v):
                    out[(x, y)] = '#FFFFFF' if puff(v - (3.2 if art else 1.5)) else '#C4D8F0'
    return out


# ---- the seedling, in held poses; the bottom row stands on the ground

LEAF = {'g': '#8CF05A', 'd': '#4CC04A', 's': '#5FA83C', 'b': '#8A5E3A', 'p': '#FF9EC4', 'w': '#FFE4EE',
        'y': '#FFD24A', 'o': '#F0A030'}
TALL = [".gg.s....", "gggds.gg.", ".ddds.ggg", "....sddd.", "....s....", "....b...."]
POSES = [
    [".gg..", "gggd.", "..s..", "..s.."],
    ["gg...gg", "ggg.ggg", ".ddsdd.", "...s...", "...s..."],
    ["..gg.....", "...gd...."] + TALL,
    [".........", "....p....", "...ppp..."] + TALL,
    ["...ppp...", "..pwywp..", "...ppp..."] + TALL,
    [".........", "...yy....", "...oy...."] + TALL,
    TALL,
]
# (first frame, pose)
STORY = [(0, 0), (7, 1), (10, 2), (13, 3), (16, 4), (30, 5), (33, 6), (38, 2), (41, 1), (44, 0)]
# the seed, once it lets go: (dx from the stem, rows above the ground) by frame from 33
SEED = [(-2, 8), (-4, 8), (-6, 7), (-7, 6), (-7, 5), (-7, 4), (-6, 3), (-5, 2), (-4, 1), (-4, 0), (-4, 0), (-4, -1)]


def seedling(art, k):
    cx, cy, r = GLOBE[art]
    ground = int(math.ceil(cy - r - 0.2))
    pose = [p for f, p in STORY if f <= k][-1]
    rows = POSES[pose]
    out = {}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != '.':
                out[(SEED_X + i - len(row) // 2, ground - len(rows) + j)] = LEAF[ch]
    if 33 <= k < 33 + len(SEED):
        dx, h = SEED[k - 33]
        for i, j, c in ((0, 0, 'o'), (1, 0, 'y'), (0, 1, 'y'), (1, 1, 'y')):
            if h + j > 0:
                out[(SEED_X + dx + i, ground - h - j)] = LEAF[c]
    return out


def calm(frames, step=6):
    """Where a pixel would turn lighter, darker and lighter again (or the other way) in three
    frames running, by `step` luma or more each time, one of them takes the colour it has a
    frame before or after, or a neighbour's: the choice that looks most like the pixels round it,
    so that no stray dot is left in the air."""
    n, held = len(frames), 0

    def alike(k, p, c):
        here = rgb(c)
        near = [frames[k].get((p[0] + i, p[1] + j)) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]
        return sum(sum(abs(a - b) for a, b in zip(here, rgb(q))) < 70 for q in near if q)

    def bad(seq):
        lum = [luma(c) for c in seq]
        turn = [lum[(k + 1) % n] - lum[k] for k in range(n)]
        return [k for k in range(n) if min(abs(turn[(k + i) % n]) for i in range(3)) >= step
                and turn[k] * turn[(k + 1) % n] < 0 and turn[(k + 1) % n] * turn[(k + 2) % n] < 0]
    for p in frames[0]:
        for _ in range(12):
            seq = [f[p] for f in frames]
            now = bad(seq)
            if not now:
                break
            k = now[0]
            best = None
            for to in range(4):
                a = (k + to) % n
                beside = [frames[a].get((p[0] + i, p[1] + j)) for i, j in ((-1, 0), (1, 0), (0, -1), (0, 1))]
                for c in [seq[(a - 1) % n], seq[(a + 1) % n]] + [q for q in beside if q]:
                    trial = seq[:a] + [c] + seq[a + 1:]
                    score = (-len(bad(trial)), alike(a, p, c) - alike(a, p, seq[a]))
                    if c != seq[a] and (best is None or score > best[0]):
                        best = (score, a, c)
            frames[best[1]][p] = best[2]
            held += 1
    return held


# ---- the picture

# (shape, degrees round the rim, lean), drawn in order
THINGS = {
    False: [(pine(7, 12), -20, 0), (pine(5, 8), -11.5, 0),
            (house(7, 3, '#FFF0D4', door=True), 13, 0), (house(5, 3, '#FFC9A0'), 23.5, 0)],
    True: [(pine(5, 7), 302, 0), (pine(7, 12), 315, 0), (pine(5, 6), 331, 0), (pine(7, 9), 217, 180),
           (pine(5, 7), 200, 180), (house(7, 5, '#FFF0D4', 5, True), 28, 0),
           (house(7, 4, '#FFC9A0', 1), 80, 90), (boat(), 112, 90), (cactus(), 180, 180)],
}
# the mountain's foot: its row on the face, its column on the whole globe's left side
FOOT = {False: 47, True: 16.5}
# the turbine: its foot and its hub
TURBINE = {False: ((57, 47), (57, 33)), True: ((47, 23), (54, 16))}
# each window: the house it is on (its place in THINGS) and (u, h)
WINDOWS = {False: [(2, -2, 0), (3, 0, 1)], True: [(5, -2, 2), (6, 0, 2)]}
# the loop opens on the story's frame 20, with the plant in blossom in full light
OPENS = 20


def spot(globe, deg, u, h, turn=None):
    cx, cy, r = globe
    a, t = math.radians(deg), math.radians(deg if turn is None else turn)
    return (int(round(round(cx + r * math.sin(a)) + h * math.sin(t) + u * math.cos(t))),
            int(round(round(cy - r * math.cos(a)) - h * math.cos(t) + u * math.sin(t))))


def on_face(art):
    """The things that stand on the globe in front."""
    out = {}
    for shape, x, y in ((whale(), 31, 45),) if art else ((whale(), 33, 59), (boat(), 51, 60), (cactus(6), 7, 61)):
        out.update(stand(shape, 0, (x, y + 10, 10)))
    return out


def frames_of(art, n=FRAMES):
    globe = GLOBE[art]
    cx, cy, r = globe
    sky = {}
    space(sky, art)
    ball = surface(art)
    front = on_face(art)
    rim = {}
    rim.update(mountain(art, globe, FOOT[art]))
    for shape, deg, turn in THINGS[art]:
        rim.update(stand(shape, deg, globe, turn))
    houses = set().union(*(stand(*THINGS[art][i][:2], globe, THINGS[art][i][2]) for i, _, _ in WINDOWS[art]))
    foot, hub = TURBINE[art]
    rim.update({p: MAST for p in line(foot, hub)})
    # everything stands on the circle: nothing is drawn over the globe's own edge
    rim = {(x, y): c for (x, y), c in rim.items() if math.hypot(x - cx, y - cy) > r + 0.2}
    top = int(math.ceil(cy - r - 0.2))
    normal, edge = {}, {}
    for y in range(N):
        for x in range(N):
            d = math.hypot(x - cx, y - cy)
            ux, uy = (x - cx) / max(d, 1e-6), (y - cy) / max(d, 1e-6)
            edge[(x, y)] = (d - r, ux, uy)
            normal[(x, y)] = (ux, uy, 0.0) if d >= r else ((x - cx) / r, (y - cy) / r, math.sqrt(1 - (d / r) ** 2))
    out = []
    for k in [(k + OPENS) % n for k in range(n)]:
        f = dict(sky)
        cloud = clouds(art, k)
        for p, (d, ux, uy) in edge.items():          # the thin glow of air, brighter by day
            if 0.2 < d <= 4.2 and f[p] == stops_colour(SKY, p[1]):
                lv = level(ux, uy, 0.0, k)
                f[p] = mix(f[p], '#6AC4FF', AIR[lv] * (1 if d <= 1.5 else 0.5 if d <= 2.8 else 0.22))
        shade = {(x + 1, y + (2 if art else 3)) for x, y in cloud} - set(cloud)
        for p, c in ball.items():
            if p in front:
                c = front[p]
            elif p in cloud:
                c = cloud[p]
            f[p] = lit(c, max(0, level(*normal[p], k) - (p in shade and p not in front)))
        for p, c in rim.items():
            # by night only the town goes quite dark, so its windows show; the rest keeps its shape
            f[p] = lit(c, max(0 if p in houses else 2, level(*normal[p], k)))
        for i, u, h in WINDOWS[art]:
            _, deg, turn = THINGS[art][i]
            p = spot(globe, deg, u, h, turn)
            s = max(0.0, min(1.0, (0.02 - math.cos(sun_angle(k) - math.radians(deg))) / 0.45))
            s = round(s * 3)                         # by way of amber, so no step is green
            for w in (p, (p[0], p[1] - 1)):
                f[w] = (lit('#46628E', level(*normal[w], k)), '#8A6258', '#CC9450', '#FFD868')[s]
        for p, c in blades(art, hub, blade_pose(k)).items():
            f[p] = lit(c, min(4, max(2, level(*normal[hub], k))))
        for p, c in seedling(art, k).items():        # the seedling keeps its own brightness
            f[p] = lit(c, max(3, level(0, -1, 0, k)))
        out.append(f)
    print(('art' if art else 'face'), 'calmed', calm(out), 'pixels; seedling on row', top)
    return out


# ---- composed frames into a version (from glitch.py)

def still_and_moving(frames):
    keys = set().union(*frames)
    still = {p: frames[0][p] for p in keys if all(p in f and f[p] == frames[0][p] for f in frames)}
    moving = [{p: c for p, c in f.items() if p not in still} for f in frames]
    return still, moving


def press(v, frames, name='motion', role='anim'):
    """Pixels the same in every frame go into the still scene as fixed colours, the ones that
    change into one layer `name`. On the face nothing is printed in the clock's space, and a
    changing pixel beside it (paint_kit.near_calm) is refused."""
    still, moving = still_and_moving(frames)
    for (x, y), c in still.items():
        if v.free(x, y):
            v.base.put(x, y, C(c))
    if not v.art:
        near = sorted({p for f in moving for p in f if near_calm(*p)})
        if near:
            raise ValueError(f'{name}: {len(near)} pixels change beside the clock on the face, e.g. {near[:6]}')
    if any(moving):
        v.anim(name, moving, role=role, lit=False)
    return still, moving


def paint(v):
    """The face's backdrop is plain space over the whole panel (the clock's space shows only it);
    everything else is pressed over it. The art version has no backdrop."""
    frames = frames_of(v.art)
    if not v.art:
        for y in range(N):
            for x in range(N):
                v.back.put(x, y, C(stops_colour(SKY, y)))
                if paint_kit.in_calm(x, y):
                    assert all(f[(x, y)] == stops_colour(SKY, y) for f in frames), (x, y)
    press(v, frames, name='planet')


# ---- checks (from glitch.py)

def lightness(frames):
    a = np.stack(frames).astype(float) / 255.0
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    y = lin @ np.array([0.2126, 0.7152, 0.0722])
    f = np.where(y > 216 / 24389, np.cbrt(y), (24389 / 27 * y + 16) / 116)
    return 116 * f - 16


def _peaks(seq, swing):
    n = len(seq)
    if seq.max() - seq.min() < swing:
        return []
    i0 = int(np.argmin(seq))
    peaks = []
    rising, ext, ext_s = True, seq[i0], 0
    for s in range(1, n + 1):
        val = seq[(i0 + s) % n]
        if rising:
            if val > ext:
                ext, ext_s = val, s
            elif val < ext - swing:
                peaks.append(ext_s)
                rising, ext, ext_s = False, val, s
        else:
            if val < ext:
                ext, ext_s = val, s
            elif val > ext + swing:
                rising, ext, ext_s = True, val, s
    return peaks


def blink_report(scene, frames, swing=8.0):
    """How fast the pixels blink (one over the shortest time between two peaks of `swing` L*),
    how many are over MAX_HZ, and the biggest share of the panel that jumps 20 L* in a step."""
    n = len(frames)
    step = scene.get('speed_ms', 150) / 1000.0
    L = lightness(frames)
    rates = np.zeros((N, N))
    for y in range(N):
        for x in range(N):
            pk = _peaks(L[:, y, x], swing)
            if len(pk) >= 2:
                gaps = [b - a for a, b in zip(pk, pk[1:])] + [n - pk[-1] + pk[0]]
                rates[y, x] = 1.0 / (min(gaps) * step)
            elif pk:
                rates[y, x] = 1.0 / (n * step)
    jumps = [float((np.abs(L[(k + 1) % n] - L[k]) >= 20).mean()) for k in range(n)]
    changes = [float(np.any(frames[(k + 1) % n] != frames[k], axis=2).mean()) for k in range(n)]
    y, x = np.unravel_index(int(np.argmax(rates)), rates.shape)
    return {'fastest_hz': float(rates[y, x]), 'where': (int(x), int(y)) if rates[y, x] else None,
            'over': int((rates > MAX_HZ + 1e-9).sum()), 'flash': max(jumps), 'step': max(changes)}


def flicker_report(scene, frames, delta=FLICKER_DELTA, seconds=FLICKER_SECONDS):
    """The library's flicker.py rule: every pixel whose luma goes on, off and on again, each
    change at least `delta`, in under `seconds`, round the loop. Empty is a pass."""
    dt = scene.get('speed_ms', 150) / 1000.0
    lum_ = [0.299 * f[..., 0].astype(float) + 0.587 * f[..., 1] + 0.114 * f[..., 2] for f in frames]
    n = len(lum_)
    steps = np.stack([lum_[(k + 1) % n] - lum_[k] for k in range(n)])
    out = {}
    ys, xs = np.nonzero(np.abs(steps).max(axis=0) >= delta)
    for y, x in zip(ys, xs):
        turns = []
        for k in range(n):
            d = steps[k, y, x]
            if abs(d) >= delta and (not turns or turns[-1][1] != np.sign(d)):
                turns.append((k, np.sign(d)))
        if len(turns) >= 2 and turns[0][1] == turns[-1][1]:
            turns = turns[1:]
        if len(turns) < 3:
            continue
        ks = [k for k, _ in turns] + [k + n for k, _ in turns]
        best = min((ks[i + 2] - ks[i]) * dt for i in range(len(turns)))
        if best < seconds:
            out[(int(x), int(y))] = best
    return out


def text_contrast(text=TEXT):
    """The clock's and the date's lowest contrast with the face's sky behind them (x 12-52,
    rows 4-25)."""
    cs = {stops_colour(SKY, y) for y in range(CALM[1], CALM[3] + 2)}
    return (min(contrast(rgb(text[0]), rgb(c)) for c in cs), min(contrast(rgb(text[1]), rgb(c)) for c in cs))


def build(n=FRAMES, speed_ms=SPEED):
    bg = {"gradient": [SKY[0][1], SKY[-1][1]]}
    path, problems, code = paint_kit.build(SLUG, paint, META, TEXT, bg, n=n, speed_ms=speed_ms)
    found = []
    cl, dt = text_contrast()
    print(f'text on the sky: clock {TEXT[0]} {cl:.2f}:1, date {TEXT[1]} {dt:.2f}:1')
    if min(cl, dt) < MIN_TEXT_CONTRAST:
        found.append(f'text contrast {min(cl, dt):.2f}:1 under {MIN_TEXT_CONTRAST}:1')
    for name, rel in (('face', 'scene.json'), ('art', os.path.join('art', 'scene.json'))):
        with open(os.path.join(DESIGNS, SLUG, rel)) as fh:
            sc = json.load(fh)
        fr = render_frames(dict(sc, device_text=[]))
        r = blink_report(sc, fr)
        print(f"{name} blinks: fastest {r['fastest_hz']:.2f} Hz at {r['where']}, {r['over']} px over {MAX_HZ:g} Hz; "
              f"biggest step {100 * r['step']:.1f}% of the panel changes, {100 * r['flash']:.1f}% jumps 20 L*")
        if r['over']:
            found.append(f"{name}: {r['over']} px blink faster than {MAX_HZ:g} Hz")
        if r['flash'] > FLASH_SHARE:
            found.append(f"{name}: {100 * r['flash']:.0f}% of the panel jumps in one step (a flash)")
        fl = flicker_report(sc, fr)
        if fl:
            worst = min(fl, key=fl.get)
            found.append(f'{name}: {len(fl)} px flicker on-off-on in under {FLICKER_SECONDS:g} s, worst {worst}')
        print(f'{name} flicker:', f'{len(fl)} px' if fl else 'none')
    print('earth day checks:', found or 'clean')
    return path, problems + found, code


# ---- review views (from glitch.py)

def _frames(version):
    rel = 'scene.json' if version == 'face' else os.path.join('art', 'scene.json')
    with open(os.path.join(DESIGNS, SLUG, rel)) as fh:
        return render_frames(json.load(fh))


def _label(im, text, x, y):
    ImageDraw.Draw(im).text((x, y), text, fill=(200, 200, 200))


def key_frames(keys, version='face', scale=8, name=None, frames=None):
    """The listed frames side by side at `scale`, numbered, as keys-<version>.png."""
    fr = frames or _frames(version)
    side = N * scale
    sheet = Image.new('RGB', (len(keys) * (side + 8) - 8, side + 16), (36, 36, 36))
    for i, k in enumerate(keys):
        im = Image.fromarray(fr[k % len(fr)].astype('uint8')).resize((side, side), Image.NEAREST)
        sheet.paste(im, (i * (side + 8), 16))
        _label(sheet, f'{version} frame {k % len(fr)}', i * (side + 8) + 2, 2)
    out = os.path.join(DESIGNS, SLUG, name or f'keys-{version}.png')
    sheet.save(out)
    return out


def seam_view(version='face', scale=8):
    fr = _frames(version)
    n = len(fr)
    return key_frames([n - 2, n - 1, 0, 1], version, scale, f'seam-{version}.png', fr)


def panel_view(frames=(0, 20)):
    """The face and the art version at 1x and 2x on a dark ground."""
    face, art = _frames('face'), _frames('art')
    rows = len(frames)
    w = 2 * (N + 16) + 2 * (2 * N + 16) + 16
    sheet = Image.new('RGB', (w, rows * (2 * N + 24) + 24), (24, 24, 24))
    for r, k in enumerate(frames):
        x, top = 16, 24 + r * (2 * N + 24)
        for scale in (1, 2):
            for im in (face[k], art[k]):
                sheet.paste(Image.fromarray(im.astype('uint8')).resize((N * scale, N * scale), Image.NEAREST), (x, top))
                x += N * scale + 16
        _label(sheet, f'frame {k}', 16, top - 12)
    _label(sheet, '1x face, art   2x face, art', 16, 2)
    out = os.path.join(DESIGNS, SLUG, 'panel.png')
    sheet.save(out)
    return out


def crop_view(box, frames, version='face', scale=8, name=None):
    fr = _frames(version)
    x0, y0, x1, y1 = box
    w, h = (x1 - x0 + 1) * scale, (y1 - y0 + 1) * scale
    sheet = Image.new('RGB', (len(frames) * (w + 8) - 8, h + 16), (36, 36, 36))
    for i, k in enumerate(frames):
        crop = Image.fromarray(fr[k % len(fr)][y0:y1 + 1, x0:x1 + 1].astype('uint8'))
        sheet.paste(crop.resize((w, h), Image.NEAREST), (i * (w + 8), 16))
        _label(sheet, f'{version} {k % len(fr)}', i * (w + 8) + 2, 2)
    out = os.path.join(DESIGNS, SLUG, name or f'crop-{version}.png')
    sheet.save(out)
    return out


def every_frame(version='face', scale=3, across=8):
    fr = _frames(version)
    side = N * scale + 4
    sheet = Image.new('RGB', (across * side, -(-len(fr) // across) * (side + 12)), (36, 36, 36))
    for k, im in enumerate(fr):
        x, y = k % across * side, k // across * (side + 12)
        sheet.paste(Image.fromarray(im.astype('uint8')).resize((N * scale, N * scale), Image.NEAREST), (x, y + 12))
        _label(sheet, str(k), x + 2, y)
    out = os.path.join(DESIGNS, SLUG, f'frames-{version}.png')
    sheet.save(out)
    return out


def turbine_view(scale=8, half=10):
    """Every pose of the turbine, on the face and in the art version, with the frame it is from."""
    side = (2 * half + 1) * scale
    sheet = Image.new('RGB', (len(BLADE_STORY) * (side + 8) - 8, 2 * (side + 16)), (36, 36, 36))
    for row, version in enumerate(('face', 'art')):
        fr = _frames(version)
        x, y = TURBINE[version == 'art'][1]
        x0, y0 = min(x - half, N - 2 * half - 1), y - half + 2
        for pose, _ in BLADE_STORY:
            k = [k for k in range(len(fr)) if blade_pose(k + OPENS) == pose][0]
            crop = Image.fromarray(fr[k][y0:y0 + 2 * half + 1, x0:x0 + 2 * half + 1].astype('uint8'))
            sheet.paste(crop.resize((side, side), Image.NEAREST), (pose * (side + 8), row * (side + 16) + 16))
            _label(sheet, f'{version} pose {pose}, frame {k}', pose * (side + 8) + 2, row * (side + 16) + 2)
    out = os.path.join(DESIGNS, SLUG, 'turbines.png')
    sheet.save(out)
    return out


KEYS = (0, 14, 28, 40)


def review():
    out = [turbine_view(), key_frames(KEYS, 'face'), key_frames(KEYS, 'art'), seam_view('face'), seam_view('art'),
           every_frame('face'), every_frame('art'), panel_view((0, 14, 28)),
           crop_view((22, 26, 42, 40), (28, 35, 38, 41, 44, 0, 10, 13, 16, 20, 23),
                     'face', 8, 'crop-seedling-face.png')]
    print('review:', ', '.join(out))
    return out


if __name__ == '__main__':
    _, problems, code = build()
    review()
    finish(problems, code)
