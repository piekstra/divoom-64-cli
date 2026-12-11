"""brick-breaker: Brick Breaker, a ball-and-paddle game of our own. A wall of cut-gem bricks,
a hue a row all round the rainbow, stands in a dark sea grotto with soft shafts of light
under it, coral and sea grass in its corners and bubbles going up. A glowing pearl with a
comet's tail bounces off a chrome paddle and cracks two bricks at once into shards of their
own colours; a striped pill with a star on it tumbles out; the pearl comes back through the
hole and cracks a third while the paddle slides across and catches the pill. The paddle
lights up, the pill's star flies up as three, and where each lands a brick grows back with
a glint while a shimmer crosses the wall: whole again by the time the pearl is back.
On the face the wall runs up either side of the clock; in the art version it fills the top
of the panel, with a way already chipped up through it that lets the light in."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import games_kit as gk  # noqa: E402
from games_kit import C, N, mix, sprite, at, clip, merged, outlined  # noqa: E402

SLUG = 'brick-breaker'
FRAMES = 20
SPEED = 140
META = {"title": "Brick Breaker", "category": "creative",
        "description": "A glowing pearl breaks a rainbow wall of gem bricks in a sea grotto, and the star from a "
                       "falling power-up grows them back. #brickbreaker #retro #pixelart"}

INK = '#05050C'
TAU = 2 * math.pi

# ---- the story, in frames from when the pearl leaves the paddle at the left; the loop starts at T0 of it

T0 = 3
HIT = (4, 14)                         # the pearl cracks the pair, then the one above them
MIDDLE = 8                            # it is on the paddle at the right
CATCH = 15                            # the paddle takes the pill


def story(k):
    """The story's frame at frame k of the loop."""
    return (k + T0) % FRAMES


# ---- the wall: bricks 7 x 4 px, a pixel between them, every second row half a brick along

BW, BH, PITCH_X, PITCH_Y = 7, 4, 8, 5
FOOT = 36                             # the top of the lowest row

# Each gem's tones, all round the rainbow: glint, light, body, shade, foot.
GEMS = [
    ('#FFC4E6', '#FF80C4', '#FA349A', '#BC1674', '#6C0C4C'),      # pink
    ('#FFBCC0', '#FF7480', '#F4243E', '#B21236', '#640A28'),      # ruby
    ('#FFDCB0', '#FFAE5C', '#FF7614', '#C84A0C', '#742408'),      # orange
    ('#FFF6BC', '#FFE464', '#FFC614', '#D28C0A', '#7E4A08'),      # gold
    ('#D8FFB8', '#98F264', '#40CE34', '#1A942E', '#0A5428'),      # green
    ('#C4FFF6', '#6CF2E2', '#14CCC8', '#0C90A0', '#08505E'),      # aqua
    ('#C4E0FF', '#6CB0FF', '#2470F8', '#1A48C0', '#10286E'),      # blue
    ('#E0CCFF', '#B886FF', '#8840F4', '#5C24BC', '#34126C'),      # violet
]
CUT = ['hhhhlll',
       'hwmmmls',
       'lmmmlms',
       'sffffff']


def gem(i):
    """The tones of a hue: GEMS[i], or the ones either side of it mixed, round the rainbow."""
    lo = math.floor(i)
    a, b = GEMS[lo % 8], GEMS[(lo + 1) % 8]
    return tuple(mix(p, q, i - lo) for p, q in zip(a, b))


def brick(tones):
    """A brick from (0, 0): a cut gem, bright along its top edge, dark at its foot."""
    h, l, m, s, f = tones
    return sprite(CUT, {'h': h, 'w': '#FFFFFF', 'l': l, 'm': m, 's': s, 'f': f})


class Brick:
    """One brick of the wall: where it is, its tones and its pixels. Each row is a hue, turning a little
    toward the next from left to right."""

    def __init__(self, x, row):
        self.x, self.y = x, FOOT - PITCH_Y * row
        hue = 1 + row + 0.95 * ((x + 3) / 63 - 0.35)
        self.tones = gem(round(hue * 2) / 2)
        self.px = at(brick(self.tones), self.x, self.y)


