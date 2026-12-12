"""gold-rush-street: Gold Rush Street, the seventh of Alaska. The main street of a small invented gold-rush town on a
long bright summer evening, the Fourth of July: wooden false fronts in faded teal, mustard, red and cream along a raised
boardwalk, red, white and blue swags on the balconies, and a steep green mountain streaked with snow at the street's
end. Shop signs show a picture only: a pan with gold in it, a boot, a loaf, a lantern.

The story, once a loop: the street lies quiet, and a prospector with his pan and a shopkeeper in an apron look up it. The
town band marches in from the left in held steps: a trombone in front, where its slide has room, then a cornet, a tuba
and the big drum, with a small dog trotting behind, out of step. They halt for a flourish: the horns lift, the
trombone slides out, the dog sits and howls along, and the drummer looks round at it. Then they march on and out, the
dog runs after them, and the street is quiet again as the loop joins. Smoke drifts from a stovepipe in the art version.

How it is drawn. Every line of the two rows of shops runs to one vanishing point, so a height is written as m, its
distance in rows from eye level at the panel's edge, and line_y() gives its row in any column. The band walks across the
street in front, level, so one drawing of each player serves everywhere. On the face the street lies lower, the roofs
stay under row 28, and the mountain rises at the right, beside the clock.

How it is kept calm. Everything changes on even frames only, so each pose lasts two frames or more."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alaska_kit as ak  # noqa: E402
from alaska_kit import N, mix, noise, tone, vnoise  # noqa: E402

SLUG = 'gold-rush-street'
META = {"title": "Gold Rush Street", "category": "nature",
        "description": "A small brass band marches through an old gold-rush town on the Fourth of July, and the dog behind "
                       "it howls along. #alaska #brassband #pixelart"}

ak.register_ramps({name: ak.make_ramp(keys) for name, keys in {
    'ak_street_teal': ['#163038', '#265A60', '#458C8A', '#82B8AC', '#D2E6D0'],
    'ak_street_mustard': ['#40241C', '#82501E', '#C48A30', '#E8BC5C', '#FFEBB0'],
    'ak_street_red': ['#381420', '#74302E', '#B45646', '#DC8C70', '#FCD0B0'],
    'ak_street_cream': ['#40384A', '#7C6C70', '#B8A690', '#E6D6B2', '#FFF8E0'],
    'ak_street_dirt': ['#3C2C34', '#6C5048', '#A07C5E', '#CCAA7E', '#F0D8A8'],
    'ak_street_green': ['#1C443C', '#356848', '#5E9050', '#98B45C', '#DCD88C']}.items()})

SKY = [(0, '#AED2E2'), (10, '#C4DEE0'), (20, '#DEE6D2'), (30, '#F4E6BC'), (42, '#FBDCA0'), (63, '#FBDCA0')]
RED, WHITE, BLUE = '#C8383C', '#FFF6E4', '#2E569C'
VX = 46                                 # the vanishing point's column
EYE = {True: 32, False: 37}             # and its row
WALL = {True: 19, False: 16}            # m of the walls' foot, of the boardwalk's edge, and of the street beside it
EDGE = {True: 25, False: 21}


def share(x):
    """How near a column of either row of shops is: 1 at the panel's edge, 0 at the vanishing point."""
    return (VX - x) / VX if x < VX else (x - VX) / (63 - VX)


def line_y(x, m, art):
    """The row at column x of a line to the vanishing point, m rows under eye level at the panel's edge."""
    return round(EYE[art] + m * share(x))


# ---- the shops: first and last column, paint, m of the roof, the shape of its top, floors, whether it has a balcony

SHOPS = {
    True: [(37, 41, 'cream', -25, 'flat', 1, False), (29, 36, 'red', -33, 'step', 2, False),
           (17, 28, 'mustard', -20, 'arch', 1, False), (0, 16, 'teal', -28, 'step', 2, True),
           (52, 56, 'mustard', -22, 'flat', 1, False), (57, 63, 'red', -25, 'step', 2, True)],
    False: [(38, 41, 'cream', -34, 'flat', 1, False), (31, 37, 'red', -24, 'flat', 1, False),
            (21, 30, 'cream', -14, 'flat', 1, False), (10, 20, 'mustard', -10, 'flat', 1, False),
            (0, 9, 'teal', -25, 'step', 2, True),
            (52, 56, 'mustard', -12, 'flat', 1, False), (57, 63, 'red', -15, 'flat', 1, True)]}


