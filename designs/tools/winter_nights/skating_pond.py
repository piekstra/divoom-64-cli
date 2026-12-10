"""skating-pond: Skating Pond. A village pond frozen hard at dusk going to night.
Skaters glide around it: a grown-up and a child holding hands, and a skater on
their own, in bright knitted hats and scarves, legs pushing in turn. Lanterns
on iron posts stand around the pond, flickering gold; their light pools on the
snowbanks and the ice, and the far ones lay gold streaks down the ice. The
ice mirrors the pines and the cottages on the far bank, their lit windows
dabbed gold beneath them, and is scored with the skaters' faint rings. In the
foreground a wooden bench waits with a thermos, two steaming cups and a pair
of red mittens, under its own lantern. Smoke rises from a chimney in the
corner, and the first stars come out beside the clock. The art version fills
the clock's space: the pines rise taller into the sky, a string of lights
hangs between the far lamp posts, and a young crescent moon sits above them.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winter_kit as wk  # noqa: E402
from winter_kit import M, C, N, mix, noise  # noqa: E402
import outdoors as od  # noqa: E402

SLUG = 'skating-pond'
FR = 20
SPEED = 150
META = {"title": "Skating Pond", "category": "nature",
        "description": "Skaters glide around a frozen village pond at dusk under flickering lanterns, while a "
                       "thermos and two steaming cups wait on the bench. #iceskating #winter #pixelart"}

H = 38                         # the sky ends behind the far bank's trees
POND = (32, 48.8, 31.5, 7.6)   # the ice: centre and radii
SHORE = 40.5                   # where the far bank meets its reflection
LOOP = (26, 48.6, 11.0, 6.0)   # the skaters' ring: centre and radii (feet)


def in_pond(x, y):
    cx, cy, rx, ry = POND
    return ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0 and y > SHORE


# ---- the skaters

# Facing right. p pom, h hat, H its cuff, e hair, s skin, k scarf, K its tail, c coat,
# m mitten, l near leg, L far leg, b blade. The anchor is the support skate's middle (col 4, last row).
ADULT = {
    'glide': ["....p...",
              "...hhh..",
              "...HHH..",
              "...ess..",
              ".Kkkk...",
              "K..cccm.",
              "...mcc..",
              "...ccc..",
              "...lL...",
              "..bbbb.."],
    'push': ["......p.",
             ".....hhh",
             ".....HHH",
             ".....ess",
             "..KKkkk.",
             ".K..cccm",
             "...mccc.",
             "...ccc..",
             "..l.L...",
             "bb..bbb."],
}
CHILD = {
    'glide': ["...p.",
              "..hhh",
              "..ess",
              "..kk.",
              ".mccm",
              "..cc.",
              "..lL.",
              ".bbb."],
    'push': ["....p",
             "...hh",
             "...es",
             "..kk.",
             ".mccm",
             "..cc.",
             ".l.L.",
             "b..bb"],
}
CYCLE = ('glide', 'push', 'glide', 'push_far')


def pose_rows(set_, name):
    if name == 'push_far':
        return [r.replace('l', '#').replace('L', 'l').replace('#', 'L') for r in set_['push']]
    return set_[name]


def stamp_anchored(d, rows, legend, ax, ay, anchor_col, facing):
    """Put a sprite into frame d with its anchor (anchor_col, last row) at (ax, ay)."""
    h = len(rows)
    for j, r in enumerate(rows):
        for i, ch in enumerate(r):
            if ch == '.':
                continue
            dx = (i - anchor_col) * facing
            d[(ax + dx, ay - (h - 1 - j))] = legend[ch]


def loop_points(n, cx, cy, rx, ry, phase=0.0):
    """Points spaced evenly by distance around an ellipse, so a skater glides at an even
    speed: (x, y, facing) for each frame, facing +1 moving right, -1 moving left."""
    m = 2000
    pts = [(cx + rx * math.cos(2 * math.pi * i / m), cy + ry * math.sin(2 * math.pi * i / m)) for i in range(m + 1)]
    acc = [0.0]
    for a, b in zip(pts, pts[1:]):
        acc.append(acc[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    total = acc[-1]
    out = []
    j = 0
    for k in range(n):
        s = (k / n + phase) % 1.0 * total
        while acc[j + 1] < s:
            j += 1
        if acc[j] > s:
            j = 0
            while acc[j + 1] < s:
                j += 1
        x, y = pts[j]
        nx = pts[j + 1][0] - x
        out.append((x, y, 1 if nx > 0 else -1))
    return out


def skater_frames(n, phase, legend, stride=0, child=None, side=6):
    """One skater (or a grown-up with a child holding their hand, `child` its legend) gliding
    once round the ring over the loop, a push of the legs every other frame."""
    out = []
    for k, (x, y, f) in enumerate(loop_points(n, *LOOP, phase=phase)):
        d = {}
        ax, ay = int(round(x)), int(round(y))
        pose = CYCLE[(k + stride) % 4]
        stamp_anchored(d, pose_rows(ADULT, pose), legend, ax, ay, 4, f)
        if child:
            cpose = CYCLE[(k + stride + 1) % 4]
            cx = ax + side
            stamp_anchored(d, pose_rows(CHILD, cpose), child, cx, ay + 1, 2, f)
            # their arms reach across and their mittens meet
            gap = [hx for hx in range(min(ax, cx) + 1, max(ax, cx)) if (hx, ay - 4) not in d]
            gap.sort(key=lambda hx: abs(hx - ax))
            half = (len(gap) + 1) // 2
            for i, hx in enumerate(gap):
                if i < half:
                    d[(hx, ay - 4)] = legend['m'] if i == half - 1 else legend['c']
                else:
                    d[(hx, ay - 4)] = child['m'] if i == half else child['c']
        out.append(d)
    return out


GROWNUP = {'p': '#F4EEE2', 'h': '#D8443A', 'H': '#A8302E', 'e': '#3A2418', 's': '#E2AA84', 'k': '#3E9E5E',
           'K': '#3E9E5E', 'c': '#9C6A40', 'm': '#D8443A', 'l': '#2E2E3A', 'L': '#1A1A22', 'b': '#D0D8E4'}
CHILDS = {'p': '#FFF6D8', 'h': '#F4BC34', 'H': '#D09020', 'e': '#20140C', 's': '#8E5C3E', 'k': '#2EB4A2',
          'K': '#2EB4A2', 'c': '#C83036', 'm': '#F4EEE2', 'l': '#2E2E3A', 'L': '#1A1A22', 'b': '#D0D8E4'}
SOLO = {'p': '#F4EEE2', 'h': '#3C8ED8', 'H': '#2A68A8', 'e': '#6A3A1E', 's': '#C88A64', 'k': '#F08A2A',
        'K': '#F08A2A', 'c': '#2E5E4A', 'm': '#F08A2A', 'l': '#2E2E3A', 'L': '#1A1A22', 'b': '#D0D8E4'}


# ---- the far bank

def far_bank(v):
    """Snow from the tree line down to the ice and round its far half, a little brighter
    toward the ice. (The near bank, below the pond's middle, is near_bank's.)"""
    pl = v.base
    for y in range(H - 2, int(POND[1]) + 1):
        for x in range(N):
            if not in_pond(x, y):
                d = y - (H - 2)
                pl.put(x, y, M('snow', 4.6 + 0.12 * d + 0.4 * noise(x // 4, y // 2, 5), 0.9))


def near_bank(v):
    """The near bank: snow from the ice's edge to the bottom, a lip of brighter snow at the
    ice, bluer and darker toward the corners."""
    pl = v.base
    cx, cy, rx, ry = POND
    for x in range(N):
        t = (x - cx) / rx
        edge = cy + ry * math.sqrt(max(0.0, 1 - t * t)) if abs(t) < 1 else cy
        for y in range(int(math.floor(edge)) + 1, N):
            if in_pond(x, y):
                continue
            d = y - edge
            st = (5.6 if d < 1.2 else 4.8) - 0.1 * d
            st += 0.35 * math.sin(x / 5.0 + y * 0.8) * noise(x // 6, y // 3, 9)
            st -= 1.0 * max(0.0, math.hypot((x - 32) / 34.0, (y - N) / 14.0 + 0.1) - 0.6)
            pl.put(x, y, M('snow', st, 0.9))


def trees(v):
    """Snowy pines along the far bank, taller in the art version where the sky is free, with
    a darker row of the wood behind them."""
    lift = 6 if v.art else 0
    for (cx, h, w, seed) in ((7, 9, 6, 11), (21, 8, 6, 12), (26, 10, 7, 13), (42, 10, 6, 14), (50, 8, 6, 15),
                             (57, 9, 6, 16)):
        wk.pine(v, cx, H - 1, h + lift // 2, w, snowy=0.35, seed=seed, base=0.6)
    for (cx, h, w, seed) in ((2, 13, 9, 1), (13, 9, 7, 2), (29, 10, 7, 3), (34, 12, 8, 4), (39, 9, 6, 5),
                             (45, 11, 7, 6), (62, 12, 8, 7)):
        extra = lift if cx in (2, 34, 62) else lift // 2
        wk.pine(v, cx, H, h + extra, w + (2 if extra else 0), seed=seed, base=1.6)


def dim_snow(v, by=2.2, above=H):
    """Night on the snow that sits on roofs and boughs (the kit paints it moonlit): take it
    down `by` steps above row `above`."""
    for (x, y), p in list(v.base.px.items()):
        if p[0] == 'm' and p[1] == 'snow' and y <= above:
            v.base.put(x, y, M('snow', p[2] - by, p[3]))


def far_house(v, x0=40, x1=44):
    """A farther house glimpsed between the pines: a dark gable, its roof in snow, one
    window lit. Returns the window's centre."""
    pl = v.base
    for y in range(H - 5, H + 1):
        for x in range(x0, x1 + 1):
            pl.put(x, y, M('timber', 1.6 + (0.4 if x < x0 + 2 else 0), 0.7))
    for i, y in enumerate(range(H - 6, H - 9, -1)):
        for x in range(x0 - 1 + i, x1 + 2 - i):
            pl.put(x, y, M('snow', 5.0 + 0.6 * (x < (x0 + x1) / 2), 0.9))
    for (x, y, c) in ((x0 + 1, H - 3, wk.LAMP[2]), (x0 + 2, H - 3, wk.LAMP[3]),
                      (x0 + 1, H - 2, wk.LAMP[3]), (x0 + 2, H - 2, wk.LAMP[4])):
        pl.put(x, y, C(c))
    return (x0 + 1.5, H - 2.5)


