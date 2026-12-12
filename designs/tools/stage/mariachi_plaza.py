"""mariachi-plaza: Mariachi Plaza, the eighth of Music II: Stage and Street. A town plaza in Mexico in the warm
early evening: an arcade in ochre, rose and turquoise plaster with lamplight in its arches, a tiled fountain,
and strings of papel picado (cut-paper banners with scalloped feet) overhead. A mariachi band in the traje de
charro, midnight blue with silver buttons, white shirts and large rose bow ties: a woman in a long skirt and an
embroidered sombrero plays the trumpet, and an older man in a sombrero plays the guitarron, the very large,
deep-bodied bass guitar, high across his chest. In the art version a young man plays the violin between them.

The story, once a loop: they play and sway in held poses, and the paper stirs in a light breeze. The trumpeter
lifts her bell high for one long note and the others lean in; a soft glint slides along the brass, the
fountain's jet rises and the arches warm. Then the bell comes down and the sway returns.

The face keeps the evening sky behind the clock, with a string of banners across just under the date."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_kit as sk  # noqa: E402
from stage_kit import C, M, N, INK, lay, line, mix, moved, outlined, put, rect, sprite  # noqa: E402

SLUG = 'mariachi-plaza'
FRAMES = 48
SPEED = 200
META = {"title": "Mariachi Plaza", "category": "creative",
        "description": "Early evening in a plaza under papel picado: a mariachi trumpeter lifts her bell for one long "
                       "note beside the fountain. #music #mariachi #pixelart"}

SKY = [(0, '#33245E'), (12, '#553066'), (25, '#83405F'), (34, '#C0604E'), (42, '#E89458')]
ART_SKY = [(0, '#3A2866'), (10, '#6E3A6A'), (20, '#B65A58'), (28, '#E89458')]

sk.register_ramps({name: sk.make_ramp(keys) for name, keys in {
    'mp_navy':  ['#0A0E2A', '#1A2454', '#2C3F86', '#5672BC', '#AAC4F0'],
    'mp_ochre': ['#341A22', '#784028', '#B87434', '#E4A850', '#FFE09C'],
    'mp_rose':  ['#34162A', '#74303E', '#AE5256', '#DC8878', '#FFC8AC'],
    'mp_turq':  ['#14202E', '#1E4854', '#2F7E80', '#66B4A6', '#BCE8CC'],
    'mp_stone': ['#2C1A2C', '#5C3A40', '#946450', '#C89A6C', '#F4D8A0'],
}.items()})

FEET = 62                                           # the row the soles stand on
PLACE = {False: {'trumpet': 13, 'guitarron': 48}, True: {'trumpet': 10, 'violin': 34, 'guitarron': 52}}
BACK = 3                                            # rows the violinist stands behind the others
FOUNTAIN = {False: 33, True: 23}

# ---- when things happen (frames)

BREATHE, LIFT, HIGH, LOWER, DOWN = 16, 19, 21, 35, 37
SWAY = [(0, 0), (4, 1), (8, 0), (12, -1), (BREATHE, 0), (LIFT, 'in'), (DOWN, 0), (40, 1), (44, 0), (FRAMES, None)]
HORN = [(0, 'level'), (BREATHE, 'low'), (LIFT, 'rising'), (HIGH, 'high'), (LOWER, 'rising'), (DOWN, 'level'),
        (FRAMES, None)]
ANGLE = {'low': -9, 'level': 0, 'rising': 24, 'high': {False: 36, True: 44}}
STROKE = [(0, 'a'), (4, 'b'), (8, 'a'), (12, 'b'), (BREATHE, 'a'), (LIFT, 'b'), (26, 'a'), (31, 'b'), (DOWN, 'a'),
          (40, 'b'), (44, 'a'), (FRAMES, None)]
JET = [(0, 0), (21, 1), (23, 2), (25, 3), (35, 2), (37, 1), (39, 0), (FRAMES, None)]
GLINT = (22, 34)


def warm(k):
    """How far the arches have warmed, 0..1, in slow even steps."""
    return round(8 * sk.swell(k, 18, 26, 32, 42)) / 8


# ---- the players, as character grids

SUIT = {'n': M('mp_navy', 4.4), 'N': M('mp_navy', 2.8), 'u': M('mp_navy', 6.0), 's': M('st_chrome', 8.0),
        'S': M('st_chrome', 6.0), 'w': M('st_cloth_white', 8.6), 'W': M('st_cloth_white', 6.8),
        'r': C('#EE4C7C'), 'R': C('#B02C5C'), 'k': M('st_black', 3.0), 'K': M('st_black', 1.4), 'j': M('st_black', 6.0),
        'e': C('#24121C')}


def look(skin, hair, skin_hi, hair_hi, mouth):
    return dict(SUIT, f=M(skin, skin_hi), F=M(skin, skin_hi - 1.7), h=M(hair, hair_hi), H=M(hair, hair_hi - 1.6),
                L=M(hair, hair_hi + 2.2), m=C(mouth))


LOOK = {'trumpet': look('st_skin_c', 'st_hair_black', 7.2, 4.6, '#9C3A3C'),
        'violin': look('st_skin_b', 'st_hair_brown', 7.0, 4.4, '#A8483E'),
        'guitarron': look('st_skin_d', 'st_hair_grey', 7.8, 6.4, '#8E3C34')}

HAT = ['.......uunn........',           # the middle is column 9
       '......uunnnN.......',
       '......unnnnN.......',
       '.....ssSsSsSS......',
       '.ss..unnnnnnN..SS..',
       'sunnnnnnnnnnnnnnNS.',
       'ssunsnnsnnsnnsnNSS.',
       '..ssssSssSssSsSS...']
FACE = {'trumpet': ['.hhfffffF..',
                    '.hhffffff..',
                    '.hHffefeF..',
                    'LhHffefeF..',
                    'LhHfffffff.',
                    'hhHffffff..',
                    '.hhHffffF..',
                    '....FFF....'],
        'guitarron': ['..hffffffH.',
                      '..hffffffH.',
                      '..hfeffefH.',
                      '..ffeffefF.',
                      '..fffffffF.',
                      '..ffhhhhfF.',
                      '..fffmmffF.',
                      '...ffffFF..'],
        'violin': ['...hhhhhh..',
                   '..hLLLhhhh.',
                   '..LLhhhhhH.',
                   '..hhhhfffH.',
                   '..hffffffH.',
                   '..hfeffefH.',
                   '..ffeffefF.',
                   '..fffffffF.',
                   '..fffmmmfF.',
                   '...fffffF..',
                   '....FFF....']}
PLAIT = ['Lh.', 'hhH', '.Lh', '.hH', 'Lh.', 'hH.', '.h.']
JACKET = ['..nrrwwrrnN..',            # the middle is column 6
          '.unrrrRrrnNN.',
          '.unrrwwrrnNN.',
          '.unsnwwWnsnN.',
          '.unnnwwWnnNN.',
          '..nsnwwWnsN..',
          '..nnnwwWnnN..',
          '..ssssjsssS..']
TROUSERS = ['..unnnnnnnN..',
            '..snnnNnnnS..',
            '..unnN.unnN..',
            '..snnN.unnS..',
            '..unnN.unnN..',
            '..snnN.unnS..',
            '..unnN.unnN..',
            '..snnN.unnS..',
            '..jkkK.jkkK..',
            '.jkkkK.jkkkK.']
SKIRT = ['..unnnnnnnN..',
         '..unsnnnnNN..',
         '..unnnnnnNN..',
         '.unnsnnnnnNN.',
         '.unnnnnnnnNN.',
         '.unnsnnnnnNN.',
         'unnnnnnnnnnNN',
         'sSssSssSssSsS',
         '...jkK.jkK...',
         '...jkkKjkkK..']


def limb(points, cell, width=2):
    out = {}
    for (xa, ya), (xb, yb) in zip(points, points[1:]):
        for x, y in line(round(xa), round(ya), round(xb), round(yb)):
            for i in range(width):
                for j in range(2):
                    out[(x + i, y + j)] = cell
    return out


def sleeve(points, look, width=3):
    """A jacket sleeve, lit along its top."""
    px = limb(points, look['n'], width)
    for x, y in list(px):
        if (x, y - 1) not in px:
            px[(x, y)] = look['u']
    return px


def hand(x, y, look):
    f, dark = look['f'], look['F']
    return {(x, y): f, (x + 1, y): f, (x + 2, y): f, (x, y + 1): f, (x + 1, y + 1): f, (x + 2, y + 1): dark,
            (x, y + 2): dark, (x + 1, y + 2): dark}


def cuffed(x, y, look):
    """A hand with a dark edge, so it stands out from wood and brass."""
    return outlined(hand(x, y, look), C('#4A2018'))


def lean(k, who):
    """(columns the body sways, columns the head does) at frame k."""
    s = sk.pose_at(SWAY, k)[0]
    if s == 'in':
        return {'trumpet': (0, -1), 'violin': (-1, -2), 'guitarron': (-1, -2)}[who]
    return (s, s)


def turned(cx, cy, angle, shape, reach):
    """The pixels of shape(u, v) -> cell or None, u along a line from (cx, cy) up at `angle` degrees, v down
    across it."""
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    out = {}
    for x in range(math.floor(cx - reach), math.ceil(cx + reach) + 1):
        for y in range(math.floor(cy - reach), math.ceil(cy + reach) + 1):
            dx, dy = x + .5 - cx, y + .5 - cy
            p = shape(dx * c - dy * s, dx * s + dy * c)
            if p:
                out[(x, y)] = p
    return out


# ---- the trumpet

def trumpet(mx, my, k, art):
    """From the mouthpiece at (mx, my): the long tube, the loop below it, three silver valves and the flared bell."""
    pose = sk.pose_at(HORN, k)[0]
    angle = ANGLE[pose][art] if pose == 'high' else ANGLE[pose]
    a, b = GLINT
    at = -3 + 21 * (k - a) / (b - a) if a <= k <= b else None

    def shape(u, v):
        flare = .9 + 3.6 * max(0, (u - 8.5) / 5.5) ** 1.8
        s, mouth = None, math.hypot((u - 13.9) / 1.5, v / 4.5)
        if mouth <= 1:
            s = 8.8 if v < 1.5 else 7.6
            if math.hypot((u - 14.1) / .9, v / 3.2) <= 1:
                s = 2.4
        elif 8.5 < u <= 14 and abs(v) <= flare:
            s = 8.4 if u > 12.9 else 7.4 - 2.6 * max(0, v / flare) + (.8 if v < 0 else 0)
        elif 0 <= u <= 8.5 and abs(v) <= .8:
            s = 7.8
        elif 2.6 < u < 10 and 2.2 < v <= 3.6:
            s = 5.4
        elif (2.6 < u < 3.9 or 8.9 < u < 10) and 0 < v < 3.6:
            s = 6.0
        if any(abs(u - c) < .5 for c in (4.5, 6.5, 8.5)) and -2.4 < v < 3.6:
            return M('st_chrome', 9.0 if v < -1 else 6.6)
        if s is None:
            return None
        if at is not None:
            s += 3.0 * math.exp(-((u - at) / 1.8) ** 2)
        return M('st_brass', round(2 * min(9.8, s)) / 2)
    out = turned(mx, my, angle, shape, 16)
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return out, (mx + 6 * c + 3 * s, my - 6 * s + 3 * c), (mx + 3.5 * c + 3 * s, my - 3.5 * s + 3 * c)


def trumpeter(k, art):
    me, (body, head) = LOOK['trumpet'], lean(k, 'trumpet')
    fig = sprite(SKIRT, me, -6, -9)
    top = sprite(JACKET, me, -6 + body, -17)
    face = sprite(FACE['trumpet'], me, -5 + head, -25)
    face.update(sprite(PLAIT, me, -6 + head, -19))
    fig.update(top)
    fig.update(face)
    fig.update(sprite(HAT, me, -9 + head, -33))
    out = outlined(fig)
    horn, (hx, hy), (gx, gy) = trumpet(4.0 + head, -19.5, k, art)
    hx, hy, gx, gy = (math.floor(v) for v in (hx, hy, gx, gy))
    far = sleeve([(3 + body, -17), (hx, hy + 2)], me, 2)
    out.update(outlined(far))
    out.update(outlined(horn))
    near = sleeve([(-5 + body, -16), (-3 + body, -12), (gx - 2, gy + 2)], me)
    out.update(outlined(near))
    out.update(hand(gx - 1, gy - 1, me))
    out.update(hand(hx, hy - 1, me))
    return out


# ---- the violin

def violinist(k):
    me, (body, head) = LOOK['violin'], lean(k, 'violin')
    down = sk.pose_at(STROKE, k)[0] == 'a'
    fig = sprite(TROUSERS, me, -6, -9)
    fig.update(sprite(JACKET, me, -6 + body, -17))
    fig.update(sprite(FACE['violin'], me, -5 + head, -28))
    out = outlined(fig)

    def shape(u, v):
        if 8 <= u <= 13 and abs(v) < .9:
            return M('st_black', 5.0)
        if 13 < u <= 14.6 and abs(v) < 1.3:
            return M('st_wood', 5.0)
        r = min(math.hypot(u - 2, v) - 3.0, math.hypot(u - 6.2, v) - 2.5)
        if r > 0:
            return None
        return M('st_black', 3.6) if u > 5 and abs(v) < .9 else C('#EE8840' if v < -.5 else '#C85C30')
    out.update(outlined(sleeve([(4 + body, -15), (7 + body, -10), (9 + body, -12)], me, 2)))
    out.update(outlined(turned(1.5 + body, -16.2, -20, shape, 16)))
    out.update(hand(10 + body, -12, me))
    d = 3 if down else 0
    hx, hy = -8 + d + body, -10 - d // 2
    bow = {q: M('st_cloth_white', 8.8) for q in line(hx + 1, hy, hx + 15, hy - 9)}
    out.update(bow)
    out.update(outlined(sleeve([(-5 + body, -16), (-8 + body + d // 2, -12), (hx - 1, hy)], me, 2)))
    out.update(hand(hx, hy - 1, me))
    return out


# ---- the guitarron

HOLE = ['.iiii.', 'iiooii', 'iooooi', 'iooooi', 'iiooii', '.iiii.']
HOLE_INK = {'i': M('st_cloth_white', 7.6), 'o': C('#2A1420')}


def guitarron(gx, gy):
    """The very large bass guitar: a broad body with deep sides, a round sound hole, a short neck."""
    def body(u, v):
        return min(math.hypot(u, v) - 6.8, math.hypot(u - 7.2, v) - 4.8, max(abs(u - 4) - 3, abs(v) - 4.4))

    def top(u, v):
        if 11.5 < u <= 18 and abs(v) <= 1.1:
            return M('st_wood', 3.0)
        if 18 < u <= 21.5 and abs(v) <= 1.7:
            return M('st_wood', 4.4)
        d = body(u, v)
        if d > 0:
            return None
        if -4.6 < u < -3.4 and abs(v) < 2.8:
            return M('st_wood', 1.6)
        if u > -3.4 and abs(v) < .5:
            return M('st_cloth_white', 8.0)
        return M('st_wood', 9.4 if d > -1 and v < 0 else 8.2 if v < 2 else 7.2)

    def side(u, v):
        return M('st_wood', 3.2) if body(u, v) <= 0 else None
    out = turned(gx - 1.2, gy + 2, 30, side, 24)
    out.update(turned(gx, gy, 30, top, 24))
    out.update(sprite(HOLE, HOLE_INK, math.floor(gx) + 2, math.floor(gy) - 5))
    return out


def bassist(k):
    me, (body, head) = LOOK['guitarron'], lean(k, 'guitarron')
    fig = sprite(TROUSERS, me, -6, -9)
    fig.update(sprite(JACKET, me, -6 + body, -17))
    fig.update(sprite(FACE['guitarron'], me, -5 + head, -25))
    fig.update(sprite(HAT, me, -9 + head, -33))
    out = outlined(fig)
    out.update(outlined(sleeve([(4 + body, -16), (8 + body, -12)], me)))
    out.update(outlined(guitarron(-4.5 + body, -9)))
    out.update(cuffed(8 + body, -17, me))
    d = 2 if sk.pose_at(STROKE, k)[0] == 'b' else 0
    out.update(outlined(sleeve([(-6 + body, -15), (-7 + body, -15)], me)))
    out.update(cuffed(-8 + body, -14 + d, me))
    return out


# ---- papel picado

PAPER = {'p': ('#F45C9C', '#C83C80'), 't': ('#3CC8C0', '#2498A0'), 'o': ('#FA8A3C', '#D0642C'),
         'y': ('#FFD44C', '#DCA434'), 'v': ('#A46CDC', '#7C48B4')}
CUTS = [['ccccccc', 'ccccccc', 'cccoccc', 'ccococc', 'cocccoc', 'ccococc', 'cccoccc', 'ccccccc', '.c.c.c.'],    # a diamond
        ['ccccccc', 'ccccccc', 'cocococ', 'coooooc', 'ccooocc', 'cccoccc', 'cccoccc', 'ccccccc', '.c.c.c.']]    # a flower
SMALL = ['ccccc', 'ccccc', 'ccccc', 'ccccc', 'ccccc', '.c.c.']      # too far off to see the holes
BREEZE = [0, 0, 1, 1, 0, 0, -1, 0]                  # columns the foot of a banner stands aside, 6 frames each


def banner(x, y, colour, cut, k, phase, far=None):
    """One sheet of cut paper hung from (x, y): its head stays on the string, the rest stirs. far: how much
    of the dusk lies over a small one further off."""
    light, dark = PAPER[colour]
    stir = BREEZE[(k // 6 + phase) % 8]
    out = {}
    for j, row in enumerate(SMALL if far else CUTS[cut]):
        for i, ch in enumerate(row):
            if ch == 'c':
                c = dark if j == 0 else light
                out[(x + i + (stir if j > 1 else 0), y + j)] = C(mix(c, '#7A3C5C', far) if far else c)
    return out


def garland(k, x0, x1, y0, y1, sag, first, colours, phase=0, far=None):
    """A string from (x0, y0) to (x1, y1) with banners at even spaces from column `first`."""
    def at(x):
        u = (x - x0) / (x1 - x0)
        return round(y0 + (y1 - y0) * u + sag * 4 * u * (1 - u))
    out = {}
    for x in range(max(0, x0), min(N - 1, x1) + 1):
        out[(x, at(x))] = C('#A87880' if far else '#F0D8B0')
    for n, colour in enumerate(colours):
        x = first + (8 if far else 9) * n
        out.update(banner(x, at(x + 3), colour, n % 2, k, n + phase, far))
    return out


# ---- the plaza

def arcade(f, art, k):
    """Three house fronts over one row of round arches with lamplight inside."""
    top, foot = (18, 50) if art else (33, 50)
    crown = top + (9 if art else 6)
    glow = warm(k)
    fronts = [('mp_ochre', 0, 19, 0), ('mp_turq', 20, 42, 2 if art else 1), ('mp_rose', 43, 63, -1 if art else 0)]
    for ramp, xa, xb, drop in fronts:
        rect(f, xa, top + drop, xb, foot, M(ramp, 5.2))
        rect(f, xa, top + drop, xb, top + drop, M(ramp, 7.2))
        rect(f, xa, top + drop + 1, xb, top + drop + 1, M(ramp, 2.8))
    for cx in (9, 31, 53):
        half = 6
        for x in range(cx - half - 1, cx + half + 2):
            for y in range(crown - 1, foot + 1):
                up = crown + half
                d = math.hypot(x - cx, min(0, y - up))
                if d <= half + .3:
                    t = min(1, math.hypot((x - cx) / 7, (y - up - 2) / 12))
                    put(f, x, y, C(mix(mix('#F8B450', '#FFD880', glow), mix('#A85434', '#D87840', glow), round(6 * t) / 6)))
                elif d <= half + 1.4:
                    put(f, x, y, M('mp_stone', 7.4))


def ground(f):
    for y in range(51, N):
        for x in range(N):
            put(f, x, y, M('mp_stone', 5.2 + .06 * (y - 51)))
    for y in (51, 54, 58, 63):
        rect(f, 0, y, N - 1, y, M('mp_stone', 4.5))
    for y0, y1, off in ((52, 53, 4), (55, 57, 9), (59, 62, 2)):
        for x in range(off, N, 11):
            rect(f, x, y0, x, y1, M('mp_stone', 4.5))


def fountain(k, cx, art):
    """A round basin of glazed tiles, a small bowl on a stem, and a jet that rises with the long note."""
    out = {}
    for y in range(50, 58):
        w = (7, 8, 8, 8, 8, 8, 7, 6)[y - 50]
        for x in range(cx - w, cx + w + 1):
            if y == 50:
                p = M('mp_stone', 9.0)
            elif y in (51, 57):
                p = M('mp_stone', 7.6 if y == 51 else 4.0)
            else:
                d = abs((x - cx + 9) % 6 - 3) + abs(y - 54)         # white diamonds on blue glaze, a gold centre in each
                p = C(mix('#F0A840' if d == 0 else '#FFE9B8' if d == 2 else '#2C74B4', '#2A1C40', .05 * max(0, x - cx)))
            out[(x, y)] = p
    for x in range(cx - 6, cx + 7):
        out[(x, 50)] = C('#8CD4DC')
    for x, y in ((cx, 48), (cx, 49), (cx - 1, 49), (cx + 1, 49)):
        out[(x, y)] = M('mp_stone', 7.0)
    for x in range(cx - 3, cx + 4):
        out[(x, 47)] = M('mp_stone', 9.0)
        if abs(x - cx) < 3:
            out[(x, 48)] = M('mp_stone', 6.0)
    out = outlined(out)
    up = sk.pose_at(JET, k)[0]
    tall = 4 + 2 * up if up or not art else 2      # at rest, in the art version, it stays under the bell
    water, pale = C('#B4E8EC'), C('#F4FFFC')
    for j in range(tall):
        out[(cx, 46 - j)] = pale
    for side in (-1, 1):                            # it opens at the top and falls back in two arcs
        out[(cx + side, 46 - tall + 1)] = pale
        for j in range(tall - 1):
            out[(cx + side * (2 if j < tall // 2 or not up else 3), 46 - tall + 2 + j)] = water
    return out


def shadow(f, cx, y, half):
    for x in range(cx - half, cx + half + 1):
        for j, less in ((0, 1), (1, 0), (2, 3)):
            if abs(x - cx) <= half - less:
                put(f, x, y + j, M('mp_stone', 2.8))


def frame(k, art):
    f = {}
    sk.sky(f, ART_SKY if art else SKY)
    arcade(f, art, k)
    ground(f)
    if art:
        lay(f, garland(k, -8, 71, 11, 13, 3, 2, 'yvotpyvo', 3, .4))
        lay(f, garland(k, -6, 69, -2, -1, 4, 1, 'ptyovpt'))
    else:
        lay(f, garland(k, -20, 83, 24, 24, 3, 1, 'ptyovpt'))
    lay(f, fountain(k, FOUNTAIN[art], art))
    for who, cx in PLACE[art].items():
        shadow(f, cx, FEET - (BACK if who == 'violin' else 0), 8)
    if art:
        lay(f, moved(violinist(k), PLACE[art]['violin'], FEET - BACK))
    lay(f, moved(bassist(k), PLACE[art]['guitarron'], FEET), moved(trumpeter(k, art), PLACE[art]['trumpet'], FEET))
    return sk.render(f, [], k)


KEEP = {INK}


def paint(v):
    sk.press(v, FITTED[v.art])


if __name__ == '__main__':
    FITTED = sk.settle({art: [frame(k, art) for k in range(FRAMES)] for art in (False, True)}, KEEP)
    _, problems, code = sk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=KEEP, skies={'the evening sky': SKY})
    for version in ('face', 'art'):
        sk.key_frames(SLUG, (0, 5, 13, BREATHE + 1, LIFT, HIGH + 4, 31, DOWN), version)
        sk.every_frame(SLUG, version)
    sk.panel_view(SLUG, (0, HIGH + 5))
    sk.finish(problems, code)
