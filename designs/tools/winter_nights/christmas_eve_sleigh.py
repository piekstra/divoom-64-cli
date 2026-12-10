"""christmas-eve-sleigh: a sleigh and its team cross the full moon over a snowy old town
on Christmas Eve. Two tall gable-fronted houses frame the street, brick and
half-timbered, their steep roofs heavy with snow, strung with coloured lights and hung
with icicles, brick chimneys puffing smoke into the corners. In their windows: a
wreath, a candle on the sill, a little lit tree, and high in the left gable a child
watching the sky. Between them a row of smaller houses stands dark against the moon,
their windows lit; a gas lamp glows gold on the snowy street, footprints cross it,
and a snowman in a red hat stands by the far houses. The full moon rises behind the
far roofs, and the sleigh, its driver and two reindeer cross it in dark silhouette,
legs at a gallop, coming out from behind one house and going behind the other. Light
snow falls, stars breathe and the snow glints. The art version hangs the moon high and
huge where the clock was, with the sleigh crossing its face and more stars."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winter_kit as wk  # noqa: E402
import town_kit as tk  # noqa: E402
from winter_kit import M, C, N  # noqa: E402

SLUG = 'christmas-eve-sleigh'
FRAMES = 20
SPEED = 150
STEP = 4             # px the sleigh moves a frame
META = {"title": "Christmas Eve", "category": "holidays",
        "description": "A sleigh and its reindeer cross the full moon over the snowy rooftops of an old town "
                       "on Christmas Eve. #christmas #christmaseve #pixelart"}

SILHOUETTE = '#080A18'
STREET = 58          # the street's first row of snow
MOON_FACE = (32, 43, 16)     # centre and radius: rising behind the far roofs, below the clock
MOON_ART = (32, 15, 14)      # high and huge where the clock was

# ---- the moon

SEAS = [  # (u, v, rx, ry) in moon radii: the dark plains of a full moon as seen from the north
    (-0.42, -0.05, 0.3, 0.42),   # the ocean of storms, down the left
    (-0.12, -0.42, 0.26, 0.2),   # rains
    (0.22, -0.3, 0.17, 0.15),    # serenity
    (0.36, 0.02, 0.2, 0.2),      # tranquillity
    (0.72, -0.12, 0.1, 0.12),    # crises, near the right edge
    (-0.12, 0.42, 0.2, 0.14),    # clouds
]


def big_moon(v, cx, cy, r, halo=4):
    """A full moon: pale disc, soft grey seas (whole shapes, not speckle), the upper left a
    touch brighter, the rim cooler at the lower right, and a halo fading into the sky."""
    pl = v.back
    for y in range(int(cy - r - halo - 1), int(cy + r + halo + 2)):
        for x in range(int(cx - r - halo - 1), int(cx + r + halo + 2)):
            d = math.hypot(x - cx, y - cy)
            if d <= r + 0.3:
                u, w = (x - cx) / r, (y - cy) / r
                sea = max(1 - ((u - sx) / rx) ** 2 - ((w - sy) / ry) ** 2 for (sx, sy, rx, ry) in SEAS)
                c = wk.MOON[1]
                if sea > 0.5:
                    c = '#D2CEBA'
                elif sea > 0:
                    c = wk.MOON[2]
                elif u + w < -0.6:
                    c = wk.MOON[0]
                if d > r - 0.8 and u + w > 0.2:
                    c = '#CCCABE'
                pl.put(x, y, C(c))
            elif d <= r + halo:
                behind = pl.get(x, y)
                if behind and behind[0] == 'c':
                    t = 1 - (d - r) / halo
                    pl.put(x, y, C(wk.mix(behind[1], '#AEB8E2', 0.4 * t ** 1.7)))


# ---- the sleigh and its team, facing right, drawn as rows of '#'

SLEIGH = [
    "......##......",
    ".#...####.....",
    "###..####...##",
    "####.#####.#..",
    "###########...",
    ".#########....",
    "..#.....#....#",
    ".############.",
]
DEER_BODY = [
    "....#.#..",
    ".....#.#.",
    "......##.",
    "......###",
    "#....##..",
    ".######..",
    ".#####...",
]
DEER_LEGS = [   # a gallop: reaching out, coming under, gathered, pushing off
    [".#...#...", "#.....#.."],
    [".#...#...", ".#...#..."],
    ["..#.#....", "..#..#..."],
    ["..#..#...", ".#....#.."],
]
SLEIGH_W, DEER_W, REINS, TRACE = 14, 9, 3, 1
TEAM_W = SLEIGH_W + REINS + DEER_W + TRACE + DEER_W


def team_shape(cx, path, k):
    """Every pixel of the sleigh, its driver and two reindeer, the sleigh's left end at
    column cx. Each piece sits on the flight path at its own middle, so the team follows
    the arc; reins run from the driver's hands to the deer and a trace between them."""
    pts = set()

    def stamp(rows, x0, bottom):
        h = len(rows)
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch == '#':
                    pts.add((x0 + i, bottom - (h - 1 - j)))

    def line(a, b):
        m = max(abs(b[0] - a[0]), abs(b[1] - a[1]), 1)
        for t in range(m + 1):
            pts.add((int(round(a[0] + (b[0] - a[0]) * t / m)), int(round(a[1] + (b[1] - a[1]) * t / m))))

    sb = int(round(path(cx + SLEIGH_W / 2)))
    stamp(SLEIGH, cx, sb)
    d1 = cx + SLEIGH_W + REINS
    b1 = int(round(path(d1 + DEER_W / 2)))
    stamp(DEER_BODY + DEER_LEGS[k % 4], d1, b1)
    d2 = d1 + DEER_W + TRACE
    b2 = int(round(path(d2 + DEER_W / 2)))
    stamp(DEER_BODY + DEER_LEGS[(k + 2) % 4], d2, b2)
    line((cx + 9, sb - 4), (d1 + 1, b1 - 3))
    line((d1 + 7, b1 - 4), (d2 + 1, b2 - 3))
    return pts


