"""dead-valley: Dead Valley, a design of Wild Places (2027-04-25).

The picture. The white clay floor of Deadvlei in the Namib, early in the morning. A camel thorn
that died centuries ago and never rotted stands close to us, black and twisted, branching low
and wide. Smaller ones stand further back. Behind them rises one huge dune of burnt orange: a
knife-edged crest comes down its face in a long S, the side toward the sun orange, the other
deep plum. A second dune stands behind it, under a deep, clear blue sky. The sun is low on
the left, so the trees' blue shadows run long to the right over the clay. Far off, one oryx.

The loop, 48 frames at 200 ms (9.6 s), one story with quiet before and after. The sun climbs:
the line between light and shade slides down the great dune's face (sunlit()), the orange wakes
from dusky red to full glow, the clay whitens, the near tree's rim warms and its shadow shortens
a little. At the height of it a thin veil of sand blows off the crest into the shaded side
and fades (blown()), and the oryx lifts its head. Then the light eases back. Each pixel of the
light and of the sand rises once and falls once.

The face. The clock and date stand on clear sky. The near tree stands on the left with one
branch rising beside the clock, and the dune's summit is at the right edge. The art version
brings the tree closer, to the panel's full height, before the whole dune.

How the trees are drawn. Each is a list of limbs, each limb a crooked line of (x, y, radius)
points; tree_cells() fills them, and the same limbs laid flat along the sun's line give the
shadow (shadow_cells()).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wild_kit as wk  # noqa: E402
from wild_kit import N, mix, rgb, smooth, shade, smoothstep, vnoise  # noqa: E402

SLUG = 'dead-valley'
FRAMES = 48
SPEED = 200
META = {"title": "Dead Valley", "category": "nature",
        "description": "Black dead trees stand on a white clay pan as the morning sun slides down a "
                       "great orange dune. #desert #namibia #pixelart"}

wk.register_ramps({
    # the Namib's sand in the sun: dusky red before the light, burnt orange, gold on an edge
    'wp_namib': wk.make_ramp(['#4A1630', '#7E2832', '#B23E28', '#DE6420', '#F78C2E', '#FFC070', '#FFE6B4'], steps=13),
    # the same sand on the side away from the sun
    'wp_namibshade': wk.make_ramp(['#2E1034', '#4C1A42', '#6C284E', '#8C3C58', '#AA5460'], steps=9),
    # white clay: blue in shadow, cream in the light
    'wp_pan': wk.make_ramp(['#4C5C92', '#8088B0', '#B8B2C0', '#DCD2CC', '#F4ECDC', '#FFFBF0'], steps=11),
})

# The clock and date on a deep sky: warm pale, as Slot Canyon's, the date a little lighter.
TEXT = ('#FFF4DC', '#FFD79A')
SKY = [(0, '#143F86'), (12, '#1C4E9A'), (25, '#2760AC'), (36, '#4A8ACB'), (48, '#8CBCE2'), (63, '#8CBCE2')]
HAZE = '#7C8CC4'            # the air in front of the second dune
SAND = '#FFC98C'            # blown sand with the sun in it, and how far it blows
REACH = 17.0
BARK = '#170C14'
BARK_SOFT = '#3A2630'       # wood turned a little to the light
RIM = ('#70343A', '#FFB874')  # the sun's side of a limb, at rest and at the light's height


def curve(points, t):
    """A smooth curve through (t, value) points (Catmull-Rom), level past its ends."""
    if t <= points[0][0]:
        return points[0][1]
    for i in range(len(points) - 1):
        (t0, a), (t1, b) = points[i], points[i + 1]
        if t <= t1:
            u = (t - t0) / (t1 - t0)
            before = points[i - 1] if i else (2 * t0 - t1, a)
            after = points[i + 2] if i + 2 < len(points) else (2 * t1 - t0, b)
            ma = (b - before[1]) / (t1 - before[0]) * (t1 - t0)
            mb = (after[1] - a) / (after[0] - t0) * (t1 - t0)
            return ((2 * u**3 - 3 * u**2 + 1) * a + (u**3 - 2 * u**2 + u) * ma
                    + (3 * u**2 - 2 * u**3) * b + (u**3 - u**2) * mb)
    return points[-1][1]


# ---- the layouts. skyline: (x, row) of the great dune's top; crest: (row, x) of its knife
# edge from the summit to the clay; behind: the second dune's top.

ART = dict(
    skyline=[(-4, 33), (8, 29), (20, 23), (32, 15), (41, 9), (45, 7.6), (50, 10), (57, 16), (68, 23)],
    crest=[(7, 45.5), (10, 47.5), (14, 48), (19, 45.5), (24, 43.5), (29, 45), (34, 49.5), (39, 56), (43, 64), (47, 74)],
    behind=[(-4, 24), (3, 20.5), (6, 20), (14, 24), (26, 30), (40, 36)],
    behind_crest=[(20, 6), (25, 3), (30, 6), (36, 12)],
    foot=47,
    line=(19.0, 60.0),
    wisps=[(8, 0.8), (11.5, 0.5), (16, 0.6), (19, 1.0), (25.5, 0.75), (30, 0.4)],          # where the light's edge lies on the dune at rest and at its height
    base=(19, 58.5),
    limbs=[
        # the trunk, twisted, with its root flare
        [(19.4, 59.5, 3.0), (19.6, 56, 2.9), (21, 52, 2.7), (19.4, 47, 2.7), (18, 43, 2.5)],
        [(12.5, 61.4, 0.9), (16, 60, 1.4), (18.6, 56, 2.0)], [(27.5, 61, 0.8), (23.5, 59.6, 1.4), (20, 55, 2.0)],
        [(19, 58, 1.8), (20.5, 62.6, 1.0)],
        # the great limb to the right, low and wide
        [(19.4, 47, 2.3), (25, 42, 2.1), (28, 36, 1.8), (35, 33, 1.5), (37, 27, 1.2), (41, 25.4, 1.0)],
        [(35, 33, 1.2), (41, 34.5, 0.9), (44.5, 32, 0.8)],
        [(28, 36, 1.5), (27, 29, 1.3), (31, 23, 1.1), (30, 16, 0.9), (33, 12, 0.8)],
        # the left limb, with an elbow
        [(18, 43, 2.2), (12, 38, 1.9), (10, 31, 1.6), (14, 24, 1.4), (12, 16, 1.1), (16, 9, 0.9), (15, 5, 0.7)],
        [(10, 31, 1.3), (4, 28, 1.1), (2, 21, 0.9), (-2, 18, 0.8)],
        [(14, 24, 1.0), (19.5, 20, 0.9), (20, 15, 0.8)],
        [(27, 29, 1.0), (23.5, 27, 0.8)], [(12, 38, 1.2), (7, 38.6, 0.9), (5.5, 36, 0.7)],
    ],
    small=[(36, 51, 0.75, 0), (61, 52.5, 1.1, 1)],
    oryx=(45, 36),
    cracks=[[(0, 53), (5, 54), (9, 52), (14, 53)], [(5, 54), (7, 59), (3, 63)], [(7, 59), (13, 61)],
            [(27, 51), (34, 52), (41, 54), (50, 52), (57, 53), (63, 51)], [(34, 52), (31, 56), (36, 60), (33, 63)],
            [(50, 52), (53, 57), (49, 62)], [(53, 57), (63, 59)]],
)

FACE = dict(
    skyline=[(-4, 38), (10, 36), (26, 35), (40, 31.6), (50, 29.2), (55, 27.2), (58.5, 22.6), (61, 20.6), (68, 23)],
    crest=[(20, 60.5), (23, 60), (27, 55.5), (30, 51.5), (33, 50), (36, 51.5), (39, 55.5), (42, 61.5), (47, 74)],
    behind=[(-4, 33), (8, 30.4), (17, 28.2), (20, 28.2), (27, 31), (40, 36)],
    behind_crest=[(28, 18.5), (31, 16.5), (35, 20)],
    foot=47,
    line=(31.0, 60.0),
    wisps=[(20.5, 0.8), (24, 0.5), (29.5, 1.0), (33, 0.5)],
    base=(12, 58.5),
    limbs=[
        [(12.2, 59.5, 2.8), (12.5, 56, 2.6), (14, 52, 2.5), (12.4, 47, 2.4), (11, 44, 2.2)],
        [(5.5, 61.4, 0.9), (9, 60, 1.3), (11.6, 56, 1.8)], [(20, 61, 0.8), (16.4, 59.6, 1.3), (13, 55, 1.8)],
        [(12, 58, 1.7), (13.4, 62.4, 0.9)],
        [(12.4, 47, 2.0), (18, 43, 1.8), (21, 38, 1.5), (27, 36, 1.2), (30, 31.5, 1.0), (34, 30.5, 0.8)],
        [(21, 38, 1.2), (20, 33, 1.0), (23, 29.5, 0.8)],
        [(6, 39, 1.1), (1.5, 39.4, 0.8)],
        [(11, 44, 2.0), (6, 39, 1.8), (4, 32, 1.5), (7.4, 25, 1.2), (5, 18, 1.1), (8, 11, 0.9), (6.6, 5, 0.7)],
        [(4, 32, 1.2), (0, 28, 1.0), (-2, 23, 0.8)],
        [(5, 18, 0.9), (1.5, 14, 0.8), (1.6, 9, 0.7)],
    ],
    small=[(33, 51, 0.85, 0), (60.5, 52, 1.0, 1)],
    oryx=(43, 36),
    cracks=[[(0, 53), (5, 54)], [(5, 54), (3, 59), (6, 63)],
            [(20, 51), (28, 52), (36, 54), (46, 52), (54, 53), (63, 51)], [(28, 52), (25, 56), (31, 60), (28, 63)],
            [(46, 52), (50, 57), (45, 62)], [(50, 57), (63, 59)]],
)

# The smaller trees, further off: limbs from their foot at (0, 0), for a scale of 1.
SMALL = [
    [[(0, 0, 1.6), (1, -4, 1.3), (-1, -8, 1.1), (1.6, -12.4, 0.9), (0.8, -17, 0.8)],
     [(-1, -8, 1.0), (-4.6, -8.6, 0.9), (-7.6, -11.4, 0.8)], [(1.6, -12.4, 0.9), (5, -13.4, 0.8), (6.6, -16, 0.8)],
     [(1, -4, 1.0), (4, -5.4, 0.8)]],
    [[(0, 0, 1.4), (0.6, -5, 1.1), (-1.4, -9, 0.9), (-0.4, -13, 0.8), (-2.6, -16.5, 0.7)],
     [(0.6, -5, 0.9), (4, -8, 0.8)], [(-1.4, -9, 0.8), (-4, -10.4, 0.7)]],
]


# ---- light

def sun(k):
    """How far the morning has come at frame k, 0 (resting) .. 1: quiet, a slow rise, a hold,
    a slow ease back, quiet."""
    return smoothstep((k - 3) / 17.0) * (1 - smoothstep((k - 29) / 17.0))


def sunlit(L, x, y, s):
    """How much of the sun a place on the dune's sunny side has, 0..1: full above the line,
    which slides down the face as s rises, soft across a few rows."""
    a, b = L['line']
    row = a + (b - a) * s + 0.16 * (x - 24) + 2.0 * math.sin(x * 0.13 + 0.8)
    return smoothstep((row - y) / 6.0 + 0.5)


def half(x):
    return math.floor(x * 2 + 0.5) / 2


def dune(L, x, y):
    """What the great dune is at (x, y): None (not there), or (sunny side?, distance from the
    crest, depth below the skyline)."""
    top = curve(L['skyline'], x + 0.5)
    if y + 0.5 < top or y >= foot_row(L, x):
        return None
    edge = curve(L['crest'], y + 0.5)
    return x + 0.5 < edge, abs(x + 0.5 - edge), y + 0.5 - top


def dune_colour(L, x, y, s, what):
    sunny, d, deep = what
    sweep = math.sin((d * 0.42 + y * 0.55 + 1.5 * smooth(x * 0.5 + 9, 7, 6.0)) * 0.62)
    if sunny:
        lit = sunlit(L, x, y, s)
        full = 6.5 + 1.1 * s + 1.9 * math.exp(-d / 2.2) + 0.55 * sweep - 0.5 * smoothstep(d / 40.0)
        dusk = 2.9 + 0.7 * s + 0.5 * math.exp(-d / 2.5) + 0.3 * sweep
        return shade('wp_namib', half(dusk + (full - dusk) * lit))
    step = 2.5 + 0.5 * s + 1.3 * smoothstep((y - 24) / 24.0) + 0.35 * sweep - 0.9 * math.exp(-d / 2.5)
    return shade('wp_namibshade', half(step))


def back_dune(L, x, y, s):
    """The second dune's colour, its own crest dividing sun from shade, seen through more air."""
    if y + 0.5 < curve(L['behind'], x + 0.5):
        return None
    if x + 0.5 < curve(L['behind_crest'], y + 0.5):
        return mix(shade('wp_namib', half(4.4 + 1.8 * s)), HAZE, 0.30)
    return mix(shade('wp_namibshade', half(3.5 + 0.5 * s)), HAZE, 0.30)


