"""affogato: a shot of espresso poured over a scoop of vanilla ice cream in a
short, heavy glass, on a dark green marble table in the low gold sun of a late
afternoon.

The glass stands left of middle, a short tumbler: its rim an ellipse (the
back lip hidden behind the scoop), a solid highlight down its left wall and a
thinner one at the right, and a thick clear base that shows the marble
upside down, the sun caught in it. A ball of vanilla sits in a pool of coffee
in it, its crown above the rim, a pale ring of melt where it meets the
coffee's elliptical surface; a long spoon leans out over the rim at the left.
Coffee from earlier shots has left stains down the scoop's right side.
A small white cup hangs at the scoop's upper right, below the date, with the
shot in it; the cup's own saucer waits on the marble at the right.

The loop (20 frames at 180 ms):
  0      the cup at rest, the old stains on the scoop
  1-5    the cup tips toward the scoop; the shot slides to its lip
  3-13   a thin stream falls onto the scoop's crown, striped where the sun
         catches it; a dark puddle spreads on top and three runs of fresh
         coffee, crema at their heads, run down the scoop's right side
  7-11   the scoop's foot melts into the pool: its lower edge billows down,
         two ribbons of cream sweep out into the coffee (open hooks, never
         closed rings), and the surface darkens at the right as the shot
         reaches it
  11-15  the cup tips back upright and the stream thins and stops
  12-19  the fresh coffee dries back to the old stains and the ribbons fade
         through latte into the coffee, so frame 20 is frame 0

The art version has no clock to keep clear: the cup is lifted high for a
long pour, and an arched window takes the upper wall, the evening sea in
it, the sun half set on the horizon and lamps lit on a headland."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coffee_kit as ck  # noqa: E402
from coffee_kit import M, C, mix, rgb, hexc, noise  # noqa: E402,F401

SLUG = 'affogato'
N = 20
SPEED = 180
META = {"title": "Affogato", "category": "everyday",
        "description": "A shot of espresso is poured over a scoop of vanilla ice cream and melts into swirls in a "
                       "short glass. #coffee #affogato #pixelart"}

ck.register_ramps({
    # vanilla ice cream, from its shadow to the sun on it
    'affo_vanilla': ['#4A3426', '#664A34', '#846446', '#A07E58', '#BA9A6E', '#D0B486', '#E2CA9E', '#F0DDB6',
                     '#F9EDD2', '#FFF9EC'],
    # pale veins in the marble
    'affo_vein':    ['#1C2A22', '#2E4234', '#46604C', '#62806A', '#86A08A', '#AABEA6', '#CAD6C0', '#E4EAD8'],
    # dark green marble
    'affo_verde':   ['#050B09', '#0A1410', '#0F1E17', '#16291F', '#1E3528', '#284433', '#345640', '#456A4E',
                     '#5C8262', '#7C9C78'],
})

COFFEE = ck.RAMPS['coffee']
CREMA = ck.RAMPS['crema']
CHROME = ck.RAMPS['chrome']

# ---- where things stand (the face; the art version lifts the cup)

GX = 27                     # the glass's middle column
RIM_Y, RIM_RY = 41, 2.8     # its rim: an ellipse round (GX, RIM_Y)
TOP_HALF, FOOT_HALF = 12.6, 11.6
BASE_Y, FOOT_RY = 62, 1.6   # its foot's lowest row (the front of it), and how round the foot is
WALL = 1.3                  # how thick its walls are
POOL_Y, POOL_RY = 51.0, 3.0     # the coffee's surface: an ellipse in the same view as the rim
FLOOR_Y, FLOOR_RY = 57.0, 2.6   # the glass's inner floor: the top of its thick base
TABLE_Y = 54                # the marble's far edge, against the wall

SX, SY = 27.0, 45.8         # the scoop's middle
RX, RY, RY_LOW = 9.2, 8.8, 8.4   # its half-width, and its height above and below the middle

# low sun from the left, a little above and in front
LIGHT = (-0.66, -0.40, 0.64)
_l = math.sqrt(sum(c * c for c in LIGHT))
LIGHT = tuple(c / _l for c in LIGHT)


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def put(d, x, y, c):
    d[(int(round(x)), int(round(y)))] = c


# ---- the wall

WALL_TOP, WALL_LOW = '#120C0B', '#2A1C16'
SUNLIT = '#B4783C'          # the wall where the low sun falls on it


def wall_colour(x, y, art):
    """Dark umber plaster, a little warmer low down."""
    t = min(1.0, y / 56)
    return hexc([a + (b - a) * t for a, b in zip(rgb(WALL_TOP), rgb(WALL_LOW))])


def sun_patch(x, y, art):
    """The low sun's glow on the wall behind the glass, strongest toward the window at the
    left, 0..1, kept under the date on the face."""
    floor = 26.0 if not art else 12.0
    d = math.hypot((x - 14) / 48, (y - 52) / (25 if not art else 34))
    a = 0.7 * max(0.0, 1 - d) ** 1.2 * ease((y - floor) / 7.0)
    return round(a * 40) / 40


def wall_lit(x, y, art, shade=0.0):
    """The wall at (x, y) with the sun on it, `shade` (0..1) of it kept off by something in front."""
    a = sun_patch(x, y, art) * (1 - 0.82 * shade)
    return mix(wall_colour(x, y, art), SUNLIT, a)


# ---- the table

# Thin pale veins across the marble's top, running back from the front at a slant:
# (column where it meets the front edge, columns it drifts per row back, its wiggle)
VEINS = ((6, 2.6, 0.9), (47, 3.4, 0.7))


def vein_pixels():
    """{(x, y): strength} for the veins, fading as they run back."""
    out = {}
    for (x0, slope, wig) in VEINS:
        for i in range(0, 64 - TABLE_Y):
            y = 63 - i
            x = x0 + slope * i + wig * math.sin(i * 1.3 + x0)
            for xx in (int(round(x)), int(round(x + slope * 0.5))):
                if 0 <= xx < 64 and y > TABLE_Y:
                    out[(xx, y)] = max(out.get((xx, y), 0.0), 0.9 - 0.06 * i)
    return out


def cloud(x, y):
    """Soft cloudy patches in the marble, 0..1."""
    u, w = x / 7.0, (y - TABLE_Y) / 2.2
    iu, iw = math.floor(u), math.floor(w)
    a, b = u - iu, w - iw
    a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    top = noise(iu, iw, 83) * (1 - a) + noise(iu + 1, iw, 83) * a
    low = noise(iu, iw + 1, 83) * (1 - a) + noise(iu + 1, iw + 1, 83) * a
    return top * (1 - b) + low * b


VEIN = vein_pixels()


def shadow(x, y):
    """The glass's long shadow on the marble, thrown right by the low sun: 0..1."""
    if x < GX + 6 or y < TABLE_Y:
        return 0.0
    mid = 59.6 - 0.04 * (x - GX)
    hw = 3.2 - 0.03 * (x - GX)
    return 1.0 if abs(y - mid) <= hw else 0.0


