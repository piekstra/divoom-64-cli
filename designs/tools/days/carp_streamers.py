"""carp-streamers: Carp Streamers, Days to Mark (Children's Day in Japan, 5 May).

Koinobori: carp sewn of cloth, open at the mouth like a windsock, flown from a tall pole. Three
fly here, the largest on top: black, red and blue, under a streamer of five colours and a golden
pinwheel, over the curved ridge of a dark tiled roof with a bank of purple irises at the corner.
The sky is a clear May blue. No crest, flag, lettering or people.

The loop (48 frames at 200 ms, 9.6 s) is one gust. The carp hang half slack, their tails
swaying. The wind comes: they fill from the mouth to the tail, rise to level and ripple in one
long wave, the pinwheel turns and three leaves blow past; then the wind drops and they sink
back to where they began.

A carp is a flat piece of cloth in its own pixels (`cloth`: columns from the mouth, rows from its middle)
hung column by column on a curve (`hang`), so scales, eye and fins move in whole pixels with the
cloth and no edge is blurred. The wave makes three rounds a loop, 3.2 s each, all through the
loop; only its size changes, so it never jumps. Scales are close in tone to the cloth, and every
shape has a solid outline.

The face leaves x 12-52, y 4-24 as plain sky, with the pole and pinwheel in the left column and
the two larger carp below the date; the streamer, which would fly through the clock, is only in
the art version, with the third carp. Frames are composed whole, fitted to one palette and
calmed, then pressed into a still scene and one moving layer. The checks, press() and the review
views are copied from earth_day.py and calm() from cave_explorer.py (this series has no kit).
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
from night_kit import rgb, contrast, fit_palette  # noqa: E402
from landkit import DESIGNS  # noqa: E402
from lib import render_frames  # noqa: E402
import paint_kit  # noqa: E402
from paint_kit import N, CALM, C, near_calm, finish, stops_colour  # noqa: E402

SLUG = 'carp-streamers'
FRAMES = 48
SPEED = 200
META = {"title": "Carp Streamers", "category": "holiday",
        "description": "Carp streamers fill with the wind and swim above a tiled roof on a clear May day. "
                       "#koinobori #childrensday #pixelart"}

# Clock in deep navy, date in plum, on a pale May blue.
TEXT = ('#10245C', '#641244')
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


# ---- the wind

RISE, FALL = 6, 26             # the frames the gust reaches the mouths and leaves them
WAVES = 3                      # rounds of the wave in a loop


def wind(k, late=0.0):
    """How full the cloth is, 0 (half slack) to 1 (level), at frame k for a place the wind reaches
    `late` frames after the mouth of the first carp."""
    return max(ease((j - RISE - late) / 13) * (1 - ease((j - FALL - late) / 14)) for j in (k, k + FRAMES))


# ---- sky, hills, cloud

SKY = [(0, '#66BBF0'), (24, '#92D2F5'), (46, '#C4E9F6'), (63, '#DDF3EE')]


def puffs(shape, light='#FFFFFF', shade='#DCEEFA'):
    """A soft cloud: the union of some discs (x, y, r) above a flat foot, lit from above."""
    foot = max(y for _, y, _ in shape)
    pts = {(x, y) for y in range(N) for x in range(-6, N + 6)
           if y <= foot and any((x - a) ** 2 + (y - b) ** 2 <= r * r for a, b, r in shape)}
    out = {}
    for x, y in pts:
        down = next(i for i in range(1, 20) if (x, y + i) not in pts)
        up = next(i for i in range(1, 20) if (x, y - i) not in pts)
        out[(x, y)] = shade if down <= 2 and up > 1 else light
    return out


CLOUDS = {False: [[(52, 48, 2.5), (56, 47, 4.3), (62, 47, 5.4)]],
          True: [[(45, 9, 2.4), (49, 8, 4.3), (55, 7, 5.3), (61, 9, 3.4)],
                 [(50, 41, 2.4), (54, 40, 4.3), (60, 39, 5.4), (64, 41, 3)]]}


def hills(f, art):
    low = 0 if art else 4
    for x in range(N):
        far = 48 + low - 2.6 * math.sin((x - 18) / 11.0) - 1.2 * math.sin(x / 5.0 + 1)
        near = 53 + low - 2.4 * math.sin((x - 30) / 12.0)
        for y in range(N):
            if y >= near:
                f[(x, y)] = '#9AD47C' if y < near + 1 else '#78BF6C'
            elif y >= far:
                f[(x, y)] = '#B4E0C0' if y < far + 1 else '#9CD2B2'


# ---- the roof

ROOF_END = {False: 44, True: 44}       # the column where the ridge ends


def ridge_y(x, art):
    """The top of the ridge: it sags a little in the middle and lifts toward its end."""
    end = ROOF_END[art]
    u = (end - x) / end
    return (55 if art else 60) - (3.4 if art else 2.6) * max(0.0, 1 - u * 2.2) ** 1.6 - 0.9 * u * u


# The round tile at the ridge's end, quite plain
END_TILE = ["..ooooo..", ".oLLLLLo.", "oLLkkkDDo", "oLkmmmkDo", "oLkmmmkDo", "oLkmmmkDo", "oLDkkkDDo", ".oDDDDDo.",
            "..ooooo.."]


def roof(art):
    """A dark grey tiled roof seen from the side: a ridge of stacked tiles with a plain round tile at
    its end, and the slope below in ribs of round tiles."""
    end = ROOF_END[art]
    out = {}
    for x in range(0, N):
        top = int(round(ridge_y(min(x, end), art)))
        eave = end + 1 if x <= end else None
        if eave is None:                        # the gable's edge goes down to the right
            start = top + 5 + int((x - end) * 1.2)
            for y in range(start, N):
                out[(x, y)] = '#8C95A8' if y == start else '#5A6274' if y == start + 1 else '#363B4A'
            continue
        for y in range(top + 5, N):
            rib = (x + (y - top) // 6) % 5
            c = ('#7C8598', '#666E82', '#4C5366', '#333847', '#414758')[rib]
            if (y - top - 5) % 4 == 3:          # the lip of each course of tiles
                c = ('#959EB0', '#7C8598', '#5A6274', '#282C39', '#4C5366')[rib]
            out[(x, y)] = c
        for j, c in enumerate(('#A2ABBD', '#6D7589', '#3B4050', '#7C8598', '#2A2E3B')):
            out[(x, top + j)] = c
    top = int(round(ridge_y(end, art))) - 2
    for j, row in enumerate(END_TILE):
        for i, ch in enumerate(row):
            if ch != '.':
                out[(end - 4 + i, top + j)] = {'o': '#2A2E3B', 'L': '#A2ABBD', 'D': '#5A6274', 'k': '#3B4050',
                                               'm': '#7C8598'}[ch]
    return {p: c for p, c in out.items() if 0 <= p[0] < N and 0 <= p[1] < N}


# ---- irises

# One flower in bloom: p its petals, l their lit edge, d their shade, y the yellow mark on each fall
IRIS = ["...l...", "..lpd..", ".l.p.d.", ".lppdd.", "lppypdd", "lpydypd", "lp...pd", ".l.p.d."]
BUD = [".l.", "lpd", "lpd", ".g."]
IRIS_COLOURS = {'l': '#B48CF4', 'p': '#8048D0', 'd': '#5A2CA4', 'y': '#FFE070', 'g': '#4CA850'}
# the bank: flowers (x of the stem, top row), buds, and leaves (x at the foot, top row, how far the tip leans)
BANK = {False: {'flowers': [(60, 48), (54, 55)], 'buds': [(56, 49)],
                'leaves': [(50, 57, -1), (52, 52, 1), (55, 55, -1), (57, 52, 1), (59, 56, -1), (62, 50, 1), (63, 56, 0)]},
        True: {'flowers': [(59, 43), (52, 51), (60, 54)], 'buds': [(55, 45)],
               'leaves': [(49, 56, -1), (51, 50, -1), (54, 49, 1), (56, 51, -1), (58, 47, 1), (61, 49, 1), (63, 52, 0)]}}


def irises(f, art):
    """A bank of purple irises among their sword leaves, in the corner nearest us."""
    bank = BANK[art]
    for n, (x0, top, lean) in enumerate(bank['leaves']):
        for y in range(top, N):
            u = (N - y) / (N - top)
            x = x0 + int(round(lean * 2.2 * u * u))
            f[(x, y)] = '#8CDC5C' if n % 2 else '#4CA850'
            if u < 0.8:
                f[(x + 1, y)] = '#4CA850' if n % 2 else '#2E7E46'
    for rows, places in ((BUD, bank['buds']), (IRIS, bank['flowers'])):
        for x, y0 in places:
            for y in range(y0 + len(rows) - 2, N):
                f[(x, y)] = '#3C9448'
            for j, row in enumerate(rows):
                for i, ch in enumerate(row):
                    if ch != '.':
                        f[(x - len(row) // 2 + i, y0 + j)] = IRIS_COLOURS[ch]


# ---- the pole and the pinwheel

POLE = {False: (5, 6), True: (6, 5)}             # the pinwheel's hub


def pole(f, art):
    x, y0 = POLE[art]
    for y in range(y0, N):
        f[(x, y)] = '#F2E2BC'
        f[(x + 1, y)] = '#9C7650'


# The pinwheel: a round golden wheel of six plain swept vanes, light on deep gold, in three poses,
# each a third of the way from one vane to the next. Six, not four: a wheel of four swept arms
# would look like an emblem. A, light gold; b, deep gold; h, the hub.
WHEEL = [
    ["..bbAAA..", ".AAbAAbb.", "AAAbAbbbA", "bbAbAAAAA", "AbbbhbbbA", "AAAAAbAbb", "AbbbAbAAA", ".bbAAbAA.", "..AAAbb.."],
    ["..AAbbA..", ".bAAbAAA.", "AbAAbAbbb", "AbbAAbbbA", "AAAbhbAAA", "AbbbAAbbA", "bbbAbAAbA", ".AAAbAAb.", "..AbbAA.."],
    ["..bAAAb..", ".AbAAbbA.", "AAbAbbAAA", "bAAbbAbbb", "bbAAhAAbb", "bbbAbbAAb", "AAAbbAbAA", ".AbbAAbA.", "..bAAAb.."],
]
WHEEL_COLOURS = {'A': '#FFE06C', 'b': '#EAA83E', 'h': '#FFF8D8'}


def wheel_pose(k):
    """It stands, turns with the gust (each pose held two frames, the first and last longer), stands."""
    turns = [(12, 1), (15, 2), (17, 0), (19, 1), (21, 2), (23, 0), (25, 1), (27, 2), (29, 0), (32, 1), (35, 2), (39, 0)]
    return ([0] + [p for f, p in turns if f <= k])[-1]


def wheel(f, art, k):
    hx, hy = POLE[art]
    for j, row in enumerate(WHEEL[wheel_pose(k)]):
        for i, ch in enumerate(row):
            if ch != '.':
                f[(hx - 4 + i, hy - 4 + j)] = WHEEL_COLOURS[ch]


# ---- cloth on a curve

def hang(length, k, late, sway, droop, level, phase):
    """The curve a streamer of `length` hangs on at frame k: for each column from its mouth, (s, the
    distance along the cloth; y below the mouth; how full it is there)."""
    out = {}
    x = y = 0.0
    step = 0.25
    s = 0.0
    while s <= length:
        u = s / length
        full = wind(k, late + 5 * u)
        slack = math.radians(droop[0] + (droop[1] - droop[0]) * u)
        flat = math.radians(level)
        a = slack + (flat - slack) * full
        size = (sway[0] + (sway[1] - sway[0]) * full) * min(1.0, 1.4 * max(0.0, u - 0.12)) ** 1.2
        wave = size * math.sin(2 * math.pi * (WAVES * k / FRAMES - s / 30.0 + phase))
        col = int(round(x))
        if col not in out:
            out[col] = (s, y + wave, full)
        x += step * math.cos(a)
        y += step * math.sin(a)
        s += step
    return out


# Each carp's cloth: o outline, b cloth, d the edge of a scale, p the pale belly, f fin, g the fin's
# ribs, c the gold band behind the head, w white, e the eye, i the inside of the mouth
CLOTH = {
    'black': {'i': '#4A4658', 'o': '#14151F', 'b': '#2C3042', 'd': '#565E7C', 'p': '#F0EADC',
              'f': '#8C92A8', 'g': '#5C6278', 'w': '#FFFFFF', 'e': '#14151F', 'c': '#F4C24C'},
    'red': {'i': '#8E2436', 'o': '#98202E', 'b': '#E8442F', 'd': '#B4242C', 'p': '#FFE9D2',
            'f': '#FFA860', 'g': '#E2703C', 'w': '#FFFFFF', 'e': '#2A1020', 'c': '#FFD25C'},
    'blue': {'i': '#1C3A86', 'o': '#1C3A90', 'b': '#2E66D2', 'd': '#1E449E', 'p': '#EAF4FF',
             'f': '#7CC0F4', 'g': '#4C90D8', 'w': '#FFFFFF', 'e': '#101C48', 'c': '#FFD25C'},
}


def half_height(u, h):
    """Half the cloth's height at u along it: a tube, narrowing to the root of a tail that spreads."""
    if u < 0.2:
        return h * (0.86 + 0.14 * math.sin(math.pi / 2 * u / 0.2))
    if u < 0.8:
        return h * (1 - 0.36 * ease((u - 0.2) / 0.6))
    return h * (0.64 + 0.42 * ((u - 0.8) / 0.2))


