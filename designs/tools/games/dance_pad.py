"""dance-pad: Dance Machine, a dance machine of our own in a dark arcade, shaped like a giant
boombox: a chrome-trimmed teal cabinet with a round woofer either side of its screen, piano keys on
its top and an aerial up at the right, a magenta neon ring in the left woofer and a cyan one in the
right. In front of it stands a steel stage in nine plates, its four pads lit from inside: cyan for
left, magenta for down, amber for up, lime for right, each with a chevron of our own on it. On the
stage, seen from behind, dances a cheerful girl with two bouncing pigtails tied in yellow bands, a
coral tee, periwinkle shorts and white sneakers, lit along her outline by the screen she faces.

On the screen four lanes of chevrons rise to a row of dim ones waiting at the top, two lanes either
side of her head. Each one that reaches the top is struck white and throws four sparks as her foot
lands on its pad: the pad lights, its colour runs up her outline and across the steel, and both
woofers thump. She steps left, forward, right, and back (hand on her hip, a finger to the ceiling,
turning to grin at us over her shoulder), crouches, and jumps onto left and right together as two
arrows strike at once, arms up in a V; then she turns back to the screen for the next phrase. Every
step lands on a beat of her tune: one every four frames of 125 ms is 120 bpm, the jump on frame 0. Her
pigtails swing the other way from each move. A mirror ball hangs in the corner of the face, its
tiles catching the light in turn. The art version is the whole boombox: its carry handle over the
top, tweeters over the woofers, and a taller screen with the score line along its top, where the
arrows climb from far below."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import games_kit as gk  # noqa: E402
import paint_kit  # noqa: E402
from games_kit import M, C, N, mix, outlined  # noqa: E402

SLUG = 'dance-pad'
FRAMES = 20
SPEED = 125
META = {"title": "Dance Machine", "category": "gadget",
        "description": "A dance machine shaped like a giant boombox: arrows rise up its screen and a cheerful "
                       "dancer hits every step on the glowing floor pads. #dancegame #arcade #pixelart"}

INK = '#0A0614'
NEAR4 = ((1, 0), (-1, 0), (0, 1), (0, -1))

paint_kit.register_ramps({
    # the boombox's laminate: deep teal
    'boombox': ['#03080C', '#06121A', '#0A1C26', '#0E2834', '#123644', '#184656', '#20586A', '#2C6E80', '#40889A',
                '#5CA8B6'],
})


# ---- shapes (the figure rig after street_brawler's)

def along(a, b, x, y):
    """How far along a..b the point nearest (x, y) is (0..1), and how far off it is."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / ((dx * dx + dy * dy) or 1)))
    return t, math.hypot(x - a[0] - dx * t, y - a[1] - dy * t)


def capsule(a, b, r0, r1=None):
    """The pixels within r of the segment a..b (r going from r0 to r1 along it): {(x, y): (nx, ny)},
    n the pixel's offset from the axis over the radius."""
    r1 = r0 if r1 is None else r1
    rr = max(r0, r1)
    out = {}
    for y in range(int(math.floor(min(a[1], b[1]) - rr)) - 1, int(math.ceil(max(a[1], b[1]) + rr)) + 2):
        for x in range(int(math.floor(min(a[0], b[0]) - rr)) - 1, int(math.ceil(max(a[0], b[0]) + rr)) + 2):
            t, d = along(a, b, x, y)
            r = r0 + (r1 - r0) * t
            if d <= r:
                qx, qy = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                out[(x, y)] = ((x - qx) / r, (y - qy) / r)
    return out


def blob(cx, cy, rx, ry=None):
    """An ellipse's pixels: {(x, y): (nx, ny)}."""
    ry = rx if ry is None else ry
    out = {}
    for y in range(int(math.floor(cy - ry)) - 1, int(math.ceil(cy + ry)) + 2):
        for x in range(int(math.floor(cx - rx)) - 1, int(math.ceil(cx + rx)) + 2):
            nx, ny = (x - cx) / rx, (y - cy) / ry
            if nx * nx + ny * ny <= 1.0:
                out[(x, y)] = (nx, ny)
    return out


def lit(n):
    """How squarely a surface with offset n faces the arcade's light, above and to the left behind us."""
    nx, ny = n
    z = math.sqrt(max(0.0, 1 - nx * nx - ny * ny))
    return -0.45 * nx - 0.7 * ny + 0.55 * z


def tone(n, ramp, cut=(0.62, 0.12)):
    s = lit(n)
    return ramp[0] if s > cut[0] else ramp[1] if s > cut[1] else ramp[2]


def shaded(ramp, cut=(0.62, 0.12)):
    return lambda n: tone(n, ramp, cut)


def put_part(px, part, colour_of, line=None):
    """Lay a part over a figure's pixels; where its edge lies over parts already drawn, the line colour
    (if any) separates it from them."""
    for p, n in part.items():
        edge = any((p[0] + dx, p[1] + dy) not in part for dx, dy in NEAR4)
        if edge and line and p in px:
            px[p] = line
        else:
            px[p] = colour_of(n)


# ---- the dancer

SKIN = ('#F8C89C', '#DC9468', '#A45E3C')
HAIR = ('#C8784A', '#8E4626', '#5A220E')
TEE = ('#FF9C84', '#F2504A', '#B0283A')
SHORTS = ('#A8B4FF', '#6C78E8', '#3E44A8')
SHOE = ('#FFFFFF', '#D2DAF0', '#8A92B8')
SOLE = '#38E4FF'
BAND = ('#FFF4A0', '#FFD23C')
RIM = '#B4C0FF'
EYE, MOUTH, BLUSH = '#2A1018', '#8A1C30', '#F48C8C'

