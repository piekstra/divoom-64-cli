"""saucers-main-street: Saucers over Main Street, in Film III: Out There.

The picture. Night on the main street of a small 1950s town, under a deep teal sky. A round brass
saucer with a glass dome, a mint enamel band and a row of round lights hangs over the gap between the
shops, where the fields begin, and a soft cone of pale lime light comes down from its belly to a
black and white cow in the road. There is an ice-cream parlour with a striped awning, a diner with a
rounded corner and warm windows, a shoe shop behind it, a round-fendered coral car and a street lamp.
The saucer's pilot is a small round lilac person of our own. Two more saucers wait far off.

Face and art. The art version has the whole street, with the saucer high and the beam long. On the
face the clock hangs in the open sky; a smaller saucer hovers below it on the left.

The loop, 48 frames at 200 ms. The cow chews. The beam swells, the cow looks up, its eyes go wide, and it
rises on stiff legs, tilting in held poses, while the scoop of a child's ice cream floats off its cone.
Halfway up the pilot thinks again: the saucer wobbles, and lowers the cow to its place and the scoop to
the cone. The beam fades, the cow blinks and goes back to its chewing. The saucer's lights swell in turn.
"""
import functools
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outthere_kit as ok  # noqa: E402
from outthere_kit import N, ease, glaze, held, mix, ot, shine  # noqa: E402

SLUG = 'saucers-main-street'
FRAMES, SPEED = 48, 200
META = {"title": "Saucers over Main Street", "category": "creative",
        "description": "A brass flying saucer lifts a startled cow off a 1950s main street, thinks again and puts it "
                       "gently back. #ufo #cow #pixelart"}

ok.register_ramps({name: ok.make_ramp(keys) for name, keys in {
    'ot_saucers_mint':  ['#0C2A34', '#1C5C60', '#3C9C8C', '#8CDCBC', '#E8FFF0'],
    'ot_saucers_coral': ['#2C0C1C', '#7C2030', '#D84C44', '#F88C70', '#FFE0C8'],
    'ot_saucers_wall':  ['#14122C', '#34284C', '#5C4468', '#94708C', '#D8B8B8'],
    'ot_saucers_road':  ['#0C1028', '#1E2444', '#343C60', '#586084', '#98A0B8'],
}.items()})
LIME, LAMP = '#B4F47C', '#FFC878'
WHITE, SHADE, BLACK, PINK, NOSE, HORN = '#FFFAEE', '#B8B4CC', '#2A2238', '#F49CA4', '#8C3C54', '#E8CC94'
SKY = [(0, '#0A1030'), (20, '#101E46'), (40, '#17405C'), (52, '#23646C'), (63, '#23646C')]

# ---- time: what moves does so on even frames only, so that each pose is held for two
RISE, THINK, LOWER, DOWN = 14, 26, 34, 42
COW = [(0, 'left'), (2, 'chew'), (6, 'left'), (8, 'chew'), (10, 'look'), (12, 'wide'), (RISE, 'float'), (DOWN, 'wide'),
       (44, 'blink'), (46, 'chew')]
LIFT = [(0, 0), (14, .14), (16, .32), (18, .52), (20, .72), (22, .88), (24, 1), (34, .8), (36, .55), (38, .3), (40, .1), (42, 0)]
TILT = [(0, 0), (14, 1), (18, 0), (20, -1), (24, 0), (26, -1), (28, 1), (30, -1), (32, 0), (36, 1), (40, 0)]
ROCK = [(0, 0), (26, 1), (28, -1), (30, 1), (32, 0)]
BOB = [(0, 0), (10, 1), (22, 0), (34, 1), (44, 0)]
EYES = [(0, 0), (12, 'down'), (26, 'left'), (28, 'right'), (30, 'left'), (32, 'down'), (44, 0)]


class Place:
    """Where things are. sx, sy: the middle of the saucer's rim; size: its scale; foot: the row the
    cow's hooves stand on; wide: half the beam's width there; up: how far the cow rises."""

    def __init__(self, art):
        self.art = art
        if art:
            self.sx, self.sy, self.size, self.foot, self.wide, self.up = 26, 13, 1.0, 60, 12.5, 16
            self.cow, self.kid, self.car, self.lamp = 19, (38, 50), (44, 53), (12, 33)
        else:
            self.sx, self.sy, self.size, self.foot, self.wide, self.up = 17, 36, 0.8, 62, 10.5, 9
            self.cow, self.kid, self.car, self.lamp = 9, (33, 52), (42, 54), (1, 41)


