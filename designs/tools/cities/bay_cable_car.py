"""bay-cable-car: Cable Car to the Rock, Cities after Dark.

Rio de Janeiro's bay at sunset, from the air beside the cable. A rounded glass gondola of our
own design hangs near and large from its cable by a sturdy arm: a cream roof, tall panes
glowing gold with three passengers behind them, a red belly, and nothing written on it. The
cable climbs to the Rock, a steep smooth dome of granite standing out of the sea, lit gold and
rose on the side of the sun and violet in shadow, forest at its foot and a small station at
its top. The sun sits on the horizon between the two and lays its glitter on still water. Far
hills stand in haze, plain and empty. Below, a beach curves round the bay with the first
lights of the city along it.

The loop's story (48 frames at 200 ms): all is quiet, then the gondola climbs its cable, a
whole pixel at a time, while the lamps along the beach come on one by one. On the far line a
tiny gondola leaves the summit's station, comes down and passes behind the near one, bound for
the lower hill's station. The near gondola waits, then eases back; the lamps dim before
the seam. The glitter shifts slowly all the while.

The face keeps the deep sky behind the clock and date: the Rock's top rises in the right
column, and all else lies below row 26. The art version has a larger gondola, a Rock half as
tall again with the cable sweeping up to it, two early stars, and one bird gliding.

Helpers of this design's own: near_line() and far_line() (the cables), rock() (the granite
dome, shaded round from its left edge), gondola() (from a table of measures, one for each
version), hills(), shore() (the beach and the city along it), glitter(), boats().
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cities_kit as ck  # noqa: E402
from cities_kit import C, mix, put, noise  # noqa: E402

SLUG = 'bay-cable-car'
FRAMES = 48
SPEED = 200
META = {"title": "Cable Car to the Rock", "category": "nature",
        "description": "A cable car glides up to Sugarloaf above the bay at sunset as the lights come on along the "
                       "beach. #riodejaneiro #cablecar #pixelart"}

HORIZON = 46                        # the water's first row
SUN_ROW = 45                        # the sun's middle row: half of it is already under

# The two versions' measures. top: the Rock's summit; axis: its middle column; spread: how wide
# it is at the water (the face's comes from FACE_EDGE). car: the gondola's middle column at rest; climb: how many columns it
# climbs; arm: rows from the cable to its roof. sun: the sun's column.
FACE = dict(top=20, axis=59.5, station=(57, 18), car=17, climb=8, arm=3, sun=40)
ART = dict(top=7, axis=58, spread=15.0, station=(53, 6), car=17, climb=7, arm=5, sun=40)


def ramped(k, a, b, c, d):
    """A level that rises from 0 at frame a to 1 at b, holds to c and falls to 0 at d."""
    return ck.smoothstep((k - a) / max(1, b - a)) * (1 - ck.smoothstep((k - c) / max(1, d - c)))


# ---- the sky, the sun

SKY_FACE = ck.SKY_TOP + [(28, '#33306E'), (30, '#633E86'), (33, '#A9568C'), (37, '#E67C7C'), (41, '#FFAA74'),
                         (46, '#FFCB86'), (63, '#FFCB86')]
SKY_ART = [(0, '#070F2B'), (9, '#141F4C'), (15, '#2B2D6C'), (21, '#573A82'), (27, '#95508C'), (33, '#D36C82'),
           (39, '#F89874'), (46, '#FFCB86'), (63, '#FFCB86')]


def sky(v, m):
    sun = m['sun']
    stops = SKY_ART if v.art else SKY_FACE
    ck.sky(v, stops, glow_at=(sun, SUN_ROW, 15, '#FFDC94'))
    for (x, y, a) in ([(9, 6, 0.8), (38, 5, 0.6)] if v.art else [(5, 7, 0.75), (8, 19, 0.45)]):
        put(v, x, y, C(mix(ck.stops_colour(stops, y), '#F4F0FF', a)), v.back)
    for y in range(SUN_ROW - 4, SUN_ROW + 1):
        for x in range(sun - 5, sun + 6):
            d = math.hypot(x - sun, y - SUN_ROW - 0.2)
            if d < 3.7:
                put(v, x, y, C('#FFF6CE' if d < 2.9 else '#FFE9A8'), v.back)


# ---- the far hills, and the lower hill with its station

def hills(v):
    """Two lines of low round hills in haze, and at the left the green lower hill."""
    for x in range(64):
        far = max(4.2 * math.exp(-((x - 27) / 6.0) ** 2), 3.2 * math.exp(-((x - 14) / 7.0) ** 2),
                  2.4 * math.exp(-((x - 36) / 4.0) ** 2), 1.0)
        near = max(5.0 * math.exp(-((x - 19) / 5.0) ** 2), 2.8 * math.exp(-((x - 29) / 4.5) ** 2), 0.0)
        for h, c, rim in ((far, '#C46C82', '#E08A86'), (near, '#96587F', '#BC6E84')):
            t = int(round(h))
            for y in range(HORIZON - t, HORIZON):
                put(v, x, y, C(rim if y == HORIZON - t else c))
    for x in range(0, 14):
        t = int(round(10.5 * math.sqrt(max(0.0, 1 - (x / 12.6) ** 2)) ** 0.9))
        for j, y in enumerate(range(HORIZON + 1 - t, HORIZON + 2)):
            side = x / 13.0
            c = mix('#2C2C58', '#4A4468', side)
            if noise(x // 2, y // 2, 4) > 0.6:
                c = mix(c, '#2A4A50', 0.5)
            if j == 0:
                c = mix('#6C5478', '#E08A7C', side)
            put(v, x, y, C(c))
    # the lower station: a white box, its lit window, its roof
    for x in range(0, 6):
        put(v, x, HORIZON - 13, C('#FFE6CC'))
        if x < 5:
            put(v, x, HORIZON - 12, C('#FFD27A' if x % 2 else '#8A6288'))
            put(v, x, HORIZON - 11, C('#A77E92'))


LOWER_STATION = {(x, y) for x in range(0, 6) for y in range(HORIZON - 13, HORIZON - 1)}


# ---- the Rock

ROCK = ['#FFD08A', '#FBA678', '#E27E78', '#B85E80', '#8A4A80', '#633C78', '#48306A', '#36275A']


# The face's dome, its left edge row by row from the summit: the crown keeps right of the clock
# and the shoulder swells out below it.
FACE_EDGE = [58, 56, 55, 55, 54, 54, 53, 52, 51, 50, 50, 49, 49, 49, 48, 48, 48, 48, 47, 47, 47, 47, 47, 46]


def rock_edge(m, y):
    """(left, right) of the Rock at row y: round at the crown, then a steep smooth wall."""
    if m is FACE:
        a = FACE_EDGE[min(len(FACE_EDGE) - 1, y - m['top'])]
        return a, 2 * m['axis'] - a
    t = (y - m['top'] + 0.6) / (HORIZON - m['top'])
    w = m['spread'] * min(1.0, t) ** 0.40
    return m['axis'] - w, m['axis'] + w * 0.92


def rock(v, m):
    """The granite dome: gold on its edge toward the sun, through rose to violet, with long
    faint streaks down its face, and the forest round its foot."""
    for y in range(m['top'], HORIZON + 3):
        a, b = rock_edge(m, y)
        for x in range(int(math.ceil(a)), min(63, int(b)) + 1):
            u = (x - a) / max(1.0, b - a)                                # 0 the sun's side .. 1 the far side
            s = 0.2 + 8.2 * u ** 0.85
            s += 0.9 * (noise(int(u * 11), 2, 14) - 0.5)                 # the streaks, following the dome
            s += 0.5 * (noise(int(u * 7), y // 6, 15) - 0.5)
            if y - m['top'] < 2:
                s -= 1.2
            s = max(0.0, min(len(ROCK) - 1.0, s))
            put(v, x, y, C(ROCK[int(s + 0.5)]))
    # forest: round crowns, dark, each lit on its sunny shoulder
    foot = HORIZON + 3
    left = int(rock_edge(m, HORIZON)[0]) - 3
    for x in range(left, 64):
        e = min(1.0, (x - left) / 5.0)
        h = e * (4.0 + 1.6 * math.sin(x * 1.25) + 1.4 * math.sin(x * 0.37 + 1.0) + 0.06 * (x - left))
        t = int(round(h))
        for y in range(foot - t, foot + 1):
            c = '#26394A' if noise(x // 2, y // 2, 9) > 0.45 else '#1E2C42'
            if y == foot - t:
                c = mix('#C08468', '#3F6258', min(1.0, (x - left) / 7.0))
            elif y == foot - t + 1:
                c = '#35524E'
            put(v, x, y, C(c))


def station(v, m):
    """The summit's station, small and plain: a flat cream roof over a lit room."""
    x0, y0 = m['station']
    px = {}
    w = 5 if m is ART else 4
    for i in range(w):
        px[(x0 + i, y0 - 1)] = '#FFEACB' if i < w - 1 else '#C9A9B4'
        px[(x0 + i, y0)] = '#FFD27A' if i % 2 == 0 else '#8A6288'
        px[(x0 + i, y0 + 1)] = '#A77E92'
    for (x, y), c in px.items():
        put(v, x, y, C(c))
    return set(px)


