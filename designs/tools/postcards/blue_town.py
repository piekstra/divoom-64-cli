"""blue-town: Blue Town, the fifth design of Summer Postcards (2027-06-06).

The picture. An alley in a blue-washed hill town, seen from inside. Worn stone steps climb
between plastered walls, deep cobalt at the foot and paler above. At the left a long wall lies
in cool violet-blue shade with two woven rugs hung on it, one striped and one with a tall diamond. At
the right a house front faces us: a heavy studded door in strong blue under a round arch, a
brass lantern, a small shuttered window high up, and late-morning sun with one slanting edge.
Terracotta pots of red and pink geraniums climb the right side of the steps and a cat sleeps on
one. Over the top: a warm tiled house, a green mountain and clear sky. It is our own alley in
the style of Chefchaouen, drawn from no real view.

The loop, 48 frames at 200 ms (9.6 s). From frame 8 the door opens in held poses; someone in a
plain cream robe and a straw hat steps out with a small watering can, waters the first pot,
whose flowers nod, and goes back in; the door is shut by frame 42. The edge of the sun creeps
three pixels along the wall and back, the rugs' hems stir and the lantern sways a pixel.

The face. The sky at the top of the alley is the clock's ground; the near walls rise in the
side columns and all else stays below row 26. In the art version the walls stand taller, the
house has two windows over its door, and the steps climb higher, to the mountain.

Flicker. Every pose is held for at least three frames, the edge of light crosses a pixel once
each way, and the leaves are still but for the watered pot's nod.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import postcards_kit as pk  # noqa: E402
from postcards_kit import N, mix, noise, shade, stops_colour, vnoise  # noqa: E402

SLUG = 'blue-town'
META = {"title": "Blue Town", "category": "nature",
        "description": "Steps climb a blue-washed alley past pots of geraniums, and someone comes out of the "
                       "blue door to water them. #morocco #summer #pixelart"}

pk.register_ramps({
    'sp_bt_sun':   pk.make_ramp(['#2C3C9C', '#3C64D0', '#5C90EC', '#98BEF8', '#DCEAFC']),
    'sp_bt_shade': pk.make_ramp(['#1C1C60', '#2C308C', '#3C4CB4', '#5C70D0', '#8C9CE4']),
    'sp_bt_door':  pk.make_ramp(['#10144C', '#182C84', '#1C48C0', '#3470E4', '#78A8FC']),
})
SKY = [(0, '#7CC4EE'), (12, '#9CD6F2'), (24, '#C4E8F0'), (32, '#ECF2E0'), (40, '#FCF0D0')]
RED, PINK, LEAF, LEAF_DK = '#F03040', '#FF78A0', '#3C9C4C', '#1C6450'

# left: the long wall's top edge and its foot, as (column, row) points; near: the near wall's right
# column, which runs off the top; front: the house front's top row; steps: the top step's row.
FACE = dict(near=9, left=[(10, 27), (22, 32)], foot=[(8, 63), (22, 37)], right=[(31, 37), (37, 57)],
            front=28, side=[(32, 31), (37, 28)], tower=54, steps=37, far=(19, 30, 35), hill=[(10, 31), (17, 28.6), (22, 27), (29, 29.5), (40, 32)], far_hill=[(20, 33), (30, 28), (36, 27), (42, 28)],
            windows=[(56, 10)], pots=[(32, 50, 1), (31, 43, 0)], high=(3, 10), cat=(17, 51))
ART = dict(near=-1, left=[(0, 0), (8, 5), (21, 20)], foot=[(8, 63), (23, 29)], right=[(30, 29), (37, 57)],
           front=9, side=[(31, 19), (37, 10)], tower=64, steps=29, far=(19, 20, 33), hill=[(6, 13), (14, 10), (19, 5.6), (21, 5), (25, 9), (30, 12.5), (40, 18)], far_hill=[(22, 14), (30, 8.5), (33, 7), (40, 11)],
           windows=[(42, 16), (54, 16)], pots=[(32, 50, 1), (31, 43, 0), (29, 37, 0)], high=(4, 13), cat=(17, 51))
CORNER, BASE = 38, 57                       # the house front's left column, and the row under it
DOOR = (51, 36, 5)                           # the door's middle column, its top row, half its width


def put(f, x, y, c):
    if 0 <= x < N and 0 <= y < N:
        f[(x, y)] = c


def along(pts, x):
    if x <= pts[0][0]:
        return pts[0][1]
    for (a, p), (b, q) in zip(pts, pts[1:]):
        if x <= b:
            return p + (q - p) * (x - a) / (b - a)
    return pts[-1][1]


def across(pts, y):
    """The column of a line of (column, row) points at row y, run on past its ends."""
    (a, p), (b, q) = pts
    return a + (b - a) * (y - p) / (q - p)


# ---- over the roofs

def beyond(L):
    f = {}
    for y in range(N):
        for x in range(N):
            f[(x, y)] = stops_colour(SKY, y)
    for (line_, lit, dark, rim) in ((L['far_hill'], '#A4CCC8', '#88B4C4', '#BCDCD0'), (L['hill'], '#78B464', '#4A8C6C', '#A4D07C')):
        peak = min(line_, key=lambda q: q[1])
        for x in range(0, 46):
            top = along(line_, x)
            for y in range(max(0, round(top)), N):
                d = y - top
                # spurs run down from the summit, each lit on its left
                ridge = x - peak[0] - 0.55 * d + 1.6 * math.sin(d * 0.8)
                spur = (x - peak[0] + 0.9 * d) % 11
                f[(x, y)] = rim if d < 1 and x <= peak[0] else dark if 0 < ridge < 7 or (ridge <= 0 and spur > 8.4) else lit
    return f


def far_house(f, L):
    """The house at the top of the steps, in full sun, under its tiles."""
    x0, top, x1 = L['far']
    foot = L['steps']
    for x in range(x0, x1 + 1):
        for j, s in enumerate((8.6, 6.0 if x % 2 else 7.0)):
            put(f, x, top + j, shade('sp_terracotta', s))
        for y in range(top + 2, foot + 1):
            put(f, x, y, shade('sp_bt_sun', 9.4 if y < foot - 2 else 7.4))
    if foot - top > 7:
        for y in range(top + 4, top + 7):
            put(f, 26, y, '#2C58C4')
            put(f, 27, y, '#1C3C94')


# ---- steps

def step_rows(L):
    """Rows from the top step down: 't' a tread, 'n' its worn edge, 'r' a riser."""
    out, y, i = {}, L['steps'], 0
    total = N - L['steps']
    while y < N:
        t = (y - L['steps']) / total
        tread, riser = (1, 1) if t < 0.22 else (1, 2) if t < 0.5 else (2, 2) if t < 0.74 else (2, 3)
        for j in range(tread):
            out[y + j] = ('t', i, j)
        for j in range(riser):
            out[y + tread + j] = ('r', i, j)
        y += tread + riser
        i += 1
    return out


def steps(f, L):
    rows = step_rows(L)
    for y in range(L['steps'], N):
        kind, i, j = rows[y]
        a = round(across(L['foot'], y))
        b = N - 1 if y >= BASE else round(across(L['right'], y))
        for x in range(a, b + 1):
            deep = (y - L['steps']) / (N - L['steps'])
            mid = 1 - abs(2 * (x - a) / max(1, b - a) - 1)
            if kind == 't':
                c = mix('#E4ECFC', '#A4B8F0', min(1, deep * 1.2))
                if mid > 0.55 and noise(x // 3, i, 7) > 0.35:     # worn pale in the middle
                    c = mix(c, '#F4F0EC', 0.5)
            else:
                c = shade('sp_bt_shade', 8.4 - 3.4 * deep - (0.9 if j else 0))
                if noise(x // 4, i, 9) > 0.7:
                    c = mix(c, '#8C9CE4', 0.22)
            if x - a < 2:                                         # the wall's shade on them
                c = mix(c, '#2C308C', 0.45)
            put(f, x, y, c)


# ---- walls

def plaster(x, y, up, ramp, hi, lo):
    """Limewash: paler above, deep at the foot, its tide line uneven, in soft patches."""
    q = vnoise(x, y * 0.8, 5.0, 12)
    s = hi if up > 0.5 else lo
    return shade(ramp, s + (0.55 if q > 0.6 else -0.5 if q < 0.32 else 0))


def left_wall(f, L):
    for x in range(0, 24):
        near = x <= L['near']
        top = 0 if near else along(L['left'], x)
        (a, p), (b, q) = L['foot']
        foot = p + (q - p) * (x - a) / (b - a)
        if x > b:
            break
        tide = foot - 0.36 * (foot - 24 if foot > 40 else 14) + 0.9 * math.sin(x * 0.9)
        for y in range(round(top), min(N, math.ceil(foot) + 1)):
            c = plaster(x, y, 1 if y < tide else 0, 'sp_bt_shade', 7.0 + 0.04 * x, 4.0 + 0.04 * x)
            if y - top < 1 and not near:
                c = '#E07C50'
            elif y - top < 2 and not near:
                c = '#A84848'
            if near and x == L['near']:
                c = mix(c, '#8C9CE4', 0.5) if y < tide else c
            put(f, x, y, c)
    hx, hy = L['high']
    shutters(f, hx, hy, 5, 7, 0.45)


def shutters(f, x, y, w, h, dim=0.0):
    """A small shuttered window: two slatted leaves in a pale surround, closed."""
    for i in range(-1, w + 1):
        for j in range(-1, h + 1):
            rim = i in (-1, w) or j in (-1, h)
            if rim:
                c = '#F0F4FC'
                if j == h:
                    c = '#C4D4F8'
            else:
                c = '#1C3CA4' if i == w // 2 else '#3468E0' if j % 2 else '#2450C0'
            put(f, x + i, y + j, mix(c, '#2C308C', dim * (0.9 if rim else 0.5)))


def edge_at(k, n):
    """How far the edge of the sun has crept, in pixels."""
    return 3.0 * pk.hold(k, n, (2, 22), (24, 46))


def sunlit(x, y, creep):
    """1 in the sun, 0 in the shade of the houses opposite: one slanting edge."""
    return max(0.0, min(1.0, (x - 40.5 + creep) - (y - 30) * 0.80 + 0.5))


def house_front(f, L, creep):
    """The house that faces us, and the thin side of it that runs up the alley."""
    for x in range(round(L['right'][0][0]), CORNER):
        top = along(L['side'], x)
        for y in range(round(top), BASE + 1):
            if x < across(L['right'], y) + 0.5 and y >= L['steps']:
                continue
            up = 1 if y < 40 + (x - 30) * 0.8 else 0
            c = plaster(x, y, up, 'sp_bt_shade', 8.0, 5.2)
            if y - top < 1:
                c = '#E07C50'
            put(f, x, y, c)
    for y in range(0, BASE):
        for x in range(CORNER, N):
            if y < L['front'] and x < L['tower']:
                continue
            tide = 45 + 1.0 * math.sin(x * 0.7) + 0.6 * math.sin(x * 1.9)
            up = 1 if y < tide else 0
            a = plaster(x, y, up, 'sp_bt_sun', 7.8, 5.6)
            b = plaster(x, y, up, 'sp_bt_shade', 7.4, 5.0)
            c = mix(b, a, round(sunlit(x, y, creep) * 8) / 8)
            if x == L['tower']:
                c = mix(c, '#FFFFFF', 0.5)
            put(f, x, y, c)
    for x in range(CORNER - 1, min(N, L['tower'])):           # its eave of tiles
        put(f, x, L['front'] - 1, shade('sp_terracotta', 8.6))
        put(f, x, L['front'], shade('sp_terracotta', 6.8 if x % 2 else 5.4))
    for (x, y) in L['windows']:
        shutters(f, x, y, 5, 7)
    # the sun on the ground before the house
    for y in range(BASE, N):
        for x in range(CORNER, N):
            a = round(sunlit(x, y, creep) * 8) / 8
            if a:
                f[(x, y)] = mix(f[(x, y)], '#FFFDF0' if step_rows(L)[y][0] == 't' else '#9CC0F8', 0.8 * a)


# ---- the door

def in_arch(x, y, grow=0):
    cx, top, half = DOOR
    r = half + grow + 0.4
    cy = top + half
    return abs(x - cx) <= half + grow if y >= cy else math.hypot(x - cx, y - cy) <= r


def pose_at(k):
    return 0 if k < 8 or k >= 42 else 1 if k < 11 or k >= 39 else 2


def door(f, k, creep):
    """The studded door under its round arch; it opens inward, to the right."""
    cx, top, half = DOOR
    pose = pose_at(k)
    for y in range(top - 3, BASE):
        for x in range(cx - half - 2, cx + half + 3):
            li = sunlit(x, y, creep)
            if not in_arch(x, y):
                if in_arch(x, y, 2):                              # the surround
                    c = mix('#A8B8F0', '#FFFCF0', round(li * 8) / 8)
                    if in_arch(x, y, 1) and x < cx:
                        c = mix(c, '#5C70D0', 0.35)
                    put(f, x, y, c)
                continue
            i = x - (cx - half)                                   # 0..10 across the opening
            shut_to = (0, 5, 8)[pose]                             # the leaf's free edge
            if i < shut_to:                                       # the room: lamplit, warm
                c = mix('#5C2C50', '#E08C48', max(0, min(1, (y - top - 3) / 14)))
                if i == 0:
                    c = mix(c, '#2C1C50', 0.5)
                if y >= BASE - 2:
                    c = '#D8A060'
            else:
                s = 6.4 if i % 3 else 4.2
                if i == shut_to:
                    s = 8.4
                if i == half * 2:
                    s = 3.0
                c = shade('sp_bt_door', s - (2.0 if pose else 0) * (i != shut_to))
                c = mix(mix(c, '#1C1C60', 0.42), c, round(li * 8) / 8)
                if (y - top) in (6, 10, 14, 18) and i % 3 == 1 and pose == 0:
                    c = '#E8BC60'                                 # its brass studs, in rows
            put(f, x, y, c)
    if pose == 0:
        for (x, y) in ((cx - 3, top + 12), (cx - 3, top + 13)):   # the ring
            put(f, x, y, '#FFDC80')
    for x in range(cx - half - 2, cx + half + 3):                 # the worn sill
        put(f, x, BASE - 1, mix('#B8C4F0', '#FFF8E8', round(sunlit(x, BASE, creep) * 8) / 8))


def lantern(f, k, n):
    """One brass lantern on a bracket, swaying a pixel and back."""
    x, y = 41, 35
    dx = 1 if 12 <= k < 24 else 0
    for i in range(0, 3):
        put(f, x - 2 + i, y, '#4C3048')
    put(f, x, y + 1, '#A86C30')
    rows = [".b.", "bbb", "gyG", "gyG", "gyG", ".d."]
    pk.sprite(f, x - 1 + dx, y + 2, rows, {'b': '#F4C050', 'd': '#A06428', 'g': '#D89838', 'G': '#A06428', 'y': '#FFF0B0'})


# ---- rugs, pots, the cat

STRIPES = 'CRRYYRROOWOORRYYRRC'
YARN = {'C': '#A01848', 'R': '#DC2C3C', 'Y': '#FFBC30', 'O': '#F47430', 'W': '#FFECC0'}


def rug(f, x0, y0, w, h, kind, blown):
    """A woven rug hung on the long wall; the striped one drops a pixel as the wall recedes."""
    for i in range(w):
        drop = int(kind == 'stripe' and i > w // 2)
        top, hh = y0 + drop, h - drop
        for j in range(hh):
            if kind == 'stripe':
                c = YARN[STRIPES[j % len(STRIPES)]]
            else:                                # one tall diamond, its points two pixels wide: never a plus
                d = abs(i - (w - 1) / 2) + abs(j - h / 2) / 2
                c = YARN['O' if d < 1.3 else 'Y' if d < 3.3 else 'R' if d < 4.6 else 'O'] if j else YARN['C']
                if i in (0, w - 1):
                    c = YARN['C']
            put(f, x0 + i, top + j, c)
        if i % 2 == 0:
            put(f, x0 + i + (1 if blown else 0), top + hh, YARN['W'])


def pot(f, x, base, big, kinds, nod=0):
    """A terracotta pot of geraniums: leaves in a mound, blooms over them."""
    if big == 2:
        w, h = 6, 5
        blooms = [(0, -4), (1, -4), (0, -3), (1, -3), (3, -6), (4, -6), (3, -5), (4, -5), (6, -4), (7, -4), (6, -3), (7, -3), (3, -2), (4, -2)]
        leaves = [(i, j) for j in (-5, -4, -3, -2, -1) for i in range((j == -5) * 2, 8 - (j == -5) * 2)]
    elif big == 1:
        w, h = 4, 3
        blooms = [(0, -3), (1, -3), (0, -2), (2, -4), (3, -4), (3, -3), (4, -2)]
        leaves = [(i, j) for j in (-3, -2, -1) for i in range(0, 5 - (j == -3))]
    else:
        w, h = 3, 3
        blooms = [(0, -2), (1, -3), (2, -3), (2, -2)]
        leaves = [(i, j) for j in (-2, -1) for i in range(0, 3)]
    top = base - h
    for j in range(h):
        for i in range(w):
            if j > h // 2 and i in (0, w - 1) and w > 4:
                continue
            s = 8.6 if j == 0 else 7.2 if i < w / 2 else 5.0
            put(f, x + i + (w > 3 and big == 2), top + j, shade('sp_terracotta', s))
    for (i, j) in leaves:
        put(f, x + i, top + j, LEAF if (i * 2 + j) % 3 else LEAF_DK)
    for n_, (i, j) in enumerate(blooms):
        c = kinds[0] if j > -5 and i != 3 and i != 4 or len(kinds) == 1 or big != 2 else kinds[1]
        put(f, x + i, top + j + (nod if j < -2 else 0), c)


def cat(f, x, y):
    """Asleep on a step, curled: ears, back, tail round the paws."""
    pk.sprite(f, x, y - 3, ["o.o.....", "ooooodo.", "wooodood", ".wwooodd"],
              {'o': '#F09C48', 'd': '#B85C30', 'w': '#FFE8C8'})


# ---- the one who waters

BODY = ["..hhh..",
        ".hhhhh.",
        ".kekeH.",
        ".kkkkH.",
        ".rrrrs.",
        ".rrrrs.",
        ".rrrrs.",
        ".rrrrs.",
        ".rrrrs.",
        ".rrrrs.",
        ".rrrss.",
        ".bb.bb."]
INK = {'h': '#FFD458', 'k': '#DC9C6C', 'e': '#2C1428', 'H': '#2C1428', 'r': '#FFF4DC', 's': '#D8C0B8', 'b': '#8C4830'}


def person(f, k):
    """In the doorway 14-16, out on the step 17-32 (pouring 20-29), in the doorway 33-35."""
    if not 14 <= k < 36:
        return False
    out = 17 <= k < 33
    x, y = (45, 46) if out else (47, 44)
    pk.sprite(f, x, y, BODY, INK)
    pour = 20 <= k < 30
    ink = {'c': '#FFC848', 'd': '#C07C28', 'k': INK['k'], 'r': INK['r'], 's': INK['s']}
    if pour:                                                      # held up and tipped, its spout over the pot
        pk.sprite(f, x - 7, y + 2, [".c.cc...", "..cccd..", "...cdkrr", ".....srr"], ink)
    else:
        pk.sprite(f, x - 3, y + 6, ["...k", "c.cc", ".ccd", "..cd"], ink)
    return pour


def paint(v):
    L = ART if v.art else FACE
    n = v.n
    base = beyond(L)
    far_house(base, L)
    steps(base, L)
    left_wall(base, L)
    frames = []
    for k in range(n):
        f = dict(base)
        creep = edge_at(k, n)
        house_front(f, L, creep)
        door(f, k, creep)
        lantern(f, k, n)
        rug(f, 1, 29, 7, 19, 'stripe', 6 <= k < 16 or 28 <= k < 38)
        rug(f, 10, 32, 8, 13, 'diamond', 10 <= k < 20 or 32 <= k < 42)
        for i, (x, y, big) in reversed(list(enumerate(L['pots']))):
            pot(f, x, y, big, (PINK,) if i % 2 == 0 else (RED,))
        cat(f, *L['cat'])
        pouring = person(f, k)
        pot(f, 32, 61, 2, (RED, PINK), 1 if 22 <= k < 26 or 28 <= k < 32 else 0)
        if pouring and k >= 21:
            for j in range(49, 54):                               # the water, over the blooms
                put(f, 38, j, '#F4FFFF' if j % 2 else '#B8E4FC')
            put(f, 37, 53, '#F4FFFF')
        frames.append(f)
    pk.press(v, frames, 'alley')


if __name__ == '__main__':
    _, problems, code = pk.build(SLUG, paint, META, skies={'morning': SKY})
    pk.review(SLUG, keys=(0, 15, 25, 40))
    pk.finish(problems, code)
