"""moose-fireweed: Moose in the Fireweed, the third of Alaska. A hillside blazing with fireweed rolls down from the left
to a valley where a silver river winds between dark spruce, under a far range of blue rock and snow in gold morning
light. One bull moose, whole and side on, stands chest-deep in the flowers in the middle distance, and tall spikes of
fireweed frame the left side.

The story, once a loop: a slow breeze passes over the hill as one wide wave of lighter pink, and the tall spikes bow to
it. The moose browses with its head low, flicks an ear at a fly, then lifts its head with a flower spike hanging from
its mouth and holds still. It chews twice, looks out across the valley while two small birds cross low over the river,
and lowers its head again. Seed fluff drifts by, each tuft lighting a pixel once.

The face is the same hill a few rows lower under a lower range, so that the moose's antlers stay below the clock's
space. The breeze moves between pinks close together and crosses each pixel once a loop; every pose of the moose lasts
three frames or more."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alaska_kit as ak  # noqa: E402
from alaska_kit import N, ease, mix, noise, tone, vnoise  # noqa: E402

SLUG = 'moose-fireweed'
META = {"title": "Moose in the Fireweed", "category": "nature",
        "description": "A bull moose browses chest-deep in a hillside of pink fireweed above a winding silver river. "
                       "#alaska #moose #pixelart"}
ak.register_ramps({'ak_moose_range': ak.make_ramp(['#34508A', '#4E70A8', '#7C9AC4', '#AEC2DA', '#DCE0E4'])})     # blue rock
LOWER = 4                                               # the face's hill lies this much further down


def low(art):
    return 0 if art else LOWER


def pink(s):
    return tone('ak_fireweed', s)


# ---- the moose, facing right. R the sun's rim, l light, m middle, d dark, k darkest; p P pale legs, light and shaded;
# antlers in velvet: V rim, a light, b shade; e eye, n nose, t muzzle, o ear's inside

MOOSE = {'R': '#F0B868', 'l': '#8A5638', 'm': '#683C2C', 'd': '#482824', 'k': '#2E1A20', 'p': '#D0B090', 'P': '#96745E',
         'V': '#FBDC9C', 'a': '#C68E58', 'b': '#8C5C3C', 'e': '#140C14', 'n': '#2A1A20', 't': '#9C7050', 'o': '#D8A47C'}
BODY = [".......RRRRR..",
        "......RlllllR.",
        "..RRRRlllllll.",
        ".Rllllllllllll",
        "Rlllllllllllmm",
        "Rllmmmlllllmmm",
        "lmmmmmmllmmmmm",
        "mmmmmmmmmmmmmm",
        ".mmmddddmmmmd.",
        ".dmmd...dmmdd.",
        ".pPdk...pPdk..",
        ".pPdk...pPdk..",
        ".pPdk...pPdk..",
        ".pPdk...pPdk.."]
UP = ["V.........V..",
      "aV.V.V.V.aV..",
      "aaVaVa.aVaa..",
      "baaaab.aaaa..",
      ".baaab.baab..",
      "..bbbaabbb...",
      "..oobRRRb....",
      "...dllllR....",
      "..mlelllRR...",
      ".mmmlllllRR..",
      ".mmmddllllt..",
      ".mmm.ddllttt.",
      ".mmm.dd.lttt.",
      ".mmm.d..lttnt",
      "..m.....kttt.",
      "..........k.."]
MID = ["V.........V..",
       "aV.V.V.V.aV..",
       "aaVaVa.aVaa..",
       "baaaab.aaaa..",
       ".baaab.baab..",
       "..bbbaabbb...",
       ".oodbRRRb....",
       "mmmdllllR....",
       "mmmlelllRR...",
       "mmmmlllllRR..",
       "mmmmddllllt..",
       ".mmm.ddllttt.",
       ".mmm.dd.lttt.",
       "..mm.d..lttnt",
       "........kttt.",
       "..........k.."]


def ear_up(rows):
    """The same head with its ear pricked up behind the antlers; it lies level otherwise."""
    rows, at = list(rows), rows[6].index('oo')
    rows[4], rows[5] = [rows[j][:at - 1] + ch + rows[j][at - 1 + len(ch):] for j, ch in ((4, 'o'), (5, 'oo'))]
    rows[6] = rows[6].replace('oo', 'dd')
    return rows


# a spike of fireweed hanging from the mouth, whole, then bitten shorter: f petals, F lit, c lightest, q buds, g stem
FLOWER = {'f': pink(6.0), 'F': pink(8.4), 'c': pink(10), 'g': '#2E5E3C', 'q': pink(3.6)}
HELD = [["gg.FF....", ".ggfFfF..", "..fFcfFF.", "..qfFfcF.", "...qqfFfq", ".....qqfq", ".......qq", "........q"],
        ["gg.F.", ".ggfF", "..fFc", "...qf"],
        ["gg.", ".gf"]]

# (first frame, head, its shift from the body, is the ear up, how much flower is left: 0 whole, None none, jaw dropped)
HEAD_UP, HEAD_MID, HEAD_LOW = (10, -10), (11, -6), (11, -3)
STORY = [(0, MID, HEAD_LOW, False, None, 0),
         (6, MID, HEAD_LOW, True, None, 0),          # a fly
         (9, MID, HEAD_LOW, False, None, 0),
         (14, MID, HEAD_MID, False, 0, 0),
         (17, UP, HEAD_UP, False, 0, 0),           # the key moment, held still
         (24, UP, HEAD_UP, False, 1, 1),           # chews
         (27, UP, HEAD_UP, False, 1, 0),
         (30, UP, HEAD_UP, False, 2, 1),           # and again
         (33, UP, HEAD_UP, True, None, 0),           # looks out over the valley
         (42, MID, HEAD_MID, False, None, 0),
         (45, MID, HEAD_LOW, False, None, 0)]
MOOSE_X, MOOSE_Y = 18, 34                             # the body's top left in the art version


def moose(f, worth, k, art):
    _, head, (hx, hy), pricked, left, jaw = [s for s in STORY if s[0] <= k][-1]
    x, y = MOOSE_X, MOOSE_Y + low(art)
    ak.place(f, worth, BODY, MOOSE, x, y)
    head = ear_up(head) if pricked else list(head)
    if jaw:                                             # the lower jaw drops, and the flower with it
        head[-1] = '........kkk..'
    ak.place(f, worth, head, MOOSE, x + hx, y + hy, eyes='e', head='nto')
    if left is not None:
        ak.place(f, worth, HELD[left], FLOWER, x + hx + 11, y + hy + 14 + jaw, head='fFcgq')


# ---- the land

def crest(x, art):
    """The hill's edge: high on the left, rolling down to the valley on the right."""
    return 32 + 14.5 * ease((x + 6) / 78) + 3.5 * (x / 63) ** 2 + 1.0 * math.sin(x / 6.5) + low(art)


