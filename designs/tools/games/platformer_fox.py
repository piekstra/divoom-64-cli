"""platformer-fox: Fox Run, a side-scrolling platform game of our own. Dusk in an autumn
forest: an indigo sky, the last of the sunset behind violet hills, a harvest moon low
over them, and pines and rust-coloured trees going by in front. A fox runs along floating
stone platforms, mossy on top with roots hanging from them: it leaps the gap, catches a
spinning gem at the top of the leap, comes down on the next platform in a puff of dust,
and leaps again, over a snail asleep on the edge where it lands. The fox stays in the
middle and the world goes by (4 px a frame, 80 px round; the trees 2, the hills 1), so
the loop has no join. The fox is the one on the arcade's middle screen, grown up. In the
art version the sunset fills the sky with clouds round a great moon the fox leaps across,
the second platform is higher, and the game's score line is along the top."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import games_kit as gk  # noqa: E402
from games_kit import C, N, mix, sprite, at, clip, merged, outlined, noise  # noqa: E402

SLUG = 'platformer-fox'
FRAMES = 20
SPEED = 120
META = {"title": "Fox Run", "category": "creative",
        "description": "A little fox runs and leaps across mossy floating platforms in an autumn forest at dusk, "
                       "catching gems under a harvest moon. #platformer #retro #pixelart"}

OUTLINE = '#150C26'                  # the dark edge that lifts the fox, the gems and the snail off the trees

# How fast each layer goes by, px a frame. What a layer travels in a loop is what it repeats in.
NEAR, MID, FAR = 4, 2, 1
WORLD = NEAR * FRAMES                 # 80 px round


class Layout:
    """Where things are in one version. Rows: the moss of the low platform and the high one, the
    top of each leap (the row of the fox's feet), and where the gems hang."""

    def __init__(self, art):
        self.art = art
        self.low, self.high = (55, 41) if art else (54, 49)
        self.apex = 29 if art else 40
        self.gem_y = 23 if art else 34             # the row of the gem's middle
        self.moon = (39, 26, 13) if art else (42, 40, 9)
        self.top = 0 if art else 28                # nothing moves above this row
        self.horizon = 47


# ---- the sky

SKY_FACE = [(0, '#0A0820'), (14, '#110C30'), (24, '#1C1244'), (28, '#2A1856'), (33, '#4C226E'), (38, '#80307E'),
            (43, '#BC487C'), (48, '#EC7874'), (53, '#FFAE7C')]
SKY_ART = [(0, '#0E0A2A'), (8, '#1A1244'), (18, '#371E64'), (28, '#67297A'), (37, '#A63E7E'), (44, '#DC6876'),
           (50, '#FFA87C')]


def sky(v, lay):
    gk.backdrop(v, SKY_ART if v.art else SKY_FACE)
    cx, cy, r = lay.moon
    reach = 12 if v.art else 9
    for y in range(N):
        for x in range(N):
            d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            if d <= r:
                # full, a little shadow at its lower left, three soft seas
                s = (x - cx) * 0.5 - (y - cy) * 0.6
                c = '#FFF3C8' if s > -r * 0.35 else '#FFE3A4' if s > -r * 0.62 else '#FBCB8C'
                for mx, my, mr in ((-0.28, -0.3, 0.24), (0.3, 0.12, 0.2), (0.02, -0.62, 0.12), (-0.5, 0.2, 0.13)):
                    if math.hypot(x + 0.5 - cx - mx * r, (y + 0.5 - cy - my * r) * 1.15) <= mr * r:
                        c = mix(c, '#F0B878', 0.55)
                v.back.put(x, y, C(c))
            elif d < r + reach and (v.art or y > 24):
                g = 0.5 * (1 - (d - r) / reach) ** 1.7
                if not v.art:
                    g *= min(1.0, (y - 24) / 8)          # gone before it reaches the date
                v.back.put(x, y, C(mix(v.back.get(x, y)[1], '#FF9C94', g)))


# ---- scrolling layers: each a strip of pixels that repeats

HILL, HILL_TOP = '#57307C', '#7C4490'
RIDGE, RIDGE_TOP = '#3C2468', '#4E2E78'


def far_strip(lay):
    """The far hills, violet, with a row of tiny pines along the nearer ridge: 20 px round."""
    w = FAR * FRAMES
    d = {}
    for x in range(w):
        a = 2 * math.pi * x / w
        top = int(round(lay.horizon - 2 - 1.8 * math.sin(a) - 0.9 * math.sin(2 * a + 1.2)))
        for y in range(top, N):
            d[(x, y)] = HILL_TOP if y == top else HILL
    base = lay.horizon + 5
    for x in range(w):
        for y in range(base, N):
            d[(x, y)] = RIDGE
    for px, h in ((2, 8), (6, 5), (10, 9), (14, 6), (18, 5)):
        for i in range(h):
            half = (i + 1) // 3
            for dx in range(-half, half + 1):
                d[((px + dx) % w, base - h + i)] = RIDGE_TOP if dx > 0 and dx == half else RIDGE
    return d


PINE = ('#1D1846', '#2A2460', '#473A7C')             # shade, body, its moonlit side
RUST = ('#401A3E', '#692642', '#963A44', '#B85244')  # shade, body, lit, edge


def pine(d, cx, foot, h, w):
    """A tall pine: skirts of branches four rows deep, each wider than the one above it, lit
    down its right side."""
    skirts = max(1, (h - 2) // 4)
    for i in range(h):
        y = foot - h + i
        t, r = divmod(max(0, i - 1), 4)
        hem = 1.6 + (w / 2 - 1.6) * min(1.0, t / max(1, skirts - 1))      # half its width at this skirt's hem
        half = 0 if i < 1 else int(round(max(0.0 if t == 0 and r < 1 else 1.0, hem - 0.55 * (3 - r))))
        for x in range(cx - half, cx + half + 1):
            c = PINE[1] if x >= cx else PINE[0]
            if x == cx + half and half and r >= 1:
                c = PINE[2]
            if t and r == 0:
                c = PINE[0]                                   # the shadow under the skirt above
            d[(x, y)] = c
    for y in range(foot, N):
        d[(cx, y)] = PINE[0]


def maple(d, cx, cy, r, foot):
    """A round rust-coloured tree: clumps of leaves lit from the upper right, on a dark trunk."""
    for y in range(cy + r - 1, foot):
        for x in (cx, cx + 1):
            d[(x, y)] = PINE[0]
    clumps = [(0, 0, r), (-r * 0.75, r * 0.45, r * 0.66), (r * 0.75, r * 0.4, r * 0.7)]
    for ox, oy, rr in clumps:
        for y in range(int(cy + oy - rr) - 1, int(cy + oy + rr) + 2):
            for x in range(int(cx + ox - rr) - 1, int(cx + ox + rr) + 2):
                ux, uy = (x - cx - ox) / rr, (y - cy - oy) / rr
                if math.hypot(ux, uy) > 1:
                    continue
                s = ux * 0.6 - uy * 0.8 + 0.3 * (noise(x, y, 3) - 0.5)
                d[(x, y)] = RUST[3] if s > 0.72 else RUST[2] if s > 0.28 else RUST[1] if s > -0.35 else RUST[0]


def mid_strip(lay):
    """The middle trees, 40 px round: pines and two rust-coloured maples, their feet in the dark."""
    w = MID * FRAMES
    up = 5 if lay.art else 0
    trees = {}
    pine(trees, 4, 62, 19 + up, 10)
    pine(trees, 34, 62, 15 + up, 9)
    maple(trees, 17, 51 - up // 2, 5, 63)
    pine(trees, 25, 63, 23 + up, 11)
    maple(trees, 11, 55 - up // 2, 4, 63)
    d = {}
    for (x, y), c in sorted(trees.items()):
        d[(x % w, y)] = c
    for x in range(w):                               # bushes along the foot of the panel
        top = 59 + int(round(1.2 * math.sin(2 * math.pi * x / 8) + 0.8 * math.sin(2 * math.pi * x / 20)))
        for y in range(top, N):
            d[(x, y)] = '#1A1440' if y == top else '#130F32'
    # the trees fade into the dark toward their feet
    for (x, y), c in d.items():
        if y > 52:
            d[(x, y)] = mix(c, '#130F32', min(0.75, (y - 52) * 0.09))
    return {(x, y): c for (x, y), c in d.items() if y < N}


# ---- the platforms

MOSS = ('#D8F468', '#9CDC4C', '#55B04A', '#2C7A4A')
STONE = ('#B4C0DC', '#8490B4', '#5E6A92', '#434C74', '#262A4E')   # lit .. mortar
ROOT = ('#A0704A', '#70482E')


def platform(x0, x1, y):
    """A floating platform, moss along row y from x0 to x1: courses of cut stone narrowing
    downward, and roots hanging from them."""
    d = {}
    w = x1 - x0 + 1
    foot = {}
    for x in range(x0, x1 + 1):
        e = min(x - x0, x1 - x)                      # how far in from an end
        depth = 4 if e < 2 else 6 if e < 5 else 9 if e < w // 2 - 1 or w < 20 else 10
        if e == 0:
            depth = 3
        foot[x] = y + depth
        for yy in range(y + 1, y + depth + 1):
            r = yy - y - 2
            course = r // 4
            joint = (x - x0 + (3 if course % 2 else 0)) % 7 == 0
            if r % 4 == 3 or (joint and r >= 0):
                c = STONE[4]
            else:
                shade = (1 if r % 4 == 0 else 2) + min(1, course)
                c = STONE[min(3, shade)]
                if r % 4 == 0 and (x - x0 + (3 if course % 2 else 0)) % 7 in (1, 2) and course == 0:
                    c = STONE[0]
            if yy == y + depth or x == x0:
                c = mix(c, STONE[4], 0.45)
            d[(x, yy)] = c
    # moss over the top, dripping down the front
    for x in range(x0 - 1, x1 + 2):
        n = noise(x, 3, 11)
        end = x in (x0 - 1, x1 + 1)
        if not end:
            d[(x, y)] = MOSS[0] if n > 0.35 else MOSS[1]
        d[(x, y + 1)] = MOSS[2] if end or n < 0.5 else MOSS[1]
        drip = 2 + (n > 0.3) + (n > 0.75)
        if not end:
            for yy in range(y + 2, y + 1 + drip):
                d[(x, yy)] = MOSS[2] if yy == y + 2 and n > 0.5 else MOSS[3]
        if 0.55 < noise(x, 8, 2) and not end:
            d[(x, y - 1)] = MOSS[1]
    # roots
    for i, x in enumerate(range(x0 + 4, x1 - 2, 5)):
        ln = 2 + int(3.9 * noise(x, 1, 5))
        xx = x
        for j in range(ln):
            if j == 2:
                xx += 1 if i % 2 else -1
            d[(xx, foot[x] + 1 + j)] = ROOT[0] if j == 0 else ROOT[1]
    return d


SHROOM = ['.cc.', 'cCcc', '.ww.', '.w..']
SHROOM_SMALL = ['cC', 'w.']
SHROOM_PAL = {'c': '#E89A48', 'C': '#FFDC94', 'w': '#E8DCE8'}

# The snail, asleep: its shell m, the whorl p, a glint l; its body b, an eye shut k.
SNAIL = ['.b.b..llmm.',
         '.bbb.lmppmm',
         'bbbb.mpmmpm',
         'bkkb.mpmpmm',
         'bbbbbmmpmmp',
         '.bbbbbpppp.',
         '..bbbbbbbbb']
SNAIL_PAL = {'m': '#F4569C', 'p': '#A81C68', 'l': '#FFC4E0', 'b': '#FFE69C', 'k': '#6A3A18'}
SNAIL_X = 5

# Where the platforms are round the world, as x (first, last) of the stone: the low one, the high one.
LOW, HIGH = (6, 43), (57, 76)


def near_strip(lay):
    """The world the fox runs through, 80 px round: the two platforms and what stands on them."""
    def on(rows, pal, x, top):
        return at(sprite(rows, pal), x, top - len(rows))
    d = merged(outlined(on(SNAIL, SNAIL_PAL, SNAIL_X, lay.low), OUTLINE),      # the moss in front of it
               platform(*LOW, lay.low), platform(*HIGH, lay.high),
               on(SHROOM, SHROOM_PAL, 39, lay.low), on(SHROOM_SMALL, SHROOM_PAL, 37, lay.low))
    return {(x % WORLD, y): c for (x, y), c in d.items() if y < N}


# ---- the fox: the arcade's, grown up: the same colours

FOXPAL = {'o': '#FF8A1E', 'a': '#FFB24C', 'e': '#D2560E', 'w': '#FFF4DE', 'd': '#5C2410', 'k': '#2A0E0A'}
HEAD = ['..d..d...',
        '..oo.oo..',
        '.aaaaaoo.',
        'aaooooko.',
        'aoooookoo',
        'oowwwwwwk',
        '.ewwwww..']
BODY = ['.ooooo..',
        'oooooooo',
        'eoooooww',
        '.eoooww.']
LOW_BODY = ['.oooooo..',
            'ooooooowo',
            'eooooowww']
TAIL = {'up':   ['.www..', 'wwwww.', 'wwwoo.', '.wooo.', '..eoo.', '...eoo'],
        'back': ['..ww.....', 'wwwwoo...', 'wwwwoooo.', '.wweooooo', '...eeoo..'],
        'down': ['......oo', '....oooo', '..wooooe', 'wwwwooe.', 'wwwwe...', '.ww.....'],
        'high': ['..ww..', '.wwww.', 'wwwwo.', 'wwooo.', '.oooo.', '.eooo.', '..eooo']}


def pose(*parts):
    """A fox from its parts, each (rows, x, y) on a 17 x 13 grid whose last row is its feet."""
    return merged(*(at(sprite(rows, FOXPAL), x, y - 12) for rows, x, y in parts))


POSES = {
    'reach':  pose((TAIL['back'], 0, 5), (BODY, 4, 7), (HEAD, 8, 2), (['.eo', 'dd.'], 2, 11), (['.eo', 'dd.'], 4, 11),
                   (['o..', '.dd'], 12, 11)),
    'plant':  pose((TAIL['up'], 1, 3), (BODY, 5, 7), (HEAD, 8, 2), (['eo', 'dd'], 6, 11), (['oo', 'dd'], 10, 11)),
    'gather': pose((TAIL['up'], 1, 2), (BODY, 5, 6), (HEAD, 8, 1), (['oo', '.d', 'dd'], 6, 10), (['oo', 'dd'], 9, 10)),
    'push':   pose((TAIL['back'], 0, 4), (BODY, 4, 6), (HEAD, 8, 1), (['oo.', 'eo.', 'dd.'], 4, 10),
                   (['oo.', '.od', '..d'], 10, 10)),
    'up':     pose((TAIL['down'], 0, 7), (BODY, 4, 6), (HEAD, 8, 0), (['oo', 'eo', 'dd'], 4, 10),
                   (['ooo', '..d'], 10, 9)),
    'over':   pose((TAIL['back'], 0, 4), (BODY, 4, 6), (HEAD, 8, 1), (['.eo', 'dd.'], 3, 10),
                   (['ooo.', '..dd'], 9, 10)),
    'down':   pose((TAIL['high'], 1, 1), (BODY, 5, 6), (HEAD, 8, 2), (['eo', 'd.'], 5, 10),
                   (['oo.', '.od', '..d'], 10, 10)),
    'squash': pose((TAIL['back'], 0, 6), (LOW_BODY, 4, 9), (HEAD, 8, 4), (['ddd'], 4, 12), (['ddd'], 10, 12)),
}
RUN = {'high': ['push', 'reach', 'plant'], 'low': ['gather', 'push', 'reach']}
FOX_X = 22                                           # the column the fox's tail starts at

# Where the fox is in the loop: frames on the ground, and the leap between (first, last frame in the air).
LEAPS = ((3, 7, 'low', 'high'), (12, 18, 'high', 'low'))


def feet(lay):
    """The row of the fox's feet each frame, and its pose."""
    rows, poses = [None] * FRAMES, [None] * FRAMES
    ground = {'low': lay.low - 1, 'high': lay.high - 1}
    for first, last, a, b in LEAPS:
        y0, y1, t_end = ground[a], ground[b], last - first + 2
        # a parabola from the last frame on the ground to the landing, its top at lay.apex
        up, down = y0 - lay.apex, y1 - lay.apex
        t_top = t_end * math.sqrt(up) / (math.sqrt(up) + math.sqrt(down))
        for i, k in enumerate(range(first, last + 1), 1):
            u = (i - t_top) / (t_top if i < t_top else t_end - t_top)
            rows[k] = int(round(lay.apex + (up if i < t_top else down) * u * u))
            poses[k] = 'up' if u < -0.45 else 'down' if u > 0.4 else 'over'
        k = last + 1
        rows[k % FRAMES], poses[k % FRAMES] = y1, 'squash'
        i = 0
        k += 1
        while rows[k % FRAMES] is None and not any(f <= k % FRAMES <= z for f, z, _, _ in LEAPS):
            rows[k % FRAMES], poses[k % FRAMES] = y1, RUN[b][i]
            i += 1
            k += 1
    return rows, poses


# ---- the gems

GEM_PAL = {'w': '#FFFFFF', 'C': '#A4F6FF', 'c': '#20D4FA', 't': '#0C8CC8', 'T': '#0A4C94'}
GEMS = [['...C...', '..CCc..', '.CwCcc.', 'CCCCccc', '.tttTT.', '..ttT..', '...T...'],
        ['..C..', '.CCc.', 'CwCcc', 'CCCcc', 'ttTTT', '.tTT.', '..T..'],
        ['.C.', 'CCc', 'CCc', 'CCc', 'tTT', 'tTT', '.T.'],
        ['..C..', '.cCC.', 'ccCCC', 'ccCwC', 'TTttt', '.Ttt.', '..t..']]
GEM_ICON = ['..C..', '.CCc.', 'CwCcc', '.ttT.', '..T..']
CAUGHT = (6, 16)                                     # the frames the gems are caught on


def gem(k, x, y, spin):
    """A gem, its middle at (x, y), in one of its four turns."""
    rows = GEMS[spin % 4]
    d = outlined(at(sprite(rows, GEM_PAL), x - len(rows[0]) // 2, y - 3), OUTLINE)
    if spin % 4 == 0:                                # the glint as it turns its face to us
        d.update({(x + 2 + dx, y - 3 + dy): '#FFFFFF' for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))})
    return d


def spark(i, x, y):
    """The burst when a gem is caught, its frame i of 3."""
    d = {}
    if i == 0:
        for r in range(1, 5):
            for dx, dy in ((r, 0), (-r, 0), (0, r), (0, -r)):
                d[(x + dx, y + dy)] = '#FFFFFF' if r < 3 else '#A4F6FF'
        for dx, dy in ((0, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            d[(x + dx, y + dy)] = '#FFFFFF'
        return outlined(d, '#0C8CC8')
    for j in range(8):
        a = math.pi * j / 4
        for r, c in (((3.2, '#FFFFFF'), (4.4, '#FF9024' if j % 2 else '#0C8CC8')) if i == 1 else
                     ((6.2, '#FFC84A' if j % 2 else '#20D4FA'),)):
            d[(int(round(x + r * math.cos(a))), int(round(y + r * math.sin(a))))] = c
    return d


def actors(lay):
    """The fox, the gems it catches and the dust where it lands: one layer, each frame."""
    rows, poses = feet(lay)
    out = []
    for k in range(FRAMES):
        d = {}
        for c in CAUGHT:
            y = lay.gem_y
            before = (c - k) % FRAMES                # frames until it is caught
            x = FOX_X + 16 + NEAR * before
            if before and x <= N:
                d.update(gem(k, x, y + (1 if (k // 2) % 2 else 0), k))
        # dust where the fox came down, left behind as the world goes by
        for _, last, _, b in LEAPS:
            i = (k - last - 1) % FRAMES
            if i < 3:
                y = (lay.low if b == 'low' else lay.high) - 1
                puff = {0: [(23, 0), (24, 0), (23, -1), (37, 0), (38, 0), (38, -1)],
                        1: [(18, 0), (19, 0), (18, -1), (20, -1), (38, -1), (39, -2)],
                        2: [(13, -1), (14, -2), (16, -1)]}[i]
                for x, dy in puff:
                    d[(x, y + dy)] = ('#EEE2FA', '#C4B0E0', '#8E78B8')[i]
        bursts = {(k - c) % FRAMES for c in CAUGHT}
        for i in (1, 2):                             # it flies apart behind the fox
            if i in bursts:
                d.update(spark(i, FOX_X + 18 - 2 * i, lay.gem_y))
        d.update(outlined(at(POSES[poses[k]], FOX_X, rows[k]), OUTLINE))
        if 0 in bursts:
            d.update(spark(0, FOX_X + 18, lay.gem_y))
        out.append(clip(d, 0, lay.top, N - 1, N - 1))
    return out


# ---- the art version's sky

CLOUDS = {
    'long': ['...........vvvvvv...........',
             '......vvvvvmmmmmmmvvvv......',
             '..vvmmmmmmmmppppppppmmmmvv..',
             'mmmppppppppppgggggggpppppmmm',
             '....ppppgggggggggggggpp.....',
             '...........ggggg............'],
    'small': ['......vvvv.......',
              '...vvmmmmmmvv....',
              '.mmmmmpppppppmmm.',
              'ppppppgggggggpppp',
              '.....ggggg.......'],
    'wisp': ['....mmmmmmm.........',
             'mmmppppppppppmmmmm..',
             '.....ppgggggggpppppp'],
}
CLOUD_PAL = {'v': '#5A3278', 'm': '#8E4684', 'p': '#CC6484', 'g': '#FFA088'}


def clouds(v):
    """Long clouds lit pink and gold from under by the sunset, one across the moon's foot."""
    for name, x0, y0, fade in (('long', -10, 11, 1.0), ('small', 51, 8, 1.0), ('wisp', 47, 20, 0.9),
                               ('small', 55, 30, 0.9), ('wisp', 6, 22, 0.85), ('small', -9, 29, 0.9),
                               ('wisp', 30, 34, 0.8)):
        for (x, y), c in at(sprite(CLOUDS[name], CLOUD_PAL), x0, y0).items():
            base = v.back.get(x, y)
            if base:
                v.back.put(x, y, C(mix(base[1], c, fade)))


def stars(v):
    pts = ((6, 3), (58, 8), (4, 20), (60, 24)) if not v.art else ((16, 9), (30, 7), (51, 9), (3, 9), (61, 17), (23, 16))
    for i, (x, y) in enumerate(pts):
        v.back.put(x, y, C('#C8C0F0' if i % 2 else '#8A80C0'))


# ---- the picture

def paint(v):
    lay = Layout(v.art)
    sky(v, lay)
    stars(v)
    if v.art:
        clouds(v)
    area = (0, lay.top, N - 1, N - 1)
    v.anim('hills', gk.scroll(FRAMES, far_strip(lay), FAR * FRAMES, FAR, area), role='bg', lit=False)
    v.anim('trees', gk.scroll(FRAMES, mid_strip(lay), MID * FRAMES, MID, area), role='bg', lit=False)
    v.anim('platforms', gk.scroll(FRAMES, near_strip(lay), WORLD, NEAR, area), role='bg', lit=False)
    v.anim('fox', actors(lay), lit=False)
    if v.art:
        hud = []
        for k in range(FRAMES):
            lit = any((k - c) % FRAMES < 3 for c in CAUGHT)
            f = gk.hud(27, lives=3, label='', digits=2, x0=9, colours=('r', 'Y' if lit else 'w'))
            f.update(at(sprite(GEM_ICON, GEM_PAL), 1, 1))
            hud.append(f)
        v.anim('hud', hud, lit=False)


if __name__ == '__main__':
    gk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED,
             keep={*FOXPAL.values(), *GEM_PAL.values(), *MOSS, *STONE, OUTLINE})
