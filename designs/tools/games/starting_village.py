"""starting-village: Starting Village, the opening screen of an adventure game of our own, seen
from above and a little in front. A village in a forest clearing on a bright morning: an inn with
a terracotta roof and a hanging sign with a mug on it, a cottage with a blue roof, a market stall
under a striped awning with crates of apples, oranges and cabbages, a stone well, a pond, a
fence and flowers along the dirt paths. The village is quiet for a while; then the inn's door
opens and our hero, a traveller in a blue coat with a red scarf and a satchel, steps out,
walks down the path, looks one way and the other and goes back in for something forgotten,
and it is quiet again. The well's bucket bobs, the stallkeeper and a villager look round,
the flowers sway a pixel and rings spread on the pond, each in its own turn. On the face the forest's
treetops fill the top of the panel, dark and still behind the clock; in the art version the
village is laid out over the whole panel, with a second cottage and a vegetable garden, and
the game's hearts and coins are along the top.

The sun is at the upper left everywhere. Every moving pixel keeps each colour for two frames
(0.4 s) or more, so nothing flickers."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import games_kit as gk  # noqa: E402
from games_kit import C, N, mix, sprite, at, clip, merged, outlined, noise, near_calm  # noqa: E402

SLUG = 'starting-village'
FRAMES = 48
SPEED = 200
META = {"title": "Starting Village", "category": "creative",
        "description": "A traveller with a red scarf steps out of the inn into a sunny village with a well, "
                       "a market stall and a pond. #rpg #cozy #pixelart"}

INK = '#2A1A2C'                       # the dark edge round people and things


class Layout:
    """Where things stand in one version: the top left corner of each (the pond: its middle
    and radii), the door's threshold row, and how far from it each of the hero's
    steps lands."""

    def __init__(self, art):
        self.art = art
        if art:
            self.inn = (15, 13)
            self.cottages = [(-2, 9, 'blue'), (48, 8, 'plum')]
            self.stall = (47, 29)
            self.well = (1, 28)
            self.pond = (11, 54, 9, 6)
            self.walk = (3, 7, 10, 13)
            self.woman = (36, 37)
            self.trees = [(43, 12, 5)]
            self.flowers = [(37, 54, 'r'), (40, 61, 'y'), (18, 45, 'y'), (18, 62, 'm'), (36, 62, 'm'), (13, 36, 'r')]
            self.fence = (43, 49, 56)
            self.garden = (43, 52)
        else:
            self.inn = (13, 27)
            self.cottages = [(-6, 28, 'blue')]
            self.stall = (47, 26)
            self.well = (40, 48)
            self.pond = (8, 56, 8, 5)
            self.walk = (2, 4, 6, 7)
            self.woman = (54, 46)
            self.trees = []
            self.flowers = [(18, 61, 'r'), (33, 59, 'y'), (37, 62, 'm'), (3, 49, 'm'), (11, 48, 'y')]
            self.fence = (51, 63, 60)
            self.garden = None
        self.sill = self.inn[1] + 21     # the row of the hero's feet in the doorway
        self.door = self.inn[0] + 9      # the doorway's left column


# ---- whose turn it is to move. Only one kind of small thing changes between any two frames: the
# flowers on odd frames, the pond on 2, 6, 10.., the bucket on 4, 12, 20.., the heads on 8, 16, 24..

RINGS = (2, 30)                        # the frames a ring starts on the pond
KEEPER_LOOKS = range(8, 16)            # the stallkeeper looks aside
WOMAN_LOOKS = range(24, 40)            # the villager watches the hero


def sway(i, k):
    """Flower i's lean at frame k: a pixel over for eight frames, back for eight."""
    return 1 if (k - 2 * i - 1) % 16 < 8 else 0


def dip(k):
    """The bucket a pixel down for eight frames, up for eight."""
    return 1 if (k - 4) % 16 < 8 else 0


# ---- the ground

GRASS = ['#2F7A3C', '#3F9442', '#54AC48', '#62BA4C', '#7ACB56', '#9ADC68']
DIRT = ['#9A6A40', '#B98450', '#D6A368', '#E4B67A', '#F0CA92']


