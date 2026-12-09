import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from landkit import Builder, Grid, sprite, anim_sprite, frames_of, noise, smooth, FRAMES  # noqa: E402
from water_kit import paint, paint_frames, ramp, mix, wave  # noqa: E402

b = Builder('kelp-otter')
HORIZON = 32

SKY = [(0, '#2A6CB0'), (12, '#3A7EC0'), (24, '#4884C0'), (28, '#7CA8D2'), (32, '#BCD4E2')]
SEA_FAR, SEA_MID, SEA_NEAR = '#7FA9BE', '#2E7898', '#1B5A7C'


def far_coast(x):
    return 28.5 - 2.6 * smooth(x, 2, 9) - 1.2 * smooth(x, 6, 4)


def headland(x):
    # rises toward the right edge; never above y 26 left of x 53
    if x < 40:
        return 99
    t = (x - 40) / 23
    top = 31 - 13 * t ** 1.6 - 2.2 * smooth(x, 4, 3) + 0.8
    return max(top, 26.2) if x <= 52 else top


def sky_coast(x, y):
    if y >= HORIZON:
        return SEA_MID
    c = ramp(SKY, y)
    # a soft glow round the morning sun, upper left
    d = math.hypot(x - 5, y - 5)
    c = mix(c, '#CFE4F2', 0.35 * max(0, 1 - d / 12))
    if y >= far_coast(x):
        c = mix('#A6B8CA', '#B8C8D6', (y - far_coast(x)) / 6)
    h = headland(x)
    if y >= h:
        c = mix('#8298AE', '#97AABC', min(1, (y - h) / 8))
        if y >= HORIZON - 1:
            c = '#D2E0E8'
    return c


b.add(paint(sky_coast), 'bg')

# Art version: two soft clouds drifting in the open sky.
clouds = Grid()
for cx, cy, rx, ry in [(24, 14, 6, 2.2), (29, 13, 4, 2.6), (19, 15, 3, 1.4), (45, 8, 4, 1.6), (49, 7.5, 3, 1.8),
                       (52, 9, 3, 1.2)]:
    clouds.ellipse(cx, cy, rx, ry, 'c')
for (x, y) in clouds.lit():
    if clouds.get(x, y - 1) == '.':
        clouds.set(x, y, 'C')
    elif clouds.get(x, y + 1) == '.':
        clouds.set(x, y, 'k')
b.art(sprite(clouds, {"c": "#DCEAF4", "C": "#F6FAFC", "k": "#B4CCE0"}), 'bg')

# The sun, small and pale, in the corner.
b.add({"type": "circle", "x": 5, "y": 5, "r": 3, "color": "#FFF4D2", "fill": True}, 'deco')

# ---- the sea: swells rolling toward us, one wavelength per loop
def depth(y):
    return 176.0 / (y - HORIZON + 21.7)


def phase(x, y, u):
    return depth(y) + 0.10 * math.sin(x / 9.0 + 0.7) + 0.05 * math.sin(x / 3.3) + u


