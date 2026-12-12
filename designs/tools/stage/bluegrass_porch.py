"""bluegrass-porch: Bluegrass Porch, the seventh of Music II: Stage and Street. A misty early morning seen from a
cabin's porch: weathered planks, two posts, a ceiling painted old blue-green and the scalloped edge of a tin roof,
and beyond it blue ridges fading one behind another into honey-coloured mist. An older man in a flat cap sits in a
rocking chair and plays the banjo; a tall woman with dark hair plucks an upright bass; a hound sleeps on the boards.
The art version opens the sky and adds a young woman with copper hair over one shoulder, standing between them with a mandolin.

The story, once a loop: they play at an easy pace in held poses, the chair rocks a little and the mist drifts.
Then the mandolin player steps forward and leans into a break. The others turn their heads to watch, the banjo
player nods back, and the hound lifts its ear and thumps its tail twice. She steps back and all is easy again.

On the face the shaded ceiling is behind the clock, and the banjo player takes the break."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw  # noqa: E402
import stage_kit as sk  # noqa: E402
from stage_kit import C, M, N, INK, ease, lay, line, mix, moved, outlined, put, sprite  # noqa: E402

SLUG = 'bluegrass-porch'
FRAMES = 48
SPEED = 200
META = {"title": "Bluegrass Porch", "category": "creative",
        "description": "Banjo, mandolin and upright bass on a mountain porch in the morning mist, while a hound naps "
                       "on the boards. #music #bluegrass #pixelart"}

sk.register_ramps({'bass': sk.make_ramp(['#2A0E12', '#5C2420', '#96452A', '#CC7038', '#F4AE68'])})

CEILING = [(0, '#1C343C'), (12, '#274650'), (25, '#33565C')]        # the shaded boards behind the clock
EDGE = C('#2A1A22')         # the soft dark edge between a thing and the person who holds it

# Where each thing stands: the left of the shoulders, and the row under the soles
SITTER = {False: (10, 62), True: (6, 61)}
BASSIST = {False: (42, 62), True: (44, 58)}
MANDOLIN = (28, 54)
HOUND = {False: (27, 54), True: (26, 54)}
EAVE = {False: 24, True: 4}     # the first row of the beam under the roof's edge
FLOOR = 50                  # the first row of the porch's boards

# ---- when things happen (frames)

STEP, LOOK, NOD, BACK, AWAY = 14, 17, 26, 36, 38
PICK = [(0, 'a'), (4, 'b'), (8, 'a'), (12, 'b'), (16, 'a'), (20, 'b'), (24, 'a'), (28, 'b'), (32, 'a'), (36, 'b'),
        (40, 'a'), (44, 'b'), (FRAMES, None)]
BREAK = [(0, 'a'), (4, 'b'), (8, 'a'), (STEP, 'b'), (17, 'a'), (20, 'b'), (23, 'a'), (26, 'b'), (29, 'a'), (32, 'b'),
         (BACK, 'a'), (40, 'b'), (44, 'a'), (FRAMES, None)]
PLUCK = [(0, 'a'), (6, 'b'), (12, 'a'), (18, 'b'), (24, 'a'), (30, 'b'), (36, 'a'), (42, 'b'), (FRAMES, None)]
ROCK = [(0, 0), (4, 1), (12, 0), (20, 1), (28, 0), (36, 1), (44, 0), (FRAMES, None)]
TAP = [(0, 0), (4, 1), (8, 0), (12, 1), (16, 0), (20, 1), (24, 0), (28, 1), (32, 0), (36, 1), (40, 0), (44, 1), (FRAMES, None)]
EAR = [(0, 0), (22, 1), (36, 0), (FRAMES, None)]
TAIL = [(0, 0), (25, 1), (28, 0), (31, 1), (34, 0), (FRAMES, None)]


def now(timeline, k):
    return sk.pose_at(timeline, k)[0]


# ---- shapes

def mask(poly):
    """The pixels more than half inside a polygon."""
    s = 8
    im = Image.new('L', (N * s, N * s))
    ImageDraw.Draw(im).polygon([(x * s, y * s) for x, y in poly], fill=255)
    im = im.resize((N, N), Image.BOX)
    return {(x, y) for x in range(N) for y in range(N) if im.getpixel((x, y)) > 127}


def along(points, t):
    """The value at t of (t, value) points, eased between."""
    for (a, u), (b, v) in zip(points, points[1:]):
        if t <= b:
            return u + (v - u) * ease((t - a) / (b - a))
    return points[-1][1]


def limb(points, cell, width=3):
    """An arm or leg: straight pieces from point to point, `width` columns wide, its far side a step darker."""
    out = {}
    dark = (cell[0], cell[1], cell[2] - 1.2, cell[3])
    for (xa, ya), (xb, yb) in zip(points, points[1:]):
        for x, y in line(xa, ya, xb, yb):
            for i in range(width):
                for j in (0, 1):
                    out[(x + i, y + j)] = cell
    return {q: (dark if (q[0], q[1] + 1) not in out else p) for q, p in out.items()}


def hand(x, y, cell):
    return {(x + i, y + j): cell for i in range(3) for j in range(3) if (i, j) != (2, 2)}


def face(out, cells, at, eyes, mouth, look=0, down=0):
    """Eyes and a small level mouth on a head: look: columns turned to a side; down: rows bowed."""
    for x, y in eyes:
        out[(x + look, y + down)] = cells['e']
    for x, y in mouth:
        out[(x + look, y + down)] = cells['m']
    return moved(out, *at)


# ---- the banjo player, in a rocking chair. Column 0 is the left of his shoulders, row 0 the top of his cap

B = {'c': M('st_concrete', 5.4, .3), 'C': M('st_concrete', 3.6, .3), 'h': M('st_hair_grey', 6.2, .3),
     'w': M('st_hair_grey', 7.2, .3), 'f': M('st_skin_d', 5.8, .4), 'F': M('st_skin_d', 4.4, .4),
     'e': C('#1A0C14'), 'm': C('#6A2C2C'), 's': M('st_cloth_red', 4.4, .4), 'S': M('st_cloth_red', 3.0, .4),
     'd': M('st_denim', 4.0, .4), 'D': M('st_denim', 2.8, .4), 'b': M('st_wood', 3.6, .3), 'B': M('st_wood', 2.2, .3)}
CAP = ['...ccccc....',
       '..ccccccc...',
       '.cccccccccC.',
       '.cCCCCCCCCCC',
       '.hhffffffhF.',
       '.hhffffffhF.',
       '.hhfffffffF.',
       '..hffffffw..',
       '..wwwwwwww..',
       '..hwwwwwwh..',
       '...hwwwwh...']
CAP_TURNED = ['...ccccc....',             # his face towards the others
              '..ccccccc...',
              '.cccccccccc.',
              '..cCCCCCCCCC',
              '..hhhffffff.',
              '..hhhffffff.',
              '..hhhfffffff',
              '...hhffffff.',
              '...wwwwwwww.',
              '...hwwwwwwh.',
              '....hwwwwh..']
SHIRT = ['...sshhss...',
         '.ssssFFsssS.',
         'ssssssssssSS',
         'ssssssssssSS',
         'sssssssssSSS',
         '.sssssssssS.',
         '.sssssssssS.',
         '.sssssssssS.',
         '.sssssssssS.']
THIGHS = ['....dddddddddd......',
          '..dddddddddddddddd..',
          '.ddddddDDDDddddddddd',
          '.dddddD....DDddddddd',
          '.ddddD.......Dddddd.']


def chair(rock):
    """The rocking chair: a ladder back behind his shoulder, a seat and one long curved rocker under it."""
    top, side = M('st_wood', 6.0, .3), M('st_wood', 4.2, .3)
    px = {}
    for x0, x1 in ((-6, -4), (5, 6)):                                 # the back's two posts, with round tops
        for x, y in line(x0, 4, x1, 25):
            px[(x, y)], px[(x + 1, y)] = top, side
    for y in (6, 10, 14):
        for x in range(-4, 5):
            px[(x, y)], px[(x, y + 1)] = top, side
    for x, y in line(-4, 21, 15, 21):
        px[(x, y)], px[(x, y + 1)] = top, side
    for x in (-3, 13):
        for y in range(22, 29):
            px[(x, y)], px[(x + 1, y)] = top, side
    px = moved(px, -rock, 0)
    for i in range(27):                                                 # the rocker, its tail lower when he leans back
        x = i - 7
        u = (i - 13 + 4 * rock) / 13
        y = 30 - round(2.4 * u * u)
        px[(x, y)], px[(x, y + 1)] = top, side
    return outlined(px)


def banjo(cx, cy, tip):
    """A five-string banjo: a round white head in a wooden rim with a bright hoop, a bridge, strings, a long neck with
    frets and a peg partway up it, and a small peghead with its pegs. (cx, cy): the head's middle; tip: the neck's end."""
    out = {}
    dx, dy = tip[0] - cx, tip[1] - cy
    long = math.hypot(dx, dy)
    ux, uy = dx / long, dy / long
    for x in range(int(cx) - 8, int(tip[0]) + 6):
        for y in range(int(tip[1]) - 6, int(cy) + 8):
            a, b = (x - cx) * ux + (y - cy) * uy, (x - cx) * -uy + (y - cy) * ux     # along the neck, and across it
            d = math.hypot(x - cx, y - cy)
            c = None
            if 4 < a <= long - 4 and -1.05 < b <= 1.05:
                c = M('st_wood', 3.4 if b > 0 else 5.2, .2)
            if long - 4 < a <= long + 1 and abs(b) <= 1.6:
                c = M('st_wood', 4.4 if b > 0 else 6.0, .2)
            if d <= 6.9:
                c = M('st_wood', 5.4 if x - cx + y - cy < 0 else 4.0, .2)
            if d <= 6.1:
                c = M('st_brass', 7.8 if x - cx + y - cy < 0 else 5.6, .1)
            if d <= 5.2:
                c = C('#FFF8E6' if x - cx + y - cy < 4 else '#E4DAC8')
            if c:
                out[(x, y)] = c

    def at(a, b):
        return math.floor(cx + a * ux - b * uy + .5), math.floor(cy + a * uy + b * ux + .5)
    for a in range(-4, 6):                                              # the strings over the head, to the tailpiece
        out[at(a, 0)] = C('#D2C2AA')
    for b in (-1, 0, 1):
        out[at(-2, b)] = C('#5A3424')
    for a in (8, 11, 14):                                               # frets
        out[at(a, -.4)] = C('#F0DCA8')
    out = outlined(out, EDGE)
    for a, b in ((10.5, -2.2), (long - 2.6, -2.8), (long + .4, -2.8), (long - 2.6, 2.6), (long + .4, 2.6)):
        out[at(a, b)] = C('#FFF0C8')                                    # the fifth string's peg, and the other four
    return out


def sitter(k, art):
    """He plays, and rocks. In the art he turns to watch the break and nods; on the face the break is his."""
    rock = now(ROCK, k)
    lead = not art and STEP <= k < BACK
    if lead:
        rock = 0
    pick = now(PICK if art else BREAK, k)
    fig = chair(rock)
    up = {}
    up.update(sprite(SHIRT, B, 0, 10))
    nod = art and (NOD <= k < NOD + 4 or NOD + 8 <= k < NOD + 11)
    look = 1
    if art and LOOK <= k < AWAY:
        look = 2
    if lead and k >= STEP + 2:
        look = 2
    dip = 1 if nod or (lead and k >= STEP + 2) else 0
    up.update(face(sprite(CAP_TURNED if look == 2 else CAP, B), B, (0, dip), [(3, 5), (6, 5)], [(4, 8), (5, 8), (6, 8)], 3 if look == 2 else 0))
    legs = {}
    legs.update(sprite(THIGHS, B, -2, 18))
    legs.update(limb([(0, 22), (-1, 27)], B['d'], 4))
    legs.update(limb([(14, 22), (14, 27)], B['d'], 4))
    toe = now(TAP, k)
    legs.update(sprite(['.bbbb.', 'bbbbbb', 'BBBBBB'], B, -3, 28))
    legs.update(sprite(['bbbbb.', 'bbbbbb', 'BBBBBB'] if not toe else ['bbbbbb', 'bbbbbb', 'BBB...'], B, 14, 28))
    fig.update(outlined(legs))
    lift = -2 if lead else 0
    neck = limb([(11, 12), (14, 16)], B['s'], 3)
    up.update(outlined(neck, EDGE))
    up.update(banjo(4.5, 20 + lift, (19 if art else 20.5, (6 if art else 4.5) + lift)))
    up.update(outlined(hand(12, 10 + lift if pick == 'a' else 11 + lift, B['f']), EDGE))
    arm = limb([(-1, 12), (-4, 15)], B['s'], 3)
    reach = (3, 17 + lift) if pick == 'a' else (4, 19 + lift)
    fore = limb([(-4, 16 + lift), (reach[0] - 1, reach[1])], B['f'], 2)
    fore.update({(reach[0] + i, reach[1] + j): B['f'] for i, j in ((0, 0), (1, 0), (0, 1), (1, 1), (2, 1), (1, 2))})
    fore.update(arm)
    up.update(outlined(fore, EDGE))
    fig.update(outlined(moved(up, -rock, 0)))
    x, y = SITTER[art]
    return moved(sk.rim(fig, (-1, 0), 1.6), x, y - 31)


# ---- the bass player and her bass. Column 0 is the left of her shoulders

W = {'H': M('st_hair_black', 3.8, .3), 'L': M('st_hair_black', 6.6, .3), 'f': M('st_skin_c', 6.4, .4),
     'F': M('st_skin_c', 4.8, .4), 'e': C('#24121C'), 'm': C('#A0443C'), 's': M('st_cloth_blue', 4.6, .4),
     'S': M('st_cloth_blue', 3.2, .4), 'd': M('st_cloth_white', 2.4, .4), 'D': M('st_cloth_white', 1.4, .4),
     'b': M('st_wood', 3.0, .3), 'B': M('st_wood', 1.8, .3)}
DARK = ['...LLLLL...',
        '..LLHHHHH..',
        '.LHHHHHHHH.',
        '.HHHHHfffH.',
        '.HHfffffFH.',
        '.HHfffffFH.',
        '.HHfffffFH.',
        '.HHfffffFH.',
        '.HH.ffFF.H.',
        '.HH.fFF..H.']
DARK_TURNED = ['...LLLLL...',            # her face towards the others
               '..LLHHHHH..',
               '.LHHHHHHHH.',
               '.HffffHHHH.',
               '..ffffFHHH.',
               '.fffffFHHH.',
               '..ffffFHHH.',
               '..ffffFHHH.',
               '...fffFHHH.',
               '....fFFHHH.']
BLOUSE = ['...sfFFs...',
          '.ssssssssS.',
          'sssssssssSS',
          'sssssssssSS',
          'sssssssssSS',
          '.sssssssSS.',
          '.sssssssSS.',
          '.sssssssSS.',
          '.sssssssSS.',
          '.sssssssSS.']


def bass(foot, tall=42, lean=5):
    """An upright bass: sloping shoulders, waist and wide lower bout, f-holes, a bridge, a long dark fingerboard with
    strings, pegs and a scroll, on its end pin. foot: the pin's point."""
    fx, fy = foot
    body = [(0, 1.4), (.07, 2.6), (.2, 5.3), (.3, 5.2), (.46, 3.9), (.54, 4.1), (.76, 7.1), (.88, 6.9), (1, 3.4)]
    base, high = fy - 2, 25
    out = {}

    def mid(y):
        return fx + lean * (fy - y) / tall
    for y in range(base - high, base + 1):
        t = (y - base + high) / high
        half = along(body, t)
        for x in range(N + 8):
            u = (x - mid(y)) / half
            if abs(u) <= 1:
                out[(x, y)] = M('bass', 7.4 - 2.6 * u - (1.4 if u > 1 - 1 / half else 0), .3)
    out[(round(mid(fy)), fy)] = out[(round(mid(fy - 1)), fy - 1)] = M('st_chrome', 7, .2)
    top = fy - tall
    for y in range(top + 4, base - high + 14):                          # the neck and the fingerboard over the body
        x = round(mid(y))
        out[(x - 1, y)] = M('st_wood', 4.6, .2) if y < base - high else C('#2C1C22')
        out[(x, y)] = C('#2C1C22')
        out[(x + 1, y)] = C('#3E2A2E') if y >= base - high else M('st_wood', 2.8, .2)
    y = base - 8
    for i in range(y - 3, y):                                           # a string down to the bridge
        out[(round(mid(i)), i)] = C('#2C1C22')
    for i in (-1, 0, 1):
        out[(round(mid(y)) + i, y)] = C('#F8E4B4')
    for i in range(y + 1, base):                                        # the tailpiece, under the bridge
        for j in ((-1, 0, 1) if y + 3 <= i < y + 6 else (0,)):
            out[(round(mid(y)) + j, i)] = C('#3C1E22')
    x = round(mid(y))
    for dx, dy in ((3, -2), (4, -2), (4, -1), (4, 0), (4, 1), (4, 2), (5, 2)):     # the f-holes
        out[(x + dx, y + dy)] = out[(x - dx, y + dy)] = C('#34141A')
    x = round(mid(top + 3))
    box = sprite(['.ooo.', 'oOOoo', 'oOkoo', 'ooooO', '..ooO', '..ooO', '..ooO'],
                 {'o': M('bass', 7.4, .2), 'O': M('bass', 4.6, .2), 'k': C('#34141A')}, x - 2, top - 2)
    out.update(box)
    out = outlined(out)
    for dx, y in ((-3, top + 3), (3, top + 2), (-3, top + 5), (3, top + 4)):
        out[(x + dx, y)] = M('st_brass', 7.4, .2)
    return out


