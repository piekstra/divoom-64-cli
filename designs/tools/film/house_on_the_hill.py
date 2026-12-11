"""house-on-the-hill: The House on the Hill, the haunted house of Film I: After Dark.

A tall, crooked Victorian mansion on a steep hill in a lightning storm, every plane of
it near black against the storm's blue haze: a tower with an open belfry under a
bent witch's-hat spire, a steep front gable, a mansard roof with a dormer and a widow's
walk, a chimney, a porch. One window, in the gable, glows warm amber and does not move. A path
winds down the hill to a broken iron gate in a leaning fence; a bare, twisted tree stands
on the slope with mist at its foot. Once a loop a forked bolt falls beside the house: for
one frame the whole sky under the thunderhead is cold blue-white and the house is a black
cut-out with every left-hand edge lit, a dimmer frame, a last glow, and it is dark again.
On the flash a colony of bats bursts out of the belfry and wheels away across the sky, and
when it is quiet somebody crosses the lit window.

On the face the storm's ceiling is the dark behind the clock: it runs off the top and the
left of the panel, hangs lowest under the date and thins away over the spire, and its
lobed underside is what the flash lights. Nothing changes behind the clock. The bolt drops
out of the cloud at the left; the spire stands at the right. The art version has no clock to leave room
for, so the house stands nearer the middle, its tower up in the storm clouds, and the bolt
forks across the whole sky.

Drawn flat on the panel: the house is built of letters (mansion()) that LEGEND turns into
materials, the edges that catch the flash are found from its outline (rims()), and the
lit sky is worked out from the distance to the bolt. One strike in a four-second loop.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film_kit as fk  # noqa: E402
from film_kit import M, C, mix, noise  # noqa: E402

SLUG = 'house-on-the-hill'
FRAMES = 20
SPEED = 200
META = {"title": "The House on the Hill", "category": "creative",
        "description": "A crooked old mansion on a hill in a lightning storm, one window lit, "
                       "and bats leaving the tower. #haunted #storm #pixelart"}

# the storm's light each frame: one strike, its dimmer frame, the last glow in the clouds
STRIKE = 4
FLASH = [0.0] * FRAMES
FLASH[STRIKE], FLASH[STRIKE + 1], FLASH[STRIKE + 2] = 1.0, 0.42, 0.14

fk.paint_kit.register_ramps({
    # an old house's painted boards and its slates, and the hill, with only a storm to see them by
    'oldboard': ['#040509', '#070910', '#0B0E18', '#101422', '#161C2E', '#212A42',
                 '#303C5A', '#45547A', '#61769F', '#869FC8', '#B4CBEE'],
    'oldslate': ['#05050A', '#090912', '#0E0E1B', '#141526', '#1B1D33', '#282C49',
                 '#394064', '#525C85', '#707DA8', '#97A6CF', '#C2D0F2'],
    'hill':     ['#04070A', '#070B10', '#0A1017', '#0E161F', '#131D28', '#1C2A38',
                 '#293B4C', '#3C5266', '#577086', '#7C98AE', '#A8C4D8'],
    'gravel':   ['#0A0B10', '#11131A', '#191C26', '#222633', '#2C3140', '#3D4456',
                 '#525B70', '#6E7890', '#919CB4', '#B5C0D6', '#DCE6F6'],
})

WINDOW = ['#FFE9A8', '#FFC860', '#F09A34', '#B4601E']     # the lit window, bright .. its frame
BOLT = ['#FFFFFF', '#DCEBFF', '#9CBEF2']
SKY = [(0, '#0B1020'), (14, '#121C36'), (27, '#1C2B4A'), (38, '#2A4168'), (50, '#3E5E8E'), (60, '#4A6C9E')]
SKY_ART = [(0, '#151F3A'), (14, '#1D2C4D'), (27, '#263A60'), (38, '#304A76'), (48, '#3E5E8E'), (60, '#4A6C9E')]
CLOUD = '#080912'
# the flash's sky, far from the bolt .. beside it
LIT = ['#34496F', '#425F92', '#567AB4', '#7699D2', '#9DBEEE']
DIM = ['#22345A', '#2A4170', '#345088', '#4263A0', '#557CBC']     # the same, a frame later


# ---- the house: in the face's panel pixels; the art version shifts it by (dx, dy)

GROUND = 48                      # the house's lowest row
WIN = (37, 35, 41)               # the lit window: its middle column, its top (the arch) and bottom rows
SPIRE = {5: (55, 55), 6: (55, 55), 7: (55, 55), 8: (56, 56), 9: (56, 57), 10: (57, 58), 11: (58, 59), 12: (58, 59),
         13: (59, 60), 14: (59, 60), 15: (58, 60), 16: (58, 60), 17: (58, 61), 18: (57, 61), 19: (57, 61),
         20: (57, 61), 21: (56, 62), 22: (56, 62), 23: (55, 62), 24: (54, 63)}
# row: its left and right edges; the tip bent over like an old hat's
GABLE = {28: (36, 36), 29: (36, 36), 30: (36, 37), 31: (36, 38), 32: (35, 38), 33: (35, 39), 34: (34, 40), 35: (33, 41),
         36: (33, 41), 37: (32, 42), 38: (31, 43), 39: (31, 43), 40: (30, 44)}     # row: its edges; a crooked point
# letter: (ramp, step in the dark, how squarely it faces the bolt)
LEGEND = {
    'i': ('oldslate', 1.0, 0.2), 'r': ('oldslate', 2.1, 0.22), 'R': ('oldslate', 3.6, 0.6),
    'c': ('oldboard', 1.8, 0.25), 'w': ('oldboard', 3.0, 0.28), 'W': ('oldboard', 4.0, 0.6),
    't': ('oldboard', 4.2, 0.4), 'd': ('oldboard', 1.0, 0.1), 'k': ('oldboard', 0.2, 0.3),
    'p': ('oldboard', 3.6, 0.5),
}


def mansion():
    """The house as {(x, y): letter}: tower, main block, gable, porch, lean-to."""
    px = {}

    def rect(ch, x0, y0, x1, y1):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px[(x, y)] = ch

    # the main block: a mansard roof that sags in the middle, a widow's walk, a crooked chimney
    rect('r', 38, 34, 54, 40)
    rect('r', 38, 33, 41, 33)
    rect('r', 50, 33, 54, 33)
    rect('i', 42, 33, 50, 33)
    for x in (42, 44, 46, 48, 50):
        rect('i', x, 31, x, 32)
    rect('c', 51, 30, 52, 33)
    rect('c', 50, 29, 52, 29)
    rect('c', 50, 28, 50, 28)
    rect('c', 52, 28, 52, 28)
    # its dormer
    for y, x0, x1 in ((35, 47, 47), (36, 46, 48), (37, 45, 49)):
        rect('R', x0, y, x1, y)
    rect('w', 46, 38, 48, 40)
    rect('k', 47, 38, 47, 39)
    rect('t', 38, 41, 54, 41)
    # the porch
    rect('d', 42, 42, 54, 42)
    rect('k', 42, 43, 54, 47)
    rect('d', 48, 43, 49, 47)
    for x in (42, 46, 51):
        rect('p', x, 42, x, 47)
    rect('t', 42, 48, 54, 48)
    # the lean-to on the left
    for y, x0 in ((42, 30), (43, 29), (44, 28), (45, 27)):
        rect('R' if y < 45 else 'r', x0, y, 33, y)
    rect('w', 28, 46, 33, GROUND)
    rect('k', 30, 46, 30, 47)
    # the steep front gable
    rect('w', 32, 41, 42, GROUND)
    rect('W', 32, 41, 32, GROUND)
    for y, (x0, x1) in GABLE.items():
        rect('w', x0, y, x1, y)
        rect('R', x0, y, min(x1, x0 + 1), y)
        rect('r', max(x0 + 1, x1 - 1), y, x1, y)
    for x in (34, 39):
        rect('k', x, 44, x + 1, 46)
    # the tower: its foot, its shaft a pixel off plumb, the belfry, the bent spire
    rect('w', 53, 42, 60, GROUND)
    rect('W', 53, 42, 53, GROUND)
    rect('w', 54, 32, 61, 41)
    rect('W', 54, 32, 54, 41)
    rect('t', 53, 41, 61, 41)
    rect('k', 57, 34, 58, 38)
    rect('k', 56, 43, 57, 46)
    rect('w', 55, 25, 62, 30)
    rect('W', 55, 25, 55, 30)
    rect('d', 55, 25, 62, 25)
    rect('t', 54, 31, 63, 31)
    for x, y in [(x, y) for x in range(57, 61) for y in range(27, 31) if y > 27 or x in (58, 59)]:
        del px[(x, y)]                                   # the belfry is open: sky shows through
    for y, (x0, x1) in SPIRE.items():
        rect('r', x0, y, x1, y)
        rect('R', x0, y, x0 + (x1 - x0) // 4, y)
    return px


def pane(dx, dy):
    """The lit window's pixels."""
    cx, y0, y1 = WIN
    return {(x + dx, y + dy) for y in range(y0, y1 + 1) for x in range(cx - 2, cx + 3) if y > y0 or abs(x - cx) < 2}