def cloth(col, u, row, top, bot, length, h):
    """The cloth's mark at column col (u along it), row from its middle, between the rows top and bot."""
    if u > 0.8:                                               # the tail: ribs spreading from its root
        notch = (u - 0.88) / 0.12 * h * 0.6
        if abs(row) < notch - 0.5:
            return None
        if abs(row) < notch + 0.5 or row <= top or row >= bot or u > 0.985:
            return 'o'
        return 'g' if int(round(abs(row) * 2 - (u - 0.8) * 10)) % 4 == 0 else 'f'
    if row <= top or row >= bot:
        return 'o'
    gill = 2.35 * h - 0.10 * row * row
    if col < gill:
        return 'p' if row > h * 0.5 else 'b'
    if col < gill + 1:
        return 'c'
    if row >= bot - (2 if u < 0.6 else 1):
        return 'p'
    return scale(col, row, 5 if h > 4 else 4)


def scale(col, row, wide):
    """Rows of round scales, each with its edge toward the tail, every other column set half way down."""
    n, i = divmod(col, wide)
    j = (row + 2 * (n % 2)) % 4
    if (j in (1, 2) and i == wide - 1) or (j in (0, 3) and i == wide - 2):
        return 'd'
    return 'b'


# The eye, a round stamp that keeps its shape however the cloth hangs
EYES = {5: [".www.", "weeew", "weeew", "weeew", ".www."], 4: [".ww.", "weew", "weew", ".ww."],
        6: [".wwww.", "wweeww", "weeeew", "weeeew", "wweeww", ".wwww."]}


