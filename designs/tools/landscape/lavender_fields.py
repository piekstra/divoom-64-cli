import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from countryside_kit import (CBuilder, Pal, Sky, Grid, sprite, anim_sprite, frames_of, noise, smooth, cloud,  # noqa: E402
                             mix)

P = Pal()
b = CBuilder('lavender-fields', P)

SKY = Sky([(0, '#2A2858'), (10, '#3C3268'), (18, '#5E3E7A'), (24, '#9A5482'), (29, '#DA7A72'), (33, '#F4AE62'),
           (37, '#FAD088')])
b.add(SKY.layer(P), 'bg', sky=True)

VX, VY = 30.5, 34.0          # where the rows meet, at the farmhouse
HORIZON = 35

# The sun, sitting on the far hills to the right of the farmhouse.
sun = Grid()
SX, SY, SR = 45, 31, 4.6
for y in range(22, 36):
    for x in range(34, 58):
        d = math.hypot(x - SX, (y - SY) * 1.05)
        if d <= SR:
            sun.set(x, y, P('#FFF0C0' if d < SR - 1.4 else '#FFD88A'))
        elif d <= SR + 2.2 and y >= 26:
            sun.set(x, y, P(mix(SKY.at(y), '#FFC878', 0.45 if d < SR + 1.1 else 0.22)))
b.add(sprite(sun, P.legend), 'bg')

# Thin streaks of sunset cloud low in the sky.
streaks = Grid()
for (y, x0, x1, col) in [(27, 14, 26, '#E89A88'), (28, 9, 19, '#D27E86'), (29, 50, 62, '#F0A47C'),
                         (26, 55, 63, '#E0928A')]:
    for x in range(x0, x1 + 1):
        if min(x - x0, x1 - x) >= 1 or (x + y) % 2 == 0:
            streaks.set(x, y, P(col))
b.add(sprite(streaks, P.legend), 'bg')

# Art version: two higher streaks of cloud catching the sunset, and three swallows.
art_cl = Grid()
for (y, x0, x1, col) in [(13, 20, 40, '#B0607E'), (14, 16, 34, '#C87482'), (12, 28, 37, '#94527A'),
                         (19, 34, 50, '#D8807C'), (20, 30, 44, '#E8967E')]:
    for x in range(x0, x1 + 1):
        if min(x - x0, x1 - x) >= 2 or (x + y) % 2 == 0:
            art_cl.set(x, y, P(col))
b.art(sprite(art_cl, P.legend), 'bg')


def swallows(g, k, u):
    ink = P('#1E1A36')
    for i, (x, y) in enumerate([(22, 8), (27, 6), (44, 9)]):
        up = ((k + i * 5) % 16) < 4
        dy = int(round(0.8 * math.sin(2 * math.pi * (u + i * 0.3))))
        if up:
            g.blit([ink + '...' + ink, '.' + ink + ink + ink + '.'], x - 2, y + dy)
        else:
            g.blit(['..' + ink + '..', ink + ink + '.' + ink + ink], x - 2, y + dy)


b.art(anim_sprite(frames_of(swallows), P.legend), 'anim')

# The far hills of the Luberon in violet haze, the sun half behind them.
far = Grid()
for x in range(64):
    c = 33.2 - 1.6 * math.sin(x / 7.5 + 0.5) - 0.7 * math.sin(x / 3.1)
    for y in range(int(round(c)), 40):
        far.set(x, y, P('#8A5A86' if y - c < 1 else '#76507E'))
for x in range(64):
    c = 34.6 - 0.8 * math.sin(x / 5 + 2)
    for y in range(int(round(c)), 40):
        far.set(x, y, P('#664872'))
b.add(sprite(far, P.legend), 'bg')

# The lavender: rows of rounded bushes running to the farmhouse, lit pink on the sun's side.
LAV = ['#2E2450', '#46347A', '#6446A0', '#8A5CB8', '#B47AC8', '#E0A0C8']
SOIL = ['#3A2E36', '#54403E', '#6E5448']
field = Grid()
K = 1.7         # rows per unit of ground x
for y in range(HORIZON, 64):
    dz = y - VY + 0.5
    for x in range(64):
        u = (x - VX) / dz * K
        r = math.floor(u + 0.5)
        f = u + 0.5 - r                              # 0..1 across one row
        z = 40.0 / dz                                # distance along the row
        bush = (z * 1.6) % 1.0
        half = 0.30 + 0.07 * math.sin(math.pi * bush) if dz > 13 else 0.33
        e = (f - 0.5) / half                         # -1..1 across the bush
        near = min(1.0, dz / 28)
        if abs(e) <= 1:
            # light comes from the right (the sun): the right flank glows
            v = 2.2 + 1.3 * e - 0.6 * abs(e) ** 3 + near * 0.6
            top = abs(e) < 0.5 and dz > 13 and bush < 0.35
            if top:
                v += 0.6
            if dz > 9:
                v += 0.4 * (noise(x, y, 3) - 0.5)
            col = LAV[max(0, min(len(LAV) - 1, int(round(v))))]
        else:
            col = SOIL[1] if e > 0 else SOIL[0]
        spacing = dz / K                             # pixels between rows here
        if spacing < 1.9:
            # too fine to draw: a hazy band of lavender, warmer toward the horizon
            col = '#8E68A8' if dz < 2.6 else '#7A58A0' if dz < 3.4 else '#6A4C98'
        elif spacing < 3.3:
            col = '#6A4C98' if abs(f - 0.5) < 0.3 else '#4E3A78'
        field.set(x, y, P(col))
