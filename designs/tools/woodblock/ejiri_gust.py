"""ejiri-gust: A Gust at Ejiri, the ninth print of Artists I: The Floating World.

After Katsushika Hokusai, Ejiri in Suruga Province (c. 1832), from the Thirty-six Views of
Mount Fuji, drawn by us from the print's composition: never copied, traced or downsampled
from a scan or a photograph.

The picture. A sudden gust sweeps across a flat marsh from the left. A raised path runs
across it from the lower left up toward the right, and travellers on it bend into the
wind: a woman in a persimmon robe with a bundle on her back, sheets of white paper
streaming out of it and away on the wind; a man bent double, both hands on his straw hat;
a man whose hat has blown off, an arm flung up after it as it tumbles away over the marsh;
and a small figure farther along, bent low. Thin, wind-bent trees lean to the right on the
right, their sparse foliage streaming. Reeds bend along the path. Mount Fuji is a simple
white cone in a thin outline low on the horizon at the left. The sky is pale, with
Prussian-blue bokashi at the top; the marsh is a flat yellow-green with pale channels of
water. Flat areas and keylines only: no grain, no dithering. No text: the papers are blank.

The loop, 20 frames at 160 ms (3.2 s), calm and seamless:
- the papers drift along the wind in two chains that make one arcing band: each a small
  white rectangle two pixels wide, gliding along its chain's curve at 0.35-0.5 px a frame,
  turning slowly through three shapes (flat, tilted one way, tilted the other: a turned half
  is the white laid half over the sky), each held while it moves three pixels, four frames
  or more. Every paper is where the next one was after one loop. No two papers cross a
  pixel within five frames of each other, and no pixel goes on, off and on again in under
  half a second (the generator refuses a loop that breaks either);
- the hat, just snatched from its owner's head, tumbles through four poses (flat, tilted
  left, edge-on, tilted right) round a small orbit beside his raised hand, each held five
  frames;
- the reeds and the trees sway once a loop, a pixel at their tips;
- the woman's robe hem flaps, each pose held five frames.
The travellers otherwise hold their bent poses.

The face. The clock sits on the series' calm Prussian band (woodblock_kit.SKY_TOP) over
x 12-52, y 4-24, which thins into the pale sky from row 26. The papers stream low across the
sky below row 29 and up the right side column among the trees, out of the top; the
hat tumbles just above and downwind of its owner's raised arm. Nothing moves within a pixel of the clock's space.

The art version is the whole picture: the trees reach to the top of the panel, the papers
stream high across the sky to the upper right, and the hat tumbles just above its owner's raised hand, as on the face.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import woodblock_kit as wk  # noqa: E402
from woodblock_kit import N, mix, near_calm, stops_colour  # noqa: E402

SLUG = 'ejiri-gust'
FRAMES = 20
SPEED = 160
META = {"title": "A Gust at Ejiri", "category": "creative",
        "description": "After Katsushika Hokusai, Ejiri in Suruga Province (c. 1832). A gust carries "
                       "sheets of paper and a straw hat away over the marsh while the travellers bend "
                       "into the wind and the reeds and trees sway. #ukiyoe #hokusai #pixelart"}

# ---- the print's colours

SKY_DEEP = '#0D2343'
PALE = [(0, '#E2DDC8'), (30, '#E6E1CC'), (44, '#EAE4CF')]   # the pale sky under the bokashi

FUJI = '#F4F0E4'                  # Fuji: the paper left bare
FUJI_KEY = '#6E7C94'              # its thin outline, a pale indigo
FAR = '#7E8C96'                   # the far shore along the horizon
MARSH_FAR = '#CFCB9E'             # the marsh, pale at the horizon
MARSH_NEAR = '#9C9C5E'            # deepening to yellow-green at the front
WATER = '#B7CACC'                 # pale channels of water
WATER_KEY = '#7E9896'
PATH = '#E6DCB6'                  # the raised path's top
PATH_SIDE = '#BCA978'             # its front face
PATH_KEY = '#6C5E3C'              # its keyline
REED = '#4C5A2C'                  # reeds
REED_LT = '#7C8A44'               # their tips
TRUNK = '#3A2E26'                 # the trees' thin trunks
TRUNK_LT = '#6A5844'
LEAF = '#2C3E2A'                  # their streaming foliage
LEAF_LT = '#55724A'

PAPER_W = '#FBF8EE'               # a sheet of paper, flat to us

HAT = '#CFA95C'                   # the straw hat
HAT_DK = '#7A5A26'                # its rim and underside
HAT_IN = '#5A421C'

LEGEND = {
    'k': HAT, 'K': HAT_DK,
    'r': '#33405E', 'R': '#1E2640',              # an indigo robe
    'p': '#CC6630', 'P': '#8C3E1A',              # a persimmon robe
    'g': '#4E7A54', 'G': '#2A5636',              # a green bundle cloth
    'o': '#AE8A32', 'O': '#7A5E1C',              # an ochre robe
    's': '#E2B88E', 'h': '#141418', 'l': '#26242A', 'w': PAPER_W,
}


def sky_stops(art):
    """The pale sky: on the face the series' calm band to row 25, thinning into it; on the art
    version the Prussian bokashi at the top thinning into it by row 22."""
    if art:
        return wk.art_sky(PALE, band=SKY_DEEP, rows=22, top=1.0)
    return wk.face_sky(PALE, start=26, fade=8)


# ---- the still print

def fuji(L):
    """Fuji: a simple pale cone with a flat little top, its sides flaring a little at the foot,
    in a thin pale-indigo outline, low on the horizon at the left."""
    ax, ay, hw = L['fuji']
    h = L['horizon'] - ay
    area = set()
    for y in range(ay, L['horizon'] + 1):
        t = (y - ay) / h
        half = 1.2 + (hw - 1.2) * t ** 1.25
        for x in range(int(ax - half - 1), int(ax + half + 2)):
            if abs(x + 0.5 - ax) <= half:
                area.add((x, y))
    out = {p: FUJI for p in area}
    out.update(wk.keyline(area, FUJI_KEY, sides=('top', 'left', 'right')))
    return out


def ground(L):
    """The marsh below the horizon: the far shore's thin line with a few far trees, the marsh
    graded from pale at the horizon to yellow-green at the front, two pale channels of water,
    and the raised path."""
    out = {}
    h = L['horizon']
    for y in range(h, N):
        t = (y - h) / max(1, N - 1 - h)
        c = mix(MARSH_FAR, MARSH_NEAR, wk.smoothstep(t) ** 0.8)
        for x in range(N):
            out[(x, y)] = c
    for x in range(N):
        out[(x, h)] = FAR
    for (x0, x1, y, w) in L['water']:
        for x in range(x0, x1 + 1):
            for j in range(w):
                out[(x, y + j)] = WATER
            out[(x, y + w)] = WATER_KEY
    # the raised path, its top edge and its keyline soft where they step a row: the pale top
    # two rows deep, a darker front face, a keyline under it
    for x in range(N):
        tf = path_y(L, x)
        top = int(math.floor(tf))
        fr = tf - top
        above, below = out[(x, top)], out.get((x, top + 5), MARSH_NEAR)
        for y in range(top, top + 5):
            out[(x, y)] = PATH if y < top + 3 else PATH_SIDE if y == top + 3 else PATH_KEY
        out[(x, top)] = mix(PATH, above, fr)
        out[(x, top + 3)] = mix(PATH_SIDE, PATH, fr)
        out[(x, top + 4)] = mix(PATH_KEY, PATH_SIDE, fr)
        if top + 5 < N:
            out[(x, top + 5)] = mix(below, PATH_KEY, fr)
    return out


def path_y(L, x):
    """The path's top at column x, a fraction of a row: it climbs from the lower left and
    levels out toward the trees on the right (L['path'] = x0, y0, x1, y1)."""
    x0, y0, x1, y1 = L['path']
    t = max(0.0, min(1.0, (x - x0) / float(x1 - x0)))
    return y0 + (y1 - y0) * (1 - (1 - t) ** 1.8)


def path_top(L, x):
    """The first full row of the path's top at column x: where the travellers stand."""
    return int(math.floor(path_y(L, x))) + 1