def table(v):
    pl = v.base
    for y in range(TABLE_Y, 64):
        for x in range(64):
            if y == TABLE_Y:
                pl.put(x, y, M('affo_verde', 2.0, 0.5))
                continue
            st = 3.6 + 0.12 * (y - TABLE_Y) + 1.4 * (cloud(x, y) - 0.5)
            vv = VEIN.get((x, y), 0.0)
            if vv > 0.2:
                pl.put(x, y, M('affo_vein', 2.2 + 2.4 * vv, 0.8))
                continue
            pl.put(x, y, M('affo_verde', st, 0.8))


def sun(x, y, k):
    """The low sun across the marble, strongest at the left, with the glass's shadow."""
    if y <= TABLE_Y:
        return 0.0
    if shadow(x, y):
        return 0.0
    return max(0.0, 1.0 - x / 80)


# ---- the scoop

def lump(x, y):
    a = math.atan2(y - SY, x - SX)
    return 1 + 0.03 * math.sin(a * 5 + 2.2) + 0.018 * math.sin(a * 9 + 0.4)


def in_scoop(x, y):
    """Inside the scoop: a dome, a little lumpy, sinking into the glass below its skirt."""
    dx = (x - SX) / RX
    dy = (y - SY) / (RY if y <= SY else RY_LOW)
    return dx * dx + dy * dy <= lump(x, y) ** 2


def scoop_top(x):
    """The row of the scoop's top edge at column x (None off it)."""
    for y in range(int(SY - RY) - 2, int(SY) + 1):
        if in_scoop(x, y):
            return y
    return None


def scoop_normal(x, y):
    X, Y = x - SX, y - SY
    ry = RY if y <= SY else RY_LOW
    q = max(0.0, 1 - (X / RX) ** 2 - (Y / ry) ** 2)
    Z = RX * math.sqrt(q)
    n = (X / RX ** 2, Y / ry ** 2, Z / RX ** 2)
    m = math.sqrt(sum(c * c for c in n)) or 1.0
    return tuple(c / m for c in n)


# Little lumps the scoop left on the ice cream: each catches the sun above and shades below
BUMPS = ((21, 40), (25, 38), (30, 39), (19, 44), (23, 43), (28, 42), (33, 43), (21, 48), (26, 47), (31, 47))


def scoop_step(x, y):
    n = scoop_normal(x, y)
    lam = max(0.0, sum(a * b for a, b in zip(n, LIGHT)))
    st = 3.0 + 6.9 * lam ** 0.8
    for (bx, by) in BUMPS:
        if (x, y) == (bx, by):
            st += 0.9
        elif (x, y) in ((bx + 1, by + 1), (bx, by + 1)):
            st -= 0.9
    return st


SPECKS = ((23, 40), (20, 46), (28, 44))
STAIN = '#A86A36'


# ---- the loop

def tilt(k):
    """How far the cup is tipped, 0 (held, not pouring) .. 1 (pouring)."""
    return {1: 0.12, 2: 0.35, 3: 0.65, 4: 0.88, 5: 1.0, 6: 1.0, 7: 1.0, 8: 1.0, 9: 1.0, 10: 1.0, 11: 0.9,
            12: 0.66, 13: 0.4, 14: 0.18, 15: 0.05}.get(k, 0.0)


def fresh(k):
    """How fresh (dark, wet) the new coffee on the scoop is: 1 while it pours, fading to the old stain."""
    if k < 12:
        return 1.0
    return max(0.0, 1 - (k - 11) / 9)       # gone at frame 20, which is frame 0


