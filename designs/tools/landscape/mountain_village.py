import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from landkit import Grid, sprite, anim_sprite, frames_of, noise, smooth, FRAMES  # noqa: E402
from night_kit import (NightBuilder, color_sprite, twinkle, fit_palette, hexc, mix, falling_snow, spruce, cloud)  # noqa: E402

b = NightBuilder('mountain-village')
SKY = ("#16245A", "#7A8EC8")
GROUND = 55          # the village's snowy ground starts here

# ---- the art version: soft snow clouds across the top of the sky, lit faintly from below
art_clouds = Grid()
for (cx, by, w, h, k) in [(22, 8, 18, 4.5, 1), (44, 6, 14, 3.5, 2), (33, 17, 12, 3.0, 3)]:
    cloud(art_clouds, cx, by, w, h, k, light=-1)
b.art(sprite(art_clouds, {"H": "#4E60A0", "m": "#34457F", "d": "#2C3C74"}), "bg")


# ---- the mountains: two tall peaks framing a valley, a far ridge between them
def peak_profile(x):
    tops = []
    # the left peak, steep alpine flank dropping into the valley
    tops.append(9 + abs(x - 3) * (1.75 if x > 3 else 1.2) + 1.2 * (smooth(x, 1, 3) - 0.5))
    # the right peak
    tops.append(11 + abs(x - 60) * (1.6 if x < 60 else 1.3) + 1.2 * (smooth(x, 2, 3) - 0.5))
    return min(tops)


def far_ridge(x):
    return 28.5 + 2.2 * smooth(x, 5, 7) + 1.0 * math.sin(x / 3.1)


