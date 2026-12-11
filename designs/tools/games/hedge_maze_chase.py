"""hedge-maze-chase: Hedge Maze, a maze game of our own, seen from above: a clipped hedge maze
in a garden at night, its gravel paths indigo under the moon and lanterns glowing on the hedges.
A brown field mouse races through it, eating the trail of crumbs that shows its way, and the
maze goes by as it runs (5 px a frame, 100 px round, so the loop has no join). A ginger tabby
sits in its lane: the mouse darts up a passage a nose short of it and comes out at a crossroads
under a dark passage where a tuxedo cat waits, only its eyes showing. The tuxedo pounces and
lands where the mouse was a moment before, looks after it, and slinks back up into the dark;
the tabby watches it run along overhead and turns round to look for it when it drops back down
behind; a calico pacing the next lane, beyond a hedge, never sees it go by. On the face the maze
fades into the dark under the clock; in the art version it fills the panel, the tuxedo waits in
full view in the lane above, and the score line runs along the top.

Everything in the maze is drawn as a strip of the world W px round and moved CAM px a frame;
the mouse runs a little faster than that along the lanes and stops going along while it runs up
or down a passage, so it drifts a few px either way on the panel."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import games_kit as gk  # noqa: E402
from games_kit import N, mix, sprite, at, clip, merged, outlined, noise  # noqa: E402

SLUG = 'hedge-maze-chase'
FRAMES = 20
SPEED = 140
META = {"title": "Hedge Maze", "category": "creative",
        "description": "A mouse races through a moonlit hedge maze eating crumbs while three cats keep watch. "
                       "#maze #retro #pixelart"}

OUTLINE = '#170C1E'

# ---- the mouse: a brown field mouse, pink ears, nose, feet and tail

MOUSE_PAL = {'L': '#F2C48C', 'l': '#D9985E', 'b': '#A8683C', 'B': '#74432A', 'c': '#F6E2BE',
             'E': '#C98466', 'e': '#FF8EB0', 'k': '#120610', 'w': '#FFFFFF', 'n': '#FF5C94',
             'f': '#FFA4BE', 't': '#E8849E', 'T': '#B45C7A'}
MOUSE_RUN = [
    ['.....EE....',
     '....EeeE...',
     '.LLLEeeE...',
     'LlllLEElw..',
     'lllllllllkl',
     'llllllllllln',
     'bbblllllcc..',
     '.bbbbbccc...',
     '..f.....f...'],
    ['.....EE....',
     '....EeeE...',
     '.LLLEeeE...',
     'LlllLEElw..',
     'lllllllllkl',
     'llllllllllln',
     'bbblllllcc..',
     '.bbbbbccc...',
     '....f..f....'],
]
TAIL = [['.....', 'ttTT.', '....T'], ['.....', 'tTTT.', '....T'], ['tt...', '..TTT', '.....']]

# from above, running up the passage: its nose first, its ears either side, its tail behind
MOUSE_TOP = ['....n....',
             '...lLl...',
             '..wkLkw..',
             'EeElLlEeE',
             'EeelLlEeE',
             '.EElLlEE.',
             '..lLlll..',
             '.lLllllb.',
             '.lllllbb.',
             '..lllbb..',
             '...bbb...',
             '....T....',
             '.....t...']


def mouse(k):
    """The mouse running right, frame k of its stride, its tail flicking behind it."""
    body = sprite(MOUSE_RUN[k % 2], MOUSE_PAL)
    tail = at(sprite(TAIL[k % 3], MOUSE_PAL), -5, 4)
    return outlined(merged(tail, body), OUTLINE)


def mouse_from_above(up):
    """The mouse from above, running up a passage (or down it, its nose to us)."""
    return outlined(sprite(MOUSE_TOP if up else MOUSE_TOP[::-1], MOUSE_PAL), OUTLINE)


# ---- the cats

# the ginger tabby, sitting in lane 0: its fur, stripes, lit fur, white, eye and pupil, nose
GINGER = {'o': '#F08A2A', 'O': '#B4561A', 'h': '#FFB65C', 'w': '#FFF2E0', 'g': '#9CFF5C', 'k': '#10200C',
          'n': '#FF7C9C'}
SIT_BODY = ['..woooO.......',
            '..wwoOooo.....',
            '..wwoooOoo....',
            '..wwooOoooo...',
            '..wwoooOoooo..',
            '..wwooooOooo..',
            '..ww.wwooooo..',
            '.......ooooOOO']
SIT_HEAD = {'left':  ['.O..O..',
                      '.oO.oO.',
                      '.hhhho.',
                      'hkghhoo',
                      'nhhhooo',
                      '.wwooo.'],
            'alert': ['.O..O..',
                      '.OO.OO.',
                      '.hggho.',
                      'hgkhhoo',
                      'nhhhooo',
                      '.wwooo.'],
            'up':    ['..O..O.',
                      '.hOohO.',
                      'hhgkho.',
                      'hhhhhoo',
                      'nhhhooo',
                      '.wwooo.'],
            'front': ['O.....O',
                      'oO...Oo',
                      'ohhhhho',
                      'hgkhgkh',
                      'hhwnwhh',
                      '.hwwwh.']}


def ginger(head, swish=0):
    """The ginger tabby sitting, facing left, with one of its heads; swish: the tail's tip up."""
    rows = SIT_HEAD[head] + SIT_BODY
    px = sprite(rows, GINGER)
    if swish:
        px = {p: c for p, c in px.items() if p not in ((12, 13), (13, 13))}
        px.update({(12, 12): GINGER['o'], (13, 12): GINGER['O'], (13, 11): GINGER['O']})
    return outlined(px, OUTLINE)


