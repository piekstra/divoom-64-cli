"""Regenerate the built-in designs from their generators.

    python3 designs/tools/regenerate.py [--check | --check-only] [--final] [-j N] [-v] [name ...]

Runs each design's generator into the output folder (designs/build, or
$PIXOO_DESIGNS): the landscape, portrait, Winter Nights, Coffee Bar, film,
games, Brioche, Lanterns and Hearts, Cities after Dark, Music I and Artists I designs, which write their face and art version together, and the seasonal
faces, then the seasonal art versions, which are drawn over the finished
faces. A name is a template, as in
`pixoo show @fourth-of-july`, or an output folder (independence-day); with
no names it runs them all. Only designs in export.py's MEMBERS are known here:
run a design not yet in MEMBERS (a portrait under review) with its own script.

  --check       afterwards, compare the output with src/render/scenes: each
                face and art version, named as export.py names it, must be
                the same scene as the built-in one
  --check-only  compare what is already in the output folder; run nothing
  --final       mark each regenerated design finished (FINAL, or art/FINAL
                for a seasonal design) so export.py exports it
  -j N          generators to run at once (default: the number of CPUs)
  -v            print every generator's report, not only a failed one's

Needs `pixoo` on PATH. The generators check and preview with it, and a few
take colours from what it renders, so use the pixoo built from this checkout.
"""
import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True  # no __pycache__ folders left in the repository
from export import BUILT_IN, FOLDER, MEMBERS, SCENES  # noqa: E402
from paths import DESIGNS  # noqa: E402

TOOLS = Path(__file__).resolve().parent
OUT = Path(DESIGNS)

SEASONAL = {
    "spring": "seasonal/spring/spring.py",
    "summer": "seasonal/spring/summer.py",
    "easter": "seasonal/spring/easter.py",
    "st-patricks": "seasonal/spring/st_patricks.py",
    "autumn": "seasonal/autumn/autumn.py",
    "halloween": "seasonal/autumn/halloween.py",
    "thanksgiving": "seasonal/autumn/thanksgiving.py",
    "fourth-of-july": "seasonal/autumn/independence_day.py",
    "winter": "seasonal/winter/winter.py",
    "new-year": "seasonal/winter/new_year.py",
    "valentines": "seasonal/winter/valentines.py",
}
SEASONAL_ART = "seasonal/art/seasonal_art.py"


# The folders whose scripts each draw one design, named after it (alpine-lake: alpine_lake.py).
COLLECTIONS = ("brioche", "cities", "coffee", "days", "film", "frontier", "games", "landscape", "lanterns", "music", "portraits", "wild", "winter_nights",
               "woodblock")


def generator(template):
    """The script that draws a design, or None (the fireplace is drawn by the CLI itself).
    A name with a script in more than one collection is an error, never settled by order."""
    if template in SEASONAL:
        return TOOLS / SEASONAL[template]
    found = [TOOLS / c / (template.replace("-", "_") + ".py") for c in COLLECTIONS]
    found = [p for p in found if p.exists()]
    if len(found) > 1:
        sys.exit(f"{template}: a generator in more than one collection: " + ", ".join(map(str, found)))
    return found[0] if found else None


def folder(template):
    return FOLDER.get(template, template)


def flag_value(args, name, default):
    if name not in args:
        return default
    i = args.index(name)
    value = args[i + 1]
    del args[i:i + 2]
    return value


def run(job, verbose):
    """Run one generator; returns (label, ok, seconds, output)."""
    label, cmd = job
    start = time.monotonic()
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                       env=dict(os.environ, PIXOO_DESIGNS=str(OUT), PYTHONDONTWRITEBYTECODE="1"))
    took = time.monotonic() - start
    ok = r.returncode == 0
    print(f"{'ok  ' if ok else 'FAIL'} {label:<28} {took:6.1f} s" + ("" if ok else f"  (exit {r.returncode})"),
          flush=True)
    if verbose or not ok:
        print("    " + r.stdout.rstrip().replace("\n", "\n    "), flush=True)
    return label, ok, took, r.stdout


def run_all(jobs, workers, verbose):
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(lambda j: run(j, verbose), jobs))


def named(path, name):
    """The scene with the name export.py gives it in src/render/scenes."""
    scene = json.loads(path.read_text())
    scene["name"] = name
    return scene


def minified(scene):
    """The text export.py writes for a scene."""
    return json.dumps(scene, separators=(",", ":")) + "\n"


