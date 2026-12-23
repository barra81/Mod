#pragma once

#ifndef WTP_TIMING_H
#define WTP_TIMING_H

#include <time.h>

// WTP: lightweight turn timing + runtime settings (no rebuild needed to switch).
//
// ===========================================================================================================================
// WHAT THIS IS FOR
// ===========================================================================================================================
// In the late game the turn change (all AI players move, cities and units are processed) took 45-70 seconds. This file measures
// where that time goes, so changes can be judged by numbers instead of guesses. It only measures; it changes no game logic.
//
// Output: "WTP_Timing.txt" in the folder WTP-Logs of the mod folder (wtpLogPath; appended, one block per turn change, header "=== Turn change at game turn N ... ===").
// The first turn change after the start of the game is not measured; a one-line note "# game started | session=.." stands in the file instead.
// A block covers everything measured since the previous report; the report is written at the start of CvGame::doTurn and the
// turn number in the header is the game turn at that moment.
// Only the main thread is measured; worker threads (TBB) are ignored, so the timing never touches shared data.
// All times are wall clock, in milliseconds. "Inclusive" means a part contains the parts nested in it (they overlap on purpose).
//
// ===========================================================================================================================
// FILE STRUCTURE (made so that logs from many games / players can be merged and still be told apart)
// ===========================================================================================================================
//   ##### WTP timing session | session=.. | started=.. | version=.. | built=.. | build flags:.. | logical cpus=.. | timing format=2 #####
//       one line per start of the game: session id (unique per game start), start time, mod revision (git hash or release version),
//       compile date, compiler flags (e.g. FINAL_RELEASE), number of logical CPUs of the machine.
//   install: game=Colonization.exe version=.. | mod folder=.. | mod release version (changelog.txt)=.. | mod DLL: size, modified
//   files: <folder> <n> files, <bytes>, hash .., last change <time> (<file>)    (Assets\XML, Assets\Python, Assets\Art, PrivateMaps)
//       the game version (file version of the exe, which tells Steam / GOG / patch level apart), the name of the mod folder, the
//       release version of the mod and which DLL is installed, and per folder the number of files, the total size, a hash over
//       (path, size) of all files and the file changed last. The same mod revision with untouched files gives the same numbers,
//       so a different number (or a recent "last change") means the player changed, added or removed files, which can matter for
//       the results (modified XML / Python). Compiled .pyc files are ignored. Not covered: the CustomAssets folder in the user's
//       documents (it can override mod files), other mods, the contents of the files (only name and size are compared).
//   === Turn change at game turn N | PathfinderParallel=.. | format 2 | session=.. | time=.. | version=.. ===
//       one block per turn change. The header repeats session, wall clock time and version, so a block is attributable even if the
//       file was cut or several files were pasted together. Lines starting with "=== Turn change" start a block, "---" lines start
//       a section of a block, "#####" starts a session. Fields are tab separated, the first columns are numbers.
//   The block header also has game=<fingerprint> and continuity=<ok | first report of this session | savegame loaded | other game |
//       turn went back | skipped N turns>. The turn number is the game's own turn (CvGame::getGameTurn), NOT a counter of the log,
//       so playing another savegame in between shows up as a jump or a drop of the turn number. The load of a savegame
//       (CvGame::read) throws away what was collected before and marks the next block "savegame loaded"; a block with a changed
//       fingerprint (different settings / map size / players) is marked "other game". Such blocks carry a "note:" line and should be
//       left out of comparisons and trends (right after a load the caches are empty, so they are slower, not faster).
//       Only the time spent in the measured functions is counted, not the time the human needs for the own turn.
//   Animated fights with a human player (CvUnit::isCombatVisible): the engine plays the animation and the game waits for it. How
//       much of that wait falls into the measured parts depends on the engine, so the log does not guess: it marks every part
//       that overlapped a fight (a fight was running at its start or end, or began / ended inside it) and sums those times in
//       the columns "fight overlap ms" (timed parts, unit AI updates), in the rows "overlapped" of the updateMoves histogram and in
//       the column "animated fight" of the slowest unit updates. The block header has the number of animated fights, a "note:" line
//       the animation wall time. To compare blocks without the influence of fights, subtract the overlap columns or skip blocks
//       with fights.
//   settings: speed=.. handicap=.. world=.. climate=.. sea level=.. multiplayer=..
//       the game settings (XML type names), because the same code behaves very differently on a small and a huge map.
//   When the layout of the report changes, "format" is increased. Parse by the section headers, not by line numbers.
//
// ===========================================================================================================================
// HOW TO READ A BLOCK (report format 2)
// ===========================================================================================================================
//   game:                        map size, living players by type (H human, A AI colony, K king, N native), cities, units.
//   memory:                      the address space of the game process at the turn change: in use (committed + reserved) of the
//                                total (about 2048 MB without the "large address aware" flag of Colonization.exe, about 4096 MB with
//                                it on a 64 bit system), and the largest free block (big blocks fail first when it gets small: crash).
//                                Then a few data of the DLL that grow in a long game: the stored messages (and how many of them belong
//                                to players that are not human: the game shows nobody their turn log), the triggered
//                                event data of all players and the land cost tables of the workforce plan (CvPlayerAI::m_mapWfLandCost).
//   --- timed parts              ms, calls, ms/call and "max ms" (the longest single call) of the big parts of the turn
//                                (see enum Slot / g_aszSlotNames). A long single call can freeze the screen (assumption, not verified in
//                                the engine): the screen can probably only be redrawn between two calls of CvGame::updateMoves.
//   --- single updateMoves calls histogram of the single CvGame::updateMoves calls by duration: how often the screen stood
//                                still for < 50 ms, < 200 ms, < 1 s, < 5 s, longer. (The engine calls updateMoves again and again;
//                                CvUnitAI::AI_update may return true to "wait until the next slice".)
//   --- unit AI updates          CvUnitAI::AI_update per unit AI type (natives separate): total, calls, per call, max.
//   --- path searches by ...     KmodPathFinder::GeneratePath, attributed to the unit AI type that was running when the search
//                                was asked for (only the outermost search is timed, nested ones are not added twice). The line
//                                "paths outside of a unit AI update" is everything else (workforce plan, trade routes, ...).
//   --- slowest single ...       the 8 slowest single unit updates: owner, unit id, plot, unit AI and how much of it was path search.
//   --- per player               per player: doTurn, AI_doTurnPre, AI_doTurnPost, AI_unitUpdate, workforce plan, each as
//                                "ms / calls / longest single call". Use it to see how the cost grows with the number of players.
//   --- units by AI type         the units of every human / European AI / king player by unit AI type (UNITAI_*), counted at the start of the turn change
//                                (CvGame::doTurn calls WtpTiming::noteUnitAI per unit, the table is written in WtpTiming::flush). Use it with "per player" to see what
//                                the cost per unit is made of (transports, wagons, workers, soldiers ...).
//   --- counters                 size of the workforce plan problem: colonies, free colonists (workers), free jobs, rounds of
//                                step 3, colony scans in step 3 (the cost of step 3 grows with these).
// The slots SLOT_WF_S0..S5 split CvPlayerAI::AI_doWorkforcePlan into its steps (0 experts without raw material, 1 jobs, 2 workforce,
// 3 set-up of the target plan, 4 seats now, 5 carry out); SLOT_WF_PLAN is the greedy loop of step 3 itself.
//
// ===========================================================================================================================
// WHAT WAS FOUND AND CHANGED SO FAR (history, newest last; numbers are from one late game save, 3 European AIs + natives)
// ===========================================================================================================================
//  1. Pathfinding: KmodPathFinder can expand child nodes with TBB (setting PathfinderParallel). Measured: serial is about 25-30%
//     faster in the late game, so the default is 0 (serial). Pathfinding is still the largest single item (about 16 s per turn
//     change with 250,000-370,000 searches), but the count does not grow steadily with the turns (noisy, no trend).
//  2. AI_doWorkforcePlan (CvPlayerAI, the AI's plan which colonist works which job) was the part that GREW: turns 385-402 went
//     from 26.7 s to 42.4 s (+59%), about 60% of the whole turn change (46 s -> 70 s). Only the European AIs run it, 9-14 s each.
//  3. First suspect, the travel times of the colonies (AI_wfUpdateTravel), was cached; the log showed 0.0 ms for it from turn 398
//     while the plan time kept growing, so it was NOT the cause.
//  4. Cause: step 3 chose ONE (colonist, job) pair per round and scanned all free colonists against all free jobs of all colonies
//     in every round: cost ~ colonists x colonists x jobs. Fix: the candidates are kept per colony and only the colonies an
//     assignment touched are scanned again (the chosen pairs are the same as with the full scan, tie breaks included; checked with
//     a model on random cases, not with the real game). Measured afterwards (turn 404, the only turn logged with the fix):
//     workforce plan 42.4 s -> 4.0 s, turn change 70.5 s -> 28.8 s.
//  5. What is left in the late game (turn 404): AI unit updates 20 s of 29 s; pathfinding ~16 s (285,000 searches);
//     UNITAI_TRANSPORT_SEA ~8 s (125 calls, ~64 ms each) is the biggest unit AI type; CvSelectionGroupAI::AI_tradeRoutes ~6 s.
//     Next candidate: where the sea transports' path searches come from (see "path searches by the unit AI").
//  6. Considered and rejected for now: running AI players or AI_doWorkforcePlan in parallel threads. The game state (map, units,
//     the shared random number generator, the engine's drawing and Python calls) is shared and not thread safe, the order of the
//     players is part of the game rules, and the workforce plan costs only about 1 s per player after the fix. Only read-only
//     computations could be split (as TBB already does for the city job search).
//  8. Turn 424 (big map, 3 European AIs, 3486 units): pathfinding 23 s with 447,000 searches; UNITAI_TRANSPORT_SEA 6.3 s with 387,000 searches
//     (about 2,900 per ship, 0.014 ms each): something asks for a path far too often. The slots "in the unit AIs ... all callers" (ship
//     functions AI_respondToPickup, AI_deliverUnits, AI_travelToPort, ...) show which function takes the time (inclusive, parts overlap).
//  9. Turns 428-441 (version with the slots): the ship slots together are only 2-4 s of a 30-35 s updateMoves; AI_goodyRange grew to
//     2.6-4.6 s (12 ms per call) and was cut to 1.5-2 s (2.4 ms per call) by remembering a search without result for the turn. What is
//     left: pathfinding 17 s (380,000 searches), workforce plan step 3 5.8 s (3 plans, 106 colonies, 2981 workers, 7944 jobs: the
//     scan of a colony went through ALL workers for each of its jobs; now only through the workers that can be considered for it).
//     New slots SLOT_TR_PATH_POS / SLOT_TR_PATH_ROUTE: the path searches inside AI_tradeRoutes, from the position of the transport
//     (not cached) and from colony to colony (cache misses), to see how much of its 2-9 s they are.
// 10. Turn 464 (big map, 275 cities, 4,675 units, 45 s): pathfinding 22 s with 506,000 searches; UNITAI_COMBAT_SEA 8.8 s (607 updates, 66,700
//     searches, 110 per update): AI_moveTowardsVictimCity searched a path to every water plot next to every coastal city of every other player
//     for every warship in a port; now a plot whose upper bound of the value cannot beat the best one found has no search (same result).
//     Workforce plan 9 s, of it step 3 6.9 s (6,775 scans of colonies, about 1 ms each): the counters "pairs of colonist and job" show where
//     the scan spends its time. New slots SLOT_CS_* (AI_moveTowardsVictimCity / Danger / anyAttack / adjacentSeaAttack / siegeBlockade /
//     moveTowardsOcean) show which warship function takes the time.
// 11. Turns 466-470 (version with the pruning of note 10; big map, 277 cities, 4,771 units): workforce plan 8.4-8.6 s per turn change, of it step 3
//     6.5 s, nearly all of it France (61 cities, 1,406 units: 6.5 s; England and Spain about 0.9 s each). The counters show why: 3,468 free
//     colonists (about 1,150 per plan) and 9,546 free jobs; 2,594 rounds with 6,658 scans of a colony, each scan 42,000 pairs of colonist and
//     job (279 million pairs per turn change, 23 ns per pair: the cost is the number of pairs, not the work per pair). Fix: in the scan of a
//     colony a regular (not expert) colonist counts for a class of its unit type, home colony, held job and travel time to the colony; the
//     scan looks at three free colonists of a class at most, as a fourth one offers the same values and cannot change a list that keeps
//     strictly better candidates only (same chosen pairs; checked with a model on 200,000 random cases, not yet with the real game).
//     The counters "colonist visits skipped" and "classes" show the effect: the pairs looked at must fall by about the skipped share.
//     Not measured yet (the turns after it have no timing log). Other big items of these turns: AI_moveTowardsDanger 1.3-4.2 s (13-17 ms per
//     call), AI_anyAttack 1.3-1.7 s, paths outside the unit AIs 4-6 s in two of the turns (55,000 searches): next candidates.
// 12. Turns 474-482 (with the class dedup of note 11; big map, 4,800-4,900 units, kings at war with the colonies): the workforce plan fell from
//     8.4-8.6 s to 6.3-7.2 s (step 3 6.5 s -> 4.8-5.4 s; the skipped colonist visits are only 0.4% of the pairs, the rest is the number of
//     pairs itself: next candidate, the colonies that need no new scan). Update moves 40-50 s, of it AI_unitUpdate 27-31 s and path searches
//     21 s. The biggest single item: UNITAI_COMBAT_SEA 8-11 s, of it AI_goodyRange 5.5-6.7 s (613 calls, 10 ms per call, about 10 path searches
//     per call to plots with a revealed goody in the water, nearly all without result: the waters are enemy territory in the wars). Fix: a
//     plot that a unit could not reach is not searched again this turn for another unit of the same owner and type from the same water (or
//     the same plot); the counters CNT_GOODY_* show calls, searches, failed searches and memory hits.
//     In addition a unit (ship or land unit) searched for a goody only every second turn (unit id + turn even); since note 15 only with 1500 or more units. Other items: AI_tradeRoutes 2.5-10 s,
//     UNITAI_TRANSPORT_SEA 354,000 tiny searches (2.7 s), UNITAI_TRANSPORT_COAST 2 s (22 calls), AI_doTurnPost of France 4.4 s once (turn 482).
// 13. Workforce plan, second step of the classes (note 11 skipped only 0.4% of the pairs: the classes held the home colony and the job held
//     exactly, so nearly every colonist was a class of its own). A scan of a colony only needs to know whether the home colony is another
//     one and whether the held job is a job of this colony (the values depend on nothing else), so the classes are made from the unit type,
//     the travel time, that "moves" flag and the held job of this colony. The pairs chosen stay the same. The counters "pairs looked at" and
//     "colonist visits skipped" show the effect: the pairs (242 million per turn change before) must fall by the skipped share.
// 14. Turns 486-490 (version with notes 12 and 13; 5,200 units): AI_goodyRange 6.0 s -> 0.4-0.5 s (note 12 works, UNITAI_COMBAT_SEA 10 s -> 2.8-4.4 s).
//     The workforce plan step 3 stays at 4.9-5.5 s: the pairs looked at fell from 242 to 159 million, the colonist visits skipped are only 2.4
//     million (note 13 helped a third, not more). New biggest item: AI_tradeRoutes 9.8-21.8 s, of it the wagons (UNITAI_WAGON 6-12.6 s for 54-72
//     calls; one wagon 3 s with 982 path searches, six wagons at the same spot 295 searches each, 600-700 ms each): the check of the maximum trip
//     of land transports (10 turns) searched position -> source city and source -> destination city again for every route (the other blocks keep
//     their paths). Fix: source -> destination goes through the cache of the turn (WTP_getRoutePathCached), position -> source is kept once per
//     source city of the call. The results stay the same. Open: the pair scan of the workforce plan (step 3).
// 15. The halving of the goody searches (note 12: unit id + turn even) only starts with 1500 or more units that looked for a goody in the last turn change.
//     Measured at turns 486-490 (805-1062 units per turn, 398-552 skipped by the halving): AI_goodyRange 0.29-0.61 s, about 2 ms per searching call, so the
//     halving saved only about 0.2-0.3 s; the 5-6 s of turns 477-482 (477-613 calls, 10-12 ms each) were saved by the memory of the unreachable goodies.
// 16. Turns 492-509 (versions dd848162 to cc619563; 5,300-5,660 units, 286 cities): the wagons fell from 6-12.6 s to 1.8-3.3 s (note 14 works); the goody
//     searches stay at 0.4-0.6 s. New: the workforce plan grew to 11.7-12.9 s (step 3: 8.5 s, 265 million pairs, 4,840 free colonists, 13,570 jobs; France
//     9.7 s), AI_tradeRoutes 5.6-22 s of which only about 3 s are in the path slots, UNITAI_COLONIST 3.0 -> 7.5 s (calls 864 -> 1,385, 5.4 ms each, only 0.4 s
//     of it paths), UNITAI_TRANSPORT_SEA 10 s with 433,000 tiny searches (8.3 s, caller unknown), TRANSPORT_COAST 5.2 s (141 searches of 5 ms per ship).
//     Changes: (a) the scan of a colony in step 3 works out the part of a pair that does not depend on the single colonist (input of the job, the job
//     value with the lumber and mine adjustments, food) once per colonist type and job (WfPairBase), and skips dead pairs (no input, value 0 or less that no
//     must rule can lift) before the eta tests; the pairs chosen stay the same. The counters "pairs looked at" and "can do the job and reaches it in time" now
//     count fewer pairs (the dead ones are no longer counted as free). (b) New timing slots, no change of behavior: the parts of AI_tradeRoutes (set-up, unloading,
//     values, main loop, best destination, pick-up/filling, orders, final move), the colonist AI (AI_hasSuitableJob, AI_doWfTask, AI_betterJob, AI_joinCity,
//     AI_learn) and in the ship AIs AI_continueMission, AI_retreatToCity, AI_safety.
// 17. Turns 511-532 (5,700+ units): UNITAI_COLONIST 7.7 -> 14.3 s (AI_doWfTask). Suspect: AI_foodSurplusForNewcomer scanned all units per call, and
//     AI_bestFoodSurplusCity once per colony (286 x 5,700 units). Change: AI_bestFoodSurplusCity counts the colonists on their way once (a map city -> number).
//     New slots inside AI_doWfTask: the food check and the way to the colony, to see which part really costs.
// 18. Turn 529 (6,400 units): AI_doWfTask 12.4 s, but the food check never ran (no WF_JOIN_CITY) and the way to the colony is only 0.36 s. Suspect: the waiting colonists
//     (WF_WAIT) in a colony call AI_changeUnitAIType twice per turn (all unit AIs x all professions: canHaveProfession, AI_professionSuitability). Change: one pass
//     for both limits (99 and 49), canHaveProfession once per profession; same result. New slot SLOT_COL_CHANGEAI to confirm it.
//     Measured (turns 531/532): AI_doWfTask 12.4 -> 4.9 s, of it the profession search 4.4 s (1,514 calls, 2.9 ms). Change (agreed with the tester): with 500 or more
//     such calls in the last turn change only half of the waiting colonists look per turn (unit id + turn even), like the goodies; counter CNT_CHANGEAI_HALF_SKIPPED.
// 19. Turn 532: AI_tradeRoutes 19.5 s, of it 8.2 s colony to colony path searches (1,384 cache misses, 6 ms; the first coastal transport of a nation pays all of them, one
//     ship 6.2 s). Change (agreed with the tester, "spread over several turns"): AI players only, with 300 or more searches in the last turn: half of the pairs
//     (source id + destination id + turn even) are searched per turn, for the others the result of an earlier turn (at most 4 turns old) is used; counter
//     CNT_ROUTEPATH_STALE_USED. (2026-12-07: every 4th turn per pair, kept up to 8 turns; empty coastal transports of the AI in their own colony plan
//     their trips every second turn, CNT_COAST_PLAN_SKIPPED, agreed with the tester)
// 20. Governor game, turns 235-255 (1,900 units, 220 cities, 4 AIs; compared with two longer games): turn time 8.8 s (older Governor game 10.6 s, Conquistador
//     game 7.8 s with fewer units). The 100,000-300,000 tiny searches per turn of the transports are AI_europeUpdate (80-95% of all searches, 10,000 per call at
//     15-25 calls), but they cost only 0.2-0.6 s together (2-4 microseconds each, so cache hits or searches that end at once): they only inflate the counter.
//     The real time of UNITAI_TRANSPORT_SEA (2.9 s) is section 5 of AI_transportSeaMove (1.5 s, 40-100 ms per call, almost no searches): that is mainly
//     AI_tradeRoutes, whose part 'the final loading and the move order' took 1.16 s (28 ms per call, no searches). New slot SLOT_TR_MOVE splits the
//     pushMission(MISSION_MOVE_TO) (the ship moves at once: visibility updates, cargo) from the unloading in the destination city. No change of behavior.
// 21. AI ship limit (agreed with the tester, behavior change, game option GAMEOPTION_AI_SHIP_LIMIT, off by default): UNITAI_TRANSPORT_SEA is 57% of the unit AI time
//     (2.9 s of 5.1 s at turns 235-255, 126 ships for 64 colonies, 23 ms per ship, 33 ms with 185 ships; the other unit types cost 1-3 ms per unit). A colonial AI
//     buys / builds no further transport ship at max(AiShipFloor, AiShipBase + cities * AiShipPct / 100) (Conquistador 50%, +2; staggered by difficulty like the
//     brake). Ships that exist stay. Log: the 'ships |' lines of WTP_AiBrake.txt. To judge it: compare the transport ship count and UNITAI_TRANSPORT_SEA time by turn.
//     Review 2026-12-07: AI_doTransportPurchase (units waiting in Europe, goods piling up) did not ask the limit; the AIs had about one transport per colony (19 with
//     18 colonies, limit 11). It asks wtpTransportLimitReached now like the other purchases.
// 22. AI bonus brake (agreed with the tester, behavior change, game option GAMEOPTION_AI_BONUS_BRAKE, off by default): fewer colonists and cities of the AI by taking part of the
//     difficulty bonuses (CIV4HandicapInfo.xml) away: groups units (AITrainPercent: unit costs, prices in Europe/Africa/Port Royal, equipment, education; AIUnitUpgradePercent; the
//     immigration threshold AIGrowthPercent, in the growth group since note 37), growth (AIGrowthPercent in CvPlayer::getGrowthThreshold) and production (AIConstructPercent, AIHurryPercent), each with the per-era
//     bonus. The AI keeps AiBonus<Group>Pct percent of its bonus (Conquistador 50, Governor 60, Patriot 70, Revolutionary 80, easier levels 100 = unchanged). The wish for cities
//     (AI_desiredCityCount) follows the population of the cities and the founders on the map, not the military units: fewer colonists and slower growth lower it indirectly.
//     Free immigrants of the AI (CvGame::doTurn, TAC - AI More Immigrants, about 5% per turn on Epic for all AIs): each AI gets its immigrant only with the AiBonusGrowthPct chance of its level (AiBonusUnitsPct before note 37) (Conquistador 50%, Governor 60%, ...).
//     Rebel group (AiBonusRebelPct): the extra rebel sentiment of the AI cities (iAIRebelModifier, +30%, CvCity::doRebelSentiment) is kept at 0% at Conquistador, 20/40/60% above (the sentiment gives a
//     city up to MAX_REBEL_YIELD_MODIFIER% on all yields; a lower sentiment of the AI also delays its own revolution).
//     Not changed: the places where the AI logic reads AITrainPercent as a measure (defenders wanted, ...), the missionary / trade rates, the worker speed.
// 23. State log WTP_AiStats.txt (CvPlayerAI.cpp wtpLogAiStats, called from CvGame::doTurn, always on, reads only): every 10 turns one line per colonial player (the human too, as reference):
//     cities, population, units, ships, gold, rebel sentiment average, net yields, score, and since the last line the ships refused by the ship limit and the free immigrants given / skipped.
//     Purpose: compare games with and without the brakes (the timing log only shows the time, not what the brakes did to the AI). The first line of a session names difficulty and options.
// 24. Settlement brake as a soft ramp (autoplay game with all options: the brake came too late, the AI reached 40+ cities): AiBrakeStartPct (default 50): from this percentage of the
//     soft limit on every further city keeps a smaller part of the wish (100% at the start down to the falloff of the level at the limit, then still less, minimum 10%), instead of
//     nothing below the limit and a flat falloff above it (CvPlayerAI.cpp wtpBrakeSoftWish). Warships are not limited (the AI needs them). Workforce plan step 3: the first regular
//     colonist of a type in a scan of a colony notes the jobs that can be pairs, the others of its type look at those only (the 99 million pairs per turn change were about half
//     dead or blocked jobs; same pairs and order). Not measured yet: compare the counter 'pairs looked at' and the time of step 3.
// 28. WTP_AiStats.txt: new column 'gold income' per colonial player since the last line (total, goods sold in far ports (cargo of the ships), warehouse overflow sales, domestic market, deals, and the part of them that the AI trade
//     bonus iAIExtraTradePercent added; CvPlayerAI.cpp wtpTradeGoldNoted / wtpAiStatsIncome). Only a log, changes nothing in the game.
// 32. WTP_AiStats.txt: second line per colonial player 'bells | ...' (raw bells before the modifiers, colonists in bell professions, the parts of the bell modifier, biggest bell city; CvPlayerAI.cpp wtpLogAiStats). Only a log, changes nothing in the game.
// 37. AI military limit and stricter growth brake (2026-12-07, agreed with the tester, behavior change, game option GAMEOPTION_AI_BONUS_BRAKE): game turn 530 (Conquistador, all
//     brakes on) the AIs had 290-670 military units, the human 237. A colonial AI now wants an army (CvPlayerAI.cpp wtpMilitaryArmy: land units with a combat strength, weighted like the
//     expeditionary force of the king, NBMOD) that beats its own expeditionary force (CvPlayer::getEuropeMilitary, the value AI_doStrategy compares when it declares independence,
//     with its combat bonus against the king AI_getColonialMilitaryModifier) by AiMilitaryRefPct (110 / 120 / 130 / 140 percent from Conquistador up, 100 below), and at least the
//     army of the strongest human player by AiMilitaryHumanPct. The part of the target it wants grows with the game from AiMilitaryStartPct (30) to 100 percent at the estimated
//     end turn, and is 100 percent once the AI prepares its revolution. Above the target the value of the military unit AIs (AI_unitAIValueMultipler: built in cities, bought in
//     Europe, colonists that take up arms) falls linearly to 0 at AiMilitaryStopPct (130) percent; defenders of a colony without defender and anything after the
//     declaration of independence are not limited; in a war with a European nation both targets are raised by AiMilitaryWarPct (150; it lifted the limit at first,
//     and an AI with a lot of gold could then buy an army of any size at once). Why the target follows the king: the expeditionary force grows whenever the colony
//     gets stronger than it, so an army without a target only makes the king grow. Growth group of the bonus brake: 25 / 40 / 55 / 70 percent from Conquistador up (before 50 / 60
//     / 70 / 80); the immigration threshold and the free immigrants of the AI moved from the units group to the growth group. A settings file that still has the old growth
//     values gets the new ones appended. Log: 'military |' lines of WTP_AiBrake.txt (wtpLogMilitary, every 25 turns per colonial AI).
//     Review 2026-12-07: the army counts only units that can attack (wagons, treasures and great generals have a combat strength too, but are 'only defensive');
//     the bonus brake reduces the bonuses of the colonial AIs only (production costs and the overflow sales of the natives were reduced too, as some callers
//     only ask !isHuman()).
// 38. Overflow forecast and transport figures (2026-12-08, from the comparison with the ATS requirements paper; the tester agreed to points 1 and 2): the export urgency of
//     the automated transports (CvSelectionGroupAI.cpp wtpExportUrgency) looks at the fill level that the store of the colony will have in WTP_OVERFLOW_FORECAST_TURNS (4) turns
//     at its production of this turn (CvCity::wtpStorageGrowth: stock of the next turn minus stock now, all goods that count for the storage capacity, once per colony and turn),
//     not only at the level now: a colony that fills up fast is fetched from before it is at 85 percent (at most level 2, level 3 stays for a store that is full now). It applies
//     wherever the urgency is used (the human player's automated transports and the AI transports while their option 'trade route logic' is on). The transport overview shows
//     in its top line the trips without cargo of the last 20 turns (counted when AI_tradeRoutes ends, human player, not saved), the colonies whose store is full within 4 turns,
//     and the export that has waited longest (CyPlayer.getTransportKpi, CvSelectionGroupAI.cpp wtpTradeKpi). Not measured yet: compare the 'overflow sold / lost' lines and the
//     piles of exported goods in WTP_TradeRoutes.txt before and after.
// 39. Map reveal of the AI (2026-12-08, agreed with the tester): AI_doSuppressRevolution revealed the whole map for every AI from turn 1 (upstream refactoring of May 2025, commit
//     2cf24c2a, moved the reveal in front of the checks; the Original TAC code revealed it for the king only, once he was at war with a colony and had ships in Europe). The reveal
//     is back behind these checks and only until the first wave is sent. Colony AIs and kings in peace explore the map themselves now. Applies to new games; a savegame that was
//     played with the old code keeps the map the AIs already have.
// 40. Workforce plan step 3 in a long game (2026-12-14, Massive map, turn 787, 11,500 units): step 3 took 16.3 s of a 40 s turn change and grew
//     fastest of all parts (0.5 s at turn 450): 565 million pairs looked at in 4,689 scans of a colony (8,837 free colonists, 17,773 free jobs, 5 plans),
//     while the classes of identical colonists (note 13) skipped only 2.8 million. The experts were left out of the classes and of the noted jobs
//     (note 24), and step 3 asked wfIsExpertFor (a loop over the professions) for every pair. All three depend only on the unit type (the ideal
//     profession comes from the unit class), so: experts are in the classes too, they use the noted jobs of their unit type, and WF_EXPERT_FOR reads
//     a table of (unit type, profession) made once per plan. Same pairs, same order. To check: 'pairs looked at', 'colonist visits skipped' and the
//     time of step 3 at the same game turns.
// 41. AI idle colonist brake (2026-12-14, agreed with the tester: all four measures, 10 per colony, a game option of its own, GAMEOPTION_AI_IDLE_BRAKE, off by default):
//     in the long game of note 40 the five colonial AIs had 5,150 colonists without a job on the map (70 percent of their units; about 5,500 left without a job by
//     every plan). The settlement brake holds the AIs at 16-18 colonies while growth, immigration (400-1,200 crosses per turn) and purchases go on, and the plan
//     even bought experts to replace regular colonists, who then had no job. They cost the pairs of step 3 (note 40), the colonist AI and, as units on the map,
//     probably the memory (the growth per turn rose with the number of units). The workforce plan counts the colonists left without a job by step 3 (learners
//     excepted, Europe and Africa included); above AiIdleColonistsPerCity (10) per colony the brake is on (CvPlayerAI::m_iWfIdleBrake, saved): (a) no colonists
//     are bought (AI_doCivilianPurchases after settlers and pioneers, the general purchase of AI_doEurope; AI_buyExpertForOpportunity only for a free job,
//     WfOpenOpportunity::bReplaces), (b) idle colonists (task WF_WAIT or none) stay on the docks (CvUnitAI::AI_europe) and no immigrant is hurried on a ship
//     visit, (c) the next plan counts the crosses at AiIdleCrossesPct (25) percent (expert preachers keep their trade), (d) step 3b gives the idle colonists in
//     America a weak job (value 0 or less allowed) in the nearest colony within 12 turns that keeps its food surplus at WF_FOOD_MIN; without a job a citizen leaves
//     its colony in step 5. Log: 'idle |' lines of WTP_AiBrake.txt (every 25 turns). To judge it: UNITAI_COLONIST in 'units by AI type', the memory per turn and the time of step 3.
// 36. AI_desiredCityCount (2026-12-04, agreed with the tester): the loop over all units of the player (the colonists that can found a colony and stand on the
//     map) ran at every call; the production of the cities, the settler gate and the AI of the units ask thousands of times per turn. Now CvPlayerAI.cpp
//     wtpFoundersOnMap keeps the number until a unit of the player comes onto the map or leaves it (CvUnit::jumpTo with / without a plot, CvUnit::setUnitTravelState
//     call wtpNoteMapUnitsChange) or another game starts; only there can the number change, so the wish for cities stays exactly the same. The two loops over the
//     cities are one. Counters CNT_FOUNDERS_COUNTED / CNT_FOUNDERS_CACHED: their sum is the number of calls, the first one the loops that remain.
// 35. Hannes' AI code (2026-12-04): AI_isFirstColonySiteAllowed looked at a square of 31 x 31 plots (and more after 12 turns of searching) for every plot of
//     the map that the first colony site search rated, to find the way to Europe in the east; now a distance map of all plots (CvPlayerAI.cpp
//     wtpEastEuropeDistances, built once per game and turn, breadth first over the 8 neighbours = the same squares) answers with one number; same sites.
//     Its turn cache also compares WtpTiming::gameNumber now. AI_treasureRetreat sorts the own colonies once instead of in each of its 4 passes, and the
//     move order uses the flags of the pass that found the plot instead of the loop variable iPass after the loop (only VC++ 2003 kept it alive); same orders.
// 34. Review of 2026-12-04: the caches of the AI and of the automated transports that outlive a single call (function statics kept for a turn or longer:
//     colony path cache and the old paths of note 19, goody memory of note 12, the counters of the halvings of notes 15 / 18 / 19, the served turns of the
//     urgency of the transports, the soft limit of the settlement brake, the peace check of the warships) were only compared with the game turn. A savegame
//     loaded in the same turn, or another game at the same turn number, used the values of the game before, and a machine that had loaded a game decided
//     differently from one that had played on (network game: out of sync). Now they also compare WtpTiming::gameNumber (counted up by CvGame::reset, that is
//     a new game and every load). The logs: WTP_AiStats.txt writes its 'run' line for every game ('counters from turn T'), the counters of both logs start new
//     with every game, the 'gold income' total is counted by the log itself (the first line after a load showed the income since the start of the game), and the
//     income by source is counted for the human players too (before only the domestic market). No change of the AI behavior in a game that is played without a load.
// 33. WTP_AiStats.txt: third line per colonial player 'halls | ...' (cities per stage of the town hall line with their bell colonists and the output per worker, cities per stage of the printing line; CvPlayerAI.cpp wtpLogAiStats). Only a log, changes nothing in the game. It shows if the AI is further up the lines than a human player.
// 31. The settlement brake was too strict (autoplay: 10 cities per AI with the options on, 17 without; the aim is about the middle, 13 to 14): new defaults AiBrakeStartPct 60 (before 50) and falloff 15 / 25 / 30 / 35 / 40
//     (before 10 / 20 / 25 / 30 / 35); the leader cap stays 105 / 115 / 125 / 135 / 145. An existing WTP_Settings.txt keeps its own values.
// 30. AiBonusOverflowPct (new group of the AI bonus brake, defaults 100 / 60 / 65 / 70 / 80): the price of the overflow of the warehouses of the AI (CvPlayer::wtpAiStorageSellPercent, CvCity cache of the storage loss values).
//     New defaults of the settlement brake: leader cap 105 / 115 / 125 / 135 / 145 and falloff 10 / 20 / 25 / 30 / 35 (before 115 / 130 / 140 / 150 / 160 and 15 / 25 / 30 / 35 / 40); an existing WTP_Settings.txt keeps its own values.
// 29. AiWarshipVictimEvery (default 4, option AI Ship Limit): in peace a warship (UNITAI_COMBAT_SEA) searches the coastal cities of the other nations (CvUnitAI::AI_moveTowardsVictimCity, about 40 path
//     searches per call, a quarter of the turn time in long games) only every N-th turn (unit id + turn); privateers (AI_pirateMove) and barbarians are not touched, in a war it runs every turn.
//     Counter CNT_WARSHIP_VICTIM_SKIPPED.
// 27. AiWarshipPeaceEvery (default 2, option AI Ship Limit): in peace (wars with natives count as peace) a warship that does not carry goods acts only every N-th turn (CvUnitAI::AI_combatSeaMove,
//     unit id + turn), counter CNT_WARSHIP_PEACE_SKIPPED; the ships still guard, and heal at once when they are hurt.
// 26. AiWarshipViewPct (default 120, option AI Ship Limit): the AI counts its warships at this percentage when it decides to build or buy more (CvPlayerAI.cpp wtpWarshipView, used in AI_unitAIValueMultipler
//     and in the value of a ship): about 17 percent fewer warships.
// 25. Ship limit also for warships that carry goods in peace (autoplay game, turn 200: 34 of 41 transport AIs of one AI were warships, limit 6): AI_doPeaceWarships makes a warship a transport only below the limit
//     and sends empty ones back to war duty above it; the number of warships that are built is not limited.
//  7. The long times matter more with more AI players (the tester plays with only 3 opponents because of the turn time): the plan
//     scales about linearly with the number of European AIs, so the per player table is there to measure that.
//
// ===========================================================================================================================
// SETTINGS
// ===========================================================================================================================
// Reads "WTP_Settings.txt" from the mod folder at every turn change (created with defaults when missing), so values can be
// changed while the game is running:
//   PathfinderParallel=1     1 = child nodes of the path search are expanded with TBB, 0 = always serial (default, faster in the measurements)
//   PathfinderMinChildren=0  parallel only when at least this many child nodes have to be expanded in one step
//   AiBrake*                 the soft limit of the AI settlement brake (game option GAMEOPTION_AI_CITY_BRAKE): floor, plots per city, human term,
//                            unit load term (AiBrakeUnitsPerCity / AiBrakeUnitsPctPerUnit / AiBrakeUnitsMaxPct), start of the soft ramp (AiBrakeStartPct), difficulty values
//   AiShip*                  the limit of the transport ships of a colonial AI (game option GAMEOPTION_AI_SHIP_LIMIT): AiShipBase, AiShipFloor and the ships per 100
//                            cities for every difficulty level (AiShipPct, AiShipPct_Governor, ...; Conquistador is the level it was set for)
//   AiBonus*Pct              the part of the difficulty bonus of the AI that it keeps (game option GAMEOPTION_AI_BONUS_BRAKE): AiBonusUnitsPct, AiBonusGrowthPct, AiBonusProductionPct, AiBonusRebelPct,
//                            each for every difficulty level (..., _Governor, _Patriot, _Revolutionary, _EasierLevels; Conquistador without suffix)
//   AiPalacePct              the AI builds a Palace in at most this percentage of its colonies, at least 3 (same game option), for every difficulty level like AiBonus*Pct
//   AiMilitary*              the military limit of the colonial AI (same game option, note 37): AiMilitaryStartPct, AiMilitaryStopPct and per difficulty level AiMilitaryRefPct /
//                            AiMilitaryHumanPct (target against the own expeditionary force / against the strongest human army)
//   AiIdle*                  the idle colonist brake of the colonial AI (game option GAMEOPTION_AI_IDLE_BRAKE, note 41): AiIdleColonistsPerCity (colonists without a job per
//                            colony above which it is on), AiIdleCrossesPct (the value of the crosses in the workforce plan while it is on)
//   ShiftLoadExclude=...     the goods that Shift + load (fill all free cargo slots) leaves on the quay, YIELD_ names separated by commas (CvUnit::loadAllYieldsByValue)
//   ShiftLoadInclude=...     exceptions: goods that Shift + load takes although the automatic rules (livestock, raw materials) or the list above leave them
//   BalanceLog=5             every N turns (0 = off): WTP_Balance.txt, one line per colony and per player (also the AI): citizens, work, food, production by group, happiness,
//                            law, health, goods made and in stock, gold, units, tax rate; tab separated, opens in Excel (CvGame.cpp wtpBalanceLog)
//   EconomyLog=10            every N turns (0 = off): WTP_Economy.txt, one figure per line, human player, AI players and natives: income and expenses by source, where the
//                            colonists come from, projects, what the balancing rules do, prices and sales in the ports; tab separated (CvPlayerAI.cpp wtpLogEconomy)
//   TradeRouteLog=1          1 = WTP_TradeRoutes.txt: what the automated transports of the human player considered and decided in every turn, and the goods that
//                            pile up in the colonies (CvSelectionGroupAI.cpp WtpTrLog), 0 = off
// In a network multiplayer game these settings are not read from the file (every machine has to calculate the same game): the built-in
// values are used, see forceNetworkDefaults.
//
// This logging is meant to stay in the mod permanently: it is the basis for judging performance changes and for evaluating logs
// sent in by other players. It is cheap (a few clock reads per call, main thread only, one file write per turn change).
// To switch it off in the code, remove (or comment out) the following define: all Scope / Lap / UnitScope / PlayerScope /
// count / note* calls then compile to nothing and WTP_Timing.txt is no longer written. The settings (WTP_Settings.txt) keep working.
#define WTP_TIMING

