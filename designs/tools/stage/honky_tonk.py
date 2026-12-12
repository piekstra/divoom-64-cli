"""honky-tonk: Honky-Tonk, the second of Music II: Stage and Street. A small wooden dance hall at night, all
indoors: dark plank walls, amber lamps, and a big pink neon cowboy boot with a blue spur. Three line dancers
stand side by side on the boards and step together: an older man with a grey moustache in a cream hat, a woman
with long dark hair in a red shirt, a denim skirt and white boots, and a young person in a green checked shirt
and a brown hat. The art version shows the sign large on the wall and a fiddler on a low stage behind them.

The story, once a loop: hands on their belts, they step right, together, step left, together. They bend their
knees, then kick the right heel out, all three at once, the two in hats touching the brim and the woman with
her arm up; they hold it while the neon slowly warms, stomp with a little dust, and stand easy again.

A dancer's feet only ever rest on two spots each (FOOT pixels apart), and a foot leaves the floor to get from
one to the other: check_feet() holds every planted boot still. The face keeps the plank wall behind the clock,
with the small sign in the right-hand column and a lamp in the left, and leaves the fiddler out."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_kit as sk  # noqa: E402
from stage_kit import C, M, N, INK, lay, line, mirror, mix, moved, outlined, put, rect, sprite  # noqa: E402

SLUG = 'honky-tonk'
FRAMES = 48
SPEED = 200
META = {"title": "Honky-Tonk", "category": "creative",
        "description": "Three line dancers kick up their heels in a little wooden dance hall, under a glowing pink "
                       "neon boot. #music #linedance #pixelart"}

SOLES = 61                  # the row the dancers' soles stand on
WALL_FOOT = 47              # the first row of the floor
FOOT = 4                    # how far a side step goes
CENTRES = (11, 30, 49)      # the dancers' middles, feet together on the left-hand spot

# ---- when things happen (frames): (legs, how far right the body is, arms). Every pose holds 2 frames or more

BEND, KICK, STOMP, STAND = 26, 28, 35, 38
TIMELINE = [(0, ('stand', 0, 'belt')), (4, ('lift_r', 0, 'belt')), (6, ('wide', 3, 'belt')), (10, ('lift_l', 4, 'belt')),
            (12, ('stand', 4, 'belt')), (15, ('lift_l', 4, 'belt')), (17, ('wide', 1, 'belt')),
            (21, ('lift_r', 0, 'belt')), (23, ('stand', 0, 'belt')), (BEND, ('bend', 0, 'belt')),
            (KICK, ('kick', -1, 'show')), (STOMP, ('bend', 0, 'belt')), (STAND, ('stand', 0, 'belt')), (FRAMES, None)]
BASE = {'stand': None, 'lift_r': 0, 'wide': 2, 'lift_l': 4, 'bend': 0, 'kick': 0}     # where the legs stand
# the bow: how far along its line the hand has drawn it
BOW = [(0, 0), (7, 1), (9, 2), (18, 1), (20, 0), (30, 1), (32, 2), (41, 1), (43, 0), (FRAMES, None)]

EYE, MOUTH = C('#24121C'), C('#8A3434')

# ---- the dancers: legs, then bodies, then heads, as character grids. d, D and e cloth; r and R boot; s sole;
# f and F skin. The middle of a leg grid is column 8; each is as tall as the hips are high.

MAN_LEGS = {
    'stand': ['....dddddddDD....',
              '....ddddDdddD....',
              '....dddD.dddD....',
              '....dddD.dddD....',
              '....dddD.dddD....',
              '....dddD.dddD....',
              '....dddD.dddD....',
              '....yrrR.yrrR....',
              '....rrrR.rrrR....',
              '....rrrR.rrrR....',
              '...yrrrR.rrrrR...',
              '..yrrrRR.rrrrrR..',
              '..sss.ss.ss.sss..'],
    'wide': ['....dddddddDD....',
             '....ddddDdddD....',
             '...ddddD.ddddD...',
             '...dddD...dddD...',
             '...dddD...dddD...',
             '..dddD.....dddD..',
             '..yrrR.....yrrR..',
             '..rrrR.....rrrR..',
             '..rrrR.....rrrR..',
             '.yrrrR.....rrrrR.',
             'yrrrRR.....rrrrrR',
             'sss.ss.....ss.sss'],
    'lift_r': ['....dddddddDD....',
               '....dddddddddD...',
               '....dddDDdddddD..',
               '....dddD..ddddD..',
               '....dddD...dddD..',
               '....dddD...yrrR..',
               '....dddD...rrrR..',
               '....yrrR...rrrR..',
               '....rrrR...rrrrR.',
               '....rrrR...rrrrrR',
               '...yrrrR...ss.sss',
               '..yrrrRR.........',
               '..sss.ss.........'],
    'bend': ['....dddddddDD....',
             '...dddddDddddD...',
             '..dddddD.dddddD..',
             '..ddddD...ddddD..',
             '...yrrR...yrrR...',
             '....rrrR.rrrR....',
             '....rrrR.rrrR....',
             '...yrrrR.rrrrR...',
             '..yrrrRR.rrrrrR..',
             '..sss.ss.ss.sss..'],
    'kick': ['....dddddddDD........',
             '....dddddddddD.......',
             '....dddDDdddddD...r..',
             '....dddD.DddddyR..rr.',
             '....dddD...Ddyrrrrrrs',
             '....dddD.....rrrrrrrs',
             '....dddD......Rrrrrrs',
             '....yrrR........Rrrs.',
             '....rrrR..........ss.',
             '....rrrR.............',
             '...yrrrR.............',
             '..yrrrRR.............',
             '..sss.ss.............']}
SLIM_LEGS = {
    'stand': ['.....dddddD......',
              '.....dddddD......',
              '.....ddD.ddD.....',
              '.....ddD.ddD.....',
              '.....ddD.ddD.....',
              '.....ddD.ddD.....',
              '.....yrR.yrR.....',
              '.....rrR.rrR.....',
              '.....rrR.rrR.....',
              '....yrrR.rrrR....',
              '...yrrRR.rrrrR...',
              '...sss.s.s.sss...'],
    'wide': ['.....dddddD......',
             '.....dddddD......',
             '....dddD.dddD....',
             '....ddD...ddD....',
             '...dddD...dddD...',
             '...yrR.....yrR...',
             '...rrR.....rrR...',
             '...rrR.....rrR...',
             '..yrrR.....rrrR..',
             '.yrrRR.....rrrrR.',
             '.sss.s.....s.sss.'],
    'lift_r': ['.....dddddD......',
               '.....ddddddD.....',
               '.....ddDddddD....',
               '.....ddD..dddD...',
               '.....ddD...yrR...',
               '.....ddD...rrR...',
               '.....yrR...rrR...',
               '.....rrR...rrrR..',
               '.....rrR...rrrrR.',
               '....yrrR...s.sss.',
               '...yrrRR.........',
               '...sss.s.........'],
    'bend': ['.....dddddD......',
             '....ddddddddD....',
             '...dddDD.ddddD...',
             '...dddD...dddD...',
             '....yrR...yrR....',
             '.....rrR.rrR.....',
             '....yrrR.rrrR....',
             '...yrrRR.rrrrR...',
             '...sss.s.s.sss...'],
    'kick': ['.....ddddddD.........',
             '.....dddddddD.....r..',
             '.....ddDDddddyR...rr.',
             '.....ddD..Ddyrrrrrrs.',
             '.....ddD....rrrrrrrs.',
             '.....ddD.....Rrrrrrs.',
             '.....yrR........Rss..',
             '.....rrR.............',
             '.....rrR.............',
             '....yrrR.............',
             '...yrrRR.............',
             '...sss.s.............']}
SKIRT_LEGS = {
    'stand': ['.....ddddddD.....',
              '....ddddddddD....',
              '....dddddddDD....',
              '...ddddddddDDD...',
              '...ddddddddDDD...',
              '...eeeeeeeeeee...',
              '.....ffF.ffF.....',
              '.....yrR.yrR.....',
              '.....rrR.rrR.....',
              '.....rrR.rrR.....',
              '....yrrR.rrrR....',
              '...yrrRR.rrrrR...',
              '...sss.s.s.sss...'],
    'wide': ['.....ddddddD.....',
             '....ddddddddD....',
             '...dddddddddDD...',
             '...dddddddddDD...',
             '..dddddddddddDD..',
             '..eeeeeeeeeeeee..',
             '...yrR.....yrR...',
             '...rrR.....rrR...',
             '...rrR.....rrR...',
             '..yrrR.....rrrR..',
             '.yrrRR.....rrrrR.',
             '.sss.s.....s.sss.'],
    'lift_r': ['.....ddddddD.....',
               '....ddddddddD....',
               '....ddddddddDD...',
               '...ddddddddddDD..',
               '...ddddddddddDD..',
               '...eeeeeeeeeeee..',
               '.....ffF...yrR...',
               '.....yrR...rrR...',
               '.....rrR...rrrR..',
               '.....rrR...rrrrR.',
               '....yrrR...s.sss.',
               '...yrrRR.........',
               '...sss.s.........'],
    'bend': ['.....ddddddD.....',
             '....ddddddddD....',
             '...dddddddddDD...',
             '..dddddddddddDD..',
             '..eeeeeeeeeeeee..',
             '....yrR...yrR....',
             '.....rrR.rrR.....',
             '....yrrR.rrrR....',
             '...yrrRR.rrrrR...',
             '...sss.s.s.sss...'],
    'kick': ['.....ddddddD.........',
             '....ddddddddD........',
             '....ddddddddddD...r..',
             '...dddddddddddeyR.rr.',
             '...dddddddddeffyrrrrs',
             '...eeeeeeeeeefFrrrrrs',
             '.....ffF......Rrrrrs.',
             '.....yrR.........ss..',
             '.....rrR.............',
             '.....rrR.............',
             '....yrrR.............',
             '...yrrRR.............',
             '...sss.s.............']}

# bodies, neck to belt: the middle is column 6 (man) or 5
MAN_BODY = ['...vbfFFbV...',
            '..vvbbfbbvV..',
            '.bvvvbbbvvVb.',
            '.bvvvbcbvvVb.',
            '..vvvbbbvvV..',
            '..vvvbcbvvV..',
            '..vvvbbbvvV..',
            '..vvvbcbvvV..',
            '..kkkkykkkk..']
WOMAN_BODY = ['...bfFFb...',
              '..bbbfbbB..',
              '.bbbbbbbbB.',
              '.bbbbbbbBB.',
              '..bbbbbbB..',
              '..bbbbbbB..',
              '...bbbbB...',
              '...kkyyk...']
YOUTH_BODY = ['...bfFFb...',
              '..cbbcbbc..',
              '.ccccccccc.',
              '.bcbbcbbcB.',
              '..cbbcbbc..',
              '..ccccccc..',
              '...bbcbB...',
              '...kkykk...']

MAN_HEAD = ['....wwWww....',
            '...wwwWwwW...',
            '...wwwwwwW...',
            '.w.nnnnnnn.w.',
            'wwwwwwwwwwwww',
            '..WWWWWWWWW..',
            '...gffffFg...',
            '...fefffeF...',
            '...ffffFfF...',
            '...fgggggF...',
            '....ffmfF....']
WOMAN_HEAD = ['...HHHHH...',
              '..HLLHHHH..',
              '.HLLHHHHHH.',
              '.HLHfffffH.',
              '.HHfffffFH.',
              '.HHefffeFH.',
              '.HHfffffFH.',
              '.HHffmmfFH.',
              '.HHHfffFHH.',
              '.HHH...HHH.',
              '.jHH...HHj.',
              '..jj...jj..']
YOUTH_HEAD = ['...wwWww...',
              '..wwwWwwW..',
              '..wwwwwwW..',
              'w.nnnnnnn.w',
              'wwwwwwwwwww',
              '.WWWWWWWWW.',
              '..HfffffH..',
              '..HefffeH..',
              '..HfffffF..',
              '...fmmfF...',
              '....fFF....']


def cloth(ramp, step, dark, recv=.25):
    return M(ramp, step, recv), M(ramp, dark, recv)


def person(**parts):
    """A legend from (ramp, light step, dark step) by the two letters it colours."""
    out = {'e': EYE, 'm': MOUTH, 'y': M('st_brass', 8.0, .2), 's': C('#5A3630')}
    for letters, (ramp, hi, lo) in parts.items():
        out[letters[0]], out[letters[1]] = cloth(ramp, hi, lo)
    return out


DANCERS = [
    dict(legs=MAN_LEGS, body=MAN_BODY, head=MAN_HEAD, mid=6, skin=('st_skin_b', 6.2, 4.4), sleeve=('st_cloth_blue', 5.6, 4.0),
         hat=True,
         legend={**person(fF=('st_skin_b', 6.2, 4.4), bB=('st_cloth_blue', 5.8, 4.0), vV=('st_wood', 4.2, 2.8),
                          wW=('st_cloth_white', 8.2, 6.0)),
                 'n': M('st_cloth_red', 4.0, .2), 'g': M('st_hair_grey', 8.0, .2), 'c': M('st_cloth_white', 8.0, .1),
                 'k': M('st_black', 2.6, .2)},
         lower=person(dD=('st_denim', 4.2, 2.6), rR=('st_wood', 5.8, 3.8))),
    dict(legs=SKIRT_LEGS, body=WOMAN_BODY, head=WOMAN_HEAD, mid=5, skin=('st_skin_d', 7.2, 5.2), sleeve=('st_cloth_red', 5.4, 3.8),
         hat=False,
         legend={**person(fF=('st_skin_d', 7.2, 5.2), bB=('st_cloth_red', 5.4, 3.8), HL=('st_hair_black', 4.4, 6.6)),
                 'j': M('st_hair_black', 3.0, .2), 'k': M('st_black', 2.6, .2), 'y': M('st_brass', 8.0, .2)},
         lower={**person(dD=('st_denim', 5.8, 4.2), rR=('st_cloth_white', 7.6, 5.2), fF=('st_skin_d', 6.0, 4.4)),
                'e': M('st_denim', 7.4, .2), 'y': M('st_cloth_white', 9.0, .2)}),
    dict(legs=SLIM_LEGS, body=YOUTH_BODY, head=YOUTH_HEAD, mid=5, skin=('st_skin_a', 6.6, 4.8), sleeve=('st_cloth_green', 5.2, 3.8),
         hat=True,
         legend={**person(fF=('st_skin_a', 6.4, 4.8), bB=('st_cloth_green', 4.8, 3.6), wW=('st_wood', 5.4, 3.4)),
                 'n': M('st_brass', 6.6, .2), 'H': M('st_hair_brown', 5.0, .2), 'c': M('st_cloth_green', 7.6, .2),
                 'k': M('st_wood', 3.0, .2)},
         lower=person(dD=('st_denim', 5.6, 4.0), rR=('st_drum', 5.0, 3.2)))]


def limb(points, cell, width=2):
    out = {}
    for (xa, ya), (xb, yb) in zip(points, points[1:]):
        for x, y in line(xa, ya, xb, yb):
            for i in range(width):
                out[(x + i, y)] = cell
    return out


def legs_of(who, legs):
    grids = who['legs']
    if legs == 'lift_l':
        return mirror(sprite(grids['lift_r'], who['lower']), 17), len(grids['lift_r'])
    return sprite(grids[legs], who['lower']), len(grids[legs])


def dancer(n, k):
    """Dancer n's cells in frame k, the edge round them included."""
    who = DANCERS[n]
    (legs, dx, arms), _, _ = sk.pose_at(TIMELINE, k)
    base = dx if BASE[legs] is None else BASE[legs]
    px, tall = legs_of(who, legs)
    x, hip = CENTRES[n], SOLES + 1 - tall
    low = moved(px, x + base - 8, hip)
    w = who['mid']                                    # the body's half width, and where its sides are
    neck = hip - len(who['body'])
    upper = sprite(who['body'], who['legend'], -w, 0)
    skin, sleeve = M(*who['skin'][:2], .25), M(*who['sleeve'][:2], .25)
    dark = M(who['sleeve'][0], who['sleeve'][2], .25)
    belt = len(who['body']) - 1
    side = w - 2 if n else 5
    out = 4 if n else 3                               # how far the elbows stand out
    left = limb([(-side - 1, 2), (-side - out, 4), (-side - 2, 6)], sleeve)
    if arms == 'belt':
        right = limb([(side, 2), (side + out - 1, 4), (side + 1, 6)], dark)
    else:                                             # one hand stays on the belt, the other goes up
        if who['hat']:
            right = limb([(side, 2), (side + 4, 1), (side + 4, -1)], dark)     # the elbow is out, the
            right.update(limb([(side + 4, -2), (w - 1, -5)], skin))            # fingers at the brim's end
            right.update({(w, -6): skin, (w + 1, -6): skin})
        else:
            right = limb([(side, 2), (side + 3, 0), (side + 4, -3)], dark)
            right.update(limb([(side + 4, -4), (side + 4, -6)], skin))
            right.update({(side + 4, -7): skin, (side + 5, -7): skin, (side + 5, -8): skin, (side + 3, -6): skin})
    hand = {(-side, belt - 1): skin, (-side - 1, belt - 1): skin, (-side, belt): skin}
    if arms == 'belt':
        hand.update({(side, belt - 1): skin, (side + 1, belt - 1): skin, (side, belt): skin})
    head = sprite(who['head'], who['legend'], -w, 0)
    rise = 9 if n == 1 else 11                        # her hair falls over her shoulders
    fig = dict(low)
    for px in (upper, left, right, hand):
        fig.update(moved(px, x + dx, neck))
    fig.update(moved(head, x + dx, neck - rise))
    if arms == 'show':                                # the hand is in front of the brim
        fig.update(moved({q: p for q, p in right.items() if p == skin}, x + dx, neck))
    return outlined(fig)


