"""salt-flat-mirror: Salt Flat Mirror, a design of Wild Places (2027-05-15).

The picture. A salt flat under a few centimetres of still water, as at Uyuni in the wet
season, doubles the sky. Great piled cumulus stand over a low horizon, rounded and bold:
cream and peach where the low evening sun on the left reaches them, lavender in their folds
and undersides. The sky is clear turquoise overhead, paling through mint to peach and soft
pink. The horizon is a thin range of blue-violet mountains on a hairline of white salt, and
below that line everything stands again upside down, a shade deeper and cooler. A small red
four-wheel-drive with a cream roof, a spare wheel and three bundles on its roof rack crosses the water on
its own reflection. Along the front edge the salt's hexagons show faintly through.

The loop, 48 frames at 200 ms (9.6 s). One story: the jeep drives in from the left edge, over
the panel 2 whole pixels a frame and out at the right, its reflection moving exactly with
it. Behind it a low V of ripples spreads, pulls the mirrored rows aside and heals. The clouds
hold their shapes and only warm and settle once, and their reflections with them. When the
jeep has gone the evening star comes out, with its own reflection on the art, and fades.

No pixel flickers: a ripple brightens a pixel once as it passes, then darkens it and lets it
recover in steps too small to count, and along each row
of the jeep the brightness falls once and rises once (the window posts match the glass, the
bundles and the body match along their rows), except the two wheels, set 8 px apart.

The face. The clock and date sit on the open turquoise sky. The horizon is at row 42, the
middle clouds stay below row 28, and the tall ones rise only in the side columns. The art
version has its horizon at row 34, and one towering cloud fills the sky and the water.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wild_kit as wk  # noqa: E402
from wild_kit import N, mix, noise, smoothstep  # noqa: E402

SLUG = 'salt-flat-mirror'
FRAMES = 48
SPEED = 200
META = {"title": "Salt Flat Mirror", "category": "nature",
        "description": "A red jeep crosses a flooded salt flat that mirrors great evening clouds. "
                       "#saltflat #reflection #pixelart"}

# The sky by its height above the horizon (0 at the horizon, 1 at the panel's top).
SKY = [(0.0, '#FFC4B4'), (0.12, '#FFD2B2'), (0.26, '#F8E4C4'), (0.42, '#CDEBD2'), (0.62, '#94DED4'),
       (0.82, '#62CCD0'), (1.0, '#46BACA')]
# A cloud's tones, shade to light, at rest and at the evening's warmest.
CLOUD = ['#7C76B4', '#9488C2', '#B09CCC', '#CFB2D0', '#EEC8CA', '#FFDCC4', '#FFEED8', '#FFFBF0']
WARM = ['#8C70AC', '#A880B6', '#C890BA', '#E6A4B6', '#FFB8A4', '#FFCC9C', '#FFE0AE', '#FFF2CC']
WARM_LEVELS = 8
MOUNTAIN = ['#8C88C0', '#6C6CAC']       # the far range: its lit crest, its body
SALT = '#FFF6EC'
WATER = '#1C8CB0'                       # what the water lays over the mirrored sky
WATER_LOW = '#D87C9C'                   # over the peach sky near the horizon
WATER_CLOUD = '#A06CBC'                 # and over mirrored clouds, so they stay warm, not grey
REFLECTED = '#C88CA8'                   # and over the jeep
CREST = '#FFF4E6'                       # a ripple catching the low sun
TROUGH = '#6A6CB8'                      # the ruffled water behind it
STAR = '#FFFFF4'

# Side view, driving right. Brightness falls once and rises once along every row but the
# wheels' (see the docstring).
JEEP = ["...bb.........",
        "..bbbttmm.....",
        ".nnnnnnnnnn...",
        ".rrrrrrrrrr...",
        ".Rggpggpggg...",
        "kRggpggpgggg..",
        "kRRRRRRRRRRRRh",
        "kddddddddddddd",
        "xxwwwxxxxxwwwx",
        "..www.....www."]
JEEP_COLOURS = {'b': '#F2C25C', 't': '#D8744A', 'm': '#2A8A80', 'k': '#3A2A3C', 'r': '#FFE6C0',
                'R': '#E83A26', 'g': '#24485C', 'p': '#7A2024', 'd': '#BE2A22', 'h': '#FFF0B8',
                'x': '#AA2620', 'n': '#6A3440', 'w': '#26202E'}
JEEP_W, JEEP_H = len(JEEP[0]), len(JEEP)
START, STEP = 5, 2                      # the first frame it shows in, and its pixels a frame
HEAL = 7.0                              # frames a ripple takes to die away

FACE = dict(
    horizon=42, contact=49, star=(5, 7),
    # (centre x, centre y, radius), back to front; a cloud's base is its last number
    clouds=[
        (39, [(64, 14, 6.5), (66, 20, 7), (61.5, 19.5, 5.3), (62, 26, 6.6), (61, 31, 5.5), (66, 33, 7),
              (51, 35, 6), (56, 36, 7), (45, 37, 4.5), (61, 38, 6)]),
        (39, [(-2, 24, 7.5), (3, 28, 6.5), (0, 33, 8), (9, 34, 5.5), (16, 34.5, 6), (5, 37, 6),
              (12, 38, 5), (22, 37, 4.5)]),
        (39, [(31, 37, 3.4), (35, 36.5, 4), (39, 38, 3)]),
    ],
    peaks=[(9, 3.4, 10), (24, 2.5, 9), (36, 1.6, 8), (48, 3.2, 10), (60, 2.4, 11)])

ART = dict(
    horizon=34, contact=41, star=(8, 8),
    clouds=[
        (31, [(1, 23, 6), (-2, 27, 7), (7, 26, 5), (3, 30, 6), (12, 29, 4)]),
        (31, [(65, 19, 6), (62, 24, 6), (66, 28, 7), (60, 30, 5)]),
        (31, [(37, 12, 6), (31, 15, 5.5), (43, 16, 6.5), (36, 19, 7), (26, 20, 5.5), (49, 21, 5.5),
              (31, 23, 7), (43, 23, 7), (21, 26, 5.5), (54, 26, 5), (37, 28, 7), (27, 29, 6),
              (48, 29, 6), (17, 30, 3.5), (57, 30, 3.5)]),
    ],
    peaks=[(5, 3.0, 9), (17, 2.2, 8), (33, 1.5, 9), (47, 2.6, 9), (59, 3.3, 9)])


def sky_colour(y, H):
    """The sky at row y for a horizon at row H."""
    return wk.sky_colour([(s * 100, c) for s, c in SKY], 100 * max(0.0, (H - y) / H))


def cloud_tones(clouds):
    """Each cloud pixel's tone, {(x, y): 0..7}: rounded heads laid back to front, each lit from
    the upper left, darkening toward the cloud's flat base."""
    out = {}
    lx, ly, lz = -0.46, -0.62, 0.63
    for base, heads in clouds:
        top = min(cy - r for _, cy, r in heads)
        for (cx, cy, r) in heads:
            for y in range(max(0, int(cy - r - 1)), min(base, int(cy + r + 2))):
                for x in range(max(0, int(cx - r - 1)), min(N, int(cx + r + 2))):
                    dx, dy = (x + 0.5 - cx) / r, (y + 0.5 - cy) / r
                    d = dx * dx + dy * dy
                    if d > 1.0:
                        continue
                    lit = dx * lx + dy * ly + math.sqrt(1 - d) * lz
                    low = (y - top) / max(1.0, base - top)
                    t = 1.9 + 5.4 * lit - 2.0 * low ** 1.8
                    out[(x, y)] = max(0, min(7, int(round(t))))
    # no lone specks: a pixel unlike all its neighbours takes their middle tone
    for q in list(out):
        near = sorted(out[p] for p in ((q[0] - 1, q[1]), (q[0] + 1, q[1]), (q[0], q[1] - 1), (q[0], q[1] + 1))
                      if p in out)
        if len(near) >= 3 and (out[q] > near[-1] or out[q] < near[0]):
            out[q] = near[len(near) // 2]
    return out


def mountain_top(x, L):
    """How many rows the far range stands above the salt at column x."""
    return int(max([1.0] + [1.0 + h * (1 - abs(x + 0.5 - px) / w) for px, h, w in L['peaks']]))


def hexagon_edge(x, y):
    """Whether pixel (x, y) lies on a ridge between two salt polygons: a honeycomb seen at a low
    angle, its cells flat-topped, and wider and deeper toward the viewer."""
    def cell(px, py):
        z = 36.0 / (py - 27.0)                          # 1 at the front edge, growing away
        u, v = (px - 33.0) * z / 10.0, (z - 1.0) * 6.6
        best = None
        for i in range(int(u) - 2, int(u) + 3):
            sv = 0.5 * (i % 2)
            j = round(v - sv)
            for jj in (j - 1, j, j + 1):
                d = ((u - i) * 0.866) ** 2 + (v - jj - sv) ** 2
                if best is None or d < best[0]:
                    best = (d, i, jj)
        return best[1:]
    me = cell(x + 0.5, y + 0.5)
    return me != cell(x + 0.5, y + 1.5) or (me != cell(x + 1.5, y + 0.5) and me == cell(x + 0.5, y - 0.5))


def jeep_cells(k, contact):
    """The jeep and its mirror image in frame k: ({(x, y): char}, {(x, y): char}). The row
    between them is the waterline, as the salt line is the landscape's."""
    x0 = -JEEP_W + STEP * (k - START + 1)
    up, down = {}, {}
    for j, row in enumerate(JEEP):
        for i, ch in enumerate(row):
            if ch != '.' and 0 <= x0 + i < N:
                up[(x0 + i, contact - (JEEP_H - 1) + j)] = ch
                down[(x0 + i, contact + JEEP_H + 1 - j)] = ch
    return up, down


def ripple_age(x, y, k, contact):
    """Frames since the jeep's V reached pixel (x, y), negative before it does: the V runs back from the rear
    wheels, opening one row every 3 px toward us and every 4 px away."""
    j = y - contact - 1
    lag = JEEP_W + 1 + (3.0 * j if j >= 0 else -4.0 * j)
    passed = START - 1 + (x + lag) / STEP
    return k - passed


def paint(v):
    L = ART if v.art else FACE
    n, H, contact = v.n, L['horizon'], L['contact']
    for y in range(N):
        for x in range(N):
            v.back.put(x, y, wk.C(sky_colour(y, H)))
    tones = cloud_tones(L['clouds'])
    star = L['star']

    def above(x, y, w):
        """The still picture above the salt line at (x, y), the light at warmth level w."""
        x = max(0, min(N - 1, x))
        up = mountain_top(x, L)
        if H - y <= up:
            return MOUNTAIN[0] if H - y > mountain_top(x - 2, L) else MOUNTAIN[1]
        t = tones.get((x, y))
        if t is None:
            return sky_colour(y, H)
        return mix(CLOUD[t], WARM[t], w / WARM_LEVELS)

    def water(c, x, y):
        """What the water makes of colour c, mirrored from column x: a little deeper, more so
        toward us."""
        cloudy = (max(0, min(N - 1, x)), 2 * H - y) in tones
        veil = WATER_CLOUD if cloudy else mix(WATER_LOW, WATER, smoothstep((y - H) / (0.5 * H)))
        return mix(c, veil, 0.14 + 0.04 * min(3, (y - H) // 7))

    frames = []
    for k in range(n):
        w = round(WARM_LEVELS * wk.swell(k, n))
        s = smoothstep(1 - abs((k + n / 2) % n - n / 2) / 6.0)        # the star, round the seam
        calm = smoothstep((n - k) / 6.0)        # the last ripples die away once the jeep is gone
        f = {}
        for y in range(H):
            for x in range(N):
                f[(x, y)] = above(x, y, w)
        for x in range(N):
            f[(x, H)] = SALT
        if s > 0:
            f[star] = mix(f[star], STAR, s)
        for y in range(H + 1, N):
            sy = 2 * H - y
            for x in range(N):
                # the jeep's V: the mirrored row slips aside, then settles back
                reach = y - contact - 1
                dx, a = 0, 0.0
                if -5 <= reach <= 9:
                    age = ripple_age(x, y, k, contact)
                    if 0 <= age < HEAL:
                        a = calm * (1 - age / HEAL) * (1 - abs(reach) / 12.0)
                        dx = int(round(2.8 * a)) * (1 if (y // 2) % 2 else -1)
                c = above(x + dx, sy, w)
                if (x + dx, sy) == star and s > 0:
                    c = mix(c, STAR, 0.8 * s)
                c = water(c, x + dx, y)
                if y >= 54 and hexagon_edge(x, y):
                    c = mix(c, SALT, 0.10 + 0.035 * (y - 54))
                if a and age < 1.5:
                    c = mix(c, CREST, calm * (0.95 - 0.06 * abs(reach)))     # the V's bright leading edge
                elif a:
                    c = mix(c, TROUGH, 0.42 * a)                    # the ruffled water inside it
                f[(x, y)] = c
        up, down = jeep_cells(k, contact)
        for q, ch in down.items():
            f[q] = mix(JEEP_COLOURS[ch], REFLECTED, 0.26)
        for x in {q[0] for q in up}:
            f[(x, contact + 1)] = mix(f[(x, contact + 1)], CREST, 0.6)
        for q, ch in up.items():
            f[q] = JEEP_COLOURS[ch]
        frames.append({q: c for q, c in f.items() if v.free(*q)})
    wk.press(v, frames, 'mirror', role='anim')


if __name__ == '__main__':
    sky = [(y, sky_colour(y, FACE['horizon'])) for y in range(30)]
    _, problems, code = wk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED,
                                 background={"gradient": [SKY[-1][1], SKY[4][1]]},
                                 keep=tuple(JEEP_COLOURS.values()),
                                 skies={'turquoise evening': sky})
    wk.review(SLUG, face_keys=(3, 16, 24, 40), art_keys=(3, 16, 24, 40))
    wk.crop_view(SLUG, (0, 36, 63, 63), range(14, 46, 8), 'face', scale=8, name='crop-wake.png')
    wk.crop_view(SLUG, (0, 28, 63, 63), range(14, 46, 8), 'art', scale=8, name='crop-wake-art.png')
    wk.finish(problems, code)