# Joints of each pose, facing away from us toward the screen, from the middle between the feet
# (y up is negative). l: her left (our left), r: her right. PAD: how far the side pads are.
PAD = 9.0
POSES = {
    'lift_l': dict(foot_l=(-5.5, -2), knee_l=(-5.2, -5.6), hip_l=(-2.4, -9.0), foot_r=(2.8, 0), knee_r=(2.6, -4.6),
                   hip_r=(1.2, -9.0), neck=(-0.6, -16.0), head=(-0.7, -19.8), sh_l=(-3.9, -15.4),
                   elbow_l=(-6.6, -13.4), hand_l=(-8.2, -11.0), sh_r=(2.7, -15.4), elbow_r=(5.0, -13.6),
                   hand_r=(5.6, -16.6)),
    'step_l': dict(foot_l=(-PAD, 0), knee_l=(-8.0, -4.6), hip_l=(-4.2, -8.6), foot_r=(2.8, 0), knee_r=(1.4, -4.4),
                   hip_r=(-0.6, -8.6), neck=(-2.2, -15.6), head=(-2.4, -19.4), sh_l=(-5.5, -15.0),
                   elbow_l=(-8.6, -13.6), hand_l=(-11.0, -12.4), sh_r=(1.1, -15.0), elbow_r=(3.2, -18.2),
                   hand_r=(3.6, -21.6)),
    'step_u': dict(foot_l=(-2.8, 0), knee_l=(-2.8, -4.8), hip_l=(-1.8, -9.6), foot_r=(2.0, -5.5), knee_r=(3.4, -8.0),
                   hip_r=(1.8, -10.0), neck=(0, -17.0), head=(0, -20.8), sh_l=(-3.3, -16.4), elbow_l=(-6.4, -17.4),
                   hand_l=(-6.8, -20.6), sh_r=(3.3, -16.4), elbow_r=(6.4, -17.4), hand_r=(6.8, -20.6)),
    'step_d': dict(foot_l=(-1.8, 5.5), knee_l=(-3.0, 1.0), hip_l=(-1.8, -7.6), foot_r=(2.8, 0), knee_r=(3.2, -4.0),
                   hip_r=(1.8, -7.6), neck=(0, -14.6), head=(0, -18.4), sh_l=(-3.3, -14.0), elbow_l=(-5.8, -11.4),
                   hand_l=(-3.6, -9.2), sh_r=(3.3, -14.0), elbow_r=(6.0, -16.6), hand_r=(8.4, -19.4)),
    'crouch': dict(foot_l=(-2.8, 0), knee_l=(-4.2, -3.6), hip_l=(-1.8, -7.2), foot_r=(2.8, 0), knee_r=(4.2, -3.6),
                   hip_r=(1.8, -7.2), neck=(0, -14.2), head=(0, -18.0), sh_l=(-3.3, -13.6), elbow_l=(-6.0, -11.0),
                   hand_l=(-6.4, -8.0), sh_r=(3.3, -13.6), elbow_r=(6.0, -11.0), hand_r=(6.4, -8.0)),
    'air': dict(foot_l=(-4.5, -3), knee_l=(-4.8, -7.0), hip_l=(-1.8, -11.0), foot_r=(4.5, -3), knee_r=(4.8, -7.0),
                hip_r=(1.8, -11.0), neck=(0, -18.0), head=(0, -21.8), sh_l=(-3.3, -17.4), elbow_l=(-6.2, -20.0),
                hand_l=(-7.4, -23.4), sh_r=(3.3, -17.4), elbow_r=(6.2, -20.0), hand_r=(7.4, -23.4)),
    'jump': dict(foot_l=(-PAD, 0), knee_l=(-7.2, -4.4), hip_l=(-2.0, -8.4), foot_r=(PAD, 0), knee_r=(7.2, -4.4),
                 hip_r=(2.0, -8.4), neck=(0, -15.4), head=(0, -19.2), sh_l=(-3.3, -14.8), elbow_l=(-6.6, -18.0),
                 hand_l=(-8.6, -21.6), sh_r=(3.3, -14.8), elbow_r=(6.6, -18.0), hand_r=(8.6, -21.6)),
    # rests between steps: weight in the middle, one fist pumped up by her shoulder
    'groove': dict(foot_l=(-2.8, 0), knee_l=(-3.0, -4.5), hip_l=(-1.6, -8.8), foot_r=(2.8, 0), knee_r=(3.4, -4.3),
                   hip_r=(2.0, -8.6), neck=(0.3, -15.8), head=(0.4, -19.6), sh_l=(-3.0, -15.2), elbow_l=(-5.8, -12.6),
                   hand_l=(-6.4, -9.6), sh_r=(3.6, -15.2), elbow_r=(6.4, -14.0), hand_r=(5.8, -17.6)),
    # the knee coming up before she steps forward, and the foot coming back before she steps back
    'lift_u': dict(foot_l=(-2.8, 0), knee_l=(-3.0, -4.6), hip_l=(-1.8, -9.0), foot_r=(2.6, -3.4), knee_r=(3.2, -7.0),
                   hip_r=(1.8, -9.2), neck=(0, -16.2), head=(0, -20.0), sh_l=(-3.3, -15.6), elbow_l=(-6.0, -14.6),
                   hand_l=(-6.6, -17.4), sh_r=(3.3, -15.6), elbow_r=(6.0, -14.6), hand_r=(6.6, -17.4)),
    'lift_d': dict(foot_l=(-2.4, -2.4), knee_l=(-3.6, -5.2), hip_l=(-1.8, -8.8), foot_r=(2.8, 0), knee_r=(3.2, -4.4),
                   hip_r=(1.8, -8.8), neck=(0, -15.8), head=(0, -19.6), sh_l=(-3.3, -15.2), elbow_l=(-5.8, -12.4),
                   hand_l=(-4.2, -10.0), sh_r=(3.3, -15.2), elbow_r=(5.8, -15.0), hand_r=(7.2, -17.2)),
}
for name, a in (('lift_r', 'lift_l'), ('step_r', 'step_l'), ('groove_l', 'groove')):
    POSES[name] = {k.replace('_l', '_R').replace('_r', '_l').replace('_R', '_r'): (-x, y)
                   for k, (x, y) in POSES[a].items()}

