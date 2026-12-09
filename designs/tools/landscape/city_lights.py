import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from landkit import Grid, sprite, anim_sprite, frames_of, noise, smooth, FRAMES  # noqa: E402
from night_kit import (NightBuilder, color_sprite, twinkle, fit_palette, hexc, mix, held)  # noqa: E402

b = NightBuilder('city-lights')
SKY = ("#050918", "#33284E")
QUAY = 46            # the embankment; buildings stand on it, the river runs below

# ---- a few stars that outshine the city, and (art version) a crescent moon
STARS = [(3, 4, 0.1, 0.5), (9, 1, 0.55, 0.4), (51 + 11, 12, 0.3, 0.5), (55, 22, 0.8, 0.4), (15, 27, 0.4, 0.4)]
ART_STARS = [(19, 3, 0.2, 0.5), (34, 2, 0.7, 0.4), (44, 8, 0.45, 0.5), (26, 13, 0.9, 0.4), (48, 20, 0.05, 0.5)]
STAR_LEGEND = {"a": "#2E3460", "b": "#7A80B0", "c": "#DCE0FF"}
b.add(anim_sprite(twinkle([(x, y, "abc", ph, d) for x, y, ph, d in STARS]), STAR_LEGEND), 'bg')
b.art(anim_sprite(twinkle([(x, y, "abc", ph, d) for x, y, ph, d in ART_STARS]), STAR_LEGEND), 'bg')
moon = Grid()
moon.ellipse(35, 12, 3.4, 3.4, 'm')
for (x, y) in list(moon.lit()):
    if (x - 36.6) ** 2 + (y - 11.2) ** 2 <= 3.1 ** 2:
        moon.set(x, y, '.')
b.art(sprite(moon, {"m": "#F4EAC8"}), 'deco')

# ---- the skyline: a hazy back row, a darker front row, and two towers in the side bands
BACK = [(12, 17, 30), (18, 22, 27), (23, 28, 32), (29, 33, 28), (34, 39, 31), (40, 45, 27), (46, 52, 30)]
FRONT = [(0, 5, 30), (6, 11, 36), (12, 16, 38), (17, 23, 34), (24, 27, 40), (28, 34, 35), (35, 39, 39),
         (40, 46, 33), (47, 52, 37), (61, 63, 34)]
TOWER = (54, 61, 9)      # the tallest: x0, x1, roof
LEFT_TOWER = (1, 8, 17)

city = Grid()
for x0, x1, top in BACK:
    city.rect(x0, top, x1 - x0 + 1, QUAY - top, 'b')
# a water tower on one back roof, a stepped crown on another
city.blit([".bbb.", "bbbbb", "b.b.b"], 30, 25)
city.rect(19, 25, 3, 2, 'b')
for x0, x1, top in FRONT:
    city.rect(x0, top, x1 - x0 + 1, QUAY - top, 'f')
    city.vline(x0, top, QUAY - 1, 'F')            # a faint lit edge on each block's left
    city.hline(x0, x1, top, 'F')
# the left tower with a stepped top and an antenna
lx0, lx1, ltop = LEFT_TOWER
city.rect(lx0, ltop, lx1 - lx0 + 1, QUAY - ltop, 't')
city.rect(lx0 + 2, ltop - 3, 4, 3, 't')
city.vline(lx0 + 3, ltop - 8, ltop - 4, 'a')
city.vline(lx0, ltop, QUAY - 1, 'T')
# the tallest tower: setbacks, a spire, the warning light on its tip
tx0, tx1, ttop = TOWER
city.rect(tx0, ttop + 8, tx1 - tx0 + 1, QUAY - ttop - 8, 't')
city.rect(tx0 + 1, ttop + 3, tx1 - tx0 - 1, 5, 't')
city.rect(tx0 + 2, ttop, tx1 - tx0 - 3, 3, 't')
city.vline(57, ttop - 6, ttop - 1, 'a')
city.vline(58, ttop - 4, ttop - 1, 'a')
city.vline(tx0, ttop + 8, QUAY - 1, 'T')
city.vline(tx0 + 1, ttop + 3, ttop + 7, 'T')
city.vline(tx0 + 2, ttop, ttop + 2, 'T')
LIGHT = (57, ttop - 7)


def windows(x0, x1, top, kind, k, step_y=2, p=0.48):
    out = []
    for y in range(top + 2, QUAY - 1, step_y):
        floor_on = noise(x0, y, k) < 0.85
        for x in range(x0 + 1, x1, 2):
            if city.get(x, y) not in ('b' if kind == 'back' else 'ftT'):
                continue
            v = noise(x, y, k + 1)
            if floor_on and v < p:
                out.append((x, y))
                w = noise(x, y, k + 2)
                if kind == 'back':
                    city.set(x, y, 'd' if w < 0.7 else 'e')
                else:
                    city.set(x, y, 'y' if w < 0.55 else 'o' if w < 0.85 else 'c')
    return out


lit = []
for x0, x1, top in BACK:
    windows(x0, x1, top, 'back', 3, 3, 0.45)
for x0, x1, top in FRONT:
    lit += windows(x0, x1, top, 'front', 5)
lit += windows(lx0, lx1, ltop, 'front', 7)
lit += windows(tx0 + 1, tx1, ttop + 1, 'front', 9, 2, 0.5)
# lamps along the embankment
for x in range(2, 64, 6):
    city.set(x, QUAY, 'L')
