"""evening-snow: Evening Snow, the fifth print of Artists I: The Floating World.

After Utagawa Hiroshige, Night Snow at Kanbara (1833-34), drawn by us from the print's
composition: never copied, traced or downsampled from a scan or a photograph.

The picture. A quiet village at night under deep snow. Behind it a great snowy hill rises
steeply on the right toward the top corner, its snow a pale blue-grey cut by shadowed
folds, loose groups of small dark trees half buried in it, each with a cap of snow; farther back on the left, a low two-humped hill, its
snow lying thick on the crest and thinning in flat bands toward its dark foot. A dark grove
of snow-laden cedars stands behind the village. The village climbs the slope on the left:
three thatched houses step up to the left on stone terrace walls, with a fourth roof behind
them, each roof a heavy mound of snow over a dark eave, their walls sumi and slate with
posts and a lattice door; in one a paper window glows a dim warm straw, the picture's one
warm note. A trodden road runs along the bottom. Three small travellers are on it, bent
against the snow: one under a shallow dark umbrella dome with a cap of snow, tilted into
the wind; one in a keylined straw cape and wide-brimmed hat leaning on a long dark staff; one in a wide straw hat with a bundle on the back. The sky is night
grey-blue, nearly black at the top and thinning toward the hills (the print's bokashi).
Near-monochrome: greys, blue-greys and white, the straw a muted ochre. Flat areas only: no
grain, no dithering.

The loop, 18 frames at 170 ms (about 3 s), calm and seamless. Snow falls softly and
steadily and scattered: every flake is in a chain, a line of flakes spaced D rows apart,
each falling D/18 of a row a frame, so frame 17 runs into frame 0 with every flake where the
next one was. The chains stand an uneven 2 to 4.5 columns apart, each shifted by a fraction
of a pixel and at its own phase; near and far chains mix at random, and about one in four
drifts a little sideways with the wind (a slanted line of flakes). The generator takes the
first seed whose chains never light a pixel twice within five frames. A flake is a
one-pixel box at its sub-pixel place, printed over what is behind by how much of each
pixel it covers, in three levels, a half-covered pixel at the lowest: each pixel it
crosses brightens once and fades once. Near flakes are a pale grey-white, 12 rows apart,
two thirds of a row a frame; far ones a dimmer grey, 11 rows apart; neither is pure white.
The flakes pass behind the travellers. The
umbrella and the cape take a step, each pose held three frames. Nothing else moves.

The face. The clock sits on the night sky's calm dark band over x 12-52, y 4-24. The great
hill is lowered so it climbs only the right side column above row 26; the village and the
travellers sit lower. Snow falls in the side columns from the top and everywhere below row
28, fading in over a few rows there, so nothing moves near the clock.

The art version is the whole composition: the hill rising to the top-right corner, the
village higher on the slope, and snow falling over the whole sky.
"""
import json
import math
import os
import random
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import woodblock_kit as wk  # noqa: E402
from woodblock_kit import N, mix, near_calm, stops_colour, noise  # noqa: E402

SLUG = 'evening-snow'
FRAMES = 18
SPEED = 170
META = {"title": "Evening Snow", "category": "creative",
        "description": "After Utagawa Hiroshige, Night Snow at Kanbara (1833-34). Snow falls softly "
                       "and steadily on the sleeping village while three travellers bend into it on "
                       "the road. #ukiyoe #hiroshige #pixelart"}

# ---- the print's colours

# The night: near black at the top, a grey-blue toward the hills.
SKY = [(0, '#080B16'), (12, '#0D1222'), (25, '#141B32'), (36, '#202A44'), (48, '#323C56'), (63, '#3E4862')]

SNOW = '#D8DCE3'                  # snow: the paper, greyed by the night
SNOW_SH = '#B2BAC8'               # snow in shadow
SNOW_DK = '#8590A6'               # deep folds
SNOW_KEY = '#4C556C'              # a keyline round snow against the sky
FAR = '#283149'                   # the far hill
FAR_SNOW = '#7C879C'              # snow lying on it
CEDAR = '#151A26'                 # cedars, sumi with blue in it
CEDAR_SNOW = '#A4ADBE'
CLUMP = '#3A4356'                 # trees buried in the hill's snow
CLUMP_DK = '#262C3C'
EAVE = '#2E2A26'                  # thatch under the snow
WALL = '#22262F'
POST = '#3A404D'
DOOR = '#4A5162'
WINDOW = '#8A7148'                # a paper window, dimly lit: the one warm note
STONE = '#4A5266'                 # a terrace's stone edge
GROUND = '#C8CED8'
ROAD = '#A8B0BF'
ROAD_DK = '#949DAE'

