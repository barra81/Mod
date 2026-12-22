//
// Python wrapper class for CvGame
//

#include "CvGameCoreDLL.h"
#include "CyGame.h"
#include "CvDLLWidgetData.h"
#include "CvGameTextMgr.h"
#include "CvDLLInterfaceIFaceBase.h"
#include "CvPopupInfo.h"
#include "CvDLLInterfaceIFaceBase.h"
#include "CvGameAI.h"
#include "CyGlobalContext.h"
#include "CyPlayer.h"
//#include "CvEnums.h"
#include "CyCity.h"
#include "CyDeal.h"
#include "CyReplayInfo.h"
#include "CvReplayInfo.h"
#include "CyPlot.h"
#include "DesyncMonitor.h"

CvGame* CyGame::pointer(AssertCallerData data)
{
	FAssertWithCaller(data, CxDesyncMonitor::isAlwaysSync());
	FAssertWithCaller(data, m_pGame != NULL);
	return (CvGame*)m_pGame;
}

CyGame::CyGame() : m_pGame(&GC.getGameINLINE())
{
}
CyGame::CyGame(CvGame* pGame) : m_pGame(pGame)
{
}
CyGame::CyGame(CvGameAI* pGame) : m_pGame(pGame)
{
}
void CyGame::doCloseCityScreenOnMiddleMouse()
{
	if (m_pGame)
	{
		pointer(CREATE_ASSERT_DATA)->doCloseCityScreenOnMiddleMouse();
	}
}
void CyGame::updateScore(bool bForce)
{
	if (m_pGame)
	{
		pointer(CREATE_ASSERT_DATA)->updateScore(bForce);
	}
}
void CyGame::cycleCities(bool bForward, bool bAdd)
{
	if (m_pGame)
		pointer(CREATE_ASSERT_DATA)->cycleCities(bForward, bAdd);
}
void CyGame::cycleSelectionGroups(bool bClear, bool bForward)
{
	if (m_pGame)
		pointer(CREATE_ASSERT_DATA)->cycleSelectionGroups(bClear, bForward);
}
bool CyGame::cyclePlotUnits(CyPlot* pPlot, bool bForward, bool bAuto, int iCount)
{
	return m_pGame ? pointer(CREATE_ASSERT_DATA)->cyclePlotUnits(pPlot->getPlot(), bForward, bAuto, iCount) : false;
}
void CyGame::selectionListMove(CyPlot* pPlot, bool bAlt, bool bShift, bool bCtrl)
{
	GC.getGameINLINE().selectionListMove(pPlot->getPlot(), bAlt, bShift, bCtrl);
}
void CyGame::selectionListGameNetMessage(int eMessage, int iData2, int iData3, int iData4, int iFlags, bool bAlt, bool bShift)
{
	GC.getGameINLINE().selectionListGameNetMessage(eMessage, iData2, iData3, iData4, iFlags, bAlt, bShift);
}
void CyGame::selectedCitiesGameNetMessage(int eMessage, int iData2, int iData3, int iData4, bool bOption, bool bAlt, bool bShift, bool bCtrl)
{
	GC.getGameINLINE().selectedCitiesGameNetMessage(eMessage, iData2, iData3, iData4, bOption, bAlt, bShift, bCtrl);
}
void CyGame::cityPushOrder(CyCity* pCity, OrderTypes eOrder, int iData, bool bAlt, bool bShift, bool bCtrl)
{
	GC.getGameINLINE().cityPushOrder(pCity->getCity(), eOrder, iData, bAlt, bShift, bCtrl);
}
int CyGame::getSymbolID(int iSymbol)
{
	if (m_pGame)
	{
		return GC.getSymbolID((FontSymbols)iSymbol);
	}
	return -1;
}
int CyGame::getProductionPerPopulation(int /*HurryTypes*/ eHurry)
{
	return m_pGame ? m_pGame->getProductionPerPopulation((HurryTypes) eHurry) : -1;
}
int CyGame::getAdjustedPopulationPercent(int /*VictoryTypes*/ eVictory)
{
	return m_pGame ? m_pGame->getAdjustedPopulationPercent((VictoryTypes) eVictory) : -1;
}
int CyGame::getAdjustedLandPercent(int /* VictoryTypes*/ eVictory)
{
	return m_pGame ? m_pGame->getAdjustedLandPercent((VictoryTypes) eVictory) : -1;
}
int CyGame::countCivPlayersAlive()
{
	return m_pGame ? m_pGame->countCivPlayersAlive() : -1;
}
int CyGame::countCivPlayersEverAlive()
{
	return m_pGame ? m_pGame->countCivPlayersEverAlive() : -1;
}
int CyGame::countCivTeamsAlive()
{
	return m_pGame ? m_pGame->countCivTeamsAlive() : -1;
}
int CyGame::countCivTeamsEverAlive()
{
	return m_pGame ? m_pGame->countCivTeamsEverAlive() : -1;
}
int CyGame::countHumanPlayersAlive()
{
	return m_pGame ? m_pGame->countHumanPlayersAlive() : -1;
}
int CyGame::countHumanPlayersEverAlive()
{
	return m_pGame ? m_pGame->countHumanPlayersEverAlive() : -1;
}
int CyGame::countTotalCivPower()
{
	return m_pGame ? m_pGame->countTotalCivPower() : -1;
}
int CyGame::getImprovementUpgradeTime(int /*ImprovementTypes*/ eImprovement)
{
	return m_pGame ? m_pGame->getImprovementUpgradeTime((ImprovementTypes) eImprovement) : -1;
}
int CyGame::getCurrentEra()
{
	return m_pGame ? (int) m_pGame->getCurrentEra() : (int) NO_ERA;
}
int CyGame::getActiveTeam()
{
	return m_pGame ? (int) m_pGame->getActiveTeam() : (int) NO_TEAM;
}
int /* CivilizationTypes */ CyGame::getActiveCivilizationType()
{
	return m_pGame ? (int) m_pGame->getActiveCivilizationType() : (int) NO_CIVILIZATION;
}
bool CyGame::isNetworkMultiPlayer()
{
	return m_pGame ? m_pGame->isNetworkMultiPlayer() : false;
}
bool CyGame::isGameMultiPlayer()
{
	return m_pGame ? m_pGame->isGameMultiPlayer() : false;
}
bool CyGame::isTeamGame()
{
	return m_pGame ? m_pGame->isTeamGame() : false;
}
bool CyGame::isModem()
{
	return m_pGame ? m_pGame->isModem() : true;	// err on the side of caution
}
void CyGame::setModem(bool bModem)
{
	if (m_pGame)
		pointer(CREATE_ASSERT_DATA)->setModem(bModem);
}
void CyGame::reviveActivePlayer()
{
	if (m_pGame)
		pointer(CREATE_ASSERT_DATA)->reviveActivePlayer();
}
int CyGame::getNumHumanPlayers()
{
	return m_pGame ? m_pGame->getNumHumanPlayers() : -1;
}
int CyGame::getGameTurn()
{
	return m_pGame ? m_pGame->getGameTurn() : -1;
}

