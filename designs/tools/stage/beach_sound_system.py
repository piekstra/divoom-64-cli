"""beach-sound-system: Beach Sound System, the third of Music II: Stage and Street. Golden hour on a calm
beach: a wall of big hand-painted wooden speaker boxes stands on the wet sand, turquoise, coral, sunflower and
cream, the low sun beyond it and its path on a turquoise sea. The people are nearly silhouettes, edged by the
sun: an older woman with her silver hair in a bun, and a man in shorts. The art version shows the whole stack,
one leaning palm with a string of plain bulbs to it, the selector in headphones behind a table with one
turntable, and the older woman dancing with a child, holding both his hands.

The story, once a loop: the big cones push out and back on a slow beat and the dancers sway from foot to foot.
The selector lifts one arm and sets the needle down; the dancers dip low together, and as the bass drops they
rise with their arms up, the cones push hard, a little sand jumps at the boxes' feet and the bulbs warm. Then
everyone settles back into the sway.

The dancers' feet never move: the sway and the dip are all in their hips and knees. The face keeps the deep
evening sky behind the clock, with the smallest box in the left-hand column, and leaves the selector out."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_kit as sk  # noqa: E402
from stage_kit import C, M, N, INK, lay, line, mirror, mix, moved, outlined, put, rect, sprite, stops_colour  # noqa: E402

SLUG = 'beach-sound-system'
FRAMES = 48
SPEED = 200
META = {"title": "Beach Sound System", "category": "creative",
        "description": "A hand-painted speaker stack on the sand at sunset: the needle goes down, the bass drops and "
                       "the dancers rise. #music #reggae #pixelart"}

sk.register_ramps({name: sk.make_ramp(keys) for name, keys in {
    'bs_turquoise': ['#0A2440', '#12586E', '#1C98A4', '#4CD0C8', '#C0F8E4'],
    'bs_coral':     ['#3A0C28', '#8A2444', '#E04E54', '#FF8C70', '#FFD0A8'],
    'bs_sunflower': ['#3C1A1C', '#8E4E1C', '#E09A20', '#FFCC44', '#FFF2A8'],
    'bs_cream':     ['#34203A', '#7C5A62', '#CCA488', '#F6DCB0', '#FFF8E0'],
    'bs_cone':      ['#120A1A', '#2C1C2C', '#54383E', '#8C6254', '#D0A078'],
}.items()})

# The evening, top to bottom as (row, colour): deep and even behind the clock, then the sunset
SKY = [(0, '#2A2560'), (12, '#4A2C68'), (24, '#7C3462'), (30, '#B84A60'), (36, '#EE7850'), (42, '#FFB45C')]
ART_SKY = [(0, '#3A2C6C'), (9, '#6E3A74'), (18, '#B44C70'), (27, '#EE7858'), (37, '#FFBC64')]
SEA = [(0, '#48B4AC'), (3, '#2494A0'), (9, '#1C7690')]           # by rows under the horizon
SAND = [(0, '#8C6070'), (2, '#B47C6C'), (7, '#A06860'), (14, '#744A58')]

SOLES = 61                  # the row the dancers' soles stand on
BEAT = 6                    # the bass: one push of the cones in this many frames

# ---- when things happen (frames)

LIFT, NEEDLE, DIP, DROP, SETTLE = 13, 18, 20, 26, 34
# pose: (how far right the hips are, how far they sink, arms)
TIMELINE = [(0, (-2, 1, 'left')), (4, (0, 0, 'low')), (6, (2, 1, 'right')), (10, (0, 0, 'low')), (12, (-2, 1, 'left')),
            (16, (0, 0, 'low')), (DIP - 1, (0, 2, 'low')), (DIP + 1, (0, 5, 'dip')), (DROP, (0, 2, 'half')),
            (DROP + 1, (0, 0, 'up')), (SETTLE, (0, 1, 'half')), (SETTLE + 2, (-2, 1, 'left')), (40, (0, 0, 'low')),
            (42, (2, 1, 'right')), (46, (0, 0, 'low')), (FRAMES, None)]
SELECTOR = [(0, 'ear'), (LIFT, 'half'), (LIFT + 2, 'high'), (NEEDLE, 'half'), (NEEDLE + 2, 'deck'), (SETTLE, 'ear'),
            (FRAMES, None)]

EYE = C('#1C0E1C')


def push(k):
    """How far the cones are out: 0 at rest, 1 on the beat, 2 for the drop; still while the needle is up."""
    if LIFT + 5 <= k < DROP:
        return 0
    if DROP <= k < SETTLE:
        return (2, 2, 2, 2, 1, 1, 1, 0)[k - DROP]
    return 1 if k % BEAT < 3 else 0


# ---- the boxes

CAPS = {3: (1.5, 1.5, 1.5), 4: (1.5, 1.5, 2.3), 5: (1.5, 2.3, 3.2), 6: (2.3, 3.2, 3.7), 8: (3.2, 3.7, 4.5)}


def cone(f, cx, cy, r, out):
    """A round loudspeaker in its steel frame: `out` (0..2) is how far the cone is pushed out. CAPS gives the dust
    cap's radius by that, in sizes that stay round (a radius of 1 or 2 would draw a cross)."""
    cap = CAPS[r][out]
    r += .15
    for y in range(N):
        for x in range(N):
            dx, dy = x - cx, y - cy
            d = math.hypot(dx, dy)
            if d > r + .35:
                continue
            fall = (dx + dy) / (r * 1.5)                              # -1 at the upper left, 1 at the lower right
            if d > r - .75:
                p = M('st_chrome', 3.6 - 1.0 * fall, .3)              # the steel frame
            elif d > r - 1.65:
                p = C(INK)                                            # the rubber round the cone
            elif d <= cap:
                p = M('bs_cone', 5.8 + .9 * out - 1.6 * fall, .3)     # the dust cap stands out to us
            else:                                                     # the paper cone goes in, lit on the far side
                p = M('bs_cone', 3.0 + .9 * out + 1.4 * fall + (.5 if int(d + .3) % 2 else 0), .3)
            put(f, x, y, p)


