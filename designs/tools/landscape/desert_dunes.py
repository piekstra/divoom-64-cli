import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from landkit import Builder, Grid, sprite, anim_sprite, frames_of, noise, FRAMES
from places_kit import sky, cloud, flap_bird

b = Builder('desert-dunes')

# Late-morning sky: deep azure overhead, pale and hazy over the sand.
b.add(sky([(0, '#174C9C'), (12, '#2C68B4'), (24, '#5592CC'), (32, '#94C2E2'), (38, '#CFE4EC')], 0, 40), 'bg')

# The sun high in the left corner.
b.add({"type": "circle", "x": 6, "y": 8, "r": 4, "color": "#FFF0C0", "fill": True, "opacity": 0.35}, 'bg')
b.add({"type": "circle", "x": 6, "y": 8, "r": 3, "color": "#FFF8E2", "fill": True}, 'bg')


# Art version only: two small fair-weather clouds drifting high over the dunes.
clouds = Grid()
cloud(clouds, [(25, 13, 4.5, 1.8), (29, 11.5, 3.5, 2.6), (33, 13, 4, 1.6)])
cloud(clouds, [(46, 22, 3.5, 1.4), (49, 21, 2.6, 1.9), (52, 22.3, 2.6, 1.1)])
b.art(sprite(clouds, {"k": "#C6D8EC", "c": "#E6EFF8", "C": "#F8FBFF"}), 'bg')


