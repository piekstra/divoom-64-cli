"""walled-city: Walled City, the ninth and last design of Summer Postcards (2027-06-27).

The picture. Early evening on the Adriatic, seen from above and to one side: a thick pale
stone wall bends in one long curve out of a deep blue sea, with a square bastion at the
left, a round tower at its corner and a taller one at its back. Inside, big terracotta roofs
in four tones are packed close, each with a side in the sun and a side in the shade, round a
plain bell tower and a low dome with round finials. At the right the wall turns away into the
shade, and a small harbour lies behind it, with a boathouse of wide arches and a low mole. A
wooded island stands offshore. It is our own town in the Dalmatian style, drawn from no view.

The loop, 48 frames at 200 ms (9.6 s). Swifts sweep once over the roofs. A little boat sails
along under the wall, rounds the corner tower and slips under an arch of the boathouse. Someone in a straw hat, walking the wall from the bastion to the tower, stops
to wave at it. Then a band of evening light slides over the roofs, the windows warm one by
one, and all of them ease off before the loop joins.

The face. The town lies from row 28 down under an even evening sky; the island and the far
tower reach a row or two higher at the sides. The art version looks from
higher up: more town, the dome, and the whole island.

Flicker. The swifts take their tone from what they cross (a shade of the roof, a shade of the
sea), each on its own line. The light crosses a pixel once a loop, each glint shines once, and
each wave of the arm is held for three frames.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import postcards_kit as pk  # noqa: E402
from postcards_kit import N, hold, mix, noise, shade, smoothstep, stops_colour  # noqa: E402

SLUG = 'walled-city'
META = {"title": "Walled City", "category": "nature",
        "description": "Terracotta roofs crowd inside old stone walls above a deep blue sea, and someone on the "
                       "wall waves to a boat coming home. #croatia #summer #pixelart"}

pk.register_ramps({
    'sp_wc_wall':    pk.make_ramp(['#54486E', '#947C98', '#D8B08C', '#FAD698', '#FFF2CC']),
    'sp_wc_house':  pk.make_ramp(['#5C4E78', '#A294AE', '#DCCCC4', '#F6EAD4', '#FFFBEC']),
    'sp_wc_orange':  pk.make_ramp(['#5A2038', '#A23C34', '#E0622F', '#FF9248', '#FFCB86']),
    'sp_wc_red':     pk.make_ramp(['#501A38', '#8E2E36', '#CC4A34', '#F27648', '#FFB47C']),
    'sp_wc_apricot': pk.make_ramp(['#6A2C3C', '#B2523C', '#EC8240', '#FFB060', '#FFDC9C']),
    'sp_wc_pine':    pk.make_ramp(['#10303C', '#1A4C48', '#2F7448', '#6A9C48', '#B8C468']),
})
TONES = {'o': 'sp_wc_orange', 'r': 'sp_wc_red', 'a': 'sp_wc_apricot', 't': 'sp_terracotta'}
SKY = [(0, '#8FBCE6'), (12, '#B4D0E8'), (21, '#E2DCD0'), (29, '#FFD9A0')]
SKY_HIGH = [(0, '#B4CCE4'), (5, '#E6DAC8'), (10, '#FFD9A0')]     # the strip of it in the art version
ALLEY = '#5E3C5C'                      # the shade between the houses
GLASS, WARM = '#473A62', '#FFD664'
DARK = '#2A2448'
SUNLIGHT = '#FFE9A0'

# Houses, back to front: kind, x, eave row, width, roof depth, tone, window columns.
# 'g' shows its gable (a chevron of roof, left side lit); 'h' is hipped, its ridge along the panel.
FACE = dict(
    sky=SKY, horizon=29,
    island=(45, 70, 29, 4),
    far=[(0, 33), (20, 31), (37, 33)],
    near=(22, 50, 6.5, 20), height=7, right=((45, 46), (37, 33)),
    back_tower=(0, 7, 28, 38), bell=(21, 29, 39), dome=None,
    houses=[('h', 9, 37, 12, 5, 'o', (3, 7)), ('g', 27, 38, 9, 3, 'r', (4,)),
            ('g', -4, 41, 9, 4, 'a', (4,)), ('h', 4, 42, 11, 5, 'r', (3, 7)), ('g', 14, 43, 9, 4, 'a', (4,)),
            ('h', 22, 43, 11, 5, 'o', (3, 7)), ('g', 32, 43, 9, 4, 't', (4,)),
            ('h', -5, 47, 11, 5, 'o', (7,)), ('g', 5, 47, 9, 4, 't', (4,)), ('h', 13, 49, 12, 5, 'r', (3, 8)),
            ('g', 24, 49, 9, 4, 'o', (4,)), ('h', 32, 48, 9, 5, 'a', (4,))],
    trees=[],
    bastion=(2, 7, 3), tower=(40, 49, 42, 55),
    boathouse=(44, 63, 35, 42, (46, 53)), mole=(58, 64, 49),
    laundry=(23, 31, 40), walk=(10, 27, 40),
    boat=[(-10, 61), (40, 61), (50, 60), (54, 55), (55, 49), (55, 38)],
    swifts=[(72, 50), (48, 43), (24, 37), (4, 38), (-14, 44)])
ART = dict(
    sky=SKY_HIGH, horizon=10,
    island=(36, 64, 11, 8),
    far=[(0, 18), (18, 16), (34, 19)],
    near=(22, 48, 6.5, 20), height=8, right=((46, 44), (35, 19)),
    back_tower=(-1, 8, 9, 24), bell=(25, 8, 24), dome=(15, 19),
    houses=[('g', -3, 26, 9, 4, 'a', (4,)), ('h', 7, 26, 13, 5, 'o', (3, 8)), ('g', 20, 28, 11, 4, 'r', (5,)),
            ('g', 30, 26, 7, 4, 't', (3,)),
            ('h', -5, 33, 14, 6, 'r', (7, 11)), ('g', 9, 35, 11, 5, 'a', (5,)), ('h', 19, 35, 13, 6, 'o', (3, 8)),
            ('g', 31, 34, 9, 4, 'a', (4,)),
            ('g', -3, 42, 11, 5, 'o', (5,)), ('h', 8, 42, 13, 6, 'r', (3, 8)), ('g', 20, 43, 11, 5, 't', (5,)),
            ('h', 31, 42, 12, 6, 'r', (3, 8)),
            ('h', -4, 47, 11, 4, 'a', ()), ('g', 10, 48, 9, 4, 'o', (4,)), ('h', 18, 48, 11, 4, 'a', ())],
    trees=[(31, 46), (35, 45)],
    bastion=(2, 7, 3), tower=(41, 51, 39, 54),
    boathouse=(41, 63, 24, 33, (43, 50, 57)), mole=(58, 64, 44),
    laundry=(6, 17, 30), walk=(10, 27, 41),
    boat=[(-10, 61), (40, 61), (49, 60), (54, 56), (55, 51), (54, 44), (52, 29)],
    swifts=[(72, 40), (50, 33), (30, 26), (16, 12), (18, 0), (24, -14)])


def put(f, x, y, c):
    if 0 <= x < N and 0 <= y < N:
        f[(x, y)] = c


def along(pts, x):
    """The height at column x of a smooth line through pts."""
    if x <= pts[0][0]:
        return pts[0][1]
    for (a, p), (b, q) in zip(pts, pts[1:]):
        if x <= b:
            return p + (q - p) * smoothstep((x - a) / (b - a))
    return pts[-1][1]


def near_at(L, x):
    """The near wall's top at column x: the long curve."""
    cx, low, rise, half = L['near']
    return round(low - rise * ((x - cx) / half) ** 2)