# the travellers
UMB = '#3E465C'                   # an oiled-paper umbrella, dark slate
UMB_DK = '#22283A'                # its rim in shadow
ROBE = '#33405E'                  # indigo
ROBE_DK = '#232C44'
STRAW = '#8C7C5A'                 # straw hat and cape: muted ochre
STRAW_DK = '#62573F'
CAPE_KEY = '#3E3628'              # the cape's keyline: a dark tone of the straw
STAFF = '#2A251E'
HAT = '#A8976C'                   # a straw hat, paler than the cape
LEG = '#14161E'

FLAKE_NEAR = '#CDD2DB'
FLAKE_FAR = '#949CAE'


def sky_stops(art):
    if art:
        return SKY
    return wk.face_sky(SKY, start=26, fade=6, band=SKY[:3])


# ---- shapes

def fill(pts):
    return wk.polygon(pts)


def hill(L):
    """The great snowy hill: its snow, the shadowed folds running down its face, the keyline
    against the sky and a few cedars on it."""
    area = fill(L['hill'] + [(70.0, 70.0), (L['hill'][0][0], 70.0)])
    out = {p: SNOW for p in area}
    for fold in L['folds']:
        pts = wk.path(*fold)
        d = wk.dist_to(pts)
        for p in area:
            dd = d(*p)
            if dd < 0.9:
                out[p] = SNOW_DK
            elif dd < 1.9 and p[0] < max(q[0] for q in pts):
                out[p] = SNOW_SH
    # the side away from the light: a shadow band just under the skyline on the left
    for p in wk.edge(area, sides=('top', 'left')):
        out[p] = SNOW_KEY
    return out, area


def far_hill(L):
    """The far hill on the left: dark, its top softened by lying snow."""
    area = fill(L['far'] + [(L['far'][-1][0], 70.0), (L['far'][0][0], 70.0)])
    out = {}
    top = {}
    for (x, y) in area:
        top[x] = min(top.get(x, 99), y)
    for (x, y) in area:
        d = y - top[x]
        # the snow lies thick on the crest and thins down the slope in three flat bands,
        # longer down the gullies
        rib = max(0.0, math.sin(x * 0.95 + 1.3)) ** 8      # dark ribs where the snow slid off
        t = d / 14.0 + 0.5 * rib * (d > 2)
        if d < 1:
            out[(x, y)] = SNOW_SH
        elif t < 0.45:
            out[(x, y)] = FAR_SNOW
        elif t < 0.8:
            out[(x, y)] = mix(FAR_SNOW, FAR, 0.5)
        else:
            out[(x, y)] = FAR
    return out


def cedar(x, by, h, w):
    """A snow-laden cedar: a dark cone `h` rows tall, `w` wide at its foot, in tiers of three
    rows, each tier flaring at its foot; snow lies on each tier's upper face, more on the
    side toward the light (the left)."""
    out = {}
    for j in range(h):
        y = by - j
        tier = j % 3
        half = (w / 2) * (1 - j / (h + 1)) + (0.5 if tier == 0 else -0.3 if tier == 2 else 0.0)
        hw = max(0, int(round(half)))
        for i in range(-hw, hw + 1):
            out[(x + i, y)] = CEDAR
        if tier == 1 and hw >= 1:
            for i in range(-hw, 1):
                out[(x + i, y)] = CEDAR_SNOW
    out[(x, by - h)] = CEDAR
    out[(x, by - h - 1)] = CEDAR_SNOW
    return out


def grove(trees):
    """A dark grove of cedars standing behind the village: (x, foot row, height, width),
    drawn back to front so the near ones cover the far."""
    out = {}
    for t in trees:
        out.update(cedar(*t))
    return out


def clump(x, y, w):
    """A loose group of `w` small trees half buried in the hill's snow: each a dark top one
    or two pixels wide under a cap of snow, its foot lost in the drift; spread unevenly."""
    out = {}
    for i in range(w):
        tx = x + int(round(i * 2.4 + 1.2 * (noise(x, y + i, 61) - 0.5)))
        ty = y + int(round(2.0 * (noise(x + i, y, 63) - 0.5)))
        wide = noise(tx, ty, 67) > 0.45
        out[(tx, ty - 1)] = SNOW
        out[(tx, ty)] = CLUMP
        out[(tx, ty + 1)] = CLUMP_DK
        if wide:
            out[(tx + 1, ty + 1)] = CLUMP
            out[(tx + 1, ty)] = SNOW_SH
    return out


