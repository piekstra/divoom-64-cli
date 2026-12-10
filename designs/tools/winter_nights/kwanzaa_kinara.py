"""kwanzaa-kinara: a kinara on a mkeka on a winter evening, its candles lit one by
one. The carved wooden kinara holds the mishumaa saba in a gentle arc: the
black candle in the middle, three red on the left, three green on the right.
It stands on a woven straw mat with a red, black and green border; two ears
of muhindi lie on the mat in front of it, a basket of mazao (bananas, a mango,
an orange, a yam) stands at the left, and the kikombe cha umoja, a brass unity
cup, at the right, with zawadi (a book and a small wrapped gift) in front. Behind,
a warm clay wall, a tall window with snow falling past it in the night, and
a bendera, the red, black and green flag, hung on the wall.

Through the loop the candles are lit as on the seven nights: the black one
first, then the rest from left to right, the three red from the far left
inward and the three green from the black one outward, two frames apiece,
until all seven burn; then the loop starts again from the black one, the
next evening. Each new flame catches small and grows,
and the room warms a little more with every one: the light on the mat, the
fruit, the cup and the wall gathers as they are lit. The art version adds a
kente runner across the wall above the kinara, and the candlelight climbs the
whole wall."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winter_kit as wk  # noqa: E402
from winter_kit import M, C, N, noise  # noqa: E402
import indoors  # noqa: E402

SLUG = 'kwanzaa-kinara'
FRAMES = 20
SPEED = 200
META = {"title": "Kwanzaa", "category": "holiday",
        "description": "The seven candles of a kinara are lit one by one on a woven mat with fruit, corn and "
                       "the unity cup. #kwanzaa #kinara #pixelart"}

# Materials the series kit lacks: a terracotta clay wall, black wax, woven straw.
wk.register_ramps({
    'clay': ['#140A08', '#1E0F0B', '#2A160F', '#381D13', '#472517', '#582E1B', '#6C3820', '#824426',
             '#9A522D', '#B26236', '#C87440', '#DC884C'],
    'ebony': ['#08080A', '#0F0F13', '#17171D', '#202028', '#2B2B35', '#383844', '#484856', '#5C5C6A',
              '#74747F'],
    'straw': ['#1E1608', '#2E220E', '#423214', '#58441C', '#6E5626', '#866A32', '#9E7E40', '#B89450',
              '#D0AA62', '#E6C276', '#F6DA92'],
})

# ---- the kinara and its candles

KX = [17, 22, 27, 32, 37, 42, 47]          # the seven candles, left to right
ARC = [3, 2, 1, 0, 1, 2, 3]                # how much lower each cup sits than the middle one
CUP_TOP = 41                               # the middle cup's top row
TAPER = 7                                  # candle length
BEAM = 47                                  # the kinara's beam, top row
WAX = ['red', 'red', 'red', 'ebony', 'green', 'green', 'green']
ORDER = [3, 0, 1, 2, 4, 5, 6]              # black, then left to right: red 1-3 from the far left, green 1-3 outward
LIT_AT = {c: 2 * n for n, c in enumerate(ORDER)}   # the frame each candle is lit in


def cup_y(i):
    return CUP_TOP + ARC[i]


def wick(i):
    return KX[i], cup_y(i) - TAPER - 1


def flame_at(i):
    x, y = wick(i)
    return x, y - 2


FLICKS = [wk.flicker(FRAMES, seed=11 + 3 * i, depth=1.0) for i in range(7)]
GLOWS = [wk.flicker(FRAMES, seed=11 + 3 * i, depth=1.6) for i in range(7)]


def kinara(v):
    """The carved kinara in warm wood: a rail under the cups that rises in an arch to the
    middle one, open below the arch between turned posts, on a beam carved with a row of
    triangles and a plinth a pixel wider each side."""
    pl = v.base
    x0, x1 = KX[0] - 3, KX[-1] + 3
    side = lambda x: 0.6 if x < 22 else -0.6 if x > 42 else 0.0  # noqa: E731

    def rail_top(x):
        t = (x - KX[3]) / (KX[-1] - KX[3])
        return CUP_TOP + 2 + min(3, int(round(3 * t * t + 0.2)))

    # the beam: a lit top edge, a carved band of triangles, a shadowed underside
    for x in range(x0, x1 + 1):
        for y, st in ((BEAM, 6.6), (BEAM + 1, 5.0), (BEAM + 2, 4.6), (BEAM + 3, 3.0)):
            t = (x - x0) % 4
            if (y == BEAM + 1 and t in (1, 2, 3)) or (y == BEAM + 2 and t == 2):
                st = 3.2
            if x in (x0, x1):
                st -= 0.8
            pl.put(x, y, M('timber', st + side(x), 0.9))
    for x in range(x0 - 1, x1 + 2):
        pl.put(x, BEAM + 4, M('timber', 5.4 + side(x), 0.9))
    # the rail under the cups, two pixels deep, and the posts from it down to the beam
    for x in range(x0, x1 + 1):
        top = rail_top(x)
        for y in range(top, min(top + 2, BEAM)):
            pl.put(x, y, M('timber', (6.4 if y == top else 4.4) + side(x), 0.9))
    for i, cx in enumerate(KX):
        for y in range(rail_top(cx) + 2, BEAM):
            for dx, sh in ((-1, 0.9), (0, 0.0), (1, -1.0)):
                pl.put(cx + dx, y, M('timber', 5.0 + sh, 0.9))
    # brass cups
    for i, cx in enumerate(KX):
        cy = cup_y(i)
        for x in range(cx - 2, cx + 3):
            edge = x in (cx - 2, cx + 2)
            pl.put(x, cy, M('brass', 6.0 - (1.2 if edge else 0) + (0.6 if x < cx else 0), 0.9))
            if not edge:
                pl.put(x, cy + 1, M('brass', 4.6 + (0.6 if x < cx else -0.6 if x > cx else 0), 0.8))
    # the candles: lit on the left, a pale rim of wax on top, the wick
    for i, cx in enumerate(KX):
        top = cup_y(i) - TAPER
        ramp = WAX[i]
        base = 3.0 if ramp == 'ebony' else 4.4
        for y in range(top, cup_y(i)):
            for dx, sh in ((-1, 0.9), (0, 0.3), (1, -0.9)):
                st = base + sh + (1.0 if y == top else 0) - 0.08 * (y - top)
                pl.put(cx + dx, y, M(ramp, st, 0.5 if ramp == 'ebony' else 0.95))
        pl.put(cx, top - 1, C('#2A1A12'))


def flames():
    """Every flame, per frame: none until its candle is lit, a small one the frame it
    catches, then the full flame flickering; all seven burn to the end of the loop."""
    full = [indoors.flame_frames(FRAMES, wick(i), FLICKS[i], seed=i, tall=5) for i in range(7)]
    out = [dict() for _ in range(FRAMES)]
    for i in range(7):
        wx, wy = wick(i)
        for k in range(LIT_AT[i], FRAMES):
            if k == LIT_AT[i]:
                out[k].update({(wx, wy - 1): wk.FLAME[3], (wx, wy - 2): wk.FLAME[2]})
            else:
                out[k].update(full[i][k])
    return out


def lit_share(i, k):
    """How much of candle i's light is in the room in frame k."""
    if k < LIT_AT[i]:
        return 0.0
    return 0.5 if k == LIT_AT[i] else 1.0


