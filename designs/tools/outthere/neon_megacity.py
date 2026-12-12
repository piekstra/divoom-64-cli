"""neon-megacity: Neon Megacity, in Film III: Out There.

The picture. A city of our own, seen from high up in one of its street canyons and looking down. Two
huge towers close the picture at both sides, almost black, with wet ledges that run away to the
horizon and neon signs hung on their walls: a cocktail glass, a bowl of noodles, a crescent, a fish,
rings and plain chevrons. Behind them stand blue-violet towers with wet roofs and lit windows, one with
a paper umbrella on its front, and behind those only pale shapes in teal and magenta haze. The wet
street is a ribbon of light far below.

How it is made. The towers are boxes in a real perspective: cast() follows each pixel's line of sight
to the wall, the roof or the street it meets, so that every edge leans towards the same point far
below. The signs, the flying cars, the mist and the rain are painted over that.

Face and art. On the face the towers behind are lower and the mist above them is dark and still, for
the clock. The art version has them at their full height, with a bigger umbrella sign and a second lane of
traffic high up.

The loop, 48 frames at 200 ms. Small cars pass slowly in the far lane, mist drifts and a little rain
falls. Once a loop the near car comes out from behind the left tower, takes the pink of the bowl and then
the blue of the fish on its side, and goes behind the right one. As it passes, the bowl's steam curls and
then the fish moves its tail.
"""
import functools
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outthere_kit as ok  # noqa: E402
from outthere_kit import N, ease, glaze, mix, noise, shine  # noqa: E402

SLUG = 'neon-megacity'
FRAMES, SPEED = 48, 200
META = {"title": "Neon Megacity", "category": "creative",
        "description": "High over a rain-soaked street canyon, a flying car slips between dark towers hung with glowing "
                       "signs. #scifi #neon #pixelart"}

MAGENTA, CYAN, AMBER, GREEN = '#FF4FB4', '#3FE4F4', '#FFB43C', '#B4F03C'
NEAR, MID, FAR = 0, 1, 2

# ---- the city, in the camera's own space: x to the right, y up from the camera, z ahead

FOCAL, PITCH, STREET = 42.0, math.radians(25), 5.2
NEAR_TOWERS = [(-4, -1.05, .5, 2.05, 3), (1.05, 4, .5, 1.95, 3)]
BRIDGE = [(-1.2, 1.2, 4.0, 4.22, -2.66, -2.9)]
# (x from, x to, z from, z to, height of the roof over the camera, and of the foot if it is not the street)
TOWERS = {
    False: NEAR_TOWERS + [(-4, -.85, 2.6, 3.5, -1.15), (.9, 4, 2.3, 3.1, -2.1), (.95, 4, 3.7, 5.2, -1.0), (-4, -.95, 4.1, 5.6, -1.9),
                          (-4, -1, 6.2, 8, -1.1), (1, 4, 6, 8, -1.6), (1.1, 5, 9, 12, -1.4), (-5, -1.1, 9, 12, -2.2)] + BRIDGE,
    True: NEAR_TOWERS + [(-4, -.85, 2.6, 3.5, -.45), (.9, 4, 2.3, 3.1, -2.0), (.95, 4, 3.7, 5.2, .3), (-4, -.95, 4.1, 5.6, -1.6),
                         (-4, -1, 6.2, 8, 1.7), (1, 4, 6, 8, -.3), (1.05, 2.0, 9, 12, 1.95), (-5, -1.1, 9, 12, .4),
                         (-1.7, 1.9, 17, 20, 1.5)] + BRIDGE}


def cast(x, y, towers):
    """What pixel (x, y) sees: (distance, 'side' | 'front' | 'roof' | 'street' | 'sky', tower, (X, Y, Z))."""
    c, s = math.cos(PITCH), math.sin(PITCH)
    u, v = (x - 31.5) / FOCAL, (y - 32) / FOCAL
    way = (u, -v * c - s, c - v * s)
    best = (STREET / -way[1], 'street', None) if way[1] < 0 else (1e9, 'sky', None)
    for i, (x0, x1, z0, z1, top, *foot) in enumerate(towers):
        lo, hi, face = 0.0, 1e9, ''
        for d, a, b, name in ((way[0], x0, x1, 'side'), (way[1], foot[0] if foot else -STREET, top, 'roof'), (way[2], z0, z1, 'front')):
            if abs(d) < 1e-9:
                if not a <= 0 <= b:
                    lo = 2e9
                continue
            t0, t1 = sorted((a / d, b / d))
            if t0 > lo:
                lo, face = t0, name
            hi = min(hi, t1)
        if lo < hi and lo < best[0]:
            best = (lo, face, i)
    return best + (tuple(best[0] * d for d in way),)