int CyGame::getWtpTurnBlocks() const
{
	return WtpTurnClock::data().iBlocks;
}

int CyGame::getWtpLastTurnMs() const
{
	return (int)WtpTurnClock::data().iLastMs;
}

int CyGame::getWtpLastTurnNo() const
{
	return WtpTurnClock::data().iLastTurn;
}
void CyGame::setGameTurn(int iNewValue)
{
	if (m_pGame)
		pointer(CREATE_ASSERT_DATA)->setGameTurn(iNewValue);
}
int CyGame::getTurnYear(int iGameTurn)
{
	return  m_pGame ? m_pGame->getTurnYear(iGameTurn) : -1;
}
int CyGame::getGameTurnYear()
{
	return  m_pGame ? m_pGame->getGameTurnYear() : -1;
}
int CyGame::getElapsedGameTurns()
{
	return m_pGame ? m_pGame->getElapsedGameTurns() : -1;
}
int CyGame::getMaxTurns() const
{
	return (NULL != m_pGame ? m_pGame->getMaxTurns() : -1);
}
void CyGame::setMaxTurns(int iNewValue)
{
	if (NULL != m_pGame)
	{
		pointer(CREATE_ASSERT_DATA)->setMaxTurns(iNewValue);
	}
}
void CyGame::changeMaxTurns(int iChange)
{
	if (NULL != m_pGame)
	{
		pointer(CREATE_ASSERT_DATA)->changeMaxTurns(iChange);
	}
}
int CyGame::getMaxCityElimination() const
{
	return (NULL != m_pGame ? m_pGame->getMaxCityElimination() : -1);
}
void CyGame::setMaxCityElimination(int iNewValue)
{
	if (NULL != m_pGame)
	{
		pointer(CREATE_ASSERT_DATA)->setMaxCityElimination(iNewValue);
	}
}
int CyGame::getNumAdvancedStartPoints() const
{
	return (NULL != m_pGame ? m_pGame->getNumAdvancedStartPoints() : -1);
}
void CyGame::setNumAdvancedStartPoints(int iNewValue)
{
	if (NULL != m_pGame)
	{
		pointer(CREATE_ASSERT_DATA)->setNumAdvancedStartPoints(iNewValue);
	}
}
int CyGame::getStartTurn() const
{
	return (NULL != m_pGame ? m_pGame->getStartTurn() : -1);
}
int CyGame::getStartYear() const
{
	return (NULL != m_pGame ? m_pGame->getStartYear() : -1);
}
void CyGame::setStartYear(int iNewValue)
{
	if (NULL != m_pGame)
	{
		pointer(CREATE_ASSERT_DATA)->setStartYear(iNewValue);
	}
}
// WTP: revision and build date of the DLL (defined in CvInitCore.cpp), shown in the tooltip of the date
extern const char* szGitVersion;
extern const char* getWtpBuildDate();
std::string CyGame::getModVersion() const
{
	return (NULL != szGitVersion ? szGitVersion : "?");
}
std::string CyGame::getModBuildDate() const
{
	return getWtpBuildDate();
}
int CyGame::getEstimateEndTurn() const
{
	return (NULL != m_pGame ? m_pGame->getEstimateEndTurn() : -1);
}
void CyGame::setEstimateEndTurn(int iNewValue)
{
	if (NULL != m_pGame)
	{
		pointer(CREATE_ASSERT_DATA)->setEstimateEndTurn(iNewValue);
	}
}
int CyGame::getTurnSlice() const
{
	return (NULL != m_pGame ? m_pGame->getTurnSlice() : -1);
}
int CyGame::getMinutesPlayed() const
{
	return (NULL != m_pGame ? m_pGame->getMinutesPlayed() : 0);
}
int CyGame::getTargetScore() const
{
	return (NULL != m_pGame ? m_pGame->getTargetScore() : -1);
}
int /*TurnTimerTypes*/ CyGame::getTurnTimerType() const
{
	return (NULL != m_pGame ? m_pGame->getTurnTimerType() : NO_TURNTIMER);
}
int CyGame::getNumGameTurnActive()
{
	return m_pGame ? m_pGame->getNumGameTurnActive() : -1;
}
int CyGame::countNumHumanGameTurnActive()
{
	return m_pGame ? m_pGame->countNumHumanGameTurnActive() : -1;
}
int CyGame::getNumCities()
{
	return m_pGame ? m_pGame->getNumCities() : -1;
}
int CyGame::getTotalPopulation()
{
	return m_pGame ? m_pGame->getTotalPopulation() : -1;
}
int CyGame::getMaxPopulation() const
{
	return (NULL != m_pGame ? m_pGame->getMaxPopulation() : 0);
}
int CyGame::getMaxLand() const
{
	return (NULL != m_pGame ? m_pGame->getMaxLand() : 0);
}
int CyGame::getMaxFather() const
{
	return (NULL != m_pGame ? m_pGame->getMaxFather() : 0);
}
int CyGame::getInitPopulation() const
{
	return (NULL != m_pGame ? m_pGame->getInitPopulation() : 0);
}
int CyGame::getInitLand() const
{
	return (NULL != m_pGame ? m_pGame->getInitLand() : 0);
}
int CyGame::getInitFather() const
{
	return (NULL != m_pGame ? m_pGame->getInitFather() : 0);
}
int CyGame::getAIAutoPlay() const
{
	return (NULL != m_pGame ? m_pGame->getAIAutoPlay() : 0);
}
void CyGame::setAIAutoPlay(int iNewValue)
{
	if (m_pGame)
		pointer(CREATE_ASSERT_DATA)->setAIAutoPlay(iNewValue);
}
bool CyGame::isScoreDirty() const
{
	return m_pGame ? m_pGame->isScoreDirty() : false;
}
void CyGame::setScoreDirty(bool bNewValue)
{
	if (m_pGame)
		pointer(CREATE_ASSERT_DATA)->setScoreDirty(bNewValue);
}
bool CyGame::isDebugMode() const
{
	return m_pGame ? m_pGame->isDebugMode() : false;
}
// WTP
void CyGame::setMapClickMode(bool bNewValue)
{
	if (m_pGame)
	{
		pointer(CREATE_ASSERT_DATA)->setMapClickMode(bNewValue);
	}
}