# ---- sky, sea, island

def water_at(L, x, y):
    """The sea, in flat bands: pale with light at the horizon, deep blue under the walls."""
    H = L['horizon']
    t = (y - H + 0.9 * math.sin(x / 6.0 + y * 0.8)) / (N - H)
    t = round(max(0, min(1, t)) * 9) / 9
    return stops_colour([(0, '#4E98D4'), (22, '#2E78C2'), (55, '#1C58A8'), (100, '#153F8C')], t * 100)


def island(f, L):
    """A low wooded island: two round hills of pines on a thin line of pale rock."""
    x0, x1, foot, high = L['island']
    for x in range(x0, min(N, x1)):
        u = (x - x0) / (x1 - x0)
        h = high * (max(0, math.sin(math.pi * min(1, u / 0.62))) ** 0.7 * 0.72 if u < 0.40 else
                    max(0.0, math.sin(math.pi * (u - 0.12) / 0.88)) ** 0.6)
        h = max(1, round(h))
        for j in range(h):
            q = pk.vnoise(x, j * 1.4, 2.3, 4)
            s = 7.4 if j == h - 1 else 6.0 if q > 0.6 else 4.6 if q > 0.36 else 3.2
            put(f, x, foot - j, mix(shade('sp_wc_pine', s), '#6C98B8', 0.22))
        put(f, x, foot + 1, shade('sp_wc_wall', 6.4 if x % 5 else 4.6))


