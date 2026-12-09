import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from landkit import Builder, Grid, sprite, anim_sprite, frames_of, noise, smooth, FRAMES  # noqa: E402
from water_kit import paint_frames, ramp, mix, wave, rgb  # noqa: E402

b = Builder('icelandic-waterfall')

LIP = 27          # top of the back cliff, where the water pours over
POOL = 50         # the plunge pool's surface
FALL_X0, FALL_X1 = 28, 36

SKY = [(0, '#3A5876'), (14, '#4E6E8C'), (24, '#6A88A2'), (30, '#8CA6BA')]
BASALT = ['#22262E', '#2E333C', '#3C424C', '#4E5560']
MOSS = ['#3E6A2C', '#5A8A36', '#7CAA48']


def left_top(x):
    return 5 + (x / 12.0) ** 1.5 * 21 + 1.2 * smooth(x, 3, 3)


def right_top(x):
    return 5 + ((63 - x) / 11.0) ** 1.5 * 21 + 1.2 * smooth(x, 5, 3)


def left_edge(y):
    """Inner edge of the left wall: it widens toward the viewer."""
    return 12 + (y - 20) * 0.12 + 0.8 * math.sin(y / 3.0)


def right_edge(y):
    return 52 - (y - 20) * 0.12 + 0.8 * math.sin(y / 2.7 + 1)


def back_top(x):
    return LIP + 0.8 * smooth(x, 9, 4) - (0.0 if FALL_X0 - 2 <= x <= FALL_X1 + 2 else 0.4)


def basalt(x, y, k0=0):
    """Basalt columns: vertical bands, lit on their left edge, with joints."""
    col = (x + k0) // 2
    lit = (x + k0) % 2 == 0
    j = (y + int(noise(col, 0, 7 + k0) * 6)) % 7 == 0
    v = noise(col, 1, 3 + k0)
    i = 1 + (1 if lit else 0) - (1 if j else 0) + (1 if v > 0.75 and lit else 0)
    return rgb(BASALT[max(0, min(3, i))])


def fall_edges(y):
    t = max(0, (y - LIP) / (POOL - LIP))
    return FALL_X0 - 1.6 * t, FALL_X1 + 1.6 * t


def water(x, y, k):
    """The falling water: streaks moving down one 16-row period per loop."""
    period = 16 if noise(x, 2, 1) < 0.5 else 8
    ph = noise(x, 3, 1)
    f = ((y - k) / period + ph) % 1.0
    if f < 0.12:
        c = '#EEF8FC'
    elif f < 0.45:
        c = '#B8DAEC'
    elif f < 0.8:
        c = '#94C2DE'
    else:
        c = '#78A8CC'
    return rgb(c)


