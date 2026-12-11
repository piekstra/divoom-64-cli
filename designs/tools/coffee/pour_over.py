"""pour-over: a quiet Sunday pour-over in low winter sun. A copper gooseneck
kettle leans in from the right and pours a thin thread of water in a slow
circle over the paper cone of a white ribbed dripper; the grounds bloom into a
pale dome with a few popping bubbles, and amber drops fall one by one into the
round glass server below. Sunlight from a window at the left crosses the
slate-blue wall and goes through the coffee, which glows ruby, and throws an
amber pool on the white stone beyond it; the glow swells as each drop lands.
Then the pour stops, the bloom sinks, and a last drop or two falls. The art
version has a tall window on a snowy morning where the clock was, snow
falling past the panes."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coffee_kit as ck  # noqa: E402
from coffee_kit import M, C, mix  # noqa: E402

SLUG = 'pour-over'
N = 20
META = {"title": "Pour-Over", "category": "everyday",
        "description": "A copper kettle pours a slow circle over the coffee, and the sun glows ruby through the "
                       "glass below. #coffee #pourover #pixelart"}

# The wall behind it all: slate blue, dark at the top where the clock is.
WALL = ('#121925', '#2B3848')
BG = {"gradient": list(WALL)}

ck.register_ramps({
    'stone':  ['#23262F', '#343844', '#4A4D59', '#646570', '#827F86', '#A29B9C', '#C0B6AE', '#DACDBE', '#EFE2CE',
               '#FFF5E2'],
    'copper': ['#1C0B08', '#36150D', '#562213', '#7A341A', '#A04A24', '#C46632', '#E28A4C', '#F8B478', '#FFDCB0',
               '#FFF4DE'],
    'glaze':  ['#16242C', '#1F343E', '#2C4854', '#3C606C', '#517C86', '#74A0A4', '#A8C8C4', '#DCEAE0'],
    'paper':  ['#4E525E', '#6A6E78', '#888A90', '#A6A6A8', '#C4C2C0', '#E0DDD8', '#F4F2EE', '#FFFFFF'],
    'ruby':   ['#1A0605', '#2A0907', '#400E09', '#5C160B', '#80220F', '#A83614', '#D2561A', '#F08228', '#FFB04C',
               '#FFD88E', '#FFF0C8'],
})

# ---- where things stand

CX = 27                       # the dripper's and the server's centre column
COUNTER_Y = 56                # the stone's back edge, against the wall
EDGE_Y = 63                   # its front edge
CONE_CY, CONE_RX, CONE_RY = 35.4, 11.0, 3.0   # the dripper's mouth, an ellipse
CONE_FOOT = 44
SERVER = {46: 6, 47: 7, 48: 9, 49: 10, 50: 11, 51: 11, 52: 12, 53: 12, 54: 12, 55: 12, 56: 12, 57: 12, 58: 12,
          59: 11, 60: 10, 61: 8}      # its half-width, row by row
SURFACE = 51                  # the coffee's surface
FOOT = 61                     # the glass's thick foot
FOCUS = (CX + 5.5, 58.0)      # where the round glass gathers the sun

# ---- the loop: pour, bloom, drops

START = 8                     # the loop opens here, mid-pour: the moment a still of it shows

POUR = range(1, 13)           # the frames the water falls in
DROPS = (2, 5, 7, 9, 11, 13, 16)   # the frame each drop lets go of the dripper


def swirl(k):
    """The pour's one slow circle: how far right (-1..1) and how far front (-1..1) the water lands in frame k."""
    u = 2 * math.pi * (k - 1) / 12
    return math.cos(u), math.sin(u)


def kettle_shift(k):
    """How far the kettle stands from its middle in frame k: (dx, dy)."""
    if k in POUR:
        c, s = swirl(k)
        return int(round(3 * c)), 0
    return {13: (4, 0), 14: (5, -1), 15: (5, -1), 16: (5, -1), 17: (5, -1), 18: (5, -1), 19: (4, 0), 0: (3, 0)}[k]


def bloom(k):
    """The bloom's height in frame k, 0..1."""
    if k <= 1:
        return 0.0
    if k <= 8:
        return ((k - 1) / 7) ** 0.7
    if k <= 13:
        return 1.0
    return max(0.0, 1 - (k - 13) / 6) ** 1.1


