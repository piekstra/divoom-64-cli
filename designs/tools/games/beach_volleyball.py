"""beach-volleyball: Beach Volleyball, a beach sports game of our own. Late golden afternoon, seen from the
side: a net between two padded posts runs away from us across the middle of a sand court, two players in coral
on the left and two in teal on the right. Behind them are a calm sea with one sail, a low sun, and at the right
a palm; in the art version also a striped parasol, a cool box and a small score bar.

The story, once a loop: the players sway, ready, and the red-haired setter holds the ball. He sends it up high,
his team-mate steps back, runs in, jumps, hangs with her arm drawn back and hits it down over the net. The
far player dives in a puff of sand and just digs it up; it sails back over the net into the setter's hands, and
all four cheer. He lowers it, and the loop begins again with the ball where it was.

On the face nothing changes at x 10-54 above row 28: the setter plays the ball straight up in the side column
at the left, then flat to the hitter, and the rest of the rally stays low. In the art version it arcs high.

The ball has no dark edge, and the sky's lightness lies between its white and its coloured panels, so a pixel of sky
it crosses lightens once and darkens once. calm() holds back the few pixels that would still turn
light, dark and light again where figures move."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageSequence  # noqa: E402
import games_kit as gk  # noqa: E402
from games_kit import C, N, DESIGNS, contrast, mix, rgb, near_calm, outlined, sprite, stops_colour, text  # noqa: E402

SLUG = 'beach-volleyball'
FRAMES = 48
SPEED = 200
META = {"title": "Beach Volleyball", "category": "creative",
        "description": "Golden hour at the beach: a high set, a spike over the net, and a dive in the sand that just "
                       "saves it. #volleyball #beach #pixelart"}

INK = '#33182E'
TEXT = ('#0A1840', '#5C0A38')                        # the series' daytime pair: navy and plum on a light sky
MIN_TEXT_CONTRAST = 4.5
SKY = [(0, '#FAC468'), (18, '#F8BA60'), (36, '#F2A456')]
CORAL, TEAL = ('#FF6E58', '#D2423F'), ('#1FBCB0', '#118590')
WHITE = '#FFFFFF'

HORIZON, SHORE = 35, 42

# ---- when things happen (frames): a figure changes only on an even frame, so each pose lasts two or more

LIFT, SET, HIT, DIG, CATCH, LOWER = 4, 8, 20, 28, 40, 46
POP = 14                                             # face: the setter plays the ball a second time


class Plan:
    """Where things stand. The soles of each player are on a row of their own: the near ones lower."""

    def __init__(self, art):
        self.art = art
        self.setter = (8, 54) if art else (7, 57)
        self.hitter = (19, 60) if art else (19, 61)
        self.diver = (45, 60) if art else (44, 61)
        self.mate = (58, 54) if art else (58, 56)
        self.near, self.far = ((27, 34, 62), (38, 25, 51)) if art else ((27, 40, 63), (38, 33, 53))   # x, top, foot
        self.jump = 11 if art else 5
        self.contact = (27, 22) if art else (27, 31)
        self.dug = (54, 50) if art else (54, 51)
        x, sole = self.setter
        self.over = (x, sole - 25) if art else (x, 31)      # the ball on the setter's raised hands
        self.held = (x + 5, sole - 9)
        self.sun = (16, 32, 8) if art else (17, 35, 8)


# ---- the players, drawn from their joints as they face right

HEADS = {
    'setter': ['..hhHH..',
               '.hhhhHH.',
               'hhhhhhhH',
               'hhhfffff',
               'hffeffef',
               'FfffffFf',
               '.Fffmmf.',
               '..Ffff..'],
    'hitter': ['..hhhH..',
               '.hhhhhH.',
               'hhhhhhhH',
               'bbbbbbbb',
               'hffeffef',
               'FfffffFf',
               '.Fffmmf.',
               '..Ffff..'],
    'diver': ['.hh.hHh.',
              'hhhhhhHH',
              'hhhhhhhh',
              'hhfhffhf',
              'hffeffef',
              'FfffffFf',
              '.Fffmmf.',
              '..Ffff..'],
    'mate': ['..hHHH..',
             '.hhhhHH.',
             'hhhhhhhH',
             'hhhhfffh',
             'hhfeffef',
             'hhffffFf',
             'hhffmmf.',
             '.hFfff..'],
}


def person(skin, hair, shirt, shorts, lips, band=None):
    return {'f': skin[0], 'F': skin[1], 'h': hair[0], 'H': hair[1], 't': shirt[0], 'T': shirt[1],
            'p': shorts[0], 'P': shorts[1], 'm': lips, 'e': '#2A1022', 'b': band or hair[0]}


PEOPLE = {
    'setter': person(('#FFCFA4', '#E29C78'), ('#C4501E', '#EE8034'), CORAL, ('#5A3470', '#422454'), '#B8483C'),
    'hitter': person(('#A8663E', '#7C442E'), ('#43222E', '#744650'), CORAL, ('#5A3470', '#422454'),
                     '#FFE8D8', '#FFE27A'),
    'diver': person(('#D8935E', '#AE6844'), ('#33202C', '#5E3C3C'), TEAL, ('#FFF2DC', '#DCBFA8'), '#8E3430'),
    'mate': person(('#F2BC90', '#CE8A68'), ('#C9C4D8', '#F4F0F8'), TEAL, ('#FFF2DC', '#DCBFA8'), '#B04444'),
}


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


# Each pose: hips (right, down), lean of the shoulders, the far and the near arm as (elbow, hand) from the
# shoulder, and the two feet as (right, up) from the middle.
STAND = ((-3, 0), (3, 0))
POSES = {
    'ready': ((0, 2), 1, ((2, 3), (1, 7)), ((-2, 3), (-1, 7)), ((-4, 0), (4, 0))),
    'ready_l': ((-1, 1), 1, ((2, 3), (1, 7)), ((-2, 3), (-1, 7)), ((-4, 0), (4, 0))),
    'ready_r': ((1, 1), 1, ((2, 3), (1, 7)), ((-2, 3), (-1, 7)), ((-4, 0), (4, 0))),
    'hold':    ((0, 1), 0, ((2, 3), (4, 4)), ((-1, 4), (3, 6)), STAND),
    'hold_l':  ((0, 2), 0, ((2, 2), (4, 3)), ((-1, 3), (3, 5)), STAND),
    'raise':   ((0, 2), 0, ((4, 0), (5, -4)), ((-3, 0), (3, -3)), STAND),
    'set':     ((0, 0), 0, ((4, -3), (3, -9)), ((-4, -3), (-3, -9)), STAND),
    'watch':   ((0, 0), 0, ((3, 3), (3, 6)), ((-2, 3), (-2, 6)), STAND),
    'back':    ((-1, 2), 2, ((-1, 3), (2, 5)), ((-4, 2), (-7, 3)), ((-6, 0), (4, 0))),
    'run':     ((0, 1), 2, ((3, 2), (6, 0)), ((-4, 2), (-7, 1)), ((-6, 2), (5, 0))),
    'crouch':  ((0, 3), 2, ((-2, 3), (-5, 5)), ((-4, 2), (-8, 3)), ((-4, 0), (4, 0))),
    'cock':    ((0, 0), 0, ((4, -3), (7, -7)), ((-5, -1), (-5, -6)), ((-7, 3), (0, 1))),
    'hit':     ((0, 0), 1, ((3, 3), (0, 5)), ((7, -4), (9, -11)), ((-5, 3), (-1, 0))),
    'follow':  ((0, 0), 2, ((3, 3), (1, 5)), ((4, 0), (8, 3)), ((-3, 1), (2, 1))),
    'cheer':   ((0, 0), 0, ((4, -4), (4, -9)), ((-4, -4), (-4, -9)), STAND),
    'cheer_d': ((0, 1), 0, ((4, -3), (5, -7)), ((-4, -3), (-5, -7)), STAND),
    'lunge':   ((2, 3), 4, ((4, 2), (8, 4)), ((3, 3), (7, 5)), ((-6, 0), (5, 0))),
    'kneel':   ((0, 4), 1, ((3, 3), (4, 6)), ((-2, 3), (-2, 6)), ((-6, 0), (3, 0))),
}


def grin(head):
    """An open, laughing mouth, for a cheer."""
    return head[:6] + [head[6][:3] + 'fwwf' + head[6][7:]] + head[7:]


def player(who, x, sole, pose, lift=0, flip=False):
    """One player in a pose, the middle of the feet at x and the soles on row `sole`."""
    g = dict(PEOPLE[who], w=WHITE)
    fig = {}
    if pose == 'dive':
        hip, neck = (-5, -4), (2, -4)
        for foot, knee in (((-13, -6), (-9, -6)), ((-12, -1), (-8, -2))):
            fig.update(thick([knee, foot], g['F'], 2.1))
            fig.update(thick([hip, knee], g['P'], 3.2))
        fig.update(thick([hip, (neck[0], neck[1])], g['T'], 5.4))
        fig.update(thick([(hip[0], hip[1] - 1), (neck[0], neck[1] - 1)], g['t'], 3.4))
        fig.update(thick([(-6, -4), (-5, -4)], g['p'], 4.4))
        head = sprite(HEADS[who], g)
        fig.update({(i + 1, j - 13): c for (i, j), c in head.items()})
        arm = thick([(3, -3), (10, -2)], g['f'], 2.1)
        arm.update(thick([(2, -4), (4, -3)], g['t'], 2.8))
        fig.update({q: c for q, c in outlined(arm, g['T']).items() if q in arm or fig.get(q) == g['t']})
    else:
        (dx, dip), lean, far, near, feet = POSES[pose]
        hip = -7 + dip
        shoulder = hip - 5
        hx = dx + lean
        if who == 'hitter':                          # her ponytail, high at the back
            sway = {'cock': (-8, 1), 'hit': (-8, -1), 'follow': (-7, -2), 'run': (-8, 2)}.get(pose, (-6, 6))
            fig.update(thick([(hx - 4, hip - 12), (hx - 6, hip - 12 + sway[1] / 3), (hx + sway[0], hip - 11 + sway[1])],
                             g['h'], 2.6))
        for (fx, up), side, skin, cloth in ((feet[1], 1, 'F', 'P'), (feet[0], -1, 'f', 'p')):
            knee = (dx + side * 1.6 + (fx - dx) * .45 + dip * .5, hip + 3 - up * .3)
            fig.update(thick([knee, (fx, -1 - up)], g[skin], 2.1))
            fig.update({(fx + i, -up): g[skin] for i in range(3 if side > 0 else 2)})
            fig.update(thick([(dx + side * 1.4, hip), knee], g[cloth], 3.3))

        def arm(joints, side, skin, cloth):
            ax = hx + side * 3
            (ex, ey), (wx, wy) = joints
            out = thick([(ax + ex, shoulder + ey), (ax + wx, shoulder + wy)], g[skin], 2.1)
            out.update(thick([(ax, shoulder), (ax + ex, shoulder + ey)], g[skin], 2.1))
            out.update(thick([(ax, shoulder), (ax + ex * .6, shoulder + ey * .6)], g[cloth], 2.7))
            return out
        fig.update(arm(far, 1, 'F', 'T'))
        for j in range(7):                           # the shirt, its shaded side away from the sun
            mid = dx + lean * (6 - j) / 6
            for i in (range(-3, 4) if j not in (1, 2) else range(-4, 5)):
                fig[(round(mid) + i, hip - 6 + j)] = g['T' if i >= 2 or j == 6 else 't']
        head = HEADS[who]
        if pose in ('cheer', 'cheer_d', 'follow'):
            head = grin(head)
        a = arm(near, -1, 'f', 't')
        if pose == 'hit':                            # the hitting arm goes up behind her head
            fig.update(a)
        fig.update({(i + hx - 4, j + hip - 15): c for (i, j), c in sprite(head, g).items()})
        if pose != 'hit':
            fig.update({q: c for q, c in outlined(a, g['T']).items()
                        if q in a or fig.get(q) == g['t']})
    fig = {(round(-i if flip else i) + x, round(j) + sole - lift): c for (i, j), c in fig.items()}
    # the low sun at the left catches the edges that face it
    lit = {q: mix(c, '#FFE9A8', .34) if (q[0] - 1, q[1]) not in fig and c != PEOPLE[who]['e'] else c
           for q, c in fig.items()}
    out = outlined(lit, INK)
    for x, y in list(out):                           # no single specks of beach between an arm and a face
        q = (x + 1, y)
        if q not in out and all((q[0] + a, q[1] + b) in out for a, b in ((1, 0), (0, 1), (0, -1))):
            out[q] = INK
    return out


def at_frame(timeline, k):
    """The last entry of [(frame, value)] that has begun."""
    return [v for f, v in timeline if f <= k][-1]


def setter(plan, k):
    line = [(0, 'hold'), (2, 'hold_l'), (LIFT, 'raise'), (LIFT + 2, 'set')]
    line += ([(SET + 4, 'watch'), (HIT + 2, 'ready'), (DIG + 4, 'watch')] if plan.art else
             [(POP + 4, 'watch'), (HIT + 4, 'ready'), (DIG + 4, 'watch')])
    line += [(CATCH - 4, 'set'), (CATCH, 'cheer_s'), (LOWER, 'hold')]
    pose = at_frame(line, k)
    x, sole = plan.setter
    return player('setter', x, sole, 'set' if pose == 'cheer_s' else pose)


def hitter(plan, k):
    """(pose, steps right, height): she steps back, runs in, jumps and hangs."""
    j = plan.jump
    pose, dx, lift = at_frame([
        (0, ('ready', 0, 0)), (4, ('ready_l', 0, 0)), (6, ('ready', 0, 0)), (8, ('back', -1, 0)), (10, ('run', 0, 0)),
        (12, ('crouch', 0, 0)), (14, ('cock', 0, j // 2)), (16, ('cock', 0, j)), (HIT, ('hit', 0, j)),
        (HIT + 2, ('follow', 0, j // 2)), (HIT + 4, ('crouch', 0, 0)), (HIT + 6, ('ready', 0, 0)),
        (DIG + 4, ('watch', 0, 0)), (CATCH - 2, ('cheer_d', 0, 0)), (CATCH, ('cheer', 0, 2)),
        (CATCH + 2, ('cheer_d', 0, 0)), (CATCH + 4, ('cheer', 0, 0)), (LOWER, ('ready', 0, 0))], k)
    x, sole = plan.hitter
    return player('hitter', x + dx, sole, pose, lift), x + dx, lift


def diver(plan, k):
    """(pose, steps right): he faces the net, turns and dives after the ball, then gets up."""
    pose, dx, flip = at_frame([
        (0, ('ready', 0, True)), (2, ('ready_l', 0, True)), (6, ('ready', 0, True)), (8, ('ready_r', 0, True)),
        (12, ('ready', 0, True)), (14, ('ready_l', 0, True)), (18, ('ready', 0, True)), (HIT + 4, ('lunge', 0, False)),
        (DIG - 2, ('dive', 0, False)), (DIG + 6, ('kneel', 0, False)), (DIG + 8, ('watch', 0, True)),
        (CATCH, ('cheer', 0, True)), (CATCH + 4, ('cheer_d', 0, True)), (LOWER, ('ready', 0, True))], k)
    x, sole = plan.diver
    return player('diver', x + dx, sole, pose, 0, flip), pose


def mate(plan, k):
    pose, lift = at_frame([
        (0, ('ready_l', 0)), (4, ('ready', 0)), (6, ('ready_r', 0)), (10, ('ready', 0)), (12, ('ready_l', 0)),
        (16, ('ready', 0)), (DIG + 4, ('cheer_d', 0)), (DIG + 8, ('watch', 0)), (CATCH, ('cheer_d', 0)),
        (CATCH + 2, ('cheer', 1)), (CATCH + 4, ('cheer_d', 0)), (LOWER, ('ready_l', 0))], k)
    x, sole = plan.mate
    return player('mate', x, sole, pose, lift, True)


# ---- the ball

def turned(rows):
    """A sprite's rows turned a quarter clockwise."""
    return [''.join(col) for col in zip(*rows[::-1])]