def bassist(k, art):
    x0, foot = BASSIST[art]
    tall = 36 if art else 33
    watch = LOOK <= k < AWAY
    nod = not art and NOD <= k < NOD + 4
    fig = {}
    legs = limb([(1, 19), (1, tall - 4)], W['d'], 4)
    legs.update(limb([(6, 19), (7, tall - 4)], W['d'], 4))
    toe = now(TAP, (k + 4) % FRAMES)
    legs.update(sprite(['.bbbb', 'bbbbb', 'BBBBB'] if not toe else ['bbbbb', '.bbbb', '..BBB'], W, -1, tall - 3))
    fig.update(outlined(legs))
    up = sprite(BLOUSE, W, 0, 10)
    up.update(face(sprite(DARK_TURNED if watch else DARK, W), W, (0, 1 if nod else 0), [(3, 5), (5, 5)] if watch else [(4, 5), (7, 5)],
                   [(3, 7), (4, 7)] if watch else [(5, 7), (6, 7)]))
    up.update(limb([(8, 12), (12, 15)], W['s'], 3))
    fig.update(outlined(up))
    fig = moved(sk.rim(fig, (-1, 0), 1.6), x0, foot - tall)
    top = foot - tall
    fig.update(bass((x0 + 9, foot + 1)))
    pick = now(PLUCK, k)
    left = limb([(13, 14), (13, 10)], W['f'], 2)                        # her left hand, high on the neck
    left.update(hand(11, 8, W['f']))
    fig.update(moved(outlined(left, EDGE), x0, top))
    hx, hy = (9, 17) if pick == 'a' else (9, 19)
    arm = limb([(-1, 17), (hx - 1, hy)], W['f'], 2)
    arm.update(hand(hx, hy, W['f']))
    arm.update(limb([(-1, 12), (-2, 16)], W['s'], 3))
    fig.update(moved(outlined(arm, EDGE), x0, top))
    return fig


