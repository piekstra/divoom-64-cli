"""boss-battle: Boss Battle, a turn-based fight from a role-playing game of our own. A great
teal dragon with gold horns, cream belly plates and coral wings fills the right of a cavern,
the glow of its lair behind it. Three small heroes face it: a broad knight in plate behind a
tall blue shield, a silver-haired mage in violet with a staff, and an archer in a crimson
hood. For a moment only the dragon breathes. Then the mage steps forward, the crystal on
her staff brightens, and a violet light blooms on the dragon's chest and fades; it leans
back, a number floats up from it, and its health bar gives up a little. She steps back, the
bar slowly fills, and all is as it was.

The dragon is built from tubes and plates (tube(), web()): a spine with a width at each point
is rounded by a light from the upper left and its front edge cut into belly plates, so the art
version's larger dragon is the same beast with its own spine and head. The heads, claws and
heroes are drawn by hand as sprites. On the face the cavern's roof sinks into the dark behind
the clock and one wing rises beside it; the art version has both wings and a small box of two
words, whose pointer moves to MAGIC before the mage casts.

Kept slow: the dragon holds each breath in or out for twelve frames, the heroes move in held
steps, the bloom takes two and a half seconds to come and go, and the number climbs a row
every two frames and never returns."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import games_kit as gk  # noqa: E402
from games_kit import C, N, mix, noise, sprite, at, outlined  # noqa: E402

SLUG = 'boss-battle'
FRAMES = 48
SPEED = 200
META = {"title": "Boss Battle", "category": "creative",
        "description": "A knight, a mage and an archer face a great teal dragon in its glowing cavern, and the mage "
                       "casts her spell. #dragon #retrogaming #pixelart"}

INK = '#0B0A16'
HIDE = ['#0A2230', '#0E3A46', '#14585C', '#1E7C74', '#36A487', '#6ACB9A', '#B4ECB4']
PLATE = ['#5E3A34', '#94623E', '#C8924E', '#EBC272', '#FBE4A4', '#FFF6D4']
HORN = ['#6E3E22', '#B0702A', '#E8AE40', '#FFE48A']
WEB = ['#2C0E28', '#4C1430', '#761E38', '#A63040', '#D04E44', '#EC7C50']
PALE = {'a': HIDE[0], 'b': HIDE[1], 'c': HIDE[2], 'd': HIDE[3], 'e': HIDE[4], 'f': HIDE[5], 'g': HIDE[6],
        'k': INK, 'h': HORN[0], 'H': HORN[1], 'G': HORN[2], 'Y': HORN[3],
        'p': PLATE[1], 'P': PLATE[2], 'q': PLATE[3], 'Q': PLATE[4], 'w': '#FFFBEA',
        'y': '#FFD83C', 'o': '#F08020', 'm': '#5A1426', 'M': '#A82C3C'}


# ---- building the beast

def curve(pts, step=0.25):
    """A smooth line through points of any dimension (x, y, width ...): samples about `step` px apart."""
    out = []
    p = [pts[0]] + list(pts) + [pts[-1]]
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        m = max(2, int(math.hypot(c[0] - b[0], c[1] - b[1]) / step))
        for i in range(m):
            t = i / m
            out.append(tuple(0.5 * (2 * q + (r - o) * t + (2 * o - 5 * q + 4 * r - s) * t * t
                                    + (3 * q - o - 3 * r + s) * t ** 3) for o, q, r, s in zip(a, b, c, d)))
    return out + [tuple(pts[-1])]


LIGHT = (-0.52, -0.85)


def tube(pts, plates=None, pitch=3.0, lift=0.0, scales=True):
    """A rounded limb along (x, y, half-width) points. plates: the share of its left side, as you
    go along it, cut into belly plates `pitch` px deep. Returns {pixel: colour}."""
    line = curve(pts)
    far = [0.0]
    for a, b in zip(line, line[1:]):
        far.append(far[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    out = {}
    for y in range(-6, N + 8):
        for x in range(-6, N + 8):
            best = None
            for i, (cx, cy, r) in enumerate(line):
                u = math.hypot(x - cx, y - cy) / max(r, 0.3)
                if best is None or u < best[0]:
                    best = (u, i)
            u, i = best
            if u > 1.0:
                continue
            cx, cy, r = line[i]
            a, b = line[max(0, i - 2)], line[min(len(line) - 1, i + 2)]
            tx, ty = b[0] - a[0], b[1] - a[1]
            h = math.hypot(tx, ty) or 1
            side = (ty * (x - cx) - tx * (y - cy)) / h / r       # -1 .. 1 across, + on the left going down
            side = -side
            shade = ((x - cx) * LIGHT[0] + (y - cy) * LIGHT[1]) / r
            if plates and side > plates:
                s = 3.2 + 1.5 * shade + lift
                if far[i] % pitch < 1.0:
                    s -= 1.7
                out[(x, y)] = PLATE[max(1 if far[i] % pitch < 1.0 else 2, min(5, int(s + 0.5)))]
            else:
                s = 2.9 + 2.1 * shade + lift
                if scales and y % 3 == 0 and (x + y // 3 % 2 * 2) % 4 < 2 and 0.75 * r > 2.4 and u < 0.8:
                    s -= 0.8                                     # a row of scales, every other one shifted
                if plates and side > plates - 1.3 / r:
                    s -= 1.4                                     # the fold where the plates tuck in
                out[(x, y)] = HIDE[max(0, min(5, int(s + 0.5)))]
    return out


def inside(x, y, poly):
    hit = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            hit = not hit
    return hit


def stroke(a, b):
    m = max(1, int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))))
    return [(round(a[0] + (b[0] - a[0]) * i / m), round(a[1] + (b[1] - a[1]) * i / m)) for i in range(m + 1)]


def web(shoulder, elbow, wrist, tips, root, dim=0):
    """A wing: an arm from shoulder to wrist, fingers fanned to the tips, skin hung between them in
    scallops, down to where it joins the back (root)."""
    out = {}
    ends = list(tips) + [root]
    for i, (a, b) in enumerate(zip(ends, ends[1:])):
        sag = ((a[0] + b[0]) / 2 * 0.72 + wrist[0] * 0.28, (a[1] + b[1]) / 2 * 0.72 + wrist[1] * 0.28)
        edge = [q[:2] for q in curve([a, sag, b], 0.5)]
        poly = [wrist] + edge + ([shoulder, elbow] if b is root else [])
        for y in range(-2, N + 2):
            for x in range(-2, N + 2):
                if inside(x, y, poly):
                    # the skin is thin: the glow comes through it low down, and it folds dark beside a finger
                    d = math.hypot(x - wrist[0], y - wrist[1])
                    g = abs((b[0] - wrist[0]) * (y - wrist[1]) - (b[1] - wrist[1]) * (x - wrist[0]))
                    g /= math.hypot(b[0] - wrist[0], b[1] - wrist[1]) or 1
                    s = 1.6 + d / 13 + (0.9 if g > 2.4 else -0.5) - dim
                    out[(x, y)] = WEB[max(0, min(5, int(s + 0.5)))]
    for e in ends[:-1]:
        for j, q in enumerate(stroke(wrist, e)):
            out[q] = HIDE[max(0, (4 if j < 9 else 3) - dim)]
    for a, b, c in ((shoulder, elbow, 4), (elbow, wrist, 5)):
        for q in stroke(a, b):
            out[(q[0] + 1, q[1])] = HIDE[max(0, c - 2 - dim)]
            out[q] = HIDE[max(0, c - dim)]
    out[(wrist[0], wrist[1] - 1)] = out[(wrist[0], wrist[1] - 2)] = HORN[3 - dim]
    return out


# ---- the dragon: a smaller one under the clock, and the art version's

HEAD = sprite(['................G.',
               '..............GYG',
               '............GGYYH',
               '.......ee.GGYYGH.',
               '...eefffeGGYYHHh.',
               '.eeffgffeeGGHH..G',
               'efkffeekkedd..GYH',
               'eeeeeekyyeddGGYH.',
               'deeeeeeekdddHHh..',
               'mmwdmddddddccb...',
               '.mMwmmmwdddcb....',
               '..QQqqPmdccb.....',
               '...PPPPppbb......'], PALE)
CLAWS = sprite(['.efe.', 'deeed', 'wcwcw'], PALE)
FAR_CLAWS = sprite(['.ed..', 'dddc.', 'w.w.w'], PALE)

BIG_HEAD = sprite(['....................GG',
                   '.................GGGYH',
                   '...............GGGYYHh',
                   '.............GGGYYHHh.',
                   '........eee.GGGYYHhh..',
                   '....ee.eeffeGGGYHHh..G',
                   '..eeffeffffeedHHHh.GGY',
                   '.effgfffffeeedd..GGYYH',
                   'efkfgffffffkkkddGGYHh.',
                   'effffffeekkkyeddGHHh..',
                   'eeeeeekkkykyyeddcc....',
                   'deeeeeeekykykeddddc...',
                   'cdeeeeeeekkkeeddddcb..',
                   '.mwdmmdwdddddddddccb..',
                   '..mwMmMwmmwdddddccb...',
                   '..qQmmmmmmmmdddccbb...',
                   '..QQQqwqqqPPPdccb.....',
                   '...PPqqqPPPpccbb......'], PALE)
BIG_CLAWS = sprite(['..effe..', '.eeffed.', 'deedeedd', 'wwcwwcww', 'w..w..w.'], PALE)
THORN = sprite(['...Y', '..YG', '.YGG', 'YGGH', 'GGHH'], PALE)
TIP = sprite(['.G.', 'GYG', 'HGH', '.H.'], PALE)


def dragon_face():
    body = [(40, 37, 2.8), (45, 36.5, 3.3), (48.5, 40, 4.6), (46, 46, 7), (47, 51, 7.4), (49, 55, 5)]
    return dict(wings=[web((52, 43), (54, 27), (57, 9), [(66, 11), (69, 25), (66, 41)], (57, 47))],
                back={**at(THORN, 44, 30), **at(THORN, 49, 32)}, neck=tube(body, plates=-0.05),
                head=at(HEAD, 26, 30),
                tail=tube([(44, 56, 3), (36, 56.5, 2.5), (30, 56, 2.0), (27, 53.5, 1.5), (27.5, 50, 0.9)]),
                tip=at(TIP, 26, 46),
                far_arm=tube([(42, 45, 2.4), (36, 48, 1.7), (33.5, 46.5, 1.3)], lift=-0.6),
                far_hand=at(FAR_CLAWS, 30, 46),
                haunch=tube([(56, 49, 5.2), (55, 51, 5.8)], lift=0.2),
                arm=tube([(50, 43, 2.8), (50, 48, 2.0), (46, 50, 1.5)], lift=0.5), hand=at(CLAWS, 41, 49),
                foot=at(CLAWS, 47, 55),
                bloom=(42, 45), number=(48, 42), bar=(34, 59, 28))


def dragon_art():
    body = [(43, 26, 3.8), (49, 25.5, 4.4), (53, 30, 6), (49, 40, 9.2), (50, 47, 9.4), (53, 53, 6)]
    return dict(wings=[web((49, 32), (45, 18), (39, 3), [(22, 5), (21, 17), (28, 28)], (44, 36), dim=1),
                       web((55, 34), (59, 20), (56, 3), [(69, 8), (71, 24), (67, 40)], (60, 42))],
                back={**at(THORN, 49, 17), **at(THORN, 55, 20)},
                neck=gk.clip(tube(body, plates=-0.05, pitch=3.6), 0, 0, N, 55),
                head=at(BIG_HEAD, 24, 16),
                tail=tube([(48, 53.5, 3.6), (41, 54.5, 2.8), (37, 53, 2.3), (35, 49, 1.7), (36.5, 45.5, 1.0)]),
                tip=at(TIP, 36, 41),
                far_arm=tube([(43, 36, 3), (36, 39, 2.2), (34, 38, 1.6)], lift=-0.6), far_hand=at(FAR_CLAWS, 30, 37),
                haunch=tube([(59, 46, 7), (58, 49, 7.6)], lift=0.2),
                arm=tube([(54, 37, 3.6), (54, 43, 2.6), (49, 46, 2.0)], lift=0.5), hand=at(CLAWS, 43, 45),
                foot=at(BIG_CLAWS, 47, 53),
                bloom=(43, 40), number=(51, 36), bar=(34, 59, 29))


# ---- the heroes

KNIGHT = sprite(['...BBb......',
                 '..BBBssss...',
                 '..Bb.sSWWs..',
                 '....sSWWWWs.',
                 '....sSkkkks.',
                 '....ssSWSWs.',
                 '..sSs.ssss..',
                 '.sSWWsnnnnn.',
                 '.sSWsnBBBBBn',
                 '.ssssnBBGBBn',
                 '..dssnBGWGBn',
                 '..sSsnBBGBBn',
                 '..sSsnbBBBbn',
                 '..ss..nbBbn.',
                 '..sSs..nnn..'],
                {'B': '#4C9CF0', 'b': '#2C64BC', 's': '#5C6888', 'S': '#98A6C0', 'W': '#E4ECF6', 'k': '#141424',
                 'n': '#1E3C80', 'G': '#FFCC50', 'd': '#3A4260'})
MAGE = sprite(['..HH......C.',
               '.HhHHh...CcC',
               '.hHHHHH...C.',
               '..HHffh...B.',
               '..Hfkfk...B.',
               '..hffff..fB.',
               '...VVVvvVVB.',
               '..VPPVVPv.B.',
               '..VPPVVV..B.',
               '..VGGGGv..B.',
               '..vPPVVv..B.',
               '.vVPPVVVv.B.',
               '.vVPPVVVv.B.',
               '.GGGGGGGG.B.'],
              {'H': '#F0F2FF', 'h': '#A8B0D8', 'f': '#F0B488', 'k': '#2A1830', 'V': '#8A48D8', 'v': '#5A2AA0',
               'P': '#B47CF4', 'G': '#F4C452', 'B': '#A06A36', 'C': '#B88CFF', 'c': '#EADCFF'})
ARCHER = sprite(['...RRR......',
                 '..RrrrR..B..',
                 '.RrrrrrR..B.',
                 '.RrRkkkk..lB',
                 '.dRfffkf..lB',
                 '.dRRffff..lB',
                 'g.dRRRRRffnB',
                 'gdLLLRR...lB',
                 'gdLLLLd...lB',
                 '.dGGGGd...B.',
                 '..dLLd...B..',
                 '..hhhh......',
                 '..hh.hh.....',
                 '..hh.hh.....'],
                {'R': '#D8344A', 'r': '#F46A5C', 'd': '#8A1C3A', 'f': '#E8A878', 'k': '#2A1424', 'B': '#C8843C',
                 'l': '#8C8CA8', 'n': '#FFE8A0', 'L': '#7C5230', 'G': '#E8B84C', 'h': '#503224', 'g': '#E8DCC0'})

# Where each stands: on the face, and in the art version above the box of words.
PARTY = ({'mage': (3, 29), 'knight': (12, 39), 'archer': (1, 47)},
         {'mage': (3, 8), 'knight': (11, 20), 'archer': (1, 30)})


# ---- the cavern

ROCK = ['#07060E', '#0B0A15', '#11101E', '#191729', '#231F36', '#302942', '#41344C', '#564050']
EMBER = ['#1A0E1C', '#2C1220', '#481A24', '#6E2824', '#983C22', '#C45A22', '#E88430', '#FBB24C']


def cavern(x, y, art):
    gx, gy = (45, 39) if not art else (42, 26)
    # the lair's mouth: a rough arch full of warm light
    a = math.atan2(y - gy, x - gx)
    rough = 1.3 * math.sin(5 * a + 1) + 0.9 * math.sin(11 * a + 2)
    rx, ry = (22, 15) if not art else (23, 24)
    d = math.hypot((x - gx) / (rx + rough), (y - gy) / (ry + rough))
    ground = 43 if not art else 33
    if y >= ground + round(1.2 * math.sin(x * 0.35)):
        depth = y - ground
        row = int(math.log2(depth + 4) * 2.6)
        w = 7 + row * 1.3
        off = (row % 2) * w / 2
        s = 3.8 + 1.1 * (noise(int((x + off) / w), row, 5) - 0.5)
        if int(math.log2(max(0.1, depth - 1 + 4)) * 2.6) != row or (x + off) % w < 1:
            s -= 1.6
        warm = max(0.0, 1 - math.hypot((x - 44) / 30, (y - ground - 6) / 16))
        c = ROCK[max(0, min(7, int(s + 2.4 * warm + 0.5)))]
        return mix(c, '#B8501E', round(0.5 * warm * 8) / 8)
    if d < 1:
        s = 2.0 + 7.0 * (1 - d) ** 0.8
        s += 0.25 * ((x + y) % 2)
        return EMBER[max(0, min(7, int(s)))]
    # the rock round it: big facets, lit warm on the edge that faces the glow
    s = 2.1 + 1.6 * math.sin(x * 0.42 + 1.4 * math.sin(y * 0.21)) * math.sin(y * 0.33 + 0.8 * math.sin(x * 0.3))
    if d < 1.12:
        s += 3
    c = ROCK[max(0, min(7, int(s + 0.5)))]
    return mix(c, '#7A2C20', 0.5 * max(0.0, 1.3 - d) / 0.3) if d < 1.3 else c


def veil(x, y):
    """How far the roof has sunk into the dark on the face."""
    side = max(0.0, 12 - x, x - 52) / 16
    down = max(0.0, y - 25 + 0.012 * (x - 42) ** 2) / 8
    a = max(0.0, 1 - math.hypot(side, down))
    return a * a * (3 - 2 * a)


# ---- the story

BREATH = [1 if 5 <= k < 17 or 29 <= k < 41 else 0 for k in range(FRAMES)]


def lean(k):
    return 1 if 25 <= k < 37 else 0


def step(k):
    return 4 if 12 <= k < 34 else 2 if 10 <= k < 12 or 34 <= k < 36 else 0


BLOOM = {21: .12, 22: .28, 23: .48, 24: .68, 25: .85, 26: .95, 27: .95, 28: .85,
         29: .7, 30: .54, 31: .38, 32: .24, 33: .1}
STAFF = {12: .15, 13: .3, 14: .45, 15: .6, 16: .75, 17: .9, 18: 1, 19: 1, 20: 1, 21: .9, 22: .75, 23: .6, 24: .45,
         25: .3, 26: .15}
VIOLET, PALEST = '#A850FF', '#F4D8FF'


def light(f, cx, cy, radius, s, star=0, art=True):
    """A soft violet light of strength s on what is there, with a four-pointed star at its heart."""
    if not s:
        return
    for y in range(int(cy - radius), int(cy + radius) + 1):
        for x in range(int(cx - radius), int(cx + radius) + 1):
            if (x, y) not in f or (not art and gk.near_calm(x, y)):
                continue
            d = math.hypot(x - cx, y - cy) / radius
            dx, dy = abs(x - cx), abs(y - cy)
            core = max(0.0, 1 - (dx * dy * 1.2 + (dx + dy) * 0.75) / star) if star else 0
            low = 1.0 if art else min(1.0, (y - 26) / 5)          # it fades out below the clock
            a = round(s * low * max(0.0, 1 - d) ** 0.8 * 0.85 * 10) / 10
            c = mix(f[(x, y)], VIOLET, a) if a > 0 else f[(x, y)]
            f[(x, y)] = mix(c, PALEST, round(s * min(1, core * 1.3) * 8) / 8) if core > 0 else c


def number(f, k, x, y):
    age = k - 26
    if not 0 <= age < 14:
        return
    a = (0.5, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, .75, .5, .25)[age]
    px = outlined(gk.text('64', x, y - min(age, 11) // 2, ['#FFFBE0', '#FFF0A8', '#FFE070', '#FFC848', '#FFB030']),
                  INK, diagonal=True)
    for q, c in px.items():
        if q in f:
            f[q] = mix(f[q], c, a)


def health(f, k, x0, y0, w):
    lost = 6
    gone = 0 if k < 28 else min(lost, k - 27) if k < 37 else max(0, lost - (k - 36) // 2)
    for x in range(x0, x0 + w):
        for y in range(y0, y0 + 4):
            edge = y in (y0, y0 + 3) or x in (x0, x0 + w - 1)
            if edge:
                corner = x in (x0, x0 + w - 1) and y in (y0, y0 + 3)
                f[(x, y)] = INK if corner else '#C08838' if y == y0 else '#7A4E24'
            else:
                full = x < x0 + w - 1 - gone
                f[(x, y)] = ('#FF6A5C' if y == y0 + 1 else '#D02C44') if full else '#34142A'


def menu(f, k):
    """The box of words: a dark slate with a bronze edge, and a gold pointer."""
    x0, y0, x1, y1 = 1, 47, 32, 62
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            edge = (x in (x0, x1)) + (y in (y0, y1))
            f[(x, y)] = INK if edge == 2 else ('#C08838' if y == y0 or x == x0 else '#7A4E24') if edge else '#15122A'
    on = 1 if 7 <= k < 40 else 0
    for i, word in enumerate(('ATTACK', 'MAGIC')):
        f.update(gk.text(word, x0 + 7, y0 + 2 + 7 * i, '#FFF4D0' if i == on else '#8A86B0'))
    f.update(gk.text('>', x0 + 2, y0 + 2 + 7 * on, '#FFC848'))


def compose(k, art, scene, d):
    f = dict(scene)
    up, back = -BREATH[k], lean(k)

    def lay(px, dx=0, dy=0):
        for (x, y), c in px.items():
            if 0 <= x + dx < N and 0 <= y + dy < N:
                f[(x + dx, y + dy)] = c
    for w in d['wings']:
        lay(outlined(w, INK))
    lay(outlined({**d['far_arm'], **d['far_hand']}, INK), back)
    lay(outlined({**d['tail'], **d['tip']}, INK))
    lay(outlined(d['back'], INK), back, up)
    lay(outlined(d['neck'], INK), back, up)
    lay(outlined(d['haunch'], INK))
    lay(outlined(d['foot'], INK))
    lay(outlined({**d['arm'], **d['hand']}, INK), back, up)
    lay(outlined(d['head'], INK), back, up)
    for who, px in (('mage', MAGE), ('knight', KNIGHT), ('archer', ARCHER)):
        x, y = PARTY[art][who]
        x += step(k) if who == 'mage' else 0
        h = max(j for _, j in px)
        for i in range(1, 10):
            for q in ((x + i, y + h + 1),):
                if q in f:
                    f[q] = mix(f[q], '#000000', 0.45)
        lay(outlined(at(px, x, y), INK))
    mx, my = PARTY[art]['mage']
    light(f, mx + step(k) + 10, my + 1, 6, STAFF.get(k, 0), 3, art)
    bx, by = d['bloom']
    s = BLOOM.get(k, 0)
    light(f, bx, by, 13, s, 8 * s, art)
    number(f, k, *d['number'])
    health(f, k, *d['bar'])
    if art:
        menu(f, k)
    return f


def beast(art):
    return dragon_art() if art else dragon_face()


def stage(art):
    """The cavern with nobody in it."""
    scene = {(x, y): cavern(x, y, art) for y in range(N) for x in range(N)}
    if not art:
        for q in scene:
            scene[q] = mix(scene[q], '#07060E', round(veil(*q) * 12) / 12)
    return scene


def paint(v):
    d, scene = beast(v.art), stage(v.art)
    frames = [compose(k, v.art, scene, d) for k in range(FRAMES)]
    if not v.art:
        near = sorted({q for f in frames for q in f if gk.near_calm(*q) and f[q] != frames[0][q]})
        assert not near, f'{len(near)} pixels change beside the clock: {near[:6]}'
    still = {q for q in frames[0] if all(f[q] == frames[0][q] for f in frames)}
    for q, c in frames[0].items():
        v.back.put(*q, C(c))
    v.anim('battle', [{q: c for q, c in f.items() if q not in still} for f in frames], role='light', lit=False)


if __name__ == '__main__':
    _, problems, code = gk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    gk.finish(problems, code)