def house(x0, base, w, roof_h, wall_h, door=None, window=None):
    """A thatched house under deep snow, x0..x0+w-1 wide, its wall's foot at row `base`: a
    heavy rounded mound of snow (`roof_h` rows, overhanging a pixel each side, its right
    end and underside in shadow, a lip hanging over the eave), a dark eave of thatch, and a
    dark wall with posts, a lattice door and maybe a dimly lit paper window."""
    out = {}
    wall_top = base - wall_h + 1
    eave = wall_top - 1
    for y in range(wall_top, base + 1):
        for x in range(x0, x0 + w):
            out[(x, y)] = WALL
    for x in (x0, x0 + w - 1) + tuple(range(x0 + 5, x0 + w - 2, 5)):
        for y in range(wall_top, base + 1):
            out[(x, y)] = POST
    if door is not None:
        for y in range(wall_top + 1, base + 1):
            for x in range(x0 + door, x0 + door + 3):
                out[(x, y)] = DOOR if (x - x0 - door) != 1 and y != wall_top + 2 else POST
    if window is not None:
        for y in range(wall_top + 1, min(base, wall_top + 3)):
            for x in range(x0 + window, x0 + window + 3):
                out[(x, y)] = WINDOW
        out[(x0 + window + 1, wall_top + 1)] = mix(WINDOW, WALL, 0.35)
    for x in range(x0 - 1, x0 + w + 1):
        out[(x, eave)] = EAVE
    W = w + 2
    top_inset = max(2, int(round(W * 0.22)))
    for j in range(roof_h):                 # j = 0 is the bottom row of the roof
        y = eave - 1 - j
        u = j / max(1, roof_h - 1)
        inset = int(round(top_inset * u ** 2.2))
        xa, xb = x0 - 1 + inset, x0 + w - inset
        for x in range(xa, xb + 1):
            c = SNOW
            if x >= xb - (1 if j < roof_h - 1 else 0):
                c = SNOW_SH                  # the end away from the light
            if j == 0 and noise(x, y, 29) > 0.45:
                c = SNOW_SH                  # the lip over the eave, uneven
            out[(x, y)] = c
    # snow hanging over the eave in a couple of places
    for x in range(x0, x0 + w):
        if noise(x, eave, 31) > 0.78:
            out[(x, eave)] = SNOW_SH
    return out


def wall_under(x0, base, w):
    """The stone terrace wall a house stands on: two rows of grey stone under its front,
    snow along its top."""
    out = {}
    for x in range(x0 - 2, x0 + w + 2):
        out[(x, base + 1)] = STONE if noise(x, base, 37) > 0.3 else mix(STONE, GROUND, 0.4)
        out[(x, base + 2)] = mix(STONE, '#000000', 0.25)
    return out


