"""block-party: Block Party, the fifth of Music II: Stage and Street. A brownstone street on a hot late
afternoon: red brick, a brownstone stoop and gold light slanting across the pavement. A big chrome and black
boombox of our own design stands on the stoop, with a boy in a yellow T-shirt and blue shorts, and a girl with a
ponytail, in a sky-blue T-shirt and coral shorts. In the art version she dances on the top step beside the
boombox, and a third child, in a green T-shirt, plays in front of the water thrown out by a red hydrant. There
are chalk drawings on the pavement: a sun, and a spiral (face) or a hopscotch grid (art).

The story, once a loop: the cones push gently on a slow beat, the boy sways and the girl claps. He steps out,
drops to one hand and swings his legs up into a freeze, a level body on one straight arm with the legs in a V,
and holds it while the others throw their arms up, the water rises and the rainbow in its mist brightens. Then
he comes down, hops back to his place and the bounce returns.

A planted hand or foot never moves: check_planted() holds each where it is. Nothing touches the freeze: there is
plain wall, step or pavement all round it. The face keeps the shaded upper wall behind the clock, with the edge
of the door and of a window in its side columns, and leaves the hydrant out."""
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
EYE, RUBBER = C('#1C0E1C'), C('#FFF4E4')

# ---- where things stand, by version

SOLES = {False: 57, True: 54}                        # the row the soles stand on
BOX = {False: (0, 30), True: (1, 8)}                 # the boombox's top left corner
BOX_W, BOX_H = 27, 16
PAVE = {False: 50, True: 47}                         # the first row of the pavement
BREAKER = {False: 36, True: 13}
CLAPPER = {False: (56, 57), True: (35, 26)}         # and the row she stands on: in the art, the top step
JUMPER = 48
HAND = {False: 37, True: 14}                         # where the freeze is planted

# ---- when things happen (frames)

STEP, DROP, KICK, FREEZE, DOWN, LOW, HOP, HOME = 13, 16, 19, 21, 32, 34, 37, 39
# (hips to the right, knees bent by, arms) or a move of its own
BREAK = [(0, (-2, 1, 'sway_l')), (3, (0, 0, 'low')), (5, (2, 1, 'sway_r')), (8, (0, 0, 'low')), (10, (-2, 1, 'sway_l')),
         (STEP, 'step'), (DROP, 'drop'), (KICK, 'kick'), (FREEZE, 'freeze'), (DOWN, 'kick'), (LOW, 'drop'),
         (HOP, 'hop'), (HOME, (0, 1, 'proud')), (43, (2, 1, 'sway_r')), (46, (0, 0, 'low')), (FRAMES, None)]
CLAP = [(0, (0, 1, 'clap')), (3, (-1, 0, 'open')), (5, (-2, 1, 'clap')), (8, (-1, 0, 'open')), (10, (0, 1, 'clap')),
        (13, (0, 0, 'open')), (16, (0, 1, 'clap')), (FREEZE, (0, 1, 'up')), (FREEZE + 2, (0, 0, 'up')),
        (DOWN + 1, (0, 1, 'up')), (35, (0, 1, 'clap')), (38, (-1, 0, 'open')), (40, (-2, 1, 'clap')),
        (43, (-1, 0, 'open')), (45, (0, 1, 'clap')), (FRAMES, None)]
# and how far off the ground
JUMP = [(0, (0, 1, 'low', 0)), (3, (0, 3, 'low', 0)), (5, (0, 0, 'half', 4)), (9, (0, 3, 'low', 0)),
        (12, (0, 1, 'low', 0)), (18, (0, 3, 'low', 0)), (FREEZE, (0, 0, 'up', 5)), (27, (0, 3, 'low', 0)),
        (30, (0, 0, 'up', 0)), (DOWN + 2, (0, 1, 'half', 0)), (37, (0, 1, 'low', 0)), (FRAMES, None)]
BEAT = 6


def push(k):
    """How far the cones are out (0, 1), once in BEAT frames."""
    return 1 if k % BEAT < 3 else 0


# ---- the boombox

