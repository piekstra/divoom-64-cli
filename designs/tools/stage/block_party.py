"""block-party: Block Party, the fifth of Music II: Stage and Street. A brownstone street on a hot late
afternoon: red brick, a brownstone stoop, a tall window full of sky, and gold light slanting down the street.
A big chrome and black boombox of our own design stands on the stoop, and children dance on the pavement: a boy in
a yellow T-shirt and blue shorts, and a girl with a ponytail, in a sky-blue T-shirt and coral shorts.
The art version shows the stoop's iron post and rail, the street beyond with its sky, a red hydrant whose
water arcs over a third child in a green T-shirt, a small rainbow in the water, and four chalk drawings: a sun,
a spiral, a hopscotch grid and a flower.

The story, once a loop: the cones push gently on a slow beat, the boy sways and the girl claps. He steps out,
drops to one hand and kicks his legs up into a freeze, and holds it while the others throw their arms up, the
water rises and its rainbow brightens. Then he comes down, hops back to his place and the bounce returns.

A planted hand or foot never moves: check_planted() holds each where it is. The face keeps the shaded upper
wall behind the clock, with the edge of the door and of a window in its side columns, and leaves out the hydrant,
the rail and two of the chalk drawings."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_kit as sk  # noqa: E402
from stage_kit import C, M, N, INK, lay, line, mix, outlined, put, rect, sprite, stops_colour  # noqa: E402

SLUG = 'block-party'
FRAMES = 48
SPEED = 200
META = {"title": "Block Party", "category": "creative",
        "description": "A boombox on the stoop, chalk on the pavement, and a kid holds a one-handed freeze while the "
                       "others cheer. #music #hiphop #pixelart"}

sk.register_ramps({name: sk.make_ramp(keys) for name, keys in {
    'bp_brick': ['#341826', '#5C2830', '#A04438', '#D8704A', '#FFB878'],
    'bp_stone': ['#2A1620', '#58342E', '#946048', '#D09A6C', '#FFDCA0'],
    'bp_pave':  ['#33293C', '#604E56', '#98806F', '#CCA880', '#F8DCA0'],
    'bp_coral': ['#3A0C28', '#8A2444', '#E8505A', '#FF8C78', '#FFD0B0'],
}.items()})

WALL = [(0, '#4A2230'), (26, '#5C2A32')]             # the shaded brick behind the clock
SKY = [(0, '#3E9CDC'), (14, '#6CBCE8'), (24, '#B4DEE4'), (36, '#FFE6A0')]
GOLD = '#FFD680'
EYE, SMILE = C('#1C0E1C'), C('#FFF4E4')

# ---- where things stand, by version

SOLES = {False: 57, True: 54}                        # the row the soles stand on
BOX = {False: (1, 30), True: (2, 12)}                # the boombox's top left corner
BOX_W, BOX_H = 31, 16
PAVE = {False: 50, True: 47}                         # the first row of the pavement
BREAKER = {False: 36, True: 24}
CLAPPER = {False: 57, True: 7}
JUMPER = 48
HAND = {False: 37, True: 25}                         # where the freeze is planted

# ---- when things happen (frames)

STEP, DROP, KICK, FREEZE, DOWN, LOW, HOP, HOME = 13, 16, 19, 21, 32, 34, 37, 39
# (hips to the right, knees bent by, arms) or a move of its own
BREAK = [(0, (-2, 1, 'sway_l')), (3, (0, 0, 'low')), (5, (2, 1, 'sway_r')), (8, (0, 0, 'low')), (10, (-2, 1, 'sway_l')),
         (STEP, 'step'), (DROP, 'drop'), (KICK, 'kick'), (FREEZE, 'freeze'), (DOWN, 'kick'), (LOW, 'drop'),
         (HOP, 'hop'), (HOME, (0, 1, 'proud')), (43, (2, 1, 'sway_r')), (46, (0, 0, 'low')), (FRAMES, None)]
CLAP = [(0, (1, 1, 'clap')), (3, (0, 0, 'open')), (5, (-1, 1, 'clap')), (8, (0, 0, 'open')), (10, (1, 1, 'clap')),
        (13, (0, 0, 'open')), (16, (0, 1, 'clap')), (FREEZE, (0, 2, 'half')), (FREEZE + 2, (0, 0, 'up')),
        (DOWN + 1, (0, 1, 'half')), (35, (1, 1, 'clap')), (38, (0, 0, 'open')), (40, (-1, 1, 'clap')),
        (43, (0, 0, 'open')), (45, (0, 1, 'clap')), (FRAMES, None)]
# and how far off the ground
JUMP = [(0, (0, 1, 'low', 0)), (3, (0, 3, 'wide', 0)), (5, (0, 0, 'half', 4)), (9, (0, 3, 'wide', 0)),
        (12, (0, 1, 'low', 0)), (18, (0, 3, 'wide', 0)), (FREEZE, (0, 0, 'up', 7)), (27, (0, 3, 'wide', 0)),
        (30, (0, 0, 'up', 0)), (DOWN + 2, (0, 1, 'half', 0)), (37, (0, 1, 'low', 0)), (FRAMES, None)]
BEAT = 6


def push(k):
    """How far the cones are out (0, 1), once in BEAT frames."""
    return 1 if k % BEAT < 3 else 0


# ---- the boombox

def cone(f, cx, cy, out):
    """A round speaker, 11 pixels across: a steel ring, dark rubber, the paper cone and its dust cap."""
    for y in range(-5, 6):
        for x in range(-5, 6):
            d = math.hypot(x, y)
            fall = (y - x) / 7.5                                      # the light comes from the upper right
            if d > 5.45:
                continue
            if d > 4.5:
                p = M('st_chrome', 7.4 - 1.6 * fall)
            elif d > 3.7:
                p = C(INK)
            elif d <= (2.3 if out else 1.5):
                p = M('st_black', 6.6 + 1.2 * out - 1.4 * fall)
            else:
                p = M('st_black', 3.2 + .8 * out + 1.2 * fall)
            put(f, cx + x, cy + y, p)


def boombox(f, art, k):
    x0, y0 = BOX[art]
    x1, y1 = x0 + BOX_W - 1, y0 + BOX_H - 1
    # the aerial, then the handle, a bar on two arms
    for q in line(x0 + 3, y0 - 1, x0 - 1 + (not art), y0 - 9):
        put(f, *q, M('st_chrome', 8.0))
    put(f, x0 - 1 + (not art), y0 - 10, M('st_chrome', 10))
    rect(f, x0 + 4, y0 - 4, x1 - 5, y0 - 1, C(INK))
    rect(f, x0 + 5, y0 - 3, x1 - 6, y0 - 3, M('st_chrome', 8.4))
    for x in (x0 + 5, x1 - 6):
        put(f, x, y0 - 2, M('st_chrome', 6.0))
    rect(f, x0 - 1, y0, x1 + 1, y1 + 1, C(INK))
    rect(f, x0, y0 - 1, x1, y0 - 1, C(INK))
    rect(f, x0, y0, x1, y1, lambda x, y: M('st_chrome', 9.0 if y == y0 else 4.2 if y == y1 or x == x0
                                                 else 8.2 if x == x1 else 6.4 - .1 * (y - y0)))
    # across the top: two knobs and a long tuning scale
    rect(f, x0 + 9, y0 + 1, x1 - 9, y0 + 3, M('st_black', 1.0))
    for x in range(x0 + 10, x1 - 9, 2):
        put(f, x, y0 + 2, C('#F0B048'))
    rect(f, x0 + 17, y0 + 1, x0 + 17, y0 + 3, C('#F0483C'))
    for x in (x0 + 2, x0 + 5, x1 - 6, x1 - 3):
        rect(f, x, y0 + 2, x + 1, y0 + 3, M('st_black', 2.0))
        put(f, x + 1, y0 + 2, M('st_chrome', 9.6))
    # the cassette behind its window, and the keys under it
    cx = x0 + BOX_W // 2
    rect(f, cx - 3, y0 + 5, cx + 3, y0 + 10, C(INK))
    rect(f, cx - 2, y0 + 6, cx + 2, y0 + 9, M('st_cloth_gold', 6.6))
    rect(f, cx - 2, y0 + 8, cx + 2, y0 + 8, M('st_black', 2.2))
    for x in (cx - 2, cx + 2):
        put(f, x, y0 + 8, M('st_cloth_white', 8))
    for i, x in enumerate(range(cx - 3, cx + 4, 2)):
        rect(f, x, y0 + 12, x, y0 + 13, C('#E8483C') if i == 0 else M('st_black', 2.2))
    for x in (x0 + 6, x1 - 6):
        cone(f, x, y0 + 10, push(k))


# ---- the children: a head as a grid, the rest from its joints

HEADS = {
    'boy': ['..hhhhh..',
            '.hHhhHhh.',
            'hhhhHhhHh',
            'hhhhhhhhh',
            'hfffffffh',
            'ffefffeff',
            'Ffmfffmff',
            '.Ffsssff.',
            '..Fffff..'],
    'girl': ['..hhhhh..',
             '.hhHHhhh.',
             'hhhhhhhhh',
             'hhhffhhhh',
             'hhffffffh',
             'hfefffefh',
             '.fmfffmf.',
             '.Ffsssff.',
             '..Fffff..'],
    'third': ['..hhhhh..',
              '.hhhHHhh.',
              'hhhhhhhhh',
              'hhhhhhhhh',
              'hhfhffhfh',
              'ffefffeff',
              'Ffmfffmff',
              '.Ffsssff.',
              '..Fffff..']}


def kid(skin, hair, shirt, shorts, shoe):
    out = {'e': EYE, 's': SMILE, 'm': C('#5A1C28')}
    for (a, b), (ramp, hi, lo) in {'fF': skin, 'hH': hair, 'tT': shirt, 'pP': shorts, 'oO': shoe}.items():
        out[a], out[b] = M(ramp, hi), M(ramp, lo)
    return out


KIDS = {'boy': kid(('st_skin_e', 7.0, 5.0), ('st_hair_black', 2.4, 4.0), ('st_cloth_gold', 7.4, 5.4),
                   ('st_cloth_blue', 4.8, 3.2), ('st_drum', 6.2, 4.4)),
        'girl': kid(('st_skin_c', 7.4, 5.8), ('st_hair_brown', 4.2, 6.2), ('st_cloth_blue', 8.0, 6.2),
                    ('bp_coral', 5.6, 4.0), ('st_cloth_violet', 6.2, 4.4)),
        'third': kid(('st_skin_b', 8.0, 6.2), ('st_hair_black', 2.6, 4.6), ('st_cloth_green', 6.8, 5.0),
                     ('st_cloth_violet', 5.0, 3.6), ('st_cloth_gold', 7.4, 5.2))}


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


# each arm from its shoulder as (elbow, hand), outwards
ARMS = {'down': ((2, 3), (2, 6)), 'bent': ((3, 3), (5, 0)), 'out': ((3, 1), (6, 1)), 'half': ((3, 0), (5, -4)),
        'up': ((2, -4), (3, -9)), 'hip': ((3, 3), (0, 5))}
WAYS = {'sway_l': ('bent', 'down'), 'sway_r': ('down', 'bent'), 'low': ('down', 'down'), 'wide': ('out', 'out'),
        'half': ('half', 'half'), 'up': ('up', 'up'), 'proud': ('hip', 'up')}


def arm(x, y, way, side, g):
    (ex, ey), (hx, hy) = ARMS[way]
    out = thick([(x + side * ex, y + ey), (x + side * hx, y + hy)], g['f' if side > 0 else 'F'], 2.1)
    out.update(thick([(x, y), (x + side * ex * .8, y + ey * .8)], g['t' if side > 0 else 'T'], 2.6))
    return out


def shoe(x, y, side, g):
    """A trainer with a white sole on row y, its heel at x, pointing to `side`."""
    out = {(x + side * i, y): SMILE for i in range(4)}
    out.update({(x + side * i, y - 1): g['o' if side > 0 else 'O'] for i in range(4)})
    out.update({(x + side * i, y - 2): g['o' if side > 0 else 'O'] for i in range(2)})
    return out


def leg(hip, knee, ankle, g, side):
    """Shorts to the knee, then the shin."""
    out = thick([knee, ankle], g['f' if side > 0 else 'F'], 2.1)
    out.update(thick([hip, knee], g['p' if side > 0 else 'P'], 3.4))
    return out


def upright(who, cx, soles, pose, lift=0, feet=(-4, 4)):
    """A child on two feet, facing us. feet: where the ankles are from cx; they stay while the hips move."""
    dx, dip, way = pose
    g = KIDS[who]
    x, hip, floor = cx + dx, soles - 8 + dip - lift, soles - lift
    tuck = 2 if lift > 5 else 0                        # knees up in a high jump
    fig = {}
    if who == 'girl':                                  # the ponytail swings the other way from her hips
        swing = -dx - (1 if way == 'up' else 0)
        top = hip - 15
        fig.update(thick([(x - 4, top + 3), (x - 7 + swing * .5, top + 5), (x - 7 + swing, top + 10)], g['h'], 2.8))
        fig[(x - 5, top + 3)] = fig[(x - 5, top + 2)] = M('bp_coral', 6)
    for side, foot in zip((-1, 1), feet):
        ax = cx + foot
        fl = floor - tuck
        knee = (x + side * (2.5 + dip * .6 + tuck * .7), hip + 3 - (tuck > 0))
        fig.update(leg((x + side * 1.6, hip), knee, (ax - side, fl - 2), g, side))
        fig.update(shoe(ax - side * 1, fl, side, g))
    for j, half in enumerate((3, 4, 4, 3, 3, 3, 3)):
        for i in range(-half, half + 1):
            fig[(x + i, hip - 7 + j)] = g['T' if i <= -half + 1 or j == 6 else 't']
    top = hip - 15
    shoulder = hip - 6
    if way in ('clap', 'open'):
        wide = 1 if way == 'clap' else 5
        for side in (-1, 1):
            fig.update(thick([(x + side * 4, shoulder), (x + side * 6, shoulder + 3)], g['t' if side > 0 else 'T'], 2.6))
            fig.update(thick([(x + side * 6, shoulder + 3), (x + side * wide, shoulder + (1 if way == 'clap' else 0))],
                             g['f' if side > 0 else 'F'], 2.1))
        fig.update(sprite(HEADS[who], g, x - 4, top))
        return fig
    arms = {}
    for side, w in zip((-1, 1), WAYS[way]):
        arms.update(arm(x + side * 4, shoulder, w, side, g))
    fig.update(arms)
    fig.update(sprite(HEADS[who], g, x - 4, top))
    return fig


def torso(a, b, g, w=7.0):
    """A T-shirt from the neck to the waist, at any angle."""
    out = thick([a, b], g['t'], w)
    return {q: (g['T'] if q[0] < (a[0] + b[0]) / 2 - 1.5 else p) for q, p in out.items()}


def turned(who, x, y):
    """The head upside down, its chin on row y."""
    return {(x + i, y + 8 - j): p for (i, j), p in sprite(HEADS[who], KIDS[who]).items()}


def sole(x, y, dx, dy, g, flip=False):
    """A trainer in the air: a toe towards (dx, dy) and a white sole on its far side."""
    n = math.hypot(dx, dy)
    ux, uy = dx / n, dy / n
    out = thick([(x, y), (x + 3 * ux, y + 3 * uy)], g['o'], 2.6)
    far = max(out, key=lambda q: -uy * q[0] + ux * q[1]) if flip else min(out, key=lambda q: -uy * q[0] + ux * q[1])
    side = -uy * far[0] + ux * far[1]
    return {q: SMILE if abs(-uy * q[0] + ux * q[1] - side) < .75 else p for q, p in out.items()}


def breaker(art, k):
    """The boy: swaying, or in one of the moves round his planted hand."""
    pose = sk.pose_at(BREAK, k)[0]
    g, cx, s, hx = KIDS['boy'], BREAKER[art], SOLES[art], HAND[art]
    if not isinstance(pose, str):
        return upright('boy', cx, s, pose)
    if pose == 'hop':
        return upright('boy', cx, s, (0, 0, 'half'), 4)
    if pose == 'step':                                 # his left foot stays, his right foot steps out
        return upright('boy', cx, s, (2, 2, 'wide'), 0, (-4, 8))
    fig = {}
    if pose == 'drop':                                 # on both feet and one hand, low
        fig.update(thick([(hx - 5, s - 10), (hx - 10, s - 11), (hx - 12, s - 16)], g['F'], 2.1))
        fig.update(leg((cx + 5, s - 8), (cx, s - 6), (cx - 3, s - 2), g, -1))
        fig.update(leg((cx + 5, s - 8), (cx + 10, s - 7), (cx + 8, s - 2), g, 1))
        fig.update(shoe(cx - 3, s, -1, g))
        fig.update(shoe(cx + 7, s, 1, g))
        fig.update(torso((hx - 1, s - 11), (cx + 4, s - 10), g))
        fig.update(sprite(HEADS['boy'], g, hx - 9, s - 20))
        fig.update(planted(hx, s, (hx + 1, s - 9), g))
        return fig
    if pose == 'kick':                                 # the hips go up over the hand
        fig.update(leg((hx + 4, s - 19), (hx + 2, s - 23), (hx + 5, s - 26), g, -1))
        fig.update(sole(hx + 6, s - 26, 2, 0, g, True))
        fig.update(leg((hx + 7, s - 18), (hx + 11, s - 19), (hx + 9, s - 22), g, 1))
        fig.update(sole(hx + 9, s - 23, 2, -1, g, True))
        fig.update(torso((hx + 4, s - 13), (hx + 6, s - 17), g))
        over(fig, turned('boy', hx + 2, s - 10))
        over(fig, planted(hx, s, (hx + 1, s - 12), g))
        return fig
    # the freeze: one straight arm, hips over the hand, one leg kicked out and one bent
    fig.update(leg((hx + 1, s - 20), (hx - 4, s - 21), (hx - 9, s - 24), g, -1))
    fig.update(sole(hx - 10, s - 24, -1, -1.4, g))
    fig.update(leg((hx + 5, s - 20), (hx + 10, s - 22), (hx + 6, s - 26), g, 1))
    fig.update(sole(hx + 5, s - 27, -3, 0, g))
    fig.update(torso((hx + 5, s - 14), (hx + 3, s - 18), g))
    fig.update(thick([(hx + 10, s - 14), (hx + 11, s - 18)], g['f'], 2.1))
    fig.update(thick([(hx + 7, s - 14), (hx + 10, s - 14)], g['t'], 2.6))
    over(fig, turned('boy', hx + 2, s - 10))
    over(fig, planted(hx, s, (hx + 1, s - 12), g))
    return fig


def over(fig, part):
    """Lay a part on a figure, with an ink edge where it crosses what is already there."""
    fig.update({q: p for q, p in outlined(part).items() if q in part or q in fig})


def planted(hx, s, shoulder, g):
    """The arm he stands on: its hand flat on row s, the same in every move, and its sleeve at the top."""
    x, y = shoulder
    out = thick([(hx, s - 1), (x, y)], g['f'], 2.1)
    out = {q: p for q, p in out.items() if q[1] < s}
    out.update({q: g['t'] for q in out if q[1] <= y + 3})
    out.update({(hx + i, s): g['f'] for i in (-1, 0, 1)})
    return out


def check_planted():
    """In each version, the soles on the ground in one frame are there in the next, or have left it."""
    bad = []
    for art in (False, True):
        for name, draw in PEOPLE(art):
            rows = [{x for (x, y) in draw(k) if y == SOLES[art]} for k in range(FRAMES)]
            for k in range(FRAMES):
                a, b = rows[k], rows[(k + 1) % FRAMES]
                for run in runs(a):
                    near = [r for r in runs(b) if r & run]
                    if any(r != run for r in near):
                        bad.append((name, art, k))
    print('planted:', bad or 'no hand or foot slides')
    return bad


def runs(xs):
    out = []
    for x in sorted(xs):
        if out and x - 1 in out[-1]:
            out[-1].add(x)
        else:
            out.append({x})
    return out


def clapper(art, k):
    return upright('girl', CLAPPER[art], SOLES[art], sk.pose_at(CLAP, k)[0])


def jumper(k):
    dx, dip, way, lift = sk.pose_at(JUMP, k)[0]
    return upright('third', JUMPER, SOLES[True], (dx, dip, way), lift)


def PEOPLE(art):
    out = [('clapper', lambda k: clapper(art, k)), ('breaker', lambda k: breaker(art, k))]
    return ([('jumper', jumper)] if art else []) + out


# ---- the street

def bricks(x, y, step):
    """Brick courses: each 3 rows high, the joints a little darker."""
    course = y // 3
    joint = y % 3 == 2 or (x + 4 * (course % 2)) % 8 == 7
    return step - (.45 if joint else -.12 * ((x // 8 + course * 3) % 3 - 1))


def window(f, x0, y0, x1, y1):
    """A tall sash window in a stone surround, full of sky: one rail across, and nothing down."""
    rect(f, x0 - 2, y0 - 3, x1 + 2, y0 - 1, M('bp_stone', 5.0))
    rect(f, x0 - 1, y0, x1 + 1, y1, M('bp_stone', 3.0))
    rect(f, x0, y0, x1, y1, lambda x, y: C(mix('#2E6EA4', '#86C6E4', min(
        1, (y - y0) / (y1 - y0) + (.25 if (x + y) % 14 < 4 else 0)))))
    mid = (y0 + y1) // 2
    rect(f, x0, mid, x1, mid, M('bp_stone', 6.2))
    rect(f, x0 - 2, y1 + 1, x1 + 2, y1 + 2, M('bp_stone', 6.4))


def stoop(f, x1, rows, foot):
    """Steps down from row rows[0]: each a lit tread and a shaded riser, the lower ones wider."""
    for i, y in enumerate(rows):
        x = x1 + 2 * i
        below = rows[i + 1] - 1 if i + 1 < len(rows) else foot
        rect(f, 0, y, x, y, M('bp_stone', 8.6))
        rect(f, 0, y + 1, x, below, M('bp_stone', 4.4))
        rect(f, 0, y + 1, x, y + 1, M('bp_stone', 3.2))
        rect(f, x, y + 1, x, below, M('bp_stone', 6.2))
        for j in range(y, below + 1):
            put(f, x + 1, j, C(INK))


def rail(f):
    """The stoop's iron handrail: a round-topped post at the foot of the steps and one bar sloping up from it."""
    for x, y in line(29, 26, 33, 32):
        put(f, x, y - 1, C(INK))
        put(f, x, y, C('#7C7C9C'))
        put(f, x, y + 1, C(INK))
    rect(f, 32, 30, 36, 34, C(INK))
    rect(f, 33, 31, 35, 33, C('#5C5C7C'))
    put(f, 35, 31, C('#C4C4DC'))
    rect(f, 33, 35, 35, 48, C(INK))
    rect(f, 34, 35, 34, 47, C('#7C7C9C'))


