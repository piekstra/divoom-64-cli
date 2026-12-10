"""first-sunrise: the year's first sunrise over the sea. The sun's half disc stands on
the horizon under a dawn sky, its path of light glittering down the water; on a snowy
clifftop a few people watch, gold along their edges (a child on a parent's shoulders,
a couple sharing a thermos, a dog); gulls lift off the cliff and wheel out across the
light, and on the far point a lighthouse's beam fades into the morning. The art version
fills the clock's space with the dawn sky, the last stars and high clouds lit pink."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winter_kit as wk  # noqa: E402
from winter_kit import M, C, noise  # noqa: E402

SLUG = 'first-sunrise'
N = 20
SPEED = 180
META = {"title": "First Sunrise", "category": "holidays",
        "description": "Watchers on a snowy clifftop greet the year's first sunrise over the sea as gulls "
                       "lift off across the light. #newyear #sunrise #pixelart"}

# ---- where things are

HORIZON = 44                      # the last row of sky; the sea starts below it
SUN = (42, 45, 5.5)               # the sun's centre (on the waterline) and radius
SKY = wk.SKY_TOP + [(30, '#22306A'), (35, '#4A4C88'), (39, '#A86E92'), (42, '#F09A7C'), (44, '#FFCF8A')]
SEA = [(45, '#F0B08E'), (47, '#C88A98'), (51, '#7C6A9C'), (56, '#4E5088'), (63, '#2E3468')]
LEDGE_TOP = 52                    # the clifftop the watchers stand on
SIL = '#1C1628'                   # the watchers against the light
RIM = '#F6A858'                   # the sun along their edges
RIM_TOP = '#E07C70'
SUNRISE = '#5A2C14'               # the tint the low sun lays on the snow


def put(v, x, y, p, plane=None):
    if v.free(x, y) and 0 <= x < wk.N and 0 <= y < wk.N:
        (plane or v.base).put(x, y, p)


def ledge_edge(y):
    """The clifftop's right-hand edge, where it drops away to the sea."""
    return 31 + (y - LEDGE_TOP) * 0.35


def in_ledge(x, y):
    return y >= ledge_top(x) and x <= ledge_edge(y)


def ledge_top(x):
    return LEDGE_TOP + (1 if x <= 8 else 0) + (1 if x >= 29 else 0)


# ---- the sky and the sun

def dawn_sky(v):
    stars = wk.sky(v, SKY, y1=HORIZON, stars=7 if not v.art else 14, seed=5,
                   horizon_glow=(SUN[0], HORIZON, 26, '#FFC48A'))
    cx, cy, r = SUN
    for y in range(int(cy - r - 4), HORIZON + 1):
        for x in range(int(cx - r - 5), int(cx + r + 6)):
            d = math.hypot(x - cx, (y - cy) * 1.05)
            if d <= r:
                v.back.put(x, y, C('#FFFBEA' if d < r - 1.4 else '#FFE9A6'))
            elif d <= r + 3:
                p = v.back.get(x, y)
                v.back.put(x, y, C(wk.mix(p[1], '#FFF0C0', 0.55 * (1 - (d - r) / 3) ** 1.3)))
    for (cx_, cy_, length, thick, lit) in ((7, 31, 18, 2.2, 0.6), (50, 29, 16, 1.8, 0.75), (60, 35, 9, 1.2, 0.9)):
        cloud(v, cx_, cy_, length, thick, lit)
    return stars


def cloud(v, cx, cy, length, thick, lit):
    """A long low cloud: violet above, its underside lit rose and gold by the sun below
    the horizon; thicker in the middle, drawn out to points."""
    for x in range(int(cx - length / 2), int(cx + length / 2) + 1):
        u = (x - cx) / (length / 2)
        h = thick * (1 - u * u) + 0.4 * math.sin(x * 1.3)
        if h < 0.5:
            continue
        bottom = cy
        top = int(round(cy - h + 0.5))
        for y in range(top, bottom + 1):
            if y == bottom:
                c = wk.mix('#D0707A', '#FFB47C', lit * (1 - abs(u) * 0.5))
            elif y == bottom - 1:
                c = wk.mix('#7A5486', '#B8687E', lit)
            else:
                c = '#4E4278'
            v.back.put(x, y, C(c))


