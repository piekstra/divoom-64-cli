import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coasts_kit import (CoastBuilder, Canvas, layer, anim_layer, vgrad, ramp, mix, noise, smooth, TAU)  # noqa: E402

b = CoastBuilder('tide-pools')
HORIZON, SHELF = 32, 40          # first sea row, the shelf's far edge

# ---- morning sky: clear blue overhead, warm at the horizon
SKY = [(0, '#224A8A'), (0.7, '#3E6EAC'), (0.88, '#A0BCDC'), (1, '#F2DAC0')]
sky = Canvas()
vgrad(sky, 0, HORIZON - 1, SKY)
for y in range(HORIZON, SHELF + 4):          # under the sea, so the sky is a backdrop
    sky.hline_c(0, 63, y, SKY[-1][1])
b.add(layer(sky), 'bg', sky=True)

# ---- art version: two soft morning clouds warmed underneath, and a gull gliding over
def morning_cloud(cv, x0, x1, y0, ph):
    for x in range(x0, x1 + 1):
        t = (x - x0) / (x1 - x0)
        th = math.sin(math.pi * t) * (0.85 + 0.3 * smooth(x, ph, 2.5))
        if th > 0.12:
            cv.put(x, y0, '#C8D6EA')
        if th > 0.3:
            cv.put(x, y0 + 1, '#E8D0C4' if th > 0.55 else '#B8C4DC')
        if th > 0.55:
            cv.put(x, y0 - 1, '#E2EAF4')
        if th > 0.85:
            cv.put(x, y0 - 2, '#D4E0EE')


mclouds = Canvas()
morning_cloud(mclouds, 14, 33, 9, 1)
morning_cloud(mclouds, 36, 51, 17, 2)
b.art(layer(mclouds), 'deco')
GULL = {'t': '#2A2E3A', 'w': '#C8CED8', 'b': '#F4F6F8'}


def art_gull(cv, k, u):
    dy = int(round(0.7 * math.sin(TAU * u)))
    lift = math.sin(TAU * (2 * u)) > 0.3
    art = ["t.......t", ".ww...ww.", "...wbw..."] if lift else [".ww...ww.", "t..wbw..t"]
    cv.stamp(art, 34, 7 + dy - len(art) + 2, GULL)


b.art(anim_layer(art_gull), 'anim')

# ---- the sea beyond the rocks
sea = Canvas()
for y in range(HORIZON, SHELF + 2):
    t = (y - HORIZON) / (SHELF + 1 - HORIZON)
    base = ramp([(0, '#5E8EB8'), (0.3, '#3E78A8'), (1, '#2E6A98')], t)
    for x in range(64):
        c = base
        v = smooth(x, y * 7, 3.0)
        if v > 0.75:
            c = mix(base, '#A8C8E0', 0.4)
        sea.put(x, y, c)
b.add(layer(sea), 'bg')