def candlelight(face, strength=0.9, radius=26, fill=0.11):
    """The light of the lit candles, adding up as they are lit: a pool round each flame,
    and a little more warmth through the whole room with every one. On the face it fades
    out above the flames, so nothing changes beside the clock; in the art version it
    climbs the whole wall."""
    def f(x, y, k):
        s = 0.0
        for i in range(7):
            share = lit_share(i, k)
            if not share:
                continue
            fx, fy = flame_at(i)
            d = math.hypot(x - fx, (y - fy) * 1.15)
            s += share * fill * strength * smooth((y - 4) / 40)
            if d < radius:
                s += share * strength * (1 - d / radius) ** 1.4 * GLOWS[i](k)
        if face:
            s *= smooth((y - 27) / 15)
        return s
    return f


def warmth(face):
    """The same light as a 0..1 tint of candle gold."""
    f = candlelight(face, strength=0.13, radius=24, fill=0.0)
    return lambda x, y, k: min(0.9, f(x, y, k))


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# ---- the room

WIN = indoors.Window(3, 5, 9, 32, casing=2, rails=((14, 14), (23, 23)), ramp='timber', base=3.0, closed=True)


def wall(v):
    """A warm clay wall over the whole panel: dark up high behind the clock, a little
    warmer lower down, with soft broad mottling (no speckle)."""
    for y in range(N):
        for x in range(N):
            m = noise(x // 7, y // 6, 41) - 0.5
            st = 2.4 + 1.0 * (min(y, 50) / 50) + 0.3 * m
            v.back.put(x, y, M('clay', st, 0.9))


def window(v):
    """The tall window at the left: the night, a moon in the top pane, a snowy roof and a
    pine at the bottom; returns the glass pixels the falling snow may cross."""
    glass = WIN.glass()
    for (x, y) in glass:
        v.base.put(x, y, C(wk.stops_colour(wk.SKY_NIGHT, y + 8)))
    wk.moon(v, 6, 9, 1.6, plane=v.base, halo=2)
    for (x, y) in glass:
        roof = 27 + abs(x - 5) // 2
        if y >= roof:
            v.base.put(x, y, M('snow', 6.6 if y == roof else 4.4 - 0.3 * (y - roof), 0.3))
    for (x, y) in ((8, 22), (7, 24), (8, 24), (9, 24), (7, 25), (8, 25), (9, 25)):
        v.base.put(x, y, M('pine', 2.4 if x < 8 else 1.6, 0.3))
    v.base.put(8, 23, M('snow', 6.0, 0.3))
    v.base.put(8, 26, M('pine', 1.2, 0.3))
    WIN.paint(v)
    return {p for p in glass if v.base.get(*p) and v.base.get(*p)[0] == 'c' and p[1] < 24 and p != (8, 22)}


def bendera(v, x0, y0, w=9, h=6):
    """The bendera hung on the wall at the right on a small rod: red, black and green bands,
    the cloth catching the light along its folds."""
    pl = v.base
    for x in range(x0 - 1, x0 + w + 1):
        pl.put(x, y0 - 1, M('timber', 5.0 if x in (x0 - 1, x0 + w) else 3.6, 0.8))
    bands = (('red', 5.4), ('ebony', 3.0), ('green', 5.6))
    for j in range(h):
        ramp, st = bands[j * 3 // h]
        for i in range(w):
            fold = 0.5 * math.cos(2 * math.pi * (i + 0.5) / 4.5)
            pl.put(x0 + i, y0 + j, M(ramp, st + fold - 0.1 * j, 0.8))
    pl.put(x0 + w // 2, y0 - 2, M('stone', 6.0, 0.5))


MAT_TOP, MAT_FRONT = 47, 56


def mkeka(v):
    """The woven straw mat seen from a little above: rows of straw with the weave showing
    as faint darker ties, a red, black and green border near its front edge, a lighter
    front edge and a fringe hanging over the table."""
    pl = v.base
    for y in range(MAT_TOP, MAT_FRONT + 1):
        for x in range(1, 63):
            st = 4.6 + 0.12 * (y - MAT_TOP) + (0.25 if y % 2 else -0.25)
            if (x + 2 * (y % 2)) % 4 == 0:
                st -= 0.5
            if y in (52, 53):
                ramp = ('red', 'ebony', 'green')[((x - 1) // 4) % 3]
                st = {'red': 5.2, 'ebony': 3.0, 'green': 5.2}[ramp] + (0.4 if y == 52 else -0.3)
                pl.put(x, y, M(ramp, st, 0.85))
                continue
            if y in (51, 54):
                st = 3.2
            if y == MAT_FRONT:
                st = 6.0
            pl.put(x, y, M('straw', st, 0.85))
    for x in range(1, 63):
        if x % 2:
            pl.put(x, MAT_FRONT + 1, M('straw', 4.4, 0.7))


def table(v):
    """A dark wooden table under the mat, its front edge catching a little light."""
    pl = v.base
    for y in range(MAT_TOP + 1, N):
        for x in range(N):
            if y <= MAT_FRONT and 1 <= x <= 62:
                continue
            if y == MAT_FRONT + 1 and x % 2 and 1 <= x <= 62:
                continue
            st = 4.0 if y == MAT_FRONT + 2 else 2.2 - 0.08 * (y - MAT_FRONT - 3)
            if y < MAT_FRONT + 2:
                st = 3.0
            pl.put(x, y, M('timber', st, 0.7))


def sprite(v, x0, y0, rows, legend):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in legend:
                v.base.put(x0 + i, y0 + j, legend[ch])


BASKET = [".n...........",
          ".YY..........",
          ".yYY.....nG..",
          "..yYYYn.GGo..",
          ".OOOyy.GGooM.",
          "OOOOo..GoooMm",
          "OOooqWWooMMmm",
          "qOoqWWwwMMmmm",
          "RRRRRRRRRRRRr",
          "dBBbBBbBBbBBd",
          ".dBbBBbBBbBd.",
          "..ddddddddd.."]
BASKET_LEGEND = {
    'Y': M('brass', 7.2, 0.8), 'y': M('brass', 5.8, 0.8), 'n': M('fur', 3.0, 0.6),
    'O': M('gingerbread', 9.4, 0.8), 'o': M('gingerbread', 8.2, 0.8), 'q': M('gingerbread', 6.6, 0.8),
    'M': M('red', 8.0, 0.8), 'm': M('red', 6.6, 0.8), 'G': M('green', 8.0, 0.8),
    'W': M('plaster', 7.4, 0.8), 'w': M('plaster', 5.8, 0.8),
    'R': M('straw', 7.6, 0.85), 'r': M('straw', 5.8, 0.85),
    'B': M('straw', 5.8, 0.85), 'b': M('straw', 4.2, 0.85), 'd': M('straw', 2.8, 0.7),
}

CORN = ["........HH..",
        "..YKYKYKhHH.",
        ".KYKYKYKYhh.",
        "..kKkKkKkhHH",
        "........hh.."]
CORN_LEGEND = {'Y': M('brass', 7.6, 0.85), 'K': M('brass', 6.0, 0.85), 'k': M('brass', 4.8, 0.85),
               'H': M('green', 8.4, 0.85), 'h': M('green', 6.6, 0.85)}

CUP = [".AAAAAAA.",
       "LaaaaaaaE",
       "LAAAAAAAE",
       "LAAAAAAAE",
       ".LAAAAAE.",
       "..LAAAE..",
       "...LAE...",
       "....A....",
       "....A....",
       "...LAE...",
       "..LAAAE.."]
CUP_LEGEND = {'A': M('brass', 5.8, 0.95), 'a': M('brass', 3.0, 0.95), 'L': M('brass', 7.4, 0.95),
              'E': M('brass', 4.0, 0.95)}

GIFTS = ["..T.T......",
         ".RRTRR.....",
         ".rrTrr.....",
         "PPPPPPPPPPP",
         "SSSSSSSSSSp",
         "QQQQQQQQQQQ"]
GIFTS_LEGEND = {'T': M('red', 7.0, 0.85), 'R': M('wax', 7.6, 0.85), 'r': M('wax', 6.0, 0.85),
                'P': M('green', 5.6, 0.85), 'Q': M('green', 3.2, 0.8), 'p': M('green', 4.0, 0.8),
                'S': M('wax', 7.4, 0.85)}


# ---- the art version's kente runner

KENTE = {'y': ('brass', 5.6), 'G': ('green', 4.8), 'r': ('red', 5.6), 'k': ('ebony', 2.0)}
KENTE_BLOCKS = [["GyGyG", "GyGyG", "GyGyG", "GyGyG"],
                ["rrrrr", "kkkkk", "yyyyy", "kkkkk"],
                ["kryrk", "kryrk", "kryrk", "kryrk"],
                ["yyyyy", "GGGGG", "rrrrr", "GGGGG"]]


def kente_runner(v, x0, x1, y0):
    """A kente runner hung across the wall: a gold and black border, then blocks that
    alternate between warp stripes and weft bars in green, red, black and gold, and a
    short fringe."""
    pl = v.base
    for x in range(x0 - 1, x1 + 2):
        pl.put(x, y0 - 1, M('timber', 4.6, 0.8))
    for y in range(y0, y0 + 10):
        for x in range(x0, x1 + 1):
            if y in (y0, y0 + 9):
                ch = 'y' if (x - x0) % 2 else 'k'
            else:
                row = (y - y0 - 1) // 4
                b = ((x - x0) // 5 + 2 * row) % 4
                ch = KENTE_BLOCKS[b][(y - y0 - 1) % 4][(x - x0) % 5]
            ramp, st = KENTE[ch]
            pl.put(x, y, M(ramp, st, 0.85))
    for x in range(x0, x1 + 1, 2):
        pl.put(x, y0 + 10, M('brass', 4.0, 0.8))


# ---- the picture

def paint(v):
    wall(v)
    glass = window(v)
    bendera(v, 54, 6)
    if v.art:
        kente_runner(v, 16, 48, 8)
    table(v)
    mkeka(v)
    sprite(v, 0, 38, BASKET, BASKET_LEGEND)
    sprite(v, 53, 39, CUP, CUP_LEGEND)
    kinara(v)
    sprite(v, 16, 52, CORN, CORN_LEGEND)
    sprite(v, 36, 52, [r[::-1] for r in CORN], CORN_LEGEND)
    sprite(v, 50, 51, GIFTS, GIFTS_LEGEND)
    # the wall hidden behind the room's things keeps one colour, so the backdrop stays whole
    for p in list(v.back.px):
        if p in v.base.px:
            v.back.px[p] = C(v.colour(v.back.px[p], p[0], p[1], 0))
    v.lights.append(candlelight(face=not v.art))
    v.tints.append((warmth(face=not v.art), wk.LAMPLIGHT))
    v.anim('flames', flames(), lit=False)
    fall = wk.snowfall(FRAMES, (WIN.x0, WIN.y0, WIN.x1, WIN.y1), 7, seed=6, speed=1, sway=0.5)
    v.anim('snow', [{p: c for p, c in f.items() if p in glass} for f in fall], lit=False)


if __name__ == '__main__':
    wk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
