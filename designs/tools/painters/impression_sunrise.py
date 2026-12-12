"""impression-sunrise: Impression, Sunrise, in Artists II: Colour and Light.

After Claude Monet, Impression, Sunrise (1872), drawn by us from the painting's composition:
never copied, traced or sampled.

The picture. The port of Le Havre in a blue-grey and violet haze. One small orange sun, flat and
clean, hangs right of the middle, and its broken reflection comes down the water in short level
touches. Left of it a dark rowing boat with two people in it, one standing at a long oar; behind
it, towards the left, a second boat the haze has nearly taken. Along the horizon stand ghosts a
tone or two darker than the air: ships' masts with their sloping stays at the left, chimneys and
a crane's slanting jib at the right. Loose strokes of peach and rose lie in the sky.

Face and art. The art version has the composition in its true place, the sun in a pale sky
brushed with peach. On the face the horizon is lower, the sun sits below row 28, and the sky
behind the clock is the same strokes in a deeper slate blue, still.

The loop, 48 frames at 200 ms. The sun climbs three pixels as its light warms from deep to bright
orange, and the reflection reaches further down the water, its touches drifting sideways by a
pixel. The boat goes four pixels to the left on two long strokes of the oar and dips once. Then
the mist thickens: behind it the sun fades and sinks to where it was, the reflection draws in,
and the boat drifts back. A thread of smoke rises from one chimney all the while.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import painters_kit as pk  # noqa: E402
from painters_kit import N, noise, mix, near_calm, stops_colour  # noqa: E402

SLUG = 'impression-sunrise'
FRAMES, SPEED = 48, 200
META = {"title": "Impression, Sunrise", "category": "creative",
        "description": "After Claude Monet, Impression, Sunrise (1872). An orange sun climbs through the harbour mist, its "
                       "reflection reaches down the water, and a rowing boat slips past. #monet #art #pixelart"}

HAZE = '#93A1B2'        # what the mist is made of
GHOST = '#50688A'       # the harbour
DARK, DARKER, HEAD = '#1C2E46', '#12203A', '#4C4858'     # the boat and the two in it
CHIMNEY = 56            # the left edge of the one that smokes
DEEP, BRIGHT = '#E2502A', '#FF7420'     # the sun, veiled and clear


class Place:
    def __init__(self, art):
        self.art = art
        if art:
            self.horizon, self.sun, self.boat, self.far = 30, (41.0, 21.5), (19, 41), (7, 35)
            self.sky = [(0, '#5F7896'), (10, '#7289A4'), (22, '#8A9BAF'), (30, '#94A2B2')]
        else:
            self.horizon, self.sun, self.boat, self.far = 43, (43.0, 37.5), (19, 49), (5, 46)
            self.sky = [(0, '#33486A'), (12, '#3C5475'), (25, '#425A7A'), (35, '#7689A0'), (43, '#8E9DAF')]
        h = self.horizon
        self.water = [(h, '#8496A8'), (h + 6, '#6C869A'), (h + 16, '#54748A'), (63, '#436278')]


# ---- what is still

def brush(f, strokes, seed, box, pick, lengths=(5, 13), slope=0.3):
    """Loose strokes, each a soft-ended line one or two pixels thick laid thinly over what is there.
    pick(x, y, r): a stroke's colour and how thickly it lies, or None."""
    x0, y0, x1, y1 = box
    for i in range(strokes):
        x = x0 + noise(i, 1, seed) * (x1 - x0)
        y = y0 + noise(i, 2, seed) * (y1 - y0)
        got = pick(x, y, noise(i, 3, seed))
        if not got:
            continue
        colour, thick = got
        n = lengths[0] + int(noise(i, 4, seed) * (lengths[1] - lengths[0]))
        lean = (noise(i, 5, seed) - 0.62) * 2 * slope
        for row in range(1 + (noise(i, 6, seed) > 0.45)):
            for j in range(n):
                q = (int(x + j - n / 2), int(math.floor(y + row + lean * (j - n / 2) + 0.5)))
                if q in f and y0 <= q[1] <= y1:
                    soft = min(1.0, (min(j, n - 1 - j) + 1) / 3)
                    f[q] = mix(f[q], colour, thick * soft)


