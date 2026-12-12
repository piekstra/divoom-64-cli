"""juneteenth: Juneteenth, Days to Mark (19 June 2027).

A Black family's backyard cookout at dusk. The Juneteenth flag hangs from the porch, string lights cross the
yard, and a long table carries red punch in a glass jug, a strawberry cake and cornbread. A grandmother in a
yellow dress and a father with his daughter on his shoulders stand behind it, and the first fireworks open
beyond the trees. The art version adds the mother, in turquoise, and a bowl of strawberries.

The loop (48 frames at 200 ms, 9.6 s) is one story. The child points at the sky and everybody looks up; a gold
and red firework climbs slowly, opens and fades, and its light warms their faces. A smaller one follows, the
grandmother lifts her glass, and the yard is quiet again. The flag's hem moves by a pixel in the breeze; the
lights are steady.

The flag is blue above and red below, meeting in one wide curve, with a white five-pointed star in the middle
and a burst outline round it, suggested by its points. Only its hem, free edge and folds move, so the star
stays whole.

Each firework is a set of curved rays. A pixel's brightness is one rise and one fall, worked out from how far
along its ray it lies (`spark()`), so none can twinkle. On the face they open in the side columns.

Frames are composed whole, fitted to one palette and calmed, then pressed into a still scene and one moving
layer. The checks, calm(), settle(), press() and the review views are copied from sea_turtle.py (this series
has no kit).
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
from night_kit import rgb, mix, contrast, fit_palette  # noqa: E402
from landkit import DESIGNS  # noqa: E402
from lib import render_frames  # noqa: E402
import paint_kit  # noqa: E402
from paint_kit import N, C, near_calm, finish  # noqa: E402

SLUG = 'juneteenth'
FRAMES = 48
SPEED = 200
META = {"title": "Juneteenth", "category": "holiday",
        "description": "A family cookout under string lights at dusk, the Juneteenth flag on the porch and the first "
                       "fireworks over the trees. #juneteenth #family #pixelart"}

# Clock in warm cream, date in soft gold, on a deep dusk sky.
TEXT = ('#FFF0CC', '#FFC46C')
MIN_TEXT_CONTRAST = 4.5

# The comfort rule: no pixel brightens and dims faster than this; no pixel goes on, off and on
# again (each change >= FLICKER_DELTA luma) in under FLICKER_SECONDS; no more than FLASH_SHARE
# of the panel jumps 20 L* in one step.
MAX_HZ = 2.0
FLICKER_DELTA = 12
FLICKER_SECONDS = 0.5
FLASH_SHARE = 0.05

INK = '#1E1230'


def luma(c):
    r, g, b = rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def at_frame(k, steps):
    return [v for a, v in steps if a <= k][-1]


def put(f, x, y, c):
    if 0 <= x < N and 0 <= y < N:
        f[(x, y)] = c


def rect(f, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            put(f, x, y, c)


def stamp(rows, pal, x0, y0):
    """{(x, y): colour} of rows of letters with their top left at (x0, y0)."""
    return {(x0 + i, y0 + j): pal[ch] for j, row in enumerate(rows) for i, ch in enumerate(row) if ch != '.'}


def thick(points, c, wide=2):
    """A limb along points, `wide` pixels across."""
    out = {}
    for a, b in zip(points, points[1:]):
        n = max(abs(b[0] - a[0]), abs(b[1] - a[1]), 1)
        for i in range(n + 1):
            x, y = round(a[0] + (b[0] - a[0]) * i / n), round(a[1] + (b[1] - a[1]) * i / n)
            for d in range(wide):
                out[(x + d, y)] = c
                if wide > 1:
                    out[(x + d, y + 1)] = c
    return out


def lay(f, fig, edge=INK):
    """The figure on the picture with a dark edge round it."""
    if edge:
        for x, y in fig:
            for p in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if p not in fig:
                    put(f, *p, edge)
    for (x, y), c in fig.items():
        put(f, x, y, c)


# ---- the story (frames)

POINT = [(0, 0), (4, 1), (6, 2), (38, 1), (40, 0)]          # the child's arm: down, half way, pointing
LOOK_UP = [(0, 0), (8, 1), (42, 0)]
GLASS_UP = [(0, 0), (28, 1), (30, 2), (40, 1), (42, 0)]     # the grandmother's glass
CLASP = [(0, 0), (14, 1), (16, 2), (42, 1), (44, 0)]        # the mother's hands: down, then together
# each firework: leaves the trees, opens, starts to fade, and how many frames the fade takes
FIRST = (6, 14, 21, 9)
SECOND = (22, 29, 34, 8)


def shine(k, show):
    """How bright a firework is as a whole, 0..1 in quarters: one rise, one fall."""
    _, opens, fades, long = show
    return round(4 * ease((k - opens) / 4) * (1 - ease((k - fades) / long))) / 4


# ---- the Juneteenth flag

FLAG_W, FLAG_H = 21, 15
BLUES = ('#1F48A6', '#2450B4', '#2E5CC2')
REDS = ('#C22236', '#D42A3C', '#E03A46')
WHITE = '#FFFFFF'
STAR = ['...w...',
        '...w...',
        'wwwwwww',
        '.wwwww.',
        '..www..',
        '.ww.ww.',
        '.w...w.']
# the burst round it, one quarter, from the star's middle: its outline's points, and the softer cells between them
BURST = {(0, 6): 0.72, (3, 5): 0.72, (5, 3): 0.72, (6, 0): 0.72,
         (1, 5): 0.22, (2, 5): 0.22, (4, 4): 0.22, (5, 2): 0.22, (5, 1): 0.22}


def flag(x0, y0, k):
    """The flag, hung by its top edge at (x0, y0). The breeze lifts part of its hem and moves its folds."""
    out = {}
    mid, cy = FLAG_W // 2, FLAG_H // 2
    phase = k // 4 / (FRAMES / 4)
    for x in range(FLAG_W):
        wave = math.sin(2 * math.pi * (x / 20 - phase))
        short = 1 if wave > 0.35 else 0
        horizon = 6.5 + 3.4 * ((x - mid) / mid) ** 2          # a wide curve, highest in the middle
        for y in range(FLAG_H - short):
            lean = math.sin(2 * math.pi * ((x + 0.35 * y) / 20 - phase))
            fold = 2 if lean > 0.80 else 0 if lean < -0.80 else 1
            out[(x0 + x, y0 + y)] = (REDS if y >= horizon else BLUES)[fold if y > 1 else 1]
    for (qx, qy), much in BURST.items():
        for dx, dy in {(qx, qy), (-qx, qy), (qx, -qy), (-qx, -qy)}:
            p = (x0 + mid + dx, y0 + cy + dy)
            out[p] = mix((REDS if dy + cy >= 7 else BLUES)[1], WHITE, much)
    out.update(stamp(STAR, {'w': WHITE}, x0 + mid - 3, y0 + cy - 3))
    return out


# ---- the yard

DUSK = {False: [(0, '#1C1C50'), (24, '#1E1C52'), (30, '#3A2868'), (37, '#8A4478'), (44, '#E07C62')],
        True: [(0, '#1C1C50'), (7, '#221E56'), (16, '#42296C'), (25, '#8C4678'), (33, '#E88462'), (37, '#F6A868')]}
LEAF = ('#16303E', '#1E4248', '#2C5A50')
LAWN = ('#2C5A44', '#3A7048')
ROOF_TILE = ('#4A3048', '#5E3E54')
TRIM = ('#E8D0B4', '#B89890')
SIDING = ('#9C7E80', '#8A6C74')


def dusk(y, art):
    stops = DUSK[art]
    for (a, p), (b, q) in zip(stops, stops[1:]):
        if y <= b:
            return mix(p, q, round((y - a) / (b - a) * 5) / 5)
    return stops[-1][1]


def trees(f, blobs, foot):
    crown = {}
    for cx, cy, r in blobs:
        for y in range(int(cy - r), foot + 1):
            for x in range(int(cx - r), int(cx + r) + 1):
                d = math.hypot(x - cx, y - cy)
                if d <= r or (y > cy and abs(x - cx) <= r):
                    t = ((x - cx) * 0.5 + (y - cy)) / r
                    crown[(x, y)] = LEAF[2 if t < -0.75 and d > r - 1.6 else 1 if t < 0.1 else 0]
    for p, c in crown.items():
        put(f, *p, c)


def porch(f, roof, foot):
    """The porch on the left: its roof's edge, the wall in the shade, a post."""
    for y in range(roof + 3, foot + 1):
        for x in range(0, 24):
            put(f, x, y, SIDING[(y - roof) % 4 == 2])
    for j in range(3):
        rect(f, 0, roof - 1 + j, 23 + j, roof - 1 + j, ROOF_TILE[j % 2])
    rect(f, 0, roof + 2, 25, roof + 2, TRIM[0])
    rect(f, 0, roof + 3, 24, roof + 3, TRIM[1])
    rect(f, 23, roof + 3, 23, foot, TRIM[0])
    rect(f, 24, roof + 3, 24, foot, TRIM[1])