# Two curved panels, lying flat (f), down to the right (d), upright (v) or up to the right (u).
# SPIN is how the ball lies in each frame (face, art), chosen by trying each way against the picture behind it:
# where the panels run the way the ball flies, a pixel it crosses stays on white or on a panel, and the fewest
# pixels need calm(). Choose again when the ball's path or a pose beside it changes.
DOWN_RIGHT = ['.wccw.', 'wwwccw', 'twwwcc', 'ttwwwc', 'wttwww', '.wttw.']
FLAT = ['.wwww.', 'cccccc', 'wwwwww', 'wwwwww', 'tttttt', '.wwww.']
BALLS = {'f': FLAT, 'd': DOWN_RIGHT, 'v': turned(FLAT), 'u': turned(DOWN_RIGHT)}
SPIN = {False: 'dddddddddvvvudfffffffvvduufdfdddvfffffffdddddddd',
        True: 'dddddddddfffvffdddduuuuffudufuffddvvddfvdddddddd'}
BALL_PAL = {'w': '#FFFDF6', 'c': '#FF7460', 't': '#22AEB4'}


def ball_at(plan, k):
    """The middle of the ball in frame k."""
    (ox, oy), (hx, hy) = plan.over, plan.held
    cx, cy = plan.contact
    if k < LIFT or k >= LOWER:
        return hx, hy
    if k < LIFT + 2:
        return ox + 7, oy + 9
    if k < SET or k >= CATCH:
        return ox, oy
    if k < HIT:
        if plan.art:                                 # the high set
            u = (k - SET) / (HIT - SET)
            return ox + (cx - ox) * u, oy + (cy - oy) * u - 4 * 11.5 * u * (1 - u)
        if k < POP:                                  # up and down in the side column
            u = (k - SET) / (POP - SET)
            return ox, oy - 4 * 16 * u * (1 - u)
        u = (k - POP) / (HIT - POP)
        return ox + (cx - ox) * u, oy + (cy - oy) * u
    bx, by = plan.dug
    if k < DIG:                                      # the spike: over the band, then down
        x = cx + (bx - cx) * (k - HIT) / (DIG - HIT)
        over = cy + (3.6 if plan.art else 1.4)       # its height above the net, 7 pixels on
        q = ((by - cy) / (bx - cx) - (over - cy) / 7) / (bx - cx - 7)
        p = (over - cy) / 7 - 7 * q
        return x, cy + p * (x - cx) + q * (x - cx) ** 2
    u = (k - DIG) / (CATCH - DIG)
    x = bx + (ox - bx) * u
    if plan.art:
        return x, by + (oy - by) * u - 4 * 22 * u * (1 - u)
    rise = min(1, u * 2.6)                           # the face: up from the sand, then flat over the net
    return x, by + (oy - by) * (1 - (1 - rise) ** 2)


