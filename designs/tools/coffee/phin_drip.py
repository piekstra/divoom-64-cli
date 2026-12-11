"""phin-drip: Vietnamese iced coffee at a Saigon street café, on a warm evening
after rain. A steel phin sits on a tall glass: coffee drips from it, drop by
drop, into near-black coffee over a thick layer of condensed milk, and each
drop sends a caramel thread curling down into the cream. A short glass heaped
with ice waits beside it, and a little celadon dish of sunflower seeds. Behind
them, out of focus, the street: paper lanterns and shop lights in discs of
amber, jade and rose on a wet road. A scooter goes by, headlamp first, then
its red tail-light; its light slides over the steel, glows in the coffee and
wakes the ice, and a bead of water runs down the cold glass. The art version
hangs silk lanterns and more lights where the clock was."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coffee_kit as ck  # noqa: E402
from coffee_kit import M, C, mix, rgb, hexc  # noqa: E402

SLUG = 'phin-drip'
N = 20
META = {"title": "Vietnamese Iced Coffee", "category": "everyday",
        "description": "A steel phin drips dark coffee onto condensed milk at a street café as a scooter's "
                       "lights pass. #coffee #vietnam #pixelart"}

ck.register_ramps({
    # bright steel under the evening sky, and the same steel where the lanterns and the shop signs catch it
    'phin':       ['#080C12', '#131B24', '#22303C', '#374956', '#526874', '#758C94', '#9DB2B6', '#C8D8D6',
                   '#EAF4EE', '#FFFFFF'],
    'phin_amber': ['#1C0E0A', '#3C1E10', '#6A3616', '#9C541E', '#CE7A2C', '#F2A446', '#FFCC78', '#FFEBB8'],
    'phin_jade':  ['#06140F', '#0C2A22', '#164838', '#256C54', '#3E9674', '#68BE98', '#A2E0BE'],
    'celadon':    ['#0E201C', '#1A362F', '#2A5046', '#427064', '#629286', '#88B4A4', '#B4D4C2', '#DCEEDC'],
    # the low table's red lacquer
    'lacquer':    ['#16070C', '#260B11', '#3C1118', '#561A20', '#742828', '#963C32', '#BC5A40', '#E08656'],
    'ice':        ['#1C2E3C', '#2C4658', '#426478', '#5E869A', '#82AABA', '#A8CCD6', '#CEE8EC', '#ECFAF8', '#FFFFFF'],
})

AMBER, ROSE, JADE = '#FFAC44', '#FF5A74', '#34D8A0'

CX = 23                      # the glass and the phin's middle
RIM, BASE = 39, 62           # the glass: its rim, its last row
SURFACE = 45                 # the coffee's surface
CREAM = 54                   # about where the caramel turns to cream
FLOOR = 60                   # the last row of milk
TABLE_Y = 55                 # the table's far edge
KERB = 46                    # where the shops across the street meet the road
ROAD_LINE = 47               # where the scooter's wheels run

ICE_CX, ICE_RIM, ICE_BASE = 52, 49, 62


def wave(k, cycles=1, phase=0.0):
    """-1..1, `cycles` times a loop."""
    return math.sin(2 * math.pi * (cycles * k / N + phase))


def add(c, light, a):
    """A colour with `a` of a light's colour added."""
    r0, r1 = rgb(c), rgb(light)
    return hexc([r0[i] + r1[i] * a for i in range(3)])


# ---- the street, out of focus

SKY = ((0, '#04181A'), (12, '#082426'), (24, '#103234'), (28, '#1E3E40'), (33, '#4A4448'), (40, '#8A5046'))
ROAD = ((KERB, '#2A2028'), (TABLE_Y, '#12141A'))

# The shops across the street: x0, x1, the row the roof starts at, the colour of the front,
# and the lit shop below (its first and last column, its light).
SHOPS = ((-4, 9, 25, '#16282C', 0, 7, '#2E9A78'), (10, 36, 28, '#1C282C', 21, 29, '#F09A3C'),
         (37, 49, 31, '#26282E', 39, 47, '#F08A34'), (50, 68, 26, '#16282C', 51, 63, '#D8603C'))
SHOP_TOP = 37

