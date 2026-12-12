"""spring-shower: Spring Shower, the ninth design of Spring Arrives (2027-03-24).

The picture. A small-town shopping street in a sudden spring shower, seen from across the
road and a little above. A terrace of shops runs across the panel: slate and terracotta
roofs with chimneys, pastel fronts (cream, sage, rose, powder blue, butter), sash windows
upstairs with window boxes of red, pink and yellow tulips, striped awnings with scalloped
edges over warm-lit shop windows and doors (a grocer, a florist, a cafe, a bakery, a
bookshop, their goods small shapes on the sills). At the right a tall narrow house rises in a
stepped gable; at the left a cherry tree in full blossom stands on the pavement. The
pavement and the cobbled road shine wet: the shop windows' warm light and the awnings'
colours lie in broken streaks on them, and puddles hold the pale sky. Small figures cross
under umbrellas of every colour, seen from a little above and to the side: a red one and
a clear bubble umbrella on the pavement, a yellow one, a navy polka-dot one and a teal one
on the road, each with its colour faint in the wet ground under it. Fine rain slants over everything. No signs, no letters.

The loop, 20 frames at 200 ms (4 s), calm and seamless. The rain falls as short pale
streaks sliding down their own slants, two rows a frame, so only each streak's head and tail
pixels change; each pixel it crosses brightens once and clears once, and the next streak on
that slant comes 10 or 20 frames later. Slants are at least three columns apart, so no two
share a pixel. Rain stops at the umbrellas (they shelter what is under them) and at the
puddles, where drops ring out instead: small rings that widen once and fade. Toward the end
of the loop the rain thins, and a soft pastel rainbow fades in over the rooftops over five
frames, holds, and fades out over four as the shower returns at the seam. The figures
glide on sub-pixel paths, two pixels forward and back with their strides held 5 frames:
a 4 s loop cannot carry a walker across the street and back to its start, so they shuffle
under their umbrellas instead.

The face. The clock and date sit on a soft rain-grey blue sky that never changes (rows
0-27). The rainbow's arc lies between rows 28 and 38, over the rooftops, its feet behind
them; the rain falls only from row 28 down, fading in over its first rows. The tree climbs
the left side column and the tall house the right one.

The art version paints the whole sky: heavy rain cloud over the top breaking to clear blue
at the right, and the rainbow arcing high across the panel, its feet behind the tree and the
gable. Rain falls over all of it.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spring_kit as sk  # noqa: E402
from spring_kit import N, mix, noise, hexof, rgb, near_calm, make_ramp  # noqa: E402

SLUG = 'spring-shower'
FRAMES = 20
SPEED = 200
META = {"title": "Spring Shower", "category": "nature",
        "description": "Umbrellas of every colour cross a wet cobbled shopping street in a spring shower, "
                       "under striped awnings and tulip window boxes, until a rainbow comes out over the "
                       "rooftops. #spring #rain #pixelart"}

# ---- this picture's own colours

# Sky: a soft rain-grey blue behind the clock, paling and clearing toward the rooftops.
SKY_FACE = [(0, '#9DB0C4'), (14, '#A8B9CA'), (27, '#B6C5D1'), (36, '#CCD7DD'), (63, '#E0E6E4')]
# The art version: heavy cloud at the top breaking to clear blue; clouds are painted over it.
SKY_ART = [(0, '#8C9CB0'), (10, '#9EAFC2'), (22, '#B2C6D6'), (34, '#CCDCE4'), (63, '#E0E8E6')]
CLEAR = '#A6CCEA'                  # blue sky showing through the breaking cloud (art)
CLOUD = ['#66718A', '#7C889C', '#96A1B2', '#B2BBC7', '#D0D6DD']   # rain cloud, shade .. lit

RAINBOW = ['#E9817E', '#F2AE6C', '#F1DA78', '#9ACB84', '#7EAAD8', '#A592CC']   # outside .. inside

RAIN = '#E8F0F8'                   # the rain's streaks: pale, over the street's darker tones
RAIN_DARK = '#71849C'              # and a blue-grey over pale ground (sky, light fronts), where
RAIN_ALPHA = 0.5                   # pale streaks would not show

GLASS = '#3C4A5C'                  # upstairs windows
GLASS_LT = '#8FA6BE'               # the sky caught in them
FRAME_W = '#EEE8DC'                # painted window frames
SHOP = ['#5A3E2C', '#8E6640', '#C69A5C', '#E8C47E', '#F8E2A8']   # a shop window's warm light
DOOR = ['#2A1E1A', '#4A3226', '#6A4A34']

SLATE = ['#323844', '#444C5A', '#58626F', '#707A86', '#8E96A0']
TILE = ['#4E2A22', '#74402E', '#985A40', '#B67858', '#D09A78']
PAVE = ['#4A505A', '#5E6570', '#727A84', '#8A919A', '#A8AEB4']
COBBLE = ['#30343E', '#424854', '#575E6A', '#6E7682', '#8A929C']
WATER = '#C8D4DC'                  # a puddle: the pale sky in it

FACADES = {
    'cream':  make_ramp(['#6E6452', '#A89A7C', '#D2C4A2', '#E8DCC0', '#F6EEDC']),
    'sage':   make_ramp(['#4A5A48', '#728A6E', '#98B092', '#B8CCB0', '#DCE8D4']),
    'rose':   make_ramp(['#6A4844', '#A27470', '#CC9C94', '#E2BCB2', '#F4DCD4']),
    'powder': make_ramp(['#3A4862', '#5A7092', '#8099BA', '#A6BED6', '#D4E2EE']),
    'butter': make_ramp(['#6E6236', '#A8965A', '#D8C27C', '#EAD89C', '#F8F0CC']),
}
AWNINGS = {                        # (stripe, between): two colours of canvas
    'red':   ('#C8403C', '#F2E8DC'),
    'green': ('#3E7E52', '#EEE6D0'),
    'blue':  ('#3E5E96', '#F0ECE4'),
    'plum':  ('#844068', '#F2E4E4'),
    'ochre': ('#D09A2E', '#F6EEDA'),
}

UMBRELLAS = {
    'red':    make_ramp(['#4E1018', '#8E2028', '#CC3A36', '#EC6C5C', '#FFB4A4']),
    'yellow': make_ramp(['#5A4410', '#A07A14', '#E2B424', '#FADC4E', '#FFF4B0']),
    'teal':   make_ramp(['#0C3438', '#186266', '#2A9896', '#62C8C0', '#C4F0E8']),
    'navy':   make_ramp(['#10162E', '#1E2A54', '#304484', '#566CAC', '#9CAEDC']),
}
DOT = '#F6F2EA'
COATS = {
    'navy':    ('#2A3660', '#46568A'),
    'mustard': ('#B08424', '#D8AA42'),
    'plum':    ('#74325C', '#9E4E80'),
    'trench':  ('#B08C5E', '#D2B080'),
    'green':   ('#2E6A4A', '#4C9070'),
}
SKIN = '#E4B08C'
SKIN_DK = '#B88262'
HAIR = '#3A2820'
LEG = '#2C2A32'
BOOT = {'dark': '#1E1C22', 'yellow': '#E8BC2C', 'red': '#B83430'}


def ramp_at(r, step):
    """Colour of a local ramp at a (rounded, clamped) step."""
    return r[max(0, min(len(r) - 1, int(math.floor(step + 0.5))))]


def five(r, t):
    """Colour of a five-key ramp at t in 0..4, mixed between keys."""
    t = max(0.0, min(len(r) - 1.0, t))
    i = min(len(r) - 2, int(t))
    return mix(r[i], r[i + 1], t - i)


def luma(c):
    r, g, b = rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


# ---- layout

PAVE_TOP = 54          # the pavement, rows 54-57
KERB = 58              # the kerb's lit edge
ROAD_TOP = 59          # cobbles from here down

# Buildings: x0, x1, roof top row, facade, roof material, awning, chimney column or None.
BUILDINGS = [
    dict(x0=-1, x1=12, top=35, facade='cream', roof='slate', awn='red', chimney=7, wins=(1, 7),
         shop='grocer', door_left=False),
    dict(x0=13, x1=28, top=33, facade='rose', roof='slate', awn='green', chimney=24, wins=(15, 22),
         shop='florist', door_left=True),
    dict(x0=29, x1=42, top=35, facade='sage', roof='tile', awn='plum', chimney=None, dormer=36, wins=(31, 37),
         shop='cafe', door_left=False),
    dict(x0=43, x1=53, top=32, facade='butter', roof='slate', awn='ochre', chimney=45, wins=(46,),
         shop='bakery', door_left=True),
]
TALL = dict(x0=54, x1=64, facade='powder', awn='blue')     # the tall gabled house at the right

# Figures: (kind, umbrella, coat, boots, lane, x at rest, direction, glide offset, stride phase).
FIGURES = [
    ('small', 'red', 'navy', 'dark', 'back', 15.0, 1, 0.00, 0),
    ('bubble', 'bubble', 'plum', 'red', 'back', 39.0, -1, 0.45, 1),
    ('large', 'yellow', 'green', 'dark', 'front', 3.0, 1, 0.20, 1),
    ('large', 'polka', 'mustard', 'dark', 'front', 25.0, -1, 0.65, 0),
    ('large', 'teal', 'trench', 'dark', 'front', 44.0, 1, 0.85, 1),
]
LANE_FEET = {'back': 56, 'front': 62}
GLIDE = 2.0            # pixels forward and back a loop
STRIDE = 5             # frames each stride is held

# ---- the sky and rainbow


def sky_stops(art):
    return SKY_ART if art else SKY_FACE


def clouds(f, art):
    """The art version's rain cloud: one heavy bank over the top whose underside hangs in
    rounded heaps, dark beneath and lit grey where the heaps bulge, thinning at the upper
    right to clear blue where the shower is passing; a few low scuds under it."""
    if not art:
        return
    for y in range(0, 32):
        for x in range(N):
            d = math.hypot((x - 55) / 13.0, (y - 7) / 7.5)
            if d < 1.0:
                f[(x, y)] = mix(f[(x, y)], CLEAR, 0.85 * (1 - d) ** 0.5)

    def underside(x):
        clear = sk.smoothstep((x - 38) / 12.0)
        heaps = 2.2 * abs(math.sin((x + 3) / 5.2)) + 1.2 * abs(math.sin((x + 1) / 2.9))
        return 13.5 + heaps - 9.5 * clear + 2.0 * clear * math.sin(x / 2.0)

    for x in range(N):
        bot = underside(x)
        for y in range(0, int(math.ceil(bot)) + 1):
            depth = bot - y                       # rows above the underside
            if depth < 0:
                continue
            # dark at the underside, lit where each heap bulges, paler toward the top
            bulge = abs(math.sin((x + 3) / 5.2))
            t = 0.6 + 0.9 * min(depth, 3.0) / 3.0 + 1.6 * bulge * min(1.0, depth / 4.0)
            t += 0.9 * max(0.0, (6 - y) / 6.0) + 0.35 * (noise(x // 2, y // 2, 5) - 0.5)
            c = five(CLOUD, t)
            if depth < 1.0:
                c = mix(f[(x, y)], c, 0.5 + 0.5 * depth)   # its soft lower edge
            f[(x, y)] = c
    # scuds: thin low wisps under the bank
    for (cx, cy, ln) in ((8, 20, 9), (27, 19, 7), (44, 22, 6)):
        for x in range(cx - ln // 2, cx + ln // 2 + 1):
            if 0 <= x < N:
                e = 1 - abs(x - cx) / (ln / 2 + 1)
                f[(x, cy)] = mix(f[(x, cy)], CLOUD[2], 0.55 * e)
                if abs(x - cx) < ln / 3:
                    f[(x, cy - 1)] = mix(f[(x, cy - 1)], CLOUD[3], 0.35 * e)


def rainbow_bands(art):
    """The rainbow's arc: (centre x, centre y, outer radius, band width, row it fades into)."""
    if art:
        return (34.0, 58.0, 44.0, 7.0, 40)
    return (32.0, 53.0, 25.0, 5.2, 38)