# the string lights: the wire's two ends and its sag, and the bulbs' columns
WIRE = {False: ((24, 28), (63, 28), 4, (28, 47, 54, 61)), True: ((25, 9), (63, 17), 7, (27, 44, 51, 58))}


def wire_row(x, art):
    (x0, y0), (x1, y1), sag, _ = WIRE[art]
    u = (x - x0) / (x1 - x0)
    return int(round(y0 + (y1 - y0) * u + 4 * sag * u * (1 - u)))


def lights(f, art):
    (x0, _), (x1, _), _, bulbs = WIRE[art]
    for x in range(x0, x1 + 1):
        put(f, x, wire_row(x, art), '#140E28')
    for x in bulbs:
        y = wire_row(x, art) + 1
        for dx in range(-2, 4):
            for dy in range(-1, 5):
                d = math.hypot(dx - 0.5, dy - 1)
                if d < 2.9 and (x + dx, y + dy) in f:
                    f[(x + dx, y + dy)] = mix(f[(x + dx, y + dy)], '#FFA040', 0.40 if d < 2 else 0.18)
        rect(f, x, y, x + 1, y + 1, '#FFE08C')
        put(f, x, y, '#FFF8DC')
        put(f, x + 1, y + 1, '#FFC860')


TABLE = {False: 58, True: 53}