def ground(L):
    """The snow on the ground: a field below the line `ground` (x, row) points, the trodden
    road along the bottom with its darker ruts, and soft shadowed drifts."""
    out = {}
    gy = {}
    pts = L['ground']
    for x in range(N):
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            if xa <= x <= xb:
                gy[x] = int(round(ya + (yb - ya) * (x - xa) / max(1, xb - xa)))
                break
    for x, top in gy.items():
        for y in range(top, N):
            out[(x, y)] = GROUND
        out[(x, top)] = SNOW
    road = L['road']                         # (row at x 0, row at x 63, depth)
    for x in range(N):
        r0 = int(round(road[0] + (road[1] - road[0]) * x / (N - 1)))
        for y in range(r0, min(N, r0 + road[2])):
            out[(x, y)] = ROAD
        out[(x, r0)] = SNOW_SH
        if noise(x, 3, 41) > 0.55:
            out[(x, r0 + road[2] // 2)] = ROAD_DK
    for (x, y, w) in L['drifts']:
        for i in range(w):
            out[(x + i, y)] = SNOW_SH
    return out


# ---- the travellers, two poses each (a step)

TRAVELLERS = {
    # under a dark umbrella with snow on it, walking left
    'umbrella': (["...uvvu..",
                  "..uvvvvu.",
                  ".uuuuuuuU",
                  "Uuuuuuuu.",
                  ".U..h....",
                  "...frr...",
                  "..rrrR...",
                  "..rrrRR..",
                  "..l...l.."],
                 ["...uvvu..",
                  "..uvvvvu.",
                  ".uuuuuuuU",
                  "Uuuuuuuu.",
                  ".U..h....",
                  "...frr...",
                  "..rrrR...",
                  "..rrrRR..",
                  "....ll..."]),
    # in a straw cape under a wide straw hat, bent forward, leaning on a long staff ahead
    'cape': ([".swww.....",
              ".skkkk....",
              "skkkkkkk..",
              "s.dcccd...",
              "s.dccccd..",
              "s.dcCcCcd.",
              "s..dcCcCcd",
              "s...ddddd.",
              "s...l...l.",
              "s..l....l."],
             [".swww.....",
              ".skkkk....",
              "skkkkkkk..",
              "s.dcccd...",
              "s.dccccd..",
              "s.dcCcCcd.",
              "s..dcCcCcd",
              "s...ddddd.",
              "s....ll...",
              "s....l.l.."]),
    # in a wide straw hat with a bundle on the back, walking right
    'hat': (["..www...",
             "kkkkkkk.",
             "..ff....",
             ".brrr...",
             "bbrrR...",
             "bbrrR...",
             "..rrRR..",
             "..l..l.."],
            ["..www...",
             "kkkkkkk.",
             "..ff....",
             ".brrr...",
             "bbrrR...",
             "bbrrR...",
             "..rrRR..",
             "...ll..."]),
}
LEGEND = {'w': SNOW, 'v': SNOW_SH, 'u': UMB, 'U': UMB_DK, 'h': LEG, 'r': ROBE, 'R': ROBE_DK, 'l': LEG, 'k': HAT,
          'K': STRAW_DK, 'c': STRAW, 'C': STRAW_DK, 'd': CAPE_KEY, 's': STAFF, 'f': '#7E6A58', 'b': '#5C5A62'}


def traveller(kind, x0, y0, pose):
    out = {}
    for j, row in enumerate(TRAVELLERS[kind][pose]):
        for i, ch in enumerate(row):
            if ch in LEGEND:
                out[(x0 + i, y0 + j)] = LEGEND[ch]
    return out


def traveller_box(kind, x0, y0):
    rows = TRAVELLERS[kind][0]
    return {(x0 + i, y0 + j) for j in range(len(rows)) for i in range(len(rows[0]))}


# ---- the snow

def cover(c, o, size=1.0):
    return max(0.0, min(c + size / 2, o + 1) - max(c - size / 2, o))


def snow_frames(chains, n, keep):
    """Chains of flakes: (x at row 0, phase in rows, D rows apart, slope, colour). Flake j of
    a chain is at row s = phase + j*D + k*D/n of frame k and column x + slope*s, so a chain
    that drifts is a slanted line of flakes; at frame n every flake is where the next one
    was. Each covers a one-pixel box at its sub-pixel place; a pixel's weight is the share it
    covers times keep(x, y) (0..1, a soft mask), in three levels, a half-covered pixel at the
    lowest. Returns n frames of {(x, y): (weight, colour)} and each pixel's frames lit per
    chain, for the spacing check."""
    out = [dict() for _ in range(n)]
    lit = {}
    for idx, (x0, ph, D, slope, colour) in enumerate(chains):
        for k in range(n):
            for j in range(-2, int(N / D) + 3):
                s = ph + j * D + k * D / n
                cx, cy = x0 + slope * s + 0.5, s + 0.5
                for ox in (math.floor(cx - 0.5), math.floor(cx - 0.5) + 1):
                    for oy in (math.floor(cy - 0.5), math.floor(cy - 0.5) + 1):
                        if not (0 <= ox < N and 0 <= oy < N):
                            continue
                        w = cover(cx, ox) * cover(cy, oy) * keep(ox, oy)
                        lv = max(0, round(w * 3 - 0.25)) / 3
                        if lv <= 0:
                            continue
                        lit.setdefault((ox, oy), {}).setdefault(idx, set()).add(k)
                        if lv > out[k].get((ox, oy), (0, None))[0]:
                            out[k][(ox, oy)] = (lv, colour)
    return out, lit


def spacing_problems(lit, n, gap=5):
    """Pixels two chains cross within `gap` frames of each other, round the loop."""
    bad = []
    for p, by in lit.items():
        sets = list(by.values())
        for i in range(len(sets)):
            for j in range(i + 1, len(sets)):
                d = min(min((a - b) % n, (b - a) % n) for a in sets[i] for b in sets[j])
                if d < gap:
                    bad.append((p, d))
    return bad


def chains_for(seed, near_share=0.55):
    """Scattered chains: columns an uneven 2-4.5 pixels apart, each jittered by a fraction of
    a pixel, with its own phase; near (12 rows apart, two thirds of a row a frame, pale) or
    far (11 rows apart, a little slower, dimmer), mixed at random; about one in four drifts a
    little sideways with the wind."""
    rng = random.Random(seed)
    out = []
    x = rng.uniform(0.0, 2.0)
    while x < N - 0.5:
        near = rng.random() < near_share
        D = 12 if near else 11
        slope = rng.choice((0.0, 0.0, 0.0, 0.09, 0.14))
        out.append((x - slope * 20, rng.uniform(0, D), D, slope, FLAKE_NEAR if near else FLAKE_FAR))
        x += rng.uniform(2.0, 4.5)
    return out


def scattered_snow(n, keep, seed=1):
    """The first seed from `seed` whose chains pass the five-frame spacing rule."""
    for sd in range(seed, seed + 400):
        frames, lit = snow_frames(chains_for(sd), n, keep)
        if not spacing_problems(lit, n):
            return frames, lit, sd
    raise ValueError('no seed gives snow that keeps five frames apart')


# ---- the two versions

ART = dict(
    hill=wk.path((12.0, 64.0), ((20.0, 56.0), (28.0, 46.0), (36.0, 38.0)),
                 ((44.0, 30.0), (50.0, 18.0), (57.0, 9.0)), ((60.0, 5.0), (62.0, 2.0), (66.0, -2.0))),
    folds=[((55.0, 17.0), ((52.0, 24.0), (48.0, 31.0), (41.0, 40.0))),
           ((61.0, 14.0), ((59.0, 26.0), (55.0, 36.0), (47.0, 48.0)))],
    clumps=[(46, 29, 3), (53, 21, 2), (55, 35, 3), (59, 26, 2), (41, 39, 2), (51, 45, 3)],
    far=wk.path((-2.0, 27.0), ((3.0, 24.0), (8.0, 21.0), (12.0, 22.0)), ((15.0, 23.0), (17.0, 26.0), (21.0, 25.0)),
                ((25.0, 24.0), (30.0, 26.0), (34.0, 30.0)), ((38.0, 33.0), (41.0, 35.0), (46.0, 38.0))),
    ground=[(0, 44), (14, 46), (28, 51), (44, 55), (63, 56)],
    road=(61, 57, 4),
    drifts=[(3, 50, 6), (20, 55, 5), (50, 59, 4)],
    back=[(20, 37, 10, 4, 2, None, None)],
    houses=[(1, 39, 14, 5, 4, None, 8), (17, 46, 14, 5, 4, 7, None), (33, 52, 11, 4, 4, None, None)],
    grove=[(3, 35, 6, 5), (7, 34, 8, 6), (12, 35, 7, 5), (17, 37, 10, 7), (22, 42, 8, 6), (27, 43, 9, 6),
           (31, 46, 8, 5), (36, 48, 6, 5)],
    cedars=[(15, 45, 8, 5)],
    travellers=[('hat', 7, 53, 0), ('umbrella', 23, 53, 0), ('cape', 47, 49, 3)],
    snow_seed=1,
)

FACE = dict(
    hill=wk.path((20.0, 64.0), ((28.0, 56.0), (36.0, 48.0), (43.0, 42.0)),
                 ((49.0, 36.0), (52.0, 31.0), (55.0, 24.0)), ((58.0, 15.0), (61.0, 8.0), (66.0, 4.0))),
    folds=[((57.0, 22.0), ((55.0, 30.0), (51.0, 38.0), (45.0, 46.0)))],
    clumps=[(49, 38, 3), (57, 30, 2), (44, 45, 2), (57, 45, 3)],
    far=wk.path((-2.0, 32.0), ((3.0, 30.0), (8.0, 28.0), (12.0, 28.5)), ((15.0, 29.0), (17.0, 31.0), (21.0, 30.5)),
                ((25.0, 30.0), (30.0, 32.0), (34.0, 35.0)), ((38.0, 37.0), (41.0, 39.0), (46.0, 42.0))),
    ground=[(0, 47), (14, 49), (28, 53), (44, 56), (63, 57)],
    road=(61, 58, 4),
    drifts=[(3, 52, 5), (52, 60, 4)],
    back=[(20, 42, 10, 3, 2, None, None)],
    houses=[(1, 43, 14, 4, 3, None, 8), (17, 49, 14, 4, 3, 7, None), (33, 54, 11, 3, 3, None, None)],
    grove=[(4, 40, 5, 5), (8, 39, 6, 6), (13, 40, 5, 5), (18, 42, 7, 6), (23, 46, 6, 6), (28, 47, 7, 6),
           (33, 50, 5, 5)],
    cedars=[],
    travellers=[('hat', 7, 55, 0), ('umbrella', 23, 54, 0), ('cape', 47, 53, 3)],
    snow_seed=1,
)


def compose_still(L, stops):
    f = {}
    for y in range(N):
        c = stops_colour(stops, y)
        for x in range(N):
            f[(x, y)] = c
    f.update(far_hill(L))
    h, area = hill(L)
    f.update(h)
    for c in L['clumps']:
        f.update({p: col for p, col in clump(*c).items() if p in area})
    f.update(grove(L['grove']))
    for hs in L['back']:
        f.update(house(*hs))
    f.update(ground(L))
    for hs in L['houses']:
        f.update(wall_under(hs[0], hs[1], hs[2]))
    for c in L['cedars']:
        f.update(cedar(*c))
    for hs in L['houses']:
        f.update(house(*hs))
    return {p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N}


def traveller_frames(L, n):
    """The travellers: the umbrella and the cape step between their two poses, each held
    three frames, from their own offsets; the one in the straw hat stands, looking back."""
    out = [dict() for _ in range(n)]
    for (kind, x0, y0, off) in L['travellers']:
        for k in range(n):
            pose = ((k + off) // 3) % 2 if kind != 'hat' else 0
            out[k].update(traveller(kind, x0, y0, pose))
    return out


def paint(v):
    L = ART if v.art else FACE
    stops = sky_stops(v.art)
    wk.sky(v, stops)
    n = v.n
    still = compose_still(L, stops)
    boxes = set().union(*(traveller_box(t[0], t[1], t[2]) for t in L['travellers']))

    def keep(x, y):
        if (x, y) in boxes:
            return 0.0
        if v.art:
            return 1.0
        if near_calm(x, y):
            return 0.0
        if 10 <= x <= 54:
            return min(1.0, (y - 27) / 4.0)
        return 1.0

    sf, lit, sd = scattered_snow(n, keep, L['snow_seed'])
    print(f"{'art' if v.art else 'face'} snow seed {sd}")
    bad = spacing_problems(lit, n)
    if bad:
        raise ValueError(f"{'art' if v.art else 'face'}: snow crosses a pixel too close together: {bad[:6]}")
    tf = traveller_frames(L, n)
    frames = []
    for k in range(n):
        f = dict(still)
        f.update(tf[k])
        for p, (w, c) in sf[k].items():
            f[p] = mix(f[p], c, w)
        frames.append(f)
    wk.press(v, frames, 'snow', role='anim')


def moment_view(version, box, frames, scale=8, name=None):
    """A part of a version (box: x0, y0, x1, y1 inclusive) over the listed frames at `scale`."""
    rel = 'scene.json' if version == 'face' else os.path.join('art', 'scene.json')
    with open(os.path.join(wk.DESIGNS, SLUG, rel)) as fh:
        fr = wk.render_frames(json.load(fh))
    x0, y0, x1, y1 = box
    w, h = (x1 - x0 + 1) * scale, (y1 - y0 + 1) * scale
    sheet = Image.new('RGB', (len(frames) * (w + 8) - 8, h + 16), (36, 36, 36))
    draw = ImageDraw.Draw(sheet)
    for i, k in enumerate(frames):
        crop = Image.fromarray(fr[k][y0:y1 + 1, x0:x1 + 1].astype('uint8'))
        sheet.paste(crop.resize((w, h), Image.NEAREST), (i * (w + 8), 16))
        draw.text((i * (w + 8) + 2, 2), f'{version} {k}', fill=(200, 200, 200))
    out = os.path.join(wk.DESIGNS, SLUG, name or f'snow-{version}.png')
    sheet.save(out)
    print('moment:', out)
    return out


if __name__ == '__main__':
    wk.text_contrast({'SKY_TOP': wk.SKY_TOP, 'evening snow': SKY[:3]})
    wk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED,
             background={"gradient": [SKY[0][1], SKY[2][1]]})
    wk.review(SLUG, face_keys=(0, 6, 12), art_keys=(0, 6, 12))
    moment_view('face', (0, 44, 63, 63), range(0, 7), scale=6, name='travellers-face.png')
    moment_view('art', (0, 0, 63, 63), range(0, 6), scale=6)
