"""stilt-town: Town on Stilts, the twelfth of Alaska. Late on a midsummer evening, an invented town of old painted houses on
tall timber stilts, close along both banks of a narrow tidal creek. A plank walk with a rail runs past their doors, boxes
of pink and orange flowers hang under the windows, and a dark, wet hillside of spruce stands right behind, with mist
lying in it. Salmon rest in the clear green water.

The story, once a loop: the creek slides by. The blue house's door opens, and someone in a yellow raincoat comes out along
the porch with a red watering can and waters the long flower box on the rail. Drops run through it and fall into the
creek, their rings spread, and the salmon dart apart. The gardener looks down at them, smiles and waves, and goes in
again. The door shuts, the window beside it warms and fades, and the salmon have drifted back as the loop joins.

How it is drawn. A House is a gable front seen straight on, with its side and one roof slope running back towards the
vanishing point at the creek's bend, so the two rows close in on the water. The low sun is at the left: it lies along the
left of every front, and on the creek side of the right-hand row. Every post, jamb and corner board stops at the handrail
or starts from it, so that nothing crosses. On the face the near gables and the hill keep to the side columns, and the rest
of the town lies under row 28.

How it is kept calm. The creek and the mist change on even frames only. A reflection is what stands over the water's edge
in that column, shortened and softened, and it slides by whole pixels in pairs of rows. Each pose of the gardener lasts
three frames or more."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alaska_kit as ak  # noqa: E402
from alaska_kit import N, mix, noise, tone, vnoise  # noqa: E402

SLUG = 'stilt-town'
META = {"title": "Town on Stilts", "category": "everyday",
        "description": "Painted houses stand on stilts along a narrow salmon creek, and someone in a yellow raincoat waters "
                       "the porch flowers. #alaska #salmon #pixelart"}

ak.register_ramps({name: ak.make_ramp(keys) for name, keys in {
    'ak_stilt_red':     ['#34101E', '#74202A', '#B83A30', '#E06C48', '#FFC08C'],
    'ak_stilt_green':   ['#14343C', '#2A6660', '#4C9C86', '#8CCCA4', '#E2F0C0'],
    'ak_stilt_mustard': ['#4A2A20', '#8E5A20', '#D09428', '#F4C450', '#FFEEA8'],
    'ak_stilt_blue':    ['#1C2C50', '#34608C', '#5C9CC0', '#9CCCD8', '#EAF0D4'],
    'ak_stilt_white':   ['#4C4C6C', '#8C88A0', '#CCC0B8', '#F6E6C8', '#FFFAE4'],
    'ak_stilt_roof':    ['#1E1C2E', '#3A3446', '#5C5260', '#8C7C78', '#D4B898'],
    'ak_stilt_creek':   ['#0E2C30', '#1E5048', '#4A8064', '#98AC6C', '#F2DC98']}.items()})

VX = 31
EYE = {True: 34, False: 38}
DARK = '#16202C'


class House:
    """front: first and last column, rows of the eave and of the ridge's end, row of its floor; back: how far towards
    the vanishing point its side runs, 0..1."""
    def __init__(self, paint, x0, x1, eave, peak, floor, back, sun=0.0, px=None, far=0.0, roof='ak_stilt_roof'):
        self.ramp, self.x0, self.x1, self.eave, self.peak, self.floor = 'ak_stilt_' + paint, x0, x1, eave, peak, floor
        self.back, self.sun, self.px, self.far, self.roof = back, sun, (x0 + x1) / 2 if px is None else px, far, roof


HOUSES = {
    True: [House('white', 12, 20, 14, 6, 24, 0.12, far=0.12), House('red', 35, 43, 16, 8, 24, 0.14, far=0.14),
           House('white', 22, 26, 30, 25, 36, 0.2, far=0.08), House('red', 33, 37, 30, 25, 36, 0.2, far=0.08),
           House('green', 13, 20, 27, 18, 42, 0.28, far=0.03), House('mustard', 36, 44, 26, 17, 42, 0.2, far=0.02),
           House('red', -5, 9, 24, 12, 42, 0.2, px=2), House('blue', 45, 69, 22, 9, 42, 0.1, px=57)],
    False: [House('white', 22, 26, 34, 29, 39, 0.2, far=0.08), House('red', 33, 37, 34, 29, 39, 0.2, far=0.08),
            House('green', 13, 20, 33, 26, 45, 0.28, far=0.03), House('mustard', 36, 44, 33, 26, 45, 0.2, far=0.02),
            House('red', -5, 9, 27, 16, 45, 0.2, px=2), House('blue', 45, 71, 29, 16, 45, 0.1, px=58)]}


def fill(f, pts, colour):
    for p in ak.polygon([(x + 0.01, y + 0.01) for x, y in pts]):
        if p in f:
            f[p] = colour(*p) if callable(colour) else colour


def house(f, h, art):
    """Its side along the creek, its roof's near slope, then its gable front with pale boards under a dark roof edge."""
    eye, left = EYE[art], h.x0 < VX
    haze = '#B8C0A8'

    def to(x, y, t=h.back):
        return x + (VX - x) * t, y + (eye - y) * t

    def c(ramp, s):
        return ak.hazed(tone(ramp, s), h.far, haze)
    near = h.x1 + 0.5 if left else h.x0 - 0.5               # the corner of the front on the creek's side
    out = 1 if left else -1
    small = h.x1 - h.x0 < 9
    lit = 3.4 if left else 7.4                              # the sun is low at the left: right-hand sides face it
    over, drop = near + out * (1 if small else 2), h.eave + (1 if small else 2)
    fill(f, [(h.px, h.peak - 0.5), (h.px, drop), (over, drop), to(over, drop), to(h.px, h.peak - 0.5)],
         lambda x, y: c(h.roof, (3.0 if left else 6.2) + 0.8 * ((y + x // 2) % 2) + 0.8 * (vnoise(x, y, 3, 8) - 0.5)))
    fill(f, [(near, drop), (near, h.floor + 2), to(near, h.floor + 2), to(near, drop)],
         lambda x, y: c(h.ramp, lit - 0.7 * ((y - h.eave) % 3 == 0)))
    slope = abs((h.eave - h.peak) / (near - h.px))
    cap = max(1, round(slope))
    pale = 1 if small else 2
    for x in range(max(0, h.x0 - (not small)), min(N, h.x1 + 1 + (not small))):
        top = round(h.peak + max(0.45, abs(x - h.px)) * slope)
        for y in range(top, h.floor + 1):
            j = y - top
            if j < cap:
                v = c(h.roof, 8.0 if x < h.px else 3.0)
            elif j < cap + pale:
                v = c('ak_stilt_white', (9.4 if x <= h.px else 6.8) - 0.8 * (j > cap))
            elif not h.x0 <= x <= h.x1:
                continue
            else:
                warm = 7.2 - 1.8 * (x - max(0, h.x0)) / (min(63, h.x1) - max(0, h.x0))
                v = c(h.ramp, warm - 0.75 * ((y - h.eave) % 3 == 0) - 1.6 * (j == cap + pale))
                v = mix(v, '#FFDC90', max(0, 0.20 - 0.012 * (x - max(0, h.x0))))
            f[(x, y)] = v
    if not small:
        x = h.x1 if left else h.x0
        for y in range(h.eave + 3, h.floor - 2):            # a pale corner board, down to the handrail
            f[(x, y)] = c('ak_stilt_white', 7.4 if left else 9)


def pane(f, x, y, w, hgt, glow=False, far=0.0, flowers=False, jambs=True):
    """An upright window of two panes, w columns each, with a pale bar between, a head, a sill and (with room) jambs."""
    trim = 'ak_stilt_white'
    for i in range(2 * w + 1):
        for j in range(hgt):
            c = tone(trim, 8.6) if i == w else \
                mix('#FFE08C', '#F0A048', j / max(1, hgt - 1)) if glow else tone('ak_blue', 5.0 - 2.4 * j / hgt - 1.2 * (i > w))
            f[(x + i, y + j)] = ak.hazed(c, far, '#B8C0A8')
    for i in range(-jambs, 2 * w + 1 + jambs):
        f[(x + i, y - 1)] = tone(trim, 8.8)
        f[(x + i, y + hgt)] = tone(trim, 7.2)
    for j in range(hgt if jambs else 0):
        f[(x - 1, y + j)] = tone(trim, 8.8)
        f[(x + 2 * w + 1, y + j)] = tone(trim, 7.0)
    if flowers:
        box(f, x - 1, y + hgt + 1, 2 * w + 3)


PETALS = ['#F0609C', '#FFA040', '#FF8CB8', '#F4743C', '#FFC860']


def box(f, x, y, w, deep=1):
    """A window box: two rows of flowers, pink and orange, over a dark wooden trough."""
    for i in range(w):
        for j in range(2):
            n = noise(x + i, y + j, 4)
            f[(x + i, y - 1 + j)] = PETALS[int(n * 4.99)] if (i + j) % 3 or n > 0.6 else tone('ak_grass', 4.6)
        for j in range(deep):
            f[(x + i, y + 1 + j)] = tone('ak_wood', 5.0 - 1.6 * j)


# ---- the hillside

SKY = {True: [(0, '#CCC6D0'), (7, '#E8D2BA'), (14, '#FAD69C'), (22, '#FFC978'), (63, '#FFC070')],
       False: ak.SKIES['evening gold']}


def hill(f, top, base, seed, tones, far, gap=4, low=6, high=10, tiers=5):
    """Spruce standing in tiers from the crest top(x) down to row `base`, the farthest first."""
    for x in range(N):
        for y in range(max(0, round(top(x))), base + 1):
            f[(x, y)] = ak.hazed(tone('ak_spruce', tones[0]), far, '#A4B8B0')
    for i in range(tiers):
        u = i / max(1, tiers - 1)
        x = -2 + (i * 3) % gap
        while x < N + 2:
            foot = top(min(63, max(0, x))) + 3 + i * low * 0.8
            if foot <= base + high * 0.6:
                h = low + (high - low) * noise(x, i, seed)
                px = ak.spruce(x, round(foot), round(h), tones=(tones[0] + 0.4 * u, tones[1] - 0.9 * u),
                               far=far * (1 - 0.6 * u), haze='#A4B8B0', seed=i + x)
                ak.lay(f, px)
            x += max(2, round(gap * (0.7 + 0.6 * noise(x, i, seed + 2))))


def behind(art):
    f = ak.ground(SKY[art])
    eye = EYE[art]
    if art:
        hill(f, lambda x: 20 + 0.10 * abs(x - 29) + 2 * vnoise(x, 1, 6, 3), eye + 3, 3, (3.2, 6), 0.42, 3, 4, 6, 3)
        hill(f, lambda x: 2 + 0.75 * max(0, x - 5), eye + 2, 7, (1.0, 4.6), 0.14, 4, 7, 11, 6)
        hill(f, lambda x: 1 + 0.95 * max(0, 54 - x), eye + 2, 12, (1.4, 7.0), 0.12, 4, 7, 11, 6)
    else:
        hill(f, lambda x: 31 + 2 * vnoise(x, 1, 6, 3), eye + 3, 3, (3.2, 6), 0.42, 3, 4, 6, 2)
        hill(f, lambda x: 9 + 2.4 * max(0, x - 4), eye + 2, 7, (1.0, 4.6), 0.14, 4, 6, 9, 6)
        hill(f, lambda x: 8 + 2.4 * max(0, 59 - x), eye + 2, 12, (1.4, 7.0), 0.12, 4, 6, 9, 6)
    for x in range(N):                                      # under the town the hill's foot lies in shade
        for y in range(eye + 1, N):
            f[(x, y)] = mix(f[(x, y)] if y < eye + 3 else DARK, DARK, 0.6)
    return f


# ---- the banks: the water's edge in each column, the decks, the walk and the stilts under them

# (column, row of the walk's top, row of the water's edge) along each bank, near to far
BANK = {True: ([(0, 43, 51), (18, 43, 51), (22, 39, 45), (28, 37, 40), (30, 37, 39)], [(63, 43, 51), (37, 43, 51), (36, 40, 46), (33, 37, 40), (31, 37, 39)]),
        False: ([(0, 46, 54), (18, 46, 54), (22, 42, 48), (28, 40, 43), (30, 40, 42)], [(63, 46, 54), (37, 46, 54), (36, 43, 49), (33, 40, 43), (31, 40, 42)])}
GAP = (28, 33)                          # between these columns the creek runs on round its bend


def along(x, art, what):
    pts = BANK[art][0 if x <= 31 else 1]
    for a, b in zip(pts, pts[1:]):
        if min(a[0], b[0]) <= x <= max(a[0], b[0]):
            return a[what] + (b[what] - a[what]) * (x - a[0]) / (b[0] - a[0])
    return pts[-1][what]


def edge(x, art):
    return round(along(x, art, 2))


def decks(f, art):
    for x in range(N):
        y, w = round(along(x, art, 1)), edge(x, art)
        if GAP[0] < x < GAP[1]:                             # a low green bank where the creek bends out of sight
            for j in range(y - 2, w):
                f[(x, j)] = mix(tone('ak_spruce', 2.6), '#A4B8B0', 0.2) if j < w - 1 else tone('ak_grass', 5.2 + 1.5 * vnoise(x, 1, 2, 3))
            continue
        for j in range(y, w):                               # the shade under the town, and wet stones
            f[(x, j)] = mix(DARK, tone('ak_spruce', 2.2), 0.5 * vnoise(x, j, 3, 5))
            if j >= w - 2:
                f[(x, j)] = tone('ak_rock', 1.4 + 3.4 * vnoise(x, j, 2.2, 9))
    for x0 in (1, 7, 12, 17, 21, 24, 27, 34, 36, 38, 45, 52, 59):
        near = x0 < 18 or x0 > 37
        y, w = round(along(x0, art, 1)), edge(x0, art)
        for j in range(y, w + (1 if near else 0)):
            f[(x0, j)] = tone('ak_wood', 7.4 if near else 5.4)
            if near:
                f[(x0 + 1, j)] = tone('ak_wood', 3.2)
    for x0, x1 in ((3, 6), (47, 51)):                       # one slanting brace on each side
        y = round(along(x0, art, 1))
        for p in ak.line(x0, y + 7, x1, y + 3):
            f[p] = tone('ak_wood', 4.6)
    for x in range(N):
        y = round(along(x, art, 1))
        if GAP[0] < x < GAP[1]:
            continue
        near = x <= 18 or x >= 37
        f[(x, y)] = tone('ak_wood', 9.0 - 1.3 * (x % 4 == 0))
        f[(x, y + 1)] = tone('ak_wood', 6.4 if near else 3.6)
        if near:
            f[(x, y + 2)] = tone('ak_wood', 2.4)


POSTS = (0, 6, 12, 18, 37, 42, 49, 56, 62)          # clear of the doorposts and corner boards behind them


def rails(f, art):
    """One handrail on plain posts along each walk: it caps the posts, so nothing crosses."""
    for x in [*range(0, GAP[0] + 1), *range(GAP[1], N)]:
        y = round(along(x, art, 1))
        near = x <= 18 or x >= 37
        high = 4 if near else 3 if abs(31 - x) > 5 else 2
        f[(x, y - high)] = tone('ak_stilt_white', 9.4) if near else tone('ak_wood', 8.2)
        if near and x in POSTS or not near and x % 3 == 0:
            for j in range(1, high):
                f[(x, y - j)] = tone('ak_stilt_white', 7.8) if near else tone('ak_wood', 5.6)


# ---- what makes them homes: doors, windows, flowers, a stovepipe

DOOR = (53, 60)


def fittings(f, art):
    d = 0 if art else 3
    # the blue house: a window in the gable, a small roof over the door on one slanting bracket, a window by it
    pane(f, 54 + (not art) * 2, 15 + (not art) * 6, 2 if art else 1, 5 if art else 4, flowers=art)
    for j, (a, b, v) in enumerate(((53, 60, 7.6), (52, 61, 6.4), (51, 62, 4.6))):
        for x in range(a, b + 1):
            f[(x, 25 + d + j)] = tone('ak_stilt_roof', v - 0.8 * (x % 3 == 0))
    for x in range(51, 63):
        f[(x, 28 + d)] = mix(f[(x, 28 + d)], '#1E2848', 0.4)
    for i in range(3):
        f[(61 + (i == 0), 28 + d + i)] = tone('ak_stilt_white', 8)
    door(f, art, 0)
    pane(f, 46, 31 + d, 2, 6)
    # the red house: a lamp is lit on its ground floor, over a box of flowers
    pane(f, 1, 29 + d, 2, 5, glow=True, flowers=True)
    if art:
        pane(f, 1, 19, 1, 4)
    else:
        pane(f, 1, 23, 1, 3)
    # the small houses
    for x, y, h, glow in (((15, 12, 4, 0), (16, 29, 4, 1), (38, 15, 3, 1), (38, 27, 4, 0)) if art else
                          ((16, 33, 4, 1), (38, 33, 4, 0))):
        pane(f, x, y, 1, h, glow=glow, far=0.04, jambs=False)
        box(f, x - 1, y + h + 1, 5)
    for x, y in ((23, 31), (34, 31)):
        for j in range(3):
            f[(x, y + d + j)] = mix('#FFD880', '#E89848', j / 2) if x == 23 else tone('ak_blue', 3.4)
            f[(x + 1, y + d + j)] = mix('#FFD880', '#E89848', j / 2) if x == 23 else tone('ak_blue', 2.4)


def door(f, art, how):
    """The blue house's door: 0 shut, 1 open on a lamplit hall."""
    top, foot = 28 + (not art) * 3, 42 + (not art) * 3
    for x in range(DOOR[0], DOOR[1] + 1):
        for y in range(top, foot + 1):
            if x in DOOR and y > foot - 3:                  # the pale jambs stop at the handrail too
                c = tone('ak_stilt_blue', 5.4)
            elif x in DOOR or y == top:
                c = tone('ak_stilt_white', 8.6)
            elif how:
                c = mix('#FFE8A0', '#E8964C', (y - top) / 14) if x < DOOR[1] - 2 else tone('ak_red', 2.4)
            else:
                c = tone('ak_red', 4.4 - 0.9 * (x % 2) - 0.8 * (y == top + 1))
                if y - top in (3, 4, 5) and 1 < x - DOOR[0] < 6:
                    c = '#F8C068' if x - DOOR[0] < 4 else '#E09850'
            f[(x, y)] = c
    if not how:
        f[(DOOR[0] + 2, top + 8)] = '#FFE080'


_BACK, _MIST = {}, {}


def town(art):
    f = behind(art)
    for h in HOUSES[art]:
        house(f, h, art)
    decks(f, art)
    fittings(f, art)
    rails(f, art)
    return f


# ---- mist on the hillside: a wisp that lies between the trees, its thick parts moving once round in a loop

def wisp(art):
    """{(x, y): strength}: two long soft banks, where nothing near stands."""
    bare, full, out = behind(art), _BACK[art], {}
    for x in range(N):
        for y in range(N):
            if bare[(x, y)] != full[(x, y)] or not art and ak.near_calm(x, y):
                continue
            for cx, cy, wide, deep, a in (((27, 19, 17, 3.0, 0.75), (43, 5, 15, 2.2, 0.5), (6, 8, 9, 2.0, 0.45)) if art else
                                          ((30, 33, 15, 2.2, 0.7), (2, 14, 8, 2.0, 0.45), (62, 13, 6, 1.8, 0.45))):
                r = ((x - cx) / wide) ** 2 + ((y - cy - 1.5 * math.sin(x / 5.0)) / deep) ** 2
                if r < 1:
                    out[(x, y)] = max(out.get((x, y), 0), a * (1 - r) ** 0.8)
    return out


def mist(f, k, thick):
    for (x, y), a in thick.items():
        turn = k / ak.FRAMES - x / 30.0 + y / 24.0
        f[(x, y)] = mix(f[(x, y)], '#E4E0D8', a * (0.8 + 0.2 * math.sin(2 * math.pi * turn)))


# ---- the creek

RINGS = [(22, 34), (26, 35), (30, 34)]              # (first frame, column) of each drop that meets the creek
LANDS = {True: 53, False: 55}


def channel(x, y, art):
    """The open creek between the two walks: what stands on each side, and down the middle, winding, bars of gold sky."""
    eye, w, pair = EYE[art], LANDS[art] - 2, y // 2
    if y > w:                                               # in front of the town: clear green water and a few bars of sky
        at, wide = 28 + 16 * (noise(pair, 3, 5) - 0.5), 5 + 7 * noise(pair, 6, 5)
        near = abs(x - at) - wide
        if near < -2 and pair % 2 == 0 and y > LANDS[art] + 3:          # clear of where the drops make their rings
            return '#FFE2A0'
        plain = ('#68AE9E', '#58A094', '#74B4A0')[pair % 3]
        return '#A4CCB0' if near < 0 and y > LANDS[art] + 1 else plain
    t = min(1.0, (y - eye - 4) / (w - eye - 4))
    a, b = 28 - 10 * t, 33 + 4 * t
    u = (x - a) / (b - a)
    mid = 0.5 + 0.13 * math.sin((y - eye) / 3.4) + 0.16 * (noise(pair, 3, 5) - 0.5)
    far = abs(u - mid)
    gold = 0.19 if pair % 2 else 0.07                       # bars of unlike length, a pair of rows each
    if far < gold:
        return '#FFE2A0'
    if far < gold + 0.07:
        return '#B4D0AC'
    if far < 0.34:
        return '#6CB0A0'
    if u < mid:
        return '#1A4A4C' if u < 0.08 else '#C8C8B0' if y < eye + 8 else '#3F9484' if u < 0.26 else '#286C68'
    return '#1A4A4C' if u > 0.95 else '#A85848' if y < eye + 8 else ('#C89A40' if pair % 3 else '#7CA070') if u > 0.78 else '#286C68'


def water(f, k, art):
    """What stands over the water's edge, upside down, shortened and softened, in pairs of rows that slide by whole
    pixels; over it the creek's own green and gold, in slow bars that run towards us."""
    eye, soft = EYE[art], {}
    src = {p: c if c == f[p] else mix(c, f[p], 0.6) for p, c in _BACK[art].items()}      # the gardener's is fainter
    edges = [edge(x, art) for x in range(N)]

    def at(x, y):
        x = min(N - 1, max(0, x))
        spill = (0, 0) if y < LANDS[art] - 1 else (12 * noise(y // 2, 5, 2), 10 * noise(y // 2, 8, 3))
        if 18 - spill[0] < x < 37 + spill[1]:               # the open creek runs out among the houses' colours
            return channel(x, y, art)
        up = round(edges[x] - 1 - max(0, y - edges[x]) / 0.34)
        if (x, up) not in soft:
            near = [ak.rgb(src[(min(N - 1, max(0, x + i)), up + j)]) for i in (-1, 0, 1) for j in (-1, 0, 1)
                    if up + j < edges[x]]
            soft[(x, up)] = ak.hexc(tuple(round(sum(c[i] for c in near) / len(near)) for i in range(3)))
        return soft[(x, up)]
    for x in range(N):
        for y in range(edges[x], N):
            j, pair = y - edges[x], y // 2
            u = (y - eye) / (N - eye)
            turn = 2 * math.pi * (pair / 3.6 - 2 * k / ak.FRAMES)
            dx = round((0.3 + 1.3 * u) * min(1, j / 3) * math.sin(turn))
            c = at(x + dx, y)
            c = mix(c, '#2C8880', (0.08 if 18 < x < 37 else 0.15) + 0.10 * u)
            bar = math.sin(2 * math.pi * (pair / 4.0 + 1.2 * vnoise(x, pair, (14, 3), 7) - 3 * k / ak.FRAMES))
            f[(x, y)] = mix(c, '#FFE6A8' if bar > 0 else '#12505C', 0.18 * abs(bar) * u)


FISH = ["t..rrrr.",
        ".ttRRRRg",
        "t......."]
SLIM = ["t.rrr.",
        ".tRRRg"]
# rest column and row under the near edge, which way it faces, its red or dark dress, how far it darts
SALMON = [(FISH, 18, 5, -1, 0, 6), (FISH, 28, 8, 1, 0, 5), (SLIM, 25, 2, -1, 1, 5), (SLIM, 34, 5, 1, 1, 6), (SLIM, 20, 9, -1, 1, 4)]


def salmon(f, k, art):
    top = 51 if art else 54
    for i, (rows, x, y, way, dark, far) in enumerate(SALMON):
        if k < 22:
            go = 0
        elif k < 26:
            go = (2 * far // 5, 4 * far // 5)[(k - 22) // 2]
        else:                                               # from frame 30 they drift back, tail first, a pixel at a time
            go = min(far, max(0, far - (k - 30 + i % 2 * 2) // 2))
        px = ak.sprite(rows, {ch: ch for ch in 'trRg'})
        wide = len(rows[0])
        if way < 0:
            px = ak.mirror(px, wide)
        tones = {'t': '#7C3A34', 'r': '#9C4034', 'R': '#CC5440', 'g': '#24403C'} if not dark else \
                {'t': '#1E4844', 'r': '#1E4844', 'R': '#2C5C50', 'g': '#143434'}
        for (a, b), ch in px.items():
            p = (x + a + way * go, top + y + b - (2 if not art else 0) * (y > 6))
            if p in f and p[1] >= edge(p[0], art):
                f[p] = mix(f[p], tones[ch], 0.7)


def rings(f, k, art):
    """Each drop's ring: a thin pale ellipse that widens for ten frames and fades."""
    for first, cx in RINGS:
        age = (k - first) // 2
        if 0 <= age < 5:
            wide, deep = (1, 3, 5, 7, 9)[age], (0, 1, 1, 2, 2)[age]
            ring = {(round(cx + wide * math.cos(a / 32 * math.pi)), round(LANDS[art] + deep * math.sin(a / 32 * math.pi))) for a in range(64)}
            for p in ring:
                if p in f and p[1] >= edge(p[0], art):
                    f[p] = mix(f[p], '#FFFDEC', (0.85, 0.8, 0.66, 0.48, 0.28)[age])


# ---- the gardener. h hair, S skin, s its shade, e eye, m mouth, Y coat, y its shade, B boots, c can, C its light, d its shade

CAST = {'h': '#6A3424', 'H': '#A05C34', 'o': '#C87818', 'S': '#FAC89C', 's': '#E09C74', 'e': '#1C1420', 'm': '#C05C4C', 'Y': '#FFD638', 'y': '#E8A020',
        'B': '#2C6454', 'c': '#E04030', 'C': '#FF8460', 'd': '#9C2028', 'w': '#E8F8F4'}
BODY = ["..hhhhh.",
        ".hhHhhhh",
        ".hSSSShh",
        ".SeSSeSh",
        ".SSSSSSh",
        ".SSmmSSh",
        ".sSSSSsh",
        "..oYYYo.",
        ".YYYYYyy",
        ".YYoYYyy",
        ".YYYYYyy",
        ".YYoYYyy",
        ".YYYYYyy",
        "..BB.BB.",
        "..BB.BB."]
GLAD = BODY[:5] + [".SmSSmSh", ".sSmmSsh"] + BODY[7:]
CAN = ["...dd.",
       "c.cCcc",
       ".ccCcc",
       "..cccd"]
POUR = ["....dd.",
        "...cCcd",
        "..cCccc",
        ".cccccd",
        "cc..dd.",
        "w......"]
WAVE = {0: [(0, 9, 'Y'), (0, 8, 'Y'), (-1, 8, 'Y'), (-1, 7, 'Y'), (-2, 7, 'Y'), (-1, 6, 'Y'), (-2, 6, 'Y'),
            (-1, 5, 'S'), (-2, 5, 'S'), (-1, 4, 'S'), (-2, 4, 'S')],
        1: [(0, 9, 'Y'), (0, 8, 'Y'), (-1, 8, 'Y'), (-1, 7, 'Y'), (-2, 7, 'Y'), (-2, 6, 'Y'), (-3, 6, 'Y'),
            (-3, 5, 'S'), (-4, 5, 'S'), (-3, 4, 'S'), (-4, 4, 'S')]}


def person(f, worth, k, art):
    """Each pose: where the body stands, its face, and what its hands do. The can is in one hand all the while."""
    if not 4 <= k < 41:
        return
    floor = 42 + (not art) * 3
    top = floor - 14
    x = 53 if k < 7 or k >= 38 else 48 if k < 10 or k >= 35 else 43
    body = ak.sprite(GLAD if 22 <= k < 38 else BODY, {ch: ch for ch in CAST})
    px = ak.moved(ak.mirror(body, 8) if k >= 35 else body, x, top)
    hands = {}
    if k < 14:
        hands = ak.sprite(CAN, {ch: ch for ch in CAST}, x - 5, top + 7)
        hands[(x, top + 7)] = 'S'
    elif k < 22:
        hands = ak.sprite(POUR, {ch: ch for ch in CAST}, x - 6, top + 4)
        hands[(x, top + 7)] = hands[(x + 1, top + 8)] = 'Y'
        hands[(x, top + 5)] = hands[(x, top + 6)] = 'S'
    else:
        hands = ak.moved(ak.mirror(ak.sprite(CAN, {ch: ch for ch in CAST}), 6), x + 7, top + 7)
        hands[(x + 7, top + 7)] = 'S'
        if 26 <= k < 35:
            hands.update({(x + i, top + j): ch for i, j, ch in WAVE[29 <= k < 32]})
    whole = ak.outlined({**px, **hands})
    for p, ch in whole.items():
        if p not in f or p[1] > floor:
            continue
        if k < 7 or k >= 38:                                # in the doorway the frame hides what is beside it
            if not DOOR[0] < p[0] < DOOR[1] or p[1] < floor - 13:
                continue
        f[p] = CAST.get(ch, ch)
        worth[p] = ak.EYES if ch in 'em' else ak.HEAD


def flowers(f, art):
    """The long box on the end of the rail, and the drops that run through it into the creek."""
    y = 39 + (not art) * 3
    box(f, 34, y - 1, 8, deep=2)


def front_rail(f, art):
    back = _BACK[art]
    y = 43 + (not art) * 3
    for x in range(37, N):
        for j in range(1, 5):
            if j == 4 or x in POSTS:
                f[(x, y - j)] = back[(x, y - j)]


def drops(f, k, art):
    d = 3 if not art else 0
    if 15 <= k < 22:                                        # from the can into the flowers
        for j in range(2):
            p = (37, 37 + d + j)
            f[p] = '#D8F4F4'
    for first, x in RINGS:
        t = (k - (first - 6)) // 2
        if 0 <= t < 3:
            f[(x, (42, 45, 49)[t] + d)] = '#E4F8F4'
            f[(x, (42, 45, 49)[t] + 1 + d)] = '#A8D8DC'


def frame(k, art):
    if art not in _BACK:
        _BACK[art] = town(art)
        _MIST[art] = wisp(art)
    f, worth, pose = dict(_BACK[art]), {}, ak.even(k)
    mist(f, pose, _MIST[art])
    if 3 <= k < 41:
        door(f, art, 1)
    if 41 <= k < 47:
        y, warm = 31 + (not art) * 3, (0.5, 1, 1, 1, 0.66, 0.33)[k - 41]
        for x in (46, 47, 49, 50):
            for j in range(6):
                f[(x, y + j)] = mix(f[(x, y + j)], mix('#FFE08C', '#F0A048', j / 5), warm)
    person(f, worth, k, art)
    front_rail(f, art)
    flowers(f, art)
    g = dict(f)
    water(g, pose, art)
    salmon(g, pose, art)
    rings(g, pose, art)
    drops(g, k, art)
    return g, worth

KEYS = [0, 5, 11, 18, 23, 30, 36, 43]

if __name__ == '__main__':
    problems, code = ak.build(SLUG, frame, META, text='dark')
    ak.review(SLUG, KEYS)
    ak.finish(problems, code)
