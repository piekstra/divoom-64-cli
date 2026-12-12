"""surf-rock: Surf Rock, the fourth of Music II: Stage and Street. Blue dusk on a surf beach, the last teal and
lemon light along the horizon and the first stars out. A woman in her forties with short dark curls, a striped
shirt and rolled shorts sits barefoot on a driftwood log by a small bonfire and plays an electric guitar of our
own shape, cream with a coral plate. Surfboards stand in the sand behind her, their edges lit by the fire.
The art version raises the wave behind them, adds a third board and, across the fire, a friend with grey hair
and a mustard jersey who taps a hand drum.

The story, once a loop: she strums in held poses and nods, and the fire breathes. A wave rises behind, its pale
lip curls over, and she lifts her arm; as it breaks she brings the arm down through the strings with her head
back, and a few sparks float up. The water slides up the sand as a pale sheet, slides back, and all is calm.

The face keeps the dusk sky behind the clock, with one board in the column to its left and the wave low."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw  # noqa: E402
import stage_kit as sk  # noqa: E402
from stage_kit import C, M, N, INK, lay, line, mix, moved, outlined, put, rect, sprite  # noqa: E402

SLUG = 'surf-rock'
FRAMES = 48
SPEED = 200
META = {"title": "Surf Rock", "category": "creative",
        "description": "Blue dusk on a surf beach: a guitarist plays by a driftwood fire while a wave curls in "
                       "behind her surfboards. #music #surf #pixelart"}

SKY = [(0, '#0A1238'), (12, '#10245A'), (25, '#1C4878'), (30, '#2E8090'), (34, '#86BC94'), (37, '#E6DC8C')]
ART_SKY = [(0, '#0A1238'), (8, '#10245A'), (19, '#1C4878'), (25, '#2E8090'), (29, '#86BC94'), (32, '#E6DC8C')]

FEET = 60                   # the row her soles rest on
GX = {False: 17, True: 12}  # the left of her shoulders, on the face and in the art version
FIRE = {False: (52, 59), True: (43, 60)}    # the middle of the fire's foot

# ---- when things happen (frames)

RAISE, SWING, BREAK, REST = 19, 25, 26, 35
TIMELINE = [(0, 'down'), (3, 'up'), (6, 'nod'), (9, 'up'), (12, 'down'), (15, 'up'), (RAISE, 'raise'), (SWING, 'swing'),
            (BREAK, 'big'), (REST, 'up'), (38, 'nod'), (41, 'up'), (44, 'nod'), (46, 'up'), (FRAMES, None)]
WAVE = [(0, None), (12, 0), (14, 1), (16, 2), (18, 3), (20, 4), (22, 5), (BREAK, 6), (27, 7), (29, 8), (31, 9),
        (33, 10), (35, None), (FRAMES, None)]
SHEET = {29: 1, 30: 2, 31: 3, 32: 4, 33: 5, 34: 5, 35: 6, 36: 6, 37: 5, 38: 5, 39: 4, 40: 3, 41: 2, 42: 1}
FLAME = [(0, 'a'), (4, 'b'), (8, 'a'), (12, 'c'), (16, 'a'), (20, 'b'), (24, 'a'), (BREAK, 'tall'), (32, 'a'),
         (36, 'c'), (40, 'a'), (44, 'c'), (FRAMES, None)]
TAP = [(0, 'l'), (3, 'r'), (6, 'l'), (9, 'r'), (12, 'l'), (15, 'r'), (RAISE, 'both'), (BREAK, 'l'), (29, 'r'),
       (32, 'l'), (REST, 'r'), (38, 'l'), (41, 'r'), (44, 'l'), (46, 'r'), (FRAMES, None)]


# ---- the guitarist, as character grids; column 0 is the left of her shoulders

G = {'H': M('st_hair_black', 4.4, .3), 'L': M('st_hair_black', 7.2, .3), 'j': M('st_hair_black', 2.8, .3),
     'f': M('st_skin_c', 6.0, .4), 'F': M('st_skin_c', 4.4, .4), 'e': C('#24121C'), 'm': C('#96303A'), 's': C('#A04A38'),
     't': C('#FFF0DC'), 'b': M('st_cloth_blue', 4.2, .4), 'B': M('st_cloth_blue', 2.8, .4),
     'w': M('st_cloth_teal', 7.6, .3), 'W': M('st_cloth_teal', 5.8, .3),
     'd': M('st_denim', 4.4, .4), 'D': M('st_denim', 3.0, .4), 'h': M('st_drum', 6.2, .2),
     'c': M('st_cloth_white', 7.0, .3), 'C': M('st_cloth_white', 5.0, .3), 'p': M('st_drum', 5.6, .2), 'q': M('st_drum', 3.4, .2),
     'g': M('st_chrome', 8.0, .1), 'n': M('st_wood', 8.0, .2), 'N': M('st_wood', 5.6, .2), 'y': M('st_brass', 8.0, .1), 'k': C('#3A2028')}

HEAD = ['...HHH.HH....',
        '.HHLLHHLLHH..',
        '.HLHHHHHHLHH.',
        'HHHHLLHHHHHHH',
        'HLHHffffHLLH.',
        '.HHffffffHHHH',
        '.HHfefffefHH.',
        '.jHfffffffHj.',
        '..yfsfffsfy..',
        '...ffmmmFF...',
        '....ffFFF....']
BACK = ['...HHHHHH....',
        '.HHLLHHHHHH..',
        'HHLHffffHLHH.',
        'HHHffffffHHH.',
        'HHHeefffeeHH.',
        '.HHfffffffHj.',
        '.HjffmttmfHj.',
        '..jfffmmfFj..',
        '...yfffffy...',
        '....FFFFF....',
        '....ffFFF....']
TORSO = ['..bbbffFbbB..',
         '.bbbbbbbbbbB.',
         '.wwwwwwwwwWW.',
         '.bbbbbbbbbBB.',
         '.wwwwwwwwwWW.',
         '..bbbbbbbbB..',
         '..wwwwwwwWW..',
         '..bbbbbbbbB..',
         '..wwwwwwwWW..']
LEGS = ['.....ddddddddddd.......',
        '...dddddddddddddddd....',
        '..dddddddDDDdddddddd...',
        '..ddddddD...Ddddddddd..',
        '..ddddd......Ddddddd...',
        '..ffffF.......ffffF....',
        '..ffffF.......ffffF....',
        '...fffF........fffF....',
        '...fffF........fffF....',
        '...ffF.........fffF....',
        '..fffF..........fffF...',
        '.fffffF.........ffffff.',
        'ffffffF.........fffffff']
GUITAR = ['.........................pp..',
          '.......................ppppp.',
          '......................npppq..',
          '....................nnkqq....',
          '..................nkNN.......',
          '.........cc.....nnNN.........',
          '........cccc..nkNN...........',
          '...ccc..ccccnnNNccc..........',
          '.ccccccccppnnNNcccC..........',
          '.ccccccccppkkpcccCC..........',
          'cccccccpkkppppcC.............',
          'ccccggpppkkpccC..............',
          'cccccggpppccccC..............',
          '.cgccccccccccC...............',
          '..cccgcCCCC..................',
          '....CCC......................']
HIP = 18                    # rows from the top of her head to the top of her legs


def limb(points, ch, width=3):
    """An arm as cells: straight pieces from point to point, `width` columns wide; 'bw' for a striped sleeve."""
    out = {}
    for (xa, ya), (xb, yb) in zip(points, points[1:]):
        for x, y in line(xa, ya, xb, yb):
            for i in range(width):
                out[(x + i, y)] = G[('b' if y % 2 else 'w') if ch == 'bw' else ch]
                out[(x + i, y + 1)] = G[('w' if y % 2 else 'b') if ch == 'bw' else ch]
    return out


ARM = {     # the strumming arm: sleeve, forearm, hand
    'up': ([(0, 12), (-3, 15)], [(-3, 17), (3, 18)], (5, 17)),
    'down': ([(0, 12), (-3, 15)], [(-3, 17), (2, 20)], (4, 21)),
    'nod': ([(0, 12), (-3, 15)], [(-3, 17), (2, 20)], (4, 21)),
    'raise': ([(0, 12), (-4, 12)], [(-6, 10), (-7, 4)], (-8, 0)),
    'swing': ([(0, 12), (-4, 13)], [(-6, 14), (-5, 17)], (-4, 18)),
    'big': ([(0, 12), (-3, 15)], [(-3, 17), (5, 22)], (7, 23)),
}


def guitarist(pose, art):
    fig = {}
    fig.update(sprite(LEGS, G, -4, HIP))
    fig.update(sprite(TORSO, G, 0, 11))
    if pose == 'nod':
        fig.update(sprite(HEAD, G, 0, 1))
    else:
        fig.update(sprite(BACK if pose == 'big' else HEAD, G, 0, 0))
    fig.update(limb([(9, 12), (12, 17)], 'bw'))
    fig.update(limb([(13, 18), (15, 15)], 'F', 2))
    fig.update(outlined(sprite(GUITAR, G, -5, 9), C('#2A1A26')))
    fig.update({q: G['f'] for q in ((15, 13), (16, 12), (17, 12), (16, 13), (17, 14), (18, 13))})
    fig.update({q: G['F'] for q in ((15, 14), (16, 15))})
    sleeve, fore, (hx, hy) = ARM[pose]
    arm = limb(fore, 'f', 2)
    arm.update({(hx + i, hy + j): G['f'] for i in range(3) for j in range(3) if (i, j) not in ((2, 2), (2, 0))})
    arm.update(limb(sleeve, 'bw'))
    if pose == 'raise':                                                     # the plectrum between her fingers
        arm[(hx + 2, hy)] = G['t']
    fig.update(outlined(arm, C('#2A1A26')))
    fig = sk.rim(fig, (1, 0), 1.8)
    return outlined(moved(fig, GX[art], FEET + 1 - HIP - len(LEGS)))


# ---- the friend with the drum (art only)

P = {'H': M('st_hair_grey', 6.0, .3), 'f': M('st_skin_e', 7.0, .4), 'F': M('st_skin_e', 4.8, .4), 'e': C('#1A0C14'),
     'm': C('#4A2028'), 'y': M('st_cloth_gold', 5.0, .4), 'Y': M('st_cloth_gold', 3.6, .4),
     'd': M('st_denim', 4.2, .4), 'D': M('st_denim', 2.8, .4), 'w': M('st_cloth_white', 7.6, .3),
     'r': M('st_wood', 5.4, .4), 'R': M('st_wood', 3.6, .4), 'q': M('st_cloth_teal', 6.0, .3)}
FRIEND = ['...HHHHH....',
          '..HHHHHHH...',
          '..HffffFH...',
          '..fefefFf...',
          '..fffffFf...',
          '..fHHHHFF...',
          '...HmmHH....',
          '....HHH.....',
          '..yyHHHyY...',
          '.yyyyyyyyY..',
          '.yyyyyyyyY..',
          '.yyyyyyyyY..',
          '.yyyyyyyyY..',
          '.yyyyyyyyY..',
          '.yyyyyyyyY..',
          '.ddddddddDD.',
          'dddddddddddD',
          'ddddDDDDdddD',
          'ddddDDDDdddD',
          '.fff....FFF.']
DRUM = ['.wwwwww.',
        'wwwwwwww',
        'rqrqrqrR',
        'rrrrrrRR',
        '.rrrrRR.',
        '..rrRR..',
        '.rrrrRR.']
PX, PY = 51, 38


def friend(tap):
    out = sprite(FRIEND, P, 0, 0)
    out.update(outlined(sprite(DRUM, P, 1, 13), C('#2A1A26')))
    for side, x0, hand, lift in ((-1, 0, 2, tap == 'r'), (1, 9, 6, tap == 'l')):     # a hand rests or is raised
        up = 4 if tap == 'both' else 2 if lift else 0
        arm = {}
        for x, y in line(x0, 9, x0 + side, 12 - up // 2):
            arm[(x, y)] = arm[(x + 1, y)] = P['Y']
        for x, y in line(x0 + side, 13 - up // 2, hand, 13 - up):
            arm[(x, y)] = arm[(x + 1, y)] = P['f']
        out.update(arm)
        out.update({(x, y + 1): C('#2A1A26') for x, y in arm if (x, y + 1) not in arm and y > 8 and 0 < x < 10})
    return outlined(moved(sk.rim(out, (-1, 0), 1.8), PX, PY))


# ---- the fire

FLAMES = {
    'a': ['......o......',
          '......oo.....',
          '.....ooo.....',
          '....ooooo....',
          '....oaaoo.o..',
          '.o.ooaaaoooo.',
          '.ooooaaaaooo.',
          'oooaaayaaaooo',
          'ooaaayyyaaaoo',
          'ooaayyyyyaaoo',
          'ooaayywyyaaoo',
          'ooaayywwyaaoo',
          '.ooayywwyao..',
          '...oaywwao...'],
    'b': ['.............',
          '....o........',
          '....oo.......',
          '....oooo.....',
          '...ooaoo.....',
          '.o.oaaaoo.oo.',
          '.oooaaaaoooo.',
          'oooaayaaaooo.',
          'ooaaayyyaaaoo',
          'ooaayyyyyaaoo',
          'ooaayywyyaaoo',
          'ooaayywwyaaoo',
          '.ooayywwyao..',
          '...oaywwao...'],
    'c': ['.............',
          '........o....',
          '.......oo....',
          '.....oooo....',
          '.....ooaoo...',
          '.oo.ooaaao.o.',
          '.ooooaaaaooo.',
          '.oooaaayaaooo',
          'ooaaayyyaaaoo',
          'ooaayyyyyaaoo',
          'ooaayywyyaaoo',
          'ooaayywwyaaoo',
          '.ooayywwyao..',
          '...oaywwao...'],
    'tall': ['......o......',
             '.....ooo.....',
             '.....oooo....',
             '....ooaoo....',
             '....oaaaoo.o.',
             '.oooaaaaoooo.',
             'oooaayyaaooo.',
             'ooaaayyyaaooo',
             'ooaayyyyyaaoo',
             'ooaayywyyaaoo',
             'ooaayywwyaaoo',
             'ooaayywwyaaoo',
             '.ooayywwyao..',
             '...oaywwao...']}
HEAT = {'o': C('#E8542C'), 'a': C('#FF9A34'), 'y': C('#FFD65C'), 'w': C('#FFF4B8')}
BREATH = {'a': .80, 'b': .72, 'c': .74, 'tall': 1.0}


def blaze(k):
    """How strongly the fire shines: each held shape has its own level, eased into over the frames round it."""
    return sum(BREATH[sk.pose_at(FLAME, (k + i) % FRAMES)[0]] for i in range(-2, 3)) / 5


def fire(k, art):
    fx, fy = FIRE[art]
    out = sprite(FLAMES[sk.pose_at(FLAME, k)[0]], HEAT, fx - 6, fy - 14)
    top, side, end = M('st_concrete', 6.4, .2), M('st_concrete', 3.8, .2), M('st_sand', 7.6, .2)
    for a, b in (((7, 1), (-3, -2)), ((-7, 1), (3, -2))):                   # two branches leaning in, and one across
        px = {}
        for x, y in line(*a, *b):
            px[(fx + x, fy + y - 1)], px[(fx + x, fy + y)] = top, side
        for j in (0, 1):
            px[(fx + a[0], fy + a[1] - j)] = end
        out.update(outlined(px))
    return out


SPARKS = [(-2, 0, 0), (3, 2, 1), (0, 5, 1), (4, 6, 0), (-4, 8, 0)]      # column, frames after the stroke, drift


def sparks(k, art):
    out = {}
    for dx, late, drift in SPARKS:
        i = k - BREAK - late
        if 0 <= i < 9:
            x, y = FIRE[art][0] + dx + drift * (i // 3) + i // 4, FIRE[art][1] - 16 - i * 3 // 2
            if y >= 29:
                out[(x, y)] = C('#FFE08A' if i < 4 else '#FFA040' if i < 7 else '#C05A38')
    return out


# ---- the boards

def board(foot, tall, half, lean, ramp, stripe, band):
    """A surfboard standing in the sand: a pointed nose, its widest above the middle and a rounded tail.
    foot: the middle of its tail; lean: columns the nose stands to the side; band: the rows of the one slanting
    stripe across it."""
    fx, fy = foot
    left, right = [], []
    for i in range(41):
        t = i / 40                                                      # 0 at the nose, 1 at the tail
        w = half * (math.sin(math.pi / 2 * t / .45) ** .78 if t < .45 else (1 - ((t - .45) / .55) ** 3.2 * .9) ** .6)
        x, y = fx + .5 + lean * (1 - t), fy + 1 - tall * (1 - t)
        left.append((x - w, y))
        right.append((x + w, y))
    out = {}
    for x, y in mask(left + right[::-1]):
        t = 1 - (fy + .5 - y) / tall
        u = x - fx - lean * (1 - t)
        on = band[0] <= y - (fy - tall) - .5 * u < band[1]
        out[(x, y)] = M(stripe if on else ramp, 5.2 + .7 * u / half, .4)
    return out


def boards(art):
    cream, red, teal = 'st_cloth_white', 'st_cloth_red', 'st_cloth_teal'
    if art:
        lot = [((13, 50), 40, 4.3, 4, teal, cream, (10, 15)), ((4, 53), 42, 4.5, -1.5, cream, red, (12, 18)),
               ((58, 51), 38, 4.3, 1.5, red, cream, (10, 15))]
    else:
        lot = [((4, 54), 41, 4.5, 1.6, cream, red, (12, 18))]
    out = {}
    for b in lot:
        px = sk.rim(board(*b), (1 if b[0][0] < 40 else -1, 0), 2.2)
        out.update(outlined(px))
        fx, fy = b[0]
        for dx in range(-5, 6):                                         # the sand heaped round the tail
            for dy in range(-1, 2 if abs(dx) < 4 else 1):
                out[(fx + dx, fy + 1 - dy)] = M('st_sand', 3.4 if dy else 2.8, .7)
    return out


# ---- the sea and the wave

def curve(points, steps=10):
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


# The wave's outline at each stage, as points from its left foot up the face, round the lip and down its back:
# x across (0 the left foot, 100 the right end), y up (100 the crest at its highest). front: the points of
# the hollow face, up to the lip's underside; back: from the lip's tip over the crest and down.
STAGES = [
    dict(front=[(10, 0), (40, 8), (62, 14)], back=[(62, 14), (80, 10), (110, 4)]),
    dict(front=[(6, 0), (36, 12), (58, 30)], back=[(58, 30), (74, 27), (112, 8)]),
    dict(front=[(2, 0), (32, 12), (46, 34), (52, 54)], back=[(52, 54), (68, 52), (90, 30), (116, 12)]),
    dict(front=[(0, 0), (28, 10), (44, 32), (48, 60), (40, 74)], back=[(40, 74), (54, 82), (74, 68), (94, 38), (118, 16)]),
    dict(front=[(0, 0), (24, 6), (44, 22), (54, 50), (44, 72), (24, 70)],
         back=[(24, 70), (36, 90), (58, 94), (78, 74), (96, 42), (118, 18)]),
    dict(front=[(-2, 0), (24, 3), (46, 18), (56, 46), (46, 70), (28, 70), (14, 48)],
         back=[(14, 48), (18, 78), (36, 97), (60, 94), (80, 70), (97, 40), (118, 18)]),
    dict(front=[(-4, 0), (14, 2), (36, 10), (50, 30), (42, 52), (26, 54), (12, 30), (4, 6)],
         back=[(4, 6), (4, 46), (20, 74), (48, 78), (76, 58), (97, 34), (118, 16)]),
]
WATER = {'deep': '#123E66', 'mid': '#1C6484', 'glass': '#2C96A0', 'bright': '#62C4B4', 'lip': '#D6F2E2', 'foam': '#F4FCEE',
         'shade': '#9CCCD0'}
# The broken water: (left, right, height) of the sinking back of the wave, and the foam's mounds as (x, y, radius)
BROKEN = [
    ((-14, 124, 62), [(-6, 8, 13), (8, 18, 13), (23, 20, 13), (38, 15, 12), (53, 14, 12), (67, 9, 10), (81, 7, 9), (95, 3, 7),
                      (20, 2, 15), (44, 0, 14)]),
    ((-14, 124, 40), [(-6, 6, 12), (8, 14, 12), (24, 15, 13), (40, 14, 12), (56, 11, 11), (71, 9, 10), (85, 6, 9), (98, 3, 8),
                      (26, 0, 14), (50, 0, 12)]),
    ((-14, 124, 22), [(-8, 2, 11), (8, 8, 11), (25, 8, 12), (43, 8, 11), (60, 7, 11), (76, 5, 10), (92, 4, 9)]),
    ((-14, 124, 6), [(-10, 0, 9), (8, 2, 10), (27, 1, 11), (46, 2, 10), (64, 1, 10), (82, 1, 9), (99, 0, 8)])]


def mask(poly):
    s = 8
    im = Image.new('L', (N * s, N * s))
    ImageDraw.Draw(im).polygon([(x * s, y * s) for x, y in poly], fill=255)
    im = im.resize((N, N), Image.BOX)
    return {(x, y) for x in range(N) for y in range(N) if im.getpixel((x, y)) > 127}


def wave(stage, art):
    """The wave's pixels at a stage: the swell, the curl, then the broken water. foot: the row it stands on."""
    x0, wide, foot, high = (14, 46, 37, 29) if art else (38, 27, 42, 13.5)

    def at(p):
        return x0 + p[0] / 100 * wide, foot - p[1] / 100 * high
    out = {}
    if stage < len(STAGES):
        st = STAGES[stage]
        front, back = curve([at(p) for p in st['front']]), curve([at(p) for p in st['back']])
        body = mask(front + back + [(back[-1][0], foot + 2), (front[0][0], foot + 2)])
        lip_to = max(1, round(len(back) * (.55 if stage > 1 else .4)))
        for x, y in body:
            d = min(math.hypot(x + .5 - a, y + .5 - b) for a, b in front)
            e = min(math.hypot(x + .5 - a, y + .5 - b) for a, b in back)
            top = min(range(len(back)), key=lambda i: math.hypot(x + .5 - back[i][0], y + .5 - back[i][1]))
            c = 'bright' if d < (2.2 if art else 1.4) else 'glass' if d < (5 if art else 3) else \
                'mid' if d < (9 if art else 5) else 'deep'
            if stage > 1 and top <= lip_to and e < (2.6 if art else 1.8) * (1 if stage > 2 else .6):
                c = 'foam' if e < 1.4 else 'lip'
            elif e < .9:
                c = 'glass' if stage < 3 else 'mid'
            out[(x, y)] = C(WATER[c])
        return out
    (xa, xb, tall), mounds = BROKEN[stage - len(STAGES)]
    hump = curve([at(p) for p in ((xa, 0), (xa + 14, tall * .72), (xa + 44, tall), (xa + 92, tall * .66), (xb, tall * .25))])
    for x, y in mask(hump + [(hump[-1][0], foot + 2), (hump[0][0], foot + 2)]):
        out[(x, y)] = C(WATER['mid'])
        if min(math.hypot(x + .5 - a, y + .5 - b) for a, b in hump) < 1.2:
            out[(x, y)] = C(WATER['glass'])
    for cx, cy, r in sorted(mounds, key=lambda m: -m[1]):                   # each mound lit on its shoulder
        (px, py), pr = at((cx, cy)), r / 100 * (wide + high * 1.5) / 2
        for x in range(N):
            for y in range(N):
                d = math.hypot(x + .5 - px, y + .5 - py)
                if d < pr and y <= foot + 1:
                    up = ((py - y - .5) * .8 + (px - x - .5) * .3) / pr
                    out[(x, y)] = C(WATER['foam' if up > .22 else 'lip' if up > -.25 else 'shade'])
    for q in [q for q in out if (q[0] - 1, q[1]) not in out and (q[0] + 1, q[1]) not in out]:
        del out[q]
    for x, y in 3 * list(out):                                 # no stray dots where mounds meet
        p = out[(x, y)]
        beside = [out[q] for q in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)) if q in out]
        if beside and (p not in beside or beside.count(p) < 2 < max(map(beside.count, beside))):
            out[(x, y)] = max(beside, key=beside.count)
    if not art:                                                             # small on the face: plain bands of light
        white = {q for q in out if out[q][1] in (WATER['foam'], WATER['lip'], WATER['shade'])}
        for x, y in white:
            deep = y - min(j for i, j in white if i == x)
            out[(x, y)] = C(WATER['foam' if deep < 3 else 'lip' if deep < 5 else 'shade'])
    return out


