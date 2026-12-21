#include "CvGameCoreDLL.h"
#include "CyPlayer.h"
#include "CyUnit.h"
#include "CyCity.h"
#include "CyPlot.h"
#include "CySelectionGroup.h"
#include "CyArea.h"
#include "CyTradeRoute.h"
#include "CyData.h"

#include <boost/python/manage_new_object.hpp>
#include <boost/python/class.hpp>
#include <boost/python/scope.hpp>

//
// published python interface for CyPlayer
//
void CyPlayerPythonInterface4(python::class_<CyPlayer>& x)
{
	OutputDebugString("Python Extension Module - CyPlayerPythonInterface4\n");
	// set the docstring of the current module scope
	python::scope().attr("__doc__") = "Civilization IV Player Class";
	x
		.def("getCombatExperience", &CyPlayer::getCombatExperience, "int () - Combat experience used to produce Warlords")
		.def("changeCombatExperience", &CyPlayer::changeCombatExperience, "void (int) - Combat experience used to produce Warlords")
		.def("setCombatExperience", &CyPlayer::setCombatExperience, "void (int) - Combat experience used to produce Warlords")
		.def("getSeaCombatExperience", &CyPlayer::getSeaCombatExperience, "int () - Combat experience used to produce Admirals")
		.def("changeSeaCombatExperience", &CyPlayer::changeSeaCombatExperience, "void (int) - Combat experience used to produce Admirals")
		.def("setSeaCombatExperience", &CyPlayer::setSeaCombatExperience, "void (int) - Combat experience used to produce Admirals")
		.def("addCityName", &CyPlayer::addCityName, "void (std::wstring szName)")
		.def("getNumCityNames", &CyPlayer::getNumCityNames, "int ()")
		.def("getCityName", &CyPlayer::getCityName, "std::wstring (int iIndex)")
		.def("firstCity", &CyPlayer::firstCity, "tuple(CyCity, int iterOut) (bool bReverse) - gets the first city")
		.def("nextCity", &CyPlayer::nextCity, "tuple(CyCity, int iterOut) (int iterIn, bool bReverse) - gets the next city")
		.def("getNumCities", &CyPlayer::getNumCities, "int ()")
		.def("getCity", &CyPlayer::getCity, python::return_value_policy<python::manage_new_object>(), "CyCity* (int iID)")
		.def("firstUnit", &CyPlayer::firstUnit, "tuple(CyUnit, int iterOut) (bool bReverse) - gets the first unit")
		.def("nextUnit", &CyPlayer::nextUnit, "tuple(CyUnit, int iterOut) (int iterIn, bool bReverse) - gets the next unit")
		.def("getNumUnits", &CyPlayer::getNumUnits, "int ()")
		.def("getUnit", &CyPlayer::getUnit, python::return_value_policy<python::manage_new_object>(), "CyUnit* (int iID)")
		.def("getNumEuropeUnits", &CyPlayer::getNumEuropeUnits, "int ()")
		.def("getEuropeUnit", &CyPlayer::getEuropeUnit, python::return_value_policy<python::manage_new_object>(), "CyUnit* (int iIndex)")
		.def("getEuropeUnitById", &CyPlayer::getEuropeUnitById, python::return_value_policy<python::manage_new_object>(), "CyUnit* (int iId)")
		.def("loadUnitFromEurope", &CyPlayer::loadUnitFromEurope, "void (CyUnit* pUnit, CyUnit* pTransport)")
		.def("unloadUnitToEurope", &CyPlayer::unloadUnitToEurope, "void (CyUnit* pUnit)")
		.def("firstSelectionGroup", &CyPlayer::firstSelectionGroup, "tuple(CySelectionGroup, int iterOut) (bool bReverse) - gets the first selectionGroup")
		.def("nextSelectionGroup", &CyPlayer::nextSelectionGroup, "tuple(CySelectionGroup, int iterOut) (int iterIn, bool bReverse) - gets the next selectionGroup")
		.def("getNumSelectionGroups", &CyPlayer::getNumSelectionGroups, "int ()")
		.def("getSelectionGroup", &CyPlayer::getSelectionGroup, python::return_value_policy<python::manage_new_object>(), "CvSelectionGroup* (int iID)")
		.def("countNumTravelUnits", &CyPlayer::countNumTravelUnits, "int (int /*UnitTravelStates*/ eState, int /*DomainTypes*/ eDomain)")
		.def("trigger", &CyPlayer::trigger, "void (/*EventTriggerTypes*/int eEventTrigger)")
		.def("getEventOccured", &CyPlayer::getEventOccured, python::return_value_policy<python::reference_existing_object>(), "EventTriggeredData* (int /*EventTypes*/ eEvent)")
		.def("resetEventOccured", &CyPlayer::resetEventOccured, "void (int /*EventTypes*/ eEvent)")
		.def("getEventTriggered", &CyPlayer::getEventTriggered, python::return_value_policy<python::reference_existing_object>(), "EventTriggeredData* (int iID)")
		.def("initTriggeredData", &CyPlayer::initTriggeredData, python::return_value_policy<python::reference_existing_object>(), "EventTriggeredData* (int eEventTrigger, bool bFire, int iCityId, int iPlotX, int iPlotY, PlayerTypes eOtherPlayer, int iOtherPlayerCityId, int iUnitId, BuildingTypes eBuilding)")
		.def("getEventTriggerWeight", &CyPlayer::getEventTriggerWeight, "int getEventTriggerWeight(int eEventTrigger)")
		.def("isEurope", &CyPlayer::isEurope, "bool ()")
		.def("isInRevolution", &CyPlayer::isInRevolution, "bool ()")
		.def("setDiploYieldAmount", &CyPlayer::setDiploYieldAmount, "void (int /*YieldTypes*/ eYield, int iAmount)")
		.def("clearDiploYieldAmounts", &CyPlayer::clearDiploYieldAmounts, "void ()")
		.def("addTradeRoute", &CyPlayer::addTradeRoute, "int (int iSourceCityOwner, int iSourceCityId, int iDestinationCityOwner, int iDestinationCityId, int /*YieldTypes*/ eYield)")
		.def("removeTradeRoute", &CyPlayer::removeTradeRoute, "bool (int iId)")
		.def("addPrivateTradeRoute", &CyPlayer::addPrivateTradeRoute, "int (int iSourceCityId, int iDestinationCityId, int /*YieldTypes*/ eYield)") // WTP
		.def("getTradeRoute", &CyPlayer::getTradeRoute, python::return_value_policy<python::manage_new_object>(), "CyTradeRoute (int iId)")
		.def("getNumTradeRoutes", &CyPlayer::getNumTradeRoutes, "int ()")
		.def("getTradeRouteByIndex", &CyPlayer::getTradeRouteByIndex, python::return_value_policy<python::manage_new_object>(), "CyTradeRoute (int iIndex)")
		.def("editTradeRoute", &CyPlayer::editTradeRoute, "void (int iId, int iSourceCityOwner, int iSourceCityId, int iDestinationCityOwner, int iDestinationCityId, int /*YieldTypes*/ eYield)")
		.def("canLoadYield", &CyPlayer::canLoadYield, "	bool canLoadYield(int /*PlayerTypes*/ eCityPlayer)")
		.def("canUnloadYield", &CyPlayer::canUnloadYield, "bool canUnloadYield(int /*PlayerTypes*/ eCityPlayer) ")
		.def("getYieldEquipmentAmount", &CyPlayer::getYieldEquipmentAmount, "int (int iProfession, int iYield)")
		.def("addRevolutionEuropeUnit", &CyPlayer::addRevolutionEuropeUnit, "void addRevolutionEuropeUnit(int /*UnitTypes*/ eUnit, int /*ProfessionTypes*/ eProfession)")
		.def("getNumTradeMessages", &CyPlayer::getNumTradeMessages, "int ()")
		.def("getTradeMessage", &CyPlayer::getTradeMessage, "string (int)")

		.def("getSpecialBuildingTypes", &CyPlayer::getSpecialBuildingTypes, python::return_value_policy<python::manage_new_object>(), "CyInfoArray ()")
		.def("getStoredYieldTypes", &CyPlayer::getStoredYieldTypes, python::return_value_policy<python::manage_new_object>(), "CyInfoArray ()")
		.def("getDomesticDemandYieldTypes", &CyPlayer::getDomesticDemandYieldTypes, python::return_value_policy<python::manage_new_object>(), "CyInfoArray ()")
		.def("getTeachUnitTypes", &CyPlayer::getTeachUnitTypes, python::return_value_policy<python::manage_new_object>(), "CyInfoArray (int)")
		.def("getMaxTeachLevel", &CyPlayer::getMaxTeachLevel, "int ()")

		// expert queue - start
		.def("getExpertQueueSize", &CyPlayer::getExpertQueueSize, "int ()")
		.def("getExpertQueueEntryID", &CyPlayer::getExpertQueueEntryID, "int (int iIndex)")
		.def("getExpertQueueUnit", &CyPlayer::getExpertQueueUnit, "int /*UnitTypes*/ (int iIndex)")
		.def("getExpertQueueCity", &CyPlayer::getExpertQueueCity, "int (int iIndex) - city ID, -1 = no target")
		.def("getExpertQueueProfession", &CyPlayer::getExpertQueueProfession, "int /*ProfessionTypes*/ (int iIndex)")
		.def("getExpertQueuePlot", &CyPlayer::getExpertQueuePlot, "int (int iIndex) - city plot index, -1 = any")
		.def("getExpertQueueEntrySchool", &CyPlayer::getExpertQueueEntrySchool, "int (int iIndex) - ID of the city whose school alone may train the entry, -1 = any school")
		.def("countExpertQueueEntries", &CyPlayer::countExpertQueueEntries, "int (int iCityID, int iProfession, int iCityPlot) - -1 profession/plot = any")
		.def("getExpertQueueRevision", &CyPlayer::getExpertQueueRevision, "int () - changes whenever the queue changes (UI refresh)")
		.def("isExpertQueueEuropeEntry", &CyPlayer::isExpertQueueEuropeEntry, "bool (int iIndex) - bought in Europe, not trained in a school")
		.def("countExpertQueueEuropeEntries", &CyPlayer::countExpertQueueEuropeEntries, "int () - entries waiting to be bought in Europe")
		.def("isExpertAutoBuy", &CyPlayer::isExpertAutoBuy, "bool () - the Europe entries are bought at turn start")
		.def("getExpertBuyReserve", &CyPlayer::getExpertBuyReserve, "int () - gold kept after a purchase of a Europe entry")
		.def("isExpertQueueTeachable", &CyPlayer::isExpertQueueTeachable, "bool (int /*UnitTypes*/ iUnit)")
		.def("getIncomingAssignJobs", &CyPlayer::getIncomingAssignJobs, "list (int iCityID) - colonists on their way to a job in the city: (unit type, profession, city plot index or -1, unit ID)")
		.def("getExpertQueueStudentPlan", &CyPlayer::getExpertQueueStudentPlan, "list () - [number of students, (school city ID, turns) per queue entry]")
		.def("getTransportChartDataSum", &CyPlayer::getTransportChartDataSum, "str (unit IDs as text) - WTP: the figures for the diagrams of these own transports added up, as text n,n,...")
		.def("getTransportStatsSumText", &CyPlayer::getTransportStatsSumText, "str (unit IDs as text, e.g. \"12,40,7\") - WTP: the statistics of these own transports added up, as marked text")
		.def("setTransportStatsRecent", &CyPlayer::setTransportStatsRecent, "void (bool) - WTP: the statistics texts and figures of the transports show the last turns (set it back to False after the calls)")
		.def("getTransportStatsRecentStart", &CyPlayer::getTransportStatsRecentStart, "int () - WTP: the turn from which the last turns of the statistics count")
		.def("getQuestListData", &CyPlayer::getQuestListData, "str () - WTP: the running quests, lines id<tab>start turn<tab>turn of the last change<tab>text (lines of the text separated by the character 0x1f)")
		.def("getTransportGoodHistoryData", &CyPlayer::getTransportGoodHistoryData, "str (unit IDs as text) - WTP: the history per good of these own transports added up, lines turn<tab>good<tab>gold received, gold paid, value unloaded in colonies")
		.def("getTransportDetailData", &CyPlayer::getTransportDetailData, "str (unit IDs as text, bool bRecent) - WTP: per good, per place, danger, history of these own transports added up, lines with tabs")
		.def("getUpkeepHistoryData", &CyPlayer::getUpkeepHistoryData, "wstring () - WTP: the military upkeep paid per block of 5 turns: start turn, gold, units summed over the turns, turns; the last line is the block that runs now")
		.def("getLedgerData", &CyPlayer::getLedgerData, "wstring () - WTP: the ledger of the treasury: S first turn, K kind income expenses (the whole game)")
		.def("getLedgerTurnData", &CyPlayer::getLedgerTurnData, "wstring (int iCity) - WTP: the ledger per turn: turn, then income and expenses of every kind (iCity -1) or of the colony")
		.def("getLedgerSplitData", &CyPlayer::getLedgerSplitData, "wstring (int iDim, int iFromTurn, int iToTurn) - WTP: the ledger split by colony, good or partner: kind key income expenses (iFromTurn -1: the whole game)")
		.def("getGoldTurnData", &CyPlayer::getGoldTurnData, "wstring () - WTP: the treasury turn by turn, lines turn and gold (0: no value), oldest first")
		.def("getChainHistoryData", &CyPlayer::getChainHistoryData, "wstring () - WTP: history of the production chains of all colonies, first line Y<tab>pairs (raw material * number of goods + product), then per turn: turn, consumed and made per pair")
		.def("getGrowthHistoryData", &CyPlayer::getGrowthHistoryData, "wstring () - WTP: growth and production history: first line Y<tab>good ids, then per turn: turn, colonies, citizens, on plots, in buildings, without work, units, produced, consumed and stored per good")
		.def("getGoldHistoryData", &CyPlayer::getGoldHistoryData, "wstring () - WTP: the treasury at the end of the blocks of 5 turns, lines start turn and gold (0: no value), the last line is the block that runs now")
		.def("getTransportLossData", &CyPlayer::getTransportLossData, "list (bool bRecent) - WTP: lost transports [ships, cargo amount, cargo value, land transports, amount, value]")
		.def("getTransportKpi", &CyPlayer::getTransportKpi, "list () - [trips without cargo, trips with cargo (last 20 turns), turns the longest waiting export was not fetched, its colony ID, its good, colonies whose store is full within 4 turns]")
		.def("getExpertUnitForProfession", &CyPlayer::getExpertUnitForProfession, "int /*UnitTypes*/ (int /*ProfessionTypes*/ iProfession)")
		// expert queue - end

		.def("getCivEffectCount", &CyPlayer::getCivEffectCount, "int (CivEffectTypes eCivEffect)")
		.def("getNumUnitsOnDock", &CyPlayer::getNumUnitsOnDock, "unsigned int ()")
		.def("getViableTradeRoutes", &CyPlayer::getViableTradeRoutesForUnit, "list (CyUnit* pUnit)")
		;
}
