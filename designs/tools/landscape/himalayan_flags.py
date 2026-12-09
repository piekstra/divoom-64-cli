import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mountains_kit import (Builder, Canvas, layer, frames_of, massif, assert_calm, mix, mul, noise, smooth, cloud,
                           flap, TAU, FRAMES)

b = Builder('himalayan-flags')
SKY = ("#0E3A8E", "#A4D2EE")
BG = {"gradient": list(SKY)}


def mid_floor(lo):
    return lambda x, y: y >= (lo if 12 <= x <= 52 else -99)


# Art version: a wisp of cloud low on the left.
wisp = Canvas()
cloud(wisp, 15, 20, [(0, 0, 4, 1.1), (3, -0.8, 2.6, 1.2)], "#E4F0FA", "#FAFDFF", "#BCD4E8")
b.art(layer(wisp), 'bg')

# The great wall of peaks far behind, low in the middle.
FAR = {"W": "#F4F8FD", "S": "#D2E0EE", "s": "#A2B8D4", "R": "#8698B4", "r": "#7084A4", "k": "#68809E"}
far = Canvas()
massif(far, [(16, 30, 1.0, 0.9), (27, 27, 0.9, 1.0), (38, 28, 1.0, 0.8), (49, 30, 0.9, 1.0)], 41, FAR, light=-1,
       snow_y=35, k=7, jag=1.2, x0=8, x1=58, lean=[-0.3] * 4, haze="#C4DCEE", haze_rows=5, keep=mid_floor(27),
       fingers=6)
# Art version: Everest's dark pyramid in the middle, a plume of spindrift streaming off its summit.
EV = {"W": "#F6FAFE", "S": "#D2DFEE", "s": "#97ACCA", "R": "#6E7A94", "r": "#545F7A", "k": "#4C5672"}
ever = Canvas()
massif(ever, [(16, 30, 1.0, 0.9), (49, 30, 0.9, 1.0)], 41, FAR, light=-1, snow_y=35, k=7, jag=1.2, x0=8, x1=58,
       lean=[-0.3] * 2, haze="#C4DCEE", haze_rows=5, fingers=6)
massif(ever, [(33, 9, 1.25, 1.1), (42, 17, 1.2, 1.1), (24, 21, 1.2, 1.0)], 41, EV, light=-1, snow_y=19, k=71,
       jag=1.0, x0=10, x1=56, lean=[-0.25, -0.3, -0.3], haze="#C4DCEE", haze_rows=7, fingers=9, cracks=0.05,
       slant=0.6)
b.add(layer(far), 'bg', only='face')
b.art(layer(ever), 'bg')
plume = Canvas()
for i in range(13):
    x = 34 + i
    y = 9 + i * 0.28 + 0.6 * math.sin(i / 2.2)
    a = 1 - i / 13
    plume.set(x, y, mix("#C8DCEE", "#F4F8FD", a))
    if i < 9:
        plume.set(x, y - 1, mix("#B4CCE4", "#E6EEF8", a))
    if 3 < i < 10:
        plume.set(x + 1, y + 1, "#B8CEE4")
b.art(layer(plume), 'bg')

# Huge white peaks rising at both sides.
NEAR = {"W": "#F8FBFF", "S": "#D4E0EE", "s": "#94A8C8", "R": "#6C6E7E", "r": "#4E5062", "k": "#3E4052"}
near = Canvas()
massif(near, [(3, 5, 1.0, 1.65), (-5, 10, 1, 1), (11, 21, 1.5, 1.7)], 44, NEAR, light=-1, snow_y=27, k=13,
       jag=1.1, x0=0, x1=26, lean=[-0.35, -0.3, -0.3], haze="#AFC6DC", haze_rows=6, keep=mid_floor(27),
       fingers=8, cracks=0.05, slant=0.6)
massif(near, [(60, 4, 1.95, 1.0), (52, 20, 1.6, 1.5), (68, 9, 1, 1)], 44, NEAR, light=-1, snow_y=26, k=37,
       jag=1.1, x0=36, x1=63, lean=[-0.3, -0.35, -0.3], haze="#AFC6DC", haze_rows=6, keep=mid_floor(27),
       fingers=8, cracks=0.05, slant=0.6)
assert_calm(far, near)
b.add(layer(near), 'bg')

# Brown moraine slopes and the high pasture in front.
land = Canvas()
for x in range(64):
    t1 = int(round(42 + 1.8 * math.sin(x / 7.5 + 0.5) + 0.8 * math.sin(x / 3.3)))
    for y in range(t1, 64):
        col = "#8A7864" if y < t1 + 2 else "#76664F"
        if noise(x, y, 5) < 0.1:
            col = "#9C8A72"
        land.set(x, y, col)
    t2 = int(round(48 + 1.5 * math.sin(x / 9.0 + 2.0) + 0.6 * math.sin(x / 4.1)))
    for y in range(t2, 64):
        d = (y - t2) / (64 - t2)
        col = mix("#7C8448", "#98A052", d)
        v = noise(x, y, 9)
        if v < 0.14:
            col = mul(col, 0.86)
        elif v > 0.92:
            col = mix(col, "#C4C27A", 0.5)
        land.set(x, y, col)
    land.set(x, t2, "#A8AC62")
