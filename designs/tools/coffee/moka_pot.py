"""moka-pot: a moka pot gurgles on a gas ring in a small kitchen at dawn. The
eight-sided aluminium pot is the picture: hard bands of bright, mid and dark
metal, rose gold down the side that faces the window, blue along the bottom
where the gas burns under it. The flames flicker; the lid begins to rattle,
coffee wells up brown at the spout, and a curl of steam rises and drifts
sideways under the date, then it all settles. Behind it: terracotta tiles
with a patch of the dawn on them, a copper pan on its hook, and a slice of
the window. Two espresso cups wait beside the ring. The art version opens
the window out over the pot: rooftops, a bell tower and two birds in the
dawn sky, with the steam rising up in front of it."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coffee_kit as ck  # noqa: E402
from coffee_kit import M, C  # noqa: E402

SLUG = 'moka-pot'
N = 20
META = {"title": "Moka Pot", "category": "everyday",
        "description": "A moka pot gurgles on a blue gas flame in a small kitchen as the window brightens at "
                       "dawn. #coffee #mokapot #pixelart"}

ck.register_ramps({
    # polished aluminium in the dim kitchen, and the same metal where the dawn strikes it
    'alu':        ['#12131A', '#1F222B', '#2E323D', '#434854', '#5C626E', '#7A808B', '#9BA1A9', '#BEC4C8',
                   '#DEE3E3', '#F6F8F4', '#FFFFFF'],
    'alu_dawn':   ['#241416', '#3E2426', '#5C3634', '#7E4C42', '#A4674F', '#C8865F', '#E6A874', '#F8CA90',
                   '#FFE2B4', '#FFF3DA'],
    # rosy terracotta in the dawn's half light
    'terracotta': ['#160A0E', '#241017', '#371A20', '#4C2529', '#643231', '#7F433A', '#9C5844', '#BA7252', '#D69266',
                   '#EEB882'],
    'bakelite':   ['#050506', '#0C0B0E', '#151318', '#211D22', '#332B2E', '#4E4040', '#77605A', '#A98A7C'],
    'iron':       ['#060608', '#0D0D12', '#16161D', '#22222B', '#34343F', '#4C4C5A', '#6C6C7C'],
    'copper':     ['#1E0B08', '#36140C', '#541F10', '#762E16', '#9C4220', '#C25C2E', '#E27E42', '#F8A864',
                   '#FFD49C', '#FFF0D4'],
    'enamel':     ['#1A1618', '#2C2526', '#443A38', '#625550', '#84756C', '#A8988A', '#CABBA8', '#E6DAC6',
                   '#F8F0E0'],
    'cobalt':     ['#070A1C', '#0C1230', '#121C48', '#1A2A64', '#243C84', '#3454A8', '#5078CC', '#80A4E8'],
})

# The wall above the tiles: plum at the ceiling, warmer down by the tiles.
BG = {"gradient": ['#16111A', '#34211E']}

TILE_TOP = 26
STOVE_Y = 61                 # the enamel stove top
CX = 26                      # the pot's middle
EDGES = (-1.0, -0.80, -0.16, 0.56, 1.0)     # where the pot's facets meet, as shares of its half-width

# The pot, row by row: y -> half-width, and the part it belongs to.
ROWS = {31: (3.4, 'lid'), 32: (6.4, 'lid'), 33: (9.2, 'lid'), 34: (10.4, 'rim')}
ROWS.update({35 + i: (w, 'top') for i, w in enumerate((9.6, 9.2, 8.8, 8.4, 8.0, 7.6, 7.2))})
ROWS.update({42: (7.0, 'neck'), 43: (8.2, 'collar')})
ROWS.update({44 + i: (w, 'base') for i, w in enumerate((8.4, 8.8, 9.2, 9.6, 10.0, 10.4, 10.8, 11.0))})
ROWS[52] = (10.8, 'foot')

SPOUT = {33: (36, 42), 34: (36, 42), 35: (36, 41), 36: (36, 40), 37: (35, 38), 38: (35, 37)}

WINDOW_FACE = (53, 1, 66, 27)
WINDOW_ART = (16, 1, 61, 27)
SUN_AT = (58, 21)


def wave(k, cycles, phase=0.0):
    """-1..1, `cycles` times a loop."""
    return math.sin(2 * math.pi * (cycles * k / N + phase))


# ---- the wall

def tiles(v):
    """Square terracotta tiles with a small cobalt inset where four meet, under a cobalt trim."""
    pl = v.base
    for y in range(TILE_TOP, STOVE_Y):
        for x in range(64):
            if not v.free(x, y):
                continue
            # rows and columns from the nearest joint (0: on it)
            tx, ty = (x + 1) % 8, (y - TILE_TOP - 1) % 8
            jx, jy = min(tx, 8 - tx), min(ty, 8 - ty)
            if y == TILE_TOP:
                p = M('cobalt', 4.4, 0.7)
            elif jx + jy <= 1:
                shade = 2.0 if 12 <= x <= 42 and y > 32 else 0.0      # dimmer by the pot
                p = M('cobalt', 3.6 - shade, 0.6)
            elif jx == 0 or jy == 0:
                p = M('terracotta', 1.8, 0.4)
            else:
                tone = (ck.noise((x + 1) // 8, (y - TILE_TOP - 1) // 8, 41) - 0.5) * 0.6
                p = M('terracotta', 3.5 + tone + (0.5 if ty == 1 else 0.0), 0.6)
            pl.put(x, y, p)


def dawn_patch(x, y):
    """The window's light lying on the tiles at the left: two panes over two, leaning."""
    u = x - 3 + (y - 29) * 0.26
    if not (29 <= y <= 48 and 0 <= u < 15) or 7 <= u < 8 or y == 38:
        return 0.0
    return 1.0


