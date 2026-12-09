import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from landkit import Builder, Grid, sprite, anim_sprite, frames_of, noise, FRAMES
from places_kit import sky, cloud, mix

b = Builder('hot-air-balloons')
HORIZON = 39

# Dawn: deep blue overhead, through lavender and rose to a pale gold rim.
b.add(sky([(0, '#232C66'), (9, '#36407E'), (18, '#5C5E9C'), (26, '#A07EAE'), (32, '#E09EA6'), (36, '#F8C0A0'),
           (HORIZON, '#FFDCA8')], 0, HORIZON + 1), 'bg')

# The sun just clearing the far plateau, its glow spreading along the rim.
b.add({"type": "circle", "x": 21, "y": 37, "r": 8, "color": "#FFD8A0", "fill": True, "opacity": 0.28}, 'bg')
b.add({"type": "circle", "x": 21, "y": 37, "r": 3, "color": "#FFF0C8", "fill": True}, 'bg')

# Far plateaus, hazy lavender, flat-topped.
far = Grid()
for x in range(64):
    h = 37 + (1 if 14 < x < 30 else 0) - (1 if 40 < x < 56 else 0)
    for y in range(int(h), HORIZON + 4):
        far.set(x, y, 'a' if y < h + 1 else 'b')
b.add(sprite(far, {"a": "#C9A8BE", "b": "#B496B0"}), 'bg')

TUFF = {"L": "#FADCB8", "l": "#EEC49E", "m": "#D8A88A", "s": "#B48C8C", "S": "#937484", "c": "#8A6A62",
        "C": "#6C5258", "w": "#6E4E58", "g": "#7C8860", "G": "#6C7854", "p": "#46583E", "P": "#5C7048",
        "d": "#9C8A6A"}


def chimney(g, cx, base, h, w, cap=True, caves=()):
    """A fairy chimney: a tuff cone lit from the left (east, the dawn), with a dark basalt cap."""
    top = base - h
    for y in range(top, base + 1):
        f = (y - top) / max(1, h)
        half = 0.9 + w * (f ** 1.5)
        for x in range(int(round(cx - half)), int(round(cx + half)) + 1):
            t = (x - (cx - half)) / max(1.0, 2 * half)
            c = 'L' if t < 0.22 else 'l' if t < 0.5 else 'm' if t < 0.72 else 's' if t < 0.9 else 'S'
            g.set(x, y, c)
    if cap:
        g.blit([".cCc.", "cccCC"], int(round(cx)) - 2, top - 2)
    for (dx, dy) in caves:
        g.set(int(round(cx)) + dx, top + dy, 'w')
        g.set(int(round(cx)) + dx, top + dy + 1, 'w')


def ridges(g, base_y, amp, k, x0=0, x1=63, y_end=63, flute=1.25):
    """Rolling tuff ridges, their slopes fluted by erosion into lit ribs and shadowed gullies."""
    tops = {}
    for x in range(x0, x1 + 1):
        t = base_y - amp * (0.6 * math.sin(x / 6.0 + k) + 0.4 * math.sin(x / 2.7 + 2 * k))
        tops[x] = int(round(t))
    for x in range(x0, x1 + 1):
        slope = tops.get(x + 1, tops[x]) - tops.get(x - 1, tops[x])
        f = math.sin(x * flute + k * 2.1)
        for y in range(tops[x], y_end + 1):
            d = y - tops[x]
            if d == 0:
                c = 'L' if slope >= 0 else 'l'
            elif f > 0.45:
                c = 'l' if slope >= 0 else 'm'
            elif f < -0.45:
                c = 's' if d > 2 else 'm'
            else:
                c = 'm' if slope >= 0 else 's'
            if y >= y_end - 1:
                c = 's' if c in 'lL' else 'S'
            g.set(x, y, c)
    return tops


ROSE = {"L": "#F6D4BC", "l": "#E8BCA6", "m": "#D2A496", "s": "#B48A92", "S": "#987A8C", "c": "#8A6A62",
        "C": "#6C5258", "w": "#7A5A66"}

# Middle distance: rose-tinted ridges with a few chimneys, then a nearer, creamier ridge.
mid = Grid()
tops = ridges(mid, 40, 2.2, 0.7, y_end=46)
for cx, h, w in [(15, 8, 2.0), (18, 6, 1.6), (44, 8, 2.0), (47, 5, 1.5)]:
    chimney(mid, cx, tops[cx] + 2, h, w, caves=[(0, 4)] if h > 7 else [])
b.add(sprite(mid, ROSE), 'bg')
mid2 = Grid()
tops2 = ridges(mid2, 46, 1.8, 2.9, y_end=50, flute=1.05)
for cx, h, w in [(30, 7, 1.8), (34, 5, 1.4)]:
    chimney(mid2, cx, tops2[cx] + 2, h, w, caves=[(0, 3)])
b.add(sprite(mid2, TUFF), 'bg')