# ---- the mandolin player (art only). Column 0 is the left of her shoulders

A = {'H': M('st_hair_copper', 4.6, .3), 'L': M('st_hair_copper', 6.8, .3), 'f': M('st_skin_a', 6.4, .4),
     'F': M('st_skin_a', 5.0, .4), 'e': C('#2A1620'), 'm': C('#B4504A'), 's': M('st_cloth_white', 7.0, .3),
     'S': M('st_cloth_white', 5.2, .3), 'd': M('st_denim', 5.0, .4), 'D': M('st_denim', 3.6, .4),
     'b': M('st_wood', 4.0, .3), 'B': M('st_wood', 2.6, .3), 'o': M('bass', 8.6, .2), 'O': M('bass', 6.0, .2),
     'k': C('#2C1820'), 'n': M('st_wood', 3.0, .2), 'y': C('#FFF0C8'), 'r': C('#FFE9B8')}
COPPER = ['...LLLLL...',
          '..LLLHHHH..',
          '.LLHHHHHHH.',
          '.LHHfffHHH.',
          '.HfffffffH.',
          '.HfffffffH.',
          '.HfffffffH.',
          '.HfffffffH.',
          '..HfffffHH.',
          '...fFFF.HH.']
CREAM = ['...sffFsHL.',
         '.ssssssSHH.',
         'ssssssssHLS',
         'ssssssssHHS',
         'sssssssssLS',
         '.sssssssSS.',
         '.sssssssSS.',
         '.sssssssSS.',
         '.sssssssSS.']
