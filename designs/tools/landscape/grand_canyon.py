import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mountains_kit import (Builder, Canvas, layer, frames_of, assert_calm, mix, mul, noise, smooth, cloud, TAU,
                           FRAMES)

b = Builder('grand-canyon')
SKY = ("#2A3A78", "#FAB462")
BG = {"gradient": list(SKY)}
HAZE = "#E8A88A"

# The canyon's rock layers from the rim down: (rows, widening per row, lit colour, shadow colour).
STRATA = [
    (2, 0.0, "#F4CC94", "#A87482"),    # Kaibab limestone cap
    (2, 0.6, "#EAB27C", "#966078"),    # Toroweap slope
    (3, 0.0, "#F0C088", "#9C6A7C"),    # Coconino sandstone cliff
    (3, 0.9, "#DA7A50", "#82445C"),    # Hermit shale slope
    (4, 0.35, "#C8663E", "#743A54"),   # Supai ledges
    (5, 0.0, "#C0543A", "#68304C"),    # Redwall cliff
    (3, 1.3, "#A88460", "#5C4652"),    # Tonto platform
    (6, 0.25, "#6A4248", "#3E2A3C"),   # inner gorge schist
]


def butte(c, cx, top, half, base, haze=0.0, k=0, lit_right=True, strata=STRATA, rough=0.6, keep=None):
    """A stepped mesa: a flat cap of half-width `half`, widening down through the strata to `base`."""
    rows = []
    w = half
    for thick, widen, lit, shade in strata:
        for i in range(thick):
            rows.append((w, lit, shade, i == 0))
            w += widen
    while len(rows) < base - top + 1:
        w += 0.25
        rows.append((w, strata[-1][2], strata[-1][3], False))
    for j, (w, lit, shade, edge) in enumerate(rows):
        y = top + j
        if y > base:
            break
        wl = w + rough * (smooth(y, k + 1, 2.0) - 0.5) * 2
        wr = w + rough * (smooth(y, k + 2, 2.0) - 0.5) * 2
        for x in range(int(round(cx - wl)), int(round(cx + wr)) + 1):
            if keep and not keep(x, y):
                continue
            right = x >= cx + (j * 0.15 if lit_right else -j * 0.15)
            col = lit if right == lit_right else shade
            if edge and right == lit_right:
                col = mix(col, "#FFE2B0", 0.3)            # each ledge catches the low sun
            if noise(x, y, k + 5) < 0.07:
                col = mul(col, 0.9)
            if haze:
                col = mix(col, HAZE, haze)
            c.set(x, y, col)


def mid_ok(x, y):
    return y >= 27 if 12 <= x <= 52 else True


# Art version: two small clouds glowing gold.
clouds = Canvas()
cloud(clouds, 22, 8, [(0, 0, 3.6, 1.2), (3, -1, 2.6, 1.4), (6, 0, 2.4, 1.0)], "#F6C49A", "#FFE6C0", "#C88A8E")
cloud(clouds, 42, 13, [(0, 0, 3.0, 1.1), (2.5, -0.9, 2.2, 1.3), (5, 0, 2.0, 0.9)], "#F6C49A", "#FFE6C0", "#C88A8E")
b.art(layer(clouds), 'deco')

# The low sun, half behind the far rim at the right.
sun = Canvas()
sun.ellipse(58, 27, 3.6, 3.6, "#FFD88A")
sun.ellipse(58, 27, 2.5, 2.5, "#FFF2C8")
b.add(layer(sun), 'bg')

