"""harbour-lights: Harbour Lights, Cities after Dark.

Hong Kong's harbour at night, seen from the water's edge. Along the far shore a dense
wall of towers stands shoulder to shoulder, lit window by window, warm homes and cool
offices, a few with a plain strip of coloured light along a roof or down a corner (no
letters, no signs, no beams). Behind them the green ridges of the island's mountain lie
dark under the deep blue sky, a road's lamps strung along the near flank. The promenade's
lamps line the sea wall, and the black water below is full of the city's light, every
tower running down it as a long streak of short coloured dashes.

In front, a traditional junk sails across the harbour: a high-sterned wooden hull, its
deck rail lit, and three red batten sails, ribbed and fanned, lit from the deck below,
with its own red lantern hanging at the stern. At the side a small sampan rides, its
lamp lit under its arched mat roof.

The loop's small story, frame by frame (20 frames at 200 ms): the junk sails on, the
water curling white at its bow and flecks of foam streaming away behind its stern a pixel
a frame; it lifts on a swell (frames 5-14) and settles (15-4), and the sampan lifts after
it (2-11). The reflections shimmer as ripples run toward us, twice a loop. Up in the
towers a window on the left goes dark slowly (frames 3-7) and comes back on (13-17), and
a window on the right lights (8-12) and goes out again (16-19).

The face keeps the deep blue behind the clock and the date: the mountain's flank climbs
into the top left corner under a near-full moon, the tallest tower into the top right. The
art version fills that sky: the mountain's full ridge with its peaks, three more towers
standing against it, the moon and a few stars.

Helpers of this design's own: round_moon(), ridge_line() and ridge() (the mountain), tower()
(a tower of the wall, by style, with its band of light), tall_tower(), shore(), keyed() (a
level from keyframes, looping), harbour_reflection() (the long rippling streaks a city's
lights make on open water), junk_frames() (the junk from its hull and sail sprites), foam(),
sampan_frames(), on_water() (a boat's reflection and its lamp's light in place of the
city's).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cities_kit as ck  # noqa: E402
from cities_kit import C, mix, put, noise, rgb  # noqa: E402

SLUG = 'harbour-lights'
FRAMES = 20
SPEED = 200
META = {"title": "Harbour Lights", "category": "nature",
        "description": "A red-sailed junk crosses Victoria Harbour at night, below the lit towers and the dark green "
                       "ridge, their lights running long in the black water. #hongkong #nightcity #pixelart"}

# The design's own materials: the junk's red sail cloth, the mountain's night green.
ck.register_ramps({
    'harbour_sail':  ck.make_ramp(['#120406', '#40100E', '#9A2418', '#DC4626', '#FF9A5A']),
    'harbour_ridge': ck.make_ramp(['#020604', '#081610', '#143022', '#2A5238', '#58845C']),
})

# ---- the layout, in panel pixels

SHORE = 40          # the promenade's lamps
WALL = 41           # the sea wall's lit top; its face is 42
WATER = 43          # the water's first row
WL = 58             # the junk's waterline
JX = 9              # the junk's stern (its hull's first column); the bow is to the right
BOB = [0] * 5 + [-1] * 10 + [0] * 5   # the junk lifts on a swell for frames 5-14


# ---- the sky, the moon

# The moon, near full: a plain round disc seven pixels across in pale cream (d), one faint
# grey patch off its middle (s), and a soft halo a pixel wide round it.
MOON_DISC = ["..ddd..",
             ".ddddd.",
             "ddddssd",
             "dddddsd",
             "ddddddd",
             ".ddddd.",
             "..ddd.."]
MOON_AT = (2, 3)       # its top left corner: clear of the clock on the face


def round_moon(v, x0, y0, rows=MOON_DISC, body='#F4EED6', patch='#DDD7C2', glow='#C8D0EC'):
    """A round moon painted into the backdrop at (x0, y0) from `rows`, with a soft halo: the
    sky a pixel out from the disc mixed toward `glow`, less on the diagonals."""
    disc = {(x0 + i, y0 + j): (patch if ch == 's' else body)
            for j, row in enumerate(rows) for i, ch in enumerate(row) if ch != '.'}
    for (x, y) in {(x + dx, y + dy) for (x, y) in disc for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - set(disc):
        side = any((x + dx, y + dy) in disc for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        sky_c = ck.stops_colour(ck.SKY_NIGHT, y)
        put(v, x, y, C(mix(sky_c, glow, 0.24 if side else 0.12)), v.back)
    for (x, y), c in disc.items():
        put(v, x, y, C(c), v.back)


def sky(v):
    ck.sky(v, ck.night_sky(horizon=40), stars=10 if v.art else 2, seed=23, star_y=22)
    round_moon(v, *MOON_AT)


# ---- the mountain

def ridge_line(x, art, near):
    """The top row of the far (near=False) or near ridge at column x. On the face the
    middle stays below the clock and the near ridge's flank climbs into the top left
    corner; the art version lets the peaks rise where the clock was."""
    n = noise(x // 2, 1 if near else 2, 77) - 0.5
    if art:
        if near:
            y = 27 - 12 * math.exp(-((x - 2) / 13.0) ** 2) - 4 * math.exp(-((x - 40) / 9.0) ** 2) + 1.5 * n
        else:
            y = 24 - 12 * math.exp(-((x - 20) / 11.0) ** 2) - 7 * math.exp(-((x - 50) / 9.0) ** 2) + 1.2 * n
    else:
        if near:
            y = 31 - 16 * math.exp(-((x + 1) / 9.0) ** 2) - 2.0 * math.exp(-((x - 38) / 7.0) ** 2) + 1.2 * n
        else:
            y = 28 - 10 * math.exp(-((x - 3) / 8.0) ** 2) - 1.5 * math.exp(-((x - 24) / 6.0) ** 2) + 0.8 * n
    return int(round(y))


def ridge(v):
    """Two ridges, the far one hazier and bluer: night green with a pale lit rim, a grain of
    trees, and the lamps of a road winding along the near one's flank."""
    for near in (False, True):
        for x in range(64):
            top = ridge_line(x, v.art, near)
            for y in range(max(0, top), WATER):
                st = (2.8 if near else 3.6) + 1.0 * (noise(x, y, 5 if near else 6) - 0.5) - 0.05 * (y - top)
                if y == top:
                    st = 6.2 if near else 6.4
                elif y == top + 1:
                    st += 1.2
                c = ck.ramp_colour('harbour_ridge', st)
                if not near:
                    c = mix(c, ck.stops_colour(ck.SKY_NIGHT, y), 0.22)
                put(v, x, y, C(c))
    # a road's lamps along the near flank, one every few columns, a little below its rim
    for x in range(1, 64, 3):
        top = ridge_line(x, v.art, True)
        y = top + 4 + int(round(2 * math.sin(x / 5.0)))
        if y < 34 and noise(x, 4, 12) > 0.35:
            put(v, x, y, C(mix(ck.WINDOW[2], '#102018', 0.2)))


