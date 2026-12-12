"""robot-in-the-rain: Robot in the Rain, in Film III: Out There.

The picture. A wet street at night in a town of our own: blue-violet houses with a few lit
round-topped windows, one warm streetlamp, a kerb, and a road that mirrors it all. A tall robot of our
own, in worn buff paint with rust at its seams, two round mint eyes and long jointed arms, stands in the
rain. It is getting wet, because it holds its big coral umbrella low and to one side, over one small
yellow flower that grows from a crack in the pavement.

Face and art. In the art version the robot stands tall under the lamp. On the face it crouches
below the clock, and the lamp rises in the column at the right.

The loop, 48 frames at 200 ms. The robot watches the rain. A big drop gathers on the umbrella's rim,
falls and lands on the flower, which bows its head. The robot looks round, bends down to it and
brings the umbrella lower and closer. The flower lifts its head and opens wide, and the robot's eyes
soften into two happy curves. Then it straightens up and the flower half closes, so the loop joins.

The robot, the umbrella and the flower change on even frames only, so every pose is held for two. Each
streak of rain is faint, and passes any one place once in 24 frames.
"""
import functools
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outthere_kit as ok  # noqa: E402
from outthere_kit import N, ease, glaze, held, mix, ot, shine  # noqa: E402

SLUG = 'robot-in-the-rain'
FRAMES, SPEED = 48, 200
META = {"title": "Robot in the Rain", "category": "creative",
        "description": "A tall, rusty robot stands in the rain under a streetlamp and holds its umbrella over one small "
                       "yellow flower. #robot #rain #pixelart"}

ok.register_ramps({name: ok.make_ramp(keys) for name, keys in {
    'ot_rain_paint': ['#1A121E', '#4C3A40', '#8C7060', '#C8A67C', '#FFE8BC'],
    'ot_rain_rust':  ['#22101A', '#5C281E', '#A04C28', '#D47C3C', '#F8BC78'],
    'ot_rain_joint': ['#100E1C', '#282A40', '#48506A', '#7C8698', '#C4CCCC'],
    'ot_rain_coral': ['#2A0A1E', '#7C1C30', '#D03C3C', '#F87858', '#FFD0A8'],
    'ot_rain_wall':  ['#080818', '#14142E', '#242448', '#3C3A68', '#6C6494'],
    'ot_rain_stone': ['#0C0C1C', '#1C1E36', '#343650', '#5C5A70', '#A4988C'],
}.items()})
LAMP, LAMP_HI, WINDOW, WINDOW_LOW = '#FFC068', '#FFF2C8', '#F4AC50', '#A86038'
EYE, EYE_HI, EYE_LOW, SOCKET = '#8CF4D8', '#E8FFF4', '#48B4A8', '#141828'
PETAL, PETAL_HI, PETAL_LOW, HEART = '#FFD024', '#FFF488', '#F09C18', '#E85C20'
STEM, LEAF = '#58B050', '#8CD860'
RAIN, DROP = '#A8C0E8', '#D8F0FF'
SKY = [(0, '#080A1E'), (20, '#10122E'), (40, '#241E48'), (63, '#241E48')]
SLOPE = -0.2            # columns a row: the rain leans down to the left
KERB = {True: 57, False: 59}        # the kerb's top row; it is two high, and the road is below it


def lerp(a, b, t):
    return tuple(i + (j - i) * t for i, j in zip(a, b)) if isinstance(a, tuple) else a + (b - a) * t


# ---- time: t runs from 0, upright, to 1, bent down over the flower

BEND = [(0, 0.0), (18, 0.12), (20, 0.4), (22, 0.75), (24, 1.0), (40, 0.8), (42, 0.45), (44, 0.15), (46, 0.0)]
EYES = [(0, 'up'), (4, 'shut'), (6, 'up'), (14, 'down'), (16, 'wide'), (20, 'down'), (30, 'glad'), (40, 'down'), (44, 'up')]
FLOWER = [(0, 'half'), (12, 'hit'), (14, 'low'), (28, 'hit'), (30, 'half'), (32, 'open'), (42, 'half')]
DROP_AT = [(0, None), (6, 'bead'), (8, 'big'), (10, 'fall'), (12, None)]