void CyGame::toggleDebugMode()
{
	if (m_pGame)
		pointer(CREATE_ASSERT_DATA)->toggleDebugMode();
}
int CyGame::getPitbossTurnTime()
{
	return m_pGame ? m_pGame->getPitbossTurnTime() : -1;
}
void CyGame::setPitbossTurnTime(int iHours)
{
	if (m_pGame)
		pointer(CREATE_ASSERT_DATA)->setPitbossTurnTime(iHours);
}
bool CyGame::isHotSeat()
{
	return m_pGame ? m_pGame->isHotSeat() : false;
}
bool CyGame::isPbem()
{
	return m_pGame ? m_pGame->isPbem() : false;
}
bool CyGame::isPitboss()
{
	return m_pGame ? m_pGame->isPitboss() : false;
}
bool CyGame::isSimultaneousTeamTurns()
{
	return m_pGame ? m_pGame->isSimultaneousTeamTurns() : false;
}
bool CyGame::isFinalInitialized()
{
	return m_pGame ? m_pGame->isFinalInitialized() : false;
}
int /*PlayerTypes*/ CyGame::getActivePlayer()
{
	return m_pGame ? (int)m_pGame->getActivePlayer() : -1;
}
void CyGame::setActivePlayer(int /*PlayerTypes*/ eNewValue, bool bForceHotSeat)
{
	if (m_pGame)
		pointer(CREATE_ASSERT_DATA)->setActivePlayer((PlayerTypes)eNewValue, bForceHotSeat);
}
int CyGame::getPausePlayer()
{
	return m_pGame ? m_pGame->getPausePlayer() : -1;
}
bool CyGame::isPaused()
{
	return m_pGame ? m_pGame->isPaused() : false;
}
int CyGame::getBestLandUnitCombat()
{
	return m_pGame ? m_pGame->getBestLandUnitCombat() : -1;
}
int /*TeamTypes*/ CyGame::getWinner()
{
	return m_pGame ? (int)m_pGame->getWinner() : -1;
}
int /*VictoryTypes*/ CyGame::getVictory()
{
	return m_pGame ? (int)m_pGame->getVictory() : -1;
}
void CyGame::setWinner(int /*TeamTypes*/ eNewWinner, int /*VictoryTypes*/ eNewVictory)
{
	if (m_pGame)
		pointer(CREATE_ASSERT_DATA)->setWinner((TeamTypes) eNewWinner, (VictoryTypes) eNewVictory);
}
int /*GameStateTypes*/ CyGame::getGameState()
{
	return m_pGame ? (int)m_pGame->getGameState() : -1;
}
int /* HandicapTypes */ CyGame::getHandicapType()
{
	return m_pGame ? (int) m_pGame->getHandicapType() : (int) NO_HANDICAP;
}
CalendarTypes CyGame::getCalendar() const
{
	return m_pGame ? m_pGame->getCalendar() : CALENDAR_DEFAULT;
}
int /*EraTypes*/ CyGame::getStartEra()
{
	return m_pGame ? m_pGame->getStartEra() : -1;
}
int /*GameSpeedTypes*/ CyGame::getGameSpeedType()
{
	return m_pGame ? m_pGame->getGameSpeedType() : -1;
}
int CyGame::getCargoYieldCapacity()
{
	return m_pGame ? m_pGame->getCargoYieldCapacity() : -1;
}
int /*PlayerTypes*/ CyGame::getRankPlayer(int iRank)
{
	return m_pGame ? m_pGame->getRankPlayer(iRank) : -1;
}
int CyGame::getPlayerScore(int /*PlayerTypes*/ ePlayer)
{
	return m_pGame ? m_pGame->getPlayerScore((PlayerTypes)ePlayer) : -1;
}
int /*TeamTypes*/ CyGame::getRankTeam(int iRank)
{
	return m_pGame ? m_pGame->getRankTeam(iRank) : -1;
}
int CyGame::getTeamRank(int /*TeamTypes*/ eTeam)
{
	return m_pGame ? m_pGame->getTeamRank((TeamTypes)eTeam) : -1;
}
int CyGame::getTeamScore(int /*TeamTypes*/ eTeam)
{
	return m_pGame ? m_pGame->getTeamScore((TeamTypes)eTeam) : -1;
}
bool CyGame::isOption(int /*GameOptionTypes*/ eIndex)
{
	return m_pGame ? m_pGame->isOption((GameOptionTypes)eIndex) : -1;
}
void CyGame::setOption(int /*GameOptionTypes*/ eIndex, bool bEnabled)
{
	if (m_pGame)
		pointer(CREATE_ASSERT_DATA)->setOption((GameOptionTypes)eIndex, bEnabled);
}
bool CyGame::isMPOption(int /*MultiplayerOptionTypes*/ eIndex)
{
	return m_pGame ? m_pGame->isMPOption((MultiplayerOptionTypes)eIndex) : -1;
}
bool CyGame::isForcedControl(int /*ForceControlTypes*/ eIndex)
{
	return m_pGame ? m_pGame->isForcedControl((ForceControlTypes)eIndex) : -1;
}
int CyGame::getUnitCreatedCount(int /*UnitTypes*/ eIndex)
{
	return m_pGame ? m_pGame->getUnitCreatedCount((UnitTypes)eIndex) : -1;
}
int CyGame::getUnitClassCreatedCount(int /*UnitClassTypes*/ eIndex)
{
	return m_pGame ? m_pGame->getUnitClassCreatedCount((UnitClassTypes)eIndex) : -1;
}
int CyGame::getBuildingClassCreatedCount(int /*BuildingClassTypes*/ eIndex)
{
	return m_pGame ? m_pGame->getBuildingClassCreatedCount((BuildingClassTypes) eIndex) : -1;
}
bool CyGame::isVictoryValid(int /*VictoryTypes*/ eIndex)
{
	return m_pGame ? m_pGame->isVictoryValid((VictoryTypes)eIndex) : false;
}
bool CyGame::isSpecialUnitValid(int /*SpecialUnitTypes*/ eSpecialUnitType)
{
	return m_pGame ? m_pGame->isSpecialUnitValid((SpecialUnitTypes)eSpecialUnitType) : false;
}
void CyGame::makeSpecialUnitValid(int /*SpecialUnitTypes*/ eSpecialUnitType)
{
	if (m_pGame)
		pointer(CREATE_ASSERT_DATA)->makeSpecialUnitValid((SpecialUnitTypes) eSpecialUnitType);
}
bool CyGame::isSpecialBuildingValid(int /*SpecialBuildingTypes*/ eIndex)
{
	return m_pGame ? m_pGame->isSpecialBuildingValid((SpecialBuildingTypes)eIndex) : false;
}
void CyGame::makeSpecialBuildingValid(int /*SpecialBuildingTypes*/ eIndex)
{
	if (m_pGame)
		pointer(CREATE_ASSERT_DATA)->makeSpecialBuildingValid((SpecialBuildingTypes) eIndex);
}

