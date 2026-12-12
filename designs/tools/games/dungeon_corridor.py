"""dungeon-corridor: Dungeon Corridor, an old dungeon seen in first person. A stone passage
runs away from us a square at a time, its walls stepping back at each pier to a crossing at
the far end. Two torches on iron brackets light the near walls, the damp streaks down them,
the moss at their feet and the flagstones; their light falls off into the dark overhead. A
third, out of sight round the corner, warms the crossing's back wall, and in front of it
stands a closed chest. For four seconds nothing stirs but the flames. Then a hooded figure
glides through the crossing behind the chest, its shadow trailing on the wall; when it has
gone, the chest's gold band glints, and the passage is quiet again.

The passage is worked out in three dimensions: each pixel's ray meets a wall, the floor or
the ceiling, which gives the stone it lands on and how far it is from each torch. Our own
stones, chest and figure. On the face the ceiling fades to black behind the clock; the art
version shows it, its stone ribs, and a small compass reading N.

Kept slow: the flames hold each of five poses for four frames (0.8 s), in an order that does
not repeat within the loop (9.6 s), and their light on the walls swells and sinks over
several seconds. The figure is darker than everything behind it, so a pixel it crosses dims
once and comes back once."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import games_kit as gk  # noqa: E402
from games_kit import C, N, mix, noise, sprite, at  # noqa: E402

SLUG = 'dungeon-corridor'
FRAMES = 48
SPEED = 200
META = {"title": "Dungeon Corridor", "category": "creative",
        "description": "A torchlit dungeon corridor in first person: a treasure chest waits at the far end, and a "
                       "hooded shadow glides past behind it. #dungeon #retrogaming #pixelart"}

# ---- the passage, in units of half its width: we look along z from the origin

VX, VY, F = 31.5, 37.5, 32.0          # the vanishing point, and pixels a unit at z = 1
FLOOR, CEIL = -0.9, 1.35
PIERS = ((1.66, 1.82), (2.36, 2.58), (3.16, 3.4))  # bands of z where a pier stands out from the wall
MOUTH, BACK = 3.4, 4.6                # the passage opens into the crossing; the crossing's back wall
COURSE, BLOCK = 0.375, 0.56           # a stone's height and length

TORCH_Z, TORCH_Y = 1.3, 0.22
TORCHES = ((-0.86, TORCH_Y, TORCH_Z), (0.86, TORCH_Y, TORCH_Z))
HIDDEN = (1.7, 0.3, 3.75)           # the torch round the corner, to the right

# The flames hold a pose for HOLD frames: each torch's order of the five poses over the loop, the
# right one changing two frames after the left.
HOLD = 4
ORDER = ((0, 1, 3, 2, 4, 1, 0, 3, 4, 2, 1, 4), (2, 4, 0, 1, 2, 3, 0, 4, 3, 1, 0, 3))


def swell(k, side):
    """A torch's strength: a slow breath over the loop with a smaller one, 4.8 s long, in it."""
    u = k / FRAMES - side * 0.37
    return 0.93 + 0.045 * math.cos(2 * math.pi * u) + 0.025 * math.cos(4 * math.pi * u + 1.1)

# ---- the stone's colours, darkness to full torchlight: cold when dim, warm when lit

STONE = ['#050409', '#0A0910', '#110F19', '#191623', '#231E2C', '#302732', '#413237', '#553F3A', '#6D503F', '#886546',
         '#A57E51', '#C29A62', '#DAB67A']
FLAG = ['#050409', '#09080F', '#0F0D16', '#16131E', '#1F1A26', '#2A222B', '#392C2F', '#4B3832', '#604736', '#78593D',
        '#926E47', '#AC8756', '#C4A169']
DAMP = ['#040509', '#080A10', '#0C1118', '#121A22', '#19242B', '#223033', '#2E3D3A', '#3D4B3F', '#4F5A45', '#66694B',
        '#807C55', '#9D9464', '#B8AE78']
MOSS = ['#040806', '#07100A', '#0B190E', '#102512', '#163216', '#1E421A', '#29541E', '#386722', '#4A7C28', '#609130',
        '#7AA63C', '#96BA4C', '#B2CC62']
DARK = '#05050B'


def patch(a, b, seed, scale):
    """Smooth noise over a surface, 0..1."""
    a, b = a / scale, b / scale
    i, j = math.floor(a), math.floor(b)
    s, t = (w * w * (3 - 2 * w) for w in (a - i, b - j))
    top = noise(i, j, seed) * (1 - s) + noise(i + 1, j, seed) * s
    low = noise(i, j + 1, seed) * (1 - s) + noise(i + 1, j + 1, seed) * s
    return top * (1 - t) + low * t