# ---- the beach

def shore(art):
    """(the horizon's row, the first row of sand)."""
    return (32, 42) if art else (37, 45)


def edge(x, y0, reach):
    """The row where the water meets the sand in column x, `reach` rows up the beach."""
    return y0 + reach + .9 * math.sin(x * .31 + 1) + .6 * math.sin(x * .13)


# The last light on the swell: (rows below the horizon, first column, length)
GLEAMS = [(1, 8, 9), (1, 36, 14), (2, 22, 8), (3, 46, 11), (4, 2, 7), (4, 30, 9), (6, 40, 8), (6, 56, 6), (7, 14, 7)]


def beach(art):
    f = {}
    sk.sky(f, ART_SKY if art else SKY)
    stars = ((24, 5), (39, 3), (53, 8), (19, 13), (31, 10), (46, 14), (6, 5)) if art else \
        ((57, 5), (61, 13), (7, 6), (56, 20), (3, 12))
    for x, y in stars:
        put(f, x, y, C('#D8E4F4'))
    hz, sand = shore(art)
    for y in range(hz, N):
        for x in range(N):
            if y < edge(x, sand, 0):
                t = (y - hz) / (sand - hz)
                c = mix('#4E9C9C', '#184C70', min(1, t * 1.5))
                if any(y == hz + j and a <= x < a + w for j, a, w in GLEAMS):
                    c = mix(c, '#B4DCB4', .45 * (1 - .5 * t))
                put(f, x, y, C(c))
            else:
                wet = y < edge(x, sand, 2)
                put(f, x, y, M('st_sand', (1.5 if wet else 2.1) + .02 * (y - sand), .85))
    for x, y, w in ((4, 59, 4), (12, 62, 5), (40, 62, 4), (58, 62, 4)):     # a few ripples in the sand
        rect(f, x, y, x + w, y, M('st_sand', 1.5, .85))
    return f