def cone(f, cx, cy, out):
    """A round speaker, 9 pixels across: a steel ring, dark rubber, the paper cone and its dust cap."""
    for y in range(-4, 5):
        for x in range(-4, 5):
            d = math.hypot(x, y)
            fall = (y - x) / 6.0                                      # the light comes from the upper right
            if d > 4.5:
                continue
            if d > 3.65:
                p = M('st_chrome', 7.4 - 1.6 * fall)
            elif d > 2.9:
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
    for q in line(x0 + 3, y0 - 1, x0, y0 - 8):
        put(f, *q, M('st_chrome', 8.0))
    put(f, x0, y0 - 9, M('st_chrome', 10))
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
    rect(f, x0 + 14, y0 + 1, x0 + 14, y0 + 3, C('#F0483C'))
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
    for x in (x0 + 5, x1 - 5):
        cone(f, x, y0 + 10, push(k))


# ---- the children: a head as a grid, the rest from its joints

HEADS = {
    'boy': ['..hHhHh..',
            '.hhhhhHH.',
            'hHhhHhhhH',
            'hhhhhhHhh',
            'hfffffffh',
            'ffefffeff',
            'Ffcfffcff',
            '.Ffmmmff.',
            '..Fffff..'],
    'girl': ['..hhHHh..',
             '.hhHHHHh.',
             'hhhhhhhHh',
             'hhhffhhhh',
             'hhffffffh',
             'hfefffefh',
             '.fcfffcf.',
             '.Ffmmmff.',
             '..Fffff..'],
    'third': ['..hhHHh..',
              '.hhhHHHh.',
              'hhhhhhhHh',
              'hhhhhhhhh',
              'hhfhffhfh',
              'ffefffeff',
              'Ffcfffcff',
              '.Ffmmmff.',
              '..Fffff..']}
# the boy's head in the freeze, its crown to the right, as it would look the right way up
LEVEL = ['..hHhHh..',
         '.hhhhhhH.',
         'hHhhHhhhh',
         'hfffffffh',
         'ffefffeff',
         'Ffcfffcff',
         '.Ffmmmff.',
         '..Fffff..']


def kid(skin, hair, shirt, shorts, shoe, lips, corner):
    out = {'e': EYE, 'm': C(lips), 'c': C(corner)}
    for (a, b), (ramp, hi, lo) in {'fF': skin, 'hH': hair, 'tT': shirt, 'pP': shorts, 'oO': shoe}.items():
        out[a], out[b] = M(ramp, hi), M(ramp, lo)
    return out


KIDS = {'boy': kid(('st_skin_d', 7.2, 5.4), ('st_hair_black', 3.2, 5.4), ('st_cloth_gold', 7.4, 5.4),
                   ('st_cloth_blue', 4.8, 3.2), ('st_drum', 6.2, 4.4), '#84382E', '#9A5036'),
        'girl': kid(('st_skin_c', 7.6, 6.0), ('st_hair_brown', 4.2, 6.2), ('st_cloth_blue', 8.0, 6.2),
                    ('bp_coral', 5.6, 4.0), ('st_cloth_violet', 6.2, 4.4), '#A04838', '#BC6846'),
        'third': kid(('st_skin_b', 8.0, 6.2), ('st_hair_black', 3.0, 5.6), ('st_cloth_green', 6.8, 5.0),
                     ('st_cloth_violet', 5.0, 3.6), ('st_cloth_gold', 7.4, 5.2), '#BC5C48', '#D4805E')}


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
        'up': ((1, -4), (1, -9)), 'hip': ((3, 3), (0, 5))}
WAYS = {'sway_l': ('bent', 'down'), 'sway_r': ('down', 'bent'), 'low': ('down', 'down'), 'wide': ('out', 'out'),
        'half': ('half', 'half'), 'up': ('up', 'up'), 'proud': ('hip', 'up')}


def arm(x, y, way, side, g):
    (ex, ey), (hx, hy) = ARMS[way]
    out = thick([(x + side * ex, y + ey), (x + side * hx, y + hy)], g['f' if side > 0 else 'F'], 2.1)
    out.update(thick([(x, y), (x + side * ex * .8, y + ey * .8)], g['t' if side > 0 else 'T'], 2.6))
    return out


