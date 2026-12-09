import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from landkit import Grid, sprite, anim_sprite, frames_of, noise, smooth, FRAMES  # noqa: E402
from night_kit import (NightBuilder, color_sprite, grad, add_rgb, twinkle, fit_palette, hexc)  # noqa: E402

b = NightBuilder('desert-night')
SKY = ("#040A24", "#4C3A74")
HORIZON = 44


# ---- terrain heights (the top row of land at each column)
def far_top(x):
    # a long low line of distant mesas
    v = 39.5 - 1.2 * (smooth(x, 3, 9) - 0.5)
    if 2 <= x <= 13:
        v = min(v, 37)
    return v


def mesa_top(x):
    # a flat-topped mesa, steep cliffs, talus spreading at its feet
    if 15 <= x <= 31:
        return 33 + (1 if x in (15, 31) else 0)
    if 11 <= x < 15:
        return 33 + (15 - x) * 2.6
    if 31 < x <= 36:
        return 33 + (x - 31) * 2.2
    return 99


def ground_top(x):
    return HORIZON + 0.6 * math.sin(x / 9.0)


# ---- the Milky Way: a soft band with a dark dust lane, rising behind the rock
def mw_axis(y, art=False):
    if art:
        return 50 - (44 - y) * 1.05            # the art version: a diagonal across the sky
    return 47 + (44 - y) * 14 / 44              # the face: up the right-hand band


def milky_way(art=False):
    out = {}
    for y in range(0, HORIZON + 1):
        for x in range(64):
            if not art and 12 <= x <= 52 and y < 25:
                continue
            ax = mw_axis(y, art)
            w = 4.2 + (44 - y) * 0.03
            d = x - ax
            g = math.exp(-(d / w) ** 2)
            core = 1.0 + 0.9 * math.exp(-((y - 42) / 9) ** 2)       # brightest near the horizon
            lane = 1 - 0.55 * math.exp(-((d - 0.8 - 1.2 * math.sin(y / 5.0)) / 1.1) ** 2)
            mott = 0.75 + 0.5 * smooth(x * 1.7 + y * 2.3, 5, 3)
            v = g * core * lane * mott
            if not art and y < 25 and x <= 56:
                v *= (x - 52) / 5                                     # fade before the calm zone
            if v < 0.12:
                continue
            warm = math.exp(-((y - 42) / 7) ** 2)
            add = [v * (34 + 26 * warm), v * (32 + 14 * warm), v * (54 + 4 * warm)]
            # the band's own crowd of faint stars
            n = noise(x, y, 21)
            if n < 0.10 * g:
                add = [a + 70 for a in add]
            elif n < 0.24 * g:
                add = [a + 30 for a in add]
            out[(x, y)] = add_rgb(grad(*SKY, y), [round(a / 4) * 4 for a in add])
    return out


MW = milky_way()
ART_MW = milky_way(art=True)
fit_palette([MW], 44)
fit_palette([ART_MW], 56)
b.add(color_sprite(MW), 'bg', only='face')
b.art(color_sprite(ART_MW), 'bg')

# ---- stars: a few brighter ones breathing softly, scattered where the clock leaves room
STARS = [
    (3, 3, 0.0, 0.5), (9, 6, 0.4, 0.4), (5, 11, 0.7, 0.5), (1, 15, 0.2, 0.4),
    (55, 3, 0.55, 0.5), (61, 9, 0.1, 0.5), (58, 22, 0.8, 0.4), (62, 30, 0.3, 0.5),
    (14, 27, 0.65, 0.5), (34, 26, 0.9, 0.4), (42, 30, 0.15, 0.5), (6, 31, 0.45, 0.4), (22, 29, 0.25, 0.5),
    (57, 7, 0.35, 0.6), (60, 15, 0.7, 0.6), (54, 19, 0.05, 0.6), (51, 29, 0.5, 0.6),
]
ART_STARS = [(17, 5, 0.3, 0.5), (27, 2, 0.75, 0.4), (36, 9, 0.05, 0.5), (45, 4, 0.5, 0.5), (22, 16, 0.85, 0.4),
             (31, 21, 0.2, 0.5), (48, 14, 0.6, 0.4)]
STAR_LEGEND = {"a": "#4E5884", "b": "#A6AED6", "c": "#FFF8E8"}
b.add(anim_sprite(twinkle([(x, y, "abc", ph, d) for x, y, ph, d in STARS]), STAR_LEGEND), 'bg')
b.art(anim_sprite(twinkle([(x, y, "abc", ph, d) for x, y, ph, d in ART_STARS]), STAR_LEGEND), 'bg')

# ---- distant mesas, the near mesa, the desert floor
land = Grid()
for x in range(64):
    for y in range(int(round(far_top(x))), 64):
        land.set(x, y, 'f')
    mt = mesa_top(x)
    if mt < 99:
        for y in range(int(round(mt)), 64):
            land.set(x, y, 'm')
        land.set(x, int(round(mt)), 'M')          # starlit rim on the mesa's top edge
    for y in range(int(round(ground_top(x))), 64):
        t = (y - HORIZON) / 20
        v = noise(x, y, 4)
        land.set(x, y, 's' if v < 0.10 else 'g' if t < 0.35 else 'G')
