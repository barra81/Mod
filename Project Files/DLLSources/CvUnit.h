#pragma once

// unit.h

#ifndef CIV4_UNIT_H
#define CIV4_UNIT_H

#include "CvDLLEntity.h"
//#include "CvEnums.h"
//#include "CvStructs.h"

#pragma warning( disable: 4251 )		// needs to have dll-interface to be used by clients of class

class CvPlot;
class CvArea;
class CvUnitAI;
class CvUnitInfo;
class CvSelectionGroup;
class FAStarNode;
class CvArtInfoUnit;
class KmodPathFinder;


class CvSavegameReader;
class CvSavegameWriter;

struct CombatDetails
{
	int iExtraCombatPercent;
	int iNativeCombatModifierTB;
	int iNativeCombatModifierAB;
	int iPlotDefenseModifier;
	int iFortifyModifier;
	int iCityDefenseModifier;
	int iHillsAttackModifier;
	int iHillsDefenseModifier;
	int iDomesticBonusModifier;
	int iFeatureAttackModifier;
	int iFeatureDefenseModifier;
	int iTerrainAttackModifier;
	int iTerrainDefenseModifier;
	int iCityAttackModifier;
	int iDomainDefenseModifier;
	int iClassDefenseModifier;
	int iClassAttackModifier;
	int iCombatModifierT;
	int iCombatModifierA;
	int iDomainModifierA;
	int iDomainModifierT;
	int iRiverAttackModifier;
	int iAmphibAttackModifier;
	int iRebelPercentModifier;
	int iModifierTotal;
	int iBaseCombatStr;
	int iCombat;
	int iMaxCombatStr;
	int iCurrHitPoints;
	int iMaxHitPoints;
	int iCurrCombatStr;
	PlayerTypes eOwner;
	PlayerTypes eVisualOwner;
	std::wstring sUnitName;
};

class CvUnitTemporaryStrengthModifier
{
public:
	CvUnitTemporaryStrengthModifier(CvUnit* pUnit, ProfessionTypes eProfession);
	~CvUnitTemporaryStrengthModifier();

private:
	CvUnit* m_pUnit;
	ProfessionTypes m_eProfession;
};

class CvUnit : public CvDLLEntity
{

public:

	__forceinline CvUnitAI& AI() { return (CvUnitAI&)*this; }
	__forceinline const CvUnitAI& AI() const { return (CvUnitAI&)*this; }

    /** NBMOD REF **/

    float NBMOD_GetShipStrength() const;

    /** NBMOD REF **/

	CvUnit();
	virtual ~CvUnit();

	void reloadEntity();
	void init(int iID, UnitTypes eUnit, ProfessionTypes eProfession, UnitAITypes eUnitAI, PlayerTypes eOwner, Coordinates initCoord, DirectionTypes eFacingDirection, int iYieldStored, int iBirthmark);
	void changeIdentity(UnitTypes eUnit);
	void uninit();
	void reset(int iID = 0, UnitTypes eUnit = NO_UNIT, PlayerTypes eOwner = NO_PLAYER, bool bConstructorCall = false, bool bIdentityChange = false);
	void setupGraphical();
	void convert(CvUnit* pUnit, bool bKill);
	void kill(bool bDelay, CvUnit* pAttacker = NULL);
	void removeFromMap();
	void addToMap(Coordinates targetCoord);
	void addToMap(CvPlot *targetPlot);
	void updateOwnerCache(int iChange);

	DllExport void NotifyEntity(MissionTypes eMission);

	void doTurn();

	void updateCombat(bool bQuick = false);

	bool isActionRecommended(int iAction) const;
	bool isBetterDefenderThan(const CvUnit* pDefender, const CvUnit* pAttacker, bool bBreakTies) const;

	bool canDoCommand(CommandTypes eCommand, int iData1, int iData2, bool bTestVisible = false, bool bTestBusy = true) const;
	void doCommand(CommandTypes eCommand, int iData1, int iData2);

	//FAStarNode* getPathLastNode() const; // disabled by K-Mod
	CvPlot* getPathEndTurnPlot() const;
	int getPathCost() const;
	bool generatePath(const CvPlot* pToPlot, int iFlags = 0, bool bReuse = false,							// Exposed to Python
		int* piPathTurns = NULL,
		int iMaxPath = -1, // K-Mod
		bool bUseTempFinder = false, // advc.128
		bool bCalledFromPython = false
		) const;
	KmodPathFinder& getPathFinder() const; // K-Mod

	bool canEnterTerritory(PlayerTypes ePlayer, bool bIgnoreRightOfPassage = false) const;
	bool canEnterArea(PlayerTypes ePlayer, const CvArea* pArea, bool bIgnoreRightOfPassage = false) const;
	TeamTypes getDeclareWarUnitMove(const CvPlot* pPlot) const;
	bool canMoveInto(CvPlot const& kPlot, bool bAttack = false, bool bDeclareWar = false,					// Exposed to Python
		bool bIgnoreLoad = false,
		bool bAssumeVisible = true, // K-Mod
		bool bDangerCheck = false) const; // advc.001k
	bool canMoveOrAttackInto(const CvPlot* pPlot, bool bDeclareWar = false) const;
	bool canMoveThrough(const CvPlot* pPlot) const;
	void attack(CvPlot* pPlot, bool bQuick);
	void move(CvPlot* pPlot, bool bShow);
	bool jumpToNearestValidPlot();
	bool isValidPlot(const CvPlot* pPlot) const;

	bool canAutomate(AutomateTypes eAutomate) const;
	bool canTransportTo() const; // WTP: transport to a city or plot
	void automate(AutomateTypes eAutomate);
	bool canScrap() const;
	void scrap();
	bool canGift(bool bTestVisible = false, bool bTestTransport = true) const;
	void gift(bool bTestTransport = true);
	bool canLoadUnit(const CvUnit* pTransport, const CvPlot* pPlot, bool bCheckCity) const;
	void loadUnit(CvUnit* pTransport);
	bool canLoad(const CvPlot* pPlot, bool bCheckCity) const;
	bool load(bool bCheckCity);
	bool shouldLoadOnMove(const CvPlot* pPlot) const;

	int getLoadedYieldAmount(YieldTypes eYield) const;
	int getLoadYieldAmount(YieldTypes eYield) const;
	bool canLoadYields(const CvPlot* pPlot, bool bTrade) const;
	bool canLoadYield(const CvPlot* pPlot, YieldTypes eYield, bool bTrade) const;
	//R&R mod, vetiarvind, max yield import limit - start
	//void loadYield(YieldTypes eYield, bool bTrade);
	//void loadYieldAmount(YieldTypes eYield, int iAmount, bool bTrade);
	int loadYield(YieldTypes eYield, bool bTrade);
	void loadAllYieldsByValue(); // WTP: Shift + click on the button Load goods
	bool canReachHarbour(int iHarbour) const; // WTP: 0 Europe, 1 Africa, 2 Port Royal: can this unit sell there at all (ship type, trade rights), regardless of its moves
	int loadYieldAmount(YieldTypes eYield, int iAmount, bool bTrade);
	//R&R mod, vetiarvind, max yield import limit - end
	int getMaxLoadYieldAmount(YieldTypes eYield) const;

	bool canTradeYield(const CvPlot* pPlot) const;
	void tradeYield();

	bool canClearSpecialty() const;
	void clearSpecialty();

	bool canAutoCrossOcean(const CvPlot* pPlot) const;
	bool canCrossOcean(const CvPlot* pPlot, UnitTravelStates eNewState) const;
	void crossOcean(UnitTravelStates eNewState);
	bool canUnload() const;
	void unload();
	void unloadStoredAmount(int iAmount);
	void unloadStoredAmountIntoCity(int iAmount);
	bool canUnloadAll() const;
	void unloadAll();
	void unloadAllTransportsOnPlot(); // WTP: unload all of all own transports of the same domain on the plot (Shift + click on Unload all, Ctrl + Shift + U)

	bool canLearn(bool bIgnoreTradeBan = false) const;
	void learn();
	void doLiveAmongNatives();
	void doLearn();
	UnitTypes getLearnUnitType(const CvPlot* pPlot) const;
	int getLearnTime() const;

	bool canKingTransport() const;
	void kingTransport(bool bSkipPopup);
	void doKingTransport();

