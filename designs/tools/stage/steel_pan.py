"""steel-pan: Steel Pan, the ninth of Music II: Stage and Street. Early evening on a harbour wall in Trinidad, where the
steel pan was invented: calm turquoise and violet water, small painted fishing boats, a green hill with a few house
lights and a lamp just lit. A young woman plays a tenor pan, one wide shallow chromed pan on a stand, and an older man
plays a pair of double seconds, all in marigold shirts and each with two short rubber-tipped sticks. The art version
opens the sky and adds a tall young man at the back with a bass pan, a full-size oil drum.

The story, once a loop: they roll their sticks at an easy pace, hand after hand, and sway together while the boats bob.
Then they look to each other and lift their sticks, hold for a beat and come down on one big chord: a soft ring of
light spreads over each pan, a ripple of silver crosses the water to the boats, and the boats' lamps glow brighter.

The players' feet, the pans and the stands never move; only the bodies sway over them."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_kit as sk  # noqa: E402
from stage_kit import C, M, N, INK, ease, glow, lay, line, mix, moved, outlined, put, rect, sprite, swell  # noqa: E402

SLUG = 'steel-pan'
FRAMES = 48
SPEED = 200
META = {"title": "Steel Pan", "category": "creative",
        "description": "A steel-pan band on a harbour wall at dusk: they lift their sticks, come down on one big chord, "
                       "and silver runs out over the water to the boats. #music #steelpan #pixelart"}

sk.register_ramps({name: sk.make_ramp(keys) for name, keys in {
    'sp_silver': ['#1C1C3C', '#46507C', '#8294B4', '#C6D6E2', '#FFFFFF'],
    'sp_stone':  ['#1E1A38', '#3E3A5E', '#6C6888', '#A49CB0', '#E6DACC'],
    'sp_drum':   ['#0C1438', '#1C3470', '#2C5EA4', '#5C9AD0', '#BCE4F4'],
}.items()})

# The evening, top to bottom as (row, colour): violet and even behind the clock, paler at the sea
SKY = [(0, '#2A2862'), (13, '#3E3678'), (26, '#584888'), (34, '#A88CC0')]
ART_SKY = [(0, '#2E2C6A'), (9, '#51458A'), (13, '#8C74B0'), (17, '#BCA0CC')]
SEA = [(0, '#8CC8D0'), (2, '#4CAAB8'), (9, '#2A7E9C'), (20, '#2E5C8C')]     # by rows under the horizon
EDGE = C('#241A34')         # the soft dark edge between a thing and the person who holds it
STICK, TIP, TIP_LIT = C('#F6E6C8'), C('#B42448'), C('#E0506A')

HORIZON = {False: 34, True: 16}
WALL = {False: 44, True: 36}        # the first row of the harbour wall
QUAY = {False: 53, True: 46}        # the first row of the paving

# ---- when things happen (frames)

LIFT, HIGH, DROP, EASY = 16, 18, 23, 32
LAMPS = (25, 31, 36, 46)
PLAY = [(0, 'a'), (4, 'b'), (8, 'a'), (12, 'b'), (LIFT, 'half'), (HIGH, 'up'), (DROP, 'down'), (EASY, 'a'), (36, 'b'),
        (40, 'a'), (44, 'b'), (FRAMES, None)]
SWAY = [(0, 0), (4, 1), (8, 0), (12, -1), (LIFT, 0), (36, 1), (40, 0), (44, -1), (FRAMES, None)]
BOB = [(0, 0), (12, 1), (24, 0), (36, 1), (FRAMES, None)]


def now(timeline, k):
    return sk.pose_at(timeline, k % FRAMES)[0]


# ---- the pans

# The notes of the smaller pans, by the pan's half width: the rows inside the rim, from the far side to the middle.
# The near half mirrors them.
NOTES = {6: ['..ooooooo..', 'oo.......oo', 'ooo.ooo.ooo', '...ooooo...'],
         7: ['...ooooooo...', 'ooo.......ooo', 'oooo.ooo.oooo', '....ooooo....'],
         8: ['....ooooooo....', '.ooo.......ooo.', 'ooooo.ooo.ooooo', '.....ooooo.....']}


def is_note(x, y, u, v, rx, ry):
    """Whether a pixel is on one of the oval notes: x, y from the middle in pixels, u, v the same in pan widths.
    A large pan has a ring of six and a smaller one in the middle."""
    if rx in NOTES:
        rows = NOTES[rx]
        return abs(y) <= 3 and 0 <= x + rx - 1 < len(rows[0]) and rows[3 - abs(y)][x + rx - 1] == 'o'
    if math.hypot(u, v) <= .26:
        return True
    for i in range(6):
        a = math.pi * i / 3 + math.pi / 2
        p, q = u - .62 * math.cos(a), v - .62 * math.sin(a)
        if math.hypot((q * math.cos(a) - p * math.sin(a)) / .29, (p * math.cos(a) + q * math.sin(a)) / .23) <= 1:
            return True
    return False


def disc(cx, cy, rx, ry, k):
    """A pan's playing surface, seen from a little above: a bright rolled rim, the steel dished inside it, and the
    ring of oval notes hammered into it. The light of the chord spreads over it from the middle in a soft ring."""
    out = {}
    t = (k - DROP - 1) / 7                                              # 0..1 while the ring crosses the pan
    for y in range(cy - ry - 1, cy + ry + 2):
        for x in range(cx - rx - 1, cx + rx + 2):
            u, v = (x - cx) / (rx + .35), (y - cy) / (ry + .35)
            d = math.hypot(u, v)
            if d > 1:
                continue
            if math.hypot(u * (rx + .35) / (rx - .75), v * (ry + .35) / (ry - .75)) > 1:
                out[(x, y)] = M('sp_silver', 8.8 - 1.0 * u + (.6 if v > .3 else -.8), .2)
                continue
            # a dish: its far side is in shade and its near side takes the light
            step = (6.4 if is_note(x - cx, y - cy, u, v, rx, ry) else 3.5 if rx in NOTES else 3.0) + .7 * u + .9 * v
            if 0 <= t <= 1.2:
                step += 2.6 * ease(min(1, (k - DROP) / 3)) * (1 - ease((t - .75) / .45)) * math.exp(-((d - t) / .28) ** 2)
            out[(x, y)] = M('sp_silver', step, .2)
    return out


def skirt(cx, cy, rx, ry, deep, ramp='sp_silver', ribs=()):
    """The side of a pan: what is left of the oil drum, `deep` rows of it, with a band of light down it."""
    out = {}
    for x in range(cx - rx, cx + rx + 1):
        u = (x - cx) / (rx + .35)
        y0 = cy + ry * math.sqrt(max(0, 1 - u * u))
        shine = 5.4 * math.exp(-((u + .5) / .26) ** 2) + 2.0 * math.exp(-((u - .72) / .16) ** 2)
        for y in range(round(cy), round(y0 + deep) + 1):
            j = round(y - y0)
            out[(x, y)] = M(ramp, 2.4 + shine * .75 + (1.6 if j in ribs else -1.0 if j - 1 in ribs else 0), .3)
    return out


def stand(x0, x1, top, foot, bar=False):
    """A pan's stand: two bright posts with the pan hung between them, on splayed feet. bar: one across, low down."""
    out = {}
    for x, s in ((x0, -1), (x1, 1)):
        for y in range(top, foot + 1):
            out[(x, y)] = M('sp_silver', 7.4 if s < 0 else 6.0, .2)
        for i in (-1, 0, 1):
            out[(x + i, foot)] = M('sp_silver', 5.0, .2)
    for x in range(x0 + 1, x1 if bar else x0):
        out[(x, foot - 3)] = M('sp_silver', 4.6, .2)
    return out


