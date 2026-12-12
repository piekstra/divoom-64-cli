"""cave-explorer: Cave Explorer, a screen from an exploration game of our own, seen from the side. A tall
shaft in a deep cave: rounded rock with moss and hanging roots, blue-green mushrooms that glow, a
thin waterfall, and far pillars of rock in a teal and violet haze. High on the right a golden boot with
a small wing floats over a mossy pedestal. A little caver in a round lamp helmet, a red scarf and a
satchel is the only other warm thing. A map of square rooms sits in the corner, the present one lit.

The story, once a loop: the caver stands on the floor and looks up, crouches, jumps to the right wall
and clings, springs to the left wall and clings, and leaps on to the ledge. They reach up and the
boot's light swells over the rocks, and on the map the next room lights. They walk on past the
pedestal and off the screen, and in by the passage at the lower left: the next room, which has the same
shape. The map slides along by one room meanwhile, and as every room on it is like the last it ends
just as it began, so the loop has no seam.

How the cave is lit: everything has its own colour, how much of it shows in the cave's own dim light,
and how much of each light it takes: the mushrooms' (a slow breath), the boot's and the helmet lamp's,
which goes where the caver goes. On the face the cave is dark behind the clock and takes no light
there, the ledge is lower and the climb shorter; the art version climbs the whole panel."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import games_kit as gk  # noqa: E402
from games_kit import C, N, mix, rgb, hexc, sprite, at, outlined, noise, near_calm, stops_colour  # noqa: E402

SLUG = 'cave-explorer'
FRAMES = 48
SPEED = 200
META = {"title": "Cave Explorer", "category": "creative",
        "description": "Deep in a glowing cave, a little caver leaps from wall to wall up to a golden winged boot. "
                       "#platformer #retrogaming #pixelart"}

INK = '#0C0A18'
LEFT, RIGHT = 12, 43                   # the last column of the left wall, the first of the right one
FLOOR = 61                             # the first row of the floor
TUNNEL = 47                            # the roof of the passage at the lower left

# ---- when things happen (frames)

LOOK, CROUCH = 4, 8
JUMP1, CLING1 = 10, 13
JUMP2, CLING2 = 17, 20
JUMP3, LAND = 24, 28
STAND, REACH = 29, 30
LEAVE, GONE, ENTER = 37, 43, 43


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def swell(k):
    """The boot's light: 0 at rest .. 1 at its brightest."""
    return round(10 * (ease((k - 29) / 6) - ease((k - 35) / 9))) / 10


def breath(k, phase):
    """A mushroom's light, 0 .. 1: one slow breath a loop."""
    return round(8 * (0.5 + 0.5 * math.cos(2 * math.pi * (k / FRAMES + phase)))) / 8


def luma(c):
    r, g, b = rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


def patch(x, y, seed):
    """Noise with soft edges: the random value at each whole (x, y), eased between them."""
    i, j = math.floor(x), math.floor(y)
    u, w = (t * t * (3 - 2 * t) for t in (x - i, y - j))
    a, b, c, e = (noise(i + m, j + n, seed) for m, n in ((0, 0), (1, 0), (0, 1), (1, 1)))
    return (a * (1 - u) + b * u) * (1 - w) + (c * (1 - u) + e * u) * w


# ---- the cave's shape

