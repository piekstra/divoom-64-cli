"""inlet-train: Train along the Inlet, the eleventh of Alaska. A long tidal inlet in the low gold of evening. Steep dark green
mountains, snow in their gullies, fall straight into calm silver water, with gold mudflats along the edge. A railway
runs on a narrow shelf between the rock and the sea, in a long S from a far headland to the near edge.

The story, once a loop: the inlet lies still. A passenger train comes round the far headland, small at first, follows
the curve along the shelf and grows as it nears, its windows laying slow light on the water. A white whale rises in the
channel, then two more beside it, as if to watch. A child waves from the glass dome in the middle of the train. The last
coach leaves at the near edge, the belugas slide under, and the water settles as the loop joins.

The train is our own: wine red with a cream roof and one thin cream line, an engine and four coaches. It is drawn column by
column. The track never turns back on itself, so each column of the panel has one place on the track, and the train's
height there never changes: a pixel sees the same row of every coach go by. That is what keeps it from blinking. The
windows are one long band of soft light in each coach, so that only the gap between two coaches passes, one each 0.7 s.
The child and its hand are never darker than the glass, and the glass is lighter than the forest, for the same reason.
The train moves on every frame; its reflection, the water and the whales change on even frames only."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alaska_kit as ak  # noqa: E402
from alaska_kit import N, mix, noise, tone, vnoise  # noqa: E402

SLUG = 'inlet-train'
META = {"title": "Train along the Inlet", "category": "nature",
        "description": "A passenger train curves along a tidal inlet under steep green mountains, and white whales rise "
                       "to watch it pass. #alaska #train #pixelart"}

ak.register_ramps({
    'ak_inlet_slope': ak.make_ramp(['#12262E', '#1D4038', '#3A6240', '#7E8E48', '#DCC46C']),
    'ak_inlet_mud': ak.make_ramp(['#5A4A48', '#8C7050', '#BC985C', '#E4C47C', '#FCE8B0']),
    'ak_inlet_water': ak.make_ramp(['#2C5468', '#4C7C90', '#7CA6B4', '#B4CCCC', '#F2E6C4']),
})
SKY = [(0, '#D6DCD2'), (12, '#EEE0BC'), (26, '#FADDA2'), (36, '#FFD68C'), (63, '#FFD68C')]
HAZE = '#EED3A4'

# ---- the track: (column, row of the rail), from the far headland to the near edge

FAR_SHORE = {True: 31, False: 36}
WAY = {True: [(-6, 33), (10, 33), (22, 33.8), (30, 35.8), (35, 39.2), (39, 43.4), (46, 47.2), (56, 49.6), (76, 51.4)],
       False: [(-6, 38), (10, 38), (22, 38.8), (30, 40.6), (35, 43.8), (39, 47.8), (46, 51.6), (56, 54.2), (76, 56)]}


def along(art):
    """For each column: (row of the rail, the train's height there in px, the distance along the track, counted in train's
    heights, so that a coach is as many units long near by as far away)."""
    pts = [p for p in ak.curve(WAY[art], 60)]
    first, rows = WAY[art][0][1], {}
    dist, out, last = 0.0, {}, pts[0]
    for x, y in pts:
        h = 3 + (y - first) * 0.38
        dist += math.hypot(x - last[0], y - last[1]) / h
        last = (x, y)
        rows.setdefault(round(x), []).append((abs(x - round(x)), y, h, dist))
    for x, near in rows.items():
        out[x] = min(near)[1:]
    return out


TRACK = {art: along(art) for art in (True, False)}


def rail(x, art):
    return round(TRACK[art][x][0])


def tall(x, art):
    return rail(x, art) - round(TRACK[art][x][0] - TRACK[art][x][1])


def tide(x, art):
    """The water's level under the rail at column x: the shelf is a low bank of rock."""
    y, h, _ = TRACK[art][x]
    return round(y + 0.6 + 0.26 * h)


def edge(x, art):
    """The last row of mud: flats fill the bay, and thin out round the headlands."""
    if x < POINT:
        return FAR_SHORE[art]
    bay = math.exp(-((x - 34) / 7) ** 2) * 5.2 + math.exp(-((x - 62) / 8) ** 2) * 1.4
    return tide(x, art) + round(bay + 2.2 * vnoise(x, 2, (3.4, 1), 14))


POINT = 5           # the far headland's tip


# ---- what stands still

