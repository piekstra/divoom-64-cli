import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from countryside_kit import (CBuilder, Pal, Sky, Grid, sprite, anim_sprite, frames_of, noise, smooth, cloud,  # noqa: E402
                             mix, FRAMES)

P = Pal()
b = CBuilder('dutch-tulip-fields', P)

SKY = Sky([(0, '#2864AE'), (12, '#3676BC'), (22, '#5490CC'), (30, '#90BEE0'), (36, '#C6E0F0')])
b.add(SKY.layer(P), 'bg', sky=True)
HORIZON = 36

# Still clouds: the top-left corner, and a long low bank on the horizon.
clouds = Grid()
cloud(clouds, P, SKY, [(3, 9, 4.6, 2.6), (7.6, 7.6, 3.4, 2.8), (-1.5, 10.2, 3, 2)], shades=('#FFFFFF', '#E6EEF6', '#C2D2E4'))
cloud(clouds, P, SKY, [(20, 33.2, 5, 2.6), (26, 32, 4.2, 3.0), (31, 33.6, 4, 2.0), (14.5, 34.2, 3.2, 1.6),
                       (36, 34.5, 3, 1.3)], shades=('#FFFFFF', '#EAF2F8', '#CAD8E6'))
b.add(sprite(clouds, P.legend), 'bg')


# Art version: two fair-weather clouds drifting a little, and two birds with slow wing beats.
def art_clouds(g, k, u):
    w = 2 * math.pi * u
    cloud(g, P, SKY, [(23, 11, 4.6, 2.6), (28.5, 9.2, 4.2 + 0.3 * math.sin(w), 3.2), (33.5, 11.2, 3.8, 2.4),
                      (19, 12.4, 2.6, 1.5)], dx=0.7 * math.sin(w), shades=('#FFFFFF', '#E6EEF6', '#C2D2E4'))
    cloud(g, P, SKY, [(45, 19, 3.8, 2.0), (49, 17.8, 3.0, 2.2), (52.5, 19.4, 2.6, 1.4)], dx=0.6 * math.sin(w + 2),
          shades=('#FFFFFF', '#E6EEF6', '#C2D2E4'))


def art_birds(g, k, u):
    ink = P('#2C4466')
    for (x, y, ph) in [(42, 8, 0), (46, 11, 7)]:
        if ((k + ph) % 16) < 4:
            g.blit([ink + '.' + ink, '.' + ink + '.'], x - 1, y)
        else:
            g.blit(['.' + ink + '.', ink + '.' + ink], x - 1, y)


b.art(anim_sprite(frames_of(art_clouds), P.legend), 'anim')
b.art(anim_sprite(frames_of(art_birds), P.legend), 'anim')

# The horizon: a far line of trees and farms, and a small mill in the distance.
far = Grid()
for x in range(64):
    top = HORIZON - 1 - (1 if smooth(x, 11, 2.5) > 0.55 else 0) - (1 if smooth(x, 12, 1.7) > 0.8 else 0)
    for y in range(top, HORIZON + 1):
        far.set(x, y, P('#4E7468' if y < HORIZON else '#5E8A6A'))
for x in (5, 6, 7):
    far.vline(x, HORIZON - 5, HORIZON - 1, P('#5A6A70'))
far.set(6, HORIZON - 6, P('#5A6A70'))
for i in range(-3, 4):
    far.set(6 + i, HORIZON - 6 + i, P('#7A8A92'))
    far.set(6 + i, HORIZON - 6 - i, P('#7A8A92'))
b.add(sprite(far, P.legend), 'bg')

# The tulip fields: bands of colour narrowing toward the horizon, divided by green.
RED = ['#B8262E', '#DE3A3A', '#F2665A']
YEL = ['#D8A21C', '#F4C82E', '#FFE470']
PNK = ['#C8467A', '#E66C9C', '#F59CBC']
ORG = ['#D2541E', '#EE7A2E', '#FBA25A']
LEAF = ['#2E6A34', '#3E8240', '#58A04A']
BANDS = [PNK, YEL, RED, ORG, PNK, YEL, RED]

fields = Grid()
CANAL_TOP, CANAL_BOT = 51, 54


def band_rows(y0, y1, n0, grow):
    """Split rows y0..y1 into bands whose height grows toward the viewer."""
    out, y, h, i = [], y0, n0, 0
    while y <= y1:
        hh = max(1, int(round(h)))
        out.append((y, min(y1, y + hh - 1), i))
        y += hh + 1                  # one row of leaves between bands
        h *= grow
        i += 1
    return out


for (ya, yb, i) in band_rows(HORIZON + 1, CANAL_TOP - 2, 1.0, 1.35):
    pal = BANDS[i % len(BANDS)]
    for y in range(ya, yb + 1):
        for x in range(64):
            v = noise(x, y, 5)
            fields.set(x, y, P(pal[1] if v < 0.7 else pal[2] if v < 0.85 else pal[0]))
    for x in range(64):
        if yb + 1 < CANAL_TOP - 1:
            fields.set(x, yb + 1, P(LEAF[1] if noise(x, yb, 6) < 0.6 else LEAF[0]))
# the near bank of grass before the canal
for x in range(64):
    fields.set(x, CANAL_TOP - 1, P(LEAF[2]))
b.add(sprite(fields, P.legend), 'bg')

# The canal, mirroring the sky, with grassy banks.
canal = Grid()
for y in range(CANAL_TOP, CANAL_BOT + 1):
    for x in range(64):
        t = (y - CANAL_TOP) / (CANAL_BOT - CANAL_TOP)
        canal.set(x, y, P(mix('#7AB2DA', '#3E7EB6', t)))
