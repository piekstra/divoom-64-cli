"""new-year-countdown: midnight on New Year's Eve in a small town's square under snow.
An old brick clock tower stands over the square, its big lit dial counting the last
minutes; townhouses round the square have lit windows, garlands and strings of coloured
bulbs, and a decorated tree stands by the tower. A crowd in hats fills the bottom of the
picture, some with sparklers fizzing, their breath showing in the cold. The minute hand
ticks up to twelve; on the stroke the bells swing and the belfry flashes, the crowd's
arms go up, confetti flies, and fireworks bloom in gold, red, green and white, their
light colouring the snow, the tower and the people. Then the loop begins again before
midnight. On the face the tower stands below the clock and the fireworks burst beside
and below it; in the art version the tower rises into the clock's space with a copper
roof, and the fireworks fill the sky."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winter_kit as wk  # noqa: E402
import town_kit as tk  # noqa: E402
from winter_kit import M, C, N  # noqa: E402

SLUG = 'new-year-countdown'
FRAMES = 20
SPEED = 200
STROKE = 7            # the frame midnight strikes
META = {"title": "Countdown", "category": "holidays",
        "description": "The clock tower in a snowy town square strikes midnight and fireworks bloom over the "
                       "crowd as the new year begins. #newyear #fireworks #pixelart"}
SKY = wk.SKY_NIGHT
GROUND = 52           # the square's snow begins

# The lit clock dial: ivory glass lit from behind.
wk.RAMPS.setdefault('dial', ['#2A2014', '#41321E', '#5E4A2C', '#806640', '#A48656', '#C4A670', '#DEC48E',
                             '#F0DCAE', '#FCEECC', '#FFF8E6'])
HAND = '#160F0C'

# Fireworks: each colour bright .. dying, and the tint its light casts.
FIRE = {
    'gold': ['#FFF8E0', '#FFE07A', '#F2B040', '#B87828', '#6A4018'],
    'red': ['#FFE6DC', '#FF7A5C', '#E83C30', '#A0201E', '#581212'],
    'green': ['#EEFFE6', '#8CF27C', '#3EC852', '#1E8A34', '#0E4A1C'],
    'white': ['#FFFFFF', '#E4ECFF', '#AEC0EA', '#7080B0', '#3C4678'],
}
FIRE_TINT = {'gold': '#664410', 'red': '#681814', 'green': '#145218', 'white': '#3C4258'}


# ---- the clock tower


def geometry(v):
    """Where the tower's parts are in each version."""
    if v.art:
        return dict(x0=22, x1=42, top=13, belfry=(13, 19), cornice=20, c=(32, 30), r=8)
    return dict(x0=23, x1=41, top=26, belfry=(28, 33), cornice=34, c=(32, 42), r=7)


