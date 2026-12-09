import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from landkit import Builder, Grid, sprite, anim_sprite, frames_of, noise, smooth, FRAMES  # noqa: E402
from water_kit import paint, paint_frames, ramp, mix, wave, rgb  # noqa: E402

b = Builder('glacier-bay')

WATER = 41        # where the glacier face meets the bay
FACE_TOP = 31     # top of the ice cliff in the middle

SKY = [(0, '#161E40'), (10, '#222A54'), (20, '#363868'), (26, '#6A5482'), (31, '#B07490'), (36, '#E4A098')]


import numpy as np  # noqa: E402

LEFT = [(-3, 11), (3, 5), (6, 11), (8, 12), (11, 21), (12, 26.5), (16, 32), (22, 41.5)]
RIGHT = [(42, 41.5), (48, 33), (52, 26.5), (53, 22), (55, 17), (57, 16), (61, 8), (64, 11), (67, 14)]


def left_ridge(x):
    return float(np.interp(x, *zip(*LEFT), right=99)) + 0.7 * (smooth(x, 3, 1.5) - 0.5)


def right_ridge(x):
    return float(np.interp(x, *zip(*RIGHT), left=99)) + 0.7 * (smooth(x, 6, 1.5) - 0.5)


def glacier_top(x):
    return 27.5 + 0.8 * smooth(x, 4, 5)


def face_top(x):
    return FACE_TOP + 1.2 * smooth(x, 8, 4) + 0.6 * math.sin(x * 1.3)