# the calico pacing lane 1, facing left: white with black and orange patches
CALICO = {'o': '#F09030', 'O': '#B85C1C', 'w': '#FFF4E8', 'W': '#C8BCC4', 'x': '#2A2230', 'X': '#4A4058',
          'g': '#FFE040', 'k': '#201808', 'n': '#FF7C9C'}
WALK = [
    ['.x..x.............',
     '.xX.xX........ooo.',
     '.xxxxx.......o....',
     'xgkxxw.......o....',
     'wwwwxw.......O....',
     'nwwwwwwwxxxxxoo...',
     '.wwwwwwwxxxxoooO..',
     '..wwwwwwwwxooooO..',
     '..ww.wW....oO.oO..',
     '..W...w....O...O..'],
    ['.x..x.............',
     '.xX.xX........ooo.',
     '.xxxxx.......o....',
     'xgkxxw.......o....',
     'wwwwxw.......O....',
     'nwwwwwwwxxxxxoo...',
     '.wwwwwwwxxxxoooO..',
     '..wwwwwwwwxooooO..',
     '...wwW.....ooOO...',
     '...W.w.....O.O....'],
]

# the tuxedo at the crossroads, from the front: black in three tones with a moonlit edge (l), white bib
# and paws, eyes that shine in the dark
TUX = {'k': '#1C1A30', 'K': '#2E2C4C', 'l': '#6A6C9C', 'w': '#F4F4FF', 'g': '#E8FF50', 'G': '#70B020',
       'n': '#FF8CB0', 'd': '#232238'}
TUX_SIT = {'ahead': ['.l.......l.',
                     '.lk.....kl.',
                     '.lkkkkkkkK.',
                     'lkgGkkkgGkK',
                     'lkkkkwkkkkK',
                     '.kkkwnwkkK.',
                     '..kkwwwkK..',
                     '.lkkwwwkkK.',
                     '.lkkwwwkkK.',
                     'lkkkwwwkkkK',
                     'lkkwwkwwkkK',
                     'kkwwk.kwwkK'],
           'right': ['.l.......l.',
                     '.lk.....kl.',
                     '.lkkkkkkkK.',
                     'lkGgkkkGgkK',
                     'lkkkkwkkkkK',
                     '.kkkwnwkkK.',
                     '..kkwwwkK..',
                     '.lkkwwwkkK.',
                     '.lkkwwwkkK.',
                     'lkkkwwwkkkK',
                     'lkkwwkwwkkK',
                     'kkwwk.kwwkK']}
