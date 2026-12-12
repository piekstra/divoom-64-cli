"""ryogoku-fireworks: Fireworks at Ryogoku, the sixth print of Artists I: The Floating World.

After Utagawa Hiroshige, Fireworks at Ryogoku (1858), drawn by us from the print's
composition: never copied, traced or downsampled from a scan or a photograph.

The picture. A summer night over the Sumida. The sky is near black at the top, deepening
through Prussian blue to a smoky grey-blue low down, where the evening's smoke hangs over
the river (the print's bokashi). Along the horizon runs the far bank, a low dark block of
storehouses and trees with a few dim windows. In front of it the long wooden bridge crosses
the whole picture in a gentle arch, dark brown against the pale water: a deck with a lit
upper edge, a railing lined with the crowd in clumps (a dark head over a muted robe, a pixel
or two each), a few paper lanterns among them, and piers every few columns standing in the
water with their reflections broken below. On the dark river in front float a large roofed
pleasure boat with lit paper screens, its guests' heads behind them and lanterns at the
eave's ends, and two small open boats, each with a boatman and a lantern on a pole; every
lantern lays a short broken reflection on the water. Flat areas only: no grain, no
dithering.

The loop, 20 frames at 200 ms (4 s), calm and seamless. One great firework blooms high in
the sky, a chrysanthemum: an outer ring of spokes, an inner ring on the angles between them
and a small core, all opening at one pace so a pixel at any radius is crossed by every
spark at the same moment. It brightens slowly over about four frames as it spreads (no
flash), holds, then fades gently over about ten; the sparks thrown sideways and downward
droop as they fade, those thrown upward hang where they stop, so no spark falls back along
its own path. Each spark is a one-pixel box at its sub-pixel place, lighting each pixel by
how much of it it covers and leaving a fading trail; a pixel shows the most any spark gives
it, in four levels, keeps one colour while lit (pale gold early, amber and ember later; a
dim spark deepens toward orange, never grey) and brightens once and fades once: the
generator refuses a loop where any pixel peaks twice within five frames. Its light falls on
the water below it as still broken dashes that brighten and fade with the whole bloom. Then
two or three frames of quiet night before it opens again. The lanterns glow steadily.
Nothing else moves.

The face. The clock sits on the night's calm dark band over x 12-52, y 4-24. The bank, the
bridge and the boats sit lower, and the firework is smaller and opens low on the right,
below row 28 (its top sparks fade in over rows 28-30), behind the far bank, so nothing
moves near the clock.

The art version is the whole composition: the firework high and central over the bridge,
the bridge higher in the picture and the boats on the river below it.
"""
import json
import math
import os
import random
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import woodblock_kit as wk  # noqa: E402
from woodblock_kit import N, mix, near_calm, stops_colour, noise  # noqa: E402

SLUG = 'ryogoku-fireworks'
FRAMES = 20
SPEED = 200
META = {"title": "Fireworks at Ryōgoku", "category": "creative",
        "description": "After Utagawa Hiroshige, Fireworks at Ryōgoku (1858). One great golden "
                       "firework opens slowly over the long bridge and droops away in falling sparks, "
                       "while lantern-lit boats rest on the dark river. #ukiyoe #hiroshige #pixelart"}

# ---- the print's colours

# The night: near black at the top, Prussian blue in the middle, a smoky grey-blue low down
# where the smoke of the evening's fireworks hangs over the river.
SKY = [(0, '#04060C'), (9, '#070B18'), (18, '#0C162C'), (27, '#142445'), (34, '#22324F'),
       (40, '#3A4560'), (46, '#46506A'), (63, '#46506A')]
FACE_BAND = [(0, '#04060C'), (12, '#080E1C'), (25, '#0E1830')]

SHORE = '#10141F'                 # the far bank, a dark block
SHORE_ROOF = '#1A1F2C'            # its roofs, a shade lighter
SHORE_TREE = '#0B0F18'            # its trees
WINDOW_FAR = '#6E5434'            # a far window, dim and steady

WATER = [(0, '#3A4560'), (4, '#2A3550'), (10, '#18233C'), (18, '#0E1628'), (30, '#0A101E')]
RIPPLE = '#3C4864'                # a still ripple line, a shade paler than the water

