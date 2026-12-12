"""penalty-kick: Penalty Kick, a screen from a football game of our own. A warm evening just after sunset, seen
from behind the kicker: a wide white goal with a fine net, a full stand behind it in soft dusk tones, and a pitch
mown in two close greens under steady floodlights.

The kicker, large at the left, has a mop of golden curls and a plain raspberry shirt. The keeper has brown hair in a
high bun, an orange shirt and big lime gloves. Both are drawn from their joints, in art pixels, and scaled down
for the face.

The story, once a loop: she sways on her line; he takes two steps and strikes; the ball curls up to the top
corner, growing smaller; she flies after it and her fingertips just miss. The net bulges, arms and pennants
rise through the crowd in one slow wave, and he punches the air. The ball drops beside her gloves; she gets up with
it, smiles, and rolls it back to the spot.

On the face nothing changes at x 10-54 above row 28. Figures change only on even frames. calm() holds back the
pixels that would turn light, dark and light again."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageSequence  # noqa: E402
import games_kit as gk  # noqa: E402
from games_kit import (C, N, DESIGNS, TEXT, contrast, mix, rgb, near_calm, outlined, sprite,  # noqa: E402
                       stops_colour, text)

SLUG = 'penalty-kick'
FRAMES = 48
SPEED = 200
META = {"title": "Penalty Kick", "category": "creative",
        "description": "One kick under the evening lights: the keeper flies full stretch, the ball curls into the top "
                       "corner and the crowd goes up. #football #soccer #pixelart"}
INK = '#12122E'
MIN_TEXT_CONTRAST = 4.5
SKY = {False: [(0, '#0C1648'), (16, '#142458'), (24, '#243468'), (30, '#5C4C7C')],
       True: [(0, '#0C1648'), (8, '#1C2C66'), (13, '#54508A'), (17, '#A86C84')]}

# ---- when things happen (frames)
STRIKE, NET, DROP, FLOOR, PICK, ROLL, HOME = 14, 20, 26, 28, 32, 39, 46


class Plan:
    """Where things stand. The goal runs from post to post, its bar on row `bar` and its line on row `line`."""

    def __init__(self, art):
        self.art = art
        self.size = 1 if art else .82
        self.posts = (17, 61)
        self.bar, self.line = (20, 47) if art else (29, 50)
        self.wall = self.line - 9 if art else self.line - 8     # the first row of the wall behind the goal
        self.grass = self.wall + 4
        self.crowd = 15 if art else 27                          # where the stand begins
        self.keeper = (39, self.line)
        self.kicker = (8, 62)
        self.spot = (25, 57) if art else (24, 58)
        self.corner = (57, 25) if art else (56, 34)


# ---- the two players

KEEPER = {'f': '#FFD2A4', 'F': '#DC9A78', 'h': '#5C3448', 'H': '#94586C', 'b': '#C4F04C', 'e': '#20101C',
          'm': '#B0484C', 'w': '#FFFFFF'}
KEEPER_HEAD = {True: ['....hh....',
                      '...hHhh...',
                      '...bbbb...',
                      '..hHHhhh..',
                      '.hHhhhhhh.',
                      'hhhfffhhhh',
                      'hffeffeffh',
                      'hffeffeffh',
                      'hFffmmffFh',
                      '.FffffffF.'],
               False: ['...hh...',
                       '..bbbb..',
                       '.hHHhhh.',
                       'hHhffhhh',
                       'hfeffefh',
                       'fffffffF',
                       'hFfmmfFh',
                       '..Ffff..']}
SMILE = {True: (8, 'hFfwwwwfFh'), False: (6, 'hFfwwfFh')}
KICKER = {'h': '#E8A43A', 'H': '#FFD66C', 'd': '#B06C30', 'f': '#C88458', 'F': '#9C5C44'}
KICKER_HEAD = {True: ['....hhh.hh....',
                      '..hhHHHhhhhh..',
                      '.hHHHHhhHHhhh.',
                      '.hHHHhhhhHhhd.',
                      'hHHHhhhhhhhhhd',
                      'hHHhhhhhhhhdhd',
                      '.hhhhhhhhhhdd.',
                      'hhhhhhhhhhdhdd',
                      'hhhhhhdhhhhddd',
                      '.dddhhddhhddd.',
                      '.f.ddddddddd.F',
                      '....ffffFF....',
                      '.....fffF.....'],
               False: ['...hhh.hh..',
                       '.hhHHhhhhh.',
                       '.hHHHhhHhhd',
                       'hHHHhhhhhhd',
                       'hHhhhhhhhhd',
                       '.hhhhhhhhdd',
                       'hhhhhhhhddd',
                       '.ddhhddhdd.',
                       '.f.dddddd.F',
                       '....ffFF...']}
ORANGE, ORANGE_D, ORANGE_L = '#FF8A28', '#D85C20', '#FFB450'
SHORTS, SHORTS_D = '#4A4A9C', '#34347A'
GLOVE, GLOVE_D = '#D4F858', '#84C43C'
PINK, PINK_D, PINK_L = '#F0387C', '#B82464', '#FF6C9C'
WHITE, WHITE_D = '#F8F4FF', '#C0BCE0'
BOOT = '#34E0D0'

# Each pose in art pixels, (right, up) from the middle of the soles: hips, neck, where the middle of the chin is
# from the neck, the left and the right arm as (elbow, hand), the left and the right leg as (knee, foot).
KEEP = {
    'ready':  ((0, 6), (0, 11), (0, 0), ((-7, 8), (-10, 11)), ((7, 8), (10, 11)), ((-5, 5), (-5, 0)), ((5, 5), (5, 0))),
    'sway_l': ((-1, 5.5), (-1, 10.5), (0, 0), ((-8, 8), (-11, 10)), ((6, 8), (9, 12)), ((-6, 5), (-5, 0)),
               ((4, 5), (5, 0))),
    'sway_r': ((1, 5.5), (1, 10.5), (0, 0), ((-6, 8), (-9, 12)), ((8, 8), (11, 10)), ((-4, 5), (-5, 0)),
               ((6, 5), (5, 0))),
    'read':   ((1, 4.5), (2, 9.5), (1, 0), ((-5, 6), (-6, 4)), ((9, 8), (12, 11)), ((-5, 4), (-6, 0)),
               ((6, 4.5), (5, 0))),
    'push':   ((1, 6), (5, 11), (1, 0), ((0, 8), (-3, 7)), ((11, 13), (14, 17)), ((-5, 5), (-8, 0)),
               ((4, 3.5), (2, 0))),
    'dive':   ((-4, 9), (3, 13), (1.5, -2), ((8, 19), (14, 20)), ((9, 12), (13.5, 15.5)), ((-9, 8), (-14, 6.5)),
               ((-8, 4), (-12, 1.5))),
    'leap':   ((-1, 7), (4, 11.5), (1.5, -1), ((9, 14), (13.5, 15.5)), ((8, 8.5), (12.5, 10)), ((-6, 5.5), (-10, 3)),
               ((-4, 3.5), (-6, 0))),
    'fall':   ((-3, 5), (4, 7), (3, -3), ((9, 10), (14.5, 8.5)), ((9, 4), (14, 4)), ((-9, 6), (-15, 6)),
               ((-8, 2.5), (-14, 1))),
    'lie':    ((-3, 3), (4, 4), (2, -1), ((9, 3), (14, 4)), ((8, 1.5), (14, 1)), ((-9, 3.5), (-15, 3)),
               ((-8, 1.5), (-14, .8))),
    'kneel':  ((-1, 5), (1, 10), (0, 0), ((-5, 7), (-4, 4)), ((6, 7), (9, 3)), ((-5, 1.5), (-9, .8)), ((4, 5), (4, 0))),
    'hold':   ((0, 7), (0, 12), (0, 0), ((-6, 9), (-4, 6.5)), ((6, 8.5), (5, 6)), ((-3, 3.5), (-3, 0)),
               ((3, 3.5), (3, 0))),
    'bowl':   ((1, 6), (-2, 10.5), (-1, 0), ((-6, 7), (-8, 3)), ((5, 8), (7, 5)), ((-4, 4), (-5, 0)), ((4, 4), (4, 0))),
    'walk':   ((0, 7), (0, 12), (0, 0), ((-6, 9), (-7, 6)), ((6, 9), (7, 6)), ((-2, 4), (-4, 0)), ((3, 4), (3, 1))),
}
KICK = {
    'stand':  ((0, 10), (0, 18), (0, 0), ((-6.5, 14), (-6.5, 10)), ((6.5, 14), (6.5, 10)), ((-3, 5), (-3, 0)),
               ((3, 5), (3, 0))),
    'breathe': ((0, 10), (0, 18), (0, 0), ((-7, 14), (-7, 10)), ((7, 14), (7, 10)), ((-3, 5), (-3, 0)),
                ((3, 5), (3, 0))),
    'step_l': ((0, 10), (1, 18), (0, 0), ((-7, 15), (-8, 12)), ((7, 14), (6, 11)), ((-3, 6), (-2, 3)),
               ((3, 5), (4, 0))),
    'step_r': ((0, 10), (1, 18), (0, 0), ((-6, 14), (-5, 11)), ((8, 15), (9, 12)), ((-3, 5), (-4, 0)),
               ((4, 6), (4, 3))),
    'swing':  ((-1, 10), (0, 18), (0, 0), ((-8, 17), (-12, 19)), ((7, 14), (10, 12)), ((-2, 5), (-1, 1)),
               ((4, 4), (3, 7))),
    'strike': ((0, 10), (-2, 18), (0, 0), ((-9, 17), (-13, 18)), ((6, 15), (9, 17)), ((-2, 5), (-1, 1)),
               ((5, 7), (10, 4.5))),
    'follow': ((0, 10), (-2, 18), (0, 0), ((-9, 16), (-12, 14)), ((5, 14), (9, 15)), ((-2, 5), (-1, 1)),
               ((6, 9), (11, 9))),
    'cheer':  ((0, 10), (0, 18), (0, 0), ((-8, 14), (-9, 18)), ((9, 20), (9.5, 28)), ((-3, 5), (-4, 0)),
               ((3, 5), (4, 0))),
    'pump':   ((0, 9.5), (0, 17.5), (0, 0), ((-8, 13), (-8, 17)), ((9, 15), (9, 21)), ((-4, 5), (-4, 0)),
               ((4, 5), (4, 0))),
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


def body(poses, pose, size, look, heads, pal, smile=False):
    """A player in a pose round (0, 0), the middle of the soles. Returns the pixels and {pixel: how dear it is to
    calm()}, for the head only."""
    hip, neck, chin, *arms, left, right = poses[pose]
    back = poses is KICK

    def at(q):
        return q[0] * size - .5, -q[1] * size

    def w(v):
        return max(1.9, v * size)
    fig = {}
    shirt, shirt_d, shirt_l, sleeve_long, sock, boot = look
    for side, (knee, foot) in ((1, right), (-1, left)):
        hx = (hip[0] + side * 1.9, hip[1])
        fig.update(thick([at(knee), at(foot)], KICKER['f' if side < 0 else 'F'] if back else sock[side > 0], w(2.5)))
        if back:                                     # bare knees, then white socks
            mid = tuple(a + (b - a) * .35 for a, b in zip(knee, foot))
            fig.update(thick([at(mid), at(foot)], sock[side > 0], w(2.5)))
        fig.update(thick([at(hx), at(knee)], (SHORTS, SHORTS_D)[side > 0], w(4)))
        fx, fy = at(foot)
        toe = {'dive': 0, 'leap': 0, 'fall': 0, 'lie': 0}.get(pose, side * 1.1 * size)
        fig.update(thick([(fx, fy), (fx + toe, fy)], boot, max(2.3, w(2.3))))

    def arm(side):
        (elbow, hand) = arms[side > 0]
        dx, dy = neck[0] - hip[0], neck[1] - hip[1]
        far = math.hypot(dx, dy)
        sh = (neck[0] + side * 3.3 * dy / far - dx / far * 1.6, neck[1] - side * 3.3 * dx / far - dy / far * 1.6)
        tone = shirt_d if side > 0 else shirt
        if sleeve_long:
            out = thick([at(sh), at(elbow), at(hand)], tone, w(2.9))
        else:
            dim = side > 0 and pose not in ('cheer', 'pump')
            out = thick([at(sh), at(elbow), at(hand)], KICKER['F' if dim else 'f'], w(2.5))
            out.update(thick([at(sh), at([a + (b - a) * .75 for a, b in zip(sh, elbow)])], tone, w(3.4)))
            out.update(thick([at(hand), at(hand)], KICKER['f'], w(3)))
        if sleeve_long:
            hx, hy = at(hand)
            x0, y0 = round(hx - 1.5), round(hy - 1.5)
            glove = (thick([(hx, hy), (hx, hy - .5)], GLOVE, 4.4) if size == 1 else
                     {(x0 + i, y0 + j): GLOVE for i in range(4) for j in range(4) if (i in (0, 3)) + (j in (0, 3)) < 2})
            low = max(y for _, y in glove)
            out.update({q: GLOVE_D if q[1] == low else c for q, c in glove.items()})
        return out
    # the shirt, its shaded side to the right
    nx, ny = at(neck)
    hx, hy = at((hip[0], hip[1] - .6))
    dx, dy = hx - nx, hy - ny
    far = math.hypot(dx, dy)
    trunk = {}
    for y in range(math.floor(min(ny, hy)) - 5, math.ceil(max(ny, hy)) + 6):
        for x in range(math.floor(min(nx, hx)) - 6, math.ceil(max(nx, hx)) + 7):
            u = ((x - nx) * dx + (y - ny) * dy) / far
            off = ((x - nx) * dy - (y - ny) * dx) / far
            if -.2 <= u <= far + .3 and abs(off) <= (4.1 if u < far * .6 else 3.6) * size:
                trunk[(x, y)] = shirt_d if off > 1.7 * size or u > far - .5 else shirt_l if off < -2.4 * size else shirt
    fig.update(trunk)
    for side in (1, -1):
        a = arm(side)
        fig.update({q: c for q, c in outlined(a, shirt_d).items() if q in a or fig.get(q) in (shirt, shirt_l)})
    rows = list(heads[size == 1])
    if smile:
        j, row = SMILE[size == 1]
        rows[j] = row
    wide, tall = len(rows[0]), len(rows)
    cx, cy = at((neck[0] + chin[0], neck[1] + chin[1]))
    x0, y0 = math.floor(cx - wide / 2 + 1.01), round(cy - tall + 1.5 + (1 if back else 0))
    head = {(x0 + i, y0 + j): c for (i, j), c in sprite(rows, pal).items()}
    dear = {q: 12 if c in (KEEPER['e'], KEEPER['m'], KEEPER['w']) else 5 for q, c in head.items()}
    if pose in ('dive', 'leap', 'push', 'cheer', 'pump'):     # the raised arm passes beside the head, not over the face
        fig.update(head)
    else:
        fig = {**fig, **head}
    out = outlined(fig, INK)
    for _ in (0, 1):                                 # no single specks of the goal between an arm and the head
        near = [q for x, y in out for q in ((x + 1, y), (x - 1, y)) if q not in out]
        out.update({(x, y): INK for x, y in near
                    if sum((x + i, y + j) in out for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))) >= 3})
    return out, dear


LOOKS = {'keeper': (ORANGE, ORANGE_D, ORANGE_L, True, (ORANGE, ORANGE_D), BOOT),
         'kicker': (PINK, PINK_D, PINK_L, False, (WHITE, WHITE_D), BOOT)}


def at_frame(timeline, k):
    """The last entry of [(frame, value)] that has begun."""
    return [v for f, v in timeline if f <= k][-1]


def keeper_at(k):
    """(pose, steps right of the middle, smiling) in frame k."""
    return at_frame([
        (0, ('ready', 0, False)), (2, ('sway_l', 0, False)), (5, ('ready', 0, False)), (6, ('sway_r', 0, False)),
        (10, ('ready', 0, False)), (12, ('sway_l', 0, False)), (STRIKE, ('read', 0, False)), (16, ('push', 1, False)),
        (18, ('leap', 0, False)), (NET, ('dive', -2, False)), (24, ('fall', 1, False)),
        (26, ('lie', 2, False)), (PICK, ('kneel', 6, False)),
        (34, ('hold', 7, True)), (ROLL - 1, ('bowl', 7, True)), (42, ('walk', 4, True)), (44, ('ready', 2, True)),
        (46, ('ready', 0, False))], k)


def kicker_at(k):
    """(pose, steps right of where he waits, height) in frame k."""
    return at_frame([
        (0, ('stand', 0, 0)), (4, ('breathe', 0, 0)), (8, ('step_l', 2, 0)), (10, ('step_r', 5, 0)),
        (12, ('swing', 7, 0)),
        (STRIKE, ('strike', 7, 0)), (16, ('follow', 7, 0)), (20, ('stand', 5, 0)), (22, ('pump', 5, 0)),
        (24, ('cheer', 5, 2)), (28, ('pump', 5, 0)), (30, ('cheer', 5, 0)), (36, ('pump', 5, 0)), (38, ('stand', 5, 0)),
        (40, ('step_r', 3, 0)), (42, ('step_l', 1, 0)), (44, ('stand', 0, 0))], k)


# ---- the ball

BALLS = {6: ['.wwww.', 'wwddww', 'dwddwd', 'wwwwww', 'wdwwdg', '.gwwg.'],
         5: ['.www.', 'wdwwd', 'wwwww', 'wwdwg', '.wgg.'],
         4: ['.ww.', 'wdww', 'wwwg', '.gg.'],
         3: ['ww.', 'wwg', '.gg']}
BALL_PAL = {'w': '#FFFFFF', 'g': '#C8CCEC', 'd': '#4C4C80'}


def ball_at(plan, k):
    """(x, y, width) of the ball in frame k, from its middle."""
    (sx, sy), (cx, cy) = plan.spot, plan.corner
    floor = plan.line - 2
    s = plan.size
    if k < STRIKE or k >= HOME:
        return sx, sy, 6
    if k < NET:
        u = (.05, .22, .42, .60, .76, .90)[k - STRIKE]
        mx, my = (28, 16) if plan.art else (29, 29)
        a, b, c = (1 - u) ** 2, 2 * u * (1 - u), u * u
        return a * sx + b * mx + c * cx, a * sy + b * my + c * cy, 6 if u < .3 else 5 if u < .7 else 4
    if k < DROP:
        return cx, cy, 4
    if k < PICK:                                     # down the net beside her gloves
        return cx + 1, cy + (floor - cy) * (.45 if k < FLOOR else 1), 4
    kx = plan.keeper[0]
    if k < ROLL - 1:
        pose, dx, _ = keeper_at(k)
        hx, hy = {'kneel': (9, 3), 'hold': (1, 5.5)}[pose]
        return kx + dx + hx * s, plan.line - hy * s, 4 if pose == 'kneel' else 5
    x0, y0 = kx + 7 - 9 * s, plan.line - 1
    u = (k // 2 * 2 - ROLL + 2) / (HOME - ROLL + 1)      # in steps of two frames: its patches stay calm
    return x0 + (sx - x0) * u, y0 + (sy - y0) * u, 4 if u < .2 else 5 if u < .7 else 6


def ball(plan, k):
    x, y, wide = ball_at(plan, k)
    x0, y0 = round(x - wide / 2 + .01), round(y - wide / 2 + .01)
    return {(x0 + i, y0 + j): c for (i, j), c in sprite(BALLS[wide], BALL_PAL).items()}


# ---- the stand

DUSK = '#34346C'
SKINS = ('#E8B088', '#B87850', '#8C5844', '#F0C4A0')
HAIRS = ('#2C2444', '#54384C', '#8C6448', '#3C3050', '#A89CA8')
CLOTHES = ('#5C6CA8', '#8C5C8C', '#4C8490', '#A07070', '#7470A8', '#98886C')
FLAGS = {'coral': ('#D86C6C', '#B05468'), 'gold': ('#D8AC5C', '#B08458'), 'teal': ('#58ACA8', '#44848C')}


def lift_at(x, k):
    """How high the hands are in the crowd at column x: 0 down, 1 half way, 2 up. One slow wave, from the corner
    where the ball goes in to the far side."""
    start = NET + 1 + 2 * (max(0, 63 - x) // 9)
    return 2 if start + 2 <= k < start + 10 else 1 if start <= k < start + 12 else 0


def crowd(plan, k):
    """Rows of people from the back of the stand to the front, muted, the far rows dimmer."""
    d = {}
    rows = list(range(plan.crowd, plan.wall + 1, 6))
    for y in range(plan.crowd + 2, plan.wall + 2):
        for x in range(N):
            d[(x, y)] = '#2C2C60'
    for r, top in enumerate(rows):
        for n in range(-1, 11):
            x = n * 7 + (r % 2) * 3 - 1
            pick = (n * 5 + r * 7 + n * n * r) % 60
            fade = .72 if plan.posts[0] - 3 < x < plan.posts[1] and top > plan.bar - 3 else .56
            hair, skin, cloth = (mix(c, DUSK, fade) for c in (HAIRS[pick % 5], SKINS[pick % 4], CLOTHES[pick % 6]))
            hand = mix(SKINS[pick % 4], DUSK, fade - .14)
            rise = (0, 1, 0, 0)[pick % 4] if r else 0
            y = top + rise
            if not plan.art and r == 0:
                up = 0                               # beside the clock nothing moves
            else:
                up = lift_at(x + 2, k)
            px = {}
            for j in range(4, 8):                    # shoulders
                for i in range(-1 if j > 4 else 0, 6 if j > 4 else 5):
                    px[(x + i, y + j)] = cloth
            for i, j in ((1, 0), (2, 0), (3, 0), (0, 1), (1, 1), (2, 1), (3, 1), (4, 1), (0, 2), (4, 2)):
                px[(x + i, y + j)] = hair
            for i, j in ((1, 2), (2, 2), (3, 2), (1, 3), (2, 3), (3, 3)):
                px[(x + i, y + j)] = skin
            if up and pick % 4 != 3:
                for side in (-1, 5):
                    for j in range(2 if up == 1 else -2, 5):
                        px[(x + side + (side // 4 if j < 1 else 0), y + j)] = hand if j < 2 else cloth
            d.update({q: c for q, c in px.items() if q[1] <= plan.wall})
    return d


def pennants(plan, k):
    """A few plain pennants and scarves held up in the crowd: they rise with the wave and sway slowly."""
    d = {}
    spots = ([(2, 23, 'gold'), (27, 19, 'coral'), (46, 17, 'teal'), (24, 36, 'teal'), (55, 37, 'gold')] if plan.art else
             [(2, 36, 'gold'), (26, 41, 'coral'), (46, 43, 'teal'), (57, 41, 'gold')])
    for x, y, tone in spots:
        up = lift_at(x, k)
        light, dark = (mix(c, DUSK, .06) for c in FLAGS[tone])
        y -= (0, 2, 4)[up] if plan.art or y > 40 else (0, 1, 3)[up]
        tip = (0, 1)[(k // 4) % 2] if up == 2 else 0
        for j in range(8):
            d[(x, y + j)] = mix('#A08C94', DUSK, .4)
        for i in range(7):
            half = 2.6 * (1 - i / 7)
            for j in range(5):
                if abs(j - 2) <= half:
                    d[(x + 1 + i, y + j + (tip if i > 3 else 0))] = light if j < 2 + (i < 2) else dark
    for x, y, tone in ([(34, 31, 'gold'), (8, 17, 'coral')] if plan.art else [(36, 39, 'gold')]):
        up = lift_at(x, k)
        y -= (0, 2, 4)[up]
        light, dark = (mix(c, DUSK, .10) for c in FLAGS[tone])
        for i in range(10):
            for j in range(2):
                d[(x + i, y + j + (1 if 2 < i < 7 else 0))] = light if i // 2 % 2 else dark
    return d


def lamps(plan):
    """Two banks of floodlights in the corners, steady, with a soft glow."""
    d = {}
    y = 10 if plan.art else 11
    for x in (1, 57):
        for yy in range(y - 4, y + 9):
            for xx in range(x - 4, x + 10):
                far = math.hypot(max(0, x - xx, xx - x - 5), max(0, y - yy, yy - y - 3))
                if 0 < far <= 3.2 and 0 <= xx < N and (plan.art or not 10 <= xx <= 54):
                    d[(xx, yy)] = ('glow', .34 * (1 - far / 3.8))
        for yy in range(y + 4, plan.crowd + 4):
            d[(x + 2, yy)] = d[(x + 3, yy)] = '#2C3060'
        for i in range(6):
            for j in range(4):
                d[(x + i, y + j)] = '#FFF4CC' if 0 < i < 5 and j % 2 == 0 else '#C8B8A0'   # long lamps: a grid of them makes a cross
    return d


# ---- the pitch and the goal

GRASS = ('#3CA850', '#359C4C')
MESH = '#E8ECFF'


def pitch(plan):
    d = {}
    stripes = [plan.grass, plan.line - 1, plan.line + 3, plan.line + 8, N]
    for y in range(plan.wall, plan.grass):
        for x in range(N):
            d[(x, y)] = ('#4C4C88', '#34386C', '#30346A', '#28305C')[y - plan.wall]
    for y in range(plan.grass, N):
        band = sum(y >= s for s in stripes)
        for x in range(N):
            c = GRASS[band % 2]
            if y < plan.line - 1:
                c = mix(c, '#1C5C50', .30)
            d[(x, y)] = mix(c, '#9CE070', .10) if y > plan.line + 4 else c
    for x in range(N):                               # the goal line, and the small box in front of it
        d[(x, plan.line)] = '#E4F4E0'
        if x > 4:
            d[(x, plan.line + 6)] = '#A8DCA4'
    for j in range(6):
        d[(9 - j, plan.line + j)] = '#A8DCA4'
    sx, sy = plan.spot
    for i in range(-3, 4):
        for j in (2, 3):
            if j == 2 or abs(i) < 3:
                d[(sx + i, sy + j)] = '#D8F0D4'
    return d


def bulge_at(k):
    return at_frame([(0, 0), (NET, .7), (NET + 1, 1), (DROP, .6), (DROP + 2, .3), (DROP + 4, 0)], k)


def net(d, plan, k):
    """A fine square mesh, closer at the back than at the posts; where the ball hits, it is pushed outward."""
    xa, xb = plan.posts
    foot = plan.line - 4
    push = bulge_at(k)
    cx, cy = plan.corner
    for y in range(plan.bar + 2, plan.line):
        for x in range(xa + 2, xb):
            side = min(1, max(0, (y - plan.bar) / (plan.line - plan.bar)))
            inset = 4 * side
            if y > foot and not (xa + 1 < x < xa + 2 + (plan.line - y) or xb - 1 - (plan.line - y) < x < xb):
                continue
            px, py = x - cx, y - cy
            far = math.hypot(px, py)
            near = max(0, 1 - far / 15) if push else 0
            pull = 1 - .62 * push * near             # the mesh opens out round the ball
            u, v = cx + px * pull, cy + py * pull
            if xa + inset <= x <= xb - inset:
                across = round((u - 39) * 1.0) % 4 == 0
            else:
                across = x in (round(xa + inset), round(xb - inset))
            line = across or round(v - plan.bar) % 4 == 0
            a = (.24 if line else .03) + (.46 * push * near if line else .10 * push * near)
            d[(x, y)] = mix(d[(x, y)], MESH, round(a, 2))
    for x in range(xa + 5, xb - 3):
        d[(x, foot)] = mix(d[(x, foot)], MESH, .40)


def goal(plan):
    d = {}
    xa, xb = plan.posts
    for x in range(xa, xb + 2):
        d[(x, plan.bar)] = '#FFFFFF'
        d[(x, plan.bar + 1)] = '#C4CCF0'
    for y in range(plan.bar, plan.line + 1):
        for x in (xa, xb):
            d[(x, y)] = '#FFFFFF'
            d[(x + 1, y)] = '#C4CCF0' if y > plan.bar else '#FFFFFF'
    return d


def score(k):
    """The game's line: the score, and a dot for each of his side's five kicks. The fourth fills with the goal, and
    both go back as the ball comes home."""
    out = {}
    new = at_frame([(0, 0), (NET + 3, .5), (NET + 4, 1), (42, .5), (43, 0)], k)
    digits = {}
    for s, share in (('2', 1 - new), ('3', new)):
        for q, c in text(s, 3, 2, '#FFFFFF').items():
            digits[q] = digits.get(q, 0) + share
    ink = text('-', 9, 2, '#FFFFFF')
    ink.update(text('2', 15, 2, '#FFFFFF'))
    plate = outlined({**ink, **{q: INK for q in digits}}, INK, diagonal=True)
    out.update(plate)
    out.update({q: mix(INK, '#FFFFFF', s) for q, s in digits.items()})
    for n, full in enumerate((1, 0, 1, new, 0)):
        x = 32 + n * 6
        dot = {(x + i, 2 + j): mix('#3C4080' if n != 1 else '#B04860', '#FFE04A', full)
               for i in range(5) for j in range(5) if (i in (0, 4)) + (j in (0, 4)) < 2}
        out.update(outlined(dot, INK))
    return out


def shadow(d, x, y, half, deep=.34):
    for j, less in ((-1, 1.5), (0, 0), (1, 1.5)):
        for i in range(round(-half + less), round(half - less) + 1):
            if (round(x) + i, y + j) in d:
                d[(round(x) + i, y + j)] = mix(d[(round(x) + i, y + j)], '#123C48', deep)


def compose(plan, k):
    d = {(x, y): stops_colour(SKY[plan.art], y) for y in range(N) for x in range(N)}

    def lay(px):
        d.update({p: c for p, c in px.items() if p in d})
    for p, c in lamps(plan).items():
        if p in d:
            d[p] = mix(d[p], '#FFE8B0', c[1]) if isinstance(c, tuple) else c
    lay(crowd(plan, k))
    lay({q: c for q, c in pennants(plan, k).items() if q[1] < plan.wall})
    lay(pitch(plan))
    net(d, plan, k)
    lay(goal(plan))
    if plan.art:
        lay(score(k))
    pose, dx, smile = keeper_at(k)
    if pose == 'dive' and not plan.art:
        dx = -1                                      # the nearer she is, the nearer the miss
    x, sole = plan.keeper[0] + round(dx * plan.size), plan.keeper[1]
    flat = pose in ('fall', 'lie')
    shadow(d, x - (2 if flat or pose in ('leap', 'dive') else 0), sole + 1, (13 if flat else 9) * plan.size)
    worth = {}

    def stand(fig, dear, x, y, hold=1):
        lay({(x + i, y + j): c for (i, j), c in fig.items()})
        worth.update({(x + i, y + j): hold * dear.get((i, j), {INK: 1.5, BOOT: 8, WHITE_D: 8}.get(c, 2))
                      for (i, j), c in fig.items()})
    fig, dear = body(KEEP, pose, plan.size, LOOKS['keeper'], KEEPER_HEAD, KEEPER, smile)
    stand(fig, dear, x, sole, 4 if pose == 'dive' else 1)
    bx, by, wide = ball_at(plan, k)
    if k < STRIKE or k >= ROLL - 1:
        shadow(d, bx + 1, round(by + wide / 2), wide / 2 + 1, .12 if ROLL - 1 <= k < HOME else .34)
    b = ball(plan, k)
    lay(b)
    worth.update(dict.fromkeys(b, 12))
    pose, dx, up = kicker_at(k)
    x, sole = plan.kicker[0] + round(dx * (1 if plan.art else .72)), plan.kicker[1]
    shadow(d, x, sole, 8 * plan.size)
    stand(*body(KICK, pose, plan.size, LOOKS['kicker'], KICKER_HEAD, KICKER), x, sole - up)
    return d, worth


# ---- comfort

def luma(c):
    r, g, b = rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


BEHIND, SPECK = 2, 350


def calm(frames, worth, step=11.9):
    """Where a pixel would turn lighter, darker and lighter again (or the other way) in three frames running, by
    `step` luma or more each time, one of them takes the colour it has a frame before or after, or a
    neighbour's: the choice nearest to its own colour that leaves no speck. worth: for each frame {pixel: how dear
    it is to change}, so eyes and mouth give way last (from Skate Park). Returns how many were changed."""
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
                        speck = SPECK * (max(0, 3 - kin) + 7 * (kin < 2)) + (9000 if apart else 0)
                        mark = ((far + 60) * worth[a].get(p, BEHIND) + speck + 250 * left), a, c
                        if left < len(now) and (best is None or mark < best):
                            best = mark
            if best is None:
                break
            frames[best[1]][p] = best[2]
            held += 1
    return held


def all_frames():
    """Both versions' frames, {art: frames}, fitted to one set of colours, then calmed."""
    out, worth = {}, {}
    for art in (False, True):
        drawn = [compose(Plan(art), k) for k in range(FRAMES)]
        out[art], worth[art] = [d for d, _ in drawn], [w for _, w in drawn]
    gk.fit_palette(out[False] + out[True], 236, keep=EXACT)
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
    v.anim('match', moving, role='light', lit=False)


