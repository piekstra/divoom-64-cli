"""great-wave: The Great Wave, the first print of Artists I: The Floating World.

After Katsushika Hokusai, Under the Wave off Kanagawa (c. 1831), drawn by us from the
print's composition: never copied, traced or downsampled from a scan or a photograph.

The picture. The great wave rises from the left, its wall Prussian blue, deepest low down
and paling in flat bands toward the crest, which is white with foam: the paper left bare.
Long paler lines run down its back with the water. Its lip curls over toward the centre and
breaks into the claw, a fringe of white foam fingers hooking down and inward over the boats
(drawn pixel by pixel, CLAW_ART), with a few flecks of spray hanging in the air below.
Three long, narrow oshiokuri boats carry their crews, a row of crouched indigo figures with
bowed heads: one riding up the wave's back, one in the trough under the claw, half behind
the small wave, and one in front of the swell at the right. The small wave in front is shaped
like the mountain, its foam cap like the snow. Mount Fuji stands small and snow-capped in
the distance, low in the centre-right, framed in the trough under the claw. The sky is the
print's pale grey-yellow; the sea runs from a paler line at the horizon to deep blue at the
bottom. Flat areas only: no paper grain, no dithering, nothing that shimmers.

The loop, 16 frames at 200 ms (3.2 s), calm and seamless: the wave rolls once a loop; its
bands of colour and its lines shift down a little (up to 0.9 px) and back, lowest at frame 8,
and the claw's finger tips curl a pixel further from frame 4 to 12; drops of spray (three, two
on the face) fall from the claw one after another, each over four or five frames, fading.
The boats rise and dip a pixel, each a third of a loop after the last, and the small wave
swells a pixel from frame 3 to 11 and settles. Fuji, the sky and the swell stay
still.

The face. The clock sits on the series' calm Prussian band (woodblock_kit.SKY_TOP) over
x 12-52, y 4-24, which thins into the grey-yellow sky below row 26. The print's crest rises
into that space, so on the face the wave is lowered and rescaled (0.86 across, 0.61 down:
its crest at row 27, its claw hanging to row 41) and given its own smaller claw (CLAW_FACE);
nothing in x 10-54 changes above row 29. Two plumes of spray thrown off the crest rise
up the left column (x 0-9), where the print's crest stood. Fuji, the trough, the boats and
the small wave keep their places a little lower and smaller, so the picture still reads as
the Great Wave at once.

The art version is the print's whole composition: the crest high on the left, its claw
curling over toward the centre, under the print's own grey band at the top of the sky.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import woodblock_kit as wk  # noqa: E402
from woodblock_kit import N, hexof  # noqa: E402

SLUG = 'great-wave'
FRAMES = 16
SPEED = 200
META = {"title": "The Great Wave", "category": "creative",
        "description": "After Katsushika Hokusai, Under the Wave off Kanagawa (c. 1831). The great wave "
                       "rolls, its claw of foam curling over three boats as they rise and dip, with Fuji "
                       "small and still in the trough. #ukiyoe #hokusai #pixelart"}

# ---- the print's colours

FOAM = hexof('paper', 10)              # the foam: the paper left bare
BLUE = {s: hexof('prussian', s) for s in range(11)}   # the ramp's eleven steps
HULL = hexof('ochre', 8.6)             # the boats' pale wood
HULL_SIDE = hexof('ochre', 6.4)
HULL_KEY = hexof('ochre', 3.0)
ROWER = hexof('indigo', 2.0)            # the crews' indigo, crouched
ROWER_HEAD = hexof('paper', 6.6)        # their heads, bowed
SNOW = hexof('paper', 9.4)
SNOW_KEY = hexof('prussian', 6.5)
FUJI = hexof('indigo', 5.0)
FUJI_KEY = hexof('indigo', 3.0)

SPRITE_COLOURS = {'W': FOAM, 'p': BLUE[9], 'l': BLUE[8], 'm': BLUE[6], 'B': BLUE[5], 'D': BLUE[4],
                  'k': SNOW_KEY, 'S': SNOW, 'f': FUJI, 'F': FUJI_KEY,
                  'H': HULL, 's': HULL_SIDE, 'h': HULL_KEY, 'r': ROWER, 'e': ROWER_HEAD}


def grid(x0, y0, rows, legend=SPRITE_COLOURS):
    """A character grid at (x0, y0) as {(x, y): colour}; '.' and ' ' are left out."""
    out = {}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in legend:
                out[(x0 + i, y0 + j)] = legend[ch]
    return out


# ---- the great wave

def T(L, p):
    """A point of the art version's wave moved into this version's place."""
    ox, oy, sx, sy = L['t']
    return (ox + sx * p[0], oy + sy * p[1])


# The great wave, in the art version's coordinates (a pixel spans x .. x+1): its crest line
# from the panel's left edge up the back to the top of the curl and round the front of the
# lip to the claw's foot, then the lip's underside, the hollow, the face and its foot.
CREST = [(-1.0, 31.0),
         ((5, 26), (11, 15), (17, 9)),
         ((20, 6), (26, 3.5), (31, 4)),
         ((37, 4.5), (42, 9), (43, 14)),
         ((43.5, 18), (41, 21.5), (37.5, 22))]
UNDER = [((34, 22.5), (31.5, 20), (29, 20)),
         ((26, 20), (24.5, 23), (24.2, 27)),
         ((23.6, 38), (27, 47.5), (38, 52)),
         ((40, 55), (40, 60), (40, 65)),
         ((-1, 65),)]

# The claw, drawn pixel by pixel over the lip: 'W' foam, 'c' foam only while it curls
# further, 'o' foam only while it is open, '.' sky, ' ' the lip as it is.
CLAW_ART = (22, 3, [
    "               WW           ",   # 3
    "              W             ",   # 4
    "                  WW        ",   # 5
    "                 W  W       ",   # 6
    "                    c       ",   # 7
    "                            ",   # 8
    "                    WW      ",   # 9
    "                      W     ",   # 10
    "                      W     ",   # 11
    "                            ",   # 12
    "                     WW     ",   # 13
    "                       W    ",   # 14
    "                       W    ",   # 15
    "                      c     ",   # 16
    "                            ",   # 17
    "                            ",   # 18
    "                    W       ",   # 19
    "                     W      ",   # 20
    "            WW    W  W      ",   # 21
    "           W  W   W W       ",   # 22
    "          W   W  W  c       ",   # 23
    "             W  W           ",   # 24
    "            c  c            ",   # 25
])


CLAW_FACE = (26, 27, [
    "                    ",   # 27
    "        WW          ",   # 28
    "                c   ",   # 29
    "                    ",   # 30
    "           W        ",   # 31
    "            W       ",   # 32
    "            W       ",   # 33
    "            c       ",   # 34
    "                    ",   # 35
    "           W        ",   # 36
    "           W        ",   # 37
    "     W  W W         ",   # 38
    "     W  W  c        ",   # 39
    "    c  W            ",   # 40
    "      c             ",   # 41
])


def scaled_path(L, spec):
    """An outline of CREST's kind, moved into the version's place."""
    start = T(L, spec[0])
    segs = [tuple(T(L, p) for p in s) for s in spec[1:]]
    return wk.path(start, *segs)


def wave_shape(L):
    """The great wave's crest line and the pixels inside its outline."""
    crest = scaled_path(L, CREST)
    rest = wk.path(crest[-1], *[tuple(T(L, p) for p in s) for s in UNDER])
    return crest, wk.polygon(crest + rest[1:])


