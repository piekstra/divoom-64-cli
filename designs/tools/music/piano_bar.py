"""piano-bar: Piano Bar, Music I: Late Night Radio's cocktail piano.

A hotel's piano bar late at night, seen from just behind the pianist's right shoulder, close
over the keys of a black grand. The keyboard runs across the lower half in the near view, its
ivory warm under a brass piano lamp that stands on the music desk with its long shade over
the keys. Two hands play: dark dinner-jacket sleeves rising from the panel's foot, white shirt
cuffs, the right hand in the lamp's light and the left dimmer at the edge of its pool, the
lamp rimming its finger tops, knuckles, thumb and cuff, fingers curved down onto the keys
between the black ones. Behind the keys stand the music desk's
polished black, its top edge lit, the nameboard and a thin red felt line. The lid is propped
open: its polished front edge runs up from behind the lamp to the panel's right edge, the
lamp warm in it near the shade, its glossy underside widening to the right over the gold of
the plate inside, a row of dark dampers along the plate's foot and the prop stick holding
the lid at the right. At the right the treble cheek carries the tip jar, a brandy snifter
with no brandy in it: a round belly on a short stem, its rim lit on the lamp's side, a few
folded bills and two coins in its bottom, a bill's corner standing up; and beyond the cheek the case's bentside curves away, a band of black
lacquer with its rim lit and the lamp and the window mirrored down it, over a leg and the
bar's dark plum carpet.

Behind the piano, tall windows: a dark mullion either side and the night sky over the clock
(the series' calm dark, running off the top and the sides), two far towers at the left with
a red beacon and a few lit windows, a few dim stars in the corners, and the city far below:
a fine line of lights along a violet haze at the horizon, neighbourhoods of lights thinning
toward the sill and two avenues running away to the horizon. On the face the calm dark fills
x 12-52, y 4-24 and nothing moves within a pixel of it.

The loop is one bar of the tune (16 frames of 197 ms, 3.15 s at 76 bpm, a beat every four
frames). The left hand presses its chord on beats one and three (frames 0-1, 8-9): its
fingers curl a row and the keys under them dip. The right hand plays a phrase: the middle
finger on the beat (frames 0-1), the index (3-4), the ring finger (6-8); then it lifts off
the keys (frames 9-12, one row, two, two, one), catching a little more of the lamp, and lands
on a chord with all four fingers (13-15). Every press is held at least three frames once its
key has come back up, so no pixel dips, returns and dips again within half a second. A glint runs out along the rim of the
case's curve once a loop, from the cheek to the panel's edge, passing behind the snifter; a window high in the far tower goes dark (frames 6-8) and lights
again (13-15). The lamp glows steady. No pixel changes faster than twice a second.

The art version fills the sky: the windows' header along the top, a small brass chandelier
hanging in front of the middle window with its crystals glinting in turn, a skyline of far
towers across the horizon with a few lit windows and a second beacon, and more stars. With no
clock to keep clear, its lid stands high on the long stick, about 31 degrees: the polished
front edge rises from behind the lamp across the windows and off the panel's top right, the
glossy underside below it warm with the lamp beside the shade and carrying the gold plate's
mirror image, the city and the prop stick showing in the gap between the lid and the case.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import music_kit as mk  # noqa: E402
from music_kit import M, C, N, mix, smoothstep, noise  # noqa: E402

SLUG = 'piano-bar'
FRAMES = 16
SPEED = 197          # 16 frames of 197 ms: 3.15 s, one bar of the tune at 76 bpm (a beat is 4 frames)
META = {"title": "Piano Bar", "category": "creative",
        "description": "Late in a hotel piano bar: a pianist's hands on the keys of a black grand under a brass "
                       "lamp, a brandy glass of tips on the case and the city's lights far below the tall windows. "
                       "#piano #latenight #pixelart"}

mk.register_ramps({
    # the pianist's dinner jacket: a warm black
    'pbar_suit': ['#050406', '#0A080B', '#100D11', '#161217', '#1E181E', '#282028', '#332A33', '#40353F',
                  '#50424E', '#62525E', '#766470'],
})

# ---- the layout

HORIZON = 27            # the city's far edge, under the calm dark
SILL = 38               # the windows' sill, behind the piano
MULLIONS = [(7, 9), (56, 58)]
DESK_TOP = 36           # the music desk's lit top edge, its face 37-41
NAMEBOARD = 42
FELT = 43
KEY_TOP = 44            # key tops 44-52, the black keys 44-48
BLACK_FRONT = 48
KEY_BOT = 52
KEY_FRONT = 53
SLIP = 54               # the key slip's lit edge, its face 55-57
KB_X1 = 44              # the keyboard runs from the left edge to here
CHEEK = (45, 48)        # the treble cheek block's columns
CHEEK_TOP = 41

LAMP_AT = (28.0, 31.0)  # the bulb under the lamp's shade


def put(v, x, y, p):
    mk.put(v, x, y, p)


def grid(x0, y0, rows):
    out = {}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch not in '. ':
                out[(x0 + i, y0 + j)] = ch
    return out


def paint_grid(v, px, legend):
    for (x, y), ch in px.items():
        if ch in legend:
            put(v, x, y, legend[ch])


def lamp_spec(x, y, reach=16.0, squash=1.4):
    """How strongly a glossy surface at (x, y) mirrors the lamp: 1 under it, 0 at `reach` px."""
    d = math.hypot((x - LAMP_AT[0]) / squash, y - LAMP_AT[1])
    return max(0.0, 1 - d / reach) ** 1.5


def overlap(a0, a1, b0, b1):
    return max(0.0, min(a1, b1) - max(a0, b0))


def baked(v, p, x, y):
    """The colour a pixel's paint shows in the steady lamplight."""
    return v.colour(p, x, y, 0) if p[0] == 'm' else p[1]