def house(v, dx, dy):
    """The mansion and its lit window. Returns its pixels."""
    out = set()
    for (x, y), ch in mansion().items():
        p = (x + dx, y + dy)
        if 0 <= p[0] < 64 and 0 <= p[1] < 64 and v.free(*p):
            v.base.put(*p, M(*LEGEND[ch]))
            out.add(p)
    cx, y0, y1 = WIN
    for (x, y) in pane(dx, dy):
        i, j = x - dx - cx, y - dy - y0
        bar = i == 0 or j == 3
        v.base.put(x, y, C(WINDOW[3] if i == 0 and j == 3 else WINDOW[2] if bar else
                           WINDOW[0] if j in (4, 5) else WINDOW[1]))
    for x in range(cx - 3 + dx, cx + 4 + dx):
        v.base.put(x, y1 + 1 + dy, M('oldboard', 5.0, 0.4))            # its sill
    return out


# ---- the hill

def crest(x, dx, dy):
    """The row the hill starts at in column x: the house's ground, falling away steeply at its sides."""
    left, right = 27 + dx, 62 + dx
    d = left - x if x < left else x - right if x > right else 0
    foot = 60 if x < left else 58
    return min(foot, GROUND + 1 + dy + (0.75 * d if d < 12 else 9 + 0.3 * (d - 12)))


