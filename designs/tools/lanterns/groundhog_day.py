"""groundhog-day: a snowy meadow at sunrise on the second of February. The low sun stands
pink-gold on the far hills at the left under a dawn sky, and lays its light across the snow;
in the meadow before us a snow-covered mound has a burrow in its face.

The story: the burrow is empty and still. Two eyes shine in its dark, and a plump brown
groundhog pops up out of it, its left edge lit by the low sun, and looks about: toward the
sun, then at us. Then it looks down to its right and sees its long blue shadow lying across
the snow beside it; a beat of surprise (eyes wide, paws up, a jolt), and it ducks back down
into the burrow, a little snow falling in after it, and the burrow is empty and still again
for the loop to begin. The shadow rises and falls with it. On the face the dawn sky above
holds the clock; in the art version that sky has the last stars and a few high clouds lit
pink from below."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lanterns_kit as lk  # noqa: E402
from lanterns_kit import M, C, N, mix  # noqa: E402

SLUG = 'groundhog-day'
FRAMES = 20
SPEED = 200
META = {"title": "Groundhog Day", "category": "holiday",
        "description": "A groundhog pops out of its snowy burrow at sunrise, sees its long shadow on the snow "
                       "and ducks back in. #groundhogday #winter #pixelart"}

# ---- ramps this picture needs and the kit has not (snow: the same colours as Winter Nights')

lk.register_ramps({
    'snow': ['#141A34', '#1C2444', '#252F56', '#303C68', '#3E4C7C', '#505F90', '#6474A4', '#7C8CB8',
             '#98A8CC', '#B6C4DE', '#D2DEEE', '#EAF1FA', '#FAFCFF'],
})

# ---- the dawn sky: the kit's shared violet behind the clock, then lilac, rose and gold

_DAWN_LOW = [(0.22, '#2A2260'), (0.48, '#4E3C80'), (0.7, '#8E5A8E'), (0.86, '#D8808C'), (1.0, '#FFBE8A')]


def dawn_sky(horizon):
    """A dawn sky's stops: rows 0-26 the kit's (SKY_TOP, so the clock sits on the series'
    violet), then lilac, rose and the sun's gold down to row `horizon`."""
    top = lk.SKY_TOP[-1][0]
    horizon = max(top + 4, min(N - 1, horizon))
    out = [(top + max(1, int(round(t * (horizon - top)))), c) for t, c in _DAWN_LOW]
    if horizon < N - 1:
        out.append((N - 1, _DAWN_LOW[-1][1]))
    return lk.SKY_TOP + out


HORIZON = 40
SKY = dawn_sky(HORIZON)
SUN = (7.5, 37.5, 4.2)            # the sun's centre and radius, half over the far hills
SUN_GLOW = '#FFB890'
SUN_TINT = '#5E3222'              # the pink-gold the low sun lays on the snow
SUN_STEPS = 4.2                   # how many snow steps the sun adds where it falls

# ---- the meadow

MOUND = (24.0, 61, 11.0, 18.5)    # the burrow's mound: centre x, base row, height, half width
HOLE = (24.0, 55.2, 12.6, 3.2)    # the burrow's mouth: centre, half width, half height
GH_X = 24                         # the groundhog's middle (between columns 23 and 24)


def far_top(x):
    """The far hills' top row at column x."""
    return 38.6 + 1.2 * math.sin(x / 9.5 + 0.6) + 0.6 * math.sin(x / 4.1 + 2.0) + (0.9 if x < 14 else 0)


def field_top(x):
    """The near meadow's top row: a long low rise behind the mound."""
    return 43.6 + 0.9 * math.sin(x / 11.0 + 2.4) + 0.3 * math.sin(x / 4.7)


def mound_top(x):
    cx, base, h, hw = MOUND
    t = (x + 0.5 - cx) / hw
    if abs(t) >= 1:
        return None
    return base - h * (1 - t * t) ** 0.7


