"""gem-match: Gem Match, a gem puzzle of our own, played on a beach. A painted wooden tray lies in pale sand at the
water's edge; in its dark rounded cells lie large cut gems of five kinds, each with a shape of its own as well as a
colour: a round ruby, a square emerald with clipped corners, a long sapphire hexagon, a golden drop and a violet
triangle. A small hermit crab sits on the tray's rim and watches.

The story, once a loop: a gem glints; two neighbours light up and change places, so that three drops lie side by
side; they glow, swell by a pixel and fall apart into a few slow sparkles. The gems above slide down, new ones come
in under the tray's rim, and the fall has put three emeralds in a column, which go the same way: the combo. The crab
lifts one claw for the first and both for the second.

The board is a table (BOARD), and the game is played on it by rule: lines() finds the threes, fall() drops the gems.
played() checks that the swap makes one three and no more, that the fall makes one more, and that after the second
refill the board is the one it began with, so the loop joins without a trick. The face shows the table's top three
rows, the art version all five.

Comfort: whatever moves or bursts changes on even frames only, so each pose lasts two frames."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import games_kit as gk  # noqa: E402
from games_kit import C, N, mix, sprite, at, near_calm, outlined, stops_colour, text  # noqa: E402

SLUG = 'gem-match'
FRAMES = 48
SPEED = 200
META = {"title": "Gem Match", "category": "creative",
        "description": "Three golden drops line up in a tray of cut gems on the beach and set off a combo, while a "
                       "little hermit crab cheers. #puzzle #gems #pixelart"}

INK = '#1C2444'
TEXT = ('#0A1840', '#5C0A38')                     # the series' daytime pair: the clock navy, the date plum

# ---- the gems: 9 x 9, cut in facets lit from the upper left. a light, b body, c shade, d deep, w the highlight

SHAPE = {
    'R': ['..aaabb..',                            # a round ruby
          '.aabbbbc.',
          'aabaaabcc',
          'abawwabcc',
          'abawaabcc',
          'bbaaaaccd',
          'bbbccccdd',
          '.bccccdd.',
          '..ccddd..'],
    'E': ['.aaaaaab.',                            # a square emerald, its corners clipped, cut in steps
          'aabbbbbcc',
          'abwwaaacc',
          'abwaaaacc',
          'abaaaaacc',
          'abaaaaacc',
          'abaaaaacc',
          'accccccdd',
          '.ccddddd.'],
    'S': ['...ab....',                            # a long sapphire hexagon
          '..aabb...',
          '.aaabbc..',
          '.awwabc..',
          '.awaabc..',
          '.aaaabc..',
          '.aaabbc..',
          '..bbcc...',
          '...cd....'],
    'D': ['....a....',                            # a golden drop
          '....b....',
          '...aab...',
          '..aabbc..',
          '..awbbc..',
          '.aawbbcc.',
          '.aaabbcc.',
          '.abbbccd.',
          '..bccdd..'],
    'V': ['aaaaaaabb',                            # a violet triangle, point down
          'awwbbbbcc',
          '.awbbbcc.',
          '.aabbbcc.',
          '..abbbc..',
          '..abbcc..',
          '...bbc...',
          '...bcd...',
          '....c....'],
}
TONES = {
    'R': ('#FF8C94', '#F02C48', '#B41440', '#780C34'),
    'E': ('#6CE898', '#1CBC64', '#0C8454', '#085440'),
    'S': ('#8CD0FF', '#2C84F8', '#1C50CC', '#142C8C'),
    'D': ('#FFE88C', '#FFB81C', '#E07C10', '#A04C10'),
    'V': ('#DCA8FF', '#A050F0', '#6C2CC0', '#441880'),
}
WHITE = '#FFFFFF'
GEM = {g: sprite(SHAPE[g], {**dict(zip('abcd', TONES[g])), 'w': WHITE}) for g in SHAPE}

# ---- the board as a table, and the game's rule

BOARD = ['SDDESV',
         'RDRDES',
         'EVSERV',
         'RSVDVR',
         'VEDRSE']
SWAP = ((0, 2), (1, 2))                           # (row, column) of the two that change places
REFILL = ({1: 'D', 2: 'D', 3: 'E'}, {3: 'EDE'})   # what comes in, a column each, from the top down
COLS = 6


def lines(b):
    """The cells of every line of three or more alike."""
    out = set()
    for r in range(len(b)):
        for c in range(COLS):
            for dr, dc in ((0, 1), (1, 0)):
                cells = [(r + dr * i, c + dc * i) for i in range(3)]
                if all(y < len(b) and x < COLS for y, x in cells) and len({b[y][x] for y, x in cells}) == 1:
                    out |= set(cells)
    return out


def fall(b, gone, new):
    """The board once the gone cells are filled from above, and who came how far: [(gem, from row, to row, column)]."""
    out, moves = [list(r) for r in b], []
    for c in range(COLS):
        stay = [(b[r][c], r) for r in range(len(b)) if (r, c) not in gone]
        short = len(b) - len(stay)
        assert len(new.get(c, '')) == short, (c, short)
        col = [(g, i - short) for i, g in enumerate(new.get(c, ''))] + stay
        for r, (g, was) in enumerate(col):
            out[r][c] = g
            if was != r:
                moves.append((g, was, r, c))
    return out, moves


def played(rows):
    """The whole game on the table's first `rows` rows: the boards, the threes and the falls, checked."""
    start = [list(r) for r in BOARD[:rows]]
    assert not lines(start), 'the board has a line of three before the swap'
    (r0, c0), (r1, c1) = SWAP
    assert abs(r0 - r1) + abs(c0 - c1) == 1, 'the two that swap are not neighbours'
    after = [r[:] for r in start]
    after[r0][c0], after[r1][c1] = after[r1][c1], after[r0][c0]
    first = lines(after)
    assert len(first) == 3, 'the swap must make one line of three'
    second_board, falls1 = fall(after, first, REFILL[0])
    second = lines(second_board)
    assert len(second) == 3, 'the fall must make one line of three'
    end, falls2 = fall(second_board, second, REFILL[1])
    assert end == start, 'the loop does not join: the last board is not the first'
    return start, after, first, falls1, second_board, second, falls2


