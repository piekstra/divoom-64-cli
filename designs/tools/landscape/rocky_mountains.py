import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mountains_kit import (Builder, Canvas, layer, frames_of, massif, treeline, pine, assert_calm, mix, mul, grad,
                           noise, smooth, TAU, FRAMES)

b = Builder('rocky-mountains')
SKY = ("#3D69B0", "#F3CDA2")
BG = {"gradient": list(SKY)}
MEADOW_Y = 50


def mid_floor(lo):
    return lambda x, y: y >= (lo if 12 <= x <= 52 else -99)


# Art version: two small sunlit clouds high in the sky, behind everything.
clouds = Canvas()
for cx, cy, parts in [(9, 15, [(0, 0, 3.2, 1.3), (3, -1, 2.6, 1.6), (6, 0, 2.6, 1.1)]),
                      (45, 8, [(0, 0, 2.6, 1.1), (2.5, -1, 2.2, 1.3), (5, 0, 2.2, 1.0)])]:
    blob = Canvas()
    for dx, dy, rx, ry in parts:
        blob.ellipse(cx + dx, cy + dy, rx, ry, "#F4E2D2")
    for (x, y) in blob.lit():
        if (x, y - 1) not in blob.px:
            blob.set(x, y, "#FFF4E8")
        elif (x, y + 1) not in blob.px:
            blob.set(x, y, "#D9C2C0")
    clouds.paste(blob)
b.art(layer(clouds), 'deco')

# Morning sun rising over the right-hand ridge.
sun = Canvas()
sun.ellipse(58, 14, 3.2, 3.2, "#FFE6B0")
sun.ellipse(58, 14, 2.2, 2.2, "#FFF6DC")
b.add(layer(sun), 'deco')

# Layered ranges, each nearer one darker and bluer, mist pooling at their feet.
R1 = {"W": "#F2EEF4", "S": "#D6D8E8", "s": "#AEB4CE", "R": "#A2AAC6", "r": "#9099B8", "k": "#8A94B4"}
R2 = {"W": "#D2D8E8", "S": "#B4BED6", "s": "#8E9CBC", "R": "#8291B2", "r": "#6E7EA2", "k": "#66779C"}
R3 = {"W": "#B6C2D8", "S": "#97A6C2", "s": "#6E7FA2", "R": "#5F7096", "r": "#4D5D84", "k": "#47577E"}
R1_SIDES = [(4, 9, 1.0, 1.75), (-4, 6, 1, 1), (62, 19, 1.5, 1.0)]
r1, r1_art, r2, r3 = Canvas(), Canvas(), Canvas(), Canvas()
massif(r1, R1_SIDES + [(24, 29, 1.0, 0.9), (38, 28, 0.9, 1.0)],
       40, R1, light=1, snow_y=24, k=41, jag=1.1, haze="#E9C9AE", haze_rows=7, keep=mid_floor(27),
       lean=[-0.3] * 5, cracks=0.0, fingers=4)
# the art version's far range has a great summit in the middle
massif(r1_art, R1_SIDES + [(33, 15, 1.05, 1.0), (21, 25, 1.0, 0.9), (45, 23, 0.9, 1.0)],
       40, R1, light=1, snow_y=24, k=41, jag=1.1, haze="#E9C9AE", haze_rows=7,
       lean=[-0.3, -0.3, -0.3, -0.35, -0.3, -0.3], cracks=0.0, fingers=4)
massif(r2, [(-2, 14, 1, 1.25), (16, 33, 0.9, 0.9), (31, 34, 1.0, 0.8), (47, 32, 0.9, 1.0), (63, 22, 1.3, 1.0)],
       44, R2, light=1, snow_y=28, k=57, jag=1.2, haze="#D4BCB0", haze_rows=6, keep=mid_floor(31),
       lean=[-0.3, -0.3, -0.3, -0.25, -0.3], cracks=0.03, fingers=4)
massif(r3, [(3, 26, 1, 1.0), (22, 39, 0.8, 0.9), (40, 38, 0.9, 0.8), (60, 30, 0.9, 1.0)],
       47, R3, light=1, snow_y=31, k=73, jag=1.0, haze="#9AA6BE", haze_rows=5, keep=mid_floor(35),
       lean=[-0.3, -0.3, -0.3, -0.3], cracks=0.04, fingers=3)
assert_calm(r1, r2, r3)
b.add(layer(r1), 'bg', only='face')
b.art(layer(r1_art), 'bg')
b.add(layer(r2), 'bg')
b.add(layer(r3), 'bg')

# Art version: an eagle gliding in a slow, small circle above the summit.
EAGLE = {"k": "#3A2A2A", "w": "#5A4440"}


def eagle(c, k, u):
    x = 27 + 2.4 * math.cos(TAU * u)
    y = 6.5 + 1.0 * math.sin(TAU * u)
    if math.sin(TAU * u) < -0.3:      # banking: one wing dips
        rows = ["k.......",
                ".kk..kkw",
                "...kkk..",
                "....k..."]
    elif math.sin(TAU * u) > 0.3:
        rows = [".......k",
                "wkk..kk.",
                "..kkk...",
                "...k...."]
    else:
        rows = ["k......k",
                ".kk..kk.",
                "...kk...",
                "...k...."]
    c.blit(rows, int(round(x)) - 4, int(round(y)), EAGLE)


b.art(layer(frames_of(eagle)), 'anim')

