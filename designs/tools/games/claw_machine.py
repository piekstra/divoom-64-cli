"""claw-machine: Claw Machine, a claw machine of our own seen from the front through its
glass, in a dark arcade. A strip light under its top lights a heap of plush toys from
above: a round yellow chick, a blue whale, a green frog, a mint bear, a violet star and a
pink heart, all our own. The claw rides its rail over from the chute, lowers over the heap
and closes on the chick, and lifts it a little way off the heap; as it rises the chick slips
down out of the prongs and drops back onto the pile, squashing as it lands in its old place
and bouncing once. The claw closes on nothing, winds up, carries on empty to the chute and
opens over it out of habit, swinging to a stop where it started, and the chute's gold rim
dims once, softly. The bulbs up the cabinet's posts keep up their slow chase. The joystick
leans the way the claw goes, and the drop button lights while it goes down. On the face
the machine stands under the clock with the dark arcade above it; the art version shows
the whole machine, a row of toys deeper in its taller glass, under a lit sign: a neon claw
holding a heart in a ring of chasing bulbs."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import games_kit as gk  # noqa: E402
import paint_kit  # noqa: E402
from games_kit import M, C, N, mix, rgb, hexc, sprite, at, clip, outlined  # noqa: E402

SLUG = 'claw-machine'
FRAMES = 20
SPEED = 180
META = {"title": "Claw Machine", "category": "gadget",
        "description": "A claw machine in a dark arcade: the claw lowers over a heap of plush toys and grabs the "
                       "chick, which slips out of the claw and tumbles back onto the pile. "
                       "#clawmachine #arcade #pixelart"}

paint_kit.register_ramps({
    # the cabinet's laminate: candy pink
    'candy': ['#0E0410', '#1C0820', '#2E0C32', '#441248', '#5E1A60', '#7C247A', '#9C3294', '#BE46AE', '#DC64C6',
              '#F48ADC'],
    # the board behind the toys: deep blue-violet
    'backboard': ['#05050E', '#08081A', '#0C0C26', '#121334', '#1A1C46', '#24285A', '#30366E', '#404884', '#565E9C',
                  '#7078B4'],
})


# ---- where everything is

class Machine:
    """The machine's parts, by row and column. The art version's glass is taller: its sign sits on top."""

    def __init__(self, art):
        self.art = art
        self.x0, self.x1 = 1, 62              # the cabinet
        self.gx0, self.gx1 = 6, 57            # inside the glass
        self.top = 18 if art else 26          # the top beam's first row
        self.g0 = self.top + 2                # the first row inside the glass: the strip light
        self.rail = self.g0 + 1               # the gantry rail
        self.idle = self.rail + 2             # the claw's top row, wound up
        self.floor = 57                       # the last row inside the glass
        self.lip = 58                         # the deck's chrome lip
        self.lift = 6 if art else 0           # the art version's heap is a row of toys deeper
        self.chute = (46, 57, 47 - self.lift)  # its left wall, its right, and its rim's row
        self.home = 51                        # the carriage over the chute
        self.hero = (20, 43 - self.lift)      # the chick's top left in the heap
        self.grab = self.hero[0] + 5          # the carriage over the chick
        self.posts = ((1, 5), (58, 62))


# ---- the plush toys: our own, a sprite each, lit from above

def plush(rows, pal, ink):
    """A plush toy from strings, with a soft edge in its own darkest colour."""
    return outlined(sprite(rows, pal), ink)


CHICK_PAL = {'Y': '#FFF8C4', 'h': '#FFEE80', 'y': '#FFD430', 'o': '#F0A018', 'O': '#B86A10', 'k': '#2A1408',
             'b': '#FF7418', 'f': '#FF8A24'}
CHICK_INK = '#5A300A'
CHICK = plush(['...hY....',
               '..hYYyy..',
               '.hYyyyyyo',
               'hYykyykyo',
               'hyyybbyyo',
               'yyyybyyoo',
               '.yyyyyooO',
               '..ooooOO.',
               '..f...f..'], CHICK_PAL, CHICK_INK)
# held: its eyes shut, content
HELD = plush(['...hY....',
              '..hYYyy..',
              '.hYyyyyyo',
              'hkkyykkyo',
              'hyyybbyyo',
              'yyyybyyoo',
              '.yyyyyooO',
              '..ooooOO.',
              '..f...f..'], CHICK_PAL, CHICK_INK)
# slipping and falling: its eyes wide
STARTLED = plush(['...hY....',
                  '..hYYyy..',
                  '.hYkyykyo',
                  'hYykyykyo',
                  'hyyybbyyo',
                  'yyyybyyoo',
                  '.yyyyyooO',
                  '..ooooOO.',
                  '..f...f..'], CHICK_PAL, CHICK_INK)
# landing: a row shorter and a pixel wider each side, on the same feet
SQUASH = plush(['....hY.....',
                '..hhYYyyy..',
                '.hYyyyyyyyo',
                'hYyykyykyyo',
                'hyyyybbyyyo',
                '.yyyyyyyooO',
                '..oooooOOO.',
                '...f...f...'], CHICK_PAL, CHICK_INK)
WHALE = plush(['..........hb',
               '.hhhhh...hbB',
               'hhbbbbbb.bB.',
               'hbkbbbbbbbB.',
               'bbbbbbbbbBB.',
               'wwwwwwbbBB..',
               '.WWWWWBBd...'],
              {'h': '#B8ECFF', 'b': '#4CB8F4', 'B': '#2478D0', 'd': '#164A9C', 'w': '#F4FAFF', 'W': '#B4CCE4',
               'k': '#0A1C3C'}, '#0C2450')
FROG = plush(['.GG....gg.',
              'GGkg..gkgd',
              'GGgggggggd',
              'gggmmmmggd',
              'ggggggggdd',
              '.gllllggd.',
              '..d....d..'],
             {'G': '#C4F67A', 'g': '#5CC83C', 'd': '#2A8630', 'm': '#1A5424', 'k': '#10240C', 'l': '#E4F8A4'},
             '#0E3414')
BEAR = plush(['.hb....bd.',
              '.hbbbbbbd.',
              'hbbbbbbbbd',
              'hbkbbbbkbd',
              'hbbbmmbbbd',
              'hbbmkkmbbd',
              '.bbbmmbbd.',
              '..dbbbbd..'],
             {'h': '#C8FFEC', 'b': '#6ADCBC', 'd': '#34A48A', 'm': '#F0FFF8', 'k': '#0E2E28'}, '#0C3C34')
STAR = plush(['....h....',
              '...hss...',
              'hhhsssssd',
              '.hssssdd.',
              '..sssss..',
              '.ssd.dsd.',
              '.dd...dd.'],
             {'h': '#E8D4FF', 's': '#A86CF4', 'd': '#6C34C4'}, '#2C1060')
HEART = plush(['.hh...pp.',
               'hhpp.pppd',
               'hppppppdd',
               'pppppppdd',
               '.pppppdd.',
               '..ppddd..',
               '...pdd...'],
              {'h': '#FFC4E0', 'p': '#FF5AA4', 'd': '#CC2C7C'}, '#5C0C38')

# the heap, back to front: (toy, x and y of its top left with its edge, mirrored). A back row
# shows its faces over a front row; the chick sits on top in the middle, the claw's way down.
HEAP = ((HEART, 24, 46, False), (STAR, 31, 43, False), (BEAR, 6, 42, False), (HEART, 37, 46, True),
        (WHALE, 2, 49, True), (HEART, 14, 50, False), (FROG, 23, 50, False), (WHALE, 33, 49, False))
# the art version's deeper heap: the same, a row higher, over a front row of its own
HEAP_ART = ((STAR, 4, 51, True), (BEAR, 14, 50, True), (HEART, 25, 51, False), (FROG, 34, 50, True))


HOLLOW = '#0A0A22'


def heap(m):
    """The heap of toys under the chick, in the shade of those above it toward its foot."""
    out = {}
    for toy, x, y, flip in HEAP:
        out.update(at(toy, x, y - m.lift, flip))
    for toy, x, y, flip in HEAP_ART if m.art else ():
        out.update(at(toy, x, y, flip))
    out = {(x, y): mix(c, HOLLOW, 0.38 * max(0.0, min(1.0, (y - 49 + m.lift) / (8 + m.lift))) ** 1.2)
           for (x, y), c in out.items()}
    return clip(out, m.gx0, m.g0, m.chute[0] - 1, m.floor)


# ---- the glass: a soft glare in two bands across its upper left, over all that is behind it

GLARE = '#9AA8D8'


def glare(x, y):
    """How much glare the glass puts over (x, y): 0..1."""
    u = x + 0.8 * y
    return 0.16 * max(0.0, 1 - abs(u - 40) / 2.0) + 0.10 * max(0.0, 1 - abs(u - 45.5) / 1.0)


def add(c, t, a):
    """Colour c with a share a of colour t added on top, as a tint adds it."""
    if a <= 0:
        return c
    r0, r1 = rgb(c), rgb(t)
    return hexc([r0[i] + r1[i] * min(1.0, a) for i in range(3)])


def through(c, x, y):
    """A colour seen through the glass at (x, y)."""
    return add(c, GLARE, glare(x, y))


# ---- the claw

# w white, W light chrome, s chrome, S dark chrome, D the darkest; m the prong at the back
CLAW = {
    'open': ['.....SWS.....',
             '....SWwWS....',
             '....DsssD....',
             '...WW.m.sS...',
             '..W...m...S..',
             '.W....m....S.',
             'W.....m.....S',
             'W...........S',
             '.s.........S.'],
    'grip': ['.....SWS.....',
             '....SWwWS....',
             '....DsssD....',
             '..WW.....SS..',
             '.W.........S.',
             'W...........S',
             'W...........S',
             'W...........S',
             '.W.........S.',
             '..W.......S..',
             '...WW...Ss...'],   # the tip of the curl catches the light
    # the chick sliding out of it: the prongs' tips pushed apart, the chick's head still between them
    'loose': ['.....SWS.....',
              '....SWwWS....',
              '....DsssD....',
              '..WW.....SS..',
              '.W.........S.',
              'W...........S',
              'W...........S',
              'W...........S',
              'W...........S',
              '.W.........S.'],
    # closed on nothing: the prongs meet, the one at the back showing between them
    'shut': ['.....SWS.....',
             '....SWwWS....',
             '....DsssD....',
             '...WW.m.SS...',
             '..W...m...S..',
             '..W...m...S..',
             '...W..m..S...',
             '....WWsSS....'],
}
CHROME = {'w': '#FFFFFF', 'W': '#D4DEF4', 's': '#8E9AC0', 'S': '#56607E', 'D': '#2A3048', 'm': '#3A4260'}
CABLE = '#7A84A8'


def claw(state, x, y, back=False):
    """The claw in a state, its top middle at (x, y): its front, or (back) the prong behind what it holds."""
    rows = CLAW[state]
    w = len(rows[0])
    return {(x - w // 2 + i, y + j): CHROME[ch] for j, row in enumerate(rows) for i, ch in enumerate(row)
            if ch in CHROME and (ch == 'm') == back}


def carriage(x, rail):
    """The carriage on the rail, its middle at column x."""
    rows = ['.SWWWS.', 'SWsssWS', 'DSSSSSD']
    return {(x - 3 + i, rail - 1 + j): CHROME[ch] for j, row in enumerate(rows) for i, ch in enumerate(row)
            if ch in CHROME}


# ---- the story

DIM = {16: 0.3, 17: 0.6, 18: 0.6, 19: 0.3}   # the chute's rim dims once, softly, as nothing comes down it


def story(m):
    """frame: (carriage column, how far the claw swings left of it, how far down, the claw's state, the
    chick). It trails a pixel behind the carriage as it goes, and swings on a pixel when it stops. The
    chick: its sprite, and its top row below the claw's top or (on the heap) below its own place."""
    g, h = m.grab, m.home
    down = m.hero[1] - 2 - m.idle             # the claw's top row when its prongs are round the chick
    heap, held, squash = (CHICK, 'heap', 0), (HELD, 'claw', 2), (SQUASH, 'heap', 1)
    return {
        0: (h, 0, 0, 'open', heap),                         # over the chute, where it starts
        1: (h - 5, -1, 0, 'open', heap),                    # rides over to the heap, trailing
        2: (g + 11, -1, 0, 'open', heap),
        3: (g + 4, -1, 0, 'open', heap),
        4: (g, 1, 0, 'open', heap),                         # stops, and swings on a pixel
        5: (g, 1, 0, 'open', heap),
        6: (g, 0, down // 2, 'open', heap),                 # goes down
        7: (g, 0, down, 'open', heap),
        8: (g, 0, down, 'grip', held),                      # closes on the chick, and holds it a moment
        9: (g, 0, down, 'grip', held),
        10: (g, 0, down - 3, 'grip', held),                 # lifts it a little way off the heap
        11: (g, 0, down - 4, 'loose', (CHICK, 'claw', 3)),  # the chick slides down out of the prongs
        12: (g + 3, 1, 0, 'shut', (STARTLED, 'heap', -2)),  # the claw closes on nothing and sets off; it drops
        13: (g + 9, 1, 0, 'shut', squash),                  # lands squashed in its old place
        14: (g + 16, 1, 0, 'shut', squash),
        15: (h - 2, 1, 0, 'shut', (CHICK, 'heap', -1)),     # bounces once
        16: (h, -1, 0, 'open', heap),                       # opens over the chute out of habit, swings to a stop
        17: (h, -1, 0, 'open', heap),
        18: (h, 0, 0, 'open', heap),
        19: (h, 0, 0, 'open', heap),
    }


def line(a, b):
    """The pixels of a line from a to b."""
    (x0, y0), (x1, y1) = a, b
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    return {(int(round(x0 + (x1 - x0) * t / n)), int(round(y0 + (y1 - y0) * t / n))) for t in range(n + 1)}


ACRYLIC = '#2C8CB0'
CLEAR = 0.3          # how much of the acrylic's colour the chute's front adds
RIM, RIM_LOW = '#FFD23C', '#7A5614'     # the chute rim's gold, and the dull gold it dims toward


def joystick(k, m):
    """The joystick in front of the glass's foot, leaning the way the claw goes."""
    lean = -1 if 1 <= k <= 3 else 1 if 12 <= k <= 15 else 0
    x, y = 11, m.lip
    d = {(x + (lean > 0), y): '#8E9AC0', (x + lean, y - 1): '#C4CCE4'}
    bx = x + lean
    for (i, j), c in {(-1, -4): '#FF8C9C', (0, -4): '#FFE0E4', (1, -4): '#F4324A', (-1, -3): '#F4324A',
                      (0, -3): '#F4324A', (1, -3): '#B81838', (-1, -2): '#B81838', (0, -2): '#8A1230',
                      (1, -2): '#6A0C24'}.items():
        d[(bx + i, y + j)] = c
    return d


def action(v, m):
    """The carriage, the cable, the claw, the chick and the joystick: n frames."""
    st = story(m)
    hx, hy = m.hero
    out = []
    for k in range(FRAMES):
        cx, swing, down, state, (toy, on, dy, *dx) = st[k]
        x, y = cx - swing, m.idle + down
        # the chick, held below the claw's top or sitting (dropping, squashed, bouncing) on its place in the
        # heap; a wider pose is centred on the same middle
        left = (x - 5 if on == 'claw' else hx) - (max(i for i, _ in toy) - 9) // 2 + sum(dx)
        chick = at(toy, left, (y if on == 'claw' else hy) + dy)
        # the cable, the prong at the back, the chick, and the claw's front
        d = {p: CABLE for p in line((cx, m.rail + 2), (x, y - 1)) if p[1] < y}
        d.update(claw(state, x, y, back=True))
        d.update(chick)
        d.update(claw(state, x, y))
        d = {p: through(c, *p) for p, c in d.items() if m.gx0 <= p[0] <= m.gx1 and m.g0 <= p[1] <= m.floor}
        d.update(carriage(cx, m.rail))
        d.update(joystick(k, m))
        out.append(d)
    return out


# ---- the still picture

def backboard_print(x, y):
    """The board's print: little four-point stars in a lattice, a step lighter."""
    i, j = (x - 3) % 8, (y - 2) % 8
    star = (i, j) in ((0, 0), (1, 0), (7, 0), (0, 1), (0, 7))
    dot = ((x + 1) % 8, (y + 2) % 8) == (0, 0)
    return 0.9 if star else 0.5 if dot else 0.0


def cabinet(v, m):
    """The cabinet round the glass: chrome-edged pink posts and top beam, and the deck below."""
    (l0, l1), (r0, r1) = m.posts
    for y in range(m.top, N):
        for x in range(m.x0, m.x1 + 1):
            if m.gx0 <= x <= m.gx1 and m.g0 <= y <= m.floor:
                continue
            if (x, y) in ((m.x0, m.top), (m.x1, m.top)):
                continue
            if y == m.top:
                p = M('trim', 6.0, 1.0)
            elif y < m.g0:
                p = M('candy', 5.0, 1.0)
            elif y == m.lip:
                p = M('trim', 6.5, 1.0)
            elif y == m.lip + 4:
                p = M('trim', 3.5, 1.0)
            elif y > m.lip:
                p = M('candy', 4.6 - 0.5 * (y - m.lip) if y < m.lip + 4 else 2.4, 0.8)
            elif x in (m.x0, m.x1):
                p = M('trim', 3.0, 0.6)
            elif x in (l1, r0):
                p = M('trim', 5.0 if x == l1 else 4.0, 0.9)
            else:
                p = M('candy', 4.0 if x < 32 else 3.4, 0.8)
            gk.put(v, x, y, p)
    # the coin slots on the deck
    for x, y, c in ((30, 60, '#FF5038'), (30, 61, '#A01828'), (33, 60, '#FF5038'), (33, 61, '#A01828')):
        gk.put(v, x, y, C(c))


def inside(v, m):
    """Behind the glass: the backboard, the strip light and the rail, the chute and the heap."""
    for y in range(m.g0, m.floor + 1):
        for x in range(m.gx0, m.gx1 + 1):
            gk.put(v, x, y, M('backboard', 1.2 + backboard_print(x, y), 1.0))
    for x in range(m.gx0, m.gx1 + 1):
        gk.put(v, x, m.g0, C('#FFF0FA'))
        gk.put(v, x, m.rail, M('trim', 7.0, 1.0))
        gk.put(v, x, m.rail + 1, M('trim', 2.4, 1.0))
    # the chute: a clear box in the corner with a gold rim, and an arrow down on its front
    x0, x1, rim = m.chute
    for y in range(rim, m.floor + 1):
        for x in range(x0, x1 + 1):
            if y == rim:
                p = C(RIM)
            elif y == rim + 1:
                p = C('#A0600C')
            elif x == x0:
                p = C('#A8E8F8')
            elif x == x0 + 1:
                p = C('#3A6C8C')
            else:
                continue
            gk.put(v, x, y, p)
    for (x, y), c in heap(m).items():
        gk.put(v, x, y, C(through(c, x, y)))


ARROW = [(0, 0), (1, 0), (2, 0), (3, 0), (4, 0), (1, 1), (2, 1), (3, 1), (2, 2)]


def chute_lights(v, m):
    """The chute's arrow, slow to blink, dark as the claw comes home empty and opens; and its rim
    dimming once, softly, as nothing comes down it."""
    x0, x1, rim = m.chute
    on = gk.blink(FRAMES, 5, 5, start=0, speed_ms=SPEED)
    out = []
    for k in range(FRAMES):
        d = {(x0 + 4 + i, rim + 5 + j): '#FFE23C' if on[k] else '#6A4410' for i, j in ARROW}
        if k in DIM:
            for x in range(x0, x1 + 1):
                d[(x, rim)] = mix(RIM, RIM_LOW, DIM[k])
        out.append(d)
    return out


BUTTON = {(17, 59): '#A4F6FF', (18, 59): '#38E4FF', (19, 59): '#38E4FF', (16, 60): '#0C7C8C', (17, 60): '#20D4FA',
          (18, 60): '#20D4FA', (19, 60): '#20D4FA', (20, 60): '#0C7C8C'}
PRESSED = (4, 5, 6, 7)          # the drop button is lit while the claw goes down


def button():
    """The drop button on the deck: lit while the claw goes down, dim the rest of the time."""
    return [{(x, y): c if k in PRESSED else mix(c, '#0A1020', 0.55) for (x, y), c in BUTTON.items()}
            for k in range(FRAMES)]


def light(v, m):
    """The strip light down the backboard and the glass's light on the posts; the glass's glare, and
    the chute's acrylic over what is behind it."""
    cover = {}
    for y in range(m.g0 + 1, m.floor + 1):
        for x in range(m.gx0, m.gx1 + 1):
            cover[(x, y)] = max(0.0, 1 - (y - m.g0) / 24) ** 1.3
    gk.shine(v, cover, '#6050B0', steps=5.0, tint=0.25)
    (l0, l1), (r0, r1) = m.posts
    edge = {}
    for y in range(m.g0, m.lip + 4):
        for x in (l1 - 1, l1, r0, r0 + 1):
            edge[(x, y)] = 0.5 if x in (l1, r0) else 0.2
    gk.shine(v, edge, '#C060C0', steps=2.0, tint=0.2)
    x0, x1, rim = m.chute
    v.tints.append((lambda x, y, k: glare(x, y) if m.gx0 <= x <= m.gx1 and m.g0 <= y <= m.floor else 0, GLARE))
    v.tints.append((lambda x, y, k: CLEAR if x0 + 2 <= x <= x1 and rim + 2 <= y <= m.floor else 0, ACRYLIC))


def bulbs(v, m):
    """Bulbs up both posts in a slow chase, the same all through the loop."""
    pts = [(3, y) for y in range(m.g0 + 1, m.lip, 3)] + [(60, y) for y in range(m.g0 + 1, m.lip, 3)]
    return gk.bulbs(v, FRAMES, pts, colours=('m', 'y', 'c'), hold=2, of=2, dim=0.35)


# ---- the art version's sign

SIGN_CLAW = ['......c......',
             '......c......',
             '....ccccc....',
             '...c..c..c...',
             '..c...c...c..',
             '.c.........c.',
             '.c.mm...mm.c.',
             '..mmmm.mmmm..',
             '..mmmmmmmmm..',
             '...mmmmmmm...',
             '....mmmmm....',
             '.....mmm.....',
             '......m......']
SIGN_STAR = ['...y...', '...y...', 'yyyyyyy', '.yyyyy.', '..yyy..', '.yy.yy.', '.y...y.']


def sign(v, m):
    """The lit sign on top: chrome-edged, a ring of bulbs, and in neon a claw holding a heart
    between two stars. Returns its light layers."""
    for y in range(0, m.top):
        for x in range(m.x0, m.x1 + 1):
            corner = (x - m.x0 < 2 or m.x1 - x < 2) and y < 2
            if corner:
                continue
            edge = y == 0 or x in (m.x0, m.x1) or y == m.top - 1
            frame = not edge and (y in (1, m.top - 2) or x in (m.x0 + 1, m.x1 - 1))
            p = M('trim', 6.0 if y == 0 else 4.0, 1.0) if edge else M('candy', 5.0, 1.0) if frame \
                else M('plum', 1.4, 0.6)
            gk.put(v, x, y, p)
    pts = [(x, 2) for x in range(4, 60, 3)] + [(x, m.top - 3) for x in range(4, 60, 3)]
    ring = gk.bulbs(v, FRAMES, pts, colours=('y', 'm', 'c', 'w'), hold=1, of=4, lit=2, dim=0.3, halo=0.0)
    tubes = {(25 + i, 3 + j): ch for j, row in enumerate(SIGN_CLAW) for i, ch in enumerate(row) if ch != '.'}
    claw_n = gk.neon(v, FRAMES, [p for p, ch in tubes.items() if ch == 'c'], 'cyan', halo=0.3)
    heart_n = gk.neon(v, FRAMES, [p for p, ch in tubes.items() if ch == 'm'], 'magenta', halo=0.3,
                      hot={(28, 9), (29, 9)})
    stars = set()
    for sx in (10, 47):
        stars |= {(sx + i, 4 + j) for j, row in enumerate(SIGN_STAR) for i, ch in enumerate(row) if ch == 'y'}
    star_n = gk.neon(v, FRAMES, stars, 'amber', halo=0.3)
    return [('ring', ring), ('sign-claw', claw_n), ('sign-heart', heart_n), ('sign-stars', star_n)]


# ---- the picture

def glow_above(v, m):
    """The machine's pink light on the dark above its top, an even band that fades in a few rows."""
    for y in range(max(0, m.top - 5), m.top):
        a = 0.22 * ((y - m.top + 6) / 6) ** 2
        for x in range(N):
            p = v.back.get(x, y)
            v.back.put(x, y, C(mix(p[1], '#C040A0', a)))


def paint(v):
    m = Machine(v.art)
    gk.backdrop(v, [(0, '#05050C'), (26, '#0A0916'), (63, '#100C20')])
    glow_above(v, m)
    cabinet(v, m)
    inside(v, m)
    lights = sign(v, m) if v.art else []
    light(v, m)
    for name, frames in lights:
        v.anim(name, frames, role='light', lit=False)
    v.anim('bulbs', bulbs(v, m), role='light', lit=False)
    v.anim('chute', chute_lights(v, m), role='light', lit=False)
    v.anim('button', button(), role='light', lit=False)
    v.anim('action', action(v, m), lit=False)


if __name__ == '__main__':
    gk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