# cliff banding on the mesa face
for x in range(16, 31):
    for y in (37, 40):
        if land.get(x, y) == 'm' and noise(x, y, 6) < 0.7:
            land.set(x, y, 'n')
for x in range(15, 31):
    land.set(x, 34, 'n' if noise(x, 34, 8) < 0.5 else 'm')
LAND = {"f": "#272657", "m": "#1B1840", "M": "#4A4680", "n": "#231F4C",
        "g": "#1E1830", "G": "#241B32", "s": "#352A46"}
b.add(sprite(land, LAND), 'bg')

# scrub and pebbles on the desert floor
scrub = Grid()
for (x, y) in [(20, 52), (27, 57), (52, 61), (31, 48), (58, 47)]:
    scrub.blit([".k.k", "kkkk"], x, y - 1)
for (x, y) in [(24, 60), (47, 59), (14, 49), (36, 62)]:
    scrub.set(x, y, 'p')
b.add(sprite(scrub, {"k": "#2E3A2E", "p": "#4A3E58"}), 'bg')

# ---- the rock the coyote sits on: a rounded boulder, lit on its top
ROCK_TOP = 47
rock = Grid()
rock.ellipse(47, 53.5, 9.5, 6.5, 'r', only=lambda x, y: y <= 58)
rock.ellipse(55, 56, 4, 3, 'r', only=lambda x, y: y <= 58)
for (x, y) in rock.lit():
    up = rock.get(x, y - 1) == '.'
    if up and x < 52:
        rock.set(x, y, 'R')
    elif up:
        rock.set(x, y, 'S')
    elif x > 50 + (y - 50) * 0.3 or y > 56:
        rock.set(x, y, 'q')
for (x, y) in [(41, 52), (43, 55), (49, 51)]:
    rock.set(x, y, 'c')
b.add(sprite(rock, {"r": "#3A304E", "q": "#262036", "R": "#6E6294", "S": "#4E4470", "c": "#2E263E"}), 'bg')

# ---- the saguaro, tall in the left band, ribs catching a little starlight on the left
SAG = {"c": "#1C2E2C", "C": "#3A5650", "h": "#2C4440", "d": "#121E1E"}
sag = Grid()


def column(g, x0, y0, y1, w):
    for y in range(y0, y1 + 1):
        for i in range(w):
            g.set(x0 + i, y, 'C' if i == 0 else 'd' if i == w - 1 else 'c')
        if w >= 4 and (y - y0) % 4 == 2:
            g.set(x0 + 2, y, 'h')
    g.set(x0, y0, '.')
    g.set(x0 + w - 1, y0, '.')
    for i in range(1, w - 1):
        g.set(x0 + i, y0, 'C')


column(sag, 4, 16, 60, 4)
column(sag, 1, 27, 37, 3)
sag.rect(2, 36, 3, 3, 'c')
sag.hline(2, 3, 38, 'd')
column(sag, 9, 21, 33, 3)
sag.rect(8, 32, 2, 3, 'c')
sag.hline(8, 9, 34, 'd')
b.add(sprite(sag, SAG), 'deco')

far_sag = Grid()
far_sag.vline(58, 40, 46, 'c')
far_sag.blit(["c.c", "c.c", "ccc"], 57, 41)
b.add(sprite(far_sag, {"c": "#1E2434"}), 'deco')

# ---- the coyote on the rock: it lifts its head to the sky and lowers it again
COY = {"m": "#6E5E66", "L": "#A2908E", "d": "#463A48", "c": "#C4B4A2", "k": "#1E1620",
       "t": "#584A56", "T": "#2E2432"}
BODY = [
    "...Lmm...........",
    "..cLmmm..........",
    "..ccmmmm.........",
    "..ccmmmmm........",
    "..ccmmmmmL.......",
    "..cmmmmmmmL......",
    "..dmmdmmmmmd.....",
    "..dm.dmmmmmmd....",
    "..dm.dmmmmmmdtt..",
    ".kdd.kddmmmmmtttT",
    ".............ttT.",
    "..............T..",
]
HEADS = [
    # level, looking out over the desert
    ["....L.L.",
     "...LmLm.",
     ".LLLmkmm",
     "kmmmmmmm",
     "..cccmm."],
    # raised partway
    [".....L.L.",
     "kL..LmLm.",
     ".mLLmkmmm",
     "..ccmmmmm",
     "....cmmm."],
    # nose to the sky
    [".k......",
     ".mL.....",
     "..mL....",
     "..cmmL.L",
     "..ccmkmL",
     "...ccmmm"],
]
CX = 40
BODY_Y = ROCK_TOP - 9


def coyote(g, k, u):
    lift = [0, 0, 0, 0, 0, 0, 1, 2, 2, 2, 2, 2, 1, 0, 0, 0][k]
    head = HEADS[lift]
    g.blit(BODY, CX, BODY_Y)
    g.blit(head, CX - 1, BODY_Y - len(head) + 1)


b.add(anim_sprite(frames_of(coyote), COY), 'anim')

b.finish({"gradient": list(SKY)}, ("#F6F0DE", "#E8C68E"),
         {"title": "Desert Night", "category": "nature",
          "description": "The Milky Way rises over saguaro and mesa while a coyote on a rock lifts its head to the stars. #desert #stars #pixelart"},
         speed_ms=200)