# the path from the porch to the gate, as (0 at the top .. 1 at the bottom, column, width)
PATH = [(0, 49, 2), (0.12, 45.5, 2), (0.25, 40, 2.4), (0.36, 36, 2.8), (0.48, 34.5, 3), (0.6, 36, 3.6),
        (0.74, 38.5, 4.4), (0.88, 37, 5.4), (1, 34, 7)]


def path_at(t):
    for (t0, x0, w0), (t1, x1, w1) in zip(PATH, PATH[1:]):
        if t0 <= t <= t1:
            u = (t - t0) / (t1 - t0)
            return x0 + (x1 - x0) * u, w0 + (w1 - w0) * u
    return None


def hill(v, dx, dy):
    out = set()
    for x in range(64):
        top = int(round(crest(x, dx, dy)))
        for y in range(top, 64):
            d = y - top
            v.base.put(x, y, M('hill', 3.4 if d == 0 else 2.6 if d < 3 else 2.0, 0.7 if d == 0 else 0.34))
            out.add((x, y))
    y0 = GROUND + 1 + dy
    for y in range(y0, 64):
        c, w = path_at((y - y0) / (63 - y0))
        for x in range(64):
            if abs(x + 0.5 - c - dx) <= w / 2 and (x, y) in out:
                v.base.put(x, y, M('gravel', 3.2, 0.5))
    return out


# ---- what stands on it

def line(x0, y0, x1, y1):
    n = int(max(abs(x1 - x0), abs(y1 - y0)))
    return [(int(round(x0 + (x1 - x0) * i / max(1, n))), int(round(y0 + (y1 - y0) * i / max(1, n))))
            for i in range(n + 1)]


TREE = [  # limbs as (points, width): a twisted trunk and bare, clawing branches
    ([(8, 62), (9, 58), (11, 54), (9, 50), (10, 46)], 2),
    ([(7, 62), (8, 60)], 1), ([(11, 61), (11, 58)], 1),
    ([(9, 51), (5, 48), (3, 44), (5, 41), (3, 38)], 1),
    ([(3, 44), (1, 42)], 1),
    ([(10, 46), (8, 43), (9, 39), (7, 36)], 1),
    ([(11, 47), (14, 44), (13, 41), (16, 39)], 1),
    ([(13, 41), (12, 38)], 1),
]


