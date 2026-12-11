"""paris-rooftops: Paris Rooftops, Cities after Dark, for Valentine's Day.

The rooftops of Paris at blue hour, seen from a garret window. Grey-blue zinc mansard
roofs step away across the picture, their steep slopes ribbed with standing seams and
broken by dormers, chimney stacks on them carrying rows of terracotta pots. Beyond them
the roofs of the city lie hazy along the horizon, where the sky fades from blue through
lavender to rose, and there, small, the iron lattice tower stands dark against the dusk
before its lights come on: it carries no light at all, only two close tones of iron in
the haze, and no light comes within two pixels of it (tower_clear() refuses one, and
tower_check() confirms after the build that its pixels never change). The sparkle is the
city's instead: below and beside the tower its windows and the lamps along a boulevard
come on across the loop, and the evening star breathes low in the rose dusk.

On the left, the nearest roof: a big dormer with a round pediment, lit gold, a couple
standing in it against the lamp behind them, and below it the top floor's tall windows
behind one wrought iron balcony running the whole front, a string of warm bulbs swagged
along it. Smoke curls from a pot on the chimney stack in the top left corner. Between,
lower roofs with small dormers and roof windows, and a stack by the tower's right. On the
right, another roof with a lit dormer and its stack. In the foreground, our own zinc sill
and a window box of red geraniums.

The loop's small story, frame by frame: the couple stand apart (0-3), she leans in (4),
he leans in and their heads meet (5), she rests her head against his (6-12), and they
draw apart the same way (13-14) and stand apart again (15-19). The lamp's light in their
window breathes a little, as a flame's would, and the smoke curls up all the while.
Around them the city twinkles: 17 lights in the far roofs and the lower roofs, each
fading up and staying lit, glinting once and settling, or breathing (at most twice a
loop), each at its own moment; a dark dormer in the lower roofs lights up; the bulbs on
the balcony breathe in turn.

The face keeps the deep blue behind the clock and the date unchanged, the smoke in the
left column beside them. The art version fills that sky: a young crescent moon, a bright
star and a few others, two thin clouds catching the last rose light, and the smoke rising
higher.

Helpers of this design's own: zinc_slope(), zinc_top() and gutter() for a mansard roof,
chimney_stack() (a stack with a row of pots), dormer() and small_dormer(), facade() (a
Haussmann front with a balcony), smoke() (a curling plume that never breaks into blobs),
tower() and far_roofs(), city_lights() with level() (lights coming on, glinting and
breathing), evening_star(), string_lights(), and tower_clear() and tower_check().
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cities_kit as ck  # noqa: E402
from cities_kit import M, C, mix, put, noise  # noqa: E402

SLUG = 'paris-rooftops'
FRAMES = 20
SPEED = 200
META = {"title": "Paris Rooftops", "category": "nature",
        "description": "A couple lean together in a lit dormer over the zinc rooftops of Paris at blue hour, "
                       "the city's lights coming on below the dark tower. #paris #nightcity #pixelart"}

# The design's own materials: geranium petals, a painted window box.
ck.register_ramps({
    'paris_geranium': ck.make_ramp(['#12050A', '#3E0A16', '#A01C2A', '#E23C3C', '#FF8A78']),
    'paris_box':      ck.make_ramp(['#060A08', '#122018', '#2C4A36', '#4E7458', '#86A88A']),
})

# ---- the layout, in panel pixels

TOWER_X = 43        # the tower's middle column
TOWER_BASE = 46     # its feet
L_X1 = 23           # the near roof's right end
L_TOP = 31          # its flat top
L_BRK = 33          # its break, where the steep slope starts
L_EAVE = 48         # its gutter
DORMER = (4, 19)    # the couple's dormer, outer columns
FACADE = 50         # the near building's front starts
M_X0 = 24           # the roofs between: their left end
M_TOP = 52          # their flat top: the far city shows above it, below the tower
R_X0 = 54           # the right roof's left end
R_TOP = 35
R_BRK = 37
R_EAVE = 50
BOX = (38, 52)      # our window box: its left end, its flowers' top row
SILL = 62           # our own sill


# ---- the sky

SKY = ck.SKY_TOP + [(30, '#1C3A78'), (34, '#2C4E90'), (37, '#4862A4'), (40, '#7472AE'),
                    (43, '#AA80AA'), (46, '#D894A0'), (50, '#EEAAA2'), (63, '#EEAAA2')]


def sky(v):
    ck.sky(v, SKY, stars=6 if v.art else 2, seed=9, star_y=22,
           glow_at=(TOWER_X - 2, 48, 20, '#F4B8A4'))
    if v.art:
        clouds(v)
        ck.moon(v, 21, 10, 2.6, crescent=0.62, halo=2)
        put(v, 38, 14, C('#F4F0FF'), v.back)                                 # a bright star


# The art version's clouds: two long thin wisps high up, their undersides catching the last
# rose light, thicker in the middle and broken at the ends: (x0, x1, y, thickness).
CLOUDS = [(25, 52, 19, 2.6), (8, 27, 23, 1.8)]


def clouds(v):
    for n, (x0, x1, y, thick) in enumerate(CLOUDS):
        for x in range(x0, x1 + 1):
            t = (x - x0) / (x1 - x0)
            th = thick * math.sin(math.pi * t) ** 0.7 * (0.65 + 0.5 * noise(x // 2, n, 61))
            rows = int(th + 0.5)
            for j in range(rows):
                yy = y - j
                lit = j == 0
                a = (0.34 if lit else 0.2) * (0.6 + 0.4 * math.sin(math.pi * t))
                put(v, x, yy, C(mix(sky_at(v, x, yy), '#D896B2' if lit else '#7E7EB4', a)), v.back)


def sky_at(v, x, y):
    p = v.back.get(x, y)
    return p[1] if p and p[0] == 'c' else ck.stops_colour(SKY, y)


# ---- the tower, far off: a dark silhouette, no light on it

TOWER = ["......a......",
         "......a......",
         "......a......",
         ".....aaa.....",
         ".....aba.....",
         ".....aba.....",
         ".....aba.....",
         ".....aba.....",
         "....aabaa....",
         "....ab.ba....",
         "....aaaaa....",
         "....ab.ba....",
         "...ab...ba...",
         "...ab...ba...",
         "..ab.....ba..",
         "..aaaaaaaaa..",
         "..ab.aaa.ba..",
         ".ab.a...a.ba.",
         ".aba.....aba.",
         "ab.........ba"]


def tower(v):
    """The iron tower in the distance: two close dark tones mixed with the sky's haze, the
    lattice a shade lighter, nothing lit."""
    top = TOWER_BASE - len(TOWER) + 1
    w = len(TOWER[0])
    for j, row in enumerate(TOWER):
        for i, ch in enumerate(row):
            if ch == '.':
                continue
            x, y = TOWER_X - w // 2 + i, top + j
            put(v, x, y, C(mix(sky_at(v, x, y), '#120E1E', 0.86 if ch == 'a' else 0.7)))


def far_roofs(v):
    """The roofs of the city beyond, hazy in the dusk: blocks of roofs along the horizon,
    their tops catching the rose, a few stacks and pots, a few small lit windows."""
    rnd = random.Random(17)
    x = 0
    while x < 64:
        w = rnd.randint(4, 8)
        top = rnd.choice((43, 44, 44, 45))
        if x + w >= TOWER_X - 7 and x <= TOWER_X + 7:
            top = 46
        for xx in range(x, min(64, x + w)):
            for y in range(top, 56):
                c = mix(sky_at(v, xx, y), '#2E2A48', 0.66 + 0.04 * (y - top))
                if y == top and abs(xx - TOWER_X) > 6:
                    c = mix(c, '#F4C4BC', 0.3)                                # (none at the tower's feet)
                put(v, xx, y, C(c))
        if rnd.random() > 0.45 and w >= 5:
            sx = x + rnd.randint(1, w - 3)
            for y in (top - 2, top - 1):
                for xx in (sx, sx + 1):
                    put(v, xx, y, C(mix(sky_at(v, xx, y), '#2E2A48', 0.62)))
            put(v, sx, top - 3, C(mix(sky_at(v, sx, top - 3), '#7A4A4A', 0.5)))
        x += w


# ---- roofs, dormers, stacks

def zinc_slope(v, x0, x1, y0, y1, step=3.6, rib=2):
    """A steep zinc slope: standing seams every `rib` columns a step lighter, darker toward
    its foot."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            seam = (x % rib) == 0
            put(v, x, y, M('zinc', step + (1.0 if seam else 0) - 0.07 * (y - y0), 0.8))