class Plan:
    """Where everything stands in a version."""

    def __init__(self, art):
        self.art = art
        self.ledge = 27 if art else 43                  # the top row of the upper ledge
        self.boot = (50, 3 if art else 20)
        self.lamp = (57, 8 if art else 25)              # the middle of the boot's light
        self.cling1 = 49 if art else 54                 # the caver's feet on the right wall
        self.cling2 = 38 if art else 48                 # and on the left wall
        self.solid = {(x, y) for y in range(N) for x in range(N) if self.rock(x, y)}
        # mushrooms: the foot of the stalk, which shape, and when each is brightest
        if art:
            self.shrooms = [(6, 14, 'big', 0.0), (11, 14, 'small', 0.1), (38, 60, 'big', 0.45), (33, 60, 'small', 0.5)]
            self.crystals = [(2, 14, 'small'), (25, 60, 'small'), (55, 45, 'big')]
        else:
            self.shrooms = [(4, 34, 'big', 0.0), (9, 34, 'small', 0.1), (38, 60, 'big', 0.45), (33, 60, 'small', 0.5)]
            self.crystals = [(25, 60, 'small')]

    def rock(self, x, y):
        if y >= FLOOR:
            return True
        if x <= 21 and TUNNEL <= y:
            return False
        if self.art:
            top = 1.6 + 1.6 * math.sin(x * 0.5 + 1) + (2.5 if 13 <= x <= 20 else 0) + (3.2 if 38 <= x <= 46 else 0)
            if x < 50 and y < top:
                return True
            face = LEFT
            if y < 15:                                   # a hollow over a shelf for the mushrooms
                return x < 2 + (2.5 if y < 4 else 0)
            if y < 19:
                face = LEFT + 3 - (y - 15)
            elif y < 24:
                face = LEFT - 1
            if y > 41:
                face = LEFT + (1 if y < 45 else 0)
            if x <= face:
                return True
        else:
            if y < 35 and x <= 9:
                if y > 23:
                    return x < 1 + (y < 26) * 2
                return x <= 5 + round(2.2 * math.sin(y * 0.4 + 2.2) + 1.2 * math.sin(y * 0.9))
            if 35 <= y and x <= LEFT - (y < 37) + (y in (44, 45)):
                return True
            if y <= 14 and x >= 59 - round(1.8 * math.sin(y * 0.45) + y * -0.14 + 1):
                return True
        if y >= self.ledge:
            if self.art and math.hypot((x - 55) / 7.6, (y - 40.5) / 6.2) < 1 and y < 46:
                return False                             # a hollow with crystals in it
            return x >= RIGHT + (y == self.ledge)
        return False


# ---- painting: {pixel: (its own colour, how much shows in the cave's own light, how much light it takes)}

ROCK = ['#171430', '#221F44', '#312F5E', '#45487C', '#62709E', '#8CA2C4']
MOSS = ['#1C4A50', '#2C7264', '#46A078', '#86D494']
ROOT = ['#4C3A5C', '#7A5C7C']


def cells(x, y, seed, w=8.0, h=6.5):
    """The boulder a pixel belongs to: (how near its middle's light side, how near a crack)."""
    best = []
    gi, gj = math.floor(x / w), math.floor(y / h)
    for i in range(gi - 1, gi + 2):
        for j in range(gj - 1, gj + 2):
            cx = (i + 0.5 * (j % 2) + 0.2 + 0.6 * noise(i, j, seed)) * w
            cy = (j + 0.2 + 0.6 * noise(i, j, seed + 1)) * h
            best.append((math.hypot((x - cx) / w, (y - cy) / h), cx, cy))
    best.sort()
    d, cx, cy = best[0]
    return ((cx - x) / w * 0.5 + (cy - y) / h), best[1][0] - d


def paint_rock(d, plan):
    """The rock: rounded boulders lit from above, a bright rim at the open air and dark deep inside."""
    S = plan.solid
    for (x, y) in S:
        near = min((math.hypot(i, j) for i in range(-6, 7) for j in range(-6, 7)
                    if (x + i, y + j) not in S and 0 <= x + i < N and 0 <= y + j < N), default=7)
        side, crack = cells(x, y, 41)
        t = 2.45 + 2.7 * side - 0.20 * max(0, near - 1.5)
        if crack < 0.11:
            t -= 1.5
        if near <= 1:
            t = max(t, 2.2) + 1.0
            if (x, y + 1) not in S and (x, y - 1) in S:
                t -= 1.4
        d[(x, y)] = (ROCK[max(0, min(5, int(t + 0.5)))], 0.88, 1.0)


