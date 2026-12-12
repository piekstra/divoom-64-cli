"""mini-golf: Mini Golf, the windmill hole of a mini golf course of our own. A toy windmill in cream and mint stripes,
with a round red cap and six bright sails, stands on a lane of green felt with a white border. The lane runs up
from the foreground through a low tunnel in the mill's foot, comes out behind it and bends round to the cup.

The story, once a loop: a grandfather in a sun visor putts; the ball rolls up the lane, waits while a sail
passes in front of the tunnel, slips in, comes out at the other side, follows the bend, wavers on the cup's rim and
drops in. He raises his putter and his granddaughter claps; he takes a new ball from his pocket and sets it down,
which is where the loop began.

The six sails are three colours, twice, so half a turn joins the loop: one sail passes a pixel in 16
frames. Each sail is a deep edge, then a bright panel, and has no dark outline, so a pixel it crosses darkens
once and lightens once. Six never make a cross.

On the face the mill is small and all of it turns below row 28; in the art version it stands tall."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageSequence  # noqa: E402
import games_kit as gk  # noqa: E402
from games_kit import C, N, DESIGNS, contrast, mix, rgb, near_calm, outlined, sprite, stops_colour, text  # noqa: E402

SLUG = 'mini-golf'
FRAMES = 48
SPEED = 200
META = {"title": "Mini Golf", "category": "creative",
        "description": "The windmill hole: the ball waits for a sail to pass, slips through the tunnel and rolls round "
                       "the bend into the cup. #minigolf #windmill #pixelart"}

INK = '#20203C'
TEXT = ('#0A1840', '#5C0A38')                        # the series' daytime pair: navy and plum on a light sky
MIN_TEXT_CONTRAST = 4.5
SKY = [(0, '#70BCE4'), (34, '#BCECF0')]
SKY_ART = [(0, '#3C94DC'), (18, '#70BCE4'), (36, '#BCECF0')]
WHITE = '#FFFFFF'

# ---- when things happen (frames): the people change only on even frames, so each pose lasts two or more
BACK, STRIKE, WAIT, ENTER, GONE, OUT, RIM, DROP, POCKET, PLACE, READY = 4, 8, 15, 19, 22, 24, 32, 35, 42, 44, 46


class Plan:
    """Where things stand."""

    def __init__(self, art):
        self.art = art
        self.horizon = 38
        if art:
            self.mill = dict(cx=35, foot=48, top=24, hub=27, r=16.6, foot_w=10.5, top_w=6.6, door=(4, 8), cap=8)
            self.way_in = [(20, 59), (34, 48)]
            self.way_out = [(40, 43), (48, 43), (54, 44.6), (57.5, 48), (57, 52), (54, 56)]
            self.golfer, self.friend = (9, 57), (58, 38)
            self.pond, self.lamp = (35, 59, 5.2, 2.8), (44, 60)
        else:
            self.mill = dict(cx=35, foot=54, top=38, hub=41, r=12.2, foot_w=8.6, top_w=5, door=(3, 6), cap=5)
            self.way_in = [(19, 60), (34, 54)]
            self.way_out = [(40, 48), (47, 48), (53, 48.4), (57, 52), (56.5, 55.5), (53, 59)]
            self.golfer, self.friend = (8, 58), (58, 46)
            self.pond, self.lamp = (36, 62, 5.2, 2.2), (45, 62)
        self.ball = self.way_in[0]
        self.cup = self.way_out[-1]
        self.in_path, self.out_path = trail(self.way_in), trail(smooth(self.way_out))


def smooth(points):
    """A curve through the points (Catmull-Rom)."""
    p = [points[0]] + points + [points[-1]]
    out = []
    for i in range(1, len(p) - 2):
        for s in range(8):
            t = s / 8
            out.append(tuple(.5 * (2 * p[i][a] + (p[i + 1][a] - p[i - 1][a]) * t
                                   + (2 * p[i - 1][a] - 5 * p[i][a] + 4 * p[i + 1][a] - p[i + 2][a]) * t * t
                                   + (3 * p[i][a] - p[i - 1][a] - 3 * p[i + 1][a] + p[i + 2][a]) * t ** 3) for a in (0, 1)))
    return out + [points[-1]]


def trail(points):
    """[(distance along, x, y)], for along()."""
    out, far = [(0, *points[0])], 0
    for a, b in zip(points, points[1:]):
        far += math.hypot(b[0] - a[0], b[1] - a[1])
        out.append((far, *b))
    return out


def along(path, u):
    """The place u (0..1) of the way along a trail."""
    far = u * path[-1][0]
    for (a, xa, ya), (b, xb, yb) in zip(path, path[1:]):
        if far <= b:
            t = (far - a) / ((b - a) or 1)
            return xa + (xb - xa) * t, ya + (yb - ya) * t
    return path[-1][1:]


def near(path, x, y, squash=1.3):
    """How far (x, y) is from a trail; the ground is seen at a slant, so a row counts for more than a column."""
    best = 99
    for (_, xa, ya), (_, xb, yb) in zip(path, path[1:]):
        dx, dy = xb - xa, (yb - ya) * squash
        px, py = x - xa, (y - ya) * squash
        t = max(0, min(1, (px * dx + py * dy) / ((dx * dx + dy * dy) or 1)))
        best = min(best, math.hypot(px - t * dx, py - t * dy))
    return best


# ---- the garden

def ball_of(cx, cy, r, tones, squash=1.0):
    """A clipped round shrub: lit from the upper left, in three tones."""
    d = {}
    for y in range(math.floor(cy - r), math.ceil(cy + r) + 1):
        for x in range(math.floor(cx - r), math.ceil(cx + r) + 1):
            if math.hypot(x - cx, (y - cy) / squash) <= r:
                s = math.hypot(x - cx + r * .45, (y - cy) / squash + r * .5)
                d[(x, y)] = tones[0 if s < r * .62 else 1 if s < r * 1.18 else 2]
    return d


SHRUB = ('#7CD85C', '#3CA84C', '#1F7A48')
FAR_TREE = ('#A4DCA8', '#84CCA0', '#6CBC9C')


def cloud(cx, foot, blobs):
    d = {}
    for dx, dy, r in blobs:
        for y in range(-r, r + 1):
            for x in range(-r - 1, r + 2):
                if math.hypot(x, y) <= r + .3 and y - dy <= 0:
                    d[(cx + dx + x, foot - dy + y)] = WHITE
    return {(x, y): '#D4EAF4' if y >= foot - 1 and (x, y - 3) in d else c for (x, y), c in d.items()}


def flower(x, y, c, eye='#FFF3B0'):
    """A small round bloom on two leaves."""
    return {(x, y): c, (x + 1, y): mix(c, WHITE, .35), (x, y + 1): mix(c, INK, .15), (x + 1, y + 1): c,
            (x, y + 2): '#1F7A48', (x + 1, y + 2): '#24884C'}


def lamp(x, foot):
    """A low garden lamp: a cream globe in a navy cap, on a short post."""
    d = outlined(sprite(['.nn.', 'yYYy', 'yYyo', '.oo.'], {'n': '#3C4C84', 'y': '#FFE890', 'Y': '#FFFBE0', 'o': '#F0B850'}), INK)
    d.update({(i, j): c for j in range(4, 8) for i, c in ((1, '#7080B8'), (2, '#3C4C84'))})
    d.update({(i, 8): '#3C4C84' for i in range(0, 4)})
    return gk.shifted(d, x - 1, foot - 8)


def lane(path, half):
    """The pixels of a lane's felt, and of the border round it."""
    felt, edge = set(), set()
    for y in range(30, N):
        for x in range(N):
            r = near(path, x, y)
            if r <= half:
                felt.add((x, y))
            elif r <= half + 1.5:
                edge.add((x, y))
    return felt, edge