def high_clouds(v):
    """The art version: long high clouds across the sky, lit pink from below."""
    for (cx, cy, length, thick, lit) in ((12, 9, 26, 1.5, 0.45), (46, 13, 32, 2.0, 0.55), (24, 19, 24, 1.4, 0.65),
                                         (57, 5, 16, 1.0, 0.35), (4, 15, 12, 1.0, 0.55), (42, 23, 14, 1.1, 0.7)):
        cloud(v, cx, cy, length, thick, lit)


# ---- the sea

def sea(v):
    """The water, rose near the horizon and deepening toward us, the sun's light lying in a
    broad gold road beneath it, faint swells across it."""
    cx = SUN[0]
    for y in range(HORIZON + 1, wk.N):
        base = wk.stops_colour(SEA, y)
        d = y - HORIZON
        for x in range(wk.N):
            c = base
            hw = 2.0 + d * 0.45
            g = max(0.0, 1 - abs(x - cx) / (hw * 2.4))
            c = wk.mix(c, '#FFC27A', 0.75 * g ** 1.4 * (1 - d / 34))
            if abs(x - cx) <= hw and (x + 2 * y) % 5 < 2:
                c = wk.mix(c, '#FFD890', 0.5)
            if y == HORIZON + 1 and abs(x - cx) > 6:
                c = wk.mix(c, '#7A5C8C', 0.35)
            swell = math.sin(x / 3.2 + y * 1.7) + 0.6 * math.sin(x / 7.0 - y * 0.9)
            if swell > 1.1:
                c = wk.mix(c, '#232A5A', 0.28)
            elif swell < -1.3:
                c = wk.mix(c, '#FFD0A0', 0.18 * (1 - d / 25))
            put(v, x, y, C(c))