def cast(x, y):
    """What pixel (x, y) sees: (surface, the point hit). left, right, floor, ceiling; back: the
    crossing's far wall."""
    dx, dy = (x - VX) / F, (VY - y) / F
    z, kind = BACK, 'back'
    if abs(dx) * MOUTH > 1.0:
        z, kind = 1.0 / abs(dx), 'left' if dx < 0 else 'right'
    if dy and (CEIL if dy > 0 else FLOOR) / dy < z:
        z, kind = (CEIL if dy > 0 else FLOOR) / dy, 'ceiling' if dy > 0 else 'floor'
    return kind, (dx * z, dy * z, z)


def stone_at(kind, p):
    """Which stone of the surface a point is on."""
    X, Y, Z = p
    if kind in ('left', 'right'):
        row = int((Y - FLOOR) / COURSE)
        for i, (a, b) in enumerate(PIERS):
            if a <= Z <= b:
                return ('pier', i, row)
        return (kind, row, math.floor(Z / BLOCK + (row % 2) / 2 + (0.2 if kind == 'left' else 0.45)))
    if kind == 'back':
        row = int((Y - FLOOR) / COURSE)
        return (kind, row, math.floor(X / 0.62 + (row % 2) / 2))
    if kind == 'ceiling' and any(a <= Z <= b for a, b in PIERS):
        return ('rib', math.floor(X / 0.5 + 0.5))
    row = math.floor(Z / 0.45)
    return (kind, row, math.floor(X / 0.6 + (row % 2) / 2))


NORMAL = {'left': (1, 0, 0), 'right': (-1, 0, 0), 'floor': (0, 1, 0), 'ceiling': (0, -1, 0), 'back': (0, 0, -1)}


def lit_by(p, kind, lamp, reach, soft=0.45):
    """How strongly a lamp lights a point: 1 beside it, falling with distance, less edge-on."""
    d = [a - b for a, b in zip(lamp, p)]
    r = math.sqrt(sum(a * a for a in d)) or 1e-6
    face = max(0.0, sum(a * b for a, b in zip(d, NORMAL[kind])) / r)
    return (soft + (1 - soft) * face) / (1 + (r / reach) ** 2)


def survey():
    """The passage once: {pixel: (ramp, its step unlit, the near torches' light, the far one's)}."""
    seen = {(x, y): cast(x, y) for x in range(-1, N + 1) for y in range(-1, N + 1)}
    out = {}
    for y in range(N):
        for x in range(N):
            kind, p = seen[(x, y)]
            X, Y, Z = p
            stone = stone_at(kind, p)
            px = F / Z                                     # pixels a unit here

            def other(dx, dy):
                q = seen[(x + dx, y + dy)]
                return q[0] == kind and stone_at(*q) != stone
            toward = -1 if kind == 'left' or (kind != 'right' and x > VX) else 1
            ramp, step = STONE, 1.6
            tone = noise(hash_of(stone), 3, 1)
            calm = 0.45 if Z > 1.84 else 1.0               # far stones are small: less between them
            step += (-0.9, -0.3, 0.2, 0.8)[int(tone * 4)] * calm
            wall = kind in ('left', 'right', 'back')
            distant = kind in ('left', 'right') and Z > 1.84
            # down the passage the walls keep only their courses and the dark line behind each pier
            joint = other(0, -1) or (other(toward, 0) and not (distant and stone[0] == kind
                                                               and stone_at(*seen[(x + toward, y)])[0] == kind))
            if kind in ('floor', 'ceiling'):
                ramp = FLAG
                step -= 0.2 if kind == 'floor' else 1.2
            if stone[0] in ('pier', 'rib'):
                step += 1.6
            # the stone's lit upper edge and its shaded foot, where it is big enough to show them
            if wall and not joint and COURSE * px > 5.5:
                if other(0, -2) if y > 0 else False:
                    step += 0.9
                if other(0, 1):
                    step -= 0.7
            if kind == 'floor' and not joint and Z < 2 and other(0, 1):
                step -= 0.6
            if joint:
                step -= 2.4 * (0.6 if Z > 1.84 else 1.0)
            # water has run down the wall from the ceiling in streaks, and stands in patches
            if kind in ('left', 'right'):
                w = patch(Z * 1.0, Y * 0.25, 11 if kind == 'left' else 23, 0.17)
                if w > 0.68 and not distant and Y > -0.45 + 1.2 * noise(math.floor(Z / 0.09), 7, 4):
                    ramp = DAMP
                    step -= 0.8
            if kind == 'floor' and patch(X, Z * 1.4, 31, 0.5) > 0.66:
                ramp = DAMP
            # moss at the walls' feet and in the joints above it
            if kind in ('left', 'right', 'back') and stone[0] != 'rib':
                high = (Y - FLOOR) / COURSE
                g = patch(Z if kind != 'back' else X, Y * 0.8, 47 if kind == 'left' else 53, 0.22)
                if high < 1.5 * g - 0.5 or (joint and not distant and high < 2.2 and g > 0.56):
                    ramp = MOSS
                    step += 0.5
            if kind == 'floor' and 1 - abs(X) < 0.34 * patch(Z, X, 61, 0.16) - 0.1 and Z < MOUTH:
                ramp = MOSS
            # the crease where the surfaces meet
            if kind in ('floor', 'ceiling') and Z < MOUTH and 1 - abs(X) < 0.6 / px:
                step -= 1.5
            # the corner where the passage opens, worn pale
            near = tuple(lit_by(p, kind, t, 0.95 if kind == 'floor' else 0.62) if Z < MOUTH else 0.0 for t in TORCHES)
            far = 0.0
            if Z > MOUTH:
                far = 0.36 + 0.6 * lit_by(p, kind, HIDDEN, 1.3, 0.5)
            elif kind != 'back':
                far = 0.3 * max(0.0, 1 - (MOUTH - Z) / 1.3)   # what spills back down the passage
            out[(x, y)] = (ramp, step, near, far, kind)
    return out


