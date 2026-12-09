"""Render layer subsets of a scene and test its layout rules.

usage: analyze.py scene.json layout.json

The winter generators write layout.json beside the scene in the output
folder (designs/build, or $PIXOO_DESIGNS), e.g. designs/build/new-year/.

layout.json: {"backdrop": [i...], "ignore": [i...], "anim": {"name": [i...]}, "objects": {"name": [i...]}}
  backdrop  - layers that form the plain background (sky, wall)
  ignore    - soft light (glows) that is not an object
  anim      - animated objects; each must keep a pixel clear of every other object in every frame
  objects   - static objects (everything else that is not backdrop/ignore is one object "rest")
Checks:
  1. the keep-out zone (rows 4-24, columns 12-51) shows only the backdrop in every frame
  2. no animated object touches (4-neighbour) another object in any frame
"""
import io
import pathlib
import copy
import json
import os
import subprocess
import sys

from PIL import Image

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from paths import scratch_dir  # noqa: E402

ZONE = (12, 4, 51, 24)  # x0, y0, x1, y1 inclusive
TMP = scratch_dir('winter-analyze')


def render(scene, layers_idx, tag, bg='#000000'):
    s = copy.deepcopy(scene)
    s['layers'] = [scene['layers'][i] for i in layers_idx]
    s['device_text'] = []
    s.pop('music_layers', None)
    s['background'] = bg if bg is not None else scene['background']
    s['frames'] = scene.get('frames', 16)
    if not s['layers']:
        s['layers'] = [{"type": "rect", "x": 0, "y": 0, "w": 1, "h": 1, "color": "#000000", "opacity": 0}]
    src = f'{TMP}/{tag}.json'
    out = f'{TMP}/{tag}.gif'
    json.dump(s, open(src, 'w'))
    r = subprocess.run(['pixoo', 'preview', src, '-o', out, '--scale', '1', '-q'], capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr)
        sys.exit(1)
    im = Image.open(io.BytesIO(pathlib.Path(out).read_bytes()))
    frames = []
    n = scene.get('frames', 16)
    for i in range(getattr(im, 'n_frames', 1)):
        im.seek(i)
        frames.append(im.convert('RGB').copy())
    while len(frames) < n:
        frames.append(frames[-1])
    return frames


def mask(img, thr=18):
    px = img.load()
    return {(x, y) for y in range(64) for x in range(64) if max(px[x, y]) > thr}


def grow(m):
    out = set(m)
    for (x, y) in m:
        out.update({(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)})
    return out


def main():
    scene = json.loads(pathlib.Path(sys.argv[1]).read_text())
    meta = json.loads(pathlib.Path(sys.argv[2]).read_text())
    n = scene.get('frames', 16)
    all_idx = list(range(len(scene['layers'])))
    backdrop = meta.get('backdrop', [])
    ignore = meta.get('ignore', [])
    anim = meta.get('anim', {})
    objects = dict(meta.get('objects', {}))
    used = set(backdrop) | set(ignore) | {i for v in anim.values() for i in v} | {i for v in objects.values() for i in v}
    rest = [i for i in all_idx if i not in used]
    if rest:
        objects['rest'] = rest

    # 1. keep-out zone
    full = render(scene, all_idx, 'full', bg=None)
    back = render(scene, backdrop, 'back', bg=None)
    x0, y0, x1, y1 = ZONE
    bad = []
    for t in range(n):
        fp, bp = full[t].load(), back[t].load()
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                a, b = fp[x, y], bp[x, y]
                if max(abs(a[k] - b[k]) for k in range(3)) > 10:
                    bad.append((t, x, y, a, b))
    if bad:
        print(f'ZONE: {len(bad)} pixel-frames differ from the backdrop, e.g.', bad[:6])
        rows = sorted({(x, y) for _, x, y, _, _ in bad})
        print('   positions:', rows[:40])
    else:
        print('ZONE: clear in every frame')

    # 2. animated objects vs every other object
    masks = {}
    for name, idx in list(anim.items()) + list(objects.items()):
        masks[name] = [mask(f) for f in render(scene, idx, 'o_' + name)]
    ok = True
    for name in anim:
        for other in masks:
            if other == name or other in meta.get('rests_on', {}).get(name, []):
                continue
            hits = []
            for t in range(n):
                g = grow(masks[name][t])
                inter = g & masks[other][t]
                if inter:
                    hits.append((t, sorted(inter)[:4]))
            if hits:
                ok = False
                print(f'TOUCH: {name} touches {other} in {len(hits)} frame(s), e.g. frame {hits[0][0]} at {hits[0][1]}')
    if ok:
        print('TOUCH: animated objects keep a pixel clear of everything in every frame')
    # report vertical extent of every object
    for name, ms in masks.items():
        pts = set().union(*ms)
        if pts:
            print(f'  {name:14s} x {min(p[0] for p in pts):2d}-{max(p[0] for p in pts):2d}  y {min(p[1] for p in pts):2d}-{max(p[1] for p in pts):2d}')


if __name__ == '__main__':
    main()