# ---- the town

def gable(f, wins, x0, y, w, d, tone, cols, drop=5):
    """A house end-on: a chevron of roof running back, its left side in the sun."""
    ramp, m = TONES[tone], w // 2
    for i in range(w):
        x, yf = x0 + i, y - m + abs(i - m)
        for j in range(yf + 1, y + drop):
            s = 8.4 if i == 0 else 7.0 if i < w - 1 else 4.2
            put(f, x, j, shade('sp_wc_house', s - (2.6 if j == yf + 1 else 0)))
        for j in range(d + 1):
            s = (9.6 if i == m else 8.0 if i < m else 3.9) if j else (9.2 if i <= m else 2.6)
            put(f, x, yf - j, shade(ramp, s))
    for c in cols:
        wins += [(x0 + c, y - m + 4), (x0 + c, y - m + 5)]


def hipped(f, wins, x0, y, w, d, tone, cols, drop=5):
    """A house side-on: the front slope, a sunlit hip at the left and a shaded one at the right."""
    ramp = TONES[tone]
    ridge = d - 2                                         # rows above the eave
    for i in range(w):
        for j in range(y + 1, y + drop):
            put(f, x0 + i, j, shade('sp_wc_house', (6.8 if i < w - 1 else 4.0) - (2.4 if j == y + 1 else 0)))
    for j in range(d):
        inset = j if j <= ridge else ridge - (j - ridge)
        for i in range(w):
            mid = inset <= i <= w - 1 - inset
            s = 8.9 if i < inset else 3.2 if i > w - 1 - inset else 6.2
            if mid and j == ridge:
                s = 8.8
            elif mid and j > ridge:
                s = 4.6
            elif j == 0 and 0 < i < w - 1:
                s = 6.4 if i % 2 else 5.2               # the tiles' ends along the eave
            put(f, x0 + i, y - j, shade(ramp, s))
    for c in cols:
        wins += [(x0 + c, y + 2), (x0 + c, y + 3)]


def cast(f, x0, y0, y1, w=1):
    """The cool shadow a house throws on what stands at its right."""
    for x in range(x0, x0 + w):
        for y in range(y0, y1 + 1):
            if (x, y) in f:
                f[(x, y)] = mix(f[(x, y)], '#4A2C60', 0.42)