// R&R, ray, Goody Enhancement - START
bool CyGame::isUniqueGoodyValid(int /*GoodyTypes*/ eIndex)
{
	return m_pGame ? m_pGame->isUniqueGoodyValid((GoodyTypes)eIndex) : false;
}
void CyGame::setUniqueGoodyValid(int /*GoodyTypes*/ eIndex, bool bValid)
{
	if (m_pGame)
		pointer(CREATE_ASSERT_DATA)->setUniqueGoodyValid((GoodyTypes) eIndex, bValid);
}
// R&R, ray, Goody Enhancement

bool CyGame::isInAdvancedStart()
{
	return m_pGame ? m_pGame->isInAdvancedStart() : false;
}
std::string CyGame::getScriptData() const
{
	return m_pGame ? m_pGame->getScriptData() : "";
}
void CyGame::setScriptData(std::string szNewValue)
{
	if (m_pGame)
		((CvGame*)m_pGame)->setScriptData(szNewValue);
}
void CyGame::setName(char const* szNewValue)
{
	if (m_pGame)
		pointer(CREATE_ASSERT_DATA)->setName(szNewValue);
}
std::wstring CyGame::getName()
{
	return m_pGame ? m_pGame->getName() : "";
}
int CyGame::getIndexAfterLastDeal()
{
	return m_pGame ? m_pGame->getIndexAfterLastDeal() : -1;
}
int CyGame::getNumDeals()
{
	return m_pGame ? m_pGame->getNumDeals() : -1;
}
CyDeal* CyGame::getDeal(int iID)
{
	if (m_pGame)
	{
		return new CyDeal(pointer(CREATE_ASSERT_DATA)->getDeal(iID));
	}
	else
	{
		return NULL;
	}
}
CyDeal* CyGame::addDeal()
{
	if (m_pGame)
	{
		return new CyDeal(pointer(CREATE_ASSERT_DATA)->addDeal());
	}
	else
	{
		return NULL;
	}
}
void CyGame::deleteDeal(int iID)
{
	if (m_pGame)
	{
		pointer(CREATE_ASSERT_DATA)->deleteDeal(iID);
	}
}
CvRandom& CyGame::getMapRand()
{
	FAssert(m_pGame);
	return (pointer(CREATE_ASSERT_DATA)->getMapRand());
}
int CyGame::getMapRandNum(int iNum, char const* pszLog)
{
	return m_pGame ? pointer(CREATE_ASSERT_DATA)->getMapRandNum(iNum, pszLog) : -1;
}
CvRandom& CyGame::getSorenRand()
{
	FAssert(m_pGame);
	return (pointer(CREATE_ASSERT_DATA)->getSorenRand());
}
int CyGame::getSorenRandNum(int iNum, char const* pszLog)
{
	return m_pGame ? pointer(CREATE_ASSERT_DATA)->getSorenRandNum(iNum, pszLog) : -1;
}
int CyGame::calculateSyncChecksum()
{
	return m_pGame ? m_pGame->calculateSyncChecksum(NULL) : -1;
}
int CyGame::calculateOptionsChecksum()
{
	return m_pGame ? m_pGame->calculateOptionsChecksum() : -1;
}
// JS - can't access protected member declared in class CvGame
bool CyGame::GetWorldBuilderMode() const				// remove once CvApp is exposed
{
	return gDLL->GetWorldBuilderMode();
}
bool CyGame::isPitbossHost() const				// remove once CvApp is exposed
{
	return gDLL->IsPitbossHost();
}
int CyGame::getCurrentLanguage() const				// remove once CvApp is exposed
{
	// Used by the language dropdown menu in game option GUI (exe hardcoded)
	// 

	for (int i = 0; i < CvGameText::getNumLanguagesStatic(); ++i)
	{
		if (CvGameText::getLanguageAtIndex(i) == gDLL->getCurrentLanguage())
		{
			return i;
		}
	}
	// We normally won't end up here, but switching to another mod or manual changing xml/ini might make it possible.
	// Since we need to return something, just use the first language.
	return 0;
}
void CyGame::setCurrentLanguage(int iNewLanguage)			// remove once CvApp is exposed
{
	// The user selected a new language form the options menu (which is inside the exe)
	
	// First tell CvGameText that a new language is selected.
	// The reason is explained in CvGameText::getNumLanguages()
	CvGameText::setChangeLanguage();
	// Convert the menu index to the index used in the filesystem/ini file and store this value.
	gDLL->setCurrentLanguage(CvGameText::getLanguageAtIndex(iNewLanguage));

	// clean up unused strings
	GC.cleanInfoStrings();
}
int CyGame::getReplayMessageTurn(int i) const
{
	return (NULL != m_pGame ? m_pGame->getReplayMessageTurn(i) : -1);
}
ReplayMessageTypes CyGame::getReplayMessageType(int i) const
{
	return (NULL != m_pGame ? m_pGame->getReplayMessageType(i) : NO_REPLAY_MESSAGE);
}
int CyGame::getReplayMessagePlotX(int i) const
{
	return (NULL != m_pGame ? m_pGame->getReplayMessagePlotX(i) : -1);
}
int CyGame::getReplayMessagePlotY(int i) const
{
	return (NULL != m_pGame ? m_pGame->getReplayMessagePlotY(i) : -1);
}
int CyGame::getReplayMessagePlayer(int i) const
{
	return (NULL != m_pGame ? m_pGame->getReplayMessagePlayer(i) : -1);
}
ColorTypes CyGame::getReplayMessageColor(int i) const
{
	return (NULL != m_pGame ? m_pGame->getReplayMessageColor(i) : NO_COLOR);
}
std::wstring CyGame::getReplayMessageText(int i) const
{
	return (NULL != m_pGame ? m_pGame->getReplayMessageText(i) : L"");
}




