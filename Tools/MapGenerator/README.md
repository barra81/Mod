# Fantasy New World map generator

Generates `PrivateMaps/Fantasy New World Large.ColonizationWBSave` (80x110, world size HUGE for 18 players / 12 natives, 70°N–40°S, Europe east and west) plus a PNG preview. Python 3, standard library only.

```
python Tools/MapGenerator/gen.py [seed] [output dir]      # default: seed 1, Tools/MapGenerator/out
python Tools/MapGenerator/validate.py <file.ColonizationWBSave>
python Tools/MapGenerator/crop.py x0 x1 y0 y1 crop.png [preview.png]   # zoomed preview section
```

Copy the generated `.ColonizationWBSave` to `PrivateMaps/` and restart Colonization completely to see the change. The map text key is `TXT_KEY_WORLDBUILDER_FANTASY_NEW_WORLD_DESC`.

## Pipeline (`gen.py`)

1. Landmasses from designed polylines plus noise, coastline details (fjords, skerries, volcanic island of ~12 tiles with a stream, Caribbean island world of ~10-tile islands (at least two water tiles apart), climate-matching islands off other coasts, barrier islands with a shallow lagoon on the east coast, atolls).
2. Arctic archipelago in the far north with a winding, ice-free strait (Magellan-like) from the Atlantic to the Pacific. Mountain ranges with passes (plus low worn-down chains in the eastern settlement lands), hidden high valley, salt basin arcs, small inland massifs, sparse scattered hills, irregular mountain flanks, open altiplano floor.
3. Lakes (designed, glacial lake district, finger lakes, rainforest lakes, salt lake, altiplano lake).
4. Climate: temperature by latitude and altitude, precipitation by prevailing winds with orographic rain and rain shadows.
5. Drainage: large rivers (plot water, ruler-straight paths rejected) and edge rivers (corner flow network); afterwards an estuary (drowned lower course of an eastern river, deep main channel, shallow side arms), two large natural harbours and ~10 small irregular coves (3-5 water tiles; shallow, partly shallow or deep) are carved, away from large river mouths. Three more coves on the Atlantic (east) coast of the southern continent are carved at the very end, before the landmark names, with their own random stream so the rest of the map stays unchanged.
6. Biomes (fertile plains where grassland meets prairie), set pieces (deltas, green river valleys, oases, salt basin, altiplano, canyon, mesas, river island, gorge), clay hills on marsh/wetland, terrain smoothing, scattered lone hills in the open lowlands (several resources need hills).
7. Connectivity for land units (passes, fords) and deep-water lanes for large ships.
8. Features: forests by biome density, hardwood clusters (dense forest / ancient forest, not in jungle or savanna), a cluster of city ruins with fragments of winding, overgrown roads in the southern jungle (plus single ruins on the altiplano and in the isthmus), special features, meteor crater in the isthmus jungle, volcanoes, reefs, currents; Europe plots: Atlantic (EUROPE_EAST) and Pacific (EUROPE_WEST), both at least 5 tiles from land.
9. Southern extension: ten extra rows appended at the end (so the rest of the map is unaffected) - a cape behind a dense coastal cordillera with a coastal desert in front, a few islands, the tip of a polar continent (taiga and forest on its northern shore, room for two towns) reaching in from the bottom edge and an open southern passage to the Pacific between them.
9b. Caribbean revision (late, own random stream): the westernmost gulf island is replaced by a narrow strip of five Atlantic Europe plots, about three quarters of the rock reefs (FEATURE_STONE_REEF) of the island sea are removed (coral and pearl reefs stay), a narrow interrupted ocean current runs as a half circle from the east ocean through the island sea to the strip (arrows only on open ocean; plain deep coast without features is opened up where the arc crosses it), and about 30 % of the shrubland in the southern continent turns into desert, nearest to existing desert first (oases, river valleys and the cape in the far south are left alone).
10. Landmark names: map signs with realistic-sounding names drawn per seed from patterns and word lists (`place_names.py`, own random stream) (visible to all players, ASCII captions) for set pieces, highest summits, mountain chains, large rivers, lakes and large flat woodland regions (one sign per feature, at least 5 tiles apart); white dots in the preview.
11. Checks that every set piece has a usable city site (>= 6 workable land tiles in the 3x3 ring, >= 10 in 5x5 without corners).

## Engine notes