DECK = '#2C2219'                  # the bridge's wood, dark against the water
DECK_TOP = '#4A3A2A'              # the deck's upper edge
DECK_DK = '#17120D'               # its beam's underside, the piers
RAIL = '#1E1812'
PIER = '#15110D'
PIER_REF = '#121A2C'              # a pier's reflection, a darker water

HEAD = '#0C0A09'                  # the crowd's heads
ROBES = ('#2C3550', '#4A3A26', '#5C3424', '#3A3A44', '#26303F')

HULL = '#2A2018'
HULL_DK = '#18120D'
GUNWALE = '#5A4630'
ROOF = '#221C18'
ROOF_EDGE = '#3C3026'
POST = '#18130F'
PAPER_LIT = '#9C7444'             # a pleasure boat's lit paper screens, steady
FIGURE = '#100D0B'
LANTERN = '#F0843E'               # a paper lantern: a warm vermilion-orange, steady
LANTERN_REF = '#5A3326'           # its reflection on the river
LANTERN_REF2 = '#3A2626'

# the firework: pale gold as it opens, deepening to amber and an ember red as it falls;
# never white
SPARK = [(0, '#F4D894'), (4, '#EEC066'), (9, '#DC9244'), (13, '#B46434'), (16, '#7E4028')]
EMBER_DEEP = '#844016'            # where a spark's light thins: a deep orange, never grey
REFLECT = '#C08A48'               # the firework's light on the water


def sky_stops(art):
    if art:
        return SKY
    return wk.face_sky(SKY, start=26, fade=6, band=FACE_BAND)


def water_colour(L, y):
    return stops_colour(WATER, y - L['water'])


# ---- the far bank, the bridge, the river

def deck_y(L, x):
    """The deck's top row at column x: a long gentle arch, lower on the near (left) side."""
    yl, yr, hump = L['deck']
    t = x / (N - 1)
    return yl + (yr - yl) * t - hump * math.sin(math.pi * min(1.0, max(0.0, (x - L['arch'][0]) /
                                                                       (L['arch'][1] - L['arch'][0]))))


