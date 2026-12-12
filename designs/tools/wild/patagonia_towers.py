"""patagonia-towers: Patagonia, the first design of Wild Places (2027-04-04).

The picture. Three sheer granite towers stand side by side at sunrise, drawn from their
shapes: a broad left tower, the tallest, a slender middle one and a stubbier right one,
parted by deep notches. The first sun comes low from the right and catches only the high
rock: their east faces glow red-orange (alpenglow), their left sides stay cool grey-blue,
and the dark rock under them is still in shadow. A hanging glacier drapes their feet, its
ice cliff blue, over a pale grey scree slope that runs down to a small milky-turquoise
glacial lake. Dark shoulders of the massif frame them on both sides, with a hazed far
range showing between. The sky is a clean dawn gradient, pale blue over lilac and peach,
with the sun's warmth low on the right. A condor circles on the air.

The loop, 20 frames at 200 ms (4 s), calm and seamless. The alpenglow warms and settles
once a loop, the warmth reaching the summits first and sliding down the faces
(wild_kit.swell: one rise and one fall at each pixel, never a blink). The lake holds a
soft reflection of the towers, warming with them, that wavers in slow bands
(wild_kit.reflection). A thin mist drifts rightward along the lake's far edge
(wild_kit.mist). The condor glides round a slow ellipse at sub-pixel places
(wild_kit.glider). Nothing else moves.

The face. The clock and date sit on the dawn sky over x 12-52, y 4-24. The towers stand
small and far off in the middle, their tips at rows 29-32, so the lake below is larger;
the massif's shoulders rise in the side columns, and the condor circles in the left
column. The art version shows the towers tall, filling the panel from row 3 down to the
glacier, with the condor circling beside the right tower.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wild_kit as wk  # noqa: E402
from wild_kit import N, mix, noise, smooth, hexof, shade, aerial, vnoise  # noqa: E402

SLUG = 'patagonia-towers'
FRAMES = 20
SPEED = 200
META = {"title": "Patagonia", "category": "nature",
        "description": "Three granite towers glow red in the first sun above a hanging glacier and a "
                       "turquoise glacial lake, as a condor circles. #patagonia #mountains #pixelart"}

STOPS = wk.SKY_SUNRISE
SUN_GLOW = (74, 44, 34, '#FFE6B8')          # the sun's warmth, low on the right, off the panel
MIST = '#F6E6E2'                            # dawn mist, a little rosy
CONDOR = '#262230'
CONDOR_WING = '#3A3440'                     # the pale band along a condor's wing, in shadow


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
    left=[(1, 29, 1.6), (6, 31, 1.4), (-6, 22, 3.0)],      # crests: peaks (x, row, half-width)
    right=[(61, 30, 1.4), (56, 32.5, 1.5), (69, 22, 3.0)],
    feet=[(22, 1.15), (42, 1.15)],          # where each wall's inner flank meets the lake, its slope
    far=(33, 1.5),                          # the far range: its top row and how much it rolls
    glacier=[(24, 41.2, 4.0, 2.2), (34.5, 41.4, 3.6, 2.0)],   # lobes: (centre x, top row, half-width, depth)
    scree_top=42,
    waterline=49,
    condor=dict(c=(5.2, 12.0), r=(1.3, 0.6), shape='face'),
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
    far=(27, 2.0),
    glacier=[(16, 35.5, 6.0, 4.5), (29.5, 36.0, 5.5, 4.0), (42.5, 35.5, 6.5, 4.8)],
    scree_top=37,
    waterline=49,
    condor=dict(c=(53.5, 9.0), r=(2.4, 0.7), shape='art'),
)

CONDOR_SHAPES = {
    # seen gliding: long flat wings with their tips a little raised, a heavy body
    'face': ["k...k",
             ".kKk."],
    'art': ["k.....k",
            ".kkKkk."],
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
        step = 2.4 + 0.9 * (u + 1) + 0.9 * tex - (0.7 if crack else 0) - 0.5 * t
        c = mix(shade('wp_granite', step), shade('wp_sky', 2.4), 0.25)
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
    crest, streaked down the fall line by gullies, with thin threads of snow in the upper
    gullies; the crests take a cold rim of sky, the right one a touch of the sun."""
    wl = L['waterline']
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
                if g > 0.72 and 1 < d < 3 + 4 * vnoise(x, 0, 3.0, seed + 5):
                    c = mix(shade('wp_snow', 3.2 + 2.0 * (g - 0.72) / 0.28), c, 0.35)  # snow in a gully's head
                if d < 1.0:
                    c = mix(c, shade('wp_sky', 4.2), 0.3)
                    if side == 'r' and top < wl - 12:
                        c = mix(c, shade('wp_alpenglow', 5.0), 0.3)
                f[(x, y)] = AIR.at(c, 'shoulders')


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