int CyGame::getMiddleClickX() const
{
	return m_pGame ? m_pGame->getMiddleClickX() : -1;
}

int CyGame::getMiddleClickY() const
{
	return m_pGame ? m_pGame->getMiddleClickY() : -1;
}

bool CyGame::takeMiddleClick()
{
	if (m_pGame)
	{
		return pointer(CREATE_ASSERT_DATA)->takeMiddleClick();
	}
	return false;
}



// WTP: the cursor goes to a place of the game window (the nested tooltips take the cursor along when their windows jump to a waypoint)
void CyGame::setCursorClient(int iX, int iY) const
{
	HWND hWnd = GetForegroundWindow();
	DWORD iProcess = 0;
	if (hWnd == NULL || GetWindowThreadProcessId(hWnd, &iProcess) == 0 || iProcess != GetCurrentProcessId())
	{
		return;
	}
	POINT pt;
	pt.x = iX;
	pt.y = iY;
	if (ClientToScreen(hWnd, &pt))
	{
		SetCursorPos(pt.x, pt.y);
	}
}


// WTP: the last help text of a widget of the interface (see CvDLLWidgetData::parseHelp)
extern CvWString wtpGetWidgetHelpText();
extern int wtpGetWidgetHelpCount();
extern int wtpGetWidgetHelpType();
extern void wtpSetHideGameHelp(bool b);
extern void wtpSetInternalHelp(bool b);
extern void wtpSetHideYieldHelp(bool b);
extern void wtpSetPopupCenter(bool bNewValue); // (CvDLLButtonPopup.cpp)
extern void wtpPopupCenterTick();
extern bool wtpIsDiplomacyUp();
std::wstring CyGame::getWidgetHelpText() const
{
	return std::wstring(wtpGetWidgetHelpText().GetCString());
}
int CyGame::getWidgetHelpCount() const
{
	return wtpGetWidgetHelpCount();
}
int CyGame::getWidgetHelpType() const
{
	return wtpGetWidgetHelpType();
}
std::wstring CyGame::getWidgetHelpFor(int eWidgetType, int iData1, int iData2, bool bOption) const
{
	// the same text the game gets from CvDLLWidgetData::parseHelp for this widget; asked for inside the Python help callback, so that the
	// own tooltip window is made before the game shows its own tooltip (changing the screen afterwards makes the game tooltip disappear)
	CvWidgetDataStruct widgetData;
	widgetData.m_iData1 = iData1;
	widgetData.m_iData2 = iData2;
	widgetData.m_bOption = bOption;
	widgetData.m_eWidgetType = (WidgetTypes)eWidgetType;
	CvWStringBuffer szBuffer;
	wtpSetInternalHelp(true);
	CvDLLWidgetData::getInstance().parseHelp(szBuffer, widgetData);
	wtpSetInternalHelp(false);
	return std::wstring(szBuffer.getCString());
}

std::wstring CyGame::getCityBarHelpFor(int iPlayer, int iCityID) const
{
	// the text that the game shows when the cursor is on the banner of the city (CvGameTextMgr::setCityBarHelp); only for cities of a player
	if (iPlayer < 0 || iPlayer >= MAX_PLAYERS)
	{
		return std::wstring();
	}
	CvCity* pCity = GET_PLAYER((PlayerTypes)iPlayer).getCity(iCityID);
	if (pCity == NULL)
	{
		return std::wstring();
	}
	CvWStringBuffer szBuffer;
	GAMETEXT.setCityBarHelp(szBuffer, pCity);
	return std::wstring(szBuffer.getCString());
}

bool CyGame::isDiplomacyUp() const
{
	return wtpIsDiplomacyUp();
}

void CyGame::wtpRefreshWeatherSymbols()
{
	CvMap& kMap = GC.getMap();
	for (int iI = 0; iI < kMap.numPlotsINLINE(); ++iI)
	{
		CvPlot* pPlot = kMap.plotByIndexINLINE(iI);
		if (pPlot != NULL && pPlot->getFeatureType() != NO_FEATURE && GC.getFeatureInfo(pPlot->getFeatureType()).isGeneratedEveryRound())
		{
			pPlot->updateFeatureSymbolVisibility();
		}
	}
}

