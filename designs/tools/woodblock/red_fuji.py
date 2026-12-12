"""red-fuji: Red Fuji, the second print of Artists I: The Floating World.

After Katsushika Hokusai, Fine Wind, Clear Morning (c. 1831), drawn by us from the print's
composition: never copied, traced or downsampled from a scan or a photograph.

The picture. The great mountain fills most of the frame, a broad cone whose long left slope
runs off the panel's left edge and whose right slope, a little steeper, runs off the right,
its flat summit a little right of centre. It glows rust red in the early light. Its summit
is a dark red-brown, with a few streaks of snow lying down from the rim (drawn pixel by
pixel, SUMMIT_ART); below it the upper flank is a deep red-brown cut by darker snow-melt
gullies, and a few faint lines run on down the face. Low on the face sits a warmer block of
red where the light is strongest, highest in the middle; below it the lower slopes darken
through two bands of red-brown into the deep green forest along the base, a treeline of
small conifers standing up into the slope and darker tree shapes inside it. Behind, the
Prussian-blue sky is deepest at the top and thins in bokashi, a colour a row, to a pale
blue at the horizon. Rows of small white mackerel clouds lie in slanting bands across the
blue, each puff two white pixels over three. Flat areas only: no grain, no dithering.

The loop, 20 frames at 200 ms (4 s), calm and seamless. The clouds drift right: every row
of puffs is a conveyor whose puffs step one pixel right every five frames, a whole period
(four pixels, one puff to the next) a loop, inside the row's fixed span, so frame 19 runs
into frame 0 with no jump. The rows step at staggered frames, a few at a time; a puff
forms at a row's upwind end as a one-row wisp and thins to a wisp and is gone at its
downwind end or behind the mountain. The light warms the face once a loop: the warm block
climbs the face (five rows on the art version, three and a half on the face), fullest at
frame 10, and settles back by frame 19, only the pixels along its edge changing at each
step. Nothing else moves.

The face. The clock sits on the series' calm Prussian band (woodblock_kit.SKY_TOP) over
x 12-52, y 4-24, which thins into the sky's bokashi below row 26. The print's peak stands
high in that space, so on the face the mountain is lowered and flattened (0.70 down, full
width): its summit's rim at row 27, its slopes still running off both edges, so the broad
cone and its red glow read at once; the summit's snow is drawn again shorter
(SUMMIT_FACE). The clouds keep below row 28, in two bands beside the cone, so nothing
moves near the clock; the clear deep blue above is the print's own upper sky.

The art version is the print's whole composition: the peak high at row 12, the sky's
bokashi from the top, and five bands of cloud across the whole sky.
"""
import json
import math
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import woodblock_kit as wk  # noqa: E402
from woodblock_kit import N, hexof, mix, near_calm  # noqa: E402

SLUG = 'red-fuji'
FRAMES = 20
SPEED = 200
META = {"title": "Red Fuji", "category": "creative",
        "description": "After Katsushika Hokusai, Fine Wind, Clear Morning (c. 1831). Rows of mackerel "
                       "cloud drift slowly across the blue over the red mountain, whose face glows a "
                       "little warmer and back. #ukiyoe #hokusai #pixelart"}

# ---- the print's colours

SKY_DEEP = '#0D2343'              # SKY_TOP's top: the bokashi's deepest blue
SKY_PALE = '#DCE6E2'              # the paper under the blue at the horizon
CLOUD = hexof('paper', 10)        # the clouds: the paper left bare

SUMMIT = '#3E1A14'                # the summit's dark red-brown
UPPER = '#6E2618'                 # the upper flank, deep red-brown
GULLY = '#4A1A12'                 # snow-melt gullies
RED = '#AA4128'                   # the face: rust red
RIDGE = mix(RED, UPPER, 0.3)      # the long faint lines down the face
RED2 = '#B64F2E'                  # the lower face, warmer in the early light
LOW1 = '#8E3822'                  # the lower slopes darkening toward the forest
LOW2 = '#58321F'
SNOW = hexof('paper', 10)
FOREST = hexof('pine', 3.4)
FOREST_DK = hexof('pine', 2.0)

