"""rocket-launch: Rocket to the Moon, a design of Film III: Out There.

The picture. Dawn on a red desert, in the manner of 1950s science fiction but with a rocket and a
place of our own. A plump polished silver rocket with a red nose, a round brass porthole, a band of
rivets and swept red fins stands on the plain beside a plain steel tower. The sun is about to rise on
the left, so everything is warm on that side and cool on the other; the full moon it is going to hangs
high on the right. In front, a round-backed little car has driven out, and three people watch.

Face and art. In the art version the rocket is 35 px tall and flies: up past the moon and out of the
top. On the face it must stay out of the clock's sky, so it stands below it, 25 px tall, and strains:
it lifts four pixels on its flame, hangs there, and sits down again into its own smoke.

The loop, 48 frames at 200 ms. A wisp of vapour trails from the rocket's side. The tower's arms
fold back in held poses. A glow swells under the fins and smoke rolls out along the ground both ways;
the rocket goes. One of the watchers points. The smoke glows, cools and thickens until it hides the
pad, and behind it a rocket is stood ready; then it thins, shows it, and the arms close again.

How it is kept calm. The smoke is one body: round billows, each with a short journey that slows
down, are shaded together with soft weights, so one never pops in front of another. It thins by
eroding, never by blinking. The flame keeps its colours and only its length breathes.
"""
import functools
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outthere_kit as ok  # noqa: E402
from outthere_kit import N, ease, glaze, held, mix, noise, shine  # noqa: E402

SLUG = 'rocket-launch'
FRAMES, SPEED = 48, 200
META = {"title": "Rocket to the Moon", "category": "creative",
        "description": "A silver rocket with red fins lifts off from the desert at dawn in billowing smoke, bound for "
                       "the full moon, while three people watch beside their car. #rocket #scifi #pixelart"}

SKY = [(0, '#0A1C46'), (12, '#103258'), (24, '#1A5068'), (31, '#4A7484'), (37, '#B87C90'), (43, '#F0928A'),
       (48, '#FFC080'), (51, '#FFDC98')]
HORIZON = 50
RED = ['#5A1020', '#92182A', '#CC2C30', '#EC5440', '#FFA070']       # dark to lit
GLASS, GLASS_HI, BRASS, BRASS_LO = '#1E6C88', '#9CE4E8', '#FFD070', '#A8702C'
FLAME = ('#F0682C', '#FFB040', '#FFF0B0')
SWAP = 37                   # the frame at which, hidden by the smoke, the pad is made ready again


class Place:
    """Where things are, and the rocket's own measurements. half: half its body's width, a row at a
    time from the nose's tip; fin: (the body's row, how far out) for the fins' outer edge, then the
    inner one under the body."""

    def __init__(self, art):
        self.art = art
        if art:
            self.cx, self.foot, self.moon, self.tower = 31, 55, (53, 11, 13), (9, 14, 13)
            self.half = [0, 0, 1, 2, 2, 3, 3, 4, 4, 5, 5, 5] + [6] * 11 + [5] * 5 + [4] * 4
            self.outer = {21: 6, 22: 7, 23: 7, 24: 8, 25: 8, 26: 9, 27: 9, 28: 10, 29: 10, 30: 11, 31: 11, 32: 11, 33: 11, 34: 11}
            self.inner = {32: 6, 33: 8, 34: 9}
            self.nose, self.port, self.band, self.keel, self.arms = 9, 16, 20, 24, (9, 18, 27)
            self.car, self.people = (43, 53), [(35, 57, 0), (39, 57, 1), (5, 57, 2)]
        else:
            self.cx, self.foot, self.moon, self.tower = 31, 56, (59, 8, 9), (12, 16, 29)
            self.half = [0, 1, 1, 2, 3, 3, 3] + [4] * 10 + [3] * 5
            self.outer = {14: 5, 15: 5, 16: 6, 17: 6, 18: 7, 19: 7, 20: 8, 21: 8, 22: 8, 23: 8, 24: 8}
            self.inner = {22: 4, 23: 6, 24: 7}
            self.nose, self.port, self.band, self.keel, self.arms = 6, 10, 14, 17, (7, 17)
            self.car, self.people = (46, 54), [(39, 58, 0), (43, 58, 1), (4, 58, 2)]
        self.tall = max(self.inner) + 1
        self.jet = len(self.half)                   # the row its flame starts from


