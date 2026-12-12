"""sea-turtle: Sea Turtle, Days to Mark (World Turtle Day, 23 May 2027).

A wide sunlit sea, and one small green turtle crossing it. The light comes from the upper left:
the surface is pale gold there, the water under it turquoise, then clear blue, then nearly black
where the reef ends in a drop-off at the right. Broad soft beams slant down through it. Along the
foot, a few large shapes: an orange branching coral, an ochre brain coral, a patch of pale sand, and
a coral-pink sea fan that leans out over the drop. Purple rock holds them up.

The loop (48 frames at 200 ms, 9.6 s) is one crossing. The turtle comes out of the deep blue at
the right, goes over the reef on three long strokes and leaves by the left, toward the light. As it
passes through the largest beam its shell turns gold and the beam swells. A few far yellow fish come out
of the haze, turn back as it passes, and are gone again. The fan bends by a pixel in its wake.

The water is one number per pixel, its light: depth, distance from the sun, and the beams added
together, read off one ramp (WATER) in TONES steps. A beam that moves or swells takes a pixel up or
down by one near tone at a time, so moving light never flickers. The sway fades to nothing toward
the clock's space (`loose`), so the beams stand still behind the text and bend freely below it.

The face has dark ink on the sunlit water, the turtle below the date; in the art version the sun's
patch on the surface is open and the turtle crosses higher. Frames are composed whole, fitted to one
palette and calmed, then pressed into a still scene and one moving layer. The checks, calm(),
press() and the review views are copied from flowers_for_mom.py (this series has no kit); settle() is ours.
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
from night_kit import rgb, hexc, mix, contrast, fit_palette  # noqa: E402
from landkit import DESIGNS  # noqa: E402
from lib import render_frames  # noqa: E402
import paint_kit  # noqa: E402
from paint_kit import N, C, near_calm, finish  # noqa: E402

SLUG = 'sea-turtle'
FRAMES = 48
SPEED = 200
META = {"title": "Sea Turtle", "category": "holiday",
        "description": "A green sea turtle glides through sunbeams over a coral reef, out of the deep blue and into "
                       "the light. #worldturtleday #ocean #pixelart"}

# Clock in deep navy, date in deep plum, on sunlit water.
TEXT = ('#061A40', '#3E0A3C')
MIN_TEXT_CONTRAST = 4.5

# The comfort rule: no pixel brightens and dims faster than this; no pixel goes on, off and on
# again (each change >= FLICKER_DELTA luma) in under FLICKER_SECONDS; no more than FLASH_SHARE
# of the panel jumps 20 L* in one step.
MAX_HZ = 2.0
FLICKER_DELTA = 12
FLICKER_SECONDS = 0.5
FLASH_SHARE = 0.05


def luma(c):
    r, g, b = rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def swell(k, a, b, c, d):
    """0 before frame a, up to 1 at b, held to c, back to 0 at d."""
    return ease((k - a) / (b - a)) * (1 - ease((k - c) / (d - c)))


# ---- the water

WATER = [(0.00, '#061640'), (0.12, '#0A2660'), (0.27, '#0F4088'), (0.42, '#1462AC'), (0.56, '#1C8CC4'),
         (0.69, '#3CB4D0'), (0.80, '#74D2D2'), (0.90, '#BCE8CC'), (1.00, '#FFF4C4')]
TONES = 20
SUN = (9.0, -26.0)          # where the beams fan out from, above the panel
# the beams: the column each meets row 24 at, its half width there, its strength
BEAMS = [(4.0, 2.2, 0.08), (12.5, 2.6, 0.10), (28.0, 5.2, 0.17), (41.5, 2.4, 0.09), (51.0, 3.2, 0.08)]
BIG = 2


def water(t):
    t = round(max(0.0, min(1.0, t)) * TONES) / TONES
    for (a, p), (b, q) in zip(WATER, WATER[1:]):
        if t <= b:
            return mix(p, q, (t - a) / (b - a))
    return WATER[-1][1]


def loose(x, y, art):
    """How freely the light may move at a pixel: 0 in and beside the clock's space on the face."""
    if art:
        return 1.0
    dx = max(9 - x, x - 55, 0)
    dy = max(y - 27, 0)
    return ease(math.hypot(dx, dy) / 9)


def passing(k):
    """The turtle in the largest beam: 0 to 1 and back."""
    return swell(k, 13, 23, 25, 36)