# ---- the players. A head is 11 wide, its middle in column 5; row 0 is the top of it

def tones(shirt=5.6):
    return {'s': M('st_cloth_gold', shirt, .4), 'S': M('st_cloth_gold', shirt - 1.6, .4)}


WOMAN = dict(tones(), h=M('st_hair_black', 3.4, .3), L=M('st_hair_black', 6.6, .3), f=M('st_skin_d', 6.6, .4), F=M('st_skin_d', 5.2, .4),
             t=M('st_cloth_teal', 6.6, .2), T=M('st_cloth_teal', 5.2, .2), e=C('#1C0C14'), m=C('#8A3434'), g=C('#FFD868'),
             d=M('st_denim', 3.6, .3), b=M('st_cloth_white', 6.4, .3), B=M('st_cloth_white', 4.4, .3))
ELDER = dict(tones(), h=M('st_hair_grey', 6.0, .3), L=M('st_hair_grey', 8.0, .3), f=M('st_skin_c', 6.6, .4), F=M('st_skin_c', 5.2, .4),
             e=C('#1C0C14'), m=C('#8A3A34'), d=M('st_cloth_white', 3.0, .3), b=M('st_wood', 4.0, .3), B=M('st_wood', 2.8, .3))
YOUTH = dict(tones(), h=M('st_hair_black', 3.0, .3), L=M('st_hair_black', 6.2, .3), f=M('st_skin_e', 7.2, .4), F=M('st_skin_e', 5.8, .4),
             e=C('#14080E'), m=C('#7C3436'), d=M('st_denim', 3.0, .3), b=M('st_wood', 4.0, .3), B=M('st_wood', 2.8, .3))

