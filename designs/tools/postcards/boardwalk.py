"""boardwalk: Boardwalk, the first design of Summer Postcards (2027-05-22).

The picture. A big Ferris wheel stands over a seaside boardwalk at sunset: a slim white rim
and soft, evenly spaced spokes, round cabins in coral, lemon and mint that hang level, and a
bulb in each gap between them. Beside it a carousel turns up its peaked canopy, striped in
cream and coral with a scalloped edge, over three white horses on gilt poles. A white rail
runs along the planks, the timber piles stand in the sea and the wet edge of the beach, and
a couple at the rail watch the sun go down. The sky is candy, lilac over pink over peach,
over a teal sea with the sun's broken path on it. The wheel, the carousel and the stall are
our own, drawn from no real ride.

The loop, 48 frames at 200 ms (9.6 s). The wheel turns evenly, three cabin spacings a loop:
the cabins' three colours repeat in order, so the last frame runs into the first. The story:
from frame 5 the dusk deepens a little, the wheel's bulbs come on one after another round the
rim, then the carousel's along its eave, and its inside warms from plum to honey; they hold,
and from frame 33 all of it eases off again. The horses rise and fall twice, a pixel each way.

The face. The whole wheel stands low, its top at row 28, nine cabins on a 14 px rim, with a
smaller carousel beside it so that the wheel leads; the sky behind the clock is still, and
only deepens below row 28. The art version has the wheel nearly the panel's height with
twelve cabins, the carousel in front of it, and a striped snack stall.

Flicker. The spokes are close to the sky in tone, the cabins shade one way from a pale roof to
a darker floor (a window row between two dark ones made each pixel dip twice as it passed),
and there is one bulb a gap: two a gap lit the same pixel again within half a second.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import postcards_kit as pk  # noqa: E402
from postcards_kit import N, mix, noise, shade, stops_colour, hold  # noqa: E402

SLUG = 'boardwalk'
META = {"title": "Boardwalk", "category": "nature",
        "description": "A Ferris wheel turns over a seaside boardwalk at sunset as its bulbs and the "
                       "carousel's come on. #ferriswheel #summer #pixelart"}

SKY = [(0, '#9484D8'), (10, '#AA8EDA'), (20, '#CC98D4'), (29, '#EC9CC2'), (38, '#FFAAA6'), (46, '#FFC898')]
DUSK = [(0, '#7C70CC'), (10, '#9078CE'), (20, '#B080C8'), (29, '#D282B4'), (38, '#EE8C9C'), (46, '#FFAC88')]
CABINS = ['sp_coral', 'sp_lemon', 'sp_mint']

FACE = dict(wheel=(44.5, 44.5, 14.0), cabins=9, carousel=(11, 33, 11, 9), deck=58, horizon=52, sun=(28, 51), stall=None,
            people=[(26, 'sp_blue', '#4A2A3C'), (29, 'sp_lemon', '#7A3A30')], shore=-1, clouds=[(0, 6, 9), (1, 4, 10), (57, 63, 13), (55, 62, 14)])
ART = dict(wheel=(39.5, 26.5, 22.0), carousel=(12, 26, 12, 11), deck=54, horizon=46, sun=(28, 45), stall=(52, 43),
           cabins=12, people=[(38, 'sp_blue', '#4A2A3C'), (41, 'sp_lemon', '#7A3A30')], shore=1,
           clouds=[(0, 6, 9), (1, 12, 10), (0, 7, 11), (2, 9, 17), (0, 5, 18)])


def dusk(k, n):
    return hold(k, n, (5, 22), (33, 46))


def level(d, y):
    """The dusk in fifths, the lower rows taking each step first, so it climbs the sky and no
    frame shifts it all at once."""
    return 0.0 if d <= 0 else min(1.0, math.floor(d * 5 + min(1, y / 52) * 0.98) / 5)


def sky_colour(x, y, d, v):
    c, c2 = stops_colour(SKY, y), stops_colour(DUSK, y)
    if not v.art:
        d *= pk.smoothstep((y - 28) / 10)
    return mix(c, c2, level(d, y))


def add(f, x, y, c, a=1.0):
    """Lay a colour over a pixel, its strength in eighths: few colours, so the 240-colour fit
    keeps each one true and no soft edge jumps."""
    a = round(a * 8) / 8
    if (x, y) in f and a > 0:
        f[(x, y)] = mix(f[(x, y)], c, min(1.0, a))


# ---- the sea and the sky

def backdrop(v, L, k, path):
    d = dusk(k, v.n)
    HORIZON = L['horizon']
    f = {}
    sx, sy = L['sun']
    for y in range(N):
        for x in range(N):
            if y < HORIZON:
                c = sky_colour(x, y, d, v)
                r = math.hypot(x + 0.5 - sx, (y + 0.5 - sy) * 1.1)
                if not (not v.art and pk.near_calm(x, y)):
                    if r < 5.6:
                        c = '#FFF6CC' if r < 4.4 else '#FFEAB0'
                    elif r < 15:
                        c = mix(c, '#FFDCA0', 0.55 * (1 - (r - 5.6) / 9.4))
            else:
                t = (y - HORIZON) / (N - HORIZON)
                c = shade('sp_sea', 7.2 - 4.2 * t - 0.9 * level(d, y))
                c = mix(c, '#F09AB4', 0.34 * max(0, 1 - t * 2.2))
            f[(x, y)] = c
    for (x0, x1, y) in L['clouds']:
        for x in range(x0, x1 + 1):
            add(f, x, y, '#FFC4D4', 0.5)
    for q, a in path[k].items():
        f[q] = mix(f[q], '#FFE8B0', 0.9 * a)
    return f


# ---- the wheel

CABIN = [".www.",
         "cdddc",
         "ccccc",
         "cssss",
         ".sss."]


def wheel(f, v, L, k, base_y):
    n = v.n
    d = dusk(k, n)
    cx, cy, R = L['wheel']
    N_CABINS = L['cabins']
    half = math.pi / N_CABINS
    turn = 6 * half * k / n + half              # three cabin spacings a loop, one round of the colours
    white = mix('#FFF6EE', '#EBCFE2', level(d, 3))
    pale = mix('#FFE6E6', '#E8B8D8', level(d, 3))
    step = [hold(k, n, (7 + j * 14 // N_CABINS, 12 + j * 14 // N_CABINS), (33 + j // 3, 40 + j // 3))
            for j in range(N_CABINS)]
    bulbs = []
    for j in range(N_CABINS):
        a = 2 * half * (j + 0.5) + turn
        bulbs.append((cx + R * math.cos(a), cy + R * math.sin(a), step[(j + 4) % N_CABINS]))
    box = [(x, y) for y in range(max(0, int(cy - R - 4)), min(base_y, int(cy + R + 5)))
           for x in range(max(0, int(cx - R - 4)), min(N, int(cx + R + 5))) if v.art or not pk.near_calm(x, y)]
    for (x, y) in box:
        dx, dy = x + 0.5 - cx, y + 0.5 - cy
        r = math.hypot(dx, dy)
        if r < R:
            off = (math.atan2(dy, dx) - turn) % (2 * half)
            dist = r * math.sin(min(off, 2 * half - off))
            add(f, x, y, pale, 0.42 * max(0.0, 1 - (dist / 1.15) ** 2) * min(1.0, r / 7))
        add(f, x, y, pale, 0.4 * max(0.0, 1 - abs(r - R * 0.58)))            # an inner ring
    for side in (-1, 1):                                                      # the legs it stands on
        for x, y, a in aa_line(cx, cy, cx + side * R * 0.45, base_y):
            add(f, x, y, mix('#FFF0EC' if side < 0 else '#C8A8D0', '#A884C0', 0.4 * level(d, 3)), a)
    for (x, y) in box:
        dx, dy = x + 0.5 - cx, y + 0.5 - cy
        r = math.hypot(dx, dy)
        add(f, x, y, white, max(0.0, min(1.0, 1.15 - abs(r - R))))            # the rim
        core = halo = 0.0
        for (bx, by, on) in bulbs:
            bd = math.hypot(x + 0.5 - bx, y + 0.5 - by)
            if on > 0 and bd < 3.2:
                halo = max(halo, on * (1 - bd / 3.2) ** 0.8)
                core = max(core, on * max(0.0, min(1.0, 1.35 - bd)))
        add(f, x, y, '#FFB43C', 0.75 * halo)
        add(f, x, y, '#FFFAD0', core)
        add(f, x, y, white, max(0.0, min(1.0, 2.9 - r)))
        add(f, x, y, shade('sp_coral', 6), max(0.0, min(1.0, 1.8 - r)))
    for j in range(N_CABINS):
        a = 2 * math.pi * j / N_CABINS + turn
        px, py = cx + R * math.cos(a), cy + R * math.sin(a)
        ramp = CABINS[j % 3]
        leg = {'w': '#FFF6EE', 'c': shade(ramp, 5.8), 's': shade(ramp, 4.4), 'd': shade(ramp, 8.4)}
        pk.lay_part(f, pk.part_cover(CABIN, leg, px - 2.5, py - 1.5), 
                    keep=lambda x, y: y < base_y and (v.art or not pk.near_calm(x, y)))


def aa_line(x0, y0, x1, y1):
    out = []
    if abs(y1 - y0) >= abs(x1 - x0):
        for y in range(int(y0), int(y1) + 1):
            x = x0 + (x1 - x0) * (y - y0) / (y1 - y0)
            i = math.floor(x)
            out += [(i, y, 1 - (x - i)), (i + 1, y, x - i)]
    return out


# ---- the carousel

HORSE = [".....w.",
         "....www",
         "m..mww.",
         "mwrrww.",
         ".wwwww.",
         ".w.w.ww",
         "w..w..."]


def carousel(f, v, L, k):
    n = v.n
    cx, top, H, rise = L['carousel']
    D = L['deck'] + 1
    e = round(hold(k, n, (12, 22), (33, 44)) * 8) / 8
    eave = top + rise
    # the inside: plum at rest, honey when its lights are on, brightest under the canopy
    for y in range(eave + 1, D):
        t = (y - eave) / (D - eave)
        for x in range(cx - H + 1, cx + H):
            u = abs(x - cx) / H
            c = mix('#6A3468', '#8E4A78', 1 - u)
            f[(x, y)] = mix(c, mix('#FFC45C', '#D8705C', min(1.0, t * 0.8 + u * 0.3)), 0.85 * e)
    bobs = [pk.bob(n, 1.2, 2, o) for o in (0.0, 0.33, 0.66)]
    for (hx, coat, sad), b in zip(((4 - H, 'sp_white', 'sp_coral'), (0, 'sp_white', 'sp_blue'),
                                   (H - 4, 'sp_white', 'sp_mint')), bobs):
        x = cx + hx
        for y in range(eave + 1, D):
            f[(x, y)] = mix('#E0A050', '#FFF0A8', e)
        leg = {'w': shade(coat, 8), 'm': shade('sp_ochre', 6), 'r': shade(sad, 5)}
        pk.lay_part(f, pk.part_cover(HORSE, leg, x - 3, eave + 5 + round(b[k])))
    # canopy: wedges that meet at the peak
    for y in range(top + 2, eave + 1):
        t = (y - top - 1) / (eave - top - 1)
        w = 0.8 + (H + 0.5) * t ** 1.15
        for x in range(cx - H - 1, cx + H + 2):
            u = (x - cx) / w
            if abs(u) > 1.02:
                continue
            th = math.asin(max(-1, min(1, u)))
            s = int(math.floor(th / math.radians(20) + 0.5))
            step = 7.6 + 1.0 * u
            f[(x, y)] = shade('sp_white' if s % 2 == 0 else 'sp_coral', step if s % 2 == 0 else step - 1.6)
    for x in range(cx - H - 1, cx + H + 2):
        i = x - (cx - H - 1)
        f[(x, eave + 1)] = shade('sp_coral', 5.5)
        if i % 4 != 3:
            f[(x, eave + 2)] = shade('sp_coral' if (i // 4) % 2 else 'sp_white', 5 if (i // 4) % 2 else 7)
        if i % 3 == 1:
            j = i // 3
            b = hold(k, n, (12 + j, 16 + j), (34 + j // 3, 40 + j // 3))
            f[(x, eave + 1)] = mix('#FFC89C', '#FFFBD4', b)
    for y, c in ((top, '#FFE070'), (top + 1, '#F0B040')):
        f[(cx, y)] = c


# ---- the boardwalk

def boardwalk(f, v, L, k, lamps):
    D = L['deck']
    for q, a in lamps[k].items():
        if q[1] > D + 3:
            f[q] = mix(f[q], '#FFC868', 0.9 * a * hold(k, v.n, (14, 24), (33, 44)))
    for y in range(D + 4, N):
        for x in range(N):
            c = mix(f[(x, y)], '#123A5C', 0.5 if y < D + 6 else 0.15)
            edge = (x - 40 if L['shore'] > 0 else 22 - x) * 0.22 - (N - 1 - y) + 0.6 * noise(x // 3, 1, 4)
            if edge > 0:
                c = shade('sp_sand', 3.4 if y < D + 6 else 4.6 if edge < 1 else 6.2)
            elif edge > -1:
                c = '#D8F0E8'
            if x % 9 in (3, 4):
                c = shade('sp_timber', 6 if x % 9 == 4 else 3.6)
            f[(x, y)] = c
    for x in range(N):
        for j in range(3):
            f[(x, D + j)] = shade('sp_plank', [8.2, 7.2, 6.4][j] - (1.2 if (x + j) % 5 == 0 else 0)
                                  + 0.5 * (noise(x // 5, j, 3) - 0.5))
        f[(x, D + 3)] = shade('sp_timber', 2.5)


def stall(f, v, L, k):
    """A snack stall: a mint and cream awning over a counter, lit inside."""
    x0, y0 = L['stall']
    D = L['deck'] + 1
    e = round(hold(k, v.n, (20, 26), (35, 44)) * 8) / 8
    W = 11
    pk.fill(f, x0 + 1, y0 + 3, x0 + W - 2, D - 5, lambda x, y: mix('#6A3A60', '#FFCC70', 0.35 + 0.6 * e))
    pk.fill(f, x0 + 1, D - 4, x0 + W - 2, D - 1, lambda x, y: shade('sp_white', 7 if (x - x0) % 2 else 5.6))
    pk.fill(f, x0, D - 5, x0 + W - 1, D - 5, shade('sp_plank', 8))
    for i, ramp in ((3, 'sp_pink'), (5, 'sp_lemon'), (7, 'sp_coral')):      # sweets on the counter
        f[(x0 + i, D - 6)] = shade(ramp, 7)
    for j in range(4):
        for i in range(W):
            if j == 0 and i in (0, W - 1):
                continue
            f[(x0 + i, y0 + j)] = shade('sp_mint' if (i // 2) % 2 else 'sp_white', 7.5 - j * 0.7)


def people(f, v, L, k):
    """A couple by the rail, watching the sea."""
    D = L['deck']
    for (x, ramp, hair) in L['people']:
        for i in (0, 1):
            f[(x + i, D - 6)] = hair
            f[(x + i, D - 5)] = '#E8A888' if i else hair
            for y in (D - 4, D - 3, D - 2):
                f[(x + i, y)] = shade(ramp, 6.5 - 1.5 * i)
            for y in (D - 1, D):
                f[(x + i, y)] = '#3A3060'


def rail(f, v, L, k):
    D = L['deck']
    for x in range(N):
        f[(x, D - 2)] = shade('sp_white', 8)
        if x % 5 == 2:
            for y in (D - 1, D, D + 1):
                f[(x, y)] = shade('sp_white', 6.5)


def paint(v):
    L = ART if v.art else FACE
    path = pk.sun_path(v.n, L['sun'][0], L['horizon'], N - 1, half=(3.0, 5.0))
    lamps = pk.glints(v.n, [(y, 1, 24) for y in range(L['deck'] + 4, N)], seed=9, density=0.6, width=0.9)
    frames = []
    for k in range(v.n):
        f = backdrop(v, L, k, path)
        wheel(f, v, L, k, L['deck'])
        boardwalk(f, v, L, k, lamps)
        carousel(f, v, L, k)
        if L['stall']:
            stall(f, v, L, k)
        people(f, v, L, k)
        rail(f, v, L, k)
        frames.append(f)
    pk.press(v, frames, 'fair')


if __name__ == '__main__':
    _, problems, code = pk.build(SLUG, paint, META, skies={'candy sunset': SKY})
    pk.review(SLUG, keys=(0, 14, 26, 38))
    pk.finish(problems, code)