def check_feet():
    """Every sole that is on the floor stays where it is from one frame to the next, or has left the floor."""
    bad = []
    for n, who in enumerate(DANCERS):
        before = None
        for k in range(FRAMES + 1):
            (legs, dx, _), _, _ = sk.pose_at(TIMELINE, k % FRAMES)
            base = dx if BASE[legs] is None else BASE[legs]
            px, tall = legs_of(who, legs)
            xs = {x + base for (x, y) in px if y == tall - 1}
            if before is not None and xs != before and not (xs < before or xs > before):
                bad.append((n, k))
            before = xs
    print('feet:', bad or 'planted boots never slide')
    return bad


# ---- the fiddler (art only): the fiddle under the chin, on the side away from the bow hand

FIDDLER = {**person(fF=('st_skin_e', 7.0, 5.0), bB=('st_cloth_teal', 5.0, 3.4), dD=('st_black', 4.0, 2.8)),
           'H': M('st_hair_black', 4.0, .3), 'r': M('st_wood', 5.0, .3), 'o': M('st_hair_copper', 6.6, .2),
           'O': M('st_hair_copper', 4.4, .2), 'n': C('#4A2A28')}
FIDDLER_BODY = ['...............',
                '...HHHHH.......',
                '..HHHHHHH......',
                '..HfffffH......',
                '...feffeF......',
                '...fffffF......',
                '...ffmmF.......',
                '....fFF........',
                '..bbbbbbbB.....',
                '.bbbbbbbbbB....',
                '.bbbbbbbbbB....',
                '.bbbbbbbbB.....',
                '...bbbbbB......',
                '...bbbbbB......',
                '...ddddDD......',
                '...dddDdD......',
                '...ddD.dD......',
                '...ddD.dD......',
                '...ddD.dD......',
                '...ddD.dD......',
                '..rrr..rrr.....']