# joints at t 0 and at t 1. The umbrella is the middle of its rim and its lean in degrees.
JOINTS = {
    True: {'hip': ((22.5, 37), (19, 42)), 'chest': ((24, 26.5), (25.5, 32)), 'head': ((28, 16), (31, 24)),
           'kneeA': ((18, 45), (13, 48)), 'kneeB': ((27.5, 45), (29, 47)), 'footA': ((17, 53), (17, 53)), 'footB': ((29, 54), (29, 54)),
           'elbowA': ((13, 35), (15, 41)), 'handA': ((12, 44), (22, 47)), 'elbowB': ((32, 37), (35, 43)),
           'brolly': ((43, 37), (47.4, 39)), 'lean': (14, 14), 'nod': (3, 10)},
    False: {'hip': ((13, 52), (14, 52)), 'chest': ((18, 43), (20.5, 44.5)), 'head': ((21, 35), (26, 38)),
            'kneeA': ((21, 50), (21.5, 50)), 'kneeB': ((27, 49), (28, 49)), 'footA': ((20, 57), (20, 57)), 'footB': ((30, 57), (30, 57)),
            'elbowA': ((8.5, 49), (9.5, 49.5)), 'handA': ((18, 50), (19, 50)), 'elbowB': ((31, 46), (34, 48)),
            'brolly': ((43, 42), (47.4, 43.5)), 'lean': (13, 13), 'nod': (3, 8)}}
BODY = {True: (12.5, 6.8), False: (11.0, 6.4)}       # the body's length and half its width
BUD = {True: (54, 55), False: (54, 57)}              # where the flower's stem leaves the ground


def pose(art, k):
    t = held(k, BEND)
    return {name: lerp(a, b, t) for name, (a, b) in JOINTS[art].items()}


# ---- solid parts, lit from the upper right, where the lamp is

def limb(a, b, ra, rb, ramp, base=4.4):
    """A straight tapering limb with a dark line round it."""
    out, (ax, ay), (bx, by) = {}, a, b
    dx, dy = bx - ax, by - ay
    size = max(0.01, dx * dx + dy * dy)
    r = max(ra, rb) + 1
    for y in range(math.floor(min(ay, by) - r), math.ceil(max(ay, by) + r) + 1):
        for x in range(math.floor(min(ax, bx) - r), math.ceil(max(ax, bx) + r) + 1):
            u = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / size))
            nx, ny, rr = x - ax - u * dx, y - ay - u * dy, ra + (rb - ra) * u
            d = math.hypot(nx, ny)
            if d <= rr:
                out[(x, y)] = ot(ramp, round(max(1.4, min(9, base + 3.0 * (0.75 * nx - 0.5 * ny) / rr)) * 2) / 2)
            elif d <= rr + 0.9:
                out[(x, y)] = ot(ramp, 0.4)
    return out


def join(*parts):
    """Parts laid over each other."""
    out = {}
    for p in parts:
        out.update(p)
    return out


def bent(a, b, c, r):
    """An arm or a leg: two painted tubes and a dark round joint between them, with rust below it."""
    low = limb(b, c, r, r + 0.3, 'ot_rain_paint')
    rust = (round(lerp(b, c, 0.4)[0]), round(lerp(b, c, 0.4)[1]))
    if rust in low:
        low[rust] = ot('ot_rain_rust', 5)
    return join(limb(a, b, r, r, 'ot_rain_paint', 4.0), low, knob(*b))


def knob(x, y):
    """A round dark joint, 3 px across in a dark line."""
    rows = ['.ooo.', 'obcdo', 'obcco', 'oabbo', '.ooo.']
    return ok.sprite(rows, {c: ot('ot_rain_joint', s) for c, s in zip('oabcd', (0.4, 2.6, 3.6, 5, 6.4))}, round(x) - 2, round(y) - 2)


def foot(x, y):
    """A heavy foot, its sole on row y + 2."""
    rows = ['...oooo...', '..opppqo..', '.oppppqqo.', 'oddrpppqqo', 'okkkkkkkko']
    ink = {'o': ot('ot_rain_paint', 0.4), 'p': ot('ot_rain_paint', 4.4), 'q': ot('ot_rain_paint', 6.6), 'd': ot('ot_rain_paint', 3.2),
           'r': ot('ot_rain_rust', 4.6), 'k': ot('ot_rain_joint', 2.4)}
    return ok.sprite(rows, ink, round(x) - 4, round(y) - 2)