def slopes(mountains, base, air, seed, steep=0.95):
    """Steep green mountains down to base(x). mountains: [((summit's column, row), rows of snow at its top, gullies)].
    Each gully is (how many columns it goes left for each row down, the row under the summit where it starts, where it
    ends, its width), and holds a tongue of snow. Between two gullies stands a spur, its left side in the sun."""
    out = {}

    def crest(m, x):
        (sx, sy), *_ = m
        return sy + abs(x - sx) * steep + 2.2 * (vnoise(x, sx, 2.2, seed) - 0.4) * (x != sx)
    for x in range(N):
        own = min(mountains, key=lambda m: crest(m, x))
        (sx, sy), cap, gullies = own
        ways = sorted([g[0] for g in gullies] + [1.6, -1.6], reverse=True)
        for y in range(max(0, round(crest(own, x))), base(x) + 1):
            down = y - sy + 1.5
            bend = (vnoise(y, sx, 4.5, seed + 3) - 0.5) * 3.2
            way = (sx - x + bend * min(1, down / 9)) / down
            i = max(0, min(len(ways) - 2, sum(w > way for w in ways) - 1))
            across = (ways[i] - way) / (ways[i] - ways[i + 1])           # 0 at the spur's sunny side, 1 at its shaded one
            sunny = way > -0.05
            grain = vnoise(x + 0.6 * down * (1 if sunny else -1), y * 0.4, 1.9, seed + 5) - 0.5
            white = down < cap * (0.75 + 0.9 * vnoise(way * 9, 0, 1.0, seed + 7)) + 1.5
            for g, first, last, width in gullies:
                w = width * (1 - 0.65 * (down - first) / (last - first))
                white = white or (width and first <= down <= last and abs(way - g) * down < w / 2 + 0.25 * grain)
            light = 1 - across
            if white and sunny:
                c = tone('ak_snow_sun', 6.4 + 3.0 * (light > 0.4) + 0.8 * grain)
            elif white:
                c = tone('ak_snow_shade', 4.0 + 3.2 * (light > 0.5) + 1.6 * grain)
            elif down < cap + 5 and grain > -0.1:
                c = tone('ak_rock', (5.4 if sunny else 2.4) + 1.6 * (light > 0.5))
            else:
                step = 7.9 if light > 0.62 else 5.5 if light > 0.3 else 3.5
                c = tone('ak_inlet_slope', (step if sunny else 0.55 * step) + 1.5 * grain - 0.045 * max(0, down - 8))
            out[(x, y)] = ak.hazed(c, air[0] + (air[1] - air[0]) * max(0, down) / max(1, base(x) - sy), HAZE)
    return out


NEAR_GULLIES = [(0.72, 4, 5, 0), (0.56, 3, 25, 3.0), (0.36, 6, 17, 1.8), (0.2, 4, 31, 3.2), (0.02, 9, 22, 2.0), (-0.35, 3, 26, 3.0)]
SHOULDER = [(0.8, 4, 5, 0), (0.4, 3, 9, 1.4), (0.05, 4, 5, 0), (-0.4, 4, 5, 0)]
FAR_GULLIES = [(0.75, 4, 5, 0), (0.5, 3, 15, 2.2), (0.14, 3, 12, 2.4), (-0.4, 3, 13, 2.0)]