def crest_coords(crest):
    """(distance to the crest line, arc length along it) for a pixel, as a function."""
    P = np.array(crest, float)
    A, B = P[:-1], P[1:]
    D = B - A
    L2 = np.maximum((D ** 2).sum(axis=1), 1e-9)
    arc = np.concatenate([[0.0], np.cumsum(np.sqrt(L2))])

    def f(x, y):
        q = np.array([x + 0.5, y + 0.5])
        t = np.clip(((q - A) * D).sum(axis=1) / L2, 0, 1)
        proj = A + t[:, None] * D
        dd = np.sqrt(((proj - q) ** 2).sum(axis=1))
        i = int(np.argmin(dd))
        return float(dd[i]), float(arc[i] + t[i] * math.sqrt(L2[i]))
    return f


# Lines in the wall: paler blue running with the water, every STREAK px deeper than the
# crest, on the back and the wall below it (the curl keeps its flat bands).
STREAK = 3.4


def great_wave(L, k, n):
    """The great wave: its wall Prussian blue, deepest low down and paling toward the crest,
    the crest white with foam; on the back and the wall below, long paler lines run with the
    water. Its bands of colour and lines shift down a little and back once a loop."""
    crest, area = wave_shape(L)
    f = crest_coords(crest)
    top = min(range(len(crest)), key=lambda i: crest[i][1])
    s_top = sum(math.dist(a, b) for a, b in zip(crest[:top], crest[1:top + 1]))
    swing = 0.5 * (1 - math.cos(2 * math.pi * k / n))       # 0 .. 1 .. 0 round the loop
    shift = L.get('shift', 0.9) * swing
    deep_at = L.get('deep', 13.0)
    out = {}
    for (x, y) in area:
        d, s = f(x, y)
        e = d - shift
        if d < 1.3:
            c = FOAM
        elif e < 2.6:
            c = BLUE[9]
        elif e < 4.4:
            c = BLUE[8]
        elif e < 6.6:
            c = BLUE[6]
        else:
            deep = e >= deep_at
            c = BLUE[4] if deep else BLUE[5]
            band = (e - 6.6) / STREAK
            if s < s_top - 2 and band - math.floor(band) < 0.42 and band < L.get('streaks', 4):
                c = BLUE[5] if deep else BLUE[7]
        out[(x, y)] = c
    return out