def wall(art):
    """Every brick of the wall, by (x, row): row 0 is the lowest. On the face it has three whole rows under the
    date and goes up the sides of the clock; in the art version it has six, with a way chipped up through them."""
    out = {}
    for row in range(6 if art else 8):
        for x in range(0 if row % 2 == 0 else -4, N, PITCH_X):
            beside = x + BW <= 10 or x >= 55
            if ((x, row) not in CHIPPED) if art else (row < 3 or beside):
                out[(x, row)] = Brick(x, row)
    return out


LEFT, RIGHT, TOP = (24, 0), (32, 0), (28, 1)          # the three the pearl breaks: the pair, the one above them
CHIPPED = {(32, 2), (36, 3), (40, 4), (36, 5), (44, 5)}      # in the art version, the way already through
GROW = {LEFT: 17, TOP: 18, RIGHT: 19}                 # when each begins to grow back
BROKEN = {LEFT: HIT[0], RIGHT: HIT[0], TOP: HIT[1]}
TWINKLES = ((57, 37, 7), (6, 32, 10))                  # where a brick glints, and when

# the chips a brick breaks into: where in it each starts, how it flies off (px a frame), and what each kind
# looks like as it goes (h its white glint)
CHIPS = ((0.5, -1.9, 0.5), (2.5, -0.8, 1.5), (4.5, 0.6, 0.8), (6.5, 1.7, 1.4))
CHIP = [[['hl.', 'lmm', '.ms'], ['.hl', 'lmm', 'ms.']],
        [['hl', 'lm', 'ms'], ['hlm', 'lms']],
        [['hl', 'ms'], ['hlm', '.m.']],
        [['hl', '.m'], ['l', 'm']],
        [['l', 'm'], ['lm']],
        [['m'], ['m']]]


def shards(b, age):
    """Brick b flying apart, `age` frames (1..6) after it cracked: four chips, falling."""
    d = {}
    tones = dict(zip('hlmsf', b.tones), h='#FFFFFF')
    for n, (ox, vx, vy) in enumerate(CHIPS):
        rows = CHIP[age - 1][n % 2]
        x = b.x + ox + vx * age
        y = b.y + 2 + vy * age + 0.22 * age * age
        d.update(at(sprite(rows, tones), int(round(x - len(rows[0]) / 2)), int(round(y - len(rows) / 2))))
    return d


def cracked(b):
    """Brick b the moment it is hit: lit white, a dark crack across it."""
    d = {p: mix(c, '#FFFFFF', 0.55) for p, c in b.px.items()}
    for i, j in ((3, 0), (2, 1), (4, 1), (3, 2), (5, 2), (2, 3), (5, 3)):
        d[(b.x + i, b.y + j)] = b.tones[3]
    return d


def star(x, y, r, core='#FFFFFF', tip='#FFE890', fat=False):
    """A four-point sparkle reaching r px."""
    d = {(x, y): core}
    for i in range(1, r + 1):
        for dx, dy in ((i, 0), (-i, 0), (0, i), (0, -i)):
            d[(x + dx, y + dy)] = core if i < r else tip
    if fat:
        for dx, dy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            d[(x + dx, y + dy)] = tip
    return d


def growing(b, age):
    """Brick b growing back, frames 0..3: the star landing, a gem seed in it, nearly all of it and bright, whole
    with a glint."""
    cx, cy = b.x + 3, b.y + 1
    if age == 0:
        return star(cx, cy, 2, fat=True)
    if age == 1:
        d = {p: b.tones[4] for p in b.px}
        d.update({p: mix(c, '#FFFFFF', 0.45) for p, c in b.px.items() if abs(p[0] - cx) <= 1})
        return merged(d, star(cx, cy, 1, tip=b.tones[0]))
    if age == 2:
        return {p: mix(c, '#FFFFFF', 0.5) for p, c in b.px.items()}
    return merged(b.px, star(b.x + 1, b.y + 1, 2, tip=b.tones[0]))


