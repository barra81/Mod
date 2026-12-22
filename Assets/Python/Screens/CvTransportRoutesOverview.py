## WTP: overview of the trade route assignments of all transports (the "R" screen of every transport side by side)
## Opened from the trade routes tab of the domestic advisor, returns there when it is closed.

from CvPythonExtensions import *
import CvUtil
import CvScreenEnums
import CvTroLook
import WtpSearchComplete
import time
import re

gc = CyGlobalContext()
localText = CyTranslator()
ArtFileMgr = CyArtFileMgr()

# widget data of the buttons
BTN_PREV = 30001
BTN_NEXT = 30002
BTN_PREV_PAGE = 30003
BTN_NEXT_PAGE = 30004
BTN_CLEAR_SEARCH = 30005
BTN_SEARCH = 30006
BTN_RENAME = 31000 # + the slot of the column

BTN_MANUAL = 32000 # + the slot of the column
# the overview was opened with Shift+Alt+L: closing it does not open the domestic advisor (stays set while the R screen of a transport is shown from here)
g_FromHotkey = False
# the transport that the overview opens on (Shift + click on the automation button of a transport in the HUD): its unit ID, -1 without it. The overview takes it when it opens: it marks the
# transport, sets the group (type) it belongs to and shows the details of it
g_FocusUnit = -1
# the good whose carriers the overview opens on (the line "in transport" in the tooltip of a good in the import / export window): its ID, -1 without it. The overview takes it when it opens:
# it marks the transports that carry the good, sets the group with most of them and opens the table of the marked ones
g_FocusYield = -1
# the overview was opened from the import / export window (the line "in transport"): closing it takes the player back to the colony and the window with the good as they were
g_ReturnToTrade = False
# the state of the overview while the window of the markets and custom houses is open (that window replaces the overview, which closes and opens again with
# this state: filters, search, page, marks and the statistics window), None without it
g_Restore = None
BTN_UNIT = 33000 # + the slot of the column (the unit icon: show the transport on the map)
BTN_SELECT_ALL = 34000 # + the slot of the column (all listed routes for this transport; a second click takes it back)
BTN_DANGER_ALL_SEA = 30007 # the ships (marked ones or the group): enemies stop / evade
BTN_DANGER_ALL_LAND = 30008 # the land transports: the same
BTN_STATS = 36000 # + the slot of the column: the statistics of the transport in a window of its own
BTN_LOG = 37000 # + the slot of the column: its log
BTN_TOTAL = 30009 # the statistics of all transports that the window shows, added up (the button goes through the steps of TOTAL_MODES, see showTotal)
# the steps of the total statistics, in the order of the clicks: the ones on this page (or the marked ones, Shift + click on the icon), all transports of the group chosen
# in the dropdown "type" (without the search), all transports of all types (with and without routes, fully automatic, native trade). The
# dropdown of land and sea decides in every step whether land transports, ships or both are counted. Steps that are empty or the same as an earlier one are left
# out (see isTotalModeUsed). The endings of the text keys TXT_KEY_WTP_TRO_BTN_TOTAL_* and TXT_KEY_WTP_TRO_TOTAL_TITLE_* (plus MARKED for the first step when
# transports are marked)
TOTAL_MODES = ["SHOWN", "ALL", "EVERY"]
COLUMN_PLAIN_TABLE = True # the tables of the columns have no frame of their own: the panel behind them (the style of the tooltip box, with rounded corners) is their frame; False: the standard style of the table with the panel around it
TIP_DELAY = 0.1 # seconds the cursor has to rest on a button or row before the box shows its text (so that it can pass over others on its way to the box)
BTN_STOP_ALL = 30011 # stops all transports that are shown (back to manual); while this screen is open a second click puts them back
BTN_MANUAL_UNDO = 38000 # + the slot of the column: the red text "set to manual" puts the transport back (as long as this screen is open)
BTN_POPUP_CLOSE = 30010 # closes the window of the statistics
BTN_EXIT = 30012 # the exit button at the bottom (and Esc, see handleInput): closes the statistics window if one is open, otherwise the manager
BTN_DEFAULT_PAGE = 30015 # the checkbox next to the X of the statistics window: this page is the one the manager opens with when it is opened by hand
BTN_STATS_PAGE = 30014 # the statistics window: page of the overview (the diagrams as before) or of the details (curve, goods, places, danger)
BTN_RANK_GOLD = 39200 # the title of the ranking of the transports (statistics window): the click switches between the gold and the goods per turn in service
BTN_RANK_GOLD_PAGE = 39210 # + 0: the page before, + 1: the next page of the ranking of the transports (more than RANK_ROWS transports)
BTN_GOODS = 39202 # the title of the card "Value by good" (details): the click switches between the value in gold and the amount of goods
BTN_PLACES_PAGE = 39216 # + 0 / + 1: the same for the card "Destinations"
BTN_IDLE_PAGE = 39218 # + 0 / + 1: the same for the card "Standing still"
BTN_GOODS_PAGE = 39214 # + 0 / + 1: the same for the card "Value by good" of the details (more goods than fit in the card)
BTN_RANK_RUNS_PAGE = 39212 # + 0 / + 1: the same for the ranking of the runs
GOLD_FIGURES = (("TXT_KEY_WTP_TRO_CH_VALUE", 0), ("TXT_KEY_WTP_TRO_CH_PAID", 1), ("TXT_KEY_WTP_TRO_CH_TAX", 2), ("TXT_KEY_WTP_TRO_CH_BALANCE", 3), ("TXT_KEY_WTP_TRO_CH_EUROPE", 0), ("TXT_KEY_WTP_TRO_CH_AFRICA", 0), ("TXT_KEY_WTP_TRO_CH_ROYAL", 0), ("TXT_KEY_WTP_TRO_CH_DEAL", 0), ("TXT_KEY_WTP_TRO_CH_COLONY", 0)) # the figures of the card of the gold and the sources of the revenue (statistics window): (title, color: 0 green, 1 red, 2 yellow, 3 blue)
RANK_ROWS = 12 # the rows of a page of the two rankings of the statistics window
BTN_DET_CARD_ROW = 39300 # + the row of the card "Value by good" (details page): the click lists the transports for that good (the same for the cards of the destinations and of standing still)
BTN_DET_PLACES_ROW = 39350 # + the row of the card of the destinations
BTN_DET_IDLE_ROW = 39400 # + the row of the card of standing still
BTN_DET_CARD_BACK = 39290 # a click on the rows of the card "Value by good" in its view of one good by transport goes back to the goods
BTN_DET_PLACES_BACK = 39291 # the same for the card of the destinations
BTN_DET_IDLE_BACK = 39292 # the same for the card of standing still
BTN_DET_TABLE_BACK = 39293 # the title of the table of one good by transport: the click goes back to the table of the goods
BTN_GOLD_ROW = 39230 # + the figure (GOLD_FIGURES) of the card of the gold or of the sources of the revenue (statistics window, overview): the click lists the transports for it
BTN_GOLD_BACK = 39203 # the title of that list of the transports: the click goes back to the figures
BTN_GOLD_PAGE = 39220 # + 0 / + 1: the pages of that list (more than RANK_ROWS transports)
BTN_RANK_RUNS = 39201 # the title of the ranking of the runs: the click steps through empty, up to half, more than half, full
BTN_STAT_TILE = 39000 # + the number of the tile of the statistics window: the click steps its time window (STAT_WINDOWS), the right click goes back
BTN_DET_GOOD_BACK = 39121 # the title of the curve of one good (details): the click goes back to the curve of the earnings
BTN_DET_CURVE = 39120 # the curve of the details page: a click steps its period (STAT_WINDOWS), right click: the whole game
OTHER_ROW_HEIGHT = 28 # the rows of the table of the group "other automations": high enough for the unit icon (24, as the icons of the passengers)
BTN_OTHER_SORT = 39500 # + the column of the table of the group "other automations" (total statistics window): the click sorts it
BTN_DET_SORT = 39100 # + the column of the table of the goods of the details page: the click sorts it
HISTORY_BLOCK = 1 # turns per block of the history (WTP_STATS_HISTORY_BLOCK of the DLL: one entry per turn, up to 300 turns)
STAT_WINDOWS = CvTroLook.PERIODS # the turns that the tiles step through (0: the view as it is chosen)
BTN_STATS_VIEW = 30015 # the statistics window: everything since the transports are in service, or the last turns (DLL: wtpStatsRecentStartTurn)
BTN_GROWTH = 30016 # opens the window of the growth and production of the colonies (CvGrowthStatsScreen), the same way
BTN_BALANCE = 30017 # opens the window of the balance (income and expenses of the player, CvBalanceStatsScreen), the same way
BTN_EXPORT = 30018 # the narrow button "Export to Excel" at the right edge of the title row (1440p): the statistics of the group that is shown as an .xlsx file (CvLlmExport.exportTransports)
BTN_MARKETS = 30013 # opens the window of the markets and custom houses of the colonies (CvMarketStatsScreen); closing it opens the manager again
BTN_DANGER = 35000 # + the slot of the column: enemies near: the transport stops (waits for orders) / goes on and only evades them (COMMAND_IGNORE_DANGER)

# the trade routes that can be assigned to a transport (CyPlayer.getViableTradeRoutes is the slow part of opening the window): kept for the turn,
# unit ID -> ((turn, number of cities), routes). Reopening the window within the turn reads only which of them are assigned now.
g_RouteCache = {}

# does a unit of the group have room for cargo? (a ship with units on board does not pass canAssignTradeRoute, but it is a transport and is listed)
def hasCargoSpace(pGroup):
	for iUnit in range(pGroup.getNumUnits()):
		pUnit = pGroup.getUnitAt(iUnit)
		if pUnit != None and not pUnit.isNone() and pUnit.cargoSpace() > 0:
			return True
	return False

def readViableRoutes(pPlayer, pHead):
	aRoutes = []
	for pRoute in pPlayer.getViableTradeRoutes(pHead):
		aRoutes.append((False, pRoute.getSourceCityName(), pRoute.getYield(), pRoute.getDestinationCityName(), pRoute.getID(), pRoute.getDistanceBetweenCities(), pRoute.isPrivate(), pRoute.isReserved(), pRoute.getDestinationCity().iID == -1))
	return aRoutes

# transports that were asked for a name lately (unit id -> time), and the numbers of the names that are offered but not answered yet
g_RenameAsked = {}
g_PendingNumbers = []

def isNamedLike(szName, szPrefix):
	return szName[:len(szPrefix) + 1] == szPrefix + u" " and szName[len(szPrefix) + 1:].isdigit()

def getUsedNumbers(player, szPrefix):
	aUsed = []
	(pUnit, iter) = player.firstUnit()
	while (pUnit):
		szName = pUnit.getNameNoDesc()
		if isNamedLike(szName, szPrefix):
			aUsed.append(int(szName[len(szPrefix) + 1:]))
		(pUnit, iter) = player.nextUnit(iter)
	return aUsed

# the popup that renames a transport (the name is set by the event RenameTransport, see CvEventManager)
def openNamePopup(iUnit, szBody, szDefault):
	popup = CyPopup(CvUtil.EventRenameTransport, EventContextTypes.EVENTCONTEXT_ALL, True)
	popup.setUserData((iUnit,))
	popup.setBodyString(szBody, CvUtil.FONT_CENTER_JUSTIFY)
	popup.createEditBox(szDefault, 0)
	popup.setEditBoxMaxCharCount(20, 20, 0)
	popup.addButton(localText.getText("TXT_KEY_MAIN_MENU_OK", ()))
	popup.addButton(localText.getText("TXT_KEY_POPUP_CANCEL", ()))
	popup.launch(False, PopupStates.POPUPSTATE_IMMEDIATE)