# ---- the cables

def near_line(art, x):
    """The near cable's row at column x, climbing to the summit's station, steeper as it nears."""
    if art:
        u = 53 - x
        return 8 + 0.36 * u - 0.0018 * u * u + 1.6 * (1 - math.exp(-u / 5.0))
    u = 53 - x
    return 26.4 + 0.2 * u + 1.2 * (1 - math.exp(-u / 4.0)) if u >= 0 else max(20, 26 + 2 * u)


def far_line(art, x):
    """The far cable's row: from the summit down to the lower hill, with a deep sag."""
    if art:
        t = (53 - x) / 49.0
        return 8 + 27 * t + 4 * 8.0 * t * (1 - t)
    u = 53 - x
    if u < 0:
        return 28 + 2 * u + (u <= -2)             # up to the station, clear of the clock
    return 27.6 + 8.5 * (1 - math.exp(-u / 8.0)) - 0.09 * u


def line(v, f, x0, x1, colour):
    """A cable one pixel thick along f(x), no gaps; colour(x) -> '#rrggbb'."""
    last = None
    for x in range(x0, x1 + 1):
        y = int(round(f(x)))
        ys = [y] if last is None or abs(y - last) < 2 else list(range(min(y, last + (1 if y > last else -1)),
                                                                     max(y, last + (1 if y > last else -1)) + 1))
        for yy in ys:
            put(v, x, yy, C(colour(x)))
        last = y