def rainbow_colour(x, y, art):
    """The rainbow's colour and weight at a pixel (or None): its hue from red outside to violet
    inside, mixed across the band, softened at its edges and toward its feet."""
    cx, cy, r, w, foot = rainbow_bands(art)
    d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
    t = (r - d) / w                       # 0 at its outer edge .. 1 at its inner
    if t < -0.15 or t > 1.15:
        return None
    edge = min(1.0, (t + 0.15) / 0.35, (1.15 - t) / 0.35)
    tt = max(0.0, min(0.999, t)) * (len(RAINBOW) - 1)
    i = int(tt)
    c = mix(RAINBOW[i], RAINBOW[min(len(RAINBOW) - 1, i + 1)], tt - i)
    # it fades toward its feet and is faintest where it meets the haze at the rooftops
    fade = sk.smoothstep((foot - y) / (10.0 if art else 6.0))
    return c, edge * (0.35 + 0.65 * fade)


def rainbow_alpha(k):
    """How strongly the rainbow shows at frame k: none for the first eight frames, fading in
    over five, holding three, fading out over four into the seam."""
    if 8 <= k <= 13:
        return sk.smoothstep((k - 8) / 5.0)
    if 13 < k <= 16:
        return 1.0
    if k > 16:
        return sk.smoothstep((20 - k) / 4.0)
    return 0.0


