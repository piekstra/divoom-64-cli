"""slot-canyon: Slot Canyon, a design of Wild Places (2027-04-10).

The picture. We stand on the sandy floor of a winding slot canyon. Sandstone walls flow in
and out on both sides like folded cloth, one fold behind another, with fine layered lines
that follow each curve: deep plum and maroon in the near shadows, rust and coral further in,
glowing orange and peach where light bounces between the walls. One broad, soft shaft of
gold falls from the narrow gap above and lands on the rippled pale sand, which glows; a
second, fainter shaft stands further back. A lizard basks on a smooth boulder in front.

The loop, 48 frames at 200 ms (9.6 s), one story with quiet before and after. The sun clears
the rim: the shaft strengthens slowly, holds and fades back, and the sand and the walls
beside it warm with it (strength(): one rise and one fall at each pixel). Fine dust drifts
down through the shaft, each mote brightening and fading once (motes(), checked with
wild_kit.spacing_problems). While the light holds, a thin ribbon of sand trickles off a
ledge, catches the light and stops. Nothing else moves.

The face. A great fold of shaded wall hangs across the top, evenly dark behind the clock and
date (so the text here is pale), and the slot runs down its right side and opens out below
it. The shaft falls from the gap in the top right corner, passes behind the fold and comes
out under it, whole, to the sand. The art version opens the top: the strip of sky winds
between the walls and the shaft falls the panel's whole height.

How a wall is drawn. Each fold is a smooth outline; inside it, distance to that outline gives
both the rounded shading and the layered lines, so the lines run along every curve. Its
tone is a still part plus a part that the shaft lights, as a step on the wp_slot ramp.
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wild_kit as wk  # noqa: E402
from wild_kit import N, mix, smooth, shade, smoothstep, vnoise  # noqa: E402

SLUG = 'slot-canyon'
FRAMES = 48
SPEED = 200
META = {"title": "Slot Canyon", "category": "nature",
        "description": "A shaft of golden light falls through a red sandstone slot canyon onto rippled "
                       "sand, dust drifting in it. #canyon #desert #pixelart"}

wk.register_ramps({
    # canyon sandstone by bounced light: plum, maroon, rust, coral, orange, peach
    'wp_slot': wk.make_ramp(['#1C0E26', '#35142F', '#5E1C32', '#92302E', '#C64E34', '#EE7E42', '#FFB46C',
                             '#FFDCA4'], steps=15),
    # the floor's pale sand: mauve in the shade, cream in the light
    'wp_slotsand': wk.make_ramp(['#3E2038', '#6E3A44', '#A8644E', '#DC9C68', '#FFD896', '#FFF6D2'], steps=15),
})

# The clock and date on dark rock: warm pale, not the series' dark pair, which is for light skies.
TEXT = ('#FFEBCB', '#F7B27A')
WALL = '#2A1129'            # the shaded fold behind them
BEAM = '#FFB648'              # the shaft's gold, and its paler heart when it is strongest
BEAM_HEART = '#FFE18A'
BEAM_FAR = '#FF9A48'
MOTE = '#FFFDEC'
SKY = [(0, '#CFE6F4'), (14, '#FFF0CC')]
PAD = 44                    # how far past the panel an outline is followed


# ---- outlines

def curve(points, t):
    """A smooth curve through (t, value) points (Catmull-Rom), level past its ends."""
    if t <= points[0][0]:
        return points[0][1]
    for i in range(len(points) - 1):
        (t0, a), (t1, b) = points[i], points[i + 1]
        if t <= t1:
            u = (t - t0) / (t1 - t0)
            before = points[i - 1] if i else (2 * t0 - t1, a)
            after = points[i + 2] if i + 2 < len(points) else (2 * t1 - t0, b)
            ma = (b - before[1]) / (t1 - before[0]) * (t1 - t0)
            mb = (after[1] - a) / (after[0] - t0) * (t1 - t0)
            return ((2 * u**3 - 3 * u**2 + 1) * a + (u**3 - 2 * u**2 + u) * ma
                    + (3 * u**2 - 2 * u**3) * b + (u**3 - u**2) * mb)
    return points[-1][1]


def inside(shape, x, y):
    """Is (x, y) in a fold: 'L' left of its edge, 'R' right of it, or 'hang', the face's great
    fold, above its lip and left of the slot."""
    kind, pts = shape['kind'], shape['edge']
    if kind == 'L':
        return x + 0.5 < curve(pts, y)
    if kind == 'R':
        return x + 0.5 > curve(pts, y)
    return x + 0.5 < curve(shape['side'], y) and y + 0.5 < curve(pts, x)


def depth_in(shape):
    """Each panel pixel's distance into the fold from its outline, 0 outside it."""
    size = N + 2 * PAD
    m = np.array([[inside(shape, x - PAD, y - PAD) for x in range(size)] for y in range(size)])
    edge = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    edge[[0, -1], :] = edge[:, [0, -1]] = False
    ey, ex = np.nonzero(edge)
    out = np.zeros((N, N))
    for y in range(N):
        for x in range(N):
            if m[y + PAD, x + PAD]:
                out[y, x] = 0.5 + math.sqrt(((ey - y - PAD) ** 2 + (ex - x - PAD) ** 2).min())
    return out


