"""stealth-mission: Stealth Mission, a screen from a sneaking game of our own. A summer night in a walled garden: a long
pale wall with a tiled coping, a house with warm paper windows and a veranda, raked gravel, a round pond, a stone
lantern, bamboo and a big water jar. A plate with three rice cakes stands on the veranda.

A round, sleepy guard holds a paper lantern on a pole, and it throws a wide, warm cone of light over the gravel. A
small ninja in indigo, with an orange scarf, keeps out of it in the shadow at the foot of the wall.

The story, once a loop: the cone lies along the wall and the ninja waits behind the stone lantern. The cone turns to
the front of the garden; the ninja tiptoes to the jar. It swings back, and the ninja hides in the jar's shadow with
two eyes showing while the guard yawns. It turns away again; the ninja takes the pink cake. But the guard is
hungry and dreams of that very cake, so the ninja puts it back and tiptoes home, and the guard, who
thought there were two, scratches his head at three. So the loop joins as it began.

The cone is see-through: what it falls on is warmed in three close steps at its edge, and it turns about 2 px a
frame at its far end. Figures change on even frames only. calm() holds back the pixels that would turn light,
dark and light again as the ninja passes, the eyes last."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageSequence  # noqa: E402
import games_kit as gk  # noqa: E402
from games_kit import (C, N, DESIGNS, TEXT, contrast, mix, rgb, near_calm, outlined, sprite,  # noqa: E402
                       stops_colour)

SLUG = 'stealth-mission'
FRAMES = 48
SPEED = 200
META = {"title": "Stealth Mission", "category": "creative",
        "description": "A sleepy guard's lantern sweeps a moonlit garden while a little ninja tiptoes along the wall "
                       "to a plate of rice cakes. #ninja #garden #pixelart"}
INK = '#10123C'
MIN_TEXT_CONTRAST = 4.5
SKY = [(0, '#0E1440'), (14, '#162056'), (28, '#24347A'), (40, '#34488E')]

# ---- when things happen (frames)
# the cone's turn: 0 along the wall, 1 to the front of the garden
TURNS = [(0, 0), (9, 1), (12, 1), (21, 0), (24, 0), (33, 1), (36, 1), (45, 0), (48, 0)]
# the ninja: from this frame on, (middle column, pose, facing left)
NINJA = [(0, (10, 'peek', False)), (6, (13, 'pass', False)), (8, (16, 'step', False)), (10, (19, 'hide', False)),
         (28, (28, 'step', False)), (30, (34, 'hold', False)), (34, (35, 'reach', False)), (36, (28, 'step', True)),
         (38, (20, 'pass', True)), (40, (10, 'peek', False))]
TAKEN = (30, 34)                                     # the top cake is in the ninja's hands
DREAM = (29, 36)                                     # the guard's thought of it, with a frame's fade each side
GUARD = [(0, 'sleepy'), (16, 'yawn'), (24, 'sleepy'), (28, 'hungry'), (36, 'scratch'), (38, 'scratch2'),
         (40, 'scratch'), (42, 'scratch2'), (44, 'sleepy')]
ALERT = [(0, 1), (16, 0), (24, 1), (28, 2), (44, 1)]     # the eye in the meter: shut, half shut, open


class Plan:
    """Where things stand. foot: the row where the wall meets the gravel."""

    def __init__(self, art):
        self.art = art
        self.foot = 41 if art else 43
        self.coping = 18 if art else 28              # the top of the wall's tiles
        self.moon = (25, 9, 6) if art else (59, 9, 4.1)
        self.jar = (24, self.foot + 2)               # left column, last row
        self.stone = (1, self.foot + 3)
        self.apex = (40, self.foot + 4)                        # the middle of the paper lantern
        self.reach = 32
        self.still, self.props = garden(self)
        self.cones = steady([cone(self, k) for k in range(FRAMES)])


def at_frame(timeline, k):
    """The last entry of [(frame, value)] that has begun."""
    return [v for f, v in timeline if f <= k][-1]


def between(timeline, k):
    """The value at frame k on the straight lines between the entries of [(frame, value)]."""
    for (a, u), (b, v) in zip(timeline, timeline[1:]):
        if a <= k <= b:
            return u + (v - u) * (k - a) / (b - a)
    return timeline[-1][1]


# ---- the garden

SLATE, SLATE_L, SLATE_D = '#2C366E', '#5A6CB0', '#1A2050'
PLASTER, PLASTER_S, PLASTER_L = '#98A6DA', '#5C68A8', '#AAB8E8'
GRAVEL, GROOVE = '#5466A4', '#48588F'
PAPER, PAPER_L, PAPER_D = '#FFC868', '#FFE09C', '#E89C4C'
WOOD, WOOD_L, WOOD_D = '#4A3458', '#8C6078', '#2E2244'

STONE = ['....a....',
         '...abc...',
         '.aabbbbc.',
         'abbbbbbbc',
         '..akkkc..',
         '..akkkc..',
         '..akkkc..',
         '.abbbbbc.',
         '...abc...',
         '...abc...',
         '...abc...',
         '...abc...',
         '..abbbc..',
         '.abbbbbc.']
STONE_PAL = {'a': '#A4B2E0', 'b': '#6C7AB4', 'c': '#465088', 'k': '#222A5C'}
JAR = ['..aaaaaab.',
       '..cbbbbbc.',
       '.abbbbbbbc',
       'aabbbbbbcc',
       'aAAAAAAABB',
       'aabbbbbbcc',
       'aabbbbbbcc',
       'aabbbbbbcc',
       '.abbbbbbc.',
       '.abbbbbcc.',
       '..bbbbbc..']
JAR_PAL = {'a': '#6CC4C8', 'b': '#2C7C94', 'c': '#1C4C74', 'A': '#C8E8E0', 'B': '#78A0B8'}
CAKES = [(0, 3, '#FFFFFF', '#C8CCEC'), (5, 3, '#C4EC94', '#84B478'), (2, 0, '#FFA4CC', '#D46C9C')]
CAKE = ['.aaa.', 'aaaaa', 'aaaab', 'bbbb.']


def cake(light, shade):
    return sprite(CAKE, {'a': light, 'b': shade})


def garden(plan):
    """The still picture, and the pixels of it that stand in front of the ninja."""
    d, g, art = {}, plan.foot, plan.art
    mx, my, mr = plan.moon
    for y in range(N):
        for x in range(N):
            c = stops_colour(SKY, y)
            far = math.hypot(x - mx, y - my)
            if far <= mr + .2:
                c = '#FFF6DC' if math.hypot(x - mx + 1, y - my + 1) <= mr - .6 else '#E4DCD4'
            else:
                for r, a in ((2, .24), (4.5, .12)) if art else ():
                    if far <= mr + r and (art or not near_calm(x, y)):
                        c = mix(c, '#A8BCF0', a)
                        break
            d[(x, y)] = c
    for dx, dy in ((2, -1), (-2, 2), (1, 3)) if art else ((1, 1),):
        d[(mx + dx, my + dy)] = '#D8D0CC'
    if art:
        for x, y in ((13, 5), (36, 12), (43, 4), (3, 3), (35, 3), (14, 13)):
            d[(x, y)] = '#8C9CDC'
    else:
        for x, y in ((61, 19), (57, 23), (2, 5), (7, 9)):
            d[(x, y)] = '#8C9CDC'

    # soft round trees behind the wall
    top = plan.coping
    for cx, up, r in ((19, 1, 5), (28, 0, 5), (36, 0, 5)) if art else ((62, 2, 6),):
        for y in range(max(0, top - 9), top + 1):
            for x in range(N):
                far = math.hypot(x - cx, y - top - up)
                if far <= r + .3 and (art or not near_calm(x, y)):
                    d[(x, y)] = '#2E5078' if far > r - 1 and x < cx and y < top + up else '#1E3664'

    # bamboo behind the wall, on the left
    for x0, lean, high in ((0, .12, 15), (4, .05, 18), (8, -.04, 10)):
        for j in range(high):
            x = round(x0 + lean * j)
            node = j % 5 == 4
            d[(x, top - j)] = '#B4F0A8' if node else '#64C88C'
            if x0 < 8:
                d[(x + 1, top - j)] = '#4CA880' if node else '#2C7C74'
    for x0, up, way in ((6, 15, 1), (6, 10, 1), (3, 17, -1), (3, 12, -1), (1, 8, -1), (3, 5, 1), (8, 6, 1), (7, 8, -1)):
        for i, j in ((0, 0), (1, 0), (2, 1), (1, 1), (3, 2)):
            q = (x0 + way * i, top - up + j)
            if q[0] >= 0 and (art or not near_calm(*q)):
                d[q] = '#7CDC9C' if i == j else '#3C9C80'

    # the wall
    for x in range(N):
        for y in range(top, g + 1):
            j = y - top
            tall = 5 if art else 4
            if j == 0:
                c = '#8898D4'
            elif j < tall:
                c = SLATE_L if x % 4 == 0 else SLATE if x % 4 < 3 else SLATE_D
            elif j == tall:
                c = SLATE_L if x % 4 in (0, 1) else SLATE_D
            elif j <= tall + (3 if art else 2):
                c = PLASTER_S
            elif y == g:
                c = '#4C5894'
            else:
                c = PLASTER
            d[(x, y)] = c

    # the gravel, raked in long lines that bend round the pond
    px, py, pw, ph = 12, 57, 11, 4.4
    for y in range(g + 1, N):
        for x in range(N):
            e = math.hypot((x - px) / pw, (y - py) / ph)
            if e < 1.75:
                line = int(e * 5.2) % 2 == 0
            else:
                line = (y - g) % 3 == 0
            c = GROOVE if line else GRAVEL
            if y <= g + 3:
                c = '#36447E' if y < g + 3 else '#42528C'   # the wall's shadow
            d[(x, y)] = c
            if e <= 1.22:
                d[(x, y)] = ('#8494C8' if y < py else '#7080B8') if int((x * 2 + y) / 4) % 3 else '#5C6AA4'
            if e <= 1:
                d[(x, y)] = '#1E4A84' if y < py + 1 else '#28609C'
    for x, y, w in ((7, 55, 4), (13, 59, 5)):        # the moon on the water, and two lily pads
        for i in range(w):
            d[(x + i, y)] = '#7CA8DC'
    for x, y in ((16, 55), (5, 58)):
        for i in range(4):
            d[(x + i, y)] = '#4CA488'
            if i < 3:
                d[(x + i, y + 1)] = '#2C7C74'

    # the house: a tiled roof, paper windows with upright slats, a dark panel and the veranda
    eave = top + (2 if art else 4)
    ridge = 9 if art else 28
    for y in range(ridge, eave + 1):
        left = 40 + round((eave - y) * .9)
        for x in range(left, N):
            c = SLATE_L if (x - left) % 4 == 0 else SLATE if (x - left) % 4 < 3 else SLATE_D
            if y == ridge or x == left:
                c = '#8898D4'
            if y == eave:
                c = SLATE_L if x % 4 in (0, 1) else SLATE_D
            d[(x, y)] = c
    sill = g - 8 if art else g - 5
    for y in range(eave + 1, g - 1):
        for x in range(42, N):
            c = WOOD
            if eave + 1 < y < sill and x > 43:
                c = PAPER_D if (x - 44) % 5 == 4 else PAPER_L if y < eave + 4 else PAPER
            elif y == sill:
                c = WOOD_L
            elif x in (42, 43):
                c = (WOOD_L, WOOD_D)[x - 42]
            elif y == eave + 1:
                c = WOOD_D
            d[(x, y)] = c
    for y in range(g - 1, g + 4):
        for x in range(40, N):
            d[(x, y)] = ('#C08C80', '#A47478', '#5C4060', '#3A2C50', '#262248')[y - g + 1]
    for x in range(43, 53):                          # the plate
        d[(x, g - 2)] = '#4C9CE4' if x < 51 else '#2C6CB4'

    # what stands in front of the wall: these hide the ninja
    props = {}
    x0, y1 = plan.stone
    props.update(gk.shifted(sprite(STONE, STONE_PAL), x0, y1 - len(STONE) + 1))
    x0, y1 = plan.jar
    props.update(gk.shifted(sprite(JAR, JAR_PAL), x0, y1 - len(JAR) + 1))
    d.update(props)
    return gk.clip(d, 0, 0, N - 1, N - 1), props


# ---- the cone of light

def cone(plan, k):
    """How strongly the lantern lights each pixel in frame k, in three close steps at its edge."""
    ax, ay = plan.apex
    mid, half = math.radians(-4 + 32 * between(TURNS, k)), math.radians(23)
    jx, jy = plan.jar
    out = {}
    for y in range(28, N):
        for x in range(ax + 1):
            dx, dy = ax - x, y - ay
            far = math.hypot(dx, dy)
            turn = abs(math.atan2(dy, dx) - mid)
            side = (half - turn) * max(far, 1)       # px inside the cone's edge
            depth = min(side, (plan.reach - far - 6 * (turn / half) ** 2) * .8)      # its far end is round
            if depth <= -1.2:
                continue
            # the jar's shadow, where the ninja hides
            if x < jx + 2 and y <= jy - (jx - x) * .12:
                continue
            level = .34 if depth < .3 else .67 if depth < 1.8 else 1
            out[(x, y)] = level * (1 - .3 * far / plan.reach)
    return out


def steady(cones, short=6):
    """The cones of all the frames, without the dips of fewer than `short` frames that a pixel near the cone's edge
    would have each time the cone stops and turns back: there the light stays on."""
    n = len(cones)
    out = [dict(c) for c in cones]
    for q in {q for c in cones for q in c}:
        top = [max(cones[(k + i) % n].get(q, 0) for i in range(short)) for k in range(n)]
        for k in range(n):
            a = min(top[(k - i) % n] for i in range(short))
            if a:
                out[k][q] = a
    return out


def lit(c, a):
    """A colour under the lantern's light."""
    r, g, b = rgb(c)
    warm = gk.hexc((min(255, r * 1.4 + 108), min(255, g * 1.2 + 76), b * .5 + 22))
    return mix(mix(c, mix(warm, '#FFDC80', .34), a), '#C87864', .3 * (1 - a))       # its dim edge is rosy, not grey