def carp(f, hook, length, h, colours, k, late, phase, droop):
    """A cloth carp flying from its mouth, at hook, to the right."""
    pal = CLOTH[colours]
    hx, hy = hook
    line = hang(length, k, late, (0.6, 1.5), droop, 1.5, phase)
    px = {}
    for col, (s, y, full) in line.items():
        u = s / length
        thin = 1 - 0.24 * (1 - full) * min(1, u * 3)          # slack cloth falls in
        half = half_height(u, h) * thin
        top, bot = int(round(hy + y - half)), int(round(hy + y + half))
        axis = int(round(hy + y))
        back = belly = 0
        if 0.34 < u < 0.62:                                   # the fin on its back, swept to the tail
            back = int(round((2 if h > 5 else 1.5) * min(1, (u - 0.3) / 0.1) * (1 if u < 0.55 else 0.6)))
        if 0.5 < u < 0.62:
            belly = int(round(h * 0.42 * min(1, (u - 0.46) / 0.1)))
        for j in range(1, back + 1):
            px[(hx + col, top - j)] = pal['o' if j == back else 'g' if col % 3 == 0 else 'f']
        for j in range(1, belly + 1):
            px[(hx + col, bot + j)] = pal['o' if j == belly else 'f']
        for row in range(top, bot + 1):
            ch = cloth(col, u, row - axis, top - axis, bot - axis, length, h)
            if ch:
                px[(hx + col, row)] = pal[ch]
    for x, y in [(x + 1, y) for x, y in px if (x + 1, y) not in px and (x + 2, y) in px]:
        px[(x, y)] = pal['o']                                 # no pinholes where the tail forks
    # the fin at its side
    for i in range(int(h * 1.1)):
        col = int(round(h * 2.35)) + i
        if col in line:
            s, y, full = line[col]
            for j in range(int(i * 0.5) + 1):
                px[(hx + col, int(round(hy + y + h * 0.28)) + j)] = pal['g' if j == int(i * 0.5) else 'f']
    eye = EYES[6 if h > 5 else 5 if h > 4 else 4]
    ex = int(round(h * 0.72)) + 1
    ey = int(round(hy + line[ex + 2][1])) - len(eye) // 2 - (1 if h > 4 else 0)
    for j, row in enumerate(eye):
        for i, ch in enumerate(row):
            if ch != '.':
                px[(hx + ex + i, ey + j)] = pal[ch]
    # the ring that holds the mouth open, seen a little from the front
    r = h * 0.9
    for y in range(int(-r - 1), int(r + 2)):
        for x in range(-2, 2):
            d = math.hypot((x + 0.5) / 2.0, y / r)
            if d <= 1.04:
                inside = math.hypot((x + 0.5) / 1.1, y / (r - 1)) <= 1
                px[(hx + x, hy + y)] = pal['i'] if inside else pal['w']
    for p, c in px.items():
        f[p] = c


