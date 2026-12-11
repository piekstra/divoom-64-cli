"""love-letters: a red mailbox by a cottage's garden on a winter evening in Valentine's week,
so stuffed with letters that its flap will not close.

The mailbox is our own: a round-topped box of glossy red enamel on a wooden post, a slot
across its front under a hinged brass flap, a brass knob below, a line of snow along its
crown; no postal service's shape, crest, colours or lettering. Pink and cream envelopes are
jammed in the slot, their tops in a jumble: a cream one with a stamp and lines of squiggles
(never a letter) sticks out to the right, two more hang out over the front with heart
seals, and a pink, a cream and a red one have fallen onto the snow round the post. A cast
iron street lamp in the top left corner lights the box from above and lays a pool of gold
on the snow; behind it a clapboard cottage's window glows, and a rose bush with a few red
and pink roses stands in the snow at the post's foot. The sky is the series' deep violet,
plum and rose low behind a snowy hedge.

The story, once a loop: the flap lifts, the letters in the slot ease out a pixel and the
cream one slides out an inch, a pink heart squeezes out at the slot's end and flutters up
and away, fading as it rises; the flap settles back onto the letters and the cream one is
pressed back in. Each heart takes more than a loop to rise, so the last one is still
fading high up as the next comes out. On the face the hearts flutter out to the right of
the box and rise up the column beside the clock; in the art version they rise high over
it in a trail toward a crescent moon, among stars. A heart moves in whole-pixel steps
chosen so that no pixel it passes goes bright, dark and bright again within two frames
(blinking_pairs, track): nothing on the panel blinks faster than twice a second."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lanterns_kit as lk  # noqa: E402
from lanterns_kit import M, C, N, mix  # noqa: E402

SLUG = 'love-letters'
FRAMES = 20
SPEED = 190
META = {"title": "Love Letters", "category": "holiday",
        "description": "A red mailbox so stuffed with valentines its flap won't close, a heart fluttering "
                       "out of it under a street lamp on a snowy evening. #valentinesday #loveletters #pixelart"}

# Ramps this picture needs and the kit has not, named for it so no other kit's ramp changes.
lk.register_ramps({
    # the mailbox's glossy red enamel: deep shadow .. the lamp's hot highlight
    'love_enamel': ['#180408', '#28060C', '#3C0A12', '#540E18', '#6E1420', '#8A1A26', '#A6222C', '#C02C32',
                    '#D63C3C', '#E85248', '#F6705E', '#FF9682', '#FFC4B4'],
    # snow, blue-violet in the evening's shadow .. white where the lamp falls
    'love_snow': ['#10122A', '#171A36', '#202444', '#2A2F54', '#363C66', '#454C7A', '#565E8C', '#6A72A0',
                  '#8088B2', '#9AA0C4', '#B6BAD4', '#D2D4E4', '#ECEAF0', '#FFF8F0'],
    # the rose bush's dark leaves and the hedge
    'love_leaf': ['#04090A', '#07100E', '#0B1712', '#101F17', '#16281C', '#1D3222', '#253E29', '#2F4A31',
                  '#3B583A', '#4A6844'],
})

# ---- where things are

LAMP = (5, 9)                  # the street lamp's glass, top left
BOX_X0, BOX_X1 = 27, 47        # the mailbox's front face
BOX_TOP, BOX_BOT = 28, 51      # the top of its round top, its foot
ARCH_H = 6                     # how far the round top drops to its shoulders
DEPTH = (4, -2)                # the box's depth as seen: its back is up and to the right
SLOT_X0, SLOT_X1 = 30, 44      # the slot across its front
HINGE = 37                     # the flap's hinge row
LIP = 41                       # the slot's lower lip
POST_X0, POST_X1 = 34, 39      # the wooden post
GROUND = 52                    # where the snow begins behind the post
POST_FOOT = 59                 # where the post goes into the snow
WINDOW_BOX = (9, 34, 18, 43)   # the cottage's lit window
HORIZON = 46


def box_top(x):
    """The front face's top row at column x (the round top), or None off the box."""
    cx = (BOX_X0 + BOX_X1 + 1) / 2
    rx = (BOX_X1 - BOX_X0 + 1) / 2
    u = (x + 0.5 - cx) / rx
    if abs(u) >= 1:
        return None
    return BOX_TOP + ARCH_H * (1 - math.sqrt(1 - u * u))


def in_front(x, y):
    t = box_top(x)
    return t is not None and t - 0.4 <= y <= BOX_BOT and BOX_X0 <= x <= BOX_X1


# ---- light