FX, FY = 41, 8


def fiddler(k):
    draw = sk.pose_at(BOW, k)[0]
    out = sprite(FIDDLER_BODY, FIDDLER, FX, FY)
    skin, dark = FIDDLER['f'], FIDDLER['B']
    # the arm under the neck, then the fiddle out from under the chin, then the fingers
    out.update(moved(limb([(9, 10), (12, 13), (14, 10)], dark), FX, FY))
    violin = ['.oo.oo.......',
              'oooooooo.....',
              'OonoonnnnnnO.',
              'OOOOOOO...nOO',
              '.OO.OO.......']
    out.update(sprite(violin, FIDDLER, FX + 5, FY + 7))
    out.update(moved({(14, 10): skin, (15, 10): skin, (14, 9): skin}, FX, FY))
    out = outlined(out)
    # the bow runs on one line across the strings; the hand slides along it
    hx, hy = FX + 7 - 2 * draw, FY + 12 + 2 * draw
    bow = {q: M('st_sand', 9.0, .1) for q in line(hx, hy, hx + 11, hy - 11)}
    arm = limb([(FX + 1, FY + 9), (FX - 1 - draw, FY + 13 + draw), (hx - 1, hy)], FIDDLER['b'])
    out.update(outlined(arm))
    out.update(bow)
    out.update({(hx, hy): skin, (hx + 1, hy): skin, (hx, hy + 1): skin})
    return out