def sheen(x, y, t):
    """How bright the shimmer makes a brick's pixel at frame t of the story (0: not at all): a slanting line of
    light running out along the mended wall either way."""
    i = (t - 20) % FRAMES
    if i >= 4:
        return 0.0
    off = abs(abs(x - 31 + 0.5 * (y - 35)) - (7 + 10 * i))
    return 0.75 if off <= 1 else 0.35 if off <= 2 else 0.0


def wall_frames(v):
    """What changes in the wall: the three that break and grow back, and the shimmer. n frames."""
    bricks = wall(v.art)
    out = []
    for k in range(FRAMES):
        t = story(k)
        d = {}
        for key in (LEFT, RIGHT, TOP):
            b = bricks[key]
            gone, back = BROKEN[key], GROW[key]
            age = (t - back) % FRAMES
            if t == gone:
                d.update(cracked(b))
            elif age < 4:
                d.update(growing(b, age))
            elif not gone < t < back:
                d.update(b.px)
        for key, b in bricks.items():
            if v.art or b.y > 30:                          # on the face, not beside the date
                for (x, y), c in b.px.items():
                    a = sheen(x, y, t)
                    if a and (key not in GROW or (x, y) in d):
                        d[(x, y)] = mix(d.get((x, y), c), '#FFFFFF', a if y < b.y + BH - 1 else a / 2)
        for x, y, start in TWINKLES:
            age = t - start
            if 0 <= age < 4:
                d.update(star(x, y, (0, 1, 2, 1)[age], tip='#FFF4D0'))
        out.append(d)
    return out


# ---- the pearl

KNOTS = ((0, 14, 53), (HIT[0], 31, 42), (MIDDLE, 47, 53), (HIT[1], 31, 37), (FRAMES, 14, 53))
TAIL = ('#FFE27A', '#FFC440', '#FF922C', '#E8584C', '#A43C70', '#5C2C68')
PEARL = ['.www.',
         'wwwww',
         'wwwwc',
         'wwwcC',
         '.wcC.']
PEARL_PAL = {'w': '#FFFFFF', 'c': '#CFE6FF', 'C': '#9CB8EC'}


def pearl_at(t):
    """The pearl's middle at story time t (a fraction of a frame will do)."""
    t %= FRAMES
    for (t0, x0, y0), (t1, x1, y1) in zip(KNOTS, KNOTS[1:]):
        if t0 <= t <= t1:
            u = (t - t0) / (t1 - t0)
            return x0 + (x1 - x0) * u, y0 + (y1 - y0) * u


def tail(t):
    """The pearl's tail: the way it has just come, narrowing and cooling."""
    d = {}
    steps = 60
    for i in range(steps, 10, -1):
        u = i / steps                                      # 1 at the tail's tip
        x, y = pearl_at(t - 2.6 * u)
        c = TAIL[min(len(TAIL) - 1, int(u * len(TAIL)))]
        r = 2.1 * (1 - u) + 0.3
        for yy in range(int(y - 3), int(y + 4)):
            for xx in range(int(x - 3), int(x + 4)):
                if math.hypot(xx - x, yy - y) <= r:
                    d[(xx, yy)] = c
    return d


def pearl(t):
    """The pearl itself."""
    x, y = (int(round(c)) for c in pearl_at(t))
    return at(sprite(PEARL, PEARL_PAL), x - 2, y - 2)


# ---- the paddle

PADDLE_Y = 56
CHROME = ('#FFFFFF', '#B4C2E4', '#4A5688', '#8494C0')       # sky, body, the dark line across it, the sea lit under it
CAPS = {'h': '#FFD0F0', 'm': '#FF46B4', 'M': '#C01C88', 'D': '#6A1056'}
CAP = ['.hm',
       'hmm',
       'mMM',
       '.DD']
GOLD = {'h': '#FFFBD8', 'm': '#FFE04A', 'M': '#FFA01E', 'D': '#A0560C'}
WIDE = {CATCH: 17, CATCH + 1: 21, CATCH + 2: 21, CATCH + 3: 19, CATCH + 4: 17}