def tree(v):
    """The bare tree. Returns its pixels."""
    out = set()
    for pts, w in TREE:
        for (a, b) in zip(pts, pts[1:]):
            out |= {(x + i, y) for (x, y) in line(*a, *b) for i in range(w)}
    for (x, y) in out:
        v.base.put(x, y, M('oldboard', 0.8, 0.12))
    return out


def gate(v, dx):
    """Two stone posts, one leaf hanging crooked and the other gone, and a leaning fence of
    spears. Returns its pixels."""
    out = {}
    iron = M('iron', 0.6, 0.2)
    posts = (23 + dx, 43 + dx)

    def spear(x, top, lean=0):
        for y in range(top, 64):
            out[(x + int(round(lean * (63 - y) / 8)), y)] = iron
    for i, x in enumerate(range(posts[0] - 4, -3, -4)):
        if not 5 < x < 13:                                             # none where the tree stands
            spear(x, 56 + (0, 0, 1, 0, 2, 0)[i % 6], lean=(0, 0, -1, 0, -2, 0)[i % 6])
    for i, x in enumerate(range(posts[1] + 6, 66, 4)):
        if i != 2:                                                     # one is missing
            spear(x, 56 + (0, 1, 0, 0, 2, 0)[i % 6], lean=(0, 1, 0, 0, 1, 0)[i % 6])
    for x in range(64):
        if x < posts[0] or x > posts[1] + 2:
            out[(x, 59)] = iron
    # the one leaf, off its top hinge and dragging
    for i in range(9):
        x, sag = posts[0] + 3 + i, i // 3
        for y in range(56 + sag, 64):
            if y in (57 + sag, 61 + sag) or (i % 2 == 1 and y <= 62 + sag):
                out[(x, y)] = iron
    for px in posts:
        for y in range(54, 64):
            for i in range(3):
                out[(px + i, y)] = M('oldboard', 4.4 if i == 0 else 3.2 if i == 1 else 2.0, 0.7 if i == 0 else 0.2)
        for i in range(-1, 4):
            out[(px + i, 54)] = M('oldboard', 4.8 if i < 1 else 3.2, 0.5)
        out[(px + 1, 53)] = M('oldboard', 4.0, 0.5)
        out[(px + 1, 52)] = M('oldboard', 4.0, 0.5)
    out = {p: m for p, m in out.items() if 0 <= p[0] < 64 and 0 <= p[1] < 64}
    for (x, y), m in out.items():
        v.base.put(x, y, m)
    return set(out)


# ---- the sky

# The storm clouds, as ellipses: centre, half width, half height; a later one lies in front. The
# face's are one ceiling behind the clock: it steps down from the left edge to its lowest under
# the date, and back up to a wisp over the spire. The art version's are a bank along the top
# and loose rags.
FACE_CLOUD = [(26, 0, 26, 12), (24, 8, 27, 12), (28, 18, 18, 10),
              (11.5, 23.5, 5, 5), (19, 26, 5, 5), (25.5, 25.5, 4, 3.2), (31.5, 25.5, 5, 5), (39, 25, 4.5, 4.2),
              (44, 23.5, 4, 4), (47, 18, 4.5, 4.5), (49.5, 12, 4, 4), (50, 6.5, 4, 4),
              (9, 17, 4.5, 4.5), (5, 10.5, 4.5, 5), (0.5, 7, 4, 4.5), (4, 1, 9, 7),
              (53, 1, 3.5, 3.5), (58, 0.5, 4, 3.2), (63, 0, 3.5, 3.6)]
ART_CLOUD = [(6, 0, 12, 7), (19, 1, 10, 9), (32, 0, 10, 6), (42, 0, 8, 7), (60, 0, 9, 8),
             (62, 17, 8, 3), (57, 19, 5, 2.4), (3, 18, 9, 3), (11, 20, 7, 2.4), (34, 21, 5, 2.4), (39, 22, 6, 2)]


