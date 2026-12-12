"""plum-garden: Plum Garden, the third print of Artists I: The Floating World.

After Utagawa Hiroshige, Plum Park in Kameido (1857), drawn by us from the print's
composition: never copied, traced or downsampled from a scan or a photograph.

The picture. A dark, gnarled plum tree stands at the very front of the picture, close and
large: its trunk rises from the bottom edge and leans across the frame, and its branches
zigzag out to the edges, thick and knotted, with thin straight young shoots standing up
from them. The bark is a sumi plum-brown, lit along its upper edges by a paler grey-brown
block (a second streak of it inside the thick parts), a few dark knots and spots of
grey-green lichen. White and pale-pink blossoms sit along the branches, the near ones
large (a ring of petals round a red heart), with deep-pink buds between them. Behind it, small and far, is the garden: a grove
of plum trees, each a little dark trunk under a cloud of white and pink blossom, standing
on a pale green field that deepens to green at the bottom (the print's ground bokashi); a
low wooden fence runs across the field with a few tiny visitors at it. The sky is the
print's: a red bokashi at the horizon behind the grove, thinning up through cream to a
deep Prussian-blue band at the top. Flat areas only: no grain, no dithering.

The loop, 20 frames at 200 ms (4 s), calm and seamless. Petals fall: each one hangs still
by a blossom while it fades in, falls slowly on a straight slant (half a pixel a frame),
and hangs again while it fades out. A petal is pale pink (or a whiter pink), a small box
about two pixels wide at its sub-pixel place: its most-covered pixel is the petal's own
colour and a half-covered one its pink edge laid over what is behind, so it keeps its hue
on the blue, the red and the field and never fades through grey. Each pixel it crosses
brightens once and fades once, and no two petals cross the same pixel within five frames
of each other (the generator checks this and refuses a loop that breaks it). Nothing else
moves.

The face. The clock sits on the series' calm Prussian band (woodblock_kit.SKY_TOP) over
x 12-52, y 4-24, which thins into the cream and red of the print's sky below row 26. The
print's tree rises through that space, so on the face the trunk climbs the left side
column instead (x 0-10) and its great branch, two or three pixels thick and tapering,
sweeps right below the clock to the right edge: it dips, rises to row 28 and dips again,
with the cream and red sky showing above and below it and blossoming twigs off it. A
second, thinner branch runs lower, in front of the grove, and a shoot rises up the right
side column. The grove, the fence and the visitors stand behind on the field. The petals
fall below row 28 and in the side columns, so nothing moves near the clock.

The art version is the print's whole composition: the trunk rising from the bottom left of
centre and leaning up to the right, out of the top of the panel, one great branch reaching
left across the sky, and the grove under the red horizon.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import woodblock_kit as wk  # noqa: E402
from woodblock_kit import N, mix, near_calm, stops_colour, noise  # noqa: E402

SLUG = 'plum-garden'
FRAMES = 20
SPEED = 200
META = {"title": "Plum Garden", "category": "creative",
        "description": "After Utagawa Hiroshige, Plum Park in Kameido (1857). Petals fall slowly from "
                       "the dark plum branch in front of the blossoming grove under a red sky. "
                       "#ukiyoe #hiroshige #pixelart"}

# ---- the print's colours

BARK = '#2A1F21'                  # the trunk: sumi with a plum-brown in it
BARK_LT = '#5B4B45'               # the paler grey-brown block along its upper edges
BARK_ST = '#3E302F'               # streaks along the grain
BARK_DK = '#170F10'               # knots and hollows
LICHEN = '#66705A'                # grey-green lichen spots
WHITE = '#FBF6EE'                 # blossom: the paper left bare
PINK = '#F3C4CA'                  # pale-pink blossom
HEART = '#C9343C'                 # a blossom's red heart
BUD = '#D7506C'                   # deep-pink buds
PETAL = '#F6D3DA'                 # a falling petal: pale pink
PETAL_PINK = '#FFF1F2'            # a whiter one
PETAL_EDGE = '#F4A0BC'            # a petal's half-covered pixel, laid over what is behind

FIELD_TOP = '#CDD5AC'             # the pale green field at the horizon
FIELD_LOW = '#7C9868'             # deepening to green at the bottom
FENCE = '#6C5644'
FENCE_LT = '#A48C6C'
SKIN = '#E8C8A8'
HAIR = '#1E1A1C'
ROBES = ['#33405E', '#CC6630', '#5A6884', '#AE8A32', '#841F14']

SKY_DEEP = '#0D2343'


def sky_stops(art):
    """The sky: on the face the series' calm band to row 25 thinning into cream, then the
    red bokashi down to the horizon; on the art version the Prussian band at the top, the
    cream, and the red at the horizon."""
    if art:
        base = [(0, '#F3E9D3'), (18, '#F3E9D3'), (23, '#F2DFC8'), (29, '#ECB89C'),
                (36, '#DC7A5C'), (43, '#C4442F'), (63, '#C4442F')]
        return wk.art_sky(base, band=SKY_DEEP, rows=20, top=1.0)
    base = [(0, '#F3E9D3'), (29, '#F3E9D3'), (33, '#EFCFB6'), (39, '#E08A6C'),
            (47, '#C4442F'), (63, '#C4442F')]
    return wk.face_sky(base, start=26, fade=5)


# ---- the tree: thick strokes of varying width, gnarled

def stroke(pts, r0, r1, seed, gnarl=0.45):
    """A branch as dense centreline samples and their radii: from r0 at its start to r1 at its
    end, swelling and pinching a little along the way (knots)."""
    P = np.array(pts, float)
    seg = np.sqrt(((P[1:] - P[:-1]) ** 2).sum(axis=1))
    s = np.concatenate([[0.0], np.cumsum(seg)])
    t = s / max(1e-9, s[-1])
    knots = np.array([wk.smoothstep(1 - abs(((u * s[-1] / 4.0) % 1.0) * 2 - 1)) for u in t])
    wob = np.array([noise(int(u * s[-1] / 3.0), 7, seed) - 0.5 for u in t])
    R = r0 + (r1 - r0) * t + gnarl * (knots - 0.5) * (0.4 + 0.6 * (1 - t)) + 0.35 * wob
    return P, np.maximum(R, 0.45)


def tree_area(strokes):
    """The pixels inside any stroke (a union of discs along each centreline)."""
    ys, xs = np.mgrid[0:N, 0:N]
    q = np.stack([xs.ravel() + 0.5, ys.ravel() + 0.5], axis=1)
    inside = np.zeros(len(q), bool)
    for P, R in strokes:
        d = np.sqrt(((q[:, None, :] - P[None, :, :]) ** 2).sum(axis=2)) - R[None, :]
        inside |= d.min(axis=1) < 0
    return {(int(x), int(y)) for (x, y), i in zip(q - 0.5, inside) if i}


def bark(area, seed, spots=()):
    """The tree's blocks: the sumi body, the paler grey-brown on the edges that face up and
    left, a second streak of it inside the thick parts where the grain runs, and a few
    patches of grey-green lichen and dark knots at the places given ((x, y, 'l' or 'k'))."""
    out = {}
    for (x, y) in area:
        up = y > 0 and (x, y - 1) not in area            # the panel's edge is not the tree's
        left = x > 0 and (x - 1, y) not in area
        c = BARK
        if up or (left and (x, y + 1) in area and noise(x, y, seed) > 0.35):
            c = BARK_LT
        elif ((x, y - 2) not in area or (x - 2, y) not in area) and (x, y - 3) in area \
                and noise(x // 2, y // 3, seed + 1) > 0.55:
            c = BARK_ST
        out[(x, y)] = c
    for (x, y, kind) in spots:
        cells = [(x, y), (x + 1, y)] if kind == 'l' else [(x, y), (x, y + 1)]
        for p in cells:
            if p in out and out[p] != BARK_LT:
                out[p] = LICHEN if kind == 'l' else BARK_DK
    return out


def shoots(lines):
    """Thin straight young shoots: one-pixel lines in the bark's colour, a white blossom and
    a bud strung along each (every third pixel from the tip)."""
    out = {}
    for seg in lines:
        px = wk.line(*seg)
        for p in px:
            out[p] = BARK
        out[px[-1]] = PINK
        for i, p in enumerate(reversed(px[:-1])):
            if i % 3 == 1:
                out[(p[0] + (1 if i % 2 else -1), p[1])] = WHITE if i % 2 else PINK
    return out


# The blossoms, by size: 'W' petal, 'h' heart, 'b' bud, '.' nothing; P in a sprite is
# replaced by the blossom's own petal colour (white or pink).
BLOSSOMS = {
    'big': [".PP.", "PPhP", "PPPP", ".PP."],
    'mid': [".P.", "PhP", ".P."],
    'small': ["PP", "Ph"],
    'dot': ["P"],
    'bud': ["b"],
}


def blossoms(places):
    """Blossoms placed as (kind, x, y, 'w' or 'p'): {(x, y): colour}."""
    out = {}
    for kind, x, y, tone in places:
        petal = WHITE if tone == 'w' else PINK
        for j, row in enumerate(BLOSSOMS[kind]):
            for i, ch in enumerate(row):
                c = {'P': petal, 'h': HEART, 'b': BUD}.get(ch)
                if c:
                    out[(x + i, y + j)] = c
    return out


# ---- the garden behind

def grove_tree(cx, by, rx, ry, trunk, seed, far=0.0, sky=None):
    """A small plum tree of the grove: a crooked dark trunk `trunk` rows tall from its base at
    (cx, by), under a cloud of blossom (an ellipse rx by ry, its edge broken), white and pink
    its trunk forking under it. far (0..1) pales it into the sky."""
    out = {}
    dark = BARK if not far else mix(BARK, '#8C6A6A', far)
    x = cx
    for j in range(trunk + 1):
        out[(x, by - j)] = dark
        if j == trunk // 2 and noise(cx, by, seed) > 0.5:
            x += 1 if noise(cx, by, seed + 1) > 0.5 else -1
    top = by - trunk
    cy = top - ry + 1
    for yy in range(int(cy - ry - 1), int(cy + ry + 2)):
        for xx in range(int(cx - rx - 1), int(cx + rx + 2)):
            d = ((xx - cx) / (rx + 0.5)) ** 2 + ((yy - cy) / (ry + 0.5)) ** 2
            if d > 1.0 - 0.45 * (noise(xx, yy, seed + 2) - 0.3):
                continue
            n = noise(xx, yy, seed + 3)
            low = yy > cy + 0.3 * ry
            c = (PINK if n < 0.7 else WHITE) if low else (WHITE if n < 0.72 else PINK)
            if far:
                c = mix(c, '#F6E6E0', far)
            out[(xx, yy)] = c
    # the trunk forks into two boughs just under the crown
    for dx in (-1, 1):
        for dy in (1, 0):
            p = (x + dx, top + dy)
            if p not in out:
                out[p] = dark
                break
    return out


def fence(x0, x1, y):
    """A low wooden fence: a rail at row y with a paler top, posts every third column."""
    out = {}
    for x in range(x0, x1 + 1):
        out[(x, y)] = FENCE
        if (x - x0) % 3 == 0:
            out[(x, y - 1)] = FENCE_LT
            out[(x, y + 1)] = FENCE
    return out


def visitors(places):
    """Tiny visitors at the fence: (x, y of the head, robe colour index, hat): a head of dark
    hair (or a sedge hat two pixels wide) over a robe two rows tall."""
    out = {}
    for (x, y, robe, hat) in places:
        if hat:
            out[(x, y)] = '#C4B48A'
            out[(x + 1, y)] = '#C4B48A'
        else:
            out[(x, y)] = HAIR
        out[(x, y + 1)] = ROBES[robe]
        out[(x, y + 2)] = ROBES[robe]
        out[(x + 1, y + 1)] = ROBES[robe]
        out[(x + 1, y + 2)] = mix(ROBES[robe], '#000000', 0.3)
    return out


def ground(stops, horizon):
    """The field: pale green at the horizon deepening to green at the bottom, a colour a row,
    and the sky above it."""
    out = {}
    for y in range(N):
        if y < horizon:
            c = stops_colour(stops, y)
        else:
            t = (y - horizon) / max(1, N - 1 - horizon)
            c = mix(FIELD_TOP, FIELD_LOW, wk.smoothstep(t) ** 0.8)
        for x in range(N):
            out[(x, y)] = c
    return out


# ---- the falling petals

SIZE = (1.8, 1.0)     # a petal's width and height in pixels: often a bright pixel and a half one


def cover(c, o, size):
    """How much of pixel column (or row) o a petal centred at c, `size` across, covers (0..1)."""
    return max(0.0, min(c + size / 2, o + 1) - max(c - size / 2, o))


def petal_frames(petals, n, keep):
    """Petals at sub-pixel places: (start frame, x0, y0, dx, dy a frame, frames it lasts,
    colour). Each covers a small oval-ish box (SIZE); its most-covered pixel is printed in the
    petal's own colour and the others by their share, in two levels only: 'full' (the petal's
    colour) and 'half' (its pink edge laid over what is behind), so a petal keeps its hue and
    never fades through grey. It hangs still while it fades in (as if leaving a blossom) and
    again while it fades out, as its middle pixel alone, at half and then full. Each pixel it crosses brightens once and fades once. Returns n frames of
    {(x, y): (level, colour)} and each pixel's frames lit per petal, for the spacing check."""
    out = [dict() for _ in range(n)]
    lit = {}
    sw, sh = SIZE
    for idx, (start, x0, y0, dx, dy, life, colour) in enumerate(petals):
        for i in range(life):
            env = min(1.0, (i + 1) / 3.0, (life - i) / 3.0)
            m = min(max(i, 2), life - 3)    # it hangs still while it fades in and out
            cx, cy = x0 + dx * m, y0 + dy * m
            k = (start + i) % n
            cells = {}
            for ox in range(math.floor(cx - sw / 2), math.floor(cx + sw / 2) + 1):
                for oy in range(math.floor(cy - sh / 2), math.floor(cy + sh / 2) + 1):
                    cells[(ox, oy)] = cover(cx, ox, sw) * cover(cy, oy, sh)
            top = max(cells.values())
            for p, w in cells.items():
                if env < 1.0:           # fading: only its middle pixel, at half or full
                    level = (1.0 if env >= 0.75 else 0.5) if w == top else 0.0
                else:
                    a = w / top
                    level = 1.0 if a >= 0.75 else 0.5 if a >= 0.3 else 0.0
                if not level or not (0 <= p[0] < N and 0 <= p[1] < N) or not keep(*p):
                    continue
                lit.setdefault(p, {}).setdefault(idx, set()).add(k)
                if level > out[k].get(p, (0, None))[0]:
                    out[k][p] = (level, colour)
    return out, lit