# ---- the ninja

SUIT, SUIT_D, RIM = '#3438A0', '#20206C', '#A8C0FF'
SKIN, SKIN_D = '#FFD0A4', '#DC9480'
SCARF, SCARF_D = '#FF7A2C', '#D04828'
NINJA_PAL = {'i': SUIT, 'I': SUIT_D, 'f': SKIN, 'e': '#100C30', 'h': SKIN, 's': SCARF, 'S': SCARF_D,
             'b': '#6C74DC', 'k': '#181850'}
HOOD = ['......iiiii......',
        '....iiiiiiiiI....',
        '...iiiiiiiiiII...',
        '...iiiiiiiiiII...',
        '...iiffffffffI...',
        '...iifffeffefI...',
        '...iifffeffefI...',
        '...iiiiiiiiiII...',
        '....iiiiiiiiI....']
BODIES = {
    'step': ['.sssssssssssS....',
             'ssS..iiiiiiI.....',
             's...iiiiiiiiihh..',
             '....IiiiiiiI.h...',
             '....bbbbbbbb.....',
             '...iiiiIIIIII....',
             '..iiii....IIII...',
             '..kkk......kkkk..'],
    'pass': ['..ssssssssssS....',
             '.ssS.iiiiiiI.....',
             '.s..iiiiiiiihh...',
             '....IiiiiiiI.....',
             '....bbbbbbbb.....',
             '....iiiiiIIII....',
             '.....iii..IIk....',
             '.....kkkk..k.....'],
    'reach': ['..ssssssssssS....',
              '.ssS.iiiiiiiiiihh',
              '.s..iiiiiiiiiiihh',
              '....IiiiiiiI.....',
              '....bbbbbbbb.....',
              '....iiiiIIII.....',
              '....iiii.IIII....',
              '....kkkk..kkkk...'],
    'hide': ['..ssssssssssS....',
             '.ssS.iiiiiiiI....',
             '.s.iiiiiiiiiII...',
             '...iiiiiiIIIII...',
             '...kkkkk.kkkkk...'],
}
BODIES['hold'] = BODIES['pass'][:2] + ['.s..iiiiiiiiiihh.'] + BODIES['reach'][3:]
BODIES['peek'] = BODIES['hide']


