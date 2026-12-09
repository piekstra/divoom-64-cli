"""The Hearth room, shared by hearth.py and hearth_christmas.py: a stone
fireplace in a small room at evening, a cat asleep on the rug, an armchair
with a knit throw, and a window on the night.

The room is painted in materials, not colours. Every pixel names a ramp (a
material's colours from deep shadow to full firelight), the step it sits at
with no fire, how squarely it faces the fire, and how the light reaches it
(the floor, a wall, the inside of the firebox, or a thing in the room). Each
frame the fire's own brightness lights the room again, so the light on the
floor, the rug, the walls, the chair and the cat breathes with the flames.
Using ramps keeps the colours over the loop within the 250 a published GIF
keeps.

Layers, bottom first: the room as it stands (bg), the pixels the flicker
changes (light), the fire with its logs, the cat, and each smaller moving
thing (anim). The face keeps x 12-52, y 4-24 to the background, a dark wall;
the art version paints that space with what the script adds there.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from night_kit import NightBuilder, FRAMES, color_sprite, fit_palette  # noqa: E402
from landkit import noise, smooth  # noqa: E402

N = 64
TOP, BOT = '#1B1117', '#36231F'          # the wall, dark at the ceiling, warmer low down
BG = {"gradient": [TOP, BOT]}
CALM = (12, 4, 52, 24)

# ---- ramps: deep shadow .. full firelight, 8 steps each

RAMPS = {
    'stone':  ['#120E12', '#241C22', '#3A2E30', '#544238', '#76583F', '#9C7448', '#C4955A', '#E8BC78'],
    'mortar': ['#0C080A', '#181014', '#261A1A', '#3A2820', '#523826', '#6E4A2C', '#8A5E34', '#A87440'],
    'oak':    ['#140A08', '#26140E', '#3C2014', '#58301A', '#7A4422', '#A05E2C', '#C87C38', '#F0A050'],
    'floor':  ['#2A1812', '#362016', '#46291A', '#5A331F', '#714226', '#8E542A', '#B86E34', '#DC8E44'],
    'soot':   ['#0A0606', '#160C0A', '#24120E', '#3A1A10', '#5C2614', '#8A3818', '#BC521C', '#E87428'],
    'velvet': ['#0A120E', '#122018', '#1A2E22', '#24402C', '#325234', '#4A663A', '#6C7A42', '#949050'],
    'pink':   ['#2A1418', '#4A2228', '#6E3438', '#94484A', '#B8605C', '#D8806E', '#F0A084', '#FFC4A0'],
    'throw':  ['#2A2024', '#423434', '#62504A', '#8A705E', '#B49070', '#D8AE80', '#F0C894', '#FFE2B0'],
    'rust':   ['#1E0A0A', '#34120E', '#501C12', '#702816', '#94381A', '#BA4E20', '#DC6A2A', '#F88C3A'],
    'cream':  ['#2A2020', '#40302C', '#5C4438', '#7E5E48', '#A27A58', '#C49868', '#E2B67A', '#FAD290'],
    'slate':  ['#0E1218', '#182028', '#243038', '#344440', '#4C5A48', '#6E7250', '#948A58', '#BCA464'],
    'mustard': ['#1E1408', '#32220C', '#4C3410', '#6A4A14', '#8C6418', '#B0801E', '#D29C28', '#F0BA38'],
    'cat':    ['#140A08', '#2E160C', '#4E2610', '#743A14', '#9C521A', '#C46E22', '#E48E34', '#FCB458'],
    'catw':   ['#2A2628', '#46403E', '#686058', '#8E8070', '#B49C84', '#D4B896', '#ECCEA6', '#FFE6BE'],
    'iron':   ['#060608', '#0E0E12', '#18171C', '#242228', '#34302F', '#4A4038', '#6A5444', '#8E6C50'],
    'brass':  ['#1A1208', '#2E200C', '#4A3410', '#6A4C16', '#90681E', '#B88A2A', '#DEAE40', '#FFD460'],
    'wax':    ['#3A3230', '#5A4E46', '#7E6E5E', '#A08A74', '#C0A88A', '#DCC4A0', '#F0DCB6', '#FFF2D0'],
    'leaf':   ['#08100A', '#0E1C10', '#162A16', '#20381C', '#2E4A20', '#44602A', '#647634', '#8A8E40'],
    'pot':    ['#1C0E0A', '#30180E', '#4A2414', '#663218', '#86421E', '#A85626', '#C86E30', '#E88C3C'],
    'bark':   ['#1A1210', '#2A1E1A', '#3A2A22', '#4E382C', '#664834', '#825A3C', '#A07048', '#C08856'],
    'grain':  ['#1E140C', '#342416', '#4E3820', '#6C4E2C', '#8E6A3C', '#B08850', '#D0A666', '#ECC480'],
    'red':    ['#1E0608', '#3A0A0E', '#5A1014', '#7E161A', '#A41E20', '#C8302A', '#E24A34', '#F8703E'],
    'pine':   ['#061210', '#0A1E18', '#102C20', '#163A28', '#1E4A30', '#2C5C34', '#46703A', '#6A8442'],
    'snow':   ['#3A3A48', '#585A6A', '#7A7C8C', '#9EA0AE', '#C2C2C8', '#E0DCD6', '#F4ECE0', '#FFF8EE'],
    'wall':   ['#1B1117', '#2A191C', '#36201F', '#442822', '#543026', '#663A2A', '#7A462E', '#925434'],
}

GAIN = 5.0     # ramp steps full firelight adds to a surface square to the fire

# ---- the room's fixed geometry
MANTEL = (12, 52, 31)          # x0, x1, top row of the shelf (3 rows)
SURROUND = (15, 49, 34, 50)    # stone face x0, x1, y0, y1
OPEN = (22, 42, 38, 49)        # firebox opening x0, x1, y0, y1
FLOOR_Y = 50                   # first floor row beside the hearth
FIRE_C = (32, 44)              # the fire's heart


def M(ramp, base, recv=1.0, cls='wall'):
    """A material pixel: ramp name, unlit step, facing (0..1), light class."""
    return ('m', ramp, base, recv, cls)


def C(hexcol):
    """A fixed colour: it gives light rather than takes it (fire, sky, bulbs)."""
    return ('c', hexcol.upper())


class Plane:
    """A full-panel painting of pixels (materials or fixed colours); later puts cover earlier ones."""

    def __init__(self):
        self.px = {}
        self.shadow = {}

    def put(self, x, y, p):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < N and 0 <= y < N and p is not None:
            self.px[(x, y)] = p

    def get(self, x, y):
        return self.px.get((x, y))

    def rect(self, x0, y0, x1, y1, p):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.put(x, y, p)

    def blit(self, rows, x0, y0, legend):
        for dy, row in enumerate(rows):
            for dx, ch in enumerate(row):
                if ch in '. ':
                    continue
                p = legend[ch]
                self.put(x0 + dx, y0 + dy, p(x0 + dx, y0 + dy) if callable(p) else p)

    def shade(self, x, y, f):
        """Multiply the firelight reaching (x, y) by f (a cast shadow)."""
        self.shadow[(x, y)] = min(self.shadow.get((x, y), 1.0), f)


# ---- the fire: tongues of flame over two logs, looping in FRAMES

FIRE = ['#5C120C', '#A82410', '#E04A12', '#FF8A1E', '#FFC23A', '#FFF0A8']
EMBER = ['#3A0E08', '#6E1A0A', '#B4300C', '#F06418']
TONGUES = [  # centre x, height, swing, cycles, phase, half width, lean cycles
    (25.5, 4.5, 1.5, 2, 0.10, 2.2, 1),
    (28.5, 7.0, 1.8, 1, 0.55, 2.8, 2),
    (32.0, 8.5, 1.6, 2, 0.30, 3.2, 1),
    (35.5, 7.0, 1.8, 3, 0.80, 2.8, 2),
    (38.5, 4.5, 1.5, 1, 0.20, 2.2, 1),
]
FLAME_BASE = 45.5


def _tex(x, y):
    """Turbulence for the flames, periodic over 16 rows so its upward scroll loops."""
    return 0.55 * smooth(x * 2.3 + 7 * math.sin(2 * math.pi * y / 16), 3, 2.6) + \
        0.45 * (0.5 + 0.5 * math.sin(2 * math.pi * (y / 16 + 0.37 * x)))


def flame_heat(k):
    """Heat 0..1+ for each pixel of the fire in frame k."""
    u = k / FRAMES
    heat = {}
    x0, x1, y0, y1 = OPEN
    for y in range(y0, y1 + 1):
        for x in range(x0 + 1, x1):
            best = 0.0
            for (cx, h, sw, cyc, ph, w, lc) in TONGUES:
                H = h + sw * math.sin(2 * math.pi * (cyc * u + ph))
                lean = 1.1 * math.sin(2 * math.pi * (lc * u + ph * 1.7))
                t = (FLAME_BASE - y) / H
                if t < -0.25 or t > 1.15:
                    continue
                tt = max(t, 0)
                hw = w * (1 - min(tt, 1) ** 1.6) ** 0.8 + 0.4
                dx = x - (cx + lean * tt * tt)
                v = (1 - abs(dx) / hw) * (1.05 - 0.75 * tt)
                best = max(best, v)
            # turbulence scrolling up two rows a frame: 32 rows over the loop, twice its period
            best -= 0.38 * _tex(x, y + 2 * k) * (0.4 + 0.6 * max(0, (FLAME_BASE - y) / 8))
            if best > 0.04:
                heat[(x, y)] = best
    return heat


def fire_colour(h):
    for th, c in ((0.78, FIRE[5]), (0.6, FIRE[4]), (0.42, FIRE[3]), (0.25, FIRE[2]), (0.12, FIRE[1]), (0.04, FIRE[0])):
        if h >= th:
            return c
    return None


HEATS = [flame_heat(k) for k in range(FRAMES)]


def _flicker():
    """Firelight strength per frame, from the flames' own heat, smoothed so it breathes, not strobes."""
    tot = [sum(min(v, 1.0) for v in h.values()) for h in HEATS]
    lo, hi = min(tot), max(tot)
    raw = [(t - lo) / max(1e-6, hi - lo) for t in tot]
    kern = (1, 3, 4, 3, 1)
    sm = [sum(w * raw[(k + i - 2) % FRAMES] for i, w in enumerate(kern)) / sum(kern) for k in range(FRAMES)]
    lo, hi = min(sm), max(sm)
    inten = [0.66 + 0.36 * (s - lo) / max(1e-6, hi - lo) for s in sm]
    cx = []
    for h in HEATS:
        w = sum(h.values())
        cx.append(sum(x * v for (x, _), v in h.items()) / w)
    m = sum(cx) / len(cx)
    sway = [max(-2.0, min(2.0, 3.0 * (c - m))) for c in cx]
    return inten, sway