MANDO = ['..............yny',
         '.............ynny',
         '.............nnn.',
         '...........nnn...',
         '...ooooo.nnn.....',
         '.ooooooonnn......',
         'oooookknnoO......',
         'ooookkkooOO......',
         'ooorkkooOO.......',
         'oorroooOOO.......',
         'ooorooOOO........',
         '.oooOOOO.........',
         '...OOO...........']


def picker(k):
    out = STEP <= k < BACK                                              # forward, for her break
    pick = now(BREAK, k)
    legs = limb([(1, 19), (1, 29)], A['d'], 4)
    legs.update(limb([(6, 19), (6, 29)], A['d'], 4))
    toe = now(TAP, (k + 2) % FRAMES)
    legs.update(sprite(['.bbbb.', 'bbbbb.', 'BBBBB.'], A, 0, 30))
    legs.update(sprite(['bbbb..', 'bbbbb.', 'BBBBB.'] if not toe or out else ['bbbbb.', 'bbbb..', 'BBB...'], A, 6, 30))
    fig = outlined(legs)
    up = sprite(CREAM, A, 0, 10)
    up.update(face(sprite(COPPER, A), A, (-1 if out else 0, 1 if out else 0), [(3, 5), (6, 5)], [(4, 7), (5, 7)], 0))
    up.update(outlined(limb([(9, 12), (11, 15)], A['s'], 3), EDGE))
    y = 10 if out else 12
    hx, hy = (5, y + 7) if pick == 'a' else (5, y + 9)
    arm = limb([(-4, 18), (1, y + 10)], A['f'], 2)
    arm.update(limb([(-1, 12), (-3, 16)], A['s'], 3))
    up.update(outlined(arm, EDGE))
    up.update(outlined(sprite(MANDO, A, -3, y), EDGE))
    up.update(outlined(hand(9, y + 2 if pick == 'a' else y + 3, A['f']), EDGE))
    up.update({(hx + i, hy + j): A['f'] for i, j in ((0, 0), (1, 0), (0, 1), (1, 1), (2, 1), (0, 2), (1, 2))})
    fig.update(outlined(up))
    x, foot = MANDOLIN
    return moved(sk.rim(fig, (-1, 0), 1.6), x, foot - 33 + (2 if out else 0))


