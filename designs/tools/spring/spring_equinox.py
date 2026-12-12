"""spring-equinox: Equinox, the seventh design of Spring Arrives (2027-03-21).

The picture. A spring meadow split down the middle, half day and half night, in balance.
On the left a soft blue morning sky; a low sun sits just above the rolling hills, and the
grass in front is fresh green, dotted with tulips, crocuses and daisies. On the right the
same meadow lies under a deep blue night: a pale moon hangs just above the hills at the
same height as the sun, a few soft stars show, and the grass is a moonlit blue-green with
its flowers closed into buds. The hills, the meadow and its flowers mirror each other
across the middle. The two halves meet in a soft vertical blend a few pixels wide, and on
that seam stands a single young tree in fresh leaf and white blossom, its left side lit
warm by the sun and its right side silver-blue in the moonlight.

The loop, 20 frames at 200 ms (4 s), calm and seamless. On the day side six flowers open
from bud to full bloom and close again, each in its own turn, every pose held at least
three frames. The sun's glow breathes gently, once a loop. On the night side each star
breathes once a loop between half and full brightness (never off), and two fireflies drift
slowly over the grass at sub-pixel places (spring_kit.drift_frames), fading in and out.
Nothing else moves.

The face. The clock (navy ink) and date (plum) need a pale sky behind them, so the sky
behind the clock area is pale on both halves: the morning blue on the left, and on the right
a pale lavender twilight with the rosy band of the earth's shadow (the belt seen opposite
the sun at dusk) under it, below which the night deepens. The day/night split of the sky
shows below row 26, where the sun, the moon and the stars are; the meadow and the tree split
top to bottom. The clock keeps at least 4.5:1 on every pixel behind it.

The art version splits the whole sky top to bottom: the morning sky with two small soft
clouds on the left, the deep night sky full height on the right with more stars, and a
taller tree on the seam.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import spring_kit as sk  # noqa: E402
from spring_kit import N, mix, noise, hexof, rgb, contrast  # noqa: E402

SLUG = 'spring-equinox'
FRAMES = 20
SPEED = 200
META = {"title": "Equinox", "category": "nature",
        "description": "A spring meadow split down the middle, half in morning sun with flowers opening and "
                       "half under a moonlit night sky, with one tree standing on the seam. "
                       "#equinox #spring #pixelart"}

# Moonlit materials this picture needs: the kit's ramps are all daylight.
sk.paint_kit.register_ramps({
    # leaves under the moon: near-black blue in shadow, a cool silver-green where lit
    'sp_eq_moonleaf':  sk.make_ramp(['#060E18', '#0E2232', '#1C3C4C', '#3E686E', '#86AEAA']),
    # meadow grass under the moon
    'sp_eq_moongrass': sk.make_ramp(['#08121A', '#10262E', '#1C3E46', '#345E60', '#6E9690']),
    # bark under the moon
    'sp_eq_moonbark':  sk.make_ramp(['#05060C', '#0E1222', '#1C2436', '#3A4A60', '#7086A0']),
    # crocus purples
    'sp_eq_crocus':    sk.make_ramp(['#2A1840', '#5A3488', '#8E62C4', '#BC9AE6', '#EEE2FC']),
})

SEAM = 32.0          # the middle of the blend, in pixel edges (between x 31 and 32)
BLEND = 7.0          # how wide the blend is
HORIZON = 45         # the meadow's first row
SUN = (9.5, 37.0)    # the low sun, day side
MOON = (53.5, 37.0)  # the moon at the same height, night side (mirrored)

# ---- skies

DAY_SKY = sk.SKY_MORNING
# The face's night side: a pale lavender twilight behind the clock, the rosy belt of the
# earth's shadow under it, then the night deepening toward the hills.
NIGHT_FACE = [(0, '#A8B0DC'), (12, '#B2B4DE'), (20, '#C2B8DA'), (24, '#CCB2CE'), (26, '#AE9CC4'),
              (28, '#7C76A8'), (30, '#4E5690'), (32, '#303C74'), (36, '#202E60'), (44, '#2C406E')]
# The art version's night side: deep blue full height.
NIGHT_ART = [(0, '#0C1434'), (16, '#142048'), (30, '#1C2A5A'), (44, '#2C406E')]

STAR = '#F6F2DC'
STAR_GLOW = '#9CA8D8'
FIREFLY = '#EAF480'
FIREFLY_EDGE = '#A8C858'
CLOUD = '#F4F6FA'
CLOUD_SHADE = '#D2DEEC'


def night_w(x):
    """How much of pixel column x is night: 0 on the day side, 1 on the night side, a
    smooth blend BLEND pixels wide on the seam."""
    return sk.smoothstep((x + 0.5 - (SEAM - BLEND / 2)) / BLEND)


def blend(day, night, x):
    w = night_w(x)
    if w <= 0.0:
        return day
    if w >= 1.0:
        return night
    return mix(day, night, w)


def sun_glow(x, y, k=None):
    """The sun's steady glow on the day sky (k None), or the breathing part of it at frame k:
    a small extra warmth near the sun, once a loop. It stays below row 29 on the face."""
    sx, sy = SUN
    if k is None:
        d = math.hypot(x - sx, (y - sy) * 1.3)
        return 0.55 * max(0.0, 1 - d / 14) ** 1.5
    d = math.hypot(x - sx, (y - sy) * 1.4)
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * k / FRAMES)
    return 0.22 * max(0.0, 1 - d / 8) ** 1.4 * breath


def day_sky(x, y, k=None):
    c = sk.sky_colour(DAY_SKY, y)
    c = mix(c, '#FFF0C8', sun_glow(x, y))
    if k is not None:
        c = mix(c, '#FFF6DC', sun_glow(x, y, k))
    return c


def night_sky(x, y, art):
    c = sk.sky_colour(NIGHT_ART if art else NIGHT_FACE, y)
    mx, my = MOON
    d = math.hypot(x - mx, (y - my) * 1.2)
    if d < 9 and y >= 27:
        c = mix(c, '#56689E', 0.5 * (1 - d / 9) ** 1.3)   # the moon's halo
    return c


def sky_at(x, y, art, k=None):
    return blend(day_sky(x, y, k), night_sky(x, y, art), x)


# ---- sun, moon, clouds

def sun(day):
    sx, sy = SUN
    for y in range(int(sy) - 4, int(sy) + 5):
        for x in range(int(sx) - 4, int(sx) + 5):
            d = math.hypot(x + 0.5 - sx - 0.5, y + 0.5 - sy - 0.5)
            if d < 1.3:
                day[(x, y)] = sk.SUN[0]
            elif d < 2.3:
                day[(x, y)] = sk.SUN[1]
            elif d < 2.9:
                day[(x, y)] = mix(day[(x, y)], sk.SUN[2], 0.85)
            elif d < 3.4:
                day[(x, y)] = mix(day[(x, y)], sk.SUN[2], 0.35)


def moon(night):
    """A full moon, lit a touch more on its right, with two soft grey seas."""
    mx, my = MOON
    for y in range(int(my) - 4, int(my) + 5):
        for x in range(int(mx) - 4, int(mx) + 5):
            dx, dy = x + 0.5 - mx - 0.5, y + 0.5 - my - 0.5
            d = math.hypot(dx, dy)
            if d < 2.8:
                c = '#EEF0F6' if dx > -1.2 else '#CED4E4'
                if (round(dx), round(dy)) in ((-1, -1), (0, 1)):
                    c = '#C2CADC'
                night[(x, y)] = c
            elif d < 3.3:
                night[(x, y)] = mix(night[(x, y)], '#B8C2DE', 0.45)


def clouds(day):
    """Two small soft clouds on the art version's morning sky, lit from below left by the sun."""
    for (cx, cy, rx, ry) in ((10, 11, 6.5, 2.2), (21, 19, 4.5, 1.6)):
        for y in range(int(cy - ry - 2), int(cy + ry + 2)):
            for x in range(int(cx - rx - 2), int(cx + rx + 2)):
                u, v = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
                bump = 0.35 * math.cos((x - cx) / 1.7)
                d = u * u + (v + bump * (v < 0)) ** 2
                if d < 1.0:
                    c = CLOUD if v < 0.2 else CLOUD_SHADE
                    day[(x, y)] = mix(day[(x, y)], c, 0.85 if d < 0.7 else 0.45)


