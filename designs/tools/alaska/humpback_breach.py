"""humpback-breach: Humpback Breach, the sixth of Alaska. A wide, deep blue sound under a clear pale sky. A long chain of
snowy mountains stands far behind it, dark forest at their feet, and the low sun, off the left edge, lays a soft gold
path on the water. A small fishing boat near the far shore shows how big everything is.

The story, once a loop: the sea swells. A low puff of breath shows far off, then a smooth dark patch on the water. A
humpback rises out of it at a slant, throws one long flipper out, hangs for a moment, rolls on to its back and
crashes down in a broad curtain of spray. The spray sinks, rings of foam spread and the little boat rocks on them.
The whale's fluke lifts, tips and slides under, the sea closes, and all is as it began.

The whale rises as one drawing that slides up along its own slant, cut off at the water; its flipper is drawn apart. The
face has a smaller whale, and its sea four rows lower. The spray is
one shape with tongues of unlike height: it grows over three frames, hangs with a dark edge, and sinks over six.
Figures change on even frames only; the sea moves between close tones."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alaska_kit as ak  # noqa: E402
from alaska_kit import N, mix, noise, tone, vnoise  # noqa: E402

SLUG = 'humpback-breach'
META = {"title": "Humpback Breach", "category": "nature",
        "description": "A humpback whale leaps out of a wide blue sound before a chain of snowy mountains, and comes "
                       "down in a curtain of spray. #alaska #whale #pixelart"}

ak.register_ramps({'ak_breach_sea': ak.make_ramp(['#0A2450', '#123C74', '#1F5A98', '#4488BC', '#9CC8DC'])})

# ---- when things happen (frames)
BREATH, PATCH, RISE, TOP, ROLL, CRASH, HANG, SINK = 2, 8, 12, 18, 22, 25, 28, 31
FLUKE, GONE = 36, 44

# for the art version and the face: the far shore's waterline, the row and column where the whale comes out, its size
SHORE = {True: 34, False: 38}
OUT = {True: (25, 47), False: (25, 52)}
SIZE = {True: 1.0, False: 0.78}


# ---- what stands still

def peaks(summits, base, air, seed, slope=0.95):
    """A steep range from its summits, down to row `base`: each has a lit face and a shaded one, parted by a ridge that
    wanders down, with gullies that run away from it. Bare rock shows through the snow, more of it the lower.
    (From floatplane.py; here the haze is the blue of sea air.)"""
    out = {}

    def crest(s, x):
        return s[1] + abs(x - s[0]) * slope + 2.2 * (vnoise(x, s[0], 2.2, seed) - 0.4) * (x != s[0]) + (x == s[0])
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
                c = tone('ak_far', 3.4 if lit else 1.2)
            elif lit:
                c = tone('ak_snow_sun', 5.6 + 4.4 * rib)
            else:
                c = tone('ak_snow_shade', 2.6 + 4.4 * rib)
            out[(x, y)] = ak.hazed(c, air[0] + (air[1] - air[0]) * max(0, down) / max(1, base - own[1]), '#B4CCDC')
    return out


def behind(art):
    """Sky, range and far shore."""
    f, shore = ak.ground(ak.SKIES['open sea']), SHORE[art]
    for (x, y), c in list(f.items()):               # the sun is low, off the left edge
        far = math.hypot(x + 4, (y - shore + 10) * 1.3)
        f[(x, y)] = mix(c, '#FFF0C4', 0.8 * max(0, 1 - far / 40) ** 1.2)
    if art:
        ak.lay(f, peaks([(3, 20), (17, 13), (36, 5), (51, 14), (63, 10)], shore, (0.02, 0.3), 4, 0.9))
    else:
        ak.lay(f, peaks([(3, 17), (15, 27), (27, 28), (40, 27), (51, 27), (61, 13)], shore, (0.02, 0.3), 4, 0.85))
    for x in range(N):                              # wooded hills along the shore
        top = shore - 2 - round(3.4 * vnoise(x, 0, 9, 21) + 1.2 * vnoise(x, 5, 2.5, 22))
        for y in range(top, shore + 1):
            f[(x, y)] = ak.hazed(tone('ak_spruce', 2.6 + 1.6 * (y == top) * (noise(x, 3) > 0.4)), 0.2, '#88A8B8')
    ak.lay(f, ak.spruces(0, 63, shore, 3, 6, gap=2, seed=5, far=0.18, haze='#88A8B8', tones=(1.4, 4.6), floor=2))
    for x in range(N):                              # a pale line of shore
        f[(x, shore)] = mix(f[(x, shore)], '#DCD8B4', 0.3 + 0.35 * vnoise(x, 3, 4, 8))
    return f


# ---- the sea

def sea(f, k, art):
    """A slow swell: long crests, close together far off and broad near by, and the sun's path across them."""
    shore, turn = SHORE[art], 2 * math.pi * k / ak.FRAMES
    for y in range(shore + 1, N):
        deep = (y - shore) / (N - shore)
        line = 15 * math.log(1 + 3.4 * deep)                        # rows as they lie on the water
        for x in range(N):
            wide = 5 + 15 * deep
            bend = 2.6 * vnoise(x / wide, line / 3, 1.0, 3) + 1.2 * vnoise(x, y, (9, 3), 7)
            swell = math.sin(1.55 * line + 2.2 * bend - 2 * turn)
            cross = math.sin(0.9 * line - 0.16 * x + 1.7 * bend + turn)
            light = 0.62 * swell + 0.38 * cross
            s = 4.9 - 2.5 * deep + 0.95 * light + 0.5 * (light > 0.62)
            c = tone('ak_breach_sea', round(3 * s) / 3)
            mid, half = 3 + 15 * deep, 5 + 9 * deep                 # the path comes towards us and widens
            on = max(0.0, 1 - abs(x - mid) / half)
            fine = math.sin(3.4 * line + 2.6 * bend - 2 * turn)       # small waves break it into bars
            glint = ak.ease(1.5 * on + 0.6 * light + 0.5 * fine * (0.4 + deep) - 0.6 - 0.4 * deep * max(0, 1 - 4 * on)) * (1 - 0.15 * deep)
            f[(x, y)] = ak.stops_colour([(0, c), (4, '#7FB0BC'), (10, '#FFE2A0')], round(5 * glint) * 2)


