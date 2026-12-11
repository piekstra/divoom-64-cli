"""top-down-racer: Top-Down Racer, a racing game of our own seen from above. A circuit under
floodlights at night: a straight along the top with the chequered line across it, a hairpin at the
right, a chicane, a short straight along the foot, a run of esses and a long last bend back onto the
straight, red and white kerbs at the corners, two floodlights on masts at the top corners and round
trees in the grass. Two tiny cars race round it, a lap a loop: a yellow one, the player's, and a cyan
one. The yellow crosses the line first beside the waving chequered flag; the cyan closes on it down
the straight and dives up the inside in the hairpin, both sliding tail out, and leads through the
chicane and the esses; in the last bend the yellow slides up the inside, takes the lead back and is
first over the line again. Sliding, the cars throw puffs of smoke and lay dark tyre marks, which fade
until the cars come round again. On the face the grass fades into the dark above. The art version
has the score line along the top and a grandstand facing the straight, whose crowd jumps up and
whose cameras flash as the cars cross the line."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import games_kit as gk  # noqa: E402
import paint_kit  # noqa: E402
from games_kit import M, C, N, mix, clip, glow  # noqa: E402

SLUG = 'top-down-racer'
FRAMES = 20
SPEED = 140
META = {"title": "Top-Down Racer", "category": "creative",
        "description": "Two tiny cars drift round a twisting night circuit, trading the lead and leaving tyre "
                       "marks, as the chequered flag waves at the line. #racing #retro #pixelart"}

INK = '#05050C'
TAU = 2 * math.pi


def clamp(v, lo=-1.0, hi=1.0):
    """v kept between lo and hi."""
    return max(lo, min(hi, v))


def finer(colours, between=3):
    """A ramp with colours mixed in between its own, so a wide soft light shows no bands."""
    out = []
    for a, b in zip(colours, colours[1:]):
        out += [mix(a, b, i / (between + 1)) for i in range(between + 1)]
    return out + [colours[-1]]


paint_kit.register_ramps({
    # the track's asphalt at night, shadow .. full light
    'tarmac': ['#0A0B12', '#12141E', '#1A1D2A', '#232737', '#2D3245', '#383E54', '#454C64', '#545C76', '#666F8A',
               '#7C86A2'],
    # the grass round it, from the dark (37 steps: four to a step of light)
    'turf': finer(['#05050C', '#050C0B', '#071510', '#0A1F16', '#0E2A1C', '#123623', '#17432A', '#1D5032', '#245E3A',
                   '#2C6C43']),
})
TURF = 4.0                                    # turf steps to a step of light


# ---- the circuit: straights and bends, and every pixel's place beside it

def turtle(start, heading, segs, step=0.25):
    """The points `step` apart along a path of ('line', length) and ('arc', radius, degrees: + turns
    right), from `start` facing `heading` degrees; for each, the curvature of its bend (0 on a
    straight, + turning right) and where it is: (which segment, how far along it, 0..1)."""
    x, y = start
    a = math.radians(heading)
    pts, bends, where = [], [], []
    for i, seg in enumerate(segs):
        if seg[0] == 'line':
            n = max(1, int(round(seg[1] / step)))
            for j in range(n):
                pts.append((x, y))
                bends.append(0.0)
                where.append((i, j / n))
                x, y = x + step * math.cos(a), y + step * math.sin(a)
        else:
            _, r, deg = seg
            n = int(round(abs(math.radians(deg)) * r / step))
            da = math.radians(deg) / n
            for j in range(n):
                pts.append((x, y))
                bends.append(math.copysign(1 / r, deg))
                where.append((i, j / n))
                x, y = x + step * math.cos(a + da / 2), y + step * math.sin(a + da / 2)
                a += da
    return pts, bends, where, (x, y)


def closed(start, segs, fix_x, fix_y):
    """turtle() from `start` facing east, with straights fix_x (running west) and fix_y (running north)
    lengthened or shortened so the path closes on itself."""
    segs = list(segs)
    for _ in range(3):
        end = turtle(start, 0, segs)[3]
        dx, dy = end[0] - start[0], end[1] - start[1]
        segs[fix_x] = ('line', segs[fix_x][1] + dx)
        segs[fix_y] = ('line', segs[fix_y][1] + dy)
    return segs, turtle(start, 0, segs)[:3]


# the lap, clockwise from where the straight along the top begins: the hairpin at the right, a chicane,
# the straight along the foot, the esses and the last bend. Segments 6 and 8 are fitted so it closes.
LAP = ((15, 31), [('line', 33), ('arc', 7.5, 180), ('line', 2), ('arc', 5, -70), ('line', 3), ('arc', 5, 70),
                  ('line', 10), ('arc', 5, 90), ('line', 2.5), ('arc', 5, -90), ('line', 4), ('arc', 5, 90),
                  ('arc', 7, 90)], 6, 8)
LINE_AT = 17                                  # the start and finish line, px along the top straight


class Circuit:
    """The lap as points STEP px apart from the line, with each one's heading and (smoothed) curvature,
    and for every pixel of the panel its nearest point and how far right of the line it is."""
    HW = 3.5                                   # half the asphalt's width
    STEP = 0.25

    def __init__(self):
        start, segs, fx, fy = LAP
        self.segs, (pts, bends, where) = closed(start, segs, fx, fy)
        i0 = int(round(LINE_AT / self.STEP))
        self.pts, self.bends, self.where = pts[i0:] + pts[:i0], bends[i0:] + bends[:i0], where[i0:] + where[:i0]
        self.n = len(self.pts)
        self.L = self.n * self.STEP
        P = np.array(self.pts)
        d = np.roll(P, -1, axis=0) - np.roll(P, 1, axis=0)
        self.ang = np.arctan2(d[:, 1], d[:, 0])
        w = 12
        b = np.array(self.bends)
        self.kappa = np.convolve(np.concatenate([b[-w:], b, b[:w]]), np.ones(2 * w + 1) / (2 * w + 1), mode='valid')
        # each pixel: the nearest point of the line, and how far right of it it is (as the cars go)
        ys, xs = np.mgrid[0:N, 0:N]
        G = np.stack([xs.ravel(), ys.ravel()], 1).astype(float)
        best = np.full(len(G), 1e9)
        idx = np.zeros(len(G), int)
        for c0 in range(0, self.n, 256):
            dd = ((G[:, None, :] - P[None, c0:c0 + 256, :]) ** 2).sum(-1)
            j = dd.argmin(1)
            v = dd[np.arange(len(G)), j]
            better = v < best
            best[better] = v[better]
            idx[better] = j[better] + c0
        nx, ny = -np.sin(self.ang[idx]), np.cos(self.ang[idx])
        off = (G[:, 0] - P[idx, 0]) * nx + (G[:, 1] - P[idx, 1]) * ny
        self.near = {(int(x), int(y)): (int(i), float(o)) for (x, y), i, o in zip(G, idx, off)}

    def index(self, s):
        return int(round(s / self.STEP)) % self.n

    def place(self, s, side=0.0):
        """The point `side` px right of the line, s px along the lap, and the line's heading there."""
        f = (s / self.STEP) % self.n
        i = int(f)
        t = f - i
        (x0, y0), (x1, y1) = self.pts[i], self.pts[(i + 1) % self.n]
        a = float(self.ang[i])
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        return x - side * math.sin(a), y + side * math.cos(a), a

    def bend(self, s):
        return float(self.kappa[self.index(s)])

    def on_track(self, x, y):
        got = self.near.get((x, y))
        return got is not None and abs(got[1]) <= self.HW