# ---- surf breaking far behind, rolling in on the outer rocks
def surf(cv, k, u):
    for i in range(2):
        p = (u + 0.5 * i) % 1.0
        y = 34 + int(p * 6)
        bright = math.sin(math.pi * p)
        for x in range(64):
            v = smooth(x + 7 * i, 60 + i, 4.0)
            if v > 0.55 - 0.25 * bright:
                c = '#EEF4F6' if bright > 0.6 and v > 0.6 else '#BCD4E4' if bright > 0.3 else '#8EB4D0'
                cv.put(x, y, c)
                if p > 0.6 and noise(x, i, k // 2) > 0.6:
                    cv.put(x, y - 1, '#8EB4D0')


b.add(anim_layer(surf), 'anim')

# ---- the rock shelf: rounded lumps, lit from the morning sky, wet and dark below
R = {'base': '#3A322C', 'body': '#54463A', 'lit': '#6E5C4A', 'rim': '#8E7A62', 'shadow': '#2A2420',
     'weed': '#4A6A30', 'weed2': '#6A8C3C', 'barn': '#B4AC96', 'mussel': '#2A2C38'}


def vn(x, y, k):
    """2-D value noise, smooth, 0..1."""
    x0, y0 = math.floor(x), math.floor(y)
    tx, ty = x - x0, y - y0
    tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
    a, b_ = noise(x0, y0, k), noise(x0 + 1, y0, k)
    c, d = noise(x0, y0 + 1, k), noise(x0 + 1, y0 + 1, k)
    return (a + (b_ - a) * tx) * (1 - ty) + (c + (d - c) * tx) * ty


def height(x, y):
    depth = 0.55 + 0.45 * (y - SHELF + 4) / 28       # features grow toward us
    return (vn(x / (7 * depth), y / (3.2 * depth), 21) * 0.65
            + vn(x / (3 * depth), y / (1.6 * depth), 22) * 0.35)


# pools: irregular hollows (centre, radii, wobble seed)
POOLS = [(24, 53, 15, 6.0, 1), (50, 46, 9, 3.6, 2)]


def in_pool(x, y):
    for cx, cy, rx, ry, k in POOLS:
        dx, dy = (x - cx) / rx, (y - cy) / ry
        th = math.atan2(dy, dx)
        r = 1 + 0.12 * math.sin(3 * th + k) + 0.08 * math.sin(5 * th + 2 * k)
        d = math.hypot(dx, dy) / r
        if d <= 1.0:
            return (cx, cy, rx, ry, k), d, dy / r
    return None, None, None


rocks = Canvas()
TOP = {}
for x in range(64):
    TOP[x] = SHELF - int(round(4.0 * max(0.0, smooth(x, 5, 5.0) - 0.5) * 2))
# the shelf: mottled wet rock, darker toward us
for x in range(64):
    for y in range(TOP[x], 64):
        m = vn(x / 4.0, y / 2.0, 60)
        c = '#5A4A3C' if m > 0.62 else '#4A3E34' if m > 0.35 else '#3E342C'
        if y == TOP[x]:
            c = '#7A6650'
        if noise(x, y, 61) > 0.93:
            c = '#6E6A60'
        rocks.put(x, y, c)
# cracks across the shelf
for pts in ([(0, 47), (5, 46), (9, 48)], [(40, 41), (44, 43), (47, 42)], [(56, 52), (60, 55), (63, 54)],
            [(36, 60), (41, 59), (44, 61), (49, 63)], [(0, 60), (4, 59)]):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        rocks.line_c(x0, y0, x1, y1, '#2A221E')
# boulders: irregular, lit from the upper left, each casting a shadow at its foot
BOULDERS = [(4, 43, 6, 3.0), (15, 42, 4, 2.2), (33, 41, 5, 2.4), (43, 45, 3.5, 2.0), (60, 42, 6, 3.0),
            (2, 53, 5, 4.0), (8, 61, 7, 3.6), (43, 56, 4, 3.0), (58, 59, 7, 4.5), (28, 62, 6, 2.6),
            (60, 50, 3, 2.0)]
BR = ('#9A8468', '#7E6A52', '#5E4E3E', '#46392E')     # rim, lit, body, shade
for i, (cx, cy, rx, ry) in enumerate(sorted(BOULDERS, key=lambda b_: b_[1])):
    for y in range(int(cy - ry) - 2, int(cy + ry) + 3):
        for x in range(int(cx - rx) - 2, int(cx + rx) + 3):
            dx, dy = (x - cx) / rx, (y - cy) / ry
            th = math.atan2(dy, dx)
            r = 1 + 0.15 * math.sin(3 * th + i) + 0.08 * math.sin(5 * th + 2 * i)
            d = math.hypot(dx, dy) / r
            if d > 1.0:
                if 1.0 < d < 1.0 + 1.4 / ry and dy > 0.3 and y < 64:
                    rocks.put(x, y, '#2A221E')        # its shadow on the shelf
                continue
            light = -0.55 * dx - 0.85 * dy
            c = BR[0] if light > 0.75 else BR[1] if light > 0.15 else BR[2] if light > -0.45 else BR[3]
            if c in (BR[0], BR[1]) and noise(x, y, 70 + i) > 0.88:
                c = '#C4BCA4'                          # barnacles
            if dy > 0.45 and noise(x, y, 80 + i) > 0.55:
                c = '#4E6E30' if noise(x, y, 90) > 0.5 else '#6A8C3C'    # weed at its foot
            rocks.put(x, y, c)
b.add(layer(rocks), 'bg')

# ---- the pools: shadowed far lip, sky light on the far water, the bottom seen through the near
pools = Canvas()
for y in range(36, 64):
    for x in range(64):
        pool, d, dy = in_pool(x, y)
        if pool is None:
            continue
        cx, cy, rx, ry, k = pool
        t = (dy + 1) / 2                              # 0 far edge .. 1 near edge
        p_above, _, _ = in_pool(x, y - 1)
        if p_above is None:
            c = R['shadow']                           # the far lip, in its own shade
        else:
            c = ramp([(0, '#8CBCD4'), (0.25, '#6AA2BE'), (0.5, '#3E8686'), (1, '#2E6E6A')], round(t * 8) / 8)
            if t > 0.45 and vn(x / 4, y / 1.5, 40) > 0.72:
                c = '#4A8C80'                         # pale sand on the bottom
            elif t > 0.4 and noise(x, y, 41) > 0.9:
                c = '#285454'                         # pebble
            elif t > 0.5 and vn(x / 2, y, 42) > 0.75:
                c = '#3E7A4E'                         # weed on the bottom
        pools.put(x, y, c)
for y in range(36, 64):
    for x in range(64):
        if in_pool(x, y)[0] is not None:
            continue
        near = [in_pool(x + dx, y + dy)[0] is not None for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, -2))]
        if any(near) and noise(x, y, 43) > 0.35:
            pools.put(x, y, '#6A8C3C' if noise(x, y, 44) > 0.5 else '#4E6E30')
