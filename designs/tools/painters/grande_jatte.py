"""grande-jatte: Sunday on the Island, in Artists II: Colour and Light.

After Georges Seurat, A Sunday on La Grande Jatte (1884-86), drawn by us from the painting's
composition: never copied, traced or sampled.

The picture. A park by a river on a Sunday afternoon, under a dark canopy of leaves. At the right
a tall woman in a violet-blue dress with a bustle stands in profile beneath her open parasol, a
man in a top hat behind her and a small dog at her feet. In the shade along the front a man in a
red sleeveless top and a cap lies on his elbow, and a woman in a straw hat sits sewing. In the
sun between them a woman with an orange parasol walks towards us, hand in hand with a small girl
in white. The river lies at the left with one sail or two, and blue-green shadows lie long over
the lawn. Every area is an ordered pattern of still dots in two or three close colours.

Face and art. The art version has the composition in its true place. On the face the canopy
comes down to row 25 and runs off the panel's edges behind the clock, its dots very close in
tone; the park stands below it, with the couple drawn smaller, one sail and no seated woman.

The loop, 48 frames at 200 ms. A cloud's shade crosses: the lawn dims by a tone or two, then
brightens slowly from left to right, and each parasol glows as the sun reaches it. While that
happens the near sail slides a few pixels along the river and back, the orange parasol tips and
is held, and the dog wags its tail twice. The people stay still, as in the painting. The dots
never move: only the light over them changes.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import painters_kit as pk  # noqa: E402
from painters_kit import N, pt, mix, near_calm, ease, swell  # noqa: E402

SLUG = 'grande-jatte'
FRAMES, SPEED = 48, 200
META = {"title": "Sunday on the Island", "category": "creative",
        "description": "After Georges Seurat, A Sunday on La Grande Jatte (1884-86). A cloud's shade passes over the "
                       "park, and the parasols glow as the sun comes back. #seurat #art #pixelart"}

pk.register_ramps({
    'pt_jatte_lawn': pk.make_ramp(['#1C4440', '#3C7048', '#7C9C44', '#C0C450', '#F0E488']),
    'pt_jatte_shade': pk.make_ramp(['#0E2430', '#1C4044', '#2C5C4C', '#4C7C50', '#80A060']),
    'pt_jatte_leaf': pk.make_ramp(['#0A1C1C', '#14302A', '#204434', '#3C6440', '#7C9450']),
    'pt_jatte_dress': pk.make_ramp(['#14123A', '#2C2A66', '#4A4896', '#7C78BC', '#BCB4DC']),
    'pt_jatte_coat': pk.make_ramp(['#0E0C1C', '#1E1A30', '#342C48', '#5C5070', '#9C8CA0']),
})
LAWN, SHADE, LEAF, DRESS, COAT = ('pt_jatte_' + n for n in ('lawn', 'shade', 'leaf', 'dress', 'coat'))
SKIN, SKIN_LOW, HAIR = '#F0B88C', '#C07C64', '#4C2420'


# The colour that each material's light dots lean to, and its dark ones: Seurat's neighbours.
LEAN = {LAWN: ('#FFC868', '#3C9078'), SHADE: ('#8CA860', '#28508C'), LEAF: ('#587848', '#1C3C5C'),
        DRESS: ('#B484C0', '#24509C'), COAT: ('#70507C', '#1C2C5C'), 'pt_cobalt': ('#F0DCC8', '#4C5CB0'),
        'pt_violet': ('#F0B4B8', '#4C5CB0'), 'pt_orange': ('#FFDC70', '#C02C48')}


def dots(x, y, ramp, step, gap=1.0):
    """One area's dots, fixed in place: in every 2x2 block one lighter and warmer dot and one
    darker and cooler, on the ramp's colour at `step`. Every other pair of rows stands half a
    block along, so that the dots never line up into a check."""
    x += y // 2 % 2
    warm, cool = LEAN.get(ramp, (None, None))
    mid = pt(ramp, step)
    light, dark = pt(ramp, step + 0.7 * gap), pt(ramp, step - 0.7 * gap)
    light = mix(light, warm, 0.16) if warm else light
    dark = mix(dark, cool, 0.16) if cool else dark
    c = pk.dotted(x, y, (mid, light), 0.25)
    return c if c != mid else pk.dotted(x + 1, y + 1, (mid, dark), 0.25)


def stipple(f, share=0.1):
    """The same dots over a hand-drawn figure: a lighter and a darker one in every 2x2 block."""
    out = {}
    for (x, y), c in f.items():
        i = x + y // 2 % 2
        out[(x, y)] = mix(c, pk.dotted(i, y, (pk.dotted(i + 1, y + 1, (c, '#2C2C78'), 0.25), '#FFE8A8'), 0.25), share)
    return out


# ---- the light: a cloud's shade, then the sun from left to right

def dim(x, k):
    """How deep the cloud's shade is on column x in frame k, 0 to 1, in eighths."""
    d = ease((k - 5 - x / 24) / 9) - ease((k - 19 - 14 * x / 63) / 9)
    return round(8 * d) / 8