def foot_row(L, x):
    """Where the sand meets the clay: low lobes along a nearly level line."""
    return L['foot'] + (1 if smooth(x * 0.5 + 4, 23, 5.0) > 0.5 else 0)


# ---- blown sand

def blown(L, k, x, y, what):
    """The veil of sand off the crest at frame k, 0..1: streaks (the layout's wisps: the row each
    starts at and its strength) in a faint haze leave the knife edge and drift away over the shaded side and the sky beyond, rising a little and
    thinning as they go. The further from the crest, the later; each pixel thickens once and
    thins once."""
    top = L['crest'][0][0]
    d = x + 0.5 - curve(L['crest'], max(top, y + 0.5))
    if d <= 0 or d > REACH or (what is None and curve(L['skyline'], x + 0.5) - y > 5):
        return 0.0
    most = 0.0
    for i, (row, strength) in enumerate(L['wisps']):
        along = y + 0.5 + 0.30 * d + 0.5 * math.sin(d * 0.5 + i) - row
        u = (k - 17.5 - 0.6 * d - 1.3 * (i % 3)) / 12.0
        if 0 < u < 1:
            width = 0.9 + 0.07 * d
            body = (strength * math.exp(-(along / width) ** 2) + 0.22 * math.exp(-(along / 3.5) ** 2)) * (1 - d / REACH) ** 0.7
            most = max(most, 0.85 * body * (0.5 - 0.5 * math.cos(2 * math.pi * u)))
    return round(6 * most) / 6