def yard(art):
    f = {(x, y): dusk(y, art) for y in range(N) for x in range(N)}
    foot = TABLE[art]
    if art:
        trees(f, [(28, 33, 4), (36, 34, 5), (45, 31, 5), (53, 33, 4), (61, 29, 5)], foot - 8)
    else:
        trees(f, [(27, 41, 4), (35, 42, 5), (44, 40, 4.5), (52, 42, 4), (61, 38, 5)], foot - 6)
    for y in range(foot - 8 if art else foot - 6, N):
        rect(f, 0, y, N - 1, y, LAWN[y % 3 == 0])
    porch(f, 5 if art else 25, foot)
    lights(f, art)
    return f


# ---- the fireworks

GOLD, AMBER, ROSE = '#FFE49C', '#FFB648', '#F4485C'
# middle, reach, rays, droop, inner and outer colours
SHOWS = {
    True: [((53, 10), 8.6, 12, 0.020, (GOLD, AMBER, ROSE), 27), ((37, 6), 4.8, 8, 0.0, (GOLD, ROSE, ROSE), 27)],
    False: [((59, 12), 4.7, 8, 0.0, (GOLD, AMBER, ROSE), 27), ((4, 14), 4.0, 8, 0.0, (GOLD, ROSE, ROSE), 24)],
}


