"""biplane-loop: Biplane Loop, a stunt-flying game of our own. A chubby red and cream biplane, its pilot in goggles
and a streaming yellow scarf, draws a heart of white smoke in a high summer sky over a quilt of farm fields: wheat,
hay, grass and lavender, with a lane, a red barn, a pond, hay bales and trees in the light of late afternoon.

The story, once a loop: it comes in from the right, climbs to where the notch of the heart will be and turns its smoke
on. It goes over the left side, down to the point, up the right side and back into the notch, always
turning the same way, so that it is upright over both tops and on its back at the point. It flies off to the left,
rocking its nose. The heart hangs, then widens, thins and drifts away. In the art version a score line says STUNT, with +100
as the heart closes. On the face nothing changes at x 10-54 above row 28: the aeroplane and the heart are smaller and lower.

How it is drawn. The aeroplane is made of parts (Model): bars with round ends, each placed along and across its
length, so plane() can print it at any of 16 headings with clean edges and with the light always from the
upper left. It is seen from the side, where the wings lie along the body, so that no pose makes a cross. Between the wings
no dark line is drawn, and the sky shows through. `biplane_loop.py poses` prints every heading.

How it is kept calm. The aeroplane moves and turns on even frames only, so every pose lasts two frames; the propeller is a
still, pale disc; the smoke comes once to a pixel and fades from it once."""
import functools
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageSequence  # noqa: E402
import games_kit as gk  # noqa: E402
from games_kit import C, N, DESIGNS, contrast, mix, rgb, near_calm, noise, outlined, stops_colour, text  # noqa: E402

SLUG = 'biplane-loop'
FRAMES = 48
SPEED = 200
META = {"title": "Biplane Loop", "category": "creative",
        "description": "A little red biplane loops over summer farm fields, its smoke trail drawing a heart in the sky. "
                       "#biplane #heart #pixelart"}
TEXT = ('#0A1840', '#5C0A38')                        # the series' daytime pair: the clock navy, the date plum
MIN_TEXT_CONTRAST = 4.5

INK = '#2C1636'
RED = ('#FF7A5C', '#EC3838', '#B01E40')              # light, middle, shade
CREAM = ('#FFFDF0', '#FFEDC8', '#E0B48C')
SKIN = ('#FFD8B0', '#F4B88C', '#CC8464')
CAP = ('#A86838', '#7C4628', '#54301F')
SCARF = ('#FFE878', '#FFC62C', '#E0901C')
TYRE = ('#5C4A68', '#3C2C48', '#3C2C48')
STEEL = ('#FFF6D8', '#F0C860', '#C08838')
LENS, GLINT = '#2C6C94', '#C8F4FF'


# ---- the aeroplane, drawn from its parts at any of 16 headings

def bar(u, v, ua, va, ub, vb, ra, rb=None):
    """How far (u, v) is outside a rounded bar from a to b, ra thick at a and rb at b."""
    rb = ra if rb is None else rb
    du, dv = ub - ua, vb - va
    t = max(0, min(1, ((u - ua) * du + (v - va) * dv) / (du * du + dv * dv or 1)))
    return math.hypot(u - ua - t * du, v - va - t * dv) - (ra + (rb - ra) * t)