# ---- the race: where each car is, 8 times a frame

class Race:
    """Two cars, yellow (the player) and cyan, each one lap a loop, slow in the bends. The cyan one
    dives inside the yellow in the hairpin at the right and leads through the chicane and the esses;
    the yellow takes it back on the inside of the last bend and crosses the line first. Between the
    swaps they run LEAD px apart; at a swap the one going past is on the inside."""
    SUB = 8
    LEAD = 14.0                               # px between them, nose to tail
    SWAPS = ((28.0, 'cyan'), (98.0, 'yellow'))   # where each overtakes, px along the lap

    def __init__(self, ct):
        self.ct = ct
        dt = [1.0 + 5.0 * abs(ct.kappa[i]) for i in range(ct.n)]
        t = np.concatenate([[0.0], np.cumsum(dt)])
        self.t_of = t / t[-1] * FRAMES
        self.swaps = [float(self.t_of[ct.index(s)]) for s, _ in self.SWAPS]
        self.cars = {name: [self.state(name, k / self.SUB) for k in range(FRAMES * self.SUB)]
                     for name in ('yellow', 'cyan')}

    def s_at(self, t):
        t = t % FRAMES
        i = min(int(np.searchsorted(self.t_of, t, side='right')) - 1, self.ct.n - 1)
        f = (t - self.t_of[i]) / (self.t_of[i + 1] - self.t_of[i])
        return (i + f) * self.ct.STEP

    def gap(self, t):
        """How far the yellow car leads the cyan, px (below 0: the cyan leads)."""
        a, b = self.swaps
        mid = (a + b) / 2
        c = math.cos(TAU * (t - mid) / FRAMES) - math.cos(TAU * (a - mid) / FRAMES)
        return -self.LEAD * clamp(2.2 * c)

    def state(self, name, t):
        """(x, y, heading, drift) at time t."""
        ct = self.ct
        g = self.gap(t)
        s = self.s_at(t) + (g if name == 'yellow' else -g) / 2
        line = 1.6 * clamp(ct.bend(s + 2) / 0.12)
        close = clamp((11 - abs(g)) / 5, 0, 1)
        near = min(range(2), key=lambda i: abs((t - self.swaps[i] + FRAMES / 2) % FRAMES - FRAMES / 2))
        inner = self.SWAPS[near][1]
        side = line * (1 - close) + close * (3.0 if name == inner else -2.6)
        x, y, a = ct.place(s, side)
        drift = 0.8 * clamp(ct.bend(s - 1.5) / 0.11)
        return x, y, a + drift, drift