# ---- the towers

# The wall of towers, back row first: (x0, x1, top, style, seed, haze, band). Styles: 'grid'
# (homes: warm windows in a grid), 'floors' (offices: whole floors lit, cool or warm white by
# tower), 'slab' (a long block: columns of windows), 'glass' (dark glass, few lights). band: a
# plain strip of coloured light with no letters, along its roof ('crown') or down its corner
# ('edge'), or None.
TOWERS_FACE = [
    # the back row, hazier, against the ridge, showing where the front row is low
    (17, 21, 30, 'floors', 1, 0.3, None), (36, 40, 29, 'slab', 3, 0.3, None), (47, 51, 28, 'floors', 5, 0.3, None),
    # the front row, shoulder to shoulder
    (0, 4, 24, 'grid', 11, 0.0, ('crown', 'teal')), (5, 10, 28, 'floors', 12, 0.0, None),
    (11, 14, 32, 'floors', 13, 0.0, None), (15, 17, 28, 'grid', 14, 0.0, ('crown', 'teal')),
    (18, 22, 34, 'slab', 15, 0.0, None), (23, 26, 30, 'floors', 16, 0.0, ('edge', 'amber')),
    (27, 29, 27, 'glass', 17, 0.0, ('edge', 'blue')), (30, 34, 32, 'grid', 18, 0.0, ('crown', 'pink')),
    (35, 38, 30, 'floors', 19, 0.0, None), (39, 43, 34, 'grid', 20, 0.0, None),
    (44, 46, 27, 'floors', 21, 0.0, ('crown', 'green')), (47, 50, 32, 'slab', 22, 0.0, ('edge', 'pink')),
    (51, 53, 35, 'grid', 23, 0.0, None),
]
# The art version: the same wall, and taller towers standing against the ridge where the clock is.
TOWERS_ART = [
    (19, 23, 19, 'floors', 31, 0.25, ('crown', 'blue')), (33, 37, 22, 'grid', 32, 0.25, None),
    (26, 29, 25, 'slab', 33, 0.25, None),
]