CITY = {"b": "#1A1E3C", "f": "#0E1128", "F": "#1C2142", "t": "#121530", "T": "#252B50", "a": "#3A3E5E",
        "d": "#5C5270", "e": "#7A6A4C", "y": "#F4C766", "o": "#B8843C", "c": "#BCCCEE", "L": "#FFD98A"}
b.add(sprite(city, CITY), 'deco')
b.add({"type": "rect", "x": 0, "y": QUAY, "w": 64, "h": 1, "color": "#262A4A"}, 'bg')

# ---- a few windows switching on or off once a loop, through a dim step
TW = [(7, 38), (20, 40), (31, 37), (43, 35), (49, 41), (56, 30), (4, 25)]


def twinkle_windows(g, k, u):
    for i, (x, y) in enumerate(TW):
        ph = (k + i * 5) % FRAMES
        on = ph < 9
        edge = ph in (0, 8, 9, 15)
        if on and not edge:
            g.set(x, y, 'y')
        elif edge:
            g.set(x, y, 'o')
        else:
            g.set(x, y, 'n')


for (x, y) in TW:
    assert city.get(x, y) in 'ftTyoc', (x, y, city.get(x, y))
b.add(anim_sprite(frames_of(twinkle_windows), {"y": "#F4C766", "o": "#8A6636", "n": "#161A36"}), 'bg')


# ---- the warning light: a slow, soft red pulse with a faint halo at its brightest
def beacon(g, k, u):
    v = 0.5 - 0.5 * math.cos(2 * math.pi * u)
    x, y = LIGHT
    g.set(x, y, 'R' if v > 0.75 else 'r' if v > 0.4 else 'q' if v > 0.12 else 'z')
    if v > 0.75:
        for dx, dy in ((1, 0), (-1, 0), (0, -1)):
            g.set(x + dx, y + dy, 'h')


b.add(anim_sprite(frames_of(beacon), {"R": "#FF5A4E", "r": "#C8382E", "q": "#7A2424", "z": "#3E1A22",
                                      "h": "#5A1E2A"}), 'bg')

# ---- the river: dark water, the lights stretched into reflections that sway a pixel
water = {}
for y in range(QUAY + 1, 64):
    t = (y - QUAY) / (63 - QUAY)
    base = mix('#0E1230', '#060818', t)
    for x in range(64):
        c = base
        if (y - QUAY) % 3 == 0 and smooth(x * 1.3 + y * 9, y, 5) > 0.6:
            c = mix(base, '#1C2448', 0.7)
        water[(x, y)] = c
b.add(color_sprite(water), 'bg')

cols = {}
for (x, y) in lit:
    cols.setdefault(x, []).append(city.get(x, y))
SEGS = []           # (x, [(y, char)...], phase): short vertical streaks under the lit columns
for x, cs in cols.items():
    if len(cs) < 2:
        continue
    warm = sum(1 for c in cs if c in 'yo') >= len(cs) / 2
    depth = min(15, 3 + len(cs) * 2)
    seg = []
    for y in range(QUAY + 1, QUAY + 1 + depth):
        gap = smooth(y * 1.0, x, 2.0) < 0.42
        if not gap:
            t = (y - QUAY) / 15
            ch = ('Y' if t < 0.3 else 'y' if t < 0.65 else 'z') if warm else ('C' if t < 0.4 else 'c')
            seg.append((y, ch))
        if (gap or y == QUAY + depth) and seg:
            SEGS.append((x, seg, noise(x, seg[0][0], 71)))
            seg = []


def reflections(g, k, u):
    for (x, seg, ph) in SEGS:
        # each streak slips a pixel aside and back once a loop, at its own moment
        p = (u + ph) % 1.0
        off = 1 if 0.30 < p < 0.42 else -1 if 0.72 < p < 0.84 else 0
        for (y, ch) in seg:
            if g.get(x + off, y) == '.':
                g.set(x + off, y, ch)
    # the beacon's faint red smear under the tallest tower, brightest as the light peaks
    v = 0.5 - 0.5 * math.cos(2 * math.pi * u)
    if v > 0.3:
        for y in (QUAY + 2, QUAY + 3, QUAY + 5, QUAY + 8):
            g.set(LIGHT[0], y, 'r' if v > 0.7 else 's')


b.add(anim_sprite(frames_of(reflections), {"Y": "#A08040", "y": "#6A5634", "z": "#3E3628", "C": "#6878A0",
                                         "c": "#3A4466", "r": "#7A2E36", "s": "#3E1E2C"}), 'bg')

# the art version: the crescent's pale glimmer on the river
moon_refl = Grid()
for (x, y, w) in [(34, QUAY + 3, 2), (35, QUAY + 5, 1), (33, QUAY + 7, 2), (34, QUAY + 10, 1)]:
    moon_refl.hline(x, x + w - 1, y, 'm')
b.art(sprite(moon_refl, {"m": "#8E8A78"}), 'bg')

b.finish({"gradient": list(SKY)}, ("#F2F0FF", "#F4C766"),
         {"title": "City Lights", "category": "default",
          "description": "A city skyline glows over the river at night, windows winking and a red light pulsing on the tallest tower. #city #night #pixelart"},
         speed_ms=200)
