# Expert queue (school queue, Europe purchase, quick menu)

Branch: `feature/expert-queue-europe` = Barra's `feature/smalle-expert-queue` + `feature/colonist-automation` + the Europe purchase, quick menu and fixes (does not build without `all-with-hannes`).

## What it does

- Requests for experts per job (city, profession, optional city plot) or without a job (soldier, pioneer, ...).
- Source of an entry (`ExpertQueueEntry::iSchoolCity`):
  - `-1`: any school of the player trains it.
  - City ID: only the school of that city ("This city").
  - `EXPERT_QUEUE_EUROPE` (-2): bought in Europe at turn start, no school involved.
- Ranks per school (`iRank`, `iRankCity`): rank 1 = trained next by that school.
- Graduates and bought experts travel to the job with the job automation (`WF_ASSIGN`) and are seated on arrival.
- Europe: auto-buy switch and gold reserve in the main HUD; ships in Europe that can carry colonists take the waiting experts; after 2 turns one automated transport fetches them.
- Right click on a job in the city screen: quick menu (Train / Buy in Europe (price) / Prioritize / Details...). Details opens the popup with spinners (`CvPopupInfo` option 1).

## Checklist when extending

### A new entry source or entry property (like Europe)

Every place that lists or evaluates queue entries must decide whether the new kind belongs there:

- `CvPlayer::getExpertQueueStudentPlan` - which student becomes which entry.
- `CvPlayer::getExpertQueueOrderForSchool`, `isExpertQueueEntryForSchool` - order a school works through.
- `CvCity::doExpertQueueGraduation`, `getExpertQueueSkipReason` - graduation.
- `CvDLLButtonPopup::launchEducationPopup` - "Choose a specialty for the graduating student" lists why entries do not fit. School entries only (Europe entries are skipped).
- `CvDLLWidgetData` `WIDGET_EXPERT_QUEUE` help - schools that can train an entry (returns early for Europe entries).
- `CvExpertQueueScreen.py` - columns schools, student, source (`isExpertQueueEuropeEntry`, `countSchools`).
- `CvPlayer::countExpertQueueEntries` (`ExpertQueueSource`) - counts per job, used by the request popup, the quick menu, the city button help and Auto-Assign.
- `CvPlayer::purgeExpertQueue`, `normalizeExpertQueueRanks` - cleanup of entries and ranks.
- Savegame: `CvPlayerSavegame.cpp` (entry fields, `PlayerSave_Expert*`). New save enums only at the end of the list; on `all-with-hannes` after `PlayerSave_GcLastTurn`.
- Python exposure: `CyPlayer.cpp/.h`, `CyPlayerInterface4.cpp`.

### Ways to add entries (keep them consistent)

- Quick menu: `launchExpertQueueQuickMenu` / `handleExpertQueueQuickMenu` in `CvDLLButtonPopup.cpp`.
- Detailed request popup: `launchExpertQueueJobPopup` (option 1) and its handler (`syncExpertQueueRows`).
- Expert queue screen: `CvExpertQueueScreen.py` (free units, remove, move).
- Player actions in `CvPlayer::doAction`: `PLAYER_ACTION_EXPERT_QUEUE_ADD`, `_ADD_FREE`, `_REMOVE`, `_MOVE`, `_EDUCATE`, `_SET_RANK`. Flags in iData3: `EXPERT_QUEUE_SCHOOL_ONLY_FLAG`, `EXPERT_QUEUE_EUROPE_FLAG`, `EXPERT_QUEUE_FRONT_FLAG` (`CvPlayer.h`).

### Screens and UI that show queue state