- Peaks and large rivers are impassable for most land units; fords (`FEATURE_RIVER_FORD`) and passes keep regions connected.
- `FEATURE_VOLCANO` must be on flat land; on a peak the model is not visible.
- Shallow coast blocks large ships.
- Water regions below 50 plots without Europe become lakes when the map is loaded; lakes next to snow become ice lakes.
- Clay comes from hills on marsh, wetland or tundra only.
- The map uses `Randomize Features=false` (forests are placed by the generator); resources and goodies are randomized by the game.

## Flipped Europe (`gen_eporue.py`)

Second map "Eporue": Europe turned by 180 degrees (Atlantic in the east = Europe side, Scandinavia in the south, Mediterranean with a strip of North Africa in the north, Russia and Asia in the west), 107x125, world size HUGE, same style rules as above. Real coastlines are drawn in lon/lat and projected piecewise (`LON_KN`, `LAT_KN`: west and central Europe get the most tiles per degree); the climate is a free, slightly warmer variant (`LAT_SHIFT`). The east of Russia and Ukraine is replaced by an eastern sea with an island world (a volcanic island with a stream and a reef ring, settleable islands, shallow coast around them). Pipeline: land mask with fractal coastline and tile-scale ragged coast, seas and straits, ranges with passes (wavy, plus low broken chains, massifs and lone hills in the plains), lakes, large rivers with fords, climate, biomes, clay hills, features, volcanoes, canyon, mesas and gorge, edge rivers (small rivers, none across desert), natural harbours, coves and barrier islands with a lagoon, hardwood clusters, coastal water (shallow coast in the North Sea, Baltic, Adriatic, Persian Gulf, ...) with deep-water lanes, reefs and kelp (no currents), Europe plots, four Pacific columns on the left, map signs with real names, resources, native villages, WBSave writer, ASCII preview and PNG.

- Europe plots (`europe_zone`): open sea at least 8 tiles from land, joined to the east edge; in bays the zone takes the middle of the bay (never closer than 5 tiles to land) until the land of every open Atlantic coast is at most 8 tiles from it (10 in the North Sea, so the zone keeps further off there). Narrow straits (Gibraltar, Skagerrak, Dover) keep it out of the enclosed seas.
- The British Isles are moved away from the continent (`BRITISH_SHIFT`, applied in `to_xy`), so that open sea lies in the Channel and the southern North Sea. North Sea, Channel and Baltic have mostly normal coast and open ocean (`north_baltic`), shallow coast only now and then right at the shore and never in the Danish straits.
- Ship passages (`PASSAGES`): Gibraltar, the Suez strait, the Dardanelles/Bosporus and the Skagerrak/Kattegat/Sound are a chain of plots joined side by side (ships cannot pass diagonally between two land plots), all normal coast or ocean; land is taken away where needed. The deep-water lanes and the current also use side-by-side steps only. The Red Sea has no shallow coast.
- Hot lands (`HOT`, south of 38.5 degrees): transitions savannah/grassland - prairie - shrubland - desert are enforced, no wet plot borders the desert; the green Sahara ribbons have shrubland now and then in their second plot. The savannah of southern France is wooded.
- Plantation goods (tobacco, cotton, sugar, indigo, coffee, ...) come in groups more often and may lie side by side; timber seldom forms groups.
- Suez passage and current: a straight strait of open sea, three plots wide, joins the Mediterranean to the Red Sea (the Bitter Lakes become sea); an ocean current (movement bonus arrows on open ocean) runs from the Atlantic through the Strait of Gibraltar, along the Mediterranean and through the canal into the Red Sea.
- Mediterranean tropics (late pass): the warm shores of the Mediterranean become a jungle belt (savannah or marsh with jungle and tropical groves, mangroves on wet coasts), behind it wooded savannah (coherent woods with clearings), then dry bushland (shrubland with shrubs and light forest) before the desert, as in the Fantasy New World; only the desert right at the coast (3 plots) takes part, the Sahara stays harsh. Spain gets more woods (`SPAIN_WOODS`: forest on open land, half of the tropical groves of its savannah become forest). The bay of the Guadalquivir is always carved as a natural harbour (`FIXED_HARBOURS`). Clay hills: every plot lies within 4 plots of one (`CLAY_R`). The green river ribbons through the Sahara are two plots wide on each side.
- Resources are set by the generator (`Randomize Resources=false`): the rules of the game are read from `CIV4BonusInfos.xml` (terrain, feature, hills/flat/peaks, river side, coast, latitude = real latitude of the plot, whale spacing), the amount follows the game's formula (80 % on land; gold, silver and gems only 30-40 %, `PRECIOUS`). Order: first one resource at each real deposit of Europe (`DEPOSITS`, precious metals first: silver in the Harz, Schwaz, the Sierra Morena, Kongsberg, Sala, Laurion, Sardinia, Banska Stiavnica and the Massif Central, gold in Transylvania, Kremnica, Las Medulas and the Tauern, coal in the Ruhr, iron at Kiruna, wine around Bordeaux, ...), then the rest by weight: a shared rich/poor noise (`RICHNESS`), large-scale noise per resource (`PROVINCE`), extra weight near the deposits, small groups of one resource (`GROUP_CHANCE` times `GROUP_SCALE`); the contrasts are kept moderate so the spread still looks random. Two different resources are normally not adjacent; about 10 % of the placements may touch another resource (`NEIGHBOUR_SHARE`). Gold, silver and gems lie mostly in the hills, seldom on peaks. Summit models: most remarkable mountains are the coal kind, only about 7 % each the gold and the silver kind.
- The map is a scenario with all players set (`eporue_players.txt`, taken from "The New World Gigantic - Historic"): 8 colonial powers start in the Europe zone off their own coast, 31 native tribes live in homelands that fit their way of life (`TRIBES`: Inuit in Lapland, Sioux in the Hungarian plain, Apache in the Sahara, Inca in the High Atlas, Arawak on Sardinia, Caribs on the islands of the eastern sea, ...). Tribal land grows from each home across the terrain, the villages (about 190, population 2-4, two or three braves each) are set by site quality and way of life. Native tribes in contact are neighbours. Game options and speed are fixed in `GAME_HEADER`; goodies stay random.