def paddle_at(t):
    """The column of the paddle's middle at frame t of the story: under the pearl, a little past it."""
    a, b = 13, 48
    u = t / MIDDLE if t <= MIDDLE else 1 - (t - MIDDLE) / (FRAMES - MIDDLE)
    return int(round(a + (b - a) * u * u * (3 - 2 * u)))


def paddle(t):
    """The paddle: a chrome bar with lit ends and a lamp in its middle; gold, and wider, as it takes the star."""
    w = WIDE.get(t, 15)
    lit = t in WIDE
    x0 = paddle_at(t) - w // 2
    x1 = x0 + w - 1
    d = {}
    for x in range(x0 + 3, x1 - 2):
        for j, c in enumerate(CHROME):
            d[(x, PADDLE_Y + j)] = mix(c, '#FFD84A', 0.45) if lit else c
    cap = sprite(CAP, GOLD if lit else CAPS)
    d.update(at(cap, x0, PADDLE_Y))
    d.update(at(cap, x1 - 2, PADDLE_Y, flip=True))
    mid = (x0 + x1) // 2
    for x in range(mid - 2, mid + 3):                      # the lamp
        d[(x, PADDLE_Y + 1)] = '#FFFFFF' if abs(x - mid) < 2 else '#A4F6FF'
        d[(x, PADDLE_Y + 2)] = '#20D4FA' if abs(x - mid) < 2 else '#0C7CB8'
    d = outlined(d, '#070C20')
    if t in (0, MIDDLE):                                   # the knock as the pearl bounces
        px = int(pearl_at(t)[0])
        for side in (-1, 1):
            d.update({(px + 4 * side, PADDLE_Y - 2): '#FFE890', (px + 6 * side, PADDLE_Y - 3): '#FFC440'})
    return d


# ---- the pill

PILL = {'end': ('#FFB0E0', '#FF46B4', '#B01C84'), 'stripe': ('#FFFFFF', '#FFFFFF', '#B8C4EC'),
        'middle': ('#4C48CC', '#2C2490', '#1A1260')}            # each part's lit edge, its body, its shaded edge
STAR = ['..Y..',
        '.yyy.',
        'yyyyy',
        '.yyy.',
        '.o.o.']
STAR_PAL = {'y': '#FFE23C', 'o': '#FF9A1E', 'Y': '#FFFCD0'}


def pill(x, y, turn):
    """The pill, its middle at (x, y), turned `turn` twelfths of a turn: pink ends, a white stripe, and a gold star,
    always upright, on its dark middle."""
    a = TAU * turn / 12
    ca, sa = math.cos(a), math.sin(a)
    d = {}
    for yy in range(-8, 9):
        for xx in range(-8, 9):
            u, w = xx * ca + yy * sa, yy * ca - xx * sa
            e = math.hypot(max(0, abs(u) - 3), w)
            if e <= 3.3:
                part = 'middle' if abs(u) < 3 else 'stripe' if abs(u) < 4.2 else 'end'
                d[(x + xx, y + yy)] = PILL[part][1 if e <= 2.1 or yy == 0 else 2 if yy > 0 else 0]
    d = outlined(d, INK)
    d.update(at(sprite(STAR, STAR_PAL), x - 2, y - 2))
    return d


def pill_at(t):
    """Where the pill's middle is at frame t of the story, from the brick it was in to the paddle."""
    u = (t - HIT[0]) / (CATCH - HIT[0])
    return 27, int(round(38 + (52 - 38) * u))


# ---- everything that plays

