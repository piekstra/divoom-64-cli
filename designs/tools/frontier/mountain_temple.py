"""mountain-temple: Mountain Temple, Film II: Frontier and Adventure (2027-04-06).

The picture. The stone courtyard of a mountain temple, high among misty peaks, early on a
pale morning. Layers of peaks fall away behind it, each paler than the one before, their
crests crisp and their feet lost in mist; a low sun stands behind them, a soft pale disc
in the haze over the far ridges. Crags rise at the panel's sides, dark rock with pines
clinging to their ledges, flat pads of needles on twisted trunks. On the left stands the
gate hall: a sweeping roof of slate-blue tiles with upturned eaves, a shadowed bracket
band, red-lacquered pillars, warm ochre plaster bays with lattice windows, and its central
opening dim inside, a strip of mist showing through its far doors. On the right stands the bell pavilion: a smaller
curved roof on red posts, a dark beam under it, and hanging from the beam a large bronze
bell with a green patina, and beside it a wooden striker log hung on two ropes. Between
them a low stone balustrade edges the terrace, and beyond it the view drops into the
mist. In front, on the flagstones, four students in plain undyed robes with dark sashes
practise the same form in unison, facing the bell, their short shadows falling toward us.
No characters, crests or marks anywhere; no real temple's plan, no film's figures.

The loop, 48 frames at 200 ms (9.6 s), calm and seamless. The students move through one
slow form together: they stand ready, drop into a front stance with fists at the hips,
punch, return to the stance, kick, return to the stance and stand ready again, each pose
held 8 frames (1.6 s). The striker is drawn back a pixel, touches the bell, and the bell
swings a pixel on its beam (its crown stays, its lip moves), holds, returns, swings a
pixel back, and settles: once a loop. Mist drifts slowly between the ranges in wide soft
bands, each pixel rising and fading once (frontier_kit.mist, veil_problems). The pines'
outer pads stir a pixel, held.

The face. The clock and date sit on the deep morning blue over x 12-52, y 4-24, which is
still. The far ranges, the roofs and the students sit below row 26; only the crags and
their pines (x 0-11, 53-63) rise higher, and they move only at x 0-9 and 55-63.

The art version is the same morning with the whole sky open: a tall far peak rises in
the middle into the haze with mist across its flanks, the side crags stand higher, and
the bell pavilion is larger, its bell a third bigger with a round striking boss; the pale
sun stands clear of the peaks at the right.

Helpers of this design that the kit could take: ridge() (a mountain range's crest as the
lowest of a few peaks' slopes with a little jag) and range_layer() (one range painted
crisp at its crest and fading into the mist below it, aerial with distance).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frontier_kit as fk  # noqa: E402
from frontier_kit import N, mix, noise, hexof, contrast, rgb  # noqa: E402
from paint_kit import near_calm  # noqa: E402

SLUG = 'mountain-temple'
FRAMES = 48
SPEED = 200
META = {"title": "Mountain Temple", "category": "creative",
        "description": "Students practise a martial form in unison in the stone courtyard of a mountain "
                       "temple as the bronze bell swings and mist drifts between the peaks. "
                       "#kungfu #film #pixelart"}

# ---- this design's own materials

fk.register_ramps({
    # red lacquer on pillars and posts, softened by the morning
    'fr_temple_lacquer': fk.make_ramp(['#2A1216', '#5E2020', '#94352A', '#C25E40', '#E8966C']),
    # cast bronze: deep olive shade, warm lit face
    'fr_temple_bronze': fk.make_ramp(['#16160E', '#3A3420', '#6A5A30', '#A08848', '#E0C67E']),
    # pine needles: blue-black in shade, sage where the light catches the pads' tops
    'fr_temple_pine': fk.make_ramp(['#0E1618', '#1A2E2C', '#2C4A3C', '#4C6E50', '#90A680']),
    # roof tiles: slate blue-grey
    'fr_temple_tile': fk.make_ramp(['#14161E', '#262A38', '#3E4656', '#66707E', '#A8B0B8']),
})

PATINA = '#5E8070'
MIST = '#F4EEE2'
SUN_GLOW = '#FFF3DA'

# The morning sky: the kit's day sky behind the text (rows 0-25 the same, so the clock reads
# as on SKY_DAY), then a soft blue easing into a pale misty cream below the text.
STOPS = [(0, '#123A78'), (12, '#1A4A8E'), (25, '#24589C'), (28, '#5E84B0'), (32, '#A6B6C6'),
         (37, '#DAD6CC'), (46, '#EEE4D2'), (63, '#F2E8D6')]


def layout(art):
    """Where things are in each version. far, mid: the two ranges behind the temple, each a list
    of peaks (x, top row, slope); crag_l, crag_r: the near crags at the sides, each a list of
    (row, inner edge column) down their sun-facing side, with the row their top starts."""
    if not art:
        return dict(sun=(33.5, 28.5, 1.8), glow=(33, 33, 9),
                    far=[(22, 30, 0.9), (31, 27.5, 1.1), (40, 29, 0.8), (49, 31, 0.9)],
                    mid=[(25, 34, 1.0), (36, 35, 0.7), (44, 32, 1.1)],
                    crag_l=[(1, 3), (3, 4), (6, 5), (9, 6), (12, 7), (14, 7), (15, 9), (20, 10), (25, 11), (40, 11)],
                    crag_r=[(4, 60), (6, 59), (9, 58), (13, 57), (16, 57), (17, 55), (22, 54), (27, 53), (40, 53)],
                    pine_l=(0, 0), pine_r=(0, 0),
                    pav=dict(x0=44, x1=63, ridge=30, eave=34, beam=37, base=46, bell_x=55, bell=0),
                    mist_bands=[(10, 30, 54, 34, 4, 0.22, 3), (0, 37, 63, 41, 6, 0.3, 6)])
    return dict(sun=(45.5, 16.5, 2.2), glow=(45, 17, 15),
                far=[(18, 24, 0.9), (29, 9, 1.35), (38, 17, 1.0), (50, 25, 0.8)],
                mid=[(21, 21, 1.8), (27, 30, 1.0), (36, 28, 1.2), (43, 22, 1.9)],
                crag_l=[(-1, 3), (2, 5), (5, 6), (8, 7), (12, 8), (14, 8), (15, 10), (20, 11), (25, 12), (40, 12)],
                crag_r=[(0, 60), (3, 59), (6, 58), (10, 57), (13, 57), (14, 55), (19, 54), (24, 53), (40, 53)],
                pine_l=(1, -1), pine_r=(0, -3),
                pav=dict(x0=39, x1=63, ridge=23, eave=29, beam=32, base=46, bell_x=52, bell=1),
                mist_bands=[(14, 15, 50, 20, 4, 0.22, 4), (0, 29, 63, 33, 6, 0.24, 5),
                            (0, 37, 63, 41, 6, 0.3, 6)])


def sky_colour(x, y, L):
    c = fk.sky_colour(STOPS, y)
    gx, gy, gr = L['glow']
    d = math.hypot(x - gx, (y - gy) * 1.3)
    if d < gr:
        c = mix(c, SUN_GLOW, 0.7 * (1 - d / gr) ** 1.6)
    return c


# ---- mountains

def ridge(x, peaks, seed, jag=1.2):
    """A range's crest at column x: the lowest of its peaks' slopes, each (x, top, slope), with
    a jag at two scales so the crest is rock, not a ruler."""
    top = min(t + s * abs(x + 0.5 - px) for px, t, s in peaks)
    return top + jag * (noise(x // 3, 0, seed) - 0.5) + 0.5 * jag * (noise(x, 1, seed) - 0.5)


def range_layer(f, L, peaks, seed, colour, fade, depth, art, haze=0.8):
    """One range of peaks: crisp at its crest in `colour`, fading over `depth` rows below it
    into the mist (up to `haze`), the whole faded `fade` toward the sky (the further, the
    paler). The crest's side toward the sun catches a thin pale rim. On the face its crest
    stays below row 26 over the clock's columns."""
    sx = L['sun'][0]
    for x in range(N):
        top = ridge(x, peaks, seed)
        if not art and 10 <= x <= 54:
            top = max(top, 26.0)
        prev, nxt = ridge(x - 1, peaks, seed), ridge(x + 1, peaks, seed)
        toward = (nxt < prev) if x < sx else (prev < nxt)
        span = max(depth, 0.6 * (40 - top))      # a tall peak fades over more of its height
        for y in range(max(0, int(math.ceil(top))), N):
            t = fk.smoothstep((y - top - 0.25 * span) / span)
            c = mix(colour, MIST, haze * t)
            if y - top < 1.0 and not toward:
                c = mix(c, SUN_GLOW, 0.35)
            f[(x, y)] = mix(c, sky_colour(x, y, L), fade)