# ---- the layouts. Folds run far to near; foot: the row where the wall meets the sand; tone:
# its step in the resting light; warm: how many steps the shaft adds at its edge; reach: how
# far in from the edge the light gets.

ART = dict(
    back=dict(tone=3.4, warm=1.5, foot=49),
    far_folds=[
        dict(kind='L', edge=[(-30, 28), (0, 34), (9, 35), (20, 25), (32, 18), (43, 23), (54, 20)],
             foot=53, tone=5.0, warm=4.6, reach=8, seed=3),
        dict(kind='R', edge=[(-30, 46), (0, 41), (9, 46), (21, 47), (33, 53), (44, 47), (54, 50)],
             foot=53, tone=5.4, warm=4.4, reach=8, seed=5),
    ],
    near_folds=[
        dict(kind='L', edge=[(-30, 24), (0, 21), (12, 24), (25, 13), (37, 11), (49, 16), (60, 11), (80, 10)],
             foot=59, tone=3.3, warm=3.4, reach=7, seed=7),
        dict(kind='R', edge=[(-30, 52), (0, 56), (13, 52), (27, 58), (39, 58), (50, 53), (60, 57), (80, 60)],
             foot=59, tone=3.2, warm=3.2, reach=7, seed=9),
        dict(kind='L', edge=[(-30, 4), (0, 11), (14, 13), (28, 4), (41, 3), (53, 7), (64, 5), (90, 4)],
             foot=90, tone=1.2, warm=1.6, reach=5, seed=11),
        dict(kind='R', edge=[(-30, 66), (0, 63), (16, 60), (30, 64), (43, 63), (55, 59), (66, 60), (90, 62)],
             foot=90, tone=1.2, warm=1.6, reach=5, seed=13),
    ],
    beam=dict(top=(40.0, 3.4), bottom=(29.5, 9.5), land=57),
    far_beam=dict(top=(45.0, 1.2), bottom=(43.0, 2.6), land=50),
    sky=11,
    ledge=(26, 19, 54),
)