# The steps: the frame each lands, the pads it lands on. Arrows reach the top of the screen then. A step
# every 4 frames of 125 ms is one beat at 120 bpm, and frame 0 is the tune's first beat, so every step
# lands on a beat: left, up, right, down, and the jump onto left and right together on frame 0.
STEPS = [(4, 'L'), (8, 'U'), (12, 'R'), (16, 'D'), (0, 'L'), (0, 'R')]
# (pose, bob) each frame; LOOK: the frames she looks back at us over her shoulder, grinning
PLAN = [('jump', 1), ('jump', 0), ('jump', 0), ('lift_l', 0), ('step_l', 1), ('step_l', 0), ('groove', 1),
        ('lift_u', 0), ('step_u', 1), ('step_u', 0), ('groove_l', 1), ('lift_r', 0), ('step_r', 1), ('step_r', 0),
        ('groove', 1), ('lift_d', 0), ('step_d', 1), ('step_d', 0), ('crouch', 0), ('air', 0)]
LOOK = {16, 17, 18, 19, 0, 1, 2}


SCALE = 1.1         # the poses are drawn for a dancer 25 px tall; she stands a little taller


def joints(pose, x0, y0, bob):
    return {k: (x0 + SCALE * v[0], y0 + SCALE * v[1] + (0 if k.startswith(('foot', 'knee')) else bob))
            for k, v in POSES[pose].items()}


def leg(px, hip, knee, foot, glow, line):
    """A leg: the shorts' leg over the thigh, a bare shin, a white sock and a sneaker, its heel to us."""
    thigh = capsule(hip, knee, 1.7, 1.4)
    shorts_to = hip[1] + 0.55 * (knee[1] - hip[1])
    for p, n in thigh.items():
        edge = any((p[0] + dx, p[1] + dy) not in thigh for dx, dy in NEAR4)
        px[p] = line if edge and p in px else tone(n, SHORTS if p[1] <= shorts_to else SKIN)
    put_part(px, capsule(knee, foot, 1.3, 1.1), shaded(SKIN), line)
    fx, fy = foot
    sock = capsule((fx, fy - 2.0), (fx, fy - 1.0), 1.2)
    for p, n in sock.items():
        px[p] = SHOE[0] if lit(n) > 0.3 else SHOE[1]
    shoe = blob(fx, fy, 1.9, 1.3)
    for p, n in shoe.items():
        c = SHOE[2] if n[1] > 0.45 else SHOE[0] if lit(n) > 0.5 else SHOE[1]
        if n[1] > 0.75:
            c = SOLE
        px[p] = c
    if glow:
        colour, a = glow
        for p in list(shoe) + list(sock):
            px[p] = mix(px[p], colour, a)


def arm(px, sh, elbow, hand, line):
    put_part(px, capsule(sh, elbow, 1.2, 1.05), lambda n: tone(n, SKIN), line)
    sleeve = capsule(sh, (sh[0] + 0.45 * (elbow[0] - sh[0]), sh[1] + 0.45 * (elbow[1] - sh[1])), 1.5)
    for p, n in sleeve.items():
        px[p] = tone(n, TEE)
    put_part(px, capsule(elbow, hand, 1.0, 1.0), shaded(SKIN), line)
    wx, wy = elbow[0] + 0.78 * (hand[0] - elbow[0]), elbow[1] + 0.78 * (hand[1] - elbow[1])
    for p, n in blob(wx, wy, 1.1).items():
        px[p] = BAND[0] if lit(n) > 0.3 else BAND[1]
    for p, n in blob(*hand, 1.3).items():
        px[p] = tone(n, SKIN)


# Her head, 7 x 7 from its top left: from behind, hair parted down the middle; looking back over her
# left shoulder, her face turned to us with a closed, happy eye and a grin.
HEAD_BACK = ['.HHdhh.',
             'HHHdhhd',
             'HHhdhhd',
             'Hhhdhhd',
             'hhhdhdd',
             'hhhhhdd',
             '.Shhdd.']
HEAD_LOOK = ['.HHHhh.',
             'HHHHhhd',
             'Hssshhd',
             'kskkhhd',
             'ssssshd',
             'bswwshd',
             '.smmsd.']
