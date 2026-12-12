"""subway-busker: Subway Busker, the tenth and last of Music II: Stage and Street. An old underground station: bottle-green
tiles in the shade above, a band of mosaic, cream tiles below it in the light of round lamps, a tunnel mouth, the
dark of the track and the platform's pale edge. A woman in her thirties in a long rust-coloured coat and a teal scarf,
her dark hair tied up, plays the violin with her eyes closed; her violin case lies open at her feet, lined in
blue plush, with a few gold coins in it. The art version opens the station up to its vault and hanging lamps and adds
two listeners, a grandfather and the small girl in a yellow coat who holds his hand.

The story, once a loop: she plays long slow strokes and sways with them. A glow grows in the tunnel, and a train in
silver and deep red goes by behind her, a long soft band of warm windows; the hem of her coat and her scarf lift in
its wind. When it has gone a coin drops into the case with one small glint, and she lowers her bow and bows her head
in thanks. Then she plays on.

The train is slow and even on purpose: its windows are broad, soft at the edges and only a little brighter than the
panels between them, and a pixel sees one of them every WINDOW / SPEED_PX = 4 frames (0.8 s), well under two a second.
The face keeps the shaded green tiles behind the clock."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_kit as sk  # noqa: E402
from stage_kit import C, M, N, INK, ease, glow, lay, line, mix, moved, outlined, put, rect, sprite  # noqa: E402

SLUG = 'subway-busker'
FRAMES = 48
SPEED = 200
META = {"title": "Subway Busker", "category": "creative",
        "description": "A violinist plays with her eyes closed on an old tiled platform while a train glides by and a "
                       "coin drops into her open case. #music #violin #pixelart"}

sk.register_ramps({name: sk.make_ramp(keys) for name, keys in {
    'sb_cream': ['#2A2630', '#665A54', '#A89678', '#DCC89C', '#FFF2CC'],
    'sb_green': ['#071A1C', '#10342F', '#1F5A48', '#4A8C6A', '#A4CC9C'],
    'sb_floor': ['#1C1A28', '#443C48', '#75676A', '#A8968A', '#DCCCB0'],
    'sb_rust':  ['#2A0C12', '#6A2218', '#B04820', '#E07C3C', '#FFC084'],
    'sb_amber': ['#3A1A10', '#8A4A18', '#DC8C28', '#FFC858', '#FFF0B0'],
    'sb_varnish': ['#3A140E', '#84381A', '#CC6C24', '#F2A444', '#FFDC98'],
    'sb_plush': ['#0C1240', '#1C2C84', '#3454CC', '#6C90F0', '#C0D8FF'],
}.items()})

UPPER = [(0, '#0D2A29'), (14, '#113230'), (25, '#163C37')]      # the shaded tiles behind the clock
EDGE = C('#2A1218')

FEET = 62                                                       # the row the soles stand on
BUSKER = {False: 19, True: 15}
CASE = {False: (38, 60), True: (23, 61)}                        # the left end and the bottom row of the open case
CHILD, ELDER = 46, 58

# ---- when things happen (frames)

TRAIN_IN, DROP, LANDED, BOW, UP = 9, 35, 38, 38, 44
STROKE = [(0, 14), (2, 14), (7, 6), (9, 6), (14, 14), (16, 14), (21, 6), (23, 6), (28, 14), (30, 14), (35, 6), (37, 6),
          (BOW, 6), (UP, 14), (FRAMES, 14)]                     # how far the hand is from the strings, along the bow
SWAY = [(0, 0), (5, 1), (11, 0), (19, 1), (26, 0), (33, 1), (BOW, 0), (FRAMES, None)]
HEAD = [(0, 0), (6, 1), (13, 0), (20, 1), (27, 0), (34, 1), (BOW, 0), (FRAMES, None)]
WIND = [(0, 0), (12, 1), (15, 2), (18, 3), (22, 2), (26, 3), (30, 2), (33, 1), (36, 0), (FRAMES, None)]


def now(timeline, k):
    return sk.pose_at(timeline, k)[0]


def between(keys, k):
    for (a, u), (b, v) in zip(keys, keys[1:]):
        if a <= k < b:
            return u + (v - u) * (k - a) / (b - a)
    return keys[-1][1]


# ---- the train: a band of light that goes by from right to left

SPEED_PX, WINDOW = 7, 28                                        # pixels a frame, and from one window to the next
CAR = 2 * WINDOW
LONG = 2 * CAR
ROOF, FOOT = 30, 50


def soft(u, a, b, edge):
    """1 from a to b, falling to 0 over `edge` pixels outside."""
    return ease(min(1, max(0, 1 - (a - u) / edge if u < a else 1 - (u - b) / edge)))


def train(k):
    nose = N + 2 - SPEED_PX * (k - TRAIN_IN)
    out = {}
    for x in range(N):
        u = x - nose                                            # from the nose to the tail
        if not 0 <= u < LONG:
            continue
        end = min(u, LONG - 1 - u)
        pane = soft(u % WINDOW, 8, 20, 2.5)
        joint = soft(u, CAR - 1, CAR + 1, 3)
        for y in range(ROOF + (4 if end == 0 else 2 if end == 1 else 1 if end == 2 else 0), FOOT + 1):
            j = y - ROOF
            if j < 2:
                c = ('#8C94A0', '#B4B8BC')[j]
            elif j < 4:
                c = '#C0C0BC'
            elif j < 12:
                c = mix('#ACB0B6', '#FFE2A0', pane * (.75 if j in (4, 11) else 1))
            elif j < 13:
                c = '#C0C0BC'
            elif j < 17:
                c = '#9C2430' if j > 13 else '#B43440'
            elif j < 18:
                c = '#8C94A0'
            else:
                c = '#241E2C'
            if j < 18:
                c = mix(c, '#4A4450', .55 * joint)
            if u in (2, 3, 4) and 13 <= j <= 15:                # the lamp low on its nose
                c = '#FFF0C0'
            out[(x, y)] = C(c)
    return out


def coming(k):
    """How much of the train's light is in the station: it grows before the train and fades after it."""
    return round(8 * sk.swell(k, 3, 12, 28, 37)) / 8