	bool canEstablishMission() const;
	void establishMission();
	int getMissionarySuccessPercent() const;

	// Ramstormp, Disillusioned Missionary - START
	int getFailedMissionarySurvivalPercent() const;
	// Ramstormp - END

	// WTP, ray, Failed Trader - START
	int getFailedTraderSurvivalPercent() const;
	// WTP, ray, Failed Trader - END

	// WTP, ray, Native Trade Posts - START
	bool canEstablishTradePost() const;
	void establishTradePost();
	int getNativeTradePostSuccessPercent() const;
	// WTP, ray, Native Trade Posts - END

	// R&R, ray , Stirring Up Natives - START
	bool canStirUp() const;
	void stirUpNatives();
	int getStirUpSuccessPercent() const;
	// R&R, ray , Stirring Up Natives - END

	// WTP, merge Treasures, of Raubwuerger - START
	bool canMergeTreasures() const;
	void mergeTreasures();
	void createTreasures(int overallAmount, int maxTreasureGold);
	// WTP, merge Treasures, of Raubwuerger - END

	// WTP, Slave Emancipation - START
	bool canGrantFreedom() const;
	void grantFreedom();
	// WTP, Slave Emancipation - END
	// WTP, Slave Sale Start
	bool canSellSlave() const;
	int getSlaveSellPrice() const;
	void sellSlave();
	// WTP, Slave Sale - END

	// WTP, ray, Construction Supplies - START
	bool canUseProductionSupplies() const;
	void useProductionSupplies();
	// WTP, ray, Construction Supplies - END

	bool canSpeakWithChief(CvPlot* pPlot) const;
	void speakWithChief();
	bool canHold(const CvPlot* pPlot) const;
	DllExport bool canSleep(const CvPlot* pPlot) const;
	DllExport bool canFortify(const CvPlot* pPlot) const;

	bool canHeal(const CvPlot* pPlot) const;
	bool canSentry(const CvPlot* pPlot) const;

	int healRate(const CvPlot* pPlot) const;
	int healTurns(const CvPlot* pPlot) const;
	void doHeal();
	CvCity* bombardTarget(const CvPlot* pPlot) const;
	// Super Forts begin *bombard*
	CvPlot* bombardImprovementTarget(const CvPlot* pPlot) const;
	// Super Forts end
	bool canBombard(const CvPlot* pPlot) const;
	bool bombard();

	// WTP: black powder of land artillery: each bombardment uses some, a button reloads it; the king's artillery needs none
	bool isPowderArtillery() const;
	bool isPowderExempt() const;
	int getPowderCapacity() const; // in hundredths of black powder
	int getPowderStored() const; // in hundredths of black powder
	int getPowderShortfall() const; // whole black powder missing
	bool hasPowderForShot() const;
	bool isOutOfPowder() const;
	void changePowderUsed(int iChange); // in hundredths of black powder
	void resetPowder();
	void updatePowderPromotions();
	int getArtilleryDuelStrength() const;
	bool canReloadPowder() const;
	int reloadPowder(int iMaxAmount = -1); // -1: all that is missing
	void reloadPowderGroup();
	int getPowderSupply() const;
protected:
	int takePowder(int iWanted, bool bTake);
public:
	static int getBombardDamagePercent(int iAttackStrength, int iDefenseStrength, bool bRandom);
	bool canPillage(const CvPlot* pPlot) const;
	bool pillage();
	bool canSack(const CvPlot* pPlot);
	bool sack(CvPlot* pPlot);
	bool canFound(const CvPlot* pPlot, bool bTestVisible = false) const;
	bool found();
	bool doFound(bool bBuyLand);
	bool doFoundCheckNatives();
	//ray18
	bool doAcquireCheckNatives();
	void buyLandAfterAcquire();
	//Ende ray18
	// TAC - Clear Specialty Fix - koma13 - START
	//bool canJoinCity(const CvPlot* pPlot, bool bTestVisible = false) const;
	bool canJoinCity(const CvPlot* pPlot, bool bTestVisible = false, bool bIgnoreFood = false) const;
	// TAC - Clear Specialty Fix - koma13 - END
	bool canJoinStarvingCity(const CvCity& kCity) const;
	bool joinCity();
	bool canBuild(const CvPlot* pPlot, BuildTypes eBuild, bool bTestVisible = false) const;
	bool build(BuildTypes eBuild);
	bool canPromote(PromotionTypes ePromotion, int iLeaderUnitId) const;
	void promote(PromotionTypes ePromotion, int iLeaderUnitId);

	int canLead(const CvPlot* pPlot, int iUnitId) const;
	bool lead(int iUnitId);
	int canGiveExperience(const CvPlot* pPlot) const;
	bool giveExperience();
	int getStackExperienceToGive(int iNumUnits) const;
	// WTP, Attached Land Leader
	bool canDetachLeader() const;
	bool detachLeader();
	bool isLeaderInitialBonusGranted() const;
	int upgradePrice(UnitTypes eUnit) const;
	bool upgradeAvailable(UnitTypes eFromUnit, UnitClassTypes eToUnitClass, int iCount = 0) const;
	bool canUpgrade(UnitTypes eUnit, bool bTestVisible = false) const;
	bool isReadyForUpgrade() const;
	bool hasUpgrade(bool bSearch = false) const;
	bool hasUpgrade(UnitTypes eUnit, bool bSearch = false) const;
	CvCity* getUpgradeCity(bool bSearch = false) const;
	CvCity* getUpgradeCity(UnitTypes eUnit, bool bSearch = false, int* iSearchValue = NULL) const;
	void upgrade(UnitTypes eUnit);
	HandicapTypes getHandicapType() const;
	DllExport CivilizationTypes getCivilizationType() const;
	const wchar* getVisualCivAdjective(TeamTypes eForTeam) const;
	SpecialUnitTypes getSpecialUnitType() const;
	UnitTypes getCaptureUnitType(CivilizationTypes eCivilization) const;
	UnitCombatTypes getUnitCombatType() const;
	DllExport DomainTypes getDomainType() const;
	InvisibleTypes getInvisibleType() const;
	int getNumSeeInvisibleTypes() const;
	InvisibleTypes getSeeInvisibleType(int i) const;

	bool isHuman() const;
	bool isNative() const;

	int visibilityRange() const;
	int visibilityRangeUncached() const;

	int baseMoves() const;
	int maxMoves() const;
	int movesLeft() const;
	DllExport bool canMove() const;
	DllExport bool hasMoved() const;

	bool canBuildRoute(RouteTypes ePreferredRoute = NO_ROUTE) const;
	DllExport BuildTypes getBuildType() const;
	int workRate(bool bMax) const;
	void changeExtraWorkRate(int iChange);
	int getExtraWorkRate() const;
	bool isNoBadGoodies() const;
	bool isOnlyDefensive() const;
	bool isNoUnitCapture() const;
	bool isNoCityCapture() const;
	bool isRivalTerritory() const;
	bool canCoexistWithEnemyUnit(TeamTypes eTeam) const;

	DllExport bool isFighting() const;
	DllExport bool isAttacking() const;
	DllExport bool isDefending() const;
	bool isCombat() const;

	DllExport int maxHitPoints() const;
	int currHitPoints() const;
	bool isHurt() const;
	DllExport bool isDead() const;

	void setBaseCombatStr(int iCombat);
	int baseCombatStr() const;
	void updateBestLandCombat();
	int maxCombatStr(const CvPlot* pPlot, const CvUnit* pAttacker, CombatDetails* pCombatDetails = NULL) const;
	int currCombatStr(const CvPlot* pPlot, const CvUnit* pAttacker, CombatDetails* pCombatDetails = NULL) const;
	int currFirepower(const CvPlot* pPlot, const CvUnit* pAttacker) const;
	int currEffectiveStr(const CvPlot* pPlot, const CvUnit* pAttacker, CombatDetails* pCombatDetails = NULL) const;
	DllExport float maxCombatStrFloat(const CvPlot* pPlot, const CvUnit* pAttacker) const;
	DllExport float currCombatStrFloat(const CvPlot* pPlot, const CvUnit* pAttacker) const;
	bool isUnarmed() const;
	int getPower() const;
	int getAsset() const;

