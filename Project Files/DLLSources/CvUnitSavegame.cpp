#include "CvGameCoreDLL.h"

#include "CvSavegame.h"

// set the default values
const UnitTypes defaultUnitType = NO_UNIT;
const DirectionTypes defaultFacingDirection = DIRECTION_SOUTH;
const int defaultID = 0;
const int defaultGroupID = FFreeList::INVALID_INDEX;
const int defaultHotKeyNumber = -1;
const int defaultX = INVALID_PLOT_COORD;
const int defaultY = INVALID_PLOT_COORD;
const int defaultLastMoveTurn = 0;
const int defaultGameTurnCreated = 0;
const int defaultDamage = 0;
const int defaultMoves = 0;
const int defaultExperience = 0;
const int defaultLevel = 1;
const int defaultCargo = 0;
const int defaultAttackPlotX = INVALID_PLOT_COORD;
const int defaultAttackPlotY = INVALID_PLOT_COORD;
const int defaultCombatTimer = 0;
const int defaultCombatDamage = 0;
const int defaultFortifyTurns = 0;

const int defaultExtraVisibilityRange = 0;

const int defaultImmobileTimer = 0;
const int defaultYieldStored = 0;
const int defaultExtraWorkRate = 0;
const int defaultUnitTravelTimer = 0;
const int defaultBadCityDefenderCount = 0;
const int defaultPostCombatPlotIndex = -1;
const int defaultLbDrounds = 0;
const int defaultLbDroundsBefore = 0;
const int defaultLbDFreeReadyTurn = 0;
const int defaultAmountForNativeTrade = 0;
const int defaultMoneyToBuyLand = 0;

const bool defaultMadeAttack = false;
const bool defaultPromotionReady = false;
const bool defaultDeathDelay = false;
const bool defaultCombatFocus = false;
const bool defaultColonistLocked = false;
const bool defaultGatheringResource = false;
const bool defaultIgnoreDanger = false;
const bool defaultAllowDangerousPath = false;
const bool defaultBarbarian = false;
const bool defaultAllowDirectPath = false;
const int defaultPowderUsed = 0; // WTP

const ProfessionTypes defaultProfession = NO_PROFESSION;
const ProfessionTypes defaultLastProfession = NO_PROFESSION;
const ProfessionTypes defaultLastProfessionBefore = NO_PROFESSION;
const PlayerTypes defaultPlayerToBuyLand = NO_PLAYER;
const YieldTypes defaultYieldForNativeTrade = NO_YIELD;
const UnitTravelStates defaultUnitTravelState = NO_UNIT_TRAVEL_STATE;
const PlayerTypes defaultOwner = NO_PLAYER;
const PlayerTypes defaultCapturingPlayer = NO_PLAYER;
const UnitTypes defaultLeaderUnitType =  NO_UNIT;
const bool defaultLeaderInitialBonusGranted = false;
const int defaultLeaderReadyTurn = 0;
const CvWString defaultAttachedLeaderName;
const int defaultAttachedLeaderExperience = 0;
const int defaultAttachedLeaderLevel = 1;
const bool defaultAttachedLeaderInitialBonusGranted = false;


// add to the end for backward savegame compatibility
enum SavegameVariableTypes
{
	UnitSave_END,
	UnitSave_Direction,
	UnitSave_UnitType,
	UnitSave_ID,
	UnitSave_GroupID,
	UnitSave_HotKeyNumber,
	UnitSave_Coordinates,
	UnitSave_LastMoveTurn,
	UnitSave_GameTurnCreated,
	UnitSave_Damage,
	UnitSave_Moves,
	UnitSave_Experience,
	UnitSave_Level,
	UnitSave_Cargo,
	UnitSave_AttackPlotX,
	UnitSave_AttackPlotY,
	UnitSave_CombatTimer,
	UnitSave_CombatDamage,
	UnitSave_FortifyTurns,

	UnitSave_ExtraVisibilityRange,

	UnitSave_ImmobileTimer,
	UnitSave_YieldStored,
	UnitSave_UnitTravelTimer,
	UnitSave_PostCombatPlotIndex,
	UnitSave_LbDrounds,
	UnitSave_AmountForNativeTrade,
	UnitSave_MoneyToBuyLand,

	UnitSave_MadeAttack,
	UnitSave_PromotionReady,
	UnitSave_DeathDelay,
	UnitSave_CombatFocus,
	UnitSave_ColonistLocked,
	UnitSave_GatheringResource,
	UnitSave_IgnoreDanger,

	UnitSave_Barbarian,

	UnitSave_Profession,
	UnitSave_LastProfession,
	UnitSave_PlayerToBuyLand,
	UnitSave_YieldForNativeTrade,
	UnitSave_UnitTravelState,
	UnitSave_Owner,
	UnitSave_CapturingPlayer,
	UnitSave_LeaderUnitType,

	UnitSave_combatUnit,
	UnitSave_transportUnit,
	UnitSave_homeCity,

	UnitSave_Name,
	UnitSave_ScriptData,

	UnitSave_HasRealPromotion,
	UnitSave_FreePromotionCount,

	UnitSave_LbDroundsBefore,
	UnitSave_LastProfessionBefore,

	UnitSave_AllowDangerousPath,
	UnitSave_AllowDirectPath,

	// WTP, Slave Emancipation
	UnitSave_LbDFreeReadyTurn,

	// WTP, Attached Land Leader
	UnitSave_AttachedLeaderName,
	UnitSave_AttachedLeaderExperience,
	UnitSave_AttachedLeaderLevel,
	UnitSave_AttachedLeaderPromotions,

	// WTP, Attached Land Leader - Initial Bonus
	UnitSave_LeaderInitialBonusGranted,
	UnitSave_AttachedLeaderInitialBonusGranted,

	// WTP, Attached Land Leader - Ready Turn
	UnitSave_LeaderReadyTurn,

	// WTP: black powder of land artillery
	UnitSave_PowderUsed,