# ---- the hound, asleep on its side with its chin on its paws

D = {'t': C('#D89A54'), 'T': C('#B06C38'), 'b': C('#4E3438'), 'B': C('#6A4A48'), 'E': C('#8C4426'), 'n': C('#1E1218'),
     'w': C('#F8EAD2'), 'W': C('#D4BCA0'), 'e': C('#2A1620'), 'k': EDGE}
DOG = ['..........BBBB.....',
       '........BBbbbbbTT..',
       '..tttt.kbbbbbbTttT.',
       '.tttEEEkbbbbbTttttT',
       'tteeEEEEkbbbbTttttT',
       'wwttEEEEkttttkTtttT',
       'nwwwtEEEkttttTkTttT',
       '.wwwwEEkwwwwkwwwwwT']


def hound(k, art):
    fig = sprite(DOG, D, 0, 0)
    if now(EAR, k):                                                     # the ear lifts off its cheek
        for q in ((4, 4), (5, 4), (6, 4), (7, 4), (4, 5), (5, 5), (6, 5), (7, 5), (5, 6), (6, 6), (7, 6), (4, 3)):
            fig[q] = D['t']
        for q in ((5, 7), (6, 7)):
            fig[q] = D['w']
        for q in ((5, 2), (6, 2), (5, 1), (6, 1), (7, 1), (6, 0), (7, 0), (8, 0), (7, -1), (8, -1)):
            fig[q] = D['E']
    tail = [(19, 7), (20, 7), (21, 7), (19, 6)] if not now(TAIL, k) else [(19, 4), (20, 3), (21, 2), (19, 3), (20, 2)]
    for q in tail:
        fig[q] = D['T']
    fig[tail[2]] = D['w']
    return moved(outlined(fig), *HOUND[art])