def body(art, hip, chest):
    """The body: broad at the shoulders, narrow at the waist, with a seam, a hatch and rust."""
    long, half = BODY[art]
    cx, cy = (hip[0] + chest[0]) / 2, (hip[1] + chest[1]) / 2
    ang = -math.degrees(math.atan2(chest[0] - hip[0], hip[1] - chest[1]))

    def shape(u, v):
        s = (v + long / 2) / long               # 0 at the shoulders, 1 at the hips
        w = half * (1.0 - 0.34 * ease((s - 0.25) / 0.75)) * min(1, (1 - max(0, (0.16 - s) / 0.24) ** 2) if s > -0.08 else 0)
        if not -0.08 <= s <= 1.04 or abs(u) > w:
            if -0.15 <= s <= 1.11 and abs(u) <= w + 1 or -0.08 <= s <= 1.04 and abs(u) <= w + 0.9:
                return ot('ot_rain_paint', 0.4)
            return None
        step = 4.7 + 2.4 * u / half - 1.4 * (s - 0.4) + (1.2 if s < 0.08 else 0)
        if abs(s - 0.64) * long < 0.5:          # the seam at its waist, rusty at the ends
            return ot('ot_rain_rust', 3.4 if u < 0 else 4.6)
        if s > 0.64:
            step -= 0.8
            if abs(u + 2.5) < 0.6 and s < 0.85:
                return ot('ot_rain_rust', 3.8)  # a streak runs down from it
        d = math.hypot(u - 1.2, (s - 0.33) * long)
        if d < 1.5:
            return ot('ot_rain_joint', 2.6 if d < 0.8 else 3.6)
        if d < 2.5:
            return ot('ot_rain_paint', 7.6 if u > 1.2 else 3)
        return ot('ot_rain_paint', round(max(1.4, min(9, step)) * 2) / 2)
    return ok.turned(round(cx * 2) / 2, round(cy * 2) / 2, ang, shape, long / 2 + 5)


EYES5 = {'open': ['.aaa.', 'ahhaa', 'ahaaa', 'aaaal', '.all.'], 'wide': ['.hha.', 'hhhaa', 'hhaaa', 'aaaaa', '.aaa.'],
         'glad': ['.....', '.hhh.', 'hh.hh', 'a...a', '.....'], 'shut': ['.....', '.....', 'k...k', '.kkk.', '.....']}


def head(cx, cy, nod, state, tall):
    """A wide round-cornered head, turned a little to the right, with a cap on its ear and a bent aerial."""
    cx, cy = round(cx), round(cy)

    def shape(u, v):
        a = (abs(u) / 8.0) ** 2.8 + (abs(v) / 5.9) ** 2.8
        if a > 1:
            return ot('ot_rain_paint', 0.4) if (abs(u) / 8.9) ** 2.8 + (abs(v) / 6.8) ** 2.8 <= 1 else None
        step = 5.2 + 0.22 * u - 0.3 * v + (1.0 if v < -4.4 else 0)
        if v > 4.2:
            step -= 1.2
        return ot('ot_rain_paint', round(max(1.6, min(9.2, step)) * 2) / 2)
    px = {}
    wire, bead = ([(-3, -7), (-3, -8), (-4, -9)], (-5, -11)) if tall else ([(-6, -5), (-7, -6)], (-9, -7))
    px.update({(cx + i, cy + j): ot('ot_rain_joint', 5) for i, j in wire})      # on the face it stays below the clock
    px.update(ok.sprite(['ab', 'bc'], {'a': ot('ot_rain_coral', 7), 'b': ot('ot_rain_coral', 5.4), 'c': ot('ot_rain_coral', 4)}, cx + bead[0], cy + bead[1]))
    px.update(ok.turned(cx, cy, -nod, shape, 11))
    drop = round(math.sin(math.radians(nod)) * 3)
    for (i, j, r, s) in ((-8, 0, 'j', 3), (-8, 1, 'j', 2.4), (-7, -1, 'j', 4.4), (-7, 0, 'j', 5.4), (-7, 1, 'j', 4), (-7, 2, 'j', 2.4),
                         (-5, -4, 'r', 5), (-4, -4, 'r', 4), (-5, 4, 'r', 4), (-5, 3, 'r', 5), (6, -4, 'p', 9.6), (5, -5, 'p', 9.6)):
        px[(cx + i, cy + j - (drop if i < -6 else 0))] = ot({'j': 'ot_rain_joint', 'r': 'ot_rain_rust', 'p': 'ot_rain_paint'}[r], s)
    ink = {'a': EYE, 'h': EYE_HI, 'l': EYE_LOW, 'k': SOCKET}
    rows = EYES5[{'up': 'open', 'down': 'open'}.get(state, state)]
    for ex, ey in ((-2, -1), (4, -1 + min(1, drop))):
        px.update({(cx + ex + i, cy + ey + j): SOCKET if state != 'shut' else ot('ot_rain_paint', 4 if j < 1 else 3) for i, j in ok.disc(0, 0, 7)})
        px.update(ok.sprite(rows, ink, cx + ex - 2, cy + ey - 2))
        if state in ('up', 'down', 'wide'):
            lx, ly = {'up': (-1, -1), 'down': (0, 0), 'wide': (0, 0)}[state]
            for i, j in ((0, 0), (1, 0), (0, 1), (1, 1)):
                px[(cx + ex + lx + i, cy + ey + ly + j)] = SOCKET
    for i in (0, 1, 2):                 # a small level mouth
        px[(cx + i, cy + 4)] = ot('ot_rain_paint', 2.2)
    return px