	// WTP: statistics of the transports of a human player
	UnitSave_TransportStat0,
	UnitSave_TransportStat1,
	UnitSave_TransportStat2,
	UnitSave_TransportStat3,
	UnitSave_TransportStat4,
	UnitSave_TransportStat5,
	UnitSave_TransportStat6,
	UnitSave_TransportStat7,
	UnitSave_TransportStat8,
	UnitSave_TransportStat9,
	UnitSave_TransportStat10,
	UnitSave_TransportStat11,
	UnitSave_TransportStat12,
	UnitSave_TransportStat13,
	UnitSave_TransportYieldTurns,
	UnitSave_TransportLog, // (old format of a wip version, read and dropped)
	UnitSave_TransportLoadTurn,
	UnitSave_TransportLoadPlace,
	UnitSave_TransportLog2,
	UnitSave_TransportStat14,
	UnitSave_TransportLog3, // (the log with the turns to the destination per good; UnitSave_TransportLog2 is read and converted)
	UnitSave_TransportBatches, // (the goods on board by load; UnitSave_TransportLoadTurn and UnitSave_TransportLoadPlace are read and dropped)
	UnitSave_TransportStat15, // (taxes and fees, revenue by place, gold paid for goods loaded onto the ship: stats 15 to 21)
	UnitSave_TransportStat16,
	UnitSave_TransportStat17,
	UnitSave_TransportStat18,
	UnitSave_TransportStat19,
	UnitSave_TransportStat20,
	UnitSave_TransportStat21,
	UnitSave_TransportStat22,
	UnitSave_TransportStat23,
	UnitSave_TransportStat24,
	UnitSave_TransportStat25,
	UnitSave_TransportStat26,
	UnitSave_TransportStat27,
	UnitSave_TransportStat28,
	UnitSave_TransportStat29,
	UnitSave_TransportStat30,
	UnitSave_TransportStat31,
	UnitSave_TransportStat32,
	UnitSave_TransportStat33,
	UnitSave_TransportStat34,
	UnitSave_TransportStat35,
	UnitSave_TransportStat36,
	UnitSave_TransportStat37,
	UnitSave_TransportStat38,
	// (the danger: stats 39 to 41; the statistics per good and per place, the snapshots for the last turns, the history)
	UnitSave_TransportStat39,
	UnitSave_TransportStat40,
	UnitSave_TransportStat41,
	UnitSave_TsYield,
	UnitSave_TsPlaces,
	UnitSave_TsSnapCur,
	UnitSave_TsSnapPrev,
	UnitSave_TsPlacesSnapCur,
	UnitSave_TsPlacesSnapPrev,
	UnitSave_TsHistBase,
	UnitSave_TsHistory,
	UnitSave_TsRecentBlock,
	UnitSave_TsHistBlock,
	UnitSave_TsxHistBase, // WTP: the second history of the transport statistics (see CvUnit::TSX_...)
	UnitSave_TsxHistory,
	UnitSave_TsxHistBlock, // (the first version with 4 numbers per block: no longer used, read and thrown away)
	UnitSave_Tsx2HistBase, // WTP: the second history of the transport statistics (see CvUnit::TSX_...)
	UnitSave_Tsx2History,
	UnitSave_Tsx2HistBlock,
	// WTP: the histories with one entry per turn (the older ones above have blocks of 5 turns: read and converted, see wtpStatsConvertOldHistory)
	UnitSave_TsHistory1,
	UnitSave_TsHistBlock1,
	UnitSave_Tsx3History,
	UnitSave_Tsx3HistBlock,
	UnitSave_TgIds, // WTP: history per good (see CvUnit::recordTransportGoodHistory); new tags only at the END: the savegame stores the numbers of the tags
	UnitSave_TgRows,
	UnitSave_TgLastTurn,
	UnitSave_TgBase,
	UnitSave_TsGoodPlaces, // WTP: the goods per place of the transport statistics (see CvUnit::TSGP_...) and the snapshots for the last turns
	UnitSave_TsGoodPlacesSnapCur,
	UnitSave_TsGoodPlacesSnapPrev,
	UnitSave_GarrisonTurns, // WTP: new tags only at the END

	NUM_SAVE_ENUM_VALUES,
};

