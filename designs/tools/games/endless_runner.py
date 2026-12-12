"""endless-runner: Rooftop Runner, a screen from a running game of our own. Early morning over an old southern
town: a terracotta roof with a cat on its chimney, a lane with washing hung across it, a white terrace with a pigeon
loft, a lemon tree and a little stair house, and behind them pale layers of town, a plain dome and hills.

The runner is a boy with thick black curls and a coral headband, in a blue running jacket, with a long yellow scarf.
He is drawn from his joints, as the skater of Skate Park is; his head is a sprite and stays upright.

The story, once a loop: he jogs along the ridge, crouches where the roof ends, leaps over the lane in one long held
pose with the scarf straight out, lands on the terrace in a puff of dust, slides under a shop sign with a teapot on it,
gets up and jogs on.

The near houses are one strip, LENGTH px long, that slides by STEP px a frame, which is exactly the loop. The houses
behind are a strip of their own, MID px long, that moves half as fast, on even frames. Dome, hills and sky stand still.
Every pixel of the near strip is seen again one frame later STEP px to the left, so along a row the colours STEP px
apart must not go light, dark, light: thin details there keep to tones within 11 luma of what they lie on.
calm() holds back what is left, the runner's eyes and mouth last."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageSequence  # noqa: E402
import games_kit as gk  # noqa: E402
from games_kit import (C, N, DESIGNS, contrast, mix, rgb, near_calm, outlined, sprite, stops_colour,  # noqa: E402
                       text)

SLUG = 'endless-runner'
FRAMES = 48
SPEED = 200
META = {"title": "Rooftop Runner", "category": "creative",
        "description": "A runner leaps from roof to roof over an old sunny town, scarf flying, and slides under a "
                       "teapot sign while a cat looks on. #runner #rooftops #pixelart"}
INK = '#1C1844'
TEXT = ('#0A1840', '#5C0A38')                        # the series' daytime pair: the clock navy, the date plum
MIN_TEXT_CONTRAST = 4.5
SKY = {False: [(0, '#A8DCEC'), (14, '#CDE9E6'), (30, '#FBEBC8'), (46, '#FFDCA4')],
       True: [(0, '#8CD0EC'), (14, '#BCE4E6'), (30, '#FBEBC4'), (42, '#FFD89C')]}

STEP, LENGTH = 3, 144                                # the near houses: px a frame, px long
MID = 72                                             # the houses behind: 3 px every second frame
assert STEP * FRAMES == LENGTH and 3 * FRAMES // 2 == MID

# ---- when things happen (frames)
CROUCH, LEAP, HANG, REACH, LAND, SLIDE, UP, JOG = 8, 10, 14, 20, 22, 28, 38, 40

# ---- where things are along the near strip
ROOF = (10, 58)                                      # the terracotta house; the lane runs from here
TERRACE = (88, 153)                                  # .. to here; its end touches the terracotta house again
CHIMNEY, LOFT, TREE, SIGN, HUT = 40, 92, 113, 117, 137


class Plan:
    """What differs between the two versions: where the roofs' walking line is, and how big things are."""

    def __init__(self, art):
        self.art = art
        self.top = 47 if art else 55                 # the row the runner's soles stand on
        self.column = 25
        self.size = 1 if art else .8
        self.leap = 10 if art else 6
        self.sign = 19 if art else 16                # the sign's foot above the roof
        self.mid = 42 if art else 48                 # where the walls of the houses behind begin, about
        self.far = 35 if art else 41                 # the foot of the hills


# ---- the runner

SKIN, SKIN_D = '#D8965C', '#A8643C'
HAIR, HAIR_L = '#2C1C34', '#5C4064'
BAND = '#FF5468'
JACKET, JACKET_L, JACKET_D = '#2C6CF8', '#6CA8FF', '#1C44B8'
LEGS, LEGS_D = '#40347C', '#2C2460'
SHOE, SHOE_D = '#FFFFFF', '#B8C0E8'
SCARF, SCARF_D = '#FFDC3C', '#F49A28'
HEAD_PAL = {'h': HAIR, 'H': HAIR_L, 'b': BAND, 'f': SKIN, 'F': SKIN_D, 'e': '#1C0C1C', 'w': '#FFFFFF', 'm': '#8C2C34'}
HEAD = {True: ['...hhh.hh..',
               '.hhHHhhhHhh',
               'hhHhhhhhhhh',
               'hhhhhhhhhhh',
               'bbbbbbbbbbb',
               'hhfffffffff',
               'hhfffefffef',
               'Fffffefffef',
               '.Ffffmwwwm.',
               '..FFfffff..'],
        False: ['..hhh.hh.',
                'hhHHhhHhh',
                'hhhhhhhhh',
                'bbbbbbbbb',
                'hhfffffff',
                'hffeffef.',
                'Fffffffff',
                '.FfmwwmF.']}