def sleigh_frames(v, path, at0, lo, copies=(0,)):
    """n frames of the team crossing STEP px a frame, its left end at column at0 in frame 0
    and wrapping round to `lo` after STEP * n px (where it is hidden, behind a house or
    off the panel); copies: also draw it these many loops' travel away, for a crossing
    longer than one loop's travel. Drawn only over the sky: it flies far off, behind
    every house."""
    span = STEP * v.n
    out = []
    for k in range(v.n):
        x = lo + (at0 - lo + STEP * k) % span
        pts = set()
        for c in copies:
            pts |= team_shape(x + c * span, path, k)
        out.append({(px, py): SILHOUETTE for (px, py) in pts
                    if 0 <= px < N and 0 <= py < N and (px, py) not in v.base.px})
    return out


# ---- the town


def far_row(v, n):
    """The row of smaller houses across the middle, the moon rising behind them."""
    lights = []
    ch = [tk.chimney(v, 22, 42, 48, w=2), tk.chimney(v, 42, 41, 48, w=2)]
    houses = [
        tk.Gable(12, 21, 52, slope=1.4, wall='bluewash', wall_step=2.4, lit=1, backlit=not v.art),
        tk.Gable(21, 31, 53, slope=1.2, wall='ochre', wall_step=2.2, lit=0, backlit=not v.art),
        tk.Gable(31, 40, 51, slope=1.5, wall='brick', wall_step=2.4, lit=-1, backlit=not v.art),
        tk.Gable(40, 51, 53, slope=1.2, wall='plaster', wall_step=2.4, lit=-1, backlit=not v.art),
    ]
    for h in houses:
        h.ground = STREET - 1
        h.paint(v)
    lights.append(tk.window(v, 23, 53, 26, 56, n, kind='lamp', seed=3, strength=1.2, radius=5))
    tk.door(v, 28, 53, 30, STREET - 1, wood='green', wreath=False)
    lights.append(tk.window(v, 33, 52, 37, 56, n, kind='candle', seed=4))
    lights.append(tk.window(v, 34, 46, 36, 48, n, kind='dim', seed=5, sill=False))
    lights.append(tk.window(v, 42, 53, 45, 56, n, kind='lamp', seed=6, strength=1.2, radius=5))
    lights.append(tk.window(v, 25, 47, 27, 49, n, kind='dim', seed=8, sill=False))
    for h in houses:
        tk.icicles(v, int(h.px - h.half), int(h.px + h.half), h.eave + 1, seed=h.x0, longest=2)
    return lights, ch


def near_houses(v, n):
    lights = []
    ch = [tk.chimney(v, 3, 17, 26, w=3), tk.chimney(v, 59, 17, 26, w=3)]
    left = tk.Gable(-6, 12, 41, slope=2.0, wall='brick', wall_step=2.8, lit=1, snow=2.4)
    right = tk.Gable(51, 69, 41, slope=2.0, wall='plaster', wall_step=5.2, lit=-1, snow=2.4)
    left.paint(v)
    right.paint(v)
    tk.half_timber(v, right, 30, 41, step=0.8)
    # the left house: an attic window high in the gable, a wreath, a candle, a door
    lights.append(tk.window(v, 1, 29, 6, 34, n, kind='watcher', seed=11, strength=1.4, radius=5))
    lights.append(tk.window(v, 1, 44, 7, 50, n, kind='wreath', seed=12))
    lights.append(tk.window(v, 9, 44, 12, 50, n, kind='candle', seed=13))
    tk.door(v, 3, 55, 8, 63, wood='red')
    # the right house: half-timbered gable with a small lit window, a tree, a lamp, a candle
    lights.append(tk.window(v, 57, 33, 62, 38, n, kind='lamp', seed=14, strength=1.4, radius=5))
    lights.append(tk.window(v, 53, 44, 58, 50, n, kind='tree', seed=15))
    lights.append(tk.window(v, 60, 44, 63, 50, n, kind='lamp', seed=16))
    lights.append(tk.window(v, 53, 54, 58, 59, n, kind='candle', seed=17))
    for h in (left, right):
        tk.icicles(v, int(h.px - h.half), int(h.px + h.half), h.eave + 1, seed=h.x0 + 5)
    return lights, ch, left, right