def zinc_top(v, x0, x1, y0, y1):
    """A mansard's shallow top slope, catching the sky: pale zinc, and a lit break below it."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            put(v, x, y, M('zinc', 6.0 + 0.5 * (y - y0), 0.8))
    for x in range(x0, x1 + 1):
        put(v, x, y1 + 1, M('zinc', 8.2, 0.9))


def gutter(v, x0, x1, y):
    for x in range(x0, x1 + 1):
        put(v, x, y, M('stone', 6.0, 0.9))
        put(v, x, y + 1, M('stone', 2.8, 0.9))


def chimney_stack(v, x0, x1, top, bottom, pots):
    """A chimney stack: a plaster stack lit on its left with a band of stone round it, a
    stone cap overhanging a pixel each side, and a row of terracotta pots on it (pots:
    (x, height) each, 2 wide, lit on the left, a collar under the rim). Returns the pots'
    tops."""
    for y in range(top + 1, bottom + 1):
        for x in range(x0, x1 + 1):
            st = 5.2 if x == x0 else 3.8 if x < x1 else 2.4
            if y == top + 3:
                st += 1.0                                                     # the band
            put(v, x, y, M('plaster', st, 0.8))
    for x in range(x0 - 1, x1 + 2):
        put(v, x, top, M('stone', 6.6 if x <= x1 else 4.0, 0.9))              # the cap
    for x in range(x0, x1 + 1):
        put(v, x, top + 1, M('plaster', 1.8, 0.8))                            # its shadow
    tops = []
    for (px, h) in pots:
        for j in range(h):
            y = top - 1 - j
            rim, collar = j == h - 1, j == h - 2
            put(v, px, y, M('terracotta', 8.6 if rim else 5.6 if collar else 7.2, 0.9))
            put(v, px + 1, y, M('terracotta', 6.6 if rim else 3.6 if collar else 4.8, 0.9))
        tops.append((px, top - h))
    return tops


def dormer(v, x0, x1, y0, y1):
    """The couple's dormer: a cream stone surround with a round-topped pediment and a little
    zinc cap, its window lit. Returns the window's inner box."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            st = 6.6 if x == x0 else 4.0 if x == x1 else 5.4
            put(v, x, y, M('plaster', st, 0.9))
    cx = (x0 + x1) / 2
    for j, (a, b) in enumerate(((x0 + 3, x1 - 3), (x0 + 1, x1 - 1), (x0, x1))):
        for x in range(a, b + 1):
            put(v, x, y0 - 3 + j, M('plaster', 7.2 if x < cx else 4.6, 0.9))
    for x in range(x0 + 4, x1 - 3):
        put(v, x, y0 - 4, M('zinc', 7.0, 0.9))
    win = (x0 + 2, y0 + 1, x1 - 2, y1 - 1)
    for (x, y), c in room(win, 0).items():
        put(v, x, y, C(c))
    for x in range(x0 - 1, x1 + 2):
        put(v, x, y1 + 1, M('stone', 6.0, 0.9))                               # the sill
    return win


