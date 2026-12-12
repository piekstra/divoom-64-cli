"""space-station: Station Window, the first of Film III: Out There.

The picture. A quiet corner of a space station of our own design. A big round window in a thick
steel ring looks out on a blue and white planet, with bands of cloud, soft land of no real shape and
a thin glowing edge of air, and on the stars. Round it the wall is padded in cream and blue-grey, and
someone lives here: a trailing plant in a pot, a round warm lamp, a folded blanket and a book
held down by straps.

Face and art. The art version has the whole window in its wall. On the face the window is so large
that its ring runs off the top and the sides of the panel: the clock hangs in deep space, the planet
rises below it, and the room is along the foot.

The loop, 48 frames at 200 ms. The clouds turn slowly all the while, by one sixth of the planet a
loop, and the cloud pattern repeats six times round it, so the loop joins. A red enamel mug drifts in
from the left, turning in held poses, with a round drop of tea wobbling after it. As it crosses, the
sun comes round the planet's edge: a warm light runs along the rim and swells over the ring and the
wall, and the plant's leaves stir. The mug drifts out on the right and the light eases away.
"""
import functools
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outthere_kit as ok  # noqa: E402
from outthere_kit import N, ease, glaze, mix, ot, shine  # noqa: E402

SLUG = 'space-station'
FRAMES, SPEED, FOLDS = 48, 200, 6
META = {"title": "Station Window", "category": "creative",
        "description": "A blue planet turns past the round window of a space station, and a red mug floats by with its "
                       "drop of tea as the sun comes up. #space #scifi #pixelart"}

SUNLIGHT, EMBER, SUN = '#FFB868', '#FF8A3C', '#FFF8DC'
RED, RED_HI, RED_LIT, RED_LOW, RED_EDGE = '#D8352C', '#F4735A', '#BE2A2C', '#A01F28', '#4A0E1C'
ENAMEL, RIM_LIT, TEA, DROP, DROP_HI = '#FFF2DC', '#F2DCC2', '#7A3418', '#E8942C', '#FFC860'


class Place:
    """Where things are. wx, wy, inner, outer: the window; px, py, pr: the planet; sun: the place on
    the planet's edge where it comes up, in degrees."""

    def __init__(self, art):
        self.art = art
        if art:
            self.wx, self.wy, self.inner, self.outer = 31.5, 27.0, 21.2, 26.0
            self.px, self.py, self.pr, self.sun = 25.5, 37.0, 21.0, -45
            self.lamp, self.pot, self.bolts = (56, 8), (3, 3), 8
        else:
            self.wx, self.wy, self.inner, self.outer = 31.5, 17.0, 33.0, 38.0
            self.px, self.py, self.pr, self.sun = 25.0, 68.0, 37.0, -54
            self.lamp, self.pot, self.bolts = (57, 53), (2, 54), 10
        a = math.radians(self.sun)
        self.way = (math.cos(a), math.sin(a))

    def off(self, x, y):
        return math.hypot(x - self.wx, y - self.wy)


# ---- what is still

def padding(x, y, pl):
    """The wall: soft padded panels, cream and blue-grey by turns, with a dark seam between them."""
    xs, ys = ((-3, 17, 47, 67), (-4, 19, 37, 55, 70)) if pl.art else ((-6, 15, 47, 69), (-4, 41, 56, 72))
    i = max(j for j, v in enumerate(xs) if v <= x)
    j = max(m for m, v in enumerate(ys) if v <= y)
    left, right, top, foot = x - xs[i], xs[i + 1] - 1 - x, y - ys[j], ys[j + 1] - 1 - y
    ramp = 'ot_cream' if (i + j) % 2 == 0 else 'ot_slate'
    edge = min(left, right, top, foot)
    corner = min(left, right) + min(top, foot) <= 1
    step = 6.2 if ramp == 'ot_cream' else 4.6
    if edge == 0 or corner:
        return ramp, step - 3.0
    if top == 1 or left == 1:
        step += 0.9
    elif foot == 1 or right == 1:
        step -= 1.1
    return ramp, step


def lamplight(x, y, pl):
    d = math.hypot(x - pl.lamp[0], y - pl.lamp[1])
    return max(0.0, 1 - d / 26.0) ** 1.5


def lit(f, q, ramp, step, pl):
    """Put a material in lamplight."""
    warm = round(lamplight(*q, pl) * 12) / 12
    f[q] = mix(ot(ramp, step + 2.4 * warm), '#FFC070', 0.22 * warm)