LEGEND = {'d': SUMMIT, 'S': SNOW}


def grid(x0, y0, rows, legend=LEGEND):
    """A character grid at (x0, y0) as {(x, y): colour}; other characters are left out."""
    out = {}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in legend:
                out[(x0 + i, y0 + j)] = legend[ch]
    return out


# ---- where things are

def T(L, p):
    """A point of the art version's drawing moved into this version's place."""
    ox, oy, sx, sy = L['t']
    return (ox + sx * p[0], oy + sy * p[1])


def Tinv(L, x, y):
    """A version pixel's centre in the art version's coordinates."""
    ox, oy, sx, sy = L['t']
    return ((x + 0.5 - ox) / sx, (y + 0.5 - oy) / sy)


# The mountain in the art version's coordinates: its long left slope from the summit's left
# rim down off the panel's left edge, and its right slope, a little steeper, off the right.
LEFT = [(34.5, 13.2), ((29.0, 19.0), (16.0, 40.0), (-1.0, 50.5))]
RIGHT = [(40.5, 13.2), ((44.5, 18.5), (52.0, 33.0), (65.0, 41.0))]


def mountain_area(L):
    """The pixels of the mountain in a version, its summit's rim included."""
    left = wk.path(T(L, LEFT[0]), tuple(T(L, p) for p in LEFT[1]))
    right = wk.path(T(L, RIGHT[0]), tuple(T(L, p) for p in RIGHT[1]))
    outline = list(reversed(left)) + right + [(66, 66), (-2, 66)]
    return wk.polygon(outline) | set(grid(*L['summit']))


def forest_top(xa):
    """The forest's upper edge in art rows, at art column xa."""
    return 54.0 + 1.3 * math.sin(xa * 0.19 + 0.7) + 0.7 * math.sin(xa * 0.47 + 2.0) + 0.03 * (xa - 30)


def zone(xa, ya, rise):
    """Which block of the mountain an art-space point is printed from. `rise` (0 .. 1): how
    far the morning light has warmed the face. The warm block sits on the lower slopes'
    dark band, highest in the middle of the face, and rises up the face with the light."""
    if ya >= forest_top(xa):
        return 'forest'
    if ya < 16.8 + 0.8 * math.sin(xa * 1.3):
        return 'summit'
    if ya < 22.5 + 1.2 * math.sin(xa * 0.7 + 1.0):
        return 'upper'
    low = 47.5 + 0.06 * (xa - 34) + 1.0 * math.sin(xa * 0.37 + 2.2)
    if ya > low + 3.0:
        return 'low2'
    if ya > low:
        return 'low1'
    warm = 40.5 + 0.011 * (xa - 35) ** 2 + 0.8 * math.sin(xa * 0.45 + 0.4) - WARM_RISE * rise
    if ya > warm:
        return 'red2'
    return 'red'


WARM_RISE = 5.0        # art rows the warm block climbs the face at the light's fullest
ZONE = {'summit': SUMMIT, 'upper': UPPER, 'red': RED, 'red2': RED2,
        'low1': LOW1, 'low2': LOW2, 'forest': FOREST}


def mountain(L, k, n):
    """The mountain's blocks for frame k: the warm block climbs the face and settles back
    once a loop (the morning light warming), highest at the loop's middle."""
    out = {}
    rise = 0.5 * (1 - math.cos(2 * math.pi * k / n))
    for (x, y) in mountain_area(L):
        xa, ya = Tinv(L, x, y)
        out[(x, y)] = ZONE[zone(xa, ya, rise)]
    for seg in L['ridges']:
        for p in wk.line(*seg):
            if out.get(p) == RED:
                out[p] = RIDGE
    for seg in L['gullies']:
        for p in wk.line(*seg):
            if out.get(p) in (UPPER, RED, RIDGE):
                out[p] = GULLY
    out.update(grid(*L['summit']))
    out.update(forest(L, out))
    return out


