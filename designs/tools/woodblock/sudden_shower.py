"""sudden-shower: Sudden Shower, the fourth print of Artists I: The Floating World.

After Utagawa Hiroshige, Sudden Shower over Shin-Ōhashi Bridge and Atake (1857), drawn by us
from the print's composition: never copied, traced or downsampled from a scan or a
photograph.

The picture. A wooden bridge crosses the picture on a long diagonal, seen from above: it
comes in at the bottom left and climbs to the right edge, its deck a flat pale-tan block
between a dark railing on the far side and the near edge's beam, with dark piers standing
under it in the river. Small figures hurry across it, hunched under straw hats, a shared
straw mat and oiled-paper umbrellas. Below and beyond is the grey-green river, and on it a
lone raftsman poles a long log raft. The far bank is a misty band of grey trees, two rows of
crowns fading into the mist at the waterline. Above it the sky is the print's: a heavy, inky
bokashi at the top thinning to a pale storm haze over the bank. Fine slanting rain in thin
dark-grey lines falls over everything. Flat areas only: no grain, no dithering.

The loop, 20 frames at 200 ms (4 s), calm and seamless. The rain falls: every line of it is
a short streak sliding down its own slant, a row and a half a frame. A streak covers a pixel
by its share (a soft weight across, its head and tail by the row), so as it slides only the
pixels at its two ends change: each pixel it crosses darkens once and clears once, and the
next streak on the same slant comes 10 or 20 frames (2 or 4 s) later. The slants are
parallel and at least three pixels apart, so no two streaks share a pixel (the generator
checks this and refuses a loop that breaks it, and checks every pixel of the composed loop
for a blink under half a second). The rain is a pale wash of grey over the haze, the river
and the deck, and fades out over the dark top of the sky. The figures shuffle: each holds a
stride for 5 frames (1 s) and then steps, and the raftsman's pole rocks once a loop.

The face. The clock sits on a calm sumi-indigo storm band (STORM_BAND, in place of the series'
Prussian SKY_TOP) over x 12-52, y 4-24, the storm cloud's dark top, which grades through
slate into the pale haze below row 26.
The far bank, the river, the raft and the bridge fill the panel below it, the bridge a
little lower and flatter than in the print. The rain falls only from row 28 down, fading in
over its first rows, so nothing moves beside the clock.

The art version is the print's whole composition: the inky cloud across the top, the far
bank a third of the way down, the raft in the open river and the bridge climbing from the
bottom left to the right edge, rain over all of it.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import woodblock_kit as wk  # noqa: E402
from woodblock_kit import N, mix, near_calm, stops_colour, noise, rgb  # noqa: E402

SLUG = 'sudden-shower'
FRAMES = 20
SPEED = 200
META = {"title": "Sudden Shower", "category": "creative",
        "description": "After Utagawa Hiroshige, Sudden Shower over Shin-Ōhashi Bridge and Atake (1857). "
                       "Fine rain slants over the bridge as small figures hurry across it under hats "
                       "and umbrellas, and a raftsman poles his logs down the river. "
                       "#ukiyoe #hiroshige #pixelart"}

# ---- the print's colours

INK = '#15171E'                   # the storm cloud's inky top (sumi with indigo in it)
HAZE = '#C4C6BE'                  # the pale storm haze over the far bank
TREE_BACK = '#9BA19A'             # the far bank's farther crowns, nearly mist
TREE_FRONT = '#646D69'            # its nearer crowns
TREE_DARK = '#5F6762'             # their shadowed undersides
MIST = '#B4B9B1'                  # the mist at the waterline
SHORE = '#646D68'                 # the bank's edge on the water
RIVER_TOP = '#8D9F96'             # the grey-green river under the bank
RIVER_MID = '#7A9088'
RIVER_LOW = '#55706B'             # deepening toward the bottom
CURRENT = '#9AABA2'               # a few still lines of current
SHADOW = '#4A625E'                # the water in the bridge's shadow

DECK = '#B39C74'                  # the deck: pale tan wood, seen from above
DECK_WET = '#A28C68'              # its far half, darker with rain
RAIL = '#4B3B2C'                  # the railing on the far side
RAIL_NEAR = '#8C7550'             # the near edge's rail
BEAM = '#5A4532'                  # the beam along the near edge
BEAM_DK = '#3A2C21'
PIER = '#3E3129'                  # piers in the water
PIER_LT = '#665443'

HAT = '#E4C67E'                   # straw hats
HAT_DK = '#8A6E3C'
MAT = '#C9AC6A'                   # the shared straw mat
MAT_DK = '#76603A'
UMB = '#9C5E36'                   # an oiled-paper umbrella, persimmon dark with rain
UMB_LT = '#BE7E4A'
UMB2 = '#3A425C'                  # an indigo one
UMB2_LT = '#5A6582'
ROBE = '#2C3550'                  # indigo robes
ROBE2 = '#3C3C44'                 # sumi grey
LEG = '#2E2A2E'                   # legs, dark against the deck
LOG = '#76624A'                   # the raft's logs
LOG_LT = '#957D5C'
LOG_DK = '#463828'
POLE = '#2E2620'
WAKE = '#A6B5AC'

RAIN = '#2C3134'                  # the rain's lines: dark grey
RAIN_ALPHA = 0.5                 # at most this much of it over what is behind

# The face's band behind the clock: the storm cloud's sumi-indigo, near-black blue-grey,
# in place of the series' Prussian SKY_TOP, which reads as a clear night and fights the storm.
STORM_BAND = [(0, '#1A1D26'), (12, '#20242E'), (25, '#262B36')]


def sky_stops(art):
    """The sky: on the face the series' calm band to row 25 thinning into the pale haze; on the
    art version the inky cloud, heaviest at the top, thinning to the haze by row 17."""
    if art:
        out = []
        for y in range(N):
            d = 1.0 - wk.smoothstep((y - 2) / 15.0)
            out.append((y, wk.ink(HAZE, INK, 1.05 * d)))
        return out
    storm = [(26, '#4A4F5A'), (28, '#6E727A'), (30, '#9A9C98'), (33, HAZE), (63, HAZE)]   # slate into haze
    return wk.face_sky(storm, start=26, fade=5, band=STORM_BAND)


# ---- the far bank

def tree_line(seed, base, x_from=-4, x_to=N + 4, size=(2.0, 4.0), lift=(0, 4), tilt=0.0):
    """The top row of a line of tree crowns along a bank, a value a column: round crowns of
    radius `size` side by side, each lifted `lift` rows above `base`, and now and then a tall
    pine's narrow point."""
    top = np.full(N, 99.0)
    x = float(x_from)
    i = 0
    while x < x_to:
        r = size[0] + (size[1] - size[0]) * noise(i, 1, seed)
        up = lift[0] + (lift[1] - lift[0]) * noise(i, 2, seed)
        pine = noise(i, 3, seed) > 0.82
        for xx in range(N):
            d = abs(xx + 0.5 - x)
            if pine:
                if d < r * 0.6:
                    t = base - up - 2.0 + d * 1.8
                    top[xx] = min(top[xx], t)
            elif d < r:
                t = base - up - math.sqrt(r * r - d * d) * 0.75
                top[xx] = min(top[xx], t)
        x += r * (0.9 + 0.7 * noise(i, 4, seed))
        i += 1
    return [int(round(top[xx] + tilt * (xx - 32))) for xx in range(N)]