def window_ring(f, pl):
    """The ring: a dark outer edge, a broad steel face, a bright inner lip, a dark seal."""
    for y in range(N):
        for x in range(N):
            d = pl.off(x, y)
            if not pl.inner <= d < pl.outer:
                continue
            facing = ((x - pl.wx) * 0.5 - (y - pl.wy) * 0.85) / d     # the light is above, to the right
            t = pl.outer - d
            if t < 1:
                step = 2.4 + 0.5 * facing
            elif d - pl.inner < 1:
                step = 1.6 - 0.6 * facing
            elif d - pl.inner < 2:
                step = 6.8 - 1.8 * facing
            else:
                step = 5.2 + 1.2 * facing
            lit(f, (x, y), 'ot_steel', step, pl)
    mid = (pl.inner + pl.outer) / 2 + 0.7
    for i in range(pl.bolts):
        a = 2 * math.pi * (i + 0.5) / pl.bolts
        bx, by = math.floor(pl.wx + mid * math.cos(a)), math.floor(pl.wy + mid * math.sin(a))
        for (dx, dy), step in {(0, 0): 9.2, (1, 0): 8.0, (0, 1): 7.4, (1, 1): 3.0}.items():
            if 0 <= bx + dx < N and 0 <= by + dy < N:
                lit(f, (bx + dx, by + dy), 'ot_steel', step, pl)


def lamp(f, pl):
    """A round frosted lamp on a short brass foot at the edge of the wall."""
    x, y = pl.lamp
    for i in range(3, 8):
        for j in (0, 1):
            ok.lay(f, {(x + i, y + j): ot('ot_brass', 6.5 - 2.5 * j)})
    for q in ok.disc(x, y, 9):
        f[q] = ot('ot_amber', 6.6)
    for q in ok.disc(x, y, 7):
        f[q] = ot('ot_amber', 8.4)
    for q in ok.disc(x, y, 5):
        f[q] = '#FFF6D0'
    for q in [(x + 4, y + j) for j in (-2, -1, 0, 1, 2)] + [(x + 5, y + j) for j in (-1, 0, 1)]:
        ok.lay(f, {q: ot('ot_brass', 5.2 - 0.6 * (q[1] - y))})


def blanket(f, x0, y0, w, h):
    """A folded blanket, seen at its folds, with a strap round it."""
    for y in range(h):
        for x in range(w):
            fold = y // 4
            if (x, y) in ((0, 0), (w - 1, 0)):
                continue
            step = (7.8, 6.8, 6.3, 4.0)[y % 4] - 0.5 * fold
            ramp = 'ot_amber'
            if w - 7 <= x <= w - 4:
                ramp, step = 'ot_cream', step + 1.2
            if x == 0 or x == w - 1:
                step -= 1.0
            ok.lay(f, {(x0 + x, y0 + y): ot(ramp, step)})
    for y in range(-1, h):
        ok.lay(f, {(x0 + 5, y0 + y): ot('ot_slate', 5.4), (x0 + 6, y0 + y): ot('ot_slate', 3.4)})


def book(f, x0, y0, w, h):
    """A closed book on its side, held down by an elastic."""
    for y in range(h):
        for x in range(w):
            c = ot('ot_leaf', 4.6 if y == 0 else 3.4)
            if 0 < y < h - 1 and x > 0:
                c = ot('ot_cream', 8.2 if y % 2 else 6.8)
            if x == 0 and y in (0, h - 1):
                continue
            ok.lay(f, {(x0 + x, y0 + y): c})
    for y in range(-1, h):
        ok.lay(f, {(x0 + w - 4, y0 + y): ot('ot_red', 5.6 if y < 1 else 4.6)})


def strap(f, x0, y0):
    """A loop of webbing that hangs from a plate on the wall, to hold on to."""
    rows = ['ppppp', 'qqqqq', '.a.b.', 'aa.bb', 'a...b', 'a...b', 'a...b', 'a...b', 'a...b', 'ab.bb', '.bbb.']
    shade = {(x + 1, y + 1): ot('ot_cream', 3.0) for x, y in ok.sprite(rows, dict.fromkeys('pqab', 1), x0, y0)}
    ok.lay(f, shade, ok.sprite(rows, {'p': ot('ot_steel', 8), 'q': ot('ot_steel', 5), 'a': ot('ot_ocean', 5.6),
                                      'b': ot('ot_ocean', 4.0)}, x0, y0))