def glow(x, k):
    """How much a parasol at column x glows as the sun comes back to it, 0 to 1, in eighths."""
    a = 23 + 10 * x / 63
    return round(8 * (ease((k - a) / 5) - ease((k - a - 6) / 8))) / 8


# ---- where things are

class Place:
    def __init__(self, art):
        self.art = art
        if art:
            self.horizon, self.bank = 17, [(0, 43), (10, 35), (20, 27), (29, 20), (36, 17)]
            self.front = 47
            self.sails = [(5, 29, SAIL_BIG), (23, 20, SAIL_FAR)]
            self.lady, self.man, self.size = (43, 61), (57, 60), 1.0
            self.walk, self.lying, self.sitting, self.dog = (27, 42), (0, 50), (15, 41), (24, 55)
            self.trunks = [(30, 2, 23), (51, 2, 23)]
        else:
            self.horizon, self.bank = 28, [(0, 48), (8, 42), (15, 35), (20, 30), (24, 28)]
            self.front = 50
            self.sails = [(2, 37, SAIL_BIG)]
            self.lady, self.man, self.size = (45, 62), (57, 61), 0.72
            self.walk, self.lying, self.sitting, self.dog = (25, 47), (0, 51), None, (27, 56)
            self.trunks = [(27, 1, 31), (51, 2, 31)]


SAIL_BIG = ['...w...', '..ww...', '..wwv..', '.wwwv..', '.wwwvv.', 'wwwwvv.', '...m...', 'bbbbbbb', '.bbbbb.']
SAIL_FAR = ['.w.', '.wv', 'wwv', 'bbb']

# The man on his elbow, the woman sewing, the dog (its tail is drawn apart).
LYING = ['....cccc..............',
         '...cccccc.............',
         '...hsssPP.............',
         '...hssss..............',
         '....sss...............',
         '...rrrrr.......tt.....',
         '..srrrrrr.....tttt....',
         '..ssrrrrRr...tttTt....',
         '..SsrrrrrRr.tttTTtt...',
         '..SsrrrrrrRtttTT.tt...',
         '..SssrrrRRRttTT..ttt..',
         '..SssssssRTTTT...TTbbb']
SITTING = ['...yyyy....',
           '.yyyyyyyy..',
           '...hss.....',
           '...hss.....',
           '...vv......',
           '..vvvv.....',
           '..vVvvsww..',
           '..vvVVswW..',
           '.vvvvvvvvv.',
           'vvVvvvvvvvv',
           'VVVvvVvvVvv',
           'VVVVVVVVVVV']
DOG = ['.dd....', 'ddde...', 'kdddddd', '..ddddd', '..ddddd', '..e..ed', '..e..ed']
TAILS = [[(7, 2), (8, 1), (8, 0), (7, 0)], [(7, 2), (8, 2), (9, 1), (9, 0)]]

# The woman and the girl who walk towards us, with the parasol drawn apart.
WALK = ['......hhh..',
        '......hsh..',
        '.ww...sss..',
        'wwwW.ppppp.',
        '.hs..pppppp',
        '.ss..pPpp.p',
        '.wwsspppp.s',
        'wwwW..ppp..',
        'wwwW.ppppP.',
        'wwwW.ppppP.',
        '.b.b.ppppPP',
        '....pppppPP',
        '....pppppPP']