def glacier(f, L):
    """The hanging glacier at the towers' feet, in lobes draped over the dark rock: firn in
    shadow, pale blue, lighter on its upper slope, a few crevasses across it, and a blue ice
    cliff at each lobe's snout with a meltwater thread below."""
    for (cx, top, hw, depth) in L['glacier']:
        for x in range(int(cx - hw - 1), int(cx + hw + 2)):
            e = abs(x + 0.5 - cx) / hw
            if e >= 1:
                continue
            snout = top + depth * (1 - e ** 2) ** 0.6 + 0.7 * (smooth(x * 1.0, 51 + int(cx), 1.6) - 0.5)
            ytop = top + 0.7 * e ** 2 - 0.8 * (smooth(x * 1.0, 52, 2.0) - 0.5)
            for y in range(int(round(ytop)), int(round(snout)) + 1):
                d = snout - y
                if d < 1.0 and depth > 2.5:
                    c = shade('wp_ice', 3.4 + 0.9 * (noise(x, y, 53) > 0.6))        # the ice cliff
                else:
                    c = shade('wp_snow', 4.9 - 0.3 * (y - ytop) - 0.5 * e + 0.6 * (vnoise(x, y, 2.0, 54) - 0.5))
                    c = mix(c, wk.sky_colour(STOPS, 24), 0.25)
                    if noise(x // 2, y, 55) < 0.06 and d > 1.5:
                        c = shade('wp_ice', 3.6)                                   # a crevasse
                f[(x, y)] = AIR.at(c, 'glacier')
            if noise(x, 9, 56) > 0.88 and depth > 2.5:
                s0 = int(round(snout)) + 1
                for y in range(s0, s0 + 3):
                    f[(x, y)] = AIR.at(mix(shade('wp_glacial', 5.6), shade('wp_granite', 4), 0.3 * (y - s0)), 'scree')


def scree(f, L):
    """The scree slope from the glacier to the lake, in shadow: grey stones in soft patches, a
    fan of paler dust and gravel down the middle from under the ice, darker moraine at its
    sides, and a few boulders, bigger toward us."""
    top = L['scree_top']
    wl = L['waterline']
    for y in range(top, wl):
        t = (y - top) / max(1, wl - top)
        for x in range(N):
            fan = max(0.0, 1 - abs(x + 0.5 - 31) / (6 + 16 * t)) ** 0.8
            step = 3.2 + 1.8 * fan + 1.2 * (vnoise(x, y, 1.5 + t, 61) - 0.5) + 0.5 * (noise(x, y, 62) - 0.5)
            c = mix(shade('wp_granite', step), shade('wp_scrub', 3.6), 0.15 * (1 - fan))
            f[(x, y)] = AIR.at(c, 'scree')
    # boulders: a lit top-right, a shadowed body, a dark foot
    rnd = random.Random(63)
    for i in range(6):
        y = rnd.randint(top + 3, wl - 2)
        t = (y - top) / max(1, wl - top)
        x = rnd.randint(16, 46)
        r = 1 if t < 0.5 else 2
        for dy in range(-r + 1, 1):
            for dx in range(-r, r):
                q = (x + dx, y + dy)
                f[q] = AIR.at(shade('wp_granite', 3.0 + (2.2 if dx >= 0 and dy == -r + 1 else 0)), 'scree')
        for dx in range(-r + 1, r):
            f[(x + dx, y + 1)] = AIR.at(shade('wp_granite', 2.2), 'scree')


def lake_colour(x, y, L):
    """The still lake: milky turquoise, paler and bluer toward the far shore where it holds the
    sky, deeper toward us, darker along the near shore."""
    wl = L['waterline']
    t = (y - wl) / (N - 1 - wl)
    c = shade('wp_glacial', 6.6 - 2.2 * t)
    c = mix(c, sky_at(x, 28), 0.18 * (1 - t) ** 2)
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


# ---- the versions

def paint(v):
    L = ART if v.art else FACE
    n = v.n
    wl = L['waterline']
    wk.sky(v, STOPS, glow_at=SUN_GLOW)

    # painter's order: the far range, then (in front of the towers' feet) the pedestal, the
    # scree, the glacier and the shoulders; the towers fill only what the far range holds
    far = {}
    far_range(far, L)
    front = {}
    pedestal(front, L)
    scree(front, L)
    glacier(front, L)
    shoulders(front, L, v.art)
    near_shore(front, L)
    land = dict(far)
    land.update(front)
    tp = tower_pixels(L)

    # the towers, per frame: warmth reaches the summits first and slides down the faces
    def warm(k, info):
        t = info[2]
        return wk.swell(k, n, offset=0.22 * t, width=1.0)

    frames = []
    for k in range(n):
        f = dict(land)
        for (x, y), info in tp.items():
            if (x, y) in front:
                continue                       # the dark rock and the glacier are in front of their feet
            f[(x, y)] = tower_colour(x, y, info, warm(k, info), v.art)
        frames.append(f)

    # the lake: a reflection of everything above, warming with the towers, wavering slowly
    cells = lake_cells(L)
    squash = 0.5 if v.art else 0.55
    refl = wk.reflection(n, [{q: c for q, c in f.items() if q[1] < wl} for f in frames], wl, cells,
                         lambda x, y: lake_colour(x, y, L), strength=0.5, squash=squash,
                         fade=lambda j: max(0.0, 1.0 - j / 30.0) * (0.75 if j == 0 else 1.0),
                         amp=0.55, wavelength=5.0, cycles=1, fallback=sky_at)
    # a thin mist along the far shore, drifting right
    band = [(x, y) for y in range(wl - 2, wl + 3) for x in range(N)]

    def mist_alpha(x, y):
        d = abs(y + 0.5 - (wl - 0.2))
        a = 0.62 * max(0.0, 1 - d / 3.0) ** 1.3
        return a * (0.5 + 0.5 * smooth(x * 1.0, 81, 9.0))
    mist = wk.mist(n, band, mist_alpha, wavelength=11.0, drift=1, seed=83, width=0.65)

    # the condor
    cd = L['condor']
    path = wk.orbit(n, cd['c'][0], cd['c'][1], cd['r'][0], cd['r'][1], cycles=1, tilt=-0.08)
    shape = CONDOR_SHAPES[cd['shape']]
    bird = wk.glider(n, shape, path, {'k': CONDOR, 'K': '#0C0A10', 'w': CONDOR_WING}, sky_at,
                     keep=(None if v.art else (lambda x, y: x <= 9)), levels=4)

    out = []
    for k in range(n):
        f = frames[k]
        f.update(refl[k])
        f = wk.lay_veil(f, mist[k], MIST)
        f.update({q: c for q, c in bird[k].items() if q not in f})   # behind nothing: it is in the sky
        out.append(f)
    if not v.art:
        out = [{q: c for q, c in f.items() if v.free(*q)} for f in out]
    wk.press(v, out, 'dawn', role='anim')


if __name__ == '__main__':
    wk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    wk.review(SLUG, face_keys=(0, 5, 10, 15), art_keys=(0, 5, 10, 15))
    wk.crop_view(SLUG, (14, 26, 49, 63), range(0, 20, 4), 'face', scale=8, name='crop-face.png')
    wk.crop_view(SLUG, (10, 0, 63, 40), range(0, 20, 4), 'art', scale=6, name='crop-art.png')
