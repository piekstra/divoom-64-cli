"""the-kiss: The Kiss, in Artists II: Colour and Light.

After Gustav Klimt, The Kiss (1907-08), drawn by us from the painting's composition: never
copied, traced or sampled.

The picture. Two people kneel at the edge of a flower meadow, wrapped in one golden cloak that
makes one tall bell of them. He stands behind, at the left, and bends down to kiss her cheek: we
see his dark hair with its wreath of green leaves, his neck and the side of his face. Her face is
turned to us and tilted onto her shoulder, the eyes closed, the mouth calm, flowers in her
reddish hair, one hand at his neck. His robe has upright rectangles in black, white and
silver-grey on gold; hers has round flowers in red, violet, blue and orange between gold wavy
lines. The meadow falls away at the right, where her feet rest. The ground is a dark bronze
flecked with gold.

Face and art. The art version has the whole couple and the meadow. On the face we stand closer:
the two heads, the same size, lie just below the date, and the cloak spreads from their shoulders
to the panel's foot.

The loop, 48 frames at 200 ms. A slow wave of warm light travels down the cloak from the heads to
the meadow; each tile and each flower swells and fades as it passes, and the cloak lifts at the
shoulders by a pixel, as with a breath. A few flecks in the ground brighten gently after it, and
three petals (two on the face) drift down and settle or fade. The couple are still.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import painters_kit as pk  # noqa: E402
from painters_kit import N, noise, pt, mix, near_calm, ease, swell  # noqa: E402

SLUG = 'the-kiss'
FRAMES, SPEED = 48, 200
META = {"title": "The Kiss", "category": "creative",
        "description": "After Gustav Klimt, The Kiss (1907-08). A wave of warm light travels down the golden cloak, "
                       "and petals drift into the meadow. #klimt #art #pixelart"}

pk.register_ramps({
    'pt_kiss_bronze': pk.make_ramp(['#1E120E', '#38240F', '#5C3F18', '#8C6424', '#C89838']),
    'pt_kiss_gold': pk.make_ramp(['#5A3410', '#94601A', '#CC9226', '#EEBE44', '#FFE488', '#FFF6C8']),
    'pt_kiss_meadow': pk.make_ramp(['#0E2418', '#1E4426', '#3C6C30', '#6C9840', '#A8C460']),
})
BRONZE, GOLD, MEADOW = 'pt_kiss_bronze', 'pt_kiss_gold', 'pt_kiss_meadow'

HIM, HIM_LOW = '#C88858', '#A06440'
HER, HER_LIGHT, HER_LOW = '#F8D4B4', '#FFE8D0', '#E8AC90'


class Place:
    """Where things are: the art version shows all of the couple, the face their shoulders up."""
    def __init__(self, art):
        self.art = art
        self.dx, self.dy = (0, 0) if art else (0, 24)      # the heads move as one
        if art:
            self.cloak = [(27, 13), (20, 15), (15.5, 20), (12.5, 27), (10.5, 36), (9.5, 46), (11, 55), (20, 58.5),
                          (36, 58.5), (47, 57.5), (54, 56), (53.5, 52), (50.5, 45), (49, 36), (48.5, 28), (48, 20), (45, 13), (39, 10)]
            self.seam = [(31, 22), (30, 30), (27, 38), (27, 47), (30, 59)]
            self.sweep = (20, 58)       # the rows the light crosses
        else:
            self.cloak = [(27, 37), (19, 39), (14, 42.5), (9.5, 48), (7, 55), (5.5, 66),
                          (58.5, 66), (56.5, 57), (53.5, 49), (50, 43), (45, 37), (39, 34)]
            self.seam = [(31, 46), (30, 52), (28, 58), (28, 66)]
            self.sweep = (42, 64)

    def seam_x(self, y):
        s = self.seam
        for (xa, ya), (xb, yb) in zip(s, s[1:]):
            if y <= yb:
                return xa + (xb - xa) * max(0.0, (y - ya) / (yb - ya))
        return s[-1][0]


# ---- the ground and the meadow

def ground(pl, figures):
    """Dark bronze in close tones, flecked with still specks; the specks' places and their number."""
    f, specks = {}, {}
    for y in range(N):
        for x in range(N):
            # the gold lightens round the two of them, so that his dark hair stands clear
            near = min(math.hypot(x - a, y - b) for a, b in figures)
            lit = 2.6 * math.exp(-(near / 4.5) ** 2) * (1.0 if pl.art else ease((y - 23) / 5))
            f[(x, y)] = pt(BRONZE, 2.7 + 0.5 * noise(x // 3, y // 3, 2) + lit)
            if noise(x, y, 5) > 0.955 and not any((x + i, y + j) in specks for i in (-2, -1, 0, 1) for j in (-2, -1, 0, 1)):
                specks[(x, y)] = noise(x, y, 6)
    for q, v in specks.items():
        f[q] = pt(BRONZE, 4.4 + (0.6 if near_calm(*q) and not pl.art else 1.6) * v)
    return f, specks


def meadow_top(pl, x):
    if pl.art:
        return 47 + 1.6 * math.sin(x / 5.0) + (0 if x < 50 else 0.9 * (x - 50) + 0.12 * (x - 50) ** 2)
    return 53 + 1.5 * math.sin(x / 4.0) + (0 if x < 40 else 0.1 * (x - 40))


def meadow(pl):
    f = {}
    for x in range(N):
        for y in range(40, N):
            d = y - meadow_top(pl, x)
            if d >= 0:
                t = 2.2 + 2.4 * noise(x // 2, y // 2, 11) + (1.2 if d < 1 else 0)
                f[(x, y)] = pt(MEADOW, round(t * 2) / 2)
    taken = set()
    for y in range(N):
        for x in range(N):
            if (x, y) in f and (x + 1, y + 1) in f and noise(x, y, 14) > 0.80 and not taken & {(x + i, y + j) for i in range(-1, 3) for j in range(-1, 3)}:
                c = ('#A884D8', '#F4D04C', '#F8F0E0', '#8C6CC8', '#E88C9C')[int(5 * noise(x, y, 15))]
                taken |= {(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)}
                for q in ((x, y), (x + 1, y)) if noise(x, y, 16) > 0.5 else ((x, y),):
                    f[q] = c
                if noise(x, y, 16) > 0.5:
                    f[(x, y + 1)] = f[(x + 1, y + 1)] = mix(c, '#3C3C50', 0.35)
    return f


# ---- the cloak: {pixel: (colour, its colour in the light, the row it answers to)}

TILE = {'k': ('#20181C', '#4C3428'), 'w': ('#F4ECD8', '#FFFBEC'), 'g': ('#A8A4A0', '#D8D0BC')}
FLOWERS = {'r': ('#C83438', '#F87858', '#F8C860'), 'v': ('#7448A8', '#AC80D8', '#F4B8D0'),
           'b': ('#3060B0', '#6CA0E0', '#F4F0DC'), 'o': ('#E07020', '#FCAC50', '#8C2430')}


CURL = ['.xxx.', 'x...x', 'x.x.x', 'x.xx.', 'x....', '.xxx.']


def cloak(pl, covered):
    covered = {(x + i, y + j) for x, y in covered for i in (-1, 0, 1) for j in (-1, 0, 1)}
    smooth = pk.curve(pl.cloak + pl.cloak[:1], 8)
    area = [q for q in pk.polygon(smooth)]
    inside, out = set(area), {}
    for x, y in area:
        edge = sum((x + i, y + j) not in inside for i, j in ((-1, 0), (1, 0), (0, -1), (0, 1)) if 0 <= x + i < N and 0 <= y + j < N)
        his = x < pl.seam_x(y)
        # small gold leaf squares in close tones, lighter up and to the left
        t = 5.4 + 1.1 * noise((x + (y // 3) % 2) // 3, y // 3, 21) - (0.6 if not his else 0)
        if edge:
            t = 3.2
        elif abs(x - pl.seam_x(y)) < 0.8:
            t = 3.0
        out[(x, y)] = (pt(GOLD, t), pt(GOLD, t + 2.2), y)
    covered |= {(x0 + i, y0 + j) for x0, y0, _ in pl.spirals for i in range(-1, 6) for j in range(-1, 6)}
    # his: rows of upright rectangles that step from column to column
    cols = range(-2, 40, 4)
    y0, y1 = min(y for _, y in area), N
    for i, cx in enumerate(cols):
        y = y0 + int(5 * noise(i, 0, 31))
        while y < y1:
            h, w = 3 + int(3 * noise(i, y, 32)), 2 + (noise(i, y, 33) > 0.72)
            px = [(cx + a, y + b) for a in range(w) for b in range(h)]
            if not covered & set(px) and all(q in inside and (q[0] - 1, q[1]) in inside and (q[0], q[1] - 1) in inside and q[0] < pl.seam_x(q[1]) - 1.2 for q in px):
                c = 'kwgkwk'[int(6 * noise(i, y, 34))]
                for q in px:
                    out[q] = (*TILE[c], y + h / 2)
            y += h + 1
    # hers: gold wavy lines, and round flowers between them
    for x, y in area:
        s = pl.seam_x(y)
        if x > s + 1 and out[(x, y)][2] == y and abs((x - s - 1.2 * math.sin(y / 2.6)) % 7 - 3.0) < 0.5:
            out[(x, y)] = (pt(GOLD, 8.0), pt(GOLD, 9.6), y)
    # a few small spirals in the gold, as Klimt's
    for x0, y0, way in pl.spirals:
        for i, j in pk.sprite(CURL, {'x': 1}):
            q = (x0 + (i if way > 0 else 4 - i), y0 + j)
            out[q] = (pt(GOLD, 3.4), pt(GOLD, 6.4), y0 + 2)
    for cx, cy, d, c in pl.flowers:
        deep, petal, heart = FLOWERS[c]
        if d == 4:                  # too small for a ring: a light heart in one colour
            heart = '#F8DC90'
        px = pk.disc(cx, cy, d)
        core = set(pk.disc(cx, cy, 2 - d % 2 if d < 7 else 3))
        inner = set(pk.disc(cx, cy, d - 2)) if d > 4 else set()
        for q in px:
            if q in inside and q[0] > pl.seam_x(q[1]):
                col = heart if q in core else petal if q in inner else deep
                warm = (mix(heart, '#FFF8DC', 0.8) if heart != FLOWERS['o'][2] else mix(heart, '#E88040', 0.6)) if q in core else mix(petal, '#FFF0C8', 0.45) if q in inner else mix(deep, petal, 0.75)
                out[q] = (col, warm, cy)
    return out


PLACES = {art: Place(art) for art in (False, True)}
PLACES[True].spirals, PLACES[False].spirals = [(20, 22, 1)], [(16, 44, 1)]
PLACES[True].flowers = [(36, 31, 5, 'r'), (43, 32, 5, 'b'), (32, 36, 4, 'o'), (39, 38, 5, 'v'), (45, 38, 4, 'o'), (32, 42, 5, 'b'),
                        (38, 45, 5, 'r'), (45, 44, 5, 'o'), (32, 49, 5, 'v'), (39, 52, 5, 'b'), (46, 51, 5, 'r'), (33, 55, 4, 'o')]
PLACES[False].flowers = [(36, 54, 5, 'r'), (43, 55, 5, 'b'), (49, 53, 4, 'o'), (32, 60, 5, 'o'), (39, 61, 5, 'v'), (47, 60, 5, 'r'), (53, 59, 4, 'b')]


# ---- the two heads, still

# Each part by its rows, {y: (first x, last x)}, in the art version's place.
HIS_HAIR = {3: (25, 30), 4: (23, 32), 5: (22, 33), 6: (21, 34), 7: (20, 34), 8: (20, 34), 9: (20, 33),
            10: (20, 30), 11: (21, 27), 12: (21, 25), 13: (21, 24), 14: (22, 23)}
HIS_FACE = {9: (34, 34), 10: (31, 33), 11: (28, 33), 12: (26, 32), 13: (25, 32), 14: (24, 32), 15: (22, 31), 16: (21, 30),
            17: (20, 30), 18: (19, 29), 19: (19, 27), 20: (20, 25)}
HER_HAIR = {9: (36, 41), 10: (34, 43), 11: (33, 44), 12: (33, 45), 13: (33, 46), 14: (34, 46), 15: (36, 47), 16: (38, 47),
            17: (39, 47), 18: (40, 47), 19: (40, 47), 20: (39, 47), 21: (38, 47), 22: (38, 46), 23: (40, 46), 24: (43, 46)}
HER_FACE = {12: (34, 36), 13: (33, 38), 14: (32, 39), 15: (32, 40), 16: (31, 41), 17: (31, 41), 18: (31, 41), 19: (31, 41),
            20: (31, 40), 21: (32, 39), 22: (33, 37)}
SHOULDER = {22: (33, 39), 23: (33, 41), 24: (33, 43), 25: (34, 45), 26: (36, 46), 27: (39, 46), 28: (42, 45)}


def spans(rows):
    return [(x, y) for y, (x0, x1) in rows.items() for x in range(x0, x1 + 1)]


def heads(pl):
    f = {}

    def put(px, c):
        for x, y in px:
            f[(x, y)] = c(x, y) if callable(c) else c
    # her hair: strands that run round the crown, up and to the right, and down to her shoulder
    def strand(x, y):
        turn = math.hypot(x - 35, y - 18)
        return ('#70301E', '#98441F', '#B45C2C')[int(turn / 1.3 + 0.4 * math.atan2(y - 18, x - 35)) % 3]
    put(spans(HER_HAIR), strand)
    for x, y, c in ((37, 10, '#F4F0DC'), (41, 11, '#8C6CD0'), (44, 13, '#F8C860'), (42, 15, '#F4F0DC'), (45, 17, '#6CA0E0'), (43, 20, '#F0908C'), (45, 22, '#F4F0DC')):
        put(((x, y), (x + 1, y)), c)
        put(((x, y + 1), (x + 1, y + 1)), mix(c, '#70301E', 0.45))
    # her neck in shade, and the bare shoulder her head lies on
    put(spans(SHOULDER), lambda x, y: HER_LOW if y < 24 and x < 41 else HER)
    # her face: the lids closed, the mouth calm
    put(spans(HER_FACE), HER)
    put([(34, 13), (35, 13), (36, 13), (35, 14), (36, 14), (37, 14)], HER_LIGHT)
    put([(33, 22), (34, 22), (35, 22), (36, 22), (37, 22), (38, 21), (39, 21), (40, 20)], HER_LOW)
    put([(33, 15), (34, 16), (35, 16), (37, 17), (38, 18), (39, 18)], '#6C3828')
    put([(35, 18), (35, 19)], HER_LOW)
    put([(33, 20), (34, 20)], '#C04848')
    put([(37, 20), (38, 20)], '#F4BCA0')
    # him: his neck and the side of his face, then his hair
    put(spans(HIS_FACE), HIM)
    put([(25, 16), (25, 17), (26, 17), (26, 18), (25, 18), (27, 18), (24, 19), (25, 19), (26, 19), (27, 19), (23, 20), (24, 20), (25, 20)],
        HIM_LOW)                                            # the throat, in the shade of his jaw
    put([(27, 17), (28, 18), (29, 18), (30, 17)], '#B47448')
    put([(26, 12), (26, 13), (27, 13)], '#E0A878')         # the ear
    put([(28, 12), (28, 13), (27, 14), (26, 14)], HIM_LOW)
    put(spans(HIS_HAIR), lambda x, y: '#4A2E22' if int(math.hypot(x - 31, y - 14) / 1.0) % 3 == 0 else '#241412')
    for i, (x, y) in enumerate(((21, 8), (23, 7), (25, 6), (27, 6), (29, 6), (31, 7), (33, 8))):
        c = ('#4C8C3C', '#88B850')[i % 2]
        put(((x, y), (x + 1, y - 1)), c)
        put(((x + 1, y),), '#2C5C2C')
    # her hand at his neck
    for i, (y, x0, x1) in enumerate(((15, 19, 22), (16, 18, 22), (17, 18, 23), (18, 18, 22), (19, 18, 21))):
        put([(x, y) for x in range(x0, x1 + 1)], HER_LOW if i % 2 else HER)
        put([(x0, y)], HER)
    return {(x + pl.dx, y + pl.dy): c for (x, y), c in f.items()}


MEADOWS = {a: meadow(p) for a, p in PLACES.items()}
HEADS = {a: heads(p) for a, p in PLACES.items()}
CLOAKS = {a: cloak(p, HEADS[a]) for a, p in PLACES.items()}


GROUNDS = {a: ground(p, list(HEADS[a]) + list(CLOAKS[a])) for a, p in PLACES.items()}


# ---- the loop

def light(pl, row, k):
    """How much of the wave of light is on a row of the cloak in frame k, 0 to 1."""
    y0, y1 = pl.sweep
    front = y0 - 12 + (y1 - y0 + 24) * (k - 5) / 27
    return round(12 * math.exp(-((row - front) / 6.5) ** 2)) / 12


def lifted(a):
    """The pixels just over the cloak's outline, which it takes as it lifts by one."""
    return {(x, y - 1): c[0] for (x, y), c in CLOAKS[a].items() if (x, y - 1) not in CLOAKS[a] and (x, y - 1) not in HEADS[a]}


def feet(pl):
    """Her feet, side by side at the meadow's edge."""
    if not pl.art:
        return {}
    return pk.sprite(['.ssss..', 'ssssst.', '.uuussst', '...uuuu'], {'s': HER, 't': HER_LIGHT, 'u': HER_LOW}, 52, 54)


LIFTS = {a: lifted(a) for a in PLACES}
# the flecks that answer the light, each in its own time
FLECKS = {}
for _a, _p in PLACES.items():
    _free = [q for q in sorted(GROUNDS[_a][1]) if (_a or not near_calm(*q)) and q not in CLOAKS[_a] and q not in HEADS[_a] and q not in MEADOWS[_a]]
    FLECKS[_a] = [(q, 25 + int(9 * noise(*q, 52))) for q in _free if noise(*q, 51) > (0.86 if _a else 0.78)]
# petals: (first frame, x, y, the row it settles on or fades at, colour)
PETALS = {True: [(11, 6, 24, 49, '#F4A8A8'), (14, 57, 24, 44, '#F8DCC8'), (18, 3, 35, 50, '#F8DCC8')],
          False: [(11, 4, 33, 55, '#F4A8A8'), (15, 60, 36, 54, '#F8DCC8')]}


def petal(f, k, first, x, y, rest, c):
    """Two pixels that fall by about one a frame, swaying, settle, and fade."""
    age, fall = k - first, (rest - y) / 0.95
    if age < 0:
        return
    show = min(ease((age + 1) / 4), 1 - ease((age - fall - 3) / 5))
    down = min(age, fall)
    px, py = round(x + 1.6 * math.sin(down / 4.0)), round(y + 0.95 * down)
    low = math.cos(down / 4.0) > 0.3 and down < fall
    for q, share in (((px, py), 1.0), ((px + 1, py + low), 0.85)):
        if q in f and show > 0:
            f[q] = mix(f[q], c, round(8 * show * share) / 8)


def frame(k, art):
    pl = PLACES[art]
    f = dict(GROUNDS[art][0])
    for q, at in FLECKS[art]:
        f[q] = mix(f[q], pt(GOLD, 7), round(12 * 0.75 * swell(k, at, at + 5, at + 6, at + 13)) / 12)
    pk.lay(f, MEADOWS[art], feet(pl), {q: mix(c, warm, light(pl, row, k)) for q, (c, warm, row) in CLOAKS[art].items()})
    breath = round(10 * swell(k, 6, 15, 21, 32)) / 10
    for q, c in LIFTS[art].items():
        f[q] = mix(f[q], c, breath)
    pk.lay(f, HEADS[art])
    for p in PETALS[art]:
        petal(f, k, *p)
    return f


if __name__ == '__main__':
    problems, code = pk.build(SLUG, frame, META, ground='dark', n=FRAMES, speed_ms=SPEED)
    for version in ('face', 'art'):
        pk.key_frames(SLUG, (0, 10, 16, 21, 26, 31, 36, 44), version)
        pk.every_frame(SLUG, version)
    pk.panel_view(SLUG, (0, 18, 28))
    pk.finish(problems, code)
