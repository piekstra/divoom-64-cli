"""night-train-mystery: Night Train, the mystery train of Film I: After Dark.

A sleeper train runs by moonlight along a stone viaduct over a snowy ravine. The train
stays framed, as in a shot from alongside, and the land goes by under it: an engine in
black with moonlight along its top edges, its fire glowing in the cab, its headlamp
ahead of it; a tender; two dark carriages with a gold line and a row of lit compartment
windows, a blind down in one, a head and shoulders at two others. Behind the last
carriage a big moon stands half out of frame. The windows' light falls on the snow along
the viaduct's edge, a patch under each, and the fire's and the headlamp's beside them;
the steam rolling back over the train is silver on top and warm below. Through the
arches, dark against the mist, two banks of snow fall to the middle of the ravine, and
a pine wood passes at the piers' feet.

The mystery: someone steps up to a window in the near carriage, the lamp there stutters
and goes out, and the patch of light on the snow under it with it. When the lamp comes
on again nobody is there.

On the face the steam lies low along the roofs, under the clock. The art version hangs
the moon whole and huge where the clock was, the steam climbing across it, with wisps of
cloud and more stars.

The loop, in twenty frames: the viaduct goes by a pixel a frame (two arches of ten), the
pines, nearer, two pixels (one wood of forty), a puff of steam every fifth frame, the
wheels round twice.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film_kit as fk  # noqa: E402
from film_kit import M, C, N, mix, ramp_colour, stops_colour, near_calm  # noqa: E402
import paint_kit  # noqa: E402

SLUG = 'night-train-mystery'
FRAMES = 20
SPEED = 150
META = {"title": "Night Train", "category": "creative",
        "description": "A sleeper train crosses a snowy viaduct by moonlight, and one compartment window goes dark. "
                       "#mystery #train #pixelart"}

# The same colours winter_kit gives these two (its module cannot be imported beside film_kit:
# both register a 'stone', 'brick', 'plaster', 'brass' and 'glass' of their own).
paint_kit.register_ramps({
    'snow': ['#141A34', '#1C2444', '#252F56', '#303C68', '#3E4C7C', '#505F90', '#6474A4', '#7C8CB8',
             '#98A8CC', '#B6C4DE', '#D2DEEE', '#EAF1FA', '#FAFCFF'],
    'pine': ['#050C0B', '#08130F', '#0C1B14', '#11251A', '#173020', '#1E3C27', '#274A2F', '#325A38',
             '#3F6B42', '#4E7D4C'],
})
MOON = ['#FFFCEC', '#F2EED8', '#DCD8C4', '#C6C2B0']
SKY = [(0, '#04071A'), (12, '#080E28'), (26, '#0F1A3E'), (36, '#1A2858'), (46, '#26366C'), (63, '#2C3C74')]

# ---- layout, in panel pixels

R0 = 35                 # the carriages' roof
RAIL = R0 + 11          # the rail the wheels run on
SNOW = RAIL + 1         # the snow on the viaduct's edge, two rows
CORNICE = SNOW + 2      # its projecting stone course
CROWN = CORNICE + 3     # the top of each arch
PER, PIER = 10, 4       # one pier and one arch, in px; the land runs by a pixel a frame
START = 12              # how far along the land is when the loop starts
MOON_FACE = (8, 33, 10)
MOON_ART = (20, 17, 13)

ENGINE_X, ENGINE_Y = 42, R0 - 4
TENDER_X = 35
CARS = [15, -5]                # each carriage's left end
WIN_COLS = [2, 6, 10, 14]      # each window's left column in a carriage (three wide, four tall)
WIN_Y = R0 + 2
WINDOWS = [['lit', 'mystery', 'lit', 'seated'],
           ['lit', 'blind', 'lit', 'figure']]

# The mystery window, frame by frame: how bright its lamp is, and who is at it. Someone
# steps up to the glass; the lamp stutters and goes out; when it comes on again nobody is there.
LAMP_ON = [{'#': 1.0, '+': 0.55, '.': 0.0}[c] for c in '#########+#.......+#']
AT_GLASS = '..hfffffffff........'     # . nobody, h half in view, f at the glass


def sprite(v, x0, y0, rows, legend):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in legend:
                v.base.put(x0 + i, y0 + j, legend[ch])


# ---- the sky

STARS = [(3, 6, .5), (8, 14, .35), (57, 4, .7), (61, 12, .45), (56, 20, .4), (60, 25, .3), (30, 1, .4), (46, 2, .3),
         (17, 2, .35)]
STARS_ART = [(38, 8, .4), (44, 16, .5), (52, 10, .4), (36, 20, .3), (48, 23, .35), (2, 24, .4), (40, 2, .5)]
SEAS = [(-0.35, -0.2, 0.36, 0.3), (0.2, -0.38, 0.28, 0.2), (0.42, 0.08, 0.24, 0.26), (-0.1, 0.4, 0.26, 0.18)]


def sky(v):
    """A deep blue night with a few still stars."""
    fk.backdrop(v, SKY)
    for (x, y, a) in STARS + (STARS_ART if v.art else []):
        v.back.put(x, y, C(mix(stops_colour(SKY, y), '#DCE4FF', a)))


def moon(v, cx, cy, r, halo=5):
    """A full moon: a pale disc, whole grey seas, brighter at the upper left, a halo round it."""
    for y in range(int(cy - r - halo), int(cy + r + halo) + 1):
        for x in range(int(cx - r - halo), int(cx + r + halo) + 1):
            d = math.hypot(x - cx, y - cy)
            under = v.back.get(x, y)
            if d <= r + 0.3:
                u, w = (x - cx) / r, (y - cy) / r
                sea = max(1 - ((u - a) / p) ** 2 - ((w - b) / q) ** 2 for (a, b, p, q) in SEAS)
                v.back.put(x, y, C(MOON[2] if sea > 0 else MOON[0] if u + w < -0.5 else MOON[1]))
            elif d <= r + halo and under:
                v.back.put(x, y, C(mix(under[1], '#8E9CD8', 0.4 * (1 - (d - r) / halo) ** 1.5)))


CLOUDS = [(1, 27, 9, .6), (4, 20, 10, .35), (42, 61, 12, .6), (47, 58, 13, .4), (2, 17, 27, .5)]


def clouds(v):
    """Wisps of cloud across the moon and the sky: thin streaks that fade to points."""
    for (a, b, y, strength) in CLOUDS:
        for x in range(a, b + 1):
            t = (x - a) / (b - a)
            under = v.back.get(x, y)[1]
            v.back.put(x, y, C(mix(under, '#5A6AA4', strength * math.sin(math.pi * t) ** 0.6)))


# ---- the ravine, seen through the arches

def ravine(v):
    """The ravine beyond the viaduct: moonlit mist, so the arches stand dark against it, and
    two banks of snow falling to its middle, the right one facing the moon."""
    for x in range(N):
        bank = 62.5 - 10 * abs((x - 30) / 32) ** 1.4
        for y in range(CORNICE, N):
            c = mix('#36478A', '#4C5FA0', (y - CROWN) / 12)
            if y >= bank:
                c = ('#8C9ECC' if y - bank < 1 else '#6E82B8') if x > 30 else \
                    ('#7388BC' if y - bank < 1 else '#5A6CA6')
            v.base.put(x, y, C(c))


# ---- the train

CAR = [".HHHHHHHHHHHHHHHHH.",
       "RRRRRRRRRRRRRRRRRRR",
       "bb...b...b...b...bb",
       "bb...b...b...b...bb",
       "bb...b...b...b...bb",
       "bb...b...b...b...bb",
       "lllllllllllllllllll",
       "bbbbbbbbbbbbbbbbbbb",
       ".uuuuuuuuuuuuuuuuu.",
       ".uoouoou...uoouoou.",
       "..oo.oo.....oo.oo.."]
ENGINE = ["...........HHHH..",
          "............KK...",
          "HHHHHH......KK...",
          "kkkkkk..HH..KK...",
          "kffkkHHHkkHHHHHH.",
          "kffkk33333333333.",
          "kkkkk2G22222G222L",
          "kkkkk1G11111G111L",
          "kkkkkKKKKKKKKKKK.",
          "hhhhhhhhhhhhhhhhh",
          ".www..www...kkkk.",
          "wKKKwwKKKw..kkkk.",
          "wKxKwwKxKw.ww.ww.",
          "vKKKvvKKKv.wKvKvp",
          ".vvv..vvv..vv.vvp"]
TENDER = ["..kkk..",
          ".kKkKk.",
          "HHHHHHH",
          "2222222",
          "kkkkkkk",
          "kkkkkkk",
          "hhhhhhh",
          ".uuuuu.",
          ".oo.oo.",
          ".oo.oo."]
LEGEND = {'H': M('chrome', 5.6, 0), 'h': M('chrome', 3.6, 0), 'R': M('iron', 2.4, 0),
          'b': M('velvet', 1.4, 0), 'l': M('brass', 4.2, 0), 'u': M('iron', 1.0, 0), 'o': M('chrome', 3.4, 0),
          'K': M('iron', 1.0, 0), 'k': M('iron', 2.4, 0), '3': M('iron', 5.4, 0), '2': M('iron', 3.6, 0),
          '1': M('iron', 2.4, 0), 'G': M('brass', 5.2, 0), 'L': C('#FFF6DC'), 'f': C('#F2842C'),
          'w': M('chrome', 5.4, 0), 'v': M('chrome', 4.0, 0), 'x': M('chrome', 7.0, 0), 'p': M('iron', 4.0, 0)}
CHIMNEY = (ENGINE_X + 13.0, ENGINE_Y - 0.5)
LAMP_AT = (ENGINE_X + 16, ENGINE_Y + 6)
HUBS = (ENGINE_X + 2, ENGINE_X + 7, ENGINE_Y + 12)
CAB = [(ENGINE_X + i, ENGINE_Y + j) for i in (1, 2) for j in (4, 5)]

PANE = ['#FFC86A', '#FFE7A8', '#FFD27A', '#F6AE54']
SIL = '#3A160C'
WHO = {'figure': ['...', '.#.', '###', '###'], 'seated': ['...', '...', '.#.', '###'],
       'half': ['...', '..#', '.##', '.##']}


def window(x0, y0, kind, who=None):
    """A compartment window's pixels: lit, with its blind down, or out; who is at the glass."""
    out = {}
    for j in range(4):
        for i in range(3):
            c = PANE[j]
            if kind == 'blind':
                c = '#B4642E' if j < 3 else '#D88A3C'
            if kind == 'out':
                c = '#1B2444' if i + j == 1 else '#10152A'
            elif who and WHO[who][j][i] == '#':
                c = SIL
            out[(x0 + i, y0 + j)] = c
    return out


