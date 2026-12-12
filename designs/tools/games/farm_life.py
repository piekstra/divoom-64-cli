"""farm-life: Farm Life, a farming game of our own, seen from above and a little in front, as the
day turns to evening and back. Tilled rows of sprouts, leafy greens and pumpkins and a stand of
tall corn, a scarecrow in a patched coat and a straw hat, a red wooden coop on legs with a ramp
up to its door, three hens, a watering can, a fence and the corner of a farmhouse.

The whole farm's light goes from late gold through a rosy sunset to a blue evening and back in
one slow swell. As it dims, the coop's lantern and the farmhouse window warm up and fall on what
is near them, and the white hen walks up the ramp to bed; as the light returns she comes out
again. The other two hens peck now and then and the scarecrow's cuff stirs a pixel. On the face a
ploughed field lies in the shade behind the clock, dark, and never changes; the art version is
laid out over the whole panel, with the farmhouse in full and a little dial whose sun goes down
as the moon comes up.

How the light is made: every pixel has its colour by day, and grade() turns it toward evening.
The thousands of colours that gives are fitted to one palette here (fit()), weighted by how much
of the picture and the loop each fills, so that large areas move in steps too small to see."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import games_kit as gk  # noqa: E402
from games_kit import C, N, mix, rgb, hexc, sprite, at, outlined, noise, near_calm  # noqa: E402

SLUG = 'farm-life'
FRAMES = 48
SPEED = 200
COLOURS = 236
SWEEP = 1
WEIGHT = 0.6
META = {"title": "Farm Life", "category": "creative",
        "description": "Evening comes to a little farm: the lantern warms, a white hen walks up the ramp to bed "
                       "and a scarecrow minds the pumpkins. #farm #cozy #pixelart"}

INK = '#2C1828'                        # the dark edge round people, birds and things
LAMP = (255, 150, 48)                  # what lamplight adds


# ---- the time of day

def dusk(k):
    """0 in the gold of late afternoon (frame 0), 1 in the blue of evening (frame 24)."""
    return 0.5 - 0.5 * math.cos(2 * math.pi * k / FRAMES)


def lag(x, y):
    """Evening comes over the farm from one side: how many frames later it is at (x, y) than at
    the middle, so that no two parts of a field step to a new colour at once."""
    return round((32 - x + 0.4 * (y - 45)) / 16) * SWEEP


def smooth(a, b, t):
    u = max(0.0, min(1.0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


def lamps(t):
    """How far the lantern and the window are lit."""
    return smooth(0.15, 1.0, t)


def grade(c, t, shadow=0.0, lamp=0.0):
    """A colour by day (c) at dusk t. shadow: how deep in a cast shadow it lies by day, which
    evening takes away; lamp: how much lamplight reaches it when the lamps are full."""
    r, g, b = rgb(c)
    s = 1 - shadow * (1 - smooth(0.1, 0.8, t))
    day = (r * s, g * s, b * (s + (1 - s) * 0.35))
    y = 0.299 * r + 0.587 * g + 0.114 * b
    eve = (max(8, r * 0.60 - g * 0.22 + 4), g * 0.46 + 7, b * 0.38 + g * 0.30 + 24)
    out = [d + (e - d) * t for d, e in zip(day, eve)]
    rose = math.sin(math.pi * t) * y / 255
    out = [out[0] + 26 * rose, out[1] - 10 * rose, out[2] + 6 * rose]
    a = lamp * lamps(t)
    if a:
        out = [v + a * (0.30 * w + 0.62 * w * d / 255) for v, w, d in zip(out, LAMP, (r, g, b))]
    return hexc(out)


# ---- a farm in pixels: its colours by day, and for each pixel how the light takes it

class Scene:
    """px: {(x, y): colour by day}; fixed: pixels no light changes; shade: {pixel: depth of the
    cast shadow on it}; glow: pixels that are themselves a lamp {pixel: (unlit, lit)}."""

    def __init__(self, art):
        self.art = art
        self.px, self.fixed, self.shade, self.glow = {}, set(), {}, {}
        self.lights = []               # (x, y, radius, strength)
        self.away = set()              # pixels that face away from the lamps (roofs)
        self.near = {}                 # {pixel: lamplight of its own}: figures stay warm in the dusk
        self.when = {}                 # {pixel: dusk}: a moving thing keeps one light for each pose

    def put(self, x, y, c, fixed=False):
        p = (x, y)
        if 0 <= x < N and 0 <= y < N:
            self.px[p] = c
            self.shade.pop(p, None)
            self.glow.pop(p, None)
            self.near.pop(p, None)
            self.away.discard(p)
            (self.fixed.add if fixed else self.fixed.discard)(p)

    def lay(self, px, fixed=False, near=0.0):
        for (x, y), c in px.items():
            self.put(x, y, c, fixed)
            if near and c != INK:
                self.near[(x, y)] = near

    def paste(self, rows, x, y, pal, flip=False, edge=None, near=0.0):
        px = at(sprite(rows, pal), x, y, flip=flip)
        self.lay(outlined(px, edge) if edge else px, near=near)

    def cast(self, pts, depth=0.36):
        """A cast shadow on what is already painted there."""
        for p in pts:
            if p in self.px and p not in self.fixed:
                self.shade[p] = max(depth, self.shade.get(p, 0))

    def lampat(self, x, y):
        if (x, y) in self.away:
            return 0.0
        s = 0.0
        for lx, ly, r, a in self.lights:
            d = math.hypot(x - lx, (y - ly) * 1.15)
            if d < r:
                s += a * (1 - d / r) ** 1.3
        return min(1.0, max(s, self.near.get((x, y), 0.0)))

    def copy(self):
        o = Scene(self.art)
        o.px, o.fixed, o.shade, o.glow = dict(self.px), set(self.fixed), dict(self.shade), dict(self.glow)
        o.away, o.near = set(self.away), dict(self.near)
        o.lights, o.when = self.lights, dict(self.when)
        return o

    def lit(self, k):
        """The picture at frame k."""
        out = {}
        for p, c in self.px.items():
            t = self.when.get(p) or dusk(k + lag(*p))
            if p in self.fixed:
                out[p] = c
            elif p in self.glow:
                off, on = self.glow[p]
                out[p] = mix(grade(off, t), on, lamps(t))
            else:
                out[p] = grade(c, t, self.shade.get(p, 0.0), round(self.lampat(*p) * 10) / 10)
        return out


# ---- the ground

GRASS = ['#66702A', '#848C32', '#A2A63C', '#B4B444', '#CCC656', '#E6DC74']
SOIL = ['#4C2A2C', '#663A32', '#82503C', '#9C6846', '#B88454']
FURROW = ['#1A1226', '#21172D', '#281C34', '#30223C']
SEEDLING = ['#24383A', '#2E4C44']     # the field behind the clock, and what is coming up in it


def ploughed(s, y1):
    """The field in the hill's shade: furrows bowed over it and seedlings along every second
    ridge, in close tones, never changing. Its foot is uneven, where the grass begins."""
    def bow(x, y):
        return 5.0 * ((x - 24) / 40.0) ** 2 * (0.35 + y / 30.0)
    for x in range(N):
        foot = y1 + (1 if noise(x // 3, 1, 3) > 0.5 else 0) + (1 if noise(x // 2, 2, 3) > 0.8 else 0)
        for y in range(0, foot + 1):
            t = [3, 2, 1, 0][int(y + bow(x, y)) % 4]
            s.put(x, y, FURROW[0 if y == foot else t], fixed=True)
    for j in range(0, (y1 + 6) // 8):
        for i in range(-1, 9):
            x = i * 8 + (4 if j % 2 else 0)
            y = next(q for q in range(j * 8 + 3, -9, -1) if int(q + bow(x, q)) % 4 == 0)     # on a ridge
            for dx, dy, c in ((0, 0, 0), (1, -1, 1), (-1, -1, 0)):
                if 0 <= x + dx < N and 0 <= y + dy < y1:
                    s.put(x + dx, y + dy, SEEDLING[c], fixed=True)


def grass(s, y0):
    for y in range(y0, N):
        for x in range(N):
            s.put(x, y, GRASS[3])
    for gy in range(0, 12):
        for gx in range(0, 10):
            x = gx * 8 + int(noise(gx, gy, 8) * 5) + (4 if gy % 2 else 0)
            y = y0 + 2 + gy * 5 + int(noise(gx, gy, 9) * 3)
            for i, j, c in ((0, 0, 2), (2, 0, 2), (1, 1, 2), (1, 0, 4)):
                s.put(x + i, y + j, GRASS[c])


def field(s, x0, x1, rows, top):
    """Tilled soil: for each baseline in rows a raised bed, lit along its crest, a furrow under it."""
    last = rows[-1]
    for y in range(top, min(N, last + 3)):
        for x in range(x0, x1 + 1):
            if (x == x0 or x == x1) and (y in (top, last + 2) or noise(x, y, 2) > 0.7):
                continue
            t = 2
            for r in rows:
                t = {-2: 2, -1: 3, 0: 3, 1: 2, 2: 0}.get(y - r, t)
            if y == top:
                t = 0
            n = noise(x // 2, y, 6)
            if t == 3 and n > 0.80:
                t = 4
            elif t == 2 and n > 0.84:
                t = 1
            s.put(x, y, SOIL[t])


# ---- what grows

LEAF = {'d': '#24502C', 'g': '#3C7A34', 'G': '#62A23C', 'L': '#98CC50', 'H': '#CCEC7C'}
SPROUT = [['LL.L.', '.GLG.', '..g..'],
          ['.L.LL', '.GLG.', '..g..']]
GREENS = ['..LLg..',
          '.LHLGg.',
          'gLLHGGd',
          'dGLGGgd',
          '.ddggd.']
PUMPKIN = ['...dG...',
           '.oOgOor.',
           'oYOoOoRr',
           'oOOoOoRr',
           'rOooOrRr',
           '.rrRrRR.']
PUMP = dict(LEAF, o='#F08C2C', O='#FFAC40', Y='#FFDC84', r='#CC5C20', R='#9C3C1C')
CORN = ['...Y...',
        '..yYy..',
        '...y...',
        'L..G..L',
        'GL.GgLG',
        '.GLGgG.',
        '..LGYy.',
        'L.GgYO.',
        'GLGgyO.',
        '.gGGgg.',
        '..LGg.L',
        '.LGGgLG',
        'LG.GgG.',
        '...Gg..',
        '...gd..']
CORNP = dict(LEAF, L='#84B848', y='#E8BC50', Y='#FFE480', O='#F0A830')


def sprouts(s, xs, y):
    for i, x in enumerate(xs):
        s.cast([(x + 3, y), (x + 4, y), (x + 2, y + 1)], 0.3)
        s.paste(SPROUT[i % 2], x, y - 2, LEAF)


def greens(s, xs, y):
    for x in xs:
        s.cast([(x + i, y + 1) for i in range(1, 9)] + [(x + 7, y), (x + 8, y)], 0.4)
        s.paste(GREENS, x, y - 4, LEAF)


def pumpkins(s, xs, y):
    for i, x in enumerate(xs):
        s.cast([(x + i, y + 1) for i in range(1, 10)] + [(x + 8, y), (x + 9, y), (x + 8, y - 1)], 0.4)
        s.paste(PUMPKIN, x, y - 5, PUMP, near=0.2)


def corn(s, xs, y):
    for i, x in enumerate(xs):
        s.cast([(x + i, y + 1) for i in range(2, 9)], 0.4)
        s.paste(CORN, x, y - 14, CORNP, flip=bool(i % 2), edge=LEAF['d'])


# ---- what is built

BOARD = ['#5C2028', '#84302C', '#B04834', '#CC6040', '#E88858']     # the coop's red boards
TRIM = ['#A88464', '#DCC08C', '#FFEBBC']
SLATE = ['#3A3450', '#52496C', '#6E6488', '#8C82A4', '#B4AAC0']      # its roof
WOOD = ['#4A2C24', '#6E442E', '#966440', '#BC8C54', '#E0B878']
FARM = ['#244840', '#30604C', '#447C58', '#609868', '#90BC80']       # the farmhouse's green roof
PLASTER = ['#A88468', '#DCBC8C', '#F4DCA8', '#FFF0CC']
STONE = ['#5C5468', '#847C8C', '#ACA4A8']


def shingles(s, x0, y0, w, h, ramp, inset=2, course=3, right=True):
    """A roof's front slope: courses of shingles, a bright ridge, dark eaves, lit from the left."""
    for j in range(h):
        ins = max(0, inset - j)
        a, b = x0 + ins, x0 + w - 1 - (ins if right else 0)
        for x in range(a, b + 1):
            row = (j - 1) % course
            t = 3 if x - x0 < w * 0.55 else 2
            if j == 0:
                t = 4
            elif j == h - 1:
                t = 0
            elif row == course - 1:
                t -= 1
            elif (x + (2 if ((j - 1) // course) % 2 else 0)) % 4 == 0:
                t -= 1
            if 0 < j < h - 1 and x == a:
                t = 4
            s.put(x, y0 + j, ramp[t])
            s.away.add((x, y0 + j))


def coop(s, x, y):
    """The hens' house on its legs. Its floor is at y + 15 and its doorway at x + 11 .. x + 17."""
    floor = y + 15
    s.cast([(x + i, floor + 3 + j) for i in range(2, 27) for j in range(0, 2)], 0.4)
    s.cast([(x + 20 + i, floor - 5 + j) for i in range(0, 5) for j in range(0, 8)], 0.4)
    for i in range(1, 19):                       # the dark under it, its legs
        for j in range(1, 4):
            s.put(x + i, floor + j, '#3C2430' if j < 3 else '#54342F')
    for i in (1, 2, 9, 17, 18):
        for j in range(1, 5):
            s.put(x + i, floor + j, WOOD[3 if i in (1, 17) else 1])
    for j in range(7, 15):                       # boards
        for i in range(1, 19):
            t = 3 if i < 10 else 2
            if i % 3 == 0:
                t -= 1
            if j == 7:
                t = 0
            elif j == 8:
                t -= 1
            s.put(x + i, y + j, BOARD[t])
    for j in range(7, 15):
        s.put(x + 1, y + j, TRIM[2 if j > 7 else 0])
        s.put(x + 18, y + j, TRIM[1 if j > 7 else 0])
    for i in range(0, 20):
        s.put(x + i, floor, TRIM[2 if i < 10 else 1])
    s.paste(['wwwwwww', 'wkmkmkw', 'wmkmkmw', 'wwwwwww'], x + 3, y + 9,
            {'w': TRIM[2], 'k': '#43283A', 'm': '#A88C84'})
    for j in range(7, 15):                       # the doorway, its dark and its straw
        for i in range(10, 18):
            frame = i in (10, 17) or j == 7
            s.put(x + i, y + j, TRIM[1 if i == 17 else 2] if frame else '#38202C')
            if not frame:
                s.glow[(x + i, y + j)] = ('#38202C', ['#6C3424', '#8C4828', '#B0642C', '#D88C38'][min(3, max(0, j - 9))])
    for i in range(11, 17):
        s.put(x + i, y + 14, '#D8A84C')
    shingles(s, x - 1, y, 21, 8, SLATE, inset=3)


def ramp(s, x, y, length=10):
    """The plank from the coop's doorway at (x, y) down to the right, a rung every other pixel."""
    s.cast([(x + i, y + 4 + (i + 1) // 2 - 1) for i in range(1, length + 3)], 0.4)
    for i in range(0, length):
        j = y + i // 2
        s.put(x + i, j, WOOD[4] if i % 2 else TRIM[2])
        s.put(x + i, j + 1, WOOD[2])
        s.put(x + i, j + 2, WOOD[0])


def lantern(s, x, y):
    """A lantern on a bracket from (x, y) to the right; lit, it warms what is near."""
    for i in range(0, 4):
        s.put(x + i, y, INK)
    for (i, j), c in sprite(['.k.', 'kkk', 'kgk', 'kgk', 'kkk'], {'k': INK, 'g': '#9C8C6C'}).items():
        s.put(x + 2 + i, y + 1 + j, c)
        if c != INK:
            s.glow[(x + 2 + i, y + 1 + j)] = ('#B8A880', '#FFF0A0' if j == 2 else '#FFC850')
    for i in (2, 4):                             # its side panes
        for j in (2, 3):
            s.glow[(x + 2 + i - 2, y + 1 + j)] = ('#8C7C64', '#FFB040')
    s.lights.append((x + 3, y + 4, 19, 0.95))


GLASS, PANE = ('#7C9CA4', '#FFF0A8'), ('#7C9CA4', '#FFCC5C')     # upper and lower panes: by day, lit


def window(s, x, y, w=6, h=6, box=True):
    """A farmhouse window: panes that hold the sky by day and lamplight by evening."""
    for j in range(-1, h + 1):
        for i in range(-1, w + 1):
            edge = i in (-1, w) or j in (-1, h)
            bar = i == w // 2 or j == h // 2
            s.put(x + i, y + j, WOOD[1] if edge else WOOD[2])
            if not edge and not bar:
                shine = (i + j) in (1, 2)
                s.glow[(x + i, y + j)] = ('#A8BCB4' if shine else GLASS[0], GLASS[1] if j < h // 2 else PANE[1])
    if box:
        for i in range(-1, w + 1):
            s.put(x + i, y + h, {0: '#E4483C', 1: '#3C7A34', 2: '#FFD448', 3: '#62A23C'}[(i + 1) % 4])
            s.put(x + i, y + h + 1, WOOD[1])
    s.lights.append((x + w / 2 - 0.5, y + h / 2, 14, 0.75))


def farmhouse(s, x, y):
    """The art version's farmhouse: a green roof, a chimney, a door and the lit window."""
    s.cast([(x + i, y + 25) for i in range(2, 22)], 0.4)
    for j in range(11, 25):
        for i in range(1, 22):
            c = PLASTER[0] if j == 11 else PLASTER[1] if j == 12 else PLASTER[2]
            if i == 1:
                c = WOOD[3]
            if j > 22:
                c = STONE[(2 if i % 4 else 1) if j == 23 else (1 if i % 4 else 0)]
            s.put(x + i, y + j, c)
    shingles(s, x - 1, y, 24, 12, FARM, inset=4, right=False)
    s.paste(['aab', 'kkk', 'aab', 'aab', 'abb'], x + 15, y - 3, {'a': STONE[2], 'b': STONE[0], 'k': INK})
    s.paste(['kkkkkk', 'kTtttk', 'kTtdtk', 'kTtdtk', 'kTtdtk', 'kTtyTk', 'kTtdtk', 'kTtdtk', 'kTtdtk'], x + 3, y + 15,
            {'k': WOOD[0], 'T': '#6CA4B4', 't': '#48809C', 'd': '#386884', 'y': '#FFD86C'})
    window(s, x + 13, y + 14, 5, 5)


def fence(s, x0, x1, y):
    for x in range(x0, x1 + 1):
        s.cast([(x, y + 5)], 0.3)
        s.put(x, y + 1, WOOD[4])
        s.put(x, y + 3, WOOD[3])
    for x in range(x0 + 1, x1 + 1, 6):
        for j, c in enumerate((4, 4, 3, 3, 3, 1)):
            s.put(x, y + j, WOOD[c] if j else TRIM[2])
            s.put(x + 1, y + j, WOOD[max(0, c - 2)])


CAN = ['...kkk...',
       '..k...k..',
       'L.tTttkk.',
       'tL.LTtt.k',
       '.ttLTttdk',
       '..tLTttk.',
       '...TTtd..']
CANP = {'k': '#34585C', 'L': '#B8E0CC', 'T': '#78B8AC', 't': '#4C8C8C', 'd': '#34585C'}


def can(s, x, y):
    s.cast([(x + i, y + 7) for i in range(3, 12)] + [(x + 10, y + 6), (x + 11, y + 6)], 0.4)
    s.paste(CAN, x, y, CANP)


# ---- the scarecrow

CROW = {'h': '#FFE890', 'H': '#F0C454', 'd': '#B8842C', 'b': '#C83C34', 'B': '#8C2430',
        'f': '#F0D0A0', 'F': '#C89C70', 'k': INK, 'm': '#8C4438', 'G': LEAF['G'], 'g': LEAF['L'], 'n': LEAF['g'], 'c': '#4878A8', 'C': '#345484', 'l': '#78A8CC',
        'y': '#FFCC4C', 'r': '#E06840', 's': '#FFE080', 'S': '#D09C3C', 'p': WOOD[3], 'P': WOOD[1]}
SCARE = ['......hHHd.......',
         '.....hHHHHd......',
         '.....bbbbBB......',
         '..hhHHHHHHHHdd...',
         '....dFFFFFFd.....',
         '....fkffkfF......',
         '....fmffmfF......',
         '.....fmmfF.......',
         '.....GgGGgn......',
         '..lllccbcccccCC..',
         '.slcccyycccCcccCs',
         's.CCCcyycccCCCCsS',
         '.s...lcccrrC..S..',
         '.....lcccrrC.....',
         '.....SkkSkkS.....',
         '.....lcccccC.....',
         '.....lcyccCC.....',
         '.....sCsCSCS.....',
         '......s.pP.S.....',
         '........pP.......',
         '........pP.......']


def scarecrow(s, x, y):
    s.cast([(x + 10 + i, y + 20 - i // 5) for i in range(0, 13)] + [(x + 11 + i, y + 19 - i // 5) for i in range(0, 13)], 0.35)
    s.paste(SCARE, x, y, CROW, edge=INK, near=0.2)


def cuff(x, y, low):
    """The torn end of his right sleeve, hanging, a pixel over when the air stirs."""
    d = 1 if low else 0
    return {(x + 14 - d, y + 12): CROW['C'], (x + 13 - d, y + 12): CROW['c'], (x + 13 - d, y + 13): CROW['C'],
            (x + 14 - d, y + 13): INK, (x + 12 - d, y + 12): INK, (x + 12 - d, y + 13): INK, (x + 13 - d, y + 14): INK,
            (x + 15 - d, y + 12): INK}


# ---- the hens

HEN = {'stand': ['.rr.....', '.ww....w', 'ykw...ww', '.rwwwwww', '.wwwWWww', '.wwwwWW.', '..wwww..', '..y..y..'],
       'step':  ['.rr.....', '.ww....w', 'ykw...ww', '.rwwwwww', '.wwwWWww', '.wwwwWW.', '..wwww..', '...yy...'],
       'peck':  ['........', '.......w', '......ww', '..wwwwww', '.wwwWWww', '.wwwwWW.', 'rkwwww..', 'yr.y.y..']}
WHITE = {'w': '#FFF8E4', 'W': '#DCC4AC', 'r': '#F03C3C', 'y': '#F8A82C', 'k': INK}
RUSSET = {'w': '#D07038', 'W': '#984428', 'r': '#E83830', 'y': '#F8C040', 'k': INK}
BUFF = {'w': '#F0B850', 'W': '#C07C30', 'r': '#E83830', 'y': '#F89830', 'k': INK}


def hen(pose, pal, x, feet, right=False):
    """A hen eight pixels wide, her feet on row `feet`."""
    px = {(i, j): pal[ch] for j, row in enumerate(HEN[pose]) for i, ch in enumerate(row) if ch != '.'}
    return outlined({(x + (7 - i if right else i), feet - 7 + j): c for (i, j), c in px.items()}, INK)


def walk(lay):
    """The white hen, frame by frame: (pose, x, feet, facing right), None when she is in bed.
    Each pose holds two frames or more; she goes two pixels along and one up a step."""
    dx, dy = lay.door
    foot = [(dx + 12, dy + 5), (dx + 10, dy + 5), (dx + 8, dy + 4), (dx + 6, dy + 3), (dx + 4, dy + 2),
            (dx + 2, dy + 1), (dx - 1, dy + 1), (dx - 4, dy + 1)]
    out = [('stand', *foot[0], False)] * 4 + [('peck', *foot[0], False)] * 3 + [('stand', *foot[0], False)] * 2
    for i, p in enumerate(foot[1:]):
        out += [('step' if i % 2 == 0 else 'stand', *p, False)] * 2
    out += [None] * 7
    for i, p in enumerate(reversed(foot[:-1])):
        out += [('step' if i % 2 == 0 else 'stand', *p, True)] * 2
    out += [('stand', *foot[0], True)] * (FRAMES - len(out))
    assert len(out) == FRAMES
    return out


def pecks(spans, k):
    return 'peck' if any(a <= k < b for a, b in spans) else 'stand'


# ---- the two layouts

class Layout:
    def __init__(self, art):
        self.art = art
        if art:
            self.coop, self.crow, self.can = (2, 12), (29, 25), (46, 32)
            self.others = [(RUSSET, 28, 20, False, ((6, 10), (28, 32))), (BUFF, 4, 40, True, ((14, 18), (38, 42)))]
        else:
            self.coop, self.crow, self.can = (1, 28), (32, 31), (43, 44)
            self.others = [(BUFF, 2, 52, True, ((14, 18), (38, 42)))]
        self.door = (self.coop[0] + 11, self.coop[1] + 14)


DIAL = ['....wwwwwww....', '..wwnnnnnnnww..', '.wnnnnnnnnnnnw.', '.wnnnnnnnnnnnw.', 'wnnnnnnnnnnnnnw', 'wnnnnnnnnnnnnnw',
        'wnnnnnnnnnnnnnw', 'wwwwwwwwwwwwwww']
SUN, MOON = ['.yy.', 'yYYy', 'yYyy', '.yy.'], ['.ww.', 'ww..', 'ww.w', '.ww.']


def dial(k, x=1, y=1):
    """The art version's little clock: a wheel behind a half-round window, the sun at the top of
    it in the afternoon and the moon in the evening, turning in whole pixels, each place held two frames."""
    sky = at(sprite(DIAL, {'w': '#D8A85C', 'n': '#26306C'}), x, y)
    out = outlined(sky, '#120C1C')
    hold = {p for p, c in sky.items() if c == '#26306C'}
    for spr, half in ((SUN, 0.0), (MOON, 0.5)):
        a = 2 * math.pi * (k // 2 * 2 / FRAMES + half)
        cx, cy = round(x + 7.4 + 5 * math.sin(a)), round(y + 6.2 - 3.6 * math.cos(a))
        out.update({p: c for p, c in at(sprite(spr, {'y': '#FFC83C', 'Y': '#FFF0A0', 'w': '#E8F0FF'}), cx - 1, cy - 1).items()
                    if p in hold})
    return out


def still(lay):
    s = Scene(lay.art)
    if lay.art:
        grass(s, 8)
        ploughed(s, 9)
        fence(s, 20, 44, 12)
        path = [(x, y) for y in range(30, 36) for x in range(12, 50) if abs(y - 32.5 - 0.8 * math.sin(x * 0.4)) < 2.4]
        path += [(x, y) for y in range(28, 34) for x in range(44, 50)]
        for x, y in path:
            s.put(x, y, SOIL[4 if noise(x // 2, y, 4) > 0.2 else 3])
        farmhouse(s, 42, 5)
        field(s, 0, 45, (43, 49, 55, 61), 40)
        field(s, 46, 63, (51, 61), 41)
    else:
        grass(s, 28)
        ploughed(s, 27)
        fence(s, 20, 52, 29)
        # the farmhouse's corner
        for y in range(36, 48):
            for x in range(52, N):
                s.put(x, y, PLASTER[0] if y == 36 else PLASTER[1] if y == 37 else PLASTER[2])
            s.put(52, y, WOOD[3])
        for x in range(52, N):
            s.put(x, 46, STONE[2 if x % 4 else 1])
            s.put(x, 47, STONE[1 if x % 4 else 0])
        shingles(s, 50, 28, 14, 9, FARM, inset=3, right=False)
        window(s, 56, 39, 5, 4)
        field(s, 0, 47, (52, 57, 62), 49)
        field(s, 48, 63, (61,), 50)
    coop(s, *lay.coop)
    ramp(s, lay.door[0] + 7, lay.door[1] + 1)
    lantern(s, lay.coop[0] + 19, lay.coop[1] + 7)
    if lay.art:
        sprouts(s, (13, 19, 25), 43)
        greens(s, range(1, 44, 9), 49)
        pumpkins(s, range(1, 40, 10), 55)
        greens(s, range(4, 44, 9), 62)
        corn(s, (48, 56), 53)
        corn(s, (46, 52, 59), 62)
    else:
        sprouts(s, range(12, 34, 6), 52)
        greens(s, range(2, 46, 9), 57)
        pumpkins(s, range(0, 46, 10), 62)
        corn(s, (54, 60), 57)
        corn(s, (50, 57), 63)
    scarecrow(s, *lay.crow)
    can(s, *lay.can)
    return s


def scene_at(lay, base, k):
    s = base.copy()
    if lay.art:
        s.lay(dial(k), fixed=True)
    s.lay(cuff(*lay.crow, (k // 8) % 3 == 1), near=0.2)
    for pal, x, feet, right, spans in lay.others:
        s.cast([(x + i, feet + 1) for i in range(1, 11)], 0.35)
        s.lay(hen(pecks(spans, k), pal, x, feet, right), near=0.3)
    w = walk(lay)[k]
    if w:
        pose, x, feet, right = w
        px = hen(pose, WHITE, x, feet, right)
        dx, dy = lay.door
        if x < dx:                     # indoors: behind the door's frame and sill
            px = gk.clip(px, dx, dy - 6, dx + 5, dy)
        s.lay(px, near=0.2)
        first = k - 1 if k and walk(lay)[k - 1] == w else k
        s.when.update({p: dusk(first) for p in px})
    return s


# ---- the palette

# The large flat areas, and how many evenly spaced steps from day to evening each is given in the
# palette, so that the light moves over them in steps of a few levels.
EVEN = {GRASS[3]: 18, SOIL[2]: 10, SOIL[3]: 10, SOIL[4]: 8}


def fit(frames, n, fixed):
    """Fit the frames' colours to n, keeping `fixed` exact and EVEN's steps: k-means weighted by how many pixels
    and frames each colour fills (its root, so small things keep their colours too)."""
    from collections import Counter
    cnt = Counter(c for f in frames for c in f.values())
    cols = [c for c in cnt if c not in fixed]
    X = np.array([rgb(c) for c in cols], float)
    S = np.array([1.1, 1.5, 0.8])                # the eye's share of red, green, blue
    X = X * S
    W = np.array([cnt[c] for c in cols], float) ** WEIGHT
    n -= len(fixed)
    pins = [grade(c, i / (m - 1)) for c, m in EVEN.items() for i in range(m)]
    pins += [mix(grade(off, t), on, lamps(t)) for off, on in (GLASS, PANE) for t in (0.35, 0.45, 0.55, 0.65, 0.75, 0.85)]
    pins = np.array([rgb(c) for c in pins], float) * S
    if len(cols) > n:
        cen = list(pins)
        d = ((X[:, None] - pins[None]) ** 2).sum(-1).min(axis=1)
        for _ in range(n - len(pins)):
            cen.append(X[np.argmax(d * np.sqrt(W))])
            d = np.minimum(d, ((X - cen[-1]) ** 2).sum(1))
        cen = np.array(cen)
        for _ in range(30):
            lab = np.argmin(((X[:, None] - cen[None]) ** 2).sum(-1), axis=1)
            for j in range(len(pins), n):
                m = lab == j
                if m.any():
                    cen[j] = (X[m] * W[m, None]).sum(0) / W[m].sum()
        lab = np.argmin(((X[:, None] - cen[None]) ** 2).sum(-1), axis=1)
        err = np.sqrt(((X - cen[lab]) ** 2).sum(-1))
        print(f'palette: {len(cols)} colours to {n}, mean error {np.average(err, weights=W):.1f}, worst {err.max():.1f}')
        to = {c: hexc(cen[lab[i]] / S) for i, c in enumerate(cols)}
        return [{p: to.get(c, c) for p, c in f.items()} for f in frames]
    return frames


def luma(c):
    return float(np.dot(rgb(c), (0.299, 0.587, 0.114)))


def settle(frames, step=12):
    """No pixel turns brighter and darker again, or the other way, by `step` luma or more within a
    single frame (the light stepping just as a hen leaves): it takes the next frame's colour."""
    for p in frames[0]:
        for k in range(len(frames)):
            a, b, c = (luma(frames[(k + i) % len(frames)][p]) for i in (-1, 0, 1))
            if min(abs(b - a), abs(c - b)) >= step and (b - a) * (c - b) < 0:
                frames[k][p] = frames[(k + 1) % len(frames)][p]
    return frames


def pictures():
    """Every frame of the face and of the art version, in one palette."""
    out, fixed = [], set()
    for art in (False, True):
        lay = Layout(art)
        base = still(lay)
        fixed |= {base.px[p] for p in base.fixed}
        out += [scene_at(lay, base, k).lit(k) for k in range(FRAMES)]
    out = fit(out, COLOURS, fixed)
    return settle(out[:FRAMES]), settle(out[FRAMES:])


PICTURES = None


def paint(v):
    """Print the frames: what never changes goes into the backdrop, the rest into one layer."""
    global PICTURES
    PICTURES = PICTURES or pictures()
    frames = PICTURES[v.art]
    moving = [dict() for _ in frames]
    for p in frames[0]:
        cs = [f[p] for f in frames]
        v.back.put(*p, C(cs[0]))
        if len(set(cs)) > 1:
            assert v.art or not near_calm(*p), f'{p} changes beside the clock'
            for k, c in enumerate(cs):
                moving[k][p] = c
    v.anim('evening', moving, role='light', lit=False)


def light_steps(art):
    """How much the light alone (nothing moving) changes a pixel in one step: the largest change
    of luma, and the largest mean change over the panel's lit pixels."""
    frames = PICTURES[art]
    lay = Layout(art)
    base = still(lay)
    moved = set()
    for k in range(FRAMES):
        s = scene_at(lay, base, k)
        moved |= {p for p in s.px if s.px[p] != base.px[p]}
    pts = [p for p in base.px if p not in base.fixed and p not in moved]
    lum = np.array([[np.dot(rgb(f[p]), (0.299, 0.587, 0.114)) for p in pts] for f in frames])
    d = np.abs(np.roll(lum, -1, axis=0) - lum)
    return f'{d.max():.1f}', f'{d.mean(axis=1).max():.1f}'


if __name__ == '__main__':
    _, problems, code = gk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    for art in (False, True):
        print('light steps (luma 0-255), worst pixel and worst mean:', 'art' if art else 'face', *light_steps(art))
    gk.finish(problems, code)