def spans(points, size, at):
    """A silhouette given as corners round (0, 0) at its foot, at a size, standing at `at`."""
    return pk.polygon([(at[0] + x * size, at[1] + 0.01 + y * size) for x, y in points])


def parasol(cx, top, half, high, ramp, step, lean=0.0, stick=None, tip=1):
    """An open parasol: a dome of ribbed gores, its hem cut in scallops between the rib ends, a
    ferrule on top and a thin stick. lean tips it by that many pixels from hem to ferrule."""
    f = {}
    for q in stick or []:
        f[q] = '#6C4030'
    for j in range(high):
        u = (j + 0.8) / high
        w = half * math.sqrt(max(0.0, 1 - (1 - min(1, u)) ** 2))
        off = lean * (1 - j / max(1, high - 1))
        a, b = math.floor(cx - w + off + 0.5), math.floor(cx + w + off + 0.5)
        for x in range(a, b + 1):
            v = (x - cx - off) / max(1.0, w)               # -1 to 1 across the dome
            gore = (math.asin(max(-1, min(1, v))) / math.pi + 0.5) * 5
            rib = abs(gore - round(gore)) < 0.5 * 5 / math.pi / max(1.0, w) and 0.5 < gore < 4.5
            t = step + 1.2 - 1.3 * (v + 1) - (0.9 if rib else 0) + (0.8 if j == 0 else 0)
            f[(x, top + j)] = dots(x, top + j, ramp, t, 0.8)
    # the scallops: a point of cloth under each rib
    y = top + high
    for i in range(6):
        x = math.floor(cx + half * math.sin((i / 5 - 0.5) * math.pi) + 0.5)
        f[(x, y)] = pt(ramp, step - 2.2)
    for i in range(tip):
        f[(math.floor(cx + lean * 1.2 + 0.5), top - 1 - i)] = '#6C4030'
    return f


def stand_man(pl):
    s, (ox, oy) = pl.size, pl.man
    f = {}
    for x, y in spans([(-2.6, -14), (4.4, -14), (4.4, 0), (-2.6, 0)], s, (ox, oy)):
        f[(x, y)] = dots(x, y, COAT, 4.6 if x <= ox else 3.6)
    foot = max(y for _, y in f)
    toe = min(x for x, y in f if y == foot)
    f.update({(toe - 1, foot): '#6C4030', (toe, foot): '#6C4030', (toe + 1, foot): '#6C4030'})
    coat = spans([(-2, -35), (3, -35), (5.5, -32), (6, -22), (5.6, -10), (-3.4, -10), (-3.2, -20), (-4.4, -27), (-4, -32)], s, (ox, oy))
    inside = set(coat)
    for x, y in coat:
        rim = (x - 1, y) not in inside
        f[(x, y)] = dots(x, y, COAT, 2.3 - 0.1 * (x - ox) + (2.2 if rim else 0) + (0.9 if (x, y + 1) not in inside else 0))
    # his near arm hangs straight, a tone lighter, with the hand at its end
    ax = ox + round(2 * s)
    for y in range(oy - round(31 * s), oy - round(17 * s)):
        f[(ax, y)] = pt(COAT, 5.0)
        f[(ax + 1, y)] = pt(COAT, 3.8)
    f[(ax, oy - round(17 * s))] = SKIN
    f[(ax + 1, oy - round(17 * s))] = SKIN_LOW
    head = ['.kkkkk.', '.kKkkk.', '.kkkkk.', '.kKkkk.', '.ggggg.', 'kkkkkkk', '..sshh.', '.sssSh.', '..ssS..', '..SSS..', '..wwk..'] \
        if pl.art else ['.kkkk.', '.kKkk.', '.gggg.', 'kkkkkk', '.sshh.', 'sssSh.', '.sSS..', '.wwk..']
    top = math.floor(oy - 35 * s) - len(head) + 2
    f.update(pk.sprite(head, {'k': '#181428', 'K': '#3C3450', 'g': '#54486C', 's': SKIN, 'S': SKIN_LOW, 'h': HAIR,
                              'w': '#E8E0D0'}, ox - 3, top))
    return f


