"""adventure-room: Adventure Room, a screen from a point-and-click adventure game of our own. An old
sea captain's study at night, seen straight on: a big open book stands on the desk, its pages shining
blue-green. By it burns a candle; at the left an iron-bound chest sits under a padlock with a parrot on
its perch above, and round the room are crowded shelves, a ship in a bottle, a round window with the
moon over the sea, a brass telescope, a globe, a rolled map and a rug. The game's bar runs along the
foot: slots for a rope, a bottle and a key, and the words LOOK and USE.

The story, once a loop: the pointer waits by the locked chest, glides to the book and presses it. The
book's light swells and reaches the edges of the room, a page turns, and a small key rises from the
pages, hangs there and drops into its empty slot. The parrot turns its head to see. Then the light
eases, the pointer drifts back, and the key fades from the slot, which is left with its outline, so
the loop begins again honestly: the key is still in the book.

How the room is sorted: everything is painted in its own full colours, and each thing is then shown
by the light that falls on it: a dim blue night, the candle's warm light on the chest and the parrot,
and the book's, much the strongest. What shines by itself (the pages, the flame, the moon) and the
game's own marks (the pointer, the key, the bar) are not lit. On the face the dark wall behind the
clock takes no light, and the window and the shelf keep to the corners; the art version has a large
window, longer shelves and a string of flags."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import games_kit as gk  # noqa: E402
from games_kit import C, N, mix, rgb, hexc, sprite, at, outlined, text, noise, near_calm, stops_colour  # noqa: E402

SLUG = 'adventure-room'
FRAMES = 48
SPEED = 200
META = {"title": "Adventure Room", "category": "creative",
        "description": "A sea captain's study at night: a pointer clicks the glowing book, a page turns and "
                       "a small key rises. #adventuregame #retrogaming #pixelart"}

INK = '#080612'
BAR = 54                               # the first row of the game's bar
DESK = 44                              # the top of the desk
FLOOR = 47                             # the first row of the floor

# ---- when things happen (frames)

GO = 6                                 # the pointer sets off
PRESS = (14, 15)                       # it presses, a pixel down
TURN = 18                              # the page begins to turn
TURNS = (0.10, 0.18, 0.42, 0.64, 0.84, 0.92)     # how far over it is, frame by frame
RISE = 22                              # the key comes out of the pages
DROP = 30                              # it leaves for its slot
HOME = 34                              # it is in the slot
BACK = 36                              # the pointer drifts back
FADE = 42                              # the key begins to fade from the slot


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def swell(k):
    """The book's light: 0 at rest .. 1 at its brightest, in tenths."""
    return round(10 * (ease((k - 15) / 7) - ease((k - 32) / 9))) / 10


def breath(k):
    """The candle's light, 0 low .. 1 full: one slow breath a loop, low in the quiet part and rising
    and falling with the story, so the two never pull a pixel's light opposite ways."""
    return round(6 * (ease((k - 4) / 8) - ease((k - 38) / 9))) / 6


# ---- the room: {pixel: (its own colour, how much light it takes)}

WOOD = ['#2E1A1C', '#4E2C26', '#7A4630', '#A8663C', '#D09050', '#F0BE78']
WALL = [(0, '#2C2030'), (20, '#3A2838'), (47, '#5C3C48')]
SPINES = [('#A83C44', '#D8686C'), ('#3C6C94', '#6C9CC0'), ('#B88838', '#E8C068'), ('#3C7C5C', '#70AC84'), ('#7C4C88', '#A878B0'),
          ('#B8A488', '#E4D4B4'), ('#8C5034', '#BC7C54')]


class Room:
    """A picture in its things' own colours, each pixel with how much of the light it takes; `own`
    holds the pixels that shine by themselves."""

    def __init__(self, art):
        self.art = art
        self.px = {}
        self.own = {}

    def lay(self, px, take=1.0):
        for (x, y), c in px.items():
            if 0 <= x < N and 0 <= y < N:
                self.px[(x, y)] = (c, take)
                self.own.pop((x, y), None)

    def shine(self, px):
        self.own.update({p: c for p, c in px.items() if 0 <= p[0] < N and 0 <= p[1] < N})