const char* getSavedEnumNameUnit(SavegameVariableTypes eType)
{
	switch (eType)
	{
	case UnitSave_END: return "UnitSave_END";
	case UnitSave_Direction: return "UnitSave_Direction";
	case UnitSave_UnitType: return "UnitSave_UnitType";
	case UnitSave_ID: return "UnitSave_ID";
	case UnitSave_GroupID: return "UnitSave_GroupID";
	case UnitSave_HotKeyNumber: return "UnitSave_HotKeyNumber";
	case UnitSave_Coordinates: return "UnitSave_Coordinates";
	case UnitSave_LastMoveTurn: return "UnitSave_LastMoveTurn";
	case UnitSave_GameTurnCreated: return "UnitSave_GameTurnCreated";
	case UnitSave_Damage: return "UnitSave_Damage";
	case UnitSave_Moves: return "UnitSave_Moves";
	case UnitSave_Experience: return "UnitSave_Experience";
	case UnitSave_Level: return "UnitSave_Level";
	case UnitSave_Cargo: return "UnitSave_Cargo";
	case UnitSave_AttackPlotX: return "UnitSave_AttackPlotX";
	case UnitSave_AttackPlotY: return "UnitSave_AttackPlotY";
	case UnitSave_CombatTimer: return "UnitSave_CombatTimer";
	case UnitSave_CombatDamage: return "UnitSave_CombatDamage";
	case UnitSave_FortifyTurns: return "UnitSave_FortifyTurns";

	case UnitSave_ExtraVisibilityRange: return "UnitSave_ExtraVisibilityRange";

	case UnitSave_ImmobileTimer: return "UnitSave_ImmobileTimer";
	case UnitSave_YieldStored: return "UnitSave_YieldStored";
	case UnitSave_UnitTravelTimer: return "UnitSave_UnitTravelTimer";
	case UnitSave_PostCombatPlotIndex: return "UnitSave_PostCombatPlotIndex";
	case UnitSave_LbDrounds: return "UnitSave_LbDrounds";
	case UnitSave_LbDroundsBefore: return "UnitSave_LbDroundsBefore";
	case UnitSave_AmountForNativeTrade: return "UnitSave_AmountForNativeTrade";
	case UnitSave_MoneyToBuyLand: return "UnitSave_MoneyToBuyLand";

	case UnitSave_MadeAttack: return "UnitSave_MadeAttack";
	case UnitSave_PromotionReady: return "UnitSave_PromotionReady";
	case UnitSave_DeathDelay: return "UnitSave_DeathDelay";
	case UnitSave_CombatFocus: return "UnitSave_CombatFocus";
	case UnitSave_ColonistLocked: return "UnitSave_ColonistLocked";
	case UnitSave_GatheringResource: return "UnitSave_GatheringResource";
	case UnitSave_IgnoreDanger: return "UnitSave_IgnoreDanger";
	case UnitSave_Barbarian: return "UnitSave_Barbarian";

	case UnitSave_Profession: return "UnitSave_Profession";
	case UnitSave_LastProfession: return "UnitSave_LastProfession";
	case UnitSave_LastProfessionBefore: return "UnitSave_LastProfessionBefore";
	case UnitSave_PlayerToBuyLand: return "UnitSave_PlayerToBuyLand";
	case UnitSave_YieldForNativeTrade: return "UnitSave_YieldForNativeTrade";
	case UnitSave_UnitTravelState: return "UnitSave_UnitTravelState";
	case UnitSave_Owner: return "UnitSave_Owner";
	case UnitSave_CapturingPlayer: return "UnitSave_CapturingPlayer";
	case UnitSave_LeaderUnitType: return "UnitSave_LeaderUnitType";

	case UnitSave_combatUnit: return "UnitSave_combatUnit";
	case UnitSave_transportUnit: return "UnitSave_transportUnit";
	case UnitSave_homeCity: return "UnitSave_homeCity";

	case UnitSave_Name: return "UnitSave_Name";
	case UnitSave_ScriptData: return "UnitSave_ScriptData";

	case UnitSave_HasRealPromotion: return "UnitSave_HasRealPromotion";
	case UnitSave_FreePromotionCount: return "UnitSave_FreePromotionCount";
	case UnitSave_AllowDangerousPath: return "UnitSave_AllowDangerousPath";
	case UnitSave_AllowDirectPath: return "UnitSave_AllowDirectPath";
	// WTP, Slave Emancipation
	case UnitSave_LbDFreeReadyTurn: return "UnitSave_LbDFreeReadyTurn";
	// WTP, Attached Land Leader
	case UnitSave_AttachedLeaderName: return "UnitSave_AttachedLeaderName";
	case UnitSave_AttachedLeaderExperience: return "UnitSave_AttachedLeaderExperience";
	case UnitSave_AttachedLeaderLevel: return "UnitSave_AttachedLeaderLevel";
	case UnitSave_AttachedLeaderPromotions: return "UnitSave_AttachedLeaderPromotions";
	case UnitSave_LeaderInitialBonusGranted: return "UnitSave_LeaderInitialBonusGranted";
	case UnitSave_AttachedLeaderInitialBonusGranted: return "UnitSave_AttachedLeaderInitialBonusGranted";
	case UnitSave_LeaderReadyTurn: return "UnitSave_LeaderReadyTurn";
	case UnitSave_PowderUsed: return "UnitSave_PowderUsed";
	case UnitSave_TransportStat0: return "UnitSave_TransportStat0";
	case UnitSave_TransportStat1: return "UnitSave_TransportStat1";
	case UnitSave_TransportStat2: return "UnitSave_TransportStat2";
	case UnitSave_TransportStat3: return "UnitSave_TransportStat3";
	case UnitSave_TransportStat4: return "UnitSave_TransportStat4";
	case UnitSave_TransportStat5: return "UnitSave_TransportStat5";
	case UnitSave_TransportStat6: return "UnitSave_TransportStat6";
	case UnitSave_TransportStat7: return "UnitSave_TransportStat7";
	case UnitSave_TransportStat8: return "UnitSave_TransportStat8";
	case UnitSave_TransportStat9: return "UnitSave_TransportStat9";
	case UnitSave_TransportStat10: return "UnitSave_TransportStat10";
	case UnitSave_TransportStat11: return "UnitSave_TransportStat11";
	case UnitSave_TransportStat12: return "UnitSave_TransportStat12";
	case UnitSave_TransportStat13: return "UnitSave_TransportStat13";
	case UnitSave_TransportYieldTurns: return "UnitSave_TransportYieldTurns";
	case UnitSave_TransportLog: return "UnitSave_TransportLog";
	case UnitSave_TransportLoadTurn: return "UnitSave_TransportLoadTurn";
	case UnitSave_TransportLoadPlace: return "UnitSave_TransportLoadPlace";
	case UnitSave_TransportLog2: return "UnitSave_TransportLog2";
	case UnitSave_TransportLog3: return "UnitSave_TransportLog3";
	case UnitSave_TransportStat14: return "UnitSave_TransportStat14";
	case UnitSave_TransportBatches: return "UnitSave_TransportBatches";
	case UnitSave_TransportStat15: return "UnitSave_TransportStat15";
	case UnitSave_TransportStat16: return "UnitSave_TransportStat16";
	case UnitSave_TransportStat17: return "UnitSave_TransportStat17";
	case UnitSave_TransportStat18: return "UnitSave_TransportStat18";
	case UnitSave_TransportStat19: return "UnitSave_TransportStat19";
	case UnitSave_TransportStat20: return "UnitSave_TransportStat20";
	case UnitSave_TransportStat21: return "UnitSave_TransportStat21";
	case UnitSave_TransportStat22: return "UnitSave_TransportStat22";
	case UnitSave_TransportStat23: return "UnitSave_TransportStat23";
	case UnitSave_TransportStat24: return "UnitSave_TransportStat24";
	case UnitSave_TransportStat25: return "UnitSave_TransportStat25";
	case UnitSave_TransportStat26: return "UnitSave_TransportStat26";
	case UnitSave_TransportStat27: return "UnitSave_TransportStat27";
	case UnitSave_TransportStat28: return "UnitSave_TransportStat28";
	case UnitSave_TransportStat29: return "UnitSave_TransportStat29";
	case UnitSave_TransportStat30: return "UnitSave_TransportStat30";
	case UnitSave_TransportStat31: return "UnitSave_TransportStat31";
	case UnitSave_TransportStat32: return "UnitSave_TransportStat32";
	case UnitSave_TransportStat33: return "UnitSave_TransportStat33";
	case UnitSave_TransportStat34: return "UnitSave_TransportStat34";
	case UnitSave_TransportStat35: return "UnitSave_TransportStat35";
	case UnitSave_TransportStat36: return "UnitSave_TransportStat36";
	case UnitSave_TransportStat37: return "UnitSave_TransportStat37";
	case UnitSave_TransportStat38: return "UnitSave_TransportStat38";
	case UnitSave_TransportStat39: return "UnitSave_TransportStat39";
	case UnitSave_TransportStat40: return "UnitSave_TransportStat40";
	case UnitSave_TransportStat41: return "UnitSave_TransportStat41";
	case UnitSave_TsYield: return "UnitSave_TsYield";
	case UnitSave_TsPlaces: return "UnitSave_TsPlaces";
	case UnitSave_TsSnapCur: return "UnitSave_TsSnapCur";
	case UnitSave_TsSnapPrev: return "UnitSave_TsSnapPrev";
	case UnitSave_TsPlacesSnapCur: return "UnitSave_TsPlacesSnapCur";
	case UnitSave_TsPlacesSnapPrev: return "UnitSave_TsPlacesSnapPrev";
	case UnitSave_TsGoodPlaces: return "UnitSave_TsGoodPlaces";
	case UnitSave_TsGoodPlacesSnapCur: return "UnitSave_TsGoodPlacesSnapCur";
	case UnitSave_TsGoodPlacesSnapPrev: return "UnitSave_TsGoodPlacesSnapPrev";
	case UnitSave_GarrisonTurns: return "UnitSave_GarrisonTurns";
	case UnitSave_TsHistBase: return "UnitSave_TsHistBase";
	case UnitSave_TsHistory: return "UnitSave_TsHistory";
	case UnitSave_TsRecentBlock: return "UnitSave_TsRecentBlock";
	case UnitSave_TsHistBlock: return "UnitSave_TsHistBlock";
	case UnitSave_TsxHistBase: return "UnitSave_TsxHistBase";
	case UnitSave_TsxHistory: return "UnitSave_TsxHistory";
	case UnitSave_TsxHistBlock: return "UnitSave_TsxHistBlock";
	case UnitSave_Tsx2HistBase: return "UnitSave_Tsx2HistBase";
	case UnitSave_Tsx2History: return "UnitSave_Tsx2History";
	case UnitSave_Tsx2HistBlock: return "UnitSave_Tsx2HistBlock";
	case UnitSave_TsHistory1: return "UnitSave_TsHistory1";
	case UnitSave_TsHistBlock1: return "UnitSave_TsHistBlock1";
	case UnitSave_Tsx3History: return "UnitSave_Tsx3History";
	case UnitSave_Tsx3HistBlock: return "UnitSave_Tsx3HistBlock";
	case UnitSave_TgIds: return "UnitSave_TgIds";
	case UnitSave_TgRows: return "UnitSave_TgRows";
	case UnitSave_TgLastTurn: return "UnitSave_TgLastTurn";
	case UnitSave_TgBase: return "UnitSave_TgBase";
	}
	FAssertMsg(0, "Missing case");
	return "";
}