	DllExport bool canFight() const;
	bool canAttack() const;
	bool canDefend(const CvPlot* pPlot = NULL) const;
	bool canSiege(TeamTypes eTeam) const;

	bool isAutomated() const;
	DllExport bool isWaiting() const;
	DllExport bool isFortifyable() const;
	int fortifyModifier() const;

	int experienceNeeded() const;
	int attackXPValue() const;
	int defenseXPValue() const;
	int maxXPValue() const;

	DllExport bool isRanged() const;

	bool alwaysInvisible() const;
	bool noDefensiveBonus() const;
	bool canMoveImpassable() const;
	bool flatMovementCost() const;
	bool ignoreTerrainCost() const;
	bool isNeverInvisible() const;
	DllExport bool isInvisible(TeamTypes eTeam, bool bDebug, bool bCheckCargo = true) const;

	int withdrawalProbability() const;
	int getEvasionProbability(const CvUnit& kAttacker) const;
	CvCity* getEvasionCity() const;

	int cityAttackModifier() const;
	int cityDefenseModifier() const;
	int hillsAttackModifier() const;
	int hillsDefenseModifier() const;
	int DomesticBonusModifier() const;
	int terrainAttackModifier(TerrainTypes eTerrain) const;
	int terrainDefenseModifier(TerrainTypes eTerrain) const;
	int featureAttackModifier(FeatureTypes eFeature) const;
	int featureDefenseModifier(FeatureTypes eFeature) const;
	int unitClassAttackModifier(UnitClassTypes eUnitClass) const;
	int unitClassDefenseModifier(UnitClassTypes eUnitClass) const;
	int unitCombatModifier(UnitCombatTypes eUnitCombat) const;
	int domainModifier(DomainTypes eDomain) const;
	int rebelModifier(PlayerTypes eOtherPlayer) const;

	int bombardRate() const;
	SpecialUnitTypes specialCargo() const;
	DomainTypes domainCargo() const;
	// WTP: a ship that can take colonists aboard (not a goods-only ship like the smuggling ship or a privateer)
	bool canCarryPeople() const { return getDomainType() == DOMAIN_SEA && cargoSpace() > 0 && specialCargo() == NO_SPECIALUNIT && domainCargo() == DOMAIN_LAND; }
	int cargoSpace() const;
	void changeCargoSpace(int iChange);
	bool isFull() const;
	int cargoSpaceAvailable(SpecialUnitTypes eSpecialCargo = NO_SPECIALUNIT, DomainTypes eDomainCargo = NO_DOMAIN) const;
	bool hasCargo() const;
	bool canCargoAllMove() const;
	bool canCargoEnterArea(PlayerTypes ePlayer, const CvArea* pArea, bool bIgnoreRightOfPassage) const;
	int getUnitAICargo(UnitAITypes eUnitAI) const;
	// WTP: pSharedPf: a path finder (with its settings made for this unit) that several calls for the same unit share, so that the map is explored once for all
	// routes and not once per route (see CvPlayer::getViableTradeRoutesForUnit); without it the call makes its own
	bool canAssignTradeRoute(int iRouteId, bool bReusePath = false, KmodPathFinder* pSharedPf = NULL) const;

	DllExport int getID() const;
	int getIndex() const;
	DllExport IDInfo getIDInfo() const;
	void setID(int iID);
	int getGroupID() const;
	bool isInGroup() const;
	DllExport bool isGroupHead() const;
	DllExport CvSelectionGroup* getGroup() const;
	bool canJoinGroup(const CvPlot* pPlot, CvSelectionGroup* pSelectionGroup) const;
	DllExport void joinGroup(CvSelectionGroup* pSelectionGroup, bool bRemoveSelected = false, bool bRejoin = true);
	int getHotKeyNumber() const;
	void setHotKeyNumber(int iNewValue);
	//TAC Whaling, ray
	bool isFullToBrim() const;
	bool canGatherResource(const CvPlot* pPlot, bool bTestVisible = false) const;
	bool isGatheringResource() const;
	void setGatheringResource(bool bNewValue);
	void convertFishingBoat();
	bool gatherResource();
	bool isWhalingBoat() const;
	//End TAC Whaling, ray
	bool isFishingBoat() const; // R&R, ray, High Sea Fishing
	// R&R, ray, Natives Trading - START
	void setYieldForNativeTrade(YieldTypes nativeTradeYield);
	void setAmountForNativeTrade(int nativeTradeAmount);
	YieldTypes getYieldForNativeTrade() const;
	int getAmountForNativeTrade() const;
	// R&R, ray, Natives Trading - END
	DllExport int getX() const;
	inline int getX_INLINE() const
	{
		return m_coord.x();
	}
	DllExport int getY() const;
	inline int getY_INLINE() const
	{
		return m_coord.y();
	}
	inline const Coordinates& coord() const
	{
		return m_coord;
	}
	void setXY(int iX, int iY, bool bGroup = false, bool bUpdate = true, bool bShow = false, bool bCheckPlotVisible = false);
	void jumpTo(Coordinates toCoord, bool bGroup = false, bool bUpdate = true, bool bShow = false, bool bCheckPlotVisible = false);
	void jumpTo(CvPlot *plot, bool bGroup = false, bool bUpdate = true, bool bShow = false, bool bCheckPlotVisible = false);
	bool at(int iX, int iY) const;
	bool at(Coordinates testCoord) const;
	bool at(CvPlot const& kPlot) const { return atPlot(&kPlot); }
	DllExport bool atPlot(const CvPlot* pPlot) const;
	DllExport CvPlot* plot() const;
	CvPlot& getPlot() const { return *plot(); } // advc
	CvCity* getCity() const;
	int getArea() const;
	int getLandArea() const;
	CvArea* area() const;
	int getLastMoveTurn() const;
	void setLastMoveTurn(int iNewValue);
	int getGameTurnCreated() const;
	void setGameTurnCreated(int iNewValue);
	DllExport int getDamage() const;
	void setDamage(int iNewValue, CvUnit* pAttacker = NULL, bool bNotifyEntity = true);
	void changeDamage(int iChange, CvUnit* pAttacker = NULL);
	void addDamageRandom(int iMinDamage, int iMaxDamage, int iMinHealthPercentageRemaining = 0);

	int getMoves() const;
	void setMoves(int iNewValue);
	void changeMoves(int iChange);
	void finishMoves();

	int getExperience() const;
	void setExperience(int iNewValue, int iMax = -1);
	void changeExperience(int iChange, int iMax = -1, bool bFromCombat = false, bool bInBorders = false, bool bUpdateGlobal = false);

	int getLevel() const;
	void setLevel(int iNewValue);
	void changeLevel(int iChange);
	int getCargo() const;