POUNCE = ['.l.......l.',
          '.lk.....kl.',
          '.lkkkkkkkK.',
          'lkgGkkkgGkK',
          'lkkkkwkkkkK',
          'wwkkwnwkkww',
          'ww.kkwkkKww',
          '...kkkkK...',
          '....kkK....',
          '....lK.....']
CROUCH = ['l.........l',
          'lk.......kl',
          'lkkkkkkkkkK',
          'kgGkkkkkgGK',
          'kkkkkwkkkkK',
          '.kkkwnwkkK.',
          'ww.kwwwkKww']
BACK = ['.l.......l.',
        '.lK.....Kl.',
        '.lkkkkkkkK.',
        'lkkkkkkkkkK',
        'lkkkkkkkkkK',
        '.lkkkkkkK..',
        '..lkkkkkK..',
        '.lkkklkkkK.',
        'lkkkklkkkkK',
        'lkkkkkdkkkK',
        '.kk.....kK.']
EYES = {'open': ['K.......K',
                 'KK.....KK',
                 '.........',
                 '.Gg...gG.'],
        'wide': ['K.......K',
                 'KK.....KK',
                 '.........',
                 '.gg...gg.',
                 '.GG...GG.'],
        'shut': ['K.......K',
                 'KK.....KK',
                 '.........',
                 '.........',
                 '.GG...GG.']}


def tux(rows):
    return outlined(sprite(rows, TUX), OUTLINE)


# ---- the maze: the world goes by CAM px a frame and comes round every W px

CAM = 5
W = CAM * FRAMES                      # 100 px round
VIEW = 8                              # the panel's left edge is world column CAM * k - VIEW


def inside(u, span):
    """Is world column u in span (first, last), round the world?"""
    a, b = span
    return (u - a) % W <= (b - a) % W


class Layout:
    """Where the maze is in one version. Hedge bands, bottom up: the first row of each one's
    top, the first row of its face and the last; the lanes between them, bottom up; the gaps
    through each band and the hedges across each lane, as world columns."""

    def __init__(self, art):
        self.art = art
        self.bands = [(61, 65, 66), (45, 49, 50), (28, 32, 33)]
        self.lanes = [(51, 60), (34, 44)]
        if art:
            self.bands.append((8, 15, 16))
            self.lanes.append((17, 27))
        self.top = 8 if art else 28
        self.feet = [b - 2 for _, b in self.lanes]
        self.gaps = {0: [(18, 26), (62, 69)], 1: [(39, 52), (77, 90)], 2: [(39, 52), (68, 75), (3, 9)], 3: []}
        self.walls = {0: [], 1: [(34, 38), (91, 95)], 2: [(58, 62), (18, 22)]}
        # lanterns on the hedges: world column and row of the lamp
        self.lamps = [(35, 46), (93, 46)] + ([(14, 29), (76, 12)] if art else [])

    def hedge(self, u, y):
        """'top', 'face' or None at world column u, row y."""
        u %= W
        for i, (ht, hf, hb) in enumerate(self.bands):
            if ht <= y <= hb and not any(inside(u, g) for g in self.gaps[i]):
                return 'top' if y < hf else 'face'
        for i, (l0, l1) in enumerate(self.lanes):
            if l0 <= y <= l1 and any(inside(u, w) for w in self.walls.get(i, [])):
                below = self.bands[i]
                return 'top' if y < below[1] else 'face'
        return None

    def glow(self, u, y):
        """How much lamplight falls at world column u, row y: 0..1."""
        s = 0.0
        for lu, ly in self.lamps:
            du = (u - lu + W / 2) % W - W / 2
            d = math.hypot(du, (y - ly - 3) * 1.3)
            if d < 10:
                s += (1 - d / 10) ** 1.2
        return min(1.0, s)


LEAF = ['#082618', '#0B371F', '#0F4C27', '#14632E', '#1A7C34', '#26983A', '#3CB444', '#66D056', '#A4EC72',
        '#DEFCA4']
