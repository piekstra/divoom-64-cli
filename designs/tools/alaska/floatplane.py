"""floatplane: Floatplane, the second of Alaska. A mountain lake in the gold of early morning, so still that a steep snowy
range and the dark spruce on the far shore stand in it upside down. On the near shore a small wooden dock, and a
canoe tied to it.

The story, once a loop: the lake lies still. A red and white floatplane taxies in from the left, gathers speed, comes up
onto its floats and lifts away to the right, a few drops falling behind it. Its wake opens in a long V, and behind
the V the reflection breaks into slow bands. When the wake comes to the near shore the canoe rocks at its rope. The
bands settle, and the mirror is whole again as the loop joins.

The aeroplane is our own: a high wing, a round nose and two long floats on struts, seen from the side, so that the wing is a
short thick bar over the cabin and never crosses anything. Its propeller is a still, pale disc, edge on. One
drawing serves every pose: tilted() slides its columns up, a whole pixel at a time, as the nose rises. On the face the
range stands low behind the date and high at the sides, and the aeroplane stays below row 28 until it is past the clock.

How it is kept calm. The lake is one exact reflection of what stands above it. Where the wake has been, each two rows
of it slide at most three pixels, in one slow wave, and is softened along the row at the same time, so that the
snow's edges grow paler where they move. Everything changes on even frames only."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alaska_kit as ak  # noqa: E402
from alaska_kit import N, mix, noise, tone, vnoise  # noqa: E402

SLUG = 'floatplane'
META = {"title": "Floatplane", "category": "nature",
        "description": "A red floatplane lifts off a still mountain lake, and its wake breaks the mirrored peaks into "
                       "slow bands. #alaska #floatplane #pixelart"}

# rows, for the art version and the face: the last row of the far shore, and the line the floats run along
SHORE = {True: 31, False: 37}
RUN = {True: 45, False: 48}


# ---- the aeroplane. R sunlit red, r red, d dark red, W white, w its shade, g glass, G lit glass, k strut, n nose
#      F float, f its side, s its keel, p the propeller's disc

PLANE = {'R': '#F4603C', 'r': '#D8301F', 'd': '#8E1A24', 'W': '#FFFAEC', 'w': '#B9BED0', 'g': '#26405E', 'G': '#8CC4D8',
         'k': '#4C4866', 'n': '#4A4658', 'F': '#FFF6E2', 'f': '#C2C4D0', 's': '#6C7590'}
LEVEL = ["RR......................",
         "RRR.....WWWWWWWWWW......",
         "RRrr....wwwwwwwwwww.....",
         ".RRrr....RggGrggG.......",
         "WWWWRRRRRRggGrgggGRR...p",
         "wwwRrrrrrrrrrrrrrrrRRR.p",
         "...WWWWWWWWWWWWWWWWWWRnp",
         "....rrrrrrrrrrrrrrrrrrnp",
         "......ddddddddddddddd..p",
         "........k.....k........p",
         ".......k.....k..........",
         "...FFFFFFFFFFFFFFFFFFFF.",
         "....ffffffffffffffffff..",
         "......sssssssssssss....."]
WIDE, DEEP = len(LEVEL[0]), len(LEVEL)
STEP = 8                # the column the floats ride on, where the nose is lifted from


def tilted(rows, rise):
    """The drawing with its nose up: each column slides by whole pixels, `rise` rows over its whole length.
    Returns {(column, row): character}."""
    return {(i, j - math.floor((i - STEP) * rise / (WIDE - 1) + 0.5)): ch
            for j, row in enumerate(rows) for i, ch in enumerate(row) if ch != '.'}


# (first frame, left column, height of the floats over the water, rise of the nose); -1 is low in the water
TRACK = {
    True: [(4, -22, -1, 0), (6, -18, -1, 0), (8, -14, -1, 0), (10, -10, -1, 0), (12, -6, -1, 0), (14, -1, -1, 1),
           (16, 4, -1, 2), (18, 9, 0, 2), (20, 15, 0, 2), (22, 21, 2, 3), (24, 26, 5, 5), (26, 31, 9, 5), (28, 36, 13, 5),
           (30, 41, 17, 5), (32, 46, 21, 5), (34, 51, 25, 5), (36, 56, 29, 5), (38, 61, 33, 5)],
    False: [(4, -22, -1, 0), (6, -18, -1, 0), (8, -14, -1, 0), (10, -10, -1, 0), (12, -6, -1, 0), (14, -1, -1, 1),
            (16, 4, -1, 2), (18, 9, 0, 2), (20, 15, 0, 2), (22, 20, 1, 2), (24, 25, 2, 3), (26, 30, 3, 3), (28, 35, 4, 3),
            (30, 40, 5, 3), (32, 45, 6, 3), (34, 50, 8, 4), (36, 55, 11, 4), (38, 60, 14, 4)]}
GONE = 40


def plane(f, worth, k, art, water):
    """The aeroplane in its pose at frame k, its reflection first, while it is near the water."""
    if not TRACK[art][0][0] <= k < GONE:
        return
    _, x, up, rise = [t for t in TRACK[art] if t[0] <= k][-1]
    top = RUN[art] - up - DEEP + 1
    px = {(x + i, top + j): ch for (i, j), ch in tilted(LEVEL, rise).items()}
    seen = 0.62 * max(0.0, 1 - max(0, up) / 12)
    for (i, j), ch in px.items():
        p = (i, 2 * RUN[art] + 1 - j)
        if j <= RUN[art] and seen > 0 and water(*p):
            f[p] = mix(f[p], mix(PLANE.get(ch, '#D8DCD8'), '#2C5C74', 0.3), seen * (0.35 if ch == 'p' else 1))
    for (i, j), ch in px.items():
        if (i, j) in f and j <= RUN[art]:
            if ch == 'p':
                f[(i, j)] = mix(f[(i, j)], '#FFF8E4', 0.5)
            else:
                f[(i, j)] = PLANE[ch]
            worth[(i, j)] = ak.HEAD


# ---- what stands still

def peaks(summits, base, air, seed, slope=0.95):
    """A steep range from its summits, down to row `base`: each has a lit face and a shaded one, parted by a ridge that
    wanders down, with gullies that run away from it. Bare rock shows through the snow, more of it the lower."""
    out = {}

    def crest(s, x):
        return s[1] + abs(x - s[0]) * slope + 2.2 * (vnoise(x, s[0], 2.2, seed) - 0.4) * (x != s[0])
    for x in range(N):
        own = min(summits, key=lambda s: crest(s, x))
        top = max(0, round(crest(own, x)))
        for y in range(top, base + 1):
            down = y - own[1]
            ridge = own[0] + (vnoise(down, own[0], 3.0, seed + 3) - 0.4) * min(6.0, 0.7 * down)
            lit = x <= ridge
            rib = vnoise(x + 0.75 * down * (1 if lit else -1), y * 0.25, 2.1, seed + 5)
            bare = vnoise(x + 0.75 * down * (1 if lit else -1), y * 0.4, (1.7, 2.5), seed + 9)
            if bare > 1.12 - 0.036 * down and y > top + 1:
                c = tone('ak_far', 3.6 if lit else 1.2)
            elif lit:
                c = tone('ak_snow_sun', 5.2 + 4.8 * rib)
            else:
                c = tone('ak_snow_shade', 3.0 + 4.6 * rib)
            out[(x, y)] = ak.hazed(c, air[0] + (air[1] - air[0]) * max(0, down) / max(1, base - own[1]))
    return out


def behind(art):
    """Sky, range and far shore."""
    f, shore = ak.ground(ak.SKIES['gold morning']), SHORE[art]
    if art:
        for (x, y), c in list(f.items()):           # the sun is low, off the left edge
            f[(x, y)] = mix(c, '#FFF6D0', 0.7 * max(0, 1 - math.hypot(x + 2, (y - 17) * 1.2) / 32) ** 1.3)
        ak.lay(f, peaks([(20, 3), (35, 11), (49, 18), (61, 21)], shore, (0.0, 0.34), 4))
    else:
        ak.lay(f, peaks([(3, 12), (17, 26), (29, 27), (42, 27), (59, 11)], shore, (0.0, 0.3), 4))
    ak.lay(f, ak.spruces(0, 63, shore, 3, 7 if art else 6, gap=2, seed=5, far=0.12, haze='#A8BCB0',
                        tones=(1.6, 4.8), floor=3))
    ak.lay(f, ak.spruces(-1, 9, shore, 7, 11, gap=3, seed=9, floor=3, tones=(0.9, 5)))
    ak.lay(f, ak.spruces(53, 64, shore, 7, 12, gap=3, seed=12, floor=3, tones=(0.9, 4.6)))
    for x in range(N):                              # a pale line of shore, and the same again in the water
        f[(x, shore)] = mix(f[(x, shore)], '#F0D8A0', 0.45 + 0.35 * vnoise(x, 3, 4, 8))
    return f


# ---- the lake

def passing(art):
    """For each column, the frame at which the floats went by; past the lift-off, when the last ripple comes to it."""
    floats = [(k + 1, x + 10) for k, x, up, _ in TRACK[art] if up <= 0]
    out = {}
    for x in range(N):
        after = [i for i, (_, at) in enumerate(floats) if at >= x]
        if not after:
            out[x] = floats[-1][0] + (x - floats[-1][1]) * 0.9
        elif after[0] == 0:
            out[x] = floats[0][0]
        else:
            (k0, x0), (k1, x1) = floats[after[0] - 1], floats[after[0]]
            out[x] = k0 + (k1 - k0) * (x - x0) / (x1 - x0)
    return out


NEAR, FAR = 1.0, 0.45      # rows a frame that the wake's two arms spread, towards us and away
PASSING = {art: passing(art) for art in (True, False)}


def wake(x, y, k, art):
    """(how broken the water is, 0..1; how bright the wake's crest is, -1..1) at a pixel and frame."""
    out = y - RUN[art]
    age = k - PASSING[art][x] - (out / NEAR if out > 0 else -out / FAR)
    rest = 1 - ak.ease((k - 33) / 13)
    if age <= -3 or k < TRACK[art][0][0]:
        return 0.0, 0.0
    crest = max(0.0, 1 - abs(age - 0.6) / 2.6) - 0.55 * max(0.0, 1 - abs(age - 5.0) / 2.8)
    far = max(0.0, 1 - abs(out) / 22) * rest
    return ak.ease(age / 5) * rest, crest * far


_STILL, _LAKE = {}, {}


def lake(art):
    """The lake at rest, {(x, y): colour}: all that stands above it, upside down and a little deeper in colour."""
    still, shore, out = _STILL[art], SHORE[art], {}
    for y in range(shore + 1, N):
        j = y - shore
        for x in range(N):
            c = still[(x, shore + 1 - j)]
            r, g, b = ak.rgb(c)
            out[(x, y)] = mix(ak.hexc((round(0.96 * r), round(0.95 * g), b)), '#5CA8C0', 0.08 + 0.4 * j / (N - shore))
    return out


def water(f, k, art):
    flat = _LAKE[art]

    def at(x, y):
        return flat[(min(N - 1, max(0, x)), y)]
    for (x, y), c in flat.items():
        broken, crest = wake(x, y, k, art)
        if broken > 0.02:
            turn = 2 * math.pi * ((y // 2) / 3.5 + vnoise(x, 1, 26, 5) * 0.5 - k / 20)
            c = at(x + round(2.6 * broken * math.sin(turn)), y)
            side = mix(at(x - 3, y), at(x + 3, y), 0.5)
            c = mix(c, side, 0.5 * broken)
            band = math.sin(turn + 1.2) * broken
            c = mix(c, '#F6EBCB' if band > 0 else '#1C4C68', 0.24 * abs(band))
        if abs(crest) > 0.02:
            c = mix(c, '#FFFBE8' if crest > 0 else '#1C4C68', (0.62 if crest > 0 else 0.4) * abs(crest))
        f[(x, y)] = c


def foam(f, k, art):
    """White water at the floats' heels while they run, and the drops that fall from them after the lift."""
    for first, x, up, _ in TRACK[art]:
        if first == k and up <= 0:
            fast = min(1.0, max(0, first - 8) / 8)
            for i in range(-round(3 + 5 * fast), 4):                    # a streak behind the heel of the floats
                for j in range(2 if fast == 1 and -3 <= i < 3 else 1):
                    p = (x + 5 + i, RUN[art] - j)
                    if p in f:
                        f[p] = mix(f[p], '#FFFFF4', (0.5 + 0.4 * fast) * (1 + min(0, i) / 11) * (0.7 if j else 1))
            for i in range(round(4 + 6 * fast)):                        # and one under their bows
                p = (x + 20 - i, RUN[art])
                if p in f and first < 18:
                    f[p] = mix(f[p], '#FFFFF4', 0.75 * (1 - i / 12))
    for first, x, row in DROPS[art]:
        if first == k and (x, row) in f:
            f[(x, row)] = mix(f[(x, row)], '#FFFFF4', 0.8)


def falling_drops(art):
    """(first frame, column, row) of each drop, two frames in a place, from the floats down to the lake."""
    out = []
    for late, (k, x, up, rise) in enumerate([t for t in TRACK[art] if t[2] > 0][:3]):
        for i in (7, 12, 16)[:3 - late // 2]:
            row = RUN[art] - up + 1 - (i - STEP) * rise // WIDE
            out += [(k + 2 * n, x + i, row + fall) for n, fall in enumerate((0, 1, 3, 6, 10)) if row + fall <= RUN[art] + 1]
    return out


DROPS = {art: falling_drops(art) for art in (True, False)}


# ---- the near shore

def wood(s):
    return tone('ak_wood', s)


CANOE = {'L': wood(9.4), 'm': tone('ak_green', 3.6), 'd': tone('ak_green', 1.9)}
BOAT = ["L..............L",
        "LL...........LLm",
        ".mLLLLLLLLLLLmm.",
        "..mmmmmmmmmmmd..",
        "...dddddddddd..."]
HEELED = {0: BOAT, 1: ["...............L",
                       "L............LLm",
                       "LLLLLLLLLLLLLmm.",
                       ".mmmmmmmmmmmmd..",
                       "..ddddddddddd..."],
          -1: ["L...............",
               "LL............LL",
               ".mLLLLLLLLLLLLm.",
               "..mmmmmmmmmmmmm.",
               "...ddddddddddd.."]}
# (first frame, which end is up, rows up)
ROCK = [(0, 0, 0), (30, -1, 0), (32, 0, -1), (34, 1, 0), (38, -1, 0), (42, 0, 0)]
BOAT_X = 15


def dock(f, worth, k, art):
    d = 0 if art else 1
    deck = 55 + d
    for x in range(36, N):                                      # its shadow and reflection on the water
        for y in range(deck + 4, min(N, deck + 7)):
            f[(x, y)] = mix(f[(x, y)], '#142C40', 0.62 - 0.14 * (y - deck - 4))
    for x0 in (38, 48, 58):
        ak.lay(f, ak.rect(x0, deck + 4, x0 + 1, 62, lambda x, y, a=x0: wood(3.4 if x == a else 1.2)))
    for x in range(36, N):
        for j in range(4):
            gap = (x + j) % 5 == 0
            f[(x, deck + j)] = wood((8.4 if j == 0 else 7.3 if j < 3 else 2.6) - (1.6 if gap and j < 3 else 0)
                                    + 0.8 * (noise((x + j) // 5, 1, 6) - 0.5) * (j < 3))
    ak.lay(f, ak.rect(37, deck - 4, 38, deck + 1, lambda x, y: wood((7.4 if x == 37 else 3.0) + 1.5 * (y == deck - 4))))
    _, tip, up = [r for r in ROCK if r[0] <= k][-1]
    y = 55 + d + up
    for j, (a, b, c) in enumerate(((3, 12, CANOE['d']), (2, 13, CANOE['m']), (1, 14, CANOE['L']))):     # its reflection
        for i in range(a, b + 1):
            p = (BOAT_X + i, y + 5 + j)
            if p in f:
                f[p] = mix(f[p], mix(c, '#1C4C68', 0.35), 0.75 - 0.17 * j)
    ak.lay(f, {p: wood(8.6) for p in ak.line(BOAT_X + 15, y + (tip == -1), 36, deck - 2)})
    ak.place(f, worth, HEELED[tip], CANOE, BOAT_X, y)


def stones(f, art):
    """A few boulders and some grass in the left corner, the sun on their tops."""
    for cx, top, half, seed in ((9, 60, 5, 7), (2, 57, 6, 3)):
        for x in range(max(0, cx - half), cx + half + 1):
            u = (x - cx) / half
            crown = round(top + 6 * abs(u) ** 2.6)
            for y in range(crown, N):
                f[(x, y)] = tone('ak_rock', (8.4 if y == crown else 6.6 if y == crown + 1 else 4.6) - 1.6 * (u > 0.35)
                                 - 1.2 * (y > crown + 3) + 0.8 * (vnoise(x, y, 2.5, seed) - 0.5))
    for x, h in enumerate((5, 4, 6, 3, 4, 2, 1)):
        for i in range(h):
            f[(x + (i > 3), 57 - i + (x > 4))] = tone('ak_grass', 2.6 + (4.6 * (i + 1) / h) - 0.9 * (x % 2))


def frame(k, art):
    if art not in _STILL:
        _STILL[art] = behind(art)
        _LAKE[art] = lake(art)
    f, worth, pose = dict(_STILL[art]), {}, ak.even(k)
    water(f, pose, art)
    plane(f, worth, pose, art, lambda x, y: 0 <= x < N and SHORE[art] < y < N)
    foam(f, pose, art)
    dock(f, worth, pose, art)
    stones(f, art)
    return f, worth


KEYS = [0, 10, 16, 20, 22, 28, 34, 42]

if __name__ == '__main__':
    problems, code = ak.build(SLUG, frame, META, text='dark')
    ak.review(SLUG, KEYS)
    ak.finish(problems, code)