def ninja(pose, flip):
    """The ninja round (0, 0), the ground under the middle: the pixels, and how dear each is to calm()."""
    rows = HOOD + BODIES[pose]
    fig, dear = {}, {}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != '.':
                q = ((16 - i if flip else i) - 8, j - len(rows) + 1)
                fig[q] = NINJA_PAL[ch]
                dear[q] = EYES if ch == 'e' else 6 if ch == 'f' else 4 if j < len(HOOD) else 3
    if pose == 'hold':
        for (i, j), c in gk.shifted(cake(*CAKES[2][2:]), 5, -7).items():
            fig[(i, j)], dear[(i, j)] = c, 5
    # moonlight on the edges that face up and left
    for (x, y), c in list(fig.items()):
        if c in (SUIT, SUIT_D) and ((x - 1, y) not in fig or (x, y - 1) not in fig):
            fig[(x, y)] = RIM if c == SUIT else mix(RIM, SUIT, .5)
    return fig, dear


# ---- the guard

GUARD_PAL = {'k': '#2C1C38', 'K': '#54386C', 'f': '#FFC898', 'F': '#D08C70', 'c': '#FF9480', 'e': '#1C1030',
             'm': '#8C3040', 'M': '#E86C6C', 'r': '#C45838', 'R': '#8C3440', 'q': '#F08C4C', 'b': '#34346C',
             'w': '#FFF0D8', 'p': '#4C3C78', 'z': '#E0B878', 'h': '#FFC898', 'W': '#FFFFFF'}
