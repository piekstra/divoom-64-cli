import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from landkit import Grid, sprite, anim_sprite, frames_of, noise, smooth, FRAMES  # noqa: E402
from night_kit import (NightBuilder, color_sprite, twinkle, fit_palette, hexc, mix, rgb)  # noqa: E402

b = NightBuilder('koi-pond')
WATER = ("#1B5866", "#3E8E8A")      # deep and shaded far off, lighter and greener near the bank


def water_at(y):
    a, c = rgb(WATER[0]), rgb(WATER[1])
    return hexc([a[i] + (c[i] - a[i]) * y / 63 for i in range(3)])


# ---- the pond floor: faint pebbles and soft light ripples under the surface
floor = {}
for y in range(26, 58):
    for x in range(12, 54):
        v = smooth(x * 1.7 + y * 4.1, 3, 3.5)
        if v > 0.84 and noise(x, y, 5) < 0.3:
            floor[(x, y)] = mix(water_at(y), '#0E3A44', 0.22)
for x in range(64):
    for (y0, k) in [(30, 1), (40, 2), (52, 3)]:
        y = int(round(y0 + 1.5 * math.sin(x / 6.0 + k * 1.7)))
        if smooth(x, k, 4) > 0.55 and 26 <= y:
            floor[(x, y)] = mix(water_at(y), '#7CC6BC', 0.28)
fit_palette([floor], 10)
b.add(color_sprite(floor), 'bg')

# the art version: soft clouds reflected in the still water where the clock sat
refl = {}
for (cx, cy, rx, ry) in [(26, 9, 9, 2.4), (36, 8, 6, 2.0), (31, 18, 8, 2.0), (43, 16, 5, 1.6)]:
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
            if d <= 1:
                refl[(x, y)] = mix(water_at(y), '#9ED2CC', 0.42 * (1 - d) + 0.16)
fit_palette([refl], 8)
b.art(color_sprite(refl), 'bg')