def lamp_light(x, y, k=None):
    """The street lamp's light, in ramp steps: strong close by, a broad soft reach."""
    d = math.hypot(x - LAMP[0], (y - LAMP[1]) * 0.9)
    return 3.2 / (1 + (d / 28.0) ** 2)


def lamp_pool(x, y, k=None):
    """The pool of the lamp's light on the snow round its foot."""
    d = math.hypot((x - LAMP[0] - 4) / 1.0, (y - 60) * 2.2)
    return 0.0 if d > 26 else 3.0 * (1 - d / 26) ** 1.2


def window_glow(x, y, k=None):
    cx, cy = (WINDOW_BOX[0] + WINDOW_BOX[2]) / 2, WINDOW_BOX[3] + 3
    d = math.hypot(x - cx, (y - cy) * 1.4)
    return 0.0 if d > 16 else 1.6 * (1 - d / 16) ** 1.5


# ---- the sky

def paint_sky(v):
    stops = lk.dusk_sky(horizon=HORIZON)
    lk.sky(v, stops, stars=16 if v.art else 0, seed=31, star_y=24)
    # the lamp's halo on the evening air
    for y in range(0, 22):
        for x in range(0, 13):
            d = math.hypot(x - LAMP[0], (y - LAMP[1]) * 1.1)
            g = max(0.0, 1 - d / 7.5) ** 2.0 * 0.5
            if g > 0.03:
                p = v.back.get(x, y)
                v.back.put(x, y, C(glow_on(p[1], '#FFA860', round(g * 16) / 16)))
    if v.art:
        moon(v, *MOON)


def glow_on(c, light, a):
    """A colour with a light's colour added on top (a halo on the evening air)."""
    r0, r1 = lk.rgb(c), lk.rgb(light)
    return lk.hexc([min(255, r0[i] + r1[i] * a) for i in range(3)])


def soft_noise(x, y, cell=(7.0, 3.0), seed=0):
    """Smooth 2-D value noise in 0..1: lk.noise on a coarse grid, eased between."""
    gx, gy = x / cell[0], y / cell[1]
    x0, y0 = math.floor(gx), math.floor(gy)
    tx, ty = lk.smoothstep(gx - x0), lk.smoothstep(gy - y0)
    a, b = lk.noise(x0, y0, seed), lk.noise(x0 + 1, y0, seed)
    c, d = lk.noise(x0, y0 + 1, seed), lk.noise(x0 + 1, y0 + 1, seed)
    return (a + (b - a) * tx) * (1 - ty) + (c + (d - c) * tx) * ty


def moon(v, cx, cy):
    """A thin crescent moon in the art version's sky."""
    for y in range(cy - 4, cy + 5):
        for x in range(cx - 4, cx + 5):
            d0 = math.hypot(x - cx, y - cy)
            d1 = math.hypot(x - cx - 2.0, y - cy + 1.4)
            if d0 <= 3.9 and d1 > 3.6:
                v.back.put(x, y, C('#FFF0CC' if d0 < 3.0 else '#E8D49C'))


# ---- the cottage behind, its window lit

def cottage(v):
    x1 = 22
    for y in range(27, GROUND + 1):
        for x in range(0, x1 + 1):
            if y <= 30:
                # the roof's edge: snow along its top, a drip of it over the tiles, the tiles' ends
                drip = lk.noise(x, 3, 11) > 0.62
                if y == 27:
                    p = M('love_snow', 9.4 - 0.05 * x, 0.9)
                elif y == 28:
                    p = M('love_snow', 7.4, 0.8)
                elif y == 29 and drip:
                    p = M('love_snow', 6.0, 0.8)
                else:
                    p = M('tile', 2.8 - (1.2 if x % 3 == 2 else 0) - (0.6 if y == 30 else 0), 0.6)
            elif y == 31:
                p = M('teak', 0.8, 0.5)               # the eave's shadow
            else:
                board = (y - 32) % 3 == 2              # clapboards, a shadow under each
                p = M('stucco', 3.1 - 0.5 * (y - 32) / 20 - (0.9 if board else 0), 0.8)
            lk.put(v, x, y, p)
    for y in range(32, GROUND + 1):
        lk.put(v, x1, y, M('stucco', 1.8, 0.6))      # its corner, a shade darker
    wx0, wy0, wx1, wy1 = WINDOW_BOX
    mx, my = (wx0 + wx1) // 2, (wy0 + wy1) // 2
    for y in range(wy0 - 1, wy1 + 2):
        for x in range(wx0 - 1, wx1 + 2):
            if x in (wx0 - 1, wx1 + 1) or y in (wy0 - 1, wy1 + 1):
                lk.put(v, x, y, M('teak', 2.4, 0.7))   # the frame
            elif x == mx or y == my:
                lk.put(v, x, y, M('teak', 3.0, 0.6))   # the cross bars
            elif x == wx0 or x == wx1:
                lk.put(v, x, y, M('rose', 4.4 - 0.6 * (y - wy0) / 9, 0.6))   # a curtain each side
            else:
                d = math.hypot(x - mx, (y - (wy1 - 2)) * 0.9)
                lk.put(v, x, y, C(lk.WINDOW[1 if d < 3 else 2 if d < 5 else 3]))
    for x in range(wx0 - 2, wx1 + 3):
        lk.put(v, x, wy1 + 2, M('love_snow', 8.0, 0.9))   # snow on the sill
        lk.put(v, x, wy1 + 3, M('teak', 1.6, 0.6))