def room(win, k):
    """The lit room seen through the couple's window in frame k: a lamp's warm light,
    brightest round it at the top middle, its pool breathing a little as a flame would,
    {(x, y): colour}."""
    ix0, iy0, ix1, iy1 = win
    f = FLAME[k % len(FLAME)]
    out = {}
    for y in range(iy0, iy1 + 1):
        for x in range(ix0, ix1 + 1):
            d = math.hypot((x - (ix0 + ix1) / 2) / max(1, ix1 - ix0), (y - iy0 - 2) / max(1, iy1 - iy0))
            out[(x, y)] = ck.WINDOW[1] if d < 0.2 * f else ck.WINDOW[2] if d < 0.44 * f else ck.WINDOW[3]
    return out


# the lamp's pool, frame by frame: a slow breath with a small waver, as a flame behind glass
FLAME = [1.0 + 0.09 * math.sin(2 * math.pi * k / 20) + 0.05 * math.sin(2 * math.pi * 2 * k / 20 + 1.1)
         for k in range(20)]


def small_dormer(v, x0, y0, lit):
    """A small far dormer, 4 wide with a round top, lit or dark."""
    rows = [".ss.",
            "sggs",
            "sggs",
            "SSSS"]
    g = C(ck.WINDOW[3]) if lit else M('glass', 3.4, 1.0)
    ck.sprite(v, x0, y0, rows, {'s': M('plaster', 5.0, 0.9), 'S': M('stone', 5.4, 0.9), 'g': g})