# ---- wood

def fill(limbs, sub=4, size=N):
    """The share of each pixel covered by a set of limbs (lists of (x, y, radius) points)."""
    out = {}
    for limb in limbs:
        for (x0, y0, r0), (x1, y1, r1) in zip(limb, limb[1:]):
            r = max(r0, r1) + 1
            dx, dy = x1 - x0, y1 - y0
            ln = dx * dx + dy * dy or 1e-9
            for y in range(max(0, math.floor(min(y0, y1) - r)), min(size, math.ceil(max(y0, y1) + r) + 1)):
                for x in range(max(0, math.floor(min(x0, x1) - r)), min(size, math.ceil(max(x0, x1) + r) + 1)):
                    bits = 0
                    for j in range(sub):
                        for i in range(sub):
                            px, py = x + (i + 0.5) / sub, y + (j + 0.5) / sub
                            t = max(0.0, min(1.0, ((px - x0) * dx + (py - y0) * dy) / ln))
                            if (px - x0 - t * dx) ** 2 + (py - y0 - t * dy) ** 2 < (r0 + (r1 - r0) * t) ** 2:
                                bits |= 1 << (j * sub + i)
                    if bits:
                        out[(x, y)] = out.get((x, y), 0) | bits
    return {q: bin(b).count('1') / sub ** 2 for q, b in out.items()}