def spacing_problems(lit, n, gap=5):
    """Pixels two petals cross within `gap` frames of each other, round the loop."""
    bad = []
    for p, by in lit.items():
        if len(by) < 2:
            continue
        sets = list(by.values())
        for i in range(len(sets)):
            for j in range(i + 1, len(sets)):
                d = min(min((a - b) % n, (b - a) % n) for a in sets[i] for b in sets[j])
                if d < gap:
                    bad.append((p, d))
    return bad


# ---- the two versions

# Art: the trunk from the bottom, left of centre, leaning up to the right and out of the top;
# a great branch reaching left across the sky; a bough down to the right; young shoots.
ART = dict(
    horizon=47,
    strokes=[
        (wk.path((20.0, 66.0), ((23.0, 56.0), (19.0, 48.0), (26.0, 40.0)),
                 ((32.0, 33.0), (31.0, 25.0), (40.0, 17.0)), ((47.0, 11.0), (50.0, 5.0), (56.0, -3.0))),
         6.2, 2.8, 11),
        (wk.path((29.0, 34.0), ((23.0, 31.0), (19.0, 23.0), (12.0, 22.0)),
                 ((7.0, 21.0), (4.0, 15.0), (-3.0, 14.0))), 3.0, 1.4, 12),
        (wk.path((38.0, 19.0), ((44.0, 21.0), (50.0, 19.0), (54.0, 24.0)),
                 ((57.0, 28.0), (61.0, 27.0), (66.0, 30.0))), 2.3, 1.1, 13),
        (wk.path((44.0, 11.0), ((40.0, 7.0), (36.0, 6.0), (32.0, -2.0))), 1.6, 0.9, 14),
        (wk.path((14.0, 22.0), ((15.0, 17.0), (12.0, 13.0), (14.0, 8.0))), 1.1, 0.6, 15),
    ],
    spots=[(22, 55, 'l'), (24, 46, 'k'), (29, 36, 'l'), (36, 24, 'k'), (42, 16, 'l'), (11, 21, 'k'),
           (19, 60, 'k')],
    shoots=[(8, 19, 9, 12), (20, 25, 22, 18), (51, 20, 53, 13), (58, 26, 60, 21),
            (35, 5, 34, 0), (2, 13, 1, 8)],
    blossoms=[('big', 9, 15, 'w'), ('mid', 17, 19, 'p'), ('big', 23, 24, 'w'), ('small', 4, 12, 'w'),
              ('mid', 0, 15, 'p'), ('bud', 8, 11, 'b'), ('bud', 21, 17, 'b'), ('dot', 25, 21, 'w'),
              ('big', 33, 13, 'w'), ('mid', 41, 21, 'p'), ('big', 46, 15, 'w'), ('small', 51, 21, 'w'),
              ('mid', 56, 24, 'p'), ('bud', 51, 12, 'b'), ('big', 58, 28, 'w'), ('dot', 59, 20, 'w'),
              ('small', 38, 3, 'p'), ('mid', 30, 1, 'w'), ('bud', 35, -1, 'b'), ('small', 48, 3, 'w'),
              ('mid', 27, 34, 'w'), ('small', 18, 46, 'p'), ('big', 26, 41, 'w'), ('bud', 22, 52, 'b'),
              ('small', 14, 10, 'p'), ('dot', 12, 6, 'w'), ('bud', 2, 7, 'b')],
    grove=[(4, 46, 4, 3, 3, 21, 0.25), (13, 45, 3, 2, 2, 22, 0.45), (37, 46, 4, 3, 3, 23, 0.2),
           (47, 45, 3, 2, 2, 24, 0.45), (55, 46, 5, 3, 3, 25, 0.15), (63, 45, 3, 2, 2, 26, 0.4),
           (30, 45, 3, 2, 2, 27, 0.5), (9, 53, 6, 4, 4, 28, 0.0), (44, 55, 6, 4, 4, 29, 0.0)],
    fence=(28, 63, 50),
    visitors=[(36, 48, 0, False), (40, 48, 1, True), (52, 48, 2, False), (57, 48, 3, True)],
    # (start, x, y, dx, dy, life, colour): petals off the blossoms, falling on a slant where
    # they show: through the blue at the top, across the dark trunk, over the red and the field
    petals=[(0, 30.0, 3.0, 0.2, 0.5, 14, PETAL), (7, 12.0, 6.0, 0.2, 0.5, 14, PETAL),
            (14, 48.5, 6.0, 0.2, 0.5, 14, PETAL), (4, 33.0, 26.0, 0.2, 0.5, 14, PETAL),
            (10, 58.0, 31.0, 0.15, 0.5, 14, PETAL), (2, 8.0, 27.0, 0.2, 0.5, 14, PETAL_PINK),
            (17, 24.0, 33.0, 0.2, 0.5, 14, PETAL), (12, 52.0, 48.0, 0.2, 0.5, 14, PETAL),
            (6, 34.0, 52.0, 0.2, 0.5, 14, PETAL), (15, 2.0, 50.0, 0.2, 0.5, 14, PETAL)],
)

