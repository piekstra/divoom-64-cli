"""kirifuri-falls: Kirifuri Falls, the eighth print of Artists I: The Floating World.

After Katsushika Hokusai, Kirifuri Waterfall at Kurokami Mountain (c. 1832), drawn by us
from the print's composition: never copied, traced or downsampled from a scan or a
photograph.

The picture. A tall waterfall pours over the top of a steep cliff. Near the top it is one
broad pale sheet, faint blue lines running down it; part way down it strikes the rock and
splits into five long fingers that spread like the fingers of a hand, the middle one
longest, each pale blue-white and keylined in Prussian blue, the gaps opening first as pale
lines in the water before the dark rock shows between them. They fall into a Prussian-blue
pool. The cliff is built of rounded rocks in pine green, Prussian blue and indigo, the
lower ones in front of the upper like scales, each with a dark keyline and a lit band along
its rounded top: greener high up where flat-tufted pines stand on the crowns, bluer low
down by the water. Above the crowns, in the upper corners, the sky is a Prussian bokashi
thinning to Hokusai's grey-yellow. Bottom left, three small pilgrims in wide straw hats and
pale robes stand on an ochre ledge and look up at the falls: one points, one leans on a
staff, one carries an indigo bundle. Flat areas only: no grain, no dithering.

The loop, 16 frames at 160 ms (2.56 s), calm and seamless. On every finger and across the
sheet a few long, soft streaks of slightly paler water slide down the water's own line, 11
px apart and 0.69 px a frame, each finger at its own phase. A pixel's level is a soft bump
of where it sits along its finger, so as a streak passes it brightens once and fades once
(two small steps up, two down, about 10 luma each) and is lit again only a whole loop
later: only the pixels at a streak's head and tail change in a frame. At the foot of the
falls a spray mist over the pool swells and settles once a loop. Nothing else moves.

The face. The clock sits on the Prussian band over x 12-52, y 4-24. The cliff rises to the
top only in the side columns, pines on its crowns; under the clock a rounded crown meets
row 26 and the falls pour from there, a shorter sheet splitting into the same five
fingers. The top two rows of water, beside the clock, are still; the streaks run from row
28 down.

The art version is the whole composition: the falls from the panel's top edge to the pool,
the cliff's crowns and pines lower so the sky's bokashi shows in the upper corners.
"""
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import woodblock_kit as wk  # noqa: E402
from woodblock_kit import N, mix, near_calm, stops_colour, noise, hexof  # noqa: E402

SLUG = 'kirifuri-falls'
FRAMES = 16
SPEED = 160
META = {"title": "Kirifuri Falls", "category": "creative",
        "description": "After Katsushika Hokusai, Kirifuri Waterfall at Kurokami Mountain (c. 1832). "
                       "Water slides softly down the falls' long fingers over the dark cliff while "
                       "the spray breathes at its foot and three pilgrims look up. "
                       "#ukiyoe #hokusai #pixelart"}

# ---- the print's colours

SKY = wk.SKY_YELLOW
WATER = ['#C6D9E2', '#D3E3E9', '#DFEBEE']     # a finger's pale blue-white, and the streak's two levels
STRAND = '#9DBACA'                            # a faint blue line between strands on the broad sheet
KEY = '#163258'                               # the falls' Prussian keyline
POOL = ['#1F4776', '#2C5884']                 # the pool at the foot: deep, and its lighter top
MIST = '#E4ECEC'

ROCK = {
    # family: (keyline, shadow, flat, lit top)
    'g': (hexof('pine', 1), hexof('pine', 2.5), hexof('pine', 4), hexof('pine', 6)),
    'b': (hexof('prussian', 1), hexof('prussian', 2.5), hexof('prussian', 4), hexof('prussian', 6)),
    'i': (hexof('indigo', 1), hexof('indigo', 2.5), hexof('indigo', 4), hexof('indigo', 6)),
}
CLIFF_BASE = hexof('indigo', 2)
PINE = hexof('pine', 3)
PINE_DK = hexof('pine', 1)
TRUNK = hexof('sumi', 3)
LEDGE = hexof('ochre', 3)
LEDGE_LIT = hexof('ochre', 5)
LEDGE_DK = hexof('ochre', 1)
HAT = hexof('ochre', 6)
HAT_DK = hexof('ochre', 3)
ROBE = hexof('paper', 8)
ROBE_DK = hexof('paper', 5)
LEG = hexof('sumi', 2)
SKIN = hexof('persimmon', 8)
BUNDLE = hexof('indigo', 6)
STAFF = hexof('ochre', 5)
SASH = hexof('indigo', 3)
ROBE_KEY = hexof('paper', 1)