# ---- hills and meadow, mirrored across the seam

def mirror_x(x):
    return N - 1 - x


def hill_top(x):
    """The far hills' outline: the same on both halves, mirrored across the middle."""
    u = abs(x + 0.5 - SEAM)
    return 41.6 + 1.3 * math.sin(u / 5.5 + 0.9) + 0.6 * math.sin(u / 2.3 + 0.3)


def blade(x, y):
    """The grass's texture, mirrored so both halves carry the same blades."""
    mx = min(x, mirror_x(x))
    return noise(mx, y // 2 + (mx % 3), 9) - 0.5


def land(day, night):
    """Hills, then the meadow from HORIZON down, in daylight and in moonlight."""
    for x in range(N):
        top = hill_top(x)
        for y in range(int(round(top)), HORIZON):
            depth = (y - top) / 4
            day[(x, y)] = mix(hexof('sp_leaf', 5.4 + 0.6 * depth), sk.sky_colour(DAY_SKY, 44), 0.45)
            night[(x, y)] = mix(hexof('sp_eq_moonleaf', 3.2 + 0.4 * depth), '#2C406E', 0.35)
        # the hills' crest catches the light of each half's own lamp
        y = int(round(top))
        day[(x, y)] = mix(day[(x, y)], '#FFF0C8', 0.25 * max(0, 1 - abs(x - SUN[0]) / 18))
        night[(x, y)] = mix(night[(x, y)], '#8CA0CC', 0.25 * max(0, 1 - abs(x - MOON[0]) / 18))
    for y in range(HORIZON, N):
        t = (y - HORIZON) / (N - 1 - HORIZON)
        for x in range(N):
            b = blade(x, y)
            toward = max(0.0, 1 - abs(x - SEAM) / 32)      # 1 at the middle, 0 at the edges
            far = 0.32 * (1 - t) ** 2
            ds = 7.6 - 1.5 * t + 0.9 * b + 0.5 * (1 - toward)  # paler toward the sun's edge
            day[(x, y)] = mix(hexof('sp_grass', ds), sk.sky_colour(DAY_SKY, 46), far)
            ns = 5.2 - 1.2 * t + 0.8 * b + 0.5 * (1 - toward)  # paler toward the moon's edge
            night[(x, y)] = mix(hexof('sp_eq_moongrass', ns), '#2C406E', far * 0.8)
    # taller tufts in the foreground, mirrored
    for y in range(HORIZON + 7, N):
        for x in range(0, 32):
            if noise(x, y, 67) < 0.09 and noise(x, y + 1, 68) < 0.6:
                for (q, dpal, npal) in (((x, y), 4.4, 2.6), ((x, y - 1), 5.8, 3.6)):
                    day[q] = hexof('sp_leaf', dpal)
                    night[(mirror_x(q[0]), q[1])] = hexof('sp_eq_moongrass', npal + 1.0)


def tree_shade(day, night, base_y):
    """The tree's soft shadow on the grass round its foot."""
    for y in range(base_y - 2, base_y + 3):
        for x in range(22, 42):
            u, v = (x + 0.5 - SEAM) / 9.0, (y + 0.5 - base_y) / 2.2
            if u * u + v * v < 1.0 and y >= HORIZON:
                day[(x, y)] = mix(day[(x, y)], hexof('sp_grass', 2.0), 0.35)
                night[(x, y)] = mix(night[(x, y)], hexof('sp_eq_moongrass', 0.6), 0.4)


# ---- the tree on the seam

def tree(day, night, L):
    """A young tree in fresh leaf and white blossom. Day: lit from the left (the sun);
    night: lit from the right (the moon). Each pixel is painted in both and the blend
    across the seam chooses."""
    base_y, top_y = L['trunk']
    # the trunk, a little wider at its foot, with two limbs into the crown
    for y in range(top_y, base_y + 1):
        t = (y - top_y) / max(1, base_y - top_y)
        r = 0.9 + 0.6 * t + (0.6 if y >= base_y - 1 else 0)
        for x in range(int(SEAM - 3), int(SEAM + 3)):
            dx = x + 0.5 - SEAM
            if abs(dx) <= r:
                s = dx / max(0.8, r)                      # -1 on the left, +1 on the right
                day[(x, y)] = hexof('sp_bark', 3.2 - 1.6 * s)
                night[(x, y)] = hexof('sp_eq_moonbark', 3.0 + 1.5 * s)
    for (pts, r) in L['limbs']:
        for (x, y) in sk.line(*pts):
            for dx in range(-int(r), int(r) + 1):
                day[(x + dx, y)] = hexof('sp_bark', 3.6 - 1.0 * dx)
                night[(x + dx, y)] = hexof('sp_eq_moonbark', 3.0 + 1.0 * dx)
    cx, cy, rx, ry, seed = L['crown']
    rnd = random.Random(seed)
    crown = set()
    # the crown's shaded hollow
    for y in range(int(cy - ry - 1), int(cy + ry + 2)):
        for x in range(int(cx - rx - 1), int(cx + rx + 2)):
            u, v = (x + 0.5 - cx) / (rx - 0.4), (y + 0.5 - cy) / (ry - 0.3)
            if u * u + v * v < 0.9:
                nz = 0.8 * (noise(x, y, seed + 5) - 0.5)
                day[(x, y)] = hexof('sp_leaf', 3.0 + nz)
                night[(x, y)] = hexof('sp_eq_moonleaf', 2.6 + nz)
                crown.add((x, y))
    # leaf clusters packed into the ellipse, upper ones first
    puffs = []
    for _ in range(int(rx * ry * 0.55) + 4):
        a, r = rnd.random() * 2 * math.pi, math.sqrt(rnd.random())
        puffs.append((cy + math.sin(a) * r * (ry - 1.2), cx + math.cos(a) * r * (rx - 1.4),
                      1.5 + rnd.random() * 1.0))
    puffs.sort()
    for (py, px, pr) in puffs:
        hd = -(0.7 * (px - cx) / rx + 0.7 * (py - cy) / ry)     # the crown lit from the upper left
        hn = (0.7 * (px - cx) / rx - 0.7 * (py - cy) / ry)      # and from the upper right
        for y in range(int(py - pr - 1), int(py + pr + 2)):
            for x in range(int(px - pr - 1), int(px + pr + 2)):
                dx, dy = x + 0.5 - px, y + 0.5 - py
                d2 = dx * dx + dy * dy
                if d2 > pr * pr:
                    continue
                own_d = -(dx + dy) / pr
                own_n = (dx - dy) / pr
                sd = 5.8 + 0.9 * own_d + 1.4 * hd
                sn = 5.2 + 1.0 * own_n + 1.8 * hn
                if d2 > (pr - 0.8) ** 2:
                    if dx + dy > 0.3:
                        sd -= 1.1
                    if dy - dx > 0.3:
                        sn -= 1.1
                day[(x, y)] = hexof('sp_leaf', sd)
                night[(x, y)] = hexof('sp_eq_moonleaf', sn)
                crown.add((x, y))
    # blossom: small white clusters scattered over the crown
    for (bx, by) in L['blossom']:
        for (dx, dy, full) in ((0, 0, True), (1, 0, False), (0, 1, False)):
            q = (bx + dx, by + dy)
            if q in crown:
                day[q] = hexof('sp_blossom', 9.6 if full else 8.0)
                night[q] = '#C4CEEA' if full else '#8494BE'


FACE = dict(trunk=(51, 36), limbs=[((31, 40, 27, 36), 0), ((32, 39, 36, 35), 0)],
            crown=(SEAM, 33.5, 9.0, 6.5, 41),
            blossom=[(26, 31), (30, 29), (35, 30), (38, 33), (24, 35), (29, 34), (34, 36), (39, 37),
                     (27, 38), (32, 32)])
ART = dict(trunk=(51, 33), limbs=[((31, 39, 25, 32), 0), ((32, 38, 38, 31), 0), ((31, 34, 30, 26), 0)],
           crown=(SEAM, 28.5, 11.0, 9.5, 43),
           blossom=[(25, 23), (30, 21), (35, 22), (39, 25), (22, 28), (28, 27), (34, 26), (40, 30),
                    (25, 33), (30, 31), (36, 33), (27, 36), (38, 36), (32, 24), (23, 31)])


# ---- flowers

# Each flower: three poses, bud, opening, open, bottoms aligned. P petal lit, p petal in shade,
# c its centre, S stem, L leaf. A '.' leaves the grass. From pose to pose pixels are only
# added or recoloured, never taken away, so a pixel brightens once and fades once a loop.
TULIP = ([".....", ".....", "..P..", ".pPp.", "..S..", ".LS..", "..SL."],
         [".....", "..P..", ".pPp.", ".pPp.", "..S..", ".LS..", "..SL."],
         [".....", "P.P.P", "pPcPp", ".pPp.", "..S..", ".LS..", "..SL."])
CROCUS = ([".....", ".....", ".....", "..P..", "..p..", "..S..", ".LSL."],
          [".....", ".....", "..P..", ".pPp.", "..p..", "..S..", ".LSL."],
          [".....", "P...P", ".PcP.", ".pPp.", "..p..", "..S..", ".LSL."])
DAISY = ([".....", ".....", ".....", "..P..", "..L..", "..S..", ".LS.."],
         [".....", ".....", "..P..", ".PcP.", "..P..", "..S..", ".LS.."],
         [".....", ".P.P.", "PPcPP", ".PcP.", ".P.P.", "..S..", ".LS.."])
KINDS = {
    'tulip': (TULIP, {'P': hexof('sp_rose', 7.6), 'p': hexof('sp_rose', 5.4), 'c': hexof('sp_daffodil', 8.0)}),
    'crocus': (CROCUS, {'P': hexof('sp_eq_crocus', 7.6), 'p': hexof('sp_eq_crocus', 5.0),
                        'c': '#FFA834'}),
    'daisy': (DAISY, {'P': hexof('sp_wool', 9.6), 'p': hexof('sp_wool', 7.6), 'c': hexof('sp_daffodil', 7.6)}),
}
STEMS = {'S': hexof('sp_leaf', 4.6), 'L': hexof('sp_leaf', 6.4)}
# the closed buds by moonlight
NIGHT_BUD = {'tulip': ('#7A6492', '#4E4470'), 'crocus': ('#7468A8', '#4A4680'), 'daisy': ('#A8B4CC', '#6E7C9A')}
NIGHT_STEMS = {'S': hexof('sp_eq_moonleaf', 3.4), 'L': hexof('sp_eq_moonleaf', 5.0)}

# (x, bottom row, kind, the frame it starts to open)
FLOWERS = [(2, 60, 'tulip', 0), (9, 54, 'daisy', 3), (15, 61, 'crocus', 7), (21, 56, 'tulip', 10),
           (5, 50, 'crocus', 13), (17, 49, 'daisy', 16)]
# how many frames each pose holds, from the moment it starts to open: opening, open,
# opening again (closing), then the bud for the rest of the loop
SCHEDULE = [1] * 3 + [2] * 8 + [1] * 3


def pose(k, start):
    """The pose (0 bud, 1 opening, 2 open) of a flower that starts to open at frame `start`."""
    i = (k - start) % FRAMES
    return SCHEDULE[i] if i < len(SCHEDULE) else 0


def flower(f, x0, bottom, rows, colours, flip=False):
    top = bottom - len(rows) + 1
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in colours:
                xi = x0 + (len(row) - 1 - i if flip else i)
                f[(xi, top + j)] = colours[ch]


def day_flower(f, fl, k):
    x, bottom, kind, start = fl
    poses, cols = KINDS[kind]
    flower(f, x, bottom, poses[pose(k, start)], dict(cols, **STEMS))


def night_flower(f, fl):
    """The same flower mirrored on the night side, closed in a bud, in moonlit colours."""
    x, bottom, kind, _ = fl
    poses, _ = KINDS[kind]
    lit, shade = NIGHT_BUD[kind]
    flower(f, mirror_x(x) - 4, bottom, poses[0], dict({'P': lit, 'p': shade, 'c': lit}, **NIGHT_STEMS), flip=True)


def small_flowers(day, night):
    """Small flowers in the middle distance, mirrored: open in the sun, closed by the moon."""
    rnd = random.Random(17)
    for _ in range(16):
        x, y = rnd.randint(1, 26), rnd.randint(HORIZON + 1, HORIZON + 8)
        kind = rnd.choice(['P', 'Y', 'W', 'C'])
        dc = {'P': hexof('sp_rose', 7.2), 'Y': hexof('sp_daffodil', 8.6), 'W': hexof('sp_wool', 9.4),
              'C': hexof('sp_eq_crocus', 7.4)}[kind]
        day[(x, y)] = dc
        day[(x, y + 1)] = hexof('sp_leaf', 4.0)
        night[(mirror_x(x), y)] = mix(dc, '#30426E', 0.68)
        night[(mirror_x(x), y + 1)] = hexof('sp_eq_moonleaf', 2.6)


# ---- stars and fireflies

FACE_STARS = [(37, 29, 0.0, False), (44, 31, 0.35, True), (59, 29, 0.7, False), (61, 34, 0.15, False),
              (47, 35, 0.55, False), (41, 37, 0.85, False)]
ART_STARS = FACE_STARS + [(38, 5, 0.2, True), (47, 10, 0.6, False), (55, 4, 0.9, False), (61, 13, 0.4, True),
                          (42, 17, 0.75, False), (52, 20, 0.05, False), (58, 24, 0.5, False),
                          (36, 12, 0.45, False), (50, 15, 0.3, False)]


def star_level(k, off):
    """A star's brightness at frame k: it breathes once a loop between 0.45 and 1, never off."""
    return 0.45 + 0.55 * (0.5 + 0.5 * math.cos(2 * math.pi * (k / FRAMES - off)))


def stars(f, k, art, sky):
    for (x, y, off, big) in (ART_STARS if art else FACE_STARS):
        b = star_level(k, off)
        f[(x, y)] = mix(sky(x, y), STAR, b)
        if big:
            for (dx, dy) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                q = (x + dx, y + dy)
                f[q] = mix(sky(*q), STAR_GLOW, 0.5 * b)


def fireflies():
    """Two fireflies drifting slowly over the night meadow, fading in and out."""
    out = [(0, 41.3, 52.5, [(9, 0.11, 0.0), (9, 0.08, -0.11)]),
           (10, 52.6, 47.5, [(9, -0.1, 0.0), (9, -0.08, 0.11)])]
    return [sk.particle_path(s, x, y, legs, FIREFLY, FIREFLY_EDGE, size=(1.0, 1.0), fade=3)
            for (s, x, y, legs) in out]


# ---- the versions

def still_pictures(art):
    L = ART if art else FACE
    day, night = {}, {}
    for y in range(N):
        for x in range(N):
            day[(x, y)] = day_sky(x, y)
            night[(x, y)] = night_sky(x, y, art)
    if art:
        clouds(day)
    sun(day)
    moon(night)
    land(day, night)
    tree_shade(day, night, L['trunk'][0])
    small_flowers(day, night)
    for fl in FLOWERS:
        night_flower(night, fl)
    tree(day, night, L)
    return day, night


def paint(v):
    n = v.n
    art = v.art
    for y in range(N):
        for x in range(N):
            v.back.put(x, y, sk.C(sky_at(x, y, art)))
    day, night = still_pictures(art)
    still = {(x, y): blend(day[(x, y)], night[(x, y)], x) for (x, y) in day}
    sky_keys = {(x, y) for (x, y) in day if y < hill_top(x) - 0.5}

    def keep(x, y):
        return night_w(x) >= 1.0 and y >= HORIZON - 2 and (art or not sk.near_calm(x, y))

    ff, lit = sk.drift_frames(fireflies(), n, keep)
    bad = sk.spacing_problems(lit, n)
    if bad:
        raise ValueError(f"{'art' if art else 'face'}: fireflies break the spacing rule: {bad[:6]}")
    sx, sy = SUN
    glow_px = [(x, y) for (x, y) in sky_keys if math.hypot(x - sx, (y - sy) * 1.4) < 8
               and still[(x, y)] == blend(day_sky(x, y), night_sky(x, y, art), x)]
    frames = []
    for k in range(n):
        f = dict(still)
        for (x, y) in glow_px:
            f[(x, y)] = day_sky(x, y, k)
        stars(f, k, art, lambda x, y: still[(x, y)])
        for fl in FLOWERS:
            day_flower(f, fl, k)
        f = sk.lay(f, ff[k])
        frames.append(f)
    sk.press(v, frames, 'meadow', role='anim')


def clock_contrast():
    """The kit's text check on the face's own sky behind the clock: each column of the
    clock area as a sky of stops, rows 4-24. Returns the lowest contrast found."""
    skies = {f'face sky at x {x}': [(y, sky_at(x, y, False)) for y in range(0, 27)] for x in range(12, 53)}
    res = sk.text_contrast(skies=skies, rows=(4, 24))
    low = min(min(a, b) for a, b in res.values())
    print(f'clock area: lowest text contrast {low:.2f}:1 (needs 4.5)')
    return low


if __name__ == '__main__':
    low = clock_contrast()
    path, problems, code = sk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    if low < 4.5:
        print(f'PROBLEM: the clock has {low:.2f}:1 somewhere')
    print('problems:', problems or 'none')
    sk.review(SLUG, face_keys=(0, 5, 10, 15), art_keys=(0, 5, 10, 15))
    sk.crop_view(SLUG, (0, 44, 31, 63), range(0, 20, 2), 'face', scale=8, name='crop-flowers.png')
    sk.crop_view(SLUG, (33, 26, 63, 63), range(0, 20, 2), 'face', scale=6, name='crop-night.png')