def hash_of(stone):
    return sum((i * 37 + 11) * (ord(str(s)[0]) if isinstance(s, str) else s + 5) for i, s in enumerate(stone)) % 997


CORRIDOR = survey()
CROSSING = {q for q in CORRIDOR if abs(q[0] - VX) / F * MOUTH <= 1.0
            and FLOOR <= (VY - q[1]) / F * MOUTH <= CEIL}


def shade(q, levels, dim=1.0):
    ramp, step, near, far, _ = CORRIDOR[q]
    s = step + 12.5 * sum(a * b for a, b in zip(near, levels)) + 12.0 * far
    s = min(s, 11.4 + 0.15 * (s - 11.4)) if s > 11.4 else s
    s = 0.5 + (s - 0.5) * dim
    return ramp[max(0, min(len(ramp) - 1, int(s + 0.5)))]


# ---- the torches: an iron bracket on the wall and five held flames

BRACKET = sprite(['iIIIIi',
                  '.iIIi.',
                  '..bB..',
                  'i.bB..',
                  'iiIIi.',
                  'i.bB..',
                  'i.bh..',
                  '..h...'], {'i': '#1A1822', 'I': '#4A4450', 'b': '#8A5426', 'B': '#B8783A', 'h': '#4A2A16'})
FLAME = {'r': '#C8400E', 'o': '#F47A18', 'y': '#FFB830', 'Y': '#FFE27A', 'w': '#FFF8D8'}
FLAMES = [sprite(r, FLAME) for r in (
    ['..o...', '..oo..', '.royo.', '.oyyo.', 'royYyr', 'oyYwyo', 'oyYwyo', '.oyYo.'],
    ['......', '...o..', '..oo..', '.oyyo.', 'royYo.', 'oyYwyo', 'oyYwyo', '.oyYo.'],
    ['...o..', '..oo..', '..oyr.', '.oyyo.', 'royYyo', 'oyYwyo', 'oyYwyo', '.oyYo.'],
    ['......', '..o...', '..oo..', '.royo.', '.oyYyr', 'oyYwyo', 'oyYwyo', '.oyYo.'],
    ['......', '..o...', '.roo..', '.oyyo.', 'royYyo', 'oyYwyo', 'oyYwyo', '.oyYo.'])]