def in_hole(x, y):
    cx, cy, rx, ry = HOLE
    return ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1.0


def lip(x):
    """The row (a fraction) of the burrow mouth's front edge at column x: the groundhog
    shows above it. Beside the mouth, the ground at the mouth's middle."""
    cx, cy, rx, ry = HOLE
    t = (x + 0.5 - cx) / rx
    if abs(t) >= 1:
        return cy
    return cy + ry * math.sqrt(1 - t * t)


# ---- the sky, the sun and the far hills

def paint_sky(v):
    """The dawn sky, the sun's glow kept below the kit's shared rows (0-26), and the sun."""
    top = lk.SKY_TOP[-1][0]
    lk.sky(v, SKY, y1=top, stars=0)
    lk.sky(v, SKY, y0=top + 1, glow_at=(SUN[0], SUN[1], 22, SUN_GLOW), stars=0)
    cx, cy, r = SUN
    for y in range(int(cy - r - 4), int(cy + r + 4)):
        for x in range(int(cx - r - 4), int(cx + r + 5)):
            d = math.hypot(x - cx, y - cy)
            if d <= r:
                c = '#FFF2D2' if d < r - 1.6 else '#FFDCA6' if d < r - 0.6 else '#FFC294'
                v.back.put(x, y, C(c))
            elif d <= r + 3:
                p = v.back.get(x, y)
                if p:
                    v.back.put(x, y, C(mix(p[1], '#FFD0A4', 0.5 * (1 - (d - r) / 3) ** 1.4)))
    if v.art:
        art_sky(v)


def art_sky(v):
    """The art version's sky where the clock would be: the last stars, and high clouds lit
    pink-gold from below by the sun."""
    rnd = random.Random(4)
    for (x, y) in ((5, 3), (21, 5), (40, 2), (58, 5), (31, 10), (52, 11), (9, 12)):
        base = lk.stops_colour(SKY, y)
        v.back.put(x, y, C(mix(base, '#E8E0FF', 0.4 + 0.2 * rnd.random())))
    for (cx, base, length, rows, lit, seed) in ((20, 16, 28, 4, 0.4, 4), (50, 21, 22, 3, 0.55, 5),
                                                (34, 26, 12, 2, 0.7, 6)):
        cloud(v, cx, base, length, rows, lit, seed)


def cloud(v, cx, base, length, rows, lit, seed):
    """A cloud in the dawn: a long lens, flat beneath and heaped above in a few rounded lumps,
    its underside lit rose-gold by the low sun (more gold the nearer the sun), its body
    rose-mauve going to dusky violet on top, its ends drawn out to a faint point."""
    rnd = random.Random(seed)
    half = length / 2
    lumps = [(cx + rnd.uniform(-0.25, 0.1) * half, half * 0.42, rows + 0.3)]
    for s in (-1, 1):
        lumps.append((cx + s * half * rnd.uniform(0.3, 0.45), half * rnd.uniform(0.28, 0.38),
                      rows - 0.6 + rnd.uniform(0.0, 0.5)))
    under = mix('#E4808C', '#FFC48C', lit)
    body = mix('#8A5A8C', '#C07A8A', lit * 0.7)
    top = mix('#4E3C7A', '#6C4C88', lit * 0.5)
    for x in range(int(math.floor(cx - half)), int(math.ceil(cx + half)) + 1):
        u = abs(x - cx) / half
        if u > 1 or not 0 <= x < N:
            continue
        h = 1.0 + (rows - 1) * max(0.0, 1 - (u / 0.72) ** 2) * 0.75
        for (lx, r, lh) in lumps:
            d = (x - lx) / r
            if abs(d) < 1:
                h = max(h, lh * math.sqrt(1 - d * d) + 0.3)
        n = max(1, min(rows, int(h)))
        if u > 0.86:
            y = base - 1
            v.back.put(x, y, C(mix(v.back.get(x, y)[1], body, 0.5)))
            continue
        for i in range(n):
            y = base - i
            if i == 0:
                toward = max(0.0, 1 - abs(x - SUN[0]) / 40)
                c = mix(mix(under, '#FFD8A0', 0.3 * toward), body, min(1.0, (u / 0.86) ** 3 * 0.7))
            elif i == n - 1 and n >= 3:
                c = top
            elif i == n - 1 and n == 2 and rows >= 3:
                c = mix(body, top, 0.6)
            else:
                c = body if rows >= 3 or n < 2 else mix(body, top, 0.35)
            v.back.put(x, y, C(c))


