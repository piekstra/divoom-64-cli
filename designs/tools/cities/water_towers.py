"""water-towers: Water Towers, Cities after Dark.

Manhattan rooftops at blue hour, looking west over the tar and brick toward the towers. In
the middle, on our own roof, an old wooden water tank stands on its steel stand: cedar staves
under iron hoops (closer together low down, where the pressure is), a conical roof, a finial,
a ladder up its side, and four legs with cross bracing on a platform beam. It is lit the way a
tank is at dusk: its edges and its roof's left slope take the sky's cool light, its staves
warm toward the bottom with the city's light rising from the streets, and a glint runs down
its hoops. Two more tanks stand on the buildings across the street, a smaller one on the
right and a little one on the left, darker against the haze. Behind them, the skyline: a
stepped limestone tower with a hipped copper roof on the left, a glass tower with a mast
and a red aviation light on the right, and between them pre-war towers with setbacks and
flat roofs, slabs and glass, all of our own invention, lit window by window,
their feet dissolving into the last rose of the dusk along the horizon. The sky is the
series' deep blue behind the clock, paling to a cool cobalt and a pale blue glow round the big
tank's roof, with the first stars in the corners. In front, the buildings across the street
show their cornices and lit windows, the brick warmed by the street light below; our roof's
parapet runs across, and on the tar stand a skylight lit warm by the stairwell under it, a
brick chimney with two clay pots, and the gooseneck rails of a fire escape coming over the
parapet.

The loop's small story (20 frames at 200 ms, 4 s): a pigeon sits on the big tank's eave,
looking out over the city to the left (0-5); it turns its head to us (6), looks right toward
the towers (7-12), turns back (13) and looks left again (14-19). Meanwhile the skyline's flats
light up one after another in five different towers (frames 0, 4, 8, 12, 16), two windows
together, each fading up over three frames, staying lit for most of the loop and fading out
over two, once a loop; and the red light on the mast breathes slowly, once a loop. Nothing
else moves.

The face keeps the deep blue behind the clock and the date, with the tall towers in the
corners beside them and nothing moving within a pixel of them. The art version fills that
sky: the skyline's tallest towers rise into it (a stepped pre-war tower, a slender limestone
tower with a flat roof and a small water tank of its own, a slab and a glass tower), with more
stars.

Places: generic Manhattan in character, no named building, no famous crown or its lighting,
no signs or words.

Helpers of this design's own: hazed() (a colour through the evening haze, rose low down),
tower() (a skyline tower from its tiers, lit on the left, windows by style), tops() (the
copper roof, the mast, the art version's roof tank; far_tank()), across() (the brick buildings
across the street), water_tank() (a wooden tank on its stand at any size, lit by the dusk),
roof(), skylight(), chimney(), fire_escape(), story_windows() (flats lighting up one after
another, once a loop), aviation() (a slow red breath) and pigeon() (a head that turns).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cities_kit as ck  # noqa: E402
from cities_kit import M, C, mix, put, noise  # noqa: E402

SLUG = 'water-towers'
FRAMES = 20
SPEED = 200
META = {"title": "Water Towers", "category": "nature",
        "description": "Old wooden water tanks stand on their steel stilts over the brick and tar rooftops of "
                       "Manhattan at blue hour, as the towers' windows come on behind them. #newyork #nightcity "
                       "#pixelart"}

# The design's own materials: the tanks' weathered cedar staves, their steel, the tar roof.
ck.register_ramps({
    'wt_cedar':  ck.make_ramp(['#0A0708', '#2A1A16', '#5E3C2C', '#9C6C48', '#DCA874']),
    'wt_steel':  ck.make_ramp(['#040508', '#0E1016', '#22262E', '#464C58', '#7C8492']),
    'wt_tar':    ck.make_ramp(['#040406', '#101116', '#24262E', '#42454F', '#727582']),
})

# ---- the layout, in panel pixels

PARAPET = 52        # our roof's far parapet: its coping; brick below it
TAR = 55            # our tar roof's first row
# (cx, feet, r, barrel rows, cone rows, leg rows, ladder side, dim), nearest first; dim: how
# many ramp steps darker its wood is, a far tank standing against the brighter haze
TANKS = [
    (31, 59, 8, 14, 7, 9, 1, 0.0),       # the big tank on our roof
    (51, 48, 4, 8, 4, 5, -1, 1.2),       # one on the building across, on the right
    (14, 47, 3, 6, 3, 4, 1, 1.6),        # a small one on the building across, on the left
]
SKYLIGHT = (41, 55)

# ---- the sky: the shared deep blue, a cool cobalt paling toward the horizon, and the last rose
# glow in a thin band along it

SKY = ck.SKY_TOP + [(30, '#1A3E80'), (34, '#2A5898'), (38, '#4472AE'), (41, '#668CC0'), (44, '#90A4CA'),
                    (46, '#B6A6C0'), (48, '#D8A6AE'), (50, '#E8B0A6'), (63, '#E8B0A6')]


def sky_at(y):
    return ck.stops_colour(SKY, y)


FIRST_STARS = [(8, 1), (56, 5), (3, 2)]


def sky(v):
    ck.sky(v, SKY, stars=10 if v.art else 0, seed=5, star_y=22, glow_at=(31, 50, 26, '#C8C4E0'))
    if not v.art:
        for (x, y) in FIRST_STARS:                                             # the first stars, in the corners
            v.back.put(x, y, C(mix(sky_at(y), '#E4ECFF', 0.45)))


def sky_px(v, x, y):
    p = v.back.get(x, y)
    return p[1] if p and p[0] == 'c' else sky_at(y)


# ---- the skyline

# (tiers, style, seed, haze, lit share): tiers are (x0, x1, top), each running down behind the
# buildings across; a narrower tier above a wider one is a setback. Styles: 'prewar' (punched
# windows in a grid, grey stone), 'lime' (the same in warm limestone), 'slab' (floors of
# windows), 'glass' (dark glass holding the sky, a few floors lit).
SKYLINE = [
    # the back row, hazy
    ([(18, 24, 42)], 'prewar', 1, 0.55, 0.3),
    ([(36, 42, 43)], 'prewar', 3, 0.6, 0.3),
    ([(37, 43, 32), (38, 42, 30)], 'glass', 4, 0.45, 0.25),
    # the front row, either side of the big tank
    ([(9, 15, 41), (10, 14, 39)], 'lime', 11, 0.2, 0.35),
    ([(16, 22, 38)], 'slab', 12, 0.3, 0.3),
    ([(41, 47, 38), (42, 46, 35), (43, 45, 32)], 'prewar', 13, 0.2, 0.35),
    ([(49, 55, 41)], 'slab', 14, 0.2, 0.35),
    # the corner towers: a stepped limestone tower with a copper roof on the left, a glass
    # tower with a mast on the right
    ([(0, 9, 22), (1, 8, 14), (2, 7, 10)], 'lime', 21, 0.1, 0.3),
    ([(55, 63, 17), (57, 63, 8)], 'glass', 22, 0.1, 0.3),
]
# the art version: the tallest towers rise where the clock is, each with a top of its own
SKYLINE_ART = [
    ([(13, 19, 22), (14, 18, 19), (15, 17, 17)], 'prewar', 31, 0.4, 0.3),
    ([(36, 41, 20)], 'slab', 32, 0.45, 0.3),
    ([(22, 28, 26), (23, 27, 14)], 'lime', 33, 0.3, 0.3),
    ([(43, 48, 24), (44, 47, 16)], 'glass', 34, 0.35, 0.3),
]
BODY = {'prewar': ('stone', 3.4), 'lime': ('plaster', 3.8), 'slab': ('plaster', 2.6), 'glass': ('glass', 2.6)}
BOTTOM = 51


def hazed(c, y, haze):
    """A colour seen through the evening's haze at row y: mixed toward the sky, more so low down,
    where the towers' feet dissolve into the last rose of the dusk."""
    t = max(0.0, min(1.0, (y - 38) / 12.0))
    h = min(0.85, haze + 0.5 * t * t)
    return mix(c, mix(sky_at(y), '#22305C', 0.35 * (1 - t)), h)