def path_mask(lay):
    """The dirt: from the inn's door down to the foot of the panel, and lanes to the rest."""
    out = set()
    cx = lay.door + 3
    for y in range(lay.sill, N):
        w = 4.3 + 0.8 * math.sin(y * 0.6) + (1.5 if y > 57 else 0)
        c = cx + 1.0 * math.sin((y - lay.sill) * 0.18)
        for x in range(N):
            if abs(x - c) <= w:
                out.add((x, y))
    y0 = lay.sill + (8 if lay.art else 4)
    for x in range(N):
        mid = y0 + 1.4 * math.sin(x * 0.17 + (0 if lay.art else 1.6))
        if not lay.art and x < 19:
            mid -= 0.12 * (19 - x)
        half = 2.4 + 0.5 * math.sin(x * 0.9)
        for y in range(N):
            if abs(y - mid) <= half:
                out.add((x, y))
    return out


def ground(lay):
    d = {}
    dirt = path_mask(lay)
    for y in range(N):
        for x in range(N):
            if (x, y) in dirt:
                t = 2
                if (x, y - 1) not in dirt:
                    t = 1
                elif (x, y + 1) not in dirt or (x - 1, y) not in dirt:
                    t = 3
                elif noise(x // 2, y, 4) > 0.9:
                    t = 1
                elif noise(x // 2, y + 1, 4) > 0.9:
                    t = 3
                d[(x, y)] = DIRT[t]
            else:
                d[(x, y)] = GRASS[3]
    # tufts: a little v of darker blades with a lit one, well spaced
    for gy in range(0, 10):
        for gx in range(0, 10):
            x = gx * 7 + int(noise(gx, gy, 8) * 5) + (3 if gy % 2 else 0)
            y = gy * 7 + int(noise(gx, gy, 9) * 4)
            if all((x + i, y + j) not in dirt for i in (-1, 0, 1, 2) for j in (0, 1)):
                for i, j, c in ((0, 0, 2), (2, 0, 2), (1, 1, 2), (1, 0, 4)):
                    if 0 <= x + i < N and 0 <= y + j < N:
                        d[(x + i, y + j)] = GRASS[c]
    return d


def shade(d, pts, amount=0.36):
    """A cast shadow: the pixels already painted there, mixed toward a cool dark green."""
    for p in pts:
        if p in d:
            d[p] = mix(d[p], '#143A48', amount)


# ---- trees

LEAF = ['#0C2E24', '#124028', '#1A552E', '#267038', '#389044', '#58B04C', '#8CD05C']
DEEP = ['#0B2820', '#0E3024', '#113A28', '#15442C', '#1A4E30', '#1F5834']    # behind the clock


def crown(d, cx, cy, r, ramp):
    """A round treetop lit from the upper left, its leaves in a few clumps."""
    for y in range(int(cy - r) - 1, int(cy + r) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            a = math.atan2(y - cy, x - cx)
            rr = r + 0.55 * math.sin(a * 6 + cx)
            q = math.hypot(x - cx, y - cy)
            if q > rr or not (0 <= x < N and 0 <= y < N):
                continue
            s = -(0.55 * (x - cx) + 0.83 * (y - cy)) / r              # 1 at the lit side
            # clumps: scallops of light
            cl = math.sin((x - cx) * 1.5 + 2.1 * math.sin(y * 0.9 + cy)) * math.cos((y - cy) * 1.25)
            t = (len(ramp) - 1) * (0.47 + 0.36 * s) + (0.55 if cl > 0.35 else -0.35 if cl < -0.5 else 0)
            if q > rr - 1.0 and s < -0.15:
                t = 0
            d[(x, y)] = ramp[max(0, min(len(ramp) - 1, int(round(t))))]


def treetop(d, cx, cy, r):
    """A treetop in the dark wood behind the clock: a dark gap round it, a soft lit crescent at its
    upper left, a few leaves, all in DEEP's close tones."""
    for y in range(cy - r - 1, cy + r + 2):
        for x in range(cx - r - 1, cx + r + 2):
            q = math.hypot(x - cx, y - cy)
            if q > r + 0.4 or not (0 <= x < N and 0 <= y < N):
                continue
            off = math.hypot(x - cx - 1.6, y - cy - 2.2)         # how far outside the shaded side
            t = 5 if off > r + 0.2 else 4 if off > r - 1.4 else 3 if off > r - 3.6 else 2
            if q > r - 0.6:
                t = 4 if off > r + 1.2 else 1
            elif t == 3 and (x - cx, y - cy) in ((-1, -2), (2, -3), (-3, 1)):
                t = 4
            d[(x, y)] = DEEP[t]


def forest(d, lay):
    """The wood along the top: on the face it fills the clock's space, dark and even."""
    if lay.art:
        for x in range(N):
            for y in range(0, 5):
                d[(x, y)] = LEAF[0]
        for i, x in enumerate(range(-2, 70, 9)):
            crown(d, x, 2 + (i % 2), 6, DEEP)
        return
    for y in range(0, 25):
        for x in range(N):
            d[(x, y)] = DEEP[0]
    for j, y in enumerate((3, 9, 15)):
        for i in range(-1, 7):
            treetop(d, i * 12 + (6 if j % 2 else 0), y + (i % 2), 7)
    # the front row, at the edge of the clearing, catches more of the sun
    for i, (x, y) in enumerate(((0, 21), (11, 20), (21, 21), (32, 20), (43, 21), (53, 20), (64, 21))):
        treetop(d, x, y, 6)


def tree(d, cx, cy, r):
    shade(d, {(x, y) for x in range(N) for y in range(N)
              if math.hypot((x - cx - 2) / (r + 1), (y - cy - r - 1) / 3) < 1})
    for y in range(cy + r - 2, cy + r + 4):
        for x, c in ((cx - 1, '#A06A3C'), (cx, '#7C4A2C'), (cx + 1, '#54301F')):
            if y < N and x < N:
                d[(x, y)] = c
    crown(d, cx, cy, r, LEAF)


# ---- buildings

ROOF = {'red':  ['#6E2430', '#97333A', '#C04A3C', '#DC6844', '#F08C58', '#FFB47C'],
        'blue': ['#22345E', '#2E4C84', '#3F6CA8', '#5490C8', '#78B4E0', '#ACDCF4'],
        'plum': ['#43285C', '#5E387C', '#7E509C', '#A070B8', '#C094D0', '#E0BCE8'],
        'wood': ['#50301F', '#6E4429', '#8E5C34', '#B07A44', '#CE9C5C', '#E8C080']}


def roof(d, x0, y0, w, h, ramp, inset=3, course=3):
    """A roof's front slope, its ridge at the top: courses of tiles, the left lit and the
    right in shade, a bright ridge, dark eaves."""
    r = ROOF[ramp]
    for j in range(h):
        ins = max(0, inset - j)
        a, b = x0 + ins, x0 + w - 1 - ins
        for x in range(a, b + 1):
            u = (x - x0) / (w - 1)
            t = 3.0 if u < 0.62 else 2.0
            row = (j - 1) % course
            if j == 0:
                t = 5 if u < 0.62 else 4
            elif j == h - 1:
                t = 0
            elif row == course - 1:
                t -= 1
            elif row == 0 and (x + (2 if ((j - 1) // course) % 2 else 0)) % 4 == 0:
                t -= 1
            elif row == 0 and u < 0.62 and (x + (2 if ((j - 1) // course) % 2 else 0)) % 4 == 1:
                t += 1
            if j and x == a:
                t = 4
            if j and x == b:
                t = 1
            d[(x, y0 + j)] = r[int(t)]


WALL = ['#B08A6A', '#D8BC90', '#F2E0B4', '#FFF2D0']
BEAM = ['#4C2C22', '#70432C', '#94603A']


def wall(d, x0, y0, w, h, posts=()):
    """Cream plaster in a timber frame on a stone footing, the eaves' shadow along its top."""
    for j in range(h):
        for i in range(w):
            c = WALL[0] if j == 0 else WALL[1] if j == 1 or i > w - 4 else WALL[2]
            if i in (0, w - 1) or i in posts:
                c = BEAM[1] if i else BEAM[2]
            if j == h - 1:
                c = '#8C8C9C' if (x0 + i) % 4 else '#646478'
            d[(x0 + i, y0 + j)] = c


WIN = {'k': BEAM[0], 'a': '#BFF0FF', 'b': '#6CC4EC', 'c': '#3C8CC4', 'w': '#FFF6DC', 'r': '#F4324A', 'y': '#FFD83C',
       'g': '#2E8C40', 'B': BEAM[2]}
WINDOW = ['kkkkk', 'kabbk', 'kbbck', 'BBBBB']
BOX = ['kkkkk', 'kabbk', 'kbbck', 'rgygr', 'BBBBB']


def paste(d, rows, x, y, pal):
    d.update(clip(at(sprite(rows, pal), x, y), 0, 0, N - 1, N - 1))


def cottage(d, x, y, ramp):
    shade(d, {(i, j) for i in range(x + 2, x + 18) for j in range(y + 12, y + 18)})
    shade(d, {(x + 16, j) for j in range(y + 9, y + 12)})
    wall(d, x + 1, y + 8, 14, 8)
    roof(d, x, y, 16, 9, ramp)
    for j, row in enumerate(['sSS', 'kkk', 'sSS', 'sSS']):
        for i, ch in enumerate(row):
            d[(x + 10 + i, y - 2 + j)] = {'s': '#C8C4CC', 'S': '#8C8898', 'k': '#54505F'}[ch]
    paste(d, WINDOW, x + 9, y + 10, WIN)
    paste(d, ['kkkk', 'kBBk', 'kBbk', 'kByk', 'kBbk', 'kBbk'], x + 4, y + 10,
          {'k': BEAM[0], 'B': '#B87A44', 'b': '#935A32', 'y': '#FFD83C'})


MUG = ['bbbbbbbb',
       'bcwwwccb',
       'bcyyOyyb',
       'bcyyOcyb',
       'bcyyOyyb',
       'bcyyOccb',
       'bbbbbbbb']


def inn(d, lay):
    x, y = lay.inn
    shade(d, {(i, j) for i in range(x + 3, x + 28) for j in range(y + 17, y + 24)})
    shade(d, {(x + 26, j) for j in range(y + 12, y + 17)})
    wall(d, x + 1, y + 9, 24, 13, posts=(7, 16))
    roof(d, x, y, 26, 10, 'red', inset=4)
    # the chimney, and a dormer with its own little roof
    for j, row in enumerate(['lssS', 'kkkk', 'lssS', 'lssS', 'lsSS']):
        for i, ch in enumerate(row):
            d[(x + 18 + i, y - 1 + j)] = {'l': '#E0DCE0', 's': '#B0ACB8', 'S': '#7C7888', 'k': '#4C4858'}[ch]
    paste(d, ['...lL...',
              '..lLLD..',
              '.lLLLDD.',
              'lLwwwwDD',
              '.kwabwk.',
              '.kwbcwk.',
              '.kBBBBk.'], x + 8, y + 2,
          dict(WIN, l=ROOF['red'][5], L=ROOF['red'][4], D=ROOF['red'][1], k=ROOF['red'][0]))
    paste(d, BOX, x + 18, y + 13, WIN)
    paste(d, BOX, x + 2, y + 13, WIN)
    # the door frame and the step
    for j in range(10, 22):
        for i in (8, 16):
            d[(x + i, y + j)] = BEAM[0]
    for i in range(8, 17):
        d[(x + i, y + 10)] = BEAM[2]
        d[(x + i, y + 22)] = '#C4C0CC' if i < 13 else '#A4A0B0'


def sign(d, lay):
    """The hanging sign, out on its bracket from the inn's right corner: a plain mug."""
    x, y = lay.inn[0] + 24, lay.inn[1] + 11
    for i in range(0, 9):
        d[(x + i, y)] = INK
    d[(x + 2, y + 1)] = d[(x + 6, y + 1)] = INK
    paste(d, MUG, x + 1, y + 2, {'b': BEAM[0], 'c': '#5E3A50', 'w': '#FFFFFF', 'y': '#FFC83C', 'O': '#E08A20'})


DOOR_PAL = {'k': '#24142A', 'K': '#3A2034', 'B': '#4C9C8C', 'b': '#37796F', 'l': '#78C4AC', 'y': '#FFE070',
            'f': '#8A4A30', 'o': '#C87838'}
DOORS = [['llBBBBb', 'lBbBbBb', 'lBbBbBb', 'lBbBbBb', 'lBbBbBb', 'lBbBbBb', 'lBbBbyb', 'lBbBbBb', 'lBbBbBb', 'lBbBbBb', 'bbbbbbb'],
         ['lBBbkkk', 'lBbbkkk', 'lBbbkkk', 'lBbbkkk', 'lBbbkkk', 'lBbbkkk', 'lBbykkk', 'lBbbkkk', 'lBbbkKK', 'lBbbKff', 'bbbbfff'],
         ['Bbkkkkk', 'Bbkkkkk', 'Bbkkkkk', 'Bbkkkkk', 'Bbkkkkk', 'Bbkkkkk', 'Bykkkkk', 'BbkkkkK', 'BbKKKKK', 'BbKffff', 'bfffooo']]


# ---- the well, the stall, the fence and the pond

def well(d, lay):
    x, y = lay.well
    shade(d, {(x + i, y + j) for i in range(2, 14) for j in range(11, 16) if i + abs(j - 13) < 14})
    stone = {'l': '#E4E2EA', 's': '#BAB8C6', 'S': '#8C8A9E', 'D': '#5E5C74', 'k': '#1C2848', 'u': '#34508C',
             'p': BEAM[2], 'P': BEAM[0]}
    paste(d, ['.p.......P.'] * 5, x, y + 4, stone)
    paste(d, ['..lllllll..',
              '.lskkkkksS.',
              'lskkuuukkSS',
              'DllssssSSSD',
              'sDssDssDSSD',
              'ssSDsSSDSDD',
              '.DsSSDSSDD.'], x, y + 8, stone)
    roof(d, x - 1, y, 13, 5, 'wood', inset=3, course=2)


def bucket(lay, dy):
    x, y = lay.well
    px = {(x + 5, y + 5 + j): '#6A4030' for j in range(0, 1 + dy)}
    px.update(at(sprite(['.kkk.', 'ilbBi', 'immMi', 'ilbBi'],
                        {'k': '#6A4030', 'i': INK, 'l': '#F0B060', 'b': '#C88040', 'B': '#8C5028', 'm': '#D0D4E0', 'M': '#8C90A8'}),
                 x + 3, y + 5 + dy))
    return px


STRIPE = {'a': '#12A4A4', 'A': '#0C7C88', 'h': '#48D0C4', 'w': '#FFF8E4', 'W': '#DCD0C4'}


def stall(d, lay):
    """The market stall: the awning's broad stripes, the dark under it, the counter and crates."""
    x, y = lay.stall
    shade(d, {(x + i, y + j) for i in range(2, 20) for j in range(14, 19)})
    for j in range(5, 16):
        for i in range(1, 16):
            d[(x + i, y + j)] = '#4A3048' if j > 6 else '#36223A'
        for i in (1, 15):
            d[(x + i, y + j)] = BEAM[2] if i == 1 else BEAM[1]
    for j in range(0, 7):
        for i in range(0, 17):
            if j == 0 and i in (0, 16):
                continue
            teal = (i // 3) % 2 == 0
            c = ('h' if j == 0 else 'a' if j < 5 else 'A') if teal else ('w' if j < 5 else 'W')
            if j == 6 and i % 3 != 1:
                continue
            d[(x + i, y + j)] = STRIPE[c]
    paste(d, ['lllllllllllllllll',
              'krRrRkoOoOokgGgGk',
              'kRrrRkOooOokGggGk',
              'kbbbbkbbbbbkbbbbk',
              'kBBBBkBBBBBkBBBBk'], x, y + 13,
          {'l': '#E8BC78', 'k': BEAM[0], 'r': '#FF5A50', 'R': '#C82434', 'o': '#FFB040', 'O': '#EC7C1C',
           'g': '#A8EC60', 'G': '#4CA83C', 'b': '#C88C50', 'B': '#986038'})


def fence(d, lay):
    x0, x1, y = lay.fence
    if lay.art:
        x1 = 63
    for x in range(x0, x1 + 1):
        shade(d, [(x, y + 3)])
        d[(x, y)] = '#F4E0B8'
        d[(x, y + 2)] = '#C8A478'
    for x in range(x0, x1 + 1, 4):
        for j, c in enumerate(('#FFF4D8', '#F4E0B8', '#E0C090', '#E0C090', '#A07C58')):
            if y - 1 + j < N:
                d[(x, y - 1 + j)] = c


WATER = ['#1E5C9C', '#2C7CC0', '#3C9CD8', '#64BCE8', '#A4E4F8']


def in_pond(lay, x, y, grow=0.0):
    cx, cy, rx, ry = lay.pond
    a = math.atan2(y - cy, x - cx)
    return math.hypot((x - cx) / (rx + grow), (y - cy) / (ry + grow)) < 1 + 0.06 * math.sin(3 * a + 1)


def pond(d, lay):
    cx, cy, rx, ry = lay.pond
    for y in range(N):
        for x in range(N):
            if in_pond(lay, x, y):
                t = 2
                if not in_pond(lay, x, y - 1) or not in_pond(lay, x - 1, y):
                    t = 0
                elif not in_pond(lay, x, y - 2):
                    t = 1
                elif not in_pond(lay, x, y + 1):
                    t = 3
                d[(x, y)] = WATER[t]
            elif in_pond(lay, x, y, 1.3):
                d[(x, y)] = '#E8D49C' if y < cy else '#C4A46C'
    paste(d, ['.gGg.', 'gGGkg', '.ggg.'], cx + 2, cy + 1, {'g': '#2C9448', 'G': '#6CD458', 'k': WATER[2]})
    d[(cx + 3, cy + 1)] = '#FF9CC8'
    d[(cx + 4, cy + 1)] = '#FFE4F0'


def ripple(lay, k):
    """A ring spreading on the pond, twice in a loop: four widths, four frames each, then still."""
    i = min((k - start) % FRAMES for start in RINGS) // 4
    if i >= 4:
        return {}
    cx, cy, _, _ = lay.pond
    cx -= 3
    rx, ry = ((1, 0.4), (2.4, 1.2), (3.8, 2.1), (5.2, 3))[i]
    out = {}
    for j in range(72):
        a = 2 * math.pi * j / 72
        p = (int(round(cx + rx * math.cos(a))), int(round(cy + ry * math.sin(a))))
        if i == 1 and abs(p[0] - cx) == 2 and p[1] != cy:
            continue                       # round its corners
        if in_pond(lay, *p) and in_pond(lay, p[0], p[1] - 1) and in_pond(lay, p[0] - 1, p[1]):
            out[p] = WATER[4 if i < 2 else 3]
    return out


BLOOM = {'r': ('#FF4C5C', '#FFE070'), 'y': ('#FFE04C', '#F08C28'), 'm': ('#FF8CD0', '#FFF4C0')}


def flower(x, y, kind, lean):
    petal, eye = BLOOM[kind]
    px = {(x, y): '#1E6C34', (x, y - 1): '#1E6C34', (x + 1, y): '#8CDC5C'}
    hx, hy = x + lean, y - 3
    px.update({(hx - 1, hy): petal, (hx + 1, hy): petal, (hx, hy - 1): petal, (hx, hy + 1): petal, (hx, hy): eye})
    return px


def garden(d, lay):
    """The art version's vegetable bed: rows of cabbages behind the fence."""
    x0, y0 = lay.garden
    for y in range(y0 - 2, y0 + 3):
        for x in range(x0 + 1, 63):
            d[(x, y)] = '#7C4C34' if (y - y0) % 4 else '#5C3428'
    for x in range(x0 + 2, 60, 5):
        paste(d, ['.Gg.', 'GLGg', 'gGgd'], x, y0 - 2, {'G': '#58BC4C', 'g': '#34903C', 'L': '#B8F078', 'd': '#1E6434'})


# ---- people

HERO = {'h': '#7A3E24', 'H': '#B4683A', 'f': '#FFD0A4', 'F': '#E8A47C', 'k': '#2A1A2C', 'r': '#F4324A', 'R': '#B81C38',
        'c': '#3C74DC', 'C': '#2A50A4', 'l': '#74A8F8', 's': '#F0C070', 'S': '#B4743C', 'p': '#E8DCC0', 'b': '#5C3828'}
HEAD = {'front': ['.hHHhh.', 'hHHhhhh', 'hfhffhh', 'hfkfkfh', '.ffffF.'],
        'side':  ['.hHHhh.', 'hHHhhhh', 'fhfhhhh', 'kffkfhh', '.fffFh.'],
        'right': ['.hHHhh.', 'hHHhhhh', 'hhhhfhf', 'hhfkffk', '.hFfff.'],
        'back':  ['.hHHhh.', 'hHHhhhh', 'hHhhhhh', 'hhhhhhh', '.hhhhh.']}
BODY = {'front': ['rrrrrrR', 'lcrRscC', 'fcrscCF', '.cscSSS', '.ccCSsS'],
        'back':  ['rrrrrrR', 'lscrRcC', 'fcscrCF', 'SSScCC.', 'SsSCCC.']}
LEGS = {'stand': ['.pp.pp.', '.bb.bb.'], 'a': ['.pp.bb.', '.bb....'], 'b': ['.bb.pp.', '....bb.']}


def hero(face, legs):
    """The hero, 7 px wide and 12 tall: 'front', 'side' or 'right' (looking round) or 'back'."""
    return sprite(HEAD[face] + BODY['back' if face == 'back' else 'front'] + LEGS[legs], HERO)


def story(lay):
    """The hero's poses in turn: (frames held, the door: 0 shut, 1 ajar, 2 open; how far the hero
    is from it; facing; legs)."""
    a, b, c, d = lay.walk
    out = [(10, 0, None, '', ''), (3, 1, None, '', ''), (3, 2, 0, 'front', 'stand'),
           (2, 2, a, 'front', 'a'), (2, 2, b, 'front', 'b'), (2, 2, c, 'front', 'a'),
           (3, 2, d, 'front', 'stand'), (4, 2, d, 'side', 'stand'), (4, 2, d, 'right', 'stand'),
           (2, 2, d, 'back', 'stand'), (2, 2, c, 'back', 'a'), (2, 2, b, 'back', 'b'), (2, 2, a, 'back', 'a'),
           (2, 2, 0, 'back', 'stand'), (2, 1, None, '', ''), (3, 0, None, '', '')]
    assert sum(p[0] for p in out) == FRAMES
    return out


def hero_frame(lay, k):
    door, far, face, legs = [p[1:] for p in story(lay) for _ in range(p[0])][k]
    px = at(sprite(DOORS[door], DOOR_PAL), lay.door, lay.sill - 10)
    if far is None:
        return px
    x, feet = lay.door, lay.sill + far
    body = outlined(at(hero(face, legs), x, feet - 11), INK)
    if far == 0:                       # still inside the doorway
        body = clip(body, x, lay.sill - 10, x + 6, N - 1)
    else:
        for i in range(0, 8):
            px[(x + i, feet + 1)] = '#A87848'
        px[(x + 8, feet)] = '#A87848'
    return merged(px, body)


KEEPER = {'h': '#F4E8D0', 'H': '#D0B890', 'f': '#E0A070', 'F': '#B87850', 'k': INK, 'c': '#F0B83C', 'C': '#C88424',
          'w': '#FFF8E8'}
KEEP = {'front': ['.wwwww.', '.wwwwH.', '.fffff.', '.fkfkF.', '.hhhhH.', 'cchhhCC', 'ccwwwCC'],
        'side':  ['.wwwww.', '.wwwwH.', '.ffffF.', '.kfkfF.', '.hhhFF.', 'chhhcCC', 'ccwwwCC']}
WOMAN = {'h': '#34283C', 'H': '#5C4860', 'f': '#C88458', 'F': '#A0603C', 'k': '#1C1020', 'c': '#F0843C', 'C': '#C05828',
         'w': '#FFF4E0', 'W': '#D8C8C0', 'b': '#5C3828', 'y': '#FFE070'}
STAND = {'front': ['..hHh..', '.hHhhh.', '.hfffh.', '.kfkfh.', '..ffF..', '.cwwwC.', 'fcwwwCF', '.cwwwC.', 'ccwwWCC',
                   'ccwwWCC', '..b.b..'],
         'side':  ['..hHhh.', '.hHhhhh', '.ffhhhh', '.kffhh.', '..ffF..', '.cwcCC.', '.wfcCC.', '.wwcCC.', 'wwccCCC',
                   'wwccCCC', '..bb...']}


def villagers(lay, k):
    x, y = lay.stall
    out = at(sprite(KEEP['side' if k in KEEPER_LOOKS else 'front'], KEEPER), x + 5, y + 6)
    out = {p: c for p, c in out.items() if p[1] > y + 6}          # under the awning's edge
    wx, wy = lay.woman
    return merged(out, outlined(at(sprite(STAND['side' if k in WOMAN_LOOKS else 'front'], WOMAN), wx, wy), INK))


# ---- the picture

HUD_COIN = ['.yy.', 'yYoo', 'yyoo', 'yyoo', '.oo.']


def hud():
    out = {}
    for i in range(3):
        out.update(at(sprite(gk.HEART), 2 + 6 * i, 1))
    out.update(at(sprite(HUD_COIN), 45, 1))
    out.update(gk.text('025', 51, 1, gk.PAL['w']))
    return outlined(out, '#081C18', diagonal=True)


def still(lay):
    d = ground(lay)
    if not lay.art:                    # the wood's shadow on the clearing
        shade(d, {(x, y) for x in range(N) for y in range(24, 29)}, 0.3)
    forest(d, lay)
    for c in lay.cottages:
        cottage(d, *c)
    pond(d, lay)
    inn(d, lay)
    sign(d, lay)
    if lay.garden:
        garden(d, lay)
    fence(d, lay)
    stall(d, lay)
    well(d, lay)
    for t in lay.trees:
        tree(d, *t)
    if lay.art:
        d.update(hud())
    wx, wy = lay.woman
    shade(d, {(wx + i, wy + 11) for i in range(1, 9)})
    return d


def frame(lay, base, k):
    d = dict(base)
    d.update(ripple(lay, k))
    for i, (x, y, kind) in enumerate(lay.flowers):
        d.update(flower(x, y, kind, sway(i, k)))
    d.update(bucket(lay, dip(k)))
    d.update(villagers(lay, k))
    d.update(hero_frame(lay, k))
    return clip(d, 0, 0, N - 1, N - 1)


def paint(v):
    """Print the frames: what never changes goes into the backdrop, the rest into one layer."""
    lay = Layout(v.art)
    base = still(lay)
    frames = [frame(lay, base, k) for k in range(FRAMES)]
    moving = [dict() for _ in frames]
    for p in frames[0]:
        cs = [f[p] for f in frames]
        v.back.put(*p, C(base[p]))                 # the whole panel, so the wood has no edge at the clock
        if len(set(cs)) == 1:
            v.back.put(*p, C(cs[0]))
            continue
        assert v.art or not near_calm(*p), f'{p} changes beside the clock'
        for k, c in enumerate(cs):
            moving[k][p] = c
    v.anim('village life', moving, lit=False)


def text_contrast():
    """The least contrast of the clock's and date's colours with anything in their space."""
    base = still(Layout(False))
    space = {c for (x, y), c in base.items() if 12 <= x <= 52 and 4 <= y <= 24}
    return [round(min(gk.contrast(gk.rgb(t), gk.rgb(c)) for c in space), 2) for t in gk.TEXT]


def most_at_once(art):
    """The most kinds of small thing (flowers, pond, bucket, heads) that change in any one step."""
    lay = Layout(art)
    kinds = [lambda k: [sway(i, k) for i in range(len(lay.flowers))], lambda k: ripple(lay, k), dip,
             lambda k: villagers(lay, k)]
    return max(sum(f(k) != f((k + 1) % FRAMES) for f in kinds) for k in range(FRAMES))


def flash_share(art):
    """The largest share of the panel whose luma jumps by 40 or more in one step."""
    lay = Layout(art)
    base = still(lay)
    lum = []
    for k in range(FRAMES):
        f = frame(lay, base, k)
        lum.append(np.array([[np.dot(gk.rgb(f[(x, y)]), (0.299, 0.587, 0.114)) for x in range(N)] for y in range(N)]))
    return max(float((abs(lum[(k + 1) % FRAMES] - lum[k]) >= 40).mean()) for k in range(FRAMES))


if __name__ == '__main__':
    _, problems, code = gk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED,
                                 keep={*HERO.values(), *WOMAN.values(), *KEEPER.values(), INK, *gk.TEXT})
    print('least contrast in the clock\'s space (clock, date):', text_contrast())
    print(f'largest jump in one step: face {flash_share(False):.1%}, art {flash_share(True):.1%} of the panel')
    print('kinds of small thing that move in one step, at most: face', most_at_once(False), 'art', most_at_once(True))
    gk.finish(problems, code)
