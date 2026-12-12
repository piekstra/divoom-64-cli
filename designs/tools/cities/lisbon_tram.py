"""lisbon-tram: Lisbon Tram, Cities after Dark.

A steep, narrow street in old Lisbon at blue hour, looking down the hill from an upstairs
window. A small vintage tram has climbed up to us: a domed grey roof with its trolley pole, a
cream cab with three lit windows framed in dark wood and its driver behind the middle one, a
bowed yellow apron with a fine line round it, one round headlamp in a brass ring, a buffer
beam and the dark lifeguard under it. It carries no number, route, name or advertisement. Its
two rails run down the cobbles between the pavements to the edge where the street tips over;
past it lie the gables of the lower town, the river holding the last rose of the sky, and the
far bank with a few lights. Tall houses stand close on either side, drawn toward the street's
far end: on the left a front tiled in blue diamonds on white (a pattern of our own) with iron
balconies and flower pots, then rose and ochre limewash; on the right a rose front with green
shutters, a tiled one, a lilac one; terracotta eaves on all of them. Two wall lanterns are lit,
washing hangs on a line across the street, and two people walk up the right-hand pavement.

The loop's story (48 frames at 200 ms, 9.6 s): the tram waits, lit (0-9). Trams of this kind
drive from both ends, so its driver walks through to the far cab (4-6), and its headlamp, with
the pool of light on the rails, fades out over five frames while a small red tail lamp comes
on (5-9). It rolls back down the street and over the edge (10-23); the street rests empty
(24-31) while a window on the right comes on; then the headlamp shows over the edge below and
the tram climbs to us, its light sliding up the rails ahead of it (32-47), into the first
frame. Each of its moving poses is held for two frames and drawn at its own size in whole
pixels, so nothing in it flickers. The washing leans a pixel in the breeze, held, piece after
piece; the window goes out as the tram leaves.

The face keeps the dusk sky behind the clock, framed by the tall houses, with the washing on a
line low across the street. The art version raises the houses further down the street, strings
a big line of washing across the sky and a small one behind it, and draws the tram larger.

Helpers of this design's own: House (a front seen along a street: its rows run toward the far
end; eave(), window() with shutters, a balcony and pots, row()), street() (cobbles in courses
that widen toward us, pavements, rails), river(), washing(), tram() (the tram at any odd width),
schedule() (its pose each frame), headlight() (the lamp's pool, moving with it), people() and
story_window().
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cities_kit as ck  # noqa: E402
from cities_kit import M, C, mix, put, noise  # noqa: E402

SLUG = 'lisbon-tram'
FRAMES = 48
SPEED = 200
META = {"title": "Lisbon Tram", "category": "nature",
        "description": "A little yellow tram with lit windows climbs a steep cobbled street in old Lisbon at dusk, "
                       "between tiled houses, balconies and washing lines, with the river behind it. #lisbon #tram "
                       "#pixelart"}

# The design's own materials: pastel limewash, glazed tiles in blue and white, painted shutters.
ck.register_ramps({
    'lt_rose':  ck.make_ramp(['#120A12', '#3A222E', '#84505A', '#C88880', '#F4C0A4']),
    'lt_ochre': ck.make_ramp(['#110C0C', '#382A22', '#80623E', '#C89C5C', '#F6D08C']),
    'lt_mint':  ck.make_ramp(['#08100F', '#1A302E', '#44706A', '#84AE9C', '#C4DEC0']),
    'lt_lilac': ck.make_ramp(['#0E0C16', '#2A263E', '#5E5A80', '#9C94B0', '#D8CCD0']),
    'lt_white': ck.make_ramp(['#0C0E16', '#2A3044', '#66708C', '#A8B0C0', '#EEE8D8']),
    'lt_blue':  ck.make_ramp(['#060A18', '#10204A', '#284A8C', '#4C78BC', '#94B4DC']),
    'lt_iron':  ck.make_ramp(['#05060A', '#0E1018', '#1E222E', '#3C424E', '#787A80']),
    'lt_rail':  ck.make_ramp(['#1A2030', '#48566E', '#8C9AB0', '#D0D0CC', '#FFF4D8']),
})

# ---- the street, in panel pixels: every line of it runs to (CX, VY), low down the hill

CX, VY = 32, 37
FAR = 43             # the row where the street tips over, down toward the river


def base_row(x):
    """The foot of the houses at column x."""
    return VY + 0.5 + abs(x - CX) * 0.66


def kerb_row(x):
    return VY + 0.5 + abs(x - CX) * 1.02


SKY = ck.SKY_TOP + [(29, '#1E468A'), (32, '#4068A8'), (34, '#8C88B8'), (35, '#C098B0'), (36, '#E8A898'), (63, '#E8A898')]


def sky(v):
    ck.sky(v, SKY, stars=9 if v.art else 0, seed=12, star_y=20)


def river(v):
    """The glimpse between the houses: the far bank, low and hazy with a few lights, the river
    holding the last of the sky, and the roofs of the lower town, far below the street's edge."""
    for x in range(18, 47):
        for y in range(34 + (1 if 26 < x < 37 else 0), 36):
            put(v, x, y, C('#4E5080'))
        for y in range(36, 46):
            c = mix('#C89AA8', '#486AA0', min(1, (y - 36) / 3))
            if y in (37, 39) and (x * 7 + y) % 5 < 2:
                c = mix(c, '#F4BC9C', 0.45)
            put(v, x, y, C(c))
    for x in (24, 27, 34, 40):
        put(v, x, 35, C('#FFCB76'))
        put(v, x, 36, C('#E8AC8C'))
    for (cx, half, top) in ((24, 3, 40), (36, 3, 40), (41, 3, 39), (30, 3, 39)):      # gables, nearest last
        for x in range(cx - half, cx + half + 1):
            roof = top + abs(x - cx) // 2
            put(v, x, roof, C('#C47650' if x <= cx else '#8C4C3C'))
            put(v, x, roof + 1, C('#8C4C3C' if x <= cx else '#683A38'))
            for y in range(roof + 2, 46):
                put(v, x, y, C('#8A7088' if x <= cx else '#5E5070'))
        put(v, cx - 1, top + 3, C('#FFC468'))


