# Design generators

The Python that draws the built-in designs. Each design has a script that
writes its clock face and art version as `pixoo-scene/v1` JSON. `export.py`
copies finished designs into `src/render/scenes/`, where `pixoo show @<name>`
finds them, and renders the GIFs in `designs/gallery/`.

## Requirements

- Python 3 with numpy and Pillow:

  ```sh
  make designs-venv     # .venv, from designs/tools/requirements.txt
  ```

- `pixoo` on PATH, built from this checkout (`make build`, then
  `export PATH=$PWD/target/debug:$PATH`, or `make install`). The generators
  check and preview with it. A few also take colours from what it renders:
  the lamplight in lake-cabin and redwood-forest, and the sky behind every
  seasonal art version's additions. A different build can draw those
  differently.

Commands below are run from the repository root with that Python: activate
it first (`source .venv/bin/activate`), so `python3` in the examples is
`.venv/bin/python`.

## What is here

| Path | What it is |
|------|------------|
| `regenerate.py` | Runs the generators, all or some, and compares the result with the built-in scenes |
| `export.py` | Copies finished designs into `src/render/scenes/`, `designs/gallery/` and `designs/catalogue.json` |
| `paths.py` | Where output and scratch files go |
| `landscape/` | The landscape designs: one script per design (`alpine_lake.py` draws `@alpine-lake`), `landkit.py` and `lib.py` underneath them all, a kit for each collection (`coasts_kit.py`, `mountains_kit.py`, `countryside_kit.py`, `forests_kit.py`, `water_kit.py`, `places_kit.py`, `night_kit.py`), and `hearth_kit.py`, the room `hearth.py` and `hearth_christmas.py` share |
| `landscape/review.py`, `landscape/sheet.py` | Review sheets of built designs; `sheet.py --frame mid\|first\|N` picks the frame shown, each design's middle frame by default |
| `paint_kit.py` | Painting in materials, for any series: material ramps lit by lights and tints, and the split into still, light and moving layers. Winter Nights uses it; `coffee_kit.py` still has its own copy |
| `winter_nights/` | The Winter Nights series: `winter_kit.py`, what its designs share (sky, snow, pines, lamplight, the clock and date layout); `outdoors.py`, the outdoor scenes' shared pieces; `town_kit.py`, the snowy old town's houses, chimneys, lit windows, lamps and lights (Christmas Eve, Old Québec, Countdown); `indoors.py`, the windowsill designs' window, night view, sill and candle flames (Snow Globe, Kwanzaa, Cocoa by the Window); one script per design (`winter_solstice.py` draws `@winter-solstice`) and `tunes/`, each design's tune. The `winter-nights` collection. `sled_dogs.py`, a sled-dog team at dawn, draws with the same kit and belongs to the `days-to-mark` collection |
| `coffee/` | The coffee designs, one café at sunrise: `espresso_pull.py`, `latte_art.py`, `matcha_latte.py`, `ube_latte.py`, and `coffee_kit.py` underneath them (materials lit by the sunbeam and a candle, the window, tiles, counter, glassware, steam, motes). The latte-art close-ups, one cup from straight above with the pattern poured in it: `latte_heart.py`, `latte_rosetta.py`, `latte_tulip.py`, `latte_swan.py`, `latte_teddy.py`, and `latte_kit.py` underneath them (the cup and saucer, the pattern as a milk field, the pull-through, the pitcher and etching pick, and the settle that sinks the art back into the crema to close the loop). Coffee brewed round the world: `moka_pot.py`, `pour_over.py`, `phin_drip.py` (Vietnamese iced coffee) and `turkish_coffee.py`, each its own room, painted in materials with `paint_kit.py`. A café counter in the morning, `cafe_counter.py`, and an affogato by a window, `affogato.py`. `tunes/` holds each design's tune. The `coffee-bar` collection |
| `film/` | Film I: After Dark, film genres at night: `film_kit.py`, what they share (light worked out in 3D so it falls through blinds and windows onto a room's surfaces, neon signs, rain on glass and in the air, splashes, reflections, smoke), and one script per design (`noir_office.py`, `noir_alley.py`, `heist_vault.py`, `night_train_mystery.py`, `spy_rooftop.py`, `house_on_the_hill.py`, `drive_in.py`, `gothic_castle.py`, `mad_lab.py`, `speakeasy.py`). `tunes/` holds each design's tune. The `film-after-dark` collection |
| `games/` | Games I: Arcade Night, an arcade and a game of our own for each arcade genre, Games II: Quests, games of quests and quiet work, and Games III: Summer Games, outdoor and arcade games in summer light: `games_kit.py`, what they share (screen light spilling on a room, sprites in fixed colours, starfields, a score line, small capitals), and one script per design (`arcade_after_hours.py`, `platformer_fox.py`, `star_shooter.py`, `brick_breaker.py`, `pinball_table.py`, `hedge_maze_chase.py`, `street_brawler.py`, `top_down_racer.py`, `dance_pad.py`, `claw_machine.py`; `starting_village.py`, `dungeon_corridor.py`, `boss_battle.py`, `farm_life.py`, `fishing_pier.py`, `adventure_room.py`, `tower_defense.py`, `cave_explorer.py`; `kart_race.py`, `beach_volleyball.py`, `surf_game.py`, `skate_park.py`, `mini_golf.py`, `penalty_kick.py`, `endless_runner.py`, `gem_match.py`, `stealth_mission.py`, `biplane_loop.py`). `tunes/` holds each design's tune. The `games-arcade-night`, `games-quests` and `games-summer` collections |
| `brioche/` | `hello_brioche.py`, the Brioche Pixels loaf's hello, with its tune in `tunes/`. `loaf_views.json` is the loaf, drawn from six sides at two sizes. The `brioche` collection |
| `lanterns/` | Lanterns and Hearts, the February holidays by lantern light: `lanterns_kit.py`, what they share (paper lanterns that sway on their cords, lantern, candle and window light, dusk and night skies, signboards and couplets that carry marks rather than characters, the clock and date colours), and one script per design (`lantern_street.py`, `groundhog_day.py`, `lion_dance.py`, `red_envelopes.py`, `firecracker_gate.py`, `year_of_the_goat.py`, `ramadan_lanterns.py`, `mardi_gras_parade.py`, `love_letters.py`, `penguin_pebble.py`, `valentine_window.py`). `tunes/` holds each design's tune. The `lanterns-and-hearts` collection. `eid_moon.py`, Eid al-Fitr on a lantern-lit rooftop, and `seder_table.py`, Passover by candlelight, draw with the same kit and belong to the `days-to-mark` collection |
| `cities/` | Cities after Dark, cities at dusk and night: `cities_kit.py`, what they share (the blue-hour and night skies behind the clock, a moon, lit windows, street lamps and their halos, cool shop light, wet streets that catch the light, a per-pixel blink check), and one script per design (`tokyo_side_street.py`, `harbour_lights.py`, `water_towers.py`, `canal_houses.py`, `lisbon_tram.py`, `lantern_river.py`, `night_market.py`, `havana_seawall.py`, `bosphorus_ferry.py`, `bay_cable_car.py`). `tunes/` holds each design's tune. The `cities-after-dark` collection |
| `music/` | Music I: Late Night Radio, a music genre late at night in each design: `music_kit.py`, what they share (neon tubes that hum slowly, lamp and spotlight light, wood, brass, vinyl and chrome, night and dusk skies, a seamless scroll, a per-pixel blink check), and one script per design (`synthwave_drive.py`, `jazz_trio.py`, `blues_porch.py`, `rainy_day_beats.py`, `disco_floor.py`, `vaporwave_mall.py`, `karaoke_booth.py`). `tunes/` holds each design's tune. The `music-late-night-radio` collection |
| `woodblock/` | Artists I: The Floating World, Japanese woodblock prints by Hokusai and Hiroshige redrawn at 64 pixels: `woodblock_kit.py`, what they share (flat printed colour, keylines, bokashi bands of graded colour, Prussian blue and indigo, the clock and date colours, a per-pixel blink check), and one script per design (`great_wave.py`, `red_fuji.py`, `plum_garden.py`, `sudden_shower.py`, `evening_snow.py`, `ryogoku_fireworks.py`, `moon_pine.py`). `tunes/` holds each design's tune. The `artists-floating-world` collection |
| `frontier/` | Film II: Frontier and Adventure, adventure film genres: `frontier_kit.py`, what they share (desert, sea, jungle and stone ramps, sunset, dusty day and moonlit skies, shadows cast on the ground, dust, haze, mist and smoke that rise and fade once per pixel, poses held still, the blink, flash and flicker checks), and one script per design (`high_noon_street.py`, `cattle_drive.py`, `broadside.py`, `jungle_ruins.py`, `samurai_duel.py`, `mountain_temple.py`, `caravan.py`, `open_road.py`, `castle_siege.py`). `tunes/` holds each design's tune. The `film-frontier` collection |
| `days/` | Days to Mark designs that need no series kit: `glitch.py`, April Fools' Day, `earth_day.py`, `carp_streamers.py`, Children's Day in Japan, `flowers_for_mom.py`, Mother's Day, `sea_turtle.py`, World Turtle Day, `poppy_field.py`, Memorial Day, `pride_parade.py`, `juneteenth.py` and `fathers_day.py`. `tunes/` holds each design's tune. The `days-to-mark` collection |
| `wild/` | Wild Places, the world's most striking natural places, one a week: `wild_kit.py`, what they share (granite, snow, ice, glacial water, sandstone, sand, clay, jungle, forest, scrub, mist and alpenglow ramps; sunrise, pale day and dusk skies; the ink clock and aubergine date checked at 4.5:1 on each; atmospheric haze by distance; light that swells once a loop; mist and steam that rise and fade once per pixel; falling-water streaks along their own lines; water reflections with a slow ripple; a bird gliding at sub-pixel places; drifting particles with their spacing rule; the blink, flash, single-flicker and text-contrast checks; the review views), and one script per design (`patagonia_towers.py`, `floating_pillars.py`, `superbloom.py`, `slot_canyon.py`, `lofoten_village.py`, `limestone_bay.py`, `baobab_avenue.py`, `dead_valley.py`, `geyser_basin.py`, `giant_tortoise.py`, `salt_flat_mirror.py`, `victoria_falls.py`). `tunes/` holds each design's tune. The `wild-places` collection |
| `spring/` | Spring Arrives, March in fresh spring light: `spring_kit.py`, what they share (spring greens, blossom pinks, daffodil yellow, sky blues, wood and stone ramps; soft morning, midday and pastel dusk skies; the navy-ink clock and plum date checked on each; slow whole-pixel glides and bobs; water glints; sub-pixel drifting particles for petals, powder and rain with their spacing rule; a per-pixel blink check and the single-flicker check), and one script per design (`sugar_shack.py`). `tunes/` holds each design's tune. The `spring-arrives` collection |
| `stage/` | Music II: Stage and Street, a music genre played outdoors or on a small stage in each design: `stage_kit.py`, what they share (golden-hour, dusk and night skies, wood, brass, chrome, denim, brick, cloth, skin and hair ramps, lamps and string lights and the light they throw, one palette for both versions, and the text, blink, flicker and flash checks), and one script per design (`garage_band.py`, `honky_tonk.py`, `beach_sound_system.py`, `surf_rock.py`, `block_party.py`, `marching_band.py`, `bluegrass_porch.py`, `mariachi_plaza.py`, `steel_pan.py`, `subway_busker.py`). `tunes/` holds each design's tune. The `music-stage-street` collection |
| `painters/` | Artists II: Colour and Light, modern paintings reinterpreted at 64 pixels: `painters_kit.py`, what they share (paint ramps, the light and dark clock pairs, brush lanes that follow a direction field, strokes, dashes that travel slowly along a lane, touches, dot patterns, small round discs, one palette for both versions, and the text, blink, flicker, jump and loop-seam checks), and one script per design (`starry_night.py`, `castle_and_sun.py`, `sunflowers.py`, `water_lily_bridge.py`, `impression_sunrise.py`, `grande_jatte.py`, `the_kiss.py`, `the_scream.py`, `mondrian_red_plane.py`, `several_circles.py`). `tunes/` holds each design's tune. The `artists-colour-light` collection |
| `outthere/` | Film III: Out There, science-fiction film scenes of our own: `outthere_kit.py`, what they share (space, metal and light ramps, the light and dark clock pairs, turning planets with a day and a night side, still stars, soft beams and glows, smoke puffs, shapes at any angle, one palette for both versions, and the same checks as `painters/`), and one script per design (`space_station.py`, `voyage_to_the_moon.py`, `rocket_launch.py`, `saucers_main_street.py`, `harbour_monster.py`, `robot_in_the_rain.py`, `neon_megacity.py`, `time_machine.py`). `tunes/` holds each design's tune. The `film-out-there` collection |
| `postcards/` | Summer Postcards, a summer town or shore in each design: `postcards_kit.py`, what they share (sunny, golden, candy and fog skies, the clock and date checked on each, slow light that swells once a loop, small sprites at sub-pixel places, glints, a sun path, reflections, fog, a lighthouse beam, and the text, blink, flicker and flash checks), and one script per design (`boardwalk.py`, `lighthouse_fog.py`, `five_villages.py`, `narrowboats.py`, `overwater_huts.py`, `steep_street.py`, `blue_town.py`, `colourful_harbour.py`, `walled_city.py`). `tunes/` holds each design's tune. The `summer-postcards` collection |
| `summer/` | Summer Begins, one small happy moment of the first week of summer in each design: `summer_kit.py`, what they share (summer skies and colour ramps, the light and dark clock pairs, outlined people and sprites, curves, discs and thick lines, poses held on even frames, one palette for both versions, and the text, blink, flicker, flash and loop-seam checks), and one script per design (`midsummer.py`, `ice_cream_truck.py`, `lemonade_stand.py`, `campfire_night.py`, `pool_day.py`). `tunes/` holds each design's tune. The `summer-begins` collection |
| `alaska/` | Alaska, a midsummer landscape in each design: `alaska_kit.py`, what they share (skies, snow, spruce, water and foam ramps, the light and dark clock pairs, far ranges, spruces, still and falling water, mist, spray, small animals placed whole, one palette for both versions, and the text, blink, flicker, flash and loop-seam checks), and one script per design (`salmon_falls.py`, `floatplane.py`, `moose_fireweed.py`, `bald_eagle.py`, `puffins.py`, `humpback_breach.py`). `tunes/` holds each design's tune. The `alaska` collection |
| `seasonal/spring/` | `spring.py`, `summer.py`, `easter.py`, `st_patricks.py`, their `lib.py`, and `analyze.py` |
| `seasonal/autumn/` | `autumn.py`, `halloween.py`, `independence_day.py` (`@fourth-of-july`), `thanksgiving.py`, their `lib.py`, `burst.py` (firework bursts) and `sheet.py` |
| `seasonal/winter/` | `winter.py`, `new_year.py`, `valentines.py`, their `lib.py`, and `analyze.py` |
| `seasonal/art/seasonal_art.py` | The art versions of the eleven seasonal faces, drawn over the finished faces |

The Holiday Hearth (`@fireplace`) is drawn by the CLI itself and has no
generator.

## Where output goes

Everything goes to `designs/build/` (ignored by git), or to `$PIXOO_DESIGNS`
when that is set. Each design gets a folder named after it:

```
designs/build/alpine-lake/
  scene.json        the clock face
  meta.json         title, category, description, clock and date colours
  preview.png  preview.gif  preview-grid.png
  art/scene.json    the art version
  art/meta.json
  art/preview.png  art/preview.gif  art/preview-grid.png
```

Some kits add review images beside these (`zoom.png`, `strip.png`). A
seasonal face folder has `scene.json` and `layout.json` (the layer groups
`analyze.py` reads) but no `meta.json`: its title is in `export.py`. The
Fourth of July folder is `independence-day/`.

Zooms, review sheets and other throwaway files go to `pixoo-designs/` in the
system temporary directory.

## Regenerate the designs

```sh
python3 designs/tools/regenerate.py                      # every design
python3 designs/tools/regenerate.py alpine-lake spring   # some of them
python3 designs/tools/regenerate.py --check              # every design, then compare
python3 designs/tools/regenerate.py --check-only         # compare what is already built
```

`--check` compares each face and art version, named as `export.py` names it,
with the scene in `src/render/scenes/`, and lists any that differ and how.
Names are those of `pixoo show @<name>`. Generators run in parallel (`-j N`
sets how many); `-v` prints each one's report.

To run one generator by hand and read its report (layer roles, `pixoo check`,
clock and date contrast):

```sh
python3 designs/tools/landscape/alpine_lake.py
python3 designs/tools/seasonal/spring/spring.py
python3 designs/tools/seasonal/art/seasonal_art.py spring   # after its face
```

## Review a design

```sh
python3 designs/tools/landscape/review.py alpine-lake            # face and art, frames 0 and 8, at 4x
python3 designs/tools/landscape/sheet.py out.png alpine-lake spring --frame 8
python3 designs/tools/seasonal/autumn/sheet.py designs/build/autumn/scene.json out.png   # every frame
python3 designs/tools/seasonal/spring/analyze.py spring          # spacing checks for a spring-group face
python3 designs/tools/seasonal/winter/analyze.py designs/build/winter/scene.json designs/build/winter/layout.json
python3 designs/tools/landscape/mountains_kit.py alpine-lake 0,8 # 8x zoom of frames 0 and 8
pixoo preview designs/build/alpine-lake/scene.json -o x.png --grid
```

review.py and sheet.py print where they wrote. The kits have more zoom
helpers (`zoom`, `crop_zoom`) to call from Python.

## Make a new design

A landscape design is a script that adds layers to a `landkit.Builder` and
calls `finish()`. The panel draws the clock at y 6 and the date at y 18,
centred, so the face keeps x 12 to 52, y 4 to 24, for sky only; scenery starts
at y 26 there, and the corners may carry a sun, moon or bird above that. The
art version is the same picture with no clock: layers added with `b.art()`
fill that space, and layers added with `only='face'` are left out of it.

Each layer has a role for the spacing checks: `bg` (backdrop), `deco` (a
still object), `anim` (moves; it must keep a pixel clear of every `deco` and
`anim` layer in every frame) or `light`.

Save this as `designs/tools/landscape/quiet_pond.py`:

```python
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from landkit import Builder, Grid, sprite, anim_sprite, frames_of  # noqa: E402

b = Builder('quiet-pond')

# The pond fills the lower third, darker toward the bottom.
water = Grid()
for y in range(44, 64):
    water.hline(0, 63, y, 'a' if y < 52 else 'b')
b.add(sprite(water, {"a": "#2E6E9E", "b": "#1E4E78"}), 'bg')

# A duck paddles left and right once a loop (16 frames).
def duck(g, k, u):
    x = 24 + round(10 * math.cos(2 * math.pi * u))
    g.blit([".hh.", "bbbb"], x, 41)

b.add(anim_sprite(frames_of(duck), {"h": "#2E7D32", "b": "#8D6E63"}), 'anim')

# The art version only: a moon where the clock sits on the face.
b.art({"type": "circle", "x": 32, "y": 13, "r": 4, "color": "#FFF4C8", "fill": True}, 'deco')

b.finish({"gradient": ["#1B2A55", "#7A98C8"]}, ("#FFFFFF", "#DDE8F8"),
         {"title": "Quiet Pond", "category": "nature",
          "description": "A duck paddles across a still pond at dusk. #pond #pixelart"})
```

```sh
python3 designs/tools/landscape/quiet_pond.py
python3 designs/tools/landscape/review.py quiet-pond
```

It writes `designs/build/quiet-pond/` and prints the spacing checks and
`pixoo check`'s findings for the face and the art version. `pixoo show
designs/build/quiet-pond/scene.json` puts it on a panel.

The kits add what their collection needed: colour canvases with automatic
legends (`mountains_kit.Canvas`, `coasts_kit.Canvas`), skies and clouds
(`countryside_kit`, `places_kit`), per-pixel painted backdrops
(`water_kit.paint`), canopies and lamplight (`forests_kit`), a room painted
in materials that the fire relights every frame (`hearth_kit`), and builders
with extra checks (`CoastBuilder`, `CBuilder`, `NightBuilder`). The
generators in each collection show them in use.

To build a new design in, add its name to a collection in `MEMBERS` in
`export.py`, then export it as below.

A design not yet in `MEMBERS` is unknown to `regenerate.py`: run its own
script.

## Rebuild the built-in scenes and GIFs

`export.py` exports a design once it is marked finished: a `FINAL` file in
its folder, or `art/FINAL` for a seasonal design. `--final` marks every
design it regenerates.

```sh
python3 designs/tools/regenerate.py --final --check
python3 designs/tools/export.py        # all finished designs; or name some
make build                             # pixoo embeds src/render/scenes when built
```

export.py writes, for each design, `src/render/scenes/<name>.json` and
`<name>-art.json` (minified), `designs/gallery/<name>.gif` and
`<name>-art.gif`, and its entry in `designs/catalogue.json`. It reads the
same output folder as the generators; `--from DIR` reads another, and
`--at HH:MM` sets the time the face GIFs show. A design whose art version is
not finished in that folder keeps the art entry it was last exported with.

Palette keys are single characters, and the scene files are scanned as text
before they are published: keep `@` out of a generator's keys, or a pixel
row can read as an e-mail address (`tests/tracked_content.rs` checks).

The eleven seasonal faces were built in before export.py. It leaves their
scene files as they are and renders their GIFs from the `pixoo` on PATH;
their art versions it exports like any other. After changing a seasonal face
generator, copy `designs/build/<folder>/scene.json` to
`src/render/scenes/<name>.json`, set `"name"` to the template name, and run
`make build` before export.py.