def pulse(k):
    """How far the light in the coffee swells in frame k as the drops' ripples cross it, 0..1."""
    p = 0.0
    for s in DROPS:
        age = (k - s - 3) % N
        p = max(p, {0: 1.0, 1: 0.7, 2: 0.3}.get(age, 0.0))
    return p


# ---- the light

def sun_on_wall(x, y):
    """The window's sun on the wall behind, 0..1: two panes of light slanting down from the left,
    dimmer the farther they reach, with the window bars' shadows between them."""
    t = y - 0.5 * x
    if y >= COUNTER_Y or t < 28 or t >= 51 or x > 50 or 38.5 <= t < 40.5 or 22 <= x < 24:
        return 0.0
    a = 0.74 - 0.009 * x
    if t < 29 or t >= 50:
        a *= 0.5
    return round(a * 16) / 16


def ruby_glow(x, y, k):
    """The sun gathered in the coffee, swelling a little as each drop lands (added as ramp steps)."""
    if y < SURFACE or k is None:
        return 0.0
    d = math.hypot(x - FOCUS[0], (y - FOCUS[1]) * 1.2)
    return max(0.0, 1 - d / 8) * (0.3 + 1.2 * pulse((k + START) % N))


# ---- the still picture

SUNLIT = '#C08E5C'            # the slate wall in full sun


def wall_colour(x, y):
    """The wall at (x, y) as it shows behind things: its own slate, and the sun on it."""
    g = ck.hexc([a + (b - a) * y / 63 for a, b in zip(ck.rgb(WALL[0]), ck.rgb(WALL[1]))])
    return mix(g, SUNLIT, sun_on_wall(x, y))


def wall_light(v):
    for y in range(26, COUNTER_Y):
        for x in range(64):
            if v.free(x, y) and sun_on_wall(x, y) > 0:
                v.base.put(x, y, C(wall_colour(x, y)))


def worktop(v):
    """White stone: in shade at the right, the window's sun across it; a thin dark front edge."""
    pl = v.base
    for y in range(COUNTER_Y, 64):
        for x in range(64):
            d = y - COUNTER_Y
            if y >= EDGE_Y:
                st = 3.0
            elif y == COUNTER_Y:
                st = 4.0
            else:
                u = x - d * 1.4
                st = 7.4 if u < 31 or 34 < u < 50 else 5.6
            pl.put(x, y, M('stone', st, 0.7))
    # the server's shadow, falling right and forward, and the cup's
    for (y, x0, x1) in ((57, CX, 54), (58, CX, 58), (59, CX, 60), (60, CX, 60), (61, CX - 5, 58), (62, CX - 2, 52)):
        for x in range(x0, x1 + 1):
            pl.put(x, y, M('stone', 3.4 if x < x1 - 1 else 4.4, 0.4))


def server(v):
    """The round glass server: the wall through its empty shoulder, the coffee lit below."""
    pl = v.base
    for y, h in SERVER.items():
        x0, x1 = CX - h, CX + h
        up = SERVER.get(y - 1, h)           # the outline steps out under the row above
        for x in range(x0, x1 + 1):
            n = (x - CX) / h
            if y == FOOT:
                d = abs(x - FOCUS[0])
                pl.put(x, y, M('ruby', 7.8 - d * 0.5, 0.8) if d < 5 else M('glass', 5.6 if x < CX else 4.0, 0.6))
            elif x <= x0 + max(0, h - up - 1):
                pl.put(x, y, M('glass', 7.4, 0.8))
            elif x >= x1 - max(0, h - up - 1):
                pl.put(x, y, M('glass', 5.4, 0.5))
            elif y < SURFACE:
                back = wall_colour(x, y)
                pl.put(x, y, C(mix(back, '#D8E4E4', 0.16) if n < -0.35 else mix(back, '#26303C', 0.12)))
            else:
                pl.put(x, y, M('ruby', coffee_step(x, y, h), 1.0))
    for x in range(CX - 8, CX + 9):              # the far edge of the coffee's surface
        pl.put(x, SURFACE - 1, M('ruby', 4.4 if x < CX + 3 else 3.4, 0.2))
    # the window in the glass: a bright bar down the left, broken once, and a glint at the right shoulder
    for y in (53, 54, 55, 57):
        pl.put(CX - SERVER[y] + 2, y, M('glass', 8.0, 0.9))
    for (x, y) in ((CX - 7, 48), (CX - 8, 49), (CX - 9, 50)):
        pl.put(x, y, M('glass', 8.0, 0.9))
    pl.put(CX + 8, 50, M('glass', 6.4, 0.6))
    # its handle
    for (dx, y, st) in ((11, 48, 5.6), (12, 47, 6.4), (13, 47, 7.2), (14, 47, 7.0), (15, 48, 6.2), (16, 49, 5.6),
                        (16, 50, 5.4), (16, 51, 5.2), (16, 52, 5.0), (16, 53, 4.8), (15, 54, 4.6), (14, 55, 4.4),
                        (13, 56, 4.2)):
        pl.put(CX + dx, y, M('glass', st, 0.6))