for cx, cy, rx, ry, k in POOLS:
    gx, gy = int(cx + rx * 0.35), int(cy - ry * 0.45)
    pools.put(gx, gy, '#E6F2F8')
    pools.put(gx + 1, gy, '#B8DAEA')
b.add(layer(pools), 'bg')

# ---- a purple sea star clinging to the rock, lower right
star = Canvas()
star.stamp(["...p...",
            "...P...",
            "pPPSPPp",
            ".pSSSp.",
            ".PP.PP.",
            "pP...Pp"], 47, 55, {'p': '#7A2E6A', 'P': '#A0428A', 'S': '#C866A8'})
star.put(50, 57, '#E0A0C8')
b.add(layer(star), 'deco')


# ---- a green anemone in the big pool, its tentacles swaying
def anemone(cv, k, u):
    sw = math.sin(TAU * u)
    base_x, base_y = 12, 56
    for y in range(base_y - 1, base_y + 2):
        for x in range(base_x - 1, base_x + 2):
            cv.put(x, y, '#3E8A5E' if x < base_x + 1 else '#2E6E4A')
    for i, ang in enumerate((-70, -40, -15, 15, 40, 70)):
        a = math.radians(ang)
        ln = 3 if abs(ang) < 50 else 2
        for s_ in range(1, ln + 1):
            bend = sw * 0.35 * s_ * (1 if i % 2 == 0 else 0.7)
            x = base_x + math.sin(a) * s_ * 1.2 + bend
            y = base_y - 2 - math.cos(a) * s_ * 0.9
            cv.put(int(round(x)), int(round(y)), '#E486B0' if s_ == ln else '#6CC890')


b.add(anim_layer(anemone), 'anim')

# ---- a little orange fish darting across the big pool and back
FISH = {'o': '#F08A2A', 'O': '#FFC060', 't': '#C86A20', 'e': '#2A1A10'}
RIGHT = [".oo..", "tooOe", ".oo.."]
RIGHT2 = [".oo..", ".ooOe", "too.."]
# (x, facing right) per frame: hover, dart, hover, turn, hover, dart back, turn
PATH = [(18, 1), (18, 1), (18, 1), (18, 1), (23, 1), (29, 1), (30, 1), (30, 1),
        (30, 0), (30, 0), (30, 0), (30, 0), (25, 0), (19, 0), (18, 0), (18, 1)]


def fish(cv, k, u):
    x, right = PATH[k]
    art = RIGHT if k % 2 == 0 else RIGHT2
    if not right:
        art = [r[::-1] for r in art]
    cv.stamp(art, x, 53, FISH)


b.add(anim_layer(fish), 'anim')

b.finish({"gradient": ["#224A8A", "#3E6EAC"]}, ('#FFFFFF', '#FFF6EA'),
         {"title": "Tide Pools", "category": "nature",
          "description": "At low tide a little fish darts through a rock pool past a swaying anemone and a "
                         "purple sea star. #tidepools #ocean #pixelart"},
         speed_ms=170)
