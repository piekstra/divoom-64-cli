"""snow-globe: a snow globe on a wooden windowsill at night, seen from inside a
warm room. Inside the glass a tiny village stands in the snow round its little
square: a red house and a taller rose one with lit gold windows, and a snowy
pine hung with lights in the middle. Each loop the snow inside lifts off the
ground and the roofs in a swirl, turns slowly round the globe and settles
again where it lay. The glass has a bright streak on the upper left, a rim,
and the lit room faint in it on the right, where the candle's flame gleams.
Behind the globe the window looks out on the night: snowy roofs across the
street with a lit window or two, dark pines, and snow falling past the glass.
A red candle on the sill at the right flickers, and its light moves on the
sill, the frame, the curtain and the globe. Red curtains are tied back either
side, and a pinecone and a sprig of pine lie on the sill at the left. The art
version shows the whole window: the moon and twinkling stars in the upper
panes, snow falling across all of them, two paper snowflakes hung on threads,
frost ferns in the lower corners of the big pane, and a pine garland with
warm lights and red bows along the top."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winter_kit as wk  # noqa: E402
from winter_kit import M, C, noise  # noqa: E402
import indoors  # noqa: E402

SLUG = 'snow-globe'
N = 16
SPEED = 180
META = {"title": "Snow Globe", "category": "holiday",
        "description": "A snow globe with a tiny lit village swirls and settles on a candlelit windowsill "
                       "while snow falls outside. #snowglobe #winter #pixelart"}

FRAME = 'timber'                   # the window frame and the sill
WIN = indoors.Window(5, 3, 59, 52, casing=3, rails=((26, 27), (51, 52)), muntins=((11, 11), (53, 53)),
                     ramp=FRAME, base=2.8)
SILL_BACK, SILL_NOSE = 53, 59
GX, GY, GR = 32, 41, 15.0          # the globe: centre and the glass's outer radius
COLLAR_Y = 51                      # where the glass meets the base
CANDLE_X, CANDLE_BASE, CANDLE_H = 52, 56, 8

FLICK = wk.flicker(N, seed=3, depth=1.0)          # the flame's size
GLOW = wk.flicker(N, seed=3, depth=1.8)           # its light on the room: the same breath, deeper


# ---- the frost on the panes, the curtains and the candle

FROST = ('#EEF4FF', '#C2D2EE', '#8FA2CE')   # bright at the corner .. faint at the tips


def frost(v, x0, y0, dx, dy, r, keep, seed=1, colours=FROST):
    """Frost grown into a pane's corner at (x0, y0), toward (dx, dy) (each +1 or -1): three
    crisp fern strokes a pixel wide, brightest where they start in the corner and fading
    toward their tips, each with a short barb off its middle. keep(x, y): where it may form
    (the night showing through the glass)."""
    rnd = random.Random(seed)
    done = set()

    def put(x, y, i, n):
        if (x, y) in done or not keep(x, y) or not v.free(x, y):
            return
        c = colours[0] if i < n * 0.34 else colours[1] if i < n * 0.7 else colours[2]
        v.base.put(x, y, C(c))
        done.add((x, y))

    for ang, share in ((12, 1.0), (45, 0.75), (78, 0.9)):
        a = math.radians(ang + rnd.uniform(-5, 5))
        n = max(2, int(round(r * share)))
        for i in range(n):
            put(int(round(x0 + dx * i * math.cos(a))), int(round(y0 + dy * i * math.sin(a))), i, n)
        # a barb off the middle of the two outer strokes, leaning out from the corner
        if ang != 45:
            i = n // 2
            put(int(round(x0 + dx * i * math.cos(a))) + dx, int(round(y0 + dy * i * math.sin(a))) + dy, i + 1, n)


def curtain(v, x_wall, y0, y1, width, tie=None, ramp='red', base=2.6, folds=2.0, plane=None):
    """A curtain hanging in folds from y0 to y1 against the wall at column x_wall (the
    panel's left or right edge), `width` px toward the window. tie: (y, w) where a
    tieback gathers it to w px; above that it curves in, below it flares out again a
    pixel wider than it hangs at the top. Each fold has a lit ridge and a dark trough
    that follow the cloth as it narrows; the hem at its inner edge catches the light."""
    pl = plane or v.base
    sgn = 1 if x_wall < wk.N / 2 else -1

    def w_at(y):
        if not tie:
            return width
        ty, tw = tie
        if y <= ty:
            t = (y - y0) / max(1, ty - y0)
            return width - (width - tw) * t * t
        t = min(1.0, (y - ty) / max(1, y1 - ty) * 2.2)
        return tw + (width + 1 - tw) * t ** 0.7

    for y in range(y0, y1 + 1):
        w = max(2, int(round(w_at(y))))
        for i in range(w):
            x = x_wall + sgn * i
            if not v.free(x, y):
                continue
            u = (i + 0.5) / w
            st = base + 1.1 * math.cos(2 * math.pi * u * folds)
            if i == w - 1:
                st = base + 1.6
            elif i == w - 2:
                st = min(st, base - 0.2)
            pl.put(x, y, M(ramp, st, 0.85))
    if tie:
        ty, tw = tie
        for i in range(tw):
            x = x_wall + sgn * i
            pl.put(x, ty, M('brass', 5.0 if i == tw - 1 else 4.2, 0.9))
            pl.put(x, ty + 1, M('brass', 2.6, 0.7))


def candle(v, cx, base_y, h, w=5, ramp='wax', base=4.0, plane=None, dish='brass', drip=True):
    """A pillar candle standing on base_y on a small dish: w wide (odd, so the wick
    is on a pixel), h tall, lit on its left, its top a little hollowed with a pool
    of melted wax. Returns (wick_x, wick_y): where the flame stands."""
    pl = plane or v.base
    half = w // 2
    top = base_y - h + 1
    for y in range(top, base_y + 1):
        for x in range(cx - half, cx + half + 1):
            i = x - (cx - half)
            st = base + (1.6 if i == 1 else 1.0 if i == 0 else 0.4 if i <= half else -0.6 if i < w - 1 else -1.2)
            if y == top:
                st = base + 2.2 if 0 < i < w - 1 else base + 1.0
            pl.put(x, y, M(ramp, st - 0.04 * (y - top), 0.95))
    if drip:
        pl.put(cx - half + 1, top + 1, M(ramp, base + 2.4, 0.95))
        pl.put(cx - half + 1, top + 2, M(ramp, base + 2.0, 0.95))
        pl.put(cx + half - 1, top + 1, M(ramp, base + 1.4, 0.95))
    if dish:
        for x in range(cx - half - 2, cx + half + 3):
            e = abs(x - cx) == half + 2
            pl.put(x, base_y + 1, M(dish, 3.0 if e else 4.4 if x < cx else 3.6, 0.9))
        for x in range(cx - half - 1, cx + half + 2):
            pl.put(x, base_y + 2, M(dish, 1.6, 0.6))
    wick = (cx, top - 1)
    pl.put(wick[0], wick[1], C('#2A1A12'))
    return wick


def rho(x, y):
    return math.hypot(x - GX, y - GY)


def interior(x, y):
    return rho(x, y) <= GR - 0.6 and y < COLLAR_Y


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# ---- light

def masked(f, keep):
    """A light that falls only where keep(x, y)."""
    return lambda x, y, k: f(x, y, k) if keep(x, y) else 0.0


VIEW = set()      # where the street beyond the glass shows (filled by paint)


def indoors_only(x, y):
    return (x, y) not in VIEW


def on_sill(x, y):
    return y >= SILL_BACK


# ---- the village inside the globe

HOUSE_A = (21, 27, 42, 38)        # x0, x1, eave, peak: the red house
HOUSE_B = (37, 43, 40, 35)        # the rose house, two storeys
TREE = (32, 47, 14, 9)            # the square's pine: centre, foot, height, width
TREE_LIGHTS = ((31, 37), (34, 40), (30, 42), (33, 44), (36, 45), (29, 45))


def ground_top(x):
    """The snow inside the globe: banked a little higher against the glass at both sides."""
    d = abs(x - GX)
    return 47 if d < 8 else 46 if d < 11 else 45


def house(pl, box, ramp, base, windows=(), door=None, chimney=None):
    x0, x1, eave, peak = box
    mid = (x0 + x1) / 2
    if chimney:
        cx, cy = chimney
        for y in range(cy, eave):
            pl.put(cx, y, M('brick', 5.0, 0.6))
        pl.put(cx, cy - 1, M('snow', 10.0, 0.7))
    for y in range(eave + 1, 48):
        for x in range(x0, x1 + 1):
            st = base + (0.9 if x == x0 else -1.0 if x == x1 else 0)
            pl.put(x, y, M(ramp, st, 0.6))
    # a roof deep in snow: the left slope lit, the eaves overhanging a pixel, a shadow under them
    for y in range(peak, eave + 1):
        t = (y - peak) / max(1, eave - peak)
        hw = ((x1 - x0) / 2 + 1) * t + 0.5
        for x in range(int(math.ceil(mid - hw)), int(math.floor(mid + hw)) + 1):
            st = 10.6 if x <= mid else 8.6
            if y == eave:
                st = 7.6 if x <= mid else 6.4
            pl.put(x, y, M('snow', st, 0.7))
    for x in range(x0, x1 + 1):
        p = pl.get(x, eave + 1)
        if p and p[0] == 'm':
            pl.put(x, eave + 1, M(p[1], p[2] - 1.4, p[3]))
    for (wx, wy, ww, wh) in windows:
        for y in range(wy, wy + wh):
            for x in range(wx, wx + ww):
                pl.put(x, y, C(wk.LAMP[1] if (x == wx and y == wy) else wk.LAMP[2]))
    if door:
        dx, dy, dw, dh = door
        for y in range(dy, dy + dh):
            for x in range(dx, dx + dw):
                pl.put(x, y, M('green', 3.4 if x == dx else 2.4, 0.5))


def square_tree(pl):
    """The pine in the middle of the square: bright toy green, snow on every tier, little lights."""
    cx, foot, h, w = TREE
    top = foot - h
    for i in range(h - 1):
        y = top + i
        tier = i % 4
        t = (i + 1) / (h - 1)
        hw = t * w / 2 * (0.55 + 0.15 * tier) + 0.2
        xl, xr = int(round(cx - hw)), int(round(cx + hw))
        for x in range(xl, xr + 1):
            st = (6.6 if x < cx else 5.0 if x == cx else 3.8) + (0.6 if tier == 0 else 0)
            pl.put(x, y, M('green', st, 0.7))
        if tier == 0 and i:
            for x in range(xl, xr + 1):
                pl.put(x, y, M('snow', 10.4 if x <= cx else 8.4, 0.7))
        elif tier == 1 and i > 1:
            pl.put(xl, y, M('snow', 9.6, 0.7))
    pl.put(cx, top, C(wk.LAMP[0]))
    pl.put(cx, foot - 1, M('timber', 4.0, 0.6))
    for (x, y) in TREE_LIGHTS:
        pl.put(x, y, C(wk.LAMP[1] if (x + y) % 2 else wk.LAMP[3]))


def village():
    """The globe's inside on its own plane: water, the two houses, the tree, the snow."""
    pl = wk.Plane()
    for y in range(int(GY - GR), COLLAR_Y):
        for x in range(int(GX - GR), int(GX + GR) + 1):
            if not interior(x, y):
                continue
            r = rho(x, y) / GR
            st = 3.6 - 1.8 * r * r + (0.4 if y < GY - 5 else 0)
            pl.put(x, y, M('ice', st, 0.35))
    house(pl, HOUSE_A, 'brick', 5.4, windows=((22, 44, 2, 2),), door=(25, 45, 2, 3))
    house(pl, HOUSE_B, 'plaster', 6.6, windows=((38, 41, 2, 2), (41, 41, 2, 2), (38, 44, 2, 2)), door=(41, 45, 2, 3),
          chimney=(42, 36))
    square_tree(pl)
    for x in range(int(GX - GR), int(GX + GR) + 1):
        for y in range(ground_top(x), COLLAR_Y):
            if not interior(x, y):
                continue
            d = y - ground_top(x)
            st = 8.6 - 0.6 * d + (0.8 if d == 0 else 0)
            pl.put(x, y, M('snow', st, 0.7))
    return pl


def village_light(x, y, k):
    """The lit windows and the tree's lights on the snow round them, inside the glass only."""
    if not interior(x, y):
        return 0.0
    s = 0.0
    for (lx, ly, r, a) in ((23, 45, 5, 1.6), (39, 44, 6, 1.6), (32, 44, 6, 1.4)):
        d = math.hypot(x - lx, (y - ly) * 1.4)
        if d < r:
            s += a * (1 - d / r) ** 1.3
    return s


# ---- the glass and the base

ARC = []          # the highlight's pixels, brightest first
SPECK = (26, 35)


def highlight():
    """A curved streak of light on the glass at the upper left, and a speck inside it."""
    pts = []
    for i in range(48):
        a = math.radians(-160 + 50 * i / 47)
        p = (int(round(GX + 11.7 * math.cos(a))), int(round(GY + 11.7 * math.sin(a))))
        if p not in pts:
            pts.append(p)
    n = len(pts)
    core = pts[n // 5: n - n // 5]
    return core, [p for p in pts if p not in core]


def globe(front):
    inner = village()
    for (x, y), p in inner.px.items():
        front.put(x, y, p)
    # the glass: a rim brighter on the upper left, and a darker ring just inside it
    for y in range(int(GY - GR) - 1, COLLAR_Y):
        for x in range(int(GX - GR) - 1, int(GX + GR) + 2):
            r = rho(x, y)
            if r > GR + 0.4:
                continue
            a = math.atan2(y - GY, x - GX)
            lit = 0.5 + 0.5 * math.cos(a + 2.36)
            if r > GR - 0.6:
                front.put(x, y, M('glass', 3.2 + 4.4 * lit, 0.9))
            elif r > GR - 1.6:
                p = front.get(x, y)
                if p and p[0] == 'm':
                    front.put(x, y, M(p[1], p[2] - 1.2 + 0.8 * lit, p[3]))
    core, ends = highlight()
    ARC[:] = core + ends
    for p in core:
        front.put(p[0], p[1], C('#F4F8FF'))
    for p in ends:
        front.put(p[0], p[1], M('glass', 8.0, 0.5))
    front.put(SPECK[0], SPECK[1], C('#DCE6F2'))
    # the lit room behind the viewer, faint in the glass on the upper right
    for i in range(14):
        a = math.radians(-66 + 38 * i / 13)
        x, y = int(round(GX + 12.4 * math.cos(a))), int(round(GY + 12.4 * math.sin(a)))
        p = front.get(x, y)
        if p and p[0] == 'm' and p[1] == 'ice':
            front.put(x, y, M('ice', p[2] + 1.6, 0.6))
    # the base: a brass collar, then a turned wooden body and a moulded foot a pixel wider
    rows = ((COLLAR_Y, 10, 'brass', 6.4), (COLLAR_Y + 1, 10, 'brass', 3.6),
            (COLLAR_Y + 2, 11, 'brick', 5.4), (COLLAR_Y + 3, 11, 'brick', 4.6), (COLLAR_Y + 4, 11, 'brick', 4.0),
            (COLLAR_Y + 5, 11, 'brick', 2.6), (COLLAR_Y + 6, 12, 'brick', 4.8))
    for (y, hw, ramp, st) in rows:
        for x in range(GX - hw, GX + hw + 1):
            u = (x - (GX - hw)) / (2 * hw)
            s = st + (1.4 if u < 0.15 else 0.7 if u < 0.35 else 0 if u < 0.72 else -0.9)
            if x in (GX - hw, GX + hw):
                s -= 0.9
            front.put(x, y, M(ramp, s, 0.9))
    # a small brass plate on the front, blank
    for x in range(GX - 3, GX + 4):
        front.put(x, COLLAR_Y + 3, M('brass', 6.2 if x < GX else 5.2, 0.9))
        front.put(x, COLLAR_Y + 4, M('brass', 4.4 if x < GX else 3.6, 0.9))
    return inner


def reflection_frames(n):
    """The candle flame's reflection on the right of the glass: a small warm gleam that breathes with it."""
    out = []
    for k in range(n):
        f = FLICK(k)
        c0 = wk.FLAME[1] if f > 0.9 else wk.FLAME[2]
        out.append({(46, 40): c0, (46, 41): wk.FLAME[3] if f > 0.82 else wk.FLAME[4]})
    return out


# ---- the snow inside: up in a swirl, round, and down again

LOOSE = '#F4F8FF'
FLAKE = ('#FFFFFF', '#D6E2F4')


def swirl_points(count, seed=21, r_max=11.0, gap=2.6):
    """Where the flakes ride while the swirl is at its height: spread evenly over the upper
    globe, none closer than `gap` px to another (a Poisson-disc scatter). As (radius, angle)
    about the swirl's centre."""
    rnd = random.Random(seed)
    pts = []
    tries = 0
    while len(pts) < count and tries < 20000:
        tries += 1
        r = r_max * math.sqrt(rnd.random())
        a = 2 * math.pi * rnd.random()
        x, y = r * math.cos(a), SWIRL_SQUASH * r * math.sin(a)
        if r < 2.0:
            continue
        if all(math.hypot(x - px, y - py) >= gap for (px, py, _, _) in pts):
            pts.append((x, y, r, a))
    return [(r, a) for (_, _, r, a) in pts]


SWIRL_CY = GY - 5
SWIRL_SQUASH = 0.78


def swirl_frames(n, homes, hidden, seed=12, spin=0.42, tau=5.0):
    """Loose snow lying on the village's ground lifts in a swirl, turns slowly round the
    globe (clockwise, slowing down) and spirals back down, each flake landing where it rose
    from, so frame 0 and the end of the loop are settled. homes: where the loose snow shows
    while it lies; hidden: more flakes that rise out of the snow and sink back into it.
    The flakes ride an evenly spread cloud that turns as one, so they keep apart; each
    leaves the ground at its own moment and lands at its own, the last just as the loop
    ends. Returns n frames {(x, y): colour}."""
    rnd = random.Random(seed)
    flakes = [(h, True) for h in homes] + [(h, False) for h in hidden]
    m = len(flakes)
    cloud = swirl_points(m)
    # pair the ground with the cloud left to right, so the rising paths rarely cross
    by_x = sorted(range(m), key=lambda i: flakes[i][0][0])
    spots = sorted(cloud, key=lambda ra: ra[0] * math.cos(ra[1]))
    pairs = {i: spots[j] for j, i in enumerate(by_x[:len(spots)])}
    land = list(range(m))
    rnd.shuffle(land)
    plans = []
    for rank, i in enumerate(land):
        if i not in pairs:
            continue
        (hx, hy), shown = flakes[i]
        t_l = 0.4 + 1.6 * rnd.random()
        t_e = 9.8 + 6.0 * rank / max(1, m - 1)
        ro, th = pairs[i]
        plans.append((hx, hy, shown, t_l, t_e, ro, th, i))
    out = [dict() for _ in range(n)]
    for k in range(n):
        placed = out[k]
        for (hx, hy, shown, t_l, t_e, ro, th, i) in plans:
            if (k <= t_l or k >= t_e) and shown:
                placed[(hx, hy)] = LOOSE
        air = set()
        turn = spin * tau * (1 - math.exp(-k / tau))
        for (hx, hy, shown, t_l, t_e, ro, th, i) in plans:
            if k <= t_l or k >= t_e:
                continue
            p = (k - t_l) / (t_e - t_l)
            w = smooth(p / 0.22) * min(1.0, max(0.0, 1 - (p - 0.3) / 0.7))
            a = th + turn
            sx = GX + ro * math.cos(a)
            sy = SWIRL_CY + SWIRL_SQUASH * ro * math.sin(a)
            x = int(round(hx + w * (sx - hx)))
            y = int(round(hy + w * (sy - hy)))
            if not interior(x, y) or rho(x, y) > GR - 2.2 or (x, y) in ARC or (x, y) == SPECK:
                continue
            if any((x + dx, y + dy) in air for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                continue
            air.add((x, y))
            placed[(x, y)] = FLAKE[i % 3 == 0]
    return out


def pick_spots(inner, count, seed, avoid=(), roofs=False):
    """Spots on the village's snow, none touching another or any in `avoid`: on the
    ground clear of the houses and tree, or (roofs) on any snow in the globe, the
    roofs and the tree's tiers too."""
    rnd = random.Random(seed)
    cand = []
    for (x, y), p in inner.px.items():
        if p[0] != 'm' or p[1] != 'snow' or rho(x, y) >= GR - 2.8:
            continue
        if not roofs and y < ground_top(x):
            continue
        cand.append((x, y))
    cand.sort()
    rnd.shuffle(cand)
    taken = list(avoid)
    out = []
    for (x, y) in cand:
        if any(abs(x - a) <= 1 and abs(y - b) <= 1 for a, b in taken):
            continue
        out.append((x, y))
        taken.append((x, y))
        if len(out) == count:
            break
    return out


# ---- the sill's other things

def pinecone(pl, x0, base_y):
    """A pinecone lying on its side, its stem to the right: an egg of overlapping scales,
    each scale's tip catching the light, darker underneath."""
    rows = ["..XxX..", ".XxXxX.", "xXxXxXx", ".xXxXx.", "..xxx.."]
    for j, row in enumerate(rows):
        y = base_y - len(rows) + 1 + j
        for i, ch in enumerate(row):
            if ch == '.':
                continue
            st = (5.4 if ch == 'X' else 3.6) + 0.15 * i - 0.5 * max(0, j - 2)
            pl.put(x0 + i, y, M('fur', st, 0.8))
    pl.put(x0 + 7, base_y - 2, M('fur', 2.8, 0.6))


def sprig(pl, x0, x1, y):
    """A sprig of pine lying along the sill: needles fanning off a stem, three red berries at its end."""
    for x in range(x0, x1 + 1):
        pl.put(x, y, M('pine', 5.2, 0.8))
        pl.put(x, y - 1, M('pine', 8.0 if (x - x0) % 2 == 0 else 6.6, 0.8))
        if (x - x0) % 2 == 1:
            pl.put(x, y - 2, M('pine', 7.0, 0.8))
    pl.put(x1 + 1, y, M('timber', 4.0, 0.6))
    for (bx, by, st) in ((x1 + 1, y - 1, 8.6), (x1 + 2, y - 2, 7.6), (x1 + 2, y, 6.6)):
        pl.put(bx, by, M('red', st, 0.8))


# ---- the art version's garland

def garland(pl, x0, x1, y0, swags=3, sag=3.0):
    """A pine garland swagged along the window head; returns where its lights hang."""
    lights = []
    span = (x1 - x0) / swags
    for x in range(x0, x1 + 1):
        u = ((x - x0) % span) / span
        yi = int(round(y0 + sag * math.sin(math.pi * u)))
        for dy in (-1, 0, 1):
            st = 4.8 + (1.2 if dy < 0 else -1.0 if dy > 0 else 0) + (0.9 if noise(x, yi + dy, 5) < 0.3 else 0)
            pl.put(x, yi + dy, M('pine', st, 0.8))
        if (x - x0) % 4 == 2:
            lights.append((x, yi + (1 if (x // 4) % 2 else 0)))
    return lights


def bulbs(n, pts, seed=5):
    """Warm bulbs on the garland, each glowing brighter and dimmer at its own time."""
    rnd = random.Random(seed)
    out = [dict() for _ in range(n)]
    for (x, y) in pts:
        ph = rnd.random()
        for k in range(n):
            c = 0.5 + 0.5 * math.cos(2 * math.pi * (k / n + ph))
            step = 0 if c > 0.8 else 1 if c > 0.45 else 2 if c > 0.15 else 4
            out[k][(x, y)] = wk.LAMP[step]
    return out


# ---- paper snowflakes hung in the window, frost in the panes' corners

FLAKE_BIG = ["...x...", ".x.x.x.", "..xxx..", "xxxXxxx", "..xxx..", ".x.x.x.", "...x..."]
FLAKE_SMALL = ["x.x.x", ".xxx.", "xxXxx", ".xxx.", "x.x.x"]


def paper_snowflake(pl, cx, cy, rows, thread_top):
    """A white paper snowflake hanging on a thread from the window head."""
    h, w = len(rows), len(rows[0])
    for y in range(thread_top, cy - h // 2):
        pl.put(cx, y, M('stone', 6.0, 0.5))
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == '.':
                continue
            x, y = cx - w // 2 + i, cy - h // 2 + j
            st = 7.6 if ch == 'X' else 6.4 - (0.8 if i > w // 2 else 0) + (0.6 if j < h // 2 else 0)
            pl.put(x, y, M('icing', st, 0.8))


def bow(pl, cx, y):
    """A small red ribbon bow on the garland."""
    for (dx, dy, st) in ((-2, 0, 6.6), (-1, 0, 5.0), (1, 0, 5.0), (2, 0, 4.4), (-2, 1, 5.4), (2, 1, 3.6),
                         (0, 0, 7.8), (-1, 2, 5.6), (1, 2, 4.0)):
        pl.put(cx + dx, y + dy, M('red', st, 0.8))


# ---- the picture

def paint(v):
    VIEW.clear()
    glass = WIN.glass()
    indoors.night_sky(v)
    sky_stars = indoors.stars(v, glass, 6 if not v.art else 12, seed=9, ymax=24)
    street = indoors.roofline(
        v, glass,
        houses=((3, 14, 40, 34, ((7, 42, 2, 2),)), (47, 60, 41, 35, ((49, 43, 1, 2), (56, 43, 2, 2)))),
        ground_y=46, pines=((16, 46, 12, 7), (45, 46, 10, 6)), dim=1.4)
    if v.art:
        wk.moon(v, 42, 11, 3.6)
    WIN.paint(v)
    indoors.sill(v, SILL_BACK, SILL_NOSE, 0, 63, ramp=FRAME, base=3.6)
    front = wk.Plane()
    inner = globe(front)
    for (x, y), p in front.px.items():
        v.base.put(x, y, p)
    indoors.contact_shadow(v, GX - 13, GX + 13, COLLAR_Y + 7, depth=1.0)
    indoors.contact_shadow(v, GX - 16, GX - 13, COLLAR_Y + 6, depth=0.8)
    wick = candle(v, CANDLE_X, CANDLE_BASE, CANDLE_H, ramp='red', base=5.0)
    sprig(v.base, 10, 16, 55)
    pinecone(v.base, 7, 58)
    indoors.contact_shadow(v, 7, 13, 59, depth=0.6)
    curtain(v, 0, 0, 63, 6, tie=(40, 3), folds=2.0)
    curtain(v, 63, 0, 63, 6, tie=(40, 3), folds=2.0)
    sky_glass = lambda x, y: (x, y) in glass and v.base.get(x, y) is None  # noqa: E731
    if v.art:
        frost(v, 12, 25, 1, -1, 7, sky_glass, seed=7)
        frost(v, 52, 25, -1, -1, 7, sky_glass, seed=8)
        paper_snowflake(v.base, 19, 12, FLAKE_BIG, 3)
        paper_snowflake(v.base, 28, 18, FLAKE_SMALL, 3)
        pts = garland(v.base, 1, 62, 1, swags=3, sag=3.0)
        bow(v.base, 21, 1)
        bow(v.base, 42, 1)
    VIEW.update(p for p in glass if v.base.get(*p) is None or v.base.get(*p) is street.get(p))
    # light: the candle on everything in the room, a faint warm fill from the room behind
    fx, fy = wick[0], wick[1] - 2
    v.lights.append(masked(wk.glow(fx, fy, 30, 3.8, GLOW), indoors_only))
    v.lights.append(masked(wk.glow(-6, 64, 34, 0.9), indoors_only))
    v.lights.append(masked(wk.glow(fx, CANDLE_BASE, 14, 2.2, GLOW, squash=1.8), on_sill))
    v.tints.append((masked(wk.glow(fx, fy, 20, 0.8, GLOW), indoors_only), wk.LAMPLIGHT))
    v.tints.append((wk.glow(fx, fy - 1, 5.5, 0.9, GLOW), wk.LAMPLIGHT))
    v.lights.append(village_light)
    # moving things
    flame = indoors.flame_frames(N, wick, FLICK, seed=2)
    v.anim('flame', flame, lit=False)
    v.anim('gleam', reflection_frames(N), role='light', lit=False)
    homes = pick_spots(inner, 18, seed=3)
    hidden = pick_spots(inner, 16, seed=4, avoid=homes, roofs=True)
    inside = swirl_frames(N, homes, hidden)
    v.anim('swirl', inside)
    fall = wk.snowfall(N, (WIN.x0, WIN.y0, WIN.x1, WIN.y1), 34 if not v.art else 48, seed=8, speed=1, sway=0.6,
                       calm_ok=v.art)
    fall = [{p: c for p, c in f.items() if p in VIEW} for f in fall]
    fall = wk.spaced(fall, [flame, inside])
    v.anim('snow', fall, lit=False)
    if v.art:
        v.anim('bulbs', bulbs(N, pts), role='light', lit=False)
        v.anim('stars', wk.twinkle(N, [p for p in sky_stars if p in VIEW][:8], seed=4), role='light', lit=False)


if __name__ == '__main__':
    wk.build(SLUG, paint, META, n=N, speed_ms=SPEED)
