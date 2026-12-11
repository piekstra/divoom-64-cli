"""Hello, I'm Brioche: dough rises in a night oven, the timer dings, and a loaf pops out and wakes up.

    python3 designs/tools/brioche/hello_brioche.py

60 frames at 120 ms are 7.2 s: four bars at 133.33 bpm, the length of one pass of the tune, so a
bar is 15 frames and the ding in the second bar falls on frame 15. The loop:

  0-14   the dough rises and browns behind the oven window while the timer runs down
  15     ding: the oven drops out of the picture and the loaf spins up out of it
  22     it lands, and the cut end opens its eyes
  22-52  the art version says HI! and then I'M BRIOCHE; the face, which has the clock where the
         words go, says HI! in a speech bubble
  53-59  the oven comes back up over it all, with fresh dough in the tin

loaf_views.json holds the loaf's drawings, from six sides at two sizes: 50 pixels across for the
art version and 41 for the face.
"""
import json
import math
import os
import random
import sys
from collections import Counter

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'landscape'))
from landkit import Builder  # noqa: E402

SLUG = 'hello-brioche'
META = {
    "title": "Hello, I'm Brioche",
    "category": "cartoon",
    "description": "Dough rises in a night oven, and on the ding a loaf of brioche pops out to say hello. "
                   "#brioche #bread #baking #pixelart",
}
TEXT = ('#FFF6E4', '#FFCF7A')
N, FRAMES, SPEED = 64, 60, 120
DING, LAND, IM, NAME, CLOSE = 15, 22, 30, 34, 53     # the frames things happen on
MAX_COLOURS = 225                                    # in the moving layer; the sky has 20 or so of its own


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def hexed(c):
    return '#%02X%02X%02X' % tuple(max(0, min(255, int(round(v)))) for v in c)


def mix(a, b, t):
    return hexed([p + (q - p) * t for p, q in zip(rgb(a), rgb(b))])


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# ---- the plum sky

TOP, BOTTOM, GLOW, STAR = '#24122b', '#4f2340', '#7a3a52', '#ffe3a8'
TWINKLE = (0, 1, 2, 2, 1, 0, 0, 0, 0, 0)


def sky():
    px = {}
    for y in range(N):
        for x in range(N):
            c = mix(TOP, BOTTOM, round(y / 63 * 7) / 7)
            g = max(0.0, 1.0 - math.hypot(x + 0.5 - 32, y + 0.5 - 42) / 27)
            px[(x, y)] = mix(c, GLOW, round(g * 4) / 4 * 0.55)
    return px


def sparkle(px, x, y, size):
    if size <= 0:
        return
    px[(x, y)] = STAR
    for k in range(1, size + 1):
        for dx, dy in ((k, 0), (-k, 0), (0, k), (0, -k)):
            q = (x + dx, y + dy)
            if q in px:
                px[q] = mix(STAR, px[q], 0.45 * (k - 1))


# ---- the oven

STEEL = ['#0F2630', '#173743', '#214B58', '#2F6472', '#4B8A94']
SEAM, RIM, NEEDLE = '#081820', '#0B1E26', '#D4322E'
RED, GREEN = '#FF5A4A', '#6CFF7A'


