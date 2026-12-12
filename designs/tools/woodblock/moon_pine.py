"""moon-pine: Moon Pine, the seventh print of Artists I: The Floating World.

After Utagawa Hiroshige, Moon Pine, Ueno (1857), drawn by us from the print's composition:
never copied, traced or downsampled from a scan or a photograph.

The picture. In front of everything an old pine's limb is trained into a full loop, a ring
of trunk with tufts of needles, and through the ring the view below opens out: a still
pond, its far shore with a small temple roof among dark trees and cherries in pale pink
bloom, and soft hills behind. The limb is old pine bark: irregular plates in three browns
laid in bands along it, dark cracks between the bands in short broken strokes, a lighter
ridge along its lit side and a knobbly outline whose thickness changes a pixel here and
there. The needles are flat fans of pine green at the ends, lit along their tops and keyed
dark beneath, and short sprays with lighter tips along the ring itself, two of them
drooping inside it. The sky is a clear day: deep Prussian blue at the top, thinning
to pale cream, with a soft red band at the horizon behind the hills. The water is graded
Prussian blue, pale under the far shore and deeper toward the front. Flat areas only: no
grain, no dithering.

The loop, 20 frames at 200 ms (4 s), calm and seamless:
- a few pale cherry petals drift down slowly in front of the far shore. Each hangs still
  while it fades in, falls half a pixel a frame or less, and hangs again while it fades
  out; a petal is a small box at its sub-pixel place, its most-covered pixel in its own
  pink and a half-covered one as its edge laid over what is behind (Plum Garden's petals).
  No two petals cross a pixel within five frames of each other (the generator checks);
- tiny ripples, short pale dashes on the pond, shift sideways at sub-pixel places, each
  row by exactly its own dash spacing over the loop, so every pixel brightens once and
  fades once a loop;
- one small boat with its boatman rocks gently on the pond, half a pixel at a time, one
  slow sway a loop.
The ripples keep two pixels clear of the boat and of the petals' paths. Nothing else moves.

The face. The clock sits on the series' calm Prussian band (woodblock_kit.SKY_TOP) over
x 12-52, y 4-24, which thins into the print's pale sky from row 26. The pine's trunk climbs
the left side column (x 0-10) from the bottom, with tufts at its top; low on the panel it
bends out into the loop, which frames the pond and the far shore below the clock (rows
27-62) and crosses back over itself to climb on. A twig climbs the right side column from
the ring to a tuft at its top. The petals, the ripples and the boat all stay below row 34.

The art version is the print's whole gesture: the limb comes in from the left, rolls into a
great ring in the middle of the panel and crosses itself to rise out of the top, tufts at
its ends; through the ring the pond, the shore, the temple and the cherries under the red
band and the deep blue sky.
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

SLUG = 'moon-pine'
FRAMES = 20
SPEED = 200
META = {"title": "Moon Pine", "category": "creative",
        "description": "After Utagawa Hiroshige, Moon Pine, Ueno (1857). Through the looped pine, "
                       "cherry petals drift down by the far shore, ripples shift on the pond and a "
                       "small boat rocks. #ukiyoe #hiroshige #pixelart"}

# ---- the print's colours

BARK = '#4A3A30'                  # the pine's bark plates: a grey-brown,
BARK_WARM = '#5E4836'             # a warmer, paler plate
BARK_COOL = '#3A2F2A'             # and a darker, cooler one
BARK_LT = '#8C7660'               # the lighter ridge along the lit side
BARK_HI = '#A68E70'               # the ridge's brightest plate edges
BARK_DK = '#1D1512'               # cracks between the plates, knots, the shadowed underside
NEEDLE_DK = '#10261A'             # a tuft's dark key beneath
NEEDLE = '#24482F'                # a tuft's body
NEEDLE_MID = '#3A6242'            # needle strokes inside a tuft
NEEDLE_LT = '#6C9462'             # its lit top edge
CHERRY = '#F2CDD2'                # far cherries in bloom
CHERRY_SH = '#DDA6B2'             # their lower, shadowed side
FAR_TREE = '#41604C'              # far trees, a little paled by the distance
FAR_TREE_DK = '#2C4636'
ROOF = '#3A3C46'                  # the temple roof: sumi grey
ROOF_LT = '#6A6C78'
HALL = '#B8432C'                  # its vermilion hall
SHORE = '#C9C09A'                 # a thin pale strip of shore
BANK = '#4E6A40'                  # the near bank at the bottom
BANK_DK = '#2E4428'
HULL = '#4A3422'                  # the boat
HULL_LT = '#8A6A44'
HAT = '#D2B472'                   # the boatman's straw hat
ROBE = '#2A3150'
PETAL = '#F7D6DC'                 # a falling petal: pale pink
PETAL_EDGE = '#F2A8BE'            # its half-covered pixel, laid over what is behind
RIPPLE = '#D4E2E6'                # a ripple's pale dash

SKY_DEEP = '#0D2343'

# The pale day sky under the band and the red bokashi at the horizon, by the horizon's row.
def day_sky(h):
    return [(0, '#ECEADC'), (h - 12, '#EEEADA'), (h - 7, '#F1DCCC'), (h - 3, '#EAB49A'),
            (h + 1, '#DE8E72'), (h + 4, '#E39C80')]


def sky_stops(L, art):
    """The sky: on the face the series' calm band to row 25 thinning into the pale day sky;
    on the art version the Prussian band at the top thinning into it. Both have the soft red
    band just above the hills."""
    base = day_sky(L['horizon'])
    if art:
        return wk.art_sky(base, band=SKY_DEEP, rows=26, top=1.0)
    return wk.face_sky(base, start=26, fade=7)


# ---- the pine: thick strokes of varying width (Plum Garden's), and tufts of needles

def stroke(pts, r0, r1, seed, gnarl=0.35):
    """A limb as dense centreline samples and their radii: from r0 at its start to r1 at its
    end, swelling and pinching along the way (knots every few pixels), and knobbly: a short
    bump or notch of about half a pixel here and there, so its thickness changes a pixel at
    places as old pine bark does."""
    P = np.array(pts, float)
    seg = np.sqrt(((P[1:] - P[:-1]) ** 2).sum(axis=1))
    s = np.concatenate([[0.0], np.cumsum(seg)])
    t = s / max(1e-9, s[-1])
    knots = np.array([wk.smoothstep(1 - abs(((u * s[-1] / 5.0) % 1.0) * 2 - 1)) for u in t])
    wob = np.array([noise(int(u * s[-1] / 3.0), 7, seed) - 0.5 for u in t])
    knob = np.array([noise(int(u * s[-1] / 1.6), 9, seed) for u in t])
    knob = np.where(knob > 0.78, 0.55, np.where(knob < 0.16, -0.45, 0.0))
    R = r0 + (r1 - r0) * t + gnarl * (knots - 0.5) * (0.4 + 0.6 * (1 - t)) + 0.25 * wob + knob
    return P, np.maximum(R, 0.45), s


def limb_pixels(P, R, s):
    """The pixels inside a limb (a union of discs along its centreline), each with where it
    lies on the limb: (length along it, offset across it from -1 on its left side to 1 on its
    right, the limb's radius there)."""
    ys, xs = np.mgrid[0:N, 0:N]
    q = np.stack([xs.ravel() + 0.5, ys.ravel() + 0.5], axis=1)
    diff = q[:, None, :] - P[None, :, :]
    d = np.sqrt((diff ** 2).sum(axis=2)) - R[None, :]
    near = d.argmin(axis=1)
    inside = d[np.arange(len(q)), near] < 0
    T = np.gradient(P, axis=0)
    T /= np.maximum(1e-9, np.sqrt((T ** 2).sum(axis=1)))[:, None]
    out = {}
    for idx in np.nonzero(inside)[0]:
        i = near[idx]
        dx, dy = diff[idx, i]
        cross = T[i, 0] * dy - T[i, 1] * dx
        x, y = int(q[idx, 0] - 0.5), int(q[idx, 1] - 0.5)
        out[(x, y)] = (float(s[i]), max(-1.0, min(1.0, cross / max(0.5, R[i]))), float(R[i]))
    return out


def bark(px, seed, spots=()):
    """Pine bark on a limb's pixels (from limb_pixels()): irregular plates two or three pixels
    long in three browns, laid in bands along the limb, with dark cracks between the bands in
    short broken strokes along its length; a lighter ridge along the lit side (the edges that
    face up and left, and the band beside them on a thick limb), the shadowed underside keyed
    dark, and knots at the places given."""
    area = set(px)
    out = {}
    for (x, y), (sl, v, r) in px.items():
        bands = 3 if r >= 2.6 else 2
        b = min(bands - 1, int((v + 1.0) / 2.0 * bands))
        # each band's plates break at their own places along the limb
        k = int((sl + 1.7 * b + 2.0 * noise(b, int(sl / 3.0), seed)) / 2.6)
        n = noise(k, b, seed + 1)
        c = BARK_WARM if n > 0.62 else BARK_COOL if n < 0.3 else BARK
        # a crack runs along the band's edge for this plate's length, broken between plates
        edge_v = abs(((v + 1.0) / 2.0 * bands) % 1.0)
        if b > 0 and edge_v < 0.5 / max(1.0, r) * bands and noise(k, b + 7, seed + 2) > 0.5:
            c = BARK_DK
        up = y > 0 and (x, y - 1) not in area
        left = x > 0 and (x - 1, y) not in area
        down = y < N - 1 and (x, y + 1) not in area
        if up or (left and noise(x, y, seed) > 0.35):
            c = BARK_HI if noise(k, 3, seed + 3) > 0.7 else BARK_LT
        elif down and (x, y - 2) in area:
            c = BARK_DK
        elif (x, y - 1) in area and (x, y - 2) not in area and r >= 2.4 and c != BARK_DK \
                and noise(k, 4, seed + 4) > 0.45:
            c = BARK_WARM                       # the ridge widens on a thick limb
        out[(x, y)] = c
    for (x, y) in spots:
        for p in ((x, y), (x + 1, y)):
            if p in out and out[p] not in (BARK_LT, BARK_HI):
                out[p] = BARK_DK
    return out


def spray(x, y, dx, dy, length, seed):
    """A short spray of pine needles from a twig on the limb at (x, y): five needles
    fanning out in the direction (dx, dy) (down for a drooping one), dark green with a lighter
    tip, from a dark knot where they leave the bark."""
    out = {(x, y): NEEDLE_DK}
    a0 = math.atan2(dy, dx)
    for j, da in enumerate((-0.7, -0.35, 0.0, 0.35, 0.7)):
        a = a0 + da
        ln = length - (1 if j in (0, 4) else 0)
        pts = []
        for i in range(1, ln + 1):
            p = (int(math.floor(x + 0.5 + math.cos(a) * i)), int(math.floor(y + 0.5 + math.sin(a) * i)))
            if p not in pts:
                pts.append(p)
        for i, p in enumerate(pts):
            last = i == len(pts) - 1
            out.setdefault(p, NEEDLE_LT if last else (NEEDLE if i else NEEDLE_DK))
            if last:
                out[p] = NEEDLE_LT
    return out


def tuft(cx, cy, rx, ry, seed, tilt=0.0):
    """A tuft of pine needles as Hiroshige cuts them: a flat-bottomed dome, wider than tall
    (rx by ry above its base row cy), its top edge ragged with needle tips and lit, a band of
    needle strokes under the edge, the body pine green and its underside keyed dark. tilt
    leans the dome (columns of shift per row up)."""
    out = {}
    for y in range(int(cy - ry - 1), int(cy) + 2):
        up = max(0.0, cy - y)
        half = rx * math.sqrt(max(0.0, 1.0 - (up / (ry + 0.6)) ** 2)) if y <= cy else rx - 1.2
        mid = cx + tilt * up
        for x in range(int(mid - half - 1), int(mid + half + 2)):
            if abs(x + 0.5 - mid) <= half + 0.4 * (noise(x, y, seed) - 0.5):
                out[(x, y)] = NEEDLE
    area = set(out)
    for (x, y) in area:
        if (x, y - 1) not in area:
            out[(x, y)] = NEEDLE_LT
        elif (x, y + 1) not in area:
            out[(x, y)] = NEEDLE_DK
        elif (x, y - 2) not in area and (x + y + seed) % 2 == 0:
            out[(x, y)] = NEEDLE_MID           # needle strokes just under the lit edge
    # needle tips standing above the lit edge, here and there
    for (x, y) in sorted(area):
        if (x, y - 1) not in area and (x, y - 2) not in area and noise(x, y, seed + 3) > 0.6:
            out[(x, y - 1)] = NEEDLE_LT
    return out


# ---- the view through the ring

def hills(L):
    """Soft hills behind the far shore: two low rounded blocks of grey-green, paled by the
    distance, each a little darker along its ridge than at its foot (a bokashi)."""
    out = {}
    h = L['horizon']
    for (cx, top, half) in L['hills']:
        for x in range(N):
            t = (x + 0.5 - cx) / half
            if abs(t) >= 1.0:
                continue
            ridge = top + (h - top) * (t * t) ** 0.9
            for y in range(int(math.ceil(ridge - 0.5)), h + 1):
                f = (y - ridge) / max(1.0, h - ridge + 2)
                out[(x, y)] = mix('#8C9E92', '#B9C2AE', min(1.0, 0.25 + f))
    return out


def far_shore(L):
    """The far shore along the horizon: a band of dark trees with cherries in pale bloom among
    them, a small temple roof, and a thin pale strip of shore at the water."""
    out = {}
    h = L['horizon']
    # the dark band of trees, its top a row of soft crowns
    for x in range(N):
        top = h - 1 - int(1.6 * (noise(x // 2, 3, 41) > 0.5)) - int(noise(x // 3, 5, 42) > 0.7)
        for y in range(top, h + 2):
            out[(x, y)] = FAR_TREE_DK if y >= h else FAR_TREE
    # cherries: clusters of small pale-pink puffs on the shore, shadowed underneath, with
    # the dark trees showing between them
    for (cx, rx, ry) in L['cherries']:
        puffs = [(cx + dx * rx * 0.55, h - ry + 0.5 + dy, r) for dx, dy, r in
                 ((-1.0, 0.6, ry * 0.75), (0.0, -0.2, ry * 0.95), (1.0, 0.5, ry * 0.8))]
        for (px, py, r) in puffs:
            for y in range(int(py - r - 1), h + 1):
                for x in range(int(px - r - 1), int(px + r + 2)):
                    d = ((x + 0.5 - px) ** 2 + (y + 0.5 - py) ** 2) / ((r + 0.4) ** 2)
                    if d > 1.0 - 0.35 * (noise(x, y, 43) - 0.4):
                        continue
                    out[(x, y)] = CHERRY_SH if y + 0.5 > py + 0.4 * r else CHERRY
    # a few taller trees standing above the band: dark crowns on short trunks
    for (cx, tall) in L['shore_pines']:
        for j in range(tall):
            y = h - 1 - j
            half = 0 if j == tall - 1 else 1 if j < tall - 2 else 0
            for x in range(cx - half, cx + half + 1):
                out[(x, y)] = FAR_TREE_DK if j < 2 else FAR_TREE
    # the temple: a sweeping sumi roof over a vermilion hall
    tx = L['temple']
    rows = ["..RRRRR..", ".RrrrrrR.", "RR.....RR", "..HHHHH..", "..HdHdH.."]
    leg = {'R': ROOF, 'r': ROOF_LT, 'H': HALL, 'd': '#7A2A1C'}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in leg:
                out[(tx + i, h - 4 + j)] = leg[ch]
    # the shore's pale strip at the water
    for x in range(N):
        if noise(x // 3, 9, 44) > 0.35:
            out[(x, h + 2)] = SHORE
    return out


def pond(L):
    """The pond and the near bank: the water's Prussian blue pale under the far shore and
    deeper toward the front, a colour a row, and the bank along the bottom."""
    out = {}
    h = L['horizon'] + 2
    water = wk.bokashi_rows(wk.PAPER, wk.hexof('prussian', 5), h, N - 1, top=0.42, bottom=1.0)
    for y in range(h, N):
        for x in range(N):
            out[(x, y)] = water[y]
    for x in range(N):
        b = L['bank'] - 1.6 * math.sin(x / 9.0 + 1.0) - 1.0 * (noise(x // 4, 1, 45) > 0.6)
        for y in range(int(math.ceil(b)), N):
            out[(x, y)] = BANK_DK if y == int(math.ceil(b)) else BANK
    return out, water


# ---- the motion

SIZE = (1.8, 1.0)     # a petal's width and height in pixels


def cover(c, o, size):
    """How much of pixel column (or row) o a thing centred at c, `size` across, covers."""
    return max(0.0, min(c + size / 2, o + 1) - max(c - size / 2, o))


def petal_frames(petals, n, keep):
    """Plum Garden's petals: (start frame, x0, y0, dx, dy a frame, frames it lasts). Each
    covers a small box (SIZE); its most-covered pixel is the petal's colour, a half-covered
    one its edge. It hangs still while it fades in and out, as its middle pixel alone.
    Returns n frames of {(x, y): level} and each pixel's frames lit per petal."""
    out = [dict() for _ in range(n)]
    lit = {}
    sw, sh = SIZE
    for idx, (start, x0, y0, dx, dy, life) in enumerate(petals):
        for i in range(life):
            env = min(1.0, (i + 1) / 3.0, (life - i) / 3.0)
            m = min(max(i, 2), life - 3)
            cx, cy = x0 + dx * m, y0 + dy * m
            k = (start + i) % n
            cells = {}
            for ox in range(math.floor(cx - sw / 2), math.floor(cx + sw / 2) + 1):
                for oy in range(math.floor(cy - sh / 2), math.floor(cy + sh / 2) + 1):
                    cells[(ox, oy)] = cover(cx, ox, sw) * cover(cy, oy, sh)
            top = max(cells.values())
            for p, w in cells.items():
                if env < 1.0:
                    level = (1.0 if env >= 0.75 else 0.5) if w == top else 0.0
                else:
                    a = w / top
                    level = 1.0 if a >= 0.75 else 0.5 if a >= 0.3 else 0.0
                if not level or not (0 <= p[0] < N and 0 <= p[1] < N) or not keep(*p):
                    continue
                lit.setdefault(p, {}).setdefault(idx, set()).add(k)
                out[k][p] = max(level, out[k].get(p, 0.0))
    return out, lit


def spacing_problems(lit, n, gap=5):
    """Pixels two petals cross within `gap` frames of each other, round the loop."""
    bad = []
    for p, by in lit.items():
        sets = list(by.values())
        for i in range(len(sets)):
            for j in range(i + 1, len(sets)):
                d = min(min((a - b) % n, (b - a) % n) for a in sets[i] for b in sets[j])
                if d < gap:
                    bad.append((p, d))
    return bad


def ripple_frames(rows, n, avoid):
    """Short pale dashes on the pond: rows of (y, x0, x1, dash length, spacing, direction,
    offset). Each row's dashes move by exactly their spacing over the loop (seamless, and
    each pixel brightens once and fades once a loop), at sub-pixel places in two levels
    (half and full). Pixels in `avoid` are left alone. Returns n frames of {(x, y): level}."""
    out = [dict() for _ in range(n)]
    for (y, x0, x1, length, spacing, direction, offset) in rows:
        for k in range(n):
            shift = offset + direction * spacing * k / n
            for x in range(x0, x1 + 1):
                # the dash nearest this pixel, its start at shift + j * spacing
                u = (x - shift) % spacing
                c = max(cover(length / 2.0, u, length), cover(length / 2.0 + spacing, u, length))
                level = 1.0 if c >= 0.75 else 0.5 if c >= 0.3 else 0.0
                # the ends of a row thin out: a dash there is only ever at half
                if x in (x0, x1):
                    level = min(level, 0.5)
                if level and (x, y) not in avoid:
                    out[k][(x, y)] = level
    return out


BOAT = ["...h..",
        "...r..",
        "LLLLLL",
        ".KKKK."]
BOAT_LEG = {'h': HAT, 'r': ROBE, 'L': HULL_LT, 'K': HULL}


def boat_frames(x0, y0, n, amp):
    """The boat rocking sideways on the pond: one slow sway a loop, `amp` pixels each way, in
    half-pixel steps: a half-step pixel of the hull is half its colour over what is behind. Returns
    n frames of {(x, y): (colour, weight)} and every pixel it ever touches."""
    out = []
    every = set()
    for k in range(n):
        ox = round(2 * amp * math.sin(2 * math.pi * k / n)) / 2.0
        base = math.floor(ox)
        frac = ox - base
        f = {}
        for j, row in enumerate(BOAT):
            for i, ch in enumerate(row):
                if ch not in BOAT_LEG:
                    continue
                # the hull slides at half pixels; the boatman, one pixel wide, would halve
                # into two dim pixels there, so he stands whole on the nearer one
                parts = ((0, 1.0 - frac), (1, frac)) if ch in 'LK' else \
                    (((0, 1.0),) if frac <= 0.5 else ((1, 1.0),))
                for dx, w in parts:
                    if w <= 0:
                        continue
                    p = (x0 + i + base + dx, y0 + j)
                    c0, w0 = f.get(p, (None, 0.0))
                    f[p] = (BOAT_LEG[ch] if w >= w0 else c0, min(1.0, w + w0))
        out.append(f)
        every |= set(f)
    return out, every


def luma(c):
    r, g, b = wk.rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


def petal_edge(behind):
    """A petal's half-covered pixel over `behind`: its pink edge laid over it, so it keeps its
    hue on the blue water and the green; but over the pale sky, where that pink would be
    darker than both the sky and the petal (a dip between them, a blink), half the petal."""
    pink = mix(behind, PETAL_EDGE, 0.7)
    lo, hi = sorted((luma(behind), luma(PETAL)))
    return pink if lo - 2 <= luma(pink) <= hi + 2 else mix(behind, PETAL, 0.5)


def grow(px, r):
    """Pixels within r (Chebyshev) of any in px."""
    return {(x + dx, y + dy) for (x, y) in px for dx in range(-r, r + 1) for dy in range(-r, r + 1)}


# ---- the two versions

# Art: the limb comes in from the left, rolls clockwise into a great ring in the middle of
# the panel, and its end crosses back over the incoming limb at the upper left and rises out
# of the top. Tufts at its ends and on two side limbs.
ART = dict(
    horizon=38,
    bank=58.5,
    hills=[(15, 28, 18), (49, 31, 17)],
    cherries=[(5, 3, 2), (17, 4, 3), (27, 3, 2), (46, 3, 2), (57, 4, 3)],
    shore_pines=[(10, 4), (22, 5), (41, 4), (52, 5), (63, 4)],
    temple=32,
    strokes=[
        dict(path=wk.path((-4.0, 19.0), ((4.0, 16.0), (9.0, 10.0), (19.0, 8.5)),
                          ((31.0, 7.0), (47.0, 6.0), (52.0, 17.0)),
                          ((57.0, 27.0), (56.0, 41.0), (45.0, 48.0)),
                          ((37.0, 53.0), (24.0, 53.0), (17.0, 46.0))),
             r=(3.9, 2.7), seed=11, knots=[(6, 15), (40, 8), (54, 30), (30, 52)]),
        # the loop's end: up the left side, over the incoming limb and out of the top
        dict(path=wk.path((17.0, 46.0), ((10.0, 39.0), (9.0, 26.0), (14.0, 18.0)),
                          ((18.0, 12.0), (21.0, 6.0), (25.0, -4.0))),
             r=(2.7, 2.0), seed=12, over=6.0, knots=[(11, 34)]),
        # a side limb off the top of the ring to the right, carrying tufts
        dict(path=wk.path((44.0, 8.0), ((50.0, 5.0), (55.0, 4.0), (62.0, 5.0))), r=(1.5, 0.8), seed=13,
             gnarl=0.2),
        # and one down to the lower right, under the ring
        dict(path=wk.path((53.0, 36.0), ((57.0, 41.0), (59.0, 47.0), (63.0, 50.0))), r=(1.4, 0.8), seed=14,
             gnarl=0.2),
        # a twig off the incoming limb, out to the left
        dict(path=wk.path((8.0, 13.0), ((6.0, 9.0), (3.0, 7.0), (-1.0, 6.0))), r=(1.2, 0.7), seed=15,
             gnarl=0.2),
    ],
    # (x, base row, half width, height, seed, tilt)
    tufts=[(24, 3, 6, 3, 51, 0.3), (30, 1, 4, 2, 58, 0.2), (17, 4, 3, 2, 52, -0.3),
           (58, 4, 6, 3, 53, 0.0), (51, 2, 4, 2, 54, 0.3), (63, 1, 3, 2, 59, 0.0),
           (60, 50, 5, 2, 55, 0.0), (56, 45, 3, 2, 57, 0.2), (3, 7, 5, 3, 56, -0.2)],
    # needle sprays on the ring (x, y on the bark, direction, length, seed): two drooping
    # inside from its top, one out from its right side, one under its bottom, one on the left
    sprays=[(27, 11, 0.2, 1.0, 5, 61), (43, 12, -0.3, 1.0, 4, 62), (55, 24, 1.0, -0.3, 5, 63),
            (31, 54, 0.1, 1.0, 4, 64), (10, 36, -1.0, 0.2, 4, 65)],
    boat=(35, 42),
    boat_amp=1.0,
    # (start, x, y, dx, dy, life): petals off the far cherries drifting down over the water's
    # edge, and two higher up through the ring
    petals=[(0, 19.0, 38.5, 0.1, 0.4, 13), (6, 46.0, 38.5, -0.1, 0.4, 13), (12, 28.5, 39.0, 0.1, 0.35, 13),
            (16, 41.0, 24.0, 0.15, 0.45, 14), (3, 26.0, 20.0, 0.15, 0.45, 14), (9, 57.5, 38.5, 0.1, 0.4, 13)],
    ripples=[(50, 20, 32, 2, 7, 1, 0.0), (52, 24, 47, 2, 8, -1, 3.0), (55, 6, 30, 2, 9, 1, 5.0),
             (54, 40, 58, 2, 7, -1, 1.0), (57, 30, 50, 2, 8, 1, 2.0), (45, 2, 14, 2, 6, -1, 2.0),
             (47, 52, 62, 2, 6, 1, 4.0), (44, 18, 28, 2, 7, 1, 1.0), (46, 25, 46, 2, 8, -1, 6.0)],
)

# The face: the trunk climbs the left side column; low on the panel it bends out into the
# loop below the clock (rows 27-62), whose end crosses back over the trunk and climbs on up
# the column; a twig climbs the right side column from the ring.
FACE = dict(
    horizon=43,
    bank=61.0,
    hills=[(14, 36, 16), (48, 37, 16)],
    cherries=[(14, 3, 2), (25, 3, 2), (41, 2, 2), (52, 3, 2), (61, 3, 2)],
    shore_pines=[(20, 4), (36, 4), (46, 5), (57, 4)],
    temple=29,
    strokes=[
        # the trunk from the bottom up the left column, and the loop: right along its top,
        # down the right, back along the bottom
        dict(path=wk.path((3.0, 67.0), ((6.0, 58.0), (3.0, 48.0), (6.0, 40.0)),
                          ((10.0, 33.0), (17.0, 29.5), (28.0, 29.5)),
                          ((41.0, 29.5), (51.0, 33.0), (51.0, 45.0)),
                          ((51.0, 56.0), (42.0, 61.0), (32.0, 60.5))),
             r=(4.2, 2.6), seed=11, gnarl=0.3, knots=[(4, 52), (30, 29), (50, 44)]),
        # the loop's end: up the left, over the trunk where it bends, and on up the column
        dict(path=wk.path((32.0, 60.5), ((22.0, 60.0), (16.0, 53.0), (16.0, 46.0)),
                          ((16.0, 39.0), (11.0, 33.0), (7.0, 28.0)),
                          ((4.0, 23.0), (6.0, 14.0), (4.0, 2.0))),
             r=(2.6, 1.7), seed=12, gnarl=0.3, over=8.0, knots=[(28, 60), (5, 20)]),
        # the twig up the right side column
        dict(path=wk.path((47.0, 32.0), ((53.0, 29.0), (57.0, 24.0), (58.0, 17.0)),
                          ((59.0, 11.0), (58.0, 7.0), (60.0, 2.0))), r=(1.5, 0.8), seed=13, gnarl=0.25),
    ],
    tufts=[(5, 4, 5, 3, 51, 0.2), (9, 11, 2, 1, 52, -0.2), (59, 5, 4, 3, 53, 0.0), (57, 15, 3, 2, 54, 0.2),
           (56, 25, 2, 1, 55, 0.0), (56, 59, 6, 2, 56, 0.0), (52, 56, 3, 2, 58, 0.0), (1, 33, 1, 1, 57, 0.0)],
    sprays=[(24, 31, 0.1, 1.0, 4, 61), (40, 31, -0.2, 1.0, 4, 62), (52, 41, 1.0, 0.1, 4, 63),
            (19, 56, -1.0, 0.3, 3, 64)],
    boat=(33, 52),
    boat_amp=1.0,
    petals=[(2, 23.0, 46.0, 0.1, 0.35, 13), (7, 41.0, 46.0, -0.1, 0.35, 13), (14, 52.5, 46.0, 0.1, 0.35, 13),
            (4, 60.0, 45.5, -0.1, 0.35, 13), (10, 31.0, 46.5, 0.1, 0.3, 13), (17, 13.0, 46.0, 0.1, 0.3, 12)],
    ripples=[(51, 20, 30, 2, 7, 1, 0.0), (54, 41, 48, 2, 7, -1, 3.0), (57, 22, 46, 2, 8, 1, 5.0),
             (53, 54, 63, 2, 6, -1, 1.0), (50, 54, 62, 2, 7, 1, 4.0), (59, 26, 40, 2, 9, -1, 2.0)],
)


def compose_still(L, sky):
    """The still print: sky, hills, the far shore and its temple and cherries, the pond and
    the bank, then the pine in front, painter's order."""
    f = {}
    for y in range(N):
        c = stops_colour(sky, y)
        for x in range(N):
            f[(x, y)] = c
    f.update(hills(L))
    f.update(far_shore(L))
    water_and_bank, _ = pond(L)
    f.update(water_and_bank)
    area = set()
    for st in L['strokes']:
        pts, r0, r1, seed = st['path'], st['r'][0], st['r'][1], st['seed']
        px = limb_pixels(*stroke(pts, r0, r1, seed, st.get('gnarl', 0.35)))
        mine = set(px)
        f.update(bark(px, 31 + seed, st.get('knots', ())))
        if st.get('over'):
            # where this limb lies over an earlier one, its edge is cut dark so the two read as
            # separate pieces of wood; not near its own start, where it grows from the other
            sx, sy = pts[0]
            for (x, y) in wk.edge(mine, against=area):
                if math.hypot(x + 0.5 - sx, y + 0.5 - sy) > st['over']:
                    f[(x, y)] = BARK_DK
        area |= mine
    for (cx, cy, rx, ry, seed, tilt) in L['tufts']:
        f.update(tuft(cx, cy, rx, ry, seed, tilt))
    for (x, y, dx, dy, length, seed) in L['sprays']:
        f.update(spray(x, y, dx, dy, length, seed))
    f = {p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N}
    return f, area


def paint(v):
    """Print the version: the sky as the backdrop, the still print, then the pond's ripples,
    the boat and the petals composed frame by frame and pressed (the still pixels into the
    scene, the changing ones into a layer each)."""
    L = ART if v.art else FACE
    sky = sky_stops(L, v.art)
    wk.sky(v, sky)
    n = v.n
    still, area = compose_still(L, sky)
    front = set(area) | {p for p, c in still.items() if c in (NEEDLE, NEEDLE_DK, NEEDLE_LT, NEEDLE_MID)}

    def keep(x, y):
        return (x, y) not in front and (v.art or not near_calm(x, y))

    pf, lit = petal_frames(L['petals'], n, keep)
    bad = spacing_problems(lit, n)
    if bad:
        raise ValueError(f"{'art' if v.art else 'face'}: petals cross a pixel too close together: {bad[:6]}")
    bf, boat_px = boat_frames(L['boat'][0], L['boat'][1], n, L['boat_amp'])
    avoid = front | grow(boat_px, 2) | grow(set(lit), 2)
    rf = ripple_frames(L['ripples'], n, avoid)

    layers = {'ripples': [], 'boat': [], 'petals': []}
    for k in range(n):
        r = {p: mix(still[p], RIPPLE, 0.45 * lv) for p, lv in rf[k].items()}
        b = {p: mix(still[p], c, w) for p, (c, w) in bf[k].items() if p not in front}
        pt = {p: (PETAL if lv == 1.0 else petal_edge(still[p])) for p, lv in pf[k].items()}
        layers['ripples'].append(r)
        layers['boat'].append(b)
        layers['petals'].append(pt)
    # the still print, then each moving thing in a layer of its own, every pixel it ever
    # touches written in every frame (the still colour where it is not)
    for p, c in still.items():
        wk.put(v, p[0], p[1], wk.C(c))
    for name, role in (('ripples', 'bg'), ('boat', 'anim'), ('petals', 'anim')):
        fr = layers[name]
        touched = set().union(*fr)
        if not v.art:
            near = sorted(p for p in touched if near_calm(*p))
            if near:
                raise ValueError(f'{name}: {len(near)} pixels change beside the clock, e.g. {near[:6]}')
        full = [{p: f.get(p, still[p]) for p in touched} for f in fr]
        v.anim(name, full, role=role, lit=False)


def moment_view(version, box, frames, scale=8, name=None):
    """A part of a version (box: x0, y0, x1, y1 inclusive) over the listed frames at `scale`,
    side by side: the motion, which the whole-panel zooms show too small to follow."""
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
    out = os.path.join(wk.DESIGNS, SLUG, name or f'pond-{version}.png')
    sheet.save(out)
    print('moments:', out)
    return out


if __name__ == '__main__':
    wk.text_contrast()
    wk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    wk.review(SLUG, face_keys=(0, 5, 10, 15), art_keys=(0, 5, 10, 15))
    moment_view('face', (14, 38, 63, 63), (0, 5, 10, 15), scale=8)
    moment_view('art', (12, 18, 63, 56), (0, 5, 10, 15), scale=8)