# Lights out of focus, two strings of them running away down the street: x, y, radius, colour, strength.
BOKEH = ((60.5, 27.5, 3.7, AMBER, 1.0), (53.5, 31.5, 2.8, ROSE, 0.75), (48, 34, 2.1, AMBER, 0.9),
         (44, 36, 2.1, JADE, 0.8), (40.5, 37.5, 1.5, AMBER, 1.0),
         (62, 37, 3.0, JADE, 0.65), (56, 39, 2.1, AMBER, 0.95),
         (3.5, 25.5, 3.7, ROSE, 0.72), (9.5, 30.5, 2.8, AMBER, 1.0), (2, 33, 3.0, JADE, 0.75), (7, 36, 2.1, ROSE, 0.9),
         (2.5, 39.5, 1.5, AMBER, 1.0))
ART_BOKEH = ((13.5, 19.5, 1.5, JADE, 0.85), (18, 22, 2.1, AMBER, 0.9), (34.5, 23.5, 1.5, AMBER, 1.0),
             (39, 23, 2.1, ROSE, 0.8), (43.5, 21.5, 1.5, JADE, 0.85))

LANTERN = {
    'amber': ('#7A2E10', '#C05A18', '#EE9230', '#FFC25C', '#FFEBB0'),
    'rose': ('#5A122C', '#9C2442', '#D84A5E', '#F88A80', '#FFD0B4'),
    'jade': ('#0C4038', '#18705A', '#38A480', '#7ED4A0', '#D4F6C8'),
}
# Silk lanterns hung on cords: x, y (its middle), half-width, half-height, colour
FACE_LANTERNS = ((4, 10, 4.5, 4.0, 'amber'), (60, 13, 3.6, 3.4, 'rose'))
ART_LANTERNS = ((17, 6, 3.6, 3.4, 'rose'), (28, 14, 4.5, 4.0, 'jade'), (39, 7, 3.6, 3.4, 'amber'),
                (50, 15, 4.5, 4.0, 'amber'))


def ramp_at(stops, y):
    """The colour at y along (y, colour) stops."""
    for (y0, c0), (y1, c1) in zip(stops, stops[1:]):
        if y <= y1:
            return mix(c0, c1, max(0.0, (y - y0) / (y1 - y0)))
    return stops[-1][1]


