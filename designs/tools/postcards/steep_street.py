"""steep-street: Steep Street, the eighth design of Summer Postcards (2027-06-26).

The picture. Four tall, narrow wooden houses step up a very steep street on a bright, cool
summer afternoon: butter yellow, rose, sage and lavender, each with a peaked gable, white
trim, a bay window with a flower box, and a door at the top of a small stoop. The street
climbs from the lower left corner to the right edge; the walls stay upright and each base
sits a step above the last. A round-backed red car is parked on the slope with its front
wheel turned to the kerb, and in the art version someone is out with a dog. To the left the hill drops away to
small roofs and the bay far below, with two sails, blue hills, and the tops of a bridge's two
towers over a low bank of fog. The houses, car and bridge are our own, drawn from no real ones.

The loop, 48 frames at 200 ms (9.6 s). The fog rolls in over the bay from the left, covers the
roofs below, and laps round the foot of the street and the lowest house. As it arrives two
windows warm. It thins and sinks, the windows ease back, and the bay is clear again. A kite
over the bay sways a pixel either way.

The face. Three houses stand below row 27 and the fourth rises in the column at the right of
the clock; sky fills the clock's space, and the fog stays below row 32. The art version has
taller houses, climbing from the foot of the street to the top of the panel.

Flicker. Fog over white trim is the trap. The puffs really move, but a pixel's fog may only
thicken until the bank is full and only thin after it (a running maximum, then a running
minimum), and its colour is fixed per pixel, so each pixel changes one way and back once.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import postcards_kit as pk  # noqa: E402
from postcards_kit import N, mix, shade, stops_colour, hold, make_ramp, smoothstep, rgb, hexc  # noqa: E402

SLUG = 'steep-street'
META = {"title": "Steep Street", "category": "nature",
        "description": "Painted wooden houses climb a steep street as fog rolls in over the bay below. "
                       "#fog #summer #pixelart"}

pk.register_ramps({
    'sp_ss_butter': make_ramp(['#8A5430', '#C88C3C', '#F0BE4C', '#FFDC74', '#FFF0AC']),
    'sp_ss_rose':   make_ramp(['#6E2A50', '#AC4C6C', '#E07C8C', '#F8A4A4', '#FFD0C8']),
    'sp_ss_sage':   make_ramp(['#24504C', '#44806A', '#78AC82', '#A4CC98', '#D4E8C0']),
    'sp_ss_lav':    make_ramp(['#443478', '#6C58A8', '#9C84D0', '#BCA8E6', '#E0D4F8']),
    'sp_ss_slate':  make_ramp(['#24264A', '#3C4068', '#5C6288', '#848CAC', '#B4BCD0']),
    'sp_ss_road':   make_ramp(['#4A4868', '#686684', '#8C889C', '#ACA6B0', '#CCC6C8']),
})

SKY = [(0, '#4FA0E8'), (12, '#70B6EF'), (24, '#98CEF4'), (32, '#C0E2F4'), (40, '#DCEEF2')]

# houses, lowest first: (left column, base row, ramp, gable rows, storeys (glass rows, apron rows), attic)
FACE = dict(
    horizon=35, width=12, ground=(29, 61, 8 / 12),
    houses=[(18, 61, 'sp_ss_butter', 6, [(4, 0), (3, 0)], 0), (30, 53, 'sp_ss_rose', 6, [(4, 0), (3, 0)], 1),
            (42, 45, 'sp_ss_sage', 6, [(4, 0), (3, 0)], 0), (54, 37, 'sp_ss_lav', 6, [(5, 1), (5, 1), (4, 0)], 1)],
    car=(52, 10.5), walker=None, tree=(13, 61), kite=(3, 9), sails=[(2, 41, 1), (11, 39, 0)], towers=(3, 13),
    clouds=[(0, 5, 3), (0, 3, 2), (0, 6, 24), (1, 4, 23)], town=51, warm=[(0, 0), (1, 1)])
ART = dict(
    horizon=32, width=13, ground=(29, 54, 9 / 13),
    houses=[(17, 54, 'sp_ss_butter', 8, [(5, 1), (4, 0)], 0), (30, 45, 'sp_ss_rose', 8, [(5, 1), (4, 0)], 1),
            (43, 36, 'sp_ss_sage', 8, [(5, 1), (4, 0)], 0), (56, 27, 'sp_ss_lav', 8, [(5, 1), (4, 0)], 1)],
    car=(44, 12.5), walker=(55, 24.6), tree=(12, 60), kite=(9, 8), sails=[(2, 39, 1), (11, 36, 0)], towers=(3, 13),
    clouds=[(20, 33, 8), (23, 30, 7), (25, 28, 6), (0, 6, 20), (1, 4, 19)], town=49, warm=[(0, 1), (1, 1)])


def ground(L, x):
    """The row where the pavement meets the houses at column x."""
    gx, gy, s = L['ground']
    return gy - (x - gx) * s


def put(f, x, y, c):
    if 0 <= x < N and 0 <= y < N:
        f[(x, y)] = c


# ---- beyond: sky, hills, bridge, bay, the roofs below

SAIL = ["..w..",
        ".sw..",
        ".sww.",
        "ssww.",
        "sswww",
        ".hhh."]
SAIL2 = [".w.", "sw.", "sww", ".h."]


def beyond(v, L):
    f, H = {}, L['horizon']
    for y in range(N):
        for x in range(N):
            if y < H:
                c = stops_colour(SKY, y)
            else:
                t = (y - H) / 18
                c = mix('#8CCBE4', '#2E86BC', min(1, t))
            f[(x, y)] = c
    for (x0, x1, y) in L['clouds']:
        for x in range(x0, x1 + 1):
            f[(x, y)] = '#FFFFFF' if y != L['clouds'][0][2] or not v.art else '#E4F0FA'
    for x in range(30):                                    # two ranges of hills
        a = 3.4 + 1.8 * math.sin(x * 0.33 + 2.2)
        b = 1.8 + 1.4 * math.sin(x * 0.42 + 5.2)
        for y in range(H - 6, H):
            if y >= H - b:
                f[(x, y)] = '#5E8EC0'
            elif y >= H - a:
                f[(x, y)] = '#86AFD6'
    ta, tb = L['towers']
    top = H - 7
    for x in range(0, 24):                                 # the cable, then the two towers
        u = (x - (ta + tb) / 2) / ((tb - ta) / 2)
        y = round(top + 1 + 4.0 * (1 - min(1, abs(u)) ** 2)) if abs(u) <= 1 else round(top + 1 + 5 * (abs(u) - 1) * 1.6)
        if y < H:
            f[(x, y)] = mix(f[(x, y)], '#A8646C', 0.45)
    for tx in (ta, tb):
        for y in range(top, H + 1):
            for dx in (-1, 1):
                put(f, tx + dx, y, '#C4685C' if dx < 0 else '#A04E58')
            if y in (top + 1, top + 4):
                put(f, tx, y, '#B05A5A')
    for x in range(30):                                    # the bank that always lies out there
        h = 1.2 + 1.1 * math.sin(x * 0.9 + 0.6) + 0.7 * math.sin(x * 0.37)
        for y in range(H - 3, H + 2):
            if y >= H - h:
                f[(x, y)] = '#FFFFFF' if y - 1 < H - h else '#E6EEF6'
    for (y, x0, x1) in ((H + 4, 5, 8), (H + 6, 12, 16), (H + 9, 1, 4), (H + 11, 8, 12), (H + 13, 3, 5)):
        for x in range(x0, x1 + 1):
            f[(x, y)] = mix(f[(x, y)], '#D8F2F6', 0.45)
    leg = {'w': '#FFFFFF', 's': '#C4D8EE', 'h': '#B8433C'}
    for (x, y, big) in L['sails']:
        pk.sprite(f, x, y, SAIL if big else SAIL2, leg)
    # the town at the hill's foot: treetops, and small roofs with lit and shaded sides
    T = L['town']
    for x in range(30):
        e = T + 1.0 * math.sin(x * 0.8 + 1) + (0.5 if x % 3 else 0)
        for y in range(int(e), N):
            q = pk.vnoise(x, y, 2.6, 4)
            f[(x, y)] = shade('sp_leaf', 2.6 + 4.4 * q + (1.2 if y - e < 1 else 0))
    for (x, y, wall, roof) in ((0, T + 2, '#FFF0D8', '#D8684C'), (6, T + 3, '#BEDCEC', '#B85048'),
                               (2, T + 7, '#FCD0B8', '#C05A4C'), (9, T + 8, '#FFF0D8', '#D8684C')):
        for j, (a, b) in enumerate(((1, 3), (0, 4))):
            for i in range(a, b + 1):
                put(f, x + i, y + j, roof if i < 3 else mix(roof, '#4A2A50', 0.35))
        for j in (2, 3):
            for i in range(0, 5):
                put(f, x + i, y + j, '#4C6490' if j == 2 and i in (1, 3) else wall if i < 4 else mix(wall, '#6C6C9C', 0.4))
    return f


# ---- the houses

def house(f, L, i, warm):
    x0, base, ramp, G, storeys, attic = L['houses'][i]
    W = L['width']
    fx, fw = x0 + 2, W - 2                                  # two columns of side wall, then the front
    x1 = fx + fw - 1
    H = G + 1 + sum(1 + g + 1 + a for g, a in storeys) - 1 + 2
    top = base - H + 1
    white, white2 = shade('sp_white', 9), shade('sp_white', 6)
    mid = (fx + x1) / 2
    # the side wall and the roof's far slope, in shade
    for y in range(top + G, math.ceil(ground(L, x0)) + 1):
        for x in (x0, x0 + 1):
            put(f, x, y, shade(ramp, 2.6 if x == x0 else 3.2))
    for j in range(G):                                     # the gable
        half = 0.5 + (fw / 2 + 0.5) * j / (G - 1)
        for x in range(x0 - 1, x1 + 2):
            d = abs(x - mid)
            if d <= half:
                edge = d > half - 1.35
                put(f, x, top + j, (white if x < mid else white2) if edge
                    else shade(ramp, 5.0 if (j + (x // 2)) % 2 else 5.9))
            elif x < mid and d <= half + 2:
                put(f, x, top + j, shade('sp_ss_slate', 4.0 if d > half + 1 else 5.4))
    c = int(mid)
    ay = top + G - (4 if G > 6 else 3)
    for x in (c, c + 1):                                   # the attic's small window
        for y in (ay, ay + 1):
            put(f, x, y, '#3C5488' if not attic else '#54709C')
    for x in range(x0, x1 + 2):                            # the cornice
        put(f, x, top + G, white if x > x0 + 1 else white2)
    y = top + G + 1
    for s, (g, apron) in enumerate(storeys):
        last = s == len(storeys) - 1
        rows = g + 1 + apron
        for yy in range(y, y + rows + 1):
            for x in range(fx, x1 + 1):
                put(f, x, yy, shade(ramp, 6.8 if yy > y or s else 5.2))
            put(f, x1, yy, white2)
        e = warm if (i, s) in [tuple(w) for w in L['warm']] else 0.0
        for yy in range(y, y + g):                         # the bay: a wide pane between two narrow ones
            t = (yy - y) / max(1, g - 1)
            for dx in range(0, 8):
                if dx in (0, 2, 5, 7):
                    col = white if dx < 5 else white2
                else:
                    col = mix('#7FA8D4', '#34497E', min(1, 0.25 + t * 1.1))
                    if dx == 6:
                        col = mix(col, '#283868', 0.45)
                    if dx == 1:
                        col = mix(col, '#A8CCEC', 0.25)
                    hot = '#FFE28A' if t < 0.6 else '#FFC25C'  # by way of a dusky amber, never grey
                    col = mix(col, '#C88A5C', 2 * e) if e < 0.5 else mix('#C88A5C', hot, 2 * e - 1)
                put(f, fx + dx, yy, col)
        for dx in range(0, 8):                             # its sill, with a flower box under the wide pane
            put(f, fx + dx, y + g, white if dx < 6 else white2)
        blooms = (['#F0465C', '#3E9A4C', '#FF7E8E', '#3E9A4C'], ['#FFFFFF', '#2F8A48', '#FFD84C', '#2F8A48'])[i % 2]
        if not last:
            for k, dx in enumerate((2, 3, 4, 5)):
                put(f, fx + dx, y + g - 1, blooms[k])
                put(f, fx + dx, y + g, '#8A4A3C')
        for a in range(apron):
            for dx in range(0, 8):
                put(f, fx + dx, y + g + 1 + a, shade(ramp, 7.8 if dx < 5 else 5.6))
        dx0 = x1 - 2 if fw > 10 else x1 - 1
        if not last:                                       # a slim window over the door
            for yy in range(y + 1, y + g):
                put(f, dx0 + (fw > 10), yy, '#4A6494' if yy > y + 1 else '#84AAD0')
            for x in range(fx, x1 + 1):
                put(f, x, y + rows, shade('sp_white', 8) if x < x1 else white2)
            y += rows + 1
        else:
            door = ('#2E6A8C', '#4A3468', '#A83C44', '#2C5C58')[i]
            for x in range(dx0, x1 + 1):
                put(f, x, y, white)
                for yy in range(y + 1, y + g + 1):
                    put(f, x, yy, door if x < x1 else mix(door, '#1C1C40', 0.35))
    # the foundation, level above a ground that falls away, and the stoop
    for x in range(fx, x1 + 1):
        for yy in range(base - 1, math.ceil(ground(L, x)) + 1):
            put(f, x, yy, shade(ramp, 4.0 if yy == base - 1 else 3.4))
    return dx0, base


def stoop(f, L, i):
    x0, base = L['houses'][i][:2]
    x1 = x0 + L['width'] - 1
    dx0 = x1 - (2 if L['width'] > 12 else 1)
    for j in range(4):
        for x in range(dx0 - j, x1 + 1):
            put(f, x, base - 1 + j, shade('sp_stone', 9 if j % 2 == 0 else 5.4))


# ---- the street

def street(f, L):
    for x in range(N):
        g = ground(L, x)
        for y in range(max(0, math.floor(g)), N):
            d = y - g
            if d < 0:
                continue
            if d < 4:                                      # the pavement, jointed
                c = shade('sp_stone', 8.2 if d >= 1 else 6.4)
                if x % 6 == 0 and d >= 1:
                    c = shade('sp_stone', 6.6)
            elif d < 5:
                c = shade('sp_stone', 10)
            elif d < 6.2:
                c = shade('sp_ss_road', 2.2)
            elif d < 23:
                c = shade('sp_ss_road', 6.4 + 0.5 * (pk.vnoise(x * 0.9 + y * 0.5, d * 1.6, 5, 2) - 0.5))
                if 16.2 <= d < 17.6 and x % 9 < 5:
                    c = '#FFE9B4'
            elif d < 24.2:
                c = shade('sp_stone', 10)
            elif d < 28:
                c = shade('sp_stone', 7.8)
            else:                                          # a garden on the near side
                q = pk.vnoise(x, y, 2.2, 8)
                c = shade('sp_leaf', 3.0 + 4.5 * q + (1.5 if d < 29.4 else 0))
                if pk.noise(x // 2, y // 2, 12) > 0.72:
                    c = '#F48CB4' if (x + y) % 2 else '#FFC0D4'
            f[(x, y)] = c


def car(f, L):
    """A round-backed car of no make, nose downhill, tilted with the street: drawn flat and
    large, turned, and each panel pixel given the colour that fills most of it."""
    S, w, h = 16, 34, 34
    im = Image.new('P', (w * S, h * S), 0)
    pal = ['#000000', '#E23A3C', '#FF7A66', '#A8223E', '#BFE4F4', '#262440', '#E4DCE4', '#FFF2C0', '#FFF4E4', '#45436A']
    d = ImageDraw.Draw(im)
    ox, oy = 7, 20                                         # the body's left end, the wheels' foot

    def P(*pts):
        return [((ox + a) * S, (oy + b) * S) for a, b in pts]

    d.polygon(P((6, -5.5), (7.4, -9.4), (9, -10.4), (14, -10.4), (16.4, -9), (18.6, -5.5)), fill=1)   # the cabin
    d.polygon(P((7.2, -5.8), (8.5, -9), (11.3, -9), (11.3, -5.8)), fill=4)
    d.polygon(P((12.4, -5.8), (12.4, -9), (14.6, -9), (16.8, -5.8)), fill=4)
    d.rounded_rectangle(P((0.2, -6.2), (21.4, -1.8)), radius=2.2 * S, fill=1)
    d.rectangle(P((1.4, -6.2), (19.6, -5.2)), fill=2)
    d.polygon(P((8.4, -9.6), (9, -10.4), (14, -10.4), (15.4, -9.6)), fill=2)
    d.rectangle(P((1, -2.8), (20.6, -1.8)), fill=3)
    d.rectangle(P((20.6, -3.4), (22.2, -2.2)), fill=6)
    d.ellipse(P((-0.3, -6.0), (2.0, -3.8)), fill=7)
    d.ellipse(P((14.4, -4.4), (19, 0.1)), fill=5)
    d.ellipse(P((15.7, -3.2), (17.7, -1.2)), fill=6)
    # the front wheel, turned to the kerb: narrow, its tread showing beside it
    d.ellipse(P((4.4, -4.4), (7.4, 0.2)), fill=9)
    d.ellipse(P((2.9, -4.4), (6.2, 0.4)), fill=5)
    ang = math.degrees(math.atan(L['ground'][2]))
    cx, cy = (ox + 10.8) * S, oy * S
    im = im.rotate(ang, resample=Image.NEAREST, center=(cx, cy))
    a = np.array(im)
    X, off0 = L['car']                                     # its middle, and the wheels' foot below the houses' line
    Y = ground(L, X) + off0
    sx, sy = round(X - cx / S), Y - cy / S
    off = int(round((sy - math.floor(sy)) * S))
    a = np.roll(a, off, axis=0)
    sy = math.floor(sy)
    cells = {}
    for y in range(h):
        for x in range(w):
            t = np.bincount(a[y * S:(y + 1) * S, x * S:(x + 1) * S].ravel(), minlength=10)
            if t[0] < S * S * 0.5:
                cells[(sx + x, sy + y)] = int(np.argmax(t[1:])) + 1
    for (x, y) in list(f):                                 # its shadow on the road, toward the hill
        d0 = y - ground(L, x) - off0
        if -3 < d0 < 1.7 - 1.2 * max(0, abs(x - X - 0.5) - 7):
            f[(x, y)] = shade('sp_ss_road', 3.4)
    for (x, y), c in cells.items():
        put(f, x, y, pal[c])


def walker(f, L):
    """Someone in a yellow coat, and a small brown dog a few steps ahead, uphill."""
    x, off = L['walker']
    y = round(ground(L, x) + off)
    for j, row in enumerate(('hh', 'kk', 'cc', 'cd', 'cd', 'nn', 'nn')):
        for a, ch in enumerate(row):
            put(f, x + a, y - 6 + j, {'h': '#5A3440', 'k': '#F0B894', 'c': '#FFD84C', 'd': '#E8A830', 'n': '#2C2C58'}[ch])
    dy = round(ground(L, x + 4) + off)
    for (a, b) in ((5, -2), (6, -2), (3, -1), (4, -1), (5, -1), (3, 0), (5, 0)):
        put(f, x + a, dy + b, '#7A3C22')


def shrubs(f, L):
    """A low bush in flower against each foundation, where the ground falls away."""
    for i, (x0, base) in enumerate([h[:2] for h in L['houses']]):
        bloom = ('#FF7E9C', '#FFF4E4', '#FFC84C', '#FF9CB8')[i]
        for dx, up in ((0, 2), (1, 3), (2, 4), (3, 3), (4, 4), (5, 2)):
            g = round(ground(L, x0 + 1 + dx))
            for j in range(up):
                put(f, x0 + 1 + dx, g - j, bloom if (dx, j) in ((1, 1), (2, 3), (4, 2)) else shade('sp_leaf', 3.2 + 1.3 * j))


def tree(f, L):
    x0, y0 = L['tree']
    for y in range(y0 - 9, N):
        put(f, x0, y, shade('sp_timber', 5))
        put(f, x0 + 1, y, shade('sp_timber', 3))
    for (cx, cy, r) in ((x0 + 0.6, y0 - 11, 3.9), (x0 - 1.4, y0 - 8.4, 2.9), (x0 + 2.8, y0 - 8.2, 2.7)):
        for y in range(N):
            for x in range(N):
                dx, dy = (x + 0.5 - cx) / r, (y + 0.5 - cy) / r
                if dx * dx + dy * dy < 1:
                    li = -0.6 * dx - 0.8 * dy
                    f[(x, y)] = shade('sp_leaf', 7.8 if li > 0.4 else 5.8 if li > -0.25 else 3.8)


# ---- the fog

YY, XX = np.mgrid[0:N, 0:N] + 0.5
IN, OUT = (4, 25), (27, 47)
SLEW = 0.2                     # the most a pixel's fog may change in a frame


def puffs_of(L, front):
    """The bank's round puffs when it is full: (x, y, radius, when it sets out 0..1)."""
    H = L['horizon']
    if front:                                              # round the foot of the street and the lowest house
        gy = min(59, ground(L, 18))
        return [(-2, gy - 4, 6.5, 0.1), (5, gy - 1.5, 6, 0.2), (12, gy - 3, 5.2, 0.3), (18, gy + 0.5, 4.8, 0.4),
                (24, gy + 0.6, 4.0, 0.5), (29.5, gy - 0.6, 3.2, 0.6), (2, gy + 5, 7, 0.15), (13, gy + 5, 6, 0.3)]
    return [(-2, H + 5, 6.5, 0), (5, H + 7, 6, 0.1), (12, H + 5.5, 6, 0.15), (18, H + 7, 6, 0.25), (1, H + 12, 7, 0.1),
            (10, H + 13, 7, 0.2), (18, H + 13, 6, 0.3), (4, H + 19, 7, 0.2), (14, H + 19, 7, 0.3)]


