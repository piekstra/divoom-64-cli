"""bosphorus-ferry: Bosphorus Ferry, Cities after Dark.

Istanbul at dusk, from the water. A classic passenger ferry of our own design lies large
across the picture, side on, bound to the right: a dark hull with a cream sheer line, two
white decks with a row of warm lit windows each, a wheelhouse, a slim mast, a cream funnel
with a black top and nothing on it, and an open top deck where a few passengers stand at
the rail. Behind it the city's hills lie in three layers of haze, rose-mauve far off and
violet near: rooftops, trees, domes and slender towers, no one building's portrait: a
great round dome off the bow, two slim towers astern. The sky runs
from the series' deep blue through violet and rose to apricot at the waterline, and the water holds those colours and the ferry's windows in broken strokes.

The loop's story (48 frames at 200 ms): gulls hang in the ferry's wake. The ferry eases
three pixels forward and the city's lights come on one by one. A passenger at the stern
holds out a piece of bread; one gull glides up, hangs beside the rail, takes it, and drops
back to its place. A soft plume leaves the funnel, drifts aft and fades. Then the ferry
eases back, the city's lights dim, and it is quiet again at the seam. All the while the
water streams aft past the hull in slow steps, which is what carries the ferry along.

The face keeps the deep sky behind the clock and date: everything lies below row 26. The
art version has its own larger ferry, the dome higher on its hill, long lit clouds, and gulls high in the sky.

Helpers of this design's own: ramped() (a level that rises and falls once a loop), hill(),
domes(), tower() and roofs() (the skyline), ferry() (from a table of measures, one for each
version), people(), gull(), story_place() (the gull that comes for the bread), plume(), stream()
(strokes of light that slide aft).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cities_kit as ck  # noqa: E402
from cities_kit import C, mix, put, noise  # noqa: E402

SLUG = 'bosphorus-ferry'
FRAMES = 48
SPEED = 200
META = {"title": "Bosphorus Ferry", "category": "nature",
        "description": "A ferry crosses the Bosphorus at dusk past domes and minarets, and a gull comes up to the rail "
                       "for a piece of bread. #istanbul #ferry #pixelart"}

# ---- the colours of the dusk

WHITE = ['#FFF8EC', '#EADFE8', '#BFB2D2', '#8A7FB0', '#5C5388']     # the ferry's paint, lit .. shade
HULL = ['#4A4474', '#2C284E', '#1C1A3A', '#121129']
SHEER = '#F6DDB4'
BOOT = '#A23E4C'
CREAM = ['#FFEBC0', '#EBCB98', '#B8916F']
BLACK = ['#4A4262', '#231F38', '#151226']
GLASS = ['#FFEDB8', '#FFCE74', '#F5A94E']                           # a lit window: hot, warm, low
CITY_LIGHT = ['#FFE2A0', '#FFC070']
GULL = {'W': '#FFFFFF', 'w': '#E4E2F4', 's': '#A9A4CC', 'g': '#6C6690', 'b': '#FFB040'}
BREAD = '#FFE9B4'

# The two versions' measures. Rows: horizon (the far shore), wl (waterline), sheer (the
# hull's top), d1 and d2 (the lit edges of the main and upper decks' roofs), win (rows of a
# window). Columns: stern, bow. The rest place the things on deck.
FACE = dict(horizon=46, wl=56, stern=14, bow=59, sheer=48, d1=43, d2=38, win=2, winw=3, gap=2,
            main=(17, 53), upper=(19, 50), roof1=(14, 55), roof2=(15, 52), funnel=(29, 34, 31), bridge=(41, 48, 33),
            mast=(44, 28), rail=36, folk=3)
ART = dict(horizon=45, wl=57, stern=6, bow=59, sheer=48, d1=41, d2=34, win=3, winw=3, gap=2,
           main=(10, 53), upper=(13, 50), roof1=(7, 55), roof2=(8, 52), funnel=(27, 34, 20), bridge=(40, 49, 27),
           mast=(44, 17), rail=31, folk=6)


def ramped(k, a, b, c, d):
    """A level that rises from 0 at frame a to 1 at b, holds to c and falls to 0 at d."""
    return ck.smoothstep((k - a) / max(1, b - a)) * (1 - ck.smoothstep((k - c) / max(1, d - c)))


def surge(k):
    """How far forward the ferry has eased in frame k: whole pixels, each held a while."""
    return sum(1 for f in (5, 9, 13) if k >= f) - sum(1 for f in (36, 40, 44) if k >= f)


# ---- sky

# The art version has no clock to keep dark sky for, so its colours climb higher.
ART_SKY = [(0, '#050D25'), (10, '#0C1C40'), (16, '#1E2C62'), (20, '#403578'), (25, '#7C488C'), (30, '#BE628A'),
           (35, '#EE8A78'), (40, '#FFB47C'), (45, '#FFC88C'), (63, '#FFC88C')]


def sky_stops(h):
    if h == ART['horizon']:
        return ART_SKY
    return ck.SKY_TOP + [(h - 18, '#3A3272'), (h - 16, '#70428A'), (h - 13, '#B85E8A'),
                         (h - 9, '#EE8A78'), (h - 5, '#FFB47C'), (h, '#FFC88C'), (63, '#FFC88C')]


def sky(v, m):
    ck.sky(v, sky_stops(m['horizon']), stars=7 if v.art else 0, seed=12, star_y=15)
    if v.art:
        # long thin clouds, lit from below
        for (cx, y, half, a) in ((50, 12, 13, 0.34), (44, 13, 9, 0.24), (12, 21, 13, 0.5), (19, 22, 10, 0.4)):
            for x in range(cx - half, cx + half + 1):
                t = 1 - abs(x - cx) / (half + 1)
                if 0 <= x < 64 and t > 0.12:
                    put(v, x, y, C(mix(ck.stops_colour(sky_stops(m['horizon']), y), '#F08CA0', a * min(1, 1.6 * t))), v.back)


# ---- the skyline

HAZE = ['#A85C86', '#633D78', '#372B5E']       # the hills, far .. near


def column(v, x, top, bottom, c, rim=None):
    for y in range(int(top), bottom + 1):
        put(v, x, y, C(rim if rim and y == int(top) else c))


def hill(v, bottom, height, c, rim=None):
    for x in range(64):
        column(v, x, bottom - int(round(height(x))), bottom, c, rim)


def domes(v, cx, top, shell, c, rim, side=1):
    """A great dome, round: its shell's rows as half widths from the crown down (wide at once,
    then straight), a single pixel on top, a low flat drum with a row of small lit windows, and
    a half dome stepping down in front of it toward `side`, with the hall's flat roof under both.
    rim is its lit upper left edge. Returns its pixels."""
    px = {(cx, top - 1): c}
    for j, half in enumerate(shell):
        for dx in range(-half, half + 1):
            px[(cx + dx, top + j)] = rim if dx <= (shell[j - 1] * -1 if j else 0) else c
    r, y = shell[-1], top + len(shell)
    for x in range(cx - r - 1, cx + r + 2):
        px[(x, y)] = mix(c, CITY_LIGHT[1], 0.6) if (x - cx) % 2 == 0 and abs(x - cx) < r else c
        px[(x, y + 1)] = c
        for yy in range(y + 2, y + 6):
            px[(x, yy)] = c
    hx = cx + 3 * side                                          # the half dome, a step lighter
    for j, half in enumerate([1, 3, 3]):
        for dx in range(-half, half + 1):
            px[(hx + dx, y + 2 + j)] = rim if j == 0 or abs(dx) == 3 and j == 1 else mix(c, rim, 0.45)
    for (x, y), col in px.items():
        put(v, x, y, C(col))
    return set(px)


def tower(v, x, top, base, c, rim, balconies):
    """A slim pencil of a tower: a 1 px tip two rows tall, then a shaft 2 px wide, lit on its left,
    with a darker row inside the shaft for each balcony (rows below the tip)."""
    px = {(x, top): c, (x, top + 1): c}                         # the tip
    for y in range(top + 2, base + 1):
        px[(x, y)] = px[(x + 1, y)] = c
        px[(x, y)] = mix(c, rim, 0.55)
    for b in balconies:
        px[(x, top + b)] = px[(x + 1, top + b)] = mix(c, '#1C1638', 0.5)
    for (px_x, y), col in px.items():
        put(v, px_x, y, C(col))
    return set(px)


def roofs(v, base, c, rim, seed, lo, hi):
    """A run of low flat roofs along row `base`, and among them round trees, a step bluer."""
    x = i = 0
    while x < 64:
        tree = noise(i, 3, seed) > 0.66
        w = 5 if tree else 4 + int(noise(i, 1, seed) * 3.5)
        h = lo + int(round(noise(i, 2, seed) * (hi - lo)))
        for dx in range(w):
            if tree:
                column(v, x + dx, base - h - (0 if dx in (0, w - 1) else 1), base, mix(c, '#24405A', 0.35))
            else:
                column(v, x + dx, base - h, base, c, rim)
        x += w
        i += 1


def skyline(v, m):
    """Three layers of the city and its lights' places, [(x, y)]."""
    h = m['horizon'] - 1
    up = 1 if v.art else 0
    c = HAZE
    rims = ['#B46A8A', '#8A5086', '#54427A']
    # far: one long soft hill, and far towers on it
    hill(v, h, lambda x: 4.8 + up + 1.4 * math.sin(x / 9.0 + 0.6) + 0.8 * math.sin(x / 4.1), c[0])
    # middle: the hill under the domes
    mid, rim = c[1], rims[1]
    hill(v, h, lambda x: 3.4 + up + 1.0 * math.sin(x / 7.0 + 3.6) + (x > 50) * 1.0, mid)
    roofs(v, h - 4, mid, rim, 58, 0, 2)
    # the landmarks, where the ferry leaves them in the open: the great dome off the bow, two
    # towers of different heights astern
    dark, edge = '#51346F', '#86508A'
    if v.art:
        marks = domes(v, 58, 28, [2, 4, 5, 5, 5, 5], dark, edge)
        marks |= tower(v, 2, 24, h - 4, dark, edge, (6, 10)) | tower(v, 6, 31, h - 4, mid, rim, (4,))
    else:
        marks = domes(v, 57, 32, [2, 4, 5, 5, 5], dark, edge)
        marks |= tower(v, 12, 30, h - 4, dark, edge, (5, 9)) | tower(v, 2, 35, h - 4, mid, rim, (4,))
    # near: rooftops and trees along the shore
    roofs(v, h, c[2], rims[2], 33, 2, 4 + up // 2)
    put_shore = mix(c[2], '#FFC287', 0.12)
    for x in range(64):
        put(v, x, h, C(put_shore))
    lights = []
    for x in range(0, 64):
        for y in range(h - 6 - up, h):
            p = v.base.get(x, y)
            if (x, y) not in marks and p and p[1] in c and noise(x, y, 91) > 0.62:
                if all(abs(x - a) + abs(y - b) > 3 for a, b in lights):
                    lights.append((x, y))
    return lights


# ---- water

def water_stops(h):
    return [(h, '#F0A07C'), (h + 2, '#CE7484'), (h + 6, '#7C4C86'), (h + 11, '#40387A'), (63, '#1E2456')]


def water_base(x, y, h):
    return ck.stops_colour(water_stops(h), y)


# how many pixels a row's strokes slide aft in a loop: they come round on themselves
def travel(y, h):
    return 8 if y < h + 4 else 12 if y < h + 9 else 24


def slide(y, h, k):
    """Whole pixels that row y's strokes have slid aft by frame k."""
    return k * travel(y, h) // FRAMES


def stream(x, y, h, k):
    """The stroke at (x, y) in frame k: 1 a light one, -1 a dark one, 0 none. Strokes lie on
    alternate rows, longer toward us, and slide aft."""
    u = (x + slide(y, h, k) + int(noise(y, 5, 17) * 72)) % travel(y, h)
    length = 3 if y < h + 4 else 5 if y < h + 9 else 8
    half = travel(y, h) // 2
    if (y - h) % 2 == 0 and u < length:
        return 1
    if (y - h) % 2 == 1 and half <= u < half + length - 1:
        return -1
    return 0


# ---- the ferry

def ferry(m):
    """The ferry as {(x, y): colour}, bow to the right, at its place at the loop's seam."""
    f = {}

    def row(x0, x1, y, c):
        for x in range(int(x0), int(x1) + 1):
            f[(x, y)] = c

    st, bow, wl, sh = m['stern'], m['bow'], m['wl'], m['sheer']
    # the hull: a rounded stern, a raked bow, a red boot line at the water
    for y in range(sh, wl + 1):
        d = y - sh
        x0 = st + max(0, d - 4)
        x1 = bow - int(round(d * 0.62))
        for x in range(x0, x1 + 1):
            c = HULL[1] if d < 3 else HULL[2]
            if x >= x1 - 1 and d < 6:
                c = HULL[0]
            f[(x, y)] = c
        if y == wl:
            row(x0, x1, y, BOOT)
    row(bow - 4, bow, sh, HULL[1])                                             # the sheer rises to the bow
    row(bow - 1, bow + 1, sh - 1, HULL[0])
    row(st, bow - 5, sh, SHEER)
    row(bow - 5, bow - 2, sh - 1, SHEER)
    row(bow - 2, bow + 1, sh - 2, SHEER)
    for x in range(st + 5, bow - 8, 5):                                        # portholes, dim
        f[(x, sh + 3)] = '#C98A52'

    def deck(span, roof, y_roof, floor):
        """A deck's white wall from below its roof's edge down to `floor`, with its windows."""
        a, b = span
        for y in range(y_roof + 1, floor):
            row(a, b, y, WHITE[1] if y > y_roof + 1 else WHITE[2])
            f[(a, y)] = WHITE[2]
        row(roof[0], roof[1], y_roof, WHITE[0])
        top = y_roof + 2
        x = a + 2
        while x + m['winw'] - 1 <= b - 1:
            for i in range(m['winw']):
                for j in range(m['win']):
                    f[(x + i, top + j)] = GLASS[0] if (j == 0 and i < 2) else GLASS[1] if j < 2 else GLASS[2]
            x += m['winw'] + m['gap']
        # the open ends under the roof: a post and a rail
        for x0, x1 in ((roof[0] + 1, a - 1), (b + 1, roof[1] - 1)):
            row(x0, x1, floor - 2, WHITE[2])
        f[(roof[0] + 1, floor - 1)] = WHITE[2]

    deck(m['main'], m['roof1'], m['d1'], sh)
    for y in range(m['d1'] + 1, sh):
        f[(m['roof1'][0] + 1, y)] = WHITE[2]
    deck(m['upper'], m['roof2'], m['d2'], m['d1'])
    for y in range(m['d2'] + 1, m['d1']):
        f[(m['roof2'][0] + 1, y)] = WHITE[2]

    # the funnel: cream, a black top, its shaded side aft
    fx0, fx1, ft = m['funnel']
    cap = max(3, (m['d2'] - ft) * 3 // 8)
    for y in range(ft, m['d2']):
        for x in range(fx0, fx1 + 1):
            i = x - fx0
            w = fx1 - fx0
            pal = BLACK if y < ft + cap else CREAM
            c = pal[0] if i == w - 1 else pal[2] if i == 0 else pal[1]
            f[(x, y)] = c
    row(fx0, fx1, ft, BLACK[0])
    # the wheelhouse: its roof, its windows, its wall
    bx0, bx1, bt = m['bridge']
    for y in range(bt + 1, m['d2']):
        row(bx0, bx1, y, WHITE[1])
        f[(bx0, y)] = WHITE[2]
    row(bx0 - 1, bx1 + 1, bt, WHITE[0])
    for y in range(bt + 2, bt + 2 + (2 if m is ART else 1)):
        for x in range(bx0 + 1, bx1 + 1):
            if (x - bx0) % 3:
                f[(x, y)] = GLASS[1]
    # the mast, with a lamp at its head
    mx, mt = m['mast']
    for y in range(mt, bt):
        f[(mx, y)] = WHITE[1] if y > mt else GLASS[0]
    f[(mx - 1, mt + 3)] = f[(mx - 2, mt + 2)] = WHITE[2]      # a short gaff, raked aft
    return f


def rail(m):
    """The top deck's rail, drawn over the passengers: a line and its posts."""
    f = {}
    for a, b in ((m['roof2'][0], m['funnel'][0] - 1), (m['funnel'][1] + 1, m['bridge'][0] - 2)):
        for x in range(a, b + 1):
            f[(x, m['rail'])] = WHITE[1]
            if (x - a) % 4 == 0:
                for y in range(m['rail'] + 1, m['d2']):
                    f[(x, y)] = WHITE[2]
    return f


# The passengers, left to right: (column from the top deck's stern end, hair, skin, coat).
PEOPLE = [(3, '#2A1C2C', '#E8B48C', '#D8485A'), (7, '#5A3A30', '#D89E78', '#3E9AA0'), (10, '#E0D4C8', '#E8B48C', '#E8A040')]


def people(m, reach):
    """The passengers behind the rail. The first, at the stern, holds out an arm: reach 0 (at
    rest), 1 (half out), 2 (out, with the bread), 3 (out, the bread gone)."""
    f = {}
    tall = m is ART
    feet = m['d2'] - 1
    head = m['rail'] - (5 if tall else 4)
    hand = None
    for i, (dx, hair, skin, coat) in enumerate(PEOPLE):
        x = m['roof2'][0] + dx - 3 + m['folk'] + (i if tall else 0)
        w = 3 if tall else 2
        for y in range(head + 2, feet + 1):
            for j in range(w):
                f[(x + j, y)] = mix(coat, '#1C1838', 0.35) if j == w - 1 else coat
        for j in range(2):
            f[(x + j, head)] = hair
            f[(x + j, head + 1)] = skin
        if i == 0 and reach:
            f[(x - 1, head + 2)] = coat                # the arm, raised aft
            if reach > 1:
                f[(x - 2, head + 1)] = skin
                hand = (x - 3, head)
                if reach == 2:
                    f[hand] = f[(hand[0], hand[1] - 1)] = BREAD
            else:
                f[(x - 2, head + 2)] = skin
    return f, hand


# ---- gulls, flying right: W lit white, w white, s shade, g a wing's dark tip, b the beak

BIG = {
    'up':    ["..g......",
              "..ww.....",
              "...WW....",
              "...WWW...",
              "wwWWWWWWb",
              "...sss..."],
    'level': [".........",
              ".........",
              "gww......",
              "..wWWW...",
              "wwWWWWWWb",
              "...sss..."],
    'down':  [".........",
              ".........",
              ".........",
              ".....WW..",
              "wwWWWWWWb",
              "..wWWs...",
              ".gws....."],
}
SMALL = {
    'up':    [".g....",
              ".wW...",
              "..WW..",
              "wWWWWb"],
    'level': ["......",
              "gw....",
              ".wWW..",
              "wWWWWb"],
    'down':  ["......",
              "......",
              "wWWWWb",
              ".wWs..",
              "gw...."],
}


def gull(rows, x, y, bread=False):
    """A gull with its beak's tip at (x, y)."""
    body = next(j for j, r in enumerate(rows) if r.endswith('b'))
    w = len(rows[0])
    f = {(x - w + 1 + i, y - body + j): GULL[ch] for j, r in enumerate(rows) for i, ch in enumerate(r) if ch != '.'}
    if bread:
        f[(x + 1, y)] = BREAD
    return f


def step_path(keys, k):
    """A place in frame k from [(frame, x, y)]: eased between, in whole pixels, looping."""
    keys = keys + [(FRAMES + keys[0][0],) + tuple(keys[0][1:])]
    for (a, x0, y0), (b, x1, y1) in zip(keys, keys[1:]):
        if a <= k < b:
            t = (k - a) / (b - a)
            return int(round(x0 + (x1 - x0) * t)), int(round(y0 + (y1 - y0) * t))
    return keys[0][1], keys[0][2]


def story_place(rest, hang, k):
    """The gull that comes for the bread: at rest, up to the rail in seven steps held two
    frames each, there a while, and back the same way."""
    i = min(7, max(0, (k - 8) // 2 + 1)) if k < 31 else max(0, 7 - ((k - 32) // 2 + 1)) if k >= 32 else 7
    return tuple(int(round(a + (b - a) * i / 7)) for a, b in zip(rest, hang))


def pose_at(poses, k):
    return [p for a, p in poses if k >= a][-1]


# ---- the plume

def plume(m, art, k):
    """{(x, y): strength} of the funnel's smoke: a soft trail that leaves the funnel, reaches
    aft, widening, and thins away from the funnel's end on, so each pixel rises and falls once."""
    fx0, fx1, ft = m['funnel']
    sx, sy = (fx0 + fx1) / 2 + surge(20), ft - 1.5
    reach, lift = (23, 7) if art else (19, 0.8)
    out = {}
    for y in range(0, ft):
        for x in range(max(0, int(sx - reach)), fx1 + 5):
            u = max(0.0, (sx - x) / reach)                        # 0 at the funnel .. 1 at the trail's end
            off = abs(y - (sy - lift * u ** 0.75)) + max(0, x - sx) * 0.5
            half = (1.6 + 2.6 * u) if art else (1.3 + 0.7 * u)
            if off >= half or not (art or y > 27):
                continue
            age = (k - 14) - 13 * u
            s = ramped(age, 0, 5, 7, 17) * 0.74 * (1 - 0.5 * u) * min(1, (1 - u) / 0.35) * (1 - (off / half) ** 2)
            if s > 0.04:
                out[(x, y)] = s
    return out


# ---- the picture

def paint(v):
    m = ART if v.art else FACE
    h, wl = m['horizon'], m['wl']
    sky(v, m)
    lights = skyline(v, m)
    for y in range(h, 64):
        for x in range(64):
            put(v, x, y, C(water_base(x, y, h)))

    def under(x, y):
        p = v.base.get(x, y) or v.back.get(x, y)
        return p[1] if p else '#000000'

    # the city's lights, each coming on in its turn and easing back before the seam
    glow = []
    for k in range(FRAMES):
        f = {}
        for i, (x, y) in enumerate(lights):
            on = 4 + (noise(x, y, 7) * 22)
            off = 39 + noise(x, y, 8) * 3
            base = 0.16 if noise(x, y, 6) < 0.5 else 0.55
            a = base + (0.95 - base) * ramped(k, on, on + 4, off, off + 5)
            f[(x, y)] = mix(under(x, y), CITY_LIGHT[i % 2], round(a * 8) / 8)
        glow.append(f)
    v.anim('city lights', glow, role='light', lit=False)

    boat = ferry(m)
    top = rail(m)

    # the water: the sky's strokes, the hull's dark and the windows' gold under it, the foam
    water = []
    for k in range(FRAMES):
        f = {}
        s = surge(k)
        for y in range(h, 64):
            for x in range(64):
                w = stream(x, y, h, k)
                b = water_base(x, y, h)
                if w > 0:
                    f[(x, y)] = mix(b, '#F2A08C', 0.3)
                elif w < 0:
                    f[(x, y)] = mix(b, '#1A1C4C', 0.28)
        # under the hull: its shade, then each window's light in broken strokes
        for y in range(wl + 1, 64):
            d = y - wl
            for x in range(m['stern'] + 2 + s, m['bow'] - 4 + s):
                f[(x, y)] = mix(f.get((x, y), water_base(x, y, h)), '#14133A', max(0.0, 0.66 - 0.06 * d))
            if d % 2 == 0 or d > 5:
                sway = [0, 1, 1, 0][((k + 4 * (d % 3)) // 12) % 4]
                for i, x0 in enumerate(range(m['main'][0] + 2, m['main'][1] - 2, m['winw'] + m['gap'])):
                    if noise(i, d, 3) < 0.12 + 0.05 * d:
                        continue
                    for j in range(m['winw'] + (d > 3)):
                        x = x0 + j + s + sway
                        f[(x, y)] = mix(f.get((x, y), water_base(x, y, h)), '#FFB85C', 0.86 - 0.07 * d)
        water.append(f)

    foam = []
    for k in range(FRAMES):
        f = {}
        s = surge(k)
        # the bow wave: three held poses
        pose = [0, 1, 2, 1][(k // 6) % 4]
        bx = m['bow'] - 5 + s
        shape = [[(0, 0, 1), (1, 0, .9), (2, 0, .6), (1, -1, .7), (-1, 0, .8), (-2, 0, .6),
                  (-3, 1, .6), (-4, 1, .5), (-5, 1, .4)],
                 [(0, 0, 1), (1, 0, 1), (2, 0, .8), (1, -1, .9), (2, -1, .6), (-1, 0, .8),
                  (-2, 1, .7), (-3, 1, .6), (-4, 1, .5), (-6, 1, .4)],
                 [(0, 0, 1), (1, 0, 1), (2, 0, .9), (3, 0, .6), (1, -1, 1), (2, -1, .8), (2, -2, .5),
                  (-1, 1, .8), (-2, 1, .7), (-4, 1, .6), (-5, 1, .5), (-7, 1, .4)]][pose]
        for dx, dy, a in shape:
            f[(bx + dx, wl + dy)] = a
        # along the waterline and astern: flecks that slide aft two frames a pixel
        sx = m['stern'] + 2 + s
        for x in range(0, sx + 1):
            d = sx - x
            u = (x + k // 2) % 12
            if u < 7 or d < 3:
                f[(x, wl)] = max(0.25, 0.95 - 0.035 * d)
            if 5 <= u < 11 and d > 1:
                f[(x, wl + 1)] = max(0.2, 0.7 - 0.03 * d)
            if 2 <= u < 6 and d > 5:
                f[(x, wl + 3)] = max(0.15, 0.5 - 0.02 * d)
        for x in range(sx + 1, bx - 8):
            if (x + k // 2) % 12 < 5:
                f[(x, wl + 1)] = 0.45
        foam.append({p: mix(water[k].get(p, under(*p)), '#FFF4EE', a) for p, a in f.items()
                     if 0 <= p[0] < 64 and p[1] < 64})
    v.anim('water', water, role='light', lit=False)

    smoke = []
    for k in range(FRAMES):
        smoke.append({p: mix(glow[k].get(p, under(*p)), '#D8C6E0', round(a * 16) / 16)
                      for p, a in plume(m, v.art, k).items() if 0 <= p[0] < 64 and p[1] >= 0})
    v.anim('plume', smoke, role='light', lit=False)

    ship, birds = [], []
    for k in range(FRAMES):
        s = surge(k)
        reach = 0 if k < 15 or k >= 34 else 1 if k < 17 or k >= 32 else 2 if k < 29 else 3
        f = dict(boat)
        folk, _ = people(m, reach)
        for p, c in folk.items():
            if p not in boat:
                f[p] = c
        f.update(top)
        f = {(x + s, y): c for (x, y), c in f.items()}
        ship.append({p: c for p, c in f.items() if 0 <= p[0] < 64 and 0 <= p[1] < 64})

    _, hand = people(m, 2)
    hx, hy = hand[0] + surge(20) - 2, hand[1]
    for k in range(FRAMES):
        f = {}
        for g in (GULLS_ART if v.art else GULLS_FACE):
            x, y = step_path(g['path'], k)
            f.update(gull(g['size'][pose_at(g['poses'], k)], x, y))
        st = STORY_ART if v.art else STORY_FACE
        x, y = story_place(st, (hx, hy), k)
        pose = pose_at([(0, 'level'), (8, 'up'), (14, 'level'), (22, 'up'), (28, 'level'), (34, 'down'), (40, 'level')], k)
        f.update(gull(BIG[pose], x, y, bread=29 <= k < 34))
        birds.append({p: c for p, c in f.items() if 0 <= p[0] < 64 and 0 <= p[1] < 64})
    # one layer: the foam lies on the hull and the gull comes up to the hand, so they touch
    v.anim('ferry', [{**a, **b, **c} for a, b, c in zip(ship, foam, birds)], lit=False)


STORY_FACE = (9, 31)
STORY_ART = (9, 18)
GULLS_FACE = [
    {'size': SMALL, 'path': [(0, 9, 43), (16, 9, 43), (28, 8, 42), (40, 9, 43)],
     'poses': [(0, 'level'), (18, 'up'), (24, 'level')]},
    {'size': SMALL, 'path': [(0, 6, 52), (9, 6, 52), (21, 7, 51), (35, 6, 52)],
     'poses': [(0, 'level'), (30, 'down'), (36, 'level')]},
]
GULLS_ART = [
    {'size': BIG, 'path': [(0, 40, 11), (12, 40, 11), (26, 41, 10), (40, 40, 11)],
     'poses': [(0, 'level'), (14, 'up'), (19, 'level'), (34, 'down'), (40, 'level')]},
    {'size': SMALL, 'path': [(0, 58, 6), (20, 58, 6), (32, 57, 7), (44, 58, 6)],
     'poses': [(0, 'up'), (8, 'level'), (30, 'up')]},
    {'size': SMALL, 'path': [(0, 20, 5), (6, 20, 5), (18, 21, 6), (30, 20, 5)],
     'poses': [(0, 'level'), (24, 'down'), (30, 'level')]},
]


if __name__ == '__main__':
    _, problems, code = ck.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    ck.finish(problems, code)