FACE = dict(
    back=dict(tone=3.4, warm=1.5, foot=49),
    far_folds=[
        dict(kind='L', edge=[(-30, 26), (14, 30), (28, 23), (36, 17), (44, 22), (54, 19)],
             foot=53, tone=5.0, warm=4.6, reach=8, seed=3),
        dict(kind='R', edge=[(-30, 64), (0, 62), (12, 65), (26, 58), (38, 55), (46, 51), (54, 53)],
             foot=53, tone=5.4, warm=4.4, reach=8, seed=5),
    ],
    near_folds=[
        dict(kind='L', edge=[(-30, 10), (25, 12), (37, 10), (49, 15), (60, 10), (80, 10)],
             foot=59, tone=3.3, warm=3.4, reach=7, seed=7),
        dict(kind='R', edge=[(-30, 70), (14, 68), (27, 64), (39, 62), (50, 57), (60, 60), (80, 62)],
             foot=59, tone=3.2, warm=3.2, reach=7, seed=9),
        dict(kind='hang', side=[(-30, 62), (0, 59), (9, 55.6), (18, 57.6), (27, 55.6), (34, 55)],
             edge=[(-30, 90), (-2, 62), (4, 45), (12, 36), (24, 32), (38, 31), (48, 30), (55, 27.4), (60, 24)],
             foot=90, tone=1.5, warm=5.5, reach=2.6, seed=11),
    ],
    beam=dict(top=(62.0, 3.6), bottom=(31.0, 9.0), land=57),
    far_beam=dict(top=(62.0, 1.2), bottom=(45.0, 2.6), land=50),
    sky=9,
    ledge=(22, 33, 55),
)


# ---- light

def strength(k):
    """The shaft's strength at frame k, 0 (resting) .. 1: quiet, a slow rise as the sun clears
    the rim, a hold, a slow fall, quiet."""
    return smoothstep((k - 6) / 14.0) * (1 - smoothstep((k - 30) / 14.0))


def beam_alpha(B, x, y):
    """How much of a shaft's light stands at (x, y), 0..1: full at its heart, soft at its edges,
    a few still rays along it, ending in the round of light on the sand."""
    u = (y + 0.5) / B['land']
    cx = B['top'][0] + (B['bottom'][0] - B['top'][0]) * u
    half = B['top'][1] + (B['bottom'][1] - B['top'][1]) * min(1.0, u)
    d = (x + 0.5 - cx) / half
    if abs(d) >= 1.15:
        return 0.0
    a = smoothstep((1.15 - abs(d)) / 0.5)
    if y > B['land']:
        drop = (y - B['land']) / (0.4 * half * math.sqrt(max(0.02, 1 - min(1, d * d))))
        a *= 1 - smoothstep(drop)
    rays = 0.82 + 0.18 * smooth(d * 5.0 + 20, 41, 1.3)
    return a * rays


def pool_alpha(B, x, y):
    """The light on the sand where the shaft lands: a soft ellipse, 0..1."""
    cx, half = B['bottom']
    d = math.hypot((x + 0.5 - cx) / (half * 1.35), (y + 0.5 - B['land']) / (half * 0.42))
    return smoothstep((1.25 - d) / 0.7)


# ---- rock and sand: (still step, steps the shaft adds) for each pixel

def rock(F, d, x, y, lit):
    """A fold's tone `d` px in from its edge: a bright lip, rounding away into shade through
    broad soft swells, with fine layered lines along the curve. lit: how near the shaft is."""
    seed = F['seed']
    lip = math.exp(-d / F['reach'])
    warp = 2.2 * smooth(y * 0.6 + 50, seed, 7.0) + 0.10 * y
    swell = math.sin(2 * math.pi * (d + 1.5 * warp) / 9.0)
    line = math.sin(2 * math.pi * (d * 0.9 + warp) / 3.1)
    cut = -0.85 if line < -0.45 else 0.25 if line > 0.7 else 0.0
    step = F['tone'] + 2.1 * lip + 0.75 * swell * (0.4 + lip) + cut * (0.5 + 0.7 * lip)
    step -= 1.0 * smoothstep((y - F['foot'] + 5) / 6.0)              # the foot of the wall, in shade
    return step, F['warm'] * (0.25 + 0.75 * lip) * lit


