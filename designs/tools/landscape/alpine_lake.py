import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mountains_kit import (Builder, Canvas, layer, frames_of, massif, treeline, pine, composite, reflection,
                           assert_calm, mix, mul, grad, noise, smooth, stack, cloud, flap, TAU, FRAMES)

b = Builder('alpine-lake')
SKY = ("#2C6CB4", "#D4ECF4")
WATER_Y = 44           # first row of lake
BG = {"gradient": list(SKY)}


def floor_mid(x):
    return 27 if 12 <= x <= 52 else -99


# Art version: wisps of cloud behind the peaks.
wisps = Canvas()
cloud(wisps, 18, 9, [(0, 0, 4, 1.2), (2.5, -1, 2.5, 1.4), (-3, 0.4, 2, 0.8)], "#E2EEF6", "#FAFDFF", "#BCD2E2")
cloud(wisps, 50, 17, [(0, 0, 3.5, 1.1), (-2, -0.8, 2.2, 1.3)], "#E2EEF6", "#FAFDFF", "#BCD2E2")
b.art(layer(wisps), 'bg')

# Far range in the middle: pale, hazy, snowy.  The art version has a great summit there.
FAR = {"W": "#F6FAFD", "S": "#DCE7F1", "s": "#A8BCD4", "R": "#93A6BE", "r": "#7A8EAA", "k": "#6E83A0"}
FAR_PEAKS = [(17, 31, 1.0, 0.9), (26, 28, 0.9, 1.0), (35, 30, 1.1, 0.8), (44, 28, 0.9, 1.0), (52, 31, 1.0, 1.0)]
far = Canvas()
massif(far, FAR_PEAKS, 42, FAR, light=1, snow_y=33, k=3, jag=1.0, x0=10, x1=56, lean=[0.25, 0.3, 0.2, 0.3, 0.2],
       haze="#C8DEEA", haze_rows=6, keep=lambda x, y: y >= floor_mid(x))
CENTRE = {"W": "#F8FBFE", "S": "#D0DDEB", "s": "#93A8C6", "R": "#7A8DAA", "r": "#5E7292", "k": "#56698A"}
far_art = Canvas()
massif(far_art, [(17, 31, 1.0, 0.9), (45, 27, 0.9, 1.0), (52, 31, 1.0, 1.0)], 42, FAR, light=1, snow_y=33, k=3,
       jag=1.0, x0=10, x1=56, lean=[0.25, 0.3, 0.2], haze="#C8DEEA", haze_rows=6)
massif(far_art, [(32, 11, 1.15, 1.05), (39, 21, 1.1, 1.1)], 42, CENTRE, light=1, snow_y=26, k=19, jag=1.0,
       x0=12, x1=52, lean=[0.3, 0.25], haze="#C8DEEA", haze_rows=5, fingers=7, cracks=0.05)

# Side massifs: tall, jagged, nearer and darker.
NEAR = {"W": "#F8FBFE", "S": "#D2DFEC", "s": "#97AAC4", "R": "#6E7F96", "r": "#4E5C74", "k": "#3E4A60"}
near = Canvas()
massif(near, [(2, 7, 1.2, 1.95), (9, 14, 1.4, 2.2), (-6, 12, 1, 1.4)], 43, NEAR, light=1, snow_y=21, k=11,
       jag=1.0, x0=0, x1=24, lean=[0.35, 0.3, 0.3], haze="#9FBCCF", haze_rows=6,
       keep=lambda x, y: y >= floor_mid(x))
massif(near, [(61, 5, 2.15, 1.0), (55, 15, 2.0, 1.6), (70, 10, 1.5, 1)], 43, NEAR, light=1, snow_y=20, k=29,
       jag=1.0, x0=38, x1=63, lean=[0.3, 0.25, 0.3], haze="#9FBCCF", haze_rows=6,
       keep=lambda x, y: y >= floor_mid(x))
assert_calm(far, near)
b.add(layer(far), 'bg', only='face')
b.art(layer(far_art), 'bg')
b.add(layer(near), 'bg')