HALF, DEEP = 13.0, 9.0


def brolly(c, lean):
    """The umbrella: {pixel: colour} of its canopy and of its stick, and where the hand holds it."""
    cx, cy = round(c[0]), round(c[1])

    def shape(u, v):
        a = u / HALF
        if abs(a) > 1.03:
            return None
        top = -DEEP * math.sqrt(max(0.0, 1 - min(1, abs(a)) ** 2.1))
        bay = (u + HALF) / (2 * HALF) * 4 % 1.0                         # four panels along the rim
        hem = 0.6 - 1.7 * math.sin(math.pi * bay)
        if v < top - 0.4 or v > hem + 0.5:
            return None
        rise = min(1.0, max(0.0, -v / DEEP))
        for r in (-1, 0, 1):        # the seams between them
            if abs(u - r * HALF * 0.5 * math.sqrt(max(0, 1 - rise ** 2))) < 0.5 and v > top + 1:
                return ot('ot_rain_coral', 3.6 if r < 1 else 4.4)
        step = 5.0 + 1.9 * a + 1.5 * rise - (1.0 if v > hem - 0.6 else 0) + (1.1 if v < top + 0.8 and a > -0.5 else 0)
        return ot('ot_rain_coral', round(max(2.6, min(8.6, step)) * 2) / 2)
    top = ok.turned(cx, cy, -lean, shape, HALF + 2)
    s, co = math.sin(math.radians(lean)), math.cos(math.radians(lean))
    at = lambda v: (cx - v * s, cy + v * co)          # noqa: E731
    tip = [(round(cx + (DEEP + i) * s), round(cy - (DEEP + i) * co)) for i in (0.6, 1.6)]
    stick = {}
    for x, y in ok.line(*(round(v) for v in at(-1)), *(round(v) for v in at(13))):
        stick[(x, y)] = ot('ot_rain_joint', 8)
    ex, ey = (round(v) for v in at(13))
    stick.update({(ex + i, ey + j): ot('ot_walnut', 7.6) for i, j in ((0, 0), (0, 1), (-1, 2), (-2, 1))})
    for q in tip:
        top[q] = ot('ot_rain_joint', 7)
    return top, stick, at(9)


@functools.lru_cache(maxsize=None)
def robot(art, k):
    """The robot and its umbrella at (even) frame k: (robot, umbrella's canopy, canopy's lowest row in each column, head)."""
    p = pose(art, k)
    r = 1.9 if art else 1.8
    lean = math.atan2(p['chest'][0] - p['hip'][0], p['hip'][1] - p['chest'][1])
    out = BODY[art][1] - 0.8

    def on(at, u, v):       # a place on the body, u across it and v down it
        return at[0] + u * math.cos(lean) - v * math.sin(lean), at[1] + u * math.sin(lean) + v * math.cos(lean)
    top, stick, grip = brolly(p['brolly'], p['lean'])
    hipA, hipB = on(p['hip'], -3, -0.5), on(p['hip'], 3, -0.5)
    shA, shB = on(p['chest'], -out, 1.5), on(p['chest'], out, 1.5)
    ank = lambda f: (f[0], f[1] - 2.5)      # noqa: E731
    neck = limb(on(p['chest'], 1, 0), (p['head'][0] - 1, p['head'][1] + 5), 1.8, 1.8, 'ot_rain_joint', 4)
    legs = [join(bent(hipB, p['kneeB'], ank(p['footB']), r + 0.1), foot(*p['footB'])),
            join(bent(hipA, p['kneeA'], ank(p['footA']), r + 0.1), foot(*p['footA']))]
    trunk = body(art, p['hip'], p['chest'])
    armB = bent(shB, p['elbowB'], grip, r - 0.3)
    armA = join(bent(shA, p['elbowA'], p['handA'], r - 0.2), limb(shA, shA, r + 0.7, r + 0.7, 'ot_rain_paint', 5),
                limb(p['handA'], (p['handA'][0] + 0.6, p['handA'][1] + 1.6), 1.7, 1.5, 'ot_rain_joint', 4.6))
    skull = head(*p['head'], p['nod'], held(k, EYES), art)
    hand = limb(grip, (grip[0] + 0.3, grip[1] + 0.6), 1.6, 1.6, 'ot_rain_joint', 5)
    order = [*legs, neck, trunk] if art else [neck, trunk, *legs]
    px = join(*order, armB, stick, hand, armA, skull)
    low = {}
    for x, y in top:
        low[x] = max(low.get(x, 0), y)
    return px, top, low, (round(p['head'][0]), round(p['head'][1]))


