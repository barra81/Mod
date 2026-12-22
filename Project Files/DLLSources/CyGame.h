#pragma once
#ifndef CyGame_h
#define CyGame_h
//
// Python wrapper class for CvGame
// SINGLETON
// updated 6-5
//#include "CvEnums.h"
class CvGame;
class CvGameAI;
class CyCity;
class CvRandom;
class CyDeal;
class CyReplayInfo;
class CyPlot;
class CyGame
{
	CvGame* pointer(AssertCallerData);
public:
	CyGame();
	CyGame(CvGame* pGame);			// Call from C++
	CyGame(CvGameAI* pGame);			// Call from C++;

	// R&R, ray, Correct Geographical Placement of Natives - START
	bool isWBNorthAmericanNative();
	void setWBNorthAmericanNative(bool bValue);
	bool isWBSouthAmericanNative();
	void setWBSouthAmericanNative(bool bValue);
	bool isWBCentralAmericanNative();
	void setWBCentralAmericanNative(bool bValue);
	// R&R, ray, Correct Geographical Placement of Natives - END

	bool isNone() { return (m_pGame==NULL); }
	void doCloseCityScreenOnMiddleMouse();
	void updateScore(bool bForce);
	void cycleCities(bool bForward, bool bAdd);
	void cycleSelectionGroups(bool bClear, bool bForward);
	bool cyclePlotUnits(CyPlot* pPlot, bool bForward, bool bAuto, int iCount);
	void selectionListMove(CyPlot* pPlot, bool bAlt, bool bShift, bool bCtrl);
	void selectionListGameNetMessage(int eMessage, int iData2, int iData3, int iData4, int iFlags, bool bAlt, bool bShift);
	void selectedCitiesGameNetMessage(int eMessage, int iData2, int iData3, int iData4, bool bOption, bool bAlt, bool bShift, bool bCtrl);
	void cityPushOrder(CyCity* pCity, OrderTypes eOrder, int iData, bool bAlt, bool bShift, bool bCtrl);
	int getSymbolID(int iSymbol);
	int getProductionPerPopulation(int /*HurryTypes*/ eHurry);
	int getAdjustedPopulationPercent(int /*VictoryTypes*/ eVictory);
	int getAdjustedLandPercent(int /* VictoryTypes*/ eVictory);
	int countCivPlayersAlive();
	int countCivPlayersEverAlive();
	int countCivTeamsAlive();
	int countCivTeamsEverAlive();
	int countHumanPlayersAlive();
	int countHumanPlayersEverAlive();
	int countTotalCivPower();
	int getImprovementUpgradeTime(int /* ImprovementTypes*/ eImprovement);
	int /* EraTypes */ getCurrentEra();
	int getActiveTeam();
	int /* CivilizationTypes */ getActiveCivilizationType();
	bool isNetworkMultiPlayer();
	bool isGameMultiPlayer();
	bool isTeamGame();
	bool isModem();
	void setModem(bool bModem);
	void reviveActivePlayer();
	int getNumHumanPlayers();
	int getGameTurn();
	int getWtpTurnBlocks() const; // WTP: finished measurements of the turn change time (this run of the game)
	int getWtpLastTurnMs() const; // WTP: time of the last turn change without animated fights (ms)
	int getWtpLastTurnNo() const; // WTP: game turn of that measurement
	void setGameTurn(int iNewValue);
	int getTurnYear(int iGameTurn);
	int getGameTurnYear();
	int getElapsedGameTurns();
	int getMaxTurns() const;
	void setMaxTurns(int iNewValue);
	void changeMaxTurns(int iChange);
	int getMaxCityElimination() const;
	void setMaxCityElimination(int iNewValue);
	int getNumAdvancedStartPoints() const;
	void setNumAdvancedStartPoints(int iNewValue);
	int getStartTurn() const;
	int getStartYear() const;
	void setStartYear(int iNewValue);
	int getEstimateEndTurn() const;
	std::string getModVersion() const; // WTP: the revision of the build (szGitVersion), for the tooltip of the date
	std::string getModBuildDate() const; // WTP: date and time of the build
	void setEstimateEndTurn(int iNewValue);
	int getTurnSlice() const;
	int getMinutesPlayed() const;
	int getTargetScore() const;
	int /*TurnTimerTypes*/ getTurnTimerType() const;
	int getNumGameTurnActive();
	int countNumHumanGameTurnActive();
	int getNumCities();
	int getTotalPopulation();
	int getMaxPopulation() const;
	int getMaxLand() const;
	int getMaxFather() const;
	int getInitPopulation() const;
	int getInitLand() const;
	int getInitFather() const;
	int getAIAutoPlay() const;
	void setAIAutoPlay(int iNewValue);
	bool isScoreDirty() const;
	void setScoreDirty(bool bNewValue);
	bool isDebugMode() const;
	void toggleDebugMode();
	void setMapClickMode(bool bNewValue); // WTP
	int getPitbossTurnTime();
	void setPitbossTurnTime(int iHours);
	bool isHotSeat();
	bool isPbem();
	bool isPitboss();
	bool isSimultaneousTeamTurns();
	bool isFinalInitialized();
	int /*PlayerTypes*/ getActivePlayer();
	void setActivePlayer(int /*PlayerTypes*/ eNewValue, bool bForceHotSeat);
	int getPausePlayer();
	bool isPaused();
	int getBestLandUnitCombat();
	int /*TeamTypes*/ getWinner();
	int /*VictoryTypes*/ getVictory();
	void setWinner(int /*TeamTypes*/ eNewWinner, int /*VictoryTypes*/ eNewVictory);
	int /*GameStateTypes*/ getGameState();
	int /*HandicapTypes*/ getHandicapType();
	CalendarTypes getCalendar() const;
	int /*EraTypes*/ getStartEra();
	int /*GameSpeedTypes*/ getGameSpeedType();
	int getCargoYieldCapacity();
	/*PlayerTypes*/ int getRankPlayer(int iRank);
	int getPlayerScore(int /*PlayerTypes*/ iIndex);
	int /*TeamTypes*/ getRankTeam(int iRank);
	int getTeamRank(int /*TeamTypes*/ iIndex);
	int getTeamScore(int /*TeamTypes*/ iIndex);
	bool isOption(int /*GameOptionTypes*/ eIndex);
	void setOption(int /*GameOptionTypes*/ eIndex, bool bEnabled);
	bool isMPOption(int /*MultiplayerOptionTypes*/ eIndex);
	bool isForcedControl(int /*ForceControlTypes*/ eIndex);
	int getUnitCreatedCount(int /*UnitTypes*/ eIndex);
	int getUnitClassCreatedCount(int /*UnitClassTypes*/ eIndex);
	int getBuildingClassCreatedCount(int /*BuildingClassTypes*/ eIndex);
	bool isVictoryValid(int /*VictoryTypes*/ eIndex);
	bool isSpecialUnitValid(int /*SpecialUnitTypes*/ eSpecialUnitType);
	void makeSpecialUnitValid(int /*SpecialUnitTypes*/ eSpecialUnitType);
	bool isSpecialBuildingValid(int /*SpecialBuildingTypes*/ eIndex);
	void makeSpecialBuildingValid(int /*SpecialBuildingTypes*/ eIndex);
	bool isUniqueGoodyValid(int /*GoodyTypes*/ eIndex); // R&R, ray, Goody Enhancement
	void setUniqueGoodyValid(int /*GoodyTypes*/ eIndex, bool bValid); // R&R, ray, Goody Enhancement
	bool isInAdvancedStart();
	std::string getScriptData() const;
	void setScriptData(std::string szNewValue);
	void setName(char const* szName);
	std::wstring getName();
	int getIndexAfterLastDeal();
	int getNumDeals();
	CyDeal* getDeal(int iID);
	CyDeal* addDeal();
	void deleteDeal(int iID);
	CvRandom& getMapRand();
	int getMapRandNum(int iNum, char const* pszLog);
	CvRandom& getSorenRand();
	int getSorenRandNum(int iNum, char const* pszLog);
	int calculateSyncChecksum();
	int calculateOptionsChecksum();
	bool GetWorldBuilderMode() const;				// remove once CvApp is exposed
	bool isPitbossHost() const;				// remove once CvApp is exposed
	int getCurrentLanguage() const;				// remove once CvApp is exposed
	void setCurrentLanguage(int iNewLanguage);				// remove once CvApp is exposed
	int getReplayMessageTurn(int i) const;
	ReplayMessageTypes getReplayMessageType(int i) const;
	int getReplayMessagePlotX(int i) const;
	int getReplayMessagePlotY(int i) const;
	int getReplayMessagePlayer(int i) const;
	ColorTypes getReplayMessageColor(int i) const;
	std::wstring getReplayMessageText(int i) const;
	void setCursorClient(int iX, int iY) const; // WTP: puts the cursor on a place of the game window
	int getMiddleClickX() const; // WTP: where the cursor was at the last wheel click
	int getMiddleClickY() const;
	bool takeMiddleClick(); // WTP: was the mouse wheel clicked (frozen tooltip: jump to the waypoint)?
	std::wstring getWidgetHelpText() const; // WTP: the last help text the game asked for (widget under the cursor)
	int getWidgetHelpCount() const; // WTP: counts the help requests (a change means a new request)
	int getWidgetHelpType() const; // WTP: widget type of the last help request
	std::wstring getWidgetHelpFor(int eWidgetType, int iData1, int iData2, bool bOption) const; // WTP: the help text of a widget (as parseHelp makes it)
	std::wstring getCityBarHelpFor(int iPlayer, int iCityID) const; // WTP: the tooltip text of the banner of a city (tooltip of the cities list)
	bool isDiplomacyUp() const; // WTP: is a diplomacy screen open
	bool wtpIsOtherPopupPending() const; // WTP: a popup or a diplomacy screen is up or waits for the active player (the production choice window waits for it)
	void wtpRefreshWeatherSymbols(); // WTP: the weather features shown / hidden again (city screen up or not, CvPlot::updateFeatureSymbolVisibility)
	void setPopupCenter(bool bNewValue); // WTP: option: the popups are moved from the top right to the middle of the screen
	void updatePopupCenter(); // WTP: the same, called in every frame
	void setHideYieldHelp(bool bNewValue); // WTP: no game help for the goods pictures of the import / export window in the city screen (own tooltip)
	void setHideGameHelp(bool bNewValue); // WTP: no game help text for HUD elements while the diplomacy screen is open (own tooltip on)
	uint getNumReplayMessages() const;
	// WTP: the messages of the turn for the message panel of the main interface
	int getNumHudMessages() const;
	std::wstring getHudMessageText(int i) const;
	int getHudMessageX(int i) const;
	int getHudMessageY(int i) const;
	int getNumHudMessagesPrevious() const;
	int getNumHudPriority() const;
	void addHudMessage(std::wstring szText, bool bPriority) const; // WTP: a message of the Python code for the message panel (priority: at the top)
	// WTP: the same as CyInterface().addMessage, but through the DLL: the message panel gets the message (CyInterface goes to the exe directly)
	void addMessage(int iPlayer, bool bForce, int iLength, std::wstring szString, std::string szSound, int eType, std::string szIcon, int eFlashColor,
		int iFlashX, int iFlashY, bool bShowOffScreenArrows, bool bShowOnScreenArrows) const;
	int getNumHudPriorityPrevious() const;
	std::wstring getHudMessagePreviousText(int i) const;
	int getHudMessagePreviousX(int i) const;
	int getHudMessagePreviousY(int i) const;
	void openDomesticMarket(int iCityID) const; // WTP: opens the domestic market popup of a city
	CyReplayInfo* getReplayInfo() const;
	void saveReplay(int iPlayer);
	void addPlayer(int /*PlayerTypes*/ eNewPlayer, int /*LeaderHeadTypes*/ eLeader, int /*CivilizationTypes*/ eCiv);
	void setPlotExtraYield(int iX, int iY, int /*YieldTypes*/ eYield, int iExtraYield);
	bool isCivEverActive(int /*CivilizationTypes*/ eCivilization);
	bool isLeaderEverActive(int /*LeaderHeadTypes*/ eLeader);
	bool isUnitEverActive(int /*UnitTypes*/ eUnit);
	bool isBuildingEverActive(int /*BuildingTypes*/ eBuilding);
	bool isEventActive(int /*EventTriggerTypes*/ eTrigger);
	int /*TeamTypes*/ getFatherTeam(int /*FatherTypes*/ eFather);
	int getFatherGameTurn(int /*FatherTypes*/ eFather);
	void setFatherTeam(int /*FatherTypes*/ eFather, int /*TeamTypes*/ eTeam);
	int getFatherCategoryPosition(int /*FatherTypes*/ eFather);
	// < JAnimals Mod Start >
	int /*PlayerTypes*/ getBarbarianPlayer();
	bool hasBarbarianPlayer();
	void setBarbarianPlayer(int /*PlayerTypes*/ eNewValue);
	bool isBarbarianPlayer(int /*PlayerTypes*/ ePlayer);
	int /*PlayerTypes*/ getNextPlayerType();
	// < JAnimals Mod End >
	// R&R, ray, the Church - START
	int /*PlayerTypes*/ getChurchPlayer();
	bool hasChurchPlayer();
	void setChurchPlayer(int /*PlayerTypes*/ eNewValue);
	bool isChurchPlayer(int /*PlayerTypes*/ ePlayer);
	// R&R, ray, the Church - END