# ---- the travellers, bent into the wind from the left

TRAVELLERS = {
    # the woman with the bundle on her back, the papers streaming out of it; her hem flaps
    'bundle': ([".kkk....",
                "kkkkK.w.",
                ".Kspgg..",
                "..ppggg.",
                "..pppgG.",
                "...ppPP.",
                "...pPPP.",
                "..l..l..",
                ".l...l.."],
               [".kkk....",
                "kkkkK.w.",
                ".Kspgg..",
                "..ppggg.",
                "..pppgG.",
                "...ppPPP",
                "...pPP.P",
                "..l..l..",
                ".l...l.."]),
    # a man bent double, both hands on his hat
    'clutch': ([".kkk...",
                "skkkKs.",
                ".ssrr..",
                "..rrrr.",
                "...rrRr",
                "...rRR.",
                "...rRR.",
                "..l..l.",
                ".l...l."],),
    # the man whose hat has blown off: hatless, an arm flung up after it
    'hatless': ([".....s.",
                 "..h..o.",
                 ".hss.o.",
                 "..sooo.",
                 "..oooO.",
                 "..ooOO.",
                 "..ooOO.",
                 "..l..l.",
                 ".l...l."],),
    # a small figure farther along, bent low
    'far': ([".kk..",
             "kkkK.",
             ".rrr.",
             "..rRr",
             "..rR.",
             ".l.l."],),
}