// the revision string of the build (defined in CvInitCore.cpp from the autogenerated AutoGitVersion.h)
extern const char* szGitVersion;

namespace WtpTiming
{
	enum Slot
	{
		SLOT_GAME_DOTURN,
		SLOT_GAME_UPDATEMOVES,
		SLOT_MAP_DOTURN,
		SLOT_TEAM_DOTURN,
		SLOT_PLAYER_DOTURN,
		SLOT_PLAYER_DOTURNUNITS,
		SLOT_AI_DOTURNPRE,
		SLOT_AI_DOTURNPOST,
		SLOT_AI_DOTURNUNITSPRE,
		SLOT_AI_DOTURNUNITSPOST,
		SLOT_AI_UNITUPDATE,
		SLOT_CITY_DOTURN,
		SLOT_CITYAI_DOTURN,
		SLOT_ASSIGN_WORKING_PLOTS,
		SLOT_TRADE_ROUTES,
		SLOT_PATH_GENERATE,
		SLOT_PRE_DOCOUNTER,
		SLOT_PRE_DOENEMYUNITDATA,
		SLOT_PRE_DOEMOTIONS,
		SLOT_PRE_DOUNITAIWEIGHTS,
		SLOT_PRE_DOMILITARY,
		SLOT_PRE_DOSTRATEGY,
		SLOT_PRE_UPDATEYIELDVALUES,
		SLOT_PRE_DOCITIZENRELOCATION,
		SLOT_PRE_DOPEACEWARSHIPS,
		SLOT_PRE_UPDATEFULLSTORAGE,
		SLOT_PRE_DOWORKFORCEPLAN,
		SLOT_PRE_DORECLAIMTERRITORY,
		SLOT_PRE_DOSURPLUSPIONEERS,
		SLOT_PRE_DONATIVEMERCDEFENSE,
		SLOT_PRE_LOGSTATUSSUMMARY,
		SLOT_WF_TRAVEL,
		SLOT_WF_PLAN,
		SLOT_WF_S0,
		SLOT_WF_S1,
		SLOT_WF_S2,
		SLOT_WF_S3SETUP,
		SLOT_WF_S4,
		SLOT_WF_S5,
		SLOT_SHIP_RETREAT,
		SLOT_SHIP_AFRICA,
		SLOT_SHIP_TRADECITY,
		SLOT_SHIP_DELIVER,
		SLOT_SHIP_PICKUP,
		SLOT_SHIP_SAILPORT,
		SLOT_SHIP_TRAVELPORT,
		SLOT_SHIP_COLLECT,
		SLOT_SHIP_TREASURE,
		SLOT_SHIP_EXPLORE,
		SLOT_SHIP_GOODY,
		SLOT_TS_START,
		SLOT_TS_SAIL,
		SLOT_TS_PICKUP,
		SLOT_TS_EMPTY,
		SLOT_TS_REST,
		SLOT_UA_EUROPE,
		SLOT_UA_AFTERATTACK,
		SLOT_TR_PATH_POS,
		SLOT_TR_PATH_ROUTE,
		SLOT_CS_VICTIM,
		SLOT_CS_DANGER,
		SLOT_CS_ANYATTACK,
		SLOT_CS_ADJACENT,
		SLOT_CS_SIEGE,
		SLOT_CS_OCEAN,
		SLOT_TR_SETUP,
		SLOT_TR_UNLOAD,
		SLOT_TR_VALUES,
		SLOT_TR_MAINLOOP,
		SLOT_TR_BEST,
		SLOT_TR_PICKUP,
		SLOT_TR_ORDERS,
		SLOT_TR_PUSH,
		SLOT_TR_MOVE,
		SLOT_COL_HASJOB,
		SLOT_COL_WFTASK,
		SLOT_COL_FOOD,
		SLOT_COL_TRAVEL,
		SLOT_COL_CHANGEAI,
		SLOT_COL_BETTERJOB,
		SLOT_COL_JOIN,
		SLOT_COL_LEARN,
		SLOT_SHIP_CONTINUE,
		SLOT_SHIP_RETREATCITY,
		SLOT_SHIP_SAFETY,
		SLOT_COUNT
	};