def beams(x, y, k, art):
    """The light the beams add at a pixel."""
    free = loose(x, y, art)
    total = 0.0
    down = (y - SUN[1]) / (24 - SUN[1])
    for i, (at, half, strong) in enumerate(BEAMS):
        turn = 2 * math.pi * (k / FRAMES + i * 0.31)
        sway = (0.9 * math.sin(turn) - 0.9 * math.sin(2 * math.pi * i * 0.31)) * free
        mid = SUN[0] + (at + sway - SUN[0]) * down
        wide = half * (0.55 + 0.45 * down)
        s = strong * (1 + 0.12 * math.sin(turn + 1.3) * free)
        if i == BIG:
            s += 0.10 * passing(k) * free
            wide *= 1 + 0.10 * passing(k) * free
        d = abs(x - mid) / wide
        total += s * (1 - ease((d - 0.45) / 1.0))
    return total * (1 - ease((y - 30) / 34) * 0.72)


def depth(x, y, art):
    """The water's light without the beams."""
    if art:
        away = math.hypot((x - 12) / 1.5, y + 3)
        t = 0.30 + 0.68 * math.exp(-(away / 21.0) ** 1.35)
    else:
        t = 0.80 - 0.0022 * max(0, x - 8) - 0.06 * ease(y / 26) - 0.40 * ease((y - 21) / 30)
    deep = ease((x - 34) / 30) * ease((y - (14 if art else 22)) / (40 if art else 30))
    return t - 0.30 * deep - 0.10 * ease((y - 40) / 24)


def surface(x, y, k, art):
    """The underside of the surface: long soft lenses of light in the top rows."""
    if y > 6:
        return 0.0
    free = loose(x, y, art)
    roll = 2 * math.pi * k / FRAMES
    a = math.sin(x * 0.42 + y * 1.5 + 0.8 * math.sin(roll) * free) + 0.7 * math.sin(x * 0.23 - y * 1.1 + 1.0 + 0.7 * math.sin(roll + 2) * free)
    return (0.085 if art else 0.06) * a * (1 - y / 7)


def light(x, y, k, art):
    return depth(x, y, art) + beams(x, y, k, art) + surface(x, y, k, art)


# ---- the reef

# each thing's colours, in shade to in full light
REEF = {
    'rock': ['#1C1C50', '#33286C', '#50388A', '#7450A4', '#9C74BC'],
    'fan': ['#7A2458', '#B83A68', '#E85C78', '#FF8C8C', '#FFBCA4'],
    'horn': ['#7C2C38', '#B84428', '#EC6A24', '#FF9638', '#FFC878'],
    'brain': ['#5C3A40', '#8E5A34', '#C08634', '#E4B048', '#F8DC84'],
    'sand': ['#5A7890', '#8CA4A4', '#C4C4A8', '#E8DCB0', '#FFF2CC'],
}


def put(f, x, y, what, step):
    if 0 <= x < N and 0 <= y < N:
        f[(x, y)] = (what, step)


# the rock: rounded lumps (x, y, radius), far ones first, each lit from the upper left
LUMPS = [(13, 63, 9), (34, 63, 6), (1, 61, 8.5), (28, 65, 6), (52, 67, 8), (46, 64.5, 7.6)]


HORN = [  # the branching coral: thick strokes (x0, y0, x1, y1)
    (6, 58, 6, 47), (6, 53, 2, 48), (2, 48, 2, 42), (6, 49, 9, 45), (9, 45, 9, 39), (6, 47, 5, 41),
    (5, 58, 5, 57), (7, 58, 7, 57), (6, 56, 12, 50), (12, 50, 12, 45), (2, 47, -1, 44)]


GROOVES = [  # the brain coral's winding grooves, from its column 9 and row 50
    '.....................',
    '........#............',
    '......#..#...##......',
    '.....#...#..#..#.....',
    '....#..#.#..#...#....',
    '....#..#..##..#..#...',
    '...#...##....#...#...',
    '..#..#...#..#..#..#..',
    '..#..#..#...#..#..#..',
    '.#..#...#..#...#...#.',
    '.#..#..#...#..#....#.',
    '.#..#..#..#...#...#..',
    '.#..#..#..#..#...#...',
    '.#..#..#..#..#...#...']


