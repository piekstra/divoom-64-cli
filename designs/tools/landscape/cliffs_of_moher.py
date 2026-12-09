import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from countryside_kit import (CBuilder, Pal, Sky, Grid, sprite, anim_sprite, frames_of, noise, cloud, mix)  # noqa: E402

P = Pal()
b = CBuilder('cliffs-of-moher', P)
HORIZON = 34

SKY = Sky([(0, '#2A5A96'), (12, '#3A70AE'), (22, '#5788C0'), (28, '#9AB4C8'), (33, '#E6D6AE'), (34, '#F0DCAE')])
b.add(SKY.layer(P), 'bg', sky=True)

# The late sun low in the west, over the sea, in the top-left corner.
sun = Grid()
for y in range(4, 26):
    for x in range(0, 14):
        d = math.hypot(x - 5.5, y - 14.5)
        if d <= 3.6:
            sun.set(x, y, P('#FFF4D2' if d < 2.4 else '#FFE6A0'))
        elif d <= 5.2 and x < 12:
            sun.set(x, y, P(mix(SKY.at(y), '#FFE2A0', 0.35)))
b.add(sprite(sun, P.legend), 'bg')

# A soft bank of cloud on the horizon.
haze = Grid()
cloud(haze, P, SKY, [(15, 32.6, 5, 1.6), (21, 32.2, 4, 1.8), (27, 33, 4, 1.2), (9, 33.2, 3, 1)],
      shades=('#F6E8C8', '#EAD8B4', '#D8C4A4'))
b.add(sprite(haze, P.legend), 'bg')


# Art version: a long wisp of cloud and two gulls riding the wind with slow wing beats.
def art_wisp(g, k, u):
    w = 2 * math.pi * u
    cloud(g, P, SKY, [(26, 11, 7, 1.4), (33, 10.2, 5, 1.6), (40, 11.2, 5, 1.2), (21, 11.8, 4, 0.9)],
          dx=0.6 * math.sin(w), shades=('#FFF4DC', '#ECE4D6', '#C8CCD6'))


def art_gulls(g, k, u):
    ink, lite = P('#F4F2EC'), P('#5A6474')
    for (x, y, ph) in [(30, 18, 0), (38, 15, 9)]:
        dy = 1 if ((k + ph) % 16) >= 8 else 0
        up = ((k + ph) % 16) in (2, 3, 4, 5)
        if up:
            g.blit([lite + '...' + lite, '.' + ink + ink + ink + '.'], x - 2, y + dy)
        else:
            g.blit(['.' + ink + ink + ink + '.', lite + '...' + lite], x - 2, y + dy)


b.art(anim_sprite(frames_of(art_wisp), P.legend), 'anim')
b.art(anim_sprite(frames_of(art_gulls), P.legend), 'anim')


# The sea: darker toward the viewer, with a pale path of light under the sun.
SEA = ['#4C7AA4', '#3E6E9A', '#336290', '#2A5886', '#22507C', '#1C4872']


def sea_col(x, y):
    t = (y - HORIZON) / (63 - HORIZON)
    base = SEA[min(len(SEA) - 1, int(t * 1.5 * len(SEA)))]
    path = math.exp(-((x - 6 - (y - HORIZON) * 0.12) / (1.6 + t * 4)) ** 2)
    a = 0.5 * path * (1 - t * 0.6)
    a = 0.22 if a > 0.3 else 0.12 if a > 0.14 or (a > 0.06 and (x + y) % 2) else 0
    return mix(base, '#E8D8A8', a) if a else base