# ---- when things happen, in ticks of two frames

GLINT = 1                                         # three ticks: the light slides over a gem
PICK = 4                                          # the two light up
MOVE = 5                                          # two ticks on the way, home at the third
LINE = (7, 14)                                    # the three lie in line: 7 and 14 still, then the glow
TICKS = FRAMES // 2
# after LINE, a tick each: the glow; a pixel larger; in pieces; the last glints; two of the fall; home at the seventh
SLIDE = (3, 7, 10)
DEEP = (7, 17, 30)
GLINTING = (2, 0)                                 # the emerald that glints, and it never moves


# ---- the beach and the tray

SAND = [(0, '#F8E8BC'), (40, '#F2DAA4'), (63, '#E8C88C')]
WET = '#E6CC98'
SEA = ['#58C8D0', '#7CD8D8', '#A8E8E0']
FOAM = '#FFFFFF'
CELL, GAP, LIT = '#2C3460', '#222850', '#5468A4'
WOOD = ['#8CE8DC', '#34B8B4', '#1C8890', '#125C70']      # the rim's paint: its lit edge, top, side and foot


class Tray:
    """Where the board lies: its rows, its top left cell, and the rows its rim fills."""

    def __init__(self, art):
        self.art = art
        self.rows = 5 if art else 3
        self.x, self.y = 2, 13 if art else 30
        self.bottom = self.y + 10 * self.rows - 2         # the last row of cells
        self.cells = {(x, y) for x in range(self.x, self.x + 59) for y in range(self.y, self.bottom + 1)}

    def at(self, r, c):
        return self.x + 10 * c, self.y + 10 * r


def shore(x):
    """The row the foam's lower edge is on at column x."""
    return 1.4 + 0.9 * math.sin(x * 0.17 + 0.6) + 0.5 * math.sin(x * 0.41 + 2)


def beach(t):
    d = {}
    for y in range(N):
        for x in range(N):
            c = stops_colour(SAND, y)
            s = shore(x)
            if y < s - 0.5:
                c = SEA[1]
            elif y < s + 0.5:
                c = FOAM
            elif y < s + 1.5:
                c = WET
            d[(x, y)] = c
    top, foot = t.y - 2, min(N - 1, t.bottom + (2 if t.art else 3))
    for y in range(top, foot + 1):                # the rim
        for x in range(0, 63):
            if (x, y) in t.cells:
                continue
            if y == top:
                c = WOOD[0]
            elif y > t.bottom:
                c = (WOOD[1], WOOD[2], WOOD[3])[min(2, y - t.bottom - 1)]
            elif y == t.y - 1:
                c = WOOD[1]
            else:
                c = WOOD[0] if x == 0 else WOOD[1] if x in (1, 61) else WOOD[2]
            d[(x, y)] = c
    for x, y in ((0, top), (62, top), (0, foot), (62, foot)):
        d[(x, y)] = stops_colour(SAND, y)
    for y in range(top + 2, N):                   # its shadow on the sand
        for x in range(N):
            if (x == 63 or y > foot) and x > 0:
                d[(x, y)] = '#B89468'
    return d