b.add(layer(land), 'bg')

# Stones scattered in the pasture.
stones = Canvas()
for (x, y) in [(6, 60), (21, 58), (27, 62), (14, 55)]:
    stones.blit(["ab", "cc"], x, y, {"a": "#B4AC9C", "b": "#8E887C", "c": "#6A6458"})
b.add(layer(stones), 'deco')

# Prayer flags on a line slung between two poles, each pole on a cairn of mani stones.
FLAG = ["#2A62C8", "#F2F2EA", "#D8342C", "#2E9A48", "#F2C230"]
FLAG_D = ["#1E4A9A", "#C8CCC8", "#A82620", "#22763A", "#C89A20"]
P1, P2 = (4, 33), (59, 35)           # pole tops
POLE_BASE = 50


def line_y(x):
    t = (x - P1[0]) / (P2[0] - P1[0])
    return P1[1] + (P2[1] - P1[1]) * t + 7.5 * 4 * t * (1 - t)


def flags(c, k, u):
    for (px, py) in (P1, P2):
        for y in range(py - 1, POLE_BASE):
            c.set(px, y, "#6A4A30")
        c.set(px, py - 2, "#E8C860")                    # a little finial
        c.blit([".ab.", "abbc", "bbcc"], px - 1, POLE_BASE - 1,
               {"a": "#BCB4A4", "b": "#948C7E", "c": "#6E685C"})
    for x in range(P1[0] + 1, P2[0]):
        c.set(x, line_y(x), "#4A3A30")
    i = 0
    for x in range(P1[0] + 3, P2[0] - 3, 4):
        top = int(round(line_y(x + 1))) + 1
        col, dk = FLAG[i % 5], FLAG_D[i % 5]
        ph = (k / FRAMES - i * 0.09) * TAU
        sway = int(round(0.9 * math.sin(ph)))          # the bottom edge lifts and falls as a gust travels
        for dy in range(4):
            shift = sway if dy >= 2 else 0
            for dx in range(3):
                c.set(x + dx + shift, top + dy, dk if (dy == 3 or dx == 2) else col)
        i += 1


b.add(layer(frames_of(flags)), 'anim')

# A shaggy yak grazing at the right.
YK = {"h": "#3E2E24", "H": "#6E5442", "G": "#8A6C54", "f": "#4E3A2C", "F": "#2A1E16", "w": "#EDE2C8",
      "W": "#C8BA98", "k": "#2A1C14", "e": "#0E0806", "n": "#5A4A40", "m": "#E8E0D0", "o": "#140C08",
      "t": "#4E3A2C", "T": "#2A1E16"}
BODY = [".......GGG...........",
        "......GHHHG..........",
        ".....GHHhHHGGGG......",
        "....HHhhhhhhHHHHG....",
        "...Hhhhhhhhhhhhhhh...",
        "...hhhhhhhhhhhhhhhh..",
        "...hhhhhhhhhhhhhhhh..",
        "...fhhhhhhhhhhhhhhf..",
        "...ffhhfhhhhhfhhff...",
        "....fFfFfFffFfFfFf...",
        "....F.f.F....f.F.F...",
        ".....o.o......o.o...."]
HEAD = ["W...W",
        "W...W",
        ".WkW.",
        ".mmkh",
        ".mekh",
        ".kkh.",
        ".nn.."]
TAILS = [[(19, 6, 't'), (19, 7, 't'), (19, 8, 'T')],
         [(19, 6, 't'), (20, 7, 't'), (20, 8, 'T')],
         [(19, 5, 't'), (20, 6, 't'), (21, 6, 'T')]]
YX, YY = 38, 49      # hooves on row YY + 11
HEAD_SEQ = [0] * 5 + [1, 1, 0, 0, 1, 1] + [0] * 5          # nibbles: the head dips a pixel and back
TAIL_SEQ = [0] * 9 + [1, 2, 2, 1] + [0] * 3


def yak(c, k, u):
    c.blit(BODY, YX, YY, YK)
    c.blit(HEAD, YX - 1, YY + 4 + HEAD_SEQ[k], YK)
    for (x, y, ch) in TAILS[TAIL_SEQ[k]]:
        c.set(YX + x, YY + y, YK[ch])


shadow = Canvas()
for x in range(YX + 3, YX + 19):
    shadow.set(x, YY + 12, "#5E6634")
b.add(layer(shadow), 'bg')
b.add(layer(frames_of(yak)), 'anim')


# Art version: a lammergeier gliding a slow circle.
def vulture(c, k, u):
    x = 19 + 2.0 * math.cos(TAU * u)
    y = 9 + 0.8 * math.sin(TAU * u)
    rows = ["kk.....kk", "..kkkkk..", "....k...."] if k % 8 < 4 else ["k.......k", ".kkk.kkk.", "....k...."]
    c.blit(rows, int(round(x)) - 4, int(round(y)), {"k": "#2E2A30"})


b.art(layer(frames_of(vulture)), 'anim')

b.finish(BG, ("#FFFFFF", "#DDF0FF"),
         {"title": "Himalayan Prayer Flags", "category": "nature",
          "description": "Prayer flags flutter beneath towering Himalayan peaks while a shaggy yak grazes. #himalaya #prayerflags #pixelart"},
         speed_ms=170)