# ---- the whale: b back, B back in the light, d its mouth, w belly, g a pleat, W white edge, f flipper

WHALE = {'b': '#34445F', 'B': '#7189A4', 'd': '#182236', 'w': '#E9E8DE', 'g': '#8A9EB2', 'W': '#FFFFF6', 'f': '#26334C'}

# rising at a slant, its throat to the sun; then rolling on to its back, and nearly flat
LEAP = {
           True: [".................bbBB....",
                  "...............wwbbbbB...",
                  "..............wwdbbbbBB..",
                  ".............wwgwdbbbbB..",
                  "............wwgwwdbbbbB..",
                  "............wgwwgwdbbbB..",
                  "...........wwgwwgwdbbB...",
                  "..........wwgwwgwwdbbB...",
                  "..........wgwwgwwbbbB....",
                  ".........wwgwwgwbbbbB....",
                  ".........wgwwgwwbbbB.....",
                  "........wwgwwgwbbbbB.....",
                  "........wgwwgwbbbbB......",
                  ".......wwgwwgbbbbB.......",
                  ".......wgwwgwbbbbB.......",
                  "......wwgwwbbbbbB........",
                  "......wwwwbbbbbBbb.......",
                  ".....wwwwbbbbbbbb........",
                  ".....wwbbbbbbB...........",
                  "....wwbbbbbbB............",
                  "....wbbbbbbB.............",
                  "...bbbbbbbB.............."],
           False: ["............bbB...",
                  "..........wwbbbB..",
                  ".........wwdbbbB..",
                  "........wwgwdbbB..",
                  "........wgwwdbbB..",
                  ".......wwgwgdbB...",
                  ".......wgwwgbbB...",
                  "......wwgwgwbbB...",
                  "......wgwwgbbB....",
                  ".....wwgwgwbbB....",
                  ".....wgwwgbbB.....",
                  "....wwgwgbbbB.....",
                  "....wwwwbbbBb.....",
                  "...wwwbbbbbb......",
                  "...wwbbbbB........",
                  "...wbbbbB.........",
                  "..bbbbbB.........."]}