	// WTP: statistics of a transport of a human player (shown in the tooltip, line "Statistics")
	enum TransportStats
	{
		TS_TURNS, // turns in service (loaded or automated)
		TS_SLOT_SUM, // slots used, summed over the turns
		TS_CAPACITY_SUM, // cargo space, summed over the turns
		TS_EMPTY, // turns without cargo
		TS_FULL, // turns with all slots used
		TS_HALF_OR_LESS, // turns with at most half of the slots used (empty runs included)
		TS_VALUE_SUM, // value of the goods on board (Europe), summed over the turns
		TS_DELIVERED_SLOTS, // slots unloaded in hundredths (noteTransportUnload: amount against the capacity of a slot; noteTransportUnloadPassenger: 100 per unit), summed
		TS_DELIVERED_VALUE, // value of the goods unloaded: the gold received when sold (Europe, Africa, Port Royal), the gold or the difference to the goods received (at the price of Europe) in a deal, else what Europe would pay (a colony), summed
		TS_IDLE, // turns at the same place as at the last turn change
		TS_PREV_SLOTS, // (no longer used: kept so that saved statistics keep their places)
		TS_PREV_VALUE,
		TS_LAST_X,
		TS_LAST_Y,
		TS_AMOUNT_SUM, // units of goods on board, summed over the turns
		TS_TAX_SUM, // gold lost to taxes and fees in sales in Europe, Africa and Port Royal (price before the cut minus gold received), summed
		TS_REV_EUROPE, // gold received for goods sold in Europe
		TS_REV_AFRICA, // ... in Africa
		TS_REV_ROYAL, // ... in Port Royal
		TS_REV_DEAL, // value of goods given in deals (gold received or the difference of a swap)
		TS_REV_COLONY, // value (price of Europe) of goods unloaded in colonies
		TS_COST_SUM, // gold paid for goods that were loaded onto the ship (bought in Europe, Africa, Port Royal or in a deal), summed; the balance is the delivered value minus this
		// the trips (a round trip from the place where the ship was loaded back to that place, see updateTransportTrip)
		TS_TRIP_TURN,
		TS_TRIP_PLACE,
		TS_TRIP_LEFT,
		TS_TRIP_SNAP_VALUE,
		TS_TRIP_SNAP_COST,
		TS_TRIP_SNAP_SLOTS,
		TS_TRIPS,
		TS_LAST_BAL,
		TS_LAST_TURNS,
		TS_LAST_COST,
		TS_LAST_PLACE,
		TS_BEST_BAL,
		TS_BEST_TURNS,
		TS_BEST_PLACE,
		TS_WORST_BAL,
		TS_WORST_TURNS,
		TS_WORST_PLACE,
		// the danger: turns in service with an enemy of its domain near (that can attack it next turn), automation stopped because of an enemy, attacked by an enemy
		TS_DANGER_TURNS,
		TS_DANGER_STOPS,
		TS_ATTACKED,
		NUM_TRANSPORT_STATS
	};
	// WTP: the statistics of a transport per good (m_aiTsYield, NUM_TSY numbers per yield): sold in Europe, Africa or Port Royal (amount, gold received, taxes and fees),
	// bought there (amount, gold paid), unloaded in a colony (amount, value at the price of Europe), given in a deal (amount; the gold of a deal is not known per good)
	enum TransportYieldStats
	{
		TSY_SOLD_AMOUNT,
		TSY_SOLD_GOLD,
		TSY_SOLD_TAX,
		TSY_BOUGHT_AMOUNT,
		TSY_BOUGHT_GOLD,
		TSY_COLONY_AMOUNT,
		TSY_COLONY_VALUE,
		TSY_DEAL_AMOUNT,
		NUM_TSY
	};
	// the places of the statistics (m_aiTsPlaces, TSP_SIZE numbers per place: the place as in the log, then the numbers): unloaded there (amount, value: sold, deal or
	// colony), turns standing still there
	enum { TSP_PLACE, TSP_AMOUNT, TSP_VALUE, TSP_IDLE, TSP_SIZE, TSP_MAX_PLACES = 64 };
	// the goods per place (m_aiTsGoodPlaces, TSGP_SIZE numbers per entry): the good, the place as in TSP_PLACE, what of that good was unloaded there (amount, value as in
	// TSP_VALUE). A place that gets a good for the first time when TSGP_MAX_ENTRIES entries exist is summed up as place 0 ("other places") for that good
	enum { TSGP_YIELD, TSGP_PLACE, TSGP_AMOUNT, TSGP_VALUE, TSGP_SIZE, TSGP_MAX_ENTRIES = 256 };
	// the history of a transport (m_aiTsHistory, TSH_SIZE numbers per block of WTP_STATS_HISTORY_BLOCK turns): earnings (gold received in sales and deals minus gold paid
	// for goods), slots unloaded (hundredths), value unloaded in colonies, turns in service
	enum { TSH_EARNINGS, TSH_SLOTS, TSH_COLONY, TSH_TURNS, TSH_SIZE };
	// a second history (own vectors, so that older savegames keep theirs) for the tiles of the statistics window in the last turns: slots used and cargo space (summed over
	// the turns), turns without cargo, turns standing still, goods delivered (amount sold, unloaded in colonies and given in deals)
	enum { TSX_SLOTS, TSX_CAPACITY, TSX_EMPTY, TSX_IDLE, TSX_AMOUNT, TSX_SIZE };
	enum { TS_LOG_ENTRIES = 15, TS_LOG_PAIRS = 8, TS_LOG_PAIR_SIZE = 7, TS_LOG_RECORD = 4 + TS_LOG_PAIR_SIZE * TS_LOG_PAIRS, TS_LOG_UNLOADED = -2 };
	void noteTransportLoad(YieldTypes eYield, int iAmount);
	void updateTransportTrip(bool bLoading); // starts, ends and records the round trips of the ship (a load, doTransportStats)
	void noteTransportPurchase(int iGold, YieldTypes eYield = NO_YIELD, int iAmount = 0); // gold paid for goods loaded onto this ship (CvPlayer::buyYieldUnit with the good, CvDeal::addTrades without)
	void noteTransportDangerStop(); // the automation stopped because of an enemy (CvUnitAI::AI_breakAutomation)
	void noteTransportAttacked(); // an enemy attacks this transport (setCombatUnit)
	void noteTransportLost(); // this transport is killed or captured by an enemy (kill): noted at the owner (CvPlayer::noteTransportLost)
	int getTransportStatRecent(int iStat) const; // the counter in the last turns (wtpStatsRecentStartTurn); the stats that are no sums: as getTransportStat
	static bool isTransportStatSum(int iStat);
	int getTransportYieldTurnsRecent(YieldTypes eYield) const;
	int getTransportYieldStat(YieldTypes eYield, int iTsy, bool bRecent) const;
	const std::vector<int>& getTransportPlaces() const { return m_aiTsPlaces; }
	int getTransportPlaceRecent(int iIndex, int iValue) const; // a number of the place at iIndex (TSP_...) in the last turns
	const std::vector<int>& getTransportGoodPlaces() const { return m_aiTsGoodPlaces; }
	int getTransportGoodPlaceRecent(int iIndex, int iValue) const; // a number of the entry at iIndex (TSGP_...) in the last turns
	enum { TG_SOLD_GOLD, TG_BOUGHT_GOLD, TG_COLONY_VALUE, TG_SIZE };
	const std::vector<int>& getTransportGoodIds() const { return m_aiTgIds; }
	const std::vector<int>& getTransportGoodRows() const { return m_aiTgRows; }
	int getTransportGoodLastTurn() const { return m_iTgLastTurn; }
	void recordTransportGoodHistory();
	const std::vector<int>& getTransportHistory() const { return m_aiTsHistory; }
	int getTransportHistoryBlock() const { return m_iTsHistBlock; } // the block that runs now (the history ends with the one before)
	int getTransportHistoryCurrent(int iValue) const; // the block that runs now, so far
	const std::vector<int>& getTransportExtraHistory() const { return m_aiTsxHistory; }
	int getTransportExtraHistoryBlock() const { return m_iTsxHistBlock; }
	int getTransportExtraHistoryCurrent(int iValue) const;
	void noteTransportUnloadPassenger(); // a unit left the ship: a whole slot unloaded
	void noteTransportDeliveredValue(int iGold); // gold received for goods of this ship in a deal with a native or another player (CvDeal::addTrades)
	void noteTransportUnload(YieldTypes eYield, int iAmount, int iSoldFor = -1, int iRevenueStat = -1, int iGross = 0); // iSoldFor: the gold received if the good was sold in Europe, else -1 (value = what Europe would pay)
	void addTransportUnloaded(YieldTypes eYield, int iAmount, int iLoadTurn, int iLoadPlace, int iPlace);
	void doTransportStats();
	const std::vector<int>& getTransportLog() const { return m_aiTransportLog; }
	int getTransportStat(int iStat) const;
	int getTransportYieldTurns(YieldTypes eYield) const;
	void changeCargo(int iChange);

	CvPlot* getAttackPlot() const;
	void setAttackPlot(const CvPlot* pNewValue);

	DllExport int getCombatTimer() const;
	void setCombatTimer(int iNewValue);
	void changeCombatTimer(int iChange);

	int getCombatDamage() const;
	void setCombatDamage(int iNewValue);

	int getFortifyTurns() const;
	// WTP (user 2026-12-21): the turns in a row that a land unit stands on the plot of an own city without working in it (the garrison; counted in doTurn,
	// 0 elsewhere); after GARRISON_TEACH_TURNS the city counts the unit's type as taught (CvCity::doSpecialists) as if it had worked there
	static const int GARRISON_TEACH_TURNS = 20;
	int getGarrisonTurns() const { return m_iGarrisonTurns; }
	// a profession that a school can teach at all (as the teacher list of the city offers them: a teach level and a teacher weight); not the free colonist, the
	// indentured servant, the converted native, the mestizo and so on
	bool isGarrisonTeachable() const { return getUnitInfo().NBMOD_GetTeachLevel() >= 1 && getUnitInfo().getTeacherWeight() > 0; }
	void setFortifyTurns(int iNewValue);
	void changeFortifyTurns(int iChange);
	int getBlitzCount() const;
	bool isBlitz() const;
	void changeBlitzCount(int iChange);