# ---- the sky and the city far below

SKY = mk.SKY_TOP + [(27, '#3A2244')]
GROUND = [(28, '#2C1A38'), (31, '#1A1026'), (38, '#0E0918')]
SODIUM, WARM, WHITE_L, COOL = '#FFA848', '#FFD490', '#FFF0DC', '#B4C4F0'
VX = 30.0               # where the city's avenues meet at the horizon
# far towers at the left, beyond the city: (x0, x1, top row)
TOWERS = [(0, 3, 17), (4, 6, 21)]
TOWER_WINDOWS = [(1, 19), (2, 22), (1, 24), (5, 23)]
OUT_WINDOW = (2, 22)    # the far light that goes out once a loop
FACE_STARS = [(3, 4), (8, 12), (61, 3), (62, 11), (55, 16)]
# the art version: the skyline across the middle, more stars
ART_TOWERS = [(11, 14, 19), (15, 17, 23), (20, 24, 15), (25, 27, 21), (36, 39, 20), (40, 43, 24),
              (46, 50, 17), (51, 53, 22)]
ART_WINDOWS = [(12, 21), (13, 24), (21, 18), (23, 20), (22, 23), (26, 24), (37, 22), (38, 25), (47, 19),
               (49, 22), (48, 25), (52, 24)]
ART_STARS = [(15, 8), (21, 4), (44, 6), (50, 11), (28, 16), (41, 14), (12, 14), (54, 7)]