# ---- the station

MOSAIC = {'g': M('sb_green', 3.6), 'a': M('sb_amber', 6.4), 'r': M('sb_rust', 5.6), 't': M('st_cloth_teal', 5.6),
          'c': M('sb_cream', 7.6)}
BAND = ['cccccccc', 'ggaaaggg', 'gagggagt', 'agrgggaa', 'cccccccc']      # our own pattern: a gold wave with beads in it
WAVE = ['cccccccccccccccc',                                     # and the art version's, larger
        'ggaaaagggggttggg',
        'gaaggaaggggttggg',
        'aaggggaagggggggg',
        'aggrrggaagggggga',
        'gggrrgggaaggggaa',
        'gggggggggaaaaaag',
        'cccccccccccccccc']


def wall(f, art):
    """Green tiles in the shade, the band of mosaic, cream tiles, a green foot."""
    top = 23 if art else 26
    for y in range(0, 47):
        for x in range(N):
            joint = y % 4 == 1 or (x + 4 * ((y - 2) // 4 % 2)) % 8 == 3
            if y < top:
                if art:
                    p = M('sb_cream', 4.4 + .05 * y - (.45 if joint else 0))
                else:
                    c = sk.stops_colour(UPPER, y)
                    p = C(mix(c, '#071A1C', .22) if joint else c)
            elif y < 31:
                p = MOSAIC[WAVE[y - top][x % 16] if art else BAND[y - top][x % 8]]
            elif y < 43:
                p = M('sb_cream', 6.5 - (.5 if joint else 0))
            else:
                p = M('sb_green', (4.6 if y == 43 else 3.4) - (.4 if joint else 0))
            put(f, x, y, p)
    for y in range(47, 52):
        rect(f, 0, y, N - 1, y, C('#15121C'))


def vault(f):
    """The art version's ceiling: a wide low arch, a pale rib and a green one along its edge, dark green above it."""
    for y in range(0, 23):
        for x in range(N):
            d = math.hypot((x - 31.5) / 38, (y - 34) / 31)
            if d > 1.0:
                put(f, x, y, M('sb_green', 2.4) if d > 1.11 else M('sb_cream', 7.0) if d > 1.07
                    else M('sb_green', 4.4))


def tunnel(f, k):
    """The tunnel's mouth at the right, and the glow that grows in it."""
    lit = round(8 * sk.swell(k, 2, 9, 27, 33)) / 8
    for y in range(31, 52):
        for x in range(46, N):
            d = math.hypot(x - 66, min(0, y - 45)) if y < 45 else 66 - x
            if d <= 13:
                t = max(0, 1 - math.hypot(x - 66, (y - 44) * .9) / 16)
                put(f, x, y, C(mix('#120F1A', '#FFC878', lit * round(6 * t) / 6)))
            elif d <= 15 and y < 47:
                put(f, x, y, M('sb_green', 5.4 if d > 14 else 3.6))


def platform(f, k):
    for y in range(52, N):
        for x in range(N):
            if y < 54:
                p = M('sb_cream', 8.0 if y == 52 else 6.0, .5)
            else:
                far = (y - 54) / 10
                joint = y == 58 or (y < 58 and x % 16 == 5) or (y > 58 and x % 20 == 12)
                p = M('sb_floor', 4.6 + far - (.6 if joint else 0), .5)
            put(f, x, y, p)


def lamp(cx, cy, stem):
    """A round lamp of milk glass in a brass collar, on a thin stem."""
    out = {(cx, y): M('st_brass', 4.4, 0) for y in range(stem, cy - 4)}
    for x in range(cx - 1, cx + 2):
        out[(x, cy - 4)] = M('st_brass', 6.0, 0)
    for y, row in enumerate(('..sss..', '.swwws.', 'swwwwws', 'swwwwws', 'swwwwws', '.swwws.', '..sss..')):
        for x, ch in enumerate(row):
            if ch != '.':
                out[(cx - 3 + x, cy - 3 + y)] = C('#FFF8DC' if ch == 'w' else '#FFD888')
    return out


LAMPS = {False: [(4, 15), (59, 15)], True: [(17, 14), (46, 14)]}


def lights(k, art):
    out = []
    for cx, cy in LAMPS[art]:
        out.append((glow(cx, cy, 25 if art else 12, 2.6 if art else 1.6), '#FFD890'))
    c = coming(k)
    out.append((lambda x, y, kk: 2.4 * c * max(0, 1 - abs(y - 52) / 11) if y >= 52 else 0, '#FFC878'))
    return out


# ---- the violinist. Column 0 is her middle, row 0 her soles

ME = {'f': M('st_skin_a', 7.2), 'F': M('st_skin_a', 5.6), 'c': C('#F0A088'), 'e': C('#2A141C'), 'm': C('#B44848'),
      'a': M('st_cloth_red', 5.6),
      'h': M('st_hair_black', 3.4), 'H': M('st_hair_black', 1.6), 'L': M('st_hair_black', 6.2),
      't': M('st_cloth_teal', 5.8), 'T': M('st_cloth_teal', 3.8), 'u': M('st_cloth_teal', 7.4),
      'r': M('sb_rust', 4.8), 'R': M('sb_rust', 3.2), 'o': M('sb_rust', 6.2), 'q': M('sb_rust', 2.2),
      'k': M('st_black', 3.6), 'K': M('st_black', 2.0), 'j': M('st_black', 6.0)}
PLAYING = ['.hhhh.......',                                      # the middle is column 6
           'hLLhhH......',
           'hLhhhH......',
           '.hhhHaLLhh..',
           '..aahLLhhhh.',
           '..hhhhhhhhh.',
           '.hhhhhhffffh',
           '.hhhffffffff',
           '.hhfffffffff',
           '.hhFfeeffeef',
           '.HhFffffffff',
           '..hfcfmmffc',
           '...FffffffF.',
           '....FffffF..']
BOWED = ['............',
         '.hhhh.......',
         'hLLhhHLLhh..',
         'hLhhhHLLhhh.',
         '.hhhHaLhhhh.',
         '..aahhhhhhhh',
         '.hhhhhhhhhhh',
         '.hhhhhhffffh',
         '.hhhffffffff',
         '.hhFffffffff',
         '.HhFfeeffeef',
         '..hFffffffff',
         '..hfcfmmffc',
         '...FffffffF.']
COAT = ['...orrrrrrR...',                                      # the middle is column 7
        '.oorrrrrrrrRR.',
        '.orrrrrrrrrRR.',
        '.orrrrqrrrrRR.',
        '..orrrqrrrRR..',
        '..orrjqrrrRR..',
        '..orrrqrrrR...',
        '..qqqqqqqqq...']


def limb(points, look, width=3):
    """A sleeve, lit along its top."""
    px = {}
    for (xa, ya), (xb, yb) in zip(points, points[1:]):
        for x, y in line(round(xa), round(ya), round(xb), round(yb)):
            for i in range(width):
                for j in range(width):
                    px[(x + i - 1, y + j - 1)] = look['r']
    for x, y in list(px):
        if (x, y - 1) not in px:
            px[(x, y)] = look['o']
        elif (x, y + 1) not in px:
            px[(x, y)] = look['R']
    return px


def skirt(wind, look):
    """The long coat from its belt to below the knee: the hem swings out to the left and lifts in the wind."""
    out, rows = {}, 9
    for j in range(rows):
        t = j / (rows - 1)
        left = -5.4 - 1.4 * t - (0, 1.4, 3.6, 5.0)[wind] * t ** 1.5
        right = 4.6 + 1.6 * t - (0, .3, 1.0, 1.2)[wind] * t
        for x in range(math.floor(left + .5), math.floor(right + .5) + 1):
            u = (x - left) / (right - left)
            lift = round((0, 0, 1.6, 2.6)[wind] * t * max(0, 1 - u * 2))
            ch = 'o' if u < .12 else 'q' if abs(u - .56) < .045 else 'R' if u > .82 or abs(u - .3) < .04 and j > 2 else 'r'
            out[(x, -12 + j - lift)] = look[ch]
    return out


def scarf_tail(wind):
    path = {1: [(-5, -19), (-9, -18), (-11, -14), (-12, -11)],
            2: [(-5, -19), (-9, -20), (-13, -18), (-16, -18)], 3: [(-5, -19), (-9, -20), (-13, -21), (-16, -20)]}[wind]
    out = {}
    for (xa, ya), (xb, yb) in zip(path, path[1:]):
        for x, y in line(xa, ya, xb, yb):
            for i in (0, 1):
                for j in (0, 1, 2) if wind > 1 else (0, 1):
                    out[(x + i, y + j)] = ME['T' if j == 2 or (i == 1 and wind < 2) else 't']
            if wind < 2:
                out[(x + 2, y)] = ME['T']
    x, y = path[-1]
    for j in (0, 2):                                            # the fringe
        out[(x - 1, y + j) if wind > 1 else (x + j, y + 2)] = ME['u']
    return out


def turned(cx, cy, angle, shape, reach):
    """The pixels of shape(u, v) -> cell or None, u along a line from (cx, cy) up at `angle` degrees, v down
    across it. (From mariachi_plaza.py.)"""
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    out = {}
    for x in range(math.floor(cx - reach), math.ceil(cx + reach) + 1):
        for y in range(math.floor(cy - reach), math.ceil(cy + reach) + 1):
            dx, dy = x + .5 - cx, y + .5 - cy
            p = shape(dx * c - dy * s, dx * s + dy * c)
            if p:
                out[(x, y)] = p
    return out


TILT = -14                                                      # the violin's neck points a little down


def violin(x, y):
    """Two round bouts and a waist, a dark chin rest and tailpiece, a pale bridge, the dark fingerboard, a scroll."""
    def shape(u, v):
        if 8.5 <= u <= 15.5 and abs(v) < .9:
            return C('#2A1A20')
        if 15.5 < u <= 18.2 and abs(v + .3) < 1.5:
            return M('sb_varnish', 4.4)
        r = min(math.hypot(u - 3, v) - 4.0, math.hypot(u - 9, v) - 3.2, max(abs(u - 6) - 1.5, abs(v) - 2.2))
        if r > 0:
            return None
        if 1 < u < 5.4 and abs(v) < .75 or 6.4 <= u and abs(v) < .6:
            return C('#3A1A1C')
        if 5.4 <= u < 6.4 and abs(v) < 1.6:
            return C('#FFF4D0')
        return M('sb_varnish', 8.0 if v < -1.6 else 6.4 if v < 1.8 else 4.8)
    return turned(x, y, TILT, shape, 20)


def hand(x, y):
    return {(x, y): ME['f'], (x + 1, y): ME['f'], (x + 2, y): ME['f'], (x, y + 1): ME['f'], (x + 1, y + 1): ME['f'],
            (x + 2, y + 1): ME['F'], (x, y + 2): ME['F'], (x + 1, y + 2): ME['F']}


def bow(x0, y0, x1, y1):
    out = {}
    for x, y in line(x0, y0, x1, y1):
        out[(x, y)] = C('#FFF6DC')
        out[(x, y - 1)] = C('#4A2018')
    return out


def busker(k):
    s, h, w = now(SWAY, k), now(HEAD, k), now(WIND, k)
    thanks, turning = BOW <= k < UP, k in (BOW, UP - 1)         # between her poses the bow swings down, and up
    legs = sprite(['.kkK..kkK.', '.kkK..kkK.', '.kkK..kkK.', 'jkkK.jkkKK', 'KKKK.KKKKK'], ME, -5, -4)
    body = skirt(w, ME)
    body.update(moved(sprite(COAT, ME, -7, -19), s, 0))
    out = outlined(moved(scarf_tail(w), s, 0)) if w else {}
    out.update(outlined({**legs, **body}))
    if not w:                                                   # at rest the scarf's end hangs down her front
        out.update(outlined(sprite(['tT.', 'ttT', 'ttT', 'ttT', '.tT', '.tT', '.tT', '.uu'], ME, -4 + s, -18), EDGE))
    x, y = 2.4 + s, -17.6 + (1 if thanks else 0)
    out.update(outlined(limb([(5 + s, -15), (10 + s, -9), (14 + s, -11)], ME), EDGE))
    out.update(outlined(sprite(BOWED if thanks and not turning else PLAYING, ME, -7 + h, -33)))
    wrap = sprite(['.tuutttT..', 'ttttttTT..', '.tttTT....'], ME, -5 + s, -20)
    out.update(outlined(wrap, EDGE))
    out.update(outlined(violin(x, y), EDGE))
    out.update(hand(14 + s, -14 + (1 if thanks else 0)))
    if thanks:                                                  # the bow lowered at her side
        hx, hy = -8, -9
        out.update(outlined(bow(hx + 1, hy + 1, hx + 15, hy + 5) if turning else bow(hx - 5, hy + 8, hx + 3, hy - 3), EDGE))
        out.update(outlined(limb([(-5, -16), (-8, -12), (-7, -10)], ME), EDGE))
        out.update(outlined(hand(hx, hy), EDGE))
        return out
    t = between(STROKE, k)
    ux, uy = .88, -.47                                          # along the bow, from her hand to its tip
    cx, cy = 10 + s, -16
    hx, hy = round(cx - t * ux), round(cy - t * uy)
    out.update(bow(hx, hy, round(hx + 21 * ux), round(hy + 21 * uy)))
    out.update(outlined(limb([(-5 + s, -16), (-9 + s + round((14 - t) / 4), -11), (hx - 2, hy + 1)], ME), EDGE))
    out.update(outlined(hand(hx - 1, hy - 1), EDGE))
    return out


# ---- the open case

def case(k, art):
    """An open violin case seen from a little above: the tray in the violin's own outline, two round ends and a waist
    and the narrow neck, lined in plush, and behind it the lid, the same outline, leaning back."""
    x0, y0 = CASE[art]
    size = 19 if art else 22

    def half(i):
        """How far the outline reaches from its middle line in column i, from the neck's end to the broad end."""
        q = (size - i - .5) * 22 / size
        return max([math.sqrt(max(0, r * r - (q - c) ** 2)) for c, r in ((4.7, 4.7), (11.8, 3.7))] + [1.9 if 11 < q < 21 else 1.4 if q < 22 and q > 11 else 0])
    shape = {(i, j) for i in range(size) for j in range(-5, 6) if abs(j) <= half(i)}

    def shell(dy, ramp, lining, edge):
        out = {}
        for i, j in shape:
            rim = any(q not in shape for q in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)))
            out[(x0 + i, y0 - 5 + dy + j)] = M(ramp, edge, .2) if rim else M('sb_plush', lining, .2)
        return out
    lid = shell(-5, 'st_black', 3.0, 8.2)
    side = {(x, y + 1): M('st_black', 2.6, .2) for x, y in shell(0, 'st_black', 5, 5)}
    tray = shell(0, 'st_black', 5.2, 7.4)
    for i, j in COINS[art]:
        for d in (0, 1):
            tray[(x0 + i + d, y0 - 5 + j)] = M('sb_amber', 8.4 if d == 0 else 6.6)
    return outlined({**lid, **side, **tray})


