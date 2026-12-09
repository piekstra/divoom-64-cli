"""Render each layer of a scene alone and report clearances the pixoo check
does not test: anything near the panel-drawn clock/date (effects included),
animated layers touching other decorations, and what sits in the calm zone.

usage: analyze.py NAME
reads NAME/scene.json and NAME/layout.json from the output folder
(designs/build, or $PIXOO_DESIGNS); the spring generators write both.
layout.json: {"labels": [...per layer...], "allow": [["a","b"],...], "glow": ["label",...]}
"""
import io
import pathlib
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageSequence

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from paths import DESIGNS, scratch_dir  # noqa: E402

name = sys.argv[1]
src = os.path.join(DESIGNS, name, "scene.json")
scene = json.loads(pathlib.Path(src).read_text())
meta = json.loads(pathlib.Path(os.path.join(DESIGNS, name, "layout.json")).read_text())
work = scratch_dir("spring-analyze", name)
layers = scene["layers"]
labels = meta.get("labels") or [f"L{i}" for i in range(len(layers))]
assert len(labels) == len(layers), (len(labels), len(layers))
allow = {frozenset(p) for p in meta.get("allow", [])}
glow = set(meta.get("glow", []))
n = scene.get("frames", 16)


def render(sc, tag, published=True):
    p = f"{work}/{tag}.json"
    json.dump(sc, open(p, "w"))
    g = f"{work}/{tag}.gif"
    args = ["pixoo", "preview", p, "-o", g, "--scale", "1", "-q"]
    if published:
        args.append("--as-published")
    subprocess.run(args, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    im = Image.open(io.BytesIO(pathlib.Path(g).read_bytes()))
    fr = [np.array(f.convert("RGB"), dtype=np.int16) for f in ImageSequence.Iterator(im)]
    while len(fr) < n:
        fr.append(fr[-1])
    return fr


def masks(frames, thresh=6):
    return [(f.max(axis=2) > thresh) for f in frames]


def grow(m):
    out = m.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            out |= np.roll(np.roll(m, dy, 0), dx, 1) & _valid(dy, dx)
    return out


def _valid(dy, dx):
    v = np.ones((64, 64), bool)
    if dy == 1: v[0, :] = False
    if dy == -1: v[-1, :] = False
    if dx == 1: v[:, 0] = False
    if dx == -1: v[:, -1] = False
    return v


base = {"schema": "pixoo-scene/v1", "background": "#000000", "frames": n,
        "speed_ms": scene.get("speed_ms", 100)}
L = []
for i, l in enumerate(layers):
    fr = render(dict(base, layers=[l]), f"layer{i}")
    L.append(masks(fr))
D = []
for k, d in enumerate(scene.get("device_text", [])):
    fr = render(dict(base, frames=1, layers=[], device_text=[d]), f"dt{k}", published=False)
    D.append((d["kind"], masks(fr)[0]))

cover0 = [m[0].sum() / 4096 for m in L]
backdrop = [c > 0.5 for c in cover0]
animated = [any((m[t] != m[0]).any() for t in range(len(m))) for m in L]
problems = []

def lab(i):
    return f"{labels[i]}(#{i})"

# 1. panel text vs every non-backdrop layer (glows reported separately)
for kind, dm in D:
    near = grow(dm)
    for i, m in enumerate(L):
        if backdrop[i]:
            continue
        hits = [t for t in range(n) if (m[t] & near).any()]
        if hits:
            tag = "GLOW-NEAR" if labels[i] in glow else "TOUCH"
            problems.append(f"{tag}: panel {kind} vs {lab(i)} in {len(hits)}/{n} frames")
if len(D) == 2:
    if (grow(D[0][1]) & D[1][1]).any():
        problems.append("TOUCH: clock and date touch")
    rows = lambda m: np.where(m.any(axis=1))[0]
    cols = lambda m: np.where(m.any(axis=0))[0]
    for kind, dm in D:
        print(f"panel {kind}: rows {rows(dm).min()}-{rows(dm).max()} cols {cols(dm).min()}-{cols(dm).max()}")

# 2. animated layers vs other non-backdrop layers
for i in range(len(L)):
    if not animated[i] or backdrop[i] or labels[i] in glow:
        continue
    for j in range(len(L)):
        if j == i or backdrop[j] or labels[j] in glow:
            continue
        if frozenset((labels[i], labels[j])) in allow:
            continue
        hits = [t for t in range(n) if (grow(L[i][t]) & L[j][t]).any()]
        if hits:
            problems.append(f"TOUCH: animated {lab(i)} vs {lab(j)} in {len(hits)}/{n} frames")

# 3. calm zone x 12..51, y 4..24
zone = np.zeros((64, 64), bool)
zone[4:25, 12:52] = True
for i, m in enumerate(L):
    if backdrop[i]:
        continue
    px = max((m[t] & zone).sum() for t in range(n))
    if px:
        problems.append(f"ZONE: {lab(i)} lights {px} px in the calm zone (x12-51, y4-24)")

for i, m in enumerate(L):
    print(f"  #{i:2} {labels[i]:<18} cover {cover0[i]*100:5.1f}%{' backdrop' if backdrop[i] else ''}{' animated' if animated[i] else ''}")
print("\n".join(problems) if problems else "analyze: clean")