# The far (North) rim: one long, hazy plateau.
far = Canvas()
for x in range(64):
    top = 30 + (1 if noise(x // 3, 0, 4) < 0.25 else 0)
    for y in range(top, 40):
        band = (y - top)
        col = ["#E2A890", "#D89488", "#CC8484", "#C07882", "#B4707E", "#A8687A"][min(5, band // 2)]
        far.set(x, y, col)
b.add(layer(far), 'bg')

# The Tonto platform on the canyon floor, cut by a winding inner gorge with the river at its bottom.
floor = Canvas()
for x in range(8, 58):
    for y in range(47, 64):
        t = (y - 47) / 16
        col = mix("#A8845E", "#6E5048", t)                # lit near the sun, dusky lower down
        if (y + x // 6) % 4 == 0 and smooth(x, y, 2.0) > 0.45:
            col = mix(col, "#D8A470", 0.45)               # ledges catching the light
        elif noise(x, y, 13) < 0.08:
            col = mul(col, 0.88)
        floor.set(x, y, col)
RIVER = []
for y in range(48, 64):
    t = (y - 48) / 9
    cx = 33 + 2.2 * math.sin(y / 2.4)
    hw = max(1.0, 6.5 - (y - 48) * 0.7)
    for x in range(int(round(cx - hw)), int(round(cx + hw)) + 1):
        lit = x > cx + hw - 1.5
        floor.set(x, y, "#B4643E" if lit else ("#3A2434" if noise(x, y, 9) > 0.2 else "#4A2E3E"))
    if y >= 56:
        rx = int(round(cx))
        RIVER.append((rx, y))
        floor.set(rx, y, "#5A8AA2")
b.add(layer(floor), 'bg')

# Temples and buttes standing out in the canyon, hazier the farther they are.
mid = Canvas()
butte(mid, 22, 34, 4, 50, haze=0.45, k=11)
butte(mid, 41, 33, 5, 50, haze=0.45, k=23)
butte(mid, 32, 38, 3, 52, haze=0.3, k=31)
assert_calm(far, mid)
b.add(layer(mid), 'bg', only='face')
art_mid = Canvas()
butte(art_mid, 22, 34, 4, 50, haze=0.45, k=11)
butte(art_mid, 42, 19, 3, 50, haze=0.45, k=23, strata=[(2, 0.0, "#F4CC94", "#A87482"), (2, 0.5, "#EAB27C", "#966078"),
                                                       (4, 0.15, "#F0C088", "#9C6A7C"), (4, 0.9, "#DA7A50", "#82445C")]
      + STRATA[4:])
butte(art_mid, 32, 38, 3, 52, haze=0.3, k=31)
b.art(layer(art_mid), 'bg')

# The near canyon walls, left and right, in full colour.
near = Canvas()
butte(near, -8, 33, 16, 63, k=41, rough=0.8)
butte(near, 72, 35, 18, 63, k=53, rough=0.8, keep=mid_ok)
butte(near, 3, 26, 5, 63, k=47, rough=0.5)      # a tall promontory at the left edge
assert_calm(near)
b.add(layer(near), 'bg')

# The river glints as the light slides along it.
def glint(c, k, u):
    for j in range(2):
        i = int(((u + j * 0.5) % 1.0) * len(RIVER))
        x, y = RIVER[i]
        c.set(x, y, "#FFE6B4")
        if i + 1 < len(RIVER):
            c.set(RIVER[i + 1][0], RIVER[i + 1][1], "#C8B490")


b.add(layer(frames_of(glint)), 'bg')

# Two ravens circling in small loops in the left-hand band.
RAVEN = {"k": "#1A1418"}


def ravens(cx, cy, phase):
    def draw(c, k, u):
        a = TAU * (u + phase)
        x = cx + 2.5 * math.cos(a)
        y = cy + 1.4 * math.sin(a)
        p = (k + int(phase * 16)) % 8
        rows = ["k...k", ".k.k.", "..k.."] if p < 2 else ["kk.kk", "..k.."] if p < 6 else [".k.k.", "k.k.k"]
        c.blit(rows, int(round(x)) - 2, int(round(y)) - 1, RAVEN)
    return draw


b.add(layer(frames_of(ravens(6, 8, 0.0))), 'anim')
b.add(layer(frames_of(ravens(7, 16, 0.4))), 'anim')

b.finish(BG, ("#FFF4E0", "#FFD890"),
         {"title": "Grand Canyon", "category": "nature",
          "description": "Golden hour lights the layered walls of the Grand Canyon while two ravens circle overhead. #grandcanyon #desert #pixelart"},
         speed_ms=180)