def city(v):
    """The city far below the windows: a dark plain under a violet haze, a fine line of lights
    along the horizon, neighbourhoods of lights thinning out toward the sill, two avenues
    running away to the horizon, and two far towers at the left."""
    mk.backdrop(v, SKY, y1=HORIZON)
    for y in range(HORIZON + 1, SILL + 1):
        c = mk.stops_colour(GROUND, y)
        for x in range(N):
            v.back.put(x, y, C(c))
    for (x0, x1, top) in TOWERS + (ART_TOWERS if v.art else []):
        for x in range(x0, x1 + 1):
            for y in range(top, HORIZON + 1):
                v.back.put(x, y, C('#140E22' if x > x0 else '#1E1630'))
    lights = {}
    haze = lambda y: 0.6 * smoothstep(1 - (y - HORIZON - 1) / 4.0)     # noqa: E731
    for x in range(N):
        lights[(x, HORIZON + 1)] = mix(WARM if noise(x, 1) < 0.6 else SODIUM, '#4A2C52',
                                       0.5 + 0.3 * noise(x, 2))
    for s_, col in ((-3.2, WHITE_L), (2.4, SODIUM)):
        for y in range(HORIZON + 2, SILL + 1):
            x = int(round(VX + s_ * (y - HORIZON - 0.5)))
            if 0 <= x < N:
                lights[(x, y)] = mix(col, GROUND[0][1], haze(y))
    for y in range(HORIZON + 2, SILL + 1):
        d = y - HORIZON - 1
        for x in range(N):
            if any((x + dx, y + dy) in lights for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                continue
            hood = 0.5 + 0.5 * math.sin(x / 4.3 + 1.7 * math.sin(y / 3.1)) * math.cos(x / 9.7 - y / 5.0)
            if noise(x, y, 3) < hood * 0.55 / (1.0 + 0.45 * d):
                c = (WARM, SODIUM, WARM, COOL, WHITE_L)[int(noise(x, y, 4) * 5)]
                lights[(x, y)] = mix(c, GROUND[0][1], haze(y) + 0.35 * noise(x, y, 5))
    for (x, y), c in lights.items():
        v.back.put(x, y, C(c))
    for (x, y) in TOWER_WINDOWS + (ART_WINDOWS if v.art else []):
        v.back.put(x, y, C('#E8B060' if (x + y) % 3 else '#C8A070'))
    v.back.put(1, TOWERS[0][2] - 1, C('#C02838'))        # the tall tower's beacon
    if v.art:
        v.back.put(22, ART_TOWERS[2][2] - 1, C('#C02838'))
    for (x, y) in FACE_STARS + (ART_STARS if v.art else []):
        v.back.put(x, y, C(mix(mk.stops_colour(SKY, y), '#E8DEFF', 0.45)))


def windows(v):
    """Mullions between the tall windows: dark frames, lit along the edge toward the lamp. In the
    art version the windows' header runs along the top."""
    if v.art:
        for x in range(N):
            put(v, x, 0, C('#0E0A12'))
            put(v, x, 1, C('#1E1824'))
            put(v, x, 2, C('#2C2434'))
    for (x0, x1) in MULLIONS:
        lit = x1 if x0 < LAMP_AT[0] else x0
        for y in range(0, SILL + 2):
            for x in range(x0, x1 + 1):
                put(v, x, y, C('#2C2434' if x == lit else '#0E0A12'))


# ---- the art version's chandelier, hanging in front of the windows

CHANDELIER = (26, 3)
CHANDELIER_ROWS = [
    "......c......",   # 3 its chain from the ceiling
    "......c......",
    "......c......",
    ".....bBb.....",   # 6 the crown
    ".o...bBb...o.",   # 7 candle bulbs at the arms' ends
    ".aa..bBb..aa.",
    "..aaaaBaaaa..",   # 9 the arms
    "....kbBbk....",
    ".....kBk.....",   # 11 crystal drops
    "......k......",
]
CHANDELIER_LEGEND = {'c': C('#5A4430'), 'b': C('#7A5A28'), 'B': C('#C89A48'), 'a': C('#A07A34'),
                     'o': C('#FFE6B0'), 'k': C('#E8D8C8')}
# the crystals that catch the light, glinting in turn
CRYSTALS = [(4, 7), (8, 7), (5, 8), (7, 8), (6, 9)]


def chandelier(v):
    paint_grid(v, grid(CHANDELIER[0], CHANDELIER[1], CHANDELIER_ROWS), CHANDELIER_LEGEND)
    mk.halo(v, CHANDELIER[0] + 6, CHANDELIER[1] + 6, 8, '#FFC880', strength=0.22)


def crystal_glints(v):
    """The chandelier's crystals catching the light, each brightening once a loop in turn."""
    out = [dict() for _ in range(FRAMES)]
    for i, (dx, dy) in enumerate(CRYSTALS):
        p = (CHANDELIER[0] + dx, CHANDELIER[1] + dy)
        for k in range(FRAMES):
            w = 0.5 + 0.5 * math.cos(2 * math.pi * (k / FRAMES - i / len(CRYSTALS)))
            out[k][p] = mix('#8A7060', '#FFFFFF', w ** 2)
    return out


# ---- the grand: its lid, the inside, the music desk and the lamp

LID_L, LID_R = (12.0, 36.0), (64.0, 23.8)


def lid_edge(x):
    """The row where the open lid's polished front edge starts at column x."""
    (x0, y0), (x1, y1) = LID_L, LID_R
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)


def lid_under(x):
    """Where the lid's underside ends at column x: it shows more toward the right."""
    return lid_edge(x) + 1.3 + 6.0 * max(0.0, (x - LID_L[0]) / (LID_R[0] - LID_L[0])) ** 1.1


def rim_y(x):
    """The case's rim along the bentside, curving away to the right of the cheek."""
    t = max(0.0, (x - CHEEK[1]) / (N - 1 - CHEEK[1]))
    return CHEEK_TOP - 6.5 * t ** 0.55


def floor_y(x):
    """Where the inside of the case ends under the lid: the desk, the cheek or the rim."""
    if x <= KB_X1:
        return DESK_TOP
    if x <= CHEEK[1]:
        return CHEEK_TOP
    return int(math.floor(rim_y(x) + 0.5))


def interior(v, x, y, top):
    """Inside the case, `top` the first row under the lid in this column: the gold plate, in
    the lid's shadow along its top and warmer lower down, with a row of round holes; along its
    foot, behind the desk and the rim, the dampers' row of dark felt."""
    fl = floor_y(x)
    if y == fl - 1:
        return '#2A1C16' if x % 2 else '#0E0A0C'
    depth = (y - top) / max(1.0, fl - 1 - top)
    hole = (x + 3 * y) % 7 in (0, 1) and 0.3 < depth < 0.8 and fl - top > 4
    step = 2.2 + 3.0 * depth - (2.0 if hole else 0.0)
    return baked(v, M('brass', step, 0.8), x, y)


def lid(v):
    """The open lid: its polished front edge, warm where it mirrors the lamp and violet where it
    mirrors the sky, the dark underside beneath it, and the gold plate inside under that. Each
    pixel mixes what it covers, so the long edges are smooth."""
    for x in range(int(LID_L[0]), N):
        e, u = lid_edge(x), lid_under(x)
        fl = floor_y(x)
        hi = mix('#4A3E62', '#FFE8B8', lamp_spec(x, e, 34, 1.8))
        for y in range(int(math.floor(e - 0.5)), fl):
            if not v.free(x, y):
                continue
            a, b = y - 0.5, y + 0.5
            parts = []
            back = v.back.get(x, y)
            parts.append((overlap(-99, e, a, b), back[1] if back else '#000000'))
            parts.append((overlap(e, e + 1.0, a, b), hi))
            t = min(1.0, max(0.0, (y - e - 1) / max(1.0, u - e - 1)))
            parts.append((overlap(e + 1.0, u, a, b), mix('#0C0A12', '#4A3018', t ** 2.2)))
            parts.append((overlap(u, 99, a, b), interior(v, x, y, u)))
            r = g = bl = 0.0
            for w, c in parts:
                cr = mk.rgb(c)
                r, g, bl = r + w * cr[0], g + w * cr[1], bl + w * cr[2]
            put(v, x, y, C(mk.hexc((r, g, bl))))