def paint_far(v):
    """The far hills under snow, hazy in the dawn: rose along their tops, lilac below."""
    for x in range(N):
        t = int(round(far_top(x)))
        bottom = int(round(field_top(x)))
        for y in range(t, bottom + 1):
            if not v.free(x, y):
                continue
            d = y - t
            haze = lk.stops_colour(SKY, HORIZON)
            near_sun = max(0.0, 1 - math.hypot(x - SUN[0], y - SUN[1]) / 26)
            c = mix('#9C8AB8', '#B89AB4', 0.5 * near_sun) if d > 0 else mix('#E2A6A8', '#FFD2A8', near_sun)
            c = mix(c, haze, 0.25 if d > 0 else 0.1)
            if d > 2:
                c = mix(c, '#8A7CAE', 0.3)
            v.base.put(x, y, C(c))


# ---- the meadow's snow, in materials, lit by the sun

def snow_px(x, y):
    """The meadow's snow at (x, y): M('snow', step in the dawn's dim light, how squarely it
    faces the sun). Brightest along the meadow's far edge, a little bluer toward us, with one
    long low drift across the foreground lit along its crest."""
    ft = field_top(x)
    d = y - ft
    st = 5.0 - 0.03 * d
    recv = 0.82
    if d < 1:
        st += 0.2
        recv = 1.0
    # a long low drift across the near right, its crest lit and a soft shade below it
    cy = 58.5 + (x - 40) * 0.12 + 0.5 * math.sin(x / 4.0)
    if 44 <= x:
        dy = y + 0.5 - cy
        if -0.5 <= dy < 0.5:
            st += 0.7
            recv = 1.0
        elif 0.5 <= dy < 2.5:
            recv = 0.66
    return M('snow', st, recv)


def mound_px(x, y):
    """The mound's snow: lit on its sunward left and along its crest, a little cooler on its
    right; trodden grey round the burrow's mouth, whose front lip catches the sun."""
    cx, base, h, hw = MOUND
    top = mound_top(x)
    nx = (x + 0.5 - cx) / hw
    recv = max(0.42, min(1.0, 0.9 - 0.75 * nx))
    st = 5.2
    if y - top < 1.0:
        st += 0.9 if nx < 0.2 else 0.3
        recv = 1.0 if nx < 0.2 else recv
    hx, hy, rx, ry = HOLE
    e = ((x + 0.5 - hx) / (rx + 1.6)) ** 2 + ((y + 0.5 - hy) / (ry + 1.5)) ** 2
    if e <= 1.0:
        st -= 0.6
    if not in_hole(x, y) and in_hole(x, y - 1):
        st += 1.8
        recv = 1.0
    return M('snow', st, recv)


def paint_meadow(v):
    """The meadow, the mound and the burrow's mouth. Returns the snow's pixels as
    {(x, y): (step, how squarely it faces the sun)}: the sun lights only those."""
    snow = {}
    for x in range(N):
        ft = int(round(field_top(x)))
        for y in range(ft, N):
            if v.free(x, y):
                snow[(x, y)] = snow_px(x, y)
    for x in range(N):
        top = mound_top(x)
        if top is None:
            continue
        for y in range(int(math.floor(top + 0.5)), MOUND[1] + 1):
            snow[(x, y)] = mound_px(x, y)
    # the burrow's mouth: the earth of its far wall at the top, dark inside
    cx, cy, rx, ry = HOLE
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            if not in_hole(x, y):
                continue
            depth = (y + 0.5 - (cy - ry)) / (2 * ry)
            side = (x + 0.5 - cx) / rx
            if depth < 0.26:
                p = M('teak', 4.8 - 1.6 * max(0.0, side) - 0.8 * abs(side), 0.6)
            else:
                p = C('#1A0F12' if depth > 0.5 else '#24151A')
            snow.pop((x, y), None)
            v.base.put(x, y, p)
    for (x, y), p in snow.items():
        v.base.put(x, y, p)
    return {xy: (p[2], p[3]) for xy, p in snow.items()}