# The face: the trunk up the left side column, the great branch below the clock to the right
# edge, a shoot up the right side column.
FACE = dict(
    horizon=49,
    strokes=[
        (wk.path((5.0, 66.0), ((10.0, 56.0), (4.0, 48.0), (7.0, 41.0)),
                 ((9.0, 34.0), (3.0, 26.0), (5.0, 17.0)), ((6.0, 10.0), (3.0, 4.0), (4.0, -3.0))),
         5.4, 2.8, 11),
        # the great branch: thin, dipping and rising below the clock, tapering to the right
        (wk.path((7.0, 41.0), ((14.0, 36.0), (18.0, 42.0), (25.0, 37.5)),
                 ((30.0, 34.0), (33.0, 29.5), (39.0, 30.0)), ((45.0, 30.5), (47.0, 37.0), (53.0, 35.5)),
                 ((57.0, 34.0), (60.0, 29.5), (66.0, 28.5))),
         1.9, 0.8, 12, 0.25),
        # a second, thinner branch lower down, in front of the grove
        (wk.path((8.0, 50.0), ((15.0, 46.0), (21.0, 49.0), (29.0, 46.0)), ((33.0, 44.5), (36.0, 45.0), (40.0, 42.5))),
         1.3, 0.6, 15, 0.2),
        # the shoot up the right side column
        (wk.path((54.0, 35.0), ((56.0, 28.0), (56.0, 21.0), (59.0, 16.0)), ((61.0, 11.0), (60.0, 5.0), (62.0, -2.0))),
         1.3, 0.8, 13, 0.3),
        (wk.path((6.0, 48.0), ((3.0, 51.0), (1.0, 53.0), (-2.0, 53.0))), 1.6, 1.0, 14, 0.45),
    ],
    spots=[(5, 50, 'l'), (3, 30, 'l'), (8, 57, 'k')],
    # twigs off the branches, each strung with a blossom and a bud
    shoots=[(16, 39, 14, 34), (28, 35, 30, 30), (46, 33, 48, 29), (49, 36, 51, 40), (23, 40, 25, 44),
            (8, 20, 10, 15), (24, 47, 26, 43), (35, 45, 37, 48)],
    blossoms=[('big', 20, 35, 'w'), ('small', 12, 37, 'p'), ('dot', 27, 33, 'w'), ('mid', 32, 30, 'p'),
              ('big', 37, 26, 'w'), ('bud', 42, 29, 'b'), ('mid', 44, 32, 'p'), ('big', 51, 32, 'w'),
              ('small', 58, 30, 'w'), ('mid', 61, 26, 'p'), ('small', 56, 22, 'w'), ('bud', 58, 15, 'b'),
              ('mid', 60, 8, 'p'), ('small', 7, 25, 'w'), ('mid', 1, 31, 'p'), ('bud', 8, 13, 'b'),
              ('big', 6, 5, 'w'), ('small', 0, 17, 'w'), ('mid', 9, 45, 'w'), ('dot', 2, 54, 'p'),
              ('mid', 17, 46, 'w'), ('small', 30, 44, 'p'), ('dot', 39, 41, 'w')],
    grove=[(16, 48, 4, 3, 3, 21, 0.2), (25, 47, 3, 2, 2, 22, 0.45), (35, 48, 4, 3, 3, 23, 0.15),
           (45, 47, 3, 2, 2, 24, 0.45), (55, 48, 5, 3, 3, 25, 0.2), (63, 47, 3, 2, 2, 26, 0.4),
           (22, 57, 6, 4, 4, 28, 0.0), (48, 58, 5, 4, 4, 29, 0.0)],
    fence=(12, 63, 52),
    visitors=[(30, 50, 0, False), (34, 50, 1, True), (49, 50, 2, False), (58, 50, 3, True)],
    # petals down the right side column over the blue, across the trunk on the left, through
    # the red between the grove's trees and over the field: none beside the clock
    petals=[(0, 57.0, 10.0, 0.15, 0.5, 14, PETAL), (10, 56.5, 18.0, 0.18, 0.5, 14, PETAL),
            (5, 2.0, 18.0, 0.15, 0.5, 14, PETAL), (15, 5.0, 40.0, 0.2, 0.5, 14, PETAL),
            (3, 30.0, 38.5, 0.25, 0.5, 14, PETAL), (8, 40.0, 50.0, 0.25, 0.5, 14, PETAL),
            (13, 58.0, 53.0, 0.2, 0.5, 14, PETAL), (18, 12.0, 52.0, 0.25, 0.5, 14, PETAL),
            (12, 22.0, 36.0, 0.2, 0.5, 14, PETAL)],
)


