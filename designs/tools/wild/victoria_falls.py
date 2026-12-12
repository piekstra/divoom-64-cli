"""victoria-falls: Smoke That Thunders, the last Wild Places design (posted 2027-05-16).

The picture. Mosi-oa-Tunya, Victoria Falls, late in the afternoon, from the wet forest on the
gorge's near lip. The Zambezi comes toward us wide and calm between low palm islands, reaches a
long black basalt edge that crosses the whole panel, and goes over it in curtain after curtain,
tall at the left and smaller toward the far end at the right, with wet rock between them. The
gorge is full of spray, and the spray climbs out of it in soft columns, like smoke. On the
ledge stands one small figure in a red raincoat, well back from the edge.

The loop, 48 frames at 200 ms (9.6 s). The water falls all the time. Once a loop a breath of
wind fills the gorge and the columns swell; the sun catches the spray and the rainbow in it
brightens from a trace to a clear arch over two seconds, holds, and fades. Two birds cross
the gorge beneath it.

How the moving parts are kept calm: the falls are long streaks one close tone brighter than the
water between, moving down 1 px a frame, 16 px apart, so a pixel brightens about every three
seconds; the spray is one smooth field of noise carried upward half a pixel a frame, laid on
in a few held strengths (spray()); the rainbow rises and falls once; and calm() and slow() take out
any change that lasts a single frame.

The face. The falls fill the part below the clock. The spray stays under row 28 except in the two
side columns, where it climbs beside the clock. The art version looks from a little higher: more
river, the columns rising to the top of the panel, and the whole bow.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wild_kit as wk  # noqa: E402
from wild_kit import N, mix, noise, rgb, hexc, smoothstep, vnoise, near_calm  # noqa: E402

SLUG = 'victoria-falls'
FRAMES = 48
SPEED = 200
META = {"title": "Smoke That Thunders", "category": "nature",
        "description": "A mile-wide waterfall pours into its gorge at golden hour, and a rainbow brightens "
                       "in the rising spray. #waterfall #rainbow #pixelart"}

TEXT = wk.TEXT
SKY_FACE = [(0, '#CE7A5E'), (9, '#E59A62'), (18, '#F5B76E'), (26, '#FFD48C'), (31, '#FFE6AE'), (63, '#FFE6AE')]
SKY_ART = [(0, '#B96C62'), (7, '#DB8C5E'), (14, '#F5B76E'), (20, '#FFDF9E'), (63, '#FFE6AE')]

# Each version's lines: the horizon's row; the falls' edge and foot at the panel's left and right;
# the columns of spray as (x at the edge, half-width, the row its top reaches, lean); the bow's
# middle and outer radius.
FACE = dict(loose=0.45, sky=SKY_FACE, horizon=29, lip=(38, 33), foot=(63, 45), bow=(32.0, 63.5, 34.0),
            plumes=[(2.4, 3.9, 3, 0.02), (21.0, 5.0, 27, 0.2), (41.0, 4.5, 27, 0.2), (59.5, 3.6, 4, 0.05)],
            islands=[(19, 32, 7, ((16, 4), (22, 3))), (46, 30, 5, ()), (59, 32, 5, ((57, 7), (61, 5)))],
            birds=((11, 0, 47), (14, 0, 53)))
ART = dict(loose=1.0, sky=SKY_ART, horizon=19, lip=(32, 25), foot=(63, 43), bow=(32.0, 43.0, 32.0),
           plumes=[(8.0, 6.0, -12, 0.10), (28.0, 4.8, -4, 0.14), (47.0, 4.8, -9, 0.10)],
           islands=[(15, 24, 10, ((10, 7), (14, 5), (21, 6))), (35, 20, 5, ()), (51, 22, 7, ((48, 5), (54, 6)))],
           birds=((11, 0, 46), (14, 0, 52)))

# The rock that shows between the curtains: (column, half-width at the edge, half-way down and at
# the foot, where it starts and ends on the way down). Some stand up through the edge with grass on
# them, some only split the water lower down, so no two gaps are alike.
BUTTRESSES = [(10.5, 2.6, 1.4, 3.4, 0.0, 1.0), (2.5, 0.0, 0.6, 2.6, 0.42, 1.0), (21.5, 0.0, 1.2, 4.6, 0.46, 1.0),
              (31.0, 3.8, 2.4, 3.6, 0.0, 1.0), (14.8, 0.9, 0.0, 0.0, 0.0, 0.3), (39.5, 1.2, 0.8, 0.0, 0.0, 0.6),
              (46.5, 2.4, 1.5, 2.2, 0.0, 1.0), (53.0, 0.8, 0.8, 1.4, 0.0, 1.0), (58.5, 1.5, 1.0, 1.5, 0.0, 1.0)]
TRICKLES = [(22, 0.62), (30, 0.10), (33, 0.34), (47, 0.2)]                          # thin water down the rock itself: column, start
WATER = ['#FFFCF2', '#EDF0F2', '#D2DFEA', '#B2C7DC', '#8FAACA']       # sunlit .. shaded
ROCK = ['#15141F', '#221F2E', '#322C3C', '#4A3F49', '#6B574F']
BOW = ['#F0443C', '#FF8A2A', '#FFD62E', '#46C25A', '#2C86E0', '#7A4CCB']
MIST = ['#C3CCE2', '#DDE2EE', '#F6F0EA', '#FFF6E0']


def along(pair, x):
    """A line that runs across the panel into the distance: its row at column x."""
    return pair[0] + (pair[1] - pair[0]) * x / (N - 1)


def lip(L, x):
    return int(round(along(L['lip'], x) + 0.5 * math.sin(x * 0.55)))


# ---- the land above the falls

def river(L):
    """Sky, the far bank, the wide river and its islands."""
    f = {(x, y): wk.stops_colour(L['sky'], y) for y in range(N) for x in range(N)}
    h = L['horizon']
    for x in range(N):
        for y in range(h, N):
            t = (y - h) / (lip(L, x) - h)
            c = mix('#FFE2A4', '#5F95A4', smoothstep(t))            # gold far off, its own blue-green near
            band = vnoise(x * 0.2, y * 1.6, 1.6, 12)
            c = mix(c, '#FFF0C4' if band > 0.62 else '#3F7488' if band < 0.3 else c, 0.5)
            f[(x, y)] = c
        top = h - 1 - (vnoise(x, 0, 5.0, 3) > 0.5 and x % 23 > 4)             # the far bank's trees
        for y in range(top, h):
            f[(x, y)] = '#D39F6E'
    for (cx, y, half, palms) in L['islands']:
        for x in range(cx - half, cx + half + 1):
            u = 1 - abs(x - cx) / (half + 0.5)
            up = int(round(1.0 + 1.6 * u * (0.6 + 0.8 * noise(x // 2, 7, 4))))
            for d in range(up + 1):
                f[(x, y - d)] = '#7C8A48' if d == up else '#3F5C40'
            f[(x, y + 1)] = '#5A6A5E'
        for (px, tall) in palms:
            for d in range(2, tall):
                f[(px, y - d)] = '#54483A'
            t = y - tall
            for dx, dy, c in ((0, 0, '#7F9448'), (-1, 0, '#7F9448'), (1, 0, '#5C7640'), (-2, 1, '#5C7640'),
                              (2, 1, '#4A6438'), (0, -1 if tall > 4 else 0, '#7F9448')):
                f[(px + dx, t + dy)] = c
    return {q: c for q, c in f.items() if 0 <= q[0] < N and 0 <= q[1] < N}


# ---- the falls

def down(x, y, L):
    """How far down the cliff (x, y) is: 0 at the edge, 1 at the foot."""
    return (y - lip(L, x)) / max(1.0, along(L['foot'], x) - along(L['lip'], x))


def rock_shows(x, y, L):
    d = down(x, y, L)
    for i, (cx, top, mid, low, start, end) in enumerate(BUTTRESSES):
        if start <= d <= end:
            half = top + (mid - top) * d * 2 if d < 0.5 else mid + (low - mid) * (d - 0.5) * 2
            half += 1.5 * (vnoise(i * 9 + (x > cx) * 4, y, 2.6, 8) - 0.5)       # broken sides
            if half > 0.3 and abs(x - cx) <= half:
                return not any(x == tx and d > at for (tx, at) in TRICKLES)
    return False


def rock_at(x, y, L):
    """Wet basalt: upright columns with broken ledges, a little warm light on each ledge."""
    c = 1 + (noise(x, 2, 6) > 0.5)
    ledge = (y + int(5 * noise(x // 3, 5, 5))) % 6
    if ledge == 0:
        c += 2
    elif ledge == 1:
        c = 0
    if y - lip(L, x) < 2:
        c += 1
    col = ROCK[min(4, c)]
    return mix(col, '#3F6A3C', 0.55) if noise(x // 2, y // 3, 14) > 0.72 else col


def falls(L):
    """(still, streaks): the cliff with its water's still tones, and for each water pixel what is
    needed to move its streaks."""
    still, water = {}, {}
    rock = {(x, y) for x in range(-2, N + 2) for y in range(lip(L, x), N + 2) if rock_shows(x, y, L)}
    for _ in range(2):                                           # no stray single pixels of either
        def round_it(q):
            return sum((q[0] + i, q[1] + j) in rock for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j)
        lone = {q for q in rock if round_it(q) < 3}
        hole = {(x, y) for x in range(N) for y in range(lip(L, x), N) if (x, y) not in rock and round_it((x, y)) > 5}
        rock = (rock - lone) | hole
    for x in range(N):
        top = lip(L, x)
        dry = (x, top) in rock
        crown = 1 + (noise(x, 4, 2) > 0.5) if dry else 0
        for y in range(top - crown, N):
            if y < top:
                still[(x, y)] = '#8A9A48' if y == top - crown else '#4C6238'
            elif (x, y) in rock:
                still[(x, y)] = rock_at(x, y, L)
            elif y == top:
                still[(x, y)] = '#FFF6D8'                        # the river's bright edge as it bends
            elif y == top + 1:
                still[(x, y)] = '#A4D0CC'                        # and the clear green water under it
            else:
                side = (x - 1, y) in rock or (x + 1, y) in rock
                tone = 0.1 + 2.6 * vnoise(x, y * 0.10, 1.5, 31) + (0.7 if side else 0)
                off = int(26 * vnoise(x, 3, 2.4, 17) + 3 * (x % 2))
                water[(x, y)] = (min(3, int(tone)), off, 0.30 if down(x, y, L) < 0.22 else 0.15 if down(x, y, L) < 0.42 else 0)
    return still, water


def water_tone(tone, off, sun, y, k):
    """A falling streak: 8 px one tone brighter in every 16, moving down 1 px a frame. The low sun
    warms the top of the falls."""
    return mix(WATER[tone if (y - k + off) % 16 < 8 else tone + 1], '#FFE2A6', sun)


# ---- spray and rainbow

def breath(k, start=10, full=21, hold=33, end=46):
    """The wind's one swell a loop: 0 at rest, 1 while it holds."""
    return smoothstep((k - start) / (full - start)) * (1 - smoothstep((k - hold) / (end - hold)))