def lanes(plan):
    """Both lanes of light felt, their raised borders white on top with a brick side where they face us, and the
    set of felt pixels."""
    half = 4.4 if plan.art else 4.0
    fi, ei = lane(plan.in_path, half)
    fo, eo = lane(plan.out_path, half - .7)
    d = {}
    for felt, edge in ((fo, eo), (fi, ei)):
        for x, y in edge:
            for j, c in ((1, '#D8604C'), (2, '#A43C48')):
                if j == 1 or {(x - 1, y), (x + 1, y)} & edge and (x, y + 1) not in edge and y + j < N - 1 or x < 30:
                    d[(x, y + j)] = c
        for x, y in felt:
            d[(x, y)] = '#5CE070' if (x + y * 2) // 7 % 2 else '#54D66A'
        for x, y in edge:
            d[(x, y)] = '#FFFDF4'
        for x, y in edge:                            # the border's shade on the felt under its far side
            if (x, y + 1) in felt and math.hypot(x - plan.cup[0], y - plan.cup[1]) > 5.5:
                d[(x, y + 1)] = '#34AC58'
    return d, fi | fo


def mill_size(m, y):
    """The half width of the mill's body at row y."""
    u = (y - m['top']) / (m['foot'] - m['top'])
    return m['top_w'] + (m['foot_w'] - m['top_w']) * u