PROP_X = 54


def prop(v):
    top = int(math.ceil(lid_under(PROP_X)))
    for y in range(top, int(rim_y(PROP_X)) + 1):
        put(v, PROP_X, y, C('#5A4A58'))
        put(v, PROP_X + 1, y, C('#120E16'))


# The art version has no clock to keep clear, so its lid stands on the long stick, about 31
# degrees up: its front edge runs from behind the lamp across the windows to the upper right,
# its glossy underside widens under it, and through the gap between the lid and the case the
# windows show, crossed by the prop stick.
HIGH_L, HIGH_R = (14.0, 36.5), (64.0, 6.0)
HIGH_PROP_X = 61


def high_edge(x):
    """The row where the high lid's polished front edge starts at column x."""
    (x0, y0), (x1, y1) = HIGH_L, HIGH_R
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)


def high_under(x):
    """Where the high lid's underside ends at column x: its far, curved edge seen from below."""
    t = max(0.0, (x - HIGH_L[0]) / (HIGH_R[0] - HIGH_L[0]))
    return high_edge(x) + 1.3 + 15.0 * t - 3.0 * math.sin(math.pi * t)


def plate_top(x):
    """The first row of the gold plate seen over the rim under the high lid."""
    t = max(0.0, (x - HIGH_L[0]) / (HIGH_R[0] - HIGH_L[0]))
    return floor_y(x) - 2.0 - 2.5 * t


def under_colour(v, x, y):
    """What shows at (x, y) behind the lid: the night outside (the mullion behind the gap is left
    out, so only the prop stick stands in it)."""
    p = v.back.get(x, y)
    return p[1] if p else '#000000'


def underside(x, y, e, u):
    """The high lid's glossy black underside at (x, y), `e` and `u` its front and far edges in
    this column: the windows' violet mirrored near the front edge, the gold plate's mirror image
    in a band near the far edge, and the lamp's warm glow spread in it beside the shade."""
    t = min(1.0, max(0.0, (y - e - 1) / max(1.0, u - e - 1)))
    c = mix('#0A0810', '#18121C', t)
    c = mix(c, '#3E3456', 0.4 * math.exp(-((t - 0.25) / 0.18) ** 2))
    gold = 0.75 * math.exp(-((t - 0.78) / 0.2) ** 2) * smoothstep(min(1.0, (x - 24) / 10.0))
    c = mix(c, '#7A5426', gold)
    return mix(c, '#E8A860', 0.85 * lamp_spec(x, y, 26, 1.4))


def lid_high(v):
    """The art version's lid on the long stick: its polished front edge, warm where it mirrors
    the lamp; the glossy underside, the lamp's glow spread in it near the shade and a faint lit
    line along its curved far edge; the windows through the gap under it; and the gold plate
    over the rim. Each pixel mixes what it covers, so the long edges are smooth."""
    for x in range(int(HIGH_L[0]), N):
        e, u, pt = high_edge(x), high_under(x), plate_top(x)
        fl = floor_y(x)
        pt = max(pt, u)
        hi = mix('#6A5A84', '#FFEAC0', lamp_spec(x, e, 40, 2.0))
        far = mix('#3A2E48', '#C89060', 0.6 * lamp_spec(x, u, 30, 1.6))
        for y in range(int(math.floor(e - 0.5)), fl):
            a, b = y - 0.5, y + 0.5
            behind = under_colour(v, x, y)
            parts = [(overlap(-99, e, a, b), behind),
                     (overlap(e, e + 1.0, a, b), hi),
                     (overlap(e + 1.0, u - 0.7, a, b), underside(x, y, e, u)),
                     (overlap(u - 0.7, u, a, b), far),
                     (overlap(u, pt, a, b), behind),
                     (overlap(pt, 99, a, b), interior(v, x, y, pt))]
            r = g = bl = 0.0
            for w, c in parts:
                cr = mk.rgb(c)
                r, g, bl = r + w * cr[0], g + w * cr[1], bl + w * cr[2]
            put(v, x, y, C(mk.hexc((r, g, bl))))


def prop_high(v):
    """The long prop stick under the high lid, standing on the rim, lit along its left side."""
    top = int(math.floor(high_under(HIGH_PROP_X)))
    for y in range(top, int(rim_y(HIGH_PROP_X)) + 1):
        put(v, HIGH_PROP_X, y, C('#6A5664'))
        put(v, HIGH_PROP_X + 1, y, C('#140F18'))