# ---- sheets to look at

KEYS = (2, 12, STRIKE, 17, NET - 1, NET + 1, 30, 36)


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
    for i, (name, k) in enumerate((v, k) for v in shown for k in (2, NET + 1)):
        page.paste(shown[name][k], (12 + i * (2 * N + 12), 12))
        page.paste(shown[name][k].resize((2 * N, 2 * N), Image.NEAREST), (12 + i * (2 * N + 12), N + 24))
    page.save(os.path.join(folder, 'panel.png'))


EXACT = {INK, *KEEPER.values(), *KICKER.values(), *BALL_PAL.values(), ORANGE, ORANGE_D, ORANGE_L, SHORTS, SHORTS_D,
         GLOVE, GLOVE_D, PINK, PINK_D, PINK_L, WHITE, WHITE_D, BOOT, *GRASS}

if __name__ == '__main__':
    FITTED = all_frames()
    _, problems, code = gk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=EXACT,
                                 background={"gradient": [SKY[False][0][1], SKY[False][-1][1]]})
    sheets()
    low = min(contrast(rgb(t), rgb(stops_colour(SKY[False], y))) for t, rows in zip(TEXT, ((5, 16), (17, 25)))
              for y in range(*rows))
    print(f'text on the sky: {low:.2f}:1 at least')
    if low < MIN_TEXT_CONTRAST:
        problems = list(problems) + [f'text contrast {low:.2f}:1']
    gk.finish(problems, code)