HEAD_COLOURS = {'H': HAIR[0], 'h': HAIR[1], 'd': HAIR[2], 's': SKIN[0], 'S': SKIN[1], 'k': EYE, 'b': BLUSH,
                'm': MOUTH, 'w': '#FFFFFF'}


def head(px, c, look, swing):
    """Her head, with a pigtail either side tied with a yellow band; swing (dx, dy) throws them."""
    cx, cy = c
    x0, y0 = int(round(cx - 3)), int(round(cy - 3.5))
    sx_, sy_ = swing
    for side in (-1, 1):
        root = (x0 + 3 + side * 3.6, y0 + 3.6)
        tip = (root[0] + side * 2.6 + sx_, root[1] + 3.2 + sy_)
        mid = ((root[0] + tip[0]) / 2 + side * 0.6, (root[1] + tip[1]) / 2 - 0.4)
        for a, b, r0, r1 in ((root, mid, 1.5, 1.4), (mid, tip, 1.4, 0.9)):
            for p, n in capsule(a, b, r0, r1).items():
                px[p] = tone(n, HAIR)
        px[(int(round(root[0])), int(round(root[1])))] = BAND[1]
        px[(int(round(root[0])), int(round(root[1])) + 1)] = BAND[1]
    rows = HEAD_LOOK if look else HEAD_BACK
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in HEAD_COLOURS:
                px[(x0 + i, y0 + j)] = HEAD_COLOURS[ch]


def dancer(pose, x0, y0, bob, look, glows, swing=(0, 0)):
    """The dancer in a pose at (x0, y0) (the middle between her feet, on the stage): {(x, y): colour},
    outlined, lit along her top and sides by the screen she faces."""
    j = joints(pose, x0, y0, bob)
    px = {}
    seam = SHORTS[2]
    order = sorted(('l', 'r'), key=lambda s: j['foot_' + s][1])     # the farther foot first
    for s in order:
        leg(px, j['hip_' + s], j['knee_' + s], j['foot_' + s], glows.get(s), seam)
    hipc = ((j['hip_l'][0] + j['hip_r'][0]) / 2, (j['hip_l'][1] + j['hip_r'][1]) / 2)
    for p, n in capsule((hipc[0] - 1.6, hipc[1] + 0.4), (hipc[0] + 1.6, hipc[1] + 0.4), 2.1).items():
        px[p] = tone(n, SHORTS)
    hx, hy = j['head']
    for p, n in capsule((hx, hy + 2.5), (hx, hy + 4.5), 1.2).items():
        px[p] = tone(n, SKIN)
    body = capsule(hipc, (j['neck'][0], j['neck'][1] + 1.0), 3.0, 3.5)
    for p, n in body.items():
        px[p] = tone(n, TEE, (0.55, 0.05)) if p[1] < hipc[1] - 0.6 else tone(n, SHORTS)
    for s in ('l', 'r'):
        arm(px, j['sh_' + s], j['elbow_' + s], j['hand_' + s], TEE[2])
    head(px, j['head'], look, swing)
    for side, a in (((0, -1), 0.45), ((-1, 0), 0.3), ((1, 0), 0.3)):
        px = gk.rimmed(px, RIM, side=side, amount=a)
    return outlined(px, INK)


def figure_at(k, lay, glows=None):
    """The dancer in frame k, her pigtails thrown the other way from where her head just went."""
    fx, fy = lay.feet
    pose, bob = PLAN[k]
    ppose, pbob = PLAN[k - 1]
    hx, hy = joints(pose, fx, fy, bob)['head']
    px_, py_ = joints(ppose, fx, fy, pbob)['head']
    swing = (max(-2.0, min(2.0, -0.7 * (hx - px_))), max(-2.0, min(1.5, -0.8 * (hy - py_))))
    return dancer(pose, fx, fy, bob, k in LOOK, glows or {}, swing)


# ---- where everything is

class Layout:
    def __init__(self, art):
        self.art = art
        self.top = 8 if art else 26                  # the boombox's top row
        self.base = 46                               # its last row
        self.screen = (14, 10 if art else 28, 49, 43)  # inside the bezel: x0, y0, x1, y1
        self.target = 19 if art else 29              # the row the arrows' tops reach
        self.hud = 12                                # the art version's score line, at the screen's top
        self.tweeters = [(6.5, 20.0), (56.5, 20.0)] if art else []
        self.lanes = {'L': 17, 'D': 25, 'U': 38, 'R': 46}   # each lane's middle column
        self.speakers = [(6.5, 37.0), (56.5, 37.0)]
        self.woofer = 6.2
        self.feet = (31.5, 56)                       # the middle between her feet, standing in the middle
        # the stage's top: its back row, the rows its pads split at, its front, and its lip
        self.rows = (47, 51, 57, 62)
        self.half = (13.0, 17.5)                     # half its width at the back and the front


LANE = {'L': '#38E4FF', 'D': '#FF46C0', 'U': '#FFB22C', 'R': '#86F44A'}
PAD_AT = {'U': (1, 0), 'L': (0, 1), 'R': (2, 1), 'D': (1, 2)}


# ---- arrows: our own, a thick chevron in each lane's colour

CHEVRON = ['...#...',
           '..###..',
           '.##.##.',
           '##...##']