def wall(r):
    """Dark panelling, a skirting board, floor boards and the rug."""
    px = {}
    for y in range(N):
        for x in range(N):
            c = stops_colour(WALL, y)
            if x % 9 == 4:
                c = mix(c, '#000000', 0.28)
            px[(x, y)] = c
    for x in range(N):
        px[(x, FLOOR - 2)] = WOOD[2]
        px[(x, FLOOR - 1)] = WOOD[1]
        for y in range(FLOOR, BAR):
            px[(x, y)] = WOOD[0] if y in (FLOOR, FLOOR + 4) or (x + 7 * (y > FLOOR + 4)) % 17 == 0 else WOOD[1]
    r.lay(px, 0.55)
    rug = {}
    for y in range(49, BAR):
        a, b = 12 - (y - 49) // 2, 51 + (y - 49) // 2
        for x in range(a, b + 1):
            edge = y == 49 or x in (a + 1, b - 1)
            rug[(x, y)] = ('#E8C88C' if y % 2 else '#8C3440') if x in (a, b) else '#D8A850' if edge else '#A83848'
            if y == 52 and (x - 32) % 6 in (0, 1) and a + 3 < x < b - 3:
                rug[(x, y)] = '#D8A850'
    r.lay(rug, 0.75)


def books(x0, x1, foot, seed, tallest=8):
    """A row of books standing on row `foot`, from x0 to x1: {pixel: colour}."""
    px = {}
    x, i = x0, seed
    while x <= x1:
        w = 2 + (noise(i, 3, seed) > 0.62)
        w = min(w, x1 - x + 1)
        h = tallest - int(noise(i, 9, seed) * 3.4)
        dark, light = SPINES[(i * 3 + seed) % len(SPINES)]
        for dx in range(w):
            for j in range(h):
                c = light if dx == 0 and w > 1 else dark
                if j in (1, h - 2) and w > 1:
                    c = mix(c, '#F0D890', 0.45)
                px[(x + dx, foot - j)] = c
        x += w
        i += 1
    return px


def board(x0, x1, y):
    px = {(x, y): WOOD[4] for x in range(x0, x1 + 1)}
    px.update({(x, y + 1): WOOD[1] for x in range(x0, x1 + 1)})
    return px


SHIP = ['..sssssss......',
        '.h..w..w.ss....',
        'h..ww.ww...ss..',
        's.www.www..ggCC',
        's.www.www..ggCC',
        's.bbbbbbb..ss..',
        '.saabbbaass....',
        '..sssssss......']
SMALL_SHIP = ['.ssssss....',
              'h..w..ws...',
              's.ww.ww.ss.',
              's.ww.ww.ggC',
              's.bbbbb.ggC',
              'saabbbaas..',
              '.ssssss....']
SHIP_PAL = {'s': '#84B8C8', 'h': '#E0FCFF', 'w': '#FFF0D0', 'b': '#C4683C', 'a': '#4C94B4', 'g': '#5C94A8',
            'C': '#E89C50', '.': '#1C3440'}


def bottle_ship(x, y, rows):
    """A ship in a bottle lying on its side, its neck and cork to the right."""
    px = {}
    for j, row in enumerate(rows):
        left = min(i for i, c in enumerate(row) if c != '.')
        right = max(i for i, c in enumerate(row) if c != '.')
        for i in range(left, right + 1):
            px[(x + i, y + j)] = SHIP_PAL[row[i]]
    return px


def shelves(r):
    if r.art:
        side, rows = 15, ((9, 1), (20, None), (31, 4))
    else:
        side, rows = 11, ((9, 1), (20, None))
    back = {(x, y): '#1C1018' for x in range(0, side) for y in range(0, rows[-1][0] + 2)}
    r.lay(back, 0.5)
    for foot, seed in rows:
        if seed is not None and not (r.art and foot == 31):
            r.lay(books(0, side - 1, foot - 1, seed), 1.0)
        r.lay(board(0, side, foot), 0.8)
    r.lay({(side, y): WOOD[3] for y in range(0, rows[-1][0] + 2)}, 0.8)
    r.lay(bottle_ship(0, 12 if r.art else 13, SHIP if r.art else SMALL_SHIP), 1.5)