	int getAmphibCount() const;
	bool isAmphib() const;
	void changeAmphibCount(int iChange);

	int getRiverCount() const;
	bool isRiver() const;
	void changeRiverCount(int iChange);

	int getEnemyRouteCount() const;
	bool isEnemyRoute() const;
	void changeEnemyRouteCount(int iChange);

	int getAlwaysHealCount() const;
	bool isAlwaysHeal() const;
	void changeAlwaysHealCount(int iChange);

	int getHillOrPeakDoubleMoveCount() const;
	bool isHillOrPeakDoubleMove() const;
	void changeHillsDoubleMoveCount(int iChange);

	int getExtraVisibilityRange() const;
	void changeVisibilityRange(int iChange);
	int getExtraMoves() const;
	void changeExtraMoves(int iChange);
	int getExtraMoveDiscount() const;
	void changeExtraMoveDiscount(int iChange);
	int getExtraWithdrawal() const;
	void changeExtraWithdrawal(int iChange);
	int getExtraBombardRate() const;
	void changeExtraBombardRate(int iChange);
	int getExtraEnemyHeal() const;
	void changeExtraEnemyHeal(int iChange);

	int getExtraNeutralHeal() const;
	void changeExtraNeutralHeal(int iChange);

	int getExtraFriendlyHeal() const;
	void changeExtraFriendlyHeal(int iChange);

	int getSameTileHeal() const;
	void changeSameTileHeal(int iChange);

	int getAdjacentTileHeal() const;
	void changeAdjacentTileHeal(int iChange);

	int getExtraCombatPercent() const;
	void changeExtraCombatPercent(int iChange);
	int getExtraCityAttackPercent() const;
	void changeExtraCityAttackPercent(int iChange);
	int getExtraCityDefensePercent() const;
	void changeExtraCityDefensePercent(int iChange);
	int getExtraHillsAttackPercent() const;
	void changeExtraHillsAttackPercent(int iChange);
	int getExtraHillsDefensePercent() const;
	void changeExtraHillsDefensePercent(int iChange);
	int getExtraDomesticBonusPercent() const;
	void changeExtraDomesticBonusPercent(int iChange);
	int getPillageChange() const;
	void changePillageChange(int iChange);
	int getAnimalGoldChange() const; //WTP, ray, Animal Promotions increase gold from Animals
	void changeAnimalGoldChange(int iChange); //WTP, ray, Animal Promotions increase gold from Animals
	int getSlaveRevoltReductionBonus() const; //WTP, ray, Slave Hunter and Slave Master
	void changeSlaveRevoltReductionBonus(int iChange); //WTP, ray, Slave Hunter and Slave Master
	int getSlaveWorkerProductionBonus() const; //WTP, ray, Slave Hunter and Slave Master
	void changeSlaveWorkerProductionBonus(int iChange); //WTP, ray, Slave Hunter and Slave Master
	int getAdditionalLawToCityFromUnit() const; // WTP, ray, Lawkeeper Promotion - START
	void changeAdditionalLawToCityFromUnit(int iChange); // WTP, ray, Lawkeeper Promotion - START
	int getUpgradeDiscount() const;
	void changeUpgradeDiscount(int iChange);
	int getExperiencePercent() const;
	void changeExperiencePercent(int iChange);
	DllExport DirectionTypes getFacingDirection(bool checkLineOfSightProperty) const;
	void setFacingDirection(DirectionTypes facingDirection);
	void rotateFacingDirectionClockwise();
	void rotateFacingDirectionCounterClockwise();
	DllExport ProfessionTypes getProfession() const;

	// TAC - LbD - Ray - START
	int getLbDrounds() const;
	void setLbDrounds(int newRounds);
	ProfessionTypes getLastLbDProfession() const;
	void setLastLbDProfession(ProfessionTypes eProfession);
	int getLbDFreeReadyTurn() const;
	void setLbDFreeReadyTurn(int iNewValue);
	// TAC - LbD - Ray - END


	// WTP, ray, saving 1 more Profession for Fisher Issue - START
	int getLbDroundsBefore() const;
	void setLbDroundsBefore(int newRounds);
	ProfessionTypes getLastLbDProfessionBefore() const;
	void setLastLbDProfessionBefore(ProfessionTypes eProfession);
	// WTP, ray, saving 1 more Profession for Fisher Issue - END

	bool canLeaveCity() const;
	bool setProfession(ProfessionTypes eProfession, bool bForce = false, bool bRemoveYieldsFromCity = true);
	bool canHaveProfession(ProfessionTypes eProfession, bool bBumpOther,  const CvPlot* pPlot = NULL, bool bForceCheck = false) const;
	bool getProfessionMissing(ProfessionTypes eProfession, CvWString& szMissing) const; // WTP: what is missing for a profession (only the requirements that can be fulfilled)
	void processProfession(ProfessionTypes eProfession, int iChange, bool bUpdateCity, bool bRemoveYieldsFromCity = true);
	void processProfessionStats(ProfessionTypes eProfession, int iChange);
private:
	void processProfessionStatsUnsaved(const CvProfessionInfo& kProfession, int iChange);
public:
	int getProfessionChangeYieldRequired(ProfessionTypes eProfession, YieldTypes eYield) const;
	int getEuropeProfessionChangeCost(ProfessionTypes eProfession) const;

	bool isMadeAttack() const;
	void setMadeAttack(bool bNewValue);

	DllExport bool isPromotionReady() const;
	DllExport void setPromotionReady(bool bNewValue);
	void testPromotionReady();

	bool isDelayedDeath() const;
	void startDelayedDeath();
	bool doDelayedDeath();

	bool isCombatFocus() const;

	DllExport bool isInfoBarDirty() const;
	DllExport void setInfoBarDirty(bool bNewValue);

	DllExport PlayerTypes getOwner() const;
	inline PlayerTypes getOwnerINLINE() const
	{
		return m_eOwner;
	}
	CvPlayer &getOwnerR() const;
	DllExport PlayerTypes getVisualOwner(TeamTypes eForTeam = NO_TEAM) const;
	PlayerTypes getCombatOwner(TeamTypes eForTeam, const CvPlot* pPlot) const;
	DllExport TeamTypes getTeam() const;
	DllExport PlayerColorTypes getPlayerColor(TeamTypes eForTeam = NO_TEAM) const;
	DllExport CivilizationTypes getVisualCiv(TeamTypes eForTeam = NO_TEAM) const;
	TeamTypes getCombatTeam(TeamTypes eForTeam, const CvPlot* pPlot) const;

	PlayerTypes getCapturingPlayer() const;
	void setCapturingPlayer(PlayerTypes eNewValue);
	bool isCapturableLandUnit() const;
	UnitTypes getUnitType() const;
	DllExport CvUnitInfo &getUnitInfo() const;
	UnitClassTypes getUnitClassType() const;
	// WTP, Schmiddie: units that cannot capture cities
	bool isNoCityCaptureUnit() const;
	bool raidCityByRebels(CvCity* pCity);
	UnitClassTypes getRaidCaptureUnitClass() const;


	DllExport UnitTypes getLeaderUnitType() const;
	void setLeaderUnitType(UnitTypes leaderUnitType);
	// WTP, Attached Land Leader
	const CvWString& getAttachedLeaderName() const;
	// WTP, Attached Land Leader - END
	
	DllExport CvUnit* getCombatUnit() const;
	void setCombatUnit(CvUnit* pUnit, bool bAttacking = false);
	DllExport CvPlot* getPostCombatPlot() const;
	void setPostCombatPlot(Coordinates coord);
	DllExport CvUnit* getTransportUnit() const;
	bool isCargo() const;
	bool setTransportUnit(CvUnit* pTransportUnit, bool bUnload = true);
	int getExtraDomainModifier(DomainTypes eIndex) const;
	void changeExtraDomainModifier(DomainTypes eIndex, int iChange);
	DllExport const CvWString getName(uint uiForm = 0) const;
	const wchar* getNameKey() const;
	const CvWString getNameNoDesc() const;
	void setName(const CvWString szNewValue);
	const CvWString getNameAndProfession() const;
	const wchar* getNameOrProfessionKey() const;