# ---- the neon boot

PINK, HOT, BLUE, PALE = '#F03C86', '#FF9CC0', '#3C8CF0', '#A8DCFF'


def path(*pts):
    return [q for a, b in zip(pts, pts[1:]) for q in line(*a, *b)]


def sign(art):
    """(pink tube, blue tube) of the sign."""
    if art:
        pink = path((9, 4), (11, 4), (14, 6), (17, 4), (19, 4), (19, 13), (22, 16), (28, 19), (32, 23), (31, 24), (22, 24),
                    (17, 21), (15, 21), (14, 25), (9, 25), (9, 4))
        blue = path((10, 18), (14, 18), (18, 15)) + path((8, 18), (6, 18)) + \
            [(5, 17), (5, 19), (4, 16), (3, 17), (3, 19), (4, 20), (2, 18)] + path((14, 9), (16, 12), (14, 15), (12, 12), (14, 9))
        return set(pink), set(blue) - set(pink)
    rows = ['pppp....',
            'p..p....',
            'p..p....',
            'p..p....',
            'p..p....',
            'p..p....',
            'p..pp...',
            'p....pp.',
            'p......p',
            'p..ppppp',
            'p..p....',
            'pppp....']
    pink = {(i + 55, j + 6) for j, r in enumerate(rows) for i, c in enumerate(r) if c == 'p'}
    return pink, {(56, 11), (57, 11)}


