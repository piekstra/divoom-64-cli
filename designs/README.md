# Designs

247 animated designs for the Pixoo 64, built into `pixoo`. Each is a clock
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
10:08. A face puts the clock and date where the Holiday Hearth does, so one set
of Divoom clock-face settings fits them all (see
[docs/divoom-app.md](../docs/divoom-app.md)). `tools/` has the Python that
draws them and says how to change one or make your own.

- [By the fire](#hearth)
- [Seasons](#seasons)
- [Holidays](#holidays)
- [Coasts](#coasts)
- [Mountains](#mountains)
- [Countryside](#countryside)
- [Forests and rivers](#forests)
- [Water and hills](#water)
- [Deserts and places](#places)
- [Night](#night)
- [Winter Nights](#winter-nights)
- [Coffee Bar](#coffee-bar)
- [Film: After Dark](#film-after-dark)
- [Games: Arcade Night](#games-arcade-night)
- [Brioche](#brioche)
- [Lanterns and Hearts](#lanterns-and-hearts)
- [Cities after Dark](#cities-after-dark)
- [Music I: Late Night Radio](#music-late-night-radio)
- [Artists I: The Floating World](#artists-floating-world)
- [Days to Mark](#days-to-mark)
- [Film II: Frontier and Adventure](#film-frontier)
- [Wild Places](#wild-places)
- [Spring Arrives](#spring-arrives)
- [Games II: Quests](#games-quests)
- [Music II: Stage and Street](#music-stage-street)
- [Artists II: Colour and Light](#artists-colour-light)
- [Film III: Out There](#film-out-there)
- [Summer Postcards](#summer-postcards)
- [Games III: Summer Games](#games-summer)
- [Summer Begins](#summer-begins)
- [Alaska](#alaska)
- [Playlists](#playlists)

<a id="hearth"></a>

## By the fire

The hearth the library began with, and the room around it: all year, and dressed for Christmas.

<table>
<tr><td align="center" valign="top"><img src="gallery/hearth.gif" width="120" alt="Hearth, clock face"> <img src="gallery/hearth-art.gif" width="120" alt="Hearth, art version"><br><b>Hearth</b><br><code>@hearth</code><br><code>@hearth-art</code></td><td align="center" valign="top"><img src="gallery/hearth-christmas.gif" width="120" alt="Christmas Hearth, clock face"> <img src="gallery/hearth-christmas-art.gif" width="120" alt="Christmas Hearth, art version"><br><b>Christmas Hearth</b><br><code>@hearth-christmas</code><br><code>@hearth-christmas-art</code></td><td align="center" valign="top"><img src="gallery/fireplace.gif" width="120" alt="Holiday Hearth, clock face"><br><b>Holiday Hearth</b><br><code>@fireplace</code></td></tr>
</table>

<a id="seasons"></a>

## Seasons

One for each season of the year.

<table>
<tr><td align="center" valign="top"><img src="gallery/spring.gif" width="120" alt="Spring Blossoms, clock face"> <img src="gallery/spring-art.gif" width="120" alt="Blossom Moon, art version"><br><b>Spring Blossoms</b><br><code>@spring</code><br><code>@spring-art</code></td><td align="center" valign="top"><img src="gallery/summer.gif" width="120" alt="Summer Sunset, clock face"> <img src="gallery/summer-art.gif" width="120" alt="Summer Evening, art version"><br><b>Summer Sunset</b><br><code>@summer</code><br><code>@summer-art</code></td><td align="center" valign="top"><img src="gallery/autumn.gif" width="120" alt="Autumn Park, clock face"> <img src="gallery/autumn-art.gif" width="120" alt="Harvest Moon, art version"><br><b>Autumn Park</b><br><code>@autumn</code><br><code>@autumn-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/winter.gif" width="120" alt="Winter Window, clock face"> <img src="gallery/winter-art.gif" width="120" alt="Winter Wreath, art version"><br><b>Winter Window</b><br><code>@winter</code><br><code>@winter-art</code></td></tr>
</table>

<a id="holidays"></a>

## Holidays

Holidays through the year.

<table>
<tr><td align="center" valign="top"><img src="gallery/new-year.gif" width="120" alt="New Year's Eve, clock face"> <img src="gallery/new-year-art.gif" width="120" alt="Midnight Fireworks, art version"><br><b>New Year's Eve</b><br><code>@new-year</code><br><code>@new-year-art</code></td><td align="center" valign="top"><img src="gallery/valentines.gif" width="120" alt="Valentine's Table, clock face"> <img src="gallery/valentines-art.gif" width="120" alt="Hearts and Roses, art version"><br><b>Valentine's Table</b><br><code>@valentines</code><br><code>@valentines-art</code></td><td align="center" valign="top"><img src="gallery/st-patricks.gif" width="120" alt="Lucky Rainbow, clock face"> <img src="gallery/st-patricks-art.gif" width="120" alt="Rainbow Evening, art version"><br><b>Lucky Rainbow</b><br><code>@st-patricks</code><br><code>@st-patricks-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/easter.gif" width="120" alt="Easter Basket, clock face"> <img src="gallery/easter-art.gif" width="120" alt="Easter Morning, art version"><br><b>Easter Basket</b><br><code>@easter</code><br><code>@easter-art</code></td><td align="center" valign="top"><img src="gallery/fourth-of-july.gif" width="120" alt="Fourth of July Porch, clock face"> <img src="gallery/fourth-of-july-art.gif" width="120" alt="Fireworks over the Porch, art version"><br><b>Fourth of July Porch</b><br><code>@fourth-of-july</code><br><code>@fourth-of-july-art</code></td><td align="center" valign="top"><img src="gallery/halloween.gif" width="120" alt="Jack-o'-Lanterns, clock face"> <img src="gallery/halloween-art.gif" width="120" alt="Bats and the Full Moon, art version"><br><b>Jack-o'-Lanterns</b><br><code>@halloween</code><br><code>@halloween-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/thanksgiving.gif" width="120" alt="Thanksgiving Table, clock face"> <img src="gallery/thanksgiving-art.gif" width="120" alt="Harvest Table, art version"><br><b>Thanksgiving Table</b><br><code>@thanksgiving</code><br><code>@thanksgiving-art</code></td></tr>
</table>

<a id="coasts"></a>

## Coasts

Beaches, cliffs and shores, from the tropics to Antarctica.

<table>
<tr><td align="center" valign="top"><img src="gallery/tropical-beach.gif" width="120" alt="Tropical Beach, clock face"> <img src="gallery/tropical-beach-art.gif" width="120" alt="Tropical Beach, art version"><br><b>Tropical Beach</b><br><code>@tropical-beach</code><br><code>@tropical-beach-art</code></td><td align="center" valign="top"><img src="gallery/oregon-coast.gif" width="120" alt="Oregon Coast, clock face"> <img src="gallery/oregon-coast-art.gif" width="120" alt="Oregon Coast, art version"><br><b>Oregon Coast</b><br><code>@oregon-coast</code><br><code>@oregon-coast-art</code></td><td align="center" valign="top"><img src="gallery/new-england-shore.gif" width="120" alt="New England Shore, clock face"> <img src="gallery/new-england-shore-art.gif" width="120" alt="New England Shore, art version"><br><b>New England Shore</b><br><code>@new-england-shore</code><br><code>@new-england-shore-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/caribbean-lagoon.gif" width="120" alt="Caribbean Lagoon, clock face"> <img src="gallery/caribbean-lagoon-art.gif" width="120" alt="Caribbean Lagoon, art version"><br><b>Caribbean Lagoon</b><br><code>@caribbean-lagoon</code><br><code>@caribbean-lagoon-art</code></td><td align="center" valign="top"><img src="gallery/pier-sunset.gif" width="120" alt="Pier at Sunset, clock face"> <img src="gallery/pier-sunset-art.gif" width="120" alt="Pier at Sunset, art version"><br><b>Pier at Sunset</b><br><code>@pier-sunset</code><br><code>@pier-sunset-art</code></td><td align="center" valign="top"><img src="gallery/antarctic-icebergs.gif" width="120" alt="Antarctic Icebergs, clock face"> <img src="gallery/antarctic-icebergs-art.gif" width="120" alt="Antarctic Icebergs, art version"><br><b>Antarctic Icebergs</b><br><code>@antarctic-icebergs</code><br><code>@antarctic-icebergs-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/tide-pools.gif" width="120" alt="Tide Pools, clock face"> <img src="gallery/tide-pools-art.gif" width="120" alt="Tide Pools, art version"><br><b>Tide Pools</b><br><code>@tide-pools</code><br><code>@tide-pools-art</code></td><td align="center" valign="top"><img src="gallery/big-sur-cliffs.gif" width="120" alt="Big Sur Cliffs, clock face"> <img src="gallery/big-sur-cliffs-art.gif" width="120" alt="Big Sur Cliffs, art version"><br><b>Big Sur Cliffs</b><br><code>@big-sur-cliffs</code><br><code>@big-sur-cliffs-art</code></td></tr>
</table>

<a id="mountains"></a>

## Mountains

Peaks, lakes and canyons.

<table>
<tr><td align="center" valign="top"><img src="gallery/alpine-lake.gif" width="120" alt="Alpine Lake, clock face"> <img src="gallery/alpine-lake-art.gif" width="120" alt="Alpine Lake, art version"><br><b>Alpine Lake</b><br><code>@alpine-lake</code><br><code>@alpine-lake-art</code></td><td align="center" valign="top"><img src="gallery/rocky-mountains.gif" width="120" alt="Rocky Mountains, clock face"> <img src="gallery/rocky-mountains-art.gif" width="120" alt="Rocky Mountains, art version"><br><b>Rocky Mountains</b><br><code>@rocky-mountains</code><br><code>@rocky-mountains-art</code></td><td align="center" valign="top"><img src="gallery/alpine-meadow.gif" width="120" alt="Alpine Meadow, clock face"> <img src="gallery/alpine-meadow-art.gif" width="120" alt="Alpine Meadow, art version"><br><b>Alpine Meadow</b><br><code>@alpine-meadow</code><br><code>@alpine-meadow-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/mount-fuji.gif" width="120" alt="Mount Fuji, clock face"> <img src="gallery/mount-fuji-art.gif" width="120" alt="Mount Fuji, art version"><br><b>Mount Fuji</b><br><code>@mount-fuji</code><br><code>@mount-fuji-art</code></td><td align="center" valign="top"><img src="gallery/himalayan-flags.gif" width="120" alt="Himalayan Prayer Flags, clock face"> <img src="gallery/himalayan-flags-art.gif" width="120" alt="Himalayan Prayer Flags, art version"><br><b>Himalayan Prayer Flags</b><br><code>@himalayan-flags</code><br><code>@himalayan-flags-art</code></td><td align="center" valign="top"><img src="gallery/volcano-island.gif" width="120" alt="Volcano Island, clock face"> <img src="gallery/volcano-island-art.gif" width="120" alt="Volcano Island, art version"><br><b>Volcano Island</b><br><code>@volcano-island</code><br><code>@volcano-island-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/grand-canyon.gif" width="120" alt="Grand Canyon, clock face"> <img src="gallery/grand-canyon-art.gif" width="120" alt="Grand Canyon, art version"><br><b>Grand Canyon</b><br><code>@grand-canyon</code><br><code>@grand-canyon-art</code></td></tr>
</table>

<a id="countryside"></a>

## Countryside

Hills, fields and farms.

<table>
<tr><td align="center" valign="top"><img src="gallery/tuscan-hills.gif" width="120" alt="Tuscan Hills, clock face"> <img src="gallery/tuscan-hills-art.gif" width="120" alt="Tuscan Hills, art version"><br><b>Tuscan Hills</b><br><code>@tuscan-hills</code><br><code>@tuscan-hills-art</code></td><td align="center" valign="top"><img src="gallery/english-countryside.gif" width="120" alt="English Countryside, clock face"> <img src="gallery/english-countryside-art.gif" width="120" alt="English Countryside, art version"><br><b>English Countryside</b><br><code>@english-countryside</code><br><code>@english-countryside-art</code></td><td align="center" valign="top"><img src="gallery/cliffs-of-moher.gif" width="120" alt="Cliffs of Moher, clock face"> <img src="gallery/cliffs-of-moher-art.gif" width="120" alt="Cliffs of Moher, art version"><br><b>Cliffs of Moher</b><br><code>@cliffs-of-moher</code><br><code>@cliffs-of-moher-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/scottish-highlands.gif" width="120" alt="Scottish Highlands, clock face"> <img src="gallery/scottish-highlands-art.gif" width="120" alt="Scottish Highlands, art version"><br><b>Scottish Highlands</b><br><code>@scottish-highlands</code><br><code>@scottish-highlands-art</code></td><td align="center" valign="top"><img src="gallery/lavender-fields.gif" width="120" alt="Lavender Fields, clock face"> <img src="gallery/lavender-fields-art.gif" width="120" alt="Lavender Fields, art version"><br><b>Lavender Fields</b><br><code>@lavender-fields</code><br><code>@lavender-fields-art</code></td><td align="center" valign="top"><img src="gallery/dutch-tulip-fields.gif" width="120" alt="Dutch Tulip Fields, clock face"> <img src="gallery/dutch-tulip-fields-art.gif" width="120" alt="Dutch Tulip Fields, art version"><br><b>Dutch Tulip Fields</b><br><code>@dutch-tulip-fields</code><br><code>@dutch-tulip-fields-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/prairie-farm.gif" width="120" alt="Prairie Farm, clock face"> <img src="gallery/prairie-farm-art.gif" width="120" alt="Prairie Farm, art version"><br><b>Prairie Farm</b><br><code>@prairie-farm</code><br><code>@prairie-farm-art</code></td></tr>
</table>

<a id="forests"></a>

## Forests and rivers

Woods, streams and wetlands.

<table>
<tr><td align="center" valign="top"><img src="gallery/redwood-forest.gif" width="120" alt="Redwood Forest, clock face"> <img src="gallery/redwood-forest-art.gif" width="120" alt="Redwood Forest, art version"><br><b>Redwood Forest</b><br><code>@redwood-forest</code><br><code>@redwood-forest-art</code></td><td align="center" valign="top"><img src="gallery/covered-bridge.gif" width="120" alt="Covered Bridge, clock face"> <img src="gallery/covered-bridge-art.gif" width="120" alt="Covered Bridge, art version"><br><b>Covered Bridge</b><br><code>@covered-bridge</code><br><code>@covered-bridge-art</code></td><td align="center" valign="top"><img src="gallery/bamboo-grove.gif" width="120" alt="Bamboo Grove, clock face"> <img src="gallery/bamboo-grove-art.gif" width="120" alt="Bamboo Grove, art version"><br><b>Bamboo Grove</b><br><code>@bamboo-grove</code><br><code>@bamboo-grove-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/rainforest-waterfall.gif" width="120" alt="Rainforest Waterfall, clock face"> <img src="gallery/rainforest-waterfall-art.gif" width="120" alt="Rainforest Waterfall, art version"><br><b>Rainforest Waterfall</b><br><code>@rainforest-waterfall</code><br><code>@rainforest-waterfall-art</code></td><td align="center" valign="top"><img src="gallery/lake-cabin.gif" width="120" alt="Lake Cabin, clock face"> <img src="gallery/lake-cabin-art.gif" width="120" alt="Lake Cabin, art version"><br><b>Lake Cabin</b><br><code>@lake-cabin</code><br><code>@lake-cabin-art</code></td><td align="center" valign="top"><img src="gallery/bayou-evening.gif" width="120" alt="Bayou Evening, clock face"> <img src="gallery/bayou-evening-art.gif" width="120" alt="Bayou Evening, art version"><br><b>Bayou Evening</b><br><code>@bayou-evening</code><br><code>@bayou-evening-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/marsh-sunrise.gif" width="120" alt="Marsh at Sunrise, clock face"> <img src="gallery/marsh-sunrise-art.gif" width="120" alt="Marsh at Sunrise, art version"><br><b>Marsh at Sunrise</b><br><code>@marsh-sunrise</code><br><code>@marsh-sunrise-art</code></td></tr>
</table>

<a id="water"></a>

## Water and hills

Reefs, waterfalls, lakes and bays.

<table>
<tr><td align="center" valign="top"><img src="gallery/coral-reef.gif" width="120" alt="Coral Reef, clock face"> <img src="gallery/coral-reef-art.gif" width="120" alt="Coral Reef, art version"><br><b>Coral Reef</b><br><code>@coral-reef</code><br><code>@coral-reef-art</code></td><td align="center" valign="top"><img src="gallery/kelp-otter.gif" width="120" alt="Kelp Forest Otter, clock face"> <img src="gallery/kelp-otter-art.gif" width="120" alt="Kelp Forest Otter, art version"><br><b>Kelp Forest Otter</b><br><code>@kelp-otter</code><br><code>@kelp-otter-art</code></td><td align="center" valign="top"><img src="gallery/icelandic-waterfall.gif" width="120" alt="Icelandic Waterfall, clock face"> <img src="gallery/icelandic-waterfall-art.gif" width="120" alt="Icelandic Waterfall, art version"><br><b>Icelandic Waterfall</b><br><code>@icelandic-waterfall</code><br><code>@icelandic-waterfall-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/rice-terraces.gif" width="120" alt="Rice Terraces, clock face"> <img src="gallery/rice-terraces-art.gif" width="120" alt="Rice Terraces, art version"><br><b>Rice Terraces</b><br><code>@rice-terraces</code><br><code>@rice-terraces-art</code></td><td align="center" valign="top"><img src="gallery/rainy-lake.gif" width="120" alt="Rainy Lake, clock face"> <img src="gallery/rainy-lake-art.gif" width="120" alt="Rainy Lake, art version"><br><b>Rainy Lake</b><br><code>@rainy-lake</code><br><code>@rainy-lake-art</code></td><td align="center" valign="top"><img src="gallery/rolling-hills.gif" width="120" alt="Rolling Hills, clock face"> <img src="gallery/rolling-hills-art.gif" width="120" alt="Rolling Hills, art version"><br><b>Rolling Hills</b><br><code>@rolling-hills</code><br><code>@rolling-hills-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/glacier-bay.gif" width="120" alt="Glacier Bay, clock face"> <img src="gallery/glacier-bay-art.gif" width="120" alt="Glacier Bay, art version"><br><b>Glacier Bay</b><br><code>@glacier-bay</code><br><code>@glacier-bay-art</code></td></tr>
</table>

<a id="places"></a>

## Deserts and places

Deserts, savanna and famous places.

<table>
<tr><td align="center" valign="top"><img src="gallery/sonoran-desert.gif" width="120" alt="Sonoran Desert, clock face"> <img src="gallery/sonoran-desert-art.gif" width="120" alt="Sonoran Desert, art version"><br><b>Sonoran Desert</b><br><code>@sonoran-desert</code><br><code>@sonoran-desert-art</code></td><td align="center" valign="top"><img src="gallery/monument-valley.gif" width="120" alt="Monument Valley, clock face"> <img src="gallery/monument-valley-art.gif" width="120" alt="Monument Valley, art version"><br><b>Monument Valley</b><br><code>@monument-valley</code><br><code>@monument-valley-art</code></td><td align="center" valign="top"><img src="gallery/savanna-sunset.gif" width="120" alt="Savanna Sunset, clock face"> <img src="gallery/savanna-sunset-art.gif" width="120" alt="Savanna Sunset, art version"><br><b>Savanna Sunset</b><br><code>@savanna-sunset</code><br><code>@savanna-sunset-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/desert-dunes.gif" width="120" alt="Desert Dunes, clock face"> <img src="gallery/desert-dunes-art.gif" width="120" alt="Desert Dunes, art version"><br><b>Desert Dunes</b><br><code>@desert-dunes</code><br><code>@desert-dunes-art</code></td><td align="center" valign="top"><img src="gallery/santorini.gif" width="120" alt="Santorini, clock face"> <img src="gallery/santorini-art.gif" width="120" alt="Santorini, art version"><br><b>Santorini</b><br><code>@santorini</code><br><code>@santorini-art</code></td><td align="center" valign="top"><img src="gallery/venice-canal.gif" width="120" alt="Venice Canal, clock face"> <img src="gallery/venice-canal-art.gif" width="120" alt="Venice Canal, art version"><br><b>Venice Canal</b><br><code>@venice-canal</code><br><code>@venice-canal-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/hot-air-balloons.gif" width="120" alt="Hot Air Balloons, clock face"> <img src="gallery/hot-air-balloons-art.gif" width="120" alt="Hot Air Balloons, art version"><br><b>Hot Air Balloons</b><br><code>@hot-air-balloons</code><br><code>@hot-air-balloons-art</code></td></tr>
</table>

<a id="night"></a>

## Night

Stars, moonlight, city lights and a quiet garden.

<table>
<tr><td align="center" valign="top"><img src="gallery/northern-lights.gif" width="120" alt="Northern Lights, clock face"> <img src="gallery/northern-lights-art.gif" width="120" alt="Northern Lights, art version"><br><b>Northern Lights</b><br><code>@northern-lights</code><br><code>@northern-lights-art</code></td><td align="center" valign="top"><img src="gallery/desert-night.gif" width="120" alt="Desert Night, clock face"> <img src="gallery/desert-night-art.gif" width="120" alt="Desert Night, art version"><br><b>Desert Night</b><br><code>@desert-night</code><br><code>@desert-night-art</code></td><td align="center" valign="top"><img src="gallery/moonlit-sea.gif" width="120" alt="Moonlit Sea, clock face"> <img src="gallery/moonlit-sea-art.gif" width="120" alt="Moonlit Sea, art version"><br><b>Moonlit Sea</b><br><code>@moonlit-sea</code><br><code>@moonlit-sea-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/firefly-meadow.gif" width="120" alt="Firefly Meadow, clock face"> <img src="gallery/firefly-meadow-art.gif" width="120" alt="Firefly Meadow, art version"><br><b>Firefly Meadow</b><br><code>@firefly-meadow</code><br><code>@firefly-meadow-art</code></td><td align="center" valign="top"><img src="gallery/city-lights.gif" width="120" alt="City Lights, clock face"> <img src="gallery/city-lights-art.gif" width="120" alt="City Lights, art version"><br><b>City Lights</b><br><code>@city-lights</code><br><code>@city-lights-art</code></td><td align="center" valign="top"><img src="gallery/koi-pond.gif" width="120" alt="Koi Pond, clock face"> <img src="gallery/koi-pond-art.gif" width="120" alt="Koi Pond, art version"><br><b>Koi Pond</b><br><code>@koi-pond</code><br><code>@koi-pond-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/mountain-village.gif" width="120" alt="Mountain Village, clock face"> <img src="gallery/mountain-village-art.gif" width="120" alt="Mountain Village, art version"><br><b>Mountain Village</b><br><code>@mountain-village</code><br><code>@mountain-village-art</code></td></tr>
</table>

<a id="winter-nights"></a>

## Winter Nights

Snowy nights and the holidays from the solstice to New Year's Day.

<table>
<tr><td align="center" valign="top"><img src="gallery/winter-solstice.gif" width="120" alt="Longest Night, clock face"> <img src="gallery/winter-solstice-art.gif" width="120" alt="Longest Night, art version"><br><b>Longest Night</b><br><code>@winter-solstice</code><br><code>@winter-solstice-art</code></td><td align="center" valign="top"><img src="gallery/snow-globe.gif" width="120" alt="Snow Globe, clock face"> <img src="gallery/snow-globe-art.gif" width="120" alt="Snow Globe, art version"><br><b>Snow Globe</b><br><code>@snow-globe</code><br><code>@snow-globe-art</code></td><td align="center" valign="top"><img src="gallery/gingerbread-house.gif" width="120" alt="Gingerbread House, clock face"> <img src="gallery/gingerbread-house-art.gif" width="120" alt="Gingerbread House, art version"><br><b>Gingerbread House</b><br><code>@gingerbread-house</code><br><code>@gingerbread-house-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/christmas-eve-sleigh.gif" width="120" alt="Christmas Eve, clock face"> <img src="gallery/christmas-eve-sleigh-art.gif" width="120" alt="Christmas Eve, art version"><br><b>Christmas Eve</b><br><code>@christmas-eve-sleigh</code><br><code>@christmas-eve-sleigh-art</code></td><td align="center" valign="top"><img src="gallery/christmas-morning.gif" width="120" alt="Christmas Morning, clock face"> <img src="gallery/christmas-morning-art.gif" width="120" alt="Christmas Morning, art version"><br><b>Christmas Morning</b><br><code>@christmas-morning</code><br><code>@christmas-morning-art</code></td><td align="center" valign="top"><img src="gallery/kwanzaa-kinara.gif" width="120" alt="Kwanzaa, clock face"> <img src="gallery/kwanzaa-kinara-art.gif" width="120" alt="Kwanzaa, art version"><br><b>Kwanzaa</b><br><code>@kwanzaa-kinara</code><br><code>@kwanzaa-kinara-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/quebec-winter.gif" width="120" alt="Old Québec, clock face"> <img src="gallery/quebec-winter-art.gif" width="120" alt="Old Québec, art version"><br><b>Old Québec</b><br><code>@quebec-winter</code><br><code>@quebec-winter-art</code></td><td align="center" valign="top"><img src="gallery/skating-pond.gif" width="120" alt="Skating Pond, clock face"> <img src="gallery/skating-pond-art.gif" width="120" alt="Skating Pond, art version"><br><b>Skating Pond</b><br><code>@skating-pond</code><br><code>@skating-pond-art</code></td><td align="center" valign="top"><img src="gallery/sledding-hill.gif" width="120" alt="Sledding Hill, clock face"> <img src="gallery/sledding-hill-art.gif" width="120" alt="Sledding Hill, art version"><br><b>Sledding Hill</b><br><code>@sledding-hill</code><br><code>@sledding-hill-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/cocoa-window.gif" width="120" alt="Cocoa by the Window, clock face"> <img src="gallery/cocoa-window-art.gif" width="120" alt="Cocoa by the Window, art version"><br><b>Cocoa by the Window</b><br><code>@cocoa-window</code><br><code>@cocoa-window-art</code></td><td align="center" valign="top"><img src="gallery/new-year-countdown.gif" width="120" alt="Countdown, clock face"> <img src="gallery/new-year-countdown-art.gif" width="120" alt="Countdown, art version"><br><b>Countdown</b><br><code>@new-year-countdown</code><br><code>@new-year-countdown-art</code></td><td align="center" valign="top"><img src="gallery/first-sunrise.gif" width="120" alt="First Sunrise, clock face"> <img src="gallery/first-sunrise-art.gif" width="120" alt="First Sunrise, art version"><br><b>First Sunrise</b><br><code>@first-sunrise</code><br><code>@first-sunrise-art</code></td></tr>
</table>

<a id="coffee-bar"></a>

## Coffee Bar

The café counter and its cups: an espresso pull, latte art, matcha and ube, and coffee brewed round the world.

<table>
<tr><td align="center" valign="top"><img src="gallery/espresso-pull.gif" width="120" alt="Espresso Pull, clock face"> <img src="gallery/espresso-pull-art.gif" width="120" alt="Espresso Pull, art version"><br><b>Espresso Pull</b><br><code>@espresso-pull</code><br><code>@espresso-pull-art</code></td><td align="center" valign="top"><img src="gallery/latte-art.gif" width="120" alt="Latte Art, clock face"> <img src="gallery/latte-art-art.gif" width="120" alt="Latte Art, art version"><br><b>Latte Art</b><br><code>@latte-art</code><br><code>@latte-art-art</code></td><td align="center" valign="top"><img src="gallery/matcha-latte.gif" width="120" alt="Matcha Latte, clock face"> <img src="gallery/matcha-latte-art.gif" width="120" alt="Matcha Latte, art version"><br><b>Matcha Latte</b><br><code>@matcha-latte</code><br><code>@matcha-latte-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/ube-latte.gif" width="120" alt="Ube Latte, clock face"> <img src="gallery/ube-latte-art.gif" width="120" alt="Ube Latte, art version"><br><b>Ube Latte</b><br><code>@ube-latte</code><br><code>@ube-latte-art</code></td><td align="center" valign="top"><img src="gallery/latte-heart.gif" width="120" alt="Latte Heart, clock face"> <img src="gallery/latte-heart-art.gif" width="120" alt="Latte Heart, art version"><br><b>Latte Heart</b><br><code>@latte-heart</code><br><code>@latte-heart-art</code></td><td align="center" valign="top"><img src="gallery/latte-rosetta.gif" width="120" alt="Latte Rosetta, clock face"> <img src="gallery/latte-rosetta-art.gif" width="120" alt="Latte Rosetta, art version"><br><b>Latte Rosetta</b><br><code>@latte-rosetta</code><br><code>@latte-rosetta-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/latte-swan.gif" width="120" alt="Latte Swan, clock face"> <img src="gallery/latte-swan-art.gif" width="120" alt="Latte Swan, art version"><br><b>Latte Swan</b><br><code>@latte-swan</code><br><code>@latte-swan-art</code></td><td align="center" valign="top"><img src="gallery/latte-teddy.gif" width="120" alt="Latte Teddy, clock face"> <img src="gallery/latte-teddy-art.gif" width="120" alt="Latte Teddy, art version"><br><b>Latte Teddy</b><br><code>@latte-teddy</code><br><code>@latte-teddy-art</code></td><td align="center" valign="top"><img src="gallery/latte-tulip.gif" width="120" alt="Latte Tulip, clock face"> <img src="gallery/latte-tulip-art.gif" width="120" alt="Latte Tulip, art version"><br><b>Latte Tulip</b><br><code>@latte-tulip</code><br><code>@latte-tulip-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/moka-pot.gif" width="120" alt="Moka Pot, clock face"> <img src="gallery/moka-pot-art.gif" width="120" alt="Moka Pot, art version"><br><b>Moka Pot</b><br><code>@moka-pot</code><br><code>@moka-pot-art</code></td><td align="center" valign="top"><img src="gallery/pour-over.gif" width="120" alt="Pour-Over, clock face"> <img src="gallery/pour-over-art.gif" width="120" alt="Pour-Over, art version"><br><b>Pour-Over</b><br><code>@pour-over</code><br><code>@pour-over-art</code></td><td align="center" valign="top"><img src="gallery/phin-drip.gif" width="120" alt="Vietnamese Iced Coffee, clock face"> <img src="gallery/phin-drip-art.gif" width="120" alt="Vietnamese Iced Coffee, art version"><br><b>Vietnamese Iced Coffee</b><br><code>@phin-drip</code><br><code>@phin-drip-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/turkish-coffee.gif" width="120" alt="Turkish Coffee, clock face"> <img src="gallery/turkish-coffee-art.gif" width="120" alt="Turkish Coffee, art version"><br><b>Turkish Coffee</b><br><code>@turkish-coffee</code><br><code>@turkish-coffee-art</code></td><td align="center" valign="top"><img src="gallery/cafe-counter.gif" width="120" alt="Morning Café, clock face"> <img src="gallery/cafe-counter-art.gif" width="120" alt="Morning Café, art version"><br><b>Morning Café</b><br><code>@cafe-counter</code><br><code>@cafe-counter-art</code></td><td align="center" valign="top"><img src="gallery/affogato.gif" width="120" alt="Affogato, clock face"> <img src="gallery/affogato-art.gif" width="120" alt="Affogato, art version"><br><b>Affogato</b><br><code>@affogato</code><br><code>@affogato-art</code></td></tr>
</table>

<a id="film-after-dark"></a>

## Film: After Dark

Film genres at night: noir, the heist, the mystery train, the spy, the haunted house, the drive-in, the gothic castle, the laboratory and the speakeasy.

<table>
<tr><td align="center" valign="top"><img src="gallery/noir-office.gif" width="120" alt="The Detective's Office, clock face"> <img src="gallery/noir-office-art.gif" width="120" alt="The Detective's Office, art version"><br><b>The Detective's Office</b><br><code>@noir-office</code><br><code>@noir-office-art</code></td><td align="center" valign="top"><img src="gallery/noir-alley.gif" width="120" alt="Rain-Slick Alley, clock face"> <img src="gallery/noir-alley-art.gif" width="120" alt="Rain-Slick Alley, art version"><br><b>Rain-Slick Alley</b><br><code>@noir-alley</code><br><code>@noir-alley-art</code></td><td align="center" valign="top"><img src="gallery/heist-vault.gif" width="120" alt="The Vault Job, clock face"> <img src="gallery/heist-vault-art.gif" width="120" alt="The Vault Job, art version"><br><b>The Vault Job</b><br><code>@heist-vault</code><br><code>@heist-vault-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/night-train-mystery.gif" width="120" alt="Night Train, clock face"> <img src="gallery/night-train-mystery-art.gif" width="120" alt="Night Train, art version"><br><b>Night Train</b><br><code>@night-train-mystery</code><br><code>@night-train-mystery-art</code></td><td align="center" valign="top"><img src="gallery/spy-rooftop.gif" width="120" alt="Rooftop Rendezvous, clock face"> <img src="gallery/spy-rooftop-art.gif" width="120" alt="Rooftop Rendezvous, art version"><br><b>Rooftop Rendezvous</b><br><code>@spy-rooftop</code><br><code>@spy-rooftop-art</code></td><td align="center" valign="top"><img src="gallery/house-on-the-hill.gif" width="120" alt="The House on the Hill, clock face"> <img src="gallery/house-on-the-hill-art.gif" width="120" alt="The House on the Hill, art version"><br><b>The House on the Hill</b><br><code>@house-on-the-hill</code><br><code>@house-on-the-hill-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/drive-in.gif" width="120" alt="Drive-In Double Feature, clock face"> <img src="gallery/drive-in-art.gif" width="120" alt="Drive-In Double Feature, art version"><br><b>Drive-In Double Feature</b><br><code>@drive-in</code><br><code>@drive-in-art</code></td><td align="center" valign="top"><img src="gallery/gothic-castle.gif" width="120" alt="Gothic Castle, clock face"> <img src="gallery/gothic-castle-art.gif" width="120" alt="Gothic Castle, art version"><br><b>Gothic Castle</b><br><code>@gothic-castle</code><br><code>@gothic-castle-art</code></td><td align="center" valign="top"><img src="gallery/mad-lab.gif" width="120" alt="The Laboratory, clock face"> <img src="gallery/mad-lab-art.gif" width="120" alt="The Laboratory, art version"><br><b>The Laboratory</b><br><code>@mad-lab</code><br><code>@mad-lab-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/speakeasy.gif" width="120" alt="Speakeasy, clock face"> <img src="gallery/speakeasy-art.gif" width="120" alt="Speakeasy, art version"><br><b>Speakeasy</b><br><code>@speakeasy</code><br><code>@speakeasy-art</code></td></tr>
</table>

<a id="games-arcade-night"></a>

## Games: Arcade Night

An arcade after closing, and a game of our own for each arcade genre.

<table>
<tr><td align="center" valign="top"><img src="gallery/arcade-after-hours.gif" width="120" alt="Arcade After Hours, clock face"> <img src="gallery/arcade-after-hours-art.gif" width="120" alt="Arcade After Hours, art version"><br><b>Arcade After Hours</b><br><code>@arcade-after-hours</code><br><code>@arcade-after-hours-art</code></td><td align="center" valign="top"><img src="gallery/platformer-fox.gif" width="120" alt="Fox Run, clock face"> <img src="gallery/platformer-fox-art.gif" width="120" alt="Fox Run, art version"><br><b>Fox Run</b><br><code>@platformer-fox</code><br><code>@platformer-fox-art</code></td><td align="center" valign="top"><img src="gallery/star-shooter.gif" width="120" alt="Star Shooter, clock face"> <img src="gallery/star-shooter-art.gif" width="120" alt="Star Shooter, art version"><br><b>Star Shooter</b><br><code>@star-shooter</code><br><code>@star-shooter-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/brick-breaker.gif" width="120" alt="Brick Breaker, clock face"> <img src="gallery/brick-breaker-art.gif" width="120" alt="Brick Breaker, art version"><br><b>Brick Breaker</b><br><code>@brick-breaker</code><br><code>@brick-breaker-art</code></td><td align="center" valign="top"><img src="gallery/pinball-table.gif" width="120" alt="Pinball Table, clock face"> <img src="gallery/pinball-table-art.gif" width="120" alt="Pinball Table, art version"><br><b>Pinball Table</b><br><code>@pinball-table</code><br><code>@pinball-table-art</code></td><td align="center" valign="top"><img src="gallery/hedge-maze-chase.gif" width="120" alt="Hedge Maze, clock face"> <img src="gallery/hedge-maze-chase-art.gif" width="120" alt="Hedge Maze, art version"><br><b>Hedge Maze</b><br><code>@hedge-maze-chase</code><br><code>@hedge-maze-chase-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/street-brawler.gif" width="120" alt="Neon Brawl, clock face"> <img src="gallery/street-brawler-art.gif" width="120" alt="Neon Brawl, art version"><br><b>Neon Brawl</b><br><code>@street-brawler</code><br><code>@street-brawler-art</code></td><td align="center" valign="top"><img src="gallery/top-down-racer.gif" width="120" alt="Top-Down Racer, clock face"> <img src="gallery/top-down-racer-art.gif" width="120" alt="Top-Down Racer, art version"><br><b>Top-Down Racer</b><br><code>@top-down-racer</code><br><code>@top-down-racer-art</code></td><td align="center" valign="top"><img src="gallery/dance-pad.gif" width="120" alt="Dance Machine, clock face"> <img src="gallery/dance-pad-art.gif" width="120" alt="Dance Machine, art version"><br><b>Dance Machine</b><br><code>@dance-pad</code><br><code>@dance-pad-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/claw-machine.gif" width="120" alt="Claw Machine, clock face"> <img src="gallery/claw-machine-art.gif" width="120" alt="Claw Machine, art version"><br><b>Claw Machine</b><br><code>@claw-machine</code><br><code>@claw-machine-art</code></td></tr>
</table>

<a id="brioche"></a>

## Brioche

The loaf in the Brioche Pixels picture, fresh out of the oven.

<table>
<tr><td align="center" valign="top"><img src="gallery/hello-brioche.gif" width="120" alt="Hello, I'm Brioche, clock face"> <img src="gallery/hello-brioche-art.gif" width="120" alt="Hello, I'm Brioche, art version"><br><b>Hello, I'm Brioche</b><br><code>@hello-brioche</code><br><code>@hello-brioche-art</code></td></tr>
</table>

<a id="lanterns-and-hearts"></a>

## Lanterns and Hearts

The February holidays: Lunar New Year, Groundhog Day, the start of Ramadan, Mardi Gras and Valentine's, by lantern light.

<table>
<tr><td align="center" valign="top"><img src="gallery/lantern-street.gif" width="120" alt="Lantern Street, clock face"> <img src="gallery/lantern-street-art.gif" width="120" alt="Lantern Street, art version"><br><b>Lantern Street</b><br><code>@lantern-street</code><br><code>@lantern-street-art</code></td><td align="center" valign="top"><img src="gallery/groundhog-day.gif" width="120" alt="Groundhog Day, clock face"> <img src="gallery/groundhog-day-art.gif" width="120" alt="Groundhog Day, art version"><br><b>Groundhog Day</b><br><code>@groundhog-day</code><br><code>@groundhog-day-art</code></td><td align="center" valign="top"><img src="gallery/lion-dance.gif" width="120" alt="Lion Dance, clock face"> <img src="gallery/lion-dance-art.gif" width="120" alt="Lion Dance, art version"><br><b>Lion Dance</b><br><code>@lion-dance</code><br><code>@lion-dance-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/red-envelopes.gif" width="120" alt="Red Envelopes, clock face"> <img src="gallery/red-envelopes-art.gif" width="120" alt="Red Envelopes, art version"><br><b>Red Envelopes</b><br><code>@red-envelopes</code><br><code>@red-envelopes-art</code></td><td align="center" valign="top"><img src="gallery/firecracker-gate.gif" width="120" alt="Firecracker Gate, clock face"> <img src="gallery/firecracker-gate-art.gif" width="120" alt="Firecracker Gate, art version"><br><b>Firecracker Gate</b><br><code>@firecracker-gate</code><br><code>@firecracker-gate-art</code></td><td align="center" valign="top"><img src="gallery/year-of-the-goat.gif" width="120" alt="Year of the Goat, clock face"> <img src="gallery/year-of-the-goat-art.gif" width="120" alt="Year of the Goat, art version"><br><b>Year of the Goat</b><br><code>@year-of-the-goat</code><br><code>@year-of-the-goat-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/ramadan-lanterns.gif" width="120" alt="Ramadan Lanterns, clock face"> <img src="gallery/ramadan-lanterns-art.gif" width="120" alt="Ramadan Lanterns, art version"><br><b>Ramadan Lanterns</b><br><code>@ramadan-lanterns</code><br><code>@ramadan-lanterns-art</code></td><td align="center" valign="top"><img src="gallery/mardi-gras-parade.gif" width="120" alt="Mardi Gras, clock face"> <img src="gallery/mardi-gras-parade-art.gif" width="120" alt="Mardi Gras, art version"><br><b>Mardi Gras</b><br><code>@mardi-gras-parade</code><br><code>@mardi-gras-parade-art</code></td><td align="center" valign="top"><img src="gallery/love-letters.gif" width="120" alt="Love Letters, clock face"> <img src="gallery/love-letters-art.gif" width="120" alt="Love Letters, art version"><br><b>Love Letters</b><br><code>@love-letters</code><br><code>@love-letters-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/penguin-pebble.gif" width="120" alt="The Pebble, clock face"> <img src="gallery/penguin-pebble-art.gif" width="120" alt="The Pebble, art version"><br><b>The Pebble</b><br><code>@penguin-pebble</code><br><code>@penguin-pebble-art</code></td><td align="center" valign="top"><img src="gallery/valentine-window.gif" width="120" alt="Café for Two, clock face"> <img src="gallery/valentine-window-art.gif" width="120" alt="Café for Two, art version"><br><b>Café for Two</b><br><code>@valentine-window</code><br><code>@valentine-window-art</code></td></tr>
</table>

<a id="cities-after-dark"></a>

## Cities after Dark

Cities at dusk and night, lit by windows, street lamps and shop signs.

<table>
<tr><td align="center" valign="top"><img src="gallery/tokyo-side-street.gif" width="120" alt="Tokyo Side Street, clock face"> <img src="gallery/tokyo-side-street-art.gif" width="120" alt="Tokyo Side Street, art version"><br><b>Tokyo Side Street</b><br><code>@tokyo-side-street</code><br><code>@tokyo-side-street-art</code></td><td align="center" valign="top"><img src="gallery/harbour-lights.gif" width="120" alt="Harbour Lights, clock face"> <img src="gallery/harbour-lights-art.gif" width="120" alt="Harbour Lights, art version"><br><b>Harbour Lights</b><br><code>@harbour-lights</code><br><code>@harbour-lights-art</code></td><td align="center" valign="top"><img src="gallery/water-towers.gif" width="120" alt="Water Towers, clock face"> <img src="gallery/water-towers-art.gif" width="120" alt="Water Towers, art version"><br><b>Water Towers</b><br><code>@water-towers</code><br><code>@water-towers-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/canal-houses.gif" width="120" alt="Canal Houses, clock face"> <img src="gallery/canal-houses-art.gif" width="120" alt="Canal Houses, art version"><br><b>Canal Houses</b><br><code>@canal-houses</code><br><code>@canal-houses-art</code></td><td align="center" valign="top"><img src="gallery/lisbon-tram.gif" width="120" alt="Lisbon Tram, clock face"> <img src="gallery/lisbon-tram-art.gif" width="120" alt="Lisbon Tram, art version"><br><b>Lisbon Tram</b><br><code>@lisbon-tram</code><br><code>@lisbon-tram-art</code></td><td align="center" valign="top"><img src="gallery/lantern-river.gif" width="120" alt="Lantern River, clock face"> <img src="gallery/lantern-river-art.gif" width="120" alt="Lantern River, art version"><br><b>Lantern River</b><br><code>@lantern-river</code><br><code>@lantern-river-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/night-market.gif" width="120" alt="Night Market, clock face"> <img src="gallery/night-market-art.gif" width="120" alt="Night Market, art version"><br><b>Night Market</b><br><code>@night-market</code><br><code>@night-market-art</code></td><td align="center" valign="top"><img src="gallery/havana-seawall.gif" width="120" alt="Havana Seawall, clock face"> <img src="gallery/havana-seawall-art.gif" width="120" alt="Havana Seawall, art version"><br><b>Havana Seawall</b><br><code>@havana-seawall</code><br><code>@havana-seawall-art</code></td><td align="center" valign="top"><img src="gallery/bosphorus-ferry.gif" width="120" alt="Bosphorus Ferry, clock face"> <img src="gallery/bosphorus-ferry-art.gif" width="120" alt="Bosphorus Ferry, art version"><br><b>Bosphorus Ferry</b><br><code>@bosphorus-ferry</code><br><code>@bosphorus-ferry-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/bay-cable-car.gif" width="120" alt="Cable Car to the Rock, clock face"> <img src="gallery/bay-cable-car-art.gif" width="120" alt="Cable Car to the Rock, art version"><br><b>Cable Car to the Rock</b><br><code>@bay-cable-car</code><br><code>@bay-cable-car-art</code></td></tr>
</table>

<a id="music-late-night-radio"></a>

## Music I: Late Night Radio

Music genres late at night, each scene lit by its own music.

<table>
<tr><td align="center" valign="top"><img src="gallery/synthwave-drive.gif" width="120" alt="Synthwave Drive, clock face"> <img src="gallery/synthwave-drive-art.gif" width="120" alt="Synthwave Drive, art version"><br><b>Synthwave Drive</b><br><code>@synthwave-drive</code><br><code>@synthwave-drive-art</code></td><td align="center" valign="top"><img src="gallery/jazz-trio.gif" width="120" alt="Jazz Trio, clock face"> <img src="gallery/jazz-trio-art.gif" width="120" alt="Jazz Trio, art version"><br><b>Jazz Trio</b><br><code>@jazz-trio</code><br><code>@jazz-trio-art</code></td><td align="center" valign="top"><img src="gallery/blues-porch.gif" width="120" alt="Blues Porch, clock face"> <img src="gallery/blues-porch-art.gif" width="120" alt="Blues Porch, art version"><br><b>Blues Porch</b><br><code>@blues-porch</code><br><code>@blues-porch-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/rainy-day-beats.gif" width="120" alt="Rainy Day Beats, clock face"> <img src="gallery/rainy-day-beats-art.gif" width="120" alt="Rainy Day Beats, art version"><br><b>Rainy Day Beats</b><br><code>@rainy-day-beats</code><br><code>@rainy-day-beats-art</code></td><td align="center" valign="top"><img src="gallery/disco-floor.gif" width="120" alt="Disco Floor, clock face"> <img src="gallery/disco-floor-art.gif" width="120" alt="Disco Floor, art version"><br><b>Disco Floor</b><br><code>@disco-floor</code><br><code>@disco-floor-art</code></td><td align="center" valign="top"><img src="gallery/vaporwave-mall.gif" width="120" alt="Empty Mall, clock face"> <img src="gallery/vaporwave-mall-art.gif" width="120" alt="Empty Mall, art version"><br><b>Empty Mall</b><br><code>@vaporwave-mall</code><br><code>@vaporwave-mall-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/karaoke-booth.gif" width="120" alt="Karaoke Booth, clock face"> <img src="gallery/karaoke-booth-art.gif" width="120" alt="Karaoke Booth, art version"><br><b>Karaoke Booth</b><br><code>@karaoke-booth</code><br><code>@karaoke-booth-art</code></td></tr>
</table>

<a id="artists-floating-world"></a>

## Artists I: The Floating World

Japanese woodblock prints by Hokusai and Hiroshige, redrawn at 64 pixels, each with a little motion of its own.

<table>
<tr><td align="center" valign="top"><img src="gallery/great-wave.gif" width="120" alt="The Great Wave, clock face"> <img src="gallery/great-wave-art.gif" width="120" alt="The Great Wave, art version"><br><b>The Great Wave</b><br><code>@great-wave</code><br><code>@great-wave-art</code></td><td align="center" valign="top"><img src="gallery/red-fuji.gif" width="120" alt="Red Fuji, clock face"> <img src="gallery/red-fuji-art.gif" width="120" alt="Red Fuji, art version"><br><b>Red Fuji</b><br><code>@red-fuji</code><br><code>@red-fuji-art</code></td><td align="center" valign="top"><img src="gallery/plum-garden.gif" width="120" alt="Plum Garden, clock face"> <img src="gallery/plum-garden-art.gif" width="120" alt="Plum Garden, art version"><br><b>Plum Garden</b><br><code>@plum-garden</code><br><code>@plum-garden-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/sudden-shower.gif" width="120" alt="Sudden Shower, clock face"> <img src="gallery/sudden-shower-art.gif" width="120" alt="Sudden Shower, art version"><br><b>Sudden Shower</b><br><code>@sudden-shower</code><br><code>@sudden-shower-art</code></td><td align="center" valign="top"><img src="gallery/evening-snow.gif" width="120" alt="Evening Snow, clock face"> <img src="gallery/evening-snow-art.gif" width="120" alt="Evening Snow, art version"><br><b>Evening Snow</b><br><code>@evening-snow</code><br><code>@evening-snow-art</code></td><td align="center" valign="top"><img src="gallery/ryogoku-fireworks.gif" width="120" alt="Fireworks at Ryōgoku, clock face"> <img src="gallery/ryogoku-fireworks-art.gif" width="120" alt="Fireworks at Ryōgoku, art version"><br><b>Fireworks at Ryōgoku</b><br><code>@ryogoku-fireworks</code><br><code>@ryogoku-fireworks-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/moon-pine.gif" width="120" alt="Moon Pine, clock face"> <img src="gallery/moon-pine-art.gif" width="120" alt="Moon Pine, art version"><br><b>Moon Pine</b><br><code>@moon-pine</code><br><code>@moon-pine-art</code></td></tr>
</table>

<a id="days-to-mark"></a>

## Days to Mark

Days worth marking through the year, each with a scene of its own.

<table>
<tr><td align="center" valign="top"><img src="gallery/sled-dogs.gif" width="120" alt="Sled Dogs, clock face"> <img src="gallery/sled-dogs-art.gif" width="120" alt="Sled Dogs, art version"><br><b>Sled Dogs</b><br><code>@sled-dogs</code><br><code>@sled-dogs-art</code></td><td align="center" valign="top"><img src="gallery/eid-moon.gif" width="120" alt="Eid al-Fitr, clock face"> <img src="gallery/eid-moon-art.gif" width="120" alt="Eid al-Fitr, art version"><br><b>Eid al-Fitr</b><br><code>@eid-moon</code><br><code>@eid-moon-art</code></td><td align="center" valign="top"><img src="gallery/glitch.gif" width="120" alt="Glitch, clock face"> <img src="gallery/glitch-art.gif" width="120" alt="Glitch, art version"><br><b>Glitch</b><br><code>@glitch</code><br><code>@glitch-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/seder-table.gif" width="120" alt="Seder Table, clock face"> <img src="gallery/seder-table-art.gif" width="120" alt="Seder Table, art version"><br><b>Seder Table</b><br><code>@seder-table</code><br><code>@seder-table-art</code></td><td align="center" valign="top"><img src="gallery/earth-day.gif" width="120" alt="Earth Day, clock face"> <img src="gallery/earth-day-art.gif" width="120" alt="Earth Day, art version"><br><b>Earth Day</b><br><code>@earth-day</code><br><code>@earth-day-art</code></td><td align="center" valign="top"><img src="gallery/carp-streamers.gif" width="120" alt="Carp Streamers, clock face"> <img src="gallery/carp-streamers-art.gif" width="120" alt="Carp Streamers, art version"><br><b>Carp Streamers</b><br><code>@carp-streamers</code><br><code>@carp-streamers-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/flowers-for-mom.gif" width="120" alt="Flowers for Mom, clock face"> <img src="gallery/flowers-for-mom-art.gif" width="120" alt="Flowers for Mom, art version"><br><b>Flowers for Mom</b><br><code>@flowers-for-mom</code><br><code>@flowers-for-mom-art</code></td><td align="center" valign="top"><img src="gallery/sea-turtle.gif" width="120" alt="Sea Turtle, clock face"> <img src="gallery/sea-turtle-art.gif" width="120" alt="Sea Turtle, art version"><br><b>Sea Turtle</b><br><code>@sea-turtle</code><br><code>@sea-turtle-art</code></td><td align="center" valign="top"><img src="gallery/poppy-field.gif" width="120" alt="Poppy Field, clock face"> <img src="gallery/poppy-field-art.gif" width="120" alt="Poppy Field, art version"><br><b>Poppy Field</b><br><code>@poppy-field</code><br><code>@poppy-field-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/pride-parade.gif" width="120" alt="Pride Parade, clock face"> <img src="gallery/pride-parade-art.gif" width="120" alt="Pride Parade, art version"><br><b>Pride Parade</b><br><code>@pride-parade</code><br><code>@pride-parade-art</code></td><td align="center" valign="top"><img src="gallery/juneteenth.gif" width="120" alt="Juneteenth, clock face"> <img src="gallery/juneteenth-art.gif" width="120" alt="Juneteenth, art version"><br><b>Juneteenth</b><br><code>@juneteenth</code><br><code>@juneteenth-art</code></td><td align="center" valign="top"><img src="gallery/fathers-day.gif" width="120" alt="Father's Day, clock face"> <img src="gallery/fathers-day-art.gif" width="120" alt="Father's Day, art version"><br><b>Father's Day</b><br><code>@fathers-day</code><br><code>@fathers-day-art</code></td></tr>
</table>

<a id="film-frontier"></a>

## Film II: Frontier and Adventure

Adventure film genres, each a scene of our own: the western, the cattle drive, the sea battle, jungle ruins, the duel, the mountain temple, the caravan, the road movie and the siege.

<table>
<tr><td align="center" valign="top"><img src="gallery/high-noon-street.gif" width="120" alt="High Noon, clock face"> <img src="gallery/high-noon-street-art.gif" width="120" alt="High Noon, art version"><br><b>High Noon</b><br><code>@high-noon-street</code><br><code>@high-noon-street-art</code></td><td align="center" valign="top"><img src="gallery/cattle-drive.gif" width="120" alt="Cattle Drive, clock face"> <img src="gallery/cattle-drive-art.gif" width="120" alt="Cattle Drive, art version"><br><b>Cattle Drive</b><br><code>@cattle-drive</code><br><code>@cattle-drive-art</code></td><td align="center" valign="top"><img src="gallery/broadside.gif" width="120" alt="Broadside, clock face"> <img src="gallery/broadside-art.gif" width="120" alt="Broadside, art version"><br><b>Broadside</b><br><code>@broadside</code><br><code>@broadside-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/jungle-ruins.gif" width="120" alt="Jungle Ruins, clock face"> <img src="gallery/jungle-ruins-art.gif" width="120" alt="Jungle Ruins, art version"><br><b>Jungle Ruins</b><br><code>@jungle-ruins</code><br><code>@jungle-ruins-art</code></td><td align="center" valign="top"><img src="gallery/samurai-duel.gif" width="120" alt="Duel in the Grass, clock face"> <img src="gallery/samurai-duel-art.gif" width="120" alt="Duel in the Grass, art version"><br><b>Duel in the Grass</b><br><code>@samurai-duel</code><br><code>@samurai-duel-art</code></td><td align="center" valign="top"><img src="gallery/mountain-temple.gif" width="120" alt="Mountain Temple, clock face"> <img src="gallery/mountain-temple-art.gif" width="120" alt="Mountain Temple, art version"><br><b>Mountain Temple</b><br><code>@mountain-temple</code><br><code>@mountain-temple-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/caravan.gif" width="120" alt="Caravan, clock face"> <img src="gallery/caravan-art.gif" width="120" alt="Caravan, art version"><br><b>Caravan</b><br><code>@caravan</code><br><code>@caravan-art</code></td><td align="center" valign="top"><img src="gallery/open-road.gif" width="120" alt="Open Road, clock face"> <img src="gallery/open-road-art.gif" width="120" alt="Open Road, art version"><br><b>Open Road</b><br><code>@open-road</code><br><code>@open-road-art</code></td><td align="center" valign="top"><img src="gallery/castle-siege.gif" width="120" alt="Siege, clock face"> <img src="gallery/castle-siege-art.gif" width="120" alt="Siege, art version"><br><b>Siege</b><br><code>@castle-siege</code><br><code>@castle-siege-art</code></td></tr>
</table>

<a id="wild-places"></a>

## Wild Places

The world's most striking natural places, drawn from their shapes and light.

<table>
<tr><td align="center" valign="top"><img src="gallery/patagonia-towers.gif" width="120" alt="Patagonia, clock face"> <img src="gallery/patagonia-towers-art.gif" width="120" alt="Patagonia, art version"><br><b>Patagonia</b><br><code>@patagonia-towers</code><br><code>@patagonia-towers-art</code></td><td align="center" valign="top"><img src="gallery/floating-pillars.gif" width="120" alt="Floating Pillars, clock face"> <img src="gallery/floating-pillars-art.gif" width="120" alt="Floating Pillars, art version"><br><b>Floating Pillars</b><br><code>@floating-pillars</code><br><code>@floating-pillars-art</code></td><td align="center" valign="top"><img src="gallery/superbloom.gif" width="120" alt="Superbloom, clock face"> <img src="gallery/superbloom-art.gif" width="120" alt="Superbloom, art version"><br><b>Superbloom</b><br><code>@superbloom</code><br><code>@superbloom-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/slot-canyon.gif" width="120" alt="Slot Canyon, clock face"> <img src="gallery/slot-canyon-art.gif" width="120" alt="Slot Canyon, art version"><br><b>Slot Canyon</b><br><code>@slot-canyon</code><br><code>@slot-canyon-art</code></td><td align="center" valign="top"><img src="gallery/lofoten-village.gif" width="120" alt="Fishing Village, clock face"> <img src="gallery/lofoten-village-art.gif" width="120" alt="Fishing Village, art version"><br><b>Fishing Village</b><br><code>@lofoten-village</code><br><code>@lofoten-village-art</code></td><td align="center" valign="top"><img src="gallery/limestone-bay.gif" width="120" alt="Limestone Bay, clock face"> <img src="gallery/limestone-bay-art.gif" width="120" alt="Limestone Bay, art version"><br><b>Limestone Bay</b><br><code>@limestone-bay</code><br><code>@limestone-bay-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/baobab-avenue.gif" width="120" alt="Avenue of Baobabs, clock face"> <img src="gallery/baobab-avenue-art.gif" width="120" alt="Avenue of Baobabs, art version"><br><b>Avenue of Baobabs</b><br><code>@baobab-avenue</code><br><code>@baobab-avenue-art</code></td><td align="center" valign="top"><img src="gallery/dead-valley.gif" width="120" alt="Dead Valley, clock face"> <img src="gallery/dead-valley-art.gif" width="120" alt="Dead Valley, art version"><br><b>Dead Valley</b><br><code>@dead-valley</code><br><code>@dead-valley-art</code></td><td align="center" valign="top"><img src="gallery/geyser-basin.gif" width="120" alt="Geyser Basin, clock face"> <img src="gallery/geyser-basin-art.gif" width="120" alt="Geyser Basin, art version"><br><b>Geyser Basin</b><br><code>@geyser-basin</code><br><code>@geyser-basin-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/giant-tortoise.gif" width="120" alt="Giant Tortoise, clock face"> <img src="gallery/giant-tortoise-art.gif" width="120" alt="Giant Tortoise, art version"><br><b>Giant Tortoise</b><br><code>@giant-tortoise</code><br><code>@giant-tortoise-art</code></td><td align="center" valign="top"><img src="gallery/salt-flat-mirror.gif" width="120" alt="Salt Flat Mirror, clock face"> <img src="gallery/salt-flat-mirror-art.gif" width="120" alt="Salt Flat Mirror, art version"><br><b>Salt Flat Mirror</b><br><code>@salt-flat-mirror</code><br><code>@salt-flat-mirror-art</code></td><td align="center" valign="top"><img src="gallery/victoria-falls.gif" width="120" alt="Smoke That Thunders, clock face"> <img src="gallery/victoria-falls-art.gif" width="120" alt="Smoke That Thunders, art version"><br><b>Smoke That Thunders</b><br><code>@victoria-falls</code><br><code>@victoria-falls-art</code></td></tr>
</table>

<a id="spring-arrives"></a>

## Spring Arrives

March in fresh spring light, from the last snow to the first green.

<table>
<tr><td align="center" valign="top"><img src="gallery/sugar-shack.gif" width="120" alt="Sugar Shack, clock face"> <img src="gallery/sugar-shack-art.gif" width="120" alt="Sugar Shack, art version"><br><b>Sugar Shack</b><br><code>@sugar-shack</code><br><code>@sugar-shack-art</code></td></tr>
</table>

<a id="games-quests"></a>

## Games II: Quests

Games of quests and quiet work, each a game of our own: the starting village, the dungeon, the boss battle, the farm, the fishing pier, the adventure, the tower defense and the cave.

<table>
<tr><td align="center" valign="top"><img src="gallery/starting-village.gif" width="120" alt="Starting Village, clock face"> <img src="gallery/starting-village-art.gif" width="120" alt="Starting Village, art version"><br><b>Starting Village</b><br><code>@starting-village</code><br><code>@starting-village-art</code></td><td align="center" valign="top"><img src="gallery/dungeon-corridor.gif" width="120" alt="Dungeon Corridor, clock face"> <img src="gallery/dungeon-corridor-art.gif" width="120" alt="Dungeon Corridor, art version"><br><b>Dungeon Corridor</b><br><code>@dungeon-corridor</code><br><code>@dungeon-corridor-art</code></td><td align="center" valign="top"><img src="gallery/boss-battle.gif" width="120" alt="Boss Battle, clock face"> <img src="gallery/boss-battle-art.gif" width="120" alt="Boss Battle, art version"><br><b>Boss Battle</b><br><code>@boss-battle</code><br><code>@boss-battle-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/farm-life.gif" width="120" alt="Farm Life, clock face"> <img src="gallery/farm-life-art.gif" width="120" alt="Farm Life, art version"><br><b>Farm Life</b><br><code>@farm-life</code><br><code>@farm-life-art</code></td><td align="center" valign="top"><img src="gallery/fishing-pier.gif" width="120" alt="Fishing Pier, clock face"> <img src="gallery/fishing-pier-art.gif" width="120" alt="Fishing Pier, art version"><br><b>Fishing Pier</b><br><code>@fishing-pier</code><br><code>@fishing-pier-art</code></td><td align="center" valign="top"><img src="gallery/adventure-room.gif" width="120" alt="Adventure Room, clock face"> <img src="gallery/adventure-room-art.gif" width="120" alt="Adventure Room, art version"><br><b>Adventure Room</b><br><code>@adventure-room</code><br><code>@adventure-room-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/tower-defense.gif" width="120" alt="Tower Defense, clock face"> <img src="gallery/tower-defense-art.gif" width="120" alt="Tower Defense, art version"><br><b>Tower Defense</b><br><code>@tower-defense</code><br><code>@tower-defense-art</code></td><td align="center" valign="top"><img src="gallery/cave-explorer.gif" width="120" alt="Cave Explorer, clock face"> <img src="gallery/cave-explorer-art.gif" width="120" alt="Cave Explorer, art version"><br><b>Cave Explorer</b><br><code>@cave-explorer</code><br><code>@cave-explorer-art</code></td></tr>
</table>

<a id="music-stage-street"></a>

## Music II: Stage and Street

Music genres played outdoors and on small stages, from golden hour to early night.

<table>
<tr><td align="center" valign="top"><img src="gallery/garage-band.gif" width="120" alt="Garage Band, clock face"> <img src="gallery/garage-band-art.gif" width="120" alt="Garage Band, art version"><br><b>Garage Band</b><br><code>@garage-band</code><br><code>@garage-band-art</code></td><td align="center" valign="top"><img src="gallery/honky-tonk.gif" width="120" alt="Honky-Tonk, clock face"> <img src="gallery/honky-tonk-art.gif" width="120" alt="Honky-Tonk, art version"><br><b>Honky-Tonk</b><br><code>@honky-tonk</code><br><code>@honky-tonk-art</code></td><td align="center" valign="top"><img src="gallery/beach-sound-system.gif" width="120" alt="Beach Sound System, clock face"> <img src="gallery/beach-sound-system-art.gif" width="120" alt="Beach Sound System, art version"><br><b>Beach Sound System</b><br><code>@beach-sound-system</code><br><code>@beach-sound-system-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/surf-rock.gif" width="120" alt="Surf Rock, clock face"> <img src="gallery/surf-rock-art.gif" width="120" alt="Surf Rock, art version"><br><b>Surf Rock</b><br><code>@surf-rock</code><br><code>@surf-rock-art</code></td><td align="center" valign="top"><img src="gallery/block-party.gif" width="120" alt="Block Party, clock face"> <img src="gallery/block-party-art.gif" width="120" alt="Block Party, art version"><br><b>Block Party</b><br><code>@block-party</code><br><code>@block-party-art</code></td><td align="center" valign="top"><img src="gallery/marching-band.gif" width="120" alt="Marching Band, clock face"> <img src="gallery/marching-band-art.gif" width="120" alt="Marching Band, art version"><br><b>Marching Band</b><br><code>@marching-band</code><br><code>@marching-band-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/bluegrass-porch.gif" width="120" alt="Bluegrass Porch, clock face"> <img src="gallery/bluegrass-porch-art.gif" width="120" alt="Bluegrass Porch, art version"><br><b>Bluegrass Porch</b><br><code>@bluegrass-porch</code><br><code>@bluegrass-porch-art</code></td><td align="center" valign="top"><img src="gallery/mariachi-plaza.gif" width="120" alt="Mariachi Plaza, clock face"> <img src="gallery/mariachi-plaza-art.gif" width="120" alt="Mariachi Plaza, art version"><br><b>Mariachi Plaza</b><br><code>@mariachi-plaza</code><br><code>@mariachi-plaza-art</code></td><td align="center" valign="top"><img src="gallery/steel-pan.gif" width="120" alt="Steel Pan, clock face"> <img src="gallery/steel-pan-art.gif" width="120" alt="Steel Pan, art version"><br><b>Steel Pan</b><br><code>@steel-pan</code><br><code>@steel-pan-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/subway-busker.gif" width="120" alt="Subway Busker, clock face"> <img src="gallery/subway-busker-art.gif" width="120" alt="Subway Busker, art version"><br><b>Subway Busker</b><br><code>@subway-busker</code><br><code>@subway-busker-art</code></td></tr>
</table>

<a id="artists-colour-light"></a>

## Artists II: Colour and Light

Modern paintings from Monet to Kandinsky, reinterpreted at 64 pixels, each with a little motion of its own.

<table>
<tr><td align="center" valign="top"><img src="gallery/starry-night.gif" width="120" alt="The Starry Night, clock face"> <img src="gallery/starry-night-art.gif" width="120" alt="The Starry Night, art version"><br><b>The Starry Night</b><br><code>@starry-night</code><br><code>@starry-night-art</code></td><td align="center" valign="top"><img src="gallery/castle-and-sun.gif" width="120" alt="Castle and Sun, clock face"> <img src="gallery/castle-and-sun-art.gif" width="120" alt="Castle and Sun, art version"><br><b>Castle and Sun</b><br><code>@castle-and-sun</code><br><code>@castle-and-sun-art</code></td><td align="center" valign="top"><img src="gallery/sunflowers.gif" width="120" alt="Sunflowers, clock face"> <img src="gallery/sunflowers-art.gif" width="120" alt="Sunflowers, art version"><br><b>Sunflowers</b><br><code>@sunflowers</code><br><code>@sunflowers-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/water-lily-bridge.gif" width="120" alt="The Japanese Bridge, clock face"> <img src="gallery/water-lily-bridge-art.gif" width="120" alt="The Japanese Bridge, art version"><br><b>The Japanese Bridge</b><br><code>@water-lily-bridge</code><br><code>@water-lily-bridge-art</code></td><td align="center" valign="top"><img src="gallery/impression-sunrise.gif" width="120" alt="Impression, Sunrise, clock face"> <img src="gallery/impression-sunrise-art.gif" width="120" alt="Impression, Sunrise, art version"><br><b>Impression, Sunrise</b><br><code>@impression-sunrise</code><br><code>@impression-sunrise-art</code></td><td align="center" valign="top"><img src="gallery/grande-jatte.gif" width="120" alt="Sunday on the Island, clock face"> <img src="gallery/grande-jatte-art.gif" width="120" alt="Sunday on the Island, art version"><br><b>Sunday on the Island</b><br><code>@grande-jatte</code><br><code>@grande-jatte-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/the-kiss.gif" width="120" alt="The Kiss, clock face"> <img src="gallery/the-kiss-art.gif" width="120" alt="The Kiss, art version"><br><b>The Kiss</b><br><code>@the-kiss</code><br><code>@the-kiss-art</code></td><td align="center" valign="top"><img src="gallery/the-scream.gif" width="120" alt="The Scream, clock face"> <img src="gallery/the-scream-art.gif" width="120" alt="The Scream, art version"><br><b>The Scream</b><br><code>@the-scream</code><br><code>@the-scream-art</code></td><td align="center" valign="top"><img src="gallery/mondrian-red-plane.gif" width="120" alt="Large Red Plane, clock face"> <img src="gallery/mondrian-red-plane-art.gif" width="120" alt="Large Red Plane, art version"><br><b>Large Red Plane</b><br><code>@mondrian-red-plane</code><br><code>@mondrian-red-plane-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/several-circles.gif" width="120" alt="Several Circles, clock face"> <img src="gallery/several-circles-art.gif" width="120" alt="Several Circles, art version"><br><b>Several Circles</b><br><code>@several-circles</code><br><code>@several-circles-art</code></td></tr>
</table>

<a id="film-out-there"></a>

## Film III: Out There

Science-fiction film genres, each a scene of our own.

<table>
<tr><td align="center" valign="top"><img src="gallery/space-station.gif" width="120" alt="Station Window, clock face"> <img src="gallery/space-station-art.gif" width="120" alt="Station Window, art version"><br><b>Station Window</b><br><code>@space-station</code><br><code>@space-station-art</code></td><td align="center" valign="top"><img src="gallery/voyage-to-the-moon.gif" width="120" alt="Voyage to the Moon, clock face"> <img src="gallery/voyage-to-the-moon-art.gif" width="120" alt="Voyage to the Moon, art version"><br><b>Voyage to the Moon</b><br><code>@voyage-to-the-moon</code><br><code>@voyage-to-the-moon-art</code></td><td align="center" valign="top"><img src="gallery/rocket-launch.gif" width="120" alt="Rocket to the Moon, clock face"> <img src="gallery/rocket-launch-art.gif" width="120" alt="Rocket to the Moon, art version"><br><b>Rocket to the Moon</b><br><code>@rocket-launch</code><br><code>@rocket-launch-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/saucers-main-street.gif" width="120" alt="Saucers over Main Street, clock face"> <img src="gallery/saucers-main-street-art.gif" width="120" alt="Saucers over Main Street, art version"><br><b>Saucers over Main Street</b><br><code>@saucers-main-street</code><br><code>@saucers-main-street-art</code></td><td align="center" valign="top"><img src="gallery/harbour-monster.gif" width="120" alt="Harbour Monster, clock face"> <img src="gallery/harbour-monster-art.gif" width="120" alt="Harbour Monster, art version"><br><b>Harbour Monster</b><br><code>@harbour-monster</code><br><code>@harbour-monster-art</code></td><td align="center" valign="top"><img src="gallery/robot-in-the-rain.gif" width="120" alt="Robot in the Rain, clock face"> <img src="gallery/robot-in-the-rain-art.gif" width="120" alt="Robot in the Rain, art version"><br><b>Robot in the Rain</b><br><code>@robot-in-the-rain</code><br><code>@robot-in-the-rain-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/neon-megacity.gif" width="120" alt="Neon Megacity, clock face"> <img src="gallery/neon-megacity-art.gif" width="120" alt="Neon Megacity, art version"><br><b>Neon Megacity</b><br><code>@neon-megacity</code><br><code>@neon-megacity-art</code></td><td align="center" valign="top"><img src="gallery/time-machine.gif" width="120" alt="Time Machine, clock face"> <img src="gallery/time-machine-art.gif" width="120" alt="Time Machine, art version"><br><b>Time Machine</b><br><code>@time-machine</code><br><code>@time-machine-art</code></td></tr>
</table>

<a id="summer-postcards"></a>

## Summer Postcards

Summer towns and shores, one picture each, like the card you would send home.

<table>
<tr><td align="center" valign="top"><img src="gallery/boardwalk.gif" width="120" alt="Boardwalk, clock face"> <img src="gallery/boardwalk-art.gif" width="120" alt="Boardwalk, art version"><br><b>Boardwalk</b><br><code>@boardwalk</code><br><code>@boardwalk-art</code></td><td align="center" valign="top"><img src="gallery/lighthouse-fog.gif" width="120" alt="Lighthouse, clock face"> <img src="gallery/lighthouse-fog-art.gif" width="120" alt="Lighthouse, art version"><br><b>Lighthouse</b><br><code>@lighthouse-fog</code><br><code>@lighthouse-fog-art</code></td><td align="center" valign="top"><img src="gallery/five-villages.gif" width="120" alt="Five Villages, clock face"> <img src="gallery/five-villages-art.gif" width="120" alt="Five Villages, art version"><br><b>Five Villages</b><br><code>@five-villages</code><br><code>@five-villages-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/narrowboats.gif" width="120" alt="Narrowboats, clock face"> <img src="gallery/narrowboats-art.gif" width="120" alt="Narrowboats, art version"><br><b>Narrowboats</b><br><code>@narrowboats</code><br><code>@narrowboats-art</code></td><td align="center" valign="top"><img src="gallery/overwater-huts.gif" width="120" alt="Overwater Huts, clock face"> <img src="gallery/overwater-huts-art.gif" width="120" alt="Overwater Huts, art version"><br><b>Overwater Huts</b><br><code>@overwater-huts</code><br><code>@overwater-huts-art</code></td><td align="center" valign="top"><img src="gallery/steep-street.gif" width="120" alt="Steep Street, clock face"> <img src="gallery/steep-street-art.gif" width="120" alt="Steep Street, art version"><br><b>Steep Street</b><br><code>@steep-street</code><br><code>@steep-street-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/blue-town.gif" width="120" alt="Blue Town, clock face"> <img src="gallery/blue-town-art.gif" width="120" alt="Blue Town, art version"><br><b>Blue Town</b><br><code>@blue-town</code><br><code>@blue-town-art</code></td><td align="center" valign="top"><img src="gallery/colourful-harbour.gif" width="120" alt="Colourful Harbour, clock face"> <img src="gallery/colourful-harbour-art.gif" width="120" alt="Colourful Harbour, art version"><br><b>Colourful Harbour</b><br><code>@colourful-harbour</code><br><code>@colourful-harbour-art</code></td><td align="center" valign="top"><img src="gallery/walled-city.gif" width="120" alt="Walled City, clock face"> <img src="gallery/walled-city-art.gif" width="120" alt="Walled City, art version"><br><b>Walled City</b><br><code>@walled-city</code><br><code>@walled-city-art</code></td></tr>
</table>

<a id="games-summer"></a>

## Games III: Summer Games

Outdoor and arcade games in summer light, each a game of our own.

<table>
<tr><td align="center" valign="top"><img src="gallery/kart-race.gif" width="120" alt="Kart Race, clock face"> <img src="gallery/kart-race-art.gif" width="120" alt="Kart Race, art version"><br><b>Kart Race</b><br><code>@kart-race</code><br><code>@kart-race-art</code></td><td align="center" valign="top"><img src="gallery/beach-volleyball.gif" width="120" alt="Beach Volleyball, clock face"> <img src="gallery/beach-volleyball-art.gif" width="120" alt="Beach Volleyball, art version"><br><b>Beach Volleyball</b><br><code>@beach-volleyball</code><br><code>@beach-volleyball-art</code></td><td align="center" valign="top"><img src="gallery/surf-game.gif" width="120" alt="Surf Game, clock face"> <img src="gallery/surf-game-art.gif" width="120" alt="Surf Game, art version"><br><b>Surf Game</b><br><code>@surf-game</code><br><code>@surf-game-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/skate-park.gif" width="120" alt="Skate Park, clock face"> <img src="gallery/skate-park-art.gif" width="120" alt="Skate Park, art version"><br><b>Skate Park</b><br><code>@skate-park</code><br><code>@skate-park-art</code></td><td align="center" valign="top"><img src="gallery/mini-golf.gif" width="120" alt="Mini Golf, clock face"> <img src="gallery/mini-golf-art.gif" width="120" alt="Mini Golf, art version"><br><b>Mini Golf</b><br><code>@mini-golf</code><br><code>@mini-golf-art</code></td><td align="center" valign="top"><img src="gallery/penalty-kick.gif" width="120" alt="Penalty Kick, clock face"> <img src="gallery/penalty-kick-art.gif" width="120" alt="Penalty Kick, art version"><br><b>Penalty Kick</b><br><code>@penalty-kick</code><br><code>@penalty-kick-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/endless-runner.gif" width="120" alt="Rooftop Runner, clock face"> <img src="gallery/endless-runner-art.gif" width="120" alt="Rooftop Runner, art version"><br><b>Rooftop Runner</b><br><code>@endless-runner</code><br><code>@endless-runner-art</code></td><td align="center" valign="top"><img src="gallery/gem-match.gif" width="120" alt="Gem Match, clock face"> <img src="gallery/gem-match-art.gif" width="120" alt="Gem Match, art version"><br><b>Gem Match</b><br><code>@gem-match</code><br><code>@gem-match-art</code></td><td align="center" valign="top"><img src="gallery/stealth-mission.gif" width="120" alt="Stealth Mission, clock face"> <img src="gallery/stealth-mission-art.gif" width="120" alt="Stealth Mission, art version"><br><b>Stealth Mission</b><br><code>@stealth-mission</code><br><code>@stealth-mission-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/biplane-loop.gif" width="120" alt="Biplane Loop, clock face"> <img src="gallery/biplane-loop-art.gif" width="120" alt="Biplane Loop, art version"><br><b>Biplane Loop</b><br><code>@biplane-loop</code><br><code>@biplane-loop-art</code></td></tr>
</table>

<a id="summer-begins"></a>

## Summer Begins

The first week of summer, one small happy moment in each picture.

<table>
<tr><td align="center" valign="top"><img src="gallery/midsummer.gif" width="120" alt="Midsummer, clock face"> <img src="gallery/midsummer-art.gif" width="120" alt="Midsummer, art version"><br><b>Midsummer</b><br><code>@midsummer</code><br><code>@midsummer-art</code></td><td align="center" valign="top"><img src="gallery/ice-cream-truck.gif" width="120" alt="Ice Cream Truck, clock face"> <img src="gallery/ice-cream-truck-art.gif" width="120" alt="Ice Cream Truck, art version"><br><b>Ice Cream Truck</b><br><code>@ice-cream-truck</code><br><code>@ice-cream-truck-art</code></td><td align="center" valign="top"><img src="gallery/lemonade-stand.gif" width="120" alt="Lemonade Stand, clock face"> <img src="gallery/lemonade-stand-art.gif" width="120" alt="Lemonade Stand, art version"><br><b>Lemonade Stand</b><br><code>@lemonade-stand</code><br><code>@lemonade-stand-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/campfire-night.gif" width="120" alt="Campfire Night, clock face"> <img src="gallery/campfire-night-art.gif" width="120" alt="Campfire Night, art version"><br><b>Campfire Night</b><br><code>@campfire-night</code><br><code>@campfire-night-art</code></td><td align="center" valign="top"><img src="gallery/pool-day.gif" width="120" alt="Pool Day, clock face"> <img src="gallery/pool-day-art.gif" width="120" alt="Pool Day, art version"><br><b>Pool Day</b><br><code>@pool-day</code><br><code>@pool-day-art</code></td></tr>
</table>

<a id="alaska"></a>

## Alaska

Alaska in midsummer: water, mountains, forest and wildlife in long, low light.

<table>
<tr><td align="center" valign="top"><img src="gallery/salmon-falls.gif" width="120" alt="Salmon Run, clock face"> <img src="gallery/salmon-falls-art.gif" width="120" alt="Salmon Run, art version"><br><b>Salmon Run</b><br><code>@salmon-falls</code><br><code>@salmon-falls-art</code></td><td align="center" valign="top"><img src="gallery/floatplane.gif" width="120" alt="Floatplane, clock face"> <img src="gallery/floatplane-art.gif" width="120" alt="Floatplane, art version"><br><b>Floatplane</b><br><code>@floatplane</code><br><code>@floatplane-art</code></td><td align="center" valign="top"><img src="gallery/moose-fireweed.gif" width="120" alt="Moose in the Fireweed, clock face"> <img src="gallery/moose-fireweed-art.gif" width="120" alt="Moose in the Fireweed, art version"><br><b>Moose in the Fireweed</b><br><code>@moose-fireweed</code><br><code>@moose-fireweed-art</code></td></tr>
<tr><td align="center" valign="top"><img src="gallery/bald-eagle.gif" width="120" alt="Bald Eagle, clock face"> <img src="gallery/bald-eagle-art.gif" width="120" alt="Bald Eagle, art version"><br><b>Bald Eagle</b><br><code>@bald-eagle</code><br><code>@bald-eagle-art</code></td><td align="center" valign="top"><img src="gallery/puffins.gif" width="120" alt="Puffins, clock face"> <img src="gallery/puffins-art.gif" width="120" alt="Puffins, art version"><br><b>Puffins</b><br><code>@puffins</code><br><code>@puffins-art</code></td><td align="center" valign="top"><img src="gallery/humpback-breach.gif" width="120" alt="Humpback Breach, clock face"> <img src="gallery/humpback-breach-art.gif" width="120" alt="Humpback Breach, art version"><br><b>Humpback Breach</b><br><code>@humpback-breach</code><br><code>@humpback-breach-art</code></td></tr>
</table>

<a id="playlists"></a>

## Playlists

Designs in an order that moves gently from one to the next in brightness
and colour, listed in [playlists.json](playlists.json).

### The Year Around

Holidays and seasons from Valentine's Day to New Year's Eve, as animated pixel scenes.

<img src="gallery/valentines-art.gif" width="48" alt="Hearts and Roses" title="Hearts and Roses"> <img src="gallery/valentines.gif" width="48" alt="Valentine's Table" title="Valentine's Table"> <img src="gallery/st-patricks.gif" width="48" alt="Lucky Rainbow" title="Lucky Rainbow"> <img src="gallery/easter.gif" width="48" alt="Easter Basket" title="Easter Basket"> <img src="gallery/easter-art.gif" width="48" alt="Easter Morning" title="Easter Morning"> <img src="gallery/dutch-tulip-fields-art.gif" width="48" alt="Dutch Tulip Fields" title="Dutch Tulip Fields"> <img src="gallery/spring.gif" width="48" alt="Spring Blossoms" title="Spring Blossoms"> <img src="gallery/spring-art.gif" width="48" alt="Blossom Moon" title="Blossom Moon"> <img src="gallery/summer.gif" width="48" alt="Summer Sunset" title="Summer Sunset"> <img src="gallery/summer-art.gif" width="48" alt="Summer Evening" title="Summer Evening"> <img src="gallery/fourth-of-july.gif" width="48" alt="Fourth of July Porch" title="Fourth of July Porch"> <img src="gallery/fourth-of-july-art.gif" width="48" alt="Fireworks over the Porch" title="Fireworks over the Porch"> <img src="gallery/autumn-art.gif" width="48" alt="Harvest Moon" title="Harvest Moon"> <img src="gallery/autumn.gif" width="48" alt="Autumn Park" title="Autumn Park"> <img src="gallery/halloween.gif" width="48" alt="Jack-o'-Lanterns" title="Jack-o'-Lanterns"> <img src="gallery/halloween-art.gif" width="48" alt="Bats and the Full Moon" title="Bats and the Full Moon"> <img src="gallery/thanksgiving-art.gif" width="48" alt="Harvest Table" title="Harvest Table"> <img src="gallery/thanksgiving.gif" width="48" alt="Thanksgiving Table" title="Thanksgiving Table"> <img src="gallery/hearth-christmas-art.gif" width="48" alt="Christmas Hearth" title="Christmas Hearth"> <img src="gallery/winter.gif" width="48" alt="Winter Window" title="Winter Window"> <img src="gallery/winter-art.gif" width="48" alt="Winter Wreath" title="Winter Wreath"> <img src="gallery/new-year.gif" width="48" alt="New Year's Eve" title="New Year's Eve"> <img src="gallery/new-year-art.gif" width="48" alt="Midnight Fireworks" title="Midnight Fireworks">

### America the Beautiful

Canyons, coasts, redwoods and bayous of the United States in animated pixel art.

<img src="gallery/grand-canyon-art.gif" width="48" alt="Grand Canyon" title="Grand Canyon"> <img src="gallery/monument-valley-art.gif" width="48" alt="Monument Valley" title="Monument Valley"> <img src="gallery/prairie-farm-art.gif" width="48" alt="Prairie Farm" title="Prairie Farm"> <img src="gallery/rocky-mountains-art.gif" width="48" alt="Rocky Mountains" title="Rocky Mountains"> <img src="gallery/covered-bridge-art.gif" width="48" alt="Covered Bridge" title="Covered Bridge"> <img src="gallery/big-sur-cliffs-art.gif" width="48" alt="Big Sur Cliffs" title="Big Sur Cliffs"> <img src="gallery/oregon-coast-art.gif" width="48" alt="Oregon Coast" title="Oregon Coast"> <img src="gallery/glacier-bay-art.gif" width="48" alt="Glacier Bay" title="Glacier Bay"> <img src="gallery/new-england-shore-art.gif" width="48" alt="New England Shore" title="New England Shore"> <img src="gallery/bayou-evening-art.gif" width="48" alt="Bayou Evening" title="Bayou Evening"> <img src="gallery/redwood-forest-art.gif" width="48" alt="Redwood Forest" title="Redwood Forest"> <img src="gallery/sonoran-desert-art.gif" width="48" alt="Sonoran Desert" title="Sonoran Desert">

### Around the World

Pixel postcards from Mount Fuji to the Cliffs of Moher.

<img src="gallery/mount-fuji-art.gif" width="48" alt="Mount Fuji" title="Mount Fuji"> <img src="gallery/volcano-island-art.gif" width="48" alt="Volcano Island" title="Volcano Island"> <img src="gallery/scottish-highlands-art.gif" width="48" alt="Scottish Highlands" title="Scottish Highlands"> <img src="gallery/lavender-fields-art.gif" width="48" alt="Lavender Fields" title="Lavender Fields"> <img src="gallery/savanna-sunset-art.gif" width="48" alt="Savanna Sunset" title="Savanna Sunset"> <img src="gallery/venice-canal-art.gif" width="48" alt="Venice Canal" title="Venice Canal"> <img src="gallery/antarctic-icebergs-art.gif" width="48" alt="Antarctic Icebergs" title="Antarctic Icebergs"> <img src="gallery/cliffs-of-moher-art.gif" width="48" alt="Cliffs of Moher" title="Cliffs of Moher"> <img src="gallery/himalayan-flags-art.gif" width="48" alt="Himalayan Prayer Flags" title="Himalayan Prayer Flags"> <img src="gallery/dutch-tulip-fields-art.gif" width="48" alt="Dutch Tulip Fields" title="Dutch Tulip Fields"> <img src="gallery/santorini-art.gif" width="48" alt="Santorini" title="Santorini"> <img src="gallery/english-countryside-art.gif" width="48" alt="English Countryside" title="English Countryside"> <img src="gallery/tuscan-hills-art.gif" width="48" alt="Tuscan Hills" title="Tuscan Hills"> <img src="gallery/rice-terraces-art.gif" width="48" alt="Rice Terraces" title="Rice Terraces"> <img src="gallery/bamboo-grove-art.gif" width="48" alt="Bamboo Grove" title="Bamboo Grove"> <img src="gallery/icelandic-waterfall-art.gif" width="48" alt="Icelandic Waterfall" title="Icelandic Waterfall">

### Cozy Nights

Crackling hearths, frosted windows and warm tables.

<img src="gallery/hearth-art.gif" width="48" alt="Hearth" title="Hearth"> <img src="gallery/thanksgiving-art.gif" width="48" alt="Harvest Table" title="Harvest Table"> <img src="gallery/fireplace.gif" width="48" alt="Holiday Hearth" title="Holiday Hearth"> <img src="gallery/lake-cabin-art.gif" width="48" alt="Lake Cabin" title="Lake Cabin"> <img src="gallery/winter.gif" width="48" alt="Winter Window" title="Winter Window"> <img src="gallery/winter-art.gif" width="48" alt="Winter Wreath" title="Winter Wreath"> <img src="gallery/hearth-christmas-art.gif" width="48" alt="Christmas Hearth" title="Christmas Hearth">

### Under the Water

Reefs, kelp, tide pools and koi.

<img src="gallery/coral-reef-art.gif" width="48" alt="Coral Reef" title="Coral Reef"> <img src="gallery/tide-pools-art.gif" width="48" alt="Tide Pools" title="Tide Pools"> <img src="gallery/koi-pond-art.gif" width="48" alt="Koi Pond" title="Koi Pond"> <img src="gallery/kelp-otter-art.gif" width="48" alt="Kelp Forest Otter" title="Kelp Forest Otter"> <img src="gallery/caribbean-lagoon-art.gif" width="48" alt="Caribbean Lagoon" title="Caribbean Lagoon">

### Golden Hour

Sunrises and sunsets, from the desert to the sea.

<img src="gallery/marsh-sunrise-art.gif" width="48" alt="Marsh at Sunrise" title="Marsh at Sunrise"> <img src="gallery/rolling-hills-art.gif" width="48" alt="Rolling Hills" title="Rolling Hills"> <img src="gallery/rice-terraces-art.gif" width="48" alt="Rice Terraces" title="Rice Terraces"> <img src="gallery/tuscan-hills-art.gif" width="48" alt="Tuscan Hills" title="Tuscan Hills"> <img src="gallery/desert-dunes-art.gif" width="48" alt="Desert Dunes" title="Desert Dunes"> <img src="gallery/prairie-farm-art.gif" width="48" alt="Prairie Farm" title="Prairie Farm"> <img src="gallery/monument-valley-art.gif" width="48" alt="Monument Valley" title="Monument Valley"> <img src="gallery/hot-air-balloons-art.gif" width="48" alt="Hot Air Balloons" title="Hot Air Balloons"> <img src="gallery/grand-canyon-art.gif" width="48" alt="Grand Canyon" title="Grand Canyon"> <img src="gallery/savanna-sunset-art.gif" width="48" alt="Savanna Sunset" title="Savanna Sunset"> <img src="gallery/sonoran-desert-art.gif" width="48" alt="Sonoran Desert" title="Sonoran Desert"> <img src="gallery/pier-sunset-art.gif" width="48" alt="Pier at Sunset" title="Pier at Sunset"> <img src="gallery/summer-art.gif" width="48" alt="Summer Evening" title="Summer Evening"> <img src="gallery/summer.gif" width="48" alt="Summer Sunset" title="Summer Sunset"> <img src="gallery/lavender-fields-art.gif" width="48" alt="Lavender Fields" title="Lavender Fields">

### After Dark

Moons, stars, fireflies and the northern lights.

<img src="gallery/bayou-evening-art.gif" width="48" alt="Bayou Evening" title="Bayou Evening"> <img src="gallery/firefly-meadow-art.gif" width="48" alt="Firefly Meadow" title="Firefly Meadow"> <img src="gallery/moonlit-sea-art.gif" width="48" alt="Moonlit Sea" title="Moonlit Sea"> <img src="gallery/city-lights-art.gif" width="48" alt="City Lights" title="City Lights"> <img src="gallery/new-year-art.gif" width="48" alt="Midnight Fireworks" title="Midnight Fireworks"> <img src="gallery/desert-night-art.gif" width="48" alt="Desert Night" title="Desert Night"> <img src="gallery/volcano-island-art.gif" width="48" alt="Volcano Island" title="Volcano Island"> <img src="gallery/halloween-art.gif" width="48" alt="Bats and the Full Moon" title="Bats and the Full Moon"> <img src="gallery/autumn-art.gif" width="48" alt="Harvest Moon" title="Harvest Moon"> <img src="gallery/spring-art.gif" width="48" alt="Blossom Moon" title="Blossom Moon"> <img src="gallery/st-patricks-art.gif" width="48" alt="Rainbow Evening" title="Rainbow Evening"> <img src="gallery/northern-lights-art.gif" width="48" alt="Northern Lights" title="Northern Lights"> <img src="gallery/lake-cabin-art.gif" width="48" alt="Lake Cabin" title="Lake Cabin">