# ---- the morning

MIST = '#E9DDB4'
# Ridges from the farthest: (row of the crest, height of its waves, seed, colour, rows until the mist hides it)
RIDGES = {True: [(18, 4.5, 1.2, '#9DB6B6', 11), (25, 5.2, 3.4, '#6E97A4', 13), (33, 4.4, 5.2, '#47757F', 13),
                 (40, 3.0, 7.9, '#31605A', 16)],
          False: [(31, 2.4, 1.2, '#9DB6B6', 8), (35, 3.2, 3.4, '#6E97A4', 9), (40, 2.8, 5.2, '#47757F', 10),
                  (44, 2.0, 7.9, '#31605A', 14)]}
AIR = {True: [(0, '#7FA3A8'), (8, '#A9C2B4'), (16, '#EBDDA8'), (24, '#FBE0A0')],
       False: [(20, '#A9C2B4'), (26, '#E6DCAC'), (34, '#FBE0A0')]}


def crest(i, x, art):
    """The row where a ridge begins in column x, with no single-pixel notches."""
    y, h, s, _, _ = RIDGES[art][i]
    near = [round(y - h * (.6 * math.sin(q * .085 + s) + .5 * math.sin(q * .21 + 2 * s))) for q in range(x - 3, x + 4)]
    return sorted(near)[3]