def tower(v, tiers, style, seed, haze, share):
    """One tower: its tiers lit on the left by the dusk, a pale edge along each roof, and its
    windows by style. Returns its dark windows {(x, y): colour}."""
    ramp, base = BODY[style]
    cover = {}
    for i, (x0, x1, top) in enumerate(tiers):
        for y in range(top, BOTTOM + 1):
            for x in range(x0, x1 + 1):
                cover[(x, y)] = i
    dark = {}
    for (x, y), i in cover.items():
        x0, x1, top = tiers[i]
        st = base + (1.2 if x == x0 else -0.9 if x == x1 else 0)
        if y == top:
            st += 2.2
        c = ck.ramp_colour(ramp, st)
        inner = x0 < x < x1 and y > top
        win = False
        if inner and style in ('prewar', 'lime') and (x - x0) % 2 == 1 and (y - top) % 2 == 0:
            win = True
            lit = noise(x, y, seed) < share
            colour = ck.WINDOW[2 + int(noise(x, y, seed + 9) * 2.99)]
        elif inner and style == 'slab' and (y - top) % 2 == 0:
            win = True
            lit = noise(x // 3, y, seed) < share
            pal = ck.COOL if noise(0, y, seed + 4) < 0.4 else ck.WINDOW
            colour = pal[2] if noise(x, y, seed + 5) > 0.4 else pal[3]
        elif inner and style == 'glass':
            c = mix(c, sky_at(max(0, y - 8)), 0.3)
            if (y - top) % 3 == 2:
                win = True
                lit = noise(x, y, seed) < share
                colour = ck.COOL[3] if noise(x, y, seed + 2) < 0.5 else ck.WINDOW[3]
        if win and lit:
            c = colour
        elif win:
            c = mix(c, '#000000', 0.4)
        put(v, x, y, C(hazed(c, y, haze)))
        if win and not lit:
            dark[(x, y)] = hazed(c, y, haze)
    return dark


COPPER = ['#0E2A26', '#1E4A40', '#3A7464', '#6AA890']


# a water tank of the city's own on a far tower's flat roof, small and unlit: f its finial, a
# and c its cone's lit and shadowed slopes, E and e its eave, S the staves' lit edge, s the
# staves, h a hoop, l the legs
FAR_TANK = ['...f...',
            '..aac..',
            '.aaacc.',
            'EEEEeee',
            '.Sssss.',
            '.Shhhh.',
            '.Sssss.',
            '.l.l.l.']


def far_tank(v, x0, y0, haze):
    def cedar(st, rim=0.0):
        return mix(ck.ramp_colour('wt_cedar', st), RIM, rim)

    cols = {'f': mix(ck.ramp_colour('wt_steel', 6.0), RIM, 0.3), 'a': cedar(4.6, 0.3), 'c': cedar(3.0, 0.1),
            'E': cedar(5.6, 0.3), 'e': cedar(4.2, 0.1), 'S': cedar(3.4, 0.45), 's': cedar(3.4),
            'h': cedar(2.2), 'l': ck.ramp_colour('wt_steel', 5.0)}
    for j, row in enumerate(FAR_TANK):
        for i, ch in enumerate(row):
            if ch in cols:
                put(v, x0 + i, y0 + j, C(hazed(cols[ch], y0 + j, haze)))


def tops(v):
    """The towers' tops, none of them a famous crown: the left tower's hipped copper roof, the
    right glass tower's mast for its aviation light, the pre-war tower right of the big tank
    stepping up to a plain flat roof; in the art version, the slender tower's flat roof with a
    water tank of its own, unlit."""
    rows = ['...f...',
            '..ab...',
            '.aabc..',
            'aaabcc.',
            'aabbccd']
    leg = {'a': C(hazed(COPPER[3], 7, 0.1)), 'b': C(hazed(COPPER[2], 7, 0.1)),
           'c': C(hazed(COPPER[1], 7, 0.1)), 'd': C(hazed(COPPER[0], 7, 0.1)),
           'f': C(hazed(ck.ramp_colour('metal', 4.0), 4, 0.1))}
    ck.sprite(v, 1, 5, rows, leg)
    for y in range(3, 8):
        put(v, 60, y, C(hazed(ck.ramp_colour('metal', 3.6 if y > 4 else 2.8), y, 0.1)))
    if v.art:
        far_tank(v, 22, 6, 0.3)


def skyline(v):
    dark = []
    rows = SKYLINE[:3] + (SKYLINE_ART if v.art else []) + SKYLINE[3:]          # the art towers behind the front row
    for t in rows:
        dark.append(tower(v, *t))
    tops(v)
    return dark


# ---- the buildings across the street: pre-war brick, a cornice, lit windows

ACROSS = [(0, 11, 45), (12, 22, 47), (23, 39, 48), (40, 47, 49), (48, 63, 48)]


def across(v):
    for i, (x0, x1, top) in enumerate(ACROSS):
        for y in range(top, PARAPET):
            for x in range(x0, x1 + 1):
                st = 1.6 + (0.8 if x == x0 else 0) - (0.3 if i % 2 else 0) + 0.35 * max(0, y - top - 2)
                if y == top:
                    st = 4.2                                                     # the cornice's lit edge
                elif y == top + 1:
                    st = 0.8                                                     # its shadow
                win = (x - x0) % 3 == 1 and (y - top) % 3 == 0 and y > top + 1 and x0 < x < x1
                if win:
                    lit = noise(x, y, 41 + i) > 0.45
                    put(v, x, y, C(ck.WINDOW[2 if noise(x, y, 7) > 0.6 else 3]) if lit else M('glass', 1.4, 0.8))
                else:
                    put(v, x, y, M('brick', st, 0.7))


# ---- the tanks

RIM = '#94AACE'     # the evening sky's light on an edge


def water_tank(v, cx, feet, r, barrel, cone, legs, ladder, dim=0.0, seed=0):
    """An old wooden water tank on a steel stand, against the dusk: cedar staves warmed from
    below by the city's light and shadowed under the eave, iron hoops (closer together low
    down, where the pressure is) with a glint where the sky catches them, a pale rim on each
    edge, a conical roof whose left slope takes the sky's cool light, a finial, a steel
    platform on four legs (cross braced in the outer bays on a big one), and a ladder. dim: how
    many ramp steps darker its wood (a far tank, a silhouette against the haze, keeping its
    rims). Returns the eave's ends (for a pigeon)."""
    plat = feet - legs                    # the platform's beam
    bot = plat - 1                        # the barrel's lowest row
    top = bot - barrel + 1                # its top row
    eave = top - 1                        # the cone's eave

    def paint(x, y, c):
        put(v, x, y, C(c))

    def mat(ramp, st, x, y):
        return v.colour(M(ramp, st, 0.9), x, y, 0)

    # the stand: four legs, a girt, cross bracing in the outer bays, the platform's beam
    xs = [cx - r + 1, cx - r // 3 - 1, cx + r // 3 + 1, cx + r - 1]
    mid = plat + max(2, legs // 2)
    for a, b in ((xs[0], xs[1]), (xs[2], xs[3])) if r > 4 else ():
        for y in range(plat + 1, mid):
            t = (y - plat) / (mid - plat)
            for x in (int(round(a + (b - a) * t)), int(round(b - (b - a) * t))):
                paint(x, y, mat('wt_steel', 5.0, x, y))
    for x in range(xs[0], xs[-1] + 1):
        paint(x, mid, mat('wt_steel', 5.6, x, mid))
    for y in range(plat + 1, feet + 1):
        for i, x in enumerate(xs):
            paint(x, y, mat('wt_steel', 6.4 if i < 2 else 5.2, x, y))
        paint(xs[0] - 1, y, mix(mat('wt_steel', 5.0, xs[0] - 1, y), RIM, 0.45))      # the sky on the near leg
    for x in range(cx - r - 1, cx + r + 2):
        paint(x, plat, mat('wt_steel', 7.2 if x < cx else 5.8, x, plat))
    # the barrel
    gaps = [3, 3, 3, 2, 2, 2] if r > 4 else [3, 3]
    hoops, y = set(), top + 2
    for g in gaps:
        if y < bot:
            hoops.add(y)
        y += g
    glint = cx - int(round(0.55 * r))
    for y in range(top, bot + 1):
        for x in range(cx - r, cx + r + 1):
            u = (x - cx) / (r + 0.5)
            st = 4.4 - 1.4 * u * u + 0.7 * (noise(x, 0, seed + 7) - 0.5) + 0.25 * (noise(x, y, seed + 8) - 0.5)
            st += 1.3 * (y - top) / max(1, barrel - 1) - 0.4 - dim           # the city's light from below
            if y == top:
                st = 2.2                                                     # the eave's shadow
            c = mat('wt_cedar', st, x, y)
            if y in hoops:
                c = mat('wt_cedar', st - 1.5, x, y)
                if x == glint:
                    c = mix(c, RIM, 0.7)
            if x == cx - r:
                c = mix(c, RIM, 0.5)                                         # the sky on its edges
            elif x == cx + r:
                c = mix(c, RIM, 0.28)
            paint(x, y, c)
    # the cone, its left slope lit by the sky, the eave's lit edge
    for j in range(cone):
        y = eave - j
        w = (r + 1) * (1 - j / cone)
        x0, x1 = int(round(cx - w)), int(round(cx + w))
        for x in range(x0, x1 + 1):
            if j == 0:
                c = mix(mat('wt_cedar', (6.4 if x < cx else 4.8) - 0.6 * dim, x, y), RIM, 0.3)
            elif x < cx:
                c = mix(mat('wt_cedar', 5.4 - 0.6 * dim + 0.5 * (noise(x, y, seed) - 0.5), x, y), RIM, 0.3)
            elif x == cx:
                c = mix(mat('wt_cedar', 4.6 - 0.6 * dim, x, y), RIM, 0.2)
            else:
                c = mix(mat('wt_cedar', 3.2 - 0.6 * dim + 0.5 * (noise(x, y, seed) - 0.5), x, y), RIM, 0.1)
            if x == x0 and j:
                c = mix(c, RIM, 0.4)
            paint(x, y, c)
    paint(cx, eave - cone, mix(mat('wt_steel', 4.0, cx, eave - cone), RIM, 0.5))   # the finial
    # the ladder up the stand and the barrel
    lx = cx + ladder * (r - 3) - 1
    for y in range(top + 1, feet + 1) if r > 3 else ():
        paint(lx, y, mat('wt_steel', 7.4, lx, y))
        paint(lx + 2, y, mat('wt_steel', 5.6, lx + 2, y))
        if y % 2 == 0:
            paint(lx + 1, y, mat('wt_steel', 6.6, lx + 1, y))
    return (cx - r - 1, eave), (cx + r + 1, eave)


# ---- our roof

def roof(v):
    for x in range(64):
        put(v, x, PARAPET, M('stone', 3.8, 0.9))                                # the coping
        for y in range(PARAPET + 1, TAR):
            put(v, x, y, M('brick', 2.4 if y == PARAPET + 1 else 1.6, 0.8))
        for y in range(TAR, 64):
            st = 4.0 + 0.15 * (y - TAR) + 0.6 * (noise(x, y, 61) - 0.5)
            put(v, x, y, M('wt_tar', st, 1.0))


def skylight(v, x0, y0):
    """A hipped skylight on the tar, its panes lit warm by the stairwell below. Returns its middle."""
    rows = ['...fffff...',
            '..fGGmGGf..',
            '.fGgGmGgGf.',
            'fggggmggggf',
            'FFFFFFFFFFF',
            'bbbbbbbbbbb']
    leg = {'f': C('#3A3C46'), 'F': C('#24262E'), 'm': C(mix(ck.WINDOW[5], '#000000', 0.2)), 'g': C(ck.WINDOW[3]),
           'G': C(ck.WINDOW[2]), 'b': M('brick', 2.6, 0.8)}
    ck.sprite(v, x0, y0, rows, leg)
    return x0 + 5, y0 + 2


def chimney(v, x0, x1, top):
    """A brick chimney stack in the near right: a stone cap and two clay flue pots."""
    for y in range(top, 64):
        for x in range(x0, x1 + 1):
            st = 4.2 if x == x0 else 2.8 if x < x1 else 1.6
            if (y - top) % 3 == 2 and (x + y) % 2 == 0:
                st -= 0.7
            put(v, x, y, M('brick', st, 0.8))
    for x in range(x0 - 1, x1 + 2):
        put(v, x, top - 1, M('stone', 5.2 if x <= x1 else 3.0, 0.9))
    for px in (x0, x0 + 3):
        for y in (top - 3, top - 2):
            put(v, px, y, M('terracotta', 5.4, 0.9))
            put(v, px + 1, y, M('terracotta', 3.2, 0.9))


GOOSENECK = ['.ffff.',
             'f....F',
             'f....F',
             'frrrrF',
             'f....F',
             'f....F',
             'frrrrF',
             'f....F',
             'f....F',
             'frrrrF',
             'f....F']


def fire_escape(v, x0, y0):
    """The top of a fire escape at the left: its gooseneck ladder rising over the parapet,
    rails lit by the sky on the left."""
    leg = {'f': M('wt_steel', 8.6, 1.0), 'F': M('wt_steel', 6.2, 1.0), 'r': M('wt_steel', 7.0, 1.0)}
    ck.sprite(v, x0, y0, GOOSENECK, leg)


# ---- the story: windows, the aviation light, a pigeon

# Where windows come on, one after another in different towers (the nearest dark window to each
# is taken), and the frame each begins to light.
STORY = [((5, 18), 0), ((44, 37), 4), ((19, 42), 8), ((59, 22), 12), ((40, 34), 16)]


# a flat's light by frames since it began to come on: up over three frames, lit until frame 11,
# down over two
FADE = {0: 0.35, 1: 0.7, 12: 0.6, 13: 0.28}


def story_windows(v, dark, n=FRAMES):
    """A flat's two windows coming on together, one flat after another in different towers:
    each fades up over three frames, stays lit, and fades down over two, once a loop."""
    seen = {}
    for d in dark:
        for (x, y), c in d.items():
            if v.base.get(x, y) == C(c) and (v.art or not ck.near_calm(x, y)):
                seen[(x, y)] = c
    out = [dict() for _ in range(n)]
    for (tx, ty), when in STORY:
        (x, y) = min(seen, key=lambda p: (p[0] - tx) ** 2 + (p[1] - ty) ** 2)
        flat = [(x, y)] + [p for p in ((x + 2, y), (x - 2, y), (x + 1, y), (x - 1, y)) if p in seen][:1]
        for p in flat:
            off = seen.pop(p)
            for k in range(n):
                r = (k - when) % n
                lv = FADE.get(r, 1.0 if r < 12 else None)
                if lv is not None:
                    out[k][p] = mix(off, ck.WINDOW[2], lv)
    return out


def aviation(v, x, y, n=FRAMES):
    """The red light on the glass tower's mast, breathing slowly once a loop (0.25 Hz), with a
    soft round glow on the sky at its brightest."""
    out = []
    for k in range(n):
        b = 0.5 + 0.5 * math.sin(2 * math.pi * k / n)
        f = {(x, y): mix('#6A1018', '#FF3C3C', b)}
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx or dy:
                    a = (0.26 if dx == 0 or dy == 0 else 0.12) * b
                    f[(x + dx, y + dy)] = mix(sky_px(v, x + dx, y + dy), '#FF4848', a)
        out.append(f)
    return out


# A pigeon sitting on the big tank's eave, seen from the side, its body to the left: h its pale
# head, i its eye, k its beak, n and m its neck's green and purple sheen (shifting as the head
# turns), b its round body, e its back where the sky catches it, w its folded wing and d the
# wing's bar, t its tail and T the tail's dark end. Only its head (and the sheen) turns.
PIGEON = {
    'L': ['.hhh....',
          'khih....',
          '.nnmbbe.',
          'bbbbwwee',
          '.bbbwdwt',
          '..bbbtTT'],
    'F': ['.hhh....',
          '.hkh....',
          '.mnnbbe.',
          'bbbbwwee',
          '.bbbwdwt',
          '..bbbtTT'],
    'R': ['.hhh....',
          '.hihk...',
          '.mmnbbe.',
          'bbbbwwee',
          '.bbbwdwt',
          '..bbbtTT'],
}
# the story: it looks out over the city to the left, turns to us, looks right toward the
# skyline as its windows come on, turns back
TURNS = 'LLLLLLFRRRRRRFLLLLLL'


def pigeon(v, x, y, n=FRAMES):
    leg = {'h': '#BCC4D8', 'i': '#20181C', 'k': '#6E5E66', 'n': '#4EAA84', 'm': '#A070B4', 'b': '#7E879C',
           'e': '#B0BED8', 'w': '#5C6378', 'd': '#2C2F3C', 't': '#424858', 'T': '#1C1E28'}
    out = []
    for k in range(n):
        rows = PIGEON[TURNS[k % len(TURNS)]]
        f = {}
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in leg:
                    f[(x + i, y + j)] = leg[ch]
        out.append(f)
    return out


# ---- the picture

def paint(v):
    sky(v)
    sx, sy = SKYLIGHT[0] + 5, SKYLIGHT[1] + 2
    ck.window_light(sx, sy, 13, 1.8, tint=0.8).apply(v)
    dark = skyline(v)
    across(v)
    roof(v)
    eaves = []
    for (cx, feet, r, barrel, cone, legs, ladder, dim) in TANKS[::-1]:
        eaves.append(water_tank(v, cx, feet, r, barrel, cone, legs, ladder, dim=dim, seed=cx))
    skylight(v, *SKYLIGHT)
    chimney(v, 57, 61, 50)
    fire_escape(v, 2, 46)
    v.anim('windows', story_windows(v, dark), role='light', lit=False)
    v.anim('aviation', aviation(v, 60, 2), role='light', lit=False)
    (lx, ly), _ = eaves[-1]
    v.anim('pigeon', pigeon(v, lx - 2, ly - 6), lit=False)


if __name__ == '__main__':
    ck.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
