#pragma once

// utils.h

#ifndef CIV4_GAMECORE_UTILS_H
#define CIV4_GAMECORE_UTILS_H


//#include "CvStructs.h"
#include "CvGlobals.h"
#include "CvMap.h"

#include <map>

class CvPlot;
class CvCity;
class CvUnit;
class CvString;
class CvRandom;
class FAStarNode;
class FAStar;
class CvInfoBase;

#undef max
#undef min

//sign function taken from FirePlace - JW
template<class T> __forceinline T getSign( T x ) { return (( x < 0 ) ? T(-1) : x > 0 ? T(1) : T(0)); };

inline int coordDistance(int iFrom, int iTo, int iRange, bool bWrap)
{
	if (bWrap && (abs(iFrom - iTo) > (iRange / 2)))
	{
		return (iRange - abs(iFrom - iTo));
	}

	return abs(iFrom - iTo);
}

inline int wrapCoordDifference(int iDiff, int iRange, bool bWrap)
{
	if (bWrap)
	{
		if (iDiff > (iRange / 2))
		{
			return (iDiff - iRange);
		}
		else if (iDiff < -(iRange / 2))
		{
			return (iDiff + iRange);
		}
	}

	return iDiff;
}

inline int xDistance(int iFromX, int iToX)
{
	return coordDistance(iFromX, iToX, GC.getMap().getGridWidthINLINE(), GC.getMap().isWrapXINLINE());
}

inline int yDistance(int iFromY, int iToY)
{
	return coordDistance(iFromY, iToY, GC.getMap().getGridHeightINLINE(), GC.getMap().isWrapYINLINE());
}

inline int dxWrap(int iDX)
{
	return wrapCoordDifference(iDX, GC.getMap().getGridWidthINLINE(), GC.getMap().isWrapXINLINE());
}

inline int dyWrap(int iDY)
{
	return wrapCoordDifference(iDY, GC.getMap().getGridHeightINLINE(), GC.getMap().isWrapYINLINE());
}

// 4 | 4 | 3 | 3 | 3 | 4 | 4
// -------------------------
// 4 | 3 | 2 | 2 | 2 | 3 | 4
// -------------------------
// 3 | 2 | 1 | 1 | 1 | 2 | 3
// -------------------------
// 3 | 2 | 1 | 0 | 1 | 2 | 3
// -------------------------
// 3 | 2 | 1 | 1 | 1 | 2 | 3
// -------------------------
// 4 | 3 | 2 | 2 | 2 | 3 | 4
// -------------------------
// 4 | 4 | 3 | 3 | 3 | 4 | 4
//
// Returns the distance between plots according to the pattern above...
inline int plotDistance(int iX1, int iY1, int iX2, int iY2)
{
	int iDX;
	int iDY;

	iDX = xDistance(iX1, iX2);
	iDY = yDistance(iY1, iY2);

	return (std::max(iDX, iDY) + (std::min(iDX, iDY) / 2));
}

inline int plotDistance(Coordinates c1, Coordinates c2)
{
	const int iDX = xDistance(c1.x(), c2.x());
	const int iDY = yDistance(c1.y(), c2.y());

	return (std::max(iDX, iDY) + (std::min(iDX, iDY) / 2));
}

inline int plotDistance(CvPlot *p1, CvPlot *p2)
{
	return plotDistance(p1->coord(), p2->coord());
}


// 3 | 3 | 3 | 3 | 3 | 3 | 3
// -------------------------
// 3 | 2 | 2 | 2 | 2 | 2 | 3
// -------------------------
// 3 | 2 | 1 | 1 | 1 | 2 | 3
// -------------------------
// 3 | 2 | 1 | 0 | 1 | 2 | 3
// -------------------------
// 3 | 2 | 1 | 1 | 1 | 2 | 3
// -------------------------
// 3 | 2 | 2 | 2 | 2 | 2 | 3
// -------------------------
// 3 | 3 | 3 | 3 | 3 | 3 | 3
//
// Returns the distance between plots according to the pattern above...
inline int stepDistance(int iX1, int iY1, int iX2, int iY2)
{
	return branchless::max(xDistance(iX1, iX2), yDistance(iY1, iY2));
}

inline int stepDistance(const Coordinates c1, const Coordinates c2)
{
	return stepDistance(c1.x(), c1.y(), c2.x(), c2.y());
}