# ---- the groundhog, modelled as a few rounded forms and lit by the low sun

# Its forms, in px from its middle (between two columns) and the top of its head: (x, y, rx, ry).
FORMS = {
    'head': (0.0, 7.0, 8.2, 6.6),
    'cheeks': (0.0, 10.6, 8.8, 3.4),
    'body': (0.0, 27.0, 10.2, 14.0),
}
EAR = (7.7, 4.4, 1.9)             # an ear: its middle (either side) and radius
# Its forearms and paws, by pose: forearms (x, y, rx, ry, angle of the long axis), paws (x, y).
ARMS = {
    'chest': [(-4.6, 18.3, 3.3, 1.55, 0.42), (4.6, 18.3, 3.3, 1.55, -0.42)],
    'up': [(-9.2, 14.2, 3.7, 1.85, 1.11), (9.2, 14.2, 3.7, 1.85, -1.11)],
}
PAWS = {'chest': [(-2.0, 19.9), (2.0, 19.9)], 'up': [(-10.9, 10.4), (10.9, 10.4)]}

# fur, deep shade .. sun-lit, and the sun along its edge
FUR = ['#24160F', '#341F15', '#47291B', '#5C3722', '#74472A', '#8E5A33', '#A86E3E', '#C2844A', '#D69A5A']
RIM = ['#F0A06C', '#FFC890']
MUZZLE = ['#7A685C', '#A8947E', '#CCB89A', '#E8D8BC']
DARK = '#1A0F0C'
NOSE_HI = '#5A3C34'
WHITE = '#FFF8EC'
EYE_LOW = '#3A2620'           # the lower edge of an eye, catching a little light
TOOTH_SHADE = '#DCCDB6'
PAW = '#2E1C14'
CLAW = '#B8A48C'

LIGHT = (-0.8, -0.32, 0.5)
_L = math.sqrt(sum(c * c for c in LIGHT))
LIGHT = tuple(c / _L for c in LIGHT)


def ellipse_normal(dx, dy, f):
    """The normal (nx, ny, nz) of the rounded form f = (x, y, rx, ry[, angle]) at (dx, dy),
    or None outside it."""
    fx, fy, rx, ry = f[:4]
    a = f[4] if len(f) > 4 else 0.0
    ca, sa = math.cos(a), math.sin(a)
    lx = (dx - fx) * ca + (dy - fy) * sa
    ly = -(dx - fx) * sa + (dy - fy) * ca
    nx, ny = lx / rx, ly / ry
    r2 = nx * nx + ny * ny
    if r2 > 1:
        return None
    return nx * ca - ny * sa, nx * sa + ny * ca, math.sqrt(1 - r2)


def fur(step):
    return FUR[max(0, min(len(FUR) - 1, int(round(step))))]