def tower(v, x0, x1, top, style, seed, haze, band, bottom=SHORE - 1):
    """One tower of the wall, x0..x1 from row `top` down to `bottom`: a body lit on its left
    with a pale rim along its roof, windows by style, and its band of light. Returns its lit
    windows."""
    body = {'grid': ('stone', 2.6), 'floors': ('glass', 2.8), 'slab': ('plaster', 2.4), 'glass': ('glass', 2.0)}[style]
    lit = {}

    def paint(x, y, c):
        if haze:
            c = mix(c, mix(ck.stops_colour(ck.SKY_NIGHT, y), '#46507E', 0.35), haze)
        put(v, x, y, C(c))

    for y in range(top, bottom + 1):
        for x in range(x0, x1 + 1):
            st = body[1] + (1.2 if x == x0 else -0.7 if x == x1 else 0)
            if y == top:
                st += 2.2
            paint(x, y, ck.ramp_colour(body[0], st))
    for y in range(top + 1, bottom + 1):
        for x in range(x0 + 1, x1):
            r = noise(x, y, seed)
            if style == 'grid':
                if (y - top) % 2 == 1 and r > 0.33:
                    lit[(x, y)] = ck.COOL[2] if r > 0.95 else ck.WINDOW[1 + int(noise(x, y, seed + 50) * 2.99)]
            elif style == 'floors':
                warm = noise(seed, 3, 70) > 0.5
                if (y - top) % 2 == 1 and noise(0, y, seed) > 0.2 and r > 0.12:
                    pal = ck.WINDOW if warm else ck.COOL
                    lit[(x, y)] = pal[1] if r > 0.75 else pal[2] if r > 0.4 else pal[3]
            elif style == 'slab':
                if (x - x0) % 2 == 1 and (y - top) % 3 != 0 and r > 0.2:
                    lit[(x, y)] = ck.WINDOW[1] if r > 0.75 else ck.WINDOW[2]
            elif style == 'glass':
                if (y - top) % 3 == 2 and r > 0.5 and not (band and band[0] == 'edge' and x == x0 + 1):
                    lit[(x, y)] = ck.COOL[3]
    for (x, y), c in lit.items():
        paint(x, y, c)
    if band:
        kind, colour = band
        nc = ck.NEON[colour]
        if kind == 'crown':
            for x in range(x0, x1 + 1):
                paint(x, top, nc[1])
                paint(x, top + 1, nc[3])
        else:
            for y in range(top + 1, bottom - 1):
                paint(x0, y, nc[1] if y % 3 else nc[2])
    return lit


def tall_tower(v):
    """The tallest tower, in the top right corner, and a lower one at its foot: a slim shaft
    with two setbacks, lit floor by floor, a pale edge on its left, and a plain blue band of
    light round its crown. Generic: no fins, no mast, no bracing."""
    lit = {}
    lit.update(tower(v, 53, 57, 20, 'grid', 46, 0.0, None))
    lit.update(tower(v, 57, 63, 12, 'floors', 44, 0.0, None))
    lit.update(tower(v, 58, 63, 8, 'floors', 45, 0.0, None, bottom=11))
    lit.update(tower(v, 59, 62, 5, 'glass', 43, 0.0, ('crown', 'blue'), bottom=7))
    for y in range(13, SHORE - 1):
        put(v, 57, y, C(ck.ramp_colour('glass', 5.0 if y % 4 else 6.4)))
    return lit


def towers(v):
    """The wall: the back row, the art version's taller towers against the ridge, the front
    row, and the tallest tower in the corner."""
    lit = {}
    for t in TOWERS_FACE[:3] + (TOWERS_ART if v.art else []) + TOWERS_FACE[3:]:
        lit.update(tower(v, *t))
    lit.update(tall_tower(v))
    return lit


# The story's two windows, each two panes wide: (x, y, lit colour, unlit colour, how lit it is
# at keyframes (frame, level), straight between them and round the loop). One goes dark
# slowly, another lights, and the first comes back on as the second goes out.
STORY_WINDOWS = [
    (2, 31, ck.WINDOW[1], ck.ramp_colour('stone', 2.6), [(0, 1), (3, 1), (7, 0), (13, 0), (17, 1)]),
    (54, 29, ck.WINDOW[1], ck.ramp_colour('stone', 2.6), [(0, 0), (8, 0), (12, 1), (16, 1), (20, 0)]),
]