def scene(x, y, k):
    u = k / FRAMES
    # sky
    c = ramp(SKY, y)
    lt, rt = left_top(x), right_top(x)
    bt = back_top(x)
    # back cliff and its falls
    if y >= bt:
        c = basalt(x, y)
        if y < bt + 2:
            c = rgb(MOSS[2] if y < bt + 1 else MOSS[1])
        elif y < bt + 4 and noise(x, y, 5) < 0.5:
            c = rgb(MOSS[0])
        x0, x1 = fall_edges(y)
        if x0 <= x <= x1 and y >= LIP - 1:
            c = water(x, y, k)
            if x < x0 + 1 or x > x1 - 1:
                c = mix(c, '#6890B0', 0.4)
            if y <= LIP:
                c = rgb('#DDF0F8')
    # side walls in front
    if x < left_edge(y) and y >= lt:
        c = basalt(x, y, 1)
        if x > left_edge(y) - 1.2:
            c = mix(c, '#5A626E', 0.4)
        if y < lt + 2:
            c = rgb(MOSS[2] if y < lt + 1 else MOSS[1])
        elif noise(x, y, 6) < max(0, 0.45 - (y - lt) * 0.05):
            c = rgb(MOSS[0])
    if x > right_edge(y) and y >= rt:
        c = basalt(x, y, 0)
        if x < right_edge(y) + 1.2:
            c = mix(c, '#1C2026', 0.5)
        if y < rt + 2:
            c = rgb(MOSS[2] if y < rt + 1 else MOSS[1])
        elif noise(x, y, 8) < max(0, 0.45 - (y - rt) * 0.05):
            c = rgb(MOSS[0])
    # the plunge pool and the river toward us
    if y >= POOL:
        t = (y - POOL) / (63 - POOL)
        c = ramp([(0, '#3E7A8E'), (0.5, '#2A5E70'), (1, '#1E4A5C')], t)
        ph = (x / 7.0 + y * 0.9 - 2 * u * 1) % 1.0
        if (y + int(noise(x // 3, y, 2) * 4) - k // 2) % 4 == 0:
            c = mix(c, '#6FA8BC', 0.5)
        # foam where the water lands
        fx0, fx1 = fall_edges(POOL)
        dx = max(0, fx0 - x, x - fx1)
        foam = max(0, 1 - (y - POOL) / 4 - dx / 4)
        if foam > 0 and noise(x, y, 3 + (k // 2) % 8) < foam:
            c = mix(c, '#E6F4FA', 0.8)
        # banks: the side walls meet the water
        if x < left_edge(y) or x > right_edge(y):
            c = basalt(x, y, 1)
    # mist rising round the falls' foot, drifting slowly
    mx = 32 + 1.5 * math.sin(2 * math.pi * u)
    d = ((x - mx) / 15.0) ** 2 + ((y - (POOL - 1)) / 6.5) ** 2
    m = max(0, 1 - d) ** 1.3 * (0.75 + 0.25 * noise(x // 3, y // 2, (k // 4) % 4))
    if m > 0:
        c = mix(c, '#DCEAF2', 0.72 * m)
    # a faint rainbow in the spray
    r = math.hypot(x - 32, (y - 59) * 1.1)
    band = (15.5 - r) / 3.2  # 0 at the outer red edge, 1 at the inner violet
    if 0 <= band < 1 and y < POOL + 2:
        rb = ramp([(0, '#F0705A'), (0.25, '#F6CA5A'), (0.5, '#80D070'), (0.75, '#5EA2EA'), (1, '#A07AD8')], band)
        strength = 0.30 + 0.25 * min(1, m * 2.5)
        c = mix(c, rb, strength)
    return c


b.add(paint_frames(scene, max_colors=140), 'bg')


def is_sky(x, y):
    if y >= back_top(x):
        return False
    if x < left_edge(y) and y >= left_top(x):
        return False
    if x > right_edge(y) and y >= right_top(x):
        return False
    return True


# Art version: soft clouds, only where the sky shows (the cliffs stand in front).
clouds = Grid()
for cx, cy, rx, ry in [(22, 12, 7, 1.8), (28, 11, 4, 2.2), (17, 13, 3, 1.2), (43, 18, 6, 1.6), (47, 17, 3, 1.6)]:
    clouds.ellipse(cx, cy, rx, ry, 'c')
for (x, y) in clouds.lit():
    if clouds.get(x, y - 1) == '.':
        clouds.set(x, y, 'C')
    elif clouds.get(x, y + 1) == '.':
        clouds.set(x, y, 'k')
for (x, y) in clouds.lit():
    if not is_sky(x, y):
        clouds.set(x, y, '.')
b.art(sprite(clouds, {"c": "#8EA6BA", "C": "#B2C4D2", "k": "#7690A6"}), 'bg')

# ---- foreground rocks: a mossy boulder on the left, the puffin's rock on the right
rocks = Grid()
ROCKS = {"r": "#1E2228", "R": "#343A44", "h": "#4C5460", "m": "#4E7E32", "M": "#78A844", "g": "#2E5422"}


def boulder(g, cx, cy, rx, ry, seed, moss=True):
    for y in range(int(cy - ry), 64):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            dy = (y - cy) / ry if y < cy else 0
            if ((x - cx) / rx) ** 2 + dy * dy <= 1:
                lit = -(x - cx) / rx - dy
                c = 'h' if lit > 0.9 else 'R' if lit > -0.2 else 'r'
                g.set(x, y, c)
    if moss:
        for x in range(int(cx - rx), int(cx + rx) + 1):
            for y in range(int(cy - ry) - 1, int(cy) + 1):
                if g.get(x, y) != '.' and g.get(x, y - 1) == '.':
                    g.set(x, y, 'M' if noise(x, y, seed) < 0.6 else 'm')
                    if noise(x, y, seed + 1) < 0.5:
                        g.set(x, y + 1, 'm')
                    break


boulder(rocks, 5, 58, 8, 4, 1)
boulder(rocks, 47, 58, 7, 3.2, 2)
# grass tufts on the left boulder
for gx in (2, 7, 10):
    rocks.set(gx, 53, 'g')
    rocks.set(gx + 1, 52, 'M')
b.add(sprite(rocks, ROCKS), 'bg')

# ---- an Atlantic puffin on the rock, facing left; it dips its head now and then
PUFFIN = {"k": "#141418", "K": "#2C2C34", "w": "#F2F0EA", "W": "#C8C6C0", "g": "#9A9AA2",
          "e": "#0A0A0C", "R": "#E0482A", "O": "#F28A2A", "Y": "#F2C84A", "b": "#5A6A80", "f": "#F07A2A"}
STAND = ["....kkk..",
         "...kkkkk.",
         "..kwwwWkk",
         ".RYwewWkk",
         "ROOYwwWkk",
         ".RbgwWkkk",
         "..kkkkkkk",
         "...wwwkkk",
         "...wwwKkk",
         "...wwwWkk",
         "....wwkk.",
         "....f.f.."]
DIP = ["........."] + STAND[:6] + STAND[7:]


def puffin(g, k, u):
    pose = DIP if k in (10, 11, 12) else STAND
    g.blit(pose, 42, 43)


b.add(anim_sprite(frames_of(puffin), PUFFIN), 'anim')

# Art version: three fulmars gliding high over the gorge.
BIRD = {"w": "#E8ECEE", "d": "#3A4048"}
WINGS = [["d...d", ".w.w.", "..d.."], [".....", "ddwdd", "....."], ["..d..", ".w.w.", "d...d"], [".....", "ddwdd", "....."]]


def fulmars(g, k, u):
    for bx, by, ph in [(24, 7, 0), (33, 4, 1), (40, 9, 3)]:
        g.blit(WINGS[((k // 4) + ph) % 4], bx, by + round(0.6 * wave(u, ph / 4)))


b.art(anim_sprite(frames_of(fulmars), BIRD), 'anim')

b.finish("#3A5876", ("#FFFFFF", "#D6ECF8"),
         {"title": "Icelandic Waterfall", "category": "nature",
          "description": "A waterfall pours between dark basalt columns into its misty pool, with a faint rainbow "
                         "in the spray and a puffin keeping watch. #iceland #waterfall #pixelart"},
         speed_ms=140)