def bridle(f, pole_x, hook, h):
    """The cords from the ring to the pole."""
    hx, hy = hook
    for y in (hy - int(h * 0.6), hy + int(h * 0.6)):
        for x in range(pole_x + 2, hx - 1):
            f[(x, y if x > pole_x + 2 else y + (1 if y < hy else -1))] = '#7A6A5C'


# The five-coloured streamer, top ribbon first: (colour, how long)
RIBBONS = [('#3CAA54', 27), ('#E2402F', 30), ('#FFD24A', 28), ('#FFFFFF', 31), ('#3A3A94', 28)]


def streamer(f, hook, k):
    """The streamer of five ribbons on its ring, which the wind reaches first."""
    hx, hy = hook
    line = hang(31, k, -2, (0.4, 1.0), (5, 13), 0.0, 0.5)
    for col, (s, y, full) in line.items():
        for j, (c, long) in enumerate(RIBBONS):
            if s <= long:
                f[(hx + col, hy - 2 + j + int(round(y)))] = c
    for j in range(-3, 4):
        f[(hx, hy + j)] = '#B07A2C'


# ---- leaves on the wind, beyond the carp: (first frame, row it starts on, how far it rises, its bob)

BLOWN = {False: [(13, 46, 6, 1.5), (17, 56, 12, 1.5), (21, 42, 12, 1.0)],
         True: [(13, 29, 6, 1.5), (17, 52, 12, 1.5), (21, 18, 10, 1.0)]}