def caught(t):
    """The catch: a burst off the paddle, and the pill's star flying up, parting in three, to mend the wall."""
    d = {}
    x, y = pill_at(CATCH)
    age = t - CATCH
    if 0 <= age < 3:
        for j in range(9):
            a = math.pi * (1 + (j + 0.5) / 9)
            r = (6, 10, 13)[age]
            d[(int(round(x + 1.3 * r * math.cos(a))), int(round(y + 2 + r * math.sin(a))))] = \
                ('#FFFFFF', '#FFE890', '#C87838')[age]
    if age == 0:
        d.update(star(x, y, 5, fat=True))
        for dx, dy in ((2, 0), (-2, 0), (1, 1), (-1, 1), (1, -1), (-1, -1)):
            d[(x + dx, y + dy)] = '#FFFFFF'
    if age == 1:
        d.update({(x + 2, y - 4): '#FFA83C', (x + 2, y - 3): '#C87838'})
        d.update(star(x + 2, y - 7, 2, tip='#FFE04A', fat=True))
    for (bx, row), land in GROW.items():
        tx, ty = bx + 3, FOOT - PITCH_Y * row + 1
        if CATCH + 1 < t < land:
            u = (t - CATCH - 1) / (land - CATCH - 1)
            sx, sy = int(round(x + 2 + (tx - x - 2) * u)), int(round(y - 7 + (ty - y + 7) * u))
            d.update({(sx, sy + 2): '#FFA83C', (sx, sy + 3): '#C87838'})
            d.update(star(sx, sy, 1, tip='#FFE04A'))
    return d


def action(v):
    """The shards, the pill, the paddle and the pearl: n frames."""
    bricks = wall(v.art)
    out = []
    for k in range(FRAMES):
        t = story(k)
        d = tail(t)
        for key, hit in BROKEN.items():
            age = t - hit
            if 1 <= age <= (6 if key != TOP else 4):
                d.update(shards(bricks[key], age))
        for hit, y in zip(HIT, (38, 33)):
            if t == hit:
                d.update(star(31, y, 4, fat=True))
        if HIT[0] + 1 < t < CATCH:
            d.update(pill(*pill_at(t), t - HIT[0] - 2))
        d.update(paddle(t))
        d.update(caught(t))
        d.update(pearl(t))
        out.append(clip(d, 0, 0 if v.art else 30, N - 1, N - 1))
    return out


# ---- the grotto

SEA_FOOT = [(40, '#0A1634'), (50, '#0C2448'), (60, '#103E62'), (63, '#103E62')]
SEA_FACE = [(0, '#04040C'), (26, '#070A1C')] + SEA_FOOT
SEA_ART = [(0, '#050818'), (10, '#070C24')] + SEA_FOOT
REEF = '#0B2344'
SHAFTS = ((15, 5, 0.8), (34, 8, 1.0), (58, 6, 0.8))    # each one's column under the wall, width and brightness


def ground(x, humps, base):
    """The row a reef's top is on at column x."""
    return int(round(base - sum(h * math.exp(-((x - cx) / w) ** 2) for cx, h, w in humps)))


FAN = ['..l..l..',
       'l.l.ll.l',
       'm.mlm.lm',
       'mm.mm.m.',
       '.mmmmmm.',
       's.mmmm.s',
       '.ssmms..',
       '...ss...',
       '...ss...']
FAN_PAL = {'l': '#D64C9C', 'm': '#8E2C7C', 's': '#54205C'}
BOULDER = ['..llll......',
           '.lmmmmml....',
           'lmmmmmmmm.ll',
           'mmmmmmmddlmm',
           'mmmmmmddmmmm',
           'dmmmdddddmmd',
           'dddddddddddd']
BOULDER_PAL = {'l': '#2E6E8C', 'm': '#17405E', 'd': '#0B233E'}
SAND = ('#1C4E6C', '#143A58', '#0D2842')
KELP = ((57, 18, 0.0), (60, 12, 0.35), (62, 16, 0.7))     # each blade's column, height, and when it sways
KELP_PAL = ('#36B890', '#1A8470', '#0E5450')