	// Script data needs to be a narrow string for pickling in Python
	std::string getScriptData() const;
	void setScriptData(std::string szNewValue);

	int getTerrainDoubleMoveCount(TerrainTypes eIndex) const;
	bool isTerrainDoubleMove(TerrainTypes eIndex) const;
	void changeTerrainDoubleMoveCount(TerrainTypes eIndex, int iChange);

	int getFeatureDoubleMoveCount(FeatureTypes eIndex) const;
	bool isFeatureDoubleMove(FeatureTypes eIndex) const;
	void changeFeatureDoubleMoveCount(FeatureTypes eIndex, int iChange);
	int getExtraTerrainAttackPercent(TerrainTypes eIndex) const;
	void changeExtraTerrainAttackPercent(TerrainTypes eIndex, int iChange);
	int getExtraTerrainDefensePercent(TerrainTypes eIndex) const;
	void changeExtraTerrainDefensePercent(TerrainTypes eIndex, int iChange);
	int getExtraFeatureAttackPercent(FeatureTypes eIndex) const;
	void changeExtraFeatureAttackPercent(FeatureTypes eIndex, int iChange);
	int getExtraFeatureDefensePercent(FeatureTypes eIndex) const;
	void changeExtraFeatureDefensePercent(FeatureTypes eIndex, int iChange);
	int getExtraUnitClassAttackModifier(UnitClassTypes eIndex) const;
	void changeExtraUnitClassAttackModifier(UnitClassTypes eIndex, int iChange);
	int getExtraUnitClassDefenseModifier(UnitClassTypes eIndex) const;
	void changeExtraUnitClassDefenseModifier(UnitClassTypes eIndex, int iChange);
	int getExtraUnitCombatModifier(UnitCombatTypes eIndex) const;
	void changeExtraUnitCombatModifier(UnitCombatTypes eIndex, int iChange);
	bool canAcquirePromotion(PromotionTypes ePromotion) const;
	bool canAcquireNegativePromotion(PromotionTypes ePromotion) const; //WTP, ray Negative Promotions - START
	void acquireAnyNegativePromotion(); //WTP, ray Negative Promotions - START
	void cleanseAllNegativePromotions(); //WTP, ray Negative Promotions - START
	bool hasNegativePromotion() const; //WTP, ray Negative Promotions - START
	bool testWillGetNegativePromotion() const;
	bool canAcquirePromotionAny() const;
	bool isPromotionValid(PromotionTypes ePromotion) const;
	bool isHasPromotion(PromotionTypes eIndex) const;
	bool isHasRealPromotion(PromotionTypes eIndex) const;
	void setHasRealPromotion(PromotionTypes eIndex, bool bValue);
	void changeFreePromotionCount(PromotionTypes eIndex, int iChange);
	void setFreePromotionCount(PromotionTypes eIndex, int iValue);
	void resetPromotions();
	void setPromotions(PromotionTypes ePromotion = NO_PROMOTION);

	int getFreePromotionCount(PromotionTypes eIndex) const;

	int getSubUnitCount() const;
	DllExport int getSubUnitsAlive() const;
	int getSubUnitsAlive(int iDamage) const;

	DllExport bool isEnemy(TeamTypes eTeam, const CvPlot* pPlot = NULL) const;
	bool isEnemy(CvPlot const& kPlot) const;
	bool isPotentialEnemy(TeamTypes eTeam, const CvPlot* pPlot = NULL) const;

	int getTriggerValue(EventTriggerTypes eTrigger, const CvPlot* pPlot, bool bCheckPlot) const;
	bool canApplyEvent(EventTypes eEvent) const;
	void applyEvent(EventTypes eEvent);
	int getImmobileTimer() const;
	void setImmobileTimer(int iNewValue);
	void changeImmobileTimer(int iChange);

	bool potentialWarAction(const CvPlot* pPlot) const;

	bool isAlwaysHostile(const CvPlot* pPlot) const;

	bool verifyStackValid();

	void setYieldStored(int iYieldAmount);
	int getYieldStored() const;
	YieldTypes getYield() const;
	bool isGoods() const;
	bool isExpertNativeTrader() const; // WTP
	bool hasAnyUnitInCargo() const;
	bool isYield() const;

	void changeBadCityDefenderCount(int iChange);
	int getBadCityDefenderCount() const;
	bool isCityDefender() const;
	void changeUnarmedCount(int iChange);
	int getUnarmedCount() const;

	int getUnitTravelTimer() const;
	void setUnitTravelTimer(int iValue);
	UnitTravelStates getUnitTravelState() const;
	void setUnitTravelState(UnitTravelStates eState, bool bShowEuropeScreen);

	bool setSailEurope(EuropeTypes eEurope);
	CvPlot* findEuropeArrivalPlot(const CvPlot& kTarget) const; // WTP: Europe plot nearest to kTarget by sea
	bool canSailEurope(EuropeTypes eEurope) const;

	void setHomeCity(CvCity* pNewValue);
	CvCity* getHomeCity() const;

	DllExport bool isOnMap() const
	{
		return isOnMap_(); 
	}
	
	bool isOnMap_() const
	{
		if (getUnitTravelState() != NO_UNIT_TRAVEL_STATE) 
			return false;
		if ((getX_INLINE() == INVALID_PLOT_COORD) || (getY_INLINE() == INVALID_PLOT_COORD))
			return false;
		if (isTempUnit())
			return false;
		return true;
	}

	const CvArtInfoUnit* getArtInfo(int i) const;
	DllExport char const* getButton() const;
	char const* getFullLengthIcon() const;

	bool isColonistLocked() const;
	void setColonistLocked(bool bNewValue);

	// expert queue - start
	// Sends a freshly trained expert to the colony it was queued for: travel automation of "Transport to City", the regular go-to order as
	// fallback. Nothing is stored: on arrival (or if the order breaks) the player decides what the unit does.
	void startExpertQueueTrip(CvCity& kSchool, CvCity* pTarget, ProfessionTypes eProfession);
	// expert queue - end

	// < JAnimals Mod Start >
	bool isBarbarian() const;
	void setBarbarian(bool bNewValue);
	// < JAnimals Mod End >
	// TAC - Trade Routes Advisor - koma13 - START
	bool isIgnoreDanger() const;
	void setIgnoreDanger(bool bNewValue);
	// TAC - Trade Routes Advisor - koma13 - END
	
	bool raidWeapons(CvCity* pCity);
	bool raidWeapons(CvUnit* pUnit);
	bool raidGoods(CvCity* pCity);


	// R&R, ray, Natives raiding party - START
	bool raidTreasury(CvCity* pCity);
	bool raidBuilding(CvCity* pCity);
	bool raidProduction(CvCity* pCity);
	bool raidScalp(CvCity* pCity);
	bool raidHarbor(CvCity* pCity);

	bool raidCity(CvCity* pCity);
	// R&R, ray, Natives raiding party - END

	virtual void read(FDataStreamBase* pStream);
	virtual void write(FDataStreamBase* pStream);
	void resetSavedData(int iID, UnitTypes eUnit, PlayerTypes eOwner, bool bConstructorCall, bool bIdentityChange = false);
	void read(CvSavegameReader reader);
	void write(CvSavegameWriter writer);