def bell_tower(f, x0, top, base):
    """Square and plain, an arched opening, a tiled cap with a round finial."""
    put(f, x0 + 2, top - 1, '#E8A83C')
    for j, (a, b) in enumerate(((1, 3), (0, 4))):
        for i in range(a, b + 1):
            put(f, x0 + i, top + j, shade('sp_wc_orange', 8.6 if i < 2 else 6.4 if i < 3 else 3.6))
    for y in range(top + 2, base):
        for i in range(5):
            put(f, x0 + i, y, shade('sp_wc_wall', (9.4, 8.4, 8.0, 4.0, 3.6)[i]))
    for y in range(top + 4, top + 7):
        put(f, x0 + 1, y, DARK)
        put(f, x0 + 2, y, DARK)
    for i in range(5):
        put(f, x0 + i, top + 8, shade('sp_wc_wall', 6.0 if i < 3 else 2.8))


def dome(f, cx, base):
    """A low dome of grey lead on a pale drum, with a round finial."""
    for j, half in enumerate((6, 6, 5, 5, 3)):
        for i in range(-half, half + 1):
            u = (i + 2) / 8.0
            c = '#E6EEE6' if -0.35 < u < -0.05 and j > 1 else '#B4CCD2' if u < 0.12 else '#88A6BC' if u < 0.55 else '#5E7498'
            put(f, cx + i, base - 3 - j, c)
    for j in range(3):
        for i in range(-6, 7):
            put(f, cx + i, base - j, shade('sp_wc_wall', (9.0 if i < -3 else 7.4 if i < 2 else 4.4) - (1.8 if j == 2 else 0)))
    for i in (-4, -1, 2, 5):
        put(f, cx + i, base - 1, GLASS)
    put(f, cx, base - 8, '#E8A83C')


def drum(f, x0, x1, top, base):
    """A round tower: a lit left, a shaded right, a crown a pixel wider, its floor seen from above."""
    w = x1 - x0
    for i in range(-1, w + 2):
        u = (i - w / 2) / (w / 2 + 1)
        sag = round(1.7 * math.sqrt(max(0, 1 - u * u)))    # the crown's near rim bows toward us
        s = 8.8 - 5.0 * smoothstep((u + 0.45) / 1.45)
        if 0 <= i <= w:
            foot = base - 2 + round(2 * math.sqrt(max(0, 1 - (u * 1.02) ** 2)))
            for y in range(top + 3, foot + 1):
                put(f, x0 + i, y, shade('sp_wc_wall', s))
            put(f, x0 + i, foot - 3, shade('sp_wc_wall', s + 0.8))
            put(f, x0 + i, top + 5 + sag, shade('sp_wc_wall', s - 2.3))   # under the crown
        for y in range(top + 1 - sag, top + 2 + sag):
            put(f, x0 + i, y, shade('sp_wc_wall', 3.6 if u < -0.1 else 4.8))      # the floor, shaded by its rim
        put(f, x0 + i, top + 1 - sag, shade('sp_wc_wall', 8.4))
        for j in range(4):
            put(f, x0 + i, top + 1 + sag + j, shade('sp_wc_wall', s + (1.2 if j == 0 else 0.3)))


def far_wall(f, L):
    for x in range(0, L['right'][1][0] + 1):
        y = round(along(L['far'], x))
        put(f, x, y - 1, shade('sp_wc_wall', 8.8))
        put(f, x, y, shade('sp_wc_wall', 6.0))
        for j in range(1, 4):
            put(f, x, y + j, shade('sp_wc_wall', 4.0))


def side_wall(f, L):
    """The wall that turns away to the harbour: its face in cool shade, its walk still in the light."""
    (xa, ya), (xb, yb) = L['right']
    for y in range(yb, ya + 1):
        t = (ya - y) / (ya - yb)
        x = round(xa + (xb - xa) * t)
        for dy in range(L['height'] + 2 - round(3 * t)):
            put(f, x + 1, y + dy, shade('sp_wc_wall', 3.4 - 0.5 * (dy > 4)))
        for dx, s in ((-2, 5.2), (-1, 7.6), (0, 8.8)):
            put(f, x + dx, y, shade('sp_wc_wall', s))


