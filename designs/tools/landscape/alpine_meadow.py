import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mountains_kit import (Builder, Canvas, layer, frames_of, massif, treeline, pine, assert_calm, mix, mul,
                           noise, smooth, cloud, flap, TAU, FRAMES)

b = Builder('alpine-meadow')
SKY = ("#2A74C8", "#CDEAF8")
BG = {"gradient": list(SKY)}


def mid_floor(lo):
    return lambda x, y: y >= (lo if 12 <= x <= 52 else -99)


def meadow_top(x):
    """Top row of the near meadow: higher on the left where the chalet stands."""
    return int(round(41 + 6 * (x / 63) ** 1.3 + 0.8 * math.sin(x / 6.0)))


# Art version: fair-weather clouds and the Matterhorn's crooked summit in the middle.
clouds = Canvas()
cloud(clouds, 17, 10, [(0, 0, 3.5, 1.4), (3, -1.2, 2.8, 1.7), (6, 0, 2.6, 1.2)], "#EEF6FC", "#FFFFFF", "#C9DCEC")
cloud(clouds, 47, 16, [(0, 0, 3.0, 1.2), (2.5, -1, 2.4, 1.5), (5, 0, 2.2, 1.0)], "#EEF6FC", "#FFFFFF", "#C9DCEC")
b.art(layer(clouds), 'deco')

sun = Canvas()
sun.ellipse(57, 7, 3.6, 3.6, "#FFE680")
sun.ellipse(57, 7, 2.5, 2.5, "#FFF6C8")
b.add(layer(sun), 'deco')

# Distant white peaks, low in the middle and higher at the sides.
DIST = {"W": "#FAFCFF", "S": "#E0EAF5", "s": "#AFC2DA", "R": "#98ABC8", "r": "#8296B6", "k": "#7A8FB0"}
SIDES = [(-3, 13, 1, 1.3), (5, 17, 1.3, 1.9), (61, 13, 2.0, 1.0), (68, 9, 1, 1)]
peaks = Canvas()
massif(peaks, SIDES + [(20, 31, 1.0, 0.9), (31, 28, 0.9, 1.0), (43, 30, 1.0, 0.8)], 42, DIST, light=1, snow_y=34,
       k=5, jag=1.1, haze="#CFE6F3", haze_rows=6, keep=mid_floor(27), lean=[0.3] * 7, fingers=5)
matter = Canvas()
massif(matter, SIDES + [(21, 31, 1.0, 0.9), (46, 29, 1.0, 0.8)], 42, DIST, light=1, snow_y=34, k=5, jag=1.1,
       haze="#CFE6F3", haze_rows=6, lean=[0.3] * 6, fingers=5)
MAT = {"W": "#F6FAFE", "S": "#D0DDEC", "s": "#9CB0CC", "R": "#8698B6", "r": "#6C7E9E", "k": "#647696"}
massif(matter, [(33, 9, 1.45, 0.75), (35, 10, 1.2, 1.5), (24, 21, 1.4, 0.9)], 42, MAT, light=1, snow_y=27, k=61,
       jag=0.8, x0=0, x1=63, lean=[0.3, 0.25, 0.3], haze="#CFE6F3", haze_rows=8, fingers=7, cracks=0.05)
assert_calm(peaks)
b.add(layer(peaks), 'bg', only='face')
b.art(layer(matter), 'bg')

# Forested foothills between the peaks and the meadow.
hills = Canvas()
for x in range(64):
    top = int(round(38.5 + 2.2 * math.sin(x / 7.0 + 1.0) + 1.2 * math.sin(x / 3.1)))
    for y in range(max(top, 27 if 12 <= x <= 52 else 0), 50):
        hills.set(x, y, "#3E7A3C" if y < top + 2 else "#2F6232")
treeline(hills, 0, 63, 44, 3, 6, 9, "#1E4426", "#2A5A30", "#3A7238", step=3,
         hfn=lambda x: int(3 + 3 * noise(x, 4, 9)), keep=lambda x, y: y >= (27 if 12 <= x <= 52 else 0))
assert_calm(hills)
b.add(layer(hills), 'bg')

# The meadow slope, sunlit, with soft mown stripes.
meadow = Canvas()
for x in range(64):
    t0 = meadow_top(x)
    for y in range(t0, 64):
        d = (y - t0) / (64 - t0)
        col = mix("#5FA238", "#86C24C", d)
        if (x + y * 2) // 7 % 2 == 0:
            col = mix(col, "#9CD058", 0.25)
        v = noise(x, y, 17)
        if v < 0.12:
            col = mul(col, 0.88)
        elif v > 0.94:
            col = mix(col, "#C8E070", 0.5)
        meadow.set(x, y, col)
    meadow.set(x, t0, "#A2D462")
b.add(layer(meadow), 'bg')

# A path from the chalet door down the slope.
path = Canvas()
for y in range(49, 64):
    cx = 12 + (y - 49) * 0.6 + 1.2 * math.sin((y - 49) / 4.0)
    w = 1 + (y - 49) // 5
    for x in range(int(round(cx - w / 2)), int(round(cx + w / 2)) + 1):
        path.set(x, y, "#C8A874" if noise(x, y, 3) > 0.2 else "#B08E5C")
b.add(layer(path), 'bg')

# The chalet: stone ground floor, timber upper floor, a wide roof and geranium boxes.
CH = {"R": "#5A2E1C", "r": "#7A4228", "q": "#9A5A34", "w": "#B06C3A", "W": "#CC8848", "d": "#8A522A",
      "s": "#E6DED0", "S": "#C4BAA8", "g": "#3A2A20", "G": "#2E4050", "H": "#8EB8D0", "f": "#E8343C", "p": "#F07AA8",
      "v": "#3E8A34", "b": "#E0BC88", "B": "#8A5A30", "c": "#6A6460", "C": "#8A847E", "D": "#5A3420"}