COINS = {False: [(8, 1), (12, -1), (14, 2), (18, 1)], True: [(7, 1), (10, -1), (12, 2), (15, 1)]}


def coin(k, art):
    """One coin falls into the case, and a soft glint shows where it landed."""
    x0, y0 = CASE[art]
    x, y = x0 + (13 if art else 16), y0 - 6
    i = k - DROP
    out = {}
    if 0 <= i < 3:
        dx, dy = ((1, -4), (1, -3), (0, -1))[i] if art else ((8, -11), (5, -10), (2, -5))[i]
        out = {(x + dx + a, y + dy + b): M('sb_amber', 8.6 if a == 0 else 7.0) for a in (0, 1) for b in (0, 1)}
    elif k >= LANDED:
        g = (1, 1, .8, .5, .2, 0)[min(5, k - LANDED)]
        out = {(x, y): C(mix('#F0B040', '#FFF8DC', g)), (x + 1, y): C(mix('#D89030', '#FFE8A0', g))}
        if g:
            for q in ((x - 1, y), (x + 2, y), (x, y - 1), (x + 1, y - 1)):
                out[q] = C(mix('#3C5CD0', '#E0D8B8', g))
    if k >= UP + 2:                                             # it has sunk into the plush by the loop's end
        out = {}
    return out


