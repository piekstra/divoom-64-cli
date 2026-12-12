"""starry-night: The Starry Night, which opens Artists II: Colour and Light.

After Vincent van Gogh, The Starry Night (1889), drawn by us from the painting's composition:
never copied, traced or sampled.

The picture. A night sky that flows. The great swirl turns in the middle of it, two arms of
pale strokes winding into one eye, with a smaller curl beside it to the right and a long wave
running under both; round them short strokes of ultramarine and cobalt follow the same flow.
Stars glow in rings of yellow and pale green, the biggest and whitest low beside the cypress,
and an orange crescent moon burns in its halo at the upper right. A dark cypress rises like a
flame at the left. A pale band of light lies along the horizon over blue rolling hills, and
the village sleeps at the foot with a few warm windows and one slim, plain spire.

Face and art. The art version has the whole composition in its true place. On the face the
swirl, the curl and the wave sit below row 26, the cypress keeps to x 0-10 and the moon to
x 55-63, and the sky behind the clock is the same strokes, still and in close deep blues.

The loop, 48 frames at 200 ms. All the time pale strokes travel slowly along the swirl's arms,
two stroke lengths a loop. Once a loop a soft wave of light crosses the swirl from left to
right; as it passes, each star's rings widen and glow in turn, the cypress's tip leans by a
pixel, and one window in the village warms. The moon's halo swells last, and the sky is quiet
again.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import painters_kit as pk  # noqa: E402
from painters_kit import N, noise, pt, mix, near_calm  # noqa: E402

SLUG = 'starry-night'
FRAMES, SPEED = 48, 200
META = {"title": "The Starry Night", "category": "creative",
        "description": "After Vincent van Gogh, The Starry Night (1889). The great swirl turns slowly, and a wave of "
                       "light crosses the sky, waking each star and then the moon. #vangogh #art #pixelart"}

pk.register_ramps({
    'pt_starry_sky': pk.make_ramp(['#111C54', '#1A3480', '#2C5CA8', '#5E98C8', '#A8CEC8', '#F0EEC4']),
    'pt_starry_hill': pk.make_ramp(['#0E1640', '#1C3470', '#34609C', '#6C9CB8']),
    'pt_starry_tree': pk.make_ramp(['#080C18', '#10201E', '#243A28', '#4C5830']),
})
SKY, HILL, TREE = 'pt_starry_sky', 'pt_starry_hill', 'pt_starry_tree'
INK = '#0A1030'

# The moon's crescent: its back to the left, its horns to the right, as before a dawn.
CRESCENT = ['...oo....', '..oo.....', '.ooo.....', 'ooo......', 'ooo......', 'ooo......', '.oooo..oo', '..oooooo.', '....oo...']
CRESCENT_FACE = ['..oo...', '.oo....', 'oo.....', 'oo.....', 'ooo...o', '.oooooo', '..oooo.']


# The wave of light: its front is at x = wave_x(k), from off the left edge to off the right.
def wave_x(k):
    return -14 + (k - 7) * 92 / 27


def wave(x, k, width=9.0):
    """How much of the wave of light is on column x in frame k, 0 to 1."""
    return math.exp(-((x - wave_x(k)) / width) ** 2)


# ---- where things are: (face, art)

class Place:
    def __init__(self, art):
        self.art = art
        s = pk.spiral
        if art:
            cx, cy, r, bx, by, br = 29, 23, 12.5, 47, 29, 7
            under = [(12, 40), (20, 38), (28, 39), (36, 39), (44, 40), (52, 38), (60, 34), (67, 31)]
            into = [(-3, 20), (4, 21), (11, 21)]
            self.stars = [(20, 5, 1), (32, 6, 0), (42, 4, 1), (3, 9, 1), (1, 27, 1), (20, 37, 2), (58, 25, 1), (45, 16, 0)]
            self.moon = (56, 9, CRESCENT, 15)
            self.horizon = 43
        else:
            cx, cy, r, bx, by, br = 31, 36, 10.0, 48, 38, 5.8
            under = [(10, 47), (20, 46.5), (30, 47), (40, 46), (50, 45), (58, 42), (67, 39)]
            into = [(8, 34), (14, 33)]
            self.stars = [(15, 40, 2), (57, 33, 0), (60, 23, 1), (42, 31, 0)]
            self.moon = (60, 9, CRESCENT_FACE, 9)
            self.horizon = 48
        squash, turns = (0.92, 1.2) if art else (0.8, 0.95)
        arm1 = s(cx, cy, r, 1.0, 200, turns, squash)
        arm2 = s(cx, cy, r, 1.0, 20, turns, squash)
        curl = s(bx, by, br, 0.8, 190, 1.5 if art else 1.2, 0.95)
        self.curves = [pk.curve(into + arm1[:1]) + arm1, arm2, curl, pk.curve(under)]


def build_sky(pl):
    """Everything still about the sky: for each pixel the curve it runs beside, or its own stroke."""
    near = [pk.along(c, 2.6) for c in pl.curves]
    far = [pk.along(c, 90) for c in pl.curves]
    every = [(x, y, c) for c in range(len(pl.curves)) for x, y in pl.curves[c]]

    def angle(x, y):
        i = min(range(len(pl.curves)), key=lambda c: abs(far[c].get((round(x), round(y)), (99, 0))[0]))
        pts = pl.curves[i]
        j = min(range(len(pts)), key=lambda j: (pts[j][0] - x) ** 2 + (pts[j][1] - y) ** 2)
        a, b = pts[max(0, j - 1)], pts[min(len(pts) - 1, j + 1)]
        d = math.hypot(pts[j][0] - x, pts[j][1] - y)
        t = math.atan2(b[1] - a[1], b[0] - a[0])
        # far from any curve the flow eases to a gentle roll
        w = max(0.0, min(1.0, (d - 4) / 10))
        g = 0.35 * math.sin(x / 9 + y / 14)
        return math.atan2((1 - w) * math.sin(t) + w * math.sin(g), (1 - w) * math.cos(t) + w * math.cos(g))
    area = [(x, y) for y in range(pl.horizon + 8) for x in range(N)]
    cut = pk.strokes(pk.lanes(area, angle), (3, 6), 4)
    sky = {}
    for q in area:
        x, y = q
        best = None
        for c, m in enumerate(near):
            if q in m and (best is None or abs(m[q][0]) < abs(best[1])):
                best = (c, *m[q])
        sky[q] = (best, noise(cut[q], 0, 3))
    return sky


def sky_tone(pl, sky, q, k):
    x, y = q
    best, grain = sky[q]
    low = max(0.0, min(1.0, (y - 4) / 40))
    quiet = not pl.art and y < 30
    t = 1.0 + 1.6 * low + (grain - 0.5) * (0.9 if quiet else 1.9)
    if best:
        c, off, s = best
        lane = math.floor(off + 0.5)
        body = (8.2, 6.2, 4.0, 2.6)[min(3, abs(lane))]
        if c == 3:
            body -= 1.0
        d = pk.dash(s, k, FRAMES, 8, 0.55, 2, noise(lane, c, 5))
        t = body + 1.7 * (d - 0.6) + 1.7 * wave(x, k)
    return round(t * 4) / 4


# ---- things in the sky

STARS = [(2, 4, 6), (2, 4, 8), (4, 6, 10)]      # px across: the heart, the yellow round it, the ring


def glaze(f, px, colour, share):
    """Lay a colour over the pixels px of a frame, letting what is under it show."""
    share = round(share * 16) / 16
    for q in px:
        if q in f and share > 0:
            f[q] = mix(f[q], colour, min(1.0, share))


def halo(f, cx, cy, d, colour, share, gaps=8):
    """A ring of short strokes round a light."""
    mid = 0.5 if d % 2 == 0 else 0.0
    for q in pk.ring(cx, cy, d):
        turn = math.floor((math.atan2(q[1] - cy - mid, q[0] - cx - mid) / (2 * math.pi) + 0.5) * gaps + 0.01 * d)
        glaze(f, [q], colour, share if turn % 2 else share * 0.55)


def star(f, sx, sy, size, g):
    """A star: a cream heart in yellow, a dim gap, then a ring of pale green strokes. g, 0 to 1:
    the ring widens by a pixel all round and everything glows."""
    heart, body, d = STARS[size]
    glaze(f, pk.disc(sx, sy, d + 2), '#3F86A8', 0.45 * g)
    halo(f, sx, sy, d + 2, '#A4DC94', 0.8 * g)
    glaze(f, pk.disc(sx, sy, d), '#3F86A8', 0.6)
    halo(f, sx, sy, d, '#C6DC90', 0.85)
    if size:
        glaze(f, pk.ring(sx, sy, d - 2), '#F0E078', 0.15 + 0.6 * g)
    else:
        glaze(f, pk.ring(sx, sy, d), '#F0E078', 0.5 * g)
    # the corners a small disc leaves are half filled, so that a star is round and no cross
    for across, colour in ((body, '#F6DA6C'), (heart, '#FFFBE0')):
        low = (across - 1) // 2
        square = [(sx - low + i, sy - low + j) for j in range(across) for i in range(across)]
        glaze(f, square, colour, 0.55 if across == 4 else 0.0)
        glaze(f, pk.disc(sx, sy, across), colour, 1.0)


def moon(f, pl, g):
    mx, my, shape, d = pl.moon
    glaze(f, pk.disc(mx, my, d + 2), '#4C94A8', 0.35 + 0.25 * g)
    halo(f, mx, my, d + 4, '#B8D8A0', 0.6 * g, 14)
    halo(f, mx, my, d + 2, '#B8D090', 0.3 + 0.4 * g, 12)
    glaze(f, pk.disc(mx, my, d), '#8CB890', 0.7)
    halo(f, mx, my, d, '#E8DC78', 0.75 + 0.2 * g, 14)
    glaze(f, pk.disc(mx, my, d - 2), '#F0D860', 0.85)
    halo(f, mx, my, d - 4, '#FFF4B0', 0.6 + 0.3 * g, 10)
    half = len(shape) // 2
    px = pk.sprite(shape, {'o': '#EE8420'}, mx - half, my - half)
    f.update({q: '#D0601C' if (q[0] - 1, q[1]) not in px and q[0] <= mx else c for q, c in px.items() if q in f})


# ---- the land

def land(pl):
    f = {}
    h = pl.horizon

    def far(x):
        return h + 5.5 - 5.5 * pk.ease((x - 22) / 42) + 1.3 * math.sin(x / 5.0)

    def mid(x):
        return h + 9 - 4.5 * pk.ease((x - 30) / 34) + 1.1 * math.sin(x / 4.2 + 2)
    for x in range(N):
        for y in range(h - 4, N):
            top, low = far(x), mid(x)
            if y >= low:
                t = 2.2 + 2.2 * noise((x + 2 * y) // 4, y, 8) + (2.5 if y < low + 1 else 0)
                f[(x, y)] = pt(HILL, round(t * 2) / 2)
            elif y >= top:
                t = 5.0 + 2.0 * noise((x + y) // 4, y, 6) + (2.6 if y < top + 1 else 0)
                f[(x, y)] = pt(HILL, round(t * 2) / 2)
            elif y >= top - 3.4:
                # the pale band of light that lies along the hills
                t = 7.6 + 1.6 * noise((x + y) // 5, y, 7) - (1.6 if y < top - 2.4 else 0)
                f[(x, y)] = pt(SKY, round(t * 2) / 2)
    return f


def flame(top, mid, wide, seed, foot=N - 1):
    """One cypress as rows {y: (left, right)}: a flame whose edges lick outwards as it narrows."""
    rows = {}
    for y in range(top, N):
        u = (y - top) / (foot - top)
        cx = mid + 1.1 * math.sin(y * 0.21 + seed) * min(1.0, 0.3 + u) * (1.2 - u)
        half = wide * u ** 0.75
        lick = [((y + o) % p) / p for p, o in ((11, seed), (9, seed + 4))]     # widens, then steps back in
        left, right = (half * (0.80 + 0.32 * v) for v in lick)
        rows[y] = (math.floor(cx - left + 0.5), math.floor(cx + right + 0.5))
    return rows


def trees(pl):
    """The cypress, and a smaller one at its side, still: strokes that climb and lean inwards."""
    out = {}
    for top, mid, wide, seed in ([(31, 14.5, 3.6, 2), (2, 8.5, 6.0, 1)] if pl.art else [(37, 8.6, 2.0, 2), (8, 4.6, 4.6, 1)]):
        rows = flame(top, mid, wide, seed)
        area = [(x, y) for x in range(N) for y in range(N - 1, top - 1, -1) if rows[y][0] <= x <= rows[y][1]]
        cut = pk.strokes(pk.lanes(area, lambda x, y: -math.pi / 2 - 0.035 * (x - mid) + 0.22 * math.sin(y / 4.0)), (4, 8), seed)
        for q in area:
            if not 0 <= q[0] < N:
                continue
            t = (0.6, 1.6, 2.6, 4.0, 5.2, 7.2)[int(6 * noise(cut[q], 1, seed))]
            edge = q[0] in rows[q[1]]
            out[q] = pt(TREE, min(t, 2) if edge else t)
    return out


def cypress(pl, lean):
    """The trees with the tall one's tip leaning: lean, 0 to 1, bends more of it by one pixel."""
    top = 2 if pl.art else 8
    return {(x + (y < top + round(10 * lean)), y): c for (x, y), c in TREES[pl.art].items()}