inline int stepDistance(const CvPlot *p1, const CvPlot *p2)
{
	return stepDistance(p1->coord(), p2->coord());
}

inline CvPlot* plotDirection(int iX, int iY, DirectionTypes eDirection)
{
	if(eDirection == NO_DIRECTION)
	{
		return GC.getMap().plotINLINE(iX, iY);
	}
	else
	{
		return GC.getMap().plotINLINE((iX + GC.getPlotDirectionX()[eDirection]), (iY + GC.getPlotDirectionY()[eDirection]));
	}
}

inline CvPlot* plotCardinalDirection(int iX, int iY, CardinalDirectionTypes eCardinalDirection)
{
	return GC.getMap().plotINLINE((iX + GC.getPlotCardinalDirectionX()[eCardinalDirection]), (iY + GC.getPlotCardinalDirectionY()[eCardinalDirection]));
}

inline CvPlot* plotXY(int iX, int iY, int iDX, int iDY)
{
	return GC.getMap().plotINLINE((iX + iDX), (iY + iDY));
}

inline CvPlot* plotXY(Coordinates baseCoord, RelCoordinates relCoord)
{
	return (baseCoord + relCoord).plot();
}

inline DirectionTypes directionXY(int iDX, int iDY)
{
	if ((abs(iDX) > DIRECTION_RADIUS) || (abs(iDY) > DIRECTION_RADIUS))
	{
		return NO_DIRECTION;
	}
	else
	{
		return GC.getXYDirection((iDX + DIRECTION_RADIUS), (iDY + DIRECTION_RADIUS));
	}
}

inline DirectionTypes directionXY(const CvPlot* pFromPlot, const CvPlot* pToPlot)
{
	return directionXY(dxWrap(pToPlot->getX_INLINE() - pFromPlot->getX_INLINE()), dyWrap(pToPlot->getY_INLINE() - pFromPlot->getY_INLINE()));
}
CvPlot* plotCity(int iX, int iY, int iIndex);
int plotCityXY(int iDX, int iDY);
int plotCityXY(const CvCity* pCity, const CvPlot* pPlot);

// macro to loop all plots within a certain range
// preferred approach if loop order doesn't matter as it is optimized for memory layout (max usage of CPU cache)
// produces iLoopX and iLoopY intended for CvMap::plotINLINE.
// WARNING: plotINLINE can return NULL. Never use such a pointer before checking if it's NULL first.
// NULL only happens if the plot is outside the map, but as a general rule the game shouldn't crash if that happens.
//   Nightinggale
#define LOOP_ADJACENT_PLOTS( iCenterX, iCenterY, iRange ) \
for (int iLoopY = iCenterY-iRange; iLoopY <= iCenterY+iRange; ++iLoopY) \
for (int iLoopX = iCenterX-iRange; iLoopX <= iCenterX+iRange; ++iLoopX)


DllExport bool isLeaderCivMatch(LeaderHeadTypes eLeader, CivilizationTypes eCiv, bool bHuman);

CardinalDirectionTypes getOppositeCardinalDirection(CardinalDirectionTypes eDir);
DirectionTypes cardinalDirectionToDirection(CardinalDirectionTypes eCard);
DllExport bool isCardinalDirection(DirectionTypes eDirection);
DirectionTypes estimateDirection(int iDX, int iDY);
DllExport DirectionTypes estimateDirection(const CvPlot* pFromPlot, const CvPlot* pToPlot);
DllExport float directionAngle(DirectionTypes eDirection);
int getDirectionDiff(DirectionTypes direction1, DirectionTypes direction2);
DirectionTypes getDirectionFrom_dX_dY(int dX, int dY);
bool atWar(TeamTypes eTeamA, TeamTypes eTeamB);
// WTP: whether an enemy unit of eDomain can attack kTarget next turn (its full moves, terrain and roads, a colony of eTeam blocks the way)
bool wtpEnemyThreatensPlot(const CvPlot& kTarget, TeamTypes eTeam, DomainTypes eDomain, int iSearchRange, bool bCivilian);
bool isPotentialEnemy(TeamTypes eOurTeam, TeamTypes eTheirTeam);

