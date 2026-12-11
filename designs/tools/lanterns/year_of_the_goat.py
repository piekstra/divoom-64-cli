"""year-of-the-goat: the first night of the Year of the Goat, high in the mountains. A sturdy
wild goat of our own, pale and shaggy, with horns that sweep back in an arc and a long beard,
stands proud on a rock ledge in near profile, one foreleg up on a boulder, looking out over a
valley. It is the night of the new moon that begins the year, so there is no moon: a deep
starry sky over a far range of snowy peaks, and far below a village with its windows lit.
From the village, paper sky lanterns rise and drift up past the ledge, small and far in a
long stream, and one near enough to light the goat's coat and the rock gold as it passes.

The story, one loop: a lantern rises out of the valley in front of the goat. The goat
looks down at it, then lifts its head and follows it with its eyes as it drifts up past its
face and away; a breath of wind stirs its beard and the long hair under its belly; it
blinks slowly and looks back down to the next lantern coming up. On the face the near
lantern rises only to just under the date, growing small and faint as it drifts away, and
the far stream rises up the left edge past the clock; in the art version the lanterns rise
all the way up the sky.

Helpers here that the series kit could take: sky_lantern() (a paper sky lantern lit from
inside, with its halo mixed into what is behind it), Stream (lanterns rising along a path
at even spacing, each taking the next one's place in a loop, so every loop is seamless)
and colour_at() (what a version shows at a pixel in a frame, for mixing a halo)."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lanterns_kit as lk  # noqa: E402
from lanterns_kit import M, C, N, mix, noise  # noqa: E402

SLUG = 'year-of-the-goat'
FRAMES = 20
SPEED = 200
META = {"title": "Year of the Goat", "category": "holiday",
        "description": "A wild goat stands on a mountain ledge on the first night of the Year of the Goat as "
                       "paper lanterns rise past it from the valley. #lunarnewyear #yearofthegoat #pixelart"}

# Ramps this design adds (names no other kit uses), shadow .. full light.
lk.register_ramps({
    # the goat's pale shaggy coat: violet-grey where only the sky lights it, cream and gold
    # where the lanterns' light falls
    'yotg_coat': ['#100E1A', '#18152A', '#221E36', '#2D2843', '#3A3350', '#48405B', '#574D63', '#685C6A',
                  '#7C6E72', '#92827C', '#AA9886', '#C2AE92', '#D8C4A2', '#EAD8B6', '#F8EACA', '#FFF6E0'],
    # horn: dark ridged horn, tan where it catches the light
    'yotg_horn': ['#120E0E', '#1C1614', '#28201C', '#352A24', '#44362C', '#564434', '#6A543E', '#80664A',
                  '#987A58', '#B29168', '#CCAA7E', '#E4C496'],
    # mountain rock: slate in shadow, warm grey where a lantern lights it
    'yotg_rock': ['#0B0B13', '#11111B', '#181724', '#201F2E', '#2A2839', '#353145', '#423C51', '#50485D',
                  '#605568', '#726371', '#88747A', '#A08884'],
})

HORIZON = 45                # where the sky meets the far range at its lowest
GX, GY = 29, 28             # the goat's sprite origin on the panel: hooves on row GY + 28
LEDGE_Y = GY + 29           # the ledge's top under the goat's hind hooves
HALO_GOLD = '#FFA24A'       # a gold paper lantern's halo on the sky
HALO_RED = '#FF6A3A'        # a red one's
GLOW_TINT = '#5C3A12'       # the lanterns' gold light on the goat and the rock


# ---- small geometry

def inside(x, y, pts):
    """Is (x, y) inside the polygon pts (even-odd)?"""
    c = False
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            c = not c
    return c


# ---- the goat
# Drawn in its own sprite space (0..33 across, 0..28 down, hooves on row 28), facing left.
# Each pixel gets a part. The head (with its horns, ear, eye and beard) is one of four drawn
# poses; the neck is filled from the pose's neck pixels down to the body, so it follows.

# The head in four poses, drawn by hand (sprite space, the nose at the left): looking down
# over the ledge (D), level (L), lifted a little (A) and up (U). c the top of the head in the
# starlight, f its side, m the muzzle and j the jaw where the light from below falls, E the eye,
# N the nostril, M the mouth; e the ear standing out sideways, R its underside, k its tip;
# H horn, G a ridge on it, h its base lit from below; b the beard; n the top of the neck.
HEADS = {
    'D': """
..........HH........
........GHHHHG......
......GHHH...GHHH...
......GHH.......HH..
......HH............
.....hHh............
.....cHcc.eee.......
....cccccceeeek.....
....cEfcffnRRRk.....
...cfffffnnn........
..cffffffnnn........
..cfffffjnnnn.......
.Nmffffjjnnnnn......
.Mmmjjj.nnnnnn......
..bbb....nnnnnn.....
..bbb...............
...bb...............
...b................
...b................
""",
    'L': """