def tower(v, n):
    """The clock tower: brick with stone quoins and string courses, a belfry with two arched
    openings, a snowy cornice, the big dial lit from behind with its hour marks, a garland
    under it; on the face a crenellated parapet tops it, in the art version a copper spire,
    and a tall lit window below the dial. Returns its Lights and the bell openings."""
    g = geometry(v)
    x0, x1, (cx, cy), r = g['x0'], g['x1'], g['c'], g['r']
    pl = v.base
    b0, b1 = g['belfry']
    for y in range(g['top'], N):
        for x in range(x0 + 1, x1):
            if not v.free(x, y):
                continue
            quoin = x in (x0 + 1, x1 - 1) and (y // 2) % 2 == 0
            shade = 0.9 if x < cx - 4 else (-0.7 if x > cx + 5 else 0.0)
            if quoin:
                pl.put(x, y, M('stone', 5.6 + shade, 0.7))
            elif y % 4 == 0 and y > g['cornice']:
                pl.put(x, y, M('brick', 2.4 + shade, 0.7))
            else:
                pl.put(x, y, M('brick', 3.6 + shade + 0.6 * wk.noise(x // 2, y, 3), 0.7))
    # the belfry: two arched openings, dark inside (the bells hang there)
    openings = []
    for ox in (cx - 6, cx + 2):
        cells = []
        for y in range(b0 + 1, b1 + 1):
            for x in range(ox, ox + 5):
                if y == b0 + 1 and x not in (ox + 1, ox + 2, ox + 3):
                    continue
                pl.put(x, y, M('pane', 0.4, 1.0))
                cells.append((x, y))
        openings.append((ox + 2, cells))
    for x in range(x0 + 1, x1):            # sills and the cornice, under snow
        pl.put(x, b1 + 1 if b1 + 1 < g['cornice'] else g['cornice'], M('snow', 8.6, 0.9))
    for x in range(x0, x1 + 1):
        pl.put(x, g['cornice'], M('snow', 9.4 if x < cx else 8.4, 0.9))
        pl.put(x, g['cornice'] + 1, M('stone', 3.0, 0.6))
    if v.art:
        roof(v, x0 + 2, x1 - 2, g['top'] - 1)
    else:
        for x in range(x0, x1 + 1):        # the parapet: merlons and their snow
            pl.put(x, 27, M('stone', 4.6, 0.7))
            pl.put(x, 26, M('snow', 9.6, 0.9) if (x - x0) % 4 in (0, 1) else M('stone', 3.4, 0.6))
    # the dial: a dark iron ring, the glass lit warm, brighter at the middle, hour marks
    for y in range(cy - r - 1, cy + r + 2):
        for x in range(cx - r - 1, cx + r + 2):
            d = math.hypot(x - cx, y - cy)
            if d > r + 0.5:
                continue
            if d > r - 0.5:
                pl.put(x, y, M('iron', 2.6 if x < cx else 1.6, 0.5))
            else:
                pl.put(x, y, M('dial', 6.6 + 2.2 * (1 - d / r) ** 1.5, 0.6))
    for i in range(12):
        a = math.radians(i * 30)
        for rr in ((r - 1.2, r - 2.2) if i % 3 == 0 else (r - 1.2,)):
            pl.put(int(round(cx + rr * math.sin(a))), int(round(cy - rr * math.cos(a))), M('dial', 2.4, 0.4))
    tk.garland(v, x0 + 2, x1 - 2, cy + r + 2)
    lights = [tk.Light(cx, cy, r + 5, 1.2, n, 31, 0.25, tint=0.6, box=(cx - r, cy - r, cx + r, cy + r))]
    if v.art:                               # a tall arched window lit below the dial
        wy0, wy1 = cy + r + 5, cy + r + 13
        for y in range(wy0 - 1, wy1 + 2):
            for x in range(cx - 3, cx + 4):
                arch = y < wy0 + 1 and abs(x - cx) == 2 or y < wy0 and abs(x - cx) > 1
                if y in (wy0 - 1, wy1 + 1) or abs(x - cx) == 3 or arch:
                    if not (y == wy0 - 1 and abs(x - cx) > 1):
                        pl.put(x, y, M('stone', 5.0 if x <= cx else 3.6, 0.7))
                elif x == cx or y == wy0 + 4:
                    pl.put(x, y, M('timber', 2.2, 0.5))
                else:
                    pl.put(x, y, M('pane', 6.0 + 0.8 * (y - wy0) / (wy1 - wy0), 1.0))
        pl.put(cx, wy0 - 2, M('stone', 5.0, 0.7))
        lights.append(tk.Light(cx, (wy0 + wy1) / 2, 7, 1.4, n, 33, 0.7, tint=0.8,
                               box=(cx - 2, wy0, cx + 2, wy1)))
    return lights, openings


def roof(v, x0, x1, base):
    """The art version's tower roof: steep copper sides curving in to a lantern and a gilt
    finial, snow on its lit side."""
    pl = v.base
    cx = (x0 + x1) / 2
    for y in range(1, base + 1):
        t = (y - 1) / max(1, base - 1)
        hw = 1.0 + (x1 - x0) / 2 * t ** 1.6
        for x in range(int(math.floor(cx - hw)), int(math.ceil(cx + hw)) + 1):
            if abs(x - cx) > hw + 0.2:
                continue
            lit = x < cx
            if y == base:
                pl.put(x, y, M('snow', 8.4, 0.9))
            elif lit and wk.noise(x, y // 2, 41) < 0.45:
                pl.put(x, y, M('snow', 8.8 - t, 0.9))
            else:
                pl.put(x, y, M('copper', (5.4 if lit else 3.2) - 0.8 * t + (0.4 if x % 2 == 0 else 0), 0.6))
    pl.put(int(cx), 0, M('brass', 6.4, 0.6))


def bells(v, openings, n):
    """The two bells in the belfry: still through the countdown, swinging from the stroke."""
    out = [dict() for _ in range(n)]
    swing = {STROKE: 1, STROKE + 1: -1, STROKE + 2: 1, STROKE + 3: -1, STROKE + 4: 1}
    b0, _ = geometry(v)['belfry']
    for k in range(n):
        s = swing.get(k, 0)
        for (bx, _) in openings:
            px = {(bx, b0 + 2): 6.0, (bx - 1 + s, b0 + 3): 5.4, (bx + s, b0 + 3): 6.4,
                  (bx + 1 + s, b0 + 3): 4.4, (bx - 1 + s, b0 + 4): 5.0, (bx + s, b0 + 4): 5.8,
                  (bx + 1 + s, b0 + 4): 4.0}
            for (x, y), st in px.items():
                out[k][(x, y)] = v.colour(M('brass', st, 0.8), x, y, k)
            out[k][(bx - s, b0 + 5)] = v.colour(M('iron', 2.0, 0.6), bx - s, b0 + 5, k)
    return out


def minute_angle(k):
    """The minute hand: three ticks toward twelve (stylised: a minute is too small a step
    to see on a dial this size), then twelve from the stroke."""
    if k >= STROKE:
        return 0.0
    return -24.0 if k < 3 else -16.0 if k < 5 else -8.0


def hands(v, n):
    g = geometry(v)
    (cx, cy), r = g['c'], g['r']
    out = []
    for k in range(n):
        f = {}
        a = math.radians(minute_angle(k))
        L = r - 1.0
        steps = int(math.ceil(L * 1.5))
        for i in range(1, steps + 1):
            t = L * i / steps
            f[(int(round(cx + t * math.sin(a))), int(round(cy - t * math.cos(a))))] = HAND
        for i in range(1, int(r * 0.6) + 1):       # the hour hand, at twelve
            f[(cx, cy - i)] = HAND
        f[(cx, cy)] = '#C89A40'
        out.append(f)
    return out


# ---- the square


def houses(v, n):
    """Townhouses round the square, two each side of the tower, with string lights."""
    lights, bulbs = [], []
    a = tk.Gable(-4, 11, 45, slope=1.3, wall='brick', wall_step=2.8, lit=1, snow=2.0)
    b = tk.Gable(12, 22, 47, slope=1.3, wall='plaster', wall_step=4.8, lit=1, snow=2.0)
    c = tk.Gable(42, 52, 47, slope=1.3, wall='fieldstone', wall_step=3.6, lit=-1, snow=2.0)
    d = tk.Gable(53, 68, 45, slope=1.3, wall='plaster', wall_step=4.4, lit=-1, snow=2.0)
    for h in (a, b, c, d):
        h.paint(v)
    lights.append(tk.window(v, 1, 37, 5, 42, n, kind='lamp', seed=11, strength=1.3, radius=5))
    lights.append(tk.window(v, 0, 47, 4, 52, n, kind='lamp', seed=12))
    lights.append(tk.window(v, 6, 47, 10, 52, n, kind='wreath', seed=13))
    lights.append(tk.window(v, 15, 42, 19, 46, n, kind='lamp', seed=14, strength=1.3, radius=5))
    lights.append(tk.window(v, 14, 48, 20, 52, n, kind='candle', seed=15))
    lights.append(tk.window(v, 45, 42, 49, 46, n, kind='candle', seed=16, strength=1.3, radius=5))
    lights.append(tk.window(v, 58, 37, 62, 42, n, kind='lamp', seed=17, strength=1.3, radius=5))
    lights.append(tk.window(v, 55, 47, 59, 52, n, kind='lamp', seed=18))
    lights.append(tk.window(v, 61, 47, 63, 52, n, kind='wreath', seed=19))
    tk.garland(v, -1, 11, 45 + 1, bows=False)
    tk.garland(v, 53, 64, 45 + 1, bows=False)
    bulbs += a.bargeboard(1, every=2) + b.bargeboard(-1, every=2) + b.bargeboard(1, every=2)
    bulbs += c.bargeboard(-1, every=2) + c.bargeboard(1, every=2) + d.bargeboard(-1, every=2)
    return lights, bulbs


def tree(v, n):
    """The square's tree by the tower: a snowy spruce with baubles, a gold star on top.
    Returns its lights (positions for twinkling bulbs) and the star's Light."""
    cx, base, h = 47, 57, 19
    wk.pine(v, cx, base, h, 12, snowy=0.45, seed=3, base=2.6)
    top = base - h
    rnd = random.Random(8)
    pts = []
    for y in range(top + 3, base - 1):
        span = [x for x in range(cx - 7, cx + 8) if v.base.get(x, y) and v.base.get(x, y)[1] == 'pine']
        if not span:
            continue
        for x in span:
            if (x * 3 + y * 5) % 11 == 0:
                v.base.put(x, y, M(rnd.choice(['red', 'brass']), 6.6, 0.8))
            elif (x + 2 * y) % 7 == 0:
                pts.append((x, y))
    for (x, y), c in (((cx, top - 2), '#FFE07A'), ((cx - 1, top - 1), '#FFD050'), ((cx + 1, top - 1), '#FFD050'),
                      ((cx, top - 1), '#FFF8D0'), ((cx, top), '#FFD050')):
        v.base.put(x, y, C(c))
    return pts, tk.Light(cx, top - 1, 6, 1.0, n, 51, 0.4, tint=0.6, box=(cx - 1, top - 2, cx + 1, top))


def square(v):
    wk.snowfield(v, lambda x: GROUND, x0=0, x1=63, base=6.8, fall=0.12, sparkle=0.0)


# ---- the crowd

# People in silhouette, from the top of the head to the chin (the body runs on to the
# bottom): S the dark figure, H a knitted hat, P its pompom, K a top hat, F fur.
PEOPLE = {
    'tuque': ['..P..', '.HHH.', '.HHH.', '.SSS.', '.SSS.'],
    'tophat': ['.KKK.', '.KKK.', 'KKKKK', '.SSS.', '.SSS.'],
    'fur': ['.FFF.', 'FFFFF', '.SSS.', '.SSS.'],
    'bun': ['..S..', '.SSS.', '.SSS.', '.SSS.'],
    'child': ['.P.', 'HHH', 'SSS', 'SSS'],
}
HATS = [('red', 6.6), ('green', 6.8), ('icing', 5.6), ('brass', 6.2), ('red', 5.6), ('bluewash', 7.4)]
# (kind, x of the head's left, top row, holds a sparkler)
FOLK = [('tuque', 0, 54, False), ('fur', 7, 55, True), ('tophat', 14, 53, False), ('tuque', 21, 54, False),
        ('child', 28, 57, False), ('bun', 33, 55, True), ('tuque', 40, 54, False), ('fur', 47, 55, True),
        ('tophat', 53, 53, False), ('tuque', 59, 54, False)]
FIGURE = M('iron', 0.8, 0.6)
ARM = ((0, 0), (0, -1), (1, -2), (1, -3), (1, -4), (2, -5), (2, -6))   # a raised arm, shoulder to hand
BACK = M('iron', 2.6, 0.7)


def crowd(v):
    """The crowd: a row of people in silhouette against the square's snow, their hats in
    colour, more people's shoulders behind them. Returns each person: (kind, x of the
    body, top, shoulder row, body width, sparkler)."""
    for xx in range(N):                     # more people behind, only their shoulders seen
        for y in range(60, N):
            v.base.put(xx, y, BACK)
    people = []
    for i, (kind, x, top, sparkler) in enumerate(FOLK):
        rows = PEOPLE[kind]
        hat = HATS[i % len(HATS)]
        for j, line in enumerate(rows):
            for c, ch in enumerate(line):
                p = (x + c, top + j)
                if ch == '.' or not (0 <= p[0] < N):
                    continue
                if ch == 'S':
                    v.base.put(*p, FIGURE)
                elif ch == 'H':
                    v.base.put(*p, M(hat[0], hat[1] - (1.4 if c > len(line) // 2 else 0), 0.8))
                elif ch == 'P':
                    v.base.put(*p, M('icing', 6.6, 0.8))
                elif ch == 'K':
                    v.base.put(*p, M('iron', 2.2 if j == 0 else 1.2, 0.7))
                elif ch == 'F':
                    v.base.put(*p, M('fur', 4.4 if j == 0 else 3.2, 0.8))
        w = len(rows[0])
        body = top + len(rows)
        bw = w + 2
        bx = x - 1
        for y in range(body, N):
            for c in range(bw):
                p = (bx + c, y)
                if 0 <= p[0] < N and not (y == body and c in (0, bw - 1)):
                    v.base.put(*p, FIGURE)
        people.append((kind, bx, top, body, bw, sparkler))
    return people


def sparklers(v, people, n):
    """Some hold sparklers up: the arm and the wire in the picture, the fizz a light layer
    (and a light on the faces round it)."""
    out = [dict() for _ in range(n)]
    lights = []
    rnd = random.Random(23)
    holders = [p for p in people if p[5]]
    for (kind, bx, top, body, bw, _) in holders:
        ax = bx + bw
        for (dx, dy) in ((0, 0), (0, -1), (1, -2), (1, -3), (1, -4), (1, -5)):
            v.base.put(ax + dx, body + dy, FIGURE)
        for dy in (6, 7, 8):
            v.base.put(ax + 1 + (1 if dy == 8 else 0), body - dy, M('iron', 4.6, 0.6))
        sx, sy = ax + 2, body - 9
        for k in range(n):
            f = out[k]
            f[(sx, sy)] = '#FFFFFF'
            for _ in range(5):
                a = rnd.uniform(0, 2 * math.pi)
                d = rnd.choice([1, 1, 2, 2, 3])
                q = (int(round(sx + d * math.cos(a))), int(round(sy + d * math.sin(a))))
                if q != (sx, sy) and v.base.get(*q) not in (FIGURE, BACK) and 0 <= q[0] < N:
                    f[q] = '#FFF2B0' if d < 3 else '#F0B050'
        lights.append(tk.Light(sx, sy, 7, 1.8, n, int(sx), 0.9, tint=0.9, box=(sx, sy, sx, sy)))
    return out, lights


def crowd_moves(v, people, n, avoid):
    """What the crowd does: breath in the cold before midnight; arms up from the stroke;
    confetti thrown over the square. Returns n frames."""
    out = [dict() for _ in range(n)]
    rnd = random.Random(29)
    others = [p for p in people if not p[5]]
    # arms up at the stroke, held while the fireworks bloom; a few wave one arm
    for k in range(STROKE, n - 2):
        for i, (kind, bx, top, body, bw, _) in enumerate(others):
            sides = [(-1, -1), (bw, 1)]
            if (i + k) % 4 == 0 and k > STROKE + 1:
                sides = sides[:1] if i % 2 else sides[1:]
            for (sx, d) in sides:
                for (dx, dy) in ARM:
                    dx *= d
                    p = (bx + sx + dx, body + dy)
                    if 0 <= p[0] < N and v.base.get(*p) not in (FIGURE, BACK):
                        out[k][p] = v.colour(FIGURE, *p, k)
    # breath: little puffs beside a few faces before midnight
    for i, (kind, bx, top, body, bw, _) in enumerate(others[::2]):
        t0 = (i * 3) % 6
        for age in range(3):
            k = t0 + age
            if k >= STROKE:
                continue
            p = (bx + bw + age // 2, body - 2 - age)
            under = v.base.get(*p) or v.back.get(*p)
            if not (0 <= p[0] < N) or under is None or under in (FIGURE, BACK):
                continue
            out[k][p] = wk.mix(v.colour(under, *p, k), '#E0E8F6', 0.65 - 0.18 * age)
    # confetti, thrown up at the stroke and falling onto the crowd
    g = geometry(v)
    (dcx, dcy), dr = g['c'], g['r']
    cols = ['#FF5A4A', '#FFD25A', '#62D27A', '#EAF0FF', '#5AA8FF', '#FF8AD0']
    for i in range(20):
        x0 = rnd.uniform(1, 62)
        y0 = rnd.uniform(41, 49)
        c = cols[i % len(cols)]
        ph = rnd.random()
        for k in range(STROKE + 1, n):
            age = k - STROKE - 1
            y = int(round(y0 + 1.3 * age))
            x = int(round(x0 + 0.8 * math.sin(2 * math.pi * (age / 5 + ph))))
            if not (0 <= x < N) or y >= N or math.hypot(x - dcx, y - dcy) <= dr + 1:
                continue
            if v.base.get(x, y) in (FIGURE, BACK):
                break                      # landed on someone
            out[k][(x, y)] = c if (age + i) % 2 == 0 else wk.mix(c, '#000000', 0.35)
    return wk.spaced(out, avoid)


# ---- fireworks


def bursts(v):
    """(x, y, radius, colour, frame it bursts, seed) for each version."""
    if v.art:
        return [(11, 11, 8, 'gold', STROKE, 1), (53, 9, 8, 'red', STROKE + 1, 2), (14, 29, 6, 'green', STROKE + 2, 3),
                (52, 28, 6, 'white', STROKE + 3, 4), (6, 3, 5, 'red', STROKE + 4, 5),
                (59, 22, 4, 'gold', STROKE + 5, 6)]
    return [(4, 12, 6, 'gold', STROKE, 1), (59, 11, 6, 'red', STROKE + 1, 2), (16, 33, 6, 'green', STROKE + 2, 3),
            (48, 32, 6, 'white', STROKE + 3, 4), (4, 26, 5, 'white', STROKE + 4, 5),
            (60, 25, 5, 'gold', STROKE + 5, 6)]


ENV = [1.0, 0.8, 0.58, 0.4, 0.26, 0.15, 0.07, 0.03]


def sky_ok(v, x, y):
    return (0 <= x < N and 0 <= y < N and (x, y) not in v.base.px
            and (v.art or not wk.near_calm(x, y)))


def fireworks(v, n):
    """Rockets climb in the two frames before each burst; the burst flashes white at its
    heart and throws out two shells of stars that streak outward, droop as they slow,
    fade through their colour and fall as sparks. Only over open sky, and on the face
    away from the clock."""
    out = [dict() for _ in range(n)]

    def put(k, x, y, c, over=False):
        x, y = int(round(x)), int(round(y))
        if 0 <= k < n and sky_ok(v, x, y) and (over or (x, y) not in out[k]):
            out[k][(x, y)] = c

    def streak(k, a, b, cols):
        """A line from a to b, coloured from cols[0] at b back to cols[-1] at a."""
        (x0, y0), (x1, y1) = a, b
        steps = max(1, int(math.ceil(2 * math.hypot(x1 - x0, y1 - y0))))
        for i in range(steps, -1, -1):
            t = i / steps
            c = cols[min(len(cols) - 1, int((1 - t) * len(cols)))]
            put(k, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, c)

    for (cx, cy, r, col, start, seed) in bursts(v):
        pal = FIRE[col]
        rnd = random.Random(seed)
        for a in (2, 1):                    # the rocket
            hy = cy + 5 * a
            put(start - a, cx, hy, pal[1])
            put(start - a, cx, hy + 1, pal[3])
            put(start - a, cx, hy + 2, pal[4])
        count = 8 + 2 * r
        stars = [(2 * math.pi * i / count + rnd.uniform(-0.1, 0.1), r * rnd.uniform(0.85, 1.05), rnd.random())
                 for i in range(count)]
        stars += [(2 * math.pi * (i + 0.5) / (count // 2), r * 0.5, rnd.random()) for i in range(count // 2)]

        def pos(ang, R, age):
            d = R * (1 - 0.45 ** age) / (1 - 0.45 ** 4)
            return cx + d * math.cos(ang), cy + d * math.sin(ang) + 0.13 * age * age

        for age in range(0, n - start):
            k = start + age
            if age == 0:
                put(k, cx, cy, pal[0], True)
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    put(k, cx + dx, cy + dy, pal[0])
                for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
                    put(k, cx + dx, cy + dy, pal[1])
                continue
            if age >= 8:
                continue
            heads = []
            for j, (ang, R, ph) in enumerate(stars):
                if age >= 5 and (j + age) % 2:
                    continue                   # half the stars have gone out
                x, y = pos(ang, R, age)
                if age <= 3:
                    tail = pos(ang, R, max(0.0, age - 1.6))
                    cols = [pal[1], pal[2], pal[3]] if age <= 2 else [pal[2], pal[3], pal[4]]
                    streak(k, tail, (x, y), cols)
                head = pal[0] if age == 1 else pal[1] if age <= 3 else pal[2] if age <= 5 else pal[3]
                if age >= 5 and ph < 0.4:
                    head = pal[1]                # a spark flaring as it falls
                heads.append((x, y, head))
            for (x, y, head) in heads:
                put(k, x, y, head, True)
            if age <= 2:
                put(k, cx, cy, pal[1] if age == 1 else pal[3], True)
    return out


def firework_tints(v, n):
    """The light each burst throws on the snow, the roofs, the tower and the crowd."""
    reach = 44 if v.art else 38
    for (cx, cy, r, col, start, seed) in bursts(v):
        def f(x, y, k, cx=cx, cy=cy, start=start):
            age = k - start
            if age < 0 or age >= len(ENV):
                return 0.0
            d = math.hypot(x - cx, (y - cy) * 0.8)
            return ENV[age] * max(0.0, 1 - d / reach) ** 1.3
        v.tints.append((f, FIRE_TINT[col]))


def bell_flash(v, openings):
    """At the stroke the belfry flashes gold and its light falls round it."""
    env = {STROKE: 1.0, STROKE + 1: 0.55, STROKE + 2: 0.8, STROKE + 3: 0.4, STROKE + 4: 0.2, STROKE + 5: 0.08}
    cells = {c for (_, cs) in openings for c in cs}
    b0, b1 = geometry(v)['belfry']
    cx = geometry(v)['c'][0]

    def inside(x, y, k):
        return 5.5 * env.get(k, 0.0) if (x, y) in cells else 0.0

    def spill(x, y, k):
        e = env.get(k, 0.0)
        if not e or (x, y) in cells:
            return 0.0
        d = math.hypot(x - cx, (y - (b0 + b1) / 2) * 1.1)
        return 0.9 * e * max(0.0, 1 - d / 16)
    v.lights.append(inside)
    v.tints.append((spill, '#5A4A1C'))


def paint(v):
    n = v.n
    stars = wk.sky(v, SKY, stars=26 if v.art else 10, seed=31)
    star_cols = {p: v.back.get(*p) for p in stars}
    lights, bulbs = houses(v, n)
    tower_lights, openings = tower(v, n)
    lights += tower_lights
    tree_bulbs, star = tree(v, n)
    lights.append(star)
    square(v)
    people = crowd(v)
    sparks, spark_lights = sparklers(v, people, n)
    lights += spark_lights
    for li in lights:
        li.apply(v)
    firework_tints(v, n)
    bell_flash(v, openings)

    hand_frames = hands(v, n)
    v.anim('hands', hand_frames)
    bell_frames = bells(v, openings, n)
    v.anim('bells', bell_frames, lit=False)
    moves = crowd_moves(v, people, n, [hand_frames, bell_frames])
    v.anim('crowd', moves, lit=False)

    shining = [p for p in stars if v.back.get(*p) == star_cols[p] and p not in v.base.px][::2]
    v.anim('twinkle', wk.twinkle(n, shining, seed=6, period=2), role='light', lit=False)
    v.anim('bulbs', tk.string_lights(bulbs + tree_bulbs, n, period=2), role='light', lit=False)
    v.anim('sparklers', sparks, role='light', lit=False)
    v.anim('fireworks', fireworks(v, n), role='light', lit=False)

    flakes = wk.snowfall(n, (0, 0, 63, 63), 14 if v.art else 10, seed=9, speed=1, calm_ok=v.art)
    flakes = wk.spaced(flakes, [hand_frames, bell_frames, moves])
    v.anim('snow', flakes)


if __name__ == '__main__':
    wk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