	// timed per player (table "per player")
	enum PlayerSlot
	{
		PS_DOTURN,
		PS_AI_DOTURNPRE,
		PS_AI_DOTURNPOST,
		PS_AI_UNITUPDATE,
		PS_WORKFORCEPLAN,
		PS_COUNT
	};

	static const char* const g_aszPlayerSlotNames[PS_COUNT] =
	{
		"doTurn",
		"AI_doTurnPre",
		"AI_doTurnPost",
		"AI_unitUpdate",
		"WorkforcePlan"
	};

	// counters (summed over the turn change)
	enum Counter
	{
		CNT_WF_PLANS,
		CNT_WF_COLONIES,
		CNT_WF_WORKERS,
		CNT_WF_JOBS,
		CNT_WF_ROUNDS,
		CNT_WF_COLONY_SCANS,
		CNT_WF_PAIRS_LOOKED,
		CNT_WF_PAIRS_FREE,
		CNT_WF_PAIRS_VALUED,
		CNT_WF_WORKERS_SKIPPED,
		CNT_WF_WORKER_CLASSES,
		CNT_GOODY_CALLS,
		CNT_GOODY_SEARCHES,
		CNT_GOODY_SEARCHES_FAILED,
		CNT_GOODY_MEMO_HITS,
		CNT_GOODY_HALF_SKIPPED,
		CNT_CHANGEAI_HALF_SKIPPED,
		CNT_WARSHIP_PEACE_SKIPPED,
		CNT_WARSHIP_VICTIM_SKIPPED,
		CNT_ROUTEPATH_STALE_USED,
		CNT_FOUNDERS_COUNTED,
		CNT_FOUNDERS_CACHED,
		CNT_COAST_PLAN_SKIPPED,
		CNT_COUNT
	};

	static const char* const g_aszCounterNames[CNT_COUNT] =
	{
		"workforce plans made (one per AI player)",
		"colonies in the plans",
		"free colonists (workers) in the plans",
		"free jobs in the plans",
		"rounds of step 3 (one pair assigned per round)",
		"colony scans in step 3 (colonies searched again after an assignment)",
		"pairs of colonist and job looked at in the scans of step 3 (free colonist x free job of the colony)",
		"  of these: the colonist can do the job and reaches it in time",
		"  of these: the job has its input and a value above 0 (the pair is worth a candidate)",
		"colonist visits skipped in the scans of step 3 (a fourth identical colonist cannot change a kept candidate)",
		"classes of identical colonists (per colony, experts included) in the plans",
		"AI_goodyRange: calls that searched (not answered by the memory of the unit)",
		"AI_goodyRange: path searches to a goody plot",
		"  of these: no path found (the search went through all water that can be reached)",
		"AI_goodyRange: goody plots without a search, another unit of the same owner and type had no path to it from the same water this turn",
		"AI_goodyRange: calls that skipped the search because it is the other half of the units' turn (every second turn, only with 1500 or more units)",
		"AI_doWfTask: waiting colonists that skipped the search for a new profession because it is the other half of the colonists' turn (only with 500 or more asked in the last turn)",
		"CvUnitAI::AI_combatSeaMove: warships that skipped their move in peace because it is not their turn (game option AI Ship Limit, AiWarshipPeaceEvery)",
		"CvUnitAI::AI_combatSeaMove: warships that did not search a target city (AI_moveTowardsVictimCity) in peace because it is not their turn (game option AI Ship Limit, AiWarshipVictimEvery)",
		"AI_tradeRoutes: colony to colony paths taken from an earlier turn instead of a new search (three of four pairs, each pair is searched every 4th turn, only with 300 or more searches in the last turn)",
		"AI_desiredCityCount: founders on the map counted with the loop over all units of the player (a unit came onto the map or left it since the last count)",
		"AI_desiredCityCount: founders on the map taken from the last count (no unit of the player came onto the map or left it since)",
		"AI_transportCoastMove: empty coastal transports of the AI in their own colony that did not plan a trip because it is the other half of them (every second turn)"
	};

	// buckets of the single updateMoves calls (ms, upper limits)
	enum { FREEZE_BUCKETS = 5 };
	static const int g_aiFreezeLimit[FREEZE_BUCKETS] = { 50, 200, 1000, 5000, 0 };

	enum { TOP_UNITS = 8 };

	static const char* const g_aszSlotNames[SLOT_COUNT] =
	{
		"CvGame::doTurn",
		"CvGame::updateMoves",
		"CvMap::doTurn",
		"CvTeam::doTurn",
		"CvPlayer::doTurn",
		"CvPlayer::doTurnUnits",
		"CvPlayerAI::AI_doTurnPre",
		"CvPlayerAI::AI_doTurnPost",
		"CvPlayerAI::AI_doTurnUnitsPre",
		"CvPlayerAI::AI_doTurnUnitsPost",
		"CvPlayerAI::AI_unitUpdate",
		"CvCity::doTurn",
		"CvCityAI::AI_doTurn",
		"CvPlayerAI::AI_assignWorkingPlots",
		"CvSelectionGroupAI::AI_tradeRoutes",
		"KmodPathFinder::GeneratePath (all path searches)",
		"  in AI_doTurnPre: AI_doCounter",
		"  in AI_doTurnPre: AI_doEnemyUnitData",
		"  in AI_doTurnPre: AI_doEmotions",
		"  in AI_doTurnPre: AI_doUnitAIWeights",
		"  in AI_doTurnPre: AI_doMilitary",
		"  in AI_doTurnPre: AI_doStrategy",
		"  in AI_doTurnPre: AI_updateYieldValues",
		"  in AI_doTurnPre: AI_doCitizenRelocation",
		"  in AI_doTurnPre: AI_doPeaceWarships",
		"  in AI_doTurnPre: AI_updateFullStorage",
		"  in AI_doTurnPre: AI_doWorkforcePlan",
		"  in AI_doTurnPre: AI_doReclaimTerritory",
		"  in AI_doTurnPre: AI_doSurplusPioneers",
		"  in AI_doTurnPre: AI_doNativeMercDefense",
		"  in AI_doTurnPre: AI_logStatusSummary",
		"    in AI_doWorkforcePlan: AI_wfUpdateTravel (travel times of the colonies)",
		"    in AI_doWorkforcePlan: target plan (step 3, pairs of colonist and job)",
		"      workforce plan step 0 (experts without raw material)",
		"      workforce plan step 1 (jobs, incl. travel times)",
		"      workforce plan step 2 (workforce)",
		"      workforce plan step 3 set-up (before the pairs are chosen)",
		"      workforce plan step 4 (seats now)",
		"      workforce plan step 5 (carry out)",
		"  in the unit AIs (ships and others, all callers): AI_retreatFromDanger",
		"  in the unit AIs (ships and others, all callers): AI_sailForAfricaUnits",
		"  in the unit AIs (ships and others, all callers): AI_tradeWithCity",
		"  in the unit AIs (ships and others, all callers): AI_deliverUnits",
		"  in the unit AIs (ships and others, all callers): AI_respondToPickup",
		"  in the unit AIs (ships and others, all callers): AI_sailToPreferredPort",
		"  in the unit AIs (ships and others, all callers): AI_travelToPort",
		"  in the unit AIs (ships and others, all callers): AI_collectGoods",
		"  in the unit AIs (ships and others, all callers): AI_treasureTransportMove",
		"  in the unit AIs (ships and others, all callers): AI_exploreCoast / AI_exploreOcean / AI_exploreDeep",
		"  in the unit AIs (ships and others, all callers): AI_goodyRange",
		"  in AI_transportSeaMove: section 1, from the start to the sail state (flee, settler state, Africa units, trading with the city)",
		"  in AI_transportSeaMove: section 2, the sail state (deliver, continue mission, sail to the preferred port)",
		"  in AI_transportSeaMove: section 3, the pickup state",
		"  in AI_transportSeaMove: section 4, an empty ship (pickup of settlers, waiting, pickup within 5 turns)",
		"  in AI_transportSeaMove: section 5, the rest (cargo count, random pickup, trade routes, idle pickup, goodies, exploring)",
		"  in the unit AIs (all callers): AI_europeUpdate (units in Europe or Africa: buying, loading, sending out)",
		"  in the unit AIs (all callers): AI_afterAttack",
		"  path searches of the trade routes (AI_tradeRoutes) from the position of the transport (not cached)",
		"  path searches of the trade routes (AI_tradeRoutes) from colony to colony (cache misses)",
		"  in the unit AIs (warships and others, all callers): AI_moveTowardsVictimCity",
		"  in the unit AIs (warships and others, all callers): AI_moveTowardsDanger",
		"  in the unit AIs (warships and others, all callers): AI_anyAttack",
		"  in the unit AIs (warships and others, all callers): AI_adjacentSeaAttack",
		"  in the unit AIs (warships and others, all callers): AI_siegeBlockade",
		"  in the unit AIs (warships and others, all callers): AI_moveTowardsOcean",
		"    in AI_tradeRoutes: set-up (the routes of the owner, one pass over all of them)",
		"    in AI_tradeRoutes: unloading in the colony the transport stands in",
		"    in AI_tradeRoutes: values of the cargo for the destinations",
		"    in AI_tradeRoutes: the loop over the source colonies and routes (incl. the max-trip check)",
		"    in AI_tradeRoutes: choosing the best destination",
		"    in AI_tradeRoutes: pick-up stop, filling the hold, waiting",
		"    in AI_tradeRoutes: the orders for the tooltip (updateTradeOrders)",
		"    in AI_tradeRoutes: the final loading and the move order (without the move itself)",
		"    in AI_tradeRoutes: pushMission(MISSION_MOVE_TO): the first leg of the ship is carried out at once (visibility updates, cargo, no path search)",
		"  in the colonist AI (all callers): AI_hasSuitableJob of the colony",
		"  in the colonist AI (all callers): AI_doWfTask",
		"    in AI_doWfTask: the food check of the target colony (AI_foodSurplusForNewcomer / AI_bestFoodSurplusCity)",
		"    in AI_doWfTask: the way to the colony (travel times, ship, paths)",
		"    in AI_doWfTask: a waiting colonist looks for a new profession (AI_changeUnitAIType)",
		"  in the colonist AI (all callers): AI_betterJob",
		"  in the colonist AI (all callers): AI_joinCity / AI_joinOptimalCity",
		"  in the colonist AI (all callers): AI_learn",
		"  in the unit AIs (ships and others, all callers): AI_continueMission",
		"  in the unit AIs (ships and others, all callers): AI_retreatToCity",
		"  in the unit AIs (ships and others, all callers): AI_safety"
	};