CHALK = {'w': C('#FFF6E0'), 'y': C('#FFE070'), 'p': C('#FFA4BC'), 'b': C('#A0E0F8'), 'g': C('#B4E89C')}
SUN = ['y..y..y', '..yyy..', '.y...y.', 'yy...yy', '.y...y.', '..yyy..', 'y..y..y']
FLOWER = ['..pp.pp..', '.p..p..p.', '..p.y.p..', '.p..p..p.', '..pp.pp..', '....g.gg.', '.gg.ggg..', '...gg....']
SPIRAL = ['..bbbbb..', '.b.....b.', 'b..bbb..b', 'b.b...b.b', 'b.b.bb..b', 'b..b...b.', '.b..bbb..', '..b......']


def hopscotch(f, x0, y0):
    """A hopscotch grid lying on the pavement: squares in ones and twos, rubbed in with coloured chalk."""
    tints = iter(('#FFA4BC', '#FFE070', '#A0E0F8', '#B4E89C', '#FFA4BC', '#FFE070', '#A0E0F8'))
    for n, pair in enumerate((False, True, False, True, False)):
        x = x0 + 5 * n
        for ya, yb in (((0, 3), (3, 6)) if pair else ((1, 5),)):
            tint = next(tints)
            for y in range(y0 + ya, y0 + yb + 1):
                for q in range(x, x + 6):
                    edge = q in (x, x + 5) or y in (y0 + ya, y0 + yb)
                    if edge or f[(q, y)] != CHALK['w']:
                        put(f, q, y, CHALK['w'] if edge else C(mix('#8C7A7C', tint, .45)))