def back_fringe(L):
    """Little foam fingers along the back of the crest, flung back and up, and on the face
    the spray the lowered crest throws up the left column (x 0-9)."""
    out = {}
    for (x, y, dx, dy) in L.get('fringe', ()):
        out[(x, y)] = FOAM
        out[(x + dx, y + dy)] = FOAM
    for p in L.get('spray', ()):
        out[p] = FOAM
    return out


def claw(L, k, n):
    """The claw's foam fingers over the lip; the 'c' tips only while it curls further
    (frames 4-12, the bands' lowest half of the loop)."""
    x0, y0, rows = L['claw']
    curled = 0.5 * (1 - math.cos(2 * math.pi * k / n)) >= 0.5 - 1e-9     # frames 4-12, round 8
    out, clear = {}, set()
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            p = (x0 + i, y0 + j)
            if ch == 'W' or (ch == 'c' and curled) or (ch == 'o' and not curled):
                out[p] = FOAM
            elif ch == '.':
                clear.add(p)
    return out, clear


# ---- Fuji, the sea, the boats

FUJI_ART = [
    ".......kSSSSk.......",
    "......kSSSSSSk......",
    ".....kSSSSSSSSk.....",
    "....kSSSSSSSSSSk....",
    "...FSSfSSSSfSSSfF...",
    "..FffSffSfSSfffSfF..",
    ".FffffffffSfffffffF.",
    "Fffffffffffffffffff.",
]


def fuji(L):
    """Fuji, small and far: a white cap keyed in blue, its snow running down in tongues into
    the dark indigo of its lower slopes. It never moves."""
    x0, y0, rows = L['fuji']
    return grid(x0, y0, rows)


def sea(L, k, n):
    """The trough and the near sea: flat Prussian blue, darker toward the bottom, under a
    paler line at the horizon where Fuji stands."""
    out = {}
    h = L['horizon']
    for y in range(h, N):
        for x in range(N):
            t = (y - h) / max(1, N - h)
            out[(x, y)] = BLUE[6] if t < 0.3 else BLUE[5] if t < 0.65 else BLUE[4]
    for x in range(N):
        out[(x, h)] = BLUE[7]
    return out


# The swell on the right, its foam crest curling forward: rising from the trough at the
# left to its crest and running off the panel.
SWELL_ART = [
    "............WW.W..",
    "..........WWWWW.W.",
    "........WWpppppWW.",
    "......WWpllllllppW",
    "....WWpllmmmmmmlll",
    "..WWpllmmBBBBBBmmm",
    "WWpllmmBBBBBBBBBBB",
]
SWELL_FACE = [
    "..........WW.W..",
    "........WWWWW.W.",
    "......WWpppppWW.",
    "....WWpllllllppW",
    "..WWpllmmmmmmlll",
    "WWpllmmBBBBBBmmm",
]