// WTP: the production choice window (python, drawn on the main interface, not a popup) gives way to the popups and diplomacy screens of the
// turn: as the old popup of the production did, it comes after them. True while a popup or a diplomacy screen is up, or one waits in the
// queues of the active player (diplomacy, popups other than the production choices and the python screens).
bool CyGame::wtpIsOtherPopupPending() const
{
	// (isPopupQueued: the popups the game has taken from the queue of the player and not shown yet, also the production choices: their
	// windows come when they are all through)
	if (gDLL->getInterfaceIFace()->isPopupUp() || gDLL->getInterfaceIFace()->isPopupQueued() || gDLL->isDiplomacy() || gDLL->isMPDiplomacyScreenUp())
	{
		return true;
	}
	const PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
	if (ePlayer == NO_PLAYER)
	{
		return false;
	}
	const CvPlayer& kPlayer = GET_PLAYER(ePlayer);
	if (!kPlayer.getDiplomacy().empty())
	{
		return true;
	}
	const CvPopupQueue& kPopups = kPlayer.getPopups();
	for (CvPopupQueue::const_iterator it = kPopups.begin(); it != kPopups.end(); ++it)
	{
		const CvPopupInfo* pInfo = *it;
		if (pInfo != NULL && pInfo->getButtonPopupType() != BUTTONPOPUP_CHOOSEPRODUCTION && pInfo->getButtonPopupType() != BUTTONPOPUP_PYTHON_SCREEN)
		{
			return true;
		}
	}
	return false;
}

void CyGame::setHideGameHelp(bool bNewValue)
{
	wtpSetHideGameHelp(bNewValue);
}

void CyGame::setPopupCenter(bool bNewValue)
{
	wtpSetPopupCenter(bNewValue);
}

void CyGame::updatePopupCenter()
{
	wtpPopupCenterTick();
}

void CyGame::setHideYieldHelp(bool bNewValue)
{
	wtpSetHideYieldHelp(bNewValue);
}



int CyGame::getNumHudMessages() const
{
	return WtpHudMessages::getNum();
}
std::wstring CyGame::getHudMessageText(int i) const
{
	return std::wstring(WtpHudMessages::getText(i).GetCString());
}
int CyGame::getHudMessageX(int i) const
{
	return WtpHudMessages::getX(i);
}
int CyGame::getHudMessageY(int i) const
{
	return WtpHudMessages::getY(i);
}
void CyGame::addHudMessage(std::wstring szText, bool bPriority) const
{
	if (bPriority)
	{
		WtpHudMessages::addTop(CvWString(szText));
		return;
	}
	WtpHudMessages::add(CvWString(szText), -1, -1);
}

void CyGame::addMessage(int iPlayer, bool bForce, int iLength, std::wstring szString, std::string szSound, int eType, std::string szIcon, int eFlashColor,
	int iFlashX, int iFlashY, bool bShowOffScreenArrows, bool bShowOnScreenArrows) const
{
	if (iPlayer < 0 || iPlayer >= MAX_PLAYERS)
	{
		return;
	}
	gDLL->getInterfaceIFace()->addPlayerMessage((PlayerTypes)iPlayer, bForce, iLength, CvWString(szString), Coordinates(iFlashX, iFlashY),
		szSound.empty() ? NULL : szSound.c_str(), (InterfaceMessageTypes)eType, szIcon.empty() ? NULL : szIcon.c_str(), (ColorTypes)eFlashColor,
		bShowOffScreenArrows, bShowOnScreenArrows);
}

int CyGame::getNumHudPriority() const
{
	return WtpHudMessages::getNumPriority();
}

int CyGame::getNumHudPriorityPrevious() const
{
	return WtpHudMessages::getNumPriorityPrevious();
}

int CyGame::getNumHudMessagesPrevious() const
{
	return WtpHudMessages::getNumPrevious();
}
std::wstring CyGame::getHudMessagePreviousText(int i) const
{
	return std::wstring(WtpHudMessages::getPreviousText(i).GetCString());
}
int CyGame::getHudMessagePreviousX(int i) const
{
	return WtpHudMessages::getPreviousX(i);
}
int CyGame::getHudMessagePreviousY(int i) const
{
	return WtpHudMessages::getPreviousY(i);
}





void CyGame::openDomesticMarket(int iCityID) const
{
	CvCity* pCity = GET_PLAYER(GC.getGameINLINE().getActivePlayer()).getCity(iCityID);
	if (pCity != NULL)
	{
		CvPopupInfo* pInfo = new CvPopupInfo(BUTTONPOPUP_DOMESTIC_MARKET, iCityID);
		gDLL->getInterfaceIFace()->addPopup(pInfo, NO_PLAYER, true);
	}
}