int getNumSavedEnumValuesUnit()
{
	return NUM_SAVE_ENUM_VALUES;
}

// assign everything to default values
void CvUnit::resetSavedData(int iID, UnitTypes eUnit, PlayerTypes eOwner, bool bConstructorCall, bool bIdentityChange)
{
	m_eFacingDirection = defaultFacingDirection;
	m_eUnitType = eUnit;
	m_pUnitInfo = (NO_UNIT != m_eUnitType) ? &GC.getUnitInfo(m_eUnitType) : NULL;

	m_iID = iID;
	if (!bIdentityChange)
	{
		// Do not alter the existing group when only bIdentityChange is desired (required by hypothetical unit pathfinding)
		m_iGroupID = defaultGroupID;
	}
	m_iHotKeyNumber = defaultHotKeyNumber;
	m_coord.set(defaultX, defaultY);
	m_iLastMoveTurn = defaultLastMoveTurn;
	m_iGameTurnCreated = defaultGameTurnCreated;
	m_iDamage = defaultDamage;
	m_iMoves = defaultMoves;
	m_iExperience = defaultExperience;
	m_iLevel = defaultLevel;
	m_iCargo = defaultCargo;
	m_iAttackPlotX = defaultAttackPlotX;
	m_iAttackPlotY = defaultAttackPlotY;
	m_iCombatTimer = defaultCombatTimer;
	m_iCombatDamage = defaultCombatDamage;
	m_iFortifyTurns = defaultFortifyTurns;

	m_iImmobileTimer = defaultImmobileTimer;
	m_iYieldStored = defaultYieldStored;
	m_iExtraWorkRate = defaultExtraWorkRate;
	m_iUnitTravelTimer = defaultUnitTravelTimer;
	m_iBadCityDefenderCount = defaultBadCityDefenderCount;
	m_iPostCombatPlotIndex = defaultPostCombatPlotIndex;
	m_iLbDrounds = defaultLbDrounds;
	m_iLbDroundsBefore = defaultLbDroundsBefore;
	m_iLbDFreeReadyTurn = defaultLbDFreeReadyTurn;
	m_iAmountForNativeTrade = defaultAmountForNativeTrade;
	m_iMoneyToBuyLand = defaultMoneyToBuyLand;

	m_bMadeAttack = defaultMadeAttack;
	m_bPromotionReady = defaultPromotionReady;
	m_bDeathDelay = defaultDeathDelay;
	m_bCombatFocus = defaultCombatFocus;
	m_bColonistLocked = defaultColonistLocked;
	m_bGatheringResource = defaultGatheringResource;
	m_bIgnoreDanger = defaultIgnoreDanger;
	m_bAllowDangerousPath = defaultAllowDangerousPath;
	m_bAllowDirectPath = defaultAllowDirectPath;
	m_iPowderUsed = defaultPowderUsed;
	for (int iStat = 0; iStat < NUM_TRANSPORT_STATS; ++iStat)
	{
		m_aiTransportStat[iStat] = 0;
	}
	m_em_iTransportYieldTurns.reset();
	m_aiTransportLog.clear();
	m_aiTransportUnloaded.clear();
	m_aiTransportBatches.clear();
	m_aiTsYield.clear();
	m_aiTsPlaces.clear();
	m_aiTsSnapCur.clear();
	m_aiTsSnapPrev.clear();
	m_aiTsPlacesSnapCur.clear();
	m_aiTsPlacesSnapPrev.clear();
	m_aiTsGoodPlaces.clear();
	m_aiTsGoodPlacesSnapCur.clear();
	m_aiTsGoodPlacesSnapPrev.clear();
	m_iGarrisonTurns = 0;
	m_aiTsHistBase.clear();
	m_aiTsHistory.clear();
	m_aiTgIds.clear();
	m_aiTgRows.clear();
	m_iTgLastTurn = -1;
	m_aiTgBase.clear();
	m_iTsRecentBlock = -1;
	m_iTsHistBlock = -1;
	m_aiTsxHistBase.clear();
	m_aiTsxHistory.clear();
	m_iTsxHistBlock = -1;

	m_bBarbarian = defaultBarbarian;

	m_eProfession = defaultProfession;
	m_eLastProfession = defaultLastProfession;
	m_eLastProfessionBefore = defaultLastProfessionBefore;
	m_ePlayerToBuyLand = defaultPlayerToBuyLand;
	m_eYieldForNativeTrade = defaultYieldForNativeTrade;
	m_eUnitTravelState = defaultUnitTravelState;
	m_eOwner = eOwner;
	m_eCapturingPlayer = defaultCapturingPlayer;
	m_eLeaderUnitType = defaultLeaderUnitType;
	// WTP, Attached Land Leader
	m_bLeaderInitialBonusGranted = defaultLeaderInitialBonusGranted;
	m_iLeaderReadyTurn = defaultLeaderReadyTurn;
	m_szAttachedLeaderName.clear();
	m_iAttachedLeaderExperience = defaultAttachedLeaderExperience;
	m_iAttachedLeaderLevel = defaultAttachedLeaderLevel;
	m_bAttachedLeaderInitialBonusGranted = defaultAttachedLeaderInitialBonusGranted;
	m_embAttachedLeaderPromotions.reset();

	m_combatUnit.reset();
	m_transportUnit.reset();
	m_homeCity.reset();

	m_szName.clear();
	m_szScriptData.clear();

	m_embHasRealPromotion.reset();
	m_ja_iFreePromotionCount.reset();

 	resetPromotions();

}