def headland(v):
    """A low far point on the right with a white lighthouse at its end."""
    for x in range(49, wk.N):
        top = HORIZON - min(4, (x - 49) // 2) + (1 if x in (52, 53) else 0)
        for y in range(top, HORIZON + 1):
            c = '#2C2A4C' if y > top else '#D6A8B4' if x < 58 else '#B48CA8'
            put(v, x, y, C(c))
    lx = 59
    for y in range(34, 41):
        put(v, lx, y, C('#F2E8EE' if y != 37 else '#C84C5A'))
        put(v, lx + 1, y, C('#B8A8C0' if y != 37 else '#86344A'))
    for x in (lx - 1, lx, lx + 1, lx + 2):
        put(v, x, 33, C('#3A3050'))
    put(v, lx, 31, C('#3A3050'))
    put(v, lx + 1, 31, C('#3A3050'))
    return (lx, 32)


def beam_frames(lamp):
    """The lighthouse's lamp turning: a long faint ray to the left, a flash as it faces us,
    a short ray to the right, then dark; all of it pale against the coming day."""
    lx, ly = lamp
    out = []
    for k in range(N):
        d = {}
        u = k / N
        if u < 0.3:
            a = 1 - abs(u - 0.15) / 0.15
            for i in range(1, 15):
                f = a * (1 - i / 15)
                if f > 0.12:
                    d[(lx - i, ly)] = wk.mix('#C89AB0', '#FFF4D0', min(1.0, f + 0.2))
        elif u < 0.4:
            d[(lx, ly)] = '#FFFBE6'
            d[(lx + 1, ly)] = '#FFF2C8'
        elif u < 0.6:
            for i in range(2, 5):
                d[(lx + i, ly)] = '#E8C8C0'
        out.append(d)
    for d in out:
        d.setdefault((lx, ly), '#F8D890')
        d.setdefault((lx + 1, ly), '#D8A870')
    return out


def glitter(seed=3):
    """The sun's road on the water glittering: each glint flashes in its own time."""
    rnd = random.Random(seed)
    cx = SUN[0]
    pts = []
    for y in range(HORIZON + 1, wk.N):
        d = y - HORIZON
        hw = 1.0 + d * 0.36
        for x in range(int(cx - hw), int(cx + hw) + 1):
            if rnd.random() < 0.34:
                pts.append((x, y))
    out = [dict() for _ in range(N)]
    for (x, y) in pts:
        ph = rnd.randrange(N)
        period = rnd.choice((4, 5, 10))
        for k in range(N):
            s = (k + ph) % period
            if s == 0:
                out[k][(x, y)] = '#FFFFFF'
            elif s == 1:
                out[k][(x, y)] = '#FFE9A0'
    return out


def wave_glints(seed=8):
    """Swells away from the road catching the gold now and then."""
    rnd = random.Random(seed)
    pts = []
    while len(pts) < 26:
        x, y = rnd.randint(30, 63), rnd.randint(HORIZON + 2, 62)
        if abs(x - SUN[0]) < 3 + (y - HORIZON) * 0.4 or in_ledge(x, y) or x <= ledge_edge(y) + 3:
            continue
        pts.append((x, y))
    out = [dict() for _ in range(N)]
    for (x, y) in pts:
        start = rnd.randrange(N)
        for j in range(3):
            c = '#FFD49A' if j == 1 else '#E0A088'
            out[(start + j) % N][(x, y)] = c
            if j == 1:
                out[(start + j) % N][(x + 1, y)] = '#E0A088'
    return out


# ---- the clifftop

def clifftop(v):
    """Snow on the clifftop, its crest catching the sunrise, blue in the shadow toward us,
    footprints coming up to the watchers and dry grass through the snow at the lip; the
    rock of the cliff face below, its ribs lit gold where they turn to the sun."""
    for y in range(LEDGE_TOP, wk.N):
        e = ledge_edge(y)
        for x in range(0, int(e) + 1):
            t = ledge_top(x)
            if y < t:
                continue
            d = y - t
            drift = math.sin(x / 5.0 - y * 0.7) + 0.5 * math.sin(x / 2.3 + y * 1.3)
            if d == 0:
                p = C(wk.mix('#F2D8DC', '#FFE2B8', min(1.0, x / 30)))
            elif d == 1:
                p = M('snow', 8.4, 0.8)
            else:
                st = 6.0 - d * 0.18 + (0.7 if drift > 1.2 else -0.5 if drift < -1.1 else 0)
                p = M('snow', st, 0.6)
            if x > e - 1.5 and d > 0:
                p = M('stone', 5.0 if d % 3 else 6.6, 0.9)              # rock at the lip
            put(v, x, y, p)
        # the cliff face below the lip, falling to the sea, its ribs turned to the sun
        w = 2.5 + (y - LEDGE_TOP) * 0.45
        for x in range(int(e) + 1, int(e + w) + 1):
            f = (x - e) / w
            rib = (y + int(x * 0.5)) % 4
            st = 3.0 + 3.2 * f - (1.4 if rib == 0 else 0) + (0.8 if noise(x, y, 3) > 0.75 else 0)
            put(v, x, y, M('stone', st, 0.9))
            if rib == 1 and f > 0.5 and noise(x, y, 5) > 0.55:
                put(v, x, y, M('snow', 9.0, 0.9))                       # snow on a ledge
    # the watchers' long shadows, thrown toward us by the low sun behind them
    for (fx, w) in ((4, 3), (12, 2), (18, 2), (25, 2)):
        for y in range(LEDGE_TOP + 1, wk.N):
            cx = fx - (y - LEDGE_TOP) * 0.55
            for x in range(int(round(cx - w / 2)), int(round(cx + w / 2))):
                if 0 <= x <= ledge_edge(y) - 2:
                    p = v.base.px.get((x, y))
                    if p and p[0] == 'm' and p[1] == 'snow':
                        put(v, x, y, M('snow', p[2] - 1.6, 0.4))
    for (x, y) in ((18, 63), (20, 61), (19, 59), (21, 57), (20, 55), (22, 54)):   # footprints up the snow
        put(v, x, y, M('snow', 4.6, 0.5))
        put(v, x + 1, y, M('snow', 5.2, 0.5))
    for (x, h) in ((25, 2), (27, 1), (29, 2), (30, 1), (2, 1)):              # dry grass at the lip
        for i in range(h):
            put(v, x, ledge_top(x) - 1 - i, C('#D89A5A' if i == h - 1 else '#8A5A48'))


def sil(v, x0, y0, rows, legs=2):
    """A watcher's silhouette, gold down the edge the sun catches and rose along the top;
    the last `legs` rows only darkly rimmed. y0 is the top row."""
    cells = {(x0 + dx, y0 + dy) for dy, row in enumerate(rows) for dx, ch in enumerate(row) if ch != '.'}
    leg_row = y0 + len(rows) - legs
    for (x, y) in cells:
        c = SIL
        if (x + 1, y) not in cells and (x + 2, y) not in cells:
            c = RIM if y < leg_row else '#6A3C3C'
        elif (x, y - 1) not in cells and (x + 1, y - 1) not in cells:
            c = RIM_TOP
        put(v, x, y, C(c))
    return cells


PARENT = ["...XX...",      # a child up on a parent's shoulders, its legs hanging
          "...XX...",      # either side of the parent's head (its arms move)
          "..XXXX..",
          "..XXXX..",
          ".XXXXXX.",
          ".X.XX.X.",
          ".X.XX.X.",
          ".XXXXXX.",
          "XXXXXXXX",
          "XXXXXXXX",
          ".XXXXXX.",
          ".XXXXXX.",
          ".XXXXXX.",
          "..X..X..",
          "..X..X.."]
CHILD_ARMS = [[(1, 2), (0, 1), (6, 2), (7, 1)],                # both arms up
              [(1, 2), (0, 1), (6, 2), (7, 2)],                # one waving out
              [(1, 2), (0, 1), (6, 2), (7, 1)],
              [(1, 2), (0, 1), (6, 2), (6, 1), (7, 0)]]        # and up high
TALL = ["...X..",
        "..XXX.",
        ".XXXX.",
        ".XXXX.",
        "..XX..",
        ".XXXXX",
        "XXXXXX",
        "XXXXXX",
        "XXXXXX",
        ".XXXX.",
        ".XXXX.",
        ".XXXX.",
        "..X.X.",
        "..X.X."]
SHORT = [".XXX...",
         "XXXXX..",
         "XXXXX..",
         ".XXX...",
         "XXXXX..",
         "XXXXXX.",
         "XXXXX..",
         "XXXXX..",
         ".XXXX..",
         ".XXXX..",
         ".X.X...",
         ".X.X..."]
DOG = ["....X.",
       "...XXX",
       "...XX.",
       "..XXX.",
       ".XXXX.",
       "XXXXX.",
       "XX.XX."]
WATCHERS = {'parent': (1, 38), 'tall': (10, 38), 'short': (16, 40), 'dog': (23, 45)}


def watchers(v):
    cells = set()
    px, py = WATCHERS['parent']
    cells |= sil(v, px, py, PARENT)
    tx, ty = WATCHERS['tall']
    cells |= sil(v, tx, ty, TALL)
    sx, sy = WATCHERS['short']
    cells |= sil(v, sx, sy, SHORT)
    put(v, sx + 6, sy + 5, C('#E8D8DC'))          # the cup from the thermos, catching the light
    put(v, sx + 6, sy + 6, C('#9A8494'))
    dx, dy = WATCHERS['dog']
    cells |= sil(v, dx, dy, DOG)
    # a bench in the snow nearer us, a thermos standing on it
    for x in range(3, 15):
        put(v, x, 55, M('snow', 9.6, 0.9))                       # snow on the backrest
        put(v, x, 56, C(SIL if x < 14 else RIM))
        put(v, x, 58, M('snow', 9.0, 0.9))                       # snow on the seat
        put(v, x, 59, C('#2A2030' if x < 14 else '#C88050'))
    for x in (4, 13):
        for y in (57, 60, 61):
            put(v, x, y, C(SIL if x == 4 else '#C88050'))
    for y in (55, 56, 57):
        put(v, 10, y, C('#B8A0B0' if y == 55 else '#6A4C64'))
        put(v, 11, y, C('#E8C090' if y == 55 else '#9A6A70'))
    # an old fence post at the lip, a rope sagging from it
    for y in range(46, LEDGE_TOP + 1):
        put(v, 31, y, C(RIM if y == 46 else '#E8B070' if y == 47 else SIL))
    for x in (29, 30):
        put(v, x, 48 + (30 - x), C('#4A3442'))
    return cells


def child_frames():
    px, py = WATCHERS['parent']
    out = []
    for k in range(N):
        arms = CHILD_ARMS[(k // 3) % len(CHILD_ARMS)] if k < 12 else CHILD_ARMS[0]
        out.append({(px + ax, py + ay): (RIM if ax > 5 else SIL) for (ax, ay) in arms})
    return out


def tail_frames():
    dx, dy = WATCHERS['dog']
    out = []
    for k in range(N):
        up = (k // 2) % 2 == 0
        out.append({(dx - 1, dy + (4 if up else 5)): SIL, (dx - 2, dy + (3 if up else 5)): SIL})
    return out


def steam_frames():
    sx, sy = WATCHERS['short']
    return wk.smoke(N, sx + 6, sy + 3, 5, lean=0.3, puffs=2, seed=4, width=0.5,
                    palette=['#F0E0E4', '#D8C4D4', '#B8A4C0', '#9A8AB0'])


# ---- the gulls

GULL = {'up': ["D...D", ".W.W.", "..W.."],
        'mid': [".....", "DWWWD", "..W.."],
        'down': ["..W..", ".W.W.", "D...D"]}
FLAP = ['up', 'mid', 'down', 'mid']
# Each gull rises from behind the clifftop, lifts over its lip and wheels out across the
# sun's light, leaving at the right; the next comes up as it goes.
GULL_PATHS = [
    [(28, 62), (29, 50), (33, 44), (40, 39), (50, 35), (60, 33), (70, 31)],
    [(30, 64), (31, 53), (36, 47), (44, 44), (52, 41), (62, 39), (72, 38)],
    [(27, 63), (27, 51), (31, 46), (38, 42), (47, 38), (56, 35), (68, 33)],
]


def along(path, u):
    """The point a fraction u along a path of points (by segment, smoothed)."""
    n = len(path) - 1
    f = u * n
    i = min(n - 1, int(f))
    t = f - i
    t = t * t * (3 - 2 * t) * 0.35 + t * 0.65
    (x0, y0), (x1, y1) = path[i], path[i + 1]
    return x0 + (x1 - x0) * t, y0 + (y1 - y0) * t


def gull_frames(v, avoid):
    sky_px = v.back.px
    out = [dict() for _ in range(N)]
    for g, path in enumerate(GULL_PATHS):
        ph = g / len(GULL_PATHS)
        for k in range(N):
            u = (k / N + ph) % 1.0
            x, y = along(path, u)
            pose = GULL[FLAP[(k + g) % 4]]
            for dy, row in enumerate(pose):
                for dx, ch in enumerate(row):
                    if ch == '.':
                        continue
                    gx, gy = int(round(x)) - 2 + dx, int(round(y)) - 1 + dy
                    if not (0 <= gx < wk.N and 0 <= gy < wk.N) or in_ledge(gx, gy):
                        continue
                    if not v.art and wk.near_calm(gx, gy):
                        continue
                    behind = sky_px.get((gx, gy))
                    bright = behind and behind[0] == 'c' and sum(wk.rgb(behind[1])) > 470
                    if bright:
                        c = '#3A2C48' if ch == 'W' else '#2A2038'
                    else:
                        c = '#F2EEF4' if ch == 'W' else '#7A7890'
                    out[k][(gx, gy)] = c
    return wk.spaced(out, avoid)


def paint(v):
    stars = dawn_sky(v)
    if v.art:
        high_clouds(v)
    sea(v)
    lamp = headland(v)
    clifftop(v)
    watchers(v)
    v.tints.append((wk.glow(SUN[0], HORIZON, 46, 0.9, squash=0.9),  SUNRISE))
    for (x, y), p in list(v.back.px.items()):
        if (x, y) in v.base.px and p[0] == 'm':
            v.back.px[(x, y)] = C(v.colour(p, x, y, 0))
    v.anim('glitter', glitter(), role='light', lit=False)
    v.anim('swells', wave_glints(), role='light', lit=False)
    v.anim('lighthouse', beam_frames(lamp), role='light', lit=False)
    child, tail, steam = child_frames(), tail_frames(), steam_frames()
    v.anim('child', child, lit=False)
    v.anim('tail', tail, lit=False)
    v.anim('steam', wk.spaced(steam, [child, tail]), lit=False)
    v.anim('gulls', gull_frames(v, [child, tail, steam]), lit=False)
    if v.art:
        v.anim('stars', wk.twinkle(N, [s for s in stars if s[1] < 30], seed=2), role='light', lit=False)


if __name__ == '__main__':
    wk.build(SLUG, paint, META, n=N, speed_ms=SPEED, background={"gradient": ['#070A1E', '#16204A']})