# ---- the signs

BOWL = ['..........w..w',
        '.........w..w.',
        '...nnnnnw..w..',
        '..nNNnNwNnwNn.',
        'mmmmmmmmmmmmmm',
        'mddddddddddddm',
        '.mddddddddddm.',
        '..mddddddddm..',
        '...mmmmmmmm...',
        '....mmmmmm....']
FISH = ['....ccccc...',
        '..ccbbbbcc..',
        '.cbbbbbbbbc.',
        'cbwbbbebbbbc',
        '.cbbbbbbbbc.',
        '..ccbbbbcc..',
        '....ccccc...']
TAIL = ['..c', '.cc', 'cbc', '.cc', '..c']
GLASS = ['ggggggggg',
         '.gpppppg.',
         '..gppog..',
         '...ggg...',
         '....g....',
         '....g....',
         '....g....',
         '..ggggg..']
UMBRELLA = {True: ['......m......',
                   '....mmmmm....',
                   '..mmrmrmrmm..',
                   '.mrrmrmrmrrm.',
                   'mrrmrrmrrmrrm',
                   'mmmmmmmmmmmmm',
                   '......a......',
                   '......a......',
                   '......a.a....',
                   '......aaa....'],
            False: ['....m....',
                    '..mmrmm..',
                    '.mrmrmrm.',
                    'mmmmmmmmm',
                    '....a....',
                    '....a.a..',
                    '....aaa..']}
INK = {'m': MAGENTA, 'd': '#7A1C6C', 'n': AMBER, 'N': '#FFDC8C', 'w': '#FFF0DC', 'c': CYAN, 'b': '#1C5C9C', 'e': '#2C80BC',
       'g': GREEN, 'p': '#3C7838', 'o': '#FF6C50', 'r': '#A82C88', 'a': AMBER}


def moon_sign():
    return {(x, y): AMBER for x, y in ok.disc(4, 4, 9) if math.hypot(x - 7.0, y - 2.6) > 3.7}


def rings():
    return {**{q: AMBER for q in ok.ring(4, 4, 9)}, **{q: '#FF7C3C' for q in ok.disc(4, 4, 3)}}


def chevrons():
    return {(x, y + 3 * j + 3 - abs(x - 4)): (CYAN, CYAN, GREEN)[j] for j in range(3) for y in (0, 1) for x in range(1, 8)}


def put(px, x0, y0):
    return {(x + x0, y + y0): c for (x, y), c in px.items()}


def signs_of(art):
    """[(pixels, colour of the light, how far it reaches, phase of its breath)]."""
    umbrella = (11, 3) if art else (43, 27)
    return [(put(ok.sprite(GLASS, INK), 0, 8), GREEN, 8, 0.1),
            (put(moon_sign(), 55, 6), AMBER, 8, 0.45),
            (put(ok.sprite(BOWL, INK), 1, 34), MAGENTA, 13, 0.7),
            (put(ok.sprite(FISH, INK), 49, 37), CYAN, 13, 0.2),
            (put(chevrons(), 2, 51), CYAN, 8, 0.9),
            (put(rings(), 52, 52), AMBER, 8, 0.6),
            (put(ok.sprite(UMBRELLA[art], INK), *umbrella), MAGENTA, 9 if art else 7, 0.3)]


SIGNS = {art: signs_of(art) for art in (False, True)}


# ---- what is still

def glow_of(x):
    """The colour of the lit mist: magenta to the left, teal to the right."""
    return mix('#B0589C', '#4894A8', ease((x - 14) / 36))


def haze(x, y, art):
    """The sky: dark violet high up, and the lit mist low down."""
    if art:
        stops = [(0, '#1A1240'), (12, '#3A286E'), (30, glow_of(x)), (63, '#8C3C84')]
    else:
        stops = [(0, '#160E34'), (14, '#20164A'), (24, '#33235F'), (34, glow_of(x)), (63, '#8C3C84')]
    return ok.stops_colour(stops, y)


def street(p):
    """The wet street, dark, with the light of its shops, pink, amber and teal by turns, along both sides."""
    edge, shop = abs(p[0]) / 0.95, math.floor(p[2] / 0.7)
    light = ('#E8549C', '#F09858', '#C850B0', '#4CA0B8')[int(noise(shop, p[0] > 0, 12) * 4)]
    return mix('#24123E', light, 0.8 * ease((edge - 0.5) / 0.45))


