"""water-lily-bridge: The Japanese Bridge, in Artists II: Colour and Light.

After Claude Monet, Bridge over a Pond of Water Lilies (1899), drawn by us from the painting's
composition: never copied, traced or sampled.

The picture. A pale blue-green footbridge crosses the whole width in one shallow arch: a clear top
rail, slim even posts and a thick darker deck. Behind it hangs a curtain of willow, in strokes that
fall straight down, darkest at the sides, with a sunlit clearing under the arch. Below lies the pond:
long rafts of lily pads in yellow-green and blue-green with white, pink and rose flowers, and between
them dark water that holds the trees' reflections, upright, broken by level touches of light.
Everything is green, so value tells things apart: the bridge is the palest, the pads are in the
middle, the water and the willow are the darkest.

Face and art. The art version has the bridge high and a deep pond, as in the painting. On the face
the bridge arches below row 26 and the willow behind the clock is still, in close dark greens.

The loop, 48 frames at 200 ms. All the time the touches of light on the water drift sideways by a
quarter of a pixel a frame, and the willow's strands sway by one pixel. Once a loop a soft patch of
sunlight crosses the bridge and the lilies from left to right; three flowers open as it reaches them.
A dragonfly comes in behind it, rests on a pad and leaves. Then the flowers close a little and the
pond is quiet.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import painters_kit as pk  # noqa: E402
from painters_kit import N, noise, pt, mix, near_calm  # noqa: E402

SLUG = 'water-lily-bridge'
FRAMES, SPEED = 48, 200
META = {"title": "The Japanese Bridge", "category": "creative",
        "description": "After Claude Monet, Bridge over a Pond of Water Lilies (1899). The water shimmers, and a patch "
                       "of sunlight crosses the bridge and opens the lilies as it passes. #monet #art #pixelart"}

pk.register_ramps({
    'pt_lily_leaf': pk.make_ramp(['#0C2420', '#17402C', '#2C6034', '#54883C', '#96B44C', '#E0E084']),
    'pt_lily_water': pk.make_ramp(['#10303A', '#1C4C4C', '#34705C', '#5C9470', '#A0C08C']),
    'pt_lily_pad': pk.make_ramp(['#1C5C58', '#3C8870', '#74AC64', '#B0C860', '#E0E08C', '#F8F0B8']),
    'pt_lily_wood': pk.make_ramp(['#1C4450', '#347078', '#62A09C', '#A0D0C4', '#D8F0DC', '#FFF8DC']),
})
LEAF, WATER, PAD, WOOD = 'pt_lily_leaf', 'pt_lily_water', 'pt_lily_pad', 'pt_lily_wood'


def sun(x, y, k, width=10.0):
    """How much of the patch of sunlight is on a pixel in frame k, 0 to 1, in eighths."""
    at = -22 + (k - 5) * 108 / 33
    return round(8 * math.exp(-((x + 0.35 * (y - 40) - at) / width) ** 2)) / 8


class Place:
    def __init__(self, art):
        self.art = art
        # the bridge: its rail's highest row, how far the ends fall, rail to deck; where the pond begins
        self.apex, self.sag, self.tall, self.pond = (17, 8, 8, 36) if art else (28, 7, 6, 44)
        # rafts of pads: middle, row, half width, half height
        self.rafts = [(12, 38, 12, 1), (45, 37, 14, 1), (30, 40, 11, 1), (59, 42, 12, 1.4), (6, 43, 12, 1.4), (36, 45, 14, 1.4),
                      (17, 49, 15, 1.8), (53, 49, 13, 1.8), (36, 54, 15, 2.2), (4, 55, 11, 2), (63, 57, 11, 2.2),
                      (20, 60, 15, 2.2), (47, 62, 12, 1.4)] if art else \
                     [(14, 45, 11, 1), (46, 46, 13, 1), (28, 49, 12, 1.2), (60, 50, 10, 1.2), (4, 51, 11, 1.4), (43, 54, 13, 1.6),
                      (17, 57, 15, 1.8), (60, 58, 11, 1.8), (38, 61, 13, 1.6), (6, 62, 8, 1)]
        # flowers that stay as they are: x, y, colours; and the three that open
        self.flowers = [(9, 37, 'p'), (41, 36, 'w'), (51, 37, 'p'), (25, 40, 'w'), (61, 41, 'r'), (3, 42, 'r'), (30, 45, 'p'),
                        (47, 48, 'w'), (26, 48, 'p'), (2, 54, 'w'), (62, 55, 'p'), (14, 59, 'r'), (52, 61, 'p')] if art else \
                       [(10, 44, 'w'), (49, 45, 'p'), (30, 48, 'r'), (3, 50, 'p'), (61, 49, 'w'), (49, 53, 'p'), (23, 57, 'w'), (42, 61, 'p')]
        self.opening = [(12, 48, 'p'), (34, 53, 'w'), (58, 48, 'r')] if art else [(12, 56, 'p'), (37, 53, 'w'), (57, 57, 'r')]
        self.rest = (43, 53) if art else (34, 60)


def arch(pl, x):
    return pl.apex + pl.sag * ((x - 32) / 32) ** 2


def build_leaves(pl):
    """The willow curtain's still tones: strokes that hang, 3 to 7 px long."""
    out = {}
    for x in range(N):
        y, i = -int(6 * noise(x, 1, 2)), 0
        while y < N:
            n = 3 + int(5 * noise(x, i, 4))
            grain = noise(x, i, 6)
            for yy in range(max(0, y), min(N, y + n)):
                side = abs(x - 32) / 32
                # masses of foliage: broad, upright, lighter towards the clearing under the arch
                mass = 0.5 + 0.5 * math.sin(x / 3.3 + 0.6 * math.sin(yy / 9))
                low = pk.ease((yy - pl.apex - 2) / (pl.pond - pl.apex - 4))
                if pl.art:
                    t = 1.3 + 1.1 * mass + 1.4 * grain - 1.0 * side ** 2
                else:
                    t = 1.4 + 1.0 * mass + 1.5 * grain - 0.9 * side ** 2
                t += low * (4.6 - 5.6 * side ** 2)
                out[(x, yy)] = max(0.3, round(2 * t) / 2)
            y, i = y + n, i + 1
    return out