# the drifts, far to near: (row the edge starts at, how far it falls to the right, its roll, pink steps at edge and foot)
DRIFTS = [(0, 1.0, 0.0, (8.4, 6.0)), (5, 0.9, 1.2, (7.9, 5.0)), (9.5, 0.75, 2.6, (7.6, 4.0)), (19, 0.42, 4.1, (6.6, 2.8))]


def edge(i, x, art):
    if i == 0:
        return crest(x, art)
    down, fall, roll, _ = DRIFTS[i]
    return 33 + down + 17 * fall * ease((x + 6) / 78) + 1.7 * math.sin(x / (7.5 + i) + 2.1 * roll) + low(art)


def spikelet(x, y, h, s):
    """A small far spike as ramp steps: a pale tip, a lit left side and a shaded right."""
    out = {(x, y - h + 1): s + 1.0}
    for j in range(1, h):
        out[(x, y - h + 1 + j)] = s + 0.5
        if j > 1:
            out[(x + 1, y - h + 1 + j)] = s - 0.7
            if h > 4:
                out[(x - 1, y - h + 1 + j)] = s + 0.9
    return out


def field(i, art):
    """Drift i as {(x, y): step on the fireweed ramp}."""
    out, (top, foot) = {}, DRIFTS[i][3]
    for x in range(N):
        e = edge(i, x, art)
        for y in range(max(0, round(e)), N):
            down = (y - e) / 9
            patch = vnoise(x, y * 1.8, (8.0, 5.0), 21 + i) - 0.5
            out[(x, y)] = max(foot, top + (foot - top) * down + 1.6 * patch)
    tall = (2, 3, 4, 6)[i]
    for row in range(0, 12, (3, 4, 5, 6)[i]):                 # spikes in loose ranks, far to near
        x = -1 + (row * 5 + i * 3) % 4
        while x < N:
            y = round(edge(i, x, art) + row + 1.6 * noise(x, row, 31 + i))
            s = top + (foot - top) * row / 11 + 0.8 * (vnoise(x, y * 1.8, (8.0, 5.0), 21 + i) - 0.5)
            for p, v in spikelet(x, y, tall, s).items():
                if 0 <= p[0] < N and 0 <= p[1] < N:
                    out[p] = v
            x += round((3, 4, 5, 6)[i] * (0.8 + 0.7 * noise(x, row, 41 + i)))
    if i == 2:                                                # taller ones round the moose's legs, one clump before each pair
        for x, h, v in ((16, 4, 7.4), (20, 7, 7.8), (22, 5, 7.2), (25, 4, 7.6), (28, 6, 7.5), (31, 4, 7.2), (34, 5, 7.8)):
            out.update(spikelet(x, round(edge(i, x, art)) + 2, h, v))
    return out


