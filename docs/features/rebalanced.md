# Feature: rebalanced (fixes taken over from WTP Rebalanced)

Source: fork Leyrann/We-The-People-Rebalanced (based on WTP 4.2.1), remote `rebalanced`.
Only selected terrain yield fixes are taken over, adapted to our terrain values (develop / all-with-hannes),
not the Rebalanced values one to one.

## Changes

1. River bonus for clay and stone (`CIV4TerrainInfos.xml`, `RiverYieldIncreases`):
   every land terrain gets +1 `YIELD_CLAY` and +1 `YIELD_STONE` (Wetland already had clay +1).
   `CvPlot::calculateNatureYield` adds river increases only when the plot already yields more than 0,
   so this only affects plots that already have clay/stone (Wetland, Marsh/Tundra hills, Rock Steppes, clay/stone resources).
   Rebalanced also added river coal +1; not taken over.
2. Forests remove clay and rice (`CIV4FeatureInfos.xml`, `YieldChanges`):
   Forest, Evergreen, Dense, Tundra and Ancient Forest, Jungle, Mangrove, Tropical Groves get clay -3;
   Jungle, Mangrove, Tropical Groves also rice -3. Before, only Light Forest / Wild Flowers removed them,
   so a Marsh with Jungle yielded 3 rice (plus kautschuk) and Marsh/Tundra hills with forest 3 clay.
Related, not on this branch: `BONUS_CLAY` on flat Wetland/Marsh/Tundra is our own change on `feature/balancing-economy`.

## Checklist when extending

- Yield formula: `CvPlot::calculateNatureYield` (river bonus only if yield > 0, peaks add terrain yield only if the yield has a peak change).
- Map scripts place resources by TerrainBooleans/FeatureTerrainBooleans: check A_Random_New_World and FaireWeatherTweakEx output.
- Civilopedia/hover texts for terrain and features are generated from XML; no text keys to touch.
- AI city site and improvement values read nature yields; no code change needed.
- Not taken over (see analysis): clay/coal swap of Grass/Taiga/Tundra, hills/peak +1 coal/ore, silver on peaks,
  lake food, mine on BONUS_MINERALS (real bug, open), market, game speed calendar.