INTENSITY, SWAY = _flicker()

# ---- light


def falloff(d, r, p=1.3):
    return max(0.0, 1 - d / r) ** p


def light_at(x, y, cls, k):
    """Firelight reaching (x, y) in frame k, before the surface's facing: 0..~1.2."""
    strength = INTENSITY[k] if k is not None else 0.92
    sx = FIRE_C[0] + (SWAY[k] if k is not None else 0)
    if cls == 'floor':
        d = math.hypot((x - sx) * 0.9, (y - 48.5) * 2.2)
        L = 1.45 * falloff(d, 38)
    elif cls == 'wall':
        d = math.hypot((x - sx) * 0.8, (y - 54) * 1.1)
        L = 1.25 * falloff(d, 44, 1.4)
    elif cls == 'inner':
        d = math.hypot(x - sx, (y - 45) * 1.3)
        L = 1.35 * falloff(d, 14, 0.9)
    else:  # 'obj': a thing standing in the room
        d = math.hypot(x - sx, (y - 45) * 1.15)
        L = 1.2 * falloff(d, 38, 1.2)
    L *= strength
    for (lx, ly, r, s_, cyc) in LAMPS:
        d = math.hypot(x - lx, (y - ly) * 1.2)
        if d < r and y >= ly - 1:
            f = 1.0 if k is None else 0.9 + 0.1 * math.sin(2 * math.pi * (cyc * k / FRAMES + lx * 0.13))
            L += s_ * f * falloff(d, r, 1.2)
    return L


