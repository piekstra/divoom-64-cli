"""arcade-after-hours: a dark 1980s arcade after closing, its machines still playing to
themselves. Three cabinets stand in a row, the middle one nearest. Its screen runs a tiny
game: a fox gallops over the grass, leaps a log and catches a token at the top of the
leap; then the screen asks INSERT COIN, twice, and the fox runs again. The machine on the
left shows a little ship weaving between falling rocks, the one on the right its high
scores, a line lit at a time. Each screen flickers and throws its own colour (magenta,
cyan, amber) down its control panel and out in a pool on the swirly carpet. On a vinyl
stool a pale cat sleeps between two lights, amber along its back and cyan down its face;
it breathes, and flicks an ear. A token somebody dropped lies on the carpet, and glints
when the screen asks for a coin. A neon star and a ringed planet hang on the back wall
either side of the clock; in the art version the cabinets are taller, with bigger screens,
under a string of coloured bulbs that light in turn."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import games_kit as gk  # noqa: E402
from games_kit import M, C, N, PAL, mix, put, sprite, at, clip, text  # noqa: E402

SLUG = 'arcade-after-hours'
FRAMES = 20
SPEED = 160
META = {"title": "Arcade After Hours", "category": "creative",
        "description": "Three arcade machines play on by themselves in a dark arcade after closing, their screens "
                       "lighting the carpet while a cat sleeps on a stool. #arcade #retro #pixelart"}


class Machine:
    """Where a cabinet's parts are: its front x0..x1, and the row each part starts and ends on."""

    def __init__(self, x0, x1, top, marquee, speaker, screen_x, screen_h, deck, lower, ramp):
        self.x0, self.x1, self.ramp = x0, x1, ramp
        self.top = top
        self.mq = (top + 1, top + marquee)
        self.under = top + marquee + 1                  # the strip under the marquee
        self.sx0, self.sx1 = screen_x
        self.sy0 = self.under + speaker + 2
        self.sy1 = self.sy0 + screen_h - 1
        self.deck0 = self.sy1 + 2
        self.deck1 = self.deck0 + deck - 1
        self.lip = self.deck1 + 1
        self.base = self.lip + lower + 1                # the kick plate, its last row
        self.sw, self.sh = self.sx1 - self.sx0 + 1, screen_h

    @property
    def screen(self):
        return self.sx0, self.sy0, self.sx1, self.sy1


def machines(art):
    """The three cabinets: left, middle, right. The art version's are taller, up into the
    space the clock leaves."""
    if art:
        mid = Machine(18, 45, 14, 8, 2, (20, 43), 20, 3, 7, 'cabinet')
        side_ = dict(top=18, marquee=6, speaker=1, screen_h=17, deck=2, lower=6)
    else:
        mid = Machine(18, 45, 26, 5, 0, (20, 43), 13, 3, 7, 'cabinet')
        side_ = dict(top=28, marquee=4, speaker=0, screen_h=10, deck=2, lower=6)
    left = Machine(-3, 12, screen_x=(0, 10), ramp='plum', **side_)
    right = Machine(51, 66, screen_x=(53, 63), ramp='rust', **side_)
    return left, mid, right


# ---- the marquees

BOLT5 = ['...yy', '..yy.', '.yyyw', '..yy.', '.yy..']
BOLT8 = ['....yy', '...yy.', '..yy..', '.yyyyw', '...yy.', '..yy..', '.yy...', '.y....']