# Each pose, (forward, up) from the ground under him: hips, neck, the near and the far leg as (knee, ankle), the near
# and the far arm as (elbow, hand).
POSES = {
    'run1':   ((-.5, 8.5), (1, 14.5), ((3.5, 6), (6.5, 2)), ((-2.5, 4.5), (-7, 4)),
               ((-4, 11), (-6, 8.5)), ((5, 11), (8, 13))),
    'run2':   ((0, 9), (1.5, 15), ((0, 5), (-1.5, 1)), ((4, 6.5), (-.5, 4)),
               ((-2, 11), (0, 9)), ((4, 11), (6, 11))),
    'run3':   ((-.5, 8.5), (1, 14.5), ((-2.5, 4.5), (-7, 4)), ((3.5, 6), (6.5, 2)),
               ((4, 10.5), (7.5, 12.5)), ((-4, 11), (-6, 9))),
    'run4':   ((0, 9), (1.5, 15), ((4, 6.5), (-.5, 4)), ((0, 5), (-1.5, 1)),
               ((1, 10.5), (4, 10.5)), ((0, 11), (2, 9))),
    'crouch': ((-2.5, 5.5), (1.5, 10.5), ((2.5, 5.5), (0, 1)), ((4, 4.5), (2.5, 1)),
               ((-4, 9), (-8, 8)), ((-2, 8), (-5, 6))),
    'spring': ((-.5, 9.5), (2.5, 15), ((4, 9), (4, 5)), ((-3, 5.5), (-6.5, 2)),
               ((6, 14), (9.5, 16)), ((-2, 13), (-5, 11))),
    'fly':    ((-.5, 8.5), (1.5, 14), ((5, 8.5), (10.5, 7.5)), ((-5.5, 7), (-10.5, 8)),
               ((-4, 13), (-8, 15)), ((6, 13.5), (10, 16))),
    'reach':  ((-1.5, 8), (.5, 13.5), ((3.5, 6.5), (6.5, 2.5)), ((-2, 4.5), (-5.5, 4)),
               ((-4.5, 13), (-8, 15.5)), ((5, 13), (8.5, 14.5))),
    'land':   ((-2, 5), (1, 10.5), ((3, 5.5), (2, 1)), ((-3, 2.5), (-6, 1)),
               ((-4.5, 10), (-8, 11.5)), ((5, 9), (8, 10))),
    'slide':  ((-2, 2.6), (-4.5, 6.6), ((3.5, 3), (9.5, 1.6)), ((2.5, 5.5), (4.5, 1.4)),
               ((-8.5, 4.5), (-10.5, 1.2)), ((-1, 8), (3, 8.5))),
    'rise':   ((-2, 5.5), (0, 11), ((3, 6), (2, 1)), ((-3.5, 3), (-6.5, 1.2)),
               ((-4.5, 8), (-6, 5)), ((4, 9), (7, 10))),
}
# The scarf: (back, up) from the neck, for the art version; it starts behind his shoulder.
TAILS = {'a': ((4, .4), (8, 2), (12, .6), (15, 1.2)), 'b': ((4, .6), (8, -.6), (12, 1), (15, .4)),
         'long': ((4, 1), (9, 2.4), (14, 1), (19, 2)), 'down': ((4, 2), (8, 4.5), (12, 4.8), (15, 7)),
         'low': ((4, .8), (8, 1.2), (12, -.4), (15, .6))}


def thick(points, p, w=2.0):
    """A limb: every pixel within w / 2 of the line through the points."""
    out = {}
    for (xa, ya), (xb, yb) in zip(points, points[1:]):
        dx, dy = xb - xa, yb - ya
        far = dx * dx + dy * dy or 1
        for y in range(math.floor(min(ya, yb) - w), math.ceil(max(ya, yb) + w) + 1):
            for x in range(math.floor(min(xa, xb) - w), math.ceil(max(xa, xb) + w) + 1):
                u = max(0, min(1, ((x - xa) * dx + (y - ya) * dy) / far))
                if math.hypot(x - xa - u * dx, y - ya - u * dy) <= w / 2:
                    out[(x, y)] = p
    return out


EYES, BEHIND, SPECK = 12, 2, 350