LAMPS = []   # (x, y, radius, strength, cycles): candles and the like, added by the scripts


DITHER = {'floor': 0.5, 'wall': 0.55}
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def shade_px(p, x, y, k, shadow=1.0, calm_static=True):
    """The colour of one painted pixel in frame k (None: leave the background)."""
    if p[0] == 'c':
        return p[1]
    _, ramp, base, recv, cls = p
    kk = k
    if calm_static and CALM[0] - 2 <= x <= CALM[2] + 2 and y <= 27:
        kk = None   # nothing flickers just under the date
    L = light_at(x, y, cls, kk) * recv * shadow
    v = base + GAIN * L
    t = (BAYER[y % 4][x % 4] + 0.5) / 16 - 0.5
    amp = DITHER.get(cls, 0.0)
    i = int(math.floor(v + t * amp + 0.5))
    r = RAMPS[ramp]
    i = max(0, min(len(r) - 1, i))
    if ramp == 'wall' and i == 0:
        return None
    return r[i]


def compose(plane, k):
    out = {}
    for (x, y), p in plane.px.items():
        c = shade_px(p, x, y, k, plane.shadow.get((x, y), 1.0))
        if c is not None:
            out[(x, y)] = c
    return out


# ---- painting the room

def wall_glow(pl, art=False):
    """The wall where the fire reaches it: bands of warmth over the dark background."""
    for y in range(0, FLOOR_Y):
        for x in range(N):
            if not art and CALM[0] <= x <= CALM[2] and y <= CALM[3] + 1:
                continue
            pl.put(x, y, M('wall', 0.0, 1.0, 'wall'))


