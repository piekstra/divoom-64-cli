"""five-villages: Five Villages, the third design of Summer Postcards (2027-05-30).

The picture. Late on a summer afternoon a fishing village climbs a dark sea cliff at the right:
tall, narrow houses in coral, ochre, rose, cream and soft green, stacked like blocks, with
green shutters, low tiled roofs, arches at the foot and one round-topped bell tower. Terraced
vines climb the hill behind. The sun comes from the left, over the water, so the fronts are
warm and every side wall, and the wall beside it, lies in cool blue shade. Below, small
wooden boats lie off a stone quay and its slipway in a turquoise cove; the open sea beyond
is deep blue, with a hazy headland. It is our own village in the Ligurian style, drawn from no
real view.

The loop, 48 frames at 200 ms (9.6 s). From frame 10 a small green boat comes in round the
rocks at the lower left, crosses the cove two whole pixels a frame, and is gone at the right by
frame 43. As it nears, the shutters of the house on the rocks open, someone leans out and
waves, the boatman waves back, and the shutters close again. The moored boats dip a pixel in
turn, the foam swells and thins, and the washing stirs. In the art version two gulls glide
round over the sea.

The face. The tower and one tall house rise in the column at the right of the clock, and all
else stays below row 27. The art version has the whole village, with the hill behind it.

Flicker. Each band of foam and each glint of light rises and fades once a loop. The
crossing boat passes each pixel once, no moored boat dips while it passes, and every pose is
held for at least three frames.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import postcards_kit as pk  # noqa: E402
from postcards_kit import N, mix, noise, shade, stops_colour, vnoise  # noqa: E402

SLUG = 'five-villages'
META = {"title": "Five Villages", "category": "nature",
        "description": "Pastel houses climb a sea cliff above a turquoise cove, and someone at a window "
                       "waves to a passing boat. #italy #summer #pixelart"}

pk.register_ramps({
    'sp_fv_coral': pk.make_ramp(['#5A2858', '#A04858', '#EC7050', '#FF9468', '#FFC49C']),
    'sp_fv_ochre': pk.make_ramp(['#5C3C50', '#A8703C', '#ECA83C', '#FFCC60', '#FFE8A4']),
    'sp_fv_rose':  pk.make_ramp(['#5C3468', '#A8607C', '#EC94A0', '#FFB8B4', '#FFDCD0']),
    'sp_fv_cream': pk.make_ramp(['#5C5880', '#A09498', '#ECD8B0', '#FFF0CC', '#FFFAE8']),
    'sp_fv_green': pk.make_ramp(['#34506C', '#5C8C80', '#9CC894', '#C0E0A8', '#E4F4CC']),
    'sp_fv_rock':  pk.make_ramp(['#28243C', '#443C50', '#6C5C60', '#94806F', '#C8B090']),
    'sp_fv_vine':  pk.make_ramp(['#1C4444', '#2C6448', '#4C9048', '#84B850', '#C4D870']),
})
SKY = [(0, '#58A8EA'), (12, '#78BCF0'), (24, '#A4D6F4'), (34, '#D8ECEC'), (42, '#FBEBCB')]
COOL = '#2C3C80'
GREEN, GREEN_LT, GREEN_DK = '#2A8058', '#3F9C68', '#1C5C50'
GLASS, DARK = '#2C3258', '#241E40'
ROPE = '#F4E8D8'

# A house: x, front width, roof row, base row, ramp, window columns (from x), first window row,
# window rows, foot ('arch' columns or None). Back to front; a side wall of two columns is at its right.
FACE = dict(
    horizon=37, quay=50,
    tower=(56, 4, 22),
    houses=[
        (54, 8, 14, 34, 'sp_fv_rose', (1, 5), 18, 3, None),
        (34, 7, 29, 42, 'sp_fv_ochre', (), 0, 0, None),
        (44, 8, 27, 42, 'sp_fv_coral', (1, 5), 30, 1, None),
        (54, 9, 30, 46, 'sp_fv_cream', (1, 5), 34, 1, None),
        (21, 9, 33, 47, 'sp_fv_coral', None, 0, 0, None),
        (32, 8, 37, 50, 'sp_fv_green', (1, 5), 40, 1, (1, 5)),
        (42, 8, 35, 50, 'sp_fv_rose', (1, 5), 39, 1, (2,)),
        (52, 9, 39, 50, 'sp_fv_ochre', (1, 5), 42, 1, (1, 5))],
    wave=(21, 36), hill=[(15, 48), (22, 35), (29, 30), (40, 28), (63, 27)],
    cliff=[(12, 54), (14, 48), (17, 42), (21, 36), (28, 31), (34, 30)],
    line=(30, 45, 31), clouds=[], gulls=None, boats=[(3, 47, 'red', ((4, 16), (28, 40))), (47, 55, 'blue', ((7, 19), (31, 43))), (15, 56, 'lemon', ((30, 46),))])
ART = dict(
    horizon=32, quay=50,
    tower=(46, 1, 20),
    houses=[
        (53, 9, 8, 26, 'sp_fv_rose', (1, 5), 12, 2, None),
        (37, 7, 14, 28, 'sp_fv_ochre', (0, 4), 17, 2, None),
        (28, 7, 22, 36, 'sp_fv_green', (0, 4), 25, 2, None),
        (46, 7, 18, 36, 'sp_fv_coral', (0, 4), 21, 2, None),
        (37, 7, 25, 40, 'sp_fv_cream', (0, 4), 28, 2, None),
        (55, 9, 21, 40, 'sp_fv_cream', (1, 5), 25, 2, None),
        (20, 9, 32, 47, 'sp_fv_coral', None, 0, 0, None),
        (31, 8, 37, 50, 'sp_fv_ochre', (1, 5), 40, 1, (1, 5)),
        (41, 9, 35, 50, 'sp_fv_rose', (1, 5), 38, 1, (2,)),
        (52, 9, 33, 50, 'sp_fv_green', (1, 5), 36, 1, (1, 5))],
    wave=(20, 35), hill=[(14, 48), (20, 33), (28, 21), (36, 12), (45, 7), (54, 4), (63, 2)],
    cliff=[(12, 54), (14, 48), (17, 40), (20, 33), (25, 26), (30, 20), (37, 14)],
    line=(43, 56, 28), clouds=[(3, 8, 15), (22, 4, 9)], gulls=[(8, 20, 4, 2, 0.0), (24, 15, 4, 2, 0.4)],
    boats=[(3, 46, 'red', ((4, 16), (28, 40))), (47, 55, 'blue', ((7, 19), (31, 43))), (15, 56, 'lemon', ((30, 46),))])


def put(f, x, y, c):
    if 0 <= x < N and 0 <= y < N:
        f[(x, y)] = c


def along(pts, x):
    """The height of a broken line through pts at column x."""
    if x <= pts[0][0]:
        return pts[0][1]
    for (a, p), (b, q) in zip(pts, pts[1:]):
        if x <= b:
            return p + (q - p) * (x - a) / (b - a)
    return pts[-1][1]


# ---- sky, sea, hill

def cloud(f, x0, y, w):
    for (dy, a, b, c) in ((0, 0.35, 0.62, '#FFFFFF'), (1, 0.12, 0.85, '#FFFBF0'), (2, 0.0, 1.0, '#DCE8F4')):
        for x in range(x0 + round(a * w), x0 + round(b * w)):
            put(f, x, y + dy, c)


def water_at(L, x, y):
    """Deep blue at the horizon, clear turquoise in the cove, in flat bands."""
    H = L['horizon']
    t = (y - H + 1.2 * math.sin(x / 5.0 + y * 0.7)) / (N - H)
    t = round(max(0, min(1, t)) * 9) / 9
    return stops_colour([(0, '#1E5CA8'), (30, '#1F7CBC'), (52, '#22A4C0'), (75, '#3CC4C4'), (100, '#64D8CC')], t * 100)


def beyond(v, L):
    f, H = {}, L['horizon']
    for y in range(N):
        for x in range(N):
            f[(x, y)] = stops_colour(SKY, y) if y < H else water_at(L, x, y)
    for c in L['clouds']:
        cloud(f, *c)
    for x in range(0, 24):                                  # the far headland, its terraces in haze
        h = 6.2 * (1 - x / 15) ** 0.7 if x < 15 else 0
        for y in range(round(H - h), H):
            f[(x, y)] = '#8CB8C4' if (y + x // 5) % 3 else '#78A4BC'
        if h >= 1:
            f[(x, H - 1)] = '#6890B4'
    for x in range(L['hill'][0][0], N):                     # the hill: rows of vines on stone terraces
        top = along(L['hill'], x)
        for y in range(max(0, round(top)), L['quay'] + 2):
            band = (y - 0.22 * (63 - x) + 0.5 * math.sin(x / 4)) % 4
            if band < 1:
                c = shade('sp_fv_rock', 7.2)
            elif band < 2:
                c = shade('sp_fv_vine', 8.0 if x % 3 else 6.6)
            else:
                c = shade('sp_fv_vine', 5.4 if x % 3 else 4.2)
            if y - top < 1:
                c = shade('sp_fv_vine', 8.6)
            f[(x, y)] = c
    cliff(f, L)
    return f


def cliff(f, L):
    """Dark layered rock under the houses, lit on its ledges, down into the water."""
    foot = L['quay'] + 6
    for x in range(L['cliff'][0][0], 42):
        top = along(L['cliff'], x)
        wet = foot - 2.6 - 0.35 * max(0, 17 - x) ** 1.3 + 0.8 * math.sin(x * 0.55)
        for y in range(round(top), N):
            if y > wet:
                break
            q = vnoise(x * 1.0 + y * 0.5, y * 1.7, 3.4, 6)
            s = 2.6 + 3.6 * q
            s = 1.8 if s < 3.6 else 3.6 if s < 4.6 else 5.6
            if y - top < 1.2:
                s = 7.6
            f[(x, y)] = shade('sp_fv_rock', s)
            if top + 1 <= y < top + 3 and noise(x // 2, 3, 4) > 0.55 and y < L['quay'] - 4:
                f[(x, y)] = shade('sp_fv_vine', 5.6)


# ---- the village

def cast(f, x0, y0, y1, w=2):
    """The cool shadow a house throws on what stands behind it at its right."""
    for i in range(w):
        for y in range(y0 + 1 + i * 2, y1 + 1):
            if 0 <= x0 + i < N and f[(x0 + i, y)] != stops_colour(SKY, y):
                f[(x0 + i, y)] = mix(f[(x0 + i, y)], COOL, 0.42)


def window(f, x, y, h=3):
    for j in range(h):
        put(f, x, y + j, GREEN_LT if j == 0 else GREEN)
        put(f, x + 1, y + j, GLASS)
        put(f, x + 2, y + j, GREEN if j == 0 else GREEN_DK)


def arch(f, x, base, w, h):
    for i in range(w):
        for j in range(h):
            c = '#5A3C58' if i == w - 1 else DARK
            if j == h - 1 and i in (0, w - 1):               # its round shoulders
                c = mix(c, f[(x + i, base - 1 - j)], 0.62) if x + i < N else c
            put(f, x + i, base - 1 - j, c)


def house(f, spec):
    x0, w, top, base, ramp, cols, wy, rows, foot = spec
    cast(f, x0 + w + 2, top, base)
    for y in range(top + 2, base):
        for x in range(x0, x0 + w + 2):
            side = x >= x0 + w
            s = 7.4 if y > top + 2 else 4.8
            if x == x0 and not side:
                s += 1.2
            c = shade(ramp, s)
            if side:
                c = mix(shade(ramp, 3.2), COOL, 0.28)
            put(f, x, y, c)
    for x in range(x0 - 1, x0 + w + 2):                      # a low tiled roof, its tiles lit from the left
        side = x >= x0 + w
        if x >= x0:
            put(f, x, top, shade('sp_terracotta', 4.2 if side else 8.0))
        put(f, x, top + 1, shade('sp_terracotta', 3.0 if side else 6.4 if x % 2 else 5.2))
    for r in range(rows):
        for c in cols:
            window(f, x0 + c, wy + 5 * r)
    if foot:
        wide = 4 if len(foot) == 1 else 3
        for c in foot:
            arch(f, x0 + c, base, wide, 5)


def tower(f, spec):
    """The bell tower: a round cap, an open arch under it, no cross."""
    x0, top, base = spec
    cast(f, x0 + 6, top + 4, base)
    for j, (a, b) in enumerate(((1, 4), (0, 5), (0, 5))):
        for i in range(a, b + 1):
            put(f, x0 + i, top + j, shade('sp_terracotta', 8.6 if i < 2 else 6.6 if i < 4 else 4.0))
    for y in range(top + 3, base):
        for i in range(-(y == top + 3), 6 + (y == top + 3)):
            c = shade('sp_fv_cream', 8.0 if i < 1 else 6.8) if i < 4 else mix(shade('sp_fv_cream', 3.4), COOL, 0.2)
            put(f, x0 + i, y, c)
    for y in range(top + 5, top + 9):
        for i in (1, 2, 3):
            put(f, x0 + i, y, shade('sp_fv_cream', 3.4) if y == top + 5 and i != 2 else
                '#E8B048' if y == top + 7 and i == 2 else DARK)
    for i in range(6):
        put(f, x0 + i, top + 10, shade('sp_fv_ochre', 5.4 if i < 4 else 3.0))


def quay(f, L):
    """The paved quay, its wall down to the water, and the slipway running down to the left."""
    q = L['quay']
    for x in range(30, N):
        for y in range(q, q + 5):
            j = y - q
            f[(x, y)] = (shade('sp_stone', 8.6) if j < 1 else shade('sp_stone', 7.0) if j < 2
                         else mix(shade('sp_stone', 3.8 if (x + 3 * (j % 2)) % 6 else 2.8), COOL, 0.12))
    for j in range(0, 7):
        a, b = 34 - round(j * 0.9), 43 - round(j * 0.5)
        for x in range(a, b + 1):
            f[(x, q + 1 + j)] = shade('sp_stone', (8.4 if j % 2 else 6.4) - (2.6 if x == b else 0) - (1.6 if j > 5 else 0))


# ---- the window that opens

def story_window(f, L, k):
    """Shutters on the house by the water: shut, ajar, open; then someone leans out and waves."""
    x, y = L['wave'][0] + 2, L['wave'][1]
    pose = 0 if k < 10 or k >= 43 else 1 if k < 13 or k >= 40 else 2
    for j in range(6):
        for i in range(5):                                   # the opening, or the closed leaves over it
            c = DARK if j else '#3A3058'
            if pose == 0:
                c = (GREEN_LT if i < 2 else GREEN_DK if i == 2 else GREEN)
                if j % 2:
                    c = mix(c, GREEN_DK, 0.35)
            elif pose == 1 and i in (0, 4):
                c = GREEN_LT if i == 0 else GREEN_DK
            put(f, x + i, y + j, c)
        if pose == 2:                                        # the leaves folded back on the wall
            put(f, x - 1, y + j, GREEN_LT)
            put(f, x + 5, y + j, GREEN)
            put(f, x - 2, y + j, GREEN)
    if 15 <= k < 38:
        hair, skin, blouse = '#8A4434', '#FFC8A0', '#6CC4F0'
        for j, row in enumerate(('hhh.', 'hss.', 'hss.', 'bbbb', 'bbbb'), 1):
            for i, ch in enumerate(row):
                if ch != '.':
                    put(f, x + i, y + j, {'h': hair, 's': skin, 'b': blouse}[ch])
        if 18 <= k < 35:
            up = ((k - 18) // 4) % 2 == 0
            for (i, j) in (((4, 4), (4, 3), (4, 2)) if up else ((4, 4), (5, 3), (5, 2))):
                put(f, x + i, y + j, skin)
    for i in range(-1, 6):
        put(f, x + i, y + 6, '#FFF4DC' if i < 5 else '#C8B8B8')


def lower_storey(f, L):
    """Under that window: a door and a pot of red flowers on the rock."""
    x, base = L['wave'][0], next(h[3] for h in L['houses'] if h[0] == L['wave'][0] and h[5] is None)
    for y in range(base - 4, base):
        for i in (5, 6, 7):
            put(f, x + i, y, '#2C5C9C' if i < 7 else '#24407C')
    for i in (1, 2, 3):
        put(f, x + i, base - 3, ('#FF7E8C', '#F03C58', '#FF7E8C')[i - 1])
        put(f, x + i, base - 2, GREEN)
        put(f, x + i, base - 1, shade('sp_terracotta', 3.6))


def washing(f, L, k):
    """A line from window to window, its cloths' hems stirring a pixel, one after another."""
    x0, x1, y = L['line']
    span = x1 - x0
    for x in range(x0, x1 + 1):
        q = (x, y + (0 < x - x0 < span))
        put(f, *q, mix(f[q], ROPE, 0.5))
    cloth = ['#FFFFFF', '#E8484C', '#FFFFFF', '#3C78C8', '#FFFFFF']
    for i in range((span - 1) // 3):
        a = x0 + 1 + 3 * i
        blown = 8 + 3 * i <= k < 18 + 3 * i or 30 + 3 * i <= k < 38 + 3 * i
        for j in range(1, 4 - (i % 2)):
            for d in (0, 1):
                last = j == 3 - (i % 2)
                put(f, a + d + (1 if blown and last else 0), y + 1 + j, mix(cloth[i % 5], COOL, 0.22 if last else 0.0))


# ---- boats

HULLS = {'red': ('#F04840', '#B02C40', '#FFF0D8'), 'blue': ('#2C68C8', '#1C4090', '#FFE070'),
         'lemon': ('#FFC83C', '#D08830', '#E4584C'), 'green': ('#2C9C6C', '#1C6C5C', '#FFF6E0')}
HULL = ["r.........r",
        "Rrrrrrrrrr.",
        ".hhhhhhhhd.",
        "..hhhhhdd.."]
INSIDE = ".ibbiibbi.."


def boat(f, x, y, kind):
    """A small wooden boat seen a little from above: rim, dark inside with its benches, hull."""
    h, d, r = HULLS[kind]
    for i in range(1, 10):
        put(f, x + i, y, '#6C4448' if i not in (3, 7) else '#D8A070')
    pk.sprite(f, x, y, HULL, {'r': r, 'R': r, 'h': h, 'd': d})


def moored(f, L, k):
    for (x, y, kind, low) in L['boats']:
        dip = int(any(a <= k < b for a, b in low))
        for i in range(1, 10):                                # the boat's colour lying in the water
            for j, a in ((4, 0.5), (5, 0.28)):
                if y + j < N and (j == 4 or 2 < i < 9):
                    put(f, x + i, y + j, mix(f[(x + i, y + j)], mix(HULLS[kind][1], '#164878', 0.4), a))
        boat(f, x, y + dip, kind)


START, FROM, STEP = 4, -14, 2


def crossing(f, L, k):
    """The boat that comes in round the rocks, its boatman standing at the stern."""
    x = FROM + STEP * (k - START)
    if not START <= k or x > N + 1:
        return
    y = 59
    h, d, r = HULLS['green']
    wave = 20 <= k < 30
    man = [(2, -5, '#FFD050'), (3, -5, '#FFD050'), (2, -4, '#F0B088'), (3, -4, '#F0B088'),
           (2, -3, '#E8404C'), (3, -3, '#E8404C'), (2, -2, '#E8404C'), (3, -2, '#E8404C'), (2, -1, '#2C4480'), (3, -1, '#2C4480')]
    man += [(4, -4, '#F0B088'), (5, -5, '#F0B088')] if wave else [(4, -2, '#F0B088')]
    for (i, j, c) in man:
        put(f, x + i, y + j, c)
    rows = ["r...........rr", "rrrrrrrrrrrrr.", ".hhhhhhhhhhh..", "..hhhhhhhhd..."]
    for i in range(1, 12):
        put(f, x + i, y, '#6C4448')
    pk.sprite(f, x, y, rows, {'r': r, 'h': h, 'd': d})
    for i in range(1, 12):
        put(f, x + i, y + 4, mix(f.get((x + i, y + 4), '#40C0C0'), '#145868', 0.5))


def wake(f, L, k):
    for (y, tail) in ((61, 3), (63, 8)):
        for x in range(N):
            if (x // 4) % 3 == 2:
                continue
            age = k - START - (x - FROM + tail) / STEP
            if 0 <= age < 9:
                a = 0.6 * min(1.0, (age + 1) / 3) * (1 - max(0, age - 2) / 7)
                put(f, x, y, mix(f[(x, y)], '#F0FFF8', a))


# ---- foam, glints, the near rocks, gulls

def near_rocks(f, L):
    for x in range(0, 9):
        top = 54 + 0.10 * x * x + 1.2 * noise(x // 2, 1, 5)
        for y in range(round(top), N):
            d = y - top
            s = 7.6 if d < 1 else 5.4 if (x + y // 2) % 5 < 2 and d < 5 else 3.4 if d < 5 else 2.2
            put(f, x, y, shade('sp_fv_rock', s))


def foam_cells(f, still_water):
    """Water within two pixels of rock, with how near it is."""
    out = {}
    for (x, y) in still_water:
        near = min((abs(dx) + abs(dy) for dx in (-2, -1, 0, 1, 2) for dy in (-2, -1, 0, 1)
                    if (x + dx, y + dy) in f and (x + dx, y + dy) not in still_water and 0 <= y + dy), default=9)
        if near <= 2:
            out[(x, y)] = near
    return out


def gull(f, cx, cy):
    cx, cy = round(cx), round(cy)
    for (dx, dy) in ((-3, -1), (-2, -1), (-1, 0), (0, 0), (1, 0), (2, -1), (3, -1)):
        put(f, cx + dx, cy + dy, '#FFFFFF')


def paint(v):
    L = ART if v.art else FACE
    n = v.n
    base = beyond(v, L)
    sea0 = {(x, y) for y in range(L['horizon'], N) for x in range(N)}
    tower(base, L['tower'])
    for h in L['houses']:
        house(base, h)
    lower_storey(base, L)
    quay(base, L)
    near_rocks(base, L)
    water = {q for q in sea0 if base[q] == water_at(L, *q)}
    # the warm walls lying in the still water of the cove
    for (x, y) in water:
        if x >= 26 and y >= L['quay'] + 5:
            c = ('#F0A080', '#F4C070', '#F0B0B0', '#C8DCA0')[(x // 9) % 4]
            base[(x, y)] = mix(base[(x, y)], c, 0.30 if y % 2 else 0.14)
    foam = foam_cells(base, water)
    rock = {q: d for q, d in foam.items() if q[1] >= L['quay'] - 1 and q[0] < 29}
    veil = pk.veil_alpha(n, sorted(q for q, d in rock.items() if d == 2), lambda x, y: 0.75,
                         lambda x, y: 0.25 * math.sin(x / 4.0) + y / 40.0, 0.8)
    rows = [(y, 0, 63) for y in range(L['horizon'] + 2, N - 1, 2)]
    shine = pk.glints(n, rows, seed=11, density=0.34, length=(2, 5), period=22.0, width=0.6,
                      keep=lambda x, y: (x, y) in water and (x, y) not in rock)
    frames = []
    for k in range(n):
        f = dict(base)
        f = pk.lay_veil(f, shine[k], lambda x, y: mix(water_at(L, x, y), '#E8FFF4', 0.55))
        for q, d in rock.items():
            if d == 1:
                f[q] = '#F4FFFA' if noise(q[0], q[1], 3) > 0.25 else '#BCECE4'
        f = pk.lay_veil(f, veil[k], '#E4FAF4')
        story_window(f, L, k)
        washing(f, L, k)
        for g in L['gulls'] or ():
            cx, cy, rx, ry, ph = g
            a = 2 * math.pi * (k / n + ph)
            gull(f, cx + rx * math.sin(a), cy + ry * math.cos(a))
        moored(f, L, k)
        wake(f, L, k)
        crossing(f, L, k)
        near_rocks(f, L)
        frames.append(f)
    pk.press(v, frames, 'cove')


if __name__ == '__main__':
    _, problems, code = pk.build(SLUG, paint, META, skies={'afternoon': SKY})
    pk.review(SLUG, keys=(0, 14, 24, 34))
    pk.finish(problems, code)
