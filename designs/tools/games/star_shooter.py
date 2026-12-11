"""star-shooter: Star Shooter, a vertical space shooter of our own. Space jellyfish, round
glowing bells in magenta and violet with their tendrils trailing, swoop across in a curving
line; a small white and orange ship weaves left and right under them, firing paired cyan
bolts. It pops the first of the line and the last; the first drops a little green power
cell, which drifts down and the ship banks back to gather just before the next line comes
in. Behind them the stars fall past, some slow and some fast, and a teal ringed planet stands
in a rose nebula. In the art version the line curls down from the top of the panel, the
planet is great and the score line is along the top."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import games_kit as gk  # noqa: E402
from games_kit import C, N, mix, sprite, at, clip, merged, outlined, noise, near_calm  # noqa: E402

SLUG = 'star-shooter'
FRAMES = 20
SPEED = 130
META = {"title": "Star Shooter", "category": "creative",
        "description": "A little ship weaves under a swooping line of glowing space jellyfish, popping two and "
                       "gathering a power cell, beside a teal ringed planet. #spaceshooter #retro #pixelart"}

INK = '#05050C'
TAU = 2 * math.pi


# ---- the ship: 13 px wide and level, narrower as it banks; banking left here, mirrored for right

SHIP_PAL = {'w': '#FFFFFF', 'W': '#DCE6FA', 's': '#93A2CE', 'S': '#55628F', 'D': '#2C3560',
            'o': '#FF9A2E', 'O': '#E05A14', 'r': '#A02A1C',
            'c': '#22C8FA', 'C': '#C4FAFF', 'n': '#0E5AA8'}
LEVEL = ['......w......',
         '.....wWs.....',
         '.....wWs.....',
         '....wCcns....',
         '....wCcns....',
         '....wcnns....',
         'o..wwWWWss..O',
         'o.wwoWWWoss.O',
         'owwooWWsoOsSO',
         'owooWssSsoOSO',
         'Oo..SDoDS..OO',
         'O....DSD....r']
HALF = ['.....w.....',
        '....wWs....',
        '....wWs....',
        '...wCwss...',
        '...Ccnws...',
        '...cnnws...',
        'o..wnwws..o',
        'o.wwWWwws.o',
        'OwooWWwoowo',
        'OOOsWWsooow',
        'r..SDoDS.oo',
        '....DSD...O']
FULL = ['....w....',
        '...wWs...',
        '...wWs...',
        '..Ccwws..',
        '..Ccnws..',
        '..cnnws..',
        'O.wnwww.o',
        'O.sWWww.o',
        'OSOWWwowo',
        'rOOsWwoow',
        'r..DoDsoo',
        '...DSD..O']
SHIP = [sprite(rows, SHIP_PAL) for rows in (LEVEL, HALF, FULL)]
SHIP_W = [13, 11, 9]
SHIP_Y = 48                                   # the row of its nose
WEAVE, MIDDLE, TURN = 15, 32, 6               # how far it swings, about what, and the frame it crosses going right


def ship_at(k):
    """The ship at frame k: the column of its middle, and how it banks (-1 hard left .. 1 hard right)."""
    a = TAU * (k - TURN) / FRAMES
    return int(round(MIDDLE + WEAVE * math.sin(a))), math.cos(a)


GLOW = ('#C8FF7A', '#86F44A', '#1EB84C')      # its edge as it takes the power cell
LIFE = ['..w..', '.wcw.', 'owwwo', 'o.w.o']      # a spare one, in the score line


def ship(k, edge=INK):
    x, lean = ship_at(k)
    pose = 2 if abs(lean) > 0.8 else 1 if abs(lean) > 0.3 else 0
    px = at(SHIP[pose], x - SHIP_W[pose] // 2, SHIP_Y, flip=pose > 0 and lean > 0)
    px = outlined(px, edge)
    # the engine's flame: long, longer, long, short, so it breathes rather than flickers
    long = (3, 4, 3, 2)[k % 4]
    foot = SHIP_Y + 12
    flame = {}
    for j in range(long):
        wide = 1 if j < long - 1 else 0
        for dx in range(-wide, wide + 1):
            flame[(x + dx, foot + j)] = ('#FFF8C0' if j == 0 else '#FFE04A' if j < long - 1 else '#FF9A2E') \
                if dx == 0 else ('#FFB02E' if j < long - 2 else '#E0501A')
    return merged(px, flame)


# ---- the jellyfish

PINK = {'h': '#FFD6F6', 'l': '#FF92E0', 'm': '#F444B8', 'M': '#B81C90', 'P': '#70186C', 'w': '#FFFFFF', 'Y': '#FFF6A8',
        'edge': '#3A0A3C', 't': '#F070D0', 'T': '#9A2C9C'}
VIOLET = {'h': '#EADFFF', 'l': '#C8A4FF', 'm': '#9C5CFF', 'M': '#6A2CD8', 'P': '#3C1684', 'w': '#FFFFFF',
          'Y': '#B8FFFF', 'edge': '#1E0E50', 't': '#B48CFF', 'T': '#6238BC'}
OPEN = ['...hhhhh...',
        '.hhwlmmmmm.',
        'hlwlmllmmmM',
        'hllmlYYlmmM',
        'lmmmlYYlmMM',
        'MPMmPMmPMMP']
MID = ['....hhh....',
       '..hhwlmmm..',
       '.hlwlmmmmM.',
       '.hlmlllmmM.',
       '.lmmlYYmMM.',
       '.mmmlYYmMM.',
       '.PMmPMmPMP.']
SHUT = ['....hhh....',
        '...hwlmm...',
        '..hwlmmmM..',
        '..hlmllmM..',
        '..lmlYYmM..',
        '..mmlYYMM..',
        '..MMmmmMM..',
        '...PMPMP...']
BELLS = (OPEN, OPEN, MID, SHUT, MID)           # one squeeze every five frames
ROOTS = {id(OPEN): (1, 4, 6, 9), id(MID): (2, 5, 8), id(SHUT): (3, 5, 7)}


def jelly(x, y, beat, pal, going):
    """A jellyfish whose bell's middle is at (x, y), at `beat` of its squeeze, swimming `going`
    (-1 left, 1 right: its tendrils trail the other way)."""
    rows = BELLS[beat % 5]
    bell = at(sprite(rows, pal), x - 5, y - 3)
    tail = {}
    top = y - 3 + len(rows)
    n = 12 - len(rows)
    loose = 0.0 if rows is SHUT else 1.0                        # they hang straight as the bell shuts
    for i, r in enumerate(ROOTS[id(rows)]):
        for j in range(n - (i % 2)):
            dx = loose * (0.55 * math.sin(TAU * (beat / 5 - j * 0.09) + i * 0.2) - going * 0.22 * (j + 1))
            tail[(int(round(x - 5 + r + dx)), top + j)] = pal['t'] if j < 3 else pal['T']
    return merged(tail, outlined(bell, pal['edge']))


# ---- the line they swim in

class Line:
    """Where the jellyfish go in one version. path: points the line passes through, smoothed; every
    jellyfish swims along it, PACE px a frame and GAP px behind the one before, in lines of COUNT."""
    PACE = 4
    GAP = 16
    COUNT = 4

    def __init__(self, art):
        pts = ([(38, -34), (39, -12), (43, 4), (54, 13), (57, 24), (46, 32), (20, 32), (4, 38), (-8, 48), (-20, 60)]
               if art else
               [(86, 64), (72, 50), (60, 39), (46, 33), (32, 32), (20, 33), (6, 40), (-7, 52), (-18, 64)])
        self.pts = spline(pts)
        # the first jellyfish is popped at frame POP[0] over column POP_X[0], the last at POP[1] over POP_X[1]
        near = [i for i in range(len(self.pts)) if self.pts[i][1] > 26]
        s0 = min(near, key=lambda i: abs(self.pts[i][0] - POP_X[0]))
        self.start = s0 - self.PACE * POP[0]          # the leader's place at frame 0
        s1 = self.start + self.PACE * POP[1] - self.GAP * (self.COUNT - 1)
        self.pop = {0: s0, self.COUNT - 1: s1}

    def place(self, s):
        return self.pts[s] if 0 <= s < len(self.pts) else None

    def swimmers(self, k):
        """Each jellyfish in sight at frame k: (which, place along the path)."""
        lap = self.PACE * FRAMES
        for i in range(self.COUNT):
            s = self.start + self.PACE * k - self.GAP * i
            for j in range(-3, 6):
                yield i, s + lap * j


def spline(pts):
    """A smooth curve through points, as a list of points one pixel apart along it."""
    out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1:i + 3]
        for j in range(60):
            t = j / 60
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                                    + (-a + 3 * b - 3 * c + d) * t ** 3) for a, b, c, d in zip(p0, p1, p2, p3)))
    even, gone = [out[0]], 0.0
    for a, b in zip(out, out[1:]):
        gone += math.dist(a, b)
        if gone >= len(even):
            even.append(b)
    return even


POP = (5, 11)                                  # the frames the two are hit
FLIGHT = 2                                     # frames a bolt takes to reach them
POP_X = tuple(ship_at(k - FLIGHT)[0] for k in POP)
VOLLEYS = (0, POP[0] - FLIGHT, POP[1] - FLIGHT, 12, 16)      # when it fires; the others fly clear of every jellyfish
GATHER = 18                                    # the frame the ship reaches the power cell


# ---- what flies

def bolt(x, y, top):
    """A pair of bolts, their tips at row y, once fired from column x; gone above row `top`."""
    px = {}
    if y < top:
        return px
    for dx in (-3, 3):
        for j, c in enumerate(('#FFFFFF', '#E4FEFF', '#7CECFF', '#20D4FA', '#0C6CC0')):
            px[(x + dx, y + j)] = c
    return px


def pop(i, x, y, pal):
    """A jellyfish bursting, frame i of 4: a crisp star, then a ring of its light flying apart."""
    d = {}
    if i == 0:
        for r in range(0, 6):
            for dx, dy in ((r, 0), (-r, 0), (0, r), (0, -r)):
                d[(x + dx, y + dy)] = '#FFFFFF' if r < 4 else pal['Y']
        for r in range(1, 3):
            for dx, dy in ((r, r), (-r, r), (r, -r), (-r, -r)):
                d[(x + dx, y + dy)] = '#FFFFFF' if r == 1 else pal['Y']
        for dx, dy in ((1, 2), (2, 1)):
            for sx in (-1, 1):
                for sy in (-1, 1):
                    d[(x + sx * dx, y + sy * dy)] = pal['Y']
        return outlined(d, pal['m'])
    rings = {1: ((2.6, '#FFF8C0', 8, 0.0), (5.0, pal['l'], 8, 0.5)),
             2: ((5.0, '#FFE04A', 8, 0.0), (7.2, pal['m'], 8, 0.5)),
             3: ((7.6, pal['M'], 8, 0.25),)}[i]
    for r, c, count, turn in rings:
        for j in range(count):
            a = TAU * (j + turn) / count
            p = (int(round(x + r * math.cos(a))), int(round(y + r * math.sin(a))))
            d[p] = c
            if i == 1 and r > 3:
                d[(p[0] - int(round(math.cos(a))), p[1] - int(round(math.sin(a))))] = pal['m']
    return d


CELL_PAL = {'w': '#FFFFFF', 'G': '#D8FF7A', 'g': '#6CF03C', 'd': '#1C9C38', 's': '#C2CCE8', 'S': '#6A78A4'}
CELLS = [['.sws.', 'gwGgd', 'gGggd', 'gggdd', '.SsS.'],
         ['.sws.', 'gGwgd', 'ggGwd', 'gggGd', '.SsS.']]


def cell(x, y, k):
    """The power cell, its middle at (x, y): a green glass one with steel caps, a glint passing over it."""
    return outlined(at(sprite(CELLS[(k // 2) % 2], CELL_PAL), x - 2, y - 2), INK)


def gathered(i, x, y):
    """The ship's glow as it takes the cell, frame i of 3: green sparks leaving it."""
    d = {}
    for j in range(8):
        a = TAU * (j + 0.5) / 8
        r = (9.0, 10.5, 12.0)[i]
        p = (int(round(x + r * math.cos(a))), int(round(y + r * 0.85 * math.sin(a))))
        d[p] = ('#E8FFB0', '#86F44A', '#1EB84C')[i]
    return d


