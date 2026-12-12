"""several-circles: Several Circles, which closes Artists II: Colour and Light.

After Wassily Kandinsky, Several Circles (1926), drawn by us from the painting's composition:
never copied, traced or sampled.

The picture. One great blue circle with a black one inside it, up and left of the middle, in a
soft pale halo. Round it float circles of many sizes: violet, rose and turquoise ones of a
middling size, then small ones in yellow, orange, red, green, white and grey. They are flat and
transparent: where two lie over each other there is a third colour, mixed from both. The ground
is a soft black, mottled very faintly with deep grey.

Face and art. The art version has the whole composition. On the face the great circle and its
neighbours sit below row 28, and small circles float in the columns beside the clock.

The loop, 48 frames at 200 ms. Each small and middling circle drifts round a narrow path of its
own, a few pixels long, and comes home, so that the overlaps open and close. Once a loop the rose
circle passes in front of the great one, whose halo swells as they meet, and goes back by a lower
way. Then everything is at rest.

How the edges stay smooth. A circle's centre need not lie on a pixel: cover() is the share of
each pixel that the circle covers, and a pixel's colour is the average of what lies under it,
whichever circles those are.
"""
import math
import os
import sys
from functools import lru_cache

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import painters_kit as pk  # noqa: E402
from painters_kit import N, noise, mix, rgb, hexc, near_calm  # noqa: E402

SLUG = 'several-circles'
FRAMES, SPEED = 48, 200
META = {"title": "Several Circles", "category": "creative",
        "description": "After Wassily Kandinsky, Several Circles (1926). Transparent circles drift across a dark ground, "
                       "and a rose one passes in front of the great blue one. #kandinsky #art #pixelart"}

INK = {'blue': '#2A62BC', 'black': '#07080C', 'rose': '#E88CA4', 'violet': '#7C50A8', 'turquoise': '#3CB0AC',
       'yellow': '#F4CC40', 'orange': '#EC7C2C', 'red': '#CC3434', 'green': '#5CA050', 'white': '#ECE8DC', 'grey': '#8C8C94'}
# The colours two circles make where they cross: {pair: colour}; mixed() makes the others.
CROSS = {frozenset(p): c for p, c in {
    ('blue', 'rose'): '#9A5CC4', ('rose', 'violet'): '#BC5C98', ('violet', 'yellow'): '#C8784C',
    ('turquoise', 'orange'): '#9C9840', ('turquoise', 'yellow'): '#8CCC58', ('green', 'red'): '#B46C30',
    ('black', 'rose'): '#6C3450', ('blue', 'turquoise'): '#2C8CC8', ('rose', 'yellow'): '#F4A458',
    ('green', 'yellow'): '#A8C044', ('blue', 'violet'): '#4C48B4', ('turquoise', 'white'): '#94D4C8',
    ('orange', 'violet'): '#B4505C', ('blue', 'green'): '#2C8490'}.items()}

HALO = '#C4D4E4'
# The great circle (x, y, across), then the black one inside it.
GREAT = {True: (25, 24, 27), False: (24.5, 46.5, 26)}
BLACK = {True: (21, 19, 13), False: (20.5, 41.5, 12)}
# The others, the lowest first: colour, centre, px across, its path's far end from home (dx, dy), how far the
# path bows to its side, and the frames it leaves and comes home.
CIRCLES = {
    True: [
        ('violet', 46, 47, 13, -2.5, 1.5, 0.8, 4, 46),
        ('yellow', 52, 42, 7, 3.0, -2.5, 0.8, 2, 44),
        ('turquoise', 52.5, 18.5, 10, 0.5, 1.5, 0.6, 3, 45),
        ('orange', 56, 14, 5, 2.0, -4.0, 0.8, 5, 46),
        ('green', 16, 35, 9, -2.5, 3.0, 0.8, 2, 45),
        ('red', 9, 40, 5, 4.0, 0.5, 0.8, 4, 44),
        ('white', 42.5, 5.5, 4.3, 2.0, 1.5, 0.6, 3, 46),
        ('grey', 23, 55, 6, 2.5, -1.5, 0.8, 5, 45),
        ('red', 59, 30, 5, -1.5, -2.0, 0.7, 4, 46),
        ('turquoise', 57.5, 57.5, 4.3, -2.5, -1.0, 0.6, 3, 44),
        ('yellow', 5.5, 8.5, 4.3, 1.5, 2.0, 0.5, 5, 46),
        ('rose', 43, 33, 9, -12.0, -3.0, 1.6, 5, 44),
    ],
    False: [
        ('violet', 49, 40, 13, -1.0, 1.0, 0.6, 4, 46),
        ('yellow', 55, 45, 7, 3.0, 2.5, 0.8, 2, 44),
        ('turquoise', 59.5, 27.5, 8, -0.5, 1.5, 0.3, 3, 45),
        ('orange', 58, 23, 5, 0.5, -3.0, 0.3, 5, 46),
        ('green', 14, 54, 9, -2.5, -2.0, 0.8, 2, 45),
        ('red', 7, 58, 5, 3.0, -3.0, 0.8, 4, 44),
        ('yellow', 59.5, 8.5, 4.3, -1.0, -2.5, 0.4, 5, 46),
        ('white', 4.5, 10.5, 4.3, 1.0, 2.0, 0.4, 3, 46),
        ('grey', 5, 31, 6, -0.5, -2.5, 0.4, 5, 45),
        ('turquoise', 58.5, 57.5, 4.3, -2.5, -1.0, 0.7, 4, 46),
        ('rose', 44.5, 55.5, 9, -11.5, -4.0, 1.6, 5, 44),
    ],
}