def stand_lady(pl, k):
    s, (ox, oy) = pl.size, pl.lady
    f = {}
    skirt = spans([(-2, -24), (1.8, -24.6), (5, -24.8), (8, -23.8), (10, -21.5), (10.4, -18.5), (9.2, -15), (8.4, -11), (8.6, -6),
                   (9.4, 0), (-7, 0), (-5.6, -9), (-4, -17)], s, (ox, oy))
    inside = set(skirt)
    for x, y in skirt:
        u, w = (x - ox) / s, (y - oy) / s
        t = 4.4 - 0.20 * (u + 2)
        # the overskirt is drawn up from the front to the bustle; pleats fall straight below it
        drape = -8.5 - 0.62 * (u + 5) - 0.012 * (u + 5) ** 2
        if w > drape:
            t = 3.2 - 0.12 * (u + 2) + (0.9 if (x - ox) % 3 == 0 else 0)
        elif w > drape - 1.6:
            t += 2.0
        if w > -2.2 / s:
            t += 1.3
        if (x - 1, y) not in inside:
            t += 1.8
        elif (x + 1, y) not in inside:
            t += 1.1
        elif (x, y - 1) not in inside and u > 2:
            t += 1.7
        f[(x, y)] = dots(x, y, DRESS, t, 0.9)
    bodice = spans([(-1.4, -35), (1.8, -35), (3.2, -32), (2.6, -28), (1.8, -23.5), (-2, -23.5), (-3.4, -28), (-3.9, -31), (-3, -34)],
                   s, (ox, oy))
    inside = set(bodice)
    for x, y in bodice:
        t = 4.0 - 0.25 * (x - ox) / s + (1.6 if (x - 1, y) not in inside else 0)
        f[(x, y)] = dots(x, y, DRESS, t, 0.9)
    # a sash tied at the back of the waist, its ends falling over the bustle
    bow = [(2, -24), (3, -25), (3, -24), (4, -25), (4, -24), (4, -23), (5, -22), (5, -21), (5, -20)] if pl.art else [
        (2, -17), (3, -18), (3, -17), (4, -16), (4, -15)]
    for x, y in bow:
        f[(ox + x, oy + y)] = pt('pt_rose', 5.4 if y < bow[0][1] + 1 else 3.8)
    # the arm, bent at the elbow, and the hand on the parasol's stick
    hand = (ox - 5, oy - round(29 * s))
    elbow = (ox - round(0.6 * s), oy - round(27 * s))
    for q in pk.line(ox + (1 if pl.art else 0), oy - round(33 * s), *elbow) + pk.line(*elbow, *hand):
        f[q] = pt(DRESS, 6.6)
    head = ['...f...', '..ffk..', '.kkkkk.', 'kkkkkkk', '..sshh.', '.sssShh', '.ssSShh', '..sSh..'] \
        if pl.art else ['..ff..', '.kkkk.', 'kkkkkk', '.sshh.', 'sssSh.', '.sSh..', '.sS...']
    top = oy - round(35 * s) - len(head) + 1
    cloth = {'f': '#E07850', 'k': '#4C2C5C', 's': SKIN, 'S': SKIN_LOW, 'h': HAIR}
    f.update(pk.sprite(head, cloth, ox - 3, top))
    # the parasol, above and a little before her
    cx, half, high = (ox - 5, 10.4, 6) if pl.art else (ox - 5, 8.4, 4)
    py = top - high - 1
    stick = pk.line(*hand, cx, py + high)
    f.update(parasol(cx, py, half, high, 'pt_violet', 6.0 + 1.2 * glow(cx, k) - 0.8 * dim(cx, k), 0, stick))
    f[hand] = SKIN
    return f


