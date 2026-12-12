"""limestone-bay: Limestone Bay, a design of Wild Places (2027-04-18).

The picture. A wooden junk sails across a still jade bay among limestone islands, as in Ha
Long Bay. She is near and large: a dark hull with a raised stern, a low cabin with a lit
window, a lantern at the bow, a helmsman in a conical hat at the tiller, and three tall sails
of russet cloth whose battens spread like the ribs of a fan. The low sun behind her glows
through the cloth. Round her stand steep, rounded towers of pale limestone, dark and undercut
at the waterline and shaggy green on top, in four layers that melt into warm haze; one has a
natural arch. A second junk, small with distance, lies between the islands. The sky is pale
jade above and honey and apricot low down.

The loop, 48 frames at 200 ms (9.6 s), one story with quiet before and after it. A breath of
wind comes: the sails fill (their after edges belly out), the junk glides forward a few whole
pixels (MOVES), a soft ripple spreads from her bow, and the light goes gold on cloth, rock and
haze while her lantern warms; then it all eases back. Her reflection is drawn from the same
picture in the same frame, so it moves with her. Haze drifts between the far islands and one
bird glides there.

The face. The clock and date sit on the still jade sky. The near island stands in the left
side column, the arched one low on the right, and the junk's sails reach up to row 27. The art
version lets the islands tower to the top and the junk grow with them.

How a sail is drawn. Its battens are straight lines from the luff (the short, upright forward
edge) to the leech (the long, curved after edge), closer together at the luff: that is the
fan. Each strip of cloth between two battens is lit along its upper side.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wild_kit as wk  # noqa: E402
from wild_kit import N, mix, noise, smooth, shade, smoothstep  # noqa: E402

SLUG = 'limestone-bay'
FRAMES = 48
SPEED = 200
META = {"title": "Limestone Bay", "category": "nature",
        "description": "A wooden junk with fan-ribbed russet sails glides over a still jade bay among "
                       "limestone islands in late golden light. #halongbay #sailing #pixelart"}

wk.register_ramps({
    # weathered limestone: blue-green grey in the shade, pale and honeyed in the low sun
    'wp_lime': wk.make_ramp(['#23343C', '#4A5F64', '#84928C', '#C3BFA6', '#F6E2B4']),
    # the shaggy growth on the islands' tops: deep green to sunlit moss
    'wp_shag': wk.make_ramp(['#0F2C2C', '#1C4A38', '#37703F', '#75994A', '#C6C463']),
    # russet sailcloth with the sun behind it
    'wp_junksail': wk.make_ramp(['#3E1218', '#6C1C1E', '#9C2E22', '#C44A2C', '#E8763C', '#FBB066']),
})

SKY = [(0, '#9FD3CB'), (12, '#B4DCCB'), (24, '#D3E4C4'), (32, '#F0E0B0'), (38, '#FBD093'), (45, '#F9B877')]
WATER = [(43, '#E9CF97'), (46, '#B4CFA2'), (50, '#76BB9B'), (56, '#3D9885'), (63, '#1E716B')]
HAZE = '#F3D6A4'            # the warm air between the islands
HAZE_HIGH = '#C2DDC6'       # and the jade air higher up
GOLD = '#FFC766'            # what the light turns to at its height
HORIZON = 44                # the far water's edge

# ---- the layouts. An island is a list of towers (centre x, top row, half-width, dome height),
# with the row of its waterline, its distance through the air, and how far down its growth
# comes. W: the junk's waterline; x: the waterline end of her stern at rest.

FACE = dict(
    islands=[
        dict(towers=[(20, 35, 5, 6), (31, 32, 6, 8), (42, 35.5, 5, 6), (59, 39, 3, 4)], foot=44, dist=1.2, growth=0, seed=3),
        dict(towers=[(14, 35, 5, 8), (47, 30, 5.5, 10)], foot=44, dist=0.62, growth=6, seed=5),
        dict(towers=[(62, 20, 4.5, 8), (55, 28, 4.0, 8)], foot=46, dist=0.24, growth=10, seed=7,
             arch=(57.5, 40.5, 3.1)),
        dict(towers=[(-1, 4, 5.5, 10), (3.5, 10, 4.2, 10)], foot=50, dist=0.0, growth=13, seed=11),
    ],
    W=56, x=18.0, size=1.0, far_junk=(9, 44), bird=(13.5, 29, 1.6), mirror=2.4,
)
ART = dict(
    islands=[
        dict(towers=[(19, 27, 5, 8), (27, 19, 5, 10), (37, 26, 6, 8), (59.5, 38, 3.5, 5)], foot=44, dist=1.15, growth=0, seed=3),
        dict(towers=[(35, 25, 4, 8), (45, 11, 5.5, 11)], foot=44, dist=0.62, growth=14, seed=5),
        dict(towers=[(62, 6, 6, 12), (54.5, 21, 4.5, 9)], foot=46, dist=0.22, growth=15, seed=7,
             arch=(58.2, 40.0, 3.3)),
        dict(towers=[(-1, 1, 6.5, 12), (5, 8, 4.4, 11)], foot=50, dist=0.0, growth=15, seed=11),
    ],
    W=56, x=17.4, size=1.12, far_junk=(9, 44), bird=(25, 9, 2.4), mirror=2.5,
)


# ---- the story

def breath(k):
    """The breath of wind and the gold in the light, 0..1: quiet, one slow rise, a hold, one
    slow fall, quiet."""
    return smoothstep((k - 5) / 14.0) * (1 - smoothstep((k - 27) / 15.0))


# The junk changes shape or place only at these frames, three or more apart, so no rib or
# edge ever crosses a pixel twice in half a second: (frame, pixels glided, how full the sails).
MOVES = [(0, 0, 0.0), (7, 0, 0.5), (10, 1, 0.5), (13, 1, 1.0), (16, 2, 1.0), (20, 3, 1.0),
         (30, 2, 1.0), (33, 2, 0.5), (36, 1, 0.5), (40, 0, 0.5), (43, 0, 0.0)]


def sailing(k):
    """(whole pixels the junk has glided, how full her sails are) at frame k."""
    return [(dx, fill) for at, dx, fill in MOVES if at <= k][-1]


def mean(colours):
    """The average of some colours."""
    cs = [wk.rgb(c) for c in colours]
    return wk.hexc([sum(c[i] for c in cs) / len(cs) for i in range(3)])


def held(x, levels=10):
    """A light level held to a few steps, so the picture keeps to a small palette."""
    return round(x * levels) / levels


# ---- islands

def tower_half(T, y, foot, spread=0.4):
    """A tower's half-width at row y: a steep dome, then near-upright cliffs, cut back by the
    sea in the last rows."""
    cx, top, half, dome = T
    t = (y + 0.5 - top) / dome
    if t <= 0:
        return 0.0
    h = half * (1 - (1 - min(1.0, t)) ** 2.3) ** (1 / 2.0)
    h *= 1 + spread * max(0.0, y - top - 3) / 34.0             # broader at the foot: a tower, not a tree
    if y >= foot - 2:
        h -= 1.0
    return h


def island(I):
    """An island's pixels before the air: {(x, y): (colour at rest, how sunlit 0..1)}. The sun
    is low on the right: cliffs are buttresses, each lit on its right side, with a few long
    cracks; the growth is clumps of canopy, each lit at its upper right."""
    seed, foot = I['seed'], I['foot']
    spread = 0.95 if I['dist'] > 0.5 else 0.4               # how much broader its foot is than its crown
    owner = {}
    for T in I['towers']:                                   # the first tower named stands behind
        for y in range(max(0, int(T[1])), foot):
            h = tower_half(T, y, foot, spread)
            jag = (1.9 if I['dist'] < 0.5 else 0.8) * (smooth(y * 1.0, seed, 4.0) - 0.5)
            for x in range(N):
                if T[0] - h + jag <= x + 0.5 <= T[0] + h + jag and h > 0.4:
                    owner[(x, y)] = T
    if 'arch' in I:
        ax, ay, r = I['arch']
        for (x, y) in list(owner):
            lean = ax + 0.22 * (ay - y)                     # a rough, leaning vault
            if abs(x + 0.5 - lean) < r and (y + 0.5 > ay or math.hypot(x + 0.5 - lean, (y + 0.5 - ay) / 1.7) < r):
                del owner[(x, y)]
    out = {}
    for (x, y), T in owner.items():
        cx, top, half, dome = T
        u = (x + 0.5 - cx) / max(1.0, tower_half(T, y, foot, spread))
        face = wk.vnoise(x * 1.0, y * 0.36, 2.6, seed + 2)   # tall facets, not stripes
        step = 5.0 + 2.2 * u + (1.0 if face > 0.6 else -1.5 if face < 0.36 else 0)
        if noise(x // 2, (y + x // 2) // 4, seed + 9) > 0.88:
            step -= 1.6                                     # a hollow
        if not I['growth']:
            step = 5.0 + 1.2 * (u > 0.1)                    # the far rank: two flat tones
        if foot - y <= 2:
            step = 0.5 + 0.5 * (u > 0.3)                    # the undercut, in its own shade
        elif foot - y == 3:
            step -= 1.6
        out[(x, y)] = (shade('wp_lime', round(step * 2) / 2), max(0.0, min(1.0, 0.45 + 0.6 * u)))
    if 'arch' in I:                                         # the arch's inner wall, in shade
        for (x, y) in list(out):
            if (x - 1, y) not in owner and (x - 1 + 0.5 > I['arch'][0]) and y > I['arch'][1] - 6 \
                    and abs(x + 0.5 - I['arch'][0]) < I['arch'][2] + 1:
                out[(x, y)] = (shade('wp_lime', 2.0), 0.1)

    # the growth: a shaggy cap over each crown, running down the cliffs in tongues
    for (x, y), T in owner.items():
        cx, top, half, dome = T
        if not I['growth'] or foot - y <= 3:
            continue
        u = (x + 0.5 - cx) / max(1.0, tower_half(T, y, foot, spread))
        reach = I['growth'] * (0.35 + 0.95 * smooth(x * 1.0 + 7 * cx, seed + 6, 2.6))
        tuft = y > top + reach + 2 and wk.vnoise(x * 1.0, y * 1.25, 2.4, seed + 8) > 0.66
        if y - top > reach and not tuft:
            continue
        # canopies: lit at the upper right, dark below left
        n0 = wk.vnoise(x * 1.0, y * 1.0, 2.7, seed + 5)
        n1 = wk.vnoise(x - 1.0, y + 1.0, 2.7, seed + 5)
        s = 4.4 + 1.5 * u + max(-2.0, min(2.0, 7.0 * (n0 - n1)))
        if y - top > reach - 1.2:
            s -= 1.4                                        # the cap's shaded lower edge
        out[(x, y)] = (shade('wp_shag', round(s)), max(0.0, min(1.0, 0.45 + 0.55 * u)))
    return out


def air(c, dist, y):
    """A colour seen through the bay's warm haze, jade higher up."""
    return wk.aerial(c, dist, mix(HAZE_HIGH, HAZE, smoothstep((y - 12) / 26.0)), 1.0)


