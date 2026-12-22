// buttonPopup.cpp

#include "CvGameCoreDLL.h"
#include "CvDLLButtonPopup.h"
#include <algorithm>
#include <ctime>
#include <set>
#include <utility>
#include "CvGlobals.h"
#include "CvPlayerAI.h"
#include "CvGameAI.h"
#include "CvTeamAI.h"

// WTP: the button number of a waypoint on the map in the windows "Select destination" and of the waypoint of a settlement: WP_BUTTON_BASE + x * 1000 + y. The colonies
// have their ID as button number, and the IDs of colonies are not small (106502 happened), so the base lies far above every ID (a base of 100000 took the colony
// Willemstad for a waypoint at (6,502): the order had no destination plot and crashed the game)
static const int WP_BUTTON_BASE = 1000000000;

#include "CvMap.h"
#include "CvPlot.h"
#include "CvArtFileMgr.h"
#include "CyCity.h"
#include "CvTradeRoute.h"
#include "CyArgsList.h"
#include "CvPopupReturn.h"
#include "CvInfos.h"
#include "CvInitCore.h"
#include "CvGameTextMgr.h"
#include "CvDLLPythonIFaceBase.h"
#include "CvDLLInterfaceIFaceBase.h"
#include "CvDLLEntityIFaceBase.h"
#include "CvGameCoreUtils.h"
#include "CvDLLEngineIFaceBase.h"
#include "CvDLLEventReporterIFaceBase.h"
#include "CvPythonCaller.h"
#include "DesyncMonitor.h"

// (behind the includes: the helpers use gDLL->getInterfaceIFace())
// expert queue - start
// Request popup: true = all cities (default): the experts the school of any city of the player can teach; the entries made in this mode may be
// trained by any school. false = this city: only the experts the school of the city of the popup can teach; the entries made in this mode
// are only for the school of this city. Changed by the button at the top of the popup, which opens the popup again. Local to the player
// (user interface only).
// WTP: third mode: buy in Europe. The entries made in it are bought at turn start (switch and gold reserve in the main interface),
// the expert sails over and goes to his job by himself.
enum { EXPERT_QUEUE_MODE_ALL, EXPERT_QUEUE_MODE_CITY, EXPERT_QUEUE_MODE_EUROPE, NUM_EXPERT_QUEUE_MODES };
static int s_iExpertQueueMode = EXPERT_QUEUE_MODE_ALL;
static const int EXPERT_QUEUE_TOGGLE_BUTTON = 1000; // button number of that button
static void handleExpertQueueQuickMenu(PopupReturn* pPopupReturn, CvPopupInfo& info); // WTP: quick menu of a job (below)

// Spinners of the request popup (launchExpertQueueJobPopup). Count spinner: the profession of a job, or NUM_PROFESSION_TYPES + unit for
// an expert without a job. The priority spinner of the same row has the same number behind all count spinners.
static int expertQueueCountSpinner(ProfessionTypes eProfession, UnitTypes eUnit)
{
	return (eProfession != NO_PROFESSION) ? (int)eProfession : NUM_PROFESSION_TYPES + (int)eUnit;
}

static int expertQueuePrioritySpinner(ProfessionTypes eProfession, UnitTypes eUnit)
{
	return NUM_PROFESSION_TYPES + NUM_UNIT_TYPES + expertQueueCountSpinner(eProfession, eUnit);
}

// The entries of one row of the popup: a job at a spot (eProfession, iCityPlot) or an expert without a job (eUnit) for the city.
static void getExpertQueueRowEntries(const CvPlayer& kPlayer, int iCityID, ProfessionTypes eProfession, UnitTypes eUnit, int iCityPlot, std::vector<int>& aiIDs)
{
	const bool bEurope = (s_iExpertQueueMode == EXPERT_QUEUE_MODE_EUROPE);
	for (int i = 0; i < kPlayer.getExpertQueueSize(); ++i)
	{
		const CvPlayer::ExpertQueueEntry& kEntry = kPlayer.getExpertQueueEntry(i);
		if (kEntry.iCityID != iCityID || kPlayer.isExpertQueueEuropeEntry(i) != bEurope)
		{
			continue;
		}
		if (eProfession != NO_PROFESSION ? (kEntry.eProfession == eProfession && kEntry.iCityPlot == iCityPlot) : (kEntry.eProfession == NO_PROFESSION && kEntry.eUnit == eUnit))
		{
			aiIDs.push_back(kEntry.iID);
		}
	}
}

// Rank of the first entry of a row (0 = no rank or nothing queued), its ID (-1 = nothing queued) and the school the rank counts for (-1 = no rank).
static int getExpertQueueRowRank(const CvPlayer& kPlayer, int iCityID, ProfessionTypes eProfession, UnitTypes eUnit, int iCityPlot, int& iFirstID, int& iRankSchool)
{
	std::vector<int> aiIDs;
	getExpertQueueRowEntries(kPlayer, iCityID, eProfession, eUnit, iCityPlot, aiIDs);
	iFirstID = aiIDs.empty() ? -1 : aiIDs[0];
	iRankSchool = -1;
	if (aiIDs.empty())
	{
		return 0;
	}
	const CvPlayer::ExpertQueueEntry& kEntry = kPlayer.getExpertQueueEntry(kPlayer.getExpertQueueIndex(aiIDs[0]));
	iRankSchool = (kEntry.iRank > 0) ? kEntry.iRankCity : -1;
	return kEntry.iRank;
}

// What the popup asks for one row: iWanted experts, the first of them with rank iRank (0 = none, -1 = no rank spinner in this row).
// aiIDs: the entries of the row now. The popup cannot react to its own spinners while it is open, so everything is resolved when OK is pressed.
struct ExpertQueueRowRequest
{
	ProfessionTypes eProfession;
	UnitTypes eUnit;
	int iCityPlot;
	int iWanted;
	int iRank;
	std::vector<int> aiIDs;
};

static bool isExpertQueueRowRequestBefore(const ExpertQueueRowRequest& kFirst, const ExpertQueueRowRequest& kSecond)
{
	return kFirst.iRank < kSecond.iRank;
}

// Sends what the popup asks for. The synced side checks everything again (CvPlayer::setExpertQueueEntryRank).
// 1. Experts that are no longer wanted are removed first: their ranks become free, the ranks behind them move up.
// 2. Then the experts that are added or get a new rank, the smallest rank first: a rank above the next free one becomes the next free one
//    ("6" while nothing is ranked becomes 1), and a rank another expert has is swapped: that expert takes the old rank of this row.
// bSchoolOnly: the experts that are added are only for the school of the city iCityID (mode "this city" of the popup)
static void syncExpertQueueRows(PlayerTypes ePlayer, int iCityID, std::vector<ExpertQueueRowRequest>& aRows, bool bSchoolOnly)
{
	const int iSchoolFlag = (s_iExpertQueueMode == EXPERT_QUEUE_MODE_EUROPE) ? CvPlayer::EXPERT_QUEUE_EUROPE_FLAG : (bSchoolOnly ? CvPlayer::EXPERT_QUEUE_SCHOOL_ONLY_FLAG : 0);
	const CvPlayer& kPlayer = GET_PLAYER(ePlayer);
	for (uint i = 0; i < aRows.size(); ++i)
	{
		ExpertQueueRowRequest& kRow = aRows[i];
		getExpertQueueRowEntries(kPlayer, iCityID, kRow.eProfession, kRow.eUnit, kRow.iCityPlot, kRow.aiIDs);
		if (kRow.aiIDs.empty() && kRow.iRank > 0 && kRow.iWanted < 1)
		{
			kRow.iWanted = 1; // a rank for a row without experts means one expert
		}
		for (int j = (int)kRow.aiIDs.size() - 1; j >= kRow.iWanted; --j)
		{
			gDLL->sendPlayerAction(ePlayer, PLAYER_ACTION_EXPERT_QUEUE_REMOVE, kRow.aiIDs[j], -1, -1);
		}
	}
	std::stable_sort(aRows.begin(), aRows.end(), isExpertQueueRowRequestBefore);
	for (uint i = 0; i < aRows.size(); ++i)
	{
		const ExpertQueueRowRequest& kRow = aRows[i];
		const int iRank = std::max(0, kRow.iRank);
		for (int j = (int)kRow.aiIDs.size(); j < kRow.iWanted; ++j)
		{
			const int iNewRank = (j == 0) ? iRank : 0; // only the first expert of the row gets the rank
			if (kRow.eProfession != NO_PROFESSION)
			{
				// iData3 = 256 * rank + city plot index + 1, plus the flag of the school (see CvPlayer::doAction, PLAYER_ACTION_EXPERT_QUEUE_ADD)
				gDLL->sendPlayerAction(ePlayer, PLAYER_ACTION_EXPERT_QUEUE_ADD, iCityID, kRow.eProfession, iNewRank * 256 + kRow.iCityPlot + 1 + iSchoolFlag);
			}
			else
			{
				gDLL->sendPlayerAction(ePlayer, PLAYER_ACTION_EXPERT_QUEUE_ADD_FREE, kRow.eUnit, iCityID, iNewRank + iSchoolFlag);
			}
		}
		if (kRow.iRank >= 0 && !kRow.aiIDs.empty() && kRow.iWanted > 0 && iRank != kPlayer.getExpertQueueEntry(kPlayer.getExpertQueueIndex(kRow.aiIDs[0])).iRank)
		{
			gDLL->sendPlayerAction(ePlayer, PLAYER_ACTION_EXPERT_QUEUE_SET_RANK, kRow.aiIDs[0], iRank, -1);
		}
	}
}

// Second spinner of a row: the rank of its first expert. 0 = no rank (the expert waits behind all ranked ones, in the order of entry).
// The ranks count per school: the ranking is that of the school of this city if it can teach the expert, otherwise the one of the first
// city that can (see CvPlayer::getExpertQueueRankSchool). A rank in the ranking of another school is marked with a star.
// The popup cannot react to its spinners while it is open (no change event), so any number up to the highest rank that can exist is
// offered; conflicts (a rank set twice) and too high ranks are resolved when OK is pressed (syncExpertQueueRows).
// eRankUnit: the expert of the row (the school depends on it). iRowBound: number of rows of the popup.
static void addExpertQueuePrioritySpinner(CvPopup* pPopup, const CvPlayer& kPlayer, int iCityID, ProfessionTypes eProfession, UnitTypes eUnit, int iCityPlot, UnitTypes eRankUnit, int iRowBound, bool bSchoolOnly)
{
	int iFirstID;
	int iSchool;
	const int iRank = getExpertQueueRowRank(kPlayer, iCityID, eProfession, eUnit, iCityPlot, iFirstID, iSchool);
	if (iSchool == -1)
	{
		iSchool = kPlayer.getExpertQueueRankSchool(iCityID, eRankUnit, bSchoolOnly ? iCityID : -1); // (a new entry of the mode "this city" is ranked in the school of this city)
	}
	const int iMax = std::max(kPlayer.getExpertQueueMaxRank(iSchool, -1) + iRowBound, iRank);
	const CvCity* pSchoolCity = kPlayer.getCity(iSchool);
	const bool bOtherSchool = (iSchool != iCityID && pSchoolCity != NULL);
	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText(bOtherSchool ? "TXT_KEY_EXPERT_QUEUE_PRIORITY_OTHER" : "TXT_KEY_EXPERT_QUEUE_PRIORITY"));
	gDLL->getInterfaceIFace()->popupCreateSpinBox(pPopup, expertQueuePrioritySpinner(eProfession, eUnit),
		bOtherSchool ? gDLL->getText("TXT_KEY_EXPERT_QUEUE_PRIORITY_HELP_OTHER", pSchoolCity->getName().GetCString()) : gDLL->getText("TXT_KEY_EXPERT_QUEUE_PRIORITY_HELP"), iRank, 1, iMax, 0);
}
// The rows of each section of the request popup are sorted like the choice popup of a graduating student: alphabetically by the name of the expert,
// the Veteran Infantry first (see wtpEducationEntryLess). Same names: the order of the game data stays.
static bool isExpertQueueUnitNameBefore(const std::pair<CvWString, int>& kFirst, const std::pair<CvWString, int>& kSecond)
{
	const bool bVeteranFirst = (strcmp(GC.getUnitInfo((UnitTypes)kFirst.second).getType(), "UNIT_VETERAN_INFANTRY") == 0);
	const bool bVeteranSecond = (strcmp(GC.getUnitInfo((UnitTypes)kSecond.second).getType(), "UNIT_VETERAN_INFANTRY") == 0);
	if (bVeteranFirst != bVeteranSecond)
	{
		return bVeteranFirst;
	}
	const int iCompare = _wcsicoll(kFirst.first.GetCString(), kSecond.first.GetCString());
	return iCompare < 0;
}

// All units in the order of their names (the rows of the popup that show an expert without a job).
static void getExpertQueueSortedUnits(std::vector<UnitTypes>& aeUnits)
{
	std::vector<std::pair<CvWString, int> > aNames;
	for (UnitTypes eUnit = FIRST_UNIT; eUnit < NUM_UNIT_TYPES; ++eUnit)
	{
		aNames.push_back(std::make_pair(CvWString(GC.getUnitInfo(eUnit).getDescription()), (int)eUnit));
	}
	std::stable_sort(aNames.begin(), aNames.end(), isExpertQueueUnitNameBefore);
	aeUnits.clear();
	for (uint i = 0; i < aNames.size(); ++i)
	{
		aeUnits.push_back((UnitTypes)aNames[i].second);
	}
}

// All jobs in the order of the names of their experts (the rows of the first section). Jobs without an expert come last.
static bool isExpertQueueProfessionNameBefore(const std::pair<CvWString, int>& kFirst, const std::pair<CvWString, int>& kSecond)
{
	return isExpertQueueUnitNameBefore(std::make_pair(kFirst.first, kFirst.second / 10000), std::make_pair(kSecond.first, kSecond.second / 10000));
}

static void getExpertQueueSortedProfessions(const CvPlayer& kPlayer, std::vector<ProfessionTypes>& aeProfessions)
{
	std::vector<std::pair<CvWString, int> > aNames;
	std::vector<ProfessionTypes> aeNoExpert;
	for (ProfessionTypes eProfession = FIRST_PROFESSION; eProfession < NUM_PROFESSION_TYPES; ++eProfession)
	{
		const UnitTypes eExpert = kPlayer.getExpertUnitForProfession(eProfession);
		if (eExpert == NO_UNIT)
		{
			aeNoExpert.push_back(eProfession);
		}
		else
		{
			// (the number of the job is kept in a second list: the sort key of a pair is the name, the value the unit)
			aNames.push_back(std::make_pair(CvWString(GC.getUnitInfo(eExpert).getDescription()), (int)eExpert * 10000 + (int)eProfession));
		}
	}
	std::stable_sort(aNames.begin(), aNames.end(), isExpertQueueProfessionNameBefore);
	aeProfessions.clear();
	for (uint i = 0; i < aNames.size(); ++i)
	{
		aeProfessions.push_back((ProfessionTypes)(aNames[i].second % 10000));
	}
	aeProfessions.insert(aeProfessions.end(), aeNoExpert.begin(), aeNoExpert.end());
}
// expert queue - end

// Public Functions...

#define PASSWORD_DEFAULT (L"*****")

// static class to allow launch and clicked code for a popup to be put together
// being a static class rather than just two functions allows adding enums, which can only be used inside the class
// this in turn allows assigning enums to button IDs without risking name clashes between popup windows
template <int T>
class PopupButtonContainer
{
};

class PopupButtonContainerBase
{
public:
	virtual bool launchButtonPopup(CvPopup* pPopup, CvPopupInfo &info) = 0;
	virtual void OnOkClicked(CvPopup* pPopup, PopupReturn *pPopupReturn, CvPopupInfo &info) = 0;
	virtual void OnAltExecute(CvPopup& popup, const PopupReturn& popupReturn, CvPopupInfo &info) {}
	virtual void OnEscape(CvPopup& pPopup, CvPopupInfo &info) {}
	virtual void OnFocus(CvPopup* pPopup, CvPopupInfo &info) {}

	static PopupButtonContainerBase* getNew(ButtonPopupTypes eType);
};

class PopupButtonContainerCancelOnEscape : public PopupButtonContainerBase
{
public:
	void OnEscape(CvPopup& pPopup, CvPopupInfo &info)
	{
		gDLL->getInterfaceIFace()->popupSetAsCancelled(&pPopup);
	}
};


template <>
class PopupButtonContainer<BUTTONPOPUP_MAIN_MENU> : public PopupButtonContainerCancelOnEscape
{
	enum PopupButtonsMainMenu
	{
		PopupButtonsMainMenu_ExitDesktop,
		PopupButtonsMainMenu_ExitMenu,
		PopupButtonsMainMenu_Retire,
		PopupButtonsMainMenu_RegenerateMap,
		PopupButtonsMainMenu_Load,
		PopupButtonsMainMenu_Save,
		PopupButtonsMainMenu_Options,
		PopupButtonsMainMenu_WorldBuilder,
		PopupButtonsMainMenu_XmlEditor,
		PopupButtonsMainMenu_GameDetails,
		PopupButtonsMainMenu_DetailsTitle,
		PopupButtonsMainMenu_Cancel,
		PopupButtonsMainMenu_OOS,

	};

public:
	bool launchButtonPopup(CvPopup* pPopup, CvPopupInfo &info)
	{
		gDLL->getInterfaceIFace()->popupSetStyle(pPopup, "Window_NoTitleBar_Style");

		// 288,72
		gDLL->getInterfaceIFace()->popupAddDDS(pPopup, "Resource/Temp/civ4_title_small.dds", 192, 48);

		gDLL->getInterfaceIFace()->popupAddSeparator(pPopup);

		gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_EXIT_TO_DESKTOP").c_str(), NULL, PopupButtonsMainMenu_ExitDesktop, WIDGET_GENERAL, PopupButtonsMainMenu_ExitDesktop, 0, true, POPUP_LAYOUT_STRETCH, DLL_FONT_CENTER_JUSTIFY);

		// commenting out since you can't exit to main menu and then restart a game
		gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_EXIT_TO_MAIN_MENU").c_str(), NULL, PopupButtonsMainMenu_ExitMenu, WIDGET_GENERAL, PopupButtonsMainMenu_ExitMenu, 0, true, POPUP_LAYOUT_STRETCH, DLL_FONT_CENTER_JUSTIFY);

		if (GC.getGameINLINE().canDoControl(CONTROL_RETIRE))
		{
			gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_RETIRE").c_str(), NULL, PopupButtonsMainMenu_Retire, WIDGET_GENERAL, PopupButtonsMainMenu_Retire, 0, true, POPUP_LAYOUT_STRETCH, DLL_FONT_CENTER_JUSTIFY);
		}

		if ((GC.getGameINLINE().getElapsedGameTurns() == 0) && !(GC.getGameINLINE().isGameMultiPlayer()) && !(GC.getInitCore().getWBMapScript()))
		{
			// Don't allow if there has already been diplomacy
			bool bShow = true;
			for (int i = 0; bShow && i < MAX_TEAMS; i++)
			{
				for (int j = i + 1; bShow && j < MAX_TEAMS; j++)
				{
					if (GET_TEAM((TeamTypes)i).isHasMet((TeamTypes)j))
					{
						bShow = false;
					}
				}
			}

			if (bShow)
			{
				if (!GC.getGameINLINE().getScriptData().empty())
				{
					bShow = false;
				}
			}

			if (bShow)
			{
				for (int i = 0; i < GC.getMap().numPlotsINLINE(); ++i)
				{
					CvPlot* pPlot = GC.getMap().plotByIndexINLINE(i);
					if (!pPlot->getScriptData().empty())
					{
						bShow = false;
						break;
					}
				}
			}

			if (bShow)
			{
				gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_REGENERATE_MAP").c_str(), NULL, PopupButtonsMainMenu_RegenerateMap, WIDGET_GENERAL, PopupButtonsMainMenu_RegenerateMap, 0, true, POPUP_LAYOUT_STRETCH, DLL_FONT_CENTER_JUSTIFY);
			}
		}

		if (GC.getGameINLINE().canDoControl(CONTROL_LOAD_GAME))
		{
			gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_LOAD_GAME").c_str(), NULL, PopupButtonsMainMenu_Load, WIDGET_GENERAL, PopupButtonsMainMenu_Load, 0, true, POPUP_LAYOUT_STRETCH, DLL_FONT_CENTER_JUSTIFY);
		}
		if (GC.getGameINLINE().canDoControl(CONTROL_SAVE_NORMAL))
		{
			gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_SAVE_GAME").c_str(), NULL, PopupButtonsMainMenu_Save, WIDGET_GENERAL, PopupButtonsMainMenu_Save, 0, true, POPUP_LAYOUT_STRETCH, DLL_FONT_CENTER_JUSTIFY);
		}
		gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_OPTIONS").c_str(), NULL, PopupButtonsMainMenu_Options, WIDGET_GENERAL, PopupButtonsMainMenu_Options, 0, true, POPUP_LAYOUT_STRETCH, DLL_FONT_CENTER_JUSTIFY);

		if (GC.getGameINLINE().canDoControl(CONTROL_WORLD_BUILDER))
		{
			gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_ENTER_WB").c_str(), NULL, PopupButtonsMainMenu_WorldBuilder, WIDGET_GENERAL, PopupButtonsMainMenu_WorldBuilder, 0, true, POPUP_LAYOUT_STRETCH, DLL_FONT_CENTER_JUSTIFY);
		}

		gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_ENTER_XML_EDITOR").c_str(), NULL, PopupButtonsMainMenu_XmlEditor, WIDGET_GENERAL, PopupButtonsMainMenu_XmlEditor, 0, true, POPUP_LAYOUT_STRETCH, DLL_FONT_CENTER_JUSTIFY);

		if (GC.getGameINLINE().canDoControl(CONTROL_ADMIN_DETAILS))
		{
			gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_GAME_DETAILS").c_str(), NULL, PopupButtonsMainMenu_GameDetails, WIDGET_GENERAL, PopupButtonsMainMenu_GameDetails, 0, true, POPUP_LAYOUT_STRETCH, DLL_FONT_CENTER_JUSTIFY);
		}

		if (GC.getGameINLINE().canDoControl(CONTROL_DETAILS))
		{
			gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_DETAILS_TITLE").c_str(), NULL, PopupButtonsMainMenu_DetailsTitle, WIDGET_GENERAL, PopupButtonsMainMenu_DetailsTitle, 0, true, POPUP_LAYOUT_STRETCH, DLL_FONT_CENTER_JUSTIFY);
		}

		if (GC.getGameINLINE().isNetworkOOSActive())
		{
			gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_DEBUG_DESYNC_LOG_BUTTON").c_str(), NULL, PopupButtonsMainMenu_OOS, WIDGET_GENERAL, PopupButtonsMainMenu_OOS, 0, true, POPUP_LAYOUT_STRETCH, DLL_FONT_CENTER_JUSTIFY);
		}

		gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_CANCEL").c_str(), NULL, PopupButtonsMainMenu_Cancel, WIDGET_GENERAL, PopupButtonsMainMenu_Cancel, 0, true, POPUP_LAYOUT_STRETCH, DLL_FONT_CENTER_JUSTIFY);



		gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_IMMEDIATE);

		return true;
	}

	void OnOkClicked(CvPopup* pPopup, PopupReturn *pPopupReturn, CvPopupInfo &info)
	{
		if (pPopupReturn->getButtonClicked() == PopupButtonsMainMenu_ExitDesktop)
		{	// exit to desktop
			CvPopupInfo* pInfo = new CvPopupInfo(BUTTONPOPUP_CONFIRM_MENU);
			if (NULL != pInfo)
			{
				pInfo->setData1(0);
				gDLL->getInterfaceIFace()->addPopup(pInfo, GC.getGameINLINE().getActivePlayer(), true);
			}
		}
		else if (pPopupReturn->getButtonClicked() == PopupButtonsMainMenu_ExitMenu)
		{	// exit to main menu
			CvPopupInfo* pInfo = new CvPopupInfo(BUTTONPOPUP_CONFIRM_MENU);
			if (NULL != pInfo)
			{
				pInfo->setData1(1);
				gDLL->getInterfaceIFace()->addPopup(pInfo, GC.getGameINLINE().getActivePlayer(), true);
			}
		}
		else if (pPopupReturn->getButtonClicked() == PopupButtonsMainMenu_Retire)
		{
			CvPopupInfo* pInfo = new CvPopupInfo(BUTTONPOPUP_CONFIRM_MENU);
			if (NULL != pInfo)
			{
				pInfo->setData1(2);
				gDLL->getInterfaceIFace()->addPopup(pInfo, GC.getGameINLINE().getActivePlayer(), true);
			}
		}
		else if (pPopupReturn->getButtonClicked() == PopupButtonsMainMenu_RegenerateMap)
		{
			CvPopupInfo* pInfo = new CvPopupInfo(BUTTONPOPUP_CONFIRM_MENU);
			if (NULL != pInfo)
			{
				pInfo->setData1(3);
				gDLL->getInterfaceIFace()->addPopup(pInfo, GC.getGameINLINE().getActivePlayer(), true);
			}
		}
		else if (pPopupReturn->getButtonClicked() == PopupButtonsMainMenu_Load)
		{	// load game
			GC.getGameINLINE().doControl(CONTROL_LOAD_GAME);
		}
		else if (pPopupReturn->getButtonClicked() == PopupButtonsMainMenu_Save)
		{	// save game
			GC.getGameINLINE().doControl(CONTROL_SAVE_NORMAL);
		}
		else if (pPopupReturn->getButtonClicked() == PopupButtonsMainMenu_Options)
		{	// options
			gDLL->getPythonIFace()->callFunction("CvScreensInterface", "showOptionsScreen");
		}
		else if (pPopupReturn->getButtonClicked() == PopupButtonsMainMenu_WorldBuilder)
		{
			CvPopupInfo* pInfo = new CvPopupInfo(BUTTONPOPUP_CONFIRM_MENU);
			if (NULL != pInfo)
			{
				pInfo->setData1(4);
				gDLL->getInterfaceIFace()->addPopup(pInfo, GC.getGameINLINE().getActivePlayer(), true);
			}
		}
		else if (pPopupReturn->getButtonClicked() == PopupButtonsMainMenu_XmlEditor)
		{
			Python::XML::openXMLEditor();
		}
		else if (pPopupReturn->getButtonClicked() == PopupButtonsMainMenu_GameDetails)
		{	// Game details
			GC.getGameINLINE().doControl(CONTROL_ADMIN_DETAILS);
		}
		else if (pPopupReturn->getButtonClicked() == PopupButtonsMainMenu_DetailsTitle)
		{	// player details
			GC.getGameINLINE().doControl(CONTROL_DETAILS);
		}

		else if (pPopupReturn->getButtonClicked() == PopupButtonsMainMenu_OOS)
		{	// write network desync log. Has to be done in sync, hence send network traffic
			gDLL->sendPlayerAction(static_cast<PlayerTypes>(0), PLAYER_ACTION_NETWORK_DESYNC_LOG_WRITE, -1, -1, -1);
		}

		// 10 - cancel
	}
};


template <>
class PopupButtonContainer<BUTTONPOPUP_START_GAME_CHECK_FAILED>
{
	enum ErrorTypes
	{
		TEST_WETLAND,
		TEST_AI_PLAYER,
	};
public:
	static bool launch(CvPopup* pPopup, CvPopupInfo &info)
	{
		CvWString error;
		error
			.append(L"<color=255,0,0,0>")
			.append(gDLL->getText("TXT_KEY_STARTUP_TEST_ERROR"))
			.append(L"</color>\n")
			;
		gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, error);
		gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, getErrorText((ErrorTypes)info.getData1()));

		gDLL->getInterfaceIFace()->popupLaunch(pPopup, true, POPUPSTATE_IMMEDIATE);

		return true;
	}

	static void clicked(PopupReturn *pPopupReturn)
	{
	}

	// technically this doesn't belong here, but by placing it inside the class it gains access to the enum
	static void runTest()
	{
		if (GC.getMap().getNumPlots(TERRAIN_WETLAND) == 0)
		{
			displayError(TEST_WETLAND);
		}
		if (CvGame::countCivPlayerEuropeanAI() == 0)
		{
			displayError(TEST_AI_PLAYER);
		}
	}
private:
	static void displayError(ErrorTypes eError)
	{
		CvPopupInfo* pInfo = new CvPopupInfo(BUTTONPOPUP_START_GAME_CHECK_FAILED, eError);
		gDLL->getInterfaceIFace()->addPopup(pInfo, GC.getGameINLINE().getActivePlayer(), false, true);
	}

	static CvWString getErrorText(ErrorTypes eError)
	{
		switch (eError)
		{
		case TEST_WETLAND: return gDLL->getText("TXT_KEY_STARTUP_TEST_WETLANDS");
		case TEST_AI_PLAYER: return gDLL->getText("TXT_KEY_STARTUP_TEST_AI_PLAYERS");
		default:
			FAssert(false);
			return L"error message missing";
		}
	}
};
void doNewGameErrorTesting()
{
	PopupButtonContainer<BUTTONPOPUP_START_GAME_CHECK_FAILED>::runTest();
}

template <>
class PopupButtonContainer<BUTTONPOPUP_NETWORK_OOS_MENU>
{
	enum
	{
		BUTTOM_TEST_canDoEvent,
		BUTTON_TEST_canDoGoody,
	};
public:
	static bool launch(CvPopup* pPopup, CvPopupInfo &info)
	{
		gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_DEBUG_OOS_MENU"));
		
		// TODO: figure out how to simulate EventTriggeredData
		//gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, "CvPlayer::canDoEvent", 0, BUTTOM_TEST_canDoEvent);

		if (gDLL->getInterfaceIFace()->getHeadSelectedUnit() != NULL)
		{
			gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, "CvUnit::canDoGoody", 0, BUTTON_TEST_canDoGoody);
		}

		gDLL->getInterfaceIFace()->popupLaunch(pPopup, true, POPUPSTATE_IMMEDIATE);

		return true;
	}

	static void clicked(PopupReturn *pPopupReturn)
	{
		const PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
		CvPlayerAI& kPlayer = GET_PLAYER(ePlayer);

		switch (pPopupReturn->getButtonClicked())
		{
		case BUTTOM_TEST_canDoEvent:
			for (EventTypes eEvent = FIRST_EVENT; eEvent < NUM_EVENT_TYPES; ++eEvent)
			{
				EventTriggeredData kTriggeredData;
				bool bSuccess = kPlayer.canDoEvent(eEvent, kTriggeredData);
				gDLL->sendPlayerAction(ePlayer, PLAYER_ACTION_NETWORK_canDoEvent, eEvent, bSuccess, -1);
			}
			break;
		case BUTTON_TEST_canDoGoody:
			{
				CvUnit* pUnit = gDLL->getInterfaceIFace()->getHeadSelectedUnit();
				if (pUnit != NULL)
				{
					FAssert(pUnit->getOwnerINLINE() == ePlayer);
					for (GoodyTypes eGoody = FIRST_GOODY; eGoody < NUM_GOODY_TYPES; ++eGoody)
					{
						bool bSuccess = kPlayer.canReceiveGoody(pUnit->plot(), eGoody, pUnit);
						gDLL->sendPlayerAction(ePlayer, PLAYER_ACTION_NETWORK_canDoGoody, eGoody, pUnit->getID(), bSuccess);
					}
				}
			}
		}
	}
};

// this has to be after all specialized declarations of PopupButtonContainer
PopupButtonContainerBase* PopupButtonContainerBase::getNew(ButtonPopupTypes eType)
{
	switch (eType)
	{
	case BUTTONPOPUP_MAIN_MENU: return new PopupButtonContainer<BUTTONPOPUP_MAIN_MENU>();
	}

	return NULL;
}

CvDLLButtonPopup* CvDLLButtonPopup::m_pInst = NULL;

CvDLLButtonPopup& CvDLLButtonPopup::getInstance()
{
	if (m_pInst == NULL)
	{
		m_pInst = new CvDLLButtonPopup;
	}
	return *m_pInst;
}

void CvDLLButtonPopup::freeInstance()
{
	delete m_pInst;
	m_pInst = NULL;
}

CvDLLButtonPopup::CvDLLButtonPopup()
{
}


CvDLLButtonPopup::~CvDLLButtonPopup()
{
}

void CvDLLButtonPopup::OnAltExecute(CvPopup& popup, const PopupReturn& popupReturn, CvPopupInfo &info)
{
	CxDesyncMonitor StartAsyncExecution;

	PopupButtonContainerBase* container = PopupButtonContainerBase::getNew(info.getButtonPopupType());
	if (container != NULL)
	{
		container->OnAltExecute(popup, popupReturn, info);
		SAFE_DELETE(container);
		return;
	}

	switch (info.getButtonPopupType())
	{
	case BUTTONPOPUP_CHOOSE_PROFESSION:
		{
			CvPopupInfo* pInfo = new CvPopupInfo;
			if (pInfo)
			{
				*pInfo = info;
				gDLL->getInterfaceIFace()->addPopup(pInfo);
				gDLL->getInterfaceIFace()->popupSetAsCancelled(&popup);
			}
		}
	default:
		break;
	}
}


static void wtpPopupCenterEvent(); // WTP: see launchButtonPopup

void CvDLLButtonPopup::OnEscape(CvPopup& popup, CvPopupInfo &info)
{
	CxDesyncMonitor StartAsyncExecution;
	wtpPopupCenterEvent();

	PopupButtonContainerBase* container = PopupButtonContainerBase::getNew(info.getButtonPopupType());
	if (container != NULL)
	{
		container->OnEscape(popup, info);
		SAFE_DELETE(container);
		return;
	}

	if (info.getButtonPopupType() == BUTTONPOPUP_CHOOSE_PROFESSION)
	{
		WtpProfessionBatch::end();
	}
	switch (info.getButtonPopupType())
	{
	case BUTTONPOPUP_CHOOSE_PROFESSION:
	case BUTTONPOPUP_PURCHASE_EUROPE_UNIT:
	case BUTTONPOPUP_PURCHASE_AFRICA_UNIT:
	case BUTTONPOPUP_PURCHASE_PORT_ROYAL_UNIT:
	case BUTTONPOPUP_LOADUNIT:
	case BUTTONPOPUP_LOAD_CARGO:
	case BUTTONPOPUP_LEADUNIT:
	case BUTTONPOPUP_DIPLOMACY:
	case BUTTONPOPUP_FREE_COLONY:
	case BUTTONPOPUP_PROMOTE:
	case BUTTONPOPUP_SELECT_YIELD_AMOUNT:
		if ((PlayerActionTypes)info.getData3() == PLAYER_ACTION_SET_DIPLO_YIELD_AMOUNT)
		{
			break;
		}
	case BUTTONPOPUP_DETAILS:
	case BUTTONPOPUP_ADMIN_PASSWORD:
	case BUTTONPOPUP_ADMIN:
	case BUTTONPOPUP_TALK_NATIVES:
	case BUTTONPOPUP_FEAT:
	case BUTTONPOPUP_CONFIRMTASK:
	case BUTTONPOPUP_CONFIRMCOMMAND:
	case BUTTONPOPUP_ACHIEVEMENTS: //closing achievement window with escape
	case BUTTONPOPUP_GOTO_MENU:		// TAC - Goto Menu - koma13
	case BUTTONPOPUP_TRANSPORT_TO_MENU: // WTP: closed with ESC like the go-to menu
	case BUTTONPOPUP_ASSIGN_JOB_MENU: // WTP: closed with ESC like the go-to menu (report of a player 2026-12-22)
	case BUTTONPOPUP_CHOOSE_CITY_PLOT_YIELD:
		gDLL->getInterfaceIFace()->popupSetAsCancelled(&popup);
		break;
	default:
		break;
	}
}


// WTP: the go-to menu (TAC Goto Menu) sends a unit that the travel automation of "Transport to City / Plot" can take (a colonist or soldier of a player
// with an automated transport: it walks, or the transport takes it, so colonies on other islands can be reached too) with that automation to a colony or a
// waypoint on land. (user 2026-12-22) Several selected units go with it as well when every one of them can be taken: the group falls apart, every unit travels
// alone and plans its own way (CvSelectionGroup::pushMission). A ship, a group with a unit that cannot travel so, or a unit without an automated transport of
// the player gets the regular go-to order. Used by launchGotoMenuPopup (which targets are listed), by the button of the menu (BUTTONPOPUP_GOTO_MENU) and by the
// question whether a new unit goes to the waypoint of its colony (WTP_UNIT_WAYPOINT_POPUP); the waypoint lists of Python do the same (sendUnitToPlot).
static bool wtpGotoMenuUsesTransport(const CvUnit* pUnit, const CvPlot* pTarget)
{
	if (pUnit == NULL || pTarget == NULL || pTarget->isWater() || pUnit->getGroup() == NULL || !pUnit->canTransportTo())
	{
		return false;
	}
	for (CLLNode<IDInfo>* pUnitNode = pUnit->getGroup()->headUnitNode(); pUnitNode != NULL; pUnitNode = pUnit->getGroup()->nextUnitNode(pUnitNode))
	{
		const CvUnit* const pLoopUnit = ::getUnit(pUnitNode->m_data);
		if (pLoopUnit != NULL && !pLoopUnit->canTransportTo())
		{
			return false;
		}
	}
	return true;
}

// WTP: the students that got their specialty with the shift key (city id, unit id): the task is only sent (the game executes it a moment later), the popups of these
// students are queued already and must not appear (CvDLLButtonPopup::launchEducationPopup takes a student out of the list when its popup comes)
static std::set<std::pair<int, int> > s_aEducatedByShift;

// WTP: the other students of the colony of the popup that have finished their education and wait for a specialty (the popup of the specialty has not been
// answered yet) get the specialty that was chosen with the shift key, as long as the gold of the player is enough (every price is taken from the gold that
// is left); the popups of these students that are still waiting are closed without a question (CvDLLButtonPopup::launchEducationPopup: the student is gone then)
static void wtpEducateWaitingStudents(int iChosenCityId, int iChosenUnitId, UnitTypes eUnit)
{
	CvPlayer& kPlayer = GET_PLAYER(GC.getGameINLINE().getActivePlayer());
	CvCity* pChosenCity = kPlayer.getCity(iChosenCityId);
	if (pChosenCity == NULL)
	{
		return;
	}
	// (the first student pays its price already)
	const int iPrice = pChosenCity->getSpecialistTuition(eUnit);
	if (iPrice < 0)
	{
		return;
	}
	int iGold = kPlayer.getGold() - iPrice;
	const int iThreshold = pChosenCity->educationThreshold();
	// (the ids first: the units of the colony change when a student is educated)
	std::vector<int> aiStudents;
	for (int i = 0; i < pChosenCity->getPopulation(); ++i)
	{
		CvUnit* pStudent = pChosenCity->getPopulationUnitByIndex(i);
		if (pStudent != NULL && pStudent->getYieldStored() >= iThreshold && pStudent->getID() != iChosenUnitId)
		{
			aiStudents.push_back(pStudent->getID());
		}
	}
	for (size_t i = 0; i < aiStudents.size(); ++i)
	{
		if (iPrice > iGold)
		{
			return;
		}
		iGold -= iPrice;
		s_aEducatedByShift.insert(std::make_pair(pChosenCity->getID(), aiStudents[i]));
		gDLL->sendDoTask(pChosenCity->getID(), TASK_EDUCATE, aiStudents[i], eUnit, false, false, false, false);
	}
}

void CvDLLButtonPopup::OnOkClicked(CvPopup* pPopup, PopupReturn *pPopupReturn, CvPopupInfo &info)
{
	CxDesyncMonitor StartAsyncExecution;
	wtpPopupCenterEvent();

	PopupButtonContainerBase* container = PopupButtonContainerBase::getNew(info.getButtonPopupType());
	if (container != NULL)
	{
		container->OnOkClicked(pPopup, pPopupReturn, info);
		SAFE_DELETE(container);
		return;
	}

	int iExamineCityID;

	switch (info.getButtonPopupType())
	{
	case BUTTONPOPUP_TEXT:
		break;

	case BUTTONPOPUP_CONFIRM_MENU:
		if ( pPopupReturn->getButtonClicked() == 0 )
		{
			switch (info.getData1())
			{
			case 0:
				gDLL->SetDone(true);
				break;
			case 1:
				gDLL->getInterfaceIFace()->exitingToMainMenu();
				break;
			case 2:
				GC.getGameINLINE().doControl(CONTROL_RETIRE);
				break;
			case 3:
				GC.getGameINLINE().regenerateMap();
				break;
			case 4:
				// no need to sync WB counter as WB is disabled in multiplayer anyway
				GC.getGameINLINE().increaseWorldBuilderOpeningCounter();
				GC.getGameINLINE().doControl(CONTROL_WORLD_BUILDER);
				break;
			}
		}
		break;

	case BUTTONPOPUP_DECLAREWARMOVE:
		if (pPopupReturn->getButtonClicked() == 0)
		{
			gDLL->sendChangeWar((TeamTypes)info.getData1(), true);
		}
		if (((pPopupReturn->getButtonClicked() == 0) || info.getOption2()) && info.getFlags() == 0)
		{
			GC.getGameINLINE().selectionListGameNetMessage(GAMEMESSAGE_PUSH_MISSION, MISSION_MOVE_TO, info.getData2(), info.getData3(), info.getFlags(), false, info.getOption1());
		}
		break;

	case BUTTONPOPUP_CONFIRMCOMMAND:
		if (pPopupReturn->getButtonClicked() == 0)
		{
			int iAction = info.getData1();
			GC.getGameINLINE().selectionListGameNetMessage(GAMEMESSAGE_DO_COMMAND, GC.getActionInfo(iAction).getCommandType(), GC.getActionInfo(iAction).getCommandData(), -1, 0, info.getOption1());
		}
		break;

	case BUTTONPOPUP_CONFIRMTASK:
		if (pPopupReturn->getButtonClicked() == 0)
		{
			gDLL->sendDoTask(info.getData1(), (TaskTypes) info.getData3(), info.getData2(), -1, false, false, false, false);
		}
		break;

	case BUTTONPOPUP_LOADUNIT:
		if (pPopupReturn->getButtonClicked() != 0)
		{
			CLLNode<IDInfo>* pUnitNode;
			CvSelectionGroup* pSelectionGroup;
			CvUnit* pLoopUnit;
			CvPlot* pPlot;
			int iCount;

			pSelectionGroup = gDLL->getInterfaceIFace()->getSelectionList();

			if (NULL != pSelectionGroup)
			{
				pPlot = pSelectionGroup->plot();

				iCount = pPopupReturn->getButtonClicked();

				pUnitNode = pPlot->headUnitNode();

				while (pUnitNode != NULL)
				{
					pLoopUnit = pPlot->getUnitNodeLoop(pUnitNode);

					if (pLoopUnit != NULL && pSelectionGroup->canDoCommand(COMMAND_LOAD_UNIT, pLoopUnit->getOwnerINLINE(), pLoopUnit->getID()))
					{
						iCount--;
						if (iCount == 0)
						{
							GC.getGameINLINE().selectionListGameNetMessage(GAMEMESSAGE_DO_COMMAND, COMMAND_LOAD_UNIT, pLoopUnit->getOwnerINLINE(), pLoopUnit->getID());
							break;
						}
					}
				}
			}
		}
		break;

	case BUTTONPOPUP_LOAD_CARGO:
		if (pPopupReturn->getButtonClicked() < NUM_YIELD_TYPES)
		{
			CvSelectionGroup* pSelectionGroup = gDLL->getInterfaceIFace()->getSelectionList();

			if (NULL != pSelectionGroup)
			{
				YieldTypes eYield = (YieldTypes) pPopupReturn->getButtonClicked();

				//find transport that can carry yield
				int iNumUnits = pSelectionGroup->getNumUnits();
				for (int i = 0; i < iNumUnits; ++i)
				{
					CvUnit* pTransport = pSelectionGroup->getUnitAt(i);
					if (NULL != pTransport)
					{
						if (pTransport->canLoadYield(pTransport->plot(), eYield, false))
						{
							gDLL->sendDoCommand(pTransport->getID(), COMMAND_LOAD_YIELD, eYield, -1, false);
							gDLL->sendDoCommand(pTransport->getID(), COMMAND_LOAD_CARGO, -1, -1, false);
							break;
						}
					}
				}
			}
		}
		break;

	case BUTTONPOPUP_LEADUNIT:
		if (pPopupReturn->getButtonClicked() != 0)
		{
			CvUnit* pLeaderUnit = GET_PLAYER(GC.getGameINLINE().getActivePlayer()).getUnit(info.getData2());
			if (pLeaderUnit != NULL)
			{
				CvSelectionGroup* pSelectionGroup = pLeaderUnit->getGroup();
				if (NULL != pSelectionGroup)
				{
					CvPlot* pPlot = pSelectionGroup->plot();
					int iCount = pPopupReturn->getButtonClicked();

					CLLNode<IDInfo>* pUnitNode = pPlot->headUnitNode();
					while (pUnitNode != NULL)
					{
						CvUnit* pLoopUnit = pPlot->getUnitNodeLoop(pUnitNode);

						// WTP, fixing Generals and Admirals to lead civilists or small tiny fishing boats - START
						if (pLoopUnit != NULL && ((pLoopUnit->getDomainType() == DOMAIN_LAND && pLoopUnit->canAttack()) || (pLoopUnit->getDomainType() == DOMAIN_SEA && pLoopUnit->baseCombatStr() >= 20)))
						{
							if (pLeaderUnit->canLead(pPlot, pLoopUnit->getID()))
							{
								iCount--;
								if (iCount == 0)
								{
									gDLL->sendPushMission(info.getData2(), MISSION_LEAD, pLoopUnit->getID(), -1, 0, false);
									break;
								}
							}
						}
					}
				}
			}
		}
		break;
	case BUTTONPOPUP_RAZECITY:
		if (pPopupReturn->getButtonClicked() == 1)
		{
			gDLL->sendDoTask(info.getData1(), TASK_RAZE, -1, -1, false, false, false, false);
		}
		else if (pPopupReturn->getButtonClicked() == 2)
		{
			CvCity* pCity = GET_PLAYER(GC.getGameINLINE().getActivePlayer()).getCity(info.getData1());
			if (NULL != pCity)
			{
				gDLL->getEventReporterIFace()->cityAcquiredAndKept(GC.getGameINLINE().getActivePlayer(), pCity);
			}

			gDLL->sendDoTask(info.getData1(), TASK_GIFT, info.getData2(), -1, false, false, false, false);
		}
		else if (pPopupReturn->getButtonClicked() == 0)
		{
			CvCity* pCity = GET_PLAYER(GC.getGameINLINE().getActivePlayer()).getCity(info.getData1());
			if (NULL != pCity)
			{
				pCity->chooseProduction();
				gDLL->getEventReporterIFace()->cityAcquiredAndKept(GC.getGameINLINE().getActivePlayer(), pCity);
			}
		}
		break;

	case BUTTONPOPUP_CHOOSEPRODUCTION:
		if (info.getData2() == WTP_BUY_MATERIALS_POPUP)
		{
			// WTP: the panel of the missing materials: 0 = buy, 1 = examine settlement
			if (pPopupReturn->getButtonClicked() == 0)
			{
				gDLL->sendDoTask(info.getData1(), TASK_HURRY, NO_HURRY, 1, false, false, false, false); // 1: only the materials
			}
			else if (pPopupReturn->getButtonClicked() == 1)
			{
				CvCity* pBuyCity = GET_PLAYER(GC.getGameINLINE().getActivePlayer()).getCity(info.getData1());
				if (pBuyCity != NULL)
				{
					gDLL->getInterfaceIFace()->selectCity(pBuyCity, true);
				}
			}
			break;
		}
		if (info.getData2() == WTP_UNIT_WAYPOINT_POPUP)
		{
			// WTP: a unit that was created in a colony with a waypoint: 0 = it goes there
			CvPlayer& kUnitWpPlayer = GET_PLAYER(GC.getGameINLINE().getActivePlayer());
			CvUnit* pWpUnit = kUnitWpPlayer.getUnit(info.getData1());
			const CvPlot* pWpTarget = kUnitWpPlayer.getNativeWaypointPlot(info.getData3());
			if (pPopupReturn->getButtonClicked() == 0 && pWpUnit != NULL && pWpTarget != NULL)
			{
				// WTP: with the travel automation of "Transport to City / Plot" where possible (wtpGotoMenuUsesTransport), else the regular order
				const bool bWpTransport = wtpGotoMenuUsesTransport(pWpUnit, pWpTarget);
				gDLL->sendPushMission(pWpUnit->getID(), bWpTransport ? MISSION_TRANSPORT_TO : MISSION_MOVE_TO, pWpTarget->getX_INLINE(), pWpTarget->getY_INLINE(), 0, false);
			}
			break;
		}
		if (info.getData2() == WTP_NATIVE_WAYPOINT_POPUP)
		{
			// WTP: waypoint of a native settlement: button = id of the city, WTP_NATIVE_WAYPOINT_REMOVE = remove, -1 = cancel
			const int iButton = pPopupReturn->getButtonClicked();
			CvPlayer& kWpPlayer = GET_PLAYER(GC.getGameINLINE().getActivePlayer());
			if (iButton == WTP_NATIVE_WAYPOINT_REMOVE)
			{
				kWpPlayer.setNativeWaypoint(info.getData1(), -1);
			}
			else if (iButton >= WP_BUTTON_BASE)
			{
				// a waypoint of the player on the map: WP_BUTTON_BASE + x * 1000 + y
				const CvPlot* pWpPlot = GC.getMap().plotINLINE((iButton - WP_BUTTON_BASE) / 1000, (iButton - WP_BUTTON_BASE) % 1000);
				if (pWpPlot != NULL)
				{
					kWpPlayer.setNativeWaypoint(info.getData1(), CvPlayer::WAYPOINT_PLOT_BASE + GC.getMap().plotNumINLINE(pWpPlot->getX_INLINE(), pWpPlot->getY_INLINE()));
				}
			}
			else if (iButton >= 0 && kWpPlayer.getCity(iButton) != NULL)
			{
				kWpPlayer.setNativeWaypoint(info.getData1(), iButton);
			}
			// back to the advisor (the tab it came from: natives or general)
			CvPopupInfo* pAdvisor = new CvPopupInfo(BUTTONPOPUP_PYTHON_SCREEN);
			pAdvisor->setText(L"showDomesticAdvisor");
			gDLL->getInterfaceIFace()->addPopup(pAdvisor, GC.getGameINLINE().getActivePlayer(), true);
			break;
		}
		iExamineCityID = 0;
		iExamineCityID = std::max(iExamineCityID, GC.getNumUnitInfos());
		iExamineCityID = std::max(iExamineCityID, GC.getNumBuildingInfos());

		if (pPopupReturn->getButtonClicked() == iExamineCityID)
		{
			CvCity* pCity = GET_PLAYER(GC.getGameINLINE().getActivePlayer()).getCity(info.getData1());
			if (pCity != NULL)
			{
				gDLL->getInterfaceIFace()->selectCity(pCity, true);
			}
		}
		else if (pPopupReturn->getButtonClicked() == iExamineCityID + 1)
		{
			// WTP: buy the missing materials: the project goes back on the order queue and is hurried with gold
			const HurryTypes eBuyHurry = (HurryTypes)GC.getInfoTypeForString("HURRY_GOLD");
			if (eBuyHurry != NO_HURRY)
			{
				if ((OrderTypes)info.getData2() == ORDER_TRAIN)
				{
					gDLL->sendDoTask(info.getData1(), TASK_PUSH_TRAIN_UNIT, info.getData3(), NO_UNITAI, false, false, false, false);
				}
				else if ((OrderTypes)info.getData2() == ORDER_CONSTRUCT)
				{
					gDLL->sendDoTask(info.getData1(), TASK_PUSH_CONSTRUCT_BUILDING, info.getData3(), -1, false, false, false, false);
				}
				else
				{
					break;
				}
				gDLL->sendDoTask(info.getData1(), TASK_HURRY, eBuyHurry, 1, false, false, false, false); // 1: only the materials
			}
		}
		break;

	case BUTTONPOPUP_CHOOSE_YIELD_BUILD:
// Ramstormp, WtP, Add Examine Settlement option to the no longer lacking yields for building production popup - START
		iExamineCityID = 0;
		iExamineCityID = std::max(iExamineCityID, GC.getNumUnitInfos());
		iExamineCityID = std::max(iExamineCityID, GC.getNumBuildingInfos());

		if (pPopupReturn->getButtonClicked() == iExamineCityID)
		{
			CvCity* pCity = GET_PLAYER(GC.getGameINLINE().getActivePlayer()).getCity(info.getData1());
			if (pCity != NULL)
			{
				gDLL->getInterfaceIFace()->selectCity(pCity, true);
			}
		}

		else if (pPopupReturn->getButtonClicked() >= GC.getNumUnitInfos())
// Ramstormp - END
		{
			BuildingTypes eBuilding = (BuildingTypes) (pPopupReturn->getButtonClicked() - GC.getNumUnitInfos());
			gDLL->sendDoTask(info.getData1(), TASK_PUSH_CONSTRUCT_BUILDING, eBuilding, -1, false, false, false, false);
		}
		else if (pPopupReturn->getButtonClicked() >= 0)
		{
			UnitTypes eUnit = (UnitTypes) pPopupReturn->getButtonClicked();
			gDLL->sendDoTask(info.getData1(), TASK_PUSH_TRAIN_UNIT, eUnit, NO_UNITAI, false, false, false, false);
		}
		break;

	case BUTTONPOPUP_CHOOSE_EDUCATION:
		if (pPopupReturn->getButtonClicked() == GC.getNumUnitInfos())
		{
			CvCity* pCity = GET_PLAYER(GC.getGameINLINE().getActivePlayer()).getCity(info.getData1());
			if (pCity != NULL)
			{
				gDLL->getInterfaceIFace()->selectCity(pCity, true);

				CvPopupInfo* pInfo = new CvPopupInfo(BUTTONPOPUP_CHOOSE_EDUCATION, info.getData1(), info.getData2());
				gDLL->getInterfaceIFace()->addPopup(pInfo, GC.getGameINLINE().getActivePlayer(), false, true);
			}
		}
		else if (pPopupReturn->getButtonClicked() == GC.getNumUnitInfos() + 1)
		{
			// WTP: ask again at the end of the turn (expert queue: "wait one turn" - the student keeps studying, the queue is checked again next turn)
			WtpDeferredEducation::add(info.getData1(), info.getData2());
		}
		else if (pPopupReturn->getButtonClicked() == GC.getNumUnitInfos() + 2)
		{
			// expert queue: "select from the expert queue" - same city and student
			CvPopupInfo* pInfo = new CvPopupInfo(BUTTONPOPUP_EXPERT_QUEUE_PICK, info.getData1(), info.getData2());
			gDLL->getInterfaceIFace()->addPopup(pInfo, GC.getGameINLINE().getActivePlayer(), true, true);
		}
		else if (pPopupReturn->getButtonClicked() >= 0)
		{
			gDLL->sendDoTask(info.getData1(), TASK_EDUCATE, info.getData2(), pPopupReturn->getButtonClicked(), false, false, false, false);
			// WTP: with the shift key all the other students of this colony that are waiting for their specialty get the same specialty
			// (a popup of the game does not pass the shift key on to gDLL->shiftKey(): the state of the key is asked from Windows)
			if (gDLL->shiftKey() || (GetAsyncKeyState(VK_SHIFT) & 0x8000) != 0)
			{
				wtpEducateWaitingStudents(info.getData1(), info.getData2(), (UnitTypes)pPopupReturn->getButtonClicked());
			}
		}
		break;

	case BUTTONPOPUP_ALARM:
		break;

	case BUTTONPOPUP_DEAL_CANCELED:
		if (pPopupReturn->getButtonClicked() == 0)
		{
			gDLL->sendKillDeal(info.getData1(), info.getOption1(), GC.getGameINLINE().getActiveTeam());
		}
		break;

	case BUTTONPOPUP_PYTHON:
	case BUTTONPOPUP_FEAT:
		if (!info.getOnClickedPythonCallback().IsEmpty())
		{
			FAssertMsg(!GC.getGameINLINE().isNetworkMultiPlayer(), "Danger: Out of Sync");
			CyArgsList argsList;
			argsList.add(pPopupReturn->getButtonClicked());
			argsList.add(info.getData1());
			argsList.add(info.getData2());
			argsList.add(info.getData3());
			argsList.add(info.getFlags());
			argsList.add(info.getText());
			argsList.add(info.getOption1());
			argsList.add(info.getOption2());
			gDLL->getPythonIFace()->callFunction((info.getPythonModule().IsEmpty() ? PYScreensModule : info.getPythonModule()), info.getOnClickedPythonCallback(), argsList.makeFunctionArgs());
			break;
		}
		break;

	case BUTTONPOPUP_DETAILS:
		{
			// Civ details
			PlayerTypes eID = GC.getInitCore().getActivePlayer();

			CvWString szLeaderName = GC.getInitCore().getLeaderName(eID);
			CvWString szCivDescription = GC.getInitCore().getCivDescription(eID);
			CvWString szCivShortDesc = GC.getInitCore().getCivShortDesc(eID);
			CvWString szCivAdjective = GC.getInitCore().getCivAdjective(eID);
			CvWString szCivPassword = PASSWORD_DEFAULT;
			CvString szEmail = GC.getInitCore().getEmail(eID);
			CvString szSmtpHost = GC.getInitCore().getSmtpHost(eID);

			if (pPopupReturn->getEditBoxString(0) && *(pPopupReturn->getEditBoxString(0)))
			{
				szLeaderName = pPopupReturn->getEditBoxString(0);
			}
			if (pPopupReturn->getEditBoxString(1) && *(pPopupReturn->getEditBoxString(1)))
			{
				szCivDescription = pPopupReturn->getEditBoxString(1);
			}
			if (pPopupReturn->getEditBoxString(2) && *(pPopupReturn->getEditBoxString(2)))
			{
				szCivShortDesc = pPopupReturn->getEditBoxString(2);
			}
			if (pPopupReturn->getEditBoxString(3) && *(pPopupReturn->getEditBoxString(3)))
			{
				szCivAdjective = pPopupReturn->getEditBoxString(3);
			}
			if (GC.getGameINLINE().isHotSeat() || GC.getGameINLINE().isPbem())
			{
				if (pPopupReturn->getEditBoxString(4) && *(pPopupReturn->getEditBoxString(4)))
				{
					szCivPassword = pPopupReturn->getEditBoxString(4);
				}
			}
			if (GC.getGameINLINE().isPitboss() || GC.getGameINLINE().isPbem())
			{
				if (pPopupReturn->getEditBoxString(5) && *(pPopupReturn->getEditBoxString(5)))
				{
					szEmail = CvString(pPopupReturn->getEditBoxString(5));
				}
			}
			if (GC.getGameINLINE().isPbem())
			{
				if (pPopupReturn->getEditBoxString(6) && *(pPopupReturn->getEditBoxString(6)))
				{
					szSmtpHost = CvString(pPopupReturn->getEditBoxString(6));
				}
			}

			GC.getInitCore().setLeaderName(eID, szLeaderName);
			GC.getInitCore().setCivDescription(eID, szCivDescription);
			GC.getInitCore().setCivShortDesc(eID, szCivShortDesc);
			GC.getInitCore().setCivAdjective(eID, szCivAdjective);
			if (szCivPassword != PASSWORD_DEFAULT)
			{
				GC.getInitCore().setCivPassword(eID, szCivPassword);
			}
			GC.getInitCore().setEmail(eID, szEmail);
			GC.getInitCore().setSmtpHost(eID, szSmtpHost);
			gDLL->sendPlayerInfo(eID);

			if (GC.getGameINLINE().isPbem() && pPopupReturn->getButtonClicked() == 0)
			{
				gDLL->sendPbemTurn(NO_PLAYER);
			}

		}
		break;

	case BUTTONPOPUP_ADMIN:
		{
			// Game details
			CvWString szGameName;
			CvWString szAdminPassword = GC.getInitCore().getAdminPassword();
			if (pPopupReturn->getEditBoxString(0) && *(pPopupReturn->getEditBoxString(0)))
			{
				szGameName = pPopupReturn->getEditBoxString(0);
			}
			if (pPopupReturn->getEditBoxString(1) && CvWString(pPopupReturn->getEditBoxString(1)) != PASSWORD_DEFAULT)
			{
				if (*(pPopupReturn->getEditBoxString(1)))
				{
					szAdminPassword = CvWString(gDLL->md5String((char*)CvString(pPopupReturn->getEditBoxString(1)).GetCString()));
				}
				else
				{
					szAdminPassword = L"";
				}
			}
			if (!GC.getGameINLINE().isGameMultiPlayer())
			{
				if (pPopupReturn->getCheckboxBitfield(2) > 0)
				{
					gDLL->setChtLvl(1);
				}
				else
				{
					gDLL->setChtLvl(0);
				}
			}

			gDLL->sendGameInfo(szGameName, szAdminPassword);

		}
		break;

	case BUTTONPOPUP_ADMIN_PASSWORD:
		{
			CvWString szAdminPassword;
			if (pPopupReturn->getEditBoxString(0) && CvWString(pPopupReturn->getEditBoxString(0)) != PASSWORD_DEFAULT)
			{
				szAdminPassword = pPopupReturn->getEditBoxString(0);
			}
			if (CvWString(gDLL->md5String((char*)CvString(szAdminPassword).GetCString())) == GC.getInitCore().getAdminPassword())
			{
				switch ((ControlTypes)info.getData1())
				{
				case CONTROL_WORLD_BUILDER:
					gDLL->getInterfaceIFace()->setWorldBuilder(!(gDLL->GetWorldBuilderMode()));
					break;
				case CONTROL_ADMIN_DETAILS:
					gDLL->getInterfaceIFace()->showAdminDetails();
					break;
				default:
					break;
				}
			}
			else
			{
				CvPopupInfo* pInfo = new CvPopupInfo();
				if (NULL != pInfo)
				{
					pInfo->setText(gDLL->getText("TXT_KEY_BAD_PASSWORD_DESC"));
					gDLL->getInterfaceIFace()->addPopup(pInfo, NO_PLAYER, true);
				}
			}
		}
		break;

	case BUTTONPOPUP_EXTENDED_GAME:
		if (pPopupReturn->getButtonClicked() == 0)
		{
			if (GC.getGameINLINE().isNetworkMultiPlayer())
			{
				gDLL->sendExtendedGame();
			}
			else
			{
				GC.getGameINLINE().setGameState(GAMESTATE_EXTENDED);
			}
		}
		else if (pPopupReturn->getButtonClicked() == 1)
		{
			// exit to main menu
			if (GC.getGameINLINE().isNetworkMultiPlayer() && GC.getGameINLINE().canDoControl(CONTROL_RETIRE) && GC.getGameINLINE().countHumanPlayersAlive() > 1)
			{
				GC.getGameINLINE().doControl(CONTROL_RETIRE);
			}
			else
			{
				gDLL->getInterfaceIFace()->exitingToMainMenu();
			}
		}
		break;

	case BUTTONPOPUP_DIPLOMACY:
		if (pPopupReturn->getButtonClicked() != MAX_PLAYERS)
		{
			GET_PLAYER(GC.getGameINLINE().getActivePlayer()).contact((PlayerTypes)(pPopupReturn->getButtonClicked()));
		}
		break;

	case BUTTONPOPUP_ADDBUDDY:
		if (pPopupReturn->getButtonClicked() == 0)
		{
			gDLL->AcceptBuddy(CvString(info.getText()).GetCString(), info.getData1());
		}
		else
		{
			gDLL->RejectBuddy(CvString(info.getText()).GetCString(), info.getData1());
		}
		break;

	case BUTTONPOPUP_FORCED_DISCONNECT:
	case BUTTONPOPUP_PITBOSS_DISCONNECT:
	case BUTTONPOPUP_KICKED:
		gDLL->getInterfaceIFace()->exitingToMainMenu();
		break;

	case BUTTONPOPUP_EVENT:
		{
			CvPlayer& kActivePlayer = GET_PLAYER(GC.getGameINLINE().getActivePlayer());
			EventTriggeredData* pTriggeredData = kActivePlayer.getEventTriggered(info.getData1());

			if (pPopupReturn->getButtonClicked() == GC.getNumEventInfos())
			{
				if (NULL != pTriggeredData)
				{
					CvCity* pCity = kActivePlayer.getCity(pTriggeredData->m_iCityId);
					if (NULL != pCity)
					{
						gDLL->getInterfaceIFace()->selectCity(pCity, true);
					}
				}

				CvPopupInfo* pInfo = new CvPopupInfo(BUTTONPOPUP_EVENT, info.getData1());
				gDLL->getInterfaceIFace()->addPopup(pInfo, GC.getGameINLINE().getActivePlayer(), false, true);
			}
			else if (-1 != pPopupReturn->getButtonClicked())
			{
				if (NULL != pTriggeredData && GC.getEventTriggerInfo(pTriggeredData->m_eTrigger).isSinglePlayer())
				{
					CxDesyncMonitor SyncMonitor(CxDesyncMonitor::TYPE_RESET); // avoid triggering sync asserts due to being triggered from GUI
					GET_PLAYER(GC.getGameINLINE().getActivePlayer()).doAction(PLAYER_ACTION_APPLY_EVENT, pPopupReturn->getButtonClicked(), info.getData1(), -1);
				}
				else
				{
					gDLL->sendPlayerAction(GC.getGameINLINE().getActivePlayer(), PLAYER_ACTION_APPLY_EVENT, pPopupReturn->getButtonClicked(), info.getData1(), -1);
				}
			}
		}
		break;

	case BUTTONPOPUP_FREE_COLONY:
		if (pPopupReturn->getButtonClicked() >= 0)
		{
			gDLL->sendDoTask(pPopupReturn->getButtonClicked(), TASK_LIBERATE, 0, -1, false, false, false, false);
		}
		break;

	case BUTTONPOPUP_CHOOSE_PROFESSION:
		if (pPopupReturn->getButtonClicked() == -1 || pPopupReturn->getButtonClicked() == -2 || pPopupReturn->getButtonClicked() >= GC.getNumProfessionInfos())
		{
			WtpProfessionBatch::end(); // (no profession was chosen: the group of selected units is over)
		}
		if (pPopupReturn->getButtonClicked() == -1)
		{
			gDLL->sendDoTask(info.getData1(), TASK_SET_CITIZEN_AUTOMATED, info.getData2(), pPopupReturn->getButtonClicked(), false, false, false, false);
		}
		else if (pPopupReturn->getButtonClicked() == -2)
		{
			CvPopupInfo* pInfo = new CvPopupInfo(BUTTONPOPUP_CONFIRMTASK, info.getData1(), info.getData2(), TASK_CLEAR_SPECIALTY);
			pInfo->setText(GC.getCommandInfo(COMMAND_CLEAR_SPECIALTY).getTextKeyWide());
			gDLL->getInterfaceIFace()->addPopup(pInfo, NO_PLAYER, true);
		}
		else if (pPopupReturn->getButtonClicked() < GC.getNumProfessionInfos())
		{
			if (GET_PLAYER(GC.getGameINLINE().getActivePlayer()).getUnit(info.getData2()) != NULL)
			{
				gDLL->sendDoCommand(info.getData2(), COMMAND_PROFESSION, pPopupReturn->getButtonClicked(), -1, false);
				// WTP: several selected units: the others get the same profession as far as the colony has free places for it
				// (with the shift key and only one selected unit: all units of the plot of the same kind, see WtpProfessionBatch::apply; a popup of the game does not pass
				// the shift key on to gDLL->shiftKey())
				WtpProfessionBatch::apply(info.getData1(), info.getData2(), (ProfessionTypes)pPopupReturn->getButtonClicked(), info.getData3(),
					gDLL->shiftKey() || (GetAsyncKeyState(VK_SHIFT) & 0x8000) != 0);
			}
			else if (GET_PLAYER(GC.getGameINLINE().getActivePlayer()).getEuropeUnitById(info.getData2()) != NULL)
			{
				gDLL->sendPlayerAction(GC.getGameINLINE().getActivePlayer(), PLAYER_ACTION_EUROPE_CHANGE_PROFESSION, info.getData2(), pPopupReturn->getButtonClicked(), -1);
			}
			else
			{
				gDLL->sendDoTask(info.getData1(), TASK_CHANGE_PROFESSION, info.getData2(), pPopupReturn->getButtonClicked(), false, false, false, false);
			}
		}
		break;

	case BUTTONPOPUP_PURCHASE_EUROPE_UNIT:
		if (pPopupReturn->getButtonClicked() < GC.getNumUnitInfos())
		{
			gDLL->sendPlayerAction(GC.getGameINLINE().getActivePlayer(), PLAYER_ACTION_BUY_EUROPE_UNIT, pPopupReturn->getButtonClicked(), -1, -1);
		}
		break;

	/*** TRIANGLETRADE 10/24/08 by DPII ***/
	case BUTTONPOPUP_PURCHASE_AFRICA_UNIT:
		if (pPopupReturn->getButtonClicked() < GC.getNumUnitInfos())
		{
			gDLL->sendPlayerAction(GC.getGameINLINE().getActivePlayer(), PLAYER_ACTION_BUY_AFRICA_UNIT, pPopupReturn->getButtonClicked(), -1, -1);
		}
		break;
	/*************************************/

	// R&R, ray, Port Royal
	case BUTTONPOPUP_PURCHASE_PORT_ROYAL_UNIT:
		if (pPopupReturn->getButtonClicked() < GC.getNumUnitInfos())
		{
			gDLL->sendPlayerAction(GC.getGameINLINE().getActivePlayer(), PLAYER_ACTION_BUY_PORT_ROYAL_UNIT, pPopupReturn->getButtonClicked(), -1, -1);
		}
		break;
	// R&R, ray, Port Royal - END

	//R&R mod, vetiarvind, trade groups - start
	case BUTTONPOPUP_SAVE_TRADEGROUP:
		if (pPopupReturn->getButtonClicked() != -2) //not nvm button
		{
			const wchar* szGroupName = pPopupReturn->getEditBoxString(0);
			CvPlayer& player = GET_PLAYER(GC.getGameINLINE().getActivePlayer());
			int lastAddedId = player.addTradeRouteGroup(szGroupName);
			CvTradeRouteGroup* addedTradeGroup = player.getTradeRouteGroupById(lastAddedId)						;
			CvString str(info.getText().c_str());

			std::vector<std::string> tradeRoutes = split(str, ',');
			for(uint i = 0 ; i < tradeRoutes.size(); ++i)
			{
				CvString tradeRouteStr = CvString(tradeRoutes[i]);
				std::vector<std::string> routeDetails = split(tradeRouteStr, ' ');
				int srcId = atoi(routeDetails[0].c_str());
				int destId = atoi(routeDetails[1].c_str());
				IDInfo europeCity((PlayerTypes)GC.getGameINLINE().getActivePlayer(),CvTradeRoute::EUROPE_CITY_ID);

				addedTradeGroup->addRoute(
					srcId != CvTradeRoute::EUROPE_CITY_ID ?	player.getCity(srcId)->getIDInfo() : europeCity,
					destId != CvTradeRoute::EUROPE_CITY_ID ?  player.getCity(destId)->getIDInfo() : europeCity,
					(YieldTypes) atoi(routeDetails[2].c_str()));
			}

		}
		break;

	//R&R mod, vetiarvind, trade groups - end

	case BUTTONPOPUP_FOUNDING_FATHER:
		if (pPopupReturn->getButtonClicked() == -1)
		{
			CvPopupInfo* pInfo = new CvPopupInfo(BUTTONPOPUP_FOUNDING_FATHER, info.getData1(), info.getData2(), info.getData3(), info.getFlags(), info.getOption1(), info.getOption2());
			gDLL->getInterfaceIFace()->addPopup(pInfo, GC.getGameINLINE().getActivePlayer(), false, true);

			pInfo = new CvPopupInfo(BUTTONPOPUP_PYTHON_SCREEN);
			pInfo->setText(L"showFoundingFatherScreen");
			pInfo->setData1(GC.getFatherInfo((FatherTypes)info.getData1()).getFatherCategory());
			gDLL->getInterfaceIFace()->addPopup(pInfo, GC.getGameINLINE().getActivePlayer(), false, true);
		}
		else
		{
			gDLL->sendPlayerAction(GC.getGameINLINE().getActivePlayer(), PLAYER_ACTION_CONVINCE_FATHER, info.getData1(), pPopupReturn->getButtonClicked(), -1);
		}
		break;

	case BUTTONPOPUP_CIVIC_OPTION:
		if (pPopupReturn->getButtonClicked() == -1)
		{
			CvPopupInfo* pInfo = new CvPopupInfo(BUTTONPOPUP_CIVIC_OPTION, info.getData1(), info.getData2(), info.getData3(), info.getFlags(), info.getOption1(), info.getOption2());
			gDLL->getInterfaceIFace()->addPopup(pInfo, GC.getGameINLINE().getActivePlayer(), false, true);

			CivicTypes eCivic = NO_CIVIC;
			for (int iCivic = 0; iCivic < GC.getNumCivicInfos(); ++iCivic)
			{
				if (GC.getCivicInfo((CivicTypes) iCivic).getCivicOptionType() == info.getData1())
				{
					eCivic = (CivicTypes) iCivic;
					break;
				}
			}

			pInfo = new CvPopupInfo(BUTTONPOPUP_PYTHON_SCREEN);
			pInfo->setText(L"pediaJumpToCivic");
			pInfo->setData1(eCivic);
			gDLL->getInterfaceIFace()->addPopup(pInfo, GC.getGameINLINE().getActivePlayer(), false, true);
		}
		else
		{
			gDLL->sendPlayerAction(GC.getGameINLINE().getActivePlayer(), PLAYER_ACTION_SET_CIVIC, info.getData1(), pPopupReturn->getButtonClicked(), -1);
		}
		break;

	case BUTTONPOPUP_TRADE_ROUTES:
		{
			CvPlayer& kPlayer = GET_PLAYER(GC.getGameINLINE().getActivePlayer());
			std::vector<CvTradeRoute*> aiRoutes;
			kPlayer.getTradeRoutes(aiRoutes);
			for (uint i = 0; i < aiRoutes.size(); ++i)
			{
				int iRouteID = aiRoutes[i]->getID();
				bool bAssignRoute = (pPopupReturn->getCheckboxBitfield(iRouteID) != 0);
				GC.getGameINLINE().selectionListGameNetMessage(GAMEMESSAGE_DO_COMMAND, COMMAND_ASSIGN_TRADE_ROUTE, iRouteID, bAssignRoute);
			}
		}
		break;

	case BUTTONPOPUP_YIELD_IMPORT_EXPORT:
		{
			// Note: has to match code in CvCity::handleAutoTraderouteSetup

			CvPlayer& kPlayer = GET_PLAYER(GC.getGameINLINE().getActivePlayer());
			CvCity* pCity = kPlayer.getCity(info.getData1());
			if (pCity != NULL)
			{
				for (YieldTypes eYield = FIRST_YIELD; eYield < NUM_YIELD_TYPES; ++eYield)
				{
					if (GC.getYieldInfo(eYield).isCargo())
					{
						YieldTypes eExportYield = eYield + NUM_YIELD_TYPES;
						// transport feeder - start - Nightinggale
						// R&R mod, vetiarvind, max yield import limit - start

						// if yield is to be skipped, skip it before looking up data for performance reasons
						if (info.getOption1()) //if we are in "condensed" mode, only consider produced and traded yields
						{
							if(!isYieldSupportedInExportPanelForCity(pCity, eYield))
								continue;
						}

						// load yield data and store in human readable variable names
						const bool bImport          = (pPopupReturn->getCheckboxBitfield(eYield)       & 0x01);
						const bool bExport          = (pPopupReturn->getCheckboxBitfield(eExportYield) & 0x01);
						const bool bMaintainImport  = (pPopupReturn->getCheckboxBitfield(eYield)       & 0x02);
						const bool bAutoExport      = (pPopupReturn->getCheckboxBitfield(eExportYield) & 0x02);
						// WTP: land only / sea only (bit 1 = land, bit 2 = sea)
						// the popup has no land / sea checkboxes: the settings made in the new window stay as they are
						const int iImportDomains    = pCity->getImportDomains(eYield);
						const int iExportDomains    = pCity->getExportDomains(eYield);
						const int iImportLimitLevel =  pPopupReturn->getSpinnerWidgetValue(eYield);
						const int iMaintainLevel    =  pPopupReturn->getSpinnerWidgetValue(eExportYield);

						// check if any data is different from the same data in the city
						if (bImport != pCity->isImport(eYield)
							|| bExport != pCity->isExport(eYield)
							|| bMaintainImport != pCity->getImportsMaintain(eYield)
							|| bAutoExport != pCity->isAutoExport(eYield) // auto traderoute - Nightinggale
							|| iImportDomains != pCity->getImportDomains(eYield)
							|| iExportDomains != pCity->getExportDomains(eYield)
							|| iMaintainLevel != pCity->getMaintainLevel(eYield)
							|| iImportLimitLevel != pCity->getImportsLimit(eYield) // R&R mod, vetiarvind, max yield import limit
							)
						{
							// a difference is detected. Send one network package containing everything.
							// It's not important what changed because the update is all or nothing.

							// first merge the ints values into a single int because the network package only has a single int32 available
							NetworkDataTradeRouteInts buffer;
							buffer.iImportLimitLevel = iImportLimitLevel;
							buffer.iMaintainLevel    = iMaintainLevel;

							gDLL->sendDoTask(info.getData1(), TASK_YIELD_TRADEROUTE, (int)eYield | (iImportDomains << 8) | (iExportDomains << 10), buffer.iNetwork, bImport, bExport, bMaintainImport, bAutoExport);
						}
						// R&R mod, vetiarvind, max yield import limit - end
						// transport feeder - end - Nightinggale
					}
				}
			}

			// auto traderoute - start - Nightinggale
			if (pPopupReturn->getButtonClicked() >= 3 && pPopupReturn->getButtonClicked() <= 4)
			{
				// WTP: trade route presets
				gDLL->sendDoTask(info.getData1(), TASK_TRADEROUTE_PRESET, pPopupReturn->getButtonClicked() - 3, 0, false, false, false, false);
			}
			else if (pPopupReturn->getButtonClicked() >= 0)
			{
				bool bReset          = pPopupReturn->getButtonClicked() == 0;
				bool bImportAll      = pPopupReturn->getButtonClicked() == 1;
				bool bAutoExportAll  = pPopupReturn->getButtonClicked() == 2;
				gDLL->sendDoTask(info.getData1(), TASK_AUTO_TRADEROUTE, 0, 0, bReset, bImportAll, bAutoExportAll, false);
			}
			// auto traderoute - end - Nightinggale
		}
		break;

	// Teacher List - start - Nightinggale
	// expert queue - start
	case BUTTONPOPUP_EXPERT_QUEUE_PICK:
		if (pPopupReturn->getButtonClicked() == MAX_INT)
		{
			// back to the normal education choice
			CvPopupInfo* pInfo = new CvPopupInfo(BUTTONPOPUP_CHOOSE_EDUCATION, info.getData1(), info.getData2());
			gDLL->getInterfaceIFace()->addPopup(pInfo, GC.getGameINLINE().getActivePlayer(), true, true);
		}
		else if (pPopupReturn->getButtonClicked() >= 0)
		{
			// button ID = queue entry ID; the synced side checks everything again
			gDLL->sendPlayerAction(GC.getGameINLINE().getActivePlayer(), PLAYER_ACTION_EXPERT_QUEUE_EDUCATE, info.getData1(), info.getData2(), pPopupReturn->getButtonClicked());
		}
		break;

	case BUTTONPOPUP_EXPERT_QUEUE_JOB:
		if (!info.getOption1())
		{
			handleExpertQueueQuickMenu(pPopupReturn, info); // WTP: quick menu of a job
			break;
		}
		{
			// Make the queue entries for this job spot match the spinners: add missing ones, remove the newest extra ones,
			// and put the first entry of a row at the place of its priority spinner.
			const PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
			const CvPlayer& kPlayer = GET_PLAYER(ePlayer);
			const CvCity* pCity = kPlayer.getCity(info.getData1());
			if (pCity == NULL)
			{
				break;
			}
			const int iCityPlot = info.getData3(); // -1 for building jobs
			std::vector<ExpertQueueRowRequest> aRows;
			for (ProfessionTypes eProfession = FIRST_PROFESSION; eProfession < NUM_PROFESSION_TYPES; ++eProfession)
			{
				const int iWanted = pPopupReturn->getSpinnerWidgetValue(expertQueueCountSpinner(eProfession, NO_UNIT));
				if (iWanted < 0)
				{
					continue; // no spinner for this job (widgets that don't exist read -1)
				}
				ExpertQueueRowRequest kRow;
				kRow.eProfession = eProfession;
				kRow.eUnit = NO_UNIT;
				kRow.iCityPlot = iCityPlot;
				kRow.iWanted = iWanted;
				kRow.iRank = pPopupReturn->getSpinnerWidgetValue(expertQueuePrioritySpinner(eProfession, NO_UNIT));
				aRows.push_back(kRow);
			}
			// experts without a job (school, stockade/fort): spinner index NUM_PROFESSION_TYPES + unit
			for (UnitTypes eUnit = FIRST_UNIT; eUnit < NUM_UNIT_TYPES; ++eUnit)
			{
				const int iWanted = pPopupReturn->getSpinnerWidgetValue(expertQueueCountSpinner(NO_PROFESSION, eUnit));
				if (iWanted < 0)
				{
					continue;
				}
				ExpertQueueRowRequest kRow;
				kRow.eProfession = NO_PROFESSION;
				kRow.eUnit = eUnit;
				kRow.iCityPlot = -1;
				kRow.iWanted = iWanted;
				kRow.iRank = pPopupReturn->getSpinnerWidgetValue(expertQueuePrioritySpinner(NO_PROFESSION, eUnit));
				aRows.push_back(kRow);
			}
			syncExpertQueueRows(ePlayer, pCity->getID(), aRows, s_iExpertQueueMode == EXPERT_QUEUE_MODE_CITY);
			if (pPopupReturn->getButtonClicked() == EXPERT_QUEUE_TOGGLE_BUTTON)
			{
				// next mode (all schools, the school of this city, buy in Europe): the same popup again (the settings above are already sent)
				s_iExpertQueueMode = (s_iExpertQueueMode + 1) % NUM_EXPERT_QUEUE_MODES;
				CvPopupInfo* pReopen = new CvPopupInfo(BUTTONPOPUP_EXPERT_QUEUE_JOB, info.getData1(), info.getData2(), info.getData3(), 0, true);
				gDLL->getInterfaceIFace()->addPopup(pReopen, ePlayer, true, true);
			}
		}
		break;
	// expert queue - end

	case BUTTONPOPUP_TEACHER_LIST:
		{
			CvPlayer& kPlayer = GET_PLAYER(GC.getGameINLINE().getActivePlayer());
			CvCity* pCity = kPlayer.getCity(info.getData1());
			if (pCity != NULL)
			{
				if (pPopupReturn->getCheckboxBitfield(1) & 0x01)
				{
					// Reset checkbox is set
					for (int iUnit = 0; iUnit < GC.getNumUnitInfos(); iUnit++)
					{
						UnitTypes eUnit = (UnitTypes)iUnit;
						if (pCity->getOrderedStudents(eUnit) > 0 || pCity->getOrderedStudentsRepeat(eUnit))
						{
							gDLL->sendDoTask(info.getData1(), TASK_CHANGE_ORDERED_STUDENTS, 0, 0, false, false, true, false);
							break;
						}
					}
					break;
				} else {
					// Send doTasks though a pipeline like cache.
					// This way the last DoTask is in the cache when the loop is done.
					// This is because the last DoTask needs to be found as it needs bAlt to be set
					//  in order to call CvCity::checkOrderedStudentsForRepeats()
					UnitTypes eUnitCached = NO_UNIT;
					bool bRepeatCached = false;
					int iLevelCached = 0;
					for (int iUnit = 0; iUnit < GC.getNumUnitInfos(); iUnit++)
					{
						UnitTypes eUnit = (UnitTypes)iUnit;
						int iLevel = pPopupReturn->getSpinnerWidgetValue(iUnit);
						bool bRepeat = (pPopupReturn->getCheckboxBitfield(iUnit) & 0x01);

						if (iLevel >= 0 && ( iLevel != pCity->getOrderedStudents(eUnit) || bRepeat != pCity->getOrderedStudentsRepeat(eUnit)))
						{
							if (eUnitCached != NO_UNIT)
							{
								gDLL->sendDoTask(info.getData1(), TASK_CHANGE_ORDERED_STUDENTS, eUnitCached, iLevelCached, bRepeatCached, false, false, false);
							}
							eUnitCached = eUnit;
							iLevelCached = iLevel;
							bRepeatCached = bRepeat;
						}
					}
					if (eUnitCached != NO_UNIT)
					{
						gDLL->sendDoTask(info.getData1(), TASK_CHANGE_ORDERED_STUDENTS, eUnitCached, iLevelCached, bRepeatCached, true, false, false);
					}
				}
			}
		}
		break;
	// Teacher List - end - Nightinggale

	// R&R, Robert Surcouf, Custom House Popup-Screen START
	case BUTTONPOPUP_CUSTOM_HOUSE:
		{
			CvPlayer& kPlayer = GET_PLAYER(GC.getGameINLINE().getActivePlayer());
			CvCity* pCity = kPlayer.getCity(info.getData1());
			if (pCity != NULL)
			{
				for (int iYield = 0; iYield < NUM_YIELD_TYPES; ++iYield)
				{
					YieldTypes eYield = (YieldTypes) iYield;
					// ray, making special storage capacity rules for Yields XML configurable
					if (GC.getYieldInfo((YieldTypes)iYield).isCargo() && !GC.getYieldInfo((YieldTypes)iYield).isIgnoredForStorageCapacity())
					// if (GC.getYieldInfo((YieldTypes) iYield).isCargo() && (eYield != YIELD_FOOD) && (eYield != YIELD_LUMBER) && (eYield != YIELD_STONE))
					{
						bool bNeverSell = (pPopupReturn->getCheckboxBitfield(iYield) & 0x01);
						int iLevel = pPopupReturn->getSpinnerWidgetValue(iYield);

						if (bNeverSell != pCity->isCustomHouseNeverSell(eYield) || iLevel != pCity->getCustomHouseSellThreshold(eYield))
						{
							gDLL->sendDoTask(info.getData1(), TASK_CHANGE_CUSTOM_HOUSE_SETTINGS, iYield, iLevel, bNeverSell, false, false, false);
						}
					}
				}
			}
		}
		break;

	case BUTTONPOPUP_DOMESTIC_MARKET:
		{
		}
		break;
	// R&R, Robert Surcouf, Custom House Popup-Screen END

	case BUTTONPOPUP_PROMOTE:
		{
			CvPlayer& kPlayer = GET_PLAYER(GC.getGameINLINE().getActivePlayer());
			CvSelectionGroup* pSelectionGroup = gDLL->getInterfaceIFace()->getSelectionList();
			int iPromotion = pPopupReturn->getButtonClicked();
			if (iPromotion < GC.getNumPromotionInfos())
			{
				if (pSelectionGroup != NULL)
				{
					CLLNode<IDInfo>* pUnitNode = pSelectionGroup->headUnitNode();
					while (pUnitNode != NULL)
					{
						CvUnit* ploopUnit = pSelectionGroup->getUnitNodeLoop(pUnitNode);
						if (NULL != ploopUnit)
						{
							gDLL->sendDoCommand(ploopUnit->getID(), COMMAND_PROMOTION, iPromotion, -1, false);
							gDLL->sendDoCommand(ploopUnit->getID(), COMMAND_PROMOTE, -1, -1, false);
						}
					}
				}
			}
		}
		break;

	case BUTTONPOPUP_CHOOSE_GOODY:
		if (pPopupReturn->getButtonClicked() == 1)
		{
			gDLL->sendPlayerAction(GC.getGameINLINE().getActivePlayer(), PLAYER_ACTION_RECEIVE_GOODY, info.getData1(), info.getData2(), info.getData3());
		}
		break;

	case BUTTONPOPUP_SELECT_YIELD_AMOUNT:
		{
			if ((PlayerActionTypes)info.getData3() == PLAYER_ACTION_SET_DIPLO_YIELD_AMOUNT)
			{
				const PlayerTypes eFromPlayer = (PlayerTypes)info.getFlags();
				if (eFromPlayer != NO_PLAYER)
				{
					gDLL->sendPlayerAction(GC.getGameINLINE().getActivePlayer(), PLAYER_ACTION_SET_DIPLO_YIELD_AMOUNT, info.getData1(), pPopupReturn->getCurrentSpinBoxValue(0), eFromPlayer);
				}
				gDLL->updateDiplomacyAttitude(true);
				break;
			}

			CvUnit* pUnit = GET_PLAYER(GC.getGameINLINE().getActivePlayer()).getUnit(info.getData2());
			if (pUnit != NULL)
			{
				// R&R, ray, fix for SHIFT issue in Africa and Port Royal
				if (pUnit->getUnitTravelState() == UNIT_TRAVEL_STATE_IN_EUROPE || pUnit->getUnitTravelState() == UNIT_TRAVEL_STATE_IN_AFRICA || pUnit->getUnitTravelState() == UNIT_TRAVEL_STATE_IN_PORT_ROYAL)
				//if (pUnit->getUnitTravelState() == UNIT_TRAVEL_STATE_IN_EUROPE)
				{
					gDLL->sendPlayerAction(GC.getGameINLINE().getActivePlayer(), (PlayerActionTypes)info.getData3(), info.getData1(), pPopupReturn->getCurrentSpinBoxValue(0), info.getData2());
				}
				else
				{
					gDLL->sendDoCommand(info.getData2(), (CommandTypes)info.getData3(), info.getData1(), pPopupReturn->getCurrentSpinBoxValue(0), false);
				}
			}
		}
		break;

	case BUTTONPOPUP_TALK_NATIVES:
		if (pPopupReturn->getButtonClicked() >= 0 && pPopupReturn->getButtonClicked() < NUM_COMMAND_TYPES)
		{
			gDLL->sendDoCommand(info.getData1(), (CommandTypes) pPopupReturn->getButtonClicked(), -1, -1, false);
		}
		else if (pPopupReturn->getButtonClicked() == NUM_COMMAND_TYPES)
		{
			gDLL->sendPlayerAction(GC.getGameINLINE().getActivePlayer(), PLAYER_ACTION_FEAT, FEAT_TALK_NATIVES, 1, -1);
		}
		break;

	case BUTTONPOPUP_ACHIEVEMENTS:
		{
			// just to avoid assert
		}
		break;

	// WTP: the job for the job automation (button: colony ID * number of professions + profession)
	case BUTTONPOPUP_ASSIGN_JOB_MENU:
		if (pPopupReturn->getButtonClicked() >= 0)
		{
			gDLL->sendDoCommand(info.getData1(), COMMAND_ASSIGN_JOB, pPopupReturn->getButtonClicked() / NUM_PROFESSION_TYPES, pPopupReturn->getButtonClicked() % NUM_PROFESSION_TYPES, false);
		}
		break;

	// WTP: transport to a city
	case BUTTONPOPUP_TRANSPORT_TO_MENU:
		if (pPopupReturn->getButtonClicked() >= 0)
		{
			CvCity* pCity = GET_PLAYER(GC.getGameINLINE().getActivePlayer()).getCity(pPopupReturn->getButtonClicked());
			if (pCity != NULL)
			{
				gDLL->sendPushMission(info.getData1(), MISSION_TRANSPORT_TO, pCity->getX(), pCity->getY(), 0, false);
			}
		}
		break;

	// TAC - Goto Menu - koma13 - START
	case BUTTONPOPUP_GOTO_MENU:
		if (pPopupReturn->getButtonClicked() >= WP_BUTTON_BASE)
		{
			// WTP: a waypoint (the number is WP_BUTTON_BASE + x * 1000 + y); with the travel automation of "Transport to Plot" where possible (wtpGotoMenuUsesTransport)
			const int iWpCode = pPopupReturn->getButtonClicked() - WP_BUTTON_BASE;
			const bool bTransport = wtpGotoMenuUsesTransport(GET_PLAYER(GC.getGameINLINE().getActivePlayer()).getUnit(info.getData1()), GC.getMap().plotINLINE(iWpCode / 1000, iWpCode % 1000));
			gDLL->sendPushMission(info.getData1(), bTransport ? MISSION_TRANSPORT_TO : MISSION_MOVE_TO, iWpCode / 1000, iWpCode % 1000, 0, false);
		}
		else if (pPopupReturn->getButtonClicked() >= 0)
		{
			CvCity* pCity = GET_PLAYER(GC.getGameINLINE().getActivePlayer()).getCity(pPopupReturn->getButtonClicked());
			if (pCity != NULL)
			{
				// WTP: with the travel automation of "Transport to City" where possible (wtpGotoMenuUsesTransport)
				const bool bTransport = wtpGotoMenuUsesTransport(GET_PLAYER(GC.getGameINLINE().getActivePlayer()).getUnit(info.getData1()), pCity->plot());
				gDLL->sendPushMission(info.getData1(), bTransport ? MISSION_TRANSPORT_TO : MISSION_MOVE_TO, pCity->getX(), pCity->getY(), 0, false);
			}
		}
		else if (pPopupReturn->getButtonClicked() == -5)
		{
			// WTP: "Set waypoint...": the unit is selected and the next order to move of it is saved as a waypoint (python)
			CyArgsList argsListWp;
			argsListWp.add(info.getData1());
			gDLL->getPythonIFace()->callFunction(PYScreensModule, "startGotoWaypointMode", argsListWp.makeFunctionArgs());
		}
		else if (pPopupReturn->getButtonClicked() == -2)
		{
			CvUnit* pUnit = GET_PLAYER(GC.getGameINLINE().getActivePlayer()).getUnit(info.getData1());
			if (pUnit != NULL)
			{
				if (pUnit->canCrossOcean(pUnit->plot(), UNIT_TRAVEL_STATE_TO_EUROPE))
				{
					gDLL->sendDoCommand(info.getData1(), COMMAND_SAIL_TO_EUROPE, UNIT_TRAVEL_STATE_TO_EUROPE, -1, false);
				}
				else
				{
					gDLL->sendDoCommand(info.getData1(), COMMAND_AUTOMATE, AUTOMATE_SAIL_TO_EUROPE, -1, false);
				}
			}
		}
		// R&R, vetiarvind, Goto other screens - START
		else if (pPopupReturn->getButtonClicked() == -3) //africa
		{
			CvUnit* pUnit = GET_PLAYER(GC.getGameINLINE().getActivePlayer()).getUnit(info.getData1());
			if (pUnit != NULL)
			{
				if (pUnit->canCrossOcean(pUnit->plot(), UNIT_TRAVEL_STATE_TO_AFRICA))
				{
					gDLL->sendDoCommand(info.getData1(), COMMAND_SAIL_TO_AFRICA, UNIT_TRAVEL_STATE_TO_AFRICA, -1, false);
				}
				else
				{
					gDLL->sendDoCommand(info.getData1(), COMMAND_AUTOMATE, AUTOMATE_SAIL_TO_AFRICA, -1, false);
				}
			}
		}
		else if (pPopupReturn->getButtonClicked() == -4) //port royal
		{
			CvUnit* pUnit = GET_PLAYER(GC.getGameINLINE().getActivePlayer()).getUnit(info.getData1());
			if (pUnit != NULL)
			{
				if (pUnit->canCrossOcean(pUnit->plot(), UNIT_TRAVEL_STATE_TO_PORT_ROYAL))
				{
					gDLL->sendDoCommand(info.getData1(), COMMAND_SAIL_TO_PORT_ROYAL, UNIT_TRAVEL_STATE_TO_PORT_ROYAL, -1, false);
				}
				else
				{
					gDLL->sendDoCommand(info.getData1(), COMMAND_AUTOMATE, AUTOMATE_SAIL_TO_PORT_ROYAL, -1, false);
				}
			}
		}
		// R&R, vetiarvind, Goto other screens - END

		break;
	// TAC - Goto Menu - koma13 - END

	case BUTTONPOPUP_CHOOSE_CITY_PLOT_YIELD:
		{
			const int iYield = pPopupReturn->getButtonClicked();
			if (iYield >= NO_YIELD) // cancel is -2
			{
				const CvCity* pCity = GET_PLAYER(GC.getGameINLINE().getActivePlayer()).getCity(info.getData1());
				if (pCity != NULL && pCity->getPreferredYieldAtCityPlot() != iYield)
				{
					gDLL->sendDoTask(info.getData1(), TASK_CHOOSE_CITY_PLOT_YIELD, iYield, -1, false, false, false, false);
				}
			}
		}
		break;

	case BUTTONPOPUP_DESYNC_LOG_COMPLETE:
		break;

	case BUTTONPOPUP_START_GAME_CHECK_FAILED:
		PopupButtonContainer<BUTTONPOPUP_START_GAME_CHECK_FAILED>::clicked(pPopupReturn);
		break;
	case BUTTONPOPUP_NETWORK_OOS_MENU:
		PopupButtonContainer<BUTTONPOPUP_NETWORK_OOS_MENU>::clicked(pPopupReturn);
		break;

	case BUTTONPOPUP_NO_EVENT_ON_OK_CLICKED:
		// generic "do nothing"
		break;

	default:
		FAssert(false);
		break;
	}
}

void CvDLLButtonPopup::OnFocus(CvPopup* pPopup, CvPopupInfo &info)
{
	CxDesyncMonitor StartAsyncExecution;

	if (gDLL->getInterfaceIFace()->popupIsDying(pPopup))
	{
		return;
	}

	PopupButtonContainerBase* container = PopupButtonContainerBase::getNew(info.getButtonPopupType());
	if (container != NULL)
	{
		container->OnFocus(pPopup, info);
		SAFE_DELETE(container);
		return;
	}

	switch (info.getButtonPopupType())
	{
	case BUTTONPOPUP_CHOOSEPRODUCTION:
		if (info.getData2() == WTP_BUY_MATERIALS_POPUP)
		{
			// WTP: the buy panel is wanted while the city is producing; the view jumps to the city as for the popup of a finished project
			CvCity* pBuyCity = GET_PLAYER(GC.getGameINLINE().getActivePlayer()).getCity(info.getData1());
			if (pBuyCity != NULL)
			{
				gDLL->getInterfaceIFace()->lookAtCityOffset(pBuyCity->getID());
			}
			break;
		}
		if (info.getData2() == WTP_UNIT_WAYPOINT_POPUP)
		{
			// WTP: the view jumps to the colony where the unit was born
			const CvPlot* pBornPlot = GC.getMap().plotByIndexINLINE(info.getData3());
			if (pBornPlot != NULL && pBornPlot->isCity())
			{
				gDLL->getInterfaceIFace()->lookAtCityOffset(pBornPlot->getPlotCity()->getID());
			}
			break;
		}
		if (info.getData2() == WTP_NATIVE_WAYPOINT_POPUP)
		{
			break; // WTP: the waypoint popup is wanted while the city is producing
		}
		{
			PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
			CvCity* pCity = GET_PLAYER(ePlayer).getCity(info.getData1());

			if (NULL == pCity || pCity->getOwnerINLINE() != ePlayer || pCity->isProduction())
			{
				gDLL->getInterfaceIFace()->popupSetAsCancelled(pPopup);
				break;
			}

			gDLL->getInterfaceIFace()->lookAtCityOffset(pCity->getID());
		}
		break;

	case BUTTONPOPUP_CHOOSE_EDUCATION:
		{
			PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
			CvCity* pCity = GET_PLAYER(ePlayer).getCity(info.getData1());
			if (NULL == pCity || pCity->getOwnerINLINE() != ePlayer)
			{
				gDLL->getInterfaceIFace()->popupSetAsCancelled(pPopup);
			}
			else
			{
				gDLL->getInterfaceIFace()->lookAtCityOffset(pCity->getID());
			}

		}
		break;

	case BUTTONPOPUP_RAZECITY:
		{
			PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
			CvCity* pCity = GET_PLAYER(ePlayer).getCity(info.getData1());

			if (NULL == pCity || pCity->getOwnerINLINE() != ePlayer)
			{
				gDLL->getInterfaceIFace()->popupSetAsCancelled(pPopup);
				break;
			}

			gDLL->getInterfaceIFace()->lookAtCityOffset(pCity->getID());
		}
		break;

	case BUTTONPOPUP_PYTHON:
	case BUTTONPOPUP_FEAT:
	case BUTTONPOPUP_PYTHON_SCREEN:
	case BUTTONPOPUP_MOVIE:
		if (!info.getOnFocusPythonCallback().IsEmpty())
		{
			long iResult;
			CyArgsList argsList;
			argsList.add(info.getData1());
			argsList.add(info.getData2());
			argsList.add(info.getData3());
			argsList.add(info.getFlags());
			argsList.add(info.getText());
			argsList.add(info.getOption1());
			argsList.add(info.getOption2());
			gDLL->getPythonIFace()->callFunction(PYScreensModule, info.getOnFocusPythonCallback(), argsList.makeFunctionArgs(), &iResult);
			if (0 != iResult)
			{
				gDLL->getInterfaceIFace()->popupSetAsCancelled(pPopup);
			}
		}
		break;

	case BUTTONPOPUP_FOUNDING_FATHER:
		if (!GET_TEAM(GC.getGameINLINE().getActiveTeam()).canConvinceFather((FatherTypes) info.getData1()))
		{
			gDLL->getInterfaceIFace()->popupSetAsCancelled(pPopup);
		}
		break;
	}
}

// returns false if popup is not launched
// WTP: POPUPS IN THE MIDDLE OF THE SCREEN (player option, off by default; idea: Col4Dragger by Barra). The game puts the multipurpose popups (go to,
// profession, events, texts...) at the top right of the screen; the place is fixed in the exe, but the window can be dragged at its upper border. So that
// is done here: after a popup was opened, its golden upper border is looked for at its fixed place, and the window is dragged to the middle at once with one
// uninterrupted series of mouse inputs. Only then the cursor goes to the first line that can be clicked (looking for it before the drag delays the drag
// noticeably). The game does not tell where that is, so it is read from the picture of the window: the lines of text are searched, the likely one is taken,
// and the game colors the line under the cursor golden if it can be clicked (otherwise the next line is tried). It only concerns the own screen (no game data).
// A popup with real buttons (OK, Cancel, "Buy in Europe"...): the cursor goes to its first button (the uppermost, the left one of a row); before that at most
// two lines above the button are tried.
// The numbers were measured at 2560x1440, 1920x1080 and 1280x720; the size of the popup and its distance to the right border are the same there.
#ifndef MOUSEEVENTF_VIRTUALDESK
#define MOUSEEVENTF_VIRTUALDESK 0x4000
#endif
#ifndef SM_XVIRTUALSCREEN
#define SM_XVIRTUALSCREEN 76
#define SM_YVIRTUALSCREEN 77
#define SM_CXVIRTUALSCREEN 78
#define SM_CYVIRTUALSCREEN 79
#endif

static const int WTP_POPUP_BORDER_Y = 79; // the row of the golden border
static const int WTP_POPUP_MIDDLE_FROM_RIGHT = 231; // the middle of a popup of the usual width (400), counted from the right border of the screen
static const int WTP_POPUP_MAX_TRIES = 6;
static const int WTP_POPUP_MIN_BORDER = 250; // so many pixels of a row have the color of the border: it is the border (386 at the usual width)
static const int WTP_POPUP_MAX_LINES = 14; // so many lines are tried at most
static const int WTP_POPUP_MAX_LINES_BUTTON = 2; // the same in a popup with buttons
static const DWORD WTP_POPUP_LOOK_MS = 10; // the time between two looks while something is expected (in fact: every frame)
static const DWORD WTP_POPUP_FIND_MS = 300; // so long the dragged popup is looked for at its new place
static const DWORD WTP_POPUP_LINE_MS = 80; // so long a line has time to turn golden

enum WtpPopupPhases
{
	WTP_POPUP_PHASE_WAIT, // look for a new popup at the top right
	WTP_POPUP_PHASE_FIND, // it was dragged: look for it at its new place
	WTP_POPUP_PHASE_LINE, // the cursor is on a line: is it golden?
};

struct WtpPopupLine
{
	int iTop; // (client coordinates)
	int iLeft;
	int iRight;
	bool bIndented; // not at the left border as the headline and the text: a line with a symbol or a button in the middle
};

// a part of the screen (the functions of gdi32 from the loaded library: the DLL is not linked with it)
class WtpScreenPart
{
public:
	WtpScreenPart() : m_iX(0), m_iY(0), m_iWidth(0), m_iHeight(0) {}

	bool capture(HWND hWnd, int iX, int iY, int iWidth, int iHeight)
	{
		typedef HDC (WINAPI *CreateDCFunction)(HDC);
		typedef HBITMAP (WINAPI *CreateBitmapFunction)(HDC, int, int);
		typedef HGDIOBJ (WINAPI *SelectFunction)(HDC, HGDIOBJ);
		typedef BOOL (WINAPI *BitBltFunction)(HDC, int, int, int, int, HDC, int, int, DWORD);
		typedef int (WINAPI *GetBitsFunction)(HDC, HBITMAP, UINT, UINT, LPVOID, LPBITMAPINFO, UINT);
		typedef BOOL (WINAPI *DeleteObjectFunction)(HGDIOBJ);
		typedef BOOL (WINAPI *DeleteDCFunction)(HDC);

		m_iWidth = 0;
		m_iHeight = 0;
		HMODULE hGdi = GetModuleHandleA("gdi32.dll");
		if (hGdi == NULL || iWidth <= 0 || iHeight <= 0)
		{
			return false;
		}
		CreateDCFunction pCreateDC = (CreateDCFunction)GetProcAddress(hGdi, "CreateCompatibleDC");
		CreateBitmapFunction pCreateBitmap = (CreateBitmapFunction)GetProcAddress(hGdi, "CreateCompatibleBitmap");
		SelectFunction pSelect = (SelectFunction)GetProcAddress(hGdi, "SelectObject");
		BitBltFunction pBitBlt = (BitBltFunction)GetProcAddress(hGdi, "BitBlt");
		GetBitsFunction pGetBits = (GetBitsFunction)GetProcAddress(hGdi, "GetDIBits");
		DeleteObjectFunction pDeleteObject = (DeleteObjectFunction)GetProcAddress(hGdi, "DeleteObject");
		DeleteDCFunction pDeleteDC = (DeleteDCFunction)GetProcAddress(hGdi, "DeleteDC");
		if (pCreateDC == NULL || pCreateBitmap == NULL || pSelect == NULL || pBitBlt == NULL || pGetBits == NULL || pDeleteObject == NULL || pDeleteDC == NULL)
		{
			return false;
		}
		POINT pt = { iX, iY };
		if (!ClientToScreen(hWnd, &pt))
		{
			return false;
		}
		HDC hScreen = GetDC(NULL);
		if (hScreen == NULL)
		{
			return false;
		}
		bool bDone = false;
		HDC hMemory = pCreateDC(hScreen);
		HBITMAP hBitmap = pCreateBitmap(hScreen, iWidth, iHeight);
		if (hMemory != NULL && hBitmap != NULL)
		{
			HGDIOBJ hOld = pSelect(hMemory, hBitmap);
			const bool bCopied = (pBitBlt(hMemory, 0, 0, iWidth, iHeight, hScreen, pt.x, pt.y, SRCCOPY) != 0);
			pSelect(hMemory, hOld);
			if (bCopied)
			{
				BITMAPINFO kInfo;
				ZeroMemory(&kInfo, sizeof(kInfo));
				kInfo.bmiHeader.biSize = sizeof(BITMAPINFOHEADER);
				kInfo.bmiHeader.biWidth = iWidth;
				kInfo.bmiHeader.biHeight = -iHeight; // (the first row is the upper one)
				kInfo.bmiHeader.biPlanes = 1;
				kInfo.bmiHeader.biBitCount = 32;
				kInfo.bmiHeader.biCompression = BI_RGB;
				m_auiPixels.resize(iWidth * iHeight);
				bDone = (pGetBits(hScreen, hBitmap, 0, iHeight, &m_auiPixels[0], &kInfo, DIB_RGB_COLORS) == iHeight);
			}
		}
		if (hBitmap != NULL)
		{
			pDeleteObject(hBitmap);
		}
		if (hMemory != NULL)
		{
			pDeleteDC(hMemory);
		}
		ReleaseDC(NULL, hScreen);
		if (bDone)
		{
			m_iX = iX;
			m_iY = iY;
			m_iWidth = iWidth;
			m_iHeight = iHeight;
		}
		return bDone;
	}

	int getLeft() const { return m_iX; }
	int getTop() const { return m_iY; }
	int getRight() const { return m_iX + m_iWidth; } // (the first column / row behind it)
	int getBottom() const { return m_iY + m_iHeight; }

	// (client coordinates; outside of the part: no)
	bool isColor(int iX, int iY, int iRed, int iGreen, int iBlue, int iRange) const
	{
		if (!isInside(iX, iY))
		{
			return false;
		}
		const DWORD uiPixel = getPixel(iX, iY);
		return abs((int)((uiPixel >> 16) & 0xFF) - iRed) <= iRange && abs((int)((uiPixel >> 8) & 0xFF) - iGreen) <= iRange && abs((int)(uiPixel & 0xFF) - iBlue) <= iRange;
	}

	// text and symbols are bright, the map behind the window is darkened
	bool isBright(int iX, int iY) const
	{
		if (!isInside(iX, iY))
		{
			return false;
		}
		const DWORD uiPixel = getPixel(iX, iY);
		return ((uiPixel >> 16) & 0xFF) >= 185 || ((uiPixel >> 8) & 0xFF) >= 185;
	}

	// the light brown of a button (without the cursor on it, it is orange then): 170,143,90 at its upper border, darker and darker down to 90,72,42.
	// The window behind it is darker, its border is more red
	bool isButtonColor(int iX, int iY) const
	{
		if (!isInside(iX, iY))
		{
			return false;
		}
		const DWORD uiPixel = getPixel(iX, iY);
		const int iRed = (uiPixel >> 16) & 0xFF;
		const int iGreen = (uiPixel >> 8) & 0xFF;
		const int iBlue = uiPixel & 0xFF;
		return iRed >= 85 && iRed <= 182 && iRed - iGreen >= 10 && iRed - iGreen <= 40 && iGreen - iBlue >= 22 && iGreen - iBlue <= 64;
	}

	// how many pixels of this part of a row have the color of a button; the average red of them
	int countButtonColor(int iFrom, int iTo, int iY, int& iAverageRed) const
	{
		int iCount = 0;
		int iSum = 0;
		for (int iX = iFrom; iX <= iTo; ++iX)
		{
			if (isButtonColor(iX, iY))
			{
				iSum += (getPixel(iX, iY) >> 16) & 0xFF;
				++iCount;
			}
		}
		iAverageRed = iCount > 0 ? iSum / iCount : 0;
		return iCount;
	}

	// is the golden border of a popup in this row? From where to where
	bool isBorderRow(int iY, int& iFrom, int& iTo) const
	{
		int iCount = 0;
		for (int iX = getLeft(); iX < getRight(); ++iX)
		{
			if (isColor(iX, iY, 150, 101, 51, 2))
			{
				if (iCount == 0)
				{
					iFrom = iX;
				}
				iTo = iX;
				++iCount;
			}
		}
		return iCount >= WTP_POPUP_MIN_BORDER;
	}

private:
	bool isInside(int iX, int iY) const { return iX >= m_iX && iY >= m_iY && iX < m_iX + m_iWidth && iY < m_iY + m_iHeight; }
	DWORD getPixel(int iX, int iY) const { return m_auiPixels[(iY - m_iY) * m_iWidth + (iX - m_iX)]; }

	std::vector<DWORD> m_auiPixels;
	int m_iX;
	int m_iY;
	int m_iWidth;
	int m_iHeight;
};

static bool s_bWtpPopupCenter = false;
static bool s_bWtpPopupDone = false; // this popup was moved (or it did not work): nothing more until the next popup
static WtpPopupPhases s_eWtpPopupPhase = WTP_POPUP_PHASE_WAIT;
static int s_iWtpPopupTries = 0;
static DWORD s_dwWtpPopupPhase = 0; // when the phase (or the line) began
static int s_iWtpPopupTop = 0; // where the upper border and the middle of the popup should be after the drag (client coordinates)
static int s_iWtpPopupMiddle = 0;
static int s_iWtpPopupHalfWidth = 200;
static int s_iWtpPopupLine = 0; // the line the cursor is on
static std::vector<WtpPopupLine> s_akWtpPopupLines; // the lines in the order in which they are tried
static bool s_bWtpPopupButton = false; // the popup has real buttons
static RECT s_kWtpPopupButton = { 0, 0, 0, 0 }; // the first one
static DWORD s_dwWtpPopupEvent = 0;
static DWORD s_dwWtpPopupNext = 0;
static POINT s_kWtpPopupCursor = { 0, 0 }; // where the cursor was before the drag
static POINT s_kWtpPopupSet = { 0, 0 }; // where the cursor was put on a line

void wtpSetPopupCenter(bool bNewValue)
{
	s_bWtpPopupCenter = bNewValue;
}

// a popup was opened or closed (the next one of the queue may appear then)
static void wtpPopupCenterEvent()
{
	s_dwWtpPopupEvent = GetTickCount() | 1;
	s_bWtpPopupDone = false;
	s_eWtpPopupPhase = WTP_POPUP_PHASE_WAIT;
	s_iWtpPopupTries = 0;
	s_dwWtpPopupNext = GetTickCount(); // (the next look at once)
}

static void wtpFillMouseInput(INPUT& kInput, const POINT& kScreen, DWORD uiFlags)
{
	const int iLeft = GetSystemMetrics(SM_XVIRTUALSCREEN);
	const int iTop = GetSystemMetrics(SM_YVIRTUALSCREEN);
	const int iWidth = std::max(1, GetSystemMetrics(SM_CXVIRTUALSCREEN));
	const int iHeight = std::max(1, GetSystemMetrics(SM_CYVIRTUALSCREEN));
	ZeroMemory(&kInput, sizeof(INPUT));
	kInput.type = INPUT_MOUSE;
	kInput.mi.dx = (LONG)(((__int64)(kScreen.x - iLeft) * 65536 + iWidth - 1) / iWidth);
	kInput.mi.dy = (LONG)(((__int64)(kScreen.y - iTop) * 65536 + iHeight - 1) / iHeight);
	kInput.mi.dwFlags = uiFlags | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK;
}

// how far down the popup goes (measured at three heights, between them in proportion)
static int wtpGetPopupCenterDY(int iHeight)
{
	if (iHeight <= 720)
	{
		return 61;
	}
	if (iHeight <= 1080)
	{
		return 61 + (iHeight - 720) * (200 - 61) / (1080 - 720);
	}
	return std::min(700, 200 + (iHeight - 1080) * (401 - 200) / (1440 - 1080));
}

// the first button of this row whose upper border is here or just above: the leftmost stretch of the color of a button that goes on for the height of a button and
// becomes darker downwards (so a picture or the map behind the window is no button)
static bool wtpFindPopupButtonInRow(const WtpScreenPart& kScreen, int iLeft, int iRight, int iY, RECT& kButton)
{
	int iStart = -1;
	int iLast = -1;
	for (int iX = iLeft; iX <= iRight; ++iX)
	{
		if (iX < iRight && kScreen.isButtonColor(iX, iY))
		{
			if (iStart < 0)
			{
				iStart = iX;
			}
			iLast = iX;
			continue;
		}
		if (iStart < 0 || (iX < iRight && iX - iLast <= 2))
		{
			continue;
		}
		const int iWidth = iLast - iStart + 1;
		if (iWidth >= 40)
		{
			int iTopRed = 0;
			int iRed = 0;
			kScreen.countButtonColor(iStart, iLast, iY + 2, iTopRed);
			int iHeight = 0;
			// (the text and the symbols of a button leave at least half of a row free)
			while (iHeight < 200 && 2 * kScreen.countButtonColor(iStart, iLast, iY + iHeight, iRed) >= iWidth)
			{
				++iHeight;
			}
			if (iHeight >= 18)
			{
				kScreen.countButtonColor(iStart, iLast, iY + iHeight - 3, iRed);
				if (iTopRed - iRed >= 25)
				{
					kButton.left = iStart;
					kButton.right = iLast;
					kButton.top = iY;
					kButton.bottom = iY + iHeight - 1;
					return true;
				}
			}
		}
		iStart = -1;
	}
	return false;
}

// the first button of the popup: the uppermost, the left one of a row (the upper borders of a row can differ by a pixel, so the row is looked at again a bit lower)
static bool wtpFindPopupButton(const WtpScreenPart& kScreen, int iLeft, int iTop, int iWidth, int iBottom, RECT& kButton)
{
	for (int iY = iTop + 8; iY < iBottom - 20; ++iY)
	{
		if (wtpFindPopupButtonInRow(kScreen, iLeft + 8, iLeft + iWidth - 8, iY, kButton))
		{
			RECT kLower;
			if (wtpFindPopupButtonInRow(kScreen, iLeft + 8, iLeft + iWidth - 8, iY + 2, kLower) && kLower.left < kButton.left)
			{
				kButton = kLower;
			}
			return true;
		}
	}
	return false;
}

// the lines of text of the popup whose upper border is in the row iTop and begins at iLeft (of the window), the likely ones first
static void wtpFindPopupLines(const WtpScreenPart& kScreen, int iLeft, int iTop, int iWidth)
{
	s_akWtpPopupLines.clear();
	int iBottom = kScreen.getBottom();
	int iFrom = 0;
	int iTo = 0;
	for (int iY = iTop + 30; iY < iBottom; ++iY)
	{
		if (kScreen.isBorderRow(iY, iFrom, iTo))
		{
			iBottom = iY;
		}
	}
	std::vector<WtpPopupLine> akText;
	WtpPopupLine kLine;
	kLine.iTop = -1;
	kLine.iLeft = 0;
	kLine.iRight = 0;
	kLine.bIndented = true;
	int iLast = -1;
	// (columns measured from the left border of the window: headline and text begin at 18 - 20, the symbols of the lines at 22 - 24, their text at 54 or 62;
	// a scroll bar is in the last 60 columns)
	for (int iY = iTop + 8; iY <= iBottom - 6; ++iY)
	{
		int iCount = 0;
		int iMin = 0;
		int iMax = 0;
		if (iY < iBottom - 6)
		{
			for (int iX = iLeft + 52; iX < iLeft + iWidth - 70; ++iX)
			{
				if (kScreen.isBright(iX, iY))
				{
					if (iCount == 0)
					{
						iMin = iX;
					}
					iMax = iX;
					++iCount;
				}
			}
		}
		if (iCount >= 2)
		{
			if (kLine.iTop < 0)
			{
				kLine.iTop = iY;
				kLine.iLeft = iMin;
				kLine.iRight = iMax;
				kLine.bIndented = true;
			}
			kLine.iLeft = std::min(kLine.iLeft, iMin);
			kLine.iRight = std::max(kLine.iRight, iMax);
			for (int iX = iLeft + 16; iX < iLeft + 22; ++iX)
			{
				if (kScreen.isBright(iX, iY))
				{
					kLine.bIndented = false;
				}
			}
			iLast = iY;
		}
		else if (kLine.iTop >= 0 && (iY - iLast > 2 || iY >= iBottom - 6))
		{
			if (iLast - kLine.iTop >= 6)
			{
				if (kLine.bIndented)
				{
					s_akWtpPopupLines.push_back(kLine);
				}
				else
				{
					akText.push_back(kLine);
				}
			}
			kLine.iTop = -1;
		}
	}
	s_bWtpPopupButton = wtpFindPopupButton(kScreen, iLeft, iTop, iWidth, iBottom, s_kWtpPopupButton);
	if (s_bWtpPopupButton)
	{
		// (a popup with buttons: only the first lines above them can be choices, the text beside a button describes it)
		size_t iKeep = 0;
		while (iKeep < s_akWtpPopupLines.size() && iKeep < (size_t)WTP_POPUP_MAX_LINES_BUTTON && s_akWtpPopupLines[iKeep].iTop + 12 < s_kWtpPopupButton.top)
		{
			++iKeep;
		}
		s_akWtpPopupLines.resize(iKeep);
		return;
	}
	// (lines at the left border: the headline and the text, but also the choices of a popup without symbols)
	s_akWtpPopupLines.insert(s_akWtpPopupLines.end(), akText.begin(), akText.end());
}

// the cursor goes to the right lower part of the button, so it does not cover its text
static void wtpSetCursorToPopupButton(HWND hWnd)
{
	POINT pt = { s_kWtpPopupButton.right - (s_kWtpPopupButton.right - s_kWtpPopupButton.left) / 4, s_kWtpPopupButton.top + (s_kWtpPopupButton.bottom - s_kWtpPopupButton.top) * 3 / 5 };
	if (ClientToScreen(hWnd, &pt))
	{
		SetCursorPos(pt.x, pt.y);
	}
}

// the cursor goes to the end of the text of a line, so it does not cover the text
static POINT wtpGetPopupLinePoint(int iLine)
{
	const WtpPopupLine& kLine = s_akWtpPopupLines[iLine];
	POINT pt = { std::max(kLine.iLeft + 6, kLine.iRight - 6), kLine.iTop + 7 };
	return pt;
}

static void wtpSetCursorToPopupLine(HWND hWnd, int iLine)
{
	POINT pt = wtpGetPopupLinePoint(iLine);
	s_dwWtpPopupPhase = GetTickCount();
	if (ClientToScreen(hWnd, &pt))
	{
		// (not moved again if it is there already)
		POINT kNow;
		if (!GetCursorPos(&kNow) || abs((int)(kNow.x - pt.x)) > 3 || abs((int)(kNow.y - pt.y)) > 3)
		{
			SetCursorPos(pt.x, pt.y);
		}
		s_kWtpPopupSet = pt;
	}
}

// called in every frame (python, CvMainInterface.update) and by the game loop (CvGame::update)
void wtpPopupCenterTick()
{
	if (!s_bWtpPopupCenter || (s_bWtpPopupDone && s_eWtpPopupPhase == WTP_POPUP_PHASE_WAIT))
	{
		return;
	}
	const DWORD dwNow = GetTickCount();
	if ((int)(dwNow - s_dwWtpPopupNext) < 0)
	{
		return;
	}
	// right after a popup was opened / closed it is looked for in every frame, then for three seconds often, later only seldom and only while a popup is up
	// (one that waited as a symbol)
	const bool bWatch = (s_dwWtpPopupEvent != 0 && dwNow - s_dwWtpPopupEvent < 3000) || s_eWtpPopupPhase != WTP_POPUP_PHASE_WAIT;
	const bool bFast = (s_dwWtpPopupEvent != 0 && dwNow - s_dwWtpPopupEvent < 600) || s_eWtpPopupPhase != WTP_POPUP_PHASE_WAIT;
	s_dwWtpPopupNext = dwNow + (bFast ? WTP_POPUP_LOOK_MS : (bWatch ? 60 : 500));
	if (!bWatch && !gDLL->getInterfaceIFace()->isPopupUp())
	{
		return;
	}
	HWND hWnd = GetForegroundWindow();
	DWORD iProcess = 0;
	RECT kRect;
	if (hWnd == NULL || GetWindowThreadProcessId(hWnd, &iProcess) == 0 || iProcess != GetCurrentProcessId()
		|| !GetClientRect(hWnd, &kRect) || kRect.right < 1024 || kRect.bottom < 600)
	{
		s_eWtpPopupPhase = WTP_POPUP_PHASE_WAIT;
		return;
	}
	if ((GetAsyncKeyState(VK_LBUTTON) & 0x8000) != 0 || (GetAsyncKeyState(VK_RBUTTON) & 0x8000) != 0 || (GetAsyncKeyState(VK_MBUTTON) & 0x8000) != 0)
	{
		if (s_eWtpPopupPhase == WTP_POPUP_PHASE_LINE)
		{
			s_eWtpPopupPhase = WTP_POPUP_PHASE_WAIT; // (the player clicks already: the cursor stays his)
		}
		return; // (the player holds a button: later)
	}

	WtpScreenPart kScreen;
	int iFrom = 0;
	int iTo = 0;

	if (s_eWtpPopupPhase == WTP_POPUP_PHASE_FIND)
	{
		const int iY = s_iWtpPopupTop - 10;
		if (kScreen.capture(hWnd, s_iWtpPopupMiddle - s_iWtpPopupHalfWidth - 30, iY, 2 * s_iWtpPopupHalfWidth + 60, std::min((int)kRect.bottom - iY, 1000)))
		{
			for (int iRow = iY; iRow <= iY + 20; ++iRow)
			{
				if (kScreen.isBorderRow(iRow, iFrom, iTo))
				{
					// (the border has round corners: its straight part begins 6 pixels after the left border of the window)
					s_bWtpPopupDone = true;
					s_iWtpPopupTop = iRow;
					wtpFindPopupLines(kScreen, iFrom - 6, iRow, iTo - iFrom + 14);
					if (s_akWtpPopupLines.empty() && s_bWtpPopupButton)
					{
						wtpSetCursorToPopupButton(hWnd);
						s_eWtpPopupPhase = WTP_POPUP_PHASE_WAIT;
						return;
					}
					if (s_akWtpPopupLines.empty())
					{
						POINT pt = { (iFrom + iTo) / 2, iRow + 85 };
						if (ClientToScreen(hWnd, &pt))
						{
							SetCursorPos(pt.x, pt.y);
						}
						s_eWtpPopupPhase = WTP_POPUP_PHASE_WAIT;
						return;
					}
					s_iWtpPopupLine = 0;
					wtpSetCursorToPopupLine(hWnd, s_iWtpPopupLine);
					s_eWtpPopupPhase = WTP_POPUP_PHASE_LINE;
					return;
				}
			}
		}
		if (dwNow - s_dwWtpPopupPhase >= WTP_POPUP_FIND_MS)
		{
			// it is not there (the drag has failed or the popup is closed): the cursor goes back, and it is looked for at the old place again
			SetCursorPos(s_kWtpPopupCursor.x, s_kWtpPopupCursor.y);
			s_eWtpPopupPhase = WTP_POPUP_PHASE_WAIT;
		}
		return;
	}

	if (s_eWtpPopupPhase == WTP_POPUP_PHASE_LINE)
	{
		POINT kNow;
		if (!GetCursorPos(&kNow) || abs((int)(kNow.x - s_kWtpPopupSet.x)) > 3 || abs((int)(kNow.y - s_kWtpPopupSet.y)) > 3)
		{
			s_eWtpPopupPhase = WTP_POPUP_PHASE_WAIT; // (the player moves the mouse: the cursor is his again)
			return;
		}
		// is the text of the line golden now? (left of the cursor, its picture is golden as well)
		const WtpPopupLine kLine = s_akWtpPopupLines[s_iWtpPopupLine];
		const int iEnd = std::max(kLine.iLeft + 6, kLine.iRight - 6);
		int iGold = 0;
		if (kScreen.capture(hWnd, kLine.iLeft, kLine.iTop, std::max(1, iEnd - kLine.iLeft), 16))
		{
			for (int iY = kScreen.getTop(); iY < kScreen.getBottom(); ++iY)
			{
				for (int iX = kScreen.getLeft(); iX < kScreen.getRight(); ++iX)
				{
					if (kScreen.isColor(iX, iY, 255, 229, 121, 4))
					{
						++iGold;
					}
				}
			}
		}
		if (iGold >= 4)
		{
			// a line that can be clicked. A line above it that begins at the same column is one too (a text with its own color does not turn golden)
			int iFirst = s_iWtpPopupLine;
			for (int i = s_iWtpPopupLine - 1; i >= 0; --i)
			{
				if (s_akWtpPopupLines[i].bIndented && kLine.bIndented && abs(s_akWtpPopupLines[i].iLeft - kLine.iLeft) <= 2)
				{
					iFirst = i;
				}
			}
			if (iFirst != s_iWtpPopupLine)
			{
				wtpSetCursorToPopupLine(hWnd, iFirst);
			}
			s_eWtpPopupPhase = WTP_POPUP_PHASE_WAIT;
			return;
		}
		if (dwNow - s_dwWtpPopupPhase < WTP_POPUP_LINE_MS)
		{
			return; // (the picture may not be drawn yet)
		}
		++s_iWtpPopupLine;
		if (s_iWtpPopupLine >= (int)s_akWtpPopupLines.size() || s_iWtpPopupLine >= WTP_POPUP_MAX_LINES)
		{
			// (no line has turned golden: the first button, without buttons the likely line)
			if (s_bWtpPopupButton)
			{
				wtpSetCursorToPopupButton(hWnd);
			}
			else
			{
				wtpSetCursorToPopupLine(hWnd, 0);
			}
			s_eWtpPopupPhase = WTP_POPUP_PHASE_WAIT;
			return;
		}
		wtpSetCursorToPopupLine(hWnd, s_iWtpPopupLine);
		return;
	}

	// a new popup at the top right: one of two pixels of its border. Only this one row is read from the screen before the drag, and only once: every
	// reading of the screen can take as long as a frame
	int iGrabX = kRect.right - 356;
	const int iPartLeft = std::max(0, (int)kRect.right - 1000);
	const bool bCaptured = kScreen.capture(hWnd, iPartLeft, WTP_POPUP_BORDER_Y, kRect.right - iPartLeft, 1);
	if (!bCaptured || !kScreen.isColor(iGrabX, WTP_POPUP_BORDER_Y, 150, 101, 51, 2))
	{
		iGrabX = kRect.right - 46;
		if (!bCaptured || !kScreen.isColor(iGrabX, WTP_POPUP_BORDER_Y, 150, 101, 51, 2))
		{
			if (s_iWtpPopupTries > 0)
			{
				s_bWtpPopupDone = true; // (it was there and is gone after the drag)
			}
			return;
		}
	}
	if (s_iWtpPopupTries >= WTP_POPUP_MAX_TRIES)
	{
		s_bWtpPopupDone = true;
		return;
	}
	if (!GetCursorPos(&s_kWtpPopupCursor))
	{
		return;
	}
	const int iDY = wtpGetPopupCenterDY(kRect.bottom);
	int iMiddle = kRect.right - WTP_POPUP_MIDDLE_FROM_RIGHT;
	s_iWtpPopupHalfWidth = 200;
	// how wide it is (from the same row)
	if (kScreen.isBorderRow(WTP_POPUP_BORDER_Y, iFrom, iTo))
	{
		iMiddle = (iFrom + iTo) / 2;
		s_iWtpPopupHalfWidth = (iTo - iFrom) / 2 + 7;
	}

	// (every second try takes the row two pixels below)
	const int iDX = kRect.right / 2 - iMiddle;
	POINT kFrom = { iGrabX, WTP_POPUP_BORDER_Y + 2 * (s_iWtpPopupTries % 2) };
	POINT kTo = { kFrom.x + iDX, kFrom.y + iDY };
	if (!ClientToScreen(hWnd, &kFrom) || !ClientToScreen(hWnd, &kTo))
	{
		return;
	}
	const bool bSwapped = (GetSystemMetrics(SM_SWAPBUTTON) != 0);
	INPUT akInput[4];
	wtpFillMouseInput(akInput[0], kFrom, MOUSEEVENTF_MOVE);
	wtpFillMouseInput(akInput[1], kFrom, MOUSEEVENTF_MOVE | (bSwapped ? MOUSEEVENTF_RIGHTDOWN : MOUSEEVENTF_LEFTDOWN));
	wtpFillMouseInput(akInput[2], kTo, MOUSEEVENTF_MOVE);
	wtpFillMouseInput(akInput[3], kTo, MOUSEEVENTF_MOVE | (bSwapped ? MOUSEEVENTF_RIGHTUP : MOUSEEVENTF_LEFTUP));
	++s_iWtpPopupTries;
	if (SendInput(4, akInput, sizeof(INPUT)) == 4)
	{
		s_iWtpPopupTop = WTP_POPUP_BORDER_Y + iDY;
		s_iWtpPopupMiddle = kRect.right / 2;
		// (the cursor stays on the border until the lines are found in the next frame or the one after it, see WTP_POPUP_PHASE_FIND)
		s_dwWtpPopupPhase = dwNow;
		s_eWtpPopupPhase = WTP_POPUP_PHASE_FIND;
	}
}

bool CvDLLButtonPopup::launchButtonPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	CxDesyncMonitor StartAsyncExecution;

	wtpPopupCenterEvent();

	bool bLaunched = false;

	PopupButtonContainerBase* container = PopupButtonContainerBase::getNew(info.getButtonPopupType());
	if (container != NULL)
	{
		bLaunched = container->launchButtonPopup(pPopup, info);
		SAFE_DELETE(container);
		return bLaunched;
	}

	switch (info.getButtonPopupType())
	{
	case BUTTONPOPUP_TEXT:
		bLaunched = launchTextPopup(pPopup, info);
		break;
	case BUTTONPOPUP_CHOOSEPRODUCTION:
		bLaunched = launchProductionPopup(pPopup, info);
		break;
	case BUTTONPOPUP_CHOOSE_YIELD_BUILD:
		bLaunched = launchChooseYieldBuildPopup(pPopup, info);
		break;
	case BUTTONPOPUP_CHOOSE_EDUCATION:
		bLaunched = launchEducationPopup(pPopup, info);
		break;
	case BUTTONPOPUP_RAZECITY:
		bLaunched = launchRazeCityPopup(pPopup, info);
		break;
	case BUTTONPOPUP_ALARM:
		bLaunched = launchAlarmPopup(pPopup, info);
		break;
	case BUTTONPOPUP_DECLAREWARMOVE:
		bLaunched = launchDeclareWarMovePopup(pPopup, info);
		break;
	case BUTTONPOPUP_CONFIRMCOMMAND:
		bLaunched = launchConfirmCommandPopup(pPopup, info);
		break;
	case BUTTONPOPUP_CONFIRMTASK:
		bLaunched = launchConfirmTaskPopup(pPopup, info);
		break;
	case BUTTONPOPUP_LOADUNIT:
		bLaunched = launchLoadUnitPopup(pPopup, info);
		break;
	case BUTTONPOPUP_LOAD_CARGO:
		bLaunched = launchLoadCargoPopup(pPopup, info);
		break;
	case BUTTONPOPUP_LEADUNIT:
		bLaunched = launchLeadUnitPopup(pPopup, info);
		break;
	case BUTTONPOPUP_CONFIRM_MENU:
		bLaunched = launchConfirmMenu(pPopup, info);
		break;
	case BUTTONPOPUP_PYTHON_SCREEN:
		bLaunched = launchPythonScreen(pPopup, info);
		break;
	case BUTTONPOPUP_MOVIE:
		bLaunched = launchMovie(pPopup, info);
		break;
	case BUTTONPOPUP_DEAL_CANCELED:
		bLaunched = launchCancelDeal(pPopup, info);
		break;
	case BUTTONPOPUP_PYTHON:
	case BUTTONPOPUP_FEAT:
		bLaunched = launchPythonPopup(pPopup, info);
		break;
	case BUTTONPOPUP_DETAILS:
		bLaunched = launchDetailsPopup(pPopup, info);
		break;
	case BUTTONPOPUP_ADMIN:
		bLaunched = launchAdminPopup(pPopup, info);
		break;
	case BUTTONPOPUP_ADMIN_PASSWORD:
		bLaunched = launchAdminPasswordPopup(pPopup, info);
		break;
	case BUTTONPOPUP_EXTENDED_GAME:
		bLaunched = launchExtendedGamePopup(pPopup, info);
		break;
	case BUTTONPOPUP_DIPLOMACY:
		bLaunched = launchDiplomacyPopup(pPopup, info);
		break;
	case BUTTONPOPUP_ADDBUDDY:
		bLaunched = launchAddBuddyPopup(pPopup, info);
		break;
	case BUTTONPOPUP_FORCED_DISCONNECT:
		bLaunched = launchForcedDisconnectPopup(pPopup, info);
		break;
	case BUTTONPOPUP_PITBOSS_DISCONNECT:
		bLaunched = launchPitbossDisconnectPopup(pPopup, info);
		break;
	case BUTTONPOPUP_KICKED:
		bLaunched = launchKickedPopup(pPopup, info);
		break;
	case BUTTONPOPUP_EVENT:
		bLaunched = launchEventPopup(pPopup, info);
		break;
	case BUTTONPOPUP_FREE_COLONY:
		bLaunched = launchFreeColonyPopup(pPopup, info);
		break;
	case BUTTONPOPUP_CHOOSE_PROFESSION:
		bLaunched = launchChooseProfessionPopup(pPopup, info);
		if (!bLaunched)
		{
			WtpProfessionBatch::end();
		}
		break;
	case BUTTONPOPUP_PURCHASE_EUROPE_UNIT:
		bLaunched = launchPurchaseEuropeUnitPopup(pPopup, info);
		break;
	/*** TRIANGLETRADE 10/24/08 by DPII ***/
	case BUTTONPOPUP_PURCHASE_AFRICA_UNIT:
		bLaunched = launchPurchaseAfricaUnitPopup(pPopup, info);
		break;
	/*************************************/
	// R&R, ray, Port Royal
	case BUTTONPOPUP_PURCHASE_PORT_ROYAL_UNIT:
		bLaunched = launchPurchasePortRoyalUnitPopup(pPopup, info);
		break;
	// R&R, ray, Port Royal - END
	//R&R mod, vetiarvind, trade groups - start
	case BUTTONPOPUP_SAVE_TRADEGROUP:
		bLaunched = launchSaveTradeGroupPopup(pPopup, info);
		break;
	//R&R mod, vetiarvind, trade groups - end

	case BUTTONPOPUP_FOUNDING_FATHER:
		bLaunched = launchFoundingFatherPopup(pPopup, info);
		break;
	case BUTTONPOPUP_CIVIC_OPTION:
		bLaunched = launchCivicOptionPopup(pPopup, info);
		break;
	case BUTTONPOPUP_TRADE_ROUTES:
		bLaunched = launchTradeRoutesPopup(pPopup, info);
		break;
	case BUTTONPOPUP_YIELD_IMPORT_EXPORT:
		bLaunched = launchYieldImportExportPopup(pPopup, info);
		break;
	// Teacher List - start - Nightinggale
	case BUTTONPOPUP_TEACHER_LIST:
		bLaunched = launchTeacherListPopup(pPopup, info);
		break;
	// Teacher List - end - Nightinggale
	// expert queue - start
	case BUTTONPOPUP_EXPERT_QUEUE_JOB:
		bLaunched = launchExpertQueueJobPopup(pPopup, info);
		break;
	case BUTTONPOPUP_EXPERT_QUEUE_PICK:
		bLaunched = launchExpertQueuePickPopup(pPopup, info);
		break;
	// expert queue - end
	// R&R, Robert Surcouf, Custom House Popup-Screen START
	case BUTTONPOPUP_CUSTOM_HOUSE:
		bLaunched = launchCustomHousePopup(pPopup, info);
		break;
	case BUTTONPOPUP_DOMESTIC_MARKET:
		bLaunched = launchDomesticMarketPopup(pPopup, info);
		break;
	// R&R, Robert Surcouf, Custom House Popup-Screen END
	case BUTTONPOPUP_PROMOTE:
		bLaunched = launchPromotionPopup(pPopup, info);
		break;
	case BUTTONPOPUP_CHOOSE_GOODY:
		bLaunched = launchChooseGoodyPopup(pPopup, info);
		break;
	case BUTTONPOPUP_SELECT_YIELD_AMOUNT:
		bLaunched = launchSelectYieldAmountPopup(pPopup, info);
		break;
	case BUTTONPOPUP_TALK_NATIVES:
		bLaunched = launchTalkNativesPopup(pPopup, info);
		break;
	// PatchMod: Achievements START
	case BUTTONPOPUP_ACHIEVEMENTS:
		bLaunched = launchAchievementPopup(pPopup, info);
		break;
	// PatchMod: Achievements END
	// TAC - Goto Menu - koma13 - START
	case BUTTONPOPUP_GOTO_MENU:
		bLaunched = launchGotoMenuPopup(pPopup, info);
		break;
	case BUTTONPOPUP_TRANSPORT_TO_MENU: // WTP
		bLaunched = launchTransportToMenuPopup(pPopup, info);
		break;
	case BUTTONPOPUP_ASSIGN_JOB_MENU: // WTP
		bLaunched = launchAssignJobMenuPopup(pPopup, info);
		break;
	// TAC - Goto Menu - koma13 - END
	case BUTTONPOPUP_CHOOSE_CITY_PLOT_YIELD:
		bLaunched = launchChooseCityPlotYieldPopup(pPopup, info);
		break;
	case BUTTONPOPUP_DESYNC_LOG_COMPLETE:
		bLaunched = launchDesyncLogCompletePopup(pPopup, info);
		break;
	case BUTTONPOPUP_START_GAME_CHECK_FAILED:
		bLaunched = PopupButtonContainer<BUTTONPOPUP_START_GAME_CHECK_FAILED>::launch(pPopup, info);
		break;
	case BUTTONPOPUP_NETWORK_OOS_MENU:
		bLaunched = PopupButtonContainer<BUTTONPOPUP_NETWORK_OOS_MENU>::launch(pPopup, info);
		break;

	default:
		FAssert(false);
		break;
	}
	return (bLaunched);
}


bool CvDLLButtonPopup::launchTextPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, info.getText());
	gDLL->getInterfaceIFace()->popupLaunch(pPopup, true, POPUPSTATE_IMMEDIATE);
	return (true);
}


// WTP: one turn before a project is finished: the materials that will be missing can be bought
static bool launchBuyMaterialsPopup(CvPopup* pPopup, CvPopupInfo& info)
{
	CvCity* pCity = GET_PLAYER(GC.getGameINLINE().getActivePlayer()).getCity(info.getData1());
	if (pCity == NULL || pCity->isProductionAutomated() || !pCity->isProduction())
	{
		return false;
	}
	const UnitTypes eUnit = pCity->getProductionUnit();
	const BuildingTypes eBuilding = pCity->getProductionBuilding();
	if (eUnit == NO_UNIT && eBuilding == NO_BUILDING)
	{
		return false;
	}
	int aiYields[NUM_YIELD_TYPES];
	pCity->calculateNetYields(aiYields, NULL, NULL, false);
	bool bPossible = false;
	const int iPrice = pCity->getBuyMissingYieldsPrice(eUnit, eBuilding, bPossible, aiYields);
	if (!bPossible || iPrice <= 0 || GET_PLAYER(pCity->getOwnerINLINE()).getGold() < iPrice)
	{
		return false;
	}

	CvWString szRequires;
	for (YieldTypes eYield = FIRST_YIELD; eYield < NUM_YIELD_TYPES; ++eYield)
	{
		if (GC.getYieldInfo(eYield).isCargo())
		{
			const int iNeeded = (eUnit != NO_UNIT) ? pCity->getYieldProductionNeeded(eUnit, eYield) : pCity->getYieldProductionNeeded(eBuilding, eYield);
			const int iDeficit = iNeeded - pCity->getYieldStored(eYield) - pCity->getYieldRushed(eYield) - std::max(0, aiYields[eYield]);
			if (iDeficit > 0)
			{
				if (!szRequires.empty())
				{
					szRequires += L", ";
				}
				szRequires += CvWString::format(L"%d %s", iDeficit, GC.getYieldInfo(eYield).getDescription());
			}
		}
	}
	if (!szRequires.empty())
	{
		szRequires = gDLL->getText("TXT_KEY_POPUP_REQUIRES", szRequires.GetCString());
	}
	const wchar* szProjectKey = (eUnit != NO_UNIT) ? GC.getUnitInfo(eUnit).getTextKeyWide() : GC.getBuildingInfo(eBuilding).getTextKeyWide();
	gDLL->getInterfaceIFace()->popupSetHeaderString(pPopup, gDLL->getText("TXT_KEY_POPUP_BUY_MATERIALS_HEADER", szProjectKey, pCity->getNameKey(), szRequires.GetCString()), DLL_FONT_LEFT_JUSTIFY);

	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_BUY_MISSING_YIELDS", iPrice).c_str(), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CITYSELECTION")->getPath(), 0, WIDGET_GENERAL, -1, -1, true, POPUP_LAYOUT_STRETCH, DLL_FONT_LEFT_JUSTIFY);
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_EXAMINE_CITY").c_str(), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CITYSELECTION")->getPath(), 1, WIDGET_GENERAL, -1, -1, true, POPUP_LAYOUT_STRETCH, DLL_FONT_LEFT_JUSTIFY);
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_NEVER_MIND"), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CANCEL")->getPath(), 2, WIDGET_GENERAL, -1, -1, true, POPUP_LAYOUT_STRETCH, DLL_FONT_LEFT_JUSTIFY);
	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_MINIMIZED, 252);
	return true;
}

static bool launchNativeWaypointPopup(CvPopup* pPopup, CvPopupInfo& info)
{
	CvPlot* pPlot = GC.getMap().plotByIndexINLINE(info.getData1());
	CvPlayer& kPlayer = GET_PLAYER(GC.getGameINLINE().getActivePlayer());
	if (pPlot == NULL || !pPlot->isCity())
	{
		return false;
	}
	CvCity* pNative = pPlot->getPlotCity();
	// (a native settlement with a mission / trading post of the player, or one of his own colonies)
	gDLL->getInterfaceIFace()->popupSetHeaderString(pPopup, gDLL->getText(pNative->getOwnerINLINE() == kPlayer.getID() ? "TXT_KEY_WTP_WAYPOINT_HEADER_CITY" : "TXT_KEY_WTP_WAYPOINT_HEADER", pNative->getNameKey()), DLL_FONT_LEFT_JUSTIFY);

	int iLoop;
	const int iCurrent = kPlayer.getNativeWaypoint(info.getData1());
	for (CvCity* pCity = kPlayer.firstCity(&iLoop); pCity != NULL; pCity = kPlayer.nextCity(&iLoop))
	{
		if (pCity == pNative)
		{
			continue; // (no waypoint to the colony itself)
		}
		CvWString szText = pCity->getName();
		if (pCity->getID() == iCurrent)
		{
			szText += L" *";
		}
		gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, szText.c_str(), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CITYSELECTION")->getPath(), pCity->getID(), WIDGET_GENERAL, -1, -1, true, POPUP_LAYOUT_STRETCH, DLL_FONT_LEFT_JUSTIFY);
	}
	// the own waypoints on the map (from the Python tooltips, the same list as in the window "Select destination"; those at own colonies are left out, the colonies are listed above)
	{
		CvWString szWaypoints;
		CyArgsList argsListWp;
		argsListWp.add(-1); // (no unit: the waypoints of the land units)
		if (gDLL->getPythonIFace()->callFunction(PYScreensModule, "getGotoWaypoints", argsListWp.makeFunctionArgs(), &szWaypoints) && !szWaypoints.empty())
		{
			size_t iPos = 0;
			while (iPos < szWaypoints.length())
			{
				size_t iEnd = szWaypoints.find(L'\n', iPos);
				if (iEnd == CvWString::npos)
				{
					iEnd = szWaypoints.length();
				}
				const CvWString szLine = szWaypoints.substr(iPos, iEnd - iPos);
				iPos = iEnd + 1;
				const size_t iTab1 = szLine.find(L'\t');
				const size_t iTab2 = (iTab1 == CvWString::npos) ? CvWString::npos : szLine.find(L'\t', iTab1 + 1);
				if (iTab2 == CvWString::npos)
				{
					continue;
				}
				const int iWpX = _wtoi(szLine.substr(0, iTab1).c_str());
				const int iWpY = _wtoi(szLine.substr(iTab1 + 1, iTab2 - iTab1 - 1).c_str());
				CvWString szText = szLine.substr(iTab2 + 1);
				if (iCurrent == CvPlayer::WAYPOINT_PLOT_BASE + GC.getMap().plotNumINLINE(iWpX, iWpY))
				{
					szText += L" *";
				}
				// the button number: WP_BUTTON_BASE + x * 1000 + y (the colonies have their id)
				gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, szText.c_str(), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CITYSELECTION")->getPath(), WP_BUTTON_BASE + iWpX * 1000 + iWpY, WIDGET_GENERAL, -1, -1, true, POPUP_LAYOUT_STRETCH, DLL_FONT_LEFT_JUSTIFY);
			}
		}
	}
	if (iCurrent >= 0)
	{
		gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_WTP_WAYPOINT_REMOVE").c_str(), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CANCEL")->getPath(), WTP_NATIVE_WAYPOINT_REMOVE, WIDGET_GENERAL, -1, -1, true, POPUP_LAYOUT_STRETCH, DLL_FONT_LEFT_JUSTIFY);
	}
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_NEVER_MIND"), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CANCEL")->getPath(), -1, WIDGET_GENERAL, -1, -1, true, POPUP_LAYOUT_STRETCH, DLL_FONT_LEFT_JUSTIFY);
	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_IMMEDIATE);
	return true;
}

// WTP: a unit that was created in a colony with a waypoint (the colonist that was born there): does it go there?
static bool launchUnitWaypointPopup(CvPopup* pPopup, CvPopupInfo& info)
{
	CvPlayer& kPlayer = GET_PLAYER(GC.getGameINLINE().getActivePlayer());
	CvUnit* pUnit = kPlayer.getUnit(info.getData1());
	CvPlot* pSource = GC.getMap().plotByIndexINLINE(info.getData3());
	if (pUnit == NULL || pSource == NULL || !pSource->isCity() || pUnit->plot() != pSource || kPlayer.getNativeWaypointPlot(info.getData3()) == NULL)
	{
		return false; // (it moved or the waypoint is gone)
	}
	gDLL->getInterfaceIFace()->popupSetHeaderString(pPopup, gDLL->getText("TXT_KEY_WTP_WAYPOINT_CONFIRM", pUnit->getNameKey(), pSource->getPlotCity()->getNameKey(), kPlayer.getNativeWaypointTargetName(info.getData3()).GetCString()), DLL_FONT_LEFT_JUSTIFY);
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_YES"), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CITYSELECTION")->getPath(), 0, WIDGET_GENERAL, -1, -1, true, POPUP_LAYOUT_STRETCH, DLL_FONT_LEFT_JUSTIFY);
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_NO"), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CANCEL")->getPath(), -1, WIDGET_GENERAL, -1, -1, true, POPUP_LAYOUT_STRETCH, DLL_FONT_LEFT_JUSTIFY);
	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_IMMEDIATE);
	return true;
}

// the sound of the finished project of the production choice (train / construct sound), WTP: also when the window of
// CvProductionChooserScreen.py shows the choice
static void wtpPlayProductionSound(const CvPopupInfo& info)
{
	switch (info.getData2())
	{
	case ORDER_TRAIN:
		//Androrc UnitArtStyles
//		gDLL->getInterfaceIFace()->playGeneralSound(GC.getUnitInfo((UnitTypes)info.getData3()).getArtInfo(0, NO_PROFESSION)->getTrainSound());
		gDLL->getInterfaceIFace()->playGeneralSound(GC.getUnitInfo((UnitTypes)info.getData3()).getUnitArtStylesArtInfo(0, NO_PROFESSION, GC.getCivilizationInfo(GET_PLAYER(GC.getGameINLINE().getActivePlayer()).getCivilizationType()).getUnitArtStyleType())->getTrainSound());
		//Androrc End
		break;

	case ORDER_CONSTRUCT:
		gDLL->getInterfaceIFace()->playGeneralSound(GC.getBuildingInfo((BuildingTypes)info.getData3()).getConstructSound());
		break;

	default:
		break;
	}
}

// WTP: the header of the production choice (the first line is the name of the colony, then what was finished / what cannot go on and
// what it needs); szArt gets the picture of it. Used by the popup and by the window of CvProductionChooserScreen.py (CyCity)
CvWString CvDLLButtonPopup::getProductionHeaderText(const CvCity& kCity, UnitTypes eTrainUnit, BuildingTypes eConstructBuilding, bool bFinish, CvString& szArt)
{
	CvWString szBuffer;

	if (eTrainUnit != NO_UNIT)
	{
		if (bFinish)
		{
			szBuffer = gDLL->getText("TXT_KEY_POPUP_CONSTRUCTED_WORK_ON_NEXT", GC.getUnitInfo(eTrainUnit).getTextKeyWide(), kCity.getNameKey());
		}
		else
		{
			CvWString szRequires;
			for (int iYield = 0; iYield < NUM_YIELD_TYPES; ++iYield)
			{
				if (GC.getYieldInfo((YieldTypes) iYield).isCargo())
				{
					int iYieldNeeded = GET_PLAYER(kCity.getOwnerINLINE()).getYieldProductionNeeded(eTrainUnit, (YieldTypes) iYield);
					if (iYieldNeeded > kCity.getYieldStored((YieldTypes) iYield))
					{
 						if (!szRequires.empty())
						{
							szRequires += L", ";
						}
						szRequires += CvWString::format(L"%d %s", iYieldNeeded, GC.getYieldInfo((YieldTypes) iYield).getDescription());
					}
				}
			}
			if (!szRequires.empty())
			{
				szRequires = gDLL->getText("TXT_KEY_POPUP_REQUIRES", szRequires.GetCString());;
			}

			szBuffer = gDLL->getText("TXT_KEY_POPUP_CANNOT_TRAIN_WORK_NEXT", GC.getUnitInfo(eTrainUnit).getTextKeyWide(), kCity.getNameKey(), szRequires.GetCString());
		}
		szArt = GET_PLAYER(kCity.getOwnerINLINE()).getUnitButton(eTrainUnit);
	}
	else if (eConstructBuilding != NO_BUILDING)
	{
		if (bFinish)
		{
			szBuffer = gDLL->getText("TXT_KEY_POPUP_CONSTRUCTED_WORK_ON_NEXT", GC.getBuildingInfo(eConstructBuilding).getTextKeyWide(), kCity.getNameKey());
		}
		else
		{
			CvWString szRequires;
			for (int iYield = 0; iYield < NUM_YIELD_TYPES; ++iYield)
			{
				if (GC.getYieldInfo((YieldTypes) iYield).isCargo())
				{
					int iYieldNeeded = GET_PLAYER(kCity.getOwnerINLINE()).getYieldProductionNeeded(eConstructBuilding, (YieldTypes) iYield);
					if (iYieldNeeded > kCity.getYieldStored((YieldTypes) iYield))
					{
						if (!szRequires.empty())
						{
							szRequires += L", ";
						}
						szRequires += CvWString::format(L"%d %s", iYieldNeeded, GC.getYieldInfo((YieldTypes) iYield).getDescription());
					}
				}
			}
			if (!szRequires.empty())
			{
				szRequires = gDLL->getText("TXT_KEY_POPUP_REQUIRES", szRequires.GetCString());;
			}

			szBuffer = gDLL->getText("TXT_KEY_POPUP_CANNOT_CONSTRUCT_WORK_NEXT", GC.getBuildingInfo(eConstructBuilding).getTextKeyWide(), kCity.getNameKey(), szRequires.GetCString());
		}
		szArt = GC.getBuildingInfo(eConstructBuilding).getButton();
	}
	else
	{
		szBuffer = gDLL->getText("TXT_KEY_POPUP_WHAT_TO_BUILD", kCity.getNameKey());
		szArt = ARTFILEMGR.getInterfaceArtInfo("INTERFACE_POPUPBUTTON_PRODUCTION")->getPath();
	}

	return szBuffer;
}

// WTP: what the colony could build but lacks the goods for ("cannot build yet: ..."), empty when there is nothing. Used by the popup
// and by the window of CvProductionChooserScreen.py (CyCity)
CvWString CvDLLButtonPopup::getProductionCannotBuildText(const CvCity& kCity)
{
	CvWStringBuffer szExtraBuilds;
	bool bFirst = true;
	for (UnitClassTypes eUnitClass = FIRST_UNITCLASS; eUnitClass < NUM_UNITCLASS_TYPES; ++eUnitClass)
	{
		UnitTypes eLoopUnit = GC.getCivilizationInfo(kCity.getCivilizationType()).getCivilizationUnits(eUnitClass);
		if (eLoopUnit != NO_UNIT)
		{
			if (kCity.canTrain(eLoopUnit, false, true) && !kCity.canTrain(eLoopUnit))
			{
				if (bFirst)
				{
					bFirst = false;
				}
				else
				{
					szExtraBuilds.append(L", ");
				}
				szExtraBuilds.append(GC.getUnitInfo(eLoopUnit).getDescription());

				for (YieldTypes eYield = FIRST_YIELD; eYield < NUM_YIELD_TYPES; ++eYield)
				{
					if (GC.getYieldInfo(eYield).isCargo())
					{
						int iNeeded = kCity.getYieldProductionNeeded(eLoopUnit, eYield) - kCity.getYieldStored(eYield);
						if (iNeeded > 0)
						{
							szExtraBuilds.append(CvWString::format(L" (%d%c)", iNeeded, GC.getYieldInfo(eYield).getChar()));
						}
					}
				}
			}
		}
	}
	for (BuildingClassTypes eBuildingClass = FIRST_BUILDINGCLASS; eBuildingClass < NUM_BUILDINGCLASS_TYPES; ++eBuildingClass)
	{
		BuildingTypes eLoopBuilding = GC.getCivilizationInfo(kCity.getCivilizationType()).getCivilizationBuildings(eBuildingClass);
		if (eLoopBuilding != NO_BUILDING)
		{
			if (kCity.canConstruct(eLoopBuilding, false, true) && !kCity.canConstruct(eLoopBuilding))
			{
				if (bFirst)
				{
					bFirst = false;
				}
				else
				{
					szExtraBuilds.append(L", ");
				}
				szExtraBuilds.append(GC.getBuildingInfo(eLoopBuilding).getDescription());
				for (YieldTypes eYield = FIRST_YIELD; eYield < NUM_YIELD_TYPES; ++eYield)
				{
					if (GC.getYieldInfo(eYield).isCargo())
					{
						int iNeeded = kCity.getYieldProductionNeeded(eLoopBuilding, eYield) - kCity.getYieldStored(eYield);
						if (iNeeded > 0)
						{
							szExtraBuilds.append(CvWString::format(L" (%d%c)", iNeeded, GC.getYieldInfo(eYield).getChar()));
						}
					}
				}
			}
		}
	}

	if (szExtraBuilds.isEmpty())
	{
		return CvWString();
	}
	return gDLL->getText("TXT_KEY_POPUP_CANNOT_BUILD") + szExtraBuilds.getCString();
}

bool CvDLLButtonPopup::launchProductionPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	// WTP: the panel to buy the missing materials one turn before the project is finished
	if (info.getData2() == WTP_BUY_MATERIALS_POPUP)
	{
		return launchBuyMaterialsPopup(pPopup, info);
	}

	if (info.getData2() == WTP_NATIVE_WAYPOINT_POPUP)
	{
		return launchNativeWaypointPopup(pPopup, info);
	}
	if (info.getData2() == WTP_UNIT_WAYPOINT_POPUP)
	{
		return launchUnitWaypointPopup(pPopup, info);
	}
	CvWString szBuffer;
	CvString szArtFilename;

	CvCity* pCity = GET_PLAYER(GC.getGameINLINE().getActivePlayer()).getCity(info.getData1());
	if (NULL == pCity || pCity->isProductionAutomated())
	{
		return (false);
	}

	CyCity* pyCity = new CyCity(pCity);
	CyArgsList argsList;
	argsList.add(gDLL->getPythonIFace()->makePythonObject(pyCity));	// pass in plot class
	long lResult=0;
	gDLL->getPythonIFace()->callFunction(PYGameModule, "skipProductionPopup", argsList.makeFunctionArgs(), &lResult);
	delete pyCity;	// python fxn must not hold on to this pointer
	if (lResult == 1)
	{
		return (false);
	}

	FAssertMsg(pCity->getOwnerINLINE() == GC.getGameINLINE().getActivePlayer(), "City must belong to Active Player");

	UnitTypes eTrainUnit = NO_UNIT;
	BuildingTypes eConstructBuilding = NO_BUILDING;
	switch (info.getData2())
	{
	case (ORDER_TRAIN):
		eTrainUnit = (UnitTypes)info.getData3();
		break;
	case (ORDER_CONSTRUCT):
		eConstructBuilding = (BuildingTypes)info.getData3();
		break;
	default:
		break;
	}
	bool bFinish = info.getOption1();

	// WTP: the choice is shown in an own window (CvProductionChooserScreen.py, the background of our tooltips: the name of the colony with its health,
	// happiness and law stays at the top, only the list scrolls). This popup only when the window does not take it (it returns 0 when the
	// colony can build nothing). Colonies that finish at the same time wait in the queue of the window.
	{
		CyArgsList argsListChooser;
		argsListChooser.add(pCity->getID());
		argsListChooser.add(info.getData2());
		argsListChooser.add(info.getData3());
		argsListChooser.add(bFinish ? 1 : 0);
		long lChooser = 0;
		gDLL->getPythonIFace()->callFunction(PYScreensModule, "showProductionChooser", argsListChooser.makeFunctionArgs(), &lChooser);
		if (lChooser == 1)
		{
			wtpPlayProductionSound(info);
			return false;
		}
	}

	szBuffer = getProductionHeaderText(*pCity, eTrainUnit, eConstructBuilding, bFinish, szArtFilename);

	// WTP: next to the name of the city (the first line of the header) the current health, happiness and law of the city with their
	// icons, coloured like in the city screen (green positive, red negative, yellow zero; happiness and law as the balance with
	// unhappiness and crime, the icon of the side that wins). Only the values the city has stored (no update here: network game)
	{
		CvWString szStats;
		const int iHealth = pCity->getCityHealth();
		const int iHappy = pCity->getCityHappiness() - pCity->getCityUnHappiness();
		const int iLaw = pCity->getCityLaw() - pCity->getCityCrime();
		const int aiValue[3] = { iHealth, iHappy, iLaw };
		const YieldTypes aeIcon[3] = { YIELD_HEALTH, (iHappy < 0) ? YIELD_UNHAPPINESS : YIELD_HAPPINESS, (iLaw < 0) ? YIELD_CRIME : YIELD_LAW };
		for (int i = 0; i < 3; ++i)
		{
			const wchar_t* szColour = (aiValue[i] > 0) ? L"0,255,0" : ((aiValue[i] < 0) ? L"255,0,0" : L"255,255,0");
			// (happiness and law: the number of the winning side, as in the city screen)
			const int iShown = (i > 0) ? abs(aiValue[i]) : aiValue[i];
			szStats += CvWString::format(L"  <color=%s>%d</color>%c", szColour, iShown, GC.getYieldInfo(aeIcon[i]).getChar());
		}
		const CvWString::size_type iLineEnd = szBuffer.find(L'\n');
		if (iLineEnd == CvWString::npos)
		{
			szBuffer += szStats;
		}
		else
		{
			szBuffer.insert(iLineEnd, szStats);
		}
	}
	gDLL->getInterfaceIFace()->popupSetHeaderString(pPopup, szBuffer, DLL_FONT_LEFT_JUSTIFY);

	pyCity = new CyCity(pCity);
	CyArgsList argsList2;
	argsList2.add(gDLL->getPythonIFace()->makePythonObject(pyCity));	// pass in plot class
	lResult=1;
	gDLL->getPythonIFace()->callFunction(PYGameModule, "showExamineCityButton", argsList2.makeFunctionArgs(), &lResult);
	delete pyCity;	// python fxn must not hold on to this pointer
	if (lResult == 1)
	{
		int iExamineCityID = 0;
		iExamineCityID = std::max(iExamineCityID, GC.getNumUnitInfos());
		iExamineCityID = std::max(iExamineCityID, GC.getNumBuildingInfos());

		gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_EXAMINE_CITY").c_str(), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CITYSELECTION")->getPath(), iExamineCityID, WIDGET_GENERAL, -1, -1, true, POPUP_LAYOUT_STRETCH, DLL_FONT_LEFT_JUSTIFY);

		// WTP: buy the missing materials of the project that cannot be continued with gold (the prices of the hurry of the city screen);
		// the project is put back on the order queue and the materials are bought
		if (!bFinish && (eTrainUnit != NO_UNIT || eConstructBuilding != NO_BUILDING))
		{
			bool bBuyPossible = false;
			const int iBuyPrice = pCity->getBuyMissingYieldsPrice(eTrainUnit, eConstructBuilding, bBuyPossible);
			if (bBuyPossible && iBuyPrice > 0 && GET_PLAYER(pCity->getOwnerINLINE()).getGold() >= iBuyPrice)
			{
				gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_BUY_MISSING_YIELDS", iBuyPrice).c_str(), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CITYSELECTION")->getPath(), iExamineCityID + 1, WIDGET_GENERAL, -1, -1, true, POPUP_LAYOUT_STRETCH, DLL_FONT_LEFT_JUSTIFY);
			}
		}
	}

	UnitTypes eProductionUnit = pCity->getProductionUnit();
	BuildingTypes eProductionBuilding = pCity->getProductionBuilding();

	int iNumBuilds = 0;

	pyCity = new CyCity(pCity);
	CyArgsList argsList3;
	argsList3.add(gDLL->getPythonIFace()->makePythonObject(pyCity));	// pass in city class
	lResult=-1;
	gDLL->getPythonIFace()->callFunction(PYGameModule, "getRecommendedUnit", argsList3.makeFunctionArgs(), &lResult);
	eProductionUnit = ((UnitTypes)lResult);
	CyArgsList argsList4; // XXX
	argsList4.add(gDLL->getPythonIFace()->makePythonObject(pyCity));	// pass in city class
	lResult=-1;
	gDLL->getPythonIFace()->callFunction(PYGameModule, "getRecommendedBuilding", argsList4.makeFunctionArgs(), &lResult);
	eProductionBuilding = ((BuildingTypes)lResult);
	delete pyCity;	// python fxn must not hold on to this pointer

	if (eProductionUnit == NO_UNIT)
	{
		eProductionUnit = pCity->AI_bestUnit(true);
	}

	if (eProductionBuilding == NO_BUILDING)
	{
		eProductionBuilding = pCity->AI_bestBuilding(0, 50, true);
	}

	if (eProductionUnit != NO_UNIT)
	{
		if ((eProductionUnit != eTrainUnit) || bFinish)
		{
			int iTurns = pCity->getProductionTurnsLeft(eProductionUnit, 0);
			szBuffer = gDLL->getText("TXT_KEY_POPUP_RECOMMENDED", GC.getUnitInfo(eProductionUnit).getTextKeyWide(), iTurns);
			gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, szBuffer, GET_PLAYER(pCity->getOwnerINLINE()).getUnitButton(eProductionUnit), GC.getUnitInfo(eProductionUnit).getUnitClassType(), WIDGET_TRAIN, GC.getUnitInfo(eProductionUnit).getUnitClassType(), pCity->getID(), true, POPUP_LAYOUT_STRETCH, DLL_FONT_LEFT_JUSTIFY );
			iNumBuilds++;
		}
	}

	if (eProductionBuilding != NO_BUILDING)
	{
		if (eProductionBuilding != eConstructBuilding)
		{
			int iTurns = pCity->getProductionTurnsLeft(eProductionBuilding, 0);
			szBuffer = gDLL->getText("TXT_KEY_POPUP_RECOMMENDED", GC.getBuildingInfo(eProductionBuilding).getTextKeyWide(), iTurns);
			gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, szBuffer, GC.getBuildingInfo(eProductionBuilding).getButton(), GC.getBuildingInfo(eProductionBuilding).getBuildingClassType(), WIDGET_CONSTRUCT, GC.getBuildingInfo(eProductionBuilding).getBuildingClassType(), pCity->getID(), true, POPUP_LAYOUT_STRETCH, DLL_FONT_LEFT_JUSTIFY );
			iNumBuilds++;
		}
	}

	for (UnitClassTypes eUnitClass = FIRST_UNITCLASS; eUnitClass < NUM_UNITCLASS_TYPES; ++eUnitClass)
	{
		UnitTypes eLoopUnit = GC.getCivilizationInfo(pCity->getCivilizationType()).getCivilizationUnits(eUnitClass);

		if (eLoopUnit != NO_UNIT)
		{
			if (eLoopUnit != eProductionUnit)
			{
				if (pCity->canTrain(eLoopUnit))
				{
					if ((eLoopUnit != eTrainUnit) || bFinish)
					{
						int iTurns = pCity->getProductionTurnsLeft(eLoopUnit, 0);
						szBuffer.Format(L"%s (%d)", GC.getUnitInfo(eLoopUnit).getDescription(), iTurns);
						gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, szBuffer, GET_PLAYER(pCity->getOwnerINLINE()).getUnitButton(eLoopUnit), eUnitClass, WIDGET_TRAIN, eUnitClass, pCity->getID(), true, POPUP_LAYOUT_STRETCH, DLL_FONT_LEFT_JUSTIFY );
						iNumBuilds++;
					}
				}
			}
		}
	}
	for (BuildingClassTypes eBuildingClass = FIRST_BUILDINGCLASS; eBuildingClass < NUM_BUILDINGCLASS_TYPES; ++eBuildingClass)
	{
		BuildingTypes eLoopBuilding = GC.getCivilizationInfo(pCity->getCivilizationType()).getCivilizationBuildings(eBuildingClass);

		if (eLoopBuilding != NO_BUILDING)
		{
			if (eLoopBuilding != eProductionBuilding)
			{
				if (pCity->canConstruct(eLoopBuilding))
				{
					if (eLoopBuilding != eConstructBuilding)
					{
						int iTurns = pCity->getProductionTurnsLeft(eLoopBuilding, 0);
						szBuffer.Format(L"%s (%d)", GC.getBuildingInfo(eLoopBuilding).getDescription(), iTurns);
						gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, szBuffer, GC.getBuildingInfo(eLoopBuilding).getButton(), eBuildingClass, WIDGET_CONSTRUCT, eBuildingClass, pCity->getID(), true, POPUP_LAYOUT_STRETCH, DLL_FONT_LEFT_JUSTIFY);
						iNumBuilds++;
					}
				}
			}
		}
	}
	for (int iI = 0; iI < GC.getNumFatherPointInfos(); iI++)
	{
		FatherPointTypes ePointType = (FatherPointTypes) iI;
		if (pCity->canConvince(ePointType))
		{
			gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, GC.getFatherPointInfo(ePointType).getDescription(), GC.getFatherPointInfo(ePointType).getButton(), iI, WIDGET_CONVINCE, iI, pCity->getID(), true, POPUP_LAYOUT_STRETCH, DLL_FONT_LEFT_JUSTIFY);
			iNumBuilds++;
		}
	}

	if (0 == iNumBuilds)
	{
		// city cannot build anything, so don't show popup after all
		return (false);
	}

	const CvWString szCannotBuild = getProductionCannotBuildText(*pCity);
	if (!szCannotBuild.empty())
	{
		gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, szCannotBuild, DLL_FONT_LEFT_JUSTIFY);
	}

	gDLL->getInterfaceIFace()->popupSetPopupType(pPopup, POPUPEVENT_PRODUCTION, szArtFilename);

	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_MINIMIZED, 252);

	wtpPlayProductionSound(info);

	return (true);
}

bool CvDLLButtonPopup::launchChooseYieldBuildPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	CvCity* pCity = GET_PLAYER(GC.getGameINLINE().getActivePlayer()).getCity(info.getData1());
	if (NULL == pCity || pCity->isProductionAutomated())
	{
		return false;
	}
	// Ramstormp, Wtp, Add Examine Settlement option to the 'no longer lacking yields for building production' popup - START
	CyCity* pyCity = new CyCity(pCity);
	CyArgsList argsList;
	argsList.add(gDLL->getPythonIFace()->makePythonObject(pyCity));	// pass in plot class
	long lResult = 0;
	gDLL->getPythonIFace()->callFunction(PYGameModule, "skipProductionPopup", argsList.makeFunctionArgs(), &lResult);
	delete pyCity;	// python fxn must not hold on to this pointer
	if (lResult == 1)
	{
		return (false);
	}
	// Ramstormp - END
	FAssertMsg(pCity->getOwnerINLINE() == GC.getGameINLINE().getActivePlayer(), "City must belong to Active Player");

	YieldTypes eYield = (YieldTypes) info.getData2();
	if (eYield == NO_YIELD)
	{
		return false;
	}

	CvWString szBuffer = gDLL->getText("TXT_KEY_POPUP_CHOOSE_COMLPETED_BUILD", GC.getYieldInfo(eYield).getTextKeyWide(), pCity->getNameKey());
	gDLL->getInterfaceIFace()->popupSetHeaderString(pPopup, szBuffer, DLL_FONT_LEFT_JUSTIFY);

	// Ramstormp, Wtp, Add Examine Settlement option to the no longer lacking yields for building production popup - START
	pyCity = new CyCity(pCity);
	CyArgsList argsList2;
	argsList2.add(gDLL->getPythonIFace()->makePythonObject(pyCity));	// pass in plot class
	lResult = 1;
	gDLL->getPythonIFace()->callFunction(PYGameModule, "showExamineCityButton", argsList2.makeFunctionArgs(), &lResult);
	delete pyCity;	// python fxn must not hold on to this pointer
	if (lResult == 1)
	{
		int iExamineCityID = 0;
		iExamineCityID = std::max(iExamineCityID, GC.getNumUnitInfos());
		iExamineCityID = std::max(iExamineCityID, GC.getNumBuildingInfos());

		gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_EXAMINE_CITY").c_str(), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CITYSELECTION")->getPath(), iExamineCityID, WIDGET_GENERAL, -1, -1, true, POPUP_LAYOUT_STRETCH, DLL_FONT_LEFT_JUSTIFY);
	}
	// Ramstormp - END

	std::vector< std::pair<OrderTypes, int> > aOrders;
	pCity->getOrdersWaitingForYield(aOrders, eYield, true, pCity->getYieldStored(eYield) + pCity->getYieldRushed(eYield));

	if (aOrders.empty())
	{
		return false;
	}

	for (uint i = 0; i < aOrders.size(); ++i)
	{
		if (aOrders[i].first == ORDER_TRAIN)
		{
			UnitTypes eUnit = (UnitTypes) aOrders[i].second;
			gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, GC.getUnitInfo(eUnit).getDescription(), GET_PLAYER(pCity->getOwnerINLINE()).getUnitButton(eUnit), eUnit, WIDGET_GENERAL, -1, -1, true, POPUP_LAYOUT_STRETCH, DLL_FONT_LEFT_JUSTIFY );
		}
		else if (aOrders[i].first == ORDER_CONSTRUCT)
		{
			BuildingTypes eBuilding = (BuildingTypes) aOrders[i].second;
			gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, GC.getBuildingInfo(eBuilding).getDescription(), GC.getBuildingInfo(eBuilding).getButton(), GC.getNumUnitInfos() + eBuilding, WIDGET_GENERAL, -1, -1, true, POPUP_LAYOUT_STRETCH, DLL_FONT_LEFT_JUSTIFY );
		}
	}

	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_WB_CITY_NOTHING"), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CANCEL")->getPath(), -1, WIDGET_GENERAL);

	gDLL->getInterfaceIFace()->popupSetPopupType(pPopup, POPUPEVENT_PRODUCTION, ARTFILEMGR.getInterfaceArtInfo("INTERFACE_POPUPBUTTON_PRODUCTION")->getPath());
	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_MINIMIZED, 252);

	return (true);
}

static ProfessionTypes getProfessionForEducatedUnit(UnitTypes eUnit)
{
	const UnitClassTypes eUnitClass = GC.getUnitInfo(eUnit).getUnitClassType();
	for (ProfessionTypes eProfession = FIRST_PROFESSION; eProfession < NUM_PROFESSION_TYPES; ++eProfession)
	{
		const CvProfessionInfo& kProfession = GC.getProfessionInfo(eProfession);
		if (kProfession.isCitizen() && kProfession.LbD_getExpert() == eUnitClass)
		{
			return eProfession;
		}
	}
	return NO_PROFESSION;
}

static bool isExpertForProfession(const CvUnit* pUnit, ProfessionTypes eProfession)
{
	if (pUnit == NULL || eProfession == NO_PROFESSION)
	{
		return false;
	}
	return GC.getProfessionInfo(eProfession).LbD_getExpert() == pUnit->getUnitClassType();
}

// Jobs a new specialist could usefully take across all towns.
// Empty slots count. So do slots/plots already worked by a non-expert
// (a free colonist in the carpenter shop is still a carpenter opening).
// Shared workplaces (several butcher professions, one meat building):
// only another specialist already working that building fills a slot.
static int countOpenProfessionSlots(const CvPlayer& kPlayer, ProfessionTypes eProfession)
{
	if (eProfession == NO_PROFESSION)
	{
		return -1;
	}

	const CvProfessionInfo& kProfession = GC.getProfessionInfo(eProfession);
	if (!kProfession.isCitizen())
	{
		return -1;
	}

	int iOpen = 0;
	int iLoop;
	for (CvCity* pLoopCity = kPlayer.firstCity(&iLoop); pLoopCity != NULL; pLoopCity = kPlayer.nextCity(&iLoop))
	{
		if (kProfession.isWorkPlot())
		{
			const YieldTypes eYield = (YieldTypes) kProfession.getYieldsProduced(0);

			FOREACH(CityPlot)
			{
				if (eLoopCityPlot == CITY_HOME_PLOT)
				{
					continue;
				}

				CvPlot* pLoopPlot = pLoopCity->getCityIndexPlot(eLoopCityPlot);
				if (pLoopPlot == NULL || !pLoopCity->canWork(pLoopPlot))
				{
					continue;
				}

				if (pLoopPlot->isWater() != kProfession.isWater())
				{
					continue;
				}

				if (eYield != NO_YIELD && pLoopPlot->calculateYield(eYield, false) <= 0)
				{
					continue;
				}

				CvUnit* pWorker = pLoopCity->getUnitWorkingPlot(eLoopCityPlot);
				if (pWorker == NULL || !isExpertForProfession(pWorker, eProfession))
				{
					++iOpen;
				}
			}
		}
		else
		{
			int iSlots = pLoopCity->getNumProfessionBuildingSlots(eProfession);
			const int iSpecialBuilding = kProfession.getSpecialBuilding();
			if (iSpecialBuilding != NO_SPECIALBUILDING)
			{
				for (int i = 0; i < pLoopCity->getPopulation(); ++i)
				{
					CvUnit* pCitizen = pLoopCity->getPopulationUnitByIndex(i);
					if (pCitizen == NULL || pCitizen->getProfession() == NO_PROFESSION)
					{
						continue;
					}

					const CvProfessionInfo& kCitizenProfession = GC.getProfessionInfo(pCitizen->getProfession());
					if (kCitizenProfession.getSpecialBuilding() != iSpecialBuilding)
					{
						continue;
					}

					if (isExpertForProfession(pCitizen, pCitizen->getProfession()))
					{
						--iSlots;
					}
				}
			}

			if (iSlots > 0)
			{
				iOpen += iSlots;
			}
		}
	}

	return iOpen;
}

namespace WtpProfessionBatch
{
	// the profession Colonist (the plain colonist that has no specialty)
	static bool wtpIsColonistProfession(ProfessionTypes eProfession)
	{
		return eProfession != NO_PROFESSION && strcmp(GC.getProfessionInfo(eProfession).getType(), "PROFESSION_COLONIST") == 0;
	}

	// the units that are still to be asked for
	static std::vector<int> s_aRemaining;
	// the units that were handled or are asked for just now: their own (queued) Change profession commands of the same click must not open popups
	// (kept only for a few seconds, then a new click on the button works for them again)
	static std::vector<int> s_aGuard;
	static clock_t s_iGuardTime = 0;
	static const clock_t GUARD_TICKS = 5 * CLOCKS_PER_SEC;

	void begin(const std::vector<int>& aOtherUnits)
	{
		s_aRemaining = aOtherUnits;
		s_aGuard.clear();
		s_iGuardTime = clock();
	}

	bool isWaiting(int iUnitId)
	{
		if (std::find(s_aRemaining.begin(), s_aRemaining.end(), iUnitId) != s_aRemaining.end())
		{
			return true;
		}
		return (clock() - s_iGuardTime < GUARD_TICKS) && std::find(s_aGuard.begin(), s_aGuard.end(), iUnitId) != s_aGuard.end();
	}

	void end()
	{
		s_aRemaining.clear();
		s_aGuard.clear();
	}

	void apply(int iCityId, int iPopupUnitId, ProfessionTypes eProfession, int iFlag, bool bShift)
	{
		const PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
		std::vector<int> aRest;
		aRest.swap(s_aRemaining);
		CvCity* const pCity = (ePlayer != NO_PLAYER) ? GET_PLAYER(ePlayer).getCity(iCityId) : NULL;
		bool bAllOfKind = false;
		if (bShift && aRest.empty() && pCity != NULL)
		{
			bAllOfKind = true;
			// only the unit of the popup was selected: with the shift key all units of the plot of the same kind follow it. Only colonists count (the profession
			// Colonist, "Colonist (Free Colonist)"), and the unit type in the brackets (Free Colonist, Converted Native, ...) must be the same
			const CvUnit* const pPopupUnit = GET_PLAYER(ePlayer).getUnit(iPopupUnitId);
			CvPlot* const pPlot = pCity->plot();
			if (pPopupUnit != NULL && pPopupUnit->plot() == pPlot && wtpIsColonistProfession(pPopupUnit->getProfession()))
			{
				CLLNode<IDInfo>* pNode = pPlot->headUnitNode();
				while (pNode != NULL)
				{
					const CvUnit* const pLoop = ::getUnit(pNode->m_data);
					pNode = pPlot->nextUnitNode(pNode);
					if (pLoop != NULL && pLoop->getID() != iPopupUnitId && pLoop->getOwnerINLINE() == ePlayer && pLoop->getUnitType() == pPopupUnit->getUnitType()
						&& wtpIsColonistProfession(pLoop->getProfession()))
					{
						aRest.push_back(pLoop->getID());
					}
				}
			}
		}
		if (pCity == NULL || aRest.empty() || eProfession == NO_PROFESSION)
		{
			return;
		}
		const CvProfessionInfo& kProfession = GC.getProfessionInfo(eProfession);
		// the free places of the colony for the profession (the commands of this group are not executed yet, so they are counted here)
		const bool bLimited = kProfession.isCitizen();
		int iFreePlots = 0;
		int iFreeBuilding = 0;
		if (bLimited)
		{
			if (kProfession.isWorkPlot())
			{
				iFreePlots = pCity->getNumAvailableWorkPlots();
			}
			else
			{
				for (BuildingTypes eBuilding = FIRST_BUILDING; eBuilding < NUM_BUILDING_TYPES; ++eBuilding)
				{
					if (GC.getBuildingInfo(eBuilding).getSpecialBuildingType() == kProfession.getSpecialBuilding() && pCity->isHasBuilding(eBuilding))
					{
						iFreeBuilding += GC.getBuildingInfo(eBuilding).getMaxWorkers();
					}
				}
				for (int i = 0; i < pCity->getPopulation(); ++i)
				{
					const CvUnit* const pWorker = pCity->getPopulationUnitByIndex(i);
					if (pWorker != NULL && pWorker->getProfession() != NO_PROFESSION && GC.getProfessionInfo(pWorker->getProfession()).getSpecialBuilding() == kProfession.getSpecialBuilding())
					{
						--iFreeBuilding;
					}
				}
			}
		}
		// the unit of the popup takes its place first, the others follow in the order of the selection
		std::vector<int> aOrder;
		aOrder.push_back(iPopupUnitId);
		aOrder.insert(aOrder.end(), aRest.begin(), aRest.end());
		s_aGuard.insert(s_aGuard.end(), aOrder.begin(), aOrder.end());
		s_iGuardTime = clock();
		std::vector<int> aLeft;
		for (size_t i = 0; i < aOrder.size(); ++i)
		{
			CvUnit* const pUnit = GET_PLAYER(ePlayer).getUnit(aOrder[i]);
			if (pUnit == NULL || pUnit->getProfession() == NO_PROFESSION || pUnit->plot() != pCity->plot())
			{
				continue;
			}
			bool bTakesPlace = true;
			if (bLimited)
			{
				if (kProfession.isWorkPlot())
				{
					if (!pCity->isUnitWorkingAnyPlot(pUnit))
					{
						bTakesPlace = (iFreePlots > 0);
						if (bTakesPlace)
						{
							--iFreePlots;
						}
					}
				}
				else if (pUnit->getProfession() == NO_PROFESSION || GC.getProfessionInfo(pUnit->getProfession()).getSpecialBuilding() != kProfession.getSpecialBuilding())
				{
					bTakesPlace = (iFreeBuilding > 0);
					if (bTakesPlace)
					{
						--iFreeBuilding;
					}
				}
			}
			if (i == 0)
			{
				continue; // (the command for the unit of the popup is sent by the caller)
			}
			if (pUnit->getProfession() == eProfession)
			{
				continue; // (already has it)
			}
			if (bTakesPlace && pUnit->canHaveProfession(eProfession, true, pCity->plot()))
			{
				gDLL->sendDoCommand(pUnit->getID(), COMMAND_PROFESSION, eProfession, -1, false);
			}
			else
			{
				aLeft.push_back(pUnit->getID());
			}
		}
		if (!aLeft.empty() && !bAllOfKind)
		{
			// the profession is full (or not possible for them): the popup asks again for the rest (not for the units that the shift key took along: they just stay)
			const int iNext = aLeft[0];
			aLeft.erase(aLeft.begin());
			s_aRemaining = aLeft;
			CvPopupInfo* const pInfo = new CvPopupInfo(BUTTONPOPUP_CHOOSE_PROFESSION, iCityId, iNext, iFlag);
			gDLL->getInterfaceIFace()->addPopup(pInfo, ePlayer, true, true);
		}
	}
}

namespace WtpDeferredEducation
{
	static std::vector<std::pair<int, int> >& pending()
	{
		static std::vector<std::pair<int, int> > aPending;
		return aPending;
	}
	void add(int iCityId, int iUnitId)
	{
		const std::pair<int, int> kEntry(iCityId, iUnitId);
		if (std::find(pending().begin(), pending().end(), kEntry) == pending().end())
		{
			pending().push_back(kEntry);
		}
	}
	bool relaunch()
	{
		// the popups opened by the last call are still open: the turn waits for them
		static bool s_bWaiting = false;
		if (s_bWaiting)
		{
			if (gDLL->getInterfaceIFace()->isPopupUp() || gDLL->getInterfaceIFace()->isPopupQueued())
			{
				return true;
			}
			s_bWaiting = false;
		}
		if (pending().empty())
		{
			return false;
		}
		const PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
		CvPlayer& kPlayer = GET_PLAYER(ePlayer);
		std::vector<std::pair<int, int> > aEntries;
		aEntries.swap(pending());
		bool bLaunched = false;
		for (size_t i = 0; i < aEntries.size(); ++i)
		{
			CvCity* pCity = kPlayer.getCity(aEntries[i].first);
			CvUnit* pUnit = (pCity != NULL) ? pCity->getPopulationUnitById(aEntries[i].second) : NULL;
			// the student must still wait for its specialty
			if (pUnit != NULL && kPlayer.getPopulationUnitCity(pUnit->getID()) == pCity && pUnit->getYieldStored() >= pCity->educationThreshold())
			{
				CvPopupInfo* pInfo = new CvPopupInfo(BUTTONPOPUP_CHOOSE_EDUCATION, aEntries[i].first, aEntries[i].second);
				gDLL->getInterfaceIFace()->addPopup(pInfo, ePlayer, false, true);
				bLaunched = true;
			}
		}
		s_bWaiting = bLaunched;
		return bLaunched;
	}
}

namespace WtpBuyMaterialsPanel
{
	bool relaunch()
	{
		static bool s_bWaiting = false;
		static int s_iTurn = -1;
		static std::vector<int> s_aiAsked; // the cities that were asked in this turn
		if (s_bWaiting)
		{
			if (gDLL->getInterfaceIFace()->isPopupUp() || gDLL->getInterfaceIFace()->isPopupQueued())
			{
				return true;
			}
			s_bWaiting = false;
		}
		if (s_iTurn != GC.getGameINLINE().getGameTurn())
		{
			s_iTurn = GC.getGameINLINE().getGameTurn();
			s_aiAsked.clear();
		}
		const PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
		CvPlayer& kPlayer = GET_PLAYER(ePlayer);
		bool bLaunched = false;
		int iLoop;
		for (CvCity* pCity = kPlayer.firstCity(&iLoop); pCity != NULL; pCity = kPlayer.nextCity(&iLoop))
		{
			if (std::find(s_aiAsked.begin(), s_aiAsked.end(), pCity->getID()) != s_aiAsked.end())
			{
				continue;
			}
			if (pCity->isBuyMaterialsPanelWanted())
			{
				s_aiAsked.push_back(pCity->getID());
				CvPopupInfo* pInfo = new CvPopupInfo(BUTTONPOPUP_CHOOSEPRODUCTION, pCity->getID(), WTP_BUY_MATERIALS_POPUP);
				gDLL->getInterfaceIFace()->addPopup(pInfo, ePlayer, false, true);
				bLaunched = true;
			}
		}
		s_bWaiting = bLaunched;
		return bLaunched;
	}
}

// the one exception of the alphabetical order: the Veteran Infantry is always the first entry (if it is in the list)
static bool wtpIsVeteranInfantry(UnitTypes eUnit)
{
	return eUnit != NO_UNIT && strcmp(GC.getUnitInfo(eUnit).getType(), "UNIT_VETERAN_INFANTRY") == 0;
}

static bool wtpEducationEntryLess(const WtpEducationEntry& kA, const WtpEducationEntry& kB)
{
	const bool bVeteranA = wtpIsVeteranInfantry(kA.eUnit);
	const bool bVeteranB = wtpIsVeteranInfantry(kB.eUnit);
	if (bVeteranA != bVeteranB)
	{
		return bVeteranA; // the Veteran Infantry before everything, also before a student
	}
	if (kA.bStudent != kB.bStudent)
	{
		return kA.bStudent; // a student first
	}
	return _wcsicoll(kA.szName.GetCString(), kB.szName.GetCString()) < 0;
}

void wtpSortEducationEntries(std::vector<WtpEducationEntry>& aEntries)
{
	std::stable_sort(aEntries.begin(), aEntries.end(), wtpEducationEntryLess);
}

bool CvDLLButtonPopup::launchEducationPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	CvPlayer& kPlayer = GET_PLAYER(GC.getGameINLINE().getActivePlayer());
	CvCity* pCity = kPlayer.getCity(info.getData1());
	if (NULL == pCity)
	{
		return false;
	}
	FAssertMsg(pCity->getOwnerINLINE() == GC.getGameINLINE().getActivePlayer(), "City must belong to Active Player");

	CvUnit* pUnit = pCity->getPopulationUnitById(info.getData2());
	if (pUnit == NULL)
	{
		return false;
	}
	// WTP: this student got its specialty with the shift key at another popup (its task is not executed yet): no question
	if (s_aEducatedByShift.erase(std::make_pair(info.getData1(), info.getData2())) > 0)
	{
		return false;
	}

	CvWString szText = gDLL->getText("TXT_KEY_CHOOSE_SPECIALTY", pUnit->getNameOrProfessionKey(), pCity->getNameKey());

	// expert queue: explain why the queued experts couldn't be trained here (only the entries for schools: those bought in Europe
	// are no business of a school)
	int iSchoolEntries = 0;
	for (int i = 0; i < kPlayer.getExpertQueueSize(); ++i)
	{
		if (!kPlayer.isExpertQueueEuropeEntry(i))
		{
			++iSchoolEntries;
		}
	}
	const bool bExpertQueue = iSchoolEntries > 0;
	if (bExpertQueue)
	{
		szText += NEWLINE;
		szText += gDLL->getText("TXT_KEY_EXPERT_QUEUE_POPUP_NONE_FITS");
		const int iMaxLines = 6;
		int iShown = 0;
		for (int i = 0; i < kPlayer.getExpertQueueSize() && iShown < iMaxLines; ++i)
		{
			if (kPlayer.isExpertQueueEuropeEntry(i))
			{
				continue;
			}
			++iShown;
			const CvPlayer::ExpertQueueEntry& kEntry = kPlayer.getExpertQueueEntry(i);
			const CvCity* pTarget = (kEntry.iCityID != -1) ? kPlayer.getCity(kEntry.iCityID) : NULL;
			CvWString szReason;
			switch (pCity->getExpertQueueSkipReason(kEntry.eUnit, kEntry.iCityID, NULL, false, kEntry.iSchoolCity))
			{
			case CvCity::EXPERT_QUEUE_OTHER_SCHOOL: szReason = gDLL->getText("TXT_KEY_EXPERT_QUEUE_REASON_SCHOOL"); break;
			case CvCity::EXPERT_QUEUE_CANNOT_TEACH: szReason = gDLL->getText("TXT_KEY_EXPERT_QUEUE_REASON_CANNOT_TEACH"); break;
			case CvCity::EXPERT_QUEUE_LEVEL_BLOCKED: szReason = gDLL->getText("TXT_KEY_EXPERT_QUEUE_REASON_LEVEL"); break;
			case CvCity::EXPERT_QUEUE_TOO_FAR: szReason = gDLL->getText("TXT_KEY_EXPERT_QUEUE_REASON_TOO_FAR"); break;
			case CvCity::EXPERT_QUEUE_NO_GOLD: szReason = gDLL->getText("TXT_KEY_EXPERT_QUEUE_REASON_GOLD", pCity->getSpecialistTuition(kEntry.eUnit)); break;
			default: szReason = gDLL->getText("TXT_KEY_EXPERT_QUEUE_REASON_OTHER"); break;
			}
			szText += NEWLINE;
			if (pTarget != NULL)
			{
				szText += gDLL->getText("TXT_KEY_EXPERT_QUEUE_POPUP_ENTRY_CITY", GC.getUnitInfo(kEntry.eUnit).getTextKeyWide(), pTarget->getNameKey(), szReason.GetCString());
			}
			else
			{
				szText += gDLL->getText("TXT_KEY_EXPERT_QUEUE_POPUP_ENTRY", GC.getUnitInfo(kEntry.eUnit).getTextKeyWide(), szReason.GetCString());
			}
		}
		if (iSchoolEntries > iMaxLines)
		{
			szText += NEWLINE;
			szText += gDLL->getText("TXT_KEY_EXPERT_QUEUE_POPUP_MORE", iSchoolEntries - iMaxLines);
		}
	}
	gDLL->getInterfaceIFace()->popupSetHeaderString(pPopup, szText, DLL_FONT_LEFT_JUSTIFY);

	int iNumUnits = 0;
	UnitTypes eLastUnit = NO_UNIT;
	// WTP: alphabetical, the Veteran Infantry first of all, then a student (see wtpEducationEntryLess)
	std::vector<WtpEducationEntry> aSortedUnits;
	for (UnitTypes eUnitType = FIRST_UNIT; eUnitType < NUM_UNIT_TYPES; ++eUnitType)
	{
		CvUnitInfo& kUnit = GC.getUnitInfo(eUnitType);
		const int iPrice = pCity->getSpecialistTuition(eUnitType);
		if (iPrice >= 0 && iPrice <= kPlayer.getGold())
		{
			WtpEducationEntry kEntry;
			kEntry.szName = kUnit.getDescription();
			kEntry.eUnit = eUnitType;
			// a student is a profession (a colony with a free place in a school): a unit that becomes a student is listed first
			kEntry.bStudent = (strstr(kUnit.getType(), "STUDENT") != NULL);
			const ProfessionTypes eEducatedProfession = getProfessionForEducatedUnit(eUnitType);
			if (eEducatedProfession != NO_PROFESSION)
			{
				const CvProfessionInfo& kEducatedProfession = GC.getProfessionInfo(eEducatedProfession);
				for (int iYield = 0; iYield < kEducatedProfession.getNumYieldsProduced(); ++iYield)
				{
					if (kEducatedProfession.getYieldsProduced(iYield) == YIELD_EDUCATION)
					{
						kEntry.bStudent = true;
					}
				}
			}
			aSortedUnits.push_back(kEntry);
		}
	}
	wtpSortEducationEntries(aSortedUnits);
	// WTP (user 2026-12-22): the buttons that are no specialty (the expert queue, examine the settlement, ask again at the end of the turn) are at the beginning of the list,
	// not behind the many specialties (the popup is only launched below when there is something to choose from)
	if (bExpertQueue)
	{
		gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_EXPERT_QUEUE_POPUP_PICK"), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_TEACHER_LIST")->getPath(), GC.getNumUnitInfos() + 2, WIDGET_GENERAL, -1, -1);
	}
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_EXAMINE_CITY"), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CITYSELECTION")->getPath(), GC.getNumUnitInfos(), WIDGET_GENERAL, -1, -1);
	// WTP: the popup is closed and opens again when the turn is about to end (CvGame::updateTestEndTurn)
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_WTP_EDUCATION_ASK_LATER"), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CITYSELECTION")->getPath(), GC.getNumUnitInfos() + 1, WIDGET_GENERAL, -1, -1);
	for (size_t iSorted = 0; iSorted < aSortedUnits.size(); ++iSorted)
	{
		const UnitTypes eUnitType = aSortedUnits[iSorted].eUnit;
		CvUnitInfo& kUnit = GC.getUnitInfo(eUnitType);
		const int iPrice = pCity->getSpecialistTuition(eUnitType);
		{
			szText.Format(L"%s", kUnit.getDescription());
			const int iOpenSlots = countOpenProfessionSlots(kPlayer, getProfessionForEducatedUnit(eUnitType));
			if (iOpenSlots >= 0)
			{
				szText += CvWString::format(L" (%d)", iOpenSlots);
			}
			if (iPrice > 0)
			{
				szText += CvWString::format(L" (%d%c)", iPrice, GC.getSymbolID(GOLD_CHAR));
			}
			gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, szText, kUnit.getButton(), eUnitType, WIDGET_PEDIA_JUMP_TO_UNIT, eUnitType, 1, true, POPUP_LAYOUT_STRETCH, DLL_FONT_LEFT_JUSTIFY);
			++iNumUnits;
			eLastUnit = eUnitType;
		}
	}

	// expert queue: with queued experts waiting, always ask (the player may prefer to wait: the button "Ask again at the end of the turn" below)
	if (iNumUnits == 0 || (iNumUnits == 1 && !bExpertQueue))
	{
		if (iNumUnits == 1)
		{
			gDLL->sendDoTask(info.getData1(), TASK_EDUCATE, info.getData2(), eLastUnit, false, false, false, false);
		}
		return false;
	}

	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_MINIMIZED, 252);

	return true;
}

bool CvDLLButtonPopup::launchRazeCityPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	CvPlayer& player = GET_PLAYER(GC.getGameINLINE().getActivePlayer());

	CvCity* pNewCity = player.getCity(info.getData1());
	if (NULL == pNewCity)
	{
		FAssert(false);
		return (false);
	}

	if (0 != GC.getDefineINT("PLAYER_ALWAYS_RAZES_CITIES"))
	{
		player.raze(pNewCity);
		return false;
	}

	PlayerTypes eHighestCulturePlayer = (PlayerTypes)info.getData2();

	int iCaptureGold = info.getData3();
	bool bRaze = player.canRaze(pNewCity);
	bool bGift = ((eHighestCulturePlayer != NO_PLAYER)
		&& (eHighestCulturePlayer != player.getID())
		&& ((player.getTeam() == GET_PLAYER(eHighestCulturePlayer).getTeam()) || GET_TEAM(player.getTeam()).isOpenBorders(GET_PLAYER(eHighestCulturePlayer).getTeam())));

	CvWString szBuffer;
	if (iCaptureGold > 0)
	{
		szBuffer = gDLL->getText("TXT_KEY_POPUP_GOLD_CITY_CAPTURE", iCaptureGold, pNewCity->getNameKey());
	}
	else
	{
		szBuffer = gDLL->getText("TXT_KEY_POPUP_CITY_CAPTURE_KEEP", pNewCity->getNameKey());
	}
	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, szBuffer);
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_KEEP_CAPTURED_CITY").c_str(), NULL, 0, WIDGET_GENERAL);

	if (bRaze)
	{
		gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_RAZE_CAPTURED_CITY").c_str(), NULL, 1, WIDGET_GENERAL);
	}
	if (bGift)
	{
		szBuffer = gDLL->getText("TXT_KEY_POPUP_RETURN_ALLIED_CITY", GET_PLAYER(eHighestCulturePlayer).getCivilizationDescriptionKey());
		gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, szBuffer, NULL, 2, WIDGET_GENERAL, 2, eHighestCulturePlayer);
	}
	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_IMMEDIATE);

	gDLL->getInterfaceIFace()->playGeneralSound("AS2D_CITYCAPTURE");

	return (true);
}

bool CvDLLButtonPopup::launchAlarmPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	gDLL->getInterfaceIFace()->playGeneralSound("AS2D_ALARM");

	gDLL->getInterfaceIFace()->popupSetHeaderString(pPopup, gDLL->getText("TXT_KEY_POPUP_ALARM_TITLE").c_str());
	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, info.getText());
	gDLL->getInterfaceIFace()->popupLaunch(pPopup, true, POPUPSTATE_IMMEDIATE);

	return (true);
}


bool CvDLLButtonPopup::launchDeclareWarMovePopup(CvPopup* pPopup, CvPopupInfo &info)
{
	TeamTypes eRivalTeam = (TeamTypes)info.getData1();
	Coordinates coord(info.getData2(), info.getData3());

	FAssert(eRivalTeam != NO_TEAM);

	CvPlot* pPlot = coord.plot();
	bool bOpenBorders = info.getOption2();

	CvWString szBuffer;
	if ((pPlot != NULL) && pPlot->isOwned() && !bOpenBorders)
	{
		szBuffer = gDLL->getText("TXT_KEY_POPUP_ENTER_LANDS_WAR", GET_PLAYER(pPlot->getOwnerINLINE()).getCivilizationAdjective());

		if (GET_TEAM(GC.getGameINLINE().getActiveTeam()).isOpenBordersTrading())
		{
			szBuffer += gDLL->getText("TXT_KEY_POPUP_ENTER_WITH_OPEN_BORDERS");
		}
	}
	else
	{
		szBuffer = gDLL->getText("TXT_KEY_POPUP_DOES_THIS_MEAN_WAR", GET_TEAM(eRivalTeam).getName().GetCString());
	}
	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, szBuffer);
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_DECLARE_WAR_YES").c_str(), NULL, 0);
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_DECLARE_WAR_NO").c_str());
	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_IMMEDIATE);

	return (true);
}


bool CvDLLButtonPopup::launchConfirmCommandPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	int iAction = info.getData1();
	CvWString szBuffer;

	const CommandTypes eCommand = GC.getActionInfo(iAction).getCommandType();

	// WTP, Slave Emancipation - START
	if (eCommand == COMMAND_GRANT_FREEDOM)
	{
		CvUnit* pUnit = gDLL->getInterfaceIFace()->getHeadSelectedUnit();

		if (pUnit == NULL || !pUnit->canGrantFreedom())
		{
			return false;
		}

		const UnitClassTypes eUnitClass =
			pUnit->getUnitInfo().getUnitClassType();

		const UnitClassTypes eIndenturedServantClass =
			(UnitClassTypes)GC.getInfoTypeForString("UNITCLASS_INDENTURED_SERVANT");

		if (eUnitClass == UNITCLASS_PRISONER_OF_WAR)
		{
			szBuffer =
				gDLL->getText("TXT_KEY_GRANT_FREEDOM_POW_CONFIRM");
		}
		else if (eUnitClass == eIndenturedServantClass)
		{
			const CvPlayer& kOwner =
				GET_PLAYER(pUnit->getOwnerINLINE());

			const UnitClassTypes eColonistClass =
				(UnitClassTypes)GC.getInfoTypeForString("UNITCLASS_COLONIST");

			const UnitTypes eIndenturedServant =
				kOwner.getUnitType(eIndenturedServantClass);

			const UnitTypes eColonist =
				kOwner.getUnitType(eColonistClass);

			if (eIndenturedServant == NO_UNIT || eColonist == NO_UNIT)
			{
				return false;
			}

			const int iColonistPrice =
				kOwner.getEuropeUnitBuyPrice(eColonist);

			const int iIndenturedServantPrice =
				kOwner.getEuropeUnitBuyPrice(eIndenturedServant);

			const int iReleasePrice =
				std::max(
					0,
					iColonistPrice - iIndenturedServantPrice
				);

			szBuffer =
				gDLL->getText(
					"TXT_KEY_GRANT_FREEDOM_INDENTURED_CONFIRM",
					iReleasePrice
				);
		}
		else
		{
			// African Slave / Native Slave
			szBuffer =
				gDLL->getText("TXT_KEY_GRANT_FREEDOM_CONFIRM");
		}
	}
	// WTP, Slave Emancipation - END

	// WTP, Slave Sale - START
	else if (eCommand == COMMAND_SELL_SLAVE)
	{
		CvUnit* pUnit = gDLL->getInterfaceIFace()->getHeadSelectedUnit();

		if (pUnit != NULL && pUnit->canSellSlave())
		{
			szBuffer = gDLL->getText(
				"TXT_KEY_SELL_SLAVE_CONFIRM",
				pUnit->getSlaveSellPrice()
			);
		}
		else
		{
			return false;
		}
	}
	// WTP, Slave Sale - END

	else
	{
		szBuffer = gDLL->getText(
			"TXT_KEY_POPUP_ARE_YOU_SURE_ACTION",
			GC.getActionInfo(iAction).getTextKeyWide()
		);
	}

	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, szBuffer);
	gDLL->getInterfaceIFace()->popupAddGenericButton(
		pPopup,
		gDLL->getText("TXT_KEY_POPUP_YES").c_str(),
		NULL,
		0
	);
	gDLL->getInterfaceIFace()->popupAddGenericButton(
		pPopup,
		gDLL->getText("TXT_KEY_POPUP_NO").c_str()
	);
	gDLL->getInterfaceIFace()->popupLaunch(
		pPopup,
		false,
		POPUPSTATE_IMMEDIATE
	);

	return true;
}

bool CvDLLButtonPopup::launchConfirmTaskPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	CvWString szBuffer;

	// WTP, Slave Emancipation - START
	if ((TaskTypes)info.getData3() == TASK_GRANT_FREEDOM)
	{
		szBuffer = info.getText();
	}
	else
	{
		szBuffer = gDLL->getText("TXT_KEY_POPUP_ARE_YOU_SURE_ACTION", info.getText().GetCString());
	}
	// WTP, Slave Emancipation - END

	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, szBuffer);
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_YES").c_str(), NULL, 0);
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_NO").c_str());
	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_IMMEDIATE);

	return true;
}


bool CvDLLButtonPopup::launchLoadUnitPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	CLLNode<IDInfo>* pUnitNode;
	CvSelectionGroup* pSelectionGroup;
	CvUnit* pLoopUnit;
	CvPlot* pPlot;
	CvWStringBuffer szBuffer;
	int iCount;
	CvUnit* pFirstUnit = NULL;

	pSelectionGroup = gDLL->getInterfaceIFace()->getSelectionList();

	if (NULL == pSelectionGroup)
	{
		return (false);
	}

	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_CHOOSE_TRANSPORT"));

	pPlot = pSelectionGroup->plot();
	if (NULL == pPlot)
	{
		return (false);
	}

	iCount = 1;

	pUnitNode = pPlot->headUnitNode();

	while (pUnitNode != NULL)
	{
		pLoopUnit = pPlot->getUnitNodeLoop(pUnitNode);

		if (pLoopUnit != NULL && pSelectionGroup->canDoCommand(COMMAND_LOAD_UNIT, pLoopUnit->getOwnerINLINE(), pLoopUnit->getID()))
		{
			if (!pFirstUnit)
			{
				pFirstUnit = pLoopUnit;
			}
			szBuffer.clear();
			GAMETEXT.setUnitHelp(szBuffer, pLoopUnit, true);
			szBuffer.append(L", ");
			szBuffer.append(gDLL->getText("TXT_KEY_UNIT_HELP_CARGO_SPACE", pLoopUnit->getCargo(), pLoopUnit->cargoSpace()));
			gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, CvWString(szBuffer.getCString()), NULL, iCount, WIDGET_GENERAL);
			iCount++;
		}
	}

	if (iCount <= 2)
	{
		if (pFirstUnit)
		{
			GC.getGameINLINE().selectionListGameNetMessage(GAMEMESSAGE_DO_COMMAND, COMMAND_LOAD_UNIT, pFirstUnit->getOwnerINLINE(), pFirstUnit->getID());
		}
		return (false);
	}

	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_NEVER_MIND"), NULL, 0, WIDGET_GENERAL);

	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_IMMEDIATE);

	return (true);
}


bool CvDLLButtonPopup::launchLoadCargoPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	CvWStringBuffer szBuffer;
	CvUnit* pFirstUnit = NULL;

	CvSelectionGroup* pSelectionGroup = gDLL->getInterfaceIFace()->getSelectionList();
	if (NULL == pSelectionGroup)
	{
		return false;
	}

	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_CHOOSE_GOODS"));

	CvPlot* pPlot = pSelectionGroup->plot();
	if (NULL == pPlot)
	{
		return false;
	}

	CvCity* pCity = pPlot->getPlotCity();
	if (NULL == pCity)
	{
		return false;
	}

	int iNumYields = 0;
	for (int iYield = 0; iYield <  NUM_YIELD_TYPES; ++iYield)
	{
		YieldTypes eYield = (YieldTypes) iYield;
		CvYieldInfo& kYield = GC.getYieldInfo(eYield);
		if (kYield.isCargo())
		{
			int iYieldStored = pCity->getYieldStored(eYield);
			if (iYieldStored > 0)
			{
				iYieldStored = std::min(iYieldStored, GC.getGameINLINE().getCargoYieldCapacity());
				UnitTypes eUnit = GC.getCivilizationInfo(GET_PLAYER(GC.getGameINLINE().getActivePlayer()).getCivilizationType()).getCivilizationUnits(kYield.getUnitClass());
				if (NO_UNIT != eUnit)
				{
					int iYieldAmountAvailable = 0;
					for (int i = 0; i < pSelectionGroup->getNumUnits(); ++i)
					{
						CvUnit* pLoopUnit = pSelectionGroup->getUnitAt(i);
						if (pLoopUnit != NULL)
						{
							iYieldAmountAvailable = pLoopUnit->getLoadYieldAmount(eYield);
							if (iYieldAmountAvailable > 0)
							{
								break;
							}
						}
					}

					if (iYieldAmountAvailable > 0)
					{
						++iNumYields;
						CvUnitInfo& kUnit = GC.getUnitInfo(eUnit);
						CvWString szBuffer = gDLL->getText("TXT_KEY_POPUP_LOAD_YIELD", kUnit.getTextKeyWide(), std::min(iYieldStored, iYieldAmountAvailable), pCity->getYieldStored(eYield), kYield.getChar());
						gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, szBuffer.GetCString(), kUnit.getButton(), iYield, WIDGET_HELP_YIELD, iYield, pCity->getID());
					}
				}
			}
		}
	}

	if (iNumYields == 0)
	{
		return false;
	}

	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_NEVER_MIND"), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CANCEL")->getPath(), NUM_YIELD_TYPES, WIDGET_GENERAL);

	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_IMMEDIATE);

	return true;
}


bool CvDLLButtonPopup::launchLeadUnitPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	CvUnit* pLeaderUnit = GET_PLAYER(GC.getGameINLINE().getActivePlayer()).getUnit(info.getData2());
	if (pLeaderUnit == NULL)
	{
		return false;
	}

	CvSelectionGroup* pSelectionGroup = pLeaderUnit->getGroup();
	if (NULL == pSelectionGroup)
	{
		return false;
	}

	CvPlot* pPlot = pSelectionGroup->plot();
	if (pPlot == NULL)
	{
		return false;
	}

	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_CHOOSE_UNIT_TO_LEAD"));

	int iCount = 1;
	CvUnit* pFirstUnit = NULL;
	CLLNode<IDInfo>* pUnitNode = pPlot->headUnitNode();
	while (pUnitNode != NULL)
	{
		CvUnit* pLoopUnit = pPlot->getUnitNodeLoop(pUnitNode);

		// WTP, fixing Generals and Admirals to lead civilists or small tiny fishing boats - START
		if (pLoopUnit != NULL && ((pLoopUnit->getDomainType() == DOMAIN_LAND && pLoopUnit->canAttack()) || (pLoopUnit->getDomainType() == DOMAIN_SEA && pLoopUnit->baseCombatStr() >= 20)))
		{
			if (pLeaderUnit->canLead(pPlot, pLoopUnit->getID()))
			{
				if (!pFirstUnit)
				{
					pFirstUnit = pLoopUnit;
				}
				CvWStringBuffer szBuffer;
				GAMETEXT.setUnitHelp(szBuffer, pLoopUnit, true);
				gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, szBuffer.getCString(), NULL, iCount, WIDGET_GENERAL);
				iCount++;
			}
		}
	}

	if (iCount <= 2)
	{
		if (pFirstUnit)
		{
			gDLL->sendPushMission(info.getData2(), MISSION_LEAD, pFirstUnit->getID(), -1, 0, false);
		}
		return false;
	}

	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_NEVER_MIND"), NULL, 0, WIDGET_GENERAL);

	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_IMMEDIATE);

	return (true);
}

bool CvDLLButtonPopup::launchConfirmMenu(CvPopup *pPopup, CvPopupInfo &info)
{
	if(info.getData1() == 2) //retire
	{
		gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_POPUP_ARE_YOU_SURE_ACTION", GC.getControlInfo(CONTROL_RETIRE).getTextKeyWide()).c_str());
	}
	else
	{
		gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_POPUP_ARE_YOU_SURE").c_str());
	}

	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_YES").c_str(), NULL, 0, WIDGET_GENERAL);
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_NO").c_str(), NULL, 1, WIDGET_GENERAL);
	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_IMMEDIATE);

	return true;
}

bool CvDLLButtonPopup::launchPythonScreen(CvPopup* pPopup, CvPopupInfo &info)
{
	// this is not really a popup, but a Python screen
	// we trick the app into thinking that it's a popup so that we can take advantage of the popup queuing system

	CyArgsList argsList;
	argsList.add(info.getData1());
	argsList.add(info.getData2());
	argsList.add(info.getData3());
	argsList.add(info.getOption1());
	argsList.add(info.getOption2());
	gDLL->getPythonIFace()->callFunction(PYScreensModule, CvString(info.getText()).GetCString(), argsList.makeFunctionArgs());

	return (false); // return false, so the Popup object is deleted, since it's just a dummy
}

bool CvDLLButtonPopup::launchMovie(CvPopup* pPopup, CvPopupInfo &info)
{
	// this is not really a popup, but a Python screen
	// we trick the app into thinking that it's a popup so that we can take advantage of the popup queuing system

	CyArgsList argsList;
	argsList.add(CvString(info.getText()));
	gDLL->getPythonIFace()->callFunction(PYScreensModule, "showVictoryMovie", argsList.makeFunctionArgs());

	return false; // return false, so the Popup object is deleted, since it's just a dummy
}

bool CvDLLButtonPopup::launchCancelDeal(CvPopup* pPopup, CvPopupInfo &info)
{
	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup,  gDLL->getText("TXT_KEY_POPUP_CANCEL_DEAL") );

	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_CANCEL_DEAL_YES"), NULL, 0, WIDGET_GENERAL);
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_CANCEL_DEAL_NO"), NULL, 1, WIDGET_GENERAL);

	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_IMMEDIATE);

	return true;
}

bool CvDLLButtonPopup::launchPythonPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, info.getText());
	for (int i = 0; i < info.getNumPythonButtons(); i++)
	{
		gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, info.getPythonButtonText(i), info.getPythonButtonArt(i).IsEmpty() ? NULL : info.getPythonButtonArt(i).GetCString(), i);
	}

	gDLL->getInterfaceIFace()->popupSetPopupType(pPopup, POPUPEVENT_WARNING, ARTFILEMGR.getInterfaceArtInfo("INTERFACE_POPUPBUTTON_WARNING")->getPath());
	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_IMMEDIATE);

	return (true);
}

bool CvDLLButtonPopup::launchDetailsPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	if (!info.getOption1())
	{
		gDLL->getInterfaceIFace()->popupSetHeaderString(pPopup, gDLL->getText("TXT_KEY_POPUP_DETAILS_TITLE"));

		gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_MENU_LEADER_NAME"));
		gDLL->getInterfaceIFace()->popupCreateEditBox(pPopup, GET_PLAYER(GC.getGameINLINE().getActivePlayer()).getName(), WIDGET_GENERAL, gDLL->getText("TXT_KEY_MENU_LEADER_NAME"), 0, POPUP_LAYOUT_STRETCH, 0, MAX_PLAYERINFO_CHAR_COUNT);
		gDLL->getInterfaceIFace()->popupAddSeparator(pPopup);
		gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_MENU_CIV_DESC"));
		gDLL->getInterfaceIFace()->popupCreateEditBox(pPopup, GET_PLAYER(GC.getGameINLINE().getActivePlayer()).getCivilizationDescription(), WIDGET_GENERAL, gDLL->getText("TXT_KEY_MENU_CIV_DESC"), 1, POPUP_LAYOUT_STRETCH, 0, MAX_PLAYERINFO_CHAR_COUNT);
		gDLL->getInterfaceIFace()->popupAddSeparator(pPopup);
		gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_MENU_CIV_SHORT_DESC"));
		gDLL->getInterfaceIFace()->popupCreateEditBox(pPopup, GET_PLAYER(GC.getGameINLINE().getActivePlayer()).getCivilizationShortDescription(), WIDGET_GENERAL, gDLL->getText("TXT_KEY_MENU_CIV_SHORT_DESC"), 2, POPUP_LAYOUT_STRETCH, 0, MAX_PLAYERINFO_CHAR_COUNT);
		gDLL->getInterfaceIFace()->popupAddSeparator(pPopup);
		gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_MENU_CIV_ADJ"));
		gDLL->getInterfaceIFace()->popupCreateEditBox(pPopup, GET_PLAYER(GC.getGameINLINE().getActivePlayer()).getCivilizationAdjective(), WIDGET_GENERAL, gDLL->getText("TXT_KEY_MENU_CIV_ADJ"), 3, POPUP_LAYOUT_STRETCH, 0, MAX_PLAYERINFO_CHAR_COUNT);
		gDLL->getInterfaceIFace()->popupAddSeparator(pPopup);
	}
	else if (!GC.getInitCore().getCivPassword(GC.getInitCore().getActivePlayer()).empty())
	{
		// the purpose of the popup with the option set to true is to ask for the civ password if it's not set
		return false;
	}
	if (GC.getGameINLINE().isPbem() || GC.getGameINLINE().isHotSeat() || GC.getGameINLINE().isPitboss())
	{
		gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_MAIN_MENU_PASSWORD"));
		gDLL->getInterfaceIFace()->popupCreateEditBox(pPopup, PASSWORD_DEFAULT, WIDGET_GENERAL, gDLL->getText("TXT_KEY_MAIN_MENU_PASSWORD"), 4, POPUP_LAYOUT_STRETCH, 0, MAX_PASSWORD_CHAR_COUNT);
		gDLL->getInterfaceIFace()->popupAddSeparator(pPopup);
	}
	if ( (GC.getGameINLINE().isPitboss() || GC.getGameINLINE().isPbem()) && !info.getOption1() )
	{
		gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_POPUP_DETAILS_EMAIL"));
		gDLL->getInterfaceIFace()->popupCreateEditBox(pPopup, CvWString(GC.getInitCore().getEmail(GC.getInitCore().getActivePlayer())), WIDGET_GENERAL, gDLL->getText("TXT_KEY_POPUP_DETAILS_EMAIL"), 5, POPUP_LAYOUT_STRETCH, 0, MAX_PLAYEREMAIL_CHAR_COUNT);
		gDLL->getInterfaceIFace()->popupAddSeparator(pPopup);
	}
	if (GC.getGameINLINE().isPbem() && !info.getOption1())
	{
		gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_POPUP_DETAILS_SMTP"));
		gDLL->getInterfaceIFace()->popupCreateEditBox(pPopup, CvWString(GC.getInitCore().getSmtpHost(GC.getInitCore().getActivePlayer())), WIDGET_GENERAL, gDLL->getText("TXT_KEY_POPUP_DETAILS_SMTP"), 6, POPUP_LAYOUT_STRETCH, 0, MAX_PLAYEREMAIL_CHAR_COUNT);
		gDLL->getInterfaceIFace()->popupAddSeparator(pPopup);

		if (GC.getGameINLINE().getPbemTurnSent())
		{
			gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_MISC_SEND"), NULL, 0, WIDGET_GENERAL);
		}
	}

	// Disable leader name edit box for internet games
	if (GC.getInitCore().getMultiplayer() && gDLL->isFMPMgrPublic())
	{
		gDLL->getInterfaceIFace()->popupEnableEditBox(pPopup, 0, false);
	}

	gDLL->getInterfaceIFace()->popupLaunch(pPopup, true, POPUPSTATE_IMMEDIATE);
	return (true);
}

bool CvDLLButtonPopup::launchAdminPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	gDLL->getInterfaceIFace()->popupSetHeaderString(pPopup, gDLL->getText("TXT_KEY_POPUP_GAME_DETAILS"));

	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_MAIN_MENU_GAME_NAME"));
	gDLL->getInterfaceIFace()->popupCreateEditBox(pPopup, GC.getInitCore().getGameName(), WIDGET_GENERAL, gDLL->getText("TXT_KEY_MAIN_MENU_GAME_NAME"), 0, POPUP_LAYOUT_STRETCH, 0, MAX_GAMENAME_CHAR_COUNT);
	gDLL->getInterfaceIFace()->popupAddSeparator(pPopup);
	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_POPUP_ADMIN_PASSWORD"));
	gDLL->getInterfaceIFace()->popupCreateEditBox(pPopup, PASSWORD_DEFAULT, WIDGET_GENERAL, gDLL->getText("TXT_KEY_POPUP_ADMIN_PASSWORD"), 1, POPUP_LAYOUT_STRETCH, 0, MAX_PASSWORD_CHAR_COUNT);
	gDLL->getInterfaceIFace()->popupAddSeparator(pPopup);
	if (!GC.getGameINLINE().isGameMultiPlayer())
	{
		gDLL->getInterfaceIFace()->popupCreateCheckBoxes(pPopup, 1, 2);
		gDLL->getInterfaceIFace()->popupSetCheckBoxText(pPopup, 0, gDLL->getText("TXT_KEY_POPUP_ADMIN_ALLOW_CHEATS"), 2);
		gDLL->getInterfaceIFace()->popupSetCheckBoxState(pPopup, 0, gDLL->getChtLvl() > 0, 2);
	}

	gDLL->getInterfaceIFace()->popupLaunch(pPopup, true, POPUPSTATE_IMMEDIATE);
	return (true);
}


bool CvDLLButtonPopup::launchAdminPasswordPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_POPUP_ADMIN_PASSWORD"));
	gDLL->getInterfaceIFace()->popupCreateEditBox(pPopup, L"", WIDGET_GENERAL, gDLL->getText("TXT_KEY_POPUP_ADMIN_PASSWORD"), 0, POPUP_LAYOUT_STRETCH, 0, MAX_PASSWORD_CHAR_COUNT);

	gDLL->getInterfaceIFace()->popupLaunch(pPopup, true, POPUPSTATE_IMMEDIATE);
	return (true);
}


bool CvDLLButtonPopup::launchExtendedGamePopup(CvPopup* pPopup, CvPopupInfo &info)
{
	gDLL->getInterfaceIFace()->popupSetHeaderString(pPopup, gDLL->getText("TXT_KEY_EXTENDED_GAME_TITLE"));

	if (GC.getGameINLINE().countHumanPlayersAlive() > 0)
	{
		gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_EXTENDED_GAME_YES"), NULL, 0, WIDGET_GENERAL);
	}
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_EXTENDED_GAME_NO_MENU"), NULL, 1, WIDGET_GENERAL);

	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false);
	return (true);
}

bool CvDLLButtonPopup::launchDiplomacyPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	gDLL->getInterfaceIFace()->popupSetHeaderString(pPopup, gDLL->getText("TXT_KEY_DIPLOMACY_TITLE"));

	int iCount = 0;

	for (int iI = 0; iI < MAX_PLAYERS; iI++)
	{
		PlayerTypes ePlayer = (PlayerTypes) iI;
		CvPlayer& kLoopPlayer = GET_PLAYER(ePlayer);

		if (kLoopPlayer.isAlive())
		{
			if (GET_PLAYER(GC.getGameINLINE().getActivePlayer()).canContact(ePlayer))
			{
				CvWString szTempBuffer = CvWString::format(SETCOLR L"%s" ENDCOLR, kLoopPlayer.getPlayerTextColorR(), kLoopPlayer.getPlayerTextColorG(), kLoopPlayer.getPlayerTextColorB(), kLoopPlayer.getPlayerTextColorA(), kLoopPlayer.getName());
				gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, szTempBuffer, GC.getLeaderHeadInfo(kLoopPlayer.getLeaderType()).getButton(), iI, WIDGET_GENERAL);
				iCount++;
			}
		}
	}

	if (iCount == 0)
	{
		return false;
	}

	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_NEVER_MIND"), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CANCEL")->getPath(), MAX_PLAYERS, WIDGET_GENERAL);

	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_IMMEDIATE);
	return true;
}


bool CvDLLButtonPopup::launchAddBuddyPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	gDLL->getInterfaceIFace()->popupSetHeaderString( pPopup, gDLL->getText("TXT_KEY_SYSTEM_ADD_BUDDY", info.getText().GetCString()) );
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_YES"), NULL, 0, WIDGET_GENERAL);
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_NO"), NULL, 1, WIDGET_GENERAL);
	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false);
	return (true);
}

bool CvDLLButtonPopup::launchForcedDisconnectPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	gDLL->getInterfaceIFace()->popupSetHeaderString( pPopup, gDLL->getText("TXT_KEY_MAIN_MENU_FORCED_DISCONNECT_INGAME") );
	gDLL->getInterfaceIFace()->popupLaunch(pPopup, true);
	return (true);
}

bool CvDLLButtonPopup::launchPitbossDisconnectPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	gDLL->getInterfaceIFace()->popupSetHeaderString( pPopup, gDLL->getText("TXT_KEY_PITBOSS_DISCONNECT") );
	gDLL->getInterfaceIFace()->popupLaunch(pPopup, true);
	return (true);
}

bool CvDLLButtonPopup::launchKickedPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	gDLL->getInterfaceIFace()->popupSetHeaderString( pPopup, gDLL->getText("TXT_KEY_POPUP_KICKED") );
	gDLL->getInterfaceIFace()->popupLaunch(pPopup, true);
	return (true);
}

bool CvDLLButtonPopup::launchEventPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	CvPlayer& kActivePlayer = GET_PLAYER(GC.getGameINLINE().getActivePlayer());
	EventTriggeredData* pTriggeredData = kActivePlayer.getEventTriggered(info.getData1());
	if (NULL == pTriggeredData)
	{
		return false;
	}

	if (pTriggeredData->m_eTrigger == NO_EVENTTRIGGER)
	{
		return false;
	}

	CvEventTriggerInfo& kTrigger = GC.getEventTriggerInfo(pTriggeredData->m_eTrigger);

	// Begin EmperorFool: Events with Images
	if (kTrigger.getEventArt())
	{
		gDLL->getInterfaceIFace()->popupAddDDS(pPopup, kTrigger.getEventArt());
	}
	// End EmperorFool: Events with Images
	gDLL->getInterfaceIFace()->popupAddSeparator(pPopup, 10);	// TAC - Events with Images - koma13

	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, pTriggeredData->m_szText);

	bool bEventAvailable = false;
	const InfoArray<EventTypes>& Events = kTrigger.getEvents();
	for (int i = 0; i < Events.getLength(); i++)
	{
		if (GET_PLAYER(GC.getGameINLINE().getActivePlayer()).canDoEvent(Events.getEvent(i), *pTriggeredData))
		{
			gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, GC.getEventInfo(Events.getEvent(i)).getDescription(), GC.getEventInfo(Events.getEvent(i)).getButton(), Events.getEvent(i), WIDGET_CHOOSE_EVENT, Events.getEvent(i), info.getData1());
			bEventAvailable = true;
		}
		else
		{
			gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, GC.getEventInfo(Events.getEvent(i)).getDescription(), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_EVENT_UNAVAILABLE_BULLET")->getPath(), -1, WIDGET_CHOOSE_EVENT, Events.getEvent(i), info.getData1(), false);
		}
	}

	if (!bEventAvailable)
	{
		return false;
	}

	if (kTrigger.isPickCity())
	{
		CvCity* pCity = kActivePlayer.getCity(pTriggeredData->m_iCityId);
		FAssert(NULL != pCity);
		if (NULL != pCity)
		{
			gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_EXAMINE_CITY").c_str(), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CITYSELECTION")->getPath(), GC.getNumEventInfos(), WIDGET_GENERAL, -1, -1);
		}
	}

	if (kTrigger.isShowPlot())
	{
		CvPlot* pPlot = GC.getMap().plotINLINE(pTriggeredData->m_iPlotX, pTriggeredData->m_iPlotY);
		if (NULL != pPlot)
		{
			gDLL->getEngineIFace()->addColoredPlot(pPlot->getX_INLINE(), pPlot->getY_INLINE(), GC.getColorInfo(COLOR_WARNING_TEXT).getColor(), PLOT_STYLE_CIRCLE, PLOT_LANDSCAPE_LAYER_RECOMMENDED_PLOTS);
			gDLL->getInterfaceIFace()->lookAt(pPlot->getPoint(), CAMERALOOKAT_NORMAL);
		}
	}

	gDLL->getInterfaceIFace()->popupLaunch(pPopup, !bEventAvailable, POPUPSTATE_IMMEDIATE, 252);

	return true;
}

bool CvDLLButtonPopup::launchFreeColonyPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	int iLoop;
	PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
	if (ePlayer == NO_PLAYER)
	{
		return false;
	}

	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_FREE_COLONY"));

	for (CvCity* pLoopCity = GET_PLAYER(ePlayer).firstCity(&iLoop); pLoopCity != NULL; pLoopCity = GET_PLAYER(ePlayer).nextCity(&iLoop))
	{
		PlayerTypes ePlayer = pLoopCity->getLiberationPlayer(false);
		if (NO_PLAYER != ePlayer)
		{
			CvWString szCity = gDLL->getText("TXT_KEY_CITY_LIBERATE", pLoopCity->getNameKey(), GET_PLAYER(ePlayer).getNameKey());
			gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, szCity, ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CITYSELECTION")->getPath(), pLoopCity->getID(), WIDGET_GENERAL);
		}
	}

	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_NEVER_MIND"), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CANCEL")->getPath(), -1, WIDGET_GENERAL);

	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_IMMEDIATE);

	return true;
}


// WTP: a unit of the purchase list of the European harbour, for sorting
struct WtpEuropeUnitButton
{
	UnitTypes eUnit;
	int iGroup; // 0 the three first units, 1 specialists, 2 settlers and special people, 3 soldiers, 4 ships without attack, 5 warships, 6 supplies
	int iFirst; // order within group 0
	CvWString szName; // the name (sort key within the groups)
	CvWString szText; // the text of the button
};

static bool wtpEuropeUnitButtonLess(const WtpEuropeUnitButton& kA, const WtpEuropeUnitButton& kB)
{
	if (kA.iGroup != kB.iGroup)
	{
		return kA.iGroup < kB.iGroup;
	}
	if (kA.iGroup == 0)
	{
		return kA.iFirst < kB.iFirst;
	}
	return _wcsicoll(kA.szName.GetCString(), kB.szName.GetCString()) < 0;
}

bool CvDLLButtonPopup::launchPurchaseEuropeUnitPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
	if (ePlayer == NO_PLAYER)
	{
		return false;
	}
	CvPlayer& kPlayer = GET_PLAYER(ePlayer);

	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_PURCHASE_EUROPE_UNIT"));
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_NEVER_MIND"), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CANCEL")->getPath(), GC.getNumUnitInfos(), WIDGET_GENERAL);

	// WTP: the list is sorted: first the indentured servant, the free colonist and the hardy pioneer, then in groups, each one alphabetically:
	// the specialists, the settlers and special people (cost of 2000 and more: preacher, statesman, doctor ...), the soldiers, the ships without attack (transporters), the warships (combat and pirate ships) and the supplies
	const UnitClassTypes eServantClass = (UnitClassTypes)GC.getInfoTypeForString("UNITCLASS_INDENTURED_SERVANT");
	const UnitClassTypes eColonistClass = (UnitClassTypes)GC.getInfoTypeForString("UNITCLASS_COLONIST");
	const UnitClassTypes ePioneerClass = (UnitClassTypes)GC.getInfoTypeForString("UNITCLASS_PIONEER");
	std::vector<WtpEuropeUnitButton> aButtons;
	for (UnitClassTypes eUnitClass = FIRST_UNITCLASS; eUnitClass < NUM_UNITCLASS_TYPES; ++eUnitClass)
	{
		UnitTypes eUnit = GC.getCivilizationInfo(kPlayer.getCivilizationType()).getCivilizationUnits(eUnitClass);

		if (NO_UNIT != eUnit)
		{
			int iCost = kPlayer.getEuropeUnitBuyPrice(eUnit);
			if (iCost >= 0)
			{
				const CvUnitInfo& kUnitInfo = GC.getUnitInfo(eUnit);
				WtpEuropeUnitButton kButton;
				kButton.eUnit = eUnit;
				kButton.iFirst = 0;
				kButton.szName = kUnitInfo.getDescription();
				kButton.szText = gDLL->getText("TXT_KEY_EUROPE_UNIT_BUY_PRICE", kUnitInfo.getTextKeyWide(), iCost);
				if (eUnitClass == eServantClass)
				{
					kButton.iGroup = 0;
					kButton.iFirst = 0;
				}
				else if (eUnitClass == eColonistClass)
				{
					kButton.iGroup = 0;
					kButton.iFirst = 1;
				}
				else if (eUnitClass == ePioneerClass)
				{
					kButton.iGroup = 0;
					kButton.iFirst = 2;
				}
				else if (kUnitInfo.getDomainType() == DOMAIN_SEA)
				{
					const int iShipAI = kUnitInfo.getDefaultUnitAIType();
					kButton.iGroup = (iShipAI == UNITAI_COMBAT_SEA || iShipAI == UNITAI_PIRATE_SEA) ? 5 : 4;
				}
				else if (kUnitInfo.getDomainType() != DOMAIN_LAND)
				{
					kButton.iGroup = 6; // the supplies (not a unit that moves)
				}
				else if (kUnitInfo.getDefaultUnitAIType() == UNITAI_DEFENSIVE || kUnitInfo.getDefaultUnitAIType() == UNITAI_OFFENSIVE)
				{
					kButton.iGroup = 3;
				}
				else if (kUnitInfo.getDefaultUnitAIType() == UNITAI_SETTLER || std::abs(kUnitInfo.getEuropeCost()) >= 2000)
				{
					kButton.iGroup = 2;
				}
				else
				{
					kButton.iGroup = 1;
				}
				aButtons.push_back(kButton);
			}
		}
	}

	if (aButtons.empty())
	{
		return false;
	}
	std::stable_sort(aButtons.begin(), aButtons.end(), wtpEuropeUnitButtonLess);
	for (size_t i = 0; i < aButtons.size(); ++i)
	{
		gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, aButtons[i].szText, kPlayer.getUnitButton(aButtons[i].eUnit), aButtons[i].eUnit, WIDGET_PEDIA_JUMP_TO_UNIT, aButtons[i].eUnit, 1);
	}

	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_IMMEDIATE);

	return true;
}


bool CvDLLButtonPopup::launchFoundingFatherPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	FatherTypes eFather = (FatherTypes) info.getData1();

	if (eFather == NO_FATHER)
	{
		return false;
	}

	if (!GET_TEAM(GC.getGameINLINE().getActiveTeam()).canConvinceFather(eFather))
	{
		return false;
	}

	// TAC - FF Picture Popups - koma13 - START
	gDLL->getInterfaceIFace()->popupAddDDS(pPopup, GC.getFatherInfo(eFather).getPortrait(), 208, 208, "");
	gDLL->getInterfaceIFace()->popupAddSeparator(pPopup, -48);
	// TAC - FF Picture Popups - koma13 - END

	CvWStringBuffer szBody;
	szBody.assign(gDLL->getText("TXT_KEY_FOUNDING_FATHER_OFFERS_POPUP", GC.getFatherInfo(eFather).getTextKeyWide()));
	GAMETEXT.setFatherHelp(szBody, eFather, true);
	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, szBody.getCString());

	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_YES"), NULL, 1, WIDGET_GENERAL);
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_NO"), NULL, 0, WIDGET_GENERAL);
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_FEAT_ACCOMPLISHED_MORE"), NULL, -1, WIDGET_GENERAL);

	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_IMMEDIATE);

	return true;
}

// WTP: a button of the profession popup, for sorting
struct WtpProfessionButton
{
	CvWString szLabel;
	CvWString szName; // the name of the profession (sort key)
	ProfessionTypes eProfession;
	bool bOutside; // outside of the settlement (second block)
	bool bStudent;
	bool bUnavailable; // not selectable yet (shown greyed at the bottom with what is missing)
};

static WtpProfessionButton wtpMakeProfessionButton(const CvProfessionInfo& kProfession, const CvWString& szLabel, ProfessionTypes eProfession, bool bOutside)
{
	WtpProfessionButton kButton;
	kButton.szLabel = szLabel;
	kButton.szName = kProfession.getDescription();
	kButton.eProfession = eProfession;
	kButton.bOutside = bOutside;
	kButton.bStudent = false;
	kButton.bUnavailable = false;
	for (int i = 0; i < kProfession.getNumYieldsProduced(); ++i)
	{
		if (kProfession.getYieldsProduced(i) == YIELD_EDUCATION)
		{
			kButton.bStudent = true;
		}
	}
	return kButton;
}

static bool wtpProfessionButtonLess(const WtpProfessionButton& kA, const WtpProfessionButton& kB)
{
	if (kA.bUnavailable != kB.bUnavailable)
	{
		return kB.bUnavailable; // the professions that are not available yet at the very bottom
	}
	if (kA.bOutside != kB.bOutside)
	{
		return kB.bOutside; // the professions inside of the settlement first
	}
	if (kA.bStudent != kB.bStudent)
	{
		return kA.bStudent; // a student on top
	}
	return _wcsicoll(kA.szName.GetCString(), kB.szName.GetCString()) < 0;
}

bool CvDLLButtonPopup::launchChooseProfessionPopup(CvPopup* pPopup, CvPopupInfo& info)
{
	// ------------------------------------------------------------------
	// Resolve player, city and unit
	// ------------------------------------------------------------------
	const PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
	if (ePlayer == NO_PLAYER) return false;

	CvCity* const pCity = GET_PLAYER(ePlayer).getCity(info.getData1());
	bool bEuropeUnit = false;
	CvUnit* pUnit = NULL;

	if (pCity)
	{
		pUnit = pCity->getPopulationUnitById(info.getData2());
	}
	else
	{
		pUnit = GET_PLAYER(ePlayer).getEuropeUnitById(info.getData2());
		bEuropeUnit = (pUnit != NULL);
	}
	if (!pUnit) pUnit = GET_PLAYER(ePlayer).getUnit(info.getData2());
	if (!pUnit || pUnit->getProfession() == NO_PROFESSION) return false;

	// WTP: a unit that is a citizen of the colony (works in it): the greyed professions (not available yet) are the ones of the colony and the ones for outside; any other unit
	// (garrison, a unit of the plot, in Europe): only the ones for outside of the settlement (scout, soldier, pioneer, ...)
	const bool bCityUnit = (pCity != NULL && pCity->getPopulationUnitById(info.getData2()) != NULL);

	// Decode filter flags
	const bool showNon = (info.getData3() == 0);
	const bool showPlot = (info.getData3() == 1);
	const bool showBuild = (info.getData3() == 2);

	// ------------------------------------------------------------------
	// Unrest shortcut
	// ------------------------------------------------------------------
	if (showNon && !pUnit->canLeaveCity())
	{
		info.setButtonPopupType(BUTTONPOPUP_NO_EVENT_ON_OK_CLICKED);
		gDLL->getInterfaceIFace()->popupSetBodyString(
			pPopup,
			gDLL->getText("TXT_KEY_POPUP_CHOOSE_PROFESSION_UNREST"));
		gDLL->getInterfaceIFace()->popupLaunch(
			pPopup, true, POPUPSTATE_IMMEDIATE);
		return true;
	}

	// Determine working plot and building
	CvPlot* pWorkingPlot = pCity ? pCity->getPlotWorkedByUnit(pUnit) : NULL;
	BuildingTypes workBuilding = NO_BUILDING;
	if (pCity)
	{
		const CvProfessionInfo& initInfo =
			GC.getProfessionInfo(pUnit->getProfession());
		workBuilding = pCity->getYieldBuilding(
			static_cast<YieldTypes>(initInfo.getYieldsProduced(0)));
	}

	// ------------------------------------------------------------------
	// Pre-pass: per-yield maxima for single vs multi output
	// ------------------------------------------------------------------
	const int NUM_YIELDS = NUM_YIELD_TYPES;
	std::vector<int> singleMax(NUM_YIELDS, 0);
	std::vector<int> multiMax(NUM_YIELD_TYPES, 0);

	FOREACH_CITIZEN_PROFESSION(eLoopProfession, kProfessionInfo)
	{
		if (!pUnit->canHaveProfession(eLoopProfession, false))
			continue;

		// collect all yields produced
		std::vector<YieldTypes> yields;
		for (int i = 0; i < kProfessionInfo.getNumYieldsProduced(); ++i)
		{
			YieldTypes y = static_cast<YieldTypes>(kProfessionInfo.getYieldsProduced(i));
			if (y != NO_YIELD) yields.push_back(y);
		}
		if (yields.empty()) continue;

		bool isSingle = (yields.size() == 1);
		for (size_t k = 0; k < yields.size(); ++k)
		{
			int best = pCity->getBestYieldsAmountAvailable(
				yields[k], eLoopProfession, pUnit);
			if (isSingle)
				singleMax[yields[k]] = std::max(singleMax[yields[k]], best);
			else
				multiMax[yields[k]] = std::max(multiMax[yields[k]], best);
		}
	}

	// ------------------------------------------------------------------
	// Popup header
	// ------------------------------------------------------------------
	CvWString header = gDLL->getText(
		"TXT_KEY_CHOOSE_PROFESSION",
		pUnit->getNameKey(),
		GC.getProfessionInfo(pUnit->getProfession()).getTextKeyWide());
	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, header);

	// Cancel and automate (non-citizen mode)
	if (!showPlot && !showBuild)
	{
		gDLL->getInterfaceIFace()->popupAddGenericButton(
			pPopup,
			gDLL->getText("TXT_KEY_NEVER_MIND"),
			ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CANCEL")->getPath(),
			GC.getNumProfessionInfos(),
			WIDGET_GENERAL);

		if (pUnit->isColonistLocked() && !showNon)
		{
			FAssert(pCity);
			gDLL->getInterfaceIFace()->popupAddGenericButton(
				pPopup,
				gDLL->getText("TXT_KEY_AUTOMATE_CITIZEN"),
				ARTFILEMGR.getInterfaceArtInfo("INTERFACE_CITY_AUTOMATE_CITIZENS")->getPath(),
				-1,
				WIDGET_GENERAL);
		}
	}

	// ------------------------------------------------------------------
	// Main loop over professions
	// ------------------------------------------------------------------
	int buttonCount = 0;
	// WTP: the buttons are collected and sorted: alphabetical, a student first, the professions outside of the settlement as a second block
	std::vector<WtpProfessionButton> aProfessionButtons;
	FOREACH_PROFESSION(eLoopProfession, kProfessionInfo)
	{
		bool allowCurrent =
			(eLoopProfession != pUnit->getProfession()) ||
			showPlot || showBuild;
		if (!allowCurrent)
			continue;
		if (!pUnit->canHaveProfession(eLoopProfession, false))
		{
			// WTP: a profession that is blocked only by something that can be fulfilled (equipment, free place, gold)
			// is shown greyed at the bottom with what is missing (not for the plot / building views)
			CvWString szMissing;
			// (the greyed ones only: the professions of the colony only for a citizen of the colony in the general view, for any other unit only the ones for outside of
			// the settlement; what the popup offers anyway is not changed)
			if (!showPlot && !showBuild && (!kProfessionInfo.isCitizen() || (bCityUnit && !showNon)) && pUnit->getProfessionMissing(eLoopProfession, szMissing))
			{
				WtpProfessionButton kButton = wtpMakeProfessionButton(kProfessionInfo, L"", eLoopProfession, false);
				kButton.bUnavailable = true;
				// grey text (the same markup as the colored numbers elsewhere in the DLL)
				kButton.szLabel = CvWString::format(L"<color=128,128,128,255>%s</color>",
					gDLL->getText("TXT_KEY_WTP_PROF_UNAVAILABLE", kProfessionInfo.getDescription(), szMissing.GetCString()).GetCString());
				aProfessionButtons.push_back(kButton);
			}
			continue;
		}

		// Citizen professions inside a city
		if (kProfessionInfo.isCitizen() && pCity)
		{
			if (showNon) continue;

			// gather yields & chars, skip if none
			std::vector<YieldTypes> yields;
			std::vector<int>        chars;
			for (int i = 0; i < kProfessionInfo.getNumYieldsProduced(); ++i)
			{
				YieldTypes y = static_cast<YieldTypes>(kProfessionInfo.getYieldsProduced(i));
				if (y != NO_YIELD)
				{
					yields.push_back(y);
					chars.push_back(GC.getYieldInfo(y).getChar());
				}
			}
			if (yields.empty()) continue;
			bool isSingle = (yields.size() == 1);

			// A) plot-only view
			if (kProfessionInfo.isWorkPlot() && pWorkingPlot && !showBuild)
			{
				ProfessionYieldList pyl =
					pWorkingPlot->calculatePotentialProfessionYieldAmount(
						eLoopProfession, pUnit, false);
				if (pyl.count > 0 && pyl.yields[0].iAmount > 0)
				{
					++buttonCount;
					CvWString label = kProfessionInfo.getDescription();
					label += L" ";
					for (int i = 0; i < pyl.count; ++i)
					{
						if (i > 0) label += L", ";
						YieldTypes y = pyl.yields[i].eYield;
						int shown = pyl.yields[i].iAmount;
						int peerMax = isSingle
							? singleMax[y]
							: multiMax[y];
						int ch = GC.getYieldInfo(y).getChar();
						label += CvWString::format(L"(%d/%d %c)",
							shown, peerMax, ch);
					}
					aProfessionButtons.push_back(wtpMakeProfessionButton(kProfessionInfo, label, eLoopProfession, false));
				}
				continue;
			}

			// B) building-only view
			if (showBuild)
			{
				if (workBuilding == NO_BUILDING ||
					kProfessionInfo.getSpecialBuilding() !=
					GC.getBuildingInfo(workBuilding).getSpecialBuildingType())
				{
					continue;
				}
			}

			// C) general-colony view (including free colonist)
			if (!showPlot)
			{
				// collect best amounts city-wide
				std::vector<int> bestAmt(yields.size());
				for (size_t i = 0; i < yields.size(); ++i)
				{
					bestAmt[i] = pCity->getBestYieldsAmountAvailable(
						yields[i], eLoopProfession, pUnit);
				}

				// show only if primary yield > 0
				if (bestAmt[0] > 0)
				{
					++buttonCount;
					CvWString label = kProfessionInfo.getDescription();
					label += L" ";
					for (size_t i = 0; i < yields.size(); ++i)
					{
						if (i > 0) label += L", ";
						int shown = bestAmt[i];
						int peerMax = isSingle
							? singleMax[yields[i]]
							: multiMax[yields[i]];
						int ch = chars[i];
						label += CvWString::format(L"(%d/%d %c)",
							shown, peerMax, ch);
					}
					aProfessionButtons.push_back(wtpMakeProfessionButton(kProfessionInfo, label, eLoopProfession, false));
				}
			}
		}
		// Non-citizen / Europe professions (and “leave city” → PROFESSION_COLONIST)
		else if (!showPlot && !showBuild)
		{
			CvWString txt = kProfessionInfo.getDescription();
			if (bEuropeUnit)
			{
				int cost = pUnit->getEuropeProfessionChangeCost(eLoopProfession);
				if (cost > 0)
					txt += gDLL->getText(
						"TXT_KEY_EUROPE_CHANGE_PROFESSION_COST", cost);
				else if (cost < 0)
					txt += gDLL->getText(
						"TXT_KEY_EUROPE_CHANGE_PROFESSION_REFUND", -cost);
			}
			else
			{
				txt += gDLL->getText("TXT_KEY_PROFESSION_NON_CITIZEN");
			}
			++buttonCount;
			aProfessionButtons.push_back(wtpMakeProfessionButton(kProfessionInfo, txt, eLoopProfession, true));
		}
	}
	std::stable_sort(aProfessionButtons.begin(), aProfessionButtons.end(), wtpProfessionButtonLess);
	for (size_t iButton = 0; iButton < aProfessionButtons.size(); ++iButton)
	{
		gDLL->getInterfaceIFace()->popupAddGenericButton(
			pPopup, aProfessionButtons[iButton].szLabel,
			GC.getProfessionInfo(aProfessionButtons[iButton].eProfession).getButton(),
			// WTP: a button that is not available yet gets an id no profession has: a click on it only closes the popup (see the result handler)
			aProfessionButtons[iButton].bUnavailable ? GC.getNumProfessionInfos() : aProfessionButtons[iButton].eProfession,
			WIDGET_GENERAL);
	}

	// ------------------------------------------------------------------
	// Footer: bail if no choices
	// ------------------------------------------------------------------
	if ((showPlot || showBuild) && buttonCount <= 1)
		return false;

	if (pUnit->canClearSpecialty() &&
		!showPlot && !showBuild && !showNon)
	{
		gDLL->getInterfaceIFace()->popupAddGenericButton(
			pPopup,
			GC.getCommandInfo(COMMAND_CLEAR_SPECIALTY).getDescription(),
			GC.getCommandInfo(COMMAND_CLEAR_SPECIALTY).getButton(),
			-2,
			WIDGET_GENERAL);
	}

	gDLL->getInterfaceIFace()->popupLaunch(
		pPopup, false, POPUPSTATE_IMMEDIATE);
	return true;
}

bool CvDLLButtonPopup::launchCivicOptionPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	CivicOptionTypes eCivicOption = (CivicOptionTypes) info.getData1();

	if (eCivicOption == NO_CIVICOPTION)
	{
		return false;
	}

	PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
	if (ePlayer == NO_PLAYER)
	{
		return false;
	}

	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_CONSTITUTION_POPUP", GC.getCivicOptionInfo(eCivicOption).getTextKeyWide()));

	bool bFoundValid = false;
	for (int iCivic = 0; iCivic < GC.getNumCivicInfos(); ++iCivic)
	{
		CvCivicInfo& kCivicInfo = GC.getCivicInfo((CivicTypes) iCivic);
		if (kCivicInfo.getCivicOptionType() == eCivicOption)
		{
			if (GET_PLAYER(ePlayer).canDoCivics((CivicTypes) iCivic))
			{
				bFoundValid = true;
				CvWStringBuffer szBuffer;
				GAMETEXT.parseCivicInfo(szBuffer, (CivicTypes) iCivic, false, true, false);
				gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, szBuffer.getCString(), kCivicInfo.getButton(), iCivic, WIDGET_GENERAL);
			}
		}
	}

	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_FEAT_ACCOMPLISHED_MORE"), "", -1, WIDGET_GENERAL);

	if (!bFoundValid)
	{
		return false;
	}

	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_IMMEDIATE);

	return true;
}

bool CvDLLButtonPopup::launchTradeRoutesPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
	if (ePlayer == NO_PLAYER)
	{
		return false;
	}

	CvPlayer& kPlayer = GET_PLAYER(ePlayer);
	CvUnit* pUnit = kPlayer.getUnit(info.getData1());
	if (pUnit == NULL)
	{
		return false;
	}

	CvSelectionGroup* pGroup = pUnit->getGroup();
	if (pGroup == NULL)
	{
		return false;
	}

	std::vector< std::pair<int, CvWString> > aTradeRoutes;
	std::vector<CvTradeRoute*> aiRoutes;
	kPlayer.getTradeRoutes(aiRoutes);
	for (uint i = 0; i < aiRoutes.size(); ++i)
	{
		CvTradeRoute* pTradeRoute = aiRoutes[i];
		if (pGroup->canAssignTradeRoute(pTradeRoute->getID(), i != 0))
		{
			CvWString szText = gDLL->getText("TXT_KEY_TRADE_ROUTE_DESCRIPTION", GC.getYieldInfo(pTradeRoute->getYield()).getTextKeyWide(), pTradeRoute->getSourceCityNameKey(), pTradeRoute->getDestinationCityNameKey());
			aTradeRoutes.push_back(std::make_pair(pTradeRoute->getID(), szText));
		}
	}

	if (aTradeRoutes.empty())
	{
		return false;
	}

	for (uint i = 0; i < aTradeRoutes.size(); ++i)
	{
		int iRouteId = aTradeRoutes[i].first;
		gDLL->getInterfaceIFace()->popupCreateCheckBoxes(pPopup, 1, iRouteId, WIDGET_GENERAL, POPUP_LAYOUT_LEFT);
		gDLL->getInterfaceIFace()->popupSetCheckBoxText(pPopup, 0, aTradeRoutes[i].second, iRouteId);
		CvUnit* pUnit = gDLL->getInterfaceIFace()->getHeadSelectedUnit();
		if (pUnit != NULL)
		{
			gDLL->getInterfaceIFace()->popupSetCheckBoxState(pPopup, 0, pGroup->isAssignedTradeRoute(iRouteId), iRouteId);
		}
	}

	gDLL->getInterfaceIFace()->popupLaunch(pPopup, true, POPUPSTATE_IMMEDIATE);

	return true;
}

bool CvDLLButtonPopup::launchYieldImportExportPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
	if (ePlayer == NO_PLAYER)
	{
		return false;
	}

	CvPlayer& kPlayer = GET_PLAYER(ePlayer);

	CvCity* pCity = kPlayer.getCity(info.getData1());
	if (pCity == NULL)
	{
		return false;
	}

	// WTP: the settings are made in an own window (python: wider, with the land / sea checkboxes and the mouse wheel); if it cannot
	// be opened the popup of the game is used as before
	{
		CyArgsList argsList;
		argsList.add(pCity->getID());
		argsList.add(info.getOption1() ? 1 : 0);
		long lOpened = 0;
		gDLL->getPythonIFace()->callFunction(PYScreensModule, "askTradeRouteSetup", argsList.makeFunctionArgs(), &lOpened);
		if (lOpened != 0)
		{
			return false;
		}
	}

	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_POPUP_IMPORT_TITLE", pCity->getNameKey()));

	// auto traderoute - start - Nightinggale
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_IMPORT_CLEAR_ALL").c_str(), NULL, 0);
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_IMPORT_ALL").c_str(), NULL, 1);
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_IMPORT_EXPORT_ALL").c_str(), NULL, 2);
	// auto traderoute - end - Nightinggale
	// WTP: trade route presets (TASK_TRADEROUTE_PRESET): building material, automatic market goods on/off
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_TRADEROUTE_PRESET_BUILD").c_str(), NULL, 3);
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText(pCity->isAutoMarketImport() ? "TXT_KEY_TRADEROUTE_PRESET_MARKET_AUTO_OFF" : "TXT_KEY_TRADEROUTE_PRESET_MARKET_AUTO").c_str(), NULL, 4);


	for (YieldTypes eYield = FIRST_YIELD; eYield < NUM_YIELD_TYPES; ++eYield)
	{
		const CvYieldInfo& kYield = GC.getYieldInfo(eYield);
		if (kYield.isCargo())
		{
			// R&R mod, vetiarvind, max yield import limit - start
			if(info.getOption1()) //if we are in "condensed" mode, show only producing and importing yields
			{
				if(!isYieldSupportedInExportPanelForCity(pCity, eYield))
					continue;
			}
			// R&R mod, vetiarvind, max yield import limit - end

			// transport feeder - start - Nightinggale


			// import
			gDLL->getInterfaceIFace()->popupStartHLayout(pPopup, 0);

			gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, L"", kYield.getButton(), -1, WIDGET_HELP_YIELD, eYield);
			gDLL->getInterfaceIFace()->popupCreateSpinBox(pPopup, eYield, L"", pCity->getImportsLimit(eYield), 10, 0xFFFF, 0);
			gDLL->getInterfaceIFace()->popupCreateCheckBoxes(pPopup, 2, eYield, WIDGET_GENERAL, POPUP_LAYOUT_TOP);
			gDLL->getInterfaceIFace()->popupSetCheckBoxText(pPopup, 0, L"<font=1>" + gDLL->getText("TXT_KEY_POPUP_IMPORT_IMPORT") + L"</font>", eYield, gDLL->getText("TXT_KEY_POPUP_IMPORT_IMPORT_HELP").getWithoutFormatting());
			gDLL->getInterfaceIFace()->popupSetCheckBoxState(pPopup, 0, pCity->isImport(eYield), eYield);
			gDLL->getInterfaceIFace()->popupSetCheckBoxState(pPopup, 1, pCity->getImportsMaintain(eYield), eYield);
			gDLL->getInterfaceIFace()->popupSetCheckBoxText(pPopup, 1, L"<font=1>" + gDLL->getText("TXT_KEY_POPUP_IMPORT_FEEDER") + L"</font>", eYield, gDLL->getText("TXT_KEY_POPUP_IMPORT_FEEDER_HELP").getWithoutFormatting());
			gDLL->getInterfaceIFace()->popupEndLayout(pPopup);

			// export
			YieldTypes eExportYield = eYield + NUM_YIELD_TYPES;

			gDLL->getInterfaceIFace()->popupStartHLayout(pPopup, 0);

			gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, L"", kYield.getButton(), -1, WIDGET_HELP_YIELD, eYield);
			gDLL->getInterfaceIFace()->popupCreateSpinBox(pPopup, eExportYield, L"", pCity->getMaintainLevel(eYield), 10, 0xFFFF, 0);
			gDLL->getInterfaceIFace()->popupCreateCheckBoxes(pPopup, 2, eExportYield, WIDGET_GENERAL, POPUP_LAYOUT_TOP);
			gDLL->getInterfaceIFace()->popupSetCheckBoxText(pPopup, 0, L"<font=1>" + gDLL->getText("TXT_KEY_POPUP_IMPORT_EXPORT") + L"</font>", eExportYield, gDLL->getText("TXT_KEY_POPUP_IMPORT_EXPORT_HELP").getWithoutFormatting());
			gDLL->getInterfaceIFace()->popupSetCheckBoxState(pPopup, 0, pCity->isExport(eYield), eExportYield);
			gDLL->getInterfaceIFace()->popupSetCheckBoxState(pPopup, 1, pCity->isAutoExport(eYield), eExportYield);
			gDLL->getInterfaceIFace()->popupSetCheckBoxText(pPopup, 1, L"<font=1>" + gDLL->getText("TXT_KEY_POPUP_IMPORT_AUTO_EXPORT") + L"</font>", eExportYield, gDLL->getText("TXT_KEY_POPUP_IMPORT_AUTO_EXPORT_HELP").getWithoutFormatting());
			gDLL->getInterfaceIFace()->popupEndLayout(pPopup);
			// R&R mod, vetiarvind, max yield import limit - end
		}
	}

	gDLL->getInterfaceIFace()->popupLaunch(pPopup, true, POPUPSTATE_IMMEDIATE);

	return true;
}

// Teacher List - start - Nightinggale
bool CvDLLButtonPopup::launchTeacherListPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
	if (ePlayer == NO_PLAYER)
	{
		return false;
	}

	CvPlayer& kPlayer = GET_PLAYER(ePlayer);
	CvCity* pCity = kPlayer.getCity(info.getData1());
	if (pCity == NULL)
	{
		return false;
	}

	if (pCity->NBMOD_GetCityTeachLevel())
	{
		gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_EDIT_TEACHER_LIST_POPUP_TEXT", pCity->getNameKey()));
		gDLL->getInterfaceIFace()->popupStartHLayout(pPopup, 0);
		gDLL->getInterfaceIFace()->popupCreateCheckBoxes(pPopup, 1, 1, WIDGET_GENERAL, POPUP_LAYOUT_TOP);
		gDLL->getInterfaceIFace()->popupSetCheckBoxText(pPopup, 0, gDLL->getText("TXT_KEY_EDIT_TEACHER_LIST_POPUP_RESET_ALL_TEXT"), 1, gDLL->getText("TXT_KEY_EDIT_TEACHER_LIST_POPUP_RESET_ALL_HELP").getWithoutFormatting());
		gDLL->getInterfaceIFace()->popupEndLayout(pPopup);
		for (UnitClassTypes eUnitClass = FIRST_UNITCLASS; eUnitClass < NUM_UNITCLASS_TYPES; ++eUnitClass)
		{
			UnitTypes eUnit = GC.getCivilizationInfo(kPlayer.getCivilizationType()).getCivilizationUnits(eUnitClass);
			if (eUnit == NO_UNIT) continue; // Unitclass not used by civ

			CvUnitInfo& kUnit = GC.getUnitInfo(eUnit);

			if (kUnit.NBMOD_GetTeachLevel() < 1 || kUnit.NBMOD_GetTeachLevel() > pCity->NBMOD_GetCityTeachLevel()) continue;
			// Skip units which are not intended to be meaningful teachable professions
			if (kUnit.getTeacherWeight() <= 0) continue;

			int iPrice = pCity->getSpecialistTuition(eUnit);

			gDLL->getInterfaceIFace()->popupStartHLayout(pPopup, 0);
			gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, L"", kUnit.getButton(), -1, WIDGET_HELP_TEACHER_UNIT, eUnit);
			if (iPrice >= 0)
			{
				gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, CvWString::format(L" %d%c", iPrice, GC.getSymbolID(GOLD_CHAR)));
				gDLL->getInterfaceIFace()->popupCreateCheckBoxes(pPopup, 1, eUnit, WIDGET_GENERAL, POPUP_LAYOUT_TOP);
				gDLL->getInterfaceIFace()->popupSetCheckBoxText(pPopup, 0, gDLL->getText("TXT_KEY_EDIT_TEACHER_LIST_POPUP_REPEAT_TEXT"), eUnit, gDLL->getText("TXT_KEY_EDIT_TEACHER_LIST_POPUP_REPEAT_HELP").getWithoutFormatting());
				gDLL->getInterfaceIFace()->popupSetCheckBoxState(pPopup, 0, pCity->getOrderedStudentsRepeat(eUnit), eUnit);
				gDLL->getInterfaceIFace()->popupCreateSpinBox(pPopup, eUnit, L"", pCity->getOrderedStudents(eUnit), 1, 50, 0);
			} else {
				gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_EDIT_TEACHER_LIST_NO_TEACHER", kUnit.getDescription()));
			}
			gDLL->getInterfaceIFace()->popupEndLayout(pPopup);
		}
	} else {
		// Colony has no school
		gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_EDIT_TEACHER_LIST_POPUP_NO_SCHOOL_TEXT", pCity->getNameKey()));
	}
	gDLL->getInterfaceIFace()->popupLaunch(pPopup, true, POPUPSTATE_IMMEDIATE);

	return true;
}
// Teacher List - end - Nightinggale

// expert queue - start
// Education popup -> "select from the expert queue": every queued expert this school can teach and the
// player can afford, ignoring the school's level and travel limits. data1 = school city, data2 = student.
bool CvDLLButtonPopup::launchExpertQueuePickPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	const PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
	if (ePlayer == NO_PLAYER)
	{
		return false;
	}
	const CvPlayer& kPlayer = GET_PLAYER(ePlayer);
	const CvCity* pCity = kPlayer.getCity(info.getData1());
	if (pCity == NULL || pCity->getPopulationUnitById(info.getData2()) == NULL)
	{
		return false;
	}

	gDLL->getInterfaceIFace()->popupSetHeaderString(pPopup, gDLL->getText("TXT_KEY_EXPERT_QUEUE_PICK_HEADER", pCity->getNameKey()), DLL_FONT_LEFT_JUSTIFY);

	int iNumOptions = 0;
	for (int i = 0; i < kPlayer.getExpertQueueSize(); ++i)
	{
		const CvPlayer::ExpertQueueEntry& kEntry = kPlayer.getExpertQueueEntry(i);
		const int iPrice = pCity->getSpecialistTuition(kEntry.eUnit);
		if (iPrice < 0 || iPrice > kPlayer.getGold() || !kPlayer.isExpertQueueEntryForSchool(i, pCity->getID()))
		{
			continue; // (an entry that is bound to the school of another city is not offered here)
		}
		const CvUnitInfo& kUnit = GC.getUnitInfo(kEntry.eUnit);
		CvWString szText = CvWString::format(L"%d. %s", i + 1, kUnit.getDescription());
		const CvCity* pTarget = (kEntry.iCityID != -1) ? kPlayer.getCity(kEntry.iCityID) : NULL;
		if (pTarget != NULL)
		{
			szText += CvWString::format(L" -> %s", pTarget->getName().GetCString());
			if (kEntry.eProfession != NO_PROFESSION)
			{
				szText += CvWString::format(L" (%s)", GC.getProfessionInfo(kEntry.eProfession).getDescription());
			}
		}
		if (iPrice > 0)
		{
			szText += CvWString::format(L" (%d%c)", iPrice, GC.getSymbolID(GOLD_CHAR));
		}
		gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, szText, kUnit.getButton(), kEntry.iID, WIDGET_PEDIA_JUMP_TO_UNIT, kEntry.eUnit, 1, true, POPUP_LAYOUT_STRETCH, DLL_FONT_LEFT_JUSTIFY);
		++iNumOptions;
	}

	if (iNumOptions == 0)
	{
		gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_EXPERT_QUEUE_PICK_NONE"));
	}

	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_EXPERT_QUEUE_PICK_BACK"), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CANCEL")->getPath(), MAX_INT, WIDGET_GENERAL, -1, -1);
	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_IMMEDIATE);
	return true;
}

// Request experts for one job spot of a city: a building (data2) or a field plot (data3).
// One row per job possible there, with a spinner for how many experts are queued for it.
// WTP: quick menu of a job (right click on a citizen or a free job spot in the city screen): per expert for the spot "Train" (any school)
// and "Buy in Europe" (with the price), below a checkbox "Prioritize" (the entry goes to the front of the queue) and "Details..." (the
// popup with the spinners, CvPopupInfo option 1). Button ID: 2 * key + 1 for Europe, key = profession or NUM_PROFESSION_TYPES + unit (no job).
static const int EXPERT_QUEUE_DETAILS_BUTTON = 100000;
static const int EXPERT_QUEUE_PRIORITY_GROUP = 1; // checkbox group of "Prioritize"

// "Weaver: (wool) -> (cloth)": the job without its "(Hemp)"-style suffix, the yields after it tell such jobs apart
static CvWString getExpertQueueJobText(const CvProfessionInfo& kProfession)
{
	CvWString szName = kProfession.getDescription();
	const std::wstring::size_type iParenthesis = szName.find(L" (");
	if (iParenthesis != std::wstring::npos && iParenthesis > 0)
	{
		szName = szName.substr(0, iParenthesis);
	}
	CvWString szText = szName + L":";
	for (int i = 0; i < kProfession.getNumYieldsConsumed(); ++i)
	{
		const YieldTypes eYield = (YieldTypes)kProfession.getYieldsConsumed(i);
		if (eYield != NO_YIELD)
		{
			szText += CvWString::format(L" %c", GC.getYieldInfo(eYield).getChar());
		}
	}
	if (kProfession.getNumYieldsConsumed() > 0)
	{
		szText += L" ->";
	}
	for (int i = 0; i < kProfession.getNumYieldsProduced(); ++i)
	{
		const YieldTypes eYield = (YieldTypes)kProfession.getYieldsProduced(i);
		if (eYield != NO_YIELD)
		{
			szText += CvWString::format(L" %c", GC.getYieldInfo(eYield).getChar());
		}
	}
	return szText;
}

// The experts the spot can take: (profession, its expert) for the jobs of the spot, (NO_PROFESSION, unit) for the experts without a job
// of a building (school: soldiers, pioneers, ...; stockade/fort: military experts)
static void getExpertQueueSpotOptions(const CvPlayer& kPlayer, const CvCity& kCity, BuildingTypes eBuilding, const CvPlot* pPlot, std::vector<std::pair<ProfessionTypes, UnitTypes> >& aOptions)
{
	const CvCivilizationInfo& kCiv = GC.getCivilizationInfo(kPlayer.getCivilizationType());
	std::vector<ProfessionTypes> aeSortedProfessions;
	getExpertQueueSortedProfessions(kPlayer, aeSortedProfessions);
	for (uint iSorted = 0; iSorted < aeSortedProfessions.size(); ++iSorted)
	{
		const ProfessionTypes eProfession = aeSortedProfessions[iSorted];
		const CvProfessionInfo& kProfession = GC.getProfessionInfo(eProfession);
		if (!kProfession.isCitizen() || !kCiv.isValidProfession(eProfession))
		{
			continue;
		}
		const UnitTypes eExpert = kPlayer.getExpertUnitForProfession(eProfession);
		if (eExpert == NO_UNIT || !kPlayer.isProfessionValid(eProfession, eExpert) || !kPlayer.isExpertQueueTeachable(eExpert))
		{
			continue;
		}
		if (pPlot == NULL)
		{
			if (kProfession.isWorkPlot() || kProfession.getSpecialBuilding() != GC.getBuildingInfo(eBuilding).getSpecialBuildingType())
			{
				continue;
			}
		}
		else
		{
			if (!kProfession.isWorkPlot() || kProfession.isWater() != pPlot->isWater() || kProfession.getNumYieldsProduced() <= 0)
			{
				continue;
			}
			const YieldTypes eYield = (YieldTypes)kProfession.getYieldsProduced(0);
			if (eYield == NO_YIELD || pPlot->calculatePotentialYield(eYield, kPlayer.getID(), pPlot->getImprovementType(), false, pPlot->getRouteType(), eExpert, true) <= 0)
			{
				continue;
			}
		}
		aOptions.push_back(std::make_pair(eProfession, eExpert));
	}
	if (pPlot == NULL)
	{
		std::vector<UnitTypes> aeSortedUnits;
		getExpertQueueSortedUnits(aeSortedUnits);
		for (uint iSorted = 0; iSorted < aeSortedUnits.size(); ++iSorted)
		{
			if (kPlayer.isExpertQueueFreeUnitForBuilding(aeSortedUnits[iSorted], eBuilding))
			{
				aOptions.push_back(std::make_pair(NO_PROFESSION, aeSortedUnits[iSorted]));
			}
		}
	}
}

static bool launchExpertQueueQuickMenu(CvPopup* pPopup, CvPopupInfo& info, const CvPlayer& kPlayer, const CvCity& kCity, BuildingTypes eBuilding, const CvPlot* pPlot, int iCityPlot)
{
	std::vector<std::pair<ProfessionTypes, UnitTypes> > aOptions;
	getExpertQueueSpotOptions(kPlayer, kCity, eBuilding, pPlot, aOptions);
	const bool bEuropeTrade = kPlayer.canTradeWithEurope();
	for (uint i = 0; i < aOptions.size(); ++i)
	{
		const ProfessionTypes eProfession = aOptions[i].first;
		const UnitTypes eExpert = aOptions[i].second;
		const int iKey = (eProfession != NO_PROFESSION) ? (int)eProfession : NUM_PROFESSION_TYPES + (int)eExpert;
		CvWString szText = (eProfession != NO_PROFESSION) ? getExpertQueueJobText(GC.getProfessionInfo(eProfession)) : CvWString(GC.getUnitInfo(eExpert).getDescription());
		// experts already on their way to this spot (school and Europe)
		int iQueued = 0;
		for (int j = 0; j < kPlayer.getExpertQueueSize(); ++j)
		{
			const CvPlayer::ExpertQueueEntry& kEntry = kPlayer.getExpertQueueEntry(j);
			if (kEntry.iCityID == kCity.getID() && (eProfession != NO_PROFESSION ? (kEntry.eProfession == eProfession && kEntry.iCityPlot == ((pPlot != NULL) ? iCityPlot : -1))
				: (kEntry.eProfession == NO_PROFESSION && kEntry.eUnit == eExpert)))
			{
				++iQueued;
			}
		}
		if (iQueued > 0)
		{
			szText += L" " + gDLL->getText("TXT_KEY_EXPERT_QUEUE_QUICK_QUEUED", iQueued);
		}
		const bool bTrainable = kCity.canTeach(eExpert) || kPlayer.isExpertQueueUnitTrainable(eExpert);
		// (Europe sells experts for a job only: those without a job are not bought)
		const int iPrice = (eProfession != NO_PROFESSION && bEuropeTrade) ? kPlayer.getEuropeUnitBuyPrice(eExpert) : -1; // (the price now, with the rise by earlier purchases)

		// one line: [expert icon] [job] [Train] [Buy in Europe (price)]
		gDLL->getInterfaceIFace()->popupStartHLayout(pPopup, 0);
		gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, L"", GC.getUnitInfo(eExpert).getButton(), -1, WIDGET_EXPERT_QUEUE, eExpert, 10 + kCity.getID());
		gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, (bTrainable || iPrice >= 0) ? szText : gDLL->getText("TXT_KEY_EXPERT_QUEUE_GREY", szText.GetCString()));
		if (bTrainable)
		{
			gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_EXPERT_QUEUE_QUICK_TRAIN"), NULL, 2 * iKey, WIDGET_GENERAL, -1, -1);
		}
		if (iPrice >= 0)
		{
			gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_EXPERT_QUEUE_QUICK_BUY", iPrice), NULL, 2 * iKey + 1, WIDGET_GENERAL, -1, -1);
		}
		gDLL->getInterfaceIFace()->popupEndLayout(pPopup);
	}
	if (aOptions.empty())
	{
		gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_EXPERT_QUEUE_JOB_POPUP_NONE"));
	}
	else
	{
		gDLL->getInterfaceIFace()->popupCreateCheckBoxes(pPopup, 1, EXPERT_QUEUE_PRIORITY_GROUP);
		gDLL->getInterfaceIFace()->popupSetCheckBoxText(pPopup, 0, gDLL->getText("TXT_KEY_EXPERT_QUEUE_QUICK_PRIORITIZE"), EXPERT_QUEUE_PRIORITY_GROUP, gDLL->getText("TXT_KEY_EXPERT_QUEUE_QUICK_PRIORITIZE_HELP"));
	}
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_EXPERT_QUEUE_QUICK_DETAILS"), NULL, EXPERT_QUEUE_DETAILS_BUTTON, WIDGET_GENERAL, -1, -1);
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_CANCEL"), NULL, -1, WIDGET_GENERAL, -1, -1);
	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_IMMEDIATE);
	return true;
}

// The answer of the quick menu: one entry for the expert clicked (prioritized: at the front), or the popup with the spinners
static void handleExpertQueueQuickMenu(PopupReturn* pPopupReturn, CvPopupInfo& info)
{
	const PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
	const int iButton = pPopupReturn->getButtonClicked();
	if (iButton == EXPERT_QUEUE_DETAILS_BUTTON)
	{
		CvPopupInfo* pDetails = new CvPopupInfo(BUTTONPOPUP_EXPERT_QUEUE_JOB, info.getData1(), info.getData2(), info.getData3(), 0, true);
		gDLL->getInterfaceIFace()->addPopup(pDetails, ePlayer, true, true);
		return;
	}
	if (iButton < 0 || iButton >= 2 * (NUM_PROFESSION_TYPES + NUM_UNIT_TYPES))
	{
		return;
	}
	const bool bEurope = (iButton % 2) == 1;
	const int iKey = iButton / 2;
	const bool bFront = (pPopupReturn->getCheckboxBitfield(EXPERT_QUEUE_PRIORITY_GROUP) & 0x01) != 0;
	const int iFlags = (bEurope ? CvPlayer::EXPERT_QUEUE_EUROPE_FLAG : 0) + (bFront ? CvPlayer::EXPERT_QUEUE_FRONT_FLAG : 0);
	const int iCityPlot = info.getData3(); // -1 for building jobs
	if (iKey < NUM_PROFESSION_TYPES)
	{
		// iData3 = city plot index + 1 (0 = any spot of the building) plus the flags (see CvPlayer::doAction, PLAYER_ACTION_EXPERT_QUEUE_ADD)
		gDLL->sendPlayerAction(ePlayer, PLAYER_ACTION_EXPERT_QUEUE_ADD, info.getData1(), iKey, std::max(0, iCityPlot + 1) + iFlags);
	}
	else if (!bEurope)
	{
		gDLL->sendPlayerAction(ePlayer, PLAYER_ACTION_EXPERT_QUEUE_ADD_FREE, iKey - NUM_PROFESSION_TYPES, info.getData1(), iFlags);
	}
}

bool CvDLLButtonPopup::launchExpertQueueJobPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	const PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
	if (ePlayer == NO_PLAYER)
	{
		return false;
	}
	const CvPlayer& kPlayer = GET_PLAYER(ePlayer);
	const CvCity* pCity = kPlayer.getCity(info.getData1());
	if (pCity == NULL || !kPlayer.isHuman())
	{
		return false;
	}

	const BuildingTypes eBuilding = (BuildingTypes)info.getData2();
	const int iCityPlot = info.getData3();
	const CvPlot* pPlot = NULL;
	int iMaxPerJob = 1;
	CvWString szPlace;
	if (eBuilding > NO_BUILDING && eBuilding < NUM_BUILDING_TYPES)
	{
		iMaxPerJob = std::max(1, GC.getBuildingInfo(eBuilding).getMaxWorkers());
		szPlace = GC.getBuildingInfo(eBuilding).getDescription();
	}
	else if (iCityPlot > CITY_HOME_PLOT && iCityPlot < NUM_CITY_PLOTS)
	{
		pPlot = pCity->getCityIndexPlot((CityPlotTypes)iCityPlot);
		if (pPlot == NULL)
		{
			return false;
		}
		szPlace = gDLL->getText("TXT_KEY_EXPERT_QUEUE_JOB_POPUP_FIELD");
	}
	else
	{
		return false;
	}

	gDLL->getInterfaceIFace()->popupSetHeaderString(pPopup, gDLL->getText("TXT_KEY_EXPERT_QUEUE_JOB_POPUP_HEADER", szPlace.GetCString(), pCity->getNameKey()), DLL_FONT_LEFT_JUSTIFY);
	// WTP: the right click opens the quick menu; its "Details..." opens this popup with the spinners (option 1)
	if (!info.getOption1())
	{
		return launchExpertQueueQuickMenu(pPopup, info, kPlayer, *pCity, eBuilding, pPlot, iCityPlot);
	}
	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_EXPERT_QUEUE_JOB_POPUP_BODY"));

	// button at the top: switch between the school of this city and the schools of all cities (the popup opens again, the settings made so far are kept)
	const bool bEurope = (s_iExpertQueueMode == EXPERT_QUEUE_MODE_EUROPE);
	const bool bAllSchools = (s_iExpertQueueMode == EXPERT_QUEUE_MODE_ALL);
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText(bEurope ? "TXT_KEY_EXPERT_QUEUE_MODE_EUROPE" : (bAllSchools ? "TXT_KEY_EXPERT_QUEUE_MODE_ALL" : "TXT_KEY_EXPERT_QUEUE_MODE_CITY")).c_str(), NULL, EXPERT_QUEUE_TOGGLE_BUTTON, WIDGET_GENERAL, EXPERT_QUEUE_TOGGLE_BUTTON, 0, true, POPUP_LAYOUT_STRETCH, DLL_FONT_CENTER_JUSTIFY);

	// highest number of rows the popup can have: every expert that can be set here (for the highest number of the rank spinners)
	int iRowBound = 0;
	for (UnitTypes eBoundUnit = FIRST_UNIT; eBoundUnit < NUM_UNIT_TYPES; ++eBoundUnit)
	{
		if (kPlayer.isExpertQueueTeachable(eBoundUnit) && (pCity->canTeach(eBoundUnit) || (bAllSchools && kPlayer.isExpertQueueUnitTrainable(eBoundUnit))))
		{
			++iRowBound;
		}
	}

	const CvCivilizationInfo& kCiv = GC.getCivilizationInfo(kPlayer.getCivilizationType());
	int iNumJobs = 0;
	std::vector<bool> abListed(NUM_UNIT_TYPES, false); // experts of the first section: not offered again below
	// first section: what this place needs (the jobs that are possible here, at the school / stockade / fort the experts without a job)
	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_EXPERT_QUEUE_SECTION_HERE"));
	std::vector<ProfessionTypes> aeSortedProfessions;
	getExpertQueueSortedProfessions(kPlayer, aeSortedProfessions);
	std::vector<UnitTypes> aeSortedUnits;
	getExpertQueueSortedUnits(aeSortedUnits);
	for (uint iSortedProfession = 0; iSortedProfession < aeSortedProfessions.size(); ++iSortedProfession)
	{
		const ProfessionTypes eProfession = aeSortedProfessions[iSortedProfession];
		const CvProfessionInfo& kProfession = GC.getProfessionInfo(eProfession);
		if (!kProfession.isCitizen() || !kCiv.isValidProfession(eProfession))
		{
			continue;
		}
		const UnitTypes eExpert = kPlayer.getExpertUnitForProfession(eProfession);
		if (eExpert == NO_UNIT || !kPlayer.isProfessionValid(eProfession, eExpert))
		{
			continue;
		}
		if (pPlot == NULL)
		{
			if (kProfession.isWorkPlot() || kProfession.getSpecialBuilding() != GC.getBuildingInfo(eBuilding).getSpecialBuildingType())
			{
				continue;
			}
		}
		else
		{
			if (!kProfession.isWorkPlot() || kProfession.isWater() != pPlot->isWater() || kProfession.getNumYieldsProduced() <= 0)
			{
				continue;
			}
			const YieldTypes eYield = (YieldTypes)kProfession.getYieldsProduced(0);
			if (eYield == NO_YIELD || pPlot->calculatePotentialYield(eYield, ePlayer, pPlot->getImprovementType(), false, pPlot->getRouteType(), eExpert, true) <= 0)
			{
				continue;
			}
		}

		// job name without the "(Hemp)"-style suffix; the yields after it tell such jobs apart
		CvWString szName = kProfession.getDescription();
		const std::wstring::size_type iParenthesis = szName.find(L" (");
		if (iParenthesis != std::wstring::npos && iParenthesis > 0)
		{
			szName = szName.substr(0, iParenthesis);
		}
		// "Weaver: (wool) -> (cloth)"
		CvWString szText = szName + L":";
		for (int i = 0; i < kProfession.getNumYieldsConsumed(); ++i)
		{
			const YieldTypes eYield = (YieldTypes)kProfession.getYieldsConsumed(i);
			if (eYield != NO_YIELD)
			{
				szText += CvWString::format(L" %c", GC.getYieldInfo(eYield).getChar());
			}
		}
		if (kProfession.getNumYieldsConsumed() > 0)
		{
			szText += L" ->";
		}
		for (int i = 0; i < kProfession.getNumYieldsProduced(); ++i)
		{
			const YieldTypes eYield = (YieldTypes)kProfession.getYieldsProduced(i);
			if (eYield != NO_YIELD)
			{
				szText += CvWString::format(L" %c", GC.getYieldInfo(eYield).getChar());
			}
		}

		const int iQueued = kPlayer.countExpertQueueEntries(pCity->getID(), eProfession, (pPlot != NULL) ? iCityPlot : -1,
			bEurope ? CvPlayer::EXPERT_QUEUE_SOURCE_EUROPE : CvPlayer::EXPERT_QUEUE_SOURCE_SCHOOL);
		abListed[eExpert] = true;

		// one line per job: [expert icon] [job: input -> output] [number]. The popup width is fixed,
		// so the text must stay short (the expert name in front of it made it too long and clipped it).
		gDLL->getInterfaceIFace()->popupStartHLayout(pPopup, 0);
		// WIDGET_EXPERT_QUEUE with data2 = 10 + city ID: the tooltip lists the equipment the expert needs for active service and where he can be trained (a click does nothing)
		gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, L"", GC.getUnitInfo(eExpert).getButton(), -1, WIDGET_EXPERT_QUEUE, eExpert, 10 + pCity->getID());
		// Europe: Europe sells the expert (the price in the row)
		const int iEuropePrice = bEurope && kPlayer.canTradeWithEurope() ? kPlayer.getEuropeUnitBuyPrice(eExpert) : -1; // (the price now, with the rise by earlier purchases)
		const bool bTrainable = bEurope ? iEuropePrice >= 0 : (pCity->canTeach(eExpert) || (bAllSchools && kPlayer.isExpertQueueUnitTrainable(eExpert)));
		if (iEuropePrice >= 0)
		{
			szText += CvWString::format(L" (%d%c)", iEuropePrice, GC.getSymbolID(GOLD_CHAR));
		}
		if (bTrainable || iQueued > 0)
		{
			// (a grey row that has experts queued, e.g. set in the mode of all schools, keeps its spinners: they can still be taken back)
			gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, bTrainable ? szText : gDLL->getText("TXT_KEY_EXPERT_QUEUE_GREY", szText.GetCString()));
			gDLL->getInterfaceIFace()->popupCreateSpinBox(pPopup, expertQueueCountSpinner(eProfession, NO_UNIT), L"", iQueued, 1, bTrainable ? std::max(iMaxPerJob, iQueued) : iQueued, 0);
			if (!bEurope) // (Europe: bought in the order of the queue, no rank)
			{
				addExpertQueuePrioritySpinner(pPopup, kPlayer, pCity->getID(), eProfession, NO_UNIT, (pPlot != NULL) ? iCityPlot : -1, eExpert, iRowBound, !bAllSchools);
			}
		}
		else
		{
			// the school of this city cannot train this expert and none is queued: grey, no spinners (the handler leaves a row without spinners alone)
			gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_EXPERT_QUEUE_GREY", szText.GetCString()));
		}
		gDLL->getInterfaceIFace()->popupEndLayout(pPopup);
		++iNumJobs;
	}

	// school: experts without a job (soldiers, pioneers, scouts, ...); stockade/fort: military experts.
	// They only get a go-to order to this colony. (Europe: only experts for a job are bought)
	if (pPlot == NULL && !bEurope)
	{
		for (uint iSortedUnit = 0; iSortedUnit < aeSortedUnits.size(); ++iSortedUnit)
		{
			const UnitTypes eUnit = aeSortedUnits[iSortedUnit];
			if (!kPlayer.isExpertQueueFreeUnitForBuilding(eUnit, eBuilding))
			{
				continue;
			}
			int iQueued = 0;
			for (int i = 0; i < kPlayer.getExpertQueueSize(); ++i)
			{
				const CvPlayer::ExpertQueueEntry& kEntry = kPlayer.getExpertQueueEntry(i);
				if (kEntry.iCityID == pCity->getID() && kEntry.eProfession == NO_PROFESSION && kEntry.eUnit == eUnit)
				{
					++iQueued;
				}
			}
			// one line: [unit icon] [unit name] [number]
			gDLL->getInterfaceIFace()->popupStartHLayout(pPopup, 0);
			gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, L"", GC.getUnitInfo(eUnit).getButton(), -1, WIDGET_EXPERT_QUEUE, eUnit, 10 + pCity->getID());
			const bool bTrainableFree = (pCity->canTeach(eUnit) || (bAllSchools && kPlayer.isExpertQueueUnitTrainable(eUnit)));
			if (bTrainableFree || iQueued > 0)
			{
				// (spinners stay for queued experts of a grey row, so that they can be taken back)
				gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, bTrainableFree ? CvWString(GC.getUnitInfo(eUnit).getDescription()) : gDLL->getText("TXT_KEY_EXPERT_QUEUE_GREY", GC.getUnitInfo(eUnit).getDescription()));
				gDLL->getInterfaceIFace()->popupCreateSpinBox(pPopup, expertQueueCountSpinner(NO_PROFESSION, eUnit), L"", iQueued, 1, bTrainableFree ? std::max(9, iQueued) : iQueued, 0);
				addExpertQueuePrioritySpinner(pPopup, kPlayer, pCity->getID(), NO_PROFESSION, eUnit, -1, eUnit, iRowBound, !bAllSchools);
			}
			else
			{
				gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_EXPERT_QUEUE_GREY", GC.getUnitInfo(eUnit).getDescription()));
			}
			gDLL->getInterfaceIFace()->popupEndLayout(pPopup);
			abListed[eUnit] = true;
			++iNumJobs;
		}
	}

	if (iNumJobs == 0)
	{
		gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_EXPERT_QUEUE_JOB_POPUP_NONE"));
	}

	// second section: every other expert the school of this city can teach (no fixed job: the expert walks to this colony and the player assigns it);
	// third section, grey and without a number to set: experts the school of this city cannot teach
	for (int iSection = 0; iSection < 2 && !bEurope; ++iSection)
	{
		const bool bAvailable = (iSection == 0);
		bool bHeader = false;
		for (uint iSortedUnit = 0; iSortedUnit < aeSortedUnits.size(); ++iSortedUnit)
		{
			const UnitTypes eUnit = aeSortedUnits[iSortedUnit];
			if (abListed[eUnit] || !kPlayer.isExpertQueueTeachable(eUnit) || (pCity->canTeach(eUnit) || (bAllSchools && kPlayer.isExpertQueueUnitTrainable(eUnit))) != bAvailable)
			{
				continue;
			}
			if (!bHeader)
			{
				gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText(bAvailable ? (bAllSchools ? "TXT_KEY_EXPERT_QUEUE_SECTION_OTHER_ALL" : "TXT_KEY_EXPERT_QUEUE_SECTION_OTHER") : (bAllSchools ? "TXT_KEY_EXPERT_QUEUE_SECTION_LOCKED_ALL" : "TXT_KEY_EXPERT_QUEUE_SECTION_LOCKED")));
				bHeader = true;
			}
			gDLL->getInterfaceIFace()->popupStartHLayout(pPopup, 0);
			gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, L"", GC.getUnitInfo(eUnit).getButton(), -1, WIDGET_EXPERT_QUEUE, eUnit, 10 + pCity->getID());
			int iQueued = 0;
			for (int i = 0; i < kPlayer.getExpertQueueSize(); ++i)
			{
				const CvPlayer::ExpertQueueEntry& kEntry = kPlayer.getExpertQueueEntry(i);
				if (kEntry.iCityID == pCity->getID() && kEntry.eProfession == NO_PROFESSION && kEntry.eUnit == eUnit)
				{
					++iQueued;
				}
			}
			if (bAvailable || iQueued > 0)
			{
				// (spinners stay for queued experts of a grey row, so that they can be taken back)
				gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, bAvailable ? CvWString(GC.getUnitInfo(eUnit).getDescription()) : gDLL->getText("TXT_KEY_EXPERT_QUEUE_GREY", GC.getUnitInfo(eUnit).getDescription()));
				gDLL->getInterfaceIFace()->popupCreateSpinBox(pPopup, expertQueueCountSpinner(NO_PROFESSION, eUnit), L"", iQueued, 1, bAvailable ? std::max(9, iQueued) : iQueued, 0);
				addExpertQueuePrioritySpinner(pPopup, kPlayer, pCity->getID(), NO_PROFESSION, eUnit, -1, eUnit, iRowBound, !bAllSchools);
			}
			else
			{
				// no spinner: the handler leaves entries without a spinner alone
				gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_EXPERT_QUEUE_GREY", GC.getUnitInfo(eUnit).getDescription()));
			}
			gDLL->getInterfaceIFace()->popupEndLayout(pPopup);
		}
	}

	gDLL->getInterfaceIFace()->popupLaunch(pPopup, true, POPUPSTATE_IMMEDIATE);
	return true;
}
// expert queue - end

// R&R, Robert Surcouf, Custom House Popup-Screen START
bool CvDLLButtonPopup::launchCustomHousePopup(CvPopup* pPopup, CvPopupInfo &info)
{
	PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
	if (ePlayer == NO_PLAYER)
	{
		return false;
	}

	CvPlayer& kPlayer = GET_PLAYER(ePlayer);

	CvCity* pCity = kPlayer.getCity(info.getData1());
	if (pCity == NULL)
	{
		return false;
	}

	if (!pCity->getHasUnlockedStorageLossTradeSettings())
	{
		gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_CUSTOM_HOUSE_NOT_BUILT_YET_POPUP_TEXT", pCity->getNameKey()));
	}
	else
	{
		gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_CUSTOM_HOUSE_POPUP_TEXT", pCity->getNameKey()));
	}

	for (int iYield = 0; iYield < NUM_YIELD_TYPES; ++iYield)
	{
		YieldTypes eYield = (YieldTypes) iYield;
		CvYieldInfo& kYield = GC.getYieldInfo(eYield);
		// R&R, ray, finishing Custom House Screen
		if (kYield.isCargo())
		{
			// ray, making special storage capacity rules for Yields XML configurable
			// if (eYield == YIELD_FOOD || eYield == YIELD_LUMBER || eYield == YIELD_STONE)
			if (GC.getYieldInfo(eYield).isIgnoredForStorageCapacity())
			{
				// Write never sell
				gDLL->getInterfaceIFace()->popupStartHLayout(pPopup, 0);
				gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, L"", kYield.getButton(), -1, WIDGET_HELP_YIELD, iYield);
				gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_POPUP_NEVER_SELL"));
				gDLL->getInterfaceIFace()->popupEndLayout(pPopup);

				// disabled the full line. TODO figure out how we want to display this for a permanent solution.
				/*
				gDLL->getInterfaceIFace()->popupStartHLayout(pPopup, 0);
				gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, L"", kYield.getButton(), -1, WIDGET_HELP_YIELD, iYield);
				gDLL->getInterfaceIFace()->popupCreateCheckBoxes(pPopup, 1, iYield, WIDGET_GENERAL, POPUP_LAYOUT_TOP);
				gDLL->getInterfaceIFace()->popupSetCheckBoxText(pPopup, 0, gDLL->getText("TXT_KEY_POPUP_NEVER_SELL"), iYield);
				// R&R, ray, finishing Custom House Screen
				gDLL->getInterfaceIFace()->popupSetCheckBoxState(pPopup, 0, true, iYield);
				gDLL->getInterfaceIFace()->popupCreateSpinBox(pPopup, iYield, L"", pCity->getCustomHouseSellThreshold(eYield), 10, 999, 0);
				gDLL->getInterfaceIFace()->popupEndLayout(pPopup);
				*/
			}
			else
			{
				gDLL->getInterfaceIFace()->popupStartHLayout(pPopup, 0);
				gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, L"", kYield.getButton(), -1, WIDGET_HELP_YIELD, iYield);
				gDLL->getInterfaceIFace()->popupCreateCheckBoxes(pPopup, 1, iYield, WIDGET_GENERAL, POPUP_LAYOUT_TOP);
				gDLL->getInterfaceIFace()->popupSetCheckBoxText(pPopup, 0, gDLL->getText("TXT_KEY_POPUP_NEVER_SELL"), iYield);
				// R&R, ray, finishing Custom House Screen
				gDLL->getInterfaceIFace()->popupSetCheckBoxState(pPopup, 0, pCity->isCustomHouseNeverSell(eYield), iYield);
				gDLL->getInterfaceIFace()->popupCreateSpinBox(pPopup, iYield, L"", pCity->getCustomHouseSellThreshold(eYield), 10, 999, 0);
				gDLL->getInterfaceIFace()->popupEndLayout(pPopup);
			}
		}
	}

	gDLL->getInterfaceIFace()->popupLaunch(pPopup, true, POPUPSTATE_IMMEDIATE);

	return true;
}
bool CvDLLButtonPopup::launchDomesticMarketPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
	if (ePlayer == NO_PLAYER)
	{
		return false;
	}

	CvPlayer& kPlayer = GET_PLAYER(ePlayer);

	CvCity* pCity = kPlayer.getCity(info.getData1());
	if (pCity == NULL)
	{
		return false;
	}

	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_DOMESTIC_MARKET_POPUP", pCity->getNameKey()));

	gDLL->getInterfaceIFace()->popupStartHLayout(pPopup, 0);
	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_EU_TRADE_LOG_1"));
	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_STORED"));
	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_DOMESTIC_PRICE"));
	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_DOMESTIC_DEMAND"));
	gDLL->getInterfaceIFace()->popupEndLayout(pPopup);

	// R&R, ray, adjustment to displayed yield list of Domestic Market Screen
	YieldCargoArray<int> aYields;
	pCity->getYieldDemands(aYields);

	const InfoArray<YieldTypes>& kYieldArray = GC.getDomesticDemandYieldTypes();
	for (int i = 0; i < kYieldArray.getLength(); ++i)
	{
		YieldTypes eYield = kYieldArray.get(i);
		const CvYieldInfo& kYield = GC.getYieldInfo(eYield);

		gDLL->getInterfaceIFace()->popupStartHLayout(pPopup, 0);
		gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, L"", kYield.getButton(), -1, WIDGET_HELP_YIELD, eYield);
		gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_NUMBER", pCity->getYieldStored(eYield)));
		gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_NUMBER", pCity->getYieldBuyPrice(eYield)));
		gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_NUMBER", aYields.get(eYield)));
		gDLL->getInterfaceIFace()->popupEndLayout(pPopup);
	}

	gDLL->getInterfaceIFace()->popupLaunch(pPopup, true, POPUPSTATE_IMMEDIATE);

	return true;
}
// R&R, Robert Surcouf, Custom House Popup-Screen END


bool CvDLLButtonPopup::launchPromotionPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
	if (ePlayer == NO_PLAYER)
	{
		return false;
	}

	CvPlayer& kPlayer = GET_PLAYER(ePlayer);

	CvSelectionGroup* pSelectionGroup = kPlayer.getSelectionGroup(info.getData1());
	if (pSelectionGroup == NULL)
	{
		return false;
	}

	gDLL->getInterfaceIFace()->popupSetHeaderString(pPopup, gDLL->getText("TXT_KEY_CHOOSE_PROMOTION"));
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_NEVER_MIND"), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CANCEL")->getPath(), GC.getNumPromotionInfos(), WIDGET_GENERAL);

	int iNumPromotions = 0;
	for (int iPromotion = 0; iPromotion < GC.getNumPromotionInfos(); iPromotion++)
	{
		if (iPromotion != info.getData2())
		{
			CLLNode<IDInfo>* pSelectedUnitNode = gDLL->getInterfaceIFace()->headSelectionListNode();

			while (pSelectedUnitNode != NULL)
			{
				CvUnit* pSelectedUnit = ::getUnit(pSelectedUnitNode->m_data);
				pSelectedUnitNode = gDLL->getInterfaceIFace()->nextSelectionListNode(pSelectedUnitNode);
				if (pSelectedUnit != NULL && pSelectedUnit->canPromote((PromotionTypes) iPromotion, info.getData2()))
				{
					gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText(GC.getPromotionInfo((PromotionTypes) iPromotion).getTextKeyWide()), GC.getPromotionInfo((PromotionTypes)iPromotion).getButton(), iPromotion, WIDGET_HELP_PROMOTION, iPromotion, -1);
					++iNumPromotions;
					break;
				}
			}
		}
	}

	if (iNumPromotions == 0)
	{
		return false;
	}

	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_IMMEDIATE);

	return true;
}

bool CvDLLButtonPopup::launchChooseGoodyPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	GoodyTypes eGoody = (GoodyTypes) info.getData1();
	if (eGoody == NO_GOODY)
	{
		return false;
	}

	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText(GC.getGoodyInfo(eGoody).getAnnounceTextKey()));
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_YES"), NULL, 1);
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_POPUP_NO"), NULL, 0);
	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_IMMEDIATE);

	return true;
}

bool CvDLLButtonPopup::launchSelectYieldAmountPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	YieldTypes eYield = (YieldTypes) info.getData1();
	if (eYield == NO_YIELD)
	{
		return false;
	}

	PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
	if (ePlayer == NO_PLAYER)
	{
		return false;
	}
	CvPlayer& kPlayer = GET_PLAYER(ePlayer);

	CvUnit* pUnit = kPlayer.getUnit(info.getData2());
	if (pUnit == NULL)
	{
		return false;
	}

	int iMaxAmount = 0;
	int iFromPlayer = -1; // WTP: diplomacy: the player whose goods are traded
	bool bPlayerAction = false; // WTP: Europe / Africa / Port Royal: the transfer is a player action, otherwise a command of the unit
	if ((PlayerActionTypes)info.getData3() == PLAYER_ACTION_SET_DIPLO_YIELD_AMOUNT)
	{
		const PlayerTypes eFromPlayer = (PlayerTypes)info.getFlags();
		if (eFromPlayer == NO_PLAYER)
		{
			return false;
		}

		iMaxAmount = GET_PLAYER(eFromPlayer).getTradeYieldAmount(eYield, pUnit);
		iFromPlayer = (int)eFromPlayer;
	}
	else
	{
		//R&R, vetiarvind, bug fix for shift-key trading in africa and PR - start
		UnitTravelStates uts = pUnit->getUnitTravelState();
		bPlayerAction = (uts == UNIT_TRAVEL_STATE_IN_EUROPE || uts == UNIT_TRAVEL_STATE_IN_AFRICA || uts == UNIT_TRAVEL_STATE_IN_PORT_ROYAL);
		// WTP, ray, refixing SHIFT-KEY
		// if (uts != UNIT_TRAVEL_STATE_IN_EUROPE && uts != UNIT_TRAVEL_STATE_IN_AFRICA && uts != UNIT_TRAVEL_STATE_FROM_PORT_ROYAL)
		if (uts != UNIT_TRAVEL_STATE_IN_EUROPE && uts != UNIT_TRAVEL_STATE_IN_AFRICA && uts != UNIT_TRAVEL_STATE_IN_PORT_ROYAL)
		//if (pUnit->getUnitTravelState() != UNIT_TRAVEL_STATE_IN_EUROPE)
		//R&R, vetiarvind, bug fix for shift-key trading in africa and PR - end
		{
			FAssert(pUnit->getUnitTravelState() == NO_UNIT_TRAVEL_STATE);
			if (!pUnit->canDoCommand((CommandTypes) info.getData3(), info.getData1(), -1))
			{
				return false;
			}
		}

		iMaxAmount = info.getOption1() ? pUnit->getMaxLoadYieldAmount(eYield) : pUnit->getYieldStored();
	}

	if (iMaxAmount <= 0)
	{
		return false;
	}

	// WTP: the amounts of the transfers and of the diplomacy are asked in an own dialog (python: keys and mouse wheel); if it cannot be
	// opened the spin box popup of the game is used as before
	{
		CyArgsList argsList;
		argsList.add((int)eYield);
		argsList.add(pUnit->getID());
		argsList.add(iMaxAmount);
		argsList.add(info.getData3());
		argsList.add(bPlayerAction ? 1 : 0);
		argsList.add(iFromPlayer);
		long lOpened = 0;
		gDLL->getPythonIFace()->callFunction(PYScreensModule, "askYieldAmount", argsList.makeFunctionArgs(), &lOpened);
		if (lOpened != 0)
		{
			return false;
		}
	}

	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_SELECT_YIELD_POPUP", GC.getYieldInfo(eYield).getTextKeyWide()));
	gDLL->getInterfaceIFace()->popupCreateSpinBox(pPopup, 0, L"", iMaxAmount, 1, iMaxAmount, 0);
	gDLL->getInterfaceIFace()->popupLaunch(pPopup, true, POPUPSTATE_IMMEDIATE);

	return true;
}

bool CvDLLButtonPopup::launchTalkNativesPopup(CvPopup* pPopup, CvPopupInfo& info)
{
	PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
	if (ePlayer == NO_PLAYER)
	{
		return false;
	}

	CvPlayer& kPlayer = GET_PLAYER(ePlayer);
	CvUnit* pUnit = kPlayer.getUnit(info.getData1());
	if (pUnit == NULL)
	{
		return false;
	}
	CvPlot* pPlot = pUnit->plot();
	if (pPlot == NULL)
	{
		return false;
	}
	CvCity* pCity = pPlot->getPlotCity();
	if (pCity == NULL)
	{
		return false;
	}

	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_TALK_NATIVES_POPUP", pCity->getNameKey()));

	int iNumActions = 0;
	if (pUnit->canDoCommand(COMMAND_SPEAK_WITH_CHIEF, -1, -1, false, false))
	{
		++iNumActions;
		gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_TALK_NATIVES_POPUP_CHIEF"), NULL, COMMAND_SPEAK_WITH_CHIEF);
	}

	if (pUnit->canLearn())
	{
		++iNumActions;
		gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_TALK_NATIVES_POPUP_LEARN"), NULL, COMMAND_LEARN);
	}

	if (pUnit->canEstablishMission())
	{
		++iNumActions;
		CvWString szText = gDLL->getText("TXT_KEY_TALK_NATIVES_POPUP_MISSION");
		szText += L" (" + gDLL->getText("TXT_KEY_TALK_NATIVES_POPUP_MISSION2", std::min(100, pUnit->getMissionarySuccessPercent())) + L")";
		gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, szText, NULL, COMMAND_ESTABLISH_MISSION);
	}

	// WTP, ray, Native Trade Posts - START
	if (pUnit->canEstablishTradePost())
	{
		++iNumActions;
		CvWString szText = gDLL->getText("TXT_KEY_TALK_NATIVES_POPUP_TRADE_POST");
		szText += L" (" + gDLL->getText("TXT_KEY_TALK_NATIVES_POPUP_TRADE_POST2", std::min(100, pUnit->getNativeTradePostSuccessPercent())) + L")";
		gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, szText, NULL, COMMAND_ESTABLISH_TRADE_POST);
	}
	// WTP, ray, Native Trade Posts - END

	if (pUnit->canTradeYield(pUnit->plot()))
	{
		++iNumActions;
		gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_TALK_NATIVES_POPUP_TRADE"), NULL, COMMAND_YIELD_TRADE);
	}

	if (iNumActions == 0)
	{
		return false;
	}

	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_TALK_NATIVES_POPUP_NOTHING"), NULL, -1);
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_TALK_NATIVES_POPUP_NEVER"), NULL, NUM_COMMAND_TYPES);

	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_IMMEDIATE);

	return true;
}


// PatchMod: Achievements START
bool CvDLLButtonPopup::launchAchievementPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	CvPlayer& kActivePlayer = GET_PLAYER((PlayerTypes)info.getData2());
	CvAchieveInfo& pAchievement = GC.getAchieveInfo((AchieveTypes)info.getData1());

	if (!pAchievement.isActive())
	{
		return false;
	}
	if (pAchievement.getPictureFileName() != NULL && pAchievement.getPictureX() > 0 && pAchievement.getPictureY() > 0)
	{
		gDLL->getInterfaceIFace()->popupAddDDS(pPopup, pAchievement.getPictureFileName(), pAchievement.getPictureX(), pAchievement.getPictureY());
	}
	gDLL->getInterfaceIFace()->popupSetHeaderString(pPopup, gDLL->getText(pAchievement.getHeaderTextKey()));
	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText(pAchievement.getBodyTextKey()));
	gDLL->getInterfaceIFace()->popupLaunch(pPopup, true, POPUPSTATE_IMMEDIATE);
	return true;
}
// PatchMod: Achievements END

// TAC - Goto Menu - koma13 - START
bool CvDLLButtonPopup::launchGotoMenuPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	const PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
	if (ePlayer == NO_PLAYER)
	{
		return false;
	}
	const CvPlayer& kPlayer = GET_PLAYER(ePlayer);
	CvUnit* const pUnit = kPlayer.getUnit(info.getData1());
	if (pUnit == NULL)
	{
		return false;
	}

	bool bValid = false;
	int iLoop;

	gDLL->getInterfaceIFace()->popupSetHeaderString(pPopup, gDLL->getText("TXT_KEY_COMMAND_GOTO_MENU_TITLE"));

	// WTP: the function "Set waypoint..." of the tooltips of the mod is always the first entry (button -5: python takes over the unit)
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, L"  " + gDLL->getText("TXT_KEY_WTP_TIP_WAYPOINT_SET_ROW"), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CITYSELECTION")->getPath(), -5, WIDGET_GENERAL, pUnit->getID(), -1);
	bValid = true;

	// WTP, Schmiddie, Unit Travel Restrictions - START
	if (pUnit->getUnitInfo().canSailToEurope() && (pUnit->canCrossOcean(pUnit->plot(), UNIT_TRAVEL_STATE_TO_EUROPE) || pUnit->canAutoCrossOcean(pUnit->plot())))
	// WTP, Schmiddie, Unit Travel Restrictions - END
	{
		CvString szArtFilename = (kPlayer.getParent() != NO_PLAYER) ? GC.getCivilizationInfo(GET_PLAYER(kPlayer.getParent()).getCivilizationType()).getButton() : ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CITYSELECTION")->getPath();
		gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, L"  " + gDLL->getText("TXT_KEY_COMMAND_SAIL_TO_EUROPE"), szArtFilename, -2, WIDGET_GENERAL);
		bValid = true;
	}
	// R&R, vetiarvind, Goto other screens - START
	// WTP, Schmiddie, Unit Travel Restrictions - START
	if (pUnit->getUnitInfo().canSailToAfrica() && (pUnit->canCrossOcean(pUnit->plot(), UNIT_TRAVEL_STATE_TO_AFRICA) || pUnit->canAutoCrossOcean(pUnit->plot())))
	// WTP, Schmiddie, Unit Travel Restrictions - END
	{
		CvString szArtFilename = (kPlayer.getParent() != NO_PLAYER) ? GC.getCivilizationInfo(GET_PLAYER(kPlayer.getParent()).getCivilizationType()).getButton() : ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CITYSELECTION")->getPath();
		gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, L"  " + gDLL->getText("TXT_KEY_COMMAND_SAIL_TO_AFRICA"), szArtFilename, -3, WIDGET_GENERAL, pUnit->getID(), -1);
		bValid = true;
	}
	// WTP, ray, added a bracket around or before caSailToPortRoyal check to fix changed order a bit - fix for issue 252
	if (pUnit->canSailToPortRoyal(NULL) && (pUnit->canCrossOcean(pUnit->plot(), UNIT_TRAVEL_STATE_TO_PORT_ROYAL) || (pUnit->canAutoCrossOcean(pUnit->plot())))) //R&R, vetiarvind fix for hidden-nationality units to sail to PR
	{
		const char* portRoyalImage = ARTFILEMGR.getInterfaceArtInfo("INTERFACE_PORT_ROYAL")->getPath();
		gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, L"  " + gDLL->getText("TXT_KEY_COMMAND_SAIL_TO_PORT_ROYAL"), portRoyalImage, -4, WIDGET_GENERAL, pUnit->getID(), -1);
		bValid = true;
	}
	// R&R, vetiarvind, Goto other screens - END
	for (CvCity* pLoopCity = kPlayer.firstCity(&iLoop); pLoopCity != NULL; pLoopCity = kPlayer.nextCity(&iLoop))
	{
		if (pUnit->plot() != pLoopCity->plot())
		{
			KmodPathFinder alt_finder;
			alt_finder.SetSettings(pUnit->getGroup());
			if (alt_finder.GeneratePath(pLoopCity->plot()))	// R&R, ray, improvment from vetiarvind
			{
				const int iPathTurns = alt_finder.GetPathTurns();
				gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, L"  " + gDLL->getText("TXT_KEY_COMMAND_GOTO_MENU_SELECTION", pLoopCity->getNameKey(), iPathTurns), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CITYSELECTION")->getPath(), pLoopCity->getID(), WIDGET_GENERAL, pUnit->getID(), -1);
				bValid = true;
			}
			else if (wtpGotoMenuUsesTransport(pUnit, pLoopCity->plot()))
			{
				// WTP: no way on foot, but the travel automation takes the unit with an automated transport of the player
				gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, L"  " + gDLL->getText("TXT_KEY_COMMAND_GOTO_MENU_SELECTION_SHIP", pLoopCity->getNameKey()), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CITYSELECTION")->getPath(), pLoopCity->getID(), WIDGET_GENERAL, pUnit->getID(), -1);
				bValid = true;
			}
		}
	}

	// WTP: the own waypoints (from the Python tooltips; those at own colonies are left out there, the colonies are listed above)
	{
		CvWString szWaypoints;
		CyArgsList argsListWp;
		argsListWp.add(pUnit->getID());
		if (gDLL->getPythonIFace()->callFunction(PYScreensModule, "getGotoWaypoints", argsListWp.makeFunctionArgs(), &szWaypoints) && !szWaypoints.empty())
		{
			size_t iPos = 0;
			while (iPos < szWaypoints.length())
			{
				size_t iEnd = szWaypoints.find(L'\n', iPos);
				if (iEnd == CvWString::npos)
				{
					iEnd = szWaypoints.length();
				}
				const CvWString szLine = szWaypoints.substr(iPos, iEnd - iPos);
				iPos = iEnd + 1;
				const size_t iTab1 = szLine.find(L'\t');
				const size_t iTab2 = (iTab1 == CvWString::npos) ? CvWString::npos : szLine.find(L'\t', iTab1 + 1);
				if (iTab2 == CvWString::npos)
				{
					continue;
				}
				const int iWpX = _wtoi(szLine.substr(0, iTab1).c_str());
				const int iWpY = _wtoi(szLine.substr(iTab1 + 1, iTab2 - iTab1 - 1).c_str());
				const CvWString szName = szLine.substr(iTab2 + 1);
				CvPlot* pWpPlot = GC.getMap().plotINLINE(iWpX, iWpY);
				if (pWpPlot == NULL || pWpPlot == pUnit->plot())
				{
					continue;
				}
				KmodPathFinder wp_finder;
				wp_finder.SetSettings(pUnit->getGroup());
				if (wp_finder.GeneratePath(pWpPlot))
				{
					const int iPathTurns = wp_finder.GetPathTurns();
					// the button number: WP_BUTTON_BASE + x * 1000 + y (the colonies have their number, the other entries are negative)
					gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, L"  " + gDLL->getText("TXT_KEY_COMMAND_GOTO_MENU_SELECTION", szName.c_str(), iPathTurns), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CITYSELECTION")->getPath(), WP_BUTTON_BASE + iWpX * 1000 + iWpY, WIDGET_GENERAL, pUnit->getID(), -1);
					bValid = true;
				}
				else if (wtpGotoMenuUsesTransport(pUnit, pWpPlot))
				{
					// WTP: a waypoint on land without a way on foot: the travel automation takes the unit with an automated transport of the player
					gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, L"  " + gDLL->getText("TXT_KEY_COMMAND_GOTO_MENU_SELECTION_SHIP", szName.c_str()), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CITYSELECTION")->getPath(), WP_BUTTON_BASE + iWpX * 1000 + iWpY, WIDGET_GENERAL, pUnit->getID(), -1);
					bValid = true;
				}
			}
		}
	}

	if (!bValid)
	{
		return false;
	}

	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, L"  " + gDLL->getText("TXT_KEY_NEVER_MIND"), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CANCEL")->getPath(), -1, WIDGET_GENERAL);
	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_IMMEDIATE);

	return true;
}
// TAC - Goto Menu - koma13 - END

// WTP: the job automation: the 12 best jobs for the colonist (one per colony and profession) to pick from
bool CvDLLButtonPopup::launchAssignJobMenuPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	const PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
	if (ePlayer == NO_PLAYER)
	{
		return false;
	}
	CvPlayerAI& kPlayer = GET_PLAYER(ePlayer);
	CvUnit* const pUnit = kPlayer.getUnit(info.getData1());
	if (pUnit == NULL || !pUnit->canAutomate(AUTOMATE_ASSIGN_JOB))
	{
		return false;
	}
	std::vector<CvPlayerAI::HumanJob> aJobs;
	std::vector<CvPlayerAI::HumanJob> aFoodJobs;
	kPlayer.AI_humanFindJobs(*pUnit, aJobs, 12, &aFoodJobs); // WTP (user 2026-10-27): 12 instead of 8
	// food jobs in colonies short of food that are not among the best (marked)
	for (uint i = 0; i < aFoodJobs.size(); ++i)
	{
		bool bListed = false;
		for (uint j = 0; j < aJobs.size() && !bListed; ++j)
		{
			bListed = aJobs[j].iCityID == aFoodJobs[i].iCityID && aJobs[j].eProfession == aFoodJobs[i].eProfession;
		}
		if (!bListed)
		{
			aJobs.push_back(aFoodJobs[i]);
		}
	}
	if (aJobs.empty())
	{
		CvWString szBuffer = gDLL->getText("TXT_KEY_AUTO_ASSIGN_NONE", pUnit->getNameKey());
		gDLL->UI().addPlayerMessage(ePlayer, true, GC.getEVENT_MESSAGE_TIME(), szBuffer, "AS2D_POSITIVE_DINK", MESSAGE_TYPE_INFO, pUnit->getButton(), COLOR_WARNING_TEXT, pUnit->getX_INLINE(), pUnit->getY_INLINE());
		return false;
	}
	gDLL->getInterfaceIFace()->popupSetHeaderString(pPopup, gDLL->getText("TXT_KEY_AUTO_ASSIGN_MENU_TITLE", pUnit->getNameKey()));
	// WTP (report of a player 2026-12-22): ESC does not close the list, and with up to 12 and more jobs the button at the end has to be scrolled to: so "Never mind" is the first button too
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, L"  " + gDLL->getText("TXT_KEY_NEVER_MIND"), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CANCEL")->getPath(), -1, WIDGET_GENERAL);
	for (uint i = 0; i < aJobs.size(); ++i)
	{
		const CvPlayerAI::HumanJob& kJob = aJobs[i];
		const CvCity* const pCity = kPlayer.getCity(kJob.iCityID);
		const CvUnit* const pReplaced = (kJob.iDisplaceID >= 0) ? kPlayer.getUnit(kJob.iDisplaceID) : NULL;
		if (pCity == NULL)
		{
			continue;
		}
		const CvProfessionInfo& kProfession = GC.getProfessionInfo(kJob.eProfession);
		// (no gold for students and prostitutes: their value is a rating, not money)
		const YieldTypes eJobYield = (YieldTypes)kProfession.getYieldsProduced(0);
		const bool bNoGold = eJobYield == YIELD_EDUCATION || eJobYield == YIELD_HAPPINESS;
		CvWString szJob = bNoGold
			? ((pReplaced != NULL)
				? gDLL->getText("TXT_KEY_AUTO_ASSIGN_MENU_SELECTION_NO_GOLD_REPLACE", kProfession.getTextKeyWide(), pCity->getNameKey(), kJob.iTurns, pReplaced->getNameKey())
				: gDLL->getText("TXT_KEY_AUTO_ASSIGN_MENU_SELECTION_NO_GOLD", kProfession.getTextKeyWide(), pCity->getNameKey(), kJob.iTurns))
			: ((pReplaced != NULL)
				? gDLL->getText("TXT_KEY_AUTO_ASSIGN_MENU_SELECTION_REPLACE", kProfession.getTextKeyWide(), pCity->getNameKey(), kJob.iGold, kJob.iTurns, pReplaced->getNameKey())
				: gDLL->getText("TXT_KEY_AUTO_ASSIGN_MENU_SELECTION", kProfession.getTextKeyWide(), pCity->getNameKey(), kJob.iGold, kJob.iTurns));
		if (kJob.bFoodShortage)
		{
			szJob += gDLL->getText("TXT_KEY_AUTO_ASSIGN_MENU_FOOD_SHORTAGE");
		}
		// WTP: the colony's food goes down with the new citizen (taken because enough food is stored)
		if (kJob.bLowFood)
		{
			szJob += gDLL->getText("TXT_KEY_AUTO_ASSIGN_MENU_LOW_FOOD");
		}
		// happiness jobs (prostitutes): the colony's happiness with the colonists already on their way there
		if (eJobYield == YIELD_HAPPINESS)
		{
			szJob += gDLL->getText("TXT_KEY_AUTO_ASSIGN_MENU_HAPPINESS", kPlayer.AI_humanPlannedHappiness(*pCity, pUnit));
		}
		// expert queue: an expert for this job is planned in a school (the book of the education): the job is still offered. (A job for an
		// expert bought in Europe is not: he holds it with the job automation.)
		{
			const int iJobPlot = (kJob.iX >= 0) ? (int)pCity->getCityPlotIndex(GC.getMap().plotINLINE(kJob.iX, kJob.iY)) : -1;
			int iPlanned = 0;
			for (int iEntry = 0; iEntry < kPlayer.getExpertQueueSize(); ++iEntry)
			{
				const CvPlayer::ExpertQueueEntry& kEntry = kPlayer.getExpertQueueEntry(iEntry);
				if (!kPlayer.isExpertQueueEuropeEntry(iEntry) && kEntry.iCityID == kJob.iCityID && kEntry.eProfession == kJob.eProfession
					&& (kEntry.iCityPlot == -1 || iJobPlot == -1 || kEntry.iCityPlot == iJobPlot))
				{
					++iPlanned;
				}
			}
			if (iPlanned > 0)
			{
				szJob += CvWString::format(L" %c", GC.getYieldInfo(YIELD_EDUCATION).getChar());
				szJob += gDLL->getText("TXT_KEY_AUTO_ASSIGN_MENU_EXPERT_PLANNED", iPlanned);
			}
		}
		// WTP (user 2026-10-31): what the job really produces per turn, in front of the job
		CvWString szOutput;
		szOutput.Format(L"%d%c ", kJob.iOutput, GC.getYieldInfo(eJobYield).getChar());
		if (kJob.iOutputFood > 0)
		{
			CvWString szFood;
			szFood.Format(L"+%d%c ", kJob.iOutputFood, GC.getYieldInfo(YIELD_FOOD).getChar());
			szOutput += szFood;
		}
		gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, L"  " + szOutput + szJob, kProfession.getButton(), kJob.iCityID * NUM_PROFESSION_TYPES + kJob.eProfession, WIDGET_GENERAL, pUnit->getID(), -1);
	}
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, L"  " + gDLL->getText("TXT_KEY_NEVER_MIND"), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CANCEL")->getPath(), -1, WIDGET_GENERAL);
	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_IMMEDIATE);
	return true;
}

// WTP: transport to a city: the player's colonies (the unit walks or takes an automated transport)
bool CvDLLButtonPopup::launchTransportToMenuPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	const PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
	if (ePlayer == NO_PLAYER)
	{
		return false;
	}
	const CvPlayerAI& kPlayer = GET_PLAYER(ePlayer);
	CvUnit* const pUnit = kPlayer.getUnit(info.getData1());
	if (pUnit == NULL || !pUnit->canTransportTo())
	{
		return false;
	}
	gDLL->getInterfaceIFace()->popupSetHeaderString(pPopup, gDLL->getText("TXT_KEY_COMMAND_TRANSPORT_TO_MENU_TITLE"));
	bool bValid = false;
	int iLoop;
	for (CvCity* pLoopCity = kPlayer.firstCity(&iLoop); pLoopCity != NULL; pLoopCity = kPlayer.nextCity(&iLoop))
	{
		if (pUnit->plot() != pLoopCity->plot())
		{
			// population and happiness (happiness minus unhappiness), also with the colonists of the job automation on their way there
			const int iHappiness = pLoopCity->getCityHappiness() - pLoopCity->getCityUnHappiness();
			const int iIncoming = kPlayer.AI_humanIncomingCitizens(*pLoopCity);
			const CvWString szCity = (iIncoming > 0)
				? gDLL->getText("TXT_KEY_COMMAND_TRANSPORT_TO_MENU_SELECTION_PLANNED", pLoopCity->getNameKey(), pLoopCity->getPopulation(), iHappiness, -kPlayer.AI_humanUnhappinessWith(*pLoopCity, iIncoming), iIncoming)
				: gDLL->getText("TXT_KEY_COMMAND_TRANSPORT_TO_MENU_SELECTION", pLoopCity->getNameKey(), pLoopCity->getPopulation(), iHappiness);
			gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, L"  " + szCity,
				ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CITYSELECTION")->getPath(), pLoopCity->getID(), WIDGET_GENERAL, pUnit->getID(), -1);
			bValid = true;
		}
	}
	if (!bValid)
	{
		return false;
	}
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, L"  " + gDLL->getText("TXT_KEY_NEVER_MIND"), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CANCEL")->getPath(), -1, WIDGET_GENERAL);
	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_IMMEDIATE);
	return true;
}

/*** TRIANGLETRADE 10/24/08 by DPII ***/
bool CvDLLButtonPopup::launchPurchaseAfricaUnitPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
	if (ePlayer == NO_PLAYER)
	{
		return false;
	}

	CvPlayer& kPlayer = GET_PLAYER(ePlayer);
	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_PURCHASE_EUROPE_UNIT"));
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_NEVER_MIND"), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CANCEL")->getPath(), GC.getNumUnitInfos(), WIDGET_GENERAL);

	bool bFound = false;
	for (UnitClassTypes eUnitClass = FIRST_UNITCLASS; eUnitClass < NUM_UNITCLASS_TYPES; ++eUnitClass)
	{
		UnitTypes eUnit = GC.getCivilizationInfo(kPlayer.getCivilizationType()).getCivilizationUnits(eUnitClass);
		if (NO_UNIT != eUnit)
		{
			int iCost = kPlayer.getAfricaUnitBuyPrice(eUnit);
			if (iCost >= 0)
			{
				CvWString szText = gDLL->getText("TXT_KEY_EUROPE_UNIT_BUY_PRICE", GC.getUnitInfo(eUnit).getTextKeyWide(), iCost);
				gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, szText, kPlayer.getUnitButton(eUnit), eUnit, WIDGET_PEDIA_JUMP_TO_UNIT, eUnit, 1);
				bFound = true;
			}
		}
	}

	if (!bFound)
	{
		return false;
	}

	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_IMMEDIATE);

	return true;
}
/*************************************/

// R&R, ray, Port Royal
bool CvDLLButtonPopup::launchPurchasePortRoyalUnitPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
	if (ePlayer == NO_PLAYER)
	{
		return false;
	}

	CvPlayer& kPlayer = GET_PLAYER(ePlayer);
	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_PURCHASE_EUROPE_UNIT"));
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_NEVER_MIND"), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CANCEL")->getPath(), GC.getNumUnitInfos(), WIDGET_GENERAL);

	bool bFound = false;
	for (UnitClassTypes eUnitClass = FIRST_UNITCLASS; eUnitClass < NUM_UNITCLASS_TYPES; ++eUnitClass)
	{
		UnitTypes eUnit = GC.getCivilizationInfo(kPlayer.getCivilizationType()).getCivilizationUnits(eUnitClass);
		if (NO_UNIT != eUnit)
		{
			int iCost = kPlayer.getPortRoyalUnitBuyPrice(eUnit);
			if (iCost >= 0)
			{
				CvWString szText = gDLL->getText("TXT_KEY_EUROPE_UNIT_BUY_PRICE", GC.getUnitInfo(eUnit).getTextKeyWide(), iCost);
				gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, szText, kPlayer.getUnitButton(eUnit), eUnit, WIDGET_PEDIA_JUMP_TO_UNIT, eUnit, 1);
				bFound = true;
			}
		}
	}

	if (!bFound)
	{
		return false;
	}

	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_IMMEDIATE);

	return true;
}
// R&R, ray, Port Royal - END

//R&R mod, vetiarvind, trade groups - start
bool CvDLLButtonPopup::launchSaveTradeGroupPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();
	if (ePlayer == NO_PLAYER)
	{
		return false;
	}


	gDLL->getInterfaceIFace()->popupSetHeaderString(pPopup, gDLL->getText("TXT_KEY_PITBOSS_SAVE"));
	gDLL->getInterfaceIFace()->popupCreateEditBox(pPopup);
	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_NEVER_MIND"), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CANCEL")->getPath(), -2, WIDGET_GENERAL);

	gDLL->getInterfaceIFace()->popupLaunch(pPopup, true, POPUPSTATE_IMMEDIATE);

	return true;
}

std::vector<std::string> CvDLLButtonPopup::split(CvString &s, char delim)
{
	std::stringstream ss(s);
	std::string item;
	std::vector<std::string> elems;
	while (std::getline(ss, item, delim)) {
		elems.push_back(item);
	}
	return elems;
}

//R&R mod, vetiarvind, trade groups - end


// R&R mod, vetiarvind, max yield import limit - start
bool CvDLLButtonPopup::isYieldSupportedInExportPanelForCity(CvCity* pCity, YieldTypes eYield)
{
	if(pCity->getYieldRate(eYield) == 0 && !pCity->isImport(eYield) && !pCity->getImportsMaintain(eYield) && !pCity->isExport(eYield))
		return false;
	return true;
}

// R&R mod, vetiarvind, max yield import limit - end

bool CvDLLButtonPopup::launchChooseCityPlotYieldPopup(CvPopup* pPopup, CvPopupInfo &info)
{
	CvCity *pCity = gDLL->getInterfaceIFace()->getHeadSelectedCity();

	if (pCity == NULL)
	{
		return false;
	}

	CvPlot *pPlot = pCity->plot();

	if (pPlot == NULL)
	{
		return false;
	}

	PlayerTypes ePlayer = GC.getGameINLINE().getActivePlayer();

	if (ePlayer == NO_PLAYER)
	{
		return false;
	}

	CvPlayer& kPlayer = GET_PLAYER(ePlayer);

	info.setData1(pCity->getID());


	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_BUTTON_POPUP_CHOOSE_CITY_PLOT_YIELD_TITLE"));
	gDLL->getInterfaceIFace()->popupEndLayout(pPopup);

	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_BUTTON_POPUP_CHOOSE_CITY_PLOT_YIELD_AUTO"), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_AUTOMATE")->getPath(), -1, WIDGET_HELP_TEXT, -1, HELP_TEXT_BUTTON_POPUP_CITY_YIELD_PLOT);

	for (int iYield = 0; iYield < NUM_YIELD_TYPES; iYield++)
	{
		YieldTypes eYield = (YieldTypes)iYield;
		int iAmount = pPlot->calculatePotentialCityYield(eYield, pCity);
		if (iAmount > 0)
		{
			CvYieldInfo& kYieldInfo = GC.getYieldInfo(eYield);

			CvWString text = CvWString::format(L"%d%c ", iAmount, kYieldInfo.getChar());
			text += gDLL->getText(kYieldInfo.getTextKeyWide());

			gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, text, kYieldInfo.getButton(), eYield, WIDGET_HELP_YIELD, eYield, -1);
		}
	}

	gDLL->getInterfaceIFace()->popupAddGenericButton(pPopup, gDLL->getText("TXT_KEY_NEVER_MIND"), ARTFILEMGR.getInterfaceArtInfo("INTERFACE_BUTTONS_CANCEL")->getPath(), -2, WIDGET_GENERAL);

	gDLL->getInterfaceIFace()->popupLaunch(pPopup, false, POPUPSTATE_IMMEDIATE);

	return true;
}

bool CvDLLButtonPopup::launchDesyncLogCompletePopup(CvPopup* pPopup, CvPopupInfo &info)
{
	int iPlayer = GC.getGameINLINE().getActivePlayer();
	gDLL->getInterfaceIFace()->popupSetBodyString(pPopup, gDLL->getText("TXT_KEY_DEBUG_DESYNC_LOG_COMPLETE", iPlayer));

	gDLL->getInterfaceIFace()->popupLaunch(pPopup, true, POPUPSTATE_IMMEDIATE);

	return true;
}