def cells(d, t, lit=()):
    for p in t.cells:
        d[p] = GAP
    for r in range(t.rows):
        for c in range(COLS):
            x, y = t.at(r, c)
            for j in range(9):
                for i in range(9):
                    if (i in (0, 8)) + (j in (0, 8)) < 2:
                        d[(x + i, y + j)] = LIT if (r, c) in lit else CELL


SCALLOP = ['..ababa..',
           '.abababa.',
           'ababababc',
           'ababababc',
           '.bababac.',
           '..ababc..',
           '...ccc...',
           '..abbbc..']
SCALLOP_PAL = {'a': '#FFD8CC', 'b': '#F8948C', 'c': '#C45C68'}

# ---- the hermit crab, seen from the front: a striped shell, two eyes, and two claws, down or up

SMALL = ['....kkk..',
         '...kabbk.',
         '..kaccdk.',
         '.kaabbbk.',
         '.oWKoWKr.',
         '.oWKoWKr.',
         '.mooomrr.',
         '..mmmrr..',
         '..o.o.r..']
BIG = ['.......kkkk....',
       '.....kkabbbk...',
       '....kaaccddbk..',
       '...kaaccdddbk..',
       '..kaaabbbbbbbk.',
       '..kcccccddddddk',
       '..koWKoooWKrk..',
       '..koWKoooWKrk..',
       '..kooooooorrk..',
       '..komooomorrk..',
       '..koommmoorrk..',
       '...kok.kok.k...']
# a claw for each size, left, and where its top left is, from the crab's: down, then up
PINCER = ['kk.kk', 'kOkok', 'kOook', '.kok.']
CLAWS = {False: ((['O.', 'Oo', 'oo'], 0, 5), (['o.o', 'oor', 'oor', '.r.', 'o..', 'o..', 'oo.'], 0, -2)),
         True: ((PINCER, -3, 8), (PINCER + ['.kok.', '..kok'], -4, 2))}
CRAB_PAL = {'a': '#FFF4DC', 'b': '#E8C49C', 'c': '#F0788C', 'd': '#C84C74', 'o': '#FF7C3C', 'r': '#DC5428',
            'W': WHITE, 'K': '#181830', 'm': '#8C1C28', 'M': '#8C1C28', 'O': '#FFB078', 'k': '#5C2040'}


def crab(art, claws, shut):
    """The crab from (0, 0); claws: how many are up; shut: its eyes are closed."""
    rows = BIG if art else SMALL
    wide = len(rows[0])
    px = {}
    for side in (0, 1):
        claw, x, y = CLAWS[art][side >= 2 - claws]
        px.update({(wide - 1 - i if side else i, j): c for (i, j), c in at(sprite(claw, CRAB_PAL), x, y).items()})
    body = sprite(rows, CRAB_PAL)
    if shut:
        eyes = {p for p, c in body.items() if c in (WHITE, CRAB_PAL['K'])}
        low = max(y for _, y in eyes)
        body.update({p: CRAB_PAL['k'] if p[1] == low else CRAB_PAL['o'] for p in eyes})
    return {**body, **px} if art else {**px, **body}


# ---- the gems in play

def put(d, t, px):
    """Pixels on the board: nothing shows past the cells, so a new gem comes in from under the rim."""
    for p, c in px.items():
        if p in t.cells:
            d[p] = c


def gem(g, x, y, glow=0.0):
    px = GEM[g]
    if glow:
        px = {p: mix(c, '#FFFFFF' if c == WHITE else TONES[g][0], glow) for p, c in px.items()}
    return {(x + i, y + j): c for (i, j), c in px.items()}


def swelled(g, x, y):
    """The gem at its brightest, a pixel larger all round."""
    return outlined(gem(g, x, y, 0.18), mix(TONES[g][0], WHITE, 0.4))


# a gem gone to pieces: shards of unlike sizes, strewn so that they make no cross or ring, then slanting glints further out
SHARDS = ['.aa......',
          'aabb..aab',
          '.bb...bb.',
          '.........',
          '....aa...',
          'a..abb..a',
          'ab.bb..aa',
          '.b.....bb',
          '...ab..b.']