def swag(u, across):
    """How far a cloth swag hangs at u along a rail, 0..1, with `across` swags on it."""
    t = (u * across) % 1
    return 1 - (2 * t - 1) ** 2


def shop(f, art, x0, x1, paint, roof, top, floors, balcony):
    ramp, left = 'ak_street_' + paint, x0 < VX
    trim = {'cream': 'ak_street_teal', 'mustard': 'ak_street_red'}.get(paint, 'ak_street_cream')
    lit = 5.4 if left else 6.9                          # the right-hand row faces the low sun
    wide = x1 - x0

    def at(x, m):
        return line_y(x, m, art)
    for x in range(x0, x1 + 1):
        u = (x - x0) / wide
        mid = abs(u - 0.5)
        crown = at(x, roof)
        if top == 'step' and mid < 0.27:
            crown -= 2
        elif top == 'arch':
            crown -= round(3.2 * max(0.0, 1 - (mid / 0.42) ** 2) ** 0.5)
        foot = at(x, WALL[art])
        for y in range(crown, foot + 1):                # weatherboards, two rows each, a little uneven
            v = (y - EYE[art]) / max(0.2, share(x))
            board = int(v // 4.2)
            c = tone(ramp, lit + 0.9 * (noise(board, x0, 3) - 0.5) - 0.8 * (v % 4.2 < 1.1) - 0.6 * (y > at(x, 0)))
            f[(x, y)] = c
        edge = wide > 8 and x in (x0, x1)
        if edge:
            for y in range(crown + 1, foot + 1):
                f[(x, y)] = tone(trim, 6.6 if x == x0 else 4.6)
        f[(x, crown)] = tone(trim, 8.2)                 # the cornice and its shadow
        if wide > 5:
            f[(x, crown + 1)] = tone(trim, 7.3)
        f[(x, crown + 1 + (wide > 5))] = tone(ramp, lit - 2.6)
    if floors == 2 or art and wide > 9:
        up = (-21, -12) if floors == 2 and art else (-18, -10) if floors == 2 else (-13, -6)
        window(f, art, x0, x1, up, trim)
    front(f, art, x0, x1, trim, lit, ramp)
    for x in range(x0, x1 + 1):                         # the porch roof's edge, at eye level, and its shade
        y = at(x, -2)
        f[(x, y)] = tone(trim, 8.6)
        if wide > 5:
            f[(x, y + 1)] = tone(trim, 6.0)
        f[(x, y + 1 + (wide > 5))] = mix(f[(x, y + 1 + (wide > 5))], '#1E1830', 0.5)
    if balcony:
        for x in range(x0, x1 + 1):
            f[(x, at(x, -9))] = tone('ak_street_cream', 9.4)
            for y in range(at(x, -9) + 1, at(x, -2)):
                f[(x, y)] = tone(ramp, lit - 2.2)


def window(f, art, x0, x1, rows, trim):
    """Upper windows of two panes, one over the other: two on a wide front, one on a narrow one."""
    wide = x1 - x0
    for a, b in (((0.17, 0.4), (0.62, 0.86)) if wide > 8 else ((0.3, 0.7),)):
        xs = [x for x in range(x0, x1 + 1) if a <= (x - x0) / wide <= b]
        for x in xs:
            y0, y1 = line_y(x, rows[0], art), line_y(x, rows[1], art)
            for y in range(y0, y1 + 1):
                bar = y in (y0, y1) or y == (y0 + y1) // 2 and y1 - y0 > 5
                f[(x, y)] = tone(trim, 8.8) if bar else tone('ak_blue', 3.0 if y > (y0 + y1) / 2 else 6.2)


def front(f, art, x0, x1, trim, lit, ramp):
    """The ground floor: a dark door and a shop window with a warm lamp behind it."""
    wide = x1 - x0
    for x in range(x0 + 1, x1):
        u = (x - x0) / wide
        y0, foot = line_y(x, 3, art), line_y(x, WALL[art], art)
        if 0.10 <= u <= 0.33:
            for y in range(y0, foot + 1):
                f[(x, y)] = tone('ak_wood', 1.6 + 1.6 * (y < y0 + 2))
        elif 0.45 <= u <= 0.88:
            sill = round(y0 + (foot - y0) * 0.66)
            for y in range(y0, sill + 1):
                f[(x, y)] = tone(trim, 8.0) if y in (sill, y0) else mix('#FFD070', '#B86A30', (y - y0) / max(1, sill - y0))


# ---- the signs, each hung from a bracket on one side, facing down the street. A picture only

SIGN = {'k': '#5A3830', 'b': '#3C2830', 'W': '#FFF0D0', 'g': '#FFC020', 'r': '#8C4428', 'R': '#D48440', 'm': '#9C5428',
        'L': '#FFD84C', 'S': '#56647C', 's': '#8C9CB0'}
PAN = ["bbbbbbbb...",
       "..b.....b..",
       "kkkkkkkkkkk",
       "kWWsssssWWk",
       "kWsSSSSSsWk",
       "kWsSSgSgsWk",
       "kWsgSggSsWk",
       "kWWsssssWWk",
       "kkkkkkkkkkk"]
BOOT = ["bbbbbbb..",
        "..b...b..",
        "kkkkkkkkk",
        "kWrrWWWWk",
        "kWrrWWWWk",
        "kWrrrWWWk",
        "kWrrrrrWk",
        "kWbbWbbWk",
        "kkkkkkkkk"]
LOAF = ["...bbbbbb",
        "..b....b.",
        "kkkkkkkkk",
        "kWWRRRWWk",
        "kWRRmRRWk",
        "kWRmRRRWk",
        "kWRRRRRWk",
        "kkkkkkkkk"]
LANTERN = ["bbbbb..",
           "kkkkkkk",
           "kWWbWWk",
           "kWbWbWk",
           "kWbbbWk",
           "kWLRLWk",
           "kWLRLWk",
           "kbbbbbk",
           "kkkkkkk"]
SIGNS = {True: [(LANTERN, 34, 21), (BOOT, 24, 17), (PAN, 8, 11), (LOAF, 52, 15)],
         False: [(LANTERN, 31, 29), (BOOT, 21, 29), (PAN, 8, 28), (LOAF, 52, 28)]}


TUB = {'f': tone('ak_fireweed', 6.5), 'F': tone('ak_fireweed', 8.6), 'l': tone('ak_grass', 4.4), 'O': tone('ak_wood', 7.4),
       'o': tone('ak_wood', 5.0), 'i': tone('ak_wood', 2.0)}
FLOWERS = ["..F.f..",
           ".fFlFf.",
           ".lfflF.",
           ".llfll.",
           ".iiiii.",
           ".OOooo.",
           ".iiiii.",
           ".OOooo.",
           ".iiiii."]


# ---- what stands still

def mountain(summits, base, seed=4, slope=1.2):
    """A steep coast mountain: rock and snow at the top, snow lying on down the gullies, green below."""
    out = {}

    def crest(s, x):
        return s[1] + abs(x - s[0]) * slope + 2.0 * (vnoise(x, s[0], 2.2, seed) - 0.4) * (x != s[0])
    for x in range(N):
        own = min(summits, key=lambda s: crest(s, x))
        top = max(0, round(crest(own, x)) + (x == own[0]))
        for y in range(top, base + 1):
            down = y - own[1]
            ridge = own[0] + (vnoise(down, own[0], 3.0, seed + 3) - 0.4) * min(6.0, 0.7 * down)
            lit = x <= ridge
            run = x + 0.75 * down * (1 if lit else -1)          # gullies run away from the ridge
            rib = vnoise(run, y * 0.25, 2.1, seed + 5)
            streak = vnoise(run, y * 0.22, (1.9, 2.0), seed + 9)
            green = ak.ease((down - 7 + 7 * (rib - 0.5)) / 5)
            if streak > 0.16 + 0.034 * down:
                c = tone('ak_snow_sun', 7.6 + 3.2 * rib) if lit else tone('ak_snow_shade', 5.4 + 3.6 * rib)
            elif green > 0.5:
                c = tone('ak_street_green', (5.4 if lit else 2.4) + 2.6 * rib)
            else:
                c = tone('ak_far', (5.0 if lit else 1.8) + 2.0 * rib)
            out[(x, y)] = ak.hazed(c, 0.06 + 0.3 * max(0, down) / max(1, base - own[1]), '#E8E4C4')
    return out


def street(f, art):
    """Packed earth with wheel ruts running to the vanishing point, the left side in the shops' long shade."""
    eye = EYE[art]
    for y in range(eye + 2, N):
        for x in range(N):
            d = y - eye
            run = (x - VX) / d                          # the same all along one line to the vanishing point
            c = 6.8 + 1.0 * (vnoise(run * 9, 1, 1.5, 7) - 0.5) + 0.8 * (vnoise(x, y, (9, 2.2), 5) - 0.5)
            if any(abs(run - r) < 0.055 + 0.25 / d for r in (-0.62, -0.3, 0.12)):
                c -= 1.1
            shade = run + 0.1 * (vnoise(y, 2, 5, 3) - 0.5) < -1.02
            f[(x, y)] = tone('ak_street_dirt', c - 1.5 * shade)


def walk(f, art):
    """The raised boardwalk on each side: planks across it, and the dark front edge."""
    for x in range(N):
        if 42 < x < 52:
            continue
        a, b = line_y(x, WALL[art], art), line_y(x, EDGE[art], art)
        for y in range(a, b + 1):
            plank = (x if x < VX else x + 1) % 3 == 0 and share(x) > 0.3
            f[(x, y)] = tone('ak_wood', (7.4 if x > VX else 6.4) - 1.2 * plank - 1.4 * (y == a) + 1.0 * (y == b))
        for j in range(1, 1 + max(1, round(2.6 * share(x)))):
            if b + j < N:
                f[(x, b + j)] = tone('ak_wood', 2.4 - 0.8 * (x % 6 == 0))


def behind(art):
    f, eye = ak.ground(SKY), EYE[art]
    if art:
        ak.lay(f, mountain([(40, 3), (57, 14)], eye + 2))
    else:
        ak.lay(f, mountain([(60, 9)], eye + 2, slope=1.35))
    ak.lay(f, ak.spruces(36, 54, eye + 2, 3, 6, gap=2, seed=5, far=0.16, haze='#A8BCA0', tones=(1.8, 5), floor=2))
    street(f, art)
    walk(f, art)
    for s in SHOPS[art]:
        shop(f, art, *s)
    if art:
        ak.lay(f, ak.rect(PIPE[0], PIPE[1], PIPE[0] + 1, PIPE[1] + 4, lambda x, y: '#5C4C50' if x == PIPE[0] else '#34283A'))
    for rows, x, y in SIGNS[art]:
        ak.lay(f, ak.sprite(rows, SIGN, x, y))
    ak.lay(f, ak.sprite(FLOWERS, TUB, 15, line_y(18, EDGE[art], art) - 8))         # half a barrel of fireweed
    return f


# ---- the bunting, a swag at a time: a breath of wind lifts each a row, later along the rail

def bunting(f, k, art):
    for x0, x1, across in ((0, 16, 2), (57, 63, 1)) if art else ((0, 9, 1), (57, 63, 1)):
        for x in range(x0, x1 + 1):
            u = (x - x0 + 0.5) / (x1 - x0 + 1)
            t = int(u * across)
            blown = 14 + 4 * t <= k < 18 + 4 * t or 36 + 2 * t <= k < 40 + 2 * t
            hang = round((2.6 + 5.4 * swag(u, across) ** 0.8) * (0.55 + 0.45 * share(x))) - blown
            hem = 2 if hang > 4 else 1
            for j in range(hang):                       # blue along the hem, then white, and a fan of red
                f[(x, line_y(x, -9, art) + 1 + j)] = BLUE if j >= hang - hem else WHITE if j >= hang - hem - 2 else RED


# ---- smoke from the mustard shop's stove, in the art version: no pixel of it thickens twice in under 3 seconds

PIPE = (20, 14)


def smoke(f, k):
    for y in range(0, PIPE[1]):
        up = PIPE[1] - y
        mid = PIPE[0] + 0.5 + 0.055 * up ** 2 * 0.9
        wide = 0.9 + 0.17 * up
        for x in range(N):
            a = max(0.0, 1 - ((x - mid) / wide) ** 2)
            puff = 0.62 + 0.38 * math.sin(2 * math.pi * (up / 9 - 3 * k / ak.FRAMES + 0.1 * vnoise(x, y, 3, 2)))
            if a > 0:
                f[(x, y)] = mix(f[(x, y)], '#F6F2EA', 0.85 * a ** 0.6 * puff * (1 - up / (PIPE[1] + 3)))


# ---- the people. h hair, S skin, s its shade, e eye, B jacket, b its shade, J its light, C cap, c its brim, T trousers,
#      t their shade, k boots; g brass, G its light, d its shade; D drumskin, r its hoop

COAT = {'B': '#3462A8', 'b': '#22407A', 'J': '#5C8CCC', 'C': '#3462A8', 'c': '#1C2C54', 'T': '#8C7C78', 't': '#64565C',
        'k': '#2C2028', 'e': '#1C1420', 'g': '#F0AC28', 'G': '#FFE890', 'd': '#A8641C', 'D': '#FFF4DC', 'q': '#DCCCB0',
        'r': '#B43C38', 'm': '#7C3028', 'w': '#FFF8EC', 'a': '#F8F0E0', 'n': '#D0C8C4', 'p': '#6C4C34', 'P': '#4A3428',
        'H': '#D09450', 'U': '#78583A', 'i': '#A8B0BC', 'I': '#6C7484', 'v': '#A04C3C', 'V': '#783430', 'z': '#5C8470'}
LIGHT = {'S': '#F6C49C', 's': '#D8946C'}
TAN = {'S': '#D89864', 's': '#AC6C44'}
BROWN = {'S': '#9C6040', 's': '#74422E'}

HEAD = [".JCCC..",
        "JCCCCC.",
        "hcccccc",
        "hSSSSS.",
        "hSeSeS.",
        "hSSSSS.",
        ".sSSS.."]
BUST = [".JBBB..",
        "JBBBBb.",
        "JBBBBb.",
        "JBBBBb.",
        ".BBBb.."]
LEGS = {'stand': [".TTtt..",
                  ".TTtt..",
                  ".TT.tt.",
                  ".TT.tt.",
                  ".kk.kk."],
        'a': [".TTTt..",
              ".TTTtt.",
              "tt..TT.",
              "tt...TT",
              "kk...kk"],
        'b': [".TTtt..",
              ".TTTt..",
              "..TTt..",
              "..TTt..",
              "..kkk.."]}
SKIRT = {'stand': [".TTTt..",
                   ".TTTtt.",
                   ".TTTtt.",
                   "TTTTttt",
                   ".kk.kk."],
         'a': [".TTTt..",
               ".TTTtt.",
               "TTTTttt",
               "TTTTttt",
               "kk...kk"],
         'b': [".TTTt..",
               ".TTTtt.",
               ".TTTtt.",
               "TTTTttt",
               "..kkk.."]}
PEOPLE = {'trombone': (TAN | {'h': '#3C2820'}, LEGS), 'cornet': (BROWN | {'h': '#281C20'}, SKIRT),
          'tuba': (LIGHT | {'h': '#D4CCC4'}, LEGS), 'drum': (LIGHT | {'h': '#B8582C'}, LEGS)}

# the brass, level; raised() lifts it. Places count from a figure's top left
BELL = ["....dG",
        "...dgG",
        "ggggGG",
        "...dgG",
        "....dG"]
SLIDE = {False: ["gggggggg",
                 "SBxxxxxg",
                 "Bggggggg"],
         True: ["gggggggggggg",
                "BBBSBxxxxxxg",
                ".ggggggggggg"]}
CORNET = ["....dG",
          "ggggGG",
          "gBSgdG",
          ".B...."]
TUBA = ["......GGGGGG.",
        ".....GddddddG",
        "......gGGGgd.",
        ".......gGgd..",
        "........Gg...",
        "........Gg...",
        "........Gg...",
        "........Gg...",
        "........Gg...",
        "........Gg...",
        "......ggGg...",
        "....ggg.Ggg..",
        "...gGGgggGGg.",
        "..BgG.dgd.Gg.",
        "..BSS.gGg.Gg.",
        "...gG.dgd.Gd.",
        "...dgggggggd.",
        "....ddddddd.."]
DOG = {'a': ["........PP..",
             "P......PHHH.",
             "PH.....PHeHk",
             ".HHHHHHPHww.",
             ".HHHHHHHww..",
             ".HHwwwwHH...",
             "HH.......HH.",
             "U.........U."],
       'b': ["........PP..",
             ".P.....PHHH.",
             "PH.....PHeHk",
             ".HHHHHHPHww.",
             ".HHHHHHHww..",
             ".HHwwwwHH...",
             "..HU..UH....",
             "...H..H....."],
       'sit': ["......PP..",
               ".....PHHH.",
               ".....PHeHk",
               "....HPHww.",
               "...HHHww..",
               "..HHHHww..",
               "P.HHHHHH..",
               "PPHHUwHw.."],
       'howl': ["........kw",
                ".......www",
                "......Hwwm",
                "...HHeHHm.",
                "..PPHHHw..",
                "..PPHHww..",
                "...HHHww..",
                "..HHHHww..",
                "P.HHHHHH..",
                "PPHHUwHw.."]}
PROSPECTOR = ["...ppp....",
              "..ppppp...",
              ".PPPPPPP..",
              "..SSSSS...",
              "..SeSeS...",
              "..nnsnn...",
              "PP.nnnv...",
              "PPvvvvvii.",
              "PPvvvvSIIi",
              "PPVvvvViii",
              "..TTtt....",
              "..T..t....",
              "..k..k...."]
KEEPER = ["..hhh...",
          ".hhhhh..",
          ".SSSSh..",
          ".eSeSh..",
          ".SSSSs..",
          "..SSs...",
          ".zazaz..",
          "zzazazz.",
          "zaaaaaz.",
          "SaaaaaS.",
          ".aaaan..",
          ".aaaan..",
          ".k..k..."]
WAVING = {'down': [], 'up': [(7, 6, 'v'), (8, 5, 'v'), (9, 4, 'S'), (9, 3, 'S')],
          'out': [(7, 6, 'v'), (8, 5, 'v'), (9, 5, 'v'), (10, 4, 'S'), (11, 4, 'S')]}

# ---- the story in poses of two frames. Enter, halt, flourish, march off

STEP = 8
COME, HALT, GO, CLEAR = 2, 9, 15, 22                    # the poses at which each part begins
PLACES = [('tuba', 23), ('cornet', 35), ('trombone', 46), ('drum', 10)]
FEET = 61
DOG_WAY = [(7, 'b', -10), (8, 'a', -4), (9, 'b', 0), (10, 'sit', 0), (12, 'howl', 0), (14, 'sit', 0), (16, 'b', 3),
           (17, 'a', 11), (18, 'b', 20), (19, 'a', 29), (20, 'b', 38), (21, 'a', 48), (22, 'b', 58), (23, None, 0)]


def raised(rows, x, y, rise):
    """An instrument's pixels with its far end lifted by `rise` rows, a column at a time."""
    wide = max(len(r) for r in rows) - 1
    return {(x + i, y + j - round(i * rise / wide)): ch for j, r in enumerate(rows) for i, ch in enumerate(r) if ch != '.'}


def player(kind, p):
    """One player's characters, {(x, y): character}, from the top left of the head, in pose p."""
    playing, march = HALT < p < GO - 1, not HALT <= p < GO
    legs = PEOPLE[kind][1][('a', 'b')[p % 2] if march else 'stand']
    dip = march and p % 2 == 0
    px = {}

    def put(rows, x, y, flip=False):
        chars = ak.sprite(rows, {ch: ch for r in rows for ch in r if ch != '.'})
        px.update(ak.moved(ak.mirror(chars, len(rows[0])) if flip else chars, x, y))
    put(legs, 0, 12)
    put(BUST, 0, 7 + dip)
    put(HEAD, -1 if kind == 'drum' and p in (12, 13) else 0, dip, flip=kind == 'drum' and p in (12, 13))
    rise = 3 if playing else 0
    if kind == 'trombone':
        out = p in (11, 12, 13)
        px.update(raised(SLIDE[out], 5, 5 + dip, rise + out))
        px.update(raised(BELL, 6, dip - 1, rise - 1 if rise else 0))
    elif kind == 'cornet':
        px.update(raised(CORNET, 6, 4 + dip, 2 if playing else 0))
    elif kind == 'tuba':
        put(TUBA, 0, -5 + dip - playing)
    else:
        for x, y in ak.disc(8, 11, 10):
            far = (x - 8.5) ** 2 + (y - 11.5) ** 2
            px[(x, y + dip)] = 'r' if far > 15.5 else 'q' if x + y > 22 else 'D'
        if p % 2:                                       # the beater on the skin, or drawn back
            arm = [(2, 8, 'J'), (2, 9, 'B'), (3, 9, 'B'), (4, 9, 'S'), (5, 9, 'U'), (6, 10, 'U'), (7, 10, 'n'), (8, 10, 'I'),
                   (7, 11, 'I'), (8, 11, 'I')]
        else:
            arm = [(2, 8, 'J'), (3, 8, 'B'), (4, 8, 'B'), (5, 7, 'S'), (6, 6, 'H'), (7, 5, 'H'), (8, 4, 'a'), (9, 4, 'q'),
                   (8, 3, 'w'), (9, 3, 'a')]
        px.update({(x, y + dip): ch for x, y, ch in arm})
    return px


def put_figure(f, worth, chars, colours, x, y):
    """Lay characters on the frame with a thin dark edge, and tell calm() which are the eyes and the head."""
    px = {(x + i, y + j): ch for (i, j), ch in chars.items()}
    clear = {p for p, ch in px.items() if ch == 'x'}        # the street seen through a trombone's slide
    ak.lay(f, {p: c for p, c in ak.outlined({p: colours.get(ch) for p, ch in px.items()}).items() if p not in clear})
    for p, ch in px.items():
        if p in f:
            worth[p] = ak.EYES if ch == 'e' else ak.HEAD


def people(f, worth, k, art):
    p = k // 2
    left, right = (52, 47) if art else (54, 48)
    look = WAVING['down' if not 4 <= p < 20 else 'up' if p // 2 % 2 else 'out']
    man = ak.sprite(PROSPECTOR, {ch: ch for r in PROSPECTOR for ch in r if ch != '.'})
    man.update({(i, j): ch for i, j, ch in look})
    put_figure(f, worth, man, COAT | TAN, 0, left - 12)
    keeper = ak.sprite(KEEPER, {ch: ch for r in KEEPER for ch in r if ch != '.'})
    if 6 <= p < 22:
        del keeper[(0, 9)], keeper[(0, 8)]
        keeper.update({(-1, 6): 'z', (-2, 5): 'z', (-2, 4): 'S'} if p // 2 % 2 else
                      {(-1, 7): 'z', (-2, 7): 'z', (-3, 6): 'S'})
    put_figure(f, worth, keeper, COAT | LIGHT | {'h': '#5C3424'}, 56, right - 11)

    _, pose, x = ([(0, None, 0)] + [d for d in DOG_WAY if d[0] <= p])[-1]
    if pose:
        dog = DOG[pose]
        put_figure(f, worth, ak.sprite(dog, {ch: ch for r in dog for ch in r if ch != '.'}), COAT, x, FEET + 1 - len(dog))
    if COME <= p < CLEAR:
        go = (p - HALT) * STEP if p < HALT else max(0, p - GO + 1) * STEP
        for kind, x in PLACES:
            put_figure(f, worth, player(kind, p), COAT | PEOPLE[kind][0], x + go, FEET - 16)


_STILL = {}


def frame(k, art):
    if art not in _STILL:
        _STILL[art] = behind(art)
    f, worth, pose = dict(_STILL[art]), {}, ak.even(k)
    bunting(f, pose, art)
    if art:
        smoke(f, pose)
    people(f, worth, pose, art)
    return f, worth


KEYS = [0, 8, 14, 20, 24, 28, 34, 42]

if __name__ == '__main__':
    problems, code = ak.build(SLUG, frame, META, text='dark')
    ak.review(SLUG, KEYS)
    ak.finish(problems, code)