def _edge(spec, y):
    """The inner edge column of a crag at row y, from its (row, column) points; None above it."""
    if y < spec[0][0]:
        return None
    for (y0, x0), (y1, x1) in zip(spec, spec[1:]):
        if y0 <= y <= y1:
            return x0 + (x1 - x0) * (y - y0) / max(1, y1 - y0)
    return spec[-1][1]


def crag(f, spec, left, seed):
    """A near crag at a panel side: dark rock, the face toward the sun lit along its edge, split
    by ledges and fissures, its foot lost in mist."""
    for y in range(0, 46):
        e = _edge(spec, y)
        if e is None:
            continue
        e += 0.8 * (noise(y // 2, 3, seed) - 0.5)
        xs = range(0, int(round(e)) + 1) if left else range(int(round(e)), N)
        for x in xs:
            d = abs(x - e)                       # distance in from the lit edge
            lit = 3.0 + 0.9 * (noise(x // 2, y // 3, seed) - 0.5)
            if d < 1.5:
                lit += 2.6
            elif d < 3.0:
                lit += 1.2
            if (y + (x // 3) * 2) % 6 == 0 and d > 1:
                lit -= 1.1                       # ledges
            if (x * 5 + y // 5) % 9 == 0 and d > 2:
                lit -= 0.9                       # fissures
            c = mix(hexof('fr_stone', lit), '#4A5A7A', 0.25)
            t = fk.smoothstep((y - 28) / 14.0)
            f[(x, y)] = mix(c, MIST, 0.8 * t)


# ---- pines

def pine(f, x0, y0, pads, trunk, stir=0, stir_pads=()):
    """A pine clinging to rock: a twisted trunk (list of pixels) and flat pads of needles,
    each (cx, cy, half-width), darker underneath, sage on top. stir shifts the listed pads 1 px."""
    bark, bark_lt = hexof('fr_hide', 1.6), hexof('fr_hide', 3.4)
    for i, (x, y) in enumerate(trunk):
        f[(x0 + x, y0 + y)] = bark_lt if i % 3 == 0 else bark
    for j, (cx, cy, hw) in enumerate(pads):
        dx = stir if j in stir_pads else 0
        for x in range(int(cx - hw), int(cx + hw) + 1):
            taper = abs(x - cx) / max(1, hw)
            f[(x0 + x + dx, y0 + cy)] = hexof('fr_temple_pine', 5.8 - 1.2 * taper)
            if taper < 0.85:
                f[(x0 + x + dx, y0 + cy + 1)] = hexof('fr_temple_pine', 2.6)
            if taper < 0.5:
                f[(x0 + x + dx, y0 + cy - 1)] = hexof('fr_temple_pine', 7.2)


# ---- the gate hall

def gate_hall(f, art):
    """The gate hall at the left, x 0-23: a hip-and-gable roof of slate tiles with upturned
    eaves, a shadowed bracket band, red pillars, ochre plaster bays with lattice windows, and
    the central opening, dim, with mist showing through the far doors."""
    ridge_y, eave_y = 28, 34
    # roof: ridge, then courses widening down to the eave
    for y in range(ridge_y, eave_y + 1):
        t = (y - ridge_y) / (eave_y - ridge_y)
        half = 8.5 + 4.0 * t ** 1.4
        cx = 11.5
        for x in range(int(cx - half), int(cx + half) + 1):
            if y == ridge_y:
                c = hexof('fr_temple_tile', 2.0)
            else:
                s = 4.6 - 1.4 * t + (0.9 if x % 2 == 0 else 0)
                if x >= cx + 2:
                    s += 0.8                     # the side toward the sun
                c = hexof('fr_temple_tile', s)
            f[(x, y)] = c
    # ridge cap and its upturned ends
    for x in range(3, 21):
        f[(x, ridge_y - 1)] = hexof('fr_temple_tile', 1.4)
    for (x, y) in ((2, ridge_y - 2), (3, ridge_y - 2), (20, ridge_y - 2), (21, ridge_y - 2)):
        f[(x, y)] = hexof('fr_temple_tile', 1.4)
    # the eave's lit lip and its upturned corners
    for x in range(-1, 25):
        f[(x, eave_y)] = hexof('fr_temple_tile', 8.0 if x > 11 else 6.8)
    for (x, y) in ((23, eave_y - 1), (24, eave_y - 2), (0, eave_y - 1), (-1, eave_y - 2)):
        f[(x, y)] = hexof('fr_temple_tile', 7.4)
    # the bracket band in shadow, with lacquer and teal block ends
    for x in range(0, 24):
        f[(x, eave_y + 1)] = '#1C1A22'
        f[(x, eave_y + 2)] = hexof('fr_temple_lacquer', 1.6) if x % 3 else '#2E5A56'
    # the front: plaster bays, pillars, opening
    for y in range(eave_y + 3, 46):
        for x in range(1, 23):
            f[(x, y)] = hexof('fr_sand', 6.4 + (0.5 if x > 11 else 0)) if y > eave_y + 4 else hexof('fr_sand', 3.6)
    for x0 in (3, 16):                           # lattice windows
        for y in range(39, 44):
            for x in range(x0, x0 + 4):
                f[(x, y)] = hexof('fr_wood', 1.8) if (x + y) % 2 else hexof('fr_wood', 4.0)
        for x in range(x0, x0 + 4):
            f[(x, 44)] = hexof('fr_wood', 5.0)
    for y in range(eave_y + 3, 46):              # the opening: the hall's dim inside, and
        for x in range(9, 14):                    # through the far doors a strip of mist
            f[(x, y)] = '#2A2430' if y < eave_y + 5 or x in (9, 13) else ('#D8D2C6' if x == 11 else '#4A4450')
    for x in range(9, 14):
        f[(x, eave_y + 3)] = hexof('fr_wood', 2.0)
    for px in (1, 8, 14, 22):                    # pillars
        for y in range(eave_y + 3, 46):
            f[(px, y)] = hexof('fr_temple_lacquer', 5.4 if px > 11 else 4.2)
    # the stone plinth and steps
    for x in range(0, 24):
        f[(x, 46)] = hexof('fr_stone', 8.0)
        f[(x, 47)] = hexof('fr_stone', 4.6)
    for x in range(8, 16):
        f[(x, 48)] = hexof('fr_stone', 7.6)
        f[(x, 49)] = hexof('fr_stone', 4.4)


# ---- the bell pavilion

def pavilion_still(f, P):
    """The bell pavilion: a curved roof on red posts, a beam, a stone base. The bell and its
    striker are drawn each frame."""
    x0, x1, ridge_y, eave_y, beam, base = P['x0'], P['x1'], P['ridge'], P['eave'], P['beam'], P['base']
    cx = (x0 + x1 + 1) / 2
    w = (x1 - x0 + 1) / 2
    for y in range(ridge_y, eave_y + 1):
        t = (y - ridge_y) / (eave_y - ridge_y)
        half = w * (0.52 + 0.48 * t ** 1.5)
        for x in range(int(cx - half), int(cx + half) + 1):
            if y == ridge_y:
                c = hexof('fr_temple_tile', 2.0)
            else:
                s = 4.4 - 1.2 * t + (0.9 if x % 2 == 0 else 0) + (0.8 if x < cx - 2 else 0)
                c = hexof('fr_temple_tile', s)
            f[(x, y)] = c
    for x in range(int(cx - w * 0.52), int(cx + w * 0.52) + 1):
        f[(x, ridge_y - 1)] = hexof('fr_temple_tile', 1.4)
    l, r = int(cx - w * 0.52), int(cx + w * 0.52)
    f[(l - 1, ridge_y - 2)] = f[(r + 1, ridge_y - 2)] = hexof('fr_temple_tile', 1.4)
    for x in range(x0 - 1, x1 + 2):
        f[(x, eave_y)] = hexof('fr_temple_tile', 7.6 if x < cx else 6.6)
    f[(x0 - 1, eave_y - 1)] = f[(x0 - 2, eave_y - 2)] = hexof('fr_temple_tile', 7.4)
    for x in range(x0, x1 + 1):
        f[(x, eave_y + 1)] = '#1C1A22'
        for y in range(eave_y + 2, beam):
            f[(x, y)] = '#2A2630' if y == eave_y + 2 else '#3A3640'
    # the beam
    for x in range(x0 + 1, x1 + 1):
        f[(x, beam)] = hexof('fr_wood', 3.4)
        f[(x, beam + 1)] = hexof('fr_wood', 1.8)
    # posts
    for px in (x0 + 1, x1 - 1):
        for y in range(eave_y + 1, base):
            f[(px, y)] = hexof('fr_temple_lacquer', 5.2 if px == x0 + 1 else 3.8)
    # the base
    for x in range(x0 - 1, N):
        f[(x, base)] = hexof('fr_stone', 8.0)
        f[(x, base + 1)] = hexof('fr_stone', 4.6)


def bell_rows(big):
    """The bell's shape, crown to lip, as each row's half-width: a rounded crown, straight
    sides, a flared lip. `big` the art version's."""
    if big:
        return [1.5, 2.5, 3.5, 3.5, 3.5, 3.5, 3.5, 3.5, 3.5, 3.5, 4.5]
    return [1.5, 2.5, 2.5, 2.5, 2.5, 2.5, 3.5]


def bell_bands(big):
    """The rows of the bell's raised bands."""
    return (3, 7, 9) if big else (2, 5)


def bell(f, P, swing):
    """The bronze bell hanging from the beam's middle by an iron lug. It is lit from the left,
    where the sun is, and patinated green on its shaded side; raised bands ring it, and the
    art version's has a round striking boss. swing (-1, 0, 1): the bell pivots at its crown,
    so its lower half moves a pixel and the crown stays."""
    bx, top = P['bell_x'], P['beam'] + 2
    rows = bell_rows(P['bell'])
    bands = bell_bands(P['bell'])
    h = len(rows)
    f[(bx, top - 1)] = hexof('fr_iron', 2.0)
    for j, hw in enumerate(rows):
        cx = bx + 0.5 + (swing if j >= h * 0.55 else 0)
        for x in range(int(math.floor(cx - hw)), int(math.ceil(cx + hw))):
            u = (x + 0.5 - cx) / hw
            s = 6.0 - 2.4 * u - 1.2 * u * u + (0.8 if j == 0 else 0)
            if j in bands:
                s -= 1.5
            if j == h - 1:
                s -= 0.6
            c = hexof('fr_temple_bronze', s)
            if u > 0.1 and j not in bands:
                c = mix(c, PATINA, 0.4 * (u - 0.1) / 0.9)
            f[(x, top + j)] = c
    if P['bell']:
        for (dx, dy) in ((-2, 5), (-1, 5), (-2, 6), (-1, 6)):      # the boss, catching the light
            f[(bx + dx, top + dy)] = hexof('fr_temple_bronze', 8.6 if dy == 5 else 7.0)


def striker(f, P, pose):
    """The wooden striker log hung on two ropes from the beam, left of the bell: pose -1 drawn
    back a pixel, 0 at rest, 1 touching the bell."""
    bx, top = P['bell_x'], P['beam'] + 2
    rows = bell_rows(P['bell'])
    j = 5 if P['bell'] else 3
    y = top + j
    tip = int(math.floor(bx + 0.5 - rows[j])) - 2 + pose      # one clear pixel at rest
    length = 7 if P['bell'] else 5
    for rx in (tip - length + 2, tip - 1):
        for yy in range(P['beam'] + 2, y):
            f[(rx, yy)] = '#6A5A4A'
    for x in range(tip - length + 1, tip + 1):
        end = x in (tip - length + 1, tip)
        f[(x, y)] = hexof('fr_hide', 2.8 if end else 6.0)
        f[(x, y + 1)] = hexof('fr_hide', 2.0 if end else 3.8)


# ---- the terrace

def courtyard(f, L):
    """Flagstones from row 47 down, their joints in perspective toward a point behind the
    balustrade; the nearer, the darker; warm with the morning light, most far off."""
    vx, vy = 33.0, 30.0
    rows = [48, 50, 53, 57, 62]
    for y in range(47, N):
        t = (y - 47) / (N - 47)
        for x in range(N):
            s = 6.0 - 1.4 * t + 0.35 * (noise(x // 3, y // 2, 12) - 0.5)
            if y in rows:
                s -= 1.1
            else:
                course = sum(1 for r in rows if r < y)
                u = (x + 0.5 - vx) / (y + 0.5 - vy)
                if abs(((u * 3.0) + 0.5 * course) % 1.0 - 0.5) > 0.5 - 0.04 * (1 + t):
                    s -= 0.9
            # warm morning light, strongest far off
            c = mix(hexof('fr_stone', s), '#C8A878', 0.12 + 0.1 * (1 - t))
            f[(x, y)] = c


def balustrade(f, x0, x1):
    """A low stone balustrade along the terrace's back edge: rail, posts, the coping's lit top."""
    for x in range(x0, x1 + 1):
        f[(x, 43)] = hexof('fr_stone', 8.4)
        f[(x, 44)] = hexof('fr_stone', 5.0)
        f[(x, 47)] = hexof('fr_stone', 7.0)
        for y in (45, 46):
            post = (x - x0) % 4 == 0
            if post:
                f[(x, y)] = hexof('fr_stone', 6.4)
            elif y == 46:
                f[(x, y)] = hexof('fr_stone', 3.6)


def lantern(f, x0, base):
    """A stone lantern by the gate hall's steps: a cap with upturned corners, a firebox with
    dark openings, a post on a foot; lit on its right."""
    rows = ['..c..',
            'cCCCc',
            '.bdb.',
            '.bdb.',
            '.CCC.',
            '..p..',
            '..p..',
            '.FFF.']
    leg = {'c': hexof('fr_stone', 5.0), 'C': hexof('fr_stone', 7.4), 'b': hexof('fr_stone', 6.0),
           'd': '#2E2A30', 'p': hexof('fr_stone', 5.8), 'F': hexof('fr_stone', 4.8)}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in leg:
                c = leg[ch]
                if i >= 3 and ch in 'bpF':
                    c = hexof('fr_stone', 7.0)
                f[(x0 + i, base - len(rows) + 1 + j)] = c


# ---- the students

# Facing right (toward the bell), lit from the upper right-behind. h topknot, H hair, S face
# lit, s face shade/hand, R robe lit, r robe shade, B sash, L trousers, F shoes.
READY = ["...hh.....",
         "...HSS....",
         "...HSs....",
         "..rRRR....",
         "..rRRR....",
         "..rRRR....",
         "..sBBBs...",
         "..rRRR....",
         "..rRRR....",
         "...L.L....",
         "...F.F...."]
STANCE = ["..........",
          "...hh.....",
          "...HSS....",
          "...HSs....",
          "..rRRR....",
          "..rRRRs...",
          "..rBBB....",
          "..rRRRR...",
          ".LL...L...",
          "LL.....L..",
          "F......FF."]
PUNCH = ["..........",
         "...hh.....",
         "...HSS....",
         "...HSs....",
         "..rRRRRRs.",
         "..rRRR....",
         "..rBBB....",
         "..rRRRR...",
         ".LL...L...",
         "LL.....L..",
         "F......FF."]
KICK = ["...hh.....",
        "...HSS....",
        "...HSs....",
        "..rRRRs...",
        "..rRRR....",
        "..rRRR....",
        "..rBBBLL..",
        "..rRR..LLF",
        "...L......",
        "...L......",
        "..FF......"]
POSES = {'ready': READY, 'stance': STANCE, 'punch': PUNCH, 'kick': KICK}
FORM = ['ready', 'stance', 'punch', 'stance', 'kick', 'stance']
STUDENTS = (12, 22, 32, 42)          # sprite left columns
FOOT = 59                            # the students' feet
LEG = {'h': '#1A1416', 'H': '#241C1E', 'S': hexof('fr_skin', 6.6), 's': hexof('fr_skin', 4.6),
       'R': hexof('fr_cloth', 9.0), 'r': hexof('fr_cloth', 6.2), 'B': hexof('fr_hide', 2.2),
       'L': '#463A40', 'F': '#1E1A1E'}
SHADOW = '#3A3A56'


def student_pixels(pose, x0):
    rows = POSES[pose]
    y0 = FOOT - len(rows) + 1
    return {(x0 + i, y0 + j): ch for j, row in enumerate(rows) for i, ch in enumerate(row) if ch != '.'}


def students(f, pose):
    shadow = set()
    for x0 in STUDENTS:
        px = student_pixels(pose, x0)
        shadow |= fk.flat_shadow(px, x0 + 4.0, FOOT, toward=-1, length=4.0, rise=-2.0, squash=0.25,
                                 clip=lambda x, y: y > FOOT - 1)
    fk.lay_shadow(f, shadow, depth=0.35, tint=SHADOW)
    for x0 in STUDENTS:
        for q, ch in student_pixels(pose, x0).items():
            f[q] = LEG[ch]


# ---- the art version's sky

def sun(f, L):
    sx, sy, sr = L['sun']
    for y in range(int(sy - sr - 1), int(sy + sr + 2)):
        for x in range(int(sx - sr - 1), int(sx + sr + 2)):
            d = math.hypot(x + 0.5 - sx, y + 0.5 - sy)
            if d < sr + 0.5 and (x, y) in f:
                a = 0.75 if d < sr - 0.3 else 0.35
                f[(x, y)] = mix(f[(x, y)], '#FFF8E6', a)


# ---- composing

def compose_back(L, art):
    """Sky, sun and the far range: behind the first band of mist."""
    f = {(x, y): sky_colour(x, y, L) for x in range(N) for y in range(N)}
    sun(f, L)
    range_layer(f, L, L['far'], 4, '#62769C', 0.25, 9.0, art)
    return f


def compose_mid(f, L, art):
    """The nearer range, bluer and darker, with far pines along its crest."""
    range_layer(f, L, L['mid'], 5, '#3E4E70', 0.08, 9.0, art, haze=0.75)
    for x in (19, 23, 27, 41, 45, 48):
        top = int(math.ceil(ridge(x, L['mid'], 5)))
        if not art and 10 <= x <= 54:
            top = max(top, 26)
        for y in (top - 2, top - 1):
            if y >= 0 and (art or not near_calm(x, y)):
                f[(x, y)] = '#3E4E6A'
        if art or not near_calm(x - 1, top - 1):
            f[(x - 1, top - 1)] = '#46587A'


# The pines on the crags, in face coordinates: a trunk from its root on a ledge, and flat pads
# of needles (x, y, half-width). The pads listed in `stir` move a pixel, held.
PINE_L = dict(trunk=[(7, 15), (8, 14), (8, 13), (9, 12), (9, 11), (10, 10), (9, 9), (6, 13), (5, 12)],
              pads=[(9.5, 8, 2.6), (5, 11, 2.6), (10.5, 13, 1.4)], stir=(1,), way=1)
PINE_R = dict(trunk=[(56, 17), (55, 16), (55, 15), (54, 14), (54, 13), (55, 12), (55, 11), (57, 14), (58, 14)],
              pads=[(55, 10, 2.2), (59.5, 13, 2.6), (53.5, 16, 1.2)], stir=(1,), way=-1)


def compose_near(f, L, art, stir):
    crag(f, L['crag_l'], True, 7)
    crag(f, L['crag_r'], False, 8)
    for P, (ox, oy) in ((PINE_L, L['pine_l']), (PINE_R, L['pine_r'])):
        pine(f, ox, oy, P['pads'], P['trunk'], stir=stir * P['way'], stir_pads=P['stir'])


def compose_temple(f, L, art):
    balustrade(f, 23, L['pav']['x0'] - 1)
    gate_hall(f, art)
    pavilion_still(f, L['pav'])
    courtyard(f, L)
    lantern(f, 24, 49)


def clip_panel(f):
    return {p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N}


def paint(v):
    n, art = v.n, v.art
    L = layout(art)
    for y in range(N):
        for x in range(N):
            v.back.put(x, y, fk.C(sky_colour(x, y, L)))

    form = fk.held(n, FORM, 8, offset=0, speed_ms=SPEED)
    bell_pose = fk.held(n, [0, 1, 0, -1, 0], [8, 10, 12, 10, 8], offset=0, speed_ms=SPEED)
    strike = fk.held(n, [1, 0, -1], [6, 30, 12], offset=8, speed_ms=SPEED)
    stir = fk.held(n, [0, 1], [26, 22], offset=14, speed_ms=SPEED)

    keep = (lambda x, y: True) if art else (lambda x, y: not near_calm(x, y))
    veils = []
    for (x0, y0, x1, y1, count, peak, seed) in L['mist_bands']:
        vf = fk.veil_frames(fk.mist(n, (x0, y0, x1, y1), count, MIST, seed=seed, peak=peak,
                                    size=(8.0, 1.8), drift=0.22, rise=0.02), n, levels=5, keep=keep)
        bad = fk.veil_problems(vf, n)
        if bad:
            raise ValueError(f"{'art' if art else 'face'}: mist band {seed} breaks the veil rule: {bad[:3]}")
        veils.append(vf)

    still_back = compose_back(L, art)
    frames = []
    for k in range(n):
        f = dict(still_back)
        if art:
            f = fk.lay_veil(f, veils[0][k])
        f = fk.lay_veil(f, veils[-2][k])
        compose_mid(f, L, art)
        compose_near(f, L, art, stir[k])
        f = fk.lay_veil(f, veils[-1][k])
        compose_temple(f, L, art)
        striker(f, L['pav'], strike[k])
        bell(f, L['pav'], bell_pose[k])
        students(f, form[k])
        frames.append(clip_panel(f))
    fk.press(v, frames, 'temple', role='anim')


def text_on_face():
    """The clock's and date's lowest contrast on this design's own sky where they sit."""
    L = layout(False)
    cs = [sky_colour(x, y, L) for y in range(4, 26) for x in range(12, 53)]
    return (min(contrast(rgb(fk.TEXT[0]), rgb(c)) for c in cs), min(contrast(rgb(fk.TEXT[1]), rgb(c)) for c in cs))


if __name__ == '__main__':
    cl, dt = text_on_face()
    print(f'text on this sky: clock {cl:.1f}:1, date {dt:.1f}:1')
    _, problems, code = fk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    fk.review(SLUG, face_keys=(0, 8, 16, 32), art_keys=(0, 8, 16, 32))
    fk.crop_view(SLUG, (8, 46, 56, 62), (0, 8, 16, 24, 32, 40), 'face', scale=8, name='crop-students.png')
    fk.crop_view(SLUG, (42, 28, 63, 47), (0, 6, 8, 18, 30, 40), 'face', scale=10, name='crop-bell.png')
    fk.crop_view(SLUG, (36, 20, 63, 47), (0, 6, 8, 18, 30, 40), 'art', scale=10, name='crop-bell-art.png')
    fk.finish(problems, code)