def sea(x, y, k):
    if y < HORIZON:
        return None
    u = k / FRAMES
    t = (y - HORIZON) / (63 - HORIZON)
    base = ramp([(0, SEA_FAR), (0.22, SEA_MID), (1, SEA_NEAR)], t)
    p0, p1 = phase(x, y, u), phase(x, y + 1, u)
    amp = min(1, t * 3)
    # a crest crosses between this row and the next: a thin bright line, broken here and there
    if math.floor(p0) != math.floor(p1) and amp > 0.2:
        if noise((x + 3 * y) // 3, 1, 5) < 0.78:
            return mix(base, '#A8D4E2', 0.7 * amp)
        return mix(base, '#5C9EBA', 0.5 * amp)
    f = p0 - math.floor(p0)
    if f > 0.78:  # the face of the swell just before the crest, a touch lighter
        return mix(base, '#4A90B0', 0.45 * amp)
    if f < 0.18:  # the back of the crest, in shadow
        return mix(base, '#174C6C', 0.5 * amp)
    return base


b.add(paint_frames(sea), 'bg')


def swell(x, y, k):
    """-1..1: how high the swell is at (x, y) in frame k: 1 as a crest passes."""
    f = phase(x, y, k / FRAMES)
    return math.cos(2 * math.pi * f)


# ---- floating kelp: golden mats with holes, a few trailing blades and bulbs
KELP = {"k": "#4A3E12", "K": "#7A6420", "L": "#A8882C", "B": "#D4B248"}
kelp = Grid()
MATS = [  # centre, half-width, half-height, seed
    (5, 45, 6, 2.2, 1), (50, 44, 6, 2.0, 2), (15, 58, 9, 3.0, 3), (47, 59, 8, 2.8, 4), (31, 37, 3, 1.0, 5),
    (60, 51, 4, 1.6, 6), (2, 37, 3, 1.0, 7),
]
for cx, cy, rx, ry, seed in MATS:
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
            v = noise(x // 2, y, seed)
            w = noise(x, y, seed + 1)
            if d <= 1 and v > 0.12 + 0.55 * d * d:
                top = ((x - cx) / rx) ** 2 + ((y - 1 - cy) / ry) ** 2 > 1 or kelp.get(x, y - 1) == '.'
                kelp.set(x, y, 'L' if top and w > 0.3 else ('k' if w < 0.3 else 'K'))
    # blades trailing out either side
    for side in (-1, 1):
        ln = int(rx * 0.6) + 1
        for j in range(ln):
            x = cx + side * (rx + j)
            y = cy + (0.5 if side > 0 else -0.5) + 0.6 * math.sin(j * 0.9 + seed)
            kelp.set(x, y, 'K' if j < ln - 1 else 'L')
    for j in range(int(rx // 2)):
        bx = cx + (noise(j, seed, 8) - 0.5) * 2 * rx * 0.8
        by = cy + (noise(j, seed, 9) - 0.5) * 2 * ry * 0.6
        kelp.set(bx, by, 'B')
b.add(sprite(kelp, KELP), 'deco')

# ---- the sea otter, on its back, paws on its chest, bobbing with the swell
OTTER = {"d": "#2E1C12", "b": "#5A3824", "B": "#7A5034", "h": "#9C7450",
         "H": "#C9B293", "F": "#E2D4BA", "g": "#8C7860", "e": "#120A06", "n": "#1E140E",
         "p": "#3E2618", "s": "#E8DED0", "S": "#B8A896"}

BODY = ["..gHHg......................",
        ".gHFFFHg....................",
        "gHFFeFHhb..sS...............",
        "nFFFFHhbbBpssp.......dd.....",
        ".gHHHhbBBhhhhhBBBBbbbdd.....",
        "..ggbbBBBBBBBBBBBBBBbbbbdddd",
        "....bbbbbbbbbbbbbbbbbbbb....",
        ]


def otter(g, k, u):
    lift = swell(28, 48, k)
    dy = -1 if lift > 0.5 else (1 if lift < -0.5 else 0)
    ox, oy = 17, 43 + dy
    g.blit(BODY, ox, oy)


b.add(anim_sprite(frames_of(otter), OTTER), 'anim')

# Art version: two gulls gliding in place, wings beating slowly.
GULL = {"w": "#F4F6F8", "W": "#B8C2CC", "b": "#6A7684"}
POSES = [["w...w", ".w.w.", "..b.."], [".....", "wWbWw", "....."], ["..b..", ".W.W.", "W...W"], [".....", "wWbWw", "....."]]


def gulls(g, k, u):
    for gx, gy, ph in [(33, 19, 0), (40, 15, 2)]:
        pose = POSES[((k // 4) + ph) % 4]
        g.blit(pose, gx, gy + round(0.6 * wave(u, ph / 4)))


b.art(anim_sprite(frames_of(gulls), GULL), 'anim')

b.finish("#2E7898", ("#FFFFFF", "#FFF2CC"),
         {"title": "Kelp Forest Otter", "category": "nature",
          "description": "A sea otter naps on its back among the kelp, rocking gently on a morning swell. "
                         "#seaotter #ocean #pixelart"},
         speed_ms=170)