class Model:
    def __init__(self, big):
        self.big = big
        if big:                                      # each part: its tones, its shape, and whether a dark line edges it
            self.parts = [
                ('wheel2', TYRE, lambda u, v: bar(u, v, 5.4, -6.6, 5.4, -6.6, 1.7), False),
                ('fin', RED, lambda u, v: bar(u, v, -9.2, 1, -11.2, 4.4, 2.0, 1.3), False),
                ('body', RED, lambda u, v: bar(u, v, 4.0, 0, -10.4, .9, 3.7, 1.2), False),
                ('cowl', CREAM, lambda u, v: max(bar(u, v, 4.0, 0, 5.0, 0, 3.7, 3.6), 5.4 - u), False),
                ('tail', CREAM, lambda u, v: bar(u, v, -12.0, .7, -9.0, .7, .95), False),
                ('low', CREAM, lambda u, v: bar(u, v, -4.0, -3.6, 4.6, -3.6, 1.15), True),
                ('wheel', TYRE, lambda u, v: bar(u, v, 2.0, -6.8, 2.0, -6.8, 2.1), True),
                ('strut', CAP, lambda u, v: min(bar(u, v, .4, 3, .0, 8, .5), bar(u, v, 5.0, 3, 5.6, 8, .5)), False),
                ('top', CREAM, lambda u, v: bar(u, v, -1.4, 8.4, 7.4, 8.4, 1.4), False),
            ]
            self.head, self.r, self.wheel = (-4.9, 5.7), 2.75, (2.0, -6.8, .8)
            self.disc, self.nose, self.reach = 10.6, 9.4, 6.6
            self.scarf = [(-7.2, 5.0), (-9.6, 7.4), (-12.0, 7.4), (-14.4, 8.6)]
            self.gap = (-2, 7.6), (3.6, 7.2)
        else:
            self.parts = [
                ('fin', RED, lambda u, v: bar(u, v, -6.2, 1, -7.2, 2.6, 1.1, .8), False),
                ('body', RED, lambda u, v: bar(u, v, 2.9, -.2, -6.8, .4, 2.5, .8), False),
                ('cowl', CREAM, lambda u, v: max(bar(u, v, 2.9, -.2, 3.6, -.2, 2.5, 2.4), 3.8 - u), False),
                ('low', CREAM[:1] * 3, lambda u, v: bar(u, v, -2.8, -2.9, 2.4, -2.9, .8), False),
                ('strut', CAP, lambda u, v: min(bar(u, v, .2, 2, .2, 5.2, .5), bar(u, v, 4.0, 1.8, 4.0, 5.2, .5)), False),
                ('top', CREAM[:2] + CREAM[1:2], lambda u, v: bar(u, v, -1.0, 5.9, 4.9, 5.9, 1.05), False),
            ]
            self.head, self.r, self.wheel = (-3.6, 4.0), 2.0, (1.4, -4.9, 0)
            self.disc, self.nose, self.reach = 7.6, 6.2, 4.6
            self.scarf = [(-5.4, 3.8), (-7.8, 5.2), (-9.8, 5.2)]
            self.gap = (-1.2, 5.4), (2.2, 5.0)


MODELS = {big: Model(big) for big in (False, True)}