def facade(v, x0, x1, y0, y1, windows, balcony=None):
    """A Haussmann front under the roof: cream stone in courses, tall windows (lit or dark),
    and wrought iron: a rail across each window or, with balcony (its top row), one balcony
    running the whole front, the lit rooms showing between its bars. Returns the lit
    windows' middles."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            put(v, x, y, M('plaster', 3.8 + (0.7 if (y - y0) % 4 == 0 else 0), 0.7))
    for x in range(x0, x1 + 1):
        put(v, x, y0, M('stone', 5.8, 0.9))                                    # a cornice
    lights = []
    for (wx, lit) in windows:
        for y in range(y0 + 2, y1 + 1):
            for x in range(wx, wx + 3):
                if lit:
                    c = ck.WINDOW[2] if y < y0 + 5 else ck.WINDOW[3]
                    put(v, x, y, C(ck.WINDOW[1] if x == wx + 1 and y0 + 3 <= y <= y0 + 4 else c))
                else:
                    put(v, x, y, M('glass', 2.6 + (0.8 if y == y0 + 2 else 0), 1.0))
        if balcony is None:
            for x in range(wx - 1, wx + 4):
                put(v, x, y0 + 7, M('ink', 6.0, 1.0))
            for x in range(wx - 1, wx + 4, 2):
                put(v, x, y0 + 8, M('ink', 5.0, 1.0))
        if lit:
            lights.append((wx + 1, y0 + 5))
    if balcony is not None:
        for x in range(x0, x1 + 1):
            put(v, x, balcony, M('ink', 6.4, 1.0))                              # its rail
            if x % 2 == 0:
                put(v, x, balcony + 1, M('ink', 5.0, 1.0))                      # its bars
                put(v, x, balcony + 2, M('ink', 5.0, 1.0))
            put(v, x, balcony + 3, M('ink', 4.2, 1.0))
            put(v, x, balcony + 4, M('stone', 5.6, 0.9))                        # its slab
    return lights


# ---- the near roof, the couple's dormer and its stack

def near_roof(v):
    zinc_top(v, 0, L_X1, L_TOP, L_BRK - 1)
    zinc_slope(v, 0, L_X1, L_BRK + 1, L_EAVE - 1)
    gutter(v, 0, L_X1 + 1, L_EAVE)
    win = dormer(v, DORMER[0], DORMER[1], L_BRK + 1, L_EAVE - 2)
    tops = chimney_stack(v, 1, 9, 22, L_TOP - 1, [(1, 3), (4, 4), (7, 3)])
    lights = facade(v, 0, L_X1, FACADE, 63, [(2, True), (10, False), (18, True)], balcony=57)
    return win, tops, lights


def mid_roofs(v):
    """The roofs between, lower and nearer than the far city: a zinc slope running down behind
    our sill, a small dormer lit and one dark (it lights in the loop), and a stack with its
    pot against the haze by the tower's right. Returns the dark dormer's panes."""
    zinc_top(v, M_X0, R_X0, M_TOP, M_TOP)
    zinc_slope(v, M_X0, R_X0, M_TOP + 2, SILL - 1, step=3.4)
    small_dormer(v, 26, M_TOP + 3, True)
    small_dormer(v, 32, M_TOP + 3, False)
    chimney_stack(v, 51, 54, 46, M_TOP - 1, [(52, 2)])
    return [(33, M_TOP + 4), (34, M_TOP + 4), (33, M_TOP + 5), (34, M_TOP + 5)]


def right_roof(v):
    zinc_top(v, R_X0, 63, R_TOP, R_BRK - 1)
    zinc_slope(v, R_X0, 63, R_BRK + 1, R_EAVE - 1)
    gutter(v, R_X0 - 1, 63, R_EAVE)
    small_dormer(v, 58, R_BRK + 3, lit=True)
    chimney_stack(v, 55, 63, 26, R_TOP - 1, [(56, 3), (59, 4), (62, 3)])
    for y in range(R_EAVE + 2, 64):
        for x in range(R_X0, 64):
            put(v, x, y, M('plaster', 3.6, 0.7))


# ---- our window: the sill and the geraniums

# Our window box, on the zinc sill: geraniums in a painted box. R a petal in full light,
# r a petal, d a petal in shadow, L a leaf in light, l a leaf, k a leaf in shadow, s a
# stem, B the box's lit rim, b the box, D its shadow, Z the sill's lit edge, z the sill.
BOX_ROWS = ["..rRr..rR....Rr.....rR....",
            "..rrRd.rRRr.rRRr...rRRr.rR",
            "...dd..rrrd.rrrd..rRrrd.rr",
            "...sL...dd.L.dd.L.rrrd.s..",
            ".lLls.lLls.lLlsL.l.dd.lLl.",
            "lLLlllLLllkLLllLlLls.lLLll",
            "llkllklllkllkllklllklllkll",
            "kkBBBBBBBBBBBBBBBBBBBBBBBB",
            "..bbbbbbbbbbbbbbbbbbbbbbbb",
            "..DDDDDDDDDDDDDDDDDDDDDDDD",
            "ZZZZZZZZZZZZZZZZZZZZZZZZZZ",
            "zzzzzzzzzzzzzzzzzzzzzzzzzz"]


def window_box(v):
    leg = {'R': M('paris_geranium', 8.2, 0.9), 'r': M('paris_geranium', 6.4, 0.9),
           'd': M('paris_geranium', 4.2, 0.9), 'L': M('leaf', 7.0, 0.8), 'l': M('leaf', 5.2, 0.8),
           'k': M('leaf', 3.2, 0.8), 's': M('leaf', 4.4, 0.8), 'B': M('paris_box', 6.4, 0.9),
           'b': M('paris_box', 3.8, 0.8), 'D': M('paris_box', 2.0, 0.8), 'Z': M('zinc', 8.4, 0.9),
           'z': M('zinc', 3.2, 0.8)}
    ck.sprite(v, BOX[0], BOX[1], BOX_ROWS, leg)
    for x in range(M_X0, BOX[0]):
        put(v, x, SILL, leg['Z'])
        put(v, x, SILL + 1, leg['z'])


# ---- the couple, frame by frame

# Two people seen against the lamp behind them in the dormer's window, as silhouettes:
# a him (A where the lamp catches his edge), b her, a head shorter, her hair falling to
# her shoulders. Rows from the window's top; '.' is the lit room.
APART = ["............",
         "............",
         "............",
         "..aaa.......",
         "..aaa...bb..",
         "..aaa..bbbb.",
         "...a...bbbb.",
         ".aaaaa..bb..",
         "aaaaaaabbbb.",
         "aaaaaabbbbbb",
         "aaaaaabbbbbb"]
# she leans in
LEAN = ["............",
        "............",
        "............",
        "..aaa.......",
        "..aaa..bb...",
        "..aaa.bbbb..",
        "...a..bbbb..",
        ".aaaaa..bb..",
        "aaaaaaabbbb.",
        "aaaaaabbbbbb",
        "aaaaaabbbbbb"]
# he leans in: their heads touch
MEET = ["............",
        "............",
        "............",
        "...aaa......",
        "...aaa.bb...",
        "...aaabbbb..",
        "....a.bbbb..",
        ".aaaaa..bb..",
        "aaaaaaabbbb.",
        "aaaaaabbbbbb",
        "aaaaaabbbbbb"]
# and she rests her head against his
TOUCH = ["............",
         "............",
         "............",
         "...aaa......",
         "...aaabb....",
         "...aaabbb...",
         "....a.bbbb..",
         ".aaaaa..bb..",
         "aaaaaaabbbb.",
         "aaaaaabbbbbb",
         "aaaaaabbbbbb"]
# the story, frame by frame: apart, she leans in, he does, her head rests against his, and
# they draw apart the same way; one head moves a pixel at a time
STORY = [APART] * 4 + [LEAN, MEET] + [TOUCH] * 7 + [MEET, LEAN] + [APART] * 5


def couple_frames(win):
    ix0, iy0, ix1, iy1 = win
    cols = {'a': '#2C1810', 'b': '#4A1820'}
    out = []
    for k in range(FRAMES):
        f = {}
        rows = STORY[k]
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in cols:
                    f[(ix0 + i, iy1 - len(rows) + 1 + j)] = cols[ch]
        out.append(f)
    return out


# ---- smoke

SMOKE = '#9A96B6'


def smoke(n, x, y, height, lean=-0.08, curl=1.3, wave=11.0, puff=4.0, limit=None):
    """Chimney smoke curling up from (x, y) as one soft plume: narrow and dense at the pot,
    wider and thinner as it climbs, drifting `lean` px across a row. Its line is a slow S
    (one bend every `wave` rows) that travels up it once a loop, and puffs `puff` rows apart
    rise through it, so it curls and rises without breaking into blobs. Its density is mixed
    over the sky in four levels of lavender grey. limit(x, y): where it may be drawn (on the
    face, the side column clear of the clock). Seamless: every wave and puff comes round in
    n frames."""
    alphas = [0.18, 0.30, 0.43, 0.56]
    rise = max(1, int(round(height / puff / 2)))       # puffs passing a row in a loop
    out = []
    for k in range(n):
        f = {}
        for yy in range(int(y - height) - 2, int(y) + 1):
            h = y - yy
            t = max(0.0, h / height)
            if t > 1.05:
                continue
            cx = x + lean * h + curl * min(1.0, 0.3 + t) * math.sin(2 * math.pi * (h / wave - k / n))
            w = 0.8 + 2.1 * t
            body = (1 - min(1.0, t)) ** 0.75
            pulse = 0.72 + 0.28 * math.cos(2 * math.pi * (h / puff - rise * k / n))
            for xx in range(int(cx - 2 * w) - 1, int(cx + 2 * w) + 2):
                d = (xx - cx) / w
                dv = 1.35 * body * pulse * math.exp(-d * d)
                lvl = 3 if dv > 1.0 else 2 if dv > 0.66 else 1 if dv > 0.4 else 0 if dv > 0.2 else -1
                if lvl < 0 or not (0 <= xx < 64 and 0 <= yy < 64) or (limit and not limit(xx, yy)):
                    continue
                band = ck.stops_colour(SKY, (yy // 6) * 6 + 3)
                f[(xx, yy)] = mix(band, SMOKE, alphas[lvl])
        out.append(f)
    return out


# ---- the city's lights, the evening star, the string of bulbs

# The city's lights coming on at dusk: single pixels in the far roofs and on the lower roofs,
# below and beside the tower and never on it or within two pixels of it (tower_clear()
# refuses one there). (x, y, kind, colour, when):
#   'on'       fades up over two frames at frame `when`, stays lit, and fades down over two
#              frames three frames before it comes on again: one change a loop;
#   'glint'    lit low, flares at frame `when` and settles: one change a loop;
#   'breathe'  breathes once a loop from phase `when` (0..1); 'breathe2' twice (0.5 Hz).
# The street lamps along the boulevard below the tower come on one after another, and the
# others each at their own moment, so they never all light together.
CITY = [
    (25, 46, 'on', 'window', 3),          # windows in the far roofs, left of the tower
    (28, 48, 'breathe', 'window', 0.1),
    (31, 45, 'on', 'window', 11),
    (33, 48, 'glint', 'window', 7),
    (26, 50, 'breathe2', 'window', 0.6),
    (30, 51, 'on', 'window', 16),
    (24, 48, 'glint', 'window', 17),
    (29, 46, 'on', 'window', 7),
    (35, 50, 'on', 'lamp', 1),            # the boulevard's lamps, below the tower
    (39, 50, 'on', 'lamp', 5),
    (43, 50, 'on', 'lamp', 9),
    (47, 50, 'on', 'lamp', 13),
    (41, 51, 'breathe', 'window', 0.45),  # windows below them
    (50, 51, 'glint', 'window', 2),
    (37, 55, 'on', 'window', 18),         # small windows in the lower roofs
    (30, 60, 'breathe', 'window', 0.8),
    (24, 57, 'glint', 'window', 12),
]
# each colour's levels: low, half, full, and a glint's flare
LEVELS = {'window': (ck.WINDOW[5], ck.WINDOW[4], ck.WINDOW[3], ck.WINDOW[2]),
          'lamp': (ck.LAMP[4], ck.LAMP[2], ck.LAMP[1], ck.LAMP[0])}
HOLD = 13           # how many frames an 'on' light stays at full


def level(kind, when, k, n=FRAMES):
    """A city light's level in frame k: None (dark), 0 low, 1 half, 2 full, 3 flare."""
    if kind == 'on':
        r = (k - when) % n
        if r <= 1:
            return r
        if r <= HOLD + 1:
            return 2
        return {HOLD + 2: 1, HOLD + 3: 0}.get(r)
    if kind == 'glint':
        r = (k - when) % n
        return 3 if r == 0 else 2 if r == 1 else 1
    cycles = 2 if kind == 'breathe2' else 1
    b = 0.5 + 0.5 * math.sin(2 * math.pi * (cycles * k / n + when))
    return 0 if b < 0.34 else 1 if b < 0.67 else 2


