"""lion-dance: a lion dance on poles in a square at night on the Lunar New Year.

A southern lion of our own, red and gold: a big head with a single gold horn, a fur crest
and ears, a round mirror on its forehead among gold scrolls, a fur brow with the lids'
lashes through it, big eyes that look where it is going and blink, a gold nose, and a
mouth that opens on its teeth over a fur beard; behind it a long cloth of gold-edged
scales with fur along its spine and hem and a plume of a tail. Two performers are inside,
their legs showing in red trousers to match, with fur cuffs and soft black shoes. It
dances on four red poles with brass plates, two for each stand, in front of a hall whose
grey-blue brick wall and tiled roof run across the back, red lanterns hung under its
eaves. Below the leap, the band in the troupe's black jackets with gold collars and red
sashes: a drummer behind the big red drum, sticks going, and a cymbal player standing
clear of the poles between the right-hand pair. A string of firecrackers lies on the
paving outside each outer pole. On the face a big red lantern hangs in each top corner
beside the clock; in the art version a string of lanterns crosses the sky, big ones at
the ends and small ones further in, high enough for the lion to turn beneath them.

The story, 20 frames at 200 ms, the second half the first one mirrored: on the left poles
the lion crouches and gathers itself as the drum rolls, springs, turns in the air to face
out at the top of its leap, its legs tucked under its head and its cloth and tail flung
out to one side (both sticks and the cymbals raised), comes down on the right poles facing
back the way it came, and lands as the drum and cymbals crash and the firecrackers there
go off in a small burst; it tosses its head one way and the other, blinks, and gathers
itself to leap back. On the face the poles are short and the whole leap stays below the
date; in the art version the poles stand tall and it leaps high into the sky between the
lanterns.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lanterns_kit as lk  # noqa: E402
from lanterns_kit import M, C, N  # noqa: E402

SLUG = 'lion-dance'
FRAMES = 20
SPEED = 200
HALF = FRAMES // 2
META = {"title": "Lion Dance", "category": "holiday",
        "description": "A red and gold lion leaps from pole to pole over the drum on a lantern-lit night of the "
                       "Lunar New Year. #lunarnewyear #liondance #pixelart"}

# ---- the lion's head, 15 x 14 (16 with the jaw dropped): the horn, the fur crest and ears,
# the forehead with its round mirror and gold scrolls, the fur brow, big eyes under heavy
# lids, the gold nose, a row of teeth, the mouth and the beard. Drawn looking right (its
# pupils toward where it is going); 'front' looks straight out.
_TOP = ['.......Y.......',
        '..W...WGW...W..',
        '.WwW.WRRRW.WwW.',
        'WRRWWRRmRRWWRRW',
        'WRRGRRmMmRRGRRW',
        'WRRRGRRmRRGRRRW']
# the brow's fur, with the upper lids' lashes standing up through it, then the eyes
_EYES = {'look': ['.WLWLWRRRWLWLW.',
                  'RLLLLRRRRRLLLLR',
                  'REEEPRRRRREEEPR',
                  'REEPPRGYGREEPPR',
                  '.qEEqGYYYGqEEq.'],
         'front': ['.WLWLWRRRWLWLW.',
                   'RLLLLRRRRRLLLLR',
                   'REPPERRRRREPPER',
                   'REPPERGYGREPPER',
                   '.qEEqGYYYGqEEq.'],
         'blink': ['.WWWWWRRRWWWWW.',
                   'RRRRRRRRRRRRRRR',
                   'RLRRLRRRRRLRRLR',
                   'RqLLqRGYGRqLLqR',
                   '.LqLqGYYYGqLqL.']}
_SHUT = ['.RTTTTTTTTTTTR.',
         '.qOOOOOtOOOOOq.',
         '..WWWWWWWWWWW..']
_OPEN = ['.RTTTTTTTTTTTR.',
         '.qOOOOOOOOOOOq.',
         '.qOOOOOtOOOOOq.',
         '..RTTTTTTTTTR..',
         '...WWWWWWWWW...']


def head_rows(eyes='look', mouth=False):
    return _TOP + _EYES[eyes] + (_OPEN if mouth else _SHUT)


HEAD_LEGEND = {
    'K': M('lacquer', 0.8, 0.3), 'L': M('ink', 1.6, 0.3), 'P': M('ink', 0.6, 0.2),
    'R': M('silk', 5.6, 0.8), 'q': M('silk', 3.2, 0.6),
    'G': M('gilt', 6.2, 0.8), 'Y': M('gilt', 8.2, 0.9), 'm': M('gilt', 5.0, 0.8),
    'W': M('paper', 8.6, 0.9), 'w': M('paper', 6.4, 0.7),
    'E': M('paper', 9.6, 0.8), 'O': M('lacquer', 1.6, 0.4), 'T': M('paper', 9.0, 0.8),
    't': M('rose', 7.0, 0.8), 'M': C('#F4FAFF'),
}
HEAD_W = 15

# ---- the lion's poses, facing right, in its own frame: x 0 is the rear pole's left
# column and the front pole stands at x 16; y -1 is the row its soles stand on. Each
# performer's legs are (hip, knee, foot) for the far leg and the near one; head: the
# column of its left edge and the row of its bottom; body: the cloth's top at its rump and
# at its neck, and its hem at the rump and the neck; tail: (x, y) of its tip.
SPAN = 16
POSES = {
    'stand': dict(rear=[((-1, -6), (-1, -4), (-1, -1)), ((2, -6), (2, -4), (2, -1))],
                  front=[((14, -6), (14, -4), (14, -1)), ((17, -6), (17, -4), (17, -1))],
                  head=(9, -6), body=((-3, -12), (10, -14), (-3, -7), (10, -7)), tail=(-6, -16)),
    'crouch': dict(rear=[((-1, -4), (0, -3), (-1, -1)), ((2, -4), (3, -3), (2, -1))],
                   front=[((14, -4), (15, -3), (14, -1)), ((17, -4), (18, -3), (17, -1))],
                   head=(9, -4), body=((-3, -10), (10, -12), (-3, -5), (10, -5)), tail=(-6, -13)),
    'launch': dict(rear=[((0, -6), (-2, -3), (-4, 0)), ((3, -6), (1, -3), (-1, 0))],
                   front=[((14, -7), (16, -6), (15, -4)), ((17, -7), (19, -6), (18, -4))],
                   head=(10, -8), body=((-2, -11), (11, -15), (-2, -6), (11, -8)), tail=(-5, -13)),
    'reach': dict(rear=[((0, -7), (-2, -7), (-4, -6)), ((3, -7), (1, -7), (-1, -6))],
                  front=[((14, -6), (16, -3), (16, 0)), ((17, -6), (19, -3), (19, 0))],
                  head=(9, -5), body=((-2, -14), (10, -12), (-2, -8), (10, -6)), tail=(-5, -15)),
    'land': dict(rear=[((-1, -3), (0, -2), (-1, -1)), ((2, -3), (3, -2), (2, -1))],
                 front=[((14, -3), (15, -2), (14, -1)), ((17, -3), (18, -2), (17, -1))],
                 head=(9, -3), body=((-3, -9), (10, -11), (-3, -4), (10, -4)), tail=(-6, -11)),
}


def segment(a, b):
    """The pixels of a line from a to b, end included."""
    (x0, y0), (x1, y1) = a, b
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    return [(int(round(x0 + (x1 - x0) * i / n)), int(round(y0 + (y1 - y0) * i / n))) for i in range(n + 1)]


def draw_leg(px, hip, knee, foot, far):
    """A performer's leg: trousers matching the lion's red down to a fur cuff, and a soft
    black shoe pointing forward; 2 px wide."""
    line = segment(hip, knee) + segment(knee, foot)[1:]
    d = 1.4 if far else 0.0
    for j, (x, y) in enumerate(line[:-1]):
        cuff = j == len(line) - 2
        steep = True
        if j + 1 < len(line):
            steep = abs(line[j + 1][1] - y) >= abs(line[j + 1][0] - x)
        for i in range(2):
            p = (x + i, y) if steep else (x, y + i)
            px[p] = M('paper', 7.6 - d, 0.8) if cuff else M('silk', (6.2 if i == 0 else 5.0) - d, 0.7)
    fx, fy = foot
    for i in range(3):
        px[(fx + i, fy)] = M('ink', (3.0 if i < 2 else 2.0) - (0.8 if far else 0), 0.6)


def draw_body(px, body, tail):
    """The cloth from the rump to the head: red with rows of gold scales, fur along the
    spine and the hem, and the tail turned up at the rump."""
    (rtx, rty), (ftx, fty), (rhx, rhy), (fhx, fhy) = body
    tops = {}
    for x in range(rtx, ftx + 1):
        t = (x - rtx) / max(1, ftx - rtx)
        top = int(round(rty + (fty - rty) * t - 1.6 * math.sin(math.pi * min(1.0, t * 1.15))))
        hem = int(round(rhy + (fhy - rhy) * t))
        if x == rtx:
            top += 2
        tops[x] = top
        for y in range(top, hem + 1):
            u, w = x - rtx, y - top
            if y == top:
                p = M('paper', 8.4 if x % 2 else 7.0, 0.9)
            elif y == hem:
                p = M('paper', 7.4 if x % 2 == 0 else 6.0, 0.8)
            else:
                # scales: gold edges in a lattice, each scale four wide and three deep,
                # every other row of them set half a scale along
                r = w - 1
                c = (u + 2 * ((r // 3) % 2)) % 4
                rr = r % 3
                if rr == 0 and c == 0:
                    p = M('gilt', 4.6, 0.8)
                elif rr == 1 and c in (1, 3):
                    p = M('gilt', 5.6, 0.8)
                elif rr == 2 and c == 2:
                    p = M('gilt', 6.8, 0.8)
                else:
                    p = M('silk', 6.0 - 0.3 * r, 0.8)
            px[(x, y)] = p
    # the tail: a short thick plume from the rump, red and gold, and a round tuft of fur
    tx, ty = tail
    base = (rtx, tops[rtx] + 1)
    pts = segment(base, (tx + 1, ty + 1))
    for j, (x, y) in enumerate(pts):
        px[(x, y)] = M('silk', 5.4, 0.8)
        px[(x + 1, y)] = M('gilt', 5.4, 0.8)
    for (dx, dy, st) in ((0, 0, 8.8), (1, 0, 8.0), (-1, 0, 7.0), (0, -1, 8.2), (-1, 1, 6.4), (0, 1, 7.2),
                         (1, -1, 7.4)):
        px[(tx + dx, ty + dy)] = M('paper', st, 0.9)


def draw_head(px, x0, y_bottom, eyes='look', mouth=False, tilt=0):
    """The head with its left edge at x0 and its bottom (the beard, mouth shut) on row
    y_bottom; an open mouth drops the jaw two rows below that. tilt: the crown, forehead
    and brow moved that many px along (+1 forward), as the head tosses."""
    rows = head_rows(eyes, mouth)
    y0 = y_bottom - len(head_rows(eyes, False)) + 1
    for j, row in enumerate(rows):
        sh = tilt if j <= len(_TOP) else 0
        for i, ch in enumerate(row):
            if ch in HEAD_LEGEND:
                px[(x0 + i + sh, y0 + j)] = HEAD_LEGEND[ch]


def lion_side(pose, eyes='look', mouth=False, head_off=(0, 0, 0)):
    """The lion side on, facing right, in its own frame: {(x, y): material}."""
    P = POSES[pose]
    px = {}
    for hip, knee, foot in (P['rear'][0], P['front'][0]):
        draw_leg(px, hip, knee, foot, True)
    draw_body(px, P['body'], P['tail'])
    for hip, knee, foot in (P['rear'][1], P['front'][1]):
        draw_leg(px, hip, knee, foot, False)
    hx, hy = P['head']
    draw_head(px, hx + head_off[0], hy + head_off[1], eyes, mouth, head_off[2])
    return px


# The lion turning in the air, seen from the front: its head, and under it the front
# performer's legs tucked up, knees out wide, in the trousers' red.
FRONT_LEGS = ['..sRRr...rRRs..',
              '.sRRRc...cRRRs.',
              '..scC.....Ccs..',
              '..kKk.....kKk..']
FRONT_LEGEND = {'s': M('silk', 4.0, 0.7), 'R': M('silk', 6.2, 0.7), 'r': M('silk', 5.0, 0.7),
                'c': M('paper', 6.0, 0.8), 'C': M('paper', 7.6, 0.8), 'k': M('ink', 2.0, 0.6),
                'K': M('ink', 3.0, 0.6)}
# Behind the head the cloth swings out to one side as it turns, drawn as the side poses
# draw it (facing right, its neck at x 13 behind the head, its rump at x 0), with the tail
# flung out past the rump and the rear performer's legs tucked under the cloth, only
# their shoes and cuffs peeking out below its hem.
FLARE_BODY = ((0, -17), (13, -14), (0, -11), (13, -8))
FLARE_TAIL = (-3, -18)
FLARE_LEGS = [((3, -10), (5, -9), (3, -8)), ((7, -9), (9, -8), (7, -7))]


def lion_front(eyes='front', mouth=False, flare=1):
    """The lion facing out, its shoes' soles on row -1 and its head's middle at x 7; its
    cloth swings out behind the head on the side `flare` (+1 right, -1 left)."""
    side = {}
    draw_leg(side, *FLARE_LEGS[0], True)
    draw_body(side, FLARE_BODY, FLARE_TAIL)
    draw_leg(side, *FLARE_LEGS[1], False)
    px = {}
    for (x, y), p in side.items():
        # the cloth's neck at x 13 sits behind the head's edge (x 13 or x 1)
        px[(26 - x if flare > 0 else x - 12, y)] = p
    for j, row in enumerate(FRONT_LEGS):
        for i, ch in enumerate(row):
            if ch in FRONT_LEGEND:
                px[(i, j - len(FRONT_LEGS))] = FRONT_LEGEND[ch]
    draw_head(px, 0, -len(FRONT_LEGS) - 1, eyes, mouth)
    return px


# ---- the dance, one half: on the left poles facing right, it crouches, springs, turns
# in the air to face out, comes down on the right poles facing back, shakes its head and
# blinks. The second half is the same from the right, mirrored.
# Each step: (pose, eyes, mouth, head offset, forward shift, rise); pose 'front' is the turn.
STEPS = [
    ('stand', 'look', False, (0, 0, 0), 0, 0),
    ('crouch', 'look', False, (0, 0, 0), 0, 0),
    ('crouch', 'look', False, (0, 1, 0), 0, 0),
    ('launch', 'look', True, (0, 0, 0), 3, 2),
    ('front', 'front', False, (0, 0, 0), None, 4),
    ('reach', 'look', False, (0, 0, 0), 3, 5),
    ('land', 'look', True, (0, 0, 0), 0, 0),
    ('stand', 'look', True, (1, -1, 1), 0, 0),
    ('stand', 'look', False, (-1, 0, -1), 0, 0),
    ('stand', 'blink', False, (0, 0, 0), 0, 0),
]


# ---- the scene: four poles, two for each stand, symmetric about the panel's middle

POLES = [6, 22, 40, 56]           # each pole's left column (two wide)
# top: the row of the poles' plates; rise: how high the lion is off them at each step of
# STEPS (on the face it stays below the date; in the art version it leaps into the sky)
FACE = dict(top=49, rise=[s[5] for s in STEPS])
ART = dict(top=36, rise=[0, 0, 0, 4, 10, 5, 0, 0, 0, 0])


def lay(v):
    return ART if v.art else FACE


def lion_frames(v):
    """n frames of the lion's pixels, lit by the scene."""
    L = lay(v)
    out = []
    for k in range(v.n):
        half, s = divmod(k, HALF)
        pose, eyes, mouth, off, fwd, rise = STEPS[s]
        # first half: facing right from the left poles; second: the mirror
        right = half == 0
        if pose == 'front':
            px = lion_front(eyes, mouth, 1 if right else -1)
            ox, f, fwd = (31 if right else 32) - 7, 1, 0
        else:
            px = lion_side(pose, eyes, mouth, off)
            # on the left poles it faces right, on the right poles left: before the turn
            # it faces where it is going, after it where it came from
            if right == (s < 4):
                ox, f = POLES[0], 1
            else:
                ox, f = POLES[3] + 1, -1
        dy = -L['rise'][s]
        placed = {}
        for (x, y), p in px.items():
            X, Y = ox + f * (x + fwd), L['top'] + y + dy
            if 0 <= X < N and 0 <= Y < N:
                placed[(X, Y)] = p
        out.append({(x, y): v.colour(p, x, y, k) for (x, y), p in placed.items()})
    return out


