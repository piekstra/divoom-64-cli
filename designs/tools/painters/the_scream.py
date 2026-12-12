"""the-scream: The Scream, for Artists II: Colour and Light.

After Edvard Munch, The Scream (1893), drawn by us from the painting's composition: never
copied, traced or sampled.

The picture. A pale figure stands at the front, its light-bulb head held between both hands, its
eyes round and its mouth a tall oval, in a blue-black robe that bends like a wave. Behind it a
brown walkway and its rails run back to the upper left in hard straight lines, where two dark
walkers stroll on. At the right the fjord turns in a slow swirl of blue and green under a low
shore, with two small sailing boats. Over it all the sky runs in long wavy bands of red, orange
and yellow with a few streaks of pale blue. The face is a person's: warm ochre skin, whites and
pupils to the eyes, brows, a soft nose. The rails have no posts, so that nothing makes a cross.

Face and art. The art version is the whole composition. On the face the figure is larger, from
the chest up and below row 26, with one boat, and the sky behind the clock is the same bands, still, in close
deep reds.

The loop, 48 frames at 200 ms. All the time light strokes travel slowly along the sky's bands and
round the fjord's swirl. Once a loop the figure's eyes widen and its mouth opens by a pixel, and
a wave runs outward from its head like a sound: the bands glow in turn and bend by at most a
pixel, through the sky and the water and out of the picture. Then the face settles. The two
walkers do not notice.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import painters_kit as pk  # noqa: E402
from painters_kit import N, noise, pt, mix, near_calm  # noqa: E402

SLUG = 'the-scream'
FRAMES, SPEED = 48, 200
META = {"title": "The Scream", "category": "creative",
        "description": "After Edvard Munch, The Scream (1893). The red sky swirls over the fjord and the bridge, and "
                       "once a loop a wave runs out from the figure's cry. #munch #art #pixelart"}

pk.register_ramps({
    'pt_scream_fire': pk.make_ramp(['#5C1418', '#8E2419', '#C2401C', '#E8742A', '#F6A838', '#FFDF7C']),
    'pt_scream_ice': pk.make_ramp(['#4C5C78', '#7C98A8', '#A8C0B8', '#DCE4C4']),
    'pt_scream_water': pk.make_ramp(['#0E1738', '#182C5C', '#245478', '#3F8080', '#86A878', '#D8CC84']),
    'pt_scream_wood': pk.make_ramp(['#2A1414', '#4E2818', '#7C4424', '#A86C38', '#D0A060']),
    'pt_scream_robe': pk.make_ramp(['#080A18', '#10152C', '#1C2844', '#34486A']),
    'pt_scream_skin': pk.make_ramp(['#5A3020', '#94602E', '#C8954C', '#E6C078', '#F8E2A8']),
})
FIRE, ICE, WATER = 'pt_scream_fire', 'pt_scream_ice', 'pt_scream_water'
WOOD, ROBE, SKIN = 'pt_scream_wood', 'pt_scream_robe', 'pt_scream_skin'

START = 13          # the frame in which the wave leaves the head


class Place:
    """Where things are, on the face or in the art version."""
    def __init__(self, art):
        self.art = art
        if art:
            self.head = (33, 27)            # its middle column, its top row
            self.horizon = 25
            self.vanish = (-7.0, 25.0)      # where the walkway's lines meet
            self.rails = [(0.47, 0.535), (0.63, 0.68)]      # slopes, from the top edge to the lower
            self.edge = 0.80                # the walkway's edge
            self.swirl = (54, 38)
            self.walkers = [(2, 26), (8, 25)]
            self.boats = [(46, 27), (55, 26)]
        else:
            self.head = (33, 28)
            self.horizon = 33
            self.vanish = (-7.0, 33.0)
            self.rails = [(0.47, 0.56), (0.68, 0.75)]
            self.edge = 0.90
            self.swirl = (57, 47)
            self.walkers = [(2, 33), (8, 32)]
            self.boats = [(53, 35)]
        self.cry = (self.head[0], self.head[1] + (10 if art else 14))


PLACES = {False: Place(False), True: Place(True)}


# ---- the wave: a ring that widens from the mouth

def ring_at(pl, x, y, k):
    """How much of the wave is on a pixel in frame k, 0 to 1, and how far it pushes: a pixel at most. The
    push holds at its full length for some frames, so that no band jumps aside for a single one."""
    dx, dy = x - pl.cry[0], y - pl.cry[1]
    r = math.hypot(dx, dy) or 1.0
    front = 4 + (k - START) * 2.6
    g = math.exp(-((r - front) / 9.0) ** 2) if k >= START - 4 else 0.0
    far = 1 - 0.35 * min(1.0, r / 60)
    push = min(1.0, 1.4 * g) * far
    g *= far
    return (g if g > 0.04 else 0.0), push * dx / r, push * dy / r


# ---- the sky: long bands, one pixel to a lane

BANDS_ART = [2.4, 3.2, 4.2, 5.2, 4.4, 'b', 'b', 5.6, 7.2, 8.4, 7.4, 5.4, 4.0, 3.2, 4.0, 5.6, 7.0, 'b', 8.2, 6.4,
             4.8, 3.6, 4.4, 6.0, 7.6, 9.0, 7.8, 6.2, 5.0, 6.6, 8.2, 8.8, 7.4, 6.4]
BANDS_FACE = [-0.9, -0.3, 0.4, 0.9, 0.5, -0.2, -0.8, -0.2, 0.7]     # lighter and darker round the row's own tone


def sky_lane(x, y):
    return (y + 2.3 * math.sin(x / 9.0 + 0.6 + y * 0.045) + 1.1 * math.sin(x / 5.2 + 2.1 - y * 0.08)
            - 1.6 * math.sin(x / 17.0 - 0.8) + 3)


def sky_tone(pl, x, y, k):
    g, ux, uy = ring_at(pl, x, y, k)
    sx, sy = x - ux, y - uy
    lane = math.floor(sky_lane(sx, sy))
    quiet = not pl.art and y < 28
    if pl.art:
        tone = BANDS_ART[max(0, min(len(BANDS_ART) - 1, lane))]
    else:
        # deep red behind the clock from edge to edge, opening into orange and yellow under it
        low = pk.ease((y - 23) / 8)
        tone = 2.1 + 4.4 * low + (0.8 + 1.7 * low) * BANDS_FACE[lane % len(BANDS_FACE)]
        # beside the clock the wave grows from nothing towards the panel's edge
        if y < 30:
            g *= pk.ease((min(x, N - 1 - x) - 10) / -8) if y < 28 else 0.5
    d = pk.dash(sx, k, FRAMES, 11, 0.5, 2, noise(lane, 2, 5), 2.5)
    grain = noise(math.floor((x + 5 * noise(lane, 1, 3)) / 5), lane, 4) - 0.5
    if tone == 'b':
        # a pale blue streak thins out to orange along its length
        if math.sin(x / 8.0 + lane * 0.5 + 0.4) > -0.35 and (lane > 6 or (20, 12)[lane - 5] < x < (53, 44)[lane - 5]):
            return pt(ICE, round(2 * (4.2 + 1.6 * d + 1.6 * grain + 2.0 * g)) / 2)
        tone = 5.8
    t = tone + (0.5 if quiet else 1.1) * (d - 0.5) * (1 - g) + (0.5 if quiet else 0.9) * grain + 2.0 * g
    if quiet and y < 25:
        t = min(t, 3.2 + 2.0 * g)
    return pt(FIRE, round(t * 4) / 4)


# ---- the fjord

def shore(pl, x):
    """The top of the low land along the horizon."""
    return pl.horizon - 1.0 - 3.6 * pk.ease((x - 38) / 22) - 0.8 * math.sin(x / 4.0)


SWIRL = [1.2, 2.0, 3.6, 5.2, 4.0, 2.4]


def water_tone(pl, x, y, k):
    g, ux, uy = ring_at(pl, x, y, k)
    sx, sy = x - ux, y - uy
    cx, cy = pl.swirl
    dx, dy = (sx - cx) / 1.45, sy - cy
    if dx < 0:
        dx = 15 * math.tanh(dx / 15)        # far to the left the swirl opens into long level strokes
    r, th = math.hypot(dx, dy), math.atan2(dy, dx) / (2 * math.pi)
    v = r + 6 * th + 0.5 * math.sin(r / 2.0) + 12
    lane = math.floor(v)
    d = pk.dash(0, k, FRAMES, 9, 0.5, 2, -th * max(1, round(r * 0.75)) + noise(lane, 1, 8), 2.5)
    t = SWIRL[lane % 6] + 1.2 * (d - 0.5) * (1 - g) + 1.7 * g
    # under the shore the water is pale with the sky's light
    near = y - pl.horizon
    if near < 5:
        t = max(t, 6.8 - 0.7 * near + 0.8 * (pk.dash(sx, k, FRAMES, 10, 0.5, 2, noise(y, 1, 8), 2.5) - 0.5) + 1.2 * g)
    return pt(WATER, round(t * 4) / 4)


# ---- the bridge: every line of it runs straight to one point

def bridge(pl):
    vx, vy = pl.vanish
    f = {}
    for y in range(N):
        for x in range(N):
            m = (y - vy) / (x - vx)
            if m >= pl.edge:
                # boards, narrow far off and wide near by, each in its own brown
                a = math.atan(m)
                n = math.floor(a * 19)
                t = (3.4, 5.0, 4.2, 5.6)[n % 4] + 0.8 * (noise(n, 1, 2) - 0.5)
                if m < pl.edge + 0.05:
                    t = 7.6
                f[(x, y)] = pt(WOOD, round(t * 2) / 2)
            for top, low in pl.rails:
                if top <= m < max(low, top + 2.0 / (x - vx)):
                    f[(x, y)] = pt(WOOD, 7.8 if m < top + 1.0 / (x - vx) else 3.6)
    return f


WALKERS = [['.oo.', '.oo.', 'oooo', 'oooo', 'oooo', 'oooo', 'oooo', 'oooo', 'o.oo', 'o.oo', 'o.oo'],
           ['..oo.', '.oooo', '..oo.', '.oooo', '.oooo', '.oooo', '.oooo', 'ooooo', 'ooooo', '.oo.o', '.oo.o', '.oo.o']]


def walkers(pl):
    f = {}
    for (x, y), rows in zip(pl.walkers, WALKERS):
        f.update(pk.sprite(rows, {'o': '#141426'}, x, y))
    return f


def boats(pl):
    f = {}
    for x, y in pl.boats:
        f.update(pk.sprite(['.s..', '.ss.', 'hhhh'], {'s': '#F4E0A0', 'h': '#2A1C28'}, x, y))
    return f


# ---- the figure

# how far the head reaches each side of its middle column, row by row
HEAD_ART = [3, 5, 6, 6, 6, 6, 6, 6, 5, 5, 4, 4, 3, 3, 3, 2]
HEAD_FACE = [3, 5, 7, 7, 8, 8, 8, 8, 8, 8, 8, 7, 6, 5, 5, 4, 4, 4, 4, 4, 3, 2]
# the left hand, fingers up along the cheek, and its wrist; the right is its mirror.
# a: lit, b: palm, c: between the fingers, d: its shadow on the cheek
HAND_ART = ['...aca.', '.acacad', 'cacacad', 'cacacad', 'cabbbad', '.cbbbd.', '..bbbd.', '..bb...']
HAND_FACE = ['....aacaa.', '.aacaacaac', 'caacaacaad', 'caacaacaad', 'caacaacaad', 'caacaacaad', 'caabaabaad',
             'cbbbbbbbad', '.cbbbbbad.', '.cbbbbbd..', '..bbbbd...', '..bbbb....']
HANDS = {True: (HAND_ART, 10, 8), False: (HAND_FACE, 14, 11)}     # the sprite, columns left of the middle, rows down


def robe(pl):
    cx, top = pl.head
    if pl.art:
        left = [(cx - 7, top + 14), (cx - 11, top + 17), (cx - 13, top + 21), (cx - 8, top + 27), (cx - 2, top + 33), (cx - 4, top + 40)]
        right = [(cx + 7, top + 14), (cx + 11, top + 17), (cx + 11, top + 21), (cx + 8, top + 26), (cx + 13, top + 33), (cx + 13, top + 40)]
    else:
        left = [(cx - 11, top + 19), (cx - 16, top + 24), (cx - 18, top + 30), (cx - 16, top + 40)]
        right = [(cx + 11, top + 19), (cx + 16, top + 24), (cx + 17, top + 30), (cx + 18, top + 40)]
    f, lo, hi = {}, {}, {}
    for side, ends in ((left, lo), (right, hi)):
        for x, y in pk.curve(side, 40):
            ends.setdefault(math.floor(y + 0.5), x)
    for y in lo:
        if y not in hi or y >= N:
            continue
        a, b = math.floor(lo[y] + 0.5), math.floor(hi[y] + 0.5)
        for x in range(a, b + 1):
            u = (x - a) / (b - a)
            # long strokes run down the robe and bend with it
            lane = math.floor(u * (9 if pl.art else 13))
            t = 1.6 + 5.0 * max(0.0, noise(lane, (y + 3 * lane) // 11, 12) - 0.2) + (2.0 if x == b else 0)
            f[(x, y)] = pt(ROBE, round(max(0.5, t) * 2) / 2)
    return f


def figure(pl, g):
    """The figure, its face settled at g = 0 and wide at 1."""
    cx, top = pl.head
    art, wide = pl.art, g >= 0.5
    f = robe(pl)
    half = HEAD_ART if art else HEAD_FACE
    rows = len(half)
    for j, h in enumerate(half):
        for i in range(-h, h + 1):
            t = 8.2 - 0.32 * max(0, i) - (1.4 if i == h else 0) - (0.9 if i == -h else 0) - 2.0 * max(0, j / rows - 0.55)
            f[(cx + i, top + j)] = pt(SKIN, round(t * 2) / 2)
    put = lambda i, j, c: f.__setitem__((cx + i, top + j), c)       # noqa: E731
    white, pupil, brow = '#FFF6D8', '#1C2038', pt(SKIN, 2.6)
    dark, deep = '#4A1418', '#7A2A24'
    up = 1 if wide else 0
    if art:
        for s in (-1, 1):
            for i in (-1, 0, 1):
                put(3 * s + i, 4 - up - (i * s < 0), brow)
                for j in range(6 - up, 8):
                    put(3 * s + i, j, white)
            put(3 * s, 6, pupil)
            put(3 * s, 7, pupil if not wide else white)
        put(0, 8, pt(SKIN, 5.0))
        put(1, 8, pt(SKIN, 4.6))
        for j in range(10, 14 + up):
            end = j in (10, 13 + up)
            for i in (-1, 0, 1):
                put(i, j, mix(deep, pt(SKIN, 7), 0.35) if end and i else dark)
    else:
        for s in (-1, 1):
            for i in (-1, 0, 1, 2):
                q = 4 * s + (i if s > 0 else -i)
                put(q, 5 - up - (1 if i < 1 else 0), brow)
                for j in range(8 - up, 11):
                    corner = i in (-1, 2) and j in (8 - up, 10)
                    put(q, j, mix(white, pt(SKIN, 6), 0.6) if corner else white)
            for i in (0, 1):
                for j in (8, 9):
                    put(4 * s + i * s, j, pupil)
        for j in (10, 11, 12):
            put(1, j, pt(SKIN, 5.2))
        put(-1, 12, pt(SKIN, 4.6))
        put(0, 12, pt(SKIN, 5.6))
        for j in range(14, 20 + up):
            h = 1 if j in (14, 19 + up) else 2
            for i in range(-h, h + 1):
                put(i, j, deep if h == 1 or abs(i) == 2 else dark)
    sprite, out, down = HANDS[art]
    for j, row in enumerate(sprite):
        for i, ch in enumerate(row):
            if ch != '.':
                t = {'a': 6.6, 'b': 5.6, 'c': 2.4, 'd': 0.8}[ch]
                put(-out + i, down + j, pt(SKIN, t))
                put(out - i, down + j, pt(SKIN, max(0.4, t - 0.6)))
    return f


# ---- the picture

def still(pl):
    """The colours that never move, and which pixels are sky and which water."""
    sky, water, land = [], [], {}
    for y in range(N):
        for x in range(N):
            s = shore(pl, x)
            if y >= pl.horizon:
                water.append((x, y))
            elif y >= s:
                t = 2.2 + 1.2 * noise((x + y) // 4, y, 7) + (1.6 if y < s + 1 else 0)
                land[(x, y)] = pt(WATER, round(t * 2) / 2)
            else:
                sky.append((x, y))
    return sky, water, land


STILLS = {art: still(p) for art, p in PLACES.items()}


def picture(k, art):
    pl = PLACES[art]
    sky, water, land = STILLS[art]
    f = {q: sky_tone(pl, *q, k) for q in sky}
    f.update({q: water_tone(pl, *q, k) for q in water})
    pk.lay(f, land, boats(pl), bridge(pl), walkers(pl), figure(pl, 1.0 if START - 1 <= k <= START + 14 else 0.0))
    return f


FIRST = picture(0, False)


def frame(k, art):
    """Frame k. On the face the sky beside the clock keeps frame 0's strokes."""
    f = picture(k, art)
    if not art:
        f.update({q: c for q, c in FIRST.items() if near_calm(*q)})
    return f


if __name__ == '__main__':
    problems, code = pk.build(SLUG, frame, META, ground='dark', n=FRAMES, speed_ms=SPEED)
    for version in ('face', 'art'):
        pk.key_frames(SLUG, (0, 11, 13, 17, 21, 25, 30, 40), version)
        pk.every_frame(SLUG, version)
    pk.panel_view(SLUG, (0, 20, 37))
    pk.finish(problems, code)