	// WTP: helpers for the python windows: mouse wheel, cursor position, control / shift key
	void setWheelCapture(bool bOn) const; // the mouse wheel is collected (takeWheelNotches) instead of zooming the map
	int takeWheelNotches() const; // the notches of the wheel since the last call (positive: away from the user)
	bool isCtrlKeyPressed() const;
	bool isShiftKeyPressed() const; // is the shift key down
	int getCursorClientX() const; // mouse position in the game window (-1 if unknown)
	int getCursorClientY() const;
	bool diplomacyPlaceAvailable(int iPlayer) const; // WTP: diplomacy screen: is there a settlement of this player to name (known to the active team)
	void diplomacyShowEnemy(int iEnemyTeam) const; // WTP: diplomacy screen: the settlements of the possible enemy (request to join a war) blink too
	void diplomacyShowPlace(int iPlayer) const; // WTP: diplomacy screen: message with the nearest settlement of this player, blinking on the minimap

	// WTP: the amount dialog of the transfers (python)
	bool isArrowKeyPressed(int iDir) const; // 0: left, 1: right, 2: up, 3: down
	bool isVirtualKeyPressed(int iVirtualKey) const; // a Windows virtual key code (VK_...) is down
	void sendYieldTransfer(int iUnitID, int iData3, int iYield, int iAmount, bool bPlayerAction) const; // the amount dialog sends the transfer of goods
	void sendDiploYieldAmount(int iYield, int iAmount, int iFromPlayer) const; // the amount dialog sets the amount of goods of a diplomacy deal

protected:
	const CvGame* const m_pGame;
};
#endif	// #ifndef CyGame