b.add(sprite(field, P.legend), 'bg')

# The farmhouse: honey stone warmed by the sunset, terracotta roof, a dark cypress beside it.
house = Grid()
STONE, STONE_LIT, STONE_SH = '#D8A07A', '#F0C08E', '#9A6A6A'
ROOF, ROOF_LIT, ROOF_SH = '#B8503A', '#D87048', '#7E3430'
hx0, hx1, hb = 24, 35, 35
house.rect(hx0, hb - 5, hx1 - hx0 + 1, 6, P(STONE))
house.rect(hx0, hb - 5, 3, 6, P(STONE_SH))
house.vline(hx1, hb - 5, hb, P(STONE_LIT))
house.hline(hx0 - 1, hx1 + 1, hb - 6, P(ROOF))
house.hline(hx0, hx1, hb - 7, P(ROOF_LIT))
house.hline(hx0 - 1, hx0 + 3, hb - 6, P(ROOF_SH))
# a taller wing at the right end
house.rect(31, hb - 8, 5, 3, P(STONE))
house.vline(35, hb - 8, hb - 6, P(STONE_LIT))
house.hline(30, 36, hb - 9, P(ROOF_LIT))
house.hline(30, 32, hb - 9, P(ROOF))
for wx in (27, 30, 33):
    house.set(wx, hb - 3, P('#4A3A4A'))
house.set(33, hb - 7, P('#4A3A4A'))
house.vline(29, hb - 1, hb, P('#5A3A3A'))
# cypress and a round tree beside the house
for y in range(hb - 11, hb + 1):
    f = (hb - y) / 11
    hw = 1.3 * min(1, (1 - f) * 1.6) * min(1, 0.6 + f * 3)
    for x in range(int(math.floor(21.5 - hw)), int(math.ceil(21.5 + hw)) + 1):
        if abs(x - 21.5) <= hw + 0.2:
            house.set(x, y, P('#2A2440' if x <= 21 else '#3E3050'))
for (tx, ty, r) in [(39.5, hb - 2.5, 2.6)]:
    for y in range(int(ty - r) - 1, int(ty + r) + 2):
        for x in range(int(tx - r) - 1, int(tx + r) + 2):
            if math.hypot(x - tx, (y - ty) * 1.1) <= r and y <= hb:
                house.set(x, y, P('#3E3452' if x < tx + 0.5 else '#5A4060'))
b.add(sprite(house, P.legend), 'deco')


# Two butterflies fluttering in place over the near lavender: open, half, closed, half.
WINGS = [["yy.yy", "yYkYy", ".y.y."],
         [".y.y.", ".YkY.", "..y.."],
         ["..y..", "..k..", "....."],
         [".y.y.", ".YkY.", "..y.."]]


def butterfly(x0, y0, phase, light, dark):
    def f(g, k, u):
        bob = int(round(1.0 * math.sin(2 * math.pi * (u + phase))))
        rows = WINGS[(k + int(phase * 16)) % 4]
        cmap = {'y': P(light), 'Y': P(dark), 'k': P('#3A2A30')}
        for ry, row in enumerate(rows):
            for rx, ch in enumerate(row):
                if ch != '.':
                    g.set(x0 - 2 + rx, y0 + bob + ry, cmap[ch])
    return frames_of(f)


b.add(anim_sprite(butterfly(15, 44, 0.0, '#FFF2B4', '#F0C050'), P.legend), 'anim')
b.add(anim_sprite(butterfly(48, 50, 0.4, '#FFFFFF', '#F4C8B8'), P.legend), 'anim')

b.finish('#2A2858', ('#FFF6EA', '#FFE2C8'),
         {"title": "Lavender Fields", "category": "nature",
          "description": "Rows of lavender glow in the sunset on their way to a Provençal farmhouse while two butterflies flutter. #provence #lavender #pixelart"},
         speed_ms=160, sky=SKY)