// WTP: counters of the statistics windows (transports, markets and custom houses) with a view of the last turns and a history for the curves.
// The last turns: two snapshots of the counters, taken at the start of the current and of the previous block of WTP_STATS_RECENT_BLOCK turns;
// "recent" is the counter now minus the older snapshot (so it covers 10 to 20 turns, from wtpStatsRecentStartTurn on).
// The history: the change of a few counters per block of WTP_STATS_HISTORY_BLOCK turns, the last WTP_STATS_HISTORY_BLOCKS blocks, oldest first. One block is
// one turn (the older versions had blocks of WTP_STATS_OLD_HISTORY_BLOCK turns: the saves are converted, see wtpStatsConvertOldHistory), 300 turns are kept.
enum { WTP_STATS_RECENT_BLOCK = 10, WTP_STATS_HISTORY_BLOCK = 1, WTP_STATS_HISTORY_BLOCKS = 300, WTP_STATS_OLD_HISTORY_BLOCK = 5 };
// The treasury of the player is also kept turn by turn for the same time as the blocks cover (see CvPlayer::rollGoldHistory)
enum { WTP_STATS_GOLD_TURNS = WTP_STATS_HISTORY_BLOCK * WTP_STATS_HISTORY_BLOCKS };
int wtpStatsRecentStartTurn();
// 0: still the same block, 1: the next block (the older snapshot becomes the current one), 2: a gap or the first call (both snapshots are taken now)
int wtpStatsRecentStep(int& iBlock);
void wtpStatsRecentApply(int iStep, const std::vector<int>& aiNow, std::vector<int>& aiCur, std::vector<int>& aiPrev);
// aiNow: the iValues counters of the history now; the blocks that ended since the last call are appended to aiHistory (iValues numbers per block)
void wtpStatsRollHistory(const std::vector<int>& aiNow, std::vector<int>& aiBase, std::vector<int>& aiHistory, int& iBlock, int iValues);
// A history that a savegame of an older version has (blocks of WTP_STATS_OLD_HISTORY_BLOCK turns, the block number counts these blocks) becomes one entry per
// turn: bSums: the numbers are sums over the block, they are split on its turns (the rest on the last one); else (the treasury) the value of the block is kept
// for all its turns. The block that runs now starts at the same turn as before, so the counters that were saved at its start stay right.
// The growth and production history (window "Growth and production"): one row per turn, the last WTP_STATS_HISTORY_BLOCKS turns, oldest first. A row is iFixed numbers
// (values of the turn) and then for every good in aiIds iGroups numbers (e.g. produced, stored); the goods are the ones that had a value at least once (a good that
// appears later is added at the end and the older rows get zeros), so a colony that makes 12 kinds of goods does not keep 70 numbers per turn.
// aiYieldGroups: iGroups * NUM_YIELD_TYPES values of this turn ([group * NUM_YIELD_TYPES + yield]). iLastTurn: the turn of the last row (-1: none); a turn that was not
// seen gets rows of zeros.
// iKeys: how many kinds there are (-1: NUM_YIELD_TYPES; the production chains use the pairs raw material * NUM_YIELD_TYPES + product), aiYieldGroups has iGroups * iKeys values
void wtpGrowthRecord(std::vector<int>& aiIds, std::vector<int>& aiRows, int& iLastTurn, int iTurn, const std::vector<int>& aiFixed, int iGroups, const std::vector<int>& aiYieldGroups, int iKeys = -1);
// the history as text for Python: first line "Y\tid\tid...", then one line per turn "turn\tnumbers of the row"
CvWString wtpGrowthText(const std::vector<int>& aiIds, const std::vector<int>& aiRows, int iLastTurn, int iFixed, int iGroups);
void wtpStatsConvertOldHistory(std::vector<int>& aiHistory, int& iBlock, int iValues, bool bSums);

