"""geyser-basin: Geyser Basin, a Wild Places design (posted 2027-05-02).

The picture. A geyser basin at a cold sunrise. One large hot spring lies across the foreground,
seen from low down: deep blue over its vent, then turquoise, green, yellow and burnt orange to
its rim, with orange bacterial mats running from it in branching fingers over pale sinter.
A second, smaller spring opens at our feet.
Behind it a low sinter cone stands at the edge of a dark line of lodgepole pines, and from the
cone rises a column of white water and steam. A few bare white trunks stand where hot water
killed the trees. The sun is just coming up behind the pines, so the steam is lit from behind:
gold at its edges, lilac where it is thick.

The loop, 48 frames at 200 ms (9.6 s): one eruption, with quiet before and after. Steam curls off
the pool and the cone bubbles. Two low splashes, a surge, and the full column stands for two
seconds with steam rolling off its top; then it sinks, the last drops fall, two slow rings cross
the pool and the steam thins away. The pool mirrors the column and the gilded steam.

How the moving parts are kept calm: the column is one solid shape, its strands bright streaks that
climb it 2 px a frame, 10 px apart, so a pixel brightens about once a second; the steam is one body
of round billows drifting at one speed, each in four held tones; and calm() and slow() take out any
change that lasts a single frame.

The face. The geyser stands in the right-hand column, where its plume rises beside the clock and
its steam drifts off the panel; the bare trunks stand at the left. In the art version the geyser
stands left of the middle and its plume fills the sky.
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wild_kit as wk  # noqa: E402
from wild_kit import N, mix, noise, rgb, hexc, smoothstep, vnoise, near_calm  # noqa: E402

SLUG = 'geyser-basin'
FRAMES = 48
SPEED = 200
META = {"title": "Geyser Basin", "category": "nature",
        "description": "A geyser erupts at sunrise beside a steaming hot spring ringed in blue, green, "
                       "yellow and orange. #geyser #nature #pixelart"}

# the clock sits on a deep blue sky before the sun is up, so it is pale (as on Dead Valley)
TEXT = ('#FFF6E4', '#FFD9A6')
SKY = [(0, '#17366F'), (10, '#274A88'), (19, '#3F538E'), (25, '#575C96'), (30, '#A4749A'), (34, '#E8937F'),
       (38, '#FFC27C'), (63, '#FFD79A')]

HORIZON = 39                # where the pines stand
VENT = 36                   # the cone's mouth
GROUND = 41                 # the cone's foot, and the line the pool mirrors about

FACE = dict(cx=58, half=3, high=28, sun=(48, 32), steam=(0.45, -0.22), pool=(36.0, 70.0),
            trunks=[(3, 41, 25), (8, 42, 17), (13, 40, 10)])
ART = dict(cx=21, half=4, high=30, sun=(32, 32), steam=(1.5, -0.16), pool=(34.0, 72.0),
           trunks=[(59, 42, 29), (54, 41, 18), (49, 40, 11)])


# ---- the still land

def sky_at(L, x, y):
    c = wk.stops_colour(SKY, y)
    gx, gy = L['sun']
    d = math.hypot((x + 0.5 - gx) * 0.55, y - gy)
    a = 0.9 * max(0.0, 1 - d / 12.0) ** 1.6 * smoothstep((y - 23) / 7.0)
    return mix(c, '#FFE7A4', round(a * 14) / 14)


def hill_top(x):
    return 33.2 - 2.4 * math.sin(x * 0.085 + 0.6) - 1.1 * math.sin(x * 0.21 + 2.0)


def pines(L):
    """The line of lodgepoles: slim pointed spires of several heights, close together, the ones
    before the sun lower and warmed at their edges."""
    f, rnd = {}, random.Random(5)
    for row, (dark, light) in enumerate((('#2E4460', '#3A4E68'), ('#13273A', '#1E3A4A'))):
        x = -1 + row
        while x < N + 1:
            near_sun = math.exp(-((x - L['sun'][0]) / 5.5) ** 2)
            h = (8.5 if row == 0 else 5.0) + rnd.random() * 3.6 - 3.4 * near_sun
            top = HORIZON - int(round(h))
            for y in range(top, HORIZON + 1):
                i = y - top
                half = 0 if i < 2 else 1 if i < 6 else 2
                for dx in range(-half, half + 1):
                    warm = abs(dx) == half and near_sun > 0.12 and dx * (L['sun'][0] - x) >= 0
                    f[(x + dx, y)] = '#553F52' if warm and i < 5 else light if dx < 0 else dark
            x += rnd.choice((3, 4, 4, 5) if row == 0 else (3, 3, 4))
    for x in range(N):
        for y in range(HORIZON - 1, HORIZON + 1):
            f[(x, y)] = '#13273A'
    return {q: c for q, c in f.items() if 0 <= q[0] < N}


def pool_at(L, x, y):
    """(r, angle) on the ground about the pool's middle: r is 1 at its rim. The eye is low, so the
    ground is foreshortened: the far rings are thin and the near ones broad."""
    cx, half = L['pool']
    z = 1.0 / (y + 0.5 - 24.0)
    z_mid = 1.0 / (47.6 - 24.0)
    u = (x + 0.5 - cx) * z / (half * 0.5 * z_mid)
    v = (z_mid - z) / (z_mid * 0.285)
    inner = max(0.0, 1 - math.hypot(u, v))                        # the deep vent lies off to one side
    u, v = u - 0.16 * inner, v + 0.10 * inner
    a = math.atan2(v, u)
    r = math.hypot(u, v)
    wob = 0.05 * math.sin(3 * a + 1.0) + 0.035 * math.sin(5 * a + 2.4) + 0.02 * math.sin(9 * a)
    r /= 1 + wob
    # the mats at the rim grow in filaments, so the outer rings meet in ragged teeth
    r += 0.045 * smoothstep((r - 0.62) / 0.3) * math.sin(a * 23 + 1.5 * math.sin(a * 7))
    return r, a


# the rings, from the vent outward: (r where it ends, colour)
RINGS = [(0.20, '#0A2C86'), (0.34, '#0C3E9E'), (0.46, '#0F5AB4'), (0.56, '#1480C0'), (0.64, '#1CA6BE'),
         (0.71, '#36BE9C'), (0.775, '#7CC85C'), (0.84, '#E2D236'), (0.90, '#F8B024'), (0.96, '#EE7A1A'),
         (1.03, '#C24A14')]
WATER = 0.80                # inside this the surface is open water, and mirrors


# the mats' fingers: (width at the rim, then its course), running down and to the left
FINGERS = [
    (2.6, (13, 54), (7, 57), (3, 58), (-2, 61)), (1.5, (6, 57), (6, 60), (2, 64)),
    (2.8, (27, 56), (22, 58), (18, 59), (15, 61), (9, 64)), (1.5, (18, 59), (12, 59), (9, 61)),
    (1.5, (20, 59), (22, 62), (20, 65)),
    (2.6, (45, 56), (41, 58), (37, 60), (33, 64)), (1.5, (38, 60), (32, 59), (28, 62)),
    (1.5, (40, 58), (43, 61), (42, 65)), (1.8, (2, 51), (-1, 53)),
]


def mats():
    """The orange fingers: each broad where it leaves the rim, narrowing as it goes, with a dark
    wet middle and a pale yellow edge."""
    cover = {}
    for (wide, *path) in FINGERS:
        steps = []
        for (x0, y0), (x1, y1) in zip(path, path[1:]):
            m = 8
            steps += [(x0 + (x1 - x0) * i / m, y0 + (y1 - y0) * i / m) for i in range(m)]
        for i, (px, py) in enumerate(steps):
            t = i / len(steps)
            w = max(0.75, wide * (1 - 0.7 * t))
            for y in range(int(py) - 2, int(py) + 4):
                for x in range(int(px) - 4, int(px) + 5):
                    d = math.hypot((x + 0.5 - px) / w, (y + 0.5 - py) / (0.5 * w + 0.35))
                    if d < 1.0:
                        cover[(x, y)] = min(cover.get((x, y), 9), d + 0.8 * t)
    return {q: '#C24A14' if d < 0.55 else '#E88434' for q, d in cover.items()
            if 0 <= q[0] < N and q[1] < N}


def ground(L):
    f, run = {}, mats()
    for y in range(HORIZON, N):
        for x in range(N):
            r, a = pool_at(L, x, y)
            for (end, c) in RINGS:
                if r < end:
                    f[(x, y)] = c
                    break
            else:
                t = (y - HORIZON) / (N - HORIZON)
                c = mix('#AE9AB8', '#CDBFCE', smoothstep(t * 1.6))
                band = vnoise(x * 0.35, y * 1.25, 2.4, 21)          # sinter lies in flat scales
                if band > 0.58:
                    c = mix(c, '#F5E0CE', 0.6)
                elif band < 0.26 and y < 47:
                    c = mix(c, '#8E80AC', 0.4)
                glow = max(0.0, 1 - math.hypot((x - L['sun'][0]) / 22.0, (y - HORIZON) / 5.0))
                c = mix(c, '#FFD29A', round(glow * 4) / 5)
                f[(x, y)] = run.get((x, y), c) if y > 46 else c
            small = math.hypot((x + 0.5 - 61.0) / 14.0, (y + 0.5 - 63.6) / 6.2) + 0.04 * math.sin(x * 1.1)
            for (end, c) in ((0.36, '#0F5AB4'), (0.54, '#1CA6BE'), (0.67, '#7CC85C'), (0.80, '#E2D236'), (0.92, '#F8A020'), (1.06, '#C24A14')):
                if small < end:                                   # a second, small spring at our feet
                    f[(x, y)] = c
                    break
    return f


def cone(L):
    """The low sinter cone, in the plume's own shade with a gilded rim."""
    f = {}
    flip = L['sun'][0] < L['cx']
    key = {'M': '#6C6488', 'e': '#FFE2B0', 'g': '#C8B4C8', 'a': '#E6CFC4', 'b': '#B09CBA', 'c': '#8478A4'}
    wide = [(-2, 2), (-3, 3), (-4, 4), (-6, 6), (-8, 8)]
    for j, (a, b) in enumerate(wide):
        for dx in range(a, b + 1):
            s = -dx if flip else dx                                 # s > 0 toward the sun
            edge = b - s
            c = key['e'] if edge == 0 else key['a'] if edge <= 1 + j // 2 else key['b'] if s > -b / 2 else key['c']
            if j == 0 and abs(dx) <= 1:
                c = key['M']
            if j in (2, 3) and dx in (-2, 1):
                c = key['c']                                        # gullies down its side
            f[(L['cx'] + dx, VENT + 1 + j)] = c
    return {q: c for q, c in f.items() if 0 <= q[0] < N}