def behind(art):
    """Sky, mountains, the shelf with its rails, and the mud."""
    f, far = ak.ground(SKY), FAR_SHORE[art]
    for (x, y), c in list(f.items()):                   # the sun is low, off the left edge
        f[(x, y)] = mix(c, '#FFF4CC', 0.75 * max(0, 1 - math.hypot(x + 3, (y - far + 9) * 1.2) / 34) ** 1.3)

    def foot(x):
        return rail(x, art)
    if art:
        ak.lay(f, ak.far_range([(9, 19), (-4, 22), (21, 25)], far, snowline=28, air=(0.25, 0.66), slope=0.62, haze=HAZE))
        ak.lay(f, slopes([((31, 12), 3, FAR_GULLIES)], lambda x: max(far, foot(x)), (0.22, 0.42), 6, 0.95))
        ak.lay(f, slopes([((56, 1), 4, NEAR_GULLIES)], foot, (0.0, 0.1), 4, 1.12))
    else:
        ak.lay(f, ak.far_range([(1, 19), (14, 30), (24, 29)], far, snowline=31, air=(0.3, 0.7), slope=0.75, haze=HAZE))
        ak.lay(f, slopes([((29, 26), 1, FAR_GULLIES)], lambda x: max(far, foot(x)), (0.22, 0.4), 6, 0.6))
        ak.lay(f, slopes([((47, 28), 0, SHOULDER)], foot, (0.06, 0.16), 5, 0.8))
        ak.lay(f, slopes([((63, 6), 4, NEAR_GULLIES)], foot, (0.0, 0.1), 4, 1.5))
    for x in range(POINT + 6, N):                       # spruces at the mountain's foot, behind the rails
        h = TRACK[art][x][1]
        f[(x, rail(x, art) - 1)] = ak.hazed(tone('ak_spruce', 1.4), 0.22 * max(0, 1 - h / 8), HAZE)
        if x % 5 == 0 or noise(x, 5, 3) < 0.6:
            ak.lay(f, {p: c for p, c in ak.spruce(x, rail(x, art) - 1, max(2, round(h * (0.55 + 0.6 * noise(x, 9, 4)))),
                                                  tones=(0.9, 4.4), far=0.22 * max(0, 1 - h / 8), haze=HAZE, seed=x).items()
                       if p[1] < rail(min(N - 1, max(0, p[0])), art)})
    for x in range(N):
        if x < POINT:
            f[(x, far)] = mix(f[(x, far)], '#FFE8B4', 0.5)
            continue
        y, t, e = rail(x, art), tide(x, art), edge(x, art)
        near = min(1, (TRACK[art][x][1] - 3) / 5)
        f[(x, y)] = mix(tone('ak_rock', 7.2), '#8C7A70', 0.5 * near)             # the rails
        for j in range(y + 1, t + 1):                                          # the bank, its top in the sun
            f[(x, j)] = tone('ak_rock', 4.6 - 1.2 * (j - y) + 2.4 * (vnoise(x, j, (1.8, 1.2), 8) - 0.5))
        for j in range(t + 1, e + 1):                                          # mud, wet and paler at its edge
            creek = vnoise(x + 1.6 * (j - t), j, (4.2, 1.0), 18)                # shallow creeks run across it
            f[(x, j)] = tone('ak_inlet_mud', 7.0 + 1.4 * (j == e) - (2.6 if creek < 0.3 and j < e else 0) + 1.2 * (creek - 0.5))
    ak.lay(f, HEADLAND[art])
    return f


def wet(x, y, art):
    """Whether a pixel is water."""
    return y > edge(x, art) and (x, y) not in HEADLAND[art]


_STILL, _LAKE = {}, {}


def headland(art):
    """The low wooded point that the train comes out from behind."""
    foot, out = tide(POINT + 4, art), {}
    for x, h in enumerate((2, 4, 3, 5, 4, 6, 4, 5, 6, 4, 3, 2)):
        for i in range(h):
            out[(POINT - 1 + x, foot - i)] = ak.hazed(tone('ak_spruce', 2.0 + 2.6 * (i == h - 1) - 0.5 * (x % 3 == 2)), 0.2, HAZE)
    return out


HEADLAND = {art: headland(art) for art in (True, False)}


def mirror_row(x, y, art):
    """The row whose picture lies at (x, y) in the water."""
    level = FAR_SHORE[art] if x < POINT - 1 else tide(x, art)
    return 2 * level + 1 - y


def lake(art):
    """The inlet at rest: what stands above it, upside down, softer and more silver towards us."""
    still, out = _STILL[art], {}
    for y in range(FAR_SHORE[art], N):
        for x in range(N):
            if not wet(x, y, art):
                continue
            j = y - FAR_SHORE[art]
            c, mid = None, edge(x, art) if x >= POINT else FAR_SHORE[art]
            for i, w in ((0, 1), (-1, .5), (1, .33), (-2, .2), (2, .17)):
                q = min(N - 1, max(0, x + i))
                seen = still[(q, max(0, mirror_row(q, y, art)))]
                c = seen if c is None else mix(c, seen, w)
            silver = tone('ak_inlet_water', 6.4 - 0.11 * j + 1.6 * (vnoise(x, y, (11, 1.4), 5) - 0.5))
            out[(x, y)] = mix(c, silver, 0.16 + 0.56 * min(1, (y - mid) / 20))
    return out