def forest(L, area):
    """The forest along the base: a treeline of small conifers standing up into the slope
    (treeline: column, height, and 3 for a cone or 1 for a spike), and dark tree shapes
    inside it."""
    out = {}
    tops = {}
    for (x, y), c in area.items():
        if c == FOREST:
            tops[x] = min(y, tops.get(x, N))
    for (x, h, w) in L['treeline']:
        if x not in tops:
            continue
        top = tops[x]
        for j in range(h):              # j rows above the forest's edge, narrowing to the tip
            half = (h - 1 - j) if w > 1 else 0
            for dx in range(-half, half + 1):
                out[(x + dx, top - 1 - j)] = FOREST
    for (x, y) in L['trees']:
        for (dx, dy), c in TREE.items():
            p = (x + dx, y + dy)
            if area.get(p) == FOREST:
                out[p] = c
    return {p: c for p, c in out.items() if 0 <= p[0] < N and 0 <= p[1] < N}


# A tree inside the forest: a small dark crown.
TREE = {(0, 0): FOREST_DK, (-1, 1): FOREST_DK, (0, 1): FOREST_DK, (1, 1): FOREST_DK}


# ---- the mackerel clouds

PERIOD = 4
# A puff, row by row, by its place in the period: two white pixels over three, a small round
# fleck of the paper left bare.
PUFF = [{1: CLOUD, 2: CLOUD}, {0: CLOUD, 1: CLOUD, 2: CLOUD}]
WIDTH = 1 + max(u for row in PUFF for u in row)


def band(x, y, spans, step):
    """A band of mackerel cloud: rows three apart from row y, each (start, length) along
    from x, every row set `step` px right of the one above (negative: to the left), so the
    band slants."""
    return [(y + 3 * i, x + step * i + s0, x + step * i + s0 + ln - 1) for i, (s0, ln) in enumerate(spans)]


def clouds(L, k, n, sky, face):
    """Mackerel clouds: rows of small puffs (PUFF) in slanting bands. Each row is a conveyor:
    its puffs step right a pixel at a time, a whole period (PERIOD px) a loop, inside the
    row's fixed span, so the loop is seamless; a puff cut by the span's end shows only its
    lower row (a wisp), and one behind the mountain is hidden. On the face nothing is drawn
    beside the clock (paint_kit.near_calm)."""
    out = {}
    hold = n // PERIOD                                  # frames a puff rests before its next step
    for i, (y, x0, x1) in enumerate(r for b in L['clouds'] for r in b):
        lag = (i * (hold - 1)) % hold                   # rows step in turn, never all at once
        s = (k + lag) // hold + (2 * i) % PERIOD        # and sit staggered, brick-wise
        for x in range(x0, x1 + 1):
            u = (x - x0 - s) % PERIOD
            whole = x0 <= x - u and x - u + WIDTH - 1 <= x1   # one cut by the span's end is a wisp
            for j, row in enumerate(PUFF):
                c, p = row.get(u), (x, y + j)
                if j < len(PUFF) - 1 and not whole:
                    continue
                if c and p in sky and not (face and near_calm(*p)):
                    out[p] = c
    return out


# ---- the two versions

# The summit, pixel by pixel: 'd' its dark red-brown, 'S' snow lying in streaks down from the
# rim, '.' the block below as it is. Its top row is the rim, above the outline.
SUMMIT_ART = (31, 12, [
    "....ddddd....",   # 12
    "...dSdSdSdd..",   # 13
    "..dSddSddSdd.",   # 14
    "..SdddSdddSd.",   # 15
    ".dSddddddddd.",   # 16
])
SUMMIT_FACE = (31, 27, [
    "....ddddd....",   # 27
    "...dSdSdSdd..",   # 28
    "..dSddSddSdd.",   # 29
    "..Sdd.S...S..",   # 30
])