HEADS = {
    'sleepy': ['.......kkk......',
               '........kk......',
               '....KKKKkkkk....',
               '...Kkkkkkkkkkk..',
               '..fffffffkkkkkk.',
               '..ffffffffffkkk.',
               '..feeffffeeffkk.',
               '..ffffffffffffF.',
               '..ccffmmffccffF.',
               '..ffffffffffffF.',
               '....ffffffffF...'],
    'yawn': ['.......kkk......',
             '........kk......',
             '....KKKKkkkk....',
             '...Kkkkkkkkkkk..',
             '..fffffffkkkkkk.',
             '..feeffffeeffkk.',
             '..fffffffffffkk.',
             '..ccffmmmfccffF.',
             '..cffmmmmmfcffF.',
             '..fffmMMMmffffF.',
             '....ffmmmfffF...'],
    'look': ['.......kkk......',
             '........kk......',
             '....KKKKkkkk....',
             '...Kkkkkkkkkkk..',
             '..fffffffkkkkkk.',
             '..feWffffeWffkk.',
             '..feWffffeWffkk.',
             '..ffffffffffffF.',
             '..ccffmmffccffF.',
             '..fffmffmfffffF.',
             '....ffffffffF...'],
}
ROBE = ['...qrrwwwwrrrR..',
        '..qrrrrwwrrrrrR.',
        'hhhqqrrrrrrrrrRR',
        'hhhqqrrrrrrrrrRR',
        '..qrrrrrrrrrrrRR',
        '..qrrrrrrrrrrrRR',
        '..bbbbbbbbbbbbbb',
        '..qrrrrrrrrrrrRR',
        '...rrrrrrrrrrRR.',
        '....ppp...ppp...',
        '...zzzz..zzzz...']