ROLLING = {
           True: ["...................wwwbbB..",
                  ".................wwwwdbbbB.",
                  "................wwgwwdbbbBB",
                  "...............wwgwwgwdbbbB",
                  ".............wwwgwwgwwdbbbB",
                  "............wwgwwgwwgwdbbbB",
                  "...........wwgwwgwwgwwdbbB.",
                  "..........wwgwwgwwgwwbbbbB.",
                  ".........wwgwwgwwgwwbbbbB..",
                  "........wwgwwgwwgwwbbbbB...",
                  ".......wwgwwgwwgwbbbbbB....",
                  "......wwgwwgwwgwbbbbbB.....",
                  ".....wwwwgwwwwbbbbbbB......",
                  "....wwwwwwwbbbbbbbBB.......",
                  "...wwwwbbbbbbbbbbB.........",
                  "..wwbbbbbbbbbbbbbb.........",
                  ".bbbbbbbbbbbB.b............"],
           False: ["...........wwbbb..",
                  "..........wwwdbbbB",
                  ".........wwgwwdbbB",
                  "........wwgwwgdbbB",
                  ".......wwgwwgwdbB.",
                  "......wwgwwgwwbbB.",
                  ".....wwgwwgwwbbB..",
                  "....wwgwwgwwbbbB..",
                  "...wwgwwgwwbbbB...",
                  "..wwwgwwwbbbbB....",
                  "..wwwwbbbbbbB.....",
                  ".wwbbbbbbbBb......",
                  "bbbbbbbbbb........"]}
FALLEN = {
           True: ["............wwwwwwb.....",
                  ".........wwwwwwwwwwdbb..",
                  ".......wwwgggggggwwdbbbB",
                  ".....wwwwwwwwwwwwwwwdbbB",
                  "...wwwggggggggggggwwdbbB",
                  ".wwwwwwwwwwwwwwwwwwwdbbB",
                  "wwwwwgggggggggggwwwbbbbB",
                  "wwwwwwwwwwwwwwwwwbbbbbB.",
                  "bbbbbbbwwwwwwbbbbbbbbB..",
                  "bbbbbbbbbbbbbbbbbbBBB...",
                  "bbbbbbbbbbbbbbBBB......."],
           False: [".........wwwwwb...",
                  "......wwwwwwwwwdb.",
                  "....wwwgggggggwdbB",
                  "..wwwwwwwwwwwwwdbB",
                  "wwwwgggggggggwwbbB",
                  "wwwwwwwwwwwwwbbbB.",
                  "bbbbbwwwwbbbbbbB..",
                  "bbbbbbbbbbbbBB...."]}

# the long flipper: thrown out low, then level, then swept up as the whale rolls; knobs along its white front edge
FLIP_LOW = {True: ["..........ffff",
                   ".......W.ffff.",
                   "......WWffff..",
                   "...W.Wffff....",
                   "..WWWffff.....",
                   ".WWffff.......",
                   "WWfff.........",
                   "WWW..........."],
            False: ["........fff",
                    ".....WWfff.",
                    "...WWffff..",
                    ".W.Wfff....",
                    "WWWff......",
                    "WW........."]}
FLIP_OUT = {True: ["WWW............",
                   "WWWWW.W........",
                   ".WfffWWWW.W....",
                   "...ffffffWWWWW.",
                   ".....ffffffffff",
                   "........fffffff",
                   "...........fff."],
            False: ["WW.........",
                    "WWWW.W.....",
                    ".WffWWWW...",
                    "...fffffWWf",
                    ".....ffffff",
                    "........ff."]}
FLIP_UP = {True: [".WW.......",
                  "WWWW......",
                  "WWfW......",
                  ".fffWW....",
                  ".ffffW....",
                  "..ffffWW..",
                  "...ffffW..",
                  "....fffffW",
                  ".....fffff",
                  "......ffff",
                  ".......ff."],
           False: ["WW.....",
                   "WWW....",
                   "WffW...",
                   ".fffW..",
                   ".ffffW.",
                   "..ffff.",
                   "...ffff",
                   "....ff."]}
