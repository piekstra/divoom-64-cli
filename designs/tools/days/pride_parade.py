"""pride-parade: Pride Parade, Days to Mark (the first day of Pride Month, 1 June 2027).

A great six-striped rainbow flag streams from its pole right across a sunny city street, in big soft
folds. Five people carry it: a sturdy man with the pole, a young woman in a wheelchair, a silver-haired
woman hand in hand with a woman in a yellow sundress, and a copper-haired child with a small dog in a
pink bandana. Behind them are brick and pastel house fronts with round-topped windows,
bunting and street trees.

The loop (48 frames at 200 ms, 9.6 s) is one cheer. A single swell runs along the flag from the pole to
its free end; then everybody lifts its edge high, a little confetti goes up and drifts down, and the dog
gives one hop. The flag comes down again and the street is as it was.

The flag is one height per column (`rise`): its folds, which move on by one fold in a loop and
grow deeper where the swell is, and the lift. Its stripes are STRIPE rows each, red at the top, and a fold's light is read off the slope in five
tones of the stripe's own colour, so a moving fold takes a pixel up or down by one near tone at a time.
A hand on the flag is drawn where the flag's lower edge is in that frame.

The face has dark ink on the sky, with the houses in the side columns and the flag under the date; the
art version has a deeper flag, taller houses and bunting across the street. Frames are composed whole,
fitted to one palette and calmed, then pressed into a still scene and one moving layer. The checks,
calm(), settle(), press() and the review views are copied from sea_turtle.py (this series has no kit).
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

SLUG = 'pride-parade'
FRAMES = 48
SPEED = 200
META = {"title": "Pride Parade", "category": "holiday",
        "description": "Friends carry a great rainbow flag down a sunny street, with confetti and a small dog in a "
                       "bandana. #pride #rainbow #pixelart"}

# Clock in deep navy, date in deep berry, on a summer sky.
TEXT = ('#10205C', '#7A0C48')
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


# ---- the flag

# red, orange, yellow, green, blue, violet, top to bottom; each from in a fold to in the sun
STRIPES = [
    ['#B01C38', '#CE263A', '#EA3640', '#F6524E', '#FF7468'],
    ['#CC5C18', '#E4721C', '#F88A22', '#FF9E3C', '#FFB45C'],
    ['#DCA418', '#F0BC1E', '#FFD42C', '#FFE052', '#FFEC80'],
    ['#14703E', '#1C8A46', '#2AA650', '#48BC64', '#70D084'],
    ['#1C469E', '#2458BA', '#306CD8', '#4C88EA', '#74A8F6'],
    ['#562A8E', '#6A36AA', '#8044C4', '#985CD6', '#B27CE6'],
]
STRIPE = {False: 3, True: 4}
TOP = {False: 29.6, True: 22.0}           # the flag's top row at the pole, at rest
LIFT = {False: 1.4, True: 4.0}            # how far it goes up in the cheer
ROLL = {False: 0.8, True: 1.5}            # how deep its folds are at rest, and what the swell adds
SWELL = {False: 0.9, True: 1.7}
POLE, TIP = 3, 61                         # the pole's column, and the flag's last one
RUN = (2, 25)                             # the swell leaves the pole, and is gone off the end
UP = (23, 28, 35, 41)                     # the lift: starts, is high, starts down, is down


def lift(k):
    return swell(k, *UP)


def rise(x, k, art):
    """How far the flag stands above its resting line at column x, in rows (not rounded)."""
    loose = 0.25 + 0.75 * ease((x - POLE) / 16)
    u = (k - RUN[0]) / (RUN[1] - RUN[0])
    gone = 0.25 * k / FRAMES + 0.75 * ease(u)                 # the folds travel mostly while the swell runs
    at = -20 + 102 * u
    grown = math.cos(min(1, abs(x - at) / 20) * math.pi / 2) ** 2
    fold = math.sin(2 * math.pi * ((x - POLE) / 33 - gone))
    return (ROLL[art] + SWELL[art] * grown) * fold * loose + LIFT[art] * lift(k)


def flag_top(x, k, art):
    """The flag's highest row at column x: the middle of three columns', so that no column stands alone."""
    def at(a):
        return int(math.floor(max(2.0 if art else 28.0, TOP[art] - rise(a, k, art)) + 0.5))
    return sorted(at(a) for a in (x - 1, x, x + 1))[1]


def tone(x, j, k, art):
    """The light on the cloth, 0..4, off the slope of the fold; the folds lean."""
    def at(a):
        u = a - 0.30 * j
        slope = (rise(u + 2, k, art) - rise(u - 2, k, art)) / 4
        return int(max(0, min(4, math.floor(2.5 + slope * (9 if art else 13)))))
    return sorted(at(a) for a in (x - 1, x, x + 1))[1]


def flag_edge(x, k, art):
    """The flag's lowest row at column x."""
    return flag_top(x, k, art) + 6 * STRIPE[art] - 1