RIVER = {True: [(38, 25.5, 0.5), (46, 26.5, 0.8), (49, 28, 1.0), (41, 29.6, 1.3), (38, 31.5, 1.6), (46, 33.6, 1.9), (54, 36, 2.3),
                (51, 39, 2.8), (43, 42.5, 3.4), (46, 47, 4.5)]}
RIVER[False] = [(x, y + LOWER, w) for x, y, w in RIVER[True]]
SHORE = 25


def valley(f, art):
    dy = low(art)
    top = SHORE + dy
    for y in range(top, N):
        for x in range(N):
            d = (y - top) / 16
            patch = vnoise(x, y * 2.4, (9.0, 5.0), 51) - 0.5
            f[(x, y)] = ak.hazed(tone('ak_grass', 7.6 - 1.6 * d + 2.2 * patch), 0.42 - 0.3 * d, '#F0E4BC')
    pts = RIVER[art]
    way = ak.curve([p[:2] for p in pts], 10)
    for i, (x, y) in enumerate(way):
        w = pts[min(len(pts) - 1, i // 10)][2]
        for px in range(math.floor(x - w * 1.5), math.ceil(x + w * 1.5) + 1):
            for py in range(math.floor(y - w / 2), math.ceil(y + w / 2) + 1):
                if abs(px - x) <= w * 1.5 and abs(py - y) <= max(0.5, w / 2) and (px, py) in f and py >= top:
                    f[(px, py)] = mix('#C4DCE8', '#F8F6EA', ease((54 - px) / 20))


def behind(art):
    """Sky, range, forest and valley, and the pixels of the near trees."""
    dy, f = low(art), ak.ground(ak.SKIES['gold morning'])
    shore = SHORE + dy
    if art:
        for (x, y), c in list(f.items()):
            f[(x, y)] = mix(c, '#FFF6D0', 0.7 * max(0, 1 - math.hypot(x + 2, (y - 12) * 1.2) / 36) ** 1.3)
        far = ak.far_range([(2, 15), (19, 11), (34, 5), (49, 10), (61, 13)], shore, snowline=15, air=(0.0, 0.4), slope=0.76,
                              haze='#D4DEE4', rock='ak_moose_range', seed=7)
        # below the summits each row slips a pixel or two, or two mountains would meet along an upright line
        ak.lay(f, {(x, y): far.get((min(N - 1, max(0, x + round((y > 12) * (5 * vnoise(y, 0, 3.0, 9) - 2.5)))), y), c)
                   for (x, y), c in far.items()})
    else:
        ak.lay(f, ak.far_range([(3, 16), (23, 26), (32, 25), (41, 26), (60, 15)], shore, snowline=24, air=(0.0, 0.4), slope=0.5,
                              haze='#D4DEE4', rock='ak_moose_range', seed=4))
    valley(f, art)
    ak.lay(f, ak.spruces(0, 63, shore + 1, 2, 4, gap=2, seed=5, far=0.35, haze='#C0CCC0', tones=(1.8, 5), floor=1))
    ak.lay(f, ak.spruces(24, 34, 28 + dy, 3, 5, gap=3, seed=24, far=0.2, haze='#C0CCC0', tones=(1.2, 5), floor=2))
    stand = {}                                          # the near trees on the right, which hide a bird behind them
    for x0, x1, base, lo, hi, far in ((49, 64, 30, 4, 7, 0.14), (56, 64, 35, 7, 10, 0.06)):
        stand.update(ak.spruces(x0, x1, base + dy, lo, hi, gap=3, seed=x0, far=far, haze='#C0CCC0', tones=(1.2, 5), floor=4))
    stand.update(ak.spruces(57, 64, 48 + dy, 14, 19, gap=4, seed=8, tones=(0.8, 4.8), floor=12))
    ak.lay(f, stand)
    return f, set(stand)


# ---- the tall spikes in front: s stem, g G leaves, B b buds, P p q petals lit, middle and shaded, c the pale heart

TALL = ["...b...",
        "...B...",
        "...Bb..",
        "..BB...",
        "..Bbb..",
        "..BBb..",
        ".BBb...",
        "..PBbb.",
        ".PPbB..",
        ".PpqBb.",
        "PPPpPq.",
        "PcpPppq",
        ".PppPcq",
        "PPpqpp.",
        "PPcpPpq",
        ".pPPpcq",
        "PPppPp.",
        "PcpqPpq",
        ".PPpcqq",
        "..Ppqq.",
        ".Pqspq.",
        "...s...",
        "GG.s...",
        ".GGs.gg",
        "..Gsgg.",
        "...sg..",
        "G..s...",
        "GG.s...",
        ".GGs..g",
        "..Gs.gg",
        "...sgg.",
        "...sg..",
        "GG.s...",
        ".GGs...",
        "..Gs.gg",
        "...sgg.",
        "G..sg..",
        "GG.s...",
        ".GGs..g",
        "..Gs.gg",
        "...sgg.",
        "...sg..",
        "GG.s...",
        ".GGs...",
        "..Gs.gg",
        "...sgg."]
SPIKE = {'s': '#7C3448', 'G': '#86A44C', 'g': '#3C6A40', 'B': pink(4.6), 'b': pink(2.8), 'P': pink(8.0), 'p': pink(6.2),
         'q': pink(4.4), 'c': pink(10)}
# (x, tip's row, rows left out of the flower head, so a smaller spike)
FRAME = {True: [(11, 38, (2, 6, 9, 13, 15, 16, 19)), (5, 26, (2, 6, 13, 16)), (-1, 12, ()), (56, 47, (2, 6, 9, 13, 15, 16, 19))],
         False: [(11, 42, (2, 6, 9, 13, 15, 16, 19)), (5, 31, (2, 6, 13, 16)), (-1, 19, ()), (56, 50, (2, 6, 9, 13, 15, 16, 19))]}


def breeze(k, x, y):
    """How strongly the breeze is on a pixel, 0..1: one wide band, over the hill from left to right."""
    at = -26 + 4.4 * (k - 2)
    u = (x + 0.35 * (y - 32) - at) / 22
    return math.cos(math.pi * u / 2) ** 2 if abs(u) < 1 else 0.0


def spikes(f, worth, k, art):
    for x, tip, cut in FRAME[art]:
        bow = breeze(k, x, tip) > 0.45
        for j, row in enumerate(ak.shrunk(TALL, drop_rows=cut)):
            lean = bow * (j < 9)
            for (i, _), ch in ak.sprite([row], {c: c for c in SPIKE}).items():
                p = (x + i + lean, tip + j)
                if p in f:
                    f[p] = SPIKE[ch]
                    worth[p] = ak.BODY


# ---- small lives: two birds low over the valley, and seed fluff

BIRD = {'k': '#3A3444'}
WINGS = (["k...k", ".kkk."], [".kkk.", "k...k"])


def birds(f, k, art, trees):
    """They come out from behind the spruces on the right, pass behind the moose and leave by the tall spikes."""
    for start, y in ((26, 27), (28, 30)):
        i = (k - start) // 2
        x = 60 - 6 * i
        if i >= 0 and not 24 < x < 42:                  # whole or not at all: a wing beside the antlers looks like a twig
            for (a, b), c in ak.sprite(WINGS[i // 2 % 2], BIRD, x, y + low(art)).items():
                if 8 < a < N and b < crest(a, art) - 1 and (a, b) not in trees:
                    f[(a, b)] = c


FLUFF = [(4, 12, 46, 1.5, -0.7, 9), (12, 34, 56, 1.6, -0.5, 10), (20, 6, 58, 1.4, -0.4, 9), (30, 24, 60, 1.7, -0.6, 8)]


def fluff(f, worth, k, art):
    for start, x0, y0, vx, vy, steps in FLUFF:
        i = (k - start) // 2
        if 0 <= i < steps:
            p = (round(x0 + 1.4 * vx * i), round(y0 + 1.4 * vy * i + 0.8 * math.sin(i)) + low(art))
            if p in f and p[1] > 28 + low(art) and p not in worth:
                f[p] = mix(f[p], '#FFF6E4', 0.9 if 0 < i < steps - 1 else 0.5)


_STILL = {}


def frame(k, art):
    if art not in _STILL:
        _STILL[art] = *behind(art), [field(i, art) for i in range(len(DRIFTS))]
    still, trees, fields = _STILL[art]
    f, worth = dict(still), {}
    birds(f, k, art, trees)
    for i, drift in enumerate(fields):
        if i == 2:
            moose(f, worth, k, art)
        for p, s in drift.items():
            f[p] = pink(s + 1.5 * breeze(k, *p))
            worth.pop(p, None)
    fluff(f, worth, k, art)
    spikes(f, worth, k, art)
    return f, worth


KEYS = [0, 6, 14, 18, 24, 32, 34, 42]

if __name__ == '__main__':
    problems, code = ak.build(SLUG, frame, META, text='dark')
    ak.review(SLUG, KEYS)
    ak.finish(problems, code)