CHALET = [
    "...........RR...........",
    ".........RRrrRR....cC...",
    ".......RRrrqqrrRR..cC...",
    ".....RRrrqwwwwqrrRRRR...",
    "...RRrrqwwwHGwwwqrrRR...",
    ".RRrrqqwwwwGGwwwwqqrrRR.",
    "RRr..qwwwwwwwwwwwwq..rRR",
    ".....bbbbbbbbbbbbbb.....",
    ".....bBbBbBbBbBbBbb.....",
    ".....wwHGwwwwwwHGww.....",
    ".....wwGGwwwwwwGGww.....",
    ".....wfpfwwwwwwfpfw.....",
    ".....wvvvwwwwwwvvvw.....",
    ".....ssssssssssssss.....",
    ".....sHGssssDDssHGS.....",
    ".....sGGsssDDDsssGGS....",
    ".....sssssssDDsssssS....",
]
CX, CY = 0, 32
chalet = Canvas()
chalet.blit(CHALET, CX, CY, CH)
b.add(layer(chalet), 'deco')

# Wildflowers: sparse far up the slope, larger and denser near the bottom, clear of the cow.
COW_X, COW_Y = 40, 50   # cow drawing origin; hooves on row COW_Y + 11
COW_BOX = (COW_X - 2, COW_Y - 2, COW_X + 25, COW_Y + 13)
flowers = Canvas()
FL = [("#F6E04A", "#FFF4A0"), ("#F6E04A", "#FFF4A0"), ("#F4F4F0", "#FFFFFF"), ("#B47AE0", "#D4A8F4"),
      ("#EE4A4A", "#FF8A80")]
for i in range(52):
    x = int(noise(i, 1, 41) * 64)
    y = meadow_top(x) + 2 + int(noise(i, 2, 41) ** 0.45 * (63 - meadow_top(x) - 2))
    if COW_BOX[0] <= x <= COW_BOX[2] and COW_BOX[1] <= y <= COW_BOX[3]:
        continue
    if CX - 1 <= x <= CX + 24 and CY - 1 <= y <= CY + 17:
        continue
    if path.get(x, y) or path.get(x - 1, y) or path.get(x + 1, y):
        continue
    col, hi = FL[int(noise(i, 3, 41) * len(FL))]
    flowers.set(x, y, col)
    if y > 54 and noise(i, 4, 41) < 0.6:     # nearer blooms: a stem and a bright centre
        flowers.set(x, y + 1, "#3E8A34")
        flowers.set(x, y, hi)
        flowers.set(x - 1, y, col)
b.add(layer(flowers), 'deco')

# The cow's shadow on the grass.
shadow = Canvas()
for x in range(COW_X + 4, COW_X + 20):
    shadow.set(x, COW_Y + 12, "#4E8A32")
b.add(layer(shadow), 'bg')

# A brown cow, head turned to us, swishing her tail.
C = {"b": "#8C5C3C", "B": "#A87650", "d": "#6A4430", "m": "#EADCC6", "n": "#3A2A22", "w": "#F2EAD4",
     "W": "#5A4A3A", "e": "#1A120C", "E": "#7A5038", "u": "#E7A9A2", "l": "#6A4430", "k": "#2A1C14",
     "y": "#E8B838", "t": "#6A4430", "T": "#2E2018"}
COW = ["W...W.............",
       "Ew.wE.............",
       ".bbb..BBBBBBBBB...",
       ".ebe.BBBBbbbBBBB..",
       ".bbbbbbbbbbbbbbbb.",
       ".mmm.ybbbbbbbbbbbb",
       ".nmn..bbbbbbbbbbbb",
       "......dbbbbbbbbbbd",
       "......ddddddduddd.",
       "......l.l....u.l.l",
       "......l.l......l.l",
       "......k.k......k.k"]
HANG = [(18, 4), (18, 5), (18, 6), (18, 7), (18, 8, 'T'), (18, 9, 'T')]
SWING = [(18, 4), (19, 5), (19, 6), (19, 7), (20, 8, 'T'), (20, 9, 'T')]
OUT = [(18, 4), (19, 4), (20, 5), (21, 6), (21, 7, 'T'), (22, 7, 'T')]
TAIL = [HANG] * 6 + [SWING, OUT, OUT, SWING] + [HANG] * 6


def cow(c, k, u):
    c.blit(COW, COW_X, COW_Y, C)
    if k in (12, 13):                       # an ear flicks up
        c.clear(COW_X + 4, COW_Y + 1)
        c.set(COW_X + 4, COW_Y, C['E'])
        c.clear(COW_X + 4, COW_Y)
        c.set(COW_X + 5, COW_Y, C['E'])
    for p in TAIL[k]:
        c.set(COW_X + p[0], COW_Y + p[1], C[p[2] if len(p) > 2 else 't'])


b.add(layer(frames_of(cow)), 'anim')


# Art version: two birds wheeling high over the meadow.
def birds(c, k, u):
    flap(c, 26, 5, k, 0, "#3A4A62")
    flap(c, 31, 7, k, 4, "#3A4A62")


b.art(layer(frames_of(birds)), 'anim')

b.finish(BG, ("#FFFFFF", "#FFF6C8"),
         {"title": "Alpine Meadow", "category": "nature",
          "description": "A wooden chalet with geraniums on a sunny slope of wildflowers, where a brown cow swishes her tail. #alps #meadow #pixelart"},
         speed_ms=170)