WOMAN_HEAD = ['....LLLh...',            # her braids hang to the shoulder under a turquoise band, with gold beads
              '..LLhhhhh..',
              '.Lhhhhhhhh.',
              '.ttttttttT.',
              '.Lfffffffh.',
              '.Lfffffffh.',
              '.LfffffffL.',
              '.hfffffffL.',
              '.L.ffffF.h.',
              '.h..fFF..L.',
              '.L.......h.',
              '.g.......g.']
ELDER_HEAD = ['...LLLLL...',
              '..LLhhhhh..',
              '..hhhhhhhh.',
              '..hffffffh.',
              '..ffffffff.',
              '..ffffffff.',
              '..fffffffF.',
              '..fffffffF.',
              '...fffffF..',
              '....fFF....']
YOUTH_HEAD = ['...LLLLL...',
              '..Lhhhhhh..',
              '..hhhhhhhh.',
              '..hhhhhhhh.',
              '..hfffffff.',
              '..ffffffff.',
              '..fffffffF.',
              '..fffffffF.',
              '...fffffF..',
              '....fFF....']


def head(rows, g, look):
    """A head with its eyes and a small closed mouth. look: -1, 0 or 1, the way it is turned: the face moves
    over and the hair behind shows on the other side."""
    out = sprite(rows, g)
    if look:
        back, low = (2, 3) if look > 0 else (8, 9), 7 if rows is WOMAN_HEAD else 5
        for (x, y), p in list(out.items()):
            if 4 <= y <= low and x in back:
                out[(x, y)] = g['h']
    for x in (4, 7):
        out[(x + look, 5)] = g['e']
    for x in (5, 6):
        out[(x + look, 7)] = g['m']
    return out


TORSO = ['....sfFs....',
         '..ssssssss..',
         '.ssssssssSS.',
         'ssssssssssSS',
         'ssssssssssSS']


def limb(points, cell, width=2):
    out = {}
    for (xa, ya), (xb, yb) in zip(points, points[1:]):
        for x, y in line(xa, ya, xb, yb):
            for i in range(width):
                out[(x + i, y)] = cell
    return out


def stick(hand, tip):
    """A short stick from the hand to its round rubber tip."""
    out = {q: STICK for q in line(*hand, *tip)}
    x, y = tip
    out.update({(x, y): TIP_LIT, (x + 1, y): TIP, (x, y + 1): TIP, (x + 1, y + 1): TIP})
    return out


def arm(side, shoulder, elbow, hand, tip, g):
    fig = outlined(stick(hand, tip), EDGE)
    a = limb([elbow, hand], g['f' if side < 0 else 'F'])
    x, y = hand
    a.update({(x + i, y + j): g['f'] for i in (0, 1) for j in (0, 1)})
    a.update(limb([shoulder, elbow], g['s' if side < 0 else 'S'], 3))
    fig.update(outlined(a, EDGE))
    fig.update(stick(hand, tip))
    fig.update(a)
    return fig


