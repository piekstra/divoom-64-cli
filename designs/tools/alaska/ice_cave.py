"""ice-cave: Ice Cave, the ninth of Alaska. Inside a glacier: a tunnel of scalloped ice winds away to an uneven opening
low on the left, where pale daylight comes in. The ice runs from near-white at the mouth through aqua and electric blue
to deep indigo nearest the viewer, and a shallow meltwater stream mirrors the light over dark pebbles.

The story, once a loop: a hiker in an orange jacket and helmet walks in from the daylight with a lamp, stops, and lifts
it. Deep in the blue wall ahead the hollows of the ice warm to honey and lilac, and a trail of trapped bubbles glitters, each lighting
once. The hiker looks up and round, lowers the lamp and walks on behind the near wall while the patch fades. A drop
falls from the ceiling and makes a ring in the stream, and the hiker comes in again.

The cave is four arches of ice, one behind another, each lighter than the one before it. Every arch is dimpled with
hollows, larger the nearer they are. The light comes from the opening, so a hollow's far side catches it and its near
side lies in shade. Ripples of light slide over the ice twice a loop in close tones. On the face the roof hangs lower
and its hollows are fainter, so that the clock has a calm, deep blue ceiling; nothing there moves."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alaska_kit as ak  # noqa: E402
from alaska_kit import N, mix, noise, tone, vnoise  # noqa: E402

SLUG = 'ice-cave'
META = {"title": "Ice Cave", "category": "nature",
        "description": "Light ripples over the blue hollows of a glacier cave, and a hiker's lamp warms the ice. "
                       "#alaska #glacier #pixelart"}

ak.register_ramps({
    'ak_cave_ice': ak.make_ramp(['#0D0E3A', '#171C6A', '#1B3AA8', '#1C6CD8', '#2CA6EA', '#7CD8F2', '#D2F4F4', '#FFFDF0'], 15),
    'ak_cave_lilac': ak.make_ramp(['#4C60CC', '#8488E0', '#B8A4E8', '#E4C4EC', '#F8E4F0']),
    'ak_cave_honey': ak.make_ramp(['#C098D4', '#E8B4C8', '#FCD0B0', '#FFE4AC', '#FFF4D0']),
    'ak_cave_stone': ak.make_ramp(['#0C1030', '#1C2450', '#34447C', '#5C7CB0', '#A8D0E4'])})


def ice(s):
    return tone('ak_cave_ice', s)


# ---- the cave: the holes one looks through, from the nearest arch to the daylight, as corners of smooth curves

HOLES = {
    True: [[(-12, 70), (-12, 2), (8, -8), (38, -6), (54, 5), (61, 22), (62, 42), (59, 70)],
           [(-8, 62), (-5, 30), (3, 15), (15, 8), (31, 6), (44, 12), (52, 25), (54, 40), (52, 60)],
           [(2, 54), (3, 37), (7, 25), (16, 18), (26, 17), (36, 22), (42, 31), (44, 42), (44, 54)],
           [(9, 50), (8, 39), (10, 31), (14, 26), (19, 25), (23, 29), (24, 35), (23, 41), (25, 50)]],
    False: [[(-12, 70), (-12, 2), (8, -8), (38, -6), (56, 5), (62, 22), (62, 42), (59, 70)],
            [(-8, 62), (-6, 40), (1, 31), (13, 27), (30, 25), (44, 27), (52, 33), (54, 43), (52, 60)],
            [(2, 54), (3, 42), (7, 34), (16, 30), (26, 29), (36, 31), (42, 36), (44, 44), (44, 54)],
            [(9, 50), (8, 42), (10, 37), (14, 33), (19, 32), (23, 35), (24, 39), (23, 43), (25, 50)]]}
LIGHT = (17, 37)                                        # where the daylight comes from
# each arch's light beside the next hole and at its own outer edge (ramp steps), its hollows' size in px and their depth
ARCHES = [(4.0, 0.8, 9.0, 1.5), (7.0, 2.6, 7.4, 2.0), (9.6, 6.4, 5.2, 1.8), (12.2, 10.2, 3.9, 1.3)]
SEEDS = {True: (69, 89, 109, 43), False: (40, 41, 42, 43)}     # how each arch's hollows fall
ROOF_LIGHT = (5.6, 1.4)                                 # the face's ceiling is deeper, for the clock
ROOF = 10.5                                             # the hollows' size in the face's ceiling


def closed(pts, per=10):
    """A smooth closed curve through points, as a polygon."""
    round_ = pts[-2:] + pts + pts[:2]
    path = ak.curve(round_, per)
    return path[2 * per:-2 * per - 1]


def to_path(p, path):
    return min(math.hypot(p[0] - x, p[1] - y) for x, y in path)


def hollows(size, seed):
    """Hollows about `size` px apart, unevenly strewn: (x, y, weight). Unlike weights bend the crests between them."""
    out = []
    for i in range(6000):
        c = (-10 + 84 * noise(i, 1, seed), -10 + 84 * noise(i, 2, seed))
        if all(math.hypot((c[0] - a) / 1.25, c[1] - b) > size * (0.85 + 0.5 * noise(i, 3, seed)) for a, b, _ in out):
            out.append((*c, 0.78 + 0.5 * noise(i, 4, seed)))
    return out


def foot(x):
    """Where the walls meet the floor."""
    return 47.5 + (0.45 * (8 - x) if x < 8 else 0.0 if x < 36 else 0.42 * (x - 36)) + 1.2 * (vnoise(x, 3, 4, 21) - 0.5)


def outside(x, y):
    """What the mouth shows: pale sky over a far slope of snow."""
    slope = 41.5 - 0.45 * (x - 9) + 1.2 * vnoise(x, 5, 3, 71)
    return 14 if y < slope else 12.5 + 0.5 * (y > slope + 3)


def hollow(x, y, ring, size):
    """The hollow a pixel lies in: its middle, and how light its shape makes the pixel there."""
    (d1, a, c), (d2, _, _) = sorted((math.hypot((x - a) / 1.25, y - c) / w, a, c) for a, c, w in ring)[:2]
    away = math.hypot(a - LIGHT[0], c - LIGHT[1]) or 1
    side = ((x - a) / 1.25 * (a - LIGHT[0]) + (y - c) * (c - LIGHT[1])) / away / size      # + on the far side
    crest = max(0.0, 1 - (d2 - d1) / (0.1 * size + 1.1))
    return a, c, 1.7 * side - 0.35 * (1 - min(1, d1 / (0.55 * size))) + 0.55 * crest * (side > -0.1)


def vault(art):
    """The ice: {pixel: ramp step}, which arch each pixel belongs to, and the middle of its hollow with
    how light the hollow's shape makes it."""
    paths = [closed(h) for h in HOLES[art]]
    inside = [set(ak.polygon(p)) for p in paths]
    steps, which, middle = {}, {}, {}
    cells = [hollows(size if art or i > 1 else ROOF, SEEDS[art][i]) for i, (_, _, size, _) in enumerate(ARCHES)]
    wall = hollows(ARCHES[1][2], SEEDS[True][1])
    for y in range(N):
        for x in range(N):
            p = (x, y)
            b = sum(p in s for s in inside)
            which[p] = b
            if b == 4:
                steps[p] = outside(x, y)
                continue
            lit, dim, size, depth = ARCHES[b]
            if not art and b < 2:
                lit, dim = ROOF_LIGHT if b else (lit, dim)
            near, far = to_path(p, paths[b]), to_path(p, paths[b - 1]) if b else max(0.0, 26 - to_path(p, paths[0]))
            t = near / max(0.01, near + far)
            s = lit + (dim - lit) * t ** 0.8
            if art or b > 1:
                a, c, dent = hollow(x, y, cells[b], size)
            else:                                       # the roof's wide hollows give way to the art version's on the wall
                a, c, dent = hollow(x, y, cells[b], ROOF)
                low = ak.ease((y - 27) / 8) * ak.ease((x - 40) / 6)
                dent *= 0.5 + 0.5 * max(0, min(1, (y - 27) / 6))
                if low > 0:
                    *at, other = hollow(x, y, wall, size)
                    dent += (other - dent) * low
                    a, c = at if low > 0.4 else (a, c)
            middle[p] = (a, c, dent)
            s += depth * dent
            if near < 1.3:                              # a thin edge of ice lets the light through
                s += 1.1 if b < 3 else 0.4
            if not art and y < 30:                      # nothing too light stands behind the date
                s -= max(0, s - 3.9) * 0.6 * (1 - ak.ease((y - 25) / 4))
            steps[p] = s
    return steps, which, middle