def coffee_step(x, y, h):
    """How lit the coffee is at (x, y): a dark heart, a shaft of sun crossing it from the upper left,
    and the glow where the round glass gathers it at the lower right."""
    n = (x - CX) / h
    st = 1.2 + 2.6 * max(0.0, abs(n) - 0.6) / 0.4
    ax, ay = CX - 11, SURFACE + 1
    bx, by = FOCUS
    L = math.hypot(bx - ax, by - ay)
    t = ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / L
    perp = abs((x - ax) * (by - ay) - (y - ay) * (bx - ax)) / L
    if t > 0:
        st = max(st, 4.0 if perp < 1.0 else 3.0 if perp < 2.1 else 2.0 if perp < 3.0 else 0.0)
    d = math.hypot(x - bx, (y - by) * 1.25)
    st += 5.0 * max(0.0, 1 - d / 8.5)
    if y == SURFACE:
        st = 3.4 if -0.6 < n < 0.7 else 4.4
    elif y == SURFACE + 1:
        st = max(st, 5.2 if n < -0.3 else 4.2)
    return st


def mouth_y(x, sign):
    e = 1 - ((x - CX) / (CONE_RX + 0.3)) ** 2
    return CONE_CY + sign * CONE_RY * math.sqrt(max(0.0, e))


def rim(x, sign):
    """The mouth's far (sign -1) or near (1) edge at column x, as a row."""
    return int(math.floor(mouth_y(x, sign) + 0.5))


def cone_half(y):
    t = max(0.0, (y - CONE_CY) / (CONE_FOOT - CONE_CY))
    return CONE_RX + (4.0 - CONE_RX) * t


def dripper(v):
    """A white ribbed cone on its flange, the paper filter's edge standing above its rim."""
    pl = v.base
    ribs = ((-0.62, 7.0), (-0.2, 8.0), (0.2, 6.8), (0.62, 5.4), (9, 4.0))
    for y in range(int(CONE_CY), CONE_FOOT):
        h = int(round(cone_half(y)))
        for x in range(CX - h, CX + h + 1):
            if y < mouth_y(x, 1):
                continue
            n = (x - CX) / (h + 0.5)
            i = [n < edge for (edge, _) in ribs].index(True)
            groove = i < 4 and (x + 1 - CX) / (h + 0.5) >= ribs[i][0]
            pl.put(x, y, M('ceramic', ribs[i][1] - (2.2 if groove else 0.0), 0.7))
    # inside: the paper, its left in its own shade, the sun on its right
    for x in range(CX - 10, CX + 11):
        n = (x - CX) / 11
        yb = rim(x, -1)
        for y in range(yb, rim(x, 1)):
            pl.put(x, y, M('paper', (6.2 if n < 0.3 else 6.8) if y == yb else 3.4 if n < -0.2 else 4.4 if n < 0.4
                           else 5.4, 0.5))
    for (x, y) in bed():
        pl.put(x, y, M('coffee', 3.0, 0.4))
    # the paper's near edge, and the dripper's rim under it
    for x in range(CX - 11, CX + 12):
        n = (x - CX) / 11
        y = rim(x, 1)
        pl.put(x, y, M('paper', 7.0 if n < 0.2 else 6.0 if n < 0.7 else 5.0, 0.8))
        pl.put(x, y + 1, M('ceramic', 8.8 if n < 0.0 else 7.6 if n < 0.5 else 6.0, 0.8))
    for (dx, y, st) in ((-11, 35, 6.0), (11, 35, 5.0), (11, 34, 6.0), (10, 33, 6.0)):     # its folded seam
        pl.put(CX + dx, y, M('paper', st, 0.6))
    # the flange that sits on the server
    for x in range(CX - 8, CX + 9):
        n = (x - CX) / 8
        pl.put(x, CONE_FOOT, M('ceramic', 8.6 if n < 0.1 else 6.8, 0.8))
        if abs(x - CX) < 8:
            pl.put(x, CONE_FOOT + 1, M('ceramic', 5.0 if n < 0.1 else 3.6, 0.6))
    # its little handle
    for (dx, y, st) in ((-12, 38, 8.0), (-13, 38, 8.4), (-14, 39, 8.0), (-14, 40, 7.4), (-13, 41, 6.6),
                        (-12, 41, 5.6), (-11, 41, 5.0), (-10, 41, 5.0), (-9, 41, 4.6)):
        if (CX + dx, y) not in pl.px or pl.get(CX + dx, y)[1] not in ('ceramic', 'paper'):
            pl.put(CX + dx, y, M('ceramic', st, 0.8))