@functools.lru_cache(maxsize=None)
def plane(big, way, side, flutter=0):
    """The aeroplane heading `way` sixteenths of a turn (0: right, 4: up), from its middle. side: 1 where its
    top is to the left of the way it goes, -1 to the right. Light falls from the upper left whichever way it lies.
    Returns (the disc of the propeller, the aeroplane)."""
    m = MODELS[big]
    a = way * math.pi / 8
    fu, fv = (math.cos(a), -math.sin(a)), (-side * math.sin(a), -side * math.cos(a))

    def out(u, v):
        return u * fu[0] + v * fv[0], u * fu[1] + v * fv[1]
    span = range(-18, 19)
    where = {(x, y): (x * fu[0] + y * fu[1], x * fv[0] + y * fv[1]) for x in span for y in span}
    fig = {}
    if not big:                                      # so small a wheel is set on the pixels, to be round in every pose
        x, y = (round(q) for q in out(*m.wheel[:2]))
        fig = {(x + i, y + j): TYRE[0 if i + j < 0 else 1] for i in (-1, 0, 1) for j in (-1, 0, 1)}
        fig[(x, y)] = CREAM[2]

    def lay(tones, inside):
        px = {q for q, (u, v) in where.items() if inside(u, v)}
        for x, y in px:
            lit = (x, y - 1) not in px or (x - 1, y) not in px and (x, y - 2) not in px
            dark = (x, y + 1) not in px or (x + 1, y) not in px and (x, y + 2) not in px
            fig[(x, y)] = tones[0 if lit and not dark else 2 if dark and not lit else 1]
        return px

    s = [(u, v + (1 if flutter else -1) * (.8 if big else .4) * (i % 2) * (i > 0)) for i, (u, v) in enumerate(m.scarf)]
    w = .95 if big else .6
    scarf = [lambda u, v, p=p, q=q: bar(u, v, *p, *q, w) <= 0 for p, q in zip(s, s[1:])]
    lay(SCARF, lambda u, v: any(f(u, v) for f in scarf))
    for name, tones, f, edged in m.parts:
        if name == 'low':                            # the pilot sits in the body, behind the wings
            hu, hv = m.head
            lay(CAP, lambda u, v: math.hypot(u - hu, v - hv) <= m.r)
            face = {q for q, (u, v) in where.items() if math.hypot(u - hu, v - hv) <= m.r and
                    (v - hv) < (.9 if big else .6) and u > hu - (1.4 if big else .8)}
            for q in face:
                fig[q] = SKIN[0]
            for i, du in enumerate((-.5, 1.7) if big else (0, 1.3)):
                x, y = out(hu + du, hv + .2)
                cells = [(math.floor(x + dx), math.floor(y + dy)) for dx in (0, 1) for dy in (0, 1)] if big else [(round(x), round(y))]
                for q in cells:
                    fig[q] = LENS
                if big:
                    fig[min(cells)] = GLINT
        if edged:
            fig.update({q: INK for q, (u, v) in where.items() if 0 < f(u, v) <= .9 and q in fig})
        lay(tones, lambda u, v: f(u, v) <= 0)
        if name == 'wheel':
            for q, (u, v) in where.items():
                if math.hypot(u - m.wheel[0], v - m.wheel[1]) <= m.wheel[2]:
                    fig[q] = CREAM[1]
    lay(STEEL, lambda u, v: bar(u, v, m.nose - .6, 0, m.nose, 0, 1.2 if big else .8) <= 0)
    (ua, ub), (va, vb) = m.gap                       # no dark line in the gap under the upper wing: the sky shows
    fig = {q: c for q, c in outlined(fig, INK).items()
           if q in fig or not (ua <= where.get(q, (99, 0))[0] <= ub and va <= where.get(q, (99, 0))[1] <= vb)}
    disc = {q: 1 - (abs(v) / m.reach) ** 3 * .4 for q, (u, v) in where.items()
            if abs(u - m.disc) <= (1.0 if big else .75) and abs(v) <= m.reach and q not in fig}
    return disc, fig


# ---- the flight: in from the right, round the heart against the clock from its notch, out to the left

START, NOTCH, DONE, GONE = 0, 8, 30, 38              # frames: in sight, smoke on, the heart closed, out of sight
FADE, CLEAR = 41, 50                                 # the smoke begins to go, and is gone (two frames into the next loop)
STEP = .25                                           # px between the points of the path


class Plan:
    def __init__(self, art):
        self.art = art
        self.horizon = 47 if art else 57
        self.cx, self.top, wide, tall = (32, 15, 30, 26.5) if art else (32, 37, 21, 16)
        self.thick, self.lag = (2.5, 10) if art else (1.75, 6)     # the smoke's half width; how far back it comes out
        n = 4000
        heart = []
        for i in range(n + 1):
            t = -2 * math.pi * i / n
            h = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
            heart.append((self.cx + wide / 2 * math.sin(t) ** 3, self.top + (11.92 - h) * tall / 28.92))
        x, y = heart[0]
        far, low = (46, 15) if art else (42, 6)
        enter = curve((x + far, y + low), (x + far * .5, y + low * .9), (x + 7, y + 7), (x, y))
        leave = curve((x, y), (x - 5, y + (13 if art else 7)), (x - far * .55, y + low * .9), (x - far - 2, y + low * .55))
        self.enter, self.heart, self.leave = even(enter), even(heart), even(leave)
        self.length = len(self.heart) * STEP

    def spot(self, k):
        """The middle of the aeroplane at frame k, or None where it is out of sight."""
        k -= k % 2                                   # it moves and turns on even frames only
        if not START <= k < GONE:
            return None
        path, u = ((self.enter, (k - START) / (NOTCH - START)) if k < NOTCH else
                   (self.heart, (k - NOTCH) / (DONE - NOTCH)) if k < DONE else
                   (self.leave, (k - DONE) / (GONE - DONE)))
        return path[min(len(path) - 1, round(u * (len(path) - 1)))]