LEAF = [["..l", "lgg", "gd."], ["lg.", ".gd", "..d"]]
LEAF_COLOURS = {'g': '#4CB048', 'l': '#9CE45C', 'd': '#2E8A40'}


def blown(f, art, k):
    """Three leaves that cross with the gust, left to right."""
    for start, row, rise, bob in BLOWN[art]:
        i = k - start
        if 0 <= i < 18:
            x = -2 + i * 4
            y = int(round(row - rise * i / 17 + bob * math.sin(i * 0.8)))
            for b, line in enumerate(LEAF[i // 4 % 2]):
                for a, ch in enumerate(line):
                    if ch != '.':
                        f[(x + a, y + b)] = LEAF_COLOURS[ch]


# ---- the picture

# (colours, the mouth's place, length, half its height, frames after the first carp, phase, droop)
CARP = {
    False: [('red', (10, 49), 37, 4.5, 2, 0.65, (3, 14)), ('black', (10, 36), 46, 5.4, 0, 0.45, (5, 18))],
    True: [('blue', (11, 48), 28, 3.5, 4, 0.85, (5, 18)), ('red', (11, 36), 34, 4.4, 2, 0.65, (6, 19)),
           ('black', (11, 22), 42, 5.4, 0, 0.45, (7, 18))],
}


def distance(art):
    f = {(x, y): stops_colour(SKY, y) for y in range(N) for x in range(N)}
    for shape in CLOUDS[art]:
        f.update(puffs(shape))
    hills(f, art)
    return f


def frames_of(art):
    far = distance(art)
    front = roof(art)
    irises(front, art)
    out = []
    for k in range(FRAMES):
        f = dict(far)
        blown(f, art, k)
        pole(f, art)
        f.update(front)
        if art:
            streamer(f, (9, 11), k)
        for colours, hook, length, h, late, phase, droop in CARP[art]:
            bridle(f, POLE[art][0], hook, h)
            carp(f, hook, length, h, colours, k, late, phase, droop)
        wheel(f, art, k)
        out.append({p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N})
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


_FITTED = {}


def all_frames():
    """Both versions' frames, fitted to one set of colours and then calmed, in that order."""
    if not _FITTED:
        for art in (False, True):
            _FITTED[art] = frames_of(art)
        fit_palette(_FITTED[False] + _FITTED[True], 236, keep=set())
        for art, frames in _FITTED.items():
            print('art' if art else 'face', 'pixels held back:', calm(frames, 10))
    return _FITTED


# ---- composed frames into a version (from earth_day.py)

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
    """The face's backdrop is plain sky over the whole panel (the clock's space shows only it);
    everything else is pressed over it. The art version has no backdrop."""
    frames = all_frames()[v.art]
    if not v.art:
        for y in range(N):
            for x in range(N):
                v.back.put(x, y, C(stops_colour(SKY, y)))
                if paint_kit.in_calm(x, y):
                    assert all(f[(x, y)] == stops_colour(SKY, y).upper() for f in frames), (x, y)
    press(v, frames, name='cloth')


# ---- checks (from earth_day.py)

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
    print('carp streamers checks:', found or 'clean')
    return path, problems + found, code


# ---- review views (from earth_day.py)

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


KEYS = (2, 13, 22, 36)


def review():
    out = [key_frames(KEYS, 'face'), key_frames(KEYS, 'art'), seam_view('face'), seam_view('art'),
           every_frame('face'), every_frame('art'), panel_view((2, 14, 24))]
    print('review:', ', '.join(out))
    return out


if __name__ == '__main__':
    _, problems, code = build()
    review()
    finish(problems, code)