def grotto(v):
    """Dark water, soft shafts of light in it under the wall, a far reef, and the sea floor."""
    gk.backdrop(v, SEA_ART if v.art else SEA_FACE)

    def lighten(x, y, colour, a):
        v.back.put(x, y, C(mix(v.back.get(x, y)[1], colour, a)))
    for y in range(40, N):
        fade = max(0.0, 1 - (y - 40) / 20)
        for x in range(N):
            for x0, w, g in SHAFTS:
                off = x - (x0 - 0.45 * (y - 40))
                if 0 <= off < w + (y - 40) * 0.12:
                    edge = off < 1.2 or off > w + (y - 40) * 0.12 - 2
                    lighten(x, y, '#3C9CC4', g * fade * (0.09 if edge else 0.17))
    if v.art:                                              # and the one coming down the way through the wall
        for y in range(0, 41):
            fade = min(1.0, (y + 3) / 12, (41 - y) / 8)
            for x in range(N):
                off = abs(x - (49 - (y - 7) * 0.46))
                if off <= 6:
                    lighten(x, y, '#4CB4D8', fade * (0.09 if off > 4.5 else 0.18 if off > 2.5 else 0.28))
    for x in range(N):
        for y in range(ground(x, ((4, 8, 6), (17, 3, 4), (43, 3, 5), (57, 9, 7)), 60), N):
            v.back.put(x, y, C(REEF))
    for x in range(N):
        top = 61 if math.sin(x * 0.42) + 0.6 * math.sin(x * 0.9 + 1) > 0.1 else 62
        for y in range(top, N):
            gk.put(v, x, y, C(SAND[min(2, y - top)]))
    gk.stamp(v, at(sprite(FAN, FAN_PAL), 0, 48))
    gk.stamp(v, at(sprite(BOULDER, BOULDER_PAL), 0, 57))
    gk.stamp(v, at(sprite(BOULDER, BOULDER_PAL), 52, 58, flip=True))


def kelp(k):
    """The sea grass at the right, swaying once a loop."""
    d = {}
    for x0, h, ph in KELP:
        for i in range(h):
            x = x0 + int(round(1.5 * (i / h) * math.sin(TAU * (k / FRAMES + ph + i * 0.035))))
            y = 60 - i
            d[(x, y)] = KELP_PAL[1] if i < h - 2 else KELP_PAL[0]
            if 2 < i < h - 1 and i % 4 == 1:
                d[(x + 1, y - 1)] = KELP_PAL[0]
                d[(x + 1, y)] = KELP_PAL[2]
            elif 2 < i < h - 1 and i % 4 == 3:
                d[(x - 1, y - 1)] = KELP_PAL[1]
                d[(x - 1, y)] = KELP_PAL[2]
    return {(x, y): c for (x, y), c in d.items() if x < N}


BUBBLES = ((8, 3, 2), (20, 11, 1), (41, 6, 1), (53, 14, 2), (60, 0, 1), (30, 17, 1))


def bubbles():
    """Bubbles going up from the floor to the wall, a pixel a frame, each once a loop."""
    out = [dict() for _ in range(FRAMES)]
    for x, ph, size in BUBBLES:
        for k in range(FRAMES):
            i = (k + ph) % FRAMES
            y = 60 - i
            xx = x + int(round(0.9 * math.sin(TAU * i / 10)))
            f = out[k]
            if size == 1:
                f[(xx, y)] = '#3E8CB4'
            else:
                for dx, dy, c in ((0, 0, '#8CD0E8'), (1, 0, '#3A82B0'), (0, 1, '#3A82B0'), (1, 1, '#2A6494')):
                    f[(xx + dx, y + dy)] = c
    return out


# ---- the picture

def paint(v):
    grotto(v)
    bricks = wall(v.art)
    for key, b in bricks.items():
        if key not in GROW:
            gk.stamp(v, b.px)
    v.anim('bubbles', bubbles(), role='bg', lit=False)
    v.anim('kelp', [kelp(k) for k in range(FRAMES)], role='bg', lit=False)
    v.anim('wall', wall_frames(v), role='bg', lit=False)
    v.anim('action', action(v), lit=False)
    if v.art:
        lit = [any((story(k) - t) % FRAMES < 3 for t in (*HIT, CATCH)) for k in range(FRAMES)]
        v.anim('hud', [gk.hud(7350, lives=3, colours=('c', 'Y' if on else 'w')) for on in lit], role='bg', lit=False)


if __name__ == '__main__':
    play = {c for art in (False, True) for f in action(gk.Version(art, FRAMES)) for c in f.values()}
    gems = {c for art in (False, True) for b in wall(art).values() for c in b.px.values()}
    gk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=play | gems)