def player(k, rows, g, cx, top, deck, spread, look, waist=14):
    """A player behind a pan, as (body, arms), so that the pan goes between them. cx: the middle of the body; top:
    the row of the top of the head; deck: the row of the pan's middle; spread: how far apart the tips fall."""
    pose, dx = now(PLAY, k), now(SWAY, k)
    turn = look if LIFT <= k < DROP else 0
    bow = 1 if DROP <= k < DROP + 4 else 0
    rise = -1 if pose == 'up' else 0
    body = sprite(TORSO, g, cx - 6, top + 9)
    for y in range(top + 14, top + 10 + waist):
        for x in range(cx - 4, cx + 5):
            body[(x, y)] = g['S' if x > cx + 2 else 's']
    body = moved(body, dx, 0)
    body.update(moved(head(rows, g, turn), cx - 5 + dx, top + bow + rise))
    body = outlined(sk.rim(body, (-1, 0), 1.2))
    arms = {}
    for side in (-1, 1):
        def at(x, y):
            return cx + side * x - (1 if side > 0 else 0), y
        low = {'a': side < 0, 'b': side > 0, 'down': True}.get(pose)
        sh = (at(6, -1)[0] + dx, top + 11)
        if pose in ('up', 'half'):
            lift = 0 if pose == 'up' else 4
            elbow = (at(8, 0)[0] + dx, top + 14)
            hand = (at(9, 0)[0] + dx, top + 8 + lift)
            tip = (at(8, 0)[0] + dx, top + 2 + lift)
        else:
            elbow = (at(8, 0)[0] + dx, top + 15)
            hand = (at(spread + 3 if spread < 6 else spread - 2, 0)[0] + dx, deck - 4)
            tip = (at(spread, 0)[0], deck) if low else (at(4 if spread < 6 else 3, 0)[0] + dx, deck - 8)
        arms.update(arm(side, sh, elbow, hand, tip, g))
    return body, arms


def legs(cx, y0, foot, g):
    out = {}
    for x0 in (cx - 4, cx + 1):
        rect(out, x0, y0, x0 + 3, foot - 2, g['d'])
        rect(out, x0 - (x0 < cx), foot - 1, x0 + 3 + (x0 > cx), foot - 1, g['b'])
        rect(out, x0 - (x0 < cx), foot, x0 + 3 + (x0 > cx), foot, g['B'])
    return outlined(out)


# ---- each player with their pans: (middle, top of the head, row of the pan's middle, row of the feet)

TENOR = {False: (15, 30, 52, 69), True: (27, 20, 44, 62)}
SECONDS = {False: (47, 30, 51, 68), True: (51, 17, 40, 59)}
BASS = (9, 12, 35, 57)


def tenor(f, k, art):
    cx, top, deck, foot = TENOR[art]
    rx, ry = (12, 6) if not art else (10, 5)
    body, arms = player(k, WOMAN_HEAD, WOMAN, cx, top, deck, 4, 1)
    lay(f, legs(cx, deck + 4, foot, WOMAN), body)
    pan = skirt(cx, deck, rx, ry, 4)
    pan.update(stand(cx - rx - 1, cx + rx + 1, deck - 2, foot))
    pan.update(disc(cx, deck, rx, ry, k))
    lay(f, outlined(pan), arms)


def seconds(f, k, art):
    cx, top, deck, foot = SECONDS[art]
    rx, ry, off = (7, 4, 8) if not art else (6, 4, 6)
    body, arms = player(k, ELDER_HEAD, ELDER, cx, top, deck, off, -1)
    lay(f, legs(cx, deck + 4, foot, ELDER), body)
    pans = {}
    for x in (cx - off, cx + off + (0 if not art else 1)):
        one = skirt(x, deck, rx, ry, 6)
        one.update(disc(x, deck, rx, ry, k))
        pans.update(outlined(one))
    posts = stand(cx - off, cx + off, deck + ry + 7, foot, bar=True)
    lay(f, outlined(posts), pans, arms)


def bass(f, k):
    cx, top, deck, foot = BASS
    body, arms = player(k, YOUTH_HEAD, YOUTH, cx, top, deck, 4, 1)
    lay(f, body)
    drum = skirt(cx, deck, 8, 4, foot - deck - 5, 'sp_drum', ribs=(6, 12))
    drum.update(disc(cx, deck, 8, 4, k))
    lay(f, outlined(drum), arms)


# ---- the harbour

HULL = {'r': C('#E8604C'), 'R': C('#B03A48'), 'w': C('#F4ECDC'), 'W': C('#C0B4C4'), 'y': C('#F4C048'), 'b': C('#2E6CB4'),
        'B': C('#24488C'), 'k': C('#2A2448'), 'm': C('#4A3C5C'), 'g': C('#58B878'), 'G': C('#2E7C60')}