def runner(art, pose, tail):
    """The boy, his soles at row 0 (the row above the roof is -1). Returns his pixels, and how dear each is to
    calm(): his eyes and mouth most."""
    hip, neck, near, far, arm_n, arm_f = POSES[pose]
    s = 1 if art else .8

    def at(q):
        return q[0] * s, -q[1] * s
    fig, dear = {}, {}
    leg, sleeve, hand = (3.2, 3.3, 2.3) if art else (2.6, 2.7, 2.0)

    def draw_leg(joints, cloth, shoe):
        knee, ankle = joints
        fig.update(thick([at((hip[0], hip[1])), at(knee), at(ankle)], cloth, leg))
        ax, ay = at(ankle)
        up = .8 if pose in ('fly', 'slide') and ankle[0] > 6 else 0      # toes up, heel first
        fig.update(thick([(ax - .5, ay), (ax + 2 * s, ay - up)], shoe, 2.1 if art else 1.9))

    def draw_arm(joints, cloth, skin):
        elbow, wrist = joints
        shoulder = at((neck[0] - .3, neck[1] - 1.6))
        e, w = at(elbow), at(wrist)
        fig.update(thick([e, w], skin, hand))
        fig.update(thick([shoulder, e, (e[0] + (w[0] - e[0]) * .5, e[1] + (w[1] - e[1]) * .5)], cloth, sleeve))

    # the scarf's tail goes behind him, the far limbs next
    nx, ny = at(neck)
    pts = [(nx - 1, ny)] + [(nx - b * s, ny - u * s) for b, u in TAILS[tail]]
    under = [(x + .5 * n, y + (0, .8, 2, 3)[n]) for n, (x, y) in enumerate(pts[:4])]
    fig.update(thick(under, SCARF_D, 2.0 if art else 1.5))       # two tails, the shorter one beneath
    fig.update(thick(pts, SCARF, 2.1 if art else 1.8))
    draw_arm(arm_f, JACKET_D, SKIN_D)
    draw_leg(far, LEGS_D, SHOE_D)
    draw_leg(near, LEGS, SHOE)
    # the jacket, a little loose at the hem, lit from the front where the sun is
    hx, hy = at((hip[0], hip[1] - .4))
    dx, dy = hx - nx, hy - ny
    long = math.hypot(dx, dy)
    for y in range(math.floor(min(ny, hy)) - 5, math.ceil(max(ny, hy)) + 6):
        for x in range(math.floor(min(nx, hx)) - 6, math.ceil(max(nx, hx)) + 7):
            u = ((x - nx) * dx + (y - ny) * dy) / long
            w = ((x - nx) * dy - (y - ny) * dx) / long
            if -.4 <= u <= long + .6 and abs(w) <= (2.9 + .9 * u / long) * (1 if art else .86):
                fig[(x, y)] = JACKET_L if w > 1.7 * s else JACKET_D if w < -2 * s or u > long - .4 else JACKET
    body = dict(fig)
    draw_arm(arm_n, JACKET, SKIN)
    arm = {q for q in fig if fig[q] != body.get(q)} | set(thick([at((neck[0] - .3, neck[1] - 1.6)), at(arm_n[0])],
                                                                0, sleeve))
    for (x, y) in arm:                               # a dark edge lifts the near arm off the jacket
        for q in ((x - 1, y), (x + 1, y), (x, y + 1)):
            if q not in arm and body.get(q) in (JACKET, JACKET_L):
                fig[q] = JACKET_D
    # the head, over the neck, and the scarf wound under the chin
    rows = HEAD[art]
    wide, tall = len(rows[0]), len(rows)
    x0, y0 = round(nx + .8 * s - wide / 2 + .01), round(ny - tall + .6 + .01)
    fig.update({(x0 + i, y0 + tall): SCARF if i < wide - 4 else SCARF_D for i in range(2, wide - 2)})
    for (i, j), c in sprite(rows, HEAD_PAL).items():
        fig[(x0 + i, y0 + j)] = c
        dear[(x0 + i, y0 + j)] = EYES if rows[j][i] in 'emw' else 5
    whole = outlined({(round(x), round(y) - 1): c for (x, y), c in fig.items()}, INK)
    return {q: c for q, c in whole.items() if q[1] < 0}, {(x, y - 1): v for (x, y), v in dear.items()}


def at_frame(timeline, k):
    """The last entry of [(frame, value)] that has begun."""
    return [v for f, v in timeline if f <= k][-1]


STRIDE = ('run1', 'run2', 'run3', 'run4')