# ---- the cup

CUP_FACE = (37.0, 31.0)
CUP_ART = (36.4, 17.0)
CUP_H, CUP_RM, CUP_RF = 3.3, 4.4, 3.3      # half its height; its radius at the mouth and at the foot
TURN = math.radians(20)                     # how far its mouth is turned toward us


def rot(v, axis, a):
    """v rotated by angle a about the x, y or z axis (x right, y down, z toward us)."""
    x, y, z = v
    c, s = math.cos(a), math.sin(a)
    if axis == 'x':
        return (x, y * c - z * s, y * s + z * c)
    if axis == 'z':
        return (x * c - y * s, x * s + y * c, z)
    return (x * c + z * s, y, -x * s + z * c)


def cup_frame(k):
    """The cup's axis (foot to mouth) and two directions across it (the first toward its handle)."""
    tip = -math.radians(56 + 32 * ease(tilt(k)))      # tipped toward the left
    out = []
    for v in ((0, -1, 0), (0.55, 0, -0.84), (0.84, 0, 0.55)):
        v = rot(v, 'x', -TURN)
        out.append(rot(v, 'z', tip))
    return out


def lip(k, art):
    """The lowest point of the cup's mouth: where the coffee leaves it."""
    cx, cy = CUP_ART if art else CUP_FACE
    A, S1, S2 = cup_frame(k)
    best = None
    for i in range(72):
        a = 2 * math.pi * i / 72
        p = [cx + A[0] * CUP_H + CUP_RM * (math.cos(a) * S1[0] + math.sin(a) * S2[0]),
             cy + A[1] * CUP_H + CUP_RM * (math.cos(a) * S1[1] + math.sin(a) * S2[1])]
        if best is None or p[1] > best[1]:
            best = p
    return tuple(best)


def cup_pixels(k, art):
    """The espresso cup tipping over the scoop, a little turned toward us so the shot shows in it:
    {(x, y): colour}, drawn from a small model of it."""
    cx, cy = CUP_ART if art else CUP_FACE
    A, S1, S2 = cup_frame(k)
    H, RM, RF = CUP_H, CUP_RM, CUP_RF
    zb = {}

    def plot(px, py, z, c):
        p = (int(math.floor(px + 0.5)), int(math.floor(py + 0.5)))
        if p not in zb or z > zb[p][0]:
            zb[p] = (z, c)

    def shade(n, lo, hi):
        b = max(0.0, n[0] * LIGHT[0] + n[1] * LIGHT[1] + n[2] * LIGHT[2])
        return ck.ramp_colour('ceramic', lo + (hi - lo) * b)

    steps = 64
    for iu in range(int(2 * H * 5) + 1):
        u = -H + iu / 5
        R = RF + (RM - RF) * (u + H) / (2 * H)
        if u < -H + 1.0:
            R *= math.sqrt(max(0.0, 1 - ((u + H - 1.0) / 1.0) ** 2)) * 0.25 + 0.75
        for j in range(steps):
            a = 2 * math.pi * j / steps
            n = [math.cos(a) * S1[i] + math.sin(a) * S2[i] for i in range(3)]
            P = [(cx, cy, 0)[i] + A[i] * u + R * n[i] for i in range(3)]
            if u > H - 0.6:
                c = shade(n, 6.4, 9.6)                  # the thick rim
            elif u < -H + 0.5:
                c = shade(n, 1.6, 5.6)                  # the foot
            else:
                c = shade(n, 2.2, 9.0)
            plot(P[0], P[1], P[2], c)
            # the inside wall, seen over the rim
            Pi = [(cx, cy, 0)[i] + A[i] * min(u, H - 0.3) + (R - 0.7) * n[i] for i in range(3)]
            if u > 0:
                plot(Pi[0], Pi[1], Pi[2] - 0.01, shade([-c_ for c_ in n], 2.0, 6.0))
    # the shot in it: dark coffee, crema at the lip it pours from
    lx, ly = lip(k, art)
    for ir in range(0, 9):
        r = (RM - 0.9) * ir / 8
        for j in range(steps):
            a = 2 * math.pi * j / steps
            n = [math.cos(a) * S1[i] + math.sin(a) * S2[i] for i in range(3)]
            P = [(cx, cy, 0)[i] + A[i] * (H - 1.1) + r * n[i] for i in range(3)]
            near = math.hypot(P[0] - lx, P[1] - ly)
            c = CREMA[5] if near < 2.0 and tilt(k) > 0.5 else COFFEE[3] if ir < 6 else COFFEE[5]
            plot(P[0], P[1], P[2], c)
    # the handle: a small loop on its far side
    hc = [(cx, cy, 0)[i] + A[i] * 0.4 + S1[i] * (RM + 0.6) for i in range(3)]
    for j in range(48):
        a = 2 * math.pi * j / 48
        for rr in (1.0, 1.5, 2.0):
            P = [hc[i] + rr * (math.cos(a) * A[i] + math.sin(a) * S1[i]) for i in range(3)]
            n = [math.cos(a) * A[i] + math.sin(a) * S1[i] for i in range(3)]
            if math.sin(a) > -0.5:
                plot(P[0], P[1], P[2] - 0.5, shade(n, 3.0, 8.0))
    out = {p: c for p, (z, c) in zb.items()}
    # a lone pixel poking out of its outline is a crumb of the model, not the cup
    lone = [p for p in out if sum((p[0] + dx, p[1] + dy) in out for dx in (-1, 0, 1) for dy in (-1, 0, 1)) <= 2]
    for p in lone:
        del out[p]
    return out