def trunks(L):
    """Bare white trunks: thin, straight, a few broken stubs, gilded on the sun's side."""
    f = {}
    for (x, foot, h) in L['trunks']:
        side = 1 if L['sun'][0] > x else -1
        for i in range(h):
            y = foot - i
            f[(x, y)] = '#E9DDE2' if i < h - 3 else '#CFC2D2'
            if h > 14 and i < h * 0.62:
                f[(x + side, y)] = '#F6C894'
        for j, (at, d, ln) in enumerate(((0.9, 1, 2), (0.76, -1, 2), (0.6, 1, 3), (0.48, -1, 2))):
            if h < 14 and j > 1:
                break
            if h < 14:
                ln = 1
            y = foot - int(at * h)
            base = side if d == side and h > 14 and at < 0.62 else 0
            for i in range(1, ln + 1):
                f[(x + base + d * i, y - (1 if i > 1 else 0))] = '#CDBFCF'
    return {q: c for q, c in f.items() if 0 <= q[0] < N}


# ---- the eruption

def height(k, full):
    """How high the column stands in frame k, in rows above the mouth."""
    keys = [(0, 1), (2, 2), (4, 1), (6, 2), (7, 5), (8, 7), (9, 5), (10, 2), (11, 1), (12, 5), (13, 10), (14, 11),
            (15, 8), (16, 4), (17, 7), (18, 14), (19, 21), (20, 26), (21, full - 1), (22, full), (32, full),
            (33, full - 2), (34, full - 5), (35, full - 9), (36, full - 13), (37, 12), (38, 8), (39, 5), (40, 3),
            (41, 1), (43, 2), (45, 1), (47, 1)]
    for (a, p), (b, q) in zip(keys, keys[1:]):
        if a <= k <= b:
            return p + (q - p) * (k - a) / (b - a)
    return 1