def morning(k, art):
    """The sky, the ridges and the mist that lies between them and drifts, one slow wave a loop."""
    f = {}
    sun = (34, 22) if art else (33, 34)
    for y in range(EAVE[art], FLOOR):
        for x in range(N):
            c = sk.stops_colour(AIR[art], y)
            c = mix(c, '#FFF0BC', .6 * max(0, 1 - math.hypot(x - sun[0], (y - sun[1]) * 1.3) / 26))
            for i, (_, _, s, tone, deep) in enumerate(RIDGES[art]):
                d = y - crest(i, x, art)
                if d >= 0:
                    drift = 2 * math.sin(2 * math.pi * (x / 64 + (-1) ** i * k / FRAMES) + s) + math.sin(2 * math.pi * x / 32 + s)
                    c = mix(tone, MIST, (.82 - .12 * i) * ease((d - 1.5 + drift) / deep))
            put(f, x, y, C(c))
    return f


def pines(f, art):
    """The soft green edge of the yard, with a few firs, low against the mist."""
    for x in range(N):
        y0 = 47 - round(1.2 * math.sin(x * .13 + 1))
        for y in range(y0, FLOOR):
            put(f, x, y, C('#4C7450' if y > y0 else '#7C9C60'))


def porch(art):
    """What never moves: the ceiling, the beam, the tin roof's edge, the posts and the floor."""
    f = {}
    e = EAVE[art]
    for y in range(e):
        for x in range(N):
            put(f, x, y, C(sk.stops_colour(CEILING, y if not art else 18)))
    for i in range(-9, 9):                                              # boards that run out towards the hills
        for x, y in line(round(31.5 + (i + .5) * (11 if not art else 7)), 0, round(31.5 + (i + .5) * 6), e - 1):
            if 0 <= x < N:
                put(f, x, y, C(mix(f[(x, y)][1], '#142830', .28)))
    for x in range(N):
        put(f, x, e, C('#7A5A44'))
        put(f, x, e + 1, C('#543A34'))
        wave = x % 4
        put(f, x, e + 2, C(('#D4DACE', '#C0C8C0', '#94A09E', '#AAB4AE')[wave]))
        if wave in (0, 1):
            put(f, x, e + 3, C(('#B8C0B8', '#A0ACA8')[wave]))
    for y in range(FLOOR, N):
        for x in range(N):
            t = (y - FLOOR) / (N - 1 - FLOOR)
            m = (x - 31.5) / (9 + 1.1 * (y - FLOOR)) * 2.2
            n = math.floor(m)
            seam = (m - n) * (9 + 1.1 * (y - FLOOR)) / 2.2 < 1
            c = mix(('#C0A080', '#B49474', '#C8A888')[n % 3], ('#8E6C58', '#846250', '#967460')[n % 3], t)
            put(f, x, y, C(mix(c, '#4A3038', .5) if seam else c))
    for x in range(N):
        put(f, x, FLOOR, C('#E8CC9C'))
    for x0 in (0, 61):
        for y in range(e + 2, FLOOR + 3):
            for i, c in enumerate(('#B08C68', '#8A684E', '#5E4438')):
                put(f, x0 + i, y, C(c))
        for i in range(-1, 4):
            put(f, x0 + i, FLOOR + 3, C('#5E4438'))
    return f