FLIP_OVER = {True: ["WW.....",
                    "WWWW...",
                    ".WWWW..",
                    ".ffWW..",
                    "..ffW..",
                    "..fffW.",
                    "...ffWW",
                    "...fffW",
                    "...ffff",
                    "....fff"],
             False: ["WW...",
                     "WWW..",
                     ".fWW.",
                     ".ffW.",
                     "..ffW",
                     "..fff",
                     "..fff",
                     "...f."]}

# (first frame, body, its top left from where the whale comes out, flipper, its top left in the body's grid)
POSES = {True: [(RISE, LEAP, (-17, -8), None, None), (RISE + 2, LEAP, (-12, -15), None, None),
                (RISE + 4, LEAP, (-9, -19), FLIP_LOW, (-1, 10)), (TOP, LEAP, (-8, -21), FLIP_OUT, (-3, 7)),
                (ROLL, ROLLING, (-5, -16), FLIP_UP, (4, -1)), (ROLL + 2, FALLEN, (0, -10), FLIP_OVER, (9, -5))],
         False: [(RISE, LEAP, (-13, -6), None, None), (RISE + 2, LEAP, (-9, -11), None, None),
                 (RISE + 4, LEAP, (-7, -14), FLIP_LOW, (-2, 7)), (TOP, LEAP, (-6, -16), FLIP_OUT, (-3, 5)),
                 (ROLL, ROLLING, (-4, -12), FLIP_UP, (3, -1)), (ROLL + 2, FALLEN, (0, -7), FLIP_OVER, (6, -4))]}
# the foam round it: its middle, half its width, how high its torn edge leaps
FOAM_AT = {RISE: (-1, 8, 2), RISE + 2: (-1, 9, 3), RISE + 4: (-1, 10, 4), TOP: (-1, 10, 3), ROLL: (3, 13, 4), ROLL + 2: (11, 16, 4)}


def breach(f, worth, k, art):
    """The whale in its pose at frame k, and the white water round it."""
    if not RISE <= k < CRASH + 1:
        return
    first, body, (dx, dy), flip, at = [p for p in POSES[art] if p[0] <= k][-1]
    x0, y0 = OUT[art]
    for rows, i, j, dear in ((body, 0, 0, 'wgd'), (flip, *(at or (0, 0)), 'Wf')):
        if rows:
            ak.place(f, worth, rows[art], WHALE, x0 + dx + i, y0 + dy + j, eyes=dear, head='bB',
                     where=lambda x, y: y <= y0)
    mid, half, high = FOAM_AT[first]
    half, mid = half * SIZE[art], round(mid * SIZE[art])
    for i in range(-math.ceil(half), math.ceil(half) + 1):      # a torn collar of foam, thin at its ends
        u = abs(i) / (half + 0.5)
        if u >= 1:
            continue
        crown = math.sqrt(1 - u * u)
        tuft = vnoise(i + 40, first, 1.6, 3)
        up = round(high * SIZE[art] * max(0, 1.7 * tuft - 0.35) * crown)
        down = round(1.7 * crown * (0.5 + 0.9 * vnoise(i + 40, 9, 2.2, 5)))
        for j in range(-up, down + 1):
            q = (x0 + mid + i, y0 + j)
            if q in f:
                f[q] = FOAMS[2 if j == down and u > 0.3 else 1 if j == -up or (i + j) % 5 == 0 else 0]
                worth[q] = ak.BODY


# ---- the spray

FOAMS = ['#FFFFF6', '#DDEEF0', '#AFD0E0', '#78AACC', '#4A82B4']
HELD_EDGE = '#3A6C9E'

# (how tall, how wide, how many tones paler into the sea's own)
STAGES = {CRASH: (.34, .66, 0), CRASH + 1: (.62, .84, 0), CRASH + 2: (.86, .96, 0), **{k: (1, 1, 0) for k in range(HANG, SINK)},
          SINK: (.8, 1.02, 0), SINK + 1: (.6, 1.03, 0), SINK + 2: (.42, 1.02, 1), SINK + 3: (.26, 1, 1),
          SINK + 4: (.13, .96, 2), SINK + 5: (.05, .9, 3)}
