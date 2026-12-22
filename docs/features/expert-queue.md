- City screen: queue markers on buildings and plots (`CvMainInterface.py`, `ExpertQueueBuildings` / `ExpertQueuePlots`, entries `(unit type, widget data1, widget data2)`), expert queue button (`WIDGET_EXPERT_QUEUE`).
- City screen, same markers for colonists already on their way to a job of the city (`WF_ASSIGN`: Auto-Assign and experts after school or purchase): `CyPlayer::getIncomingAssignJobs`, drawn in front of the queued experts; help `WIDGET_EXPERT_QUEUE` data1 = unit ID, data2 = 2 (`TXT_KEY_ASSIGN_JOB_INCOMING`).
| Colonist sent by Auto-Assign to a field or building of the colony | City screen shows its icon on that field / building until it is seated (hover: "on the way"). |
| Graduated or bought expert on its way | Queue entry is gone, the marker stays as "on the way" (same `WF_ASSIGN`). |
| Field with an incoming colonist and a queued expert | Only one icon on a field: the incoming colonist. Buildings show up to 4 icons, incoming first. |
- City screen redraw: one extra pass over the player's units (`getIncomingAssignJobs`), no pathfinding.
