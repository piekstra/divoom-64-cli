import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coasts_kit import (CoastBuilder, Canvas, layer, anim_layer, ramp, mix, noise, smooth, TAU,
                        PELICAN_SEQ)  # noqa: E402

b = CoastBuilder('pier-sunset')
HORIZON = 35                    # first sea row
SUN = (32, 31, 5)

# ---- sky: indigo overhead to coral and gold at the horizon, warmest round the sun
SKY = [(0, '#221C50'), (0.4, '#3C2A66'), (0.63, '#6A3470'), (0.78, '#AE4C64'), (0.9, '#E2744E'),
       (1, '#FFB25A')]
sky = Canvas()
for y in range(HORIZON):
    base = ramp(SKY, y / (HORIZON - 1))
    for x in range(64):
        d = math.hypot(x - SUN[0], (y - SUN[1]) * 1.6)
        glow = max(0.0, 1 - d / 22) ** 2 * (0.55 if y > 24 else 0.0)
        sky.put(x, y, mix(base, '#FFC870', round(glow * 8) / 8))
b.add(layer(sky), 'bg', sky=True)

# ---- art version: high cirrus catching the last light, an evening star, a line of pelicans
cirrus = Canvas()
for y, x0, x1, top, low in [(9, 30, 52, '#3E2C6A', '#6A3C74'), (16, 10, 30, '#4E3070', '#8A4472'),
                            (20, 36, 56, '#5E3472', '#A24C6C')]:
    for x in range(x0, x1 + 1):
        t = (x - x0) / (x1 - x0)
        th = math.sin(math.pi * t) * (0.8 + 0.4 * smooth(x, y, 3.0))
        if th > 0.15:
            cirrus.put(x, y, top)
        if th > 0.45:
            cirrus.put(x - 1, y + 1, low)
b.art(layer(cirrus), 'deco')
estar = Canvas()
estar.put(50, 4, '#FFF0D8')
b.art(layer(estar), 'deco')
FLY = {'k': '#2A1A30', 'K': '#46283E'}