# ---- the listeners, turned towards her. Column 0 is the left of the head, row 0 the soles

GIRL = {'h': M('st_hair_black', 3.6), 'L': M('st_hair_black', 6.4), 'H': M('st_hair_black', 2.0), 'f': M('st_skin_d', 7.0),
        'F': M('st_skin_d', 5.4), 'e': C('#1C0C14'), 'm': C('#8E3434'), 'y': M('st_cloth_gold', 6.2),
        'Y': M('st_cloth_gold', 4.6), 'w': M('st_cloth_gold', 7.6), 'b': M('st_cloth_red', 5.0), 'B': M('st_cloth_red', 3.4),
        'k': M('st_denim', 3.0)}
GIRL_HEAD = ['.hh...hh.',
             'hLhhhhLhh',
             'hhhLLhhhH',
             '.hhhhhhh.',
             '.ffffhhh.',
             '.feffehh.',
             '.fffffFh.',
             '.fmmffF..',
             '..fffF...']
GIRL_COAT = ['..wyyyY..',
             '.wyyyyYY.',
             '.wyyyyyY.',
             '.wyyyyyY.',
             '.wyyyyyYY',
             'wyyyyyyYY',
             'wyyyyyyYY',
             '..kk.kk..',
             '..bb.bb..',
             '.bbB.bbB.',
             'bbbBbbbB.']