def lump(f, cx, cy, r):
    """One rounded lump of the purple rock, darker past the lip."""
    for y in range(N):
        for x in range(N):
            a, b = (x - cx) / r, (y - cy) / r
            if a * a + b * b <= 1:
                lit = -0.55 * a - 0.83 * b
                put(f, x, y, 'rock', (4 if lit > 0.90 else 3 if lit > 0.66 else 2 if lit > 0.25 else 1) - (cx > 48))


def reef():
    """{(x, y): (material, step)}: the still reef, without the fan."""
    f = {}
    for cx, cy, r in LUMPS:
        lump(f, cx, cy, r)
    # the branching coral
    for x0, y0, x1, y1 in HORN:
        n = max(abs(x1 - x0), abs(y1 - y0))
        for i in range(n + 1):
            x, y = round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n)
            put(f, x, y, 'horn', 3 if y > 45 else 4)
            put(f, x + 1, y, 'horn', 1 if y > 52 else 2)
    # the brain coral
    cx, cy, rx, ry = 19.5, 61.5, 10.4, 11.6
    for y in range(48, N):
        for x in range(8, 34):
            a, b = (x - cx) / rx, (y - cy) / ry
            if abs(a) ** 2.3 + abs(b) ** 2.3 > 1 or y < 50 or x < 9:
                continue
            lit = -0.62 * a - 0.78 * b
            s = 4 if lit > 0.80 else 3 if lit > 0.42 else 2 if lit > -0.1 else 1
            if GROOVES[min(y - 50, 13)][x - 9:x - 8] == '#':
                s = max(0, s - (2 if s > 2 else 1))
            put(f, x, y, 'brain', s)
    # the sand: a pale pool that laps the brain coral's foot and the fan's rock
    for y in range(58, N):
        half = 11.5 * math.sqrt(1 - ((65 - y) / 7.4) ** 2)
        for x in range(round(34 - half), round(34 + half) + 1):
            ripple = (y + round(1.2 * math.sin(x * 0.5 + 0.6))) % 3 == 0
            put(f, x, y, 'sand', 4 if y <= 60 and x < 37 else 2 if ripple else 3)
    return f


FAN = (45, 58)      # its foot
LEAN = 0.08         # how far it leans to the right, in radians


def fan(bend, art):
    """The sea fan: one flat coral-pink leaf, broad and round-topped in three lobes, with pale veins that fork
    on the way out and small holes where the water shows. bend: how many of its upper rows stand
    a pixel to the left. It is smaller on the face, where the turtle passes just over it."""
    f = {}

    def reach(ang):
        lobes = 2.4 * max(0.0, 1 - abs(abs(ang) - 0.42) / 0.16)         # a notch each side of the middle lobe
        return (19.5 if art else 16.0) * math.cos(min(1.5, abs(ang) * 0.80)) ** 0.9 - lobes

    def at(ang, r):
        return FAN[0] + r * math.sin(ang + LEAN), FAN[1] - r * math.cos(ang + LEAN)
    for y in range(34, 60):
        for x in range(24, N):
            ang = math.atan2(x - FAN[0], FAN[1] - y) - LEAN
            r = math.hypot(x - FAN[0], FAN[1] - y)
            if abs(ang) < 1.28 and 3 < r <= reach(ang):
                f[(x, y)] = ('fan', (2 if r > reach(ang) - 1.3 else 1) - (1 if ang > 0.5 else 0))
    for i in range(-2, 3):                       # five veins, each forking once
        a = i * 0.50
        for side in (-1, 1):
            for j in range(80):
                u = j / 79
                ang = a * min(1, 0.6 + u) + side * 0.15 * ease((u - 0.35) / 0.5)
                x, y = at(ang, u * reach(a + side * 0.15))
                if u > 0.12:
                    f[(round(x), round(y))] = ('fan', (4 if u > 0.8 else 3) - (1 if ang > 0.5 else 0))
    for (x, y), (_, s) in list(f.items()):       # the holes: in the web's outer half, spaced
        ang = math.atan2(x - FAN[0], FAN[1] - y) - LEAN
        r = math.hypot(x - FAN[0], FAN[1] - y)
        if s <= 1 and 0.52 * reach(ang) < r < reach(ang) - 1.3 and (x + 2 * y) % 5 < 2:
            del f[(x, y)]
    for y in range(54, 60):
        f[(45, y)] = ('fan', 3)
        f[(46, y)] = ('fan', 1)
    return {(x - (1 if y < (39 if art else 42) + bend else 0), y): c for (x, y), c in f.items()}