def ghost(f, px, share):
    for q in px:
        if q in f:
            f[q] = mix(f[q], GHOST, share)


def harbour(f, pl):
    """Ships at the left, chimneys and a crane at the right: no yard crosses a mast."""
    h = pl.horizon
    # the far quays, broken, with a gap where the light comes through
    for x in range(N):
        near = pk.ease((30 - x) / 10) + pk.ease((x - 47) / 8)
        tall = 1 + near + 2 * noise(x // 4, 7, 3)
        ghost(f, [(x, y) for y in range(int(h - tall), h + 1)], (0.16 + 0.36 * near) * (0.75 + 0.4 * noise(x // 3, 8, 3)))
    up, thick = (1.0, 1.0) if pl.art else (0.85, 1.25)
    for x, top, share in ((3, 11, 0.5), (9, 17, 0.75), (15, 14, 0.65), (22, 10, 0.5)):
        t = round(top * up)
        for y in range(h - t, h - 1):       # a mast, thinning into the haze
            ghost(f, [(x, y)], thick * share * (0.45 + 0.55 * (y - h + t) / t))
        for side, wide in ((1, t // 3), (-1, t // 4)):      # its stays, sloping to the deck
            ghost(f, [q for q in pk.line(x + side, h - t + 3, x + side * wide, h - 3)], thick * share * 0.34)
    for x0, x1 in ((6, 13), (14, 20)):      # their hulls
        ghost(f, pk.rect(x0, h - 2, x1, h - 1, None), 0.4)
        ghost(f, pk.rect(x0 + 1, h, x1 - 1, h, None), 0.4)
    for x, t, w, share in ((CHIMNEY, 10, 2, 0.75), (61, 7, 2, 0.5)):
        ghost(f, pk.rect(x, h - round(t * up), x + w - 1, h - 1, None), share)
    ghost(f, pk.rect(54, h - 3, 63, h, None), 0.35)
    ghost(f, pk.line(53, h - 2, 49, h - round(9 * up)), 0.6)       # the crane: a slanting jib and its foot
    ghost(f, pk.rect(52, h - 3, 53, h, None), 0.45)


def still(pl):
    """The sky, the harbour and the water, as they stand all through the loop."""
    f = pk.ground(pl.sky)
    h, art = pl.horizon, pl.art

    def sky(x, y, r):
        u = y / h
        base = stops_colour(pl.sky, min(h, max(0, int(y))))
        if not art and y < 27:      # behind the clock: close slate tones, a breath of violet
            return [('#5A5680', 0.35), (mix(base, '#1E3052', 0.35), 0.6), (mix(base, '#7C94B0', 0.18), 0.5)][int(r * 3)]
        warm = 0.46 - 0.16 * u if art else 0.34
        if r < warm:
            return (('#E8B49C', 0.50) if r < warm * 0.5 else ('#C49AA4', 0.5))
        return ((mix(base, '#4E6A90', 0.5), 0.5) if r < 0.8 else (mix(base, '#B8C4CC', 0.5), 0.5))
    brush(f, 140 if art else 170, 14 if art else 11, (0, 0, 63, h), sky, (7, 17) if art else (5, 13), 0.22 if art else 0.3)
    harbour(f, pl)

    cut = pk.touches([(x, y) for y in range(h + 1, N) for x in range(N)], (4, 10), 5)
    for (x, y), i in cut.items():
        low = (y - h) / (N - h)
        base, r = stops_colour(pl.water, y), noise(i, 1, 6)
        c = base
        if r < 0.16 + 0.12 * low:
            c = mix(base, '#2C4A68', 0.45)
        elif r < 0.45:
            c = mix(base, '#2C4A68', 0.18)
        elif r > 0.90:
            c = mix(base, '#C8A8AC', 0.34 * (1 - 0.5 * low))
        elif r > 0.68:
            c = mix(base, '#A4B8C0', 0.28)
        f[(x, y)] = c
    # the harbour's own reflection, broken
    for (x, y), i in cut.items():
        d = y - h
        if d <= 5 and (x < 27 or x > 50) and noise(i, 2, 6) > 0.25 + 0.1 * d:
            f[(x, y)] = mix(f[(x, y)], GHOST, 0.4 - 0.05 * d)
    second_boat(f, pl)
    return f


def second_boat(f, pl):
    x, y = pl.far
    for q in pk.disc(x + 4, y + 2, 9):      # paler water round it, so that it stands clear of the quay's reflection
        if q[1] > pl.horizon + 1:
            f[q] = mix(f[q], stops_colour(pl.water, pl.horizon + 2), 0.6)
    rows = ['.....a....', '....aa....', '..a.aa....', 'b.aaaa...b', 'bbbbbbbbbb', '.bbbbbbbb.']
    for q, share in pk.sprite(rows, {'a': 0.75, 'b': 0.85}, x, y - 1).items():
        f[q] = mix(f[q], '#3C5474', share)
    for q in pk.rect(x + 2, y + 5, x + 8, y + 5, None):
        f[q] = mix(f[q], '#3C5474', 0.35)


# ---- what moves

def clear(k):
    """The sun's story: 0 low and deep, 1 high and bright."""
    return pk.swell(k, 5, 20, 27, 42)


def mist(k):
    """How far the mist has thickened."""
    return pk.swell(k, 27, 36, 37, 47)


def cover(lo, hi, i):
    """How much of pixel i lies between two places."""
    return max(0.0, min(hi, i + 0.5) - max(lo, i - 0.5))


def glaze(f, q, colour, share):
    share = round(share * 24) / 24
    if share > 0 and q in f:
        f[q] = mix(f[q], colour, min(1.0, share))


def sun(f, pl, k):
    g, m = clear(k), mist(k)
    sx, sy = pl.sun[0], pl.sun[1] - 3 * g
    for y in range(N):
        fade = 1.0 if pl.art else pk.ease((y - 27) / 4)
        for x in range(N):
            d = math.hypot((x - sx) / 1.25, y - sy)
            if y < pl.horizon and d < 13:
                glaze(f, (x, y), '#F2A67C', fade * (0.34 + 0.22 * g - 0.16 * m) * (1 - d / 13) ** 1.3)
    colour = mix(DEEP, BRIGHT, round(g * 8) / 8)
    for y in range(int(sy) - 5, int(sy) + 6):
        for x in range(int(sx) - 5, int(sx) + 6):
            part = sum(math.hypot(x + i / 4 - sx, y + j / 4 - sy) <= 3.45 for i in (-1.5, -.5, .5, 1.5)
                       for j in (-1.5, -.5, .5, 1.5)) / 16
            glaze(f, (x, y), mix(colour, '#A8A0AA', round(0.55 * m * 16) / 16), part)


def reflection(f, pl, k):
    g, m = clear(k), mist(k)
    h, sx = pl.horizon, pl.sun[0]
    deep = 60 - h
    for y in range(h + 2, 61):
        u = (y - h) / deep
        if (y - h) % 3 == 1 and u < 0.9:       # the water between two touches
            continue
        reach = pk.ease((0.45 + 0.75 * g - u) / 0.28)
        half = 1.0 + 2.4 * noise(y, 1, 21) * (0.6 + 0.6 * u) + 0.5 * g
        mid = sx + (noise(y, 2, 21) - 0.5) * (1.5 + 4.0 * u) + 0.8 * math.sin(2 * math.pi * (k / FRAMES + noise(y, 3, 21)))
        colour = mix(DEEP, BRIGHT, round(g * 8) / 8) if noise(y, 4, 21) < 0.68 else '#FFA468'
        for x in range(int(mid - half) - 1, int(mid + half) + 3):
            glaze(f, (x, y), colour, cover(mid - half, mid + half, x) * reach * (0.95 - 0.2 * u) * (1 - 0.5 * m))


def smoke(f, pl, k):
    """A pale thread from the chimney, leaning right as it rises and swaying slowly."""
    top = pl.horizon - (11 if pl.art else 9)
    tall = 17 if pl.art else 18
    for y in range(max(0, top - tall), top + 1):
        up = top - y
        mid = CHIMNEY + 0.6 + up * 0.26 + 0.9 * math.sin(up / 2.8 - 2 * math.pi * k / FRAMES) * min(1, up / 5)
        wide = 0.8 + up * 0.07
        body = 0.34 + 0.2 * pk.dash(up, k, FRAMES, 10, 0.55, 2, 0.0, 4.0)
        for x in range(48 if pl.art else 55, N):
            glaze(f, (x, y), '#D0CCD4', body * cover(mid - wide, mid + wide, x) * (1 - up / (tall + 1)) ** 0.7 * (1.0 if pl.art else 0.8))


def veil(f, pl, k):
    """The mist along the horizon, thickest over the far quays."""
    m = mist(k)
    for y in range(N):
        near = math.exp(-((y - pl.horizon + 2) / 9.0) ** 2)
        if not pl.art:
            near *= pk.ease((y - 27) / 5)
        for x in range(N):
            glaze(f, (x, y), HAZE, m * 0.5 * near)


# The boat, going left. Two people: one bent forward on the thwart, one standing at the stern with a
# long oar. B hull, p person, h head; the oar is drawn apart.
BOAT = ['........hh.....',
        '........hh.....',
        '.......pppp....',
        '...hh..ppppp...',
        '...hh...ppp....',
        '...ppp..ppp....',
        'B..pppp..pp...B',
        'BBBBBBBBBBBBBBB',
        '.BBBBBBBBBBBBB.',
        '..BBBBBBBBBBB..']
OARS = {'rest': (11, 3, 17, 10), 'out': (11, 3, 19, 8), 'pull': (11, 3, 15, 11)}


def place_of(k, steps):
    """The value in force at frame k of [(from frame, value)]."""
    return [v for at, v in steps if at <= k][-1]


def boat(f, pl, k):
    dx = place_of(k, [(0, 0), (11, -1), (14, -2), (21, -3), (24, -4), (32, -3), (36, -2), (40, -1), (44, 0)])
    dy = place_of(k, [(0, 0), (27, 1), (30, 0)])
    oar = place_of(k, [(0, 'rest'), (7, 'out'), (11, 'pull'), (15, 'rest'), (18, 'out'), (21, 'pull'), (25, 'rest')])
    x0, y0 = pl.boat[0] + dx, pl.boat[1] + dy
    # its shadow on the water, broken
    for j, (a, b, share) in enumerate(((1, 14, 0.6), (3, 10, 0.4), (5, 13, 0.25))):
        for x in range(a, b):
            glaze(f, (x0 + x, pl.boat[1] + 10 + j), DARK, share)
    a, b, c, d = OARS[oar]
    for q in pk.line(x0 + a, y0 + b, x0 + c, y0 + d):
        glaze(f, q, DARK, 0.85)
    pk.lay(f, pk.sprite(BOAT, {'B': DARKER, 'p': DARK, 'h': HEAD}, x0, y0))


PLACES = {art: Place(art) for art in (False, True)}
GROUNDS = {art: still(p) for art, p in PLACES.items()}


def picture(k, art):
    pl, f = PLACES[art], dict(GROUNDS[art])
    smoke(f, pl, k)
    veil(f, pl, k)
    sun(f, pl, k)
    reflection(f, pl, k)
    boat(f, pl, k)
    return f


STILL = picture(0, False)


def frame(k, art):
    """Frame k. On the face the sky beside the clock keeps frame 0's strokes."""
    f = picture(k, art)
    if not art:
        f.update({q: c for q, c in STILL.items() if near_calm(*q)})
    return f


if __name__ == '__main__':
    problems, code = pk.build(SLUG, frame, META, ground='dark', n=FRAMES, speed_ms=SPEED, keep=(DEEP, BRIGHT, DARK, DARKER, HEAD))
    for version in ('face', 'art'):
        pk.key_frames(SLUG, (0, 9, 13, 20, 26, 32, 37, 42), version)
        pk.every_frame(SLUG, version)
    pk.panel_view(SLUG, (0, 24, 37))
    pk.finish(problems, code)