def loop_noise(x, y, per, sx, sy, seed):
    """Smooth noise that repeats every `per` rows, so carrying it `per` rows up closes the loop."""
    m = int(round(per / sy))
    fx, fy = x / sx, y / sy
    x0, y0 = math.floor(fx), math.floor(fy)
    tx, ty = smoothstep(fx - x0), smoothstep(fy - y0)
    a, b = noise(x0, y0 % m, seed), noise(x0 + 1, y0 % m, seed)
    c, d = noise(x0, (y0 + 1) % m, seed), noise(x0 + 1, (y0 + 1) % m, seed)
    return (a + (b - a) * tx) * (1 - ty) + (c + (d - c) * tx) * ty


def spray(L, k, art):
    """The spray in frame k, {(x, y): (strength, colour)}: thick in the bottom of the gorge, thinner
    up the falls, and rising past their edge in columns that widen, waver and thin like smoke, cream
    toward the sun and lilac away from it."""
    w = breath(k)
    out = {}
    for y in range(N):
        for x in range(N):
            if not art and near_calm(x, y):
                continue
            edge, foot = along(L['lip'], x), along(L['foot'], x)
            n1 = loop_noise(x, y + 0.5 * k, 24, 5.0, 6.0, 41)
            n2 = loop_noise(x, y + 0.5 * k, 24, 3.0, 4.0, 43)
            rough = 0.6 * n1 + 0.4 * n2
            d = (y - edge) / (foot - edge)                       # 0 at the edge, 1 at the foot
            a = smoothstep((d - 0.66 + 0.16 * w + 0.5 * (0.5 - rough)) / 0.42)
            c = mix(MIST[0], MIST[2], smoothstep(1.25 - d + 0.5 * (rough - 0.5)))
            for (px, half, top, lean) in L['plumes']:
                up = (foot - y) / (foot - top)                  # 0 at the foot, 1 at its top
                if not 0 <= up <= 1:
                    continue
                free = smoothstep((edge - y) / 14.0)            # above the edge the air takes it
                cx = px + lean * (edge - y) + free * L['loose'] * 2.6 * math.sin(y * 0.24 + 0.8 * px)
                wide = half * (0.75 + 0.7 * free * up) * (0.78 + 0.34 * w)
                u = (x + 0.5 - cx) / wide
                s = 1.7 * (1 - u * u) - (0.3 + 1.1 * free) * (1 - rough) * L['loose'] - 0.1
                s = max(0.0, min(1.0, s)) * (1 - up ** 3) * (0.58 + 0.38 * w)
                s *= 1 if d < 0 else 1 - 0.6 * smoothstep(d * 4)
                if s > a:
                    a, c = s, mix(MIST[3], MIST[1], smoothstep(0.55 + 0.45 * u + 0.9 * (0.5 - rough)))
            a = round(min(0.94, a) * 10) / 10
            if a > 0.15:
                out[(x, y)] = (a, c)
    return out