def spark(k, r, show):
    """The brightness of a spark `r` along its ray (0..1) at frame k: up once as the shell opens, down once."""
    _, opens, fades, long = show
    up = ease((k + 1 - opens - 4.0 * r) / 3)
    return round(6 * up * (1 - ease((k - fades - 2.0 * r) / long))) / 6


def firework(f, k, art, which):
    (cx, cy), reach, rays, droop, tones, foot = SHOWS[art][which]
    show = (FIRST, SECOND)[which]
    best = {}
    for i in range(rays):
        a = 2 * math.pi * (i + 0.5) / rays
        long = reach * (1 if i % 2 else 0.80) if rays > 8 else reach
        for s in range(int(2 * long) + 1):
            r = s / 2
            if r < 2.4 - (reach < 6):
                continue
            p = (int(round(cx + r * math.cos(a))), int(round(cy + r * math.sin(a) + droop * r * r)))
            u = r / long
            c = tones[0 if u < 0.40 else 1 if u < 0.78 else 2]
            if p not in best:
                best[p] = (u, c)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            best[(cx + dx, cy + dy)] = (0.2 if dx or dy else 0.0, tones[0])
    if art:                                                     # its soft glow on the sky
        for y in range(N):
            for x in range(N):
                d = math.hypot(x - cx, y - cy) / (reach + 3)
                if d < 1 and (x, y) in f:
                    f[(x, y)] = mix(f[(x, y)], '#E0703C', round(0.22 * shine(k, show) * (1 - d * d), 2))
    for (x, y), (u, c) in best.items():
        if (x, y) in f and (art or x >= 55 or x <= 9):
            level = spark(k, u, show)                           # it cools through ember red, never through grey
            f[(x, y)] = mix(f[(x, y)], mix('#A82C40', c, level ** 1.6), min(1.0, 1.35 * level))
    # the shell climbs from behind the trees, slower as it nears the top
    goes, opens = show[0], show[1]
    if goes <= k < opens:
        at = [foot + (cy - foot) * (1 - (1 - (t - goes) / (opens - goes)) ** 1.5) for t in (k, max(goes, k - 1))]
        top, tail = int(round(at[0])), int(round(at[1])) + 1
        for y in range(top, tail + 1):
            put(f, cx, y, mix(f[(cx, y)], '#FFD480', 1.0 if y == top else 0.55))


# ---- the people

# who: skin, its shade, hair, its lit edge
PEOPLE = {'gran': ('#A0653E', '#7C4830', '#B8B4C8', '#E8E6F0'), 'father': ('#90593E', '#6C3F2F', '#2A1C2C', '#6A4C54'),
          'mother': ('#BC7C4E', '#965C3A', '#2E1C28', '#5C3C44'), 'child': ('#9C623E', '#784630', '#281A26', '#54384A')}
HEADS = {
    'gran': ['...HHHHHH...',
             '.HHHhHHHhHh.',
             '.HhHHHhHHHh.',
             'HHHffffffhHh',
             'HhffffffffHh',
             'HHffffffffhh',
             '.hffffffffh.',
             '.gfffffffFg.',
             '..fffffffF..',
             '...fffffF...',
             '....FFFF....'],
    'father': ['..HHHHhh..',
               '.HHhhhhhh.',
               '.hhhhhhhh.',
               '.hffffffh.',
               '.ffffffff.',
               'fffffffffF',
               'fffffffffF',
               '.fffffffF.',
               '.bfffffFb.',
               '..bbbbbb..',
               '...FFFF...'],
    'mother': ['....HHHHhh....',
               '..HHHhhhhhhh..',
               '.HHhhhhhhhhhh.',
               'HHhhhhhhhhhhhh',
               'HhhhffffffhhhH',
               'hhhffffffffhhh',
               'hhhffffffffhhh',
               'hhhffffffffhhh',
               '.hhfffffffFhh.',
               '.hgfffffffFgh.',
               '....fffffF....',
               '.....FFFF.....'],
    'child': ['.HHh......HHh.',
              'HhhhHHhhhhhhhh',
              'hhhchhhhhhchhh',
              '.hhhhhhhhhhhh.',
              '...hffffffh...',
              '...ffffffff...',
              '...ffffffff...',
              '...fffffffF...',
              '...fffffffF...',
              '....fffffF....'],
}
EYES = {'gran': (4, 4), 'father': (3, 4), 'mother': (5, 5), 'child': (5, 5)}       # the left eye's top pixel in the sprite


