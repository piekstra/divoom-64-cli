"""Copy finished designs into the repository.

    python3 designs/tools/export.py [--from DIR] [--at HH:MM] [slug ...]

DIR holds one folder per design, as the generators write them (default:
the generators' output folder, $PIXOO_DESIGNS or designs/build; see
paths.py): <slug>/scene.json and meta.json for the face, and
<slug>/art/scene.json and meta.json for the art version. A design is
exported once it is marked finished: <slug>/FINAL, or <slug>/art/FINAL for a
seasonal scene whose face is already built in.

For each design this writes, relative to the repository root:

- src/render/scenes/<template>.json and <template>-art.json, minified, so
  `pixoo show @<template>` and `@<template>-art` work from the binary;
- designs/gallery/<template>.gif and <template>-art.gif, 4x previews, the
  face with the panel's clock drawn as at --at (default 10:08);
- designs/catalogue.json, every design with its title, description,
  collection, gallery category and files, which the site and
  `pixoo --profile <NAME> publish-design` read;
- designs/README.md, the gallery page, made from the catalogue and
  designs/playlists.json.

Needs `pixoo` on PATH, built from this checkout. Names given on the command
line limit the export to those designs; the catalogue always lists everything
exported so far, and a design whose art version is not finished in DIR keeps
the art it was last exported with.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import DESIGNS  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SCENES = ROOT / "src/render/scenes"
GALLERY = ROOT / "designs/gallery"
CATALOGUE = ROOT / "designs/catalogue.json"
PLAYLISTS = ROOT / "designs/playlists.json"

COLLECTIONS = [
    ("hearth", "By the fire", "The hearth the library began with, and the room around it: all year, and dressed for Christmas."),
    ("seasons", "Seasons", "One for each season of the year."),
    ("holidays", "Holidays", "Holidays through the year."),
    ("coasts", "Coasts", "Beaches, cliffs and shores, from the tropics to Antarctica."),
    ("mountains", "Mountains", "Peaks, lakes and canyons."),
    ("countryside", "Countryside", "Hills, fields and farms."),
    ("forests", "Forests and rivers", "Woods, streams and wetlands."),
    ("water", "Water and hills", "Reefs, waterfalls, lakes and bays."),
    ("places", "Deserts and places", "Deserts, savanna and famous places."),
    ("night", "Night", "Stars, moonlight, city lights and a quiet garden."),
    ("winter-nights", "Winter Nights", "Snowy nights and the holidays from the solstice to New Year's Day."),
    ("coffee-bar", "Coffee Bar", "The café counter and its cups: an espresso pull, latte art, matcha and ube, and coffee brewed round the world."),
    ("film-after-dark", "Film: After Dark", "Film genres at night: noir, the heist, the mystery train, the spy, the haunted house, the drive-in, the gothic castle, the laboratory and the speakeasy."),
    ("games-arcade-night", "Games: Arcade Night", "An arcade after closing, and a game of our own for each arcade genre."),
    ("brioche", "Brioche", "The loaf in the Brioche Pixels picture, fresh out of the oven."),
    ("lanterns-and-hearts", "Lanterns and Hearts", "The February holidays: Lunar New Year, Groundhog Day, the start of Ramadan, Mardi Gras and Valentine's, by lantern light."),
    ("cities-after-dark", "Cities after Dark", "Cities at dusk and night, lit by windows, street lamps and shop signs."),
    ("music-late-night-radio", "Music I: Late Night Radio",
     "Music genres late at night, each scene lit by its own music."),
    ("artists-floating-world", "Artists I: The Floating World",
     "Japanese woodblock prints by Hokusai and Hiroshige, redrawn at 64 pixels, each with a little motion of its own."),
    ("days-to-mark", "Days to Mark", "Days worth marking through the year, each with a scene of its own."),
    ("film-frontier", "Film II: Frontier and Adventure",
     "Adventure film genres, each a scene of our own: the western, the cattle drive, the sea battle, jungle ruins, the duel, the mountain temple, the caravan, the road movie and the siege."),
    ("wild-places", "Wild Places", "The world's most striking natural places, drawn from their shapes and light."),
    ("spring-arrives", "Spring Arrives", "March in fresh spring light, from the last snow to the first green."),
    ("games-quests", "Games II: Quests", "Games of quests and quiet work, each a game of our own: the starting village, the dungeon, the boss battle, the farm, the fishing pier, the adventure, the tower defense and the cave."),
    ("music-stage-street", "Music II: Stage and Street",
     "Music genres played outdoors and on small stages, from golden hour to early night."),
    ("artists-colour-light", "Artists II: Colour and Light",
     "Modern paintings from Monet to Kandinsky, reinterpreted at 64 pixels, each with a little motion of its own."),
    ("film-out-there", "Film III: Out There", "Science-fiction film genres, each a scene of our own."),
    ("summer-postcards", "Summer Postcards", "Summer towns and shores, one picture each, like the card you would send home."),
    ("games-summer", "Games III: Summer Games", "Outdoor and arcade games in summer light, each a game of our own."),
    ("summer-begins", "Summer Begins", "The first week of summer, one small happy moment in each picture."),
    ("alaska", "Alaska", "Alaska in midsummer: water, mountains, forest and wildlife in long, low light."),
]

MEMBERS = {
    "hearth": ["hearth", "hearth-christmas", "fireplace"],
    "seasons": ["spring", "summer", "autumn", "winter"],
    "holidays": ["new-year", "valentines", "st-patricks", "easter", "fourth-of-july", "halloween",
                 "thanksgiving"],
    "coasts": ["tropical-beach", "oregon-coast", "new-england-shore", "caribbean-lagoon", "pier-sunset",
               "antarctic-icebergs", "tide-pools", "big-sur-cliffs"],
    "mountains": ["alpine-lake", "rocky-mountains", "alpine-meadow", "mount-fuji", "himalayan-flags",
                  "volcano-island", "grand-canyon"],
    "countryside": ["tuscan-hills", "english-countryside", "cliffs-of-moher", "scottish-highlands",
                    "lavender-fields", "dutch-tulip-fields", "prairie-farm"],
    "forests": ["redwood-forest", "covered-bridge", "bamboo-grove", "rainforest-waterfall", "lake-cabin",
                "bayou-evening", "marsh-sunrise"],
    "water": ["coral-reef", "kelp-otter", "icelandic-waterfall", "rice-terraces", "rainy-lake",
              "rolling-hills", "glacier-bay"],
    "places": ["sonoran-desert", "monument-valley", "savanna-sunset", "desert-dunes", "santorini",
               "venice-canal", "hot-air-balloons"],
    "night": ["northern-lights", "desert-night", "moonlit-sea", "firefly-meadow", "city-lights", "koi-pond",
              "mountain-village"],
    "winter-nights": ["winter-solstice", "snow-globe", "gingerbread-house", "christmas-eve-sleigh",
                      "christmas-morning", "kwanzaa-kinara", "quebec-winter", "skating-pond", "sledding-hill",
                      "cocoa-window", "new-year-countdown", "first-sunrise"],
    "coffee-bar": ["espresso-pull", "latte-art", "matcha-latte", "ube-latte", "latte-heart", "latte-rosetta",
                   "latte-swan", "latte-teddy", "latte-tulip", "moka-pot", "pour-over", "phin-drip", "turkish-coffee",
                   "cafe-counter", "affogato"],
    "film-after-dark": ["noir-office", "noir-alley", "heist-vault", "night-train-mystery", "spy-rooftop",
                        "house-on-the-hill", "drive-in", "gothic-castle", "mad-lab", "speakeasy"],
    "games-arcade-night": ["arcade-after-hours", "platformer-fox", "star-shooter", "brick-breaker", "pinball-table",
                           "hedge-maze-chase", "street-brawler", "top-down-racer", "dance-pad", "claw-machine"],
    "brioche": ["hello-brioche"],
    "lanterns-and-hearts": ["lantern-street", "groundhog-day", "lion-dance", "red-envelopes", "firecracker-gate",
                            "year-of-the-goat", "ramadan-lanterns", "mardi-gras-parade", "love-letters",
                            "penguin-pebble", "valentine-window"],
    "cities-after-dark": ["tokyo-side-street", "harbour-lights", "water-towers", "canal-houses", "lisbon-tram",
                          "lantern-river", "night-market", "havana-seawall", "bosphorus-ferry", "bay-cable-car"],
    "music-late-night-radio": ["synthwave-drive", "jazz-trio", "blues-porch", "rainy-day-beats", "disco-floor",
                               "vaporwave-mall", "karaoke-booth"],
    "artists-floating-world": ["great-wave", "red-fuji", "plum-garden", "sudden-shower", "evening-snow",
                               "ryogoku-fireworks", "moon-pine"],
    "days-to-mark": ["sled-dogs", "eid-moon", "glitch", "seder-table", "earth-day", "carp-streamers", "flowers-for-mom",
                     "sea-turtle", "poppy-field", "pride-parade", "juneteenth", "fathers-day"],
    "film-frontier": ["high-noon-street", "cattle-drive", "broadside", "jungle-ruins", "samurai-duel",
                      "mountain-temple", "caravan", "open-road", "castle-siege"],
    "wild-places": ["patagonia-towers", "floating-pillars", "superbloom", "slot-canyon", "lofoten-village",
                    "limestone-bay", "baobab-avenue", "dead-valley", "geyser-basin", "giant-tortoise",
                    "salt-flat-mirror", "victoria-falls"],
    "spring-arrives": ["sugar-shack"],
    "games-quests": ["starting-village", "dungeon-corridor", "boss-battle", "farm-life", "fishing-pier",
                     "adventure-room", "tower-defense", "cave-explorer"],
    "music-stage-street": ["garage-band", "honky-tonk", "beach-sound-system", "surf-rock", "block-party",
                           "marching-band", "bluegrass-porch", "mariachi-plaza", "steel-pan", "subway-busker"],
    "artists-colour-light": ["starry-night", "castle-and-sun", "sunflowers", "water-lily-bridge",
                             "impression-sunrise", "grande-jatte", "the-kiss", "the-scream", "mondrian-red-plane",
                             "several-circles"],
    "film-out-there": ["space-station", "voyage-to-the-moon", "rocket-launch", "saucers-main-street", "harbour-monster",
                       "robot-in-the-rain", "neon-megacity", "time-machine"],
    "summer-postcards": ["boardwalk", "lighthouse-fog", "five-villages", "narrowboats", "overwater-huts",
                         "steep-street", "blue-town", "colourful-harbour", "walled-city"],
    "games-summer": ["kart-race", "beach-volleyball", "surf-game", "skate-park", "mini-golf", "penalty-kick",
                     "endless-runner", "gem-match", "stealth-mission", "biplane-loop"],
    "summer-begins": ["midsummer", "ice-cream-truck", "lemonade-stand", "campfire-night", "pool-day"],
    "alaska": ["salmon-falls", "floatplane", "moose-fireweed", "bald-eagle", "puffins", "humpback-breach"],
}

# The gallery's categories (`pixoo --profile <NAME> publish --category`). A design's comes from its meta.json.
CATEGORIES = {"default", "cartoon", "emoji", "everyday", "nature", "symbol", "pattern", "creative",
              "photo", "gadget", "business", "holiday"}

# The seasonal scenes were built in before the generators named their folders.
FOLDER = {"fourth-of-july": "independence-day"}

# The faces built in before this export: their titles and descriptions.
BUILT_IN = {
    "spring": ("Spring Blossoms", "A cherry tree in bloom at dusk, with a stone lantern and tulips. #spring #blossom #pixelart"),
    "summer": ("Summer Sunset", "The sun setting over the sea, with a palm and a beach umbrella. #summer #sunset #pixelart"),
    "autumn": ("Autumn Park", "Red and gold maples, a park bench and tumbling leaves. #autumn #fall #pixelart"),
    "winter": ("Winter Window", "Snow falling past a frosted window, with cocoa and a candle on the sill. #winter #snow #pixelart"),
    "new-year": ("New Year's Eve", "The ball drops over the city skyline at midnight. #newyear #fireworks #pixelart"),
    "valentines": ("Valentine's Table", "Roses, a love letter, glasses and candlelight. #valentines #love #pixelart"),
    "st-patricks": ("Lucky Rainbow", "A rainbow over the green, with shamrocks and a pot of gold. #stpatricksday #rainbow #pixelart"),
    "easter": ("Easter Basket", "A basket of painted eggs among the tulips. #easter #spring #pixelart"),
    "fourth-of-july": ("Fourth of July Porch", "Fireworks and fireflies over the trees, from a porch hung with bunting. #fourthofjuly #fireworks #pixelart"),
    "halloween": ("Jack-o'-Lanterns", "Three flickering jack-o'-lanterns, an owl in a bare tree and a full moon. #halloween #pumpkin #pixelart"),
    "thanksgiving": ("Thanksgiving Table", "A harvest table with turkey, pie, a cornucopia and candles. #thanksgiving #harvest #pixelart"),
    "fireplace": ("Holiday Hearth", "A cozy Christmas fireplace with string lights, stockings and a crackling fire. #christmas #cozy #pixelart"),
}


def category_of(template, d, known):
    """The gallery category the design is published under: its art's meta.json, else its face's,
    else what the catalogue already holds."""
    for meta in (d / "art" / "meta.json", d / "meta.json"):
        if meta.exists():
            category = json.loads(meta.read_text()).get("category")
            if category:
                break
    else:
        category = known.get(template, {}).get("category")
    if category not in CATEGORIES:
        raise SystemExit(f"{template}: gallery category {category!r} is not one of {sorted(CATEGORIES)}; "
                         "set `category` in its meta.json")
    return category


def collection_of(template):
    found = next((c for c, members in MEMBERS.items() if template in members), None)
    if found is None:
        raise SystemExit(f"{template} is in designs/catalogue.json but in no collection in MEMBERS")
    return found


def tags(description):
    return re.findall(r"#(\w+)", description)


def plain(description):
    return re.sub(r"\s*#\w+", "", description).strip()


def write_scene(src, template):
    scene = json.loads(src.read_text())
    scene["name"] = template
    (SCENES / f"{template}.json").write_text(json.dumps(scene, separators=(",", ":")) + "\n")
    return scene


def gif(source, out, at):
    subprocess.run(["pixoo", "-q", "preview", source, "-o", str(out), "--scale", "4", "--at", at],
                   check=True, stdout=subprocess.DEVNULL)


README_HEAD = """# Designs

