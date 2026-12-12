"""patagonia-towers: Patagonia, the first design of Wild Places (2027-04-04).

The picture. Three sheer granite towers stand side by side at sunrise, drawn from their
shapes: a broad left tower, the tallest, a slender middle one and a stubbier right one,
parted by deep notches. The first sun comes low from the right and catches only the high
rock: their east faces glow red-orange (alpenglow), and their west faces stay a cool
blue-grey cut by long vertical cracks. A hanging glacier curves down from their feet as one
smooth white-blue tongue ending in a blue ice cliff; below it grey-brown scree and moraine
fan down to a pale gravel shore and a calm milky-turquoise glacial lake, lighter at the far
shore and deeper toward us. Dark mountains frame them on both sides, with ridgelines and
snow gullies, and a hazed far range shows between. The sky is a clean dawn gradient, pale
blue over lilac and peach. A condor soars: broad wings with fingered tips, pale bands on
its upper wings and a white ruff.

The loop, 40 frames at 250 ms (10 s), calm and seamless. The alpenglow swells slowly and
settles once a loop, reaching the summits first and sliding down the faces (wild_kit.swell:
one rise and one fall at each pixel, never a blink). The lake holds the three towers as
clear warm vertical streaks, warming with them; the side mountains darken the water under
them. A thin break slides down the lake once a loop, shifting the streaks under a pixel
sideways as it passes. A thin mist drifts rightward along the far shore (wild_kit.mist).
The condor glides on a slow, shallow arc at sub-pixel places (wild_kit.glider). Nothing
else moves.

The face. The clock and date sit on the dawn sky over x 12-52, y 4-24. The towers stand
small and far off in the middle, their tips at rows 28-31, so the lake below is larger; the
framing mountains rise in the side columns, lower than on the art, and a smaller condor (7
px) glides in the left column. The art version shows the towers tall, filling the panel
from row 3 down to the glacier, with a 9 px condor beside the right tower.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wild_kit as wk  # noqa: E402
from wild_kit import N, mix, noise, smooth, hexof, shade, aerial, vnoise  # noqa: E402

SLUG = 'patagonia-towers'
FRAMES = 40
SPEED = 250
META = {"title": "Patagonia", "category": "nature",
        "description": "Three granite towers glow red in the first sun above a hanging glacier and a "
                       "turquoise glacial lake, as a condor circles. #patagonia #mountains #pixelart"}

STOPS = wk.SKY_SUNRISE
SUN_GLOW = (74, 44, 34, '#FFE6B8')          # the sun's warmth, low on the right, off the panel
MIST = '#F6E6E2'                            # dawn mist, a little rosy
CONDOR = '#3E3A48'                          # dark grey, not black, so its edges step less
CONDOR_PALE = '#A8A4B2'                     # the pale patches on its upper wings
CONDOR_RUFF = '#E6E2E6'                     # the white ruff at its neck


def sky_at(x, y):
    return wk.sky_at(STOPS, x, y, SUN_GLOW)


HAZE = wk.sky_colour(STOPS, 40)
FAR_HAZE = mix(wk.sky_colour(STOPS, 28), '#9CA6CC', 0.35)     # the far range sits in a cooler, lilac air
AIR = wk.Depth(HAZE, density=1.0, layers={'far': 0.85, 'towers': 0.22, 'shoulders': 0.12,
                                           'glacier': 0.15, 'scree': 0.08, 'near': 0.0})

# ---- the layouts: the face keeps the towers small and below row 28; the art fills the panel

# towers: (centre x, tip row, half-width at the tip, half-width at the base, lean, seed)
FACE = dict(
    towers=[(24.2, 28, 1.7, 2.4, 0.4, 1), (30.6, 29, 1.0, 1.7, -0.2, 2), (36.6, 31, 1.6, 2.2, -0.4, 3)],
    cols=[],                                # the notches between towers (x, lowest row): open to the sky
    shadow=0.12,                            # the shadowed west face's share of a tower's width
    tower_base=41,
    pedestal=[(13, 47), (17, 43), (21, 40.5), (30, 41), (40, 40.5), (44, 43), (49, 47)],
    left=[(1, 32, 1.5), (7, 35, 1.3), (-5, 27, 2.6)],      # crests: peaks (x, row, half-width)
    right=[(62, 33, 1.4), (56, 35.5, 1.3), (68, 27, 2.6)],
    feet=[(21, 1.2), (43, 1.2)],            # where each wall's inner flank meets the lake, its slope
    spurs=[((1, 32), (6, 47)), ((7, 35), (11, 45)), ((62, 33), (57, 47)), ((56, 35.5), (53, 45))],
    gullies=[((4, 34.5), (8, 41)), ((59.5, 35), (55.5, 41))],
    far=(33, 1.5),                          # the far range: its top row and how much it rolls
    # the glacier's tongue: its top row and its span there, its snout's row, centre and half-width,
    # and how far its upper corners round down
    glacier=dict(top=40, x0=21, x1=40, bottom=44, tip=29.0, tip_hw=2.0, round=0.8),
    fan_hw=11.0,                            # the scree fan's half-width at the shore
    waterline=49,
    condor=dict(c=(4.6, 12.5), r=(0.9, 0.5), shape='face'),
)

ART = dict(
    towers=[(21.0, 3, 3.0, 4.6, 0.8, 1), (31.6, 6, 1.6, 3.3, -0.3, 2), (41.6, 11, 2.8, 4.2, -0.9, 3)],
    cols=[(27.0, 22.0), (36.8, 25.0)],
    shadow=0.27,
    tower_base=37,
    pedestal=[(6, 47), (11, 40), (15, 36.5), (21, 35.5), (32, 36.5), (43, 35.5), (49, 36.5), (53, 40), (58, 47)],
    left=[(2, 21, 1.7), (8, 26, 1.5), (-6, 14, 2.6)],
    right=[(60, 24, 1.6), (54, 30, 1.4), (69, 16, 2.6)],
    feet=[(20, 1.25), (45, 1.25)],
    spurs=[((2, 21), (9, 45)), ((8, 26), (14, 42)), ((60, 24), (53, 45)), ((54, 30), (50, 42))],
    gullies=[((5, 24), (10, 34)), ((57.5, 27), (53.5, 35))],
    far=(27, 2.0),
    glacier=dict(top=35, x0=13, x1=50, bottom=42, tip=27.0, tip_hw=3.5, round=2.0),
    fan_hw=20.0,
    waterline=49,
    condor=dict(c=(52.0, 9.5), r=(3.0, 0.5), shape='art'),
)

CONDOR_SHAPES = {
    # soaring: broad flat wings, dark at their leading and trailing edges, with fingered tips
    # raised at each end (a notch under each), pale bands on the upper wings either side of
    # the dark body, and the white ruff at the neck showing just above the wings
    'face': ["k..R..k",
             "kkwkwkk",
             ".kkkkk."],
    'art': ["k...R...k",
            "kkwwkwwkk",
            ".kkkkkkk."],
}


def poly_y(pts, x):
    """The row of a polyline of (x, y) points at column x (straight between points)."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        lo, hi = min(x0, x1), max(x0, x1)
        if lo <= x <= hi:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return None