def curve(a, b, c, d, n=400):
    return [tuple((1 - t) ** 3 * p + 3 * (1 - t) ** 2 * t * q + 3 * (1 - t) * t * t * r + t ** 3 * s
                  for p, q, r, s in zip(a, b, c, d)) for t in (i / n for i in range(n + 1))]


def even(points):
    """The same path with its points STEP apart."""
    out, left = [points[0]], STEP
    for (xa, ya), (xb, yb) in zip(points, points[1:]):
        d = math.hypot(xb - xa, yb - ya)
        while left <= d:
            xa, ya = xa + (xb - xa) * left / d, ya + (yb - ya) * left / d
            d -= left
            left = STEP
            out.append((xa, ya))
        left -= d
    return out


# The heading of the aeroplane for each pair of frames from 0, in sixteenths of a turn (0 right, 4 up, 8 left, 12 down).
# As it leaves it rocks its nose down and up, for goodbye.
WAYS = [8, 7, 7, 6,   5, 7, 9, 11, 12, 13, 14, 1, 3, 4, 5,   8, 9, 7, 8, 8, 8, 8, 8, 8]


# ---- the smoke

SMOKE = ('#FFFFFF', '#FFEFF3', '#FBD5E0', '#F0B4CA')


def soft(x, y, seed=0, scale=5):
    """Slow noise, 0..1."""
    gx, gy = x / scale, y / scale
    a, b = math.floor(gx), math.floor(gy)
    fx, fy = gx - a, gy - b
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    return sum(noise(a + i, b + j, seed) * (fx if i else 1 - fx) * (fy if j else 1 - fy) for i in (0, 1) for j in (0, 1))


def smoke(plan, k):
    """The trail in frame k: {(x, y): (colour, how solid)}. Round puffs along the path, each swelling as it comes out
    and staying; then all of it widens, thins and drifts off together."""
    if k < CLEAR - FRAMES:
        k += FRAMES
    flown = plan.length * (k - k % 2 - NOTCH) / (DONE - NOTCH) - plan.lag
    gone = max(0, (k - FADE + 1) / (CLEAR - FADE))
    if flown <= 0 or gone >= 1:
        return {}
    puffs = []
    gap = plan.thick * 1.2
    count = round(plan.length / gap)
    for i in range(count):
        at = plan.length * i / count
        age = (flown - at) / (plan.length / (DONE - NOTCH))            # frames since it came out
        if age <= 0:
            continue
        x, y = plan.heart[min(len(plan.heart) - 1, round(at / STEP))]
        r = plan.thick * (.88 + .34 * noise(i, 3, 5)) * min(1, .62 + .19 * age) * (1 + .55 * gone)
        puffs.append((x + (4 if plan.art else 2.5) * gone, y - 1.5 * gone, r))
    out = {}
    for y in range(N):
        for x in range(N):
            near = [(math.hypot(x - px, y - py) - r, x - px, y - py, r) for px, py, r in puffs
                    if abs(x - px) < r + 2 and abs(y - py) < r + 2]
            if not near or min(near)[0] > .5:
                continue
            out_by = min(near)[0]
            ws = [math.exp(-(d - out_by) / .5) for d, _, _, _ in near]
            shade = sum(w * (.5 * dx + .85 * dy) / r for w, (_, dx, dy, r) in zip(ws, near)) / sum(ws)
            solid = 1 if out_by <= 0 else .6
            if gone:
                solid = min(solid, 1.15 * solid * (1 - gone) ** .9 - .5 * gone * soft(x, y, 7, 4))
                solid = round(solid * 8) / 8
                if solid <= 0:
                    continue
            out[(x, y)] = (SMOKE[0 if shade < .12 else 1 if shade < .42 else 2 if shade < .72 else 3], solid)
    return out


# ---- the land and the sky

def sky(plan, y):
    h = plan.horizon
    return stops_colour([(0, '#68B8EE'), (round(h * .62), '#86CAF2'), (h - 7, '#AEDAEE'), (h - 1, '#FCE2BC')], y)


CLOUD = ('#F4F8FA', '#DCEEF6', '#C4E2F2')