def pot(f, pl):
    x0, y0 = pl.pot
    rows = ['bbbbbbbb', 'caaaaaad', '.caaaad.', '.caaaad.', '..cddd..']
    ok.lay(f, ok.sprite(rows, {'a': '#3E8C94', 'b': '#8CCCC4', 'c': '#62B0AE', 'd': '#245C6C'}, x0, y0))


def still(pl):
    f = ok.ground([(0, '#070B22'), (20, '#0A112E'), (40, '#111C44'), (63, '#15234E')])
    def avoid(x, y):
        return pl.off(x, y) > pl.inner - 1.5 or math.hypot(x - pl.px, y - pl.py) < pl.pr + 3 or \
            (not pl.art and 8 <= x <= 56 and y <= 29)
    ok.stars(f, 22, seed=8 if pl.art else 4, avoid=avoid, apart=4)
    return f


def room(pl):
    """Everything inside the station that stands still, as pixels to lay over the view."""
    f = {}
    for y in range(N):
        for x in range(N):
            if pl.off(x, y) >= pl.outer:
                ramp, step = padding(x, y, pl)
                below = pl.off(x + 0.6, y - 1.4)        # the ring's shadow on the padding
                lit(f, (x, y), ramp, step - (1.6 if below < pl.outer + 0.6 else 0), pl)
    window_ring(f, pl)
    if pl.art:
        blanket(f, 7, 55, 20, 9)
        book(f, 37, 58, 16, 6)
        strap(f, 57, 40)
    else:
        blanket(f, 16, 57, 18, 7)
        book(f, 37, 58, 12, 6)
    lamp(f, pl)
    return f


# ---- the planet

@functools.lru_cache(maxsize=None)
def skin(lon, lat):
    """Deep and shallow sea, soft land of our own, and bands of cloud, the same every sixth of the way round."""
    c = mix('#1C5CB0', '#3E96D4', ok.wrapped(lon, lat, FOLDS, 2, 3.0, 2, 11))
    land = ease((ok.wrapped(lon, lat, FOLDS, 2, 3.2, 2, 5) - 0.56) / 0.08)
    c = mix(c, mix('#CC8C5C', '#ECC488', ok.wrapped(lon, lat, FOLDS, 3, 6.0, 1, 23)), 0.9 * land)
    bend = lat + 0.07 * math.sin(FOLDS * lon + 5 * lat) + 0.03 * math.sin(2 * FOLDS * lon + 2)
    cloud = ok.wrapped(lon, bend, FOLDS, 2, 8.0, 2, 31) + 0.09 * math.cos(9 * lat)
    return mix(c, '#F2F8FA', 0.94 * ease((cloud - 0.47) / 0.17))


def sunrise(k):
    """The sun's story: 0 behind the planet, 1 clear of its edge."""
    return ok.swell(k, 11, 23, 28, 42)


def planet(f, pl, k):
    g = sunrise(k)
    # the sun, behind the planet's edge and then just clear of it
    out = pl.pr - 3.2 + 5.0 * g
    sx, sy = pl.px + out * pl.way[0], pl.py + out * pl.way[1]
    ok.air(f, pl.px, pl.py, pl.pr, '#6CC4F4', 0.75, 4.0)
    spots = ok.ball(pl.px, pl.py, pl.pr, sun=(0.62, -0.62, 0.62), roll=18, pitch=24 if pl.art else 34,
                    turn=ok.turn_of(k, FRAMES, FOLDS), dusk=0.5)
    ok.paint_ball(f, spots, skin, night='#0A1238', dark=0.86)
    for q, (_, _, day, part) in spots.items():
        d = math.hypot(q[0] - pl.px, q[1] - pl.py)
        near = ((q[0] - pl.px) * pl.way[0] + (q[1] - pl.py) * pl.way[1]) / max(d, 1)
        glaze(f, q, '#A8E4FC', 0.7 * max(0.0, 1 - (pl.pr - d) / 2.6) * (0.35 + 0.65 * day) * part)
        glaze(f, q, '#FFD090', g * 0.9 * ease((near - 0.35) / 0.6) * max(0.0, 1 - (pl.pr - d) / 3.4))
    for y in range(N):
        fade = 1.0 if pl.art else ease((y - 27) / 4)
        for x in range(N):
            d = math.hypot(x - sx, y - sy)
            if d < 15:
                shine(f, (x, y), EMBER, fade * g * 0.75 * (1 - d / 15) ** 1.7, 1.0)
            if d < 8:
                shine(f, (x, y), SUNLIGHT, fade * g * 0.8 * (1 - d / 8) ** 1.5, 1.0)
            if d < 4:       # the disc itself, where the planet does not hide it
                hidden = max(0.0, min(1.0, pl.pr + 0.5 - math.hypot(x - pl.px, y - pl.py)))
                glaze(f, (x, y), SUN, ease(g * 2.5) * max(0.0, min(1.0, 3.4 - d)) * (1 - 0.8 * hidden))