PAPER_LANTERN = ['..kkk..',
                 '.ywwwy.',
                 'ywwwwwy',
                 'yyyyyyy',
                 'ywwwwwy',
                 '.yyyyy.',
                 '..kkk..']


def guard(plan, k):
    mood = at_frame(GUARD, k)
    head = {'hungry': 'look', 'scratch': 'look', 'scratch2': 'look'}.get(mood, mood)
    fig = gk.shifted(sprite(HEADS[head] + ROBE, GUARD_PAL), 48, 41)
    if mood.startswith('scratch'):                   # the free arm goes up and the hand rubs the crown
        n = int(mood == 'scratch2')
        arm = {(62 - i, 50 - 2 * i + j): GUARD_PAL['q'] for i in range(2) for j in (0, 1, 2)}
        arm.update({(63 - i, 50 - 2 * i + j): GUARD_PAL['r'] for i in range(2) for j in (0, 1, 2)})
        arm.update({(59 - n + i, 42 + j): GUARD_PAL['f'] for i in range(4) for j in range(3) if (i, j) != (0, 2)})
        arm.update({(62 - n, 45): GUARD_PAL['F'], (61 - n, 45): GUARD_PAL['f']})
        fig.update(outlined(arm, GUARD_PAL['k']))
    fig = outlined(fig, INK)
    ax, ay = plan.apex                               # the pole, and the lantern that hangs from it
    tall = 54 - (ay - 5)
    for j in range(tall + 1):
        fig[(49 - round(9 * j / tall), 54 - j)] = '#C08C60'
    fig.update(gk.shifted(outlined(sprite(PAPER_LANTERN, {'k': '#54304C', 'y': '#FFD468', 'w': '#FFFBE4'}), '#5C3450'),
                          ax - 3, ay - 3))
    return {q: c for q, c in fig.items() if 0 <= q[0] < N and 0 <= q[1] < N}


