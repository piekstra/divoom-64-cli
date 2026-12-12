"""fathers-day: Father's Day, Days to Mark (20 June 2027), the answer to flowers_for_mom.py.

A sunny backyard late in the afternoon. A father dozes in a striped hammock between two trees, a
book open on his chest and one bare foot hanging out; a kettle grill smokes beside him and an old
radio on a crate murmurs a ball game. No words.

The loop (48 frames at 220 ms, 10.6 s) is one visit. His child tiptoes in under his head with a
drawing behind their back: the two of them, under a sun. He opens one eye, then both; the drawing
goes up; he smiles and opens his arms, and they hug in the hammock, which swings wider, with the
drawing propped on his knees. Then the child slides off and runs back out of the picture, and he
tucks the drawing into his book and dozes off. The book has the corner of a drawing sticking out
from the first frame, so the loop joins honestly.

The figures are built from a head in letters and limbs in shaded strokes, with one dark outline
round the whole figure. They and the hammock change only on even frames, so every pose lasts two
frames and nothing flickers. Smoke, dapples and the radio's sound lines move between close tones.

Frames are composed whole, fitted to one palette, and pressed into a still layer and a moving one.
"""
import json
import math
import os
import random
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
from paint_kit import N, C, near_calm, stops_colour, finish  # noqa: E402

SLUG = 'fathers-day'
FRAMES = 48
SPEED = 220
META = {"title": "Father's Day", "category": "holiday",
        "description": "A father dozes in a hammock on a sunny afternoon until his child tiptoes in with a drawing "
                       "and a hug. #fathersday #family #pixelart"}

# Clock in deep navy, date in deep plum, on the light sky.
TEXT = ('#0A1840', '#5C0A38')
MIN_TEXT_CONTRAST = 4.5

# The comfort rule: no pixel brightens and dims faster than this; no pixel goes on, off and on
# again (each change >= FLICKER_DELTA luma) in under FLICKER_SECONDS; no more than FLASH_SHARE
# of the panel brightens, or darkens, by 20 L* in one step (stage_kit.py's rule for large people:
# one who moves lights some pixels and darkens others, and a flash is all one way).
MAX_HZ = 2.0
FLICKER_DELTA = 12
FLICKER_SECONDS = 0.5
FLASH_SHARE = 0.10

SKY = [(0, '#BFE3F0'), (11, '#DCECDC'), (21, '#FAEDBE'), (34, '#FFDF96')]
UP = {False: 0, True: -5}          # how far the art version's yard stands above the face's


def sky(y):
    return stops_colour(SKY, y).upper()


# ---- strokes and figures

def put(f, layer, dx=0, dy=0):
    for (x, y), c in layer.items():
        p = (x + dx, y + dy)
        if 0 <= p[0] < N and 0 <= p[1] < N:
            f[p] = c


def stamp(rows, pal, x0, y0, flip=False):
    """{(x, y): colour} of rows of letters with their top left at (x0, y0)."""
    out = {}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row[::-1] if flip else row):
            if ch not in '. ':
                out[(x0 + i, y0 + j)] = pal[ch]
    return out