def bank(L, stops):
    """The far bank: two lines of tree crowns, the farther paler, each printed dark at its top
    and thinned into the mist below (Hiroshige's misty banks), the bank's dark edge on the
    water. {(x, y): colour}."""
    out = {}
    top, shore = L['bank_top'], L['shore']
    back = tree_line(3, top + 2, size=(2.0, 3.6), lift=(0, 3), tilt=L['bank_tilt'])
    front = tree_line(9, top + 5, size=(1.4, 2.8), lift=(0, 2), tilt=L['bank_tilt'])
    for xx in range(N):
        # the farther line: a pale grey block, thinning into the mist toward the water
        for y in range(max(0, back[xx]), shore):
            out[(xx, y)] = mix(TREE_BACK, MIST, 0.6 * wk.smoothstep((y - back[xx]) / 6.0))
        # the nearer line: a flat darker block, dark along its top, its foot in the mist
        for y in range(max(0, front[xx]), shore):
            c = TREE_DARK if y == front[xx] else TREE_FRONT
            mist = wk.smoothstep((y - (shore - 3)) / 3.0)
            out[(xx, y)] = mix(c, MIST, 0.85 * mist)
    for xx in range(N):
        out[(xx, shore)] = SHORE
    return out


# ---- the river

def river(L):
    """The river from the bank down: grey-green, a little darker under the bank, paler in the
    open, deepening to the bottom; a few still lines of current. {(x, y): colour}."""
    out = {}
    s = L['shore']
    for y in range(s + 1, N):
        t = (y - s - 1) / max(1, N - 2 - s)
        if t < 0.12:
            c = mix(RIVER_MID, RIVER_TOP, t / 0.12)
        else:
            c = mix(RIVER_TOP, RIVER_LOW, wk.smoothstep((t - 0.12) / 0.88) ** 0.9)
        for x in range(N):
            out[(x, y)] = c
    for (x0, y, ln) in L['currents']:
        for x in range(x0, x0 + ln):
            if (x, y) in out:
                out[(x, y)] = mix(out[(x, y)], CURRENT, 0.8 if x0 < x < x0 + ln - 1 else 0.45)
    return out


