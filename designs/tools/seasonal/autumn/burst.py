import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import Grid  # noqa: E402

def burst_frames(cx, cy, start, frames=16, rmax=5, launch=True):
    """A chrysanthemum: launch spark, rays blooming with trails, drooping fade."""
    out = [Grid() for _ in range(frames)]
    seq = []
    if launch:
        seq.append([('pt', cx, cy + 4, 'c')])
        seq.append([('pt', cx, cy + 2, 'b'), ('pt', cx, cy + 3, 'd')])
    seq.append([('pt', cx, cy, 'a')])
    seq.append([('ring', 1, 'a', 0), ('pt', cx, cy, 'b')])
    for r in range(2, rmax + 1):
        parts = [('ring', r, 'a' if r < rmax else 'b', 0)]
        if r - 1 >= 1:
            parts.append(('ring', r - 1, 'b' if r < rmax else 'c', 0))
        if r - 2 >= 1:
            parts.append(('ring', r - 2, 'c' if r < rmax else 'd', 0))
        if r == rmax:
            parts.append(('mid', r - 1, 'a', 0))
        seq.append(parts)
    seq.append([('ring', rmax, 'c', 1), ('mid', rmax - 1, 'b', 1)])
    seq.append([('ring', rmax, 'd', 2), ('mid', rmax - 1, 'c', 2)])
    seq.append([('mid', rmax - 1, 'd', 3)])

    def ray(r, i, n):
        th = 2 * math.pi * i / n
        return cx + round(r * math.cos(th)), cy + round(r * math.sin(th))

    for k, parts in enumerate(seq):
        g = out[(start + k) % frames]
        for p in parts:
            if p[0] == 'pt':
                g.set(p[1], p[2], p[3])
            elif p[0] == 'ring':
                _, r, c, droop = p
                n = 4 if r == 1 else 8
                for i in range(n):
                    x, y = ray(r, i, n)
                    g.set(x, y + droop, c)
            else:
                _, r, c, droop = p
                for i in range(8):
                    th = 2 * math.pi * (i + 0.5) / 8
                    g.set(cx + round(r * math.cos(th)), cy + round(r * math.sin(th)) + droop, c)
    return out