def window(r):
    """The round window: the moon, its light on the sea, a brass rim with bolts."""
    cx, cy, rad = (33, 13, 12.4) if r.art else (59, 9, 6.4)
    own, rim = {}, {}
    sea = cy + (3 if r.art else 1)
    for y in range(N):
        for x in range(N):
            d = math.hypot(x - cx, y - cy)
            if d > rad + 0.2:
                continue
            if d > rad - (2.1 if r.art else 1.2):
                lit = (cx - x) + (cy - y)
                rim[(x, y)] = '#A87838' if lit > rad * 0.5 else '#7C5228' if lit > -rad * 0.6 else '#583820'
                if r.art and d < rad - 1.1:
                    rim[(x, y)] = '#3A2418'
            elif y < sea:
                own[(x, y)] = mix('#16285C', '#3A5C94', (y - (cy - rad)) / (sea - cy + rad))
            else:
                own[(x, y)] = '#1C4C70' if y == sea else '#123452' if (y - sea) % 3 else '#16405E'
    if r.art:
        for a in range(0, 360, 45):
            p = (round(cx + (rad - 0.6) * math.cos(math.radians(a + 22))), round(cy + (rad - 0.6) * math.sin(math.radians(a + 22))))
            rim[p] = '#E8B860'
        moon = (37, 8, 3.3)
        stars = [(27, 8), (30, 12), (26, 13), (31, 5)]
        path = [(36, 17, 3), (35, 19, 5), (37, 21, 2)]
    else:
        moon = (60.5, 6.5, 1.7)
        stars = [(56, 8)]
        path = [(59, 11, 3), (60, 13, 1)]
    for (x, y) in list(own):
        if math.hypot(x - moon[0], y - moon[1]) <= moon[2]:
            own[(x, y)] = '#FFF6D8' if not r.art or (x, y) not in ((36, 8), (38, 10), (39, 7)) else '#D8D0B8'
    for p in stars:
        own[p] = '#9CB8E0'
    for x, y, w in path:
        for i in range(w):
            own[(x + i, y)] = '#B8D0CC'
    r.shine({**rim, **own})


def flags(r):
    """Three signal flags on a line under the ceiling (art version), between the window and the corner."""
    a, b, c = '#E05048', '#F0C850', '#F4ECD0'
    blue = '#4C88C0'
    px = {(x, 3 - (x < 47)): '#C8A878' for x in range(45, N)}
    for x0, rows in ((48, ['AAAAA', 'ACCCA', 'ACCCA', 'AAAAA']), (54, ['BBDDD', 'BBDDD', 'BBDDD', 'BBDDD']),
                     (60, ['DDCC', 'DDCC', 'CCDD', 'CCDD'])):
        px.update(at(sprite(rows, {'A': a, 'B': b, 'C': c, 'D': blue}), x0, 4))
    r.lay(px, 1.2)


def telescope(r):
    """A brass telescope on three legs, looking up at the window: its wide end is the nearer to it."""
    x0, y0, way = (63, 35, -1) if r.art else (50, 35, 1)      # its eyepiece, and which way it leans
    px = {}
    for end in (-5, 5):
        for y in range(29, 48):
            px[(x0 + way * 7 + round(end * (y - 29) / 18), y)] = WOOD[4]
    for x in range(N):
        for y in range(N):
            along, off = way * (x - x0) - (y - y0), way * (x - x0) + (y - y0)
            if not 0 <= along <= 25:
                continue
            wide = 1 if along < 8 else 2 if along < 17 else 3
            if abs(off) > wide:
                continue
            c = '#E8B45C' if off < 0 or wide == 1 and off == 0 else '#B87830' if off < 2 else '#74401E'
            if along in (8, 9, 17, 18) or along >= 24:
                c = '#FFDC94' if off < 1 else '#985C28'
            px[(x, y)] = c
    r.lay(outlined(px, '#140C14'), 1.0)


GLOBE = ['...aaGG...',
         '.aaaGGGGa.',
         '.abGGGGaa.',
         'aabbGGaaaa',
         'aaabbGaaGa',
         'aaaabbaGGG',
         'aaaaGGaaGG',
         '.aaaGGGaa.',
         '.aaaaGGaa.',
         '...aaGa...']