# ---- the junk, in her own coordinates: x from the stern's waterline end, y up from the water

def inside_poly(poly, x, y):
    hit = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            hit = not hit
    return hit


def sail(f, tack, foot, luff, height, ribs, fill, glow_, bright=0.0):
    """One fan-ribbed sail: tack (its lower forward corner), the foot's length aft, the luff's
    height, the peak's height, how many strips of cloth. fill 0..1 bellies the leech."""
    tx, ty = tack
    throat = (tx - 0.08 * foot, ty - luff)
    clew, peak = (tx - foot, ty - 0.6), (tx - 0.74 * foot, ty - height)
    belly = foot * 0.22 + 1.5 * fill

    def leech(t):
        b = 4 * t * (1 - t) * belly * (1.15 - 0.3 * t)
        return clew[0] + (peak[0] - clew[0]) * t - b, clew[1] + (peak[1] - clew[1]) * t
    lines = []
    for i in range(ribs + 1):
        t = i / ribs
        a = (tx + (throat[0] - tx) * t, ty + (throat[1] - ty) * t)
        lines.append((a, leech(t)))
    edge = [tack, throat] + [leech(1 - j / 24) for j in range(25)]
    xs, ys = [p[0] for p in edge], [p[1] for p in edge]
    cells = {}
    for y in range(math.floor(min(ys)), math.ceil(max(ys)) + 1):
        for x in range(math.floor(min(xs)), math.ceil(max(xs)) + 1):
            px, py = x + 0.5, y + 0.5
            if not inside_poly(edge, px, py):
                continue
            # v: which strip, counting from the foot
            v = ribs - 0.01
            for i in range(ribs):
                (ax, ay), (bx, by) = lines[i + 1]
                if (by - ay) * (px - ax) - (bx - ax) * (py - ay) < 0:   # below rib i + 1
                    (cx, cy), (dx, dy) = lines[i]
                    d1 = abs((by - ay) * (px - ax) - (bx - ax) * (py - ay)) / math.hypot(bx - ax, by - ay)
                    d0 = abs((dy - cy) * (px - cx) - (dx - cx) * (py - cy)) / math.hypot(dx - cx, dy - cy)
                    v = i + d0 / max(1e-6, d0 + d1)
                    break
            u = (tx - px) / (foot + belly)                  # 0 at the luff, 1 at the leech
            cells[(x, y)] = (u, v)
    top = min(y for _, y in cells)
    if sum(1 for _, y in cells if y == top) < 2:            # no lone pixel at the peak
        cells = {q: c for q, c in cells.items() if q[1] > top}
    for (x, y), (u, v) in cells.items():
        part = v - math.floor(v)
        s = 3.3 + 2.0 * math.sin(math.pi * min(1.0, 0.15 + 0.8 * u)) * (0.8 + 0.5 * fill) + bright
        s += 0.9 if part > 0.5 else -0.2
        s += 1.3 * glow_
        f[(x, y)] = ('sail', s)
    for i, ((ax, ay), (bx, by)) in enumerate(lines):        # the ribs: bamboo, dark against the sun
        steep = abs(by - ay) > abs(bx - ax)
        for (x, y) in cells:
            px, py = x + 0.5, y + 0.5
            off = (px - (ax + (bx - ax) * (py - ay) / ((by - ay) or 1e-6))) if steep else \
                (py - (ay + (by - ay) * (px - ax) / ((bx - ax) or 1e-6)))
            if -0.5 <= off < 0.5:
                f[(x, y)] = ('sail', 2.3 + 1.4 * glow_)
    return lines