# ---- the near bank: rounded stones and moss along the bottom, a mossy strip on the right
bank = Grid()
for x in range(64):
    top = 58 + 1.2 * math.sin(x / 4.0) + (noise(x // 3, 0, 8) - 0.5) * 1.5
    for y in range(int(round(top)), 64):
        bank.set(x, y, 'g')
for x in range(54, 64):
    top = 41 + (x - 54) * -0.4
    for y in range(int(round(top)), 64):
        bank.set(x, y, 'g')
STONES = [(3, 60, 3.2, 2.2), (10, 59, 2.6, 1.8), (19, 61, 3.0, 2.0), (27, 60, 2.2, 1.6), (37, 61, 3.4, 2.2),
          (46, 60, 2.6, 1.8), (53, 58, 3.0, 2.2), (59, 47, 4.2, 2.6), (56, 54, 2.6, 1.8), (62, 55, 2.4, 2.0)]
for (cx, cy, rx, ry) in STONES:
    bank.ellipse(cx, cy, rx, ry, 's')
for (x, y) in bank.lit():
    if bank.get(x, y) == 'g' and bank.get(x, y - 1) == '.':
        bank.set(x, y, 'G')
    if bank.get(x, y) == 's':
        if bank.get(x, y - 1) != 's' or bank.get(x - 1, y) != 's':
            bank.set(x, y, 'S')
        elif bank.get(x, y + 1) != 's' or bank.get(x + 1, y) != 's':
            bank.set(x, y, 'k')
    elif bank.get(x, y) == 'g':
        v = noise(x, y, 9)
        bank.set(x, y, 'G' if v < 0.12 else 'm' if v > 0.88 else 'g')
# the water's edge darkens where it meets the bank
edge = Grid()
for (x, y) in bank.lit():
    if bank.get(x, y - 1) == '.' and y - 1 >= 0:
        edge.set(x, y - 1, 'e')
    if bank.get(x - 1, y) == '.' and x >= 54:
        edge.set(x - 1, y, 'e')
b.add(sprite(edge, {"e": "#174C56"}), 'bg')
b.add(sprite(bank, {"g": "#4E7C3A", "G": "#6E9C4A", "m": "#3A5E2E", "s": "#9C9C90", "S": "#C6C6B8",
                    "k": "#6A6C64"}), 'deco')

# ---- the stone lantern on the right bank
LANTERN = [
    "....h....",
    "...hHh...",
    ".rRRRRRr.",
    "rRRRRRRrr",
    "..bwkwb..",
    "..bwkwb..",
    "..bbbbb..",
    ".cCCCCCc.",
    "...pPp...",
    "...pPp...",
    "...pPp...",
    "..cCCCc..",
    ".sSSSSSs.",
]
lant = Grid()
lant.blit(LANTERN, 54, 44 - len(LANTERN) + 1)
for (x, y) in [(55, 34), (61, 35), (56, 44)]:
    if lant.get(x, y) != '.':
        lant.set(x, y, 'M')
b.add(sprite(lant, {"h": "#9A988C", "H": "#D2D0C4", "r": "#8E8C80", "R": "#BDBBAE", "b": "#A8A69A",
                    "w": "#C9C7BA", "k": "#2E302C", "c": "#8A887C", "C": "#B4B2A6", "p": "#9C9A8E",
                    "P": "#C2C0B4", "s": "#7E7C72", "S": "#ACAA9E", "M": "#6E8C4A"}), 'deco')

# ---- the maple over the upper-left corner: layered tiers of red leaves, branches in the gaps
maple = Grid()
TIERS = [(5, 3, 6.5, 2.6), (1, 9, 4.0, 2.2), (8, 12, 4.0, 2.2), (3, 17, 5.0, 2.5), (9, 22, 3.0, 1.8),
         (13, 29, 6.0, 2.4), (3, 32, 4.5, 2.2)]
maple.line(0, 63, 2, 46, 't')
maple.line(1, 63, 3, 46, 't')
maple.line(3, 46, 5, 34, 'T')
maple.line(2, 46, 3, 36, 't')
for (cx, cy, rx, ry) in TIERS:
    maple.line(4, 36, int(cx), int(cy + ry * 0.6), 't')
for (cx, cy, rx, ry) in TIERS:
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            if y < 26 and x > 11:
                continue
            d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
            if d <= 1.0 + 0.35 * (noise(x, y, 3) - 0.5):
                up = (y - cy) / ry
                v = -up * 0.55 + noise(x, y, 6) * 0.5 - (x - cx) / rx * 0.15
                maple.set(x, y, 'y' if v > 0.55 else 'o' if v > 0.2 else 'm' if v > -0.25 else 'd')
MAPLE = {"t": "#4A3022", "T": "#6A4630", "d": "#7E1C1E", "m": "#BE302A", "o": "#E25A36", "y": "#F49A50"}
b.add(sprite(maple, MAPLE), 'deco')

# ---- lily pads with a notch, and one pink lotus
def pad(g, cx, cy, r, notch):
    for y in range(int(cy - r) - 1, int(cy + r) + 2):
        for x in range(int(cx - r * 1.3) - 1, int(cx + r * 1.3) + 2):
            dx, dy = (x - cx) / 1.3, (y - cy)
            if dx * dx + dy * dy <= r * r:
                a = math.atan2(dy, dx)
                if abs(((a - notch + math.pi) % (2 * math.pi)) - math.pi) < 0.35 and dx * dx + dy * dy > 0.8:
                    continue
                lit = (-dx - dy) / max(r, 1)
                g.set(x, y, 'P' if lit > 0.55 else 'p' if lit > -0.45 else 'q')


pads = Grid()
for (cx, cy, r, n) in [(15, 52, 2.6, 0.6), (21, 55, 1.8, 2.4), (8, 40, 2.2, -0.8), (47, 33, 2.4, 2.8),
                       (47, 54, 1.8, -2.0), (51, 39, 1.5, 1.2)]:
    pad(pads, cx, cy, r, n)
pads.blit([".f.", "fFf", ".f."], 46, 32)
pads.set(52, 39, 'F')
# two maple leaves afloat
pads.blit(["l.", "ll"], 35, 28)
pads.blit([".l", "l."], 38, 55)
b.add(sprite(pads, {"p": "#4E9A3E", "P": "#7CC456", "q": "#2E6A30", "f": "#F2A4C0", "F": "#FFE2EC",
                    "l": "#D8452E"}), 'deco')

# ---- the koi: an orange one and a white one with red patches, chasing round a slow loop
CX, CY, RX, RY = 31, 43, 10.0, 7.0
LEN = 10.0


def ell(t):
    return CX + RX * math.cos(t), CY + RY * math.sin(t)


def spine(t, wig):
    """Points every 0.5 px from the nose back along the loop, the tail swayed by `wig`."""
    pts = [ell(t)]
    a, s_ = t, 0.0
    while len(pts) < int(LEN * 2) + 3:
        x0, y0 = ell(a)
        a += 0.004
        x1, y1 = ell(a)
        s_ += math.hypot(x1 - x0, y1 - y0)
        if s_ >= 0.5 * len(pts):
            pts.append((x1, y1))
    out = []
    for i, (x, y) in enumerate(pts):
        s_ = i * 0.5
        if s_ > 5:
            j = min(i + 1, len(pts) - 1)
            nx, ny = pts[j][0] - pts[i - 1][0], pts[j][1] - pts[i - 1][1]
            ln = math.hypot(nx, ny) or 1
            f = (s_ - 5) / (LEN - 5)
            x += -ny / ln * wig * f
            y += nx / ln * wig * f
        out.append((x, y, s_))
    return out


def width(s_):
    prof = [(0, 1.6), (1, 2.8), (2.5, 3.3), (4.5, 3.1), (6, 2.3), (7.5, 1.5), (8.5, 1.1), (9, 1.0), (9.6, 2.6),
            (10.5, 3.0)]
    for (a, wa), (c, wc) in zip(prof, prof[1:]):
        if s_ <= c:
            return wa + (wc - wa) * (s_ - a) / (c - a)
    return 0


def koi(g, k, u, start, body, light, patch, fin):
    t = start - 2 * math.pi * u                     # clockwise round the loop
    wig = 0.8 * math.sin(2 * math.pi * u * 4 + start)
    sp = spine(t, wig)
    xs = [p[0] for p in sp]
    ys = [p[1] for p in sp]
    cells = {}
    for y in range(int(min(ys)) - 3, int(max(ys)) + 4):
        for x in range(int(min(xs)) - 3, int(max(xs)) + 4):
            best = min(sp, key=lambda p: (p[0] - x) ** 2 + (p[1] - y) ** 2)
            d = math.hypot(best[0] - x, best[1] - y)
            s_ = best[2]
            if s_ <= LEN and d <= width(s_) / 2 + 0.1:
                if s_ > 9.2:
                    ch = fin                                   # the tail fin
                elif d < 0.55 and 0.8 < s_ < 8:
                    ch = light                                 # the sunlit back
                else:
                    ch = body
                if patch and (1.0 < s_ < 3.2 or 5.0 < s_ < 7.0) and ch != fin:
                    ch = patch
                cells[(x, y)] = ch
    # pectoral fins, a pale pixel either side just behind the head
    hx, hy, _ = sp[5]
    nx, ny = sp[6][0] - sp[4][0], sp[6][1] - sp[4][1]
    ln = math.hypot(nx, ny) or 1
    for sgn in (-1, 1):
        fx, fy = int(round(hx - ny / ln * 2.2 * sgn)), int(round(hy + nx / ln * 2.2 * sgn))
        if (fx, fy) not in cells:
            cells[(fx, fy)] = fin
    for (x, y) in cells:
        sx, sy = x + 1, y + 2
        if (sx, sy) not in cells:
            g.set(sx, sy, 'z')
    for (x, y), ch in cells.items():
        g.set(x, y, ch)


KOI = {"o": "#EE7426", "O": "#FFAE5C", "w": "#F2EEE6", "W": "#FFFFFF", "r": "#DC4429", "z": "#15505E",
       "f": "#F6B888", "F": "#BFE0DA"}
ORANGE = frames_of(lambda g, k, u: koi(g, k, u, 0.0, 'o', 'O', None, 'f'))
WHITE = frames_of(lambda g, k, u: koi(g, k, u, math.pi, 'w', 'W', 'r', 'F'))
b.add(anim_sprite(ORANGE, KOI), 'anim')
b.add(anim_sprite(WHITE, KOI), 'anim')

# ---- sunlight glinting on the water, softly
GLINTS = [(20, 30, 0.0, 0.8), (40, 47, 0.35, 0.8), (14, 45, 0.7, 0.8), (49, 27, 0.5, 0.8), (33, 56, 0.15, 0.8)]
b.add(anim_sprite(twinkle([(x, y, ".ab", ph, d) for x, y, ph, d in GLINTS]), {"a": "#8CCCC4", "b": "#E6FAF4"}),
      'bg')

b.finish({"gradient": list(WATER)}, ("#FFFBF0", "#D8F4EC"),
         {"title": "Koi Pond", "category": "nature",
          "description": "Two koi circle slowly beneath lily pads and a red maple beside a stone lantern. #koi #garden #pixelart"},
         speed_ms=200)