def globe(r):
    """A globe on a turned stand: blue seas, sandy lands and a brass arc."""
    x0, y0 = 51, 38
    px = sprite(GLOBE, {'a': '#34789C', 'G': '#CCA864', 'b': '#CCA864'})
    for (x, y), c in list(px.items()):
        if x + y > 12:
            px[(x, y)] = mix(c, '#101838', 0.4)
        elif x + y < 6:
            px[(x, y)] = mix(c, '#FFFFFF', 0.22)
    px = at(px, x0, y0)
    for t in range(-100, 81, 3):
        a = math.radians(t)
        px[(round(x0 + 4.5 + 6.2 * math.cos(a)), round(y0 + 4.5 + 6.2 * math.sin(a)))] = '#C48C3C'
    px.update(at(sprite(['.dd.', 'DDDD', '.dd.', 'DDDDDD'], {'d': WOOD[3], 'D': WOOD[4]}), x0 + 3, y0 + 11))
    px[(x0 + 2, y0 + 14)] = WOOD[4]
    r.lay(outlined(px, '#140C14'), 1.15)


def desk(r):
    """The desk: a lit top, a drawer with two knobs, turned legs and the dark under it."""
    x0, x1 = 12, 49
    under = {(x, y): '#1C1018' for x in range(x0 + 4, x1 - 3) for y in range(DESK + 4, 49)}
    r.lay(under, 0.4)
    px = {}
    for x in range(x0, x1 + 1):
        px[(x, DESK)] = WOOD[5]
        px[(x, DESK + 1)] = WOOD[3]
        for y in (DESK + 2, DESK + 3, DESK + 4):
            px[(x, y)] = WOOD[2] if x0 < x < x1 else None
    for x in range(19, 43):
        px[(x, DESK + 2)] = WOOD[1]
        px[(x, DESK + 4)] = WOOD[3]
    px[(19, DESK + 3)] = px[(42, DESK + 3)] = WOOD[1]
    for x in (25, 36):
        px[(x, DESK + 3)] = '#FFD880'
    for a in (x0 + 2, x1 - 4):
        for y in range(DESK + 5, 52):
            w = 3 if y % 3 else 2
            for i in range(w):
                px[(a + i, y)] = WOOD[3] if i == 0 else WOOD[2]
    r.lay({p: c for p, c in px.items() if c}, 0.95)


def scroll(r):
    """A rolled map lying on the rug, tied with a red ribbon."""
    rows = ['.PPPPPrPPPPoo.', 'PPPPPPrPPPoPPo', 'ppppppRpppodPo', 'pppppRRpppoPPo', '.dddRdddddooo.']
    px = sprite(rows, {'P': '#FFF0C8', 'p': '#E0B880', 'o': '#A87444', 'd': '#8C6040', 'r': '#F04C54', 'R': '#C02C3C'})
    r.lay(outlined(at(px, 33, 49), '#1C0C14'), 1.1)


CHEST = ['..IIwwwwwwII..',
         '.WIiWWWWWWIiW.',
         'WWIiWWWWWWIiWw',
         'wwIiwwwwwwIiwv',
         'vvIivvvvvvIivv',
         'jiiiiSSSSiiiij',
         'iiiiS.kksSiiij',
         'kkkkLLLLLLkkkk',
         'WWIiLYLLLlIiWw',
         'wwIiLLkkLlIiwv',
         'wwIiLLkLLlIiwv',
         'vvIivllllvIivv',
         'jjjjjjjjjjjjjj']
CHEST_PAL = {'W': '#E08C48', 'w': '#B8642F', 'v': '#7C4024', 'I': '#B4BCD0', 'i': '#707C98', 'j': '#444C64', 'k': '#180C14',
             'L': '#FFC848', 'l': '#B87C28', 'Y': '#FFF8C8', 'S': '#F4F8FF', 's': '#98A4BC'}


def chest(r):
    r.lay(outlined(at(sprite(CHEST, CHEST_PAL), 0, 41), '#140810'), 1.1)


def perch(r):
    """A turned post behind the chest with a bar across for the parrot."""
    px = {(x, 37): WOOD[4] for x in range(0, 11)}
    px.update({(x, 38): WOOD[2] for x in range(0, 11)})
    px.update({(5, y): WOOD[3] for y in range(39, 42)})
    px.update({(6, y): WOOD[2] for y in range(39, 42)})
    r.lay(px, 1.1)