def column(L, k):
    """The column of water in frame k, {(x, y): tone}: several jets side by side, the middle ones
    highest, each ending in its own ragged tip. Bright strands climb it; its outer strands fall."""
    h = height(k, L['high'])
    if h < 3:                                                     # only bubbling at the mouth
        return {(L['cx'], VENT - d): 'cool' for d in range(int(h - 0.3))}
    half = L['half']
    out = {}
    size = min(1.0, h / 20.0)
    toward = 1 if L['sun'][0] > L['cx'] else -1
    for j in range(-half, half + 1):
        a = abs(j) / half
        if abs(j) > 1 + size * half:
            continue
        if h < 12:
            a = abs(j) / 2.4                                      # a splash is one narrow spout
        tip = 1 - (0.40 if h > 14 else 0.70) * a ** 1.2 - (0.13 if j % 2 else 0.0) - 0.10 * noise(j, 3, 5)
        lift = math.sin(2 * math.pi * (k / 12.0 + noise(j, 9, 2))) * 1.2 if h > 20 else 0
        top = int(round(h * tip + lift))
        for d in range(max(0, int((abs(j) - 1) * 0.9)), top + 1):
            falling = abs(j) == half
            run = ((d + k if falling else d - 2 * k) + int(10 * noise(j, 4, 8))) % 10
            if falling and (run > 6 or d < 0.16 * h):
                continue                                          # the spray at its sides is broken
            tone = 'white' if run < 5 or j == 0 else 'cool'
            if j * toward >= half - 0.5:
                tone = 'gold' if run < 5 else 'peach'
            elif j * toward <= -half + 0.5:
                tone = 'shade' if run < 5 else 'cool'
            out[(L['cx'] + j, VENT - d)] = tone
    return out