def cloud(d, blobs, foot):
    px = {(x, y) for x in range(N) for y in range(foot + 1) for cx, cy, r in blobs if math.hypot(x - cx, (y - cy) * 1.25) <= r}
    for x, y in px:
        if (x, y) in d:
            d[(x, y)] = CLOUD[0 if (x, y - 2) not in px else 2 if y >= foot - 1 and (x, y - 3) in px else 1]


GOLD, STRAW, GREEN, LIME, MOSS, LILAC = ('#F2C450', '#E4AC40'), ('#F8DE90', '#EEC874'), ('#86C858', '#74B84E'), \
    ('#B0DA68', '#9ECC58'), ('#5CA850', '#4E9848'), ('#B898E0', '#9A7CCC')
HEDGE, LEAF = '#3E8448', ('#7CC058', '#4C9848', '#2E6C44')


def land(plan, d):
    """A quilt of fields running away to the horizon: rows of them, each row its own widths, hedges between."""
    h, art = plan.horizon, plan.art
    rows = ([(0, 2, 0, 9, [GREEN, GOLD, LIME, LILAC, STRAW, MOSS, GOLD, GREEN]),
             (2, 5, 4, 13, [LILAC, LIME, GOLD, GREEN, STRAW, LILAC, LIME]),
             (5, 10, -3, 19, [GOLD, GREEN, STRAW, LILAC, LIME]),
             (10, 18, 7, 27, [GREEN, LILAC, GOLD, LIME])] if art else
            [(0, 1, 2, 11, [LIME, GOLD, GREEN, LILAC, STRAW, MOSS, GOLD]),
             (1, 3, -2, 17, [GOLD, LILAC, LIME, STRAW, GREEN]),
             (3, 9, 5, 25, [GREEN, GOLD, LILAC, LIME])])
    vx, vy = 34, h - 7

    def field(x, y):
        yy = y - h - (1.2 if art else .8) * math.sin(x * .055 + .6) * min(1, (y - h) / 5)
        for j, (a, b, off, wide, tones) in enumerate(rows):
            if yy < b or j == len(rows) - 1:
                mid = h + (a + b) / 2 - vy
                at = (x - vx) * mid / (y - vy) + vx - off
                i = math.floor(at / wide)
                return j, i, tones[i % len(tones)], at % wide, wide
    for y in range(h, N):
        for x in range(N):
            j, i, tones, at, wide = field(x, y)
            c = tones[0]
            if j and tones is not MOSS:
                n = (3, 4, 5, 6)[j]                  # rows of corn, hay or lavender
                c = tones[int(at / n * 2) % 2] if j > 1 else c
            c = mix(c, '#CFE4E4', max(0, .42 - .07 * (y - h)))
            if j and (field(x, y - 1)[0] != j or (j > 1 and field(x - 1, y)[1] != i and field(x - 1, y)[0] == j)):
                c = mix(HEDGE, c, (.5, .45, .2, 0)[j])
            d[(x, y)] = c
    for x in range(N):                               # blue hills at the edge of it all
        t = h - 1 - round(1.1 + 1.1 * math.sin(x * .13 + 1) + .7 * math.sin(x * .31))
        for y in range(t, h):
            d[(x, y)] = '#A4CCD8' if y == t else '#94C0C4'


def tree(d, x, y, r):
    for j in range(-r, r + 1):
        for i in range(-r, r + 1):
            if math.hypot(i, j) <= r + .2 and (x + i, y + j) in d:
                s = i + j
                d[(x + i, y + j)] = LEAF[0 if s < -r * .4 else 2 if s > r * .6 else 1]
    for i in range(r, 2 * r + 1):
        if (x + i, y + r) in d:
            d[(x + i, y + r)] = mix(d[(x + i, y + r)], '#3C5C50', .4)


BARN = ['..ggggggg..',
        '.gGGGGGGGg.',
        'gGGGGGGGGGg',
        'rrrrrrRRRRR',
        'rrwwwrRRRRR',
        'rrwkwrRRwRR',
        'rrwkwrRRRRR']
BARN_PAL = {'g': '#F6E2D4', 'G': '#C49CA0', 'r': '#EC4C40', 'R': '#B42C40', 'w': '#FFF0D8', 'k': '#54203C'}
SMALL_BARN = ['.gggggg.', 'gGGGGGGg', 'rrrrRRRR', 'rrkrRRRR', 'rrkrRRRR']


