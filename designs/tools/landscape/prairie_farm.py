import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from countryside_kit import (CBuilder, Pal, Sky, Grid, sprite, anim_sprite, frames_of, noise, smooth, cloud,  # noqa: E402
                             mix, fill_poly)

P = Pal()
b = CBuilder('prairie-farm', P)

SKY = Sky([(0, '#1C4A78'), (12, '#2A608C'), (21, '#4E7E9C'), (27, '#A89C88'), (31, '#EEBE74'), (36, '#F8D892')])
b.add(SKY.layer(P), 'bg', sky=True)
HORIZON = 35

# The low sun, half sunk behind the far fields.
sun = Grid()
SX, SY, SR = 21, 32, 4.4
for y in range(24, HORIZON + 1):
    for x in range(12, 32):
        d = math.hypot(x - SX, y - SY)
        if d <= SR:
            sun.set(x, y, P('#FFF4CC' if d < SR - 1.3 else '#FFDC8C'))
        elif d <= SR + 2.4 and y >= 26:
            sun.set(x, y, P(mix(SKY.at(y), '#FFD488', 0.5 if d < SR + 1.2 else 0.25)))
b.add(sprite(sun, P.legend), 'bg')

# Art version: two long streaks of cloud lit gold from below, and a pair of birds heading home.
art_cl = Grid()
for (y, x0, x1, col) in [(12, 18, 38, '#6E7E98'), (13, 14, 34, '#C8A488'), (14, 20, 30, '#E8BC88'),
                         (19, 30, 50, '#B49C90'), (20, 26, 44, '#EEC48A')]:
    for x in range(x0, x1 + 1):
        if min(x - x0, x1 - x) >= 2 or (x + y) % 2 == 0:
            art_cl.set(x, y, P(col))
b.art(sprite(art_cl, P.legend), 'bg')


def art_birds(g, k, u):
    ink = P('#26304A')
    for (x, y, ph) in [(42, 8, 0), (46, 10, 6)]:
        if ((k + ph) % 16) < 4:
            g.blit([ink + '.' + ink, '.' + ink + '.'], x - 1, y)
        else:
            g.blit(['.' + ink + '.', ink + '.' + ink], x - 1, y)


b.art(anim_sprite(frames_of(art_birds), P.legend), 'anim')

# Far fields and a shelterbelt of trees on the horizon.
far = Grid()
for x in range(64):
    if 34 <= x <= 63:
        top = HORIZON - 1 - (1 if smooth(x, 21, 2.2) > 0.5 else 0) - (1 if smooth(x, 22, 1.4) > 0.75 else 0)
        for y in range(top, HORIZON):
            far.set(x, y, P('#5A5A48'))
for y in range(HORIZON, 49):
    t = min(1.0, (y - HORIZON) / 9)
    for x in range(64):
        band = int((y - HORIZON) ** 1.25 / 1.6) % 3
        col = ['#C8A060', '#B4925A', '#D6B26C'][band]
        far.set(x, y, P(mix(col, '#E8C488', 0.35 * (1 - t))))
b.add(sprite(far, P.legend), 'bg')

# The farmyard strip the barn and silo stand on.
YARD_Y = 46
yard = Grid()
for y in range(43, YARD_Y + 1):
    for x in range(22, 64):
        yard.set(x, y, P('#8E8A4E' if noise(x, y, 34) < 0.75 else '#7E7A46'))
b.add(sprite(yard, P.legend), 'bg')

# The red barn with its gambrel roof, seen from the front-left, and its long side.
barn = Grid()
RED, RED_LIT, RED_SH, RED_DK = '#B03A2C', '#CC4E36', '#8A2C24', '#6E2420'
TRIM = '#EFE4D2'
GABLE = [(27.5, 38.5), (29.5, 34.5), (33.0, 31.5), (38.0, 31.5), (41.5, 34.5), (43.5, 38.5), (43.5, 46.5), (27.5, 46.5)]
fill_poly(barn, GABLE, P(RED))
for (x, y) in barn.lit():
    if x % 3 == 0:
        barn.set(x, y, P(RED_SH))
    elif x < 31:
        barn.set(x, y, P(RED_LIT))
# side wall and roof running back to the right
for x in range(44, 55):
    t = (x - 44) / 10
    eave = 38.5 - t * 1.2
    for y in range(int(round(eave)), YARD_Y + 1):
        barn.set(x, y, P(RED_DK if x % 3 == 0 else RED_SH))
    ridge = 31.5 - t * 1.0
    knee = 34.5 - t * 1.1
    for y in range(int(round(ridge)), int(round(eave))):
        barn.set(x, y, P('#5E5050' if y < knee else '#4A3E40'))
    barn.set(x, int(round(ridge)), P('#7A6C68'))