# ---- the cars: 16 headings from three drawn ones

N0 = ['.YrY.',
      'KrrrK',
      'rdddr',
      'rlllr',
      'rrrrr',
      'KrrrK',
      '.rrr.']
N22 = ['...YrY.',
       '..Krrrr',
       '.rdddrK',
       '.rlllr.',
       'Krrrrr.',
       'rrrrK..',
       '.rrr...']
N45 = ['....Yr.',
       '..rrrrr',
       '.rrddrY',
       'KrlldrK',
       'rrrlrr.',
       'rrrrr..',
       '.rr....']


def _cells(rows):
    h, w = len(rows), len(rows[0])
    return {(x - (w - 1) // 2, y - (h - 1) // 2): ch for y, row in enumerate(rows) for x, ch in enumerate(row)
            if ch != '.'}


def _headings():
    base = [_cells(N0), _cells(N22), _cells(N45)]
    base.append({(-y, -x): ch for (x, y), ch in base[1].items()})      # mirrored across the diagonal
    out = list(base)
    for _ in range(3):
        out += [{(-y, x): ch for (x, y), ch in c.items()} for c in out[-4:]]
    return out


HEADINGS = _headings()
BODY = {'yellow': ('#FFFAD0', '#FFD232'), 'cyan': ('#D0FCFF', '#22C4F4')}     # the roof in the light, the body
FIXED = {'Y': '#FFF6C8', 'K': '#141224', 'd': '#1C2448'}


def car(name, x, y, a):
    """A car's pixels, its middle at (x, y), facing a (radians, screen)."""
    h = int(round((math.degrees(a) + 90) / 22.5)) % 16
    lit, body = BODY[name]
    cx, cy = int(round(x)), int(round(y))
    return {(cx + i, cy + j): {'l': lit, 'r': body}.get(ch) or FIXED[ch]
            for (i, j), ch in HEADINGS[h].items()}


def ahead(a):
    return math.cos(a), math.sin(a)


def wheels(x, y, a):
    """Where the rear wheels are."""
    fx, fy = ahead(a)
    return [(x - 2.4 * fx - s * 2.0 * fy, y - 2.4 * fy + s * 2.0 * fx) for s in (-1, 1)]


# ---- the still picture

def paint_ground(v):
    """The grass; on the face it fades into the dark above the track."""
    for y in range(N):
        for x in range(N):
            fade = 1.0 if v.art else max(0.0, min(1.0, (y - 21) / 11))
            v.back.put(x, y, M('turf', 2 + 16 * fade, TURF * fade) if fade > 0 else C(gk.stops_colour(gk.DARK, y)))


KERB_R, KERB_W, EDGE = '#F4324A', '#F6F8FF', '#9AA2C0'


def kerbed(ct, i, off):
    """Is the edge beside point i, on the side `off` is, a kerb? Inside a bend round its apex, and
    outside it from halfway round to a little past its end."""
    seg, f = ct.where[i]
    kind = ct.segs[seg]
    if kind[0] == 'arc':
        inside = off * kind[2] > 0
        return 0.2 <= f <= 0.8 if inside else f >= 0.45
    before = ct.segs[seg - 1]
    return before[0] == 'arc' and f * kind[1] < 3 and off * before[2] < 0


def paint_track(v, ct):
    """The asphalt, the chequered line, white edges and kerbs."""
    for (x, y), (i, off) in ct.near.items():
        if not v.free(x, y):
            continue
        a = abs(off)
        s = (i * ct.STEP) % ct.L
        kerb = kerbed(ct, i, off)
        if a <= ct.HW:
            if s < 2:
                gk.put(v, x, y, C('#F6F8FF' if (int(math.floor(off + 10)) + int(s)) % 2 else '#16142C'))
            else:
                gk.put(v, x, y, M('tarmac', 4.0, 1.0))
        elif a <= ct.HW + (2.0 if kerb else 1.0):
            gk.put(v, x, y, C((KERB_R if int(s / 2) % 2 else KERB_W) if kerb else EDGE))


MAST = ['.sss.', 'sYYYs', 'sYwYs', '.sss.', '..S..']


TREES = ((7, 57, 3.6), (56, 57, 3.6), (62, 50, 2.4))
LEAF = ('#4A9A5C', '#2A6A40', '#18452A', '#0C2618')        # lit, body, shade, edge


def paint_trees(v):
    """Round trees seen from above beside the track, lit from above and casting a shadow down and right."""
    for cx, cy, r in TREES:
        for y in range(int(cy - r) - 1, int(cy + r) + 4):
            for x in range(int(cx - r) - 1, int(cx + r) + 4):
                if math.hypot(x - cx - 1.5, y - cy - 1.5) <= r + 0.3 and v.free(x, y):
                    gk.put(v, x, y, C(SHADOW))
        for y in range(int(cy - r) - 1, int(cy + r) + 2):
            for x in range(int(cx - r) - 1, int(cx + r) + 2):
                d = math.hypot(x - cx, y - cy)
                if d > r + 0.3:
                    continue
                lit = -(x - cx) * 0.5 - (y - cy) * 0.85
                tone = 3 if d > r - 0.7 and lit < 0.5 else 0 if lit > r * 0.45 else 1 if lit > -r * 0.35 else 2
                gk.put(v, x, y, C(LEAF[tone]))


def paint_masts(v, masts):
    """A floodlight's lamps on its mast, seen from above."""
    for x0, y0 in masts:
        gk.art_rows(v, x0 - 2, y0 - 2, MAST, {'s': C('#7480A8'), 'S': C('#383E5E'), 'Y': C('#FFF8B0'),
                                              'w': C('#FFFFFF')})


# ---- the art version's grandstand along the straight, and the score line

SKIN = ('#FFDDB8', '#F2C9A0', '#C68E5E', '#8D5A3B')
SHIRTS = ('#FFD232', '#22C4F4', '#F4324A', '#F6F8FF', '#9A4CF4', '#FF9024', '#1EB84C', '#FF3CB4')
STAND_X = (10, 53)
TIERS = (12, 15, 18)                           # the rows of heads, back to front


def fan(i, row):
    """Spectator i of a tier: their skin and shirt, and a number that says when they jump."""
    h = (i * 7 + row * 13) % 17
    return SKIN[h % 4], SHIRTS[(i * 3 + row * 5 + h) % len(SHIRTS)], h


def paint_stand(v):
    """The grandstand: a roof at the back, three tiers, a red and white wall at the front."""
    x0, x1 = STAND_X
    # the roof at the back, its front edge lit
    for x in range(x0 - 1, x1 + 2):
        for y in range(8, 11):
            gk.put(v, x, y, M('trim', (2, 3, 6)[y - 8], 0.5))
    # the tiers: a step under each row of fans
    for y in range(11, 21):
        for x in range(x0, x1 + 1):
            gk.put(v, x, y, M('trim', 2.4 if (y - 11) % 3 == 2 else 1.4, 0.5))
    for x in (x0 - 1, x1 + 1):
        for y in range(11, 22):
            gk.put(v, x, y, M('trim', 4, 0.5))
    # the wall at the front
    for x in range(x0 - 1, x1 + 2):
        gk.put(v, x, 21, C('#F6F8FF'))
        gk.put(v, x, 22, C('#F4324A' if (x // 2) % 2 else '#F6F8FF'))
        gk.put(v, x, 23, M('trim', 1, 0.5))


CHEER = (0, 1, 2)                              # the frames the crowd is up: the leader crosses the line


def crowd(k):
    """The fans in the stand: n frames of {(x, y): colour}. As the cars cross the line they jump up,
    and cameras flash."""
    x0, x1 = STAND_X
    d = {}
    for row, y in enumerate(TIERS):
        for i, x in enumerate(range(x0 + 1 + row % 2, x1, 2)):
            skin, shirt, h = fan(i, row)
            up = k in CHEER and (h + k) % 3 != 0
            d[(x, y - up)] = skin
            d[(x, y + 1 - up)] = shirt
            if up:
                d[(x, y + 1)] = shirt
    for x, y, f in ((19, 11, 0), (37, 14, 1), (27, 17, 0), (46, 11, 2), (14, 17, 1)):
        if k == f:
            d[(x, y)] = '#FFFFFF'
    return d


CAR_ICON = ['YyY', 'yyy', 'KKK', 'yyy', 'oyo']


# ---- the flag at the line, waving

FLAG_W, FLAG_H, POLE = 9, 6, 9
FLAG_AT = (29, 46)
SHADOW = '#06120C'


def flag(k, x0, y0):
    """The chequered flag on its pole, the pole's foot at (x0, y0): the cloth ripples away from the pole."""
    px = {(x0 - 1, y0 + 1): SHADOW, (x0, y0 + 1): SHADOW, (x0 + 1, y0 + 1): SHADOW, (x0 + 1, y0): SHADOW}
    for j in range(POLE + 1):
        px[(x0, y0 - j)] = '#C2CCE8' if j < POLE else '#FFE23C'
    top = y0 - POLE
    for u in range(FLAG_W):
        ph = TAU * (k / 5 - u / 8)
        lift = (u / (FLAG_W - 1)) * 1.6 * math.sin(ph)
        slope = math.cos(ph)
        for j in range(FLAG_H):
            white = ((u // 2) + (j // 2)) % 2 == 0
            if white:
                c = '#FFFFFF' if slope > 0.4 else '#D8E0F4' if slope > -0.4 else '#98A2C4'
            else:
                c = '#3A3858' if slope > 0.4 else '#24223C' if slope > -0.4 else '#141224'
            px[(x0 + 1 + u, int(round(top + 1 + j + lift)))] = c
    return px


# ---- what moves

def tyre_marks(ct, race):
    """Where the rear wheels slide: {(x, y): [the times (frames) a wheel crosses it]}."""
    marks = {}
    for name, states in race.cars.items():
        for i, (x, y, a, drift) in enumerate(states):
            if abs(drift) > 0.6:
                wx, wy = wheels(x, y, a)[0 if drift > 0 else 1]
                p = (int(round(wx)), int(round(wy)))
                if ct.on_track(*p):
                    marks.setdefault(p, []).append(i / race.SUB)
    return marks


PUFFS = ([(0, 0), (1, 0), (0, 1), (1, 1)],
         [(0, -1), (-1, 0), (1, 0), (0, 1)])
PUFF = ('#C8CEE4', '#6E7898')


def smoke(race):
    """Puffs from the outer rear wheel of a car sliding hard, each left behind and fading over two
    frames: n frames of {(x, y): colour}."""
    out = [dict() for _ in range(FRAMES)]
    for states in race.cars.values():
        for k in range(FRAMES):
            x, y, a, drift = states[k * race.SUB]
            if abs(drift) < 0.65:
                continue
            wx, wy = wheels(x, y, a)[0 if drift > 0 else 1]
            fx, fy = ahead(a - drift)
            for age in range(2):
                cx, cy = int(round(wx - fx * (1.5 + age * 2))), int(round(wy - fy * (1.5 + age * 2)))
                f = out[(k + age) % FRAMES]
                for dx, dy in PUFFS[age]:
                    f.setdefault((cx + dx, cy + dy), PUFF[age])
    return out


def action(v, ct, race, marks):
    """Everything that moves, one layer: the tyre marks, the flag, the smoke, the cars and their
    shadows; in the art version the crowd and the score line too."""
    puffs = smoke(race)
    out = []
    for k in range(FRAMES):
        d = {}

        def behind(p):
            return d.get(p) or gk.under(v, *p, k)
        for p, ts in marks.items():
            age = min((k - t) % FRAMES for t in ts)
            if age < 15:
                d[p] = mix(behind(p), '#020206', 0.7 if age < 5 else 0.45 if age < 10 else 0.25)
        d.update(flag(k, *FLAG_AT))
        d.update(puffs[k])
        cars = sorted(((race.cars[name][k * race.SUB], name) for name in race.cars), key=lambda c: c[0][1])
        for (x, y, a, drift), name in cars:
            px = car(name, x, y, a)
            for (i, j) in px:
                p = (i + 1, j + 1)
                if p not in px:
                    d[p] = mix(behind(p), '#000008', 0.5)
            d.update(px)
        if v.art:
            d.update(crowd(k))
            # the score lights as the yellow takes the lead, and stays lit until it is over the line
            glad = (k - int(race.swaps[1])) % FRAMES <= (CHEER[-1] - int(race.swaps[1])) % FRAMES
            d.update(gk.hud(4250, lives=2, colours=('o', 'y' if glad else 'w'), life=CAR_ICON))
        out.append(clip(d, 0, 0 if v.art else 28, N - 1, N - 1))
    return out


def paint(v):
    ct = Circuit()
    race = Race(ct)
    gk.backdrop(v)
    masts = ((4, 27), (59, 27))
    for x0, y0 in masts:
        v.lights.append(glow(x0, y0 + 5, 26, 2.4))
    marks = tyre_marks(ct, race)
    paint_ground(v)
    paint_track(v, ct)
    paint_masts(v, masts)
    paint_trees(v)
    if v.art:
        paint_stand(v)
    v.anim('action', action(v, ct, race, marks), lit=False)


if __name__ == '__main__':
    gk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