# ---- the town

def shop(f, x0, x1, top, foot, ramp, step):
    for x, y in ok.rect(x0, top, x1, foot, 0):
        s = step - 1.2 * (y - top) / (foot - top)
        ok.lay(f, {(x, y): ot(ramp, step + 2 if y == top else step - 2 if y == top + 1 else s)})


def awning(f, x0, x1, y0, a, b):
    """Broad stripes that end in scallops, with a shadow under them."""
    for x in range(x0, x1 + 1):
        stripe = ((x - x0) // 3) % 2
        for j in range(5):
            if j == 4 and (x - x0) % 3 != 1:
                continue
            ramp, s = (a, b)[stripe]
            ok.lay(f, {(x, y0 + j): ot(ramp, s + (0.8 if j == 0 else 0 if j < 3 else -1.4))})


CONE = ['..ppp..', '.pPppp.', '.pppppq', '.ppppq.', 'bbbbbbb', '.cbcbc.', '.bcbcb.', '..bcb..', '..cbc..', '...b...']
BOOT = ['.wwww....', '.cccc....', '.cccc....', '.cccCc...', '.ccccccc.', '.cccccccc', '.dd.ddddd']


def parlour(f):
    """The ice-cream parlour: a big cone on its roof, a striped awning over a lit window."""
    shop(f, 0, 13, 34, 54, 'ot_saucers_wall', 5.4)
    ok.lay(f, ok.sprite(CONE, {'p': '#F8A4B0', 'P': '#FFDCD8', 'q': '#CC6880', 'b': '#E0A050', 'c': '#A86430'}, 2, 24))
    ok.lay(f, ok.rect(1, 45, 8, 51, lambda x, y: ot('ot_amber', 8.6 - 0.35 * (y - 45) - 0.2 * x)))
    ok.lay(f, {(3, 50): '#F8A4B0', (3, 51): '#A86430', (6, 50): '#8CDCBC', (6, 51): '#A86430'})
    ok.lay(f, ok.rect(10, 45, 12, 54, lambda x, y: ot('ot_amber', 7.4) if y < 50 and x == 11 else ot('ot_saucers_wall', 2.4)))
    awning(f, 0, 13, 40, ('ot_saucers_coral', 5.4), ('ot_cream', 8.4))


def shoe_shop(f, x0, top, foot):
    """The taller shop behind the diner, with a picture of a boot on a lit board."""
    shop(f, x0, N - 1, top, foot, 'ot_saucers_wall', 4.2)
    bx, by = x0 + 2, top + 3
    ok.lay(f, ok.rect(bx, by, bx + 10, by + 8, lambda x, y: ot('ot_cream', 8.8 - 0.12 * (y - by))))
    ok.lay(f, ok.sprite(BOOT, {'c': '#B43444', 'C': '#E06C60', 'w': '#7C2038', 'd': '#4A1830'}, bx + 1, by + 1))


def diner(f, x0, top, foot):
    """Cream enamel with a mint band, a rounded corner and a wall of warm windows."""
    def edge(y):
        return x0 + {0: 4, 1: 2, 2: 1}.get(y - top, 0)
    for y in range(top, foot + 1):
        for x in range(edge(y), N):
            turn = max(0.0, 1 - (x - x0) / 7.0)             # the wall turns away at its corner
            j = y - top
            if j == 0:
                c = ot('ot_cream', 9.2 - 3 * turn)
            elif j in (2, 3):
                c = ot('ot_saucers_mint', (7.2 if j == 2 else 5.4) - 2.4 * turn)
            elif 5 <= j <= 11 and (x - x0) % 7 != 0 and x > x0:
                c = ot('ot_amber', 8.6 - 0.3 * abs(j - 7) - 1.6 * turn)
            elif 5 <= j <= 11:
                c = ot('ot_cream', 5.0 - 1.5 * turn)
            else:
                c = ot('ot_cream', (7.6 if j < 5 else 5.6) - 3 * turn)
            ok.lay(f, {(x, y): c})
    for i, x in enumerate(range(x0 + 3, N - 2, 7)):         # lamps over the counter, and stools' round tops
        ok.lay(f, {(x + 1, top + 5): ot('ot_red', 5), (x, top + 6): ot('ot_red', 5), (x + 1, top + 6): ot('ot_red', 6),
                   (x + 2, top + 6): ot('ot_red', 4)})


CAR = ['......aaaaaaaa......',
       '.....agggbgggga.....',
       '....agggGbgggGba....',
       '..hhhhhhhhhhhhhhhh..',
       '.hbhhhbbbbbbbhhhbbb.',
       'lbhbbbhbbbbbhbbbhbbt',
       'bbbbbbbbbbbbbbbbbbbd',
       'cdkkkkdccccddkkkkdcc',
       '..kmmk......kmmk....',
       '..kkkk......kkkk....']


def car(f, x, y):
    for i in range(1, 19):
        glaze(f, (x + i, y + 9), '#04060F', 0.6)
        glaze(f, (x + i, y + 10), '#04060F', 0.3)
    C = 'ot_saucers_coral'
    ok.lay(f, ok.sprite(CAR, {'a': ot('ot_cream', 9), 'g': '#3C6C84', 'G': '#8CC4CC', 'h': ot(C, 7.4), 'b': ot(C, 5.2), 'd': ot(C, 3),
                              'l': '#FFF0B8', 't': '#FFB060', 'c': ot('ot_steel', 8.2), 'k': '#12101E', 'm': ot('ot_steel', 8)}, x, y))


def street_lamp(f, x, y, foot):
    for j in range(y + 5, foot + 1):
        ok.lay(f, {(x + 2, j): ot('ot_steel', 3.6), (x + 1, j): ot('ot_steel', 5.4)} if j > foot - 3 else {(x + 2, j): ot('ot_steel', 4.2)})
    for q in ok.disc(x + 2, y + 2, 5):
        f[q] = '#FFE4A4'
    for q in ok.disc(x + 2, y + 2, 3):
        f[q] = '#FFF8DC'
    ok.lay(f, {(x + i, y + 5): ot('ot_steel', 5) for i in (1, 2, 3)})


def still(pl):
    """Everything that stands still."""
    f = ok.ground(SKY)
    hill = lambda x: (45 if pl.art else 48) + 1.8 * math.sin(x / 8.0 + (0.4 if pl.art else 2.2))

    def avoid(x, y):
        if pl.art:
            return y > 40 or y < 2 or (x < 10 and 10 < y < 20) or math.hypot((x - pl.sx) / 17, (y - pl.sy) / 12) < 1 or (abs(x - pl.sx) < 11 and y > 12) \
                or (y < 24 and x > 46) or x < 12 < y
        return 9 <= x <= 55 and y <= 28 or y > 38 or (x < 34 and y > 25) or x > 47 and y > 27 or (x > 54 and 8 < y < 20) or (x < 10 and 18 < y < 27)
    ok.stars(f, 22 if pl.art else 12, seed=9, avoid=avoid, apart=6)
    for x, y in ok.rect(0, 40, N - 1, 56, 0):
        d = y - hill(x)
        if d >= 0:
            f[(x, y)] = mix('#2C5C50', '#1C4444', min(1, d / 6))
    walk = 54 if pl.art else 56
    for x, y in ok.rect(0, walk, N - 1, N - 1, 0):
        j = y - walk
        s = 7.0 if j == 0 else 5.6 if j == 1 else 2.4 if j == 2 else 4.2 - 0.12 * j
        f[(x, y)] = ot('ot_saucers_road', s)
    if pl.art:
        parlour(f)
        shoe_shop(f, 49, 24, 40)
        diner(f, 40, 39, 54)
    else:
        shoe_shop(f, 50, 30, 45)
        diner(f, 36, 42, 56)
    lx, ly = pl.lamp
    for y in range(N):
        for x in range(N):
            d = math.hypot(x - lx - 2, y - ly - 2)
            if d < 13 and (pl.art or not ok.near_calm(x, y)):
                shine(f, (x, y), LAMP, 0.42 * (1 - d / 13) ** 1.6, 0.6)
            if y > walk:
                e = math.hypot((x - lx - 2) / 13, (y - walk - 3) / 4.5)
                shine(f, (x, y), LAMP, 0.5 * max(0, 1 - e), 0.2)
                e = math.hypot((x - 52) / 16, (y - walk - 3) / 6)
                shine(f, (x, y), LAMP, 0.6 * max(0, 1 - e), 0.15)
    street_lamp(f, lx, ly, walk + 1)
    return f


# ---- the saucer

def light(i, k):
    """How bright rim light i of five is: each swells once every 24 frames, a fifth of that after the last."""
    u = (k / 24 - i / 5) % 1.0
    return max(0.0, math.cos(2 * math.pi * (u - 0.5))) ** 1.5


def saucer_shape(size, k):
    """The saucer round the middle of its rim, 29 px wide at full size."""
    big = size > 0.9
    half, dome, tall = (14.4, 6.4, 8.2) if big else (12.4, 5.4, 6.6)
    rim = 3.4 if big else 2.7
    belly = 5.6 if big else 4.4

    def shape(u, v):
        top = -rim * math.sqrt(max(0, 1 - (u / half) ** 2)) if abs(u) <= half else None
        if top is None:
            return None
        if abs(u) <= half and top <= v <= 0.5:
            if abs(v) <= 0.5:
                return ot('ot_saucers_mint', 8.2 - 0.18 * abs(u + 5))
            if abs(u + 6) < 4 and v < top + 1.3:
                return ot('ot_brass', 9.6)
            if v < -rim + 1.2 and abs(u) < dome + 1:
                return ot('ot_brass', 3.4)
            return ot('ot_brass', 7.6 - 0.16 * abs(u + 6) + 0.5 * v / rim)
        if v > 0.5:
            if v < 1.5:
                return ot('ot_saucers_mint', 5 - 0.16 * abs(u + 5))
            w = half * math.sqrt(max(0, 1 - ((v - 0.5) / belly) ** 2))
            if abs(u) <= w - 0.6:
                gap = 5 if big else 4
                i = math.floor(u / gap + 0.5)
                if abs(i) <= 2 and abs(u - i * gap) < 1.5 and 1.5 <= v < (4.5 if big else 3.5):
                    # a round light
                    c = mix('#9C5430', '#FFF8D0', 0.1 + 0.9 * round(light(i + 2, k) * 12) / 12)
                    corner = abs(u - i * gap) > 0.9 and (v < 2.4 or v > 3.6) and big
                    return mix(c, ot('ot_brass', 3.0), 0.5) if corner else c
                return ot('ot_brass', 3.4 - 0.08 * abs(u + 4) - 0.35 * (v - 1.5))
            return None
        d = math.hypot(u / dome, (v + rim - 1) / tall)
        if d <= 1:              # the glass dome
            if d > 0.86:
                return ot('ot_saucers_mint', 7.6 if u < 1 else 5.6)
            if u < -dome * 0.5 and v < -rim - 2:
                return '#D8FFF4'
            return mix('#123C54', '#24687C', 0.5 - u / dome / 2)
        return None
    return shape


PILOT = {True: ['.ppppp.', 'ppppppq', 'ppppppq', 'ppppppq', '.ppppq.'],
         False: ['.ppp.', 'ppppq', 'ppppq', '.ppq.']}


def saucer(f, pl, k):
    x, y, rock, eyes = pl.sx, pl.sy + held(k, BOB), held(k, ROCK), held(k, EYES)
    neck = -4 if pl.art else -3
    body = {}
    for (a, b), c in ok.turned(0, 0, 0, saucer_shape(pl.size, k), 17).items():
        # it rocks in steps, and the dome leans all of a piece
        lean = 0 if b <= neck else rock * ((abs(a) >= (3 if pl.art else 2)) + (abs(a) >= (8 if pl.art else 6))) * (1 if a > 0 else -1)
        body[(a + (rock if b <= neck else 0), b + lean)] = c
    for a, b in sorted(body):       # no notch in the rim where a step meets its curve
        for gap in (1, 2):
            if b > neck - 3 and (a + gap, b) not in body and (a + gap + 1, b) in body:
                body.update({(a + i, b): body[(a, b)] for i in range(1, gap + 1)})
    rows = PILOT[pl.art]
    x0, y0 = rock - len(rows[0]) // 2, neck + 1 - len(rows)
    body.update(ok.sprite(rows, {'p': '#DCC0F4', 'q': '#B494D8'}, x0, y0))
    side, low = {'left': -1, 'right': 1}.get(eyes, 0), eyes == 'down'
    for a in (-2, 2) if pl.art else (-1, 1):
        for b in (1, 2) if pl.art else (1,):
            body[(rock + a + side, y0 + b + low)] = '#1C1434'
    ok.lay(f, {(x + a, y + b): c for (a, b), c in body.items()})


FAR = ['...gg...', '..gGgg..', 'bbbbbbbb', '.dldldd.']
FAR2 = ['..gg..', 'bbbbbb', '.dldd.']


def far_saucer(f, rows, x, y, k, late):
    up = held(k, [(0, 0), (12 + late, 1), (34 + late, 0)])
    glow = round(0.5 + 0.5 * math.cos(2 * math.pi * (k - late) / 48), 1)
    ok.lay(f, ok.sprite(rows, {'g': '#4C9C9C', 'G': '#A8E4D4', 'b': ot('ot_brass', 6), 'd': ot('ot_brass', 3),
                               'l': mix('#B4683C', '#FFF0B8', glow)}, x, y - up))


# ---- the beam

def beam(f, pl, k):
    """A soft cone from the saucer's belly to a pool on the road. It comes down as it swells."""
    g = ok.swell(k, 2, 14, 38, 47)
    if g <= 0:
        return
    top, near = pl.sy + (4 if pl.art else 3), 5.0 if pl.art else 4.0
    foot = pl.foot - 1
    for y in range(top, N):
        u = (y - top) / (foot - top)
        here = round(min(1.0, max(0.0, g * 1.4 - 0.4 * min(1, u))) * 16) / 16 if g < 1 else 1.0
        for x in range(N):
            v = abs(x - pl.sx)
            half = near + (pl.wide - near) * min(1, u)
            if y > foot - 2:        # the cone's end is the pool's near edge
                half = pl.wide * math.sqrt(max(0.0, 1 - ((y - foot + 2) / 4.6) ** 2))
            part = max(0.0, min(1.0, 0.5 + (half - v) / 3.0)) if half else 0.0
            part = round(part * 4) / 4
            shine(f, (x, y), LIME, here * part * (0.8 - 0.2 * round(u * 5) / 5), 0.8)
            if u > 0.55:            # its light on what is near
                d = math.hypot((x - pl.sx) / (pl.wide + 10), (y - foot) / 12)
                shine(f, (x, y), LIME, round(here * 6 * (1 - part) * max(0, 1 - d)) / 16, 0.1)


# ---- the cow: 14 px long, its face to us

HEADS = {   # 9 columns from column 6, rows 0 to 7. The white blaze stays above the eyes: lower, it makes a cross with them
    'left':  ['..h...h..', '.kkkwkkk.', '..kkwkk..', '..eEkEe..', '..kkkkk..', '.ppppp...', '.pnpnp...', '..ppp....'],
    'chew':  ['..h...h..', '.kkkwkkk.', '..kkwkk..', '..eEkEe..', '..kkkkk..', '..ppppp..', '..pnpnp..', '...ppp...'],
    'blink': ['..h...h..', '.kkkwkkk.', '..kkwkk..', '..sskss..', '..kkkkk..', '..ppppp..', '..pnpnp..', '...ppp...'],
    'look':  ['..h...h..', '.kkkwkkk.', '..eEkEe..', '..kkkkk..', '..kkkkk..', '..pnpnp..', '..ppppp..', '...ppp...'],
    'wide':  ['..h...h..', '.EEEkEEE.', 'kEeEkEeEk', '.EEEkEEE.', '..kkwkk..', '..ppppp..', '..ppnpp..', '...pnp...'],
}
BODY = ['.wkkkwwww', 'wwkkkwwkk', 'wwwkkwwkk', 'wwwwwwwkw', '.ssssssss']     # rows 3 to 7, columns 1 to 9
STAND = ['.w.uu.w..', '.w.s..s.w', '.f.s..s.f', '.f.F..F.f']


@functools.lru_cache(maxsize=None)
def cow_pose(look, tilt):
    """The cow with its hooves on row 0 and its tail at column 0: {(x, y): colour}."""
    floats = look == 'float'
    ink = {'w': WHITE, 's': SHADE, 'k': BLACK, 'p': PINK, 'n': NOSE, 'h': HORN, 'E': '#FFFFFF', 'e': '#120C1C', 'u': PINK,
           'f': '#4A3C54', 'F': '#3A3048'}
    body = ok.sprite(BODY, ink, 0, 3)
    legs = {}
    if floats:          # four stiff legs, apart
        for a, b, c in ((1, -1, 'w'), (3, 2, 's'), (6, 7, 's'), (8, 10, 'w')):
            for j in range(4):
                x = math.floor(a + (b - a) * j / 3 + 0.5)
                legs[(x, 7 + j)] = ink['f' if j == 3 else c]
        legs[(4, 8)] = legs[(5, 8)] = PINK
        tail = [(0, 3), (-1, 2), (-2, 1), (-2, 0)]
    else:
        for x, c in ((1, 'w'), (3, 's'), (6, 's'), (8, 'w')):
            for j in range(4):
                legs[(x, 7 + j)] = ink['f' if j == 3 else c]
        legs[(4, 8)] = legs[(5, 8)] = PINK
        tail = [(0, 3), (-1, 4), (-1, 5), (-1, 6)]
    tails = {q: BLACK if i == 3 else WHITE for i, q in enumerate(tail)}
    head = ok.sprite(HEADS['wide' if floats else look], ink, 6, 0)
    px = {**legs, **tails, **body, **head}
    return {(x + 1, y - 10 + math.floor(-tilt * (x - 6) / 5.0 + 0.5)): c for (x, y), c in px.items()}


def cow(f, pl, k):
    up = math.floor(held(k, LIFT) * pl.up + 0.5)
    x0, y0 = pl.cow, pl.foot - up
    for i in range(1, 12):      # its shadow, which grows faint as it rises
        glaze(f, (x0 + i, pl.foot + 1), '#0C1028', 0.45 * (1 - 0.7 * held(k, LIFT)))
    ok.lay(f, {(x0 + x, y0 + y): c for (x, y), c in cow_pose(held(k, COW), held(k, TILT)).items()})


# ---- the child, 5 px wide, with an ice cream

KID = {'still': ['..hhh.', '.hhhhh', '.sshhh', '.seshh', '..ssh.', '.rrrr.', 'srrrr.', '..rrr.', '..bbb.', '..b.b.', '.kk.kk'],
       'up':    ['..shh.', '.sshhh', '.seshh', '.ssshh', '..ssh.', '.rrrr.', 'srrrr.', '..rrr.', '..bbb.', '..b.b.', '.kk.kk']}


def kid(f, pl, k):
    x, y = pl.kid
    ink = {'h': '#6C3820', 's': '#F0B48C', 'e': '#2A1420', 'r': '#F0C040', 'b': '#3C5CA0', 'k': '#1C1830'}
    ok.lay(f, ok.sprite(KID['up' if 10 <= k < 46 else 'still'], ink, x, y))
    up = math.floor(held(k, LIFT) * 8 + 0.5)        # the scoop goes up with the cow, and comes back
    ok.lay(f, {(x - 2, y + 5): '#E0A050', (x - 1, y + 5): '#C07C38', (x - 1, y + 6): '#C07C38'},
           ok.sprite(['pP', 'pp'], {'p': '#F8A4B0', 'P': '#FFDCD8'}, x - 2, y + 3 - up))


PLACES = {art: Place(art) for art in (False, True)}
VIEWS = {art: still(p) for art, p in PLACES.items()}


def frame(k, art):
    pl, f = PLACES[art], dict(VIEWS[art])
    if art:
        far_saucer(f, FAR, 51, 9, k, 0)
        far_saucer(f, FAR2, 2, 14, k, 8)
    else:
        far_saucer(f, FAR, 55, 14, k, 0)
        far_saucer(f, FAR2, 2, 22, k, 8)
    beam(f, pl, k)
    saucer(f, pl, k)
    cow(f, pl, k)
    car(f, *pl.car)
    kid(f, pl, k)
    return f


if __name__ == '__main__':
    problems, code = ok.build(SLUG, frame, META, ground='dark', n=FRAMES, speed_ms=SPEED,
                              keep=(WHITE, BLACK, PINK, NOSE, SHADE))
    for version in ('face', 'art'):
        ok.key_frames(SLUG, (0, 10, 13, 18, 24, 28, 38, 44), version)
        ok.every_frame(SLUG, version)
    ok.panel_view(SLUG, (0, 24, 38))
    ok.finish(problems, code)