def bed():
    """The pixels of the coffee bed inside the paper."""
    out = set()
    for x in range(CX - 9, CX + 10):
        e = 1 - ((x - CX) / 9.6) ** 2
        for y in range(int(CONE_CY) - 2, int(CONE_CY) + 4):
            if abs(y - (CONE_CY + 0.6)) <= 2.0 * math.sqrt(max(0.0, e)) + 0.1 and y < rim(x, 1):
                out.add((x, y))
    return out


def cup(v, x0, base):
    """One cup, waiting: a handmade beaker in a sea-blue glaze, its foot bare clay.
    A capital is a step of the glaze (A 0, B 1 ...), a small letter one of the clay's."""
    pl = v.base
    rows = ['.GHHHGGF..',
            'GCCCCCCF..',
            'FFGGFEED..',
            'FEGFFEDDG.',
            'FEGFEEDD.F',
            'FEGFEEDD.F',
            'FEEFEDDDF.',
            '.dddccb...']
    clay = {'d': 4.6, 'c': 3.6, 'b': 2.4}
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            if c == '.':
                continue
            y = base - len(rows) + 1 + j
            pl.put(x0 + i, y, M('pastry', clay[c], 0.4) if c in clay else M('glaze', ord(c) - ord('A'), 0.5))


def plant(v):
    """A pothos trailing in from the top left corner."""
    pl = v.base
    leaves = [(1, 2, 0), (5, 1, 1), (9, 3, 0), (3, 5, 1), (7, 7, 1), (0, 8, 0), (4, 10, 0), (8, 11, 1), (2, 14, 1),
              (6, 15, 0), (1, 19, 0), (4, 21, 1)]
    for vx, n in ((2, 24), (6, 18), (9, 12)):
        for j in range(n):
            x = vx + round(0.8 * math.sin(j * 0.45 + vx))
            pl.put(x, j, M('leaf', 2.4, 0.4))
    for (x, y, flip) in leaves:
        shape = ((0, 0, 6.2), (1, 0, 5.4), (2, 0, 4.4), (0, 1, 5.4), (1, 1, 4.6), (2, 1, 3.6), (1, 2, 3.8))
        for (dx, dy, st) in shape:
            xx = x + (2 - dx if flip else dx)
            if v.free(xx, y + dy) and xx <= 11:
                pl.put(xx, y + dy, M('leaf', st - (0.6 if flip else 0), 0.7))


# ---- the kettle, the pour, the drops: the moving layer

NECK = [(29.6, 28.2), (30.9, 26.9), (33.4, 26.3), (36.8, 26.7), (40.0, 28.4), (42.6, 31.6), (44.8, 35.6),
        (47.4, 38.8), (50.6, 40.6), (56.0, 41.6)]
KETTLE = (61.5, 37.0)
TILT = math.radians(15)
COPPER = ck.RAMPS['copper']