# ---- the towers

def tower_rows(L):
    """Each tower's shape: for each row from its tip to the base, its left and right edges and
    its centre, with the granite's blocky edge and a rounded tip."""
    out = []
    base = L['tower_base']
    for (cx, top, wt, wb, lean, seed) in L['towers']:
        rows = {}
        for y in range(top, base + 1):
            t = (y - top) / (base - top)
            half = wt + (wb - wt) * t ** 0.75
            if y - top < 3:
                half *= (0.45, 0.75, 0.92)[y - top]   # a blunt, rounded crown
            half += 1.6 * max(0.0, t - 0.78) / 0.22       # the foot flares into its buttresses
            c = cx + lean * (1 - t) ** 1.5
            jl = 0.55 * (smooth(y * 1.0, seed, 2.5) - 0.5) + (0.35 if noise(seed, y // 3, 7) > 0.8 else 0)
            jr = 0.55 * (smooth(y * 1.0, seed + 9, 2.5) - 0.5) - (0.35 if noise(seed, y // 3, 8) > 0.8 else 0)
            rows[y] = (c - half + jl, c + half + jr, c, half)
        out.append((rows, top, seed))
    return out


def in_rows(rows, x, y):
    r = rows.get(y)
    return r is not None and r[0] <= x + 0.5 <= r[1]


def tower_pixels(L):
    """The towers' pixels with how each faces the light: {(x, y): (lit, u, t, seed)}, lit
    True on the east (right) face, u its place across the tower (-1 left edge .. 1 right edge),
    t its height (0 at the tip .. 1 at the base). The cols between them are filled with the
    towers' shadowed inner walls, and a little snow lies in each."""
    px = {}
    base = L['tower_base']
    towers = tower_rows(L)
    for (rows, top, seed) in towers:
        for y, (xl, xr, c, half) in rows.items():
            t = (y - top) / (base - top)
            # the arete between the two faces: the shadowed west face is about a quarter of the
            # width, never under a pixel, so even a small far tower shows both
            sw = max(0.9, L['shadow'] * (xr - xl) + 0.4 * math.sin(y * 0.45 + seed))
            for x in range(int(math.floor(xl)), int(math.ceil(xr)) + 1):
                if not in_rows(rows, x, y):
                    continue
                u = (x + 0.5 - c) / max(0.6, half)
                px[(x, y)] = (x + 0.5 - xl > sw, u, t, seed)
    # the notches between towers, down from each col's lowest point
    for (mx, cy) in L['cols']:
        for x in range(int(mx) - 6, int(mx) + 7):
            ytop = cy - 1.6 * abs(x + 0.5 - mx)
            for y in range(int(math.ceil(ytop)), base + 1):
                walled = any((x - i, y) in px for i in range(1, 5)) and any((x + i, y) in px for i in range(1, 5))
                if (x, y) not in px and walled:
                    px[(x, y)] = (False, -0.5, (y - cy) / 8.0 + 0.6, 0)
    return px


def tower_colour(x, y, info, warm, art):
    """A tower pixel's colour with the alpenglow at `warm` (0..1): the east face is granite
    washed with red-orange sun, warmest on the high rock; the west face stays cool grey-blue,
    with a faint warm bounce near the arete. Long vertical cracks and a few snowy ledges
    break the faces."""
    lit, u, t, seed = info
    crack = vnoise(x * 4.0 + seed * 7, y * 0.35, 1.0, 21) < (0.2 if art else 0.1)
    ledge = False
    tex = vnoise(x, y, 2.0, 23 + seed) - 0.5
    if lit:
        rock = shade('wp_granite', 6.2 + 1.4 * u + tex - (1.2 if crack else 0))
        glowstep = 5.4 + 2.6 * (1 - t) + 1.0 * u + 1.4 * warm + 0.8 * tex - (1.4 if crack else 0)
        a = (0.6 + 0.35 * warm) * (1.0 - 0.8 * t ** 2.2)          # the sun is on the high rock
        c = mix(rock, shade('wp_alpenglow', glowstep), a)
        if ledge and not crack and t < 0.8:
            c = mix(shade('wp_snow', 8.5), shade('wp_alpenglow', 9.4), 0.35 + 0.25 * warm)   # snow on a ledge
    else:
        # cool blue-grey, a little lighter high up where the sky lights it, cut by long
        # vertical cracks with a pale rib beside each, so the face reads as sculpted granite
        fissure = noise(x, y // 6, 24 + seed) < 0.38 and noise(x, (y + 3) // 6, 25 + seed) < 0.6
        rib = noise(x - 1, y // 6, 24 + seed) < 0.38 and not fissure
        step = 3.3 + 0.6 * (u + 1) + 0.5 * tex + 0.8 * (1 - t) - 0.6 * t
        step += -1.3 if fissure else 0.7 if rib else 0
        c = mix(shade('wp_granite', step), shade('wp_sky', 3.0), 0.38)
        if u > -0.6 and t < 0.6:
            c = mix(c, shade('wp_alpenglow', 3.5), 0.1 * warm)           # warm light bounced across
    return AIR.at(c, 'towers')


# ---- the land below

def far_range(f, L):
    """A far range in the cool haze behind everything, seen only where nothing nearer stands:
    a soft skyline of peaks with snow on their crests, nearly melted into the sky."""
    top, roll = L['far']
    crest = [(3, top - 1, 2.4), (11, top + 1, 2.0), (19, top - 0.5, 2.6), (46, top, 2.2), (53, top - 1.5, 2.0),
             (60, top + 0.5, 2.4)]
    for x in range(N):
        y0 = wk.peaks(x, crest)
        for y in range(int(round(y0)), L['waterline']):
            d = y - y0
            c = shade('wp_granite', 4.2 + 1.2 * (vnoise(x, y, 3.0, 31) - 0.5) + (0.8 if (x % 7) < 3 else 0))
            if d < 2.0 + 2.0 * vnoise(x, 0, 2.0, 32):
                c = shade('wp_snow', 6.0 - 0.5 * d)
            f[(x, y)] = aerial(c, 0.8, FAR_HAZE)


def shoulders(f, L, art):
    """The cirque's walls on either side, near and in shadow: dark granite under a jagged
    crest, streaked down the fall line, with spurs running down from the peaks as ridgelines
    that catch the sky, a snow gully or two, and a cold rim of sky along the crests (the right
    one a touch of the sun). Returns each column's top row, for the lake's dark reflection."""
    wl = L['waterline']
    tops = {}
    for side, crest in (('l', L['left']), ('r', L['right'])):
        sgn = 1 if side == 'l' else -1
        seed = 45 if side == 'l' else 46
        foot, slope = L['feet'][0 if side == 'l' else 1]
        for x in range(N):
            # the crest's peaks, cut by the inner flank that runs down to the lake at `foot`
            top = max(wk.peaks(x, crest), wl - slope * sgn * (foot - x - 0.5))
            if top >= wl:
                continue
            for y in range(int(round(top)), wl):
                d = y - top
                # gullies and ribs running down the fall line, which leans toward the middle
                g = vnoise(x * 1.0 - sgn * 0.2 * y, y * 0.15, 1.7, seed)
                step = 1.8 + 1.5 * (g - 0.5) + 0.5 * (vnoise(x, y, 1.3, seed + 2) - 0.5) - 0.015 * d
                c = mix(shade('wp_granite', step), shade('wp_sky', 2.0), 0.22)
                if g > 0.78 and 1 < d < 2.5 + 2 * vnoise(x, 0, 3.0, seed + 5):
                    c = mix(shade('wp_snow', 3.2 + 2.0 * (g - 0.72) / 0.28), c, 0.35)  # snow in a gully's head
                if d < 1.0:
                    c = mix(c, shade('wp_sky', 4.2), 0.3)
                    if side == 'r' and top < wl - 12:
                        c = mix(c, shade('wp_alpenglow', 5.0), 0.3)
                for (a, b) in L['spurs']:
                    dd = seg_dist(x + 0.5, y + 0.5, a, b)
                    if dd < 0.6:
                        c = mix(c, shade('wp_sky', 3.4), 0.28)           # a ridgeline catching the sky
                    elif dd < 1.7 and (x + 0.5 - (a[0] + b[0]) / 2) * sgn > 0:
                        c = mix(c, shade('wp_granite', 0.6), 0.3)        # the shaded side of the spur
                for (a, b) in L['gullies']:
                    if seg_dist(x + 0.5, y + 0.5, a, b) < 0.7:
                        c = mix(shade('wp_snow', 5.2), shade('wp_sky', 3.0), 0.25)   # a snow gully
                f[(x, y)] = AIR.at(c, 'shoulders')
                tops[x] = min(tops.get(x, 99), y)
    return tops


def seg_dist(px, py, a, b):
    """How far (px, py) is from the segment a-b."""
    (ax, ay), (bx, by) = a, b
    vx, vy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / (vx * vx + vy * vy)))
    return math.hypot(px - ax - t * vx, py - ay - t * vy)


def pedestal(f, L):
    """The dark rock the towers stand on, still in shadow: a ridge that falls away to either
    side, brown-grey, in rough ledges, under the warm granite."""
    pts = L['pedestal']
    for x in range(int(pts[0][0]), int(pts[-1][0]) + 1):
        top = poly_y(pts, x + 0.5)
        if top is None:
            continue
        top += 1.2 * (vnoise(x, 0, 1.6, 47) - 0.5)
        for y in range(int(round(top)), L['waterline']):
            step = 1.9 + 1.2 * (vnoise(x * 0.7 + y * 0.5, y * 1.3, 2.0, 48) - 0.5)
            c = mix(shade('wp_granite', step), shade('wp_bark', 3.0), 0.3)
            f[(x, y)] = AIR.at(c, 'shoulders')


def tongue(L, y):
    """The glacier's centre and half-width at row y: broad under the towers, narrowing and
    curving down to its snout."""
    g = L['glacier']
    sv = (y - g['top']) / (g['bottom'] - g['top'])
    cx = (g['x0'] + g['x1']) / 2 + (g['tip'] - (g['x0'] + g['x1']) / 2) * sv ** 0.8
    hw = (g['x1'] - g['x0']) / 2 + (g['tip_hw'] - (g['x1'] - g['x0']) / 2) * sv ** 0.6
    return cx, hw, sv


def glacier(f, L):
    """The hanging glacier: one smooth tongue of ice curving down from the towers' feet, in
    shadow, white-blue on its rounded back and bluer at its edges, with a faint flow band down
    it and a blue ice cliff at its snout."""
    g = L['glacier']
    for y in range(g['top'], g['bottom'] + 1):
        cx, hw, sv = tongue(L, y)
        if y == g['bottom']:
            hw -= 0.8                                             # the snout rounds off
        for x in range(int(cx - hw - 1), int(cx + hw + 2)):
            u = (x + 0.5 - cx) / hw
            if abs(u) > 1:
                continue
            if y - g['top'] < g['round'] * (0.6 + 0.8 * vnoise(x, 0, 2.5, 57)) * u * u:
                continue                                          # its shoulders round down from the rock
            step = 6.6 - 1.6 * u * u + 0.4 * u - 0.6 * sv
            if abs(u - 0.25) < 0.12:
                step -= 0.4                                       # a flow band
            c = shade('wp_snow', step)
            if abs(u) > 0.78:
                c = mix(c, shade('wp_ice', 4.4), 0.5)             # blue at its edges
            if y >= g['bottom'] - 1 and sv > 0.7:
                c = shade('wp_ice', 3.6 + 1.2 * (1 - abs(u)) + (0.6 if y < g['bottom'] else 0))  # the ice cliff
            f[(x, y)] = AIR.at(mix(c, wk.sky_colour(STOPS, 24), 0.15), 'glacier')


def scree(f, L):
    """The scree and moraine round and below the glacier: grey-brown rubble in soft patches,
    lateral moraines either side of the tongue, then a fan spreading down to the lake, its
    stones lit on top and shaded under, coarser toward us, with a meltwater thread down the
    middle. The glacier is painted over its upper middle."""
    g = L['glacier']
    top = g['top'] + 1
    wl = L['waterline']
    bottom = wl - 2
    c0, h0 = (g['x0'] + g['x1']) / 2, (g['x1'] - g['x0']) / 2 + 2.5
    for y in range(top, bottom):
        sv = (y - top) / max(1, bottom - top)
        cx = c0 + (31.5 - c0) * sv
        hw = h0 + (L['fan_hw'] - h0) * sv
        sc = 1 if sv < 0.5 else 2                                 # stones grow toward us
        for x in range(N):
            u = (x + 0.5 - cx) / hw
            if abs(u) > 1 + 0.2 * (vnoise(x, y, 1.5, 64) - 0.5):
                continue
            if y - top < 2.0 * vnoise(x, 0, 2.0, 67) * abs(u):
                continue                                          # its upper edge is ragged
            step = 4.4 + 0.5 * (1 - abs(u)) + 0.9 * (vnoise(x, y, 1.8, 61) - 0.5)
            if noise(x // sc, y // sc, 66) > 0.8:
                step += 1.3                                       # a stone's lit top
            elif noise(x // sc, (y - 1) // sc, 66) > 0.8:
                step -= 1.0                                       # the shade under it
            if abs(u) > 0.86:
                step -= 0.8                                       # the fan's darker edge
            c = mix(shade('wp_granite', step), shade('wp_sand', 2.4 + 0.25 * step), 0.17)
            if abs(x + 0.5 - (g['tip'] + (31.5 - g['tip']) * sv + 0.6 * math.sin(y * 0.9))) < 0.5 \
                    and y > g['bottom'] and sv < 0.9:
                c = mix(c, shade('wp_glacial', 5.4), 0.55)        # meltwater
            f[(x, y)] = AIR.at(c, 'scree')


def shore_band(f, L):
    """The lake's far shore: a row of pale gravel above a dark wet line at the water's edge."""
    wl = L['waterline']
    for x in range(N):
        f[(x, wl - 2)] = AIR.at(mix(shade('wp_clay', 3.6 + 0.8 * (noise(x, 1, 65) - 0.5)),
                                    shade('wp_granite', 5), 0.4), 'scree')
        f[(x, wl - 1)] = AIR.at(mix(shade('wp_granite', 2.4), shade('wp_glacial', 2.5), 0.3), 'scree')


def lake_colour(x, y, L):
    """The calm lake: milky turquoise glacial water, lighter toward the far shore where it holds
    the sky, deeper toward us."""
    wl = L['waterline']
    t = (y - wl) / (N - 1 - wl)
    c = shade('wp_glacial', 7.0 - 3.0 * t ** 0.8)
    c = mix(c, sky_at(x, 30), 0.22 * (1 - t) ** 2)
    return c


def shore(x, y, L):
    """Is (x, y) the near shore's boulders (the bottom corners), not the lake?"""
    left = 56.5 + 0.5 * x + 0.03 * x * x
    right = 57.5 + 0.55 * (N - 1 - x) + 0.03 * (N - 1 - x) ** 2
    lim = min(left, right) - 1.2 * smooth(x * 1.0, 71, 2.0)
    return y >= lim


def near_shore(f, L):
    """Dark boulders in the near corners, in shadow, with a cold rim of sky on their tops."""
    for y in range(L['waterline'], N):
        for x in range(N):
            if shore(x, y, L):
                above = not shore(x, y - 1, L)
                step = 1.8 + 1.2 * (noise(x // 2, y // 2, 72) - 0.5)
                c = shade('wp_granite', 4.4) if above else mix(shade('wp_granite', step), shade('wp_forest', 2), 0.2)
                f[(x, y)] = c


def lake_cells(L):
    return [(x, y) for y in range(L['waterline'], N) for x in range(N) if not shore(x, y, L)]


# ---- the lake's reflection

def lake_reflection(n, L, towers, tops):
    """The lake, frame by frame: calm water that holds the three towers as clear warm vertical
    streaks (strength REFLECT, the whole height of each tower mirrored down the lake), and the
    side mountains only as darker water under them. A thin break crosses it once a loop,
    sliding down the lake: in that row the streaks shift sideways by under a pixel, sampled
    between neighbours, so each pixel shifts once and back. towers: n frames of the towers'
    pixels {(x, y): colour}; tops: each column's mountain top row."""
    wl = L['waterline']
    base = L['glacier']['top']                        # where the towers' visible feet are
    tip = min(t[1] for t in L['towers'])
    depth = N - wl
    scale = (base - tip) / (depth - 1.5)
    cells = lake_cells(L)
    water = {}
    for (x, y) in cells:
        j = y - wl
        c = lake_colour(x, y, L)
        h = wl - tops.get(x, wl)                      # how tall the mountain above is
        dark = 0.32 * smoothstep_(1.0 - j / max(1.0, 0.6 * h + 1)) if h > 2 else 0.0
        water[(x, y)] = mix(c, shade('wp_deepwater', 1.5), dark)
    out = []
    for k in range(n):
        src = towers[k]
        pos = (k / n) * (depth + 6) - 3                # the break's row below the waterline

        def col(xi, y):
            j = y - wl
            sy = int(round(base - 1 - j * scale))
            c = src.get((xi, sy))
            w = water.get((xi, y)) or water.get((min(N - 1, max(0, xi)), y))
            if c is None or w is None:
                return w
            return mix(w, c, REFLECT * (1.0 - 0.3 * j / depth))

        f = {}
        for (x, y) in cells:
            j = y - wl
            br = math.exp(-((j - pos) / 0.7) ** 2)     # the break: one thin row
            dx = 0.85 * br
            x0 = math.floor(x - dx)
            fr = (x - dx) - x0
            a, b = col(x0, y), col(x0 + 1, y)
            c = mix(a or water[(x, y)], b or water[(x, y)], fr)
            f[(x, y)] = mix(c, sky_at(x, 30), 0.12 * br)
        out.append(f)
    return out


def smoothstep_(t):
    return wk.smoothstep(t)


REFLECT = 0.7


# ---- the versions

def paint(v):
    L = ART if v.art else FACE
    n = v.n
    wl = L['waterline']
    wk.sky(v, STOPS, glow_at=SUN_GLOW)

    # painter's order: the far range, then (in front of the towers' feet) the dark rock, the
    # scree, the glacier, the shore and the side mountains; the towers fill only what the far
    # range holds
    far = {}
    far_range(far, L)
    front = {}
    pedestal(front, L)
    scree(front, L)
    glacier(front, L)
    shore_band(front, L)
    tops = shoulders(front, L, v.art)
    near_shore(front, L)
    land = dict(far)
    land.update(front)
    tp = tower_pixels(L)

    # the towers, per frame: warmth reaches the summits first and slides down the faces,
    # one slow swell over the 10 s loop
    def warm(k, info):
        return wk.swell(k, n, offset=0.18 * info[2], width=1.0)

    frames, towers = [], []
    for k in range(n):
        f = dict(land)
        tw = {}
        for (x, y), info in tp.items():
            if (x, y) in front:
                continue                       # the dark rock and the glacier are in front of their feet
            tw[(x, y)] = tower_colour(x, y, info, warm(k, info), v.art)
        f.update(tw)
        frames.append(f)
        towers.append(tw)

    lake = lake_reflection(n, L, towers, tops)
    # a thin mist along the far shore, drifting right
    band = [(x, y) for y in range(wl - 2, wl + 3) for x in range(N)]

    def mist_alpha(x, y):
        d = abs(y + 0.5 - (wl - 0.2))
        a = 0.55 * max(0.0, 1 - d / 3.0) ** 1.3
        return a * (0.5 + 0.5 * smooth(x * 1.0, 81, 9.0))
    mist = wk.mist(n, band, mist_alpha, wavelength=11.0, drift=1, seed=83, width=0.65)

    # the condor: a slow, shallow arc, once a loop
    cd = L['condor']
    path = wk.orbit(n, cd['c'][0], cd['c'][1], cd['r'][0], cd['r'][1], cycles=1, tilt=-0.05)
    shape = CONDOR_SHAPES[cd['shape']]
    bird = wk.glider(n, shape, path, {'k': CONDOR, 'w': CONDOR_PALE, 'R': CONDOR_RUFF}, sky_at,
                     keep=(None if v.art else (lambda x, y: x <= 9)), levels=4)

    out = []
    for k in range(n):
        f = frames[k]
        f.update(lake[k])
        f = wk.lay_veil(f, mist[k], MIST)
        f.update({q: c for q, c in bird[k].items() if q not in f})   # behind nothing: it is in the sky
        out.append(f)
    if not v.art:
        out = [{q: c for q, c in f.items() if v.free(*q)} for f in out]
    wk.press(v, out, 'dawn', role='anim')


if __name__ == '__main__':
    wk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    wk.review(SLUG, face_keys=(0, 10, 20, 30), art_keys=(0, 10, 20, 30))
    wk.crop_view(SLUG, (14, 26, 49, 63), range(0, 40, 8), 'face', scale=8, name='crop-face.png')
    wk.crop_view(SLUG, (10, 0, 63, 40), range(0, 40, 8), 'art', scale=6, name='crop-art.png')
    wk.crop_view(SLUG, (44, 4, 61, 14), range(0, 40, 5), 'art', scale=10, name='crop-condor.png')