# ---- the bridge

def far_edge(L, x):
    """The row of the deck's far edge at column x (fractional)."""
    (xa, ya), (xb, yb) = L['bridge']
    return ya + (yb - ya) * (x - xa) / (xb - xa)


def deck_area(L, off0, off1):
    """The pixels between the far edge shifted down off0 and off1 rows."""
    (xa, ya), (xb, yb) = L['bridge']
    return wk.polygon([(xa, ya + off0), (xb, yb + off0), (xb, yb + off1), (xa, ya + off1)])


def bridge(L):
    """The bridge, seen from above: the piers in the water under its near side, its beam, the
    deck (a little darker toward the far side, wet), the far railing with a post every few
    columns, the near rail. Returns ({(x, y): colour}, deck pixels)."""
    W = L['deck']
    out = {}
    deck = deck_area(L, 0, W)
    beam = deck_area(L, W, W + 2)
    shadow = deck_area(L, W + 2, W + 4)
    # the water just under the near side lies in the bridge's shadow
    for p in shadow:
        out[p] = SHADOW
    # piers: pairs of posts down from the beam into the water, longer toward the right where
    # the bridge stands higher
    for px in L['piers']:
        yb = int(math.floor(far_edge(L, px + 0.5) + W + 2))
        ln = int(round(3 + 4 * px / N))
        for j in range(ln):
            out[(px, yb + j)] = PIER
            out[(px + 1, yb + j)] = PIER_LT if j < ln - 1 else PIER
        out[(px - 1, yb + ln)] = WAKE
        out[(px + 2, yb + ln)] = WAKE
    for p in beam:
        out[p] = BEAM if (p[0], p[1] - 1) in deck else BEAM_DK
    near = wk.edge(deck, sides=['bottom'])
    far = wk.edge(deck, sides=['top'])
    for (x, y) in deck:
        d = (y + 0.5 - far_edge(L, x + 0.5)) / W
        out[(x, y)] = DECK_WET if d < 0.38 else DECK
    for p in near:
        out[p] = RAIL_NEAR
    for p in far:
        out[p] = RAIL
    # posts of the far railing, every few columns: a pixel standing up from it
    for x in range(L['bridge'][0][0] + 4, N, 8):
        col = sorted(y for (xx, y) in far if xx == x)
        if col:
            out[(x, col[0] - 1)] = RAIL
    return {p: c for p, c in out.items() if 0 <= p[0] < N and 0 <= p[1] < N}, deck


# ---- the figures

# Sprites: 'h' straw hat, 'H' its shade, 'm' the straw mat, 'M' its shade, 'u' umbrella,
# 'U' its lit top, 'b' indigo robe, 'g' grey robe, 'l' a bare leg. Each figure has two
# strides, a and b; it holds each for STRIDE frames.
FIG = {
    # two people hunched under one straw mat, hurrying left
    'pair': ([".mmmmm..", "mmMmmmm.", "MmmmMmmm", ".bb.ggM.", ".bb.gg.."],
             ["l.l.l.l.", ".l...l.."]),
    # a man under a wide straw hat, bent forward
    'hat': ([".hhh.", "hhhhh", "HbbH.", ".bbb.", ".bb.."], ["l..l.", ".ll.."]),
    # under an umbrella, tilted into the rain
    'umb': (["..UUu.", ".UUuuu", "uuuuuu", "...g..", "..gg..", "..gg.."], ["..l.l.", "...l.."]),
    'umb2': ([".VVv..", "VVvvv.", "vvvvvv", "..b...", ".bbb..", ".bb..."], [".l..l.", "..ll.."]),
}
FIG_LEGEND = {'h': HAT, 'H': HAT_DK, 'm': MAT, 'M': MAT_DK, 'u': UMB, 'U': UMB_LT, 'v': UMB2, 'V': UMB2_LT,
              'b': ROBE, 'g': ROBE2, 'l': LEG}
