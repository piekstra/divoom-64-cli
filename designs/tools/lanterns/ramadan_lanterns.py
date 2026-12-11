"""ramadan-lanterns: a balcony at nightfall on the first evening of Ramadan. The young crescent
has just been seen low in the west: a thin bowl of light a day or two old, its lit edge turned
down toward the sun gone below the horizon and its horns up and away from it, the rest of its
disc faint with earthshine, above the last rose of the sunset. Below, the old city at blue
hour: flat roofs with warm windows, a domed mosque lit soft with two slim towers and a string
of small lights hung between them, another dome and a tall tower against the glow in the west.

On the balcony a carved limestone parapet, a row of small pointed arches under its coping,
and terracotta tiles. A tall hexagonal fanous of pierced brass stands on the floor at the
right, an eight-pointed star of light in its front; a round pierced lantern hangs from an
iron bracket on the house's wall at the left. Both throw their stars and diamonds of light on
the parapet's plain stone and on the floor. Between them a low brass tray on a folding stand
holds a bowl of dates and a glass of tea, ready for iftar. No figures, no writing: the
lanterns' piercing is geometric only.

The story, 20 frames at 190 ms (a loop of 3.8 s): the hanging lantern turns slowly on its
chain, an eighth of a turn a loop (a full turn in half a minute). The stars pierced in it slide
across its face, the stars it throws on the parapet behind slide the other way, and the ring
of diamonds it throws on the floor turns with it; at the end of the loop every star stands
where its neighbour stood at the start, so the seam is one more step of the turn. The flames
in both lanterns breathe once a loop (the hanging one brightest at frame 5, the standing one
at frame 18), and their light on the stone and tiles breathes with them. On the face the sky
holds the clock and the date and nothing moves beside them; the crescent sits in the top right
corner. In the art version a string of little lanterns swings out from the wall across the
top of the sky, and more stars are out.

Helpers of this design (not in the kit): breath() at the series' speed, haze() and moon() for
the sky, block(), dome(), tower() and string_lights() for the city, bloom() for a lantern's
glow in the air, stamp() and spot_tint() for patterns of light thrown through pierced metal,
and the two lanterns: hero_frames() (a hexagonal fanous drawn by hand) and hanging_frames() (a
round one turned about its axis, its holes placed by longitude)."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lanterns_kit as lk  # noqa: E402
from lanterns_kit import M, C, N, mix  # noqa: E402

SLUG = 'ramadan-lanterns'
FRAMES = 20
SPEED = 190
META = {"title": "Ramadan Lanterns", "category": "holiday",
        "description": "Pierced brass lanterns glow on a balcony under the young crescent moon, dates and tea "
                       "laid out for iftar and the city's lights below. #ramadan #lanterns #pixelart"}

lk.paint_kit.register_ramps({
    # the balcony's limestone: cool in the night's shadow, cream where a lantern is near
    'rl_stone': ['#0D0B13', '#15121B', '#1E1923', '#29212C', '#352A35', '#43353D', '#544245', '#67524E',
                 '#7E6559', '#977A66', '#B19275', '#CAAA88', '#E0C49E'],
    # the floor's terracotta tiles
    'rl_floor': ['#110A0B', '#1A0E0E', '#251311', '#321A15', '#41211A', '#52291F', '#653324', '#7A3E2A',
                 '#904A31', '#A85939', '#C06A43', '#D67E52'],
    # dates: dark, glossy, red-brown
    'rl_date': ['#120506', '#1E0809', '#2E0C0B', '#42120E', '#581A12', '#702416', '#8A301C', '#A44026',
                '#C05634', '#D87452', '#EE9A72'],
    # tea in a glass, deep amber
    'rl_tea': ['#1A0804', '#2C0E06', '#441608', '#60200A', '#7E2E0C', '#9E3E10', '#BE5216', '#DA6A20',
               '#F08A34', '#FFAE58'],
    # glaze of a small bowl, cream
    'rl_glaze': ['#16141A', '#24212A', '#36313A', '#4C454C', '#645B60', '#7E7476', '#9A8E8C', '#B6A8A2',
                 '#D0C2B8', '#E6DACC', '#F6EEE0'],
})

# ---- where things are (the face and the art version share them)
HORIZON = 34          # the far city meets the sky
COPING = 45           # the parapet's coping: rows 45-46
FACE0, FACE1 = 47, 55  # the parapet's face
FLOOR = 56            # the floor, to the panel's foot
PIER = 3              # the house's wall at the left: x 0..PIER
HANG = (11, 26)       # the bracket's hook the turning lantern hangs from
HERO = (43, 61)       # the standing lantern: its middle column and the row its foot stands on
TRAY = (25, 57)       # the tray's middle and its near rim's row
MOON = (58.4, 8.2, 4.4)   # the crescent's disc: centre and radius

# light that comes through the holes, hottest .. dimmest
HOLE = ['#FFFBE6', '#FFF0B4', '#FFDA78', '#FFC052', '#F49A38', '#D8782A', '#A85620']
SPOT_TINT = '#9A6A22'          # the pierced pattern's light where it falls


def breath(n, phase=0.0, depth=0.12):
    return lk.breath(n, depth=depth, cycles=1, phase=phase, speed_ms=SPEED)


# ---- sky, moon and city (fixed colours: far off, our lanterns do not light them)

def haze(v):
    """The city's light on the haze low in the sky, below the rows the clock sits on."""
    for y in range(27, HORIZON + 2):
        t = min(1.0, (y - 26) / (HORIZON - 27)) ** 1.5
        for x in range(N):
            p = v.back.get(x, y)
            if p:
                v.back.put(x, y, C(mix(p[1], '#4C4282', 0.6 * t)))