def tree_cells(limbs):
    """A tree's pixels, each with how much of the sun's rim it takes, 0..1: the left edge of a
    limb, strongest on a thick one."""
    wood = {q for q, a in fill(limbs).items() if a >= 0.5}
    out = {}
    for (x, y) in wood:
        wide = 1
        while (x + wide, y) in wood:
            wide += 1
        edge = (x - 1, y) not in wood
        out[(x, y)] = 0.0 if not edge or wide < 2 else 0.6 if wide == 2 else 1.0
    return out


def shadow_cells(limbs, base, length, spread=0.26, least=1.05):
    """The tree laid flat on the clay away from the sun: {(x, y): share covered}."""
    bx, by = base
    flat = []
    for limb in limbs:
        thick = [p for p in limb if p[2] >= least]         # the thin ends are lost in the sky's light
        flat.append([(bx + (by - y) * length + (x - bx) * 0.35, by + 1 + (x - bx) * spread, max(0.6, r * 0.75))
                     for x, y, r in thick])
    return fill(flat)


# ---- the oryx, facing left: g its grey-fawn coat, w white, k black, b its dark flank

ORYX = {
    'low':  ["...........",
             "...........",
             "...........",
             ".......k.k.",
             "......k.k..",
             ".....k.k...",
             "..wgk.k....",
             "wwkgggggg..",
             "...ggggggg.",
             "...gbbbbggk",
             "...wwwwwg.k",
             "...kg..kg..",
             "...kg..kg.."],
    'half': ["...........",
             "...........",
             "......k.k..",
             ".....k.k...",
             "....k.k....",
             "...k.k.....",
             "..wgg......",
             "wwkgggggg..",
             "...ggggggg.",
             "...gbbbbggk",
             "...wwwwwg.k",
             "...kg..kg..",
             "...kg..kg.."],
    'up':   [".....k.k...",
             "....k.k....",
             "....k.k....",
             "...k.k.....",
             "...k.k.....",
             "..wgg......",
             "wwkgg......",
             "...gggggg..",
             "...ggggggg.",
             "...gbbbbggk",
             "...wwwwwg.k",
             "...kg..kg..",
             "...kg..kg.."],
}
COAT = {'b': ('#4A343C', '#6A4A48'), 'g': ('#9A8288', '#D2B8A8'), 'w': ('#D8CCCC', '#FFF8EC'), 'k': ('#1E1018', '#1E1018')}