def billows(art, x, y):
    """Where pixel (x, y) is in the clouds: None outside them, 'edge' on a billow's underside,
    'body' in the dark of it."""
    part = None
    for cx, cy, rx, ry in (ART_CLOUD if art else FACE_CLOUD):
        d = math.hypot((x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry)
        if d <= 1:
            part = 'body' if d < 0.8 or y < cy else 'edge'
    return part


def sky(v):
    """The storm sky and the cloud in it. Returns the cloud's pixels."""
    cloud = set()
    for y in range(64):
        for x in range(64):
            c = fk.stops_colour(SKY_ART if v.art else SKY, y)
            if not v.art and y < 34:
                c = mix(c, '#2C4272', 0.75 * (1 - y / 34))    # the sky beside the cloud, so the spire shows against it
            part = billows(v.art, x, y)
            if part:
                cloud.add((x, y))
                c = mix(c, CLOUD, 0.8 if part == 'body' else 0.66)
            v.back.put(x, y, C(c))
    return cloud


def lump(x, y, scale=7.0):
    """Smooth 2-D noise, 0..1: the uneven body of the storm the flash lights."""
    gx, gy = x / scale, y / scale * 1.5
    x0, y0 = math.floor(gx), math.floor(gy)
    tx, ty = gx - x0, gy - y0
    tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
    top = noise(x0, y0, 5) * (1 - tx) + noise(x0 + 1, y0, 5) * tx
    low = noise(x0, y0 + 1, 5) * (1 - tx) + noise(x0 + 1, y0 + 1, 5) * tx
    return top * (1 - ty) + low * ty


# ---- the lightning

FACE_BOLT = [[(2, 11), (4, 16), (2, 20), (6, 24), (2, 31), (6, 35), (3, 42), (6, 45), (4, 55)],
             [(6, 24), (9, 28), (8, 30), (12, 34)], [(6, 35), (12, 39), (11, 41), (15, 45)]]
ART_BOLT = [[(25, -1), (22, 6), (27, 11), (19, 19), (22, 22), (14, 30), (17, 33), (9, 43), (10, 54)],
            [(27, 11), (34, 14), (33, 17), (38, 20)], [(19, 19), (10, 22), (9, 25), (3, 29)],
            [(14, 30), (6, 34), (5, 37)]]


def bolt_pixels(bolt):
    """The bolt's main channel and its forks, as two sets of pixels."""
    sets = []
    for pts in bolt:
        s = set()
        for a, b in zip(pts, pts[1:]):
            s |= set(line(*a, *b))
        sets.append(s)
    return sets[0], set().union(*sets[1:])


def flash(v, cloud, main, forks, rims):
    """The strike, frame by frame, over everything but the clock's own sky: the lit sky, the
    cloud's bright edge, the rims of the house and the hill, the bolt."""
    covered = set(v.base.px)

    def quiet(x, y):
        return not v.art and fk.near_calm(x, y)

    def depth(x, y):
        """How many pixels in from the clear sky a pixel of cloud is (3: that or more)."""
        for r in (1, 2):
            if any((x + a, y + b) not in cloud for a in range(-r, r + 1) for b in range(-r, r + 1)
                   if 0 <= x + a < 64 and 0 <= y + b < 64):
                return r
        return 3

    def opening(x, y):
        """How much of the flash a pixel of sky shows: all of it, but easing off toward the
        clear sky beside the clock, which must stay as it is."""
        q = (max(10, min(54, x)), min(27, y))
        if v.art or q in cloud:
            return 1.0
        return min(1.0, max(abs(x - q[0]), abs(y - q[1])) / 4)

    dist = {}
    for x in range(64):
        for y in range(64):
            dist[(x, y)] = min(math.hypot(x - bx, (y - by) * 0.8) for bx, by in main)
    frames = []
    for k in range(v.n):
        lv = FLASH[k]
        f = {}
        if lv > 0:
            for x in range(64):
                for y in range(64):
                    if quiet(x, y):
                        continue
                    d = dist[(x, y)]
                    near = math.exp(-d / 13) + 0.28 * (lump(x, y) - 0.5)
                    if (x, y) in covered:
                        if (x, y) in rims:
                            p = v.base.get(x, y)
                            a = lv * rims[(x, y)] * (0.5 + 0.45 * math.exp(-d / 30))
                            f[(x, y)] = mix(v.colour(p, x, y, 0), '#CFE0FB' if lv > 0.9 else '#86AEF2', a)
                        continue
                    under = v.back.get(x, y)[1]
                    if (x, y) in cloud:
                        deep = depth(x, y)
                        if deep == 1:                       # its edge, the next pixel in, and the body
                            a = max(0.3, 0.35 + 0.5 * near)
                        elif v.art:
                            a = 0.18
                        else:
                            off = max(0, 10 - x, y - 27, x - 54)          # pixels clear of the still part
                            a = (0.24 if deep == 2 else 0.1) * (0.5 + near) * min(1.0, off / 4)
                        c = mix(under, '#A4C0EC' if lv > 0.9 else '#6E9AE4', lv * a)
                    else:
                        i = max(0, min(len(LIT) - 1, int(near * 5.5)))
                        c = LIT[i] if lv > 0.9 else DIM[i] if lv > 0.3 else mix(under, DIM[i], 0.45)
                        c = mix(under, c, opening(x, y))
                    f[(x, y)] = c
            for (x, y) in forks | main:
                if (x, y) in covered or quiet(x, y) or not (0 <= x < 64 and 0 <= y < 64):
                    continue
                if not v.art and (x, y) in cloud:                  # it drops out of the cloud's underside
                    continue
                if lv > 0.9:
                    f[(x, y)] = BOLT[0] if (x, y) in main else BOLT[1]
                    if (x, y) in main and (x + 1, y) not in covered and not quiet(x + 1, y) and x < 63:
                        f[(x + 1, y)] = BOLT[1]
                elif lv > 0.3 and (x, y) in main:
                    f[(x, y)] = BOLT[2]
        frames.append(f)
    v.anim('flash', frames, role='light', lit=False)


def rims(v, solid):
    """Edges that face the bolt: {pixel: how strongly}, for pixels of `solid` with sky to
    their left (full) or above them (less), but not down a slope that faces away."""
    out = {}
    covered = set(v.base.px)
    for (x, y) in solid:
        if x == 0 or (x, y) not in covered:
            continue
        if (x - 1, y) not in covered:
            out[(x, y)] = 1.0
        elif (x, y - 1) not in covered and (x + 1, y) in covered:
            out[(x, y)] = 0.6
    return out


# ---- the bats

BATS = {3: (["#.#", ".#."], ["###", ".#."]),
        5: (["#...#", "##.##", "..#.."], ["..#..", "#####", "#.#.#"]),
        7: (["#.....#", "##...##", ".#####.", "...#..."], ["..#.#..", ".#####.", "##.#.##", "#.....#"])}
# each bat: where it is at some frames (frame, x, y), curving between, and its size first and last
FACE_FLIGHTS = [
    ([(4, 50, 31), (6, 37, 31), (8, 27, 35), (10, 20, 40), (12, 20, 46), (14, 26, 41), (16, 21, 34), (18, 7, 32),
      (19.9, -8, 34)], (5, 7)),
    ([(4, 57, 30), (6, 46, 31), (8, 33, 32), (10, 23, 32), (12, 11, 33), (14, -5, 35)], (3, 7)),
    ([(5, 57, 30), (8, 41, 31), (11, 30, 33), (14, 20, 32), (16, 9, 31), (18, -5, 33)], (3, 5)),
    ([(4, 62, 29), (5, 66, 26)], (3, 3)),
    ([(5, 61, 31), (6, 63, 36), (7, 67, 40)], (3, 5)),
]
ART_FLIGHTS = [
    ([(4, 41, 21), (5, 34, 20), (7, 24, 24), (10, 19, 30), (13, 10, 25), (16, -4, 27)], (5, 7)),
    ([(4, 48, 25), (6, 40, 24), (8, 31, 17), (11, 22, 18), (14, 13, 12), (17, 2, 13), (19, -5, 9)], (3, 7)),
    ([(5, 48, 25), (7, 38, 23), (10, 26, 18), (13, 19, 27), (16, 10, 32), (19.5, -7, 25)], (3, 5)),
    ([(4, 56, 24), (6, 60, 30), (8, 58, 37), (10, 60, 41), (12, 68, 38)], (3, 7)),
    ([(5, 53, 24), (7, 58, 27), (10, 61, 18), (12, 57, 11), (14, 60, 4), (15, 64, -2)], (3, 5)),
]


def along(pts, k):
    """Where a flight is at frame k (Catmull-Rom through its points), or None before and after."""
    if not pts[0][0] <= k <= pts[-1][0]:
        return None
    i = max(j for j in range(len(pts) - 1) if pts[j][0] <= k)
    p0, p1, p2, p3 = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(len(pts) - 1, i + 2)]
    t = (k - p1[0]) / (p2[0] - p1[0])
    return tuple(0.5 * (2 * p1[a] + (p2[a] - p0[a]) * t + (2 * p0[a] - 5 * p1[a] + 4 * p2[a] - p3[a]) * t * t
                        + (3 * p1[a] - p0[a] - 3 * p2[a] + p3[a]) * t ** 3) for a in (1, 2))