def spline(pts, steps=14):
    """Points along a smooth curve through pts (Catmull-Rom)."""
    out = []
    p = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(1, len(p) - 2):
        for s in range(steps):
            t = s / steps
            q = []
            for a in (0, 1):
                p0, p1, p2, p3 = p[i - 1][a], p[i][a], p[i + 1][a], p[i + 2][a]
                q.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t +
                                (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
            out.append(tuple(q))
    out.append(p[-2])
    return out


def kettle_picture(handle=False):
    """The kettle in its middle place: {(x, y): colour}, past the panel's right edge too;
    handle: with the bail over its lid (the art version, where there is room)."""
    d = {}
    ca, sa = math.cos(TILT), math.sin(TILT)
    if handle:
        for y in range(8, 40):
            for x in range(44, 76):
                dx, dy = x - KETTLE[0], y - KETTLE[1]
                u, w = dx * ca - dy * sa, dx * sa + dy * ca
                r, a = math.hypot(u, w + 7.5), math.degrees(math.atan2(u, -(w + 7.5)))
                if abs(a) < 38 and abs(r - 8.9) <= 1.5:
                    d[(x, y)] = '#A8703E' if r > 9.7 else '#6A4424' if r > 8.4 else '#3A2215'
                elif abs(a) < 96 and abs(r - 8.4) <= 0.75:
                    d[(x, y)] = COPPER[5] if a < -50 else COPPER[3]
    # the neck: a tube, a bright line along its upper left, dark along its underside
    curve = spline(NECK)
    neck = set()
    for i, (px, py) in enumerate(curve):
        r = 0.75 + 0.75 * i / len(curve)
        for y in range(int(py - 3), int(py + 4)):
            for x in range(int(px - 3), int(px + 4)):
                if math.hypot(x - px, y - py) <= r:
                    neck.add((x, y))
    for (x, y) in neck:
        lit = (x - 1, y) not in neck or ((x, y - 1) not in neck and x < 42)
        dark = (x + 1, y) not in neck or (x, y + 1) not in neck
        d[(x, y)] = COPPER[7 if lit else 3 if dark else 5]
    for y in range(8, 60):
        for x in range(44, 76):
            dx, dy = x - KETTLE[0], y - KETTLE[1]
            u, w = dx * ca - dy * sa, dx * sa + dy * ca
            half = 7.6 + (w + 8) / 18 * 3.6
            if -8.5 <= w <= 10.5 and abs(u) <= half:
                n = u + half
                st = (4 if n < 1.2 else 5 if n < 3 else 8 if n < 4.4 else 6 if n < 7 else 5 if n < 9.5
                      else 4 if n < 13 else 3)
                if w > 9.0:
                    st = 1
                elif w > 7.9:
                    st = max(2, st - 2)
                elif w < -7.4:
                    st = min(8, st + 1)
                c = COPPER[st]
            elif -9.5 <= w < -8.5 and abs(u) <= 6.4:
                c = COPPER[2]
            elif -12 <= w < -9.5 and abs(u) <= 6.2 * math.sqrt(max(0.0, 1 - ((w + 9.5) / 3.0) ** 2)):
                st = 7 if -4.5 < u < -3 else 6 if u < 0 else 5 if u < 3 else 3
                c = COPPER[st]
            elif -15 <= w < -12 and abs(u) <= 1.8:
                c = '#A8703E' if u < -0.6 else '#6A4424' if u < 0.8 else '#3A2215'
            else:
                continue
            d[(x, y)] = c
    return d


BLOOM = ['#D8A468', '#B47E48', '#8C5A30', '#643C20']
WATER = ('#F4FCFF', '#BFE2F2')
BED = bed()


def moving_frames(v):
    kettle = kettle_picture(handle=v.art)
    # bubbles in the bloom: (x, y, the frame each swells in)
    bubbles = [(CX - 5, 34, 4), (CX + 4, 34, 6), (CX - 1, 35, 8), (CX + 6, 35, 10), (CX - 6, 35, 11),
               (CX + 1, 34, 13)]
    out = []
    for k in [(f + START) % N for f in range(N)]:
        d = {}
        # the bloom
        b = bloom(k)
        for (x, y) in BED:
            d[(x, y)] = '#2A150B' if (x + y) % 5 else '#38200F'
        if b > 0:
            hw = 4 + 5 * b
            for x in range(CX - 9, CX + 10):
                n = (x - CX + 1.5) / hw
                e = 1 - ((x - CX) / hw) ** 2
                if e <= 0:
                    continue
                top = CONE_CY + 1.4 - 4.2 * b * math.sqrt(e)
                for y in range(30, int(CONE_CY) + 4):
                    if y >= top and y < rim(x, 1):
                        deep = y - top + 2.2 * n
                        c = BLOOM[0] if deep < 0.4 else BLOOM[1] if deep < 2 else BLOOM[2] if deep < 4 else BLOOM[3]
                        d[(x, y)] = c
            for (bx, by, s) in bubbles:
                age = k - s
                if age == 0:
                    d[(bx, by)] = BLOOM[0]
                elif age == 1:
                    d[(bx, by)], d[(bx + 1, by)] = '#FFE4BC', '#E0B078'
                    d[(bx, by + 1)] = d[(bx + 1, by + 1)] = BLOOM[3]
                elif age == 2:
                    d[(bx, by)] = d[(bx + 1, by)] = '#4A2A14'
        # the water
        kx, ky = kettle_shift(k)
        if k in POUR:
            c, s = swirl(k)
            tx, ty = int(round(NECK[0][0])) + kx - 1, 29
            ly = int(round(CONE_CY - 2.0 * b + s * 0.8))
            for y in range(ty, ly + 1):
                if k == 1 and y > ty + 2:
                    continue
                if k == 12 and y < ty + 2:
                    continue
                d[(tx, y)] = WATER[0] if (y - k) % 3 else WATER[1]
            if k not in (1,):
                d[(tx - 1, ly)] = '#F0DCC0'
                d[(tx + 1, ly)] = '#E0BE94'
        for (x, y), c in kettle.items():
            x, y = x + kx, y + ky
            if 0 <= x < 64 and 0 <= y < 64:
                d[(x, y)] = c
        # the drops
        for s in DROPS:
            age = k - s
            if age == 0:
                d[(CX, 46)] = '#B85418'
            elif age in (1, 2):
                y = 47 if age == 1 else 49
                d[(CX, y)], d[(CX, y + 1)] = '#8A2C10', '#FFB850'
            elif age in (3, 4, 5):
                # the ripple: a ring opening across the surface
                r, c = {3: (1, '#FFD07A'), 4: (4, '#F0943A'), 5: (7, '#C0541E')}[age]
                for sx in (-1, 1):
                    d[(CX + sx * r, SURFACE)] = c
                    for q in range(max(0, r - 2), r):
                        d[(CX + sx * q, SURFACE - 1)] = d[(CX + sx * q, SURFACE + 1)] = c
                if age == 3:
                    d[(CX, SURFACE - 2)], d[(CX, SURFACE)] = '#F0943A', '#FFE4A8'
        out.append(d)
    return out


# ---- the light on the stone

POOL_INK = ['#545058', '#6E5250', '#945440', '#C0662C', '#E8903A', '#FFB854', '#FFE2A0']


def pool_frames():
    """The light the coffee throws on the stone: a long amber tongue from the glass's foot, its edges
    ruby, a brighter band running out along it as each drop's ripple crosses the sun."""
    out = []
    x0, x1 = CX + 8, CX + 33
    for k in [(f + START) % N for f in range(N)]:
        d = {}
        for y in range(57, EDGE_Y):
            for x in range(x0, x1 + 1):
                if y <= FOOT and x <= CX + SERVER[y]:
                    continue
                t = (x - x0) / (x1 - x0)
                mid = 59.9 - 0.3 * t
                half = 3.1 * math.sin(math.pi * (0.22 + 0.74 * t)) ** 0.6
                e = abs(y - mid) / half
                if e > 1:
                    continue
                a = 1.15 * (1 - t ** 1.5) * (1 - 0.6 * e ** 1.5)
                for s in DROPS:
                    age = (k - s - 3) % N
                    if age < 5:
                        a += 0.3 * (1 - age / 6) * max(0.0, 1 - abs((x - x0) - (4 + age * 4.5)) / 3.5) * (1 - 0.6 * e)
                d[(x, y)] = POOL_INK[max(0, min(6, int(a * 6.4)))]
        out.append(d)
    return out


# ---- the art version: a snowy morning in a tall window

WIN = (13, 51, 30)            # the frame's left, right, and the sill's row
PANES = ((15, 25), (27, 37), (39, 49))
SKY = ['#3C5072', '#445A7C', '#4E6686', '#5C728E', '#6E8098', '#828EA0', '#989CA6', '#AEA8A6', '#C2AEA2', '#D0B49C']


def snow_window(v):
    pl = v.base
    x0, x1, ys = WIN
    for y in range(0, ys):
        for x in range(x0, x1 + 1):
            pane = any(a <= x <= b for (a, b) in PANES)
            if not pane:
                lit = x in (x0, 26, 38)
                pl.put(x, y, C('#3E4A5A' if lit else '#2A3442'))
                continue
            c = SKY[min(len(SKY) - 1, int(y / 22 * len(SKY)))]
            # far hills under snow, a nearer drift
            hill = 20.8 + 1.1 * math.sin(x * 0.17 + 2.2) + 0.6 * math.sin(x * 0.45)
            near = 25.5 + 1.2 * math.sin(x * 0.16 + 3.2)
            if y >= near:
                c = '#B4C2D6' if y < near + 1 else '#8EA2C2' if y < near + 3 else '#7489AE'
            elif y >= hill:
                c = '#98A8C2' if y < hill + 1 else '#7A8CAE' if y < hill + 3 else '#647A9E'
            pl.put(x, y, C(c))
    for (fx, base, h, w) in ((17, 29, 21, 8), (35, 28, 8, 5), (47, 29, 17, 9)):
        fir(pl, fx, base, h, w)
    for x in range(x0 - 1, x1 + 2):
        pl.put(x, ys, M('stone', 5.0, 0.6))
        pl.put(x, ys + 1, M('stone', 2.6, 0.4))


def fir(pl, fx, base, h, w):
    """A snowy fir seen through the panes."""
    for i in range(h):
        y = base - h + 1 + i
        tier = i % 4
        half = (w / 2) * (i / h) * (0.7 + 0.12 * tier)
        for x in range(int(round(fx - half)), int(round(fx + half)) + 1):
            if not any(a <= x <= b for (a, b) in PANES):
                continue
            snow = tier == 0 and x <= fx + 1 and i > 0 or i == 0
            pl.put(x, y, C('#C4D0E0' if snow else '#2C4654' if x <= fx else '#203644'))


def snowfall(v, busy):
    """Flakes drifting down past the panes, near ones white and far ones dimmer, kept clear of what
    moves in front of them."""
    rnd = random.Random(11)
    ys = WIN[2]
    flakes = []
    for i in range(15):
        near = i % 3 == 0
        flakes.append((rnd.uniform(15, 50), rnd.uniform(0, 20), 1.0 if near else 0.5, rnd.random(), near))
    out = []
    for k in range(N):
        d = {}
        block = {(x + a, y + b) for f in busy for (x, y) in f[k] for a in (-1, 0, 1) for b in (-1, 0, 1)}
        for (fx, fy, sp, ph, near) in flakes:
            per = N * sp
            y0 = (fy + k * sp) % per
            while y0 < ys:
                x = int(round(fx + 1.1 * math.sin(2 * math.pi * (k / N + ph))))
                y = int(y0)
                y0 += per
                if not any(a <= x <= b for (a, b) in PANES) or (x, y) in block:
                    continue
                if any((x + a, y + b) in d for a in (-1, 0, 1) for b in (-1, 0, 1)):
                    continue
                d[(x, y)] = '#FFFFFF' if near else '#D8E2EE'
        out.append(d)
    return out


STEAM_DAY = ['#F4F0EA', '#D0D4DA', '#A8B2C0', '#8898AC', '#70829A']    # steam before the bright panes


def paint(v):
    wall_light(v)
    worktop(v)
    if v.art:
        snow_window(v)
    plant(v)
    cup(v, 2, 60)
    server(v)
    dripper(v)
    v.lights.append(ruby_glow)
    v.anim('pool', pool_frames(), role='light')
    pour = moving_frames(v)
    v.anim('pour', pour)
    if v.art:
        st = ck.steam(N, CX - 6, 33, 26, strands=((-1, 0.0, 1.0), (3, 0.45, 0.75)), amp=1.9, period=20, gap=20,
                      gap_len=4, palette=STEAM_DAY)
    else:
        st = ck.steam(N, CX - 6, 33, 8, strands=((0, 0.0, 1.0),), period=20, gap=20, gap_len=4, lean=-0.05)
    near = [{(x + a, y + b) for (x, y) in f for a in (-1, 0, 1) for b in (-1, 0, 1)} for f in pour]
    st = [{p: c for p, c in f.items() if p not in near[k]} for k, f in enumerate(st)]
    v.anim('steam', st)
    if v.art:
        v.anim('snow', snowfall(v, (pour, st)))


if __name__ == '__main__':
    ck.build(SLUG, paint, META, n=N, speed_ms=170, background=BG)