DREAM_ROWS = ['..wwwwww..',
              '.wwwwwwww.',
              'wwwwwwwwww',
              'wwwwwwwwww',
              'wwwwwwwwww',
              '.wwwwwwww.',
              '..wwwwww..']


def dream(k):
    """A thought of the pink cake over the guard's head: (pixels, strength)."""
    start, end = DREAM
    a = .5 if k in (start, end) else 1 if start < k < end else 0
    px = gk.shifted(sprite(DREAM_ROWS, {'w': '#F4F4FF'}), 0, 0)
    px.update(gk.shifted(cake(*CAKES[2][2:]), 3, 1))
    px = outlined(gk.shifted(px, 53, 29), '#48427C')
    px.update({(58, 38): '#F4F4FF', (59, 38): '#F4F4FF', (57, 40): '#F4F4FF'})
    return gk.clip(px, 0, 0, N - 1, N - 1), a


EYE = {0: ['...........', '...........', 'w.........w', '.ww.....ww.', '...wwwww...', '.v.v.v.v.v.'],
       1: ['...vvvvv...', '.vvvvvvvvv.', 'vvvvvvvvvvv', 'wcccbbbcccw', '.wccbbbccw.', '...wwwww...'],
       2: ['...wwwww...', '.wwcbbbcww.', 'wcccbCbcccw', 'wcccbbbcccw', '.wccbbbccw.', '...wwwww...']}