# tongues: from where on the body, how far out and how high the tip is, its thickness at the root and at the tip
TONGUES = [(-11, -18, 12, 2.6, .7), (-8, -14, 20, 3.0, .9), (-4, -6, 15, 2.6, .8), (-1, -3, 28, 3.6, .9), (4, 6, 19, 3.0, .8),
           (8, 13, 24, 3.2, .9), (11, 18, 13, 2.6, .7)]
DROPS = [(-17, 23), (-9, 25), (2, 25), (8, 28), (16, 27), (18, 19), (-20, 16), (-7, 30)]
BODY = (11, 14, 15)                 # the body's height in its middle and at its rim, and half its width
FALL = {True: (34, 48), False: (34, 53)}         # where the whale lands
SPREAD = {True: 1.0, False: 0.72}


def curtain(art, stage):
    """The spray in one stage: one broad body with a hollow top, and tongues of unlike height that lean out of it."""
    x0, y0 = FALL[art]
    tall, wide, pale = stage
    size = SPREAD[art]
    mid, rim, half = (v * size for v in BODY)
    deep = {}

    def dab(x, y, r):
        for b in range(math.floor(y - r), math.ceil(y + r) + 1):
            for a in range(math.floor(x - r), math.ceil(x + r) + 1):
                v = r - math.hypot(a - x, b - y)
                if v >= 0 and b <= y0 + 2:
                    deep[(a, b)] = max(deep.get((a, b), -9), v + .35 * ((x - a) + (y - b)) / r)      # lit from the left
    reach = half * wide

    def flare(b):                                                   # narrower at the sea than at its rim
        return reach * (0.86 + 0.14 * min(1, b / (rim * tall + 0.1)) + 0.07 * max(0, 3 - b))
    for a in range(math.ceil(-reach), math.floor(reach) + 1):
        u = abs(a) / reach
        top = tall * (mid + (rim - mid) * math.sin(math.pi * u / 1.24) if u < .62 else
                      rim * math.sqrt(max(0, 1 - ((u - .62) / .38) ** 2)))
        for b in range(round(top) + 1):
            if abs(a) > flare(b):
                continue
            deep[(x0 + a, y0 - b)] = min(top - b, (flare(b) - abs(a)) * 1.2) * .5
    for bx, tx, ty, r0, r1 in TONGUES:
        ax, ay = x0 + bx * size * .9 * wide, y0 - mid * tall * .5
        ex, ey = x0 + tx * size * wide, y0 - ty * size * tall
        mx, my = ax + (ex - ax) * .25, ay + (ey - ay) * .7          # it goes up first, then leans out
        for i in range(41):
            u = i / 40
            dab((1 - u) ** 2 * ax + 2 * u * (1 - u) * mx + u * u * ex, (1 - u) ** 2 * ay + 2 * u * (1 - u) * my + u * u * ey,
                (r0 + (r1 - r0) * u) * size ** .5)
    d = {q: FOAMS[min(4, (0 if v > 1.1 else 1 if v > .45 else 2) + pale)] for q, v in deep.items()}
    if tall == 1:
        for n, (bx, tx, ty, _, _) in enumerate(TONGUES):            # blue streaks run up between the tongues
            for i in range(4, 15):
                u = i / 14
                q = (round(x0 + (bx * .8 + (tx - bx) * .2 * u + 2.4) * size), round(y0 - (2 + ty * (.35 + .1 * (n % 2)) * u) * size * tall))
                if d.get(q) == FOAMS[0]:
                    d[q] = FOAMS[1 if u < .4 else 2]
        d = ak.outlined(d, HELD_EDGE)                                # a dark edge only while it hangs still
        for x, y in DROPS:                                           # loose drops, each with its shade under it
            q = (x0 + round(x * size), y0 - round(y * size))
            d[q], d[(q[0], q[1] + 1)] = FOAMS[0], FOAMS[4]
    far = 17 * size * min(1, wide)
    for a in range(-math.floor(far), math.floor(far) + 1):          # foam where it stands on the sea
        h = 3.6 * size ** .5 * math.sqrt(1 - (a / (far + .5)) ** 2) * (0.45 + 0.9 * vnoise(a + 40, 3, 2.8, 17))
        for b in range(0, round(h) + 1):
            d[(x0 + a, y0 + b)] = FOAMS[min(4, (0 if b < h - 1.2 else 1) + pale)]
    return {q: c for q, c in d.items() if pale < 2 or vnoise(*q, (4.5, 1.3), 41) > 0.16 * pale}


