"""@hearth: a cozy room at evening around a stone fireplace, a cat asleep on
the rug. The room and its firelight are hearth_kit's; this adds the everyday
room: a moonlit window, a stack of logs, candles and a trailing pothos on the
mantel, and, in the art version, a painting of hills at dusk over the mantel."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hearth_kit as hk  # noqa: E402
from hearth_kit import M, C, FRAMES  # noqa: E402

SLUG = 'hearth'
TEXT = ('#FFE6C2', '#E0A070')
META = {"title": "Hearth", "category": "everyday",
        "description": "A fire crackles in a stone hearth, its light dancing over the room, while a cat "
                       "sleeps on the rug. #fireplace #cozy #cat #pixelart"}

SKY = ['#0B1230', '#0E1636', '#121B3E', '#162046', '#1B264E', '#212D56', '#28345C']
STARS = [(3, 7), (9, 8), (4, 13), (8, 12), (10, 14), (2, 20), (8, 19), (5, 21)]


def night_view(pl, glass):
    """Through the window: a moon, a hill with a pine, and a neighbour's lit window."""
    ys = [y for (_, y) in glass]
    y0, y1 = min(ys), max(ys)
    for (x, y) in glass:
        pl.put(x, y, C(SKY[min(len(SKY) - 1, (y - y0) * len(SKY) // (y1 - y0 + 1))]))
    for (x, y, c) in ((3, 9, '#F6EED2'), (4, 9, '#F6EED2'), (3, 10, '#F6EED2'), (4, 10, '#DCD2B4'),
                      (3, 8, '#B8B4A4'), (2, 9, '#B8B4A4'), (5, 10, '#8C8C94'), (4, 11, '#8C8C94')):
        pl.put(x, y, C(c))
    for x in range(2, 11):
        top = 25 + (1 if x < 4 else 0) - (1 if 6 < x < 10 else 0)
        for y in range(top, y1 + 1):
            if (x, y) in glass:
                pl.put(x, y, C('#0A0E1C' if y > top else '#141A2C'))
    for (x, y) in ((3, 22), (3, 23), (2, 24), (3, 24), (4, 24)):
        pl.put(x, y, C('#080C16'))
    for (x, y) in ((8, 22), (9, 22), (10, 22), (8, 23), (9, 23), (10, 23)):
        pl.put(x, y, C('#0C101C'))
    pl.put(9, 21, C('#0C101C'))
    pl.put(9, 23, C('#FFC870'))


def stars():
    out = []
    for k in range(FRAMES):
        d = {}
        for i, (x, y) in enumerate(STARS):
            v = 0.5 + 0.5 * math.cos(2 * math.pi * (k / FRAMES * (1 + i % 2) + i * 0.37))
            d[(x, y)] = '#E8ECFF' if v > 0.75 else '#9AA6D0' if v > 0.35 else '#4A5688'
        out.append(d)
    return out


def pothos(pl):
    """A pothos in a clay pot at the right of the mantel, its vines down over the stones."""
    for y in (29, 30):
        for x in range(44, 48):
            pl.put(x, y, M('pot', 3.0 if x < 46 else 2.2, 0.8, 'obj'))
    for x in range(43, 49):
        pl.put(x, 28, M('pot', 3.6, 0.8, 'obj'))
    for (x, y) in ((44, 26), (45, 25), (46, 26), (47, 25), (43, 27), (45, 27), (47, 27), (48, 26), (46, 25),
                   (44, 27), (46, 27), (48, 27)):
        pl.put(x, y, M('leaf', 3.6 if (x + y) % 3 else 2.6, 0.8, 'obj'))
    for (vx, length) in ((43, 7), (48, 5), (49, 3)):
        for j in range(length):
            x = vx + (1 if j % 4 == 2 else 0) - (1 if vx == 43 and j > 3 else 0)
            pl.put(x, 31 + j, M('leaf', 3.4 if j % 2 else 2.4, 0.8, 'obj'))


def landscape(x, y, u, v):
    """The painting over the mantel: hills and a lake at dusk, in oils."""
    ridge = 0.52 + 0.16 * math.sin(u * 5.2 + 0.6) + 0.08 * math.sin(u * 13.0)
    far = 0.62 + 0.06 * math.sin(u * 9.0 + 2.0)
    if v < far and v < ridge:
        sky = ['#3A4A78', '#52587E', '#7A6680', '#B07A70', '#D89A6A']
        return C(sky[min(4, int(v / far * 5))])
    if v < ridge:
        return C('#4A4E6E')
    if v < 0.72:
        return C('#2E3A44' if (x + y) % 3 else '#36444A')
    lake = ['#B08470', '#7A6A80', '#4E5878']
    glint = abs(u - 0.62) < 0.08 and y % 2 == 0
    return C('#E0B080' if glint else lake[min(2, int((v - 0.72) / 0.28 * 3))])


def decorate(v, pl, glass, art):
    night_view(pl, glass)
    hk.log_stack(pl)
    flames = [hk.candle(pl, 14, 27), hk.candle(pl, 18, 28)]
    pothos(pl)
    if art:
        hk.frame_picture(pl, 19, 7, 45, 24, landscape)
    v.anim('stars', stars())
    v.anim('candles', hk.candle_flames(flames))


def rooms():
    """The face and the art version, to look at without writing them."""
    return hk.rooms(decorate) + (TEXT,)


if __name__ == '__main__':
    hk.build(SLUG, decorate, TEXT, META)