def groundhog(p):
    """The groundhog in pose p as {(i, j): colour}: i the column from its middle (-1 and 0
    either side of it), j the row from the top of its head. p: eyes ('front', 'left',
    'right', 'blink', 'wide', 'shut'), arms ('chest', 'up'), squash (px the body widens by
    as it ducks, squeezed), ears_up."""
    sq = p.get('squash', 0.0)
    forms = dict(FORMS)
    if sq:
        bx, by, rx, ry = forms['body']
        forms['body'] = (bx, by, rx + 0.35 * sq, ry)       # squash 2: 0.7 px wider each side
    arm_forms = ARMS[p.get('arms', 'chest')]
    mask = {}
    for j in range(0, 40):
        for i in range(-14, 14):
            dx, dy = i + 0.5, j + 0.5
            for f in arm_forms:
                n = ellipse_normal(dx, dy, f)
                if n is not None:
                    mask[(i, j)] = ('arm', n)
                    break
            else:
                for name in ('head', 'cheeks', 'body'):
                    n = ellipse_normal(dx, dy, forms[name])
                    if n is not None:
                        mask[(i, j)] = (name, n)
                        break
    ey = -1 if p.get('ears_up') else 0
    for s in (-1, 1):
        ex, eyy, er = EAR
        for j in range(0, 9):
            for i in range(-11, 11):
                if (i, j) in mask:
                    continue
                if math.hypot(i + 0.5 - s * ex, j + 0.5 - (eyy + ey)) <= er:
                    mask[(i, j)] = ('ear', (s * 0.7, -0.5, 0.5))
    out = {}
    for (i, j), (name, (nx, ny, nz)) in mask.items():
        lam = max(0.0, nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2])
        step = 1.4 + 6.4 * lam
        if name == 'head' and ny < -0.2:
            step -= 1.6 * min(1.0, (-ny - 0.2) / 0.5)            # the darker crown
        if name == 'body':
            chest = 1 - ((i + 0.5) / 6.0) ** 2 - ((j + 0.5 - 21.0) / 8.0) ** 2
            if chest > 0:
                step += 1.0 * min(1.0, chest * 2)                # the paler chest
        if name == 'ear':
            step = 2.6 if i < 0 else 1.2
        if name == 'body' and mask.get((i, j - 1), ('',))[0] == 'arm':
            step -= 1.8                                          # the forearm's shadow on the chest
        if name == 'arm':
            step += 0.4
        c = fur(step)
        if (i - 1, j) not in mask and nx < -0.2:
            c = RIM[1] if ny > -0.75 else RIM[0]
        elif (i, j - 1) not in mask and i < 1 and name != 'body':
            c = RIM[0]
        out[(i, j)] = c
    # the inside of each ear, toward the face
    for s in (-1, 1):
        i = int(math.floor(s * (EAR[0] - 0.8)))
        for j in (int(EAR[1] + ey), int(EAR[1] + ey) + 1):
            if (i, j) in out:
                out[(i, j)] = '#8A5444' if s < 0 else '#5E382C'
    arms(out, p)
    face(out, p)
    return out