def log(f, gx):
    """The driftwood log she sits on, bleached grey, its round sawn end towards the fire."""
    px = {}
    for y in range(48, 56):
        a = gx - 10 + (2, 1, 0, 0, 0, 0, 1, 2)[y - 48]
        for x in range(a, gx + 22):
            px[(x, y)] = M('st_concrete', (7.2, 6.4, 5.8, 5.2, 5.4, 4.6, 4.0, 3.0)[y - 48], .45)
    for x, w, y in ((gx - 6, 7, 51), (gx + 9, 8, 50), (gx - 2, 9, 53), (gx + 12, 6, 53)):
        for i in range(w):
            px[(x + i, y)] = M('st_concrete', 3.6, .45)
    cut = {'o': M('st_concrete', 4.4, .3), 'E': M('st_sand', 6.8, .3), 'r': M('st_sand', 4.6, .3)}
    px.update(sprite(['..oooo..', '.oEEEEo.', 'oEErrEEo', 'oErEErEo', 'oErEErEo', 'oEErrEEo', '.oEEEEo.', '..oooo..'],
                     cut, gx + 18, 48))
    px = {q: p for q, p in px.items() if q[0] < gx + 22 or cut_end(q[0] - gx - 18, q[1] - 48)}
    lay(f, outlined(px))