uint CyGame::getNumReplayMessages() const
{
	return (NULL != m_pGame ? m_pGame->getNumReplayMessages() : 0);
}
CyReplayInfo* CyGame::getReplayInfo() const
{
	return (NULL != m_pGame ? (new CyReplayInfo(m_pGame->getReplayInfo())) : NULL);
}
void CyGame::saveReplay(int iPlayer)
{
	if (m_pGame)
	{
		pointer(CREATE_ASSERT_DATA)->saveReplay((PlayerTypes)iPlayer);
	}
}
void CyGame::addPlayer(int eNewPlayer, int eLeader, int eCiv)
{
	if (m_pGame)
	{
		pointer(CREATE_ASSERT_DATA)->addPlayer((PlayerTypes)eNewPlayer, (LeaderHeadTypes)eLeader, (CivilizationTypes)eCiv);
	}
}
void CyGame::setPlotExtraYield(int iX, int iY, int /*YieldTypes*/ eYield, int iExtraYield)
{
	if (m_pGame)
	{
		pointer(CREATE_ASSERT_DATA)->setPlotExtraYield(iX, iY, (YieldTypes)eYield, iExtraYield);
	}
}
bool CyGame::isCivEverActive(int /*CivilizationTypes*/ eCivilization)
{
	return (NULL != m_pGame ? m_pGame->isCivEverActive((CivilizationTypes)eCivilization) : false);
}
bool CyGame::isLeaderEverActive(int /*LeaderHeadTypes*/ eLeader)
{
	return (NULL != m_pGame ? m_pGame->isLeaderEverActive((LeaderHeadTypes)eLeader) : false);
}
bool CyGame::isUnitEverActive(int /*UnitTypes*/ eUnit)
{
	return (NULL != m_pGame ? m_pGame->isUnitEverActive((UnitTypes)eUnit) : false);
}
bool CyGame::isBuildingEverActive(int /*BuildingTypes*/ eBuilding)
{
	return (NULL != m_pGame ? m_pGame->isBuildingEverActive((BuildingTypes)eBuilding) : false);
}
bool CyGame::isEventActive(int /*EventTriggerTypes*/ eTrigger)
{
	return (NULL != m_pGame ? m_pGame->isEventActive((EventTriggerTypes)eTrigger) : false);
}
int /*TeamTypes*/ CyGame::getFatherTeam(int /*FatherTypes*/ eFather)
{
	return (NULL != m_pGame ? m_pGame->getFatherTeam((FatherTypes)eFather) : -1);
}
int CyGame::getFatherGameTurn(int /*FatherTypes*/ eFather)
{
	return (NULL != m_pGame ? m_pGame->getFatherGameTurn((FatherTypes)eFather) : -1);
}
void CyGame::setFatherTeam(int /*FatherTypes*/ eFather, int /*TeamTypes*/ eTeam)
{
	if (m_pGame)
	{
		pointer(CREATE_ASSERT_DATA)->setFatherTeam(CREATE_ASSERT_DATA, (FatherTypes) eFather, (TeamTypes) eTeam);
	}
}
int CyGame::getFatherCategoryPosition(int /*FatherTypes*/ eFather)
{
	return (NULL != m_pGame ? m_pGame->getFatherCategoryPosition((FatherTypes)eFather) : -1);
}

// R&R, ray, Correct Geographical Placement of Natives - START
bool CyGame::isWBNorthAmericanNative()
{
	return (NULL != m_pGame ? m_pGame->isWBNorthAmericanNative() : -1);
}

void CyGame::setWBNorthAmericanNative(bool bValue)
{
	if (m_pGame)
	{
		pointer(CREATE_ASSERT_DATA)->setWBNorthAmericanNative(bValue);
	}
}

bool CyGame::isWBSouthAmericanNative()
{
	return (NULL != m_pGame ? m_pGame->isWBSouthAmericanNative() : -1);
}

void CyGame::setWBSouthAmericanNative(bool bValue)
{
	if (m_pGame)
	{
		pointer(CREATE_ASSERT_DATA)->setWBSouthAmericanNative(bValue);
	}
}

bool CyGame::isWBCentralAmericanNative()
{
	return (NULL != m_pGame ? m_pGame->isWBCentralAmericanNative() : -1);
}

void CyGame::setWBCentralAmericanNative(bool bValue)
{
	if (m_pGame)
	{
		pointer(CREATE_ASSERT_DATA)->setWBCentralAmericanNative(bValue);
	}
}
// R&R, ray, Correct Geographical Placement of Natives - END

// < JAnimals Mod Start >
int /*PlayerTypes*/ CyGame::getBarbarianPlayer()
{
	return (NULL != m_pGame ? m_pGame->getBarbarianPlayer() : -1);
}

bool CyGame::hasBarbarianPlayer()
{
	return (NULL != m_pGame ? m_pGame->hasBarbarianPlayer() : false);
}

void CyGame::setBarbarianPlayer(int /*PlayerTypes*/ eNewValue)
{
	if (m_pGame)
	{
		pointer(CREATE_ASSERT_DATA)->setBarbarianPlayer((PlayerTypes) eNewValue);
	}
}

bool CyGame::isBarbarianPlayer(int /*PlayerTypes*/ ePlayer)
{
	return (NULL != m_pGame ? m_pGame->isBarbarianPlayer((PlayerTypes) ePlayer) : false);
}

int /*PlayerTypes*/ CyGame::getNextPlayerType()
{
	return (NULL != m_pGame ? m_pGame->getNextPlayerType() : -1);
}
// < JAnimals Mod End >


// R&R, ray, the Church - START
int /*PlayerTypes*/ CyGame::getChurchPlayer()
{
	return (NULL != m_pGame ? m_pGame->getChurchPlayer() : -1);
}

bool CyGame::hasChurchPlayer()
{
	return (NULL != m_pGame ? m_pGame->hasChurchPlayer() : false);
}

void CyGame::setChurchPlayer(int /*PlayerTypes*/ eNewValue)
{
	if (m_pGame)
	{
		pointer(CREATE_ASSERT_DATA)->setChurchPlayer((PlayerTypes) eNewValue);
	}
}

bool CyGame::isChurchPlayer(int /*PlayerTypes*/ ePlayer)
{
	return (NULL != m_pGame ? m_pGame->isChurchPlayer((PlayerTypes) ePlayer) : false);
}
// R&R, ray, the Church - END

// WTP: the mouse wheel for the python windows (import / export, amount dialog, nested tooltips): the window procedure of the game window is replaced while the window is open,
// the wheel messages are counted (and not passed on: the map does not zoom), everything else goes to the original procedure
#ifndef WM_MOUSEWHEEL
#define WM_MOUSEWHEEL 0x020A
#endif
#ifndef WHEEL_DELTA
#define WHEEL_DELTA 120
#endif
static HWND s_hWheelWnd = NULL;
static WNDPROC s_pOldWheelProc = NULL;
static LONG s_iWheelDelta = 0;

static LRESULT CALLBACK wtpWheelProc(HWND hWnd, UINT uMsg, WPARAM wParam, LPARAM lParam)
{
	if (uMsg == WM_MOUSEWHEEL)
	{
		s_iWheelDelta += (short)HIWORD(wParam);
		return 0;
	}
	return CallWindowProc(s_pOldWheelProc, hWnd, uMsg, wParam, lParam);
}