# ---- the flower: its stem's foot at (0, 0)

BLOOM = {
    'half': (['.yhy.', 'yyhyy', 'oyhyo', '.ooo.'], (-2, -9), [(0, 0), (0, -1), (0, -2), (0, -3), (0, -4), (0, -5)]),
    'hit':  (['.yhy.', 'yyhyy', 'oyhyo', '.ooo.'], (-3, -7), [(0, 0), (0, -1), (0, -2), (0, -3), (-1, -3)]),
    'low':  (['.yyo', 'yhyo', 'yhyy', '.yy.'], (-5, -6), [(0, 0), (0, -1), (0, -2), (0, -3), (0, -4), (0, -5), (-1, -6)]),
    'open': (['.yhhy.', 'yhyyhy', 'hyccyh', 'yyccyy', 'oyyyyo', '.oyyo.'], (-3, -10), [(0, 0), (0, -1), (0, -2), (0, -3), (0, -4)]),
}


def flower(f, art, k):
    state = held(k, FLOWER)
    x0, y0 = BUD[art]
    rows, (dx, dy), stem = BLOOM[state]
    up = state in ('open', 'half')
    mid = (x0 + dx + 2.5, y0 + dy + 2.5)
    for y in range(y0 - 18, y0 + 3):        # it seems to give a little light of its own
        for x in range(x0 - 10, min(N, x0 + 11)):
            d = math.hypot(x - mid[0], y - mid[1])
            if d < 8:
                shine(f, (x, y), '#FFD890', math.ceil(4 * (1 - d / 8)) / 4 * 0.3, 0.5)
    ok.lay(f, {(x0 + i, y0 + j): STEM for i, j in stem},
           {(x0 - 1, y0 - 1 - up): LEAF, (x0 - 2, y0 - 2 - up): LEAF, (x0 + 1, y0 - 1): LEAF, (x0 + 2, y0 - 1 - up): LEAF},
           ok.sprite(rows, {'y': PETAL, 'h': PETAL_HI, 'o': PETAL_LOW, 'c': HEART}, x0 + dx, y0 + dy))


# ---- the street

# houses: left, right, top row (art, face), roof, windows as (x, row, how lit)
HOUSES = {
    True: [(0, 12, 14, 'gable', [(1, 22, 2), (7, 22, 0), (1, 33, 0), (7, 33, 1)]), (31, 47, 20, 'round', [(43, 21, 1)]),
           (13, 32, 25, 'flat', []), (48, 63, 13, 'gable', [(51, 21, 0), (57, 28, 0)])],
    False: [(0, 9, 28, 'flat', [(2, 33, 2)]), (32, 48, 33, 'round', []), (10, 33, 35, 'flat', []),
            (49, 63, 30, 'flat', [])]}
PAVE = {True: 47, False: 50}        # the pavement's far edge
LIGHT = {True: (51, 8), False: (59, 12)}    # the lamp's middle


def arch(f, x, y, lit):
    """A round-topped window, 4 wide and 6 high, with a sill and no bars."""
    for i in range(4):
        for j in range(6):
            if j == 0 and i in (0, 3):
                continue
            c = {0: ot('ot_rain_wall', 1.4), 1: WINDOW_LOW if j < 4 else mix(WINDOW_LOW, WINDOW, 0.3),
                 2: WINDOW if j > 1 else mix(WINDOW, WINDOW_LOW, 0.35)}[lit]
            f[(x + i, y + j)] = c
    for i in range(-1, 5):
        if 0 <= x + i < N:
            f[(x + i, y + 6)] = ot('ot_rain_wall', 5.6)