def box(f, x0, y0, x1, y1, ramp, step=5.6):
    """A painted wooden box: its ink edge, a lit top edge, a shaded right-hand side and foot."""
    rect(f, x0 - 1, y0 - 1, x1 + 1, y1 + 1, C(INK))
    rect(f, x0, y0, x1, y1, lambda x, y: M(ramp, step - .02 * (y - y0) + (
        1.8 if y == y0 else -1.5 if y == y1 or x == x1 else .8 if x == x0 else 0), .5))


def horn(f, x0, y0, w, h):
    """A horn tweeter: a pale flared mouth narrowing to a dark slot."""
    rect(f, x0, y0, x0 + w - 1, y0 + h - 1, M('bs_cream', 7.2, .3))
    for x in range(x0 + 1, x0 + w - 1):
        for y in range(y0 + 1, y0 + h - 1):
            put(f, x, y, M('bs_cone', 4.6 if y == y0 + h - 2 else 2.6, .3))
    for x in range(x0 + w // 2 - 1, x0 + w - w // 2 + 1):
        put(f, x, y0 + h // 2, C(INK))


def tweeters(f, cx, *rows):
    """Small round bullet tweeters, one over the other: a cream rim, a dark throat and a brass bullet."""
    for cy in rows:
        for y in range(-2, 3):
            for x in range(-2, 3):
                d = x * x + y * y
                if d < 8:
                    put(f, cx + x, cy + y, M('st_brass', 6.0, .3) if d == 0 else M('bs_cone', 1.6, .3) if d < 3
                        else M('bs_cream', 7.4 if x + y < 0 else 5.8, .3))


def rays(f, cx, cy, r0, r1, n, ramp, step, inside):
    """Painted sun rays round a cone, only where inside(x, y)."""
    for y in range(N):
        for x in range(N):
            d = math.hypot(x - cx, y - cy)
            a = (math.atan2(y - cy, x - cx) / (2 * math.pi) * n) % 1
            if r0 < d <= r1 and inside(x, y) and abs(a - .5) < .27:
                put(f, x, y, M(ramp, step, .5))


def wave(f, x0, x1, y, ramp, step, shape=(0, 0, 1, 2, 2, 1)):
    """A painted band of waves."""
    for x in range(x0, x1 + 1):
        j = shape[(x - x0) % len(shape)]
        put(f, x, y + j, M(ramp, step, .5))
        put(f, x, y + j + 1, M(ramp, step - .8, .5))


def zigzag(f, x0, y0, y1, ramp, step, w=3):
    """A painted zigzag running down a box."""
    for y in range(y0, y1 + 1):
        j = abs((y - y0) % (2 * w) - w)
        for i in range(2):
            put(f, x0 + j + i, y, M(ramp, step, .5))


def stack(f, k, art):
    """The wall of boxes, its cones as far out as push() says."""
    out = push(k)
    if art:
        # the bass bin, a cone and two tweeters over painted waves, and a small box on top
        box(f, 1, 34, 22, 54, 'bs_coral', 5.2)
        rays(f, 11, 44, 8.6, 17, 16, 'bs_sunflower', 6.6, lambda x, y: 2 <= x <= 21 and 35 <= y <= 53)
        cone(f, 11, 44, 8, out)
        box(f, 1, 17, 22, 32, 'bs_turquoise', 5.2)
        cone(f, 8, 23, 5, out)
        wave(f, 2, 21, 29, 'bs_cream', 6.8)
        tweeters(f, 18, 20, 26)
        box(f, 3, 4, 20, 15, 'bs_sunflower', 5.6)
        cone(f, 8, 9, 4, min(1, out))
        horn(f, 13, 6, 7, 5)
        for x in range(13, 20):
            put(f, x, 12 + abs((x - 13) % 4 - 2), M('bs_coral', 5.4, .5))
        return
    box(f, 0, 44, 21, 59, 'bs_coral', 5.2)
    rays(f, 9, 51, 7, 15, 16, 'bs_sunflower', 6.6, lambda x, y: 1 <= x <= 20 and 45 <= y <= 58)
    cone(f, 9, 51, 6, out)
    box(f, 0, 27, 21, 42, 'bs_turquoise', 5.2)
    cone(f, 9, 33, 5, out)
    wave(f, 1, 20, 39, 'bs_cream', 6.8)
    tweeters(f, 18, 30, 36)
    box(f, 0, 8, 8, 25, 'bs_sunflower', 5.6)
    cone(f, 4, 13, 3, min(1, out))
    horn(f, 1, 19, 7, 5)


# ---- the people: nearly silhouettes. Heads look right; mirror() turns them

def tones(ramp, step, recv=.25):
    return M(ramp, step, recv), M(ramp, step - 1.3, recv)


def legend(**parts):
    out = {'e': EYE}
    for letters, (ramp, step) in parts.items():
        out[letters[0]], out[letters[1]] = tones(ramp, step)
    return out


WOMAN = legend(fF=('st_skin_d', 5.2), hH=('st_hair_grey', 5.6), bB=('st_cloth_white', 4.4), sS=('st_cloth_violet', 4.0))
MAN = legend(fF=('st_skin_c', 4.8), hH=('st_hair_black', 3.4), bB=('st_cloth_gold', 4.2), sS=('st_denim', 3.6))
CHILD = legend(fF=('st_skin_c', 5.2), hH=('st_hair_black', 3.4), bB=('st_cloth_gold', 5.0), sS=('st_denim', 4.2))
DJ = legend(fF=('st_skin_e', 6.6), hH=('st_hair_brown', 3.4), bB=('st_cloth_blue', 4.8), pP=('bs_turquoise', 6.0))

WOMAN_HEAD = ['...hhhh..',
              '..hhhhhh.',
              '..hhhhhff',
              'hhHhhhfff',
              'hhhHhffef',
              'hhhHhffffff'[:10],
              '.H.Hfffff',
              '....ffFf.',
              '....ff...']
MAN_HEAD = ['..hhhhh..',
            '.hhhhhhh.',
            '.hhhhhhf.',
            '.hhhhfff.',
            '.hhfffef.',
            '.Hffffff' + 'f',
            '..Ffffff.',
            '..Fffff..',
            '...ff....']
CHILD_HEAD = ['..hhhhh.',
              '.hhhhhh.',
              '.hhhhff.',
              '.hhffff.',
              '.hhffef.',
              '..ffffff',
              '...fff..']


def column(points, width, p, dark=None):
    """A leg as cells: `width` wide, following points (x, y) down from row to row."""
    out = {}
    for (xa, ya), (xb, yb) in zip(points, points[1:]):
        for y in range(math.floor(ya), math.floor(yb) + 1):
            x = math.floor(xa + (xb - xa) * (y - ya) / max(1, yb - ya) + .5)
            for i in range(width):
                out[(x + i, y)] = dark if dark and i == width - 1 else p
    return out


def limb(points, p, width=2):
    out = {}
    for (xa, ya), (xb, yb) in zip(points, points[1:]):
        for x, y in line(round(xa), round(ya), round(xb), round(yb)):
            for i in range(width):
                out[(x + i, y)] = p
    return out


def sunlit(px, sun):
    """The low sun's edge on a figure, from the side it is on and a little from above."""
    return sk.rim(sk.rim(px, (1 if sun > 0 else -1, 0), 2.6), (0, -1), 1.0)


# each arm as (elbow, hand) from its shoulder, the right arm's way; a left arm is turned round
ARMS = {'down': ((2, 4), (3, 7)), 'bent': ((3, 3), (6, 1)), 'wide': ((4, 2), (6, 5)), 'half': ((4, 1), (6, -3)),
        'up': ((3, -3), (2, -8)), 'high': ((3, -2), (5, -7))}
WAYS = {'left': ('bent', 'down'), 'right': ('down', 'bent'), 'low': ('down', 'down'), 'dip': ('wide', 'wide'),
        'half': ('half', 'half'), 'up': ('up', 'high')}


def arm(shoulder, way, side, skin, sleeve):
    """An arm from its shoulder (x, y), on side -1 or 1."""
    (ex, ey), (hx, hy) = ARMS[way] if isinstance(way, str) else way
    x, y = shoulder
    a, b, c = (x, y), (x + side * ex, y + ey), (x + side * hx, y + hy)
    out = limb([b, c], skin)
    out.update(limb([a, b], sleeve))
    return out


def woman(cx, pose, sun, hands=None):
    """The older woman, in a light blouse and a long full skirt; cx is the middle of her feet. hands: the
    child's. Both are in hers, or, when they go up, the near one, and her other arm is in the air."""
    dx, dip, way = pose
    g, hip, x = WOMAN, SOLES - 13 + dip, cx + dx
    fig = {}
    for foot in (-4, 2):                                              # bare feet on the sand
        fig.update(column([(cx + foot, SOLES - 4), (cx + foot, SOLES)], 2, g['f']))
        fig[(cx + foot + (2 if foot > 0 else -1), SOLES)] = g['f']
    hem = SOLES - 3 + (1 if dip > 2 else 0)
    for y in range(hip, hem + 1):                                     # the skirt swings behind her hips
        u = (y - hip) / (hem - hip)
        half = 3 + 3.6 * u ** .8 + (.8 if dip > 2 else 0)
        mid = x - dx * .9 * u
        for i in range(round(mid - half), round(mid + half) + 1):
            fold = (i - round(mid)) % 4 == 3 and u > .3
            fig[(i, y)] = M('bs_sunflower', 4.6, .25) if y == hem - 1 else g['S' if fold else 's']
    for j, half in enumerate((3, 4, 4, 4, 3, 3)):
        for i in range(-half, half + 1):
            fig[(x + i, hip - 6 + j)] = g['B' if i == -half or j == 5 else 'b']
    if hands and way in ('up', 'half'):
        hx, hy = hands[0]
        elbow = (x + 7, hip - 4)
        fig.update(limb([elbow, (hx, hy)], g['f']))
        fig.update(limb([(x + 4, hip - 5), elbow], g['b']))
        fig.update(arm((x - 5, hip - 5), way, -1, g['F'], g['B']))
    elif hands:
        for (hx, hy), sx, skin, sleeve in zip(hands, (x + 1, x + 3), (g['F'], g['f']), (g['B'], g['b'])):
            elbow = ((sx + hx) / 2, (hip - 5 + hy) / 2 + (0 if way == 'up' else 2))
            fig.update(limb([elbow, (hx, hy)], skin))
            fig.update(limb([(sx, hip - 5), elbow], sleeve))
    else:
        left, right = WAYS[way]
        fig.update(arm((x - 5, hip - 5), left, -1, g['F'], g['B']))
        fig.update(arm((x + 4, hip - 5), right, 1, g['f'], g['b']))
    fig.update(sprite(WOMAN_HEAD, g, x - 4, hip - 14))
    return outlined(sunlit(fig, sun))


def man(cx, pose, sun):
    """The man, looking left, in a loose shirt and shorts (face only)."""
    dx, dip, way = pose
    g, hip, x = MAN, SOLES - 11 + dip, cx + dx
    fig = {}
    for s in (-1, 1):
        foot, knee = cx + (-5 if s < 0 else 3), x + (-5 - dip // 2 if s < 0 else 2 + dip // 2)
        ky = hip + 5 - dip // 3
        fig.update(column([(knee, ky), (foot, SOLES)], 3, g['f'], g['F']))
        fig.update(column([(x - 4 if s < 0 else x + 1, hip), (knee, ky)], 4, g['s'], g['S']))
        for i in range(4):
            fig[(foot + i - (1 if s < 0 else 0), SOLES)] = g['f']
    fig.update({(x + i, hip + j): g['s'] for i in range(-4, 5) for j in range(2)})
    for j, half in enumerate((4, 5, 5, 4, 4, 4, 4)):
        for i in range(-half, half + 1):
            fig[(x + i, hip - 7 + j)] = g['B' if i == half or j == 6 else 'b']
    left, right = WAYS[way]
    fig.update(arm((x - 6, hip - 5), left, -1, g['f'], g['b']))
    fig.update(arm((x + 5, hip - 5), right, 1, g['f'], g['b']))
    fig.update(moved(mirror(sprite(MAN_HEAD, g), 9), x - 4, hip - 16))
    return outlined(sunlit(fig, sun))


def child(cx, pose, hands, sun):
    """The child, facing the older woman, both hands in hers."""
    dx, dip, way = pose
    dx, dip = round(dx / 2), round(dip * .6)
    g, hip, x = CHILD, SOLES - 6 + dip, cx + dx
    fig = {}
    for foot in (-3, 1):
        fig.update(column([(x + foot, hip), (cx + foot, SOLES)], 2, g['f']))
    for j in range(8):                                                # a T-shirt and shorts
        for i in range(-3, 4):
            if j < 6 or i:
                part = 'bB' if j < 5 else 'sS'
                fig[(x + i, hip - 5 + j)] = g[part[i == 3]]
    reach = way in ('up', 'half')
    for (hx, hy), sx, tone in zip(hands, (x - 3, x + 2) if reach else (x - 2, x - 3), 'Ff'):
        fig.update(limb([(sx, hip - 4), (hx, hy)] if reach else [(sx, hip - 4), (hx + 1, hy)], g[tone]))
    fig.update(moved(mirror(sprite(CHILD_HEAD, g), 8), x - 4, hip - 12))
    return outlined(sunlit(fig, sun))


# ---- the selector and the table (art only)

DJ_HEAD = ['..pppppp..',
           '.phhhhhhp.',
           '.hhhhhhhh.',
           'pphhhhhhpp',
           'ppffffffpp',
           'PPfeffefPP',
           '.Hffffffh.',
           '.HffFfffh.',
           '..hffffh..',
           '....ff....']
TX, TY = 25, 51             # the table's left end and its top


def selector(k):
    """Behind the table: one hand rests on the deck, the other is at the headphones, on the deck or lifted."""
    g = DJ
    pose = sk.pose_at(SELECTOR, k)[0]
    nod = 1 if push(k) and pose == 'ear' else 0
    x, top = 31, 29
    fig = {}
    for j in range(13):
        half = 4 if j == 0 else 5 if j < 4 else 4
        for i in range(-half, half):
            fig[(x + i, top + 10 + j)] = g['B' if i == -half else 'b']
    near = {'ear': [(x + 4, top + 12), (x + 7, top + 10), (x + 4, top + 7 + nod)],
            'half': [(x + 4, top + 12), (x + 7, top + 14), (x + 7, top + 10)],
            'high': [(x + 4, top + 12), (x + 8, top + 8), (x + 5, top - 4)],
            'deck': [(x + 4, top + 12), (x + 6, top + 16), (x + 3, TY - 3)]}[pose]
    fig.update(sprite(DJ_HEAD, g, x - 5, top + nod))
    fig.update(limb(near[1:], g['f']))
    fig.update(limb(near[:2], g['b']))
    if pose == 'high':                                                # the hand
        fig.update({(x + i, top - j): g['f'] for i in (4, 5, 6) for j in (4, 5)})
    far = [(x - 6, top + 12), (x - 7, top + 15), (x - 5, TY - 4)]
    fig.update(limb(far[1:], g['F']))
    fig.update(limb(far[:2], g['B']))
    return outlined(sunlit(fig, 1))


def table(f, k):
    """A plain table with one turntable on it, seen from a little above. The tone arm waits at the side
    until the needle goes down."""
    for x in (TX, TX + 12):
        rect(f, x, TY + 3, x + 1, TY + 10, M('st_wood', 3.0, .4))
    rect(f, TX - 1, TY - 1, TX + 14, TY + 3, C(INK))
    rect(f, TX, TY + 1, TX + 13, TY + 2, M('st_wood', 4.6, .4))
    rect(f, TX - 1, TY - 5, TX + 14, TY, C(INK))
    for y in range(TY - 4, TY):
        rect(f, TX, y, TX + 13, y, M('bs_cream', 4.4 if y == TY - 1 else 6.8, .4))
    rect(f, TX, TY, TX + 13, TY, M('st_wood', 7.0, .4))
    for y, x0, x1 in ((TY - 4, TX + 3, TX + 7), (TY - 3, TX + 2, TX + 8), (TY - 2, TX + 3, TX + 7)):
        rect(f, x0, y, x1, y, M('st_black', 2.4, .2))
    rect(f, TX + 4, TY - 3, TX + 6, TY - 3, M('bs_coral', 6.0, .2))
    sx, sy = [(-2, 0), (0, -1), (2, 0), (0, 1)][k // 3 % 4]           # a shine goes round with the record
    put(f, TX + 5 + sx, TY - 3 + sy, M('st_black', 6.4, .2))
    down = k >= NEEDLE + 1
    for q in line(TX + 11, TY - 4, TX + (8 if down else 11), TY - 2):
        put(f, *q, M('st_chrome', 3.6, .2))


# ---- the beach

def sun_glow(x, y, sun, r):
    return max(0.0, 1 - math.hypot((x - sun[0]) * .8, y - sun[1]) / r)


def beach(art):
    """Everything that stands still: sky, sun, sea, sand, palm."""
    f = {}
    stops, horizon, shore, sun = (ART_SKY, 38, 47, (51, 32)) if art else (SKY, 43, 50, (43, 38))
    for y in range(horizon):
        for x in range(N):
            c = stops_colour(stops, y)
            if art or y > 26:
                fade = 1 if art else min(1, (y - 26) / 6)
                c = mix(c, '#FFD27A', round(8 * .65 * fade * sun_glow(x, y, sun, 24) ** 1.5) / 8)
            put(f, x, y, C(c))
    for x0, x1, y, c in (((30, 43, 22, '#D4627A'), (33, 47, 23, '#E67C78'), (27, 36, 30, '#FF9C70'), (0, 0, 0, None)) if art else
                         ((24, 33, 34, '#FF946C'), (52, 63, 36, '#FFA070'))):
        for x in range(x0, x1 + 1) if c else ():
            put(f, x, y, C(c))
    r = 6.4
    for y in range(horizon):                                          # the sun, just over the water
        for x in range(N):
            if math.hypot(x - sun[0], y - sun[1]) <= r:
                put(f, x, y, C(mix('#FFF6C4', '#FFD468', max(0, min(1, (y - sun[1] + r) / (2 * r))))))
    for y in range(horizon, shore):
        for x in range(N):
            put(f, x, y, C(stops_colour(SEA, y - horizon)))
    for y in range(shore, N):
        for x in range(N):
            put(f, x, y, C(stops_colour(SAND, (y - shore) * (1 if art else 1.15))))
    for x in range(N):                                                # the last of a wave on the sand
        j = round(.8 * math.sin(x * .21 + 1))
        put(f, x, shore + j - 1, C('#8CD4C4'))
        put(f, x, shore + j, C('#FFE2BC'))
        put(f, x, shore + j + 1, C('#8C6070'))
    return f, horizon, shore, sun


def water(f, k, horizon, shore, sun):
    """The sun's path: gold bands that widen and narrow slowly, and its shine on the wet sand."""
    for y in range(horizon, N):
        j = y - horizon
        if y < shore - 1:
            half = 3.4 + .5 * j + 1.9 * math.sin(2 * math.pi * (k / FRAMES - j * .31)) + (1.5 if j % 2 else -1)
            for x in range(N):
                d = abs(x - sun[0] - (1 if j % 3 == 1 else 0))
                if d <= half:
                    put(f, x, y, C('#FFE08C' if d < half - 2.5 else '#FFB468'))
        elif y > shore + 2 and (y - shore) % 2:
            half = 6.0 - .22 * (y - shore) + 1.2 * math.sin(2 * math.pi * (k / FRAMES - j * .23))
            for x in range(N):
                if abs(x - sun[0]) <= half:
                    put(f, x, y, C('#E8A070' if y - shore < 7 else '#BC7C68'))


FRONDS = {True: [(-13, 2, 5), (-10, 9, 5), (-11, -4, 3), (-4, -7, 2), (5, -7, 3), (8, 0, 4), (6, 8, 5), (-4, 11, 4)],
          False: [(-6, 1, 3), (-5, 8, 4), (-4, -5, 2), (5, -5, 3), (7, 3, 4), (1, 9, 1)]}


def palm(art):
    """One leaning palm: a ringed trunk and long drooping fronds."""
    out = {}
    (bx, by), (tx, ty) = ((63, 52), (56, 12)) if art else ((63, 56), (60, 12))
    for y in range(ty, by + 1):
        u = (y - ty) / (by - ty)
        x = round(tx + (bx - tx) * u ** 1.7)
        w = 2 if u < .6 else 3
        for i in range(w):
            out[(x + i, y)] = M('st_wood', (4.6 if i == 0 else 2.6) - (.9 if y % 3 == 0 else 0), .2)
    for n, (dx, dy, droop) in enumerate(FRONDS[art]):
        steps = max(abs(dx), abs(dy)) * 2
        for s in range(steps + 1):
            u = s / steps
            x, y = tx + dx * u, ty + dy * u - droop * 4 * u * (1 - u) * .7
            for j in range(0, round(2.6 * math.sin(math.pi * min(1, u * .8 + .18))) + 1):     # leaflets hang from the rib
                out[(round(x), round(y) + j)] = M('st_foliage', 4.6 if j == 0 else 2.2 + .5 * (n % 2), .2)
    return out


HOPS = (1, 2, 3, 2, 0)        # how high the sand is, two frames each


def spray(i, spots, y):
    """A little sand jumping at the boxes' feet, up and down once. spots: (x, frames late, leaning which way)."""
    out = {}
    for x, late, lean in spots:
        j = i - late
        if 0 <= j < 2 * len(HOPS):
            up, t = HOPS[j // 2], j // 2
            out[(x + lean * t // 2, y - up)] = C('#FFDCA4')
            out[(x + 2 + lean * t // 2, y - max(0, up - 2))] = C('#E0A884')
    return out


def bulb_cells(spots, level, k):
    """Plain round bulbs, two pixels across, hanging from the wire."""
    out = {}
    for i, (x, y) in enumerate(spots):
        u = level(i, k)
        hot, warm = stops_colour(sk.BULB, 10 * u), stops_colour(sk.BULB, 6.5 * u)
        out.update({(x, y): C(hot), (x + 1, y): C(hot), (x, y + 1): C(hot), (x + 1, y + 1): C(warm)})
    return out


# ---- a frame

def frames(art):
    still, horizon, shore, sun = beach(art)
    tree = palm(art)
    wire, spots = sk.string([(21, 7), (55, 14)] if art else [(22, 27), (61, 26)], 3.4 if art else 1.5, 6)

    def level(i, k):
        return min(1.0, .42 + .58 * sk.swell(k, NEEDLE, DROP + 3, SETTLE, SETTLE + 9))
    _, throw = sk.bulbs(spots, level, 8, 2.0)
    feet = (0, 23, 56) if art else (0, 21, 61)
    lights = [(lambda x, y, k: throw(x, y, k) if art or y >= 28 else 0, '#FFC878')]
    out = []
    for k in range(FRAMES):
        f = dict(still)
        water(f, k, horizon, shore, sun)
        pose = sk.pose_at(TIMELINE, k)[0]
        lay(f, outlined(tree, C('#3A1C44')) if art else tree)
        for x in range(feet[0], feet[1] + 3):                         # the stack's shadow, and its colour in the wet sand
            put(f, x, feet[2], C('#3C2240'))
            put(f, x, feet[2] + 1, C('#5A3850'))
            if art and 1 < x < 22:
                for y in (59, 61, 62):
                    put(f, x, y, C(mix(f[(x, y)][1], '#E04E54', .22 if y < 62 else .1)))
        stack(f, k, art)
        people = {}
        centres = (46, 58) if art else (31, 52)
        for cx in centres:
            for x in range(cx - 8, cx + 9):
                put(f, x, SOLES + 1, C('#4E3048'))
                if abs(x - cx) < 7:
                    put(f, x, SOLES, C('#5A3850'))
        if art:
            lay(f, selector(k))
            table(f, k)
        for q in wire:
            put(f, *q, C('#4A2442'))
        lay(f, bulb_cells(spots, level, k))
        if k >= DROP:
            lay(f, spray(k - DROP, ((4, 1, -1), (13, 0, 1), (20, 2, 1), (24, 0, 1)) if art else ((3, 1, -1), (12, 0, 1), (22, 1, 1)), feet[2] + 1))
        if art:
            dx, dip, way = pose
            y = 54 if way == 'dip' else 50 + (1 if dip else 0)
            hands = {'up': [(55, 38), (59, 40)], 'half': [(54, 43), (59, 43)]}.get(
                way, [(53 + round(dx / 2), y - 1), (53 + round(dx / 2), y + 1)])
            people.update(child(centres[1], pose, hands, -1))
            people.update(woman(centres[0], pose, 1, hands))
        else:
            turned = {'left': 'right', 'right': 'left'}.get(pose[2], pose[2])
            people.update(woman(centres[0], pose, 1))
            people.update(man(centres[1], (-pose[0], pose[1], turned), -1))
        lay(f, people)
        out.append(sk.render(f, lights, k))
    return out


KEEP = {INK}


def paint(v):
    sk.press(v, FITTED[v.art])


if __name__ == '__main__':
    FITTED = sk.settle({art: frames(art) for art in (False, True)}, KEEP)
    _, problems, code = sk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=KEEP, skies={'the evening sky': SKY})
    for version in ('face', 'art'):
        sk.key_frames(SLUG, (0, 5, 8, LIFT + 3, DIP + 2, DROP, DROP + 3, SETTLE + 1), version)
        sk.every_frame(SLUG, version)
    sk.panel_view(SLUG, (0, DROP + 3))
    sk.finish(problems, code)