WATER_TONES = {'white': '#FFFFFF', 'cool': '#CFDDF2', 'gold': '#FFE9B8', 'peach': '#FFD596', 'shade': '#B4BCE0'}


def puffs(L):
    """The steam's billows: (born, x, y, vx, vy, first radius, growth, life). They leave the upper
    half of the column in three lanes, taking turns, and drift with the wind at one speed, so they
    keep their places among one another; small ones boil at the cone's foot."""
    rnd = random.Random(8)
    out = []
    vx, vy = L['steam']
    for b in range(8, 37):
        h = height(b, L['high'])
        if h < 5:
            continue
        big = min(1.0, h / L['high'])
        lane = (0, 2, 1)[b % 3]
        at = (0.96, 0.80, 0.62)[lane] + 0.08 * (rnd.random() - 0.5)
        life = min(9 + 10 * big, 47 - b - (0, 1.5, 3)[lane])
        large = 1.3 if b % 4 == 1 else 0.85                       # a few great billows among small ones
        out.append((b, L['cx'] + 1.5, VENT - h * at, vx * (0.94 + 0.12 * rnd.random()), vy * (1.5, 0.9, 0.2)[lane],
                    (1.5 + 1.6 * big) * large, 0.27 * big * large, life))
        if h > 12 and b % 4 == 0 and b < 34:
            for side in (-1, 1):
                out.append((b, L['cx'] + side * 2.5, VENT + 0.5, side * 0.2, -0.22, 1.8, 0.2, 8))
    return out


TONES = ['#B9A6D4', '#E2C6D6', '#FAE6D8', '#FFE3A8']              # a billow: away from the sun .. toward it