def dune(g, px, py, wl, hl, wr, hr, ridge, y_end=63, x0=0, x1=63):
    """A dune: a gentle sunlit windward slope left of the peak, and right of a crisp crest line
    running down from the peak, the shadowed slip face."""
    for x in range(x0, x1 + 1):
        if x <= px:
            f = min(1.0, (px - x) / wl)
            top = py + hl * (f ** 1.7)
        else:
            f = min(1.0, (x - px) / wr)
            top = py + hr * (1 - (1 - f) ** 1.4)
        top = int(round(top))
        for y in range(top, y_end + 1):
            rx = px + ridge(max(0, y - py))
            if x > rx:
                c = 'S' if x < rx + 1.5 else 's'
            else:
                d = rx - x
                c = 'c' if d < 1.0 else 'l' if d < 12 + (y - py) * 0.8 + 5 * (noise(x // 2, y, 31) - 0.5) else 'm'
                if y == top:
                    c = 'c'
            g.set(x, y, c)


# Far dunes, pale and hazy.
far = Grid()
dune(far, 9, 31, 12, 5, 12, 6, lambda d: d * 0.7, x0=0, x1=26)
dune(far, 37, 31, 14, 6, 14, 7, lambda d: d * 0.6 + math.sin(d / 3.0), x0=20, x1=52)
dune(far, 60, 33, 10, 4, 8, 4, lambda d: d * 0.6, x0=48, x1=63)
b.add(sprite(far, {"c": "#F8E2BC", "l": "#EECB9C", "m": "#E4BC8E", "S": "#C9987A", "s": "#D3A684"}), 'bg')

# Middle dunes, warmer and sharper.
mid = Grid()
dune(mid, 19, 37, 20, 6, 16, 8, lambda d: d * 0.55 + 1.6 * math.sin(d / 3.5), x0=0, x1=42)
dune(mid, 51, 36, 13, 7, 14, 7, lambda d: d * 0.5 + 1.2 * math.sin(d / 3.0), x0=36, x1=63)
b.add(sprite(mid, {"c": "#FFE0A2", "l": "#F5C273", "m": "#EAAE5E", "S": "#B06A38", "s": "#C27C44"}), 'bg')

# The near dune: a broad sunlit slope rising to a crest on the right.
near = Grid()
dune(near, 44, 45, 44, 7, 22, 9, lambda d: d * 0.75 + 1.5 * math.sin(d / 3.2), x0=0, x1=63)
# wind ripples across the lit face
for (x, y) in list(near.lit()):
    if near.get(x, y) in 'lm' and y > 50 and (x * 0.3 + y + 1.4 * math.sin(x / 5.0)) % 4.5 < 0.8:
        near.set(x, y, 'r')
# the camel's soft shadow on the sand
for x in range(11, 33):
    f = abs(x - 21) / 11
    if f < 1:
        near.set(x, 60, 'h')
        if f < 0.8:
            near.set(x + 1, 61, 'r')
b.add(sprite(near, {"c": "#FFE6AE", "l": "#FAC874", "m": "#EFB25E", "S": "#A65E2C", "s": "#B86E36",
                    "r": "#E6A456", "h": "#C9884A"}), 'bg')


# Sand wisps blowing off the crests, downwind to the right.
def skyline(g):
    out = {}
    for x in range(64):
        for y in range(64):
            if g.get(x, y) != '.':
                out[x] = y
                break
    return out


TOPS = {'mid': skyline(mid), 'near': skyline(near)}
# (which dune grid, crest x, how far the sand streams, loop phase)
WISPS = [('mid', 19, 9, 0.0), ('mid', 51, 10, 0.35), ('near', 44, 12, 0.7)]


def wisps(g, k, u):
    """Sand streaming off each crest and sliding down just under the slip face's edge."""
    for which, cx, ln, ph in WISPS:
        tops = TOPS[which]
        for j in range(3):
            t = (u + ph + j / 3) % 1.0
            for s in range(3):
                tt = t - s * 0.05
                if tt < 0:
                    continue
                x = int(round(cx + 1 + tt * ln))
                y = tops.get(x, 63) + 1 + int(round(tt * 1.6 - 0.9 * math.sin(math.pi * tt)))
                g.set(x, y, 'a' if tt < 0.5 else 'b' if tt < 0.8 else 'c')


b.add(anim_sprite(frames_of(wisps), {"a": "#FFF8E6", "b": "#F8DDB0", "c": "#E2B47E"}, opacity=0.85), 'bg')

# A camel resting on the warm sand, chewing.
CAM = {"H": "#D49C5E", "B": "#AE7642", "b": "#8A582E", "d": "#6A4426", "e": "#24160C", "m": "#7A5030",
       "o": "#5A3A20"}
CAMEL = ["...................od..",
         "..........HHH.....HHBB.",
         "........HHBBBHH...BBeBB",
         ".......HBBBBBBBH..BBBbm",
         "......HBBBBBBBBBH.Bb...",
         "....HHBBBBBBBBBBB.Bb...",
         "..HHBBBBBBBBBBBBBBBb...",
         ".oBBBBBBBBBBBBBBBBb....",
         "obBBBBBBBBBBBBBBBBb....",
         ".bbbbbbbbbbbbbbbbbb....",
         "..ddd..ddd...ddd.dd...."]
CHEW = list(CAMEL)
CHEW[3] = ".......HBBBBBBBH..BBBb."
CHEW[4] = "......HBBBBBBBBBH.Bbbm."
CX, CY = 10, 50


def camel(g, k, u):
    g.blit(CHEW if (k < 10 and k % 4 in (1, 2)) else CAMEL, CX, CY)


b.add(anim_sprite(frames_of(camel), CAM), 'anim')



# Art version only: a pair of falcons riding the thermals, wings beating now and then.
def falcons(g, k, u):
    for i, (x, y) in enumerate([(41, 6), (48, 9)]):
        dy = int(round(0.7 * math.sin(2 * math.pi * u + i * 2.1)))
        flap_bird(g, x, y + dy, k, phase=i * 4, period=16, ch='f')


b.art(anim_sprite(frames_of(falcons), {"f": "#2A3550"}), 'anim')

b.finish({"gradient": ["#174C9C", "#CFE4EC"]}, ("#FFFDF4", "#FFEEC4"),
         {"title": "Desert Dunes", "category": "nature",
          "description": "A camel rests and chews among golden dunes while sand wisps blow off the crests. #desert #dunes #pixelart"},
         speed_ms=160)