def ball(plan, k):
    x, y = ball_at(plan, k)
    x0, y0 = round(x - 2.5), round(y - 2.5)
    return {(x0 + i, y0 + j): c for (i, j), c in sprite(BALLS[SPIN[plan.art][k]], BALL_PAL).items()}


# ---- the beach

def patch(x, y, seed):
    """Soft irregular patches, 0..1."""
    return .5 + .25 * math.sin(x * .37 + seed + 1.3 * math.sin(y * .6)) + .25 * math.sin(y * .9 - x * .16 + 2 * seed)


def sand(x, y):
    u = (y - SHORE) / (N - 1 - SHORE)
    c = mix('#FBD795', '#EDB56C', u)
    ridge = math.sin(y * 1.5 + 1.5 * math.sin(x * .16 + y * .3))
    return mix(c, '#D99A5A', .20) if ridge > .72 and patch(x, y, 2) > .45 else c


def sky_at(plan, x, y):
    c = stops_colour(SKY, y)
    sx, sy, r = plan.sun
    d = math.hypot(x - sx, y - sy)
    if d <= r + .3:
        return '#FFF3B8' if d < r - 1.2 else '#FFE68E'
    for reach, a in ((r + 2, .55), (r + 4.5, .32), (r + 7.5, .16)):
        if d <= reach:
            return mix(c, '#FFD978', a)
    return c