# a transport was set to full automation (bAuto) or got its first trade route: the player may take a numbered name
# (called by the DLL and when the overview is closed, a transport is asked once in a while only)
def offerTransportName(iUnit, bAuto):
	global g_PendingNumbers
	player = gc.getPlayer(gc.getGame().getActivePlayer())
	pUnit = player.getUnit(iUnit)
	if pUnit == None or pUnit.isNone():
		return
	fNow = time.clock() # (not time.time(): it does not advance between the frames of the game)
	if fNow - g_RenameAsked.get(iUnit, -1000.0) < 10.0:
		return
	# the proposed name has the domain in it, (L) for land or (S) for sea, in front of the number (it must stay the last part: transportSortKey), and the numbers count up in each of them: so the list of the window (sorted by the names, see
	# transportSortKey) keeps the land transports together and the ships together. The names without the domain (the ones of earlier versions) count as named
	# already
	bLand = (pUnit.getDomainType() == DomainTypes.DOMAIN_LAND)
	if bAuto:
		szOldPrefix = localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_NAME_AUTO", ())
		if bLand:
			szPrefix = localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_NAME_AUTO_LAND", ())
		else:
			szPrefix = localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_NAME_AUTO_SEA", ())
	else:
		szOldPrefix = localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_NAME_ROUTE", ())
		if bLand:
			szPrefix = localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_NAME_ROUTE_LAND", ())
		else:
			szPrefix = localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_NAME_ROUTE_SEA", ())
	if isNamedLike(pUnit.getNameNoDesc(), szPrefix) or isNamedLike(pUnit.getNameNoDesc(), szOldPrefix):
		return
	g_RenameAsked[iUnit] = fNow
	g_PendingNumbers = [t for t in g_PendingNumbers if fNow - t[2] < 120.0]
	aUsed = getUsedNumbers(player, szPrefix)
	for tPending in g_PendingNumbers:
		if tPending[0] == szPrefix:
			aUsed.append(tPending[1])
	iNumber = 1
	while iNumber in aUsed:
		iNumber += 1
	g_PendingNumbers.append((szPrefix, iNumber, fNow))
	openNamePopup(iUnit, localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_RENAME", (pUnit.getName(),)), szPrefix + u" " + unicode(iNumber))

# the order of the transports in the window: by the name, a number at its end counts as a number (Auto route 2 before Auto route 10), the transports without a
# number stand with the others in the order of their names (the unit id decides when the names are equal)
def transportSortKey(dTransport):
	szName = dTransport.get("rawName", u"")
	if len(szName) == 0:
		szName = dTransport["name"]
	szName = szName.lower()
	oMatch = re.match(u"^(.*?)\\s*(\\d+)\\s*$", szName)
	if oMatch:
		return (oMatch.group(1), int(oMatch.group(2)), dTransport["unit"])
	return (szName, -1, dTransport["unit"])

# the group "other automations" of the dropdown "type": every unit that moves or works without the player's doing and is not listed in the groups of the transports: every
# automation except the full automation, the trade routes, the native trade and supply (their own groups), so also the workforce plan (expert queue: jobs, travel, private
# build, full), patrols, treasures, explorers and workers; and every unit on its way by a GoTo or another queued order (see isMovingGroup). A ship is listed here AND in its
# transport group
OTHER_AUTOMATE_EXCLUDED = ("AUTOMATE_TRANSPORT_FULL", "AUTOMATE_TRANSPORT_ROUTES", "AUTOMATE_NATIVE_TRADE", "AUTOMATE_NATIVE_SUPPLY")
def getOtherAutomateTypes():
	dTypes = {}
	for iType in range(gc.getNumAutomateInfos()):
		try:
			szType = gc.getAutomateInfo(iType).getType()
		except:
			continue
		if not (szType in OTHER_AUTOMATE_EXCLUDED):
			dTypes[iType] = True
	return dTypes

# the keys of the search field: key name -> character
SEARCH_KEY_NAMES = {}
for _c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
	SEARCH_KEY_NAMES["KB_" + _c] = _c.lower()
for _c in "0123456789":
	SEARCH_KEY_NAMES["KB_" + _c] = _c
SEARCH_KEY_NAMES["KB_SPACE"] = " "
SEARCH_KEY_NAMES["KB_MINUS"] = "-"

class CvTransportRoutesOverview:
	"Trade route assignments of all transports"

	def __init__(self):
		self.SCREEN_NAME = "TransportRoutesOverview"
		self.BACKGROUND_ID = "TROBackground"
		self.COL_WIDTH = 410
		self.GAP = 8
		self.MARGIN = 16
		self.ROW_HEIGHT = 32
		self.HEADER_HEIGHT = 112
		# the statistics table: height of its rows (set when the rows are made) and of its header band (made by the game, measured at 1440p: check it when the
		# layout is made for 1080p and 720p); the box with the text of the row under the cursor (getRowUnderCursor) uses both
		self.STAT_ROW_H = 26
		self.STAT_HEAD_H = 23
		self.POPUP_ROW_H = 28 # the rows of the table of the statistics window (it has the same header band)
		self.iFirst = 0
		self.Transports = []
		self.iNumVisible = 1
		self.iUsedSlots = 0
		self.aColumnX = []
		self.iKeyLog = 0
		self.bRenameWatch = False
		self.aShownRoutes = {} # slot -> the routes in the order of the rows
		self.aVisible = [] # indices of the transports that pass the filters
		self.iTypeFilter = 1 # 0 trade routes (R: transports with assigned routes), 1 fully automatic (Shift+Alt+C), 2 native trade / native supply automation,
		# 4 other automations / on their way (the group a new opening starts with, see pickOtherGroup),
		# 3 manual transports (not fully automatic and without an assigned route: moved by hand, or with another automation such as treasures; the place to give a transport its first routes)
		self.iMiniBottom = 0
		self.szTip = None # the text in the box below the minimap
		self.aPopupLines = []
		self.iPopupX = 0
		self.iPopupTableW = 0
		self.aStatLines = {} # slot -> the lines of its statistics table (the tooltip of a row shows the whole line, long lines are cut in the table)
		self.aChartWidgets = [] # the widgets of the diagrams of the statistics window
		self.iChartSerial = 0 # (see nextChartId)
		self.szPopup = None # the window of the statistics that is open: (kind, unit ID) or "total"
		self.bSearchSelected = False # the field was clicked: the next key replaces the text
		self.iDomainFilter = 0 # 0 land and sea, 1 land, 2 sea
		self.iPopupCloseX = 0
		self.iDefaultBoxY = 0
		self.iDefaultBoxX = 0 # (the checkbox of the default page next to the X, for its help text)
		self.szTipPending = None # the text that the cursor points at now and that is not shown yet (see updateTip)
		self.fTipPending = 0.0
		self.iTotalX = 0 # the button of the total statistics (for the box with its help text)
		self.iTotalY = 0
		self.iTotalW = 0
		self.aStopped = [] # the transports that the button "stop all" stopped (a second click puts them back)
		self.iStopX = 0
		self.iStopY = 0
		self.iStopW = 0
		self.iTotalShown = 0 # the step of the total statistics that the window shows (it is made again when dropdowns, search or marks change)
		self.bStatsDetails = False # the statistics window shows the page of the details (BTN_STATS_PAGE)
		self.bStatsTable = False # ... or the page with the table of the units of the group (the third page; the group of the other automations always has its table)
		self.bStatsRecent = False # the statistics window shows the last turns (BTN_STATS_VIEW)
		self.aStatWindow = [0] * 6 # per tile of the statistics window: the index in STAT_WINDOWS
		self.bRankAmount = False # ranking of the transports: False: gold per turn in service, True: goods on board per turn in service
		self.iRankRuns = 0 # ranking of the runs: 0 empty, 1 up to half, 2 more than half, 3 full
		self.iGoodsPage = 0 # the page of the card "Value by good" (details) and how many pages it has (set when it is drawn)
		self.iGoodsPages = 1
		self.bGoodsAmount = False # the card "Value by good" shows the amount of goods instead of the gold
		self.iPlacesPage = 0 # the same for the cards "Destinations" and "Standing still"
		self.iPlacesPages = 1
		self.iIdlePage = 0
		self.iIdlePages = 1
		self.iRankGoldPage = 0 # the page of the two rankings (RANK_ROWS transports each) and how many pages they have (set when they are drawn)
		self.iRankGoldPages = 1
		self.iRankRunsPage = 0
		self.iRankRunsPages = 1
		self.iGoldDetail = -1 # the card of the gold and of the sources of the revenue (overview) lists the transports for this figure (GOLD_FIGURES), -1: the figures as they are
		self.iGoldPage = 0 # the page of that list and how many pages it has (set when it is drawn)
		self.iGoldPages = 1
		self.iOtherSortCol = 2 # the table of the units of the group "other automations" (window of the total statistics): the column that it is sorted by and the direction
		self.bOtherSortDesc = False
		self.aOtherRows = [] # its rows as shown: (unit ID, destination (x, y) or None), for the click on a row (the unit and its destination appear as X on the minimap)
		self.bDestRed = True # the phase of the blinking of that X (yellow / red every 350 ms, see update)
		self.fDestBlink = 0.0
		self.szOtherTopAuto = None # the automation that comes first in the table (the one of the unit that the Shift + click in the HUD asked for), None: the plain order
		self.iOtherFocusUnit = -1 # the unit whose row the table highlights when it is made (see openOtherTable)
		self.bSelFromRow = False # the marking comes from a row of that table (it goes with the statistics window), not from a click on the icon of a unit
		self.tSelMarked = False # a row of that table was clicked (the unit and the destination blink)
		self.tSelDest = None # the destination of the unit that was clicked in that table (x, y): the red X on the minimap, None without
		self.iDetSortCol = -1 # the table of the goods of the details page: the column that it is sorted by (-1: by the value) and the direction
		self.bDetSortDesc = True
		self.iDetCurveWin = 0 # the period of the curve of the details page: the number in STAT_WINDOWS
		self.tDetRange = None # a range of turns of the curve of the details page (two Shift + clicks on it: first and last turn); it replaces the period for the curve and the tiles that were not stepped
		self.iDetPick = -1 # the turn of the first Shift + click of a range (-1: none)
		self.iDetGood = -1 # the good of the curve of the details page (a click on a row of the table of the goods chooses it), -1: the curve of the earnings
		self.aDetTableRows = [] # the goods of the rows of the table of the goods of the details (the click on a row; in the view by place: the places)
		self.iDetTableGood = -1 # the table of the goods lists the places that received this good (Shift + click, right click or double click on its row), -1: the goods
		self.tDetLastClick = (None, 0.0) # the last click on a row of the table of the details: (the good of the row, time), for the double click
		self.iDetCardGood = -1 # the card "Value by good" lists the transports for this good, -1: the goods
		self.iDetPlaceKey = None # the card of the destinations lists the transports for this place (the key of the place), None: the places
		self.iDetIdleKey = None # the same for the card of standing still
		self.dRowIds = {} # per base of the buttons of the rows of a card (drawDetailBars): what its shown rows stand for (the good or the place)
		self.bCompactTitles = False # the titles of the cards of the details of 1080p are closer to the upper frame (drawDetails)
		self.iDetHoverUp = 56 # how far above the top of the curve the text under the cursor stands (28: no title over the curve, 1080p)
		self.iDetNavY = -1 # the line of the buttons of the pages of the bars of the details at 1080p (see drawDetails), -1: below the bars
		self.tSwitches = None # where the switches of the statistics window are (for their help texts), None without them
		self.tDetailChart = None # the curve of the page of the details (for the line under the cursor, see updateDetailHover)
		self.iDetHoverRight = -1 # the right edge of the text under the cursor of that curve (-1: the right edge of the curve; left of the hint of the card of one good)
		self.iPopupSlot = 0 # the column and the kind (log or statistics) of the statistics window of one transport (it is made again by the switches)
		self.bPopupLog = False
		self.iTotalMode = 0 # the index in TOTAL_MODES that the next click on the button of the total statistics opens
		self.iRowFrameUnit = -1 # the unit of the row that was clicked in the table of the units (yellow frame like a mark, but it does not change the total statistics)
		self.dMarked = {} # the marked transports (Shift + click on the unit icon, yellow frame): unit ID -> True. They stay marked when the columns scroll
		self.szQuery = u""
		self.szSuggestion = u""
		self.oSearch = WtpSearchComplete.SearchComplete()

	def getScreen(self):
		return CyGInterfaceScreen(self.SCREEN_NAME, CvScreenEnums.TRANSPORT_ROUTES_OVERVIEW)

	def interfaceScreen(self):
		screen = self.getScreen()
		if screen.isActive():
			return

		self.player = gc.getPlayer(gc.getGame().getActivePlayer())
		self.Transports = []
		self.dOtherTypes = getOtherAutomateTypes()
		SelectionGroup, Iterator = self.player.firstSelectionGroup(False)
		while (SelectionGroup != None):
			iAutomate = int(SelectionGroup.getAutomateType())
			bNativeVoyage = False
			if iAutomate == int(AutomateTypes.NO_AUTOMATE):
				# a native trade ship on a voyage to or from Europe has lost its automation but keeps its home colony: it is listed too
				try:
					pVoyage = SelectionGroup.getHeadUnit()
					bNativeVoyage = pVoyage != None and not pVoyage.isNone() and pVoyage.hasNativeTradeAutomation()
				except:
					bNativeVoyage = False
			if bNativeVoyage or iAutomate == int(AutomateTypes.AUTOMATE_NATIVE_TRADE) or iAutomate == int(AutomateTypes.AUTOMATE_NATIVE_SUPPLY):
				# the ships with the native trade automation have a part of their own in the window (the third view)
				pHead = SelectionGroup.getHeadUnit()
				if pHead != None and not pHead.isNone():
					for pUnit in self.getGroupUnits(SelectionGroup, pHead):
						self.Transports.append(self.readNative(SelectionGroup, pUnit))
			elif SelectionGroup.canAssignTradeRoute(-1, False) or hasCargoSpace(SelectionGroup):
				# (a transport with units on board is listed too, without routes until the units are unloaded: see readTransport)
				pHead = SelectionGroup.getHeadUnit()
				if pHead != None and not pHead.isNone():
					for pUnit in self.getGroupUnits(SelectionGroup, pHead):
						dRead = self.readTransport(SelectionGroup, pUnit)
						dRead["moving"] = self.isMovingGroup(SelectionGroup) # (a ship on its way by a GoTo is in the group of the other automations too)
						if dRead["moving"] or dRead["unitsAboard"] or self.dOtherTypes.has_key(dRead["autoType"]): # (also a ship with another automation, a treasure ship for example: the line names it)
							self.addOwnOrders(dRead, SelectionGroup) # (its orders: where it is headed, when the trade has no orders for it)
						self.Transports.append(dRead)
			elif self.dOtherTypes.has_key(iAutomate) or (iAutomate == int(AutomateTypes.NO_AUTOMATE) and self.isMovingGroup(SelectionGroup)):
				# a unit with another automation (patrol, treasure, ...) that is no transport: the group "other automations" lists it
				pHead = SelectionGroup.getHeadUnit()
				if pHead != None and not pHead.isNone() and not pHead.isCargo():
					for pUnit in self.getGroupUnits(SelectionGroup, pHead):
						self.Transports.append(self.readOther(SelectionGroup, pUnit))
			SelectionGroup, Iterator = self.player.nextSelectionGroup(Iterator, False)

		self.Transports.sort(key=transportSortKey)
		if len(self.Transports) == 0:
			global g_FromHotkey
			global g_ReturnToTrade
			global g_FocusYield
			g_FocusYield = -1
			if g_ReturnToTrade:
				self.returnToTrade() # (nothing to show: back to where it was opened from)
				g_FromHotkey = False
			elif g_FromHotkey:
				g_FromHotkey = False
			else:
				self.returnToDomestic()
			return

		self.buildSearchData()
		self.dKeys = {}
		for szKey in SEARCH_KEY_NAMES.keys():
			iKey = getattr(InputTypes, szKey, None)
			if iKey != None:
				self.dKeys[int(iKey)] = SEARCH_KEY_NAMES[szKey]
		self.iKeyBack = self.getKeyId("KB_BACKSPACE")
		self.aKeyAccept = [self.getKeyId("KB_TAB"), self.getKeyId("KB_RETURN"), self.getKeyId("KB_RIGHT")]
		self.iTypeFilter = 1 # standard: the fully automatic transports
		self.szPopup = None
		self.bSearchSelected = False
		self.bRenameWatch = False
		self.bNoReturn = False
		self.iDomainFilter = 0 # standard filters: land and sea
		self.dMarked = {}
		self.bMarkedFirst = False # the marked transports stand together at the start of the columns (opened from the line "in transport" of a good, see focusCarriers)
		self.aStopped = []
		self.szQuery = u""
		self.szSuggestion = u""
		self.oSearch.reset()

		self.XResolution = screen.getXResolution()
		self.YResolution = screen.getYResolution()
		# the columns of the transports are as far right as possible; the area left of them holds the buttons and, below them, the minimap
		self.MINI_MIN = 420 # (so that five columns fit at 1440p)
		self.COL_WIDTH = 410 # (the basic width: at 1080p it is stretched below, so every opening starts from the basic width)
		self.iNumVisible = max(1, (self.XResolution - 2 * self.MARGIN - self.MINI_MIN + self.GAP) / (self.COL_WIDTH + self.GAP))
		self.iColsWidth = self.iNumVisible * self.COL_WIDTH + (self.iNumVisible - 1) * self.GAP
		self.LEFT_X = self.MARGIN
		self.LEFT_W = self.XResolution - 2 * self.MARGIN - self.iColsWidth - 2 * self.GAP
		if 1000 <= self.YResolution < 1400:
			# (user 2026-12-19, 1080p only: the area at the left (buttons, minimap) is only as wide as its longest button text needs; the room that is won goes to the
			# columns of the transports, which get wider; 1440p and 720p keep their widths)
			self.LEFT_W = 400
			self.iColsWidth = self.XResolution - 2 * self.MARGIN - self.LEFT_W - 2 * self.GAP
			self.COL_WIDTH = (self.iColsWidth - (self.iNumVisible - 1) * self.GAP) / self.iNumVisible
			self.iColsWidth = self.iNumVisible * self.COL_WIDTH + (self.iNumVisible - 1) * self.GAP
			self.LEFT_W = self.XResolution - 2 * self.MARGIN - self.iColsWidth - 2 * self.GAP
		self.iFirst = 0
		self.iUsedSlots = 0
		self.TOOLBAR_Y = 58
		self.ORDERS_Y = 56 # above the units: what the transport carries and its current order
		self.EXIT_Y = self.YResolution - 45
		self.NAV_Y = self.EXIT_Y - 42
		self.updateColumnLayout()
		# at 1440p and 1080p (and wider) the buttons of the windows (balance, growth, markets) stand next to the title; the left side then has: the total statistics, a gap (where the
		# note of the stop button appears), the two buttons of the enemies and the stop button, and the minimap right below (the box of the help texts gets the room won)
		# (1080p too, user 2026-12-19: the buttons are narrower there, see getTitleButtonRects; 720p keeps the older layout)
		self.bTitleButtons = (self.XResolution >= 1900 and self.YResolution >= 1060)
		self.EXPORT_W = 170 # (the narrow button "Export to Excel", 1440p)
		self.iDangerY = self.TOOLBAR_Y + 3 * 42 - 2 # the first of the two buttons of the enemies
		self.iStopNoteY = self.TOOLBAR_Y + 8 * 42 - 2
		self.MINI_Y = self.TOOLBAR_Y + 9 * 42 + 52 # below the buttons and the note of the stop button
		if self.bTitleButtons:
			self.iDangerY = self.TOOLBAR_Y + 5 * 42 - 2
			self.iStopNoteY = self.TOOLBAR_Y + 4 * 42 - 6
			self.MINI_Y = self.TOOLBAR_Y + 7 * 42 + 44
		self.iSelectedUnit = -1 # the transport that was clicked: it blinks on the minimap
		tRestore = self.takeRestore()
		global g_FocusUnit
		iFocusUnit = g_FocusUnit
		g_FocusUnit = -1
		if tRestore is None and iFocusUnit >= 0:
			iFocusUnit = self.focusTransport(iFocusUnit)
		else:
			iFocusUnit = -1
		iFocusYield = g_FocusYield # (declared global above)
		g_FocusYield = -1
		iCarriers = 0
		if tRestore is None and iFocusUnit < 0 and iFocusYield >= 0:
			iCarriers = self.focusCarriers(iFocusYield) # (the line "in transport" of the tooltip of a good: the transports with the good are marked)
		# a new opening (not the return from the window of the markets) starts (user 2026-12-20) with the group "other automations / on their way" and the table of all its units
		# (the page of all transports of the group), as far as the group has units; without units: the statistics of all transports of the first group that has statistics
		# (see pickStatsGroup)
		bOpenTotal = False
		if tRestore is None and iFocusUnit < 0 and iCarriers == 0:
			iPicked = self.pickOtherGroup()
			if iPicked < 0:
				iPicked = self.pickStatsGroup()
			if iPicked >= 0:
				self.iTypeFilter = iPicked
				bOpenTotal = True
		self.szTip = None # (the box of the help text is new when the window opens)
		self.bStatsDetails = False
		self.bStatsTable = False
		self.bStatsRecent = False
		self.iDetCurveWin = 0 # (the view of the statistics starts with the whole service)
		self.tDetailChart = None
		self.fBlink = 0.0
		self.bBlinkOn = True
		self.iLastClickUnit = -1
		self.fLastClick = 0.0

		screen.setRenderInterfaceOnly(True) # as the screens that get keyboard input (the search field)
		# Esc is handled in handleInput (as the World Builder does): with the statistics window open it closes only the window
		screen.setCloseOnEscape(False)
		screen.showScreen(PopupStates.POPUPSTATE_IMMEDIATE, False)
		screen.setDimensions(0, 0, self.XResolution, self.YResolution)
		screen.showWindowBackground(False)
		screen.addPanel(self.BACKGROUND_ID, u"", u"", True, False, 0, 0, self.XResolution, self.YResolution, PanelStyles.PANEL_STYLE_MAIN, WidgetTypes.WIDGET_GENERAL, -1, -1)
		screen.setLabelAt("TROTitle", self.BACKGROUND_ID, u"<font=4b>" + CvTroLook.titleWithTurn(localText, "TXT_KEY_WTP_TRANSPORT_OVERVIEW_TITLE", gc.getGame().getGameTurn()) + u"</font>", CvUtil.FONT_CENTER_JUSTIFY, self.XResolution / 2, 26, 0, FontTypes.TITLE_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)

		# navigation row (scrolling to the side) and the exit button at the very bottom
		iButtonW = 60
		szLeft = ArtFileMgr.getInterfaceArtInfo("INTERFACE_CITY_LEFT_ARROW").getPath()
		szRight = ArtFileMgr.getInterfaceArtInfo("INTERFACE_CITY_RIGHT_ARROW").getPath()
		screen.setButtonGFC("TROPrevPage", u"<font=3b>-" + unicode(self.iNumVisible) + u"</font>", "", self.MARGIN, self.NAV_Y, iButtonW, 32, WidgetTypes.WIDGET_GENERAL, BTN_PREV_PAGE, -1, ButtonStyles.BUTTON_STYLE_STANDARD)
		screen.setImageButton("TROPrev", szLeft, self.MARGIN + iButtonW + 8, self.NAV_Y - 4, 40, 40, WidgetTypes.WIDGET_GENERAL, BTN_PREV, -1)
		screen.setImageButton("TRONext", szRight, self.XResolution - self.MARGIN - iButtonW - 8 - 40, self.NAV_Y - 4, 40, 40, WidgetTypes.WIDGET_GENERAL, BTN_NEXT, -1)
		screen.setButtonGFC("TRONextPage", u"<font=3b>+" + unicode(self.iNumVisible) + u"</font>", "", self.XResolution - self.MARGIN - iButtonW, self.NAV_Y, iButtonW, 32, WidgetTypes.WIDGET_GENERAL, BTN_NEXT_PAGE, -1, ButtonStyles.BUTTON_STYLE_STANDARD)
		self.createExitButton()

		self.aVisible = [] # (the toolbar is drawn before the filters are applied)
		self.drawToolbar()
		self.drawKpi()
		self.initMinimap()
		self.applyFilters()
		if iFocusUnit >= 0:
			# (the column of the transport is shown: the list starts with it, as far as the last page allows)
			for iIndex in range(len(self.aVisible)):
				if self.Transports[self.aVisible[iIndex]]["unit"] == iFocusUnit:
					self.iFirst = max(0, min(iIndex, len(self.aVisible) - self.iNumVisible))
					break
		self.drawColumns()
		self.refreshMinimap() # (the transports of the list are known now)
		self.restorePopup(tRestore)
		if iFocusUnit >= 0:
			# the details of the marked transport (the page of the details of the statistics window)
			try:
				if self.iTypeFilter != 4:
					self.bStatsDetails = True
					self.showTotal(0)
				else:
					self.openOtherTable(iFocusUnit)
			except:
				pass
			# the box below the minimap shows the tooltip of the transport (as when the cursor rests on its icon)
			try:
				szFocusTip = self.getUnitTip(iFocusUnit)
				if szFocusTip is not None:
					self.showTip(szFocusTip)
			except:
				pass
		if iCarriers > 0 and self.iTypeFilter != 4:
			try:
				# the carriers of the good are marked: the table of the marked transports (the page with the table of the statistics window)
				self.bStatsTable = True
				self.showTotal(0)
			except:
				pass
		if bOpenTotal:
			try:
				# the page that was chosen as the default with the checkbox next to the X (2 details, 3 table; the table is no page of the group "other automations")
				iDefaultPage = CvTroLook.loadDefaultPage()
				if iDefaultPage == 2 and self.iTypeFilter != 4:
					self.bStatsDetails = True
				elif iDefaultPage == 3 and self.iTypeFilter != 4:
					self.bStatsTable = True
				iDefaultMode = 1 # (all of the group, as before)
				if iDefaultPage != 0:
					iDefaultMode = CvTroLook.loadDefaultMode() # (user 2026-12-22) the step of the button on the left is part of the default
				self.showTotal(iDefaultMode)
			except:
				pass
		return 0

	# the transports that carry the good iYield (the cargo of a ship, wagon ...; treasures do not count) are marked and the group (type) that has most of them is set (land and sea, no
	# search); returns the number of the marked ones, 0 when no transport of the list carries the good (the window then opens as usual)
	def focusCarriers(self, iYield):
		try:
			dCarry = {}
			(loopUnit, iter) = self.player.firstUnit()
			while loopUnit:
				if loopUnit.getYield() == iYield and loopUnit.getYieldStored() > 0 and not gc.getUnitInfo(loopUnit.getUnitType()).isTreasure():
					pTransport = loopUnit.getTransportUnit()
					if pTransport is not None and not pTransport.isNone():
						dCarry[pTransport.getID()] = True
				(loopUnit, iter) = self.player.nextUnit(iter)
			iOld = self.iTypeFilter
			iBest = -1
			iBestCount = 0
			for iGroup in (1, 0, 3, 2, 4):
				self.iTypeFilter = iGroup
				iCount = 0
				for dTransport in self.Transports:
					if dCarry.has_key(dTransport["unit"]) and self.inGroup(dTransport):
						iCount += 1
				if iCount > iBestCount:
					iBest = iGroup
					iBestCount = iCount
			if iBest < 0:
				self.iTypeFilter = iOld
				return 0
			self.iTypeFilter = iBest
			self.iDomainFilter = 0
			self.szQuery = u""
			self.dMarked = {}
			self.bMarkedFirst = True
			for dTransport in self.Transports:
				if dCarry.has_key(dTransport["unit"]) and self.inGroup(dTransport):
					self.dMarked[dTransport["unit"]] = True
			if iBest == 4:
				self.szOtherTopAuto = None
			return iBestCount
		except:
			return 0

	# closed after it was opened from the import / export window: the colony and the window with the good as they were (see CvMainInterface.llmWindowClosed)
	def returnToTrade(self):
		global g_ReturnToTrade
		g_ReturnToTrade = False
		try:
			import CvScreensInterface
			CvScreensInterface.mainInterface.llmWindowClosed()
		except:
			pass

	# a Shift + click on the automation button of a transport in the HUD: the transport is marked (yellow frame, as with Shift + click on its icon) and the dropdown of the type is
	# set to the group it belongs to (fully automatic, trade routes, manual, native trade), land and sea, no search; returns the unit ID, or -1 when the window does not list it
	def focusTransport(self, iUnit):  # (the group "other automations" first: a treasure ship is in it and in the manual group)
		for dTransport in self.Transports:
			if dTransport["unit"] != iUnit:
				continue
			self.iDomainFilter = 0
			self.szQuery = u""
			self.iTypeFilter = 1
			for iGroup in (4, 1, 0, 3, 2):
				self.iTypeFilter = iGroup
				if self.inGroup(dTransport):
					break
			self.dMarked = {iUnit: True}
			if self.iTypeFilter == 4:
				self.szOtherTopAuto = self.getOtherAutoName(dTransport) # (the automation of the unit comes first in the table and in the columns)
			return iUnit
		return -1

	# the state that the overview had before the window of the markets and custom houses opened (see openMarkets): the filters, the search, the page and the marks
	# are set at once (before the tables are made), the statistics window afterwards (restorePopup)
	def takeRestore(self):
		global g_Restore
		dRestore = g_Restore
		g_Restore = None
		if dRestore is None:
			return None
		self.iTypeFilter = dRestore["type"]
		self.iDomainFilter = dRestore["domain"]
		self.szQuery = dRestore["query"]
		self.iFirst = dRestore["first"]
		self.dMarked = dRestore["marked"]
		return dRestore

	def restorePopup(self, dRestore):
		if dRestore is None or dRestore["popup"] is None:
			return
		try:
			self.bStatsDetails = dRestore["details"]
			self.bStatsTable = dRestore.get("table", False)
			self.bStatsRecent = dRestore["recent"]
			self.iDetCurveWin = dRestore["period"]
			if dRestore["popup"] == "total":
				self.showTotal(dRestore["totalShown"], True)
			else:
				# (the column of the transport on the page that is shown again)
				iUnit = dRestore["popup"][1]
				for iIndex in range(len(self.aVisible)):
					if self.Transports[self.aVisible[iIndex]]["unit"] == iUnit:
						if iIndex < self.iFirst or iIndex >= self.iFirst + self.iNumVisible:
							self.iFirst = iIndex
							self.drawColumns()
						self.showStats(iIndex - self.iFirst, dRestore["popup"][0])
						break
		except:
			pass

	# the game cuts digits off the end of a widget name in the events, so the slot is a letter
	def getTableName(self, iSlot):
		return "TROTable" + chr(65 + iSlot)

	def getKeyId(self, szName):
		iKey = getattr(InputTypes, szName, None)
		if iKey == None:
			return -12345
		return int(iKey)

	# the names that the search field completes: cities, Europe and the goods of the routes (the ones that are used most often first)
	def buildSearchData(self):
		self.dCandidates = {}
		self.dYieldNames = {}
		for dTransport in self.Transports:
			szTransportName = dTransport["rawName"]
			if len(szTransportName) == 0:
				szTransportName = dTransport["name"]
			szTransportLower = szTransportName.lower()
			if self.dCandidates.has_key(szTransportLower):
				self.dCandidates[szTransportLower][1] += 1
			else:
				self.dCandidates[szTransportLower] = [szTransportName, 1]
			for tRoute in dTransport["routes"]:
				if not self.dYieldNames.has_key(tRoute[2]):
					self.dYieldNames[tRoute[2]] = gc.getYieldInfo(tRoute[2]).getDescription()
				for szName in (tRoute[1], tRoute[3], self.dYieldNames[tRoute[2]]):
					szLower = szName.lower()
					if self.dCandidates.has_key(szLower):
						self.dCandidates[szLower][1] += 1
					else:
						self.dCandidates[szLower] = [szName, 1]

	# the buttons and filters stand in the area left of the columns, one row below the other; below them the minimap
	def drawToolbar(self):
		screen = self.getScreen()
		iX = self.LEFT_X
		iW = self.LEFT_W
		iY = self.TOOLBAR_Y
		screen.addDropDownBoxGFC("TROType", iX, iY, iW, WidgetTypes.WIDGET_GENERAL, -1, -1, FontTypes.GAME_FONT)
		screen.addPullDownString("TROType", localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_TYPE_ROUTES", ()), 0, 0, self.iTypeFilter == 0)
		screen.addPullDownString("TROType", localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_TYPE_MANUAL", ()), 3, 3, self.iTypeFilter == 3)
		screen.addPullDownString("TROType", localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_TYPE_AUTO", ()), 1, 1, self.iTypeFilter == 1)
		screen.addPullDownString("TROType", localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_TYPE_NATIVE", ()), 2, 2, self.iTypeFilter == 2)
		# (the last entry: the units with another automation, patrols, treasures, ... without routes and statistics)
		screen.addPullDownString("TROType", localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_TYPE_OTHER", ()), 4, 4, self.iTypeFilter == 4)
		iY += 42
		screen.addDropDownBoxGFC("TRODomain", iX, iY, iW, WidgetTypes.WIDGET_GENERAL, -1, -1, FontTypes.GAME_FONT)
		screen.addPullDownString("TRODomain", localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_LAND_SEA", ()), 0, 0, True)
		screen.addPullDownString("TRODomain", localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_LAND", ()), 1, 1, False)
		screen.addPullDownString("TRODomain", localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_SEA", ()), 2, 2, False)
		# the search field (typed with the keyboard, the rest of the best match is suggested in grey)
		iY += 42
		self.iSearchX = iX
		self.iSearchW = iW - 48
		screen.addPanel("TROSearchBG", u"", u"", False, False, self.iSearchX, iY - 2, self.iSearchW, 34, PanelStyles.PANEL_STYLE_IN, WidgetTypes.WIDGET_GENERAL, BTN_SEARCH, -1)
		screen.setButtonGFC("TROClearSearch", u"<font=3b>X</font>", "", iX + iW - 40, iY - 2, 40, 34, WidgetTypes.WIDGET_GENERAL, BTN_CLEAR_SEARCH, -1, ButtonStyles.BUTTON_STYLE_STANDARD)
		self.drawSearchText()
		if self.bTitleButtons:
			self.drawTitleButtons()
			# the total statistics right below the search, after a gap the buttons of the enemies (drawDangerAllButtons, self.iDangerY) and the stop button
			self.iTotalX = iX
			self.iTotalY = self.TOOLBAR_Y + 3 * 42 - 2
			self.iTotalW = iW
			self.drawTotalButton()
			self.drawDangerAllButtons()
			self.iStopX = iX
			self.iStopY = self.TOOLBAR_Y + 7 * 42 - 2
			self.iStopW = iW
			self.drawStopButton()
			return
		self.drawDangerAllButtons()
		# below the danger buttons: the window of the markets and custom houses
		screen.setButtonGFC("TROMarkets", u"<font=2>" + localText.getText("TXT_KEY_WTP_TRO_BTN_MARKETS", ()) + u"</font>", "", iX, self.TOOLBAR_Y + 5 * 42 - 2, iW, 34, WidgetTypes.WIDGET_GENERAL, BTN_MARKETS, -1, ButtonStyles.BUTTON_STYLE_STANDARD)
		# below it: the window of the growth and production of the colonies
		screen.setButtonGFC("TROGrowth", u"<font=2>" + localText.getText("TXT_KEY_WTP_TRO_BTN_GROWTH", ()) + u"</font>", "", iX, self.TOOLBAR_Y + 6 * 42 - 2, iW, 34, WidgetTypes.WIDGET_GENERAL, BTN_GROWTH, -1, ButtonStyles.BUTTON_STYLE_STANDARD)
		# below it: the window of the balance (income and expenses of the player)
		screen.setButtonGFC("TROBalance", u"<font=2>" + localText.getText("TXT_KEY_WTP_TRO_BTN_BALANCE", ()) + u"</font>", "", iX, self.TOOLBAR_Y + 7 * 42 - 2, iW, 34, WidgetTypes.WIDGET_GENERAL, BTN_BALANCE, -1, ButtonStyles.BUTTON_STYLE_STANDARD)
		# below the windows: the statistics of all transports that are shown, added up (window of the statistics), and the button that stops them all
		iY += 84 + 84 + 42 + 42
		self.iTotalX = iX
		self.iTotalY = iY - 2
		self.iTotalW = iW
		self.drawTotalButton()
		self.iStopX = iX
		self.iStopY = iY + 40
		self.iStopW = iW
		self.drawStopButton()

	# the buttons of the windows next to the title (1440p and 1080p, see bTitleButtons): the balance left of it, the growth and the markets right of it
	def getTitleButtonRects(self):
		iHalf = 250 # (half the width of the title and a gap: the title "LARGE LOGISTICS MANAGER  -  T4301" with the turn (up to four digits, see CvTroLook.titleWithTurn) is about 470 wide at 1440p)
		iW = 300
		if self.XResolution < 2400:
			iW = 235 # (1080p: so that the three buttons and the button of the export fit between the title and the right edge)
		iY = 10
		iMid = self.XResolution / 2
		if self.XResolution < 2400 and 1000 <= self.YResolution < 1400:
			# (user 2026-12-19, 1080p only: the button of the balance starts 24 px further right, so that it does not cover the note at the upper left; its right edge stays)
			return [(iMid - iHalf - iW + 24, iY, iW - 24), (iMid + iHalf, iY, iW), (iMid + iHalf + iW + 12, iY, iW)]
		return [(iMid - iHalf - iW, iY, iW), (iMid + iHalf, iY, iW), (iMid + iHalf + iW + 12, iY, iW)]

	def drawTitleButtons(self):
		screen = self.getScreen()
		aRects = self.getTitleButtonRects()
		for ((szName, szKey, iData), (iX, iY, iW)) in zip((("TROBalance", "TXT_KEY_WTP_TRO_BTN_BALANCE", BTN_BALANCE), ("TROGrowth", "TXT_KEY_WTP_TRO_BTN_GROWTH", BTN_GROWTH), ("TROMarkets", "TXT_KEY_WTP_TRO_BTN_MARKETS", BTN_MARKETS)), aRects):
			screen.setButtonGFC(szName, u"<font=2>" + localText.getText(szKey, ()) + u"</font>", "", iX, iY, iW, 34, WidgetTypes.WIDGET_GENERAL, iData, -1, ButtonStyles.BUTTON_STYLE_STANDARD)
		# the export of the statistics of the group to Excel: narrow, at the right edge (the note about the file stands between the buttons and this button)
		screen.setButtonGFC("TROExport", u"<font=2>" + localText.getText("TXT_KEY_WTP_XL_BUTTON_TR", ()) + u"</font>", "", self.XResolution - 16 - self.EXPORT_W, 10, self.EXPORT_W, 34, WidgetTypes.WIDGET_GENERAL, BTN_EXPORT, -1, ButtonStyles.BUTTON_STYLE_STANDARD)

	# the name of the file that was written (or the error) left of the button "Export to Excel": yellow (red for an error), small, up to three lines
	def showExportNote(self, szText, bError):
		screen = self.getScreen()
		try:
			screen.deleteWidget("TROExportNote")
		except:
			pass
		szColor = u"<color=255,255,0,255>"
		if bError:
			szColor = u"<color=255,90,90,255>"
		iX = self.getTitleButtonRects()[2][0] + self.getTitleButtonRects()[2][2] + 12
		iW = self.XResolution - 16 - self.EXPORT_W - 12 - iX
		if iW < 120:
			# (1080p: no room between the buttons and the export button: one line below them, from the growth button to the right edge)
			iX = self.getTitleButtonRects()[1][0]
			screen.addMultilineText("TROExportNote", u"<font=1>" + szColor + szText + u"</color></font>", iX, 44, self.XResolution - 16 - iX, 18, WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_LEFT_JUSTIFY)
			return
		screen.addMultilineText("TROExportNote", u"<font=1>" + szColor + szText + u"</color></font>", iX, 2, iW, 54, WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_LEFT_JUSTIFY)

	def exportXlsx(self):
		import CvLlmExport
		CvLlmExport.exportTransports(self)

	# the marked transports that are in the list
	def getMarkedUnits(self):
		aUnits = []
		for iIndex in self.aVisible: # (only those that the list shows now: the marks of a transport in another view or filtered out do not count)
			if self.dMarked.has_key(self.Transports[iIndex]["unit"]):
				aUnits.append(self.Transports[iIndex]["unit"])
		return aUnits

	# the button "stop all shown": after a click it offers to put the transports back
	def drawStopButton(self):
		screen = self.getScreen()
		try:
			screen.deleteWidget("TROStopAll")
		except:
			pass
		if self.iTypeFilter == 4:
			return # (the units with another automation are set to manual one by one)
		szKey = "TXT_KEY_WTP_TRO_BTN_STOP_ALL"
		if len(self.aStopped) > 0:
			szKey = "TXT_KEY_WTP_TRO_BTN_STOP_ALL_UNDO"
		screen.setButtonGFC("TROStopAll", u"<font=2>" + localText.getText(szKey, ()) + u"</font>", "", self.iStopX, self.iStopY, self.iStopW, 34, WidgetTypes.WIDGET_GENERAL, BTN_STOP_ALL, -1, ButtonStyles.BUTTON_STYLE_STANDARD)

	# the text of the button of the total statistics: what its next click opens (see showTotal)
	def getTotalButtonText(self):
		szKey = TOTAL_MODES[self.getTotalMode()]
		if szKey == "SHOWN" and len(self.getMarkedUnits()) > 0:
			szKey = "MARKED" # (the first step counts the marked transports when there are any)
		return localText.getText("TXT_KEY_WTP_TRO_BTN_TOTAL_" + szKey, self.getTotalTextArgs(szKey, 0)[1:])

	# the button of the total statistics: closed window: what its click opens (see showTotal); open window: the step that is shown now and, set apart in smaller letters
	# behind it, only "Next..." (what comes next is in the help text of the box)
	def drawTotalButton(self):
		screen = self.getScreen()
		try:
			screen.deleteWidget("TROTotal")
		except:
			pass
		szText = u"<font=2>" + self.getTotalButtonText() + u"</font>"
		if self.szPopup == "total":
			szNow = TOTAL_MODES[self.iTotalShown]
			if szNow == "SHOWN" and len(self.getMarkedUnits()) > 0:
				szNow = "MARKED"
			szText = u"<font=2>" + localText.getText("TXT_KEY_WTP_TRO_BTN_TOTAL_" + szNow, self.getTotalTextArgs(szNow, 0)[1:]) + u"</font> <font=1>" + localText.getText("TXT_KEY_WTP_TRO_BTN_TOTAL_NEXT", ()) + u"</font>"
		szText = self.colorTag(self.getChartColor("COLOR_YELLOW", "COLOR_HIGHLIGHT_TEXT")) + szText + u"</color>" # (the text of this button is always yellow)
		screen.setButtonGFC("TROTotal", szText, "", self.iTotalX, self.iTotalY, self.iTotalW, 34, WidgetTypes.WIDGET_GENERAL, BTN_TOTAL, -1, ButtonStyles.BUTTON_STYLE_STANDARD)

	# figures of the player's logistics in the top line (DLL: CyPlayer.getTransportKpi): left the trips that set out without cargo in the last 20 turns and the colonies
	# whose store is full within 4 turns, right the export that has waited longest for a transport. They are read when the screen opens.
	def drawKpi(self):
		screen = self.getScreen()
		aKpi = self.player.getTransportKpi()
		if len(aKpi) < 6:
			return
		iEmpty = aKpi[0]
		iLoaded = aKpi[1]
		iTrips = iEmpty + iLoaded
		if iTrips > 0:
			szTrips = localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_KPI_EMPTY", (100 * iEmpty / iTrips, iEmpty, iTrips))
		else:
			szTrips = localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_KPI_EMPTY_NONE", ())
		szLeft = szTrips + u"   |   " + localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_KPI_FULL", (aKpi[5],))
		iKpiY = 18
		if self.bTitleButtons:
			iKpiY = 17 # (1440p: the right text moves under the left one, the Export button covers the right edge)
		screen.setLabelAt("TROKpiLeft", self.BACKGROUND_ID, u"<font=2>" + szLeft + u"</font>", CvUtil.FONT_LEFT_JUSTIFY, self.MARGIN, iKpiY, 0, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)
		szRight = localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_KPI_WAITING_NONE", ())
		pCity = None
		if aKpi[3] >= 0:
			pCity = self.player.getCity(aKpi[3])
		if pCity != None and not pCity.isNone() and aKpi[4] >= 0:
			szRight = localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_KPI_WAITING", (gc.getYieldInfo(aKpi[4]).getDescription(), pCity.getName(), aKpi[2]))
		if self.bTitleButtons:
			screen.setLabelAt("TROKpiRight", self.BACKGROUND_ID, u"<font=2>" + szRight + u"</font>", CvUtil.FONT_LEFT_JUSTIFY, self.MARGIN, 37, 0, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)
			return
		screen.setLabelAt("TROKpiRight", self.BACKGROUND_ID, u"<font=2>" + szRight + u"</font>", CvUtil.FONT_RIGHT_JUSTIFY, self.XResolution - self.MARGIN, 18, 0, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)

	# right of the search: enemies stop / evade for the ships and for the land transports at once: for the marked ones, if some are marked, otherwise for the whole group of the
	# dropdown "type" (all its ships / land transports, whatever the search and the dropdown of land and sea show)
	def drawDangerAllButtons(self):
		screen = self.getScreen()
		if self.iTypeFilter == 4:
			# (the units with another automation: nothing about enemies that stop a transport)
			for szName in ("TRODangerSea", "TRODangerLand"):
				try:
					screen.deleteWidget(szName)
				except:
					pass
			return
		iY = self.iDangerY
		bMarked = len(self.getMarkedUnits()) > 0
		for (szName, bLand, iData, szDomainKey) in (("TRODangerSea", False, BTN_DANGER_ALL_SEA, "SEA"), ("TRODangerLand", True, BTN_DANGER_ALL_LAND, "LAND")):
			szState = self.getDangerAllState(bLand)
			szKey = "TXT_KEY_WTP_TRANSPORT_OVERVIEW_DANGER_ALL_" + szDomainKey
			if bMarked:
				szKey = "TXT_KEY_WTP_TRANSPORT_OVERVIEW_DANGER_MARKED_" + szDomainKey
			screen.setButtonGFC(szName, u"<font=2>" + localText.getText(szKey, (szState,)) + u"</font>", "", self.LEFT_X, iY, self.LEFT_W, 34, WidgetTypes.WIDGET_GENERAL, iData, -1, ButtonStyles.BUTTON_STYLE_STANDARD)
			iY += 42

	# the transports of a domain that the buttons of the enemies' behaviour act on: the marked ones, or without marks the group of the dropdown "type"
	def getDangerAllTargets(self, bLand):
		aTargets = []
		aMarked = self.getMarkedUnits() # (the marked transports that the list shows)
		for dTransport in self.Transports:
			if dTransport["land"] != bLand:
				continue
			if len(aMarked) > 0:
				if dTransport["unit"] in aMarked:
					aTargets.append(dTransport)
			elif self.inGroup(dTransport):
				aTargets.append(dTransport)
		return aTargets

	# the setting of these transports: stop, evade or mixed
	def getDangerAllState(self, bLand):
		iEvade = 0
		aTargets = self.getDangerAllTargets(bLand)
		for dTransport in aTargets:
			if dTransport.get("evade", False):
				iEvade += 1
		if len(aTargets) > 0 and iEvade == len(aTargets):
			return localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_DANGER_STATE_EVADE", ())
		if iEvade > 0:
			return localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_DANGER_STATE_MIXED", ())
		return localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_DANGER_STATE_STOP", ())

	# a click: all of them evade, or (when all evade already) all stop
	def setDangerAll(self, bLand):
		aTargets = self.getDangerAllTargets(bLand)
		bAllEvade = len(aTargets) > 0
		for dTransport in aTargets:
			if not dTransport.get("evade", False):
				bAllEvade = False
				break
		bNew = not bAllEvade
		iNew = 0
		if bNew:
			iNew = 1
		for dTransport in aTargets:
			if dTransport.get("evade", False) == bNew:
				continue
			CyMessageControl().sendDoCommand(dTransport["unit"], CommandTypes.COMMAND_IGNORE_DANGER, iNew, -1, False)
			dTransport["evade"] = bNew
		self.drawDangerAllButtons()
		self.drawColumns()

	def drawSearchText(self):
		screen = self.getScreen()
		# the field is always active (every key goes to it): a cursor shows that, the hint stays grey behind it.
		# After a click the text is shown selected (gold): the next key replaces it
		szCursor = u"<color=255,220,100>|</color>"
		if len(self.szQuery) == 0:
			if self.bSearchSelected:
				szText = szCursor
			else:
				szText = szCursor + u"<color=140,140,140> " + localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_SEARCH_HINT", ()) + u"</color>"
		elif self.bSearchSelected:
			szText = u"<color=255,220,100>" + self.szQuery + u"</color>" + szCursor
		else:
			szText = self.oSearch.getText(self.szQuery, szCursor)
		screen.setTextAt("TROSearchText", "TROSearchBG", u"<font=3>" + szText + u"</font>", CvUtil.FONT_LEFT_JUSTIFY, 10, 7, 0, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, BTN_SEARCH, -1)
		screen.show("TROSearchText")

	# the completion of the typed text (WtpSearchComplete): a name that starts with it, the most used one first; Tab also offers the next
	# one and names that have a word starting with the text
	def findSuggestion(self):
		self.oSearch.find(self.szQuery, self.dCandidates)
		self.szSuggestion = self.oSearch.szSuggestion

	# the group that the window opens with: the first one that has statistics, in the order fully automatic, trade routes, manual (with another automation), native trade (land and
	# sea together); -1: none has statistics yet. Early in the game only the manual transports may have some, as soon as the fully automatic ones or those with routes have them they
	# come first
	# the group "other automations / on their way" (4), when it has units in the choice of land and sea (the default of a new opening), else -1
	def pickOtherGroup(self):
		iOld = self.iTypeFilter
		self.iTypeFilter = 4
		iFound = -1
		for dTransport in self.Transports:
			if self.inGroup(dTransport):
				iFound = 4
				break
		self.iTypeFilter = iOld
		return iFound

	def pickStatsGroup(self):
		iOld = self.iTypeFilter
		iFound = -1
		for iGroup in (1, 0, 3, 2):
			self.iTypeFilter = iGroup
			aUnits = []
			for dTransport in self.Transports:
				if self.inGroup(dTransport):
					aUnits.append(str(dTransport["unit"]))
			if len(aUnits) == 0:
				continue
			try:
				if len(self.getStatLines(self.player.getTransportStatsSumText(u",".join(aUnits)), False)) > 0:
					iFound = iGroup
					break
			except:
				pass
		self.iTypeFilter = iOld
		return iFound

	# the group of the dropdown "type" (trade routes (R), manual transports and those with another automation, fully automatic, native trade); the groups do not overlap; the filter of land and sea and the search come on top
	# of it. The total statistics use the group and the filter of land and sea
	def inGroup(self, dTransport):
		# the ships of the native trade have the third view, all others the others
		if dTransport.get("native", False) != (self.iTypeFilter == 2):
			return False
		if dTransport.get("other", False):
			return self.iTypeFilter == 4 # (a unit that is no transport is only in the group of the other automations)
		if self.iTypeFilter == 4:
			# (a transport with the full automation or trade routes is only here when it carries units; a manual one also when it is on its way by a GoTo)
			if dTransport.get("unitsAboard", False):
				return True
			if self.dOtherTypes.has_key(dTransport["autoType"]):
				return True
			return dTransport.get("moving", False) and (not dTransport["auto"]) and self.getAssignedCount(dTransport) == 0 # (a transport with such an automation, a treasure ship for example, is in its own group too)
		bAuto = dTransport["auto"]
		iAssigned = self.getAssignedCount(dTransport)
		if dTransport.get("manualSet", False):
			bAuto = dTransport["frozenAuto"]
			iAssigned = dTransport["frozenAssigned"]
		if self.iTypeFilter == 0:
			return (not bAuto) and iAssigned > 0
		if self.iTypeFilter == 1:
			return bAuto
		if self.iTypeFilter == 3:
			return (not bAuto) and iAssigned == 0 # (manual or another automation such as treasures; not the fully automatic ones and not the ones with routes)
		return True

	# the name of the group for the texts of the total statistics, as the dropdowns show it
	def getGroupName(self):
		szName = localText.getText(["TXT_KEY_WTP_TRANSPORT_OVERVIEW_TYPE_ROUTES", "TXT_KEY_WTP_TRANSPORT_OVERVIEW_TYPE_AUTO", "TXT_KEY_WTP_TRANSPORT_OVERVIEW_TYPE_NATIVE", "TXT_KEY_WTP_TRANSPORT_OVERVIEW_TYPE_MANUAL", "TXT_KEY_WTP_TRANSPORT_OVERVIEW_TYPE_OTHER"][self.iTypeFilter], ())
		return szName + self.getDomainSuffix()

	# ", land transports" / ", ships" when the dropdown of land and sea picks one of them, otherwise nothing
	def getDomainSuffix(self):
		if self.iDomainFilter == 0:
			return u""
		return u", " + localText.getText(["", "TXT_KEY_WTP_TRANSPORT_OVERVIEW_LAND", "TXT_KEY_WTP_TRANSPORT_OVERVIEW_SEA"][self.iDomainFilter], ())

	# the arguments of the texts of a step: the group for the step of the dropdowns, the land / sea choice for the step of all types
	def getTotalTextArgs(self, szMode, iNum):
		if szMode == "EVERY":
			return (iNum, self.getDomainSuffix())
		return (iNum, self.getGroupName())

	# the transports of a step of the total statistics: the ones on this page (the columns that are shown) or, if some are marked, the marked ones (on all pages); ALL: the group of the dropdown "type"
	# without the search; EVERY: all transports of all types. Both with the filter of land and sea
	def getTotalUnits(self, szMode):
		aUnits = []
		if szMode == "SHOWN":
			aUnits = self.getMarkedUnits()
			if len(aUnits) == 0:
				# no marks: the transports of the columns that are on the screen now (this page)
				for iIndex in self.aVisible[self.iFirst:self.iFirst + self.iNumVisible]:
					aUnits.append(self.Transports[iIndex]["unit"])
			return aUnits
		for dTransport in self.Transports:
			if szMode == "ALL" and not self.inGroup(dTransport):
				continue
			if self.iDomainFilter == 2 and dTransport["land"]:
				continue
			if self.iDomainFilter == 1 and not dTransport["land"]:
				continue
			aUnits.append(dTransport["unit"])
		return aUnits

	# the steps that exist: the first one always; every other one only when it has transports and is not the same set as an earlier step (so without a search,
	# without marks the first step is the same as "all" and "all" is left out; the step of all types only exists where it adds transports), so that as few
	# clicks as possible are needed
	def isTotalModeUsed(self, szMode):
		aEarlier = []
		for szOther in TOTAL_MODES:
			aUnits = self.getTotalUnits(szOther)
			aUnits.sort()
			bUsed = (szOther == "SHOWN" or (len(aUnits) > 0 and aUnits not in aEarlier))
			if szOther == szMode:
				return bUsed
			if bUsed:
				aEarlier.append(aUnits)
		return False

	# the step that the button opens next (a step that does not exist any more after a change of the dropdowns, the search or the marks becomes the first one)
	def getTotalMode(self):
		if not self.isTotalModeUsed(TOTAL_MODES[self.iTotalMode]):
			self.iTotalMode = 0
		return self.iTotalMode

	# which transports (and which of their routes) are shown
	def applyFilters(self):
		self.aVisible = []
		szQuery = self.szQuery.lower()
		for iIndex in range(len(self.Transports)):
			dTransport = self.Transports[iIndex]
			if not self.inGroup(dTransport):
				continue
			if self.iDomainFilter == 1 and not dTransport["land"]:
				continue
			if self.iDomainFilter == 2 and dTransport["land"]:
				continue
			dTransport["nameMatch"] = False
			if len(szQuery) > 0:
				bFound = False
				szOwnName = dTransport["rawName"]
				if len(szOwnName) == 0:
					szOwnName = dTransport["name"]
				if szOwnName.lower().find(szQuery) >= 0:
					bFound = True
					dTransport["nameMatch"] = True # the transport itself was searched: all its routes are shown
				for tRoute in dTransport["routes"]:
					if bFound:
						break
					if self.routeMatches(tRoute, szQuery):
						bFound = True
						break
				if not bFound:
					continue
			self.aVisible.append(iIndex)
		if self.iTypeFilter == 4:
			self.sortOtherVisible()
		if self.bMarkedFirst and len(self.dMarked) > 0:
			# (the carriers of a good: their columns come first, side by side, in their order; the others follow)
			aFirst = []
			aRest = []
			for iIndex in self.aVisible:
				if self.dMarked.has_key(self.Transports[iIndex]["unit"]):
					aFirst.append(iIndex)
				else:
					aRest.append(iIndex)
			self.aVisible = aFirst + aRest

	# the group "other automations": the columns of the units are in the order of the table (its sorting, its first automation)
	def sortOtherVisible(self):
		try:
			aUnits = []
			for iIndex in self.aVisible:
				aUnits.append(self.Transports[iIndex]["unit"])
			dRank = {}
			iRank = 0
			for tRow in self.getOtherRows(aUnits):
				dRank[tRow[2]] = iRank
				iRank += 1
			aSorted = []
			for iIndex in self.aVisible:
				aSorted.append((dRank.get(self.Transports[iIndex]["unit"], iRank), iIndex))
			aSorted.sort()
			self.aVisible = []
			for tEntry in aSorted:
				self.aVisible.append(tEntry[1])
		except:
			pass

	def routeMatches(self, tRoute, szQuery):
		if len(szQuery) == 0:
			return True
		if tRoute[1].lower().find(szQuery) >= 0 or tRoute[3].lower().find(szQuery) >= 0:
			return True
		return self.dYieldNames[tRoute[2]].lower().find(szQuery) >= 0

	# the name of a unit as the game shows it: the profession first and the kind of unit in brackets ("Pioneer (Free Colonist)"); a unit without a profession (a ship, a treasure)
	# by its name
	def getUnitTitle(self, pUnit):
		try:
			szTitle = pUnit.getNameAndProfession()
			if len(szTitle) > 0:
				return szTitle
		except:
			pass
		return pUnit.getName()

	# the turn the automation of the group was switched on (DLL: saved with the group); -1: none, or not known (a savegame of an older build, an older DLL)
	def getAutomateSince(self, pGroup):
		try:
			return pGroup.getAutomateTurn()
		except:
			return -1

	# everything that is needed of a transport, read once when the screen opens (the routes are plain data, the assignment is edited here)
	def readTransport(self, pGroup, pHead):
		dTransport = {}
		dTransport["unit"] = pHead.getID()
		dTransport["name"] = self.getUnitTitle(pHead)
		dTransport["button"] = pHead.getButton()
		dTransport["size"] = 1 # (every unit of a group is listed of its own, see getGroupUnits)
		dTransport["land"] = (pHead.getDomainType() == DomainTypes.DOMAIN_LAND)
		dTransport["auto"] = (int(pGroup.getAutomateType()) == int(AutomateTypes.AUTOMATE_TRANSPORT_FULL))
		dTransport["otherAuto"] = (int(pGroup.getAutomateType()) != int(AutomateTypes.NO_AUTOMATE) and not dTransport["auto"]) # (automated in another way: not "manual")
		dTransport["autoType"] = int(pGroup.getAutomateType()) # (to put the automation back, see restoreTransport)
		dTransport["autoSince"] = self.getAutomateSince(pGroup)
		dTransport["autoName"] = u"" # (the name of another automation, for the * after the name and the tooltip of the unit)
		if dTransport["otherAuto"]:
			try:
				dTransport["autoName"] = gc.getAutomateInfo(dTransport["autoType"]).getDescription()
			except:
				dTransport["autoName"] = u"?"
		dTransport["rawName"] = pHead.getNameNoDesc()
		dTransport["unitsAboard"] = not pGroup.canAssignTradeRoute(-1, False) # (units on board: no routes can be assigned, only yields as cargo allow that)
		dTransport["evade"] = pHead.isIgnoreDanger()
		pPlot = pHead.plot()
		szWhere = u"(%d, %d)" % (pHead.getX(), pHead.getY())
		if pPlot != None and not pPlot.isNone() and pPlot.isCity():
			pCity = pPlot.getPlotCity()
			if pCity != None and not pCity.isNone():
				szWhere = pCity.getName()
		dTransport["where"] = szWhere

		aRoutes = []
		dAssigned = {}
		dOriginal = {}
		tKey = (gc.getGame().getGameTurn(), self.player.getNumCities())
		tCached = g_RouteCache.get(pHead.getID())
		if tCached != None and tCached[0] == tKey:
			for t in tCached[1]:
				iRoute = t[4]
				if self.player.getTradeRoute(iRoute).getID() != iRoute: # the route was deleted meanwhile
					continue
				bAssigned = pGroup.isAssignedTradeRoute(iRoute)
				aRoutes.append((bAssigned,) + t[1:])
				dAssigned[iRoute] = bAssigned
				dOriginal[iRoute] = bAssigned
		else:
			for t in readViableRoutes(self.player, pHead):
				iRoute = t[4]
				bAssigned = pGroup.isAssignedTradeRoute(iRoute)
				aRoutes.append((bAssigned,) + t[1:])
				dAssigned[iRoute] = bAssigned
				dOriginal[iRoute] = bAssigned
			g_RouteCache[pHead.getID()] = (tKey, list(aRoutes)) # (the flag of the assignment is read again when the cache is used)
		# the routes in the New World first: the ones not activated yet, then the activated ones, each by source, yield and destination; at the end the routes to a far
		# harbor (Europe, the last entry of the tuple) as a group of their own, activated or not, sorted by the good (the order of the goods of the game) and then the
		# colony, as in the window of the routes of a transport (R)
		def sortRoutes(t):
			if t[8]:
				return (1, t[2], t[1], t)
			return (0, t)
		if dTransport["unitsAboard"]:
			aRoutes = []
			dAssigned = {}
			dOriginal = {}
		aRoutes.sort(key=sortRoutes)
		dTransport["routes"] = aRoutes
		dTransport["assigned"] = dAssigned
		dTransport["original"] = dOriginal
		self.readCargoAndOrders(dTransport, pHead)
		return dTransport

	# a group on its way without automation: it has orders in its queue (GoTo, move to a plot, work of a worker, ...)
	def isMovingGroup(self, pGroup):
		try:
			return pGroup.getLengthMissionQueue() > 0
		except:
			return False

	# a unit with another automation that is no transport (patrol, treasure, explorer, worker, ...): no routes and no statistics, the window lists it (group 4 of the dropdown
	# "type"). The entry has the fields of a transport that the columns need
	def readOther(self, pGroup, pHead):
		dTransport = {}
		dTransport["unit"] = pHead.getID()
		dTransport["name"] = self.getUnitTitle(pHead)
		dTransport["button"] = pHead.getButton()
		dTransport["size"] = 1 # (every unit of a group is listed of its own, see getGroupUnits)
		dTransport["land"] = (pHead.getDomainType() == DomainTypes.DOMAIN_LAND)
		dTransport["auto"] = False
		dTransport["other"] = True # (only the group "other automations" lists it)
		dTransport["otherAuto"] = True
		dTransport["autoType"] = int(pGroup.getAutomateType())
		dTransport["autoSince"] = self.getAutomateSince(pGroup)
		dTransport["autoName"] = localText.getText("TXT_KEY_WTP_TRO_OTH_GOTO", ())
		if dTransport["autoType"] >= 0:
			try:
				dTransport["autoName"] = gc.getAutomateInfo(dTransport["autoType"]).getDescription()
			except:
				pass
		dTransport["rawName"] = pHead.getNameNoDesc()
		dTransport["unitsAboard"] = False
		dTransport["evade"] = pHead.isIgnoreDanger()
		pPlot = pHead.plot()
		szWhere = u"(%d, %d)" % (pHead.getX(), pHead.getY())
		if pPlot != None and not pPlot.isNone() and pPlot.isCity():
			pCity = pPlot.getPlotCity()
			if pCity != None and not pCity.isNone():
				szWhere = pCity.getName()
		dTransport["where"] = szWhere
		dTransport["routes"] = []
		dTransport["assigned"] = {}
		dTransport["original"] = {}
		self.readCargoAndOrders(dTransport, pHead)
		self.addOwnOrders(dTransport, pGroup)
		return dTransport

	# the orders of a unit without orders of the trade (the DLL text is empty then): the automation and where it is headed, in the lines of the cyan text above its column
	def addOwnOrders(self, dTransport, pGroup):
		aLines = []
		if dTransport["orders"] != u"":
			return
		if dTransport.get("autoType", -1) >= 0 and dTransport.get("autoName", u"") != u"":
			aLines.append(localText.getText("TXT_KEY_WTP_TRO_OTH_AUTOMATION", (dTransport["autoName"],)))
		try:
			iLen = pGroup.getLengthMissionQueue()
			if iLen > 0:
				iMission = pGroup.getMissionType(iLen - 1)
				iX = pGroup.getMissionData1(iLen - 1)
				iY = pGroup.getMissionData2(iLen - 1)
				if iMission == int(MissionTypes.MISSION_MOVE_TO) or iMission == int(MissionTypes.MISSION_ROUTE_TO):
					szTarget = u"(%d, %d)" % (iX, iY)
					pPlot = gc.getMap().plot(iX, iY)
					if pPlot != None and not pPlot.isNone() and pPlot.isCity():
						szTarget = pPlot.getPlotCity().getName() + u" " + szTarget
					iEta = -1
					try:
						iEta = pGroup.getHeadUnit().getPathTurnsTo(pPlot)
					except:
						iEta = -1
					if iEta > 0:
						aLines.append(localText.getText("TXT_KEY_WTP_TRO_OTH_ORD_HEADS_ETA", (szTarget, iEta)))
					else:
						aLines.append(localText.getText("TXT_KEY_WTP_TRO_OTH_ORD_HEADS", (szTarget,)))
				elif iMission == int(MissionTypes.MISSION_BUILD):
					aLines.append(localText.getText("TXT_KEY_WTP_TRO_OTH_ORD_BUILD", (gc.getBuildInfo(iX).getDescription(),)))
				else:
					aLines.append(localText.getText("TXT_KEY_WTP_TRO_OTH_GOTO", ()))
		except:
			pass
		if len(aLines) == 0 and dTransport.get("unitsAboard", False):
			aLines.append(localText.getText("TXT_KEY_WTP_TRO_OTH_CARRIES", ())) # (a ship with units on board and nothing else to say: why the group lists it)
		dTransport["orders"] = u"\n".join(aLines)

	# what the transport carries and its current order (DLL: the cyan lines of the tooltip), read once when the screen opens
	def readCargoAndOrders(self, dTransport, pHead):
		dTransport["cargo"] = u""
		dTransport["orders"] = u""
		try:
			dTransport["cargo"] = pHead.getTransportCargoText()
			dTransport["orders"] = pHead.getTransportOrdersText().strip()
		except:
			pass
		# the units on board that are no goods (colonists, soldiers, ...): their icons
		dTransport["passengers"] = []
		try:
			pPlot = pHead.plot()
			for i in range(pPlot.getNumUnits()):
				pCargo = pPlot.getUnit(i)
				pCarrier = pCargo.getTransportUnit()
				if pCarrier != None and not pCarrier.isNone() and pCarrier.getID() == pHead.getID() and pCargo.getYield() == YieldTypes.NO_YIELD:
					dTransport["passengers"].append(pCargo.getButton())
		except:
			pass

	# a ship with the native trade automation: no trade routes, the orders and the statistics are what the window shows of it
	def readNative(self, pGroup, pHead):
		dTransport = self.readTransport(pGroup, pHead)
		dTransport["native"] = True
		dTransport["auto"] = True
		dTransport["routes"] = []
		dTransport["assigned"] = {}
		dTransport["original"] = {}
		return dTransport

	def getAssignedCount(self, dTransport):
		iCount = 0
		for iRoute in dTransport["assigned"].keys():
			if dTransport["assigned"][iRoute]:
				iCount += 1
		return iCount

	# the heights of the columns: the area of the cargo and the orders (cyan) above the units, then the unit, its buttons and the table. At 1440p and 1080p the
	# area of the orders is higher in all views, so that more of its lines are seen (720p: not yet adapted)
	def updateColumnLayout(self):
		self.PASSENGER_SIZE = 24 # the icons of the passengers right of the word "Passengers:" (the first line of the orders area)
		self.PASSENGER_MAX = max(1, (self.COL_WIDTH - 100) / (self.PASSENGER_SIZE + 2)) # (the word "Passengers:" takes the left part of the line)
		self.ORDERS_H = 84
		if 1000 <= self.YResolution < 1400:
			# (user 2026-12-19, 1080p only: the area of the cyan text (cargo and an order of two lines) is low, the icons of the units and everything below move up; the columns are wider
			# there, so the order wraps rarely)
			self.ORDERS_H = 88 # (the cargo line and an order of two lines)
		elif self.YResolution >= 1060: # (1440p, user 2026-12-19; 720p: not adapted)
			self.ORDERS_H += 110
		self.HEADER_HEIGHT = 112
		if 1000 <= self.YResolution < 1400:
			self.HEADER_HEIGHT = 82 # (1080p: one row of buttons below the icon, see getHeaderButtonRect)
		self.HEAD_Y = self.ORDERS_Y + self.ORDERS_H + 4
		self.TABLE_Y = self.HEAD_Y + self.HEADER_HEIGHT - 6
		self.TABLE_HEIGHT = self.NAV_Y - self.TABLE_Y - 8

	def drawColumns(self):
		screen = self.getScreen()
		self.clearTip() # (the box shows a row of the statistics that may not be there any more)
		self.aStatLines = {}
		# the window of the total statistics stays open when the columns are drawn again (another page, a transport less or more, a change of the filters): it is made again at
		# the end for the new columns; the window of a single transport closes
		bTotal = (self.szPopup == "total")
		if self.iTypeFilter == 4:
			bTotal = True # (the table is the one view of the group of the other automations: it is always there, the single columns are not wanted)
		iTotalStep = self.iTotalShown
		if bTotal and self.tSelMarked and self.bSelFromRow and self.iSelectedUnit >= 0:
			self.iOtherFocusUnit = self.iSelectedUnit # (the row that was clicked is highlighted again in the table that is made again below)
		self.hidePopup() # (the tables are drawn again below)
		iNum = len(self.aVisible)
		iMaxFirst = max(0, iNum - self.iNumVisible)
		if self.iFirst > iMaxFirst:
			self.iFirst = iMaxFirst
		if self.iFirst < 0:
			self.iFirst = 0

		# the columns start at the left edge of their area, also when there are only a few
		iShown = min(self.iNumVisible, iNum - self.iFirst)
		iStartX = self.XResolution - self.MARGIN - self.iColsWidth # (the area of the columns is as far right as possible; the columns fill it from the left)

		self.aColumnX = []
		for iSlot in range(iShown):
			dTransport = self.Transports[self.aVisible[self.iFirst + iSlot]]
			iX = iStartX + iSlot * (self.COL_WIDTH + self.GAP)
			self.aColumnX.append(iX)
			self.drawHeader(iSlot, dTransport, iX)
			if self.iTypeFilter != 4:
				self.drawTable(iSlot, dTransport, iX) # (user 2026-12-16: the group of the other automations has no tables of the single units, only the one table)
		for iSlot in range(iShown, self.iUsedSlots):
			screen.hide("TROUnit" + str(iSlot))
			try:
				screen.deleteWidget("TROMark" + str(iSlot))
			except:
				pass
			try:
				screen.deleteWidget("TROHealth" + str(iSlot))
			except:
				pass
			screen.hide("TROName" + str(iSlot))
			screen.hide("TROInfo" + str(iSlot))
			screen.hide("TROManual" + str(iSlot))
			screen.hide("TROManualDone" + str(iSlot))
			screen.hide("TROSelectAll" + str(iSlot))
			screen.hide("TROOrders" + str(iSlot))
			self.hidePassengers(iSlot)
			screen.hide("TROStats" + str(iSlot))
			screen.hide("TROLog" + str(iSlot))
			screen.hide("TRODanger" + str(iSlot))
			screen.hide(self.getTableName(iSlot))
			screen.hide("TROColFrame" + chr(65 + iSlot))
		self.iUsedSlots = iShown
		self.drawTotalButton() # (its first step counts the columns of this page, the others depend on the group and the dropdowns)
		self.drawDangerAllButtons() # (they act on the marked transports or on the group)

		# the position label between the navigation buttons
		szPosition = localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_POSITION", (self.iFirst + min(1, iShown), self.iFirst + iShown, iNum))
		iPositionX = self.XResolution / 2
		iPositionJustify = CvUtil.FONT_CENTER_JUSTIFY
		if 1000 <= self.YResolution < 1400:
			# (user 2026-12-19, 1080p only: the box of the default page stands right of the middle, so the text ends left of it, right-aligned)
			iPositionX = self.XResolution - self.MARGIN - self.iColsWidth + 560 + 24 - 20
			iPositionJustify = CvUtil.FONT_RIGHT_JUSTIFY
		screen.setLabelAt("TROPosition", self.BACKGROUND_ID, u"<font=3>" + szPosition + u"</font>", iPositionJustify, iPositionX, self.NAV_Y + 6, 0, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)
		screen.show("TROPosition")
		if iNum <= self.iNumVisible:
			screen.hide("TROPrev")
			screen.hide("TRONext")
			screen.hide("TROPrevPage")
			screen.hide("TRONextPage")
		else:
			screen.show("TROPrev")
			screen.show("TRONext")
			screen.show("TROPrevPage")
			screen.show("TRONextPage")
		if bTotal: # (the table of the units stays open on another page, also in the group of the other automations)
			self.showTotal(iTotalStep, True)

	def drawHeader(self, iSlot, dTransport, iX):
		screen = self.getScreen()
		szUnit = "TROUnit" + str(iSlot)
		# a marked transport has a yellow frame (drawn first so that the icon stays on top and keeps getting the clicks)
		szMark = "TROMark" + str(iSlot)
		for szOld in (szMark, szUnit):
			try:
				screen.deleteWidget(szOld)
			except:
				pass
		if self.dMarked.has_key(dTransport["unit"]) or dTransport["unit"] == self.iRowFrameUnit:
			try:
				screen.addDDSGFC(szMark, ArtFileMgr.getInterfaceArtInfo("BUTTON_HILITE_SQUARE").getPath(), iX - 5, self.HEAD_Y - 5, 58, 58, WidgetTypes.WIDGET_GENERAL, -1, -1)
				screen.show(szMark)
			except:
				pass
		screen.setImageButton(szUnit, dTransport["button"], iX, self.HEAD_Y, 48, 48, WidgetTypes.WIDGET_GENERAL, BTN_UNIT + iSlot, -1)
		screen.show(szUnit)
		szName = dTransport["name"]
		if dTransport.get("otherAuto", False) and not dTransport.get("native", False) and self.iTypeFilter != 4:
			szName = szName + u"*" # (another automation than the full one: the tooltip of the unit names it)
		# a click on the name renames the transport
		screen.setTextAt("TROName" + str(iSlot), self.BACKGROUND_ID, u"<font=3b>" + szName + u"</font>", CvUtil.FONT_LEFT_JUSTIFY, iX + 56, self.HEAD_Y + 2, 0, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, BTN_RENAME + iSlot, -1)
		screen.show("TROName" + str(iSlot))
		self.drawHealth(iSlot, dTransport, iX)
		self.drawOrders(iSlot, dTransport, iX)
		self.drawInfo(iSlot, dTransport, iX)

	# (user 2026-12-16) the health bar below the icon of the unit: green while it is hardly hurt, yellow, then red; full if it is unhurt
	def drawHealth(self, iSlot, dTransport, iX):
		screen = self.getScreen()
		szBar = "TROHealth" + str(iSlot)
		try:
			screen.deleteWidget(szBar)
		except:
			pass
		fHealth = 1.0
		try:
			pUnit = gc.getPlayer(gc.getGame().getActivePlayer()).getUnit(dTransport["unit"])
			if pUnit != None and not pUnit.isNone() and pUnit.maxHitPoints() > 0:
				fHealth = max(0.0, min(1.0, float(pUnit.currHitPoints()) / pUnit.maxHitPoints()))
		except:
			pass
		if fHealth > 0.66:
			cBar = self.getChartColor("COLOR_POSITIVE_TEXT", "COLOR_CITY_BLUE")
		elif fHealth > 0.33:
			cBar = self.getChartColor("COLOR_YELLOW", "COLOR_CITY_BLUE")
		else:
			cBar = self.getChartColor("COLOR_NEGATIVE_TEXT", "COLOR_EMPTY")
		screen.addStackedBarGFC(szBar, iX, self.HEAD_Y + 49, 48, 16, InfoBarTypes.NUM_INFOBAR_TYPES, WidgetTypes.WIDGET_GENERAL, -1, -1)
		screen.setStackedBarColors(szBar, InfoBarTypes.INFOBAR_STORED, cBar)
		screen.setStackedBarColors(szBar, InfoBarTypes.INFOBAR_RATE, cBar)
		screen.setStackedBarColors(szBar, InfoBarTypes.INFOBAR_RATE_EXTRA, cBar)
		screen.setStackedBarColors(szBar, InfoBarTypes.INFOBAR_EMPTY, self.getChartColor("COLOR_EMPTY", "COLOR_EMPTY"))
		screen.setBarPercentage(szBar, InfoBarTypes.INFOBAR_STORED, fHealth)
		screen.setBarPercentage(szBar, InfoBarTypes.INFOBAR_RATE, 0.0)
		screen.setBarPercentage(szBar, InfoBarTypes.INFOBAR_RATE_EXTRA, 0.0)
		screen.setBarPercentage(szBar, InfoBarTypes.INFOBAR_EMPTY, 1.0)
		screen.show(szBar)

	# above the unit: what it carries and its current order (the cyan lines of the tooltip)
	# the place of a button in the header of a column, relative to the column and the icon row: (x, y, width, height). At 1080p (user 2026-12-19) all buttons stand in one row
	# right of the icon (set to manual, select all, statistics, log, enemies), so that the header is lower and the tables get more height; elsewhere in two rows
	def getHeaderButtonRect(self, szKind):
		if 1000 <= self.YResolution < 1400:
			return {"manual": (56, 46, 96, 26), "all": (157, 46, 82, 26), "stats": (244, 46, 70, 26), "log": (319, 46, 44, 26), "danger": (368, 46, 108, 26)}[szKind]
		return {"manual": (56, 46, 170, 26), "all": (56, 76, 170, 26), "stats": (234, 76, 82, 26), "log": (322, 76, 82, 26), "danger": (234, 46, 170, 26)}[szKind]

	def drawOrders(self, iSlot, dTransport, iX):
		screen = self.getScreen()
		szName = "TROOrders" + str(iSlot)
		szCargo = dTransport.get("cargo", u"")
		aPassengers = dTransport.get("passengers", [])
		self.hidePassengers(iSlot)
		szPassengerLine = u""
		iPassengerLabelW = 0
		if len(aPassengers) > 0:
			# the passengers are not counted ("4 passengers") but shown: the first line of the column is the word, their unit icons stand right of it (user 2026-12-22: the
			# cargo line may wrap to two lines, so the word cannot stay at its end: the place of the icons would not be known); below it the cargo, then the cyan orders
			szCount = localText.getText("TXT_KEY_WTP_TRO_PASSENGERS", (len(aPassengers),))
			if szCargo.find(szCount) >= 0:
				szCargo = szCargo.replace(szCount, u"").rstrip()
			szLabel = localText.getText("TXT_KEY_WTP_TRO_PASSENGERS_LIST", ())
			szPassengerLine = u"<font=3b>" + szLabel + u"</font>\n"
			iPassengerLabelW = 8 * len(szLabel) + 10
		szText = localText.getText("TXT_KEY_WTP_TRO_CARGO", (szCargo,))
		szOrders = dTransport.get("orders", u"")
		if len(szOrders) == 0:
			szOrders = localText.getText("TXT_KEY_WTP_TRO_ORDER_NONE", ())
		else:
			szOrders = szOrders.replace(u"\n", u"  ")
		szOrders = self.colorTag(self.getChartColor("COLOR_CYAN", "COLOR_HIGHLIGHT_TEXT")) + szOrders + u"</color>" # (cyan as the orders of the tooltip of the game)
		szText = szPassengerLine + u"<font=3b>" + szText + u"</font>\n" + u"<font=3>" + szOrders + u"</font>" # (the cargo line in bold, the order below as before)
		screen.addMultilineText(szName, szText, iX, self.ORDERS_Y, self.COL_WIDTH, self.ORDERS_H, WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_LEFT_JUSTIFY)
		screen.show(szName)
		for i in range(min(len(aPassengers), self.PASSENGER_MAX)):
			szIcon = "TROPass" + str(iSlot) + "_" + str(i)
			screen.setImageButton(szIcon, aPassengers[i], iX + iPassengerLabelW + i * (self.PASSENGER_SIZE + 2), self.ORDERS_Y - 1, self.PASSENGER_SIZE, self.PASSENGER_SIZE, WidgetTypes.WIDGET_GENERAL, -1, -1)
			screen.show(szIcon)

	# the unit icons of the passengers above a column (drawOrders) are taken away again
	def hidePassengers(self, iSlot):
		screen = self.getScreen()
		for i in range(self.PASSENGER_MAX):
			try:
				screen.deleteWidget("TROPass" + str(iSlot) + "_" + str(i))
			except:
				pass

	def drawInfo(self, iSlot, dTransport, iX):
		screen = self.getScreen()
		szInfo = dTransport["where"]
		if not self.isStatsView(dTransport):
			szInfo = szInfo + u"   " + localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_ASSIGNED", (self.getAssignedCount(dTransport), len(dTransport["routes"])))
		screen.setLabelAt("TROInfo" + str(iSlot), self.BACKGROUND_ID, u"<font=2>" + szInfo + u"</font>", CvUtil.FONT_LEFT_JUSTIFY, iX + 56, self.HEAD_Y + 28, 0, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)
		screen.show("TROInfo" + str(iSlot))
		# a transport with an automation (full automation or trade routes) can be set back to manual here; afterwards a red text says so
		szManual = "TROManual" + str(iSlot)
		szDone = "TROManualDone" + str(iSlot)
		if dTransport.get("manualSet", False):
			screen.hide(szManual)
			screen.setTextAt(szDone, self.BACKGROUND_ID, u"<font=3b><color=255,60,60>" + localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_MANUAL_DONE", ()) + u"</color></font>", CvUtil.FONT_LEFT_JUSTIFY, iX + 56, self.HEAD_Y + 50, 0, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, BTN_MANUAL_UNDO + iSlot, -1) # (a click puts the transport back)
			screen.show(szDone)
		elif dTransport["auto"] or self.getAssignedCount(dTransport) > 0 or self.iTypeFilter == 4:
			screen.hide(szDone)
			(iBX, iBY, iBW, iBH) = self.getHeaderButtonRect("manual")
			screen.setButtonGFC(szManual, u"<font=2>" + localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_MANUAL", ()) + u"</font>", "", iX + iBX, self.HEAD_Y + iBY, iBW, iBH, WidgetTypes.WIDGET_GENERAL, BTN_MANUAL + iSlot, -1, ButtonStyles.BUTTON_STYLE_STANDARD)
			screen.show(szManual)
		else:
			screen.hide(szManual)
			screen.hide(szDone)
		# below it: all listed routes for this transport (a second click takes the change back, as long as this screen is open)
		szAll = "TROSelectAll" + str(iSlot)
		if len(dTransport["routes"]) > 0 and not self.isStatsView(dTransport):
			szKey = "TXT_KEY_WTP_TRANSPORT_OVERVIEW_SELECT_ALL"
			if dTransport.get("selectUndo", None) is not None:
				szKey = "TXT_KEY_WTP_TRANSPORT_OVERVIEW_SELECT_ALL_UNDO"
			(iBX, iBY, iBW, iBH) = self.getHeaderButtonRect("all")
			screen.setButtonGFC(szAll, u"<font=2>" + localText.getText(szKey, ()) + u"</font>", "", iX + iBX, self.HEAD_Y + iBY, iBW, iBH, WidgetTypes.WIDGET_GENERAL, BTN_SELECT_ALL + iSlot, -1, ButtonStyles.BUTTON_STYLE_STANDARD)
			screen.show(szAll)
		else:
			screen.hide(szAll)
		if self.iTypeFilter == 4:
			# (the units with another automation have no statistics and no log, and nothing about enemies that stop a transport)
			for szKind in ("TROStats", "TROLog", "TRODanger"):
				try:
					screen.deleteWidget(szKind + str(iSlot))
				except:
					pass
			return
		# right of it: the statistics and the log of the transport (a window of their own over the tables)
		for (szKind, szKey, iData, szRect) in (("TROStats", "TXT_KEY_WTP_TRO_BTN_STATS", BTN_STATS, "stats"), ("TROLog", "TXT_KEY_WTP_TRO_BTN_LOG", BTN_LOG, "log")):
			(iBX, iBY, iBW, iBH) = self.getHeaderButtonRect(szRect)
			screen.setButtonGFC(szKind + str(iSlot), u"<font=2>" + localText.getText(szKey, ()) + u"</font>", "", iX + iBX, self.HEAD_Y + iBY, iBW, iBH, WidgetTypes.WIDGET_GENERAL, iData + iSlot, -1, ButtonStyles.BUTTON_STYLE_STANDARD)
			screen.show(szKind + str(iSlot))
		# right of it: what the transport does when enemies of its own kind come near (ships, or land units for wagons): stop and wait for
		# orders, or go on with its routes and only keep out of their way
		szDanger = "TRODanger" + str(iSlot)
		szKey = "TXT_KEY_WTP_TRANSPORT_OVERVIEW_DANGER_STOP"
		if dTransport.get("evade", False):
			szKey = "TXT_KEY_WTP_TRANSPORT_OVERVIEW_DANGER_EVADE"
		(iBX, iBY, iBW, iBH) = self.getHeaderButtonRect("danger")
		screen.setButtonGFC(szDanger, u"<font=2>" + localText.getText(szKey, ()) + u"</font>", "", iX + iBX, self.HEAD_Y + iBY, iBW, iBH, WidgetTypes.WIDGET_GENERAL, BTN_DANGER + iSlot, -1, ButtonStyles.BUTTON_STYLE_STANDARD)
		screen.show(szDanger)

	# the frame of a column behind its table: the panel of the tooltip box (rounded corners), down to the lower edge of the tooltip box (getTipRect). It starts below the upper edge of the table, behind the header band of the
	# table, so that only the lower corners are rounded (the upper ones stay as the band has them); the table has no frame of its own (see COLUMN_PLAIN_TABLE), so that
	# no second, square frame lies inside of the rounded one
	def drawColumnFrame(self, iSlot, iX):
		screen = self.getScreen()
		szFrame = "TROColFrame" + chr(65 + iSlot)
		try:
			screen.deleteWidget(szFrame)
		except:
			pass
		iTop = self.TABLE_Y + 10
		screen.addPanel(szFrame, u"", u"", False, False, iX, iTop, self.COL_WIDTH, self.TABLE_Y + self.TABLE_HEIGHT + 6 - iTop, PanelStyles.PANEL_STYLE_IN, WidgetTypes.WIDGET_GENERAL, -1, -1)
		screen.show(szFrame)

	# the table of a column, inside of its frame
	def addColumnTable(self, szTable, iColumns, iX):
		screen = self.getScreen()
		if COLUMN_PLAIN_TABLE:
			screen.addTableControlGFC(szTable, iColumns, iX, self.TABLE_Y, self.COL_WIDTH, self.TABLE_HEIGHT + 2, True, False, 32, 32, TableStyles.TABLE_STYLE_EMPTY)
		else:
			screen.addTableControlGFC(szTable, iColumns, iX, self.TABLE_Y, self.COL_WIDTH, self.TABLE_HEIGHT, True, False, 32, 32, TableStyles.TABLE_STYLE_STANDARD)
			screen.setStyle(szTable, "Table_StandardCiv_Style")

	def drawTable(self, iSlot, dTransport, iX):
		screen = self.getScreen()
		szTable = self.getTableName(iSlot)
		if self.iTypeFilter == 4:
			self.drawOtherTable(iSlot, dTransport, iX)
			return
		if self.isStatsView(dTransport):
			self.drawNativeTable(iSlot, dTransport, iX)
			return
		self.drawColumnFrame(iSlot, iX)
		self.addColumnTable(szTable, 6, iX)
		screen.enableSort(szTable)
		screen.enableSelect(szTable, False)
		iCityWidth = (self.COL_WIDTH - 32 - 32 - 44 - 24) / 2
		screen.setTableColumnHeader(szTable, 0, u"id", 0)
		screen.setTableColumnHeader(szTable, 1, u"", 32)
		screen.setTableColumnHeader(szTable, 2, u"", 32)
		screen.setTableColumnHeader(szTable, 3, localText.getText("TXT_KEY_TRADE_ROUTES_MAIN_TABLE_3", ()), iCityWidth)
		screen.setTableColumnHeader(szTable, 4, localText.getText("TXT_KEY_TRADE_ROUTES_MAIN_TABLE_4", ()), iCityWidth)
		screen.setTableColumnHeader(szTable, 5, localText.getText("TXT_KEY_TRADE_ROUTES_MAIN_TABLE_5", ()), 44)
		aRoutes = []
		szQuery = self.szQuery.lower()
		for tRoute in dTransport["routes"]:
			if dTransport.get("nameMatch", False) or self.routeMatches(tRoute, szQuery):
				aRoutes.append(tRoute)
		self.aShownRoutes[iSlot] = aRoutes
		for iRow in range(len(aRoutes)):
			screen.appendTableRow(szTable)
			screen.setTableRowHeight(szTable, iRow, self.ROW_HEIGHT)
			self.fillRow(szTable, iRow, aRoutes[iRow], dTransport["assigned"][aRoutes[iRow][4]])
		screen.show(szTable)

	# the views of the fully automatic transports and of the native trade need no routes to pick: the table shows the statistics of the transport
	def isStatsView(self, dTransport):
		return dTransport.get("native", False) or self.iTypeFilter == 1 or self.iTypeFilter == 4

	# a transport without routes to pick (see isStatsView): its table shows the statistics of the ship (the rows of its statistics window)
	def drawNativeTable(self, iSlot, dTransport, iX):
		screen = self.getScreen()
		szTable = self.getTableName(iSlot)
		self.aShownRoutes[iSlot] = []
		self.drawColumnFrame(iSlot, iX)
		self.addColumnTable(szTable, 1, iX)
		screen.enableSelect(szTable, False)
		screen.setTableColumnHeader(szTable, 0, localText.getText("TXT_KEY_WTP_TRANSPORT_STATS", ()), self.COL_WIDTH - 24)
		aLines = self.getStatLines(self.getStatsText(dTransport["unit"]), False)
		if len(aLines) == 0:
			aLines = [localText.getText("TXT_KEY_WTP_TRO_STATS_NONE", ())]
		self.aStatLines[iSlot] = aLines
		for iRow in range(len(aLines)):
			screen.appendTableRow(szTable)
			screen.setTableRowHeight(szTable, iRow, self.STAT_ROW_H)
			screen.setTableText(szTable, 0, iRow, u"<font=2>" + aLines[iRow] + u"</font>", "", WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_LEFT_JUSTIFY)
		screen.show(szTable)

	# the table of a unit in the group "other automations": a few facts about it instead of statistics (it has none): its automation, the kind of unit, strength and moves, the
	# treasure it is or carries
	def drawOtherTable(self, iSlot, dTransport, iX):
		screen = self.getScreen()
		szTable = self.getTableName(iSlot)
		self.aShownRoutes[iSlot] = []
		self.drawColumnFrame(iSlot, iX)
		self.addColumnTable(szTable, 1, iX)
		screen.enableSelect(szTable, False)
		screen.setTableColumnHeader(szTable, 0, localText.getText("TXT_KEY_WTP_TRO_OTH_HEAD", ()), self.COL_WIDTH - 24)
		aLines = self.getOtherLines(dTransport)
		self.aStatLines[iSlot] = aLines
		for iRow in range(len(aLines)):
			screen.appendTableRow(szTable)
			screen.setTableRowHeight(szTable, iRow, self.STAT_ROW_H)
			screen.setTableText(szTable, 0, iRow, u"<font=2>" + aLines[iRow] + u"</font>", "", WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_LEFT_JUSTIFY)
		screen.show(szTable)

	# the automation of a unit in the group "other automations" as the facts show it: a transport without automation that is listed for its units or its GoTo has none to name
	# (user 2026-12-16) a unit that the DLL sent on its way after the expert queue or from a settlement with a waypoint carries the target in its script data
	# ("WTP_EQ:x:y", "WTP_WP:x:y"): while it still heads for that target (the go-to order or the travel automation) it is listed as that automation, not as a plain go-to.
	# Returns "EQ", "WP" or None
	def getOriginTag(self, dTransport):
		try:
			pUnit = self.player.getUnit(dTransport["unit"])
			szData = pUnit.getScriptData()
			if szData[:7] != "WTP_EQ:" and szData[:7] != "WTP_WP:":
				return None
			aParts = szData.split(":")
			iX = int(aParts[1])
			iY = int(aParts[2])
			if pUnit.getX() == iX and pUnit.getY() == iY:
				return None
			pGroup = pUnit.getGroup()
			bHeads = False
			if int(pGroup.getAutomateType()) == int(AutomateTypes.AUTOMATE_TRAVEL):
				bHeads = True
			else:
				iLen = pGroup.getLengthMissionQueue()
				if iLen > 0 and pGroup.getMissionData1(iLen - 1) == iX and pGroup.getMissionData2(iLen - 1) == iY:
					bHeads = True
			if bHeads:
				return szData[4:6]
		except:
			pass
		return None

	def getOtherAutoName(self, dTransport):
		szTag = self.getOriginTag(dTransport)
		if szTag is not None:
			return localText.getText("TXT_KEY_WTP_TRO_OTH_ORIGIN_" + szTag, ())
		szName = dTransport.get("autoName", u"")
		if len(szName) == 0 or szName == u"?":
			if dTransport.get("moving", False):
				return localText.getText("TXT_KEY_WTP_TRO_OTH_GOTO", ())
			if dTransport.get("unitsAboard", False):
				return localText.getText("TXT_KEY_WTP_TRO_OTH_CARRIES", ())
			# (the table of the other groups: the kind of the transport as the dropdown names it)
			if self.iTypeFilter == 0:
				return localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_TYPE_ROUTES", ())
			if self.iTypeFilter == 1:
				return localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_TYPE_AUTO", ())
			if self.iTypeFilter == 2:
				return localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_TYPE_NATIVE", ())
			if self.iTypeFilter == 3:
				return localText.getText("TXT_KEY_WTP_TRANSPORT_OVERVIEW_TYPE_MANUAL", ())
			return u"-"
		return szName

	def getOtherLines(self, dTransport):
		aLines = []
		pUnit = self.player.getUnit(dTransport["unit"])
		if pUnit == None or pUnit.isNone():
			return aLines
		aLines.append(localText.getText("TXT_KEY_WTP_TRO_OTH_AUTOMATION", (self.getOtherAutoName(dTransport),)))
		aLines.append(localText.getText("TXT_KEY_WTP_TRO_OTH_UNIT", (gc.getUnitInfo(pUnit.getUnitType()).getDescription(),)))
		try:
			iStrength = pUnit.baseCombatStr()
			if iStrength > 0:
				aLines.append(localText.getText("TXT_KEY_WTP_TRO_OTH_STRENGTH", (iStrength,)))
			aLines.append(localText.getText("TXT_KEY_WTP_TRO_OTH_MOVES", (pUnit.baseMoves(),)))
		except:
			pass
		iTreasure = self.getTreasure(pUnit)
		if iTreasure > 0:
			aLines.append(localText.getText("TXT_KEY_WTP_TRO_OTH_TREASURE", (self.groupDigits(iTreasure) + u" %c" % gc.getSymbolID(FontSymbols.GOLD_CHAR),)))
		return aLines

	# the gold of the treasure that a unit is (a treasure) or has on board (a treasure ship): the units on its plot that sit in it
	def getTreasure(self, pUnit):
		iSum = 0
		try:
			if gc.getUnitInfo(pUnit.getUnitType()).isTreasure():
				iSum += pUnit.getYieldStored()
			pPlot = pUnit.plot()
			if pPlot != None and not pPlot.isNone():
				for i in range(pPlot.getNumUnits()):
					pCargo = pPlot.getUnit(i)
					pCarrier = pCargo.getTransportUnit()
					if pCarrier != None and not pCarrier.isNone() and pCarrier.getID() == pUnit.getID() and gc.getUnitInfo(pCargo.getUnitType()).isTreasure():
						iSum += pCargo.getYieldStored()
		except:
			pass
		return iSum

	# the group "other automations" always shows its table of units: it opens in the window of the total statistics as soon as the group is chosen (dropdown, Shift + click on the
	# automation button in the HUD); with the window open already the new list is made by drawColumns
	# iUnit (Shift + click on a marked automation button of the HUD): the row of the unit is highlighted and the unit and its destination blink on the minimap
	def openOtherTable(self, iUnit = -1):
		self.iOtherFocusUnit = iUnit
		self.szOtherTopAuto = None
		if iUnit >= 0:
			for dTransport in self.Transports:
				if dTransport["unit"] == iUnit:
					self.szOtherTopAuto = self.getOtherAutoName(dTransport)
					break
		if self.iTypeFilter != 4 or self.szPopup == "total":
			if iUnit >= 0 and self.iTypeFilter == 4:
				try:
					self.showTotal(1)
				except:
					pass
			return
		try:
			self.showTotal(1) # (all units of the group, not only the shown page)
		except:
			pass

	# where a unit of the group "other automations" is headed: (x, y, text) or None. The last move order of its group (GoTo, move to a plot); else the last pair of coordinates in the
	# cyan text of its orders (the DLL writes the destination of the expert queue and of the trade there, "Heads for Chota (47, 93)")
	def getDestination(self, dTransport):
		iX = -1
		iY = -1
		try:
			# the unit with the patrol automation: the destination is the plot that it patrols around (the colony where the automation was switched on; new DLL function); its moves
			# of the day (healing, an attack) are no destination
			iCenter = self.player.getUnit(dTransport["unit"]).getPatrolCenter()
			if iCenter >= 0:
				pCenterPlot = gc.getMap().plotByIndex(iCenter)
				iX = pCenterPlot.getX()
				iY = pCenterPlot.getY()
		except:
			pass
		if iX < 0:
			try:
				pUnit = self.player.getUnit(dTransport["unit"])
				pGroup = pUnit.getGroup()
				iLen = pGroup.getLengthMissionQueue()
				for i in range(iLen - 1, -1, -1):
					iMission = pGroup.getMissionType(i)
					if iMission == int(MissionTypes.MISSION_MOVE_TO) or iMission == int(MissionTypes.MISSION_ROUTE_TO):
						iX = pGroup.getMissionData1(i)
						iY = pGroup.getMissionData2(i)
						break
			except:
				pass
		if iX < 0:
			aFound = re.findall(u"\\((\\d+),\\s*(\\d+)\\)", dTransport.get("orders", u""))
			if len(aFound) > 0:
				iX = int(aFound[-1][0])
				iY = int(aFound[-1][1])
		if iX < 0 or iY < 0:
			return None
		szText = u"(%d, %d)" % (iX, iY)
		try:
			pPlot = gc.getMap().plot(iX, iY)
			if pPlot != None and not pPlot.isNone() and pPlot.isCity():
				szText = pPlot.getPlotCity().getName() + u" " + szText
		except:
			pass
		return (iX, iY, szText)

	# the rows of the table of the units of the group, sorted by the chosen column: (sort key, name, automation, position, destination text, distance text, unit ID, destination (x, y) or None)
	# the entry of a unit in the list: every unit has an entry of its own in the group "other automations" (see addGroupMembers), so a row is one unit
	def getGroupMembers(self, dTransport):
		pUnit = self.player.getUnit(dTransport["unit"])
		if pUnit == None or pUnit.isNone():
			return []
		return [(dTransport["unit"], dTransport["name"], pUnit)]

	# the units of a selection group, the head first: two ships that were sent out together are one group with one automation, but the window lists every unit of its own
	# (a column, a row), never as a group. Units on board (cargo) are not listed
	def getGroupUnits(self, pGroup, pHead):
		aUnits = [pHead]
		try:
			for i in range(pGroup.getNumUnits()):
				pMember = pGroup.getUnitAt(i)
				if pMember == None or pMember.isNone() or pMember.isCargo() or pMember.getID() == pHead.getID():
					continue
				aUnits.append(pMember)
		except:
			pass
		return aUnits

	def getOtherRows(self, aUnits):
		aRows = []
		for dTransport in self.Transports:
			if not (dTransport["unit"] in aUnits):
				continue
			for (iUnit, szUnitName, pUnit) in self.getGroupMembers(dTransport):
				aRows.append(self.getOtherRow(dTransport, iUnit, szUnitName, pUnit))
		aRows.sort()
		if self.bOtherSortDesc:
			aRows.reverse()
		return self.putTopAutomationFirst(aRows)

	# one row of the table: the unit pUnit of the group that the entry dTransport stands for
	def getOtherRow(self, dTransport, iUnit, szUnitName, pUnit):
		if True:
			szAuto = self.getOtherAutoName(dTransport)
			szWhere = dTransport.get("where", u"")
			tDest = self.getDestination(dTransport)
			szDest = u"-"
			iDist = -1
			tPoint = None
			if tDest is not None:
				szDest = tDest[2]
				tPoint = (tDest[0], tDest[1])
				try:
					iDist = max(abs(tDest[0] - pUnit.getX()), abs(tDest[1] - pUnit.getY()))
				except:
					iDist = -1
			szDist = u""
			iTurns = -1
			if iDist >= 0:
				szDist = u"%d" % iDist
				# the turns that it will probably need: the turns of the path that the game itself finds (terrain, roads, rivers, the moves of the unit; new DLL function); with an older
				# DLL (or no path) the distance in tiles by the moves per turn, rounded up
				try:
					iTurns = pUnit.getPathTurnsTo(gc.getMap().plot(tDest[0], tDest[1]))
				except:
					iTurns = -1
				if iTurns < 0:
					iMoves = max(1, pUnit.baseMoves())
					iTurns = (iDist + iMoves - 1) / iMoves
			szTurns = u""
			if iTurns >= 0:
				szTurns = u"%d" % iTurns
			iSince = dTransport.get("autoSince", -1) # (the turn the automation was switched on; none for a unit that is only on its way)
			szSince = u""
			if iSince >= 0 and dTransport.get("autoType", -1) >= 0:
				szSince = u"%d" % iSince
			(szCargo, iCargoAmount, szValue, iCargoValue) = self.getCargoCells(pUnit)
			szHealth = u""
			iHealth = -1
			try:
				iHealth = pUnit.currHitPoints()
				szHealth = u"%d/%d" % (iHealth, pUnit.maxHitPoints())
			except:
				pass
			if self.iOtherSortCol == 0:
				aKey = szUnitName
			elif self.iOtherSortCol == 1:
				aKey = iHealth
			elif self.iOtherSortCol == 2:
				aKey = szAuto
			elif self.iOtherSortCol == 3:
				aKey = szWhere
			elif self.iOtherSortCol == 4:
				aKey = szDest
			elif self.iOtherSortCol == 5:
				aKey = iCargoAmount
			elif self.iOtherSortCol == 6:
				aKey = iCargoValue
			elif self.iOtherSortCol == 7:
				aKey = iDist
			elif self.iOtherSortCol == 8:
				aKey = iTurns
			else:
				aKey = iSince
			return (aKey, szUnitName, iUnit, szAuto, szWhere, szDest, szDist, szTurns, tPoint, szSince, szCargo, szValue, szHealth)

	# (user 2026-12-16) the cargo of a transport for the table: the goods as amount and icon, the amount in all, and their value (at the price that Europe pays) with the treasure
	# counted as gold. Returns (text of the goods, amount, text of the value, value)
	def getCargoCells(self, pUnit):
		aAmounts = {}
		iTreasure = 0
		szIcons = u"" # (the units on board: their icons in a row)
		try:
			iTreasure = self.getTreasure(pUnit)
			pPlot = pUnit.plot()
			if pPlot != None and not pPlot.isNone():
				for i in range(pPlot.getNumUnits()):
					pCargo = pPlot.getUnit(i)
					pCarrier = pCargo.getTransportUnit()
					if pCarrier == None or pCarrier.isNone() or pCarrier.getID() != pUnit.getID():
						continue
					if gc.getUnitInfo(pCargo.getUnitType()).isTreasure():
						continue
					eYield = pCargo.getYield()
					if eYield < 0:
						try:
							szIcons = szIcons + u"<img=%s size=20></img>" % str(pCargo.getButton())
						except:
							pass
						continue
					if eYield >= 0 and pCargo.getYieldStored() > 0:
						aAmounts[eYield] = aAmounts.get(eYield, 0) + pCargo.getYieldStored()
		except:
			pass
		szCargo = szIcons
		iAmount = 0
		iValue = 0
		aYields = aAmounts.keys()
		aYields.sort()
		for eYield in aYields:
			if len(szCargo) > 0:
				szCargo = szCargo + u" "
			szCargo = szCargo + u"%d%c" % (aAmounts[eYield], gc.getYieldInfo(eYield).getChar())
			iAmount += aAmounts[eYield]
		# (user 2026-12-22) the value is always the profit in Europe (with its price rules, as the tooltip of the ship shows it), so it stays comparable with the
		# other displays that take the price of Europe as the basis; the harbours of Africa and Port Royal are only in the tooltip
		for eYield in aYields:
			try:
				iValue += self.player.getSellToEuropeProfit(eYield, aAmounts[eYield])
			except:
				pass
		if iTreasure > 0:
			if len(szCargo) > 0:
				szCargo = szCargo + u" "
			szCargo = szCargo + u"%d%c" % (iTreasure, gc.getSymbolID(FontSymbols.GOLD_CHAR))
			iAmount += iTreasure
			iValue += iTreasure
		szValue = u""
		if iValue > 0:
			szValue = self.groupDigits(iValue) + u" %c" % gc.getSymbolID(FontSymbols.GOLD_CHAR)
		return (szCargo, iAmount, szValue, iValue)

	# (ties are by the name and the unit, so the order stays the same from click to click)
	def putTopAutomationFirst(self, aRows):
		if self.szOtherTopAuto is not None and self.iOtherSortCol == 2:
			# the table was opened by a Shift + click on an automation button of the HUD: the automation of the unit that was asked for comes first (the rest stays in order)
			aFirst = []
			aRest = []
			for tRow in aRows:
				if tRow[3] == self.szOtherTopAuto:
					aFirst.append(tRow)
				else:
					aRest.append(tRow)
			aRows = aFirst + aRest
		return aRows

	# the table of the window of the total statistics for the group "other automations": a row per unit with its automation, position, destination and distance; a click on a header
	# sorts it (the same column turns the direction), a click on a row shows the unit and its destination as X on the minimap
	def fillOtherTable(self, aUnits, iX, iTableW, iHeadY):
		screen = self.getScreen()
		aColumns = ["TXT_KEY_WTP_TRO_OTH_COL_UNIT", "TXT_KEY_WTP_TRO_OTH_COL_HEALTH", "TXT_KEY_WTP_TRO_OTH_COL_AUTOMATION", "TXT_KEY_WTP_TRO_OTH_COL_POSITION", "TXT_KEY_WTP_TRO_OTH_COL_DEST", "TXT_KEY_WTP_TRO_OTH_COL_CARGO", "TXT_KEY_WTP_TRO_OTH_COL_VALUE", "TXT_KEY_WTP_TRO_OTH_COL_DISTANCE", "TXT_KEY_WTP_TRO_OTH_COL_TURNS", "TXT_KEY_WTP_TRO_OTH_COL_SINCE"]
		# the number columns are as wide as their headings, the rest goes to the automation, the position and the destination
		iNameW = 300
		iHealthW = 90
		iCargoW = 240
		iValueW = 120
		iDistW = 120
		iTurnsW = 70
		iSinceW = 100
		iAutoPercent = 35
		iWherePercent = 22
		if 1000 <= self.YResolution < 1400:
			# (user 2026-12-19, 1080p only: the columns right of the destination and the unit column are narrower, so that the automation, the position and
			# the destination are readable; 1440p and 720p keep their widths)
			iNameW = 240
			iHealthW = 70
			iCargoW = 120
			iValueW = 85
			iDistW = 90
			iTurnsW = 55
			iSinceW = 80
			iAutoPercent = 40 # ("Automate Treasure", "On its way (...)" need the room; the destination is mostly empty or a short name)
			iWherePercent = 28
		iRest = iTableW - iNameW - iHealthW - iCargoW - iValueW - iDistW - iTurnsW - iSinceW - 24
		iAutoW = iRest * iAutoPercent / 100
		iWhereW = iRest * iWherePercent / 100
		aWidths = [iNameW, iHealthW, iAutoW, iWhereW, iRest - iAutoW - iWhereW, iCargoW, iValueW, iDistW, iTurnsW, iSinceW]
		aTexts = []
		aMarks = []
		aOpens = []
		b1080 = (1000 <= self.YResolution < 1400)
		for i in range(len(aColumns)):
			szHeadText = localText.getText(aColumns[i], ())
			if b1080:
				# (user 2026-12-19, 1080p only: no second header line in this table; the addition in brackets ("(tiles)") falls away instead)
				szHeadText = re.sub(u"\\s*\\([^)]*\\)", u"", szHeadText)
			aTexts.append(szHeadText)
			if i == self.iOtherSortCol:
				if self.bOtherSortDesc:
					aMarks.append(u" v")
				else:
					aMarks.append(u" ^")
				aOpens.append(self.colorTag(self.getChartColor("COLOR_HIGHLIGHT_TEXT", "COLOR_YELLOW")))
			else:
				aMarks.append(u"")
				aOpens.append(u"")
		# (a heading that does not fit its column gets two lines: the table that was made before is made again below a band with the first lines, see CvTroLook.addHeadedTable;
		# the rows are filled below, so nothing is lost)
		self.removeWidget(screen, "TROPopupTable")
		self.removeWidget(screen, "TROPopupHead")
		iBand = CvTroLook.addHeadedTable(screen, "TROPopupTable", "TROPopupHead", aTexts, aWidths, aMarks, aOpens, iX, iHeadY, iTableW, self.TABLE_HEIGHT - 80, not b1080)
		iColX = iX
		for i in range(len(aColumns)):
			# a transparent button over the header: the click sorts the table (the header of the game reports no clicks)
			szSortButton = "TROChartS" + self.nextChartId()
			screen.setButtonGFC(szSortButton, u"", "", iColX, iHeadY, aWidths[i], iBand + CvTroLook.HEAD_H, WidgetTypes.WIDGET_GENERAL, BTN_OTHER_SORT + i, -1, ButtonStyles.BUTTON_STYLE_LABEL)
			self.aChartWidgets.append(szSortButton)
			iColX += aWidths[i]
		self.aOtherRows = []
		self.aOtherCells = [] # the texts of the cells per row (paintOtherRow)
		self.aOtherButtons = [] # the unit icon of every row (left of the name)
		aRows = self.getOtherRows(aUnits)
		for (aKey, szName, iUnit, szAuto, szWhere, szDest, szDist, szTurns, tPoint, szSince, szCargo, szValue, szHealth) in aRows:
			iRow = screen.appendTableRow("TROPopupTable")
			screen.setTableRowHeight("TROPopupTable", iRow, OTHER_ROW_HEIGHT) # (higher than the other tables: the unit icon stands left of the name)
			self.aOtherRows.append((iUnit, tPoint))
			aCells = [szName, szHealth, szAuto, szWhere, szDest, szCargo, szValue, szDist, szTurns, szSince]
			self.aOtherCells.append(aCells)
			szButton = "" # (the path of the icon is a plain string, not unicode: setTableText takes no other)
			try:
				szButton = str(self.player.getUnit(iUnit).getButton())
			except:
				szButton = ""
			self.aOtherButtons.append(szButton)
			for i in range(len(aCells)):
				iJustify = CvUtil.FONT_LEFT_JUSTIFY
				if i >= 6:
					iJustify = CvUtil.FONT_RIGHT_JUSTIFY
				szCellButton = ""
				if i == 0:
					szCellButton = szButton
				screen.setTableText("TROPopupTable", i, iRow, u"<font=2>" + aCells[i] + u"</font>", szCellButton, WidgetTypes.WIDGET_GENERAL, -1, -1, iJustify)
		# the row of the unit that was asked for (Shift + click in the HUD) or that was clicked before (the table is made again when it is sorted): highlighted
		if self.iOtherFocusUnit >= 0:
			for iRow in range(len(self.aOtherRows)):
				if self.aOtherRows[iRow][0] == self.iOtherFocusUnit:
					self.iSelectedUnit = self.iOtherFocusUnit
					self.tSelDest = self.aOtherRows[iRow][1]
					self.tSelMarked = True
					self.bSelFromRow = True
					break
			self.iOtherFocusUnit = -1
		if self.tSelMarked:
			for iRow in range(len(self.aOtherRows)):
				if self.aOtherRows[iRow][0] == self.iSelectedUnit:
					self.paintOtherRow(iRow, True)
					break

	# a row of the table of the group "other automations" in the color of the highlight (the unit that was clicked or asked for), or in the normal color again
	def paintOtherRow(self, iRow, bOn):
		try:
			screen = self.getScreen()
			aCells = self.aOtherCells[iRow]
			szOpen = u""
			szClose = u""
			if bOn:
				szOpen = self.colorTag(self.getChartColor("COLOR_HIGHLIGHT_TEXT", "COLOR_YELLOW"))
				szClose = u"</color>"
			for i in range(len(aCells)):
				iJustify = CvUtil.FONT_LEFT_JUSTIFY
				if i >= 6:
					iJustify = CvUtil.FONT_RIGHT_JUSTIFY
				szCellButton = ""
				if i == 0:
					szCellButton = self.aOtherButtons[iRow]
				screen.setTableText("TROPopupTable", i, iRow, u"<font=2>" + szOpen + aCells[i] + szClose + u"</font>", szCellButton, WidgetTypes.WIDGET_GENERAL, -1, -1, iJustify)
		except:
			pass

	# the lines of the window of the total statistics for the group "other automations" (no statistics there): the number of the units, the treasure, then how many have which
	# automation
	def getOtherTotalLines(self, aUnits):
		aLines = []
		dCount = {}
		iLand = 0
		iSea = 0
		iTreasure = 0
		iNum = 0
		for dTransport in self.Transports:
			if not (dTransport["unit"] in aUnits):
				continue
			aMembers = self.getGroupMembers(dTransport)
			iNum += len(aMembers)
			if dTransport["land"]:
				iLand += len(aMembers)
			else:
				iSea += len(aMembers)
			szName = self.getOtherAutoName(dTransport)
			dCount[szName] = dCount.get(szName, 0) + len(aMembers)
			for (iUnit, szUnitName, pUnit) in aMembers:
				iTreasure += self.getTreasure(pUnit)
		if iNum == 0:
			return aLines
		aLines.append(localText.getText("TXT_KEY_WTP_TRO_OTH_TOTAL_UNITS", (iNum, iLand, iSea)))
		if iTreasure > 0:
			aLines.append(localText.getText("TXT_KEY_WTP_TRO_OTH_TOTAL_TREASURE", (self.groupDigits(iTreasure) + u" %c" % gc.getSymbolID(FontSymbols.GOLD_CHAR),)))
		aLines.append(u" ")
		aLines.append(localText.getText("TXT_KEY_WTP_TRO_OTH_BY_AUTOMATION", ()))
		aSorted = []
		for szName in dCount.keys():
			aSorted.append((-dCount[szName], szName))
		aSorted.sort()
		for (iNegative, szName) in aSorted:
			aLines.append(u"   " + szName + u": " + unicode(-iNegative))
		return aLines

	# the row of the statistics under the cursor: the game does not report the rows of a table to the help callback, so the position of the cursor is
	# looked at (every frame, see update()): the columns are at aColumnX, the rows of the table (STAT_ROW_H) are below its header (STAT_HEAD_H)
	# the text of the box for what the cursor points at above the tables: the unit icon of a column (the tooltip of the unit as on the map, plus how to mark it) or
	# the button of the total statistics (what its clicks do and how to mark transports)
	def getHeadTipUnderCursor(self):
		iCX = gc.getGame().getCursorClientX()
		iCY = gc.getGame().getCursorClientY()
		if iCX >= self.iTotalX and iCX < self.iTotalX + self.iTotalW and iCY >= self.iTotalY and iCY < self.iTotalY + 34:
			if self.szPopup == "total":
				# the toggle is active: the step that the window shows now, and what the next click does
				szStep = TOTAL_MODES[self.iTotalShown]
				if szStep == "SHOWN" and len(self.getMarkedUnits()) > 0:
					szStep = "MARKED"
				szTip = localText.getText("TXT_KEY_WTP_TRO_TIP_TOTAL_STEP_" + szStep, (self.getTotalButtonText(),))
				if szStep != "MARKED":
					# (the marked step explains how to remove the marks itself)
					szTip += u"\n" + localText.getText("TXT_KEY_WTP_TRO_TIP_TOTAL_MARK_HINT", ())
				return szTip
			return localText.getText("TXT_KEY_WTP_TRO_TIP_TOTAL", ())
		if iCY < self.HEAD_Y or iCY >= self.HEAD_Y + 48:
			return None
		for iSlot in range(len(self.aColumnX)):
			if iCX >= self.aColumnX[iSlot] and iCX < self.aColumnX[iSlot] + 48:
				iIndex = self.iFirst + iSlot
				if iIndex >= len(self.aVisible):
					return None
				return self.getUnitTip(self.Transports[self.aVisible[iIndex]]["unit"])
		return None

	# the text of the box for a transport (the unit icon of its column): the help of the unit as the map shows it when only this transport stood on its plot: its own text,
	# then the lines of the plot (terrain, ...), and how to mark it; None when the unit is gone
	def getUnitTip(self, iUnit):
		pUnit = self.player.getUnit(iUnit)
		if pUnit == None or pUnit.isNone():
			return None
		szHelp = u""
		pPlot = pUnit.plot()
		if pPlot != None and not pPlot.isNone():
			szHelp = CyGameTextMgr().getPlotHelpAlone(pPlot, pUnit)
		if len(szHelp.strip()) == 0:
			szHelp = CyGameTextMgr().getSpecificUnitHelp(pUnit, False, False)
		return self.foldCargoLines(self.cleanUnitHelp(szHelp)).strip() + u"\n" + localText.getText("TXT_KEY_WTP_TRO_TIP_MARK", ())

	# the tooltip of the unit without its block of statistics (the heading "Statistics" and the rows, the log and the explanations that carry marker characters for the
	# tooltip on the map: the manager shows them in its own tables). Everything else stays, also what comes after the block (cargo space, dock space, abilities, ...)
	def cleanUnitHelp(self, szHelp):
		aMarkers = (u"\u00ab", u"\u00a4", u"\u00a3", u"\u00aa", u"\u00ba", u"\u00ac")
		szHeading = re.sub(u"<[^>]*>", u"", localText.getText("TXT_KEY_WTP_TRANSPORT_STATS", ())).strip()
		aLines = szHelp.split(u"\n")
		aKept = []
		for szLine in aLines:
			szPlain = re.sub(u"<[^>]*>", u"", szLine).strip()
			if len(szPlain) > 0 and szPlain[0] in aMarkers:
				continue
			if len(szHeading) > 0 and szPlain == szHeading:
				continue
			aKept.append(szLine)
		return u"\n".join(aKept)

	# the goods on board in the tooltip of the unit, short as in the nested tooltips of the mod: of the four lines of a good (Europe, Africa, Port Royal, Total) only the
	# Total line stays (it has the values in all harbours in one line), the lines of the further cargo slots of the same good are left out (the Total line counts all
	# slots of the good), and the rows of the goods below the line "Total value" (marked with \u00bb, they are the child window of that line on the map) are left out
	def foldCargoLines(self, szHelp):
		def plain(szLine):
			return re.sub(u"\\s+", u" ", re.sub(u"<[^>]*>", u"", szLine)).strip()
		aKeys = []
		for szKey in ("TXT_KEY_EUROPE_PRICE_HELP", "TXT_KEY_AFRICA_PRICE_HELP", "TXT_KEY_PORT_ROYAL_PRICE_HELP", "TXT_KEY_WTP_TOTAL_PRICE_HELP"):
			aKeys.append(plain(localText.getText(szKey, ())))
		if min([len(szKey) for szKey in aKeys]) < 2:
			return szHelp
		aLines = szHelp.split(u"\n")
		aOut = []
		aGoods = []
		iLine = 0
		while iLine < len(aLines):
			szPlain = plain(aLines[iLine])
			if szPlain.find(u"\u00bb") == 0:
				iLine += 1
				continue
			if iLine + 3 < len(aLines) and szPlain.find(aKeys[0]) == 0 and plain(aLines[iLine + 1]).find(aKeys[1]) == 0 and plain(aLines[iLine + 2]).find(aKeys[2]) == 0 and plain(aLines[iLine + 3]).find(aKeys[3]) == 0:
				if len(aOut) > 0:
					aGoods.append(plain(aOut[-1]).rstrip(u",").strip()) # (the line before the four ones is the name of the good)
				aOut.append(aLines[iLine + 3])
				iLine += 4
				continue
			# a further slot of a good that was shown before: its name and the amount only
			bDouble = False
			for szGood in aGoods:
				if len(szGood) > 0 and szPlain.find(szGood + u",") == 0 and len(szPlain) > len(szGood) + 1:
					bDouble = True
			if bDouble:
				iLine += 1
				continue
			aOut.append(aLines[iLine])
			iLine += 1
		return u"\n".join(aOut)

	def inRect(self, iCX, iCY, iX, iY, iW, iH):
		return iCX >= iX and iCX < iX + iW and iCY >= iY and iCY < iY + iH

	# the help text of the buttons and fields (what they do now, with their state), for the box below the minimap: a list of (x, y, width, height, text key, argument)
	# of everything that is on the screen at the moment, the first one under the cursor counts
	def getButtonHelpUnderCursor(self):
		iCX = gc.getGame().getCursorClientX()
		iCY = gc.getGame().getCursorClientY()
		aRects = []
		# the window of the statistics: its X (the exit button at the bottom also closes it)
		if self.szPopup is not None:
			aRects.append((self.iPopupCloseX, self.TABLE_Y + self.TABLE_HEIGHT - 34, 60, 30, "TXT_KEY_WTP_TRO_TIP_POPUP_CLOSE", None))
			if self.szPopup == "total" and self.iTypeFilter != 4:
				aRects.append((self.iDefaultBoxX, self.iDefaultBoxY, 230, 30, "TXT_KEY_WTP_TRO_TIP_DEFAULT_PAGE", None))
			# (the switches of the page and of the view, when the window has diagrams)
			if self.tSwitches is not None:
				aRects.append((self.tSwitches[0], self.tSwitches[1], 360, 30, "TXT_KEY_WTP_TRO_TIP_STATS_PAGE", None))
				aRects.append((self.getViewButtonX(self.tSwitches[0]), self.tSwitches[1], 420, 30, "TXT_KEY_WTP_TRO_TIP_STATS_VIEW", None))
		# the left side
		iLX = self.LEFT_X
		iLW = self.LEFT_W
		aRects.append((iLX, self.TOOLBAR_Y, iLW, 34, ["TXT_KEY_WTP_TRO_TIP_TYPE_ROUTES", "TXT_KEY_WTP_TRO_TIP_TYPE_AUTO", "TXT_KEY_WTP_TRO_TIP_TYPE_NATIVE", "TXT_KEY_WTP_TRO_TIP_TYPE_MANUAL", "TXT_KEY_WTP_TRO_TIP_TYPE_OTHER"][self.iTypeFilter], None))
		aRects.append((iLX, self.TOOLBAR_Y + 42, iLW, 34, "TXT_KEY_WTP_TRO_TIP_DOMAIN", None))
		aRects.append((iLX + iLW - 40, self.TOOLBAR_Y + 82, 40, 34, "TXT_KEY_WTP_TRO_TIP_CLEAR_SEARCH", None))
		aRects.append((self.iSearchX, self.TOOLBAR_Y + 82, self.iSearchW, 34, "TXT_KEY_WTP_TRO_TIP_SEARCH", None))
		szDangerKind = "ALL"
		if len(self.getMarkedUnits()) > 0:
			szDangerKind = "MARKED"
		aRects.append((iLX, self.iDangerY, iLW, 34, "TXT_KEY_WTP_TRO_TIP_DANGER_" + szDangerKind + "_SEA", self.getDangerAllState(False)))
		aRects.append((iLX, self.iDangerY + 42, iLW, 34, "TXT_KEY_WTP_TRO_TIP_DANGER_" + szDangerKind + "_LAND", self.getDangerAllState(True)))
		if self.bTitleButtons:
			(iMX, iMY, iMW) = self.getTitleButtonRects()[2]
			aRects.append((iMX, iMY, iMW, 34, "TXT_KEY_WTP_TRO_TIP_MARKETS", None))
		else:
			aRects.append((iLX, self.TOOLBAR_Y + 5 * 42 - 2, iLW, 34, "TXT_KEY_WTP_TRO_TIP_MARKETS", None))
		# (stopping acts on the whole list: the group of the dropdown "type" and the choice of land and sea, narrowed by the search, not on the page)
		szStop = "TXT_KEY_WTP_TRO_TIP_STOP_ALL"
		xStopArg = self.getGroupName()
		if len(self.aStopped) > 0:
			szStop = "TXT_KEY_WTP_TRO_TIP_STOP_ALL_UNDO"
			xStopArg = None
		aRects.append((self.iStopX, self.iStopY, self.iStopW, 34, szStop, xStopArg))
		# the navigation and the exit button
		aRects.append((self.MARGIN, self.NAV_Y, 60, 32, "TXT_KEY_WTP_TRO_TIP_NAV_PREV_PAGE", self.iNumVisible))
		aRects.append((self.MARGIN + 68, self.NAV_Y - 4, 40, 40, "TXT_KEY_WTP_TRO_TIP_NAV_PREV", None))
		aRects.append((self.XResolution - self.MARGIN - 60 - 8 - 40, self.NAV_Y - 4, 40, 40, "TXT_KEY_WTP_TRO_TIP_NAV_NEXT", None))
		aRects.append((self.XResolution - self.MARGIN - 60, self.NAV_Y, 60, 32, "TXT_KEY_WTP_TRO_TIP_NAV_NEXT_PAGE", self.iNumVisible))
		szExit = "TXT_KEY_WTP_TRO_TIP_EXIT"
		if self.szPopup is not None:
			szExit = "TXT_KEY_WTP_TRO_TIP_EXIT_POPUP"
		aRects.append((self.MARGIN, self.EXIT_Y, self.XResolution - 2 * self.MARGIN, 30, szExit, None))
		# the columns
		for iSlot in range(len(self.aColumnX)):
			iIndex = self.iFirst + iSlot
			if iIndex >= len(self.aVisible):
				break
			dTransport = self.Transports[self.aVisible[iIndex]]
			iX = self.aColumnX[iSlot]
			if dTransport.get("otherAuto", False) and not dTransport.get("native", False):
				aRects.append((iX, self.HEAD_Y, 48, 48, "TXT_KEY_WTP_TRO_TIP_OTHERAUTO", dTransport["autoName"]))
			aRects.append((iX + 56, self.HEAD_Y + 2, self.COL_WIDTH - 56, 24, "TXT_KEY_WTP_TRO_TIP_NAME", None))
			(iMX, iMY, iMW, iMH) = self.getHeaderButtonRect("manual")
			if dTransport.get("manualSet", False):
				aRects.append((iX + iMX, self.HEAD_Y + iMY, iMW, iMH, "TXT_KEY_WTP_TRO_TIP_MANUAL_UNDO", None))
			elif dTransport["auto"] or self.getAssignedCount(dTransport) > 0:
				aRects.append((iX + iMX, self.HEAD_Y + iMY, iMW, iMH, "TXT_KEY_WTP_TRO_TIP_MANUAL", None))
			szDanger = "TXT_KEY_WTP_TRO_TIP_DANGER_STOP"
			if dTransport.get("evade", False):
				szDanger = "TXT_KEY_WTP_TRO_TIP_DANGER_EVADE"
			(iDX, iDY, iDW, iDH) = self.getHeaderButtonRect("danger")
			aRects.append((iX + iDX, self.HEAD_Y + iDY, iDW, iDH, szDanger, None))
			if len(dTransport["routes"]) > 0 and not self.isStatsView(dTransport):
				szAll = "TXT_KEY_WTP_TRO_TIP_SELECT_ALL"
				if dTransport.get("selectUndo", None) is not None:
					szAll = "TXT_KEY_WTP_TRO_TIP_SELECT_ALL_UNDO"
				(iAX, iAY, iAW, iAH) = self.getHeaderButtonRect("all")
				aRects.append((iX + iAX, self.HEAD_Y + iAY, iAW, iAH, szAll, None))
			for (szRect, szTip) in (("stats", "TXT_KEY_WTP_TRO_TIP_STATS"), ("log", "TXT_KEY_WTP_TRO_TIP_LOG")):
				(iSX, iSY, iSW, iSH) = self.getHeaderButtonRect(szRect)
				aRects.append((iX + iSX, self.HEAD_Y + iSY, iSW, iSH, szTip, None))
			if self.szPopup is None and not self.isStatsView(dTransport):
				aRects.append((iX, self.TABLE_Y + self.STAT_HEAD_H, self.COL_WIDTH, self.TABLE_HEIGHT - self.STAT_HEAD_H, "TXT_KEY_WTP_TRO_TIP_ROUTES", None))
		for (iX, iY, iW, iH, szKey, xArg) in aRects:
			if self.inRect(iCX, iCY, iX, iY, iW, iH):
				if xArg is None:
					return localText.getText(szKey, ())
				return localText.getText(szKey, (xArg,))
		return None

	def getRowUnderCursor(self):
		iCX = gc.getGame().getCursorClientX()
		iCY = gc.getGame().getCursorClientY()
		if self.szPopup is not None:
			# the statistics window (of one transport or the total): one table
			if iCY < self.TABLE_Y + self.STAT_HEAD_H or iCY > self.TABLE_Y + self.TABLE_HEIGHT - 40 or iCX < self.iPopupX or iCX >= self.iPopupX + self.iPopupTableW:
				return None
			iRow = (iCY - self.TABLE_Y - self.STAT_HEAD_H) / self.POPUP_ROW_H
			if iRow < len(self.aPopupLines):
				return self.aPopupLines[iRow].strip()
			return None
		if iCY < self.TABLE_Y + self.STAT_HEAD_H or iCY > self.TABLE_Y + self.TABLE_HEIGHT:
			return None
		iRow = (iCY - self.TABLE_Y - self.STAT_HEAD_H) / self.STAT_ROW_H
		for iSlot in range(len(self.aColumnX)):
			if iCX >= self.aColumnX[iSlot] and iCX < self.aColumnX[iSlot] + self.COL_WIDTH:
				aLines = self.aStatLines.get(iSlot)
				if aLines != None and iRow < len(aLines):
					return aLines[iRow].strip()
		return None

	# the box of the help text: below the minimap, down to the lower edge of the frame of the statistics window
	def getTipRect(self):
		iY = self.iMiniBottom + 10
		return (self.LEFT_X, iY, self.LEFT_W, max(60, self.TABLE_Y + self.TABLE_HEIGHT + 6 - iY))

	# what the box shows: the help text of what the cursor points at. So that a long text can be scrolled (the cursor has to get to the box, over other buttons
	# and rows): while the cursor is in the box the text stays, and a new text only appears when the cursor rests on its place for a moment
	def updateTip(self, szText):
		(iX, iY, iW, iH) = self.getTipRect()
		if self.szTip is not None and self.inRect(gc.getGame().getCursorClientX(), gc.getGame().getCursorClientY(), iX, iY, iW, iH):
			self.szTipPending = None
			return
		if szText == None or len(szText) == 0 or szText == self.szTip:
			self.szTipPending = None
			return
		fNow = time.clock()
		if self.szTip is None:
			self.showTip(szText) # (the first one at once)
		elif szText != self.szTipPending:
			self.szTipPending = szText
			self.fTipPending = fNow
		elif fNow - self.fTipPending >= TIP_DELAY:
			self.szTipPending = None
			self.showTip(szText)

	def clearTip(self):
		self.szTip = None
		self.szTipPending = None
		for szName in ("TROTip", "TROTipBG"):
			try:
				self.getScreen().deleteWidget(szName)
			except:
				pass

	# the whole text of the row under the cursor in a box below the minimap; it stays until another row is pointed at
	def showTip(self, szText):
		screen = self.getScreen()
		if szText == self.szTip or self.iMiniBottom <= 0:
			return
		self.szTip = szText
		(iBoxX, iY, iBoxW, iH) = self.getTipRect()
		for szName in ("TROTip", "TROTipBG"):
			try:
				screen.deleteWidget(szName)
			except:
				pass
		screen.addPanel("TROTipBG", u"", u"", False, False, self.LEFT_X, iY, self.LEFT_W, iH, PanelStyles.PANEL_STYLE_IN, WidgetTypes.WIDGET_GENERAL, -1, -1)
		# the tooltip of a unit (it ends with the hint to mark) is long: smaller letters, so that it needs less scrolling
		szFont = u"<font=3>"
		if szText.endswith(localText.getText("TXT_KEY_WTP_TRO_TIP_MARK", ())):
			szFont = u"<font=2>"
		screen.addMultilineText("TROTip", szFont + szText + u"</font>", self.LEFT_X + 8, iY + 6, self.LEFT_W - 16, iH - 12, WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_LEFT_JUSTIFY)
		screen.show("TROTipBG")
		screen.show("TROTip")

	# --- the minimap left of the columns: the shown transports as dots, the clicked one blinks ---

	def initMinimap(self):
		try:
			screen = self.getScreen()
			iGridW = max(1, CyMap().getGridWidth())
			iGridH = max(1, CyMap().getGridHeight())
			iAvailH = self.NAV_Y - self.MINI_Y - 8
			if 1000 <= self.YResolution < 1400:
				# (user 2026-12-19, 1080p only: the minimap is smaller, so that the help text box below it has room for a few lines; 1440p and 720p keep their size)
				iAvailH -= 140
			iW = self.LEFT_W
			iH = iW * iGridH / iGridW
			if iH > iAvailH:
				iH = iAvailH
				iW = iH * iGridW / iGridH
			iX = self.LEFT_X + (self.LEFT_W - iW) / 2
			self.iMiniBottom = self.MINI_Y + iH # (the help text of a row of the statistics is shown below)
			screen.initMinimap(iX, iX + iW, self.MINI_Y, self.MINI_Y + iH, -2.3, False)
			screen.updateMinimapSection(False)
			screen.setMinimapMode(MinimapModeTypes.MINIMAPMODE_MILITARY)
			iOldMode = CyInterface().getShowInterface()
			CyInterface().setShowInterface(InterfaceVisibility.INTERFACE_MINIMAP_ONLY)
			screen.updateMinimapVisibility()
			CyInterface().setShowInterface(iOldMode)
			self.refreshMinimap()
		except:
			pass

	# the minimap of the game: the own land and the borders of the other colonial powers, the known cities, a dot for every transport that is shown (white); the transport that was clicked blinks
	def refreshMinimap(self):
		try:
			screen = self.getScreen()
			screen.minimapClearAllFlashingTiles()
			screen.updateMinimapVisibility()
			screen.minimapClearLayer(0)
			# the borders of the other colonial powers that were met (in their colors), then the own land
			iTeam = self.player.getTeam()
			for iOther in range(gc.getMAX_PLAYERS()):
				pOther = gc.getPlayer(iOther)
				if iOther == self.player.getID() or not pOther.isAlive() or pOther.isNative() or pOther.isEurope() or gc.getGame().isBarbarianPlayer(iOther):
					continue
				if gc.getTeam(iTeam).isHasMet(pOther.getTeam()):
					screen.updateMinimapColorFromMap(MinimapModeTypes.MINIMAPMODE_TERRITORY, iOther, 0.4)
			screen.updateMinimapColorFromMap(MinimapModeTypes.MINIMAPMODE_TERRITORY, self.player.getID(), 0.4)
			# the cities that are known (own, other colonial powers, natives) as discreet grey dots, the transports are drawn over them
			iCityColor = self.getChartColor("COLOR_LIGHT_GREY", "COLOR_GREY")
			for iOwner in range(gc.getMAX_PLAYERS()):
				pOwner = gc.getPlayer(iOwner)
				if not pOwner.isAlive() or pOwner.isEurope() or gc.getGame().isBarbarianPlayer(iOwner):
					continue
				(pCity, iter) = pOwner.firstCity(False)
				while (pCity):
					if pCity.plot().isRevealed(iTeam, False):
						screen.setMinimapColor(MinimapModeTypes.MINIMAPMODE_MILITARY, pCity.getX(), pCity.getY(), iCityColor, 0.6)
					(pCity, iter) = pOwner.nextCity(iter, False)
			iDot = self.getChartColor("COLOR_WHITE", "COLOR_YELLOW")
			iFlash = self.getChartColor("COLOR_YELLOW", "COLOR_WHITE")
			for iIndex in self.aVisible:
				pUnit = self.player.getUnit(self.Transports[iIndex]["unit"])
				if pUnit == None or pUnit.isNone() or pUnit.getX() < 0:
					continue # (a ship in Europe or on its way there is not on the map)
				screen.setMinimapColor(MinimapModeTypes.MINIMAPMODE_MILITARY, pUnit.getX(), pUnit.getY(), iDot, 0.9)
				if pUnit.getID() == self.iSelectedUnit and not self.isOtherRowMarked():
					screen.minimapFlashPlot(pUnit.getX(), pUnit.getY(), iFlash, -1)
			if self.isOtherRowMarked():
				# a row of the table of the group "other automations" was clicked: the unit blinks as a green dot and its destination as a red dot (both go out in the other phase)
				if self.bDestRed:
					pUnit = self.player.getUnit(self.iSelectedUnit)
					if pUnit != None and not pUnit.isNone() and pUnit.getX() >= 0:
						screen.setMinimapColor(MinimapModeTypes.MINIMAPMODE_MILITARY, pUnit.getX(), pUnit.getY(), self.getChartColor("COLOR_GREEN", "COLOR_YELLOW"), 1.0)
					if self.tSelDest is not None:
						screen.setMinimapColor(MinimapModeTypes.MINIMAPMODE_MILITARY, self.tSelDest[0], self.tSelDest[1], self.getChartColor("COLOR_RED", "COLOR_NEGATIVE_TEXT"), 1.0)
		except:
			pass

	# a row of the table of the group "other automations" or the icon of a unit was clicked: the unit blinks green and its destination red on the minimap
	def isOtherRowMarked(self):
		return self.tSelMarked and self.iSelectedUnit >= 0

	# a click on the unit icon: the transport blinks on the minimap; a second click on it within a short time (double click) shows it on the map as before
	# the window of the total statistics shows the marked ones (first step) while marks change: make it again
	def updateTotalPopup(self):
		if self.szPopup == "total" and (self.iTotalShown == 0 or len(self.getMarkedUnits()) > 0):
			self.showTotal(0) # (marks: the statistics and the details count the marked units, the first step)

	# a right click on a marked transport takes all marks away
	def clearMarks(self, iSlot):
		iIndex = self.iFirst + iSlot
		if iIndex < 0 or iIndex >= len(self.aVisible) or not self.dMarked.has_key(self.Transports[self.aVisible[iIndex]]["unit"]):
			return
		self.dMarked = {}
		for iColumn in range(len(self.aColumnX)):
			self.drawHeader(iColumn, self.Transports[self.aVisible[self.iFirst + iColumn]], self.aColumnX[iColumn])
		self.drawTotalButton()
		self.drawDangerAllButtons()
		self.updateTotalPopup()

	# (user 2026-12-16) a click on a row of the table of the group "other automations": the unit gets the yellow frame (as the unit that was
	# asked for in the HUD), its column moves into the list above if it is not shown, and the box below the minimap shows its tooltip
	def showRowUnit(self, iUnit):
		try:
			if self.iTypeFilter == 4:
				self.dMarked = {iUnit: True}
			else:
				self.iRowFrameUnit = iUnit # (a mark would shrink the table to the marked units: the step of the button counts them)
			bScroll = False
			for iIndex in range(len(self.aVisible)):
				if self.Transports[self.aVisible[iIndex]]["unit"] == iUnit:
					if iIndex < self.iFirst or iIndex >= self.iFirst + self.iNumVisible:
						self.iFirst = max(0, min(iIndex, len(self.aVisible) - self.iNumVisible))
						bScroll = True
					break
			if bScroll:
				# (the columns are made again, which closes the table: it is opened again with the row of the unit highlighted)
				if self.iTypeFilter != 4:
					self.iOtherFocusUnit = iUnit # (the other groups: drawColumns makes the table of the page again, see showTotalInner)
				self.drawColumns()
			else:
				# only the frames of the headers change: the table stays open as it is
				for iColumn in range(len(self.aColumnX)):
					self.drawHeader(iColumn, self.Transports[self.aVisible[self.iFirst + iColumn]], self.aColumnX[iColumn])
				self.drawTotalButton()
				self.drawDangerAllButtons()
			szTip = self.getUnitTip(iUnit)
			if szTip is not None:
				self.showTip(szTip)
		except:
			pass

	def unitClicked(self, iSlot, bShift = False):
		iIndex = self.iFirst + iSlot
		if iIndex < 0 or iIndex >= len(self.aVisible):
			return
		iUnit = self.Transports[self.aVisible[iIndex]]["unit"]
		if bShift:
			# Shift + click marks the transport (or takes the mark away): the total statistics then count the marked ones
			if self.szPopup == "total" and self.bStatsTable and self.iTypeFilter != 4:
				return # (the page with the table: no marks of several units, a click on a row frames one unit)
			if self.dMarked.has_key(iUnit):
				del self.dMarked[iUnit]
			else:
				self.dMarked[iUnit] = True
			self.drawHeader(iSlot, self.Transports[self.aVisible[iIndex]], self.aColumnX[iSlot])
			self.drawTotalButton()
			self.drawDangerAllButtons()
			self.updateTotalPopup()
			return
		fNow = time.clock()
		if iUnit == self.iLastClickUnit and fNow - self.fLastClick < 0.6:
			self.iLastClickUnit = -1
			self.showOnMap(iSlot)
			return
		self.iLastClickUnit = iUnit
		self.fLastClick = fNow
		iOldSelected = self.iSelectedUnit
		self.iSelectedUnit = iUnit
		# the unit blinks green on the minimap and its destination red (as with a row of the table of the group "other automations")
		self.tSelDest = None
		try:
			tDest = self.getDestination(self.Transports[self.aVisible[iIndex]])
			if tDest is not None:
				self.tSelDest = (tDest[0], tDest[1])
		except:
			pass
		self.tSelMarked = True
		self.bSelFromRow = False
		# (user 2026-12-16) the table of the units shows the unit highlighted as well, as if its row had been clicked
		if self.szPopup == "total" and (self.iTypeFilter == 4 or self.bStatsTable):
			try:
				for iRow in range(len(self.aOtherRows)):
					if self.aOtherRows[iRow][0] == iOldSelected:
						self.paintOtherRow(iRow, False)
				for iRow in range(len(self.aOtherRows)):
					if self.aOtherRows[iRow][0] == iUnit:
						self.paintOtherRow(iRow, True)
						self.tSelDest = self.aOtherRows[iRow][1]
						self.bSelFromRow = True
						break
				# the yellow frame goes to this unit as well (as with a click on its row), the one of the unit before is taken away
				if self.iTypeFilter == 4:
					self.dMarked = {iUnit: True}
				else:
					self.iRowFrameUnit = iUnit
				for iColumn in range(len(self.aColumnX)):
					self.drawHeader(iColumn, self.Transports[self.aVisible[self.iFirst + iColumn]], self.aColumnX[iColumn])
				self.drawTotalButton()
				self.drawDangerAllButtons()
			except:
				pass
		self.refreshMinimap()

	# --- the window of the statistics (the text of the DLL with marked rows, see CvGameTextMgr.cpp wtpBuildTransportStats) ---

	def getStatsText(self, iUnit):
		try:
			pUnit = self.player.getUnit(iUnit)
			if pUnit != None and not pUnit.isNone():
				return pUnit.getTransportStatsText()
		except:
			pass
		return u""

	# the numbers of four and more digits in a text of the DLL with dots between the thousands (the figures of the rows are made in the DLL, so this is done here and
	# needs no new DLL); the parts in angle brackets (colors, fonts) stay as they are. The log is left as it is (it has the numbers of the turns)
	def groupDigitsInText(self, szText):
		aParts = re.split(u"(<[^>]*>)", szText)
		for i in range(len(aParts)):
			if len(aParts[i]) > 0 and aParts[i][0] != u"<":
				aParts[i] = re.sub(u"(?<![\\d.,])(\\d{4,})(?!\\d)", lambda oMatch: self.groupDigits(int(oMatch.group(1))), aParts[i])
		return u"".join(aParts)

	# the lines of the window from the marked text: the rows of the statistics (marker \u00ab, without the first row "Logs" and the last one, a note
	# about the tooltip), the balance (\u00a4) and the last trip (\u00a3); or the log (\u00aa, newest turn first) with its legend (\u00ba)
	def getStatLines(self, szText, bLog):
		aRows = []
		aBalance = []
		aTrip = []
		aLog = []
		aLegend = []
		for szLine in szText.split(u"\n"):
			if len(szLine) < 2:
				continue
			cMark = szLine[0]
			if cMark == u"\u00ab":
				aRows.append(self.groupDigitsInText(szLine[1:]))
			elif cMark == u"\u00a4":
				aBalance.append(self.groupDigitsInText(szLine[1:]))
			elif cMark == u"\u00a3":
				aTrip.append(self.groupDigitsInText(szLine[1:]))
			elif cMark == u"\u00aa":
				aLog.append(szLine[1:])
			elif cMark == u"\u00ba":
				aLegend.append(szLine[1:])
		if bLog:
			return aLog + aLegend
		aLines = aRows[1:-1]
		if len(aLines) > 0 and len(aBalance) > 0:
			aLines = aLines + [u" "] + aBalance
		if len(aLines) > 0 and len(aTrip) > 0:
			aLines = aLines + [u" "] + aTrip
		return aLines

	# the statistics (or the log) of the transport of a slot: the window opens over the tables; a second click on the same button closes it
	# the statistics window of a transport (its statistics or its log), in the view that is chosen (the whole time or the last turns: the DLL gives the figures
	# of the view while the flag is set)
	def showStats(self, iSlot, bLog):
		self.setStatsRecent(self.bStatsRecent)
		try:
			self.showStatsInner(iSlot, bLog)
		finally:
			self.setStatsRecent(False)

	# sets the period of the view (the number in CvTroLook.PERIODS; 0: the whole service): the button of the view, the curve and all tiles take it, and the figures that the DLL
	# counts (bStatsRecent) show its last turns (the DLL has only the last 10 to 20 turns; the history by turn follows the period exactly)
	def setStatsPeriod(self, iIndex):
		self.tDetRange = None
		self.iDetPick = -1
		self.iDetCurveWin = iIndex
		self.aStatWindow = [iIndex] * 6
		self.bStatsRecent = (iIndex > 0)

	def setStatsRecent(self, bRecent):
		try:
			self.player.setTransportStatsRecent(bRecent)
		except:
			pass

	# the switches of the statistics window: the window is made again with the same transports
	def reopenStats(self):
		if self.szPopup == "total":
			self.showTotal(self.iTotalShown, True)
		elif self.szPopup is not None:
			self.hidePopup()
			self.showStats(self.iPopupSlot, self.bPopupLog)

	def showStatsInner(self, iSlot, bLog):
		if self.iTypeFilter == 4:
			return # (the table of the other automations stays the one view)
		iIndex = self.iFirst + iSlot
		if iIndex < 0 or iIndex >= len(self.aVisible):
			return
		dTransport = self.Transports[self.aVisible[iIndex]]
		tKey = (bLog, dTransport["unit"])
		if self.szPopup == tKey:
			self.closePopup()
			return
		if bLog:
			szTitle = localText.getText("TXT_KEY_WTP_TS_LOGS", ()) + u": " + dTransport["name"]
		else:
			szTitle = localText.getText("TXT_KEY_WTP_TRANSPORT_STATS", ()) + u": " + dTransport["name"]
		aChartData = None
		if not bLog:
			try:
				aChartData = self.readChartData(dTransport["unit"], self.player.getUnit(dTransport["unit"]).getTransportChartData())
			except:
				aChartData = None
		self.iPopupSlot = iSlot
		self.bPopupLog = bLog
		self.openPopup(tKey, szTitle, self.getStatLines(self.getStatsText(dTransport["unit"]), bLog), aChartData, None, [dTransport["unit"]])
		# the transport that the window belongs to: a yellow frame around its unit icon (taken away with the window, see hidePopup)
		try:
			iX = self.aColumnX[iSlot]
			self.getScreen().addDDSGFC("TROUnitFrame", ArtFileMgr.getInterfaceArtInfo("BUTTON_HILITE_SQUARE").getPath(), iX - 5, self.HEAD_Y - 5, 58, 58, WidgetTypes.WIDGET_GENERAL, -1, -1)
			self.getScreen().show("TROUnitFrame")
		except:
			pass

	# the total statistics. Every click on the button goes on to the next step (see TOTAL_MODES, then it starts again). iForceMode: show that step again (the
	# window is made again after a change of the dropdowns, the search or the marks; a step that does not exist any more becomes the first one)
	# iForceMode: show this step again (a change of the dropdowns, the search or the marks made the window new); bKeep: even when the step has no transports now
	# (a group without statistics: the window says so, and the step is there again when the dropdown goes back to a group that has some)
	def showTotal(self, iForceMode = None, bKeep = False):
		self.setStatsRecent(self.bStatsRecent)
		try:
			self.showTotalInner(iForceMode, bKeep)
		finally:
			self.setStatsRecent(False)

	def showTotalInner(self, iForceMode, bKeep):
		if iForceMode is None:
			iMode = self.getTotalMode()
		else:
			iMode = iForceMode
			if not bKeep and not self.isTotalModeUsed(TOTAL_MODES[iMode]):
				iMode = 0
		self.iTotalShown = iMode
		szMode = TOTAL_MODES[iMode]
		aUnits = self.getTotalUnits(szMode)
		if szMode == "SHOWN" and len(self.getMarkedUnits()) > 0:
			szMode = "MARKED" # (only the key of the texts: the marked ones are counted, not all shown)
		aLines = []
		aChartData = None
		aOtherUnits = None
		if self.bStatsTable and self.iTypeFilter != 4:
			# the page with the table of the units: the units of the step of the button on the left (shown, marked, all of the group, all types)
			aOtherUnits = aUnits
		elif self.iTypeFilter == 4 and szMode != "EVERY":
			# (the group of the other automations has no statistics: a summary of its units, without diagrams)
			aLines = self.getOtherTotalLines(aUnits)
			aOtherUnits = aUnits
		else:
			try:
				aLines = self.getStatLines(self.player.getTransportStatsSumText(u",".join([str(i) for i in aUnits])), False)
			except:
				pass
			try:
				aChartData = self.readChartData(0, self.player.getTransportChartDataSum(u",".join([str(i) for i in aUnits])))
			except:
				aChartData = None
		szTotalTitle = localText.getText("TXT_KEY_WTP_TRO_TOTAL_TITLE_" + szMode, self.getTotalTextArgs(szMode, len(aUnits)))
		if aChartData is not None and 1000 <= self.YResolution < 1400:
			# (user 2026-12-19, 1080p only: the list is narrower there, so the title loses its last part ", figures per transport and turn" (in every language the
			# last part after the last comma))
			iComma = szTotalTitle.rfind(u",")
			if iComma > 0:
				szTotalTitle = szTotalTitle[:iComma]
		self.openPopup("total", szTotalTitle, aLines, aChartData, aUnits, aUnits, aOtherUnits)
		iNext = (iMode + 1) % len(TOTAL_MODES)
		while not self.isTotalModeUsed(TOTAL_MODES[iNext]):
			iNext = (iNext + 1) % len(TOTAL_MODES) # (the first step always exists)
		self.iTotalMode = iNext
		self.drawTotalButton()

	# aUnits: the transports of the comparison (the total statistics), aDetailUnits: the transports of the page of the details and of the tiles
	# aOtherUnits: the units of the group "other automations": the window then shows them as a table (sortable, with the destination) instead of the lines
	def openPopup(self, tKey, szTitle, aLines, aChartData = None, aUnits = None, aDetailUnits = None, aOtherUnits = None):
		screen = self.getScreen()
		self.hidePopup()
		for iSlot in range(self.iUsedSlots):
			try:
				screen.hide(self.getTableName(iSlot)) # (the window covers the area of the tables)
				screen.hide("TROColFrame" + chr(65 + iSlot))
			except:
				pass
		self.szPopup = tKey
		iW = min(self.iColsWidth, 1500)
		if aOtherUnits is not None:
			iW = self.iColsWidth # (the table of the units uses the whole width of the area of the columns)
		iTableW = iW
		iOvW = 780 # the width of the list of the figures left of the diagrams (the switches of the page stand at its right edge)
		if 1000 <= self.YResolution < 1400:
			iOvW = 560 # (user 2026-12-19, 1080p only: narrower, so that the diagrams of the details get more room; 1440p and 720p keep 780)
		if aChartData is not None:
			iTableW = iOvW # the table left, the diagrams right of it
			if self.iColsWidth - iTableW - 36 >= 1000:
				iW = self.iColsWidth # room for a second block of diagrams (the comparison of the transports)
		iPopupColumns = 1
		if aOtherUnits is not None:
			iPopupColumns = 10
		iX = self.XResolution - self.MARGIN - self.iColsWidth # (starts at the left edge of the area of the columns, as the columns do)
		# (the frame with rounded corners as the columns have it; the table lies inside without a frame of its own, see COLUMN_PLAIN_TABLE)
		if aOtherUnits is not None:
			# the table of the group "other automations" looks like the tables of the details (drawDetailTable): the framed panel with a title and a hint, the standard table with
			# the dark and light rows below
			screen.addPanel("TROPopupBG", u"", u"", False, False, iX - 8, self.TABLE_Y - 6, iW + 16, self.TABLE_HEIGHT + 12, PanelStyles.PANEL_STYLE_IN, WidgetTypes.WIDGET_GENERAL, -1, -1)
			self.addChartText(u"<font=3b>" + szTitle + u"</font>", iX + 10, self.TABLE_Y + 2, iW - 20, 30)
			self.addChartText(u"<font=1>" + localText.getText("TXT_KEY_WTP_TRO_OTH_HINT", ()) + u"</font>", iX + iW - 520, self.TABLE_Y + 12, 500, 24, CvUtil.FONT_RIGHT_JUSTIFY)
			iTableW = iW - 20
			screen.addTableControlGFC("TROPopupTable", iPopupColumns, iX + 10, self.TABLE_Y + 40, iTableW, self.TABLE_HEIGHT - 80, True, False, 24, 24, TableStyles.TABLE_STYLE_STANDARD)
			screen.setStyle("TROPopupTable", "Table_StandardCiv_Style")
			iX += 10
		elif COLUMN_PLAIN_TABLE:
			screen.addPanel("TROPopupBG", u"", u"", False, False, iX - 8, self.TABLE_Y - 6, iW + 16, self.TABLE_HEIGHT + 12, PanelStyles.PANEL_STYLE_IN, WidgetTypes.WIDGET_GENERAL, -1, -1)
			screen.addTableControlGFC("TROPopupTable", iPopupColumns, iX, self.TABLE_Y, iTableW, self.TABLE_HEIGHT - 40, True, False, 32, 32, TableStyles.TABLE_STYLE_EMPTY)
		else:
			screen.addPanel("TROPopupBG", u"", u"", True, False, iX - 8, self.TABLE_Y - 6, iW + 16, self.TABLE_HEIGHT + 12, PanelStyles.PANEL_STYLE_MAIN, WidgetTypes.WIDGET_GENERAL, -1, -1)
			screen.addTableControlGFC("TROPopupTable", iPopupColumns, iX, self.TABLE_Y, iTableW, self.TABLE_HEIGHT - 40, True, False, 32, 32, TableStyles.TABLE_STYLE_STANDARD)
			screen.setStyle("TROPopupTable", "Table_StandardCiv_Style")
		self.iPopupX = iX
		self.iPopupTableW = iTableW
		# (user 2026-12-19, 1080p only: on the page of the details the list at the left falls away, so that the diagrams use the whole width of the window; the table
		# is made as always but hidden, and it has no width for the cursor: no help text of its rows)
		bHideList = (aChartData is not None and aOtherUnits is None and self.bStatsDetails and 1000 <= self.YResolution < 1400)
		if bHideList:
			self.iPopupTableW = 0
		iCloseX = iX + iW - 60
		if aOtherUnits is not None:
			iCloseX -= 10 # (user 2026-12-19, 1080p and 1440p: iX was moved 10 right for the table, the X stays where it is on the other pages)
		self.iPopupCloseX = iCloseX # (the X of the window, for its help text)
		if aOtherUnits is not None:
			self.aPopupLines = []
			self.fillOtherTable(aOtherUnits, iX, iTableW, self.TABLE_Y + 40)
			if self.bStatsTable and self.iTypeFilter != 4:
				# (the page button stays where it is on the other pages: left edge of the diagrams, 780 right of the window)
				self.drawStatSwitches(iX - 10 + iOvW + 24, self.TABLE_Y + self.TABLE_HEIGHT - 34)
		else:
			screen.enableSelect("TROPopupTable", False)
			screen.setTableColumnHeader("TROPopupTable", 0, u"<font=3b>" + szTitle + u"</font>", iTableW - 24)
			if len(aLines) == 0:
				aLines = [localText.getText("TXT_KEY_WTP_TRO_STATS_NONE", ())]
			self.aPopupLines = aLines # (for the box with the whole text of the row under the cursor, see getRowUnderCursor)
			for iRow in range(len(aLines)):
				screen.appendTableRow("TROPopupTable")
				screen.setTableRowHeight("TROPopupTable", iRow, self.POPUP_ROW_H)
				screen.setTableText("TROPopupTable", 0, iRow, u"<font=3>" + aLines[iRow] + u"</font>", "", WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_LEFT_JUSTIFY)
		screen.show("TROPopupTable")
		try:
			screen.show("TROPopupHead")
		except:
			pass
		if bHideList:
			screen.hide("TROPopupTable")
		if not (self.szPopup == "total" and self.iTypeFilter == 4):
			# (the table of the other automations cannot be closed: no X)
			screen.setButtonGFC("TROPopupClose", u"<font=3b>X</font>", "", iCloseX, self.TABLE_Y + self.TABLE_HEIGHT - 34, 60, 30, WidgetTypes.WIDGET_GENERAL, BTN_POPUP_CLOSE, -1, ButtonStyles.BUTTON_STYLE_STANDARD)
			screen.show("TROPopupClose")
			if aChartData is not None:
				iSwitchX = iX + iTableW + 24
			else:
				iSwitchX = iX - 10 + iOvW + 24
			if aOtherUnits is not None:
				self.drawDefaultPageBox(iX + iW - 60 - 8 - 10, iSwitchX) # (the table page: iX was moved 10 right, the box stands where it is on the other pages)
			else:
				self.drawDefaultPageBox(iX + iW - 60 - 8, iSwitchX)
		if aChartData is not None:
			# the area of the diagrams (a dashboard): the tiles with the key figures at the top, below them the page of the overview or of the details; the switches
			# of the page and of the view at the bottom, left of the X
			iChartX = iX + iTableW + 24
			iChartW = iW - iTableW - 36
			iSwitchX = iChartX # (the switches of the page stay where they are on the overview, also when the details use the whole width)
			if bHideList:
				iChartX = iX + 12
				iChartW = iW - 24
			iChartY = self.TABLE_Y + 4
			iChartH = self.TABLE_HEIGHT - 50
			dDetail = self.readDetailData(aDetailUnits)
			iTilesH = self.drawStatTiles(aChartData, dDetail, iChartX, iChartY, iChartW)
			iChartY += iTilesH + 12
			iChartH -= iTilesH + 12
			self.drawStatSwitches(iSwitchX, self.TABLE_Y + self.TABLE_HEIGHT - 34)
			if self.bStatsDetails:
				self.drawDetails(dDetail, iChartX, iChartY, iChartW, iChartH, tKey == "total")
			elif iChartW >= 1000:
				# two blocks side by side: the figures of the statistics (as before), and standing still and the comparison of the transports
				iBlockW = (iChartW - 24) / 2
				self.drawCharts(aChartData, iChartX, iChartY, iBlockW, iChartH, aUnits)
				self.drawCharts2(aChartData, aUnits, iChartX + iBlockW + 24, iChartY, iBlockW, iChartH)
			else:
				self.drawCharts(aChartData, iChartX, iChartY, iChartW, iChartH)

	# the number of the page of the statistics window of all transports: 1 overview, 2 details, 3 table
	def getStatsPageNumber(self):
		if self.bStatsTable:
			return 3
		if self.bStatsDetails:
			return 2
		return 1

	# the checkbox left of the X: the page that is shown is the one the manager opens with when it is opened by hand (checked: it is the one saved)
	def drawDefaultPageBox(self, iRight, iSwitchX):
		if self.szPopup != "total":
			return
		bOn = (CvTroLook.loadDefaultPage() == self.getStatsPageNumber() and CvTroLook.loadDefaultMode() == self.iTotalShown)
		if bOn:
			szBox = u"[X]"
		else:
			szBox = u"[  ]"
		szText = u"<font=2>" + szBox + u" " + localText.getText("TXT_KEY_WTP_TRO_DEFAULT_PAGE", ()) + u"</font>"
		self.iDefaultBoxX = iRight - 230
		self.iDefaultBoxY = self.TABLE_Y + self.TABLE_HEIGHT - 34
		if 1000 <= self.YResolution < 1400:
			# (user 2026-12-19, 1080p only: it would cover the page button, so it stands below it, on the light brown strip under the frame of the window, at the
			# left edge of the page button; 1440p and 720p keep it next to the X)
			self.iDefaultBoxX = iSwitchX
			self.iDefaultBoxY = self.TABLE_Y + self.TABLE_HEIGHT + 8
		self.getScreen().setButtonGFC("TROPopupDefault", szText, "", self.iDefaultBoxX, self.iDefaultBoxY, 230, 30, WidgetTypes.WIDGET_GENERAL, BTN_DEFAULT_PAGE, -1, ButtonStyles.BUTTON_STYLE_STANDARD)
		self.getScreen().show("TROPopupDefault")

	# takes the window away and shows the tables again
	def closePopup(self):
		if self.szPopup is None:
			return
		if self.szPopup == "total" and self.iTypeFilter == 4:
			return # (the table of the other automations cannot be closed)
		self.hidePopup()
		self.drawColumns()

	# the exit button at the bottom: with the statistics window open it goes one step back (see exitPressed), otherwise it closes the manager
	def createExitButton(self):
		screen = self.getScreen()
		szText = u"<font=3b>" + localText.getText("TXT_KEY_PEDIA_SCREEN_EXIT", ()).upper() + u"</font>"
		screen.setButtonGFC("ScreenExit", szText, "", self.MARGIN, self.EXIT_Y, self.XResolution - 2 * self.MARGIN, 30, WidgetTypes.WIDGET_GENERAL, BTN_EXIT, -1, ButtonStyles.BUTTON_STYLE_STANDARD)

	# the exit button or Esc: one step back each time: the page of the details -> the page of the diagrams of the statistics window -> the overview -> the manager
	# closes (the X of the statistics window closes it at once)
	def exitPressed(self):
		if self.szPopup is not None and not (self.szPopup == "total" and self.iTypeFilter == 4):
			if self.bStatsDetails:
				self.bStatsDetails = False
				self.reopenStats()
			else:
				self.closePopup()
		else:
			self.getScreen().hideScreen()

	# the widgets of the window are deleted (the tables are drawn again by the caller)
	def hidePopup(self):
		if self.szPopup is None:
			return
		bTotal = (self.szPopup == "total")
		self.szOtherTopAuto = None
		self.szPopup = None
		screen = self.getScreen()
		if bTotal:
			self.iTotalMode = 0 # (closed: the button starts again with the shown transports)
			self.drawTotalButton()
		# (each widget on its own: one that can be neither deleted nor hidden must not stop the others, else the window would stay half on the screen while it
		# counts as closed, and the next Esc would close the manager)
		self.tDetailChart = None
		self.tSwitches = None
		if self.tSelMarked and self.bSelFromRow:
			self.tSelMarked = False
			self.bSelFromRow = False
			self.tSelDest = None # (the dots of a row of the table of the group "other automations" go with its window)
			self.refreshMinimap()
		for szName in self.aChartWidgets + ["TROUnitFrame", "TROPopupClose", "TROPopupDefault", "TROPopupTable", "TROPopupHead", "TROPopupBG", "TROStatsPage", "TROStatsView"]:
			self.removeWidget(screen, szName)
		self.aChartWidgets = []

	# the number in the name of a new widget of the diagrams: it counts on while the screen is open, so that a new widget never gets the name of an old one that
	# could not be deleted
	def nextChartId(self):
		self.iChartSerial += 1
		return str(self.iChartSerial)

	def removeWidget(self, screen, szName):
		try:
			screen.deleteWidget(szName)
			return
		except:
			pass
		try:
			screen.hide(szName)
		except:
			pass

	# --- the diagrams of the statistics window: bars for the shares and for the turns of the log (data: DLL, wtpChartDataText) ---

	def readChartData(self, szKey, szData):
		aValues = []
		try:
			for szValue in szData.split(u","):
				aValues.append(int(szValue))
		except:
			return None
		if len(aValues) < 16:
			return None
		return aValues

	# a text of the diagrams (a multiline text of the screen, so that it lies over the panel of the window)
	def addChartText(self, szText, iX, iY, iW, iH, iJustify = CvUtil.FONT_LEFT_JUSTIFY):
		screen = self.getScreen()
		szName = "TROChartT" + self.nextChartId()
		screen.addMultilineText(szName, u"<font=2>" + szText + u"</font>", iX, iY, iW, iH, WidgetTypes.WIDGET_GENERAL, -1, -1, iJustify)
		screen.show(szName)
		self.aChartWidgets.append(szName)

	# a bar of up to four segments (fractions of the whole width, in the order of the colors)
	# a whole number with a dot between the thousands: 1.000.000
	def groupDigits(self, iNumber):
		szDigits = unicode(abs(int(iNumber)))
		szResult = u""
		while len(szDigits) > 3:
			szResult = u"." + szDigits[-3:] + szResult
			szDigits = szDigits[:-3]
		szResult = szDigits + szResult
		if iNumber < 0:
			szResult = u"-" + szResult
		return szResult

	def addChartBar(self, iX, iY, iW, iH, aFractions, aColors):
		screen = self.getScreen()
		szName = "TROChartB" + self.nextChartId()
		screen.addStackedBarGFC(szName, iX, iY, iW, iH, InfoBarTypes.NUM_INFOBAR_TYPES, WidgetTypes.WIDGET_GENERAL, -1, -1)
		aTypes = (InfoBarTypes.INFOBAR_STORED, InfoBarTypes.INFOBAR_RATE, InfoBarTypes.INFOBAR_RATE_EXTRA, InfoBarTypes.INFOBAR_EMPTY)
		# the fractions are shares of the whole bar, but the stacked bar of the game takes the percentage of each piece from the space that is still free
		# (not from the whole bar), so the shares are converted
		fUsed = 0.0
		for i in range(4):
			screen.setStackedBarColors(szName, aTypes[i], aColors[i])
			fFraction = 0.0
			if i < len(aFractions):
				fFraction = max(0.0, min(1.0, aFractions[i]))
			fFree = 1.0 - fUsed
			fPercent = 0.0
			if fFree > 0.0001:
				fPercent = min(1.0, fFraction / fFree)
			screen.setBarPercentage(szName, aTypes[i], fPercent)
			fUsed += fFraction
		screen.show(szName)
		self.aChartWidgets.append(szName)

	def getChartColor(self, szName, szFallback):
		iColor = getattr(ColorTypes, szName, None)
		if iColor is None:
			iColor = getattr(ColorTypes, szFallback)
		return iColor

	# the diagrams in the area right of the table: the utilization of the turns, the gold, the sources of the revenue, the goods of the logged turns
	def drawCharts(self, aData, iX, iY, iW, iHeight, aUnits = None):
		cRed = self.getChartColor("COLOR_NEGATIVE_TEXT", "COLOR_EMPTY")
		cYellow = self.getChartColor("COLOR_YELLOW", "COLOR_CITY_BLUE")
		cBlue = self.getChartColor("COLOR_WATER_TEXT", "COLOR_CITY_BLUE")
		cGreen = self.getChartColor("COLOR_POSITIVE_TEXT", "COLOR_CITY_BLUE")
		cEmpty = self.getChartColor("COLOR_EMPTY", "COLOR_EMPTY")
		iTurns = max(1, aData[0])
		iEmpty = aData[1]
		iHalf = max(0, aData[2] - aData[1])
		iFull = aData[3]
		iMiddle = max(0, aData[0] - aData[2] - aData[3])
		iBarH = 22
		iRow = 24
		# 1. the utilization of the turns in service: empty, up to half, more than half, full
		self.addChartText(u"<font=2b>" + localText.getText("TXT_KEY_WTP_TRO_CH_UTIL", (aData[0],)) + u"</font>", iX, iY, iW, iRow)
		iY += iRow
		self.addChartBar(iX, iY, iW, iBarH, [float(iEmpty) / iTurns, float(iHalf) / iTurns, float(iMiddle) / iTurns, float(iFull) / iTurns], [cRed, cYellow, cBlue, cGreen])
		iY += iBarH + 4
		self.addChartText(localText.getText("TXT_KEY_WTP_TRO_CH_UTIL_LEGEND", (100 * iEmpty / iTurns, 100 * iHalf / iTurns, 100 * iMiddle / iTurns, 100 * iFull / iTurns)), iX, iY, iW, iRow * 2)
		iY += iRow * 2 + 12
		# 2. the gold: unloaded value before the taxes and fees, paid for the goods, taxes and fees, earnings (the bars are as long as their share of the largest figure).
		# What was unloaded in the colonies counts only with the price that Europe would pay for it (no gold came in), so it is left out here (it is in the sources of
		# the revenue below). The earnings are what is left: what came in (after the taxes) minus what was paid for the goods. The bar of the unloaded value is split
		# into these three parts: earnings (green), paid for the goods (red), taxes and fees (yellow)
		iValue = aData[6] - aData[13]
		iPaid = min(max(0, aData[7]), max(0, iValue))
		aParts = [(max(0, iValue - aData[7]), cGreen), (iPaid, cRed), (aData[8], cYellow)]
		aGold = [(localText.getText("TXT_KEY_WTP_TRO_CH_VALUE", ()), iValue + aData[8], cGreen, aParts), (localText.getText("TXT_KEY_WTP_TRO_CH_PAID", ()), aData[7], cRed), (localText.getText("TXT_KEY_WTP_TRO_CH_TAX", ()), aData[8], cYellow), (localText.getText("TXT_KEY_WTP_TRO_CH_BALANCE", ()), iValue - aData[7], cBlue)]
		# (with the transports of a window, a click on a row lists the transports for that figure: it covers the gold and the sources of the revenue)
		bByTransport = (aUnits is not None and len(aUnits) >= 2)
		if bByTransport and self.iGoldDetail >= 0:
			iY = self.drawGoldByTransport(aUnits, iX, iY, iW)
			return
		aGoldIds = None
		if bByTransport:
			aGoldIds = [BTN_GOLD_ROW, BTN_GOLD_ROW + 1, BTN_GOLD_ROW + 2, BTN_GOLD_ROW + 3]
		iTitleY = iY
		szCoin = u" %c" % gc.getSymbolID(FontSymbols.GOLD_CHAR)
		iY = self.drawBarRows(localText.getText("TXT_KEY_WTP_TRO_CH_GOLD", ()), aGold, iX, iY, iW, None, aGoldIds, szCoin)
		if bByTransport:
			self.addChartHint(localText.getText("TXT_KEY_WTP_TRO_CH_HINT_GOLD_ROWS", ()), iX, iTitleY, iW)
		iY += 12
		# 3. the sources of the revenue
		aRev = []
		aRevIds = []
		for (szKey, iIndex) in (("TXT_KEY_WTP_TRO_CH_EUROPE", 9), ("TXT_KEY_WTP_TRO_CH_AFRICA", 10), ("TXT_KEY_WTP_TRO_CH_ROYAL", 11), ("TXT_KEY_WTP_TRO_CH_DEAL", 12), ("TXT_KEY_WTP_TRO_CH_COLONY", 13)):
			if iIndex == 13 and aData[8] != 0 and len(aRev) > 0:
				# (user 2026-12-22) the sources of the gold are the figures after the taxes: with this row they add up to the unloaded value before the taxes of the gold
				# above; the goods that only moved between the colonies (no gold) come after it
				aRev.append((localText.getText("TXT_KEY_WTP_TRO_CH_TAX", ()), aData[8], cYellow))
				aRevIds.append(BTN_GOLD_ROW + 2) # (the row of the taxes in the gold above)
			if aData[iIndex] != 0:
				aRev.append((localText.getText(szKey, ()), aData[iIndex], cGreen))
				aRevIds.append(BTN_GOLD_ROW + iIndex - 5) # (GOLD_FIGURES: 4 to 8)
		if len(aRev) > 0:
			if not bByTransport:
				aRevIds = None
			iTitleY = iY
			iY = self.drawBarRows(localText.getText("TXT_KEY_WTP_TRO_CH_REVENUE", ()), aRev, iX, iY, iW, None, aRevIds, szCoin)
			if bByTransport:
				self.addChartHint(localText.getText("TXT_KEY_WTP_TRO_CH_HINT_GOLD_ROWS", ()), iX, iTitleY, iW)
			iY += 12
		# 4. the goods of the logged turns (one transport): on board (blue) and unloaded (green) per turn, the newest turn on top
		iLog = aData[15]
		if iLog > 0 and len(aData) >= 16 + 3 * iLog:
			iMax = 1
			for i in range(iLog):
				iMax = max(iMax, aData[16 + 3 * i + 1] + aData[16 + 3 * i + 2])
			self.addChartText(u"<font=2b>" + localText.getText("TXT_KEY_WTP_TRO_CH_LOG", (iLog,)) + u"</font>", iX, iY, iW, iRow)
			iY += iRow
			for i in range(iLog - 1, -1, -1):
				if iY + iBarH > iHeight:
					break
				iTurn = aData[16 + 3 * i]
				iOn = aData[16 + 3 * i + 1]
				iOff = aData[16 + 3 * i + 2]
				self.addChartText(u"T%d" % iTurn, iX, iY, 70, iBarH)
				self.addChartBar(iX + 70, iY, iW - 70 - 150, iBarH, [float(iOn) / iMax, float(iOff) / iMax, 0.0, 0.0], [cBlue, cGreen, cEmpty, cEmpty])
				self.addChartText(u"%s / %s" % (self.groupDigits(iOn), self.groupDigits(iOff)), iX + iW - 140, iY, 140, iBarH)
				iY += iBarH + 3

	# the second block of the diagrams: the share of the turns at a standstill (the last figure of the data, DLL: wtpChartDataText) and, for the window of all
	# shown transports, how the transports compare: the gold per turn in service and the share of the empty runs
	def drawCharts2(self, aData, aUnits, iX, iY, iW, iHeight):
		cRed = self.getChartColor("COLOR_NEGATIVE_TEXT", "COLOR_EMPTY")
		cGreen = self.getChartColor("COLOR_POSITIVE_TEXT", "COLOR_CITY_BLUE")
		cYellow = self.getChartColor("COLOR_YELLOW", "COLOR_CITY_BLUE")
		cEmpty = self.getChartColor("COLOR_EMPTY", "COLOR_EMPTY")
		iBarH = 22
		iRow = 24
		# 1. standing still against underway (data from the DLL after the log; not there with an older DLL)
		iIdleIndex = 16 + 3 * aData[15]
		if len(aData) > iIdleIndex:
			iTurns = max(1, aData[0])
			iIdle = max(0, min(aData[iIdleIndex], aData[0]))
			self.addChartText(u"<font=2b>" + localText.getText("TXT_KEY_WTP_TRO_CH_IDLE", (aData[0],)) + u"</font>", iX, iY, iW, iRow)
			iY += iRow
			self.addChartBar(iX, iY, iW, iBarH, [float(iIdle) / iTurns, float(iTurns - iIdle) / iTurns, 0.0, 0.0], [cRed, cGreen, cEmpty, cEmpty])
			iY += iBarH + 4
			self.addChartText(localText.getText("TXT_KEY_WTP_TRO_CH_IDLE_LEGEND", (100 * iIdle / iTurns, iIdle, 100 * (iTurns - iIdle) / iTurns)), iX, iY, iW, iRow)
			iY += iRow + 12
		if aUnits is None or len(aUnits) < 2:
			return
		# 2. the transports: gold per turn in service (the best and the weakest if there are many) and the highest shares of one kind of runs. A click on the title
		# of a ranking switches it: the gold or the goods on board per turn in service (the goods: figure of the DLL after the standstill, not there with an older
		# DLL), the runs: empty, up to half, more than half, full
		cBlue = self.getChartColor("COLOR_WATER_TEXT", "COLOR_CITY_BLUE")
		dNames = {}
		for iIndex in self.aVisible:
			dNames[self.Transports[iIndex]["unit"]] = self.Transports[iIndex]["name"]
		aGold = []
		aRuns = []
		bAmountKnown = True
		for iUnit in aUnits:
			try:
				aUnitData = self.readChartData(0, self.player.getUnit(iUnit).getTransportChartData())
			except:
				aUnitData = None
			if aUnitData is None or aUnitData[0] <= 0:
				continue
			# (the window of all types shows transports that are not in the list of the group: their name comes from the unit)
			szName = dNames.get(iUnit, None)
			if szName is None:
				szName = self.getUnitTitle(self.player.getUnit(iUnit))
			iValue = aUnitData[6] / aUnitData[0]
			if self.bRankAmount:
				iAmountIndex = 16 + 3 * aUnitData[15] + 1
				if len(aUnitData) > iAmountIndex:
					iValue = aUnitData[iAmountIndex] / aUnitData[0]
				else:
					bAmountKnown = False
			aGold.append((iValue, szName))
			iTurns = aUnitData[0]
			if self.iRankRuns == 1:
				iRuns = max(0, aUnitData[2] - aUnitData[1]) # up to half (the empty ones are not in it)
			elif self.iRankRuns == 2:
				iRuns = max(0, iTurns - aUnitData[2] - aUnitData[3])
			elif self.iRankRuns == 3:
				iRuns = aUnitData[3]
			else:
				iRuns = aUnitData[1]
			aRuns.append((100 * iRuns / iTurns, szName))
		# all transports of the window are in the rankings (RANK_ROWS rows per page, the buttons below the rows turn the pages)
		aGold.sort()
		aGold.reverse() # (the best first)
		aRows = []
		for i in range(len(aGold)):
			if i < (len(aGold) + 1) / 2:
				aRows.append((aGold[i][1], aGold[i][0], cGreen))
			else:
				aRows.append((aGold[i][1], aGold[i][0], cYellow))
		if len(aRows) > 0:
			szKey = "TXT_KEY_WTP_TRO_CH_RANK_GOLD"
			if self.bRankAmount and bAmountKnown:
				szKey = "TXT_KEY_WTP_TRO_CH_RANK_AMOUNT"
			# (the coin behind gold per turn, the box of the goods behind the goods on board per turn)
			szRankUnit = u" %c" % gc.getSymbolID(FontSymbols.GOLD_CHAR)
			if self.bRankAmount and bAmountKnown:
				szRankUnit = u" %c" % gc.getYieldInfo(YieldTypes.YIELD_TRADE_GOODS).getChar()
			(iY, self.iRankGoldPage, self.iRankGoldPages) = self.drawRankList(localText.getText(szKey, ()), localText.getText("TXT_KEY_WTP_TRO_CH_HINT_RANK", ()), aRows, iX, iY, iW, BTN_RANK_GOLD, BTN_RANK_GOLD_PAGE, self.iRankGoldPage, szRankUnit)
			iY += 12
		aRuns.sort()
		aRuns.reverse() # (the most runs of this kind first)
		aColorsRuns = (cRed, cYellow, cBlue, cGreen)
		aKeysRuns = ("TXT_KEY_WTP_TRO_CH_RANK_EMPTY", "TXT_KEY_WTP_TRO_CH_RANK_HALF", "TXT_KEY_WTP_TRO_CH_RANK_MIDDLE", "TXT_KEY_WTP_TRO_CH_RANK_FULL")
		aRows = []
		for tRuns in aRuns:
			aRows.append((tRuns[1], tRuns[0], aColorsRuns[self.iRankRuns]))
		if len(aRows) > 0:
			(iY, self.iRankRunsPage, self.iRankRunsPages) = self.drawRankList(localText.getText(aKeysRuns[self.iRankRuns], ()), localText.getText("TXT_KEY_WTP_TRO_CH_HINT_RUNS", ()), aRows, iX, iY, iW, BTN_RANK_RUNS, BTN_RANK_RUNS_PAGE, self.iRankRunsPage, u"%")

	# a ranking with pages: the rows of the page, the title is a switch (a transparent button over it, made after the texts: a later widget lies over the earlier
	# ones and gets the click), with more than RANK_ROWS rows a line with the buttons of the pages below. The bars have the scale of the whole ranking.
	# Returns the next free y, the page that is shown (the wanted one if there is such a page) and the number of the pages. szUnit: see drawBarRows
	def drawRankList(self, szTitle, szHint, aRows, iX, iY, iW, iButton, iPageButton, iPage, szUnit = u""):
		iPages = max(1, (len(aRows) + RANK_ROWS - 1) / RANK_ROWS)
		iPage = max(0, min(iPage, iPages - 1))
		iMax = 1
		for tRow in aRows:
			iMax = max(iMax, abs(tRow[1]))
		iTitleY = iY
		iY = self.drawBarRows(szTitle, aRows[iPage * RANK_ROWS:(iPage + 1) * RANK_ROWS], iX, iY, iW, iMax, None, szUnit)
		self.addChartHint(szHint, iX, iTitleY, iW)
		self.addChartButton(iX, iTitleY, iW, 24, iButton)
		if iPages > 1:
			screen = self.getScreen()
			for (iStep, szSign, iButtonX) in ((0, u"-1", iX), (1, u"+1", iX + 90)): # (not "<": the text of the game takes it for the start of a tag)
				szName = "TROChartP" + self.nextChartId()
				screen.setButtonGFC(szName, u"<font=3b>" + szSign + u"</font>", "", iButtonX, iY, 40, 26, WidgetTypes.WIDGET_GENERAL, iPageButton + iStep, -1, ButtonStyles.BUTTON_STYLE_STANDARD)
				screen.show(szName)
				self.aChartWidgets.append(szName)
			self.addChartText(u"%d / %d" % (iPage + 1, iPages), iX + 46, iY + 2, 44, 24)
			iY += 30
		return (iY, iPage, iPages)

	# the small hint at the right end of the title row of a diagram that a click switches
	def addChartHint(self, szText, iX, iY, iW, iHintW = 230, iRightGap = 0):
		screen = self.getScreen()
		szName = "TROChartT" + self.nextChartId()
		screen.addMultilineText(szName, u"<font=1>" + szText + u"</font>", iX + iW - iHintW - iRightGap, iY + 3, iHintW, 22, WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_RIGHT_JUSTIFY)
		screen.show(szName)
		self.aChartWidgets.append(szName)

	# a transparent button over a part of the diagrams (the click is handled in handleInput)
	def addChartButton(self, iX, iY, iW, iH, iButton):
		szButton = "TROChartB" + self.nextChartId()
		self.getScreen().setButtonGFC(szButton, u"", "", iX, iY, iW, iH, WidgetTypes.WIDGET_GENERAL, iButton, -1, ButtonStyles.BUTTON_STYLE_LABEL)
		self.aChartWidgets.append(szButton)

	# rows with a label, a bar and the figure; the longest bar belongs to the largest figure (negative figures have their bar from the amount)
	# the rows of a diagram: (name, figure, color) or (name, figure, color, extra); the extra is a yellow piece behind the bar (the taxes and fees that were taken from
	# what the bar shows), it is not in the figure that stands right of the bar
	# aRows: (text, figure, color) per bar; an optional 4th element is a list of up to 4 parts (amount, color) that the bar is split into instead (the figure
	# is the printed number and the length of the bar, the parts should add up to it)
	# aButtonIds: one button id per row (a transparent button over the row, made after its texts), None: no buttons
	# szUnit: what stands behind every figure: the gold coin, the box of the goods or a percent sign (so that a figure says what it counts, also when the card switches)
	def drawBarRows(self, szTitle, aRows, iX, iY, iW, iMaxValue = None, aButtonIds = None, szUnit = u""):
		iBarH = 22
		MAX_LABEL = 34
		cEmpty = self.getChartColor("COLOR_EMPTY", "COLOR_EMPTY")
		self.addChartText(u"<font=2b>" + szTitle + u"</font>", iX, iY, iW, 24) # (the heading of a diagram in bold)
		iY += 24
		iMax = 1
		if iMaxValue is not None:
			iMax = max(1, iMaxValue) # (the scale of a longer list that this is a page of)
		else:
			for tRow in aRows:
				iMax = max(iMax, abs(tRow[1]))
		iRowNumber = -1
		for tRow in aRows:
			iRowNumber += 1
			aFractions = [float(abs(tRow[1])) / iMax, 0.0, 0.0, 0.0]
			aColors = [tRow[2], cEmpty, cEmpty, cEmpty]
			if len(tRow) > 3:
				aFractions = []
				aColors = []
				for (iAmount, cColor) in tRow[3][:4]:
					aFractions.append(float(iAmount) / iMax)
					aColors.append(cColor)
				while len(aColors) < 4:
					aFractions.append(0.0)
					aColors.append(cEmpty)
			# (a label that does not fit into one line would get scroll arrows in its box: too long labels are cut)
			szLabel = tRow[0]
			if len(szLabel) > MAX_LABEL:
				szLabel = szLabel[:MAX_LABEL - 3] + u"..."
			self.addChartText(szLabel, iX, iY, 250, iBarH)
			self.addChartBar(iX + 250, iY, iW - 250 - 120, iBarH, aFractions, aColors)
			self.addChartText(self.groupDigits(tRow[1]) + szUnit, iX + iW - 110, iY, 110, iBarH, CvUtil.FONT_RIGHT_JUSTIFY) # (right-aligned: the digits and the coin stand below each other)
			if aButtonIds is not None and iRowNumber < len(aButtonIds):
				self.addChartButton(iX, iY, iW, iBarH + 2, aButtonIds[iRowNumber])
			iY += iBarH + 3
		return iY

	# the card of the gold and of the sources of the revenue as a list of the transports of the window: the figure that was clicked (GOLD_FIGURES) per transport, the biggest
	# first, from the height of the first row of the gold; a click on the title goes back. The figures of a transport are the ones of the card (see drawCharts)
	def drawGoldByTransport(self, aUnits, iX, iY, iW):
		cGreen = self.getChartColor("COLOR_POSITIVE_TEXT", "COLOR_CITY_BLUE")
		cRed = self.getChartColor("COLOR_NEGATIVE_TEXT", "COLOR_EMPTY")
		cYellow = self.getChartColor("COLOR_YELLOW", "COLOR_CITY_BLUE")
		cBlue = self.getChartColor("COLOR_WATER_TEXT", "COLOR_CITY_BLUE")
		(szKey, cColor) = GOLD_FIGURES[self.iGoldDetail]
		cColor = (cGreen, cRed, cYellow, cBlue)[cColor]
		dNames = {}
		for iIndex in self.aVisible:
			dNames[self.Transports[iIndex]["unit"]] = self.Transports[iIndex]["name"]
		aList = []
		for iUnit in aUnits:
			try:
				aUnitData = self.readChartData(0, self.player.getUnit(iUnit).getTransportChartData())
			except:
				aUnitData = None
			if aUnitData is None:
				continue
			iFigure = self.getGoldFigure(aUnitData, self.iGoldDetail)
			if iFigure == 0:
				continue
			szName = dNames.get(iUnit, None)
			if szName is None:
				szName = self.getUnitTitle(self.player.getUnit(iUnit))
			aList.append((iFigure, szName))
		aList.sort()
		aList.reverse()
		aRows = []
		for tFigure in aList:
			aRows.append((tFigure[1], tFigure[0], cColor))
		iTitleY = iY
		(iY, self.iGoldPage, self.iGoldPages) = self.drawRankList(localText.getText("TXT_KEY_WTP_TRO_CH_BY_TRANSPORT", (localText.getText(szKey, ()),)), localText.getText("TXT_KEY_WTP_TRO_CH_HINT_GOLD_BACK", ()), aRows, iX, iY, iW, BTN_GOLD_BACK, BTN_GOLD_PAGE, self.iGoldPage, u" %c" % gc.getSymbolID(FontSymbols.GOLD_CHAR))
		# a click on a row goes back too, like in the windows of the markets and of the growth (the button is made after the rows, it covers them and not the buttons of the pages)
		iShown = min(RANK_ROWS, len(aRows) - self.iGoldPage * RANK_ROWS)
		if iShown > 0:
			self.addChartButton(iX, iTitleY + 24, iW, 25 * iShown, BTN_GOLD_BACK)
		return iY

	# one figure of the card of the gold or of the sources of the revenue (GOLD_FIGURES) from the data of the statistics (aData of drawCharts)
	def getGoldFigure(self, aData, iFigure):
		iValue = aData[6] - aData[13]
		if iFigure == 0:
			return iValue + aData[8] # unloaded value before the taxes and fees
		elif iFigure == 1:
			return aData[7] # paid for the goods
		elif iFigure == 2:
			return aData[8] # taxes and fees
		elif iFigure == 3:
			return iValue - aData[7] # earnings
		return aData[iFigure + 5] # the sources of the revenue: Europe, Africa, Port Royal, deals, colonies (9 to 13)

	# --- the dashboard of the statistics window: tiles, switches, the page of the details (data: DLL, CyPlayer.getTransportDetailData) ---

	# the history of one good of the transports (aUnits) added up, from the DLL (CyPlayer.getTransportGoodHistoryData): a list of (turn, [gold received, gold paid, value unloaded in colonies])
	# with a row for every turn from the first one recorded to the last (turns without numbers: zeros)
	def readGoodRows(self, aUnits, iYield):
		dTurns = {}
		try:
			szData = self.player.getTransportGoodHistoryData(u",".join([str(i) for i in aUnits]))
		except:
			return []
		for szLine in szData.split(u"\n"):
			aParts = szLine.split(u"\t")
			if len(aParts) < 5:
				continue
			try:
				if int(aParts[1]) == iYield:
					dTurns[int(aParts[0])] = [int(aParts[2]), int(aParts[3]), int(aParts[4])]
			except:
				pass
		aRows = []
		if len(dTurns) > 0:
			aTurns = dTurns.keys()
			aTurns.sort()
			for iTurn in range(aTurns[0], aTurns[-1] + 1):
				aRows.append((iTurn, dTurns.get(iTurn, [0, 0, 0])))
		return aRows

	# the gold of the goods of the last iTurns completed turns (the period of the curve): {good: [sold gold, bought gold, value unloaded in colonies]}, from the history per turn and
	# good (it has no amounts of goods and no places, so only the value by good in gold follows the period)
	def readGoodWindowSums(self, aUnits, iTurns, tRange = None):
		dSums = {}
		try:
			szData = self.player.getTransportGoodHistoryData(u",".join([str(i) for i in aUnits]))
		except:
			return dSums
		iLast = gc.getGame().getGameTurn() - 1
		iFirst = iLast - iTurns + 1
		if tRange is not None:
			(iFirst, iLast) = tRange # (a chosen range of turns, both included)
		for szLine in szData.split(u"\n"):
			aParts = szLine.split(u"\t")
			if len(aParts) < 5:
				continue
			try:
				iTurn = int(aParts[0])
				if iTurn < iFirst or iTurn > iLast:
					continue
				iYield = int(aParts[1])
				if not dSums.has_key(iYield):
					dSums[iYield] = [0, 0, 0]
				for i in range(3):
					dSums[iYield][i] += int(aParts[2 + i])
			except:
				pass
		return dSums

	# the details of the transports added up: "yields" good -> [sold amount, sold gold, taxes, bought amount, bought gold, colony amount, colony value, deal amount],
	# "places" [(key, name, amount, value, turns standing still)], "danger" [turns near an enemy, stops, attacked, turns], "blocks" [(start turn, [earnings,
	# slots, colony value, turns])] (the last block is the one that runs now). None without data
	def readDetailData(self, aUnits):
		if aUnits is None or len(aUnits) == 0:
			return None
		try:
			szData = self.player.getTransportDetailData(u",".join([str(i) for i in aUnits]), self.bStatsRecent)
		except:
			return None
		dDetail = {"yields": {}, "places": [], "goodplaces": [], "danger": [0, 0, 0, 0], "blocks": [], "blocksX": {}, "units": list(aUnits)}
		for szLine in szData.split(u"\n"):
			aParts = szLine.split(u"\t")
			try:
				if aParts[0] == u"Y" and len(aParts) >= 10:
					dDetail["yields"][int(aParts[1])] = [int(x) for x in aParts[2:10]]
				elif aParts[0] == u"P" and len(aParts) >= 6:
					szName = aParts[2]
					if int(aParts[1]) == 0:
						szName = localText.getText("TXT_KEY_WTP_TRO_DT_PLACE_OTHER", ())
					dDetail["places"].append((int(aParts[1]), szName, int(aParts[3]), int(aParts[4]), int(aParts[5])))
				elif aParts[0] == u"G" and len(aParts) >= 5:
					dDetail["goodplaces"].append((int(aParts[1]), int(aParts[2]), int(aParts[3]), int(aParts[4])))
				elif aParts[0] == u"D" and len(aParts) >= 5:
					dDetail["danger"] = [int(x) for x in aParts[1:5]]
				elif aParts[0] == u"B" and len(aParts) >= 6:
					dDetail["blocks"].append((int(aParts[1]), [int(x) for x in aParts[2:6]]))
					# the second history (slots used, cargo space, turns without cargo, turns standing still, goods delivered): only when all transports have it for the block
					if len(aParts) >= 13 and int(aParts[11]) > 0 and int(aParts[11]) == int(aParts[12]):
						dDetail["blocksX"][int(aParts[1])] = [int(x) for x in aParts[6:11]]
			except:
				pass
		return dDetail

	# the margin on the paid goods: per good the average price of a sale minus the average price of a purchase, for the amount that was bought and also sold
	# (goods of the own production are not in it: they were not bought). (percent, profit, cost of these goods) or None
	def computeMargin(self, dDetail):
		if dDetail is None:
			return None
		fProfit = 0.0
		fCost = 0.0
		for aValues in dDetail["yields"].values():
			iSold = aValues[0]
			iBought = aValues[3]
			if iSold <= 0 or iBought <= 0:
				continue
			iPieces = min(iSold, iBought)
			fSell = float(aValues[1]) / iSold
			fBuy = float(aValues[4]) / iBought
			fProfit += (fSell - fBuy) * iPieces
			fCost += fBuy * iPieces
		if fCost <= 0.0:
			return None
		return (int(100.0 * fProfit / fCost), int(fProfit), int(fCost))

	# a panel with rounded corners (a card of the dashboard) with its title
	def addChartPanel(self, szTitle, iX, iY, iW, iH):
		screen = self.getScreen()
		szName = "TROChartP" + self.nextChartId()
		screen.addPanel(szName, u"", u"", False, False, iX, iY, iW, iH, PanelStyles.PANEL_STYLE_IN, WidgetTypes.WIDGET_GENERAL, -1, -1)
		screen.show(szName)
		self.aChartWidgets.append(szName)
		if szTitle:
			iTitleY = 6
			if self.bCompactTitles:
				iTitleY = 1 # (the details at 1080p: the titles of the cards are closer to the upper frame)
			self.addChartText(u"<font=3b>" + szTitle + u"</font>", iX + 10, iY + iTitleY, iW - 20, 30)

	# the color tag of a text in the color of a ColorTypes
	def colorTag(self, iColor):
		try:
			kColor = gc.getColorInfo(int(iColor)).getColor()
			return u"<color=%d,%d,%d>" % (int(kColor.r * 255), int(kColor.g * 255), int(kColor.b * 255))
		except:
			return u"<color=255,255,255>"

	def getLegendText(self, aColors, aNames):
		szText = u""
		for i in range(len(aNames)):
			if i > 0:
				szText += u"    "
			szText += self.colorTag(aColors[i]) + aNames[i] + u"</color>"
		return szText

	def cutText(self, szText, iMax):
		if len(szText) > iMax:
			return szText[:iMax - 3] + u"..."
		return szText

	# the figure of the tiles of the earnings: the earnings, then after a slash the "theoretical" earnings in blue (the colors of the curve of the colonies): the value
	# of the goods that were only moved between colonies (value of Europe, no sale, no gold: aData[13]); one gold sign at the end
	def twoFigures(self, iEarn, iColony, cBlue, cWhite, szGold):
		return self.groupDigits(iEarn) + u"</color>" + self.colorTag(cWhite) + u" / </color>" + self.colorTag(cBlue) + self.groupDigits(iColony) + szGold

	# the tiles with the key figures; returns their height
	def drawStatTiles(self, aData, dDetail, iX, iY, iW):
		iH = 84
		b1080 = (1000 <= self.YResolution < 1400)
		bTall = (b1080 and not self.bStatsDetails)
		bSmall = (b1080 and self.bStatsDetails)
		if bSmall:
			iH = 66 # (user 2026-12-19, 1080p only, on the details: low tiles with smaller fonts, so that the diagrams and the table below get more height)
		if bTall:
			iH = 136 # (user 2026-12-19, 1080p only, on the overview: five tiles (without the margin) that are higher, with room for two lines in each text)
		iTurns = max(1, aData[0])
		iEarnings = aData[6] - aData[13] - aData[7]
		iIdleIndex = 16 + 3 * aData[15]
		iIdle = 0
		if len(aData) > iIdleIndex:
			iIdle = aData[iIdleIndex]
		cGreen = self.getChartColor("COLOR_POSITIVE_TEXT", "COLOR_CITY_BLUE")
		cRed = self.getChartColor("COLOR_NEGATIVE_TEXT", "COLOR_EMPTY")
		cWhite = self.getChartColor("COLOR_WHITE", "COLOR_WHITE")
		cBlue = self.getChartColor("COLOR_WATER_TEXT", "COLOR_CITY_BLUE")
		cEarn = cGreen
		if iEarnings < 0:
			cEarn = cRed
		szMargin = u"-"
		tMargin = self.computeMargin(dDetail)
		if tMargin is not None:
			szMargin = self.groupDigits(tMargin[0]) + u"%"
		iUtil = 0
		if aData[5] > 0:
			iUtil = 100 * aData[4] / aData[5]
		szGold = u"%c" % gc.getSymbolID(FontSymbols.GOLD_CHAR)
		aTiles = [
			("TXT_KEY_WTP_TRO_TILE_EARNINGS", self.twoFigures(iEarnings, aData[13], cBlue, cWhite, szGold), localText.getText("TXT_KEY_WTP_TRO_TILE_EARNINGS_SUB", ()), cEarn),
			("TXT_KEY_WTP_TRO_TILE_PER_TURN", self.twoFigures(iEarnings / iTurns, aData[13] / iTurns, cBlue, cWhite, szGold), localText.getText("TXT_KEY_WTP_TRO_TILE_PER_TURN_SUB", (self.groupDigits(aData[0]),)), cEarn),
			("TXT_KEY_WTP_TRO_TILE_UTIL", u"%d%%" % iUtil, localText.getText("TXT_KEY_WTP_TRO_TILE_UTIL_SUB", ()), cWhite),
			("TXT_KEY_WTP_TRO_TILE_EMPTY", u"%d%%" % (100 * aData[1] / iTurns), localText.getText("TXT_KEY_WTP_TRO_TILE_SHARE_SUB", (self.groupDigits(aData[1]),)), cWhite),
			("TXT_KEY_WTP_TRO_TILE_IDLE", u"%d%%" % (100 * iIdle / iTurns), localText.getText("TXT_KEY_WTP_TRO_TILE_SHARE_SUB", (self.groupDigits(iIdle),)), cWhite),
			("TXT_KEY_WTP_TRO_TILE_MARGIN", szMargin, localText.getText("TXT_KEY_WTP_TRO_TILE_MARGIN_SUB", ()), cWhite)]
		# a click on a tile steps its time window (STAT_WINDOWS): the figure of the last N turns from the blocks of the history (the tile of the margin has none)
		if dDetail is not None:
			aBlocks = dDetail["blocks"][:-1]
			for iTile in range(5):
				iWindow = STAT_WINDOWS[self.aStatWindow[iTile]]
				bRange = (self.tDetRange is not None and self.aStatWindow[iTile] == 0)
				if iWindow <= 0 and not bRange:
					continue
				if bRange:
					# (a tile that was not stepped: the chosen range of the curve)
					aLast = CvTroLook.cutRange(aBlocks, self.tDetRange)
				else:
					aLast = aBlocks[-(iWindow / HISTORY_BLOCK):]
				iWTurns = 0
				iWEarn = 0
				iWColony = 0
				iWSlots = 0
				iWCap = 0
				iWEmpty = 0
				iWIdle = 0
				bExtra = len(aLast) > 0
				for (iBTurn, aBValues) in aLast:
					iWTurns += aBValues[3]
					iWEarn += aBValues[0]
					iWColony += aBValues[2]
					if dDetail["blocksX"].has_key(iBTurn):
						aX = dDetail["blocksX"][iBTurn]
						iWSlots += aX[0]
						iWCap += aX[1]
						iWEmpty += aX[2]
						iWIdle += aX[3]
					else:
						bExtra = False
				szWSub = localText.getText("TXT_KEY_WTP_TRO_TILE_WINDOW", (len(aLast) * HISTORY_BLOCK,))
				szNone = localText.getText("TXT_KEY_WTP_TRO_TILE_WINDOW_NONE", ())
				(szKey, szValue, szSub, cColor) = aTiles[iTile]
				if iTile == 0:
					cW = cGreen
					if iWEarn < 0:
						cW = cRed
					aTiles[iTile] = (szKey, self.twoFigures(iWEarn, iWColony, cBlue, cWhite, szGold), szWSub, cW)
				elif iTile == 1 and iWTurns > 0:
					cW = cGreen
					if iWEarn < 0:
						cW = cRed
					aTiles[iTile] = (szKey, self.twoFigures(iWEarn / iWTurns, iWColony / iWTurns, cBlue, cWhite, szGold), szWSub, cW)
				elif iTile == 2 and bExtra and iWCap > 0:
					aTiles[iTile] = (szKey, u"%d%%" % (100 * iWSlots / iWCap), szWSub, cColor)
				elif iTile == 3 and bExtra and iWTurns > 0:
					aTiles[iTile] = (szKey, u"%d%%" % (100 * iWEmpty / iWTurns), szWSub, cColor)
				elif iTile == 4 and bExtra and iWTurns > 0:
					aTiles[iTile] = (szKey, u"%d%%" % (100 * iWIdle / iWTurns), szWSub, cColor)
				else:
					aTiles[iTile] = (szKey, u"-", szNone, cColor)
		if b1080:
			aTiles = aTiles[:5] # (the tile of the margin falls away at 1080p; the margin stays in the details)
		iGap = 10
		iTileW = (iW - (len(aTiles) - 1) * iGap) / len(aTiles)
		iTileX = iX
		iTileNumber = 0
		for (szKey, szValue, szSub, cColor) in aTiles:
			self.addChartPanel(None, iTileX, iY, iTileW, iH)
			szFont = u"4b"
			# (the two figures of the earnings: a smaller font when they are long, by the characters that are seen, without the color tags and the gold sign counting as one)
			iSeen = len(re.sub(u"<[^>]*>", u"", szValue))
			if iSeen > 18:
				szFont = u"2"
			elif iSeen > 10:
				szFont = u"3b"
			if bSmall:
				if iSeen > 18:
					szFont = u"1"
				else:
					szFont = u"3b"
					if iSeen > 14:
						szFont = u"2"
				self.addChartText(u"<font=1>" + self.cutText(localText.getText(szKey, ()), 40) + u"</font>", iTileX + 10, iY + 3, iTileW - 20, 18)
				self.addChartText(u"<font=" + szFont + u">" + self.colorTag(cColor) + szValue + u"</color></font>", iTileX + 10, iY + 19, iTileW - 20, 28)
				self.addChartText(u"<font=1>" + self.cutText(szSub, 60) + u"</font>", iTileX + 10, iY + 46, iTileW - 20, 18)
			elif bTall:
				# (higher tile: the title, the figure and the text below it have two lines each; the narrow tile takes smaller fonts for the long figures)
				if iSeen > 7:
					szFont = u"2"
				elif iSeen > 5:
					szFont = u"3b"
				self.addChartText(localText.getText(szKey, ()), iTileX + 10, iY + 4, iTileW - 20, 40)
				self.addChartText(u"<font=" + szFont + u">" + self.colorTag(cColor) + szValue + u"</color></font>", iTileX + 10, iY + 44, iTileW - 20, 44)
				self.addChartText(u"<font=1>" + szSub + u"</font>", iTileX + 10, iY + 90, iTileW - 20, 44)
			else:
				self.addChartText(self.cutText(localText.getText(szKey, ()), 30), iTileX + 10, iY + 4, iTileW - 20, 26)
				self.addChartText(u"<font=" + szFont + u">" + self.colorTag(cColor) + szValue + u"</color></font>", iTileX + 10, iY + 24, iTileW - 20, 40)
				self.addChartText(u"<font=1>" + self.cutText(szSub, 44) + u"</font>", iTileX + 10, iY + 60, iTileW - 20, 24)
			if iTileNumber < 5:
				# a transparent button over the tile (the tile of the margin has no time window)
				szTileButton = "TROChartB" + self.nextChartId()
				self.getScreen().setButtonGFC(szTileButton, u"", "", iTileX, iY, iTileW, iH, WidgetTypes.WIDGET_GENERAL, BTN_STAT_TILE + iTileNumber, -1, ButtonStyles.BUTTON_STYLE_LABEL)
				self.aChartWidgets.append(szTileButton)
			iTileNumber += 1
			iTileX += iTileW + iGap
		return iH

	# the switches of the statistics window: page (overview / details) and view (whole time / last turns)
	# the left edge of the view button next to the page button at iPageX: right of it, at 1080p (user 2026-12-19) left of it (the diagrams are narrower there)
	def getViewButtonX(self, iPageX):
		if 1000 <= self.YResolution < 1400:
			return iPageX - 432
		return iPageX + 372

	def drawStatSwitches(self, iX, iY):
		screen = self.getScreen()
		if self.bStatsTable and self.szPopup == "total":
			szPage = localText.getText("TXT_KEY_WTP_TRO_STATS_PAGE_TABLE", ())
		elif self.bStatsDetails:
			szPage = localText.getText("TXT_KEY_WTP_TRO_STATS_PAGE_DETAILS", ())
		else:
			szPage = localText.getText("TXT_KEY_WTP_TRO_STATS_PAGE_OVERVIEW", ())
		if CvTroLook.PERIODS[self.iDetCurveWin] == 1:
			szView = localText.getText("TXT_KEY_WTP_TRO_STATS_VIEW_NOW", ())
		elif self.iDetCurveWin > 0:
			szView = localText.getText("TXT_KEY_WTP_TRO_STATS_VIEW_PERIOD", (CvTroLook.PERIODS[self.iDetCurveWin],))
		else:
			szView = localText.getText("TXT_KEY_WTP_TRO_STATS_VIEW_TOTAL", ())
		self.tSwitches = (iX, iY)
		screen.setButtonGFC("TROStatsPage", u"<font=2>" + szPage + u"</font>", "", iX, iY, 360, 30, WidgetTypes.WIDGET_GENERAL, BTN_STATS_PAGE, -1, ButtonStyles.BUTTON_STYLE_STANDARD)
		screen.setButtonGFC("TROStatsView", u"<font=2>" + szView + u"</font>", "", self.getViewButtonX(iX), iY, 420, 30, WidgetTypes.WIDGET_GENERAL, BTN_STATS_VIEW, -1, ButtonStyles.BUTTON_STYLE_STANDARD)
		screen.show("TROStatsPage")
		if self.bStatsTable and self.szPopup == "total":
			screen.hide("TROStatsView") # (the table has no period)
		else:
			screen.show("TROStatsView")

	# the page of the details: the curve of the earnings, three rankings (value by good, destinations, standing still), the table of the goods and the danger
	def drawDetails(self, dDetail, iX, iY, iW, iH, bTotal):
		if dDetail is None:
			self.addChartText(localText.getText("TXT_KEY_WTP_TRO_DT_NO_DATA", ()), iX, iY, iW, 60)
			return
		iGap = 12
		iPercent1 = 30
		iPercent2 = 34
		if 1000 <= self.YResolution < 1400:
			# (user 2026-12-19, 1080p only: smaller gaps and a smaller middle row, so that the curve and the table of the goods get more height)
			iGap = 8
			iPercent1 = 30
			iPercent2 = 29
		iRow1H = (iH - 2 * iGap) * iPercent1 / 100
		iRow2H = (iH - 2 * iGap) * iPercent2 / 100
		iRow3H = iH - 2 * iGap - iRow1H - iRow2H
		iThirdW = (iW - 2 * iGap) / 3
		iY2 = iY + iRow1H + iGap
		iY3 = iY2 + iRow2H + iGap
		self.iDetNavY = -1
		self.bCompactTitles = (1000 <= self.YResolution < 1400)
		if 1000 <= self.YResolution < 1400:
			self.iDetNavY = iY2 + iRow2H - 30 # (user 2026-12-19, 1080p only: the buttons of the pages of the three cards stand at the right edge in the line of the yellow period text)
		cGreen = self.getChartColor("COLOR_POSITIVE_TEXT", "COLOR_CITY_BLUE")
		cBlue = self.getChartColor("COLOR_WATER_TEXT", "COLOR_CITY_BLUE")
		cRed = self.getChartColor("COLOR_NEGATIVE_TEXT", "COLOR_EMPTY")
		# 1. the curve: the earnings and the value unloaded in colonies per block (the block that runs now is left out)
		bGoodCurve = (self.iDetGood >= 0 and dDetail.has_key("units") and dDetail["yields"].has_key(self.iDetGood))
		self.iDetHoverRight = -1 # (the text under the cursor ends at the right edge of the curve, or left of the hint of the card)
		if bGoodCurve:
			self.addChartPanel(localText.getText("TXT_KEY_WTP_TRO_DT_GOOD_CURVE", (gc.getYieldInfo(self.iDetGood).getDescription(),)), iX, iY, iW, iRow1H)
			szGoodHint = localText.getText("TXT_KEY_WTP_MS_HINT_GOOD_BACK", ())
			self.addChartHint(szGoodHint, iX, iY, iW, 360, 10) # (right-justified, ending where the line of the period of the curve under it ends)
			self.iDetHoverRight = iX + iW - 10 - 7 * len(re.sub(u"<[^>]*>", u"", szGoodHint)) - 20
		elif self.bCompactTitles:
			# (user 2026-12-19, 1080p only: no title over the curve; the legend stands at the top, the yellow text right of the curve in several lines)
			self.addChartPanel(None, iX, iY, iW, iRow1H)
		else:
			self.addChartPanel(localText.getText("TXT_KEY_WTP_TRO_DT_HISTORY", ()), iX, iY, iW, iRow1H)
		bCompactCurve = (self.bCompactTitles and not bGoodCurve)
		self.iDetHoverUp = 56
		iCurveSide = 0 # (the width right of the curve that the yellow text takes)
		if bCompactCurve:
			iCurveSide = 200 # (the yellow text takes up to three lines in this width)
			self.iDetHoverRight = iX + iW - iCurveSide
			self.iDetHoverUp = 28
		aNames = [localText.getText("TXT_KEY_WTP_TRO_DT_LEG_EARNINGS", ()), localText.getText("TXT_KEY_WTP_TRO_DT_LEG_COLONY", ())]
		if bCompactCurve:
			aNames[0] = localText.getText("TXT_KEY_WTP_TRO_DT_LEG_EARNINGS_PT", ())
		cWhite = self.getChartColor("COLOR_WHITE", "COLOR_WHITE")
		aBlocks = []
		iAmountBlocks = 0
		aCurveBlocks = self.cutDetRows(dDetail["blocks"][:-1])
		szPeriod = CvTroLook.rangeText(localText, self.tDetRange, self.iDetPick, self.iDetCurveWin, CvTroLook.PERIODS, "TXT_KEY_WTP_MS_CURVE_PERIOD_NOW")
		for (iTurn, aValues) in aCurveBlocks:
			# the goods delivered (sold, unloaded in colonies, given in deals) as a third curve with a scale of its own: None where the DLL has not recorded it
			iAmount = None
			if dDetail["blocksX"].has_key(iTurn):
				iAmount = dDetail["blocksX"][iTurn][4]
				iAmountBlocks += 1
			aBlocks.append((iTurn, [aValues[0], aValues[2], iAmount]))
		bAmount = (iAmountBlocks >= 2)
		aColors = [cGreen, cBlue]
		if bAmount:
			aColors = aColors + [cWhite]
			aNames = aNames + [localText.getText("TXT_KEY_WTP_TRO_DT_LEG_AMOUNT", ())]
		if bGoodCurve:
			# the curve of one good (a click on a row of the table): gold received, gold paid, value unloaded in colonies, per turn
			aBlocks = self.cutDetRows(self.readGoodRows(dDetail["units"], self.iDetGood))
			bAmount = False
			aColors = [cGreen, cRed, cBlue]
			aNames = [localText.getText("TXT_KEY_WTP_TRO_DT_LEG_SOLD", ()), localText.getText("TXT_KEY_WTP_TRO_DT_LEG_BOUGHT", ()), localText.getText("TXT_KEY_WTP_TRO_DT_LEG_COLONY", ())]
		if bCompactCurve:
			self.addChartText(self.getLegendText(aColors, aNames), iX + 10, iY + 4, iW - 20 - iCurveSide, 26)
			# (the period of the curve: yellow, in several lines right of the curve)
			szPeriodName = "TROChartT" + self.nextChartId()
			self.getScreen().addMultilineText(szPeriodName, u"<font=1>" + szPeriod + u"</font>", iX + iW - iCurveSide, iY + 34, iCurveSide - 4, iRow1H - 44, WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_LEFT_JUSTIFY)
		else:
			self.addChartText(self.getLegendText(aColors, aNames), iX + 10, iY + 32, iW - 20, 26)
			# (the period of the curve, right in the line of the legend)
			szPeriodName = "TROChartT" + self.nextChartId()
			self.getScreen().addMultilineText(szPeriodName, u"<font=1>" + szPeriod + u"</font>", iX + iW - 640, iY + 34, 630, 24, WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_RIGHT_JUSTIFY)
		self.getScreen().show(szPeriodName)
		self.aChartWidgets.append(szPeriodName)
		if len(aBlocks) < 2:
			self.addChartText(localText.getText("TXT_KEY_WTP_MS_NO_HISTORY", (2 * HISTORY_BLOCK,)), iX + 10, iY + 64, iW - 20, 30)
		else:
			iRightSpace = 16
			iOwn = -1
			if bAmount:
				iRightSpace = 90 # (the figures of the scale of the goods)
				if bCompactCurve:
					iRightSpace = 56 # (1080p: five digits at most; the yellow text starts right behind the scale)
				iOwn = 2
			if bCompactCurve:
				self.drawDetailCurve(aBlocks, aColors, aNames, iX + 90, iY + 34, iW - 90 - iRightSpace - iCurveSide, iRow1H - 34 - 30, iOwn)
			else:
				self.drawDetailCurve(aBlocks, aColors, aNames, iX + 90, iY + 62, iW - 90 - iRightSpace, iRow1H - 62 - 30, iOwn)
		if bGoodCurve:
			# a transparent button over the title of the curve of one good (after the rest of the card): the click goes back to the curve of the earnings
			szBackButton = "TROChartG" + self.nextChartId()
			self.getScreen().setButtonGFC(szBackButton, u"", "", iX, iY, iW, 34, WidgetTypes.WIDGET_GENERAL, BTN_DET_GOOD_BACK, -1, ButtonStyles.BUTTON_STYLE_LABEL)
			self.getScreen().show(szBackButton)
			self.aChartWidgets.append(szBackButton)
		# the symbols: the coin behind gold, the box (trade goods) behind amounts of goods
		szCoin = u" %c" % gc.getSymbolID(FontSymbols.GOLD_CHAR)
		szBox = u" %c" % gc.getYieldInfo(YieldTypes.YIELD_TRADE_GOODS).getChar()
		# 2. value by good: sold (gold received) and unloaded in colonies (price of Europe)
		dYields = dDetail["yields"]
		szGoodsKey = "TXT_KEY_WTP_TRO_DT_GOODS"
		if self.bGoodsAmount:
			szGoodsKey = "TXT_KEY_WTP_TRO_DT_GOODS_AMOUNT"
		# (a click on a row lists the transports for that good: the card is then "<good> by transport", a click on its rows goes back; the title still switches gold / goods)
		bCardByTransport = (self.iDetCardGood >= 0 and dDetail.has_key("units"))
		szCardTitle = localText.getText(szGoodsKey, ())
		if bCardByTransport:
			szCardTitle = localText.getText("TXT_KEY_WTP_TRO_CH_BY_TRANSPORT", (gc.getYieldInfo(self.iDetCardGood).getDescription(),))
		# (user 2026-12-19, 1080p only: the card of the goods stands right, in the place of the standing still, and also has the place of the danger below it, which falls away;
		# the standing still goes to the left)
		b1080 = (1000 <= self.YResolution < 1400)
		iGoodsX = iX
		iGoodsH = iRow2H
		iBarsTop = 62
		iBarsBottom = 32
		if b1080:
			iGoodsX = iX + 2 * (iThirdW + iGap)
			iGoodsH = iRow2H + iGap + iRow3H
			iBarsTop = 34
			iBarsBottom = 34
			self.iDetNavY = iY2 + iGoodsH - 30
		self.addChartPanel(szCardTitle, iGoodsX, iY2, iThirdW, iGoodsH)
		if bCardByTransport:
			self.addChartHint(localText.getText("TXT_KEY_WTP_TRO_DT_HINT_CARD_BACK", ()), iGoodsX, iY2, iThirdW, 330)
		else:
			self.addChartHint(localText.getText("TXT_KEY_WTP_TRO_DT_HINT_CARD_ROWS", ()), iGoodsX, iY2, iThirdW, 330)
		self.addChartButton(iGoodsX, iY2, iThirdW, 30, BTN_GOODS) # (after the title: a later widget gets the click)
		if b1080:
			# (user 2026-12-19, 1080p only: the legend is short and stands at the bottom, right-aligned, left of the buttons of the pages and right of the yellow period text)
			szLegSold = re.sub(u"\\s*\\([^)]*\\)", u"", localText.getText("TXT_KEY_WTP_TRO_DT_LEG_SOLD", ()))
			szLegColony = re.sub(u"\\s*\\([^)]*\\)", u"", localText.getText("TXT_KEY_WTP_TRO_DT_LEG_COLONY", ()))
			self.addChartText(u"<font=1>" + self.getLegendText([cGreen, cBlue], [szLegSold, szLegColony]) + u"</font>", iGoodsX + 150, iY2 + iGoodsH - 26, iThirdW - 300, 22, CvUtil.FONT_RIGHT_JUSTIFY)
		else:
			self.addChartText(self.getLegendText([cGreen, cBlue], [localText.getText("TXT_KEY_WTP_TRO_DT_LEG_SOLD", ()), localText.getText("TXT_KEY_WTP_TRO_DT_LEG_COLONY", ())]), iGoodsX + 10, iY2 + 32, iThirdW - 20, 26)
		# the period of the curve (a click on the curve) also counts for the value in gold; the amounts of goods have no history per turn and stay as the view above has them
		if (not self.bGoodsAmount) and (CvTroLook.PERIODS[self.iDetCurveWin] > 0 or self.tDetRange is not None) and dDetail.has_key("units"):
			dWindow = self.readGoodWindowSums(dDetail["units"], CvTroLook.PERIODS[self.iDetCurveWin], self.tDetRange)
			dYields = {}
			for iYield in dWindow.keys():
				aWindow = dWindow[iYield]
				dYields[iYield] = [0, aWindow[0], 0, 0, aWindow[1], 0, aWindow[2], 0]
		aRows = []
		for iYield in dYields.keys():
			aValues = dYields[iYield]
			# (the value in gold: sold + unloaded in colonies; the amount of goods: the same two)
			if self.bGoodsAmount:
				iSum = aValues[0] + aValues[5]
			else:
				iSum = aValues[1] + aValues[6]
			if iSum > 0:
				aRows.append((iSum, iYield))
		aRows.sort()
		aRows.reverse()
		aBars = []
		for (iSum, iYield) in aRows:
			aValues = dYields[iYield]
			kYield = gc.getYieldInfo(iYield)
			if self.bGoodsAmount:
				aParts = [(aValues[0], cGreen), (aValues[5], cBlue)]
			else:
				aParts = [(aValues[1], cGreen), (aValues[6], cBlue)]
			aBars.append((self.cutText(u"%c %s" % (kYield.getChar(), kYield.getDescription()), 22), iSum, aParts))
		szGoodsSuffix = szCoin
		if self.bGoodsAmount:
			szGoodsSuffix = szBox
		if bCardByTransport:
			aBars = self.getCardByTransportBars(dDetail, cGreen, cBlue)
			(self.iGoodsPage, self.iGoodsPages) = self.drawDetailBars(aBars, iGoodsX + 10, iY2 + iBarsTop, iThirdW - 20, (iGoodsH - iBarsTop - iBarsBottom) / 27, szGoodsSuffix, BTN_GOODS_PAGE, self.iGoodsPage, -1, None, BTN_DET_CARD_BACK, iY2 + 30)
		else:
			aCardIds = [tRow[1] for tRow in aRows]
			(self.iGoodsPage, self.iGoodsPages) = self.drawDetailBars(aBars, iGoodsX + 10, iY2 + iBarsTop, iThirdW - 20, (iGoodsH - iBarsTop - iBarsBottom) / 27, szGoodsSuffix, BTN_GOODS_PAGE, self.iGoodsPage, BTN_DET_CARD_ROW, aCardIds)
		self.addDetPeriodNote(iGoodsX, iY2, iThirdW, iGoodsH, not self.bGoodsAmount) # (the value in gold follows the period of the curve, the amounts the view)
		# 3. the destinations: the value unloaded there (the amount in brackets)
		iPlacesX = iX + iThirdW + iGap
		iCardTop = 40
		iCardBottom = 32
		if b1080:
			iCardTop = 32
			iCardBottom = 34
			self.iDetNavY = iY2 + iRow2H - 30
		bPlaceByTransport = (self.iDetPlaceKey is not None and dDetail.has_key("units"))
		szPlacesTitle = localText.getText("TXT_KEY_WTP_TRO_DT_PLACES", ())
		if bPlaceByTransport:
			szPlacesTitle = localText.getText("TXT_KEY_WTP_TRO_CH_BY_TRANSPORT", (self.getPlaceName(dDetail, self.iDetPlaceKey),))
		self.addChartPanel(szPlacesTitle, iPlacesX, iY2, iThirdW, iRow2H)
		if bPlaceByTransport:
			self.addChartHint(localText.getText("TXT_KEY_WTP_TRO_CH_HINT_GOLD_BACK", ()), iPlacesX, iY2, iThirdW, 330)
			aBars = []
			aUnitRows = []
			for (szUnitName, iUnit, dUnit) in self.readUnitDetails(dDetail["units"]):
				for (iKey, szName, iAmount, iValue, iIdle) in dUnit["places"]:
					if iKey == self.iDetPlaceKey and iValue > 0:
						aUnitRows.append((iValue, szUnitName, iAmount))
			aUnitRows.sort()
			aUnitRows.reverse()
			for (iValue, szUnitName, iAmount) in aUnitRows:
				aBars.append((self.cutText(szUnitName, 16) + u" (" + self.groupDigits(iAmount) + szBox + u")", iValue, [(iValue, cGreen)]))
			(self.iPlacesPage, self.iPlacesPages) = self.drawDetailBars(aBars, iPlacesX + 10, iY2 + iCardTop, iThirdW - 20, (iRow2H - iCardTop - iCardBottom) / 27, szCoin, BTN_PLACES_PAGE, self.iPlacesPage, -1, None, BTN_DET_PLACES_BACK, iY2)
		else:
			self.addChartHint(localText.getText("TXT_KEY_WTP_TRO_CH_HINT_GOLD_ROWS", ()), iPlacesX, iY2, iThirdW, 330)
			aRows = []
			for (iKey, szName, iAmount, iValue, iIdle) in dDetail["places"]:
				if iValue > 0:
					aRows.append((iValue, szName, iAmount, iKey))
			aRows.sort()
			aRows.reverse()
			aBars = []
			aPlaceIds = []
			for (iValue, szName, iAmount, iKey) in aRows:
				aBars.append((self.cutText(szName, 16) + u" (" + self.groupDigits(iAmount) + szBox + u")", iValue, [(iValue, cGreen)]))
				aPlaceIds.append(iKey)
			(self.iPlacesPage, self.iPlacesPages) = self.drawDetailBars(aBars, iPlacesX + 10, iY2 + iCardTop, iThirdW - 20, (iRow2H - iCardTop - iCardBottom) / 27, szCoin, BTN_PLACES_PAGE, self.iPlacesPage, BTN_DET_PLACES_ROW, aPlaceIds)
		self.addDetPeriodNote(iPlacesX, iY2, iThirdW, iRow2H, False) # (the notes of the period come after the panel of their card: the panel is drawn over what was made before it)
		# 4. where the transports stood still (turns)
		iIdleX = iX + 2 * (iThirdW + iGap)
		if b1080:
			iIdleX = iX # (the standing still stands left, see the card of the goods)
		bIdleByTransport = (self.iDetIdleKey is not None and dDetail.has_key("units"))
		szIdleTitle = localText.getText("TXT_KEY_WTP_TRO_DT_IDLE", ())
		if bIdleByTransport:
			szIdleTitle = localText.getText("TXT_KEY_WTP_TRO_CH_BY_TRANSPORT", (self.getPlaceName(dDetail, self.iDetIdleKey),))
		self.addChartPanel(szIdleTitle, iIdleX, iY2, iThirdW, iRow2H)
		if bIdleByTransport:
			self.addChartHint(localText.getText("TXT_KEY_WTP_TRO_CH_HINT_GOLD_BACK", ()), iIdleX, iY2, iThirdW, 330)
			aBars = []
			aUnitRows = []
			for (szUnitName, iUnit, dUnit) in self.readUnitDetails(dDetail["units"]):
				for (iKey, szName, iAmount, iValue, iIdle) in dUnit["places"]:
					if iKey == self.iDetIdleKey and iIdle > 0:
						aUnitRows.append((iIdle, szUnitName))
			aUnitRows.sort()
			aUnitRows.reverse()
			for (iIdle, szUnitName) in aUnitRows:
				aBars.append((self.cutText(szUnitName, 22), iIdle, [(iIdle, cRed)]))
			(self.iIdlePage, self.iIdlePages) = self.drawDetailBars(aBars, iIdleX + 10, iY2 + iCardTop, iThirdW - 20, (iRow2H - iCardTop - iCardBottom) / 27, u"", BTN_IDLE_PAGE, self.iIdlePage, -1, None, BTN_DET_IDLE_BACK, iY2)
		else:
			self.addChartHint(localText.getText("TXT_KEY_WTP_TRO_CH_HINT_GOLD_ROWS", ()), iIdleX, iY2, iThirdW, 330)
			aRows = []
			for (iKey, szName, iAmount, iValue, iIdle) in dDetail["places"]:
				if iIdle > 0:
					aRows.append((iIdle, szName, iKey))
			aRows.sort()
			aRows.reverse()
			aBars = []
			aIdleIds = []
			for (iIdle, szName, iKey) in aRows:
				aBars.append((self.cutText(szName, 22), iIdle, [(iIdle, cRed)]))
				aIdleIds.append(iKey)
			(self.iIdlePage, self.iIdlePages) = self.drawDetailBars(aBars, iIdleX + 10, iY2 + iCardTop, iThirdW - 20, (iRow2H - iCardTop - iCardBottom) / 27, u"", BTN_IDLE_PAGE, self.iIdlePage, BTN_DET_IDLE_ROW, aIdleIds)
		self.addDetPeriodNote(iIdleX, iY2, iThirdW, iRow2H, False)
		# 5. the table of the goods
		self.iDetNavY = -1
		self.drawDetailTable(dDetail, iX, iY3, 2 * iThirdW + iGap, iRow3H)
		# 6. the danger (and, in the total statistics, the transports of the player that were lost); not at 1080p: the card of the goods has its place
		if not b1080:
			self.drawDetailDanger(dDetail, iX + 2 * (iThirdW + iGap), iY3, iThirdW, iRow3H, bTotal)
		self.bCompactTitles = False

	# the period of a card of the details (yellow, small, at its bottom left, as in the windows of the markets, the growth and the balance). bCurve: the card follows the
	# period of the curve (the history by turn: a range, the last turns exactly); else it has the figures that the DLL counts for the view: the whole service, or the last
	# turns since the start of the block before the one of now (10 to 20 turns, whatever period the view has)
	def addDetPeriodNote(self, iX, iY, iW, iH, bCurve):
		if bCurve and self.tDetRange is not None:
			szPeriod = localText.getText("TXT_KEY_WTP_MS_CARD_RANGE", (self.tDetRange[0], self.tDetRange[1]))
		elif bCurve and CvTroLook.PERIODS[self.iDetCurveWin] == 1:
			szPeriod = localText.getText("TXT_KEY_WTP_GS_CARD_NOW", ())
		elif bCurve and CvTroLook.PERIODS[self.iDetCurveWin] > 0:
			szPeriod = localText.getText("TXT_KEY_WTP_MS_CARD_LAST", (CvTroLook.PERIODS[self.iDetCurveWin],))
		elif self.bStatsRecent:
			iStart = 0
			try:
				iStart = self.player.getTransportStatsRecentStart()
			except:
				pass
			szPeriod = localText.getText("TXT_KEY_WTP_MS_CARD_SINCE", (iStart,))
		else:
			szPeriod = localText.getText("TXT_KEY_WTP_TRO_CARD_ALL", ())
		iNoteW = iW - 20
		if self.iDetNavY >= 0:
			iNoteW = min(iNoteW, 220) # (1080p: the buttons of the pages stand at the right edge in this line; a text box over them would take their clicks)
		self.addChartText(u"<font=1>" + self.colorTag(self.getChartColor("COLOR_YELLOW", "COLOR_WHITE")) + szPeriod + u"</color></font>", iX + 10, iY + iH - 26, iNoteW, 22)

	# the name of a place of the destinations (its key as in dDetail["places"])
	def getPlaceName(self, dDetail, iKey):
		for (iPlaceKey, szName, iAmount, iValue, iIdle) in dDetail["places"]:
			if iPlaceKey == iKey:
				return szName
		return u"?"

	# the rows of the card "Value by good" in its view of one good: per transport sold (green) and unloaded in colonies (blue), in gold or in amount like the card, with the
	# period of the curve for the gold (as the card has it); the biggest first
	def getCardByTransportBars(self, dDetail, cGreen, cBlue):
		bWindow = (not self.bGoodsAmount) and (CvTroLook.PERIODS[self.iDetCurveWin] > 0 or self.tDetRange is not None)
		aList = []
		for (szName, iUnit, dUnit) in self.readUnitDetails(dDetail["units"]):
			iSold = 0
			iColony = 0
			if bWindow:
				aWindow = self.readGoodWindowSums([iUnit], CvTroLook.PERIODS[self.iDetCurveWin], self.tDetRange).get(self.iDetCardGood, None)
				if aWindow is not None:
					iSold = aWindow[0]
					iColony = aWindow[2]
			else:
				aValues = dUnit["yields"].get(self.iDetCardGood, None)
				if aValues is not None:
					if self.bGoodsAmount:
						iSold = aValues[0]
						iColony = aValues[5]
					else:
						iSold = aValues[1]
						iColony = aValues[6]
			if iSold + iColony > 0:
				aList.append((iSold + iColony, szName, iSold, iColony))
		aList.sort()
		aList.reverse()
		aBars = []
		for (iSum, szName, iSold, iColony) in aList:
			aBars.append((self.cutText(szName, 22), iSum, [(iSold, cGreen), (iColony, cBlue)]))
		return aBars

	# the details of each transport of aUnits alone: [(name, unit, details as readDetailData gives them)]; for the views of the details page by transport
	def readUnitDetails(self, aUnits):
		dNames = {}
		for iIndex in self.aVisible:
			dNames[self.Transports[iIndex]["unit"]] = self.Transports[iIndex]["name"]
		aResult = []
		for iUnit in aUnits:
			dUnit = self.readDetailData([iUnit])
			if dUnit is None:
				continue
			szName = dNames.get(iUnit, None)
			if szName is None:
				try:
					szName = self.getUnitTitle(self.player.getUnit(iUnit))
				except:
					szName = u"?"
			aResult.append((szName, iUnit, dUnit))
		return aResult

	# rows of bars: (label, figure, [(amount, color), ...]); the longest bar belongs to the largest figure
	# szSuffix: a symbol behind the figure at the right (the coin for gold)
	# iPageButton >= 0: more rows than fit are shown page by page (buttons -1 / +1 under the rows, the longest bar of all rows is the scale); returns (page, pages)
	# iRowButton >= 0: a transparent button over each shown row (iRowButton + the row of the page; aIds: what each row of aRows stands for, kept in self.dRowIds[iRowButton]);
	# iBackButton >= 0: one button over all shown rows from iBackTop (the y of the top of the card; -1: the first row) that goes back (the view of one good or place by transport)
	def drawDetailBars(self, aRows, iX, iY, iW, iMaxRows, szSuffix = u"", iPageButton = -1, iPage = 0, iRowButton = -1, aIds = None, iBackButton = -1, iBackTop = -1):
		iStartY = iY
		if iBackTop < 0:
			iBackTop = iY
		if len(aRows) == 0:
			self.addChartText(localText.getText("TXT_KEY_WTP_TRO_DT_NO_DATA", ()), iX, iY, iW, 50)
			if iBackButton >= 0:
				self.addChartButton(iX, iBackTop, iW, iY + 50 - iBackTop, iBackButton)
			return (0, 1)
		iPer = max(1, iMaxRows)
		iPages = 1
		iNavY = self.iDetNavY # (>= 0 on the details at 1080p: the buttons of the pages stand at the right edge in the line of the period, so they need no row of the bars)
		if iPageButton >= 0 and len(aRows) > iPer:
			if iNavY < 0:
				iPer = max(1, iMaxRows - 1) # (one row of space for the buttons)
			iPages = (len(aRows) + iPer - 1) / iPer
		iPage = max(0, min(iPage, iPages - 1))
		iMax = 1
		for tRow in aRows:
			iMax = max(iMax, tRow[1])
		iLabelW = iW * 45 / 100
		iNumberW = 90
		iBarH = 20
		if iRowButton >= 0 and aIds is not None:
			self.dRowIds[iRowButton] = aIds[iPage * iPer:(iPage + 1) * iPer]
		iShownRow = 0
		for tRow in aRows[iPage * iPer:(iPage + 1) * iPer]:
			self.addChartText(tRow[0], iX, iY, iLabelW, iBarH + 6)
			aFractions = []
			aColors = []
			for (iAmount, cColor) in tRow[2][:4]:
				aFractions.append(float(max(0, iAmount)) / iMax)
				aColors.append(cColor)
			cEmpty = self.getChartColor("COLOR_EMPTY", "COLOR_EMPTY")
			while len(aColors) < 4:
				aFractions.append(0.0)
				aColors.append(cEmpty)
			self.addChartBar(iX + iLabelW, iY + 2, iW - iLabelW - iNumberW, iBarH, aFractions, aColors)
			self.addChartText(self.groupDigits(tRow[1]) + szSuffix, iX + iW - iNumberW + 8, iY, iNumberW - 8, iBarH + 6, CvUtil.FONT_RIGHT_JUSTIFY) # (right-aligned: the digits and the coin or box stand below each other)
			if iRowButton >= 0 and aIds is not None:
				self.addChartButton(iX, iY, iW, iBarH + 5, iRowButton + iShownRow)
			iShownRow += 1
			iY += iBarH + 7
		if iBackButton >= 0:
			self.addChartButton(iX, iBackTop, iW, iY - iBackTop, iBackButton)
		if iPages > 1:
			screen = self.getScreen()
			iButtonY = iY
			iLabelX = iX + 46
			aButtonX = (iX, iX + 90)
			if iNavY >= 0:
				# (1080p: right-aligned, -1  1 / 4  +1)
				iButtonY = iNavY
				aButtonX = (iX + iW - 130, iX + iW - 40)
				iLabelX = iX + iW - 84
			for (iStep, szSign, iButtonX) in ((0, u"-1", aButtonX[0]), (1, u"+1", aButtonX[1])): # (not "<": the text of the game takes it for the start of a tag)
				szName = "TROChartP" + self.nextChartId()
				screen.setButtonGFC(szName, u"<font=3b>" + szSign + u"</font>", "", iButtonX, iButtonY, 40, 26, WidgetTypes.WIDGET_GENERAL, iPageButton + iStep, -1, ButtonStyles.BUTTON_STYLE_STANDARD)
				screen.show(szName)
				self.aChartWidgets.append(szName)
			self.addChartText(u"%d / %d" % (iPage + 1, iPages), iLabelX, iButtonY + 2, 44, 24)
		return (iPage, iPages)

	# the curve of the details (aBlocks: (start turn, [numbers])); the earnings can be below zero (goods bought in one block and sold in a later one)
	# iOwn: the series (if >= 0) that has a scale of its own at the right edge (0 to a round top, figures at 0, half and top); its values may be None (no value:
	# the curve is interrupted)
	# the rows of a curve of the details page for the chosen range of turns or the period of the curve
	def cutDetRows(self, aRows):
		if self.tDetRange is not None:
			return CvTroLook.cutRange(aRows, self.tDetRange)
		return CvTroLook.cutRows(aRows, self.iDetCurveWin)

	# Shift + click on the curve of the details page: the first click marks the start, the second the end of a range of turns (the same turn twice: no range); the tiles
	# that were not stepped, the curve and the value by good (gold) take the range
	def detRangeShiftClick(self):
		if self.tDetailChart is None:
			return
		(szCanvas, iX, iY, iW, iH, aBlocks) = self.tDetailChart[:6]
		iBlocks = len(aBlocks)
		if iBlocks < 1:
			return
		iBlock = max(0, min(iBlocks - 1, ((gc.getGame().getCursorClientX() - iX) * (iBlocks - 1) + iW / 2) / max(1, iW)))
		iTurn = aBlocks[iBlock][0]
		if self.iDetPick < 0:
			self.iDetPick = iTurn
			return
		iFirst = min(self.iDetPick, iTurn)
		iLast = max(self.iDetPick, iTurn)
		self.iDetPick = -1
		if iLast > iFirst:
			self.tDetRange = (iFirst, iLast)
		else:
			self.tDetRange = None
		self.aStatWindow = [0] * 6

	def drawDetailCurve(self, aBlocks, aColors, aNames, iX, iY, iW, iH, iOwn = -1):
		screen = self.getScreen()
		iMax = 1
		iMin = 0
		iOwnMax = 1
		for (iTurn, aValues) in aBlocks:
			for iSeriesIndex in range(len(aValues)):
				iValue = aValues[iSeriesIndex]
				if iValue is None:
					continue
				if iSeriesIndex == iOwn:
					iOwnMax = max(iOwnMax, iValue)
					continue
				iMax = max(iMax, iValue)
				iMin = min(iMin, iValue)
		iOwnTop = self.niceCeiling(iOwnMax)
		if iOwn >= 0:
			for (iFigure, iFigureY) in [(0, iH), (iOwnTop / 2, iH / 2), (iOwnTop, 0)]:
				self.addChartText(u"<font=1>" + self.groupDigits(iFigure) + u"</font>", iX + iW + 8, iY + iFigureY - 10, 80, 24)
		iTop = self.niceCeiling(iMax)
		iBottom = 0
		if iMin < 0:
			iBottom = -self.niceCeiling(-iMin)
		iRange = max(1, iTop - iBottom)
		# fine rows behind the curves like the rows of the tables (a table without header and selection with empty rows: its style shades every second row lightly); the canvas lies over it
		szBands = "TROChartB" + self.nextChartId()
		CvTroLook.drawBands(screen, szBands, iX, iY, iW, iH)
		self.aChartWidgets.append(szBands)
		szCanvas = "TROChartC" + self.nextChartId()
		screen.addDrawControl(szCanvas, None, iX, iY, iW, iH, WidgetTypes.WIDGET_GENERAL, -1, -1)
		self.aChartWidgets.append(szCanvas)
		cGrid = self.getChartColor("COLOR_GREY", "COLOR_WHITE")
		for iLine in range(5):
			iValue = iBottom + iRange * iLine / 4
			iLineY = iH - iH * (iValue - iBottom) / iRange
			screen.addLineGFC(szCanvas, szCanvas + "G" + str(iLine), 0, iLineY, iW, iLineY, cGrid)
			self.addChartText(u"<font=1>" + self.groupDigits(iValue) + u"</font>", iX - 88, iY + iLineY - 10, 80, 24)
		iBlocks = len(aBlocks)
		iLabels = min(iBlocks, 8)
		for iLabel in range(iLabels):
			iIndex = 0
			if iLabels > 1:
				iIndex = iLabel * (iBlocks - 1) / (iLabels - 1)
			iPX = iW * iIndex / max(1, iBlocks - 1)
			self.addChartText(u"<font=1>" + localText.getText("TXT_KEY_WTP_MS_TURN", (aBlocks[iIndex][0],)) + u"</font>", iX + iPX - 30, iY + iH + 4, 80, 24)
		iLine = 0
		# (each line three times, one pixel apart, so that it is thicker; with many points (one per turn, up to 300) only once)
		aThick = ((0, 0), (0, 1), (1, 0))
		if iBlocks > 100:
			aThick = ((0, 0),)
		# the heights of all points first: lines that meet or run side by side are shifted against each other (CvTroLook.spreadLines), so that none hides another
		aaY = []
		for iSeries in range(len(aColors)):
			aY = []
			for iIndex in range(iBlocks):
				iPointValue = aBlocks[iIndex][1][iSeries]
				if iPointValue is None:
					aY.append(None)
				elif iSeries == iOwn:
					aY.append(iH - iH * iPointValue / iOwnTop)
				else:
					aY.append(iH - iH * (iPointValue - iBottom) / iRange)
			aaY.append(aY)
		aaY = CvTroLook.spreadLines(aaY)
		for iSeries in range(len(aColors)):
			iOldX = -1
			iOldY = -1
			for iIndex in range(iBlocks):
				iPX = iW * iIndex / max(1, iBlocks - 1)
				iPY = aaY[iSeries][iIndex]
				if iPY is None:
					iOldX = -1
					continue
				if iOldX >= 0:
					for (iDX, iDY) in aThick:
						iLine += 1
						screen.addLineGFC(szCanvas, szCanvas + "L" + str(iLine), iOldX + iDX, iOldY + iDY, iPX + iDX, iPY + iDY, aColors[iSeries])
				iOldX = iPX
				iOldY = iPY
		if self.iDetPick >= 0:
			# the first click of a range: a yellow line at its turn
			for iIndex in range(iBlocks):
				if aBlocks[iIndex][0] == self.iDetPick:
					iPX = iW * iIndex / max(1, iBlocks - 1)
					cPick = self.getChartColor("COLOR_YELLOW", "COLOR_WHITE")
					screen.addLineGFC(szCanvas, szCanvas + "P1", iPX, 0, iPX, iH, cPick)
					screen.addLineGFC(szCanvas, szCanvas + "P2", iPX + 1, 0, iPX + 1, iH, cPick)
		self.tDetailChart = (szCanvas, iX, iY, iW, iH, aBlocks, aColors, aNames, -2, None)
		# a transparent button over the curve (after the canvas): the click steps the period of the curve
		szCurveButton = "TROChartK" + self.nextChartId()
		screen.setButtonGFC(szCurveButton, u"", "", iX, iY, iW, iH, WidgetTypes.WIDGET_GENERAL, BTN_DET_CURVE, -1, ButtonStyles.BUTTON_STYLE_LABEL)
		screen.show(szCurveButton)
		self.aChartWidgets.append(szCurveButton)

	# a round top of a scale: 1, 2 or 5 times a power of ten
	def niceCeiling(self, iValue):
		iStep = 1
		while iStep * 10 < iValue:
			iStep *= 10
		for iFactor in (1, 2, 5, 10):
			if iStep * iFactor >= iValue:
				return iStep * iFactor
		return iStep * 10

	# the line under the cursor in the curve of the details and the figures of that block (right in the line of the title of the card)
	def updateDetailHover(self):
		if self.tDetailChart is None:
			return
		(szCanvas, iX, iY, iW, iH, aBlocks, aColors, aNames, iOldBlock, szText) = self.tDetailChart
		iCX = gc.getGame().getCursorClientX()
		iCY = gc.getGame().getCursorClientY()
		iBlock = -1
		if iCX >= iX - 4 and iCX <= iX + iW + 4 and iCY >= iY and iCY <= iY + iH:
			iBlock = max(0, min(len(aBlocks) - 1, ((iCX - iX) * (len(aBlocks) - 1) + iW / 2) / max(1, iW)))
		if iBlock == iOldBlock:
			return
		screen = self.getScreen()
		if szText is not None:
			try:
				screen.deleteWidget(szText)
			except:
				pass
			szText = None
		cLine = self.getChartColor("COLOR_WHITE", "COLOR_WHITE")
		if iBlock < 0:
			screen.addLineGFC(szCanvas, szCanvas + "H", -1, -1, -1, -1, cLine)
		else:
			iPX = iW * iBlock / max(1, len(aBlocks) - 1)
			screen.addLineGFC(szCanvas, szCanvas + "H", iPX, 0, iPX, iH, cLine)
			(iTurn, aValues) = aBlocks[iBlock]
			szHover = localText.getText("TXT_KEY_WTP_MS_HOVER", (iTurn,))
			for i in range(len(aNames)):
				if aValues[i] is None:
					continue
				szHover += u"   " + self.colorTag(aColors[i]) + aNames[i] + u": " + self.groupDigits(aValues[i]) + u"</color>"
			szText = "TROChartHover" + self.nextChartId()
			# (right in the line of the title of the card, as in the other windows of the manager: it ends at the right edge of the curve or left of the hint of the card)
			iRight = iX + iW
			if self.iDetHoverRight >= 0:
				iRight = self.iDetHoverRight
			iBoxW = max(200, min(iW, iRight - iX + 60))
			screen.addMultilineText(szText, u"<font=2>" + szHover + u"</font>", iRight - iBoxW, iY - self.iDetHoverUp, iBoxW, 30, WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_RIGHT_JUSTIFY)
			screen.show(szText)
			self.aChartWidgets.append(szText)
		self.tDetailChart = (szCanvas, iX, iY, iW, iH, aBlocks, aColors, aNames, iBlock, szText)

	# the table of the goods: sold (amount, average price), bought (amount, average price), the profit per piece, unloaded in colonies, given in deals; above it
	# the margin on the paid goods
	def drawDetailTable(self, dDetail, iX, iY, iW, iH):
		screen = self.getScreen()
		if self.iDetTableGood >= 0 and dDetail.has_key("goodplaces"):
			# (one good by place: the card has its own title and hint, nothing of the table of the goods is drawn under it)
			self.drawDetailTableByPlace(dDetail, iX, iY, iW, iH)
			return
		iTop = 40 # (the table starts this far below the upper edge of the card, and ends 34 above its lower edge)
		b1080 = (1000 <= self.YResolution < 1400)
		if b1080:
			# (user 2026-12-19, 1080p only: no title (the first column says that these are goods), the table starts at the top; the hint of the click is at the lower right,
			# in the line of the period, and the margin stands between them)
			iTop = 10
			self.addChartPanel(None, iX, iY, iW, iH)
			self.addChartText(u"<font=1>" + self.colorTag(self.getChartColor("COLOR_YELLOW", "COLOR_WHITE")) + localText.getText("TXT_KEY_WTP_TRO_DT_HINT_TABLE", ()) + u"</color></font>", iX + iW - 410, iY + iH - 26, 400, 22, CvUtil.FONT_RIGHT_JUSTIFY)
		else:
			self.addChartPanel(localText.getText("TXT_KEY_WTP_TRO_DT_TABLE", ()), iX, iY, iW, iH)
			self.addChartText(u"<font=1>" + localText.getText("TXT_KEY_WTP_TRO_DT_HINT_TABLE", ()) + u"</font>", iX + 130, iY + 12, 400, 24)
		tMargin = self.computeMargin(dDetail)
		if tMargin is not None:
			szGold = u"%c" % gc.getSymbolID(FontSymbols.GOLD_CHAR)
			szMargin = localText.getText("TXT_KEY_WTP_TRO_DT_MARGIN", (self.groupDigits(tMargin[0]) + u"%", self.groupDigits(tMargin[1]) + szGold, self.groupDigits(tMargin[2]) + szGold))
			szMarginName = "TROChartM" + self.nextChartId()
			if b1080:
				screen.addMultilineText(szMarginName, u"<font=1>" + szMargin + u"</font>", iX + 200, iY + iH - 26, iW - 200 - 430, 22, WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_RIGHT_JUSTIFY)
			else:
				screen.addMultilineText(szMarginName, u"<font=2>" + szMargin + u"</font>", iX + 10, iY + 8, iW - 20, 28, WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_RIGHT_JUSTIFY)
			self.aChartWidgets.append(szMarginName)
		szTable = "TROChartTbl" + self.nextChartId()
		aColumns = ["GOOD", "SOLD", "SELL", "BOUGHT", "BUY", "PROFIT", "COLONY", "DEAL"]
		iTableW = iW - 20
		self.addDetPeriodNote(iX, iY, iW, iH, False) # (below the table: the period)
		self.aDetTableRows = []
		iGoodW = 200
		iOtherW = (iTableW - iGoodW - 20) / (len(aColumns) - 1)
		aWidths = [iOtherW] * len(aColumns)
		aWidths[0] = iGoodW
		aTexts = []
		aMarks = []
		aOpens = []
		for i in range(len(aColumns)):
			aTexts.append(localText.getText("TXT_KEY_WTP_TRO_DT_COL_" + aColumns[i], ()))
			if i == self.iDetSortCol:
				# the column that the table is sorted by: highlighted, with the direction (v: biggest first, ^: smallest first)
				if self.bDetSortDesc:
					aMarks.append(u" v")
				else:
					aMarks.append(u" ^")
				aOpens.append(self.colorTag(self.getChartColor("COLOR_HIGHLIGHT_TEXT", "COLOR_YELLOW")))
			else:
				aMarks.append(u"")
				aOpens.append(u"")
		# (a heading that does not fit its column gets two lines: the first lines in a band of their own above the table, see CvTroLook.addHeadedTable)
		szBand = "TROChartHd" + self.nextChartId()
		iBand = CvTroLook.addHeadedTable(screen, szTable, szBand, aTexts, aWidths, aMarks, aOpens, iX + 10, iY + iTop, iTableW, iH - iTop - 34)
		self.aChartWidgets.append(szBand)
		self.aChartWidgets.append(szTable)
		iColX = iX + 10
		for i in range(len(aColumns)):
			# a transparent button over the header: the click sorts the table (the header of the game reports no clicks)
			szSortButton = "TROChartS" + self.nextChartId()
			screen.setButtonGFC(szSortButton, u"", "", iColX, iY + iTop, aWidths[i], iBand + CvTroLook.HEAD_H, WidgetTypes.WIDGET_GENERAL, BTN_DET_SORT + i, -1, ButtonStyles.BUTTON_STYLE_LABEL)
			self.aChartWidgets.append(szSortButton)
			iColX += aWidths[i]
		dYields = dDetail["yields"]
		aRows = []
		for iYield in dYields.keys():
			aValues = dYields[iYield]
			if self.iDetSortCol < 0:
				aKey = aValues[1] + aValues[6]
			elif self.iDetSortCol == 0:
				aKey = gc.getYieldInfo(iYield).getDescription()
			elif self.iDetSortCol == 1:
				aKey = aValues[0]
			elif self.iDetSortCol == 2:
				# (the average price of a sale, in tenths)
				aKey = 0
				if aValues[0] > 0:
					aKey = (10 * aValues[1] + aValues[0] / 2) / aValues[0]
			elif self.iDetSortCol == 3:
				aKey = aValues[3]
			elif self.iDetSortCol == 4:
				aKey = 0
				if aValues[3] > 0:
					aKey = (10 * aValues[4] + aValues[3] / 2) / aValues[3]
			elif self.iDetSortCol == 5:
				# the profit per piece (only with sales and purchases; the others are the last ones, as with an empty cell)
				aKey = -1000000
				if aValues[0] > 0 and aValues[3] > 0:
					aKey = (10 * aValues[1] + aValues[0] / 2) / aValues[0] - (10 * aValues[4] + aValues[3] / 2) / aValues[3]
			elif self.iDetSortCol == 6:
				aKey = aValues[5]
			else:
				aKey = aValues[7]
			# (ties: by the value, so the order stays the same from click to click)
			aRows.append((aKey, aValues[1] + aValues[6], aValues[0] + aValues[5] + aValues[7], iYield))
		aRows.sort()
		if self.bDetSortDesc:
			aRows.reverse()
		aRows = [(a[1], a[2], a[3]) for a in aRows]
		cGreen = self.getChartColor("COLOR_POSITIVE_TEXT", "COLOR_CITY_BLUE")
		cRed = self.getChartColor("COLOR_NEGATIVE_TEXT", "COLOR_EMPTY")
		for (iValue, iAmount, iYield) in aRows:
			aValues = dYields[iYield]
			kYield = gc.getYieldInfo(iYield)
			iRow = screen.appendTableRow(szTable)
			self.aDetTableRows.append(iYield)
			screen.setTableText(szTable, 0, iRow, u"<font=2>%c %s</font>" % (kYield.getChar(), kYield.getDescription()), "", WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_LEFT_JUSTIFY)
			aCells = self.getDetailCells(aValues, cGreen, cRed)
			for i in range(len(aCells)):
				screen.setTableText(szTable, 1 + i, iRow, u"<font=2>" + aCells[i] + u"</font>", "", WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_RIGHT_JUSTIFY)
		screen.show(szTable)

	# the seven figure cells of a row of the table of the goods (sold, average sale, bought, average purchase, profit per piece, to colonies, in deals) from the figures of a good
	# (aValues as in the "yields" of the details)
	def getDetailCells(self, aValues, cGreen, cRed):
		szSell = u""
		szBuy = u""
		szProfit = u""
		if aValues[0] > 0:
			szSell = self.price10(aValues[1], aValues[0])
		if aValues[3] > 0:
			szBuy = self.price10(aValues[4], aValues[3])
		if aValues[0] > 0 and aValues[3] > 0:
			# (the profit per piece in tenths of gold)
			iProfit10 = (10 * aValues[1] + aValues[0] / 2) / aValues[0] - (10 * aValues[4] + aValues[3] / 2) / aValues[3]
			cColor = cGreen
			szSign = u"+"
			if iProfit10 < 0:
				cColor = cRed
				szSign = u"-"
			szProfit = self.colorTag(cColor) + szSign + u"%d,%d" % (abs(iProfit10) / 10, abs(iProfit10) % 10) + u"</color>"
		return [self.groupDigitsOrEmpty(aValues[0]), szSell, self.groupDigitsOrEmpty(aValues[3]), szBuy, szProfit, self.groupDigitsOrEmpty(aValues[5]), self.groupDigitsOrEmpty(aValues[7])]

	# the table of the goods in its view of one good: a row per place that received it (colonies and ports, from the goods per place that the DLL records), the most value
	# first: the amount unloaded there, its value (sold: the gold received, in a colony: the price of Europe, a deal: none) and the average price. A click on a row (or on the
	# title, Shift + click, a double click) goes back to the goods
	def drawDetailTableByPlace(self, dDetail, iX, iY, iW, iH):
		screen = self.getScreen()
		iYield = self.iDetTableGood
		self.addChartPanel(localText.getText("TXT_KEY_WTP_TRO_DT_BY_PLACE", (gc.getYieldInfo(iYield).getDescription(),)), iX, iY, iW, iH)
		self.addChartHint(localText.getText("TXT_KEY_WTP_TRO_DT_HINT_TABLE_BACK", ()), iX, iY, iW, 420)
		szBack = "TROChartG" + self.nextChartId()
		screen.setButtonGFC(szBack, u"", "", iX, iY, iW, 34, WidgetTypes.WIDGET_GENERAL, BTN_DET_TABLE_BACK, -1, ButtonStyles.BUTTON_STYLE_LABEL)
		screen.show(szBack)
		self.aChartWidgets.append(szBack)
		szTable = "TROChartTbl" + self.nextChartId()
		aColumns = ["PLACE", "AMOUNT", "VALUE", "AVG"]
		iTableW = iW - 20
		self.addDetPeriodNote(iX, iY, iW, iH, False) # (below the table: the period)
		self.aDetTableRows = []
		iFirstW = 300
		iOtherW = (iTableW - iFirstW - 20) / (len(aColumns) - 1)
		aWidths = [iOtherW] * len(aColumns)
		aWidths[0] = iFirstW
		aTexts = []
		for i in range(len(aColumns)):
			aTexts.append(localText.getText("TXT_KEY_WTP_TRO_DT_COL_" + aColumns[i], ()))
		szBand = "TROChartHd" + self.nextChartId()
		CvTroLook.addHeadedTable(screen, szTable, szBand, aTexts, aWidths, [u""] * len(aColumns), [u""] * len(aColumns), iX + 10, iY + 40, iTableW, iH - 74)
		self.aChartWidgets.append(szBand)
		self.aChartWidgets.append(szTable)
		aList = []
		for (iGood, iPlace, iAmount, iValue) in dDetail["goodplaces"]:
			if iGood == iYield:
				aList.append((iValue, iAmount, self.getPlaceName(dDetail, iPlace), iPlace))
		aList.sort()
		aList.reverse()
		for (iValue, iAmount, szPlace, iPlace) in aList:
			iRow = screen.appendTableRow(szTable)
			self.aDetTableRows.append(iPlace)
			screen.setTableText(szTable, 0, iRow, u"<font=2>" + szPlace + u"</font>", "", WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_LEFT_JUSTIFY)
			szAvg = u""
			if iAmount > 0 and iValue > 0:
				szAvg = self.price10(iValue, iAmount)
			aCells = [self.groupDigitsOrEmpty(iAmount), self.groupDigitsOrEmpty(iValue), szAvg]
			for i in range(len(aCells)):
				screen.setTableText(szTable, 1 + i, iRow, u"<font=2>" + aCells[i] + u"</font>", "", WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_RIGHT_JUSTIFY)
		screen.show(szTable)

	# an average price with one decimal: gold / amount
	def price10(self, iGold, iAmount):
		iPrice10 = (10 * iGold + iAmount / 2) / iAmount
		return u"%d,%d" % (iPrice10 / 10, iPrice10 % 10)

	def groupDigitsOrEmpty(self, iNumber):
		if iNumber == 0:
			return u""
		return self.groupDigits(iNumber)

	# the danger: turns with an enemy near, stops of the automation, attacks; in the total statistics also the transports of the player that were lost
	def drawDetailDanger(self, dDetail, iX, iY, iW, iH, bTotal):
		self.addChartPanel(localText.getText("TXT_KEY_WTP_TRO_DT_DANGER", ()), iX, iY, iW, iH)
		aDanger = dDetail["danger"]
		iTurns = max(1, aDanger[3])
		aLines = [localText.getText("TXT_KEY_WTP_TRO_DT_DANGER_TURNS", (aDanger[0], 100 * aDanger[0] / iTurns)),
			localText.getText("TXT_KEY_WTP_TRO_DT_DANGER_STOPS", (aDanger[1],)),
			localText.getText("TXT_KEY_WTP_TRO_DT_DANGER_ATTACKED", (aDanger[2],))]
		if bTotal:
			aLoss = [0, 0, 0, 0, 0, 0]
			try:
				aLoss = self.player.getTransportLossData(self.bStatsRecent)
			except:
				pass
			aLines.append(u"")
			aLines.append(localText.getText("TXT_KEY_WTP_TRO_DT_LOST_TITLE", ()))
			aLines.append(localText.getText("TXT_KEY_WTP_TRO_DT_LOST_SEA", (aLoss[0], self.groupDigits(aLoss[1]), self.groupDigits(aLoss[2]))))
			aLines.append(localText.getText("TXT_KEY_WTP_TRO_DT_LOST_LAND", (aLoss[3], self.groupDigits(aLoss[4]), self.groupDigits(aLoss[5]))))
		self.addChartText(u"\n".join(aLines), iX + 10, iY + 40, iW - 20, iH - 74)
		self.addDetPeriodNote(iX, iY, iW, iH, False)

	def fillRow(self, szTable, iRow, tRoute, bAssigned):
		screen = self.getScreen()
		iRoute = tRoute[4]
		if bAssigned:
			szColor = u"<color=120,255,120>"
			szCheck = u"%c" % CyGame().getSymbolID(FontSymbols.CHECKBOX_SELECTED_CHAR)
		else:
			szCheck = u"%c" % CyGame().getSymbolID(FontSymbols.CHECKBOX_CHAR)
			szColor = u"<color=255,255,255>"
			if tRoute[8]:
				szColor = u"<color=170,170,170>"
			if tRoute[6]:
				szColor = u"<color=120,200,255>"
			elif tRoute[7]:
				szColor = u"<color=255,200,50>"
		screen.setTableText(szTable, 0, iRow, u"%d" % iRoute, "", WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_CENTER_JUSTIFY)
		screen.setTableText(szTable, 1, iRow, szCheck, "", WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_CENTER_JUSTIFY)
		screen.setTableText(szTable, 2, iRow, u"<font=3>%c</font>" % gc.getYieldInfo(tRoute[2]).getChar(), "", WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_CENTER_JUSTIFY)
		screen.setTableText(szTable, 3, iRow, szColor + tRoute[1] + u"</color>", "", WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_LEFT_JUSTIFY)
		screen.setTableText(szTable, 4, iRow, szColor + tRoute[3] + u"</color>", "", WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_LEFT_JUSTIFY)
		screen.setTableText(szTable, 5, iRow, szColor + (u"%d" % tRoute[5]) + u"</color>", "", WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_CENTER_JUSTIFY)

	# a click on a row of the table of a slot: the route of this transport is switched
	def toggleRoute(self, iSlot, iRow):
		iIndex = self.iFirst + iSlot
		if iIndex < 0 or iIndex >= len(self.aVisible):
			return
		screen = self.getScreen()
		szTable = self.getTableName(iSlot)
		iRoute = -1
		try:
			iRoute = int(screen.getTableText(szTable, 0, iRow))
		except:
			aShown = self.aShownRoutes.get(iSlot, [])
			if iRow >= 0 and iRow < len(aShown):
				iRoute = aShown[iRow][4]
		dTransport = self.Transports[self.aVisible[iIndex]]
		if not dTransport["assigned"].has_key(iRoute):
			return
		dTransport["assigned"][iRoute] = not dTransport["assigned"][iRoute]
		dTransport["manualSet"] = False
		for tRoute in dTransport["routes"]:
			if tRoute[4] == iRoute:
				self.fillRow(szTable, iRow, tRoute, dTransport["assigned"][iRoute])
				break
		iX = self.aColumnX[iSlot]
		self.drawInfo(iSlot, dTransport, iX)

	def handleInput(self, inputClass):
		iCode = inputClass.getNotifyCode()
		if inputClass.getNotifyCode() == NotifyCode.NOTIFY_CHARACTER:
			self.iKeyLog += 1
			if inputClass.getID() != 0:
				# Esc: the game does not close the screen itself (setCloseOnEscape(False))
				if inputClass.getData() == int(InputTypes.KB_ESCAPE):
					self.exitPressed()
					return 1
				try:
					self.handleKey(inputClass.getData())
				except:
					pass
			return 0
		if inputClass.getNotifyCode() == NotifyCode.NOTIFY_LISTBOX_ITEM_SELECTED:
			szName = inputClass.getFunctionName()
			if szName == "TROType" or szName == "TRODomain":
				screen = self.getScreen()
				iValue = screen.getPullDownData(szName, screen.getSelectedPullDownID(szName))
				if szName == "TROType":
					self.iTypeFilter = iValue
					# (user 2026-12-22) a change of the group with the statistics window open: the page chosen as the default with the checkbox (2 details, 3 table) comes first
					# there too, not only when the window is opened (the table is no page of the group "other automations", it always has its table)
					if self.szPopup == "total" and iValue != 4:
						iDefaultPage = CvTroLook.loadDefaultPage()
						if iDefaultPage != 0:
							self.bStatsDetails = (iDefaultPage == 2)
							self.bStatsTable = (iDefaultPage == 3)
							# the step of the button on the left that was saved with it (when this group has it)
							iDefaultMode = CvTroLook.loadDefaultMode()
							if self.isTotalModeUsed(TOTAL_MODES[iDefaultMode]):
								self.iTotalShown = iDefaultMode
				else:
					self.iDomainFilter = iValue
				self.refresh()
				self.openOtherTable()
			elif szName == "TROPopupTable" and self.szPopup == "total" and (self.iTypeFilter == 4 or self.bStatsTable):
				# a click on a row of the table of the group "other automations": the unit (yellow X) and its destination (red X) on the minimap
				iRow = inputClass.getMouseY()
				if iRow >= 0 and iRow < len(self.aOtherRows):
					for iOld in range(len(self.aOtherRows)):
						if self.aOtherRows[iOld][0] == self.iSelectedUnit:
							self.paintOtherRow(iOld, False)
					self.paintOtherRow(iRow, True)
					fNow = time.clock()
					if self.aOtherRows[iRow][0] == self.iLastClickUnit and fNow - self.fLastClick < 0.6:
						# a double click on the row: to the unit, as with the double click on its icon
						self.iLastClickUnit = -1
						self.showUnitOnMap(self.aOtherRows[iRow][0])
						return 0
					self.iLastClickUnit = self.aOtherRows[iRow][0]
					self.fLastClick = fNow
					self.iSelectedUnit = self.aOtherRows[iRow][0]
					self.tSelDest = self.aOtherRows[iRow][1]
					self.tSelMarked = True
					self.bSelFromRow = True
					self.showRowUnit(self.iSelectedUnit)
					self.refreshMinimap()
			elif szName[:11] == "TROChartTbl":
				# a click on a row of the table of the goods of the details (the game cuts the digits off the end of the name; the row is reported in the mouse Y): the curve of that good, with the last 20 turns first
				# Shift + click, right click (the game reports no right click of a table) or a double click (two clicks on the same row within half a second): that good by place
				# (the places that received it); in that view a click on a row goes back to the goods
				iRow = inputClass.getMouseY()
				bShift = (inputClass.getFlags() & MouseFlags.MOUSE_RBUTTONUP) or CyInterface().shiftKey()
				fNow = time.clock() # (not time.time(): it does not advance between the frames of the game)
				if iRow >= 0 and iRow < len(self.aDetTableRows):
					iRowId = self.aDetTableRows[iRow]
					bDouble = (iRowId == self.tDetLastClick[0] and fNow - self.tDetLastClick[1] < 0.5)
					if self.iDetTableGood >= 0:
						# (the view by place: a click on a row goes back to the goods)
						self.iDetTableGood = -1
						self.tDetLastClick = (None, 0.0)
						self.reopenStats()
						return 0
					if bShift or bDouble:
						self.tDetLastClick = (None, 0.0)
						self.iDetTableGood = iRowId
						self.reopenStats()
						return 0
					self.tDetLastClick = (iRowId, fNow)
					self.iDetGood = iRowId
					if self.tDetRange is None and self.iDetCurveWin == 0:
						self.setStatsPeriod(1) # (the chosen period stays; the whole service becomes the last 20 turns: the view and the tiles follow)
					self.reopenStats()
			elif szName[:8] == "TROTable" and len(szName) == 9:
				try:
					self.toggleRoute(ord(szName[8]) - 65, inputClass.getMouseY())
				except:
					pass
		elif inputClass.getNotifyCode() == NotifyCode.NOTIFY_CLICKED:
			if inputClass.getButtonType() == WidgetTypes.WIDGET_GENERAL:
				iData = inputClass.getData1()
				iOld = self.iFirst
				if iData == BTN_PREV:
					self.iFirst -= 1
				elif iData == BTN_NEXT:
					self.iFirst += 1
				elif iData == BTN_PREV_PAGE:
					self.iFirst -= self.iNumVisible
				elif iData == BTN_NEXT_PAGE:
					self.iFirst += self.iNumVisible
				elif iData == BTN_CLEAR_SEARCH:
					self.szQuery = u""
					self.bSearchSelected = False
					self.refresh()
					return 0
				elif iData == BTN_POPUP_CLOSE:
					self.closePopup()
					return 0
				elif iData == BTN_EXIT:
					self.exitPressed()
					return 0
				elif iData >= BTN_MANUAL_UNDO and iData < BTN_MANUAL_UNDO + 100:
					self.restoreOne(iData - BTN_MANUAL_UNDO)
					return 0
				elif iData == BTN_STOP_ALL:
					self.stopAll()
					return 0
				elif iData == BTN_TOTAL:
					self.showTotal()
					return 0
				elif iData == BTN_MARKETS:
					self.openMarkets()
					return 0
				elif iData == BTN_EXPORT:
					self.exportXlsx()
					return 0
				elif iData == BTN_GROWTH:
					self.openMarkets(True)
					return 0
				elif iData == BTN_BALANCE:
					self.openMarkets(False, True)
					return 0
				elif iData == BTN_STATS_PAGE:
					if self.szPopup == "total":
						# overview -> details -> table of the units -> overview
						if self.bStatsTable:
							self.bStatsTable = False
						elif self.bStatsDetails:
							self.bStatsDetails = False
							self.bStatsTable = True
						else:
							self.bStatsDetails = True
					else:
						self.bStatsDetails = not self.bStatsDetails
					self.reopenStats()
					return 0
				elif iData == BTN_DEFAULT_PAGE:
					# the shown page is the default page of the manager (when opened by hand); a second click takes it back (normal opening)
					# (user 2026-12-22) with the step of the button on the left (shown, all of the group, all types): it is part of the default
					iNumber = self.getStatsPageNumber()
					if CvTroLook.loadDefaultPage() == iNumber and CvTroLook.loadDefaultMode() == self.iTotalShown:
						CvTroLook.saveDefaultPage(0)
					else:
						CvTroLook.saveDefaultPage(iNumber, self.iTotalShown)
					self.reopenStats()
					return 0
				elif iData == BTN_STATS_VIEW:
					# a click steps the period like in the window of the markets (right click: the whole service); the curve and the tiles take it too
					self.setStatsPeriod(CvTroLook.nextPeriod(self.iDetCurveWin, inputClass.getFlags() & MouseFlags.MOUSE_RBUTTONUP))
					self.reopenStats()
					return 0
				elif iData == BTN_GOODS:
					self.bGoodsAmount = not self.bGoodsAmount
					self.iGoodsPage = 0
					self.reopenStats()
					return 0
				elif iData == BTN_PLACES_PAGE or iData == BTN_PLACES_PAGE + 1:
					self.iPlacesPage = (self.iPlacesPage + 2 * (iData - BTN_PLACES_PAGE) - 1) % self.iPlacesPages
					self.reopenStats()
					return 0
				elif iData == BTN_IDLE_PAGE or iData == BTN_IDLE_PAGE + 1:
					self.iIdlePage = (self.iIdlePage + 2 * (iData - BTN_IDLE_PAGE) - 1) % self.iIdlePages
					self.reopenStats()
					return 0
				elif iData == BTN_GOODS_PAGE or iData == BTN_GOODS_PAGE + 1:
					self.iGoodsPage = (self.iGoodsPage + 2 * (iData - BTN_GOODS_PAGE) - 1) % self.iGoodsPages
					self.reopenStats()
					return 0
				elif iData == BTN_RANK_GOLD_PAGE or iData == BTN_RANK_GOLD_PAGE + 1:
					self.iRankGoldPage = (self.iRankGoldPage + 2 * (iData - BTN_RANK_GOLD_PAGE) - 1) % self.iRankGoldPages
					self.reopenStats()
					return 0
				elif iData == BTN_RANK_RUNS_PAGE or iData == BTN_RANK_RUNS_PAGE + 1:
					self.iRankRunsPage = (self.iRankRunsPage + 2 * (iData - BTN_RANK_RUNS_PAGE) - 1) % self.iRankRunsPages
					self.reopenStats()
					return 0
				elif iData >= BTN_GOLD_ROW and iData < BTN_GOLD_ROW + len(GOLD_FIGURES):
					self.iGoldDetail = iData - BTN_GOLD_ROW
					self.iGoldPage = 0
					self.reopenStats()
					return 0
				elif iData == BTN_GOLD_BACK:
					self.iGoldDetail = -1
					self.iGoldPage = 0
					self.reopenStats()
					return 0
				elif iData == BTN_GOLD_PAGE or iData == BTN_GOLD_PAGE + 1:
					self.iGoldPage = (self.iGoldPage + 2 * (iData - BTN_GOLD_PAGE) - 1) % self.iGoldPages
					self.reopenStats()
					return 0
				elif iData == BTN_RANK_GOLD:
					self.bRankAmount = not self.bRankAmount
					self.iRankGoldPage = 0
					self.reopenStats()
					return 0
				elif iData == BTN_RANK_RUNS:
					self.iRankRuns = (self.iRankRuns + 1) % 4
					self.iRankRunsPage = 0
					self.reopenStats()
					return 0
				elif iData >= BTN_STAT_TILE and iData < BTN_STAT_TILE + 6:
					# a tile of the statistics window: the click steps the time window, the right click goes back to the view as it is chosen
					iTile = iData - BTN_STAT_TILE
					if inputClass.getFlags() & MouseFlags.MOUSE_RBUTTONUP:
						self.aStatWindow[iTile] = 0
					else:
						self.aStatWindow[iTile] = (self.aStatWindow[iTile] + 1) % len(STAT_WINDOWS)
					self.reopenStats()
					return 0
				elif iData == BTN_DET_GOOD_BACK:
					self.iDetGood = -1
					self.reopenStats()
					return 0
				elif iData == BTN_DET_TABLE_BACK:
					self.iDetTableGood = -1
					self.reopenStats()
					return 0
				elif iData == BTN_DET_CARD_BACK:
					self.iDetCardGood = -1
					self.iGoodsPage = 0
					self.reopenStats()
					return 0
				elif iData == BTN_DET_PLACES_BACK:
					self.iDetPlaceKey = None
					self.iPlacesPage = 0
					self.reopenStats()
					return 0
				elif iData == BTN_DET_IDLE_BACK:
					self.iDetIdleKey = None
					self.iIdlePage = 0
					self.reopenStats()
					return 0
				elif iData >= BTN_DET_CARD_ROW and iData < BTN_DET_CARD_ROW + 40:
					aIds = self.dRowIds.get(BTN_DET_CARD_ROW, [])
					if iData - BTN_DET_CARD_ROW < len(aIds):
						self.iDetCardGood = aIds[iData - BTN_DET_CARD_ROW]
						self.iGoodsPage = 0
						self.reopenStats()
					return 0
				elif iData >= BTN_DET_PLACES_ROW and iData < BTN_DET_PLACES_ROW + 40:
					aIds = self.dRowIds.get(BTN_DET_PLACES_ROW, [])
					if iData - BTN_DET_PLACES_ROW < len(aIds):
						self.iDetPlaceKey = aIds[iData - BTN_DET_PLACES_ROW]
						self.iPlacesPage = 0
						self.reopenStats()
					return 0
				elif iData >= BTN_DET_IDLE_ROW and iData < BTN_DET_IDLE_ROW + 40:
					aIds = self.dRowIds.get(BTN_DET_IDLE_ROW, [])
					if iData - BTN_DET_IDLE_ROW < len(aIds):
						self.iDetIdleKey = aIds[iData - BTN_DET_IDLE_ROW]
						self.iIdlePage = 0
						self.reopenStats()
					return 0
				elif iData == BTN_DET_CURVE and CyInterface().shiftKey():
					# Shift + click: the start, then the end of a range of turns
					self.detRangeShiftClick()
					self.reopenStats()
					return 0
				elif iData == BTN_DET_CURVE:
					# a click on the curve steps the period like the button of the view below (right click: the whole service): the view and all tiles take it (STAT_WINDOWS are the periods
					# of the curve); the tiles can be stepped one by one afterwards
					self.setStatsPeriod(CvTroLook.nextPeriod(self.iDetCurveWin, inputClass.getFlags() & MouseFlags.MOUSE_RBUTTONUP))
					self.reopenStats()
					return 0
				elif iData >= BTN_OTHER_SORT and iData < BTN_OTHER_SORT + 10:
					# a header of the table of the group "other automations": the same column turns the direction, another one starts with the smallest first
					iCol = iData - BTN_OTHER_SORT
					self.szOtherTopAuto = None
					if iCol == self.iOtherSortCol:
						self.bOtherSortDesc = not self.bOtherSortDesc
					else:
						self.iOtherSortCol = iCol
						self.bOtherSortDesc = False
					self.applyFilters() # (the columns of the units follow the table)
					self.iFirst = 0
					self.drawColumns() # (the statistics window is made again with it)
					return 0
				elif iData >= BTN_DET_SORT and iData < BTN_DET_SORT + 20:
					# a header of the table of the goods: the same column turns the direction, another one starts with the biggest first (the names with A first)
					iCol = iData - BTN_DET_SORT
					if inputClass.getFlags() & MouseFlags.MOUSE_RBUTTONUP:
						# right click: back to the standard sorting (by the value)
						self.iDetSortCol = -1
						self.bDetSortDesc = True
					elif iCol == self.iDetSortCol:
						self.bDetSortDesc = not self.bDetSortDesc
					else:
						self.iDetSortCol = iCol
						self.bDetSortDesc = (iCol != 0)
					self.reopenStats()
					return 0
				elif iData >= BTN_STATS and iData < BTN_STATS + 100:
					self.showStats(iData - BTN_STATS, False)
					return 0
				elif iData >= BTN_LOG and iData < BTN_LOG + 100:
					self.showStats(iData - BTN_LOG, True)
					return 0
				elif iData >= BTN_MANUAL and iData < BTN_MANUAL + 100:
					self.setManual(iData - BTN_MANUAL)
					return 0
				elif iData >= BTN_SELECT_ALL and iData < BTN_SELECT_ALL + 100:
					self.selectAll(iData - BTN_SELECT_ALL)
					return 0
				elif iData == BTN_DANGER_ALL_SEA or iData == BTN_DANGER_ALL_LAND:
					self.setDangerAll(iData == BTN_DANGER_ALL_LAND)
					return 0
				elif iData >= BTN_DANGER and iData < BTN_DANGER + 100:
					self.toggleDanger(iData - BTN_DANGER)
					return 0
				elif iData >= BTN_UNIT and iData < BTN_UNIT + 100:
					if inputClass.getFlags() & MouseFlags.MOUSE_RBUTTONUP:
						self.clearMarks(iData - BTN_UNIT)
					else:
						self.unitClicked(iData - BTN_UNIT, inputClass.isShiftKeyDown())
					return 0
				elif iData >= BTN_RENAME and iData < BTN_RENAME + 100:
					self.renameTransport(iData - BTN_RENAME)
					return 0
				elif iData == BTN_SEARCH:
					self.bSearchSelected = True
					self.drawSearchText()
					return 0
				else:
					return 0
				self.iFirst = max(0, min(self.iFirst, max(0, len(self.aVisible) - self.iNumVisible)))
				if self.iFirst != iOld:
					self.drawColumns()
		return 0

	# a key of the search field
	def handleKey(self, iKey):
		bChanged = False
		if self.dKeys.has_key(iKey):
			if self.bSearchSelected:
				self.szQuery = u""
			self.szQuery = self.szQuery + unicode(self.dKeys[iKey])
			bChanged = True
		elif iKey == self.iKeyBack:
			if self.bSearchSelected:
				self.szQuery = u""
			else:
				self.szQuery = self.szQuery[:-1]
			bChanged = True
		elif iKey in self.aKeyAccept:
			if not self.bSearchSelected:
				# (Tab goes through the alternatives, Enter and the right arrow only take the completion)
				szNew = self.oSearch.accept(self.szQuery, iKey == self.getKeyId("KB_TAB"))
				if szNew is not None:
					self.szQuery = szNew
					bChanged = True
		if bChanged:
			self.bSearchSelected = False
			self.refresh()

	def refresh(self):
		self.findSuggestion()
		self.drawSearchText()
		self.applyFilters()
		self.iFirst = 0
		self.drawStopButton()
		self.drawColumns() # (the window of the total statistics stays open and is made again for the new list)
		self.refreshMinimap()

	# back to manual: the automation is switched off (that also takes the trade routes away)
	def setManual(self, iSlot):
		iIndex = self.iFirst + iSlot
		if iIndex < 0 or iIndex >= len(self.aVisible):
			return
		self.stopTransport(self.Transports[self.aVisible[iIndex]])
		self.drawColumns()

	# the automation of a transport is switched off (that also takes the trade routes away); it stays in the list (and in its filter) while this screen is open
	def stopTransport(self, dTransport):
		CyMessageControl().sendDoCommand(dTransport["unit"], CommandTypes.COMMAND_AUTOMATE, -1, -1, False)
		if dTransport.get("other", False):
			# (a unit of the group "other automations" may only be on its way by a GoTo: its queued orders end too)
			CyMessageControl().sendDoCommand(dTransport["unit"], CommandTypes.COMMAND_CANCEL_ALL, -1, -1, False)
		# what is needed to put it back (see restoreTransport)
		dTransport["stopUndo"] = {"autoType": dTransport.get("autoType", -1), "assigned": dict(dTransport["assigned"])}
		dTransport["frozenAuto"] = dTransport["auto"]
		dTransport["frozenAssigned"] = self.getAssignedCount(dTransport)
		dTransport["manualSet"] = True
		dTransport["selectUndo"] = None
		dTransport["auto"] = False
		for iRoute in dTransport["assigned"].keys():
			dTransport["assigned"][iRoute] = False
			dTransport["original"][iRoute] = False

	# a transport that was set to manual here gets its automation and its trade routes back (only while this screen is open: it remembers the automation it
	# had when the screen was read)
	def restoreTransport(self, dTransport):
		dUndo = dTransport.get("stopUndo", None)
		if dUndo is None:
			return
		dTransport["stopUndo"] = None
		iType = dUndo["autoType"]
		if iType == int(AutomateTypes.NO_AUTOMATE) or iType < 0:
			return # (a native trade ship that was on a voyage had no automation left: nothing to put back)
		CyMessageControl().sendDoCommand(dTransport["unit"], CommandTypes.COMMAND_AUTOMATE, iType, -1, False)
		for iRoute in dUndo["assigned"].keys():
			if dUndo["assigned"][iRoute] and self.player.getTradeRoute(iRoute).getID() == iRoute: # (a route that was deleted meanwhile stays away)
				CyMessageControl().sendDoCommand(dTransport["unit"], CommandTypes.COMMAND_ASSIGN_TRADE_ROUTE, iRoute, True, False)
				dTransport["assigned"][iRoute] = True
				dTransport["original"][iRoute] = True
		dTransport["auto"] = dTransport["frozenAuto"]
		dTransport["manualSet"] = False

	def restoreOne(self, iSlot):
		iIndex = self.iFirst + iSlot
		if iIndex < 0 or iIndex >= len(self.aVisible):
			return
		self.restoreTransport(self.Transports[self.aVisible[iIndex]])
		self.drawColumns()

	# all transports that are shown (filters and search count) go back to manual with one click (a second click puts them back, as long as this screen is open). A ship on its way to or from a far harbor (Europe, Africa,
	# Port Royal) gets the order too: the DLL takes its automation away at once, so it stops when it arrives; the note says how many ships are on their way
	def stopAll(self):
		if len(self.aStopped) > 0:
			# second click: the transports that this button stopped get their automation back
			for dTransport in self.aStopped:
				self.restoreTransport(dTransport)
			self.aStopped = []
			try:
				self.getScreen().deleteWidget("TROStopNote")
			except:
				pass
			self.drawStopButton()
			self.drawColumns()
			return
		iStopped = 0
		iOnVoyage = 0
		aVoyage = []
		for szName in ("UNIT_TRAVEL_STATE_TO_EUROPE", "UNIT_TRAVEL_STATE_FROM_EUROPE", "UNIT_TRAVEL_STATE_TO_AFRICA", "UNIT_TRAVEL_STATE_FROM_AFRICA", "UNIT_TRAVEL_STATE_TO_PORT_ROYAL", "UNIT_TRAVEL_STATE_FROM_PORT_ROYAL"):
			aVoyage.append(int(getattr(UnitTravelStates, szName, -99)))
		for iIndex in self.aVisible:
			dTransport = self.Transports[iIndex]
			if dTransport.get("manualSet", False):
				continue
			if not dTransport["auto"] and self.getAssignedCount(dTransport) == 0:
				continue
			pUnit = self.player.getUnit(dTransport["unit"])
			if pUnit != None and not pUnit.isNone():
				try:
					if int(pUnit.getUnitTravelState()) in aVoyage:
						iOnVoyage += 1
				except:
					pass
			self.stopTransport(dTransport)
			self.aStopped.append(dTransport)
			iStopped += 1
		szNote = localText.getText("TXT_KEY_WTP_TRO_STOP_DONE", (iStopped, iOnVoyage))
		self.getScreen().addMultilineText("TROStopNote", u"<font=2><color=255,60,60>" + szNote + u"</color></font>", self.LEFT_X, self.iStopNoteY, self.LEFT_W, 48, WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_LEFT_JUSTIFY)
		self.getScreen().show("TROStopNote")
		self.drawStopButton()
		self.drawColumns()

	# all routes that are listed in the column are assigned to the transport; a second click puts the routes back to what they were before (it is
	# remembered only while this screen is open: the data of the transports is read again when it opens)
	def selectAll(self, iSlot):
		iIndex = self.iFirst + iSlot
		if iIndex < 0 or iIndex >= len(self.aVisible):
			return
		dTransport = self.Transports[self.aVisible[iIndex]]
		dUndo = dTransport.get("selectUndo", None)
		if dUndo is not None:
			for iRoute in dUndo.keys():
				dTransport["assigned"][iRoute] = dUndo[iRoute]
			dTransport["selectUndo"] = None
		else:
			dUndo = {}
			for tRoute in self.aShownRoutes.get(iSlot, []):
				iRoute = tRoute[4]
				# (the routes to a far harbor are never activated by "select all")
				if tRoute[8]:
					continue
				if dTransport["assigned"].has_key(iRoute) and not dTransport["assigned"][iRoute]:
					dUndo[iRoute] = False
					dTransport["assigned"][iRoute] = True
			if len(dUndo) == 0:
				return
			dTransport["selectUndo"] = dUndo
		dTransport["manualSet"] = False
		iX = self.aColumnX[iSlot]
		self.drawInfo(iSlot, dTransport, iX)
		if self.iTypeFilter != 4:
			self.drawTable(iSlot, dTransport, iX)

	# enemies near: stop (wait for orders) or go on and only evade them (the flag of the head unit, which runs the automation, see
	# CvUnitAI::AI_breakAutomation; the command only works for the head of a group)
	def toggleDanger(self, iSlot):
		iIndex = self.iFirst + iSlot
		if iIndex < 0 or iIndex >= len(self.aVisible):
			return
		dTransport = self.Transports[self.aVisible[iIndex]]
		bNew = not dTransport.get("evade", False)
		pHead = self.player.getUnit(dTransport["unit"])
		if pHead is None or pHead.isNone():
			return
		iNew = 0
		if bNew:
			iNew = 1
		CyMessageControl().sendDoCommand(pHead.getID(), CommandTypes.COMMAND_IGNORE_DANGER, iNew, -1, False)
		dTransport["evade"] = bNew
		self.drawInfo(iSlot, dTransport, self.aColumnX[iSlot])
		self.drawDangerAllButtons() # (their state counts this transport too)
		self.drawDangerAllButtons()

	# the popup that renames a transport (the same one as for the name suggestion, with the current name)
	def renameTransport(self, iSlot):
		iIndex = self.iFirst + iSlot
		if iIndex < 0 or iIndex >= len(self.aVisible):
			return
		dTransport = self.Transports[self.aVisible[iIndex]]
		g_RenameAsked[dTransport["unit"]] = time.clock()
		openNamePopup(dTransport["unit"], localText.getText("TXT_KEY_RENAME_UNIT", ()), dTransport["rawName"])
		self.bRenameWatch = True

	# after a rename the new name is shown in the column header (the popup is answered while this screen is open)
	def update(self, fDelta):
		try:
			self.getScreen().updateMinimap(fDelta)
		except:
			pass
		try:
			self.updateDetailHover()
		except:
			pass
		if self.tSelMarked:
			self.fDestBlink += fDelta
			if self.fDestBlink >= 0.35:
				self.fDestBlink = 0.0
				self.bDestRed = not self.bDestRed
				try:
					self.refreshMinimap()
				except:
					pass
		try:
			szRow = self.getHeadTipUnderCursor()
			if szRow == None:
				szRow = self.getButtonHelpUnderCursor()
			if szRow == None:
				szRow = self.getRowUnderCursor()
			self.updateTip(szRow)
		except:
			pass
		if self.bRenameWatch:
			try:
				for iSlot in range(self.iUsedSlots):
					dTransport = self.Transports[self.aVisible[self.iFirst + iSlot]]
					pUnit = self.player.getUnit(dTransport["unit"])
					if pUnit != None and not pUnit.isNone() and pUnit.getNameNoDesc() != dTransport["rawName"]:
						dTransport["rawName"] = pUnit.getNameNoDesc()
						dTransport["name"] = self.getUnitTitle(pUnit)
						self.drawHeader(iSlot, dTransport, self.aColumnX[iSlot])
			except:
				pass
		return 0

	def returnToDomestic(self):
		try:
			popupInfo = CyPopupInfo()
			popupInfo.setButtonPopupType(ButtonPopupTypes.BUTTONPOPUP_PYTHON_SCREEN)
			popupInfo.setText(u"showDomesticAdvisor")
			popupInfo.addPopup(gc.getGame().getActivePlayer())
		except:
			pass

	def sendChanges(self):
		for dTransport in self.Transports:
			for iRoute in dTransport["assigned"].keys():
				if dTransport["assigned"][iRoute] != dTransport["original"][iRoute]:
					if self.player.getTradeRoute(iRoute).getID() != iRoute: # the route was deleted meanwhile
						continue
					CyMessageControl().sendDoCommand(dTransport["unit"], CommandTypes.COMMAND_ASSIGN_TRADE_ROUTE, iRoute, dTransport["assigned"][iRoute], False)
		try:
			self.askForNames()
		except:
			pass
		self.Transports = []

	# a click on the unit icon: the overview closes, the transport is selected and centered on the map
	# and the R screen opens; closing it opens the overview again (see CvTradeRoutesAdvisor.onClose)
	def showOnMap(self, iSlot):
		iIndex = self.iFirst + iSlot
		if iIndex < 0 or iIndex >= len(self.aVisible):
			return
		self.showUnitOnMap(self.Transports[self.aVisible[iIndex]]["unit"])

	# the unit is selected and shown on the map (double click on its icon or on its row of the table of the group "other automations")
	def showUnitOnMap(self, iUnit):
		try:
			pUnit = self.player.getUnit(iUnit)
			if pUnit == None or pUnit.isNone():
				return
			self.sendChanges()
			self.bNoReturn = True
			self.getScreen().hideScreen()
			CyInterface().selectUnit(pUnit, True, False, True)
			pUnit.centerCamera()
			if self.iTypeFilter == 1 or self.iTypeFilter == 2 or self.iTypeFilter == 4:
				return # (fully automatic transports, native trade and other automations need no window of the routes (R))
			import CvScreensInterface
			CvScreensInterface.tradeRoutesAdvisor.fReturnToOverviewTime = time.clock()
			popupInfo = CyPopupInfo()
			popupInfo.setButtonPopupType(ButtonPopupTypes.BUTTONPOPUP_PYTHON_SCREEN)
			popupInfo.setText(u"showTradeRoutesAdvisor")
			popupInfo.addPopup(pUnit.getOwner())
		except:
			pass

	# the window of the markets and custom houses replaces the overview: the overview closes (its changes are sent) and opens again when that window closes
	# (exit or Esc, see CvMarketStatsScreen.onClose), with the state that it had (see g_Restore). Two Python screens cannot lie over each other: closing the
	# upper one closed the lower one too
	# bGrowth: the window of the growth and production (CvGrowthStatsScreen) instead of the one of the markets, bBalance: the one of the balance (CvBalanceStatsScreen);
	# they return the same way
	def openMarkets(self, bGrowth = False, bBalance = False):
		global g_Restore
		try:
			import CvMarketStatsScreen
			import CvGrowthStatsScreen
			import CvBalanceStatsScreen
			g_Restore = self.makeRestore()
			self.bNoReturn = True
			self.getScreen().hideScreen()
			szScreen = u"showMarketStatsScreen"
			if bBalance:
				CvBalanceStatsScreen.g_FromTRM = True
				szScreen = u"showBalanceStatsScreen"
			elif bGrowth:
				CvGrowthStatsScreen.g_FromTRM = True
				szScreen = u"showGrowthStatsScreen"
			else:
				CvMarketStatsScreen.g_FromTRM = True
			popupInfo = CyPopupInfo()
			popupInfo.setButtonPopupType(ButtonPopupTypes.BUTTONPOPUP_PYTHON_SCREEN)
			popupInfo.setText(szScreen)
			popupInfo.addPopup(gc.getGame().getActivePlayer())
		except:
			g_Restore = None
			self.bNoReturn = False

	# the state of the overview for opening it again (see takeRestore)
	def makeRestore(self):
		return {"type": self.iTypeFilter, "domain": self.iDomainFilter, "query": self.szQuery, "first": self.iFirst, "marked": self.dMarked,
			"popup": self.szPopup, "totalShown": self.iTotalShown, "details": self.bStatsDetails, "table": self.bStatsTable, "recent": self.bStatsRecent, "period": self.iDetCurveWin}

	def onClose(self):
		# the changes are sent when the screen is closed (as the R screen does), then the advisor opens again
		self.sendChanges()
		if self.bNoReturn:
			self.bNoReturn = False
			return 0
		# closed completely (not only for the window of the markets, which opens the overview again with its state): the next opening starts with the
		# standard views of the tiles of the statistics window and the standard sorting of its table of the goods
		self.aStatWindow = [0] * 6
		self.tDetRange = None
		self.iDetPick = -1
		self.iDetSortCol = -1
		self.bDetSortDesc = True
		global g_FromHotkey
		global g_ReturnToTrade
		if g_ReturnToTrade:
			g_FromHotkey = False
			self.returnToTrade()
			return 0
		if g_FromHotkey:
			g_FromHotkey = False
			return 0
		self.returnToDomestic()
		return 0

	# transports that got their first trade route here are offered a numbered name (the DLL does the same when a route is set outside this screen)
	def askForNames(self):
		for dTransport in self.Transports:
			if dTransport["auto"]:
				continue
			iBefore = 0
			for iRoute in dTransport["original"].keys():
				if dTransport["original"][iRoute]:
					iBefore += 1
			if iBefore == 0 and self.getAssignedCount(dTransport) > 0:
				offerTransportName(dTransport["unit"], False)
