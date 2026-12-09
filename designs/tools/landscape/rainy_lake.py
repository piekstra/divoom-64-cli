import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from landkit import Builder, Grid, sprite, anim_sprite, frames_of, noise, smooth, FRAMES  # noqa: E402
from water_kit import paint, paint_frames, ramp, mix, wave, rgb  # noqa: E402

b = Builder('rainy-lake')

SHORE = 33        # far shore line, where the water starts
NEAR = 58         # near bank

SKY = [(0, '#4A5666'), (12, '#56626F'), (22, '#68747F'), (30, '#86929C'), (33, '#97A2AA')]


def far_trees(x):
    """Skyline of the misty pines across the lake: a row of small spires."""
    ground = 32.5 - 0.8 * smooth(x, 2, 7)
    top = ground
    for tx in range(-3, 67, 3):
        tx2 = tx + 1.4 * noise(tx, 0, 3)
        tip = ground - 2.5 - 3.0 * noise(tx, 1, 3)
        top = min(top, tip + abs(x - tx2) * 1.8)
    return max(top, 26.5) if 11 <= x <= 53 else top


def pine_mask(cx, base, height, width):
    """Pixels of a pine: stacked tiers, each wider than the one above."""
    pts = {}
    tiers = 5
    for y in range(base - height, base + 1):
        t = (y - (base - height)) / height
        tier_t = (t * tiers) % 1.0
        w = width * (0.15 + 0.85 * t) * (0.55 + 0.45 * tier_t)
        for x in range(int(cx - w) - 1, int(cx + w) + 2):
            if abs(x - cx) <= w:
                lit = (x - cx) / max(w, 1)
                pts[(x, y)] = lit
    return pts


PINES = [(4, 52, 44, 5.5), (10, 50, 30, 4.2), (59, 52, 46, 5.5), (54, 50, 26, 3.8), (63, 50, 34, 4.0)]
pine_px = {}
for cx, base, h, w in PINES:
    for p, lit in pine_mask(cx, base, h, w).items():
        pine_px[p] = lit
for (x, y) in list(pine_px):
    assert not (12 <= x <= 52 and y <= 25), (x, y)