def rings(f, k, art):
    """What the fall leaves on the sea: a patch of foam that thins out, and a ring that spreads and fades."""
    if not SINK + 3 <= k < GONE + 2:
        return
    x0, y0 = FALL[art]
    age = (ak.even(k) - SINK - 3) / 2 + 1
    r, strong, patch = 12 + 4.5 * age, 0.62 - 0.1 * age, 0.98 - 0.13 * age
    for y in range(SHORE[art] + 1, N):
        for x in range(N):
            d = math.hypot(x - x0, (y - y0 - 1) * 3.1) / SPREAD[art]
            on = max(0, 1 - abs(d - r) / 2.6) * strong
            if d < 17:
                on = max(on, patch * ak.ease((17 - d) / 5) * ak.ease(1.8 * vnoise(x, y, (4.5, 1.3), 41) - 0.35 + 0.6 * patch))
            if on > 0.03:
                f[(x, y)] = mix(f[(x, y)], '#E4F2F0', min(1, on))


# ---- before and after

def breath(f, k, art):
    """A low puff of breath over a dark back, far off, that leans with the air and thins."""
    k = ak.even(k)
    if not BREATH <= k < BREATH + 10:
        return
    puff, strong = {2: (["..ww..", ".wwww.", "..www."], .75),
                    4: (["..ww.w", ".wwwwww", "wwwwwww", ".wwwwww", ".wwwww", "..www"], .8),
                    6: (["...ww..w", ".wwwwwww", "wwwwwwww", "wwwwwwww", ".wwwwww", "...ww"], .55),
                    8: (["...www.ww", ".wwwwwwww", "..wwwwwww", "...wwww"], .3),
                    10: (["....www..", "...wwwwww"], .14)}[k]
    x0, y0 = 40, SHORE[art] + 6
    if k < BREATH + 6:
        ak.lay(f, {(x0 + i, y0): WHALE['b'] for i in range(-3, 4)}, {(x0 + i, y0 - 1): WHALE['B'] for i in range(-2, 2)})
    foot = y0 - 2 - max(0, k - 4) // 2
    for j, row in enumerate(puff[::-1]):
        for i, ch in enumerate(row):
            if ch == 'w':
                q = (x0 - 2 + i + (k > 6), foot - j)
                f[q] = mix(f[q], '#FFFFF6', strong * (0.75 if i == row.rindex('w') or i == row.index('w') else 1))


def patch(f, k, art):
    """The smooth dark patch on the water that says where it will come up."""
    strong = {PATCH: .45, PATCH + 2: .85}.get(ak.even(k), .85 if RISE <= k < TOP else .5 if TOP <= k < ROLL else 0)
    x0, y0 = OUT[art]
    if strong:
        for y in range(y0 - 4, y0 + 5):
            for x in range(x0 - 14, x0 + 15):
                d = math.hypot((x - x0) / 13, (y - y0) / 4.2) / SIZE[art]
                if d < 1:
                    soft = round(4 * ak.ease((1 - d) / 0.5)) / 4
                    f[(x, y)] = mix(f[(x, y)], tone('ak_breach_sea', 1.1), strong * soft)