class Oven:
    """The oven's front, from its top edge (row 0) to the foot of the panel: a strip with two knobs,
    a lamp and a timer, the handle, and the window with the tin behind it."""

    def __init__(self, strip, knob, dial, handle, window, heat, tin, rack, foot, hub):
        self.strip = strip          # the strip's last row
        self.knob = knob            # a knob's radius
        self.dial = dial            # the timer's radius, its face's and its hour marks'
        self.handle = handle        # the handle's first row
        self.window = window        # the window's first and last row
        self.heat = heat            # (row, colour): the glow in the window
        self.tin = tin              # the tin's first and last row
        self.rack = rack            # the rack's row and the element's
        self.foot = foot            # the first row below the window's frame
        self.hub = hub              # the row of the fire's centre, and how far it reaches

    def in_window(self, x, y, grow=0):
        x0, x1, y0, y1 = 8 - grow, 55 + grow, self.window[0] - grow, self.window[1] + grow
        if not (x0 <= x <= x1 and y0 <= y <= y1):
            return False
        cx = max(x0 + 3 - x, x - (x1 - 3), 0)
        cy = max(y0 + 3 - y, y - (y1 - 3), 0)
        return cx + cy <= 4

    def heat_at(self, y):
        for (a, c), (b, d) in zip(self.heat, self.heat[1:]):
            if y <= b:
                return mix(c, d, max(0, (y - a) / (b - a)))
        return self.heat[-1][1]

    def draw(self, px, top, dough, bake, needle, lamp, shake=0, glow=0.0):
        """Draw it with its top edge at row `top`. dough: how far it stands above the tin, or None
        for an empty tin; bake: 0 raw to 1 golden; needle: the timer's angle; shake: how far the
        ringing timer is off its place; glow: the element's, 0 to 1."""
        def put(x, y, c):
            if (x, y + top) in px:
                px[(x, y + top)] = c
        seam = self.strip + 1
        for y in range(N):
            for x in range(N):
                if y < seam:
                    c = STEEL[2] if y > 1 else STEEL[4] if y == 0 else STEEL[3]
                elif y == seam:
                    c = SEAM
                else:
                    c = STEEL[1] if 3 < x < 60 else STEEL[0]
                    if y == seam + 1 and 3 < x < 60:
                        c = STEEL[3]
                    if x == 4 and y > seam + 1:
                        c = STEEL[2]
                put(x, y, c)
        self._strip(put, needle, lamp, shake)
        h = self.handle
        for x in range(12, 52):
            put(x, h, '#F2F7F8' if 14 < x < 40 else '#B8C6CC')
            put(x, h + 1, '#8FA2AA')
            put(x, h + 2, RIM)
        for x in (12, 13, 50, 51):
            put(x, h - 1, '#8FA2AA')
            put(x, h + 2, '#8FA2AA')
        hub, reach = self.hub
        for y in range(self.window[0] - 3, N):
            for x in range(4, 60):
                if self.in_window(x, y):
                    c = self.heat_at(int((y + 1) // 2 * 2))
                    d = math.hypot((x - 31.5) / reach, (y - hub) / reach)
                    put(x, y, mix(c, '#FFC25A', (0.22 + 0.16 * glow) * max(0, 1 - d) // 0.06 * 0.06))
                elif self.in_window(x, y, 2):
                    put(x, y, SEAM if self.in_window(x, y, 1)
                        else STEEL[3] if y < sum(self.window) // 2 else '#A85A2A')
                elif self.foot <= y < self.foot + 2:
                    put(x, y, mix(STEEL[1], '#D87030', 0.35))
        rack, element = self.rack
        for x in range(9, 55):
            put(x, rack, '#7A2A14')
            if x % 2 == 0 or glow > 0.5:
                put(x, element, '#FFF0B0')
        self._tin(put)
        if dough:
            self._dough(put, dough, bake)

    def _strip(self, put, needle, lamp, shake):
        mid = self.strip / 2 + 0.5
        row = int(mid)
        for kx, a in ((9, -0.8), (21, 0.5)):
            for y in range(2, self.strip):
                for x in range(kx - 5, kx + 6):
                    d = math.hypot(x - kx, y - mid)
                    if d <= self.knob:
                        lit = '#D9E2E6' if x + y < kx + row - 1 else '#9FB0B8'
                        put(x, y, RIM if d > self.knob - 0.8 else lit)
            for r in (1, 2, 3):
                if r < self.knob:
                    put(int(round(kx + math.sin(a) * r)), int(round(mid - math.cos(a) * r)), '#B23A3A')
        for x in (32, 33):
            for y in (row, row + 1):
                put(x, y, lamp)
        for x, y in ((31, 0), (31, 1), (34, 0), (34, 1), (32, -1), (33, -1), (32, 2), (33, 2)):
            put(x, row + y, mix(lamp, STEEL[2], 0.6))
        tx, (outer, face, marks) = 50 + shake, self.dial
        for y in range(0, self.strip + 1):
            for x in range(43, 58):
                d = math.hypot(x - tx, y - mid)
                if d <= outer:
                    put(x, y, RIM if d > face else '#F7E9CC')
        for i in range(0, 12, 3):
            an = i * math.pi / 6
            put(int(round(tx + math.sin(an) * marks)), int(round(mid - math.cos(an) * marks)), '#8A6A52')
        for r in range(int(marks) + 1):
            put(int(round(tx + math.sin(needle) * r)), int(round(mid - math.cos(needle) * r)), NEEDLE)

    def _tin(self, put):
        y0, y1 = self.tin
        for y in range(y0, y1 + 1):
            inn = (y - y0) * 2 // 10
            for x in range(17 + inn, 47 - inn):
                c = '#3A3F4C'
                if x < 20 + inn:
                    c = '#8A93A4'
                elif x < 23 + inn:
                    c = '#5A6272'
                elif x > 43 - inn:
                    c = '#24262F'
                if y == y0:
                    c = '#C4CCD8' if x < 34 else '#8A93A4'
                if y == y1:
                    c = '#E07A2E'
                put(x, y, c)

    def _dough(self, put, dough, bake):
        rim = self.tin[0]
        raw = ['#B98A5A', '#E8C896', '#F8E6C0', '#FFF6DC']
        baked = ['#8A3C10', '#C86A1E', '#E89A3A', '#FFE0A0']
        ramp = [mix(a, b, bake) for a, b in zip(raw, baked)]
        edge = mix('#7A4A2A', '#4E220B', bake)
        pts = {}
        for i in range(4):
            cx = 21.2 + i * 7.1
            rx, top = 3.2 + 1.1 * min(1, dough / 9), rim - dough - (0.8 if i in (1, 2) else 0)
            for y in range(int(top) - 1, rim):
                for x in range(14, 50):
                    dy = min(0, y - (top + min(rx, dough / 1.5))) / max(1.5, min(rx, dough / 1.5))
                    dx = (x - cx) / rx
                    if dx * dx + dy * dy <= 1.05 and y >= top - 0.5:
                        light = -0.5 * dx - 0.72 * dy + 0.1
                        shine = abs(dx + 0.35) < 0.28 and y - top in (1, 2) and dough > 4
                        k = 3 if shine else 2 if light > 0.15 else 1 if light > -0.35 else 0
                        pts[(x, y)] = max(k, pts.get((x, y), 0))
        for (x, y), k in pts.items():
            put(x, y, ramp[k])
        for x, y in pts:
            if (x, y - 1) not in pts:
                put(x, y - 1, edge)
        for x, y in pts:
            if y < rim - 1:
                for dx in (-1, 1):
                    if (x + dx, y) not in pts:
                        put(x + dx, y, edge)


HEAT = ('#5A1B10', '#9A2E14', '#DC5A1E', '#FF9A36', '#FFD166')


# ---- the loaf

with open(os.path.join(HERE, 'loaf_views.json'), encoding='utf-8') as f:
    _doc = json.load(f)
VIEWS = {}
for _v in _doc['views']:
    VIEWS.setdefault(_v['size'], {})[_v['azimuth']] = {
        (_v['x'] + i, _v['y'] + j): _doc['legend'][ch]
        for j, row in enumerate(_v['rows']) for i, ch in enumerate(row) if ch != '.'}
SPIN = (110, 170, 230, 290, 350, 50)                # the sides it turns through as it pops out
INK, BLUSH = '#3A1608', '#F49A86'


def squashed(px, sy):
    """The loaf flattened to `sy` of its height on the same foot, and wider to match."""
    if sy == 1:
        return px
    xs, ys = [x for x, _ in px], [y for _, y in px]
    x_min, y0, foot = min(xs), min(ys), max(ys)
    sx = 1 / math.sqrt(sy)
    h = int(round((foot - y0 + 1) * sy))
    w = int(round((max(xs) - x_min + 1) * sx))
    x0 = int(round((x_min + max(xs)) / 2 - w / 2 + 0.5))
    out = {}
    for j in range(h):
        for i in range(w):
            q = (x_min + int((i + 0.5) / sx), y0 + int((j + 0.5) / sy))
            if q in px:
                out[(x0 + i, foot - h + 1 + j)] = px[q]
    return out


MOUTHS = {  # (dx, dy) from the mouth's left end: I ink, R inside, T tongue
    'smile': {(0, 0): 'I', (1, 1): 'I', (2, 1): 'I', (3, 0): 'I', (4, -1): 'I'},
    'open': {(0, 0): 'I', (1, 0): 'I', (2, 0): 'I', (3, -1): 'I', (4, -1): 'I', (0, 1): 'I', (4, 0): 'I',
             (0, 2): 'I', (4, 1): 'I', (1, 3): 'I', (2, 3): 'I', (3, 2): 'I',
             (1, 1): 'R', (2, 1): 'R', (3, 0): 'R', (3, 1): 'R', (1, 2): 'T', (2, 2): 'T'},
    'o': {(1, 0): 'I', (2, 0): 'I', (1, 1): 'I', (2, 1): 'I'},
}
MOUTHS['small'] = {(0, 0): 'I', (1, 0): 'I', (2, 0): 'I', (3, -1): 'I', (0, 1): 'I', (3, 0): 'I', (1, 2): 'I',
                   (2, 1): 'I', (1, 1): 'T'}
MOUTHS['small smile'] = {(0, 0): 'I', (1, 1): 'I', (2, 1): 'I', (3, 0): 'I'}
PAINT = {'I': INK, 'R': '#A8323A', 'T': '#FF8A86'}


def features(where, eyes, mouth):
    """The face on the cut end. where: its two eyes', blushes' and mouth's places."""
    f = {}
    for n, (ex, ey) in enumerate(where['eyes']):
        look = eyes if eyes != 'wink' else ('open', 'happy')[n]
        if look == 'open':
            for dx in (0, 1):
                for dy in (0, 1, 2):
                    f[(ex + dx, ey + dy)] = INK
            f[(ex, ey)] = '#FFFFFF'
        else:
            for dx in where['lid']:
                mid = dx in (0, 1)
                f[(ex + dx, ey + (2 if mid else 1) if look == 'shut' else ey + (0 if mid else 1))] = INK
    for p in where['blush']:
        f[p] = BLUSH
    mx, my = where['mouth']
    for (dx, dy), kind in MOUTHS[where['mouths'].get(mouth, mouth)].items():
        f[(mx + dx, my + dy)] = PAINT[kind]
    return f


def expression(f):
    """The loaf's eyes and mouth at a frame."""
    if f == LAND:
        return 'shut', 'o'
    if f == LAND + 1 or f in (40, 41):
        return 'shut', 'smile'
    if f in (43, 44, 45, 47, 48):
        return 'happy', 'open'
    if f >= 49:
        return 'wink', 'open'
    if f in (24, 25, 26, 27, 30, 31, 32, 34, 35, 36, 38, 39, 42, 46):
        return 'open', 'open'
    return 'open', 'smile'


def hop(f, at, height):
    return {1: -height + 1, 2: -height, 3: -height + 1}.get(f - at, 0)


# ---- words

LETTERS = {
    'B': ["######.", "##...##", "##...##", "##...##", "######.", "##...##", "##...##", "##...##", "######."],
    'R': ["######.", "##...##", "##...##", "##...##", "######.", "##.##..", "##..##.", "##...##", "##...##"],
    'I': ["####", ".##.", ".##.", ".##.", ".##.", ".##.", ".##.", ".##.", "####"],
    'O': [".#####.", "##...##", "##...##", "##...##", "##...##", "##...##", "##...##", "##...##", ".#####."],
    'C': [".#####.", "##...##", "##.....", "##.....", "##.....", "##.....", "##.....", "##...##", ".#####."],
    'H': ["##...##", "##...##", "##...##", "##...##", "#######", "##...##", "##...##", "##...##", "##...##"],
    'E': ["#######", "##.....", "##.....", "##.....", "#####..", "##.....", "##.....", "##.....", "#######"],
    'M': ["##...##", "###.###", "#######", "##.#.##", "##.#.##", "##...##", "##...##", "##...##", "##...##"],
    'D': ["######.", "##...##", "##...##", "##...##", "##...##", "##...##", "##...##", "##...##", "######."],
    'N': ["##...##", "###..##", "####.##", "##.####", "##..###", "##...##", "##...##", "##...##", "##...##"],
    'G': [".#####.", "##...##", "##.....", "##.....", "##.####", "##...##", "##...##", "##...##", ".######"],
    "'": ["##", "##", ".#", "#.", "..", "..", "..", "..", ".."],
    '!': ["##", "##", "##", "##", "##", "##", "..", "##", "##"],
}
BIG = {'H': ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
       'I': ["###", ".#.", ".#.", ".#.", ".#.", ".#.", "###"],
       '!': ["##", "##", "##", "##", "..", "##", "##"]}
BIG = {k: [''.join(c * 2 for c in r) for r in v for _ in (0, 1)] for k, v in BIG.items()}
GOLD = ('#FFF8E0', '#FFF0C0', '#FFE090', '#FFD166', '#FFBC4A', '#FFA63C')
BRIGHT = ('#FFFFFF', '#FFF6C0', '#FFE25A', '#FFD02E')


def word(px, text, y, f, start, font=LETTERS, gap=1, per=1, ramp=GOLD, glint=None):
    """Letters dropping in one after another, `per` frames apart, outlined in plum. glint: where a
    slanting gleam crosses the word."""
    x = (N - sum(len(font[c][0]) for c in text) - gap * (len(text) - 1)) // 2
    cells = {}
    for i, ch in enumerate(text):
        k = f - (start + i * per)
        rows = font[ch]
        if k >= 0:
            dy = {0: -3, 1: 1}.get(k, 0)
            for j, r in enumerate(rows):
                for m, c in enumerate(r):
                    if c == '#':
                        cells[(x + m, y + j + dy)] = ramp[j * len(ramp) // len(rows)]
        x += len(rows[0]) + gap
    for cx, cy in cells:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1, 2):
                q = (cx + dx, cy + dy)
                if q not in cells and q in px:
                    px[q] = '#A8452A' if (dx == 0 and dy == 1) else '#1C0C20'
    for q, c in cells.items():
        if q in px:
            if glint is not None and abs(q[0] + (q[1] - y) * 0.5 - glint) < 2.2:
                c = '#FFFFFF'
            px[q] = c


BUBBLE = [".#########.",
          "###########",
          "##o#o#o#o##",
          "##o#o#o#o##",
          "##ooo#o#o##",
          "##o#o#o####",
          "##o#o#o#o##",
          "###########",
          ".#########.",
          ".##........",
          "##........."]


def bubble(px, f):
    """The face's HI!, in a speech bubble at the right of the loaf's cut end."""
    k = f - (LAND + 2)
    x0, y0 = 53, 26 + {0: 2, 1: -1}.get(k, 0)
    for j, r in enumerate(BUBBLE):
        for i, c in enumerate(r):
            q = (x0 + i, y0 + j)
            if c != '.' and q in px:
                px[q] = INK if c == 'o' else '#FFF6E4'


# ---- confetti

PAPER = ('#FF6B8A', '#FFD166', '#3CD6C4', '#A78BFA', '#FFF3D4', '#FF9A3C')
SHAPES = (((0, 0), (1, 0), (0, 1), (1, 1)), ((0, 0), (1, 0)), ((0, 0),), ((0, 0), (0, 1)))


def throw_confetti():
    """Each piece's start, speed, colour, turn and the frame it appears on."""
    rnd = random.Random(11)
    out = []
    for i in range(64):                              # the pop: a fan of paper thrown up the sky
        an = math.radians(-90 + rnd.uniform(-62, 62))
        sp = rnd.uniform(5.0, 9.5)
        out.append((32 + rnd.uniform(-8, 8), 50, math.cos(an) * sp * 0.8, math.sin(an) * sp, PAPER[i % 6],
                    rnd.randrange(4), DING + 1 + rnd.choice((0, 0, 1))))
    for i in range(40):                              # and a second shower with the name
        out.append((rnd.uniform(0, 64), rnd.uniform(-10, -2), rnd.uniform(-0.4, 0.4), 0.8, PAPER[i % 6],
                    rnd.randrange(4), NAME - 3 + i // 4))
    return out


def confetti(px, f, pieces, shown=lambda x, y: True):
    for x, y, vx, vy, c, turn, born in pieces:
        if f < born:
            continue
        for _ in range(f - born):
            x += vx
            y += vy
            vx *= 0.84
            vy = min(1.25, vy * 0.84 + 0.22)
        x += 1.3 * math.sin((f + turn * 3) * 0.55)
        qx, qy = int(round(x)), int(round(y))
        t = (f // 2 + turn) % 4
        for dx, dy in SHAPES[t]:
            q = (qx + dx, qy + dy)
            if q in px and shown(*q):
                px[q] = c if t != 2 else mix(c, TOP, 0.3)


# ---- the two versions

class Layout:
    """What the art version and the face each put where."""


ART = Layout()
ART.oven_top = 0
ART.oven = Oven(strip=12, knob=4.2, dial=(6.2, 5.3, 4.4), handle=17, window=(23, 58),
                heat=list(zip((23, 34, 45, 53, 58), HEAT)), tin=(43, 53), rack=(54, 57), foot=61, hub=(52, 26))
ART.rise = (3, 9.5, 1.0)                             # the dough's start, how far it rises, and its bounce
ART.drop = (0, 8, 24, 44, 60)                        # the oven's way down on the ding, and back up
ART.back = (58, 40, 18, 4, 0, 1, 0)
ART.views, ART.shift = VIEWS[50], (0, 8)
ART.pop = (44, 20, 3, -5, -6, 1)                     # the loaf's height through its spin
ART.hops = ((24, 3), (IM, 4), (NAME, 4), (38, 4), (42, 5), (46, 5))
ART.squash = {LAND: 0.84, LAND + 1: 0.93, IM - 1: 0.95}
ART.face = {'eyes': ((41, 40), (50, 37)), 'lid': (-1, 0, 1, 2), 'mouth': (44, 43), 'mouths': {},
            'blush': ((39, 44), (40, 44), (39, 45), (40, 45), (52, 41), (53, 41), (52, 42), (53, 42))}
ART.stars = ((55, 24, 2), (6, 30, 1), (4, 52, 2), (60, 44, 1), (59, 6, 1), (4, 10, 1))
ART.words = True
ART.shown = staticmethod(lambda x, y: True)

FACE = Layout()
FACE.oven_top = 25
FACE.oven = Oven(strip=9, knob=3.4, dial=(4.2, 3.5, 2.8), handle=12, window=(17, 35),
                 heat=list(zip((17, 22, 28, 32, 35), HEAT)), tin=(26, 32), rack=(33, 34), foot=37, hub=(32, 24))
FACE.rise = (2.5, 5.5, 0.8)
FACE.drop = (0, 6, 16, 28, 39)
FACE.back = (36, 24, 12, 3, 0, 1, 0)
FACE.views, FACE.shift = VIEWS[41], (-2, 12)
FACE.pop = (38, 16, 13, 12, 8, 10)
FACE.hops = ((24, 2), (IM, 2), (NAME, 3), (38, 2), (42, 3), (46, 3))
FACE.squash = ART.squash
FACE.face = {'eyes': ((39, 38), (46, 35)), 'lid': (-1, 0, 1, 2), 'mouth': (42, 42),
             'mouths': {'open': 'small', 'smile': 'small smile'},
             'blush': ((37, 42), (38, 42), (48, 39), (49, 39))}
FACE.stars = ((6, 12, 2), (58, 8, 2), (4, 44, 2), (60, 50, 1), (8, 22, 1), (57, 20, 1))
FACE.words = False
FACE.shown = staticmethod(lambda x, y: y > 26 or not 9 < x < 55)


def draw_loaf(px, f, at):
    if f <= DING:
        return
    sx, sy = at.shift
    if f < LAND:
        i = f - (DING + 1)
        body, dy = at.views[SPIN[i]], at.pop[i]
    else:
        body = {**at.views[50], **features(at.face, *expression(f))}
        body = squashed(body, at.squash.get(f, 1))
        dy = sy + sum(hop(f, frame, height) for frame, height in at.hops)
        for x, y in body:                            # its shadow on the ground
            q = (x + sx + 1, y + dy + 2)
            if q in px and (x + 1, y + 2) not in body:
                px[q] = mix(px[q], '#140818', 0.35)
    for (x, y), c in body.items():
        q = (x + sx, y + dy)
        if q in px:
            px[q] = c


def draw_oven(px, f, at):
    oven, top = at.oven, at.oven_top
    beat = f / 3.75
    if f < DING:
        glow = 0.5 + 0.5 * math.cos(math.pi * beat)
        start, rise, bounce = at.rise
        bouncing = f - int(beat) * 3.75 < 1.2 and 0 < f < 13
        dough = start + rise * ease(f / 13) + (bounce if bouncing else 0)
        oven.draw(px, top, dough, ease((f - 3) / 10), -2.6 + 2.6 * f / DING, RED, 0, glow)
        sh = (0, 1, -1)[f % 3] if f >= 12 else 0     # it trembles before it rings
        if sh:
            q = dict(px)
            for x, y in q:
                if y >= top:
                    px[(x, y)] = q.get((x + sh, y), q[(x, y)])
    elif f < DING + len(at.drop):
        i = f - DING
        full = sum(at.rise[:2]) if i == 0 else None
        oven.draw(px, top + at.drop[i], full, 1.0, 0.0, GREEN, (1, -1, 1, -1, 0)[i], 1.0)
    elif f >= CLOSE:
        oven.draw(px, top + at.back[f - CLOSE], at.rise[0], 0, -2.6, RED, 0, 0.8)


def frame(f, at, pieces):
    px = sky()
    if DING < f <= CLOSE + 4:
        for i, (x, y, s) in enumerate(at.stars):
            sparkle(px, x, y, min(s, TWINKLE[(f + i * 3) % len(TWINKLE)]))
        confetti(px, f, pieces, at.shown)
    draw_loaf(px, f, at)
    if at.words:
        if LAND <= f < IM:
            word(px, 'HI!', 3, f, LAND, font=BIG, gap=2)
        if f >= IM:
            word(px, "I'M", 1, f, IM)
            word(px, 'BRIOCHE', 12, f, NAME, glint=(f - 44) * 9 - 4 if 44 <= f <= 53 else None)
    elif LAND + 2 <= f < 50:
        bubble(px, f)
    draw_oven(px, f, at)
    if at.words and DING <= f < DING + 6:
        word(px, 'DING!', 5 if f > DING else 4, f, DING - 3, per=0, ramp=BRIGHT)
    if f in range(DING, DING + 3):                   # a warm flash, gone in three frames
        for q in px:
            if at.words or q[1] >= at.oven_top:
                px[q] = mix(px[q], '#FFC65A', (0.16, 0.08, 0.03)[f - DING])
    return px


# ---- writing it

# One character a colour, the commonest first: JSON writes an ASCII one as a single byte.
KEYS = [chr(c) for c in range(33, 127) if chr(c) not in '."\\'] + [chr(c) for c in range(0x100, 0x200)]


def sprite(frames, under=None):
    """Whole frames as one sprite layer of at most MAX_COLOURS colours, the rarest ones taken to the
    nearest of the rest, clear wherever a frame is the same as `under`, the still picture beneath."""
    cells = [[None if under and under[(x, y)] == px[(x, y)] else px[(x, y)].upper() for x in range(N)]
             for px in frames for y in range(N)]
    counts = Counter(c for row in cells for c in row if c)
    ranked = sorted(counts, key=lambda c: (-counts[c], c))
    kept = ranked[:MAX_COLOURS]
    key = {c: KEYS[i] for i, c in enumerate(kept)}
    key[None] = '.'
    for c in ranked[MAX_COLOURS:]:
        key[c] = key[min(kept, key=lambda k: (sum((p - q) ** 2 for p, q in zip(rgb(c), rgb(k))), k))]
    rows = [''.join(key[c] for c in row) for row in cells]
    out = {"type": "sprite", "x": 0, "y": 0, "rows": rows[:N], "legend": {key[c]: c for c in kept}}
    if len(frames) > 1:
        out["poses"] = [rows[N * k:N * (k + 1)] for k in range(1, len(frames))]
    return out


def main():
    pieces = throw_confetti()
    still = sky()
    b = Builder(SLUG)
    b.add(sprite([still]), 'bg')
    b.add(sprite([frame(f, FACE, pieces) for f in range(FRAMES)], under=still), 'anim', only='face')
    b.art(sprite([frame(f, ART, pieces) for f in range(FRAMES)], under=still), 'anim')
    b.finish(TOP, TEXT, META, speed_ms=SPEED, frames=FRAMES)


if __name__ == '__main__':
    main()