def face(out, p):
    """The eyes, the pale snout with its broad dark nose, and the teeth."""
    eyes = p.get('eyes', 'front')
    sx = {'left': -1, 'right': 2}.get(eyes, 0)
    sy = 1 if eyes == 'right' else 0
    # the snout: a pale oval on the lower face, its sun side lighter
    for j in range(7, 15):
        for i in range(-5, 5):
            e = ((i + 0.5 - sx) / 3.8) ** 2 + ((j + 0.5 - 11.0 - 0.5 * sy) / 2.7) ** 2
            if e <= 1.0:
                lit = 3 if i + 0.5 - sx < -0.8 else 2
                if j + 0.5 - sy > 12.6 or e > 0.75 and i + 0.5 - sx > 0:
                    lit -= 1
                out[(i, j)] = MUZZLE[lit]
    # the nose, broad and dark across the top of the snout, a gleam on its sun side
    n = 8 + sy
    for i in (-2, -1, 0, 1):
        out[(i + sx, n)] = DARK
    out[(-2 + sx, n)] = NOSE_HI
    out[(-1 + sx, n + 1)] = DARK
    out[(0 + sx, n + 1)] = DARK
    if eyes == 'wide':
        # mouth open in surprise, the teeth at its top
        out[(-1 + sx, 10)] = WHITE
        out[(0 + sx, 10)] = TOOTH_SHADE
        for (i, j) in ((-1, 11), (0, 11), (-1, 12), (0, 12)):
            out[(i + sx, j)] = '#401A16'
    else:
        # the teeth: two white incisors under the nose
        out[(-1 + sx, 10 + sy)] = '#6A4C40'
        out[(0 + sx, 10 + sy)] = '#6A4C40'
        for j in (11, 12):
            out[(-1 + sx, j + sy)] = WHITE
            out[(0 + sx, j + sy)] = TOOTH_SHADE
    # the eyes, small and dark with a catchlight on the sun's side
    e0 = 6 + sy
    for s in (-1, 1):
        ex = (-5 if s < 0 else 3) + sx
        if eyes == 'shut':
            # squeezed shut as it ducks: > <
            pts = ((0, 0), (1, 1), (0, 2)) if s < 0 else ((1, 0), (0, 1), (1, 2))
            for (i, j) in pts:
                out[(ex + i, e0 - 1 + j)] = DARK
            continue
        if eyes == 'blink':
            out[(ex, e0)] = DARK
            out[(ex + 1, e0)] = DARK
            continue
        if eyes == 'wide':
            # wide open, white all round a small pupil looking down to the right
            for j in range(-1, 2):
                for i in range(-1 if s < 0 else 0, 2 if s < 0 else 3):
                    out[(ex + i, e0 + j)] = WHITE
            px = ex + (1 if s < 0 else 2)
            out[(px, e0)] = DARK
            out[(px, e0 + 1)] = DARK
            continue
        for j in range(-1, 2):
            for i in range(2):
                out[(ex + i, e0 + j)] = DARK
        out[(ex, e0 - 1)] = WHITE
        out[(ex + 1, e0 + 1)] = EYE_LOW


def arms(out, p):
    """The paws at the ends of the forearms: held together at the chest, or flung up
    beside the face with the claws spread."""
    pose = p.get('arms', 'chest')
    for (px, py) in PAWS[pose]:
        i0, j0 = int(math.floor(px - 0.5)), int(math.floor(py - 0.5))
        sun = px < 0
        for (i, j) in ((0, 0), (1, 0), (0, 1), (1, 1)):
            out[(i0 + i, j0 + j)] = PAW
        out[(i0, j0)] = '#6A4630' if sun else '#4A3022'
        if pose == 'up':
            claw = CLAW if sun else '#8A7A68'
            out[(i0, j0 - 1)] = claw
            out[(i0 + 1, j0 - 1)] = claw
            out[(i0 - 1 if sun else i0 + 2, j0)] = claw


# The story, frame by frame: (pose, top row of its head, snow): pose None, the burrow is
# empty; 'eyes', only its eyes, shining in the burrow's dark; snow, the bits of snow about.
P = {
    'front': {'eyes': 'front'},
    'blink': {'eyes': 'blink'},
    'left': {'eyes': 'left'},
    'right': {'eyes': 'right'},
    'shock': {'eyes': 'wide', 'arms': 'up', 'ears_up': True},
    'duck': {'eyes': 'shut', 'squash': 2.0},
}
TOP = 30                                      # the top of its head when it stands up
STORY = [(None, 0, None),
         ('eyes', 0, None),                   # 1: eyes shine in the dark of the burrow
         ('left', 47, None),                  # 2: peeks out
         ('left', TOP - 1, None),             # 3: pops up
         ('left', TOP, None),                 # 4: looks toward the sun
         ('front', TOP, None),                # 5: looks at us
         ('blink', TOP, None),                # 6
         ('front', TOP, None),                # 7
         ('right', TOP, None),                # 8: looks down to its right
         ('right', TOP, None),                # 9: ... and sees its shadow
         ('shock', TOP - 1, None),            # 10: a beat of surprise
         ('shock', TOP - 1, None),            # 11
         ('duck', TOP + 9, None),             # 12: ducks
         ('duck', TOP + 18, None),            # 13
         (None, 0, 'fall0'),                  # 14: gone, snow falling in after it
         (None, 0, 'fall1'),                  # 15
         (None, 0, None), (None, 0, None), (None, 0, None), (None, 0, None)]