# ---- the floor and the stream

def shores(y):
    """The stream's two edges on row y."""
    d = (y - 47) / 16
    return (11 - 13 * d ** 1.3 + 2.0 * math.sin(y * 0.55), 19 + 30 * d ** 1.25 + 1.6 * math.sin(y * 0.8 + 1)) if d >= 0 else (99, -99)


def wet(x, y):
    a, b = shores(y)
    return a <= x <= b


# pebbles: (x, row, width, height)
PEBBLES = [(27, 49, 3, 1), (33, 51, 3, 2), (39, 51, 2, 1), (43, 53, 4, 2), (37, 54, 3, 2), (49, 55, 5, 3), (45, 58, 4, 2),
           (55, 58, 6, 4), (51, 61, 5, 3), (60, 62, 5, 3), (5, 50, 3, 1), (2, 52, 4, 2), (29, 53, 2, 1),
           (13, 55, 3, 1), (19, 58, 4, 2), (8, 60, 4, 2), (30, 61, 5, 2), (35, 58, 3, 1), (22, 52, 2, 1)]


def pebble(f, x, y, w, h):
    under = wet(x + w / 2, y)
    for j in range(h):
        for i in range(w):
            if h > 1 and j == 0 and i in (0, w - 1) or h > 2 and j == h - 1 and i in (0, w - 1):
                continue
            s = (6.6 if j == 0 else 2.4) - 2.0 * (i / w) - (1.5 if j == h - 1 and h > 1 else 0)
            p = (x + i, y + j)
            if p in f:
                f[p] = mix(tone('ak_cave_stone', max(0, s)), f[p], 0.28 if under else 0)


