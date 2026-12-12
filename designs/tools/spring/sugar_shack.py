"""sugar-shack: Sugar Shack, the Spring Arrives design for 2027-03-23.

The picture. Sap time, late on a mild March afternoon. A small weathered timber sugar house
stands in a clearing, seen from its corner: its gable end, in the shade, has the door standing
open on the amber light of the evaporator's fire; its long side, in the low sun, has a lit
window and a neat stack of split logs. The rusty-red roof still holds a little snow at its
eave, and a raised vent sits along the ridge, where the steam of the boiling sap comes out.
A big old maple stands close to us on the left with a metal bucket hung under its spout, the
lid tipped back; another stands behind the shack with a smaller, closed bucket. Their twigs
carry the first red buds. The last snow lies in patches, blue in the shade, between wet brown
leaves and new grass, and a thin stream of meltwater runs through it, catching the sky.
Behind is the sugar bush: a hill of bare maples, rosy with buds, in the haze.

The loop, 48 frames at 200 ms (9.6 s). One story, once: a bead of sap at the near spout swells
to a fat drop, hangs, falls into the bucket in whole-pixel steps, and lands with a small
glint; then a new bead starts. Before and after it is quiet: the steam rolls off the vent
(each puff moves on to the next one's place in one loop, so a pixel only swells and thins,
over seconds),
a few glints drift down the stream, and the doorway's glow breathes once, by a little.

The face. The clock and date sit on the pastel early-evening sky (SKY_DUSK). The near maple
rises up the left column and the far one up the right; the steam drifts right from the
vent, under row 27, and rises up the right column only.

The art version has a larger shack, the maple's branches reaching over the top of the
picture, the sun's glow low on the right, and the steam rising high across the sky.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spring_kit as sk  # noqa: E402
from spring_kit import N, mix, noise, hexof, smoothstep  # noqa: E402

SLUG = 'sugar-shack'
FRAMES = 48
SPEED = 200
META = {"title": "Sugar Shack", "category": "nature",
        "description": "Steam rolls from a small timber sugar house as the last snow melts, and a drop of "
                       "sap falls into the bucket on an old maple. #spring #cozy #pixelart"}
STOPS = sk.SKY_DUSK

sk.register_ramps({
    # old boards: silvery brown, honey where the low sun is
    'sp_sugar_board': sk.make_ramp(['#1E1822', '#463840', '#7A6258', '#B4906C', '#ECCB98']),
    # a rusty red tin roof
    'sp_sugar_roof':  sk.make_ramp(['#34101A', '#6A2024', '#A83C2C', '#D66A40', '#FFB27A']),
    # old snow: blue in the shade, warm white in the sun
    'sp_sugar_snow':  sk.make_ramp(['#5468A0', '#8298CC', '#B4C4E8', '#E4E6F4', '#FFF8EC']),
    # galvanised tin
    'sp_sugar_tin':   sk.make_ramp(['#2A3044', '#566078', '#8E9AAE', '#C8D0DA', '#FFFDF4']),
    # wet fallen leaves
    'sp_sugar_litter': sk.make_ramp(['#2C1A1C', '#4C2E28', '#7A4A34', '#A87048', '#D8A468']),
    # maple bark: grey-brown, warmer than the kit's plum bark
    'sp_sugar_maple': sk.make_ramp(['#221A22', '#43363A', '#6E5C58', '#A48C7A', '#DEC4A0']),
    # firelight
    'sp_sugar_fire':  sk.make_ramp(['#7A2C10', '#C85A14', '#F59A28', '#FFCB58', '#FFF2B4']),
})

BUD, BUD_LT = '#C4304A', '#EE5C66'
DROP = {'o': '#9ED8F4', 'O': '#DDF4FF', 'W': '#FFFFFF'}
GLINT = '#FFF6DC'


def soft(x, y, s, seed):
    """Smooth noise with features about s pixels across, 0..1."""
    u, v = x / s, y / s
    i, j = math.floor(u), math.floor(v)
    a, b = smoothstep(u - i), smoothstep(v - j)
    g = lambda p, q: noise(p + 40, q + 40, seed)    # noqa: E731
    return ((g(i, j) * (1 - a) + g(i + 1, j) * a) * (1 - b)
            + (g(i, j + 1) * (1 - a) + g(i + 1, j + 1) * a) * b)


# ---- what differs between the two versions

FACE = dict(
    hill=29, ground=48,
    # the shack: gable wall x0..x1, its ridge, eave and floor rows, the long side's right end
    gx0=19, gx1=32, ridge=35, eave=43, floor=54, right=53,
    door=(22, 28, 46), window=(35, 40, 46), logs=(42, 53, 47), vent=(35, 44, 30),
    trunk=[((3.2, 66), 6.6), ((3.4, 56), 5.2), ((3.0, 44), 4.4), ((3.2, 28), 3.9), ((2.6, 14), 3.2), ((1.0, -2), 2.6)],
    limbs=[([(5, 22), (8, 16), (9.4, 8)], 0.9, 0.5), ([(4, 10), (7, 4), (8, -1)], 0.8, 0.5)],
    far=[((59.5, 51), 2.3), ((59.8, 40), 1.8), ((59.5, 24), 1.6), ((60.5, 10), 1.2), ((61, -2), 1.0)],
    farlimbs=[([(59.5, 22), (56.5, 15), (56, 9)], 0.6, 0.4), ([(60, 14), (62.5, 7)], 0.5, 0.4)],
    spout=(7, 35), far_bucket=(57, 42),
    steam=[(43.0, 33.0), (49.0, 32.6), (56.0, 29.0), (59.5, 21.0), (59.0, 10.0), (60.0, 1.0)],
    steam_r=(2.0, 4.0), gap=10.5,
    snow=[(15, 57, 6, 1.9), (56, 54.5, 6.5, 1.7), (39, 62, 8, 2.0), (60, 62, 5, 2.2), (12, 63, 6, 1.6),
          (13, 49.5, 4, 1.1)],
    stream=[(65, 57.5), (54, 58), (44, 57.8), (34, 59.0), (27, 61.2), (22, 65)],
    sun=None,
)

ART = dict(
    hill=30, ground=47,
    gx0=20, gx1=35, ridge=27, eave=37, floor=52, right=55,
    door=(23, 31, 40), window=(38, 44, 41), logs=(46, 55, 41), vent=(36, 47, 21),
    trunk=[((4.0, 66), 7.2), ((4.0, 55), 5.6), ((3.6, 42), 4.7), ((4.0, 28), 4.3), ((4.0, 18), 4.3), ((3.0, 6), 3.0),
           ((1.0, -2), 2.6)],
    limbs=[([(6, 19), (11, 11), (18, 6), (28, 3.5), (37, 4.5)], 1.7, 0.5), ([(15, 8), (19, 11), (25, 12)], 0.7, 0.4),
           ([(21, 5), (26, 0), (30, -2)], 0.7, 0.5), ([(5, 12), (10, 4), (12, -2)], 1.2, 0.6),
           ([(6, 24), (11, 20), (16, 19)], 0.8, 0.4)],
    far=[((60.0, 50), 2.4), ((60.2, 38), 1.9), ((60.0, 22), 1.6), ((61, 8), 1.2), ((61, -2), 1.0)],
    farlimbs=[([(60, 22), (56, 15), (54.5, 8)], 0.7, 0.4), ([(60.5, 12), (63, 5)], 0.5, 0.4)],
    spout=(8, 33), far_bucket=(58, 40),
    steam=[(45.0, 23.0), (47.5, 18.0), (45.0, 11.0), (49.0, 5.0), (52.0, -2.0), (54.0, -10.0)],
    steam_r=(2.4, 6.0), gap=10.0,
    snow=[(15, 57, 7, 2.2), (55, 53.5, 7, 1.7), (40, 61.5, 8, 2.0), (60, 61.5, 5, 2.3), (11, 63, 6, 1.6),
          (15, 49, 4, 1.1)],
    stream=[(65, 56.5), (54, 57), (44, 56.6), (34, 58.4), (27, 61.0), (22, 65)],
    sun=(63, 30, 34, '#FFE9B8'),
)


# ---- behind: the sugar bush on its hill

def hill(f, G):
    """A hill of bare maples in the haze: a rosy fuzz of budding crowns, thin trunks under
    them, snow showing on the slope between."""
    g = G['ground'] + 2
    for x in range(N):
        top = G['hill'] + 1.6 * math.sin(x / 8.0 + 2.2) + 2.6 * soft(x, 0, 4.0, 31) - 1.0
        for y in range(int(round(top)), g):
            d = y - top
            c = mix('#8C5A7C', '#6C4468', min(1, d / 9.0))
            t = soft(x, y, 2.2, 33)
            if d < 1.2:
                c = mix(c, '#D890A0', 0.55)                  # the sun in the topmost twigs
            elif t > 0.62 and d < 8:
                c = mix(c, '#B8708C', 0.6)
            elif t < 0.34:
                c = mix(c, '#513656', 0.5)
            f[(x, y)] = c
        if x % 4 == int(3 * noise(x // 4, 3, 8)):             # a trunk in each four columns
            for y in range(int(top) + 4, g):
                f[(x, y)] = '#49324C'
    for y in range(g - 5, g):
        for x in range(18, N):
            if soft(x, y * 2, 4.0, 35) > 0.42 + 0.07 * (g - 1 - y) and f[(x, y)] != '#49324C':
                f[(x, y)] = mix('#A8A8D4', '#D8C8DC', soft(x, y, 3, 36))


# ---- the ground

def stream_at(G, x, y):
    """(how far outside the stream's edge, in half-widths; how far along it) at a pixel."""
    best = (99, 0)
    run = 0.0
    P = G['stream']
    for (a, b) in zip(P, P[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        t = max(0, min(1, ((x + .5 - a[0]) * dx + (y + .5 - a[1]) * dy) / (L * L)))
        px, py = a[0] + dx * t, a[1] + dy * t
        w = 1.0 + 1.5 * min(1, (run + L * t) / 46.0)
        d = math.hypot((x + .5 - px) * 0.6, y + .5 - py) / w
        best = min(best, (d, run + L * t))
        run += L
    return best


def water(G, x, y):
    d, s = stream_at(G, x, y)
    c = mix('#6E86BE', '#C8B4D0', soft(x, y * 2.5, 5, 51))
    return mix(c, '#46588E', 0.55) if d > 0.62 else c


def ground(f, G):
    """Wet brown leaves, new grass coming through, the last patches of snow, the stream."""
    g0 = G['ground']
    for y in range(g0, N):
        t = (y - g0) / (N - g0)
        for x in range(N):
            green = soft(x, y * 1.8, 6.0, 41) + 0.25 * (soft(x, y, 2.0, 42) - 0.5) + 0.06
            r = noise(x, y, 43)
            if green > 0.5:
                step = 4.6 + 1.6 * (green - 0.5) * 2 + (1.4 if r > 0.8 else -0.9 if r < 0.2 else 0)
                c = hexof('sp_grass', step)
            else:
                step = 4.0 - 0.6 * t + (1.9 if r > 0.84 else 0.9 if r > 0.66 else -1.0 if r < 0.22 else 0)
                c = hexof('sp_sugar_litter', step)
            f[(x, y)] = c
    for i, (cx, cy, rx, ry) in enumerate(G['snow']):
        for y in range(int(cy - ry - 2), min(N, int(cy + ry + 3))):
            for x in range(max(0, int(cx - rx - 2)), min(N, int(cx + rx + 3))):
                u, v = (x + .5 - cx) / rx, (y + .5 - cy) / ry
                e = u * u + v * v + 0.5 * (soft(x, y, 2.5, 60 + i) - 0.5)
                if e < 1.0:
                    step = 8.2 - 2.4 * (v + 0.15) + 1.4 * u      # the sun is low on the right
                    if e > 0.62 and v > 0:
                        step = 2.6                               # its melting edge, in blue shade
                    f[(x, y)] = hexof('sp_sugar_snow', max(2.0, step))
                elif e < 1.3 and v > 0 and (x, y) in f:
                    f[(x, y)] = hexof('sp_sugar_litter', 2.2)    # wet ground under it
    for y in range(g0, N):
        for x in range(N):
            d, s = stream_at(G, x, y)
            if d < 1.0:
                f[(x, y)] = water(G, x, y)
            elif d < 1.45 and noise(x, y, 52) > 0.25:
                f[(x, y)] = mix(f[(x, y)], hexof('sp_sugar_litter', 1.4), 0.5)
    # tufts of new grass along the water, and two early flowers
    for (x, y) in G.get('tufts', [(19, 59), (30, 57), (48, 60), (51, 60), (33, 62), (57, 59)]):
        for (dx, dy, s) in ((0, 0, 5.5), (0, -1, 7.2), (1, 0, 6.4), (-1, 0, 4.6)):
            f[(x + dx, y + dy)] = hexof('sp_leaf', s)


def spill(G, k):
    """The doorway's light at frame k: 0..1, one slow breath a loop, held in four steps."""
    u = 0.5 - 0.5 * math.cos(2 * math.pi * (k + 18) / FRAMES)
    return round(u * 3) / 3


# ---- the shack

LOG = [".oo.", "olLo", "olLo", ".oo."]       # a split log's cut end


def shack(f, G, glow):
    gx0, gx1, rg, ev, fl, rt = (G[a] for a in ('gx0', 'gx1', 'ridge', 'eave', 'floor', 'right'))
    mid = (gx0 + gx1) // 2
    run = ev - rg
    board = lambda s: hexof('sp_sugar_board', s)      # noqa: E731
    # the gable end, in shade: upright boards
    for y in range(rg + 1, fl + 1):
        for x in range(gx0, gx1 + 1):
            if abs(x + 0.5 - (gx0 + gx1 + 1) / 2) > (y - rg) * (gx1 - gx0 + 4) / (2 * run) + 0.6:
                continue
            s = 3.5 + 0.7 * (noise(x, 1, 71) - 0.5)
            if (x - gx0) % 3 == 2:
                s -= 1.1
            if y == fl:
                s -= 1.0
            f[(x, y)] = board(s)
    # the long side, in the low sun: weathered clapboards
    for y in range(ev, fl + 1):
        for x in range(gx1 + 1, rt + 1):
            s = 6.4 + 1.2 * (soft(x, y * 3, 5, 72) - 0.5)
            if (y - ev) % 3 == 0:
                s -= 1.7
            if y <= ev + 1:
                s -= 2.0                                  # the eave's shadow
            if y == fl:
                s = 2.4
            f[(x, y)] = board(s)
    for y in range(ev + 1, fl + 1):
        f[(gx1 + 1, y)] = board(7.8)                      # the corner post, catching the sun
    # the roof: the near slope, a parallelogram from the ridge to the eave
    half = (gx1 - gx0 + 4) / 2.0
    for y in range(rg, ev + 1):
        sh = (y - rg) / run * half
        xl, xr = int(round(mid + 1 + sh)), int(round(rt + 2 - half + sh))
        for x in range(xl, xr + 1):
            u = (x - xl) % 4
            s = 5.7 + 0.8 * (soft(x - sh, y, 3, 73) - 0.5) - 0.1 * (y - rg)
            if u == 3:
                s -= 1.7                                  # a seam between the sheets
            elif u == 0:
                s += 0.9
            if soft(x, y, 2.3, 74) > 0.78:
                s -= 1.0                                  # old rust
            if y == rg:
                s = 8.0
            if y == ev:
                s = 2.6
            f[(x, y)] = hexof('sp_sugar_roof', s)
        # the far slope's edge and the gable's trim
        for d in (0, 1):
            f[(int(round(mid - sh)) - d, y)] = hexof('sp_sugar_roof', 3.4 if d else 1.8)
        f[(xl - 1, y)] = hexof('sp_sugar_roof', 7.4)
        f[(xl - 2, y)] = hexof('sp_sugar_roof', 1.8) if y > rg + 1 else f.get((xl - 2, y), hexof('sp_sugar_roof', 3))
    # the last snow on the roof, sliding down to the eave
    for (a, b, rise) in ((rt - 9, rt + 1, 3.2), (gx1 + 5, gx1 + 9, 1.4)):
        for x in range(a, b + 1):
            u = (x - (a + b) / 2) / ((b - a + 1) / 2)
            h = int(round(rise * math.sqrt(max(0, 1 - u * u)) + 0.4 * noise(x, 2, 75)))
            for j in range(h + 1):
                f[(x, ev - j)] = hexof('sp_sugar_snow', 4.4 if j == 0 else 9.6 if j == h else 7.4)
    # the vent along the ridge: a little house of its own, open at the sides
    vx0, vx1, vy = G['vent']
    for y in range(vy + 2, rg + 2):
        for x in range(vx0, vx1 + 1):
            f[(x, y)] = mix(hexof('sp_sugar_fire', 2.6), board(2.0), 0.62) if (y - vy) % 2 else board(1.2)
            if x in (vx0, vx1) or (x - vx0) * 2 in (vx1 - vx0, vx1 - vx0 + 1):
                f[(x, y)] = board(7.2 if x == vx1 else 5.4)
    for x in range(vx0 - 1, vx1 + 2):
        f[(x, vy + 1)] = hexof('sp_sugar_roof', 4.4)
        if vx0 <= x <= vx1:
            f[(x, vy)] = hexof('sp_sugar_roof', 7.8)
    # the door, open on the firelight; the evaporator a dark shape with its fire below
    dx0, dx1, dy = G['door']
    g = glow
    for y in range(dy, fl + 1):
        for x in range(dx0, dx1 + 1):
            u = (x - (dx0 + dx1) / 2) / (dx1 - dx0)
            s = 7.6 - 3.2 * abs(u) - 1.6 * (y - dy) / (fl - dy) + 0.8 * g
            f[(x, y)] = hexof('sp_sugar_fire', s)
        f[(dx0 - 1, y)] = board(1.6)
        f[(dx1 + 1, y)] = board(5.2)
    for x in range(dx0 - 1, dx1 + 2):
        f[(x, dy - 1)] = board(5.2)
    h = fl - dy
    top = fl - h // 2 + (1 if h > 10 else 0)
    for x in range(dx0 + 1, dx1):
        f[(x, top)] = '#FFE9C4'                              # the pan, steaming hot
        for y in range(top + 1, fl):
            f[(x, y)] = '#4A2420'
    for x in range(dx0 + 2, dx1 - 1):                         # the fire in its grate
        for y in range(top + 2, fl - 1):
            f[(x, y)] = hexof('sp_sugar_fire', 4.4 + 1.2 * g)
    # the window
    wx0, wx1, wy = G['window']
    wh = 4 if h < 10 else 5
    for y in range(wy - 1, wy + wh + 1):
        for x in range(wx0 - 1, wx1 + 2):
            edge = y in (wy - 1, wy + wh) or x in (wx0 - 1, wx1 + 1)
            f[(x, y)] = board(2.4) if edge else hexof('sp_sugar_fire', 7.6 - 0.5 * (y - wy))
    for x in range(wx0 - 1, wx1 + 2):
        f[(x, wy + wh)] = board(8.6)
    m = (wx0 + wx1) // 2
    for y in range(wy, wy + wh):
        f[(m, y)] = board(2.8)
    # split logs, stacked under the eave: pale cut ends
    lx0, lx1, ly = G['logs']
    for y in range(ly, fl + 1):
        for x in range(lx0, lx1 + 1):
            row, j = divmod(fl - y, 4)
            c, i = divmod(x - lx0 + (row % 2) * 2, 4)
            tone = 1.8 * (noise(c, row, 77) - 0.5)
            end = LOG[3 - j][i]                               # round ends; dark shows between
            f[(x, y)] = hexof('sp_wood', {'.': 0.6, 'o': 3.7 + 0.7 * tone, 'L': 9.0 + tone, 'l': 7.4 + tone}[end])
    for x in range(lx0, lx1 + 1):
        if noise(x // 3, 1, 78) > 0.35:
            f[(x, ly - 1)] = hexof('sp_sugar_snow', 7.6)
    # the light on the step and the ground before the door
    mid = (dx0 + dx1) / 2
    for y in range(fl + 1, min(N, fl + 8)):
        t = (y - fl - 1) / 7.0
        for x in range(0, N):
            u = abs(x - mid + 2.5 * t) / ((dx1 - dx0) / 2 + 1.5 + 2.5 * t)
            if u >= 1 or (x, y) not in f:
                continue
            a = (1 - t) ** 1.3 * (1 - u ** 3) * (0.74 + 0.08 * g)
            if stream_at(G, x, y)[0] < 1.0:
                a *= 0.6                                     # the water only catches a little
            else:
                f[(x, y)] = mix(f[(x, y)], hexof('sp_sugar_litter', 4.6 + 2.4 * (noise(x, y, 79) - 0.5)), 0.6 * (1 - t))
            f[(x, y)] = mix(f[(x, y)], '#FFA63C', a)


# ---- the maples

def limb(f, pts, seed, mask, lit=1.0):
    """A trunk or branch through pts, each ((x, y), half-width): maple bark in long plates,
    the low sun on its right side."""
    area = {}
    for (a, ra), (b, rb) in zip(pts, pts[1:]):
        L = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) * 3))
        for i in range(L + 1):
            t = i / L
            cx, cy, r = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, ra + (rb - ra) * t
            for y in range(int(cy - 1), int(cy + 2)) if r > 1.4 else range(int(cy - r - 1), int(cy + r + 2)):
                for x in range(int(cx - r - 1), int(cx + r + 2)):
                    dx, dy = x + .5 - cx, (y + .5 - cy) * (1.6 if r > 1.4 else 1)
                    if math.hypot(dx * (1 if r > 1.4 else 1), dy if r <= 1.4 else 0) <= r + 0.1:
                        u = dx / max(0.8, r) - (0.5 * dy if r <= 1.4 else 0)
                        if (x, y) not in area or abs(u) < abs(area[(x, y)][0]):
                            area[(x, y)] = (u, r)
    for (x, y), (u, r) in area.items():
        if not mask(x, y) or not (0 <= x < N and 0 <= y < N):
            continue
        s = 3.8 + 2.6 * u * lit
        if r > 2.4:
            plate = noise(int(x + 0.7 * math.sin(y / 5.0)), (y + 3 * (x % 3)) // 6, seed)
            s += 1.6 * (plate - 0.5)
            if noise(x, (y + 2 * (x % 4)) // 4, seed + 1) < 0.16:
                s -= 1.6                                  # a furrow
        f[(x, y)] = hexof('sp_sugar_maple', s)


def twigs(f, limbs, mask, seed):
    """Thin branches with short side twigs, and the first red buds at their ends."""
    for (pts, r0, r1) in limbs:
        m = len(pts) - 1
        limb(f, [(p, r0 + (r1 - r0) * i / m) for i, p in enumerate(pts)], seed, mask)
    for q, (pts, r0, r1) in enumerate(limbs):
        for j, (a, b) in enumerate(zip(pts, pts[1:])):
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            for i in range(1, int(L / 3.2) + 1):
                t = i * 3.2 / L
                x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                side = 1 if (i + j + q) % 2 else -1
                nx, ny = -(b[1] - a[1]) / L * side, (b[0] - a[0]) / L * side
                ex, ey = x + nx * 2.4 + (b[0] - a[0]) / L * 1.2, y + ny * 2.4 + (b[1] - a[1]) / L * 1.2
                for p in sk.line(x, y, ex, ey)[1:]:
                    if mask(*p):
                        f[p] = hexof('sp_sugar_maple', 3.0)
                e = (int(round(ex)), int(round(ey)))
                for p, c in ((e, BUD), ((e[0], e[1] - 1), BUD_LT)):
                    if mask(*p):
                        f[p] = c
        e = (int(pts[-1][0]), int(pts[-1][1]))
        for p, c in ((e, BUD), ((e[0] + 1, e[1]), BUD_LT)):
            if mask(*p):
                f[p] = c


def far_bucket(f, x, y):
    """The closed bucket on the maple behind the shack: spout, peaked lid, pail."""
    rows = ["..LL..", ".LLLL.", "dmmlHm", "dmmlHm", ".kkkk.", ".mmlH.", ".dmml."]
    tin = {'L': 9.0, 'l': 7.4, 'H': 9.6, 'm': 5.4, 'd': 3.4, 'k': 3.6}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in tin and x + i < N:
                f[(x + i, y + j)] = hexof('sp_sugar_tin', tin[ch])


# the near bucket: 9 wide, an open rim, two hoops, the sun down its right side
PAIL = [".LLLLLLL.",
        "LiiiiiiiH",
        "LssssssSH",
        "mLLLLLLLH",
        "dmmmmllHl",
        "kddddmmmm",
        ".dmmmllH.",
        ".dmmmllH.",
        ".kdddmmm.",
        "..dmmll.."]


def spout(f, G):
    """The near spout: a tin tube out of the bark, turned down at its tip, with the bucket's
    hook; returns where a drop hangs (its top middle pixel)."""
    x, y = G['spout']
    t = lambda s: hexof('sp_sugar_tin', s)       # noqa: E731
    f[(x - 1, y)] = f[(x - 1, y + 1)] = hexof('sp_sugar_maple', 0.6)
    for i in range(0, 6):
        f[(x + i, y)] = t(9.2)
        f[(x + i, y + 1)] = t(4.6)
    f[(x + 4, y + 2)] = t(6.0)
    f[(x + 5, y + 2)] = t(7.4)
    f[(x + 5, y)] = t(10)
    return x + 5, y + 3


def pail(f, G):
    """The near bucket under its spout, its lid tipped back against the trunk."""
    x, y = G['spout'][0] + 1, G['spout'][1] + 12
    tin = {'L': 9.2, 'H': 10, 'l': 7.4, 'm': 5.6, 'd': 4.0, 'k': 2.6, 'i': 1.4, 's': 3.2, 'S': 4.6}
    for i in range(2, 11):                                 # the hook's wire
        f[(x, y - i + 1)] = hexof('sp_sugar_tin', 2.2)
    for j in range(7):                                     # the lid, open
        for i in range(3):
            f[(x - 2 - j // 2 + i - 1, y - 1 - j)] = hexof('sp_sugar_tin', (3.0, 5.2, 7.6)[i])
    for j, row in enumerate(PAIL):
        for i, ch in enumerate(row):
            if ch in tin:
                f[(x + i, y + j)] = hexof('sp_sugar_tin', tin[ch])
    return x, y


# ---- the story: one drop of sap

# a bead, then fuller and fuller; the last is the drop that falls
BEADS = [["O"],
         [".O.", ".O."],
         ["oOo", ".O."],
         ["oOo", "oWo", ".o."],
         [".O.", "OWO", "WWO", "oOo"]]
HANG = [(0, 0), (6, 1), (10, 2), (14, 3), (18, 4)]         # from this frame, that bead
FALL = [(23, 1), (24, 2), (25, 4), (26, 6), (27, 8)]       # the drop's rows below the spout
LAND = 28
NEXT = 42                                                  # a new bead gathers


def drop(f, at, px, py, k):
    """The sap at frame k: the bead at the spout, the fall, or the glint as it lands."""
    x, y = at
    shape, dy = None, 0
    if k < FALL[0][0]:
        shape = [b for (a, b) in HANG if a <= k][-1]
    elif k < LAND:
        shape, dy = 4, dict(FALL)[k]
    elif k >= NEXT:
        shape = 0
    if shape is not None:
        rows = BEADS[shape]
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in DROP:
                    q = (x - len(row) // 2 + i, y + dy + j)
                    if q[1] <= py + 2:                     # past the rim it is in the bucket
                        f[q] = DROP[ch]
    c = px + 4
    a = {0: 1.0, 1: 1.0, 2: .75, 3: .75, 4: .45, 5: .45, 6: .2}.get(k - LAND)
    if a is not None:
        wide = 1 if k - LAND < 2 else 2 if k - LAND < 4 else 3
        for i in range(-wide, wide + 1):
            for q in ((c + i, py + 2), (c + i, py + 1)) if abs(i) < wide else ((c + i, py + 2),):
                f[q] = mix(f[q], '#FFFFFF' if q[1] == py + 2 else '#BFE6FA', a)
        for (dx, dy) in ((-2, -2), (2, -2)) if k - LAND in (0, 1) else \
                ((-3, -3), (3, -3)) if k - LAND in (2, 3) else ():
            q = (c + dx, py + dy + 1)
            f[q] = mix(f[q], '#E8F8FF', a)


# ---- the steam

def along(P, s):
    for (a, b) in zip(P, P[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if s <= L or b is P[-1]:
            t = s / L
            return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        s -= L


LOBES = [(0, 0, 1.0), (-0.75, 0.35, 0.7), (0.8, 0.25, 0.72), (0.2, -0.7, 0.66)]


def steam(G, art, k):
    """The steam at frame k: {pixel: (cover, light)}. Puffs stand `gap` apart along the path
    and each moves to the next one's place in a loop, growing and thinning as it goes."""
    P, gap = G['steam'], G['gap']
    total = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(P, P[1:]))
    out = {}
    for j in range(2 * int(total / gap) + 3):
        s = (j / 2 - 0.5 + k / FRAMES) * gap
        if not 0 < s < total:
            continue
        u = s / total
        cx, cy = along(P, s)
        r = G['steam_r'][0] + (G['steam_r'][1] - G['steam_r'][0]) * min(1, u * 1.5)
        r *= (0.72, 1.0)[j % 2]                               # a small puff trails each big one
        env = min(1, s / 2.0) * (1 - smoothstep((u - 0.45) / 0.55)) * 0.95
        for y in range(int(cy - 2 * r), int(cy + 2 * r) + 1):
            for x in range(int(cx - 2 * r), int(cx + 2 * r) + 1):
                if not (0 <= x < N and 0 <= y < N) or (not art and sk.near_calm(x, y)):
                    continue
                w = 0.0
                for (lx, ly, lr) in LOBES:
                    d = math.hypot(x + .5 - cx - lx * r, y + .5 - cy - ly * r) / (lr * r)
                    w = max(w, min(1, (1.08 - d) * 2.2))
                if w <= 0:
                    continue
                light = max(0, min(1, 0.55 + 0.35 * ((x + .5 - cx) - (y + .5 - cy)) / r))
                a = w * env
                o = out.get((x, y), (0, 0))
                out[(x, y)] = (1 - (1 - a) * (1 - o[0]), max(light, o[1]) if o[0] else light)
    return out


def held(seq, levels):
    """A looping series printed in `levels` steps that hold: it is smoothed over five frames,
    and a step is left only when the series is well past it, so it never flips back and forth."""
    n = len(seq)
    sm = [sum(seq[(k + d) % n] for d in range(-2, 3)) / 5 * levels for k in range(n)]
    cur, out = round(sm[0]), [0] * n
    for k in range(2 * n):                                # twice round, so the seam holds too
        if abs(sm[k % n] - cur) > 0.8:
            cur = round(sm[k % n])
        out[k % n] = cur / levels
    return out


def steam_frames(G, art, n):
    """n frames of {pixel: (cover, light)}, each pixel's cover and light in held steps."""
    raw = [steam(G, art, k) for k in range(n)]
    out = [dict() for _ in range(n)]
    for q in set().union(*raw):
        cover = held([f.get(q, (0, 0))[0] for f in raw], 6)
        mean = sum(f[q][0] * f[q][1] for f in raw if q in f) / max(1e-6, sum(f[q][0] for f in raw if q in f))
        light = held([f[q][0] * f[q][1] + (1 - f[q][0]) * mean if q in f else mean for f in raw], 3)
        for k in range(n):
            if cover[k] > 0:
                out[k][q] = (cover[k], light[k])
    return out


# ---- the versions

def paint(v):
    G = ART if v.art else FACE
    sk.sky(v, STOPS, glow_at=G['sun'])
    mask = (lambda x, y: True) if v.art else (lambda x, y: y >= 26 or x <= 10 or x >= 54)
    back = {}
    hill(back, G)
    ground(back, G)
    limb(back, G['far'], 85, mask)
    twigs(back, G['farlimbs'], mask, 86)
    far_bucket(back, *G['far_bucket'])
    streams = [(x, y) for y in range(G['ground'], N) for x in range(N) if back.get((x, y)) == water(G, x, y)
               and stream_at(G, x, y)[0] < 0.75]
    puffs = steam_frames(G, v.art, v.n)
    frames = []
    for k in range(v.n):
        f = dict(back)
        for (x, y) in streams:
            d, s = stream_at(G, x, y)
            if noise((x + 2 * y) // 3, y, 91) < 0.42:
                u = (k / FRAMES - s / 24.0 - 0.3 * noise(0, y, 92)) % 1.0     # 24 px of stream a loop
                w = max(0.0, 1 - abs(u - 0.5) / 0.17)
                f[(x, y)] = mix(f[(x, y)], GLINT, 0.85 * round(w * 4) / 4)
        shack(f, G, spill(G, k))
        for q, (a, light) in puffs[k].items():
            f[q] = mix(f.get(q) or v.back.get(*q)[1], mix('#D8C4DC', '#FFF9F0', light), a)
        limb(f, G['trunk'], 81, mask)
        twigs(f, G['limbs'], mask, 82)
        at = spout(f, G)
        px, py = pail(f, G)
        drop(f, at, px, py, k)
        frames.append({p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N})
    sk.press(v, frames, 'shack')


if __name__ == '__main__':
    _, problems, code = sk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=tuple(DROP.values()))
    sk.review(SLUG, face_keys=(0, 20, 26, 29), art_keys=(0, 20, 26, 29))
    for ver, box in (('face', (0, 30, 23, 61)), ('art', (0, 28, 23, 59))):
        sk.crop_view(SLUG, box, (0, 8, 12, 16, 20, 23, 24, 25, 26, 27, 28, 30, 32, 44), ver, scale=6,
                     name=f'crop-drop-{ver}.png')
        sk.key_frames(SLUG, range(FRAMES), ver, scale=2, name=f'all-{ver}.png')
    sk.finish(problems, code)
