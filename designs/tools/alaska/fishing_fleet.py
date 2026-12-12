"""fishing-fleet: Fishing Fleet, the thirteenth of Alaska. A small working harbour late on a summer evening, in gold light
with the first rose and violet in the sky. Four round, sturdy fishing boats lie at their floats: a blue one near by, 29
px long, with orange buoys along its rail and a coil of rope on its after deck, a red one behind it, and a green and a
white one far off. Crab pots stand on the dock with their floats on top. Behind are dark wooded slopes and a snowy peak
that holds the last sun.

The story, once a loop: the harbour lies still. A sea otter drifts out on its back from behind the blue boat with a shell
on its chest, cracks it with three small taps, eats, rolls over once and comes up head first with wet fur. A gull hops down to a
lower post to see whether there is anything left, and back up again. The red boat's window warms and fades. The otter
drifts on under the dock, and all is as it was.

The boats are drawn bow to the right by hull(), house() and mast(), and the red and the white one are then turned round.
Each rocks once or twice a loop in its own time: first one end goes down a row, then the other, then the first comes up,
so a pixel at a bright edge changes once each way. Their reflections slide sideways in pairs of rows. Everything that
moves changes on even frames only. Masts are plain poles with one raked line, so that no pose makes a cross."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alaska_kit as ak  # noqa: E402
from alaska_kit import N, mix, noise, stops_colour, tone, vnoise  # noqa: E402

SLUG = 'fishing-fleet'
META = {"title": "Fishing Fleet", "category": "everyday",
        "description": "Fishing boats rock at their floats in the last gold of a summer evening, while a sea otter cracks "
                       "its supper among them. #alaska #boats #pixelart"}

SKY = [(0, '#AC9CCC'), (9, '#CCA8C8'), (18, '#ECB4AC'), (27, '#FAC088'), (36, '#FFD070'), (63, '#FFD070')]
HAZE = '#E8A890'
SHORE = {True: 34, False: 38}


# ---- what stands still

def peak(summits, base, air, seed, slope=0.95):
    """A steep range from its summits down to row `base`: a face in the last sun and one in violet shade, parted by a ridge
    that wanders down, with gullies that run away from it and rock between them."""
    out = {}

    def crest(s, x):
        return s[1] + abs(x - s[0]) * slope + 2.2 * (vnoise(x, s[0], 2.2, seed) - 0.4) * (abs(x - s[0]) > 1)
    for x in range(N):
        top = max(0, round(min(crest(s, x) for s in summits)))
        for y in range(top, base + 1):
            own = min(summits, key=lambda s: crest(s, x - 0.35 * (y - s[1]) + 5 * vnoise(y, 3, 3, seed) if y > top + 1 else x))
            down = y - own[1]
            ridge = own[0] + (vnoise(down, own[0], 3.0, seed + 3) - 0.4) * min(6.0, 0.7 * down)
            lit = x <= ridge
            rib = vnoise(x + 0.75 * down * (1 if lit else -1), y * 0.25, 2.1, seed + 5)
            bare = vnoise(x + 0.75 * down * (1 if lit else -1), y * 0.4, (1.7, 2.5), seed + 9)
            if bare > 1.1 - 0.034 * down and y > top + 1:
                c = '#A87088' if lit else '#62588E'
            elif lit:
                c = tone('ak_snow_sun', 4.0 + 5.6 * rib)
                c = mix(c, '#FFB468', 0.5 - 0.2 * rib)
            else:
                c = mix(tone('ak_snow_shade', 3.2 + 4.2 * rib), '#A078B0', 0.38)
            out[(x, y)] = ak.hazed(c, air[0] + (air[1] - air[0]) * max(0, down) / max(1, base - own[1]), HAZE)
    return out


def wooded(crest, base, seed, size, tones, far, gap=2, step=3):
    """A hillside of spruces down to row `base`: rank upon rank, each a little nearer than the last."""
    out, x0, x1 = {}, min(crest), max(crest)
    top = min(crest.values())
    for y in range(top, base + step, step):
        y = min(y, base)
        x = x0 - int(3 * noise(y, 2, seed))
        while x <= x1:
            if y >= crest.get(x, N):
                near = (y - top) / max(1, base - top)
                h = max(3, round(size * (0.7 + 0.6 * noise(x, y, seed))))
                t = (tones[0], tones[1] * (0.6 + 0.8 * vnoise(x, y, (6, 4), seed + 2)))
                for p, c in ak.spruce(x, y, h, tones=t, far=far * (1 - 0.6 * near), haze=HAZE, seed=x + y).items():
                    if x0 <= p[0] <= x1 and p[1] <= base:
                        out[p] = c
            x += gap + (noise(x, y, seed + 4) > 0.55)
    for x in range(x0, x1 + 1):
        for y in range(crest[x], base + 1):
            out.setdefault((x, y), ak.hazed(tone('ak_spruce', tones[0] + 0.3), far * 0.6, HAZE))
    return out


def ridge(points, seed, rough=1.6):
    """{column: row} along straight runs between points, a little uneven."""
    out = {}
    for (xa, ya), (xb, yb) in zip(points, points[1:]):
        for x in range(xa, xb + 1):
            out[x] = round(ya + (yb - ya) * (x - xa) / (xb - xa) + rough * (vnoise(x, 1, 3.5, seed) - 0.5))
    return {x: y for x, y in out.items() if 0 <= x < N}


def behind(art):
    f, s = ak.ground(SKY), SHORE[art]
    for (x, y), c in list(f.items()):                       # the sun has gone behind the hill on the left
        f[(x, y)] = mix(c, '#FFE090', 0.6 * max(0, 1 - math.hypot((x + 2) * 0.8, (y - s + 6) * 1.5) / 36) ** 1.2)
    if art:
        for x0, x1, y in CLOUDS:
            for x in range(max(0, x0), min(N, x1)):
                u = (x - x0) / (x1 - x0)
                f[(x, y)] = mix(f[(x, y)], '#FFD0A0', 0.6 * math.sin(math.pi * u))
                if 0.2 < u < 0.7:
                    f[(x, y + 1)] = mix(f[(x, y + 1)], '#D48CA8', 0.45 * math.sin(math.pi * (u - .2) / .5))
        ak.lay(f, peak([(38, 4), (53, 16)], s, (0.0, 0.3), 4))
        ak.lay(f, wooded(ridge([(-1, 20), (9, 23), (20, 30), (30, s)], 5), s, 3, 5, (0.8, 3.0), 0.16))
        ak.lay(f, wooded(ridge([(36, s), (46, 29), (56, 23), (64, 18)], 8), s, 6, 5, (1.5, 6.6), 0.14))
    else:
        ak.lay(f, peak([(62, 6)], s, (0.0, 0.3), 4, 1.3))
        ak.lay(f, wooded(ridge([(-1, 22), (8, 29), (20, 34), (30, s)], 5), s, 3, 5, (0.8, 3.0), 0.16))
        ak.lay(f, wooded(ridge([(36, s), (46, 34), (56, 30), (64, 25)], 8), s, 6, 5, (1.5, 6.6), 0.14))
    for x in range(N):
        f[(x, s)] = mix(f[(x, s)], '#F0B878', 0.4 + 0.35 * vnoise(x, 3, 4, 8))
    for x in range(12, 37):                                 # the far float that the small boats lie at
        f[(x, s + 2)] = wood(7.6 - 1.2 * (x % 6 == 0))
        f[(x, s + 3)] = wood(2.2)
    for x in (16, 25):
        f[(x, s + 1)], f[(x, s)], f[(x, s - 1)] = wood(5), wood(6), wood(8)
    ak.lay(f, ak.sprite(["bw..", ".waa", ".ss."], GULL, 23, s - 4))          # a gull far off on one of its posts
    return f


CLOUDS = [(-6, 22, 9), (8, 26, 13), (46, 70, 6)]
_STILL, _LAKE = {}, {}


SEA = [(0, '#F8B87C'), (14, '#E8A890'), (28, '#B898BC'), (44, '#7C8CC8'), (64, '#4C74B4')]


def lake(art):
    """The harbour at rest: all that stands behind it, upside down, drawn out along each row, and bluer towards us."""
    still, s, out = _STILL[art], SHORE[art], {}
    for y in range(s + 1, N):
        j = y - s
        up = s - 1 - (j // 2 * 2) * 1.2
        for x in range(N):
            c = None
            for n, i in enumerate((0, -1, 1, -3, 3, -5, 5, -8, 8)):
                q = still[(min(N - 1, max(0, x + i)), max(0, round(up)))]
                c = q if c is None else mix(c, q, 1 / (n + 1))
            out[(x, y)] = mix(c, stops_colour(SEA, 64 * j / (N - s)), 0.3 + 0.4 * min(1, j / 9))
        if j in (2, 3):
            for x in range(12, 37):
                out[(x, y)] = still[(x, y)]
    return out


def water(f, k, art):
    """Long slow bands of gold and blue, two rows at a time."""
    for (x, y), c in _LAKE[art].items():
        if y <= SHORE[art] + 3:
            f[(x, y)] = c
            continue
        j = y // 2
        long = vnoise(x + 7 * j, j, (19, 1), 21) - 0.5
        band = math.sin(2 * math.pi * (k / ak.FRAMES + j / 4.5 + 0.5 * vnoise(x, j, (24, 1), 9)))
        c = mix(c, mix('#FFD090', '#FFBCB0', min(1, (y - SHORE[art]) / 18)) if long > 0 else '#4068A8', min(0.5, 1.15 * abs(long)))
        f[(x, y)] = mix(c, '#FFE2A8' if band > 0 else '#2C5C8C', 0.13 * abs(band))


# ---- the boats, as pixels round (0, 0): the stern's corner at the waterline, the bow to the right

PAINT = {'blue': ['#14224C', '#1E3C78', '#2C60A4', '#4C8CC8', '#8CC0E0'],
         'red': ['#4C0E24', '#8C1E28', '#C83A2C', '#EC6440', '#FFA870'],
         'green': ['#0C2A2C', '#164438', '#23644C', '#48906A', '#90C090'],
         'gold': ['#8C5420', '#C88430', '#F0B03C', '#F8CC58', '#FFEC9C'],
         'white': ['#6C6484', '#A49CB0', '#DCD0CC', '#FAECD4', '#FFF8E4']}
CREAM, SHADE, DEEP = '#FFF2D4', '#D8B8AC', '#9C8098'
GOLD, GLOW, DIM = '#FFD860', '#FFF0A8', '#4C5878'
ORANGE, ORANGE_D, ORANGE_L = '#FF7A1C', '#C04818', '#FFB458'


def hull(long, stern, waist, bow, paint, foot=1):
    """A round-bellied hull `long` px from stern to bow; stern, waist and bow: its height there."""
    p, out = PAINT[paint], {}
    for x in range(long):
        u = x / (long - 1)
        sheer = waist + (stern - waist) * max(0, 1 - u / 0.4) ** 1.6 + (bow - waist) * max(0, (u - 0.4) / 0.6) ** 1.7
        top = -round(sheer)
        for y in range(top, 1):
            down = (y - top) / max(1, -top)
            reach = (long - 1) - (0.19 * long) * max(0, down) ** 2.2        # the stem curves back to the keel
            heel = 0.06 * long * max(0, down) ** 2
            if not heel - 0.3 <= x <= reach + 0.3:
                continue
            front = max(0, x - (long - 1 - 0.3 * long)) / (0.3 * long)
            if y == top:
                c = CREAM
            elif y >= 1 - foot:
                c = mix(p[0], '#601828', 0.35)
            else:
                i = 3 if y == top + 1 else 2 if down < 0.62 else 1
                if front > 0.45 and i > 1:
                    i -= 1
                c = p[i]
                if i == 2 and x < 0.2 * long:
                    c = mix(c, p[3], 0.5)
            out[(x, y)] = c
    return out


def near_boat(art, warm=1.0):
    """The nearest, blue: 29 px long, a high wheelhouse forward, a rope on the after deck and buoys along the rail."""
    out = {}
    mast(out, 10, -7, -41, (26, -10), 2, -39 if art else -29)
    house(out, 13, -18, 10, 12, warm, 'red')
    out.update(ak.sprite(COIL, ROPE, 2, -10))
    out.update(hull(29, 7, 6, 11, 'blue'))
    for x, y in ((3, -5), (9, -4), (15, -5), (21, -6)):
        buoy(out, x, y)
    return out


ROPE = {'r': '#F4CC88', 'o': '#C08C58', 'd': '#7C4C40'}
COIL = [".rrrr.",
        "roddor",
        "orrrro",
        ".oooo."]


def buoy(out, x, y, size=3):
    for i in range(size):
        for j in range(size):
            out[(x + i, y + j)] = ORANGE_L if i == 0 and j == 0 else ORANGE_D if i == size - 1 and j == size - 1 else ORANGE


def house(out, x, y, wide, tall, warm, roof, posts=True):
    """A wheelhouse: a painted roof that overhangs, a band of lit glass, a cream wall, its right end in shade."""
    lit = mix(DIM, GOLD, warm)
    for j in range(1, tall):
        for i in range(wide):
            c = CREAM if i < wide - 2 else SHADE
            if 2 <= j <= 4 and 1 <= i <= wide - 2 and (not posts or (i - 1) % 4 != 3):
                c = mix(lit, GLOW, 0.6 * warm) if j == 2 else lit
            if j == 1:
                c = SHADE if i < wide - 2 else DEEP
            if posts and j >= 6 and i in (2, 3, 4):                 # the door
                c = PAINT[roof][2 if i < 4 else 1]
            out[(x + i, y + j)] = c
    for i in range(-1, wide + 1):
        out[(x + i, y)] = PAINT[roof][2 if i < wide - 2 else 1]
    for i in range(0, wide - (wide > 7)):
        out[(x + i, y - 1)] = PAINT[roof][4 if i < wide // 2 else 3]


def mast(out, x, foot, top, stay, w=1, tied=None):
    """A plain pole with one raked line to one side."""
    for px, py in ak.line(x + w - 1, tied or top + 2, stay[0], stay[1]):
        out[(px, py)] = '#8C6C70'
    for y in range(top, foot + 1):
        out[(x, y)] = '#FFDCA0'
        if w > 1:
            out[(x + 1, y)] = '#94604C'


def mid_boat(art, warm):
    """The red one, bow to the left."""
    out = {}
    mast(out, 7, -6, -27 if art else -19, (1, -5))
    house(out, 10, -13, 7, 9, warm, 'gold', posts=False)
    out.update(hull(22, 5, 4, 8, 'red'))
    for x, y in ((9, -3), (14, -3)):
        buoy(out, x, y, 2)
    return {(21 - x, y): c for (x, y), c in out.items()}


def far_boat(paint, roof, left=False, warm=1.0):
    out = {}
    mast(out, 5, -5, -19, (14, -6))
    house(out, 7, -9, 5, 6, warm, roof, posts=False)
    out.update(hull(16, 4, 3, 6, paint))
    return {(15 - x, y): c for (x, y), c in out.items()} if left else out


# how each boat rocks: (first frame, rows its left end is down, rows its right end is down)
ROCK = {'green': [(0, 0, 0), (10, 1, 1), (22, 0, 0)],
        'white': [(0, 0, 0), (20, 1, 1), (34, 0, 0)],
        'red': [(0, 0, 0), (4, 0, 1), (10, 1, 1), (18, 1, 0), (24, 0, 0), (32, 1, 0), (36, 1, 1), (42, 0, 0)],
        'blue': [(0, 0, 0), (14, 1, 0), (20, 1, 1), (28, 0, 1), (34, 0, 0)]}


def rocked(px, name, k, split=0):
    """A boat's pixels in its pose at frame k: the part left of column `split` and the rest each up or down by a row."""
    _, left, right = [r for r in ROCK[name] if r[0] <= k][-1]
    return {(x, y + (left if x < split else right)): c for (x, y), c in px.items()}