def steam(L, ps, k):
    """The steam in frame k, {(x, y): (colour, cover)}: round billows heaped together, each lilac
    on its upper side and gold on the side toward the low sun, the body's own edge thin and golden.
    Old billows shrink and thin away."""
    sx, sy = L['sun']
    live, out = [], {}
    for i, (b, x, y, vx, vy, r0, gr, life) in enumerate(ps):
        t = k - b
        if 0 <= t < life:
            age = min(1.0, (life - t) / (0.45 * life))
            live.append((x + vx * t, y + vy * t, (r0 + gr * t) * age ** 0.5, age, i))
    for y in range(N):
        for x in range(N):
            total, best = 0.0, None
            rough = 0.80 + 0.40 * vnoise(x - round(L['steam'][0] * k), y, 2.6, 61)      # uneven edges, carried along
            for (px, py, r, age, i) in live:
                dx, dy = (x - px) / r, (y - py) * 1.08 / r
                d2 = (dx * dx + dy * dy) * rough
                if d2 < 1:
                    total += 1 - d2
                    z = math.sqrt(1 - d2) * r + 0.8 * (i % 3)
                    if best is None or z > best[0]:
                        best = (z, dx, dy, px, py, age)
            if total < 0.10:
                continue
            _, dx, dy, px, py, age = best
            mx, my = (sx - px) * 0.5 + 5.0, 9.0                    # from below, where the sun is
            lit = (dx * mx + dy * my) / math.hypot(mx, my)
            thin = 1.0 if age > 0.62 else 0.78 if age > 0.42 else 0.52 if age > 0.24 else 0.26
            if total < 0.26:
                out[(x, y)] = ('#F2B494', 0.55 * thin)
            else:
                c = TONES[(lit > -0.52) + (lit > -0.12) + (lit > 0.42)]
                out[(x, y)] = (c if thin == 1 else mix(c, '#F0A096', 0.4), 0.97 * thin)     # thin steam takes the dawn's rose
    return out


def last_drops(L, k):
    """The last drops, falling back beside the cone as the column sinks."""
    out = {}
    for (start, dx, top) in ((35, -3, 15), (36, 3, 12), (38, -2, 9), (39, 3, 8)):
        t = k - start
        if t >= 0:
            d = top - 0.35 * t * t - t
            if d > 1:
                out[(L['cx'] + dx, int(round(VENT - d)))] = '#EAF0FB'
                out[(L['cx'] + dx, int(round(VENT - d)) - 1)] = '#EAF0FB'
    return out


# ---- the pool's surface

def rings_on(L, k):
    """Two slow rings opening over the water as the column falls: {(x, y): lightening}."""
    out = {}
    for start in (33, 39):
        t = (k - start) % FRAMES
        if t > 13:
            continue
        rr = 0.10 + 0.056 * t
        for y in range(GROUND, N):
            for x in range(N):
                r, _ = pool_at(L, x, y)
                if r < WATER and abs(r - rr) < 0.030:
                    out[(x, y)] = 0.34 * (1 - t / 16.0)
    return out


def wisps(L):
    """Steam curling off the pool and the cone: a few soft ribbons, each thickening and thinning once a loop,
    from its foot upward."""
    cells = [(x, y) for y in range(27, 56) for x in range(N)]
    ribbons = [(15, 47, 14, 0.02), (33, 45, 13, 0.46), (46, 47, 15, 0.76), (6, 50, 13, 0.6),
               (L['cx'] + 1, 37, 10, 0.84)]

    def which(x, y):
        best, ph = 0.0, 0.0
        for (cx, foot, h, off) in ribbons:
            u = (foot - y) / h
            if not -0.12 <= u <= 1:
                continue
            c = cx + 2.4 * math.sin(u * 7.0 + cx) + 2.0 * u
            w = 1.5 + 2.0 * u
            a = max(0.0, 1 - (abs(x + 0.5 - c) / w) ** 2) * min(1.0, (1 - u) * 2.2) * min(1.0, (u + 0.2) * 3)
            if a > best:
                best, ph = a, off + 0.25 * u
        return best, ph
    return wk.veil_alpha(FRAMES, cells, lambda x, y: 0.62 * which(x, y)[0], lambda x, y: which(x, y)[1], 0.55)