def street(v):
    """Cobbles in courses that widen toward us, a pavement either side with its kerb, two rails."""
    edge = [FAR]
    while edge[-1] < 64:
        edge.append(edge[-1] + max(1, int(round((edge[-1] - VY) / 9.0))))
    for i in range(len(edge) - 1):
        for y in range(edge[i], min(64, edge[i + 1])):
            near = y - VY
            sw = max(2.0, near / 5.2)
            for x in range(64):
                if y < base_row(x):
                    continue
                pave = y < kerb_row(x)
                if pave:
                    st = 5.0 + 0.5 * (noise(int((x - CX) / near * 14), i, 5) - 0.5)
                    put(v, x, y, M('cobbles', st, 0.9))
                    continue
                u = (x - CX) / sw + (0.5 if i % 2 else 0) + 40
                joint = (near > 12 and u - math.floor(u) < 1.0 / sw) or (edge[i + 1] - edge[i] > 1 and y == edge[i + 1] - 1)
                st = 3.9 + 1.2 * (noise(int(math.floor(u)), i, 31) - 0.5) - (1.2 if joint else 0)
                put(v, x, y, M('cobbles', st, 1.0))
    for x in range(64):                                    # the kerb's lit edge
        y = int(math.ceil(kerb_row(x))) - 1
        if FAR <= y < 64:
            put(v, x, y, M('stone', 6.0, 0.9))
    for y in range(FAR, 64):
        for s in (-1, 1):
            x = CX + s * rail_off(y)
            put(v, x, y, M('lt_rail', 4.6, 1.0))
            if y > 52:
                put(v, x - s, y, M('cobbles', 1.0, 0.8))


def rail_off(y):
    return int(round((y - VY) * 0.29))


# ---- the houses