def pose(k):
    return 'up' if 20 <= k < 36 else 'half' if 18 <= k < 20 or 36 <= k < 38 else 'low'


# ---- the picture

def luma(c):
    r, g, b = rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


def calm(frames, cells, step=6):
    """Where a pixel of `cells` would turn lighter, darker and lighter again (or the other way) in
    three frames running, by `step` luma or more each time, the frame between takes the colour of
    the one before it: the shadow's thin ends as they draw in. Returns how many it held."""
    n, held = len(frames), 0
    for p in cells:
        for _ in range(12):
            lum = [luma(f[p]) for f in frames]
            turn = [lum[(k + 1) % n] - lum[k] for k in range(n)]
            bad = [k for k in range(n) if min(abs(turn[k]), abs(turn[(k + 1) % n])) >= step
                   and turn[k] * turn[(k + 1) % n] < 0]
            if not bad:
                break
            frames[(bad[0] + 1) % n][p] = frames[bad[0]][p]
            held += 1
    return held


def compose(L, parts, k):
    s = sun(k)
    f = {}
    foot = L['foot']
    shadow = shadow_cells(L['limbs'], L['base'], 0.82 - 0.14 * s)
    for (q, what) in parts['dune'].items():
        x, y = q
        if y >= foot_row(L, x):
            near = (y - foot) / (N - 1 - foot)
            step = 6.0 + 2.0 * s + 0.9 * near + parts['patch'][q]
            dark = min(1.0, shadow.get(q, 0))
            dark = max(dark, parts['small_shadow'].get(q, 0))
            step = step - (step - 1.0 - 0.6 * s) * dark
            c = shade('wp_pan', half(step) if dark in (0.0, 1.0) else step)
            if q in parts['cracks'] and dark < 0.5:
                c = mix(c, '#8C7C92', parts['cracks'][q])
            f[q] = c
            continue
        c = dune_colour(L, x, y, s, what) if what else back_dune(L, x, y, s) or wk.stops_colour(SKY, y)
        a = parts['veil'][k].get(q, 0)
        f[q] = mix(c, SAND, a) if a > 0.03 else c
    for tree, haze in parts['small']:
        for q, rim in tree.items():
            f[q] = mix(mix(BARK, '#5A2A3C', haze), mix(*RIM, s), 0.55 * rim)
    ox, oy = L['oryx']
    for q in parts['oryx_shadow']:
        f[q] = mix(f[q], '#6C74A4', 0.6)
    wk.sprite(f, ox, oy, ORYX[pose(k)], {ch: mix(*c, s) for ch, c in COAT.items()})
    for q, rim in parts['tree'].items():
        f[q] = mix(BARK, mix(*RIM, s), rim) if rim else parts['grain'].get(q, BARK)
    return f