def train(v):
    """The engine, its tender and the carriages. Returns [(x, y, kind)] for every window."""
    for cx in CARS:
        sprite(v, cx, R0, CAR, LEGEND)
    sprite(v, TENDER_X, R0 + 1, TENDER, LEGEND)
    sprite(v, ENGINE_X, ENGINE_Y, ENGINE, LEGEND)
    for x in (CARS[0] - 1, CARS[0] + 19):                  # the gangways
        for y in range(R0 + 2, R0 + 8):
            v.base.put(x, y, M('iron', 0.5, 0))
    for x in range(N):
        v.base.put(x, RAIL, M('iron', 4.0, 0))
    return [(cx + col, WIN_Y, kind) for cx, kinds in zip(CARS, WINDOWS) for col, kind in zip(WIN_COLS, kinds)]


# ---- the viaduct and the pines under it, running by

def stone(step):
    return mix(ramp_colour('stone', step), '#34467E', 0.22)     # moonlight's blue on it


def viaduct_px(u, y):
    """The viaduct's colour at column u (0..PER-1) and row y; None where an arch is open."""
    if y == SNOW:
        return ramp_colour('snow', 7)
    if y == SNOW + 1:
        return ramp_colour('snow', 5)
    if y == CORNICE:
        return stone(6)
    if y == CORNICE + 1:
        return stone(1)
    a, span = u - PIER, PER - PIER
    if a >= 0:
        top = CROWN + int(abs(a + 0.5 - span / 2))            # a round head: two px wide, four, six
        return None if y >= top else stone(4.4 if y == top - 1 else 2)
    if y == CROWN + 3:
        return stone(5)                                      # the course the arches spring from
    return stone(5 if u == 0 else 1 if u == PIER - 1 else 2.6)