# ---- the room's light, the plant, the mug

def warm(f, pl, k, px):
    """The sunlight that comes in and swells over the ring and the wall, most on the side it faces."""
    g = round(sunrise(k) * 12) / 12
    if not g:
        return
    for x, y in px:
        if not pl.art and y < 34:
            fade = ease((y - 27) / 7)
        else:
            fade = 1.0
        d = pl.off(x, y)
        faces = 0.5 - 0.5 * ((x - pl.wx) * pl.way[0] + (y - pl.wy) * pl.way[1]) / d
        shine(f, (x, y), SUNLIGHT, fade * g * (0.2 + 0.5 * faces) * max(0.35, 1 - (d - pl.inner) / 34), 0.14)


# a vine: its stem's points, then its leaves as (x, y, which way: -1 left, 1 right, 0 up)
VINES = {True: [([(6, 4), (4, 9), (3, 16), (4, 24), (2, 32), (3, 41)],
                 [(3, 10, -1), (4, 13, 1), (2, 17, -1), (4, 20, 1), (3, 25, -1), (4, 29, 1), (1, 34, -1), (3, 37, 1), (3, 42, 0)]),
                ([(8, 3), (12, 6), (13, 12), (11, 17)], [(12, 5, 1), (13, 9, -1), (14, 12, 1), (11, 16, -1), (11, 19, 0)]),
                ([(7, 3), (9, 0)], [(9, 1, 1), (4, 1, -1)])],
         False: [([(5, 54), (4, 49), (2, 44), (3, 38)], [(4, 50, 1), (3, 47, -1), (2, 43, 1), (2, 40, -1), (3, 36, 0)]),
                 ([(7, 54), (9, 50), (12, 49), (14, 52), (14, 57)], [(9, 50, -1), (11, 48, 1), (14, 51, 1), (14, 55, -1), (14, 58, 1)]),
                 ([(6, 54), (7, 51)], [(7, 51, 0)])]}
LEAVES = {-1: ['.aab', 'aabb', '.cc.'], 1: ['baa.', 'bbaa', '.cc.'], 0: ['.a.', 'aab', 'bbc', '.c.']}
STIR = [(0, 0), (19, 1), (26, 0), (33, 1), (39, 0)]


def plant(f, pl, k):
    ink = {'a': ot('ot_leaf', 7.4), 'b': ot('ot_leaf', 5.6), 'c': ot('ot_leaf', 3.4)}
    for i, (stem, leaves) in enumerate(VINES[pl.art]):
        pts = [(math.floor(x + 0.5), math.floor(y + 0.5)) for x, y in ok.curve(stem, 10)]
        ok.lay(f, {q: ot('ot_leaf', 3.2) for q in pts})
        for j, (x, y, way) in enumerate(leaves):
            move = ok.held(max(0, k - 2 * ((i + j) % 2)), STIR) if j else 0
            rows = LEAVES[way]
            x0 = x - 3 if way < 0 else x if way > 0 else x - 1
            ok.lay(f, ok.sprite(rows, ink, x0 + (move if way == 0 else 0), y - 1 - (move if way else 0)))


def mug_shape(u, v):
    """A plain enamel mug, its mouth a little towards us; the light is on its right."""
    mouth = (u / 5.6) ** 2 + ((v + 4.6) / 2.2) ** 2
    if mouth <= 1:
        return TEA if (u / 4.2) ** 2 + ((v + 4.4) / 1.25) ** 2 <= 1 else ENAMEL
    if abs(u) <= 5.1 and -4.6 < v <= 5.4 and abs(u) + v < 9.2:
        return RED_HI if 1.6 < u <= 3.6 and -1.6 < v < 3.2 else RED_LOW if u < -3.0 or v > 4.4 else RED
    if 5.0 < u <= 9.9 and abs(v - 0.2) <= 3.6 and u + abs(v - 0.2) < 12.1:     # the handle
        return RED if v < 1.8 else RED_LOW
    return None