def desk(v):
    """The music desk standing at the back of the keys: black lacquer that mirrors the lamp,
    its top edge lit, the nameboard's edge and the red felt strip along the keys."""
    for x in range(0, KB_X1 + 1):
        put(v, x, DESK_TOP, C(mix('#2E2834', '#FFE6B4', lamp_spec(x, DESK_TOP, 20, 1.8))))
        for y in range(DESK_TOP + 1, NAMEBOARD):
            g = 0.4 * lamp_spec(x, y + 1, 11, 1.1)
            put(v, x, y, C(mix(mix('#0A080E', '#141018', (y - DESK_TOP) / 5), '#B07840', g)))
        put(v, x, NAMEBOARD, C(mix('#221C26', '#D8B078', lamp_spec(x, NAMEBOARD, 24, 1.8))))
        put(v, x, FELT, C(baked(v, M('velvet', 2.4, 0.6), x, FELT)))


def lamp(v):
    """A brass piano lamp on the music desk: its foot, a stem and a long shade over the keys,
    the bulb glowing under it."""
    rows = [
        "...hHHHHHHHHHh...",   # 27
        "..bBBBBBBBBBBBb..",   # 28
        "..dDDDDDDDDDDDd..",   # 29
        "...lLLLLLLLLLl...",   # 30 the glow under the shade
        "........s........",   # 31
        "........s........",   # 32
        "........s........",   # 33
        "........s........",   # 34
        ".......fFf.......",   # 35
    ]
    legend = {'h': M('brass', 6.4, 0.6), 'H': M('brass', 9.0, 0.6), 'B': M('brass', 5.6, 0.5),
              'b': M('brass', 3.4, 0.4), 'D': M('brass', 3.8, 0.4), 'd': M('brass', 2.4, 0.3),
              'L': C(mk.LAMP[0]), 'l': C(mk.LAMP[3]),
              's': M('brass', 5.4, 0.4), 'f': M('brass', 4.0, 0.5), 'F': M('brass', 7.4, 0.6)}
    paint_grid(v, grid(20, 27, rows), legend)


# ---- the keyboard

WHITE = 'CDEFGAB'