	struct Data
	{
		bool bInit;
		DWORD iMainThread;
		__int64 iFrequency;
		__int64 aiTicks[SLOT_COUNT];
		__int64 aiCalls[SLOT_COUNT];
		int aiDepth[SLOT_COUNT];
		__int64 aiMaxTicks[SLOT_COUNT];
		__int64 aiPathSearches[SLOT_COUNT]; // path searches (outermost) that were run inside the part (inclusive, like the ms)
		__int64 aiUnitTicks[2][NUM_UNITAI_TYPES + 1];
		__int64 aiUnitCalls[2][NUM_UNITAI_TYPES + 1];
		__int64 aiUnitMaxTicks[2][NUM_UNITAI_TYPES + 1];
		// path searches by the unit AI that was running (index NUM_UNITAI_TYPES: unknown type)
		__int64 aiUnitPathTicks[2][NUM_UNITAI_TYPES + 1];
		__int64 aiUnitPathCalls[2][NUM_UNITAI_TYPES + 1];
		__int64 aiUnitPathMaxTicks[2][NUM_UNITAI_TYPES + 1];
		__int64 iNoUnitPathTicks;
		__int64 iNoUnitPathCalls;
		__int64 iNoUnitPathMaxTicks;
		// the unit AI that is running now (-1: none) and the running totals of the path searches (for the slowest-units table)
		int iCurUnitAI;
		int iCurNative;
		__int64 iPathTicksRun;
		__int64 iPathCallsRun;
		// single updateMoves calls
		__int64 aiFreezeCalls[FREEZE_BUCKETS];
		__int64 aiFreezeTicks[FREEZE_BUCKETS];
		// Animated fights with a human player (isCombatVisible): the engine plays the animation while the game waits. A part
		// "overlaps" a fight when a fight was running at its start or end or began / ended inside it. The times of such parts are
		// summed separately so that they can be left out when numbers are compared.
		bool bFightActive;
		__int64 iFightStart;
		__int64 iFightEpoch; // +1 at every begin and end of a fight
		__int64 iFightCount;
		__int64 iFightWallTicks; // wall time from the start to the end of the animated fights
		__int64 aiFightTicks[SLOT_COUNT];
		__int64 aiFightCalls[SLOT_COUNT];
		__int64 aiUnitFightTicks[2][NUM_UNITAI_TYPES + 1];
		__int64 aiUnitFightCalls[2][NUM_UNITAI_TYPES + 1];
		__int64 aiFreezeFightCalls[FREEZE_BUCKETS];
		__int64 aiFreezeFightTicks[FREEZE_BUCKETS];
		// the slowest single unit updates
		struct TopUnit
		{
			__int64 iTicks;
			__int64 iPathTicks;
			__int64 iPathCalls;
			int iUnitAI;
			int iNative;
			int iOwner;
			int iID;
			int iX;
			int iY;
			bool bFight; // overlapped an animated fight with a human
		};
		TopUnit aTopUnits[TOP_UNITS];
		int iNumTopUnits;
		// per player
		__int64 aiPlayerTicks[PS_COUNT][MAX_PLAYERS];
		__int64 aiPlayerCalls[PS_COUNT][MAX_PLAYERS];
		__int64 aiPlayerMaxTicks[PS_COUNT][MAX_PLAYERS];
		bool abPlayerInfo[MAX_PLAYERS];
		char acPlayerType[MAX_PLAYERS];
		int aiPlayerCities[MAX_PLAYERS];
		int aiPlayerUnits[MAX_PLAYERS];
		int aiPlayerUnitAI[MAX_PLAYERS][NUM_UNITAI_TYPES]; // units of the player by unit AI type (human / European players, see noteUnitAI)
		char aszPlayerName[MAX_PLAYERS][40];
		int iMapWidth;
		int iMapHeight;
		// the data of the DLL for the memory line (see noteMemory)
		bool bMemoryInfo;
		int iMemMessages;
		int iMemMessagesNotHuman;
		int iMemEvents;
		int iMemWfTravelKB;
		__int64 aiCounter[CNT_COUNT];
		// identification of the log (see the comment at the top: session, game settings)
		char szSession[48];
		int iLastTurn; // game turn of the previous report, -1: none yet
		unsigned int iLastFingerprint;
		bool bSaveLoaded; // a savegame was loaded since the last report
		bool bSessionWritten;
		bool bGameInfo;
		bool bMultiplayer;
		bool bNetwork;            // a network multiplayer game: the settings that change the course of the game are not read from the file (see forceNetworkDefaults)
		char szGameSpeed[48];
		char szHandicap[48];
		char szWorldSize[48];
		char szClimate[48];
		char szSeaLevel[48];
		int iPathfinderParallel;
		int iPathfinderMinChildren;
		// AI settlement brake (game option GAMEOPTION_AI_CITY_BRAKE), all values are read from WTP_Settings.txt
		int iBrakeFloor;          // smallest soft limit of cities, whatever the map says
		int iBrakePlotsPerCity;   // land plots a colonial power gets per city (map size term)
		int iBrakeHumanPct;       // the soft limit follows this percentage of the biggest human city count
		int iBrakeHumanWeight;    // weight in percent of that human term against the map term
		int iBrakeUnitsPerCity;   // unit load term: units (without settlers) per city that are free of charge
		int iBrakeUnitsPctPerUnit; // for every unit per city above that the limit is cut by this many percent
		int iBrakeUnitsMaxPct;    // the biggest cut of the limit by the unit load term in percent
		int iWarshipVictimEvery;  // ship limit option: in peace a warship searches the coastal cities of the other nations (AI_moveTowardsVictimCity, many path searches) only every N-th turn (1 = every turn); privateers are not held back
		int iWarshipPeaceEvery;   // ship limit option: in peace a warship (not carrying goods) acts only every N-th turn (1 = every turn, 2 = half of the ships per turn)
		int iWarshipViewPct;      // ship limit option: the AI counts its warships at this percentage when it decides to build or buy more (120 = about 17 percent fewer warships, 100 = off)
		int iBrakeStartPct;       // the brake starts to take effect at this percentage of the soft limit and gets stronger with every further city (soft ramp)
		// the next two depend on the difficulty level (index = step from Conquistador + 1, see CvPlayerAI.cpp wtpBrakeStep): 0 = Explorer and easier, 1 = Conquistador,
		// 2 = Governor, 3 = Patriot, 4 = Revolutionary
		int aiBrakeLeaderPct[5];  // an AI may not be bigger than this percentage of the average of the other AIs (plus 2)
		int aiBrakeFalloff[5];    // percentage of the wish for further cities that is kept above the soft limit
		// AI ship limit (game option GAMEOPTION_AI_SHIP_LIMIT): limit = max(floor, base + cities * pct / 100) transport ships; pct depends on the difficulty level
		// (same index as the brake values above: 0 = Explorer and easier, 1 = Conquistador, 2 = Governor, 3 = Patriot, 4 = Revolutionary)
		int iShipBase;            // ships that every colonial AI may have besides the ones per city
		int iShipFloor;           // smallest limit of ships
		int aiShipPct[5];         // transport ships per 100 cities
		// AI bonus brake (game option GAMEOPTION_AI_BONUS_BRAKE): percentage of the difficulty bonus of the AI that it keeps, [group][level] (level index as above)
		int aiBonusKept[5][5]; // groups: units, growth, production, rebel sentiment, sales of the overflow of the warehouses
		int aiPalacePct[5]; // the AI builds a Palace in this percentage of its colonies (at least 3), per level (index as above)
		// AI military limit (same game option, note 37): the army the AI wants against its own expeditionary force and against the strongest human army, per level (index as above)
		int aiMilitaryRefPct[5];   // percent of the own expeditionary force (as the AI compares it when it declares independence)
		int aiMilitaryHumanPct[5]; // percent of the army of the strongest human player
		int iMilitaryStartPct;     // the part of the target wanted at the start of the game (up to 100 at the estimated end turn, 100 once the revolution is prepared)
		int iMilitaryStopPct;      // above the target the wish for military units falls to 0 at this percentage of it
		int iMilitaryWarPct;       // in a war with a European nation both targets are raised to this percentage
		// AI idle colonist brake (game option GAMEOPTION_AI_IDLE_BRAKE, note 41)
		int iIdlePerCity;          // the brake is on while the last workforce plan left more colonists without a job than this number per colony
		int iIdleCrossPct;         // while it is on, the workforce plan counts the crosses at this percentage of their value
		// Shift + load (CvUnit::loadAllYieldsByValue): the goods that are never loaded, as a comma separated list of YIELD_ names (ShiftLoadExclude in WTP_Settings.txt)
		char szShiftLoadExclude[512];
		// the goods that Shift + load takes although the automatic exclusion (livestock, raw materials) or the list above would leave them (ShiftLoadInclude; empty = none)
		char szShiftLoadInclude[512];
		// the diagnosis log of the trade routes of the human player (WTP_TradeRoutes.txt, CvSelectionGroupAI.cpp WtpTrLog): 1 = on, 0 = off
		int iTradeRouteLog;
		// the balance log (WTP_Balance.txt, CvGame.cpp wtpBalanceLog): written every N turns, 0 = off
		int iBalanceLog;
		// the economy log (WTP_Economy.txt, CvPlayerAI.cpp wtpLogEconomy): written every N turns, 0 = off
		int iEconomyLog;
	};

	// the built-in list of the goods that Shift + load leaves on the quay: food, trade goods, building material and military goods (livestock and the raw
	// materials of the professions are left out automatically besides this list, see CvUnit::loadAllYieldsByValue)
	inline const char* shiftLoadExcludeDefault()
	{
		return "YIELD_FOOD,YIELD_TRADE_GOODS,YIELD_CLAY,YIELD_STONE,YIELD_TOOLS,YIELD_HORSES,YIELD_SAILCLOTH,YIELD_HARDWOOD,YIELD_ROPE,YIELD_MUSKETS,YIELD_BLADES,YIELD_CANNONS,YIELD_BLACK_POWDER,YIELD_BAKERY_GOODS";
	}

	// the explained line of the exclusion list (new settings file, or appended to an older one that does not have it yet)
	inline void writeShiftLoadLines(FILE* f, const char* szList, const char* szInclude, bool bWithList)
	{
		if (bWithList)
		{
			fprintf(f, "# --- Shift + load (fill all free cargo slots of a ship): goods that are never loaded ---\n");
			fprintf(f, "# Comma separated list of YIELD_ names (as in the XML of the yields, no spaces). Livestock and the raw materials of the professions are always left out besides this list.\n");
			fprintf(f, "# Take a good out of the list and Shift + load takes it, put a good in and it stays on the quay. A name that does not exist is ignored.\n");
			fprintf(f, "# In a network game the built-in list is used (the load order is a game command and has to give the same result on every machine).\n");
			fprintf(f, "ShiftLoadExclude=%s\n", szList);
		}
		fprintf(f, "# Exceptions: goods that are loaded although they are left out automatically (livestock, raw materials) or are in the list above. Empty = no exception, the rules above apply.\n");
		fprintf(f, "# Example: ShiftLoadInclude=YIELD_HORSES,YIELD_COTTON  (the goods named here are always loaded, whatever the rules above say)\n");
		fprintf(f, "ShiftLoadInclude=%s\n", szInclude);
	}

	// the value of a list line of the settings file (after the "="): without blanks and the line end; false if it does not fit
	inline bool readListValue(const char* szValue, char* szOut, size_t iSize)
	{
		std::string szList;
		for (const char* p = szValue; *p != 0 && *p != '\r' && *p != '\n'; ++p)
		{
			if (*p != ' ' && *p != '\t')
			{
				szList += *p;
			}
		}
		if (szList.size() >= iSize)
		{
			return false;
		}
		strcpy(szOut, szList.c_str());
		return true;
	}

	// WTP: in a network multiplayer game every machine has to calculate the same game. The settings that change the course of the game (the
	// brake of the AI settlements, the parallel path search: the order of the paths found in parallel is not the same on every machine) are
	// therefore not taken from the local file WTP_Settings.txt there, the built-in values are used. The other settings are only about the log.
	struct Data;
	inline void forceNetworkDefaults(Data& kData);

	// the built-in values of the two brake settings per difficulty level (Conquistador is the level the brake was tested on, easier levels are
	// a little stricter, harder levels a little looser)
	inline void setBrakeLevelDefaults(Data& kData)
	{
		static const int aiLeader[5]  = { 105, 115, 125, 135, 145 };
		static const int aiFalloff[5] = {  15,  25,  30,  35,  40 };
		for (int i = 0; i < 5; i++)
		{
			kData.aiBrakeLeaderPct[i] = aiLeader[i];
			kData.aiBrakeFalloff[i] = aiFalloff[i];
		}
	}

	// the built-in values of the ship limit: Conquistador is the first level it is set for (about one transport ship per two cities and two more), easier levels
	// are a little stricter, harder levels a little looser (the same scheme as the brake)
	inline void setShipLevelDefaults(Data& kData)
	{
		static const int aiShipPct[5] = { 40, 50, 60, 70, 80 };
		kData.iShipBase = 2;
		kData.iShipFloor = 3;
		for (int i = 0; i < 5; i++)
		{
			kData.aiShipPct[i] = aiShipPct[i];
		}
	}

	// the explained lines of the ship limit (new settings file, or appended to an older one that does not have them yet)
	inline void writeShipLimitLines(FILE* f, const Data& kData)
	{
		fprintf(f, "# --- AI ship limit: how many transport ships a colonial AI may have ---\n");
		fprintf(f, "# The limit is a game option (Game tab of the options). A colonial AI buys or builds no further transport ship when it has as many as the limit says.\n");
		fprintf(f, "# Limit = max(AiShipFloor, AiShipBase + cities * AiShipPct / 100). Ships that exist already are kept, treasure ships and native trade ships are bought as before.\n");
		fprintf(f, "# Conquistador is the level the limit was set for first. Easier levels use a stricter limit, harder levels a looser one.\n");
		fprintf(f, "AiShipBase=%d\n", kData.iShipBase);
		fprintf(f, "AiShipFloor=%d\n", kData.iShipFloor);
		fprintf(f, "AiShipPct_EasierLevels=%d\n", kData.aiShipPct[0]);
		fprintf(f, "AiShipPct=%d\n", kData.aiShipPct[1]);
		fprintf(f, "AiShipPct_Governor=%d\n", kData.aiShipPct[2]);
		fprintf(f, "AiShipPct_Patriot=%d\n", kData.aiShipPct[3]);
		fprintf(f, "AiShipPct_Revolutionary=%d\n", kData.aiShipPct[4]);
	}

	// the groups of the AI bonus brake: the bonus on the costs of units, on the growth of the cities (and the immigration), on the production costs of the cities
#define WTP_AIBONUS_UNITS 0
#define WTP_AIBONUS_GROWTH 1
#define WTP_AIBONUS_PRODUCTION 2
#define WTP_AIBONUS_REBEL 3 // the extra rebel sentiment of the AI cities (iAIRebelModifier, +30%): bells count more for the AI than for a human player
#define WTP_AIBONUS_OVERFLOW 4 // the price of the goods that overflow a warehouse of an AI city and are sold at once (iAIMinimumStorageLossSellPercentage): the AI gets this part of the price in Europe

	// the built-in values of the growth group (growth and immigration), stricter since note 37 (the AI had two to three times the population of the human player)
	inline int bonusGrowthDefault(int iLevel)
	{
		static const int aiKeptGrowth[5] = { 100, 25, 40, 55, 70 };
		return aiKeptGrowth[std::min(4, std::max(0, iLevel))];
	}

	// the built-in values: the brake starts at Conquistador (easier levels keep the whole bonus, which is small there anyway), harder levels keep a little more of theirs
	inline void setBonusLevelDefaults(Data& kData)
	{
		static const int aiKept[5] = { 100, 50, 60, 70, 80 };
		// the rebel sentiment bonus of the AI is taken away completely at Conquistador and comes back in steps (Governor +6%, Patriot +12%, Revolutionary +18% of the bells)
		static const int aiKeptRebel[5] = { 100, 0, 20, 40, 60 };
		// the sales of the overflow of the warehouses: the AI gets that part of the XML percentage (75 / 90 / 100 / 100 at Conquistador / Governor / Patriot / Revolutionary): about 45 / 58 / 70 / 80 percent
		static const int aiKeptOverflow[5] = { 100, 60, 65, 70, 80 };
		for (int g = 0; g < 5; g++)
		{
			for (int i = 0; i < 5; i++)
			{
				kData.aiBonusKept[g][i] = (g == WTP_AIBONUS_REBEL) ? aiKeptRebel[i] : ((g == WTP_AIBONUS_OVERFLOW) ? aiKeptOverflow[i] : ((g == WTP_AIBONUS_GROWTH) ? bonusGrowthDefault(i) : aiKept[i]));
			}
		}
	}

	// the built-in values of the palace limit of the AI (AiPalacePct): the bells of the palaces drive the rebel sentiment, which gives a bonus on all yields
	inline void setPalaceLevelDefaults(Data& kData)
	{
		static const int aiPalace[5] = { 100, 30, 40, 50, 60 };
		for (int i = 0; i < 5; i++)
		{
			kData.aiPalacePct[i] = aiPalace[i];
		}
	}

	// the key of a palace line: level 0..4 (1 = Conquistador without suffix)
	inline void palaceKey(char* szOut, size_t iSize, int iLevel)
	{
		static const char* const aszLevel[5] = { "_EasierLevels", "", "_Governor", "_Patriot", "_Revolutionary" };
		_snprintf(szOut, iSize - 1, "AiPalacePct%s=", aszLevel[iLevel]);
		szOut[iSize - 1] = 0;
	}

	inline void writePalaceLines(FILE* f, const Data& kData)
	{
		fprintf(f, "# --- AI palace limit (game option 'AI Bonus Brake'): in how many of its colonies a colonial AI builds a Palace ---\n");
		fprintf(f, "# The statesmen in the palaces make most of the liberty bells of the AI; the bells raise its rebel sentiment, which gives a bonus on all yields of a colony (up to +50%%).\n");
		fprintf(f, "# Percent of its colonies per difficulty level (Conquistador without suffix), but at least 3 (the Colonial Congress needs 3 palaces). 100 = no limit. Palaces that exist stay.\n");
		for (int i = 0; i < 5; i++)
		{
			char szKey[64];
			palaceKey(szKey, sizeof(szKey), i);
			fprintf(f, "%s%d\n", szKey, kData.aiPalacePct[i]);
		}
	}

	// the built-in values of the military limit (note 37): Conquistador is the first level with a limit, harder levels let the AI keep a bigger margin
	inline void setMilitaryLevelDefaults(Data& kData)
	{
		static const int aiRef[5]   = { 100, 110, 120, 130, 140 };
		static const int aiHuman[5] = { 100, 110, 115, 120, 130 };
		for (int i = 0; i < 5; i++)
		{
			kData.aiMilitaryRefPct[i] = aiRef[i];
			kData.aiMilitaryHumanPct[i] = aiHuman[i];
		}
		kData.iMilitaryStartPct = 30;
		kData.iMilitaryStopPct = 130;
		kData.iMilitaryWarPct = 150;
	}

	inline void writeMilitaryWarLine(FILE* f, const Data& kData)
	{
		fprintf(f, "# AI military limit: in a war with a European nation both targets are raised to this percentage (100 = no change). The war of independence has no limit.\n");
		fprintf(f, "AiMilitaryWarPct=%d\n", kData.iMilitaryWarPct);
	}

	inline void writeMilitaryLines(FILE* f, const Data& kData)
	{
		static const char* const aszLevel[5] = { "_EasierLevels", "", "_Governor", "_Patriot", "_Revolutionary" };
		fprintf(f, "# --- AI military limit (game option 'AI Bonus Brake'): how big an army a colonial AI wants ---\n");
		fprintf(f, "# Target: its own expeditionary force (the troops the king sends after the declaration of independence; it grows whenever the colony gets stronger than it) times AiMilitaryRefPct,\n");
		fprintf(f, "# measured as the AI does when it decides to declare independence (with its combat bonus against the king), and at least the army of the strongest human player times AiMilitaryHumanPct.\n");
		fprintf(f, "# The AI wants AiMilitaryStartPct percent of the target at the start of the game, rising to 100 at the estimated end turn, and 100 once it prepares its revolution.\n");
		fprintf(f, "# Above the target its wish for military units falls and reaches 0 at AiMilitaryStopPct percent of the target. Defenders for a colony without one and the war of\n");
		fprintf(f, "# independence are not limited, in a war with a European nation the targets are raised (AiMilitaryWarPct). Units that exist stay. RefPct and HumanPct for every difficulty level (Conquistador without suffix).\n");
		fprintf(f, "AiMilitaryStartPct=%d\n", kData.iMilitaryStartPct);
		fprintf(f, "AiMilitaryStopPct=%d\n", kData.iMilitaryStopPct);
		fprintf(f, "AiMilitaryWarPct=%d\n", kData.iMilitaryWarPct);
		for (int i = 0; i < 5; i++)
		{
			fprintf(f, "AiMilitaryRefPct%s=%d\n", aszLevel[i], kData.aiMilitaryRefPct[i]);
		}
		for (int i = 0; i < 5; i++)
		{
			fprintf(f, "AiMilitaryHumanPct%s=%d\n", aszLevel[i], kData.aiMilitaryHumanPct[i]);
		}
	}

	// the key of a bonus line: group 0..2, level 0..4 (4 = Revolutionary, 1 = Conquistador without suffix)
	inline void bonusKey(char* szOut, size_t iSize, int iGroup, int iLevel)
	{
		static const char* const aszGroup[5] = { "Units", "Growth", "Production", "Rebel", "Overflow" };
		static const char* const aszLevel[5] = { "_EasierLevels", "", "_Governor", "_Patriot", "_Revolutionary" };
		_snprintf(szOut, iSize - 1, "AiBonus%sPct%s=", aszGroup[iGroup], aszLevel[iLevel]);
		szOut[iSize - 1] = 0;
	}

	inline void writeBonusLines(FILE* f, const Data& kData)
	{
		fprintf(f, "# --- AI bonus brake: how much of the difficulty bonus the AI keeps ---\n");
		fprintf(f, "# The brake is a game option (Game tab of the options). The AI gets bonuses from the difficulty level (CIV4HandicapInfo.xml): cheaper units and prices in Europe, faster growth of\n");
		fprintf(f, "# the cities and of the immigration, cheaper buildings. Fewer colonists and cities of the AI follow from it. The values are the percentage of that bonus the AI keeps:\n");
		fprintf(f, "# 100 = the bonus of the XML as it is, 50 = half of it, 0 = no bonus. Units: unit costs, prices in Europe / Africa / Port Royal, equipment, upgrades, education.\n");
		fprintf(f, "# Growth: the food a city needs to grow, the immigration threshold and the chance of the free immigrants of the AI. Production: the cost of buildings and the price of hurrying. The bonus per era is reduced in the same way as the group it belongs to.\n");
		fprintf(f, "# Rebel: the AI cities get +30%% on the rebel sentiment that their bells make (the sentiment gives a city bonuses on all its yields). Rebel 100 = that +30%%, 0 = no bonus (as for a human player).\n");
		fprintf(f, "# Overflow: when a warehouse of an AI city is full, the goods that do not fit are sold at once; the AI gets the part of the price in Europe that the XML says (75 at Conquistador, 90 at Governor, 100 from Patriot), a human player only gets that from buildings. Overflow 60 = 60 percent of that part (45 at Conquistador), 100 = as in the XML.\n");
		fprintf(f, "# The brake starts at Conquistador (easier levels keep everything, their bonus is small); harder levels keep a little more of their bigger bonus.\n");
		for (int g = 0; g < 5; g++)
		{
			for (int i = 0; i < 5; i++)
			{
				char szKey[64];
				bonusKey(szKey, sizeof(szKey), g, i);
				fprintf(f, "%s%d\n", szKey, kData.aiBonusKept[g][i]);
			}
		}
	}