def beam(pl, y0=0):
    """An oak ceiling beam along the top of the room, its underside catching the glow."""
    for x in range(N):
        g = 0.35 * noise(x // 3, 0, 21)
        pl.put(x, y0, M('oak', 0.9 + g, 0.4))
        pl.put(x, y0 + 1, M('oak', 1.5 + g, 0.6))
        pl.put(x, y0 + 2, M('oak', 2.1, 0.8))
        if x % 9 == 4:
            pl.put(x, y0 + 1, M('oak', 0.8, 0.4))


def frame_picture(pl, x0, y0, x1, y1, paint, edge='brass'):
    """A picture in a moulded frame: paint(x, y, u, v) gives each canvas pixel (u, v in 0..1)."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            outer = x in (x0, x1) or y in (y0, y1)
            inner = x in (x0 + 1, x1 - 1) or y in (y0 + 1, y1 - 1)
            if outer:
                pl.put(x, y, M(edge, 1.6 if (x == x1 or y == y0) else 2.4, 0.7))
            elif inner:
                pl.put(x, y, M(edge, 3.0 if (x == x0 + 1 or y == y1 - 1) else 2.2, 0.8))
            else:
                u = (x - x0 - 2) / max(1, x1 - x0 - 4)
                v = (y - y0 - 2) / max(1, y1 - y0 - 4)
                pl.put(x, y, paint(x, y, u, v))


def wainscot(pl, x0, x1, y0=40, y1=FLOOR_Y - 1):
    """Panelled wood below a rail, beside the fireplace."""
    for x in range(x0, x1 + 1):
        pl.put(x, y0, M('oak', 2.6, 0.9))
        pl.put(x, y0 + 1, M('oak', 1.4, 0.6))
        for y in range(y0 + 2, y1 - 1):
            pl.put(x, y, M('oak', 1.6, 0.7))
        pl.put(x, y1 - 1, M('oak', 2.4, 0.8))
        pl.put(x, y1, M('oak', 0.6, 0.4))
    # panel mouldings every 7 px
    for px0 in range(x0 + 1, x1 - 3, 7):
        for y in range(y0 + 3, y1 - 2):
            pl.put(px0, y, M('oak', 2.4, 0.8))
            pl.put(px0 + 5, y, M('oak', 0.9, 0.5))
        for x in range(px0, px0 + 6):
            pl.put(x, y0 + 3, M('oak', 0.9, 0.5))
            pl.put(x, y1 - 3, M('oak', 2.4, 0.8))


def stones(pl, x0, x1, y0, y1, k=0, skip=None):
    """Rounded fieldstones in mortar over the box, lit on their fire-facing edges."""
    cells = {}
    rows = []
    y = y0
    r = 0
    while y <= y1:
        h = 3 if (r + k) % 3 else 4
        rows.append((y, min(y1, y + h - 1)))
        y += h
        r += 1
    for ri, (ya, yb) in enumerate(rows):
        x = x0 - (ri * 3 + k) % 5
        si = 0
        while x <= x1:
            w = 4 + int(noise(si, ri, 11 + k) * 4)
            xa, xb = max(x0, x), min(x1, x + w - 1)
            tone = 2.4 + (noise(si, ri, 5 + k) - 0.5) * 1.2
            for yy in range(ya, yb + 1):
                for xx in range(xa, xb + 1):
                    if skip and skip(xx, yy):
                        continue
                    edge_x = xx in (xa, xb) and xb - xa > 1
                    corner = (xx in (xa, xb)) and (yy in (ya, yb))
                    if xx == xb or yy == yb:
                        p = M('mortar', 1.6, 0.6)
                    elif corner:
                        p = M('mortar', 1.9, 0.6)
                    elif yy == ya and not edge_x:
                        p = M('stone', tone + 0.8, 0.8)     # top edge catches light
                    elif xx == xa:
                        p = M('stone', tone + 0.5, 0.7)
                    else:
                        p = M('stone', tone, 0.6)
                    pl.put(xx, yy, p)
                    cells[(xx, yy)] = si
            x += w
            si += 1
    return cells


def fireplace(pl):
    x0, x1, y0, y1 = SURROUND
    ox0, ox1, oy0, oy1 = OPEN

    def inside(x, y):
        return ox0 <= x <= ox1 and y >= oy0 and not _arch_cut(x, y)

    stones(pl, x0, x1, y0, y1, k=1, skip=inside)
    # the lintel: one long stone over the opening
    for x in range(ox0 - 2, ox1 + 3):
        pl.put(x, oy0 - 3, M('stone', 3.4, 0.8))
        pl.put(x, oy0 - 2, M('stone', 2.8, 0.7))
        pl.put(x, oy0 - 1, M('stone', 2.2, 0.6))
    pl.put(ox0 - 3, oy0 - 3, M('mortar', 1.6))
    pl.put(ox1 + 3, oy0 - 3, M('mortar', 1.6))
    for y in (oy0 - 3, oy0 - 2, oy0 - 1):
        pl.put(ox0 - 3, y, M('mortar', 1.6))
        pl.put(ox1 + 3, y, M('mortar', 1.6))
    # the firebox: sooty brick back, splayed sides, ash on the floor
    for y in range(oy0, oy1 + 1):
        for x in range(ox0, ox1 + 1):
            if _arch_cut(x, y):
                continue
            side = min(x - ox0, ox1 - x)
            if side < 3 and y < oy1 - 1 - side:
                # the splayed side walls, darker, lit toward the back
                p = M('soot', 0.6 + 0.4 * side, 0.55, 'inner')
            else:
                row = (y - oy0) // 2
                joint = (y - oy0) % 2 == 1 or (x + (3 if row % 2 else 0)) % 6 == 0
                p = M('soot', 0.4 if joint else 1.0, 0.75, 'inner')
            pl.put(x, y, p)
    for x in range(ox0, ox1 + 1):
        pl.put(x, oy1, M('iron', 2.0, 1.0, 'inner'))
        pl.put(x, oy1 - 1, M('iron', 1.4, 1.0, 'inner'))
    # the reveal: the opening's stone edges lit from inside
    for y in range(oy0, oy1 + 1):
        for x in (ox0 - 1, ox1 + 1):
            if pl.get(x, y) and pl.get(x, y)[1] in ('stone', 'mortar'):
                pl.put(x, y, M('stone', 2.6, 1.0, 'inner'))
    # soot shadow under the lintel
    for x in range(ox0, ox1 + 1):
        if not _arch_cut(x, oy0):
            pl.put(x, oy0, M('soot', 0.2, 0.4, 'inner'))
    # the mantel shelf, a thick oak beam with corbels
    mx0, mx1, my = MANTEL
    for x in range(mx0, mx1 + 1):
        pl.put(x, my, M('oak', 4.0, 0.7))
        pl.put(x, my + 1, M('oak', 2.9, 0.8))
        pl.put(x, my + 2, M('oak', 2.3, 0.8))
    for x in range(mx0 + 1, mx1, 5):
        pl.put(x, my + 1, M('oak', 2.4, 0.8))
    for cx in (x0, x1 - 1):
        pl.rect(cx, my + 3, cx + 1, my + 4, M('oak', 2.0, 0.7))
        pl.put(cx + (1 if cx == x0 else 0), my + 5, M('oak', 1.6, 0.7))
    for x in range(mx0, mx1 + 1):
        pl.shade(x, my + 3, 0.45)
    # the hearth: a stone slab in front of the opening
    for x in range(11, 54):
        pl.put(x, 50, M('stone', 2.4 + 0.4 * noise(x // 4, 1, 3), 0.5, 'floor'))
        pl.put(x, 51, M('stone', 2.0 + 0.4 * noise(x // 4, 2, 3), 0.45, 'floor'))
        pl.put(x, 52, M('stone', 1.6, 0.6, 'wall'))
        pl.put(x, 53, M('mortar', 1.0, 0.5, 'wall'))
    for x in range(14, 54, 9):
        pl.put(x, 50, M('mortar', 1.6, 0.5, 'floor'))
        pl.put(x, 51, M('mortar', 1.6, 0.5, 'floor'))


def _arch_cut(x, y):
    """The rounded top corners of the opening."""
    ox0, ox1, oy0, _ = OPEN
    side = min(x - ox0, ox1 - x)
    return (y == oy0 and side < 2) or (y == oy0 + 1 and side < 1)


def floor(pl):
    """Boards running toward the fire, their seams converging on it."""
    vx, vy = 32, 14
    for y in range(FLOOR_Y, N):
        for x in range(N):
            # board index from the angle to the vanishing point
            a = (x - vx) / (y - vy)
            bi = math.floor(a * 7.0)
            frac = a * 7.0 - bi
            seam = frac < 0.12 * (y - vy) / 36
            tone = 2.3 + (noise(bi, 0, 9) - 0.5) * 0.9
            # end joints, staggered per board
            jy = 52 + int(noise(bi, 1, 9) * 9)
            if seam:
                p = M('floor', 1.0, 0.6, 'floor')
            elif y == jy:
                p = M('floor', 1.3, 0.6, 'floor')
            else:
                p = M('floor', tone, 1.0, 'floor')
            pl.put(x, y, p)
    # baseboard along the wall beside the hearth
    for x in list(range(0, 11)) + list(range(54, N)):
        pl.put(x, FLOOR_Y - 2, M('oak', 2.2, 0.8))
        pl.put(x, FLOOR_Y - 1, M('oak', 1.2, 0.6))


def rug(pl, cx=31.0, cy=58.8, rx=19.0, ry=4.9):
    """An oval braided rug, rings of rust and mustard, each a braid of alternating light
    and dark stitches. No pale field: the cat lies across its middle."""
    bands = ['rust', 'mustard', 'rust', 'rust', 'mustard', 'rust', 'rust']
    pts = set()
    for y in range(int(cy - ry) - 1, N):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            d = math.hypot((x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry)
            if d > 1.0:
                continue
            pts.add((x, y))
            band = min(len(bands) - 1, int((1 - d) * 7.0))
            stitch = ((x + y + band) // 2) % 2 == 0
            pl.put(x, y, M(bands[band], 2.5 if stitch else 1.7, 0.85, 'floor'))
    # its edge sits a little proud: darker rim on the near side
    for (x, y) in pts:
        if (x, y + 1) not in pts and y < N - 1:
            pl.put(x, y + 1, M('floor', 0.6, 0.5, 'floor'))
    return pts


def window(pl, x0=1, y0=5, x1=11, y1=28):
    """A tall sash window in the left corner: its frame (the view is the script's)."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if x in (x0, x1) or y in (y0, y1) or x == (x0 + x1) // 2 or y == (y0 + y1) // 2:
                lit = 1.0 if x in (x1, (x0 + x1) // 2) else 0.6
                pl.put(x, y, M('oak', 2.2 if x != x0 else 1.4, lit))
    # the sill
    for x in range(x0 - 1, x1 + 2):
        if x >= 0:
            pl.put(x, y1 + 1, M('oak', 3.4, 0.9))
            pl.put(x, y1 + 2, M('oak', 1.6, 0.6))
    return [(x, y) for y in range(y0 + 1, y1) for x in range(x0 + 1, x1)
            if x != (x0 + x1) // 2 and y != (y0 + y1) // 2]


# ---- the armchair, angled toward the fire

CHAIR = [
    ".......ooooooooo.....",
    ".....ooTTTTTTTTToo...",
    "....oTTBBBBBBBBBTTo..",
    "....oTBBBBBBBBBBBBbo.",
    "....oBBBBuBBBBuBBbbo.",
    "....oBBBBBBBBBBBBbbo.",
    "....oBBuBBBBuBBBbbbo.",
    "....oBBBBBBBBBBBbbbo.",
    "....oBBBBuBBBBuBbbbo.",
    "....oBBBBBBBBBBBbbbo.",
    ".oooooBBBBBBBBBbbbbo.",
    "oRRRRRoxxxxxxxxxxoRRo",
    "RCCCRRrSSSSSSSSSSoRro",
    "CCCCCRrSSSSSSSSSSSrro",
    "CCCCCRrFFFFFFFFFFFrro",
    "RCCCRArFFFFFFFFFFFrro",
    "oAAAAArooooooooooorro",
    "oAAAAAkkkkkkkkkkkkkko",
    "oAAAAAkkkkkkkkkkkkkko",
    "oaaaaakkkkkkkkkkkkkko",
    "ooooooooooooooooooooo",
    ".l.....l.........l...",
    ".L.....L.........L...",
]

CHAIR_LEGEND = {
    'o': M('velvet', 0.5, 0.3, 'obj'),   # outline
    'T': M('velvet', 2.8, 0.8, 'obj'),   # the top roll of the back
    'B': M('velvet', 2.0, 0.7, 'obj'),   # inside of the back, toward the fire
    'u': M('velvet', 1.0, 0.3, 'obj'),   # buttons in the tufting
    'b': M('velvet', 1.3, 0.35, 'obj'),  # its far side, turning away
    'x': M('velvet', 0.9, 0.3, 'obj'),   # the crease behind the cushion
    'R': M('velvet', 2.6, 0.9, 'obj'),   # the arms' rolls
    'C': M('velvet', 2.4, 1.0, 'obj'),   # the near arm's scroll, square to the fire
    'r': M('velvet', 1.6, 0.6, 'obj'),   # under the rolls
    'A': M('velvet', 1.8, 0.85, 'obj'),  # near arm, its face toward the fire
    'a': M('velvet', 1.2, 0.6, 'obj'),
    'S': M('velvet', 2.6, 0.75, 'obj'),  # seat cushion top
    'F': M('velvet', 1.9, 0.8, 'obj'),   # cushion front
    'k': M('velvet', 1.3, 0.6, 'obj'),   # skirt
    'l': M('oak', 1.8, 0.9, 'obj'),
    'L': M('oak', 0.8, 0.4, 'obj'),
}

# A cable-knit throw over the top of the back, hanging down its far side to a fringe.
THROW = [
    "........ttttt",
    "......tTvTvTt",
    ".....tvTvTvTtt",
    "..........tTvt",
    "..........vTtt",
    "..........tTvt",
    "..........vTtt",
    "..........tTvt",
    "..........vTtt",
    "..........tTvt",
    "..........ytyt",
    "..........y.y.",
]
THROW_LEGEND = {
    't': M('throw', 2.4, 0.6, 'obj'),
    'T': M('throw', 3.2, 0.8, 'obj'),
    'v': M('throw', 1.8, 0.5, 'obj'),
    'y': M('throw', 2.0, 0.5, 'obj'),
}

CHAIR_AT = (43, 32)


def armchair(pl, at=None, throw=True):
    x0, y0 = at or CHAIR_AT
    pl.blit(CHAIR, x0, y0, CHAIR_LEGEND)
    if throw:
        pl.blit(THROW, x0 + 7, y0, THROW_LEGEND)
    # its shadow on the floor, away from the fire
    for y in range(y0 + len(CHAIR) - 2, N):
        for x in range(x0 + 4, N):
            pl.shade(x, y, 0.55)


# ---- things for the mantel and the room

def candle(pl, x, top, w=2, ramp='wax', dish=True):
    """A pillar candle standing on the mantel (its foot on the row above the shelf);
    returns where its flame goes."""
    y1 = MANTEL[2] - 1
    for y in range(top, y1 + 1):
        for i in range(w):
            pl.put(x + i, y, M(ramp, 3.4 if i == w - 1 else 2.6, 0.7, 'obj'))
    pl.put(x, top, M(ramp, 4.2, 0.6, 'obj'))
    if dish:
        pl.put(x - 1, y1, M('brass', 2.6, 0.8, 'obj'))
        pl.put(x + w, y1, M('brass', 2.6, 0.8, 'obj'))
    lamp = (x + w / 2, top - 1, 6, 0.32, 2 + int(x) % 2)
    if lamp not in LAMPS:
        LAMPS.append(lamp)
    return (x + w // 2 - (1 if w > 1 else 0), top - 1)


FLAME_POSES = [["y", "O"], ["y", "O"], ["Y", "O"], ["y", "O"], [".y", "O."], ["y", "O"], ["Y", "O"], ["y.", ".O"]]


def candle_flames(spots):
    """A small flame over each wick, leaning now and then; offset per candle."""
    pal = {'y': '#FFC85A', 'Y': '#FFE9A0', 'O': '#FF9A3A'}
    out = []
    for k in range(FRAMES):
        d = {}
        for i, (x, y) in enumerate(spots):
            pose = FLAME_POSES[(k * 3 + i * 5) % len(FLAME_POSES)] if k % 2 else FLAME_POSES[0]
            for dy, row in enumerate(pose):
                for dx, ch in enumerate(row):
                    if ch != '.':
                        d[(x + dx, y - 1 + dy)] = pal[ch]
        out.append(d)
    return out


LOG_END = [
    "..bbb..",
    ".bLLLb.",
    "bLLdLLb",
    "bLdDdLb",
    "bLLdLLb",
    ".bLLLb.",
    "..bbb..",
]


def log_stack(pl, x0=-1, y1=51):
    """Split logs stacked by the hearth, two and one: round cut ends toward us (bark,
    a pale ring of sapwood, a darker heart), their bark running back toward the fire."""
    ends = [(x0, y1 - 6), (x0 + 6, y1 - 6), (x0 + 3, y1 - 11)]
    shape = [(dx, dy) for dy, row in enumerate(LOG_END) for dx, ch in enumerate(row) if ch != '.']
    for (ex, ey) in ends:
        # the log's length behind its end: the end's outline pushed back up and right
        for step in (2, 1):
            for (dx, dy) in shape:
                x, y = ex + dx + step, ey + dy - step
                if x <= 13:
                    top = (dx, dy - 1) not in shape
                    pl.put(x, y, M('bark', 2.6 if top else 1.4, 0.8 if top else 0.45, 'obj'))
    for (ex, ey) in ends:
        for (dx, dy) in shape:
            ch = LOG_END[dy][dx]
            right = dx >= 4
            if ch == 'b':
                p = M('bark', 1.8 if right else 1.2, 0.7 if right else 0.4, 'obj')
            elif ch == 'L':
                p = M('grain', 3.4, 0.85 if right else 0.6, 'obj')
            elif ch == 'd':
                p = M('grain', 2.8, 0.6, 'obj')
            else:
                p = M('grain', 1.6, 0.5, 'obj')
            pl.put(ex + dx, ey + dy, p)
    for x in range(0, 13):
        pl.shade(x, y1 + 1, 0.5)


# ---- the fire's logs, coals and sparks, drawn with the flames as one layer

def logs_plane():
    pl = Plane()
    # bottom log across the grate, end grain at both ends
    for x in range(24, 41):
        pl.put(x, 46, M('oak', 1.0, 0.35, 'inner'))
        pl.put(x, 47, M('oak', 0.4, 0.2, 'inner'))
    for (x, y) in ((24, 46), (24, 47), (40, 46), (40, 47)):
        pl.put(x, y, M('grain', 2.0, 0.5, 'inner'))
    # top log, a little askew
    for x in range(27, 38):
        y = 44 if x < 33 else 43
        pl.put(x, y, M('oak', 1.2, 0.4, 'inner'))
        pl.put(x, y + 1, M('oak', 0.6, 0.25, 'inner'))
    for (x, y) in ((27, 44), (27, 45), (37, 43), (37, 44)):
        pl.put(x, y, M('grain', 2.2, 0.5, 'inner'))
    # andirons
    for x in (25, 39):
        pl.put(x, 48, M('iron', 2.0, 1.0, 'inner'))
    return pl


def fire_frames():
    logs = logs_plane()
    out = []
    for k in range(FRAMES):
        d = {}
        heat = HEATS[k]
        for (x, y), h in heat.items():
            c = fire_colour(h)
            if c:
                d[(x, y)] = c
        for p, c in compose(logs, k).items():
            if p[1] < 46 and heat.get(p, 0) > 0.5:
                continue      # the flame's bright core stands in front of the top log
            d[p] = c
        # coals glowing under the grate, pulsing with the fire
        for x in range(25, 40):
            v = 0.5 + 0.5 * math.sin(2 * math.pi * (k / FRAMES * 2 + noise(x, 3, 1)))
            lv = INTENSITY[k] * (0.6 + 0.5 * noise(x, 5, 2)) + 0.25 * v
            d[(x, 48)] = EMBER[max(0, min(3, int(lv * 3.2)))]
        # glowing cracks along the top of the bottom log
        for x in (29, 34, 38):
            d[(x, 46)] = EMBER[3] if (k + x) % 5 else FIRE[3]
        # two sparks rising off the flames
        for (sx, ph) in ((30, 0), (35, 8)):
            t = (k + ph) % FRAMES
            if t < 6:
                y = 40 - t
                x = sx + (1 if t in (2, 3) else 0)
                if y > OPEN[2] and (x, y) not in d and (x, y + 1) not in d:
                    d[(x, y)] = FIRE[4] if t < 3 else FIRE[2]
        out.append(d)
    return out


# ---- the cat, asleep on the rug

CAT_AT = (17, 52)

# A ginger tabby curled on the rug: its head tucked against its body with both ears up,
# eyes shut, three dark bands over its back, its ringed tail wrapped along the front to
# a pale tip. The fire is behind it, up and to the right: its back takes a warm rim.
CAT = [
    "...............H...H..",
    "..............HPL.HPD.",
    "..............LhhHhhD.",
    ".....HHHHHH...OhhhhhD.",
    "...HHLSLLLSLHHOhhhhhhD",
    "..OLLMSMMSMMSLODEhEDhD",
    ".OMMMSMMMSMMSMOhhPhhhD",
    "OMMMMSMMSMMMSMOhWWWhD.",
    "ODDDDDDDDDDDDDDOhhhD..",
    "TODDDDDDDDDDDDDWWDWW..",
    ".TTSTTSTTSTTWW........",
]
CAT_RISE = range(4, 11)      # the columns of its back that lift as it breathes in
CAT_TIP = ((13, 10), (13, 9))   # the tail tip, and where it lifts to when it flicks

CAT_LEGEND = {
    'H': ('cat', 3.4, 1.0), 'L': ('cat', 2.9, 0.8), 'M': ('cat', 2.3, 0.45), 'h': ('cat', 2.7, 0.55),
    'D': ('cat', 1.5, 0.35), 'S': ('cat', 0.9, 0.3), 'O': ('cat', 0.4, 0.1), 'T': ('cat', 2.7, 0.45),
    'W': ('catw', 3.0, 0.45), 'w': ('catw', 1.8, 0.3), 'P': ('pink', 2.6, 0.5), 'E': ('cat', 0.7, 0.0),
}


def _cat_shape(breath, flick):
    """{(x, y): letter} for the cat, local to CAT_AT."""
    out = {}
    for y, row in enumerate(CAT):
        for x, ch in enumerate(row):
            if ch != '.':
                out[(x, y)] = ch
    if breath:
        for x in CAT_RISE:
            top = min(y for (xx, y) in out if xx == x)
            out[(x, top)] = 'L' if out[(x, top)] != 'O' else 'O'
            out[(x, top - 1)] = 'H'
    if flick:
        tip, lifted = CAT_TIP
        out.pop(tip)
        out[lifted] = 'W'
    return out


def cat_frames(at=None):
    x0, y0 = at or CAT_AT
    out = []
    for k in range(FRAMES):
        breath = (0.5 - 0.5 * math.cos(2 * math.pi * k / FRAMES)) > 0.5
        shape = _cat_shape(breath, k in (11, 12))
        pl = Plane()
        for (x, y), ch in shape.items():
            ramp, base, recv = CAT_LEGEND[ch]
            pl.put(x0 + x, y0 + y, M(ramp, base, recv, 'obj'))
        out.append(compose(pl, k))
    return out


def cat_shadow(pl, at=None):
    """The cat's shadow on the rug, cast down and to the left."""
    x0, y0 = at or CAT_AT
    for (x, y) in _cat_shape(False, False):
        for (dx, dy) in ((-1, 1), (-2, 1), (-1, 2)):
            pl.shade(x0 + x + dx, y0 + y + dy, 0.55)


# ---- turning planes and frames into layers

class Version:
    """One version of the room (the face, or the art version): its painted base and
    its moving things, each a list of FRAMES dicts {(x, y): '#rrggbb'}."""

    def __init__(self):
        self.base = Plane()
        self.anims = []   # (name, frames, role)

    def anim(self, name, frames, role='anim'):
        self.anims.append((name, frames, role))

    def layers(self):
        """[(name, role, frames)]: the still room, the flicker, then the moving things."""
        fr = [compose(self.base, k) for k in range(FRAMES)]
        keys = set().union(*[set(f) for f in fr])
        still, glow = {}, [dict() for _ in range(FRAMES)]
        for p in keys:
            cs = [f.get(p) for f in fr]
            if all(c == cs[0] for c in cs) and cs[0] is not None:
                still[p] = cs[0]
            else:
                for k in range(FRAMES):
                    if cs[k] is not None:
                        glow[k][p] = cs[k]
        out = [('room', 'bg', [still] * FRAMES)]
        if any(glow):
            out.append(('glow', 'light', glow))
        out += [(n, r, f) for (n, f, r) in self.anims]
        return out


def _layer(frames):
    if all(f == frames[0] for f in frames):
        return color_sprite(frames[0])
    return color_sprite(frames)


def emit(b, face, art, max_colours=240, keep=()):
    """Add the layers of both versions to the builder: a layer the same in both is
    shared, one that differs goes in as a face layer and an art layer."""
    fl, al = face.layers(), art.layers()
    dicts = [d for (_, _, fr) in fl + al for d in fr]
    fit_palette(dicts, max_colours, keep=set(keep))
    names = []
    for n, _, _ in fl + al:
        if n not in names:
            names.append(n)
    F = {n: (r, f) for n, r, f in fl}
    A = {n: (r, f) for n, r, f in al}
    for n in names:
        if n in F and n in A and F[n][1] == A[n][1]:
            b.add(_layer(F[n][1]), F[n][0])
            continue
        if n in F:
            b.add(_layer(F[n][1]), F[n][0], only='face')
        if n in A:
            b.art(_layer(A[n][1]), A[n][0])


# ---- the room both versions share

def books(pl):
    """Three books standing at the left of the mantel, one leaning, two lying flat."""
    for (x, top, ramp) in ((22, 26, 'rust'), (23, 27, 'slate'), (24, 26, 'mustard')):
        for y in range(top, MANTEL[2]):
            pl.put(x, y, M(ramp, 2.6, 0.7, 'obj'))
        pl.put(x, top + 1, M(ramp, 4.0, 0.6, 'obj'))
    for (x, y) in ((25, 27), (26, 28), (25, 28), (26, 29), (27, 30), (26, 30)):
        pl.put(x, y, M('leaf', 3.2, 0.7, 'obj'))
    for x in range(28, 33):
        pl.put(x, 30, M('cream', 3.0, 0.8, 'obj'))
        pl.put(x, 29, M('rust', 2.8, 0.8, 'obj'))
    pl.put(32, 29, M('cream', 3.6, 0.8, 'obj'))


def corner_picture(pl):
    """A small framed print in the right-hand corner, catching a little light."""
    x0, y0, x1, y1 = 54, 6, 61, 14
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if x in (x0, x1) or y in (y0, y1):
                pl.put(x, y, M('brass', 2.6 if x in (x0,) or y == y0 else 1.8, 0.8, 'obj'))
            else:
                t = (y - y0) / (y1 - y0)
                ramp = 'slate' if t < 0.45 else 'leaf' if t < 0.8 else 'mustard'
                pl.put(x, y, M(ramp, 2.4 if t < 0.45 else 2.8, 0.6, 'obj'))


def room(art, decorate):
    """One version of the room. decorate(version, plane, glass, art) adds what the script
    brings (the view, the mantel, the corner) before the chair, which stands in front."""
    v = Version()
    pl = v.base
    wall_glow(pl, art=art)
    beam(pl)
    wainscot(pl, 0, 14)
    wainscot(pl, 50, 63)
    floor(pl)
    fireplace(pl)
    rug(pl)
    glass = window(pl)
    books(pl)
    corner_picture(pl)
    decorate(v, pl, glass, art)
    armchair(pl)
    cat_shadow(pl)
    v.anim('fire', fire_frames())
    v.anim('cat', cat_frames())
    return v


def rooms(decorate):
    """The face and the art version."""
    return room(False, decorate), room(True, decorate)


def build(slug, decorate, text, meta, speed_ms=140):
    """Draw the face and the art version, write and check them."""
    face, art = rooms(decorate)
    b = NightBuilder(slug)
    emit(b, face, art, keep=FIRE)
    return b.finish(BG, text, meta, speed_ms=speed_ms)