def strands(pl, k):
    """Willow sprays in front of the curtain: {(x, y): tone}. Three strands hang side by side, the middle one
    longest, in dabs of light 2 to 4 px long; the lower part of each spray sways by one pixel."""
    out = {}
    sprays = [(2, 25), (9, 17), (15, 12), (22, 15), (29, 9), (36, 13), (43, 10), (49, 16), (56, 19), (62, 26)] if pl.art else \
             [(1, 29), (6, 20), (58, 22), (62, 30)]
    for i, (cx, end) in enumerate(sprays):
        lean = math.sin(2 * math.pi * k / FRAMES - 0.10 * cx)
        for dx in (-1, 0, 1):
            last = end - (0 if dx == 0 else 3 + int(4 * noise(i, dx, 21)))
            for y in range(last):
                u = y / end
                off = 1 if u > 0.4 and lean * u > 0.25 else 0
                g = noise(cx + dx, (y + i + 2 * dx) // 4, 27)
                if g > (0.12 if dx == 0 else 0.34):
                    out[(cx + dx + off, y)] = round(2 * (2.9 + 2.5 * u + 2.4 * (g - 0.3) - 0.7 * abs(dx))) / 2
    return out


def build_rafts(pl):
    """The rafts of pads, still: {(x, y): tone}. Level touches, broken at the ends; a raft's last row is its shade."""
    area = {}
    for i, (cx, cy, hw, hh) in enumerate(pl.rafts):
        rows = [y for y in range(N) if abs(y - cy) <= hh]
        for y in rows:
            half = hw * math.sqrt(max(0.1, 1 - ((y - cy) / (hh + 0.6)) ** 2))
            a, b = cx - half + 3 * noise(i, y, 31), cx + half - 3 * noise(i, y, 32)
            for x in range(N):
                if a <= x <= b:
                    area[(x, y)] = (i, (y - rows[0]) / max(1, len(rows) - 1), y == rows[-1])
    cut = pk.touches(area, (3, 6), 5)
    out = {}
    for q, (i, down, last) in area.items():
        g = noise(cut[q], i, 33)
        if g < 0.17:        # a gap between pads, where the water shows
            continue
        cool = 2.4 * (noise(cut[q], i, 35) > 0.66)     # some pads are blue-green
        out[q] = round(2 * (2.0 if last else 5.4 - 1.2 * down + 2.6 * (g - 0.5) - cool)) / 2
    return out


def water_tone(x, y, k, pl):
    """Dark water: upright reflections, still, and level touches of light that drift."""
    col = 0.5 + 0.5 * math.sin(x / 2.6 + 1.3 * math.sin(x / 7.0) + 1)
    t = 1.2 + 2.2 * col * col + 1.0 * noise(x, y // 4, 41)
    t += 2.0 * max(0.0, 1 - abs(x - 31) / 20) * (1 - 0.7 * (y - pl.pond) / (N - pl.pond))
    if noise(y, 0, 42) > 0.25:
        t += 2.1 * pk.dash(x, k, FRAMES, 12, 0.42, 1, noise(y, 2, 43), 3.0)
    return t


FLOWER = {  # petals light, petals, shade
    'w': ('#FFFCEC', '#F4E4DC', '#C8A8B8'), 'p': ('#FFE8E4', '#F4B0BC', '#C47090'), 'r': ('#FCC0C4', '#E47890', '#A84468')}
STAGES = [['.a.', 'bab', 'bcb'], ['..a..', 'ababa', 'babab', '.ccc.'], ['...a...', 'a.aba.a', 'babybab', '.bcccb.']]


def flower(x, y, kind, stage):
    a, b, c = FLOWER[kind]
    rows = STAGES[stage] if stage is not None else ['ab', 'bc']
    return pk.sprite(rows, {'a': a, 'b': b, 'c': c, 'y': '#F8D050'}, x - len(rows[0]) // 2, y - len(rows) + 1)


def bridge(pl, k):
    f = {}
    for x in range(N):
        top = math.floor(arch(pl, x) + 0.5)
        deck = math.floor(arch(pl, x) + pl.tall + 0.5)
        s = [(top, 8.2), (deck, 5.0), (deck + 1, 3.2), (deck + 2, 1.0)]
        if x % 6 == 2:
            s += [(y, 5.6) for y in range(top + 1, deck)]
        else:
            s += [(top + 1, 3.4)]
        for y, t in s:
            g = sun(x, y, k)
            f[(x, y)] = pt(WOOD, t + 1.8 * g)
    return f


def reeds(pl):
    """Irises and grass on both banks, where the bridge comes to land."""
    f = {}
    for i, (x, h, lean) in enumerate([(0, 9, 0), (2, 7, 1), (4, 5, 1), (63, 10, 0), (61, 7, -1), (59, 5, -1)]):
        foot = pl.pond + 1
        for j in range(h):
            f[(x + (lean if j > h * 0.6 else 0), foot - j)] = pt(LEAF, 3.2 + 3.6 * j / h + noise(i, 0, 51))
    return f


# From above, flying to the left: at rest two pairs of wings swept back, in flight a blur.
AT_REST = ['...ww.ww', '..ww.ww.', 'hbbbbbbb', '..ww.ww.']
IN_FLIGHT = ['...www..', 'hbbbbbb.', '...www..']


def dragonfly(f, pl, k):
    """It flies in from the right, rests on a pad, and flies on to the left, over the water."""
    rx, ry = pl.rest
    if 28 <= k <= 33:
        x, y = rx + round((68 - rx) * pk.ease((34 - k) / 7)), ry - round((34 - k) * 2.2)
    elif 34 <= k <= 39:
        x, y = rx, ry
    elif 40 <= k <= 45:
        x, y = rx - round((rx + 6) * pk.ease((k - 39) / 7)), ry - round((k - 39) * 3.2)
    else:
        return
    still = 34 <= k <= 39
    rows = AT_REST if still else IN_FLIGHT
    for (px, py), ch in pk.sprite(rows, {c: c for c in 'whb'}, x - 3, y - [row[0] for row in rows].index('h')).items():
        if (px, py) in f:
            f[(px, py)] = {'h': '#183C88', 'b': '#3C90E0'}.get(ch) or mix(f[(px, py)], '#E0F4F4', 0.7 if still else 0.45)


PLACES = {a: Place(a) for a in (False, True)}
LEAVES = {a: build_leaves(p) for a, p in PLACES.items()}
RAFTS = {a: build_rafts(p) for a, p in PLACES.items()}


def picture(k, art):
    pl = PLACES[art]
    f = {}
    hang = strands(pl, k)
    for y in range(N):
        for x in range(N):
            q = (x, y)
            if y < pl.pond:
                t = LEAVES[art][q]
                f[q] = pt(LEAF, max(t, hang.get(q, 0)))
            elif q in RAFTS[art]:
                f[q] = pt(PAD, RAFTS[art][q] + 1.6 * sun(x, y, k))
            else:
                f[q] = pt(WATER, round(4 * (water_tone(x, y, k, pl) + 0.9 * sun(x, y, k))) / 4)
    pk.lay(f, bridge(pl, k), reeds(pl))
    for x, y, kind in pl.flowers:
        pk.lay(f, flower(x, y, kind, None))
    for x, y, kind in pl.opening:
        at = 5 + (x + 22) * 33 / 108
        g = pk.swell(k, at - 3, at + 5, 37, 45)
        pk.lay(f, flower(x, y, kind, 2 if g > 0.75 else 1 if g > 0.3 else 0))
    dragonfly(f, pl, k)
    return f


STILL = picture(0, False)


def frame(k, art):
    """Frame k. On the face the willow beside the clock keeps frame 0's strokes."""
    f = picture(k, art)
    if not art:
        f.update({q: c for q, c in STILL.items() if near_calm(*q)})
    return f


if __name__ == '__main__':
    problems, code = pk.build(SLUG, frame, META, ground='dark', n=FRAMES, speed_ms=SPEED)
    for version in ('face', 'art'):
        pk.key_frames(SLUG, (0, 12, 18, 24, 31, 36, 41, 47), version)
        pk.every_frame(SLUG, version)
    pk.panel_view(SLUG, (0, 20, 36))
    pk.finish(problems, code)