def far_reef(x):
    """The top row of the reef behind, a low shape in the haze that ends before the drop."""
    return 50 - 5.5 * math.exp(-((x - 33) / 6.0) ** 2) - 3.0 * math.exp(-((x - 20) / 5.0) ** 2) + 12 * ease((x - 36) / 16)


# ---- the turtle, going left

SKIN = {'h': '#7E9A5C', 'H': '#98B06C', 'd': '#3C5C48', 'e': '#2E4A34',
        'f': '#86A060', 'F': '#A8BC74', 'g': '#4E7050', 'c': '#D0C890',
        'o': '#3C4826', 'a': '#94822E', 'A': '#B4963A', 's': '#7E8C34', 'r': '#5A5628'}

BODY = ['........oooo......',
        '......ooAsAAoo....',
        '.hh..aAAAsAAAso...',
        'hHHhaaAAAsAAAsAo..',
        'heHhhaaaaasaaaasao',
        '.hhhhrrrrrrrrrrrr.',
        '.....cccccccccc...']
# the near front flipper and the far one, by pose, each with its place in the body's own pixels
NEAR = {
    'glide': (4, 4, ['.FF.......', '.FFFf.....', '..FFFf....', '...FFFf...', '.....FFff.', '.......fff', '.........f']),
    'up': (5, -5, ['......Ff', '....FFf.', '...FFf..', '..FFf...', '.FFf....', '.FFf....', '.FFf....', 'FFFf....', 'FFFf....', '.FFf....']),
    'level': (2, 4, ['...FFf', '..FFFf', '.FFFf.', 'FFFf..', 'Ff....']),
    'down': (3, 4, ['..FFf', '..FFFf', '..FFf.', '.FFFf.', '.FFf..', '.FFf..', 'FFf...', 'Ff....', 'F.....']),
}
FAR = {
    'glide': (2, 6, ['..gg', '.gg.', 'gg..']),
    'up': (3, -3, ['..gg', '.ggg', '.gg.', '.gg.', '.ggg']),
    'level': (0, 5, ['...gg', '.ggg.', 'gg...']),
    'down': (7, 6, ['ggg.', '.ggg', '..gg', '..g.']),
}
# the small back flippers and the tail, trailing
BACK = {'glide': (14, 4, ['.....', '.dff.', '..fff', '....f']), 'up': (14, 4, ['.....', '.dff.', '.ff..', '.f...']),
        'level': (14, 4, ['.....', '.dfff', '.....']), 'down': (14, 4, ['.....', '.dff.', '..fff', '.....'])}

# the poses, held: (from frame, pose), three strokes
STROKES = [(0, 'glide'), (8, 'up'), (11, 'level'), (13, 'down'), (16, 'glide'),
           (21, 'up'), (24, 'level'), (26, 'down'), (29, 'glide'),
           (34, 'up'), (37, 'level'), (39, 'down'), (42, 'glide')]
ENTER, LEAVE = 4, 44
PATH = {False: (35, 33, 34), True: (27, 20, 17)}      # the body's top row: at the right, the middle, the left


def at_frame(k, steps):
    return [v for a, v in steps if a <= k][-1]


def speed(k):
    """Pixels a frame: a little quicker after each down stroke."""
    return 2.3 if at_frame(k, STROKES) in ('down', 'level') else 2.0


def turtle_at(k, art):
    """Its body's left column and top row, or None while it is off the panel."""
    if not ENTER <= k < LEAVE:
        return None
    x = 66.0 - sum(speed(j) for j in range(ENTER, k)) * 88 / sum(speed(j) for j in range(ENTER, LEAVE))
    a, b, c = PATH[art]
    u = max(0.0, min(1.0, (64 - x) / 80))
    y = a * (1 - u) ** 2 + 2 * (2 * b - (a + c) / 2) * u * (1 - u) + c * u * u
    return int(round(x)), int(round(y))