def lake_reflect(x, y):
    """Colour of the lake at (x, y), mirroring the far shore and pines."""
    d = y - SHORE
    my = SHORE - 1 - d * 1.6
    c = mix(ramp(SKY, max(0, my)), '#4A5864', 0.35)
    if my >= far_trees(x):
        c = rgb('#3E4C4E')
    if (x, int(round(my))) in pine_px:
        c = rgb('#27352E')
    # soft horizontal streaks
    if (int(y) * 7 + x // 4) % 9 == 0:
        c = mix(c, '#9AA8B2', 0.18)
    return mix(c, '#3E4C58', min(0.5, d / 50))


def backdrop(x, y):
    c = ramp(SKY, y)
    # a low cloud bank, darker, along the top
    c = mix(c, '#3E4856', 0.25 * max(0, 1 - y / 10) * (0.6 + 0.4 * smooth(x, 5, 6)))
    ft = far_trees(x)
    if y >= ft:
        c = mix('#4C5A5E', '#46545A', min(1, (y - ft) / 4))
    # mist lying on the far shore
    c = mix(c, '#9AA6AE', 0.4 * max(0, 1 - abs(y - 32.0) / 2.0))
    if y >= SHORE:
        c = lake_reflect(x, y)
    if y >= NEAR + 1.2 * math.sin(x / 7.0) + 0.5:
        d = y - NEAR
        c = rgb('#2E3A26') if noise(x, y, 2) < 0.6 else rgb('#3A4A2C')
    return c


b.add(paint(backdrop), 'bg')

# Art version: two low wisps of cloud trailing across the sky.
wisps = Grid()
for cx, cy, rx, ry in [(24, 9, 9, 1.4), (19, 10, 5, 1.0), (30, 8, 4, 1.2), (44, 16, 8, 1.2), (49, 15, 4, 1.2)]:
    wisps.ellipse(cx, cy, rx, ry, 'c')
for (x, y) in wisps.lit():
    if wisps.get(x, y + 1) == '.':
        wisps.set(x, y, 'k')
b.art(sprite(wisps, {"c": "#7A8692", "k": "#66727E"}), 'bg')

# ---- the tall pines at the sides, dark and wet
pines = Grid()
for (x, y), lit in pine_px.items():
    v = lit + 0.5 * noise(x, y, 4) - 0.25
    pines.set(x, y, 'p' if v < -0.2 else 'P' if v < 0.45 else 'h')
for cx, base, h, w in PINES:
    pines.vline(cx, base - 2, base, 't')
b.add(sprite(pines, {"p": "#1C2A22", "P": "#283C2E", "h": "#3E5642", "t": "#3A2C22"}), 'deco')


# ---- rain: thin slanted streaks, shown where they cross the dark trees and water
def dark_behind(x, y):
    if y >= 27:
        return True
    return (x, y) in pine_px


DROPS = []
for i in range(30):
    DROPS.append((noise(i, 0, 21) * 80, noise(i, 1, 21), 2 + (i % 3 == 0)))


def rain(x0, k):
    pass


def rain_frame(g, k, u):
    for i, (x0, ph, laps) in enumerate(DROPS):
        prog = (ph + laps * u) % 1.0
        y = prog * 70 - 4
        x = x0 - y * 0.25
        for j, ch in enumerate(('r', 'R', 'R')):
            px, py = x + j * 0.25, y - j
            ix, iy = int(round(px)) % 64, int(round(py))
            if 0 <= iy < 64 and dark_behind(ix, iy) and not (10 <= ix <= 54 and iy <= 26):
                if iy < NEAR - 1 or iy > NEAR + 2:
                    g.set(ix, iy, ch)


b.add(anim_sprite(frames_of(rain_frame), {"r": "#C2CED8", "R": "#8E9CA8"}), 'bg')


# Art version: the rain carries on across the open sky, faint against it.
def sky_rain(g, k, u):
    for i, (x0, ph, laps) in enumerate(DROPS):
        prog = (ph + laps * u) % 1.0
        y = prog * 70 - 4
        x = x0 - y * 0.25
        for j, ch in enumerate(('r', 'R')):
            ix, iy = int(round(x + j * 0.25)) % 64, int(round(y - j))
            if 0 <= iy < 64 and not dark_behind(ix, iy):
                g.set(ix, iy, ch)


b.art(anim_sprite(frames_of(sky_rain), {"r": "#A8B4C0", "R": "#7E8A96"}), 'bg')

# ---- rings spreading where drops land on the lake
RINGS = [(20, 40, 0), (31, 45, 5), (14, 51, 10), (44, 37, 3), (26, 54, 13), (38, 50, 8), (8, 44, 12), (48, 44, 15),
         (34, 39, 11), (21, 47, 2)]


def rings(g, k, u):
    for cx, cy, born in RINGS:
        age = (k - born) % FRAMES
        if age >= 8:
            continue
        r = 0.8 + age * 0.45
        ch = 'a' if age < 3 else 'b' if age < 6 else 'c'
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            for y in range(int(cy - r * 0.4) - 1, int(cy + r * 0.4) + 2):
                e = math.hypot((x - cx) / r, (y - cy) / max(r * 0.38, 0.5))
                if abs(e - 1) < 0.28 and y < NEAR - 1:
                    g.set(x, y, ch)
        if age == 0:
            g.set(cx, cy, 'a')


b.add(anim_sprite(frames_of(rings), {"a": "#AEBCC6", "b": "#8C9AA6", "c": "#6E7E8A"}), 'bg')

# ---- cattails and reeds on the right, by the near bank
reeds = Grid()
REEDS = {"g": "#3E5A2C", "G": "#5A7A38", "l": "#7A9446", "c": "#5A3A22", "C": "#7A5232", "s": "#2E4222"}
for i, (rx, top, lean) in enumerate([(47, 40, -0.15), (49, 36, 0.05), (51, 42, 0.2), (53, 38, -0.1), (55, 44, 0.15),
                                     (57, 41, 0.0), (60, 46, 0.2), (45, 47, -0.3)]):
    for y in range(top, 64):
        x = rx + lean * (y - 63) * 0.3
        reeds.set(x, y, 'G' if i % 2 else 'g')
    if i % 3 != 2:
        hx = rx + lean * (top - 63) * 0.3
        reeds.vline(int(round(hx)), top - 4, top - 1, 'c')
        reeds.set(int(round(hx)) + 1, top - 3, 'C')
        reeds.set(int(round(hx)) + 1, top - 2, 'C')
        reeds.set(int(round(hx)), top - 5, 's')
# long leaf blades arching out
for lx, ly, dirn, ln in [(48, 63, -1, 12), (52, 63, 1, 10), (56, 63, -1, 13), (61, 63, 1, 8), (46, 63, -1, 8)]:
    for j in range(ln):
        t = j / ln
        reeds.set(lx + dirn * (t * t * 5), ly - j, 'l' if j > ln * 0.5 else 'G')
# a few reeds on the left bank too
for rx, top in [(2, 50), (4, 53), (7, 49), (9, 54)]:
    for y in range(top, 64):
        reeds.set(rx + (y - 63) * 0.05, y, 'g')
    reeds.vline(rx, top - 3, top - 1, 'c')
b.add(sprite(reeds, REEDS), 'deco')

# ---- a mallard drake sitting on the water by the reeds, bobbing a little
DUCK = {"G": "#2E6A3E", "g": "#1E4A2C", "e": "#0E120E", "Y": "#E8C040", "W": "#EEEEE8", "c": "#7A4630",
        "s": "#A8A49A", "S": "#8A867E", "k": "#22201E", "b": "#3A5A9A", "w": "#9AAAB6"}
BODY = ["..GG.........",
        ".GgeG........",
        "YYGG.........",
        "..WccSSSSSk..",
        "..ccsssbSSSkk",
        "...sssssssss."]


def duck(g, k, u):
    dy = round(0.6 * wave(u, 0.1))
    ox, oy = 29, 46 + dy
    g.blit(BODY, ox, oy)
    # little ripples at the waterline
    for x in (ox + 1, ox + 13):
        g.set(x, oy + 6, 'w')


b.add(anim_sprite(frames_of(duck), DUCK), 'anim')

# Art version: a grey heron flying slowly through the rain.
HERON = {"g": "#8A949C", "G": "#B4BCC2", "k": "#3A4046", "y": "#C8A040"}
FLAP = [["......G.....",
         ".....GG.....",
         "yk..GGg.....",
         ".kgggggggkkk",
         "....gg......",
         "............"],
        ["............",
         "......G.....",
         "yk...Gg.....",
         ".kgggggggkkk",
         "....gg......",
         "............"],
        ["............",
         "............",
         "yk..........",
         ".kgggggggkkk",
         "....ggg.....",
         ".....gg....."],
        ["............",
         "......G.....",
         "yk...Gg.....",
         ".kgggggggkkk",
         "....gg......",
         "............"]]


def heron(g, k, u):
    g.blit(FLAP[(k // 4) % 4], 36, 3 + round(0.7 * wave(u, 0.2)))


b.art(anim_sprite(frames_of(heron), HERON), 'anim')

b.finish("#56626F", ("#FFFFFF", "#D8E2EA"),
         {"title": "Rainy Lake", "category": "nature",
          "description": "Soft rain falls on a quiet lake ringed with pines, while a mallard shelters by the reeds. "
                         "#rain #lake #pixelart"},
         speed_ms=150)