# ---- composing

def compose(L, art):
    still = {(x, y): sky_at(L, x, y) for y in range(N) for x in range(N)}
    for x in range(N):
        for y in range(int(round(hill_top(x))), HORIZON + 1):
            near = math.exp(-((x - L['sun'][0]) / 9.0) ** 2)
            still[(x, y)] = mix('#6A5C92', '#E29A82', round(near * 4) / 5)
    sx, sy = L['sun']
    for dx in range(-2, 3):
        for dy in range(-2, 3):
            if dx * dx + dy * dy <= 5 and sy + dy < hill_top(sx + dx):
                still[(sx + dx, sy + dy)] = '#FFF9DC'
    still.update(pines(L))
    land = ground(L)
    still.update(land)
    still.update(cone(L))
    front = trunks(L)
    ps, soft = puffs(L), wisps(L)
    water = {(x, y): pool_at(L, x, y)[0] for (x, y) in land}

    frames = []
    for k in range(FRAMES):
        f = dict(still)
        plume = steam(L, ps, k)
        for (x, y), tone in column(L, k).items():
            over = plume.get((x, y))
            side = (x - L['cx']) / L['half']
            if over and over[1] > 0.9 and side > 0.2 and (VENT - y) > 0.45 * L['high']:
                continue                                          # steam rolls over its lee side
            plume[(x, y)] = (WATER_TONES[tone], 1.0)
        for q, c in last_drops(L, k).items():
            plume[q] = (c, 1.0)
        plume = {q: p for q, p in plume.items() if 0 <= q[0] < N and 0 <= q[1] < GROUND + 1 and (art or not near_calm(*q))}
        ring = rings_on(L, k)
        for (x, y), r in water.items():
            if r >= WATER:
                continue
            c = f[(x, y)]
            p = plume.get((x + (y % 3 == 1) - (y % 4 == 2), int(round(GROUND - 1 - (y - GROUND) / 0.52))))
            if p:
                clear = smoothstep((WATER - r) / 0.3)
                broken = 0.64 if y % 2 else 0.50                  # the water breaks it into bars
                c = mix(c, mix(p[0], '#FFE3C0', 0.5), broken * p[1] * (0.15 + 0.85 * clear))
            if (x, y) in ring:
                c = mix(c, '#BFE6F4', ring[(x, y)])
            f[(x, y)] = c
        for q, (c, a) in plume.items():
            f[q] = mix(f[q], c, a)
        for q, a in soft[k].items():
            if not art and near_calm(*q):
                continue
            f[q] = mix(f[q], '#F6E4E4', round(a * 10) / 10)
        f.update(front)
        frames.append(f)
    return frames


# ---- one palette, and no single-frame changes

def fit(all_frames, colours=232):
    """Fit every frame to one palette: k-means over the colours used, the common ones weighing
    more, so both versions and the written scene share them."""
    count = {}
    for f in all_frames:
        for c in f.values():
            count[c] = count.get(c, 0) + 1
    names = sorted(count, key=lambda c: (-count[c], c))
    if len(names) <= colours:
        return
    pts = np.array([rgb(c) for c in names], float)
    w = np.array([count[c] for c in names], float) ** 0.5
    cen = [pts[0]]
    d = ((pts - cen[0]) ** 2).sum(1)
    for _ in range(colours - 1):                                  # farthest first, weighted
        cen.append(pts[int(np.argmax(d * w))])
        d = np.minimum(d, ((pts - cen[-1]) ** 2).sum(1))
    cen = np.array(cen)
    for _ in range(12):
        lab = ((pts[:, None] - cen[None]) ** 2).sum(2).argmin(1)
        for i in range(colours):
            m = lab == i
            if m.any():
                cen[i] = (pts[m] * w[m, None]).sum(0) / w[m].sum()
    lab = ((pts[:, None] - cen[None]) ** 2).sum(2).argmin(1)
    to = {c: hexc(tuple(int(round(v)) for v in cen[i])) for c, i in zip(names, lab)}
    for f in all_frames:
        for q in f:
            f[q] = to[f[q]]