def roll(n, L, front):
    """How thick the fog is at each pixel of each frame, 0..1, and its light. The puffs come in
    from the left and swell; as they leave they sink and shrink. A pixel only thickens on the
    way in and only thins on the way out."""
    P = puffs_of(L, front)

    def shape(p_of, sink):
        out, light = np.zeros((N, N)), np.zeros((N, N))
        for (cx, cy, r, w) in P:
            p = p_of(w)
            if p <= 0:
                continue
            x, y, q = cx - 16 * (1 - p) * (not sink), cy + 5 * (1 - p) * sink, r * (0.45 + 0.55 * p)
            d = np.hypot((XX - x) / (q * 1.25), (YY - y) / q)
            a = np.clip((1 - d) / 0.35, 0, 1) * min(1.0, p * 1.6)
            b = (y - YY) / q - 0.25 * (XX - x) / q
            near = a > out
            light = np.where(near, b, light)
            out = np.maximum(out, a)
        return out * out * (3 - 2 * out), light

    full, light = shape(lambda w: 1.0, False)
    frames = []
    cur = np.zeros((N, N))
    for k in range(n):
        if k <= IN[1]:
            t = (k - IN[0]) / (IN[1] - IN[0])
            a, _ = shape(lambda w: max(0.0, min(1.0, (t - w * 0.45) / 0.65)), False)
            cur = np.maximum(cur, np.minimum(np.minimum(a, full), cur + SLEW))
        elif k >= OUT[0]:
            t = (k - OUT[0]) / (OUT[1] - OUT[0])
            a, _ = shape(lambda w: 1 - max(0.0, min(1.0, (t - (0.6 - w) * 0.45) / 0.68)), True)
            cur = np.minimum(cur, np.maximum(a, cur - SLEW)) if t < 1 else np.zeros((N, N))
        frames.append(cur)
    return frames, light