	virtual void AI_init(int iBirthmark) = 0;
	virtual void AI_uninit() = 0;
	virtual void AI_reset() = 0;
	virtual bool AI_update() = 0;
	virtual bool AI_europeUpdate() = 0;
	virtual bool AI_follow() = 0;
	virtual void AI_upgrade() = 0;
	virtual void AI_promote() = 0;
	virtual int AI_groupFirstVal() = 0;
	virtual int AI_groupSecondVal() = 0;
	virtual int AI_attackOdds(const CvPlot* pPlot, bool bPotentialEnemy) const = 0;
	virtual bool AI_bestCityBuild(CvCity* pCity, CvPlot** ppBestPlot = NULL, BuildTypes* peBestBuild = NULL, CvPlot* pIgnorePlot = NULL, CvUnit* pUnit = NULL, bool bAsync = false) = 0;
	virtual bool AI_isCityAIType() const = 0;
	virtual UnitAITypes AI_getUnitAIType() const = 0;
	virtual void AI_setUnitAIType(UnitAITypes eNewValue) = 0;
	virtual UnitAIStates AI_getUnitAIState() const = 0;
	virtual void AI_setUnitAIState(UnitAIStates eNewValue) = 0;
	virtual bool AI_hasAIChanged(int iNumTurns) const = 0;
	virtual int AI_sacrificeValue(const CvPlot* pPlot) const = 0;
	virtual CvPlot* AI_determineDestination(CvPlot** ppMissionPlot, MissionTypes* peMission, MissionAITypes* peMissionAI) = 0;
	virtual bool AI_moveFromTransport(CvPlot* pHintPlot) = 0;
	virtual bool AI_attackFromTransport(CvPlot* pHintPlot, int iLowOddsThreshold, int iHighOddsThreshold) = 0;
	virtual int AI_getMovePriority() const = 0;
	virtual void AI_doInitialMovePriority() = 0;
	virtual void AI_setMovePriority(int iNewValue) = 0;
	virtual void AI_doFound() = 0;
	virtual ProfessionTypes AI_getOldProfession() const = 0;
	virtual void AI_setOldProfession(ProfessionTypes eProfession) = 0;
	virtual ProfessionTypes AI_getIdealProfession() const = 0;
	virtual int AI_getBirthmark() const = 0;

	/*** TRIANGLETRADE 10/15/08 by DPII ***/
	bool canSailToAfrica(const CvPlot* pPlot, UnitTravelStates eNewState = NO_UNIT_TRAVEL_STATE) const;
	void sailToAfrica(UnitTravelStates eNewState = NO_UNIT_TRAVEL_STATE);
	// R&R, ray, Port Royal
	bool canSailToPortRoyal(const CvPlot* pPlot, UnitTravelStates eNewState = NO_UNIT_TRAVEL_STATE) const;
	void sailToPortRoyal(UnitTravelStates eNewState = NO_UNIT_TRAVEL_STATE);

	bool isProfessionalMilitary() const;

	// WTP, ray, helper methods for Python Event System - Spawning Units and Barbarians on Plots - START
	void spawnOwnPlayerUnitOnPlotOfUnit(int /*UnitClassTypes*/ iIndex) const;
	void spawnBarbarianUnitOnPlotOfUnit(int /*UnitClassTypes*/ iIndex) const;
	void spawnOwnPlayerUnitOnAdjacentPlotOfUnit(int /*UnitClassTypes*/ iIndex) const;
	void spawnBarbarianUnitOnAdjacentPlotOfUnit(int /*UnitClassTypes*/ iIndex) const;

	bool isOwnPlayerUnitOnAdjacentPlotOfUnit(int /*UnitClassTypes*/ iIndex) const;
	bool isBarbarianUnitOnAdjacentPlotOfUnit(int /*UnitClassTypes*/ iIndex) const;
	// WTP, ray, helper methods for Python Event System - Spawning Units and Barbarians on Plots - END

	bool isAllowDangerousPath() const;
	void setAllowDangerousPath(bool bNewValue, bool bRefreshUi = false);
	void groupTransportedYieldUnits(CvUnit* pYieldUnit);
	bool isTempUnit() const;

	bool is(UnitAIStates) const;
	bool is(UnitAITypes) const;
	
	bool canChangeProfession() const;

	bool isAllowDirectPath() const;
	void setAllowDirectPath(bool bNewValue, bool bRefreshUi = false);
	
	int getRemainingMovesAfterPFMoves(int iPFMoves) const;

	void writeDesyncLog(FILE* f) const;
	std::string CvUnit::debugString() const;
	bool canMoveIntoPeak() const;

	// Unit movement abilities that may change due to traits, promotions etc.
	struct UnitVariableMovementAbility
	{
		// Modifiers that may allow faster movement
		// Note that none of these toggle impassables
		int m_iEnemyRouteCount;
		int m_iHillOrPeakDoubleMoveCount;
		int m_iExtraMoves;
		int m_iExtraMoveDiscount;
		TerrainArray<int> m_ja_iTerrainDoubleMoveCount;
		FeatureArray<int> m_ja_iFeatureDoubleMoveCount;

		void reset()
		{
			m_iEnemyRouteCount = 0;
			m_iHillOrPeakDoubleMoveCount = 0;
			m_iExtraMoves = 0;
			m_iExtraMoveDiscount = 0;
			m_ja_iTerrainDoubleMoveCount.reset();
			m_ja_iFeatureDoubleMoveCount.reset();
		}
	};

protected:

	int m_iID;
	int m_iGroupID;
	int m_iHotKeyNumber;
	// int m_iX;
	// int m_iY;
	Coordinates m_coord;
	int m_iLastMoveTurn;
	int m_iGameTurnCreated;
	int m_iDamage;
	int m_iMoves;
	int m_iExperience;
	int m_iLevel;
	int m_iCargo;
	int m_iCargoCapacity;
	int m_iAttackPlotX;
	int m_iAttackPlotY;
	int m_iCombatTimer;
	int m_iCombatDamage;
	int m_iFortifyTurns;
	int m_iBlitzCount;
	int m_iAmphibCount;
	int m_iRiverCount;
	int m_iAlwaysHealCount;
	int m_iVisibilityRange;
	int m_iExtraWithdrawal;
	int m_iExtraBombardRate;
	int m_iExtraEnemyHeal;
	int m_iExtraNeutralHeal;
	int m_iExtraFriendlyHeal;
	int m_iSameTileHeal;
	int m_iAdjacentTileHeal;
	int m_iExtraCombatPercent;
	int m_iExtraCityAttackPercent;
	int m_iExtraCityDefensePercent;
	int m_iExtraHillsAttackPercent;
	int m_iExtraHillsDefensePercent;
	int m_iExtraDomesticBonusPercent;
	int m_iPillageChange;
	int m_iAnimalGoldChange; //WTP, ray, Animal Promotions increase gold from Animals
	int m_iSlaveRevoltReductionBonus; //WTP, ray, Slave Hunter and Slave Master
	int m_iSlaveWorkerProductionBonus; //WTP, ray, Slave Hunter and Slave Master
	int m_iAdditionalLawToCityUnit; // WTP, ray, Lawkeeper Promotion - START
	int m_iUpgradeDiscount;
	int m_iExperiencePercent;
	int m_iBaseCombat;
	DirectionTypes m_eFacingDirection;
	int m_iImmobileTimer;
	int m_iYieldStored;
	int m_iExtraWorkRate;
	int m_iUnitTravelTimer;
	int m_iBadCityDefenderCount;
	int m_iUnarmedCount;

	bool m_bMadeAttack;
	bool m_bPromotionReady;
	bool m_bDeathDelay;
	bool m_bCombatFocus;
	bool m_bInfoBarDirty;
	bool m_bColonistLocked;
	// < JAnimals Mod Start >
	bool m_bBarbarian;
	// < JAnimals Mod End >
	//TAC Whaling, ray
	bool m_bGatheringResource;
	//End TAC Whaling, ray
	// TAC - Trade Routes Advisor - koma13 - START
	bool m_bIgnoreDanger;
	// TAC - Trade Routes Advisor - koma13 - END

	PlayerTypes m_eOwner;
	PlayerTypes m_eCapturingPlayer;
	UnitTypes m_eUnitType;
	UnitTypes m_eLeaderUnitType;
	
	// WTP, Attached Land Leader
	bool m_bLeaderInitialBonusGranted;
	int m_iLeaderReadyTurn;
	CvWString m_szAttachedLeaderName;
	int m_iAttachedLeaderExperience;
	int m_iAttachedLeaderLevel;
	bool m_bAttachedLeaderInitialBonusGranted;
	EnumMap<PromotionTypes, bool> m_embAttachedLeaderPromotions;
	// WTP, Attached Land Leader - END
	
	CvUnitInfo *m_pUnitInfo;
	ProfessionTypes m_eProfession;

	// TAC - LbD - Ray - START
	int m_iLbDrounds;
	ProfessionTypes m_eLastProfession;
	int m_iLbDFreeReadyTurn;
	// TAC - LbD - Ray - END