# ---- the window

SKY = ['#25244C', '#2E2A56', '#3C3060', '#503868', '#6A426E', '#884E70', '#A85C6E', '#C8706A', '#E28A66', '#F2A664',
       '#FCC270', '#FFDA8C']
CLOUDS = ((20, 27, 9), (24, 33, 10), (42, 50, 7), (47, 56, 8), (54, 60, 12), (22, 26, 5))
# The town, far to near: (x0, x1, the row its roof starts at, kind)
TOWN = ((23, 33, 23, 'flat'), (47, 60, 24, 'flat'), (32, 35, 17, 'tower'), (16, 25, 21, 'gable'), (35, 43, 22, 'gable'),
        (40, 49, 20, 'gable'), (58, 67, 21, 'gable'))
TOWN_LIGHTS = ((19, 25), (22, 25), (28, 25), (43, 25), (46, 25), (61, 25), (52, 25))


def view(pl, x0, y0, x1, y1):
    """The dawn over rooftops and a bell tower, through the glass."""
    sx, sy = SUN_AT
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            t = (y - 2) / 23
            d = math.hypot((x - sx) * 0.8, y - sy)
            t += max(0.0, 1 - d / 16) * 0.22
            c = SKY[max(0, min(len(SKY) - 1, int(t * len(SKY))))]
            if d < 1.7:
                c = '#FFF6DC'
            elif d < 2.7:
                c = '#FFE7A6'
            pl.put(x, y, C(c))
    for (cx0, cx1, cy) in CLOUDS:
        for x in range(max(x0, cx0), min(x1, cx1) + 1):
            pl.put(x, cy, C('#E89A88' if cy > 8 else '#B87088'))
    for (bx0, bx1, top, kind) in TOWN:
        mid = (bx0 + bx1) / 2
        for x in range(max(x0, bx0), min(x1, bx1) + 1):
            right = x > mid
            if kind == 'gable':
                t = top + int(abs(x - mid) * 0.5)
                eave = top + 2
            else:
                t = top
                eave = top + (0 if kind == 'flat' else 1)
            for y in range(t, y1 + 1):
                if y <= eave:
                    c = '#CC7256' if right else '#83444E'
                else:
                    c = '#553048' if right else '#3C2440'
                pl.put(x, y, C(c))
        if kind == 'gable' and x0 <= bx1 - 2 <= x1:     # a chimney
            for y in (top - 1, top):
                pl.put(bx1 - 2, y, C('#83444E'))
        if kind == 'tower' and x0 <= bx0 and bx1 <= x1:
            pl.put(bx0 + 1, top - 1, C('#83444E'))
            pl.put(bx0 + 2, top - 1, C('#CC7256'))
            for (dx, c) in ((1, '#F2A664'), (2, '#FCC270')):
                pl.put(bx0 + dx, top + 3, C(c))
                pl.put(bx0 + dx, top + 4, C(c))
    for (wx, wy) in TOWN_LIGHTS:
        if x0 <= wx <= x1:
            pl.put(wx, wy, C('#FFD27A'))