TAILS = {True: {FLUKE + 0: ["......ggggg......", "...gbbbbbbbbbg...", ".gbbbbbbbbbbbbbg."],
                FLUKE + 2: ["gg.............gg", "bbgg.........ggbb", ".bbbbgg.b.ggbbbb.", "..bbbbbbbbbbbbb..", "....bbbbbbbbb....", ".......bbb......."],
                FLUKE + 4: ["gg.............gg", "bbg...........gbb", "bbbbgg..b..ggbbbb", ".bbbbbbbbbbbbbbb.", "..BbbbbbbbbbbbB..", "....BbbbbbbbB....", "......BbbbB......", ".......BbB.......", ".......bbb.......", "......bbbbb......"],
                FLUKE + 6: ["...gggg.b.gggg...", ".gbbbbbbbbbbbbbg.", "gbbb.bbbbbbb.bbbg", "bb....bbbbb....bb", "b......bbb......b"]},
         False: {FLUKE + 0: ["....ggg....", "..gbbbbbg.."],
                FLUKE + 2: ["gg.......gg", "bbgg.b.ggbb", ".bbbbbbbbb.", "...bbbbb..."],
                FLUKE + 4: ["gg.......gg", "bbg.....gbb", "bbbbgbgbbbb", ".bbbbbbbbb.", "..BbbbbbB..", "....BbB....", "....BbB....", "....bbb...."],
                FLUKE + 6: ["..ggg.ggg..", ".bbbbbbbbb.", "bbb.bbb.bbb", "b...bbb...b"]}}
TAIL_AT = {True: (37, 51), False: (37, 55)}
# water off the fluke: (first frame, column from its middle, rows over the sea)
RUNNING = {True: [(40, 5, 3), (40, 4, 1), (42, 7, 0)], False: [(40, 4, 2), (42, 5, 0)]}


def fluke(f, worth, k, art):
    k = ak.even(k)
    if not FLUKE <= k < GONE:
        return
    rows = TAILS[art][k]
    x0, y0 = TAIL_AT[art]
    half = len(rows[0]) // 2
    for i in range(-half, half + 1):                                # foam at its root
        if abs(i) < half - 1 and noise(i + 9, k, 2) < 0.75:
            f[(x0 + i, y0 + 1)] = FOAMS[1 + (abs(i) > 2)]
    ak.place(f, worth, rows, WHALE | {'g': '#DDEEF0', 'b': '#26334C', 'B': '#5C7088'}, x0 - half, y0 - len(rows) + 1, eyes='w', head='bB')
    for at, i, up in RUNNING[art]:
        if at == k:
            for q in ((x0 + i, y0 - up),):
                if f[q] not in WHALE.values():
                    f[q] = FOAMS[0]


BOAT = ["..wwww..",
        "..wgGw..",
        "RwwwwwwR",
        "RRRRRRRR",
        ".rrrrrr."]
HULL = {'w': '#FFF8E8', 'g': '#2C4C68', 'G': '#88B8CC', 'R': '#E4502C', 'r': '#98281E'}
BOB = [(0, 0), (12, 1), (24, 0), (36, -1), (38, 0), (40, 1), (42, 0)]


def boat(f, worth, k, art):
    x0, y0 = 54, SHORE[art] - 1 + ak.at_frame(BOB, ak.even(k))
    for i in range(1, 7):
        for j in (5, 6):
            q = (x0 + i, y0 + j)
            f[q] = mix(f[q], '#7C3440', 0.55 if j == 5 else 0.28)
    ak.place(f, worth, BOAT, HULL, x0, y0, head='wgGRr')


_STILL = {}


def frame(k, art):
    if art not in _STILL:
        _STILL[art] = behind(art)
    f, worth = dict(_STILL[art]), {}
    sea(f, ak.even(k), art)
    patch(f, k, art)
    breath(f, k, art)
    rings(f, k, art)
    boat(f, worth, k, art)
    breach(f, worth, k, art)
    fluke(f, worth, k, art)
    if k in STAGES:
        white = curtain(art, STAGES[k])
        ak.lay(f, white)
        worth = {q: w for q, w in worth.items() if q not in white}
    return f, worth


KEYS = [4, 12, 14, 16, 20, 24, 29, 40]

if __name__ == '__main__':
    problems, code = ak.build(SLUG, frame, META, text='dark')
    ak.review(SLUG, KEYS)
    ak.finish(problems, code)