def sea(plan, x, y, k):
    """Calm water in a few close tones, each swell holding its place for 6 frames and more."""
    j = y - HORIZON
    c = ('#3E9AA0', '#3A9CA2', '#42A6A8', '#4CB0AE', '#5CBCB4', '#78C8B8', '#A0D4BC')[min(j, 6)]
    phase = 2 * math.pi * (k // 4 * 4) / FRAMES
    if math.sin(x * (.75 - .05 * j) + j * 2.4 + .9 * math.sin(phase + j)) > .55:
        c = mix(c, '#A8DCC4', .22)
    sx = plan.sun[0]
    wide = 2.5 + j * .9 + 1.3 * math.sin(j * 2.3 + phase)
    if abs(x - sx) <= wide:
        c = mix(c, '#FFE79A', .72 if abs(x - sx) <= wide - 2 else .45)
    return c


def palm(d, plan):
    """A palm leaning in at the right."""
    cx, cy = (57, 13) if plan.art else (61, 12)
    foot = (62, 46)
    trunk = {}
    for y in range(cy, foot[1] + 1):
        u = (y - cy) / (foot[1] - cy)
        x = cx + (foot[0] - cx) * u + (2.2 if plan.art else 1) * math.sin(math.pi * u)
        for i, c in ((0, '#C88A50'), (1, '#96603C'), (2, '#6E4232')):
            if i < 2 or u > .3:
                trunk[(round(x) + i, y)] = mix(c, INK, .28) if y % 4 == 0 else c
    d.update(trunk)
    tips = ([(-13, 4), (-12, -4), (-6, -9), (3, -10), (9, -5), (10, 4), (-7, 9)] if plan.art else
            [(-7, 8), (-8, 1), (-6, -6), (0, -9), (6, -6), (7, 4), (-3, 10)])
    for n, (tx, ty) in enumerate(tips):
        for i in range(41):
            u = i / 40
            x = cx + tx * u
            y = cy + ty * u - (5 if plan.art else 3) * math.sin(math.pi * u * .9) * (.9 if abs(tx) > 4 else .3)
            w = 2.3 * math.sin(math.pi * min(1, .22 + u * .78)) ** .8
            for j in range(-1, round(w) + 1):
                top = j == -1
                d[(round(x), round(y) + j)] = '#6FA84A' if top else '#3C7E48' if j == 0 else '#24583F'
    for x, y in ((-1, 1), (1, 1), (0, 2)):
        d[(cx + x, cy + y)] = '#7A4630'


def parasol(d, cx, top, foot):
    """Striped in cream and coral, tilted a little to the sun."""
    for y in range(top + 5, foot + 1):
        d[(cx, y)] = '#F6E2C4'
        d[(cx + 1, y)] = '#B08066'
    cover = {}
    for y in range(7):
        half = (2.2, 4.2, 5.6, 6.6, 7.4, 8, 8.2)[y]
        for x in range(-9, 10):
            if abs(x) <= half:
                band = int((x / (half + .5) + 1) * 2.5)
                c = '#F0604E' if band % 2 == 0 else '#FFF0D2'
                cover[(cx + x, top + y)] = mix(c, '#8A3C50', .26) if x > half * .45 else c
    d.update(outlined(cover, '#7A3440'))


def sail(d, x, y):
    for j in range(7):
        for i in range(j // 2 + 1):
            d[(x - i, y + j)] = '#FFF6E2'
        if j > 1:
            for i in range((j + 1) // 3 + 1):
                d[(x + 2 + i, y + j)] = '#F0C8A8'
    for i in range(-3, 6):
        d[(x + i, y + 8)] = '#6C3C44'


def footprints(d):
    for x, y in ((14, 50), (17, 52), (21, 49), (24, 51), (41, 50), (44, 48), (48, 51), (32, 47), (35, 61), (39, 62),
                 (43, 59), (14, 63), (11, 60), (51, 47)):
        for q in ((x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)):
            if q in d:
                d[q] = '#C98C52' if q[1] == y else '#FFE2A8'


COOLER = ['.wwwwwww.',
          'wwwooowWW',
          'WWWWWWWss',
          'yyyyyyyoo',
          'yytttyyoo',
          'yyyyyyyoo',
          'oooooooOO']
COOLER_PAL = {'w': '#FFFBEA', 'W': '#F0DCC8', 's': '#C8A4A0', 'y': '#FFC83E', 'o': '#E0942C',
              'O': '#B86C28', 't': '#FFE9A0'}


def net(d, plan):
    """The net runs away from us: near post, far post, a light band between their tops and a fine mesh."""
    (xa, ta, fa), (xb, tb, fb) = plan.near, plan.far
    for x in range(xa, xb + 1):
        u = (x - xa) / (xb - xa)
        top = round(ta + (tb - ta) * u)
        low = round(top + (fa - ta) * .56 + ((fb - tb) - (fa - ta)) * .56 * u)
        for y in range(top, low + 1):
            if (x, y) in d:
                d[(x, y)] = mix(d[(x, y)], '#FFF0D4', .5 if (x - xa + y) % 3 == 0 or (x - xa - y) % 3 == 0 else .08)
        d[(x, low)] = mix(d[(x, low)], '#FFF4DC', .65)


def net_front(plan):
    """The posts and the band, each a solid thing."""
    (xa, ta, fa), (xb, tb, fb) = plan.near, plan.far
    band = {}
    for x in range(xa, xb + 1):
        top = round(ta + (tb - ta) * (x - xa) / (xb - xa))
        band.update({(x, top): '#FFFBEA', (x, top + 1): '#FFE9C0'})
    posts = {}
    for x, top, foot in (plan.far, plan.near):
        for y in range(top, foot + 1):
            pad = foot - 13 <= y <= foot - 2
            cols = ('#5C7FD8', '#3E57AE') if pad else ('#F4E4D0', '#B89484')
            posts.update({(x - 1, y): cols[0], (x, y): cols[0] if pad else cols[1]})
            if pad:
                posts[(x + 1, y)] = cols[1]
    return outlined(posts, '#5A3048'), band


def shadow(d, x, y, half):
    """The low sun is at the left, so a shadow falls to the right."""
    for j, less in ((0, 1), (1, 0), (2, 2)):
        for i in range(round(-half + less), round(half + 4 - less) + 1):
            if (x + i, y + j) in d:
                d[(x + i, y + j)] = mix(d[(x + i, y + j)], '#8A4C50', .46)


def still(plan, k):
    d = {}
    for y in range(N):
        for x in range(N):
            d[(x, y)] = sky_at(plan, x, y) if y < HORIZON else sea(plan, x, y, k) if y < SHORE else sand(x, y)
    for x in range(N):                               # wet sand and a thread of foam
        edge = SHORE + (math.sin(x * .28 + .6) > .3)
        d[(x, edge)] = '#FFF1CC'
        d[(x, edge + 1)] = '#DDA868'
        if edge > SHORE:
            d[(x, SHORE)] = '#A0D4BC'
    sail(d, *((44, 26) if plan.art else (44, 27)))
    palm(d, plan)
    if plan.art:
        parasol(d, 56, 24, 46)
    footprints(d)
    (xa, _, fa), (xb, _, fb) = plan.near, plan.far
    for x in range(N):                               # the court's two long lines, tape on the sand
        for row in (fb, fa):
            d[(x, row)] = '#4F86C6' if row == fa else '#7396B8'
    if plan.art:
        bar = {(x, y): '#3A1C40' for x in range(19, 45) for y in range(2, 11)
               if not (x in (19, 44) and y in (2, 10))}
        bar.update({(x, y): CORAL[0] for x in (21, 22, 23) for y in range(4, 9)})
        bar.update({(x, y): TEAL[0] for x in (40, 41, 42) for y in range(4, 9)})
        bar.update(text('7', 26, 4, '#FFF6E0'))
        bar.update(text('-', 30, 4, '#E8A870'))
        bar.update(text('6', 35, 4, '#FFF6E0'))
        d.update(bar)
        shadow(d, 6, 62, 4)
        d.update(outlined({(x, y + 57): c for (x, y), c in sprite(COOLER, COOLER_PAL).items()}, INK))
    return gk.clip(d, 0, 0, N - 1, N - 1)


def puff(d, k, x, y):
    """Sand thrown up where he lands: soft clumps that rise, spread and thin."""
    i = k - (DIG - 2)
    if not 0 <= i < 8:
        return
    i //= 2
    for dx, dy, r in ((-11, -4, 2.8), (-6, -6, 2.4), (12, -2, 2.6), (16, -1, 3)):
        cx, cy = x + dx + (.9 if dx > 0 else -.5) * i, y + dy - 1.3 * i
        for yy in range(round(cy - 4), round(cy + 4)):
            for xx in range(round(cx - 4), round(cx + 4)):
                far = math.hypot(xx - cx, yy - cy)
                if far <= r and (xx, yy) in d:
                    tone = '#FFF4D6' if yy - cy < .5 - .4 * (xx - cx) else '#D79E62'
                    d[(xx, yy)] = mix(d[(xx, yy)], tone, (1, .9, .65, .35)[i])


def compose(plan, k):
    d = still(plan, k)
    h, hx, lift = hitter(plan, k)
    dv, pose = diver(plan, k)
    shadow(d, *plan.setter, 5)
    shadow(d, *plan.mate, 5)
    shadow(d, hx, plan.hitter[1], 5 - lift * .15)
    shadow(d, plan.diver[0] - (3 if pose == 'dive' else 0), plan.diver[1], 11 if pose == 'dive' else 5)

    def lay(px):
        d.update({p: c for p, c in px.items() if p in d})
    posts, band = net_front(plan)
    lay(mate(plan, k))
    lay(setter(plan, k))
    net(d, plan)
    lay(posts)
    lay(band)
    puff(d, k, plan.diver[0], plan.diver[1] - 2)
    lay(dv)
    lay(h)
    lay(ball(plan, k))
    return d


# ---- comfort

def luma(c):
    r, g, b = rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


def calm(frames, step=10):
    """Where a pixel would turn lighter, darker and lighter again (or the other way) in three frames running, by
    `step` luma or more each time, one of them takes the colour it has a frame before or after, or a
    neighbour's: the choice that looks most like the pixels round it (from Tower Defense)."""
    n, held = len(frames), 0

    def alike(k, p, c):
        here = rgb(c)
        near = [frames[k].get((p[0] + i, p[1] + j)) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]
        return sum(sum(abs(a - b) for a, b in zip(here, rgb(q))) < 70 for q in near if q)

    def bad(seq):
        lum = [luma(c) for c in seq]
        turn = [lum[(k + 1) % n] - lum[k] for k in range(n)]
        return [k for k in range(n) if min(abs(turn[(k + i) % n]) for i in range(3)) >= step
                and turn[k] * turn[(k + 1) % n] < 0 and turn[(k + 1) % n] * turn[(k + 2) % n] < 0]
    for p in frames[0]:
        for _ in range(12):
            seq = [f[p] for f in frames]
            now = bad(seq)
            if not now:
                break
            k = now[0]
            best = None
            for to in range(4):
                a = (k + to) % n
                beside = [frames[a].get((p[0] + i, p[1] + j)) for i, j in ((-1, 0), (1, 0), (0, -1), (0, 1))]
                for c in [seq[(a - 1) % n], seq[(a + 1) % n]] + [q for q in beside if q]:
                    trial = seq[:a] + [c] + seq[a + 1:]
                    score = (-len(bad(trial)), alike(a, p, c) - alike(a, p, seq[a]))
                    if c != seq[a] and (best is None or score > best[0]):
                        best = (score, a, c)
            frames[best[1]][p] = best[2]
            held += 1
    return held


def all_frames():
    """Both versions' frames, {art: frames}, fitted to one set of colours, then calmed."""
    out = {art: [compose(Plan(art), k) for k in range(FRAMES)] for art in (False, True)}
    gk.fit_palette(out[False] + out[True], 236, keep=KEEP)
    for art in out:
        print('art' if art else 'face', 'pixels held back:', calm(out[art]))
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
    v.anim('match', moving, role='light', lit=False)


# ---- sheets to look at

KEYS = (2, 12, 18, HIT + 1, DIG - 4, DIG, DIG + 6, CATCH + 2)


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
    for i, (name, k) in enumerate((v, k) for v in shown for k in (2, HIT)):
        page.paste(shown[name][k], (12 + i * (2 * N + 12), 12))
        page.paste(shown[name][k].resize((2 * N, 2 * N), Image.NEAREST), (12 + i * (2 * N + 12), N + 24))
    page.save(os.path.join(folder, 'panel.png'))


KEEP = {INK, *BALL_PAL.values(), *(c for g in PEOPLE.values() for c in g.values())}

if __name__ == '__main__':
    FITTED = all_frames()
    _, problems, code = gk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=KEEP, text=TEXT,
                                 background={"gradient": [SKY[0][1], SKY[-1][1]]})
    sheets()
    low = min(contrast(rgb(t), rgb(stops_colour(SKY, y))) for t in TEXT for y in range(4, 26))
    print(f'text on the sky: {low:.2f}:1 at least')
    if low < MIN_TEXT_CONTRAST:
        problems = list(problems) + [f'text contrast {low:.2f}:1']
    gk.finish(problems, code)