	// the explained lines of the brake settings per difficulty level (new settings file, or appended to an older one that does not have them yet)
	// the view of the AI on its own warships (game option AI Ship Limit)
	inline void writeWarshipViewLine(FILE* f, const Data& kData)
	{
		fprintf(f, "# Game option 'AI Ship Limit': the colonial AI counts its warships at this percentage when it decides to build or buy more of them, so it wants fewer: 120 = about 17 percent fewer warships (it stops at the needed number divided by 1.2), 100 = off, up to 300.\n");
		fprintf(f, "AiWarshipViewPct=%d\n", kData.iWarshipViewPct);
		fprintf(f, "# Game option 'AI Ship Limit': in peace (wars with natives count as peace, they have no ships) a warship of the colonial AI that does not carry goods acts only every N-th turn (the ships take turns by unit id), which saves the path searches back to the harbour and around the coast. 1 = every turn, 2 = half of the warships per turn, up to 4.\n");
		fprintf(f, "AiWarshipPeaceEvery=%d\n", kData.iWarshipPeaceEvery);
		fprintf(f, "# Game option 'AI Ship Limit': in peace a warship of the colonial AI searches the coastal cities of the other nations (to sail there; many path searches, in long games a quarter of the turn time) only every N-th turn (the ships take turns by unit id). Privateers (pirate ships) and wars are not held back. 1 = every turn, 4 = a quarter of the ships per turn, up to 8.\n");
		fprintf(f, "AiWarshipVictimEvery=%d\n", kData.iWarshipVictimEvery);
	}

	// the idle colonist brake (game option, note 41), with its explanation
	inline void writeIdleLines(FILE* f, const Data& kData)
	{
		fprintf(f, "# --- Game option 'AI Idle Colonist Brake': a colonial AI with more colonists without a job than AiIdleColonistsPerCity per colony (after its workforce plan) buys no colonists in Europe\n");
		fprintf(f, "# (settlers for a wanted new colony, pioneers and experts for a free job excepted), leaves its idle immigrants on the docks in Europe, counts the crosses at AiIdleCrossesPct percent\n");
		fprintf(f, "# of their value (fewer preachers, so fewer new immigrants) and lets the idle colonists take weak jobs in colonies with food to spare. 1 to 100 colonists per colony, 0 to 100 percent.\n");
		fprintf(f, "AiIdleColonistsPerCity=%d\n", kData.iIdlePerCity);
		fprintf(f, "AiIdleCrossesPct=%d\n", kData.iIdleCrossPct);
	}

	// the switch of the trade route log (WTP_TradeRoutes.txt), with its explanation
	inline void writeTradeRouteLogLine(FILE* f, const Data& kData)
	{
		fprintf(f, "# --- Trade route log WTP_TradeRoutes.txt: every turn, what each automated transport of the human player (Automate Transport and assigned routes R) considered and decided (with the reason why a route was not taken), and which goods pile up in the colonies. 1 = on, 0 = off ---\n");
		fprintf(f, "TradeRouteLog=%d\n", kData.iTradeRouteLog);
	}

	// the switch of the balance log (WTP_Balance.txt), with its explanation
	inline void writeBalanceLogLine(FILE* f, const Data& kData)
	{
		fprintf(f, "# --- Balance log WTP_Balance.txt: every N turns one line per colony and per player (also the AI players) with the citizens, the work, the food, the production, happiness, law, health, goods and gold, tab separated (opens in Excel). N turns, 0 = off ---\n");
		fprintf(f, "BalanceLog=%d\n", kData.iBalanceLog);
	}

	// the switch of the economy log (WTP_Economy.txt), with its explanation
	inline void writeEconomyLogLine(FILE* f, const Data& kData)
	{
		fprintf(f, "# --- Economy log WTP_Economy.txt: every N turns the figures since the last lines for the human player, the AI players and the natives: gold by source, where the colonists come from, projects, effect of the balancing rules, prices and sales in the ports; one figure per line, tab separated (Excel: pivot table). N turns, 0 = off ---\n");
		fprintf(f, "EconomyLog=%d\n", kData.iEconomyLog);
	}

	// the start of the soft ramp of the settlement brake (one value for all levels)
	inline void writeBrakeStartLine(FILE* f, const Data& kData)
	{
		fprintf(f, "# Soft ramp of the settlement brake: it starts to take effect at this percentage of the soft limit (AiBrakeStartPct) and keeps a smaller part of the wish for further cities with every city, from 100%% at the start to the falloff percentage at the limit, and still less above it (down to 10%%, or the falloff if that is lower). 100 = no ramp: only above the limit.\n");
		fprintf(f, "AiBrakeStartPct=%d\n", kData.iBrakeStartPct);
	}

	inline void writeBrakeLevelLines(FILE* f, const Data& kData, bool bWithConquistador)
	{
		fprintf(f, "# --- AI settlement brake: how strict it is on each difficulty level ---\n");
		fprintf(f, "# The brake is a game option (Game tab of the options). Above its soft limit a colonial AI keeps only a part of its wish for further cities.\n");
		fprintf(f, "# Leader cap: the soft limit is this percentage of the average city count of the other AIs (plus 2). Higher = the AI may grow more.\n");
		fprintf(f, "# Falloff: the percentage of the wish for further cities that is kept above the soft limit (0 = hard stop at the limit, 100 = no brake).\n");
		fprintf(f, "# Conquistador is the level the brake was tested on. Easier levels use a stricter brake, harder levels a looser one.\n");
		fprintf(f, "AiBrakeLeaderPct_EasierLevels=%d\n", kData.aiBrakeLeaderPct[0]);
		fprintf(f, "AiBrakeFalloff_EasierLevels=%d\n", kData.aiBrakeFalloff[0]);
		if (bWithConquistador)
		{
			fprintf(f, "AiBrakeLeaderPct=%d\n", kData.aiBrakeLeaderPct[1]);
			fprintf(f, "AiBrakeFalloff=%d\n", kData.aiBrakeFalloff[1]);
		}
		fprintf(f, "AiBrakeLeaderPct_Governor=%d\n", kData.aiBrakeLeaderPct[2]);
		fprintf(f, "AiBrakeFalloff_Governor=%d\n", kData.aiBrakeFalloff[2]);
		fprintf(f, "AiBrakeLeaderPct_Patriot=%d\n", kData.aiBrakeLeaderPct[3]);
		fprintf(f, "AiBrakeFalloff_Patriot=%d\n", kData.aiBrakeFalloff[3]);
		fprintf(f, "AiBrakeLeaderPct_Revolutionary=%d\n", kData.aiBrakeLeaderPct[4]);
		fprintf(f, "AiBrakeFalloff_Revolutionary=%d\n", kData.aiBrakeFalloff[4]);
	}

	inline Data& data()
	{
		static Data kData; // zero initialized
		if (!kData.bInit)
		{
			kData.bInit = true;
			kData.iCurUnitAI = -1;
			kData.iCurNative = 0;
			kData.iLastTurn = -1;
			kData.iPathfinderParallel = 0; // measured: serial is about 25-30% faster in the late game
			kData.iPathfinderMinChildren = 0;
			kData.iBrakeFloor = 10;
			kData.iBrakePlotsPerCity = 50;
			kData.iBrakeHumanPct = 150;
			kData.iBrakeHumanWeight = 35;
			kData.iBrakeUnitsPerCity = 12;
			kData.iBrakeUnitsPctPerUnit = 3;
			kData.iBrakeUnitsMaxPct = 15;
			kData.iBrakeStartPct = 60;
			kData.iWarshipViewPct = 120;
			kData.iWarshipPeaceEvery = 2;
			kData.iWarshipVictimEvery = 4;
			kData.iIdlePerCity = 10;
			kData.iIdleCrossPct = 25;
			setBrakeLevelDefaults(kData);
			setShipLevelDefaults(kData);
			setBonusLevelDefaults(kData);
			setPalaceLevelDefaults(kData);
			setMilitaryLevelDefaults(kData);
			strcpy(kData.szShiftLoadExclude, shiftLoadExcludeDefault());
			kData.szShiftLoadInclude[0] = 0;
			kData.iTradeRouteLog = 1;
			kData.iBalanceLog = 5;
			kData.iEconomyLog = 10;
			LARGE_INTEGER kFreq;
			kFreq.QuadPart = 0;
			QueryPerformanceFrequency(&kFreq);
			kData.iFrequency = (kFreq.QuadPart > 0) ? kFreq.QuadPart : 1;
		}
		return kData;
	}

	inline void forceNetworkDefaults(Data& kData)
	{
		kData.iPathfinderParallel = 0;
		kData.iPathfinderMinChildren = 0;
		kData.iBrakeFloor = 10;
		kData.iBrakePlotsPerCity = 50;
		kData.iBrakeHumanPct = 150;
		kData.iBrakeHumanWeight = 35;
		kData.iBrakeUnitsPerCity = 12;
		kData.iBrakeUnitsPctPerUnit = 3;
		kData.iBrakeUnitsMaxPct = 15;
		kData.iBrakeStartPct = 60;
		kData.iWarshipViewPct = 120;
		kData.iWarshipPeaceEvery = 2;
		kData.iWarshipVictimEvery = 4;
		kData.iIdlePerCity = 10;
		kData.iIdleCrossPct = 25;
		setBrakeLevelDefaults(kData);
		setShipLevelDefaults(kData);
		setBonusLevelDefaults(kData);
		setPalaceLevelDefaults(kData);
		setMilitaryLevelDefaults(kData);
		strcpy(kData.szShiftLoadExclude, shiftLoadExcludeDefault());
		kData.szShiftLoadInclude[0] = 0;
	}

	// called at the start of every CvGame::doTurn: whether this is a network multiplayer game (then the settings above are the built-in ones)
	inline void setNetworkGame(bool bNetwork)
	{
		Data& kData = data();
		kData.bNetwork = bNetwork;
		if (bNetwork)
		{
			forceNetworkDefaults(kData);
		}
	}

	inline __int64 now()
	{
		LARGE_INTEGER kNow;
		kNow.QuadPart = 0;
		QueryPerformanceCounter(&kNow);
		return kNow.QuadPart;
	}

	// settings, used by the path finder (read on the main thread only at turn change, plain ints are fine)
	inline bool pathfinderParallel(size_t iNumChildren)
	{
		const Data& kData = data();
		return kData.iPathfinderParallel != 0 && (int)iNumChildren >= kData.iPathfinderMinChildren;
	}

	// WTP: the number of the game since the start of the program. CvGame::reset counts it up: a new game and every loaded savegame (CvGame::read calls
	// reset). The caches of the AI, of the automated transports and of the logs that outlive a single call (function statics that are kept for a turn or
	// longer) compare it as well as the game turn: without it a savegame that was loaded in the same turn (or another game at the same turn number) used the
	// values of the game before, and a machine that loaded the game decided differently from one that had played on (in a network game: out of sync).
	inline int& gameNumberRef()
	{
		static int iGameNumber = 0;
		return iGameNumber;
	}
	inline int gameNumber()
	{
		return gameNumberRef();
	}
	inline void newGame()
	{
		++gameNumberRef();
	}

#ifdef WTP_TIMING
	inline void addFreeze(__int64 iTicks, bool bFight)
	{
		Data& kData = data();
		const double dMs = 1000.0 * (double)iTicks / (double)kData.iFrequency;
		int iBucket = FREEZE_BUCKETS - 1;
		for (int i = 0; i < FREEZE_BUCKETS - 1; i++)
		{
			if (dMs < (double)g_aiFreezeLimit[i])
			{
				iBucket = i;
				break;
			}
		}
		if (bFight)
		{
			kData.aiFreezeFightCalls[iBucket]++;
			kData.aiFreezeFightTicks[iBucket] += iTicks;
		}
		else
		{
			kData.aiFreezeCalls[iBucket]++;
			kData.aiFreezeTicks[iBucket] += iTicks;
		}
	}

	// the animated fight with a human starts / ends (CvUnit::updateCombat, CvUnit::setCombatUnit)
	inline void fightBegin()
	{
		Data& kData = data();
		if (kData.iMainThread != 0 && kData.iMainThread == GetCurrentThreadId() && !kData.bFightActive)
		{
			kData.bFightActive = true;
			kData.iFightStart = now();
			kData.iFightEpoch++;
		}
	}

	inline void fightEnd()
	{
		Data& kData = data();
		if (kData.bFightActive && kData.iMainThread == GetCurrentThreadId())
		{
			kData.bFightActive = false;
			kData.iFightCount++;
			kData.iFightWallTicks += now() - kData.iFightStart;
			kData.iFightEpoch++;
		}
	}

	// a path search (outermost call) ended: add it to the unit AI that asked for it
	inline void addPathSearch(__int64 iTicks)
	{
		Data& kData = data();
		kData.iPathTicksRun += iTicks;
		kData.iPathCallsRun++;
		if (kData.iCurUnitAI >= 0)
		{
			kData.aiUnitPathTicks[kData.iCurNative][kData.iCurUnitAI] += iTicks;
			kData.aiUnitPathCalls[kData.iCurNative][kData.iCurUnitAI]++;
			if (iTicks > kData.aiUnitPathMaxTicks[kData.iCurNative][kData.iCurUnitAI])
			{
				kData.aiUnitPathMaxTicks[kData.iCurNative][kData.iCurUnitAI] = iTicks;
			}
		}
		else
		{
			kData.iNoUnitPathTicks += iTicks;
			kData.iNoUnitPathCalls++;
			if (iTicks > kData.iNoUnitPathMaxTicks)
			{
				kData.iNoUnitPathMaxTicks = iTicks;
			}
		}
	}

	class Scope
	{
	public:
		explicit Scope(Slot eSlot) : m_eSlot(eSlot), m_iStart(0), m_iPathsAtOpen(0), m_iEpoch(0), m_bFightAtOpen(false), m_bActive(false)
		{
			Data& kData = data();
			if (kData.iMainThread != 0 && kData.iMainThread == GetCurrentThreadId())
			{
				m_bActive = true;
				if (kData.aiDepth[m_eSlot]++ == 0)
				{
					m_iStart = now();
					m_iPathsAtOpen = kData.iPathCallsRun;
					m_iEpoch = kData.iFightEpoch;
					m_bFightAtOpen = kData.bFightActive;
				}
			}
		}
		~Scope()
		{
			if (m_bActive)
			{
				Data& kData = data();
				kData.aiCalls[m_eSlot]++;
				if (--kData.aiDepth[m_eSlot] == 0)
				{
					const __int64 iTicks = now() - m_iStart;
					kData.aiTicks[m_eSlot] += iTicks;
					kData.aiPathSearches[m_eSlot] += kData.iPathCallsRun - m_iPathsAtOpen;
					if (iTicks > kData.aiMaxTicks[m_eSlot])
					{
						kData.aiMaxTicks[m_eSlot] = iTicks;
					}
					const bool bFight = m_bFightAtOpen || kData.bFightActive || kData.iFightEpoch != m_iEpoch;
					if (bFight)
					{
						kData.aiFightTicks[m_eSlot] += iTicks;
						kData.aiFightCalls[m_eSlot]++;
					}
					if (m_eSlot == SLOT_GAME_UPDATEMOVES)
					{
						addFreeze(iTicks, bFight);
					}
					else if (m_eSlot == SLOT_PATH_GENERATE)
					{
						addPathSearch(iTicks);
					}
				}
			}
		}
	private:
		Slot m_eSlot;
		__int64 m_iStart;
		__int64 m_iPathsAtOpen;
		__int64 m_iEpoch;
		bool m_bFightAtOpen;
		bool m_bActive;
	};

	// consecutive parts of one function: next() ends the part that runs and starts the next one, the destructor ends the last one
	// (also on an early return). Use it for slots that are not nested in a Scope of the same slot.
	class Lap
	{
	public:
		explicit Lap(Slot eSlot) : m_eSlot(eSlot), m_iStart(0), m_iPathsAtOpen(0), m_bActive(false)
		{
			open();
		}
		void next(Slot eSlot)
		{
			close();
			m_eSlot = eSlot;
			open();
		}
		~Lap()
		{
			close();
		}
	private:
		void open()
		{
			Data& kData = data();
			if (kData.iMainThread != 0 && kData.iMainThread == GetCurrentThreadId())
			{
				m_bActive = true;
				m_iStart = now();
				m_iPathsAtOpen = kData.iPathCallsRun;
			}
		}
		void close()
		{
			if (m_bActive)
			{
				Data& kData = data();
				const __int64 iTicks = now() - m_iStart;
				kData.aiCalls[m_eSlot]++;
				kData.aiTicks[m_eSlot] += iTicks;
				kData.aiPathSearches[m_eSlot] += kData.iPathCallsRun - m_iPathsAtOpen;
				if (iTicks > kData.aiMaxTicks[m_eSlot])
				{
					kData.aiMaxTicks[m_eSlot] = iTicks;
				}
				m_bActive = false;
			}
		}
		Slot m_eSlot;
		__int64 m_iStart;
		__int64 m_iPathsAtOpen;
		bool m_bActive;
	};

	// one entry per unit AI type (natives separately)
	class UnitScope
	{
	public:
		UnitScope(int iUnitAI, bool bNative, int iOwner, int iID, int iX, int iY)
			: m_iUnitAI(iUnitAI), m_iNative(bNative ? 1 : 0), m_iOwner(iOwner), m_iID(iID), m_iX(iX), m_iY(iY), m_iStart(0),
			m_iPathTicks(0), m_iPathCalls(0), m_iEpoch(0), m_bFightAtOpen(false), m_iPrevAI(-1), m_iPrevNative(0), m_bActive(false)
		{
			Data& kData = data();
			if (kData.iMainThread != 0 && kData.iMainThread == GetCurrentThreadId())
			{
				if (m_iUnitAI < 0 || m_iUnitAI >= NUM_UNITAI_TYPES)
				{
					m_iUnitAI = NUM_UNITAI_TYPES;
				}
				m_bActive = true;
				m_iPrevAI = kData.iCurUnitAI;
				m_iPrevNative = kData.iCurNative;
				kData.iCurUnitAI = m_iUnitAI;
				kData.iCurNative = m_iNative;
				m_iPathTicks = kData.iPathTicksRun;
				m_iPathCalls = kData.iPathCallsRun;
				m_iEpoch = kData.iFightEpoch;
				m_bFightAtOpen = kData.bFightActive;
				m_iStart = now();
			}
		}
		~UnitScope()
		{
			if (m_bActive)
			{
				Data& kData = data();
				const __int64 iTicks = now() - m_iStart;
				kData.aiUnitCalls[m_iNative][m_iUnitAI]++;
				kData.aiUnitTicks[m_iNative][m_iUnitAI] += iTicks;
				if (iTicks > kData.aiUnitMaxTicks[m_iNative][m_iUnitAI])
				{
					kData.aiUnitMaxTicks[m_iNative][m_iUnitAI] = iTicks;
				}
				kData.iCurUnitAI = m_iPrevAI;
				kData.iCurNative = m_iPrevNative;
				const bool bFight = m_bFightAtOpen || kData.bFightActive || kData.iFightEpoch != m_iEpoch;
				if (bFight)
				{
					kData.aiUnitFightTicks[m_iNative][m_iUnitAI] += iTicks;
					kData.aiUnitFightCalls[m_iNative][m_iUnitAI]++;
				}

				// the slowest single updates: keep the TOP_UNITS longest
				int iSlot = -1;
				if (kData.iNumTopUnits < TOP_UNITS)
				{
					iSlot = kData.iNumTopUnits++;
				}
				else
				{
					__int64 iMin = kData.aTopUnits[0].iTicks;
					int iMinIndex = 0;
					for (int i = 1; i < TOP_UNITS; i++)
					{
						if (kData.aTopUnits[i].iTicks < iMin)
						{
							iMin = kData.aTopUnits[i].iTicks;
							iMinIndex = i;
						}
					}
					if (iTicks > iMin)
					{
						iSlot = iMinIndex;
					}
				}
				if (iSlot >= 0)
				{
					Data::TopUnit& kTop = kData.aTopUnits[iSlot];
					kTop.iTicks = iTicks;
					kTop.iPathTicks = kData.iPathTicksRun - m_iPathTicks;
					kTop.iPathCalls = kData.iPathCallsRun - m_iPathCalls;
					kTop.iUnitAI = m_iUnitAI;
					kTop.iNative = m_iNative;
					kTop.iOwner = m_iOwner;
					kTop.iID = m_iID;
					kTop.iX = m_iX;
					kTop.iY = m_iY;
					kTop.bFight = bFight;
				}
			}
		}
	private:
		int m_iUnitAI;
		int m_iNative;
		int m_iOwner;
		int m_iID;
		int m_iX;
		int m_iY;
		__int64 m_iStart;
		__int64 m_iPathTicks;
		__int64 m_iPathCalls;
		__int64 m_iEpoch;
		bool m_bFightAtOpen;
		int m_iPrevAI;
		int m_iPrevNative;
		bool m_bActive;
	};