def marquee_mid(m):
    """Electric blue, brightest in the middle, with a yellow bolt and speed lines."""
    d = {}
    x0, x1 = m.x0 + 1, m.x1 - 1
    y0, y1 = m.mq
    cx = (x0 + x1) / 2
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            u = abs(x - cx) / (x1 - cx)
            c = '#58C8FF' if u < 0.3 else '#2E9CF4' if u < 0.55 else '#2270E0' if u < 0.8 else '#1C50B8'
            d[(x, y)] = c
    h = y1 - y0 + 1
    rows = BOLT8 if h >= 8 else BOLT5
    # speed lines either side
    for j, (a, b) in enumerate(((2, 6), (3, 8), (1, 5)) if h >= 8 else ((2, 8), (4, 9))):
        y = y0 + 1 + (3 if h >= 8 else 2) * j
        for i in range(a, b):
            d[(x0 + i, y)] = PAL['C']
            d[(x1 - i, y)] = PAL['C']
    d.update(gk.outlined(at(sprite(rows), int(cx) - 2, y0 + (h - len(rows)) // 2), '#12308C'))
    return clip(d, x0, y0, x1, y1)


COMET4 = ['...oyyyyww..',
          '.....yywwww.',
          'oyyyyyywwww.',
          '...ooyy.ww..']
COMET6 = ['............',
          '....oyyyww..',
          '.....yywwww.',
          'oyyyyyywwww.',
          '...ooyy.ww..',
          '............']
SUN4 = ['....rrrr....', '..rrrrrrrr..', '............', '.rrrrrrrrrr.']
SUN6 = ['....rrrr....', '..rrrrrrrr..', '.rrrrrrrrrr.', '............', 'rrrrrrrrrrrr', '............']


def marquee_left(m):
    """Hot pink, with a white-headed comet flying across it."""
    d = {}
    y0, y1 = m.mq
    for y in range(y0, y1 + 1):
        for x in range(0, m.x1):
            d[(x, y)] = '#E02890' if y in (y0, y1) else '#FF4CB4'
    rows = COMET6 if y1 - y0 >= 5 else COMET4
    d.update(at(sprite(rows), 0, y0))
    return d


def marquee_right(m):
    """Amber, with a striped setting sun."""
    d = {}
    y0, y1 = m.mq
    for y in range(y0, y1 + 1):
        for x in range(m.x0 + 1, N):
            d[(x, y)] = '#E88414' if y in (y0, y1) else '#FFB43A'
    rows = SUN6 if y1 - y0 >= 5 else SUN4
    d.update(at(sprite(rows), m.x0 + 1, y0))
    return d


# ---- the cabinets

def cabinet(v, m, shares):
    """One machine's front: its marquee box, the bezel round its screen, the sloping control
    panel, and the lower front with its coin door. shares: how much of its own screen's
    light each part takes."""
    ramp = m.ramp
    for y in range(m.top, m.base + 1):
        for x in range(m.x0, m.x1 + 1):
            if not 0 <= x < N:
                continue
            edge = x in (m.x0, m.x1)
            if y == m.top:
                p, s = M('trim', 3.4, 0.8), 0.3
            elif y <= m.mq[1]:
                p, s = M('edging', 4.0, 0.8), 0.2
            elif y == m.under:
                p, s = M('trim', 4.4, 0.8), 0.3
            elif y < m.deck0:
                p, s = (M('edging', 3.2, 1.0), 0.9) if edge else (M('crt', 1.6, 1.0), 0.8)
            elif y <= m.deck1:
                p, s = M(ramp, 3.2 - 0.3 * (y - m.deck0), 1.0), 1.0
            elif y == m.lip:
                p, s = M('trim', 4.6, 1.0), 0.75
            elif y == m.base:
                p, s = M('trim', 1.4, 0.3), 0.1
            else:
                p = M('edging', 2.4, 0.6) if edge else M(ramp, 2.4 - (0.9 if y == m.lip + 1 else 0), 0.4)
                s = 0.14
            put(v, x, y, p)
            shares[(x, y)] = s


def speaker(v, m):
    """The speaker's slots between the marquee and the screen, where there is room for them."""
    for y in range(m.under + 1, m.sy0 - 1):
        for x in range(m.sx0 + 5, m.sx1 - 4):
            if x % 2 == 0:
                put(v, x, y, C('#05050C'))


def joystick(v, x, y, colour, big=True):
    """A joystick on the control panel at (x, y), its ball standing over the screen's foot.
    Returns the pixels it covers."""
    px = {}
    r = ['lwc', 'lcd', 'dde'] if big else ['wc', 'cd']
    tones = {'l': mix(colour, '#FFFFFF', 0.35), 'w': '#FFFFFF', 'c': colour, 'd': mix(colour, '#000000', 0.35),
             'e': mix(colour, '#000000', 0.6)}
    for j, row in enumerate(r):
        for i, ch in enumerate(row):
            px[(x - 1 + i, y - len(r) - 1 + j)] = C(tones[ch])
    px[(x, y - 1)] = M('trim', 5.0, 1.0)
    for i in (-1, 0, 1) if big else (0, 1):
        px[(x + i, y)] = M('trim', 1.0, 0.6)
    for p, c in px.items():
        put(v, *p, c)
    return set(px)


def coin_door(v, x0, y0):
    """The coin door: a steel plate with two lit slots and the cups coins come back in. Returns
    the slots' pixels, lit by the caller."""
    w, h = 10, 6
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            rim = x in (x0, x0 + w - 1) or y in (y0, y0 + h - 1)
            put(v, x, y, M('trim', 3.0 if y == y0 else 2.4 if rim else 1.4, 0.4))
    slots = set()
    for sx in (x0 + 2, x0 + 6):
        for y in range(y0 + 1, y0 + 4):
            for x in (sx, sx + 1):
                slots.add((x, y))
        put(v, sx, y0 + 4, C('#05050C'))
        put(v, sx + 1, y0 + 4, C('#05050C'))
    return slots


def side(v, x0, x1, m, near_left, ramp, art):
    """A cabinet's side, seen running away from us: from its front edge down to its back edge,
    shorter at the back. art(x, y, top, foot) gives the side art's pixel, or None."""
    w = x1 - x0
    out = {}
    for x in range(x0, x1 + 1):
        t = (x - x0) / w if near_left else (x1 - x) / w      # 0 at the front edge, 1 at the back
        top = m.top + 2.2 * t
        foot = m.base - 4.6 * t
        for y in range(int(round(top)), int(round(foot)) + 1):
            p = art(x, y, top, foot, t) or M(ramp, 2.4 - 0.9 * t, 0.7)
            put(v, x, y, p)
            out[(x, y)] = 1.0
    return out


def star_art(m):
    """Side art: a fall of little stars, pink and gold."""
    px = {}
    for i, (x, y, big) in enumerate(((15, 0, True), (13, 4, False), (16, 6, False), (14, 9, True), (16, 13, False),
                                     (14, 15, False))):
        yy = m.sy0 + y + (2 if m.sh > 12 else 0)
        c = ('#FFD850', '#FF6CC0')[i % 2 if big else (i // 2) % 2]
        px[(x, yy)] = '#FFF4D0' if big else c
        if big:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                px[(x + dx, yy + dy)] = '#F050A8' if i else '#F0A830'
    return lambda x, y, top, foot, t: C(px[(x, y)]) if (x, y) in px else None


def stripe_art(m):
    """Side art: three sloping stripes, red, orange and gold."""
    def f(x, y, top, foot, t):
        u = y - m.sy0 - 1 - (x - 45) * 0.9
        if 0 <= u < 12:
            return C(('#C03028', '#C03028', '#14080C', '#E87420', '#E87420', '#14080C', '#F0BC38', '#F0BC38',
                      None, None, None, None)[int(u)] or '#200C10')
        return None
    return f


# ---- the carpet

RING = ['.##.', '#..#', '.##.']
ZIG = ['#.#.#', '.#.#.']
WAVE = ['##..##.', '..##..#']
TRI = ['.#.', '###']
SLASH = ['..#', '.#.', '#..']
DOT = ['#']
SWIRLS = [(x, y, 'weave_' + c, rows) for x, y, c, rows in (
    # far off, small
    (1, 57, 'teal', ['#.#', '.#.']), (7, 57, 'gold', ['.#.', '#.#']), (13, 57, 'pink', DOT), (16, 57, 'teal', ['##']),
    (47, 57, 'pink', ['##']),
    # nearer
    (1, 60, 'gold', RING), (6, 62, 'pink', DOT), (8, 61, 'teal', ['#..', '.##']), (17, 61, 'gold', TRI),
    (22, 60, 'pink', RING), (28, 61, 'teal', WAVE), (37, 61, 'gold', TRI), (42, 60, 'pink', RING),
    (48, 61, 'teal', ZIG), (33, 63, 'pink', DOT), (27, 63, 'gold', DOT), (60, 61, 'pink', RING), (62, 58, 'gold', DOT))]


def carpet(v, y0=48):
    """The carpet from row y0 down (the cabinets stand on it), its swirls small far off and
    larger near. Returns its pixels."""
    floor = set()
    for y in range(y0, N):
        for x in range(N):
            if v.free(x, y):
                v.base.put(x, y, M('carpet', 1.2 + 0.07 * (y - y0), 0.8))
                floor.add((x, y))
    for x0, yy, ramp, rows in SWIRLS:
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch == '#' and x0 + i < N and yy + j < N:
                    v.base.put(x0 + i, yy + j, M(ramp, 3.0, 0.8))
    return floor


# ---- the stool and the cat

def stool(v, cx, y):
    """A round vinyl stool: its seat's top row at y, a chrome band, a pole and a foot."""
    px = set()

    def row(yy, half, ramp, step):
        for x in range(cx - half, cx + half):
            u = (x - cx + 0.5) / half
            put(v, x, yy, M(ramp, step - 0.8 * abs(u + 0.3), 0.9))
            px.add((x, yy))
    row(y, 6, 'vinyl', 5.4)
    row(y + 1, 6, 'vinyl', 4.0)
    row(y + 2, 5, 'trim', 4.0)
    for yy in range(y + 3, 62):
        put(v, cx - 1, yy, M('trim', 4.4, 0.8))
        put(v, cx, yy, M('trim', 2.2, 0.6))
        px |= {(cx - 1, yy), (cx, yy)}
    row(62, 3, 'trim', 2.8)
    row(63, 4, 'trim', 1.8)
    return px


gk.register_ramps({'tabby': ['#1A1420', '#2C2434', '#443A4E', '#60546A', '#7E7186', '#9C90A2', '#B8AEBC', '#D2CAD4',
                             '#E8E2E8', '#FAF6F8']})
CAT = ['e.....e.......',
       'ei...ie..bbb..',
       'hhhhhhhsbbsbb.',
       'hhhhhhhsbbsbbb',
       'hzzhzzhsbsbbsb',
       'hhwnwhhsbbbbbb',
       '.hwwwhsbbbbbtt',
       '..tttttttttttt']
CAT_STEP = {'e': 4.4, 'h': 5.6, 'b': 4.4, 's': 2.8, 't': 5.2, 'w': 7.6, 'z': 2.2}
CAT_COLOUR = {'n': '#F080A0', 'i': '#B06080'}


def cat(v, x0, y0):
    """A cat asleep, curled up, its tail round its feet and its face to us."""
    px = {}
    for j, row in enumerate(CAT):
        for i, ch in enumerate(row):
            if ch == '.':
                continue
            px[(x0 + i, y0 + j)] = C(CAT_COLOUR[ch]) if ch in CAT_COLOUR else M('tabby', CAT_STEP[ch], 1.0)
    for p, c in px.items():
        put(v, *p, c)
    return set(px)


def cat_frames(v, n, x0, y0):
    """The cat's breath, in and out once a loop, its back a pixel rounder at the top of it, and
    one flick of an ear. Drawn over the sleeping cat."""
    out = []
    for k in range(n):
        f = {}
        if 6 <= k < 14:
            for p in ((x0 + 8, y0 + 1), (x0 + 12, y0 + 1), (x0 + 13, y0 + 2)):
                f[p] = v.colour(M('tabby', 4.8, 1.0), *p, k)
        if k in (16, 17):
            f[(x0 + 7, y0)] = v.colour(M('tabby', 4.6, 1.0), x0 + 7, y0, k)
            f[(x0 + 6, y0)] = v.colour(M('cabinet', 1.0, 0.2), x0 + 6, y0, k)
        out.append(f)
    return out


# ---- what the screens show

GAME = 11            # frames of the fox's game; the rest are INSERT COIN
START = 14           # the frame it begins on, so that frame 0 is the top of the jump

FOX_RUN = [['......d.d.',
            'w.....ooo.',
            'wo...ookok',
            '.ooooooowk',
            '..oooooww.',
            '..d.d.d.d.'],
           ['......d.d.',
            'w.....ooo.',
            'wo...ookok',
            '.ooooooowk',
            '..oooooww.',
            '...d...d..']]
FOX_JUMP = ['......d.d.',
            '......ooo.',
            '.oo..ookok',
            'wwooooooowk',
            '...ooooww.',
            '..d.....dd']
FOXPAL = {'o': '#FF8A1E', 'd': '#5C2410', 'w': '#FFFFFF', 'k': '#2A0E0A'}
HEIGHTS = [0, 0, 0, 2, 4, 5, 5, 4, 2, 0, 0]


def fox_game(j, w, h, tall):
    """Frame j of the fox's run: it runs along the grass, leaps a log, and catches a token at
    the top of the leap."""
    d = {}
    ground = h - 2
    sky = ['#0A6CD0', '#1494EC', '#24BCFA', '#58DCFF', '#A0F2FF']
    for y in range(ground):
        c = sky[min(4, int(y * 5 / ground))]
        for x in range(w):
            d[(x, y)] = c
    # far hills, a cloud
    for x in range(w):
        t = 1.6 + 1.4 * math.sin((x + j) * 0.42)
        for y in range(int(round(ground - t)), ground):
            d[(x, y)] = '#1C9C94'
    d.update(at(sprite(['.ww..', 'wwwww']), 4 - j // 3, 1))
    if tall:
        d.update(at(sprite(['..www.', 'wwwwww']), 17 - j // 2, 9))
    for x in range(w):
        d[(x, ground)] = '#7CF04C' if (x + 3 * j) % 5 else '#34C848'
        d[(x, ground + 1)] = '#147A48'
    # the log, and the token over it
    lx = 26 - 3 * j
    d.update(at(sprite(['BfB', 'BhB'], {'B': '#9A5424', 'f': '#E0A060', 'h': '#5C2C10'}), lx, ground - 2))
    fh = HEIGHTS[j] * (2 if tall else 1)
    peak = 5 * (2 if tall else 1)
    tx = 32 - 3 * j
    ty = ground - 5 - peak + 1
    if j < 6:
        d.update(at(sprite(['.y.', 'yYy', '.o.'] if j % 2 else ['.y.', '.Y.', '.o.']), tx, ty))
    elif j < 8:
        s = {(17, ty): '#FFFFFF'}
        for a, b in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            s[(17 + a * (j - 5), ty + b * (j - 5))] = PAL['y']
        d.update(s)
    fox = FOX_JUMP if HEIGHTS[j] else FOX_RUN[j % 2]
    d.update(at(sprite(fox, FOXPAL), 4, ground - 6 - fh))
    return clip(d, 0, 0, w - 1, h - 1)


def insert_coin(on, w, h, tall):
    """INSERT COIN on deep blue; dim between blinks."""
    d = {(x, y): '#0A1A66' if 0 < y < h - 1 else '#1C9CF0' for y in range(h) for x in range(w)}
    white, gold = ('#FFFFFF', PAL['y']) if on else ('#2A3C9C', '#2A3C9C')
    y = 3 if tall else 1
    d.update(text('INSERT', w // 2, y, white, centre=True))
    d.update(text('COIN', w // 2, y + (8 if tall else 6), gold, centre=True))
    return clip(d, 0, 0, w - 1, h - 1)


def middle_frames(n, w, h, tall):
    """The middle machine's loop: the fox's game, then INSERT COIN."""
    out = []
    for k in range(n):
        j = (k - START) % n
        if j < GAME:
            out.append(fox_game(j, w, h, tall))
        else:
            c = j - GAME                         # 0..8: on three, off two, on three, off one
            out.append(insert_coin(c in (0, 1, 2, 5, 6, 7), w, h, tall))
    return out


SHIP = ['..w..', '.wcw.', 'wwwww', 'w.o.w']


def ship_demo(n, w, h):
    """The left machine's demo: a little ship weaving between falling rocks."""
    out = []
    for k in range(n):
        u = k / n
        d = {}
        for y in range(h):
            c = ('#6C1080', '#8C1488', '#B01C90', '#D42498', '#F02C9C')[min(4, y * 5 // h)]
            for x in range(w):
                d[(x, y)] = c
        for (sx, ph) in ((1, 0), (9, 5), (5, 3)):
            d[(sx, int(ph + k * h * round(n / h) / n) % h)] = '#FFE890'      # whole laps, so it loops
        for (rx, ph) in ((0, 2), (7, 2 + h // 2)):
            y = int(ph + k * (h + 3) / n) % (h + 3) - 2
            d.update(at(sprite(['SSS', 'sSS'], {'S': '#38084C', 's': '#A050B8'}), rx, y))
        sx = int(round((w - 5) / 2 - (w - 5) / 2 * math.cos(2 * math.pi * (u + 0.1))))
        d.update(at(sprite(SHIP), sx, h - 5))
        out.append(clip(d, 0, 0, w - 1, h - 1))
    return out


def score_table(n, w, h):
    """The right machine's high scores: a title over bars, longest first; each lights in turn."""
    rows = [(8, '#FFE878'), (6, '#FFD850'), (5, '#FFC83C'), (3, '#FFB830'), (2, '#FFA828')]
    out = []
    step = 2
    count = min(len(rows), (h - 3) // step)
    for k in range(n):
        d = {(x, y): '#A8480C' for y in range(h) for x in range(w)}
        for x in range(3, w - 3):
            d[(x, 1)] = '#FFFFFF' if (k // 5) % 2 == 0 else '#FFE070'
        hi = k * count // n
        for i in range(count):
            y = 3 + i * step
            ln, c = rows[i]
            c = '#FFFFFF' if i == hi else c
            d[(1, y)] = [PAL['y'], PAL['c'], PAL['m'], PAL['G'], PAL['w']][i]
            for x in range(3, min(w - 1, 3 + ln)):
                d[(x, y)] = c
        out.append(d)
    return out


# ---- the wall

STAR = ['....#....',
        '....#....',
        '...#f#...',
        '####f####',
        '.##fff##.',
        '..#fff#..',
        '..#f#f#..',
        '.##...##.',
        '.#.....#.']
# a ringed planet: g its globe, c its ring
PLANET = ['....ggg..cc',
          '...g...g..c',
          '..g.....gc.',
          '.cg.....c..',
          'c.g...cc...',
          'c..ccc.g...',
          '.cc.ggg....']


def tubes(rows, ch, x0, y0):
    """The pixels marked ch in a drawing whose top left is at (x0, y0)."""
    return {(x0 + i, y0 + j) for j, row in enumerate(rows) for i, c in enumerate(row) if c == ch}


# ---- the picture

def paint(v):
    """The arcade: the wall, the carpet, the three machines, the cat, then the light on them all."""
    left, mid, right = machines(v.art)
    gk.backdrop(v, [(0, '#06050E'), (26, '#0B0918'), (48, '#140E26'), (63, '#140E26')])
    for m, c in ((left, '#FF46C0'), (mid, '#2C90FF'), (right, '#FFA02C')):
        gk.wall_glow(v, m.x0, m.mq[0], m.x1, m.mq[1], c, reach=8 if v.art else 4)
    sign = 6 if v.art else 8                        # the row the neon on the wall starts at
    gk.wall_glow(v, 4, sign + 4, 6, sign + 5, '#FFB22C', reach=9, strength=0.2)
    gk.wall_glow(v, 57, sign + 3, 60, sign + 4, '#6C50FF', reach=9, strength=0.2)
    floor = carpet(v)
    sl, sm, sr = {}, {}, {}
    strip_l = side(v, 13, 17, left, True, 'plum', star_art(left))
    strip_r = side(v, 46, 50, right, False, 'rust', stripe_art(right))
    cabinet(v, left, sl)
    cabinet(v, right, sr)
    # the middle machine's control panel juts a pixel past its sides
    cabinet(v, mid, sm)
    for y in range(mid.deck0, mid.lip + 1):
        for x in (mid.x0 - 1, mid.x1 + 1):
            put(v, x, y, M('trim', 4.0, 1.0) if y == mid.lip else M('cabinet', 2.8, 1.0))
            sm[(x, y)] = 0.8
    for m in (left, mid, right):
        speaker(v, m)
    for m, f in ((left, marquee_left), (mid, marquee_mid), (right, marquee_right)):
        gk.stamp(v, f(m))
    hidden = joystick(v, 23, mid.deck0 + 1, '#F4324A')
    for i, c in enumerate(('#FFE23C', '#38E4FF', '#FF3CB4')):
        for dx in (0, 1):
            put(v, 33 + 3 * i + dx, mid.deck0 + 1, C(c if dx == 0 else mix(c, '#000000', 0.3)))
    hidden |= joystick(v, 2, left.deck0, '#FFE23C', big=False)
    hidden |= joystick(v, 56, right.deck0, '#38E4FF', big=False)
    for x, c in ((6, '#38E4FF'), (8, '#FFFFFF'), (60, '#F4324A'), (62, '#FFFFFF')):
        put(v, x, left.deck0, C(c))
    for y in range(mid.lip + 2, mid.base):
        for x in range(mid.x0 + 2, mid.x1 - 1):
            u = (31.5 - abs(x - 31.5)) - (y - mid.lip)
            if 14 <= u < 16 or 18 <= u < 20:
                put(v, x, y, M('weave_teal' if u >= 18 else 'weave_pink', 2.4, 0.4))
    slots = coin_door(v, 27, mid.lip + 2)
    for (x, y), c in {(12, 60): '#FFD23C', (13, 60): '#FFF4B0', (14, 60): '#FFD23C', (12, 61): '#A86A14',
                      (13, 61): '#C88A1C', (14, 61): '#A86A14'}.items():
        put(v, x, y, C(c))
    for x, y in ((4, 50), (4, 51), (7, 50), (7, 51)):
        put(v, x, y, C('#E84030'))
    st = stool(v, 55, 57)
    kitty = cat(v, 48, 49)

    # what carpet still shows, a shade darker where it meets a cabinet's foot
    floor = {p for p in floor if v.base.get(*p)[0] == 'm' and v.base.get(*p)[1].startswith(('carpet', 'weave'))}
    for (x, y) in floor:
        if (x, y - 1) not in floor and (x, y - 1) not in st | kitty:
            _, ramp, step, recv = v.base.get(x, y)
            v.base.put(x, y, M(ramp, step - 1.0, 0.3))

    # the light: each screen in its own colour, down its own panel and out on to the carpet
    lv = [gk.screen_levels(FRAMES, 1), gk.screen_levels(FRAMES, 4), gk.screen_levels(FRAMES, 7)]
    for m, sh, col, lev in ((left, sl, 'magenta', lv[0]), (mid, sm, 'cyan', lv[1]), (right, sr, 'amber', lv[2])):
        gk.shine(v, gk.spill(*m.screen, reach=12, spread=0.3), col, lev, steps=2.6, tint=0.8, only=sh)
    for (cx, cy, rx, ry), col, lev in (((6, 58, 15, 8), 'magenta', lv[0]), ((31.5, 62, 20, 6), 'cyan', lv[1]),
                                       ((57, 59, 18, 8), '#D0600A', lv[2])):
        gk.shine(v, gk.pool(cx, cy, rx, ry), col, lev, steps=1.4, tint=1.0, only=floor)
    # the cat and the stool between two lights: amber along their tops, cyan down their left
    for thing in (st, kitty):
        amber, cyan = {}, {}
        for (x, y) in thing:
            up = next(i for i in range(64) if (x, y - 1 - i) not in thing)
            lf = next(i for i in range(64) if (x - 1 - i, y) not in thing)
            amber[(x, y)] = ((1.0, 0.45, 0.2)[up] if up < 3 else 0.08) * (1.0 if x > 53 else 0.4)
            cyan[(x, y)] = (0.65, 0.3, 0.12)[lf] if lf < 3 else 0.0
        gk.shine(v, amber, 'amber', lv[2], steps=1.0, tint=0.75)
        gk.shine(v, cyan, 'cyan', lv[1], steps=0.6, tint=0.65)
    gk.shine(v, gk.pool(19, 44, 5, 16), 'cyan', lv[1], steps=1.4, tint=0.3, only=strip_l)
    gk.shine(v, gk.pool(44, 44, 5, 16), 'cyan', lv[1], steps=1.4, tint=0.3, only=strip_r)

    v.anim('fox', gk.crt(middle_frames(FRAMES, mid.sw, mid.sh, v.art), mid.sx0, mid.sy0, mid.sw, mid.sh,
                         hidden=hidden), lit=False)
    v.anim('ship', gk.crt(ship_demo(FRAMES, left.sw, left.sh), left.sx0, left.sy0, left.sw, left.sh,
                          hidden=hidden), lit=False)
    v.anim('scores', gk.crt(score_table(FRAMES, right.sw, right.sh), right.sx0, right.sy0, right.sw, right.sh,
                            hidden=hidden), lit=False)
    glow = [1.0 if (k - START) % FRAMES >= GAME else 0.6 for k in range(FRAMES)]
    v.anim('slots', [{p: mix('#3A0810', '#FF5038', glow[k]) for p in slots} for k in range(FRAMES)], role='light',
           lit=False)
    v.anim('cat', cat_frames(v, FRAMES, 48, 49), lit=False)
    # neon on the back wall
    star = gk.neon(v, FRAMES, tubes(STAR, '#', 1, sign), 'amber', halo=0.25)
    for f in star:
        f.update({p: '#7A4410' for p in tubes(STAR, 'f', 1, sign)})
    v.anim('star', star, role='light', lit=False)
    v.anim('planet', gk.neon(v, FRAMES, tubes(PLANET, 'g', 53, sign + 1), 'violet', halo=0.35), role='light',
           lit=False)
    v.anim('ring', gk.neon(v, FRAMES, tubes(PLANET, 'c', 53, sign + 1), 'cyan', halo=0.0), role='light', lit=False)
    if v.art:
        wire = [(x, int(round(0.4 + 4.0 * abs(math.sin(math.pi * x / 21))))) for x in range(0, 64)]
        for p in wire:
            put(v, *p, M('trim', 1.6, 0.2))
        v.anim('bulbs', gk.bulbs(v, FRAMES, [(x, y + 1) for x, y in wire[3::5]], colours=('m', 'c', 'y', 'G'), dim=0.5),
               role='light', lit=False)
    # the token somebody dropped, which glints when the screen asks for a coin
    v.anim('token', gk.glint(FRAMES, 13, 60, (START + GAME + 1) % FRAMES), role='light', lit=False)


if __name__ == '__main__':
    gk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