void CvUnit::read(CvSavegameReader reader)
{
	reader.AssignClassType(SAVEGAME_CLASS_UNIT);

	// Init data before load
	// This will ensure that all variables not included in the savegame will have default values
	reset();

	// loop read all the variables
	// As long as each variable has a UnitSavegameVariables "header", order doesn't matter.
	// Variables can be read in any order and any number of variables can be skipped.
	bool bContinue = true;
	bool bOldTsHistory = false; // (a history in blocks of 5 turns was read: converted after the loop)
	bool bOldTsxHistory = false;
	while (bContinue)
	{
		SavegameVariableTypes eType;
		reader.Read(eType);

		switch (eType)
		{
		case UnitSave_END: bContinue = false; break;

		case UnitSave_Direction: reader.Read(m_eFacingDirection); break;
		case UnitSave_UnitType: reader.Read(m_eUnitType); break;

		case UnitSave_ID: reader.Read(m_iID); break;
		case UnitSave_GroupID: reader.Read(m_iGroupID); break;
		case UnitSave_HotKeyNumber: reader.Read(m_iHotKeyNumber); break;
		case UnitSave_Coordinates: reader.Read(m_coord); break;
		case UnitSave_LastMoveTurn: reader.Read(m_iLastMoveTurn); break;
		case UnitSave_GameTurnCreated: reader.Read(m_iGameTurnCreated); break;
		case UnitSave_Damage: reader.Read(m_iDamage); break;
		case UnitSave_Moves: reader.Read(m_iMoves); break;
		case UnitSave_Experience: reader.Read(m_iExperience); break;
		case UnitSave_Level: reader.Read(m_iLevel); break;
		case UnitSave_Cargo: reader.Read(m_iCargo); break;
		case UnitSave_AttackPlotX: reader.Read(m_iAttackPlotX); break;
		case UnitSave_AttackPlotY: reader.Read(m_iAttackPlotY); break;
		case UnitSave_CombatTimer: reader.Read(m_iCombatTimer); break;
		case UnitSave_CombatDamage: reader.Read(m_iCombatDamage); break;
		case UnitSave_FortifyTurns: reader.Read(m_iFortifyTurns); break;

		case UnitSave_ExtraVisibilityRange:
		{
			//reader.Read(m_iExtraVisibilityRange); break;
			int iTemp = 0;
			reader.Read(iTemp);
			break;
		}
		case UnitSave_ImmobileTimer: reader.Read(m_iImmobileTimer); break;
		case UnitSave_YieldStored: reader.Read(m_iYieldStored); break;
		case UnitSave_UnitTravelTimer: reader.Read(m_iUnitTravelTimer); break;
		case UnitSave_PostCombatPlotIndex: reader.Read(m_iPostCombatPlotIndex); break;
		case UnitSave_LbDrounds: reader.Read(m_iLbDrounds); break;
		case UnitSave_LbDroundsBefore: reader.Read(m_iLbDroundsBefore); break;
		case UnitSave_LbDFreeReadyTurn: reader.Read(m_iLbDFreeReadyTurn); break;
		case UnitSave_AmountForNativeTrade: reader.Read(m_iAmountForNativeTrade); break;
		case UnitSave_MoneyToBuyLand: reader.Read(m_iMoneyToBuyLand); break;

		case UnitSave_MadeAttack: reader.Read(m_bMadeAttack); break;
		case UnitSave_PromotionReady: reader.Read(m_bPromotionReady); break;
		case UnitSave_DeathDelay: reader.Read(m_bDeathDelay); break;
		case UnitSave_CombatFocus: reader.Read(m_bCombatFocus); break;
		case UnitSave_ColonistLocked: reader.Read(m_bColonistLocked); break;
		case UnitSave_GatheringResource: reader.Read(m_bGatheringResource); break;
		case UnitSave_IgnoreDanger: reader.Read(m_bIgnoreDanger); break;

		case UnitSave_Barbarian: reader.Read(m_bBarbarian); break;

		case UnitSave_Profession: reader.Read(m_eProfession); break;
		case UnitSave_LastProfession: reader.Read(m_eLastProfession); break;
		case UnitSave_LastProfessionBefore: reader.Read(m_eLastProfessionBefore); break;
		case UnitSave_PlayerToBuyLand: reader.Read(m_ePlayerToBuyLand); break;
		case UnitSave_YieldForNativeTrade: reader.Read(m_eYieldForNativeTrade); break;
		case UnitSave_UnitTravelState: reader.Read(m_eUnitTravelState); break;
		case UnitSave_Owner: reader.Read(m_eOwner); break;
		case UnitSave_CapturingPlayer: reader.Read(m_eCapturingPlayer); break;
		case UnitSave_LeaderUnitType: reader.Read(m_eLeaderUnitType); break;
		case UnitSave_AttachedLeaderName: reader.Read(m_szAttachedLeaderName); break;
		case UnitSave_AttachedLeaderExperience: reader.Read(m_iAttachedLeaderExperience); break;
		case UnitSave_AttachedLeaderLevel: reader.Read(m_iAttachedLeaderLevel); break;
		case UnitSave_AttachedLeaderPromotions: reader.Read(m_embAttachedLeaderPromotions); break;
		case UnitSave_LeaderInitialBonusGranted: reader.Read(m_bLeaderInitialBonusGranted); break;
		case UnitSave_AttachedLeaderInitialBonusGranted: reader.Read(m_bAttachedLeaderInitialBonusGranted); break;
		case UnitSave_LeaderReadyTurn: reader.Read(m_iLeaderReadyTurn); break;

		case UnitSave_combatUnit: reader.Read(m_combatUnit); break;
		case UnitSave_transportUnit: reader.Read(m_transportUnit); break;
		case UnitSave_homeCity: reader.Read(m_homeCity); break;

		case UnitSave_Name: reader.Read(m_szName); break;
		case UnitSave_ScriptData: reader.Read(m_szScriptData); break;

		case UnitSave_HasRealPromotion: reader.Read(m_embHasRealPromotion); break;
		case UnitSave_FreePromotionCount: reader.Read(m_ja_iFreePromotionCount); break;

		case UnitSave_AllowDangerousPath: reader.Read(m_bAllowDangerousPath); break;
		case UnitSave_AllowDirectPath: reader.Read(m_bAllowDirectPath); break;
		case UnitSave_PowderUsed: reader.Read(m_iPowderUsed); break;
		case UnitSave_TransportStat0: reader.Read(m_aiTransportStat[0]); break;
		case UnitSave_TransportStat1: reader.Read(m_aiTransportStat[1]); break;
		case UnitSave_TransportStat2: reader.Read(m_aiTransportStat[2]); break;
		case UnitSave_TransportStat3: reader.Read(m_aiTransportStat[3]); break;
		case UnitSave_TransportStat4: reader.Read(m_aiTransportStat[4]); break;
		case UnitSave_TransportStat5: reader.Read(m_aiTransportStat[5]); break;
		case UnitSave_TransportStat6: reader.Read(m_aiTransportStat[6]); break;
		case UnitSave_TransportStat7: reader.Read(m_aiTransportStat[7]); break;
		case UnitSave_TransportStat8: reader.Read(m_aiTransportStat[8]); break;
		case UnitSave_TransportStat9: reader.Read(m_aiTransportStat[9]); break;
		case UnitSave_TransportStat10: reader.Read(m_aiTransportStat[10]); break;
		case UnitSave_TransportStat11: reader.Read(m_aiTransportStat[11]); break;
		case UnitSave_TransportStat12: reader.Read(m_aiTransportStat[12]); break;
		case UnitSave_TransportStat13: reader.Read(m_aiTransportStat[13]); break;
		case UnitSave_TransportStat14: reader.Read(m_aiTransportStat[14]); break;
		case UnitSave_TransportStat15: reader.Read(m_aiTransportStat[15]); break;
		case UnitSave_TransportStat16: reader.Read(m_aiTransportStat[16]); break;
		case UnitSave_TransportStat17: reader.Read(m_aiTransportStat[17]); break;
		case UnitSave_TransportStat18: reader.Read(m_aiTransportStat[18]); break;
		case UnitSave_TransportStat19: reader.Read(m_aiTransportStat[19]); break;
		case UnitSave_TransportStat20: reader.Read(m_aiTransportStat[20]); break;
		case UnitSave_TransportStat21: reader.Read(m_aiTransportStat[21]); break;
		case UnitSave_TransportStat22: reader.Read(m_aiTransportStat[22]); break;
		case UnitSave_TransportStat23: reader.Read(m_aiTransportStat[23]); break;
		case UnitSave_TransportStat24: reader.Read(m_aiTransportStat[24]); break;
		case UnitSave_TransportStat25: reader.Read(m_aiTransportStat[25]); break;
		case UnitSave_TransportStat26: reader.Read(m_aiTransportStat[26]); break;
		case UnitSave_TransportStat27: reader.Read(m_aiTransportStat[27]); break;
		case UnitSave_TransportStat28: reader.Read(m_aiTransportStat[28]); break;
		case UnitSave_TransportStat29: reader.Read(m_aiTransportStat[29]); break;
		case UnitSave_TransportStat30: reader.Read(m_aiTransportStat[30]); break;
		case UnitSave_TransportStat31: reader.Read(m_aiTransportStat[31]); break;
		case UnitSave_TransportStat32: reader.Read(m_aiTransportStat[32]); break;
		case UnitSave_TransportStat33: reader.Read(m_aiTransportStat[33]); break;
		case UnitSave_TransportStat34: reader.Read(m_aiTransportStat[34]); break;
		case UnitSave_TransportStat35: reader.Read(m_aiTransportStat[35]); break;
		case UnitSave_TransportStat36: reader.Read(m_aiTransportStat[36]); break;
		case UnitSave_TransportStat37: reader.Read(m_aiTransportStat[37]); break;
		case UnitSave_TransportStat38: reader.Read(m_aiTransportStat[38]); break;
		case UnitSave_TransportStat39: reader.Read(m_aiTransportStat[39]); break;
		case UnitSave_TransportStat40: reader.Read(m_aiTransportStat[40]); break;
		case UnitSave_TransportStat41: reader.Read(m_aiTransportStat[41]); break;
		case UnitSave_TsYield: reader.Read(m_aiTsYield); break;
		case UnitSave_TsPlaces: reader.Read(m_aiTsPlaces); break;
		case UnitSave_TsSnapCur: reader.Read(m_aiTsSnapCur); break;
		case UnitSave_TsSnapPrev: reader.Read(m_aiTsSnapPrev); break;
		case UnitSave_TsPlacesSnapCur: reader.Read(m_aiTsPlacesSnapCur); break;
		case UnitSave_TsPlacesSnapPrev: reader.Read(m_aiTsPlacesSnapPrev); break;
		case UnitSave_TsGoodPlaces: reader.Read(m_aiTsGoodPlaces); break;
		case UnitSave_TsGoodPlacesSnapCur: reader.Read(m_aiTsGoodPlacesSnapCur); break;
		case UnitSave_TsGoodPlacesSnapPrev: reader.Read(m_aiTsGoodPlacesSnapPrev); break;
		case UnitSave_GarrisonTurns: reader.Read(m_iGarrisonTurns); break;
		case UnitSave_TsHistBase: reader.Read(m_aiTsHistBase); break;
		case UnitSave_TsHistory: reader.Read(m_aiTsHistory); bOldTsHistory = true; break;
		case UnitSave_TsHistory1: reader.Read(m_aiTsHistory); break;
		case UnitSave_TsRecentBlock: reader.Read(m_iTsRecentBlock); break;
		case UnitSave_TsHistBlock: reader.Read(m_iTsHistBlock); bOldTsHistory = true; break;
		case UnitSave_TsHistBlock1: reader.Read(m_iTsHistBlock); break;
		case UnitSave_TsxHistBase: { std::vector<int> aiOld; reader.Read(aiOld); break; } // (the first version, 4 numbers per block: thrown away)
		case UnitSave_TsxHistory: { std::vector<int> aiOld; reader.Read(aiOld); break; }
		case UnitSave_TsxHistBlock: { int iOld; reader.Read(iOld); break; }
		case UnitSave_Tsx2HistBase: reader.Read(m_aiTsxHistBase); break;
		case UnitSave_Tsx2History: reader.Read(m_aiTsxHistory); bOldTsxHistory = true; break;
		case UnitSave_Tsx3History: reader.Read(m_aiTsxHistory); break;
		case UnitSave_Tsx2HistBlock: reader.Read(m_iTsxHistBlock); bOldTsxHistory = true; break;
		case UnitSave_Tsx3HistBlock: reader.Read(m_iTsxHistBlock); break;
		case UnitSave_TgIds: reader.Read(m_aiTgIds); break;
		case UnitSave_TgRows: reader.Read(m_aiTgRows); break;
		case UnitSave_TgLastTurn: reader.Read(m_iTgLastTurn); break;
		case UnitSave_TgBase: reader.Read(m_aiTgBase); break;
		case UnitSave_TransportYieldTurns: reader.Read(m_em_iTransportYieldTurns); break;
		case UnitSave_TransportLog:
			{
				std::vector<int> aiOldLog;
				reader.Read(aiOldLog);
			}
			break;
		case UnitSave_TransportLoadTurn:
		case UnitSave_TransportLoadPlace:
		{
			// (old format of a wip version: one turn and place per good, read and dropped)
			EnumMap<YieldTypes, int> em_iDropped;
			reader.Read(em_iDropped);
			break;
		}
		case UnitSave_TransportBatches: reader.Read(m_aiTransportBatches); break;
		case UnitSave_TransportLog2:
			{
				// the old log has six numbers per good (no turns to the destination): converted, the turns are unknown (-1)
				std::vector<int> aiOldLog;
				reader.Read(aiOldLog);
				const int iOldPairSize = 6;
				const int iOldRecord = 4 + iOldPairSize * TS_LOG_PAIRS;
				m_aiTransportLog.clear();
				for (int iStart = 0; iStart + iOldRecord <= (int)aiOldLog.size(); iStart += iOldRecord)
				{
					for (int i = 0; i < 4; ++i)
					{
						m_aiTransportLog.push_back(aiOldLog[iStart + i]);
					}
					for (int iPair = 0; iPair < TS_LOG_PAIRS; ++iPair)
					{
						for (int i = 0; i < iOldPairSize; ++i)
						{
							m_aiTransportLog.push_back(aiOldLog[iStart + 4 + iPair * iOldPairSize + i]);
						}
						m_aiTransportLog.push_back(-1);
					}
				}
			}
			break;
		case UnitSave_TransportLog3: reader.Read(m_aiTransportLog); break;
		}
	}

	// WTP: the histories of the transport statistics of a save with blocks of 5 turns
	if (bOldTsHistory)
	{
		wtpStatsConvertOldHistory(m_aiTsHistory, m_iTsHistBlock, TSH_SIZE, true);
	}
	if (bOldTsxHistory)
	{
		wtpStatsConvertOldHistory(m_aiTsxHistory, m_iTsxHistBlock, TSX_SIZE, true);
	}

	// The unit is loaded. Now set up the cache according to the read data.

	FAssert(NO_UNIT != m_eUnitType);
	m_pUnitInfo = &GC.getUnitInfo(m_eUnitType);
	m_iBaseCombat = m_pUnitInfo->getCombat();

	// unit yield cache - start - Nightinggale
	updateYieldCache();
	// unit yield cache - end - Nightinggale

	// clear garbage from the savegame
	// due to the visibility range chache in CvPlot, this can't be done by simply not saving the data
	resetPromotions();

	// update profession/promotion cache
	if (getProfession() != NO_PROFESSION)
	{
		processProfessionStatsUnsaved(GC.getProfessionInfo(getProfession()), 1);
	}
	setPromotions();


}