# trim along the gable edge
edge = [(28, 38), (29, 37), (29, 36), (30, 35), (30, 34), (31, 33), (32, 32), (33, 31), (34, 31), (35, 31), (36, 31),
        (37, 31), (38, 31), (39, 32), (40, 33), (41, 34), (41, 35), (42, 36), (42, 37), (43, 38)]
for (x, y) in edge:
    barn.set(x, y, P(TRIM))
# the big doors with their cross braces, and the hayloft door
for y in range(40, YARD_Y + 1):
    for x in range(31, 40):
        barn.set(x, y, P(RED_SH))
for x in range(31, 40):
    barn.set(x, 40, P(TRIM))
for y in range(40, YARD_Y + 1):
    barn.set(31, y, P(TRIM))
    barn.set(35, y, P(TRIM))
    barn.set(39, y, P(TRIM))
for i in range(5):
    barn.set(32 + i * 3 // 4, 41 + i, P(TRIM)) if 32 + i * 3 // 4 < 35 else None
    barn.set(34 - i * 3 // 4, 41 + i, P(TRIM)) if 34 - i * 3 // 4 > 31 else None
    barn.set(36 + i * 3 // 4, 41 + i, P(TRIM)) if 36 + i * 3 // 4 < 39 else None
    barn.set(38 - i * 3 // 4, 41 + i, P(TRIM)) if 38 - i * 3 // 4 > 35 else None
for y in range(33, 37):
    for x in range(34, 38):
        barn.set(x, y, P('#3A2420' if 34 < x < 37 and 33 < y < 36 else TRIM))
# side windows
for wx in (47, 51):
    barn.set(wx, 41, P('#F0C878'))
    barn.set(wx + 1, 41, P('#E0A860'))
b.add(sprite(barn, P.legend), 'deco')

# The silo: a tall galvanised cylinder with a domed cap, in the side band.
silo = Grid()
SX0, SX1, STOP = 56, 61, 21
for y in range(STOP, YARD_Y + 1):
    for x in range(SX0, SX1 + 1):
        e = (x - SX0) / (SX1 - SX0)
        col = '#D8D0C4' if e < 0.3 else '#B4ACA4' if e < 0.7 else '#8A8480'
        if (y - STOP) % 5 == 0:
            col = mix(col, '#5A5450', 0.35)
        silo.set(x, y, P(col))
for (y, x0, x1) in [(STOP - 1, 57, 60), (STOP - 2, 58, 59)]:
    for x in range(x0, x1 + 1):
        silo.set(x, y, P('#E8E2D8' if x < 59 else '#A8A09A'))
silo.vline(55, 30, YARD_Y, P('#6A6460'))
b.add(sprite(silo, P.legend), 'deco')

# The windpump: a lattice tower on the left, its wheel catching the low sun.
HUB = (6.5, 25.5)
WR = 4.6
pump = Grid()
GROUND_PUMP = 51
TOWER_TOP = HUB[1] + 1.5


def leg_x(y, side):
    t = (y - TOWER_TOP) / (GROUND_PUMP - TOWER_TOP)
    return HUB[0] + side * (0.7 + t * 3.4)


for y in range(int(TOWER_TOP), GROUND_PUMP + 1):
    pump.set(int(round(leg_x(y, -1))), y, P('#3A3638'))
    pump.set(int(round(leg_x(y, 1))), y, P('#3A3638'))
# X-bracing between the legs, bay by bay
bays = [28, 33, 39, 46]
for y0, y1 in zip(bays, bays[1:]):
    pump.line(int(round(leg_x(y0, -1))), y0, int(round(leg_x(y1, 1))), y1, P('#55504E'))
    pump.line(int(round(leg_x(y0, 1))), y0, int(round(leg_x(y1, -1))), y1, P('#55504E'))
# a small platform under the wheel
pump.hline(int(round(HUB[0])) - 2, int(round(HUB[0])) + 2, int(TOWER_TOP) + 1, P('#3A3638'))
# the tail vane, pointing away from the wind
for x in range(0, 5):
    pump.set(x, int(HUB[1]), P('#4A4446'))
fill_poly(pump, [(-0.5, 22.5), (2.5, 23.5), (2.5, 26.5), (-0.5, 27.5)], P('#C8BCA8'))
pump.vline(2, 23, 27, P('#8A8070'))
b.add(sprite(pump, P.legend), 'bg')


# The wheel: eight blades turning two blade-widths a loop, which repeats seamlessly.
def wheel(g, k, u):
    rot = 2 * u
    for y in range(int(HUB[1] - WR) - 1, int(HUB[1] + WR) + 2):
        for x in range(int(HUB[0] - WR) - 1, int(HUB[0] + WR) + 2):
            dx, dy = x - HUB[0], y - HUB[1]
            r = math.hypot(dx, dy)
            if r > WR + 0.3 or r < 0.9:
                continue
            a = math.atan2(dy, dx) / (2 * math.pi) * 8 - rot
            f = a % 1.0
            if r > WR - 0.7:
                g.set(x, y, P('#4E4844'))                  # the rim
            elif f < 0.46:
                g.set(x, y, P('#F2E6CE' if f < 0.23 else '#BCAE96'))
    g.set(int(round(HUB[0])), int(round(HUB[1])), P('#3A3638'))


b.add(anim_sprite(frames_of(wheel), P.legend), 'anim')

# The wheat: golden heads in rows, finer with distance.
WHEAT = ['#9E7234', '#BC8C3E', '#D4A44C', '#E6BC5E']
wheat = Grid()
WHEAT_TOP = 47


def wheat_top(x):
    return WHEAT_TOP + 0.6 * math.sin(x / 3.1)


heads = set()
for y in range(43, 64):
    for x in range(64):
        if y < wheat_top(x):
            continue
        near = (y - WHEAT_TOP) / (63 - WHEAT_TOP)
        off = int(noise(0, y, 33) * 3)
        if (x + off) % 3 == 0:
            col = WHEAT[3]                          # a head of grain
            heads.add((x, y))
        elif (x + off) % 3 == 1 and near > 0.3:
            col = WHEAT[1]                          # stems in shadow
        else:
            col = WHEAT[2]
        if y - wheat_top(x) < 1:
            col = WHEAT[3]
        if near > 0.6 and noise(x, y, 31) < 0.1:
            col = WHEAT[0]
        wheat.set(x, y, P(col))
b.add(sprite(wheat, P.legend), 'bg')

# Keep the ripple clear of the barn, silo and windpump.
blocked = set()
for g in (barn, silo):
    for (x, y) in g.lit():
        for dx in (-2, -1, 0, 1, 2):
            for dy in (-2, -1, 0, 1, 2):
                blocked.add((x + dx, y + dy))
for (x, y) in pump.lit():
    blocked.add((x, y))


# Gusts run away across the wheat: soft bands of light, closer together with distance, one band a loop.
def ripple(g, k, u):
    for y in range(WHEAT_TOP + 1, 64):
        z = 60.0 / (y - 40)                          # distance into the field
        for x in range(64):
            if (x, y) in blocked:
                continue
            ph = math.sin(2 * math.pi * (z / 2.2 - u) + 0.9 * math.sin(x / 6.5) + 0.5 * math.sin(x / 2.9 + y))
            if ph > 0.8:
                g.set(x, y, P('#FFF0B4' if (x, y) in heads else '#F0CA72'))
            elif ph > 0.5 and (x, y) in heads:
                g.set(x, y, P('#F8DC94'))


b.add(anim_sprite(frames_of(ripple), P.legend), 'anim')


# A hawk soaring in small circles in the top-right corner.
HAWK = {'h': '#3A2A24', 'H': '#5A4232'}


def hawk(g, k, u):
    a = 2 * math.pi * u
    cx = 58.0 + 2.4 * math.cos(a)
    cy = 9.5 + 1.2 * math.sin(a)
    tilt = math.sin(a)
    if tilt > 0.4:
        rows = ["hH.....", ".hhhhhH", "...h..."]
    elif tilt < -0.4:
        rows = [".....Hh", "Hhhhhh.", "...h..."]
    else:
        rows = ["H.....H", ".hhhhh.", "...h..."]
    x0, y0 = int(round(cx)) - 3, int(round(cy)) - 1
    for ry, row in enumerate(rows):
        for rx, ch in enumerate(row):
            if ch != '.':
                g.set(x0 + rx, y0 + ry, P(HAWK[ch]))


b.add(anim_sprite(frames_of(hawk), P.legend), 'anim')

b.finish('#1C4A78', ('#FFF8EC', '#FFE8C4'),
         {"title": "Prairie Farm", "category": "nature",
          "description": "Golden wheat ripples past a red barn and silo while a windpump spins and a hawk circles at sundown. #prairie #farm #pixelart"},
         speed_ms=150, sky=SKY)
