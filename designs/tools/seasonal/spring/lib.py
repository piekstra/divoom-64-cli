"""Small helpers for building pixoo-scene/v1 sprites on a character grid."""
import json
import math
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from paths import DESIGNS  # noqa: E402,F401


class G:
    def __init__(self, w, h, fill="."):
        self.w, self.h = w, h
        self.c = [[fill] * w for _ in range(h)]

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.c[y][x]
        return None

    def set(self, x, y, ch):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.w and 0 <= y < self.h:
            self.c[y][x] = ch

    def rect(self, x, y, w, h, ch):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, ch)

    def disc(self, cx, cy, r, ch, only=None):
        for yy in range(int(cy - r - 1), int(cy + r + 2)):
            for xx in range(int(cx - r - 1), int(cx + r + 2)):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r + 0.3:
                    if only is None or self.get(xx, yy) in only:
                        self.set(xx, yy, ch)

    def ellipse(self, cx, cy, rx, ry, ch, only=None):
        for yy in range(int(cy - ry - 1), int(cy + ry + 2)):
            for xx in range(int(cx - rx - 1), int(cx + rx + 2)):
                if ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0 + 0.08:
                    if only is None or self.get(xx, yy) in only:
                        self.set(xx, yy, ch)

    def line(self, x0, y0, x1, y1, ch):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            t = i / n
            self.set(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, ch)

    def stamp(self, x, y, rows, transparent="."):
        for ry, row in enumerate(rows):
            for rx, ch in enumerate(row):
                if ch not in (transparent, " "):
                    self.set(x + rx, y + ry, ch)

    def rows(self):
        return ["".join(r) for r in self.c]

    def crop(self):
        """Return (x0, y0, rows) trimmed to the lit box."""
        ys = [y for y in range(self.h) if any(ch != "." for ch in self.c[y])]
        xs = [x for x in range(self.w) if any(self.c[y][x] != "." for y in range(self.h))]
        if not ys:
            return 0, 0, ["."]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        return x0, y0, ["".join(self.c[y][x0:x1 + 1]) for y in range(y0, y1 + 1)]


def sprite_from(g, legend, ox=0, oy=0, **kw):
    """A sprite layer from a grid, trimmed to what it draws; ox/oy = grid origin on the panel."""
    x0, y0, rows = g.crop()
    used = {ch for r in rows for ch in r if ch != "."}
    s = {"type": "sprite", "x": ox + x0, "y": oy + y0, "rows": rows,
         "legend": {k: v for k, v in legend.items() if k in used}}
    s.update(kw)
    return s


def sprite(x, y, rows, legend, **kw):
    used = {ch for r in rows for ch in r if ch not in ". "}
    for pose in kw.get("poses", []):
        used |= {ch for r in pose for ch in r if ch not in ". "}
    s = {"type": "sprite", "x": x, "y": y, "rows": list(rows),
         "legend": {k: v for k, v in legend.items() if k in used}}
    s.update(kw)
    return s


def mirror(rows):
    return [r[::-1] for r in rows]


def hash01(*a):
    v = 0
    for i, n in enumerate(a):
        v = (v * 0x4E67C6A7 + (n + 7) * (0x9E3779B1 + i * 97)) & 0xFFFFFFFF
    v ^= v >> 13
    v = (v * 0x4BF19F61) & 0xFFFFFFFF
    v ^= v >> 16
    return (v & 0xFFFF) / 65535.0


def clock_text(clock_color, date_color):
    return [
        {"kind": "clock", "x": 0, "y": 6, "w": 64, "font": 22, "align": "center", "color": clock_color},
        {"kind": "month_day", "x": 0, "y": 18, "w": 64, "font": 18, "align": "center", "color": date_color},
    ]


def write(name, scene, meta=None):
    """<name>/scene.json in the output folder, and beside it layout.json, the layer labels analyze.py reads."""
    d = os.path.join(DESIGNS, name)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "scene.json"), "w") as f:
        json.dump(scene, f, indent=1)
        f.write("\n")
    with open(os.path.join(d, "layout.json"), "w") as f:
        json.dump(meta or {}, f, indent=1)
    print(os.path.join(d, "scene.json"))