	// time of one part per player
	class PlayerScope
	{
	public:
		PlayerScope(PlayerSlot eSlot, int iPlayer) : m_eSlot(eSlot), m_iPlayer(iPlayer), m_iStart(0), m_bActive(false)
		{
			Data& kData = data();
			if (kData.iMainThread != 0 && kData.iMainThread == GetCurrentThreadId() && iPlayer >= 0 && iPlayer < MAX_PLAYERS)
			{
				m_bActive = true;
				m_iStart = now();
			}
		}
		~PlayerScope()
		{
			if (m_bActive)
			{
				Data& kData = data();
				const __int64 iTicks = now() - m_iStart;
				kData.aiPlayerCalls[m_eSlot][m_iPlayer]++;
				kData.aiPlayerTicks[m_eSlot][m_iPlayer] += iTicks;
				if (iTicks > kData.aiPlayerMaxTicks[m_eSlot][m_iPlayer])
				{
					kData.aiPlayerMaxTicks[m_eSlot][m_iPlayer] = iTicks;
				}
			}
		}
	private:
		PlayerSlot m_eSlot;
		int m_iPlayer;
		__int64 m_iStart;
		bool m_bActive;
	};

	inline void count(Counter eCounter, __int64 iValue)
	{
		Data& kData = data();
		if (kData.iMainThread != 0 && kData.iMainThread == GetCurrentThreadId())
		{
			kData.aiCounter[eCounter] += iValue;
		}
	}

	// called at the start of the turn change (CvGame::doTurn) for every unit of a human / European / king player, before flush: the table "units by AI type"
	inline void noteUnitAI(int iPlayer, int iUnitAI)
	{
		if (iPlayer >= 0 && iPlayer < MAX_PLAYERS && iUnitAI >= 0 && iUnitAI < NUM_UNITAI_TYPES)
		{
			data().aiPlayerUnitAI[iPlayer][iUnitAI]++;
		}
	}

	// called at the start of the turn change (CvGame::doTurn) for every living player, before flush
	inline void notePlayer(int iPlayer, char cType, int iCities, int iUnits, const char* szName)
	{
		Data& kData = data();
		if (iPlayer >= 0 && iPlayer < MAX_PLAYERS)
		{
			kData.abPlayerInfo[iPlayer] = true;
			kData.acPlayerType[iPlayer] = cType;
			kData.aiPlayerCities[iPlayer] = iCities;
			kData.aiPlayerUnits[iPlayer] = iUnits;
			strncpy(kData.aszPlayerName[iPlayer], (szName != NULL) ? szName : "", sizeof(kData.aszPlayerName[iPlayer]) - 1);
			kData.aszPlayerName[iPlayer][sizeof(kData.aszPlayerName[iPlayer]) - 1] = 0;
		}
	}

	inline void noteMap(int iWidth, int iHeight)
	{
		Data& kData = data();
		kData.iMapWidth = iWidth;
		kData.iMapHeight = iHeight;
	}

	// called at the start of the turn change (CvGame::doTurn), before flush: data of the DLL for the memory line
	inline void noteMemory(int iMessages, int iMessagesNotHuman, int iEvents, int iWfTravelKB)
	{
		Data& kData = data();
		kData.bMemoryInfo = true;
		kData.iMemMessages = iMessages;
		kData.iMemMessagesNotHuman = iMessagesNotHuman;
		kData.iMemEvents = iEvents;
		kData.iMemWfTravelKB = iWfTravelKB;
	}

	inline void copyName(char* szTo, size_t iSize, const char* szFrom)
	{
		strncpy(szTo, (szFrom != NULL) ? szFrom : "", iSize - 1);
		szTo[iSize - 1] = 0;
	}

	// called together with noteMap: the settings of the game (type names from the XML, e.g. GAMESPEED_NORMAL)
	inline void noteGame(const char* szGameSpeed, const char* szHandicap, const char* szWorldSize, const char* szClimate, const char* szSeaLevel, bool bMultiplayer)
	{
		Data& kData = data();
		kData.bGameInfo = true;
		kData.bMultiplayer = bMultiplayer;
		copyName(kData.szGameSpeed, sizeof(kData.szGameSpeed), szGameSpeed);
		copyName(kData.szHandicap, sizeof(kData.szHandicap), szHandicap);
		copyName(kData.szWorldSize, sizeof(kData.szWorldSize), szWorldSize);
		copyName(kData.szClimate, sizeof(kData.szClimate), szClimate);
		copyName(kData.szSeaLevel, sizeof(kData.szSeaLevel), szSeaLevel);
	}
#else
	class Scope
	{
	public:
		explicit Scope(Slot) {}
	};
	class Lap
	{
	public:
		explicit Lap(Slot) {}
		void next(Slot) {}
	};
	class UnitScope
	{
	public:
		UnitScope(int, bool, int, int, int, int) {}
	};
	class PlayerScope
	{
	public:
		PlayerScope(PlayerSlot, int) {}
	};
	inline void count(Counter, __int64) {}
	inline void noteUnitAI(int, int) {}
	inline void notePlayer(int, char, int, int, const char*) {}
	inline void noteMap(int, int) {}
	inline void noteMemory(int, int, int, int) {}
	inline void noteGame(const char*, const char*, const char*, const char*, const char*, bool) {}
	inline void noteSaveLoaded() {}
	inline void fightBegin() {}
	inline void fightEnd() {}
#endif

#ifdef WTP_TIMING
	// clears everything that is collected for the next report (the player info is noted again before every report and cleared by flush)
	inline void resetAccumulators()
	{
		Data& kData = data();
		memset(kData.aiTicks, 0, sizeof(kData.aiTicks));
		memset(kData.aiCalls, 0, sizeof(kData.aiCalls));
		memset(kData.aiMaxTicks, 0, sizeof(kData.aiMaxTicks));
		memset(kData.aiPathSearches, 0, sizeof(kData.aiPathSearches));
		memset(kData.aiUnitTicks, 0, sizeof(kData.aiUnitTicks));
		memset(kData.aiUnitCalls, 0, sizeof(kData.aiUnitCalls));
		memset(kData.aiUnitMaxTicks, 0, sizeof(kData.aiUnitMaxTicks));
		memset(kData.aiUnitPathTicks, 0, sizeof(kData.aiUnitPathTicks));
		memset(kData.aiUnitPathCalls, 0, sizeof(kData.aiUnitPathCalls));
		memset(kData.aiUnitPathMaxTicks, 0, sizeof(kData.aiUnitPathMaxTicks));
		kData.iNoUnitPathTicks = 0;
		kData.iNoUnitPathCalls = 0;
		kData.iNoUnitPathMaxTicks = 0;
		kData.iPathTicksRun = 0;
		kData.iPathCallsRun = 0;
		memset(kData.aiFreezeCalls, 0, sizeof(kData.aiFreezeCalls));
		memset(kData.aiFreezeTicks, 0, sizeof(kData.aiFreezeTicks));
		memset(kData.aiFreezeFightCalls, 0, sizeof(kData.aiFreezeFightCalls));
		memset(kData.aiFreezeFightTicks, 0, sizeof(kData.aiFreezeFightTicks));
		memset(kData.aiFightTicks, 0, sizeof(kData.aiFightTicks));
		memset(kData.aiFightCalls, 0, sizeof(kData.aiFightCalls));
		memset(kData.aiUnitFightTicks, 0, sizeof(kData.aiUnitFightTicks));
		memset(kData.aiUnitFightCalls, 0, sizeof(kData.aiUnitFightCalls));
		kData.iFightCount = 0;
		kData.iFightWallTicks = 0;
		kData.iNumTopUnits = 0;
		memset(kData.aiPlayerTicks, 0, sizeof(kData.aiPlayerTicks));
		memset(kData.aiPlayerCalls, 0, sizeof(kData.aiPlayerCalls));
		memset(kData.aiPlayerMaxTicks, 0, sizeof(kData.aiPlayerMaxTicks));
		memset(kData.aiCounter, 0, sizeof(kData.aiCounter));
	}

	// called when a savegame is read (CvGame::read): what was collected so far belongs to the game that was played before, so it is
	// dropped, and the next report is marked as the first one after a load
	inline void noteSaveLoaded()
	{
		Data& kData = data();
		kData.bSaveLoaded = true;
		kData.bFightActive = false;
		resetAccumulators();
	}

	// ---- installation info for the session line (once per start of the game; plain Win32, no extra libraries) ----

	struct FolderScan
	{
		int iFiles;
		__int64 iBytes;
		unsigned int iHash;
		FILETIME kNewest;
		std::string szNewest;
	};

	inline unsigned int hashText(unsigned int iHash, const std::string& szText)
	{
		for (size_t i = 0; i < szText.size(); i++)
		{
			char c = szText[i];
			if (c >= 'A' && c <= 'Z')
			{
				c = (char)(c - 'A' + 'a');
			}
			if (c == '/')
			{
				c = '\\';
			}
			iHash ^= (unsigned int)(unsigned char)c;
			iHash *= 16777619u;
		}
		return iHash;
	}

	// counts the files of a folder (recursive): number, bytes, a hash of (relative path, size) summed over all files (so the order of the
	// directory does not matter) and the file that was changed last. Compiled python files (.pyc/.pyo) are left out, the game writes them.
	inline void scanFolder(const std::string& szRoot, const std::string& szRel, FolderScan& kScan, int iDepth)
	{
		if (iDepth > 16)
		{
			return;
		}
		WIN32_FIND_DATAA kFind;
		HANDLE hFind = FindFirstFileA((szRoot + szRel + "*").c_str(), &kFind);
		if (hFind == INVALID_HANDLE_VALUE)
		{
			return;
		}
		do
		{
			const std::string szName = kFind.cFileName;
			if (szName == "." || szName == "..")
			{
				continue;
			}
			if (kFind.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY)
			{
				scanFolder(szRoot, szRel + szName + "\\", kScan, iDepth + 1);
				continue;
			}
			if (szName.size() > 4)
			{
				const std::string szEnd = szName.substr(szName.size() - 4);
				if (szEnd == ".pyc" || szEnd == ".pyo" || szEnd == ".PYC")
				{
					continue;
				}
			}
			kScan.iFiles++;
			kScan.iBytes += ((__int64)kFind.nFileSizeHigh << 32) | (__int64)kFind.nFileSizeLow;
			unsigned int iFileHash = hashText(2166136261u, szRel + szName);
			iFileHash ^= (unsigned int)kFind.nFileSizeLow;
			iFileHash *= 16777619u;
			iFileHash ^= (unsigned int)kFind.nFileSizeHigh;
			iFileHash *= 16777619u;
			kScan.iHash += iFileHash;
			if (CompareFileTime(&kFind.ftLastWriteTime, &kScan.kNewest) > 0)
			{
				kScan.kNewest = kFind.ftLastWriteTime;
				kScan.szNewest = szRel + szName;
			}
		} while (FindNextFileA(hFind, &kFind));
		FindClose(hFind);
	}

	inline std::string fileTimeText(const FILETIME& kTime)
	{
		char szText[40];
		szText[0] = 0;
		FILETIME kLocal;
		SYSTEMTIME kSystemTime;
		if (FileTimeToLocalFileTime(&kTime, &kLocal) && FileTimeToSystemTime(&kLocal, &kSystemTime))
		{
			_snprintf(szText, sizeof(szText) - 1, "%04d-%02d-%02d %02d:%02d:%02d", (int)kSystemTime.wYear, (int)kSystemTime.wMonth,
				(int)kSystemTime.wDay, (int)kSystemTime.wHour, (int)kSystemTime.wMinute, (int)kSystemTime.wSecond);
			szText[sizeof(szText) - 1] = 0;
		}
		return szText;
	}

	// size and last write time of a file, "missing" when it is not there
	inline std::string fileInfoText(const std::string& szFile)
	{
		WIN32_FILE_ATTRIBUTE_DATA kData;
		memset(&kData, 0, sizeof(kData));
		if (!GetFileAttributesExA(szFile.c_str(), GetFileExInfoStandard, &kData))
		{
			return "missing";
		}
		char szText[128];
		_snprintf(szText, sizeof(szText) - 1, "%lu bytes, modified %s", (unsigned long)kData.nFileSizeLow, fileTimeText(kData.ftLastWriteTime).c_str());
		szText[sizeof(szText) - 1] = 0;
		return szText;
	}

	// file version of an exe / dll (the game version of Colonization.exe), read with version.dll loaded on demand
	inline std::string fileVersionText(const char* szFile)
	{
		struct FixedInfo
		{
			DWORD dwSignature;
			DWORD dwStrucVersion;
			DWORD dwFileVersionMS;
			DWORD dwFileVersionLS;
			DWORD dwProductVersionMS;
			DWORD dwProductVersionLS;
		};
		typedef DWORD (WINAPI *SizeFn)(const char*, DWORD*);
		typedef BOOL (WINAPI *InfoFn)(const char*, DWORD, DWORD, void*);
		typedef BOOL (WINAPI *QueryFn)(const void*, const char*, void**, unsigned int*);

		std::string szResult = "unknown";
		HMODULE hVersion = LoadLibraryA("version.dll");
		if (hVersion == NULL)
		{
			return szResult;
		}
		SizeFn pSize = (SizeFn)GetProcAddress(hVersion, "GetFileVersionInfoSizeA");
		InfoFn pInfo = (InfoFn)GetProcAddress(hVersion, "GetFileVersionInfoA");
		QueryFn pQuery = (QueryFn)GetProcAddress(hVersion, "VerQueryValueA");
		if (pSize != NULL && pInfo != NULL && pQuery != NULL)
		{
			DWORD iHandle = 0;
			const DWORD iSize = pSize(szFile, &iHandle);
			if (iSize > 0 && iSize < 1000000)
			{
				std::vector<char> aBuffer(iSize);
				if (pInfo(szFile, 0, iSize, &aBuffer[0]))
				{
					void* pValue = NULL;
					unsigned int iLength = 0;
					if (pQuery(&aBuffer[0], "\\", &pValue, &iLength) && pValue != NULL && iLength >= sizeof(FixedInfo))
					{
						const FixedInfo* pFixed = (const FixedInfo*)pValue;
						char szText[96];
						_snprintf(szText, sizeof(szText) - 1, "%u.%u.%u.%u (product %u.%u.%u.%u)",
							(unsigned int)(pFixed->dwFileVersionMS >> 16), (unsigned int)(pFixed->dwFileVersionMS & 0xFFFF),
							(unsigned int)(pFixed->dwFileVersionLS >> 16), (unsigned int)(pFixed->dwFileVersionLS & 0xFFFF),
							(unsigned int)(pFixed->dwProductVersionMS >> 16), (unsigned int)(pFixed->dwProductVersionMS & 0xFFFF),
							(unsigned int)(pFixed->dwProductVersionLS >> 16), (unsigned int)(pFixed->dwProductVersionLS & 0xFFFF));
						szText[sizeof(szText) - 1] = 0;
						szResult = szText;
					}
				}
			}
		}
		FreeLibrary(hVersion);
		return szResult;
	}

	// the first line "Version ..." of changelog.txt of the mod folder (the release version of the mod)
	inline std::string changelogVersion(const std::string& szBase)
	{
		std::string szVersion = "unknown";
		FILE* f = fopen((szBase + "changelog.txt").c_str(), "r");
		if (f != NULL)
		{
			char szLine[256];
			while (fgets(szLine, sizeof(szLine), f) != NULL)
			{
				if (strncmp(szLine, "Version ", 8) == 0)
				{
					szVersion = szLine + 8;
					while (!szVersion.empty() && (szVersion[szVersion.size() - 1] == '\n' || szVersion[szVersion.size() - 1] == '\r' || szVersion[szVersion.size() - 1] == ' '))
					{
						szVersion.erase(szVersion.size() - 1);
					}
					break;
				}
			}
			fclose(f);
		}
		return szVersion;
	}

	// the lines "install:" and "files:" after the session line: game version, mod folder, mod release version, DLL, and the
	// files of the mod (to see whether the player changed anything: same revision + untouched install = same numbers)
	inline void writeInstallInfo(FILE* f, const std::string& szBase)
	{
		char szExe[MAX_PATH + 1];
		szExe[0] = 0;
		GetModuleFileNameA(NULL, szExe, MAX_PATH);
		szExe[MAX_PATH] = 0;
		const char* szExeName = strrchr(szExe, '\\');
		szExeName = (szExeName != NULL) ? szExeName + 1 : szExe;

		std::string szFolder = szBase;
		while (!szFolder.empty() && (szFolder[szFolder.size() - 1] == '\\' || szFolder[szFolder.size() - 1] == '/'))
		{
			szFolder.erase(szFolder.size() - 1);
		}
		const size_t iSlash = szFolder.find_last_of("\\/");
		const std::string szFolderName = (iSlash == std::string::npos) ? szFolder : szFolder.substr(iSlash + 1);

		fprintf(f, "install: game=%s version=%s, %s | mod folder=%s | mod release version (changelog.txt)=%s | mod DLL: %s\n",
			szExeName, fileVersionText(szExe).c_str(), fileInfoText(szExe).c_str(), szFolderName.c_str(),
			changelogVersion(szBase).c_str(), fileInfoText(szBase + "Assets\\CvGameCoreDLL.dll").c_str());

		static const char* const aszFolders[] = { "Assets\\XML\\", "Assets\\Python\\", "Assets\\Art\\", "PrivateMaps\\" };
		for (int i = 0; i < 4; i++)
		{
			FolderScan kScan;
			kScan.iFiles = 0;
			kScan.iBytes = 0;
			kScan.iHash = 0;
			kScan.kNewest.dwLowDateTime = 0;
			kScan.kNewest.dwHighDateTime = 0;
			scanFolder(szBase, aszFolders[i], kScan, 0);
			if (kScan.iFiles == 0)
			{
				fprintf(f, "files: %s none\n", aszFolders[i]);
				continue;
			}
			fprintf(f, "files: %s %d files, %I64d bytes, hash %08x, last change %s (%s)\n", aszFolders[i], kScan.iFiles, kScan.iBytes,
				kScan.iHash, fileTimeText(kScan.kNewest).c_str(), kScan.szNewest.c_str());
		}
	}
#endif