def paint_far(d, plan):
    """The haze in the shaft and the shapes of rock far off in it."""
    sky = [(0, '#12122E'), (16, '#16204A'), (38, '#1B4462'), (60, '#256470')] if plan.art else \
          [(0, '#05050C'), (24, '#080A18'), (30, '#0C1428'), (44, '#16384E'), (60, '#225C68')]
    for y in range(N):
        for x in range(N):
            haze = stops_colour(sky, y + 1.5 * math.sin(x * 0.3))
            c = haze
            # farthest: pale pillars; nearer: violet spires from above and below
            a = 21.5 + 1.2 * math.sin(y * 0.25) + abs(y - 36) ** 1.5 * 0.012
            b = 36.5 + 1.0 * math.sin(y * 0.31 + 2)
            if abs(x - a) < 2.6 + abs(y - 38) ** 1.4 * 0.02 or abs(x - b) < 1.8 + abs(y - 34) ** 1.4 * 0.025:
                c = mix(haze, '#2C2C6C', 0.36)
            low = 48 + abs(x - 34) * 1.1 if x > 27 else 45 + abs(x - 21) * 1.9
            if y > low or y > 56 + math.sin(x * 0.8):
                c = mix(haze, '#241C50', 0.62)
            if plan.art:
                up = max(17 - abs(x - 17) * 2.6, 12 - abs(x - 37) * 2.2, 7)
                if y < up:
                    c = mix(haze, '#241C50', 0.62)
            d[(x, y)] = (c, 1.0, 0.45)
    # behind the pedestal: the near back wall, in soft folds, dark enough to show the boot
    top = 0 if plan.art else 24
    for y in range(top, plan.ledge):
        for x in range(42, N):
            edge = 46 + 2.4 * math.sin(y * 0.42 + 1) - (2 if y > plan.ledge - 5 else 0)
            if x < edge:
                continue
            v = patch(x / 5, y / 4, 23)
            c = '#1E1C40' if v < 0.42 else '#2A2850' if v < 0.68 else '#37386A'
            fade = 1 if plan.art else ease((y - 23) / 9)
            if x < edge + 1:
                c = '#37386A'
            d[(x, y)] = (mix(d[(x, y)][0], c, fade), 0.80, 1.0)
    # the passage at the lower left, opening on the haze of the cave beyond
    for y in range(TUNNEL, FLOOR):
        for x in range(0, 18):
            u = (x + 1.2 * math.sin(y * 0.7)) / LEFT
            c = stops_colour([(0, '#2C7C84'), (5, '#1E4C68'), (12, '#16284C')], min(12, 12 * u))
            if y > FLOOR - 3 - 1.5 * math.sin(x * 0.7 + 1) - 2 * (1 - u):
                c = mix(c, '#16204A', 0.6)
            d[(x, y)] = (mix(c, d[(x, y)][0], ease((x - 4) / 13)), 0.95, 0.5)
    if plan.art:                                         # the hollow's back wall
        for y in range(34, 46):
            for x in range(47, N):
                d[(x, y)] = ('#1A1638' if patch(x / 4, y / 3, 31) < 0.55 else '#26204C', 0.9, 1.0)
    else:                                                # a spur of rock far off, where the water comes out
        for x in range(25, 43):
            roof = 30 + (x in (25, 26, 35, 36, 37)) - (x in (40, 41, 42))
            for y in range(roof, FLOOR):
                if y - roof > 2 and x < 31.5 + 1.3 * math.sin(y * 0.55) + 0.8 * math.sin(y * 1.3):
                    continue
                c = '#34487E' if y == roof else '#2A3468' if (x + (y // 9)) % 5 < 2 else '#222A5A'
                if y == roof + 2 and x < 31:
                    c = '#1A2048'
                d[(x, y)] = (mix(c, d[(x, y)][0], ease((y - 32) / 20)), 1.0, 0.4)


def paint_growth(d, plan):
    """Moss along the tops, roots and moss hanging from the undersides."""
    S = plan.solid
    for (x, y) in sorted(S):
        if (x, y - 1) in S or y == 0:
            continue
        if not plan.art and y < 30:
            continue
        if plan.art and 45 < x < 49 and 36 < y < 46:
            continue
        v = noise(x, y, 7)
        d[(x, y)] = (MOSS[3 if v > 0.72 else 2], 0.78, 1.0)
        if (x, y + 1) in S:
            d[(x, y + 1)] = (MOSS[1 if v > 0.25 else 0], 0.78, 1.0)
        if v > 0.62 and (x, y + 2) in S:
            d[(x, y + 2)] = (MOSS[0], 0.78, 1.0)
    if plan.art:
        roots = [(16, 7, 8), (19, 6, 4), (40, 6, 9), (43, 6, 5), (4, 47, 4), (9, 47, 3), (14, 18, 5)]
    else:
        roots = [(4, 47, 4), (9, 47, 3), (2, 24, 4), (61, 15, 4)]
    for x, y, n in roots:
        while (x, y) in S:
            y += 1
        while (x, y - 1) not in S and y > 0:
            y -= 1
        for j in range(n):
            xx = x + (1 if (j + x) % 5 == 3 else 0)
            d[(xx, y + j)] = (ROOT[1] if j % 3 != 2 else ROOT[0], 0.8, 1.0)


CAPS = {'big': ['..WCCc..',
                '.CCCCcc.',
                'CWCCCCct',
                'tttttttt',
                '...Ss...',
                '...Ss...',
                '..SSs...'],
        'small': ['.WCc.',
                  'CCCct',
                  'ttttt',
                  '..s..',
                  '..s..']}
CAP_PAL = {'W': '#D8FFF0', 'C': '#4CE4CC', 'c': '#28B4B4', 't': '#127C90', 'S': '#9CE0DC', 's': '#5C9CB0'}
GEMS = {'big': ['....W......', '...WVv..W..', '...WVv.WVv.', 'W..WVv.WVv.', 'WV.WVvvWVv.', 'WVvWVvvWVvW', 'VVvVVvxVvvV', 'xVvxVvxVvxv'],
        'small': ['..W...', '.WVv..', '.WVvW.', 'WVVvVv', 'WVvvVv', 'Vvxvvx']}
GEM_PAL = {'W': '#CCC8FF', 'V': '#9088F0', 'v': '#6458C8', 'x': '#443C94'}
PEDESTAL = ['mMMmMMMmm',
            'aabbbmbcc',
            '.abbbbcc.',
            '..abbc...',
            '..abbc...',
            '..abbc...',
            '.aabbcc..',
            'aabbbbccc',
            'abbbbmcmc']
PEDESTAL_PAL = {'m': MOSS[2], 'M': MOSS[3], 'a': '#A0ACC8', 'b': '#7480A4', 'c': '#4C5480'}

# the upgrade: a laced climbing boot with one small wing at the ankle
BOOT = ['....YYYYo....W',
        '....OyyyO..WWw',
        '....YyyyoWWWwW',
        '....OyyyOWWwWw',
        '....YyyyoWwWW.',
        '..YYyyyyoWWW..',
        '.YWyyyyyow....',
        'YyyyyyyyO.....',
        'OOOOOOOOO.....',
        '.BBBB.BBB.....']
BOOT_PAL = {'Y': '#FFF6B8', 'y': '#FFD048', 'o': '#F0A028', 'O': '#B86818', 'W': '#FFFFF4', 'w': '#F4BC5C', 'B': '#8C4A18'}


def lay(d, px, amb=1.0, take=0.6):
    for p, c in px.items():
        if 0 <= p[0] < N and 0 <= p[1] < N:
            d[p] = (c, amb, take)


def scene(plan):
    """Everything that stands still."""
    d = {}
    paint_far(d, plan)
    paint_rock(d, plan)
    paint_growth(d, plan)
    for x, foot, kind in plan.crystals:
        rows = GEMS[kind]
        lay(d, outlined(at(sprite(rows, GEM_PAL), x - 3, foot - len(rows) + 1), '#1C1838'), 0.9, 0.7)
    for x, foot, kind, _ in plan.shrooms:
        rows = CAPS[kind]
        lay(d, at(sprite(rows, CAP_PAL), x - len(rows[0]) // 2, foot - len(rows) + 1), 0.86, 0.5)
    lay(d, outlined(at(sprite(PEDESTAL, PEDESTAL_PAL), 53, plan.ledge - 9), '#141028'), 0.75, 0.32)
    for x in range(53, 62):
        d[(x, plan.ledge)] = (MOSS[2], 0.75, 1.0)
    return d


# ---- what moves

FALL = (28, 31)                                          # the waterfall's columns


def waterfall(d, plan, k):
    """A thin fall in soft strands, two pixels lower each frame, into a small pool."""
    top = 3 if plan.art else 30
    for y in range(top, FLOOR):
        wide = (y * 5 // 16) % 4                         # where a strand at either side strays out
        for x in range(FALL[0] - 1, FALL[1] + 2):
            side = x < FALL[0] or x > FALL[1]
            if side and (y < top + 6 or wide != (0 if x < FALL[0] else 2)):
                continue
            w = (y - 2 * k + (0, 9, 4, 13, 6, 11)[x - FALL[0] + 1]) % 24 / 24
            s = 0.5 + 0.5 * math.cos(2 * math.pi * w)
            c = mix('#2C7490', '#8CD0D4', round(s * 5) / 5)
            near = (0.35 if side else 0.8 if x in FALL else 1.0) * (0.75 + 0.25 * (y - top) / (FLOOR - top))
            d[(x, y)] = (mix(d[(x, y)][0], c, near), 1.0, 0.3)
    for x, y in ((26, 60), (27, 60), (27, 59), (32, 59), (32, 60), (33, 60), (29, 60), (30, 60), (28, 60), (31, 60)):
        d[(x, y)] = ('#8CCCD4' if y == 60 else '#5CA0B4', 1.0, 0.3)
    for x in range(23, 37):
        d[(x, FLOOR)] = ('#68B4C0' if 26 <= x <= 33 else '#347C94', 1.0, 0.3)
        if 24 <= x <= 35:
            d[(x, FLOOR + 1)] = ('#286480', 1.0, 0.3)


HERO_PAL = {'h': '#E0983C', 'H': '#FFCC6C', 'd': '#A4582C', 'L': '#FFFCE0', 'l': '#FFE070', 'f': '#FFC498', 'F': '#CC8468',
            'n': '#7A4430', 'k': '#20142A', 'r': '#F44A3C', 'R': '#BC2C3C', 'c': '#CDB088', 'C': '#EED8AC', 'v': '#94745C',
            't': '#70402C', 's': '#8C5030', 'S': '#C07C44', 'p': '#6C5480', 'b': '#9C5C38'}
HEAD = ['...hhhh...',
        '..hHHhhh..',
        '.hHHhhhlL.',
        '.hhhhhhLL.',
        '.dddddddd.',
        '..nfkffk..',
        '..FffffF..']
BODY = ['..RrrrrR..',
        '.tcCCcc...',
        'ssctCcc...',
        'sSsvccc...']
POSES = {
    'stand': HEAD + BODY + ['..pp.pp...', '..bb.bbb..'],
    'walk1': HEAD + BODY + ['..pp..pp..', '.bb...bbb.'],
    'walk2': HEAD + BODY + ['...ppp....', '...bbbb...'],
    'look': ['..hhhhLL..',
             '.hHHhhlL..',
             'hHHhhhdf..',
             'hhhhhdkfk.',
             '.hhddffff.',
             '..nfffff..',
             '...FfffF..'] + BODY + ['..pp.pp...', '..bb.bbb..'],
    'crouch': HEAD[:6] + ['..RrrrrR..',
                          'ssccCccc..',
                          'sSvpppcc..',
                          '.bbb.bbb..'],
    'air': ['...hhhh.....',
            '..hHHhhh..f.',
            '.hHHhhhlLcf.',
            '.hhhhhhLLc..',
            '.ddddddddc..',
            '..nfkffkcC..',
            '..FffffFcc..',
            '..RrrrrRc...',
            '.tcCCcc.....',
            'ssctCcc.....',
            'sSsvpppppb..',
            '.ppp...pbb..',
            'bbb.........'],
    # clinging to a wall on the right, looking back over the shoulder
    'cling': ['...hhhh...f',
              '..hhHHhh.cf',
              '.Llhhhhh.cc',
              '.LLhhhhhhc.',
              '.ddddddddc.',
              '..kffkfncc.',
              '..FffffFcc.',
              '..RrrrrRC..',
              '..cccCCcss.',
              '.fcccctcSs.',
              '...vccvppbb',
              '....pppp.bb',
              '.....ppbb..'],
    'reach': ['..hhhhLL.ff.',
              '.hHHhhlL.ff.',
              'hHHhhhdf.cc.',
              'hhhhhdkfkcC.',
              '.hhddffffcC.',
              '..nfffffcC..',
              '...FfffFcc..',
              '..RrrrrRc...',
              '.tcCCccc....',
              'ssctCcc.....',
              'sSsvccc.....',
              '..pp.pp.....',
              '..bb.bbb....'],
}
LAMPS = {'look': (7, 0), 'reach': (7, 0), 'cling': (1, 2)}
# the scarf's loose end, from the knot at the caver's back
TAILS = {'hang': [(1, 7, 'r'), (0, 8, 'r'), (0, 9, 'R')], 'sway': [(1, 7, 'r'), (0, 7, 'r'), (-1, 8, 'r'), (-1, 9, 'R')],
         'fly': [(1, 7, 'r'), (0, 7, 'r'), (-1, 8, 'r'), (-2, 8, 'r'), (-3, 9, 'R')],
         'drop': [(1, 7, 'r'), (0, 6, 'r'), (-1, 5, 'r'), (-2, 5, 'R')],
         'cling': [(1, 7, 'r'), (0, 8, 'r'), (0, 9, 'r'), (-1, 10, 'R')]}


def hero_at(k, plan):
    """(pose, left edge, row of the feet, facing left, scarf) in frame k, or None when off the screen."""
    up, floor = plan.ledge - 1, FLOOR - 1
    start, wall_r, wall_l, perch = 13, RIGHT - 11, LEFT + 1, 43

    def arc(i, n, a, b, fa, fb, bump):
        u = (i + 1) / (n + 1)
        return round(a + (b - a) * u), round(fa + (fb - fa) * u - bump * 4 * u * (1 - u))
    if k < 2 or k >= ENTER:
        i = (k - ENTER) % FRAMES
        return ('walk1' if i % 2 else 'walk2'), -11 + 4 * i, floor, False, 'sway'
    if k < LOOK:
        return 'stand', start, floor, False, 'hang'
    if k < CROUCH:
        return 'look', start, floor, False, 'hang'
    if k < JUMP1:
        return 'crouch', start, floor, False, None
    if k < CLING1:
        x, y = arc(k - JUMP1, CLING1 - JUMP1, start, wall_r, floor, plan.cling1, 3 if plan.art else 4)
        return 'air', x, y, False, 'fly'
    if k < JUMP2:
        return 'cling', wall_r, plan.cling1, False, None
    if k < CLING2:
        x, y = arc(k - JUMP2, CLING2 - JUMP2, wall_r, wall_l, plan.cling1, plan.cling2, 4)
        return 'air', x, y, True, 'fly'
    if k < JUMP3:
        return 'cling', wall_l, plan.cling2, True, None
    if k < LAND:
        x, y = arc(k - JUMP3, LAND - JUMP3, wall_l, perch, plan.cling2, up, 6 if plan.art else 4)
        # on the face the leap stays below the date
        return 'air', x, y if plan.art else max(y, 40), False, 'fly' if plan.art or k < LAND - 1 else 'drop'
    if k < STAND:
        return 'crouch', perch, up, False, None
    if k < REACH:
        return 'look', perch, up, False, 'hang'
    if k < LEAVE:
        return 'reach', perch, up, False, 'hang'
    x = perch + (4, 9, 14, 19, 24, 24)[k - LEAVE]
    return (('walk1' if k % 2 else 'walk2'), x, up, False, 'sway') if x < N else None


def hero(k, plan):
    """The caver's pixels, and where the lamp is."""
    now = hero_at(k, plan)
    if now is None:
        return {}, None
    pose, x, feet, left, tail = now
    rows = POSES[pose]
    w, top = len(rows[0]), feet - len(rows) + 1
    px = sprite(rows, HERO_PAL)
    if tail:
        px = {**{(i, j): HERO_PAL[c] for i, j, c in TAILS[tail]}, **px}
    lx, ly = LAMPS.get(pose, (8, 2))
    if left:
        px = {(w - 1 - i, j): c for (i, j), c in px.items()}
        lx = w - 1 - lx
    return {(x + i, top + j): c for (i, j), c in px.items()}, (x + lx, top + ly)


def dust(k, plan):
    """Puffs where the caver meets a wall, spreading and thinning over four frames."""
    out = {}
    for t0, x, y, way in ((CLING1, RIGHT - 1, plan.cling1, -1), (CLING2, LEFT + 1, plan.cling2, 1)):
        i = k - t0
        if 0 <= i < 4:
            for dx, dy in (((0, 1), (1, 1), (0, 2), (1, 2)), ((0, 2), (1, 2), (3, 1), (0, 3), (1, 3), (2, 2)),
                           ((0, 3), (1, 3), (3, 2), (4, 2), (0, 4), (4, 1)), ((1, 4), (4, 2), (5, 1)))[i]:
                out[(x + way * dx, y + dy)] = mix('#A8B0CC', '#54688C', i / 3)
    return out


# ---- the display

MAP = (45, 49, 63, 63)                                   # the map's frame
STEP = (7, -3)                                           # from one room to the next
PIP = ['.W.', 'WCc', 'Ccc', '.c.']


def map_panel(k):
    """The map: rooms already seen are filled, the present one lit, those ahead outlined. It slides by one
    room as the caver walks into the next."""
    x0, y0, x1, y1 = MAP
    out = {}
    go = ease((k - 33) / 6)
    slide = max(0, k - 40) if k >= 40 else 0            # 0 .. 7
    ox, oy = -slide, round(slide * 3 / 7)
    seen, lit, line, dark = '#2C6C84', '#9CF4E0', '#3C7890', '#0B1024'
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            corner = x in (x0, x1) and y in (y0, y1)
            edge = x in (x0, x1) or y in (y0, y1)
            out[(x, y)] = INK if corner else '#5C86A4' if edge else dark

    def put(x, y, c):
        if x0 < x + x0 + 1 < x1 and y0 < y + y0 + 1 < y1:
            out[(x + x0 + 1, y + y0 + 1)] = c
    for i in range(-2, 4):
        rx, ry = 6 + STEP[0] * i + ox, 4 + STEP[1] * i + oy
        light = (1 - go) if i == 0 else go if i == 1 else 0.0
        known = 1.0 if i <= 0 else go if i == 1 else 0.0
        fill = mix(mix(dark, seen, known), lit, round(light * 6) / 6)
        rim = mix(line, lit, round(light * 6) / 6)
        for y in range(5):
            for x in range(5):
                put(rx + x, ry + y, rim if x in (0, 4) or y in (0, 4) else fill)
        for x in (5, 6):                                 # the way on, from its top right
            put(rx + x, ry + 1, line)
        put(rx + 2, ry + 5, line)                        # and a little room below
        for y in range(3):
            for x in range(3):
                put(rx + 1 + x, ry + 6 + y, line if (x, y) != (1, 1) else dark)
    return out


def pips(plan):
    """Three points of energy: little blue-green drops."""
    out = {}
    for i in range(3):
        out.update(at(sprite(PIP, {'W': '#E0FFFA', 'C': '#58E8D8', 'c': '#2498A8'}), 1 + 4 * i, 1))
    return outlined(out, INK)


# ---- light

WARM = np.array((1.0, 0.70, 0.30))
LAMP = np.array((0.85, 0.66, 0.40))
GLOW = np.array((0.16, 0.78, 0.72))
YY, XX = np.mgrid[0:N, 0:N].astype(float)


def falloff(cx, cy, r, power):
    return np.clip(1 - np.hypot(XX - cx, YY - cy) / r, 0, 1) ** power


def quant(a, n=12):
    return np.round(a * n) / n


class Lights:
    """How much of each light falls on each pixel of a version."""

    def __init__(self, plan):
        self.plan = plan
        # 0 beside the clock on the face .. 1 a few pixels off (always 1 in the art version)
        self.open = np.ones((N, N)) if plan.art else \
            np.clip(np.hypot(np.maximum(0, np.maximum(9 - XX, XX - 55) + 0.0), np.maximum(0, YY - 27)) / 5, 0, 1)
        if not plan.art:
            inside = (XX >= 10) & (XX <= 54) & (YY <= 27)
            self.open[inside] = 0
        self.up = np.ones((N, N)) if plan.art else np.clip((YY + 4) / 30, 0.25, 1)

    def at(self, k):
        s = swell(k)
        p = self.plan
        # the boot's light: its still part, and the swell
        rest = falloff(*p.lamp, 19, 1.7) * 0.95
        more = (falloff(*p.lamp, 44, 1.5) * 1.15 + falloff(*p.lamp, 18, 1.2) * 0.35) * s
        still = np.where(self.open > 0, 1, 0.35) if not p.art else 1
        out = quant(rest * still + more * self.open)[..., None] * WARM
        green = np.zeros((N, N))
        for x, foot, kind, phase in p.shrooms:
            r = {'big': 15, 'small': 10}[kind]
            b = breath(k, phase)
            green = np.maximum(green, falloff(x, foot - 3, r, 1.5) * (0.62 + 0.38 * b))
        out = out + quant(green * np.where(self.open > 0, self.open, 0))[..., None] * GLOW
        # the lamp's light follows a little behind, so that no quick step of it blinks on the rock
        helmet = np.zeros((N, N))
        for j in (k - 1, k, k + 1):
            lamp = hero((REACH if LAND <= j % FRAMES < REACH else j) % FRAMES, p)[1]
            if lamp:
                helmet += falloff(*lamp, 13, 1.5) * (0.06 if LEAVE <= j < GONE else 0.18)
        out = out + quant(helmet * self.open, 10)[..., None] * LAMP
        return out, self.halo(s)

    def halo(self, s):
        """The soft light in the air round the boot itself, which shows even on the dark."""
        still = np.clip((XX - 51) / 3, 0, 1) if not self.plan.art else 1
        a = falloff(*self.plan.lamp, 12, 1.5) * 0.36 * still + falloff(*self.plan.lamp, 20, 1.6) * 0.34 * s * self.open
        return quant(a, 20)[..., None] * np.array((255, 168, 64))


def compose(k, plan, still, lights):
    d = dict(still)
    waterfall(d, plan, k)
    lay(d, dust(k, plan), 1.0, 0.2)
    man = hero(k, plan)[0]
    quick = k < 2 or JUMP1 <= k < CLING1 or JUMP2 <= k < CLING2 or JUMP3 <= k < LAND or k >= LEAVE
    if quick:                                            # softer eyes: a dark dot passing by would blink
        man = {p: '#7A4434' if c == HERO_PAL['k'] else c for p, c in man.items()}
    edge = {p: c for p, c in outlined(man, INK).items() if plan.art or not near_calm(*p)}
    for p, c in edge.items():                            # in a quick move the dark edge is only a shade
        if p in d:
            d[p] = (mix(d[p][0], c, 0.55), d[p][1], 0.0) if quick or (REACH <= k and p[0] > 50) else (c, 1.0, 0.0)
    lay(d, man, 1.0, 0.12)
    base = np.zeros((N, N, 3))
    amb = np.zeros((N, N))
    take = np.zeros((N, N))
    for (x, y), (c, a, t) in d.items():
        if 0 <= x < N and 0 <= y < N:
            base[y, x], amb[y, x], take[y, x] = rgb(c), a, t
    grey = (base @ np.array((0.299, 0.587, 0.114)))[..., None]
    light, halo = lights.at(k)
    light = light * take[..., None]
    body = np.zeros((N, N))
    for (x, y) in list(man) + list(edge):
        if 0 <= x < N and 0 <= y < N:
            body[y, x] = 1
    halo = halo * (1 - 0.8 * body)[..., None]
    out = base * (amb * lights.up)[..., None] + (0.45 * base + 0.75 * grey + 8) * light + halo
    out = np.where(out < 190, out, 190 + (out - 190) * 0.45).clip(0, 255)
    f = {(x, y): hexc([int(v) for v in out[y, x]]) for y in range(N) for x in range(N)}
    f.update({p: c for p, c in at(sprite(BOOT, BOOT_PAL), *plan.boot).items()})
    f.update(map_panel(k))
    f.update(pips(plan))
    return {p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N}


def calm(frames, step=6):
    """Where a pixel would turn lighter, darker and lighter again (or the other way) in three
    frames running, by `step` luma or more each time, one of them takes the colour it has a
    frame before or after, or a neighbour's: the choice that looks most like the pixels round it,
    so that no stray dot is left. (From fishing_pier.py.)"""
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


def all_frames():
    """Both versions' frames, {art: frames}, fitted to one set of colours and then calmed: in that order,
    for the fitting can turn a small step of light into one big enough to show."""
    out = {}
    for art in (False, True):
        plan = Plan(art)
        still, lights = scene(plan), Lights(plan)
        out[art] = [compose(k, plan, still, lights) for k in range(FRAMES)]
    gk.fit_palette(out[False] + out[True], 236, keep=KEEP)
    for art in out:
        print('art' if art else 'face', 'pixels held back:', calm(out[art], 10))
    return out


def paint(v):
    """Print the frames: what never changes goes into the backdrop, the rest into one layer."""
    frames = FITTED[v.art]
    moving = [dict() for _ in frames]
    for p in frames[0]:
        cs = [f[p] for f in frames]
        v.back.put(*p, C(cs[0]))
        if len(set(cs)) > 1:
            assert v.art or not near_calm(*p), f'{p} changes beside the clock'
            for k, c in enumerate(cs):
                moving[k][p] = c
    v.anim('cave', moving, role='light', lit=False)


KEEP = set(HERO_PAL.values()) | set(BOOT_PAL.values()) | {INK}

if __name__ == '__main__':
    FITTED = all_frames()
    _, problems, code = gk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=KEEP)
    gk.finish(problems, code)