def walkers(pl, k):
    x0, foot = pl.walk
    x0 -= 5
    y0 = foot - len(WALK) + 1
    d = 0.7 * dim(pl.walk[0], k)
    tone = {'h': HAIR, 's': SKIN, 'S': SKIN_LOW, 'b': '#8C6C6C',
            'w': pt('pt_paper', 9.6 - d), 'W': pt('pt_paper', 7.2 - d), 'p': pt('pt_rose', 5.4 - d), 'P': pt('pt_rose', 3.9 - d)}
    f = stipple(pk.sprite(WALK, tone, x0, y0), 0.08)
    # the parasol rests on her shoulder; it tips by a pixel or two and is held
    tip = 2 * swell(k, 29, 31, 38, 41)
    lean = float(round(tip))
    cx = x0 + 8
    step = 5.6 + 1.5 * glow(cx, k) - 0.9 * dim(cx, k)
    shade = parasol(cx, y0 - 5, 6.2, 4, 'pt_orange', step, lean)
    if lean:    # its left side lifts by a pixel and its right side drops by one
        shade = {(x, y + (x > cx + 2) - (x < cx - 2)): c for (x, y), c in shade.items()}
    f.update({(x0 + 10, y0 + j): '#6C4030' for j in range(6)})
    f.update(shade)
    return f


def resting(pl):
    f = {}
    if pl.sitting:
        f.update(pk.sprite(SITTING, {'y': '#D8B458', 'h': HAIR, 's': SKIN, 'v': pt('pt_cobalt', 6.6), 'V': pt('pt_cobalt', 4.8),
                                     'w': '#F0E8D4', 'W': '#C4B8B0'}, *pl.sitting))
    f.update(pk.sprite(LYING, {'c': '#283058', 'h': HAIR, 's': SKIN, 'S': SKIN_LOW, 'r': '#D84830', 'R': '#A82C2C',
                               't': '#C8C0B8', 'T': '#8C8CA0', 'b': '#503024', 'P': '#283058'}, *pl.lying))
    return stipple(f)


def dog(pl, k):
    x0, y0 = pl.dog
    c = {'d': '#C88C50', 'e': '#8C5838', 'k': '#2C1C20'}
    f = pk.sprite(DOG, c, x0, y0)
    out = 30 <= k < 34 or 38 <= k < 42
    for i, j in TAILS[out]:
        f[(x0 + i, y0 + j)] = c['d']
    return stipple(f, 0.08)


# ---- the park

def bank_x(pl, y):
    """The river's edge: the column where the lawn begins on row y."""
    for (xa, ya), (xb, yb) in zip(pl.bank, pl.bank[1:]):
        if yb <= y <= ya:
            return xb + (xa - xb) * (y - yb) / (ya - yb)
    return -1 if y > pl.bank[0][1] else N


def canopy_low(pl, x):
    """The canopy's lowest row at column x: big rounded clumps of leaves."""
    if pl.art:
        return 11.5 + 2.6 * abs(math.sin(x / 6.4 + 0.5)) - 2.5 * ease((22 - x) / 22)
    return 24.6 + 1.6 * abs(math.sin(x / 6.4 + 0.5))


# The leaves hang in rounded clumps, each lit a little from the upper left; lower ones lie in front.
CLUMPS = [(x * 12 + (6 if row % 2 else 0) + round(4 * pk.noise(x, row, 2)) - 2, row * 5 - 1 + round(2 * pk.noise(x, row, 5)))
          for row in range(7) for x in range(-1, 7)]


def leaf_light(x, y):
    """The light on the clump of leaves at (x, y): about -1 in its shade to 1 on its crown."""
    for cx, cy in reversed(CLUMPS):
        if ((x - cx) / 6.6) ** 2 + ((y - cy) / 4.2) ** 2 <= 1:
            return 1 - 1.9 * min(1.0, math.hypot((x - cx + 1) / 7.0, (y - cy + 2) / 5.6))
    return -1.0


# Long shadows on the grass: (middle row as a share of the sunlit lawn, left, right, half height)
SHADOWS = {True: [(0.20, 26, 63, 1.2), (0.50, 14, 40, 1.4), (0.64, 46, 70, 1.6), (0.83, 4, 26, 1.4)],
           False: [(0.16, 20, 63, 1.0), (0.45, 12, 38, 1.1), (0.60, 48, 70, 1.4), (0.80, 5, 24, 1.1)]}