	inline void readSettings(const char* szFile)
	{
		Data& kData = data();
		FILE* f = fopen(szFile, "r");
		if (f == NULL)
		{
			// create the file with defaults so it can be found and edited
			f = fopen(szFile, "w");
			if (f != NULL)
			{
				fprintf(f, "PathfinderParallel=%d\n", kData.iPathfinderParallel);
				fprintf(f, "PathfinderMinChildren=%d\n", kData.iPathfinderMinChildren);
				fprintf(f, "AiBrakeFloor=%d\n", kData.iBrakeFloor);
				fprintf(f, "AiBrakePlotsPerCity=%d\n", kData.iBrakePlotsPerCity);
				fprintf(f, "AiBrakeHumanPct=%d\n", kData.iBrakeHumanPct);
				fprintf(f, "AiBrakeHumanWeight=%d\n", kData.iBrakeHumanWeight);
				fprintf(f, "AiBrakeUnitsPerCity=%d\n", kData.iBrakeUnitsPerCity);
				fprintf(f, "AiBrakeUnitsPctPerUnit=%d\n", kData.iBrakeUnitsPctPerUnit);
				fprintf(f, "AiBrakeUnitsMaxPct=%d\n", kData.iBrakeUnitsMaxPct);
				writeBrakeStartLine(f, kData);
				writeWarshipViewLine(f, kData);
				// (the leader cap and falloff lines of Conquistador and the other levels, with explanations)
				writeBrakeLevelLines(f, kData, true);
				fprintf(f, "\n");
				writeShipLimitLines(f, kData);
				fprintf(f, "\n");
				writeBonusLines(f, kData);
				fprintf(f, "\n");
				writePalaceLines(f, kData);
				fprintf(f, "\n");
				writeMilitaryLines(f, kData);
				fprintf(f, "\n");
				writeIdleLines(f, kData);
				fprintf(f, "\n");
				writeShiftLoadLines(f, kData.szShiftLoadExclude, kData.szShiftLoadInclude, true);
				fprintf(f, "\n");
				writeTradeRouteLogLine(f, kData);
				fprintf(f, "\n");
				writeBalanceLogLine(f, kData);
				fprintf(f, "\n");
				writeEconomyLogLine(f, kData);
				fclose(f);
			}
			return;
		}
		char szLine[1024];
		bool bFoundShiftLoad = false; // the file has the exclusion list of Shift + load
		bool bFoundShiftInclude = false; // ... and the list of exceptions
		bool bFoundLevels = false; // the file has the brake values per difficulty level
		bool bFoundShips = false; // the file has the ship limit values
		bool bFoundBonus = false; // the file has the AI bonus brake values
		bool bFoundPalace = false;
		bool bFoundStart = false; // the file has the start of the soft ramp of the brake
		bool bFoundWarshipView = false; // the file has the view of the AI on its warships
		bool bFoundWarshipPeace = false; // ... and how often a warship acts in peace
		bool bFoundWarshipVictim = false; // ... and how often it searches target cities in peace
		bool bFoundTradeRouteLog = false; // the file has the switch of the trade route log
		bool bFoundBalanceLog = false; // the file has the interval of the balance log
		bool bFoundEconomyLog = false; // ... and of the economy log
		bool bFoundMilitary = false; // the file has the military limit (note 37)
		bool bFoundMilitaryWar = false; // ... and the raise of its targets in a war
		bool bFoundIdle = false; // ... the idle colonist brake (note 41)
		while (fgets(szLine, sizeof(szLine), f) != NULL)
		{
			int iValue = 0;
			if (strncmp(szLine, "ShiftLoadExclude=", 17) == 0)
			{
				bFoundShiftLoad = true;
				readListValue(szLine + 17, kData.szShiftLoadExclude, sizeof(kData.szShiftLoadExclude));
			}
			else if (strncmp(szLine, "ShiftLoadInclude=", 17) == 0)
			{
				bFoundShiftInclude = true;
				readListValue(szLine + 17, kData.szShiftLoadInclude, sizeof(kData.szShiftLoadInclude));
			}
			else if (sscanf(szLine, "TradeRouteLog=%d", &iValue) == 1)
			{
				bFoundTradeRouteLog = true;
				kData.iTradeRouteLog = (iValue != 0) ? 1 : 0;
			}
			else if (sscanf(szLine, "BalanceLog=%d", &iValue) == 1)
			{
				bFoundBalanceLog = true;
				kData.iBalanceLog = std::max(0, std::min(1000, iValue));
			}
			else if (sscanf(szLine, "EconomyLog=%d", &iValue) == 1)
			{
				bFoundEconomyLog = true;
				kData.iEconomyLog = std::max(0, std::min(1000, iValue));
			}
			else if (sscanf(szLine, "PathfinderParallel=%d", &iValue) == 1)
			{
				kData.iPathfinderParallel = iValue;
			}
			else if (sscanf(szLine, "PathfinderMinChildren=%d", &iValue) == 1)
			{
				kData.iPathfinderMinChildren = iValue;
			}
			else if (sscanf(szLine, "AiBrakeFloor=%d", &iValue) == 1)
			{
				kData.iBrakeFloor = std::max(1, iValue);
			}
			else if (sscanf(szLine, "AiBrakePlotsPerCity=%d", &iValue) == 1)
			{
				kData.iBrakePlotsPerCity = std::max(5, iValue);
			}
			else if (sscanf(szLine, "AiBrakeHumanPct=%d", &iValue) == 1)
			{
				kData.iBrakeHumanPct = std::max(0, iValue);
			}
			else if (sscanf(szLine, "AiBrakeHumanWeight=%d", &iValue) == 1)
			{
				kData.iBrakeHumanWeight = std::min(100, std::max(0, iValue));
			}
			else if (sscanf(szLine, "AiBrakeUnitsPerCity=%d", &iValue) == 1)
			{
				kData.iBrakeUnitsPerCity = std::max(1, iValue);
			}
			else if (sscanf(szLine, "AiBrakeUnitsPctPerUnit=%d", &iValue) == 1)
			{
				kData.iBrakeUnitsPctPerUnit = std::min(100, std::max(0, iValue));
			}
			else if (sscanf(szLine, "AiWarshipVictimEvery=%d", &iValue) == 1)
			{
				bFoundWarshipVictim = true;
				kData.iWarshipVictimEvery = std::min(8, std::max(1, iValue));
			}
			else if (sscanf(szLine, "AiWarshipPeaceEvery=%d", &iValue) == 1)
			{
				bFoundWarshipPeace = true;
				kData.iWarshipPeaceEvery = std::min(4, std::max(1, iValue));
			}
			else if (sscanf(szLine, "AiIdleColonistsPerCity=%d", &iValue) == 1)
			{
				bFoundIdle = true;
				kData.iIdlePerCity = std::min(100, std::max(1, iValue));
			}
			else if (sscanf(szLine, "AiIdleCrossesPct=%d", &iValue) == 1)
			{
				kData.iIdleCrossPct = std::min(100, std::max(0, iValue));
			}
			else if (sscanf(szLine, "AiWarshipViewPct=%d", &iValue) == 1)
			{
				bFoundWarshipView = true;
				kData.iWarshipViewPct = std::min(300, std::max(100, iValue));
			}
			else if (sscanf(szLine, "AiBrakeStartPct=%d", &iValue) == 1)
			{
				bFoundStart = true;
				kData.iBrakeStartPct = std::min(100, std::max(0, iValue));
			}
			else if (sscanf(szLine, "AiBrakeUnitsMaxPct=%d", &iValue) == 1)
			{
				kData.iBrakeUnitsMaxPct = std::min(90, std::max(0, iValue));
			}
			else if (sscanf(szLine, "AiBrakeLeaderPct_EasierLevels=%d", &iValue) == 1)
			{
				kData.aiBrakeLeaderPct[0] = std::max(100, iValue);
				bFoundLevels = true;
			}
			else if (sscanf(szLine, "AiBrakeFalloff_EasierLevels=%d", &iValue) == 1)
			{
				kData.aiBrakeFalloff[0] = std::min(100, std::max(0, iValue));
			}
			else if (sscanf(szLine, "AiBrakeLeaderPct=%d", &iValue) == 1)
			{
				kData.aiBrakeLeaderPct[1] = std::max(100, iValue); // Conquistador
			}
			else if (sscanf(szLine, "AiBrakeFalloff=%d", &iValue) == 1)
			{
				kData.aiBrakeFalloff[1] = std::min(100, std::max(0, iValue)); // Conquistador
			}
			else if (sscanf(szLine, "AiBrakeLeaderPct_Governor=%d", &iValue) == 1)
			{
				kData.aiBrakeLeaderPct[2] = std::max(100, iValue);
			}
			else if (sscanf(szLine, "AiBrakeFalloff_Governor=%d", &iValue) == 1)
			{
				kData.aiBrakeFalloff[2] = std::min(100, std::max(0, iValue));
			}
			else if (sscanf(szLine, "AiBrakeLeaderPct_Patriot=%d", &iValue) == 1)
			{
				kData.aiBrakeLeaderPct[3] = std::max(100, iValue);
			}
			else if (sscanf(szLine, "AiBrakeFalloff_Patriot=%d", &iValue) == 1)
			{
				kData.aiBrakeFalloff[3] = std::min(100, std::max(0, iValue));
			}
			else if (sscanf(szLine, "AiBrakeLeaderPct_Revolutionary=%d", &iValue) == 1)
			{
				kData.aiBrakeLeaderPct[4] = std::max(100, iValue);
			}
			else if (strncmp(szLine, "AiMilitary", 10) == 0)
			{
				static const char* const aszLevel[5] = { "_EasierLevels", "", "_Governor", "_Patriot", "_Revolutionary" };
				if (sscanf(szLine, "AiMilitaryStartPct=%d", &iValue) == 1)
				{
					kData.iMilitaryStartPct = std::min(100, std::max(0, iValue));
					bFoundMilitary = true;
				}
				else if (sscanf(szLine, "AiMilitaryStopPct=%d", &iValue) == 1)
				{
					kData.iMilitaryStopPct = std::min(1000, std::max(101, iValue));
				}
				else if (sscanf(szLine, "AiMilitaryWarPct=%d", &iValue) == 1)
				{
					kData.iMilitaryWarPct = std::min(1000, std::max(100, iValue));
					bFoundMilitaryWar = true;
				}
				for (int i = 0; i < 5; i++)
				{
					char szKey[64];
					_snprintf(szKey, sizeof(szKey) - 1, "AiMilitaryRefPct%s=", aszLevel[i]);
					szKey[sizeof(szKey) - 1] = 0;
					if (strncmp(szLine, szKey, strlen(szKey)) == 0 && sscanf(szLine + strlen(szKey), "%d", &iValue) == 1)
					{
						kData.aiMilitaryRefPct[i] = std::min(1000, std::max(10, iValue));
					}
					_snprintf(szKey, sizeof(szKey) - 1, "AiMilitaryHumanPct%s=", aszLevel[i]);
					szKey[sizeof(szKey) - 1] = 0;
					if (strncmp(szLine, szKey, strlen(szKey)) == 0 && sscanf(szLine + strlen(szKey), "%d", &iValue) == 1)
					{
						kData.aiMilitaryHumanPct[i] = std::min(1000, std::max(0, iValue));
					}
				}
			}
			else if (strncmp(szLine, "AiPalacePct", 11) == 0)
			{
				for (int i = 0; i < 5; i++)
				{
					char szKey[64];
					palaceKey(szKey, sizeof(szKey), i);
					if (strncmp(szLine, szKey, strlen(szKey)) == 0 && sscanf(szLine + strlen(szKey), "%d", &iValue) == 1)
					{
						kData.aiPalacePct[i] = std::min(100, std::max(0, iValue));
						bFoundPalace = true;
					}
				}
			}
			else if (strncmp(szLine, "AiBonus", 7) == 0)
			{
				for (int g = 0; g < 5; g++)
				{
					for (int i = 0; i < 5; i++)
					{
						char szKey[64];
						bonusKey(szKey, sizeof(szKey), g, i);
						if (strncmp(szLine, szKey, strlen(szKey)) == 0 && sscanf(szLine + strlen(szKey), "%d", &iValue) == 1)
						{
							kData.aiBonusKept[g][i] = std::min(100, std::max(0, iValue));
							bFoundBonus = true;
						}
					}
				}
			}
			else if (sscanf(szLine, "AiShipBase=%d", &iValue) == 1)
			{
				kData.iShipBase = std::min(100, std::max(0, iValue));
				bFoundShips = true;
			}
			else if (sscanf(szLine, "AiShipFloor=%d", &iValue) == 1)
			{
				kData.iShipFloor = std::min(100, std::max(1, iValue));
			}
			else if (sscanf(szLine, "AiShipPct_EasierLevels=%d", &iValue) == 1)
			{
				kData.aiShipPct[0] = std::min(1000, std::max(0, iValue));
			}
			else if (sscanf(szLine, "AiShipPct=%d", &iValue) == 1)
			{
				kData.aiShipPct[1] = std::min(1000, std::max(0, iValue)); // Conquistador
			}
			else if (sscanf(szLine, "AiShipPct_Governor=%d", &iValue) == 1)
			{
				kData.aiShipPct[2] = std::min(1000, std::max(0, iValue));
			}
			else if (sscanf(szLine, "AiShipPct_Patriot=%d", &iValue) == 1)
			{
				kData.aiShipPct[3] = std::min(1000, std::max(0, iValue));
			}
			else if (sscanf(szLine, "AiShipPct_Revolutionary=%d", &iValue) == 1)
			{
				kData.aiShipPct[4] = std::min(1000, std::max(0, iValue));
			}
			else if (sscanf(szLine, "AiBrakeFalloff_Revolutionary=%d", &iValue) == 1)
			{
				kData.aiBrakeFalloff[4] = std::min(100, std::max(0, iValue));
			}
		}
		fclose(f);
		if (!bFoundShiftLoad || !bFoundShiftInclude)
		{
			// an older settings file without the exclusion list or the exceptions: the lines are appended (the list that exists is kept as it is)
			f = fopen(szFile, "a");
			if (f != NULL)
			{
				fprintf(f, "\n");
				writeShiftLoadLines(f, kData.szShiftLoadExclude, kData.szShiftLoadInclude, !bFoundShiftLoad);
				fclose(f);
			}
		}
		if (!bFoundLevels)
		{
			// an older settings file without the values per difficulty level: they are appended (the Conquistador values stay where they are)
			f = fopen(szFile, "a");
			if (f != NULL)
			{
				fprintf(f, "\n");
				writeBrakeLevelLines(f, kData, false);
				fclose(f);
			}
		}
		if (!bFoundBalanceLog)
		{
			// an older settings file without the interval of the balance log: the line is appended
			f = fopen(szFile, "a");
			if (f != NULL)
			{
				fprintf(f, "\n");
				writeBalanceLogLine(f, kData);
				fclose(f);
			}
		}
		if (!bFoundEconomyLog)
		{
			// an older settings file without the interval of the economy log: the line is appended
			f = fopen(szFile, "a");
			if (f != NULL)
			{
				fprintf(f, "\n");
				writeEconomyLogLine(f, kData);
				fclose(f);
			}
		}
		if (!bFoundTradeRouteLog)
		{
			// an older settings file without the switch of the trade route log: the line is appended
			f = fopen(szFile, "a");
			if (f != NULL)
			{
				fprintf(f, "\n");
				writeTradeRouteLogLine(f, kData);
				fclose(f);
			}
		}
		if (!bFoundWarshipVictim)
		{
			// an older settings file without the rhythm of the target city search of the warships: the line is appended
			f = fopen(szFile, "a");
			if (f != NULL)
			{
				fprintf(f, "\n");
				fprintf(f, "# Game option 'AI Ship Limit': in peace a warship of the colonial AI searches the coastal cities of the other nations only every N-th turn (the ships take turns by unit id). Privateers and wars are not held back. 1 = every turn, 4 = a quarter of the ships per turn, up to 8.\n");
				fprintf(f, "AiWarshipVictimEvery=%d\n", kData.iWarshipVictimEvery);
				fclose(f);
			}
		}
		if (!bFoundWarshipPeace)
		{
			// an older settings file without the peace rhythm of the warships: the line is appended
			f = fopen(szFile, "a");
			if (f != NULL)
			{
				fprintf(f, "\n");
				fprintf(f, "# Game option 'AI Ship Limit': in peace (wars with natives count as peace) a warship of the colonial AI that does not carry goods acts only every N-th turn (the ships take turns by unit id). 1 = every turn, 2 = half of the warships per turn, up to 4.\n");
				fprintf(f, "AiWarshipPeaceEvery=%d\n", kData.iWarshipPeaceEvery);
				fclose(f);
			}
		}
		if (!bFoundWarshipView)
		{
			// an older settings file without the view on the warships: the line is appended
			f = fopen(szFile, "a");
			if (f != NULL)
			{
				fprintf(f, "\n");
				writeWarshipViewLine(f, kData);
				fclose(f);
			}
		}
		if (!bFoundStart)
		{
			// an older settings file without the start of the soft ramp: the line is appended
			f = fopen(szFile, "a");
			if (f != NULL)
			{
				fprintf(f, "\n");
				writeBrakeStartLine(f, kData);
				fclose(f);
			}
		}
		if (!bFoundIdle)
		{
			// an older settings file without the idle colonist brake: the lines are appended
			f = fopen(szFile, "a");
			if (f != NULL)
			{
				fprintf(f, "\n");
				writeIdleLines(f, kData);
				fclose(f);
			}
		}
		if (bFoundMilitary && !bFoundMilitaryWar)
		{
			// a settings file with the first version of the military limit (without the raise in a war): the line is appended
			f = fopen(szFile, "a");
			if (f != NULL)
			{
				fprintf(f, "\n");
				writeMilitaryWarLine(f, kData);
				fclose(f);
			}
		}
		if (!bFoundMilitary)
		{
			// an older settings file without the military limit (note 37): the lines are appended; if it still has the old growth values of the bonus
			// brake (50 / 60 / 70 / 80 from Conquistador up), the new stricter ones are appended too (a later line wins)
			f = fopen(szFile, "a");
			if (f != NULL)
			{
				fprintf(f, "\n");
				writeMilitaryLines(f, kData);
				static const int aiOldGrowth[5] = { 100, 50, 60, 70, 80 };
				bool bOldGrowth = bFoundBonus;
				for (int i = 0; i < 5; i++)
				{
					bOldGrowth = bOldGrowth && kData.aiBonusKept[WTP_AIBONUS_GROWTH][i] == aiOldGrowth[i];
				}
				if (bOldGrowth)
				{
					fprintf(f, "# New growth values of the AI bonus brake (stricter; growth now also covers the immigration of the AI). They replace the AiBonusGrowthPct lines above.\n");
					for (int i = 0; i < 5; i++)
					{
						char szKey[64];
						bonusKey(szKey, sizeof(szKey), WTP_AIBONUS_GROWTH, i);
						kData.aiBonusKept[WTP_AIBONUS_GROWTH][i] = bonusGrowthDefault(i);
						fprintf(f, "%s%d\n", szKey, kData.aiBonusKept[WTP_AIBONUS_GROWTH][i]);
					}
				}
				fclose(f);
			}
		}
		if (!bFoundBonus)
		{
			// an older settings file without the AI bonus brake: the lines are appended
			f = fopen(szFile, "a");
			if (f != NULL)
			{
				fprintf(f, "\n");
				writeBonusLines(f, kData);
				fclose(f);
			}
		}
		if (!bFoundPalace)
		{
			// an older settings file without the palace limit of the AI: the lines are appended
			f = fopen(szFile, "a");
			if (f != NULL)
			{
				fprintf(f, "\n");
				writePalaceLines(f, kData);
				fclose(f);
			}
		}
		if (!bFoundShips)
		{
			// an older settings file without the ship limit: the lines are appended
			f = fopen(szFile, "a");
			if (f != NULL)
			{
				fprintf(f, "\n");
				writeShipLimitLines(f, kData);
				fclose(f);
			}
		}
		if (kData.bNetwork)
		{
			forceNetworkDefaults(kData);
		}
	}