mts = Grid()
for x in range(64):
    fr = far_ridge(x)
    for y in range(int(round(fr)), GROUND):
        mts.set(x, y, 'f' if y > fr + 1.5 or noise(x, 0, 14) < 0.5 else 'F')
    pt = peak_profile(x)
    if 12 <= x <= 52:
        pt = max(pt, 27)
    for y in range(int(round(pt)), GROUND):
        ridge_x = 3 if x < 32 else 60
        # lit from the upper left: faces left of a wandering ridge line are bright
        wander = 1.5 * math.sin(y / 4.0 + (0 if x < 32 else 2))
        lit = x < ridge_x + wander + (y - 9) * (0.18 if x < 32 else -0.25)
        mts.set(x, y, 'L' if lit else 'S')
        if not lit and noise(x // 2, y, 7) < 0.13:
            mts.set(x, y, 'R')
        if lit and noise(x, y // 2, 8) < 0.06:
            mts.set(x, y, 'S')
for (x, y) in mts.lit():
    if mts.get(x, y - 1) == '.' and mts.get(x, y) in 'LS':
        mts.set(x, y, 'W' if mts.get(x, y) == 'L' else 'L')
b.add(sprite(mts, {"f": "#90A2D0", "F": "#A6B6DE", "L": "#C6D2EE", "W": "#EEF3FF", "S": "#7C8EC4",
                   "R": "#4E5E92"}), 'bg')

# ---- dark spruce woods on the lower slopes behind the village
woods = Grid()
for i, x in enumerate(range(-1, 66, 3)):
    h = 6 + int(noise(x, 1, 12) * 5) + (4 if x < 10 or x > 54 else 0)
    base = 47 + int(noise(x, 2, 12) * 2)
    spruce(woods, x, base, h, 5 + (h > 9), snowy=0.5, k=i)
woods.rect(0, 46, 64, GROUND - 46, 'p')
b.add(sprite(woods, {"p": "#1C2A44", "P": "#14203A", "s": "#8E9CC4", "S": "#6E7EAA", "t": "#1A1A2A"}), 'bg')

# ---- the village: chalets with snowy roofs and warm windows, a church with a steeple
VIL = {"w": "#4A3632", "W": "#5E443A", "d": "#2E2226", "r": "#E6EDF8", "R": "#AEBCDC", "y": "#FFC870",
       "o": "#E89A44", "c": "#C8CEE4", "C": "#9EA8C8", "s": "#5A4A56", "k": "#3A3040", "g": "#E8C060"}
vil = Grid()


def chalet(g, x, w, wall_h, lights, chimney=None, base=GROUND):
    """A chalet standing on `base`: wide snowy roof, wooden walls, lit windows."""
    top = base - wall_h
    g.rect(x, top, w, wall_h, 'w')
    g.vline(x + w - 1, top, base - 1, 'd')
    half = (w + 2) // 2
    for i in range(half + 1):
        y = top - 1 - i
        x0, x1 = x - 1 + i, x + w - i
        if x0 > x1:
            break
        g.hline(x0, x1, y, 'r')
        g.set(x1, y, 'R')
        g.set(x0, y, 'r')
    g.hline(x - 1, x + w, top - 1, 'R')     # the snow's overhang casts a line of shade
    g.hline(x - 1, x + w, top - 2, 'r')
    for (wx, wy) in lights:
        g.set(x + wx, top + wy, 'y')
        g.set(x + wx + 1, top + wy, 'o')
    if chimney is not None:
        cx = x + chimney
        ry = min(y for y in range(64) if g.get(cx, y) in 'rR')
        g.vline(cx, ry - 2, ry, 's')
        g.set(cx, ry - 3, 'r')
        return (cx, ry - 3)


# two chalets further up the slope, half hidden behind the front row
chalet(vil, 7, 5, 3, [(1, 0)], base=GROUND - 4)
chalet(vil, 43, 5, 3, [(2, 0)], base=GROUND - 4)
SMOKE_FROM = []
SMOKE_FROM.append(chalet(vil, 12, 7, 5, [(1, 1), (4, 3)], chimney=5))
SMOKE_FROM.append(chalet(vil, 37, 8, 6, [(1, 2), (5, 2)], chimney=2))
chalet(vil, 47, 6, 4, [(2, 1)])
chalet(vil, 20, 5, 4, [(1, 1)])
chalet(vil, 55, 8, 6, [(1, 1), (5, 1), (3, 4)])
chalet(vil, 1, 8, 6, [(2, 2), (5, 2)])
# the church: pale walls, a tall window, a steeple rising to its spire
vil.rect(27, 47, 8, 8, 'c')
vil.vline(34, 47, 54, 'C')
for i in range(5):
    vil.hline(26 + i, 35 - i, 46 - i, 'r')
vil.set(35, 46, 'R')
vil.rect(29, 49, 1, 3, 'y')
vil.rect(32, 49, 1, 3, 'y')
vil.rect(28, 34, 4, 13, 'c')
vil.vline(31, 34, 46, 'C')
vil.set(29, 37, 'g')
vil.set(30, 37, 'g')                         # the clock on the tower
vil.rect(29, 40, 2, 2, 'y')
vil.hline(27, 32, 33, 'R')
vil.hline(28, 31, 32, 'k')
vil.hline(29, 30, 31, 'k')
vil.vline(29, 28, 30, 'k')
vil.vline(30, 29, 30, 'k')
vil.set(29, 27, 'g')
b.add(sprite(vil, VIL), 'deco')

# ---- the snowy ground, with warm light spilling from windows onto it
ground = {}
for y in range(GROUND, 64):
    t = (y - GROUND) / (63 - GROUND)
    for x in range(64):
        c = mix('#A8B8DC', '#D2DCF0', t)
        if (y - GROUND) % 3 == 1 and smooth(x, y, 5) > 0.6:
            c = mix(c, '#E8EEFA', 0.6)
        ground[(x, y)] = c
for (x, y) in vil.lit():
    if vil.get(x, y) == 'y' and y > 44:
        for dx in range(-1, 3):
            for dy in range(0, 3):
                p = (x + dx, GROUND + dy + (y > 50))
                if p in ground:
                    ground[p] = mix(ground[p], '#E8C8A0', 0.45 - dy * 0.12)
fit_palette([ground], 16)
b.add(color_sprite(ground), 'bg')

# ---- chimney smoke: thin wisps rising and leaning with the air, gaps drifting up
# pale over the dark woods, slate over the bright snow, thinning as it rises
SM = {"a": "#E4E8F2", "b": "#AAB6D6", "c": "#4E5A88", "d": "#62709E"}


def smoke(g, k, u, src):
    """A wisp rising from the chimney: its gaps and bends drift up half a row a frame
    (eight rows a loop, so it joins up seamlessly), leaning gently right as it thins."""
    sx, sy = src
    for i in range(1, 12):
        y = sy - 1 - i
        phase = i + k * 0.5
        if int(phase) % 4 == 3:
            continue
        x = sx + int(round(0.035 * i * i + 0.7 * math.sin(2 * math.pi * phase / 8)))
        for dx in ((-1, 0, 1) if 5 <= i <= 7 else (0, 1) if 2 <= i <= 10 and int(phase * 2) % 4 else (0,)):
            dark_behind = woods.get(x + dx, y) != '.' or vil.get(x + dx, y) in 'wWdk'
            if dark_behind:
                ch = 'a' if i < 6 else 'b'
            else:
                ch = 'c' if i < 8 else 'd'
            g.set(x + dx, y, ch)


b.add(anim_sprite(frames_of(lambda g, k, u: smoke(g, k, u, SMOKE_FROM[0])), SM), 'anim')
b.add(anim_sprite(frames_of(lambda g, k, u: smoke(g, k, u, SMOKE_FROM[1])), SM), 'anim')

# ---- gentle snowfall: in the side bands top to bottom, and low across the valley
FLAKES = {"W": "#F4F8FF", "S": "#C8D4EE", "d": "#8A9AC8"}
side = falling_snow((0, 0, 10, 63), set(), 6, seed=3)
side_r = falling_snow((54, 0, 63, 63), set(), 6, seed=8)
low = falling_snow((12, 27, 52, 63), set(), 9, seed=5)
snow = [Grid() for _ in range(FRAMES)]
for grids in (side, side_r, low):
    for k in range(FRAMES):
        for (x, y) in grids[k].lit():
            snow[k].set(x, y, grids[k].get(x, y))
b.add(anim_sprite(snow, FLAKES), 'bg')
ART_SNOW = falling_snow((11, 0, 53, 26), set(), 7, seed=9)
b.art(anim_sprite(ART_SNOW, FLAKES), 'bg')

b.finish({"gradient": list(SKY)}, ("#FFF6E6", "#FFC870"),
         {"title": "Mountain Village", "category": "nature",
          "description": "Snow drifts down on an alpine village at blue hour, its windows glowing and chimneys smoking. #mountains #snow #pixelart"},
         speed_ms=180)