def keyed(keys, k, n=FRAMES):
    """A level at frame k from keyframes [(frame, level)], straight between them, looping."""
    keys = sorted(keys)
    ext = [(f - n, lv) for f, lv in keys] + keys + [(f + n, lv) for f, lv in keys]
    for (f0, a), (f1, b) in zip(ext, ext[1:]):
        if f0 <= k <= f1:
            return a if f1 == f0 else a + (b - a) * (k - f0) / (f1 - f0)
    return keys[0][1]


# ---- the shore

def shore(v):
    """The waterfront: the towers' lit podiums along it (shops and lobbies, warm and cool,
    no signs), the promenade's lamps along the top of the sea wall, the wall's lit top and
    its face."""
    lamps = []
    for x in range(64):
        r = noise(x // 2, 1, 61)
        if r > 0.55:
            put(v, x, SHORE - 1, C(ck.WINDOW[3] if r > 0.62 else ck.COOL[3]))
        put(v, x, SHORE, C(ck.ramp_colour('stone', 1.4)))
        put(v, x, WALL, C(mix(ck.ramp_colour('stone', 3.6), ck.LAMP[3], 0.25)))
        put(v, x, WALL + 1, C(ck.ramp_colour('stone', 1.6)))
        if x % 5 == 2:
            put(v, x, SHORE, C(ck.LAMP[1]))
            lamps.append((x, SHORE))
    return lamps


# ---- the water

def water_base(x, y):
    """The harbour's own colour at (x, y): near black, a little lighter far off where the
    haze holds the city's light."""
    d = y - WATER
    return mix('#0E1C34', '#03060C', min(1.0, d / 12.0) ** 0.8)


def water(v):
    for y in range(WATER, 64):
        for x in range(64):
            put(v, x, y, C(water_base(x, y)))


def harbour_reflection(n, source, region, floor=0.4, mirror=1.5, seed=3):
    """The city's lights on open water, as long streaks of short dashes of their colour.
    The water lies in ripples that run toward the viewer twice a loop: on a crest a pixel
    holds the lights mirrored above it (`mirror` rows of the city to a row of water, mixed
    over a window three columns wide and seven rows tall), and, as the ripples carry a light
    a long way toward us, something of all the lights in its column, so every lit tower runs
    down the water as a streak of its colour; in a trough the water is dark. Coloured light
    (a crown, an edge) counts for more than white, so the bands run down in their colours.
    Each pair of columns has its own strength and rides its own ripples, so the streaks
    stand apart and their dashes stagger. Where little light falls a pixel stays dark more
    often, so a streak thins with its source and fades with distance. Some rows of a streak
    jog a pixel aside and back once a loop. source(k, x,
    y): the colour above the water in frame k (None off the picture). Returns n frames of
    {(x, y): colour}."""
    out = []
    for k in range(n):
        f = {}
        cache = {}

        def lights(sx, rows):
            key = (sx, rows[0], rows[-1])
            if key not in cache:
                acc, wsum = [0.0, 0.0, 0.0], 0.0
                for j in rows:
                    for i, wi in ((sx - 1, 0.5), (sx, 1.0), (sx + 1, 0.5)):
                        c = source(k, i, j)
                        if c is None:
                            continue
                        g = max(rgb(c)) / 255.0
                        if g > floor:
                            sat = (max(rgb(c)) - min(rgb(c))) / max(1, max(rgb(c)))
                            w = wi * (g - floor) / (1 - floor) * (1 + 2.0 * max(0.0, sat - 0.45))
                            acc = [a + w * b for a, b in zip(acc, rgb(c))]
                            wsum += w
                cache[key] = (ck.hexc([a / wsum for a in acc]), wsum) if wsum else (None, 0.0)
            return cache[key]

        for (x, y) in region:
            d = y - WATER
            # each pair of columns rides its own ripples, so the dashes stagger down a streak
            ph = noise(x // 2, 0, seed + 1) + 0.25 * noise(x // 2, d // 3, seed + 4)
            crest = math.sin(2 * math.pi * (d / 2.6 - 2 * k / n + ph))
            if crest < -0.25:
                continue
            w = math.sin(2 * math.pi * (k / n + noise(5, y, seed)) + 0.8 * d)
            sx = x + ((1 if w > 0 else -1) if abs(w) > 0.8 - 0.015 * d else 0)
            sy = WATER - 1 - int(d * mirror)
            near, an = lights(sx, range(sy - 3, sy + 4))
            far, af = lights(sx, range(0, WATER))
            colour = near if an > 0.6 else far
            if colour is None:
                continue
            col = 0.3 + 0.7 * ck.smoothstep((noise(sx // 2, 7, seed) - 0.2) / 0.5)
            level = col * (an + 0.12 * af) / 2.4 * max(0.0, 1 - d / 30.0)
            if level < 0.12 + 0.5 * noise(x, y, seed + 2):
                continue
            br = 0.5 + 0.3 * min(1.0, level) + (0.12 if crest > 0.6 else 0.0)
            f[(x, y)] = mix(water_base(x, y), colour, min(0.9, br))
        out.append(f)
    return out


# ---- the junk

# The sails, as drawn, bow to the right with the mast on each one's right: Y a batten (the
# yard at the top, the boom at the foot), c the cloth, C the cloth lit brightest by the deck
# lamps, d the cloth at the leech in shadow, m the mast. Each panel bellies a little between
# its battens, brighter low down where the deck's light reaches it.
MAIN = ["YY..........",
        "dcYY........",
        "dccCYY......",
        "dcccCCYY...m",
        "dcccccCCYY.m",
        "dccccccCCCYm",
        "dYYcccccCCCm",
        "dcCYYYYcccCm",
        "dccCCCCYYYYm",
        ".dcccccCCCCm",
        ".dYYYYcccccm",
        ".dccCCYYYYYm",
        "..dcccCCCCCm",
        "..YYYYYYYYYm",
        "...........m"]
FORE = ["YY......",
        "dcYY...m",
        "dccCYY.m",
        "dccccCYm",
        "dYYccCCm",
        "dcCYYYYm",
        ".dcCCCCm",
        ".dYYcccm",
        ".dccYYYm",
        "..dCCCCm",
        "..YYYYYm",
        ".......m"]
MIZZEN = ["YY.....",
          "dcYY..m",
          "dccCYYm",
          "dYYcCCm",
          "dcCYYYm",
          ".dcCCCm",
          ".dYYYYm",
          "......m"]
# (sprite, its left column from the stern, its top row above the waterline)
SAILS = [(MIZZEN, -3, 16), (MAIN, 6, 19), (FORE, 19, 16)]

# The hull, stern on the left, bow on the right: R the rail lit by the deck lamps, r the rail,
# w the stern cabin's lit windows, g the painted red wale, h the planking, H the planking in
# shadow, k the bottom.
HULL = ["RRRRRr.....................",
        "hwwwhRr..................RR",
        "hhhhhhRRRRRRRRRRRRRRRRRRRrr",
        ".gggggggggggggggggggggggggr",
        "..hhhhhhhhhhhhhhhhhhhhhhhh.",
        "...HHHHHHHHHHHHHHHHHHHHHH..",
        ".....kkkkkkkkkkkkkkkkkkk..."]


def junk_frames(v):
    """The junk frame by frame, as {(x, y): colour}: hull, sails, masts and the lantern at
    its stern; and the lantern's middle in each frame (for its light on the water)."""
    sail_leg = {'Y': ('wood', 2.6), 'c': ('harbour_sail', 5.4), 'C': ('harbour_sail', 7.0),
                'd': ('harbour_sail', 3.6), 'm': ('wood', 3.4)}
    hull_leg = {'R': ('wood', 8.4), 'r': ('wood', 5.6), 'g': ('harbour_sail', 3.2), 'h': ('wood', 2.6),
                'H': ('wood', 1.6), 'k': ('wood', 0.8)}
    frames, lanterns = [], []
    for k in range(FRAMES):
        dy = BOB[k]
        f = {}
        top = WL - len(HULL) + 1 + dy
        for rows, sx, sy in SAILS:
            for j, row in enumerate(rows):
                for i, ch in enumerate(row):
                    if ch in sail_leg:
                        ramp, st = sail_leg[ch]
                        if ramp == 'harbour_sail':
                            st -= 0.06 * (len(rows) - j)                  # darker up the sail
                        f[(JX + sx + i, WL - sy + j + dy)] = ck.ramp_colour(ramp, st)
            mx = JX + sx + rows[-1].index('m')
            for y in range(WL - sy + len(rows) + dy, top + 3):              # the mast down to the deck
                if (mx, y) not in f:
                    f[(mx, y)] = ck.ramp_colour(*sail_leg['m'])
        for j, row in enumerate(HULL):
            for i, ch in enumerate(row):
                if ch == '.':
                    continue
                f[(JX + i, top + j)] = ck.WINDOW[2] if ch == 'w' else ck.ramp_colour(*hull_leg[ch])
        lx, ly = JX - 2, WL - 16 + len(MIZZEN) - 1 + dy                 # from the mizzen boom's end
        for p, c in ck.paper_lantern(lx, ly, 'S', 'red').items():
            f[p] = c
        lanterns.append((lx, ly + 3))
        frames.append(f)
    return frames, lanterns


# The wake's foam, as a stretch of water 20 px long that the junk leaves behind a pixel a
# frame (so it comes round in a loop): where a fleck of foam lies along it, how strong.
WAKE = {0: 0.55, 1: 0.35, 4: 0.45, 7: 0.3, 8: 0.5, 12: 0.4, 13: 0.25, 16: 0.5, 17: 0.3}


def foam(k, dy):
    """{(x, y): strength} of the white water at the junk in frame k: the bow wave curling at
    its stem and running back a little along the waterline, and the wake behind the stern,
    flecks of foam streaming away aft a pixel a frame and thinning as they go."""
    out = {}
    bow = JX + len(HULL[0])
    y = WL + dy
    for (x, yy, a) in ((bow - 1, y - 1, 0.45), (bow, y - 1, 0.6), (bow, y, 0.8), (bow + 1, y, 0.45),
                       (bow - 2, y, 0.35)):
        out[(x, yy)] = a
    for i in range(5):
        x = bow - 3 - i
        a = WAKE.get((x + k) % 20)
        if a is not None:
            out[(x, y + 1)] = a * (1 - i / 6)
    stern = JX + 4
    for i in range(stern + 1):
        x = stern - i
        a = WAKE.get((x + k) % 20)
        if a is None:
            continue
        a *= 1.0 if i < 8 else max(0.0, 1 - (i - 8) / 12)
        out[(x, y + (0 if i < 5 else 1))] = a
    return out


# ---- the sampan

# A small sampan riding at the side, bow to the left, under its arched mat canopy: T the
# canopy's top edge, a tone lighter, M the canopy, m its underside curving down to the
# eaves, i the cabin under it lit warm, L the lamp hung at its front eave, R the gunwale
# lit, r the stern post, h the dark hull, k its bottom.
SAMPAN = ["....TTTT....",
          "..TTMMMMTT..",
          ".TMMmmmmMMT.",
          "LMiiiiiiiiMr",
          "RRRRRRRRRRRr",
          ".hhhhhhhhhh.",
          "..kkkkkkkk.."]
SX, SWL = 47, 55                       # its left column and waterline
SBOB = [0, 0] + [-1] * 10 + [0] * 8    # it lifts on the swell after the junk, frames 2-11


def sampan_frames():
    """The sampan frame by frame, {(x, y): colour}, and its lamp's place in each frame."""
    leg = {'T': ('wood', 6.8), 'M': ('wood', 5.2), 'm': ('wood', 4.0), 'R': ('wood', 5.6), 'r': ('wood', 4.2),
           'h': ('wood', 1.6), 'k': ('wood', 0.8)}
    frames, lamps = [], []
    for k in range(FRAMES):
        top = SWL - len(SAMPAN) + 1 + SBOB[k]
        f = {}
        for j, row in enumerate(SAMPAN):
            for i, ch in enumerate(row):
                if ch == 'L':
                    f[(SX + i, top + j)] = ck.LAMP[1]
                    lamps.append((SX + i, top + j))
                elif ch == 'i':
                    f[(SX + i, top + j)] = ck.WINDOW[3] if i < 5 else ck.WINDOW[4]
                elif ch in leg:
                    f[(SX + i, top + j)] = ck.ramp_colour(*leg[ch])
        frames.append(f)
    return frames, lamps


def on_water(f, k, boat, wl, lamp, lamp_colour, reach=7, clear=()):
    """A boat's own marks on the water in frame k, laid into f (the reflections' frame): its
    reflection, mirrored about its waterline wl, wobbling and broken by the same ripples, in
    place of the city's light it hides, and its lamp's light running down from it, its own
    light alone on the water under it (the city's light there cleared, as on `clear`)."""
    lx, ly = lamp
    for p in clear:
        f.pop(p, None)
    for y in range(wl + 1, min(64, wl + reach + 1)):
        for x in range(lx - 2, lx + 3):
            f.pop((x, y), None)
    for (x, y), c in boat.items():
        ry = 2 * wl - y + 1
        if wl < ry < 64:
            d = ry - wl
            rip = 0.5 + 0.5 * math.sin(2 * math.pi * (d / 3.0 - 2 * k / FRAMES))
            wob = int(round(0.6 * math.sin(2 * math.pi * k / FRAMES + 0.9 * d)))
            f[(x + wob, ry)] = mix(water_base(x, ry), c, 0.3 + 0.25 * rip)
    for y in range(wl + 1, 64):
        d = y - wl
        rip = 0.5 + 0.5 * math.sin(2 * math.pi * (d / 3.0 - 2 * k / FRAMES))
        a = 0.6 * max(0.0, 1 - d / reach) * (0.3 + 0.7 * rip)
        for x in (lx - 1, lx, lx + 1):
            w = a if x == lx else a * 0.4
            if w > 0.08:
                f[(x, y)] = mix(f.get((x, y), water_base(x, y)), lamp_colour, w)


# ---- the picture

def paint(v):
    sky(v)
    ridge(v)
    towers(v)
    shore(v)
    water(v)
    region = {(x, y) for x in range(64) for y in range(WATER, 64)}

    story = []
    for k in range(FRAMES):
        story.append({(x + i, y): mix(off, on, keyed(keys, k)) for (x, y, on, off, keys) in STORY_WINDOWS
                      for i in (0, 1)})
    v.anim('windows', story, role='light', lit=False)

    jf, lanterns = junk_frames(v)

    def city(k, x, y):
        if not (0 <= x < 64 and 0 <= y < WATER):
            return None
        if (x, y) in story[k]:
            return story[k][(x, y)]
        p = v.base.get(x, y) or v.back.get(x, y)
        return v.colour(p, x, y, k) if p else None

    sf, slamps = sampan_frames()
    refl = harbour_reflection(FRAMES, city, region)
    # over the water by the boats: each hides the city's light below it and its own
    # reflection lies there instead, with its lamp's light; and the junk's foam
    for k in range(FRAMES):
        f = refl[k]
        on_water(f, k, sf[k], SWL + SBOB[k], slamps[k], ck.LAMP[2], reach=5)
        wake = {(x, y) for x in range(0, JX + 5) for y in range(WL + BOB[k] - 1, WL + BOB[k] + 3)}
        on_water(f, k, jf[k], WL + BOB[k], lanterns[k], ck.LANTERN['red'][2], clear=wake)
        for (x, y), a in foam(k, BOB[k]).items():
            f[(x, y)] = mix(f.get((x, y), water_base(x, y)), '#D8E4F0', a)
        refl[k] = {p: c for p, c in f.items() if p not in jf[k] and p not in sf[k] and 0 <= p[0] < 64}
    v.anim('reflections', refl, role='light', lit=False)

    def behind(k, x, y):
        if (x, y) in refl[k]:
            return refl[k][(x, y)]
        return city(k, x, y) if y < WATER else water_base(x, y)

    def outlined(frames, boat):
        """A boat's frames (its lamp's halo included) with a dark pixel along its sides and
        top wherever what is behind it is bright, so its outline stays crisp on the lights."""
        for k, f in enumerate(frames):
            edge = {}
            for (x, y) in boat[k]:
                for (ex, ey) in ((x + 1, y), (x - 1, y), (x, y - 1)):
                    if (ex, ey) in f or not (0 <= ex < 64 and 0 <= ey < 64):
                        continue
                    under = behind(k, ex, ey)
                    if under and max(rgb(under)) > 70:
                        edge[(ex, ey)] = mix(under, '#03050A', 0.7)
            f.update(edge)
        return frames

    v.anim('sampan', outlined(ck.halo(v, sf, ck.LAMP[2], 0.2), sf), lit=False)
    v.anim('junk', outlined(ck.halo(v, jf, ck.LANTERN['red'][2], 0.25), jf), lit=False)


if __name__ == '__main__':
    ck.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