def chevron(way):
    """The arrow's pixels pointing `way`, in a box 7 across its lane: {(i, j): shade}, 0 its lit
    edge, 1 its body, 2 its tips. Up and down are 7 x 4, left and right 4 x 7."""
    px = {(i, j) for j, row in enumerate(CHEVRON) for i, ch in enumerate(row) if ch == '#'}
    turn = {'U': lambda i, j: (i, j), 'D': lambda i, j: (i, 3 - j), 'L': lambda i, j: (j, i),
            'R': lambda i, j: (3 - j, i)}[way]
    px = {turn(i, j) for i, j in px}
    tip = {'U': lambda i, j: j == 3, 'D': lambda i, j: j == 0, 'L': lambda i, j: i == 3,
           'R': lambda i, j: i == 0}[way]
    out = {}
    for (i, j) in px:
        top = (i, j - 1) not in px
        left = (i - 1, j) not in px
        out[(i, j)] = 2 if tip(i, j) and not (top and left) else 0 if top and left else 0 if top and i < 3 else 1
    return out


def arrow_box(way, cx, y):
    """Where an arrow's box goes so that it sits in the lane at column cx with its top at row y."""
    return (cx - 3, y) if way in 'UD' else (cx - 1, y - 1)


def arrow(way, cx, y, colour, state='fly'):
    """An arrow in the lane at column cx, its top at row y: flying up, waiting at the top (dim), or
    struck."""
    x, y = arrow_box(way, cx, y)
    tones = {'fly': (mix(colour, '#FFFFFF', 0.5), colour, mix(colour, '#000000', 0.3)),
             'wait': (mix(colour, SCREEN[0], 0.45), mix(colour, SCREEN[0], 0.6), mix(colour, SCREEN[0], 0.7)),
             'hit': ('#FFFFFF', '#FFFFFF', mix(colour, '#FFFFFF', 0.5)),
             'glow': (mix(colour, '#FFFFFF', 0.4), mix(colour, '#FFFFFF', 0.15), colour)}[state]
    return {(x + i, y + j): tones[sh] for (i, j), sh in chevron(way).items()}


def since(k, frame):
    """How many frames ago `frame` was, round the loop."""
    return (k - frame) % FRAMES


SCREEN = ('#0A1240', '#160E52')      # the screen's own dark, top and foot
RISE = 2                             # how many rows an arrow climbs each frame


def screen(lay, k):
    """What the screen shows in frame k: four lanes, each with its arrow waiting at the top and arrows
    rising to it; one that reaches it is struck white, throwing sparks, as her foot lands."""
    x0, y0, x1, y1 = lay.screen
    d = {}
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            d[(x, y)] = mix(SCREEN[0], SCREEN[1], (y - y0) / max(1, y1 - y0))
    for way, cx in lay.lanes.items():
        for y in range(y0, y1 + 1):
            for x in range(cx - 3, cx + 4):
                d[(x, y)] = mix(d[(x, y)], '#2A3C9C', 0.16)
    for way, cx in lay.lanes.items():
        hit = [f for f, w in STEPS if w == way]
        col = LANE[way]
        age = min(since(k, f) for f in hit)
        d.update(arrow(way, cx, lay.target, col, 'hit' if age == 0 else 'glow' if age == 1 else 'wait'))
        for f in hit:
            dt = (f - k) % FRAMES
            y = lay.target + RISE * dt
            if 0 < dt and y <= y1:
                d.update({p: c for p, c in arrow(way, cx, y, col).items() if p[1] <= y1})
        ty = lay.target
        if age == 0:
            for dx, dy in ((-4, -1), (4, -1), (-4, 4), (4, 4)):
                d[(cx + dx, ty + dy)] = '#FFFFFF'
        if age == 1:
            for dx, dy in ((-5, -1), (5, -1), (-5, 5), (5, 5)):
                d[(cx + dx, ty + dy)] = mix(col, '#FFFFFF', 0.3)
    if lay.art:
        glad = since(k, STEPS[-1][0]) < 3
        for y in range(y0, lay.hud + 6):
            for x in range(x0, x1 + 1):
                d[(x, y)] = '#05081E'
        for x in range(x0, x1 + 1):
            d[(x, lay.hud + 6)] = '#2A3C9C'
        d.update(gk.hud(48250, lives=0, y=lay.hud, x0=x0 + 2, x1=x1 - 2, colours=('o', 'y' if glad else 'w')))
    return {p: c for p, c in d.items() if x0 <= p[0] <= x1 and y0 <= p[1] <= y1}


# ---- the stage

def stage_cell(lay, x, y):
    """Which cell of the stage's 3 x 3 (col, row) a pixel of its top is in, and where in it (0..1 across,
    0..1 down); None off the stage."""
    r = lay.rows
    if not r[0] <= y < r[3]:
        return None
    t = (y + 0.5 - r[0]) / (r[3] - r[0])
    half = lay.half[0] + (lay.half[1] - lay.half[0]) * t
    u = (x + 0.5 - 32) / half * 1.5 + 1.5
    if not 0 <= u < 3:
        return None
    row = 0 if y < r[1] else 1 if y < r[2] else 2
    lo, hi = (r[0], r[1]) if row == 0 else (r[1], r[2]) if row == 1 else (r[2], r[3])
    return int(u), row, u - int(u), (y + 0.5 - lo) / (hi - lo)


MARKS = {'U': ['.#.', '#.#'], 'D': ['##...##', '.##.##.', '..###..'], 'L': ['.##', '##.', '.##'],
         'R': ['##.', '.##', '##.']}