def meter(k):
    """How awake the guard is: an eye that is shut, half shut or open."""
    px = sprite(EYE[at_frame(ALERT, k)],
                {'w': '#FFD468', 'c': '#FFFFFF', 'b': '#2C5CA8', 'C': '#10123C', 'v': '#8C6CC4'})
    return outlined(gk.shifted(px, 50, 2), INK)


# ---- fireflies: each glows once a loop, slowly

def fireflies(plan, k):
    for x, y, start in ((9, plan.coping - 3, 2), (9, plan.coping - 8, 26)):
        j = (k - start) % FRAMES
        if j < 12:
            yield (x, y), (.4, .4, .75, .75, 1, 1, 1, 1, .75, .75, .4, .4)[j]


# ---- a frame

def compose(plan, k):
    d = dict(plan.still)
    pile = {}
    for i, (dx, dy, light, shade) in enumerate(CAKES):
        if i < 2 or not TAKEN[0] <= k < TAKEN[1]:
            pile.update(gk.shifted(cake(light, shade), 43 + dx, plan.foot - 9 + dy))
    d.update({q: c for q, c in outlined(pile, WOOD_D).items() if q in pile or q[1] < plan.foot - 2})
    for q, a in plan.cones[k].items():
        d[q] = lit(d[q], a)
    worth = {}
    column, pose, flip = at_frame(NINJA, k)
    fig, dear = ninja(pose, flip)
    ahead = pose not in ('peek', 'hide')             # on the move, the ninja passes in front
    for (i, j), c in fig.items():
        q = (column + i, plan.foot + 2 + j)
        if q in d and (ahead or q not in plan.props):
            d[q], worth[q] = c, dear[(i, j)]
    for q, a in fireflies(plan, k):
        d[q] = mix(d[q], '#E8FF8C', a)
    for q, c in guard(plan, k).items():
        d[q], worth[q] = c, 4
    px, a = dream(k)
    if a:
        for q, c in px.items():
            d[q] = mix(d[q], c, a)
    if plan.art:
        d.update(meter(k))
    return d, worth


# ---- comfort

def luma(c):
    r, g, b = rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


EYES, BEHIND, SPECK = 12, 2, 350


def calm(frames, worth, step=11.9):
    """Where a pixel would turn lighter, darker and lighter again (or the other way) in three frames running, by
    `step` luma or more each time, one of them takes the colour it has a frame before or after, or a
    neighbour's: the choice that is nearest to its own colour and leaves no speck on its own. worth: for each frame
    {pixel: how dear it is to change} (BEHIND where it is not named), so the ninja's eyes give way last.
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
                        speck = SPECK * (max(0, 3 - kin) + 7 * (kin < 2)) + (9000 if apart else 0)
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
        drawn = [compose(plan, k) for k in range(FRAMES)]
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
    v.anim('stealth', moving, role='light', lit=False)


# ---- sheets to look at

KEYS = (0, 8, 11, 21, 28, 32, 36, 42)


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
    for i, (name, k) in enumerate((v, k) for v in shown for k in (6, 20)):
        page.paste(shown[name][k], (12 + i * (2 * N + 12), 12))
        page.paste(shown[name][k].resize((2 * N, 2 * N), Image.NEAREST), (12 + i * (2 * N + 12), N + 24))
    page.save(os.path.join(folder, 'panel.png'))


KEEP = {INK, RIM, *NINJA_PAL.values(), *GUARD_PAL.values(), *(c for q in CAKES for c in q[2:])}

if __name__ == '__main__':
    FITTED = all_frames()
    _, problems, code = gk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=KEEP,
                                 background={"gradient": [SKY[0][1], SKY[-1][1]]})
    sheets()
    low = min(contrast(rgb(t), rgb(stops_colour(SKY, y))) for t, rows in zip(TEXT, ((5, 16), (17, 25)))
              for y in range(*rows))
    print(f'text on the sky: {low:.2f}:1 at least')
    if low < MIN_TEXT_CONTRAST:
        problems = list(problems) + [f'text contrast {low:.2f}:1']
    gk.finish(problems, code)