def difference(a, b):
    """What differs between two scenes, briefly."""
    keys = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
    out = [f"keys {', '.join(keys)}"]
    la, lb = a.get("layers", []), b.get("layers", [])
    if la != lb:
        changed = [i for i in range(min(len(la), len(lb))) if la[i] != lb[i]]
        out.append(f"{len(la)} layers vs {len(lb)} built in; differing layers {changed[:12]}"
                   + (" ..." if len(changed) > 12 else ""))
    return "; ".join(out)


def check(templates, everything):
    """Compare the output with the built-in scenes; returns the number of mismatches.

    A seasonal face (export.BUILT_IN) was built in before export.py and is
    stored indented; export.py leaves it as it is. Every other scene is one
    export.py writes, minified, and a matching scene whose text would still
    change on export is noted."""
    matched, problems, notes, seen = 0, [], [], set()
    for t in templates:
        d = OUT / folder(t)
        for src, name in ((d / "scene.json", t), (d / "art" / "scene.json", f"{t}-art")):
            shipped = SCENES / f"{name}.json"
            seen.add(shipped.name)
            if not shipped.exists() and not src.exists():
                continue
            if not shipped.exists():
                problems.append(f"{name}: generated, but there is no built-in {shipped.name}")
            elif not src.exists():
                problems.append(f"{name}: no {src.relative_to(OUT)} in the output")
            else:
                made, text = named(src, name), shipped.read_text()
                if made != json.loads(text):
                    problems.append(f"{name}: differs from the built-in scene: {difference(made, json.loads(text))}")
                    continue
                matched += 1
                if not (name == t and t in BUILT_IN) and minified(made) != text:
                    notes.append(f"{name}: the same scene, but export.py would rewrite its text")
    if everything:
        for p in sorted(SCENES.glob("*.json")):
            if p.name not in seen:
                problems.append(f"{p.stem}: built in, but no design here makes it")
    print(f"\ncheck: {matched} of {matched + len(problems)} scenes match src/render/scenes")
    for p in problems + notes:
        print("  " + p)
    return len(problems)


def main():
    args = sys.argv[1:]
    if "-h" in args or "--help" in args:
        print(__doc__)
        return 0
    workers = int(flag_value(args, "-j", os.cpu_count() or 4))
    flags = {a for a in args if a.startswith("-")}
    unknown = flags - {"--check", "--check-only", "--final", "-v"}
    if unknown:
        sys.exit(f"unknown option {', '.join(sorted(unknown))}; see --help")
    names = [a for a in args if not a.startswith("-")]
    verbose = "-v" in flags

    every = [t for members in MEMBERS.values() for t in members]
    by_name = {t: t for t in every} | {folder(t): t for t in every}
    bad = [n for n in names if n not in by_name]
    if bad:
        sys.exit(f"unknown design {', '.join(bad)}; the designs are {', '.join(every)}")
    templates = [by_name[n] for n in names] if names else every
    templates = list(dict.fromkeys(templates))

    failed = []
    if "--check-only" not in flags:
        if not shutil.which("pixoo"):
            sys.exit("pixoo is not on PATH: `make build` and add target/debug to PATH, or `make install`")
        try:
            import numpy  # noqa: F401
            import PIL  # noqa: F401
        except ImportError as e:
            sys.exit(f"{e.name} is missing: pip install -r {TOOLS / 'requirements.txt'}")
        version = subprocess.run(["pixoo", "--version"], capture_output=True, text=True).stdout.strip()
        print(f"writing to {OUT} with {shutil.which('pixoo')} ({version})")
        drawn = [t for t in templates if generator(t)]
        for t in templates:
            if not generator(t):
                print(f"skip {t:<28} no generator: the CLI draws it")
        faces = [(t, [sys.executable, str(generator(t))]) for t in drawn]
        results = run_all(faces, workers, verbose)
        failed += [label for label, ok, _, _ in results if not ok]
        arts = [(f"{t}-art", [sys.executable, str(TOOLS / SEASONAL_ART), folder(t)])
                for t in drawn if t in SEASONAL and t not in failed]
        results = run_all(arts, workers, verbose)
        failed += [label for label, ok, _, _ in results if not ok]
        if "--final" in flags:
            for t in drawn:
                if t in failed or f"{t}-art" in failed:
                    continue
                (OUT / folder(t) / ("art" if t in BUILT_IN else "") / "FINAL").touch()
        print(f"\n{len(drawn) - len({f.removesuffix('-art') for f in failed})} of {len(drawn)} designs regenerated"
              + (f"; failed: {', '.join(failed)}" if failed else ""))

    mismatches = check(templates, not names) if flags & {"--check", "--check-only"} else 0
    return 1 if failed or mismatches else 0


if __name__ == "__main__":
    sys.exit(main())