def level(k):
    """How bright the neon is: a slow hum, and a little warmer for the kick."""
    return sk.breath(k, FRAMES, .25, .50, .60) + .40 * sk.swell(k, BEND - 2, KICK + 3, STOMP, STAND + 7)


def neon_parts(art):
    """(cells(k), halo(x, y, k)): the tubes, and how much pink and blue a place takes, 0..1."""
    pink, blue = sign(art)
    _, (pk, _) = sk.neon(pink, PINK, 15 if art else 9, 1.0)
    _, (bl, _) = sk.neon(blue, BLUE, 6 if art else 4, 1.0)
    a = {(x, y): pk(x, y, 0) for x in range(N) for y in range(N)}
    b = {(x, y): bl(x, y, 0) for x in range(N) for y in range(N)}

    # the small sign's glass is filled, so that it reads as a boot and not as lines
    inside = {(x, y) for x, y in a if any((i, y) in pink for i in range(x)) and any((i, y) in pink for i in range(x, N))
              and any((x, j) in pink for j in range(y)) and any((x, j) in pink for j in range(y, N))}

    def cells(k):
        u = level(k)
        out = {} if art else {q: mix('#70204A', '#A0386C', u) for q in inside}
        out.update({q: mix(PINK, HOT, u) for q in pink})
        out.update({q: mix(BLUE, PALE, u) for q in blue})
        return out

    def halo(x, y, k):
        u = level(k)
        if not art:                                       # steady beside the clock, and fading out towards it
            away = max(x - 54, y - 27, 0)
            u = .55 + (u - .55) * min(1, away / 4)
            fade = min(1, max(0, (x - 50) / 6)) if y < 28 else 1
        else:
            fade = 1
        return a[(x, y)] * (.25 + .55 * u) * fade, b[(x, y)] * (.2 + .3 * u) * fade
    return cells, halo