# ---- the ice

def tree_tops(v):
    """For each column, the highest row of something standing on the far bank (for its mirror image)."""
    tops = {}
    for x in range(N):
        for y in range(16, H + 1):
            p = v.base.get(x, y)
            if p is not None:
                tops[x] = y
                break
    return tops


def paint_ice(v, windows):
    """The ice: dark and clear, a little lighter toward the far bank; the pines and
    cottages mirrored softly under the bank, the rose of the sky between them, the
    lit windows dabbed gold, and the rings the skaters have cut."""
    pl = v.base
    cx, cy, rx, ry = POND
    tops = tree_tops(v)
    scratches = rings()
    sky_rose = {}
    for x in range(N):
        for y in range(int(SHORE) + 1, N):
            if not in_pond(x, y):
                continue
            t = (y - SHORE) / (cy + ry - SHORE)
            st = 3.6 - 1.8 * t
            down = y - SHORE
            top = tops.get(x, H)
            mirror_len = (SHORE - top) * 0.6
            if down < mirror_len:
                st -= 1.4 * (1 - 0.5 * down / max(1, mirror_len))       # the far bank's reflection
            else:
                ym = SHORE - down / 0.6
                warm = max(0.0, min(1.0, (ym - 28) / 9.0))
                sky_rose[(x, y)] = 0.55 * warm * (1 - t)
            st += scratches.get((x, y), 0.0)
            pl.put(x, y, M('ice', st, 0.45))
    for (wx, wy) in windows:
        for i, (dy, c) in enumerate(((1, wk.LAMP[2]), (2, wk.LAMP[3]), (4, wk.LAMP[4]))):
            y = int(SHORE) + dy + 1
            if in_pond(int(wx), y):
                pl.put(int(wx), y, C(mix(c, '#1C364E', 0.35 + 0.15 * i)))
    return sky_rose