MAN = {'w': M('st_hair_grey', 7.0), 'W': M('st_hair_grey', 5.2), 'f': M('st_skin_c', 7.0), 'F': M('st_skin_c', 5.4),
       'e': C('#1C0C14'), 'm': C('#8C3C38'), 'c': M('st_denim', 5.4), 'C': M('st_denim', 4.0), 'l': M('st_denim', 6.8),
       's': M('st_cloth_white', 7.0), 'k': M('st_black', 3.4), 'K': M('st_black', 2.0), 'q': M('st_denim', 2.8)}
MAN_HEAD = ['...wwww..',
            '.wwwwwww.',
            '.fffwwwwW',
            'fffffwwwW',
            'ffffffwFW',
            'fefeffFfF',
            'ffffffFfF',
            'ffffffFF.',
            'wwwwwfWW.',
            'wmmwwwWW.',
            'wwwwwwW..',
            '.wwwwW...']
MAN_COAT = ['..lsscccC..',
            '.lcsscccCC.',
            'lcccqcccCCC',
            'lcccqcccCCC',
            'lcccqcccCCC',
            'lcccqcccCCC',
            '.lccqcccCC.',
            '.lccqcccCC.',
            '.lccqcccCC.',
            '.lccqcccCC.',
            '.lccqcccCC.',
            '.lccqcccCC.',
            '.lccqcccCC.',
            '.lccqcccCC.',
            '.lccqcccCC.',
            '.lccqcccCC.',
            '..kkK.kkK..',
            '..kkK.kkK..',
            '..kkK.kkK..',
            '.kkkK.kkK..',
            'kkkkKkkkK..']