def pelicans(cv, k, u):
    for i, (x, y) in enumerate(((19, 12), (25, 13), (31, 14))):
        up = ((k + 3 * i) // 4) % 2 == 0
        dy = int(round(0.5 * math.sin(TAU * (u + 0.2 * i))))
        art = ["k...k", ".kKk."] if up else [".....", "kkKkk"]
        cv.stamp(art, x - 2, y - 1 + dy, FLY)


b.art(anim_layer(pelicans), 'anim')

# ---- the sun, a little sunk into the sea (cut at the horizon)
sun = Canvas()
cx, cy, r = SUN
for y in range(cy - r, HORIZON):
    for x in range(cx - r, cx + r + 1):
        d = math.hypot(x - cx, y - cy)
        if d <= r + 0.3:
            sun.put(x, y, '#FFF0BE' if math.hypot(x - cx, y - cy - 1) < 2.6 else '#FFD47E' if d < r - 0.7
                    else '#FFB65C')
b.add(layer(sun), 'bg')

# ---- thin violet cloud streaks, one cutting across the sun
streaks = Canvas()
for y, x0, x1, top, low in [(27, 0, 14, '#7A3A66', '#C0585C'), (28, 3, 20, '#86406A', '#D06A58'),
                            (30, 24, 43, '#A04A62', '#E88A5A'), (29, 46, 63, '#8A4268', '#D06858'),
                            (31, 51, 63, '#9A4864', '#E07C56'), (32, 0, 9, '#A64C62', '#E88458')]:
    for x in range(x0, x1 + 1):
        t = (x - x0) / max(1, x1 - x0)
        if 0.05 < t < 0.95 or noise(x, y, 2) > 0.5:
            streaks.put(x, y, top)
            if 0.2 < t < 0.8 and y < 32:
                streaks.put(x, y + 1, low)
b.add(layer(streaks), 'bg', sky=True)

# ---- the sea: the glow mirrored at the horizon, plum and indigo nearer
sea = Canvas()
for y in range(HORIZON, 64):
    t = (y - HORIZON) / (63 - HORIZON)
    base = ramp([(0, '#E2845A'), (0.08, '#B05C60'), (0.3, '#6A3662'), (0.65, '#3E2656'), (1, '#261A40')], t)
    for x in range(64):
        c = base
        v = smooth(x, y * 7, 2.5 + 6 * t)
        if v > 0.72:
            c = mix(base, '#E07A5A', 0.4 if t < 0.4 else 0.25)
        elif v < 0.22:
            c = mix(base, '#160E2A', 0.35)
        sea.put(x, y, c)
b.add(layer(sea), 'bg')


# ---- the sun's path on the water, shimmering
def sun_path(cv, k, u):
    for y in range(HORIZON, 64):
        t = (y - HORIZON) / (63 - HORIZON)
        hw = 1.2 + 6.0 * t
        off = int(round(1.1 * math.sin(TAU * (u + y * 0.31))))
        x = int(SUN[0] - hw - 1 + noise(y, 1, 3) * 2)
        while x < SUN[0] + hw + 1:
            ln = 1 + int(noise(x, y, 4) * (1.5 + 3 * t))
            gap = 1 + int(noise(x, y, 5) * (2 + 2 * t))
            for i in range(ln):
                xx = x + i + off
                w = 1 - abs(xx - SUN[0]) / (hw + 1.0)
                if w <= 0 or noise(xx - off, y, 6) > 0.35 + 0.65 * w:
                    continue
                cv.put(xx, y, '#FFDC98' if w > 0.7 else '#FFB862' if w > 0.4 else '#D88050')
            x += ln + gap


b.add(anim_layer(sun_path), 'anim')

# ---- the pier, from the near right out toward the horizon on the left
PIER = {'side': '#2C1A2A', 'pile': '#22142A', 'pile2': '#1A1022', 'rail': '#3C2232', 'deck': '#B2603E',
        'deck2': '#7E4038', 'lamp': '#FFE2A0', 'glow': '#C88060', 'post': '#2A1828'}
VX, K = 8, 56.0                 # vanishing x on the horizon, spread


def zx(x):
    return K / (x - VX)


def yz(z, h):
    return HORIZON + h / z


pier = Canvas()
X_END = 14
DECK, SIDE, BOT, RAIL, WATER = 9.0, 10.5, 12.0, 5.0, 19.0
for x in range(X_END, 64):
    z = zx(x)
    d_top, d_side, d_bot, rail = (int(round(yz(z, h))) for h in (DECK, SIDE, BOT, RAIL))
    d_lit = int(round(yz(z, SIDE)))
    for y in range(d_top, d_lit):
        seam = z < 2.2 and (x + (y - d_top)) % 4 == 0
        pier.put(x, y, PIER['deck2'] if (seam or y > d_top or z > 3) else PIER['deck'])
    for y in range(d_lit, d_bot + 1):
        pier.put(x, y, PIER['side'])
    if rail < d_top:
        pier.put(x, rail, PIER['rail'])
Z = [1.06 + 0.24 * i + 0.022 * i * i for i in range(40)]
for i, z in enumerate(Z):
    x = int(round(VX + K / z))
    if x < X_END + 1:
        break
    top, bot = int(round(yz(z, BOT))), int(round(yz(z, WATER)))
    for y in range(top, min(bot, 63) + 1):
        pier.put(x, y, PIER['pile'])
        if z < 1.6:
            pier.put(x + 1, y, PIER['pile2'])
    # a glint of ripple where it meets the water
    if bot < 63 and z < 4:
        pier.put(x - 1, bot, '#C0644E')
        pier.put(x + (2 if z < 1.6 else 1), bot, '#8E4652')
    # railing post
    for y in range(int(round(yz(z, RAIL))), int(round(yz(z, DECK)))):
        pier.put(x, y, PIER['post'])
# lamps along the rail, already lit
for z in (1.45, 2.3, 3.8):
    x = int(round(VX + K / z)) + 1
    ltop = int(round(yz(z, 0.6)))
    for y in range(ltop + 1, int(round(yz(z, DECK)))):
        pier.put(x, y, PIER['post'])
    pier.put(x, ltop, PIER['lamp'])
    if z < 2:
        pier.put(x, ltop - 1, PIER['glow'])
# the near corner piling, standing tall above the rail: the pelican's perch
PX = 57
for y in range(38, 64):
    pier.put(PX - 1, y, '#3A2430')
    pier.put(PX, y, PIER['pile'])
    pier.put(PX + 1, y, PIER['pile2'])
pier.put(PX - 1, 38, '#C07048')
pier.put(PX, 38, '#9A5840')
pier.put(PX + 1, 38, '#6A3A34')
b.add(layer(pier), 'bg')

# ---- a pelican on the tall piling, backlit, shifting its head
PEL = {'h': '#EED6BC', 'c': '#F2C060', 'e': '#1A1010', 'b': '#C8925A', 'p': '#7A4A34', 'n': '#D4B49C',
       'B': '#4A3236', 'L': '#9A5C46', 'D': '#2C1C22', 'k': '#1A1016', 'f': '#2A1A20'}


def pelican(cv, k, u):
    cv.stamp(PELICAN_SEQ[k], PX - 7, 27, PEL)


b.add(anim_layer(pelican), 'anim')

b.finish({"gradient": ["#221C50", "#6A3470"]}, ('#FFE8C8', '#FFC48E'),
         {"title": "Pier at Sunset", "category": "nature",
          "description": "The sun settles on the sea at the end of an old wooden pier while a pelican "
                         "watches from its piling. #sunset #pier #pixelart"},
         speed_ms=180)
