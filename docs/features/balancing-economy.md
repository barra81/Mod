# Feature: balancing-economy

Own economy balancing (XML values, small DLL additions). Earlier changes: see `git log origin/develop..feature/balancing-economy`.

## Clay

- Wetland gives 3 clay, flat and on hills; terrain `HillsYieldChanges` (DLL + schema) keeps hills at 3.
- `BONUS_CLAY` (`CIV4BonusInfos.xml`) appears on hills and flat land (`bFlatlands` 1) of Wetland, Marsh and Tundra.
  Flat yields with the resource: Wetland 3 + 2 = 5, Marsh and Tundra 0 + 2 = 2, +1 with a river once
  `feature/rebalanced` (river clay +1) is in. Under woods that remove clay (Light Forest, and with `feature/rebalanced`
  all forest types, Jungle, Mangrove, Tropical Groves) it yields 0 until the wood is cut.
- Not on Grass: `bFlatlands` applies to every allowed terrain and flat grass has clay -3, the resource would yield 0.

## Checklist when extending

- Yield formula: `CvPlot::calculateNatureYield`; resource placement: `CvPlot::canHaveBonus` (bHills/bFlatlands per resource, not per terrain).
- A_Random_New_World embeds CIV4BonusInfos.xml when it is built (`Tools/MapGenerator/make_mapscript.py`): rebuild it after
  changing resource rules; its generator also places own clay hills (`gen.py`).
- Terrain `HillsYieldChanges` exists only with this branch's DLL; branches that use it must be based on this one.