def white_keys():
    """(x0, note) for each white key: 2 px of ivory and a gap at x0 + 2."""
    return [(3 * i, WHITE[i % 7]) for i in range((KB_X1 + 1) // 3)]


def black_keys():
    """The black keys' columns: two px over the gap after C, D, F, G and A."""
    return [(x0 + 2, x0 + 3) for (x0, n) in white_keys() if n in 'CDFGA' and x0 + 3 <= KB_X1]


def key_of(x):
    """The white key (its x0) under column x."""
    return 3 * (x // 3)


def key_px(pressed=()):
    """{(x, y): paint} for the keyboard; pressed: the white keys (their x0) held down."""
    out = {}
    blacks = {x for pair in black_keys() for x in pair}
    for (x0, n) in white_keys():
        down = x0 in pressed
        for x in (x0, x0 + 1):
            for y in range(KEY_TOP, KEY_BOT + 1):
                step = 5.0 - 0.12 * (y - KEY_TOP) - (1.8 if down else 0.0)
                out[(x, y)] = M('ivory', step, 0.9)
            out[(x, KEY_FRONT)] = M('ivory', 2.4 - (1.0 if down else 0.0), 0.6)
        for y in range(KEY_TOP, KEY_FRONT + 1):
            out[(x0 + 2, y)] = M('ivory', 2.6, 0.7)
    for x in blacks:
        out[(x, KEY_TOP)] = M('vinyl', 3.4, 0.5)
        for y in range(KEY_TOP + 1, BLACK_FRONT):
            out[(x, y)] = M('vinyl', 1.4, 0.3)
        out[(x, BLACK_FRONT)] = M('vinyl', 0.4, 0.2)
    for x in range(0, KB_X1 + 1):
        out[(x, SLIP)] = C(mix('#2A2430', '#E8C894', lamp_spec(x, SLIP - 14, 30, 1.6)))
        for y in range(SLIP + 1, SLIP + 4):
            out[(x, y)] = C(mix('#141018', '#08060A', (y - SLIP) / 3))
        for y in range(SLIP + 4, N):
            out[(x, y)] = C('#060408')
    return out


# ---- the case's curve at the right, and the glass on it

def band_bottom(x):
    """The bentside's lower edge: the case is 11 px deep at the cheek and 8 at the panel's edge."""
    t = max(0.0, (x - CHEEK[1]) / (N - 1 - CHEEK[1]))
    return rim_y(x) + 11.0 - 3.0 * t


LEG = [
    "LLLLLld",   # 58 the leg's block under the case, lit at its left
    ".LLlld.",
    ".Llld..",
    ".Llld..",
    "..Lld..",
    "..Lld..",
]


def case(v):
    """The treble cheek, the bentside curving away to the right as a band of black lacquer with
    its rim lit and the lamp and the window mirrored in it, a leg under the cheek and the bar's
    dark carpet beyond."""
    for x in range(CHEEK[0], N):
        y0 = SLIP + 4 if x <= CHEEK[1] else int(math.floor(band_bottom(x) + 0.5)) + 1
        for y in range(y0, N):
            glow = 0.35 * max(0.0, 1 - math.hypot((x - 48) / 1.4, y - 50) / 16.0)
            put(v, x, y, C(mix(mix('#1C0E18', '#0E070C', (y - 40) / 23.0), '#5A2A1A', glow)))
    for x in range(CHEEK[0], CHEEK[1] + 1):
        put(v, x, CHEEK_TOP, C(mix('#3A3040', '#F0D0A0', 0.7 * lamp_spec(x, CHEEK_TOP, 30, 1.8))))
        for y in range(CHEEK_TOP + 1, SLIP + 4):
            put(v, x, y, C('#1E1824' if x == CHEEK[0] else '#120E16'))
    paint_grid(v, grid(CHEEK[0], SLIP + 4, LEG), {'L': C('#3A3040'), 'l': C('#16121A'), 'd': C('#08060A')})
    for x in range(CHEEK[1] + 1, N):
        r = int(math.floor(rim_y(x) + 0.5))
        b = int(math.floor(band_bottom(x) + 0.5))
        put(v, x, r, C(rim_colour(x)))
        fade = smoothstep(1 - (x - CHEEK[1]) / 17.0)
        for y in range(r + 1, b + 1):
            u = (y - r) / max(1, b - r)
            line = math.exp(-((y - rim_y(x) - 3.2) / 0.7) ** 2)          # the windows' glow, mirrored
            warm = math.exp(-((x - 50.5) / 1.1) ** 2) * smoothstep(u / 0.3)   # the lamp, mirrored
            c = mix('#1A1620', '#0A080E', u)
            c = mix(c, mix('#5A4C78', '#C89A70', fade), 0.75 * line * (0.35 + 0.65 * fade))
            c = mix(c, '#B08058', 0.6 * warm)
            put(v, x, y, C(c))
        put(v, x, b + 1, C('#060408'))


def rim_colour(x):
    return mix('#4A4060', '#FFE0B0', 0.8 * smoothstep(1 - (x - 49) / 15.0))


GLASS = (46, 32)
# the tip jar: a brandy snifter, empty of brandy. Its rim a little narrower than its round
# belly, the glass lit on the lamp's side (left) and dim on the far one, a shine down the
# belly, the empty glass above the tips dark and clear with the room in it; in its bottom a
# few folded bills (green, lit and shaded), a bill's folded corner standing up and two brass
# coins; a short stem and a round foot on the cheek.
GLASS_ROWS = [
    ".xxxxx.",   # 32 the rim's far edge, seen a little from above
    ".wiiig.",   # 33 the rim's near edge
    "whiiijg",   # 34 the shine; the empty glass
    "whiiBdg",   # 35 a folded bill's corner standing up
    "wBbcBbg",   # 36 bills and a coin
    ".wBkcg.",   # 37 the belly's round bottom
    "..wbg..",   # 38
    "...s...",   # 39 the short stem
    "..GGG..",   # 40 the foot
]
GLASS_LEGEND = {'w': C('#E8E4F0'), 'g': C('#6A6478'), 'x': C('#A8A0B8'), 'h': C('#FFFFFF'), 's': C('#A098AC'),
                'i': C('#2E2838'), 'j': C('#4A4258'),
                'G': C('#B8B0C4'), 'B': C('#A8C48C'), 'b': C('#5E7A4C'), 'd': C('#7E9C68'), 'c': C('#F0C860'),
                'k': C('#A87A30')}
GLASS_PX = {(i, j) for j, row in enumerate(GLASS_ROWS) for i, ch in enumerate(row)}


def glass(v):
    paint_grid(v, grid(GLASS[0], GLASS[1], GLASS_ROWS), GLASS_LEGEND)


# ---- the pianist's hands

RIGHT = [
    ".....Ff.......",   # the middle finger's tip, on the keys
    "..Ff.Ff.Ff....",
    "..Ff.Ff.Ff.F..",
    "..Ff.Ff.Ff.F..",
    ".KKKKKKKKKKKk.",   # the knuckles
    "tKHHHHHHHHHHk.",
    "tt.HHHHHHHHh..",   # the thumb, on its key
    ".t..hHHHHHh...",
    "....cCCCCc....",   # the cuff
    "...sSSSSSSs...",   # the sleeve, down off the panel
    "...sSSSSSSs...",
    "..sSSSSSSSs...",
    "..sSSSSSSSs...",
    "..sSSSSSSSSs..",
    ".sSSSSSSSSSs..",
    ".sSSSSSSSSSs..",
    ".sSSSSSSSSSs..",
    "sSSSSSSSSSSs..",
    "sSSSSSSSSSSs..",
]
LEFT = [r[::-1] for r in RIGHT]
LEFT[8] = "....cCCCCe...."   # the cuff, its end toward the lamp lit
# each finger's columns in the sprite, thumb first
FINGERS_R = {'i': (2, 3), 'm': (5, 6), 'r': (8, 9), 'p': (11,)}
HAND_LEGEND = {
    'F': M('skin_warm', 5.0, 0.9), 'f': M('skin_warm', 3.4, 0.6),
    'K': M('skin_warm', 5.4, 1.0), 'k': M('skin_warm', 3.4, 0.7),
    'H': M('skin_warm', 4.2, 0.9), 'h': M('skin_warm', 2.8, 0.6), 't': M('skin_warm', 3.8, 0.8),
    'c': M('ivory', 6.0, 0.8), 'C': M('ivory', 8.0, 1.0),
    's': M('pbar_suit', 3.0, 0.4), 'S': M('pbar_suit', 4.4, 0.5),
}
# The left hand lies at the edge of the lamp's pool, so it is drawn in its own fixed colours,
# dimmer than the right: the lamp, above and to its right, rims the top of each finger, the
# knuckles, the thumb and the cuff's end; the back of the hand and the fingers' far sides stay
# in shadow.
LH_LEGEND = dict(HAND_LEGEND, **{
    'F': C('#9A603A'), 'f': C('#4E3222'),
    'K': C('#B47246'), 'k': C('#6A422E'),
    'H': C('#5C3A28'), 'h': C('#3E281C'), 't': C('#A0663E'),
    'c': C('#8C7E6C'), 'C': C('#D2C4AE'), 'e': C('#EEE0C6'),
})
# the top pixel of each finger, where the lamp catches it
LH_RIM = {'F': C('#CC8650'), 'f': C('#8A5634')}
RH_AT = (23, 45)
LH_AT = (0, 45)
# the right hand lifts after the phrase and lands again (rows up, each frame)
RH_LIFT = [0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 2, 2, 1, 0, 0, 0]
# which fingers are down in each frame
RH_DOWN = ['m', 'm', '', 'i', 'i', '', 'r', 'r', 'r', '', '', '', '', 'imrp', 'imrp', 'imrp']
LH_DOWN = ['imrp', 'imrp', '', '', '', '', '', '', 'imrp', 'imrp', '', '', '', '', '', '']


def hand(spr, x0, y0, down, mirrored, lift=0, legend=HAND_LEGEND, rim=None):
    """{(x, y): paint} for a hand, and the white keys its pressed fingers hold down. A pressed
    finger curls: its tip drops a row. A lifted hand rises into a little more of the lamp's light.
    With `rim`, the top pixel of each finger, pressed or not, takes the rim's colour."""
    out = {}
    keys = set()
    w = len(spr[0])
    cols = {}
    for f, cs in FINGERS_R.items():
        for c in cs:
            cols[(w - 1 - c) if mirrored else c] = f
    for (x, y), ch in grid(x0, y0, spr).items():
        i, j = x - x0, y - y0
        f = cols.get(i)
        p = legend[ch]
        if f and j < 4:
            top = min(jj for jj, row in enumerate(spr) if row[i] != '.')
            if f in down:
                if j == top:
                    continue
                top += 1
            if rim and j == top:
                p = rim[ch]
        out[(x, y)] = M(p[1], p[2] + 0.35 * lift, p[3]) if lift and ch not in 'sScC' else p
    last = len(spr) - 1
    for i, ch in enumerate(spr[-1]):          # the sleeve runs on off the panel's foot
        if ch != '.':
            for y in range(y0 + last + 1, N):
                out[(x0 + i, y)] = legend[ch]
    for f in down:
        cs = FINGERS_R[f]
        c = (w - 1 - cs[0]) if mirrored else cs[0]
        keys.add(key_of(x0 + c))
    return out, keys


def keyboard_frames(v):
    frames = []
    for k in range(FRAMES):
        lh, lk = hand(LEFT, LH_AT[0], LH_AT[1], LH_DOWN[k], True, legend=LH_LEGEND, rim=LH_RIM)
        rh, rk = hand(RIGHT, RH_AT[0], RH_AT[1] - RH_LIFT[k], RH_DOWN[k] if not RH_LIFT[k] else '', False,
                      RH_LIFT[k])
        g = key_px(lk | rk)
        g.update(lh)
        g.update(rh)
        frames.append({p: v.colour(m, p[0], p[1], k) if m[0] == 'm' else m[1] for p, m in g.items()
                       if 0 <= p[0] < N and 0 <= p[1] < N})
    return frames


# ---- the glint that runs along the case's curve

def glint(v):
    """A glint of light running out along the rim's curve once a loop, from the cheek to the
    panel's edge, brightening the rim and the lacquer just under it."""
    out = []
    for k in range(FRAMES):
        cx = 46.0 + 22.0 * k / FRAMES
        f = {}
        for x in range(CHEEK[1] + 1, N):
            g = math.exp(-((x - cx) / 1.6) ** 2)
            if g < 0.04:
                continue
            r = int(math.floor(rim_y(x) + 0.5))
            for y, c, a in ((r, rim_colour(x), g), (r + 1, mk.under(v, x, r + 1), 0.6 * g)):
                if (x - GLASS[0], y - GLASS[1]) not in GLASS_PX:
                    f[(x, y)] = mix(c, '#FFF8E8' if y == r else '#C8A070', a)
        out.append(f)
    return out


def far_light(v):
    """A window in the far tower goes dark mid-loop and lights again at its end."""
    lv = [1, 1, 1, 1, 1, 1, 0.7, 0.3, 0, 0, 0, 0, 0, 0.35, 0.7, 1]
    return [{OUT_WINDOW: mix('#1E1630', '#E8B060', lv[k])} for k in range(FRAMES)]


# ---- the picture

def paint(v):
    city(v)
    mk.halo(v, LAMP_AT[0], LAMP_AT[1] + 1, 10, '#FFC070', strength=0.3, squash=1.3)
    mk.light(v, LAMP_AT[0], LAMP_AT[1] + 13, 24, 4.6, tint='lamp', tint_share=0.25)
    mk.light(v, LAMP_AT[0] + 8, LAMP_AT[1] + 4, 22, 2.0, tint='lamp', tint_share=0.2)
    windows(v)
    if v.art:
        chandelier(v)
    if v.art:
        lid_high(v)
        prop_high(v)
    else:
        lid(v)
        prop(v)
    desk(v)
    case(v)
    glass(v)
    lamp(v)
    frames = keyboard_frames(v)
    still, moving = mk.still_and_moving(frames)
    for (x, y), c in still.items():
        put(v, x, y, C(c))
    v.anim('hands', moving, lit=False)
    v.anim('glint', glint(v), role='light', lit=False)
    v.anim('far', far_light(v), role='light', lit=False)
    if v.art:
        v.anim('crystals', crystal_glints(v), role='light', lit=False)


# ---- review sheets

OUT = os.path.join(mk.DESIGNS, SLUG)


def rendered(art=False):
    import json
    path = os.path.join(OUT, 'art', 'scene.json') if art else os.path.join(OUT, 'scene.json')
    with open(path) as fh:
        sc = json.load(fh)
    return mk.render_frames(sc)


def moments(frames=(0, 4, 8, 12), name='zoom-moments.png', art=False, scale=8, cols=None):
    """The face's (or the art version's) key frames at `scale`, side by side."""
    from PIL import Image
    fr = rendered(art)
    cols = cols or len(frames)
    rows = (len(frames) + cols - 1) // cols
    s = 64 * scale
    out = Image.new('RGB', (cols * (s + 8) - 8, rows * (s + 8) - 8), (40, 40, 40))
    for i, k in enumerate(frames):
        im = Image.fromarray(fr[k].astype('uint8')).resize((s, s), Image.NEAREST)
        out.paste(im, ((i % cols) * (s + 8), (i // cols) * (s + 8)))
    p = os.path.join(OUT, name)
    out.save(p)
    return p


def crop(box, frames=tuple(range(FRAMES)), name='zoom-crop.png', scale=12, art=False, cols=8):
    """A part of the picture, box (x0, y0, x1, y1), in each of `frames` at `scale`."""
    from PIL import Image
    fr = rendered(art)
    x0, y0, x1, y1 = box
    w, h = (x1 - x0 + 1) * scale, (y1 - y0 + 1) * scale
    rows = (len(frames) + cols - 1) // cols
    out = Image.new('RGB', (cols * (w + 6) - 6, rows * (h + 6) - 6), (60, 60, 60))
    for i, k in enumerate(frames):
        im = Image.fromarray(fr[k][y0:y1 + 1, x0:x1 + 1].astype('uint8')).resize((w, h), Image.NEAREST)
        out.paste(im, ((i % cols) * (w + 6), (i // cols) * (h + 6)))
    p = os.path.join(OUT, name)
    out.save(p)
    return p


KEEP = sorted({mk.stops_colour(mk.SKY_TOP, y).upper() for y in range(mk.SKY_TOP[-1][0] + 1)})

if __name__ == '__main__':
    mk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=KEEP)
    if '--quick' not in sys.argv:
        print(moments())
        print(moments(name='zoom-moments-art.png', art=True))
        print(moments(frames=(0, 11), name='zoom-lift.png'))
        print(crop((0, 40, 44, 63), frames=(0, 3, 6, 9, 11, 13, 14, 15), name='zoom-hands.png', scale=8, cols=4))
        print(crop((44, 30, 63, 46), frames=tuple(range(FRAMES)), name='zoom-glint.png', scale=8, cols=8))
        print(crop((0, 14, 10, 30), frames=tuple(range(FRAMES)), name='zoom-far.png', scale=8, cols=16))
        print(crop((20, 0, 44, 14), frames=(0, 3, 6, 9, 12), name='zoom-chandelier.png', scale=10, art=True, cols=5))