# ---- the hall

WALL = [(0, '#1C0F14'), (12, '#22131A'), (26, '#2E1A1C'), (44, '#4A2820')]


def wall(x, y):
    seam = x % 8 == 3
    step = .35 + 1.1 * y / WALL_FOOT - (.35 if seam else 0)
    return M('st_wood', max(0, step), .8)


def pendant(f, x, y):
    """An enamel lamp on a cord: a dark green shade with a lit mouth and the bulb under it."""
    for j in range(0, y):
        put(f, x, j, C('#0E080C'))
    for j, w in enumerate((1, 2, 3)):
        rect(f, x - w, y + j, x + w, y + j, M('st_foliage', 3.4 - .3 * j, .1))
        put(f, x - w, y + j, M('st_foliage', 5.4, .1))
    rect(f, x - 2, y + 3, x + 2, y + 3, C('#FFD27A'))
    rect(f, x - 1, y + 4, x + 1, y + 4, C('#FFF2C4'))


def hall(art):
    f = {}
    for y in range(N):
        for x in range(N):
            if y < WALL_FOOT:
                put(f, x, y, wall(x, y))
            else:
                put(f, x, y, M('st_wood', 1.9 + .03 * (y - WALL_FOOT), .9))
    for x in range(-20, N + 24, 8):                       # boards running towards us
        for q in line(x, WALL_FOOT, round(31.5 + (x - 31.5) * 1.45), N - 1):
            put(f, *q, M('st_wood', 1.4, .9))
    rect(f, 0, WALL_FOOT - 2, N - 1, WALL_FOOT - 2, M('st_wood', 2.6, .6))
    rect(f, 0, WALL_FOOT - 1, N - 1, WALL_FOOT - 1, M('st_wood', .3, .3))
    if art:
        stage(f)
        pendant(f, 35, 3)
        pendant(f, 60, 3)
    else:
        pendant(f, 4, 6)
    return f