// WTP: the ledger of the treasury (window "Balance" of the Large Logistics Manager, CvPlayer::noteLedger): every change of the gold of a human player (also in the autoplay)
// is counted with its kind (where the gold comes from or goes to). A kind counts income (gold received) and expenses (gold paid) apart. New kinds only at the END
// (before WTP_LEDGER_NUM): the savegame keeps the counters in this order (it stores the number of kinds, see CvPlayer::read)
enum WtpLedgerKinds
{
	WTP_LEDGER_OTHER, // not assigned (e.g. the starting gold, the gold of the debug and cheat menus)
	WTP_LEDGER_EUROPE, // goods sold to / bought in Europe (the sales before the taxes, see WTP_LEDGER_TAX)
	WTP_LEDGER_AFRICA,
	WTP_LEDGER_PORT_ROYAL,
	WTP_LEDGER_MARKET, // the domestic markets of the colonies
	WTP_LEDGER_CUSTOM_HOUSE, // the custom houses (before the taxes)
	WTP_LEDGER_OVERFLOW, // the overflow of the warehouses sold without a custom house (before the taxes)
	WTP_LEDGER_NATIVES, // trade with the natives (their traders in the colonies, deals with them)
	WTP_LEDGER_TAX, // the taxes of the sales (expense; also the port tax of Port Royal and the bribes of the smugglers)
	WTP_LEDGER_UNITS, // units, ships and colonists bought (Europe, Africa, Port Royal, offers of the king, the church, mercenaries ...) or sold
	WTP_LEDGER_TRAINING, // education, training and equipment of the colonists
	WTP_LEDGER_BUILDING, // buildings bought (hurry), private builds, improvements, upgrades of units, goods missing for the production
	WTP_LEDGER_LAND, // land bought from the natives (or sold)
	WTP_LEDGER_UPKEEP, // the military upkeep
	WTP_LEDGER_TREASURE, // treasures sold, plunder, raids, captured colonies
	WTP_LEDGER_EVENTS, // events, goody huts, quests
	WTP_LEDGER_DEMANDS, // demands and payments to the king and the church (tributes, royal intervention, boycotts lifted ...)
	WTP_LEDGER_DIPLOMACY, // deals with other players (gold in the trade screen)
	WTP_LEDGER_LOSSES, // theft (crime), gold robbed by enemies, gold for food in a famine
	WTP_LEDGER_COLONY_OTHER, // other income of the colonies: entertainment, forts, monasteries
	WTP_LEDGER_ADMINISTRATION, // the administration costs of the colonies (CvPlayer::doColonyAdministration)
	WTP_LEDGER_NUM
};
// the ways a kind is split up (CvPlayer::getLedgerSplitText): by colony (the ID of the city), by good, by partner (a player; WTP_LEDGER_PARTNER_PORT_ROYAL: the port tax of Port Royal)
enum { WTP_LEDGER_DIM_COLONY, WTP_LEDGER_DIM_GOOD, WTP_LEDGER_DIM_PARTNER, WTP_LEDGER_DIMS, WTP_LEDGER_PARTNER_PORT_ROYAL = -2 };
// The kind of the gold that changes while it exists (CvPlayer::changeGold takes it): set right before a call of changeGold, kept until the end of the block; the one
// before is restored then (scopes can lie in each other). Without a scope the gold counts as WTP_LEDGER_OTHER. Only for the counting, it changes nothing in the game
class WtpLedgerScope
{
public:
	WtpLedgerScope(int iKind, int iCity = -1, int iYield = -1, int iPartner = -1);
	~WtpLedgerScope();
	// the kind, colony (city ID), good and partner that are set now
	static void get(int& iKind, int& iCity, int& iYield, int& iPartner);
	static bool isSet();
private:
	int m_aiSaved[4];
	bool m_bSavedSet;
};

DllExport CvCity* getCity(const IDInfo& city);
DllExport CvUnit* getUnit(const IDInfo& unit);

bool isBeforeUnitCycle(const CvUnit* pFirstUnit, const CvUnit* pSecondUnit);

ImprovementTypes finalImprovementUpgrade(ImprovementTypes eImprovement, int iCount = 0);



DllExport void setTradeItem(TradeData* pItem, TradeableItems eItemType, int iData1, const IDInfo* pTransport);

bool isPlotEventTrigger(EventTriggerTypes eTrigger);
DllExport void clear(wchar* szString);
DllExport void clear(char* szString);
DllExport void clear(std::string& szString);
DllExport void clear(std::wstring& szString);
DllExport void safecpy(char * szDest, const char * szSource, int iMaxLen);
DllExport void safecpy(wchar * szDest, const wchar * szSource, int iMaxLen);
DllExport void safecpy(CvWString& szDest, const CvWString& szSource, int iMaxLen);
DllExport bool isEmpty(const char* szString);
DllExport bool isEmpty(const std::string& szStr);
DllExport bool isEmpty(const wchar* szString);
DllExport bool isEmpty(const std::wstring& szStr);
void setListHelp(wchar* szBuffer, const wchar* szStart, const wchar* szItem, const wchar* szSeparator, bool bFirst);
void setListHelp(CvWString& szBuffer, const wchar* szStart, const wchar* szItem, const wchar* szSeparator, bool bFirst);
void setListHelp(CvWStringBuffer& szBuffer, const wchar* szStart, const wchar* szItem, const wchar* szSeparator, bool bFirst);