WOOD = {'rail': '#D79A5A', 'top': '#84492B', 'plank': '#5E3226', 'low': '#42231F', 'wet': '#2A1A20',
        'mast': '#4A2A20', 'roof': '#C49A5E', 'roof2': '#8C6238', 'wall': '#5A3022'}
CREW = {'h': '#CF9440', 'H': '#8E5C28', 'f': '#B4764E', 'b': '#27405A', 'B': '#1A2C44'}
LAMP = ('#F08A34', '#FFF4B8')


def junk(L, fill, gold):
    """The junk's pixels {(x, y): colour} in panel coordinates at rest."""
    S, W, X = L['size'], L['W'], L['x']
    ln = 31 * S                                             # her length on the water
    f = {}

    def deck(t):
        """The rail's height above the water along her length, 0 the stern .. 1 the bow."""
        stern = 5.2 * smoothstep((0.34 - t) / 0.2)
        bow = 3.2 * max(0.0, (t - 0.62) / 0.38) ** 1.7
        return (4.6 + stern + bow) * (0.5 + 0.5 * S)

    # masts, behind the cloth
    def mast(x, up, down):
        for y in range(int(round(W - up)), int(round(W - down))):
            f[(int(round(X + x)), y)] = ('flat', WOOD['mast'])
    mast(7.4 * S, 24.5 * S, 6)
    mast(18.8 * S, 28.2 * S, 4)
    mast(28.4 * S, 24.0 * S, 5)
    sail(f, (X + 9.6 * S, W - 11.0 * S), 6.6 * S, 7.8 * S, 14.6 * S, 4, fill, gold, -0.3)
    sail(f, (X + 21.8 * S, W - 7.4 * S), 8.7 * S, 12.2 * S, 21.4 * S, 5, fill, gold, 0.2)
    sail(f, (X + 31.2 * S, W - 8.6 * S), 6.4 * S, 8.6 * S, 16.2 * S, 4, fill, gold, 0.0)

    # the cabin, low between the mizzen and the main
    cx0, cx1 = int(round(X + 9.5 * S)), int(round(X + 19 * S))
    base = int(round(W - 4.6 * S))
    for x in range(cx0, cx1 + 1):
        for y in range(base - 2, base + 1):
            f[(x, y)] = ('flat', WOOD['wall'])
        if cx0 < x < cx1:
            f[(x, base - 3)] = ('flat', WOOD['roof'])
    for x in (cx0 - 1, cx0, cx1, cx1 + 1):
        f[(x, base - 2)] = ('flat', WOOD['roof2'])
    for x in (cx0 + 2, cx0 + 3, cx1 - 3, cx1 - 2):
        f[(x, base - 1)] = ('flat', mix('#E79A48', '#FFDF8A', gold))

    # the hull
    for x in range(int(X - 5 * S), int(X + ln + 7 * S)):
        for y in range(W - 20, W):
            up = W - (y + 0.5)                              # height above the water
            x0 = X - 0.34 * up
            x1 = X + ln - 1 + 0.62 * up
            if not x0 <= x + 0.5 <= x1:
                continue
            t = (x + 0.5 - (X - 3 * S)) / (ln + 6 * S)
            top = deck(t)
            if up > top:
                continue
            d = top - up
            part = 'rail' if d < 1 else 'wet' if up < 1 else 'top' if d < 2 else 'low' if up < 2 else 'plank'
            c = WOOD[part]
            if part in ('rail', 'top', 'plank'):
                c = mix(c, GOLD, 0.16 * t + 0.14 * gold)
            f[(x, y)] = ('flat', c)

    # the helmsman at the tiller, on the stern
    sx = int(round(X - 1.4 * S))
    sy = int(math.floor(W - deck(0.06))) - 0
    for j, row in enumerate(['.h..', 'hhH.', '.f..', 'bb..', 'bBb.', 'bB..']):
        for i, ch in enumerate(row):
            if ch in CREW:
                f[(sx + i, sy - 6 + j + 0)] = ('flat', CREW[ch])

    # the lantern at the bow
    bx = int(round(X + ln + 2.6 * S))
    by = int(math.floor(W - deck(0.97)))
    for y in range(by - 2, by + 1):
        f[(bx, y)] = ('flat', WOOD['mast'])
    f[(bx, by - 6)] = ('flat', WOOD['mast'])
    for dx in (-1, 0, 1):                                   # red paper round the flame, under a dark cap
        f[(bx + dx, by - 5)] = ('flat', WOOD['mast'])
        for y in (by - 4, by - 3):
            f[(bx + dx, y)] = ('lamp', gold) if dx == 0 else ('flat', mix('#B8301E', '#F0702C', gold))
    out = {}
    for q, (kind, c) in f.items():
        out[q] = c if kind == 'flat' else mix(*LAMP, 0.25 + 0.75 * c) if kind == 'lamp' \
            else shade('wp_junksail', round(c * 2) / 2)
    return out, (bx, by - 3), int(X + ln)