def traveller(kind, x0, y0, pose=0):
    rows = TRAVELLERS[kind][pose % len(TRAVELLERS[kind])]
    out = {}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in LEGEND:
                out[(x0 + i, y0 + j)] = LEGEND[ch]
    return out


def place(L, kind, x):
    """Where a traveller stands: its feet on the path's top at column x + 2."""
    rows = TRAVELLERS[kind][0]
    return x, path_top(L, x + 2) - len(rows) + 1


# ---- the trees and the reeds, which sway once a loop

def sway(k, n, offset=0.0):
    """0 at rest, 1 at the gust's height, once a loop."""
    return 0.5 * (1 - math.cos(2 * math.pi * (k / n + offset)))


def tree_frames(L, n):
    """The thin trees: (base x, base row, top x, top row, sway px, phase, foliage). A trunk is a
    pixel a row (two at its foot), bowed by the wind: it rises nearly straight and bends over
    to the right toward its top. Foliage: (row, length) clumps blown out to the right of the
    trunk, ragged at their ends, a shorter row under each. Each tree sways right by up to
    `sway` pixels at its top and back, once a loop."""
    out = [dict() for _ in range(n)]
    for (bx, by, tx, ty, amp, off, leaves) in L['trees']:
        h = float(by - ty)

        def trunk_x(y, s):
            t = (by - y) / h
            return bx + (tx - bx) * t ** 2.2 + amp * s * t ** 1.6

        for k in range(n):
            s = sway(k, n, off)
            f = out[k]
            prev = None
            for y in range(by, ty - 1, -1):
                x = int(math.floor(trunk_x(y, s) + 0.5))
                if prev is not None and x - prev > 1:
                    for xx in range(prev + 1, x):
                        f[(xx, y + 1)] = TRUNK
                f[(x, y)] = TRUNK
                if by - y < 3:
                    f[(x + 1, y)] = TRUNK_LT
                prev = x
            for (ly, ln) in leaves:
                x = int(math.floor(trunk_x(ly, s) + 0.5))
                for j in range(-1, ln + 1):
                    f[(x + j, ly)] = LEAF_LT if j == ln else LEAF
                for j in range(0, ln):
                    f[(x + j, ly + 1)] = LEAF
                f[(x + 1, ly - 1)] = LEAF_LT
    return out


def reed_frames(L, n):
    """Reeds: thin stalks bent to the right, their tips a lighter green; each sways a pixel
    further right and back once a loop, the gust passing from left to right across them."""
    out = [dict() for _ in range(n)]
    for (x0, yb, h, lean) in L['reeds']:
        off = -x0 / 160.0
        for k in range(n):
            s = sway(k, n, off)
            for j in range(h):
                t = (j + 1) / h
                x = x0 + int(math.floor(lean * t ** 1.5 + s * t ** 2 + 0.5))
                out[k][(x, yb - j)] = REED_LT if j == h - 1 else REED
    return out


# ---- the papers

def chain_path(pts):
    """A chain's curve as points and the arc length at each."""
    P = np.array(pts, float)
    seg = np.sqrt(((P[1:] - P[:-1]) ** 2).sum(axis=1))
    return P, np.concatenate([[0.0], np.cumsum(seg)])