def rainbow(L, art):
    """The bow: {(x, y): (colour, weight)}, six bands, red outside, melting into the spray at its feet."""
    cx, cy, r = L['bow']
    out = {}
    for y in range(N):
        for x in range(N):
            if not art and near_calm(x, y):
                continue
            d = r - math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            if 0 <= d < 6:
                edge, foot = along(L['lip'], x), along(L['foot'], x)
                out[(x, y)] = (BOW[int(d)], 1 - smoothstep((y - edge - 0.55 * (foot - edge)) / (0.4 * (foot - edge))))
    return {q: p for q, p in out.items() if p[1] > 0.05}


# ---- the near side

FIGURE = ['.hh.', '.hR.', 'hrrR', 'rRrR', 'rRrR', 'rrrR', '.k.k', '.k.k']


def near_side(L):
    """The gorge's near lip: a wet ledge, the rainforest closing it at the right, leaves in front."""
    f = {}

    def edge(x):
        return 61.5 - 0.22 * (x - 10) + 0.8 * math.sin(x * 0.7)
    for x in range(8, N):
        t = int(round(edge(x)))
        for y in range(t, N):
            sheen = vnoise(x * 0.35, y * 1.5, 1.6, 23)
            f[(x, y)] = ('#B79C84' if y == t else '#E8C08C' if sheen > 0.72 else '#8C7A78' if sheen > 0.5
                         else '#5E5462' if sheen > 0.28 else '#3E384A')       # wet rock, holding the sky
    crowns = [(62, 46, 7), (52, 52, 5), (60, 55, 6), (48, 58, 5), (55, 60, 5), (63, 62, 6), (47, 65, 5),
              (56, 66, 5), (13, 65, 5), (21, 66, 4)]
    for j, (cx, cy, r) in enumerate(crowns):
        for y in range(cy - r, N):
            for x in range(cx - r - 1, cx + r + 2):
                dx, dy = (x - cx) / (r + 0.3), (y - cy) / (r * 0.8)
                under = dy > 0
                q = dx * dx + (dy * 0.5 if under else dy) ** 2 + 0.45 * (noise(x // 2, y, j) - 0.5)
                if q < 1:
                    lit = 0.50 - 0.42 * dx - 0.75 * dy + 1.1 * (vnoise(x, y * 1.3, 1.9, j + 5) - 0.5)
                    step = 1 if lit < 0.05 else 3 if lit < 0.42 else 5 if lit < 0.85 else 7 if lit < 1.25 else 8
                    c = wk.hexof('wp_jungle', step)
                    f[(x, y)] = mix(c, '#F2C45A', 0.28) if step > 6 else c
    for (cx, cy) in ((57, 42), (47, 55)):                         # two tree ferns standing over the crowns
        wk.sprite(f, cx - 4, cy - 2, ['..ll.ll..', '.lmmlmml.', 'lm..m..ml', 'm...d...m', '....d....'],
                  {'l': '#8CBA54', 'm': '#357F3A', 'd': '#12402A'})
    wk.sprite(f, 34, 51, FIGURE, {'h': '#FF6A48', 'r': '#EE3630', 'R': '#A81C2C', 'k': '#1C1A2A'})
    return {q: c for q, c in f.items() if 0 <= q[0] < N and 0 <= q[1] < N}


def birds(L, k):
    """Two birds rising across the gorge, 2 px a frame and a row up every second frame, so that a
    wing never passes where the other has just been."""
    out = []
    for i, (start, x0, y0) in enumerate(L['birds']):
        t = k - start
        if 0 <= t < 34:
            x, y = x0 - 4 + 2 * t, y0 - t // 2
            wing = 0 if (t // 6) % 2 == 0 else 1
            out += [(x + i, y + wing) for i in (0, 1, 3, 4)] + [(x + 2, y + 1 - wing)]
    return [q for q in out if 0 <= q[0] < N]


# ---- composing

def compose(L, art):
    ground = river(L)
    still, water = falls(L)
    ground.update(still)
    front, bow = near_side(L), rainbow(L, art)
    frames = []
    for k in range(FRAMES):
        f = dict(ground)
        for (x, y), (tone, off, sun) in water.items():
            f[(x, y)] = water_tone(tone, off, sun, y, k)
        for q, (a, c) in spray(L, k, art).items():
            f[q] = mix(f[q], c, a)
        glow = 0.12 + 0.54 * round(10 * breath(k, 15, 25, 35, 46)) / 10
        for q, (c, w) in bow.items():
            f[q] = mix(f[q], c, glow * round(5 * w) / 5)
        for q in birds(L, k):
            f[q] = '#3A3048'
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
    wk.press(v, frames, 'falls', role='anim')


if __name__ == '__main__':
    FITTED.update(both())
    _, problems, code = wk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, text=TEXT,
                                 background={"gradient": [SKY_FACE[0][1], SKY_FACE[3][1]]},
                                 skies={'late gold': SKY_FACE})
    KEYS = (2, 18, 29, 41)
    wk.review(SLUG, face_keys=KEYS, art_keys=KEYS)
    wk.panel_view(SLUG, 29, 'panel-peak.png')
    wk.crop_view(SLUG, (0, 28, 31, 63), range(0, 12, 2), 'face', scale=6, name='crop-face.png')
    wk.crop_view(SLUG, (0, 0, 63, 45), range(12, 36, 6), 'art', scale=6, name='crop-art.png')
    wk.finish(problems, code)