def shoe(x, y, side, g):
    """A trainer with a white sole on row y, its heel at x, pointing to `side`."""
    out = {(x + side * i, y): RUBBER for i in range(4)}
    out.update({(x + side * i, y - 1): g['o' if side > 0 else 'O'] for i in range(4)})
    out.update({(x + side * i, y - 2): g['o' if side > 0 else 'O'] for i in range(2)})
    return out


def leg(hip, knee, ankle, g, side):
    """Shorts to the knee, then the shin."""
    out = thick([knee, ankle], g['f' if side > 0 else 'F'], 2.1)
    out.update(thick([hip, knee], g['p' if side > 0 else 'P'], 3.4))
    return out


def upright(who, cx, soles, pose, lift=0, feet=(-4, 4), tail=-1):
    """A child on two feet, facing us. feet: where the ankles are from cx; they stay while the hips move.
    tail: the side a ponytail hangs on."""
    dx, dip, way = pose
    g = KIDS[who]
    x, hip, floor = cx + dx, soles - 8 + dip - lift, soles - lift
    tuck = 2 if lift > 4 else 0                        # knees up in a high jump
    fig = {}
    if who == 'girl':                                  # the ponytail swings the other way from her hips
        top, swing = hip - 15, (dx < 0) - (dx > 0)
        hair = [(x + tail * 4, top + 3), (x + tail * 5, top + 6), (x + tail * 5.4 + swing * .6, top + 11)]
        fig.update(thick(hair, g['h'], 2.6))
        fig[(x + tail * 5, top + 3)] = fig[(x + tail * 5, top + 2)] = M('bp_coral', 6)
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
            fig.update(thick([(x + side * 4, shoulder), (x + side * 5, shoulder + 3)], g['t' if side > 0 else 'T'], 2.6))
            fig.update(thick([(x + side * 5, shoulder + 3), (x + side * wide, shoulder + (1 if way == 'clap' else 0))],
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


def sideways(x, y):
    """The boy's head on its side, crown to the right, from its top left corner."""
    return {(x + 7 - j, y + i): p for (i, j), p in sprite(LEVEL, KIDS['boy']).items()}


def sole(x, y, dx, dy, g, flip=False):
    """A trainer in the air: a toe towards (dx, dy) and a white sole on its far side."""
    n = math.hypot(dx, dy)
    ux, uy = dx / n, dy / n
    out = thick([(x, y), (x + 3 * ux, y + 3 * uy)], g['o'], 2.6)
    far = max(out, key=lambda q: -uy * q[0] + ux * q[1]) if flip else min(out, key=lambda q: -uy * q[0] + ux * q[1])
    side = -uy * far[0] + ux * far[1]
    return {q: RUBBER if abs(-uy * q[0] + ux * q[1] - side) < .75 else p for q, p in out.items()}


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
    # the freeze: one straight arm under a level body, and two legs in a V; the kick is the same with the legs tucked
    if pose == 'kick':
        fig.update(leg((hx - 4, s - 15), (hx - 3, s - 19), (hx - 6, s - 21), g, -1))
        fig.update(sole(hx - 7, s - 23, 2, 0, g, True))
        fig.update(leg((hx - 5, s - 15), (hx - 1, s - 19), (hx + 1, s - 21), g, 1))
        fig.update(sole(hx + 1, s - 23, 1, 0, g, True))
    else:
        fig.update(leg((hx - 4, s - 15), (hx - 5, s - 20), (hx - 6, s - 24), g, -1))
        fig.update(sole(hx - 6, s - 26, 1, 0, g, True))
        fig.update(leg((hx - 4, s - 15), (hx + 1, s - 19), (hx + 5, s - 22), g, 1))
        fig.update(sole(hx + 5, s - 25, 1, 1, g, True))
    fig.update(torso((hx, s - 13), (hx - 4, s - 13), g, 6.4))
    over(fig, planted(hx, s, (hx, s - 11), g))
    over(fig, sideways(hx + 2, s - 18))
    return fig


def over(fig, part):
    """Lay a part on a figure, with an ink edge where it crosses what is already there."""
    fig.update({q: p for q, p in outlined(part).items() if q in part or q in fig})


def planted(hx, s, shoulder, g):
    """The arm he stands on: its hand flat on row s, the same in every move, and its sleeve at the top."""
    x, y = shoulder
    out = {(hx + i, s): g['f'] for i in (-1, 0, 1)}
    for row in range(y, s):
        at = hx + round((x - hx) * (s - row) / (s - y))
        out.update({(at + i, row): g['t' if row <= y + 3 else 'F' if i < 0 else 'f'] for i in (-1, 0)})
    return out


def check_planted():
    """In each version, the soles on the ground in one frame are there in the next, or have left it."""
    bad = []
    for art in (False, True):
        for name, draw in PEOPLE(art):
            floor = CLAPPER[art][1] if name == 'clapper' else SOLES[art]
            rows = [{x for (x, y) in draw(k) if y == floor} for k in range(FRAMES)]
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
    cx, s = CLAPPER[art]
    return upright('girl', cx, s, sk.pose_at(CLAP, k)[0], tail=1)


def jumper(k):
    dx, dip, way, lift = sk.pose_at(JUMP, k)[0]
    return upright('third', JUMPER, SOLES[True], (dx, dip, way), lift)


def PEOPLE(art):
    """Everyone in the picture, from back to front: (name, the cells in frame k)."""
    out = [('clapper', lambda k: clapper(art, k)), ('breaker', lambda k: breaker(art, k))]
    return out + ([('jumper', jumper)] if art else [])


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


def stoop(f, x1, rows, foot, shade=0.0, out=2):
    """Steps down from row rows[0]: each a lit tread and a shaded riser, the lower ones wider."""
    for i, y in enumerate(rows):
        x = x1 + out * i
        below = rows[i + 1] - 1 if i + 1 < len(rows) else foot
        rect(f, 0, y, x, y, M('bp_stone', 8.6 - 1.4 * shade))
        rect(f, 0, y + 1, x, below, M('bp_stone', 4.4 - shade))
        rect(f, 0, y + 1, x, y + 1, M('bp_stone', 3.2 - shade / 2))
        rect(f, x, y + 1, x, below, M('bp_stone', 6.2 - shade))
        for j in range(y, below + 1):
            put(f, x + 1, j, C(INK))


CHALK = {'w': C('#FFF6E0'), 'y': C('#FFE070'), 'p': C('#FFA4BC'), 'b': C('#A0E0F8'), 'g': C('#B4E89C')}
SUN = ['y..y..y', '..yyy..', '.y...y.', 'yy...yy', '.y...y.', '..yyy..', 'y..y..y']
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
    """Sky, and two plain houses going away down the street, hazier with distance."""
    for y in range(N):
        for x in range(N):
            put(f, x, y, C(stops_colour(SKY, y)))
    for x0, x1, top, c in ((47, 54, 17, '#7C4040'), (55, N - 1, 27, '#9C6454')):
        rect(f, x0, top, x1, 46, C(c))
        rect(f, x0, top, x1, top, C(mix(c, '#FFE0B0', .3)))
    rect(f, 47, 44, N - 1, 46, C('#6C5258'))


def setting(art):
    f = {}
    if art:
        street_art(f)
    edge = 46 if art else N - 1
    for y in range(PAVE[art]):
        for x in range(edge + 1):
            if art:
                put(f, x, y, M('bp_brick', bricks(x, y, 3.3 + .7 * shaft(x, y))))
            elif y + x * .16 < 37:                     # the shade of the houses opposite, flat behind the clock
                joint = y % 3 == 2 or (x + 4 * (y // 3 % 2)) % 8 == 7
                put(f, x, y, C(mix(stops_colour(WALL, y), '#2C1424', .10 if joint else 0)))
            else:
                put(f, x, y, M('bp_brick', bricks(x, y, 6.0)))
    if art:
        rect(f, 47, 0, 47, PAVE[art] - 1, C('#4A2230'))
        rect(f, 0, 0, 48, 1, M('bp_stone', 5.4))
        rect(f, 0, 2, 48, 2, M('bp_stone', 1.8))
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
        stoop(f, 46, (26, 33, 40), 46, 2.2, 0)
        lay(f, sprite(SUN, CHALK, 4, 56))
        hopscotch(f, 26, 56)
    else:
        stoop(f, 27, (47, 51), 54)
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


RAINBOW = ['#FF8070', '#FFD868', '#84DC90', '#9C94EC']


def curve(u, peak, start, end):
    """A thrown line of water from start to end, `peak` rows above the line between them, highest near the middle."""
    return start[0] + (end[0] - start[0]) * u, start[1] + (end[1] - start[1]) * u - peak * (1 - abs(2 * u - 1) ** 2.4)


def water(f, k):
    """The spray thrown sideways from the hydrant: one soft fan, narrow at the nozzle and wide where it falls, with
    slow bands moving along it; a pale mist at its end, with a short piece of rainbow in it."""
    up = round(3 * rise(k))
    jets = [((27.5 + 3.5 * n, 52 + min(n, 2)), 21 - 4 * n + up * (1 - .1 * n)) for n in range(5)]
    veil, streams = {}, {}
    for i in range(241):
        u = i / 240
        row = [curve(u, peak, (56, 45 + n * .6), end) for n, (end, peak) in enumerate(jets)]
        for (xa, ya), (xb, yb) in zip(row, row[1:]):                  # thin water between the jets
            for j in range(31):
                veil[(round(xa + (xb - xa) * j / 30), round(ya + (yb - ya) * j / 30))] = u
        for n, (x, y) in enumerate(row):
            streams[(round(x), round(y))] = (u, n)
            if u > .3:
                streams.setdefault((round(x), round(y) + 1), (u, n))
    for (x, y), u in veil.items():
        put(f, x, y, C(mix(shown(f, x, y), '#8CCFEF', .86)))
    for (x, y), (u, n) in streams.items():
        band = .5 + .5 * math.sin(2 * math.pi * (1.5 * u + .23 * n - 3 * k / FRAMES))
        put(f, x, y, C(stops_colour([(0, '#B4E2F6'), (1, '#FFFFFF')], round(band * 3) / 3)))
    for y in range(26, 56):                                           # the mist
        for x in range(24, 46):
            d = math.hypot((x - 34) / 8, (y - 49) / 6.5)
            if d < 1:
                soft = .8 if d < .55 else .55 if d < .8 else .3
                put(f, x, y, C(mix(shown(f, x, y), '#EAF8FC', soft)))
    bright = .3 + .5 * rise(k)
    for y in range(26, 50):
        for x in range(24, 46):
            d = 12.5 - math.hypot(x - 42, y - 50 + up / 2)
            way = math.degrees(math.atan2(50 - up / 2 - y, 42 - x))
            if 0 <= d < 4 and 12 < way < 75:
                put(f, x, y, C(mix(shown(f, x, y), RAINBOW[int(d)], round(bright * 8) / 8)))


def shown(f, x, y):
    p = f[(x, y)]
    return p[1] if p[0] == 'c' else sk.shade(p[1], p[2])


def puddle(f):
    for y in range(50, 56):
        for x in range(24, 56):
            d = math.hypot((x - 40) / 14, (y - 53) / 2.6)
            if d < 1:
                put(f, x, y, C('#7CB8D4' if d < .8 else '#A8D8E4'))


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
            puddle(f)
            water(f, k)
            lay(f, outlined(sprite(HYDRANT, {'r': M('st_drum', 6.2), 'R': M('st_drum', 4.2), 'y': M('st_brass', 7),
                                             'w': M('st_chrome', 7)}, HX, HY)))
            shadow(f, JUMPER, SOLES[art], 6)
        if not art:
            shadow(f, *CLAPPER[art], 7)
        move = sk.pose_at(BREAK, k)[0]
        shadow(f, HAND[art] if move in ('kick', 'freeze') else BREAKER[art] + (2 if move in ('step', 'drop') else 0),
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