def far_bank(L):
    """The far bank: a low dark block of storehouses and trees along the horizon, a couple of
    dim windows."""
    out = {}
    top = L['bank']
    for x in range(N):
        h = 1 + int(1.8 * noise(x // 3, 1, 71))
        if noise(x // 5, 2, 73) > 0.55:
            h += 1                                     # a storehouse
        tree = noise(x, 3, 79) > 0.72
        for y in range(top - h, L['water']):
            out[(x, y)] = SHORE_TREE if tree and y < top else SHORE
        if not tree and noise(x // 5, 2, 73) > 0.55:
            out[(x, top - h)] = SHORE_ROOF
    for (x, dy) in L['far_windows']:
        out[(x, top + dy)] = WINDOW_FAR
    return out


def river(L):
    """The river from the far bank to the bottom edge, graded from the smoky sky it reflects
    to a deep blue-black (bokashi), with a few still ripple lines."""
    out = {}
    for y in range(L['water'], N):
        c = water_colour(L, y)
        for x in range(N):
            out[(x, y)] = c
    rng = random.Random(L['seed'])
    for _ in range(L['ripples']):
        y = rng.randrange(L['water'] + 2, N - 1)
        x = rng.randrange(0, N - 4)
        w = rng.randrange(2, 6)
        c = mix(water_colour(L, y), RIPPLE, 0.5 if y > L['water'] + 8 else 0.3)
        for i in range(w):
            out[(x + i, y)] = c
    return out


def bridge(L):
    """The long wooden bridge: a dark deck in a gentle arch, a railing with the crowd along it
    (heads and robes, a pixel or two each, in clumps), piers down to the water every few
    columns with their reflections broken below. Returns the pixels and the piers' feet."""
    out = {}
    rng = random.Random(L['seed'] + 3)
    for x in range(N):
        y = int(round(deck_y(L, x)))
        out[(x, y)] = DECK_TOP
        out[(x, y + 1)] = DECK
        out[(x, y + 2)] = DECK_DK
        out[(x, y - 1)] = RAIL
        if x % 3 == 0:
            out[(x, y - 2)] = RAIL
    # the crowd: clumps of people along the railing
    for x in range(N):
        y = int(round(deck_y(L, x)))
        dense = noise(x // 4, 5, 83)
        if dense < 0.25 or rng.random() > 0.55 + 0.45 * dense:
            continue
        out[(x, y - 1)] = rng.choice(ROBES)
        out[(x, y - 2)] = rng.choice(ROBES) if rng.random() < 0.5 else HEAD
        if rng.random() < 0.7:
            out[(x, y - 3)] = HEAD
    for (x, dy) in L['bridge_lanterns']:
        out[(x, int(round(deck_y(L, x))) - 2 + dy)] = LANTERN
    # piers, standing in the water, longer where the arch is high
    feet = []
    for x in range(L['pier0'], N, L['pier_step']):
        y0 = int(round(deck_y(L, x))) + 3
        foot = int(round(deck_y(L, x) + L['legs'][0] + (L['legs'][1] - L['legs'][0]) * x / (N - 1)))
        for y in range(y0, foot + 1):
            out[(x, y)] = PIER
        if foot - y0 > 3:
            out[(x + 1, (y0 + foot) // 2)] = PIER          # a tie between the posts
        for i, y in enumerate(range(foot + 1, foot + 4)):
            if i != 1:
                out[(x, y)] = PIER_REF
        feet.append((x, foot))
    return out


BOATS = {
    # a large roofed pleasure boat (yakatabune): roof, eave, lit paper screens with guests
    # behind them, lanterns hung at the eave's ends, a gunwale and a dark hull
    'yakata': ["..ooooooooooooo..",
               ".eeeeeeeeeeeeeee.",
               "..pLwwwwwwwwwwLp.",
               "..pwhwwwhwwwhhwp.",
               "..phhwwhhwwhhhwp.",
               "ggggggggggggggggg",
               ".bbbbbbbbbbbbbbb.",
               "...BBBBBBBBBBB..."],
    # a smaller roofed boat
    'yakata_s': [".ooooooooo.",
                 "eeeeeeeeeee",
                 ".Lwhwwwhww.",
                 ".phhwwhhwp.",
                 "ggggggggggg",
                 ".bbbbbbbbb.",
                 "..BBBBBBB.."],
    # a small open boat with a boatman at the stern and a lantern on a pole at the bow
    'choki': ["L......",
              "s....h.",
              "s....f.",
              "gggggggg",
              ".bbbbbb."],
}
BOAT_LEGEND = {'o': ROOF_EDGE, 'e': ROOF, 'p': POST, 'w': PAPER_LIT, 'h': FIGURE, 'L': LANTERN,
               'g': GUNWALE, 'b': HULL, 'B': HULL_DK, 's': POST, 'f': FIGURE}


def boat(kind, x0, y0, L):
    """A boat sprite at (x0, y0), with each lantern's reflection broken on the water under
    the hull."""
    out = {}
    rows = BOATS[kind]
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in BOAT_LEGEND:
                out[(x0 + i, y0 + j)] = BOAT_LEGEND[ch]
    bottom = y0 + len(rows)
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == 'L':
                x = x0 + i
                out[(x, bottom)] = LANTERN_REF
                out[(x, bottom + 2)] = LANTERN_REF2
    return out


def boat_box(kind, x0, y0):
    rows = BOATS[kind]
    return {(x0 + i, y0 + j) for j in range(len(rows)) for i in range(len(rows[0]))}


# ---- the firework

def ease_out(t, p=2.2):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** p


def make_sparks(F):
    """The firework's sparks: an outer ring of spokes, an inner ring on the angles between them
    and a small core (a chrysanthemum), each with its own length a few per cent off, all
    moving out at one pace and stopping at their own radius. A spark is (pos(tau), e(tau),
    tau0, tau1, colour(tau), trail); tau is frames since the bloom opened."""
    cx, cy, R = F['c'][0], F['c'][1], F['R']
    T, D, end = F['T'], F['droop'], F['end']
    rng = random.Random(F['seed'])
    sparks = []

    def env(scale):
        def e(t):
            fade = wk.smoothstep((t - F['hold']) / (end - F['hold']))
            return scale * wk.smoothstep(t / F['rise']) * (1 - fade)
        return e

    def colour(t):
        return stops_colour(SPARK, int(round(t)))

    for count, frac, off, scale in ((F['spokes'], 1.0, 0.5, 1.0), (F['spokes'] // 2, 0.58, 0.0, 0.8),
                                    (F['spokes'] // 3, 0.3, 0.25, 0.7)):
        for i in range(count):
            th = 2 * math.pi * (i + off) / count + F['turn'] + rng.uniform(-0.05, 0.05)
            r = R * frac * rng.uniform(0.94, 1.04)
            ct, st = math.cos(th), math.sin(th)

            # the sparks thrown upward hang and fade where they stop; the rest droop, more
            # the lower they point, so no spark falls back down its own path
            sag = D * wk.smoothstep((st + 0.15) / 0.6) * (1.0 if frac == 1.0 else 0.25 * frac)

            def pos(t, r=r, ct=ct, st=st, sag=sag):
                d = min(r, R * ease_out(t / T, F['ease']))
                fall = sag * (max(0.0, t - F['sag_t']) / (end - F['sag_t'])) ** 1.6
                return cx + d * ct, cy + d * st + fall
            sparks.append((pos, env(scale), 0.0, end, colour, F['trail']))
    return sparks


def cover(c, o, size=1.0):
    return max(0.0, min(c + size / 2, o + 1) - max(c - size / 2, o))


def firework_frames(F, n, keep):
    """The firework, frame by frame: n frames of {(x, y): (weight, colour)}. A spark at
    tau lights the one-pixel box at its sub-pixel place by how much of each pixel it covers,
    times its brightness then; what it lit fades behind it (its trail) by exp(-age/trail).
    A pixel shows the most any spark gives it (times `gain`), in `levels` steps, so a pixel a
    spark crosses brightens once and fades once. Frame k is tau = k - start, round the loop."""
    sparks = make_sparks(F)
    samples = []                     # (tau, x, y, e, colour, trail)
    for (pos, e, t0, t1, col, lam) in sparks:
        dt = 0.1
        steps = int(round((t1 - t0) / dt))
        for i in range(steps + 1):
            t = t0 + i * dt
            ee = e(t)
            if ee <= 0.01:
                continue
            x, y = pos(t)
            samples.append((t, x, y, ee, col(t), lam))
    lo = min(s[0] for s in samples)
    out = [dict() for _ in range(n)]
    for k in range(n):
        a = ((k - F['start'] - lo) % n) + lo
        best = {}
        for (t, x, y, ee, col, lam) in samples:
            if t > a:
                continue
            w0 = ee * math.exp(-(a - t) / lam)
            if w0 < 0.08:
                continue
            cx, cy = x, y
            for ox in (math.floor(cx - 0.5), math.floor(cx - 0.5) + 1):
                for oy in (math.floor(cy - 0.5), math.floor(cy - 0.5) + 1):
                    if not (0 <= ox < N and 0 <= oy < N):
                        continue
                    w = w0 * cover(cx, ox) * cover(cy, oy) * keep(ox, oy)
                    if w > best.get((ox, oy), (0, None))[0]:
                        best[(ox, oy)] = (w, col)
        for p, (w, col) in best.items():
            lv = round(min(1.0, w * F['gain']) * F['levels'] - 0.3) / F['levels']
            if lv > 0:
                out[k][p] = (min(1.0, lv), col)
    # while a pixel stays lit it brightens once and fades once: a dip inside one lit run (two
    # sparks passing close together) is filled to the lower of the peaks either side of it
    for p in set().union(*out):
        w = [out[k][p][0] if p in out[k] else 0.0 for k in range(n)]
        if min(w) > 0:
            continue
        z = w.index(0.0)
        order = [(z + s) % n for s in range(n)]
        run = []
        for k in order + [z]:
            if w[k] > 0:
                run.append(k)
                continue
            if len(run) > 2:
                vals = [w[j] for j in run]
                pre = [max(vals[:i + 1]) for i in range(len(vals))]
                post = [max(vals[i:]) for i in range(len(vals))]
                for i, j in enumerate(run):
                    out[j][p] = (min(pre[i], post[i]), out[j][p][1])
            run = []
    # a pixel keeps one colour while it is lit, the one it had at its brightest, so it only
    # ever changes by brightening or fading
    for p in set().union(*out):
        ks = [k for k in range(n) if p in out[k]]
        top = max(ks, key=lambda k: out[k][p][0])
        for k in ks:
            out[k][p] = (out[k][p][0], out[top][p][1])
    return out


def glow(under, light, w):
    """A spark's light over what is behind: as it dims it darkens toward a deep amber and
    covers less, keeping its warm hue, so it never fades through the sky's grey-blue."""
    dim = mix(light, EMBER_DEEP, 0.6 * (1.0 - w))
    return mix(under, dim, min(1.0, 0.55 + 0.9 * w))


def relight_problems(ff, n, gap=5):
    """Pixels the firework lights more than once within `gap` frames: each pixel's weights
    round the loop should rise once and fall once; where they peak twice the peaks must be
    `gap` frames apart or more. Returns [(pixel, frames between its peaks)]."""
    bad = []
    for p in set().union(*ff):
        w = [ff[k].get(p, (0, None))[0] for k in range(n)]
        if min(w) == max(w):
            continue
        i0 = w.index(min(w))
        seq = [(w[(i0 + s) % n], (i0 + s) % n) for s in range(n)]
        runs = []                                   # (value, first frame) with repeats merged
        for val, k in seq:
            if not runs or runs[-1][0] != val:
                runs.append((val, k))
        peaks = [runs[i][1] for i in range(1, len(runs) - 1)
                 if runs[i][0] > runs[i - 1][0] and runs[i][0] > runs[i + 1][0]]
        if len(runs) > 1 and runs[-1][0] > runs[-2][0]:
            peaks.append(runs[-1][1])
        if len(peaks) > 1:
            gaps = [(b - a) % n for a, b in zip(peaks, peaks[1:] + peaks[:1])]
            if min(gaps) < gap:
                bad.append((p, min(gaps)))
    return bad


def reflection_frames(L, F, ff, n, mask):
    """The firework's light on the water: still broken dashes under it, brightening and
    fading with the whole bloom's light (in two levels)."""
    total = [sum(w for (w, _) in f.values()) for f in ff]
    peak = max(total) or 1.0
    rng = random.Random(L['seed'] + 9)
    dashes = []
    cx = F['c'][0]
    for i, y in enumerate(range(L['refl'][0], L['refl'][1], 2)):
        spread = 2 + i * 0.6
        for _ in range(2):
            x = int(round(cx + rng.uniform(-spread, spread)))
            w = rng.randrange(1, 4)
            fade = 1.0 - i / ((L['refl'][1] - L['refl'][0]) / 2 + 1)
            for j in range(w):
                dashes.append(((x + j, y), fade))
    out = [dict() for _ in range(n)]
    for k in range(n):
        lv = round(2 * total[k] / peak - 0.1) / 2
        if lv <= 0:
            continue
        for (p, fade) in dashes:
            if p in mask:
                out[k][p] = 0.42 * lv * fade
    return out


# ---- the two versions

ART = dict(
    seed=4,
    bank=38, water=39, far_windows=[(49, -1), (57, -1), (12, -1)],
    deck=(48.0, 49.0, 6.5), arch=(-4.0, 66.0),
    pier0=2, pier_step=5, legs=(7.0, 5.0),
    bridge_lanterns=[(9, 0), (27, 0), (46, 0)],
    ripples=26,
    boats=[('choki', 47, 55), ('yakata', 3, 55), ('choki', 27, 58)],
    fire=dict(c=(33.0, 17.0), R=15.0, T=10.5, droop=6.0, sag_t=4.5, end=18.5, rise=4.5,
              ease=1.7, hold=7.0, spokes=22,
              turn=math.pi / 22, trail=3.0, levels=4, gain=1.5, seed=2, start=1),
    refl=(56, 63),
)

FACE = dict(
    seed=4,
    bank=44, water=45, far_windows=[(50, -1), (58, -1), (6, -1)],
    deck=(53.0, 54.0, 4.5), arch=(-4.0, 66.0),
    pier0=2, pier_step=5, legs=(5.0, 4.0),
    bridge_lanterns=[(9, 0), (30, 0), (50, 0)],
    ripples=14,
    boats=[('yakata_s', 3, 57), ('choki', 52, 57)],
    fire=dict(c=(42.0, 36.0), R=9.0, T=10.5, droop=3.5, sag_t=4.5, end=18.5, rise=4.5,
              ease=1.7, hold=7.0, spokes=14,
              turn=math.pi / 14, trail=3.0, levels=4, gain=1.5, seed=2, start=1),
    refl=(58, 63),
)


def compose_still(L, stops):
    f = {}
    for y in range(N):
        c = stops_colour(stops, y)
        for x in range(N):
            f[(x, y)] = c
    sky_px = set()
    f.update(far_bank(L))
    f.update(river(L))
    for p in f:
        if p[1] < L['water'] and f[p] == stops_colour(stops, p[1]):
            sky_px.add(p)
    f.update(bridge(L))
    for b in L['boats']:
        f.update(boat(b[0], b[1], b[2], L))
    sky_px = {p for p in sky_px if f[p] == stops_colour(stops, p[1])}
    water_px = {p for p in f if p[1] >= L['water'] and f[p] == water_colour(L, p[1])}
    return {p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N}, sky_px, water_px


def paint(v):
    L = ART if v.art else FACE
    stops = sky_stops(v.art)
    wk.sky(v, stops)
    n = v.n
    still, sky_px, water_px = compose_still(L, stops)

    def keep(x, y):
        if (x, y) not in sky_px:
            return 0.0
        if v.art:
            return 1.0
        if near_calm(x, y):
            return 0.0
        if 10 <= x <= 54:
            return min(1.0, (y - 27) / 3.0)
        return 1.0

    F = L['fire']
    ff = firework_frames(F, n, keep)
    name = 'art' if v.art else 'face'
    bad = relight_problems(ff, n)
    print(f'{name} firework: {len(set().union(*ff))} px lit over the loop; relit within 5 frames: '
          f'{len(bad)} {sorted(bad)[:8]}')
    if bad:
        raise ValueError(f'{name}: the firework lights a pixel twice within five frames: {sorted(bad)[:6]}')
    rf = reflection_frames(L, F, ff, n, water_px)
    frames = []
    for k in range(n):
        f = dict(still)
        for p, (w, c) in ff[k].items():
            f[p] = glow(f[p], c, w)
        for p, w in rf[k].items():
            f[p] = glow(f[p], REFLECT, w)
        frames.append(f)
    wk.press(v, frames, 'fireworks', role='anim')


def moment_view(version, box, frames, scale=8, name=None):
    """A part of a version (box: x0, y0, x1, y1 inclusive) over the listed frames at `scale`."""
    rel = 'scene.json' if version == 'face' else os.path.join('art', 'scene.json')
    with open(os.path.join(wk.DESIGNS, SLUG, rel)) as fh:
        fr = wk.render_frames(json.load(fh))
    x0, y0, x1, y1 = box
    w, h = (x1 - x0 + 1) * scale, (y1 - y0 + 1) * scale
    cols = min(len(frames), 5)
    rows = (len(frames) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * (w + 8) - 8, rows * (h + 16)), (36, 36, 36))
    draw = ImageDraw.Draw(sheet)
    for i, k in enumerate(frames):
        cx, cy = (i % cols) * (w + 8), (i // cols) * (h + 16)
        crop = Image.fromarray(fr[k][y0:y1 + 1, x0:x1 + 1].astype('uint8'))
        sheet.paste(crop.resize((w, h), Image.NEAREST), (cx, cy + 16))
        draw.text((cx + 2, cy + 2), f'{version} {k}', fill=(200, 200, 200))
    out = os.path.join(wk.DESIGNS, SLUG, name or f'moment-{version}.png')
    sheet.save(out)
    print('moment:', out)
    return out


def brightness_report():
    """Each frame's mean luma for both versions and the biggest step between frames."""
    for version, rel in (('face', 'scene.json'), ('art', os.path.join('art', 'scene.json'))):
        with open(os.path.join(wk.DESIGNS, SLUG, rel)) as fh:
            fr = wk.render_frames(dict(json.load(fh), device_text=[]))
        m = [float((0.299 * f[..., 0] + 0.587 * f[..., 1] + 0.114 * f[..., 2]).mean()) for f in fr]
        steps = [abs(m[(k + 1) % len(m)] - m[k]) for k in range(len(m))]
        print(f"{version} mean luma: {' '.join(f'{x:.1f}' for x in m)}; biggest step {max(steps):.2f}")


if __name__ == '__main__':
    wk.text_contrast({'SKY_TOP': wk.SKY_TOP, 'ryogoku night': FACE_BAND})
    wk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED,
             background={"gradient": [FACE_BAND[0][1], FACE_BAND[-1][1]]})
    wk.review(SLUG, face_keys=(0, 3, 6, 10, 14), art_keys=(0, 3, 6, 10, 14))
    brightness_report()
    moment_view('art', (8, 0, 58, 40), range(0, FRAMES), scale=4, name='bloom-art.png')
    moment_view('face', (20, 26, 63, 50), range(0, FRAMES), scale=5, name='bloom-face.png')