def action(v):
    """Everything that plays, one layer: n frames."""
    line = Line(v.art)
    top = 8 if v.art else 29
    out = []
    spots = {i: tuple(int(round(c)) for c in line.place(s)) for i, s in line.pop.items()}
    for k in range(FRAMES):
        d = {}
        # bolts
        for f in VOLLEYS:
            if v.art and f == 12:
                continue                         # there it would fly through the line coming down
            age = (k - f) % FRAMES
            hit = (f + FLIGHT) % FRAMES in POP
            if age < (FLIGHT if hit else 9):
                y = SHIP_Y - 2 - 6 * age
                d.update(bolt(ship_at(f)[0], y, top))
        # the power cell drifting down from where the first was popped
        x0, y0 = spots[0]
        fall = (k - POP[0]) % FRAMES
        last = GATHER - POP[0]
        cells = {}
        if 1 <= fall < last:
            cells = cell(x0, int(round(y0 + (SHIP_Y + 4 - y0) * (fall / last) ** 0.62)), k)
        # jellyfish
        for i, s in line.swimmers(k):
            p = line.place(s)
            if p is None or (i in line.pop and s >= line.pop[i]):
                continue
            q = line.place(s + 1) or p
            b = line.place(s - 1) or p
            x, y = int(round(p[0])), int(round(p[1]))
            d.update(jelly(x, y, s // line.PACE + 2 * i, PINK if i % 2 == 0 else VIOLET, (q[0] - b[0]) / 2))
        for i, s in line.pop.items():
            age = (k - POP[0 if i == 0 else 1]) % FRAMES
            if age < 4:
                d.update(pop(age, *spots[i], PINK if i % 2 == 0 else VIOLET))
        d.update(cells)
        age = (k - GATHER) % FRAMES
        if age < 3:
            d.update(gathered(age, ship_at(k)[0], SHIP_Y + 6))
        d.update(ship(k, GLOW[age] if age < 3 else INK))
        if v.art:
            lit = any((k - f) % FRAMES < 3 for f in (*POP, GATHER))
            d.update(gk.hud(4250, lives=2, colours=('o', 'y' if lit else 'w'), life=LIFE))
        out.append(clip(d, 0, 0 if v.art else 28, N - 1, N - 1))
    return out


# ---- the sky: a nebula, a ringed planet, falling stars

def lumps(x, y, seed, scale):
    """Smooth noise about -1..1 at (x, y): lumps `scale` px across, with finer ones on them."""
    total, weight = 0.0, 1.0
    for octave in range(3):
        s = scale / 2 ** octave
        fx, fy = x / s, y / s
        ix, iy = math.floor(fx), math.floor(fy)
        ux, uy = fx - ix, fy - iy

        def lean(i, j):
            a = TAU * noise(ix + i, iy + j, seed + 13 * octave)
            return math.cos(a) * (ux - i) + math.sin(a) * (uy - j)
        sx, sy = ux * ux * ux * (ux * (6 * ux - 15) + 10), uy * uy * uy * (uy * (6 * uy - 15) + 10)
        top = lean(0, 0) * (1 - sx) + lean(1, 0) * sx
        foot = lean(0, 1) * (1 - sx) + lean(1, 1) * sx
        total += weight * (top * (1 - sy) + foot * sy)
        weight *= 0.5
    return total * 1.4


ROSE = ['#160A24', '#260F34', '#3C144A', '#581C58', '#782C64', '#9C4272']
DUSK = ['#0C0C22', '#12102E', '#1A163E', '#241C4E', '#30245E']


def nebula(v):
    """A long cloud of gas across the sky low down: rose at its heart, violet along its upper edge."""
    for y in range(N):
        for x in range(N):
            wx = x + 5 * lumps(x, y, 21, 22)
            wy = y + 5 * lumps(x, y, 34, 22)
            if v.art:
                across = (wy - (52 - 0.5 * wx)) / 17
            else:
                across = (wy - (57 - 0.24 * wx)) / 13
            body = math.exp(-across * across) * (0.62 + 0.75 * lumps(wx, wy, 5, 15))
            edge = math.exp(-(across + 0.95) ** 2 * 2.2) * (0.55 + 0.8 * lumps(wx, wy, 9, 13))
            if not v.art:
                fade = min(1.0, max(0.0, (y - 27) / 9))
                body, edge = body * fade, edge * fade
            ramp, d = (ROSE, body) if body > edge else (DUSK, edge)
            i = int(d * 7) - 1
            if i >= 0:
                v.back.put(x, y, C(ramp[min(len(ramp) - 1, i)]))


PLANET = ['#0A1A30', '#0B2340', '#0C2E4E', '#0D3C5C', '#0F4C6A', '#146078', '#1C7A86', '#2E9894', '#54B8A4', '#8CDCBC']
RING = ['#1A0C22', '#341634', '#5C2448', '#8C3C5C', '#B85A6C', '#DC8284', '#F4B4A4']


def planet(v, cx, cy, r, tilt, flat, light=(-0.62, -0.36, 0.70)):
    """The ringed planet at (cx, cy), radius r: shaded, banded along its ring, the ring tilted
    `tilt` degrees and seen `flat` (0 edge on .. 1 from above). Returns the pixels it covers."""
    a = math.radians(tilt)
    ca, sa = math.cos(a), math.sin(a)
    tip = math.sqrt(1 - flat * flat)
    axis = (sa * tip, -ca * tip, flat)                           # the pole it turns about
    covered = set()

    def lay(x, y, c, hides=True):
        if v.art or y > 27:
            v.back.put(x, y, C(c))
            if hides:
                covered.add((x, y))

    def ring_at(x, y):
        """How bright the ring is at a point (None off it), and whether that is its near side."""
        dx, dy = x - cx, y - cy
        u, w = dx * ca + dy * sa, (dy * ca - dx * sa) / flat
        d = math.hypot(u, w) / r
        if not 1.36 <= d <= 2.12:
            return None
        steep = math.hypot(u, w / flat) / (d * r * r)            # how much d changes in a pixel
        b = 4.4 if d < 1.7 else 3.3 if d > 1.8 or steep > 0.1 or r < 16 else 1.4     # no gap where it is under a pixel
        b += -0.7 * u / (2.1 * r)                                # brighter toward the light
        sx, sy, sz = dx / r, dy / r, -(dx * axis[0] + dy * axis[1]) / (axis[2] * r)
        toward = sx * light[0] + sy * light[1] + sz * light[2]
        if toward < 0 and sx * sx + sy * sy + sz * sz - toward * toward < 1:
            b = 0.6                                              # in the planet's shadow
        return b, w > 0

    def ring(x, y):
        """The ring's colour at a pixel, averaged over nine points of it."""
        got = [ring_at(x + i / 3, y + j / 3) for i in (-1, 0, 1) for j in (-1, 0, 1)]
        got = [g for g in got if g]
        if len(got) < 5:
            return None
        return RING[max(0, min(len(RING) - 1, int(sum(g[0] for g in got) / len(got) + 0.5)))], \
            sum(g[1] for g in got) * 2 > len(got)

    for y in range(N):
        for x in range(N):
            got = ring(x, y)
            if got and not got[1]:
                lay(x, y, got[0])
            dx, dy = (x - cx) / r, (y - cy) / r
            d = math.hypot(dx, dy)
            if d <= 1:
                z = math.sqrt(1 - d * d)
                lit = dx * light[0] + dy * light[1] + z * light[2]
                lat = dx * axis[0] + dy * axis[1] + z * axis[2]
                s = 1.2 + 6.6 * max(0.0, lit) ** 1.1
                bands = 0.6 * math.sin(lat * 10 + 0.4) + 0.35 * math.sin(lat * 21 + 2.0)
                s += bands * min(1.0, max(0.0, lit + 0.1) * 2)
                if d > 1 - 1.2 / r and dx * light[0] + dy * light[1] > 0.35:
                    s += 1.6                                     # the air along its lit edge
                lay(x, y, PLANET[max(0, min(len(PLANET) - 1, int(s + 0.5)))])
            elif d < 1 + 2.3 / r and not got:
                k = (dx * light[0] + dy * light[1]) / d
                if k > 0.15:
                    air = (0.5 if d < 1 + 1.2 / r else 0.22) * min(1.0, k * 1.5)
                    lay(x, y, mix(v.back.get(x, y)[1], '#1E8A98', air), hides=False)
            if got and got[1]:
                lay(x, y, got[0])
    return covered


# the stars: (how many, px a frame, rows from first to last, its tones from dim to bright)
STARS = ((16, 1, ('#23284A', '#4A5280', '#7680B0')), (9, 2, ('#343C68', '#7C88BC', '#C8D2F4')),
         (5, 4, ('#4A5688', '#A8B8E8', '#FFFFFF')))


def stars(v, hidden):
    """Stars falling at three speeds, each fading in, crossing and fading out once a loop at its
    own time; the fastest leave a tail. hidden: pixels they pass behind. On the face they keep
    to the edges beside the clock and to the sky below it."""
    rnd = random.Random(11)
    out = [dict() for _ in range(FRAMES)]
    for count, pace, tones in STARS:
        run = pace * FRAMES
        for i in range(count):
            x = rnd.randrange(N)
            if v.art or x < 9 or x > 55:
                y0 = rnd.randrange(-run // 2, N - run // 2)
            else:
                y0 = rnd.randrange(28 - run // 4, N - run // 4)
            ph = rnd.randrange(FRAMES)
            for k in range(FRAMES):
                t = (k + ph) % FRAMES
                y = y0 + pace * t
                w = math.sin(math.pi * (t + 0.5) / FRAMES)
                tone = tones[0 if w < 0.35 else 1 if w < 0.7 else 2]
                for j in range(2 if pace >= 4 else 1):
                    p = (x, y - j)
                    if p in hidden or not (8 if v.art else 0) <= p[1] < N:      # the score line's rows
                        continue
                    if not v.art and (near_calm(*p) or (9 <= x <= 55 and p[1] < 29)):
                        continue
                    out[k][p] = tone if j == 0 else mix(tone, '#0A0916', 0.6)
    return out


# ---- the picture

def paint(v):
    gk.backdrop(v)
    nebula(v)
    hidden = planet(v, 41.5, 35.5, 19, -20, 0.28) if v.art else planet(v, 48.5, 51.0, 13.6, -16, 0.25)
    v.anim('stars', stars(v, hidden), role='bg', lit=False)
    v.anim('action', action(v), lit=False)


if __name__ == '__main__':
    play = {c for art in (False, True) for f in action(gk.Version(art, FRAMES)) for c in f.values()}
    gk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=play)