def stroke(points, wide, tones):
    """A rounded limb through points, `wide` px across: tones (light, base, shade) from its upper
    left to its lower right."""
    out = {}
    r = wide / 2
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    for y in range(int(min(ys) - r - 1), int(max(ys) + r + 2)):
        for x in range(int(min(xs) - r - 1), int(max(xs) + r + 2)):
            best = None
            for (x0, y0), (x1, y1) in zip(points, points[1:]):
                ll = (x1 - x0) ** 2 + (y1 - y0) ** 2 or 1
                u = max(0, min(1, ((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / ll))
                px, py = x0 + u * (x1 - x0), y0 + u * (y1 - y0)
                d = math.hypot(x - px, y - py)
                if best is None or d < best[0]:
                    best = (d, (x - px) * 0.5 + (y - py) * 0.85)
            if best[0] <= r:
                s = best[1] / r
                out[(x, y)] = tones[0] if s < -0.45 else tones[2] if s > 0.45 else tones[1]
    return out


def rimmed(layer, dark):
    """The layer with a one-pixel dark outline round it."""
    out = dict(layer)
    for x, y in layer:
        for p in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if p not in layer:
                out[p] = dark
    return out


INK = '#38203A'
SKIN = ('#F2BC8C', '#DB9C6E', '#B67650')
BLUE = ('#86C8F4', '#4C98DC', '#3470B4')          # his shirt
KHAKI = ('#E8D4A4', '#CDB27C', '#A0865A')         # his shorts
SUNNY = ('#FFF08A', '#FFD034', '#E89C24')         # the child's shirt
DENIM = ('#6C80D0', '#4656A8', '#323C80')
SHOE = ('#FF8C7C', '#E8404C', '#AC2444')

FACE = {'o': INK, 'h': '#503030', 'H': '#8C5A40', 's': SKIN[1], 'S': SKIN[0], 'd': SKIN[2], 'b': '#6A4038',
        'm': '#A03C40', 'c': '#E8906C', 'e': '#2C1828', 'w': '#FFF6EC'}

DAD = [
    ".....oooooo.....",
    "...oohHHhhhoo...",
    "..ohHHhhHHhhho..",
    ".ohHhhhHHhhhhho.",
    ".ohhhhhhhhhhhho.",
    "ohhhSshhSssshhho",
    "ohhSSssSssssshho",
    "ohSSsssssssssdho",
    "odSSsssssssssddo",
    "odSSsssssssssddo",
    ".obSssssssssbbo.",
    ".obbssssssssbbo.",
    "..obbbssssbbbo..",
    "...obbbbbbbbo...",
    "....oooooooo....",
]
CHILD = [
    "...oooo.ooo..",
    "..ohHHhohHho.",
    ".ohHHhhhhhhho",
    "ohHhhhhhhhhho",
    "ohhhhSshhShho",
    "ohhSSsssSsdho",
    "ohSSssssssdho",
    "odSSsssssssdo",
    ".oSSssssssdo.",
    ".oSsssssssdo.",
    "..oSsssssdo..",
    "...ooooooo...",
]
EYES = {                      # each eye, two rows: his are wider than the child's
    True: {'shut': ["e..e", ".ee."], 'open': [".ee.", ".ee."], 'glad': [".ee.", "e..e"]},
    False: {'shut': ["e.e", ".e."], 'open': [".e.", ".e."], 'glad': [".e.", "e.e"]},
}


def head(rows, x, y, eyes, mouth, look=0, flip=False):
    """A head with its top left at (x, y). eyes: a pair of names from EYES, left and right as seen;
    mouth: 'small', 'smile' or 'none'; look: how many pixels the face turns to the right."""
    out = stamp(rows, FACE, x, y, flip)
    dad = rows is DAD
    left, right, top = (3, 9, 8) if dad else (2, 8, 6)
    for at, name in ((left, eyes[0]), (right, eyes[1])):
        for j, row in enumerate(EYES[dad][name]):
            for i, ch in enumerate(row):
                if ch == 'e':
                    out[(x + at + look + i, y + top + j)] = FACE['e']
    mid = x + (7 if dad else 5) + look
    my = y + (11 if dad else 9)
    for at in (left, right):                           # cheeks
        out[(x + at + look + (0 if at == left else 3 if dad else 2), y + top + 2)] = FACE['c']
    if mouth == 'small':
        out[(mid, my)] = out[(mid + 1, my)] = FACE['m']
    elif mouth == 'smile':
        for i in range(0, 2) if dad else range(-1, 2):
            out[(mid + i, my)] = FACE['m']
        for i in (-1, 2) if dad else (-2, 2):
            out[(mid + i, my - 1)] = FACE['m']
    return out


# ---- the drawing and the book

PAPER = {'w': '#FFFFFF', 'v': '#DCE4F0', 'y': '#FFC020', 'b': '#3C88E0', 'r': '#F08020', 'k': '#8A5038', 'g': '#4CB050',
         'o': INK}
DRAWING = [                   # the two of them hand in hand under a sun, both with two legs
    "ooooooooooooo",
    "oyywwwwwwwwvo",
    "oywkkkwwwwwvo",
    "owwkkkwwkkwvo",
    "owwbbbwwkkwvo",
    "owwbbbbrrrwvo",
    "owwbbbwwrrwvo",
    "owwbwbwwrrwvo",
    "ogggggggggggo",
    "ooooooooooooo",
]
BOOK = {'o': INK, 'c': '#9C5CC8', 'C': '#C48CEC', 'd': '#70389C', 'w': '#FFF8E4', 'b': '#3C88E0', 'y': '#FFC020'}
BOOK_ROWS = [                 # open, face down on his chest, with the corner of a drawing in it
    "....oo....ww.",
    "..ooCcooowby.",
    "ooCCCccccooyo",
    "oCCCCccccddoo",
    "oCCwwwccdddo.",
    "owwoooowwwwo.",
    "ooo....oooo..",
]


# ---- the story, in poses of two frames

POSES = FRAMES // 2
# pose: s asleep, p one eye open (a peep), a awake, j joy, h the hug, t tucking the drawing away, n nodding off
DAD_POSE = 'sss' + 'ssssss' + 'pp' + 'a' + 'jj' + 'e' + 'c' + 'hhhh' + 'l' + 'tn' + 's'
SWAY = (0, 1, 1, 0, -1, -1, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 1, 2, 0, -2, -1, 0, 1, 1)
# the child: pose -> (what, x)
CHILD_POSE = {3: ('tip', -7, 0), 4: ('tip', 1, 1), 5: ('tip', 9, 0), 6: ('tip', 17, 1), 7: ('tip', 24, 0),
              8: ('hide', 29, 0), 9: ('hide', 29, 0), 10: ('hide', 29, 0), 11: ('hide', 29, 0),
              12: ('show', 29, 0), 13: ('show', 29, 0), 14: ('give', 29, 0), 15: ('climb', 29, 0),
              20: ('stand', 29, 0), 21: ('run', 13, 0), 22: ('run', -2, 1)}


def child(what, x, step):
    """The child on their feet, the head's top left at x; their soles are on row 63 (the face's rows).
    Tiptoeing to the right with the drawing behind the back; or turned to him, hiding it, holding
    it up, offering both arms, climbing in; or running out to the left."""
    out = {}
    cx = x + 6
    y = 39
    if what == 'tip':
        y = 41 - step
        legs = ([[(cx - 1, y + 17), (cx - 4, y + 20)], [(cx + 1, y + 17), (cx + 4, y + 19), (cx + 4, y + 21)]] if step == 0 else
                [[(cx - 1, y + 17), (cx - 1, y + 21)], [(cx + 1, y + 17), (cx + 5, y + 17), (cx + 4, y + 20)]])
        paper = stamp(DRAWING, PAPER, cx - 15, y + 9)
        arm = [(cx - 3, y + 13), (cx - 6, y + 14)]
        fore = [(cx + 3, y + 13), (cx + 7, y + 11)]
        eyes, mouth, look, flip = ('open', 'open'), 'small', 1, False
    elif what == 'run':
        y = 41 - step
        legs = ([[(cx - 1, y + 16), (cx - 5, y + 18), (cx - 6, y + 21)], [(cx + 1, y + 16), (cx + 4, y + 19), (cx + 7, y + 18)]] if step == 0
                else [[(cx - 1, y + 16), (cx - 2, y + 21)], [(cx + 1, y + 16), (cx + 5, y + 17), (cx + 6, y + 20)]])
        paper = {}
        arm = [(cx - 3, y + 13), (cx - 7, y + 11)]
        fore = [(cx + 3, y + 13), (cx + 7, y + 14)]
        eyes, mouth, look, flip = ('glad', 'glad'), 'smile', 0, True
    else:
        legs = [[(cx - 2, y + 17), (cx - 2, y + 22)], [(cx + 2, y + 17), (cx + 2, y + 22)]]
        paper = {}
        arm, fore = [(cx - 3, y + 13), (cx - 5, y + 16)], [(cx + 3, y + 13), (cx + 5, y + 16)]
        eyes, mouth, look, flip = ('open', 'open'), 'smile', 0, True
        if what == 'hide':
            paper = stamp(DRAWING, PAPER, cx + 2, y + 10)
            arm, fore = [(cx - 3, y + 13), (cx - 5, y + 16)], [(cx + 3, y + 13), (cx + 5, y + 15)]
        elif what == 'show':
            arm, fore = [(cx - 4, y + 13), (cx - 8, y + 8), (cx - 7, y + 1)], [(cx + 4, y + 13), (cx + 8, y + 8), (cx + 7, y + 1)]
        elif what in ('give', 'climb'):
            arm, fore = [(cx - 4, y + 13), (cx - 9, y + 7)], [(cx + 4, y + 13), (cx + 9, y + 7)]
    if what == 'climb':
        y -= 6
        arm = [(cx - 3, y + 13), (cx - 10, y + 8)]
        fore = [(cx + 2, y + 13), (cx - 5, y + 12)]
        legs = [[(cx - 2, y + 17), (cx - 1, y + 23)], [(cx + 2, y + 16), (cx + 7, y + 15), (cx + 9, y + 18)]]
    if what in ('tip', 'hide'):
        out.update(paper)
    body = {}
    for leg in legs:
        body.update(stroke(leg, 2.9, SKIN))
        fx, fy = leg[-1]
        toe = 1.5 if what == 'tip' else -1.5
        body.update(stroke([(fx, fy + 1), (fx + toe, fy + 1)], 2.9, SHOE))
    body.update(stroke([(cx - 1.5, y + 16), (cx + 1.5, y + 16)], 5.2, DENIM))
    if what == 'tip':
        body.update(stroke(arm, 2.4, SKIN))
    body.update(stroke([(cx - 0.5, y + 12), (cx + 0.5, y + 14)], 7.6, SUNNY))
    if what != 'tip':
        body.update(stroke(arm, 2.6, SKIN))
        body.update(stroke(arm[:1] + [((arm[0][0] * 2 + arm[1][0]) / 3, (arm[0][1] * 2 + arm[1][1]) / 3)], 3.2, SUNNY))
    if what != 'hide':
        body.update(stroke(fore, 2.6, SKIN))
        body.update(stroke(fore[:1] + [((fore[0][0] * 2 + fore[1][0]) / 3, (fore[0][1] * 2 + fore[1][1]) / 3)], 3.2, SUNNY))
    out.update(rimmed(body, INK))
    if what == 'give':
        eyes = ('glad', 'glad')
    out.update(head(CHILD, x, y, eyes, mouth, look, flip))
    if what == 'show':
        out.update(stamp(DRAWING, PAPER, cx - 6, y - 10))
        for hx in (cx - 7, cx + 7):
            out.update(rimmed(stroke([(hx, y - 2), (hx, y - 1)], 2.0, SKIN), INK))
    return out


# ---- the hammock and the one who lies in it

ENDS = ((10, 32), (55, 32))
CREAM, CORAL = ('#FFF4D8', '#F2DEB4', '#D0B48C'), ('#FF9074', '#F0604C', '#C03C40')


def curve(x, depth, sway):
    """The hammock's edge at column x: a hanging curve `depth` px deep, its belly moved by sway."""
    (x0, y0), (x1, _) = ENDS
    u = (x - x0) / (x1 - x0)
    if not 0 <= u <= 1:
        return None
    u = u - sway / (x1 - x0) * 4 * u * (1 - u)
    v = 4 * u * (1 - u)
    return y0 + depth * v ** 0.8


def cloth(sway, near, low=0):
    """The far side of the hammock (near False), or the near side that holds him in front: broad
    stripes of coral and cream across it. low: how much deeper the weight of two pulls it."""
    out = {}
    for x in range(ENDS[0][0], ENDS[1][0] + 1):
        a, b, c = (curve(x, d, sway) for d in (6, 15 + low, 23 + low))
        lo, hi = (b, c) if near else (a, b + 1)
        lo, hi = int(round(lo)), int(round(hi))
        pal = CORAL if (x - sway) // 4 % 2 else CREAM
        for y in range(lo, hi + 1):
            out[(x, y)] = pal[2 if not near else 0 if y <= lo + 1 else 2 if y >= hi - 1 else 1]
    return out


def ropes():
    """Cords that fan from a ring at each trunk to the cloth's ends."""
    out = {}
    for side in (0, 1):
        x0, y0 = ((4, 29), (60, 29))[side]
        for tx, ty in ((ENDS[side][0], ENDS[side][1] + d) for d in (-1, 2)):
            for i in range(21):
                u = i / 20
                out[(int(round(x0 + (tx - x0) * u)), int(round(y0 + (ty - y0) * u)))] = '#FFF0C8' if ty < 33 else '#C8A878'
    return out


def dad(pose):
    """The father, lying with his head to the left, in the face's rows; the near side of the
    hammock is laid over him afterwards. Returns (what lies in the cloth, what hangs out over it)."""
    inside, over = {}, {}
    body = {}
    # the far leg, knee up, its foot on the cloth
    body.update(stroke([(40, 43), (47, 36), (52, 37)], 4.4, SKIN))
    body.update(stroke([(37, 44), (44, 39)], 6.0, KHAKI))
    body.update(stroke([(24, 42), (36, 45)], 10.0, BLUE))
    inside.update(rimmed(body, INK))
    # the near leg hangs over the edge
    leg = stroke([(43, 46), (46, 49), (46, 56)], 3.9, SKIN)
    leg.update(stroke([(46, 57), (49, 58)], 3.2, SKIN))
    leg.update(stroke([(40, 45), (44, 47)], 5.4, KHAKI))
    over.update(rimmed(leg, INK))

    def arm(points, hand=True):
        a = stroke(points, 3.2, SKIN)
        (x0, y0), (x1, y1) = points[:2]
        a.update(stroke([(x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2)], 4.4, BLUE))
        return rimmed(a, INK)
    eyes, mouth, look = ('shut', 'shut'), 'small', 0
    if pose in 'snp':
        inside.update(stamp(BOOK_ROWS, BOOK, 29, 34))
        inside.update(arm([(23, 41), (28, 44), (33, 42)]))
        if pose == 'p':
            eyes = ('shut', 'open')
    elif pose in 'aj':
        inside.update(arm([(23, 41), (28, 44), (33, 42)]))
        eyes, mouth, look = ('open', 'open'), 'small' if pose == 'a' else 'smile', 1
    elif pose == 'e':
        inside.update(arm([(25, 41), (30, 38), (34, 32)]))
        over.update(arm([(15, 42), (10, 41), (7, 37)]))
        eyes, mouth, look = ('glad', 'glad'), 'smile', 1
    elif pose == 'c':
        over.update(stamp(DRAWING, PAPER, 42, 28))
        eyes, mouth, look = ('glad', 'glad'), 'smile', 1
    elif pose == 'h':
        over.update(stamp(DRAWING, PAPER, 42, 28))
        eyes, mouth, look = ('glad', 'glad'), 'smile', 1
    elif pose in 'lt':
        inside.update(stamp(DRAWING, PAPER, 29, 30 if pose == 'l' else 32))
        inside.update(arm([(23, 41), (28, 44), (32, 40)]))
        if pose == 't':
            inside.update(stamp(BOOK_ROWS, BOOK, 29, 37))
        eyes, mouth, look = (('open', 'open') if pose == 'l' else ('shut', 'shut')), 'smile', 1
    inside.update(stroke([(13, 39), (19, 41)], 6, ('#FFFFFF', '#E8ECF8', '#B4BCD8')))
    inside.update(head(DAD, 12, 28, eyes, mouth, look))
    if pose == 'h':                        # the child lies on his chest, cheek to cheek, his arm round them
        kid = stroke([(43, 40), (48, 42)], 3.4, SKIN)
        kid.update(stroke([(49, 42), (50, 40)], 3.4, SHOE))
        kid.update(stroke([(41, 40), (43, 41)], 6.6, DENIM))
        kid.update(stroke([(32, 41), (38, 40)], 8.4, SUNNY))
        inside.update(rimmed(kid, INK))
        inside.update(head(CHILD, 27, 29, ('glad', 'glad'), 'smile', 0, True))
        inside.update(arm([(24, 45), (31, 46), (37, 43)]))
    return inside, over


# ---- the yard

def blobs(seed, spots, tones):
    """Leaves in round clumps (x, y, radius), back to front: each lit on its upper left, with small
    leaves picked out in the next tone up. tones: dark .. light."""
    rnd = random.Random(seed)
    out = {}
    for cx, cy, r in spots:
        clump = {}
        for y in range(int(cy - r - 1), int(cy + r + 2)):
            for x in range(int(cx - r - 1), int(cx + r + 2)):
                d = math.hypot(x - cx, y - cy)
                if d <= r + 0.5 * math.sin(math.atan2(y - cy, x - cx) * 5 + cx):
                    s = ((x - cx) * 0.55 + (y - cy) * 0.85) / r
                    clump[(x, y)] = 2 if s < -0.25 else 1 if s < 0.4 else 0
        for _ in range(int(r * r * 0.42)):
            a, q = rnd.uniform(0, 6.28), r * math.sqrt(rnd.random()) * 0.95
            x, y = int(round(cx + q * math.cos(a))), int(round(cy + q * math.sin(a)))
            if (x, y) in clump:
                t = min(3, clump[(x, y)] + 1)
                for p in ((x, y), (x + 1, y), (x, y + 1)):
                    if p in clump:
                        clump[p] = t
        out.update({p: tones[t] for p, t in clump.items()})
    return out


CANOPY = ('#2C7448', '#459A48', '#70BE4C', '#B4DE5C')
HEDGE = ('#4C9C5C', '#68B45C', '#8ECA64', '#B8DE78')
GRASS = ('#58A848', '#74C04C', '#94D254', '#CDE868')
BARK = ('#C08C5C', '#946444', '#6C4438', '#4C3034')


def trunk(x0, x1, top, foot):
    """A trunk lit from its left, with long bark marks and a flared foot."""
    out = {}
    for y in range(top, foot + 1):
        flare = max(0, 3 - (foot - y)) if y > foot - 3 else 0
        for x in range(x0 - flare, x1 + flare + 1):
            t = (x - x0) / (x1 - x0)
            c = 0 if t < 0.22 else 1 if t < 0.62 else 2
            if (x * 5 + y // 5 * 3) % 7 == 0 and y % 5 < 3:
                c = min(3, c + 1)
            out[(x, y)] = BARK[c]
    return out


GRILL = ('#A4B4D4', '#5C6C98', '#3C4670', '#282C50')


def grill(cx, y):
    """A round kettle grill, its lid on, on three splayed legs; (cx, y): the middle of its rim."""
    out = {}
    for a, b in (((cx - 3, y + 6), (cx - 5, y + 15)), ((cx + 3, y + 6), (cx + 5, y + 15)), ((cx, y + 6), (cx + 1, y + 13))):
        out.update(stroke([a, b], 1.4, (GRILL[1], GRILL[1], GRILL[2])))
    kettle = {}
    for j in range(-7, 8):
        for i in range(-7, 8):
            if (i / 6.6) ** 2 + (j / (6.4 if j < 0 else 6.6)) ** 2 <= 1:
                s = i * 0.6 + j * 0.8
                kettle[(cx + i, y + j)] = GRILL[1] if s < -1 else GRILL[2]
    for p in ((-4, -3), (-3, -4), (-4, -2), (-2, -5)):
        kettle[(cx + p[0], y + p[1])] = GRILL[0]
    out.update(rimmed(kettle, GRILL[3]))
    for i in range(-7, 8):
        out[(cx + i, y)] = '#D8DCEC' if i < 1 else '#A8B0CC'
    for i in (-1, 0, 1):                                   # the lid's wooden handle
        out[(cx + i, y - 8)] = '#D08848'
        out[(cx + i, y - 7)] = GRILL[3]
    return out


RADIO = {'o': '#5A2430', 'r': '#D8503C', 'R': '#F48460', 'd': '#A83438', 'g': '#F8E0A8', 'G': '#C8A068', 'k': '#6C4838',
         'y': '#FFD860', 'a': '#E8ECF4', 'w': '#D8A868', 'W': '#F0C888', 'x': '#8C5C3C'}
RADIO_ROWS = [
    "..........a..",
    ".........a...",
    "...ooooooa...",
    "..o.....ao...",
    ".ooooooooooo.",
    "oRRRRRRRRRRro",
    "oRGgGgGryyyro",
    "oRgGgGgrykyro",
    "oRGgGgGrrrrdo",
    "orrrrrrrddddo",
    ".ooooooooooo.",
    "WWWWWWWWWWWWx",
    "wwwwwwwwwwwwx",
    "xxxxxxxxxxxxx",
    "WWWWWWWWWWWWx",
    "wwwwwwwwwwwwx",
    "xxxxxxxxxxxxx",
]


def ground(x, y, top):
    """Mown grass, lighter far off, with small tufts."""
    t = (y - top) / (N - top)
    c = mix('#C6E062', '#62B04C', min(1, t * 1.2))
    if (x * 7 + y * 13) % 23 == 0 or (x * 7 + (y + 1) * 13) % 23 == 0:
        c = mix(c, '#3C9048', 0.30)
    return c


_YARD = {}


def yard(art):
    """Everything that keeps still behind the hammock."""
    if art in _YARD:
        return _YARD[art]
    up = UP[art]
    f = {(x, y): sky(y) for y in range(N) for x in range(N)}
    top = 41 + up
    for y in range(top, N):
        for x in range(N):
            f[(x, y)] = ground(x, y, top)
    far = [(x, y + up, r) for x, y, r in ((2, 33, 9), (62, 33, 9), (12, 36, 7), (52, 36, 7), (22, 37, 7), (42, 37, 7), (32, 38, 7))]
    put(f, {p: c for p, c in blobs(5, far, HEDGE).items() if p[1] <= top})
    for x in range(N):
        f[(x, top + 1)] = mix(f[(x, top + 1)], '#2C7448', 0.45)
        f[(x, top + 2)] = mix(f[(x, top + 2)], '#2C7448', 0.25)
    # long shadows, down and to the right: the left trunk's, the hammock's, the grill's
    for y in range(top + 3, N):
        for x in range(N):
            d = y - (51 + up)
            dark = (d > 0 and 5 + 1.6 * d < x < 12 + 1.9 * d) or ((x - 35) / 22) ** 2 + ((y - 60 - up) / 2.6) ** 2 <= 1 or ((x - 60) / 7) ** 2 + ((y - 63 - up) / 1.6) ** 2 <= 1
            if dark:
                f[(x, y)] = mix(f[(x, y)], '#24705C', 0.42)
    for x, y, c in ((24, 61, 'w'), (3, 65, 'y'), (12, 67, 'w'), (39, 66, 'y'), (60, 66, 'w'), (51, 67, 'y')):   # small flowers
        put(f, stamp(["aa", "ab"], {'a': '#FFFFFF' if c == 'w' else '#FFD850', 'b': '#F0B440' if c == 'w' else '#E89830'}, x, y + up))
    put(f, trunk(0, 5, 0, 51 + up))
    put(f, trunk(59, 65, 0, 51 + up))
    if art:
        put(f, blobs(11, [(30, -2, 9), (44, -1, 8), (16, 0, 9), (2, 10, 9), (61, 11, 8), (52, 4, 8), (9, 4, 9), (24, 3, 7),
                          (38, 2, 7), (0, 2, 8), (63, 2, 8)], CANOPY))
    else:
        put(f, {p: c for p, c in blobs(11, [(0, 17, 7), (63, 18, 6), (2, 10, 7), (62, 11, 7), (1, 2, 8), (62, 3, 8)],
                                       CANOPY).items() if not 10 <= p[0] <= 54})
    _YARD[art] = f
    return f


# the patches of sun that fall through the leaves: x, y, half width, half height, phase
DAPPLES = ((26, 56, 4.0, 1.1, 0.0), (42, 59, 4.0, 1.1, 0.3), (30, 62, 5.0, 1.2, 0.6), (52, 61, 3.4, 1.0, 0.8), (14, 61, 3.6, 1.1, 0.45),
           (33, 55, 3.0, 0.9, 0.15), (50, 53, 3.0, 0.9, 0.5))


def dapples(f, k, art):
    for x0, y0, rx, ry, ph in DAPPLES:
        w = math.sin(2 * math.pi * (k / FRAMES + ph))
        cx, cy = x0 + 1.4 * w, y0 + UP[art]
        for y in range(int(cy - 3), int(cy + 4)):
            for x in range(int(cx - 8), int(cx + 9)):
                d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
                if d < 1.3 and (x, y) in f:
                    f[(x, y)] = mix(f[(x, y)], '#F4F08C', 0.42 * min(1, max(0, (1.3 - d) / 0.5)))


def smoke(f, k, art, x0, low, high):
    """One slow wave of smoke a loop climbs from the lid: at each row it thickens and thins once."""
    for y in range(max(0, high), low + 1):
        u = (low - y) / (low - high)
        mid = x0 + 1.6 * math.sin(u * 7.0 + 0.6)
        wide = 1.3 + 1.9 * u
        wave = 0.5 + 0.5 * math.cos(2 * math.pi * (k / FRAMES - u * 1.25))
        for x in range(int(mid - 5), int(mid + 6)):
            side = 1 - ((x - mid) / wide) ** 2
            if side > 0 and (x, y) in f and (art or not near_calm(x, y)):
                a = (0.16 + 0.56 * wave) * min(1, side * 1.6) * min(1, (1 - u) * 2.2)
                f[(x, y)] = mix(f[(x, y)], '#ECEBEE', round(a * 12) / 12)


ARCS = (((0, 0), (1, 1), (1, 2), (0, 3)), ((2, -2), (3, -1), (4, 0), (4, 1), (4, 2), (4, 3), (3, 4), (2, 5)))


def sound(f, k, x0, y0):
    """The radio's curved sound lines: each swells once and fades, the inner one first."""
    for n, cells in enumerate(ARCS):
        a = max(0, math.sin(2 * math.pi * (2 * k / FRAMES - 0.16 * n)))
        a = 0.5 + 0.45 * a
        for x, y in cells:
            p = (x0 + x, y0 + y)
            f[p] = mix(f[p], '#FFFBE0', round(a * 10) / 10)


def picture(art, k):
    up = UP[art]
    pose = k // 2
    f = dict(yard(art))
    dapples(f, k, art)
    put(f, stamp(RADIO_ROWS, RADIO, 1, 46), 0, up)
    sound(f, k, 16, 51 + up)
    put(f, grill(57, 48), 0, up)
    smoke(f, k, art, 58 if art else 60, 38 + up, 8 + up)
    sway, who = SWAY[pose], DAD_POSE[pose]
    low = 1 if who in 'hc' else 0
    put(f, ropes(), 0, up)
    put(f, rimmed({**cloth(sway, False, low), **cloth(sway, True, low)}, '#7C3040'), 0, up)
    inside, over = dad(who)
    put(f, inside, sway, up + low)
    put(f, cloth(sway, True, low), 0, up)
    put(f, over, sway, up + low)
    if pose in CHILD_POSE:
        put(f, child(*CHILD_POSE[pose]), 0, up)
    return {p: c.upper() for p, c in f.items()}


_FITTED = {}


def all_frames():
    """Both versions' frames, fitted to one set of colours."""
    if not _FITTED:
        for art in (False, True):
            _FITTED[art] = [picture(art, k) for k in range(FRAMES)]
        fit_palette(_FITTED[False] + _FITTED[True], 236, keep={sky(y) for y in range(32)})
    return _FITTED


# ---- composed frames into a version (from carp_streamers.py)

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
    """The face's backdrop is the sky over the whole panel (the clock's space shows only it);
    everything else is pressed over it. The art version has no backdrop."""
    frames = all_frames()[v.art]
    if not v.art:
        for y in range(N):
            for x in range(N):
                v.back.put(x, y, C(sky(y)))
                if paint_kit.in_calm(x, y):
                    assert all(f[(x, y)] == sky(y) for f in frames), (x, y)
    press(v, frames, name='visit')


# ---- checks (from carp_streamers.py)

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
    how many are over MAX_HZ, and the biggest share of the panel that jumps 20 L* one way in a step."""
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
    jumps = [float((way * (L[(k + 1) % n] - L[k]) >= 20).mean()) for k in range(n) for way in (1, -1)]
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
    """The clock's and the date's lowest contrast with the rows of sky behind them."""
    return tuple(min(contrast(rgb(t), rgb(sky(y))) for y in rows) for t, rows in zip(text, (range(5, 15), range(17, 25))))


def build(n=FRAMES, speed_ms=SPEED):
    bg = sky(0)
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
              f"biggest step {100 * r['step']:.1f}% of the panel changes, {100 * r['flash']:.1f}% jumps 20 L* one way")
        if r['over']:
            found.append(f"{name}: {r['over']} px blink faster than {MAX_HZ:g} Hz")
        if r['flash'] > FLASH_SHARE:
            found.append(f"{name}: {100 * r['flash']:.0f}% of the panel jumps in one step (a flash)")
        fl = flicker_report(sc, fr)
        if fl:
            worst = min(fl, key=fl.get)
            found.append(f'{name}: {len(fl)} px flicker on-off-on in under {FLICKER_SECONDS:g} s, worst {worst}')
        print(f'{name} flicker:', f'{len(fl)} px' if fl else 'none')
    print('fathers day checks:', found or 'clean')
    return path, problems + found, code


# ---- review views (from carp_streamers.py)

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


KEYS = (0, 10, 18, 24, 28, 30, 34, 44)


def review():
    out = [key_frames(KEYS, 'face'), key_frames(KEYS, 'art'), seam_view('face'), seam_view('art'),
           every_frame('face'), every_frame('art'), panel_view((0, 14, 28))]
    print('review:', ', '.join(out))
    return out


if __name__ == '__main__':
    _, problems, code = build()
    review()
    finish(problems, code)