ART = dict(t=(0.0, 0.0, 1.0, 1.0),
           summit=SUMMIT_ART,
           gullies=[(34, 17, 31, 25), (37, 17, 37, 22), (40, 17, 43, 24), (32, 17, 28, 22), (42, 18, 46, 22)],
           ridges=[(31, 27, 26, 39), (38, 29, 39, 36), (43, 26, 48, 35)],
           treeline=[(2, 2, 3), (5, 1, 1), (8, 3, 3), (12, 2, 3), (15, 1, 1), (19, 3, 3), (23, 2, 3),
                     (26, 1, 1), (30, 2, 3), (34, 3, 3), (37, 1, 1), (41, 2, 3), (45, 3, 3), (48, 1, 1),
                     (52, 2, 3), (56, 3, 3), (59, 1, 1), (62, 2, 3)],
           trees=[(3, 57), (10, 58), (17, 56), (24, 58), (31, 57), (38, 59), (44, 57), (51, 58), (58, 57),
                  (6, 61), (14, 61), (21, 60), (28, 61), (35, 62), (41, 61), (48, 61), (55, 61), (61, 60)],
           clouds=[band(8, 9, [(0, 13), (0, 14), (0, 14)], -4),
                   band(12, 21, [(0, 14), (0, 16), (0, 17), (0, 15)], -4),
                   band(52, 4, [(0, 12), (0, 15)], -4),
                   band(51, 17, [(0, 13), (-2, 15), (0, 14)], -3),
                   band(6, 34, [(0, 9), (0, 10)], -4)])

FACE = dict(t=(0.0, 18.64, 1.0, 0.70),
            summit=SUMMIT_FACE,
            gullies=[(34, 31, 32, 35), (37, 31, 37, 34), (40, 31, 42, 35)],
            ridges=[(31, 36, 27, 44), (43, 35, 47, 42)],
            treeline=[(2, 2, 3), (5, 1, 1), (8, 2, 3), (12, 2, 3), (15, 1, 1), (19, 2, 3), (23, 2, 3),
                      (26, 1, 1), (30, 2, 3), (34, 2, 3), (37, 1, 1), (41, 2, 3), (45, 2, 3), (48, 1, 1),
                      (52, 2, 3), (56, 2, 3), (59, 1, 1), (62, 2, 3)],
            trees=[(4, 60), (12, 61), (19, 59), (27, 61), (34, 60), (41, 61), (49, 60), (56, 61), (62, 59)],
            clouds=[band(14, 30, [(0, 13), (0, 15), (0, 15), (0, 12)], -4),
                    band(52, 28, [(0, 12), (-2, 15), (0, 13)], -3)])


def sky_stops(art):
    """The face: the series' calm band thinning from row 26 into the pale horizon over 30
    rows; the art version: the print's bokashi, deepest blue at the top, all the way down."""
    if art:
        return wk.art_sky(SKY_PALE, band=SKY_DEEP, rows=58, top=1.0)
    return wk.face_sky(SKY_PALE, start=26, fade=30)


def paint(v):
    """Print the version: the sky as the backdrop; the mountain, its forest and the clouds
    composed frame by frame and pressed, the still pixels into the scene and the clouds' and
    the light's changing ones into one `print` layer (they never meet: clouds are only in
    the sky)."""
    L = ART if v.art else FACE
    stops = sky_stops(v.art)
    wk.sky(v, stops)
    n = v.n
    area = mountain_area(L)
    sky = {(x, y) for x in range(N) for y in range(N)} - area
    frames = []
    for k in range(n):
        f = {}
        f.update(clouds(L, k, n, sky, not v.art))
        f.update(mountain(L, k, n))
        frames.append(f)
    wk.press(v, frames, 'print', role='bg')


def drift_view(version, box, frames, scale=8, name=None):
    """A part of a version (box: x0, y0, x1, y1 inclusive) over the listed frames at `scale`,
    side by side, as drift-<version>.png: the clouds stepping, which the whole-panel zooms
    show too small to follow."""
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
    out = os.path.join(wk.DESIGNS, SLUG, name or f'drift-{version}.png')
    sheet.save(out)
    print('drift:', out)
    return out


if __name__ == '__main__':
    wk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    # the key moments: the light at rest (0), rising (5), at its fullest (10), settling (15)
    wk.review(SLUG, face_keys=(0, 5, 10, 15), art_keys=(0, 5, 10, 15))
    # one step of every cloud row: each rests five frames, so frames 0-5 show them all move
    drift_view('face', (0, 26, 31, 42), range(0, 6))
    drift_view('art', (0, 6, 31, 40), range(0, 6), scale=6)