def runner_at(plan, k):
    """(column, height above the roof, pose, scarf) in frame k."""
    if CROUCH <= k < LEAP:
        pose = 'crouch'
    elif LEAP <= k < LAND:
        pose = at_frame([(LEAP, 'spring'), (HANG - 2, 'fly'), (REACH, 'reach')], k)
    elif LAND <= k < LAND + 2:
        pose = 'land'
    elif LAND + 2 <= k < LAND + 4 or UP <= k < JOG:
        pose = 'rise'
    elif SLIDE <= k < UP:
        pose = 'slide'
    else:                                            # eight frames a stride, so 40 .. 47 runs on into 0
        pose = STRIDE[(k - (LAND + 4 if LAND < k < SLIDE else JOG)) % FRAMES // 2 % 4]
    rise = at_frame([(0, 0), (LEAP, .35), (12, .8), (HANG, 1), (18, .8), (REACH, .35), (LAND, 0)], k)
    ahead = at_frame([(0, 0), (12, 1), (14, 2), (16, 3), (18, 4), (26, 3), (28, 2), (30, 2), (42, 1), (46, 0)], k)
    tail = ('long' if HANG - 2 <= k < REACH else 'down' if REACH <= k < LAND + 2 else 'low' if SLIDE <= k < UP else
            'ab'[k // 4 % 2])
    return plan.column + ahead, round(plan.leap * rise), pose, tail


# ---- the near houses: {(x along the strip, rows from the walking line, down positive): colour}

WALL, WALL_D, WALL_L = '#FFF0D0', '#E0CED4', '#FFFBEC'
TILE, TILE_L, TILE_D, TILE_S = '#E87848', '#FFB478', '#C85438', '#E06C40'
TEAL, TEAL_L, TEAL_D = '#1CA094', '#2CAC9C', '#147C80'

CAT = ['a....a..',
       'aa..aa..',
       'aaaaaa..',
       'aeaaea..',
       'aaaaaaa.',
       '.aaaaaa.',
       '.aaaaaaa',
       '.aaaaaaa']
PIGEON = ['.ss.....',
          'ysn.....',
          '.nnSSS..',
          '.sSSSSSS',
          '..sSSS..']
POT = ['..ggggg..',
       '.gGGGggg.',
       'gGyGggygg',
       'ggggggggg',
       '.ggyggyg.',
       '...ddd...',
       '.ooooooo.',
       '.oooooOO.',
       '..oooOO..']
POT_S = ['.ggggg.',
         'gGyGggg',
         'ggggygg',
         '..ddd..',
         '.ooooo.',
         '.oooOO.']
TEAPOT = ['.....ww....',
          '...wwwwww..',
          'ww.wwwwwwww',
          '.wwwwwww..w',
          '.wwwwwww.ww',
          '..wwwwwww..',
          '...wwwww...']
TEAPOT_S = ['.....ww....',
            'w..wwwww...',
            'ww.wwwwwww.',
            '.wwwwwww..w',
            '..wwwwwwww.',
            '...wwwww...']


def put(d, x, y, c):
    d[(x % LENGTH, y)] = c


def box(d, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            put(d, x, y, c(x, y) if callable(c) else c)


def near_houses(plan):
    d = {}
    deep = N - plan.top                              # rows from the walking line to the panel's foot
    art = plan.art
    # the terracotta house: a ridge, three courses of tiles, the eaves' shadow, a white wall with shutters
    eaves = 10 if art else 6
    for y in range(deep):
        out = min(y, eaves) // 3
        for x in range(ROOF[0], ROOF[1] + out + 1 if y <= eaves else ROOF[1]):
            course = (y - 2) % 4
            if y < 2:
                c = (TILE_L, '#F89C64')[y]
            elif y < eaves:
                c = (TILE, TILE, TILE_S, TILE_D)[course] if art else (TILE, TILE_S, TILE, TILE_D)[course]
                if course < 3 and (x + 6 * ((y - 2) // 4)) % 12 in (0, 1):
                    c = TILE_S if c == TILE else mix(TILE_S, TILE_D, .3)
            elif y == eaves:
                c = '#B04838'
            elif y == eaves + 1:
                c = WALL_D
            else:
                c = WALL
            put(d, x, y, c)
    for x0 in (18, 36):                              # windows with their shutters open
        box(d, x0, eaves + 2, x0 + 11, deep - 1, TEAL)
        box(d, x0 + 4, eaves + 2, x0 + 7, deep - 1, TEAL_D)
    # the terrace: a coping, a white wall, an arch and an awning
    for y in range(deep):
        for x in range(TERRACE[0], TERRACE[1] + 1):
            c = (WALL_L, WALL_L, '#D8C0C0')[y] if y < 3 else WALL
            if x < TERRACE[0] + 4 and y > 2:
                c = WALL_D
            put(d, x, y, c)
    if art:
        for cx in (103, 141):
            for x in range(cx - 5, cx + 6):
                for y in range(6, deep):
                    if y >= 11 or math.hypot(x - cx, y - 11) <= 5.4:
                        put(d, x, y, TEAL if abs(x - cx) > 2 else TEAL_D)
        box(d, 115, 6, 131, 10, lambda x, y: ('#FFB83C', '#FFF4D8')[121 <= x <= 125] if y < 10 else
            ('#E89430', '#E8D4C0')[121 <= x <= 125])
        box(d, 117, 11, 129, deep - 1, '#B49CB8')
    else:
        box(d, 98, 5, 109, deep - 1, TEAL)
        box(d, 115, 5, 131, deep - 1, lambda x, y: ('#FFB83C', '#FFF4D8')[121 <= x <= 125])
    # the chimney, its cat looking round
    tall = 10 if art else 8
    for y in range(-tall, 0):
        for x in range(CHIMNEY, CHIMNEY + 9):
            c = ('#F89C64' if y < 2 - tall else WALL_D if x < CHIMNEY + 3 else WALL)
            if y >= 2 - tall and x >= CHIMNEY + 9:
                continue
            put(d, x, y, c)
    box(d, CHIMNEY - 1, -tall, CHIMNEY + 9, -tall + 1, TILE)
    # the pigeon loft: a little blue house on legs, two birds on its roof
    w, foot = 13, 4 if art else 3
    high = 14 if art else 10
    for y in range(-high, 0):
        for x in range(LOFT, LOFT + w):
            if y < 3 - high:
                if abs(x - LOFT - w // 2) <= w // 2 - (2 - (y + high)):
                    put(d, x, y, TILE)
            elif y < -foot:
                put(d, x, y, '#64B0C8' if x < LOFT + 3 else '#70BCD0')
            elif x in (LOFT + 1, LOFT + 2, LOFT + w - 3, LOFT + w - 2):
                put(d, x, y, '#B08868')
    box(d, LOFT + w // 2 - 2, 5 - high, LOFT + w // 2 + 2, -foot - 2, '#2C5C84')
    # a lemon tree in a pot
    tree = POT if art else POT_S
    for (i, j), c in sprite(tree, {'g': '#3CA858', 'G': '#50B864', 'y': '#FFE048', 'd': '#8C6040', 'o': TILE,
                                  'O': TILE_D}).items():
        put(d, TREE - 2 + i, j - len(tree), c)
    # the stair house, and the sign that hangs from its bracket
    board = 11 if art else 8
    hut = plan.sign + board + (6 if art else 3)
    for y in range(-hut, 0):
        for x in range(HUT, TERRACE[1] + 1):
            put(d, x, y, (TILE_L, TILE, TILE_D, WALL_D)[y + hut] if y < 4 - hut else '#F6E4D8' if x < HUT + 4 else WALL)
    door = 15 if art else 12
    box(d, HUT + 6, 1 - door, HUT + 12, -1, TEAL)
    box(d, HUT + 7, -door, HUT + 11, -door, TEAL)
    box(d, HUT + 6, 1 - door, HUT + 12, 1 - door, TEAL_D)
    if art:                                          # a little window over the door
        box(d, HUT + 7, -24, HUT + 11, -21, '#6C5C98')
    beam = -plan.sign - board - 2
    box(d, SIGN + 1, beam, HUT - 1, beam, '#3C3468')
    for x in (SIGN + 3, SIGN + 11):
        put(d, x, beam + 1, '#3C3468')
    box(d, SIGN, -plan.sign - board, SIGN + 14, -plan.sign - 1, lambda x, y: '#8C3048' if y in (
        -plan.sign - board, -plan.sign - 1) or x in (SIGN, SIGN + 14) else '#D04C50')
    pot = TEAPOT if art else TEAPOT_S
    for (i, j), c in sprite(pot, {'w': '#FFF8E0'}).items():
        put(d, SIGN + 2 + i, -plan.sign - board + (2 if art else 1) + j, c)
    # the washing across the lane
    line = 3 if art else 2
    for x in range(ROOF[1] + 1, TERRACE[0]):
        u = (x - ROOF[1]) / (TERRACE[0] - ROOF[1])
        put(d, x, line + round(6 * u * (1 - u)), '#8480BC')
    for x0, c, shade, tall in ((61, '#FFFFFF', '#D8D4F0', 6), (75, '#FF9C94', '#E0707C', 5)):
        for x in range(x0, x0 + 9):
            u = (x0 + 4 - ROOF[1]) / (TERRACE[0] - ROOF[1])
            y0 = line + round(6 * u * (1 - u))
            for y in range(y0, y0 + tall + (1 if art else -1)):
                put(d, x, y, shade if x > x0 + 5 else c)
    return {q: c for q, c in d.items() if q[1] < deep}


def cat(plan, k):
    """The cat on the chimney: it watches him come, and looks after him when he has gone by."""
    rows = [r[::-1] for r in CAT] if k < 6 or k > 38 else CAT
    out = sprite(rows, {'a': '#5C5478', 'e': '#FFE048'})
    tall = 10 if plan.art else 8
    return {(CHIMNEY + i, j - 8 - tall): c for (i, j), c in out.items()}


def pigeon(plan, k):
    high = 14 if plan.art else 10
    out = {}
    flip = k > 17                                    # it turns to look after him
    for (i, j), c in sprite(PIGEON, {'s': '#6C70A8', 'n': '#50A090', 'S': '#A8ACD0', 'y': '#F8A040'}).items():
        out[(LOFT + 2 + (7 - i if flip else i), j - 5 - high)] = c
    return out


# ---- the town behind

HAZE = '#FFE8CC'


def houses_behind(plan):
    """MID px of pale houses: roofs, walls, a few windows, a round water tank; below, the lane they stand on."""
    d = {}
    y0 = plan.mid
    for x0, x1, up, roof, wall in ((0, 13, 3, '#F0A07C', '#FCE4D0'), (14, 24, 7, '#FFF0DC', '#F4DCD4'),
                                   (25, 39, 1, '#E89878', '#FFE8D4'), (40, 49, 6, '#F0A880', '#F8DCC8'),
                                   (50, 60, 3, '#FFF0DC', '#F0D8DC'), (61, 71, 5, '#E89C80', '#FCE4D4')):
        for y in range(y0 - up, N):
            for x in range(x0, x1 + 1):
                j = y - y0 + up
                tiled = roof != '#FFF0DC'
                c = roof if j < (4 if tiled else 1) else mix(wall, '#C8A8C0', .35) if j == (4 if tiled else 1) else wall
                if tiled and j == 0:
                    c = mix(roof, '#FFFFFF', .3)
                d[(x, y)] = mix(c, HAZE, .22)
        for x in range(x0 + 3, x1 - 2, 5):
            for y in range(y0 - up + 7, N, 7):
                for q in ((x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1), (x, y + 2), (x + 1, y + 2)):
                    d[q] = '#CCA8B0'
    for x in range(52, 59):                          # a small water tank on a flat roof
        for y in range(y0 - 10, y0 - 3):
            if y > y0 - 5 and x not in (53, 57) or y == y0 - 10 and x in (52, 58):
                continue
            d[(x, y)] = '#C8B4C8' if x > 55 else '#DCCCD8'
    return d


def lane(c, y, plan):
    """What shows between the two near houses: the houses behind, in their shade, and a sunny lane at the foot."""
    j = y - plan.top
    foot = N - 4 if plan.art else N - 2
    if y >= foot:
        return '#FFDC98' if y > foot else '#E8A878'
    return mix(c, '#4C4C9C', min(.8, .36 + (.08 if plan.art else .12) * j))


def still(plan):
    d = {(x, y): stops_colour(SKY[plan.art], y) for x in range(N) for y in range(N)}
    h = plan.far
    if plan.art:
        for x0, x1, y in ((1, 13, 15), (4, 19, 16), (38, 52, 8), (34, 57, 9), (41, 50, 7)):
            for x in range(x0, x1 + 1):
                d[(x, y)] = mix(d[(x, y)], '#FFFFFF', .7)
    for x in range(N):                               # two lines of hills
        a = h - 4 - 3.2 * math.sin(x / 11 + .4) - 1.2 * math.sin(x / 5)
        b = h - 1 - 2.2 * math.sin(x / 8 + 3.4)
        for y in range(N):
            if y >= a:
                d[(x, y)] = mix('#B8C4E0', '#FFE4C8', max(0, min(1, (y - h + 8) / 14)))
            if y >= b:
                d[(x, y)] = mix('#B0C8C4', '#FFE4C0', max(0, min(1, (y - h + 5) / 12)))
    # the dome on its drum, with a plain round lantern
    cx, r = (50, 8) if plan.art else (54, 7)
    y0 = h + 1
    for y in range(N):
        for x in range(N):
            if y <= y0 and math.hypot(x - cx, y - y0) <= r + .3:
                d[(x, y)] = '#8CC8C0' if x > cx + 1 else '#74B0B4' if x > cx - 4 else '#6CA0AC'
            elif y0 < y <= y0 + 9 and abs(x - cx) <= r:
                d[(x, y)] = '#FCE0C4' if x > cx - 4 else '#E4C4C0'
                if y == y0 + 1:
                    d[(x, y)] = '#FFF0D8'
    for y in range(y0 - r - 3, y0 - r):
        for x in range(cx - 1, cx + 2):
            d[(x, y)] = '#E0B8A8' if y > y0 - r - 3 else '#74B0B4'
    for x0, x1, y in ((0, 8, 1), (9, 15, 3), (16, 27, 0), (28, 37, 2), (cx + r + 1, 63, 2)):      # the far roofs
        for x in range(x0, x1 + 1):
            for yy in range(h + y, N):
                d[(x, yy)] = '#F0B898' if yy < h + y + 2 else '#F8DCC8'
    return {q: c for q, c in d.items() if 0 <= q[0] < N and 0 <= q[1] < N}


# ---- the picture

def dust(plan, k):
    """The puff where he lands: it stays behind on the roof as he runs on."""
    out = {}
    n = k - LAND
    if not 0 <= n < 8:
        return out
    size, spread, lift = ((2.2, 9, 0), (3.2, 12, 0), (2.9, 14, 1), (1.8, 16, 2))[n // 2]
    size *= 1 if plan.art else .85
    middle = plan.column + 5 + STEP * LAND
    for dx, dy, r in ((-spread + 2, 0, size), (-spread + 6, -2 - lift, size * .7), (spread, 0, size)):
        cx, cy = middle + dx, -1 - lift + dy * .5
        for y in range(math.floor(cy - r), 0):
            for x in range(math.floor(cx - r), math.ceil(cx + r) + 1):
                if math.hypot(x - cx, y - cy) <= r + .2:
                    out[(x, y)] = '#FFFFFF' if math.hypot(x - cx - .6, y - cy + .8) <= r * .72 else '#D4A8A4'
    return out


def metres(k):
    """How far he has come: up four at a time, held over the loop's join, back to the start as he crouches."""
    return at_frame([(0, 128), (CROUCH, 104), (14, 108), (20, 112), (26, 116), (32, 120), (38, 124), (44, 128)], k)


def compose(plan, k, back, near, mid):
    d = dict(back)
    slide = k // 2 * 3
    for x in range(N):
        for y in range(N):
            c = mid.get(((x + slide) % MID, y))
            wx, j = (x + STEP * k) % LENGTH, y - plan.top
            if c and j >= 0:
                d[(x, y)] = lane(c, y, plan)
            elif c:
                d[(x, y)] = c
            if (wx, j) in near:
                d[(x, y)] = near[(wx, j)]

    def world(px):
        for (x, j), c in px.items():
            q = ((x - STEP * k + 30) % LENGTH - 30, j + plan.top)
            if q in d:
                d[q] = c
    world(cat(plan, k))
    world(pigeon(plan, k))
    col, up, pose, tail = runner_at(plan, k)
    for x in range(col - 7, col + 8):                # his shadow on the roof, not over the lane
        for y in (plan.top, plan.top + 1):
            if ((x + STEP * k) % LENGTH, y - plan.top) in near and abs(x - col) <= 7 - 2 * (y - plan.top) - up // 3:
                if not ROOF[1] < (x + STEP * k) % LENGTH < TERRACE[0]:
                    d[(x, y)] = mix(d[(x, y)], '#7C4478', .38)
    world(dust(plan, k))
    him, dear = runner(plan.art, pose, tail)
    place = {(col + x, plan.top - up + y): (c, dear.get((x, y), 1.5 if c == INK else 2.5))
             for (x, y), c in him.items()}
    d.update({q: c for q, (c, _) in place.items() if q in d})
    still_now = 3 if HANG <= k < 18 else 1
    if plan.art:
        label = outlined(text(f'{metres(k)} M', 3, 3, '#FFFFFF'), '#24508C', diagonal=True)
        d.update(label)
    return d, {q: still_now * v for q, (_, v) in place.items()}


# ---- comfort

def luma(c):
    r, g, b = rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


def calm(frames, worth, step=11.9):
    """Where a pixel would turn lighter, darker and lighter again (or the other way) in three frames running, by
    `step` luma or more each time, one of them takes the colour it has a frame before or after, or a
    neighbour's: the choice that is nearest to its own colour and leaves no speck on its own. worth: for each frame
    {pixel: how dear it is to change} (BEHIND where it is not named), so his eyes and mouth give way last.
    Returns how many were changed."""
    n, held = len(frames), 0

    def bad(seq):
        lum = [luma(c) for c in seq]
        turn = [lum[(k + 1) % n] - lum[k] for k in range(n)]
        return [k for k in range(n) if min(abs(turn[(k + i) % n]) for i in range(3)) >= step
                and turn[k] * turn[(k + 1) % n] < 0 and turn[(k + 1) % n] * turn[(k + 2) % n] < 0]
    for p in frames[0]:
        for _ in range(16):
            seq = [f[p] for f in frames]
            now = bad(seq)
            if not now:
                break
            best = None
            for k in now:
                for a in {(k + to) % n for to in range(4)}:
                    beside = [frames[a].get((p[0] + i, p[1] + j)) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]
                    here = rgb(seq[a])
                    apart = not any((p[0] + i, p[1] + j) in worth[a] for i in (-1, 0, 1) for j in (-1, 0, 1))
                    for c in {seq[(a - 1) % n], seq[(a + 1) % n], *(q for q in beside if q)} - {seq[a]}:
                        left = len(bad(seq[:a] + [c] + seq[a + 1:]))
                        far = sum(abs(i - j) for i, j in zip(here, rgb(c)))
                        kin = sum(sum(abs(i - j) for i, j in zip(rgb(c), rgb(q))) < 60 for q in beside if q)
                        lost = sum(sum(abs(i - j) for i, j in zip(here, rgb(q))) < 60 for q in beside if q)
                        speck = SPECK * (max(0, 3 - kin) + 7 * (kin < 2)) + (900 if apart else 0)
                        score = ((far + 60) * worth[a].get(p, BEHIND) + speck + 12 * lost
                                 + 250 * left), a, c
                        if left < len(now) and (best is None or score < best):
                            best = score
            if best is None:
                break
            frames[best[1]][p] = best[2]
            held += 1
    return held


def all_frames():
    """Both versions' frames, {art: frames}, fitted to one set of colours, then calmed."""
    out, worth = {}, {}
    for art in (False, True):
        plan = Plan(art)
        parts = still(plan), near_houses(plan), houses_behind(plan)
        drawn = [compose(plan, k, *parts) for k in range(FRAMES)]
        out[art], worth[art] = [d for d, _ in drawn], [w for _, w in drawn]
    gk.fit_palette(out[False] + out[True], 236, keep=KEEP)
    for art in out:
        print('art' if art else 'face', 'pixels held back:', calm(out[art], worth[art]))
    return out


def paint(v):
    """Print the frames: what never changes goes into the backdrop, the rest into one layer."""
    frames = FITTED[v.art]
    moving = [dict() for _ in frames]
    for p in frames[0]:
        cs = [f[p] for f in frames]
        v.back.put(*p, C(cs[0]))
        if len(set(cs)) > 1:
            assert v.art or not near_calm(*p), f'{p} changes beside the clock'
            for k, c in enumerate(cs):
                moving[k][p] = c
    v.anim('run', moving, role='light', lit=False)


# ---- sheets to look at

KEYS = (3, 8, 12, 16, 20, 22, 34, 44)


def sheets():
    """The key moments at 8x, every frame at 3x, and the panel at 1x and 2x, as the previews show them."""
    folder = os.path.join(DESIGNS, SLUG)
    shown = {}
    for name, path in (('face', 'preview.gif'), ('art', 'art/preview.gif')):
        with Image.open(os.path.join(folder, path)) as gif:
            shown[name] = [f.convert('RGB').resize((N, N), Image.NEAREST) for f in ImageSequence.Iterator(gif)]
        for out, ims, cols, scale in ((f'zoom-moments-{name}.png', [shown[name][k] for k in KEYS], 4, 8),
                                      (f'frames-{name}.png', shown[name], 8, 3)):
            side = N * scale + 4
            page = Image.new('RGB', (cols * side - 4, math.ceil(len(ims) / cols) * side - 4), (24, 24, 24))
            for i, im in enumerate(ims):
                page.paste(im.resize((N * scale, N * scale), Image.NEAREST), (i % cols * side, i // cols * side))
            page.save(os.path.join(folder, out))
    page = Image.new('RGB', (4 * (2 * N + 12) + 12, 3 * N + 36), (12, 12, 12))
    for i, (name, k) in enumerate((v, k) for v in shown for k in (16, 34)):
        page.paste(shown[name][k], (12 + i * (2 * N + 12), 12))
        page.paste(shown[name][k].resize((2 * N, 2 * N), Image.NEAREST), (12 + i * (2 * N + 12), N + 24))
    page.save(os.path.join(folder, 'panel.png'))


KEEP = {INK, *HEAD_PAL.values(), JACKET, JACKET_L, JACKET_D, LEGS, LEGS_D, SHOE, SHOE_D, SCARF, SCARF_D}

if __name__ == '__main__':
    FITTED = all_frames()
    _, problems, code = gk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, text=TEXT, keep=KEEP,
                                 background={"gradient": [SKY[False][0][1], SKY[False][-1][1]]})
    sheets()
    low = min(contrast(rgb(t), rgb(stops_colour(SKY[False], y))) for t, rows in zip(TEXT, ((5, 16), (17, 25)))
              for y in range(*rows))
    print(f'text on the sky: {low:.2f}:1 at least')
    if low < MIN_TEXT_CONTRAST:
        problems = list(problems) + [f'text contrast {low:.2f}:1']
    gk.finish(problems, code)