def lane(d, points, wide):
    """A pale lane, wider as it comes nearer."""
    for (xa, ya), (xb, yb) in zip(points, points[1:]):
        for i in range(41):
            x, y = xa + (xb - xa) * i / 40, ya + (yb - ya) * i / 40
            w = wide(y)
            for q in range(math.floor(x - w / 2 + .5), math.floor(x + w / 2 + .5) + (w < 1)):
                if (q, round(y)) in d:
                    d[(q, round(y))] = '#FBE9C6'


def still(plan):
    d = {(x, y): sky(plan, y) for y in range(N) for x in range(N)}
    h = plan.horizon
    if plan.art:
        cloud(d, [(-1, h - 6, 4), (4, h - 8, 4.2), (9, h - 6, 3)], h - 5)
        cloud(d, [(54, h - 17, 2.8), (59, h - 18, 4), (64, h - 17, 3.4)], h - 15)
    else:
        cloud(d, [(-1, h - 11, 3.4), (4, h - 13, 4), (9, h - 11, 2.6)], h - 10)
        cloud(d, [(55, h - 17, 2.6), (60, h - 19, 4), (65, h - 18, 3)], h - 16)
    land(plan, d)
    if plan.art:
        lane(d, [(25, 64), (28, 60), (36, 57), (44, 55), (41, 52), (34, 50), (33, 48)], lambda y: max(.6, (y - 45) * .16))
        for x, y in ((7, 59), (8, 59), (9, 59), (10, 59), (6, 60), (7, 60), (8, 60), (9, 60), (10, 60), (11, 60), (12, 60),
                     (6, 61), (7, 61), (8, 61), (9, 61), (10, 61), (11, 61), (8, 62), (9, 62), (10, 62)):
            d[(x, y)] = '#BDEBF6' if (x + 2 * y) % 11 < 2 else '#58B4DC' if y < 62 else '#3C94C8'
        d.update({q: c for q, c in gk.at(gk.sprite(BARN, BARN_PAL), 47, 51).items() if q in d})
        for x, y in ((39, 53), (34, 54), (12, 55), (6, 54)):
            for q, c in (((x, y), '#FFF0B0'), ((x + 1, y), '#F0B840'), ((x, y + 1), '#D8982C'), ((x + 1, y + 1), '#A8702C')):
                if q in d:
                    d[q] = c
        for x, y, r in ((60, 56, 2), (62, 60, 3), (2, 57, 2), (15, 57, 2), (44, 51, 1), (17, 52, 1), (3, 51, 1), (57, 50, 1), (27, 53, 1)):
            tree(d, x, y, r)
    else:
        lane(d, [(24, 64), (30, 61), (38, 59), (36, 57), (32, 55)], lambda y: max(.6, (y - 52) * .16))
        for x, y in ((5, 60), (6, 60), (7, 60), (8, 60), (4, 61), (5, 61), (6, 61), (7, 61), (8, 61), (9, 61), (6, 62), (7, 62), (8, 62)):
            d[(x, y)] = '#BDEBF6' if (x, y) in ((6, 60), (7, 60), (5, 61)) else '#58B4DC'
        d.update({q: c for q, c in gk.at(gk.sprite(SMALL_BARN, BARN_PAL), 47, 57).items() if q in d})
        for x, y in ((27, 61), (34, 62)):
            for q, c in (((x, y), '#FFF0B0'), ((x + 1, y), '#F0B840'), ((x, y + 1), '#D8982C'), ((x + 1, y + 1), '#A8702C')):
                d[q] = c
        for x, y, r in ((60, 60, 2), (13, 59, 1), (1, 58, 1), (44, 57, 1), (20, 57, 1)):
            tree(d, x, y, r)
    return d


def shadow(plan, d, k):
    """A cloud's shadow crossing the fields once, rising out of nothing and going back."""
    u = k / FRAMES
    deep = round(math.sin(math.pi * u) ** 2 * 4) / 4 * .2
    cx, cy = 14 + 30 * u, plan.horizon + (9 if plan.art else 5)
    if deep:
        for y in range(plan.horizon, N):
            for x in range(N):
                r = math.hypot((x - cx) / 13, (y - cy) / 4.5)
                if r < 1:
                    d[(x, y)] = mix(d[(x, y)], '#3C6C90', deep * (1 if r < .8 else .5))