def near_wall(f, L):
    """The long curve: a walk along the top, a parapet, the sunlit face, its sloping foot."""
    H = L['height']
    for x in range(0, L['tower'][0] + 2):
        y = near_at(L, x)
        bend = 7.9 - 2.3 * smoothstep((x - 12) / 30)       # it turns slowly out of the sun
        put(f, x, y - 3, shade('sp_wc_wall', 2.6))
        put(f, x, y - 2, shade('sp_wc_wall', 6.4))
        put(f, x, y - 1, shade('sp_wc_wall', 5.2))
        put(f, x, y, shade('sp_wc_wall', 9.8 - 0.25 * (7.9 - bend)))
        for j in range(1, H + 1):
            s = bend
            if j == H - 2:
                s += 1.0                                   # the string course, where the foot starts to slope
            elif j > H - 2:
                s -= 0.9
            elif (x // 4 + 2 * j) % 5 == 0:
                s -= 0.7                                   # a few darker blocks
            put(f, x, y + j, shade('sp_wc_wall', s))


def bastion(f, L):
    """The square bastion in the middle of the curve."""
    x0, w, out = L['bastion']
    top = near_at(L, x0 + w // 2) - 4
    foot = top + L['height'] + out + 3
    for i in range(w + 2):
        for y in range(top, foot + 1):
            side = i >= w
            j = y - top
            s = (8.8 if j == 0 else 4.4 if j < 3 else 9.8 if j == 3 else 8.6 if j < 6 else 6.4 if j == 6 else 8.4) if not side else \
                (7.2 if j == 0 else 3.4)
            if side and y > foot - (i - w + 1):
                continue
            if i == 0 and j > 0:
                s = 9.6
            put(f, x0 + i, y, shade('sp_wc_wall', s))


def boathouse(f, L):
    """Wide arches on the harbour, under one long roof."""
    x0, x1, top, foot, arches = L['boathouse']
    for x in range(x0, x1 + 1):
        for y in range(top, foot + 1):
            put(f, x, y, shade('sp_wc_wall', 7.6))
        for j in range(4):
            if x0 + max(0, j - 1) <= x:
                put(f, x, top - j, shade('sp_wc_red', 5.4 if j == 0 and x % 2 else 8.8 if j == 3 else 6.4))
        put(f, x, top + 1, shade('sp_wc_wall', 5.0))
    for a in arches:
        for x in range(a, a + 5):
            for y in range(top + 3, foot + 1):
                if y == top + 3 and x in (a, a + 4):
                    continue
                deep = (y - top - 3) / (foot - top - 3)
                c = mix('#3A3058', '#28508C', deep)
                put(f, x, y, mix(c, shade('sp_wc_wall', 3.4), 0.7) if x == a + 4 else c)
    for x in range(x0, x1 + 1):
        if f.get((x, foot)) and not any(a <= x < a + 5 for a in arches):
            put(f, x, foot, shade('sp_wc_wall', 5.2))


def mole(f, L):
    """A low breakwater with a little round beacon at its end."""
    x0, x1, y = L['mole']
    for x in range(x0 - 1, min(N, x1)):
        for j, s in ((0, 9.0), (1, 7.6), (2, 4.6), (3, 3.2)):
            if x >= x0 or j in (1, 2):
                put(f, x, y + j, shade('sp_wc_wall', s - (1.2 if j > 1 and x % 3 == 0 else 0)))
    for j in range(1, 5):
        for i, s in enumerate((9.4, 8.0, 4.0)):
            put(f, x0 + 1 + i, y - j + 1, shade('sp_wc_wall', s))
    for i, s in enumerate((8.6, 6.6, 3.6)):
        put(f, x0 + 1 + i, y - 4, shade('sp_wc_orange', s))
    put(f, x0 + 2, y - 5, shade('sp_wc_orange', 8.0))


def tree(f, cx, base):
    for j, half in enumerate((1, 2, 2, 1)):
        for i in range(-half, half + 1):
            put(f, cx + i, base - j, shade('sp_wc_pine', 7.2 if i < 0 and j > 1 else 5.2 if i < 1 else 3.0))


def town(L):
    f, H, wins = {}, L['horizon'], []
    for y in range(N):
        for x in range(N):
            f[(x, y)] = stops_colour(L['sky'], y) if y < H else water_at(L, x, y)
    island(f, L)
    sea = dict(f)
    boathouse(f, L)
    (xa, ya), (xb, yb) = L['right']
    for x in range(0, xa + 1):
        for y in range(round(along(L['far'], min(x, xb))), near_at(L, x) + 1):
            if y >= yb and x > xb + (xa - xb) * (y - yb) / (ya - yb):
                continue
            put(f, x, y, ALLEY)
    far_wall(f, L)
    drum(f, *L['back_tower'])
    items = [(h[2], h) for h in L['houses']] + [(L['bell'][2], ('bell',) + L['bell'])]
    if L['dome']:
        items.append((L['dome'][1], ('dome',) + L['dome']))
    for _, h in sorted(items, key=lambda q: q[0]):
        if h[0] == 'bell':
            bell_tower(f, *h[1:])
        elif h[0] == 'dome':
            dome(f, *h[1:])
        else:
            new = []
            before = dict(f)
            (gable if h[0] == 'g' else hipped)(f, new, *h[1:])
            cast(f, h[1] + h[3], h[2] - h[4] + 1, h[2] + 4, 2)
            changed = {q for q in f if f[q] != before[q]}
            wins[:] = [q for q in wins if q not in changed] + new
    for t in L['trees']:
        tree(f, *t)
    before = dict(f)
    side_wall(f, L)
    near_wall(f, L)
    behind = dict(f)
    bastion(f, L)
    drum(f, *L['tower'])
    front = {q for q in f if f[q] != behind[q]}            # what the walker passes behind
    mole(f, L)
    wins = [q for q in wins if q in f and f[q] == before[q]]
    water = {q for q in sea if q[1] > L['horizon'] + 1 and f[q] == sea[q]}
    built = {q for q in f if f[q] != sea[q]}
    return f, water, front, wins, built


def wet(f, water):
    """The walls lying in the water as broken gold, and a pale line where they meet it."""
    edge = {(x, y) for (x, y) in water if (x, y - 1) not in water and y > 33}
    out = dict(f)
    for (x, y) in water:
        for j in range(1, 5 if y > 33 else 1):
            if (x, y - j) not in water and (x, y - j) in f and y - j > 24:
                if j in (2, 4) or noise(x // 3, y, 8) > 0.6:
                    out[(x, y)] = mix(f[(x, y)], '#E8B890', 0.34 - 0.06 * j)
                break
    for q in edge:
        out[q] = mix(f[q], '#8CDCE0', 0.62 if noise(q[0] // 2, q[1], 2) > 0.35 else 0.4)
    return out, edge


# ---- what moves

def walker(f, L, k, front):
    """Someone in a straw hat: out from behind the bastion, a stop to wave, on into the tower."""
    a, b, c = L['walk']
    if not 3 <= k < 47:
        return
    x = a + min(k - 3, b - a) if k < 31 else b + (k - 30)
    if x > c + 2:
        return
    y = near_at(L, min(x + 1, c)) - 1                      # the feet
    stop = 20 <= k < 31
    skin, hat, shirt, trousers = '#E8A078', '#FFDC5C', '#2C6CC8', '#28407C'
    hand = '#FFE4C8'
    px = [(0, -5, hat), (1, -5, hat), (2, -5, hat), (1, -4, skin), (0, -4, '#5A3030' if k < 31 else skin),
          (0, -3, shirt), (1, -3, shirt), (0, -2, shirt), (1, -2, shirt), (0, -1, trousers), (1, -1, trousers)]
    px += [(0, 0, trousers), (1, 0, trousers)] if stop or k % 2 else [(0, 0, trousers), (1, 0, trousers), (2, 0, trousers)]
    if 21 <= k < 30:
        px += [(2, -3, shirt), (3, -4, shirt), (3, -5, hand)] if ((k - 21) // 3) % 2 == 0 else [(2, -3, shirt), (3, -3, shirt), (4, -4, hand)]
    for (i, j, col) in px:
        if (x + i, y + j) not in front and x + i < L['tower'][0] - 1:   # in at the tower's door
            put(f, x + i, y + j, col)


def laundry(f, L, k):
    x0, x1, y = L['laundry']
    for x in range(x0, x1 + 1):
        put(f, x, y, mix(f[(x, y)], '#FFF4E0', 0.6))
    for i, c in enumerate(('#FFFFFF', '#3C7CD0', '#FFFFFF', '#F8D060')[:(x1 - x0) // 3 + 1]):
        blown = 10 + 3 * i <= k < 20 + 3 * i
        for j in (1, 2):
            for d in (0, 1):
                put(f, x0 + 1 + 3 * i + d - (blown and j == 2), y + j, mix(c, '#4A3C80', 0.0 if j == 1 else 0.16))


BOAT = {'side': [".....w..", "....ww..", "m..www..", "b.wwww..", "rrrrrrrr", ".dddddd."],
        'turn': ["....w.", "m..ww.", "b.www.", "rrrrrr", ".dddd."],
        'away': ["..w..", "..ww.", ".www.", "rrrrr", ".ddd."]}
PAINT = {'w': '#FFFFFF', 'm': '#F0B088', 'b': '#F8C040', 'r': '#FFF0D0', 'd': '#D8383C'}
SAIL = (6, 37)                                             # its first and last frames


def on_path(pts, t):
    """The place at share t of the length of a line through pts, and its direction."""
    seg = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    d = t * sum(seg)
    for a, b, s in zip(pts, pts[1:], seg):
        if d <= s:
            break
        d -= s
    d = min(d, s)
    return a[0] + (b[0] - a[0]) * d / s, a[1] + (b[1] - a[1]) * d / s, (b[0] - a[0]) / s


def sailing(f, L, k, water, free):
    a, b = SAIL
    if not a <= k <= b:
        return
    foot, arches = L['boathouse'][3], L['boathouse'][4]
    x, y, dx = on_path(L['boat'], (k - a) / (b - a))
    for age in range(1, 6):                                # the wake, fading behind it
        if k - age < a:
            break
        wx, wy, wd = on_path(L['boat'], (k - age - a) / (b - a))
        for i in (-1, 0, 1):
            q = (round(wx) + i, round(wy) + 1)
            if q in water and wd > 0.6:
                f[q] = mix(f[q], '#CFEFF4', 0.42 * (1 - age / 6))
    rows = BOAT['side' if dx > 0.95 else 'turn' if dx > 0.6 else 'away']
    x0, y0 = round(x) - len(rows[0]) // 2, round(y) - len(rows) + 1
    dim = smoothstep((foot + 1 - y) / 5)
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            q = (x0 + i, y0 + j)
            if ch == '.' or q not in f:
                continue
            if q[1] <= foot and q not in free:             # under the arch, nowhere else
                continue
            f[q] = mix(PAINT[ch], f[q], dim) if q[1] <= foot else PAINT[ch]


FLOCK = [(0, 0), (-4, 4), (-5, -4), (-10, 1), (-11, 5), (-12, -6)]


def swifts(f, L, k, built, wins):
    """Six swifts on one loose curve: a darker shade of whatever they cross."""
    pts = L['swifts']
    n = 15
    for i, (back, off) in enumerate(FLOCK):
        t = (k - 2 + back / 4.0) / n
        if not 0 <= t <= 1:
            continue
        u = t * (len(pts) - 1)                             # a smooth curve through the points
        j = min(len(pts) - 2, int(u))
        w = u - j
        p = [pts[max(0, j - 1)], pts[j], pts[j + 1], pts[min(len(pts) - 1, j + 2)]]
        x, y = (0.5 * (2 * p[1][m] + (p[2][m] - p[0][m]) * w + (2 * p[0][m] - 5 * p[1][m] + 4 * p[2][m] - p[3][m]) * w * w
                       + (3 * p[1][m] - p[0][m] - 3 * p[2][m] + p[3][m]) * w ** 3) for m in (0, 1))
        along_x, along_y = pts[j + 1][0] - pts[j][0], pts[j + 1][1] - pts[j][1]
        size = math.hypot(along_x, along_y)
        x, y = round(x + off * along_y / size), round(y - off * along_x / size)   # beside the line of flight
        while any(abs(x - a) <= 2 and -2 <= y - b <= 3 for a, b in wins):
            y -= 1                                          # over a window, wings would make a cross
        for (dx, dy) in ((-1, -1), (0, 0), (1, -1)):
            q = (x + dx, y + dy)
            if q in f:
                f[q] = mix(f[q], '#5A2440', 0.8) if q in built else mix(f[q], '#1C1440', 0.85)


def paint(v):
    L = ART if v.art else FACE
    n = v.n
    base, water, front, wins, built = town(L)
    still, edge = wet(base, water)
    foam = pk.veil_alpha(n, sorted(edge), lambda x, y: 0.5, lambda x, y: 0.3 * math.sin(x / 5.0) + y / 50.0, 0.8)
    shine = pk.glints(n, [(y, 0, 63) for y in range(L['horizon'] + 2, N, 2)], seed=9, density=0.3, length=(2, 4),
                      period=26.0, width=0.6, keep=lambda x, y: (x, y) in water and (x, y) not in edge
                      and not (x > 44 and min(math.dist((x, y + 2), on_path(L['boat'], t / 60)[:2]) for t in range(61)) < 5))
    free = set()
    x0, x1, top, foot, arches = L['boathouse']
    for a in arches:
        free |= {(x, y) for x in range(a, a + 5) for y in range(top + 4, foot + 1)}
    built -= free                                           # the arches keep their shade
    houses = sorted({q for q in wins if (q[0], q[1] - 1) not in wins}, key=lambda q: noise(q[0], q[1], 7))
    blank = {(x, y): None for x in range(N) for y in range(N)}
    track = set()                                           # the light is softer where the walker's hat has just passed
    for k in range(31, n):
        f = dict(blank)
        walker(f, L, k, front)
        track |= {q for q in f if f[q]}
    frames = []
    for k in range(n):
        f = dict(still)
        f = pk.lay_veil(f, shine[k], '#F0D4AC')
        f = pk.lay_veil(f, foam[k], '#E4FBF4')
        for q in built:                                     # the evening light, sliding from left to right
            c = 31 + 0.16 * (q[0] + 0.3 * q[1])
            w = max(0.0, 1 - abs(k - c) / 5.5) * (0.75 if q in track else 1)
            if w:
                lum = sum(int(f[q][m:m + 2], 16) for m in (1, 3, 5)) / 765
                f[q] = mix(f[q], '#FFDE88', 0.9 * lum ** 1.6 * smoothstep(w))   # shade stays shade
        for i, (x, y) in enumerate(houses):
            lit = hold(k, n, (28 + 8 * i / len(houses), 33 + 8 * i / len(houses)), (41 + 2 * i / len(houses), 46 + i / len(houses)))
            for q in ((x, y), (x, y + 1)):
                if q in wins:
                    f[q] = mix(GLASS, WARM, lit)
        laundry(f, L, k)
        walker(f, L, k, front)
        sailing(f, L, k, water, free)
        swifts(f, L, k, built, wins)
        frames.append(f)
    pk.press(v, frames, 'town')


if __name__ == '__main__':
    _, problems, code = pk.build(SLUG, paint, META, skies={'evening': SKY})
    pk.review(SLUG, keys=(0, 14, 24, 34))
    pk.finish(problems, code)