void CyGame::setWheelCapture(bool bOn) const
{
	if (bOn)
	{
		if (s_hWheelWnd != NULL)
		{
			return;
		}
		HWND hWnd = GetForegroundWindow();
		DWORD iProcess = 0;
		if (hWnd == NULL || GetWindowThreadProcessId(hWnd, &iProcess) == 0 || iProcess != GetCurrentProcessId())
		{
			return;
		}
		s_iWheelDelta = 0;
		s_pOldWheelProc = (WNDPROC)SetWindowLong(hWnd, GWL_WNDPROC, (LONG)wtpWheelProc);
		if (s_pOldWheelProc != NULL)
		{
			s_hWheelWnd = hWnd;
		}
	}
	else if (s_hWheelWnd != NULL)
	{
		// (only given back if nobody else has replaced the procedure meanwhile)
		if ((WNDPROC)GetWindowLong(s_hWheelWnd, GWL_WNDPROC) == wtpWheelProc)
		{
			SetWindowLong(s_hWheelWnd, GWL_WNDPROC, (LONG)s_pOldWheelProc);
		}
		s_hWheelWnd = NULL;
		s_pOldWheelProc = NULL;
		s_iWheelDelta = 0;
	}
}

int CyGame::takeWheelNotches() const
{
	const int iNotches = s_iWheelDelta / WHEEL_DELTA;
	s_iWheelDelta -= iNotches * WHEEL_DELTA;
	return iNotches;
}

bool CyGame::isCtrlKeyPressed() const
{
	return (GetAsyncKeyState(VK_CONTROL) & 0x8000) != 0;
}

bool CyGame::isShiftKeyPressed() const
{
	return (GetAsyncKeyState(VK_SHIFT) & 0x8000) != 0;
}

// WTP: the mouse position in the game window (the window is moved with the mouse)
static bool wtpGetCursor(POINT& pt)
{
	if (!GetCursorPos(&pt)) return false;
	HWND hWnd = GetForegroundWindow();
	if (hWnd == NULL || !ScreenToClient(hWnd, &pt)) return false;
	return true;
}

int CyGame::getCursorClientX() const
{
	POINT pt;
	return wtpGetCursor(pt) ? (int)pt.x : -1;
}

int CyGame::getCursorClientY() const
{
	POINT pt;
	return wtpGetCursor(pt) ? (int)pt.y : -1;
}






// WTP: the amount dialog (python, CvYieldAmountScreen) replaces the spin box popup of the transfer with the shift key: the same actions
// as CvDLLButtonPopup::handleSelectYieldAmountPopup (iData3: the command, or the player action in Europe / Africa / Port Royal)
void CyGame::sendYieldTransfer(int iUnitID, int iData3, int iYield, int iAmount, bool bPlayerAction) const
{
	const PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
	if (ePlayer == NO_PLAYER || iAmount <= 0 || iYield < 0 || iYield >= NUM_YIELD_TYPES)
	{
		return;
	}
	if (GET_PLAYER(ePlayer).getUnit(iUnitID) == NULL)
	{
		return;
	}
	if (bPlayerAction)
	{
		gDLL->sendPlayerAction(ePlayer, (PlayerActionTypes)iData3, iYield, iAmount, iUnitID);
	}
	else
	{
		gDLL->sendDoCommand(iUnitID, (CommandTypes)iData3, iYield, iAmount, false);
	}
}

// WTP: an arrow key is down (0: left, 1: right, 2: up, 3: down), asked directly from the keyboard: the harbor screens do not pass the
// arrow keys on to the key event of the game, the amount dialog is moved with them
bool CyGame::isArrowKeyPressed(int iDir) const
{
	static const int aiKeys[4] = { VK_LEFT, VK_RIGHT, VK_UP, VK_DOWN };
	if (iDir < 0 || iDir > 3)
	{
		return false;
	}
	HWND hWnd = GetForegroundWindow();
	DWORD iProcess = 0;
	if (hWnd == NULL || GetWindowThreadProcessId(hWnd, &iProcess) == 0 || iProcess != GetCurrentProcessId())
	{
		return false;
	}
	return (GetAsyncKeyState(aiKeys[iDir]) & 0x8000) != 0;
}

// WTP: a key is down (Windows virtual key code), asked directly from the keyboard: the harbor screens send a key as
// NOTIFY_CHARACTER again in every frame while it is held, the amount dialog counts a press only once until it is released
bool CyGame::isVirtualKeyPressed(int iVirtualKey) const
{
	if (iVirtualKey <= 0 || iVirtualKey > 0xFE)
	{
		return false;
	}
	HWND hWnd = GetForegroundWindow();
	DWORD iProcess = 0;
	if (hWnd == NULL || GetWindowThreadProcessId(hWnd, &iProcess) == 0 || iProcess != GetCurrentProcessId())
	{
		return false;
	}
	return (GetAsyncKeyState(iVirtualKey) & 0x8000) != 0;
}

// WTP: the amount of goods of a diplomacy deal (the same as CvDLLButtonPopup::handleSelectYieldAmountPopup does)
void CyGame::sendDiploYieldAmount(int iYield, int iAmount, int iFromPlayer) const
{
	const PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
	if (ePlayer == NO_PLAYER || iAmount <= 0 || iYield < 0 || iYield >= NUM_YIELD_TYPES || iFromPlayer < 0 || iFromPlayer >= MAX_PLAYERS)
	{
		return;
	}
	gDLL->sendPlayerAction(ePlayer, PLAYER_ACTION_SET_DIPLO_YIELD_AMOUNT, iYield, iAmount, iFromPlayer);
	gDLL->updateDiplomacyAttitude(true);
}



// WTP: diplomacy screen, option "where is their nearest settlement?" (CvDiplomacy.py): is there a settlement to name, and the message with it
extern bool wtpDiplomacyPlaceAvailable(int iPlayer);
extern void wtpDiplomacyShowPlace(int iPlayer);
extern void wtpDiplomacyShowEnemy(int iEnemyTeam);

bool CyGame::diplomacyPlaceAvailable(int iPlayer) const
{
	return wtpDiplomacyPlaceAvailable(iPlayer);
}

void CyGame::diplomacyShowPlace(int iPlayer) const
{
	wtpDiplomacyShowPlace(iPlayer);
}

void CyGame::diplomacyShowEnemy(int iEnemyTeam) const
{
	wtpDiplomacyShowEnemy(iEnemyTeam);
}