{count} animated designs for the Pixoo 64, built into `pixoo`. Each is a clock
face, where the panel draws the time and date. All but the Holiday Hearth also
come as an art version, with no clock and that space filled in. They are also
on the
[design library](https://piekstra.github.io/divoom-64-cli/).

```sh
pixoo show @tropical-beach        # the clock face
pixoo show @tropical-beach-art    # the art version
pixoo scene templates             # every name
```

The pictures below are the panel's 64x64 pixels at 4x, the faces drawn as at
{at}. A face puts the clock and date where the Holiday Hearth does, so one set
of Divoom clock-face settings fits them all (see
[docs/divoom-app.md](../docs/divoom-app.md)). `tools/` has the Python that
draws them and says how to change one or make your own.
"""

PER_ROW = 3


PLAYLISTS_HEAD = """<a id="playlists"></a>

## Playlists

Designs in an order that moves gently from one to the next in brightness
and colour, listed in [playlists.json](playlists.json).
"""


def playlists(catalogue):
    """The playlists section: each playlist's title, description and designs."""
    if not PLAYLISTS.exists():
        return []
    gifs, titles = {}, {}
    for d in catalogue["designs"]:
        gifs[d["template"]], titles[d["template"]] = d["face_gif"], d["title"]
        if "art" in d:
            gifs[d["art"]["template"]], titles[d["art"]["template"]] = d["art"]["gif"], d["art"]["title"]
    out = [PLAYLISTS_HEAD]
    for p in json.loads(PLAYLISTS.read_text(encoding="utf-8"))["playlists"]:
        missing = [n for n in p["designs"] if n not in gifs]
        if missing:
            raise SystemExit(f"designs/playlists.json: {p['id']} names designs not in the catalogue: {', '.join(missing)}")
        pics = " ".join(f'<img src="{gifs[n]}" width="48" alt="{titles[n]}" title="{titles[n]}">' for n in p["designs"])
        out.append(f'### {p["title"]}\n\n{p["description"]}\n\n{pics}\n')
    return out


def readme(catalogue, at):
    """The gallery page: per collection, a table of face and art GIFs, then the playlists."""
    designs = catalogue["designs"]
    out = [README_HEAD.format(count=len(designs), at=at)]
    toc = [f"- [{c['title']}](#{c['id']})" for c in catalogue["collections"]
           if any(d["collection"] == c["id"] for d in designs)]
    if PLAYLISTS.exists():
        toc.append("- [Playlists](#playlists)")
    out.append("\n".join(toc) + "\n")
    for c in catalogue["collections"]:
        members = [d for d in designs if d["collection"] == c["id"]]
        if not members:
            continue
        out.append(f'<a id="{c["id"]}"></a>\n\n## {c["title"]}\n\n{c["about"]}\n')
        rows = []
        for i in range(0, len(members), PER_ROW):
            cells = []
            for d in members[i:i + PER_ROW]:
                pics = f'<img src="{d["face_gif"]}" width="120" alt="{d["title"]}, clock face">'
                names = f'<code>@{d["template"]}</code>'
                if "art" in d:
                    a = d["art"]
                    pics += f' <img src="{a["gif"]}" width="120" alt="{a["title"]}, art version">'
                    names += f'<br><code>@{a["template"]}</code>'
                cells.append(f'<td align="center" valign="top">{pics}<br><b>{d["title"]}</b><br>{names}</td>')
            rows.append("<tr>" + "".join(cells) + "</tr>")
        out.append("<table>\n" + "\n".join(rows) + "\n</table>\n")
    out.extend(playlists(catalogue))
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(
        description="\n\n".join(__doc__.strip().split("\n\n")[:1] + __doc__.strip().split("\n\n")[2:]),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        usage="python3 designs/tools/export.py [--from DIR] [--at HH:MM] [slug ...]")
    parser.add_argument("--from", dest="src", default=DESIGNS, metavar="DIR",
                        help="the generators' output folder to read (default: %(default)s)")
    parser.add_argument("--at", default="10:08", metavar="HH:MM",
                        help="the time the face GIFs show (default: %(default)s)")
    parser.add_argument("only", nargs="*", metavar="slug", help="designs to export (default: all)")
    args = parser.parse_args()
    every = [t for members in MEMBERS.values() for t in members]
    bad = [n for n in args.only if n not in every]
    if bad:
        parser.error(f"unknown design {', '.join(bad)}; the designs are {', '.join(every)}")
    src, at, only = Path(args.src).expanduser(), args.at, args.only
    catalogue = json.loads(CATALOGUE.read_text()) if CATALOGUE.exists() else {"designs": []}
    known = {d["template"]: d for d in catalogue["designs"]}
    GALLERY.mkdir(parents=True, exist_ok=True)

    for members in MEMBERS.values():
        for template in members:
            if only and template not in only:
                continue
            d = src / FOLDER.get(template, template)
            built_in = template in BUILT_IN
            face_done = built_in or (d / "FINAL").exists()
            art_done = (d / "art" / "FINAL").exists() or (not built_in and (d / "FINAL").exists())
            if not face_done:
                continue
            if built_in:
                title, description = BUILT_IN[template]
                face = json.loads((SCENES / f"{template}.json").read_text()) if template != "fireplace" else None
            else:
                meta = json.loads((d / "meta.json").read_text())
                title, description = meta["title"], meta["description"]
                face = write_scene(d / "scene.json", template)
            source = f"@{template}" if built_in else str(SCENES / f"{template}.json")
            gif(source, GALLERY / f"{template}.gif", at)
            entry = {
                "template": template,
                "title": title,
                "description": plain(description),
                "tags": tags(description),
                "collection": collection_of(template),
                "category": category_of(template, d, known),
                "face_gif": f"gallery/{template}.gif",
            }
            if face is not None:
                entry.update(frames=face.get("frames", 1), speed_ms=face.get("speed_ms", 100))
                text = {t["kind"]: t["color"] for t in face.get("device_text", [])}
                entry.update(clock=text.get("clock"), date=text.get("month_day"))
            if art_done and (d / "art" / "scene.json").exists():
                art_meta = json.loads((d / "art" / "meta.json").read_text())
                write_scene(d / "art" / "scene.json", f"{template}-art")
                gif(str(SCENES / f"{template}-art.json"), GALLERY / f"{template}-art.gif", at)
                entry["art"] = {
                    "template": f"{template}-art",
                    "title": art_meta["title"],
                    "description": plain(art_meta["description"]),
                    "gif": f"gallery/{template}-art.gif",
                }
            elif "art" in known.get(template, {}):
                entry["art"] = known[template]["art"]
            known[template] = entry
            print(f"exported {template}{' and its art' if 'art' in entry else ''}")

    order = [t for members in MEMBERS.values() for t in members]
    # A design moved to another collection in MEMBERS moves without a new export.
    for entry in known.values():
        entry["collection"] = collection_of(entry["template"])
    catalogue = {
        "schema": "pixoo-designs/v1",
        "collections": [{"id": c, "title": t, "about": a} for c, t, a in COLLECTIONS],
        "designs": sorted(known.values(), key=lambda e: order.index(e["template"])),
    }
    CATALOGUE.write_text(json.dumps(catalogue, indent=1, ensure_ascii=False) + "\n")
    (ROOT / "designs/README.md").write_text(readme(catalogue, at))
    print(f"{len(catalogue['designs'])} designs in {CATALOGUE.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