def shaft(x, y):
    """Where the low sun falls between the houses: 0..1, slanting down from the right."""
    u = (x * .5 + y) % 40
    return 1.0 if 22 <= u < 34 else .5 if 20 <= u < 36 else 0.0


def street_art(f):
    """Sky, and the row of houses going away down the street, hazier and more golden with distance."""
    for y in range(N):
        for x in range(N):
            put(f, x, y, C(stops_colour(SKY, y)))
    houses = [(36, 46, '#B4503E'), (47, 53, '#C87858'), (54, 58, '#DC9C70'), (59, 61, '#ECBC88')]
    for x0, x1, c in houses:
        for x in range(x0, x1 + 1):
            top = round(9 + (x0 - 36) * 1.2)
            rect(f, x, top, x, 46, C(mix(c, '#FFDC9C', .12)))
            put(f, x, top, C(mix(c, '#FFF0C8', .55)))
            put(f, x, top + 1, C(mix(c, '#5A2830', .4)))
        w = max(1, (x1 - x0) // 4)
        gap = (x1 - x0 + 1 - 2 * w) // 3 or 1
        for n in range(2):
            wx = x0 + 1 + gap * (n + 1) - 1 + n * w
            if x1 - x0 < 4 and n:
                continue
            for y in range(round(9 + (x0 - 36) * 1.2) + 4, 42, 8 - houses.index((x0, x1, c))):
                rect(f, wx, y, wx + w - 1, y + 3 - (x0 > 50), C(mix(c, '#4A3048', .5)))
    rect(f, 36, 44, N - 1, 46, C('#8C6C6C'))


def setting(art):
    f = {}
    if art:
        street_art(f)
    edge = 41 if art else N - 1
    for y in range(PAVE[art]):
        for x in range(edge + 1):
            if art:
                put(f, x, y, M('bp_brick', bricks(x, y, 4.2 + 1.4 * shaft(x, y))))
            elif y + x * .16 < 37:                     # the shade of the houses opposite, flat behind the clock
                joint = y % 3 == 2 or (x + 4 * (y // 3 % 2)) % 8 == 7
                put(f, x, y, C(mix(stops_colour(WALL, y), '#2C1424', .10 if joint else 0)))
            else:
                put(f, x, y, M('bp_brick', bricks(x, y, 6.0)))
    if art:
        rect(f, 42, 0, 42, PAVE[art] - 1, C('#4A2230'))
        rect(f, 0, 0, 43, 1, M('bp_stone', 6.6))
        rect(f, 0, 2, 43, 2, M('bp_stone', 2.2))
        window(f, 35, 8, 39, 25)
        # the doorway behind the boombox
        rect(f, 6, 5, 28, 28, M('bp_stone', 4.8))
        rect(f, 6, 5, 28, 5, M('bp_stone', 7.2))
        rect(f, 9, 8, 25, 28, M('st_cloth_teal', 2.6))
    else:
        rect(f, 0, 3, 8, PAVE[art], C('#6E3C34'))
        rect(f, 0, 3, 8, 3, C('#8A5040'))
        rect(f, 0, 6, 5, PAVE[art], C('#123C46'))
        rect(f, 5, 6, 5, PAVE[art], C('#1C5560'))
        window(f, 58, 7, 64, 23)
    for y in range(PAVE[art], N):
        for x in range(N):
            put(f, x, y, M('bp_pave', 3.7 + 1.8 * (shaft(x, y) if art else shaft(x + 18, y))))
    rect(f, 0, PAVE[art], N - 1, PAVE[art], M('bp_pave', 2.6))
    if art:
        stoop(f, 31, (29, 34, 39, 44), 48)
        rail(f)
        lay(f, sprite(SUN, CHALK, 1, 56), sprite(SPIRAL, CHALK, 12, 56), sprite(FLOWER, CHALK, 53, 56))
        hopscotch(f, 24, 56)
    else:
        stoop(f, 33, (47, 51), 54)
        lay(f, sprite(SUN, CHALK, 3, 56), sprite(SPIRAL, CHALK, 15, 56))
    return f


# ---- the hydrant, its water and the rainbow (art only)

HYDRANT = ['...yy...',
           '..rrrr..',
           '.rrrrrr.',
           '.RRRRRR.',
           '..Rrrr..',
           'wRRrrrrr',
           'wRRrrrrr',
           '..Rrrr..',
           '..Rrrr..',
           '..Rrrr..',
           '.RRRRRR.',
           '.Rrrrrr.']
HX, HY = 56, 41


def rise(k):
    return sk.swell(k, KICK, FREEZE + 4, DOWN - 1, DOWN + 6)


def arc_points(k):
    """The middle of the water: up from the nozzle, over in a round arch, and down to the ground, as
    (x, y, how far along 0..1), and the top row of the arch."""
    top = 18 - round(4 * rise(k))
    mid, rx, ry = 46.75, 9.25, 12.0
    pts = [(56.0, y) for y in range(46, top + 12, -1)]
    pts += [(mid + rx * math.cos(math.pi * i / 48), top + ry - ry * math.sin(math.pi * i / 48)) for i in range(49)]
    pts += [(37.5, y) for y in range(top + 13, 53)]
    return [(x, y, i / (len(pts) - 1)) for i, (x, y) in enumerate(pts)], top


RAINBOW = ['#FF6458', '#FFD048', '#6CD874', '#9C78E8']


def water(f, k):
    """The spray as one soft shape with slow bands running along it, and the rainbow along its inner side."""
    pts, top = arc_points(k)
    bright = .45 + .5 * rise(k)
    for y in range(8, 56):
        for x in range(34, 59):
            d, u = min((math.hypot(x - a, y - b), t) for a, b, t in pts)
            bow = 7.4 - math.hypot(x - 46.75, y - top - 11)
            if d <= 1.0 + 1.1 * u:
                band = .5 + .5 * math.sin(2 * math.pi * (2.5 * u - 4 * k / FRAMES))
                put(f, x, y, C(stops_colour([(0, '#8CD0F0'), (.5, '#C4ECFA'), (1, '#FFFFFF')], round(band * 3) / 3)))
            elif 0 <= bow < len(RAINBOW) and y < top + 13:
                fade = min(1, (top + 13 - y) / 5)                     # it thins out towards its feet
                here = f[(x, y)]
                here = here[1] if here[0] == 'c' else sk.shade(here[1], here[2])
                put(f, x, y, C(mix(here, RAINBOW[int(bow)], round(bright * fade * 8) / 8)))


def puddle(f, k):
    for y in range(50, 56):
        for x in range(34, 58):
            d = math.hypot((x - 44) / 11, (y - 53) / 2.6)
            if d < 1:
                put(f, x, y, C('#7CB8D4' if d < .8 else '#A8D8E4'))


def foam(f, k):
    """The soft mound where the water lands, a little higher while the spray is up."""
    tall = 3.4 + 1.2 * round(3 * rise(k)) / 3
    for y in range(44, 55):
        for x in range(32, 44):
            d = math.hypot((x - 37.5) / 4.6, (y - 54) / tall)
            if d < 1:
                put(f, x, y, C('#FFFFFF' if d < .55 else '#CDEFFA'))


# ---- a frame

def shadow(f, cx, s, half):
    for y, less in ((s, 1), (s + 1, 0)):
        for x in range(cx - half + less, cx + half + 1 - less):
            if y >= 0:
                put(f, x, y, M('bp_pave', 1.6))


def frames(art):
    still = setting(art)
    out = []
    for k in range(FRAMES):
        f = dict(still)
        boombox(f, art, k)
        if art:
            puddle(f, k)
            water(f, k)
            foam(f, k)
            lay(f, outlined(sprite(HYDRANT, {'r': M('st_drum', 6.2), 'R': M('st_drum', 4.2), 'y': M('st_brass', 7),
                                             'w': M('st_chrome', 7)}, HX, HY)))
            shadow(f, JUMPER, SOLES[art], 6)
        shadow(f, CLAPPER[art], SOLES[art], 7)
        move = sk.pose_at(BREAK, k)[0]
        shadow(f, HAND[art] + 3 if move in ('kick', 'freeze') else BREAKER[art] + (2 if move in ('step', 'drop') else 0),
               SOLES[art], 8 if move in ('kick', 'freeze', 'step', 'drop') else 7)
        for _, draw in PEOPLE(art):
            lay(f, outlined(sk.rim(draw(k), (1, 0), 1.4)))
        out.append(sk.render(f, [], k))
    return out


KEEP = {INK}


def paint(v):
    sk.press(v, FITTED[v.art])


if __name__ == '__main__':
    SLIDES = check_planted()
    FITTED = sk.settle({art: frames(art) for art in (False, True)}, KEEP)
    _, problems, code = sk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=KEEP, skies={'the shaded wall': WALL})
    for version in ('face', 'art'):
        sk.key_frames(SLUG, (0, 3, STEP + 1, DROP + 1, KICK, FREEZE + 4, LOW + 1, HOP, HOME), version, cols=5)
        sk.every_frame(SLUG, version)
    sk.panel_view(SLUG, (0, FREEZE + 4))
    sk.finish(problems + [f'a hand or foot slides: {b}' for b in SLIDES], code)