FACE = ['#06140E', '#0C2418', '#123220', '#18402A', '#225234']
GRAVEL = ['#16173A', '#1E2048', '#272A58', '#313668', '#3D437A', '#4E5590', '#666EA8', '#8890C4']
LAMPLIGHT = '#FFA040'


def lit(c, a, light=LAMPLIGHT):
    """A colour with `a` of the lamplight added to it."""
    p, q = gk.rgb(c), gk.rgb(light)
    return gk.hexc([p[i] + a * q[i] for i in range(3)])


def clump(u, y):
    """The leaves on a hedge's top, in clumps lit from the upper left: -1 (a gap between clumps,
    in shade) .. 1 (a clump's lit edge)."""
    best = None
    for gi in range(u // 4 - 1, u // 4 + 2):
        for gj in range(y // 3 - 1, y // 3 + 2):
            cx = gi * 4 + 1.5 + 1.6 * noise(gi % 25, gj, 3) + (2 if gj % 2 else 0)
            cy = gj * 3 + 1.0 + 0.8 * noise(gi % 25, gj, 5)
            d = math.hypot((u - cx) * 0.8, y - cy)
            if best is None or d < best[0]:
                best = (d, u - cx, y - cy)
    d, dx, dy = best
    if d > 1.7:
        return -1.0
    lit = -(0.6 * dx + dy)
    return 1.0 if lit > 0.7 else 0.3 if lit > -0.4 else -0.4


def world(lay):
    """The maze strip: {(u, y): colour} for u in 0..W-1, rows lay.top..63, lit by the moon
    from the upper left and by the lamps."""
    d = {}
    for y in range(lay.top, N):
        for u in range(W):
            part = lay.hedge(u, y)
            if part == 'top':
                up = lay.hedge(u, y - 1) == 'top'
                left = lay.hedge(u - 1, y) == 'top'
                right = lay.hedge(u + 1, y) == 'top'
                down = lay.hedge(u, y + 1) == 'top'
                t = 4.3 + 1.6 * clump(u % W, y)
                if not up:
                    t = max(t, 6.4) + 0.6               # the moonlit rim along its top
                elif not left:
                    t += 1.3
                if not down:
                    t = min(t, 3.6) - 0.6               # rounding over toward its face
                elif not right:
                    t -= 1.0
                t += 3.0 * lay.glow(u, y)
                c = LEAF[max(0, min(len(LEAF) - 1, int(round(t))))]
            elif part == 'face':
                below = lay.hedge(u, y + 1)
                t = 2.2 + (0.9 if noise(u // 2, y, 7) > 0.6 else 0) - (0.9 if (u * 7 + y) % 5 == 0 else 0)
                if below != 'face':
                    t = 0.6
                t += 2.0 * lay.glow(u, y)
                c = FACE[max(0, min(len(FACE) - 1, int(round(t))))]
            else:
                shade = 0
                for s_ in (1, 2):
                    if lay.hedge(u - s_ + 1, y - s_) or lay.hedge(u - s_, y - s_):
                        shade += 1
                n = noise(u, y, 11)
                t = 3 - 1.1 * shade
                if n > 0.94 and not shade:
                    t += 1
                elif noise(u - 1, y - 1, 11) > 0.94 and not shade:
                    t -= 1
                c = GRAVEL[max(0, min(len(GRAVEL) - 1, int(round(t))))]
            if part and lay.glow(u, y) > 0.3:
                c = lit(c, 0.22)
            d[(u, y)] = c
    return d


LAMP = ['.KKK.',
        'KYyYK',
        'KyWyK',
        'KYyYK',
        '.KKK.']
LAMP_PAL = {'K': '#2A1A10', 'Y': '#FFC04A', 'y': '#FFE07A', 'W': '#FFFBE0'}


NIGHT = [(0, '#04040A'), (16, '#05070E'), (27, '#081014')]


def maze_frames(v, lay):
    """The maze going by: n frames; on the face it fades into the dark at its top."""
    strip = world(lay)
    for lu, ly in lay.lamps:
        strip.update({((lu - 2 + i) % W, ly - 2 + j): c for (i, j), c in sprite(LAMP, LAMP_PAL).items()})
    out = []
    dark = gk.stops_colour(NIGHT, 27)
    for k in range(FRAMES):
        f = {}
        for (u, y), c in strip.items():
            x = (u - CAM * k + VIEW) % W
            if x < N:
                if not v.art and y < 38:
                    a = min(1.0, (38 - y) / 10) ** 1.3
                    c = mix(c, dark, a)
                f[(x, y)] = c
        out.append(f)
    return out


# ---- the mouse's run: R a step along a lane (6 px), C half a passage up or down (1 px along)

STEPS = 'RRRRCCRRRRRRCCRRRRRR'
START = 20                            # the world column of the mouse's middle at frame 0
LANE = [0] * 6 + [1] * 8 + [0] * 6     # the lane it is in, each frame (in a passage: where it is going)


def mouse_at(k):
    """The mouse's middle at frame k: its world column (unwrapped from START), and whether it is in a
    passage (0: no; 1: halfway; 2: arriving)."""
    u = START + sum(6 if c == 'R' else 1 for c in STEPS[:k])
    half = 0
    if STEPS[(k - 1) % FRAMES] == 'C':
        half = 2 if STEPS[(k - 2) % FRAMES] == 'C' else 1
    return u, half


def mouse_track(lay):
    """The mouse each frame, {(x, y): colour} on the panel: along a lane from the side, in a
    passage from above (halfway, then arriving)."""
    out = []
    lo, hi = lay.feet[0], lay.feet[1]
    for k in range(FRAMES):
        u, half = mouse_at(k)
        x = u - CAM * k + VIEW
        if half:
            up = k < FRAMES // 2
            feet = (lo + hi) // 2 + (0 if half == 1 else (hi - lo) // 2 + 2 if up else (lo - hi) // 2 - 2)
            out.append(at(mouse_from_above(up), x - 5, feet - 12))
        else:
            out.append(at(mouse(k), x - 6, lay.feet[LANE[k]] - 8))
    return out


# ---- crumbs along the way it goes, and the cats

CRUMB_PAL = {'Y': '#FFE8A8', 'y': '#E8A84C', 'o': '#A8642A'}
CRUMBS = [['Yy', 'yo'], ['Yy.', 'yyo'], ['.Y', 'Yy', 'yo']]


def crumbs():
    """(world column, lane, shape) of each crumb: along lane 0 up to the first passage and after
    the second, along lane 1 between them."""
    out = []
    for u in range(98, 137, 9):
        out.append((u, 0))
    for u in range(57, 86, 9):
        out.append((u, 1))
    return [(u, lane, i % 3) for i, (u, lane) in enumerate(out)]


def eaten_at(u, lane):
    """The frame (unwrapped from frame 0 at START) the mouse's snout reaches world column u."""
    for k in range(2 * FRAMES):
        mu, half = mouse_at(k % FRAMES)
        mu += W * (k // FRAMES)
        if not half and LANE[k % FRAMES] == lane and mu + 6 >= u:
            return k
    return None


A_U, C_U = 58, 40                   # the ginger cat's world column, and the tuxedo's


def ginger_at(k):
    """The ginger cat in lane 0, frame k: it hears the mouse coming, watches it go up and along
    over its head, and turns round to look for it when it comes down behind."""
    head = ('left' if k < 2 or k > 15 else 'alert' if k < 5 else 'up' if k < 10 else 'front')
    return ginger(head, k % 5 in (3, 4))


def tux_at(k, lay):
    """The tuxedo cat at the crossroads, frame k: (sprite, its top row). It waits up the
    passage over the crossroads, pounces where the mouse comes up, misses, looks after it, and goes
    back up."""
    feet = lay.feet[1]
    if 9 <= k <= 11:
        return tux(TUX_SIT['right']), feet - 11
    if k == 8:
        return tux(POUNCE), feet - 10
    if 12 <= k <= 14:
        return tux(BACK), feet - 2 - 6 * (k - 12) - 10
    if lay.art:
        top = lay.feet[2] - 11
        if k == 7:
            return tux(CROUCH), 27
        if k in (5, 6):
            return tux(CROUCH), 23
        return tux(TUX_SIT['ahead']), top
    if k == 7:
        return tux(CROUCH), 28
    eyes = 'shut' if k == 18 else 'wide' if 4 <= k <= 6 else 'open'
    return sprite(EYES[eyes], TUX), 28


GLOWS = {TUX['g'], TUX['G'], *LAMP_PAL.values()}
DUST = ('#7078A8', '#4E5684')


def action(v, lay):
    """The mouse, the crumbs and the cats: n frames."""
    track = mouse_track(lay)
    out = []
    bits = crumbs()
    dark = gk.stops_colour(NIGHT, 27)
    for k in range(FRAMES):
        d = {}
        cam = CAM * k - VIEW

        def place(px, u, y):
            for j in (-1, 0, 1):
                x = u - cam + j * W
                if -30 < x < N + 30:
                    d.update(at(px, x, y))
        bites = []
        for u, lane, shape in bits:
            e = eaten_at(u, lane)
            for lap in (-1, 0, 1):
                x = u + lap * W - cam
                if k < e + lap * FRAMES:
                    if -3 < x < N:
                        d.update(at(sprite(CRUMBS[shape], CRUMB_PAL), x, lay.feet[lane] - 2))
                elif k == e + lap * FRAMES:
                    bites.append((x, lay.feet[lane]))
        place(ginger_at(k), A_U, lay.feet[0] - 13)
        bx = 98 + int(round(15 * (1 - abs(1 - 2 * k / FRAMES))))
        walk = sprite(WALK[(k // 2) % 2], CALICO)
        place(outlined(at(walk, 0, 0, flip=k < FRAMES // 2), OUTLINE), bx, lay.feet[1] - 9)
        px, top = tux_at(k, lay)
        place(px, C_U, top)
        j = (k - 1) % FRAMES                  # a puff of dust kicked up behind it, where it was
        if not mouse_at(j)[1] and not mouse_at(k)[1]:
            x, feet = mouse_at(j)[0] + W * ((k - 1) // FRAMES) - cam - 8, lay.feet[LANE[j]]
            d.update({(x, feet): DUST[1], (x + 1, feet): DUST[1], (x, feet - 1): DUST[0]})
        d.update(track[k])
        for x, feet in bites:
            d.update({(x + 1, feet - 7): CRUMB_PAL['Y'], (x + 3, feet - 6): CRUMB_PAL['y'],
                      (x + 2, feet - 9): '#FFFFFF'})
        f = {}
        for (x, y), col in clip(d, 0, lay.top, N - 1, N - 1).items():
            if not v.art and y < 38 and col not in GLOWS:
                col = mix(col, dark, 0.55 * min(1.0, (38 - y) / 10) ** 1.3)
            f[(x, y)] = col
        out.append(f)
    return out


LIFE = ['mm...mm',       # a mouse's head for each life, in PAL's letters
        'mmfffmm',
        '.fkfkf.',
        '..frf..']
ESCAPE = 9                            # the frame after the pounce misses: the score lights


def score_line():
    """The art version's score along the top, lit for a moment when the mouse gets away."""
    out = []
    for k in range(FRAMES):
        glad = 0 <= k - ESCAPE < 3
        out.append(gk.hud(2480, lives=3, colours=('c', 'y' if glad else 'w'), life=LIFE))
    return out


def paint(v):
    lay = Layout(v.art)
    gk.backdrop(v, NIGHT)
    v.anim('maze', maze_frames(v, lay), role='bg', lit=False)
    v.anim('action', action(v, lay), lit=False)
    if v.art:
        v.anim('score', score_line(), role='bg', lit=False)


if __name__ == '__main__':
    gk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED,
             keep={*MOUSE_PAL.values(), *GINGER.values(), *CALICO.values(), *TUX.values(), OUTLINE,
                   *CRUMB_PAL.values(), *LAMP_PAL.values()})