lk.register_ramps({
    # skin, warm brown: the musicians' faces and hands
    'skin': ['#1E120C', '#2E1C12', '#42291A', '#5A3824', '#744A30', '#8E5E3E', '#A8744E', '#C08A60',
             '#D6A276', '#E8BA90'],
})

# ---- the hall across the back of the square: a tiled roof with its ridge's ends curled
# up, the eaves on row EAVE hung with lanterns, a wall of grey-blue brick between red
# pillars; a stone step, then the paving.
RIDGE, EAVE, STEP, GROUND = 39, 44, 57, 58
PILLARS = [0, 62]
EAVE_LANTERNS = [2, 61]


def hall(v):
    for x in range(N):
        for y in range(RIDGE, EAVE):
            if y == RIDGE:
                if not 3 <= x <= 60:
                    continue
                p = M('tile', 5.6, 0.9)
            else:
                p = M('tile', 2.0 + (1.0 if x % 3 == 0 else 0) + 0.3 * (y - RIDGE), 0.8)
            v.base.put(x, y, p)
        v.base.put(x, EAVE, M('tile', 5.2, 0.9))           # the tile ends, lit
        v.base.put(x, EAVE + 1, M('teak', 0.8, 0.4))       # the shadow under the eaves
        for y in range(EAVE + 2, STEP):
            if any(px <= x <= px + 1 for px in PILLARS):
                p = M('lacquer', 4.6 if x in PILLARS else 3.2, 0.8)
            else:
                # brick in courses, the joints a step darker
                course = (y - EAVE) // 2
                joint = (y - EAVE) % 2 == 0 or (x + 3 * (course % 2)) % 6 == 0
                p = M('greybrick', 3.0 + 0.6 * lk.noise(x // 6 + course, course, 3) - (0.6 if joint else 0), 0.8)
            v.base.put(x, y, p)
        v.base.put(x, STEP, M('greybrick', 4.6, 0.9))
    for (x, y, st) in ((2, RIDGE - 1, 6.4), (1, RIDGE - 2, 7.2), (61, RIDGE - 1, 6.4), (62, RIDGE - 2, 7.2)):
        v.base.put(x, y, M('tile', st, 0.9))               # the ridge's ends curl up
    # small red lanterns under the eaves
    for x in EAVE_LANTERNS:
        for (px, py), c in lk.lantern(x, EAVE + 1, 'S', cord=0).items():
            v.base.put(px, py, C(c))
        lk.Light(x, EAVE + 4, 9.0, 1.3, None, tint=0.8).apply(v)


def ground(v):
    for y in range(GROUND, N):
        for x in range(N):
            v.base.put(x, y, M('paving', 2.0 + 0.5 * lk.noise(x // 4 + (y % 2) * 2, y // 2, 2) + 0.1 * (y - GROUND),
                               0.9))


def poles(v):
    L = lay(v)
    for x in POLES:
        for y in range(L['top'] + 1, GROUND + 1):
            v.base.put(x, y, M('lacquer', 6.0, 0.8))
            v.base.put(x + 1, y, M('lacquer', 3.6, 0.6))
        # the plate on top, brass, lit on its upper face
        for i in range(-1, 3):
            v.base.put(x + i, L['top'], M('brass', 6.4 if i < 1 else 5.0, 0.9))
        v.base.put(x - 1, L['top'] + 1, M('brass', 2.6, 0.6))
        v.base.put(x + 2, L['top'] + 1, M('brass', 2.2, 0.6))


# The big drum on its stand at the front, seen a little from above: its head, the brass
# rims studded with nails, the red lacquered barrel with a gold band.
DRUM_X, DRUM_TOP = 26, 54
DRUM = ['..gggggggg..',
        '.wWWWWWWWWw.',
        '.gbGbGGbGbg.',
        'rRRRRRRRRRRr',
        'rRYYYYYYYYRr',
        'rRRRRRRRRRRr',
        '.gbGbGGbGbg.',
        '.t........t.',
        't..........t']
DRUM_LEGEND = {'w': M('paper', 6.6, 0.6), 'W': M('paper', 8.0, 0.6), 'g': M('brass', 2.6, 0.5),
               'G': M('brass', 4.2, 0.5), 'b': M('brass', 6.6, 0.5), 'r': M('lacquer', 3.2, 0.5),
               'R': M('lacquer', 5.4, 0.5), 'Y': M('gilt', 5.0, 0.5), 't': M('teak', 3.4, 0.5)}


def drum(v):
    lk.sprite(v, DRUM_X, DRUM_TOP, DRUM, DRUM_LEGEND)


# The band, in the troupe's black jackets with gold collars and red sashes, drawn plainly
# and facing out: the drummer behind the drum, and the cymbal player off to its right.
BAND_LEGEND = {'h': M('ink', 2.0, 0.6), 'H': M('ink', 4.0, 0.7), 'f': M('skin', 5.8, 0.8),
               'F': M('skin', 4.4, 0.7), 'J': M('ink', 4.0, 0.8), 'j': M('ink', 7.0, 0.8),
               'B': M('gilt', 6.6, 0.8), 'R': M('silk', 6.0, 0.8), 'T': M('ink', 2.6, 0.6),
               'S': M('ink', 1.0, 0.5),
               'k': M('skin', 6.4, 0.8), 's': M('paper', 6.8, 0.8),
               'c': M('brass', 5.0, 0.9), 'C': M('brass', 7.4, 0.9), 'x': C('#FFF6D8')}
DRUMMER = ['.....HH.....',
           '....hhhh....',
           '....hffh....',
           '....fffF....',
           '.....fF.....',
           '...jJBBJj...',
           '..jJJJBJJj..',
           '..jRRRRRRj..']
DRUMMER_X, DRUMMER_Y = 26, 46
# The drummer's left arm in each position (the right is its mirror): x, y in the sprite's
# grid, and what the pixel is (j sleeve, k hand, s stick). 2: raised high, 1: lifted,
# 0: striking the drumhead.
ARM = {2: [(3, 5, 'j'), (2, 4, 'j'), (2, 3, 'k'), (1, 2, 's'), (1, 1, 's'), (0, 0, 's')],
       1: [(2, 6, 'j'), (1, 5, 'j'), (1, 4, 'k'), (1, 3, 's'), (2, 2, 's')],
       0: [(2, 7, 'j'), (2, 8, 'k'), (3, 8, 's'), (4, 9, 's')]}
# Each hand per frame of a half: it rolls as the lion crouches, both sticks go up as it
# springs and come down together as it lands, then the beat goes on.
LEFT = [0, 0, 1, 2, 2, 1, 0, 0, 1, 1]
RIGHT = [1, 1, 0, 2, 2, 1, 0, 1, 1, 0]

# The cymbal player stands on the paving between the right-hand poles, clear of them and
# of the drummer, facing out: drawn without arms, which each beat adds.
CYMBALS = ['....HHH....',
           '...hhhhh...',
           '...hfffh...',
           '....fFf....',
           '.....F.....',
           '...jJBJj...',
           '...jJBJj...',
           '...jRRRj...',
           '...jJJJj...',
           '...TT.TT...',
           '...TT.TT...',
           '...TT.TT...',
           '..SSS.SSS..']
CYMBALS_X, CYMBALS_Y = 43, 50


def _disc(cx, cy, hot='C'):
    """A cymbal held face on: a small brass disc, its boss lit."""
    return [(cx, cy - 1, 'c'), (cx - 1, cy, 'c'), (cx, cy, hot), (cx + 1, cy, 'c'), (cx, cy + 1, 'c')]


def _pair(pts):
    """Arm pixels for the left side and their mirror on the right."""
    w = len(CYMBALS[0]) - 1
    return pts + [(w - x, y, ch) for (x, y, ch) in pts]


# the cymbals held out at the chest, raised high, or brought together in front of it,
# damped (shut) or struck (clash, with a glint)
_TOGETHER = [(2, 6, 'j'), (3, 6, 'k'), (8, 6, 'j'), (7, 6, 'k'),
             (4, 5, 'c'), (5, 5, 'C'), (6, 5, 'c'), (4, 6, 'C'), (5, 6, 'C'), (6, 6, 'C'),
             (4, 7, 'c'), (5, 7, 'C'), (6, 7, 'c')]
CLASH = {'open': _pair([(3, 5, 'k')] + _disc(1, 5)),
         'up': _pair([(2, 5, 'j'), (1, 4, 'k')] + _disc(1, 2)),
         'shut': _TOGETHER,
         'clash': _TOGETHER + [(5, 6, 'x'), (4, 5, 'C'), (6, 7, 'C')]}
# held out as the lion crouches (a damp on the roll), raised as it springs and turns,
# struck as it lands
CYMBAL_BEAT = ['open', 'open', 'shut', 'up', 'up', 'up', 'clash', 'shut', 'open', 'open']


def stamp(px, x0, y0, rows):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in BAND_LEGEND:
                px[(x0 + i, y0 + j)] = BAND_LEGEND[ch]


def drummer_frames(v):
    out = []
    for k in range(v.n):
        s = k % HALF
        px = {}
        stamp(px, DRUMMER_X, DRUMMER_Y, DRUMMER)
        for st, mirror in ((LEFT[s], False), (RIGHT[s], True)):
            for (x, y, ch) in ARM[st]:
                X = DRUMMER_X + (len(DRUMMER[0]) - 1 - x if mirror else x)
                px[(X, DRUMMER_Y + y)] = BAND_LEGEND[ch]
        out.append({(x, y): v.colour(p, x, y, k) for (x, y), p in px.items()})
    return out


def cymbal_frames(v):
    out = []
    for k in range(v.n):
        s = k % HALF
        px = {}
        stamp(px, CYMBALS_X, CYMBALS_Y, CYMBALS)
        for (x, y, ch) in CLASH[CYMBAL_BEAT[s]]:
            px[(CYMBALS_X + x, CYMBALS_Y + y)] = BAND_LEGEND[ch]
        out.append({(x, y): (p[1] if p[0] == 'c' else v.colour(p, x, y, k)) for (x, y), p in px.items()})
    return out


def corner_lanterns(v):
    """On the face a red lantern hangs in each top corner beside the clock; in the art
    version a string of them crosses the sky, small ones further in, hung high so the lion
    turns beneath them."""
    n = v.n
    frames = [dict() for _ in range(n)]
    if v.art:
        hang = [(3, 0.0, 'M', 1), (14, 0.3, 'XS', 0), (49, 0.8, 'XS', 0), (60, 0.5, 'M', 1)]
        x0, y0, x1, sag = -4, 0, 67, 2.0
    else:
        hang = [(5, 0.0, 'L', 2), (59, 0.5, 'L', 2)]
        x0, y0, x1, sag = -2, 0, 65, 0.6
    for (x, y) in lk.cord(x0, y0, x1, y0, sag):
        if 0 <= x < N and 0 <= y < N:
            v.back.put(x, y, M('ink', 3.4, 0.5))
    for (x, phase, size, cord) in hang:
        ay = int(math.floor(lk.cord_y(x, x0, y0, x1, y0, sag))) + 1
        r = lk.lantern_rmid(size, cord)
        leans = lk.sway(n, 1.0, r, cycles=1, phase=phase, speed_ms=SPEED)
        fr, centres = lk.swinging_lantern(n, x, ay, size, cord=cord, leans=leans, lag=0.05)
        for k in range(n):
            frames[k].update(fr[k])
        lk.lantern_light(centres, 10.0 if size == 'L' else 7.0, 1.2, tint=0.9).apply(v)
    return frames


# ---- firecrackers: a short string on the paving each side, which goes off once as the
# lion lands on that side: a flash, sparks and red paper flying, then a puff of smoke that
# rises and thins. One small burst a side a loop, never a strobe.
CRACKERS = {'right': (59, 61, 6), 'left': (4, 61, 16)}       # centre and the frame it goes off
SPARK = ['#FFF8E0', '#FFE07A', '#FFAE3A', '#E2602A']           # white-hot .. ember
SMOKE = ['#6A6070', '#4E4858', '#3A3646']
# each frame of a burst after it goes off: (dx, dy, colour)
BURST = [
    [(0, 0, SPARK[0]), (-1, 0, SPARK[1]), (1, 0, SPARK[1]), (0, -1, SPARK[1]), (0, -2, SPARK[2]),
     (-2, -1, SPARK[3]), (2, -1, SPARK[3]), (3, 0, SPARK[1]), (3, -1, SPARK[2])],
    [(-3, -2, SPARK[2]), (3, -3, SPARK[2]), (-1, -4, SPARK[3]), (1, -3, SPARK[1]), (4, -1, SPARK[3]),
     (0, -1, SMOKE[0]), (1, -1, SMOKE[0]), (-2, -4, '#C8302C'), (2, -5, '#E2483A')],
    [(-1, -2, SMOKE[0]), (0, -2, SMOKE[0]), (1, -2, SMOKE[1]), (0, -3, SMOKE[1]), (-4, -3, SPARK[3]),
     (-3, -3, '#962026'), (3, -4, '#B2242A')],
    [(0, -4, SMOKE[2]), (1, -4, SMOKE[2]), (0, -5, SMOKE[2]), (-3, -2, '#76151E')],
]


def cracker_strings(v):
    """The strings on the paving outside the outer poles, red crackers braided on a fuse
    running off the panel's edge, a few spent ones beside."""
    for side, (cx, cy, _) in CRACKERS.items():
        d = 1 if side == 'right' else -1
        marks = [(i, 1, M('silk', 6.4 if i % 2 else 4.6, 0.8)) for i in range(-2, 5)]
        marks += [(dx, dy, M('silk', 4.0, 0.7)) for (dx, dy) in ((-4, 0), (2, 2))]
        for (dx, dy, p) in marks:
            lk.put(v, cx + d * dx, cy + dy, p)


def cracker_frames(v):
    frames = [dict() for _ in range(v.n)]
    for side, (cx, cy, k0) in CRACKERS.items():
        d = 1 if side == 'right' else -1
        for j, burst in enumerate(BURST):
            k = (k0 + j) % v.n
            for (dx, dy, c) in burst:
                if 0 <= cx + d * dx < N:
                    frames[k][(cx + d * dx, cy + dy)] = c

        def fl(k, k0=k0):
            return {0: 1.0, 1: 0.45}.get((k - k0) % v.n, 0.0)
        lk.Light(cx + d, cy - 1, 7.0, 1.6, fl, tint=0.8, colour='#7A3A10').apply(v)
    return frames


def paint(v):
    lk.sky(v, lk.night_sky(horizon=RIDGE), stars=10 if v.art else 0, star_y=30, seed=5,
           glow_at=(32, RIDGE + 2, 28, '#4A2856'))
    hall(v)
    ground(v)
    poles(v)
    drum(v)
    cracker_strings(v)
    crackers = cracker_frames(v)
    # the square's own warm light from below, on the lion and the band
    lk.Light(31.5, 62, 24.0, 0.5, None, tint=0.15, colour=lk.LANTERN_TINT).apply(v)
    lanterns = corner_lanterns(v)
    v.anim('lanterns', lanterns, lit=False)
    v.anim('drummer', drummer_frames(v), lit=False)
    v.anim('cymbals', cymbal_frames(v), lit=False)
    v.anim('lion', lion_frames(v), lit=False)
    v.anim('crackers', crackers, lit=False)


def moments(frames=(0, 2, 3, 4, 5, 6, 7, 9), name='zoom-moments'):
    """8x zooms of the story's key frames, face and art, in rows of four."""
    import json
    import pathlib
    from PIL import Image
    from lib import render_frames
    for sub, suffix in (('', ''), ('art', '-art')):
        path = os.path.join(lk.DESIGNS, SLUG, sub, 'scene.json')
        sc = json.loads(pathlib.Path(path).read_text())
        fr = render_frames(sc)
        cols = 4
        rows = (len(frames) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * 520 - 8, rows * 520 - 8), (40, 40, 40))
        for i, k in enumerate(frames):
            im = Image.fromarray(fr[k].astype('uint8')).resize((512, 512), Image.NEAREST)
            sheet.paste(im, ((i % cols) * 520, (i // cols) * 520))
        out = os.path.join(lk.DESIGNS, SLUG, name + suffix + '.png')
        sheet.save(out)
        print('wrote', out)


def calm_margin():
    """How near anything that changes on the face comes to the clock's space (x 12-52,
    y 4-24): the brief keeps it at least a pixel clear."""
    import json
    import pathlib
    import numpy as np
    from lib import render_frames
    sc = json.loads(pathlib.Path(os.path.join(lk.DESIGNS, SLUG, 'scene.json')).read_text())
    fr = np.array(render_frames(dict(sc, device_text=[]))).astype(int)
    moving = np.any(fr != fr[0], axis=(0, 3))
    ys, xs = np.nonzero(moving)
    x0, y0, x1, y1 = lk.CALM
    d = [max(x0 - x, x - x1, 0, y0 - y, y - y1) for x, y in zip(xs, ys)]
    i = int(np.argmin(d))
    print(f'face calm: nearest change {d[i]} px from the clock space, at ({xs[i]}, {ys[i]})')


def strip20(scale=3):
    """Every frame of the loop, face and art, five to a row (the kit's strip shows 16)."""
    import json
    import pathlib
    from PIL import Image
    from lib import render_frames
    for sub, suffix in (('', ''), ('art', '-art')):
        sc = json.loads(pathlib.Path(os.path.join(lk.DESIGNS, SLUG, sub, 'scene.json')).read_text())
        fr = render_frames(sc)
        w = 64 * scale
        sheet = Image.new('RGB', (5 * (w + 4) - 4, 4 * (w + 4) - 4), (40, 40, 40))
        for k, f in enumerate(fr):
            im = Image.fromarray(f.astype('uint8')).resize((w, w), Image.NEAREST)
            sheet.paste(im, ((k % 5) * (w + 4), (k // 5) * (w + 4)))
        out = os.path.join(lk.DESIGNS, SLUG, 'strip20' + suffix + '.png')
        sheet.save(out)
        print('wrote', out)


if __name__ == '__main__':
    lk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    calm_margin()
    moments()
    strip20()