# A clump of snow knocked off the back of the rim, sliding into the burrow after it (from its middle).
SNOW_BITS = {'fall0': [(-2, -3), (-1, -3), (0, -3), (1, -3), (-1, -2), (0, -2)],
             'fall1': [(-1, -1), (0, -1), (-1, 0)]}


def snow_bits(name):
    cy = int(HOLE[1])
    return {(GH_X + i, cy + j): '#E2E6F2' for (i, j) in SNOW_BITS.get(name, [])}


def groundhog_frames(n):
    """n frames of the groundhog's pixels (clipped at the burrow's front edge) and the snow
    about it, and what casts each frame's shadow: (pose, top row) or None."""
    frames, casts = [], []
    cache = {}
    for k in range(n):
        name, top, bits = STORY[k % len(STORY)]
        f = {}
        cast = (name, top) if name in P else None
        if name == 'eyes':
            cy = int(HOLE[1])
            for x in (GH_X - 5, GH_X + 3):
                f[(x, cy)] = '#C8B49A'
                f[(x + 1, cy)] = '#6A5444'
        elif name:
            if name not in cache:
                cache[name] = groundhog(P[name])
            for (i, j), c in cache[name].items():
                x, y = GH_X + i, top + j
                if y + 0.5 < lip(x) - 0.2:
                    f[(x, y)] = c
        for p, c in snow_bits(bits).items():
            f.setdefault(p, c)
        frames.append(f)
        casts.append(cast)
    return frames, casts


# ---- its shadow

SHADOW_DIR = (1.0, 0.05)          # along the snow, away from the sun
SHADOW_LEN = 1.38                 # px of shadow per px of its height above the snow
SHADOW_CORE = 4.4                 # the snow step in the shadow, and along its edge
SHADOW_EDGE = 5.4

# The shadow's own outline, drawn for the read rather than cast from the sprite (whose ears,
# cast both sides of a stretched head, made a fish's tail). Measured in px along the shadow
# from the tip of its head (a) and across it (t, + down the panel): a round head, a neck
# notch, and a body widest by the burrow; in the surprise two raised paws on the top edge.
SH_HEAD = (5.0, 5.2, 4.6)                     # centre a, half-length, half-width
SH_BODY = (34.0, 25.5, 6.0)                   # an egg, at its widest from a = 34 to the burrow
SH_PAWS = [(13.2, -4.3, 1.5, 1.4), (17.6, -5.6, 1.5, 1.4)]   # a, t, half-length, half-width


def shadow_shape(a, t, paws):
    """Whether (a, t) lies in the shadow's outline."""
    ca, ra, rt = SH_HEAD
    if ((a - ca) / ra) ** 2 + (t / rt) ** 2 <= 1:
        return True
    ca, ra, rt = SH_BODY
    if ((max(0.0, ca - a)) / ra) ** 2 + (t / rt) ** 2 <= 1:
        return True
    return paws and any(((a - pa) / qa) ** 2 + ((t - pt) / qt) ** 2 <= 1 for (pa, pt, qa, qt) in SH_PAWS)


def shadow_masks(casts, n):
    """Each frame's set of snow pixels in the groundhog's shadow, laid along SHADOW_DIR from
    where it stands: as long as the part of it above the snow (times SHADOW_LEN), so it grows
    as it pops up and shrinks as it ducks, and its paws show while it holds them up."""
    bx, by = GH_X, HOLE[1] + 1.5
    d = math.hypot(*SHADOW_DIR)
    dx, dy = SHADOW_DIR[0] / d, SHADOW_DIR[1] / d
    out = []
    for k in range(n):
        m = set()
        if casts[k]:
            pose, top = casts[k]
            tip = (by - top) * SHADOW_LEN             # the head's tip, px from where it stands
            paws = P[pose].get('arms') == 'up'
            for y in range(int(by) - 10, N):
                for x in range(GH_X - 10, N):
                    qx, qy = x + 0.5 - bx, y + 0.5 - by
                    along = qx * dx + qy * dy
                    if along < 0:
                        continue
                    if shadow_shape(tip - along, qy * dx - qx * dy, paws):
                        m.add((x, y))
        out.append(tidy(m))
    return out