..........HHH.......
........GHHHHHG.....
.......GHH....GHH...
.......HH.......HH..
......hHh........H..
......cHcc..........
.....cccccceee......
....cEfcfffReeek....
...cffffffnnRRRk....
..cfffffffnnn.......
.Nmfffffjnnnn.......
.Mmmjjjjnnnnn.......
..bbb..nnnnnnn......
..bbb...nnnnnn......
...bb...nnnnnnn.....
...b................
...b................
""",
    'A': """
...........HH.......
.........GHHHHHG....
........GHH....GHH..
........HH.......HH.
.......hHh........H.
......ccHcc.........
.....cEcccceee......
...ccffcfffReeek....
..cffffffnnnRRRk....
.Nmffffffnnnn.......
.Mmmjjjjnnnnn.......
..bbb..nnnnnnn......
..bbb...nnnnnn......
...bb...nnnnnnn.....
...b................
...b................
""",
    'U': """
....................
...........HHHH.....
.........GHHHHHHG...
........GHH.....GHH.
........hHh.......HH
.....cccHcc........H
....cEccccceee......
..ccfffcfffReeek....
.Nmfffffffnnnn.k....
.Mmmjjjjjnnnnn......
..bbb..nnnnnnn......
..bbb...nnnnnn......
...bb...nnnnnnn.....
...b................
...b................
""",
}
# Where each pose's throat meets the ruff of long hair down the neck.
THROAT = {'D': (8.0, 13.6), 'L': (7.4, 12.4), 'A': (7.4, 11.4), 'U': (7.2, 10.4)}
HEAD_PART = {'c': 'crown', 'f': 'face', 'm': 'muzzle', 'j': 'jaw', 'E': 'eye', 'N': 'nose', 'M': 'mouth',
             'e': 'ear', 'R': 'earunder', 'k': 'eartip', 'H': 'horn', 'G': 'hornridge', 'h': 'hornbase',
             'b': 'beard', 'n': 'neck'}
NECK_BODY = [(15.4, 11.4), (15.0, 16.4), (6.6, 16.2)]             # where the neck meets the shoulders and chest
TOP = -3                    # the sprite's first row (room above row 0)


def goat_parts(pose, breeze, blink):
    """{(x, y): part} in sprite space: the head in pose (a key of HEADS), breeze (px the long
    hair's tips move, + forward) and blink (0 open, 1 half shut, 2 shut)."""
    W, H = 34, 30
    g = {}

    def fill(part, pts):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        for y in range(max(TOP, int(min(ys)) - 1), min(H, int(max(ys)) + 2)):
            for x in range(max(0, int(min(xs)) - 1), min(W, int(max(xs)) + 2)):
                if inside(x + 0.5, y + 0.5, pts):
                    g[(x, y)] = part

    def ellipse(part, cx, cy, rx, ry):
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1:
                    g[(x, y)] = part

    rows = HEADS[pose].strip('\n').split('\n')
    head = {(x, y): HEAD_PART[ch] for y, row in enumerate(rows) for x, ch in enumerate(row) if ch in HEAD_PART}
    neck_top = [p for p, v in head.items() if v == 'neck']
    nx0 = min(p[0] for p in neck_top)
    ny0 = min(p[1] for p in neck_top)
    tx, ty = THROAT[pose]
    # the far legs, in shadow
    fill('farleg', [(14.0, 19), (15.9, 19), (15.8, 28), (14.1, 28)])
    fill('farleg', [(20.6, 19), (22.5, 19), (22.3, 28), (20.8, 28)])
    # the tail, a short tuft held up
    for p in ((26, 11), (27, 10), (27, 9)):
        g[p] = 'tail'
    # barrel, chest and rump; the withers a little higher than the back
    ellipse('body', 19.2, 15.6, 7.4, 4.5)
    fill('body', [(13.6, 11.0), (16.8, 10.6), (20.0, 11.6), (25.0, 11.6), (25.6, 19.7), (14.0, 19.9)])
    ellipse('body', 12.6, 15.3, 4.2, 4.6)
    ellipse('body', 24.6, 15.2, 3.0, 4.2)
    # the neck, from the shoulders up to the head
    fill('neck', [(nx0 + 1.5, ny0), NECK_BODY[0], NECK_BODY[1], NECK_BODY[2], (tx - 1.0, ty + 1.0), (tx, ty - 0.5)])
    # the near legs: the foreleg up on the boulder, the hind leg with its hock
    fill('leg', [(10.0, 18.6), (12.4, 18.6), (12.2, 26.0), (10.2, 26.0)])
    fill('thigh', [(22.2, 14.8), (27.2, 15.0), (26.7, 20.6), (25.8, 23.2), (25.9, 28.0), (24.1, 28.0),
                   (23.9, 23.2), (22.5, 20.6)])
    # long hair: a skirt under the belly, its tips moving with the breeze
    for x in range(10, 26):
        lag = (25 - x) / 16.0
        tip = 21.6 + 1.8 * noise(x, 0, 3) + (0.5 if x < 14 else 0)
        shift = breeze * (0.4 + 0.6 * lag)
        for y in range(19, 24):
            if y + 0.5 > tip:
                continue
            if y < 21 or noise(x + round(shift * (y - 20) / 2.0), y, 5) > 0.15:
                if g.get((x, y)) in (None, 'body', 'farleg', 'thigh'):
                    g[(x, y)] = 'skirt'
    # a ruff of long hair down the front of the neck and over the chest; its tips lift a
    # whole pixel forward while the breeze is at its strongest
    lift = 0.6 if breeze > 1.0 else 0.0
    ruff = [(tx + 0.4, ty - 0.2), (tx + 2.2, ty + 0.4), (8.8, 17.0), (9.6, 19.4),
            (9.0, 21.0 + lift), (8.0 - lift, 19.8), (7.0 - lift, 20.6),
            (6.4, 17.0), (tx - 0.6, ty + 2.0)]
    fill('ruff', ruff)
    # the head, its beard's tip trailing in the breeze
    btop = min((p[1] for p, v in head.items() if v == 'beard'), default=0)
    for (x, y), part in head.items():
        if part == 'beard':
            x += int(math.floor(breeze * (y - btop) / 4.0 + 0.5))
        if part == 'eye':
            part = ('eye', 'eyehalf', 'lid')[blink]
        g[(x, y)] = part
    # the hooves
    for (x, y) in ((10, 26), (11, 26), (14, 28), (15, 28), (20, 28), (21, 28), (24, 28), (25, 28)):
        g[(x, y)] = 'hoof'
    return g


# The groups a part is shaded as one rounded form with.
GROUPS = {'body': 'trunk', 'neck': 'trunk', 'thigh': 'trunk', 'tail': 'trunk', 'leg': 'leg', 'farleg': 'farleg',
          'skirt': 'hair', 'ruff': 'hair', 'beard': 'beard'}
# The head's parts as drawn: (ramp, step, how squarely it faces the light from below).
HEAD_SHADE = {'crown': ('yotg_coat', 7.0, 0.15), 'face': ('yotg_coat', 5.2, 0.45), 'muzzle': ('yotg_coat', 5.6, 1.0),
              'jaw': ('yotg_coat', 4.6, 1.0), 'mouth': ('yotg_coat', 3.0, 0.6), 'nose': ('ink', 3.6, 0.5),
              'ear': ('yotg_coat', 6.4, 0.3), 'earunder': ('yotg_coat', 3.4, 0.6), 'eartip': ('yotg_coat', 4.8, 0.5),
              'horn': ('yotg_horn', 3.4, 0.35), 'hornridge': ('yotg_horn', 5.2, 0.4),
              'hornbase': ('yotg_horn', 6.6, 0.9),
              'eyehalf': ('yotg_coat', 2.4, 0.3), 'lid': ('yotg_coat', 5.0, 0.4)}


def kind_of(part):
    return part if isinstance(part, str) else part[0]


def goat_materials(parts):
    """The goat's pixels as materials. Each part is shaded as a rounded form (its runs along its
    row and column within its group give it a normal): dimly from the sky above, with a cool
    rim where its top meets the sky, and taking the warm light from below and the valley as
    squarely as it faces them; the coat in long strands, the long hair's tips lit; the horns
    ridged, lit along their underside."""
    group = {p: GROUPS.get(kind_of(v), kind_of(v)) for p, v in parts.items()}

    def run(x, y, dx, dy, gname):
        n = 0
        while group.get((x + dx * (n + 1), y + dy * (n + 1))) == gname:
            n += 1
        return n
    out = {}
    for (x, y), part in parts.items():
        kind = kind_of(part)
        gname = group[(x, y)]
        up, down = run(x, y, 0, -1, gname), run(x, y, 0, 1, gname)
        left, right = run(x, y, -1, 0, gname), run(x, y, 1, 0, gname)
        ny = max(-1.0, min(1.0, 1.3 * (up - down) / max(1, up + down)))
        nx = (left - right) / max(1, left + right)
        sky = max(0.0, -ny)
        below = max(0.0, min(1.0, 0.85 * ny - 0.55 * nx))
        recv = 0.14 + 0.86 * below ** 0.8
        rim = (x, y - 1) not in parts
        if kind in HEAD_SHADE:
            ramp, base, rc = HEAD_SHADE[kind]
            if kind in ('horn', 'hornridge') and parts.get((x, y + 1)) not in ('horn', 'hornridge', 'hornbase'):
                base, rc = base + 1.6, 0.9               # a horn's underside, lit from below
            if rim and kind in ('crown', 'ear', 'horn', 'hornridge'):
                base += 0.8                              # starlight on its top edge
            out[(x, y)] = M(ramp, base, rc)
        elif kind in ('body', 'neck', 'leg', 'thigh', 'tail'):
            base = 4.6 + 2.6 * sky - 0.4 * max(0.0, ny)
            if kind in ('body', 'thigh') and ny > -0.3:
                base += 0.9 * (noise(x, y // 3, 17) - 0.5)                # the coat's long strands
            if rim:
                base += 1.2
            out[(x, y)] = M('yotg_coat', base, recv)
        elif kind == 'farleg':
            out[(x, y)] = M('yotg_coat', 2.4 + (0.6 if nx < 0 else 0), 0.4)
        elif kind in ('skirt', 'ruff', 'beard'):
            strand = 1.0 * (noise(x, y // 2, 19) - 0.4)
            tip = (x, y + 1) not in parts or group.get((x, y + 1)) not in ('hair', 'beard')
            base = 4.8 + strand + (1.0 if kind == 'beard' else 0) + (0.6 if tip else 0)
            out[(x, y)] = M('yotg_coat', base, 0.95 if tip else 0.75)
        elif kind == 'eye':
            out[(x, y)] = C('#140C10')
        elif kind == 'hoof':
            out[(x, y)] = M('ink', 2.6, 0.7)
    return out


# The pose per frame (a key of HEADS), following the near lantern up past its face, then
# turning back down to the next one; and the eye (0 open, 1 half shut, 2 shut), a slow blink
# as it turns back.
POSE = ['D', 'D', 'D', 'L', 'L', 'L', 'A', 'A', 'U', 'U', 'U', 'U', 'U', 'A', 'A', 'L', 'L', 'D', 'D', 'D']
BLINK = [0] * 14 + [1, 2, 2, 1] + [0] * 2


# ---- sky lanterns

# A paper sky lantern lit from inside, top to bottom: 0 its glowing bottom by the flame ..
# 4 its dim top; taller than wide, the open bottom brightest.
SKY_LANTERN = {
    'L': ['.343.', '33233', '32123', '32123', '21012', '.000.'],
    'M': ['343', '323', '212', '101'],
    'S': ['33', '21', '10'],
    'XS': ['2', '0'],
    'dot': ['1'],
}
# Each size's halo: how far it reaches past the paper (px) and how strong it is next to it.
HALO = {'L': (1.6, 0.38), 'M': (1.2, 0.28), 'S': (1.0, 0.2), 'XS': (1.0, 0.13), 'dot': (0.0, 0.0)}


def colour_at(v, x, y, k):
    """What a version shows at (x, y) in frame k under its moving things: the scene, else the
    backdrop."""
    p = v.base.get(x, y) or v.back.get(x, y)
    return v.colour(p, x, y, k) if p else lk.SKY_TOP[0][1]


def sky_lantern(v, k, cx, cy, size, red=False, alpha=1.0):
    """A sky lantern centred near (cx, cy) in frame k as {(x, y): colour}: gold paper (or red,
    LANTERN's colours) lit from inside, with a round halo mixed into what is behind it.
    alpha: how much of it shows (it fades into the distance)."""
    rows = SKY_LANTERN[size]
    w, h = len(rows[0]), len(rows)
    x0, y0 = int(math.floor(cx - w / 2 + 0.5)), int(math.floor(cy - h / 2 + 0.5))
    pal = lk.LANTERN if red else lk.WINDOW
    body = {}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch.isdigit():
                body[(x0 + i, y0 + j)] = pal[int(ch)]
    reach, strength = HALO[size]
    hc = HALO_RED if red else HALO_GOLD
    out = {}
    if reach > 0:
        r = int(math.ceil(reach))
        for y in range(y0 - r, y0 + h + r):
            for x in range(x0 - r, x0 + w + r):
                if (x, y) in body or not (0 <= x < N and 0 <= y < N):
                    continue
                d = min(math.hypot(x - a, y - b) for (a, b) in body)
                if d <= reach:
                    a = strength * (1 - (d - 1) / reach) * alpha
                    out[(x, y)] = mix(colour_at(v, x, y, k), hc, max(0.0, a))
    for (x, y), c in body.items():
        if 0 <= x < N and 0 <= y < N:
            out[(x, y)] = c if alpha >= 0.999 else mix(colour_at(v, x, y, k), c, alpha)
    return out


class Stream:
    """Lanterns rising along a path, one a loop apart: lantern i in frame k is s = i + k/n +
    offset loops along it, so when the loop comes round each has taken the place of the one
    ahead and every loop is seamless. at(s) -> (x, y, size, red, alpha), or None where none
    shows. For that, every lantern in a stream must look the same at the same s: lanterns of
    another colour go in a stream of their own, offset along the same path."""

    def __init__(self, at, length, offset=0.0, behind=None):
        self.at, self.length, self.offset, self.behind = at, length, offset, behind

    def specs(self, n):
        """[[(x, y, size, red, alpha)] per frame]."""
        out = []
        for k in range(n):
            f = []
            for i in range(-1, int(math.ceil(self.length)) + 1):
                s = i + k / n + self.offset
                if s < self.length:
                    spec = self.at(s)
                    if spec is not None and spec[4] > 0.02:
                        f.append(spec)
            out.append(f)
        return out

    def frames(self, v, n):
        out = []
        for k, specs in enumerate(self.specs(n)):
            f = {}
            for (x, y, size, red, alpha) in specs:
                for p, c in sky_lantern(v, k, x, y, size, red, alpha).items():
                    if self.behind is None or not self.behind(*p):
                        f.setdefault(p, c)
            out.append(f)
        return out


NEAR_TOP = 29.5      # on the face the near lantern is gone by this row, under the date


def near_at(v):
    """The near lantern: it rises from below the panel's edge just past the ledge's lip,
    22 px a loop, drifting left and growing smaller as it goes up and away; red paper."""
    def at(s):
        y = 65.4 - 22.0 * s
        x = 26.8 - 2.4 * s + 0.5 * math.sin(2 * math.pi * s)
        if v.art:
            size = 'L' if y > 37 else 'M' if y > 25 else 'S' if y > 14 else 'XS' if y > 5 else 'dot'
            alpha = max(0.0, min(1.0, (y + 2.0) / 6.0))
        else:
            # it drifts away fast once past the goat: smaller, then a point, then gone
            size = 'L' if y > 38 else 'M' if y > 34.5 else 'S' if y > 32.5 else 'XS' if y > 31 else 'dot'
            alpha = max(0.0, min(1.0, (y - NEAR_TOP) / 2.5))
        return (x, y, size, True, alpha)
    return at


def far_at(v, x0, y0, x1, y1, lean, length, red=False, seed=0.0):
    """A far stream rising from the village at (x0, y0) toward (x1, y1) over `length` loops:
    small lanterns, slow, smaller as they climb, gold paper (or red). On the face one in the
    clock's columns fades out under the date."""
    def at(s):
        t = s / length
        y = y0 + (y1 - y0) * t
        x = x0 + (x1 - x0) * t + lean * math.sin(math.pi * t) + 0.6 * math.sin(2 * math.pi * (s / 2.0 + seed))
        size = 'S' if t < 0.25 else 'XS' if t < 0.6 else 'dot'
        alpha = min(1.0, t / 0.06)
        if not v.art and 9.5 < x < 54.5:
            alpha *= max(0.0, min(1.0, (y - 30.0) / 5.0))
        return (x, y, size, red, alpha)
    return at


# ---- the land

def smooth1(x, k=0, scale=8.0):
    """1-D value noise in 0..1, smooth along x."""
    x0 = math.floor(x / scale)
    t = x / scale - x0
    t = t * t * (3 - 2 * t)
    a, b = noise(x0, 0, k), noise(x0 + 1, 0, k)
    return a + (b - a) * t


# The far range: (summit x, summit y, slope to the left, slope to the right, snow depth).
PEAKS = [(9, 28.5, 1.1, 0.95, 8.0), (2, 32.5, 0.8, 0.9, 5.0), (15, 32.0, 1.0, 0.8, 5.5),
         (26, 35.5, 0.95, 0.8, 4.0), (21, 37.5, 0.8, 0.8, 2.5), (35, 41.0, 0.6, 0.5, 1.5),
         (47, 41.8, 0.5, 0.42, 1.6), (59, 40.4, 0.48, 0.5, 2.0)]


def far_peak(x):
    """The skyline of the far range at column x, and the peak it belongs to."""
    best = None
    for pk in PEAKS:
        px, py, sl, sr, _ = pk
        y = py + ((px - x) * sl if x < px else (x - px) * sr)
        y += 1.1 * (smooth1(x, 3 + px, 2.5) - 0.5) * min(1.0, abs(x - px) / 3.0)
        if best is None or y < best[0]:
            best = (y, pk)
    return best


def paint_far_range(v):
    """Snowy peaks far off, faint in the starlight: each a lit face and a shaded one parted by
    its ridge, snow down from the summit to a ragged line, dark rock below."""
    for x in range(N):
        top, (px, py, sl, sr, snow) = far_peak(x)
        for y in range(int(math.ceil(top)), N):
            d = y - py
            ridge = px + 0.38 * d + 1.2 * (smooth1(y, 40 + px, 3.0) - 0.5)
            lit = x < ridge
            snowline = snow + 2.2 * (smooth1(x, 11 + px, 2.0) - 0.5) + (0.8 if lit else 0)
            if d < snowline:
                c = '#424478' if lit else '#2C2E56'
                if y - top < 1:
                    c = '#52548A' if lit else '#383A66'
                # a gully of rock in the snow
                if smooth1(x * 2 + y, 7 + px, 1.6) > 0.82 and y - top > 1:
                    c = mix(c, '#24224A', 0.6)
            else:
                c = '#252349' if lit else '#1C1A3C'
            haze = max(0.0, min(1.0, (y - HORIZON + 4) / 8.0))
            c = mix(c, '#1A1838', 0.55 * haze)
            lk.put(v, x, y, C(c))


VILLAGE = [  # (x, row of its eaves, width, wall height, windows lit: x offsets)
    (2, 55, 6, 3, [1, 4]), (9, 53, 5, 3, [2]), (15, 55, 6, 3, [1, 4]), (5, 59, 6, 3, [2, 4]),
    (12, 60, 6, 2, [1, 4]), (19, 59, 4, 3, [1]),
]


VILLAGE_LANTERNS = [(2, 55), (7, 55), (9, 53), (13, 53), (15, 55), (20, 55), (12, 60), (17, 60), (22, 59)]


def village_windows():
    return [(x0 + wx, y0 + 1) for (x0, y0, w, h, wins) in VILLAGE for wx in wins]


def hill_top(x):
    """The valley's far side under the range, falling to the valley floor."""
    return 46.0 + 0.12 * x + 1.6 * (smooth1(x, 21, 5.0) - 0.5) + (0.8 if (x * 7) % 3 == 0 else 0)


def paint_valley(v):
    """The valley far below: dark wooded slopes, the village's glow on them, its houses."""
    wins = village_windows()
    for x in range(N):
        top = hill_top(x)
        for y in range(int(math.ceil(top)), N):
            d = y - top
            c = mix('#17152F', '#100E22', min(1.0, d / 12.0))
            if d > 0.5 and noise(x, y, 31) > 0.8:
                c = mix(c, '#0C0A1C', 0.5)          # a darker tree
            g = sum(math.exp(-math.hypot(x - wx, (y - wy) * 1.3) / 2.6) for (wx, wy) in wins)
            c = mix(c, '#6A3A18', min(0.55, 0.3 * g))
            lk.put(v, x, y, C(c))
    for (x0, y0, w, h, ws) in VILLAGE:
        for i in range(-1, w + 1):
            lk.put(v, x0 + i, y0 - 1, C('#2A2436' if 0 <= i < w else '#1E1A2A'))
        for i in range(1, w - 1):
            lk.put(v, x0 + i, y0 - 2, C('#221E30'))
        for i in range(w):
            for j in range(h):
                lk.put(v, x0 + i, y0 + j, C('#3A2A26' if j == 0 else '#2C2020'))
        for wx in ws:
            lk.put(v, x0 + wx, y0 + 1, C(lk.WINDOW[1]))
            lk.put(v, x0 + wx, y0 + 1 + 1, C(lk.WINDOW[4])) if h > 2 else None
    # red lanterns hung at the eaves for the New Year: the kit's smallest, still at this distance
    for (x, y) in VILLAGE_LANTERNS:
        for p, c in lk.lantern(x, y, 'dot').items():
            lk.put(v, p[0], p[1], C(c))


def ledge_top(x):
    """The ledge's top edge at column x: level under the goat, a boulder under its raised
    foreleg, its lip falling away at the left (99: no rock)."""
    if x < GX - 3:
        return 99
    if x < GX + 1:
        return LEDGE_Y + 1 + (GX + 1 - x) * 1.8
    if GX + 7 <= x <= GX + 13:
        return GY + 27 + (1 if x in (GX + 7, GX + 13) else 0)
    return LEDGE_Y + (1 if noise(x, 2, 9) > 0.8 else 0) + (1 if x < GX + 4 else 0)


def paint_ledge(v):
    """The rock ledge: its top edge lit from below-left, its face cracked in blocks."""
    for x in range(GX - 3, N):
        top = ledge_top(x)
        if top > N:
            continue
        t0 = int(math.ceil(top))
        for y in range(t0, N):
            d = y - t0
            block = int((x + 2 * (y // 3)) / 5)
            base = 3.0 + 0.7 * (noise(block, y // 3, 6) - 0.5) - 0.1 * d
            crack = (x + 2 * (y // 3)) % 5 == 0 or (y % 3 == 0 and noise(block, y, 2) > 0.5)
            if d == 0:
                base, recv = 4.0, 0.7
            elif d == 1:
                base, recv = 3.0, 0.4
            else:
                recv = 0.18
                if crack:
                    base -= 1.5
            lk.put(v, x, y, M('yotg_rock', base, recv))
    # the boulder under the raised foreleg, rounded, lit on its top
    for x in range(GX + 7, GX + 14):
        y = int(math.ceil(ledge_top(x)))
        lk.put(v, x, y, M('yotg_rock', 6.0 if x < GX + 11 else 5.0, 1.0))


# ---- lights

def near_lights(v, n):
    """The near lantern's light, moving with it (one light per lantern in its stream),
    strong while it is close to the goat and fading as it drifts away."""
    at = near_at(v)
    lights = []
    for i in range(-1, 4):
        xs, ys, st = [], [], []
        for k in range(n):
            s = i + k / n
            x, y, size, red, alpha = at(s)
            xs.append(x)
            ys.append(y)
            # it comes up from below the panel's edge, and fades as it drifts away
            st.append(max(0.0, min(1.0, (y - 26.0) / 10.0, (72.0 - y) / 12.0)) * alpha)
        lights.append(lk.Light(xs, ys, 22.0, 8.0, fl=(lambda st: (lambda k: st[k]))(st), tint=1.1,
                               colour=GLOW_TINT))
    return lights


UP_MAX = 8.0        # ramp steps the light from below adds at the goat's hooves


def uplight(v):
    """The village and the lanterns below light the goat and the ledge warm from underneath:
    nothing at the goat's back, rising to UP_MAX at its hooves and on the rock (a pixel takes
    it as squarely as it faces down and toward the valley). It does not change, so it is in
    the still picture."""
    def f(x, y, k):
        if x < GX - 4:
            return 0.0
        t = max(0.0, min(1.0, (y - (GY + 4)) / 21.0))
        return UP_MAX * t ** 0.8

    def g(x, y, k):
        return 0.35 * f(x, y, k) / UP_MAX
    v.lights.append(f)
    v.tints.append((g, GLOW_TINT))


# ---- the picture

def luma(c):
    r, g, b = lk.rgb(c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def steady(frames):
    """frames ({(x, y): colour} each, a loop) with every one-frame flash taken out: where a
    pixel is brighter (or darker) in one frame than in both frames beside it, it keeps the
    nearer of their colours. A light rising and falling smoothly can cross into the next
    ramp step for just its brightest frame, which shows as a blink."""
    n = len(frames)
    out = [dict(f) for f in frames]
    for _ in range(3):
        changed = False
        for p in set().union(*out):
            for k in range(n):
                a, c, b = out[(k - 1) % n].get(p), out[k].get(p), out[(k + 1) % n].get(p)
                if a is None or b is None or c is None or c in (a, b):
                    continue
                la, lc, lb = luma(a), luma(c), luma(b)
                if (lc > la and lc > lb) or (lc < la and lc < lb):
                    out[k][p] = a if abs(la - lc) <= abs(lb - lc) else b
                    changed = True
        if not changed:
            break
    return out


def steady_light(v):
    """Have the version's light layer (the pixels the lanterns' light changes) steadied."""
    layers = v.layers

    def steadied():
        return [(name, role, steady(frames), *rest) if role == 'light' else (name, role, frames, *rest)
                for (name, role, frames, *rest) in layers()]
    v.layers = steadied


def goat_frames(v, n):
    """The goat, drawn each frame (its head turns, its beard and hair stir, it blinks) and lit
    by the lights in that frame."""
    leans = lk.gust(n, 7, 2.2, 1.0, period=8, decay=4.0, speed_ms=SPEED)
    frames = []
    for k in range(n):
        parts = goat_parts(POSE[k], leans[k], BLINK[k])
        f = {}
        for (x, y), m in goat_materials(parts).items():
            X, Y = GX + x, GY + y
            if 0 <= X < N and 0 <= Y < N and v.free(X, Y):
                f[(X, Y)] = v.colour(m, X, Y, k)
        frames.append(f)
    return frames


def lantern_frames(v, n, goat):
    """Every sky lantern, one moving layer: the near one, a long far stream up the left edge
    and a shorter one toward the middle; behind the ledge, a pixel clear of the goat, and on
    the face out of the clock's space."""
    top2 = 6 if v.art else 26
    streams = [Stream(near_at(v), 3.2 if v.art else 1.9),
               Stream(far_at(v, 12, 52, 4, -4, -3.0, 6), 6),
               Stream(far_at(v, 13, 53, 6, -4, -1.6, 6, red=True, seed=0.3), 6, offset=0.5),
               Stream(far_at(v, 18, 54, 27, top2, 2.0, 5, seed=0.35), 5),
               Stream(far_at(v, 19, 55, 25, top2, 3.2, 5, red=True, seed=0.6), 5, offset=0.5),
               # from a village beyond the ridge, up the right edge
               Stream(far_at(v, 61, 46, 58, -4, 1.2, 3, seed=0.2), 3, offset=0.3,
                      behind=lambda x, y: y >= far_peak(x)[0] - 0.5)]
    layers = [st.frames(v, n) for st in streams]
    rock = {(x, y) for x in range(N) for y in range(N) if y >= ledge_top(x)}
    out = []
    for k in range(n):
        f = {}
        for fr in layers:
            for p, c in fr[k].items():
                if p not in rock:
                    f.setdefault(p, c)
        out.append(f)
    out = lk.spaced(out, [goat])
    if not v.art:
        out = [{p: c for p, c in f.items() if not lk.near_calm(*p) or p[1] > 27} for f in out]
    return out


def paint(v):
    n = v.n
    lk.sky(v, lk.night_sky(horizon=HORIZON), stars=34 if v.art else 18, star_y=40, seed=27)
    paint_far_range(v)
    paint_valley(v)
    paint_ledge(v)
    uplight(v)
    for li in near_lights(v, n):
        li.apply(v)
    goat = goat_frames(v, n)
    v.anim('lanterns', lantern_frames(v, n, goat), lit=False)
    v.anim('goat', steady(goat), lit=False)
    steady_light(v)


# ---- how fast anything changes

def fastest_change(series, n, frame_ms, swing=10.0):
    """How fast a looping brightness series blinks: split at the middle of its range, the
    shortest run of frames it stays bright (or dark) before turning back, as (Hz of the
    blinking that run would make, frames in the run). (0, 0) when it changes by less than
    `swing` (luma 0..255) or never turns back."""
    lo, hi = min(series), max(series)
    if hi - lo < swing:
        return 0.0, 0
    mid = (lo + hi) / 2
    above = [val > mid for val in series]
    if all(above) or not any(above):
        return 0.0, 0
    # runs round the loop, starting just after a change so none is split at the seam
    start = next(i for i in range(n) if above[i] != above[i - 1])
    runs, length = [], 0
    for i in range(n):
        j = (start + i) % n
        if i and above[j] != above[(j - 1) % n]:
            runs.append(length)
            length = 0
        length += 1
    runs.append(length)
    w = min(runs)
    return 1000.0 / (2 * w * frame_ms), w


def motion_report(slug=SLUG):
    """Print how fast things change on the face and the art version: the fastest any pixel
    brightens and dims again where only the light changes (lanterns' light on the goat and
    the rock), on the goat (its head turns, its blink), and where lanterns pass."""
    import json
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'landscape'))
    from lib import render_frames
    for art, path in ((False, os.path.join(lk.DESIGNS, slug, 'scene.json')),
                      (True, os.path.join(lk.DESIGNS, slug, 'art', 'scene.json'))):
        sc = json.load(open(path))
        fr = render_frames(dict(sc, device_text=[]))
        n = len(fr)
        v = lk.Version(art, FRAMES)
        paint(v)
        moving = {}
        for name, frames, role in v.anims:
            for f in frames:
                for p in f:
                    moving.setdefault(p, name)
        best = {}
        for y in range(N):
            for x in range(N):
                series = [0.2126 * f[y, x, 0] + 0.7152 * f[y, x, 1] + 0.0722 * f[y, x, 2] for f in fr]
                hz, gap = fastest_change(series, n, SPEED)
                where = moving.get((x, y), 'light')
                if hz > best.get(where, (0, 0, None))[0]:
                    best[where] = (hz, gap, (x, y))
        line = ', '.join(f'{w} {hz:.2f} Hz ({gap} frame run at {p})' for w, (hz, gap, p) in sorted(best.items()))
        print(f"{'art' if art else 'face'} fastest up-and-down: {line or 'none'}")


HERE = os.path.dirname(os.path.abspath(__file__))


# ---- looking at it without a build

def compose(v):
    """Every frame of a painted version as an RGB image, composed in Python."""
    from PIL import Image
    layers = v.layers()
    ims = []
    for k in range(v.n):
        im = Image.new('RGB', (N, N), lk.rgb(lk.SKY_TOP[0][1]))
        for layer in layers:
            for (x, y), c in layer[2][k].items():
                im.putpixel((x, y), lk.rgb(c))
        ims.append(im)
    return ims


def sheet(ims, path, scale=8, crop=None):
    from PIL import Image
    if crop:
        ims = [im.crop(crop) for im in ims]
    w, h = ims[0].size
    out = Image.new('RGB', (len(ims) * (w * scale + 8) - 8, h * scale), (40, 40, 40))
    for i, im in enumerate(ims):
        out.paste(im.resize((w * scale, h * scale), Image.NEAREST), (i * (w * scale + 8), 0))
    out.save(path)
    return path


def quick(frames_wanted=(0, 5, 10, 14, 17), crop=None, scale=8):
    """Both versions' chosen frames at 8x, composed in Python: quick-face.png and
    quick-art.png (and with a crop box, quick-crop.png of the face) in the design's folder."""
    out_dir = os.path.join(lk.DESIGNS, SLUG)
    os.makedirs(out_dir, exist_ok=True)
    for art in (False, True):
        v = lk.Version(art, FRAMES)
        paint(v)
        ims = compose(v)
        name = 'quick-art.png' if art else 'quick-face.png'
        print(sheet([ims[k] for k in frames_wanted], os.path.join(out_dir, name), scale))
        if crop and not art:
            print(sheet([ims[k] for k in frames_wanted], os.path.join(out_dir, 'quick-crop.png'), 12, crop))


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] in ('quick', 'crop'):
        fr = tuple(int(a) for a in sys.argv[2:]) or (0, 5, 10, 14, 17)
        quick(fr, crop=(GX - 6, GY - 2, N, N) if sys.argv[1] == 'crop' else None)
    else:
        lk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
        motion_report()