```
python Tools/MapGenerator/gen_eporue.py [seed] [output dir]    # writes Eporue Massive.ColonizationWBSave, ascii_terrain.txt, ascii_features.txt, preview.png
python Tools/MapGenerator/validate.py "<output dir>/Eporue Massive.ColonizationWBSave"
```

The generated file is also stored as `PrivateMaps/Eporue Massive.ColonizationWBSave`; the map text key is `TXT_KEY_WORLDBUILDER_EPORUE_DESC`.

## Random New World (`gen_random.py`)

Built on `gen.py`, but nothing is drawn by hand: every seed makes new landmasses. 85x137 (taller than wide), world size MASSIVE (other sizes: see Map sizes), 70°N–40°S, Atlantic (Europe) in the east, Pacific in the west.

```
python Tools/MapGenerator/gen_random.py [seed] [output dir]     # default: seed 1, Tools/MapGenerator/out_random
python Tools/MapGenerator/validate.py "<output dir>/Random New World Massive.ColonizationWBSave"
```

Writes `Random New World Massive.ColonizationWBSave`, `preview.png`, `heightmap.png` (land: lowland to snowy summits, sea: shelf to deep ocean) and `rainfall.png` (land: dry to wet, peaks marked, so the rain shadows show).

- Plate tectonics: 15-19 plates (warped, weighted Voronoi), continental plates up to ~40 % of the map (`CONT_SHARE`), each plate drifts in its own direction. The continental crust is blurred into shelf and slope; noise gives plains, uplands and bays. Colliding boundaries become ranges (polylines traced along the boundary, with passes every 10-15 tiles): fold mountains between two continents, a cordillera with volcanoes 2 tiles inland where an ocean plate dives under a continent, volcanic island arcs between ocean plates (cut to the middle `ARC_MAX_LEN` = 10 tiles, so they stay local). Continents drifting apart get a rift valley with long lakes. Sea level is set so that `LAND_SHARE` (34 %) of the map is land; the east (`MARGIN_E`) and west (`MARGIN_W`) edges stay open sea.
- Height: elevation = distance to the coast + height of the crust (plateaus) + ranges − valleys; temperature falls with latitude, ranges and plateaus; precipitation by prevailing winds (trade winds, westerlies) with orographic rain and rain shadows, as in `gen.py`.
- All set pieces of `gen.py` stay, but are searched on the new land instead of placed by coordinates: the island sea (the warm sea off an east coast, open towards the Atlantic, most enclosed by land) with a compact island group (1-4 islands of 5-8 tiles, a volcanic island of ~9 tiles and up to 3 atolls, all within `ISLE_GROUP_R` = 7 tiles of its centre); fjords and skerries on cold west coasts; barrier islands and lagoon on a straight east coast; hidden valley; salt basin in the lee of a high range; altiplano inside the highest tropical range; a caldera with crater lake near a cordillera or island arc; old worn chains far from the young ranges; arctic strait; finger lakes, glacial lakes, oxbow lakes; estuary, harbours, coves; deltas, canyon, mesas, oases, river island, gorge; crater and ruins with roads in the tropical jungle; hardwood, clay hills, salt pans, summit models; currents (equatorial, warm currents along the east coasts, cold current along the west edge); names for ranges, rivers, lakes and regions.
- Small rivers: hills and peaks add springs and snowmelt to the runoff (`HIGHLAND_WATER`), so rivers rise in the highlands and run long into the drier lowlands; the threshold for an edge river (`RIVER_T`) rises with the local precipitation (`river_t`), so wet land has fewer short streams.
- Terrain transitions: no hard jumps between neighbours (`transitions`): savannah, grass, fertile plains, marsh and wetland next to desert become prairie, taiga and tundra next to desert rock steppe, warm land next to snow tundra, savannah and marsh next to the cold zones prairie and wetland, marsh next to scrub or rock savannah; repeated until no pair clashes, before the features and once more at the end. River valleys and the canyon floor are prairie.
- More random ranges: up to 26 small massifs and 13 old worn chains (4-9 tiles long) away from the young ranges. Barrier islands (sand banks) are 6-8 rows long.
- Resources are set by the generator (`Randomize Resources=false`), with the method of `gen_eporue.py`: rules and amounts from `CIV4BonusInfos.xml`, a shared rich/poor noise (`RICHNESS`), a rich/poor noise per resource (`PROVINCE`), small groups (`GROUP_CHANCE` times `GROUP_SCALE`, plantation goods side by side), about 10 % may touch another resource. Instead of real deposits the mountains draw ores, coal, salt and stone (`MOUNTAIN_GOODS`); gold, silver and gems are fewer (`PRECIOUS`) and seldom on peaks.
- East coast foreland: no peak may have sea within two plots to the east (straight or diagonal); such peaks are worn down to hills, before the features and once more after the late coves.
- Europe plots (`europe_plots`): all open sea at least `EUROPE_DIST` = 7 tiles from the nearest land that is joined to a map edge through such sea, flooded from the east edge (Atlantic, `EUROPE_EAST`) and the west edge (Pacific, `EUROPE_WEST`) at once; each plot goes to the nearer edge. The access follows the coast, an island only pushes it back around itself. On the Atlantic side small islands (fewer than `ISLE_MAX_TILES` = 60 land tiles) keep Europe only `ISLE_EUROPE_DIST` = 3 tiles away, so an island in front of the coast does not push the Atlantic far from the mainland.
- Final checks: features that a late carving put onto a new coast or a changed terrain, or that lost their river, are fixed (rules from `CIV4FeatureInfos.xml`); small water bodies cut off from the sea become lakes.