# The far junk: three small sails and a hull, seen through the haze.
FAR_JUNK = ["..s...",
            ".ss.s.",
            ".ss.ss",
            "sss.ss",
            "hhhhhh",
            ".hhhh."]


def paint(v):
    L, n = (ART if v.art else FACE), v.n
    W = L['W']

    def clear(x, y):
        return v.art or not wk.near_calm(x, y)

    # ---- the still bay, at rest and with the light at its height
    def scene(g):
        """The sky, the islands and their reflections with the light at g (0 rest, 1 gold)."""
        f = {}
        for y in range(N):
            for x in range(N):
                if y < HORIZON:
                    c = wk.stops_colour(SKY, y)
                    d = math.hypot((x - 34) / 1.5, y - 43)
                    a = 0.5 * max(0.0, 1 - d / 24.0) + 0.3 * g * smoothstep((y - 28) / 10.0)
                    c = mix(c, '#FFE3A0', a if y > 27 or v.art else 0)
                else:
                    c = wk.stops_colour(WATER, y)
                    c = mix(c, '#FFD98E', (0.16 + 0.16 * g) * max(0.0, 1 - abs(x - 34) / 30.0) * max(0.0, 1 - (y - 44) / 16.0))
                f[(x, y)] = c
        for I, px in zip(L['islands'], lands):
            foot = I['foot']
            col = {q: mix(air(c, I['dist'], q[1]), GOLD, (0.10 + 0.22 * g) * lit)
                   for q, (c, lit) in px.items()}
            f.update(col)
            for y in range(foot, N):                        # the long soft reflection
                j = y - foot
                sway = (0, 0, 1, 0, -1, 0, 0, 1, 1, 0, -1, -1, 0)[j % 13]
                fade = max(0.0, 0.62 - 0.018 * j)
                for x in range(N):
                    cs = [col.get((x + sway + i, foot - 2 - int(1.4 * j) + h)) for i in (-1, 0, 1) for h in (-1, 0, 1)]
                    cs = [c for c in cs if c]
                    if len(cs) > 4:
                        f[(x, y)] = mix(f[(x, y)], mix(mean(cs), '#1F7A70', 0.45), fade)
        return f

    lands = [island(I) for I in L['islands']]
    cache = {}

    def bay(g):
        if g not in cache:
            cache[g] = scene(g)
        return cache[g]

    front = set()                                           # what the haze passes behind
    for I, px in zip(L['islands'], lands):
        if I['dist'] < 0.4:
            front |= set(px)

    # ---- the haze between the far islands
    cells = [(x, y) for y in range(33, HORIZON) for x in range(N) if clear(x, y) and (x, y) not in front]
    haze = wk.mist(n, cells, lambda x, y: 0.5 * math.sin(math.pi * (y - 32) / 12.5) * (0.4 + 0.6 * smooth(x, 61, 9.0)),
                   wavelength=26.0, drift=1, seed=17, width=0.85)

    bx0, by0, reach = L['bird']
    path = [(round(bx0 + reach * math.sin(2 * math.pi * k / n - 1.2)), by0 + 0.5) for k in range(n)]

    def with_junk(f, k, g, dx, fill):
        """Frame k's bay with the junk in it: her reflection from the same picture, the ripple
        from her bow, and her lantern's glow."""
        f = dict(f)
        ship, lamp, bow = junk(L, fill, g)
        ship = {(x + dx, y): c for (x, y), c in ship.items()}
        for y in range(W, N):
            j = y - W
            sway = (0, 0, 0, 1, 0, -1, 0)[j % 7]
            for x in range(N):
                c = ship.get((x + sway, W - 1 - int(j * L['mirror'])))
                if c:
                    f[(x, y)] = mix(f[(x, y)], mix(c, '#3A1C2A', 0.2), 0.9 - 0.035 * j)
        for start in (9, 23):
            age = k - start
            if 0 <= age < 22:
                r = 2.0 + age * 0.85
                a = 0.36 * math.sin(math.pi * (age + 1) / 23.0)
                cx = bow + sailing(start)[0] + 1
                for y in range(W, N):
                    for x in range(N):
                        d = math.hypot(x + 0.5 - cx, (y + 0.5 - W) * 2.6)
                        w = max(0.0, 1 - abs(d - r) / 1.9)
                        if w > 0:
                            f[(x, y)] = mix(f[(x, y)], '#DDF0C8', a * w)
        for (x, y), c in ship.items():
            if 0 <= x < N and 0 <= y < N:
                f[(x, y)] = c
        lx, ly = lamp[0] + dx, lamp[1]                      # the lantern's glow on the air round it
        for y in range(ly - 5, ly + 6):
            for x in range(lx - 6, min(N, lx + 6)):
                d = math.hypot(x + 0.5 - lx, y + 0.5 - ly)
                if 1.5 < d < 5:
                    f[(x, y)] = mix(f[(x, y)], '#FFC050', (0.12 + 0.36 * g) * (1 - d / 5))
        return f

    frames = []
    for k in range(n):
        b = breath(k)
        g = held(b)
        f = wk.lay_veil(bay(g), haze[k], '#FFE9BF')
        if not v.art:                                       # the sky by the clock never changes
            still = bay(0.0)
            for q in still:
                if wk.near_calm(*q):
                    f[q] = still[q]

        # the far junk and its reflection
        fx, fy = L['far_junk']
        for j, row in enumerate(FAR_JUNK):
            for i, ch in enumerate(row):
                if ch != '.':
                    c = air('#B4472C' if ch == 's' else '#5A3A30', 0.28, 40)
                    f[(fx + i, fy - 5 + j)] = c
                    q = (fx + i, fy + 6 - j)
                    f[q] = mix(f[q], c, 0.3)

        # the bird, far off
        under = f
        for q, c in wk.glider(n, ['kk.kk', '..k..'], [path[k]], {'k': '#5E6E68'}, lambda x, y: under[(x, y)],
                              keep=clear)[0].items():
            f[q] = c

        # the junk; in the frame before she moves she is halfway between the two places
        here, after = sailing(k), sailing((k + 1) % n)
        now = with_junk(f, k, g, *here)
        if after != here:
            then = with_junk(f, k, g, *after)
            now = {q: c if c == then[q] else mix(c, then[q], 0.5) for q, c in now.items()}
        f = now
        frames.append(f)

    for (x, y), c in frames[0].items():
        v.back.put(x, y, wk.C(c))
    if not v.art:
        frames = [{q: c for q, c in f.items() if v.free(*q)} for f in frames]
    wk.press(v, frames, 'breath', role='anim')


if __name__ == '__main__':
    _, problems, code = wk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED,
                                  background={"gradient": [SKY[0][1], SKY[2][1]]},
                                  skies={"the bay's sky": SKY})
    KEYS = (0, 13, 24, 36)
    wk.review(SLUG, face_keys=KEYS, art_keys=KEYS)
    wk.panel_view(SLUG, 24, 'panel-peak.png')
    wk.crop_view(SLUG, (8, 26, 63, 63), range(4, 44, 8), 'face', scale=6, name='crop-face.png')
    wk.crop_view(SLUG, (8, 18, 63, 63), range(4, 44, 8), 'art', scale=6, name='crop-art.png')
    wk.finish(problems, code)
