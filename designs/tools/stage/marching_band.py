"""marching-band: Marching Band, the sixth of Music II: Stage and Street. A school band on a football field in
the evening, under stadium lights: mown green grass, a chalk line, and bleachers with a soft, dim crowd. Three
teenagers face us in a uniform of our own (deep teal jackets with gold buttons, cream trousers with a gold
stripe, and teal hats with a gold chevron, a black peak and a coral plume): a twirler with a long black plait, a
sturdy sousaphone player with the big brass bell above his head and its tube round his body, and, in the art
version, a snare drummer with copper hair.

The story, once a loop: they mark time on the spot, left knee, right knee, all together. The twirler throws her
baton; it turns slowly, hangs and drops back into her hand, as the sousaphone tips and one soft glint of gold
slides across its bell. Then they march on as before.

The face keeps the evening sky behind the clock, with the stadium lights in the column to its left and the bell
in the column to its right; there the toss is a low one, under the date."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_kit as sk  # noqa: E402
from stage_kit import C, M, N, INK, lay, line, mirror, mix, moved, outlined, put, rect, sprite  # noqa: E402

SLUG = 'marching-band'
FRAMES = 48
SPEED = 200
META = {"title": "Marching Band", "category": "creative",
        "description": "A school band marks time under the stadium lights: a brass sousaphone gleams and a twirler "
                       "throws her baton. #music #marchingband #pixelart"}

SKY = [(0, '#0A1238'), (12, '#101C4C'), (26, '#1C2E68'), (40, '#2C4480')]
SOLES = {False: 62, True: 61}           # the row the marchers' soles stand on
STAND = {False: 27, True: 24}           # the first row of the bleachers
FIELD = {False: 46, True: 45}           # the first row of the grass
PLACE = {False: {'twirler': 14, 'sousa': 45}, True: {'twirler': 10, 'sousa': 33, 'drummer': 54}}

# ---- when things happen (frames)

STEP = [(0, 'left'), (4, 'stand'), (6, 'right'), (10, 'stand')]         # one bar of marking time
MARCH = [(a + 12 * i, p) for i in range(4) for a, p in STEP] + [(FRAMES, None)]
DIP, THROW, HANG, CATCH, DOWN = 14, 17, 23, 35, 40
ARM = [(0, 'hold'), (DIP, 'dip'), (THROW, 'up'), (CATCH, 'caught'), (DOWN, 'hold'), (FRAMES, None)]
# the baton in the air: (first frame, drawn pose, the row of its middle above the catching hand)
FLIGHT = [(THROW, 'steep', 7), (19, 'slant', 14), (21, 'flat', 19), (HANG, 'back', 22), (26, 'up', 22),
          (29, 'slant', 20), (31, 'flat', 15), (33, 'back', 11), (CATCH, None, 0), (FRAMES, None, 0)]
LOW = {7: -1, 14: 2, 19: 4, 22: 4, 20: 4, 15: 2, 11: 0}                    # the same toss on the face
TIP = [(0, 0), (22, 1), (24, 2), (26, 3), (37, 2), (39, 1), (41, 0), (FRAMES, None)]    # how far the sousaphone leans
GLINT = (23, 37)                        # when the glint starts and when it has crossed the bell


# ---- the uniform, as character grids

def uniform(skin, hair, skin_hi=6.6, hair_hi=4.6):
    return {'t': M('st_cloth_teal', 4.3), 'T': M('st_cloth_teal', 3.0), 'u': M('st_cloth_teal', 5.6),
            'y': M('st_brass', 7.8), 'Y': M('st_brass', 6.0), 'c': M('st_cloth_white', 8.4), 'd': M('st_cloth_white', 7.2),
            'D': M('st_cloth_white', 5.2), 'k': M('st_black', 2.4), 'K': M('st_black', 1.2), 'j': M('st_black', 5.6),
            'p': M('st_cloth_red', 7.2), 'P': M('st_cloth_red', 5.4), 'q': M('st_cloth_red', 8.4),
            'f': M(skin, skin_hi), 'F': M(skin, skin_hi - 1.8), 'h': M(hair, hair_hi), 'H': M(hair, hair_hi - 1.6),
            'L': M(hair, hair_hi + 3), 'e': C('#24121C'), 'm': M(skin, skin_hi - 3.0), 'w': M('st_cloth_white', 9.4)}


LEGS = {    # the middle is column 8
    False: {'stand': ['....ydddddddY....',
                      '....yddDdddDY....',
                      '....yddD.ddDY....',
                      '....yddD.ddDY....',
                      '....yddD.ddDY....',
                      '....yddD.ddDY....',
                      '....yddD.ddDY....',
                      '....yddD.ddDY....',
                      '....jkkK.jkkK....',
                      '...jkkkK.jkkkK...',
                      '...kkkkK.kkkkK...'],
            'right': ['....ydddddddY....',
                      '....yddDccccdY...',
                      '....yddDccccdY...',
                      '....yddD.cccdY...',
                      '....yddD.DDDD....',
                      '....yddD..ddY....',
                      '....yddD..jkK....',
                      '....yddD..jkkK...',
                      '....jkkK..kkkK...',
                      '...jkkkK.........',
                      '...kkkkK.........']},
    True: {'stand': ['.....yddddDY.....',
                     '.....yddDdDY.....',
                     '.....ydD.dDY.....',
                     '.....ydD.dDY.....',
                     '.....ydD.dDY.....',
                     '.....ydD.dDY.....',
                     '.....ydD.dDY.....',
                     '.....ydD.dDY.....',
                     '.....jkK.jkK.....',
                     '....jkkK.jkkK....',
                     '....kkkK.kkkK....'],
           'right': ['.....yddddDY.....',
                     '.....ydDcccdY....',
                     '.....ydDcccdY....',
                     '.....ydD.ccdY....',
                     '.....ydD.DDD.....',
                     '.....ydD..dY.....',
                     '.....ydD..jK.....',
                     '.....ydD..jkK....',
                     '.....jkK..kkK....',
                     '....jkkK.........',
                     '....kkkK.........']}}
WIDE = ['....tyyyT....',
        '..utttttttT..',
        '.uttytttytTT.',
        '.utttttttttT.',
        '..ttytttyTT..',
        '..tttttttTT..',
        '..ttytttyTT..',
        '..ccccycccD..',
        '..tttttttTT..']
SLIM = ['...tyyyT...',
        '..utttttT..',
        '.uttyttytT.',
        '..tttttttT.',
        '..ttyttyT..',
        '..ttttttT..',
        '...tyttT...',
        '...ccycD...',
        '..ttttttT..']
PLUME = {'mid': ['....qpp....',
                 '...qpppP...',
                 '...qpppP...',
                 '....ppP....',
                 '....ppP....'],
         'left': ['..qpp......',
                  '..qpppP....',
                  '...qppP....',
                  '....ppP....',
                  '....ppP....'],
         'right': ['......qpp..',
                   '....qpppP..',
                   '....qppP...',
                   '....ppP....',
                   '....ppP....']}
HAT = ['..yyyyyyY..',
       '..yttttTY..',
       '..tyttTyT..',
       '..utyTyTT..',
       '..uttyTTT..',
       '.kkjjjjkkK.']
FACES = {'twirler': ['LhffffffFhH',
                     'LhfefffeFhH',
                     'LhfefffeFhH',
                     'hhfffffFFhH',
                     'hhffmmmfFhH',
                     '.hhffffFhH.'],
         'up': ['LhfefffeFhH',
                'LhfefffeFhH',
                'LhffffffFhH',
                'hhfffffFFhH',
                'hhffmmmfFhH',
                '.hhffffFhH.'],
         'sousa': ['.LffffffFh.',
                   '.hfefffeFh.',
                   '.hfefffeFh.',
                   '.hffffffFh.',
                   '..ffffffF..',
                   '...ffffF...'],
         'drummer': ['LhffffffFhh',
                     'LhfefffeFhH',
                     'LhfefffeFhH',
                     'hhfffffFFhH',
                     'hhffmmmfFhH',
                     '.h.ffffF.H.']}
PLAIT = ['Lh', 'hH', 'Lh', 'hH', 'Lh', 'yy', 'LH']      # over her shoulder, tied with gold

LOOK = {'twirler': uniform('st_skin_b', 'st_hair_black', 6.8, 5.0), 'sousa': uniform('st_skin_d', 'st_hair_black', 8.0, 4.4),
        'drummer': uniform('st_skin_a', 'st_hair_copper', 6.4, 5.0)}


def limb(points, cell, width=2):
    out = {}
    for (xa, ya), (xb, yb) in zip(points, points[1:]):
        for x, y in line(xa, ya, xb, yb):
            for i in range(width):
                out[(x + i, y)] = cell
    return out


def hand(x, y, w):
    return {(x + i, y + j): w for i in (0, 1) for j in (0, 1)}


def marcher(who, k, art):
    """A marcher without arms or instrument: (legs, body and head), each relative to (middle, collar)."""
    look, slim = LOOK[who], who != 'sousa'
    step = sk.pose_at(MARCH, k)[0]
    legs = LEGS[slim]['stand' if step == 'stand' else 'right']
    low = sprite(legs, look, -8, 9)
    if step == 'left':
        low = moved(mirror(sprite(legs, look), 17), -8, 9)
    body = sprite(SLIM if slim else WIDE, look, -5 if slim else -6, 0)
    head = sprite(FACES['up' if who == 'twirler' and THROW <= k < CATCH else who], look, -5, -6)
    hat = HAT if art else HAT[:4] + HAT[5:]
    head.update(sprite(hat, look, -5, -6 - len(hat)))
    nod = {'stand': 'mid', 'left': 'left', 'right': 'right'}[step]
    plume = PLUME[nod] if art else PLUME[nod][:2] + PLUME[nod][4:]
    head.update(sprite(plume, look, -5, -6 - len(hat) - len(plume)))
    return low, body, head


# ---- the baton: white ends two pixels across and a mid-tone shaft, in poses drawn by hand

BATON = {'steep': ((-2, 5), (2, -5)), 'slant': ((-4, 4), (4, -4)), 'flat': ((-5, 1), (5, -1)), 'back': ((-4, -4), (4, 4)),
         'up': ((1, -6), (-1, 5))}


def baton(pose, x, y, art):
    (xa, ya), (xb, yb) = BATON[pose]
    if not art:
        xa, ya, xb, yb = (round(v * .8) for v in (xa, ya, xb, yb))
    out = {(x + i, y + j): C('#8E98B4') for i, j in line(xa, ya, xb, yb)}
    for i, j in ((xa, ya), (xb, yb)):
        for a in (0, 1):
            for b in (0, 1):
                out[(x + i + a - (i < 0), y + j + b - (j < 0))] = C('#FFFFFF')
    return out


def twirler(k, art):
    look = LOOK['twirler']
    low, body, head = marcher('twirler', k, art)
    arm = sk.pose_at(ARM, k)[0]
    fig = {**low, **body, **head}
    fig.update(sprite(PLAIT, look, -6, 0))
    t, dark, w = look['t'], look['T'], look['w']
    left = limb([(-6, 2), (-7, 5), (-5, 7)], look['u'])                    # one hand on her hip
    left.update(hand(-5, 7, w))
    fig.update(outlined(left))
    fig.update(sprite(PLAIT, look, -6, -1))
    bat = {}
    if arm in ('hold', 'dip'):
        d = 1 if arm == 'dip' else 0
        right = limb([(4, 2), (6, 5 + d), (7, 4 + d)], dark)
        right.update(hand(7, 2 + d, w))
        bat = baton('up', 8, (-1 if art else 0) + d, art)
    else:
        right = limb([(4, 2), (7, 0), (8, -4)] if art else [(4, 2), (6, 5), (8, 4)], dark)
        hx, hy = (8, -6) if art else (9, 2)
        right.update(hand(hx, hy, w))
        if arm == 'caught':
            bat = baton('steep', hx + 2, hy - 4 if art else hy - 3, art)
    out = outlined(fig)
    if bat:
        out.update(outlined(bat))
    out.update(outlined(right))
    for a, (f0, pose, up) in enumerate(FLIGHT[:-1]):
        if pose and f0 <= k < FLIGHT[a + 1][0]:
            air = baton(pose, 10 if up == 11 else 11, -6 - up, True) if art else baton(pose, 12, -4 - LOW[up], False)
            out.update(air if art else outlined(air))
    return moved(out, PLACE[art]['twirler'], SOLES[art] - 19)


# ---- the sousaphone

def tube(points, width, hi=7.6):
    """A brass tube along a smooth line: lit on its upper left, dark below. width: the same, or (first, last)."""
    out, best = {}, {}
    wa, wb = width if isinstance(width, tuple) else (width, width)
    path = curve(points)
    for n, (x, y) in enumerate(path):
        r = (wa + (wb - wa) * n / (len(path) - 1)) / 2
        for i in range(math.floor(x - r) - 1, math.ceil(x + r) + 1):
            for j in range(math.floor(y - r) - 1, math.ceil(y + r) + 1):
                d = math.hypot(i + .5 - x, j + .5 - y)
                if d <= r and d < best.get((i, j), 99):
                    best[(i, j)] = d
                    side = ((x - i - .5) * .6 + (y - j - .5) * .8) / r
                    out[(i, j)] = M('st_brass', hi if side > .15 else hi - 1.6 if side > -.4 else hi - 3.4)
    return out


def curve(points, steps=14):
    """A smooth line through points (Catmull-Rom)."""
    p = [points[0]] + list(points) + [points[-1]]
    out = []
    for i in range(1, len(p) - 2):
        for s in range(steps):
            t = s / steps
            out.append(tuple(.5 * (2 * p[i][d] + (p[i + 1][d] - p[i - 1][d]) * t
                                   + (2 * p[i - 1][d] - 5 * p[i][d] + 4 * p[i + 1][d] - p[i + 2][d]) * t * t
                                   + (3 * p[i][d] - p[i - 1][d] - 3 * p[i + 1][d] + p[i + 2][d]) * t ** 3) for d in (0, 1)))
    return out + [points[-1]]


def bell(cx, cy, rx, ry, k):
    """The bell from the front: a bright rolled rim, and a cone going down to a dark throat set low and to the
    side the tube comes from, with the two soft fans of light that polished brass shows."""
    out = {}
    a, b = GLINT
    at = -1.5 + 3.0 * (k - a) / (b - a) if a <= k <= b else None
    for x in range(math.floor(cx - rx) - 1, math.ceil(cx + rx) + 2):
        for y in range(math.floor(cy - ry) - 1, math.ceil(cy + ry) + 2):
            u, v = (x + .5 - cx) / rx, (y + .5 - cy) / ry
            d = math.hypot(u, v)
            if d > 1:
                continue
            deep = math.hypot(u, v - 1 / ry)
            fan = math.cos(2 * (math.atan2(v - .16, u + .06) + .95))
            if d > 1 - 1.5 / min(rx, ry):
                s = 8.2 - 1.7 * max(0, u * .5 + v * .8)
            elif deep < .26:
                s = .8
            elif deep < .40:
                s = 2.8
            else:
                s = 4.6 + 1.5 * deep + 1.5 * max(0, fan) ** 2 - .9 * max(0, -fan)
            if at is not None and deep >= .26:
                s += 3.2 * math.exp(-((u * .8 + v * .6 - at) / .3) ** 2)
            out[(x, y)] = M('st_brass', round(2 * min(9.8, s)) / 2)
    return out


def sousaphone(k, art):
    look = LOOK['sousa']
    low, body, head = marcher('sousa', k, art)
    tip = sk.pose_at(TIP, k)[0] if art else 0
    u, w, dark = look['u'], look['w'], look['T']
    if art:
        bx, by, rx, ry = 8.5 - tip, -30.5 + tip // 2, 9.6, 9.6
        neck = [(7.5, 0), (9.6, -6), (10.5 - tip * .5, -14), (9.5 - tip, -22)]
    else:
        bx, by, rx, ry = 15.5, -33, 4.6, 8.2
        neck = [(7.5, 0), (10.5, -7), (13.8, -16), (15.4, -25)]
    out = outlined(tube([(-5, 8), (-9.2, 4), (-8.6, -1), (-3, -3), (4, -2.5)], 2.8, 6.4))      # behind his back
    out.update(outlined(tube(neck, (3.2, 5.4))))
    out.update(outlined(bell(bx, by, rx, ry, k)))
    out.update(outlined({**low, **body, **head}))
    far = limb([(5, 2), (7, 5), (6, 7)], dark)
    out.update(outlined(far))
    out.update(outlined(tube([(7.5, -1), (8.2, 3), (5.5, 7.6), (0, 9.6), (-5.5, 8.6), (-8.4, 5.5)], 3.2)))     # round his front
    out.update(tube([(7.5, -1), (5, -1.5), (2, -1.5)], 1.3, 8))                # the pipe to his lips
    near = limb([(-7, 2), (-7, 5), (-4, 6)], u)
    near.update(hand(-3, 5, w))
    valves = {(x, 4): M('st_chrome', 8.4) for x in (0, 2, 4)}
    valves.update({(x, y): M('st_chrome', 5.6) for x in (0, 2, 4) for y in (5, 6)})
    out.update(valves)
    out.update(outlined(near))
    out.update(hand(6, 5, w))
    return moved(out, PLACE[art]['sousa'], SOLES[art] - 19)


# ---- the drummer (art only)

SNARE = ['..wwwwwwww..',
         '.wwwwwwwwww.',
         'yywwwwwwwwyY',
         'pyyyyyyyyyyP',
         'pppypppypppP',
         'pppypppypPPP',
         'pppypppypPPP',
         'yyyyyyyyyyYY',
         '.YYYYYYYYYY.']


def drummer(k, art):
    look = LOOK['drummer']
    low, body, head = marcher('drummer', k, art)
    step = sk.pose_at(MARCH, k)[0]
    out = outlined({**low, **body, **head})
    out.update(outlined(sprite(SNARE, look, -6, 5)))
    for side, beat in ((-1, 'left'), (1, 'right')):
        up = 0 if step == beat else 2 if step == 'stand' else 3
        sx = -6 if side < 0 else 5
        arm = limb([(sx, 2), (sx + side * 2, 4), (sx + side * 2, 5 - up // 2)], look['u' if side < 0 else 'T'])
        hx, hy = sx + side, 4 - up // 2
        stick = {q: M('st_wood', 7.0) for q in line(hx - side, hy, hx - side * 5, hy + 2 - up)}
        out.update(outlined(arm))
        out.update(stick)
        out.update(hand(hx if side < 0 else hx, hy, look['w']))
    return moved(out, PLACE[art]['drummer'], SOLES[art] - 19)


# ---- the ground

CROWD = ['#6E5A72', '#4C5C8C', '#7A5C5C', '#3F6C7C', '#5C4C80', '#84705E', '#48507C']
FACES_FAR = ['#A8806C', '#7C5A54', '#C09880', '#66484C']


def ground(art):
    f = {}
    sk.sky(f, SKY)
    for x, y in (((3, 4), (4, 19), (53, 19)) if art else ((2, 21), (8, 17))):
        put(f, x, y, C('#8C9CCC'))
    top, grass = STAND[art], FIELD[art]
    night = '#1A2654'
    for y in range(top, grass):                                             # the bleachers, in rows of four
        for x in range(N):
            put(f, x, y, C(mix('#202C5C', '#2C3A6C', ((y - top) // 4) % 2)))
    rng = random.Random(8)
    for row, y in enumerate(range(top + 1, grass, 4)):                      # people as soft dim shapes
        for x in range(-2 + row % 2 * 2, N, 5):
            if rng.random() < .12:
                continue
            body, skin = mix(rng.choice(CROWD), night, .58), mix(rng.choice(FACES_FAR), night, .55)
            j = rng.randint(0, 1)
            rect(f, x + j, y + 2, x + j + 3, min(grass - 1, y + 3), C(body))
            rect(f, x + j + 1, y, x + j + 2, y + 1, C(skin))
    rect(f, 0, top - 1, N - 1, top - 1, C('#34447C'))                       # the top rail, and the front wall
    rect(f, 0, grass - 2, N - 1, grass - 1, C('#16204A'))
    for y in range(grass, N):
        for x in range(N):
            lane = sum(y - grass >= row for row in (3, 7, 12)) % 2          # mown in bands
            put(f, x, y, M('st_foliage', 4.9 + .6 * lane, .5))
    rect(f, 0, grass + 2, N - 1, grass + 2, C('#C4DCB0'))
    return f


def lamps(f, x, y, foot):
    """A bank of stadium lights on its mast, x and y its top left."""
    for j in range(y + 7, foot):
        put(f, x + 4, j, C('#3C4874'))
        put(f, x + 5, j, C('#222C58'))
    rect(f, x, y, x + 9, y + 6, C('#34406E'))
    for i in (1, 4, 7):
        for j in (1, 4):
            rect(f, x + i, y + j, x + i + 1, y + j + 1, C('#FFF8DC'))


def halo(f, x, y, calm_side):
    """The soft light round the bank, on the sky only; on the face it has faded out before the clock."""
    for (a, b), p in list(f.items()):
        if b >= 30 or p[0] != 'c':
            continue
        d = math.hypot(a - x - 4.5, (b - y - 3) * 1.1)
        s = max(0, 1 - d / 13) ** 1.4 * .5
        if calm_side:
            s *= min(1, max(0, (12 - a) / 6))
        if s > .02:
            f[(a, b)] = C(mix(p[1], '#C4D4F4', round(s * 24) / 24))


def shadow(f, cx, y, half):
    for x in range(cx - half, cx + half + 1):
        for j, less in ((0, 1), (1, 0), (2, 3)):
            if abs(x - cx) <= half - less:
                put(f, x, y + j, M('st_foliage', 3.0, .3))


def frames(art):
    still = ground(art)
    at = (53, 3) if art else (1, 3)
    halo(still, *at, not art)
    lamps(still, *at, STAND[art])
    for who, cx in PLACE[art].items():
        shadow(still, cx, SOLES[art], 9 if who == 'sousa' else 7)
    out = []
    for k in range(FRAMES):
        f = dict(still)
        if art:
            lay(f, drummer(k, art))
        lay(f, sousaphone(k, art), twirler(k, art))
        out.append(sk.render(f, [], k))
    return out


KEEP = {INK, '#FFFFFF'}


def paint(v):
    sk.press(v, FITTED[v.art])


if __name__ == '__main__':
    FITTED = sk.settle({art: frames(art) for art in (False, True)}, KEEP)
    _, problems, code = sk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=KEEP, skies={'the evening sky': SKY})
    for version in ('face', 'art'):
        sk.key_frames(SLUG, (0, 5, 8, THROW + 1, 22, 27, 32, CATCH + 2), version)
        sk.every_frame(SLUG, version)
    sk.panel_view(SLUG, (0, HANG + 3))
    sk.finish(problems, code)