def pad_pixels(lay):
    """Each pad's pixels: {way: {(x, y): 'edge' | 'face' | 'mark'}}, and its middle."""
    out = {w: {} for w in PAD_AT}
    for y in range(N):
        for x in range(N):
            c = stage_cell(lay, x, y)
            if not c:
                continue
            col, row, s, t = c
            for way, at_ in PAD_AT.items():
                if at_ == (col, row) and 0.08 < s < 0.92 and 0.1 < t < 0.95:
                    out[way][(x, y)] = 'face'
    mids = {}
    for way, px in out.items():
        xs = [p[0] for p in px]
        ys = [p[1] for p in px]
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        mids[way] = (cx, cy, (max(xs) - min(xs)) / 2, (max(ys) - min(ys)) / 2)
        for p in px:
            if any((p[0] + dx, p[1] + dy) not in px for dx, dy in NEAR4):
                px[p] = 'edge'
        mark = MARKS[way]
        h, w = len(mark), len(mark[0])
        for j, row in enumerate(mark):
            for i, ch in enumerate(row):
                if ch == '#':
                    p = (int(round(cx - (w - 1) / 2)) + i, int(round(cy - (h - 1) / 2)) + j)
                    if p in px:
                        px[p] = 'mark'
    return out, mids


def pad_level(way, k):
    """How lit a pad is in frame k: full when a foot lands on it and while it stays, then fading."""
    best = 0.0
    for f, w in STEPS:
        if w == way and since(k, f) < 4:
            best = max(best, (1.0, 1.0, 0.55, 0.25)[since(k, f)])
    return best