def pose(k, side):
    return ORDER[side][(k + 2 * side) % FRAMES // HOLD]


def torch(k, side):
    """A torch on the left wall (side 0) or the right, mirrored."""
    x, y = (4, 31) if side == 0 else (54, 31)
    return {**at(BRACKET, x, y, flip=side == 1), **at(FLAMES[pose(k, side)], x, y - 8, flip=side == 1)}


# ---- the chest, the figure and the glint

CHEST = sprite(['..dGbbbbGd..',
                '.dbGBBBBGbd.',
                'dbBGBBBBGBbd',
                'dbbGbbbbGbbd',
                'gGGYGYYGYGGg',
                'kkkgkYYkgkkk',
                'dbBGBggBGBbd',
                'dbbGbbbbGbbd',
                'dddgddddgddd'],
               {'d': '#3A1C10', 'b': '#7A4220', 'B': '#A8642E', 'G': '#D89A30', 'g': '#8A5A1C', 'Y': '#FFDC6C',
                'k': '#0E0709'})
CHEST_AT = (26, 40)

HOOD, CLOAK, FOLD, EDGE = '#17111A', '#0C080F', '#20171F', '#4E3428'
FIGURE = sprite(['...dd....',
                 '..dddde..',
                 '..ddkkfe.',
                 '.ddkkkke.',
                 '.ddkkkke.',
                 '.dddkkfe.',
                 '.ddddkfe.',
                 '.dddddffe',
                 'dddkdddfe',
                 'ddkdddkfe',
                 'ddkdddkfe',
                 'ddkdddkfe',
                 'ddkdddkfe',
                 'dkddddkfe',
                 'dkdddkdfe',
                 'dkdddkdfe',
                 'dkdddkdfe'], {'d': HOOD, 'k': CLOAK, 'f': FOLD, 'e': EDGE})
FIG_Y, STEP, ENTER = 28, 2, 20        # its top row, its stride a frame, the frame it sets off
GLINT_AT, GLINT_START = (34, 41), 34
GLINT = (0.25, 0.5, 0.8, 1.0, 1.0, 0.75, 0.5, 0.25)


def figure(k):
    """The figure in frame k and the shadow it trails on the back wall."""
    x = 12 + STEP * (k - ENTER)
    body = {p for p in at(FIGURE, x, FIG_Y)} & CROSSING
    # swept back from the figure, so no sliver of lit wall flashes between the two
    trail = {(a - i, b) for a, b in at(FIGURE, x, FIG_Y) for i in range(1, 6)}
    trail = {p for p in trail if p in CROSSING and CORRIDOR[p][4] == 'back'} - body
    return {p: c for p, c in at(FIGURE, x, FIG_Y).items() if p in body}, trail


def glint(f, k):
    """The chest's gold band catches the light: a small star that swells and fades."""
    age = (k - GLINT_START) % FRAMES
    if age >= len(GLINT):
        return
    s = GLINT[age]
    x, y = GLINT_AT
    for dx, dy, a in ((0, 0, 1.0), (1, 0, .6), (-1, 0, .6), (0, 1, .6), (0, -1, .6),
                      (2, 0, .28), (-2, 0, .28), (0, 2, .28), (0, -2, .28)):
        q = (x + dx, y + dy)
        f[q] = mix(f[q], '#FFF6D0', a * s)


def compass(f):
    """The art version's compass: an N on a little brass plate, with a needle's point over it."""
    for y in range(1, 11):
        for x in range(27, 37):
            edge = (x in (27, 36)) + (y in (1, 10))
            if edge == 2:
                continue
            f[(x, y)] = ('#7A5420' if y == 10 or x == 36 else '#B8842E') if edge else '#120E18'
    f.update({(31, 0): '#F4C850', (32, 0): '#F4C850'})
    f.update(gk.text('N', 30, 3, '#FFE8A0'))


# ---- the picture

def compose(k, art):
    """Frame k, flat."""
    levels = [swell(k, s) for s in (0, 1)]
    f = {q: shade(q, levels) for q in CORRIDOR}
    body, trail = figure(k)
    for q in trail:
        f[q] = shade(q, levels, 0.74)
    f.update(body)
    # the chest, and the dark it stands in
    cx, cy = CHEST_AT
    for x in range(cx - 1, cx + 13):
        for y in (cy + 8, cy + 9):
            f[(x, y)] = mix(f[(x, y)], '#000000', 0.5)
    f.update(at(CHEST, cx, cy))
    glint(f, k)
    if art:
        compass(f)
    return f


def veil(x, y):
    """How far the ceiling has sunk into the dark on the face: all of it behind the clock, easing
    off down the passage and toward the walls, so it has no edge."""
    side = max(0.0, 14 - x, x - 49) / 15
    down = max(0.0, y - 22) / 8
    a = max(0.0, 1 - math.hypot(side, down))
    return a * a * (3 - 2 * a)


def paint(v):
    frames = [compose(k, v.art) for k in range(FRAMES)]
    if not v.art:
        first = dict(frames[0])
        for f in frames:
            for q in f:
                if gk.near_calm(*q):
                    f[q] = first[q]                       # nothing changes beside the clock
                a = veil(*q)
                if a:
                    f[q] = mix(f[q], DARK, round(a * 12) / 12)
    for k, f in enumerate(frames):
        f.update({**torch(k, 0), **torch(k, 1)})
    still = {q for q in frames[0] if all(f[q] == frames[0][q] for f in frames)}
    for q in frames[0]:
        v.back.put(*q, C(frames[0][q]))                   # the whole panel, so it has no edge by the clock
    moving = [{q: c for q, c in f.items() if q not in still} for f in frames]
    v.anim('passage', moving, role='light', lit=False)


if __name__ == '__main__':
    _, problems, code = gk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    gk.finish(problems, code)