def lay_fog(f, alpha, light, strength, keep):
    for y in range(N):
        for x in range(N):
            a = round(float(alpha[y, x]) * strength * 16) / 16
            if a > 0 and keep(x, y):
                b = light[y, x]
                c = '#FFFFFF' if b > 0.35 else '#F0F4FA' if b > -0.05 else '#DCE5F1' if b > -0.5 else '#C8D5E8'
                f[(x, y)] = mix(f[(x, y)], c, a)


# ---- the kite

KITE = ["..r..",
        ".rro.",
        "rrroo",
        ".rro.",
        "..r.."]


def kite(f, L, k, n):
    x0, y0 = L['kite']
    dx, dy = round(math.sin(2 * math.pi * k / n)), round(0.8 * math.sin(2 * math.pi * k / n + 1.2))
    lag = round(math.sin(2 * math.pi * (k - 5) / n))        # the tail follows a second later
    for j, a in enumerate((2, 3, 3, 2, 1, 1)):
        put(f, x0 + a + (dx if j < 2 else lag), y0 + 5 + j + dy, '#FFF6C8' if j % 2 else '#FFD84C')
    pk.sprite(f, x0 + dx, y0 + dy, KITE, {'r': '#F0443C', 'o': '#FFB42C'})


def paint(v):
    L = ART if v.art else FACE
    n = v.n
    back, blight = roll(n, L, False)
    fore, flight = roll(n, L, True)
    base = beyond(v, L)
    frames = []
    for k in range(n):
        f = dict(base)
        kite(f, L, k, n)
        lay_fog(f, back[k], blight, 0.94, lambda x, y: y >= L['horizon'] - 2)
        street(f, L)
        warm = round(hold(k, n, (11, 23), (31, 43)) * 12) / 12
        for i in reversed(range(len(L['houses']))):
            house(f, L, i, warm)
        for i in range(len(L['houses'])):
            stoop(f, L, i)
        shrubs(f, L)
        car(f, L)
        if L['walker']:
            walker(f, L)
        tree(f, L)
        lay_fog(f, fore[k], flight, 0.9, lambda x, y: y >= 32)
        frames.append(f)
    pk.press(v, frames, 'fog')


if __name__ == '__main__':
    _, problems, code = pk.build(SLUG, paint, META, skies={'afternoon': SKY})
    pk.review(SLUG, keys=(0, 14, 26, 36))
    pk.finish(problems, code)