# Pine shoreline: low in the middle, taller toward the sides.
trees = Canvas()


def tree_h(x):
    side = max(0.0, abs(x - 32) - 12) / 20
    return int(3 + 2.5 * noise(x, 5, 7) + 7 * side ** 1.2)


treeline(trees, 0, 63, WATER_Y - 1, 3, 6, 7, "#163229", "#24493B", "#346149", step=2, fill="#163229", hfn=tree_h)
for x in range(64):
    trees.set(x, WATER_Y - 1, "#1A3A30" if noise(x, 1, 2) < 0.6 else "#22463A")
assert_calm(trees)
b.add(layer(trees), 'bg')

# Lake: a still mirror of everything above, shimmering faintly.
WATER = "#2D7C8E"
STREAKS = [(47, 18, 6, 2, "#7FBAC6"), (51, 44, 5, -2, "#7FBAC6"), (58, 10, 5, 1.5, "#93C8D2"),
           (61, 40, 6, -1.5, "#93C8D2")]


def lake_for(version):
    above = composite(BG, stack(b, version))[0]
    fr = [reflection(above, WATER_Y, 63, WATER, k, tint=0.38, dim=0.88, amp=0.55, streaks=STREAKS)
          for k in range(FRAMES)]
    for c in fr:
        for x in range(64):
            c.set(x, WATER_Y, mix(c.get(x, WATER_Y), "#9CC9CF", 0.45))  # bright shore line
    return layer(fr)


face_lake, art_lake = lake_for('face'), lake_for('art')
b.add(face_lake, 'bg', only='face')
b.art(art_lake, 'bg')

# Foreground rocks at the corners.
rocks = Canvas()
RK = {"a": "#56606A", "b": "#7A8590", "c": "#363E48", "m": "#4F6A48", "M": "#6A8A58"}
rocks.blit(["...Mm......",
            "..bbbac....",
            ".bbaaacc...",
            "bbaaaaccc..",
            "baaaaaccccc"], 0, 59, RK)
rocks.blit(["...mM...",
            "..bbac..",
            ".bbaacc.",
            "baaacccc"], 56, 60, RK)
b.add(layer(rocks), 'deco')

# A loon floating and bobbing.
LOON = {"h": "#101418", "e": "#9A2422", "n": "#DCE6EA", "w": "#D6E2E6", "k": "#1A2026", "b": "#4A545C",
        "r": "#9ACDD4", "R": "#5FA2B0"}
BODY = ["..hh.......",
        "bbhe.......",
        "..hh.......",
        "..nhkkk....",
        "..hkwkwkwk.",
        "...kkkkkkkk"]
LX, LY = 34, 50   # top-left of the drawing at rest
WL = LY + 5       # waterline row across the body


def loon(c, k, u):
    bob = 1 if 5 <= k <= 12 else 0               # rides one slow swell per loop
    for ry, row in enumerate(BODY):
        for rx, ch in enumerate(row):
            if ch != '.':
                c.set(LX + rx, LY + ry + bob, LOON[ch])
    wide = 1 if k in (5, 6, 13, 14) else 0        # the ring spreads as it settles
    for x in range(LX + 1 - wide, LX + 12 + wide):
        c.set(x, WL + bob, LOON['r'] if LX + 3 <= x <= LX + 9 else LOON['R'])


b.add(layer(frames_of(loon)), 'anim')


# Art version: two distant birds over the lake, wings beating slowly.
def birds(c, k, u):
    flap(c, 42, 8, k, 0, "#3E5068")
    flap(c, 46, 11, k, 3, "#3E5068")


b.art(layer(frames_of(birds)), 'anim')

b.finish(BG, ("#FFFFFF", "#F2FAFF"),
         {"title": "Alpine Lake", "category": "nature",
          "description": "Snowy peaks mirrored in a still alpine lake, where a loon floats and bobs. #mountains #lake #pixelart"},
         speed_ms=170)
