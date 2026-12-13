# Expert queue (school queue, Europe purchase, quick menu)

Branch: `feature/smalle-expert-queue` (contains `feature/colonist-automation`, does not build without `all-with-hannes`).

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

- City screen: queue markers on buildings and plots (`CvMainInterface.py`, `ExpertQueueBuildings` / `ExpertQueuePlots`), expert queue button (`WIDGET_EXPERT_QUEUE`).
- Main HUD top left: auto-buy line (`drawExpertAutoBuy`, buttons; on `all-with-hannes` button IDs 790-792, on the feature branch 760-762).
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
- HUD button IDs 790-792 there.
- The branch does not build alone (`aiProjectReserve`, `WtpHudMessages` live on `all-with-hannes`).