STRIDE = 5


def figures(L, k):
    """The figures on the deck at frame k: each stands with its feet about two rows above the
    near rail, and every STRIDE frames swaps its stride (a whole loop is a, b, a, b)."""
    out = {}
    for (kind, x, phase) in L['figures']:
        body, legs = FIG[kind]
        stride = legs[((k // STRIDE) + phase) % 2]
        w = len(body[0])
        feet = int(math.floor(far_edge(L, x + w / 2.0) + L['deck'] - 2))
        rows = body + [stride]
        y0 = feet - len(rows) + 1
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in FIG_LEGEND:
                    out[(x + i, y0 + j)] = FIG_LEGEND[ch]
    return out


# ---- the raft

def raft(L, k, n):
    """The log raft on the river and the raftsman at its stern with his pole: a long, narrow
    run of logs (a lit top, the body, a dark keyline under it), a pale wake behind, and the
    pole slanting into the water, rocking a column once a loop (two poses, half a loop each)."""
    out = {}
    (x0, y0), ln, slope = L['raft']
    for i in range(ln):
        x = x0 + i
        y = int(round(y0 + slope * i))
        out[(x, y)] = LOG_LT
        out[(x, y + 1)] = LOG if i % 4 else LOG_DK
        out[(x, y + 2)] = LOG_DK
        if i < ln - 2:
            out[(x + 2, y + 3)] = WAKE if i % 3 else mix(WAKE, RIVER_MID, 0.5)
    # the raftsman at the left end: a hat, a hunched body, legs, and the pole
    sx, sy = x0 + 2, int(round(y0)) - 1
    out[(sx, sy - 3)] = HAT
    out[(sx + 1, sy - 3)] = HAT
    out[(sx - 1, sy - 2)] = HAT_DK
    out[(sx, sy - 2)] = ROBE
    out[(sx + 1, sy - 2)] = ROBE
    out[(sx, sy - 1)] = ROBE
    out[(sx, sy)] = LEG
    out[(sx + 1, sy)] = LEG
    lean = 0 if k < n // 2 else 1
    for (px, py) in wk.line(sx - 1, sy - 2, sx - 5 - lean, sy + 4):
        if (px, py) not in out or out[(px, py)] in (WAKE,):
            out[(px, py)] = POLE
    return out


# ---- the rain

RAIN_SLOPE = -0.22      # columns a row: the rain slants down to the left
RAIN_SPEED = 1.5        # rows a frame along its slant
RAIN_WIDTH = 0.85       # a line's width across, in pixels


def cover(c, o, size):
    """How much of pixel column (or row) o a thing centred at c, `size` across, covers (0..1)."""
    return max(0.0, min(c + size / 2, o + 1) - max(c - size / 2, o))


def rain_frames(L, n, keep, weight):
    """The rain: for each slant (x at row 0, period in rows, streak length, phase), streaks
    `length` rows long repeating every `period` rows slide down it RAIN_SPEED rows a frame.
    Each pixel's weight is the streak's share of it across (a line one pixel wide) times its
    share of the pixel's row, times weight(x, y) (the rain fades where it would not show).
    Returns n frames of {(x, y): weight} and each pixel's frames lit per streak, for the
    spacing check."""
    out = [dict() for _ in range(n)]
    lit = {}
    for li, (xs, period, length, phase) in enumerate(L['rain']):
        assert (RAIN_SPEED * n) % period == 0, (xs, period)
        for k in range(n):
            head = phase + RAIN_SPEED * k
            for y in range(N):
                cx = xs + RAIN_SLOPE * (y + 0.5)
                # the streak instance whose head is at or below this row
                m = math.ceil((y - head) / period)
                hy = head + m * period
                v = max(0.0, min(hy, y + 1) - max(hy - length, y))
                if v <= 0:
                    continue
                for x in (math.floor(cx - 0.5), math.floor(cx + 0.5)):
                    a = cover(cx, x, RAIN_WIDTH) / RAIN_WIDTH * v
                    if a < 0.12 or not (0 <= x < N) or not keep(x, y):
                        continue
                    a *= weight(x, y)
                    if a < 0.08:
                        continue
                    out[k][(x, y)] = max(out[k].get((x, y), 0.0), a)
                    lit.setdefault((x, y), {}).setdefault((li, m), set()).add(k)
    return out, lit


def spacing_problems(lit, n, gap=4):
    """Pixels two different slants cross within `gap` frames of each other, round the loop."""
    bad = []
    for p, by in lit.items():
        lines = {}
        for (li, _), ks in by.items():
            lines.setdefault(li, set()).update(ks)
        if len(lines) < 2:
            continue
        sets = list(lines.values())
        for i in range(len(sets)):
            for j in range(i + 1, len(sets)):
                d = min(min((a - b) % n, (b - a) % n) for a in sets[i] for b in sets[j])
                if d < gap:
                    bad.append((p, d))
    return bad


def luma(c):
    r, g, b = rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


def blink_problems(frames, dt, delta=12, limit=0.5):
    """Every pixel of the composed loop that goes on, off and on again (a luma change of
    `delta` or more each time) in under `limit` seconds: the series' comfort rule, measured
    the way the library's flicker check measures it. {(x, y): seconds}."""
    n = len(frames)
    keys = set().union(*frames)
    out = {}
    for p in keys:
        lum = [luma(f[p]) for f in frames]
        turns = []
        for k in range(n):
            d = lum[(k + 1) % n] - lum[k]
            if abs(d) >= delta and (not turns or turns[-1][1] != (d > 0)):
                turns.append((k, d > 0))
        if len(turns) >= 2 and turns[0][1] == turns[-1][1]:
            turns = turns[1:]
        if len(turns) < 3:
            continue
        ks = [t for t, _ in turns] + [t + n for t, _ in turns]
        best = min((ks[i + 2] - ks[i]) * dt for i in range(len(turns)))
        if best < limit:
            out[p] = best
    return out


def rain_slants(seed, x_from, x_to, gap=(4, 7), periods=(15, 30), length=(4, 7)):
    """The slants, spread `gap` columns apart (never closer than 3, so no two share a pixel),
    each with its own period, length and phase from noise, so they never line up in a grid."""
    out = []
    x = x_from + 0.3
    i = 0
    while x < x_to:
        period = periods[int(noise(i, 1, seed) * len(periods)) % len(periods)]
        ln = length[0] + int(noise(i, 2, seed) * (length[1] - length[0] + 1))
        phase = noise(i, 3, seed) * period
        out.append((round(x, 2), period, ln, round(phase, 2)))
        x += gap[0] + noise(i, 4, seed) * (gap[1] - gap[0])
        i += 1
    return out


# ---- the two versions

ART = dict(
    bank_top=15, shore=23, bank_tilt=0.03,
    currents=[(30, 26, 9), (46, 29, 7), (8, 40, 6), (22, 44, 8), (40, 33, 5), (52, 25, 6)],
    # the deck's far edge from the bottom left to the right edge
    bridge=((-3, 54.0), (66, 27.0)), deck=7,
    piers=[3, 10, 17, 24, 31, 38, 45, 52, 59],
    figures=[('pair', 9, 0), ('hat', 24, 1), ('umb', 34, 0), ('umb2', 46, 1), ('hat', 53, 0)],
    raft=((5, 31.0), 18, 0.0),
    # denser and longer than the face's, so the shower reads as a shower at 1x
    rain=rain_slants(41, -2, 78, gap=(3, 5), length=(6, 10)),
)

FACE = dict(
    bank_top=30, shore=37, bank_tilt=0.0,
    currents=[(30, 40, 8), (48, 41, 6), (6, 52, 6), (18, 48, 7), (40, 44, 5)],
    bridge=((-3, 59.0), (66, 40.0)), deck=7,
    piers=[4, 11, 18, 25, 32, 39, 46, 53, 60],
    figures=[('pair', 8, 0), ('hat', 22, 1), ('umb', 32, 0), ('umb2', 44, 1), ('hat', 54, 0)],
    raft=((5, 44.0), 16, 0.0),
    rain=rain_slants(43, -2, 78),
)


def compose_still(L, stops):
    """The still print, painter's order: sky, bank, river, raft (without its pole's two poses
    that differ), bridge."""
    f = {}
    for y in range(N):
        c = stops_colour(stops, y)
        for x in range(N):
            f[(x, y)] = c
    f.update(bank(L, stops))
    f.update(river(L))
    return f


def paint(v):
    """Print the version: the sky as the backdrop, then the whole print composed frame by frame
    (the raft and its pole, the bridge, the figures' strides, the rain over everything) and
    pressed: the still pixels into the scene, the changing ones into one layer."""
    L = ART if v.art else FACE
    stops = sky_stops(v.art)
    wk.sky(v, stops)
    n = v.n
    base = compose_still(L, stops)
    br, deck = bridge(L)

    def weight(x, y):
        # the rain fades in over the face's first rows of it, and out over dark ground
        w = 1.0
        if not v.art:
            w *= min(1.0, (y - 27) / 4.0)
        lum_ = luma(base[(x, y)])
        w *= max(0.0, min(1.0, (lum_ - 40) / 60.0))
        return w

    keep = (lambda x, y: True) if v.art else (lambda x, y: not near_calm(x, y) and y >= 28)
    rf, lit = rain_frames(L, n, keep, weight)
    bad = spacing_problems(lit, n)
    if bad:
        raise ValueError(f"{'art' if v.art else 'face'}: two slants of rain cross a pixel too close together: {bad[:6]}")
    frames = []
    for k in range(n):
        f = dict(base)
        f.update(raft(L, k, n))
        f.update(br)
        f.update(figures(L, k))
        for p, a in rf[k].items():
            f[p] = mix(f[p], RAIN, RAIN_ALPHA * a)
        frames.append({p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N})
    blinks = blink_problems(frames, SPEED / 1000.0)
    if blinks:
        worst = sorted(blinks.items(), key=lambda t: t[1])[:6]
        raise ValueError(f"{'art' if v.art else 'face'}: {len(blinks)} pixels blink under 0.5 s: {worst}")
    wk.press(v, frames, 'shower', role='anim')


def moment_view(version, box, frames, scale=8, name=None):
    """A part of a version (box: x0, y0, x1, y1 inclusive) over the listed frames at `scale`,
    side by side: the rain sliding and the figures stepping, which the whole-panel zooms show
    too small to follow."""
    rel = 'scene.json' if version == 'face' else os.path.join('art', 'scene.json')
    with open(os.path.join(wk.DESIGNS, SLUG, rel)) as fh:
        fr = wk.render_frames(json.load(fh))
    x0, y0, x1, y1 = box
    w, h = (x1 - x0 + 1) * scale, (y1 - y0 + 1) * scale
    sheet = Image.new('RGB', (len(frames) * (w + 8) - 8, h + 16), (36, 36, 36))
    draw = ImageDraw.Draw(sheet)
    for i, k in enumerate(frames):
        crop = Image.fromarray(fr[k][y0:y1 + 1, x0:x1 + 1].astype('uint8'))
        sheet.paste(crop.resize((w, h), Image.NEAREST), (i * (w + 8), 16))
        draw.text((i * (w + 8) + 2, 2), f'{version} {k}', fill=(200, 200, 200))
    out = os.path.join(wk.DESIGNS, SLUG, name or f'rain-{version}.png')
    sheet.save(out)
    print('moment:', out)
    return out


if __name__ == '__main__':
    wk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED,
             background={"gradient": [STORM_BAND[0][1], STORM_BAND[-1][1]]})
    wk.text_contrast({'STORM_BAND': STORM_BAND})
    # the key moments: a stride (0), mid-stride and the rain half a slant on (5), the other
    # stride (10), the pole's second pose (15)
    wk.review(SLUG, face_keys=(0, 5, 10, 15), art_keys=(0, 5, 10, 15))
    moment_view('face', (0, 28, 63, 63), range(0, 6), scale=6)
    moment_view('art', (0, 10, 63, 63), range(0, 6), scale=6)
    moment_view('art', (0, 20, 31, 50), (0, 4, 5, 9, 10, 15), scale=8, name='figures-art.png')