// PlotUnitFunc's...
bool PUF_isGroupHead( const CvUnit* pUnit, int iData1 = -1, int iData2 = -1);
bool PUF_isPlayer( const CvUnit* pUnit, int iData1, int iData2 = -1);
bool PUF_isVisualTeam( const CvUnit* pUnit, int iData1, int iData2 = -1);
bool PUF_isCombatTeam(const CvUnit* pUnit, int iData1, int iData2);
bool PUF_isOtherTeam( const CvUnit* pUnit, int iData1, int iData2 = -1);
bool PUF_isEnemy( const CvUnit* pUnit, int iData1, int iData2 = -1);
bool PUF_isVisible( const CvUnit* pUnit, int iData1, int iData2 = -1);
DllExport bool PUF_isVisibleDebug(const CvUnit* pUnit, int iData1, int iData2 = -1);
bool PUF_canSiege( const CvUnit* pUnit, int iData1, int iData2 = -1);
bool PUF_isPotentialEnemy( const CvUnit* pUnit, int iData1, int iData2 = -1);
bool PUF_canDeclareWar( const CvUnit* pUnit, int iData1 = -1, int iData2 = -1);
bool PUF_canDefend( const CvUnit* pUnit, int iData1 = -1, int iData2 = -1);
bool PUF_cannotDefend( const CvUnit* pUnit, int iData1 = -1, int iData2 = -1);
bool PUF_canDefendGroupHead( const CvUnit* pUnit, int iData1 = -1, int iData2 = -1);
bool PUF_canDefendEnemy( const CvUnit* pUnit, int iData1, int iData2 = -1);
bool PUF_canDefendPotentialEnemy( const CvUnit* pUnit, int iData1, int iData2 = -1);
bool PUF_isFighting( const CvUnit* pUnit, int iData1, int iData2 = -1);
bool PUF_isUnitType( const CvUnit* pUnit, int iData1, int iData2 = -1);
bool PUF_isDomainType( const CvUnit* pUnit, int iData1, int iData2 = -1);
bool PUF_isUnitAIType( const CvUnit* pUnit, int iData1, int iData2 = -1);
// R&R, ray, Natives raiding party - START
bool PUF_isUnitAIStateType( const CvUnit* pUnit, int iData1, int iData2 = -1);
// R&R, ray, Natives raiding party - END
bool PUF_isCityAIType( const CvUnit* pUnit, int iData1, int iData2 = -1);
bool PUF_isNotCityAIType( const CvUnit* pUnit, int iData1, int iData2 = -1);
bool PUF_isSelected( const CvUnit* pUnit, int iData1 = -1, int iData2 = -1);
bool PUF_makeInfoBarDirty(CvUnit* pUnit, int iData1 = -1, int iData2 = -1);
bool PUF_isNoMission(const CvUnit* pUnit, int iData1 = -1, int iData2 = -1);
// TAC - AI Assault Sea - koma13, jdog5000(BBAI) - START
bool PUF_isAvailableUnitAITypeGroupie(const CvUnit* pUnit, int iData1, int iData2);
bool PUF_isUnitAITypeGroupie(const CvUnit* pUnit, int iData1, int iData2);
// TAC - AI Assault Sea - koma13, jdog5000(BBAI) - END
bool PUF_isMissionAIType(CvUnit const* pUnit, int iMissionAI, int iDummy = -1); // K-Mod

/// post load function - start - Nightinggale
void postLoadGameFixes();
/// post load function - end - Nightinggale

// Inet Stuff
void sendGameStats(wchar* pURL);