def swell(L, k, n):
    """The swell on the right, behind the near boat."""
    x0, y0, rows = L['swell']
    return grid(x0, y0, rows)


# Foam on the near water: short crests of the little waves, still.
ARC = ["pWWp"]


def near_water(L, k, n):
    """Short foam crests on the near water."""
    out = {}
    for (x, y) in L.get('arcs', ()):
        out.update(grid(x, y, ARC))
    return out


def spray(L, k, n):
    """Spray off the claw: a few still flecks in the air, and drops that fall from the
    fingers' tips, each over five frames, fading as they go."""
    out = {p: FOAM for p in L.get('flecks', ())}
    drops = wk.fall(n, L.get('drops', ()), [FOAM, FOAM, BLUE[10], BLUE[9]])
    out.update(drops[k])
    return out


# The small wave in front, shaped like the mountain: a foam cap like the snow, spilling
# down in tongues, its slopes keyed in paler blue.
SMALL_ART = [
    "..........W..........",
    ".........WWW.W.......",
    "........WWWWW........",
    ".......WWpWWpW.......",
    "......WplWpllWW......",
    ".....WplllllllpW.....",
    "....plllmmmmmlllp....",
    "...plmmmBBBBBmmmlp...",
    "..plmmBBBBBBBBBmmlp..",
    ".plmBBBBBBBBBBBBBmlp.",
    "plmBBBBBBBBBBBBBBBmlp",
]
SMALL_FACE = [
    "........W........",
    ".......WWW.W.....",
    "......WWpWW......",
    ".....WplllpW.....",
    "....pllmmmllp....",
    "...plmmBBBmmlp...",
    "..plmBBBBBBBmlp..",
    ".plmBBBBBBBBBmlp.",
    "plmBBBBBBBBBBBmlp",
]


def small_wave(L, k, n):
    """The small wave: it swells a pixel from frame 3 to 11 and settles, between the boats'
    moves; when it rises, its foot's row is filled from the row below it."""
    x0, y0, rows = L['small']
    up = wk.bob(n, 1, offset=1 / 16)[k]
    out = grid(x0, y0 - up, rows)
    if up:
        out.update(grid(x0, y0 + len(rows) - 1, rows[-1:]))
    return out


BOAT_ART = [
    "...e.e.e.e.e.e.e....",
    "..rrrrrrrrrrrrrrr..H",
    "hHHHHHHHHHHHHHHHHHHH",
    ".hsssssssssssssssh..",
]
BOAT_FACE = [
    "..e.e.e.e.e.e...",
    ".rrrrrrrrrrrrr.H",
    "hHHHHHHHHHHHHHHH",
    ".hsssssssssssh..",
]


def boat(stern, slope, rows, dy=0, flip=False):
    """An oshiokuri boat from a sprite drawn bow to the right, its stern at `stern` (x, y of
    the sprite's top-left), tilted `slope` rows a column (negative: the bow up), moved down dy."""
    sx, sy = stern
    out = {}
    w = len(rows[0])
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch not in SPRITE_COLOURS:
                continue
            ii = (w - 1 - i) if flip else i
            x = sx + ii
            y = sy + j + dy + int(math.floor(slope * i + 0.5))
            out[(x, y)] = SPRITE_COLOURS[ch]
    return out


# ---- the two versions' layouts

ART = dict(t=(0.0, 0.0, 1.0, 1.0), horizon=48,
           fuji=(37, 40, FUJI_ART),
           claw=CLAW_ART,
           fringe=[(18, 7, -1, -1), (14, 11, -1, -1), (10, 16, -1, -1), (6, 22, -1, -1), (3, 26, -1, -1)],
           swell=(46, 50, SWELL_ART),
           arcs=[(3, 57), (14, 61), (35, 60), (43, 62)],
           small=(12, 47, SMALL_ART),
           flecks=[(31, 29), (36, 31), (44, 28), (40, 35), (48, 32), (33, 38)],
           drops=[(1, (43, 24), (0.15, 1.0), 5), (6, (38, 26), (-0.1, 1.0), 5), (11, (45, 19), (0.2, 1.0), 5)],
           boats=dict(A=((1, 40), -0.22, BOAT_ART, True), B=((27, 51), 0.0, BOAT_ART, False),
                      C=((44, 57), -0.2, BOAT_ART, False)))