def mill(plan):
    """The still parts of the mill: striped body, arched tunnel, round cap, a little window."""
    m = plan.mill
    cx, d = m['cx'], {}
    for y in range(m['top'], m['foot'] + 1):
        w = mill_size(m, y)
        for x in range(round(cx - w), round(cx + w) + 1):
            u = (x - cx) / (w + .5)                  # -1 .. 1
            stripe = math.floor((math.asin(max(-1, min(1, u))) / math.pi + .5) * 7) % 2
            c = ('#FFF6E0', '#8CE0CC')[stripe]
            if u > .42:
                c = mix(c, '#6C5C98', .16 if u < .75 else .30)
            d[(x, y)] = c
    dw, dh = m['door']
    foot = m['foot']
    hole, trim = {}, {}
    for y in range(foot - dh - 2, foot + 1):
        for x in range(cx - dw - 2, cx + dw + 3):
            # an arch: straight sides, a round head
            top = foot - dh + dw
            r = abs(x - cx) if y >= top else math.hypot(x - cx, y - top)
            if r <= dw + .3:
                deep = (foot - y) / dh
                hole[(x, y)] = '#2E8C54' if deep < .16 else '#1F5C50' if deep < .3 else '#2C2850' if r < dw - .6 else '#443C6C'
            elif r <= dw + 1.5:
                trim[(x, y)] = '#F4644C' if x <= cx else '#C83C48'
    d.update(trim)
    d = outlined(d, INK)
    d = {q: c for q, c in d.items() if q[1] <= foot or abs(q[0] - cx) > dw + 1}
    d.update(hole)
    cap, r = {}, m['cap']
    base = m['top']
    for y in range(base - r, base + 1):
        half = math.sqrt(max(0, (r + .6) ** 2 - ((base - y) * 1.02) ** 2))
        for x in range(round(cx - half), round(cx + half) + 1):
            s = math.hypot(x - cx + r * .45, y - base + r * .62)
            cap[(x, y)] = '#FF8C78' if s < r * .30 else '#F04848' if s < r * 1.02 else '#C02C44'
    cap.update({(x, base): '#A02040' for x in range(cx - r, cx + r + 1)})
    cap.update({(cx, base - r - 1): '#FFD84C', (cx + 1, base - r - 1): '#F0A830', (cx, base - r - 2): '#FFD84C', (cx + 1, base - r - 2): '#FFD84C'})
    d.update(outlined(cap, INK))
    return d, hole


SAILS = [('#C88410', '#FFD038', '#FFE88C'), ('#2440A0', '#3C78F0', '#80B0FF'), ('#A01C6C', '#F0509C', '#FF9CC8')]


def sails(plan, k):
    """Six sails turning clockwise, half a turn a loop; one hangs straight down in frame 16."""
    m = plan.mill
    cx, cy, r = m['cx'], m['hub'], m['r']
    d = {}
    turn = math.pi * (k - 16) / FRAMES
    inner = r * .2

    def tone(dx, dy):
        """The sail's colour at one point, or None in the gap between two."""
        a = math.atan2(dy, dx) - math.pi / 2 - turn            # 0: straight down; grows clockwise on the panel
        n = round(a / (math.pi / 3))
        a -= n * math.pi / 3
        far = math.hypot(dx, dy)
        out, side = far * math.cos(a), far * math.sin(a)       # along the sail, and across it (leading side +)
        wide = .07 * r + .115 * out                            # each is wider at its tip
        if not inner <= out <= r or abs(side) > wide or out > r - 1 and abs(side) > wide - .8:
            return None
        deep, mid, pale = SAILS[n % 3]
        return deep if side > wide - 1.15 or out > r - 1 else pale if r * .60 < out < r * .60 + 1.3 else mid
    for y in range(math.floor(cy - r) - 1, math.ceil(cy + r) + 2):
        for x in range(math.floor(cx - r) - 1, math.ceil(cx + r) + 2):
            seen = [tone(x - cx + i / 3, y - cy + j / 3) for i in (-1, 0, 1) for j in (-1, 0, 1)]
            inside = [c for c in seen if c]
            if len(inside) > 4:                                # most of the pixel: crisp, without loose corners
                d[(x, y)] = max(inside, key=inside.count)
    for x, y, c in ((0, 0, '#FFF6E0'), (-1, 0, '#FFF6E0'), (0, -1, '#FFF6E0'), (-1, -1, WHITE), (1, 0, '#E0B890'),
                    (0, 1, '#E0B890'), (1, -1, '#FFF6E0'), (-1, 1, '#FFF6E0'), (1, 1, '#C08C70')):
        d[(cx + x, cy + y)] = c
    for x, y in ((-2, -1), (-2, 0), (-2, 1), (2, -1), (2, 0), (2, 1), (-1, -2), (0, -2), (1, -2), (-1, 2), (0, 2), (1, 2)):
        d[(cx + x, cy + y)] = INK
    return d