BOAT = ['......m.......',
        '......m.......',
        '..wwwwm.......',
        '..wkkwm.......',
        '..wkkwm......w',
        'rrwwwwwrrrrrrr',
        'wwwwwwwwwwwww.',
        'RrrrrrrrrrrR..',
        '.RRRRRRRRRR...']
FAR_BOAT = ['.....m..',
            '.www.m..',
            '.wkw.m.y',
            'bbbbbbbb',
            'yyyyyyy.',
            '.BBBBB..']
LAST_BOAT = ['.m......',
             '.m.www..',
             '.m.wkw.w',
             'gggggggg',
             'wwwwwww.',
             '.GGGGG..']


def hill_top(x, art):
    if art:
        y = 16 - 11.5 * ease((x - 29) / 27) + 1.0 * math.sin(x * .45)
        return round(y) if x >= 29 else 99
    y = 34 - 15 * ease((x - 33) / 34) + .8 * math.sin(x * .45)
    return round(y) if x >= 33 else 99


HOUSES = {True: [(43, 12), (48, 8), (58, 8), (61, 12), (54, 12)], False: [(57, 27), (61, 25), (60, 31), (39, 33)]}
BOATS = {True: [(BOAT, (34, 11), (6, -1), 0), (FAR_BOAT, (23, 10), (5, -1), 6), (LAST_BOAT, (57, 14), (1, -1), 14)],
         False: [(BOAT, (24, 32), (6, -1), 0)]}
LANTERN = {True: 18, False: 5}


def ripple(x, y, k, art):
    """The silver that crosses the water after the chord, from the wall out to the boats and on: 0..1."""
    deep = WALL[art] - HORIZON[art]
    t = (k - DROP - 1) / 13
    if not 0 <= t <= 1.15:
        return 0
    at = WALL[art] + 3 - (deep + 7) * t + .0028 * (x - 34) ** 2         # a wide arc, bowed towards the boats
    broken = .68 + .32 * (math.sin(x * .62 + 2.3 * y) > -.35)           # in level glints, not a solid band
    return broken * ease((k - DROP) / 3) * math.exp(-((y - at) / (.06 * deep + 1)) ** 2)