def label(k):
    """The score line of the art version: the hundred comes up as the heart closes."""
    d = outlined(text('STUNT', 3, 1, '#FFFFFF'), '#24508C', diagonal=True)
    if DONE <= k < FRAMES - 1:
        d.update(outlined(text('+100', 46, 1, '#FFE23C'), '#24508C', diagonal=True))
    return {q: c for q, c in d.items() if 0 <= q[1] < N}


def compose(plan, k, back):
    """Frame k, and how dear each pixel of the aeroplane is to change."""
    d, worth = dict(back), {}
    shadow(plan, d, k)
    if plan.art:
        d.update(label(k))
    for q, (c, solid) in smoke(plan, k).items():
        d[q] = mix(d[q], c, solid)
    spot = plan.spot(k)
    if spot:
        disc, fig = plane(plan.art, WAYS[k // 2], -1, k // 2 % 2)
        ox, oy = round(spot[0]), round(spot[1])
        for (x, y), a in disc.items():
            if (x + ox, y + oy) in d:
                d[(x + ox, y + oy)] = mix(d[(x + ox, y + oy)], '#F4F4F8', .5 * a)
        for (x, y), c in fig.items():
            q = (x + ox, y + oy)
            if q in d:
                d[q] = c
                worth[q] = 12 if c in (LENS, GLINT, SKIN[0]) else 4
    return d, worth


# ---- comfort

def luma(c):
    r, g, b = rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


BEHIND, SPECK = 2, 350


def calm(frames, worth, step=11.9):
    """Where a pixel would turn lighter, darker and lighter again (or the other way) in three frames running, by
    `step` luma or more each time, one of them takes the colour it has a frame before or after, or a
    neighbour's: the choice that is nearest to its own colour and leaves no speck on its own. worth: for each frame
    {pixel: how dear it is to change} (BEHIND where it is not named), so the pilot's face gives way last.
    Returns how many were changed. (From Skate Park.)"""
    n, held = len(frames), 0

    def bad(seq):
        lum = [luma(c) for c in seq]
        turn = [lum[(k + 1) % n] - lum[k] for k in range(n)]
        return [k for k in range(n) if min(abs(turn[(k + i) % n]) for i in range(3)) >= step
                and turn[k] * turn[(k + 1) % n] < 0 and turn[(k + 1) % n] * turn[(k + 2) % n] < 0]
    for p in frames[0]:
        for _ in range(16):
            seq = [f[p] for f in frames]
            now = bad(seq)
            if not now:
                break
            best = None
            for k in now:
                for a in {(k + to) % n for to in range(4)}:
                    beside = [frames[a].get((p[0] + i, p[1] + j)) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]
                    here = rgb(seq[a])
                    for c in sorted({seq[(a - 1) % n], seq[(a + 1) % n], *(q for q in beside if q)} - {seq[a]}):
                        left = len(bad(seq[:a] + [c] + seq[a + 1:]))
                        far = sum(abs(i - j) for i, j in zip(here, rgb(c)))
                        kin = sum(sum(abs(i - j) for i, j in zip(rgb(c), rgb(q))) < 60 for q in beside if q)
                        lost = sum(sum(abs(i - j) for i, j in zip(here, rgb(q))) < 60 for q in beside if q)
                        speck = SPECK * (max(0, 3 - kin) + 7 * (kin < 2))
                        score = (far + 60) * worth[a].get(p, BEHIND) + speck + 12 * lost + 250 * left, a, c
                        if left < len(now) and (best is None or score < best):
                            best = score
            if best is None:
                break
            frames[best[1]][p] = best[2]
            held += 1
    return held


KEEP = {INK, LENS, GLINT, *(c for t in (RED, CREAM, SKIN, CAP, SCARF, TYRE, STEEL, SMOKE) for c in t)}


def all_frames():
    """Both versions' frames, {art: frames}, fitted to one set of colours, then calmed."""
    out, worth = {}, {}
    for art in (False, True):
        plan = Plan(art)
        back = still(plan)
        drawn = [compose(plan, k, back) for k in range(FRAMES)]
        out[art], worth[art] = [d for d, _ in drawn], [w for _, w in drawn]
    gk.fit_palette(out[False] + out[True], 236, keep=KEEP)
    for art in out:
        print('art' if art else 'face', 'pixels held back:', calm(out[art], worth[art]))
    return out


def paint(v):
    """Print the frames: what never changes goes into the backdrop, the rest into one layer."""
    frames = FITTED[v.art]
    moving = [dict() for _ in frames]
    for p in frames[0]:
        cs = [f[p] for f in frames]
        v.back.put(*p, C(cs[0]))
        if len(set(cs)) > 1:
            assert v.art or not near_calm(*p), f'{p} changes beside the clock'
            for k, c in enumerate(cs):
                moving[k][p] = c
    v.anim('flight', moving, role='light', lit=False)


# ---- sheets to look at

KEYS = (3, 9, 14, 19, 25, DONE + 1, 39, 45)


def sheets():
    """The key moments at 8x, every frame at 3x, and the panel at 1x and 2x, as the previews show them."""
    folder = os.path.join(DESIGNS, SLUG)
    shown = {}
    for name, path in (('face', 'preview.gif'), ('art', 'art/preview.gif')):
        with Image.open(os.path.join(folder, path)) as gif:
            shown[name] = [f.convert('RGB').resize((N, N), Image.NEAREST) for f in ImageSequence.Iterator(gif)]
        for out, ims, cols, scale in ((f'zoom-moments-{name}.png', [shown[name][k] for k in KEYS], 4, 8),
                                      (f'frames-{name}.png', shown[name], 8, 3)):
            side = N * scale + 4
            page = Image.new('RGB', (cols * side - 4, math.ceil(len(ims) / cols) * side - 4), (24, 24, 24))
            for i, im in enumerate(ims):
                page.paste(im.resize((N * scale, N * scale), Image.NEAREST), (i % cols * side, i // cols * side))
            page.save(os.path.join(folder, out))
    page = Image.new('RGB', (4 * (2 * N + 12) + 12, 3 * N + 36), (12, 12, 12))
    for i, (name, k) in enumerate((v, k) for v in shown for k in (19, 39)):
        page.paste(shown[name][k], (12 + i * (2 * N + 12), 12))
        page.paste(shown[name][k].resize((2 * N, 2 * N), Image.NEAREST), (12 + i * (2 * N + 12), N + 24))
    page.save(os.path.join(folder, 'panel.png'))


if __name__ == '__main__' and sys.argv[1:] == ['poses']:
    page = Image.new('RGB', (8 * 34, 4 * 34), '#8CCFF0')
    for row, big in ((0, True), (2, False)):
        for way in range(16):
            disc, fig = plane(big, way, -1, way % 2)
            ox, oy = 17 + way % 8 * 34, 17 + (row + way // 8) * 34
            for q, c in list((q, mix('#8CCFF0', '#FFFFFF', .5 * a)) for q, a in disc.items()) + list(fig.items()):
                if 0 <= q[0] + ox < page.width and 0 <= q[1] + oy < page.height:
                    page.putpixel((q[0] + ox, q[1] + oy), rgb(c))
    os.makedirs(os.path.join(DESIGNS, 'biplane-loop'), exist_ok=True)
    page.resize((page.width * 7, page.height * 7), Image.NEAREST).save(os.path.join(DESIGNS, 'biplane-loop', 'poses.png'))
elif __name__ == '__main__':
    FITTED = all_frames()
    print('colours:', len({c for art in FITTED for f in FITTED[art] for c in f.values()}))
    _, problems, code = gk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=KEEP, text=TEXT,
                                 background={"gradient": [sky(Plan(False), 0), sky(Plan(False), 30)]})
    sheets()
    low = min(contrast(rgb(t), rgb(sky(Plan(False), y))) for t in TEXT for y in range(4, 26))
    print(f'text on the sky: {low:.2f}:1 at least')
    if low < MIN_TEXT_CONTRAST:
        problems = list(problems) + [f'text contrast {low:.2f}:1']
    gk.finish(problems, code)