def sail_shade(plan, k, body):
    """The soft shade of the sails on the mill, one pixel right and two down: steady, it moves with them."""
    s = sails(plan, k)
    return {(x + 1, y + 2) for x, y in s if (x + 1, y + 2) in body}


def flag(plan, k):
    """A plain pennant that stirs, two slow poses."""
    x, y = plan.cup
    top = y - 8
    d = {(x, j): '#34407C' for j in range(top, y + 1)}
    pal = {'r': '#FF7A2C', 'R': '#D8501C'}
    rows = ['rrr..', 'rrrrr', 'RRR..'] if k // 12 % 2 else ['rr...', 'rrrrR', 'RRRR.']
    d.update({(x - 1 - i, j + top): c for (i, j), c in sprite(rows, pal).items()})
    return {**{q: INK for q in outlined({q: c for q, c in d.items() if q[1] < top + 3}, INK) if q not in d}, **d}


# ---- the people

HEAD = ['..hhhhh...',
        '.hhhhhhh..',
        'vvvvvvvvv.',
        'VVVVVVVVVVV',
        'hfffffffF.',
        'hffeffefF.',
        'hffeffefF.',
        'hhffffffF.',
        'hhHhhhhHh.',
        '.hhhmmhh..',
        '..hhhhh...']
CHEER_HEAD = HEAD[:9] + ['.hhmmmhh..', '..hhmhh...']
GRANDPA = {'h': '#FFFDF4', 'H': '#D8D4E4', 'f': '#9A5C3C', 'F': '#7A4430', 'v': '#FF7C50', 'V': '#D84C3C', 'e': '#20142C',
           'm': '#8C3038', 'w': '#FFFFFF', 't': '#B48CF4', 'T': '#8058CC', 's': '#DCC8FF', 'p': '#F8E4B8', 'P': '#D0B088',
           'q': '#FFFDF4', 'b': '#E85840', 'B': '#A83444'}

GIRL_HEAD = ['.hh...hh.',
             'hHhhhhhHh',
             'hhhhhhhhh',
             '.hhffhhh.',
             '.hfffffh.',
             '.feffefF.',
             '.feffefF.',
             '.ffmmfFF.',
             '..ffff...']
GIRL = {'h': '#3A2030', 'H': '#F0509C', 'f': '#B87048', 'F': '#945238', 'e': '#20142C', 'm': '#B44840', 'w': '#FFFFFF',
        't': '#FFD84C', 'T': '#F0A030', 'q': '#FFFDF4', 'b': '#38B8E8'}


def thick(points, p, w=2.0):
    """A limb: every pixel within w / 2 of the line through the points."""
    out = {}
    for (xa, ya), (xb, yb) in zip(points, points[1:]):
        dx, dy = xb - xa, yb - ya
        far = dx * dx + dy * dy or 1
        for y in range(math.floor(min(ya, yb) - w), math.ceil(max(ya, yb) + w) + 1):
            for x in range(math.floor(min(xa, xb) - w), math.ceil(max(xa, xb) + w) + 1):
                u = max(0, min(1, ((x - xa) * dx + (y - ya) * dy) / far))
                if math.hypot(x - xa - u * dx, y - ya - u * dy) <= w / 2:
                    out[(x, y)] = p
    return out


# Each pose, measured from the middle of his soles: how far he bows (right, down), his two hands, the club's head
# and where its shaft is held, and whether he smiles.
POSES = {
    'address': ((1, 1), (5, -6), (4, -6), (8, 1)),
    'back':    ((1, 1), (4, -6), (3, -6), (1, 2)),
    'back2':   ((0, 1), (2, -6), (1, -6), (-5, 0)),
    'strike':  ((1, 1), (6, -6), (5, -6), (9, 1)),
    'through': ((1, 1), (8, -7), (7, -7), (12, -1)),
    'watch':   ((0, 0), (7, -8), (4, -7), (9, 2)),
    'cheer':   ((0, 0), (8, -15), (-7, -15), (-8, -27)),
    'cheer_d': ((0, 1), (8, -11), (-7, -12), (-8, -24)),
    'pocket':  ((0, 0), (4, -6), (-7, -8), (-7, 1)),
    'place':   ((3, 4), (9, -3), (-5, -6), (-7, 1)),
}