def rings():
    """The rings the skaters have cut in the ice: a few loose ellipses about their loop,
    each scored faintly and broken. Returns {(x, y): ramp steps to add}."""
    lx, ly, lrx, lry = LOOP
    out = {}
    for i, (drx, dry, dx, s) in enumerate(((0.0, 0.0, 0, 1.2), (2.5, 1.2, 1, 0.9), (-2.0, -1.0, -1, 0.9),
                                           (5.0, 2.2, 2, 0.7), (-4.0, -1.8, 0, 0.6))):
        for j in range(720):
            a = 2 * math.pi * j / 720
            x = int(round(lx + dx + (lrx + drx) * math.cos(a)))
            y = int(round(ly + 0.6 + (lry + dry) * math.sin(a)))
            if noise(int(a * 6), i, 31) < 0.4:
                continue
            out[(x, y)] = max(out.get((x, y), 0.0), s)
    return out


def reflections(v, lamps, length=10):
    """The far lanterns mirrored in the ice: a narrow gold streak below each, brightest
    under the bank and fading toward us, breathing with its flame. Drawn over the ice
    as their own light layer so they stay gold."""
    out = [dict() for _ in range(v.n)]
    y0 = int(SHORE) + 1
    for (x0, fl) in lamps:
        for k in range(v.n):
            f = fl(k)
            for d in range(length):
                y = y0 + d
                if not in_pond(x0, y):
                    continue
                t = d / length
                if d > 2 and (d + k // 2 + x0) % 4 == 0:
                    continue                      # the streak breaks up and shimmers as it comes toward us
                lv = f * (1 - t) ** 1.3
                for x, share in ((x0, 1.0), (x0 + (1 if (d + k // 3) % 3 == 1 else -1), 0.45)):
                    a = lv * share
                    if a < 0.28 or d < 2 and share < 1:
                        continue
                    ice = v.colour(v.base.get(x, y), x, y, k)
                    out[k][(x, y)] = mix(ice, wk.LAMP[1] if a > 0.75 else wk.LAMP[2] if a > 0.55 else wk.LAMP[3],
                                         min(1.0, 0.35 + 0.7 * a))
    return out


def string_of_lights(n, a, b, sag=5.0, every=3, colours=('#FFD27A', '#FF7A5A', '#9AE0FF', '#FFE7A8', '#8CFF9A')):
    """A string of festive bulbs hung between two posts: the wire sagging between `a` and `b`,
    a bulb every `every` px, each glowing and dimming in turn so light seems to chase along it.
    Returns (n frames of bulbs, the wire's pixels)."""
    (x0, y0), (x1, y1) = a, b
    wire, bulbs = [], []
    for x in range(x0, x1 + 1):
        t = (x - x0) / (x1 - x0)
        y = int(round(y0 + (y1 - y0) * t + sag * 4 * t * (1 - t)))
        if (x - x0) % every == every // 2:
            bulbs.append((x, y + 1))
        wire.append((x, y))
    out = [dict() for _ in range(n)]
    for i, (x, y) in enumerate(bulbs):
        c = colours[i % len(colours)]
        for k in range(n):
            u = (k / n * 2 - i / len(bulbs)) % 1.0
            lv = 0.6 + 0.4 * math.cos(2 * math.pi * u)
            out[k][(x, y)] = mix('#2A2438', c, 0.5 + 0.5 * lv)
    return out, wire


# ---- the bench

BENCH = (42, 56, 52, 62)       # x0, x1, backrest top, feet
STEAM = ('#C4CADC', '#A4ACC4', '#868EA8', '#6C7490')


def bench(v):
    """A slatted wooden bench facing us on the near bank, snow along its backrest; on the
    seat a green thermos, two enamel cups and a pair of red mittens. Returns the cups'
    rims (for steam)."""
    pl = v.base
    x0, x1, top, feet = BENCH
    seat = feet - 4
    for x in range(x0, x1 + 1):
        lit = 0.8 * (x - x0) / (x1 - x0)
        if x0 < x < x1:
            pl.put(x, top - 1, M('snow', 6.6 + (0.8 if noise(x, 1, 3) > 0.5 else 0), 0.9))
        pl.put(x, top, M('timber', 4.4 + lit, 0.8))
        pl.put(x, top + 2, M('timber', 4.0 + lit, 0.8))
        pl.put(x, seat, M('timber', 5.6 + lit, 0.9))
        pl.put(x, seat + 1, M('timber', 3.0 + lit, 0.7))
    for x in (x0 + 1, x1 - 1):
        pl.put(x, top + 1, M('timber', 2.2, 0.6))
        pl.put(x, top + 3, M('timber', 2.2, 0.6))
        for y in range(seat + 2, feet + 1):
            pl.put(x, y, M('timber', 2.0 + (0.6 if x == x1 - 1 else 0), 0.6))
    # the thermos, with its cup for a lid
    tx = x0 + 3
    for y in range(seat - 5, seat):
        pl.put(tx, y, M('green', 6.4, 0.8))
        pl.put(tx + 1, y, M('green', 4.4, 0.8))
    pl.put(tx, seat - 6, M('glass', 8.0, 0.8))
    pl.put(tx + 1, seat - 6, M('glass', 6.4, 0.8))
    pl.put(tx, seat - 3, M('ceramic', 7.0, 0.8))
    pl.put(tx + 1, seat - 3, M('ceramic', 5.4, 0.8))
    # two enamel cups, cream with a blue rim and blue with a cream rim
    rims = []
    for (cx, body, rim) in ((x0 + 6, ('ceramic', 7.2), ('ice', 6.4)), (x0 + 9, ('ice', 6.0), ('ceramic', 7.6))):
        pl.put(cx, seat - 1, M(body[0], body[1], 0.8))
        pl.put(cx + 1, seat - 1, M(body[0], body[1] - 1.4, 0.8))
        pl.put(cx, seat - 2, M(rim[0], rim[1], 0.8))
        pl.put(cx + 1, seat - 2, M(rim[0], rim[1] - 1.0, 0.8))
        pl.put(cx + 2, seat - 1, M(body[0], body[1] - 2.2, 0.8))      # the handle
        rims.append((cx, seat - 3))
    # a pair of red mittens with white cuffs, one lying on the seat, one hanging over its edge
    for (x, y, st) in ((x1 - 4, seat - 1, 6.2), (x1 - 3, seat - 1, 5.6), (x1 - 2, seat - 1, 5.0),
                       (x1 - 3, seat + 1, 5.8), (x1 - 3, seat + 2, 5.0), (x1 - 2, seat + 2, 4.6)):
        pl.put(x, y, M('red', st, 0.8))
    pl.put(x1 - 5, seat - 1, M('snow', 8.0, 0.8))
    pl.put(x1 - 3, seat, M('snow', 7.6, 0.8))
    return rims


# ---- the picture

def star_points(v):
    if v.art:
        return [(3, 4), (18, 3), (25, 10), (38, 5), (47, 12), (55, 3), (60, 14), (9, 15), (42, 19), (28, 17)]
    return [(3, 3), (8, 11), (4, 20), (58, 5), (55, 14), (61, 21)]


def paint(v):
    stops = od.dusk_stops(H, last=50)
    glow = (16, H, 30.0, 8.0, '#C8708A', 0.32)
    od.paint_sky(v, stops, glow=glow)
    od.faint_stars(v, [(6, 7), (2, 15), (61, 9), (57, 19)] if not v.art else
                   [(12, 6), (31, 2), (44, 4), (52, 9), (21, 13), (60, 4), (7, 10)])
    if v.art:
        od.crescent(v, 41, 6)
    far_bank(v)
    trees(v)
    win1, _ = od.cottage(v, 16, 25, H, 6, 5, windows=[(17, H - 4, 20, H - 1)], door=(22, 2), seed=1)
    win2, chim = od.cottage(v, 51, 59, H, 6, 4, windows=[(53, H - 4, 56, H - 1)], chimney=57, seed=2)
    windows = win1 + win2 + [far_house(v)]
    near_bank(v)
    sky_rose = paint_ice(v, windows)
    before = set(v.base.px)
    lamps = []
    tall = 14 if v.art else 0
    for (x, base, h, big, seed) in ((8, 42, 10 + tall, False, 1), (36, 41, 10, False, 5), (49, 41, 10 + tall, False, 2),
                                    (3, 61, 15, True, 3), (61, 62, 16, True, 4)):
        glass, centre = od.lantern_post(v, x, base, h, big=big)
        lamps.append((glass, centre, big, wk.flicker(v.n, seed=seed, depth=0.6)))
    rims = bench(v)
    front = {p for p in v.base.px if p not in before and p[1] > 42}     # the bench and the near lanterns
    dim_snow(v)

    # light: the lanterns pool gold on snow and ice; the far ones streak the ice; windows glow
    streaks = []
    for glass, centre, big, fl in lamps:
        od.lamplight(v, centre, 18 if big else 12, 2.2 if big else 1.7, fl, tint=1.35 if big else 1.15)
        if not big:
            streaks.append((centre[0], fl))
    for c in windows:
        od.lamplight(v, (c[0], c[1] + 2), 6, 1.6, None, tint=0.6)
    v.tints.append((lambda x, y, k: sky_rose.get((x, y), 0.0), '#5A2A44'))

    for i, (glass, centre, big, fl) in enumerate(lamps):
        v.anim('flame%d' % i, od.lantern_flames(v.n, glass, fl, centre), role='light', lit=False)
    v.anim('reflections', reflections(v, streaks), role='light', lit=False)
    if v.art:
        bulbs, wire = string_of_lights(v.n, (9, 42 - 10 - tall + 1), (48, 41 - 10 - tall + 1), sag=5.0, every=3)
        for (x, y) in wire:
            v.base.put(x, y, M('slate', 3.4, 0.5))
        v.anim('bulbs', bulbs, role='light', lit=False)
    stars = od.stars_coming_out(v.n, star_points(v))
    v.anim('stars', stars, role='light', lit=False)

    pair = skater_frames(v.n, 0.0, GROWNUP, stride=0, child=CHILDS, side=-6)
    solo = skater_frames(v.n, 0.55, SOLO, stride=1)
    near = {(x + dx, y + dy) for (x, y) in front for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
    if any(p in near for f in pair + solo for p in f):
        raise ValueError('a skater runs into the bench or a lamp post')
    v.anim('pair', pair)
    v.anim('solo', solo)
    cups = []
    for i, (x, y) in enumerate(rims):
        cups.append(od.steam(v.n, x, y, 6 - i, strands=((0, 0.5 * i, 1.0),), amp=0.6, period=10, gap=10,
                             gap_len=3, palette=STEAM))
    st = [{**a, **b} for a, b in zip(*cups)]
    v.anim('steam', wk.spaced(st, [pair, solo]))
    if chim:
        v.anim('smoke', wk.smoke(v.n, chim[0], chim[1] - 1, 9, lean=0.45, puffs=4, width=0.7,
                                 palette=('#5E6484', '#4E5474', '#40466A', '#343A5C')))


if __name__ == '__main__':
    wk.build(SLUG, paint, META, n=FR, speed_ms=SPEED)