def flag(k, art):
    out = {}
    h = STRIPE[art]
    for x in range(POLE + 1, TIP + 2):
        top = flag_top(x, k, art)
        for j in range(6 * h):
            end = TIP + round(0.8 * math.sin(2 * math.pi * (j / (7 * h) + 0.1)))      # a soft curl at the free end
            if x > end:
                continue
            out[(x, top + j)] = STRIPES[j // h][tone(x, j, k, art)]
    return out


def pole(k, art):
    up = int(math.floor(LIFT[art] * lift(k) * 0.99 + 0.5))
    y0 = int(TOP[art]) - 4 - up
    out = {(POLE, y): '#F0E4C8' for y in range(y0 + 2, 60 - up)}
    out.update({(POLE - 1, y): '#A88C60' for y in range(y0 + 2, 60 - up)})
    for x, y, c in ((0, 0, '#FFE89C'), (1, 0, '#F4BC3C'), (0, 1, '#F4BC3C'), (1, 1, '#C88824')):
        out[(POLE - 1 + x, y0 + y)] = c
    return out


# ---- the street

SKY = [(0, '#78C4F2'), (14, '#96D2F6'), (28, '#BCE4F8'), (44, '#DCF0F6')]
GLASS = ('#4C86B4', '#78B4D8', '#B4DCEC')


def sky(y):
    for (a, p), (b, q) in zip(SKY, SKY[1:]):
        if y <= b:
            return mix(p, q, round((y - a) / (b - a) * 5) / 5)
    return SKY[-1][1]


def window(f, x0, y0, w, h, trim):
    """A round-topped window of plain glass in a pale surround, with a sill."""
    r = w // 2
    for y in range(-1, h + 1):
        for x in range(-1, w + 1):
            cut = 1 if y == 0 and x in (0, w - 1) and w > 3 else 0
            edge = x in (-1, w) or y in (-1, h) or cut
            if y == -1 and x in (-1, w):
                continue
            put(f, x0 + x, y0 + y, trim if edge else GLASS[2 if (x + y) < r + 1 else 1 if (x + y) < w + 2 else 0])
    rect(f, x0 - 1, y0 + h, x0 + w, y0 + h, mix(trim, '#FFFFFF', 0.4))


def house(f, x0, x1, top, foot, wall, trim, brick=False):
    """A house front: a cornice, then the wall, with the sun on its left edge."""
    for y in range(top, foot + 1):
        for x in range(x0, x1 + 1):
            c = wall
            if brick and (y % 3 == 2 or (x + 3 * (y // 3 % 2)) % 6 == 5):
                c = mix(wall, '#F0B090', 0.22)
            put(f, x, y, c)
    rect(f, x0 - 1, top - 2, x1 + 1, top - 1, trim)
    rect(f, x0 - 1, top, x1 + 1, top, mix(wall, '#402040', 0.35))
    rect(f, x1, top + 1, x1, foot, mix(wall, '#402040', 0.22))


def tree(f, blobs):
    """A street tree's crown as round clumps (x, y, radius), lit from the upper left."""
    for cx, cy, r in blobs:
        for y in range(int(cy - r), int(cy + r) + 1):
            for x in range(int(cx - r), int(cx + r) + 1):
                if math.hypot(x - cx, y - cy) <= r:
                    t = ((x - cx) + 1.5 * (y - cy)) / r
                    put(f, x, y, '#9CD468' if t < -0.9 else '#68B850' if t < 0.4 else '#3E9048')


PENNANTS = ('#FFF8E8', '#FF8C84', '#58C4BC')


def bunting(f, x0, y0, x1, y1, sag, first=0, gap=6):
    """A string of plain pennants, hung between two points."""
    def at(x):
        u = (x - x0) / (x1 - x0)
        return int(round(y0 + (y1 - y0) * u + 4 * sag * u * (1 - u)))
    for x in range(x0, x1 + 1):
        put(f, x, at(x), '#8C6C84')
    for i, x in enumerate(range(x0 + 3, x1 - 1, gap)):
        c = PENNANTS[(i + first) % 3]
        for dx, rows in ((-1, 2), (0, 4), (1, 2)):
            for j in range(rows):
                put(f, x + dx, at(x) + 1 + j, c if dx < 1 else mix(c, '#604868', 0.2))
        rect(f, x - 1, at(x), x + 1, at(x), '#8C6C84')


BRICK, ROSE, CREAM, MINT, BUTTER = '#C8684C', '#F4AEB0', '#FFF0D4', '#A8DCC8', '#FBD88C'


def street(art):
    f = {(x, y): sky(y) for y in range(N) for x in range(N)}
    if art:
        house(f, 15, 26, 13, 57, MINT, CREAM)
        house(f, 37, 48, 15, 57, ROSE, CREAM)
        tree(f, [(29, 20, 5), (35, 21, 5), (32, 16, 5)])
        house(f, 0, 14, 6, 57, BRICK, CREAM, True)
        house(f, 49, 63, 4, 57, BUTTER, CREAM)
        window(f, 7, 11, 4, 8, CREAM)
        for x in (52, 58):
            window(f, x, 9, 3, 8, CREAM)
        window(f, 19, 17, 4, 6, CREAM)
        window(f, 41, 18, 4, 6, CREAM)
        bunting(f, 15, 6, 48, 4, 5)
    else:
        for x0, x1, top, c in ((10, 20, 29, MINT), (30, 41, 29, ROSE), (42, 54, 28, MINT)):
            house(f, x0, x1, top + 1, 57, c, CREAM)
        tree(f, [(24, 30, 3.4), (28, 30, 3)])
        house(f, 0, 9, 10, 57, BRICK, CREAM, True)
        house(f, 55, 63, 8, 57, BUTTER, CREAM)
        window(f, 3, 14, 4, 8, CREAM)
        window(f, 58, 12, 4, 8, CREAM)
    # the ground floors: an arched door or window behind the people, all in soft colours
    for x, w in ((14, 6), (33, 5), (50, 6)):
        window(f, x, 47, w, 12, CREAM)
    for y in range(57, N):
        for x in range(N):
            f[(x, y)] = '#B8A8A4' if y == 57 else '#EADCC8' if y == 58 else '#D8C8BC' if y < 62 else '#CCBAB2'
    return f


# ---- the people

INK = '#2C1838'
SKINS = {'deep': ('#8C5638', '#6C3E2C'), 'brown': ('#B47648', '#945A38'), 'tan': ('#DC9C68', '#BC7C50'),
         'pale': ('#FACDAA', '#DCA484'), 'fair': ('#F6BC90', '#D89870')}
# who: skin, hair (and its light), top (and its shade), bottoms (and their shade), shoes, the mouth
LOOK = {
    'man': ('deep', '#2A1A28', '#503648', '#FFF6E8', '#D8CCD4', '#2C8C98', '#1E6878', '#F0604C', '#4C1A20'),
    'chair': ('tan', '#3A2030', '#6C3C48', '#F478A8', '#D05088', '#3C58A0', '#2C4080', '#FFF6E8', '#A8383C'),
    'elder': ('pale', '#D4D6E4', '#FFFFFF', '#68B8E0', '#4894C4', '#5C74B8', '#445894', '#A05848', '#C4505A'),
    'friend': ('brown', '#4C2028', '#8C4038', '#FFD84C', '#E4AC30', '#FFD84C', '#E4AC30', '#F478A8', '#6C1C28'),
    'child': ('fair', '#C85424', '#F08838', '#5CC49C', '#3C9C7C', '#4C68B8', '#38509C', '#FFF6E8', '#A83040'),
}
HEADS = {
    'man': ['..hHhh..',
            '.hHhHhh.',
            'hhhhhhhh',
            'hffffffh',
            'ffeffeff',
            '.ffffff.',
            '.fmwwmf.',
            '..fmmf..'],
    'chair': ['..hHHh..',
              '.hHHHhh.',
              'hhhhhhhh',
              'hhhffffh',
              'hfeffefh',
              'hffffffh',
              'hfmwwmfh',
              'h.fmmf.h'],
    'elder': ['..HHHh..',
              '.HHHHHh.',
              'HHHHHHHh',
              'HHffffHh',
              'HfeffefH',
              '.ffffff.',
              '.fmwwmf.',
              '..fmmf..'],
    'friend': ['.hHHHhh.',
               'hHHHhHhh',
               'HhhhhhhH',
               'hhffffhh',
               'hfeffefh',
               'hffffffh',
               'hfmwwmfh',
               'hhfmmfhh'],
    'child': ['..hHHh..',
              'h.HHHh.h',
              'hhhhhhhh',
              '.hffffh.',
              '.feffef.',
              '.ffffff.',
              '.fmwwmf.',
              '..fmmf..'],
}


def thick(a, b, c, wide=2):
    """An arm: `wide` pixels across, from a to b."""
    out = {}
    n = max(abs(b[0] - a[0]), abs(b[1] - a[1]), 1)
    for i in range(n + 1):
        x, y = round(a[0] + (b[0] - a[0]) * i / n), round(a[1] + (b[1] - a[1]) * i / n)
        for d in range(wide):
            out[(x + d, y)] = c
    return out


def outlined(fig, feet=None):
    """The figure with a dark edge round it. feet: from this row down, none between the legs."""
    out = {(x + dx, y + dy): INK for x, y in fig for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))}
    if feet is not None:
        out = {(x, y): c for (x, y), c in out.items()
               if y < feet or not (any((x - d, y) in fig for d in (1, 2)) and any((x + d, y) in fig for d in (1, 2)))}
    out.update(fig)
    return out


def colours(who):
    skin, h, H, t, T, p, P, shoe, mouth = LOOK[who]
    f, F = SKINS[skin]
    return {'f': f, 'F': F, 'h': h, 'H': H, 't': t, 'T': T, 'p': p, 'P': P, 's': shoe, 'm': mouth, 'w': '#FFF8F0', 'e': '#20101C'}


def reach(fig, g, shoulder, hand):
    """An arm from the shoulder up to a hand: the sleeve, then bare."""
    (x0, y0), (x1, y1) = shoulder, hand
    elbow = (x1, y0 - 1)
    fig.update(thick(elbow, (x1, y1), g['f'], 1))
    fig.update(thick((x0, y0), elbow, g['t'], 1))
    fig.update(thick((x0, y0 + 1), (x1, y0), g['t'], 1))
    fig[(x1, y0 - 2)] = g['t']
    side = 1 if x0 > x1 else -1
    fig[(x1 + side, y1)] = g['f']                      # the hand, closed on the flag's edge


def standing(who, cx, soles, half, torso, legs, step, dress=False):
    """Body, legs and head, from column cx - half to cx + half - 1. step: the foot that is up."""
    g = colours(who)
    hip = soles - legs
    fig = {}
    for side in (0, 1):
        up = 1 if step == side + 1 else 0
        x = cx - half + (half > 3) + side * (half if half > 3 else 4)
        for y in range(hip, soles - up):
            bare = dress or (y >= hip + 2 and who != 'elder')
            for d in (0, 1):
                fig[(x + d, y)] = g['f' if side else 'F'] if bare else g['p' if side else 'P']
        for d in (0, 1):
            fig[(x + d, soles - up)] = g['s']
    for j in range(torso):
        wide = half if j < torso - 1 or not dress else half + 1
        for x in range(cx - wide, cx + wide):
            fig[(x, hip - torso + j)] = g['T' if x == cx - wide or (j == torso - 1 and not dress) else 't']
    if not dress:
        for x in range(cx - half + 1, cx + half - 1):
            fig[(x, hip)] = g['p']
    top = hip - torso - 8
    fig.update(stamp(HEADS[who], g, cx - 4, top))
    return fig, g, hip - torso + 1


WHEEL = ['..www..', '.w...w.', 'w.....w', 'w..o..w', 'w.....w', '.w...w.', '..www..']


def wheelchair(cx, soles):
    """A young woman in a wheelchair, turned a little to the right: the big wheel beside her, a small
    one in front and her feet on the rest."""
    g = colours('chair')
    fig = {}
    for y in range(soles - 8, soles - 2):                       # the back of the seat
        fig[(cx - 5, y)] = '#7C6CB8'
    fig[(cx - 6, soles - 8)] = '#7C6CB8'
    for x in range(cx - 4, cx + 5):
        fig[(x, soles - 4)] = g['p']
        fig[(x, soles - 3)] = g['P']
    for y in range(soles - 3, soles - 1):
        fig[(cx + 4, y)] = fig[(cx + 5, y)] = g['p']
    for x in (cx + 4, cx + 5, cx + 6):
        fig[(x, soles - 1)] = g['s']
    for j in range(4):
        for x in range(cx - 4, cx + 3):
            fig[(x, soles - 8 + j)] = g['T' if x == cx - 4 else 't']
    fig.update(stamp(HEADS['chair'], g, cx - 4, soles - 16))
    wheel = {}
    for y in range(-3, 4):
        for x in range(-3, 4):
            d = math.hypot(x, y)
            if d <= 3.7:
                wheel[(cx - 2 + x, soles - 3 + y)] = '#F2F4FC' if d > 2.6 else '#5C5088' if d < 0.5 else '#A49CCC'
    return fig, wheel, g, soles - 7


DOG = [
    '....bbcbb',
    'c...beceb',
    'c...bcncb',
    '.cccqqqqq',
    '.ccccqqq.',
    '.ccccCcc.',
]
DOG_LEGS = {'a': ['.c.C.c.C.'], 'b': ['.C..c..c.'], 'hop': ['c.C...C.c']}
DOG_COAT = {'c': '#FFEACC', 'C': '#DCB48C', 'b': '#A4623C', 'e': '#20101C', 'n': '#20101C', 'q': '#F0408C'}
HOP = [(0, 0), (29, 1), (30, 3), (32, 1), (33, 0)]        # (from frame, how high)


def at_frame(k, steps):
    return [v for a, v in steps if a <= k][-1]


def dog(x, soles, k):
    high = at_frame(k, HOP)
    legs = 'hop' if high else 'ab'[k // 4 % 2]
    return stamp(DOG + DOG_LEGS[legs], DOG_COAT, x, soles - 6 - high)


SOLES = 61
STEP_HOLD = 6


def step(k, first):
    """Which foot is up: they march on the spot, slowly, and stand for the cheer."""
    if UP[0] <= k < UP[3]:
        return 0
    return (0, 1, 0, 2)[(k // STEP_HOLD + first) % 4]


def people(f, k, art):
    s = SOLES + (0 if art else 1)

    def grip(x):
        return x, flag_edge(x, k, art) - 1

    def lay(fig, feet=None):
        for (x, y), c in outlined(fig, feet).items():
            put(f, x, y, c)
    for x in range(1, 62):
        if (x - 3) % 12 < 9 or x > 48:
            put(f, x, s + 1, '#A89494')
    up = round(3 * lift(k))
    # the man with the pole
    fig, g, sh = standing('man', 9, s, 4, 4, 4, step(k, 0))
    lay(fig, s - 3)
    lay({**thick((5, sh), (4, sh - 1 - up), g['t']), **thick((POLE - 1, sh - 2 - up), (POLE - 1, sh - 3 - up), g['f'], 3)})
    # the young woman in the wheelchair
    fig, wheel, g, sh = wheelchair(20, s)
    reach(fig, g, (16, sh), grip(14))
    fig.update(thick((22, sh), (24, sh + 1), g['t'], 1))
    fig[(25, sh + 2)] = fig[(24, sh + 2)] = g['f']
    lay(fig)
    lay(wheel)
    # the two who hold hands
    old, g, sh = standing('elder', 32, s, 3, 4, 4, step(k, 2))
    reach(old, g, (28, sh), grip(26))
    young, g2, sh2 = standing('friend', 41, s, 3, 5, 3, step(k, 2), True)
    reach(young, g2, (43, sh2), grip(46))
    old.update(thick((35, sh), (36, sh + 2), g['t'], 1))
    young.update(thick((37, sh2), (37, sh2 + 1), g2['t'], 1))
    old[(36, sh + 3)] = g['f']
    young[(37, sh + 2)] = young[(37, sh + 3)] = g2['f']
    lay(old, s - 3)
    lay(young, s - 2)
    # the child, with the dog
    fig, g, sh = standing('child', 51, s, 3, 3, 3, step(k, 1))
    high = at_frame(k, WAVE)
    fig.update(thick((54, sh), (55, sh - high), g['f'], 1) if high else thick((54, sh), (54, sh + 1), g['f'], 1))
    lay(fig, s - 2)
    pup = dog(54, s + 1, k)
    feet = max(y for _, y in pup)
    edge = {p: c for p, c in outlined(pup).items() if p in pup or p[1] < feet}
    for (x, y), c in edge.items():
        put(f, x, y, c if c != INK else '#5C3048')


WAVE = [(0, 0), (25, 3), (27, 6), (36, 3), (38, 0)]       # the child's free arm, as rows above the shoulder


# ---- the confetti

# (column, highest row, rows a frame it sinks, sway, colour, 2 pixels wide, in front of the flag)
PAPER = {'w': '#FFFFFF', 'r': '#F0485C', 'y': '#FFD83C', 'g': '#3CB464', 'b': '#3C78DC', 'v': '#9450D0', 'p': '#FF8CBC'}
CONFETTI = {
    True: [(7, 5, .55, 1.2, 'w', 1, 1), (12, 12, .5, -1.0, 'y', 0, 0), (17, 3, .6, 1.0, 'r', 1, 0), (22, 10, .5, 1.3, 'v', 0, 0),
           (26, 5, .62, -1.2, 'w', 1, 1), (30, 11, .5, 1.0, 'p', 1, 0), (34, 3, .6, 1.2, 'b', 0, 0), (38, 9, .5, -1.0, 'r', 1, 0),
           (43, 4, .62, 1.0, 'y', 1, 0), (47, 11, .5, -1.3, 'w', 0, 1), (52, 5, .6, 1.0, 'v', 1, 0), (57, 10, .5, 1.1, 'r', 0, 0),
           (61, 4, .6, -1.0, 'b', 1, 0), (15, 8, .55, 1.0, 'p', 0, 0), (28, 2, .6, 1.2, 'y', 1, 0), (40, 2, .58, -1.1, 'w', 1, 0),
           (50, 13, .5, 0.8, 'g', 1, 0)],
    False: [(1, 8, .6, 0.6, 'y', 1, 0), (4, 15, .5, 1.0, 'w', 0, 1), (7, 5, .62, -0.8, 'p', 1, 0), (8, 20, .5, -0.6, 'b', 0, 0),
            (57, 6, .62, 0.6, 'r', 1, 0), (59, 17, .5, 1.0, 'w', 0, 1), (61, 10, .6, -0.8, 'v', 0, 0), (62, 22, .5, -0.8, 'g', 0, 0)],
}
BURST, GONE = 27, 47


def confetti(k, art, front):
    """{(x, y): (colour, share)}: up in a soft burst, then down slowly, and faded away before the loop ends."""
    out = {}
    for i, (x, peak, sink, sway, c, wide, ahead) in enumerate(CONFETTI[art]):
        t = k - BURST - i % 3
        if bool(ahead) != front or t < 0 or k >= GONE:
            continue
        start = TOP[art] - 1
        y = start + (peak - start) * ease(0.35 + 0.65 * t / 5) if t < 5 else peak + sink * (t - 5)
        xx = x + sway * math.sin(2 * math.pi * t / 14)
        share = round(4 * min(1, (GONE - k) / 5)) / 4
        for d in range(1 + wide):
            p = (int(round(xx)) + d, int(round(y)))
            if art or not near_calm(*p):
                out[p] = (PAPER[c], share)
    return out


# ---- the picture

STREET = {art: street(art) for art in (False, True)}


def picture(k, art):
    f = dict(STREET[art])

    def scatter(front):
        for p, (c, share) in confetti(k, art, front).items():
            if p in f:
                f[p] = mix(f[p], c, share)
    scatter(False)
    f.update({p: c for p, c in pole(k, art).items() if p in f})
    cloth = flag(k, art)
    for (x, y) in cloth:                                  # the flag's shade on what is right under it
        for d in (1, 2):
            if (x, y + d) not in cloth and (x, y + d) in f:
                f[(x, y + d)] = mix(STREET[art][(x, y + d)], '#4A3A6C', 0.30)
    f.update({p: c for p, c in cloth.items() if p in f})
    scatter(True)
    people(f, k, art)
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
    """Where a pixel would brighten twice, or go on, off and on, within FLICKER_SECONDS (a hand on the
    flag, the edge of a stripe), a frame there keeps the colour of the one before or after: the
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
    press(v, frames, name='parade')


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
    bg = SKY[0][1]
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
    print('pride parade checks:', found or 'clean')
    return path, problems + found, code


# ---- review views (from sea_turtle.py)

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


KEYS = (0, 9, 18, 26, 29, 31, 38, 44)


def review():
    out = [key_frames(KEYS[:4], 'face'), key_frames(KEYS[4:], 'face', name='keys-face-2.png'),
           key_frames(KEYS[:4], 'art'), key_frames(KEYS[4:], 'art', name='keys-art-2.png'), seam_view('face'),
           seam_view('art'), every_frame('face'), every_frame('art'), panel_view((0, 16, 31))]
    print('review:', ', '.join(out))
    return out


if __name__ == '__main__':
    _, problems, code = build()
    review()
    finish(problems, code)