def water(f, k, art):
    """Long slow bands of light over the still water, a pair of rows at a time."""
    for (x, y), c in _LAKE[art].items():
        turn = 2 * math.pi * (k / ak.FRAMES + (y // 2) / 4.5 + 0.7 * vnoise(x, y // 2, (16, 2), 9))
        band = math.sin(turn)
        c = _LAKE[art].get((x + round(0.9 * band), y), c)
        f[(x, y)] = mix(c, '#FBEED0' if band > 0 else '#4C8098', 0.13 * abs(band))


# ---- the train. c roof, b red in shade, r red, B lit red, w window, l the cream line,
#      k what is under it, j the gap between two coaches, L the headlamp

TRAIN = {'c': '#F2E6CC', 'b': '#64203A', 'r': '#8C2A3C', 'B': '#B4404C', 'w': '#ECCC94', 'l': '#D8BCA4',
         'k': '#1C1626', 'j': '#48182E', 'L': '#FFF8D8'}
SIDE = {3: 'cBr', 4: 'cwrk', 5: 'cBwrk', 6: 'cBwrbk', 7: 'cBwwrbk', 8: 'cBwwrrbk', 9: 'cBBwwrblk', 10: 'cBBwwrrblk',
        11: 'cBBBwwrrblk'}
ENGINE, COACH = 1.8, 1.9
LONG = [ENGINE] + [COACH] * 4
OUT = POINT + 8                 # the first column where it can be seen
DOME = 2                        # the vehicle in the middle has a glass dome
START, SPEED = 5, 0.55          # the first frame, and how many of its heights the train goes in a frame


def place_on(x, k, art):
    """(vehicle, how far along it from its front, 0..1) at column x, or None."""
    back = TRACK[art][OUT][2] + SPEED * (k - START) - TRACK[art][x][2]
    if back < 0:
        return None
    for i, long in enumerate(LONG):
        if back < long:
            return i, back / long
        back -= long
    return None


# the glass is no lighter than anyone behind it, so that a pixel only grows lighter and then darker as the child goes by
GLASS = {'G': '#DCE4E8', 'g': '#7890A4', 'd': '#8CA0B0'}


def train(k, art):
    """The train at frame k as {(x, y): colour}, and where its windows glow."""
    out = {}
    for x in range(OUT, N):
        at = place_on(x, k, art)
        if not at:
            continue
        i, u = at
        y, h = rail(x, art), tall(x, art)
        ahead = place_on(x + 1, k, art)
        rows = SIDE[h]
        nose = u * LONG[0] * h if i == 0 else 9
        low = (2 if nose < 1.1 else 1 if nose < 2.6 else 0) if h > 6 else int(nose < 1.1 and h > 3)
        for j, ch in enumerate(rows):
            if i == 0 and ch == 'w':                    # the engine: plain red, with one cab window
                ch = 'B' if not 0.16 < u < 0.42 else 'd'
            elif ch == 'w' and (u < 0.07 or u > 0.93 or not place_on(x - 1, k, art)):
                ch = 'r'
            if ahead and ahead[0] != i and not j and h > 6:     # the gap between two coaches
                continue
            if ahead and ahead[0] != i and ch != 'k':
                ch = 'j'
            if j < low:
                continue
            if j == low and low:
                ch = 'c'
            if nose < 1.1 and ch != 'k':
                ch = 'L' if j == low + 1 + (h > 7) or h < 5 and j == low + 1 else 'r'
            out[(x, y - h + j)] = GLASS['d'] if ch == 'd' else TRAIN[ch]
        if i == DOME and 0.14 < u < 0.86 and h > 5:
            line, size = TRACK[art][x][:2]
            high = max(1, y - h - round(line - size * (1.58 if 0.22 < u < 0.78 else 1.32)))
            for j in range(high):
                out[(x, y - h - j)] = GLASS['G' if j == high - 1 else 'g']
    child(out, k, art)
    return out


CHILD = {'h': '#C47E40', 's': '#FFD2AC', 'r': '#F8DC64'}
WAVES = [["hh.s", "ss.r", "rrr."], ["hh..", "ss.s", "rrr."]]        # its hand up, and out to the side


def child(out, k, art):
    """A small child in the dome, whose hand waves once the train is near enough to see it."""
    mid = [x for x in range(N) if (at := place_on(x, k, art)) and at[0] == DOME and at[1] <= 0.6]
    if not mid or tall(mid[0], art) < 7:
        return
    x0, up = mid[0], rail(mid[0], art) - tall(mid[0], art)
    for (x, y), ch in ak.sprite(WAVES[k // 3 % 2], {c: c for c in 'hsr'}, x0, up - 3).items():
        if (x, y) in out:
            out[(x, y)] = CHILD[ch]


def shine(f, k, art):
    """The train upside down in the water, softened along each row, and the light of its windows drawn out below it."""
    seen = {}
    for (x, y), c in train(k, art).items():
        j, lit = mirror_row(x, y, art), c == TRAIN['w']
        seen.setdefault((x, j), ('#F0D298' if lit else '#8A3048', 0.66 if lit else 0.56))
        if lit:
            for i in range(1, tall(x, art) + 1):
                q = (x, mirror_row(x, rail(x, art) - tall(x, art), art) + i)
                if (q[1] // 2) % 2:
                    seen.setdefault(q, ('#F4DCA4', 0.5 * (1 - i / (tall(x, art) + 1))))
    for y in range(FAR_SHORE[art], N):
        slide = round(1.1 * math.sin(2 * math.pi * ((y // 2) / 3.6 + k / 24)))
        for x in range(N):
            near = [seen[q] for i in range(-3, 4) if (q := (x + slide + i, y)) in seen]
            if not near or not wet(x, y, art):
                continue
            c, share = near[0][0], sum(a for _, a in near) / 7
            for i, (other, _) in enumerate(near[1:], 2):
                c = mix(c, other, 1 / i)
            f[(x, y)] = mix(f[(x, y)], c, round(8 * share) / 8)


# ---- the white whales

# Heads to the right. Each letter is a colour and how much of it lies over the water: w white; a the round edge of the back;
# s and q the body just under the surface, so that it melts into the water with no line beneath; e a soft grey eye;
# r a few light pixels of ripple before and behind
BACKS = {'head': ["......awa...",
                  "....qawwwa..",
                  ".r...qsss..r"],
         'rise': ["......awa...",
                  "...awwwwwa..",
                  ".qaawwwwss..",
                  ".qqsssss...r"],
         'long': ["....aawwa...",
                  "..aawwwewa..",
                  ".qssssssss.r",
                  "r.....r....."],
         'tilt': [".....aww....",
                  "..awwwwew...",
                  "aawwwwwws..r",
                  "qqsssss...r."],
         'roll': ["....aww.....",
                  "..awwwwwa...",
                  ".qsssswwws.r",
                  "r....qqsss.."],
         'tail': ["...aa.......",
                  "..awwas..r..",
                  "r..qssssq..."]}
BODY = {'w': ('#FFFEF6', 1), 'a': ('#F4FAF8', 0.62), 'e': ('#8C9CA8', 1), 's': ('#D4E4EA', 0.55), 'q': ('#D4E4EA', 0.3),
        'r': ('#F2F4E4', 0.35)}
# each one: which way it faces, and [(first frame, pose, column, row of the line it lies on)]; None is under water
PODS = [(1, [(12, 'head', 8, 50), (14, 'rise', 9, 50), (16, 'long', 10, 50), (22, 'roll', 11, 50), (24, 'tail', 13, 50),
             (26, None, 0, 0), (30, 'head', 13, 49), (32, 'rise', 14, 49), (34, 'long', 15, 49), (38, 'roll', 16, 49),
             (40, 'tail', 18, 49), (42, None, 0, 0)]),
        (-1, [(20, 'head', 19, 56), (22, 'rise', 18, 56), (26, 'long', 17, 56), (32, 'roll', 16, 56), (34, 'tail', 14, 56),
              (36, None, 0, 0)]),
        (1, [(24, 'head', 1, 59), (26, 'rise', 2, 59), (30, 'tilt', 3, 59), (38, 'roll', 4, 59), (40, 'tail', 6, 59),
             (42, None, 0, 0)])]


def whales(f, worth, k, art):
    """Each one rolls: its round head breaks the water, then the long low back, which slides forward and under."""
    for way, story in PODS:
        if k < story[0][0]:
            continue
        _, pose, x, y = ak.at_frame([(s[0], s) for s in story], k)
        if pose is None:
            continue
        rows = BACKS[pose]
        for (i, j), ch in ak.sprite(rows, {c: c for c in BODY}).items():
            q = (x + (i if way > 0 else 11 - i), y + j - 1 + (not art))
            if q in f and wet(*q, art):
                f[q] = mix(f[q], *BODY[ch])
                worth[q] = ak.EYES if ch == 'e' else ak.HEAD


def frame(k, art):
    if art not in _STILL:
        _STILL[art] = behind(art)
        _LAKE[art] = lake(art)
    f, worth, pose = dict(_STILL[art]), {}, ak.even(k)
    water(f, pose, art)
    shine(f, pose, art)
    cars = train(k, art)
    ak.lay(f, cars)
    worth.update({p: ak.EYES if c in CHILD.values() else ak.HEAD for p, c in cars.items() if p[0] < N})
    ak.lay(f, HEADLAND[art])
    whales(f, worth, pose, art)
    return f, worth


KEYS = [0, 10, 16, 22, 28, 31, 35, 40]

if __name__ == '__main__':
    problems, code = ak.build(SLUG, frame, META, text='dark', keep=[*CHILD.values()])
    ak.review(SLUG, KEYS)
    ak.finish(problems, code)