def tidy(m):
    """A shadow's pixels less any specks (under five pixels) the snow's edge cuts off, so it
    lies on the snow as one clean shape."""
    out, seen = set(), set()
    for p in m:
        if p in seen:
            continue
        part, todo = [], [p]
        seen.add(p)
        while todo:
            q = todo.pop()
            part.append(q)
            for (a, b) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                r = (q[0] + a, q[1] + b)
                if r in m and r not in seen:
                    seen.add(r)
                    todo.append(r)
        if len(part) >= 5:
            out.update(part)
    return out


def paint(v):
    n = v.n
    paint_sky(v)
    paint_far(v)
    snow = paint_meadow(v)
    frames, casts = groundhog_frames(n)
    shadows = shadow_masks(casts, n)

    def near_sun(x, y):
        return max(0.0, 1 - math.hypot(x - SUN[0], (y - SUN[1]) * 0.7) / 64)

    def shaded(x, y, k):
        return k is not None and (x, y) in shadows[k % n]

    def lit(x, y, k):
        if (x, y) not in snow:
            return 0.0
        if shaded(x, y, k):
            # the shadow's snow all one blue, a step lighter along its edge
            st, recv = snow[(x, y)]
            edge = any(not shaded(x + a, y + b, k) for (a, b) in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            return ((SHADOW_EDGE if edge else SHADOW_CORE) - st) / max(0.3, recv)
        return SUN_STEPS * (0.85 + 0.25 * near_sun(x, y))

    def warm(x, y, k):
        if (x, y) not in snow or shaded(x, y, k):
            return 0.0
        return 0.32 + 0.85 * near_sun(x, y) ** 1.4
    v.lights.append(lit)
    v.tints.append((warm, SUN_TINT))
    v.anim('groundhog', frames, lit=False)


KEYS = [0, 1, 2, 3, 5, 9, 10, 12]


def zooms():
    """8x zooms of the story's key moments, face and art, and every frame of the face at 4x
    (the kit's strip shows the first 16), beside the kit's sheets."""
    import json
    import pathlib
    from PIL import Image
    from lib import render_frames
    for name, rel in (('zoom-moments.png', 'scene.json'), ('zoom-moments-art.png', 'art/scene.json')):
        sc = json.loads(pathlib.Path(os.path.join(lk.DESIGNS, SLUG, rel)).read_text())
        fr = render_frames(sc)
        cols = 4
        rows_ = (len(KEYS) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * 520 - 8, rows_ * 520 - 8), (40, 40, 40))
        for i, k in enumerate(KEYS):
            im = Image.fromarray(fr[k].astype('uint8')).resize((512, 512), Image.NEAREST)
            sheet.paste(im, ((i % cols) * 520, (i // cols) * 520))
        sheet.save(os.path.join(lk.DESIGNS, SLUG, name))
        if rel == 'scene.json':
            every = Image.new('RGB', (5 * 264 - 8, 4 * 264 - 8), (40, 40, 40))
            for k, f in enumerate(fr):
                im = Image.fromarray(f.astype('uint8')).resize((256, 256), Image.NEAREST)
                every.paste(im, ((k % 5) * 264, (k // 5) * 264))
            every.save(os.path.join(lk.DESIGNS, SLUG, 'frames-all.png'))


# The shared sky's colours behind the clock, kept exact when the palette is fitted.
KEEP = sorted({lk.stops_colour(lk.SKY_TOP, y).upper() for y in range(lk.SKY_TOP[-1][0] + 1)})

if __name__ == '__main__':
    lk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=KEEP)
    zooms()