// FAStarFunc...
int pathDestValid(int iToX, int iToY, const void* pointer, FAStar* finder);
int pathHeuristic(int iFromX, int iFromY, int iToX, int iToY);
int pathCost(FAStarNode* parent, FAStarNode* node, int data, const void* pointer, FAStar* finder);
int pathValid_join(FAStarNode* parent, FAStarNode* node, CvSelectionGroup* pSelectionGroup, int iFlags); // K-Mod
int pathValid_source(FAStarNode* parent, CvSelectionGroup* pSelectionGroup, int iFlags); // K-Mod
int pathValid(FAStarNode* parent, FAStarNode* node, int data, const void* pointer, FAStar* finder);
int pathAdd(FAStarNode* parent, FAStarNode* node, int data, const void* pointer, FAStar* finder);
int stepDestValid(int iToX, int iToY, const void* pointer, FAStar* finder);
int stepHeuristic(int iFromX, int iFromY, int iToX, int iToY);
int stepValid(FAStarNode* parent, FAStarNode* node, int data, const void* pointer, FAStar* finder);
int stepCost(FAStarNode* parent, FAStarNode* node, int data, const void* pointer, FAStar* finder);
int stepAdd(FAStarNode* parent, FAStarNode* node, int data, const void* pointer, FAStar* finder);
int routeValid(FAStarNode* parent, FAStarNode* node, int data, const void* pointer, FAStar* finder);
int borderValid(FAStarNode* parent, FAStarNode* node, int data, const void* pointer, FAStar* finder);
int areaValid(FAStarNode* parent, FAStarNode* node, int data, const void* pointer, FAStar* finder);
int joinArea(FAStarNode* parent, FAStarNode* node, int data, const void* pointer, FAStar* finder);

bool isPickableName(char const* szName);

int getTurnMonthForGame(int iGameTurn, int iStartYear, CalendarTypes eCalendar, GameSpeedTypes eSpeed);
int getTurnYearForGame(int iGameTurn, int iStartYear, CalendarTypes eCalendar, GameSpeedTypes eSpeed);

DllExport void boolsToString(const bool* pBools, int iNumBools, CvString* szOut);
DllExport void stringToBools(const char* szString, int* iNumBools, bool** ppBools);

void getDirectionTypeString(CvWString& szString, DirectionTypes eDirectionType);
void getCardinalDirectionTypeString(CvWString& szString, CardinalDirectionTypes eDirectionType);
void getActivityTypeString(CvWString& szString, ActivityTypes eActivityType);
void getMissionTypeString(CvWString& szString, MissionTypes eMissionType);
void getMissionAIString(CvWString& szString, MissionAITypes eMissionAI);
void getUnitAIString(CvWString& szString, UnitAITypes eUnitAI);
CvWString getUnitAIStateString(UnitAIStates eUnitAIState);
CvWString getStrategyString(StrategyTypes eStrategy);

bool shouldMoveBefore(const CvUnit* pUnitA, const CvUnit* pUnitB);
bool shouldUnitMove(const CvUnit* pUnit);

class CvShouldMoveBefore
{
public:
	CvShouldMoveBefore(PlayerTypes ePlayer) : m_ePlayer(ePlayer) {}

	bool operator()(int iUnitIdA, int iUnitIdB) const
	{
		return shouldMoveBefore(getUnit(IDInfo(m_ePlayer, iUnitIdA)), getUnit(IDInfo(m_ePlayer, iUnitIdB)));
	}
private:
	PlayerTypes m_ePlayer;
};

class CvShouldUnitMove
{
public:
	CvShouldUnitMove(PlayerTypes ePlayer) : m_ePlayer(ePlayer) {}

	bool operator()(int iUnitId) const
	{
		return shouldUnitMove(getUnit(IDInfo(m_ePlayer, iUnitId)));
	}
private:
	PlayerTypes m_ePlayer;
};


/// one/two city plot radius
int getDefineFlagsForDLL();
CvString getCompileFlags(int iDefineFlags);
// city radius end

bool generatePathForHypotheticalUnit(const CvPlot* pFrom, const CvPlot* pTo, PlayerTypes ePlayer, UnitTypes eUnit, int iFlags = 0, int iMaxTurns = -1);


// Helper function for weighted random selection
template <typename T>
T selectWeightedRandom(const std::map<T, int>& counts, int totalWeight)
{
	const int randValue = GC.getGameINLINE().getSorenRandNum(totalWeight, "weighted random selection");
	int cumulativeWeight = 0;

	for (typename std::map<T, int>::const_iterator it = counts.begin(); it != counts.end(); ++it)
	{
		cumulativeWeight += it->second;
		if (randValue < cumulativeWeight)
		{
			return it->first;
		}
	}

	return counts.begin()->first;
}

#endif