def luma(c):
    r, g, b = rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


def calm(frames, step=10):
    """Where a pixel would turn lighter, darker and lighter again (or the other way) in three
    frames running, by `step` luma or more each time, one of them takes the colour it has a
    frame before or after, or a neighbour's: whichever looks most like the pixels round it, so
    that no stray dot is left. Returns how many it changed."""
    n, held = len(frames), 0

    def alike(k, p, c):
        here = rgb(c)
        near = [frames[k].get((p[0] + i, p[1] + j)) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]
        return sum(sum(abs(a - b) for a, b in zip(here, rgb(q))) < 70 for q in near if q)

    def bad(seq):
        lum = [luma(c) for c in seq]
        turn = [lum[(k + 1) % n] - lum[k] for k in range(n)]
        return [k for k in range(n) if min(abs(turn[(k + i) % n]) for i in range(3)) >= step
                and turn[k] * turn[(k + 1) % n] < 0 and turn[(k + 1) % n] * turn[(k + 2) % n] < 0]
    for p in frames[0]:
        for _ in range(12):
            seq = [f[p] for f in frames]
            now = bad(seq)
            if not now:
                break
            k, best = now[0], None
            for to in range(4):
                a = (k + to) % n
                beside = [frames[a].get((p[0] + i, p[1] + j)) for i, j in ((-1, 0), (1, 0), (0, -1), (0, 1))]
                for c in [seq[(a - 1) % n], seq[(a + 1) % n]] + [q for q in beside if q]:
                    trial = seq[:a] + [c] + seq[a + 1:]
                    score = (-len(bad(trial)), alike(a, p, c) - alike(a, p, seq[a]))
                    if c != seq[a] and (best is None or score > best[0]):
                        best = (score, a, c)
            frames[best[1]][p] = best[2]
            held += 1
    return held


def slow(frames, swing=7.0, gap=3):
    """Hold a pixel through the dip between two peaks of brightness fewer than `gap` frames apart
    (the kit's 2 Hz rule, measured in L* as blink_report() does), and the light between two dips.
    Returns how many it held."""
    n, held = len(frames), 0
    for p in frames[0]:
        seq = [f[p] for f in frames]
        if len(set(seq)) < 3:
            continue
        for _ in range(6):
            light = wk.lightness([np.array([[rgb(c)]]) for c in seq])[:, 0, 0]
            peaks = wk._peaks(light, swing)
            start = int(np.argmin(light))
            near = [a for a, b in zip(peaks, peaks[1:] + [n + peaks[0]] if peaks else []) if 0 < b - a < gap]
            if not near:
                break
            k = (start + near[0] + 1) % n
            seq[k] = frames[k][p] = seq[(k - 1) % n]
            held += 1
    return held


def both():
    out = {False: compose(FACE, False), True: compose(ART, True)}
    fit(out[False] + out[True])
    for art, frames in out.items():
        print('art' if art else 'face', 'pixels held back:', calm(frames), '+', slow(frames))
    return out


FITTED = {}


def paint(v):
    frames = FITTED[v.art]
    for q, c in frames[0].items():                                # the backdrop fills the panel
        v.back.put(*q, wk.C(c))
    if not v.art:
        frames = [{q: c for q, c in f.items() if v.free(*q)} for f in frames]
    wk.press(v, frames, 'eruption', role='anim')


if __name__ == '__main__':
    FITTED.update(both())
    _, problems, code = wk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, text=TEXT,
                                 background={"gradient": [SKY[0][1], SKY[3][1]]},
                                 skies={'before the sun': SKY})
    KEYS = (2, 14, 28, 37)
    wk.review(SLUG, face_keys=KEYS, art_keys=KEYS)
    wk.panel_view(SLUG, 28, 'panel-peak.png')
    wk.crop_view(SLUG, (44, 0, 63, 42), range(17, 41, 3), 'face', scale=6, name='crop-face.png')
    wk.crop_view(SLUG, (8, 0, 63, 42), range(17, 41, 6), 'art', scale=6, name='crop-art.png')
    wk.finish(problems, code)