PINES = [(3, 6), (9, 4), (16, 7), (23, 5), (29, 8), (36, 4)]     # (column, height) over forty px


def pine_px(u):
    """The pine wood in the ravine, column by column over forty px: {row: colour}."""
    out = {}
    for (cx, h) in PINES:
        for j in range(h + 2):
            hw = min(3, (j + 1) // 2)
            for shift in (-40, 0, 40):
                if abs(u - cx - shift) <= hw:
                    y = N - h + j
                    dx = u - cx - shift
                    if y < N:
                        out[y] = ('snow', 7 if j == 0 else 6) if (j == 0 or (dx == -hw and j % 2 == 0)) else \
                            ('pine', 2.0 if dx < 0 else 0.6)
    return out


def land_frames(v, warm):
    """The viaduct and the pines before it, each frame, with the train's light on them."""
    pines = {u: pine_px(u) for u in range(40)}
    out = []
    for k in range(v.n):
        f = {}
        for x in range(N):
            for y in range(SNOW, N):
                c = viaduct_px((x + k + START) % PER, y)
                if c:
                    a, t = warm(x, y, k)
                    f[(x, y)] = mix(c, t, a) if a > 0 else c
            for y, (ramp, st) in pines[(x + 2 * (k + START)) % 40].items():
                f[(x, y)] = ramp_colour(ramp, st)
        out.append(f)
    return out


# ---- steam

STEAM = ['#E6EAF6', '#B6BED6', '#7E88AC', '#565F88']


def steam_frames(v, every=5):
    """The engine's exhaust: a puff every `every` frames, left behind in the still air, its top
    in the moonlight and its underside warm above the fire and the lit windows."""
    x0, y0 = CHIMNEY
    life = 40 if v.art else 35
    out = []
    for k in range(v.n):
        puffs = []
        for a in range(life // every):
            age = a * every + (k + 2) % every
            j = (0.5, -0.3, 0.2, -0.5)[((k + 2) // every - a) % (v.n // every)]
            t = age / life
            px = x0 - 1.05 * age
            if v.art:
                py = y0 - 13 * (1 - math.exp(-age / 14)) + j
                r = 1.2 + 4.2 * math.sin(math.pi * min(1, t * 0.9) ** 0.8) + j
            else:
                py = y0 + 0.6 * (1 - math.exp(-age / 6)) + 0.5 * j
                r = (1.3 + 1.5 * min(1, age / 8)) * (1 - max(0, t - 0.35) * 1.15) + 0.5 * j
            puffs.append((px, py, r, age))
        f = {}
        for y in range(0, R0 + 1):
            for x in range(N):
                if not v.art and near_calm(x, y):
                    continue
                hit = [(age, (y + 0.5 - py) / r) for (px, py, r, age) in puffs
                       if r > 0.5 and math.hypot((x + 0.5 - px) / 1.2, y + 0.5 - py) < r]
                if not hit:
                    continue
                h = min(hit)[1]
                c = STEAM[0] if h < -0.2 else STEAM[1] if h < 0.5 else STEAM[2]
                if h >= 0.5 and x > 15:
                    c = mix(STEAM[2], '#F0984A', 0.5 * max(0.0, min(1.0, (y - 23) / 9)))
                t = max(0.0, min(1.0, (x0 - x) / (1.05 * life)))
                p = v.base.get(x, y) or v.back.get(x, y)
                f[(x, y)] = mix(v.colour(p, x, y, k), c, 0.96 - (0.6 if v.art else 0.66) * t)
        out.append(f)
    return out


# ---- the picture

def paint(v):
    sky(v)
    moon(v, *(MOON_ART if v.art else MOON_FACE))
    if v.art:
        clouds(v)
    ravine(v)
    wins = train(v)
    mx, my = next((x, y) for (x, y, kind) in wins if kind == 'mystery')
    fl = fk.flicker(v.n, seed=5, depth=2.2)
    fire = [max(0.0, min(1.0, (fl(k) - 0.6) * 2)) for k in range(v.n)]

    def warm(x, y, k):
        """The train's light on the land at (x, y): (how much, its colour)."""
        depth = {SNOW: 0.92, SNOW + 1: 0.6, CORNICE: 0.3}.get(y, 0)
        if not depth:
            return 0.0, '#FFC266'
        s = 0.0
        for (wx, wy, kind) in wins:
            dx = abs(x - wx - 1)
            lv = LAMP_ON[k] if kind == 'mystery' else 0.6 if kind == 'blind' else 1.0
            s += lv * (1.0 if dx <= 1 else 0.14 if dx == 2 else 0.0)
        if s:
            return min(1.0, s) * depth, '#FFC266'
        d = abs(x - ENGINE_X - 1)
        if d < 5:
            return (1 - d / 6) * (0.7 + 0.3 * fire[k]) * depth, '#F06A1C'
        if x > LAMP_AT[0] - 3:
            return 0.75 * depth, '#FFEBB4'
        return 0.0, '#FFC266'

    for (wx, wy, kind) in wins:
        if kind != 'mystery':
            for p, c in window(wx, wy, kind, kind if kind in WHO else None).items():
                v.base.put(*p, C(c))
    frames = []
    for k in range(v.n):
        who = {'f': 'figure', 'h': 'half'}.get(AT_GLASS[k])
        on, off = window(mx, my, 'lit', who), window(mx, my, 'out')
        frames.append({p: mix(off[p], on[p], LAMP_ON[k]) for p in on})
    v.anim('mystery', frames, role='light', lit=False)
    v.anim('firebox', [{p: mix('#B8481C', '#FFB452', fire[k]) for p in CAB} for k in range(v.n)], role='light', lit=False)
    # the headlamp's beam
    lx, ly = LAMP_AT
    for x in range(lx + 1, N):
        d = x - lx
        for y in range(ly - 4, ly + 6):
            off = abs(y - ly - 0.5) / (0.8 + 0.75 * d)
            if off < 1:
                v.back.put(x, y, C(mix(v.back.get(x, y)[1], '#FFD27A', 0.9 * (1 - d / 9) * (1 - 0.6 * off))))
    v.anim('land', land_frames(v, warm), lit=False)
    rod = []
    for k in range(v.n):
        th = 2 * math.pi * k / v.n * 2
        dx, dy = int(round(math.cos(th))), int(round(math.sin(th)))
        rod.append({(x, HUBS[2] + dy): ramp_colour('chrome', 8) for x in range(HUBS[0] + dx, HUBS[1] + dx + 1)})
    v.anim('rod', rod, lit=False)
    v.anim('steam', steam_frames(v), lit=False)


if __name__ == '__main__':
    fk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