PLACES = {art: Place(art) for art in (False, True)}


# ---- the story

def lift(k, art):
    """How many px the rocket is off the ground at frame k; None when it is gone."""
    if not art:
        return math.floor(4 * ok.swell(k, 14, 21, 26, 33) + 0.5)
    if k >= SWAP:
        return 0
    t = max(0, k - 11)
    return math.floor(0.1875 * t * t + 0.5) if t < 8 else 12 + 3 * (t - 8)      # 3 px a frame: no faster, or it flickers


def power(k):
    """The engine, 0 to 1: it swells over seven frames."""
    return ease((k - 7) / 7.0)


def fire(k, art):
    """The flame's share: on the face it eases away again as the rocket sits down."""
    return power(k) * (1 - ease((k - (SWAP - 1 if art else 25)) / (1 if art else 8)))


def glow(k, art):
    """The light on the ground and the smoke's foot."""
    return power(k) * (1 - ease((k - (21 if art else 24)) / 11.0))


# ---- what stands still

def mesas(f):
    """Flat-topped red hills: a far row in the haze, then nearer ones with lit left faces."""
    for left, right, top, far in ((-6, 9, 45, 1), (40, 52, 46, 1), (20, 27, 47, 1), (-9, 5, 42, 0), (48, 58, 41, 0), (56, 72, 45, 0)):
        for y in range(top, HORIZON + 1):
            d = y - top
            spread = d // 3 if d < 4 else 1 + (d - 3)
            for x in range(left - spread, right + spread + 1):
                if not 0 <= x < N:
                    continue
                lit = x - (left - spread)
                c = '#C86858' if d < 4 else '#B85850'
                if d == 0:
                    c = '#F09868'
                elif lit < 2 + d // 3:
                    c = '#F08860'
                elif x > right + spread - 3 - d // 2 :
                    c = '#8C3C54'
                elif d == 3:                          # a darker bed of rock
                    c = mix(c, '#8C3C54', 0.45)
                f[(x, y)] = mix(c, '#F8A088', 0.55) if far else c