	// WTP, ray, saving 1 more Profession for Fisher Issue - START
	int m_iLbDroundsBefore;
	ProfessionTypes m_eLastProfessionBefore;
	// WTP, ray, saving 1 more Profession for Fisher Issue - END

	//ray18
	int m_iMoneyToBuyLand;
	PlayerTypes m_ePlayerToBuyLand;
	//ray18 End

	// R&R, ray, Natives Trading - START
	int m_iAmountForNativeTrade;
	YieldTypes m_eYieldForNativeTrade;
	// R&R, ray, Natives Trading - END

	bool m_bAllowDangerousPath;
	bool m_bAllowDirectPath;

	int m_iPowderUsed; // WTP: black powder the artillery has fired, in hundredths

	// WTP: statistics of the transports of a human player (see doTransportStats), sampled at every turn change
	int m_aiTransportStat[NUM_TRANSPORT_STATS];
	EnumMap<YieldTypes, int> m_em_iTransportYieldTurns; // slots of the goods on board, summed over the turns
	// the goods on board by load: 4 numbers each (yield, amount, turn of the loading, place of the loading; packed place, see doTransportStats), the oldest first. A good that is
	// loaded in the same place in the same turn is one entry; unloaded goods leave the oldest entry of their yield first (noteTransportUnload)
	std::vector<int> m_aiTransportBatches;
	// the last turns in service, TS_LOG_RECORD numbers each: turn (the turn after the one that the line describes: the record is written at the turn change), place (x + 2 | (y + 2) << 12; off the map: 1 | travel state << 12), number of goods, then per
	// good (TS_LOG_PAIR_SIZE numbers): yield, amount, turn of the loading, place of the loading, place of the destination (0: none), distance to it (-1: unknown), turns it still takes at that time (-1: unknown)
	// A good that was unloaded in that turn (first in the record, before the goods on board) has the same numbers, but: place of the destination = place of the unloading,
	// distance = TS_LOG_UNLOADED (marks the pair), turns = -1
	std::vector<int> m_aiTransportLog;
	// the goods unloaded since the last turn change (not saved: a save game within a turn loses them), 5 numbers each: yield, amount, turn of the loading, place of the loading, place of the unloading
	std::vector<int> m_aiTransportUnloaded;
	// WTP: the statistics per good and per place, the snapshots for the last turns and the history (see TransportYieldStats, TSP_..., TSH_...)
	std::vector<int> m_aiTsYield; // NUM_TSY numbers per yield (empty until a good is noted)
	std::vector<int> m_aiTsPlaces;
	std::vector<int> m_aiTsSnapCur; // the counters at the start of the current and of the previous block (getTransportFlatStats)
	std::vector<int> m_aiTsSnapPrev;
	std::vector<int> m_aiTsPlacesSnapCur;
	std::vector<int> m_aiTsPlacesSnapPrev;
	std::vector<int> m_aiTsGoodPlaces; // the goods per place (TSGP_...), the snapshots for the last turns like the ones of the places
	std::vector<int> m_aiTsGoodPlacesSnapCur;
	std::vector<int> m_aiTsGoodPlacesSnapPrev;
	int m_iGarrisonTurns; // see getGarrisonTurns
	int m_iTsRecentBlock;
	std::vector<int> m_aiTsHistBase;
	std::vector<int> m_aiTsHistory;
	int m_iTsHistBlock;
	std::vector<int> m_aiTsxHistBase;
	std::vector<int> m_aiTsxHistory;
	int m_iTsxHistBlock;
	std::vector<int> m_aiTgIds; // the history per good and turn (TG_...; wtpGrowthRecord): gold received in sales, gold paid, value unloaded in colonies
	std::vector<int> m_aiTgRows;
	int m_iTgLastTurn;
	std::vector<int> m_aiTgBase; // the counters at the last record (TG_SIZE * NUM_YIELD_TYPES)
	void getTransportFlatStats(std::vector<int>& aiFlat) const; // stats, yield turns, yield stats, with the 3 sizes first
	void getTransportHistoryNow(std::vector<int>& aiNow) const;
	void getTransportExtraHistoryNow(std::vector<int>& aiNow) const;
	void addTransportPlace(int iPlace, int iAmount, int iValue, int iIdle);
	void addTransportGoodPlace(YieldTypes eYield, int iPlace, int iAmount, int iValue);
	void addTransportYieldStat(YieldTypes eYield, int iTsy, int iChange);
	void rollTransportStats(); // the snapshots and the history at the turn change (doTransportStats)

	UnitTravelStates m_eUnitTravelState;

	IDInfo m_combatUnit;
	IDInfo m_transportUnit;
	IDInfo m_homeCity;
	int m_iPostCombatPlotIndex;

	DomainArray<int> m_ja_iExtraDomainModifier;

	CvWString m_szName;
	CvString m_szScriptData;

	EnumMap<PromotionTypes, bool> m_embHasRealPromotion;
	PromotionArray<int> m_ja_iFreePromotionCount;
	TerrainArray<int> m_ja_iExtraTerrainAttackPercent;
	TerrainArray<int> m_ja_iExtraTerrainDefensePercent;
	FeatureArray<int> m_ja_iExtraFeatureAttackPercent;
	FeatureArray<int> m_ja_iExtraFeatureDefensePercent;
	UnitClassArray<int> m_ja_iExtraUnitClassAttackModifier;
	UnitClassArray<int> m_ja_iExtraUnitClassDefenseModifier;
	UnitCombatArray<int> m_ja_iExtraUnitCombatModifier;

	UnitVariableMovementAbility m_movementAbility;

	bool canAdvance(const CvPlot* pPlot, int iThreshold) const;
public:
	bool isBesieging(const CvPlot* pPlot) const; // WTP: siege
	CvCity* getSiegeTargetCity() const; // WTP: siege
	CvCity* getLiftSiegeCity() const; // WTP: siege
protected:

	int planBattle( CvBattleDefinition & kBattleDefinition ) const;
	int computeUnitsToDie( const CvBattleDefinition & kDefinition, bool bRanged, BattleUnitTypes iUnit ) const;
	bool verifyRoundsValid( const CvBattleDefinition & battleDefinition ) const;
	void increaseBattleRounds( CvBattleDefinition & battleDefinition ) const;
	int computeWaveSize( bool bRangedRound, int iAttackerMax, int iDefenderMax ) const;

	
	bool isCombatVisible(const CvUnit* pDefender) const;
	void resolveCombat(CvUnit* pDefender, CvPlot* pPlot, CvBattleDefinition& kBattle);

	void doUnitTravelTimer();
	void processPromotion(PromotionTypes ePromotion, int iChange);
	UnitCombatTypes getProfessionUnitCombatType(ProfessionTypes eProfession) const;
	void processUnitCombatType(UnitCombatTypes eUnitCombat, int iChange);
	void doUnloadYield(int iAmount);
	bool raidWeapons(std::vector<int>& aYields);
	bool isPrisonerOrSlave() const;
	void updateVisibilityCache(int iNewRange);

	// unit yield cache - start - Nightinggale
	void updateYieldCache();
	YieldTypes getYieldUncached() const;
	YieldTypes m_eCachedYield;
	// unit yield cache - end - Nightinggale
	int getCargoValue(TradeLocationTypes eLocation) const;

	EnumMap<PromotionTypes, bool> m_embisPromotionApplied;

public:
	void getDefenderCombatValues(CvUnit& kDefender, const CvPlot* pPlot, int iOurStrength, int iOurFirepower, int& iTheirOdds, int& iTheirStrength, int& iOurDamage, int& iTheirDamage, CombatDetails* pTheirDetails = NULL) const;
	int getForcedLaborFactor() const;
	int getDiscriminationFactor() const;

	bool isForcedLaborer() const;
};

inline bool CvUnit::isHasPromotion(PromotionTypes eIndex) const
{
	return m_embisPromotionApplied.get(eIndex);
}

inline bool CvUnit::is(UnitAIStates eUnitAIState) const
{
	return AI_getUnitAIState() == eUnitAIState;
}

inline bool CvUnit::is(UnitAITypes eUnitAI) const
{
	return AI_getUnitAIType() == eUnitAI;
}

#endif