def rain_density(t):
    """The share of the rain's streaks that fall at time t (frames): the shower thins two
    frames before the rainbow shows, to a quarter, and returns as it fades."""
    a = rainbow_alpha(int(round(t + 2)) % FRAMES)
    return 1.0 - 0.78 * a


# ---- the tree (after Blossom River's cherry trees)

def stroke(f, pts, r0, r1, seed, mask=None):
    """A trunk or branch along a polyline, r0 thick at its start and r1 at its end: plum-brown
    bark, lit on its upper-left edge, darker underneath, darkened by the rain."""
    seg = []
    for (a, b) in zip(pts, pts[1:]):
        L = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) * 3))
        for i in range(L):
            seg.append((a[0] + (b[0] - a[0]) * i / L, a[1] + (b[1] - a[1]) * i / L))
    seg.append(pts[-1])
    area = {}
    for i, (cx, cy) in enumerate(seg):
        r = r0 + (r1 - r0) * i / max(1, len(seg) - 1)
        for y in range(int(cy - r - 1), int(cy + r + 2)):
            for x in range(int(cx - r - 1), int(cx + r + 2)):
                dx, dy = x + 0.5 - cx, y + 0.5 - cy
                if math.hypot(dx, dy) <= r + 0.15:
                    s = (-dx - dy) / max(0.8, r)
                    area[(x, y)] = max(area.get((x, y), -9), s)
    for (x, y), s in area.items():
        if mask and not mask(x, y):
            continue
        f[(x, y)] = hexof('sp_bark', 2.2 + 2.0 * s + (0.6 if noise(x, y // 2, seed) > 0.8 else 0))


def blossom(f, cx, cy, rx, ry, seed, mask=None, lift=0.0):
    """A cloud of blossom: a mauve hollow of shade with small round puffs packed over it,
    each lit from the upper left, deeper on its lower right."""
    rnd = random.Random(seed)
    for y in range(int(cy - ry - 1), int(cy + ry + 3)):
        for x in range(int(cx - rx - 1), int(cx + rx + 2)):
            u, v = (x + 0.5 - cx - 0.4) / (rx - 0.4), (y + 0.5 - cy - 0.6) / (ry - 0.3)
            if u * u + v * v < 0.92 and (not mask or mask(x, y)):
                f[(x, y)] = hexof('sp_blossom', 3.4 + 0.8 * (noise(x, y, seed + 5) - 0.5))
    puffs = []
    for _ in range(int(rx * ry * 0.6) + 3):
        a, r = rnd.random() * 2 * math.pi, math.sqrt(rnd.random())
        puffs.append((cy + math.sin(a) * r * (ry - 1.0), cx + math.cos(a) * r * (rx - 1.2), 1.5 + rnd.random() * 1.1))
    puffs.sort()
    for (py, px, pr) in puffs:
        whole = -(0.5 * (px - cx) / rx + 0.9 * (py - cy) / ry)
        for y in range(int(py - pr - 1), int(py + pr + 2)):
            for x in range(int(px - pr - 1), int(px + pr + 2)):
                dx, dy = x + 0.5 - px, y + 0.5 - py
                d2 = dx * dx + dy * dy
                if d2 > pr * pr or (mask and not mask(x, y)):
                    continue
                step = 6.4 + 0.9 * (-(dx + dy) / pr) + 1.3 * whole + lift
                if d2 > (pr - 0.8) ** 2 and dx + dy > 0.3:
                    step -= 1.1
                if noise(x, y, seed) > 0.88:
                    step += 1.0
                f[(x, y)] = hexof('sp_blossom', step)


def tree(f, art):
    mask = None if art else (lambda x, y: y >= 26 or x <= 10)
    stroke(f, [(4.5, 57), (4.8, 50), (4.0, 42), (5.0, 34), (4.0, 26), (3.0, 18)], 1.6, 0.8, 11, mask)
    stroke(f, [(4.6, 40), (8, 36), (12, 33)], 0.8, 0.4, 12, mask)
    stroke(f, [(4.2, 30), (1, 26)], 0.7, 0.4, 13, mask)
    blobs = [(5, 22, 6.0, 5.0, 21), (2, 30, 5.0, 4.5, 22), (9, 31, 5.0, 4.0, 23), (12, 36, 4.0, 3.0, 24),
             (4, 37, 4.5, 3.5, 25)]
    if art:
        blobs += [(7, 14, 6.5, 5.0, 26), (1, 10, 4.0, 4.0, 27), (13, 21, 4.5, 3.5, 28)]
    else:
        blobs += [(4, 15, 5.5, 4.0, 26)]
    for (cx, cy, rx, ry, s) in blobs:
        blossom(f, cx, cy, rx, ry, s, mask)
    # fallen petals on the wet pavement under it
    rnd = random.Random(31)
    for _ in range(14):
        x, y = int(abs(rnd.gauss(0, 6))), rnd.randint(PAVE_TOP, N - 1)
        if 0 <= x < N and (x, y) in f:
            f[(x, y)] = hexof('sp_blossom', 8.4 if rnd.random() < 0.6 else 7.0)


# ---- the buildings

def roof(f, b):
    """A pitched roof seen from the front: three rows of slate or tile, its ridge lit, its
    courses staggered, its eaves a dark line under it; a chimney with pots; a dormer."""
    mat = SLATE if b['roof'] == 'slate' else TILE
    top, x0, x1 = b['top'], b['x0'], b['x1']
    for y in range(top, top + 3):
        for x in range(x0, x1 + 1):
            j = y - top
            t = 3.3 if j == 0 else 2.3 - 0.4 * j
            if j > 0 and (x + j * 2) % 4 == 0:
                t -= 0.6                       # a joint between slates
            f[(x, y)] = five(mat, t)
    for x in range(x0, x1 + 1):
        f[(x, top + 3)] = five(mat, 0.2)      # the eaves' shadow
    if b.get('chimney') is not None:
        cx = b['chimney']
        for y in range(top - 3, top):
            f[(cx, y)] = five(TILE, 2.8)
            f[(cx + 1, y)] = five(TILE, 1.8)
        for x in range(cx - 1, cx + 3):
            f[(x, top - 4)] = five(TILE, 3.4 if x < cx + 1 else 2.4)     # its cap
        f[(cx, top - 5)] = five(TILE, 1.6)                                 # a pot
    if b.get('dormer') is not None:
        dx = b['dormer']
        f[(dx, top - 3)] = five(mat, 3.4)
        for x in range(dx - 1, dx + 2):
            f[(x, top - 2)] = five(mat, 3.4 if x <= dx else 2.6)
        for x in range(dx - 2, dx + 3):
            f[(x, top - 1)] = five(mat, 3.0 if x <= dx else 2.2)
        for y in range(top, top + 2):
            f[(dx - 1, y)] = FRAME_W
            f[(dx + 1, y)] = FRAME_W
            f[(dx, y)] = GLASS_LT if y == top else GLASS


def window(f, x, y, fac, tulips=0):
    """An upstairs window at (x, y): two panes of glass, 2 wide and 3 tall, in a pale painted
    surround, the sky caught in its top-left pane; under it a wooden window box of tulips,
    red, pink and yellow among their leaves."""
    surround = ramp_at(fac, 9)
    for i in range(4):
        f[(x + i, y - 1)] = surround
    for j in range(3):
        f[(x, y + j)] = surround
        f[(x + 3, y + j)] = surround
        for i in (1, 2):
            f[(x + i, y + j)] = GLASS_LT if (i, j) == (1, 0) else (mix(GLASS, GLASS_LT, 0.25) if j == 0 else GLASS)
    heads = [hexof('sp_rose', 6.2), hexof('sp_daffodil', 7.6), hexof('sp_rose', 8.2), hexof('sp_rose', 5.0)]
    leaf, leaf_dk = hexof('sp_leaf', 5.6), hexof('sp_leaf', 3.8)
    row = [leaf_dk, heads[tulips % 4], leaf, heads[(tulips + 1) % 4], leaf, heads[(tulips + 2) % 4]]
    for i in range(-1, 5):
        f[(x + i, y + 3)] = row[i + 1]
    f[(x, y + 2)] = heads[(tulips + 3) % 4] if tulips % 2 else f[(x, y + 2)]
    for i in range(-1, 5):
        f[(x + i, y + 4)] = hexof('sp_wood', 6.2 if i < 2 else 5.0)
        f[(x + i, y + 5)] = ramp_at(fac, 3)


def awning(f, x0, x1, y, kind):
    """A striped awning over a shopfront: rows y..y+2, two-pixel stripes, its top row lit, its
    edge scalloped over the shadow it throws."""
    a, b = AWNINGS[kind]
    for x in range(x0, x1 + 1):
        c = a if ((x - x0) // 2) % 2 == 0 else b
        f[(x, y)] = mix(c, '#FFFFFF', 0.2)
        f[(x, y + 1)] = c
        f[(x, y + 2)] = mix(c, '#283040', 0.25) if (x - x0) % 2 == 0 else mix(f.get((x, y + 2), c), '#202028', 0.45)


GOODS = {
    # what each shop shows on its sill (row 52) and above it (row 51), a pattern repeated along
    # the window: '.' is the lit glass. Small shapes, never letters.
    'grocer': ('........', 'rro.ggy.', {'r': '#C8403A', 'o': '#E8902E', 'g': '#6EA04A', 'y': '#E8C83A'}),
    'florist': ('p.y.w.', 'g.g.g.', {'p': hexof('sp_rose', 7.0), 'y': hexof('sp_daffodil', 8.0),
                                      'w': '#F6F0F2', 'g': hexof('sp_leaf', 4.6)}),
    'cafe': ('......', 'w..c..', {'w': '#F6F0E6', 'c': '#C88A5A'}),
    'bakery': ('.....', 'll.LL', {'l': '#C8883E', 'L': '#E4B064'}),
    'books': ('brgy.p', 'brgy.p', {'b': '#3E5E96', 'r': '#C8403C', 'g': '#3E7E52', 'y': '#D09A2E',
                                   'p': '#844068'}),
}


def shopfront(f, x0, x1, fac, kind, door_left):
    """Under the awning: a shop window of warm light with its goods on the sill (fruit,
    flowers, cups, loaves, books: little shapes, never letters), a door with a lit fanlight,
    and the dark stallriser; the awning's shadow along the top."""
    door = x0 + 1 if door_left else x1 - 3
    goods = GOODS[kind]
    for y in range(50, 54):
        for x in range(x0, x1 + 1):
            if x == x0 or x == x1:
                f[(x, y)] = ramp_at(fac, 4)                 # pilasters
            elif door <= x <= door + 1:
                if y == 50:
                    f[(x, y)] = SHOP[3]                     # the fanlight
                else:
                    f[(x, y)] = DOOR[1] if x == door else DOOR[0]
                    if x == door + (0 if door_left else 1) and y == 52:
                        f[(x, y)] = SHOP[4]                 # its handle
            elif y == 53:
                f[(x, y)] = ramp_at(fac, 2)                 # the stallriser
            else:
                c = five(SHOP, 3.4 - 0.5 * (y - 50))
                if y == 50:
                    c = mix(c, '#3A3028', 0.3)              # the awning's shadow
                f[(x, y)] = c
    r51, r52, legend = goods
    xs = [x for x in range(x0 + 1, x1) if not door - 1 <= x <= door + 2]
    for i, x in enumerate(xs):
        for (y, pat) in ((51, r51), (52, r52)):
            ch = pat[i % len(pat)]
            if ch in legend:
                f[(x, y)] = legend[ch]


def facade(f, b):
    fac = FACADES[b['facade']]
    top = b['top'] + 4
    for y in range(top, 54):
        for x in range(b['x0'], b['x1'] + 1):
            f[(x, y)] = ramp_at(fac, 6.3 - 0.05 * (y - top))
    for x in range(b['x0'], b['x1'] + 1):
        f[(x, top)] = ramp_at(fac, 8.4)                     # a cornice under the eaves
    for y in range(top, 54):
        f[(b['x1'], y)] = ramp_at(fac, 4.2)                 # the party wall's shade
    for i, wx in enumerate(b['wins']):
        window(f, wx, 41, fac, tulips=i + b['x0'])
    awning(f, b['x0'], b['x1'], 47, b['awn'])
    shopfront(f, b['x0'], b['x1'], fac, b['shop'], b['door_left'])


def tall_house(f, art):
    """The tall narrow house at the right, in the side column: a stepped gable from row 10
    with a round attic window, three storeys of windows with tulip boxes, a bookshop under a
    blue awning."""
    fac = FACADES[TALL['facade']]
    coping = ramp_at(fac, 9.4)
    # the gable's outline, stepping out a pixel every two rows
    edge = {10: 58, 11: 58, 12: 57, 13: 57, 14: 56, 15: 56, 16: 55, 17: 55}
    for y in range(10, 54):
        lo = edge.get(y, 54)
        for x in range(lo, N):
            f[(x, y)] = ramp_at(fac, 6.2 + (0.6 if x > 60 else 0))
        f[(lo, y)] = coping if y < 18 else ramp_at(fac, 4.0)
        if y in edge and (y % 2 == 0):
            for x in range(lo, min(N, lo + 2)):
                f[(x, y)] = coping
    for x in range(58, N):
        f[(x, 10)] = coping
    f[(60, 9)] = coping
    f[(61, 9)] = coping
    # a soft shade line outside the gable's steps, so it stands clear of a pale sky
    shade = ramp_at(fac, 3.0)
    for y in range(9, 18):
        lo = edge.get(y, 60 if y == 9 else 54)
        if (lo - 1, y) not in edge_cells(edge):
            f[(lo - 1, y)] = mix(f.get((lo - 1, y), shade), shade, 0.55)
    for x in (59, 62):
        f[(x, 9)] = mix(f.get((x, 9), shade), shade, 0.55)
    f[(60, 8)] = mix(f.get((60, 8), shade), shade, 0.4)
    f[(61, 8)] = mix(f.get((61, 8), shade), shade, 0.4)
    # the round attic window
    for (x, y) in ((59, 13), (60, 13), (59, 14), (60, 14)):
        f[(x, y)] = GLASS
    f[(59, 13)] = GLASS_LT
    for (x, y) in ((58, 13), (58, 14), (61, 13), (61, 14), (59, 12), (60, 12), (59, 15), (60, 15)):
        f[(x, y)] = coping
    for wy in (21, 31, 41):
        window(f, 56, wy, fac, tulips=wy)
        window(f, 61, wy, fac, tulips=wy + 1)
    awning(f, 54, 63, 47, TALL['awn'])
    shopfront(f, 54, 64, fac, 'books', False)


def edge_cells(edge):
    return {(x, y) for y, lo in edge.items() for x in range(lo, N)}


def buildings(f, art):
    for b in BUILDINGS:
        roof(f, b)
        facade(f, b)
    tall_house(f, art)


# ---- the wet ground

PUDDLES = [(20.0, 61.6, 4.6, 1.3), (37.5, 62.2, 3.4, 1.0), (59.0, 61.8, 3.6, 1.1), (30.0, 55.6, 2.8, 0.8)]


def in_puddle(x, y):
    for (cx, cy, rx, ry) in PUDDLES:
        if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 < 1.0:
            return True
    return False


def ground(f, lit_cols):
    """The pavement's wet flagstones, the kerb, the gutter and the cobbled road. The shop
    windows' warm light lies in soft vertical smears below them, strongest at the shopfronts
    and fading toward us; puddles hold the pale sky, with a darker lip on their far edge."""
    for y in range(PAVE_TOP, KERB):
        j = y - PAVE_TOP
        for x in range(N):
            t = 2.9 - 0.2 * j
            if (x + (j // 2) * 3) % 6 == 0 or j == 2:
                t -= 0.45                                # joints between the flags
            f[(x, y)] = five(PAVE, t)
    for x in range(N):
        f[(x, KERB)] = five(PAVE, 3.9 if x % 6 else 3.3)
        f[(x, ROAD_TOP)] = five(COBBLE, 0.7 if x % 5 else 1.4)     # the gutter, running with water
    for y in range(ROAD_TOP + 1, N):
        j = y - ROAD_TOP - 1
        for x in range(N):
            off = (j // 2 % 2) * 2
            cell = (x + off) % 4
            t = 2.3 if j % 2 == 0 else 1.8
            if cell == 3:
                t = 1.0                                  # the joint between setts
            f[(x, y)] = five(COBBLE, t + 0.1 * j)
    # the shop windows' light in the wet: smears below each lit column
    for x in lit_cols:
        for y in range(PAVE_TOP, N):
            if y == KERB:
                continue
            d = y - PAVE_TOP
            a = 0.36 * (1 - d / 11.0) * (1.0 if d % 2 == 0 else 0.7)
            if a > 0:
                f[(x, y)] = mix(f[(x, y)], SHOP[3], a)
    for x in range(N):
        for y in range(PAVE_TOP, N):
            if in_puddle(x, y):
                lip = not in_puddle(x, y - 1)
                f[(x, y)] = mix(WATER, PAVE[1], 0.35) if lip else (mix(WATER, '#FFFFFF', 0.3) if (x * 3 + y) % 7 == 0 else WATER)


# ---- the figures

# Canopies, seen from a little above and to the side: '#' canopy; the last row its rim's tips.
CANOPY = {
    'small': [".####..", "######.", "#######", "#.#.#.#"],
    'large': ["..####...", ".#######.", "#########", "#########", "#.#.#.#.#"],
    'bubble': ["..#####..", ".#######.", "#########", "#########", "#########", "#.......#", ".#.....#."],
}
# Bodies under the canopy, walking right: 's' skin, 'h' hair, 'k' the umbrella's shaft and
# the hand on it, 'o' coat, 'O' its lit side, 'l' leg, 'b' boot. Two strides each, the
# legs and boots, which are drawn on whole pixels and change only when the stride does.
BODY = {
    'small': (["..sk...", "..oOk..", "..ooO..", "..ooo.."], ["..l.l..", ".b...b."], ["...ll..", "...bb.."]),
    'large': (["...hsk...", "...oOk...", "..ooOo...", "...ooo...", "...ooo..."],
              ["...l.l...", "..b...b.."], ["....ll...", "....bb..."]),
    'bubble': (["...hhs...", "...hss...", "...oOo...", "..ooOoo..", "...ooo..."],
               ["...l.l...", "..b...b.."], ["....ll...", "....bb..."]),
}


def figure_sprite(kind, umb, coat, boots, direction, stride):
    """A figure, facing right (mirrored for -1): (upper, legs, W, H), where upper is the
    canopy and body {(i, j): ('c', colour) | ('g', alpha, tint)} and legs the two stride
    rows, its feet on row H-1. The canopy is lit from the upper left, its panels split by
    ribs, with white polka dots on the navy one; the bubble umbrella is clear: a faint white
    over whatever is behind it, a bright rim and highlight, the figure seen through it."""
    can = CANOPY[kind]
    body, sa, sb = BODY[kind]
    W, H = len(can[0]), len(can)
    top_body = H - 2 if kind == 'bubble' else H
    upper, legs = {}, {}
    for j, row in enumerate(can):
        for i, ch in enumerate(row):
            if ch != '#':
                continue
            if umb == 'bubble':
                inside = (0 < i < W - 1 and row[i - 1] == '#' and row[i + 1] == '#'
                          and j > 0 and can[j - 1][i] == '#' and j < H - 2)
                hi = (i, j) in ((2, 1), (3, 1), (1, 2), (1, 3))
                if j >= H - 2 and not inside:
                    upper[(i, j)] = ('c', '#8EB8D8')      # its blue trim
                else:
                    upper[(i, j)] = ('g', 0.9 if hi else (0.3 if inside else 0.72), '#F6FBFF')
                continue
            ramp = UMBRELLAS['navy' if umb == 'polka' else umb]
            cx = (W - 1) / 2.0
            t = 6.6 - 3.0 * (i - cx) / W - 1.4 * j / H
            if j == H - 1:
                t -= 1.8                                  # the rim's tips, in shade
            elif (i - int(cx)) % 3 == 0 and j > 0:
                t -= 0.8                                  # a rib
            c = ramp_at(ramp, t)
            if umb == 'polka' and 0 < j < H - 1 and (i + 2 * j) % 3 == 1:
                c = DOT
            upper[(i, j)] = ('c', c)
    co, co_lt = COATS[coat]
    legend = {'s': SKIN, 'h': HAIR, 'k': '#2A2228', 'o': co, 'O': co_lt, 'l': LEG, 'b': BOOT[boots]}
    for j, row in enumerate(body):
        for i, ch in enumerate(row):
            if ch in legend:
                q = (i, j + top_body)
                if q in upper and upper[q][0] == 'g':
                    upper[q] = ('c', mix(legend[ch], '#F6FBFF', 0.2))     # seen through the dome
                elif q not in upper:
                    upper[q] = ('c', legend[ch])
    for j, row in enumerate(sa if stride == 0 else sb):
        for i, ch in enumerate(row):
            if ch in legend:
                legs[(i, j + top_body + len(body))] = ('c', legend[ch])
    Hh = top_body + len(body) + 2
    if direction < 0:
        upper = {(W - 1 - i, j): v for (i, j), v in upper.items()}
        legs = {(W - 1 - i, j): v for (i, j), v in legs.items()}
    return upper, legs, W, Hh


def sprite_colour(v, under):
    if v[0] == 'c':
        return v[1]
    return mix(under, v[2], v[1])


def lay_subpixel(f, before, sprite, xf, y0):
    """Lay a sprite at sub-pixel x: the sprite at floor(x) and at floor(x)+1, mixed by the
    fraction, so each edge pixel brightens or dims a little a frame rather than jumping."""
    x0 = math.floor(xf)
    fr = xf - x0
    cells = {(x0 + i, y0 + j) for (i, j) in sprite} | {(x0 + 1 + i, y0 + j) for (i, j) in sprite}
    for (x, y) in cells:
        if (x, y) not in before:
            continue
        under = before[(x, y)]
        a = sprite.get((x - x0, y - y0))
        b = sprite.get((x - x0 - 1, y - y0))
        ca = sprite_colour(a, under) if a else under
        cb = sprite_colour(b, under) if b else under
        f[(x, y)] = mix(ca, cb, fr)


def place_figure(f, fig, k, n):
    """A figure on frame f at frame k: its umbrella and body on their sub-pixel path, its legs
    on whole pixels where the body was when the stride began (they move only when the stride
    changes), and below its feet the umbrella's colour faint in the wet ground."""
    kind, umb, coat, boots, lane, x, d, off, ph = fig
    upper, legs, W, Hh = figure_sprite(kind, umb, coat, boots, d, figure_stride(fig, k))
    feet = LANE_FEET[lane]
    y0 = feet - Hh + 1
    xf = figure_x(fig, k, n)
    before = dict(f)
    lay_subpixel(f, before, upper, xf, y0)
    xl = int(round(figure_x(fig, (k // STRIDE) * STRIDE, n)))
    for (i, j), v in legs.items():
        if (xl + i, y0 + j) in f:
            f[(xl + i, y0 + j)] = v[1]
    if umb == 'bubble':
        return
    # the reflection: the umbrella's colour under the figure, two rows, fainter the second
    H = len(CANOPY[kind])
    refl = {}
    for (i, j), v in upper.items():
        if j == H - 2 and v[0] == 'c':
            for r in (1, 2):
                refl[(i, Hh - 1 + r)] = ('m', v[1], 0.34 if r == 1 else 0.16)
    x0 = math.floor(xf)
    fr = xf - x0
    for (x, y) in {(x0 + i, y0 + j) for (i, j) in refl} | {(x0 + 1 + i, y0 + j) for (i, j) in refl}:
        if (x, y) not in before or (x, y) in legs_at(legs, xl, y0):
            continue
        under = before[(x, y)]
        a = refl.get((x - x0, y - y0))
        b = refl.get((x - x0 - 1, y - y0))
        ca = mix(under, a[1], a[2]) if a else under
        cb = mix(under, b[1], b[2]) if b else under
        f[(x, y)] = mix(ca, cb, fr)


def legs_at(legs, xl, y0):
    return {(xl + i, y0 + j) for (i, j) in legs}


def figure_x(fig, k, n):
    kind, umb, coat, boots, lane, x, d, off, ph = fig
    u = (k / n + off) % 1.0
    return x + d * GLIDE * 0.5 * (1 - math.cos(2 * math.pi * u))


def figure_stride(fig, k):
    return ((k // STRIDE) + fig[8]) % 2


def sheltered(n):
    """Where rain never falls: each figure's swept box over the loop, grown a pixel, from the
    canopy's top to its reflection: the umbrella takes the rain."""
    out = set()
    for fig in FIGURES:
        kind, umb, coat, boots, lane, x, d, off, ph = fig
        upper, legs, W, Hh = figure_sprite(kind, umb, coat, boots, d, 0)
        feet = LANE_FEET[lane]
        xs = [figure_x(fig, k, n) for k in range(n)]
        for xx in range(math.floor(min(xs)) - 1, math.floor(max(xs)) + W + 2):
            for y in range(feet - Hh, min(N, feet + 3)):
                out.add((xx, y))
    return out


# ---- rain and ripples

RAIN_SLOPE = -0.2       # columns a row: it slants down to the left
RAIN_SPEED = 2.0        # rows a frame along its slant
RAIN_WIDTH = 0.85
YREF = 34               # the row by whose time a streak counts as early or late in the loop


def cover(c, o, size):
    return max(0.0, min(c + size / 2, o + 1) - max(c - size / 2, o))


def rain_slants(seed, x_from, x_to, gap=(4, 7), periods=(20, 40), length=(4, 6)):
    out = []
    x = x_from + 0.3
    i = 0
    while x < x_to:
        period = periods[int(noise(i, 1, seed) * len(periods)) % len(periods)]
        ln = length[0] + int(noise(i, 2, seed) * (length[1] - length[0] + 1))
        phase = noise(i, 3, seed) * period
        out.append((round(x, 2), period, ln, round(phase, 2)))
        x += gap[0] + noise(i, 4, seed) * (gap[1] - gap[0])
        i += 1
    return out


def rain_frames(slants, n, keep, weight, seed):
    """Streaks sliding down their slants. A streak instance falls or not by the shower's
    density at the time it passes YREF (rain_density), the same instance in every frame it
    shows, so the rain thins and returns without any streak blinking out midway. Returns n
    frames of {(x, y): weight} and, for the spacing check, each pixel's frames by slant."""
    out = [dict() for _ in range(n)]
    lit = {}
    for li, (xs, period, length, phase) in enumerate(slants):
        assert (RAIN_SPEED * n) % period == 0, (xs, period)
        per_loop = int(RAIN_SPEED * n // period)
        for k in range(n):
            head = phase + RAIN_SPEED * k
            for y in range(N):
                cx = xs + RAIN_SLOPE * (y + 0.5)
                m = math.ceil((y - head) / period)
                hy = head + m * period
                v = max(0.0, min(hy, y + 1) - max(hy - length, y))
                if v <= 0:
                    continue
                # this instance's time at YREF, and whether it falls
                t = (YREF - phase - m * period) / RAIN_SPEED
                if noise(li, m % per_loop, seed) >= rain_density(t % n):
                    continue
                for x in (math.floor(cx - 0.5), math.floor(cx + 0.5)):
                    a = cover(cx, x, RAIN_WIDTH) / RAIN_WIDTH * v
                    if a < 0.12 or not (0 <= x < N) or not keep(x, y):
                        continue
                    a *= weight(x, y)
                    if a < 0.1:
                        continue
                    out[k][(x, y)] = max(out[k].get((x, y), 0.0), a)
                    lit.setdefault((x, y), {}).setdefault(li, set()).add(k)
    return out, lit


def rain_spacing(lit, n, gap=4):
    bad = []
    for p, by in lit.items():
        sets = list(by.values())
        for i in range(len(sets)):
            for j in range(i + 1, len(sets)):
                d = min(min((a - b) % n, (b - a) % n) for a in sets[i] for b in sets[j])
                if d < gap:
                    bad.append((p, d))
    return bad


# Drops landing in puddles: (puddle index, frame, x offset). Two per puddle, 10 frames apart.
DROPS = [(0, 1, -1.5), (0, 11, 1.8), (1, 4, 0.5), (1, 14, -1.0), (2, 7, 0.8), (2, 17, -1.6),
         (3, 9, 0.0), (3, 19, 0.6)]


def ripple_frames(n):
    """Rings from drops landing in the puddles: each widens over four frames, squashed to the
    puddle's perspective, brightening the pixels it crosses once and fading as it goes."""
    out = [dict() for _ in range(n)]
    for (pi, s, ox) in DROPS:
        cx, cy, rx, ry = PUDDLES[pi]
        px = cx + ox
        for a in range(4):
            k = (s + a) % n
            r = 0.6 + 0.85 * a
            w = 0.5 * (1 - a / 4.0)
            for y in range(int(cy - 2), int(cy + 2)):
                for x in range(int(px - 5), int(px + 6)):
                    if not in_puddle(x, y):
                        continue
                    d = math.hypot(x + 0.5 - px, (y + 0.5 - cy) / 0.4)
                    if abs(d - r) < 0.55:
                        out[k][(x, y)] = max(out[k].get((x, y), 0.0), w)
    return out


def blink_problems(frames, dt, delta=12, limit=0.5):
    """Pixels of the composed loop that go on, off and on again (a luma change of `delta` or
    more each time) in under `limit` seconds. {(x, y): seconds}."""
    n = len(frames)
    keys = set().union(*frames)
    out = {}
    for p in keys:
        lum = [luma(f[p]) for f in frames]
        turns = []
        for k in range(n):
            d = lum[(k + 1) % n] - lum[k]
            if abs(d) >= delta and (not turns or turns[-1][1] != (d > 0)):
                turns.append((k, d > 0))
        if len(turns) >= 2 and turns[0][1] == turns[-1][1]:
            turns = turns[1:]
        if len(turns) < 3:
            continue
        ks = [t for t, _ in turns] + [t + n for t, _ in turns]
        best = min((ks[i + 2] - ks[i]) * dt for i in range(len(turns)))
        if best < limit:
            out[p] = best
    return out


# ---- the versions

def compose_still(art):
    """The still picture, painter's order: sky, clouds (art), buildings, ground, tree.
    Returns the frame and the set of pixels that are open sky (where the rainbow may show)."""
    stops = sky_stops(art)
    f = {(x, y): sk.sky_colour(stops, y) for y in range(N) for x in range(N)}
    clouds(f, art)
    sky = dict(f)
    buildings(f, art)
    shade = mix(five(SHOP, 3.4), '#3A3028', 0.3)
    lit_cols = [x for x in range(N) if f.get((x, 50)) == shade]
    ground(f, lit_cols)
    tree(f, art)
    f = {p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N}
    open_sky = {p for p, c in f.items() if sky.get(p) == c}
    return f, open_sky


def paint(v):
    n = v.n
    art = v.art
    stops = sky_stops(art)
    sk.sky(v, stops)
    base, open_sky = compose_still(art)
    if not art:
        open_sky = {p for p in open_sky if p[1] >= 28}
    bow = {p: rainbow_colour(*p, art) for p in open_sky}
    bow = {p: c for p, c in bow.items() if c}
    shelter = sheltered(n)
    puddle = {(x, y) for x in range(N) for y in range(PAVE_TOP, N) if in_puddle(x, y)}

    def keep(x, y):
        if (x, y) in shelter or (x, y) in puddle:
            return False
        if not art and (near_calm(x, y) or y < 28):
            return False
        return True

    def weight(x, y):
        w = 1.0
        if not art:
            w *= min(1.0, (y - 27) / 4.0)
        return w

    slants = rain_slants(47 if art else 43, -2, 78, gap=(3, 6))
    rf, lit = rain_frames(slants, n, keep, weight, seed=5)
    bad = rain_spacing(lit, n)
    if bad:
        raise ValueError(f"{'art' if art else 'face'}: two slants cross a pixel too close together: {bad[:6]}")
    rip = ripple_frames(n)
    frames = []
    for k in range(n):
        f = dict(base)
        a = rainbow_alpha(k)
        if a > 0:
            for p, (c, w) in bow.items():
                f[p] = mix(f[p], c, 0.62 * a * w)
            # the puddles catch a little of it
            for p in puddle:
                f[p] = mix(f[p], RAINBOW[2], 0.12 * a)
        for p, w in rip[k].items():
            f[p] = mix(f[p], '#FFFFFF', w)
        for fig in sorted(FIGURES, key=lambda g: LANE_FEET[g[4]]):
            place_figure(f, fig, k, n)
        for p, w in rf[k].items():
            pale = luma(base[p]) > 165
            f[p] = mix(f[p], RAIN_DARK if pale else RAIN, (0.4 if pale else RAIN_ALPHA) * w)
        frames.append({p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N})
    blinks = blink_problems(frames, SPEED / 1000.0)
    if blinks:
        worst = sorted(blinks.items(), key=lambda t: t[1])[:8]
        print(f"WARNING {'art' if art else 'face'}: {len(blinks)} px blink under 0.5 s: {worst}")
    sk.press(v, frames, 'shower', role='anim')


if __name__ == '__main__':
    sk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED,
             background={"gradient": [SKY_FACE[0][1], SKY_FACE[2][1]]})
    sk.text_contrast({'SKY_FACE': SKY_FACE})
    # the key moments: full shower (0), the rain thinning (9), the rainbow at its height (14),
    # fading as the shower returns (18)
    sk.review(SLUG, face_keys=(0, 9, 14, 18), art_keys=(0, 9, 14, 18))
    sk.crop_view(SLUG, (0, 40, 63, 63), range(0, 10, 2), 'face', scale=6, name='crop-face.png')
    sk.crop_view(SLUG, (0, 26, 63, 41), range(8, 20, 2), 'face', scale=6, name='crop-rainbow.png')