- City screen: queue markers on buildings and plots (`CvMainInterface.py`, `ExpertQueueBuildings` / `ExpertQueuePlots`, entries `(unit type, widget data1, widget data2)`), expert queue button (`WIDGET_EXPERT_QUEUE`).
- City screen, same markers for colonists already on their way to a job of the city (`WF_ASSIGN`: Auto-Assign and experts after school or purchase): `CyPlayer::getIncomingAssignJobs`, drawn in front of the queued experts; help `WIDGET_EXPERT_QUEUE` data1 = unit ID, data2 = 2 (`TXT_KEY_ASSIGN_JOB_INCOMING`).
- Main HUD top left: auto-buy line (`drawExpertAutoBuy`, buttons; button IDs 790-792 (760-762 are taken on `all-with-hannes`)).
- Auto-Assign menu (`launchAssignJobMenuPopup`, `CvPlayerAI::AI_humanFindJobs`): book icon "expert planned" for school entries; jobs held by bought experts are not offered.
- Europe screen: dirty bit after boarding (`EuropeScreen_DIRTY_BIT`).

### Transport and seating

- Boarding in Europe: `CvPlayer::loadExpertQueueUnits` (ship must `canCarryPeople`), called from `CvUnit` arrival in Europe and `CvUnitAI` transport automation.
- Fetch ship: `CvPlayer::doExpertQueueEuropeTurn` (empty, `canCarryPeople`, best slot match), `CvUnitAI` line around "sent to Europe for the experts waiting there".
- Seating: `CvUnitAI` WF_ASSIGN arrival, `CvPlayerAI::AI_expertQueueSeat`, `AI_expertQueuePlot`; graduation trip `CvUnit::startExpertQueueTrip`.

### Texts

- `Assets/XML/Text/ButtonPopup_utf8.xml`, block `<!-- expert queue -->`. Keep English, German and Russian.
- No literal `<` inside `<font=...>` markup in Python (breaks the tag).

### Merging into all-with-hannes

- Conflicts in `CvPlayerSavegame.cpp`: keep both, expert enums after `PlayerSave_GcLastTurn`.
- The branch does not build alone (`aiProjectReserve`, `WtpHudMessages` live on `all-with-hannes`).

## Cases (walked through in the code, 2026-12-13)

| Case | Behaviour |
|---|---|
| Quick menu "Train" | Entry at the end of the queue, any school. |
| Quick menu "Train" + Prioritize | Rank 1 in the ranking of the school that will train it; the ranked entries of that school move down one. |
| Quick menu "Buy in Europe", auto-buy off | Entry waits in the queue, nothing is bought. |
| Auto-buy on, gold minus price below the reserve | Not bought; the Europe entries behind it wait too (bought in queue order). |
| Bought expert, a manually steered ship of ours is in Europe | Boards, lands in the first own colony, walks to its job. |
| Fishing boat or cargo-only ship in Europe | Takes no expert (`canCarryPeople`). |
| Expert waited 2 turns | One empty ship with full transport automation sails to Europe: the one whose cargo slots fit the number of waiting experts best. |
| Fetch ship on its way, another ship takes the experts first | Fetch ship is released (on the map back to its usual work). |
| Fetch ship gets cargo before it sails | Does its usual work; next turn another ship is chosen. |
| No ship with full transport automation | Experts wait until any own ship is in Europe. |
| Graduation popup of a school | Lists school entries only, no Europe purchases. |
| Auto-Assign menu | Job with a school entry: book icon "expert planned"; job of a bought expert: not offered. |
| Target colony lost | `purgeExpertQueue` drops its entries. |
| Colonist sent by Auto-Assign to a field or building of the colony | City screen shows its icon on that field / building until it is seated (hover: "on the way"). |
| Graduated or bought expert on its way | Queue entry is gone, the marker stays as "on the way" (same `WF_ASSIGN`). |
| Field with an incoming colonist and a queued expert | Only one icon on a field: the incoming colonist. Buildings show up to 4 icons, incoming first. |

Not verified yet: the job is taken by someone else when the expert arrives; Europe trade blocked (war of independence) while entries wait.

## Performance

- Turn start: loops over the waiting expert units (few) and, only after 2 turns of waiting, one loop over the player's units for the fetch ship.
- Quick menu: one pass over the professions and, per offered expert, one pass over the queue (both small); no pathfinding when it opens.
- Graduation popup: one pass over the queue.
- City screen redraw: one extra pass over the player's units (`getIncomingAssignJobs`), no pathfinding.