def shadow(f, cx, y, half):
    for j, less in ((0, 0), (1, 2)):
        for x in range(cx - half + less, cx + half - less + 1):
            p = f.get((x, y + j))
            if p and y + j < N:
                f[(x, y + j)] = C(mix(p[1], '#3A2430', .5))


def frames(art):
    still = porch(art)
    out = []
    for k in range(FRAMES):
        f = morning(k, art)
        pines(f, art)
        lay(f, still)
        shadow(f, SITTER[art][0] + 6, SITTER[art][1] - 1, 15)
        shadow(f, BASSIST[art][0] + 8, BASSIST[art][1] - 1, 10)
        shadow(f, HOUND[art][0] + 9, HOUND[art][1] + 6, 11)
        if art:
            shadow(f, MANDOLIN[0] + 5, MANDOLIN[1] - 1, 8)
            lay(f, bassist(k, art), picker(k))
        else:
            lay(f, bassist(k, art))
        lay(f, sitter(k, art), hound(k, art))
        out.append(sk.render(f, [], k))
    return out


KEEP = {INK}


def paint(v):
    sk.press(v, FITTED[v.art])


if __name__ == '__main__':
    FITTED = sk.settle({art: frames(art) for art in (False, True)}, KEEP)
    _, problems, code = sk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=KEEP, skies={'the shaded ceiling': CEILING})
    for version in ('face', 'art'):
        sk.key_frames(SLUG, (0, 8, STEP + 3, LOOK + 5, NOD, NOD + 5, BACK, 44), version)
        sk.every_frame(SLUG, version)
    sk.panel_view(SLUG, (0, STEP + 6, NOD + 1))
    sk.finish(problems, code)