def sky_stops(art):
    if art:
        return wk.art_sky(SKY, band=wk.BAND_PRUSSIAN, rows=16, top=1.0)
    return wk.face_sky(SKY)


# ---- the cliff

def silhouette(bumps):
    """The cliff's top edge as rounded crowns: {x: top row}, the highest crown at each column."""
    top = {}
    for x in range(N):
        best = N
        for (cx, cy, r) in bumps:
            dx = x + 0.5 - cx
            if abs(dx) < r:
                best = min(best, cy - math.sqrt(r * r - dx * dx))
        top[x] = best
    return top


def lobes_for(L, area):
    """Rounded rocks to cover the cliff: staggered rows of wide ellipses, each row half a rock
    across from the last, jittered, so they overlap like scales with no gap between."""
    rng = random.Random(L['seed'])
    out = []
    ys = sorted({y for (_, y) in area})
    y0 = ys[0] - 2
    r = 0
    y = y0
    while y < N + 6:
        x = -6 + (r % 2) * L['rock_w'] * 0.5 + rng.uniform(-3, 3)
        while x < N + 6:
            rx = L['rock_w'] * rng.uniform(0.55, 0.9)
            ry = L['rock_h'] * rng.uniform(0.75, 1.2)
            # greener high on the cliff where the pines grow, bluer low down by the water
            v = noise(int(x // 7), int(y // 6), L['seed'] + 17) + (y - 32) / 90.0
            fam = 'g' if v < 0.45 else ('b' if v < 0.82 else 'i')
            out.append((x + rng.uniform(-2.5, 2.5), y + rng.uniform(-2, 2), rx, ry, fam))
            x += L['rock_w'] * rng.uniform(0.75, 1.2)
        y += L['rock_h'] * rng.uniform(0.6, 0.85)
        r += 1
    return out


def cliff(L):
    """The cliff: rounded rocks in pine green, Prussian blue and indigo, the lower ones in front
    of the upper like scales, each with its rounded top lit and keylined."""
    top = silhouette(L['crowns'])
    area = {(x, y) for x in range(N) for y in range(N) if y + 0.5 >= top[x]}
    out = {p: CLIFF_BASE for p in area}
    lobes = lobes_for(L, area)
    lobes.sort(key=lambda b: b[1])
    for (cx, cy, rx, ry, fam) in lobes:
        kl, sh, fl, lt = ROCK[fam]
        px = {(x, y) for (x, y) in area
              if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1.0}
        if not px:
            continue
        rim = wk.edge(px, sides=('top',))
        lit = {(x, y + 1) for (x, y) in rim if x + 0.5 < cx + rx * 0.3}
        for p in px:
            x, y = p
            u = (x + 0.5 - cx) / rx
            if p in lit:
                out[p] = lt
            elif u > 0.7:
                out[p] = sh
            else:
                out[p] = fl
        for p in wk.edge(px, sides=('top',)):
            out[p] = kl
    # the edge against the sky: a dark keyline
    for p in wk.edge(area, sides=('top',)):
        out[p] = ROCK['i'][0]
    return out, area, top


PINE_SPRITE = ["..aaa..",
               ".aaaaa.",
               "bbbbbbb",
               "...t...",
               ".aaaa..",
               "bbbbbb.",
               "...t...",
               "...t..."]
PINE_SMALL = [".aa.",
              "aaaa",
              "bbbb",
              ".t..",
              ".t.."]


def pine(x0, y0, small=False):
    """A pine on the cliff's crown: flat tufts, pale on top and dark beneath, a sumi trunk."""
    rows = PINE_SMALL if small else PINE_SPRITE
    legend = {'a': PINE, 'b': PINE_DK, 't': TRUNK}
    return {(x0 + i, y0 + j): legend[ch] for j, row in enumerate(rows) for i, ch in enumerate(row)
            if ch in legend}


# ---- the falls

class Strand:
    """One finger of water: a smooth path from the lip down, its points with arc length, a
    half-width at each point, and its own phase for the streaks."""

    def __init__(self, pts, w0, w1, off):
        self.P = np.array(pts, float)
        seg = np.sqrt((np.diff(self.P, axis=0) ** 2).sum(axis=1))
        self.s = np.concatenate([[0.0], np.cumsum(seg)])
        self.len = self.s[-1]
        self.w0, self.w1, self.off = w0, w1, off

    def near(self, x, y):
        """(distance, arc length, half-width) from the pixel's centre to the path."""
        q = np.array([x + 0.5, y + 0.5])
        d = np.sqrt(((self.P - q) ** 2).sum(axis=1))
        i = int(np.argmin(d))
        t = self.s[i] / self.len
        return d[i], self.s[i], self.w0 + (self.w1 - self.w0) * t


def strands(L):
    out = []
    rng = random.Random(L['seed'] + 1)
    for (x0, y0, x1, y1, bow, w0, w1) in L['fingers']:
        split = L['split']
        pts = wk.path((x0, y0 - 4), ((x0, split - 2), (x0 + bow, split + 4), (x0 + bow, split + 4)),
                      ((x0 + bow + (x1 - x0 - bow) * 0.3, split + 10),
                       (x1, y1 - (y1 - split) * 0.35), (x1, y1)))
        out.append(Strand(pts, w0, w1, rng.random()))
    return out


def falls_map(L):
    """Every water pixel: {(x, y): (strand index, arc length)}, the strand lines on the broad
    sheet, and the keyline round it."""
    S = strands(L)
    water, lines = {}, set()
    for y in range(L['lip'], N):
        for x in range(N):
            hits = []
            for i, st in enumerate(S):
                d, s, w = st.near(x, y)
                if d <= w:
                    hits.append((d, i, s))
            if not hits:
                continue
            hits.sort()
            water[(x, y)] = (hits[0][1], hits[0][2])
            if len(hits) > 1 and abs(hits[0][0] - hits[1][0]) < 0.5 and y > L['lip'] + 1:
                lines.add((x, y))
    key = wk.ring(set(water))
    key = {p for p in key if p[1] >= L['lip'] and 0 <= p[0] < N and p[1] < N}
    # where two fingers part, the gap opens as a pale line in the water before the rock
    # shows between them, so the sheet parts and never has dark holes in it
    parting = set()
    for (x, y) in key:
        if y >= L['split'] + L['part']:
            continue
        left = any((x - d, y) in water for d in (1, 2))
        right = any((x + d, y) in water for d in (1, 2))
        if left and right:
            parting.add((x, y))
    return S, water, lines | parting, key - parting


def streak_level(S, i, s, k, n, L):
    """The streak's level (0, 1, 2) at arc length s of strand i in frame k: soft bumps spaced
    `period` px apart sliding down the strand at period*cycles/n px a frame."""
    P = L['period']
    u = ((s - L['cycles'] * P * k / n) / P + S[i].off) % 1.0
    b = max(0.0, 1.0 - abs(u - 0.5) / L['streak'])
    b = wk.smoothstep(b)
    return int(round(2 * b - 0.15)) if b > 0 else 0


# ---- the pilgrims

# Three pilgrims in wide straw hats and pale robes, each its own shape: the brim wider than
# the body, the robe keylined in a dark tone on its shadowed side, a dark sash at the waist and the hem flaring.
# The first leans back with an arm raised, pointing up at the falls; the second stands
# straight with a staff taller than he is; the third stoops under an indigo bundle. Each is
# (x offset, rows, bottom row on the ledge).
PILGRIM_FIGS = [
    (0, [".....f",
         ".....r",
         ".kkk.r",
         "kkkkKr",
         "..frrd",
         ".rrrRd",
         ".bbbd.",
         ".rrRd.",
         "rrrrRd",
         ".l..l."]),
    (7, [".....s",
         ".....s",
         "..kk.s",
         "kkkkKs",
         "..fd.s",
         ".rrRfs",
         ".bbbds",
         ".rrRds",
         ".rrRds",
         "rrrrRs",
         ".l.l.s"]),
    (13, [".ii....",
          "iiikkk.",
          "iikkkkK",
          "iiirfd.",
          ".irrRd.",
          "..bbbd.",
          ".rrrRd.",
          "rrrrrRd",
          ".l...l."]),
]
PILGRIM_LEGEND = {'k': HAT, 'K': HAT_DK, 'r': ROBE, 'R': ROBE_DK, 'd': ROBE_KEY, 'b': SASH,
                  'l': LEG, 's': STAFF, 'f': SKIN, 'i': BUNDLE}


def pilgrims(x0, base):
    """The three pilgrims, standing on the ledge with their feet on row `base`."""
    out = {}
    for dx, rows in PILGRIM_FIGS:
        top = base - len(rows) + 1
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in PILGRIM_LEGEND:
                    out[(x0 + dx + i, top + j)] = PILGRIM_LEGEND[ch]
    return out


def ledge(L):
    """The rocky ledge the pilgrims stand on, bottom left: a rounded ochre stone, lit along
    its top under a dark keyline, falling away to the pool on its right."""
    y0 = L['ledge']
    pts = wk.path((-1.0, y0 + 0.5), ((5, y0 - 0.6), (11, y0 - 0.6), (16, y0 + 0.5)),
                  ((20, y0 + 2), (22, y0 + 6), (23, 64.0)), (-1.0, 64.0))
    area = wk.polygon(pts)
    out = {p: LEDGE for p in area}
    top = wk.edge(area, sides=('top', 'right'))
    for (x, y) in top:
        if (x, y + 1) in area:
            out[(x, y + 1)] = LEDGE_LIT
    for p in top:
        out[p] = LEDGE_DK
    for p in wk.line(4, y0 + 5, 9, y0 + 7) + wk.line(13, y0 + 4, 16, y0 + 9):
        if p in area:
            out[p] = LEDGE_DK
    return out


# ---- the two versions

ART = dict(
    seed=3,
    crowns=[(3, 27, 10), (14, 20, 8), (24, 9, 5), (32, 12, 8), (40, 7, 5), (51, 16, 8), (62, 21, 8)],
    rock_w=15, rock_h=9,
    pines=[(9, 1, False), (19, 1, True), (46, 1, False), (56, 1, True)],
    lip=0, split=20, part=4,
    fingers=[(29.0, 0, 20.0, 52, -3.0, 1.6, 1.1), (31.0, 0, 25.0, 55, -1.5, 1.6, 1.2),
             (32.5, 0, 31.5, 57, 0.0, 1.6, 1.3), (34.0, 0, 38.0, 55, 1.5, 1.6, 1.2),
             (36.0, 0, 44.0, 51, 3.0, 1.6, 1.1)],
    pool=56, ledge=55, pilgrims=(0, 54),
    mist=(31.0, 55.0, 13.0, 4.0),
    period=11.0, cycles=1, streak=0.28,
)

FACE = dict(
    seed=3,
    crowns=[(2, 13, 9), (61, 11, 8), (14, 38, 10), (32, 40, 14), (50, 38, 10)],
    rock_w=13, rock_h=8,
    pines=[(0, 1, False), (57, 1, True), (8, 1, True), (51, 1, False)],
    lip=26, split=32, part=4,
    fingers=[(29.5, 26, 21.0, 54, -1.0, 1.5, 1.1), (31.0, 26, 26.0, 57, -0.5, 1.5, 1.2),
             (32.5, 26, 32.0, 59, 0.0, 1.5, 1.3), (34.0, 26, 38.0, 57, 0.5, 1.5, 1.2),
             (35.5, 26, 44.0, 54, 1.0, 1.5, 1.1)],
    pool=58, ledge=57, pilgrims=(0, 56),
    mist=(32.0, 57.0, 12.0, 3.0),
    period=11.0, cycles=1, streak=0.28,
)


def compose(L, stops, n, keep):
    base = {}
    for y in range(N):
        c = stops_colour(stops, y)
        for x in range(N):
            base[(x, y)] = c
    rocks, area, top = cliff(L)
    base.update(rocks)
    for (x, sink, small) in L['pines']:
        # each pine stands on the crown below its trunk, its foot sunk `sink` rows into it
        rows = PINE_SMALL if small else PINE_SPRITE
        tx = x + (1 if small else 3)
        y = int(math.ceil(top[tx] - 0.5)) - len(rows) + 1 + sink
        base.update({p: c for p, c in pine(x, y, small).items() if 0 <= p[0] < N and 0 <= p[1] < N})
    # the pool at the foot
    for y in range(L['pool'], N):
        for x in range(N):
            if (x, y) in area:
                base[(x, y)] = POOL[0] if y > L['pool'] + 3 else POOL[1]
    S, water, lines, key = falls_map(L)
    for p in key:
        if p in area:
            base[p] = KEY
    for p in water:
        base[p] = STRAND if p in lines else WATER[0]
    for p in lines - set(water):
        base[p] = STRAND
    base.update(ledge(L))
    base.update(pilgrims(*L['pilgrims']))
    frames = []
    mx, my, rx, ry = L['mist']
    for k in range(n):
        f = dict(base)
        for p, (i, s) in water.items():
            if p in lines or not keep(*p):
                continue
            lv = streak_level(S, i, s, k, n, L)
            f[p] = WATER[lv]
        # the mist at the foot breathes: one slow swell a loop
        breath = 0.5 - 0.5 * math.cos(2 * math.pi * k / n)
        for y in range(int(my - ry - 2), min(N, int(my + ry + 3))):
            for x in range(int(mx - rx - 2), int(mx + rx + 3)):
                if not (0 <= x < N) or not keep(x, y):
                    continue
                d = ((x + 0.5 - mx) / rx) ** 2 + ((y + 0.5 - my) / ry) ** 2
                a = max(0.0, 1.0 - d) * (0.55 + 0.45 * breath)
                lv = int(round(a * 3 - 0.2))
                if lv > 0:
                    f[(x, y)] = mix(f[(x, y)], MIST, 0.3 * lv)
        frames.append({p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N})
    return frames


def paint(v):
    L = ART if v.art else FACE
    stops = sky_stops(v.art)
    wk.sky(v, stops)

    def keep(x, y):
        if v.art:
            return True
        return not near_calm(x, y)

    frames = compose(L, stops, v.n, keep)
    wk.press(v, frames, 'falls', role='bg')


def moment_view(version, box, frames, scale=8, name=None):
    """A part of a version (box: x0, y0, x1, y1 inclusive) over the listed frames at `scale`."""
    rel = 'scene.json' if version == 'face' else os.path.join('art', 'scene.json')
    with open(os.path.join(wk.DESIGNS, SLUG, rel)) as fh:
        fr = wk.render_frames(json.load(fh))
    x0, y0, x1, y1 = box
    w, h = (x1 - x0 + 1) * scale, (y1 - y0 + 1) * scale
    cols = min(len(frames), 4)
    rows = (len(frames) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * (w + 8) - 8, rows * (h + 16)), (36, 36, 36))
    draw = ImageDraw.Draw(sheet)
    for i, k in enumerate(frames):
        cx, cy = (i % cols) * (w + 8), (i // cols) * (h + 16)
        crop = Image.fromarray(fr[k][y0:y1 + 1, x0:x1 + 1].astype('uint8'))
        sheet.paste(crop.resize((w, h), Image.NEAREST), (cx, cy + 16))
        draw.text((cx + 2, cy + 2), f'{version} {k}', fill=(200, 200, 200))
    out = os.path.join(wk.DESIGNS, SLUG, name or f'moment-{version}.png')
    sheet.save(out)
    print('moment:', out)
    return out


if __name__ == '__main__':
    wk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    wk.review(SLUG, face_keys=(0, 4, 8, 12), art_keys=(0, 4, 8, 12))
    moment_view('art', (14, 0, 49, 63), range(0, 8), scale=6, name='flow-art.png')
    moment_view('face', (14, 26, 49, 63), range(0, 8), scale=6, name='flow-face.png')