def paint_stage(v, lay):
    """The stage: a steel top in nine plates, chrome round its edge, its lip toward us with a row of little
    lamps in the pads' colours. Returns its pixels, and those of its plates."""
    stage, plates = set(), set()
    r = lay.rows
    for y in range(r[0], N):
        for x in range(N):
            c = stage_cell(lay, x, min(y, r[3] - 1))
            if not c:
                continue
            if y >= r[3]:
                gk.put(v, x, y, M('trim', 6.5, 1.0) if y == r[3] else M('cabinet', 2.2, 0.4))
                if y == r[3] + 1 and x % 3 == 1:
                    gk.put(v, x, y, C(mix(LANE['LDUR'[(x // 3) % 4]], '#000000', 0.25)))
            else:
                col, row, s, t = c
                seam = s < 0.07 or s > 0.93 or t < 0.12
                edge = y == r[0] or stage_cell(lay, x - 1, y) is None or stage_cell(lay, x + 1, y) is None
                gk.put(v, x, y, M('trim', 5.0, 1.0) if edge else M('cabinet', 1.4 if seam else 2.8, 1.0))
                if not edge:
                    plates.add((x, y))
            stage.add((x, y))
    return stage, plates


def carpet(v, lay, stage):
    """The arcade's carpet either side of the stage, its swirls."""
    floor = set()
    for y in range(lay.base + 1, N):
        for x in range(N):
            if (x, y) in stage:
                continue
            gk.put(v, x, y, M('carpet', 1.3 + 0.06 * (y - lay.base), 0.8))
            floor.add((x, y))
    ring = ['.##.', '#..#', '.##.']
    swirls = ((1, 50, 'weave_teal', ['##']), (6, 54, 'weave_pink', ring), (1, 58, 'weave_gold', ['#']),
              (3, 61, 'weave_teal', ring), (9, 60, 'weave_gold', ['##']), (60, 50, 'weave_gold', ['##']),
              (54, 54, 'weave_teal', ring), (62, 58, 'weave_pink', ['#']), (57, 61, 'weave_pink', ring),
              (53, 60, 'weave_gold', ['##']))
    for x0, y0, ramp, rows in swirls:
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch == '#' and (x0 + i, y0 + j) in floor:
                    gk.put(v, x0 + i, y0 + j, M(ramp, 2.6, 0.8))
    return floor


# ---- the boombox

def paint_boombox(v, lay):
    """The cabinet: a giant boombox, its two woofers either side of the screen, keys on its top at the
    left and an aerial up at the right."""
    x0, y0, x1, y1 = lay.screen
    for y in range(lay.top, lay.base + 1):
        for x in range(N):
            if x in (0, N - 1) and y in (lay.top, lay.base):
                continue
            if y == lay.top:
                p = M('trim', 6.0, 1.0)
            elif y == lay.top + 1:
                p = M('trim', 3.0, 0.8)
            elif y == lay.base:
                p = M('trim', 3.0, 0.5)
            elif y == lay.base - 1:
                p = M('trim', 5.0, 0.8)
            elif x in (0, N - 1):
                p = M('trim', 3.5, 0.6)
            else:
                p = M('boombox', 3.4 - 0.8 * (y - lay.top) / (lay.base - lay.top), 1.0)
            gk.put(v, x, y, p)
    # a stripe along each side under the top, in its woofer's colour
    for x in range(1, N - 1):
        if not x0 - 1 <= x <= x1 + 1:
            colour = '#FF46C0' if x < 32 else '#38E4FF'
            gk.put(v, x, lay.top + 2, C(mix(colour, '#000000', 0.35)))
    # the bezel round the screen
    for y in range(y0 - 1, y1 + 2):
        for x in range(x0 - 1, x1 + 2):
            if x in (x0 - 1, x1 + 1) or y in (y0 - 1, y1 + 1):
                gk.put(v, x, y, M('trim', 6.5 if y == y0 - 1 or x == x0 - 1 else 3.6, 1.0))
            else:
                gk.put(v, x, y, C(SCREEN[0]))
    # the woofers: a chrome ring, a dark surround, a cone lit from the upper left
    for cx, cy in lay.speakers:
        for p, n in blob(cx, cy, lay.woofer + 0.5).items():
            d = math.hypot(*n) * (lay.woofer + 0.5)
            if d > lay.woofer - 0.5:
                q = M('trim', 7.5 if lit(n) > 0.4 else 5.0 if lit(n) > 0 else 3.0, 1.0)
            elif d > lay.woofer - 1.5:
                q = C('#120820')
            else:
                q = M('crt', 2.6 + 2.6 * max(0.0, lit(n)), 1.0)
            gk.put(v, *p, q)
    # the tweeters above the woofers (art version)
    for cx, cy in lay.tweeters:
        for p, n in blob(cx, cy, 3.6).items():
            d = math.hypot(*n) * 3.6
            q = M('trim', 7.5 if lit(n) > 0.4 else 4.5, 1.0) if d > 2.6 else C('#120820') if d > 1.8 else \
                M('crt', 3.0 + 4.0 * max(0.0, lit(n)), 1.0)
            gk.put(v, *p, q)
        gk.put(v, int(cx) - 1, int(cy) - 1, C('#E8EEFF'))
    if lay.art:
        handle(v, lay)
    # the keys along the top at the left, one pressed down: play
    ky = lay.top - 2
    for i in range(4):
        kx = 2 + 3 * i
        down = i == 1
        for x in (kx, kx + 1):
            gk.put(v, x, ky + 1, M('trim', 4.0 if down else 7.0, 1.0))
            if not down:
                gk.put(v, x, ky, M('trim', 8.5, 1.0))
    # the aerial, out of its socket at the right, slanting up and out
    for y in range(3, lay.top):
        t = (lay.top - y) / (lay.top - 3)
        x = int(round(56 + 5 * t))
        gk.put(v, x, y, M('trim', 7.0, 1.0))
    gk.put(v, 61, 2, M('trim', 9.0, 1.0))
    gk.put(v, 62, 2, M('trim', 6.0, 1.0))
    gk.put(v, 61, 1, M('trim', 7.0, 1.0))
    gk.put(v, 55, lay.top - 1, M('trim', 4.0, 1.0))
    gk.put(v, 56, lay.top - 1, M('trim', 6.0, 1.0))
    gk.put(v, 57, lay.top - 1, M('trim', 4.0, 1.0))


def handle(v, lay):
    """The art version's carry handle: a chrome bar on two posts, over the screen."""
    for y in range(1, lay.top):
        for x in range(15, 49):
            post = x in (15, 16, 47, 48) and y >= 3
            bar = y in (1, 2) and 17 <= x <= 46
            corner = (x, y) in ((16, 2), (47, 2), (15, 3), (48, 3))
            if bar or post or corner:
                lit_ = y == 1 or x in (15, 47) or (x, y) in ((16, 2), (15, 3))
                gk.put(v, x, y, M('trim', 8.0 if lit_ else 4.5, 1.0))


BALL = (5.5, 9.0, 4.4)          # the mirror ball over the face's top left corner: its middle and radius


def mirror_ball(v):
    """A mirror ball hanging in the corner: tiles two pixels square, lit from the upper left, on a chain."""
    cx, cy, r = BALL
    for y in range(0, int(cy - r) + 1):
        gk.put(v, int(cx), y, M('trim', 3.0 if y % 2 else 4.5, 1.0))
    for p, n in blob(cx, cy, r).items():
        tile = (p[0] // 2 + p[1] // 2) % 2
        s_ = lit(n)
        step = 8.6 if s_ > 0.75 else 6.6 if s_ > 0.45 else 4.6 if s_ > 0.1 else 2.8
        gk.put(v, *p, M('trim', step - (1.4 if tile else 0), 1.0))


def ball_glints():
    """Three tiles of the ball catching the light in turn, as it turns."""
    out = [dict() for _ in range(FRAMES)]
    for (x, y, start, c) in ((3, 7, 3, '#FFFFFF'), (6, 11, 10, '#FFC8EC'), (7, 6, 16, '#C8F8FF')):
        for k, f in enumerate(gk.glint(FRAMES, x, y, start, colour=c, dim=mix(c, '#8890B0', 0.4))):
            out[k].update(f)
    return out


def thump(k):
    """How hard the woofers push in frame k: on every step, hardest on the jump, gone in two frames."""
    out = 0.0
    for f, _ in STEPS:
        a = since(k, f)
        if a < 3:
            out = max(out, (1.0, 0.45, 0.15)[a])
    return out


def woofer_lights(lay):
    """The neon ring inside each woofer's chrome, magenta and cyan, brighter as it thumps, and the dust
    cap pushing out a pixel."""
    out = []
    for k in range(FRAMES):
        a = thump(k)
        d = {}
        for (cx, cy), colour in zip(lay.speakers, ('#FF46C0', '#38E4FF')):
            for p, n in blob(cx, cy, lay.woofer - 0.5).items():
                if math.hypot(*n) * (lay.woofer - 0.5) > lay.woofer - 1.5:
                    d[p] = mix(mix(colour, '#000000', 0.5), mix(colour, '#FFFFFF', 0.2 * lit(n) + 0.1), 0.4 + 0.6 * a)
            for p, n in blob(cx, cy, 1.5 + (1.0 if a > 0.9 else 0.0)).items():
                d[p] = mix('#3A4262', '#D4DCF0', max(0.0, lit(n)))
        out.append(d)
    return out


# ---- the picture

PADS = {}


def glow_above(v, lay):
    """The machine's light on the dark wall over its top: an even band fading in a few rows, so no
    edge round the clock (after claw_machine's)."""
    for y in range(max(0, lay.top - 5), lay.top):
        a = 0.2 * ((y - lay.top + 6) / 6) ** 2
        for x in range(N):
            p = v.back.get(x, y)
            v.back.put(x, y, C(mix(p[1], '#7A3CB4', a)))


def paint(v):
    lay = Layout(v.art)
    gk.backdrop(v, [(0, '#05050C'), (26, '#0A0916'), (46, '#120E24'), (63, '#120E24')])
    glow_above(v, lay)
    paint_boombox(v, lay)
    stage, plates = paint_stage(v, lay)
    floor = carpet(v, lay, stage)
    pads, mids = pad_pixels(lay)
    PADS.clear()
    PADS.update(pads)
    # the screen's cool light down on the stage, and each pad's light round it when a foot lands
    x0, y0, x1, y1 = lay.screen
    gk.shine(v, gk.spill(x0, y0, x1, y1 + 3, reach=12, spread=0.6), 'violet', steps=1.6, tint=0.25,
             only=stage | floor)
    for way, (cx, cy, rx, ry) in mids.items():
        lv = [pad_level(way, k) for k in range(FRAMES)]
        big = 1.4 if way == 'U' else 1.0
        gk.shine(v, gk.pool(cx, cy, (rx + 5) * big, (ry + 3) * big), LANE[way], lv, steps=1.4, tint=0.7,
                 only=(plates | floor) - set(pads[way]))
    v.anim('woofers', woofer_lights(lay), role='light', lit=False)
    if not v.art:
        mirror_ball(v)
        v.anim('glints', ball_glints(), role='light', lit=False)
    pad_frames = []
    for k in range(FRAMES):
        d = {}
        for way, px in pads.items():
            a = pad_level(way, k)
            col = LANE[way]
            for p, what in px.items():
                if what == 'mark':
                    c = mix(mix(col, '#000000', 0.12), '#FFFFFF', a)
                elif what == 'edge':
                    c = mix(mix(col, '#000000', 0.55), mix(col, '#FFFFFF', 0.2), a)
                else:
                    c = mix(mix(col, '#06040E', 0.84), mix(col, '#FFFFFF', 0.1), a)
                d[p] = c
        pad_frames.append(d)
    v.anim('pads', pad_frames, role='light', lit=False)
    v.anim('action', action(v, lay, mids, pad_frames), lit=False)


def pad_light(fig, cx, cy, rx, colour, a):
    """A lit pad's colour on the dancer: along her outline and the edge inside it, strongest low down
    and over the pad."""
    out = dict(fig)
    for p, c in fig.items():
        up = cy - p[1]
        side = abs(p[0] - cx) - rx
        if not (-3 <= up <= 10 and side < 3):
            continue
        s = a * (1 - max(0, up) / 11) * (1.0 if side < 0 else 0.5)
        if c == INK:
            out[p] = mix(INK, colour, 0.8 * s)
        elif any(fig.get((p[0] + dx, p[1] + dy)) == INK for dx, dy in NEAR4):
            out[p] = mix(c, colour, 0.4 * s)
    return out


def shadow(k, lay):
    """Her shadow on the stage, cast toward us by the screen's light: a soft dark oval under each foot
    on the stage (not on a lit pad), and one under her as she jumps. {(x, y): how dark}."""
    fx, fy = lay.feet
    pose, bob = PLAN[k]
    j = joints(pose, fx, fy, bob)
    out = {}
    feet = [j['foot_l'], j['foot_r']] if pose != 'air' else [(fx, fy)]
    for x, y in feet:
        y = fy + (y - fy if pose != 'air' else 0)
        for (px, py), n in blob(x + 0.3, y + 1.4, 2.6 if pose != 'air' else 4.5, 1.0).items():
            out[(px, py)] = max(out.get((px, py), 0.0), 0.5 if abs(n[0]) < 0.6 else 0.3)
    return out


def action(v, lay, mids, pad_frames):
    """The screen and the dancer in front of it, her shadow under her, lit from below by the pads she
    lands on."""
    out = []
    for k in range(FRAMES):
        d = dict(screen(lay, k))
        for p, a in shadow(k, lay).items():
            if any(p in pad_pixels_of and pad_level(w, k) > 0.3 for w, pad_pixels_of in PADS.items()):
                continue
            d[p] = mix(pad_frames[k].get(p) or gk.under(v, *p, k), '#000000', a)
        glows = {}
        for s, way in (('l', 'L'), ('r', 'R')):
            if pad_level(way, k) and PLAN[k][0] in ('step_' + s, 'jump'):
                glows[s] = (LANE[way], 0.3 * pad_level(way, k))
        fig = figure_at(k, lay, glows)
        for way, (cx, cy, rx, ry) in mids.items():
            a = pad_level(way, k)
            if a:
                fig = pad_light(fig, cx, cy, rx, LANE[way], a)
        d.update(fig)
        out.append(d)
    return out


if __name__ == '__main__':
    gk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