def street(v):
    """Snow on the street, brightest at its crest, drifted against the far houses, with
    a line of footprints from the left house's door out across it."""
    wk.snowfield(v, lambda x: STREET - (1 if x in (21, 22, 40, 41, 50) else 0), x0=13, x1=50,
                 base=6.0, fall=0.25, sparkle=0.0)
    for (x, y) in ((14, 62), (17, 61), (20, 62), (23, 61), (26, 62), (29, 61), (32, 62), (35, 61)):
        v.base.put(x, y, M('snow', 3.0, 0.5))


def paint(v):
    n = v.n
    stars = wk.sky(v, wk.SKY_NIGHT, stars=40 if v.art else 16, seed=12)
    star_cols = {p: v.back.get(*p) for p in stars}
    mx, my, mr = MOON_ART if v.art else MOON_FACE
    big_moon(v, mx, my, mr, halo=4)
    lights_f, ch_f = far_row(v, n)
    street(v)
    lamp = tk.street_lamp(v, 16, 63, 44, n)
    tk.snowman(v, 46, 63)
    lights_n, ch_n, left, right = near_houses(v, n)
    for l in lights_f + lights_n + [lamp]:
        l.apply(v)
    # the lamp's pool of light on the snow below it
    v.tints.append((wk.glow(17, 61, 13, 1.7, lamp.fl, squash=2.0), wk.LAMPLIGHT))

    # the sleigh: on the face it comes out from behind the left house, crosses the moon low
    # and goes behind the right one; on the art version it crosses the high moon edge to edge
    at0 = 32 - TEAM_W // 2      # frame 0: the team across the middle of the moon
    if v.art:
        def path(x):
            return 19 + 0.004 * (x - 32) ** 2
        team = sleigh_frames(v, path, at0, -TEAM_W, copies=(-1, 0, 1))
    else:
        def path(x):
            return 38 + 0.006 * (x - 32) ** 2
        team = sleigh_frames(v, path, at0, -28)
    v.anim('sleigh', team, lit=False)

    # a few stars breathe, and snow glints here and there on the street
    shining = [p for p in stars if v.back.get(*p) == star_cols[p] and p not in v.base.px][::3]
    v.anim('twinkle', wk.twinkle(n, shining, seed=5, period=2), role='light', lit=False)
    v.anim('glints', wk.glints(n, [(19, 60), (27, 59), (38, 62), (45, 60), (31, 63), (48, 62)], seed=4),
           role='light', lit=False)

    bulbs = left.bargeboard(1, every=2) + right.bargeboard(-1, every=2)
    v.anim('bulbs', tk.string_lights(bulbs, n), role='light', lit=False)

    def behind(x, y):
        p = v.back.get(x, y)
        return p[1] if p and p[0] == 'c' else None

    smoke = [dict() for _ in range(n)]
    plumes = [tk.smoke(n, x, y, 16, behind, lean=-0.16, puffs=5, seed=3 + i, r0=1.0, r1=2.7)
              for i, (x, y) in enumerate(ch_n)]
    plumes += [tk.smoke(n, x, y, 8, behind, lean=-0.3, puffs=3, seed=7 + i, r0=0.6, r1=1.6, colour='#9AA0BC')
               for i, (x, y) in enumerate(ch_f)]
    for s in plumes:
        for k in range(n):
            smoke[k].update(s[k])
    if not v.art:
        smoke = [{p: c for p, c in f.items() if not wk.near_calm(*p)} for f in smoke]
    smoke = wk.spaced(smoke, [team])
    smoke = [{p: c for p, c in f.items() if p not in v.base.px} for f in smoke]
    v.anim('smoke', smoke)

    flakes = wk.snowfall(n, (0, 0, 63, 63), 16 if v.art else 12, seed=8, speed=1, calm_ok=v.art)
    flakes = wk.spaced(flakes, [team, smoke])
    # no flake crosses the moon: the sleigh has it to itself
    flakes = [{p: c for p, c in f.items() if math.hypot(p[0] - mx, p[1] - my) > mr + 1} for f in flakes]
    v.anim('snow', flakes)


if __name__ == '__main__':
    wk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