def plain(f):
    """The long flat desert: gold at the horizon, red and then violet at our feet, in long low scales."""
    for y in range(HORIZON, N):
        t = (y - HORIZON) / (N - 1 - HORIZON)
        for x in range(N):
            c = ok.stops_colour([(0, '#F0A068'), (3, '#D87454'), (7, '#A84C4C'), (13, '#6C304C')], y - HORIZON)
            wave = noise((x + 3 * y) // 9, y, 3)
            if wave > 0.66:
                c = mix(c, '#F4A46C', 0.28 * (1 - 0.5 * t))
            elif wave < 0.25:
                c = mix(c, '#6A2C4C', 0.3)
            f[(x, y)] = c


def moon(f, pl):
    mx, my, d = pl.moon
    ok.air(f, mx + (d % 2 == 0) / 2, my, d / 2, '#8CC0D0', 0.4, 4.0)
    px = ok.disc(mx, my, d)
    for x, y in px:
        u, v = (x - mx) / (d / 2), (y - my) / (d / 2)
        c = mix('#FFF4D8', '#C8D0D4', ease(0.35 + 0.6 * (u * 0.7 + v * 0.5)))
        f[(x, y)] = c
    seas = [(-3, -2, 4), (2, 1, 3), (-2, 3, 2), (2, -4, 2)] if d > 10 else [(-2, -1, 3), (1, 2, 2)]
    for a, b, s in seas:
        for q in ok.disc(mx + a, my + b, s):
            if q in px:
                glaze(f, q, '#9CB0BC', 0.6)


def tower(f, pl):
    """The gantry: two steel posts, level rungs, and one brace in each bay, all leaning the same way."""
    x0, x1, top = pl.tower[0], pl.tower[0] + 5, pl.tower[2]
    for y in range(top, pl.foot + 1):
        r = (y - top) % 6
        for x in range(x0, x1 + 1):
            if x == x0:
                f[(x, y)] = '#E8A880'
            elif x == x1:
                f[(x, y)] = '#3A4464'
            elif r == 0:
                f[(x, y)] = '#8C7480'
            elif x - x0 == 5 - r:
                f[(x, y)] = '#5C5470'
    ok.lay(f, ok.rect(x0 - 1, top - 1, x1 + 1, top - 1, '#F0B890'), ok.rect(x0 - 1, top, x1 + 1, top, '#4A4C6C'))


def scene(pl):
    f = ok.ground(SKY)
    mx, my, d = pl.moon
    ok.stars(f, 15 if pl.art else 9, seed=5, box=(0, 0, 63, 24), apart=6,
             avoid=lambda x, y: math.hypot(x - mx, y - my) < d / 2 + 4 or (not pl.art and 9 <= x <= 55)
             or (pl.art and abs(x - pl.tower[0] - 2) < 6 and y > 9))
    mesas(f)
    plain(f)
    moon(f, pl)
    tower(f, pl)
    for x in range(pl.cx - 15, pl.cx + 16):          # the pad: a low slab of concrete
        edge = abs(x - pl.cx) > 13
        f[(x, pl.foot)] = '#C89890' if not edge else '#A86C68'
        if not edge:
            f[(x, pl.foot + 1)] = '#7C5468'
    return f


# ---- the rocket

@functools.lru_cache(maxsize=None)
def rocket(art, fast=False):
    """The rocket round (its middle column, its nose's tip). fast: at full speed its one-row lines
    blur away, as each would blink past in a single frame. For the same reason the nose, the porthole
    and the silver between them are spaced so that any two neighbours pass in three frames or more."""
    pl, px = PLACES[art], {}
    silver = [(-1.0, '#FFD8A8'), (-0.72, '#FFF4E4'), (-0.4, '#F0F2F2'), (-0.05, '#B4C2D0'), (0.35, '#7488A8'),
              (0.68, '#56688E'), (1.0, '#92B8DC')]
    red = [(-1.0, RED[4]), (-0.5, RED[3]), (0.0, RED[2]), (0.6, RED[1]), (1.0, '#A83450')]

    def across(stops, u):
        for (a, c), (b, e) in zip(stops, stops[1:]):
            if u <= b:
                return mix(c, e, (u - a) / (b - a))
        return stops[-1][1]
    for v, h in enumerate(pl.half):
        for x in range(-h, h + 1):
            u = x / (h + 0.01)
            c = across(red if v < pl.nose else silver, u if h > 1 else u * 0.5 - 0.2)
            if fast and pl.nose <= v < pl.nose + 3:       # lightest at the top, so that each pixel peaks once
                c = mix(c, '#FFFFFF', 0.14)
            elif v == pl.nose:
                c = mix(c, '#3C4868', 0.45)
            elif v == pl.band or (art and v == pl.band + 2):
                c = mix(c, '#4A5A80', 0.06 if fast else 0.3)
            elif v == pl.band + 1 and x % 2 == 0:       # rivets
                c = mix(c, '#34406A', 0.06 if fast else 0.5)
            elif v >= pl.jet - 2:
                c = mix(c, '#2C3458', 0.5)
            px[(x, v)] = c
    for v, out in pl.outer.items():                     # the swept fins it stands on
        start = pl.inner.get(v, (pl.half[v] if v < pl.jet else pl.half[-1]) + 1)
        for x in range(start, out + 1):
            px[(-x, v)] = RED[4] if x == out else RED[3] if x >= out - 1 else RED[2]
            px[(x, v)] = '#B84464' if x == out else RED[1]
    wide = 1 if art else 0
    for v in range(pl.keel, pl.tall):                   # the fin that faces us
        for x in range(-wide, wide + 1):
            px[(x, v)] = RED[3] if x < 0 or not art else RED[2] if x == 0 else RED[1]
    for q in ok.disc(0, pl.port, 5 if not art else 7):
        px[q] = BRASS if (q[0] < 0 if fast else q[0] + q[1] - pl.port < 1) else '#8A5A28' if fast else BRASS_LO
    for q in ok.disc(0, pl.port, 3 if not art else 5):
        px[q] = GLASS
    for q in ([(-1, 0)] if not art else [(-1, -2), (-2, -1), (-1, -1)] if fast else [(-1, -1), (0, -1), (-1, 0)]):
        px[(q[0], q[1] + pl.port)] = GLASS_HI
    return px


ARMS = [(0, 0), (3, 1), (5, 2), (8, 3), (41, 2), (43, 1), (45, 0)]


def arms(f, pl, k):
    """The arms swing away from us, so they shorten: four held poses, the top one first. They close
    again as the smoke thins."""
    x0 = pl.tower[0] + 6
    for i, v in enumerate(pl.arms):
        y = pl.foot - pl.tall + 1 + v
        pose = held(max(0, k - i if k < 24 else k), ARMS)
        full = pl.cx - pl.half[min(v, pl.jet - 1)] - 1 - x0
        if v in pl.outer:
            full = pl.cx - pl.outer[v] - 1 - x0
        reach = max(1, round(full * (1, 0.7, 0.4, 0.15)[pose]))
        ok.lay(f, ok.rect(x0, y, x0 + reach, y, '#E8B490'), ok.rect(x0, y + 1, x0 + reach, y + 1, '#4C4C6C'))
        if pose < 3:
            ok.lay(f, ok.rect(x0 + reach - 1, y - 1, x0 + reach, y + 1, '#F4C498'))


def flame(f, pl, k, up):
    """One steady tongue, three tones inside one another; its length breathes slowly."""
    g = fire(k, pl.art)
    if g <= 0:
        return
    y0 = pl.foot - pl.tall + 1 + pl.jet - up
    long = (13 if pl.art else 8) * (0.35 + 0.65 * g) + 1.2 * math.sin(2 * math.pi * k / 12)
    wide = 4.2 if pl.art else 2.9
    for y in range(y0, y0 + math.ceil(long) + 2):
        u = (y - y0) / long
        for x in range(pl.cx - 6, pl.cx + 7):
            for c, w, reach in zip(FLAME, (1.0, 0.72, 0.4), (1.0, 0.78, 0.5)):
                s = u / reach
                if s < 1:
                    half = wide * w * math.sqrt(1 - s) * (1 + 0.25 * math.sin(math.pi * s))
                    if y <= pl.foot:
                        glaze(f, (x, y), c, g * max(0.0, min(1.0, half + 0.6 - abs(x - pl.cx))))
    for y in range(max(0, y0 - 6), min(N, y0 + 22)):     # the air round it
        for x in range(pl.cx - 14, pl.cx + 15):
            if pl.art or y > 28:
                d = math.hypot(x - pl.cx, (y - y0 - 5) * 0.75)
                shine(f, (x, y), '#FF9448', 0.42 * g * max(0.0, 1 - d / 13) ** 1.5, 0.6)


# ---- the smoke

@functools.lru_cache(maxsize=None)
def billows(art):
    """(born, from x, from y, how far it goes in x and in y, its full radius, in front). They slow as they go."""
    pl, out = PLACES[art], []
    reach, size = (37, 1.0) if art else (37, 0.82)
    for i in range(26):                                  # along the ground, both ways by turns
        way = 1 if i % 2 else -1
        far = reach * (0.22 + 0.78 * ((i * 0.618) % 1.0))
        r = (5.0 + 3.6 * noise(i, 1, 9 if art else 4)) * size * (1.2 - 0.35 * far / reach)
        out.append((9.5 + 0.62 * i, pl.cx + 3 * way, pl.foot - 0.5, far * way, -r * 0.45 - 2.5 * noise(i, 2, 9 if art else 4), r, i % 3 == 0))
    if art:                                              # then the heap over the pad and the trail up from it
        for i in range(22):
            b = 17.5 + 0.8 * i
            y = pl.foot - 2 - 2.4 * i
            side = (0, -1, 1)[i % 3]
            r = 8.6 - 0.13 * i + 1.2 * noise(i, 4, 9)
            out.append((b, pl.cx + side, y, side * (8.5 - 0.22 * i), -1.5, r, True))
        for i, (x, y) in enumerate([(-13, 14), (13, 13), (-10, 24), (10, 24), (0, 18), (0, 30), (-14, 4), (14, 4), (-5, 34), (5, 33)]):
            out.append((22 + 0.5 * i, pl.cx + 0.4 * x, pl.foot - y + 6, 0.6 * x, -6, 8.5, True))
    else:
        for i, (x, y, r) in enumerate([(-4, 2, 5.5), (4, 2, 5.5), (0, 5, 6), (-9, 4, 6), (9, 4, 6), (-4, 7, 6), (5, 8, 6), (-12, 10, 5.5), (12, 10, 5.5), (0, 12, 6),
                                       (-7, 15, 5.5), (7, 15, 5.5), (0, 18, 5.5), (-16, 5, 6), (16, 5, 6)]):
            out.append((19 + 0.75 * i, pl.cx + 0.5 * x, pl.foot - y + 5, 0.5 * x, -5, r, True))
    return out


GY, GX = np.mgrid[0:N, 0:N].astype(float)
SOFT = np.array([[sum(noise(a, b, 17) * (1 - abs(x / 9 - a)) * (1 - abs(y / 9 - b))
                      for a in (x // 9, x // 9 + 1) for b in (y // 9, y // 9 + 1)) for x in range(N)] for y in range(N)])
TONES = [(0.0, '#7C6C98'), (0.35, '#AC98B8'), (0.62, '#DCC6CC'), (0.85, '#FAEADC'), (1.0, '#FFF2D8')]


def smooth(a):
    a = np.clip(a, 0, 1)
    return a * a * (3 - 2 * a)


@functools.lru_cache(maxsize=None)
def smoke(k, art, front):
    """The smoke in frame k: {(x, y): (colour, cover)}. front: only what rolls before the rocket."""
    pl = PLACES[art]
    total, weight, light = np.zeros((N, N)), np.full((N, N), 1e-9), np.zeros((N, N))
    for i, (b, x, y, dx, dy, r, fore) in enumerate(billows(art)):
        t = k - b
        if t <= 0 or (front and not fore):
            continue
        go = 1 - math.exp(-t / 7.0)
        px, py = x + dx * go, y + dy * go - 0.06 * t
        size = r * (0.25 + 0.75 * (1 - math.exp(-t / 5.0))) * ease((t + 1) / 4)
        u, v = (GX - px) / size, (GY - py) * 1.06 / size
        d2 = u * u + v * v
        body = np.clip(1 - d2, 0, None)
        total += body
        w = np.where(d2 < 1.15, np.exp((np.sqrt(body) * size + 1.6 * noise(i, 6, 2)) / 1.1), 0) * np.clip(1.15 - d2, 0, 1)
        weight += w
        light += w * (0.56 - 0.34 * u - 0.46 * v)
    if total.max() <= 0:
        return {}
    gone = max(0, (k - 37) / 10.0)                          # it thins from its edges and its gaps
    thick = np.minimum(total / 0.5, 1.0)
    if gone > 0:
        wide = np.pad(thick, 3, mode='edge')
        wide = sum(wide[3 + a:67 + a, 3 + b:67 + b] for a in range(-3, 4) for b in range(-3, 4)) / 49
        thick = thick + min(1.0, 3 * gone) * (np.minimum(wide, thick) - thick)      # its edges soften,
        high = np.clip((pl.foot - GY) / (55 if art else 30), 0, 1)                   # and its top goes first
        thick = thick - gone * (0.6 + 0.35 * SOFT + 0.3 * high)
    alpha = smooth(thick * 1.1) * (1 - gone) ** 0.6
    alpha *= smooth((pl.foot + 5.5 - GY) / 3.5)           # it lies on the ground
    if not art:
        alpha *= smooth((GY - 27.5) / 3.5)
    shade = np.clip(light / weight, 0, 1)
    up = lift(k, art)
    g, f = glow(k, art), fire(k, art)
    foot = g * np.clip(1 - np.hypot((GX - pl.cx) / 27, (GY - pl.foot) / 17), 0, 1) ** 0.9
    jet = f * np.clip(1 - np.hypot((GX - pl.cx) / 13, (GY - (pl.foot - up + 4)) / 15), 0, 1)
    warm = np.clip(0.95 * np.maximum(foot, jet), 0, 0.85)
    out = {}
    for j, i in zip(*np.nonzero(alpha > 0.03)):
        s = round(float(shade[j, i]) * 14) / 14
        for (a, c), (b2, e) in zip(TONES, TONES[1:]):
            if s <= b2:
                c = mix(c, e, (s - a) / (b2 - a))
                break
        w = round(float(warm[j, i]) * 16) / 16
        c = mix(c, mix('#F07838', '#FFD890', s), w)
        out[(int(i), int(j))] = (c, float(alpha[j, i]))
    return out


def wisp(f, pl, k):
    """Cold vapour from a vent in the rocket's side, before the engine lights and after the smoke has gone."""
    s = 1 - ok.swell(k, 9, 15, 42, 47)
    v = pl.band + 3
    for cx, cy, r, a in ok.puffs(k, FRAMES / 2, pl.cx + pl.half[v] + 2, pl.foot - pl.tall + v, 5, 5.0, 11.0, (0.9, 2.6), 0.5, 3):
        ok.soft_disc(f, cx, cy, r, '#FFF0EC', 0.62 * s * a, 1.6)


# ---- in front

CAR = ['....ccccc........',
       '...cwwdwwc.......',
       '..cwwwdwwwc......',
       'ccbbbbbbbbbcccc..',
       'cbbbbbbbbbbbbbbc.',
       'bbbbbbbbbbbbbbbbl',
       'eeeeeeeeeeeeeeeee',
       'aakkkaaaaaakkkaae',
       '..khk......khk...',
       '..kkk......kkk...']
CAR_INK = {'c': '#8CE0D0', 'b': '#2C9A98', 'a': '#1A5A6C', 'w': '#F8C8A0', 'd': '#1A5A6C', 'e': '#FFF0D0', 'k': '#241830',
           'h': '#C8B4B8', 'l': '#FFE8A0'}
STANDING = [('.h.', '.f.', 'ccc', 'ccc', 'l.l', 'l.l'), ('hhh', '.f.', 'ccc', 'ccc', 'ccc', 'l.l'), ('.h.', '.f.', 'ccc', 'ccc', 'l.l', 'l.l')]
COATS = [('#3C2038', '#E8B048', '#2C1A38'), ('#FFE8C0', '#C83C50', '#2C1A38'), ('#4C2834', '#4878B0', '#2C1A38')]


def front(f, pl, k):
    x, y = pl.car
    ok.lay(f, {(x + i, y + 10): '#4A2040' for i in range(1, 17)}, ok.sprite(CAR, CAR_INK, x, y))
    points = held(k, [(0, 0), (15, 1), (34, 0)])
    for px, py, who in pl.people:
        hat, coat, legs = COATS[who]
        ok.lay(f, ok.sprite(STANDING[who], {'h': hat, 'f': '#E8A888', 'c': coat, 'l': legs}, px, py - 1))
        if who == 0 and points:                          # this one points up at it
            ok.lay(f, {(px - 1, py): coat, (px - 2, py - 1): '#E8A888'})
        ok.lay(f, {(px + i, py + 5): '#4A2040' for i in (0, 1, 2, 3)})


def lamplight(f, pl, k):
    """The engine's light on the ground."""
    g = glow(k, pl.art)
    if g > 0:
        for y in range(HORIZON, N):
            for x in range(N):
                d = math.hypot((x - pl.cx) / 34, (y - pl.foot) / 11)
                shine(f, (x, y), '#FFB060', 0.75 * g * max(0.0, 1 - d), 0.12)


STILL = {art: scene(p) for art, p in PLACES.items()}


def pour(f, px):
    for q, (c, a) in px.items():
        glaze(f, q, c, a)


def frame(k, art):
    pl, f = PLACES[art], dict(STILL[art])
    lamplight(f, pl, k)
    arms(f, pl, k)
    pour(f, smoke(k, art, False))
    if not (art and k >= SWAP):
        up = lift(k, art)
        flame(f, pl, k, up)
        top = pl.foot - pl.tall + 1 - up
        ok.lay(f, {(pl.cx + x, top + v): c for (x, v), c in rocket(art, art and k >= 15).items()})
    else:
        top = pl.foot - pl.tall + 1
        f = dict(STILL[art])
        arms(f, pl, k)
        ok.lay(f, {(pl.cx + x, top + v): c for (x, v), c in rocket(art).items()})
        pour(f, smoke(k, art, False))
    if k < SWAP or not art:
        pour(f, smoke(k, art, True))
    wisp(f, pl, k)
    front(f, pl, k)
    return f


def hidden():
    """How much of the new rocket in the art version the smoke covers at the swap, at the least: 1 is all."""
    pl, cover = PLACES[True], smoke(SWAP, True, False)
    top = pl.foot - pl.tall + 1
    return min((cover.get((pl.cx + x, top + v), ('', 0))[1], pl.cx + x, top + v) for x, v in rocket(True))


if __name__ == '__main__':
    print('hidden at the swap, at the least: %.2f at (%d, %d)' % hidden())
    problems, code = ok.build(SLUG, frame, META, ground='dark', n=FRAMES, speed_ms=SPEED,
                              keep=(*RED, GLASS, GLASS_HI, BRASS, *FLAME))
    for version in ('face', 'art'):
        ok.key_frames(SLUG, (0, 6, 14, 20, 26, 31, 37, 42), version)
        ok.every_frame(SLUG, version)
    ok.panel_view(SLUG, (0, 20, 30))
    ok.finish(problems, code)