GLINTS = ['a......a.',
          '.a....a..',
          '.........',
          '.........',
          'a........',
          '........a',
          '.......a.',
          '..a......',
          '...a.....']


def burst(g, x, y, age):
    return at(sprite((SHARDS, GLINTS)[age], {'a': TONES[g][0], 'b': TONES[g][1]}), x, y)


def board(d, t, k):
    start, after, first, falls1, middle, second, falls2 = played(t.rows)
    tick = k // 2
    now = start if tick < MOVE + 2 else after if tick < LINE[0] + 5 else middle if tick < LINE[1] + 5 else start
    cells(d, t, SWAP if PICK <= tick < MOVE + 2 else ())
    hidden, over = set(), []
    if MOVE <= tick < MOVE + 2:                   # the swap: the one on its way into the line passes in front
        s = SLIDE[tick - MOVE]
        a, b = SWAP
        hidden = {a, b}
        (ax, ay), (bx, by) = t.at(*a), t.at(*b)
        ux, uy = (bx - ax) // 10, (by - ay) // 10
        over = [gem(start[b[0]][b[1]], bx - ux * s, by - uy * s), gem(start[a[0]][a[1]], ax + ux * s, ay + uy * s)]
    for line, three, shown, falls in ((LINE[0], first, after, falls1), (LINE[1], second, middle, falls2)):
        age = tick - line
        if 1 <= age < 5:
            now = shown
            hidden = set(three)
            for r, c in sorted(three):
                x, y = t.at(r, c)
                g = shown[r][c]
                over.append(gem(g, x, y, 0.28) if age == 1 else swelled(g, x, y) if age == 2 else burst(g, x, y, age - 3))
        if 5 <= age < 7:
            hidden = {(r, c) for _, _, r, c in falls}
            for g, was, r, c in falls:
                x, y = t.at(was, c)
                s = (SLIDE if r - was == 1 else DEEP)[age - 5]
                over.append(gem(g, x, y + s))
    for r in range(t.rows):
        for c in range(COLS):
            if (r, c) not in hidden:
                put(d, t, gem(now[r][c], *t.at(r, c)))
    for px in over:
        put(d, t, px)
    if GLINT <= tick < GLINT + 3 and GLINTING[0] < t.rows:      # a slanting light slides over one gem
        x, y = t.at(*GLINTING)
        for (i, j), c in GEM[start[GLINTING[0]][GLINTING[1]]].items():
            if 0 <= i + j - (2 + 4 * (tick - GLINT)) < 3:
                d[(x + i, y + j)] = mix(c, WHITE, 0.5)


def words(d, k):
    """The art version's score line: the score holds over the loop's join, goes to nought as the next go starts,
    and gives way to the combo while that plays."""
    tick = k // 2
    score = 90 if tick < MOVE else 0 if tick < LINE[0] + 2 else 30 if tick < LINE[1] + 1 else 90
    combo = LINE[1] + 1 <= tick < LINE[1] + 7
    d.update(text('COMBO 2' if combo else f'SCORE {score}', 3, 5, '#C41C54' if combo else INK))


def compose(art, k):
    t = Tray(art)
    d = beach(t)
    board(d, t, k)
    tick = k // 2
    claws = 1 if LINE[0] + 2 <= tick < LINE[0] + 5 else 2 if LINE[1] + 1 <= tick < LINE[1] + 7 else 0
    watcher = crab(art, claws, tick == 23)
    x, y = (45, 1) if art else (55, 20)
    d.update({(x + i, y + j): c for (i, j), c in watcher.items() if 0 <= x + i < N and 0 <= y + j < N})
    if art:
        words(d, k)
    else:
        d.update(at(sprite(SCALLOP, SCALLOP_PAL), 0, 19))
    return d


def paint(v):
    """What never changes goes into the backdrop, the rest into one layer."""
    frames = [compose(v.art, k) for k in range(FRAMES)]
    moving = [dict() for _ in frames]
    for p in frames[0]:
        cs = [f[p] for f in frames]
        v.back.put(*p, C(cs[0]))
        if len(set(cs)) > 1:
            assert v.art or not near_calm(*p), f'{p} changes beside the clock'
            for f, c in zip(moving, cs):
                f[p] = c
    v.anim('game', moving, role='light', lit=False)


if __name__ == '__main__':
    keep = {c for art in (False, True) for k in range(FRAMES) for c in compose(art, k).values()}
    _, problems, code = gk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, text=TEXT, keep=keep)
    print('colours', len(keep), '| the board after the loop is the board before it, 3 and 5 rows')
    gk.finish(problems, code)