# The valley floor: orchards and vines still in the dawn shade, a dusty track.
floor = Grid()
for y in range(49, 64):
    for x in range(64):
        v = noise(x // 2, y // 2, 5)
        c = 'g' if v < 0.55 else 'G'
        if noise(x, y, 6) < 0.07:
            c = 'p'
        floor.set(x, y, c)
for x in range(64):
    y = int(round(56 + 2.0 * math.sin(x / 9.0 + 1.0)))
    floor.set(x, y, 'd')
b.add(sprite(floor, TUFF), 'bg')

# Near rocks: tall chimneys framing the corners, a low ridge across the front.
near = Grid()
ridges(near, 60, 2.0, 2.3, y_end=63)
chimney(near, 4, 63, 30, 5.0, caves=[(-1, 9), (1, 15), (-2, 21)])
chimney(near, 10, 63, 19, 3.2, caves=[(0, 8)])
chimney(near, 59, 63, 26, 4.6, caves=[(1, 10), (-1, 16)])
chimney(near, 52, 63, 15, 2.8, caves=[(0, 6)])
for px, top in [(24, 50), (28, 52), (40, 51)]:      # poplars
    near.vline(px, top, 60, 'p')
    near.vline(px - 1, top + 2, 58, 'p')
    near.vline(px + 1, top + 3, 57, 'P')
b.add(sprite(near, TUFF), 'bg')


def balloon(g, cx, top, r, colors, basket_gap=2, pattern=None):
    """A hot-air balloon: a round crown tapering to the skirt, striped gores, lit from the left;
    ropes down to a wicker basket."""
    small = {1: [1, 1, 0], 2: [1, 2, 2, 2, 1, 0]}
    rows = len(small[r]) if r in small else int(round(r * 2.4))
    for i in range(rows):
        y = top + i
        if r in small:
            hw = small[r][i]
        else:
            if i <= r:
                half = math.sqrt(max(0.0, r * r - (r - i - 0.5) ** 2))
            else:
                half = r * (1 - (i - r) / (rows - r) * 0.72)
            hw = int(round(half - 0.2))
        for x in range(cx - hw, cx + hw + 1):
            gore = (x - cx + 40) // 2 % len(colors[0]) if pattern is None else int(pattern[x - cx + len(pattern) // 2])
            c = colors[1][gore] if x < cx - r * 0.3 else colors[2][gore] if x > cx + r * 0.4 else colors[0][gore]
            g.set(x, y, c)
    sy = top + rows
    g.set(cx - 1, sy, 'q')
    g.set(cx + 1, sy, 'q')
    g.hline(cx - 1, cx + 1, sy + basket_gap - 1, 'k')
    g.hline(cx - 1, cx + 1, sy + basket_gap, 'K')


BAL = {"r": "#D8483C", "R": "#F0705A", "1": "#A83430", "y": "#F2BC40", "Y": "#FFD878", "2": "#C08C30",
       "b": "#3E6CC8", "B": "#6A96E6", "3": "#2C4E98", "e": "#EEDDB8", "E": "#FFF0D2", "4": "#C2B094",
       "o": "#E8803A", "O": "#FFA45E", "5": "#B85E2A", "v": "#5AA05A", "V": "#84C47A", "6": "#3E7A44",
       "q": "#5A4438", "k": "#8A5A34", "K": "#6A4228"}
RED_YEL = ("ry", "RY", "12")
BLUE = ("be", "BE", "34")
ORANGE = ("ov", "OV", "56")

# Art version only: more balloons further off, higher in the dawn sky.
PURPLE = ("ux", "UX", "78")
TEAL = ("ty", "TY", "92")
fars = Grid()
balloon(fars, 24, 9, 2, PURPLE, pattern="01010")
balloon(fars, 44, 17, 2, TEAL, pattern="10001")
balloon(fars, 33, 4, 1, RED_YEL, basket_gap=1, pattern="010")
b.art(sprite(fars, dict(BAL, u="#8A5AC0", U="#AE84E0", **{"7": "#64409A"}, x="#F2C850", X="#FFE08A",
                       **{"8": "#C49A34"}, t="#3AA6A0", T="#66CCC2", **{"9": "#2A7C7A"})), 'deco')

# Three balloons drifting at dawn, each bobbing slowly on its own beat.
for cx, top, r, cols, pat, amp, ph in [(6, 5, 4, RED_YEL, None, 1.0, 0.0), (58, 11, 3, BLUE, "0010100", 1.0, 0.45),
                                         (37, 28, 2, ORANGE, "10101", 0.6, 0.75)]:
    def draw(g, k, u, cx=cx, top=top, r=r, cols=cols, pat=pat, amp=amp, ph=ph):
        dy = int(round(amp * math.sin(2 * math.pi * (u + ph))))
        balloon(g, cx, top + dy, r, cols, pattern=pat)
    b.add(anim_sprite(frames_of(draw), BAL), 'anim')

b.finish({"gradient": ["#232C66", "#FFDCA8"]}, ("#FFF6E8", "#FFE0C4"),
         {"title": "Hot Air Balloons", "category": "default",
          "description": "Colourful hot-air balloons float over the fairy chimneys of Cappadocia at dawn. #cappadocia #balloons #pixelart"},
         speed_ms=180)