for x in range(64):
    canal.set(x, CANAL_BOT + 1, P(LEAF[1]))
b.add(sprite(canal, P.legend), 'bg')

# The foreground: a dense band of red tulips, then a front row of yellow ones drawn one by one.
near = Grid()
for y in range(CANAL_BOT + 2, 64):
    for x in range(64):
        near.set(x, y, P(LEAF[0] if noise(x, y, 7) < 0.55 else LEAF[1]))
for y in range(CANAL_BOT + 2, 60):
    for x in range(64):
        row = (y - CANAL_BOT - 2)
        ph = (x + (row % 2) * 1.5) % 3
        col = RED[2] if ph < 1 and row % 2 == 0 else RED[1] if ph < 2 else RED[0]
        if noise(x, y, 8) < 0.06:
            col = LEAF[1]
        near.set(x, y, P(col))
x = 0.5
while x < 64:
    xi = int(round(x))
    for (dx, dy, col) in [(0, 60, YEL[2]), (1, 60, YEL[1]), (0, 61, YEL[1]), (1, 61, YEL[0]), (0, 62, LEAF[2]),
                          (0, 63, LEAF[2]), (-1, 63, LEAF[1]), (1, 62, LEAF[1])]:
        near.set(xi + dx, dy, P(col))
    x += 3.6
b.add(sprite(near, P.legend), 'bg')

# The windmill: a dark thatched smock on a brick base, a wooden stage, the cap at the top.
HUB = (52.0, 37.5)
mill = Grid()
BASE_Y = CANAL_TOP - 1
TOP_Y = 34
for y in range(TOP_Y, BASE_Y + 1):
    t = (y - TOP_Y) / (BASE_Y - TOP_Y)
    half = 2.6 + t * 3.8
    for x in range(int(math.floor(HUB[0] - half)), int(math.ceil(HUB[0] + half)) + 1):
        if abs(x - HUB[0]) > half + 0.3:
            continue
        e = (x - HUB[0]) / half
        if y >= BASE_Y - 3:
            col = '#8E4436' if e < -0.2 else '#AE5842'                    # brick base
            if (x + 2 * y) % 4 == 0:
                col = '#743630'
        else:
            col = '#3A3838' if e < -0.4 else '#54504A' if e < 0.35 else '#6E685E'   # thatch, lit on the right
            if (y + (x % 2)) % 3 == 0 and e < 0.35:
                col = '#46423E'
        mill.set(x, y, P(col))
# the wooden stage round the mill
for x in range(43, 62):
    mill.set(x, BASE_Y - 5, P('#7A5A40'))
    mill.set(x, BASE_Y - 4, P('#3E2C22'))
for x in (43, 61):
    mill.vline(x, BASE_Y - 3, BASE_Y, P('#3E2C22'))
# a window and the door
mill.set(53, 41, P('#E8E4DA'))
mill.set(53, 42, P('#2E3A44'))
mill.rect(51, BASE_Y - 2, 2, 3, P('#2E5A3A'))
mill.hline(51, 52, BASE_Y - 3, P('#E8E4DA'))
# the cap
for (y, x0, x1, col) in [(TOP_Y - 3, 51, 54, '#4A3A34'), (TOP_Y - 2, 50, 55, '#5E4A40'), (TOP_Y - 1, 49, 56, '#6E5848')]:
    mill.hline(x0, x1, y, P(col))
b.add(sprite(mill, P.legend), 'bg')


# The sails: four lattice sails turning a quarter turn each loop, which repeats seamlessly.
L_IN, L_OUT = 2.6, 11.0


def sails(g, k, u):
    phi0 = math.radians(20) + (math.pi / 2) * u
    hx, hy = HUB
    for y in range(int(hy - L_OUT) - 3, int(hy + L_OUT) + 4):
        for x in range(int(hx - L_OUT) - 3, int(hx + L_OUT) + 4):
            dx, dy = x - hx, y - hy
            best = None
            for i in range(4):
                a = phi0 + i * math.pi / 2
                ux, uy = math.cos(a), -math.sin(a)        # along the sail
                along = dx * ux + dy * uy
                across = -dx * uy + dy * ux               # signed: the lattice trails on one side
                if along < -0.5 or along > L_OUT + 0.4:
                    continue
                if abs(across) <= 0.55 and along <= L_OUT:
                    best = '#4A3020'                       # the stock
                elif 0.55 < across <= 3.1 and L_IN <= along <= L_OUT:
                    bar = (along - L_IN) % 2.2 < 0.8
                    edge = across > 2.4 or along > L_OUT - 0.7
                    best = '#7A5A40' if (bar or edge) else '#EFE6D2'
            if best:
                g.set(x, y, P(best))
    g.set(int(round(hx)), int(round(hy)), P('#2A2420'))


b.add(anim_sprite(frames_of(sails), P.legend), 'anim')


# Ripples on the canal, drifting a little.
def ripples(g, k, u):
    for i, (x, y, ln) in enumerate([(4, 52, 4), (18, 53, 5), (30, 52, 3), (58, 53, 4), (11, 54, 3), (38, 54, 4)]):
        dx = 1.5 * math.sin(2 * math.pi * (u + i * 0.29))
        for j in range(ln):
            g.set(int(round(x + dx)) + j, y, P('#D6ECF8' if 0 < j < ln - 1 else '#A8D0EC'))


b.add(anim_sprite(frames_of(ripples), P.legend), 'anim')

b.finish('#2864AE', ('#FFFFFF', '#F0F8FF'),
         {"title": "Dutch Tulip Fields", "category": "nature",
          "description": "A windmill turns slowly over a canal and bright bands of red, yellow and pink tulips. #netherlands #tulips #pixelart"},
         speed_ms=150, sky=SKY)