def compose_still(L, stops):
    """The still print: sky and field, the grove, the fence and visitors, the near tree and
    its blossoms, painter's order."""
    f = ground(stops, L['horizon'])
    trees = sorted(L['grove'], key=lambda t: t[1])
    for (cx, by, rx, ry, trunk, seed, far) in trees:
        if by > L['fence'][2] + 1:
            continue
        f.update(grove_tree(cx, by, rx, ry, trunk, seed, far))
    f.update(visitors(L['visitors']))
    f.update(fence(*L['fence']))
    for (cx, by, rx, ry, trunk, seed, far) in trees:
        if by > L['fence'][2] + 1:
            f.update(grove_tree(cx, by, rx, ry, trunk, seed, far))
    area = tree_area([stroke(st[0], st[1], st[2], st[3], *st[4:]) for st in L['strokes']])
    f.update(bark(area, 31, L['spots']))
    f.update(shoots(L['shoots']))
    f.update(blossoms(L['blossoms']))
    return {p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N}


def paint(v):
    """Print the version: the sky as the backdrop, the still print and the petals composed
    frame by frame and pressed (the still pixels into the scene, the petals' into one layer)."""
    L = ART if v.art else FACE
    stops = sky_stops(v.art)
    wk.sky(v, stops)
    n = v.n
    still = compose_still(L, stops)
    keep = (lambda x, y: True) if v.art else (lambda x, y: not near_calm(x, y))
    pf, lit = petal_frames(L['petals'], n, keep)
    bad = spacing_problems(lit, n)
    if bad:
        raise ValueError(f"{'art' if v.art else 'face'}: petals cross a pixel too close together: {bad[:6]}")
    frames = []
    for k in range(n):
        f = dict(still)
        for p, (level, c) in pf[k].items():
            f[p] = c if level == 1.0 else mix(f[p], PETAL_EDGE, 0.7)
        frames.append(f)
    wk.press(v, frames, 'petals', role='anim')


def moment_view(version, box, frames, scale=8, name=None):
    """A part of a version (box: x0, y0, x1, y1 inclusive) over the listed frames at `scale`,
    side by side: the petals falling, which the whole-panel zooms show too small to follow."""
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
    out = os.path.join(wk.DESIGNS, SLUG, name or f'petals-{version}.png')
    sheet.save(out)
    print('petals:', out)
    return out


if __name__ == '__main__':
    wk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    wk.review(SLUG, face_keys=(0, 5, 10, 15), art_keys=(0, 5, 10, 15))
    moment_view('face', (0, 26, 63, 50), range(0, 8, 2), scale=6)
    moment_view('art', (0, 10, 63, 50), range(0, 8, 2), scale=6)