def golfer(plan, pose):
    """The grandfather in a pose: round, white-bearded, in a sun visor."""
    x, sole = plan.golfer
    g = GRANDPA
    (dx, dip), right, left, club = POSES[pose]
    fig = {}
    for side, skin, cloth in ((1, 'F', 'P'), (-1, 'f', 'p')):      # legs
        fx = side * 3
        fig.update({(fx + i, j): g['f' if skin == 'f' else 'F'] for i in (-1, 0) for j in range(-4, -2)})
        fig.update({(fx + i, -2): g['q'] for i in (-1, 0)})
        fig.update({(fx + i, j): g['b' if j else 'B'] for i in range(-1, 2) for j in (-1, 0)})
        for j in range(-7 + min(dip, 3), -3):
            for i in range(-2, 2):
                fig[(fx + i + (dx // 2 if j < -5 else 0), j)] = g[cloth]
    hip = -7 + dip
    for j in range(8):                               # the shirt, round at the belly
        half = (3, 4, 4, 5, 5, 5, 5, 4)[j]
        mid = round(dx * (7 - j) / 7)
        for i in range(-half, half + 1):
            fig[(mid + i, hip - 7 + j)] = g['T' if i >= half - 1 or j == 7 else 's' if i == -half + 1 and j in (2, 3) else 't']
    sy = hip - 6

    def arm(hand, side, skin):
        ax = dx + side * 4
        mid = ((ax + hand[0]) / 2 + side * 1.2, (sy + hand[1]) / 2 + (.8 if hand[1] > sy else -.2))
        a = thick([(ax, sy), mid, hand], g[skin], 2.2)
        a.update(thick([(ax, sy), ((ax + mid[0]) / 2, (sy + mid[1]) / 2)], g['t' if side < 0 else 'T'], 3))
        return a
    stick = {}
    if club:
        hold = left if pose in ('cheer', 'cheer_d', 'pocket', 'place') else right
        stick = thick([hold, club], '#F4F6FF', 1.2)
        end = -1 if club[1] < -18 else 0
        head = {(club[0] + i, club[1] + j): '#FFB43C' if j == 0 else '#E07C28' for i in (-1, 0, 1) for j in (0 + end, 1 + end)}
        stick.update(head)
    far, close = arm(right, 1, 'F'), arm(left, -1, 'f')
    fig.update(far)
    head = CHEER_HEAD if pose.startswith('cheer') else HEAD
    body = dict(fig)
    body.update({(i + dx - 4, j + hip - 17): c for (i, j), c in sprite(head, g).items()})
    body.update({q: c for q, c in outlined(far, g['T']).items() if q in far or fig.get(q) == g['t']} if pose != 'cheer' else far)
    body.update({q: c for q, c in outlined(close, g['T']).items() if q in close or fig.get(q) in (g['t'], g['T'])})
    body = {(round(i), round(j)): c for (i, j), c in body.items()}
    out = outlined(body, INK)
    club_px = {q: c for q, c in outlined({q: c for q, c in stick.items() if q[1] >= club[1] - 1 and abs(q[0] - club[0]) < 2}, INK).items()
               if q not in stick} if club else {}
    out.update(club_px)
    out.update({q: c for q, c in stick.items()})
    out.update({q: c for q, c in (close if hold == left else far).items() if math.hypot(q[0] - hold[0], q[1] - hold[1]) < 1.8})
    return {(i + x, j + sole): c for (i, j), c in out.items()}


def friend(plan, pose, lift=0):
    """His granddaughter: two puffs of hair, a coral frock. She watches with her hands held, then claps."""
    x, sole = plan.friend
    g = GIRL
    fig = {}
    for fx in (-2, 1):
        fig.update({(fx, j): g['f'] for j in (-3, -2, -1)})
        fig.update({(fx + i, 0): g['b'] for i in (0, 1)})
        fig.update({(fx + 1, j): g['F'] for j in (-3, -2, -1)})
    for j in range(5):
        half = (2, 2, 3, 3, 4)[j]
        for i in range(-half, half + 1):
            fig[(i, j - 8)] = g['T' if i >= half - 1 else 't']
    head = [r for r in GIRL_HEAD]
    if pose != 'watch':
        head[7] = '.ffwwfFF.'
    fig.update({(i - 4, j - 17): c for (i, j), c in sprite(head, g).items()})
    hands = {'watch': ((-3, -4), (3, -4)), 'open': ((-5, -9), (5, -9)), 'clap': ((-1, -7), (1, -7))}[pose]
    for side, h in zip((-1, 1), hands):
        a = thick([(side * 3, -7), (side * (3.6 if pose == 'clap' else 3.2), -6 if pose != 'open' else -7.5), h], g['f' if side < 0 else 'F'], 1.5)
        fig.update(a)
    fig = {(round(i) + x, round(j) + sole - lift): c for (i, j), c in fig.items()}
    return outlined(fig, INK)


def at_frame(timeline, k):
    """The last entry of [(frame, value)] that has begun."""
    return [v for f, v in timeline if f <= k][-1]


GOLFER = [(0, 'address'), (BACK, 'back'), (BACK + 2, 'back2'), (STRIKE, 'strike'), (STRIKE + 2, 'through'), (WAIT + 1, 'watch'),
          (DROP + 1, 'cheer_d'), (DROP + 3, 'cheer'), (POCKET, 'pocket'), (PLACE, 'place'), (READY, 'address')]
FRIEND = [(0, ('watch', 0)), (DROP + 1, ('open', 1)), (DROP + 3, ('clap', 0)), (DROP + 5, ('open', 1)), (DROP + 7, ('clap', 0)),
          (DROP + 9, ('open', 0)), (READY, ('watch', 0))]


# ---- the ball

BALL = {(0, 0): WHITE, (1, 0): WHITE, (2, 0): '#F4F4FF', (0, 1): WHITE, (1, 1): WHITE, (2, 1): '#E4E4F4',
        (0, 2): '#F4F4FF', (1, 2): '#E4E4F4', (2, 2): '#C4C8E0'}
ROLL = [.07, .21, .35, .48, .60, .71, .78]             # how far up the lane it is, frame by frame from the stroke
ROUND = [.16, .30, .43, .55, .66, .76, .85, .92]     # and round the bend


def ball_at(plan, k):
    """(x, y, how deep in the tunnel 0..1) of the ball's middle in frame k, or None while it is out of sight."""
    if k < STRIKE or k >= PLACE:
        return (*plan.ball, 0)
    if k < WAIT:
        return (*along(plan.in_path, ROLL[k - STRIKE]), 0)
    if k < ENTER:
        return (*along(plan.in_path, .80), 0)
    if k < GONE:
        i = k - ENTER
        x, y = along(plan.in_path, (.90, 1, 1)[i])
        return x, y - (0, 1, 3)[i], (0, .35, .7)[i]
    if k < OUT:
        return None
    if k < RIM:
        return (*along(plan.out_path, ROUND[k - OUT]), 0)
    cx, cy = plan.cup
    if k < DROP:                                     # it leans one way, then the other
        dx, dy = ((3, -2), (1, -3), (-2, -2))[k - RIM]
        return cx + dx, cy + dy, 0
    if k == DROP:
        return cx, cy, -1
    return None


def compose(plan, k):
    d = {}
    for y in range(N):
        for x in range(N):
            d[(x, y)] = stops_colour(SKY_ART if plan.art else SKY, y)

    def lay(px):
        d.update({p: c for p, c in px.items() if p in d})

    def dim(px, by, tone='#164C50'):
        for p in px:
            if p in d:
                d[p] = mix(d[p], tone, by)
    h = plan.horizon + (0 if plan.art else 4)
    if plan.art:
        lay(cloud(9, 20, [(-5, 1, 2), (-1, 3, 3), (4, 1, 2)]))
        lay(cloud(57, 17, [(-4, 1, 2), (1, 2, 3), (6, 1, 2)]))
    else:
        lay({q: c for q, c in cloud(3, 25, [(-3, 1, 2), (1, 2, 2), (4, 0, 1)]).items() if not near_calm(*q)})
    for i, (cx, r) in enumerate([(1, 6), (10, 5), (19, 7), (29, 5), (46, 6), (56, 7), (64, 5)]):   # trees far off
        lay(ball_of(cx, h - 1, r, FAR_TREE, .95))
    for y in range(h, N):
        for x in range(N):
            d[(x, y)] = ('#38A854', '#30A050')[(x - (y - h)) // 8 % 2]
    for x in range(N):                               # a clipped hedge along the back
        bump = round(1.2 * abs(math.sin(x * .42)))
        for y in range(h - 2 - bump, h + 3):
            d[(x, y)] = '#64C458' if y <= h - 1 - bump else '#2C8C4C' if y < h + 2 else '#1F7048'
    x, y = plan.friend
    lay_friend = friend(plan, *at_frame(FRIEND, k))
    dim({(x + i, y + j) for i in range(-4, 6) for j in (0, 1)}, .35)
    lay(lay_friend)
    x, y = plan.golfer
    dim({(x + i, y + j) for i in range(-5, 8) for j in (0, 1) if abs(i - 1) < 6 or j == 0}, .35)
    felt_px, felt = lanes(plan)
    lay(felt_px)
    cx, cy = plan.cup                                # the cup
    cup = {(cx + i, cy + j): '#163848' for i in range(-2, 3) for j in (-1, 0, 1) if not (abs(i) == 2 and j)}
    for i, j in ((-3, 0), (3, 0), (-2, 1), (2, 1), (-1, 2), (0, 2), (1, 2)):
        d[(cx + i, cy + j)] = '#C8F8B8'
    lay(cup)
    b = ball_at(plan, k)
    if b:
        bx, by, depth = round(b[0]) - 1, round(b[1]) - 1, b[2]
        ball = {(bx + i, by + j): c for (i, j), c in BALL.items()}
        if depth < 0:                                # half in the cup
            ball = {q: c for q, c in ball.items() if q[1] < cy}
        elif not depth and k not in range(RIM, DROP):
            dim({(bx + i, by + j) for i, j in ((1, 3), (2, 3), (3, 3), (3, 2), (3, 1))}, .42, '#0C4448')
    behind = b and k in range(OUT, RIM)
    if behind:
        lay(ball)
    still, hole = mill(plan)
    m = plan.mill
    dim({(x, m['foot'] + j) for j in (1, 2) for x in range(round(m['cx'] - m['foot_w']), round(m['cx'] + m['foot_w'] + 4))
         if (x, m['foot'] + j) not in felt}, .35)
    lay(still)
    front = {q: c for q, c in felt_px.items() if near(plan.in_path, *q) < 7 and q[1] > m['foot']}
    lay(front)
    if b and not behind:
        if depth > 0:
            ball = {q: mix(c, '#2C2850', depth) for q, c in ball.items() if q in hole or q[1] > m['foot']}
        lay(ball)
    body = {q for q in still if q not in hole}
    dim(sail_shade(plan, k, body), .18, '#5C5490')
    lay(sails(plan, k))
    # the pond, in the crook of the lane
    px, py, rx, ry = plan.pond
    for y in range(N):
        for x in range(N):
            r = math.hypot((x - px) / rx, (y - py) / ry)
            if r <= 1:
                shine = (x + 2 * y + (k // 12 % 2)) % 9 < 3 and y in (round(py) - 1, round(py) + 2)
                d[(x, y)] = '#A8ECFF' if shine else '#2C9CE4' if r < .72 else '#58BCF0'
            elif r <= 1.32:
                d[(x, y)] = '#F4E4C0' if y < py else '#C8AC90'
    lay(lamp(*plan.lamp))
    for s in SHRUBS[plan.art]:
        lay(outlined(ball_of(*s, SHRUB), '#14503C'))
    for x, y, c in FLOWERS[plan.art]:
        lay(flower(x, y, c))
    lay(flag(plan, k))
    if b and (depth < 0 or k in range(RIM, DROP)):   # on the rim the ball is in front of the flag's pole
        lay(ball)
    lay(golfer(plan, at_frame(GOLFER, k)))
    if b and (k >= PLACE or k <= STRIKE):
        lay(ball)
    if plan.art:
        for s, x, c in (('HOLE 7', 2, WHITE), ('PAR 2', 44, '#FFE25C')):
            lay(outlined(text(s, x, 2, c), '#1C3C80', True))
    return d


SHRUBS = {True: [(2, 63, 4.4), (24, 46, 3.2), (63, 62, 2.6)], False: [(0, 63, 4), (23, 50, 2.6)]}
FLOWERS = {True: [(7, 60, '#FF6C9C'), (11, 61, '#FFE25C'), (27, 61, '#FF6C9C')],
           False: [(6, 61, '#FF6C9C'), (10, 61, '#FFE25C'), (27, 61, '#FF6C9C')]}


# ---- comfort

def luma(c):
    r, g, b = rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


def calm(frames, step=10):
    """Where a pixel would turn lighter, darker and lighter again (or the other way) in three frames running, by
    `step` luma or more each time, one of them takes the colour it has a frame before or after, or a
    neighbour's: the choice that looks most like the pixels round it (from Tower Defense)."""
    n, held = len(frames), 0

    def alike(k, p, c):
        here = rgb(c)
        near_ = [frames[k].get((p[0] + i, p[1] + j)) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]
        return sum(sum(abs(a - b) for a, b in zip(here, rgb(q))) < 70 for q in near_ if q)

    def bad(seq):
        lum = [luma(c) for c in seq]
        turn = [lum[(k + 1) % n] - lum[k] for k in range(n)]
        return [k for k in range(n) if min(abs(turn[(k + i) % n]) for i in range(3)) >= step
                and turn[k] * turn[(k + 1) % n] < 0 and turn[(k + 1) % n] * turn[(k + 2) % n] < 0]
    for p in frames[0]:
        for _ in range(12):
            seq = [f[p] for f in frames]
            now = bad(seq)
            if not now:
                break
            k = now[0]
            best = None
            for to in range(4):
                a = (k + to) % n
                beside = [frames[a].get((p[0] + i, p[1] + j)) for i, j in ((-1, 0), (1, 0), (0, -1), (0, 1))]
                for c in [seq[(a - 1) % n], seq[(a + 1) % n]] + [q for q in beside if q]:
                    trial = seq[:a] + [c] + seq[a + 1:]
                    score = (-len(bad(trial)), alike(a, p, c) - alike(a, p, seq[a]))
                    if c != seq[a] and (best is None or score > best[0]):
                        best = (score, a, c)
            frames[best[1]][p] = best[2]
            held += 1
    return held


def all_frames():
    """Both versions' frames, {art: frames}, fitted to one set of colours, then calmed."""
    out = {art: [compose(Plan(art), k) for k in range(FRAMES)] for art in (False, True)}
    gk.fit_palette(out[False] + out[True], 236, keep=KEEP)
    for art in out:
        print('art' if art else 'face', 'pixels held back:', calm(out[art]))
    return out


def paint(v):
    """Print the frames: what never changes goes into the backdrop, the rest into one layer."""
    frames = FITTED[v.art]
    moving = [dict() for _ in frames]
    for p in frames[0]:
        cs = [f[p] for f in frames]
        v.back.put(*p, C(cs[0]))
        if len(set(cs)) > 1:
            assert v.art or not near_calm(*p), f'{p} changes beside the clock'
            assert v.art or not (10 <= p[0] <= 54 and p[1] < 28), f'{p} changes above row 28'
            for k, c in enumerate(cs):
                moving[k][p] = c
    v.anim('golf', moving, role='light', lit=False)


# ---- sheets to look at

KEYS = (2, BACK + 3, STRIKE + 3, WAIT + 2, ENTER + 1, OUT + 4, RIM + 1, DROP + 4)


def sheets():
    """The key moments at 8x, every frame at 3x, and the panel at 1x and 2x, as the previews show them."""
    folder = os.path.join(DESIGNS, SLUG)
    shown = {}
    for name, path in (('face', 'preview.gif'), ('art', 'art/preview.gif')):
        with Image.open(os.path.join(folder, path)) as gif:
            shown[name] = [f.convert('RGB').resize((N, N), Image.NEAREST) for f in ImageSequence.Iterator(gif)]
        for out, ims, cols, scale in ((f'zoom-moments-{name}.png', [shown[name][k] for k in KEYS], 4, 8),
                                      (f'frames-{name}.png', shown[name], 8, 3)):
            side = N * scale + 4
            page = Image.new('RGB', (cols * side - 4, math.ceil(len(ims) / cols) * side - 4), (24, 24, 24))
            for i, im in enumerate(ims):
                page.paste(im.resize((N * scale, N * scale), Image.NEAREST), (i % cols * side, i // cols * side))
            page.save(os.path.join(folder, out))
    page = Image.new('RGB', (4 * (2 * N + 12) + 12, 3 * N + 36), (12, 12, 12))
    for i, (name, k) in enumerate((v, k) for v in shown for k in (2, STRIKE + 4)):
        page.paste(shown[name][k], (12 + i * (2 * N + 12), 12))
        page.paste(shown[name][k].resize((2 * N, 2 * N), Image.NEAREST), (12 + i * (2 * N + 12), N + 24))
    page.save(os.path.join(folder, 'panel.png'))


KEEP = {INK, WHITE, *BALL.values(), *(c for g in (GRANDPA, GIRL) for c in g.values()), *(c for s in SAILS for c in s)}

if __name__ == '__main__':
    FITTED = all_frames()
    _, problems, code = gk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=KEEP, text=TEXT,
                                 background={"gradient": [SKY[0][1], SKY[-1][1]]})
    sheets()
    low = min(contrast(rgb(t), rgb(stops_colour(SKY, y))) for t in TEXT for y in range(4, 26))
    print(f'text on the sky: {low:.2f}:1 at least')
    if low < MIN_TEXT_CONTRAST:
        problems = list(problems) + [f'text contrast {low:.2f}:1']
    gk.finish(problems, code)