def at(P, S, s):
    """The point at arc length s along the curve, and its unit normal."""
    i = int(np.clip(np.searchsorted(S, s) - 1, 0, len(S) - 2))
    t = (s - S[i]) / max(1e-9, S[i + 1] - S[i])
    p = P[i] + (P[i + 1] - P[i]) * t
    d = P[i + 1] - P[i]
    d = d / max(1e-9, float(np.hypot(*d)))
    return p, np.array([-d[1], d[0]])


# A sheet's shapes as it turns, the levels of its two pixels side by side: flat to us (both
# white), tilted one way (its left half white, the right turned away), tilted the other.
# A turned half is the white laid over what is behind (SHADE), so it always lies between
# the sky and the white: as a sheet crosses a pixel, the pixel only ever brightens and
# dims once, on the pale sky as on the blue. The footprint stays two pixels wide, so as a
# sheet moves on each pixel it crosses is covered for one stretch of frames.
SHAPES = [(1.0, 1.0), (1.0, 0.0), (0.0, 1.0)]
SHADE = 0.5           # how much white a turned half shows over the sky behind it
SHAPE_STEP = 3        # a shape is held while the sheet moves this many pixels (about 4 frames)


def paper_frames(chains, n, keep, phases=None):
    """Chains of papers: (curve points, D px apart along it, phase, shape offset). Paper j of
    a chain is at arc length phase + j*D + k*D/n at frame k, so after a loop every paper is
    where the next one was; its shape comes from where it is along the curve, so that loops
    too. It comes out of the bundle (hidden behind the woman at the curve's start) and
    leaves the panel at the end. phases: override each chain's phase. Returns n frames of
    {(x, y): level} (1: white, 0: a turned half) and each pixel's frames lit per chain."""
    out = [dict() for _ in range(n)]
    lit = {}
    for idx, (pts, D, ph, so) in enumerate(chains):
        if phases is not None:
            ph = phases[idx]
        P, S = chain_path(pts)
        for k in range(n):
            for j in range(-1, int(S[-1] / D) + 2):
                s = ph + j * D + k * D / n
                if s < 0 or s > S[-1]:
                    continue
                q, _ = at(P, S, s)
                ax, ay = int(math.floor(q[0])), int(math.floor(q[1] + 0.5))
                # its shape from its whole-pixel place, so it turns only as it steps
                shape = SHAPES[int(math.floor((ax - ay) / SHAPE_STEP + so)) % len(SHAPES)]
                for dx, c in enumerate(shape):
                    x, y = ax + dx, ay
                    if not (0 <= x < N and 0 <= y < N) or not keep(x, y):
                        continue
                    lit.setdefault((x, y), {}).setdefault(idx, set()).add(k)
                    out[k][(x, y)] = c
    return out, lit


def settle_papers(chains, n, keep, seed=1, tries=4000):
    """The chains' phases: as given if they keep five frames apart, else the first of a seeded
    search that does."""
    import random
    pf, lit = paper_frames(chains, n, keep)
    if not spacing_problems(lit, n):
        return pf, lit, [c[2] for c in chains]
    rng = random.Random(seed)
    best = None
    for _ in range(tries):
        ph = [0.0] + [round(rng.uniform(0, c[1]), 1) for c in chains[1:]]
        pf, lit = paper_frames(chains, n, keep, ph)
        bad = spacing_problems(lit, n)
        if not bad:
            return pf, lit, ph
        if best is None or len(bad) < best[0]:
            best = (len(bad), ph, bad)
    raise ValueError(f'no phases keep the papers five frames apart; best {best[1]}: {best[2][:6]}')


def spacing_problems(lit, n, gap=5):
    """Pixels two chains (or a chain's own two papers) cross within `gap` frames of each other."""
    bad = []
    for p, by in lit.items():
        sets = list(by.values())
        for i in range(len(sets)):
            for j in range(i + 1, len(sets)):
                d = min(min((a - b) % n, (b - a) % n) for a in sets[i] for b in sets[j])
                if d < gap:
                    bad.append((p, d))
    return bad


# ---- the hat, tumbling