@functools.lru_cache(maxsize=None)
def mug_pose(angle):
    """The mug at an angle, round (0, 0): each pixel takes what most of it shows, so that edges are clean."""
    votes = {}
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            for q, c in ok.turned(i / 3, j / 3, angle, mug_shape, 12).items():
                votes.setdefault(q, []).append(c)
    px = {q: max(sorted(set(cs)), key=cs.count) for q, cs in votes.items() if len(cs) >= 5}
    beside = ((1, 0), (-1, 0), (0, 1), (0, -1))
    px = {(a, b): c for (a, b), c in px.items() if sum((a + i, b + j) in px for i, j in beside) > 1}    # no burrs
    edge = {(a + i, b + j): RED_EDGE for a, b in px for i, j in beside if (a + i, b + j) not in px}
    # the edge that leads is the lit one: a dark line there would dip under the red for a single frame
    for a, b in edge:
        inside = px.get((a - 1, b)) or px.get((a - 1, b - 1))
        if inside:
            edge[(a, b)] = RIM_LIT if inside == ENAMEL else RED_LIT
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    for q in ok.disc(math.floor(6.9 * c + 0.5), math.floor(0.2 - 6.9 * s + 0.5), 3):
        px[q] = 'hole'
    return {**edge, **px}


TURNS = [(0, 27), (13, 14), (20, 0), (27, -14), (34, -27)]


def mug_at(k, pl):
    """The mug's middle at frame k: quick at the sides, slower as it crosses the window."""
    u = (k - 3) / 41.0
    if not 0 <= u <= 1:
        return None
    x = -10 + 84 * (u + 0.055 * math.sin(2 * math.pi * u))
    y = (41.0 if pl.art else 45.7) - 2.0 * math.sin(math.pi * u)
    return x, y


def mug(f, pl, k):
    at = mug_at(k, pl)
    if not at:
        return
    x, y = math.floor(at[0] + 0.5), math.floor(at[1] + 0.5)
    for (a, b), c in mug_pose(ok.held(k, TURNS)).items():
        if c == 'hole':     # the view through the handle, held near the red's own tone so that it does not blink past
            q = (x + a, y + b)
            if q in f:
                was, pale = (sum(w * v for w, v in zip((0.299, 0.587, 0.114), ok.rgb(h))) for h in (f[q], '#86A0CC'))
                f[q] = mix('#000000', f[q], 108 / was) if was > 108 else mix(f[q], '#86A0CC', (108 - was) / (pale - was))
        else:
            ok.lay(f, {(x + a, y + b): c})
    # the tea: a round drop that follows a moment later, long and then wide as it wobbles
    late = mug_at(max(3, k - 1.5), pl)
    w = 0.45 * math.sin(2 * math.pi * k / 12)
    cx, cy = late[0] + 0.6, late[1] - 11.8
    for b in range(math.floor(cy - 5), math.ceil(cy + 6)):
        for a in range(math.floor(cx - 5), math.ceil(cx + 6)):
            d = math.hypot((a - cx) / (2.7 + w), (b - cy) / (2.7 - w))
            glaze(f, (a, b), '#A8501C' if b > cy + 1 else DROP, max(0.0, min(1.0, (1.2 - d) * 2.5)))
    hx, hy = math.floor(cx + 0.5), math.floor(cy + 0.5) - 1
    ok.lay(f, {(hx, hy): DROP_HI, (hx + 1, hy): DROP_HI})


PLACES = {art: Place(art) for art in (False, True)}
VIEWS = {art: still(p) for art, p in PLACES.items()}
ROOMS = {art: room(p) for art, p in PLACES.items()}


def frame(k, art):
    pl, f = PLACES[art], dict(VIEWS[art])
    planet(f, pl, k)
    f.update(ROOMS[art])
    plant(f, pl, k)
    pot(f, pl)
    warm(f, pl, k, ROOMS[art])
    mug(f, pl, k)
    return f


if __name__ == '__main__':
    problems, code = ok.build(SLUG, frame, META, ground='dark', n=FRAMES, speed_ms=SPEED,
                              keep=(RED, RED_HI, RED_LIT, RED_LOW, RED_EDGE, ENAMEL, RIM_LIT, TEA, DROP, DROP_HI))
    for version in ('face', 'art'):
        ok.key_frames(SLUG, (0, 8, 13, 18, 24, 30, 36, 42), version)
        ok.every_frame(SLUG, version)
    ok.panel_view(SLUG, (0, 24, 36))
    ok.finish(problems, code)