sea = Grid()
for y in range(HORIZON, 64):
    for x in range(64):
        col = sea_col(x, y)
        if noise(x // 3, y, 2) < 0.18:
            col = mix(col, '#0E3A5E', 0.25)
        sea.set(x, y, P(col))
b.add(sprite(sea, P.legend), 'bg')


# Cliffs: each a grassy top over a dark face of layered rock, lit from the sun on the left.
def cliff(g, edge, top, foot, x_max, face, grass, k, lit='#8C7462', crack=None, strata=2.6):
    """edge(y): x of the seaward profile; top(x): row of the grass brink; foot: row where it meets the sea."""
    for y in range(0, foot + 1):
        for x in range(0, x_max + 1):
            if x < edge(y):
                continue
            t = top(x)
            if y < t:
                continue
            if y < t + grass[3](x):                      # grassy top
                gy = y - t
                col = grass[0] if gy == 0 else grass[1] if noise(x, y, k) < 0.75 else grass[2]
                g.set(x, y, P(col))
                continue
            yy = y + 0.12 * (x - 40)
            s = math.floor(yy / strata)
            col = face[int(noise(s, 0, k) * (len(face) - 1))]
            fy = yy - s * strata
            if fy < 1.0:
                col = face[-1]                           # the lit top of each layer
            elif fy >= strata - 1.0:
                col = mix(col, '#101018', 0.3)           # shadow under the next layer's lip
            if crack and noise(x // 2, s, k + 1) < crack and fy >= 1.0:
                col = mix(col, '#101018', 0.2)           # weathered joints
            ex = x - edge(y)
            if ex < 1.0:
                col = lit                                # sunlit seaward edge
            elif ex < 2.0:
                col = mix(lit, col, 0.5)
            g.set(x, y, P(col))
    # grass lip spilling a pixel down the face at the brink
    return g


rock = Grid()
# The far headland, faint in the haze.
cliff(rock, lambda y: 3 + 0.4 * (y - 35), lambda x: 35.0 + 0.02 * x, 38, 14,
      ['#8C8A9C', '#9894A6', '#A4A0B0'], ['#86AE82', '#7AA27A', '#7AA27A', lambda x: 1], 1, lit='#C8B8A8', strata=2)
# The middle headland with O'Brien's Tower.
cliff(rock, lambda y: 13 + 0.35 * (y - 33) + 0.8 * math.sin(y * 1.3), lambda x: 31.8 + 0.06 * (x - 13), 44, 40,
      ['#5E5A6C', '#6A6476', '#746C7C', '#867C88'], ['#78B86A', '#5AA058', '#4A8C4C', lambda x: 1.6], 2,
      lit='#B4967A', crack=0.08)


# The near cliff, tall and dark, its brink rising into the corner on the right.
def near_top(x):
    if x <= 52:
        return 26.0 + (52 - x) * 0.1
    return 26.0 - (x - 52) * 0.55


def near_edge(y):
    return 34.5 + 1.4 * math.sin(y / 2.7) + 0.9 * math.sin(y / 1.3 + 1) - (y - 30) * 0.12


cliff(rock, near_edge, near_top, 57, 63,
      ['#34323C', '#3E3A46', '#46424E', '#4E4854', '#5E5862'],
      ['#6CC85E', '#46A84C', '#36923F', lambda x: 2 + max(0, x - 50) * 0.25], 3, lit='#9A7A62', crack=0.12,
      strata=3.2)
# O'Brien's Tower on the middle headland's brink.
for y in range(27, 32):
    rock.set(26, y, P('#9C94A0'))
    rock.set(27, y, P('#B4AAB2'))
    rock.set(28, y, P('#9C94A0'))
rock.set(26, 26, P('#9C94A0'))
rock.set(28, 26, P('#9C94A0'))
rock.set(27, 29, P('#4A4450'))

# Boulders at the foot of the near cliff, and a low shelf of rock where the puffins stand.
for (bx, by, r) in [(31, 57, 2.2), (35.5, 56.5, 2.6), (40, 57.5, 2.0), (27.5, 57.6, 1.6)]:
    for y in range(int(by - r), 59):
        for x in range(int(bx - r) - 1, int(bx + r) + 2):
            if ((x - bx) / r) ** 2 + ((y - by) / (r * 0.8)) ** 2 <= 1:
                lit = (bx - x) + (by - y)
                rock.set(x, y, P('#6E6470' if lit > 1.2 else '#4A4450' if lit > -0.5 else '#33303A'))
SHELF_Y = 54
# A broad sea stack at the cliff foot, its flat top tufted with grass and pink thrift.
for y in range(SHELF_Y, 61):
    t = (y - SHELF_Y) / 6
    xl = 21 - 1.5 * t + 0.6 * math.sin(y * 1.7)
    for x in range(int(round(xl)), 37):
        if x >= near_edge(y) - 0.5:
            continue
        if y == SHELF_Y:
            col = '#58A050' if noise(x, 4, 9) < 0.65 else '#E89AB4'
        elif y == SHELF_Y + 1:
            col = '#8A7C7C' if x < 30 else '#7A6E72'
        else:
            ex = x - xl
            yy = y + 0.12 * (x - 40)
            col = '#9A7A62' if ex < 1 else '#4E4854' if int(yy / 2) % 2 else '#3E3A46'
        rock.set(x, y, P(col))
b.add(sprite(rock, P.legend), 'bg')


# Foam churning at the foot of the cliffs.
FEET = [(near_edge, 57, 63, 0), (lambda y: 13 + 0.35 * (y - 33) + 0.8 * math.sin(y * 1.3), 44, 40, 1)]


def foam(g, k, u):
    w = 2 * math.pi * u
    # near cliff and the stack: a surging band of white water along the foot
    for x in range(15, 64):
        foot = 57 if x >= near_edge(57) - 1 else 61
        if foot == 61 and rock.get(x, 60) == '.':
            foot = 57                       # open water between the stack and the cliff
        n = noise(x, 0, 20)
        h = 1.15 + 0.85 * math.sin(w + x * 0.45 + n * 2.5)
        if x < 19:
            h -= 0.8
        for i in range(0, 3):
            y = foot + i
            if y > 63 or (rock.get(x, y) != '.' and i > 0):
                continue
            if i == 0 and h > 0.35:
                g.set(x, y, P('#F4FAF8' if h > 0.9 else '#C4DCE4'))
            elif i == 1 and h > 1.25:
                g.set(x, y, P('#D8EAEE' if h > 1.6 else '#9EC0D0'))
            elif i == 2 and h > 1.8:
                g.set(x, y, P('#8FB4C8'))
        if h > 1.9 and foot == 57 and x > near_edge(56) + 1:
            g.set(x, 56, P('#DCECF0'))      # spray thrown up the rock
    # flecks of foam drifting out on the swell
    for i, (fx, fy) in enumerate([(24, 62), (33, 63), (45, 62), (53, 63), (60, 62), (19, 59)]):
        dx = int(round(1.5 * math.sin(w + i * 1.3)))
        g.set(fx + dx, fy, P('#B4D0DC'))
    # middle headland: surf along its foot
    for x in range(int(13 + 0.35 * 11) - 2, int(near_edge(45)) - 1):
        surge = 0.5 + 0.5 * math.sin(w + x * 0.8 + noise(x, 1, 21) * 6)
        g.set(x, 45, P('#E8F0EE' if surge > 0.55 else '#A8C4D0'))
        if surge > 0.6:
            g.set(x, 46, P('#9ABCCC'))
    # the far headland
    for x in range(3, 15):
        if 0.5 + 0.5 * math.sin(w + x * 1.1) > 0.4:
            g.set(x, 39, P('#C8D8DC'))


b.add(anim_sprite(frames_of(foam), P.legend), 'anim')

# Glints on the path of sunlight.
GL = [(6, 42), (9, 45), (5, 48), (11, 51), (7, 55), (13, 59)]


def glints(g, k, u):
    for i, (x, y) in enumerate(GL):
        ph = (k + i * 5) % 16
        if ph < 9:
            dx = int(round(1.2 * math.sin(2 * math.pi * (u + i * 0.21))))
            g.set(x + dx, y, P('#FFF2C8'))
            if 3 <= ph <= 5:
                g.set(x + dx + 1, y, P('#FFE6A8'))


b.add(anim_sprite(frames_of(glints), P.legend), 'anim')

# Puffins on the shelf, facing the sea; the middle one bobs its head.
PUF = {'k': '#18161C', 'w': '#F2EEE6', 'g': '#C4C0BC', 'o': '#F06A24', 'y': '#F4B23A', 'f': '#F07A2A'}
PUFFIN = [".kk.",
          "kwwk",
          "owkk",
          ".wkk",
          ".wgk",
          ".f.f"]
PUFFIN_BOB = ["....",
              ".kk.",
              "kwwk",
              "owgk",
              ".wgk",
              ".f.f"]


def puffin(g, rows, x, y):
    for ry, row in enumerate(rows):
        for rx, ch in enumerate(row):
            if ch != '.':
                g.set(x + rx, y + ry, P(PUF[ch]))


still = Grid()
puffin(still, PUFFIN, 22, SHELF_Y - 6)
puffin(still, PUFFIN, 32, SHELF_Y - 6)
b.add(sprite(still, P.legend), 'deco')


def bobber(g, k, u):
    puffin(g, PUFFIN_BOB if (k % 8) in (3, 4, 5) else PUFFIN, 27, SHELF_Y - 6)


b.add(anim_sprite(frames_of(bobber), P.legend), 'anim')

b.finish('#2A5A96', ('#FFFFFF', '#FFF1D6'),
         {"title": "Cliffs of Moher", "category": "nature",
          "description": "The Cliffs of Moher catch the late sun as the Atlantic churns at their feet and puffins bob on a ledge. #ireland #cliffsofmoher #pixelart"},
         speed_ms=170, sky=SKY)
