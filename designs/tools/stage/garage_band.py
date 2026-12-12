"""garage-band: Garage Band, the first of Music II: Stage and Street. An open suburban garage at dusk, seen
from the drive: warm light inside, fairy lights strung across the opening, the house dark round it under a
deep blue and rose sky. A teenager with loose copper hair, a cream T-shirt and a teal electric guitar of our
own shape stands at the front; behind them a drummer plays a red kit (a bass drum, a snare, one tom and two
cymbals) beside two stacked amplifiers with plain grilles. The art version rises to the gable and shows more
of the garage: a pegboard of tools, a bicycle wheel, a shelf of boxes.

The story, once a loop: the band plays at an easy pace, the drummer's sticks and head and the guitarist's
sway in held poses. The guitarist crouches, the drummer raises both sticks, and the guitarist leaps, knees
tucked, hair and strap flying, one arm in the air; they hang there while the fairy lights swell softly and a
cymbal rocks, then land on bent knees with a little dust, and the band plays on.

The face keeps the dusk sky behind the clock, with the roof's edge at row 26 and the jump below it."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_kit as sk  # noqa: E402
from stage_kit import C, M, N, INK, lay, line, moved, outlined, put, rect, sprite  # noqa: E402

SLUG = 'garage-band'
FRAMES = 48
SPEED = 200
META = {"title": "Garage Band", "category": "creative",
        "description": "Dusk in an open garage under fairy lights: a drummer keeps the beat and a guitarist leaps "
                       "with hair flying. #music #garageband #pixelart"}

SKY = [(0, '#141C4A'), (10, '#252A64'), (19, '#4A3A78'), (26, '#7C4878'), (34, '#B8607C')]
ART_SKY = [(0, '#1C2358'), (6, '#3C3474'), (12, '#7C487E'), (18, '#C8687C')]

FLOOR = 50                  # the first row of the garage floor, at the back wall
DRIVE = 57                  # and of the drive
FEET = 61                   # the guitarist's soles

# ---- when things happen (frames)

CROUCH, LEAP, LAND, RISE = 17, 20, 28, 33
TIMELINE = [(0, 'left'), (3, 'mid'), (6, 'right'), (9, 'mid'), (12, 'left'), (15, 'mid'), (CROUCH, 'crouch'),
            (LEAP, 'up'), (21, 'hang'), (27, 'down'), (LAND, 'land'), (RISE, 'mid'), (36, 'left'), (39, 'mid'),
            (42, 'right'), (45, 'mid'), (FRAMES, None)]
BEAT = [(0, 'a'), (3, 'b'), (6, 'a'), (9, 'b'), (12, 'a'), (15, 'b'), (CROUCH, 'high'), (LEAP, 'crash'), (24, 'high'),
        (LAND, 'crash'), (RISE, 'b'), (36, 'a'), (39, 'b'), (42, 'a'), (45, 'b'), (FRAMES, None)]


def lift(k, art):
    """How many rows the guitarist is off the ground."""
    rows = {20: 9, 21: 15, 22: 15, 23: 15, 24: 15, 25: 15, 26: 15, 27: 8} if art else \
           {20: 5, 21: 8, 22: 8, 23: 8, 24: 8, 25: 8, 26: 8, 27: 5}
    return rows.get(k, 0)


# ---- the guitarist: parts as character grids, put together pose by pose

GUITARIST = {
    'j': M('st_hair_copper', 2.6, .3), 'H': M('st_hair_copper', 4.6, .3), 'L': M('st_hair_copper', 6.6, .3),
    'f': M('st_skin_b', 6.6, .25), 'F': M('st_skin_b', 4.6, .25), 'e': C('#2A1420'), 'm': C('#8A3434'),
    'w': M('st_cloth_white', 7.2, .25), 'W': M('st_cloth_white', 5.0, .25),
    'b': M('st_denim', 4.8, .3), 'B': M('st_denim', 3.0, .3), 'd': M('st_denim', 6.2, .3),
    'r': M('st_cloth_red', 5.6, .3), 'R': M('st_cloth_red', 3.8, .3), 's': M('st_cloth_white', 7.6, .2),
    't': M('st_cloth_teal', 6.0, .3), 'T': M('st_cloth_teal', 3.8, .3), 'q': M('st_cloth_teal', 8.6, .2),
    'p': M('st_cloth_white', 7.6, .2), 'k': C('#1C3A44'), 'n': M('st_wood', 9.0, .2), 'N': M('st_wood', 5.0, .2),
    'o': M('st_chrome', 8.5, .1), 'x': M('st_cloth_red', 5.6, .2)}

HEAD = ['...HHHH...',
        '.HHLLHHHH.',
        '.HLLHHHHH.',
        'HHLHffffHH',
        'HHHffffffH',
        'jHfeffeffj',
        'jHffffffFj',
        'jHHmffmFHj',
        'jjHfmmFHjj',
        'jj..FF..jj',
        '.j......j.']
# looking down at the strings, the hair falling forward
NOD = ['..HHHHH...',
       '.HHLLHHH..',
       'HHLLHHHHHH',
       'HHLHHHHHHH',
       'HHHffffffH',
       'jHffffffHj',
       'jHfeffefFj',
       'jjHffffFjj',
       'jjHfmmFHjj',
       '.jj.FF.jj.',
       '.j......j.']
# in the air: the hair streams up and out
FLY = ['.....HHH......',
       '.H..HLLHH..HH.',
       '.HHHLLLHHHHHH.',
       'LHHHLLHHHHHHH.',
       '.HHHHffffHHHHH',
       '..HHffffffH..H',
       'HHHfeffeffHHH.',
       'H.HffffffFH.HH',
       '..HfmmmmFHH...',
       '.HH.fmmF..H...',
       '....FFF.......']
FLY2 = ['.....HHH..HH..',
        '....HLLHH.HHH.',
        'HH.HLLLHHHHHH.',
        '.HHHHLLHHHHHHH',
        'LHHHHHffffHHH.',
        'HH.HffffffHHH.',
        '.HHfeffeffHHHH',
        'H.HffffffFH..H',
        '.HHfmmmmFHHH..',
        '....fmmF..HH..',
        '....FFF.......']
TORSO = ['.wwwFFwxW.',
         'wwwwwwxxWW',
         'wwwwwwxwWW',
         '.wwwwxwwW.',
         '.wwwwxwwW.',
         '.wwwwwwwW.',
         '..wwwwwW..',
         '..wwwwwW..']
LEGS = {
    'stand': ['..bbbbbB..',
              '..bbbbbB..',
              '..bbbBbB..',
              '..bbB.bB..',
              '..bb..bbB.',
              '.dbB..dbB.',
              '.bb...bbB.',
              '.rr....rr.',
              'ssrr..rrss'],
    'left': ['..bbbbbB..',
             '..bbbbbB..',
             '..bbbBbB..',
             '.bbbBbbB..',
             '.dbB..bbB.',
             '.bbB..dbB.',
             '.bb....bB.',
             '.rr....rr.',
             'ssrr..rrss'],
    'right': ['..bbbbbB..',
              '..bbbbbB..',
              '..bbbbbbB.',
              '..bbBbbbB.',
              '..bb..dbB.',
              '.dbB..bbB.',
              '.bb....bB.',
              '.rr....rr.',
              'ssrr..rrss'],
    'crouch': ['..bbbbbbB...',
               '.bbbbbbbbB..',
               'dbbbB..bbbB.',
               'dbbB...dbbB.',
               '.bbB...bbB..',
               '.rrr...rrr..',
               'ssrr...rrss.'],
    'loose': ['..bbbbbB...',
              '..bbbbbbB..',
              '.dbbBbbbB..',
              '.dbB..dbB..',
              '..bB..bbB..',
              '..rr...rr..',
              '..ssr..ssr.'],
    'tuck': ['....bbbbbbbB....',
             '..dbbbbbBbbbbd..',
             '.dbbbbbB.Bbbbbd.',
             'dbbbB......Bbbbd',
             '.BbbBrr..rrBbbB.',
             '..BBrrrs.srrrB..',
             '.....sss..sss...']}
# the guitar, two horns and a short body, its neck low or high
GUITAR = {
    'low': ['......................qo..',
            '....................oqtto.',
            '..................nntttt..',
            '................nnNNto....',
            '..............nnNN........',
            '.....tt.....nnNN..........',
            '....qttt..nnNN............',
            '..qqttttnnNNt.............',
            '.qtttttkkttt............',
            'qttttttkkptT............',
            'ttttoopppptT............',
            'ttttttppppT.............',
            '.tttttTTT...............',
            '..TTTTT.................'],
    'high': ['.................qo',
             '...............oqtt',
             '...............qtto',
             '..............nNt..',
             '.............nNNo..',
             '............nNN....',
             '...........nNN.....',
             '..........nNN......',
             '....qq...nNN.......',
             '...qttt.nNNtt......',
             '...qttttNNttt......',
             '..qttttkktttT......',
             '.qtttttkkppT.......',
             '.ttttttppppt.......',
             '.ttttooppptT.......',
             '.tttttttttT........',
             '..tttttTT..........',
             '...TTTT............']}


def limb(points, ch, width=2):
    """An arm as cells: straight pieces from point to point, `width` columns wide."""
    out = {}
    for (xa, ya), (xb, yb) in zip(points, points[1:]):
        for x, y in line(xa, ya, xb, yb):
            for i in range(width):
                out[(x + i, y)] = GUITARIST[ch]
    return out


def guitarist(pose, i, k, art):
    """The guitarist's cells in frame k, the edge round them included."""
    g = GUITARIST
    up = pose in ('up', 'hang', 'down')
    low = pose in ('crouch', 'land')
    legs = LEGS['tuck' if pose == 'hang' else 'loose' if up else 'crouch' if low else pose if pose in LEGS else 'stand']
    # rows from the top of the head to the soles
    hip = 17
    lean = {'left': -1, 'right': 1}.get(pose, 0)
    fig = {}
    wide = (len(legs[0]) - 10) // 2
    legs_px = sprite(legs, g, -wide, hip)
    torso = sprite(TORSO, g, lean, 9)
    if up:
        head = sprite(FLY if i < 3 or pose != 'hang' else FLY2, g, -2, -1)
    elif pose == 'crouch' or (pose == 'mid' and (k // 3) % 2 == 1):
        head = sprite(NOD, g, lean, 0)
    else:
        head = sprite(HEAD, g, lean, 0)
    if up:
        guitar = sprite(GUITAR['high'], g, 0, 3)
        fret = limb([(9, 11), (12, 13), (13, 10)], 'f')
        hand = {(12, 8): g['f'], (13, 9): g['f'], (12, 9): g['f']}
        strum = limb([(-1, 10), (-3, 7), (-3, 2)], 'f')
        strum.update(sprite(['.w', 'ww', 'ww'], g, -2, 9))
        strum.update({(-3, 1): g['f'], (-2, 1): g['f'], (-4, 2): g['f']})
        strap = {q: g['x'] for q in ((0, 11), (-1, 12), (-2, 12), (-3, 13), (-4, 14), (-4, 15), (-3, 16), (-2, 17), (-1, 17))}
        lay_order = [strap, legs_px, torso, head, fret, guitar, hand, strum]
    else:
        guitar = sprite(GUITAR['low'], g, lean - 2, 7)
        fret = limb([(9, 12), (10, 14), (12, 12)], 'f')
        hand = {(13, 11): g['f'], (14, 11): g['F'], (13, 10): g['f'], (14, 10): g['f'], (12, 13): g['F'], (13, 12): g['F']}
        down = (k // 3) % 2
        strum = limb([(-1, 12), (-2, 14), (0, 16), (2, 16 + down)], 'f')
        strum.update(sprite(['www', 'www', 'wwW'], g, -1, 10))
        lay_order = [legs_px, torso, head, moved(fret, lean, 0), guitar, moved(hand, lean, 0), moved(strum, lean, 0)]
    for px in lay_order:
        fig.update(px)
    drop = len(legs) + hip
    top = FEET + 1 - drop - lift(k, art)
    return outlined(moved(fig, GX, top))


GX = 34                     # the left of the guitarist's shoulders

# ---- the drummer and the kit

DRUMMER = {'j': M('st_hair_black', 2.4, .5), 'H': M('st_hair_black', 4.2, .5), 'f': M('st_skin_d', 6.2, .3),
           'F': M('st_skin_d', 4.2, .3), 'e': C('#1A0C14'), 'm': C('#5C2424'), 'g': M('st_cloth_gold', 5.8, .3),
           'G': M('st_cloth_gold', 4.0, .3)}
DRUM_HEAD = ['..jHHj..',
             '.jHHHHj.',
             'jHHjjHHj',
             'jHffffHj',
             'jfeffefj',
             '.ffffff.',
             '..fmmF..',
             '...FF...']
DRUM_BODY = ['..gggggG..',
             '.gggggggG.',
             'ggggggggGG',
             'gGggggggGG',
             '..ggggGG..',
             '..ggggGG..']
DX, DY = 11, 31


def drummer(pose):
    g = DRUMMER
    nod = 1 if pose in ('a', 'crash') else 0
    out = dict(sprite(DRUM_BODY, g, DX, DY + 8))
    out.update(sprite(DRUM_HEAD, g, DX + 1, DY + nod))
    stick = M('st_sand', 9.0, .1)

    def arm(pts, tip):
        for a, b in zip(pts, pts[1:]):
            for x, y in line(*a, *b):
                out[(x, y)] = out[(x + 1, y)] = g['f']
        for x, y in line(*pts[-1], *tip)[1:]:
            out[(x, y)] = stick
    up_l, low_l = ([(DX, DY + 9), (DX - 3, DY + 10), (DX - 4, DY + 7)], (DX - 8, DY + 2)), \
                  ([(DX, DY + 9), (DX - 2, DY + 10), (DX - 3, DY + 8)], (DX - 8, DY + 10))
    up_r = ([(DX + 9, DY + 9), (DX + 11, DY + 9), (DX + 12, DY + 6)], (DX + 16, DY + 1))
    low_r = ([(DX + 9, DY + 9), (DX + 14, DY + 11)], (DX + 18, DY + 15))
    hit_r = ([(DX + 9, DY + 9), (DX + 11, DY + 9), (DX + 12, DY + 7)], (DX + 17, DY + 8))
    left, right = {'a': (low_l, up_r), 'b': (up_l, low_r), 'high': (up_l, up_r), 'crash': (low_l, hit_r)}[pose]
    arm(*left)
    arm(*right)
    return outlined(out)


def disc(cx, cy, r, p, squash=1.0):
    return {(x, y): p(x, y) for y in range(N) for x in range(N)
            if math.hypot(x - cx, (y - cy) / squash) <= r}


def cymbal(cx, cy, tilt, glint):
    """A cymbal on its stand, seen nearly edge on: tilt -1, 0 or 1, and how far the glint is along it (0..1)."""
    out = {}
    for x in range(-4, 5):
        y = cy + (round(tilt * x / 3.5) if tilt else 0)
        near = 0 if glint is None else max(0.0, 1 - abs(x - (glint * 10 - 5)) / 3)
        out[(cx + x, y)] = M('st_brass', 6.4 + 2.6 * near, .2)
        if abs(x) < 4:
            out[(cx + x, y + 1)] = M('st_brass', 3.8 + 1.5 * near, .2)
    out[(cx, cy - 1)] = M('st_brass', 7.5, .2)
    return out


def kit_still(f):
    """The stands, the bass drum, the tom and the snare."""
    chrome = M('st_chrome', 4.6, .3)
    for x, top in ((6, 44), (29, 42)):
        for y in range(top, 56):
            put(f, x, y, chrome)
        put(f, x - 1, 55, chrome)
        put(f, x + 1, 55, chrome)


def kit_front(f):
    cx, cy = 17, 50.5
    lay(f, disc(cx, cy, 7.4, lambda x, y: C(INK)))
    lay(f, disc(cx, cy, 6.6, lambda x, y: M('st_drum', 6.2 - 0.15 * (x - cx) - 0.2 * (y - cy), .4)))
    lay(f, disc(cx, cy, 5.0, lambda x, y: M('st_cloth_white', 6.6 - 0.14 * (x - cx) - 0.18 * (y - cy), .3)))
    for x0, y0, w, h in ((18, 41, 7, 4), (25, 47, 8, 4)):           # the tom and the snare
        rect(f, x0 - 1, y0 - 1, x0 + w, y0 + h, C(INK))
        rect(f, x0, y0, x0 + w - 1, y0, M('st_cloth_white', 8.0, .3))
        rect(f, x0, y0 + 1, x0 + w - 1, y0 + h - 1, lambda x, y: M('st_drum', 6.4 - 0.45 * abs(x - x0 - 2), .4))
        rect(f, x0, y0 + h - 1, x0 + w - 1, y0 + h - 1, M('st_chrome', 5.5, .3))
    for y in range(51, 56):
        put(f, 28, y, M('st_chrome', 4.2, .3))
    put(f, 27, 55, M('st_chrome', 4.2, .3))
    put(f, 30, 55, M('st_chrome', 4.2, .3))


# ---- the garage

def garage(art):
    """Everything that stands still behind the band."""
    f = {}
    sk.sky(f, ART_SKY if art else SKY)
    top = 19 if art else 30                                         # the first row of the opening
    left, right = 2, 61
    trees(f, art)
    for x, y in ((9, 4), (53, 2)) if art else ((57, 7), (4, 12)):      # the first stars
        put(f, x, y, C('#C8C0E8'))
    # the front of the house: dark boards under the roof's edge
    def boards(x, y):
        return M('st_cloth_blue', 1.5 if y % 3 else 0.8, .8)

    if art:
        for x in range(N):
            edge = 3 + int(abs(x - 31.5) / 2.5)
            for y in range(edge, N):
                put(f, x, y, boards(x, y))
            for j, p in enumerate((C('#6A5484'), C('#3A305C'), C('#10102C'))):
                put(f, x, edge + j, p)
    else:
        rect(f, 0, 26, N - 1, N - 1, boards)
        rect(f, 0, 26, N - 1, 26, C('#4E3E68'))
        rect(f, 0, 27, N - 1, 27, C('#141330'))
    # the frame of the opening
    rect(f, left - 1, top - 1, right + 1, DRIVE - 1, M('st_cloth_white', 2.8, .8))
    if art:
        # a small round window under the gable
        lay(f, disc(32, 11, 3.3, lambda x, y: C('#6A5484')), disc(32, 11, 2.3, lambda x, y: C(
            '#4A3858' if x == 32 or y == 11 else '#E8A458' if y < 11 else '#B87040')))
    # inside: the back wall of boards, the side walls, the ceiling, the floor
    back = top + (5 if art else 2)
    for y in range(top, DRIVE):
        for x in range(left, right + 1):
            side = min(x - left, right - x)
            if y >= FLOOR + max(0, 3 - side):
                p = M('st_concrete', 3.0 + (y - FLOOR) * 0.12, .75)
            elif side < 4 - (y - FLOOR if y > FLOOR else 0):
                p = M('st_wood', 1.6 + side * 0.2, .5)
            elif y < back:
                p = M('st_wood', 1.4 + 0.2 * (y - top), .5)
            else:
                p = M('st_wood', 2.5 if (x - 5) % 7 else 2.0, .85)
            put(f, x, y, p)
    for y in range(top, top + (4 if art else 2)):                    # the door, rolled up under the ceiling
        rect(f, left, y, right, y, M('st_cloth_white', (3.4, 2.4, 3.2, 1.4)[y - top + (0 if art else 2)], .5))
    rect(f, left + 4, FLOOR - 1, right - 4, FLOOR - 1, M('st_wood', 1.4, .6))
    if art:
        pegboard(f)
        wheel(f, 8, 29)
        shelf(f)
    amps(f)
    # the drive, with the garage's light falling on it
    for y in range(DRIVE, N):
        for x in range(N):
            put(f, x, y, M('st_concrete', 2.2 if y > DRIVE else 1.4, .9))
    return f


def trees(f, art):
    """The tops of the neighbours' trees, dark against the dusk at either side."""
    for cx, cy, r in ((0, 22, 5), (5, 25, 4), (63, 20, 5.5), (58, 25, 4)) if not art else \
            ((1, 12, 4), (6, 13, 3), (63, 9, 5), (58, 13, 3.4)):
        for (x, y), p in disc(cx, cy, r, lambda x, y: C('#2C2856' if x + y < cx + cy - 2 else '#221F48')).items():
            if sk.noise(x, y, 5) > 0.25 or math.hypot(x - cx, y - cy) < r - 1:
                put(f, x, y, p)
        for y in range(round(cy), 30):
            for x in range(round(cx - r * .7), round(cx + r * .7) + 1):
                put(f, x, y, C('#221F48'))


def pegboard(f):
    rect(f, 22, 27, 32, 36, M('st_wood', 1.6, .7))
    rect(f, 23, 28, 31, 35, lambda x, y: M('st_wood', 3.9 if (x + y) % 2 or y % 2 else 3.3, .7))
    iron = M('st_chrome', 4.0, .3)
    lay(f, {q: M('st_drum', 4.5, .3) for q in line(25, 30, 25, 34)}, {q: iron for q in line(24, 29, 26, 29)})      # a hammer
    lay(f, {q: iron for q in line(29, 30, 29, 34) + [(28, 29), (30, 29), (28, 28), (30, 28)]})                    # a spanner


def wheel(f, cx, cy):
    for y in range(cy - 5, cy + 6):
        for x in range(cx - 5, cx + 6):
            d = math.hypot(x - cx, y - cy)
            if 4.4 < d <= 5.4:
                put(f, x, y, M('st_black', 1.6, .3))
            elif d > 4.4:
                continue
            elif d < 1.2:
                put(f, x, y, M('st_chrome', 4.2, .4))
            elif x == cx or y == cy or abs(x - cx) == abs(y - cy):
                put(f, x, y, M('st_chrome', 2.4, .4))


def shelf(f):
    """Two boxes and a paint tin on a shelf over the amplifiers."""
    rect(f, 48, 33, 59, 33, M('st_wood', 5.4, .6))
    rect(f, 48, 34, 59, 34, M('st_wood', 1.2, .4))
    rect(f, 49, 29, 53, 32, M('st_sand', 3.6, .5))
    rect(f, 51, 29, 51, 32, M('st_sand', 5.2, .5))
    rect(f, 55, 30, 58, 32, M('st_cloth_blue', 3.6, .5))
    rect(f, 55, 30, 58, 30, M('st_cloth_blue', 5.6, .5))


def amps(f):
    """Two amplifiers, one on the other: plain grilles, a row of knobs and a small red pilot lamp."""
    for y0 in (37, 47):
        rect(f, 50, y0 - 1, 61, y0 + 9, C(INK))
        rect(f, 51, y0, 60, y0 + 8, M('st_black', 3.2, .5))
        rect(f, 51, y0, 60, y0, M('st_black', 5.0, .5))
        for y in range(y0 + 2, y0 + 8):
            for x in range(52, 60):
                put(f, x, y, M('st_concrete', 3.4 if (x + y) % 2 else 2.7, .6))
    for x in (52, 54, 56):
        put(f, x, 38, M('st_brass', 5.5, .3))
    put(f, 59, 38, C('#FF5A48'))


# ---- a frame

def frame(k, art, still):
    f = dict(still)
    pose, i, _ = sk.pose_at(TIMELINE, k)
    beat =  sk.pose_at(BEAT, k)[0]
    kit_still(f)
    lay(f, drummer(beat))
    kit_front(f)
    rock = (0, 0, 1, 1, 1, -1, -1, -1, 1, 1, 1, 0)[k - LEAP + 1] if LEAP - 1 <= k < LEAP + 11 else 0
    glint = (k - LEAP) / 12 if LEAP <= k < LEAP + 13 else None
    lay(f, outlined(cymbal(6, 43, 0, None)), outlined(cymbal(29, 40, rock, glint)))
    # the shadow under the guitarist, smaller the higher they are
    r = 8.5 - 0.3 * lift(k, art)
    for x in range(N):
        for y, less in ((60, 2), (61, 0), (62, 2)):
            if abs(x - GX - 4.5) < r - less:
                put(f, x, y, M('st_concrete', 1.0, .35))
    lay(f, guitarist(pose, i, k, art))
    if k >= LAND:
        lay(f, sk.puff(k - LAND, GX - 2, GX + 11, 61))
    return f


def frames(art):
    still = garage(art)
    top = 20 if art else 29
    wire, spots = sk.string([(1, top), (32, top), (62, top)] if art else [(0, 29), (21, 29), (42, 29), (63, 29)],
                            3 if art else 2, 7)

    def level(i, k):
        more = sk.swell(k, LEAP - 1, LEAP + 5, LEAP + 7, LEAP + 17)
        return min(1.0, sk.breath(k, FRAMES, i * 0.37 % 1, .45, .65) + 0.35 * more)
    lit, throw = sk.bulbs(spots, level, 7, 2.4)
    for q in wire:
        still[q] = C('#45323C')
    lamp = sk.glow(34, 34 if art else 37, 44, 3.6, squash=1.2)

    def inside(x, y, k):
        if y >= DRIVE:                                                # the light on the drive fades to the sides
            return 2.6 * max(0, 1 - abs(x - 32) / (30 + (y - DRIVE))) ** .6 * (1 - (y - DRIVE) / 11)
        return lamp(x, y, k) if 2 <= x <= 61 and y >= (19 if art else 30) else 0
    lights = [(inside, '#FFB060'), (lambda x, y, k: throw(x, y, k) if art or y >= 28 else 0, '#FFC878')]
    out = []
    for k in range(FRAMES):
        f = frame(k, art, still)
        out.append(sk.render({**f, **{q: c for q, c in lit(k).items() if f[q] == still[q]}}, lights, k))
    return out


KEEP = {INK}


def paint(v):
    sk.press(v, FITTED[v.art])


if __name__ == '__main__':
    FITTED = sk.settle({art: frames(art) for art in (False, True)}, KEEP)
    _, problems, code = sk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=KEEP, skies={'the dusk': SKY})
    sk.finish(problems, code)