def candlestick(r):
    """A short candle in a brass dish on the desk."""
    px = sprite(['.W.', 'cWw', 'cWw', 'cCw', 'BYB'], {'c': '#FFE8B8', 'W': '#FFFFF0', 'w': '#D8A870',
                                                         'C': '#FFF4D0', 'B': '#C88838', 'Y': '#FFD870'})
    px = at(px, 13, 39)
    px[(12, 43)] = px[(16, 43)] = '#C88838'
    r.lay(px, 1.2)


# ---- what lives and moves

PARROT = ['.gyyyyy.',
          'ggGyyyyr',
          'gGGgyyrr',
          'gGGggrrr',
          'dGGgggrr',
          'dgGGggg.',
          '.dgggbb.',
          '..dkk.kk']
TAIL = ['..dbb...', '..rRb...', '..rR....', '.rR.....']
HEADS = {'left': ['..rrrr.', '.rrrrrr', 'oowkrrr', 'OowwrrR', 'O.rrrR.'],
         'front': ['.rrrrr.', 'rrrrrrr', 'rkwowkr', 'RwwowwR', '.RrOrR.'],
         'right': ['.rrrr..', 'rrrrrr.', 'rrrkwoo', 'RrrwwoO', '.RrrrrO']}
PARROT_PAL = {'r': '#FF4438', 'R': '#B02434', 'g': '#34B848', 'G': '#84EC54', 'd': '#187044', 'y': '#FFD83C', 'b': '#3C90F0',
              'o': '#FFE8B0', 'O': '#C8945C', 'w': '#FFFFFF', 'k': '#140C18'}


def parrot(head):
    px = at(sprite(PARROT, PARROT_PAL), 1, 29)
    px.update(at(sprite(HEADS[head], PARROT_PAL), 2, 24))
    return px


def head_at(k):
    """The parrot looks away to the left, turns to the book when the light swells, and back."""
    return 'front' if k in (17, 18, 19, 39, 40, 41) else 'right' if 20 <= k < 39 else 'left'


FLAME = [['.o.', 'oyo', 'yYy', 'owo'], ['...', '.o.', 'yYy', 'owo']]
PAPER = [(0.0, '#1E8C94'), (0.35, '#3CC4B8'), (0.7, '#84F0D4'), (1.0, '#E0FFF0')]


def paper(u):
    u = max(0.0, min(1.0, u))
    for (a, c), (b, e) in zip(PAPER, PAPER[1:]):
        if u <= b:
            return mix(c, e, round((u - a) / (b - a) * 5) / 5)
    return PAPER[-1][1]


# marks on the pages: a small map (an island, a dotted way, a cross) and lines
# beside a drawing of a key; no letters
MAP = ['...cccc.....',
       '.ccc..ccccc.',
       '.c.-...x.xc.',
       'cc..-.-.x..c',
       'c......x.x.c',
       'cccc...ccccc',
       '...ccccc....']
LINES = ['.mmmm.mmm...',
         '............',
         '.kkk........',
         '.k.kkkkkk...',
         '.kkk..k.k...',
         '............',
         '.mm.mmmm....']