def cone(art, x, y):
    """How much lamplight is in the air at a pixel, 0 to 1, in coarse steps."""
    lx, ly = LIGHT[art]
    d = y - ly - 2
    if d < 0:
        return 0.0
    half = 3 + 0.46 * d
    g = max(0.0, min(1.0, 0.5 + (half - abs(x - lx)) / 4)) * (1 - 0.4 * d / 50)
    if not art:     # beside the clock it melts away
        g *= max(ease((y - 20) / 20), ease((x - 48) / 12))
    return math.ceil(g * 8 - 0.3) / 8


@functools.lru_cache(maxsize=None)
def street(art):
    f = ok.ground(SKY)
    for a, b, top, roof, lights in HOUSES[art]:
        mid, half = (a + b) / 2, (b - a) / 2 + 0.5
        for x in range(a, b + 1):
            rise = {'flat': 0, 'gable': round((half - abs(x - mid)) * 0.7), 'round': round(4 * math.sqrt(max(0, 1 - ((x - mid) / half) ** 2)))}[roof]
            t = top - rise
            for y in range(t, PAVE[art]):
                s = 3.0 + 0.9 * ease((y - t) / 30) - (0.5 if a % 2 else 0)
                if y == t:
                    s = 5.4
                elif y < top:
                    s = 2.2
                elif x == a:
                    s -= 0.7
                f[(x, y)] = ot('ot_rain_wall', round(s * 4) / 4)
        for x, y, lit in lights:
            arch(f, x, y, lit)
    edge = PAVE[art]
    for y in range(edge, N):
        for x in range(N):
            if y < KERB[art]:        # flagstones, with joints that fan out from the middle
                s = 3.4 + 0.1 * (y - edge)
                row = (y - edge) // 4
                if (y - edge) % 4 == 3:
                    s -= 1.0
                elif abs((x - 32) / (1 + 0.05 * (y - edge)) + 100 + 5 * (row % 2)) % 11 < 0.95:
                    s -= 1.0
                if y == edge:
                    s = 2.0
            elif y < KERB[art] + 2:
                s = 5.8 if y == KERB[art] else 2.4
                if x % 16 == 9:
                    s -= 1.2
            else:
                s = 1.5
            f[(x, y)] = ot('ot_rain_stone', s)
    if not art:         # a doorstep behind it
        for y in range(53, 59):
            for x in range(0, 18):
                f[(x, y)] = ot('ot_rain_stone', 6.6 if y == 53 else 4.2 if x < 17 else 2.6)
    for y in range(N):
        for x in range(N):
            g = cone(art, x, y)
            if g:
                shine(f, (x, y), LAMP, g * (0.3 if y < edge else 0.75), 0.75 if y < edge else 0.12)
    bx, by = BUD[art]
    for i, j in ((-4, 1), (-3, 0), (-2, 0), (-1, 1), (0, 1), (1, 1), (2, 0), (3, 0), (4, 1)):     # the crack
        f[(bx + i, by + j)] = ot('ot_rain_stone', 1)
    return f


def lamp(f, art):
    """The post, its arm and the lamp, with a soft glow round it."""
    lx, ly = LIGHT[art]
    post = 60 if art else 62
    iron, shineon = ot('ot_rain_joint', 1.6), ot('ot_rain_joint', 4.4)
    for y in range(ly, KERB[art] - 1):
        f[(post, y)] = shineon if y < 40 else ot('ot_rain_joint', 3)
        f[(post + 1, y)] = iron
    for y in range(KERB[art] - 5, KERB[art] - 1):
        for x in range(post - 1, min(N, post + 3)):
            f[(x, y)] = iron if x > post else shineon
    for x, y in ok.curve([(post, ly), (post - 1.5, ly - 4), (lx + 1, ly - 4), (lx, ly - 2)] if art else [(post, ly), (post - 1, ly - 4), (lx, ly - 3)], 8):
        f[(round(x), round(y))] = shineon
    for y in range(ly - 10, ly + 14):
        for x in range(lx - 12, lx + 13):
            d = math.hypot(x - lx, y - ly - 1)
            if d < 11 and 0 <= y and x < N:
                g = (1 - d / 11) if art else (1 - d / 11) * ease((x - 46) / 12)
                shine(f, (x, y), LAMP, 0.5 * math.ceil(g * 6) / 6, 0.7)
    ok.lay(f, ok.sprite(['..ii..', '.iiis.', 'iiiiss', 'gwwwwg', '.gwwg.'], {'i': iron, 's': shineon, 'w': LAMP_HI, 'g': LAMP}, lx - 3, ly - 3))


# ---- water