def hedge(v):
    """A low snowy hedge behind the garden, right of the cottage."""
    for x in range(23, N):
        top = 44 + int(round(1.2 * math.sin(x * 0.45) + 0.8 * math.sin(x * 1.3 + 1)))
        for y in range(top, GROUND + 1):
            if y <= top + 1:
                p = M('love_snow', 5.6 + (0.8 if y == top else 0), 0.9)
            else:
                p = M('love_leaf', 2.2 + 0.6 * (lk.noise(x // 2, y // 2, 2) - 0.5), 0.7)
            lk.put(v, x, y, p)


# ---- the ground

def snow(v):
    for y in range(GROUND, N):
        for x in range(N):
            # soft drifts, lighter toward us
            d = y - GROUND
            st = 4.6 + 0.08 * d + 1.0 * (soft_noise(x, y, (9.0, 3.0), 5) - 0.5) * min(1.0, d / 3)
            if d == 0:
                st -= 0.8
            v.base.put(x, y, M('love_snow', st, 0.9))
    # the post's shadow, thrown away from the lamp across the snow
    for i in range(0, 15):
        for w in range(0, 2):
            x, y = POST_X1 + 1 + i, POST_FOOT + (i // 5) + w
            p = v.base.get(x, y)
            if p and p[1] == 'love_snow':
                v.base.put(x, y, M('love_snow', p[2] - 1.6 * (1 - i / 15), p[3]))


# ---- the street lamp

LAMP_ROWS = [
    '...a...',
    '..iIi..',
    '.iIIii.',
    'iIiiiii',
    '.g1W1g.',
    '.g121g.',
    '.g222g.',
    '.g323g.',
    'iiiiiii',
    '.iiiii.',
    '..iii..',
]
# A street lamp's cast iron, fixed colours (the lamp does not light itself): deep shadow ..
# the edge that catches the sky, and the warm edge that catches the glass's light.
IRON = {'i': '#241F2C', 'I': '#4A4256', 'a': '#5E5468', 'g': '#3A3040', 'post': '#3A3446', 'post_dark': '#1C1824',
        'warm': '#8A6448'}


def street_lamp(v):
    """A cast-iron street lamp in the top left corner: a lantern head with a pointed cap and
    warm glass, a collar under it, a slim post down to a stepped foot in the snow."""
    x0, y0 = LAMP[0] - 3, LAMP[1] - 5
    glass = {'W': '#FFF6DA', '1': lk.WINDOW[0], '2': lk.WINDOW[1], '3': lk.WINDOW[2]}
    for j, row in enumerate(LAMP_ROWS):
        for i, ch in enumerate(row):
            x, y = x0 + i, y0 + j
            if ch == '.':
                continue
            if ch in glass:
                c = glass[ch]
            elif ch == 'g':
                c = mix(IRON['g'], IRON['warm'], 0.5 if i == 1 else 0.25)      # the glass's frame, lit from within
            elif j >= 8:
                c = mix(IRON['i'], IRON['warm'], 0.45 if j == 8 else 0.2)       # under the glass, lit from above
            else:
                c = IRON[ch]
            v.base.put(x, y, C(c))
    top = y0 + len(LAMP_ROWS)
    for y in range(top, N - 4):
        warm = max(0.0, 0.42 - (y - top) / 30)
        v.base.put(LAMP[0], y, C(mix(IRON['post'], IRON['warm'], warm)))
        v.base.put(LAMP[0] + 1, y, C(IRON['post_dark']))
    for x in range(LAMP[0] - 1, LAMP[0] + 3):                                  # a collar under the head
        v.base.put(x, top + 3, C(IRON['I'] if x < LAMP[0] + 1 else IRON['i']))
    for (dy, x_a, x_b) in ((-4, 0, 1), (-5, -1, 2), (-6, -1, 2)):            # the stepped foot
        for x in range(LAMP[0] + x_a, LAMP[0] + x_b + 1):
            v.base.put(x, N + dy, C(IRON['post'] if x <= LAMP[0] else IRON['post_dark']))


# ---- the mailbox

def mailbox(v):
    """The box: its round-topped front face, the roof and right side seen behind it, the
    slot's frame, the brass knob, a little snow on top, on a board on its post."""
    dx, dy = DEPTH
    front = {(x, y) for x in range(BOX_X0, BOX_X1 + 1) for y in range(BOX_TOP, BOX_BOT + 1) if in_front(x, y)}
    swept = set()
    for s in range(0, 21):
        t = s / 20
        for (x, y) in front:
            swept.add((int(round(x + dx * t)), int(round(y + dy * t))))
    back = swept - front
    w = BOX_X1 - BOX_X0
    shoulder = box_top(BOX_X1)
    for (x, y) in back:
        if x > BOX_X1 and y > shoulder - (x - BOX_X1) * 0.5 + 0.5:
            p = M('love_enamel', 2.8 - 0.25 * (x - BOX_X1), 0.25)          # the right side, in shadow
        else:
            u = (x - BOX_X0) / (w + dx)
            p = M('love_enamel', 7.2 - 3.2 * u, 0.9)                        # the round roof, lit
        lk.put(v, x, y, p)
    for (x, y) in front:
        u = (x - BOX_X0) / w
        st = 5.4 - 1.8 * u - 0.03 * (y - BOX_TOP)
        top = box_top(x)
        if y - top < 1.0:
            st += 2.0          # the front's lit rim along the round top
        elif x == BOX_X0:
            st += 1.2
        elif x == BOX_X1:
            st -= 1.4
        elif y == BOX_BOT:
            st -= 1.4
        lk.put(v, x, y, M('love_enamel', st, 0.85))
    # a hard highlight on the round top's left shoulder, a row in from its rim
    for x, hot in ((29, 0), (30, 1), (31, 0), (32, 0)):
        y = int(math.ceil(box_top(x) - 0.4)) + 1
        lk.put(v, x, y, C('#FFE6DC') if hot else M('love_enamel', 11.2, 0.5))
        if x == 29:
            lk.put(v, x, y + 1, M('love_enamel', 10.4, 0.5))
    # a line of snow along the roof's crown (no more: a white rim on a red dome reads as a hat)
    crown = {}
    for (x, y) in back:
        crown[x] = min(crown.get(x, y), y)
    for (x, y) in back:
        if y == crown[x] and 34 <= x <= 47:
            lk.put(v, x, y, M('love_snow', 9.4 - 0.3 * abs(x - 40), 0.9))      # a line of snow along the crown
    # the slot's frame: an inset round it, the lower lip lit along its top
    for x in range(SLOT_X0 - 1, SLOT_X1 + 2):
        lk.put(v, x, HINGE - 1, M('love_enamel', 3.0, 0.8))     # the shadow over the hinge
        lk.put(v, x, LIP, M('love_enamel', 8.0, 0.9))
        lk.put(v, x, LIP + 1, M('love_enamel', 3.4, 0.8))
    for y in range(HINGE - 1, LIP):
        lk.put(v, SLOT_X0 - 1, y, M('love_enamel', 3.2, 0.8))
        lk.put(v, SLOT_X1 + 1, y, M('love_enamel', 6.8, 0.8))
    # the brass knob on the door below
    for (x, y, st) in ((43, 47, 7.6), (44, 47, 5.2), (43, 48, 4.4), (44, 48, 3.2)):
        lk.put(v, x, y, M('brass', st, 0.8))
    # the board it sits on, and the post
    for x in range(BOX_X0 - 1, BOX_X1 + 4):
        lk.put(v, x, BOX_BOT + 1, M('teak', 6.0 if x < BOX_X1 else 4.0, 0.9))
        lk.put(v, x, BOX_BOT + 2, M('teak', 2.6, 0.7))
    for y in range(BOX_BOT + 3, POST_FOOT + 1):
        for x in range(POST_X0, POST_X1 + 1):
            st = 4.8 - 0.6 * (x - POST_X0) - (1.8 if y < BOX_BOT + 5 else 0)
            if x == POST_X0:
                st += 0.8
            lk.put(v, x, y, M('teak', st, 0.8))
    # snow banked round the post's foot
    for (x, y, st) in ((POST_X0 - 2, POST_FOOT, 7.4), (POST_X0 - 1, POST_FOOT, 8.0), (POST_X0 - 1, POST_FOOT - 1, 7.4),
                       (POST_X0, POST_FOOT, 8.0), (POST_X0 + 1, POST_FOOT, 7.6), (POST_X0 + 2, POST_FOOT, 7.0),
                       (POST_X0 + 3, POST_FOOT, 6.6), (POST_X1, POST_FOOT, 6.0), (POST_X1 + 1, POST_FOOT, 5.6)):
        lk.put(v, x, y, M('love_snow', st, 0.9))


# ---- envelopes

# Envelopes seen flat, from the back (the flap's V and a heart seal) or the front (a stamp
# and lines of squiggles, never a letter): T the lit top edge, P paper, p the shaded foot,
# f the flap's fold, h the seal, s / S the stamp, l the squiggles.
ENV_BACK = ['TTTTTTTTTTT',
            'PfPPPPPPPfP',
            'PPfPhPhPfPP',
            'PPPhHhhhPPP',
            'PPPPhhhPPPP',
            'PPPPPhPPPPP',
            'ppppppppppp']
ENV_FRONT = ['TTTTTTTTTT',
             'PPPPPPPsSP',
             'PllllPPSsP',
             'PPPPPPPPPP',
             'PPllllPPPP',
             'PPPPPPPPPP',
             'pppppppppp']
PAPERS = {'cream': ('paper', 8.6), 'pink': ('rose', 8.6), 'red': ('silk', 6.6)}
SEALS = {'cream': ('silk', 6.6), 'pink': ('silk', 6.2), 'red': ('paper', 9.6)}
STAMPS = {'cream': ('jade', 6.0, 3.8), 'pink': ('jade', 6.0, 3.8), 'red': ('paper', 9.0, 7.0)}


def env_pixels(kind, rows, x0, y0, sx=0.0, sy=0.0, flip=False):
    """{(x, y): material} for an envelope sprite with its top left at (x0, y0), tilted:
    each row slid sx px for every row down and each column sy px for every column across
    (two shears that keep its edges clean)."""
    ramp, st = PAPERS[kind]
    out = {}
    for j, row in enumerate(rows):
        r = row[::-1] if flip else row
        for i, ch in enumerate(r):
            if ch == '.':
                continue
            x = x0 + i + int(math.floor(j * sx + 0.5))
            y = y0 + j + int(math.floor(i * sy + 0.5))
            if ch == 'T':
                p = M(ramp, st + 0.9, 0.9)
            elif ch == 'p':
                p = M(ramp, st - 2.4, 0.8)
            elif ch == 'f':
                p = M(ramp, st - 1.8, 0.8)
            elif ch in 'hH':
                sr, ss = SEALS[kind]
                p = M(sr, ss + (2.4 if ch == 'H' else 0), 0.8)
            elif ch in 'sS':
                sr, s1, s2 = STAMPS[kind]
                p = M(sr, s1 if ch == 's' else s2, 0.8)
            elif ch == 'l':
                p = M(ramp, st - 3.0, 0.8)
            else:
                p = M(ramp, st - (0.7 if i >= len(row) - 2 else 0), 0.9)
            out[(x, y)] = p
    return out


def put_px(v, px, plane=None):
    for (x, y), p in px.items():
        lk.put(v, x, y, p, plane)


def ground_letters(v):
    """Letters fallen on the snow round the post, lying flat (squashed in depth)."""
    flat_back = ['TTTTTTTTT', 'PPPhPhPPP', 'PPPPhPPPP', 'ppppppppp']
    flat_front = ['TTTTTTTT', 'PPPPPPsS', 'PllllPPP', 'pppppppp']
    put_px(v, env_pixels('pink', flat_back, 13, 57, sy=0.12))
    put_px(v, env_pixels('cream', flat_front, 24, 60, sy=-0.12))
    put_px(v, env_pixels('red', ['TTTTTTT', 'PPhPhPP', 'PPPhPPP', 'ppppppp'], 54, 59, sy=0.15))


# ---- the rose bush

# a rose's bloom, 3 x 3: the lit petal on top, a dark heart, its corners in the leaves' shade
ROSE = [(1, 0, 1.6), (2, 0, 0.2), (0, 1, 0.8), (1, 1, -1.0), (2, 1, -0.2), (1, 2, -1.2), (2, 2, -2.2)]


def rose_bush(v):
    """A small rose bush in the snow right of the post: dark leaves, three red roses and a
    pink one, a little snow on top."""
    cx, cy = 47, 56
    for y in range(cy - 5, cy + 5):
        for x in range(cx - 6, cx + 7):
            d = ((x - cx) / 6.4) ** 2 + ((y - cy) / 4.8) ** 2
            if d > 1.0 - 0.3 * lk.noise(x, y, 8):
                continue
            st = 3.6 - 1.6 * (y - cy) / 5 + 1.2 * (lk.noise(x // 2, y // 2, 9) - 0.5)
            lk.put(v, x, y, M('love_leaf', st, 0.8))
    for (x, y) in ((44, 51), (45, 51), (46, 51), (49, 51), (50, 51), (51, 52)):
        lk.put(v, x, y, M('love_snow', 8.4, 0.9))
    for (rx, ry, kind) in ((42, 53, 'silk'), (48, 53, 'silk'), (45, 57, 'rose'), (50, 57, 'silk')):
        base = 6.4 if kind == 'silk' else 7.6
        for (ddx, ddy, d) in ROSE:
            lk.put(v, rx + ddx, ry + ddy, M(kind, base + d, 0.8))


# ---- the story: the flap, the letters in the slot, the hearts

START = 5          # the frame the heart squeezes out
# how far the flap is lifted each frame (0 propped on the letters .. 3 wide open)
LIFT = [0, 0, 1, 2, 3, 3, 3, 2, 2, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0]
# how far the cream letter has slid out
SLIDE = [0, 0, 0, 1, 2, 2, 2, 2, 2, 2, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0]


def slot_plane(k):
    """Frame k's slot: the brass flap at its lift, the mouth under it dark, with the letters
    jammed in it showing their top edges."""
    pl = lk.Plane()
    lift = LIFT[k]
    # the flap: a brass plate hinged at HINGE, shorter the more it is lifted, its lip lit
    lip_row = HINGE + max(0, 2 - lift)
    for x in range(SLOT_X0, SLOT_X1 + 1):
        u = (x - SLOT_X0) / (SLOT_X1 - SLOT_X0)
        for y in range(HINGE, lip_row):
            pl.put(x, y, M('brass', 4.6 - 1.4 * u + 0.5 * lift + (0.6 if y == HINGE else 0), 0.8))
        pl.put(x, lip_row, M('brass', 7.0 - 1.6 * u + 0.4 * lift, 0.9))
        for y in range(lip_row + 1, LIP):
            pl.put(x, y, M('love_enamel', 1.4 if y == lip_row + 1 else 2.0, 0.3))   # the box's inside, in shadow
    # the letters crammed in the slot, their tops showing in the dark
    # their tops in a jumble along the slot, each envelope leaning a little
    jumble = [(30, 3, 'cream', 1), (33, 3, 'pink', 2), (36, 3, 'cream', 2), (39, 3, 'pink', 1), (42, 3, 'cream', 2)]
    for (x0, w, kind, h) in jumble:
        ramp, st = PAPERS[kind]
        for i in range(w):
            x = x0 + i
            hh = h if i < w - 1 else max(1, h - 1)
            top = max(lip_row + 1, LIP - hh)
            for y in range(top, LIP):
                pl.put(x, y, M(ramp, st - (0.8 if y == top else 2.8), 0.7))
    return pl


def letters_out(v, k):
    """The letters sticking out of the slot over the lower lip: a cream one sliding out to
    the right, a cream one hanging out down to the left and a pink one over the front, both
    eased out a pixel while the flap is up."""
    ease_l = 1 if LIFT[k] >= 2 else 0          # the left one first, the pink one as the flap tops out
    ease_p = 1 if LIFT[k] >= 3 else 0
    out = {}
    out.update(env_pixels('cream', ENV_BACK, 22 - ease_l, 41 + ease_l, sy=0.25, flip=True))
    out.update(env_pixels('pink', ENV_BACK, 33, 43 + ease_p, sx=0.0, sy=-0.15))
    out.update(env_pixels('cream', ENV_FRONT, 41 + SLIDE[k], 38, sy=0.0))
    return out


HEART = ['.H.h.',
         'HWhhh',
         'hhhhd',
         '.hhd.',
         '..d..']
HEART_COLOURS = {'W': '#FFF0F2', 'H': '#FFB8C8', 'h': '#FF7E9A', 'd': '#D8466A'}
HEART_SQUEEZE = ['.h.h.',      # just squeezing out of the slot
                 '.hhh.',
                 '..d..']
HEART_LIFE = {False: 32, True: 60}
HEART_FADE = {False: 9, True: 14}
MOON = (20, 9)
HEART_START = (42, 35)       # the heart's top left the frame after it squeezes out
SQUEEZE = (0, 2)             # where it shows as it squeezes out, from HEART_START


def luminance(c):
    """Relative luminance of '#rrggbb', 0..1."""
    lin = [(v / 255) / 12.92 if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in lk.rgb(c)]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


STEPS = [(dx, dy) for dy in (0, -1, -2) for dx in (-2, -1, 0, 1, 2)]


def blinking_pairs(rows, colours, dark='#120E30', least=0.06):
    """The pairs of steps (one frame's move, then the next's) that would make some pixel a
    sprite passes over go bright, dark and bright again within two frames: a flicker of
    three a second at this speed. A sprite with a notch (a heart's top) shows it when it
    slides sideways along a row. Steps are (dx, dy) in whole pixels."""
    h, w = len(rows), len(rows[0])
    dl = luminance(dark)

    def lum(i, j):
        if 0 <= j < h and 0 <= i < w and rows[j][i] in colours:
            return luminance(colours[rows[j][i]])
        return dl
    bad = set()
    for d1 in STEPS:
        for d2 in STEPS:
            for i in range(-4, w + 4):
                for j in range(-4, h + 4):
                    a = lum(i, j)
                    b = lum(i - d1[0], j - d1[1])
                    c = lum(i - d1[0] - d2[0], j - d1[1] - d2[1])
                    if a - b >= least and c - b >= least:
                        bad.add((d1, d2))
    return bad


BLINKING = blinking_pairs(HEART, HEART_COLOURS)


def track(targets, allowed=None):
    """Whole-pixel places that follow `targets` (a float (x, y) a frame) a step at a time,
    never taking a step that blinks after the one before it (blinking_pairs) nor one to a
    place allowed(x, y) refuses."""
    pos = (int(round(targets[0][0])), int(round(targets[0][1])))
    prev = (0, 0)
    out = [pos]
    for (tx, ty) in targets[1:]:
        best = None
        for st in STEPS:
            if (prev, st) in BLINKING:
                continue
            q = (pos[0] + st[0], pos[1] + st[1])
            if allowed and not allowed(*q):
                continue
            cost = math.hypot(q[0] - tx, q[1] - ty) + 0.08 * math.hypot(*st)
            if best is None or cost < best[0]:
                best = (cost, st, q)
        if best is None:
            raise ValueError(f'no step from {pos} toward {(tx, ty)}')
        prev, pos = best[1], best[2]
        out.append(pos)
    return out


def heart_targets(art):
    """Where a heart heads, a frame at a time from the frame after it squeezes out: up and
    away to the right of the box, then on the face up the column beside the clock, in the
    art version up and over toward the moon, swaying, slower as it rises."""
    life = HEART_LIFE[art]
    sx, sy = HEART_START
    out = []
    for a in range(1, life):
        if not art:
            if a <= 9:
                t = (a - 1) / 8
                x, y = sx + 13 * (1 - (1 - t) ** 1.25), sy - 8 * t
            else:
                x, y = 56 + 1.2 * math.sin(2 * math.pi * (a - 9) / 12), 27 - 1.0 * (a - 9)
        else:
            if a <= 11:
                t = (a - 1) / 10
                x, y = sx + 9 * (1 - (1 - t) ** 1.5), sy - 9 * t
            else:
                t = (a - 11) / (life - 12)
                x = sx + 9 - 22 * lk.smoothstep(t) + 1.6 * math.sin(2 * math.pi * (a - 11) / 16)
                y = sy - 9 - 24 * (1 - (1 - t) ** 1.3)
        out.append((x, y))
    return out


def beside_clock_ok(x0, y0):
    """On the face a heart keeps out of the clock's space and a pixel clear of it."""
    return y0 >= 28 or x0 >= 55


PATHS = {art: track(heart_targets(art), None if art else beside_clock_ok) for art in (False, True)}


def heart_at(a, art):
    """A heart `a` frames after it squeezes out: (rows, x0, y0, how visible 0..1)."""
    life, fade_len = HEART_LIFE[art], HEART_FADE[art]
    vis = 1.0 if a < life - fade_len else max(0.0, (life - a) / fade_len)
    if a == 0:
        return HEART_SQUEEZE, HEART_START[0] + SQUEEZE[0], HEART_START[1] + SQUEEZE[1], vis
    x0, y0 = PATHS[art][a - 1]
    return HEART, x0, y0, vis


def under_colour(v, x, y, k, f):
    if (x, y) in f:
        return f[(x, y)]
    p = v.base.get(x, y)
    if p is None:
        p = v.back.get(x, y)
    if p is None:
        return lk.SKY_TOP[0][1]
    return v.colour(p, x, y, k)


def shadow_on_box(v, px):
    """Where letters lie over the box, the box a little darker just below and right of them."""
    out = {}
    for (x, y) in px:
        for (sx, sy) in ((1, 1), (0, 1)):
            q = (x + sx, y + sy)
            if q in px:
                continue
            p = v.base.get(*q)
            if p is not None and p[0] == 'm' and p[1] == 'love_enamel':
                out[q] = M('love_enamel', p[2] - 2.6, p[3])
    return out


def story(v, n):
    """The anim layer: the flap and mouth, the letters sticking out, and the hearts."""
    frames = []
    for k in range(n):
        f = {}
        for (x, y), p in slot_plane(k).px.items():
            f[(x, y)] = v.colour(p, x, y, k)
        lo = letters_out(v, k)
        for (x, y), p in list(shadow_on_box(v, lo).items()) + list(lo.items()):
            if v.free(x, y):
                f[(x, y)] = v.colour(p, x, y, k)
        # the hearts: this loop's and the ones before, still rising
        for j in range(3):
            a = (k - START) % n + j * n
            if a >= HEART_LIFE[v.art]:
                continue
            rows, x0, y0, vis = heart_at(a, v.art)
            for j2, row in enumerate(rows):
                for i, ch in enumerate(row):
                    if ch == '.':
                        continue
                    x, y = x0 + i, y0 + j2
                    if not (0 <= x < N and 0 <= y < N):
                        continue
                    if not v.art and 10 <= x <= 54 and y <= 27:
                        raise ValueError(f'heart beside the clock at {(x, y)} frame {k}')
                    c = HEART_COLOURS[ch]
                    if vis < 1:
                        c = mix(under_colour(v, x, y, k, f), c, round(vis * 6) / 6)
                    if vis > 0.05:
                        f[(x, y)] = c
        frames.append(f)
    return frames


def paint(v):
    n = v.n
    paint_sky(v)
    hedge(v)
    cottage(v)
    snow(v)
    street_lamp(v)
    mailbox(v)
    rose_bush(v)
    ground_letters(v)
    v.lights += [lamp_light, lamp_pool, window_glow]
    v.tints.append((lambda x, y, k: min(0.7, 0.2 * lamp_light(x, y, k) + 0.3 * lamp_pool(x, y, k)), lk.CANDLE_TINT))
    v.tints.append((lambda x, y, k: 0.35 * window_glow(x, y, k), lk.WINDOW_TINT))
    v.anim('story', story(v, n), lit=False)


# ---- review sheets

KEYS = [0, 3, 5, 6, 8, 10, 13, 17]


def zooms():
    """8x zooms of the story's key moments, face and art, beside the kit's sheets."""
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


def blink_report():
    """How fast anything on the panel brightens and dims again: each pixel's brightness over
    the loop, its peaks (a rise and fall of at least 0.06 in relative luminance), and the
    shortest time between two peaks of one pixel, as a rate. Also the largest change of
    the whole panel's mean brightness from one frame to the next (a flash)."""
    import json
    import pathlib
    import numpy as np
    from lib import render_frames
    for rel in ('scene.json', 'art/scene.json'):
        sc = json.loads(pathlib.Path(os.path.join(lk.DESIGNS, SLUG, rel)).read_text())
        fr = np.array(render_frames(dict(sc, device_text=[]))).astype(float) / 255.0
        lin = np.where(fr <= 0.04045, fr / 12.92, ((fr + 0.055) / 1.055) ** 2.4)
        L = lin[..., 0] * 0.2126 + lin[..., 1] * 0.7152 + lin[..., 2] * 0.0722     # (n, 64, 64)
        n = L.shape[0]
        fastest, where, most = 0.0, None, 0
        for y in range(N):
            for x in range(N):
                s = L[:, y, x]
                if s.max() - s.min() < 0.06:
                    continue
                peaks = []
                for k in range(n):
                    if not (s[k] >= s[(k - 1) % n] and s[k] > s[(k + 1) % n]):
                        continue
                    # prominence: how far it falls on each side before rising above it
                    lows = []
                    for sign in (-1, 1):
                        lo = s[k]
                        for d in range(1, n):
                            q = s[(k + sign * d) % n]
                            if q > s[k]:
                                break
                            lo = min(lo, q)
                        lows.append(lo)
                    if s[k] - max(lows) >= 0.06:
                        peaks.append(k)
                most = max(most, len(peaks))
                if not peaks:
                    continue
                gaps = [((peaks[(i + 1) % len(peaks)] - peaks[i]) % n) or n for i in range(len(peaks))]
                hz = 1000.0 / (min(gaps) * SPEED)
                if hz > fastest:
                    fastest, where = hz, (x, y)
        mean = L.mean(axis=(1, 2))
        flash = max(abs(mean[(k + 1) % n] - mean[k]) for k in range(n))
        print(f'{rel}: fastest blink {fastest:.2f} Hz at {where} (at most {most} peaks a pixel in a loop of '
              f'{n * SPEED / 1000:.2f} s); largest step in mean brightness {flash:.4f}')


# The shared sky's colours behind the clock, kept exact when the palette is fitted.
KEEP = sorted({lk.stops_colour(lk.SKY_TOP, y).upper() for y in range(lk.SKY_TOP[-1][0] + 1)})

if __name__ == '__main__':
    lk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=KEEP)
    zooms()
    blink_report()