def back_rock(L, x, y):
    """The wall at the canyon's turn, behind the shaft: deep maroon, its layers sweeping across."""
    F = L['back']
    warp = 5.0 * smooth(x * 1.0 + 9, 23, 13.0) + 0.16 * x
    line = math.sin(2 * math.pi * (y + warp) / 4.2)
    swell = math.sin(2 * math.pi * (y * 0.5 + warp * 1.6) / 13.0)
    return F['tone'] + 0.8 * swell + (-0.7 if line < -0.5 else 0.3 if line > 0.75 else 0), F['warm'] * 0.6


def sand(L, x, y):
    """The floor: pale sand in ripples that widen toward us, shaded at the walls."""
    t = (y - 46) / 18.0
    wav = y + 1.4 * math.sin(x * 0.16 + 0.6) + 0.7 * math.sin(x * 0.37 + y * 0.2)
    crest = math.sin(2 * math.pi * 3.2 * math.log(max(1.0, wav - 38)))
    step = 5.2 + 0.8 * t + (0.8 if crest > 0.3 else -1.5 if crest < -0.45 else 0)
    cx = L['beam']['bottom'][0]
    side = abs(x + 0.5 - cx) / 32.0
    step -= 2.4 * smoothstep(side * 1.15)
    if 40 <= x <= 57 and 51 <= y <= 57:
        step = max(step, 5.0)                     # no dark ripple behind the lizard
    return step, 1.5 * max(0.0, 1 - side)


# ---- dust and the trickle

def motes(v, L, beam, seed, count):
    """Fine dust falling slowly through the shaft: each mote drifts down at sub-pixel places,
    brightening and fading once in its life. A mote that would light a pixel within 5 frames
    of another is left out. Returns n frames of {(x, y): 0..1}."""
    n = v.n
    rnd = random.Random(seed)
    B = L['beam']
    frames = [dict() for _ in range(n)]
    lit = {}
    kept = tries = 0
    while kept < count and tries < 4000:
        tries += 1
        y0 = rnd.uniform(2 if v.art else 4, B['land'] - 9)
        u = y0 / B['land']
        cx = B['top'][0] + (B['bottom'][0] - B['top'][0]) * u
        half = B['top'][1] + (B['bottom'][1] - B['top'][1]) * u
        x0 = cx + rnd.uniform(-0.85, 0.85) * half
        vy, vx = rnd.uniform(0.16, 0.3), rnd.uniform(-0.05, 0.03)
        start, life, size = rnd.randrange(n), rnd.randint(22, 32), rnd.choice([0.75, 0.9, 1.0])
        mine = [dict() for _ in range(n)]
        for i in range(life):
            env = smoothstep(min(1.0, (i + 1) / 7.0, (life - i) / 7.0)) * size
            px, py = x0 + vx * i, y0 + vy * i
            ix, iy = math.floor(px), math.floor(py)
            fx, fy = smoothstep(px - ix), smoothstep(py - iy)
            for qx, qy, w in ((ix, iy, (1 - fx) * (1 - fy)), (ix + 1, iy, fx * (1 - fy)),
                              (ix, iy + 1, (1 - fx) * fy), (ix + 1, iy + 1, fx * fy)):
                if w * env > 0.12 and beam.get((qx, qy), 0) > 0.3:
                    mine[(start + i) % n][(qx, qy)] = w * env
        if not any(mine):
            continue
        trial = {q: dict(f) for q, f in lit.items()}
        for k, f in enumerate(mine):
            for q, a in f.items():
                trial.setdefault(q, {})[k] = a if k not in trial.get(q, {}) else 9.0 - a
        touched = {q for f in mine for q in f}
        if any(k in lit.get(q, {}) for k, f in enumerate(mine) for q in f) or \
                wk.spacing_problems({q: trial[q] for q in touched}, n, gap=6):
            continue
        lit = trial
        for k, f in enumerate(mine):
            frames[k].update(f)
        kept += 1
    print(f"{'art' if v.art else 'face'} dust: {kept} motes, spacing {wk.spacing_problems(lit, n, gap=6) or 'clean'}")
    return frames