def gravel(x, y):
    far = max(0.0, 1 - (y - 47) / 9)
    glint = math.exp(-((x - 24) / 14) ** 2) * far
    s = 3.0 + 3.4 * glint - 0.11 * (y - 47) + 2.4 * (vnoise(x, y, (2.6, 1.3), 33) - 0.5)
    return tone('ak_cave_stone', max(0.4, s))


# ---- what moves

TURNS = 2                                               # ripples a loop


def ripple(x, y, k, art, b):
    """Light thrown up by the stream: thin soft bands that slide up over the hollows, 0..1."""
    if b == 4:
        return 0.0
    run = math.hypot(x - 22, (y - 58) * 1.1)
    bend = 7 * (vnoise(x, y, (11, 9), 51) - 0.5) + 3.0 * (vnoise(x, y, (4, 4), 52) - 0.5)
    u = ((run + bend) / 17 - TURNS * k / ak.FRAMES) % 1
    a = max(0.0, 1 - abs(u - 0.5) / 0.27)
    a = round(3 * ak.ease(a)) / 3
    if not art:                                         # it dies away before the clock's space
        edge = max(10 - x, x - 54, y - 27)
        a *= max(0.0, min(1.0, edge / 5))
    return a * (0.55 + 0.45 * min(1, max(0, (70 - run) / 40)))


# ---- the hiker, walking right: h helmet, H its shade, s skin, e eye, j jacket, J its shade, k pack, p trousers, b boots

HIKER = {'h': '#FF7A1E', 'H': '#B8401C', 'f': '#FFE9A8', 's': '#E8A878', 'e': '#1A1230', 'j': '#FF8A24', 'J': '#C84E18',
         'k': '#5A2040', 'p': '#2C3A84', 'b': '#0E0A22', 'L': '#FFF2B0', 'l': '#FFC040', 'm': '#3A2038'}
HEAD = [".hhh.",
        "hhhhh",
        "Hsses",
        ".sss."]
UP = [".hhhh",
      "hhhse",
      "Hhsss",
      ".sss."]
BODY = [".kjjj.",
        "kkjjjj",
        "kkJjjj",
        ".kJJj."]
LEGS = {'stand': [".ppp.", ".p.p.", ".p.p.", ".bbbb"],
        'a': [".ppp.", ".pppp", "pp..p", "bb..bb"],
        'b': [".ppp.", "..pp.", "..pp.", "..bbb"]}