def turtle(k, art):
    """{(x, y): (key, colour)} of the turtle in frame k, in the light where it is."""
    at = turtle_at(k, art)
    if at is None:
        return {}
    x0, y0 = at
    pose = at_frame(k, STROKES)
    px = {}
    for dx, dy, rows in (FAR[pose], BACK[pose], (0, 0, BODY), NEAR[pose]):
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch != '.':
                    px[(x0 + dx + i, y0 + dy + j)] = ch
    haze = 0.5 * ease((x0 - 36) / 26)             # still far off in the blue
    gold = round(passing(k) * 5) / 5
    out = {}
    for (x, y), ch in px.items():
        if 0 <= x < N and 0 <= y < N:
            c = SKIN[ch]
            c = mix(c, {'o': '#8C7428', 'a': '#DCB444', 'A': '#F8D670', 's': '#D8C050'}.get(ch, '#F0E8A8'),
                    gold * (0.75 if ch in 'oaAs' else 0.25))
            out[(x, y)] = mix(c, '#2468A8', haze)
    return out


# ---- the far fish

# each fish's place in the school; a fish is a bright pixel and a dimmer tail
SCHOOL = [(0, 2), (4, 0), (5, 4), (9, 2), (10, 6), (13, 0), (15, 4)]
SCHOOL_AT = {False: (18, 40), True: (18, 37)}


def fish(k, art):
    """{(x, y): (colour, share)}: out of the haze to the left, a turn, and back into it."""
    there = swell(k, 5, 15, 33, 43)
    if there <= 0:
        return {}
    x0, y0 = SCHOOL_AT[art]
    out = {}
    for i, (dx, dy) in enumerate(SCHOOL):
        turn = 25 + (i * 2) % 3 + dx // 6              # the turn runs through the school
        x = x0 + dx - (min(k, turn) - 5) // 4 + max(0, k - turn) // 4
        left = k < turn
        out[(x, y0 + dy)] = ('#FFE27A', 0.85 * there)
        out[(x + (1 if left else -1), y0 + dy)] = ('#D8C070', 0.6 * there)
    return out


# ---- the picture

REEF_STILL = reef()


def bend(k):
    """How many of the fan's upper rows lean in the turtle's wake."""
    return int(round(10 * swell(k, 14, 22, 28, 38)))


def reef_colour(what, step, x, y, k, art):
    """A reef colour in the light that falls on it, seen through some water."""
    ramp = REEF[what]
    s = beams(x, y, k, art) / 0.12
    glow = round(min(1.0, s) * 5) / 5
    c = mix(ramp[step], ramp[min(4, step + 1)], 0.6 * glow)
    return mix(c, '#1C5CA0', 0.10 + (0.16 if x > 46 else 0))


def picture(k, art):
    f = {}
    for y in range(N):
        for x in range(N):
            t = light(x, y, k, art)
            f[(x, y)] = water(t)
            if y >= far_reef(x):
                f[(x, y)] = mix(water(t - 0.03), '#4A3C8C', 0.34)
    for p, (c, share) in fish(k, art).items():
        if p in f:
            f[p] = mix(f[p], c, share)
    for (x, y), (what, step) in list(REEF_STILL.items()) + list(fan(bend(k), art).items()):
        f[(x, y)] = reef_colour(what, step, x, y, k, art)
    f.update(turtle(k, art))
    return f


STILL = picture(0, False)


def frames_of(art):
    out = []
    for k in range(FRAMES):
        f = picture(k, art)
        if not art:
            moved = [p for p, c in f.items() if near_calm(*p) and c != STILL[p]]
            assert not moved, (k, moved[:6])
        out.append(f)
    return out


def hole(old, new):
    """Would putting colour `new` for `old` let the blue water show through the turtle?"""
    (r0, _, b0), (r1, _, b1) = rgb(old), rgb(new)
    return r0 > b0 and b1 > r1


def calm(frames, step=6):
    """Where a pixel would turn lighter, darker and lighter again (or the other way) in three
    frames running, by `step` luma or more each time, one of them takes the colour it has a
    frame before or after, or a neighbour's: the choice that looks most like the pixels round it,
    so that no stray dot is left. (From cave_explorer.py.)"""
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
                    score = (-len(bad(trial)), -hole(seq[a], c), alike(a, p, c) - alike(a, p, seq[a]))
                    if c != seq[a] and (best is None or score > best[0]):
                        best = (score, a, c)
            frames[best[1]][p] = best[2]
            held += 1
    return held