def park(pl, k):
    f, h = {}, pl.horizon
    for y in range(N):
        for x in range(N):
            low = canopy_low(pl, x)
            edge = pl.front + 1.3 * math.sin(x / 7.0 + 1) - x / 40
            if y <= low:
                if pl.art:
                    f[(x, y)] = dots(x, y, LEAF, 2.9 + 1.9 * leaf_light(x, y), 0.9)
                else:
                    f[(x, y)] = dots(x, y, LEAF, 2.2 + 0.6 * leaf_light(x, y), 0.8)
            elif y < h:
                # the far bank: pale sky, then trees in haze
                far = y >= h - 3 - 1.2 * math.sin(x / 4.1)
                f[(x, y)] = dots(x, y, 'pt_teal', 6.0, 0.9) if far else dots(x, y, 'pt_paper', 8.6, 1.0)
            elif x < bank_x(pl, y) - 1:
                f[(x, y)] = dots(x, y, 'pt_cobalt', 6.6 - 1.6 * (y - h) / 24 + (0.5 if (y - h) % 5 == 2 else 0)
                                 - 0.8 * dim(x, k), 1.0)
            elif x < bank_x(pl, y):
                f[(x, y)] = pt('pt_gold', 8.6 - 1.2 * dim(x, k))
            elif y > edge:
                deep = min(1.0, (y - edge) / 6)
                f[(x, y)] = dots(x, y, SHADE, 4.8 - 1.4 * deep, 1.3)
            else:
                u = (y - h) / (pl.front - h)
                t = 7.9 - 0.5 * u
                for mid, a, b, half in SHADOWS[pl.art]:
                    my = h + mid * (pl.front - h)
                    r = ((x - (a + b) / 2) / ((b - a) / 2)) ** 2 + ((y - my) / half) ** 2
                    if r < 1:
                        t = 4.6
                f[(x, y)] = dots(x, y, LAWN, t - 1.9 * dim(x, k), 1.1)
    for x0, w, foot in pl.trunks:
        for y in range(8 if pl.art else 25, foot + 1):
            if y <= canopy_low(pl, x0) - 1:
                continue
            for i in range(-(y == foot and x0 < 40), w + (y == foot and x0 < 40)):
                f[(x0 + i, y)] = dots(x0 + i, y, 'pt_earth', 3.6 - 0.5 * i, 0.9)
    return f


def boats(pl, k):
    f = {}
    for i, (x, low, rows) in enumerate(pl.sails):
        slide = round(4 * (ease((k - 8) / 14) - ease((k - 27) / 15))) if i == 0 else 0
        # each row of the sail keeps one tone, dimmed with the river
        d = dim(8, k)
        c = {'w': pt('pt_paper', 9.8 - d), 'v': pt('pt_paper', 7.6 - d), 'm': '#6C5848', 'b': '#50404C'}
        f.update(pk.sprite(rows, c, x + slide, low - len(rows) + 1))
        if i == 0:
            f.update({(x + slide + j, low + 1): pt('pt_cobalt', 8.4 - d) for j in range(1, 5)})
    return f


PLACES = {art: Place(art) for art in (False, True)}


def picture(k, art):
    pl = PLACES[art]
    f = park(pl, k)
    pk.lay(f, boats(pl, k), walkers(pl, k), stand_man(pl), stand_lady(pl, k), resting(pl), dog(pl, k))
    return f


STILL = picture(0, False)


def frame(k, art):
    """Frame k. On the face what lies beside the clock keeps frame 0's light."""
    f = picture(k, art)
    if not art:
        f.update({q: c for q, c in STILL.items() if near_calm(*q)})
    return f


if __name__ == '__main__':
    problems, code = pk.build(SLUG, frame, META, ground='dark', n=FRAMES, speed_ms=SPEED)
    for version in ('face', 'art'):
        pk.key_frames(SLUG, (0, 10, 17, 24, 28, 33, 39, 46), version)
        pk.every_frame(SLUG, version)
    pk.panel_view(SLUG, (0, 17, 33))
    pk.finish(problems, code)