def lay_boat(f, px, x, line, k, deep=14, seed=0):
    """A boat at its mooring: its reflection, broken into slow bands, then what is above the water."""
    seen = {}
    for (i, j), c in px.items():
        if j <= 0:
            seen[(x + i, line + 1 - j)] = c
    for y in range(line + 1, min(N, line + deep + 1)):
        j = y - line
        slide = round((0.4 + 0.1 * j) * math.sin(2 * math.pi * (k / 48 + (y // 2) / 3.3 + seed)))
        for i in range(x - 3, x + 33):
            near = [seen[q] for e in (-1, 0, 1) if (q := (i + slide + e, y)) in seen]
            if not near or (i, y) not in f:
                continue
            c = near[0]
            for n, o in enumerate(near[1:], 2):
                c = mix(c, o, 1 / n)
            f[(i, y)] = mix(f[(i, y)], mix(c, '#3C6C98', 0.22), (0.78 - 0.5 * j / deep) * len(near) / 3)
    for (i, j), c in px.items():
        if j <= 0 and (x + i, line + j) in f:
            f[(x + i, line + j)] = c
    for i in {i for i, j in px if j == 0}:                      # a pale lap of water along the hull
        q = (x + i, line + 1)
        if q in f:
            f[q] = mix(f[q], '#FFE8B8', 0.35)


# ---- the dock: deck, posts and crab pots

def wood(i):
    return tone('ak_wood', i)


DECK, DECK_X = 54, 46
HIGH, LOW = (51, 45), (43, 51)                  # the two posts, (column, top row)


def post(f, x, top, foot):
    for y in range(top, min(N, foot + 1)):
        f[(x, y)] = wood(8.6 if y == top else 6.6 - 0.10 * (y - top))
        f[(x + 1, y)] = wood(7.0 if y == top else 2.8)


def pot(f, x, y, slant, floats=(), wide=10, tall=7):
    """A crab pot: a steel frame with slanting mesh, seen through, and the floats stowed inside it."""
    for j in range(tall):
        for i in range(wide):
            p = (x + i, y + j)
            if p not in f:
                continue
            if j in (0, tall - 1) or i in (0, wide - 1):
                f[p] = '#E8B890' if j == 0 and 0 < i < wide - 1 else '#B8847C' if i == 0 else '#40304C'
            else:
                f[p] = '#C8A098' if (i + slant * j) % 3 == 0 else mix(f[p], '#2C2444', 0.74)
    for i, j, c in floats:
        stowed(f, x + i, y + j, c)


def stowed(f, x, y, c):
    for a in range(3):
        for b in range(3):
            p = (x + a, y + b)
            if p in f:
                f[p] = FLOATS[c][0 if (a, b) == (0, 0) else 2 if (a, b) == (2, 2) else 1]


FLOATS = {'o': (ORANGE_L, ORANGE, ORANGE_D), 'y': ('#FFF0A0', '#FFC828', '#C88820')}


def dock(f, art):
    dy = 0 if art else 3
    deck = DECK + dy
    for x in range(DECK_X, N):
        for y in range(deck + 4, N):                        # the dark under the dock
            f[(x, y)] = mix(f[(x, y)], '#1C2444', 0.8 if x > DECK_X else 0.6)
    for x0 in (48, 57):
        post(f, x0, deck + 3, N)
    for x in range(DECK_X, N):
        for j in range(4):
            gap = (x + j) % 5 == 0
            f[(x, deck + j)] = wood((8.8 if j == 0 else 7.4 if j < 3 else 2.4) - (1.7 if gap and j < 3 else 0)
                                    + 0.8 * (noise((x + j) // 5, 1, 6) - 0.5) * (j < 3))
    pot(f, 54, deck - 7, 1, [(6, 3, 'o')])
    pot(f, 55, deck - 13, -1)
    for x, c in ((55, 'o'), (58, 'y'), (61, 'o')):
        stowed(f, x, deck - 16, c)
    post(f, HIGH[0], HIGH[1] + dy, deck + 2)


# ---- the gulls

GULL = {'w': '#FFFCF0', 's': '#DCD4DC', 'a': '#6C6C98', 'b': '#F0A030', 'k': '#2A2440', 'l': '#D88838'}
SIT = ["..ww....",
       "bwkw....",
       "..wwaaa.",
       "..swwaak",
       "...sww..",
       "....l..."]
PEER = ["........",
        "..ww....",
        ".wkwaaa.",
        "bwwwwaak",
        "...sww..",
        "....l..."]
HOP = ["..ww.aak",
       "bwkwaaa.",
       "..wwaa..",
       "..swwwk.",
       "...ss...",
       "........"]
GULLS = [(0, SIT, 48, 39), (24, HOP, 43, 41), (26, PEER, 40, 45), (34, SIT, 40, 45), (40, HOP, 43, 40), (42, SIT, 48, 39)]


def gulls(f, worth, k, art):
    _, rows, x, y = [g for g in GULLS if g[0] <= k][-1]
    ak.place(f, worth, rows, GULL, x, y + (0 if art else 3), eyes='k', head='wb')


# ---- the otter, from the side: on its back, its head at the right and lifted, looking along its own chest.
#      m head, l cheek and muzzle, a ear, n nose, e eye, c the eye shut; t belly, b flank, d underside, f hind feet, p paws;
#      s the shell; M L D the same fur wet, w drops of water

OTTER = {'m': '#A87850', 'l': '#C89C70', 'a': '#744830', 'n': '#3A1E20', 'e': '#1C1020', 'c': '#744830', 't': '#B48660',
         'b': '#7C5038', 'd': '#5C3830', 'f': '#54302C', 'p': '#4C2C28', 's': '#D4E4EC', 'M': '#7C5438', 'L': '#9C7450',
         'D': '#54342C', 'w': '#E4F4F8'}
REST = ["............",
        ".........mm.",
        "f.f.ssp.lmem",
        ".bbtttt.nllm",
        ".bttttttbmma",
        "..dbbbbbbdd."]
UP = [REST[0], "....ss...mm.", "f.f..pp.lmem"] + REST[3:]
EAT = REST[:2] + ["f.f.....lmem", ".bbttpssnllm", ".bttttppbmma"] + REST[5:]
CHEW = REST[:2] + ["f.f.....lmcm"] + EAT[3:]
UNDER = ["............",
         "............",
         "............",
         "..bbbbbb....",
         "fbbttttbbmm.",
         "f.dbbbbbmmem"]
BACK = ["............",
        "............",
        "............",
        "............",
        "...bmmmb....",
        "f.bbbbbbbb.."]
HEAD_UP = [".............w",
           ".........MM.",
           "........LMeM",
           "........nLLM.w",
           "......bbbMMD",
           "f.bbbbbbbMMD"]
DONE = REST[:2] + ["f.f..pp.lmem"] + REST[3:]
WET = [".............w", ".........MM.", "f.f..pp.LMeM", ".bbtttt.nLLMw", ".bttttttbMMD"] + REST[5:]
RINGED = (BACK, HEAD_UP)
# (first frame, pose, column, row)
OTTERS = [(4, REST, 16, 46), (6, REST, 19, 47), (8, REST, 22, 49), (10, REST, 25, 52), (12, UP, 28, 54), (14, REST, 28, 54),
          (16, UP, 28, 54), (18, REST, 28, 54), (20, UP, 28, 54), (22, REST, 28, 54), (24, EAT, 28, 54), (26, CHEW, 28, 54),
          (28, UNDER, 28, 54), (30, BACK, 28, 54), (34, HEAD_UP, 28, 54), (36, WET, 28, 54),
          (38, DONE, 32, 54), (40, DONE, 36, 54), (42, DONE, 40, 54), (44, DONE, 44, 54), (46, None, 0, 0)]


def otter(f, worth, k, art):
    now = [o for o in OTTERS if o[0] <= k]
    if not now or not now[-1][1]:
        return
    _, rows, x, y = now[-1]
    y += 0 if art else 3
    for i in range(-1, 13):                                 # one soft ripple along its near side
        p = (x + i, y + 6)
        if p in f:
            f[p] = mix(f[p], '#FFE8D0', 0.42 * math.sin(math.pi * (i + 2) / 15))
    if rows in RINGED:                                      # the ring where it went under
        for i, j in [(i, 3) for i in range(2, 9)] + [(0, 4), (1, 4), (9, 4), (10, 4), (11, 4), (-2, 5), (-1, 5), (12, 5), (13, 5)]:
            p = (x + i, y + j)
            if p in f:
                f[p] = mix(f[p], '#FFE8D0', 0.4)
    ak.place(f, worth, rows, OTTER, x, y, eyes='e', head='mlanMLDps')
    for i, ch in enumerate(rows[5]):                        # its underside, seen through the water
        p = (x + i, y + 5)
        if ch in 'bd' and p in f:
            f[p] = mix(f[p], '#4C6CA4', 0.3)


def frame(k, art):
    if art not in _STILL:
        _STILL[art] = behind(art)
        _LAKE[art] = lake(art)
    f, worth, e = dict(_STILL[art]), {}, ak.even(k)
    dy = 0 if art else 4
    water(f, e, art)
    lay_boat(f, rocked(far_boat('green', 'red'), 'green', e), -3, 38 + dy, e, 8, 0.2)
    lay_boat(f, rocked(far_boat('white', 'blue', left=True), 'white', e), 47, 38 + dy, e, 8, 0.6)
    warm = ak.ease((e - 18) / 10) * (1 - ak.ease((e - 38) / 9))
    lay_boat(f, rocked(mid_boat(art, warm), 'red', e, 13), 27, 44 + dy, e, 12, 0.4)
    if e < 12:
        otter(f, worth, e, art)
    lay_boat(f, rocked(near_boat(art), 'blue', e, 12), 0 if art else -2, 54 + dy, e, 12, 0.0)
    if e >= 12:
        otter(f, worth, e, art)
    dock(f, art)
    post(f, LOW[0], LOW[1] + (0 if art else 3), N)
    gulls(f, worth, e, art)
    return f, worth


KEYS = [0, 8, 12, 14, 24, 30, 34, 40]

if __name__ == '__main__':
    problems, code = ak.build(SLUG, frame, META, text='dark')
    ak.review(SLUG, KEYS)
    ak.finish(problems, code)