void CvUnit::write(CvSavegameWriter writer)
{
	LogIntentHelper helper(writer, "CvUnit");

	writer.AssignClassType(SAVEGAME_CLASS_UNIT);

	// Write the data.
	// Use WriteSwitch since it will automatically include WriteSwitch in the savegame.
	// Also it will not save anything if the variable and the default values are identical.
	// If nothing is saved, the loading code will use the default values.
	// Less data saved/loaded means smaller savegames.

	writer.Write(UnitSave_Direction, m_eFacingDirection, defaultFacingDirection);
	writer.Write(UnitSave_UnitType, m_eUnitType, defaultUnitType);
	writer.Write(UnitSave_ID, m_iID, defaultID);
	writer.Write(UnitSave_GroupID, m_iGroupID, defaultGroupID);
	writer.Write(UnitSave_HotKeyNumber, m_iHotKeyNumber, defaultHotKeyNumber);
	writer.Write(UnitSave_Coordinates, m_coord);
	writer.Write(UnitSave_LastMoveTurn, m_iLastMoveTurn, defaultLastMoveTurn);
	writer.Write(UnitSave_GameTurnCreated, m_iGameTurnCreated, defaultGameTurnCreated);
	writer.Write(UnitSave_Damage, m_iDamage, defaultDamage);
	writer.Write(UnitSave_Moves, m_iMoves, defaultMoves);
	writer.Write(UnitSave_Experience, m_iExperience, defaultExperience);
	writer.Write(UnitSave_Level, m_iLevel, defaultLevel);
	writer.Write(UnitSave_Cargo, m_iCargo, defaultCargo);
	writer.Write(UnitSave_AttackPlotX, m_iAttackPlotX, defaultAttackPlotX);
	writer.Write(UnitSave_AttackPlotY, m_iAttackPlotY, defaultAttackPlotY);
	writer.Write(UnitSave_CombatTimer, m_iCombatTimer, defaultCombatTimer);
	writer.Write(UnitSave_CombatDamage, m_iCombatDamage, defaultCombatDamage);
	writer.Write(UnitSave_FortifyTurns, m_iFortifyTurns, defaultFortifyTurns);
	writer.Write(UnitSave_GarrisonTurns, m_iGarrisonTurns, 0);

	//writer.Write(UnitSave_ExtraVisibilityRange, m_iExtraVisibilityRange, defaultExtraVisibilityRange);

	writer.Write(UnitSave_ImmobileTimer, m_iImmobileTimer, defaultImmobileTimer);
	writer.Write(UnitSave_YieldStored, m_iYieldStored, defaultYieldStored);
	writer.Write(UnitSave_UnitTravelTimer, m_iUnitTravelTimer, defaultUnitTravelTimer);
	writer.Write(UnitSave_PostCombatPlotIndex, m_iPostCombatPlotIndex, defaultPostCombatPlotIndex);

	writer.Write(UnitSave_LbDrounds, m_iLbDrounds, defaultLbDrounds);
	writer.Write(UnitSave_LbDroundsBefore, m_iLbDroundsBefore, defaultLbDroundsBefore);
	writer.Write(UnitSave_LbDFreeReadyTurn, m_iLbDFreeReadyTurn, defaultLbDFreeReadyTurn);
	writer.Write(UnitSave_AmountForNativeTrade, m_iAmountForNativeTrade, defaultAmountForNativeTrade);
	writer.Write(UnitSave_MoneyToBuyLand, m_iMoneyToBuyLand, defaultMoneyToBuyLand);

	writer.Write(UnitSave_MadeAttack, m_bMadeAttack, defaultMadeAttack);
	writer.Write(UnitSave_PromotionReady, m_bPromotionReady, defaultPromotionReady);
	writer.Write(UnitSave_DeathDelay, m_bDeathDelay, defaultDeathDelay);
	writer.Write(UnitSave_CombatFocus, m_bCombatFocus, defaultCombatFocus);
	writer.Write(UnitSave_ColonistLocked, m_bColonistLocked, defaultColonistLocked);
	writer.Write(UnitSave_GatheringResource, m_bGatheringResource, defaultGatheringResource);
	writer.Write(UnitSave_IgnoreDanger, m_bIgnoreDanger, defaultIgnoreDanger);
	writer.Write(UnitSave_Barbarian, m_bBarbarian, defaultBarbarian);

	writer.Write(UnitSave_Profession, m_eProfession, defaultProfession);
	writer.Write(UnitSave_LastProfession, m_eLastProfession, defaultLastProfession);
	writer.Write(UnitSave_LastProfessionBefore, m_eLastProfessionBefore, defaultLastProfessionBefore);
	writer.Write(UnitSave_PlayerToBuyLand, m_ePlayerToBuyLand, defaultPlayerToBuyLand);
	writer.Write(UnitSave_YieldForNativeTrade, m_eYieldForNativeTrade, defaultYieldForNativeTrade);
	writer.Write(UnitSave_UnitTravelState, m_eUnitTravelState, defaultUnitTravelState);
	writer.Write(UnitSave_Owner, m_eOwner, defaultOwner);
	writer.Write(UnitSave_CapturingPlayer, m_eCapturingPlayer, defaultCapturingPlayer);
	writer.Write(UnitSave_LeaderUnitType, m_eLeaderUnitType, defaultLeaderUnitType);
	// WTP, Attached Land Leader
	writer.Write(UnitSave_AttachedLeaderName, m_szAttachedLeaderName);
	writer.Write(UnitSave_AttachedLeaderExperience, m_iAttachedLeaderExperience, defaultAttachedLeaderExperience);
	writer.Write(UnitSave_AttachedLeaderLevel, m_iAttachedLeaderLevel, defaultAttachedLeaderLevel);
	writer.Write(UnitSave_AttachedLeaderPromotions, m_embAttachedLeaderPromotions);
	writer.Write(UnitSave_LeaderInitialBonusGranted, m_bLeaderInitialBonusGranted, defaultLeaderInitialBonusGranted);
	writer.Write(UnitSave_AttachedLeaderInitialBonusGranted, m_bAttachedLeaderInitialBonusGranted, defaultAttachedLeaderInitialBonusGranted);
	writer.Write(UnitSave_LeaderReadyTurn, m_iLeaderReadyTurn, defaultLeaderReadyTurn);

	writer.Write(UnitSave_combatUnit, m_combatUnit);
	writer.Write(UnitSave_transportUnit, m_transportUnit);
	writer.Write(UnitSave_homeCity, m_homeCity);

	writer.Write(UnitSave_Name, m_szName);
	writer.Write(UnitSave_ScriptData, m_szScriptData);

	writer.Write(UnitSave_HasRealPromotion, m_embHasRealPromotion);
	writer.Write(UnitSave_FreePromotionCount, m_ja_iFreePromotionCount);
	writer.Write(UnitSave_AllowDangerousPath, m_bAllowDangerousPath, defaultAllowDangerousPath);
	writer.Write(UnitSave_AllowDirectPath, m_bAllowDirectPath, defaultAllowDirectPath);
	writer.Write(UnitSave_PowderUsed, m_iPowderUsed, defaultPowderUsed);
	writer.Write(UnitSave_TransportStat0, m_aiTransportStat[0], 0);
	writer.Write(UnitSave_TransportStat1, m_aiTransportStat[1], 0);
	writer.Write(UnitSave_TransportStat2, m_aiTransportStat[2], 0);
	writer.Write(UnitSave_TransportStat3, m_aiTransportStat[3], 0);
	writer.Write(UnitSave_TransportStat4, m_aiTransportStat[4], 0);
	writer.Write(UnitSave_TransportStat5, m_aiTransportStat[5], 0);
	writer.Write(UnitSave_TransportStat6, m_aiTransportStat[6], 0);
	writer.Write(UnitSave_TransportStat7, m_aiTransportStat[7], 0);
	writer.Write(UnitSave_TransportStat8, m_aiTransportStat[8], 0);
	writer.Write(UnitSave_TransportStat9, m_aiTransportStat[9], 0);
	writer.Write(UnitSave_TransportStat10, m_aiTransportStat[10], 0);
	writer.Write(UnitSave_TransportStat11, m_aiTransportStat[11], 0);
	writer.Write(UnitSave_TransportStat12, m_aiTransportStat[12], 0);
	writer.Write(UnitSave_TransportStat13, m_aiTransportStat[13], 0);
	writer.Write(UnitSave_TransportStat14, m_aiTransportStat[14], 0);
	writer.Write(UnitSave_TransportStat15, m_aiTransportStat[15], 0);
	writer.Write(UnitSave_TransportStat16, m_aiTransportStat[16], 0);
	writer.Write(UnitSave_TransportStat17, m_aiTransportStat[17], 0);
	writer.Write(UnitSave_TransportStat18, m_aiTransportStat[18], 0);
	writer.Write(UnitSave_TransportStat19, m_aiTransportStat[19], 0);
	writer.Write(UnitSave_TransportStat20, m_aiTransportStat[20], 0);
	writer.Write(UnitSave_TransportStat21, m_aiTransportStat[21], 0);
	writer.Write(UnitSave_TransportStat22, m_aiTransportStat[22], 0);
	writer.Write(UnitSave_TransportStat23, m_aiTransportStat[23], 0);
	writer.Write(UnitSave_TransportStat24, m_aiTransportStat[24], 0);
	writer.Write(UnitSave_TransportStat25, m_aiTransportStat[25], 0);
	writer.Write(UnitSave_TransportStat26, m_aiTransportStat[26], 0);
	writer.Write(UnitSave_TransportStat27, m_aiTransportStat[27], 0);
	writer.Write(UnitSave_TransportStat28, m_aiTransportStat[28], 0);
	writer.Write(UnitSave_TransportStat29, m_aiTransportStat[29], 0);
	writer.Write(UnitSave_TransportStat30, m_aiTransportStat[30], 0);
	writer.Write(UnitSave_TransportStat31, m_aiTransportStat[31], 0);
	writer.Write(UnitSave_TransportStat32, m_aiTransportStat[32], 0);
	writer.Write(UnitSave_TransportStat33, m_aiTransportStat[33], 0);
	writer.Write(UnitSave_TransportStat34, m_aiTransportStat[34], 0);
	writer.Write(UnitSave_TransportStat35, m_aiTransportStat[35], 0);
	writer.Write(UnitSave_TransportStat36, m_aiTransportStat[36], 0);
	writer.Write(UnitSave_TransportStat37, m_aiTransportStat[37], 0);
	writer.Write(UnitSave_TransportStat38, m_aiTransportStat[38], 0);
	writer.Write(UnitSave_TransportStat39, m_aiTransportStat[39], 0);
	writer.Write(UnitSave_TransportStat40, m_aiTransportStat[40], 0);
	writer.Write(UnitSave_TransportStat41, m_aiTransportStat[41], 0);
	if (!m_aiTsYield.empty())
	{
		writer.Write(UnitSave_TsYield, m_aiTsYield);
	}
	if (!m_aiTsPlaces.empty())
	{
		writer.Write(UnitSave_TsPlaces, m_aiTsPlaces);
	}
	if (!m_aiTsSnapCur.empty())
	{
		writer.Write(UnitSave_TsSnapCur, m_aiTsSnapCur);
	}
	if (!m_aiTsSnapPrev.empty())
	{
		writer.Write(UnitSave_TsSnapPrev, m_aiTsSnapPrev);
	}
	if (!m_aiTsPlacesSnapCur.empty())
	{
		writer.Write(UnitSave_TsPlacesSnapCur, m_aiTsPlacesSnapCur);
	}
	if (!m_aiTsPlacesSnapPrev.empty())
	{
		writer.Write(UnitSave_TsPlacesSnapPrev, m_aiTsPlacesSnapPrev);
	}
	if (!m_aiTsGoodPlaces.empty())
	{
		writer.Write(UnitSave_TsGoodPlaces, m_aiTsGoodPlaces);
	}
	if (!m_aiTsGoodPlacesSnapCur.empty())
	{
		writer.Write(UnitSave_TsGoodPlacesSnapCur, m_aiTsGoodPlacesSnapCur);
	}
	if (!m_aiTsGoodPlacesSnapPrev.empty())
	{
		writer.Write(UnitSave_TsGoodPlacesSnapPrev, m_aiTsGoodPlacesSnapPrev);
	}
	if (!m_aiTsHistBase.empty())
	{
		writer.Write(UnitSave_TsHistBase, m_aiTsHistBase);
	}
	if (!m_aiTsHistory.empty())
	{
		writer.Write(UnitSave_TsHistory1, m_aiTsHistory);
	}
	writer.Write(UnitSave_TsRecentBlock, m_iTsRecentBlock, -1);
	writer.Write(UnitSave_TsHistBlock1, m_iTsHistBlock, -1);
	if (!m_aiTsxHistBase.empty())
	{
		writer.Write(UnitSave_Tsx2HistBase, m_aiTsxHistBase);
	}
	if (!m_aiTsxHistory.empty())
	{
		writer.Write(UnitSave_Tsx3History, m_aiTsxHistory);
	}
	writer.Write(UnitSave_Tsx3HistBlock, m_iTsxHistBlock, -1);
	if (!m_aiTgIds.empty())
	{
		writer.Write(UnitSave_TgIds, m_aiTgIds);
	}
	if (!m_aiTgRows.empty())
	{
		writer.Write(UnitSave_TgRows, m_aiTgRows);
	}
	if (!m_aiTgBase.empty())
	{
		writer.Write(UnitSave_TgBase, m_aiTgBase);
	}
	writer.Write(UnitSave_TgLastTurn, m_iTgLastTurn, -1);
	writer.Write(UnitSave_TransportYieldTurns, m_em_iTransportYieldTurns);
	if (!m_aiTransportLog.empty())
	{
		writer.Write(UnitSave_TransportLog3, m_aiTransportLog);
	}
	if (!m_aiTransportBatches.empty())
	{
		writer.Write(UnitSave_TransportBatches, m_aiTransportBatches);
	}

	writer.Write(UnitSave_END);
}