def moon(v):
    """A young crescent, a day or two old, low in the west after sunset: a thin bowl, its lit
    edge down toward the sun below the horizon (and a little to the right, where it set), its
    horns turned up and away, the rest of the disc faint with earthshine."""
    mx, my, r = MOON
    sx, sy = -0.7, -1.6           # the dark disc's offset: up, and a little to the left
    halo = 9.0
    for y in range(0, 20):
        for x in range(46, N):
            d = math.hypot(x + 0.5 - mx, y + 0.5 - my)
            base = v.back.get(x, y)
            if base is None:
                continue
            bc = base[1]
            if d < halo:
                bc = mix(bc, '#4A4486', 0.45 * (1 - d / halo) ** 2)
            cov = 0
            inside = 0
            for i in range(4):
                for j in range(4):
                    px, py = x + (i + 0.5) / 4, y + (j + 0.5) / 4
                    a = math.hypot(px - mx, py - my) <= r
                    b = math.hypot(px - mx - sx, py - my - sy) <= r * 1.04
                    inside += a
                    cov += a and not b
            c = bc
            if inside >= 8:
                c = mix(bc, '#35336A', 0.45)         # earthshine on the dark of the disc
            if cov >= 8:
                c = '#FFF7DC'
            elif cov >= 4:
                c = '#EAD098'
            v.back.put(x, y, C(c))


FAR = '#1A1940'
DOME = '#25265A'         # the mosque's dome, lit soft from below
DOME_RIM = '#3E3C78'
MID = '#151536'
NEAR = '#10102A'
WARM = ['#FFD27A', '#F6B050', '#E8963E', '#FFE6A8']


def block(v, x0, x1, top, colour, rnd, lit=0.3, every=2, wide=1, floors=2, y1=COPING - 1):
    """A block of houses x0..x1 from row `top` down: the edge of its flat roof catching the
    sky, and a row of windows on each floor, some lit."""
    for x in range(x0, x1 + 1):
        lk.put(v, x, top, C(mix(colour, '#4A4680', 0.2)))
        for y in range(top + 1, y1 + 1):
            lk.put(v, x, y, C(colour))
    y = top + 2
    for _ in range(floors):
        if y > y1:
            break
        for x in range(x0 + 1, x1 - wide + 1, every):
            if rnd.random() < lit:
                c = rnd.choice(WARM)
                if any(near_lantern(x + i, y) for i in range(wide)):
                    continue
                for i in range(wide):
                    lk.put(v, x + i, y, C(c if i == 0 else mix(c, colour, 0.3)))
        y += 3 if wide > 1 else 2