def house(f, x, base, w, h, roof, wall, tile, lit=None, gable=False):
    """A house: wall w x h standing on row `base`, a roof `roof` rows high over it; lit: windows."""
    top = base - h + 1
    for yy in range(top, base + 1):
        for xx in range(x, x + w):
            f[(xx, yy)] = mix(wall, INK, 0.35) if xx == x + w - 1 else wall
    for i in range(roof):
        yy = top - 1 - i
        a, b = (x - 1 + i, x + w - i) if gable else (x - 1 + (i + 1) // 2, x + w - (i + 1) // 2)
        for xx in range(a, b + 1):
            f[(xx, yy)] = mix(tile, '#A8C4C0', 0.22) if i == roof - 1 else mix(tile, INK, 0.3) if i == 0 else tile
    for xx, yy, c in lit or []:
        f[(xx, yy)] = c


def bush(f, cx, cy, d, t=3):
    for q in pk.disc(cx, cy, d):
        up = (q[1] - cy) < 0
        f[q] = pt('pt_green', t + (1.5 if up else 0) + (1 if noise(q[0] // 2, q[1], 9) > 0.6 else 0))


def village(pl, warm):
    f = {}
    b = 61
    for y in range(57, N):
        for x in range(N):
            f[(x, y)] = pt('pt_green', 1.5 + round(2 * noise((x + y) // 3, y, 12)) / 2)
    gold, amber = '#FFD85C', '#F0A834'
    wall, pale, dark = '#4A6C98', '#7C98AC', '#34507C'
    blue, rust, slate = '#24386C', '#7C4838', '#2C4C6C'
    # olive trees on the slope behind, in the hills' own blue
    for x, y, d in ((16, 57, 5), (28, 55, 4), (40, 54, 5), (45, 52, 4), (53, 52, 5), (62, 51, 5), (59, 55, 4)):
        for q in pk.disc(x, y, d):
            f[q] = pt('pt_teal', 2.0 + (1.2 if q[1] < y else 0) + (0.8 if noise(q[0] // 2, q[1], 9) > 0.6 else 0))
    house(f, 46, 56, 6, 2, 2, dark, slate, [(48, 56, amber)])
    house(f, 56, 56, 6, 2, 2, wall, blue, [(58, 56, gold)])
    bush(f, 43, 56, 5)
    bush(f, 54, 57, 4)
    # the church: a nave, a tower and a slim plain spire
    sx = 32
    for y in range(44 if pl.art else 46, 54):
        for x in (sx,) if y < (48 if pl.art else 49) else (sx, sx + 1) if y < 52 else (sx - 1, sx, sx + 1, sx + 2):
            f[(x, y)] = '#16224E' if x > sx or y < 48 else '#4468A0'
    for y in range(54, 60):
        for x in (sx - 1, sx, sx + 1, sx + 2):
            f[(x, y)] = pale if x < sx + 1 else wall
    f[(sx, 56)] = f[(sx, 57)] = amber
    house(f, 35, 59, 8, 3, 3, wall, blue, [(38, 58, gold), (41, 58, gold)])
    house(f, 18, 60, 6, 3, 2, wall, slate, [(20, 59, gold)])
    house(f, 25, 59, 5, 3, 3, pale, rust, [(27, 58, gold), (27, 57, gold)], gable=True)
    house(f, 47, 61, 7, 3, 2, pale, blue, [(49, 60, mix(amber, '#FFF0A0', warm)), (50, 60, mix(amber, '#FFF0A0', warm))])
    house(f, 57, 61, 6, 3, 2, wall, rust, [(59, 60, gold)])
    for x, y, d in ((14, 60, 6), (23, 62, 4), (31, 62, 4), (44, 62, 5), (55, 62, 4), (36, 63, 4)):
        bush(f, x, y, d)
    return {q: c for q, c in f.items() if 0 <= q[0] < N and 0 <= q[1] < N}


PLACES = {art: Place(art) for art in (False, True)}
SKIES = {art: build_sky(p) for art, p in PLACES.items()}
TREES = {art: trees(p) for art, p in PLACES.items()}
LANDS = {art: land(p) for art, p in PLACES.items()}


def picture(k, art):
    pl = PLACES[art]
    f = {q: pt(SKY, sky_tone(pl, SKIES[art], q, k)) for q in SKIES[art]}
    for sx, sy, d in pl.stars:
        star(f, sx, sy, d, wave(sx - 5, k, 11))
    moon(f, pl, pk.swell(k, 30, 36, 37, 45))
    pk.lay(f, LANDS[art], village(pl, pk.swell(k, 24, 29, 33, 41)),
           cypress(pl, pk.swell(k, 8, 14, 18, 26)))
    return f


STILL = picture(0, False)


def frame(k, art):
    """Frame k. On the face the sky beside the clock keeps frame 0's strokes."""
    f = picture(k, art)
    if not art:
        f.update({q: c for q, c in STILL.items() if near_calm(*q)})
    return f


if __name__ == '__main__':
    problems, code = pk.build(SLUG, frame, META, ground='dark', n=FRAMES, speed_ms=SPEED)
    for version in ('face', 'art'):
        pk.key_frames(SLUG, (0, 8, 14, 20, 26, 32, 37, 44), version)
        pk.every_frame(SLUG, version)
    pk.panel_view(SLUG, (0, 20, 37))
    pk.finish(problems, code)