def tower_pixels():
    top = TOWER_BASE - len(TOWER) + 1
    w = len(TOWER[0])
    return {(TOWER_X - w // 2 + i, top + j) for j, row in enumerate(TOWER) for i, ch in enumerate(row) if ch != '.'}


def tower_clear(points, margin=2):
    """Refuse any light within `margin` pixels of the tower: it stays dark, with no glow on
    it or round it."""
    near = {(x + dx, y + dy) for (x, y) in tower_pixels()
            for dx in range(-margin, margin + 1) for dy in range(-margin, margin + 1)}
    bad = sorted(set(points) & near)
    if bad:
        raise ValueError(f'lights on or beside the tower at {bad[:6]}')


def city_lights(dormer):
    """The city's lights, frame by frame, and the dark dormer in the lower roofs lighting up
    (fading up over two frames, lit for most of the loop). {(x, y): colour} per frame."""
    tower_clear([(x, y) for (x, y, _, _, _) in CITY] + dormer)
    out = []
    for k in range(FRAMES):
        f = {}
        for (x, y, kind, colour, when) in CITY:
            lv = level(kind, when, k)
            if lv is not None:
                f[(x, y)] = LEVELS[colour][lv]
        lv = level('on', 6, k)
        if lv is not None:
            for p in dormer:
                f[p] = LEVELS['window'][lv]
        out.append(f)
    return out


# The evening star, low in the rose dusk to the left of the tower, well clear of the clock:
# it breathes once a loop, a soft cross of light round it at its brightest.
EVENING_STAR = (30, 36)


def evening_star(v):
    x, y = EVENING_STAR
    tower_clear([(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)])
    out = []
    for k in range(FRAMES):
        b = 0.5 + 0.5 * math.sin(2 * math.pi * (k / FRAMES + 0.3))
        f = {(x, y): '#FFFFFF' if b > 0.67 else '#E4E6F6' if b > 0.34 else '#B8BEE0'}
        if b > 0.67:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                f[(x + dx, y + dy)] = mix(sky_at(v, x + dx, y + dy), '#E8ECFF', 0.3)
        out.append(f)
    return out


# A string of bulbs along the balcony under the couple's dormer: swags hung from hooks just
# above the rail, a bulb hanging every third pixel, warm white and amber in turn, each
# breathing once a loop at its own moment.
HOOKS = [(0, 54), (8, 54), (16, 54), (23, 54)]
BULB_LEVELS = {'white': (ck.LAMP[2], ck.LAMP[1], ck.LAMP[0]), 'amber': (ck.LAMP[4], ck.LAMP[3], ck.LAMP[2])}


def string_lights(v):
    """The strand's wire into the scene; returns its bulbs' frames and their places."""
    wire = []
    for (x0, y0), (x1, y1) in zip(HOOKS, HOOKS[1:]):
        for p in ck.catenary(x0, y0, x1, y1, 2.0):
            if p not in wire:
                wire.append(p)
    for (x, y) in wire:
        put(v, x, y, M('ink', 2.4, 1.0))
    bulbs = []
    for (x, y) in wire:
        if x % 3 == 1 and all(b[0] != x for b in bulbs):
            bulbs.append((x, max(yy for (xx, yy) in wire if xx == x) + 1))
    out = []
    for k in range(FRAMES):
        f = {}
        for i, (x, y) in enumerate(bulbs):
            b = 0.5 + 0.5 * math.sin(2 * math.pi * (k / FRAMES + (i * 0.381) % 1.0))
            f[(x, y)] = BULB_LEVELS['white' if i % 2 == 0 else 'amber'][0 if b < 0.34 else 1 if b < 0.67 else 2]
        out.append(f)
    return out, bulbs


# ---- the picture

def paint(v):
    sky(v)
    tower(v)
    far_roofs(v)
    dark_dormer = mid_roofs(v)
    right_roof(v)
    win, tops, lights = near_roof(v)
    window_box(v)
    wx = (win[0] + win[2]) / 2
    ck.window_light(wx, (win[1] + win[3]) / 2, 11, 1.6, tint=0.7, box=win).apply(v)
    for (lx, ly) in lights:
        ck.window_light(lx, ly, 6, 1.2, tint=0.5).apply(v)
    bulbs, _ = string_lights(v)
    v.anim('room', [room(win, k) for k in range(FRAMES)], role='light', lit=False)
    v.anim('city', city_lights(dark_dormer), role='light', lit=False)
    v.anim('evening-star', evening_star(v), role='light', lit=False)
    v.anim('bulbs', bulbs, role='light', lit=False)
    v.anim('couple', couple_frames(win), lit=False)
    sx, sy = tops[1]
    side = None if v.art else (lambda x, y: x <= 9 or y > 28)
    v.anim('smoke', smoke(FRAMES, sx + 0.5, sy - 1, 24 if v.art else 17, limit=side), lit=False)


def tower_check():
    """The tower stays dark: render both versions, confirm each of its pixels is the same
    colour in every frame, and print it with its brightest channel above the far roofs."""
    from lib import render_frames
    px = sorted(tower_pixels())
    for name in ('scene.json', os.path.join('art', 'scene.json')):
        with open(os.path.join(ck.DESIGNS, SLUG, name)) as f:
            fr = render_frames(dict(json.load(f), device_text=[]))
        moved = [p for p in px if any((g[p[1], p[0]] != fr[0][p[1], p[0]]).any() for g in fr)]
        brightest = max(max(int(c) for c in fr[0][y, x]) for (x, y) in px if y < TOWER_BASE)
        print(f'tower ({name}): {len(px)} px, {len(px) - len(moved)} unchanged in all {len(fr)} frames, '
              f'brightest channel {brightest}' + (f'  CHANGED at {moved[:6]}' if moved else ''))
        if moved:
            raise SystemExit('the tower must stay dark')


if __name__ == '__main__':
    ck.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    tower_check()