LAMP = ["m", "L", "l"]

START, STOP, LIFT, LOWER, GO, GONE = 44, 10, 12, 30, 32, 44
COMING = (7, 10, 13, 17, 20, 23, 26)                     # round the mouth's edge, a step every two frames
BANK = 49                                               # the row the hiker's boots stand on, by the stream
STAND_X = 29


def where(k):
    """The hiker's left edge, the row of the boots and the pose on an even frame, or None while nobody is there."""
    k = ak.even(k)
    if k >= START or k < STOP:
        i = (k - START) % ak.FRAMES // 2
        return COMING[i], BANK, 'ab'[i % 2]
    if k < GO:
        return STAND_X, BANK, 'stand'
    i = (k - GO) // 2 + 1
    x = STAND_X + 4 * i
    return (x, round(BANK - 0.4 + 0.4 * max(0, x - 34)), 'ab'[i % 2]) if k < GONE else None


def lamp_at(k):
    """The lamp's pixel and how high it is held, 0..1."""
    at = where(k)
    if at is None:
        return None
    k = ak.even(k)
    up = 2 if LIFT + 2 <= k < LOWER else 1 if LIFT <= k < LOWER + 2 else 0
    return at[0] + (5, 7, 8)[up], at[1] - (5, 8, 11)[up], up


def hiker(f, worth, k, show):
    at = where(k)
    if at is None:
        return
    (x, y, pose), k = at, ak.even(k)
    lx, ly, up = lamp_at(k)

    def put(rows, x0, y0, flip=False):
        ak.place(f, worth, rows, HIKER, x0, y0, eyes='e', head='hHsLl', flip=flip, where=show)
    put(LEGS[pose], x, y - 3)
    put(BODY, x - 1, y - 7)
    back = 24 <= k < 28
    put(UP if 16 <= k < 24 else HEAD, x, y - 11, flip=back)
    for p in ak.line(x + 3, y - 6, lx, ly + 1)[1:]:  # the arm
        if show(*p):
            f[p] = HIKER['J']
            worth[p] = ak.BODY
    put(LAMP, lx, ly)
    put(LAMP, lx + 1, ly)


def stream(f, k, steps, dry):
    """The shallow water: it mirrors the cave above its far shore, some steps bluer, and wavers once a loop."""
    src = dict(f)
    for y in range(48, N):
        j = y - 47
        up = round(47 - j * 1.35)
        dx = 1.1 * min(1.0, 0.3 + j / 7) * math.sin(2 * math.pi * (k / ak.FRAMES + j / 7))
        for x in range(N):
            if not wet(x, y):
                continue
            at = [min(N - 1, max(0, round(x + dx) + i)) for i in (-1, 0, 1)]
            s = sum(steps[(a, up)] for a in at) / 3 - 1.9 - 0.16 * j + 1.6 * (vnoise(x, y, (6, 1.2), 91) - 0.5)
            edge = min(x - shores(y)[0], shores(y)[1] - x)
            f[(x, y)] = ice(round(2 * (s - 1.2 * max(0, 1 - edge / 2))) / 2)
            q = (at[1], up)
            if src[q] != dry[q]:                        # the hiker and the lamp's light in it
                f[(x, y)] = mix(f[(x, y)], src[q], 0.3 * (j != 4))     # faint, and broken by a row of water


def glow(f, k, show):
    """The lamp's own small warm light on what is near it."""
    at = lamp_at(k)
    if at is None:
        return
    lx, ly, up = at
    r = 5.5 + up
    for y in range(int(ly - r), int(ly + r) + 3):
        for x in range(int(lx - r), int(lx + r) + 2):
            a = 1 - math.hypot(x - lx - 0.5, y - ly - 1) / r
            if a > 0 and (x, y) in f and show(x, y):
                c = mix('#B07CB0', '#FFDCB4', min(1, max(0, ak.luma(f[(x, y)]) - 90) / 90))      # by way of rose on blue ice
                f[(x, y)] = mix(f[(x, y)], c, 0.75 * round(4 * a ** 0.8) / 4)


# ---- the warm patch deep in the wall, and its bubbles