def luma(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


@lru_cache(None)
def mixed(names):
    """The colour of circles lying over each other: one its own, two from CROSS, or mixed as paints
    are (each takes its share of the light away), then made a little purer."""
    if len(names) == 1:
        return INK[names[0]]
    if len(names) == 2 and frozenset(names) in CROSS:
        return CROSS[frozenset(names)]
    if names[-1] == 'black':
        return INK['black']
    a, b = rgb(mixed(names[:-1])), rgb(INK[names[-1]])
    m = [math.sqrt(max(a[i], 12) * max(b[i], 12)) for i in range(3)]
    g = luma(m)
    return hexc(tuple(int(max(0, min(255, g + 1.35 * (v - g)))) for v in m))


def cover(x, y, cx, cy, d):
    """The share of pixel (x, y) inside a circle, 0 to 1."""
    r, far = d / 2.0, math.hypot(x - cx, y - cy)
    if far <= r - 0.75:
        return 1.0
    if far >= r + 0.75:
        return 0.0
    return sum(math.hypot(x + i / 8 - cx, y + j / 8 - cy) <= r for i in range(-3, 4, 1) for j in range(-3, 4, 1)) / 49


def home(k, start, end):
    """The way round a path: 0 at home, 0.5 at its far end, 1 home again."""
    return pk.ease((k - start) / (end - start))


def place(c, k):
    _, x, y, _, dx, dy, bow, start, end = c
    a = 2 * math.pi * home(k, start, end)
    out, side, long = (1 - math.cos(a)) / 2, math.sin(a) * bow, math.hypot(dx, dy)
    return x + dx * out - dy / long * side, y + dy * out + dx / long * side


def mottle(x, y):
    """Slow, faint clouds in the black: value noise at two sizes, 0 to 1."""
    def at(size, seed):
        i, j = int(x // size), int(y // size)
        u, v = pk.ease(x / size - i), pk.ease(y / size - j)
        row = [noise(i, j + m, seed) * (1 - u) + noise(i + 1, j + m, seed) * u for m in (0, 1)]
        return row[0] * (1 - v) + row[1] * v
    return 0.65 * at(13, 31) + 0.35 * at(5, 32)


GROUND = {(x, y): mix('#08090E', '#242630', round(pk.ease((mottle(x, y) - 0.2) / 0.6) * 7) / 7)
          for y in range(N) for x in range(N)}


def meeting(k):
    """How far the halo has swelled: most as the rose circle lies in front of the great one."""
    return pk.swell(k, 12, 22, 27, 39)


def picture(k, art):
    gx, gy, gd = GREAT[art]
    g = meeting(k)
    f = {}
    for q, c in GROUND.items():
        off = math.hypot(q[0] - gx, q[1] - gy) - gd / 2
        wide = 5.0 + 2.0 * g
        if off < wide and (art or not near_calm(*q)):
            c = mix(c, HALO, round((0.62 + 0.22 * g) * (1 - max(0, off) / wide) ** 1.5 * 20) / 20)
        f[q] = c
    discs = [('blue', *GREAT[art]), ('black', *BLACK[art])]
    discs += [(c[0], *place(c, k), c[3]) for c in CIRCLES[art]]
    over = {}
    for name, cx, cy, d in discs:
        r = int(d / 2) + 2
        for y in range(max(0, int(cy) - r), min(N, int(cy) + r + 1)):
            for x in range(max(0, int(cx) - r), min(N, int(cx) + r + 1)):
                share = round(cover(x, y, cx, cy, d) * 12) / 12
                if share:
                    over.setdefault((x, y), []).append((name, share))
    for q, layers in over.items():
        parts = [((), 1.0)]
        for name, share in layers:
            parts = [p for names, w in parts for p in ((names, w * (1 - share)), (names + (name,), w * share)) if p[1] > 0]
        tones = [(rgb(mixed(names) if names else f[q]), w) for names, w in parts]
        f[q] = hexc(tuple(int(sum(c[i] * w for c, w in tones) + 0.5) for i in range(3)))
    return f


if __name__ == '__main__':
    problems, code = pk.build(SLUG, picture, META, ground='dark', n=FRAMES, speed_ms=SPEED, keep=tuple(INK.values()))
    for version in ('face', 'art'):
        pk.key_frames(SLUG, (0, 10, 15, 20, 25, 30, 36, 42), version)
        pk.every_frame(SLUG, version)
    pk.panel_view(SLUG, (0, 14, 24))
    pk.finish(problems, code)