def harbour(k, art):
    f = {}
    h, w, q = HORIZON[art], WALL[art], QUAY[art]
    sk.sky(f, ART_SKY if art else SKY, 0, h - 1)
    bright = swell(k, *LAMPS)
    for x in range(N):
        for y in range(max(0, hill_top(x, art)), h):
            d = y - hill_top(x, art)
            n = math.sin(x * .9 + y * .7) + math.sin(x * .37 - y * 1.3)
            put(f, x, y, C('#5C9478' if d == 0 else '#3C7464' if n > .7 else '#326458'))
    for x, y in HOUSES[art]:
        put(f, x, y, C('#FFD880'))
        put(f, x + 1, y, C('#E0A058'))
    for y in range(h, w):
        for x in range(N):
            c = sk.stops_colour(SEA, (y - h) * (1 if art else 1.8))
            s = math.sin(x * .5 + 2.1 * y) + math.sin(x * .23 - 1.3 * y)    # long level streaks, violet and pale
            c = mix(c, '#8C78B8', .34) if s > .9 else mix(c, '#A8E0E0', .22) if s < -1.2 else c
            r = ripple(x, y, k, art)
            c = mix(c, '#E8F4FA', round(4 * .8 * r) / 4 * .9)
            put(f, x, y, C(c))
    for rows, (bx, by), (lx, ly), late in reversed(BOATS[art]):
        by += now(BOB, k + late)
        foot = by + len(rows)
        for j in range(3):                                              # its reflection, and its lamp's
            for x in range(bx + 1, bx + len(rows[0]) - 2):
                if h <= foot + j < w and (x + j) % 5:
                    f[(x, foot + j)] = C(mix(f[(x, foot + j)][1], '#2A3C70', .5 - .14 * j))
            if h <= foot + j < w:
                for i in ((0, 1) if j != 1 else (1, 2)):
                    f[(bx + lx + i, foot + j)] = C(mix(f[(bx + lx + i, foot + j)][1], '#FFD488', (.34 + .4 * bright) * (1 - .22 * j)))
        lay(f, outlined(sprite(rows, HULL, bx, by), C('#2A2850')))
        for j in range(-3, 4):
            for i in range(-3, 4):
                d = math.hypot(i, j)
                p = (bx + lx + i, by + ly + j)
                if 0 < d < 3.4 and p in f and (p[0] - bx, p[1] - by - 1) != (lx, ly):
                    f[p] = C(mix(f[p][1], '#FFDC90', (.16 + .42 * bright) * (1 - d / 3.4)))
        put(f, bx + lx, by + ly, C(mix('#FFC860', '#FFFCE0', bright)))
        put(f, bx + lx + 1, by + ly, C(mix('#E89C48', '#FFF0B8', bright)))
    # the harbour wall: a pale coping, then courses of stone blocks; the paving below it
    for x in range(N):
        for y in range(w, N):
            if y < w + 2:
                p = M('sp_stone', 7.2 if y == w else 6.0, .5)
                if (x + 3) % 11 == 0:
                    p = M('sp_stone', 4.4, .5)
            elif y < q:
                course = (y - w - 2) // 4
                joint = (y - w - 2) % 4 == 3 or (x + 5 * course) % 9 == 0
                p = M('sp_stone', 2.2 if joint else 4.4 + .6 * math.sin(2.4 * ((x + 5 * course) // 9) + course), .5)
            else:
                p = M('sp_stone', 4.8 - .06 * (y - q) - (.9 if (y - q) % 5 == 4 else 0), .5)
                if y == q:
                    p = M('sp_stone', 2.4, .5)
            put(f, x, y, p)
    return f


def lantern(f, art):
    """The harbour lamp, just lit, on its iron post."""
    x, top = LANTERN[art], 4 if art else 9
    post = {}
    for y in range(top + 8, WALL[art] + 1):
        post[(x, y)] = C('#3A3560')
        post[(x + 1, y)] = C('#262244')
    lamp = sprite(['..kk..', '.kkkk.', 'kkkkkk', '.lLLl.', '.lLLl.', '.llll.', '..kk..', '..kk..'],
                  {'k': C('#262244'), 'l': C('#FFCE70'), 'L': C('#FFF6D0')}, x - 2, top)
    for y in range(top - 5, top + 13):
        for i in range(-9, 11):
            d = math.hypot(i - .5, y - top - 4) / (9 if art else 7.5)
            p = f.get((x + i, y))
            if p and p[0] == 'c' and d < 1:
                f[(x + i, y)] = C(mix(p[1], '#FFC880', .42 * (1 - d) ** 1.4))
    lay(f, post, lamp)


def shadow(f, cx, y, half):
    for j, less in ((-1, 2), (0, 0), (1, 2)):
        for x in range(cx - half + less, cx + half - less + 1):
            p = f.get((x, y + j))
            if p and p[0] == 'm':
                f[(x, y + j)] = M(p[1], p[2] - 1.8, p[3])


def frames(art):
    out = []
    lights = [(glow(LANTERN[art], 22 if art else 24, 34, 1.6), '#FFC880')]
    for k in range(FRAMES):
        f = harbour(k, art)
        lantern(f, art)
        if art:
            shadow(f, BASS[0], BASS[3], 11)
            shadow(f, SECONDS[art][0], SECONDS[art][3], 12)
            shadow(f, TENOR[art][0], TENOR[art][3], 13)
            bass(f, k)
        seconds(f, k, art)
        tenor(f, k, art)
        out.append(sk.render(f, lights, k))
    return out


KEEP = {INK}


def paint(v):
    sk.press(v, FITTED[v.art])


if __name__ == '__main__':
    FITTED = sk.settle({art: frames(art) for art in (False, True)}, KEEP)
    _, problems, code = sk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=KEEP, skies={'the evening sky': SKY[:3]})
    for version in ('face', 'art'):
        sk.key_frames(SLUG, (0, 4, LIFT, HIGH + 1, DROP + 1, DROP + 4, DROP + 7, 38), version)
        sk.every_frame(SLUG, version)
    sk.panel_view(SLUG, (0, HIGH + 1, DROP + 4))
    sk.finish(problems, code)