def lanes(art):
    """The rain's tracks: (column at row 0, length, the frame it starts, the row it lands on, strength)."""
    out = []
    for i in range(20):
        x = 1 + i * 3.9 + 1.8 * ok.noise(i, 1, 11)
        out.append((x, 4 + int(2.9 * ok.noise(i, 2, 11)), int(24 * ((i * 0.382 + 0.1 * ok.noise(i, 3, 11)) % 1)),
                    (52, 61, 54, 62, 56, 61)[i % 6], 0.36 + 0.2 * ok.noise(i, 5, 11)))
    return out


def sheltered(low, x, y):
    """True under the umbrella, where no rain falls."""
    for r in range(0, 24):      # up along the rain's own line
        q = round(x - SLOPE * r)
        if q in low and y - r <= low[q] and y - r > low[q] - 2:
            return True
    return False


def rain(f, art, k, low):
    """Streaks two rows a frame, each track once in 24 frames, and what they do where they land."""
    for x0, long, at, end, share in lanes(art):
        for turn in (0, 1):
            j = (k - at) % 24 + 24 * turn
            tail = -8 + 2 * j
            for y in range(max(0, tail - long + 1), min(end, tail) + 1):
                x = round(x0 + SLOPE * y)
                if not 0 <= x < N or sheltered(low, x, y):
                    continue
                g = share * (1.0 if tail - y < 2 else 0.7)
                if not art:
                    g *= 0.0 if ok.near_calm(x, y) else max(ease((y - 27) / 12), ease((8 - x) / 5), ease((x - 55) / 4))
                glaze(f, (x, y), mix(RAIN, '#FFE0B0', 0.6 * cone(art, x, y)), g)
        x, road = round(x0 + SLOPE * end), KERB[art] + 2
        j = (k - at - (end + 8) // 2) % 24
        if j < 8 and not sheltered(low, x, end):        # a ring opens on the wet ground
            r, g = 0.8 + 0.6 * j, (1 - j / 8) * (0.5 if end >= road or puddled(art, x, end) else 0.22)
            for i in range(-6, 7):
                for m in (-1, 0, 1):
                    d = math.hypot(i, m * 2.6)
                    if abs(d - r) < 0.6:
                        q = (x + i, end + m)
                        if q in f and (end < road or q[1] >= road):
                            glaze(f, q, RAIN, g)


def mirror(f, art, k):
    """The wet road gives the scene back, upside down, squeezed and broken into soft strips."""
    src, road = {}, KERB[art] + 2
    for y in range(road, N):
        r = y - road
        for x in range(N):
            dx = round(0.9 * math.sin(r * 2.1 + 2 * math.pi * (k // 4 * 4) / FRAMES))
            take = [ok.rgb(f[(min(N - 1, max(0, x + dx + i)), road - 4 - r * (5 if art else 7) - m)]) for i in (-2, -1, 0, 1, 2) for m in (0, 2, 4)]
            src[(x, y)] = ok.hexc([min(255, 1.15 * sum(c[i] for c in take) / len(take)) for i in range(3)])
    lx = LIGHT[art][0]
    for (x, y), c in src.items():
        glaze(f, (x, y), c, 0.8)
        dx = round(math.sin(y * 2.4 + 2 * math.pi * (k // 4 * 4) / FRAMES))
        shine(f, (x, y), LAMP, 0.5 * max(0.0, 1 - abs(x - lx + 2 + dx) / 7), 0.6)      # the lamp's own path


PUDDLE = (6.5, 53.5, 8.2, 2.6)      # in the art version, on the pavement


def puddled(art, x, y):
    cx, cy, a, b = PUDDLE
    return art and ((x - cx) / a) ** 2 + ((y - cy) / b) ** 2 <= 1


def puddle(f, art):
    """A puddle that holds the sky and a lit window."""
    for y in range(N):
        for x in range(N):
            if puddled(art, x, y):
                c = mix('#2E3668', '#1C2048', (y - 51) / 5)
                c = mix(c, WINDOW, max(0.0, 0.5 - 0.09 * (y - 51)) * max(0.0, 1 - abs(x - 3.5) / 4))      # a lit window in it
                f[(x, y)] = c


def drips(f, art, k, low):
    """Water leaves the umbrella's rim in single drops, each place once in 24 frames."""
    c = pose(art, k)['brolly']
    for i, (u, at) in enumerate(((-12, 2), (-6, 13), (0, 20), (7, 7))):
        j, x = (k - at) % 24, round(c[0] + u)
        if x not in low or i == 3 and 4 <= k < 16:
            continue
        y = low[x] + 1 + (0 if j < 4 else (j - 3) * 2)
        if j < 14 and y < KERB[art] - 1:
            glaze(f, (x, y), DROP, 0.3 + 0.15 * min(j, 2))
            if j >= 4:
                glaze(f, (x, y - 1), DROP, 0.3)
    p = pose(art, k // 2 * 2)       # and runs off the robot's chin, its elbow and its hand
    for (x, y), at in (((p['head'][0] - 5, p['head'][1] + 7), 9), ((p['handA'][0], p['handA'][1] + 4), 17), ((p['elbowB'][0], p['elbowB'][1] + 3), 1)):
        j = (k - at) % 24
        for i in (0, 1):
            q = (round(x), round(y) + i + max(0, j - 3) * 2)
            if j < 12 and q[1] < KERB[art] - 1:
                glaze(f, q, DROP, 0.5 - 0.15 * i)


def story_drop(f, art, k, low):
    """The drop that gets past: it gathers on the rim, and falls on the flower."""
    state, x = held(k, DROP_AT), BUD[art][0] + 1
    rim, bloom = max(low.get(x, 0), low.get(x - 1, 0)), BUD[art][1] - 9
    if state == 'bead':
        ok.lay(f, {(x, rim + 1): DROP})
    elif state == 'big':
        ok.lay(f, {(x, rim + 1): DROP, (x, rim + 2): '#FFFFFF'})
    elif state == 'fall':
        y = rim + 3 if k % 2 == 0 else bloom - 1
        ok.lay(f, {(x - (k % 2), y - 1): DROP, (x - (k % 2), y): '#FFFFFF'})
    if k in (12, 13):
        for i in (-4, 4):
            glaze(f, (x - 1 + i, bloom + 2 - (k == 12)), DROP, 0.7)


def splash(f, art, k, top, skull):
    """Tiny splashes where the rain meets the umbrella and the robot's head."""
    hx, hy = skull
    crown = {}
    for x, y in top:
        crown[x] = min(crown.get(x, 99), y)
    spots = [(hx + 2, hy - 7, 3), (hx - 1, hy - 7, 15)] + [(x, crown[x] - 1, at) for x, at in ((39, 9), (46, 19), (51, 1)) if x in crown]
    for x, y, at in spots:
        j = (k - at) % 24
        if j < 4 and (art or not ok.near_calm(x, y - 1)):
            for i in ((0,) if j < 2 else (-1, 1)):
                glaze(f, (x + i * 2, y - (j >= 2)), DROP, 0.5 if j < 2 else 0.3)


def frame(k, art):
    e = k // 2 * 2
    f = dict(street(art))
    px, top, low, skull = robot(art, e)
    puddle(f, art)
    rain(f, art, k, low)
    lamp(f, art)
    for i in range(-9, 10):         # its shadow, and the umbrella's dry patch
        for x0, y0 in (JOINTS[art]['footA'][0], JOINTS[art]['footB'][0]):
            for j in (2, 3):
                if abs(i) < 7 - j and (art or x0 > 20):
                    glaze(f, (round(x0) + i - 1, round(y0) + j), '#080818', 0.45)
    ok.lay(f, px)
    hx, hy = skull
    ok.lay(f, top)
    if held(e, EYES) != 'shut':
        for y in range(hy - 10, hy + 10):
            for x in range(hx - 12, hx + 14):
                d = min(math.hypot(x - hx - s, y - hy + 1) for s in (-2, 4))
                if 3.3 < d < 8 and 0 <= x and (art or not ok.near_calm(x, y)):
                    shine(f, (x, y), EYE, math.ceil(3 * (1 - d / 8)) / 3 * 0.16, 0.5)
    flower(f, art, e)
    drips(f, art, k, low)
    story_drop(f, art, k, low)
    splash(f, art, k, top, skull)
    mirror(f, art, k)
    return f


if __name__ == '__main__':
    problems, code = ok.build(SLUG, frame, META, ground='dark', n=FRAMES, speed_ms=SPEED,
                              keep=(EYE, EYE_HI, EYE_LOW, SOCKET, PETAL, PETAL_HI, PETAL_LOW, HEART, STEM, LEAF))
    for version in ('face', 'art'):
        ok.key_frames(SLUG, (0, 8, 12, 16, 20, 26, 34, 42), version)
        ok.every_frame(SLUG, version)
    ok.panel_view(SLUG, (0, 16, 34))
    ok.finish(problems, code)