	// Call at the start of CvGame::doTurn (main thread): writes the report for everything since the last call, resets, reloads settings.
	inline void flush(int iGameTurn)
	{
		Data& kData = data();
		std::string szBase = gDLL->getModName();

		readSettings((szBase + "WTP_Settings.txt").c_str());

#ifdef WTP_TIMING
		const bool bFirst = (kData.iMainThread == 0);
		kData.iMainThread = GetCurrentThreadId();
		if (bFirst)
		{
			// one id per start of the game (process): lets blocks from several logs / sessions be told apart
			_snprintf(kData.szSession, sizeof(kData.szSession) - 1, "%lx-%lx", (unsigned long)time(NULL), (unsigned long)GetCurrentProcessId());
			kData.szSession[sizeof(kData.szSession) - 1] = 0;
			kData.bSaveLoaded = false;
			// The first turn change of a started game is not measured (nothing came before it, and the first turn after the start of the game
			// takes longer anyway). Only a note, so that nobody wonders why no block follows after the first turn.
			FILE* const pNote = fopen(wtpLogPath("WTP_Timing.txt").c_str(), "a");
			if (pNote != NULL)
			{
				fprintf(pNote, "# game started | session=%s | version=%s | the turn change at game turn %d is not measured (first turn change after the start of the game); the blocks follow from the next turn change on\n",
					kData.szSession, (szGitVersion != NULL) ? szGitVersion : "?", iGameTurn);
				fclose(pNote);
			}
			return;
		}

		char szTime[32];
		{
			time_t kTime = time(NULL);
			const struct tm* pTime = localtime(&kTime);
			szTime[0] = 0;
			if (pTime != NULL)
			{
				strftime(szTime, sizeof(szTime), "%Y-%m-%d %H:%M:%S", pTime);
			}
		}

		bool bAny = false;
		for (int i = 0; i < SLOT_COUNT; i++)
		{
			bAny = bAny || kData.aiCalls[i] > 0;
		}
		if (bAny)
		{
			FILE* f = fopen(wtpLogPath("WTP_Timing.txt").c_str(), "a");
			if (f != NULL)
			{
				const double dMs = 1000.0 / (double)kData.iFrequency;
				if (!kData.bSessionWritten)
				{
					// once per start of the game: build and machine
					kData.bSessionWritten = true;
					SYSTEM_INFO kSystem;
					memset(&kSystem, 0, sizeof(kSystem));
					GetSystemInfo(&kSystem);
					std::string szBuild;
#ifdef FINAL_RELEASE
					szBuild += " FINAL_RELEASE";
#endif
#ifdef NDEBUG
					szBuild += " NDEBUG";
#endif
#ifdef FASSERT_ENABLE
					szBuild += " FASSERT_ENABLE";
#endif
#ifdef HARDCODE_XML_VALUES
					szBuild += " HARDCODE_XML_VALUES";
#endif
#ifdef PROFILING_ENABLED
					szBuild += " PROFILING_ENABLED";
#endif
					fprintf(f, "##### WTP timing session | session=%s | started=%s | version=%s | built=%s %s | build flags:%s | logical cpus=%lu | timing format=2 #####\n",
						kData.szSession, szTime, (szGitVersion != NULL) ? szGitVersion : "?", __DATE__, __TIME__,
						szBuild.empty() ? " (none)" : szBuild.c_str(), (unsigned long)kSystem.dwNumberOfProcessors);
					writeInstallInfo(f, szBase);
				}
				// Is this block comparable with the previous one? The turn number is the game's own (CvGame::getGameTurn), not a
				// counter of the log. A fingerprint of the game (settings, map size, which civilization the human plays) and the load of a
				// savegame tell when another game or save was played in between.
				unsigned int iFingerprint = 2166136261u;
				iFingerprint = hashText(iFingerprint, kData.szGameSpeed);
				iFingerprint = hashText(iFingerprint, kData.szHandicap);
				iFingerprint = hashText(iFingerprint, kData.szWorldSize);
				iFingerprint = hashText(iFingerprint, kData.szClimate);
				iFingerprint = hashText(iFingerprint, kData.szSeaLevel);
				iFingerprint = (iFingerprint ^ (unsigned int)kData.iMapWidth) * 16777619u;
				iFingerprint = (iFingerprint ^ (unsigned int)kData.iMapHeight) * 16777619u;
				for (int iP = 0; iP < MAX_PLAYERS; iP++)
				{
					// (only the human players: AI players die during a game, that must not look like another game)
					if (kData.abPlayerInfo[iP] && kData.acPlayerType[iP] == 'H')
					{
						iFingerprint = (iFingerprint ^ (unsigned int)(iP + 1)) * 16777619u;
						iFingerprint = hashText(iFingerprint, kData.aszPlayerName[iP]);
					}
				}
				char szContinuity[128];
				bool bComparable = true;
				if (kData.iLastTurn < 0)
				{
					strcpy(szContinuity, "first report of this session");
				}
				else if (kData.bSaveLoaded)
				{
					_snprintf(szContinuity, sizeof(szContinuity) - 1, "savegame loaded (turn %d before)", kData.iLastTurn);
					bComparable = false;
				}
				else if (iFingerprint != kData.iLastFingerprint)
				{
					_snprintf(szContinuity, sizeof(szContinuity) - 1, "other game (settings or players differ, turn %d before)", kData.iLastTurn);
					bComparable = false;
				}
				else if (iGameTurn <= kData.iLastTurn)
				{
					_snprintf(szContinuity, sizeof(szContinuity) - 1, "turn went back (turn %d before)", kData.iLastTurn);
					bComparable = false;
				}
				else if (iGameTurn > kData.iLastTurn + 1)
				{
					_snprintf(szContinuity, sizeof(szContinuity) - 1, "skipped %d turns (turn %d before)", iGameTurn - kData.iLastTurn - 1, kData.iLastTurn);
				}
				else
				{
					strcpy(szContinuity, "ok");
				}
				szContinuity[sizeof(szContinuity) - 1] = 0;
				fprintf(f, "=== Turn change at game turn %d | PathfinderParallel=%d PathfinderMinChildren=%d | format 2 | session=%s | time=%s | version=%s | game=%08x | continuity=%s | animated fights with a human=%I64d ===\n",
					iGameTurn, kData.iPathfinderParallel, kData.iPathfinderMinChildren, kData.szSession, szTime,
					(szGitVersion != NULL) ? szGitVersion : "?", iFingerprint, szContinuity, kData.iFightCount);
				if (!bComparable)
				{
					fprintf(f, "note: another game or savegame; the time of this block is not comparable with the blocks before (caches are empty after a load, so it is usually slower, not faster)\n");
				}
				if (kData.iFightCount > 0)
				{
					fprintf(f, "note: %I64d animated fight(s) with a human player in this block (%.0f ms from start to end of the animation). Parts that overlapped a fight are summed in the columns 'fight overlap'; subtract them to compare with blocks without fights.\n",
						kData.iFightCount, (double)kData.iFightWallTicks * 1000.0 / (double)kData.iFrequency);
				}
				kData.iLastTurn = iGameTurn;
				kData.iLastFingerprint = iFingerprint;
				kData.bSaveLoaded = false;
				if (kData.bGameInfo)
				{
					fprintf(f, "settings: speed=%s handicap=%s world=%s climate=%s sea level=%s multiplayer=%d\n",
						kData.szGameSpeed, kData.szHandicap, kData.szWorldSize, kData.szClimate, kData.szSeaLevel, kData.bMultiplayer ? 1 : 0);
				}

				// the game
				int iNumPlayers = 0;
				int iCities = 0;
				int iUnits = 0;
				for (int iP = 0; iP < MAX_PLAYERS; iP++)
				{
					if (kData.abPlayerInfo[iP])
					{
						iNumPlayers++;
						iCities += kData.aiPlayerCities[iP];
						iUnits += kData.aiPlayerUnits[iP];
					}
				}
				fprintf(f, "game: map %d x %d, %d living players (H human, A AI colony, K king, N native), %d cities, %d units\n",
					kData.iMapWidth, kData.iMapHeight, iNumPlayers, iCities, iUnits);
				{
					// the address space of the process (VirtualQuery over all regions, a few thousand: cheap once per turn)
					SYSTEM_INFO kSystemInfo;
					memset(&kSystemInfo, 0, sizeof(kSystemInfo));
					GetSystemInfo(&kSystemInfo);
					const char* pAddress = (const char*)kSystemInfo.lpMinimumApplicationAddress;
					const char* const pEnd = (const char*)kSystemInfo.lpMaximumApplicationAddress;
					unsigned __int64 iCommitted = 0;
					unsigned __int64 iReserved = 0;
					unsigned __int64 iLargestFree = 0;
					MEMORY_BASIC_INFORMATION kRegion;
					while (pAddress < pEnd && VirtualQuery(pAddress, &kRegion, sizeof(kRegion)) == sizeof(kRegion))
					{
						const unsigned __int64 iSize = (unsigned __int64)kRegion.RegionSize;
						if (kRegion.State == MEM_COMMIT)
						{
							iCommitted += iSize;
						}
						else if (kRegion.State == MEM_RESERVE)
						{
							iReserved += iSize;
						}
						else if (kRegion.State == MEM_FREE && iSize > iLargestFree)
						{
							iLargestFree = iSize;
						}
						const char* const pNext = (const char*)kRegion.BaseAddress + kRegion.RegionSize;
						if (pNext <= pAddress)
						{
							break;
						}
						pAddress = pNext;
					}
					// (as unsigned numbers: with the large address flag the difference of the pointers does not fit into an int)
					const unsigned __int64 iTotal = (unsigned __int64)(DWORD_PTR)pEnd - (unsigned __int64)(DWORD_PTR)kSystemInfo.lpMinimumApplicationAddress + 1;
					const unsigned __int64 iMB = 1024 * 1024;
					fprintf(f, "memory: address space in use %I64u MB of %I64u MB (committed %I64u MB, reserved %I64u MB), largest free block %I64u MB",
						(iCommitted + iReserved) / iMB, iTotal / iMB, iCommitted / iMB, iReserved / iMB, iLargestFree / iMB);
					if (kData.bMemoryInfo)
					{
						fprintf(f, " | messages stored %d (of players that are not human %d) | triggered event data %d | workforce land cost tables %d KB",
							kData.iMemMessages, kData.iMemMessagesNotHuman, kData.iMemEvents, kData.iMemWfTravelKB);
					}
					fprintf(f, "\n");
				}

				fprintf(f, "--- timed parts\nms\tcalls\tms/call\tmax ms (longest single call)\tfight overlap ms (part of ms that overlapped an animated fight with a human)\tname (inclusive, parts overlap)\tpath searches inside the part (inclusive)\n");
				for (int i = 0; i < SLOT_COUNT; i++)
				{
					if (kData.aiCalls[i] > 0)
					{
						const double dTotal = (double)kData.aiTicks[i] * dMs;
						fprintf(f, "%.1f\t%I64d\t%.3f\t%.1f\t%.1f\t%s\t%I64d\n", dTotal, kData.aiCalls[i], dTotal / (double)kData.aiCalls[i],
							(double)kData.aiMaxTicks[i] * dMs, (double)kData.aiFightTicks[i] * dMs, g_aszSlotNames[i], kData.aiPathSearches[i]);
					}
				}

				fprintf(f, "--- single CvGame::updateMoves calls by duration (the screen is frozen during one call)\ncalls\tms\tduration\tanimated fight with a human\n");
				for (int iFight = 0; iFight < 2; iFight++)
				{
					for (int i = 0; i < FREEZE_BUCKETS; i++)
					{
						const __int64 iCalls = iFight ? kData.aiFreezeFightCalls[i] : kData.aiFreezeCalls[i];
						const __int64 iTicks = iFight ? kData.aiFreezeFightTicks[i] : kData.aiFreezeTicks[i];
						if (iCalls > 0)
						{
							if (i < FREEZE_BUCKETS - 1)
							{
								fprintf(f, "%I64d\t%.1f\t< %d ms\t%s\n", iCalls, (double)iTicks * dMs, g_aiFreezeLimit[i], iFight ? "overlapped" : "no");
							}
							else
							{
								fprintf(f, "%I64d\t%.1f\t>= %d ms\t%s\n", iCalls, (double)iTicks * dMs, g_aiFreezeLimit[FREEZE_BUCKETS - 2], iFight ? "overlapped" : "no");
							}
						}
					}
				}

				fprintf(f, "--- unit AI updates\nms\tcalls\tms/call\tmax ms\tfight overlap ms\tname\n");
				for (int iNative = 0; iNative < 2; iNative++)
				{
					for (int iAI = 0; iAI <= NUM_UNITAI_TYPES; iAI++)
					{
						if (kData.aiUnitCalls[iNative][iAI] > 0)
						{
							const double dTotal = (double)kData.aiUnitTicks[iNative][iAI] * dMs;
							const char* szType = (iAI < NUM_UNITAI_TYPES) ? GC.getUnitAIInfo((UnitAITypes)iAI).getType() : "unknown";
							fprintf(f, "%.1f\t%I64d\t%.3f\t%.1f\t%.1f\tCvUnitAI::AI_update unitAI %s%s\n", dTotal, kData.aiUnitCalls[iNative][iAI],
								dTotal / (double)kData.aiUnitCalls[iNative][iAI], (double)kData.aiUnitMaxTicks[iNative][iAI] * dMs,
								(double)kData.aiUnitFightTicks[iNative][iAI] * dMs, szType, iNative ? " (native)" : "");
						}
					}
				}

				fprintf(f, "--- path searches by the unit AI that asked for them (outermost searches; ms only counted once)\nms\tcalls\tms/call\tmax ms\tname\n");
				for (int iNative = 0; iNative < 2; iNative++)
				{
					for (int iAI = 0; iAI <= NUM_UNITAI_TYPES; iAI++)
					{
						if (kData.aiUnitPathCalls[iNative][iAI] > 0)
						{
							const double dTotal = (double)kData.aiUnitPathTicks[iNative][iAI] * dMs;
							const char* szType = (iAI < NUM_UNITAI_TYPES) ? GC.getUnitAIInfo((UnitAITypes)iAI).getType() : "unknown";
							fprintf(f, "%.1f\t%I64d\t%.3f\t%.1f\tpaths in unitAI %s%s\n", dTotal, kData.aiUnitPathCalls[iNative][iAI],
								dTotal / (double)kData.aiUnitPathCalls[iNative][iAI], (double)kData.aiUnitPathMaxTicks[iNative][iAI] * dMs,
								szType, iNative ? " (native)" : "");
						}
					}
				}
				if (kData.iNoUnitPathCalls > 0)
				{
					const double dTotal = (double)kData.iNoUnitPathTicks * dMs;
					fprintf(f, "%.1f\t%I64d\t%.3f\t%.1f\tpaths outside of a unit AI update (workforce plan, trade routes, advisor, ...)\n", dTotal,
						kData.iNoUnitPathCalls, dTotal / (double)kData.iNoUnitPathCalls, (double)kData.iNoUnitPathMaxTicks * dMs);
				}

				if (kData.iNumTopUnits > 0)
				{
					// sort the slowest unit updates, longest first
					for (int i = 0; i < kData.iNumTopUnits; i++)
					{
						for (int j = i + 1; j < kData.iNumTopUnits; j++)
						{
							if (kData.aTopUnits[j].iTicks > kData.aTopUnits[i].iTicks)
							{
								Data::TopUnit kTmp = kData.aTopUnits[i];
								kData.aTopUnits[i] = kData.aTopUnits[j];
								kData.aTopUnits[j] = kTmp;
							}
						}
					}
					fprintf(f, "--- slowest single unit updates\nms\tpath ms\tpath calls\towner\tunit id\tplot x,y\tanimated fight with a human\tunitAI\n");
					for (int i = 0; i < kData.iNumTopUnits; i++)
					{
						const Data::TopUnit& kTop = kData.aTopUnits[i];
						const char* szType = (kTop.iUnitAI < NUM_UNITAI_TYPES) ? GC.getUnitAIInfo((UnitAITypes)kTop.iUnitAI).getType() : "unknown";
						fprintf(f, "%.1f\t%.1f\t%I64d\t%d\t%d\t%d,%d\t%s\t%s%s\n", (double)kTop.iTicks * dMs, (double)kTop.iPathTicks * dMs,
							kTop.iPathCalls, kTop.iOwner, kTop.iID, kTop.iX, kTop.iY, kTop.bFight ? "overlapped" : "no", szType, kTop.iNative ? " (native)" : "");
					}
				}

				fprintf(f, "--- per player (ms / calls / longest single call ms)\nid\ttype\tcivilization\tcities\tunits");
				for (int s2 = 0; s2 < PS_COUNT; s2++)
				{
					fprintf(f, "\t%s", g_aszPlayerSlotNames[s2]);
				}
				fprintf(f, "\n");
				for (int iP = 0; iP < MAX_PLAYERS; iP++)
				{
					bool bPlayerAny = false;
					for (int s2 = 0; s2 < PS_COUNT; s2++)
					{
						bPlayerAny = bPlayerAny || kData.aiPlayerCalls[s2][iP] > 0;
					}
					if (bPlayerAny && kData.abPlayerInfo[iP])
					{
						fprintf(f, "%d\t%c\t%s\t%d\t%d", iP, kData.acPlayerType[iP], kData.aszPlayerName[iP], kData.aiPlayerCities[iP], kData.aiPlayerUnits[iP]);
						for (int s2 = 0; s2 < PS_COUNT; s2++)
						{
							fprintf(f, "\t%.1f / %I64d / %.1f", (double)kData.aiPlayerTicks[s2][iP] * dMs, kData.aiPlayerCalls[s2][iP],
								(double)kData.aiPlayerMaxTicks[s2][iP] * dMs);
						}
						fprintf(f, "\n");
					}
				}

				// the units of the human / European / king players by unit AI type (counted in CvGame::doTurn with noteUnitAI)
				fprintf(f, "--- units by AI type (count at the start of the turn change; id, type, units, then UNITAI_*=number; natives are not listed)\n");
				for (int iP = 0; iP < MAX_PLAYERS; iP++)
				{
					if (!kData.abPlayerInfo[iP] || kData.acPlayerType[iP] == 'N')
					{
						continue;
					}
					int iSum = 0;
					for (int iAI = 0; iAI < NUM_UNITAI_TYPES; iAI++)
					{
						iSum += kData.aiPlayerUnitAI[iP][iAI];
					}
					if (iSum == 0)
					{
						continue;
					}
					fprintf(f, "%d\t%c\t%d", iP, kData.acPlayerType[iP], kData.aiPlayerUnits[iP]);
					for (int iAI = 0; iAI < NUM_UNITAI_TYPES; iAI++)
					{
						if (kData.aiPlayerUnitAI[iP][iAI] > 0)
						{
							fprintf(f, "\t%s=%d", GC.getUnitAIInfo((UnitAITypes)iAI).getType(), kData.aiPlayerUnitAI[iP][iAI]);
						}
					}
					fprintf(f, "\n");
				}

				bool bCounter = false;
				for (int i = 0; i < CNT_COUNT; i++)
				{
					bCounter = bCounter || kData.aiCounter[i] != 0;
				}
				if (bCounter)
				{
					fprintf(f, "--- counters\n");
					for (int i = 0; i < CNT_COUNT; i++)
					{
						fprintf(f, "%I64d\t%s\n", kData.aiCounter[i], g_aszCounterNames[i]);
					}
				}
				fprintf(f, "\n");
				fclose(f);
			}
		}

		resetAccumulators();
		kData.bFightActive = false; // (a fight does not last over a turn change; also guards against a missed end)
		memset(kData.abPlayerInfo, 0, sizeof(kData.abPlayerInfo));
		memset(kData.aiPlayerUnitAI, 0, sizeof(kData.aiPlayerUnitAI));
		// aiDepth is not reset, scopes may be open (flush runs inside nothing, but stay safe)
#endif
	}
}

#endif // WTP_TIMING_H