class Book:
    """The open book on its stand: its size, where each page's column stands, and how it is drawn."""

    def __init__(self, art):
        self.art = art
        self.cx = 33                                 # the gutter
        self.w, self.h = 15, 13 if art else 10
        self.foot = 42                               # the pages' lowest row at their outer edge

    def rise(self, i):
        """How far column i (0 at the gutter) stands above the gutter: the swell of an open page."""
        return (0, 1, 2, 2, 3, 3, 3, 3, 3, 2, 2, 2, 1, 1, 1)[min(i, 14)]

    def column(self, side, i):
        """(x, top, bottom) of column i of the left (-1) or right (1) page."""
        x = self.cx + (i + 1 if side > 0 else -i - 1)
        bottom = self.foot - self.rise(i)
        return x, bottom - self.h + 1, bottom

    def stand(self, r):
        """The cover's edge round the pages, and its shade on the desk."""
        px = {}
        for side in (-1, 1):
            for i in range(self.w + 1):
                x, a, b = self.column(side, min(i, self.w - 1))
                x += side * (i == self.w)
                for y in range(a, b + 3):
                    px[(x, y)] = '#C8503C' if y < b + 2 else '#8C2C34'
        for y in range(self.foot - self.h, self.foot + 3):
            px[(self.cx, y)] = '#8C2C34'
        r.lay(outlined(px, INK), 0.8)
        under = range(self.cx - self.w, self.cx + self.w + 1)
        r.lay({(x, DESK - 1): INK for x in under if (x, DESK - 1) not in px}, 0.8)
        r.lay({(x, DESK): WOOD[4] for x in under}, 0.8)
        r.lay({(self.cx + i, DESK + 1): WOOD[3] for i in (-1, 0, 1)}, 0.95)

    def pages(self, s):
        """The pages, shining s strong (0 at rest .. 1)."""
        out = {}
        for side in (-1, 1):
            marks = MAP if side < 0 else LINES
            for i in range(self.w):
                x, a, b = self.column(side, i)
                u = 0.30 + 0.34 * (1 - i / self.w) + 0.36 * s
                if i == 0:
                    u -= 0.2
                for y in range(a, b + 1):
                    j = y - a
                    v = u + 0.10 * (1 - abs(j - self.h / 2) / (self.h / 2))
                    if y == b:
                        v -= 0.28                    # the edges of the pages below
                    out[(x, y)] = paper(v)
                    mi, mj = i - 1, y - (30 if self.art else 32)
                    if side < 0:
                        mi = 11 - mi
                    if 0 <= mj < len(marks) and 0 <= mi < 12 and marks[mj][mi] != '.' and 0 <= i - 1:
                        ch = marks[mj][mi]
                        ink = {'x': '#C83C4C', '-': '#1C7884', 'c': '#14606C', 'm': '#2C94A0', 'k': '#14606C'}[ch]
                        out[(x, y)] = mix(ink, paper(v), 0.25 * s if ch != 'm' else 0.35)
        for y in range(self.foot - self.h + 1, self.foot + 1):
            out[(self.cx, y)] = paper(0.12 + 0.45 * s)
        return out

    def leaf(self, u, s):
        """A page on its way over from right to left, u 0 .. 1: each column of it shifts and lifts."""
        ang = math.pi * u
        reach = self.w * math.cos(ang)
        lift = (3.4 if self.art else 2.0) * math.sin(ang)
        out = {}
        steps = max(2, round(abs(reach)))
        for i in range(steps + 1):
            t = i / steps
            x = self.cx + (round(i * reach / steps) if reach else 0)
            b = round(self.foot - 1.4 * math.sin(math.pi * 0.5 * t) * abs(math.cos(ang)) - lift * t ** 0.7)
            for y in range(b - self.h + 1, b + 1):
                out[(x, y)] = paper((0.72 if u < 0.5 else 0.9) + 0.25 * s - 0.28 * t)
        return out


KEY = ['.YYy.....',
       'Y..yYYYYY',
       'Y..yoooyo',
       '.yyo..y.y']
KEY_PAL = {'Y': '#FFF0A0', 'y': '#FFC83C', 'o': '#D08420'}
SLOTS = (0, 10, 20)                    # the left edge of each slot's frame
KEY_HOME = (21, 57)