PATCH = (53, 38)                                        # it leaves blue ice between itself and the panel's edge
BUBBLES = [(50, 41), (53, 42), (49, 38), (52, 39), (55, 40), (54, 36), (57, 38), (51, 34)]


def warmth(k):
    """Grows over seven frames and fades over ten."""
    return max(0, min(1, (k - LIFT - 1) / 7, 1 - (k - LOWER) / 10))


def patch(f, k, steps, middle):
    a = warmth(k)
    if a <= 0:
        return
    for (x, y), (cx, cy, dent) in middle.items():
        far = 0.4 * math.hypot(cx - PATCH[0], cy - PATCH[1]) + 0.6 * math.hypot(x - PATCH[0], y - PATCH[1])
        g = 1.25 * (1 - far / 6.3) - 1.25 * (1 - a)     # whole hollows take the light; it opens from its middle
        if g > 0 and y < foot(x):
            s = steps[(x, y)]                           # each hollow and crest keeps its place and shape: only its colour warms
            s += (6.0 + 1.6 * min(1, g) + 3.2 * dent - s) * min(0.9, 1.4 * g)
            crest = any(middle.get(q, (cx, cy))[:2] != (cx, cy) for q in ((x + 1, y), (x, y + 1)))
            honey = ak.ease(1.8 * g - 0.2 + 0.25 * dent) * (0.4 if crest else 1)        # lilac in the creases
            warm = mix(tone('ak_cave_lilac', max(2.5, s - 1.5 * crest)), tone('ak_cave_honey', max(2.5, s)), honey)
            f[(x, y)] = mix(f[(x, y)], warm, min(1, 2.4 * g))


def bubbles(f, k):
    for i, p in enumerate(BUBBLES):
        t = k - (LIFT + 7 + i)
        lit = {0: 0.6, 1: 1.0, 2: 1.0, 3: 0.6}.get(t, 0)
        f[p] = mix(mix(f[p], '#BFE8FF', 0.22), '#FFFDF0', lit)


# ---- the drop and its ring

DROP = (27, 57)


def drop(f, k, art):
    t = k - 33
    top = 12 if art else 29
    if 0 <= t < 5:
        y = round(top + (DROP[1] - top) * ((t + 0.4) / 5) ** 2)
        for j, a in ((0, 0.95), (-1, 0.6)):
            f[(DROP[0], y + j)] = mix(f[(DROP[0], y + j)], '#F4FFFF', a)
    elif 5 <= t < 11:
        r = 1.5 + 1.9 * (t - 5)
        disc = {(x, y) for x in range(N) for y in range(N) if math.hypot((x - DROP[0]) / r, (y - DROP[1]) / (0.42 * r)) <= 1}
        for x, y in disc:
            p = (x, y)
            if wet(x, y) and not {(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)} <= disc:
                f[p] = mix(f[p], '#B4F0FF', 0.85 * (1 - (t - 5) / 7))


_STILL = {}


def frame(k, art):
    if art not in _STILL:
        _STILL[art] = vault(art)
    steps, which, middle = _STILL[art]
    f, worth = {}, {}
    for p, s in steps.items():
        f[p] = ice(s + 1.5 * ripple(*p, k, art, which[p]))
    for y in range(44, N):
        for x in range(N):
            if y >= foot(x):
                f[(x, y)] = gravel(x, y)

    mouth = min(x for x in range(N) if which[(x, 44)] == 4)
    wall = max(x for x in range(N) if which[(x, 50)] >= 2)

    def show(x, y):                                     # the hiker comes round the mouth's edge and goes behind the near wall
        return mouth <= x <= wall
    dry = dict(f)
    patch(f, k, steps, middle)
    bubbles(f, k)
    glow(f, k, show)
    hiker(f, worth, k, show)
    stream(f, ak.even(k), steps, dry)
    for s in PEBBLES:
        pebble(f, *s)
    hiker(f, worth, k, show)
    drop(f, k, art)
    return f, worth


KEYS = [0, 8, 13, 17, 22, 26, 34, 40]

if __name__ == '__main__':
    problems, code = ak.build(SLUG, frame, META, text='light')
    ak.review(SLUG, KEYS)
    ak.finish(problems, code)