The game plays this generator through the map script `PrivateMaps/Random_New_World.py` (below). The fixed Worldbuilder worlds of seeds 1-6 are no longer part of the mod (user 2026-11-23; the last ones are kept outside the mod in `Old mods/Random New World maps 2026-11-23`). After each change to the generator run

```
python Tools/MapGenerator/publish_random.py     # gen_random.py and validate.py for seeds 1 to 6 into out_random/seed<N>, then make_mapscript.py
```

The world and the previews of each seed are in `Tools/MapGenerator/out_random/seed<N>`.

- Coasts: the continental shelf is read at a warped position and the edge of the open sea in the east and west bends and falls off gently, so the continents get no straight west or east coasts (user 2026-11-23).
- Southern sea route: besides the northern strait there is always a way from the Atlantic to the Pacific south of latitude 20 (between the continents or south of the southern one). If the land closes every way, the cheapest crossing is drowned into a strait three plots wide; shallow coast on that way becomes coast for large ships (`south_route`, `SOUTH_PASSAGE`).
- Land bridge (private branch goldrausch-privat): in 33 % of the maps (`BRIDGE_SHARE`) two neighbouring continents are joined by an isthmus like Panama along the cheapest, slightly winding way across the strait. It tapers from both continents towards the middle (up to `BRIDGE_FLARE` plots wider on each side at the continents) and is exactly one plot wide at its narrowest place between the Atlantic and the Pacific coast. It must keep the sea route from the Atlantic to the Pacific open in the south and in the north and stay clear of islands, otherwise the thin strip alone, the other pair of continents or no bridge is tried (own random numbers: the rest of the map does not change).
- Continents: two, or three in about a third of the maps (`N_CONT`, `THREE_CONT_SHARE`). The continental plates are chosen around continent centres spread from south to north, and the crust sinks along the plate borders between the groups (`DSEAM`), so the continents are parted by bending straits. A map whose continents lie more than `CONT_GAP_MAX` (10) plots apart is rejected and the next seed is used; the south edge stays open water (`MARGIN_S`).
- Map sizes: `python gen_random.py SEED OUT SIZE` (TINY, SMALL, STANDARD, LARGE, HUGE, MASSIVE, GIGANTIC) uses the grid of FaireWeather (`GRID`: Tiny 23x30 ... Massive 85x137, Gigantic 127x184). Massive is the size the generator was made for and stays unchanged; the others scale its plot distances (`sz`, `szf`: `FX` across, `FY` along, `FS` both), its counts of set pieces by area (`na`) and the feature sizes of the noise (`Noise.SCALE`). Three continents only from Huge up. Gigantic keeps the feature sizes of Massive (`FL`) and gets more plates instead, so more ranges and regions; large flat deserts get chains of rocky hills late in the run (`DESERT_FLAT_MAX`).
- Drainage lakes: basins without an outlet below their rim fill up into lakes (`DRAIN`, up to `DRAIN_LAKES_MAX`); the corner drainage passes their water on, so each lake spills into an outflow river (after FaireWeather 1.1).
- Shallow coast in patches: coast turns shallow at random (20 %, 40 % next to shallow coast), never at a choke point (`choke_point`), so straits stay open for large ships (after FaireWeather).
- Rejected maps: a straight dug south channel or continents too far apart reject the seed (`reject`, `MapRejected`); the map script then goes on with `next_seed`, `gen_random.py` run as a script exits with code 3.