def cut_end(x, y):
    """Is (x, y) on the log's round sawn end?"""
    return math.hypot(x - 3.5, y - 3.5) < 4.4


def frame(k, art, still, standing):
    f = dict(still)
    hz, sand = shore(art)
    stage = sk.pose_at(WAVE, k)[0]
    if stage is not None:
        lay(f, {q: p for q, p in wave(stage, art).items() if q[1] < edge(q[0], sand, 0)})
    reach = SHEET.get(k, 0)
    if reach:
        for x in range(N):
            for y in range(sand - 2, N):
                e = edge(x, sand, reach)
                if edge(x, sand, 0) <= y < e:
                    put(f, x, y, C('#E4F4E8' if y >= e - 1 else '#8CC0C8' if y >= e - 3 else '#5C9CAC'))
    lay(f, standing)
    for x in range(N):                                                      # shadows on the sand
        for y, less in ((60, 1), (61, 0), (62, 3)):
            if abs(x - GX[art] - 7) < 14 - less and y >= 59:
                put(f, x, y, M('st_sand', 1.0, .3))
    log(f, GX[art])
    if art:
        lay(f, friend(sk.pose_at(TAP, k)[0]))
    lay(f, guitarist(sk.pose_at(TIMELINE, k)[0], art))
    lay(f, fire(k, art), sparks(k, art))
    return f


def frames(art):
    still, standing = beach(art), boards(art)
    fx, fy = FIRE[art]
    near = sk.glow(fx, fy - 6, 52, 4.6, squash=1.1)
    ground = sk.glow(fx, fy, 30, 3.0, squash=2.2)
    lights = [(lambda x, y, k: (near(x, y, k) + (ground(x, y, k) if y > 44 else 0)) * blaze(k if art or y > 28 else 0),
               '#FF8C3C')]
    return [sk.render(frame(k, art, still, standing), lights, k) for k in range(FRAMES)]


KEEP = {INK}


def paint(v):
    sk.press(v, FITTED[v.art])


if __name__ == '__main__':
    FITTED = sk.settle({art: frames(art) for art in (False, True)}, KEEP)
    _, problems, code = sk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=KEEP, skies={'the blue dusk': SKY})
    for version in ('face', 'art'):
        sk.key_frames(SLUG, (0, 7, 17, RAISE + 2, RAISE + 5, BREAK + 2, 31, REST), version)
        sk.every_frame(SLUG, version)
    sk.panel_view(SLUG, (0, RAISE + 5, BREAK + 1))
    sk.finish(problems, code)
