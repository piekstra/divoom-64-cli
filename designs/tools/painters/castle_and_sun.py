"""castle-and-sun: Castle and Sun, the second of Artists II: Colour and Light.

After Paul Klee, Castle and Sun (1928), drawn by us from the painting's idea and composition:
never copied, traced or sampled.

The picture. A castle pieced together from blocks of colour: brick red, rust, orange, ochre,
gold, rose and plum, with a few cool ones in teal, blue and green. Pointed and notched towers
of different heights make a stepped skyline on a dark, warm brown-red ground, and one plain
pale gold sun hangs at the right above them. The blocks are cut by hand: their sizes differ,
their edges step by a pixel here and there, some are split into two triangles, and some carry a
still texture in two close tones. A joint is only a block's own colour, darker.

Face and art. The art version has the full skyline with its tall tower rising nearly to the top.
On the face the skyline sits below row 26, one tall tower climbs the left side column, and the
sun climbs the right one.

The loop, 48 frames at 200 ms. The castle has one empty place. As the sun climbs, blocks slide
into it one after another, as in a sliding puzzle, and the empty place travels along a course
and up into a tower. The sun reaches its height and the blocks warm in a soft wave, nearest the
sun first. Then the light eases, the blocks slide back and the sun sinks to where it was.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import painters_kit as pk  # noqa: E402
from painters_kit import N, noise, pt, near_calm  # noqa: E402

SLUG = 'castle-and-sun'
FRAMES, SPEED = 48, 200
META = {"title": "Castle and Sun", "category": "creative",
        "description": "After Paul Klee, Castle and Sun (1928). Blocks slide into new places as the sun climbs, and the "
                       "castle warms in a soft wave. #paulklee #art #pixelart"}

pk.register_ramps({f'pt_castle_{name}': pk.make_ramp(keys) for name, keys in {
    'ground': ['#1C0A0E', '#34131A', '#4E2022', '#6C3028'],
    'brick':  ['#300C14', '#74201E', '#B83A28', '#E87048', '#FFC898'],
    'rust':   ['#2C0E10', '#642818', '#A04A20', '#D88440', '#FCD498'],
    'orange': ['#40140E', '#983C14', '#DC6C1C', '#F8A848', '#FFE4A8'],
    'ochre':  ['#34180E', '#784A18', '#B88428', '#E4BC58', '#FFF0B8'],
    'gold':   ['#482010', '#A06418', '#E0A424', '#FCD45C', '#FFF6C0'],
    'rose':   ['#381420', '#803C48', '#C4686C', '#ECA494', '#FFE0C4'],
    'plum':   ['#200C20', '#482040', '#7C3C60', '#B8708C', '#F0C0B8'],
    'teal':   ['#0C2028', '#1C4C50', '#38847C', '#7CBC9C', '#DCECC0'],
    'blue':   ['#141834', '#283C6C', '#4870A0', '#8CACBC', '#E4E4CC'],
    'green':  ['#141C14', '#344420', '#6C7C30', '#A8B058', '#ECE8A8'],
}.items()})

# Each colour's letter: its ramp and the step it has before the sun warms it.
COLOURS = {'b': ('brick', 4.6), 'r': ('rust', 4.2), 'o': ('orange', 5.0), 'c': ('ochre', 4.8), 'g': ('gold', 5.2),
           's': ('rose', 4.8), 'p': ('plum', 4.2), 't': ('teal', 4.6), 'u': ('blue', 4.4), 'n': ('green', 4.6)}


def colour(letter, step):
    return pt('pt_castle_' + COLOURS[letter][0], round(step * 3) / 3)


# ---- the castles. A tower: x0, x1, its wall's top row, its foot, its top, the colours it likes.
# A top is ('peak', rows, apex x, colour) or one block cut in merlons
# ('notch'), in two small points ('teeth') or in a stair ('step'), with its colour.
# The puzzle: the empty place's rectangle at rest, then the moves: the rectangle of each block,
# and the way (dx, dy) it slides. A block always slides into the place the last one left.

CASTLE = {
    True: {
        'mass': (0, 48, 63, 63),
        'towers': [(2, 10, 27, 47, ('peak', 10, 6, 'b'), 'cogrs'),
                   (11, 18, 37, 47, ('teeth', 'p'), 'brcs'),
                   (19, 29, 18, 47, ('peak', 13, 24, 'o'), 'gscbor'),
                   (30, 37, 31, 53, ('notch', 'u'), 'prbo'),
                   (38, 46, 28, 47, ('peak', 10, 42, 's'), 'ogbcr'),
                   (47, 54, 41, 53, ('step', 'r'), 'bcpg'),
                   (55, 63, 38, 47, ('peak', 9, 59, 'b'), 'cogsr')],
        'gap': (5, 48, 10, 53), 'moves': [((11, 48, 18, 53), -1, 0, 'g'), ((19, 48, 24, 53), -1, 0, 's'),
                                          ((19, 41, 24, 47), 0, 1, 't')],
        'sun': (53, 22, 10, 13),
    },
    False: {
        'mass': (0, 53, 63, 63),
        'towers': [(0, 8, 19, 52, ('peak', 10, 4, 'b'), 'gocrs'),
                   (9, 16, 43, 58, ('teeth', 'p'), 'brcs'),
                   (17, 27, 39, 52, ('peak', 11, 22, 'o'), 'gscbr'),
                   (28, 35, 45, 52, ('notch', 'u'), 'prbo'),
                   (36, 44, 39, 52, ('peak', 9, 40, 's'), 'ogbcr'),
                   (45, 52, 47, 58, ('step', 'r'), 'bcpg'),
                   (53, 63, 38, 52, ('peak', 10, 58, 'b'), 'cogsr')],
        'gap': (21, 53, 26, 58), 'moves': [((27, 53, 35, 58), -1, 0, 'g'), ((36, 53, 41, 58), -1, 0, 'b'),
                                           ((36, 46, 41, 52), 0, 1, 't')],
        'sun': (58, 22, 9, 8),
    },
}
MASS = 'brocgspbrogcstrbounrp'


def cut(rect, walls, seed, depth=0):
    """Cut a rectangle into blocks of 3-9 px, always across its longer side, at places that look
    like chance; first along the edges of `walls`, whose insides are left out."""
    x0, y0, x1, y1 = rect
    for a, b, c, d in walls:
        if a <= x1 and c >= x0 and b <= y1 and d >= y0:
            if b > y0:
                return cut((x0, y0, x1, b - 1), walls, seed, depth) + cut((x0, b, x1, y1), walls, seed, depth)
            if d < y1:
                return cut((x0, y0, x1, d), walls, seed, depth) + cut((x0, d + 1, x1, y1), walls, seed, depth)
            if a > x0:
                return cut((x0, y0, a - 1, y1), walls, seed, depth) + cut((a, y0, x1, y1), walls, seed, depth)
            if c < x1:
                return cut((x0, y0, c, y1), walls, seed, depth) + cut((c + 1, y0, x1, y1), walls, seed, depth)
            return []
    w, h = x1 - x0 + 1, y1 - y0 + 1
    chance = noise(x0 + 3 * seed, y0, depth + seed)
    long = max(w, h)
    if long <= 5 or (long <= 9 and w * h <= 63 and chance < 0.6) or (long < 8 and chance < 0.8):
        return [rect]
    at = max(3, min(long - 3, round(long * (0.34 + 0.32 * noise(y0, x0, depth + 7 * seed)))))
    if w >= h:
        return cut((x0, y0, x0 + at - 1, y1), walls, seed, depth + 1) + cut((x0 + at, y0, x1, y1), walls, seed, depth + 1)
    return cut((x0, y0, x1, y0 + at - 1), walls, seed, depth + 1) + cut((x0, y0 + at, x1, y1), walls, seed, depth + 1)


class Castle:
    def __init__(self, art):
        plan = CASTLE[art]
        self.art, self.sun, self.gap, self.moves = art, plan['sun'], plan['gap'], plan['moves']
        ga = self.gap
        puzzle = [ga] + [m[0] for m in self.moves]
        cells, likes, fixed, halves = {}, [], {}, set()      # pixel: block; the colours each block likes; block: its colour; triangles

        def block(px, like, own=None):
            b = len(likes)
            likes.append(like)
            if own:
                fixed[b] = own
            cells.update({q: b for q in px})

        def blocks(rect, walls, like, seed):
            before = set(cells)
            for i, (a, b, c, d) in enumerate(cut(rect, walls, seed)):
                px = [(x, y) for y in range(b, d + 1) for x in range(a, c + 1)]
                if 5 <= c - a + 1 <= 8 and 5 <= d - b + 1 <= 8 and noise(a, b, 31) < 0.45:
                    # a square split into two triangles
                    w, h, fall = c - a, d - b, noise(a, b, 32) < 0.5
                    half = {q for q in px if ((q[0] - a) / w > (q[1] - b) / h if fall else (q[0] - a) / w + (q[1] - b) / h < 1)}
                    halves.update((len(likes), len(likes) + 1))
                    block(half, like)
                    block([q for q in px if q not in half], like)
                else:
                    block(px, like)
            # the hand that cut them: inside a wall an edge steps aside by a pixel now and then
            a, b, c, d = rect
            mine = {q: n for q, n in cells.items() if q not in before}
            for x, y in mine:
                q = (min(c, x + (math.sin(y / 6 + seed) > 0.35)), min(d, y + (math.sin(x / 7 + 2 * seed) > 0.35)))
                if mine.get(q, -1) >= 0 and not halves & {mine[q], mine[(x, y)]}:
                    cells[(x, y)] = mine[q]
        feet = [(t[0], t[2], t[1], t[3]) for t in plan['towers']]
        blocks(plan['mass'], feet + puzzle, MASS, 3)
        for i, (x0, x1, top, foot, head, like) in enumerate(plan['towers']):
            blocks((x0, top, x1, foot), puzzle, like, 11 + i)
            if head[0] == 'peak':
                _, rows, apex, own = head
                lit, shade = len(likes), len(likes) + 1
                block([], like, own)
                block([], like, {'b': 'r', 'o': 'b', 's': 'p'}[own])
                for y in range(top - rows, top):
                    u = (y - top + rows + 0.5) / rows
                    for x in range(round(apex - (apex - x0) * u), round(apex + (x1 - apex) * u) + 1):
                        cells[(x, y)] = shade if x > apex else lit
                # below the eaves the wall stands a pixel in, on one side
                for y in range(top, top + 7):
                    cells.pop((x0 if i % 4 else x1, y), None)
            else:
                kind, own = head
                w = x1 - x0 + 1
                high = {'notch': lambda i: 2 * (i % 3 < 2),
                        'teeth': lambda i: (1, 3, 3, 1)[i % 4],
                        'step': lambda i: 0 if i < w // 2 else 3}[kind]
                block([(x, y) for x in range(x0, x1 + 1) for y in range(top - high(x - x0), top + 3)], like, own)
        self.cells = {q: b for q, b in cells.items() if art or not (near_calm(*q) and 9 < q[0] < 55)}
        self.inside = {(x, y) for a, b, c, d in puzzle for x in range(a, c + 1) for y in range(b, d + 1)}

        # a colour for each block, none the same as a neighbour's
        near = {}
        for (x, y), b in self.cells.items():
            for q in ((x + 1, y), (x, y + 1)):
                o = self.cells.get(q)
                if o is not None and o != b:
                    near.setdefault(b, set()).add(o)
                    near.setdefault(o, set()).add(b)
        self.letter = dict(fixed)
        for b in range(len(likes)):
            if b not in self.letter:
                taken = {self.letter.get(o) for o in near.get(b, ())}
                free = [c for c in likes[b] if c not in taken] or [c for c in 'rcpsbog' if c not in taken] or ['r']
                self.letter[b] = free[int(noise(b, 5, 17) * len(free))]
        spots = {}
        for q, b in self.cells.items():
            spots.setdefault(b, []).append(q)
        self.middle = {b: (sum(x for x, _ in s) / len(s), sum(y for _, y in s) / len(s)) for b, s in spots.items()}

    def warmth(self, middle, k):
        """How warm the block is: the wave leaves the sun and crosses the castle."""
        sx, _, sy, _ = self.sun
        far = min(1.0, math.hypot(middle[0] - sx, (middle[1] - sy) * 0.8) / 66)
        late = 9 * far
        return (1.0 - 0.3 * far) * pk.swell(k, 13 + late, 20 + late, 29 + late * 0.6, 37 + late * 0.6)

    def tone(self, key, letter, x, y, warm, joint):
        """One pixel of a block, whose still texture is drawn from x, y."""
        step = COLOURS[letter][1] + 0.9 * (noise(key, 1, 23) - 0.5) + 1.9 * warm
        if joint:
            return colour(letter, step - 1.6)
        if noise(key, 2, 23) < 0.5 and noise((x + y % 2) // 2, y, 41 + key) < 0.4:
            step -= 0.67
        return colour(letter, step)


CASTLES = {art: Castle(art) for art in (False, True)}
GRAIN = 200                 # the sliding blocks' numbers, for their grain
STARTS = (5, 10, 15)        # when each block leaves its place, a pixel a frame
BACK = 43                   # the frame by which the last one is home


def slid(i, k, far):
    """How many pixels block i has moved in frame k: out as the sun climbs, home as it sinks."""
    home = BACK - (STARTS[i] - STARTS[0])
    return max(0, min(far, k - STARTS[i], home - k))


def sun_row(castle, k):
    low, high = castle.sun[1:3]
    return round(low + (high - low) * pk.swell(k, 4, 20, 29, 45))


def frame(k, art):
    c = CASTLES[art]
    # the ground: wide soft patches of two close tones
    f = {(x, y): pt('pt_castle_ground', round(2 * (3.6 + 2.2 * y / 63 + 0.9 * (noise((x + y // 5) // 7, (y + x // 9) // 6, 51) - 0.5)
                                                  + 0.5 * (noise(x // 2, y, 52) < 0.3))) / 2) for y in range(N) for x in range(N)}
    sx, _, _, d = c.sun
    up = pk.swell(k, 6, 22, 29, 45)
    pk.lay(f, {q: pt('pt_castle_gold', round(3 * (7.6 + 1.4 * up)) / 3) for q in pk.disc(sx, sun_row(c, k), d)})
    warm = {b: c.warmth(m, k) for b, m in c.middle.items()}
    for (x, y), b in c.cells.items():
        edge = any(c.cells.get(q, b) != b or q in c.inside for q in ((x + 1, y), (x, y + 1)))
        f[(x, y)] = c.tone(b, c.letter[b], x, y, warm[b], edge)
    for q in c.inside:
        f[q] = pt('pt_castle_ground', 1.5)
    gx = c.gap[2] - c.gap[0] + 1
    gy = c.gap[3] - c.gap[1] + 1
    for i, ((x0, y0, x1, y1), dx, dy, letter) in enumerate(c.moves):
        go = slid(i, k, gx if dx else gy)
        w = c.warmth(((x0 + x1) / 2, (y0 + y1) / 2), k)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                # its grain runs the way it slides, so that nothing shimmers as it passes
                f[(x + dx * go, y + dy * go)] = c.tone(GRAIN + i, letter, 0 if dx else 2 * (x - x0), y - y0 if dx else 0, w, x == x1 or y == y1)
    return f


if __name__ == '__main__':
    problems, code = pk.build(SLUG, frame, META, ground='dark', n=FRAMES, speed_ms=SPEED)
    for version in ('face', 'art'):
        pk.key_frames(SLUG, (0, 8, 13, 18, 24, 30, 36, 42), version)
        pk.every_frame(SLUG, version)
    pk.panel_view(SLUG, (0, 14, 26))
    pk.finish(problems, code)