def near_lantern(x, y):
    """Is (x, y) on a lantern or touching it? A window there would read as a stray light on
    the lantern."""
    if 'mask' not in LANTERN_MASK:
        px = set(hero_frames(None, FRAMES)[0]) | set(hanging_frames(None, FRAMES)[0])
        LANTERN_MASK['mask'] = {(a + dx, b + dy) for (a, b) in px for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
    return (x, y) in LANTERN_MASK['mask']


LANTERN_MASK = {}


def dome(v, cx, base, r, colour, rim=None, finial=True):
    for y in range(int(base - r) - 1, base + 1):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            dx, dy = x + 0.5 - cx, (y + 0.5 - base) / 1.1
            if dx * dx + dy * dy <= r * r:
                lk.put(v, x, y, C(colour))
                if rim and dx > 0 and (dx + 1) ** 2 + dy * dy > r * r:
                    lk.put(v, x, y, C(rim))
    if finial:
        lk.put(v, int(math.floor(cx)), int(base - r * 1.1) - 1, C(colour))


def tower(v, x, top, bottom, colour, lights=True, balconies=(3,)):
    """A slim tower: a spire, a shaft, a ring of lights at each balcony."""
    lk.put(v, x, top, C(colour))
    for y in range(top + 1, bottom + 1):
        lk.put(v, x, y, C(colour))
    for b in balconies:
        y = top + b
        lk.put(v, x - 1, y, C(colour))
        lk.put(v, x + 1, y, C(colour))
        if lights:
            lk.put(v, x - 1, y - 1, C('#FFE2A0'))
            lk.put(v, x + 1, y - 1, C('#FFE2A0'))


def string_lights(v, x0, y0, x1, y1, sag, every=2, colours=('#FFEAB0', '#F2A450')):
    for i, (x, y) in enumerate(lk.cord(x0, y0, x1, y1, sag)):
        if (x - x0) % every == 0:
            lk.put(v, x, y, C(colours[(x // every) % len(colours)]))


def city(v):
    """The old city below at blue hour, out to the horizon: flat roofs, a domed mosque with
    two slim towers in the middle, another dome and tower against the last light in the
    west, windows lit warm, strings of small lights hung from the towers."""
    rnd = random.Random(21)
    # the far roofline
    for x in range(N):
        top = HORIZON - 1 - int(2.2 * lk.noise(x // 4, 1, 5))
        for y in range(top, HORIZON + 3):
            lk.put(v, x, y, C(FAR))
    # the mosque in the middle, its dome lit soft from below: a drum, the dome, two towers
    for x in range(23, 34):
        for y in range(HORIZON - 3, HORIZON + 3):
            lk.put(v, x, y, C(FAR))
    dome(v, 28.5, HORIZON - 3, 4.0, DOME, rim=DOME_RIM)
    for x in range(24, 33, 2):
        lk.put(v, x, HORIZON - 1, C('#D8A860'))         # the drum's row of little windows
    tower(v, 20, 26, HORIZON + 2, FAR, balconies=(3,))
    tower(v, 37, 27, HORIZON + 2, FAR, balconies=(3,))
    # in the west, against the glow: a dome and a taller tower
    dome(v, 54.5, HORIZON - 2, 3.0, FAR)
    tower(v, 59, 20, HORIZON + 2, FAR, balconies=(4, 9))
    for x in range(58, 61):
        for y in range(HORIZON - 3, HORIZON + 2):
            lk.put(v, x, y, C(FAR))
    # the middle city
    x = 0
    while x < N:
        w = rnd.randint(5, 9)
        block(v, x, min(N - 1, x + w - 2), HORIZON + 1 + rnd.randint(0, 3), MID, rnd, lit=0.4)
        x += w
    # the near roofs
    x = -2
    while x < N:
        w = rnd.randint(8, 12)
        block(v, x, min(N - 1, x + w - 2), HORIZON + 6 + rnd.randint(0, 2), NEAR, rnd, lit=0.45, every=4,
              wide=2)
        x += w
    # strings of small lights hung from the mosque's towers, and one across a street in the west
    string_lights(v, 21, 29, 36, 30, 3.0)
    string_lights(v, 51, HORIZON + 1, 63, HORIZON - 1, 1.5, colours=('#FFEAB0', '#F2A450'))


# ---- the balcony

def pier(v):
    """The house's wall at the left, limestone, and the iron bracket the lantern hangs from."""
    for y in range(0, FLOOR + 1):
        for x in range(0, PIER + 1):
            edge = x == PIER
            course = y % 6 == 0
            lk.put(v, x, y, M('rl_stone', 2.8 + (0.9 if edge else 0) - (0.8 if course and not edge else 0), 0.9))
    # the bracket, dark bronze: a bar out from the wall, a curved brace under it, a knob at its
    # end and the hook the chain hangs from, lit warm underneath by the lantern
    hx, hy = HANG
    for x in range(PIER + 1, hx + 2):
        lk.put(v, x, hy, M('brass', 2.8 if x <= hx else 4.0, 0.6))
    for (x, y) in ((PIER + 1, hy + 4), (PIER + 2, hy + 3), (PIER + 3, hy + 2), (PIER + 4, hy + 1),
                   (PIER + 5, hy + 1), (PIER + 6, hy + 2)):
        lk.put(v, x, y, M('brass', 2.1, 0.8))
    lk.put(v, PIER + 1, hy - 1, M('brass', 2.0, 0.6))     # the plate it is fixed to the wall with
    lk.put(v, PIER + 1, hy + 5, M('brass', 2.0, 0.6))


def parapet(v):
    """The balcony's parapet: a coping along the top, a carved band of small pointed arches
    under it, a moulding, and plain stone below where the lanterns' patterns fall."""
    for x in range(PIER + 1, N):
        lk.put(v, x, COPING, M('rl_stone', 5.6, 1.0))
        lk.put(v, x, COPING + 1, M('rl_stone', 3.6, 0.9))
        ax = (x - PIER - 1) % 6
        for y in range(FACE0, FACE1 + 1):
            ay = y - FACE0
            step, recv = 3.2, 0.9
            # the arcade: pointed arches 4 wide and 3 tall, stone between
            if 1 <= ay <= 3 and 1 <= ax <= 4 and not (ay == 1 and ax in (1, 4)):
                step, recv = (1.3 if ax == 1 else 1.9), 0.55
            if ay == 4:
                step = 4.0           # the moulding under the arcade
            if ay == 5:
                step = 2.4           # its shadow
            if y == FACE1:
                step = 2.2           # the plinth
            lk.put(v, x, y, M('rl_stone', step, recv))


def floor(v):
    """Terracotta tiles in rows toward us."""
    rows = [(FLOOR, FLOOR + 1), (FLOOR + 2, FLOOR + 4), (FLOOR + 5, N - 1)]
    for i, (y0, y1) in enumerate(rows):
        w = (5, 7, 10)[i]
        off = (0, 3, 1)[i]
        for y in range(y0, y1 + 1):
            for x in range(N):
                joint = y == y0 or (x + off) % w == 0
                lk.put(v, x, y, M('rl_floor', (2.4 if joint else 3.0) + 0.3 * lk.noise(x // w, i, 3), 0.9))


# ---- the iftar tray

# a round brass tray on a folding stand, a bowl of dates and a glass of tea on it.
# B tray rim lit, b tray, d tray shadow; c/C glaze; e/E dates, s their gloss; t/T tea, g glass, G gold rim;
# w stand wood, W its lit edge
TRAY_ROWS = [
    '..............GgG....',
    '..............tTt....',
    '....sE.Es.....tTt....',
    '...eEeseEe.....t.....',
    '...CCCCCCCc...tTt....',
    '..bbcCCCCcbbbdGGGdb..',
    '.dbbbbbbbbbbbbbbbbbd.',
    'BBBBBBBBBBSSSBBBBBBBd',
    '..ddddddddddddddddd..',
    '...W.w.........w.W...',
    '....Ww...........wW..',
    '.....wW.......Ww.....',
    '......Ww.....wW......',
]
TRAY_LEGEND = {'B': ('brass', 5.6, 1.0), 'S': ('gilt', 8.0, 1.0), 'b': ('brass', 3.6, 0.9),
               'd': ('brass', 1.8, 0.7), 'c': ('rl_glaze', 4.6, 0.9), 'C': ('rl_glaze', 6.0, 1.0),
               'e': ('rl_date', 2.2, 0.8), 'E': ('rl_date', 3.4, 0.9), 's': ('rl_date', 6.4, 1.0),
               't': ('rl_tea', 3.6, 1.0), 'T': ('rl_tea', 5.2, 1.0), 'g': ('rl_glaze', 5.4, 0.8),
               'G': ('gilt', 6.4, 1.0), 'w': ('teak', 2.6, 0.8), 'W': ('teak', 4.0, 0.9)}


def tray_pixels():
    """{(x, y): character} of the tray and what is on it."""
    cx, rim = TRAY
    x0, y0 = cx - len(TRAY_ROWS[0]) // 2, rim - 7
    return {(x0 + i, y0 + j): ch for j, row in enumerate(TRAY_ROWS) for i, ch in enumerate(row) if ch in TRAY_LEGEND}


def tray(v):
    for (x, y), ch in tray_pixels().items():
        ramp, s, r = TRAY_LEGEND[ch]
        lk.put(v, x, y, M(ramp, s, r))


# ---- the standing lantern: a hexagonal fanous of pierced brass

# H highlight, h bright, b brass, d dark, k darkest; 1-5 light through the holes (1 hottest)
HERO_ROWS = [
    '.....dhd.....',
    '.....h.d.....',
    '......d......',
    '.....dHd.....',
    '......b......',
    '.....hHb.....',
    '....hH3bd....',
    '...hH3b3bd...',
    '..hHb2b2bbd..',
    '.hHbbbbbbbbd.',
    'hHHHHhhhhbbbd',
    '.dddddddddkk.',
    '.Hbhbbbbbdbk.',
    '.H4h,3,3,d,k.',
    '.h,h,,,,,d4k.',
    '.H4h3,2,3d,k.',
    '.h,h,212,d4k.',
    '.H4h21112d,k.',
    '.h,h,212,d4k.',
    '.H4h3,2,3d,k.',
    '.h,h,,,,,d4k.',
    '.H4h,3,3,d,k.',
    '.hbhbbbbbdbk.',
    'hHHHHhhhhbbbd',
    '..dbb4b4bbd..',
    '...dbbbbbd...',
    '.....hbd.....',
    '...hHhhbbd...',
    '..dddddddkd..',
]
METAL = {',': ('brass', 1.4), 'H': ('gilt', 6.8), 'h': ('brass', 5.0), 'b': ('brass', 3.4), 'd': ('brass', 2.1),
         'k': ('brass', 1.0)}


def hero_frames(v, n):
    cx, foot = HERO
    rows = HERO_ROWS
    x0, y0 = cx - len(rows[0]) // 2, foot - len(rows) + 1
    fl = breath(n, phase=0.35)
    frames = []
    for k in range(n):
        lift = (fl(k) - 1.0) / 0.12       # -1 .. +1
        f = {}
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch == '.':
                    # the inside of the lantern, seen through its frame: dark metal of the far side
                    continue
                x, y = x0 + i, y0 + j
                if ch.isdigit():
                    c = HOLE[max(0, min(len(HOLE) - 1, int(round(int(ch) - 0.8 * lift))))]
                else:
                    ramp, s = METAL[ch]
                    c = lk.ramp_colour(ramp, s + 0.4 * lift)
                f[(x, y)] = c
        frames.append(f)
    return frames


def hero_box():
    cx, foot = HERO
    w, h = len(HERO_ROWS[0]), len(HERO_ROWS)
    return (cx - w // 2, foot - h + 1, cx - w // 2 + w - 1, foot)


# ---- the hanging lantern: round, pierced, turning slowly on its chain

H_TOP = HANG[1] + 2               # its ring's row
HCX = HANG[0] + 0.5               # its axis, in panel coordinates
# its profile, top to bottom: (half-width, band)
H_PROFILE = [(1.5, 'ring'), (0.5, 'neck'), (1.5, 'cap'), (2.5, 'dome'), (3.5, 'dome_h'), (4.5, 'dome'),
             (5.5, 'rim'), (5.5, 'band'), (6.5, 'dots'), (6.5, 'star_t'), (6.5, 'star_m'), (6.5, 'star_b'),
             (6.5, 'dots2'), (5.5, 'band'), (5.5, 'rim'), (4.5, 'cone_h'), (3.5, 'cone'), (2.5, 'cone_h2'),
             (1.5, 'tip'), (0.5, 'tip'), (0.5, 'drop')]
MOTIFS = 8                        # identical motifs round the lantern: it turns one a loop


def h_rot(k, n):
    return 2 * math.pi / MOTIFS * k / n


def hole_pattern(band):
    """The holes a band has in each motif: (longitude offset in radians, level)."""
    a = 2 * math.pi / MOTIFS
    d = a * 0.24
    return {'dome_h': [(a / 2, 4)], 'dots': [(a / 2, 3)], 'star_t': [(0, 2)],
            'star_m': [(-d, 2), (0, 1), (d, 2)], 'star_b': [(0, 2)], 'dots2': [(a / 2, 3)],
            'cone_h': [(a / 2, 4)], 'cone_h2': [(0, 5)]}.get(band, [])


def hanging_frames(v, n):
    fl = breath(n, phase=0.0)
    frames = []
    for k in range(n):
        lift = (fl(k) - 1.0) / 0.12
        rot = h_rot(k, n)
        f = {}
        holes = {}
        for j, (hw, band) in enumerate(H_PROFILE):
            y = H_TOP + j
            xs = [x for x in range(int(HCX - hw - 1), int(HCX + hw + 1)) if abs(x + 0.5 - HCX) <= hw]
            for x in xs:
                u = (x + 0.5 - HCX) / max(hw, 0.5)
                lightness = 0.5 + 0.5 * u          # lit from the right, where the standing lantern is
                if band == 'ring':
                    f[(x, y)] = lk.ramp_colour('brass', 2.0 if x == int(HCX) else 5.0)
                    continue
                if band in ('neck', 'drop', 'tip'):
                    f[(x, y)] = lk.ramp_colour('brass', 3.0 + 2.0 * lightness)
                    continue
                if band == 'rim':
                    s = 3.0 + 3.4 * lightness
                    if 0.5 < u < 0.85:
                        s = 7.6
                    f[(x, y)] = lk.ramp_colour('brass', s + 0.3 * lift)
                    continue
                s = 1.4 + 2.6 * lightness
                if band == 'band':
                    s -= 0.6
                if 0.5 < u < 0.8 and band not in ('band',):
                    s += 1.6          # the highlight down its side
                f[(x, y)] = lk.ramp_colour('brass', s + 0.3 * lift)
            for m in range(MOTIFS):
                for (dlon, level) in hole_pattern(band):
                    lon = 2 * math.pi * m / MOTIFS + dlon - rot
                    face = math.cos(lon)
                    if face < 0.3:
                        continue
                    x = int(math.floor(HCX + hw * math.sin(lon)))
                    if abs(x + 0.5 - HCX) > hw - 1.0:      # never on its outline
                        continue
                    lev = level + (0 if face > 0.75 else 1 if face > 0.5 else 2)
                    holes[(x, y)] = min(holes.get((x, y), 9), lev)
        for (x, y), lev in holes.items():
            f[(x, y)] = HOLE[max(0, min(len(HOLE) - 1, int(round(lev - 0.8 * lift))))]
        frames.append(f)
    return frames


def hanging_box():
    return (int(HCX - 7), H_TOP, int(HCX + 7), H_TOP + len(H_PROFILE) - 1)


def chain(v):
    hx, hy = HANG
    for y in range(hy + 1, H_TOP):
        lk.put(v, hx, y, M('ink', 5.4 if y % 2 else 3.4, 0.7))


# ---- the patterns of light the lanterns throw

STAR = [(0, 0, 1.0), (-1, 0, 0.7), (1, 0, 0.7), (0, -1, 0.7), (0, 1, 0.7)]
DIAMOND = [(-1, 0, 0.8), (1, 0, 0.8), (0, -1, 0.8), (0, 1, 0.8)]
DOT = [(0, 0, 0.8)]


def stamp(out, x, y, shape, a):
    for (dx, dy, w) in shape:
        p = (int(math.floor(x + 0.5)) + dx, int(math.floor(y + 0.5)) + dy)
        out[p] = max(out.get(p, 0.0), a * w)


def hanging_spots(n):
    """Per frame {(x, y): strength}: the turning lantern's stars thrown on the plain stone of
    the parapet behind it and the dots between them on its moulding, moving the other way
    to the stars on its near side, and the holes of its foot thrown in a ring on the floor
    below it, turning with it."""
    out = []
    zp = 9.0                    # how far behind it the parapet's face is, in px
    fl = breath(n, phase=0.0)
    for k in range(n):
        f = {}
        rot = h_rot(k, n)
        for m in range(MOTIFS):
            for half, row, shape, strength in ((0.0, FACE0 + 6.4, STAR, 0.95), (0.5, FACE0 + 4.2, DOT, 0.6)):
                back = 2 * math.pi * (m + half) / MOTIFS - rot - math.pi
                c = math.cos(back)
                if c > 0.55:
                    x = HCX - zp * math.tan(back)
                    a = strength * lk.smoothstep((c - 0.55) / 0.3)
                    stamp(f, x, row + 0.8 * (1 / c - 1), shape, a * fl(k))
            lon2 = 2 * math.pi * (m + 0.5) / MOTIFS - rot
            x = HCX + 10.0 * math.sin(lon2)
            y = 60.0 + 2.6 * math.cos(lon2)
            if FLOOR + 1 <= y:
                stamp(f, x, y, DIAMOND if m % 2 else DOT, (0.45 + 0.15 * math.cos(lon2)) * fl(k))
        out.append(f)
    return out


def hero_spots(n):
    """The standing lantern's star and its dots thrown on the face behind it and on the floor."""
    cx, foot = HERO
    fl = breath(n, phase=0.35)
    pts = [(cx - 9, FACE0 + 6, STAR, 0.95), (cx + 9, FACE0 + 6, STAR, 0.95), (cx - 15, FACE0 + 6, DIAMOND, 0.6),
           (cx + 15, FACE0 + 6, DIAMOND, 0.6), (cx - 11, FLOOR + 5, STAR, 0.6), (cx + 11, FLOOR + 5, STAR, 0.6)]
    out = []
    for k in range(n):
        f = {}
        for (x, y, shape, a) in pts:
            stamp(f, x, y, shape, a * fl(k))
        out.append(f)
    return out


def spot_tint(frames, keep_off):
    def f(x, y, k):
        if k is None:
            k = 0
        if keep_off(x, y):
            return 0.0
        return frames[k % len(frames)].get((x, y), 0.0)
    return f


def bloom(v, cx, cy, r, amount=0.32, colour='#7A4A1E'):
    """The glow of a lantern in the night air round it: the city and sky behind (fixed colours)
    warmed a little, never beside the clock."""
    for plane in (v.back, v.base):
        for (x, y), p in list(plane.px.items()):
            if p[0] != 'c' or lk.near_calm(x, y):
                continue
            d = math.hypot(x + 0.5 - cx, (y + 0.5 - cy) * 0.9)
            if d < r:
                plane.put(x, y, C(mix(p[1], colour, amount * (1 - d / r) ** 2)))


# ---- the art version's string of little lanterns, tied to the wall and to a beam above

GARLAND = (PIER + 1, 3, 52, -4, 8.0)     # the cord: from (x0, y0) to (x1, y1), sagging
LITTLE = ['.b.', 'h2d', 'h1d', '.4.']   # a little lantern: its cap, two rows of light, its point


def garland(v):
    x0, y0, x1, y1, sag = GARLAND
    for (x, y) in lk.cord(x0, y0, x1, y1, sag):
        if 0 <= y:
            lk.put(v, x, y, M('ink', 4.0, 0.5))
    for x in range(x0 + 6, x1 - 3, 8):
        y = int(math.floor(lk.cord_y(x, x0, y0, x1, y1, sag))) + 1
        for j, row in enumerate(LITTLE):
            for i, ch in enumerate(row):
                if ch == '.':
                    continue
                if ch.isdigit():
                    p = C(HOLE[int(ch)])
                else:
                    p = M('brass', {'b': 3.5, 'h': 5.0, 'd': 2.4}[ch], 1.0)
                lk.put(v, x - 1 + i, y + j, p)


def paint(v):
    n = v.n
    stops = lk.night_sky(horizon=HORIZON)
    lk.sky(v, stops, glow_at=(62, HORIZON, 26, '#B8605A'), stars=10 if v.art else 4, star_y=24, seed=9)
    haze(v)
    moon(v)
    city(v)
    pier(v)
    parapet(v)
    floor(v)
    tray(v)
    chain(v)
    if v.art:
        garland(v)
    bloom(v, HCX, H_TOP + 10, 11, 0.4)
    bloom(v, HERO[0] + 0.5, HERO[1] - 13, 13, 0.4)
    hb, eb = hanging_box(), hero_box()

    on_tray = set(tray_pixels())

    def off(x, y):
        """Where the patterns do not fall: above the parapet, and on the tray (it is too near
        the lanterns for a pattern to show sharp on it)."""
        return y < COPING or (x, y) in on_tray
    lk.Light(HCX, H_TOP + 11, 20, 2.2, breath(n, 0.0), tint=0.8, colour=lk.CANDLE_TINT, box=hb).apply(v)
    lk.Light(HERO[0] + 0.5, HERO[1] - 12, 22, 2.6, breath(n, 0.35), tint=0.85, colour=lk.CANDLE_TINT,
             box=eb).apply(v)
    # the light that falls through the lanterns' feet on the floor under them
    lk.Light(HERO[0] + 0.5, HERO[1] - 1, 9, 1.4, breath(n, 0.35), tint=0.6, colour=lk.CANDLE_TINT, box=eb).apply(v)
    lk.Light(HCX, FLOOR + 3, 9, 0.8, breath(n, 0.0), tint=0.4, colour=lk.CANDLE_TINT, box=hb).apply(v)
    v.tints.append((spot_tint(hanging_spots(n), off), SPOT_TINT))
    v.tints.append((spot_tint(hero_spots(n), off), SPOT_TINT))
    v.anim('hanging', hanging_frames(v, n), lit=False)
    v.anim('hero', hero_frames(v, n), lit=False)


def keys(frames=(0, 5, 10, 15)):
    """8x zooms of the key moments, face and art (the hanging lantern brightest at 5, dimmest
    at 15), and the story: the turning lantern and the stars it throws, every fourth frame."""
    import json
    import pathlib
    import numpy as np
    from PIL import Image
    from lib import render_frames
    for name, rel in (('zoom-keys.png', 'scene.json'), ('zoom-art-keys.png', 'art/scene.json')):
        sc = json.loads(pathlib.Path(os.path.join(lk.DESIGNS, SLUG, rel)).read_text())
        fr = render_frames(sc)
        ims = [Image.fromarray(np.asarray(fr[k]).astype('uint8')).resize((512, 512), Image.NEAREST) for k in frames]
        sheet = Image.new('RGB', (520 * len(ims) - 8, 512), (40, 40, 40))
        for i, im in enumerate(ims):
            sheet.paste(im, (i * 520, 0))
        sheet.save(os.path.join(lk.DESIGNS, SLUG, name))
    from night_kit import crop_sheet
    crop_sheet(SLUG, (0, 24, 34, 63), range(0, FRAMES, 4), scale=8, name='zoom-story.png')


if __name__ == '__main__':
    lk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    keys()