def lit_window(x, i, storey):
    """Whether the middle towers have a light at a column of a storey: pairs of pixels, in short strips."""
    return x % 3 != i % 3 and noise(x // 6, storey, 40 + i) > 0.5 and noise((x - i) // 3, storey, 50 + i) > 0.25


def still(art):
    """The city as it stands: every pixel's colour, how deep it is (NEAR, MID, FAR) and what it shows."""
    towers, f, deep = TOWERS[art], {}, {}
    hung = {(a + i, b + j) for px, *_ in SIGNS[art] for a, b in px for i in (-2, -1, 0, 1, 2) for j in (-2, -1, 0, 1, 2)}
    seen = {(x, y): cast(x, y, towers) for y in range(-1, N + 1) for x in range(-1, N + 1)}
    for y in range(N):
        for x in range(N):
            t, face, i, p = seen[(x, y)]
            q, air = (x, y), haze(x, y, art)
            right, left = seen[(x + 1, y)][2] != i, seen[(x - 1, y)][2] != i
            if face == 'sky':
                c, deep[q] = air, FAR
            elif face == 'street':
                c, deep[q] = mix(street(p), mix('#8C5CA0', '#6C7CB0', ease((x - 22) / 20)), ease((t - 4.8) / 6.5)), FAR
            elif i < 2:     # the near walls: almost black, with wet ledges that run to the horizon
                over, beside = seen[(x, y - 1)], seen[(x - 1 if i else x + 1, y)]
                ledge = any(w[2] == i and w[3][1] // 0.62 != p[1] // 0.62 for w in (over, beside))
                c = '#2A2858' if ledge else '#0D0A22'
                if (right and i == 0) or (left and i == 1):
                    c = '#5C64B4'
                deep[q] = NEAR
            elif len(towers[i]) > 5:    # a covered bridge over the street
                c = '#6474C0' if face == 'roof' else '#C88C70' if x % 5 else '#241A50'
                deep[q] = MID
            else:
                c = {'side': '#15113C', 'front': '#231E5C', 'roof': '#3C4890'}[face]
                over = seen[(x, y - 1)]
                lamp = (i < 6 and face == 'front' and over[2] == i and over[3][1] // 0.4 != p[1] // 0.4
                        and lit_window(x, i, p[1] // 0.4))
                if over[1] == 'roof' and face != 'roof' or over[1] == 'sky':
                    c, lamp = '#8494E0', 0          # the wet edge of a roof
                elif (right if p[0] < 0 else left) and face == 'side':
                    c = '#40408C'
                if lamp and not (left or right) and q not in hung:
                    c = mix(c, '#FFC880' if noise(i, p[1] // 0.4, 9) < 0.55 else '#8CDCF0', 0.8)
                pale = ok.stops_colour([(0, mix('#3A2C70', glow_of(x), 0.3)), (34, glow_of(x)), (63, '#8C3C84')], y)
                c = mix(c, pale, min(0.9, 1 - math.exp(-max(0.0, t - 2.6) / 6.5)))
                deep[q] = MID if i < 6 else FAR
            if deep[q] == FAR or (deep[q] == MID and face == 'side'):      # the light that comes up out of the street
                up = max(0.0, 1 - math.hypot((x - 31.5) / 13, (y - 38) / 19))
                c = mix(c, '#FFA08C', 0.44 * ease(up * 1.1) * (1.0 if deep[q] == FAR else 0.7))
            if not art and deep[q] != NEAR:
                c = mix(air, c, ease((y - 23) / 7))
            f[q] = c
    return f, deep, seen


def light_map(px, reach):
    """How much of a sign's light falls on each pixel, and how much runs down the wet wall below it."""
    out = {}
    cols = {x: max(b for a, b in px if a == x) for x in {a for a, _ in px}}
    for y in range(N):
        for x in range(N):
            if (x, y) in px:
                continue
            d = min(math.hypot(x - a, y - b) for a, b in px)
            v = 0.62 * max(0.0, 1 - d / reach) ** 2
            if x in cols and 0 < y - cols[x] < 14:
                v += (0.2 + 0.5 * noise(x, 3, 5)) * 0.62 * (1 - (y - cols[x]) / 14)
            if v > 0.03:
                out[(x, y)] = v
    return out


VIEWS = {art: still(art) for art in (False, True)}
LIGHT = {art: [light_map(px, reach) for px, _, reach, _ in SIGNS[art]] for art in (False, True)}


def near_tower(x, y, art):
    return VIEWS[art][1][(x, y)] == NEAR


# ---- what moves

def breath(k, phase):
    """A sign's level: it moves between two close levels once a loop."""
    return round((0.5 + 0.5 * math.sin(2 * math.pi * (k / FRAMES + phase))) * 4) / 4


def mist(f, k, art):
    """Two soft banks of mist that drift along the canyon, behind the near towers."""
    deep = VIEWS[art][1]
    for y in range(N):
        band = max(0.0, 1 - abs(y - 41) / 7) * 0.34 + max(0.0, 1 - abs(y - 57) / 6) * 0.22
        if band <= 0 or (not art and y < 29):
            continue
        way = 1 if y < 50 else -1
        for x in range(N):
            if deep[(x, y)] != NEAR:
                w = 0.5 + 0.5 * math.sin(2 * math.pi * (x / 48 - way * k / FRAMES) + y * 0.35)
                glaze(f, (x, y), mix('#C474B4', '#74A8C0', ease((x - 14) / 36)), band * w)


def traffic(f, k, art):
    """The street's own traffic, far below: a stream of white lamps that comes and one of red ones that goes."""
    _, _, seen = VIEWS[art]
    for (x, y), (t, face, _, p) in seen.items():
        if face == 'street' and 0 <= x < N and 0 <= y < N:
            wide = max(0.13, 0.021 * t)
            for mid, colour, way in ((-0.3, '#FFD890', 1), (0.3, '#FF5468', -1)):
                on = max(0.0, 1 - abs(p[0] - mid) / (2 * wide))
                far = ease((t - 4.4) / 3)
                beat = 0.5 + 0.5 * math.sin(2 * math.pi * (p[2] / 0.75 + way * 3 * k / FRAMES))
                fade = 1.0 if art else ease((y - 24) / 6)
                glaze(f, (x, y), colour, fade * on * (0.1 + 0.85 * ((1 - far) * beat ** 2 + far * 0.3 * ease((9 - t) / 3))))


LAMP, REAR = '#FFE8B0', '#FF4048'


def lane(f, k, art, row, way, seed, behind):
    """The far traffic: small cars, each a warm front, a dark body and a red back, evenly apart."""
    deep, trip = VIEWS[art][1], 24
    for j in range(-1, 4):
        mid = j * trip + way * (k / FRAMES) * trip + 7 * seed
        y = row + (j * 5 + seed) % 2
        for dx, colour, share in ((1.5 * way, LAMP, 0.95), (0, '#1C1848', 0.6), (-1.5 * way, REAR, 0.85)):
            for x in range(math.floor(mid + dx) - 1, math.floor(mid + dx) + 3):
                if 0 <= x < N and deep[(x, y)] >= behind:
                    glaze(f, (x, y), colour, share * ok.cover(mid + dx - 0.75, mid + dx + 0.75, x))


CAR = ['..hhhhhhh.....',
       '.hgggiggGh....',
       'hhgggiggGGh...',
       'rhhhhhhhhhhhh.',
       'rbbbbbibbbbbbw',
       '.dddddddddddd.',
       '.uuu.....uuu..']


def car_x(k):
    """The left end of the near car: one and a half pixels a frame, from behind one tower to behind the other."""
    return -2 + (k - 8) * 3 // 2


def car(f, k, art):
    x0, y0 = car_x(k), 45
    if not 0 <= k - 8 <= 34:
        return
    for (x, y), ch in ok.sprite(CAR, {c: c for c in 'gGhbidrwu'}, x0, y0).items():
        if not 0 <= x < N or near_tower(x, y, art):
            continue
        pink, blue = ease(1 - (x - 14) / 17), ease((x - 31) / 15)
        tone = {'h': '#D0D0E8', 'b': '#8888B4', 'i': '#6C6C9C', 'd': '#4A4880', 'g': '#28346C', 'G': '#4C78B0', 'r': REAR, 'w': '#FFF4D0',
                'u': '#7CF0F0'}[ch]
        if ch in 'hbidgG':
            part = {'h': 0.9, 'b': 0.9, 'i': 0.6, 'd': 0.5, 'g': 0.2, 'G': 0.2}[ch]
            lit = {'h': ('#FF90D8', '#A0FCFF'), 'b': ('#F040A4', '#38B4DC')}.get(ch, ('#A82C88', '#1C6CA8'))
            tone = mix(mix(tone, lit[0], round(part * pink * 8) / 8), lit[1], round(part * blue * 8) / 8)
        f[(x, y)] = tone
    for x in range(x0 + 14, x0 + 23):          # its headlight in the wet air
        for y in range(y0 + 1, y0 + 9):
            if 0 <= x < N and not near_tower(x, y, art):
                a = (x - x0 - 13) / 9
                v = max(0.0, 1 - abs(y - y0 - 4.5) / (1.2 + 2.2 * a))
                shine(f, (x, y), '#FFE0A0', 0.6 * v * (1 - a), 0.8)


STEAM = [[(4, 33), (3, 30), (5, 27), (4, 24)], [(4, 33), (5, 30), (3, 27), (5, 24)]]
STEAM_AT = [(0, 0), (15, 1), (20, 0), (25, 1), (30, 0)]
TAIL_AT = [(0, 0), (25, -1), (29, 0), (33, 1), (37, 0)]


def steam(f, k):
    pose = STEAM[ok.held(k, STEAM_AT)]
    for dx, strength in ((0, 0.6), (4, 0.75)):
        done = set()
        for j, (x, y) in enumerate(ok.curve(pose, 8)):
            q = (math.floor(x + dx + 0.5), math.floor(y + 0.5))
            if q not in done:
                done.add(q)
                glaze(f, q, '#FFD0E8', strength * (1 - 0.8 * (33 - y) / 9))


def signs(f, k, art):
    for (px, colour, _, phase), lit in zip(SIGNS[art], LIGHT[art]):
        calm = not art and any(ok.near_calm(*q) for q in px)
        level = 1.0 if calm else 0.84 + 0.16 * breath(k, phase)
        for q, v in lit.items():
            own = level if art or not ok.near_calm(*q) else 1.0
            shine(f, q, colour, v * own, 0.45 if VIEWS[art][1][q] == NEAR else 0.16)
        for q, c in px.items():
            ok.lay(f, {q: mix('#2A1450', c, level)})
    level = 0.84 + 0.16 * breath(k, SIGNS[art][3][3])
    for q, c in ok.sprite(TAIL, INK, 60, 38 + ok.held(k, TAIL_AT)).items():
        ok.lay(f, {q: mix('#2A1450', c, level)})


def rain(f, k, art):
    """A few long faint streaks, close to the tone of what is behind them."""
    for i in range(11):
        x0, start, long = 3 + i * 6 + int(3 * noise(i, 1, 8)), 64 * noise(i, 2, 8), 8
        for j in range(long):
            y = (start + 2 * 64 * k / FRAMES + j) % 64
            x, y = x0 - int(y) // 12, int(y)
            if 0 <= x < N and (art or not ok.near_calm(x, y)):
                shine(f, (x, y), '#B0C8F0', 0.17 * math.sin(math.pi * (j + 1) / (long + 1)), 1.0)


def frame(k, art):
    f = dict(VIEWS[art][0])
    traffic(f, k, art)
    mist(f, k, art)
    lane(f, k, art, 34, -1, 1, MID)
    if art:
        lane(f, k, art, 19, 1, 2, FAR)
    rain(f, k, art)
    signs(f, k, art)
    steam(f, k)
    car(f, k, art)
    return f


if __name__ == '__main__':
    if sys.argv[1:] == ['look']:        # a quick look at raw frames, with no palette and no checks
        from PIL import Image
        sheet = Image.new('RGB', (3 * N, 2 * N))
        for a in (0, 1):
            for j, k in enumerate((0, 18, 30)):
                for (x, y), c in frame(k, bool(a)).items():
                    sheet.putpixel((x + j * N, y + a * N), ok.rgb(c))
        sheet.resize((18 * N * 3 // 2, 18 * N), 0).save(os.path.join(ok.DESIGNS, SLUG, 'look.png'))
        sys.exit()
    problems, code = ok.build(SLUG, frame, META, ground='dark', n=FRAMES, speed_ms=SPEED,
                              keep=(MAGENTA, CYAN, AMBER, GREEN, '#FFF4D0', REAR))
    for version in ('face', 'art'):
        ok.key_frames(SLUG, (0, 12, 17, 22, 26, 31, 36, 44), version)
        ok.every_frame(SLUG, version)
    ok.panel_view(SLUG, (0, 24, 34))
    ok.finish(problems, code)