def bats(v, flights):
    frames = []
    for k in range(v.n):
        f = {}
        for i, (pts, (small, big)) in enumerate(flights):
            at = along(pts, k)
            if at is None:
                continue
            size = small + (big - small) * (k - pts[0][0]) / (pts[-1][0] - pts[0][0])
            size = min(BATS, key=lambda s: abs(s - size))
            pose = BATS[size][(k + i) % 2]
            x0, y0 = int(round(at[0])) - size // 2, int(round(at[1])) - len(pose) // 2
            for j, row in enumerate(pose):
                for m, ch in enumerate(row):
                    x, y = x0 + m, y0 + j
                    if ch == '#' and 0 <= x < 64 and 0 <= y < 64 and (v.art or not fk.in_calm(x, y)):
                        f[(x, y)] = '#04050A'
        frames.append(f)
    v.anim('bats', frames, lit=False)


# ---- the window, the mist

def passer(v, dx, dy):
    """Somebody crosses the lit window, once, when the storm is quiet again."""
    frames = [dict() for _ in range(v.n)]
    cx, y0, y1 = WIN
    lit = pane(dx, dy)
    for i in range(6):
        hx = cx - 3 + i + dx
        for (x, y) in lit:
            j = y - dy - y0
            if (hx <= x <= hx + 1 and j >= 2) or (x == hx - 1 and j >= 4):      # its head, then a shoulder
                frames[11 + i][(x, y)] = '#2E140C'
    v.anim('passer', frames, role='light', lit=False)