def listeners(k):
    """A grandfather and the girl who holds his hand; she reaches out over the case with her coin."""
    tilt = now([(0, 0), (8, 1), (20, 0), (28, 1), (DROP - 3, 0), (FRAMES, None)], k)
    nod = now([(0, 0), (16, 1), (28, 0), (40, 1), (45, 0), (FRAMES, None)], k)
    man = sprite(MAN_COAT, MAN, ELDER - 5, -20)
    man.update(sprite(MAN_HEAD, MAN, ELDER - 5, -32 + nod))
    out = outlined(man)
    girl = sprite(GIRL_COAT, GIRL, CHILD - 4, -10)
    girl.update(sprite(GIRL_HEAD, GIRL, CHILD - 4 - tilt, -19))
    out.update(outlined(girl))
    for x, y in line(CHILD + 4, -8, CHILD + 6, -10):            # her hand in his
        out[(x, y)] = out[(x, y + 1)] = GIRL['Y']
    out[(CHILD + 4, -10)] = C(INK)
    joined = {(CHILD + 6, -11): MAN['f'], (CHILD + 7, -11): MAN['f'], (CHILD + 6, -10): GIRL['f'], (CHILD + 7, -10): MAN['F']}
    out.update(outlined(joined, EDGE))
    if DROP - 4 <= k < DROP + 4:
        arm = {(x, y + j): GIRL['w' if j == 0 else 'y'] for x, y in line(CHILD - 3, -8, CHILD - 5, -11) for j in (0, 1)}
        arm.update({(CHILD - 6, -12): GIRL['f'], (CHILD - 6, -11): GIRL['f'], (CHILD - 7, -12): GIRL['f']})
        if k < DROP:
            arm[(CHILD - 7, -11)] = M('sb_amber', 8.4)
    else:
        arm = {(CHILD - 3 + i, -8 + j): GIRL['w' if i == 0 else 'y'] for i in (0, 1) for j in range(4)}
        arm.update({(CHILD - 3, -4): GIRL['f'], (CHILD - 2, -4): GIRL['F']})
    out.update(outlined(arm, C('#7A4412')))
    return out