### In-game map script (`make_mapscript.py`)

`PrivateMaps/Random_New_World.py` makes a new world with this generator in every game (map script list in Custom Game, grid by world size as above, two plot colony radius). The game runs Python 2.4, so `make_mapscript.py` rewrites `noise.py`, `place_names.py` and `gen_random.py` (without its output part) into Python 2.4 code with the `ast` module and packs it, with `CIV4FeatureInfos.xml` and `CIV4BonusInfos.xml`, into the map script built from `mapscript_template.py`:

```
python Tools/MapGenerator/make_mapscript.py [--test=1,2,3] [--dump]   # --test: the rewritten code must give the same map as gen_random.py; --dump: out_random/mapscript_code.py
```

Rewrites: conditional expressions, set literals, set/dict comprehensions, `math.floor`/`ceil`, `print`, `rng.choices`, reading the XML; `any`, `all`, `next`, `round`, `max`/`min` with `key` and `Counter` come from the map script; a check refuses constructs newer than Python 2.4. The map script hands plot types, terrain, rivers, features, Europe plots, resources, ruins and roads to the game; goodies and natives are placed by the game. Landmark signs can only be set once the game runs: `CvEventManager.onGameStart` calls `placeMapSigns` of the map script (only if the map is still the generated one). The seed comes from the game's map random numbers. `publish_random.py` rebuilds the map script after the maps.

### Testing the map script with the game's Python 2.4 (`py24/`)

`py24/pyhost.c` is a tiny 32-bit host that runs the game's `python24.dll` as a console interpreter. Build it once with the compiler of the DLL build (in a folder with copies of `python24.dll` and `msvcr71.dll` of the game):

```
cl /O2 pyhost.c /link kernel32.lib      (INCLUDE/LIB: the Toolkit 2003 and the Windows SDK v6.0 in Mods/Compiler)
set PYTHONPATH=<Civ4Colonization>/Assets/Python/System
pyhost.exe run24.py "<Mod>/PrivateMaps/Random_New_World.py" 1 2 3
```

`run24.py` runs the generator of the map script like the game does and prints the progress with times; a seed that never finishes shows an endless loop (for example 2026-11-23: the pass carving looped when two parts of a landmass only touched at a corner).