def prepare(v):
    L = ART if v.art else FACE
    foot = L['foot']
    grid = {(x, y): dune(L, x, y) for y in range(N) for x in range(N)}
    tree = tree_cells(L['limbs'])
    small, low = [], {}
    for (x, y, size, kind) in L['small']:
        limbs = [[(x + a * size, y + b * size, max(0.72, r * size)) for a, b, r in limb] for limb in SMALL[kind]]
        small.append((tree_cells(limbs), 0.16))
        for q, a in shadow_cells(limbs[:1], (x, y - 1.2), 0.8, 0.12, 0.0).items():
            if q[1] >= foot and a >= 0.4:
                low[q] = 0.75
    cracks = {}
    for path in L['cracks']:
        for (x0, y0), (x1, y1) in zip(path, path[1:]):
            for q in wk.line(x0, y0, x1, y1):
                cracks[q] = 0.30 + 0.28 * (q[1] - foot) / (N - foot)
    ox, oy = L['oryx']
    veil = [{q: a for q, w in grid.items() if q[1] < foot and (not w or not w[0])
             and (v.art or not wk.near_calm(*q)) for a in [blown(L, k, *q, w)] if a > 0} for k in range(v.n)]
    grain = {}                                   # the twist of the trunk: a few lines winding up it
    for (x, y) in tree:
        inner = all((x + i, y) in tree for i in (-2, -1, 1))
        if inner and y > L['base'][1] - 15 and math.sin(x * 1.25 + y * 0.5) > 0.62:
            grain[(x, y)] = BARK_SOFT
    return L, dict(dune=grid, tree=tree, grain=grain, small=small, small_shadow=low, cracks=cracks, veil=veil,
                   oryx_shadow=[(x, oy + 13) for x in range(ox + 4, ox + 15) if x < N],
                   patch={q: 0.9 * (vnoise(q[0] * 0.45, q[1] * 1.3, 5.0, 31) - 0.5) for q in grid})


def paint(v):
    L, parts = prepare(v)
    frames = [compose(L, parts, k) for k in range(v.n)]
    held = calm(frames, [(x, y) for y in range(L['foot'] + 3, N) for x in range(N)])
    print('art' if v.art else 'face', 'shadow pixels held:', held)
    for (x, y), c in frames[0].items():          # the backdrop fills the panel: behind the clock it is the sky
        v.back.put(x, y, wk.C(c))
    if not v.art:
        taken = [q for q in parts['tree'] if not v.free(*q)]
        assert not taken, f"the tree enters the clock's space: {taken[:6]}"
        frames = [{q: c for q, c in f.items() if v.free(*q)} for f in frames]
    wk.press(v, frames, 'light', role='anim')


if __name__ == '__main__':
    _, problems, code = wk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, text=TEXT,
                                 background={"gradient": [SKY[0][1], SKY[2][1]]},
                                 skies={"the deep morning sky": SKY})
    KEYS = (0, 12, 25, 38)
    wk.review(SLUG, face_keys=KEYS, art_keys=KEYS)
    wk.panel_view(SLUG, 25, 'panel-peak.png')
    wk.crop_view(SLUG, (34, 17, 63, 52), range(14, 38, 4), 'face', scale=6, name='crop-face.png')
    wk.crop_view(SLUG, (34, 5, 63, 52), range(14, 38, 4), 'art', scale=6, name='crop-art.png')
    wk.finish(problems, code)