def cables(v, m):
    end = m['station'][0]
    line(v, lambda x: far_line(v.art, x), 3, end if v.art else 52, lambda x: mix('#A07CB4', '#5A3A72', ck.smoothstep((far_line(v.art, x) - 15) / 10)))
    line(v, lambda x: near_line(v.art, x) + 1, 0, end - 2 if v.art else end - 5, lambda x: '#9A6C98')
    line(v, lambda x: near_line(v.art, x), 0, end, lambda x: '#241C46')


# ---- the gondola

CREAM = ['#FFF8E6', '#F2DCC8', '#BE9CB0']
RED = ['#FF7A5C', '#E23C44', '#B02444', '#741C44']
FRAME = '#221A40'
PANE = ['#FFF3C0', '#FFDF8C', '#FFC464', '#F0A04C']

# A passenger: hair, skin, coat.
FOLK = [('#2A1A2C', '#B87850', '#2E8C94'), ('#5C3426', '#C98A66', '#C23A5E'), ('#1E1628', '#8A5640', '#7A4CB0')]

# Each version's gondola, row by row: how far each row is inset from the widest, and what it is:
# t roof, T roof's shade, f frame, g glass, s the cream sill, r the red belly, d its underside.
# posts: the columns of the window's posts; folk: (column, head's row, whose).
CAR_FACE = dict(w=25, rows=[(8, 't'), (4, 't'), (2, 'T'), (1, 'f'), (1, 'g'), (0, 'g'), (0, 'g'), (0, 'g'), (0, 'g'),
                            (0, 'g'), (0, 's'), (0, 'r'), (1, 'r'), (2, 'r'), (5, 'd')],
                posts=(6, 18), folk=[(2, 6, 0), (9, 5, 1), (14, 6, 2)], head=2, body=3,
                shine=[(22, 5), (21, 6), (20, 7), (16, 4), (15, 5), (5, 4), (4, 5)])