MIST_TOP = 54


def mist(v, ground, keep_off):
    """Mist lying on the low ground behind the fence, creeping right to left."""
    frames = []
    for k in range(v.n):
        f = {}
        for (x, y) in ground:
            if (x, y) in keep_off or y < MIST_TOP:
                continue
            t = 2 * math.pi * (x / 64 + k / v.n)
            top = MIST_TOP + 2.2 + 1.1 * math.sin(t) + 0.9 * math.sin(2 * t + 2.6)
            if y >= top:
                f[(x, y)] = 0.2 if y < top + 1.4 else 0.4 if y < 61 else 0.28
        frames.append(f)
    v.anim('mist', fk.over(v, frames, lambda k, x, y: mix('#5C769E', '#A9C4EC', FLASH[k])), role='light', lit=False)


# ---- the picture

def paint(v):
    dx, dy = (-9, -4) if v.art else (0, 1)
    cloud = sky(v)
    ground = hill(v, dx, dy)
    trees = tree(v)
    hs = house(v, dx, dy)
    iron = gate(v, dx)
    # the lit window's warmth on the boards round it
    warm = fk.glow(WIN[0] + dx, (WIN[1] + WIN[2]) / 2 + dy, 11, 1.0)
    v.tints.append((lambda x, y, k: 0.55 * warm(x, y, k) if (x, y) in hs else 0.0, fk.GLOW['lamp']))
    # the flash on whatever faces it
    v.lights.append(lambda x, y, k: 6.0 * FLASH[k])
    edge = rims(v, hs | ground)
    main, forks = bolt_pixels(ART_BOLT if v.art else FACE_BOLT)
    mist(v, ground, trees | iron | hs)
    flash(v, cloud, main, forks, edge)
    passer(v, dx, dy)
    bats(v, ART_FLIGHTS if v.art else FACE_FLIGHTS)


if __name__ == '__main__':
    fk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