def disc(px, x0, y0, r, colour, a):
    """A light out of focus: an even disc, a little brighter at its rim; the large ones let more of
    the street through."""
    pts = {(x, y) for y in range(int(y0 - r) - 1, int(y0 + r) + 2) for x in range(int(x0 - r) - 1, int(x0 + r) + 2)
           if math.hypot(x - x0, y - y0) <= r + 0.2}
    near = r > 2.4
    fill = mix('#000000', colour, 0.3 + 0.65 * a)
    rim = mix(mix('#000000', colour, 0.45 + 0.55 * a), '#FFFFFF', 0.12 if near else 0.2)
    for (x, y) in pts:
        if (x, y) in px:
            edge = any((x + dx, y + dy) not in pts for (dx, dy) in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            px[(x, y)] = mix(px[(x, y)], rim if edge else fill, 0.78 if near else 0.86)


def lantern(px, x0, y0, rx, ry, kind, k=0):
    """A silk lantern lit from within, its ribs showing, on a cord from above, with a tassel.
    The candle in it breathes: k is the frame."""
    pal = LANTERN[kind]
    top, bot = int(math.ceil(y0 - ry)), int(math.floor(y0 + ry))
    for y in range(0, top - 1):
        px[(x0, y)] = '#3A2A28'
    for (x, y) in ((-1, top - 1), (0, top - 1), (1, top - 1), (-1, bot + 1), (0, bot + 1), (1, bot + 1)):
        px[(x0 + x, y)] = '#6A4420'
    px[(x0, bot + 2)] = pal[2]
    px[(x0, bot + 3)] = pal[1]
    lit = 1 + 0.12 * wave(k, 2, x0 * 0.37)
    for y in range(top, bot + 1):
        hw = rx * math.sqrt(max(0.0, 1 - ((y - y0) / (ry + 0.4)) ** 2))
        for x in range(int(round(x0 - hw)), int(round(x0 + hw)) + 1):
            u = (x - x0) / max(1.0, rx)
            w = (y - y0 - 0.6) / ry
            d = math.hypot(u, w * 0.9) / lit
            i = 4 if d < 0.34 else 3 if d < 0.66 else 2 if d < 0.95 else 1
            if abs(x - x0) == int(rx * 0.75) and i > 1:
                i -= 1
            px[(x, y)] = pal[i]


def halo(px, x0, y0, r, colour, a):
    """A lantern's glow on the evening round it."""
    for y in range(64):
        for x in range(64):
            d = math.hypot(x - x0, y - y0)
            if d < r and (x, y) in px:
                px[(x, y)] = add(px[(x, y)], colour, a * round(6 * (1 - d / r) ** 1.5) / 6)


def soften(px, pts):
    """The pixels pts, each the mean of itself and its neighbours: out of focus."""
    out = {}
    for (x, y) in pts:
        near = [rgb(px[(x + dx, y + dy)]) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (x + dx, y + dy) in px]
        out[(x, y)] = hexc([sum(c[i] for c in near) / len(near) for i in range(3)])
    px.update(out)


def street(art):
    """Each frame's {(x, y): colour}: the sky, the shops and the street's lights, out of focus, and the wet road."""
    px = {}
    for y in range(64):
        for x in range(64):
            px[(x, y)] = ramp_at(SKY, y)
    for (x0, x1, top, front, s0, s1, light) in SHOPS:
        for x in range(max(0, x0), min(63, x1) + 1):
            for y in range(top, KERB):
                px[(x, y)] = front
            if s0 <= x <= s1:
                for y in range(SHOP_TOP, KERB):
                    u = abs((x - (s0 + s1) / 2) / ((s1 - s0) / 2 + 1))
                    px[(x, y)] = mix(light, front, 0.15 + 0.35 * u ** 2 + 0.25 * max(0, (y - 42) / 4))
    for y in range(KERB, 64):
        for x in range(64):
            px[(x, y)] = add(ramp_at(ROAD, y), px[(x, 41)], 0.6 * max(0.0, 1 - (y - KERB) / 9) ** 1.2)
    soften(px, [(x, y) for (x, y) in px if y >= 24])
    lanterns = FACE_LANTERNS + (ART_LANTERNS if art else ())
    out = []
    for k in range(N):
        q = dict(px)
        for i, (x, y, r, c, a) in enumerate((ART_BOKEH if art else ()) + BOKEH):
            breath = 0.07 * round(2 * wave(k, 1 + i % 2, i * 0.31)) / 2 if not 10 <= x <= 54 else 0.0
            disc(q, x, y, r, c, min(1.0, a) * (0.93 + breath))
        for spec in lanterns:
            halo(q, spec[0], spec[1], 9, LANTERN[spec[4]][1], 0.4)
        for spec in lanterns:
            lantern(q, *spec, k=k)
        out.append({p: c for p, c in q.items() if 0 <= p[0] < 64 and 0 <= p[1] < 64})
    return out


# ---- the scooter

def lamp_x(k):
    """Where the headlamp is in frame k."""
    return -14 + 6.0 * (k - 2)


LAMP_Y = 43
TAIL_DX = -12
RIDER = ('.....hh......',
         '.....hh......',
         '....bbb......',
         '...bbbbb.....',
         '...bbbbbb....',
         '...bbbbbbb...',
         '..bbbbb.bbb..',
         '.bbbbbb..bb..',
         'bbbbbbbbbbb..',
         'bbbbbbbbbbbb.',
         '.ww......ww..',
         '.ww......ww..')


def passing(px, k, clear=()):
    """The scooter in frame k over the street's pixels px: {(x, y): colour}. Through the clear glass
    (the pixels clear) only its lights show."""
    d = {}
    lx = lamp_x(k)
    tx = lx + TAIL_DX
    if lx < -10 or tx > 70:
        return d

    def get(p):
        return d.get(p, px.get(p))

    def light(cx, cy, r0, r1, colour, a):
        """A light's disc (r0 0) or the haze round it, out to r1."""
        for y in range(int(cy - r1) - 1, int(cy + r1) + 2):
            for x in range(int(cx - r1) - 1, int(cx + r1) + 2):
                q = math.hypot(x - cx, y - cy)
                if get((x, y)) is None or q > r1:
                    continue
                s = a if not r0 else a * round(4 * min(1.0, 1 - (q - r0) / (r1 - r0))) / 4
                if s > 0:
                    d[(x, y)] = add(get((x, y)), colour, s)
    lamps = ((lx, LAMP_Y, 2.4, 7.5, '#FFE6B0'), (tx, LAMP_Y, 1.6, 4.5, '#FF2A2E'))
    for (cx, cy, r, haze, colour) in lamps:
        light(cx, cy, r, haze, colour, 0.4)
        for y in range(ROAD_LINE + 1, TABLE_Y):           # lying on the wet road
            for x in range(int(round(cx)) - 1, int(round(cx)) + 2):
                if get((x, y)) is not None:
                    d[(x, y)] = add(get((x, y)), colour, 0.25 * (1 - (y - ROAD_LINE) / (TABLE_Y - ROAD_LINE)))
    for j, row in enumerate(RIDER):
        for i, ch in enumerate(row):
            p = (int(round(tx)) + i, ROAD_LINE - len(RIDER) + 1 + j)
            if ch != '.' and get(p) and p not in clear:
                d[p] = mix(get(p), '#0A0A10', 0.88)
    for (cx, cy, r, haze, colour) in lamps:
        light(cx, cy, 0, r, colour, 0.95)
    return d


# ---- the table

def table(v):
    """The low table, red lacquer, wet from the rain."""
    pl = v.base
    for y in range(TABLE_Y, 64):
        for x in range(64):
            st = 5.0 if y == TABLE_Y else 2.8 - (y - TABLE_Y) * 0.12
            pl.put(x, y, M('lacquer', st, 0.7))
    # the lights on the wet lacquer
    for (x0, x1, y, st) in ((36, 42, 57, 4.6), (38, 41, 59, 4.0), (61, 63, 58, 4.4), (1, 6, 56, 4.4),
                            (34, 43, 61, 3.4)):
        for x in range(x0, x1 + 1):
            pl.put(x, y, M('lacquer', st, 0.8))


def seeds(v):
    """A little celadon dish heaped with striped sunflower seeds."""
    pl = v.base
    for (y, a, b, st) in ((59, 0, 10, 5.6), (60, 1, 9, 4.0), (61, 3, 7, 2.4)):
        for x in range(a, b + 1):
            pl.put(x, y, M('celadon', st + (0.8 if x < 4 else 0 if x < 8 else -1.0), 0.6))
    for (y, a, b) in ((58, 1, 9), (57, 2, 8), (56, 4, 6)):
        for x in range(a, b + 1):
            c = ('#1C1512', '#D8CDB8', '#3A2E28')[(x + 2 * y) % 3]
            pl.put(x, y, C(c if x < 7 else mix(c, '#1C1512', 0.4)))


# ---- the glass

def half(y):
    """The glass's half-width."""
    return 10 if y < 54 else 9


def edges(y):
    return CX - half(y), CX + half(y)


def inside(y):
    a, b = edges(y)
    return range(a + 1, b)


# The drink from the coffee down to the milk: (the row below the surface it starts at, its colour)
DRINK = ((-9, '#140806'), (4.7, '#2A110A'), (5.7, '#522710'), (6.6, '#86491E'), (7.5, '#B4763A'), (8.5, '#DAAA6A'),
         (9.5, '#F0D4A2'), (10.7, '#FFF0D2'))


def drink(x, y, k):
    """The drink at (x, y) in frame k: the caramel between coffee and milk rolls slowly."""
    e = (x - CX) / half(y)
    depth = y - SURFACE - 0.8 * (1 - e * e) + 0.4         # the layers hang in a curve, round as the glass is
    roll = 0.9 * math.sin(2 * math.pi * (x / 11 + k / N)) + 0.4 * math.sin(2 * math.pi * (x / 5.5 - k / N + 0.3))
    at = depth + roll * max(0.0, 1 - abs(depth - 8.5) / 4)
    c = [c for (r, c) in DRINK if at >= r][-1]
    if depth >= 7:
        return mix(c, '#7A4A2C', 0.0 if e < 0.2 else 0.12 if e < 0.5 else 0.24 if e < 0.8 else 0.38)
    return mix(c, '#6A2C10', 0.3) if e > 0.5 else c


# A thread of coffee sinking into the milk and curling up on itself, in the order it goes.
CURL = ((4, 51), (4, 52), (3, 53), (4, 54), (4, 55), (4, 56), (4, 57), (3, 58), (2, 59), (1, 59), (0, 59), (-1, 58),
        (-2, 57), (-1, 56), (0, 55), (1, 55), (2, 56), (2, 57), (1, 57))
SWIRLS = ((4, 19, 1), (14, 27, -1))      # the frame it starts in, its middle, 1 or -1: which way round


def swirl(d, k):
    """The threads in the milk in frame k, each begun by a drop and melting away before its turn comes again."""
    for (k0, x0, way) in SWIRLS:
        age = (k - k0) % N
        for i, (dx, y) in enumerate(CURL):
            if i > age * 2.5:
                break
            # the stem melts away first, then the curl
            fade = max(0.0, (age - 9) / 8, (age - 4) / 8 * (1 - i / 8))
            p = (x0 + way * dx, y)
            if p in d and fade < 0.95:
                d[p] = mix('#84421A', d[p], max(0.0, fade))


DROPS = (0, 10)              # the frame each drop begins to swell in


def drops(d, k):
    """Each drop: it swells under the phin, falls, and splashes into the coffee."""
    for k0 in DROPS:
        a = (k - k0) % N
        if a == 0:
            pts = {(0, 41): '#3A1A0C'}
        elif a == 1:
            pts = {(0, 41): '#2A1008', (-1, 41): '#2A1008', (1, 41): '#2A1008', (0, 42): '#8A4A20'}
        elif a == 2:
            pts = {(0, 41): '#2A1008', (-1, 42): '#2A1008', (0, 42): '#C87E40', (1, 42): '#2A1008', (0, 43): '#2A1008'}
        elif a == 3:
            pts = {(0, 43): '#2A1008', (-1, 44): '#2A1008', (0, 44): '#C87E40', (1, 44): '#2A1008'}
        elif a == 4:
            pts = {(0, 43): '#8A4A20', (0, 44): '#E0A060', (-2, 44): '#C87E40', (2, 44): '#C87E40', (-1, 45): '#E0A060',
                   (0, 45): '#F0C080', (1, 45): '#E0A060', (-3, 45): '#8A4A20', (3, 45): '#8A4A20'}
        elif a == 5:
            pts = {(-3, 44): '#8A4A20', (3, 44): '#8A4A20', (0, 44): '#8A4A20', (-2, 45): '#C87E40', (2, 45): '#C87E40',
                   (0, 45): '#C87E40'}
        elif a in (6, 7):
            w = (a - 5) * 3 + 1
            pts = {(-w, 45): '#A8683A', (w, 45): '#A8683A', (1 - w, 45): '#6A3A1C', (w - 1, 45): '#6A3A1C'}
        else:
            pts = {}
        for (dx, y), c in pts.items():
            d[(CX + dx, y)] = c


def glass(v, px):
    """The glass itself, over the street px: its walls, its foot, the light in it."""
    pl = v.base
    for y in range(RIM, BASE + 1):
        x0, x1 = edges(y)
        for x in range(x0, x1 + 1):
            if y == BASE and x in (x0, x1):
                continue                    # its rounded foot
            if y >= BASE - 1:
                st = 8.0 if x in (x0 + 2, x0 + 3) else 6.6 if x < CX - 3 else 5.4 if x < CX + 4 else 4.4
                pl.put(x, y, M('glass', st - (1.8 if y == BASE else 0), 0.6))
                if y < BASE and x in (x1 - 3, x1 - 2):
                    pl.put(x, y, M('phin_amber', 6.0, 0.6))
            elif x in (x0, x1):
                pl.put(x, y, M('glass', 6.6 if x == x0 else 4.8, 0.7))
            elif y < SURFACE:
                pl.put(x, y, C(mix(px[(x, y)], '#86A4A2', 0.3 if x < CX + 6 else 0.22)))
            else:
                pl.put(x, y, C(drink(x, y, 0)))


def glass_shine(d):
    """The hard highlights down the glass, over whatever is in it."""
    for y in range(RIM + 3, FLOOR):
        x0, x1 = edges(y)
        if y not in (49, 50):
            d[(x0 + 2, y)] = '#F4FAF0' if y < 56 else '#FFFFFF'
        if 47 <= y <= 50:
            d[(x1 - 1, y)] = '#8A4A20'


# ---- the phin

PHIN = ((27, 5, 'lid'), (28, 8, 'rim'), (29, 7, 'neck'), (30, 7, 'can'), (31, 7, 'can'), (32, 7, 'can'), (33, 7, 'can'),
        (34, 7, 'can'), (35, 7, 'can'), (36, 11, 'plate'), (37, 13, 'brim'), (38, 13, 'edge'), (39, 10, 'under'))


def steel(e):
    """(ramp, step) across a turned piece of steel, e from -1 (left) to 1."""
    for (edge, ramp, st) in ((-0.9, 'phin_jade', 3.6), (-0.75, 'phin', 2.4), (-0.6, 'phin', 5.4), (-0.25, 'phin', 9.0),
                             (-0.1, 'phin', 7.4), (0.1, 'phin', 5.6), (0.3, 'phin', 4.0), (0.6, 'phin', 1.8),
                             (0.75, 'phin_amber', 3.0), (0.9, 'phin_amber', 5.0)):
        if e < edge:
            return ramp, st
    return 'phin_amber', 1.8


def phin(v):
    """The filter: a lidded steel can standing on a wide flanged brim, its holes dripping into the glass."""
    pl = v.base
    for (y, hw, kind) in PHIN:
        for dx in range(-hw, hw + 1):
            ramp, st = steel(dx / hw)
            if kind == 'lid':
                st -= 1.0
            elif kind == 'rim':
                st += 0.6 if abs(dx) < hw else 0
            elif kind == 'neck':
                st *= 0.4
            elif kind == 'plate' and abs(dx) > 6:
                ramp, st = 'phin', 4.6 if dx < 0 else 3.4
            elif kind == 'brim':                    # the dished top of the brim, the can's shadow on it
                st = 1.8 if -5 < dx < 9 else st * 0.75
                ramp = 'phin' if -11 < dx < 9 else ramp
            elif kind == 'edge':
                st = max(st, 3.4) + (0.4 if abs(dx) < 11 else -1.0)
            elif kind == 'under':
                ramp, st = 'phin', 1.0
            pl.put(CX + dx, y, M(ramp, st, 1.0))
    for (dx, st) in ((-1, 7.0), (0, 9.0), (1, 4.0)):
        pl.put(CX + dx, 26, M('phin', st, 1.0))
    for dx in range(-3, 4):
        pl.put(CX + dx, 40, M('phin', 2.6 if dx < 0 else 1.4, 0.5))


# ---- the ice

# The cubes, the far ones first: the middle (x, y), the turn in degrees, and the light caught in it.
CUBES = ((52.5, 44, 38, JADE), (48.5, 47.5, 12, ROSE), (55.5, 48, -20, AMBER), (55.5, 57.5, 6, JADE),
         (49, 57.5, -14, AMBER), (52, 52.5, 28, ROSE))


def ice_edges(y):
    h = 7 if y < 57 else 6
    return ICE_CX - h, ICE_CX + h


def ice_glass(v):
    """A short glass heaped with ice."""
    pl = v.base
    for y in range(ICE_RIM, ICE_BASE + 1):
        x0, x1 = ice_edges(y)
        for x in range(x0 + 1, x1):
            pl.put(x, y, M('ice', 1.4, 0.6))
    for (cx, cy, turn, tint) in CUBES:
        ca, sa = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        for y in range(int(cy) - 5, int(cy) + 7):
            for x in range(int(cx) - 5, int(cx) + 7):
                x0, x1 = ice_edges(max(y, ICE_RIM))
                a, b = (x - cx) * ca + (y - cy) * sa, (y - cy) * ca - (x - cx) * sa
                q = max(abs(a), abs(b))
                if q > 3.5 or abs(a) + abs(b) > 6.2 or not x0 < x < x1 or y >= ICE_BASE - 1:
                    continue
                lie = (x - cx) + (y - cy)            # how far down and to the right it lies on the cube
                if q > 2.6:
                    st = 3.0 if lie < 0 else 2.0
                elif lie < -2.2:
                    st = 7.6
                elif lie < 1.2:
                    st = 6.2
                else:
                    st = 4.8
                st -= 0.0 if y < ICE_RIM else 0.3
                if q <= 2.6 and 1.2 <= lie < 3.2 and abs((x - cx) - (y - cy)) < 1.6:
                    pl.put(x, y, C(mix(ck.ramp_colour('ice', st), tint, 0.45)))
                else:
                    pl.put(x, y, M('ice', st, 0.8))
    for y in range(ICE_RIM, ICE_BASE + 1):
        x0, x1 = ice_edges(y)
        pl.put(x0, y, M('glass', 7.0, 0.7))
        pl.put(x1, y, M('glass', 4.6, 0.6))
        if y >= ICE_BASE - 1:
            for x in range(x0, x1 + 1):
                pl.put(x, y, M('glass', (6.6 if x < ICE_CX - 2 else 5.0) - (1.4 if y == ICE_BASE else 0), 0.6))


def bead(d, k):
    """A bead of water on the side of the cold glass: it gathers, then runs down to the table."""
    def at(y, c):
        d[(ice_edges(y)[0] - 1, y)] = c
    if k < 8:
        if k >= 3:
            at(51, '#FFFFFF' if k >= 5 else '#A8CCD6')
        if k >= 6:
            at(50, '#82AABA')
    elif k < 18:
        y = min(61, 51 + (k - 7) * (k - 7) // 8 + (k - 7) // 3)
        at(y - 1, '#A8CCD6')
        at(y, '#FFFFFF')
    else:
        at(62, '#CEE8EC' if k == 18 else '#82AABA')


def paint(v):
    skies = street(v.art)
    px = skies[0]
    for p, c in px.items():
        v.back.put(*p, C(c))
    table(v)
    seeds(v)
    glass(v, px)
    phin(v)
    ice_glass(v)
    base = dict(v.base.px)

    def near_lamp(x, k, r, dx=0):
        return max(0.0, 1 - abs(x - lamp_x(k) - dx) / r)

    def sweep(x, y, k):
        """The headlamp on the steel, the ice, the glass and the table."""
        p = base.get((x, y))
        if not p or p[0] != 'm' or k is None:
            return 0.0
        if p[1].startswith('phin'):
            return round(4 * near_lamp(x, k, 4.5)) / 4
        if p[1] in ('ice', 'glass'):
            return 0.4 * round(4 * near_lamp(x, k, 8)) / 4
        if p[1] == 'lacquer' and y < TABLE_Y + 3:
            return 0.6 * round(4 * near_lamp(x, k, 9)) / 4
        return 0.0

    def tail(x, y, k):
        """The tail-light on the steel, the ice and the glass."""
        p = base.get((x, y))
        if not p or p[0] != 'm' or k is None:
            return 0.0
        if p[1].startswith('phin') or p[1] in ('ice', 'glass'):
            return round(4 * near_lamp(x, k, 5, TAIL_DX)) / 4
        return 0.0
    v.tints.append((sweep, '#6E5630'))
    v.tints.append((tail, '#60101C'))

    clear = {p for p, m in base.items() if m[0] == 'c' and RIM <= p[1] < SURFACE and p[0] in inside(p[1])}
    frames = []
    for k in range(N):
        # the street, where its lights change from frame 0's
        d = {p: c for p, c in skies[k].items() if c != px[p] and p not in base}
        under = {**skies[k], **{p: base[p][1] for p in clear}}
        d.update({p: c for p, c in passing(under, k, clear).items() if p not in base or p in clear})
        # the coffee, the headlamp glowing in it
        cup = {(x, y): drink(x, y, k) for y in range(SURFACE, FLOOR + 1) for x in inside(y)}
        for x in inside(SURFACE):
            cup[(x, SURFACE)] = '#5A2E16' if x < CX - 2 else '#44200F' if x < CX + 5 else '#34180C'
        for (x, y), c in list(cup.items()):
            near = max(0.0, 1 - math.hypot(x - lamp_x(k), (y - LAMP_Y) * 0.7) / 8)
            if near > 0 and y < CREAM:
                cup[(x, y)] = add(c, '#B04A14', 0.8 * round(4 * near) / 4)
        swirl(cup, k)
        d.update(cup)
        drops(d, k)
        glass_shine(d)
        bead(d, k)
        frames.append(d)
    # a pixel that changes in any frame belongs to the moving layer in all of them
    for p in {p for d in frames for p in d}:
        for k, d in enumerate(frames):
            if p not in d and p not in base:
                d[p] = skies[k][p]
    v.anim('life', frames, lit=False)


if __name__ == '__main__':
    ck.build(SLUG, paint, META, n=N, speed_ms=150, background={"gradient": ['#06141C', '#14141E']})