def settle(frames, swing=8.0):
    """Where a pixel would brighten twice, or go on, off and on, within FLICKER_SECONDS (the gap between
    flipper and shell, the turtle's eye), a frame there keeps the colour of the one before or after: the
    change that leaves the fewest such places. Returns how many."""
    n, held = len(frames), 0
    L = lightness([np.array([[rgb(f[(x, y)]) for x in range(N)] for y in range(N)]) for f in frames])

    def close(li):
        pk, i0 = _peaks(li, swing), int(np.argmin(li))        # peaks are counted from the darkest frame
        return [(a + i0) % n for a, b in zip(pk, pk[1:] + pk[:1]) if len(pk) > 1 and (b - a) % n * SPEED < 1000 / MAX_HZ]

    def alike(k, x, y, c):
        near = [frames[k].get((x + i, y + j)) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]
        return sum(sum(abs(a - b) for a, b in zip(rgb(c), rgb(q))) < 70 for q in near if q)

    def quick(seq):
        d = [luma(seq[(k + 1) % n]) - luma(seq[k]) for k in range(n)]
        s = [0 if abs(v) < FLICKER_DELTA - 1 else 1 if v > 0 else -1 for v in d]
        return [k for k in range(n) if s[k] and s[(k + 1) % n] == -s[k] and s[(k + 2) % n] == s[k]]
    for y in range(N):
        for x in range(N):
            for _ in range(10):
                seq, li = [f[(x, y)] for f in frames], L[:, y, x]
                at = close(li) + quick(seq)
                if not at:
                    break
                best = None
                for t in range(at[0] - 2, at[0] + 5):
                    for by in (t - 1, t + 1):
                        t_, by_ = t % n, by % n
                        if seq[t_] == seq[by_]:
                            continue
                        new, nl = list(seq), li.copy()
                        new[t_], nl[t_] = seq[by_], li[by_]
                        score = (len(close(nl)) + len(quick(new)), hole(seq[t_], seq[by_]), alike(t_, x, y, seq[t_]) - alike(t_, x, y, seq[by_]),
                                 abs(li[t_] - li[by_]))
                        if best is None or score < best[0]:
                            best = (score, t_, by_)
                if best is None:
                    break
                _, t_, by_ = best
                frames[t_][(x, y)] = seq[by_]
                L[t_, y, x] = li[by_]
                held += 1
    return held


_FITTED = {}


def all_frames():
    """Both versions' frames, fitted to one set of colours and then calmed, in that order."""
    if not _FITTED:
        for art in (False, True):
            _FITTED[art] = frames_of(art)
        fit_palette(_FITTED[False] + _FITTED[True], 236)
        for art, frames in _FITTED.items():
            print('art' if art else 'face', 'pixels held back:', calm(frames, 12), '+', settle(frames))
    return _FITTED


# ---- composed frames into a version (from flowers_for_mom.py)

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
    """The face's backdrop is its first frame over the whole panel (the clock's space shows only that water); everything
    else is pressed over it. The art version has no backdrop."""
    frames = all_frames()[v.art]
    if not v.art:
        for p, c in frames[0].items():
            if paint_kit.in_calm(*p):
                assert all(f[p] == c for f in frames), p
            v.back.put(*p, C(c))
    press(v, frames, name='sea')


# ---- checks (from flowers_for_mom.py)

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
    """The clock's and the date's least contrast with the water in their own rows."""
    f = all_frames()[False][0]
    return tuple(min(contrast(rgb(c), rgb(f[(x, y)])) for y in rows for x in range(12, 53))
                 for c, rows in zip(text, (range(5, 18), range(17, 25))))


def build(n=FRAMES, speed_ms=SPEED):
    bg = WATER[3][1]
    path, problems, code = paint_kit.build(SLUG, paint, META, TEXT, bg, n=n, speed_ms=speed_ms)
    found = []
    cl, dt = text_contrast()
    print(f'text on the water: clock {TEXT[0]} {cl:.2f}:1, date {TEXT[1]} {dt:.2f}:1')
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
    print('sea turtle checks:', found or 'clean')
    return path, problems + found, code


# ---- review views (from flowers_for_mom.py)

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


KEYS = (0, 12, 24, 36)


def review():
    out = [key_frames(KEYS, 'face'), key_frames(KEYS, 'art'), seam_view('face'), seam_view('art'),
           every_frame('face'), every_frame('art'), panel_view((0, 17, 24))]
    print('review:', ', '.join(out))
    return out


if __name__ == '__main__':
    _, problems, code = build()
    review()
    finish(problems, code)