def stage(f):
    """A low stage across the right of the back wall."""
    rect(f, 35, 28, 63, 29, M('st_wood', 5.0, .5))
    rect(f, 35, 30, 63, 30, M('st_wood', 1.0, .3))
    rect(f, 36, 31, 63, WALL_FOOT, lambda x, y: M('st_wood', 1.4 if (x - 36) % 5 else .7, .6))


def lamps(art):
    if art:
        a, b = sk.glow(35, 9, 26, 2.6), sk.glow(60, 9, 26, 2.6)
        floor = sk.glow(32, 56, 34, 2.0, squash=.5)
        return lambda x, y, k: max(a(x, y, k), b(x, y, k)) + floor(x, y, k)
    a = sk.glow(4, 12, 16, 2.2)
    room = sk.glow(32, 50, 36, 2.4, squash=.7)

    def light(x, y, k):
        near = a(x, y, k) * (min(1, max(0, (14 - x) / 6)) if y < 28 else 1)     # the wall by the clock stays even
        return near + room(x, y, k) * min(1, max(0, (y - 22) / 10))
    return light


def shadows(f, k):
    (legs, dx, _), _, _ = sk.pose_at(TIMELINE, k)
    base = dx if BASE[legs] is None else BASE[legs]
    for cx in CENTRES:
        for x in range(N):
            for y, less in ((61, 1), (62, 0), (63, 3)):
                if abs(x - cx - base) < 9 - less:
                    put(f, x, y, M('st_wood', .7, .3))


DUST = [[(7, 0), (8, 0)],
        [(7, 0), (8, 0), (9, 0), (8, -1)],
        [(8, 0), (9, 0), (9, -1), (8, -2)],
        [(9, -1), (9, -3)]]


def dust(i, cx):
    """A little dust at each side of the boots, rolling out and up; each shape lasts two frames."""
    if not 0 <= i < 2 * len(DUST):
        return {}
    return {(cx + way * x, SOLES + 1 + y): M('st_sand', 6.4 - .9 * (i // 2), .2) for x, y in DUST[i // 2] for way in (-1, 1)}


def frames(art):
    still = hall(art)
    tubes, halo = neon_parts(art)
    light = [(lamps(art), '#FFB060')]
    out = []
    for k in range(FRAMES):
        f = dict(still)
        people = {}
        if art:
            people.update(fiddler(k))
        shadows(f, k)
        for n in range(3):
            people.update(dancer(n, k))
        if k >= STOMP:
            people.update({q: p for cx in CENTRES for q, p in dust(k - STOMP, cx).items()})
        lay(f, people)
        c = sk.render(f, light, k)
        for q in c:
            if q in people and art is False:
                continue
            a, b = halo(*q, k)
            if q in people:
                a, b = a * .35, b * .35
            c[q] = mix(mix(c[q], PINK, round(24 * a) / 24 * .8), BLUE, round(16 * b) / 16 * .8)
        c.update({q: p for q, p in tubes(k).items() if q not in people})
        out.append(c)
    return out


KEEP = {INK}


def paint(v):
    sk.press(v, FITTED[v.art])


if __name__ == '__main__':
    FEET = check_feet()
    FITTED = sk.settle({art: frames(art) for art in (False, True)}, KEEP)
    _, problems, code = sk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=KEEP, skies={'the plank wall': WALL})
    for version in ('face', 'art'):
        sk.key_frames(SLUG, (0, 5, 8, 13, 19, KICK - 1, KICK + 3, STOMP + 1), version)
        sk.every_frame(SLUG, version)
    sk.panel_view(SLUG, (0, KICK + 3))
    sk.finish(problems + [f'a boot slides: {b}' for b in FEET], code)