FACE = dict(t=(0.0, 24.9, 0.86, 0.61), horizon=52, shift=0.7, deep=10.0,
            fuji=(37, 45, FUJI_ART[:7]),
            claw=CLAW_FACE,
            fringe=[(15, 28, -1, -1), (12, 31, -1, -1)],
            spray=[(8, 35), (8, 34), (7, 33), (7, 32), (7, 31), (8, 30), (9, 30),
                   (4, 39), (3, 38), (3, 37), (3, 36), (4, 35), (5, 35),
                   (5, 28), (1, 33), (8, 26), (2, 29)],
            swell=(48, 53, SWELL_FACE),
            arcs=[(4, 61)],
            small=(14, 53, SMALL_FACE),
            flecks=[(30, 41), (40, 40), (35, 44)],
            drops=[(1, (36, 39), (0.0, 1.0), 4), (9, (32, 41), (-0.1, 1.0), 4)],
            boats=dict(A=((3, 50), -0.25, BOAT_FACE, True), B=((27, 55), 0.0, BOAT_FACE, False),
                       C=((46, 59), 0.0, BOAT_FACE, False)))


def compose(L, k, n):
    """The print's blocks for frame k, back to front: [(tag, {(x, y): colour})]."""
    layers = [('fuji', fuji(L)), ('sea', sea(L, k, n))]
    b = L['boats']
    bobs = {'A': wk.bob(n, 1, offset=0.0), 'B': wk.bob(n, 1, offset=0.35), 'C': wk.bob(n, 1, offset=0.7)}
    w = great_wave(L, k, n)
    cl, clear = claw(L, k, n)
    for p in clear:
        w.pop(p, None)
    layers.append(('sea', w))
    layers.append(('sea', back_fringe(L)))
    layers.append(('sea', cl))
    st, sl, rows, fl = b['B']
    layers.append(('boatB', boat(st, sl, rows, bobs['B'][k], fl)))
    layers.append(('sea', small_wave(L, k, n)))
    st, sl, rows, fl = b['A']
    layers.append(('boatA', boat(st, sl, rows, bobs['A'][k], fl)))
    layers.append(('sea', swell(L, k, n)))
    st, sl, rows, fl = b['C']
    layers.append(('boatC', boat(st, sl, rows, bobs['C'][k], fl)))
    layers.append(('sea', near_water(L, k, n)))
    layers.append(('sea', spray(L, k, n)))
    return layers


def flatten(layers, skip=()):
    """One frame's blocks printed in order: {(x, y): (colour, tag)}, the tags in `skip` left out."""
    out = {}
    for tag, px in layers:
        if tag in skip:
            continue
        for p, c in px.items():
            if 0 <= p[0] < N and 0 <= p[1] < N:
                out[p] = (c, tag)
    return out


def sky_stops(art):
    """The face: the series' calm Prussian band thinning into the grey-yellow sky; the art
    version: the print's grey band over the same sky."""
    return wk.art_sky(wk.SKY_YELLOW) if art else wk.face_sky(wk.SKY_YELLOW)


def paint(v):
    """Print the version: the sky as the backdrop, the sea, the wave, Fuji and the spray as
    still pixels and one `sea` layer of what changes, and each boat as its own moving layer."""
    L = ART if v.art else FACE
    wk.sky(v, sky_stops(v.art))
    n = v.n
    comp = [compose(L, k, n) for k in range(n)]
    boats = ('boatA', 'boatB', 'boatC')
    sea_frames = [{p: c for p, (c, t) in flatten(cl, skip=boats).items()} for cl in comp]
    wk.press(v, sea_frames, 'sea', role='bg')
    full = [flatten(cl) for cl in comp]
    for tag in boats:
        v.anim(tag, [{p: c for p, (c, t) in f.items() if t == tag} for f in full], lit=False)


if __name__ == '__main__':
    wk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    # the key moments: at rest (0), the claw curled and the bands lowest (8), and between
    wk.review(SLUG, face_keys=(0, 4, 8, 12), art_keys=(0, 4, 8, 12))