def landing(k, art):
    """Where the stream from the lip meets the scoop."""
    lx, ly = lip(k, art)
    x = int(round(lx)) - 1
    return x, scoop_top(x)


def stream(d, k, art):
    """The shot running from the cup's lip onto the scoop."""
    if not 3 <= k <= 13:
        return
    lx, ly = lip(k, art)
    tx, ty = landing(k, art)
    ys = list(range(int(round(ly)) + 1, ty))
    n = len(ys)
    for i, y in enumerate(ys):
        u = (i + 1) / max(1, n)
        x = lx + (tx - lx) * math.sqrt(u)
        if k == 3 and i > 0:
            break
        if k == 4 and i > n // 2:
            break
        if k == 11 and i % 2:
            continue
        if k == 12 and not (n // 2 <= i <= n // 2 + 1):
            continue
        if k == 13 and i != n - 1:
            continue
        lit = (y - k) % 4 == 0
        put(d, x, y, '#E09A48' if lit else '#8A4418')
        if i == 0 and 5 <= k <= 10:
            put(d, x - 1, y, '#C07636')


def runs(k, art):
    """The paths the coffee runs down the scoop from where it lands: lists of pixels, top first."""
    tx, ty = landing(7, art)
    out = []
    for dx, drift in ((0, 0.18), (-2, 0.05), (2, 0.32)):
        path = []
        x = tx + dx
        y = scoop_top(int(round(x))) or ty
        while y < (waterline(int(round(x))) or POOL_Y):
            p = (int(round(x)), y)
            if in_scoop(*p) and (not path or path[-1] != p):
                path.append(p)
            y += 1
            x += drift + 0.08 * (x - SX) / RX
        out.append(path)
    return out


RUN_START = (5, 6, 7)


def puddle(k, art):
    """The coffee spreading on the scoop where the shot lands: its pixels."""
    tx, ty = landing(7, art)
    size = {5: 1, 6: 1, 7: 2, 8: 2, 9: 3, 10: 3}.get(k, 3 if k > 10 else 0)
    out = set()
    for dx in range(-size, size + 1):
        x = tx + dx
        top = scoop_top(x)
        if top is None:
            continue
        for dy in range(0, 2 if abs(dx) < size else 1):
            out.add((x, top + dy))
    return out


# ---- the glass: a short, heavy tumbler

def half(y):
    """The glass's half-width at row y: it narrows a little toward its foot."""
    t = (y - RIM_Y) / (BASE_Y - RIM_Y)
    return TOP_HALF + (FOOT_HALF - TOP_HALF) * max(0.0, t)


def arc(cx, cy, rx, ry, x, sign):
    """The row of an ellipse's back (sign -1) or front (+1) edge at column x, or None off it."""
    q = 1 - ((x - cx) / rx) ** 2
    if q < 0:
        return None
    return cy + sign * ry * math.sqrt(q)


def rim_arc(x, sign):
    return arc(GX, RIM_Y, TOP_HALF, RIM_RY, x, sign)


def pool_arc(x, sign):
    return arc(GX, POOL_Y, half(POOL_Y) - WALL, POOL_RY, x, sign)


def floor_arc(x, sign):
    return arc(GX, FLOOR_Y, half(FLOOR_Y) - WALL - 0.4, FLOOR_RY, x, sign)


def foot_arc(x):
    """The foot's front edge: the glass's lowest row at column x."""
    return arc(GX, BASE_Y - FOOT_RY, FOOT_HALF, FOOT_RY, x, 1)


def in_glass(x, y):
    """Inside the glass's outline: below its back rim, between its walls, above its foot."""
    if y <= RIM_Y:
        b = rim_arc(x, -1)
        return b is not None and y >= b - 0.45
    if abs(x - GX) > half(y) + 0.45:
        return False
    f = foot_arc(x)
    return f is not None and y <= f + 0.45


# Where the coffee's surface cuts the scoop: a circle this wide round the scoop's middle
R_CUT = RX * math.sqrt(1 - ((POOL_Y - SY) / RY_LOW) ** 2)


def waterline(x):
    """The row where the scoop goes under the coffee at column x (the front of that circle);
    None where the scoop is out of the coffee all the way down."""
    q = R_CUT ** 2 - (x - SX) ** 2
    if q < 0:
        return None
    return POOL_Y + POOL_RY / (half(POOL_Y) - WALL) * math.sqrt(q)


def scoop_shows(x, y):
    """Is the scoop what we see at (x, y), above the coffee?"""
    if not in_scoop(x, y):
        return False
    w = waterline(x)
    return w is None or y < w


def bloom(k):
    """How strongly the new cream rolls out into the coffee in frame k: 0 before the coffee
    reaches it, up to 1, then settling back into the old marbling by the loop's end."""
    if k < 7:
        return 0.0
    if k <= 11:
        return ease((k - 6) / 5)
    return 1 - ease((k - 11) / 9)


# Ribbons of melted cream drawn out of the scoop's foot into the coffee: open hooks and S-bends
# that never close on themselves. (the points they pass through, the frame they start, strength)
RIBBONS = ((((31.4, 53.6), (33.2, 54.9), (33.9, 56.5), (32.3, 57.7), (29.4, 58.1), (26.6, 57.7)), 7, 0.95),
           (((22.8, 53.6), (21.5, 54.9), (20.6, 56.4), (20.4, 57.8)), 9, 0.8))


def ribbon_points(pts, upto):
    """Points along a smooth curve through pts (Catmull-Rom), the first `upto` (0..1) of it."""
    out = []
    ext = [pts[0]] + list(pts) + [pts[-1]]
    segs = len(pts) - 1
    for i in range(segs * 12 + 1):
        u = i / (segs * 12)
        if u > upto + 1e-9:
            break
        j = min(segs - 1, int(u * segs))
        t = u * segs - j
        p0, p1, p2, p3 = ext[j], ext[j + 1], ext[j + 2], ext[j + 3]
        out.append(tuple(0.5 * ((2 * p1[c]) + (-p0[c] + p2[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t * t
                                + (-p0[c] + 3 * p1[c] - 3 * p2[c] + p3[c]) * t ** 3) for c in (0, 1)))
    return out


RIBBON_PTS = [ribbon_points(r[0], 1.0) for r in RIBBONS]


def cream_at(x, y, k):
    """How much melted cream is in the coffee at (x, y) in frame k, 0..1."""
    b = bloom(k)
    g = 0.0
    w = waterline(x)
    if w is not None:
        # the cloud under the scoop: its lower edge billows down as the cream melts in
        edge = w + 0.8 + 0.6 * math.sin(0.7 * x + 0.5) + b * (1.3 + 0.6 * math.sin(0.9 * x + 1.7 * b))
        g = 0.62 * ease((edge - y) / 2.2) * ease((R_CUT - 1.0 - abs(x - SX)) / 1.6)
    if b <= 0:
        return g
    for (pts, k0, strength), every in zip(RIBBONS, RIBBON_PTS):
        if k < k0:
            continue
        grown = every[:max(1, int(len(every) * min(1.0, (k - k0 + 1) / 4)))]
        dist, i = min((math.hypot(x - px, y - py), i) for i, (px, py) in enumerate(grown))
        s = strength * b * (1 - 0.45 * i / len(every))    # thinning toward its tail
        if dist < 0.6:
            g = max(g, s)                             # fading back through latte to coffee as b falls
        elif dist < 1.1 and i < 0.7 * len(every):
            g = max(g, 0.5 * s)
    return g


def coffee_at(x, y, k):
    """The coffee in the glass below its surface, seen through the front wall, cream melting into it."""
    top, bottom = pool_arc(x, 1), floor_arc(x, 1)
    t = 0.5 if top is None or bottom is None else (y - top) / max(1.0, bottom - top)
    n = (x - GX) / (half(y) - WALL)
    c = mix(COFFEE[4], COFFEE[2], max(0.0, min(1.0, t)))
    if n > 0.5:
        c = mix(c, COFFEE[1], 0.35)
    elif n < -0.45:
        c = mix(c, '#C4621E', 0.5 * min(1.0, (-n - 0.45) * 2.2))      # the low sun glowing through it
    g = cream_at(x, y, k)
    if g > 0.85:
        return mix(c, '#F2E2C4', 0.9)
    if g > 0.55:
        return mix(c, '#D8B486', 0.85)
    if g > 0.3:
        return mix(c, '#A8764A', 0.8)
    if g > 0.12:
        return mix(c, '#7A4A28', 0.6)
    return c


def surface_at(x, y, k):
    """The coffee's top, round the scoop: crema, lit at the left, a pale ring of melt where the
    scoop sits in it, a bright edge along its front; fresh coffee darkens it at the right while
    the shot runs in."""
    n = (x - GX) / (half(POOL_Y) - WALL)
    c = '#B87A40' if n < -0.6 else '#A06432' if n < -0.1 else '#87522A' if n < 0.45 else '#6E4122'
    if n > 0.15:
        c = mix(c, COFFEE[4], 0.6 * bloom(k))
    if any(scoop_shows(x + dx, y + dy) for dx, dy in ((-1, 0), (1, 0), (0, -1))):
        c = mix(c, '#D8BC90', 0.5)                    # the melt ringing the scoop
    pf, pb = pool_arc(x, 1), pool_arc(x, -1)
    if pf is not None and y > pf - 1.0:
        c = mix(c, '#E0A868', 0.45 if n < 0 else 0.25)    # its front edge against the glass
    if pb is not None and y < pb + 0.8 and n < -0.55:
        c = '#F4D49C'                                 # the sun's glint on the far side of the coffee
    return c


def base_at(x, y, behind):
    """The glass's thick clear base: the marble behind it seen upside down and squeezed, a band of
    amber light where the coffee sits on it, the sun caught in its left side, its bright front edge."""
    n = (x - GX) / FOOT_HALF
    src = (int(round(GX - (x - GX) * 0.65)), min(63, y + 2))
    c = mix(behind(*src), '#B4C8BE', 0.35)
    fl = floor_arc(x, 1) or FLOOR_Y
    if y < fl + 1.0:
        c = mix(c, '#E8A860', 0.6 if n < 0.3 else 0.32)          # light through the coffee into the glass
    elif -0.8 < n < -0.48:
        c = mix(c, '#FFF0C0', 0.75)                              # the low sun caught in the glass
    ft = foot_arc(x)
    if ft is not None and y > ft - 1.0:
        c = mix(c, '#F0F6F0' if n < 0.2 else '#B4C0BA', 0.65 if n < 0.2 else 0.5)    # its front edge
    return c


def rim_distance(x, y):
    """How far (x, y) is from the rim's ellipse, in pixels (roughly)."""
    a, b = TOP_HALF, RIM_RY
    e = ((x - GX) / a) ** 2 + ((y - RIM_Y) / b) ** 2
    gx, gy = 2 * (x - GX) / a ** 2, 2 * (y - RIM_Y) / b ** 2
    return abs(e - 1) / max(1e-6, math.hypot(gx, gy))


def glass_lines(d):
    """The glass over what is in it: its walls, its rim's ellipse, and hard highlights where
    the sun strikes it."""
    def over(p, c, a):
        if p in d:
            d[p] = mix(d[p], c, a)
    # the walls, seen edge on: paler at the lit left
    for y in range(RIM_Y, BASE_Y + 1):
        x0, x1 = int(round(GX - half(y))), int(round(GX + half(y)))
        over((x0, y), '#D6E0D8', 0.5)
        over((x1, y), '#9AA8A0', 0.38)
    # the rim: front lip and back lip, the back one hidden behind the scoop
    for y in range(int(RIM_Y - RIM_RY) - 1, int(RIM_Y + RIM_RY) + 2):
        for x in range(int(GX - TOP_HALF) - 1, int(GX + TOP_HALF) + 2):
            r = rim_distance(x, y)
            if r > 0.95:
                continue
            a = 1.0 if r < 0.45 else (0.95 - r) / 0.5
            n = (x - GX) / TOP_HALF
            if y < RIM_Y - 0.4:
                if not in_scoop(x, y):
                    over((x, y), '#E4ECE2', 0.55 * a)
            elif scoop_shows(x, y):
                over((x, y), '#FFFFFF', 0.25 * a)
            else:
                over((x, y), '#F6FAF2', (0.9 if n < 0 else 0.62) * a)
    for x in range(int(GX - TOP_HALF) + 1, int(GX + TOP_HALF)):
        fa = rim_arc(x, 1)
        over((x, int(round(fa)) + 1), '#7C8A84', 0.22)          # the lip's thickness, under it
    # the sun hard on the front of the rim, at the left
    gx0 = int(round(GX - 0.78 * TOP_HALF))
    gy0 = int(round(rim_arc(gx0, 1)))
    d[(gx0, gy0)] = '#FFFFFF'
    over((gx0 - 1, gy0), '#FFF4D8', 0.7)
    over((gx0 + 1, gy0), '#FFF4D8', 0.7)
    # the hard highlights: a long solid one down the left wall, a thinner shorter one at the right
    for y in range(RIM_Y + 2, int(floor_arc(GX - half(RIM_Y) + 3, 1) or BASE_Y - 3)):
        x0 = int(round(GX - half(y)))
        d[(x0 + 2, y)] = '#FBFDF4'
        if RIM_Y + 4 <= y <= POOL_Y + 2:
            over((x0 + 3, y), '#FFFFFF', 0.3)
    for y in range(RIM_Y + 3, int(POOL_Y) + 3):
        over((int(round(GX + half(y))) - 2, y), '#F4F8F0', 0.55)


def picture(k, art, behind):
    """{(x, y): colour}: the glass, what is in it, the scoop, the cup and the pour, in frame k.
    behind(x, y): the still picture's colour there."""
    d = {}
    f = fresh(k)
    # ---- inside the glass's outline
    for y in range(int(RIM_Y - RIM_RY) - 1, BASE_Y + 1):
        for x in range(int(GX - TOP_HALF) - 1, int(GX + TOP_HALF) + 2):
            if not in_glass(x, y):
                continue
            fr = rim_arc(x, 1)
            front = fr is None or y > fr                # seen through the front wall
            pb, pf = pool_arc(x, -1), pool_arc(x, 1)
            ff = floor_arc(x, 1) or FLOOR_Y
            if scoop_shows(x, y):
                c = ck.ramp_colour('affo_vanilla', scoop_step(x, y) - (0.5 if front else 0))
                w = waterline(x)
                if w is not None and y >= w - 1.5:
                    c = mix(c, '#C89C6C', 0.45)                       # melting where it meets the coffee
            elif not front:
                c = mix(behind(x, y), '#241812', 0.35)                # down into the open glass
            elif y > ff:
                c = base_at(x, y, behind)
            elif pb is None or y < pb:
                c = mix(behind(x, y), '#2A2420', 0.22)                # the empty glass above the coffee
                if x == int(round(GX + half(y))) - 1 and y > RIM_Y + 3:
                    c = mix(c, COFFEE[5], 0.45)                       # an old run of coffee down the inside
            elif y <= pf:
                c = surface_at(x, y, k)
            else:
                c = coffee_at(x, y, k)
            if front:
                c = mix(c, '#C8D6CE', 0.07)                           # the glass's own faint tint
            d[(x, y)] = c
    # ---- the glass's shadow on the marble right under its foot
    for x in range(int(GX - FOOT_HALF), int(GX + FOOT_HALF) + 1):
        ft = foot_arc(x)
        if ft is not None:
            for y in range(int(round(ft)) + 1, 64):
                if (x, y) not in d:
                    d[(x, y)] = mix(behind(x, y), '#030806', 0.55 if abs(x - GX) < FOOT_HALF - 2 else 0.3)
    # ---- the scoop above the rim
    for y in range(int(SY - RY) - 2, RIM_Y + 1):
        for x in range(int(SX - RX) - 2, int(SX + RX) + 3):
            if not in_scoop(x, y):
                continue
            fr = rim_arc(x, 1)
            if fr is not None and y > fr:
                continue
            d[(x, y)] = ck.ramp_colour('affo_vanilla', scoop_step(x, y))
    for (x, y) in SPECKS:
        if (x, y) in d:
            d[(x, y)] = mix(d[(x, y)], '#5A3A22', 0.42)
    # ---- coffee on the scoop: old stains, the puddle on top, fresh coffee running down
    paths = runs(k, art)
    old = {}
    for path in paths[:2]:
        for p in path:
            old[p] = 0.5
    for p in puddle(99, art):
        old[p] = 0.55
    for p, a in old.items():
        if p in d:
            d[p] = mix(d[p], STAIN, a)
    if 5 <= k:
        for p in puddle(k, art):
            if p in d:
                d[p] = mix(d[p], COFFEE[5], f)
    for k0, path in zip(RUN_START, paths):
        if k < k0:
            continue
        head = (k - k0) * 1.4
        for i, p in enumerate(path):
            if p not in d or i > head:
                continue
            wet = CREMA[4] if i > head - 1.4 and k < 12 else COFFEE[5]
            d[p] = mix(d[p], wet, f)
    spoon(d)
    # ---- the glass itself: its walls, rim and foot, its highlights
    glass_lines(d)
    # ---- the cup and the pour
    stream(d, k, art)
    d.update(cup_pixels(k, art))
    return d


# ---- putting it together

def spoon(d):
    """The long spoon standing in the glass, leaning out over the rim at the left."""
    x0, y0, x1, y1 = SX - 8.6, 40.6, 9.0, 28.4
    L = math.hypot(x1 - x0, y1 - y0)
    for i in range(int(L * 2) + 1):
        t = i / (L * 2)
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        p = (int(round(x)), int(round(y)))
        if in_scoop(*p):
            continue
        d[p] = CHROME[7] if t > 0.55 else CHROME[6]
        q = (p[0] + 1, p[1])
        if not in_scoop(*q) and q not in d:
            d[q] = CHROME[3]
    # its flat end, and the sun's hard highlight along its upper side
    for (x, y, c) in ((8, 28, CHROME[7]), (9, 28, CHROME[5]), (8, 27, CHROME[8]), (7, 27, CHROME[6]),
                      (7, 28, CHROME[5]), (8, 29, CHROME[4]), (12, 32, CHROME[8]), (13, 33, CHROME[8])):
        d[(x, y)] = c


def saucer(v, cx, cy):
    """The cup's own saucer, waiting on the marble at the right: a pale rim round a shallow well."""
    pl = v.base
    rx, ry = 7.2, 2.4
    for y in range(int(cy - ry) - 1, int(cy + ry) + 3):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            q = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
            n = (x - cx) / rx
            if q <= 1.0:
                if q > 0.42:
                    near = y < cy
                    st = (8.6 if n < -0.2 else 7.4 if n < 0.5 else 6.0) if near else (6.6 if n < 0 else 5.0)
                else:
                    st = 4.2 if n < 0.1 else 3.6                     # the well, the cup's shadow in it
                pl.put(x, y, M('ceramic', st, 0.7))
            elif y == int(cy + ry) + 1 and abs(x - cx) <= rx - 2.5:
                pl.put(x, y, M('ceramic', 2.4, 0.4))                # its foot, in shade
    pl.put(cx - 4, cy - 2, M('ceramic', 9.4, 0.8))                  # the sun caught on its rim
    pl.put(cx - 3, cy - 2, M('ceramic', 9.0, 0.8))


# ---- the art version: an arched window over the sea, the sun going down in it

WIN_CX, WIN_X0, WIN_X1, WIN_TOP, WIN_SILL = 30.0, 16, 44, 2, 33
WIN_R = (WIN_X1 - WIN_X0) / 2
HORIZON = 27
SKY = ((3, '#2C2A50'), (9, '#563862'), (15, '#94485E'), (20, '#CE6A4E'), (24, '#F09A48'), (27, '#FFCE78'))
SUN_AT = (23.0, 27.6)


def in_window(x, y):
    """Inside the window's opening (frame included): an arch over straight sides."""
    spring = WIN_TOP + WIN_R
    if y < WIN_TOP or y > WIN_SILL or not WIN_X0 <= x <= WIN_X1:
        return False
    return y >= spring or math.hypot(x - WIN_CX, (y - spring) * 1.0) <= WIN_R + 0.4


def sky_at(y):
    for (y0, c0), (y1, c1) in zip(SKY, SKY[1:]):
        if y <= y1:
            return mix(c0, c1, max(0.0, (y - y0) / (y1 - y0)))
    return SKY[-1][1]


def headland(x):
    """The top row of the far headland at column x (None where there is none)."""
    if x < 33:
        return None
    return HORIZON - min(6.0, 0.9 * (x - 33)) + 0.6 * math.sin(x * 0.9)


def window_view(x, y):
    """What the window shows at (x, y): the evening sky, the low sun, the sea, a headland."""
    if y <= HORIZON:
        c = sky_at(y)
        d = math.hypot(x - SUN_AT[0], (y - SUN_AT[1]) * 1.1)
        if d < 1.8:
            c = '#FFF6D8'
        elif d < 3.0:
            c = mix(c, '#FFE4A0', 0.7)
        elif d < 6.0:
            c = mix(c, '#FFD890', 0.25 * (6 - d) / 3)
        h = headland(x)
        if h is not None and y >= h:
            c = '#6A3A52' if y < h + 1 else '#4A2C46'
            if (x, int(y)) in ((37, 25), (40, 24), (42, 26)):
                c = '#FFC870'                      # lamps lit in a village on it
        return c
    t = (y - HORIZON) / (WIN_SILL - HORIZON)
    c = mix('#6A4462', '#2A2644', t)
    j = y - HORIZON - 1
    half_w = (3, 2, 2, 1, 1)[min(4, j)]
    off = (0, 1, -1, 1, 0)[min(4, j)]
    if abs(x - SUN_AT[0] - off) <= half_w and y > HORIZON:
        c = mix('#FFD27A', '#B87A48', j / 5)                  # the sun's path on the water
    return c


TRANSOM = 19                # the window's crossbar


def arched_window(v):
    """The art version's window, high on the wall where the clock sits on the face: a wooden
    arch with a cross of glazing bars, the evening outside it, a sill below."""
    pl = v.base
    for y in range(WIN_TOP, WIN_SILL + 1):
        for x in range(WIN_X0, WIN_X1 + 1):
            if not in_window(x, y):
                continue
            edge = not (in_window(x - 1, y) and in_window(x + 1, y) and in_window(x, y - 1) and in_window(x, y + 1))
            if edge or x == int(WIN_CX) or y == TRANSOM:
                lit = x <= WIN_CX                       # the sun is low at the left
                pl.put(x, y, M('walnut', (5.2 if lit else 3.4) - (0.4 if y == TRANSOM else 0), 0.6))
            else:
                pl.put(x, y, C(window_view(x, y)))
    # the sill
    for x in range(WIN_X0 - 2, WIN_X1 + 3):
        pl.put(x, WIN_SILL + 1, M('walnut', 6.6 if x < WIN_CX else 5.6, 0.8))
        pl.put(x, WIN_SILL + 2, M('walnut', 2.6, 0.5))


def paint(v):
    """The still picture (wall, marble, saucer, and on the art version the window) goes in as the
    back and base planes; the glass, its contents, the cup and the pour are drawn per frame by
    picture(), and every pixel of that which changes over the loop becomes one animated layer."""
    for y in range(64):
        for x in range(64):
            v.back.put(x, y, C(wall_lit(x, y, v.art)))
    table(v)
    saucer(v, 53, 58)
    if v.art:
        arched_window(v)
    v.tints.append((sun, '#4A3414'))

    def behind(x, y):
        p = v.base.get(x, y) or v.back.get(x, y)
        return v.colour(p, x, y, 0)

    pics = [picture(k, v.art, behind) for k in range(N)]
    keys = set().union(*pics)
    moving = [dict() for _ in range(N)]
    for p in keys:
        cs = [pic.get(p) for pic in pics]
        if all(c == cs[0] for c in cs):
            v.base.put(p[0], p[1], C(cs[0]))
        else:
            for k in range(N):
                moving[k][p] = cs[k] if cs[k] is not None else behind(*p)
    v.anim('affogato', moving, lit=False)


def zoom(frames, art=False):
    """8x zooms of the built face (or art version) at the given frames, side by side."""
    import json
    import pathlib
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'landscape'))
    from lib import render_frames
    from PIL import Image
    base = os.path.join(os.environ.get('PIXOO_DESIGNS', ''), SLUG)
    path = os.path.join(base, 'art', 'scene.json') if art else os.path.join(base, 'scene.json')
    sc = json.loads(pathlib.Path(path).read_text())
    fr = render_frames(sc)
    ims = [Image.fromarray(fr[k].astype('uint8')).resize((512, 512), Image.NEAREST) for k in frames]
    sheet = Image.new('RGB', (520 * len(ims) - 8, 512), (40, 40, 40))
    for i, im in enumerate(ims):
        sheet.paste(im, (i * 520, 0))
    out = os.path.join(base, ('zoom-art-' if art else 'zoom-') + '-'.join(map(str, frames)) + '.png')
    sheet.save(out)
    print(out)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] in ('zoom', 'zoom-art'):
        zoom([int(a) for a in sys.argv[2].split(',')], art=sys.argv[1] == 'zoom-art')
    else:
        ck.build(SLUG, paint, META, n=N, speed_ms=SPEED, background={"gradient": [WALL_TOP, WALL_LOW]})