def mountain(x, y, top, side):
    d = y - top
    sl = 15 + 5 * smooth(x, 9 + side, 3)          # snowline
    gully = noise(x, 3, 5 + side) > 0.78
    if y < sl or (gully and y < sl + 4) or (d < 1.2 and y < sl + 5):
        snow = mix('#B6B2D8', '#D4CCE6', noise(x // 2, y // 2, 7 + side))
        if d < 2.2 and y < sl:
            snow = mix(snow, '#F0C6D4', 0.75)  # the afterglow on the ridge
        elif noise(x, y, 8 + side) < 0.22:
            snow = mix(snow, '#7C78A8', 0.7)
        return snow
    rock = rgb('#2A2C3E')
    if (x * (1 if side else -1) + 2 * y) % 7 == 0:
        rock = rgb('#383A52')
    elif noise(x, y, 9 + side) < 0.12:
        rock = rgb('#1E2030')
    if d < 1.0:
        rock = mix(rock, '#6A5A80', 0.5)
    return rock


def scene(x, y):
    c = ramp(SKY, y)
    # first stars and the moon, only in the corners
    if (x < 11 or x > 53) and y < 16 and noise(x, y, 1) > 0.975:
        c = mix(c, '#F0F0FF', 0.7)
    lt, rt = left_ridge(x), right_ridge(x)
    gt = glacier_top(x)
    if y >= gt and lt > y and rt > y:
        # the glacier's upper surface receding into the valley, lit pink by the afterglow
        c = mix('#C8B4D4', '#9CB4D6', min(1, (y - gt) / 4))
        if (int(y * 2.3 + x * 0.3)) % 4 == 0:
            c = mix(c, '#7C90BC', 0.5)
    ft = face_top(x)
    if y >= ft and y < WATER:
        # the ice cliff: blue-white columns and crevasses
        col = noise(x, 0, 11)
        dpt = (y - ft) / (WATER - ft)
        c = mix('#B4D2EA', '#7AA8D4', dpt * 0.8 + 0.2 * col)
        if col < 0.22:
            c = mix(c, '#4E7AB4', 0.7)
        elif col > 0.85 and dpt < 0.6:
            c = mix(c, '#E4F0FA', 0.7)
        if y < ft + 1:
            c = rgb('#E8E4F2')
        if y >= WATER - 1:
            c = mix(c, '#3E5A8A', 0.6)
    if y >= lt:
        c = mountain(x, y, lt, 0)
    if y >= rt:
        c = mountain(x, y, rt, 1)
    if y >= WATER:
        d = y - WATER
        c = mix('#22305A', '#141E3A', min(1, d / 18))
        # reflections: the ice face's pale columns and the glow, broken by ripples
        my = WATER - 1 - d * 0.9
        rip = (int(y) * 5 + x // 3) % 7
        if left_ridge(x) <= my or right_ridge(x) <= my:
            c = mix(c, '#0E1426', 0.2)
        elif d < 9 and my >= face_top(x) and rip > 2:
            c = mix(c, '#7A9CC8', 0.42 * (1 - d / 9))
        elif rip == 3 and d > 4:
            c = mix(c, '#B07490', 0.2)
    return c


b.add(paint(scene), 'bg')


def is_sky(x, y):
    return y < left_ridge(x) and y < right_ridge(x) and y < glacier_top(x)


# Art version: a faint aurora curtain swaying slowly over the glacier, and more stars.
def aurora(x, y, k):
    u = k / FRAMES
    base = 17 + 2.5 * math.sin(x / 8.0 + 2 * math.pi * u) + 1.2 * math.sin(x / 3.7 - 2 * math.pi * u)
    h = y - base  # negative above the curtain's lower edge
    if not is_sky(x, y) or h > 0.5 or h < -9:
        return None
    ray = 0.6 + 0.4 * math.sin(x * 1.7 + 2 * math.pi * u * 2)
    v = (1 + h / 9) * ray * min(1, max(0, 1 - abs(x - 32) / 26))
    if v < 0.18:
        return None
    return mix('#1E3A5A', '#5AE6A8', min(1, v * 1.1))


b.art(paint_frames(aurora, opacity=0.55), 'bg')
stars = Grid()
for sx, sy in [(16, 3), (25, 6), (34, 2), (41, 7), (48, 3), (20, 11), (45, 13), (30, 9), (38, 12)]:
    stars.set(sx, sy, 's' if (sx + sy) % 3 else 'S')
b.art(sprite(stars, {"s": "#C8CCE8", "S": "#F4F4FF"}), 'bg')

# the crescent moon, top right
moon = Grid()
moon.blit([".mm.",
           "m...",
           "m...",
           ".mm."], 55, 3)
moon.set(55, 4, 'M')
moon.set(55, 5, 'M')
b.add(sprite(moon, {"m": "#F2EED8", "M": "#FFFFF0"}), 'deco')

# ---- floating ice on the bay: flat-topped bergs, a pale skirt showing under the water
ice = Grid()
ICE = {"w": "#DCECF8", "i": "#A8C8E6", "I": "#6E96C8", "s": "#3E7A9A", "u": "#2A4A78"}
BERGS = [  # waterline y, left x, rows of (left inset, right inset) from the top down
    (48, 3, [(3, 4), (1, 1), (0, 0)], 13),
    (45, 20, [(1, 1), (0, 0)], 6),
    (44, 50, [(0, 1)], 4),
    (57, 31, [(2, 1), (0, 0)], 8),
    (52, 54, [(1, 0), (0, 0)], 6),
    (59, 15, [(0, 0)], 4),
]
for wy, x0, rows, w in BERGS:
    top = wy - len(rows)
    for r, (li, ri) in enumerate(rows):
        y = top + r
        for x in range(x0 + li, x0 + w - ri):
            frac = (x - x0) / w
            ch = 'w' if r == 0 else ('i' if frac < 0.55 else 'I')
            ice.set(x, y, ch)
    # the waterline shadow and the pale underwater skirt
    for x in range(x0, x0 + w):
        ice.set(x, wy + 1, 's')
b.add(sprite(ice, ICE), 'deco')

# ---- an orca's dorsal fin rising and sinking
ORCA = {"k": "#0C1018", "K": "#2A3446", "g": "#8E98AA", "w": "#9CB4D0"}
FIN = ["....k",
       "...kk",
       "...kk",
       "..kkk",
       "..kkK",
       ".kkkK",
       "kkkkkkg.",
       "kkkkkkkgk"]


def orca(g, k, u):
    x0, wl = 25, 51  # waterline
    # rises over frames 2..8, sinks over 8..14, hidden for the rest
    h = 0.0
    if 2 <= k <= 14:
        h = math.sin(math.pi * (k - 2) / 12) * len(FIN)
    show = int(round(h))
    for ry, row in enumerate(FIN):
        y = wl - len(FIN) + ry + (len(FIN) - show)
        if y >= wl:
            continue
        for rx, ch in enumerate(row):
            if ch != '.':
                g.set(x0 + rx, y, ch)
    # ripples where it breaks the surface
    if show > 0:
        for dx in (-2, -1, 10, 11):
            g.set(x0 + dx, wl, 'w')
    if 0 < show < 4 or k in (14, 15):
        g.set(x0 + 3, wl, 'w')
        g.set(x0 + 5, wl, 'w')


b.add(anim_sprite(frames_of(orca), ORCA), 'anim')

# ---- a kayaker paddling slowly in place
KAYAK = {"r": "#E0603A", "R": "#A83E2A", "j": "#F2C84A", "J": "#C89A30", "h": "#E8C0A0", "H": "#2A3A5A",
         "p": "#D8CCB0", "B": "#F2EAD6", "w": "#7A9CC8"}
STROKE_L = ["..........B..",
            "......H..p...",
            "......h.p....",
            ".....jjp.....",
            "....pjJ......",
            "...p.jJ......",
            "..B..........",
            "rrrrrrrrrrrrr",
            ".RRRRRRRRRRR."]
STROKE_R = ["..B..........",
            "...p..H......",
            "....p.h......",
            ".....pjj.....",
            "......jJp....",
            "......jJ.p...",
            "..........B..",
            "rrrrrrrrrrrrr",
            ".RRRRRRRRRRR."]


def kayak(g, k, u):
    rows = STROKE_L if (k // 4) % 2 == 0 else STROKE_R
    g.blit(rows, 39, 47)
    # the paddle's splash beside the hull
    sx = 41 if rows is STROKE_L else 49
    if k % 4 in (0, 1):
        g.set(sx, 55, 'w')


b.add(anim_sprite(frames_of(kayak), KAYAK), 'anim')

b.finish("#161E40", ("#FFFFFF", "#F4CEDA"),
         {"title": "Glacier Bay", "category": "nature",
          "description": "Twilight over a blue glacier and its icy bay, where a kayaker paddles and an orca's fin "
                         "breaks the calm water. #glacier #alaska #pixelart"},
         speed_ms=170)