CAR_ART = dict(w=31, rows=[(11, 't'), (6, 't'), (3, 't'), (2, 'T'), (1, 'f'), (1, 'g'), (0, 'g'), (0, 'g'), (0, 'g'),
                           (0, 'g'), (0, 'g'), (0, 'g'), (0, 'g'), (0, 's'), (0, 'r'), (0, 'r'), (1, 'r'), (2, 'r'),
                           (4, 'd'), (8, 'd')],
               posts=(7, 23), folk=[(3, 8, 0), (10, 7, 1), (17, 8, 2)], head=3, body=4,
               shine=[(28, 6), (27, 7), (26, 8), (25, 9), (24, 10), (21, 5), (20, 6), (19, 7), (6, 5), (5, 6), (4, 7)])


def gondola(art, arm):
    """The gondola as {(x, y): colour}, (0, 0) the cable's row at its middle column."""
    g = CAR_ART if art else CAR_FACE
    w, half = g['w'], g['w'] // 2
    f = {}
    for j, (inset, kind) in enumerate(g['rows']):
        for i in range(inset, w - inset):
            u = i / (w - 1)
            edge = i in (inset, w - 1 - inset)
            if kind == 't':
                c = CREAM[0] if u > 0.3 else CREAM[1]
            elif kind == 'T':
                c = CREAM[2] if u < 0.25 else CREAM[1]
            elif kind == 'f' or (kind == 'g' and (edge or i in g['posts'])):
                c = FRAME
            elif kind == 'g':
                first = next(n for n, r in enumerate(g['rows']) if r[1] == 'g')
                last = max(n for n, r in enumerate(g['rows']) if r[1] == 'g')
                c = PANE[0] if j == first else PANE[1] if j < (first + last) / 2 else PANE[2]
            elif kind == 's':
                c = CREAM[0] if u > 0.12 else CREAM[1]
            elif kind == 'r':
                c = RED[2] if u < 0.12 else RED[0] if u > 0.86 else RED[1]
                if g['rows'][j + 1][1] == 'd':
                    c = RED[2]
            else:
                c = RED[3]
            f[(i, j)] = c
    # the glass: a pale slant of sky across the panes
    for (x, y) in g['shine']:
        f[(x, y)] = f[(x + 1, y)] = '#FFFBEA'
    sill = next(n for n, r in enumerate(g['rows']) if r[1] == 's')
    for (x, y, who) in g['folk']:
        hair, skin, coat = FOLK[who]
        hw, bw = g['head'], g['body']
        for i in range(hw):
            f[(x + (bw - hw) // 2 + i, y)] = hair
            f[(x + (bw - hw) // 2 + i, y + 1)] = skin
            if art:
                f[(x + (bw - hw) // 2 + i, y + 2)] = skin if i else hair
        for yy in range(y + (3 if art else 2), sill):
            for i in range(bw):
                f[(x + i, yy)] = coat if i else mix(coat, FRAME, 0.35)
    # the arm and the carriage that runs on the cable
    out = {(x - half, y + arm): c for (x, y), c in f.items()}
    for y in range(1, arm + 1):
        out[(0, y)] = '#8C7CA8'
        out[(-1, y)] = out[(1, y)] = FRAME
    for x in range(-4 - art, 5 + art):
        out[(x, 0)] = FRAME
        out[(x, -1)] = '#6A5A8C' if abs(x) % 2 == 0 else FRAME
    return out


def climb(k, n):
    """How many columns the gondola has climbed in frame k: one at a time, each held two
    frames or more, longer at the ends; up, a wait, and back."""
    holds = [3] + [2] * (n - 2) + [3]
    up, at = [], 5
    for h in holds:
        up.append(at)
        at += h
    back = [k0 + 22 for k0 in up]
    return sum(k >= a for a in up) - sum(k >= a for a in back)


# The tiny gondola on the far line: its middle column by frame, summit to lower hill.
def far_car_x(k, x0):
    """Two frames a column while it leaves the summit, then one, and
    quicker where the near gondola hides it. None while it is in a station."""
    t = k - 3
    if t < 0:
        return None
    for frames, rate in ((8, 0.5), (17, 1.0), (13, 2.0), (99, 1.0)):
        if t < frames:
            return int(x0 - t * rate)
        x0 -= frames * rate
        t -= frames
    return None


# ---- the water, the glitter, the boats

WATER = [(HORIZON, '#EE9C7A'), (48, '#C87084'), (51, '#864E88'), (55, '#4E3C7C'), (63, '#2C2A60')]


def water_base(x, y, sun=40):
    c = ck.stops_colour(WATER, y)
    d = abs(x - sun)
    return mix(c, '#FFB878', 0.35 * max(0.0, 1 - d / 12.0) * max(0.0, 1 - (y - HORIZON) / 12.0))


def water(v):
    """Still water: the sky's colours, with a few long quiet strokes."""
    for y in range(HORIZON, 64):
        for x in range(64):
            c = water_base(x, y)
            if y % 2 == 1 and noise((x + y * 5) // 7, y, 31) > 0.62:
                c = mix(c, '#2A2358', 0.22)
            elif y % 2 == 0 and noise((x + y * 3) // 6, y, 32) > 0.7:
                c = mix(c, '#FFB090', 0.2)
            put(v, x, y, C(c))


def glitter(k, sun):
    """The sun on the water: a stroke on each row, narrow far off and broken nearer, each
    drifting a pixel aside and back once a loop in steps held a quarter of it."""
    f = {}
    for y in range(HORIZON, 58):
        d = y - HORIZON
        a = 0.95 - 0.06 * d
        sway = [0, 1, 0, -1][((k + 5 * d) // 12) % 4]
        spans = [(-2, 2)] if d < 2 else [(-3, -1), (1, 3)] if d % 3 == 2 else [(-1, 2)] if d % 3 == 0 else [(-3, 1)]
        for a0, a1 in spans:
            for x in range(a0, a1 + 1):
                p = (sun + x + sway, y)
                f[p] = mix(water_base(*p), '#FFEDB0', a)
    return f


BOATS = [(4, 50, 'sail'), (30, 55, 'launch'), (47, 52, 'sail')]


def boats(v):
    for (x, y, kind) in BOATS:
        if kind == 'sail':
            for j, w in enumerate((1, 1, 2, 3)):
                for i in range(w):
                    put(v, x + 1 + i, y - 5 + j, C('#FFE6D2' if i or j < 2 else '#D8B0C0'))
            put(v, x, y - 1, C('#FFC468'))
        else:
            put(v, x + 1, y - 2, C('#FFF0C0'))
            for i in (1, 2):
                put(v, x + i, y - 1, C('#E4D0DC'))
        for i in range(-1, 5):
            put(v, x + i, y, C('#FFF2E4' if -1 < i else '#D8B0C0'))
        for i in range(0, 4):
            put(v, x + i, y + 1, C(mix(water_base(x + i, y + 1), '#1C1844', 0.55)))


# ---- the beach and the city

def beach(x):
    """The row where the sand meets the water: a long crescent round the bay."""
    return 57.4 - 4.2 * ((x - 27) / 27.0) ** 2 if x < 27 else 57.4 - 5.2 * ((x - 27) / 30.0) ** 2


BLOCKS = [(0, 5, 0), (9, 6, 1), (18, 4, 0), (25, 7, 1), (35, 5, 0), (43, 6, 1), (49, 5, 0), (57, 7, 1)]
TREES = [7, 16, 23, 33, 41, 55]


def shore(v):
    """The sand, the avenue, and behind it (nearest us) low buildings and trees. Returns the
    lamps and windows: [(x, y, colour)]."""
    lights = []
    for x in range(64):
        b = int(round(beach(x)))
        for y in range(b, 64):
            d = y - b
            if d == 0:
                c = '#FFD6AC'
            elif d == 1:
                c = '#D89A8C'
            elif d == 2:
                c = '#4A3A66'
            else:
                c = '#22203E'
            put(v, x, y, C(c))
    # the blocks: (first column, columns, rows below the avenue its roof stands), trees between
    for (x0, w, drop) in BLOCKS:
        top = int(round(beach(x0 + w // 2))) + 3 + drop
        for x in range(x0, min(64, x0 + w)):
            for y in range(top, 64):
                put(v, x, y, C('#B07C94' if y == top else '#6A5288' if x == x0 + w - 1 else '#41376C'))
        for y in range(top + 2, 64, 2):
            for x in range(x0 + 1, x0 + w - 1, 2):
                if noise(x, y, 72) > 0.3:
                    lights.append((x, y, '#FFC468'))
    for cx in TREES:
        top = int(round(beach(cx))) + 3
        for dx, dy in ((0, 0), (-1, 1), (0, 1), (1, 1), (-1, 2), (0, 2), (1, 2)):
            put(v, cx + dx, top + dy, C('#5C8A5C' if dy == 0 or (dx, dy) == (1, 1) else '#2C5450'))
    for x in range(2, 64, 5):
        lights.append((x, int(round(beach(x))) + 2, '#FFF0B8'))
    return lights


# ---- one bird, on the art version

BIRD = {'up': ['g...g', '.gBg.'], 'flat': ['gg.gg', '..B..']}


def paint(v):
    m = ART if v.art else FACE
    sky(v, m)
    water(v)
    hills(v)
    rock(v, m)
    roof = station(v, m)
    cables(v, m)
    station(v, m)
    boats(v)
    lights = shore(v)

    def under(x, y):
        p = v.base.get(x, y) or v.back.get(x, y)
        return p[1] if p else '#000000'

    glow = []
    lamps = [l for l in lights if l[2] == '#FFF0B8']
    for k in range(FRAMES):
        f = {}
        for (x, y, c) in lights:
            if (x, y, c) in lamps:
                on = 6 + 1.6 * lamps.index((x, y, c))
            else:
                on = 8 + 16 * noise(x, y, 73)
            off = 38 + 3 * noise(x, y, 74)
            f[(x, y)] = mix(under(x, y), c, round(8 * (0.25 + 0.75 * ramped(k, on, on + 3, off, off + 5))) / 8)
        glow.append(f)
    v.anim('city lights', glow, role='light', lit=False)

    shine = []
    for k in range(FRAMES):
        f = {}
        for (x, y), c in glitter(k, m['sun']).items():
            if under(x, y) in ('#FFF2E4', '#FFE6D2') or y >= beach(x) - 0.5:
                continue
            f[(x, y)] = c
        shine.append(f)
    v.anim('glitter', shine, role='light', lit=False)

    car = gondola(v.art, m['arm'])
    cars = []
    # what the tiny gondola passes behind: the stations and, past the bay's middle, the near cable
    ahead = roof | LOWER_STATION | {(x, int(round(near_line(v.art, x))) + j) for x in range(45) for j in (0, 1)}
    for k in range(FRAMES):
        f = {}
        xc = m['car'] + climb(k, m['climb'])
        x = far_car_x(k, m['station'][0] + (0 if v.art else 1))
        if x is not None and x > 2:
            y = int(round(far_line(v.art, x)))
            for j, c in enumerate(('#5A3A70', '#FFF0D8', '#FFD27A', '#D8404C')):
                for i in ((0,) if j == 0 else (-1, 0, 1)):
                    p = (x + i, y + j)
                    if p not in ahead and abs(p[0] - xc) > 6:        # not in the gaps beside the arm
                        f[p] = c
        yc = int(round(near_line(v.art, xc)))
        for (dx, dy), c in car.items():
            f[(xc + dx, yc + dy)] = c
        if v.art:
            bx = 24 + [0, 1, 2, 3, 4, 3, 2, 1][k // 6]
            for j, row in enumerate(BIRD['up' if k // 6 in (2, 3) else 'flat']):
                for i, ch in enumerate(row):
                    if ch != '.':
                        f[(bx + i, 9 + j)] = '#C8BCE0' if ch == 'g' else '#F4ECFF'
        cars.append({p: c for p, c in f.items() if 0 <= p[0] < 64 and 0 <= p[1] < 64})
    v.anim('gondolas', cars, lit=False)


if __name__ == '__main__':
    _, problems, code = ck.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    if problems or code:
        sys.exit(1)