class House:
    """One front, seen along the street: columns x0..x1, its rows measured at its near edge and
    drawn toward the far end of the street by `g` a column."""

    def __init__(self, v, x0, x1, top, g, wall, st, tiles=None):
        self.v, self.x0, self.x1, self.top, self.g, self.wall, self.st = v, x0, x1, top, g, wall, st
        self.left = x0 < CX
        for x in range(x0, x1 + 1):
            for y in range(self.y(top, x), 64):
                if y > base_row(x):
                    continue
                s = st + (0.7 if x == (x1 if self.left else x0) else 0)
                if tiles:
                    r = y - self.y(top, x)
                    ch = tiles[r % len(tiles)][(x - x0) % len(tiles[0])]
                    p = M('lt_blue', s + 0.8, 0.9) if ch == 'b' else M('lt_white', s + 0.2, 0.9)
                else:
                    p = M(wall, s + 0.5 * (noise(x, y // 2, x0) - 0.5), 0.9)
                put(v, x, y, p)

    def y(self, row, x):
        near = self.x0 if self.left else self.x1
        return int(round(VY + (row - VY) * (1 - self.g * abs(x - near))))

    def row(self, r, p, a=None, b=None, h=1):
        for x in range(self.x0 if a is None else a, (self.x1 if b is None else b) + 1):
            for j in range(h):
                if self.y(r, x) + j <= base_row(x):
                    put(self.v, x, self.y(r, x) + j, p)

    def eave(self):
        """Terracotta tiles along the eave, their ends scalloped, over a white cornice."""
        for x in range(self.x0, self.x1 + 1):
            y = self.y(self.top, x)
            put(self.v, x, y - 3, M('terracotta', 5.6, 0.8))
            put(self.v, x, y - 2, M('terracotta', 4.8 if x % 2 else 3.6, 0.8))
            put(self.v, x, y - 1, M('terracotta', 2.6 if x % 2 else 4.2, 0.8))
            put(self.v, x, y, M('lt_white', 6.0, 0.9))

    def window(self, a, b, r0, r1, lit=None, frame='lt_white', shutter=None, balcony=None, pots=()):
        """Glass in columns a..b, rows r0..r1, a lintel and a sill; a lit one in two or three
        golds, a dark one holding the dusk. balcony: the columns of an iron balcony in front."""
        for x in range(a, b + 1):
            y0, y1 = self.y(r0, x), self.y(r1, x)
            put(self.v, x, y0 - 1, M(frame, 6.2, 0.9))
            for y in range(y0, y1 + 1):
                if y > base_row(x):
                    continue
                if lit is not None:
                    t = (y - y0) / max(1, y1 - y0)
                    put(self.v, x, y, C(ck.WINDOW[min(5, lit + (1 if t < 0.25 else 0) + (1 if x == a else 0))]))
                else:
                    put(self.v, x, y, M('glass', 3.6 if y == y0 else 2.4, 0.6))
            if not balcony and y1 + 1 <= base_row(x):
                put(self.v, x, y1 + 1, M(frame, 5.6, 0.9))
        if shutter:
            for x in (a - 1, b + 1):
                if self.x0 <= x <= self.x1:
                    for y in range(self.y(r0, x), self.y(r1, x) + 1):
                        put(self.v, x, y, M(shutter, 4.0 + (y % 2), 0.8))
        if balcony:
            p, q = balcony
            for x in range(p, q + 1):
                y = self.y(r1, x)
                put(self.v, x, y - 2, M('lt_iron', 6.4, 1.0))
                if (x - p) % 2 == 0:
                    put(self.v, x, y - 1, M('lt_iron', 3.0, 1.0))
                    put(self.v, x, y, M('lt_iron', 3.0, 1.0))
                put(self.v, x, y + 1, M('stone', 6.4, 1.0))
            for i, x in enumerate(pots):
                y = self.y(r1, x)
                put(self.v, x, y - 3, C(['#E8486A', '#F0705C'][i % 2]))
                put(self.v, x, y - 2, M('leaf', 6.0, 0.9))
                put(self.v, x, y - 1, M('terracotta', 5.6, 0.9))


# our own tile pattern: white glaze, blue diamonds with a pale heart, a blue spot between them
TILES = ['wwbwww',
         'wbbbww',
         'bbwbbw',
         'wbbbww',
         'wwbwww',
         'wwwwwb']
TILES_FAR = ['wb', 'bw', 'ww']


def houses(v):
    """The fronts either side, the far ones first. The art version's stand taller."""
    art = v.art
    h = House(v, 18, 22, 24 if art else 31, 0.012, 'lt_ochre', 3.8)
    h.eave()
    for r in ((29, 35) if art else (36,)):
        h.window(19, 20, r, r + 2, lit=3 if r == 35 else None)
    h.window(19, 20, 41, 43, lit=3)
    h = House(v, 42, 46, 27 if art else 33, 0.012, 'lt_lilac', 4.0)
    h.eave()
    for r in ((31, 37) if art else (37,)):
        h.window(44, 45, r, r + 2, lit=3 if r == 37 else None)
    h.window(44, 45, 42, 44)

    h = House(v, 12, 17, 15 if art else 30, 0.014, 'lt_rose', 3.8)
    h.eave()
    for r in ((19, 26, 34) if art else (34,)):
        h.window(14, 15, r, r + 3, lit=2 if r == 26 else None, shutter='leaf')
    h.window(14, 15, 42, 48, lit=3)
    h = House(v, 47, 52, 18 if art else 30, 0.014, None, 4.0, TILES_FAR)
    h.eave()
    for r in ((22, 29, 36) if art else (35,)):
        h.window(49, 50, r, r + 3, lit=2 if r in (29, 35) else None)

    # the near ones frame the clock
    h = House(v, 0, 11, 5, 0.018, None, 4.2, TILES)
    h.eave()
    h.window(1, 3, 9, 16, lit=2, balcony=(0, 4), pots=(4,))
    h.window(7, 9, 9, 16, balcony=(6, 10))
    h.window(1, 3, 23, 31, balcony=(0, 4))
    h.window(7, 9, 23, 31, lit=2, balcony=(6, 10), pots=(6, 10))
    h.row(37, M('lt_white', 5.6, 0.9))
    h.window(1, 3, 42, 64, frame='stone')
    h.window(7, 9, 42, 50, lit=2, frame='stone')

    h = House(v, 53, 63, 9, 0.018, 'lt_rose', 4.4)
    h.eave()
    h.window(60, 62, 13, 20, balcony=(59, 63), pots=(59,))
    h.window(55, 57, 13, 20, lit=2, shutter='leaf')
    h.window(60, 62, 26, 34, lit=2, balcony=(59, 63), pots=(59, 63))
    h.window(55, 57, 27, 34, shutter='leaf')
    h.row(39, M('lt_white', 5.6, 0.9))
    h.window(60, 62, 43, 64, lit=2, frame='stone')
    h.window(55, 57, 43, 50, frame='stone')


STORY_TOP = 28
STORY = [(x, y) for x in (55, 56, 57) for y in range(STORY_TOP, 35)]
LANTERNS = [(14, 38, -1), (50, 39, 1)]


def lanterns(v):
    for (x, y, s) in LANTERNS:
        put(v, x + 2 * s, y - 2, M('lt_iron', 5.0))
        put(v, x + s, y - 2, M('lt_iron', 5.0))
        put(v, x, y - 2, M('lt_iron', 5.0))
        for dx in (-1, 0, 1):
            put(v, x + dx, y - 1, M('lt_iron', 4.0))
            put(v, x + dx, y, C(ck.LAMP[0 if dx == 0 else 2]))
            put(v, x + dx, y + 1, C(ck.LAMP[1 if dx == 0 else 3]))
        put(v, x, y + 2, M('lt_iron', 4.0))


# ---- the washing

WASH = {'s': '#D8DCE8', 'S': '#A8B0C8', 'r': '#D06858', 'R': '#9C4444', 'b': '#6C9CD0', 'B': '#4870A4',
        'y': '#E8C06C', 'Y': '#B48C48', 'g': '#74B09C', 'G': '#4C8078', 'p': '#E8B49C'}
SHEET = ['ssSsssS', 'ssSsssS', 'ssSsssS', 'ssSsssS', 'ssSsssS', 'sSSssSS']
SHIRT_B = ['bb.bb', 'bbbbb', 'BbbbB', '.bbb.', '.bbB.', '.bbB.']
SHIRT_R = ['rr.rr', 'rrrrr', 'RrrrR', '.rrr.', '.rrR.']
TOWEL = ['yyY', 'ssS', 'yyY', 'yyY', 'ssS']
SHORTS = ['gggG', 'gggG', 'gG.G']
BIG = [(14, SHIRT_B), (21, SHEET), (30, SHIRT_R), (37, TOWEL), (42, SHIRT_B), (48, SHORTS)]
SMALL = [(18, ['rr', 'rR', 'rR']), (21, ['sssS', 'sssS', 'ssSS']), (26, ['b.b', 'bbb', '.b.', '.B.']),
         (31, ['yY', 'yY']), (35, ['sss', 'ssS', 'ssS', 'sSS']), (39, ['g.g', 'ggg', '.G.']), (43, ['pp', 'pp'])]


def washing(v, n):
    lines = [((12, 4), (52, 7), 3, BIG)] if v.art else []
    lines.append(((18, 20), (46, 22), 1, SMALL) if v.art else ((16, 28), (48, 28), 1, SMALL))
    frames = [dict() for _ in range(n)]
    for li, (a, b, sag, items) in enumerate(lines):
        pts = {x: y for x, y in ck.catenary(a[0], a[1], b[0], b[1], sag)}
        for x, y in pts.items():
            put(v, x, y, C('#8C94B0' if li == 0 and v.art else '#7C86A8'))
        for i, (x0, rows) in enumerate(items):
            for k in range(n):
                # the breeze runs down the line twice a loop: a lean of a pixel, held
                r = (k - 2 * i - 5 * li) % 24
                lean = 1 if r < 8 else 0
                y0 = pts.get(x0 + len(rows[0]) // 2, a[1]) + 1
                for j, row in enumerate(rows):
                    for ii, ch in enumerate(row):
                        if ch in WASH:
                            dx = lean if j >= (len(rows) + 1) // 2 else 0
                            c = mix(WASH[ch], '#28407C', 0.2)
                            frames[k][(x0 + ii + dx, y0 + j)] = c
    return frames


# ---- the tram

PAL = {'lens': '#A0A4AE', 'lensl': '#D4D8DC', 'tail': '#F03A30', 'top': '#7884A2', 'topl': '#A4B0C8', 'roof': '#B4B4BC', 'gut': '#4A3A38', 'cream': '#F0DCAC', 'creamd': '#B89C78',
       'frame': '#5A3420', 'y': '#F4B422', 'yl': '#FFD658', 'yd': '#C8841A', 'ydd': '#8A5416',
       'iron': '#2C2A34', 'ironl': '#6C6870', 'under': '#14131A', 'ring': '#8C6430', 'red': '#A83C2C'}


def tram(w, feet, lamp=1.0, driver=0):
    """The tram from the front, w pixels wide (odd), its wheels on row `feet`: {(x, y): colour}.
    A domed roof, a cream cab whose three lit windows sit in dark wood, its driver, a bowed
    yellow apron with one round headlamp, a buffer beam and a lifeguard over the rails.
    lamp: the headlamp's strength; as it goes out its lens pales and a red tail lamp comes on.
    driver: how far right of the middle its driver stands, None once he is at the other end."""
    h = int(round(1.28 * w))
    half = w // 2
    top = feet - h + 1
    f = {}

    def r(t):
        return top + int(round(t * h))

    y_gut, y_win0, y_win1 = r(0.16), r(0.24), r(0.51)
    y_belt, y_buf, y_und = r(0.56), r(0.86), r(0.93)
    pillar = max(1, int(round(w * 0.16)))                # the centre window's half width
    side = half - 1
    big = w > 13
    for y in range(top, feet + 1):
        for dx in range(-half, half + 1):
            a = abs(dx)
            e = a / (half + 0.5)
            cab = y_gut < y < y_belt
            if cab and a == half and w > 9:                                  # the roof overhangs
                continue
            if y < y_gut:                                                    # the domed roof
                t = (y - top + 1) / max(1, y_gut - top)
                if a > (half - 0.5) * math.sqrt(1 - (1 - t) ** 2) + 0.5:
                    continue
                c = PAL['roof'] if t > 0.7 else PAL['top']
                if big and t > 0.7 and e > 0.8:
                    c = PAL['top']
                if big and y == top:
                    c = PAL['topl']
            elif y == y_gut:
                c = PAL['gut'] if w > 9 else PAL['creamd']
            elif cab:
                c = PAL['creamd'] if a >= side and w > 9 else PAL['cream']
                if y_win0 <= y <= y_win1:
                    if w <= 9:
                        c = ck.WINDOW[2] if a < half else PAL['creamd']
                    elif a < side:
                        frame = a == pillar + 1 or (big and (y in (y_win0, y_win1) or a == side - 1 and w > 21))
                        lit = 3 if y <= y_win0 + (2 if big else 0) else 2
                        c = PAL['frame'] if frame else ck.WINDOW[lit if a > pillar else lit - 1]
            elif y < y_buf:
                c = PAL['ydd'] if a == half and w > 9 else PAL['yd'] if e > 0.76 else PAL['y']
                if big and -0.72 * half < dx < -0.5 * half:
                    c = PAL['yl']
                if y == y_belt and w > 11:
                    c = PAL['yl'] if e < 0.76 else PAL['y']
                if y == y_buf - 1 and big:
                    c = PAL['cream'] if e < 0.8 else PAL['creamd']
                if w > 21 and y == y_belt + 2 and y < y_buf - 1:
                    c = PAL['yd'] if e < 0.76 else PAL['ydd']                # a fine line round the apron
                if big and a == half and y >= y_buf - 2:                     # its lower corners bowed
                    continue
            elif y < y_und:
                c = PAL['ironl'] if y == y_buf else PAL['iron']
            else:
                if a > half - 2 - (y - y_und) // 2:
                    continue
                c = PAL['under']
                if big and y == y_und + 1:
                    c = PAL['iron']
            f[(CX + dx, y)] = c
    if w >= 15 and driver is not None:                                          # the driver, plainly: a cap, a face, shoulders
        s = w / 23.0
        hy = y_win0 + max(2, int(round(2.6 * s)))
        face = 2 if w < 27 else 3
        bx = CX + driver
        for y in range(hy, y_win1):
            j = y - hy
            for x in range(bx - 3, bx + 4):
                a = abs(x - bx)
                if f.get((x, y)) not in ck.WINDOW:       # behind the window's frames
                    continue
                if j == 0 and a <= 1:
                    f[(x, y)] = '#2E2838'
                elif 0 < j <= face and a <= 1:
                    f[(x, y)] = '#9C6444' if x <= bx else '#7C4C38'
                elif j > face and a <= (2 if w < 27 else 3):
                    f[(x, y)] = '#3C4468' if x <= bx else '#2C3150'
    ly = int(round((y_belt + y_buf) / 2.0))              # the headlamp in its brass ring
    R = 0.5 if w < 9 or (w < 13 and not lamp) else 1.0 if w < 13 else 1.5 if w < 18 else 2.3 if w < 27 else 3.2
    n = int(math.ceil(R + 2))
    for dy in range(-n, n + 1):
        for dx in range(-n, n + 1):
            d = math.hypot(dx, dy)
            q = (CX + dx, ly + dy)
            if d <= R:
                f[q] = mix(PAL['lens'] if dx + dy > -R else PAL['lensl'], '#FFFFF4' if d < R * 0.8 else '#FFEDB0', lamp)
            elif d <= R + 1.0 and big:
                f[q] = PAL['ring']
    if lamp < 1:                                         # the tail lamp, low on the apron
        tx, ts = CX + int(round(0.62 * half)), 2 if big else 1
        for q in [(tx + i, y_buf - 2 - j) for i in range(ts) for j in range(ts)]:
            if q in f:
                f[q] = mix(f[q], PAL['tail'], 1 - lamp)
    if w >= 9:                                           # the trolley pole, leaning back to the wire
        ph = max(1, int(round(w * 0.17)))
        for j in range(1, ph + 1):
            f[(CX + (j + 1) // 3, top - j)] = '#B4BCCC' if j < ph else '#E8ECF4'
    return f


# while it waits: the headlamp goes out over five frames, and the driver walks through to the
# cab at the other end (his place in the window, in shares of the tram's width)
LAMP_OUT = [1, 1, 1, 1, 1, 0.85, 0.65, 0.42, 0.2, 0]
DRIVER = [0, 0, 0, 0, 0.3, 0.3, None, None, None, None]


def schedule(art):
    """(w, feet, lamp, driver) per frame, or None while the street is empty: the tram waits at
    the top of the hill, rolls back down the way it came, and later climbs up again."""
    big = 29 if art else 23
    climb = [5, 7, 9, 11, 15, 19, 23, 27] if art else [5, 7, 9, 11, 13, 15, 17, 21]
    down = [27, 23, 19, 15, 11, 7, 5] if art else [21, 17, 13, 11, 9, 7, 5]

    def feet(w):
        return int(round(39 + w * 21.0 / big))

    wait = [(big, 60, lamp, None if d is None else int(round(d * big))) for lamp, d in zip(LAMP_OUT, DRIVER)]
    away = [(w, feet(w), 0, None) for w in down for _ in (0, 1)]
    back = [(w, feet(w), 1, 0) for w in climb for _ in (0, 1)]
    return wait + away + [None] * (FRAMES - len(wait) - len(away) - len(back)) + back


def tram_frames(v):
    out, lamps = [], []
    for p in schedule(v.art):
        if p is None:
            out.append({})
            lamps.append(None)
            continue
        f = tram(*p)
        foot = p[1]
        if p[0] <= 7:                                   # still coming up over the far edge
            f = {q: c for q, c in f.items() if q[1] <= FAR + p[0] - 5}
        out.append({q: c for q, c in f.items() if 0 <= q[1] < 64})
        lamps.append((p[0], foot, p[2]))
    return out, lamps


def headlight(lamps):
    """The headlamp's pool lying on the rails and setts in front of the tram."""
    def f(x, y, k):
        if k is None or lamps[k] is None or y < kerb_row(x) - 3 or y < FAR:
            return 0.0
        w, foot, lamp = lamps[k]
        cy = foot + 0.12 * w
        d = math.hypot((x - CX) / (0.75 * w + 2), (y - cy) / (0.5 * w + 2))
        if d >= 1:
            return 0.0
        return 4.2 * lamp * (1 - d) ** 0.9 * (0.6 + 0.4 * min(1, w / 15))
    return f


def people(v):
    """Two people walking up the pavement together, small and plain."""
    for (x, y, hair, coat, leg) in ((48, 53, '#2A2026', '#B0506A', '#2A2838'), (50, 54, '#3A3438', '#6C90B8', '#24222E')):
        put(v, x, y - 6, C(hair))
        put(v, x, y - 5, C('#B88464'))
        for j in (4, 3, 2):
            put(v, x, y - j, C(coat))
            put(v, x + 1, y - j, C(mix(coat, '#14142A', 0.45)))
        for j in (1, 0):
            put(v, x, y - j, C(leg))
            put(v, x + 1, y - j, C(mix(leg, '#000000', 0.3)))


# the story's small change: a dark window comes on while the street is empty, and goes out
# slowly once the tram has come and is leaving again
def window_level(k):
    for at, lv in ((14, 1.0), (15, 0.7), (16, 0.4), (17, 0.15), (26, 0.0), (27, 0.3), (28, 0.65)):
        if k <= at:
            return lv
    return 1.0


def story_window(v, n):
    out = [dict() for _ in range(n)]
    for (x, y) in STORY:
        off = v.colour(v.base.get(x, y), x, y, 0)
        on = ck.WINDOW[2 if y < STORY_TOP + 2 else 1 if x == 56 else 2]
        for k in range(n):
            lv = window_level(k)
            if lv:
                out[k][(x, y)] = mix(off, on, lv)
    return out


def paint(v):
    sky(v)
    river(v)
    street(v)
    houses(v)
    lanterns(v)
    people(v)
    for (x, y, s) in LANTERNS:
        ck.lamp_light(x, y, 17, 2.6, tint=0.7).apply(v)
        v.lights.append(ck.pool(x - 3 * s, y + 14, 14, 9, 2.0, where=lambda x, y: y >= base_row(x)))
    frames, lamps = tram_frames(v)
    v.lights.append(headlight(lamps))
    v.tints.append((lambda x, y, k, g=headlight(lamps): 0.2 * g(x, y, k), ck.LAMP_TINT))
    v.anim('window', story_window(v, v.n), role='light', lit=False)
    # one layer: the tram passes in front of the washing, so the two touch
    v.anim('tram', [{**a, **b} for a, b in zip(washing(v, v.n), frames)], lit=False)


if __name__ == '__main__':
    _, problems, code = ck.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    ck.finish(problems, code)