# Dark pine forest along the foot of the ranges.
forest = Canvas()


def forest_h(x):
    side = max(0.0, abs(x - 32) - 14) / 18
    return int(4 + 4 * noise(x, 3, 5) + 8 * side ** 1.3)


treeline(forest, 0, 63, MEADOW_Y - 1, 4, 8, 5, "#14281F", "#1E3A2C", "#2C5038", step=2, hfn=forest_h)
for x in range(64):
    for y in range(MEADOW_Y - 3, MEADOW_Y):
        forest.set(x, y, "#14281F" if y > MEADOW_Y - 2 else "#183024")
assert_calm(forest)
b.add(layer(forest), 'bg')

# The meadow, lit warm by the low sun; the elk's shadow is part of it.
EX, EY = 30, 41    # elk drawing origin (top-left of its 22x18 box)
FOOT = EY + 17     # hooves stand on this row
meadow = Canvas()
for y in range(MEADOW_Y, 64):
    t = (y - MEADOW_Y) / (63 - MEADOW_Y)
    for x in range(64):
        base = mix("#5E8A3E", "#7DA84C", t)
        v = noise(x, y, 31)
        col = base
        if v < 0.16:
            col = mul(base, 0.86)
        elif v > 0.9:
            col = mix(base, "#B8CC6A", 0.5)
        meadow.set(x, y, col)
for x in range(EX + 6, EX + 21):
    meadow.set(x, FOOT, mul(meadow.get(x, FOOT), 0.78))
for x in range(EX + 8, EX + 19):
    meadow.set(x, FOOT + 1, mul(meadow.get(x, FOOT + 1), 0.88))
# the forest edge casts a soft band of shade on the first rows
for x in range(64):
    meadow.set(x, MEADOW_Y, mul(meadow.get(x, MEADOW_Y), 0.8))
b.add(layer(meadow), 'bg')

# Wildflowers and grass tufts, kept clear of the elk.
ELK_BOX = (EX - 1, EY - 1, EX + 22, FOOT + 2)
flowers = Canvas()
FL = ["#F4E27A", "#F2F0E6", "#C88AD8", "#F29A6A"]
for i in range(34):
    x = int(noise(i, 7, 3) * 64)
    y = MEADOW_Y + 3 + int(noise(i, 8, 3) ** 0.8 * (63 - MEADOW_Y - 3))
    if ELK_BOX[0] - 1 <= x <= ELK_BOX[2] + 1 and ELK_BOX[1] - 1 <= y <= ELK_BOX[3] + 1:
        continue
    if noise(i, 9, 3) < 0.55:
        flowers.set(x, y, FL[int(noise(i, 10, 3) * len(FL))])
    else:
        flowers.set(x, y, "#9CC45A")
        flowers.set(x, y - 1, "#9CC45A" if noise(i, 11, 3) < 0.5 else "#B4D46A")
b.add(layer(flowers), 'deco')

# Elk grazing: the head lowers to the grass and lifts again.
E = {"b": "#8A5A36", "B": "#A8744A", "d": "#6A4228", "m": "#4A2E1E", "M": "#5C3A24", "p": "#E0C496",
     "l": "#3E2818", "L": "#56382A", "k": "#21140C", "a": "#CDBB96", "A": "#F2EAD6", "h": "#6C4426",
     "H": "#86583A", "n": "#2A1A10", "e": "#140C08"}
BODY = ["........MBBBBBBpp.....",
        ".......mbBBBbbbbpp....",
        ".......mbbbbbbbbbpp...",
        ".......mbbbbbbbbbbb...",
        "........dbbbbbbbbbd...",
        "........Ld......Ld....",
        "........Ll......Ll....",
        "........Ll......Ll....",
        "........kk......kk...."]
UP = [".A....A...",
      "..a....a..",
      "A..a.A..a.",
      ".a..a..a..",
      "..aa.aa...",
      "....aa....",
      "...hHh....",
      "..hhhhem..",
      "nhhh.mmm..",
      ".....mmm..",
      "......mm.."]
MID = ["..A....A..",
       "...a....a.",
       ".A..a.A..a",
       "..a..a..a.",
       "...aa.aa..",
       ".....aa...",
       "...hHhmm..",
       "..hhhhemm.",
       "nhhh..mmm."]
DOWN = [".A....A...",
        "..a....a..",
        "A..a.A..a.",
        ".a..a..a..",
        "..aa.aa..M",
        "....aa.mmm",
        "...hHmmmm.",
        "..hhhemm..",
        "..hhh.....",
        ".hhh......",
        ".hh.......",
        ".n........"]
POSES = {"up": (UP, 0), "mid": (MID, 3), "down": (DOWN, 5)}   # rows and their top row in the 18-row box
SEQ = ["up"] * 4 + ["mid"] + ["down"] * 8 + ["mid"] + ["up"] * 2


def elk(c, k, u):
    c.blit(BODY, EX, EY + 9, E)
    rows, top = POSES[SEQ[k]]
    c.blit(rows, EX, EY + top, E)


b.add(layer(frames_of(elk)), 'anim')

b.finish(BG, ("#FFFFFF", "#FFE9CC"),
         {"title": "Rocky Mountains", "category": "nature",
          "description": "Blue ranges fade into the morning haze as an elk grazes in the meadow below. #mountains #rockies #pixelart"},
         speed_ms=180)