HAT_POSES = [
    # a straw hat seen from four angles as it tumbles: the brim a flat ellipse with the low
    # crown on it, its underside and far rim in the darker straw
    # nearly flat, crown up
    (["..kk..",
      "kkkkkk",
      ".KKKK."], (0, 0)),
    # tilted down to the left
    (["...kkK",
      ".kkkkK",
      "kkkKK.",
      "KK...."], (0, -1)),
    # nearly edge-on: a thin slanted lens
    (["....kK",
      "..kkK.",
      "kKK..."], (1, 0)),
    # tilted down to the right
    (["Kkk...",
      "Kkkkk.",
      ".KKkkk",
      "....KK"], (0, -1)),
]
HAT_LEG = {'k': HAT, 'K': HAT_DK}
HAT_HOLD = 5


def hat_frames(x0, y0, n):
    """The hat tumbling round a small orbit through its four poses, each held HAT_HOLD frames."""
    out = []
    for k in range(n):
        rows, (ox, oy) = HAT_POSES[(k // HAT_HOLD) % len(HAT_POSES)]
        f = {}
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in HAT_LEG:
                    f[(x0 + ox + i, y0 + oy + j)] = HAT_LEG[ch]
        out.append(f)
    return out


# ---- the two versions

FACE = dict(
    horizon=44,
    fuji=(13.0, 31, 15.0),
    water=[(20, 44, 48, 1), (0, 12, 50, 1), (40, 63, 59, 1)],
    path=(0, 60, 63, 48),
    travellers=[('bundle', 7, 0), ('clutch', 18, 0), ('hatless', 27, 0), ('far', 43, 0)],
    hat=(34, 39),
    # (base x, base row, top x, top row, sway, phase, foliage (row, length))
    trees=[(54, 51, 62, 3, 1.0, 0.0, [(6, 3), (13, 3), (21, 2), (30, 2)]),
           (58, 50, 66, 14, 1.0, 0.04, [(20, 2), (28, 2)]),
           (48, 51, 53, 31, 1.0, 0.08, [(33, 2), (38, 2)])],
    reeds=[(2, 62, 4, 2), (5, 63, 5, 2), (14, 61, 3, 1), (16, 62, 4, 2), (25, 60, 4, 2), (33, 58, 3, 1),
           (36, 59, 4, 2), (41, 57, 3, 1), (48, 56, 4, 2), (52, 55, 3, 1), (60, 63, 5, 2), (58, 47, 3, 1)],
    papers=[
        # (curve, D px apart, phase, shape offset)
        (wk.path((13.0, 52.0), ((17.0, 40.0), (25.0, 32.0), (36.0, 31.0)),
                 ((46.0, 30.5), (53.0, 31.0), (56.0, 25.0)), ((58.0, 18.0), (56.0, 8.0), (58.0, -3.0))),
         9.0, 0.0, 0.0),
        (wk.path((14.0, 52.0), ((20.0, 43.0), (28.0, 36.0), (40.0, 35.0)),
                 ((50.0, 34.0), (58.0, 33.0), (66.0, 31.0))),
         10.0, 4.0, 1.0),
    ],
)

ART = dict(
    horizon=44,
    fuji=(13.0, 30, 15.0),
    water=FACE['water'],
    path=FACE['path'],
    travellers=FACE['travellers'],
    hat=(34, 39),
    trees=[(50, 51, 63, 0, 1.0, 0.0, [(3, 3), (9, 3), (16, 3), (24, 2)]),
           (55, 50, 66, 10, 1.0, 0.04, [(15, 2), (23, 2), (31, 2)]),
           (45, 51, 51, 26, 1.0, 0.08, [(28, 2), (34, 2)])],
    reeds=FACE['reeds'],
    papers=[
        (wk.path((13.0, 52.0), ((15.0, 40.0), (21.0, 29.0), (30.0, 21.0)),
                 ((38.0, 14.0), (48.0, 9.0), (66.0, 5.0))),
         7.0, 0.0, 0.0),
        (wk.path((14.0, 52.0), ((18.0, 41.0), (24.0, 32.0), (33.0, 24.0)),
                 ((41.0, 17.0), (50.0, 13.0), (66.0, 10.0))),
         8.0, 4.0, 1.0),
    ],
)


def compose_still(L, stops):
    f = {}
    for y in range(N):
        c = stops_colour(stops, y)
        for x in range(N):
            f[(x, y)] = c
    f.update(fuji(L))
    f.update(ground(L))
    return {p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N}


def figures(L, n):
    """The travellers frame by frame: only the woman's hem flaps, each pose held five frames."""
    out = [dict() for _ in range(n)]
    for (kind, x, _) in L['travellers']:
        x0, y0 = place(L, kind, x)
        for k in range(n):
            out[k].update(traveller(kind, x0, y0, (k // 5) % 2))
    return out


def paint(v):
    L = ART if v.art else FACE
    stops = sky_stops(v.art)
    wk.sky(v, stops)
    n = v.n
    still = compose_still(L, stops)
    tf = tree_frames(L, n)
    rf = reed_frames(L, n)
    ff = figures(L, n)
    hf = hat_frames(L['hat'][0], L['hat'][1], n)
    front = set().union(*ff) | set().union(*tf)

    def keep(x, y):
        return (x, y) not in front and (v.art or not near_calm(x, y))

    pf, lit, ph = settle_papers(L['papers'], n, keep)
    print(f"{'art' if v.art else 'face'} paper phases: {ph}")
    frames = []
    for k in range(n):
        f = dict(still)
        f.update(rf[k])
        for p, lv in pf[k].items():
            f[p] = PAPER_W if lv else mix(f[p], PAPER_W, SHADE)
        f.update(tf[k])
        f.update(hf[k])
        f.update(ff[k])
        frames.append({p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N})
    problems = flicker_problems(frames, SPEED)
    if problems:
        raise ValueError(f"{'art' if v.art else 'face'}: {len(problems)} px flicker, e.g. {problems[:6]}")
    wk.press(v, frames, 'gust', role='anim')


def flicker_problems(frames, speed_ms, delta=12, limit=0.5):
    """flicker.py's rule on the composed frames: a pixel whose luma goes on, off and on (each a
    change of `delta` or more) in under `limit` seconds."""
    n = len(frames)
    keys = set().union(*frames)
    bad = []

    def luma(c):
        r, g, b = wk.rgb(c)
        return 0.299 * r + 0.587 * g + 0.114 * b
    for p in keys:
        seq = [luma(f[p]) for f in frames]
        turns = []
        for k in range(n):
            d = seq[(k + 1) % n] - seq[k]
            if abs(d) >= delta and (not turns or turns[-1][1] != (d > 0)):
                turns.append((k, d > 0))
        if len(turns) >= 2 and turns[0][1] == turns[-1][1]:
            turns = turns[1:]
        if len(turns) < 3:
            continue
        ks = [k for k, _ in turns] + [k + n for k, _ in turns]
        best = min((ks[i + 2] - ks[i]) * speed_ms / 1000.0 for i in range(len(turns)))
        if best < limit:
            bad.append((p, round(best, 2)))
    return sorted(bad)


def moment_view(version, box, frames, scale=8, name=None):
    """A part of a version (box: x0, y0, x1, y1 inclusive) over the listed frames at `scale`."""
    rel = 'scene.json' if version == 'face' else os.path.join('art', 'scene.json')
    with open(os.path.join(wk.DESIGNS, SLUG, rel)) as fh:
        fr = wk.render_frames(json.load(fh))
    x0, y0, x1, y1 = box
    w, h = (x1 - x0 + 1) * scale, (y1 - y0 + 1) * scale
    frames = list(frames)
    sheet = Image.new('RGB', (len(frames) * (w + 8) - 8, h + 16), (36, 36, 36))
    draw = ImageDraw.Draw(sheet)
    for i, k in enumerate(frames):
        crop = Image.fromarray(fr[k][y0:y1 + 1, x0:x1 + 1].astype('uint8'))
        sheet.paste(crop.resize((w, h), Image.NEAREST), (i * (w + 8), 16))
        draw.text((i * (w + 8) + 2, 2), f'{version} {k}', fill=(200, 200, 200))
    out = os.path.join(wk.DESIGNS, SLUG, name or f'gust-{version}.png')
    sheet.save(out)
    print('moment:', out)
    return out


if __name__ == '__main__':
    wk.text_contrast()
    wk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    wk.review(SLUG, face_keys=(0, 5, 10, 15), art_keys=(0, 5, 10, 15))
    moment_view('face', (0, 26, 63, 63), range(0, 20, 4), scale=6)
    moment_view('art', (0, 0, 63, 63), range(0, 20, 5), scale=6)