def trickle(L, n):
    """Sand running off a ledge once: its head falls, it runs, and its tail falls after it, so
    each pixel lights once and clears once. Returns n frames of {(x, y): 0..1}."""
    x, top, foot = L['ledge']
    out = []
    for k in range(n):
        f = {}
        for y in range(top, foot + 1):
            t = math.sqrt((y - top) * 1.4)                     # it falls faster as it goes
            a = smoothstep((k - 17 - t) / 3.0) * (1 - smoothstep((k - 29 - t) / 4.0))
            if a > 0.02:
                f[(x, y)] = a * (0.48 + 0.34 * wk.noise(x, y // 2, 31))
                if y >= foot - 1:                              # and scattering on the sand
                    f[(x - 1, y)] = f[(x + 1, y)] = 0.5 * a
        out.append(f)
    return out


# ---- the boulder and the lizard

BOULDER = ["...bbbbbbbbbb...",
           ".bbbbbbbbbbbbbb.",
           "bbbbbbbbbbbbbbbb",
           "bbbbbbbbbbbbbbbb",
           "bbbbbbbbbbbbbbbb",
           "bbbbbbbbbbbbbbbb"]
# chest raised to the light, its long tail trailing down the stone: h its sunlit back, k the rest
LIZARD = [".kkh.............",
          "kkkkh............",
          "...kkhhh.........",
          "...k.kkkkhh......",
          "..kk..kk.kkkkk...",
          ".............kkk.",
          "...............kk"]


def rounded(x):
    """A step held to half steps: the rock's clean bands, small enough to change gently."""
    return math.floor(x * 2 + 0.5) / 2


def paint(v):
    L, n = (ART if v.art else FACE), v.n
    B, FB = L['beam'], L['far_beam']
    ground = {}                                   # (x, y): (ramp, still step, added steps)
    lip = {}                                      # 1 at a fold's edge, falling to 0 inside it
    order = {}                                    # how near what stands at (x, y) is: 0 back, 1 far fold, 2 near
    for y in range(N):
        for x in range(N):
            if y >= L['back']['foot']:
                ground[(x, y)] = ('wp_slotsand',) + sand(L, x, y)
            else:
                still, add = back_rock(L, x, y)
                behind = min(1.0, 1.3 * beam_alpha(B, x, y))        # the shaft's haze hides its layers
                ground[(x, y)] = ('wp_slot', still + (L['back']['tone'] + 1.6 - still) * behind, add)
            order[(x, y)] = 0
    for rank, folds in ((1, L['far_folds']), (2, L['near_folds'])):
        for F in folds:
            dep = depth_in(F)
            for y in range(N):
                for x in range(N):
                    foot = F['foot'] - 1.5 * math.exp(-dep[y, x] / 3.0)
                    if dep[y, x] <= 0 or y >= foot:
                        continue
                    cx = B['top'][0] + (B['bottom'][0] - B['top'][0]) * y / B['land']
                    lit = 0.35 + 0.65 * math.exp(-max(0.0, abs(x - cx) - 8) / 14.0)
                    ground[(x, y)] = ('wp_slot',) + rock(F, dep[y, x], x, y, lit)
                    order[(x, y)] = 3 if F['kind'] == 'hang' else rank
                    lip[(x, y)] = math.exp(-(dep[y, x] - 0.5) / 3.0)

    sky = {q for q, r in order.items() if r == 0 and q[1] < L['sky'] - 1.2 * abs(
        q[0] + 0.5 - (B['top'][0] + 1)) * 0.5}
    beam = {q: beam_alpha(B, *q) for q, r in order.items() if r < 2 and q not in sky}
    far = {q: beam_alpha(FB, *q) for q, r in order.items() if r < 1 and q not in sky}
    pool = {q: pool_alpha(B, *q) for q, g in ground.items() if g[0] == 'wp_slotsand'}
    dust = motes(v, L, beam, 5 if v.art else 8, 20 if v.art else 18)
    fall = trickle(L, n)

    # the boulder, rounded and lit from the shaft's side, and the lizard on it
    bx, by = 42, 58
    stone, liz = {}, {}
    for j, row in enumerate(BOULDER):
        for i, ch in enumerate(row):
            if ch == 'b':
                top = j == 0 or BOULDER[j - 1][i] != 'b'
                turn = (i / 14.0) * 0.6 + (j / 5.0) * 0.7               # how far it has turned from the light
                stone[(bx + i, by + j)] = 7.4 - 4.2 * turn + 0.9 * top, 3.4 * max(0.0, 1 - turn)
    for j, row in enumerate(LIZARD):
        for i, ch in enumerate(row):
            if ch in 'hk':
                liz[(bx + i, by - 5 + j)] = ch

    frames = []
    for k in range(n):
        s = strength(k)
        f = {}
        for q, (ramp, still, add) in ground.items():
            x, y = q
            if q in sky:
                f[q] = wk.stops_colour(SKY, y)
                continue
            step = still + add * s
            if ramp == 'wp_slotsand':
                step += pool[q] * (2.8 + 3.8 * s)
            if order[q] == 3:                     # the great fold: faint layers, its lip alone lit
                clear = min(1.0, (y - 26.5) / 3.0) if 8 <= x <= 54 else 1.0     # easing in below the clock
                step = still + (0 if wk.near_calm(x, y) else add * s * max(0.0, clear))
                f[q] = mix(WALL, shade('wp_slot', rounded(step)), 0.42 + 0.58 * lip[q])
                continue
            c = shade(ramp, rounded(step))
            a = far.get(q, 0) * (0.22 + 0.26 * s)
            if a > 0.02:
                c = mix(c, BEAM_FAR, a)
            b = beam.get(q, 0) * (0.42 + 0.44 * s)
            if b > 0.02:
                heart = max(0.0, 2 * beam[q] - 0.9) * (0.25 + 0.65 * s) + 0.5 * math.exp(-y / 9.0)
                c = mix(c, mix(BEAM, BEAM_HEART, min(1.0, heart)), b)
            f[q] = c
        for q, a in fall[k].items():                  # brighter where it falls through the shaft
            f[q] = mix(f[q], '#FFD894' if beam.get(q, 0) < 0.3 else '#FFF6D8', a)
        for q, a in dust[k].items():
            f[q] = mix(f[q], MOTE, a * (0.4 + 0.55 * s))
        for (x, y), (st, add) in stone.items():
            if y < N:
                f[(x, y)] = shade('wp_slot', rounded(st + add * s))
        for q, ch in liz.items():
            f[q] = mix('#3A1A2C', '#7A3228', s) if ch == 'h' else '#24102A'
        frames.append(f)
    for (x, y), c in frames[0].items():           # the backdrop fills the panel: on the face it is the
        v.back.put(x, y, wk.C(c))                 # still wall behind the clock and date
    if not v.art:
        frames = [{q: c for q, c in f.items() if v.free(*q)} for f in frames]
    wk.press(v, frames, 'light', role='anim')


if __name__ == '__main__':
    # build() checks the text on the series' skies; here it stands on the shaded wall instead
    wk.SKIES.clear()
    wk.SKIES['the shaded wall'] = [(0, WALL), (63, WALL)]
    _, problems, code = wk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, text=TEXT,
                                  background={"gradient": [WALL, WALL]})
    KEYS = (0, 13, 25, 37)
    wk.review(SLUG, face_keys=KEYS, art_keys=KEYS)
    wk.panel_view(SLUG, 25, 'panel-peak.png')
    wk.crop_view(SLUG, (10, 26, 63, 63), range(16, 36, 4), 'face', scale=6, name='crop-face.png')
    wk.crop_view(SLUG, (12, 22, 56, 63), range(16, 36, 4), 'art', scale=6, name='crop-art.png')
    wk.finish(problems, code)