def window(v):
    pl = v.base
    x0, y0, x1, y1 = WINDOW_ART if v.art else WINDOW_FACE
    view(pl, x0 + 1, y0 + 1, min(63, x1 - 1), y1 - 1)
    bars = ((x0 + x1) // 2, (x0 + x1) // 2 + 1) if v.art else ()
    for y in range(y0, y1 + 1):
        for x in range(x0, min(63, x1) + 1):
            if x in (x0, x1) or y in (y0, y1) or x in bars or y == 14:
                st = 5.4 if x == x0 or y == y1 or x == bars[-1:] else 3.6
                pl.put(x, y, M('walnut', st, 0.6))
    for x in range(x0 - (2 if v.art else 0), min(63, x1 + 2) + 1):
        if not v.free(x, y1 + 1):
            continue
        pl.put(x, y1 + 1, M('enamel', 6.4 if x > 44 else 5.4, 0.6))
        pl.put(x, y1 + 2, M('enamel', 2.4, 0.4))


def copper_pan(v):
    """A copper pan hung up by its long handle in the corner, open side to the room."""
    pl = v.base
    px, py = 4.5, 17.5
    for (x, y, st) in ((4, 0, 5.0), (5, 0, 6.0), (5, 1, 6.0)):
        pl.put(x, y, M('iron', st, 0.3))
    for y in range(2, 12):
        pl.put(4, y, M('brass', 2.4 if y != 3 else 0.0, 0.3))
        pl.put(5, y, M('brass', 4.6 if y != 3 else 0.0, 0.3))
    for x in (3, 4, 5, 6):
        pl.put(x, 11, M('brass', 2.4 if x < 5 else 4.6, 0.3))
    for y in range(11, 25):
        for x in range(0, 12):
            dx, dy = x - px, y - py
            d = math.hypot(dx, dy)
            if d > 6.4:
                continue
            if d > 5.3:                       # the rim
                st = 8.6 if dx > 1 and dy < 2 else 6.4 if dx > 0 or dy < -3 else 4.6
            elif d > 3.9:                     # the wall inside it, dark on the window's side
                st = 2.0 if dx - dy > -1 else 3.8
            else:                             # the bottom, bright where the dawn lies on it
                e = math.hypot(dx - 1.6, dy + 1.6)
                st = 7.4 if e < 0.9 else 5.8 if e < 2.2 else 4.6 if e < 4 else 3.8
            pl.put(x, y, M('copper', st, 0.4))


# ---- the stove

def stove(v):
    pl = v.base
    for x in range(64):
        under = 43 <= x <= 51 or 54 <= x <= 62 or abs(x - CX) in (15, 16, 17)     # shadows on it
        pl.put(x, STOVE_Y, M('enamel', 3.6 if under else 6.2, 0.5))
        pl.put(x, STOVE_Y + 1, M('cobalt', 4.6, 0.5))
        pl.put(x, STOVE_Y + 2, M('enamel', 1.8, 0.3))
    # the dark under the pot, where the flames show
    for y in range(53, STOVE_Y):
        for x in range(CX - 11, CX + 12):
            pl.put(x, y, M('cobalt', 0.4 if y < 55 else 1.0 if y < 57 else 1.6, 0.0))
    # the burner's head, its holes between studs of iron
    for x in range(CX - 11, CX + 12):
        pl.put(x, 60, M('iron', 3.0 if x % 2 else 1.6, 0.3))
    # the pan support: a bar with turned-up ends, on two legs
    for x in range(CX - 15, CX + 16):
        pl.put(x, 53, M('iron', 3.6, 0.3))
    for s in (-1, 1):
        pl.put(CX + 16 * s, 52, M('iron', 5.0, 0.3))
        pl.put(CX + 16 * s, 53, M('iron', 3.0, 0.3))
        for y in range(54, STOVE_Y):
            pl.put(CX + (15 + (y - 54) // 4) * s, y, M('iron', 3.4 if s > 0 else 2.6, 0.3))
            pl.put(CX + (14 + (y - 54) // 4) * s, y, M('iron', 1.6, 0.3))


# ---- the pot

def facet_step(f, i, w):
    """(ramp, step) of a pixel of the pot: facet f (0..3, left to right), the i'th of its w columns."""
    if f == 0:
        return 'alu', (3.4 if i == 0 else 2.0)
    if f == 1:
        third = i / max(1, w - 1)
        return 'alu', (5.6 if third < 0.36 else 4.2 if third < 0.7 else 2.4)
    if f == 2:
        if i == 0:
            return 'alu', 9.6
        third = i / max(1, w - 1)
        return 'alu', (8.6 if third < 0.45 else 6.6 if third < 0.8 else 4.4)
    if i == 0:
        return 'alu_dawn', 8.4
    return 'alu_dawn', (6.6 if i < w - 1 else 5.0)


def pot_rows():
    """{(x, y): (ramp, step)} for the pot's metal."""
    out = {}
    first = {}
    last = {}
    for y, (_, part) in ROWS.items():
        first.setdefault(part, y)
        last[part] = y
    for y, (hw, part) in ROWS.items():
        xs = [int(round(CX + hw * e)) for e in EDGES]
        t = (y - first[part]) / max(1, last[part] - first[part])
        for f in range(4):
            a, b = xs[f], xs[f + 1] - (0 if f == 3 else 1)
            w = b - a + 1
            for x in range(a, b + 1):
                ramp, st = facet_step(f, x - a, w)
                if part == 'lid':
                    st += 0.4 if f in (2, 3) else 0.8
                    if f == 1 and st < 4:
                        st = 4.0
                elif part == 'rim':
                    st = {0: 4.6, 1: 7.0, 2: 9.0, 3: 8.4}[f]
                elif part == 'top':
                    st -= 1.4 * t
                    if y == first[part]:
                        st -= 1.4            # the rim's shadow
                elif part == 'neck':
                    st = {0: 0.6, 1: 1.2, 2: 2.4, 3: 3.0}[f]
                elif part == 'collar':
                    st = {0: 4.0, 1: 6.4, 2: 9.0, 3: 8.0}[f]
                elif part == 'base':
                    st += 0.5 - (1.2 if f < 3 else 2.2) * t
                elif part == 'foot':
                    st = {0: 1.0, 1: 1.6, 2: 2.6, 3: 3.2}[f]
                out[(x, y)] = (ramp, st)
    return out


POT = pot_rows()


def knob(y):
    return {28: (-2, 2), 29: (-2, 2), 30: (-1, 1)}.get(y)


def pot(v):
    pl = v.base
    # the handle: out from the rim, then down, with the wall showing inside it
    for y, (a, b) in {34: (9, 17), 35: (7, 17), 36: (6, 16), 37: (6, 9), 38: (6, 9), 39: (6, 9), 40: (6, 9), 41: (7, 9),
                      42: (7, 10), 43: (7, 10), 44: (7, 10), 45: (8, 10), 46: (8, 10)}.items():
        for x in range(a, b + 1):
            st = 1.6
            if y == 34 or (y == 35 and x <= 8):
                st = 5.6 if x > 8 else 4.4
            elif x == b and y > 36:
                st = 4.2
            elif y == 36 or x == a:
                st = 0.6
            pl.put(x, y, M('bakelite', st, 0.0))
    for (x, y), (ramp, st) in POT.items():
        pl.put(x, y, M(ramp, st, 0.0))
    # the spout: a beak on the window's side, coffee-dark inside its lip
    for y, (a, b) in SPOUT.items():
        for x in range(a, b + 1):
            st = 8.0 if y == 33 or x == b else 6.2
            if x == a:
                st = 3.4
            elif x == a + 1:
                st = 5.0
            pl.put(x, y, M('alu_dawn', st, 0.0))
    for x in (38, 39, 40, 41):
        pl.put(x, 33, M('coffee', 2.0, 0.0))
    # the safety valve
    for (x, y, st) in ((20, 47, 5.4), (21, 47, 7.0), (20, 48, 3.0), (21, 48, 4.6)):
        pl.put(x, y, M('brass', st, 0.0))
    for y in (28, 29, 30):
        a, b = knob(y)
        for x in range(CX + a, CX + b + 1):
            st = 1.6
            if y == 28:
                st = 3.6 if x < CX + 1 else 6.6
            elif x == CX + b:
                st = 6.0
            pl.put(x, y, M('bakelite', st, 0.0))


# ---- the cups

def cup(v, cx, y_base):
    """A small white espresso cup with a cobalt band, on its saucer, lit from the window at the right."""
    pl = v.base
    for x in range(cx - 4, cx + 5):
        pl.put(x, y_base, M('ceramic', 4.0 if x < cx - 1 else 6.0 if x < cx + 2 else 7.6, 0.4))
    for i, hw in enumerate((3, 3, 3, 3, 3, 2)):
        y = y_base - 6 + i
        for x in range(cx - hw, cx + hw + 1):
            st = 3.8 if x == cx - hw else 5.0 if x < cx else 6.6 if x < cx + 2 else 8.6
            if i == 5:
                st -= 1.4
            p = M('ceramic', st, 0.4)
            if i == 0:
                p = M('ceramic', 6.6 if x < cx else 8.8, 0.4)
            elif i == 2:
                p = M('cobalt', 3.8 if x < cx else 5.4, 0.4)
            pl.put(x, y, p)
    for (x, y, st) in ((cx + 4, y_base - 5, 7.4), (cx + 5, y_base - 4, 7.4), (cx + 5, y_base - 3, 6.0),
                       (cx + 4, y_base - 2, 5.0)):
        pl.put(x, y, M('ceramic', st, 0.4))


# ---- what moves

FLAME = ('#1E44C8', '#2F74F4', '#66B8FF', '#C4F0FF')


def flame_frames():
    """The gas: a crown of pointed blue tongues round the burner, pale at the heart, their
    tips swaying; the two outer ones lean out and lick up past the foot of the pot."""
    out = []
    base = 59
    for k in range(N):
        d = {}
        for j, dx in enumerate((-8, -4, 0, 4, 8)):
            x0 = CX + dx
            h = 5.0 + 0.9 * wave(k, 3 + j % 2, j * 0.37) + 0.7 * wave(k, 5, j * 0.61)
            h = max(4, min(7, int(round(h))))
            sway = int(round(0.8 * wave(k, 2 + j % 3, j * 0.29)))
            for s in range(h):
                y = base - s
                x = x0 + (sway if s >= 3 else 0)
                if s < 3:
                    d[(x - 1, y)] = FLAME[1]
                    d[(x + 1, y)] = FLAME[1]
                    d[(x, y)] = FLAME[3] if s < 2 else FLAME[2]
                else:
                    d[(x, y)] = FLAME[2] if s == 3 else FLAME[1] if s == 4 else FLAME[0]
                    if s == 3 and h > 5:
                        d.setdefault((x0, y), FLAME[1])
        for s in (-1, 1):
            h = max(6, min(9, int(round(7.4 + 1.1 * wave(k, 3, 0.25 + 0.3 * s) + 0.8 * wave(k, 4, 0.1 - 0.2 * s)))))
            for i in range(h):
                x = CX + s * (11 + (1 if i > 1 else 0) + (1 if i > 4 else 0))
                y = base - i
                d[(x, y)] = FLAME[3] if i < 2 else FLAME[2] if i < 4 else FLAME[1] if i < 6 else FLAME[0]
                if i < 4:
                    d[(x - s, y)] = FLAME[1]
                if i < 3:
                    d[(x + s, y)] = FLAME[1]
        out.append(d)
    return out


def flicker(k):
    """The gas flame's brightness, in quarter steps."""
    return round(4 * (0.8 + 0.12 * wave(k, 3, 0.1) + 0.08 * wave(k, 5, 0.4))) / 4


# How the pot gurgles, frame by frame: the lid's lift, and the coffee at the spout.
LIFT = {6, 8, 10, 12}
WELL = {4: 1, 5: 2, 6: 3, 7: 2, 8: 4, 9: 3, 10: 4, 11: 2, 12: 3, 13: 1, 14: 1}


def gurgle(v, k):
    """The rattling lid and the coffee welling up at the spout in frame k."""
    d = {}
    if k in LIFT:
        # the lid's right side jumps a row, with coffee foam in the gap
        for (x, y), p in v.base.px.items():
            lid = 31 <= y <= 33 and (x, y) in POT and x < 36
            if x >= CX - 2 and (lid or (28 <= y <= 30 and x <= CX + 2)):
                d[(x, y - 1)] = v.colour(p, x, y, 0)
        for x in range(CX - 2, 36):
            d[(x, 33)] = '#C07636' if (x + k) % 5 == 0 else '#462111'
    w = WELL.get(k, 0)
    if w:
        for x in range(38, 42):
            d[(x, 33)] = '#743A16' if w < 3 else '#904C1E'
    if w >= 2:
        d[(39, 32)] = d[(40, 32)] = '#904C1E'
    if w >= 3:
        d[(38, 32)] = d[(41, 32)] = '#743A16'
        d[(40, 32)] = '#E2A85C'
        d[(40, 31)] = '#AA6028'
    if w >= 4:
        d[(39, 31)] = '#E2A85C'
        d[(41, 31)] = '#743A16'
        d[(40, 30)] = '#AA6028'
    return d


STEAM = ('#FFF4E8', '#D6C4BA', '#A48C86', '#745A5A')
PUFF = range(6, 20)          # the frames the steam shows in


def steam_point(art, i, k):
    """Where the steam is `i` pixels along its way in frame k: a wave that widens as it goes and
    whose bends travel with it. On the face it turns sideways under the date and drifts to the
    window; on the art version it rises past the glass."""
    if art:
        w = min(2.4, 0.3 * i) * math.sin(i * 0.5 - k * 0.45)
        return 43.3 - 0.22 * max(0, i - 4) + w, 31 - i
    if i < 2:
        return 43, 31 - i
    w = min(1.6, 0.3 * i) * math.sin(i * 0.64 - k * 0.5)
    x = 42.6 + 0.86 * i
    return x, 29.0 - 0.09 * i - 0.2 * max(0, i - 11) + w


def steam_frames(v):
    """One curl of steam out of the spout, pale at its heart, fading at both ends and as it goes."""
    way, length = (27, 14) if v.art else (22, 13)
    out = [dict() for _ in range(N)]
    for k in PUFF:
        u = (k - PUFF[0]) / (len(PUFF) - 1)
        head = 2 + u * (way + length * 0.25)
        tail = head - min(length, 2 + u * length * 2)
        line = {}
        for j in range(4 * way + 1):
            i = j / 4
            if not tail <= i <= head:
                continue
            x, y = steam_point(v.art, i, k)
            x, y = int(round(x)), int(round(y))
            if not v.art and x <= 54 and y < 26:
                y = 26
            s = (head - i) / max(1.0, head - tail)
            q = 1 if s < 0.15 else 0 if s < 0.6 else 1 if s < 0.8 else 2
            q = min(3, q + (1 if u > 0.75 else 0) + (1 if u > 0.9 else 0))
            line.setdefault((x, y), (q, s))
        for (x, y), (q, s) in line.items():
            out[k][(x, y)] = STEAM[q]
        for (x, y), (q, s) in line.items():
            if 0.1 < s < 0.8 and u > 0.15:       # its soft under side
                side = (x + 1, y) if v.art else (x, y + 1)
                out[k].setdefault(side, STEAM[min(3, q + (1 if 0.25 < s < 0.55 else 2))])
    return out


def birds():
    """Two birds wheeling over the roofs, a slow flap each."""
    out = []
    for k in range(N):
        d = {}
        for (cx, cy, ph, big) in ((21, 18, 0.0, True), (28, 18, 0.35, False)):
            x = int(round(cx + wave(k, 1, ph)))
            y = int(round(cy + 0.8 * wave(k, 1, ph + 0.25)))
            up = wave(k, 4, ph) > 0
            if big:
                shape = ((-2, -1), (-1, 0), (0, 1), (1, 0), (2, -1)) if up else ((-2, 0), (-1, 0), (0, 1), (1, 0), (2, 0))
            else:
                shape = ((-1, 0), (0, 1), (1, 0)) if up else ((-1, 1), (0, 0), (1, 1))
            for (dx, dy) in shape:
                d[(x + dx, y + dy)] = '#2A1A34'
        out.append(d)
    return out


def paint(v):
    tiles(v)
    window(v)
    copper_pan(v)
    stove(v)
    pot(v)
    cup(v, 47, STOVE_Y - 1)
    cup(v, 58, STOVE_Y - 1)
    px = dict(v.base.px)

    def patch(x, y, k):
        p = px.get((x, y))
        if not p or p[:2] not in (('m', 'terracotta'), ('m', 'cobalt')) or y >= STOVE_Y:
            return 0.0
        return dawn_patch(x, y) * (0.86 + 0.07 * round(2 * wave(k, 1)))
    v.tints.append((patch, '#7C4820'))

    def gas(x, y, k):
        p = px.get((x, y))
        if not p or p[0] != 'm' or y < 48:
            return 0.0
        if (x, y) in POT and p[1] == 'alu':
            return {48: 0.15, 49: 0.3, 50: 0.55, 51: 0.8, 52: 0.9}.get(y, 0.0) * flicker(k)
        if (x, y) in POT and p[1] == 'alu_dawn':
            return {51: 0.3, 52: 0.6}.get(y, 0.0) * flicker(k)
        if p[1] in ('enamel', 'iron') and y >= 53:
            near = max(0.0, 1 - abs(x - CX) / 20)
            return round(near * 4) / 4 * (0.6 if p[1] == 'enamel' else 0.25) * flicker(k)
        return 0.0
    v.tints.append((gas, '#1848C0'))
    v.lights.append(ck.window_glow(62, 24, 30, 1.6))

    v.anim('flame', flame_frames(), lit=False)
    if v.art:
        v.anim('birds', birds(), lit=False)
    v.anim('brew', [{**steam, **gurgle(v, k)} for k, steam in enumerate(steam_frames(v))], lit=False)


if __name__ == '__main__':
    ck.build(SLUG, paint, META, n=N, speed_ms=150, background=BG)