def key_at(k, art):
    """Where the key is (its top left), or None: it rises, hangs, then drops into its slot."""
    x, top, low = (29, 18, 32) if art else (29, 29, 34)
    if k < RISE or k >= HOME:
        return None
    if k < RISE + 4:
        u = ease((k // 2 * 2 - RISE + 1) / 3)
        return x, round(low + (top - low) * u)
    if k < DROP:
        return x, top
    u = ((k - DROP) // 2 + 1) / 3
    return round(x + (KEY_HOME[0] - x) * u), round(top + (KEY_HOME[1] - top) * u * u)


# our pointer: a broad arrow, cream in the light and lilac in its shade, with a dark edge
POINTER = ['W.......',
           'WW......',
           'WWW.....',
           'WWWW....',
           'WWWWW...',
           'WWWWWW..',
           'WWWWWWW.',
           'WWWWWlll',
           'WWlWWW..',
           'Wl.lWWl.',
           'l...lll.']
REST = (18, 42)
PRESSED = (40, 37)
# along under the book, then up on to the page; and back the same way
WAY = [(20, 43), (24, 43), (28, 43), (32, 43), (36, 43), (39, 42), (40, 40), (40, 38)]


def pointer_at(k):
    if GO <= k < PRESS[0]:
        return WAY[k - GO]
    if PRESS[0] <= k < BACK:
        return PRESSED[0], PRESSED[1] + (k in PRESS)
    if BACK <= k < BACK + 8:
        return WAY[7 - (k - BACK)]
    return REST


def draw_pointer(d, k):
    """The pointer with its dark edge. While it slides across the dark desk it goes without: the
    edge would turn each pixel it passes dark, light and dark in three frames."""
    x, y = pointer_at(k)
    px = at(sprite(POINTER, {'W': '#FFFFFF', 'l': '#B8A8D8'}), x, y)
    sliding = pointer_at(k) != REST and pointer_at(k) not in (PRESSED, (PRESSED[0], PRESSED[1] + 1))
    for p in outlined(px, INK, diagonal=True):
        if p in px:
            d[p] = px[p]
        elif p in d and not (sliding and p[1] > 41):
            d[p] = INK


ROPE = ['..abaa...',
        '.abaaba..',
        'abac.aba.',
        'baa..caa.',
        'aab.caba.',
        '.abaaba..',
        '..aaba.ab']
FLASK = ['...kk....',
         '...gg....',
         '..gGgg...',
         '.gGrrrg..',
         '.gRrrrg..',
         '..gggg...']


def bar(r):
    """The game's bar: a wooden strip with three slots and the words LOOK and USE."""
    px = {}
    for y in range(BAR, N):
        for x in range(N):
            px[(x, y)] = '#B87840' if y == BAR else '#54301F' if y == BAR + 1 else '#2A1820'
    for x0 in SLOTS:
        for y in range(BAR + 1, N):
            for x in range(x0, x0 + 11):
                edge = x in (x0, x0 + 10) or y in (BAR + 1, N - 1)
                px[(x, y)] = '#8C5830' if edge else '#100A18'
    px.update(at(sprite(ROPE, {'a': '#ECC080', 'b': '#94602C', 'c': '#5C381C'}), 1, 56))
    px.update(at(sprite(FLASK, {'k': '#C08850', 'g': '#A8DCE8', 'G': '#F0FFFF', 'r': '#D84468', 'R': '#F88CA0'}), 12, 56))
    px.update({p: '#2E2230' for p in at(sprite(KEY), *KEY_HOME)})
    px.update(text('LOOK', 33, 57, '#FFD878'))
    px.update(text('USE', 51, 57, '#9C7088'))
    r.shine(px)


# ---- light

NIGHTLIGHT = (0.30, 0.29, 0.42)
CANDLE = (1.05, 0.66, 0.30)
BOOKLIGHT = (0.40, 0.98, 0.92)
FILL = (0.62, 0.42, 0.20)              # a little warm light on the brass at the right
MOONLIGHT = (0.42, 0.52, 0.78)


def steps(a, n=14):
    return round(a * n) / n


class Lit:
    """How much of each light falls on each pixel of a version."""

    def __init__(self, art):
        self.art = art

    def open_wall(self, x, y):
        """0 in the dark behind the clock .. 1 eight pixels from it (always 1 in the art version)."""
        if self.art:
            return 1.0
        d = math.hypot(max(0, 10 - x, x - 54), max(0, y - 25))
        return min(1.0, d / 8) ** 1.2

    def at(self, x, y, k):
        s = 0.0 if not self.art and near_calm(x, y) else swell(k)
        o = self.open_wall(x, y)
        cy = 33 if self.art else 36
        d = max(0.0, math.hypot((x - 33) * 0.82, (y - cy) * 1.12) - 9)
        reach = 17 + 17 * s
        b = max(0.0, 1 - d / reach) ** 1.7 * (0.62 + 0.62 * s)
        breathe = 0.5 if not self.art and near_calm(x, y) else breath(k)
        e = math.hypot(x - 14, (y - 36) * 1.05)
        w = max(0.0, 1 - e / 25) ** 1.35 * (0.92 + 0.16 * breathe)
        return steps(b * o), steps(w * o), s * o

    def moon(self, x, y):
        """The moon's light on what stands near the window."""
        cx, cy = (33, 13) if self.art else (59, 9)
        d = math.hypot(x - cx, y - cy) - (12 if self.art else 6)
        return steps(max(0.0, 1 - max(0, d) / 18) ** 1.5 * 0.7 * self.open_wall(x, y), 8)

    def colour(self, c, take, x, y, k):
        b, w, s = self.at(x, y, k)
        m = self.moon(x, y)
        warm = steps(max(0.0, 1 - math.hypot(x - 58, y - 34) / 20), 8) if take >= 1 else 0.0
        base, grey = rgb(c), luma(c)
        night = 1.0 + 0.25 * s
        out = []
        for i in range(3):
            lit = NIGHTLIGHT[i] * night * (0.6 + 0.4 * take) + (w * CANDLE[i] + warm * FILL[i] + 0.22 * s * CANDLE[i]) * take
            # cold light on warm wood and brass would turn it olive: part of it keeps its own colour
            v = base[i] * lit + (0.55 * base[i] + 0.45 * grey) * (b * BOOKLIGHT[i] + m * MOONLIGHT[i]) * take
            out.append(min(255, v if v < 200 else 200 + (v - 200) * 0.5))
        return hexc(out)


def scene(art):
    r = Room(art)
    wall(r)
    shelves(r)
    window(r)
    if art:
        flags(r)
    telescope(r)
    globe(r)
    desk(r)
    scroll(r)
    perch(r)
    Book(art).stand(r)
    candlestick(r)
    chest(r)
    bar(r)
    return r


def compose(k, r, lit, book):
    art = r.art
    s = swell(k)
    things = dict(r.px)
    for p, c in at(sprite(TAIL, PARROT_PAL), 1, 37).items():
        things[p] = (c, 1.35)
    for p, c in outlined(parrot(head_at(k)), '#140810').items():
        if p[0] >= 0 and not (p[1] >= 37 and c == '#140810'):
            things[p] = (c, 1.35)
    d = {(x, y): lit.colour(c, take, x, y, k) for (x, y), (c, take) in things.items()}
    d.update(r.own)
    # the flame and its halo
    for (x, y), c in at(sprite(FLAME[breath(k) < 0.4], {'o': '#FF9830', 'y': '#FFC850', 'Y': '#FFF8D0', 'w': '#FFE8A0'}), 13, 35).items():
        d[(x, y)] = c
    d.update(book.pages(s))
    if 0 <= k - TURN < len(TURNS):
        d.update(book.leaf(TURNS[k - TURN], s))
    # the key
    where = key_at(k, art)
    if where:
        x, y = where
        shape = outlined(at(sprite(KEY, KEY_PAL), x, y), '#4C2C18')
        d.update(shape)
    if k >= HOME:
        a = 1.0 if k < FADE else max(0.0, 1 - (k - FADE + 1) / 6)
        for p, c in at(sprite(KEY, KEY_PAL), *KEY_HOME).items():
            d[p] = mix('#2E2230', c, a)
    draw_pointer(d, k)
    return {p: c for p, c in d.items() if 0 <= p[0] < N and 0 <= p[1] < N}


def luma(c):
    r, g, b = rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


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


def paint(v):
    """Print the frames: what never changes goes into the backdrop, the rest into one layer."""
    r, lit, book = scene(v.art), Lit(v.art), Book(v.art)
    frames = [compose(k, r, lit, book) for k in range(FRAMES)]
    print('art' if v.art else 'face', 'pixels held back:', calm(frames, 4))
    moving = [dict() for _ in frames]
    for p in frames[0]:
        cs = [f[p] for f in frames]
        v.back.put(*p, C(cs[0]))
        if len(set(cs)) > 1:
            assert v.art or not near_calm(*p), f'{p} changes beside the clock'
            for k, c in enumerate(cs):
                moving[k][p] = c
    v.anim('room', moving, role='light', lit=False)


KEEP = set(KEY_PAL.values()) | {INK, '#FFFFFF', '#FFD878'}

if __name__ == '__main__':
    _, problems, code = gk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=KEEP)
    gk.finish(problems, code)