def tones(who, warm):
    """The person's colours, with the firework's light (0..1) on their skin and hair."""
    f, F, h, H = PEOPLE[who]
    lit = {'f': mix(f, '#FFB45C', 0.22 * warm), 'F': mix(F, '#F08040', 0.12 * warm), 'h': h, 'H': mix(H, '#FFB45C', 0.30 * warm)}
    return dict(lit, b=mix(F, h, 0.55), g='#FFD45C', c='#FFD045', e='#180E1C', m=mix('#A03438', F, 0.30))


def head(who, cx, top, warm, up, turn):
    """The head, its middle at column cx. up: the eyes and the smile go up a row, and `turn` columns aside."""
    g = tones(who, warm)
    rows = HEADS[who]
    out = stamp(rows, g, cx - len(rows[0]) // 2, top)
    ex, ey = EYES[who]
    ex, ey = cx - len(rows[0]) // 2 + ex + (turn if up else 0), top + ey - (1 if up else 0)
    if up:                                                  # the brow shows above the raised eyes
        for x in range(ex - 1, ex + 5):
            for y in (ey - 1, ey, ey + 1):
                out[(x, y)] = g['f']
    for x in (ex, ex + 3):
        out[(x, ey)] = out[(x, ey + 1)] = g['e']
    for x, y in ((ex, 3), (ex + 1, 4), (ex + 2, 4), (ex + 3, 3)):
        out[(x, ey + y)] = g['m']
    return out, g


def torso(cx, top, rows, half, c, shade):
    """Shoulders and chest from row `top` down."""
    out = {}
    for j in range(rows):
        w = half - (2 if j == 0 else 1 if j == 1 else 0)
        for x in range(cx - w, cx + w):
            out[(x, top + j)] = shade if x >= cx + w - 2 or j == rows - 1 else c
    return out


PUNCH = ('#E8283C', '#B81834')
CUP = ['gwwg', 'grrg', 'gRrg', 'gRrg', '.gg.']
CUP_PAL = {'g': '#C8DCEC', 'w': '#8CA4BC', 'r': PUNCH[0], 'R': PUNCH[1]}


def gran(f, cx, top, k, warm, turn):
    """The grandmother in her yellow dress; her glass is at her chest, then high."""
    up = at_frame(k, LOOK_UP)
    raised = at_frame(k, GLASS_UP)
    g = tones('gran', warm)
    body = torso(cx, top + 10, 16, 6, '#FFCC40', '#DC9A28')
    for x in range(cx - 2, cx + 2):
        body[(x, top + 10)] = g['F']
    for p in ((cx - 3, top + 11), (cx + 2, top + 11), (cx - 2, top + 12), (cx + 1, top + 12), (cx - 1, top + 13), (cx, top + 13)):
        body[p] = '#FFF0B8'                              # a pale collar
    lay(f, body)
    lay(f, {**thick([(cx - 7, top + 12), (cx - 7, top + 15)], '#FFCC40'), **thick([(cx - 7, top + 17), (cx - 6, top + 20)], g['f'])})
    skull, _ = head('gran', cx, top, warm, up, turn)
    lay(f, skull)
    hand = {0: (cx + 4, top + 17), 1: (cx + 8, top + 13), 2: (cx + 8, top + 8)}[raised]
    elbow = {0: (cx + 7, top + 17), 1: (cx + 7, top + 16), 2: (cx + 7, top + 14)}[raised]
    cup = stamp(CUP, CUP_PAL, hand[0] - 1, hand[1] - 4)
    arm = {**thick([elbow, hand], g['f']), **thick([(cx + 5, top + 12), (cx + 6, top + 14)], '#F0B430')}
    lay(f, {**arm, **cup, (hand[0], hand[1]): g['f'], (hand[0] + 1, hand[1]): g['f']})


def father(f, cx, top, rise, k, warm, turn):
    """The father with his daughter on his shoulders; `top` is his head's first row, `rise` how far hers is above."""
    up = at_frame(k, LOOK_UP)
    point = at_frame(k, POINT)
    kid = tones('child', warm)
    g = tones('father', warm)
    sky = top - rise
    lay(f, torso(cx, sky + 9, rise - 5, 5, '#F47C4C', '#CC5838'))
    lay(f, torso(cx, top + 10, 16, 11, '#F6ECD8', '#CCB8B4'))
    lay(f, {(x, top + 10): g['F'] for x in range(cx - 2, cx + 2)}, None)
    skull, _ = head('father', cx, top, warm, up, turn)
    lay(f, skull)
    crown, _ = head('child', cx, sky, warm, 1 if point else 0, turn)
    shoulder = (cx + 4, sky + 11)
    if point == 0:
        arm = {**thick([shoulder, (cx + 5, sky + 12)], '#F47C4C'), **thick([(cx + 5, sky + 13), (cx + 4, top - 2)], kid['f'])}
    else:
        tip = (cx + 11, sky + 10) if point == 1 else (cx + 11, sky + 4)
        arm = {**thick([shoulder, (cx + 10, sky + 10 if point == 1 else sky + 6)], kid['f']), **thick([shoulder, (cx + 5, sky + 10)], '#F47C4C')}
        arm[tip] = kid['f']
        if point == 2:
            arm[(tip[0] + 1, tip[1] - 1)] = kid['f']
        else:
            arm[(tip[0] + 1, tip[1])] = kid['f']
    lay(f, arm)
    lay(f, {**thick([(cx - 6, sky + 11), (cx - 7, sky + 12)], '#F47C4C'), **thick([(cx - 7, sky + 13), (cx - 6, top - 2)], kid['f'])})
    lay(f, crown)
    for side in (-1, 1):                                  # her legs over his shoulders, and his hands on her shins
        x = cx - 7 if side < 0 else cx + 5
        leg = {**thick([(x, top + 8), (x, top + 10)], '#4C70B8'), **thick([(x, top + 12), (x, top + 15)], kid['f'])}
        leg.update({(x + d, top + 17): '#F47C4C' for d in (0, 1)})
        lay(f, leg)
        out = (cx - 11, cx - 9) if side < 0 else (cx + 9, cx + 7)          # his forearm, up from the elbow
        arm = thick([(out[0], top + 17), (out[1], top + 14)], g['f'])
        arm.update({(x + d, top + 14): g['f'] for d in (0, 1)})
        lay(f, arm, None)
        for d in range(5):
            put(f, out[0] + (-1 if side < 0 else 2), top + 14 + d, INK)


def mother(f, cx, top, k, warm, turn):
    up = at_frame(k, LOOK_UP)
    g = tones('mother', warm)
    body = torso(cx, top + 11, 16, 6, '#2CB4B4', '#1E8890')
    for x in range(cx - 2, cx + 2):
        body[(x, top + 11)] = g['F']
    body[(cx - 1, top + 12)] = body[(cx, top + 12)] = g['f']
    lay(f, body)
    clasp = at_frame(k, CLASP)
    for x, side in ((cx - 7, 1), (cx + 5, -1)):
        low = [(x, top + 18), (x, top + 21)] if not clasp else [(x, top + 18), (cx - 1 - side, top + 17 if clasp == 2 else top + 20)]
        lay(f, {**thick([(x, top + 13), (x, top + 16)], '#28A4A8'), **thick(low, g['f'])})
    if clasp == 2:
        lay(f, thick([(cx - 1, top + 15), (cx - 1, top + 16)], g['f']))
    skull, _ = head('mother', cx, top, warm, up, turn)
    lay(f, skull)


# ---- the table

FOOD = {'r': '#E8283C', 'R': '#B81834', 'w': '#FFF6EC', 'W': '#E0CCD4', 'p': '#FF9CAC', 'P': '#E87490', 's': '#A8C4DC', 'g': '#C8DCEC',
        'i': '#7C92B0', 'l': '#FFD84C', 'k': '#401828', 'n': '#3C9C50', 'y': '#FFC850', 'Y': '#D8923C', 'N': '#7CC468'}
CAKE = ['..n...n...n..',
        '.rrr.rrr.rrr.',
        '.wrwwwrwwwrw.',
        'wwwwwwwwwwwww',
        'wpwwwpwwwpwwp',
        'ppppppppppppP',
        'wwrwwwrwwwrwW',
        'ppppppppppPPP',
        '..sssssssss..',
        '.....sss.....',
        '...sssssss...']
JUG = ['.ggggg...',
       '.giiigg..',
       '.giiig.g.',
       'ggrrrg.g.',
       'grrrrrgg.',
       'grllrRg..',
       'grllrRg..',
       'grrrrRg..',
       'grrrrRg..',
       'grrrRRg..',
       '.ggggg...']
BERRIES = ['...n..n....',
           '..rrrrrr.n.',
           '.nrRrrRrrrr',
           'rrrrnrrrrRr',
           'wwwwwwwwwww',
           '.wwwwwwwww.',
           '..sssssss..']
BREAD = ['.yyy.yyy.',
         '.YYY.YYY.',
         'yyyyyyyyy',
         'YYYYYYYYY',
         '.sssssss.']
# (dish, its left column, its foot's row below the table's first)
DISHES = {True: [(CAKE, 13, 3), (JUG, 39, 2), (BREAD, 2, 5), (BERRIES, 50, 4), (CUP, 31, 3)],
          False: [(CAKE, 1, 2), (JUG, 16, 2), (BREAD, 39, 3), (CUP, 28, 3)]}
CLOTH = ('#FFF4E4', '#E8D4D0', '#C8ACB8')


def table(f, art):
    top = TABLE[art]
    rect(f, 0, top - 1, N - 1, top - 1, INK)
    for y in range(top, N):
        for x in range(N):
            fall = y - top - 3
            c = CLOTH[0] if fall < 0 else CLOTH[2] if fall == 0 or x % 11 in (4, 5) else CLOTH[1]
            put(f, x, y, mix(c, PUNCH[0], 0.75) if y == N - 2 else c)
    for rows, x0, foot in DISHES[art]:
        dish = stamp(rows, {**FOOD, **(CUP_PAL if rows is CUP else {})}, x0, top + foot - len(rows) + 1)
        lay(f, dish, '#5C3448')


# ---- the picture

YARD = {art: yard(art) for art in (False, True)}


def picture(k, art):
    f = dict(YARD[art])
    firework(f, k, art, 0)
    firework(f, k, art, 1)
    keep = YARD[art]
    if art:                                               # the porch and the trees stand before the sky
        for (x, y) in f:
            if keep[(x, y)] in FRONT:
                f[(x, y)] = keep[(x, y)]
    warm = max(shine(k, FIRST), 0.6 * shine(k, SECOND))
    lay(f, flag(1, 9 if art else 29, k), None)
    if art:
        mother(f, 55, 25, k, warm, -1)
        father(f, 34, 29, 15, k, warm, 1)
        gran(f, 9, 28, k, warm, 1)
    else:
        gran(f, 53, 36, k, warm, 1)
        father(f, 34, 42, 13, k, warm, 1)
    table(f, art)
    return f


FRONT = set(LEAF) | set(ROOF_TILE) | set(TRIM) | set(SIDING) | {'#FFE08C', '#FFF8DC', '#FFC860', '#140E28'}
STILL = picture(0, False)


def quiet(x, y):
    """The face's unchanging space: the clock's, and everything above row 28 between the side columns."""
    return near_calm(x, y) or (10 <= x <= 54 and y < 28)


def frames_of(art):
    out = []
    for k in range(FRAMES):
        f = picture(k, art)
        if not art:
            moved = [p for p, c in f.items() if quiet(*p) and c != STILL[p]]
            assert not moved, (k, moved[:6])
        out.append(f)
    return out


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
                    score = (-len(bad(trial)), alike(a, p, c) - alike(a, p, seq[a]))
                    if c != seq[a] and (best is None or score > best[0]):
                        best = (score, a, c)
            frames[best[1]][p] = best[2]
            held += 1
    return held


def settle(frames, swing=8.0):
    """Where a pixel would brighten twice, or go on, off and on, within FLICKER_SECONDS (a hand, the
    flag's hem), a frame there keeps the colour of the one before or after: the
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
                        score = (len(close(nl)) + len(quick(new)), alike(t_, x, y, seq[t_]) - alike(t_, x, y, seq[by_]),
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


# ---- composed frames into a version (from sea_turtle.py)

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
    """The face's backdrop is its first frame over the whole panel (the clock's space shows only that sky); everything
    else is pressed over it. The art version has no backdrop."""
    frames = all_frames()[v.art]
    if not v.art:
        for p, c in frames[0].items():
            if paint_kit.in_calm(*p):
                assert all(f[p] == c for f in frames), p
            v.back.put(*p, C(c))
    press(v, frames, name='cookout')


# ---- checks (from sea_turtle.py)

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
    """The clock's and the date's least contrast with the sky in their own rows."""
    f = all_frames()[False][0]
    return tuple(min(contrast(rgb(c), rgb(f[(x, y)])) for y in rows for x in range(12, 53))
                 for c, rows in zip(text, (range(5, 18), range(17, 25))))


def build(n=FRAMES, speed_ms=SPEED):
    bg = DUSK[False][0][1]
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
    print('juneteenth checks:', found or 'clean')
    return path, problems + found, code


# ---- review views (from sea_turtle.py)

def _frames(version):
    rel = 'scene.json' if version == 'face' else os.path.join('art', 'scene.json')
    with open(os.path.join(DESIGNS, SLUG, rel)) as fh:
        return render_frames(json.load(fh))


def _label(im, text, x, y):
    ImageDraw.Draw(im).text((x, y), text, fill=(200, 200, 200))


def key_frames(keys, version='face', scale=8, name=None, frames=None):
    """The listed frames at `scale`, four to a row, numbered, as zoom-moments-<version>.png."""
    fr = frames or _frames(version)
    side = N * scale
    sheet = Image.new('RGB', (4 * (side + 8) - 8, -(-len(keys) // 4) * (side + 16)), (36, 36, 36))
    for i, k in enumerate(keys):
        im = Image.fromarray(fr[k % len(fr)].astype('uint8')).resize((side, side), Image.NEAREST)
        x, y = i % 4 * (side + 8), i // 4 * (side + 16)
        sheet.paste(im, (x, y + 16))
        _label(sheet, f'{version} frame {k % len(fr)}', x + 2, y + 2)
    out = os.path.join(DESIGNS, SLUG, name or f'zoom-moments-{version}.png')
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


KEYS = (0, 6, 12, 16, 20, 27, 32, 38)


def review():
    out = [key_frames(KEYS, 'face'), key_frames(KEYS, 'art'), seam_view('face'), seam_view('art'),
           every_frame('face'), every_frame('art'), panel_view((0, 19, 33))]
    print('review:', ', '.join(out))
    return out


if __name__ == '__main__':
    _, problems, code = build()
    review()
    finish(problems, code)