def frame(k, art):
    f = {}
    wall(f, art)
    if art:
        vault(f)
    tunnel(f, k)
    lay(f, train(k))
    platform(f, k)
    for cx, cy in LAMPS[art]:
        lay(f, lamp(cx, cy, 0 if art else cy - 6))
    x = BUSKER[art]
    shadow = [(x - 8, x + 8), (CASE[art][0] + 1, CASE[art][0] + 19)] + ([(CHILD - 4, CHILD + 4), (ELDER - 4, ELDER + 5)] if art else [])
    for xa, xb in shadow:
        rect(f, xa, FEET, xb, FEET + 1, M('sb_floor', 2.4))
    front = {}                                                  # the train's light is behind them, so it is not on them
    lay(front, case(k, art), coin(k, art))
    if art:
        lay(front, moved(listeners(k), 0, FEET))
    lay(front, moved(busker(k), x, FEET))
    return {**sk.render(f, lights(k, art), k), **sk.render(front, [], k)}


KEEP = {INK}


def paint(v):
    sk.press(v, FITTED[v.art])


if __name__ == '__main__':
    FITTED = sk.settle({art: [frame(k, art) for k in range(FRAMES)] for art in (False, True)}, KEEP)
    _, problems, code = sk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=KEEP, skies={'the shaded tiles': UPPER})
    for version in ('face', 'art'):
        sk.key_frames(SLUG, (0, 7, 12, 19, 25, 35, 37, 41), version)
        sk.every_frame(SLUG, version)
    sk.panel_view(SLUG, (0, 20))
    sk.finish(problems, code)
