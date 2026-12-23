## WTP: Balance: the income and the expenses of the player (the ledger of the treasury), where the gold comes from and where it goes. A dashboard like the ones of
## the markets and of the growth (it uses the helpers of the window of the markets): tiles with the key figures (a click steps their time window), the curve of the
## gold per turn (income, expenses, the treasury in a band of its own; a click on a row of the table shows the curve of that source), the income and the expenses by
## source, a table of all sources and the gold by colony and by partner. A click on a row of a card splits it up (a source by colony, good or partner; a colony or a
## partner by source), a double click on a row of the table does the same in the table. Opened from the Large Logistics Manager (button on its left side) over it:
## closing it (exit or Esc) shows the manager again.
## The figures come from the DLL (CyPlayer.getLedgerData / getLedgerTurnData / getLedgerSplitData, see CvPlayer::noteLedger): every change of the treasury of the
## human player (also during the autoplay) with its kind, counted since the version that brought the ledger. The sales count with their taxes as income, the taxes
## as an expense of their own.

from CvPythonExtensions import *
import re
import time
import CvUtil
import CvScreenEnums
import CvMarketStatsScreen
import CvTroLook

gc = CyGlobalContext()
localText = CyTranslator()

BTN_EXIT = 40001
BTN_VIEW = 40002 # the button of the view (CvMarketStatsScreen): the period of all figures and of the curve
BTN_CHART = 40003 # the curve: a click steps the period like the button of the view, Shift + click twice: a range of turns
BTN_CURVE_BACK = 40004 # the title of the curve of one source or one colony: the click goes back to the curve of all sources
BTN_TABLE_BACK = 40005 # the title of the table of one source split up: the click goes back to the table of the sources
BTN_TREASURY = 40006 # the caption of the treasury in the curve: a click shows or hides the treasury
BTN_KPI = 40050 # + the number of the tile
BTN_SORT = 40100 # + the column of the table of the sources
BTN_PAGE = 40310 # + 2 * the card + 0 (the page before) or 1 (the next page)
BTN_TAB = 40380 # + 3 * (0: the card of the income, 1: the card of the expenses, 2: the table) + the way of the split (DIM_...)
BTN_CARD_BACK = 40390 # + the card: a click on the card in its split view goes back
BTN_CARD_ROW = 40400 # + 100 * the card + the row of the page: a click splits that row up

KPI_WINDOWS = CvMarketStatsScreen.KPI_WINDOWS
NUM_KPI = 7
VIEW_BLOCK = CvMarketStatsScreen.VIEW_BLOCK

# the kinds of the ledger (WTP_LEDGER_... of the DLL, in this order; the text keys TXT_KEY_WTP_BS_KIND_<number>)
NUM_KINDS = 21
KIND_EUROPE = 1
KIND_AFRICA = 2
KIND_PORT_ROYAL = 3
KIND_MARKET = 4
KIND_CUSTOM_HOUSE = 5
KIND_OVERFLOW = 6
KIND_NATIVES = 7
KIND_TAX = 8
KIND_UPKEEP = 13
KIND_TREASURE = 14
KIND_COLONY_OTHER = 19
KIND_ADMINISTRATION = 20
TRADE_KINDS = (KIND_EUROPE, KIND_AFRICA, KIND_PORT_ROYAL, KIND_NATIVES)
COLONY_KINDS = (KIND_MARKET, KIND_CUSTOM_HOUSE, KIND_OVERFLOW, KIND_COLONY_OTHER)
TAXED_KINDS = (KIND_EUROPE, KIND_AFRICA, KIND_PORT_ROYAL, KIND_CUSTOM_HOUSE, KIND_OVERFLOW, KIND_TREASURE) # (the sales that pay taxes: the share of the taxes)

# the ways a kind is split up (WTP_LEDGER_DIM_... of the DLL)
DIM_COLONY = 0
DIM_GOOD = 1
DIM_PARTNER = 2
NUM_DIMS = 3
PARTNER_PORT_ROYAL = -2 # (the port tax of Port Royal)
SORT_COL_BALANCE = 3 # the column of the balance in the table of the sources (0 the source, 1 income, 2 expenses)
KEY_REST = -100 # the row of a split for the gold that has no colony, good or partner
# the name of that row per (kind, way of the split): what the DLL books without a colony, good or partner there (see the WtpLedgerScope calls of the DLL);
# a pair that is not here keeps "not assigned". A tuple: the name by the side of the gold (only income, only expenses, both). Kinds: 7 natives, 8 taxes, 10 training, 11 buildings, 9 units, 14 treasure, 15 events, 18 losses, 19 other colony income
REST_NAMES = {
	(8, 0): "TXT_KEY_WTP_BS_REST_SHIPS", # taxes: the sales of ships in Europe, Africa and Port Royal and the treasure (only custom houses and overflow have a colony)
	(8, 1): "TXT_KEY_WTP_BS_REST_TREASURE", # taxes: the treasure sold (no good)
	(7, 0): "TXT_KEY_WTP_BS_REST_DEALS", # natives: gold in the trade screen (CvDeal: no colony, no good)
	(7, 1): "TXT_KEY_WTP_BS_REST_DEALS",
	(10, 0): "TXT_KEY_WTP_BS_REST_EUROPE", # training: equipment and professions bought in Europe (the schools have their colony)
	(10, 2): "TXT_KEY_WTP_BS_REST_EDUCATION", # training: the schools of the colonies (the equipment in Europe goes to the King)
	(11, 0): "TXT_KEY_WTP_BS_REST_LAND", # buildings: improvements built for gold and private builds of the pioneers (hurry and missing goods have their colony)
	# units: income: slaves sold, obsolete units scrapped by the AI of the autoplay; expenses: hires without a partner (militia, used ships, immigrants, offers taken
	# by the autoplay), upgrades, slaves freed
	(9, 2): ("TXT_KEY_WTP_BS_REST_UNITS_SOLD", "TXT_KEY_WTP_BS_REST_UNITS_HIRED", "TXT_KEY_WTP_BS_REST_UNITS"),
	(14, 2): "TXT_KEY_WTP_BS_REST_PILLAGE", # treasure: pillage (the sales of the treasure and the raids have their partner)
	(15, 2): "TXT_KEY_WTP_BS_REST_EVENTS", # events: goody huts, animals killed (by units and forts), random events of Python
	(18, 0): "TXT_KEY_WTP_BS_REST_RAIDS", # losses: raids on the treasury of saves before the raid was booked on its colony
	(18, 2): "TXT_KEY_WTP_BS_REST_CRIME", # losses: crime and the gold for food in a famine
	(19, 0): "TXT_KEY_WTP_BS_REST_MONASTERY", # other colony income: the gifts of the monasteries (the entertainment has its colony)
}

# the cards with pages and rows to click
CARD_INCOME = 0
CARD_EXPENSES = 1
CARD_COLONIES = 2
CARD_PARTNERS = 3
NUM_CARDS = 4

# set by the Large Logistics Manager when it had to close for this screen: closing this screen opens the manager again
g_FromTRM = False

class CvBalanceStatsScreen(CvMarketStatsScreen.CvMarketStatsScreen):
	"Balance: income and expenses of the player (dashboard)"

	def __init__(self):
		CvMarketStatsScreen.CvMarketStatsScreen.__init__(self)
		self.SCREEN_NAME = "BalanceStatsScreen"

	def getScreen(self):
		return CyGInterfaceScreen(self.SCREEN_NAME, CvScreenEnums.BALANCE_STATS_SCREEN)

	def interfaceScreen(self):
		screen = self.getScreen()
		if screen.isActive():
			return
		self.player = gc.getPlayer(gc.getGame().getActivePlayer())
		self.iHoverRight = -1 # (the card of a curve with a hint in its title line sets it left of the hint)
		self.iView = 0 # the period of the view: the number in CvTroLook.PERIODS (the button of the view and a click on the curve set it, see setView)
		self.iChartWin = 0 # the period of the curve (always the one of the view)
		self.clearRange()
		self.aKpiWindow = [0] * NUM_KPI # per tile: the index in KPI_WINDOWS (0: the view)
		self.iCity = -1 # the colony of the dropdown (-1: all, the whole treasury)
		self.iKind = -1 # the curve of one source (a click on a row of the table), -1: the curve of all sources
		self.iCurveCity = -1 # the curve of one colony (a click on a colony in the table of a source split up), -1: none
		self.bGoodCurve = False # the curve that is shown now is not the one of the whole treasury (no treasury in the text under the cursor)
		self.bShowTreasury = True # the treasury in a band of its own above the curves (BTN_TREASURY hides it)
		self.aCardSel = [None] * NUM_CARDS # per card: the row that is split up (a kind, a colony, a partner), None: the list
		self.aCardDim = [DIM_COLONY, DIM_COLONY] # the cards of the income and of the expenses: the way the source is split up
		self.aRowIds = [[]] * NUM_CARDS # per card: what the rows of the page stand for (the buttons of the rows)
		self.aPage = [0] * NUM_CARDS
		self.aPages = [1] * NUM_CARDS
		self.iTableKind = -1 # the table: the source that is split up (double click, Shift + click on its row), -1: the table of the sources
		self.iTableDim = DIM_COLONY
		self.aTableRows = [] # what the rows of the table stand for: a kind, or the key of the split (the click on a row)
		self.tLastTableClick = (None, 0.0) # the last click on a row of the table: (what the row stands for, time), for the double click
		self.iSortCol = SORT_COL_BALANCE # sorting of the table of the sources: column (-1: by the gold, income and expenses together) and direction; the standard: by the
		self.bSortDesc = True # balance, the positive ones first (the biggest first), then the negative ones (the biggest loss first)
		self.aWidgets = []
		self.iWidget = 0
		self.tLineChart = None
		self.iHoverBlock = -2

		self.XResolution = screen.getXResolution()
		self.YResolution = screen.getYResolution()
		self.FILTER_Y = 58
		self.KPI_Y = 104
		self.KPI_H = 96
		self.CARDS_Y = self.KPI_Y + self.KPI_H + self.GAP
		self.EXIT_Y = self.YResolution - 45
		self.iInnerW = self.XResolution - 2 * self.MARGIN
		self.iUnitW = (self.iInnerW - 3 * self.GAP) / 4
		self.iCardH = (self.EXIT_Y - 8 - self.CARDS_Y - self.GAP) / 2

		screen.setRenderInterfaceOnly(True)
		screen.setCloseOnEscape(False) # (Esc: handleInput, as the exit button)
		screen.showScreen(PopupStates.POPUPSTATE_IMMEDIATE, False)
		screen.setDimensions(0, 0, self.XResolution, self.YResolution)
		screen.showWindowBackground(False)
		screen.addPanel("MSBackground", u"", u"", True, False, 0, 0, self.XResolution, self.YResolution, PanelStyles.PANEL_STYLE_MAIN, WidgetTypes.WIDGET_GENERAL, -1, -1)
		screen.setLabelAt("MSTitle", "MSBackground", u"<font=4b>" + CvTroLook.titleWithTurn(localText, "TXT_KEY_WTP_BS_TITLE", gc.getGame().getGameTurn()) + u"</font>", CvUtil.FONT_CENTER_JUSTIFY, self.XResolution / 2, 26, 0, FontTypes.TITLE_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)
		szExit = u"<font=3b>" + localText.getText("TXT_KEY_PEDIA_SCREEN_EXIT", ()).upper() + u"</font>"
		screen.setButtonGFC("MSExit", szExit, "", self.MARGIN, self.EXIT_Y, self.XResolution - 2 * self.MARGIN, 30, WidgetTypes.WIDGET_GENERAL, BTN_EXIT, -1, ButtonStyles.BUTTON_STYLE_STANDARD)

		self.readCities()
		self.readData()
		self.drawFilters()
		self.drawDashboard()
		return 0

	# --- the data ---

	# the colonies of the player, by name (the text of the dropdown is the name)
	def exportXlsx(self):
		import CvLlmExport
		CvLlmExport.exportBalance(self)

	def readCities(self):
		self.aCities = []
		self.dCityLabel = {}
		aSorted = []
		(pCity, iter) = self.player.firstCity(False)
		while pCity:
			self.dCityLabel[pCity.getID()] = pCity.getName()
			aSorted.append((pCity.getName(), pCity.getID()))
			(pCity, iter) = self.player.nextCity(iter, False)
		aSorted.sort()
		for (szName, iCity) in aSorted:
			self.aCities.append((szName, iCity))

	# the lines of the DLL (tab between the numbers) as lists of whole numbers; lines that are no numbers are left out
	def parseLines(self, szText, iMin):
		aResult = []
		for szLine in szText.split(u"\n"):
			aParts = szLine.split(u"\t")
			if len(aParts) < iMin:
				continue
			try:
				aResult.append([int(x) for x in aParts])
			except:
				pass
		return aResult

	# the rows per turn (turn, numbers) of the whole player (income and expenses of each kind) or of a colony (income, expenses); the last row is the turn that runs now
	def readTurnRows(self, iCity):
		try:
			szText = self.player.getLedgerTurnData(iCity)
		except:
			return [] # (a DLL without the ledger)
		aRows = []
		for aValues in self.parseLines(szText, 3):
			aRows.append((aValues[0], aValues[1:]))
		return aRows

	# the split of the ledger in the turns tTurns ((first, last), None: the whole game): a list of (kind, key, income, expenses)
	def readSplit(self, iDim, tTurns):
		try:
			if tTurns is None:
				szText = self.player.getLedgerSplitData(iDim, -1, 0)
			else:
				szText = self.player.getLedgerSplitData(iDim, tTurns[0], tTurns[1])
		except:
			return []
		aResult = []
		for aValues in self.parseLines(szText, 4):
			aResult.append((aValues[0], aValues[1], aValues[2], aValues[3]))
		return aResult

	def readData(self):
		self.iLedgerStart = -1
		self.dTotals = {} # kind -> [income, expenses] of the whole game
		self.bLedger = True
		try:
			szText = self.player.getLedgerData()
		except:
			szText = u""
			self.bLedger = False
		for szLine in szText.split(u"\n"):
			aParts = szLine.split(u"\t")
			try:
				if aParts[0] == u"S" and len(aParts) >= 2:
					self.iLedgerStart = int(aParts[1])
				elif aParts[0] == u"K" and len(aParts) >= 4:
					self.dTotals[int(aParts[1])] = [int(aParts[2]), int(aParts[3])]
			except:
				pass
		self.aTurnRows = self.readTurnRows(-1)
		self.dCityRows = {} # colony -> its rows per turn (read when they are needed)
		self.dSplit = {} # the split of the view: dim -> list of (kind, key, income, expenses)
		tTurns = self.getViewTurns()
		for iDim in range(NUM_DIMS):
			self.dSplit[iDim] = self.readSplit(iDim, tTurns)
		self.readGoldHistory()
		self.dKindsAll = self.getKindSums(tTurns, -1) # the kinds of the view for the whole player
		self.dKinds = self.getKindSums(tTurns) # ... for the colony of the dropdown

	# the turns of the view: None (the whole game), the chosen range, or from the start of the period (in the blocks of the DLL, as the window of the markets counts) to now
	def getViewTurns(self):
		if self.tRange is not None:
			return self.tRange
		if self.iView > 0:
			return (self.getViewStart(), gc.getGame().getGameTurn())
		return None

	# the turns of a period of KPI_WINDOWS (iWindow turns) as the view counts them
	def getWindowTurns(self, iWindow):
		iNow = gc.getGame().getGameTurn()
		return (max(0, (iNow / VIEW_BLOCK - iWindow / VIEW_BLOCK) * VIEW_BLOCK), iNow)

	# the number of turns that the figures of tTurns cover (for the gold per turn)
	def countTurns(self, tTurns):
		if tTurns is None:
			if self.iLedgerStart < 0:
				return 1
			return max(1, gc.getGame().getGameTurn() - self.iLedgerStart + 1)
		return max(1, tTurns[1] - tTurns[0] + 1)

	# kind -> [income, expenses] in the turns tTurns (None: the whole game) for the colony iCity (None: the one of the dropdown, -1: the whole player). The whole player:
	# the sums of the DLL or the rows per turn (exact); one colony: the split by colony of the DLL (in its blocks of VIEW_BLOCK turns)
	def getKindSums(self, tTurns, iCity = None):
		if iCity is None:
			iCity = self.iCity
		dSums = {}
		if iCity >= 0:
			aSplit = self.dSplit.get(DIM_COLONY, [])
			if tTurns != self.getViewTurns():
				aSplit = self.readSplit(DIM_COLONY, tTurns)
			for (iKind, iKey, iIn, iOut) in aSplit:
				if iKey == iCity:
					aOld = dSums.get(iKind, [0, 0])
					dSums[iKind] = [aOld[0] + iIn, aOld[1] + iOut]
			return dSums
		if tTurns is None:
			for iKind in self.dTotals.keys():
				dSums[iKind] = list(self.dTotals[iKind])
			return dSums
		for (iTurn, aValues) in self.aTurnRows:
			if iTurn < tTurns[0] or iTurn > tTurns[1]:
				continue
			for iKind in range(min(NUM_KINDS, len(aValues) / 2)):
				if aValues[2 * iKind] != 0 or aValues[2 * iKind + 1] != 0:
					aOld = dSums.get(iKind, [0, 0])
					dSums[iKind] = [aOld[0] + aValues[2 * iKind], aOld[1] + aValues[2 * iKind + 1]]
		return dSums

	# the rows per turn of a colony (income, expenses), read once
	def getCityRows(self, iCity):
		if not self.dCityRows.has_key(iCity):
			self.dCityRows[iCity] = self.readTurnRows(iCity)
		return self.dCityRows[iCity]

	# the sums of income and expenses of a dict kind -> [income, expenses]
	def sumInOut(self, dKinds, aOnly = None):
		iIn = 0
		iOut = 0
		for iKind in dKinds.keys():
			if aOnly is not None and not iKind in aOnly:
				continue
			iIn += dKinds[iKind][0]
			iOut += dKinds[iKind][1]
		return (iIn, iOut)

	# --- names ---

	def kindName(self, iKind):
		if iKind < 0 or iKind >= NUM_KINDS:
			iKind = 0
		return localText.getText("TXT_KEY_WTP_BS_KIND_%d" % iKind, ())

	def cityName(self, iCity):
		if self.dCityLabel.has_key(iCity):
			return self.dCityLabel[iCity]
		return localText.getText("TXT_KEY_WTP_BS_FORMER_COLONY", ())

	def partnerName(self, iPlayer):
		if iPlayer == PARTNER_PORT_ROYAL:
			return localText.getText("TXT_KEY_WTP_BS_PARTNER_PORT_ROYAL", ())
		try:
			pPlayer = gc.getPlayer(iPlayer)
			return localText.getText("TXT_KEY_LEADER_CIV_DESCRIPTION", (pPlayer.getNameKey(), pPlayer.getCivilizationShortDescriptionKey()))
		except:
			return u"?"

	# the name of a key of a split (a colony, a good, a partner, or the rest without one: its name by kind and way of the split, REST_NAMES; iIn, iOut: the gold of
	# the row, for a rest whose name depends on the side)
	def keyName(self, iDim, iKey, iKind = -1, iIn = 1, iOut = 1):
		if iKey == KEY_REST:
			szKey = REST_NAMES.get((iKind, iDim), "TXT_KEY_WTP_BS_REST")
			if type(szKey) == type(()):
				if iOut <= 0:
					szKey = szKey[0]
				elif iIn <= 0:
					szKey = szKey[1]
				else:
					szKey = szKey[2]
			return localText.getText(szKey, ())
		if iDim == DIM_COLONY:
			return self.cityName(iKey)
		if iDim == DIM_GOOD:
			return self.yieldLabel(iKey)
		return self.partnerName(iKey)

	def dimColumn(self, iDim):
		return ["TXT_KEY_WTP_BS_COL_COLONY", "TXT_KEY_WTP_BS_COL_GOOD", "TXT_KEY_WTP_BS_COL_PARTNER"][iDim]

	def dimTitle(self, iDim, szName, iKind = -1):
		if iDim == DIM_COLONY and iKind == KIND_TAX:
			return localText.getText("TXT_KEY_WTP_BS_CH_TAX_BY_COLONY", (szName,))
		return localText.getText(["TXT_KEY_WTP_BS_CH_BY_COLONY", "TXT_KEY_WTP_BS_CH_BY_GOOD", "TXT_KEY_WTP_BS_CH_BY_PARTNER"][iDim], (szName,))

	def signed(self, iNumber):
		if iNumber > 0:
			return u"+" + self.groupDigits(iNumber)
		return self.groupDigits(iNumber)

	def greenColor(self):
		return self.getColor("COLOR_POSITIVE_TEXT", "COLOR_CITY_BLUE")

	def redColor(self):
		return self.getColor("COLOR_NEGATIVE_TEXT", "COLOR_EMPTY")

	# the color of the curve of the administration costs (the military upkeep: getUpkeepColor)
	def getAdministrationColor(self):
		return self.getColor("COLOR_CYAN", "COLOR_WATER_TEXT")

	def netColor(self, iNet):
		if iNet < 0:
			return self.redColor()
		return self.greenColor()

	def yellow(self, szText):
		return self.colorTag(self.getColor("COLOR_YELLOW", "COLOR_WHITE")) + szText + u"</color>"

	# --- the filters ---

	def drawFilters(self):
		screen = self.getScreen()
		screen.addDropDownBoxGFC("MSCity", self.MARGIN, self.FILTER_Y, self.iUnitW, WidgetTypes.WIDGET_GENERAL, -1, -1, FontTypes.GAME_FONT)
		screen.addPullDownString("MSCity", localText.getText("TXT_KEY_WTP_BS_ALL_COLONIES", ()), -1, -1, self.iCity == -1)
		for (szName, iCity) in self.aCities:
			screen.addPullDownString("MSCity", self.dCityLabel.get(iCity, szName), iCity, iCity, self.iCity == iCity)
		self.drawViewButton()
		self.drawExportButton()
		# right of the export button: since when the ledger counts
		if self.iLedgerStart >= 0:
			szSince = localText.getText("TXT_KEY_WTP_BS_SINCE", (self.iLedgerStart,))
		else:
			szSince = localText.getText("TXT_KEY_WTP_BS_NO_DATA", ())
		screen.addMultilineText("MSSince", u"<font=2>" + szSince + u"</font>", self.MARGIN + 3 * (self.iUnitW + self.GAP), self.FILTER_Y + 4, self.iUnitW - self.EXPORT_W - self.GAP, 30, WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_LEFT_JUSTIFY)

	# --- the dashboard ---

	def drawDashboard(self):
		self.clearWidgets()
		self.drawKpis()
		iX1 = self.MARGIN
		iX3 = iX1 + 2 * (self.iUnitW + self.GAP)
		iX4 = iX3 + self.iUnitW + self.GAP
		iWide = 2 * self.iUnitW + self.GAP
		iY1 = self.CARDS_Y
		iY2 = iY1 + self.iCardH + self.GAP
		self.drawCurveCard(iX1, iY1, iWide, self.iCardH)
		self.drawSourcesCard(CARD_INCOME, iX3, iY1, self.iUnitW, self.iCardH)
		self.drawSourcesCard(CARD_EXPENSES, iX4, iY1, self.iUnitW, self.iCardH)
		self.drawTableCard(iX1, iY2, iWide, self.iCardH)
		self.drawPlacesCard(CARD_COLONIES, iX3, iY2, self.iUnitW, self.iCardH)
		self.drawPlacesCard(CARD_PARTNERS, iX4, iY2, self.iUnitW, self.iCardH)

	# the tiles with the key figures; a click on a tile steps its time window (KPI_WINDOWS), a tile that was not stepped follows the view
	def drawKpis(self):
		cWhite = self.getColor("COLOR_WHITE", "COLOR_WHITE")
		cGreen = self.greenColor()
		cRed = self.redColor()
		cYellow = self.getColor("COLOR_YELLOW", "COLOR_WHITE")
		aTiles = []
		for iTile in range(NUM_KPI):
			tTurns = self.getViewTurns()
			bWindow = False
			if self.aKpiWindow[iTile] > 0:
				tTurns = self.getWindowTurns(KPI_WINDOWS[self.aKpiWindow[iTile]])
				bWindow = True
			if bWindow or tTurns != self.getViewTurns():
				dKinds = self.getKindSums(tTurns)
			else:
				dKinds = self.dKinds
			iTurns = self.countTurns(tTurns)
			szPeriod = self.periodText(tTurns, bWindow) # (every tile says which turns it counts: the stepped window or the period of the view, like the tiles of the markets and of the growth)
			(iIn, iOut) = self.sumInOut(dKinds)
			if iTile == 0:
				aTiles.append((localText.getText("TXT_KEY_WTP_BS_KPI_INCOME", ()), self.groupDigits(iIn) + self.gold(), self.perTurnText(iIn, iTurns, tTurns, bWindow), cGreen))
			elif iTile == 1:
				aTiles.append((localText.getText("TXT_KEY_WTP_BS_KPI_EXPENSES", ()), self.groupDigits(iOut) + self.gold(), self.perTurnText(iOut, iTurns, tTurns, bWindow), cRed))
			elif iTile == 2:
				aTiles.append((localText.getText("TXT_KEY_WTP_BS_KPI_BALANCE", ()), self.signed(iIn - iOut) + self.gold(), self.perTurnText(iIn - iOut, iTurns, tTurns, bWindow), self.netColor(iIn - iOut)))
			elif iTile == 3:
				(iSold, iBought) = self.sumInOut(dKinds, TRADE_KINDS)
				aTiles.append((localText.getText("TXT_KEY_WTP_BS_KPI_TRADE", ()), self.signed(iSold - iBought) + self.gold(), self.withPeriod(szPeriod, localText.getText("TXT_KEY_WTP_BS_KPI_TRADE_SUB", (self.groupDigits(iSold) + self.gold(), self.groupDigits(iBought) + self.gold()))), cWhite))
			elif iTile == 4:
				(iColonyIn, iColonyOut) = self.sumInOut(dKinds, COLONY_KINDS)
				aTiles.append((localText.getText("TXT_KEY_WTP_BS_KPI_COLONIES", ()), self.groupDigits(iColonyIn) + self.gold(), self.perTurnText(iColonyIn, iTurns, tTurns, bWindow), cGreen))
			elif iTile == 5:
				iTax = dKinds.get(KIND_TAX, [0, 0])[1]
				(iSales, iUnused) = self.sumInOut(dKinds, TAXED_KINDS)
				iPercent = 0
				if iSales > 0:
					iPercent = 100 * iTax / iSales
				aTiles.append((localText.getText("TXT_KEY_WTP_BS_KPI_TAXES", ()), self.groupDigits(iTax) + self.gold(), self.withPeriod(szPeriod, localText.getText("TXT_KEY_WTP_BS_KPI_TAX_SUB", (iPercent,))), cYellow))
			else:
				# the treasury now and its change in the turns of the tile (the treasury turn by turn; the whole game: since the ledger counts)
				iNow = self.player.getGold()
				iFirst = self.iLedgerStart
				if tTurns is not None:
					iFirst = tTurns[0]
				iBefore = -1
				aKnown = self.dGoldTurn.keys()
				aKnown.sort()
				for iTurn in aKnown:
					if iTurn >= iFirst:
						iBefore = self.dGoldTurn[iTurn]
						break
				szSub = u""
				if iBefore >= 0:
					szSub = self.withPeriod(szPeriod, localText.getText("TXT_KEY_WTP_BS_KPI_TREASURY_SUB", (self.signed(iNow - iBefore) + self.gold(),)))
				aTiles.append((localText.getText("TXT_KEY_WTP_BS_KPI_TREASURY", ()), self.groupDigits(iNow) + self.gold(), szSub, cWhite))
		iTileW = (self.iInnerW - (NUM_KPI - 1) * self.GAP) / NUM_KPI
		iX = self.MARGIN
		iTile = 0
		for (szLabel, szValue, szSub, cColor) in aTiles:
			self.addCard(None, iX, self.KPI_Y, iTileW, self.KPI_H)
			self.addLabel(u"<font=2>" + szLabel + u"</font>", iX + 14, self.KPI_Y + 4, None, iTileW - 28, 28)
			self.addLabel(u"<font=4b>" + self.colorTag(cColor) + szValue + u"</color></font>", iX + 14, self.KPI_Y + 26, None, iTileW - 28, 44)
			if self.is1080() and 6.5 * len(re.sub(u"<[^>]*>", u"", szSub)) > iTileW - 28:
				# 1080p: a long line under the figure (the tile of the trade) takes two lines, so it is read completely
				self.addLabel(u"<font=1>" + szSub + u"</font>", iX + 14, self.KPI_Y + 62, None, iTileW - 28, 32)
			else:
				self.addLabel(u"<font=1>" + szSub + u"</font>", iX + 14, self.KPI_Y + 68, None, iTileW - 28, 26)
			# a transparent button over the tile: the click steps the time window of the tile
			self.getScreen().setButtonGFC(self.newName("MSKpi"), u"", "", iX, self.KPI_Y, iTileW, self.KPI_H, WidgetTypes.WIDGET_GENERAL, BTN_KPI + iTile, -1, ButtonStyles.BUTTON_STYLE_LABEL)
			iTile += 1
			iX += iTileW + self.GAP

	# the turns that a tile counts, as a short text: the window of a stepped tile (last N turns), else the period of the view (a chosen range of turns, since the
	# turn that the button of the view names, the whole game: since the turn the ledger counts from)
	def periodText(self, tTurns, bWindow):
		if bWindow:
			return localText.getText("TXT_KEY_WTP_BS_KPI_PERIOD_LAST", (tTurns[1] - tTurns[0],))
		if self.tRange is not None:
			return localText.getText("TXT_KEY_WTP_BS_KPI_PERIOD_RANGE", (self.tRange[0], self.tRange[1]))
		if tTurns is not None:
			return localText.getText("TXT_KEY_WTP_BS_KPI_PERIOD_SINCE", (tTurns[0],))
		if self.iLedgerStart >= 0:
			return localText.getText("TXT_KEY_WTP_BS_KPI_PERIOD_SINCE", (self.iLedgerStart,))
		return u""

	# the period in front of the line under the figure of a tile
	def withPeriod(self, szPeriod, szSub):
		if szPeriod == u"":
			return szSub
		return szPeriod + u": " + szSub

	# the period of the cards with the lists (yellow, small, at the bottom left of the card, below the buttons of the pages): the turns that the figures of the card count,
	# the same as the view of the tiles (since a turn, a chosen range)
	def addPeriodNote(self, iX, iY, iW, iH):
		szPeriod = self.periodText(self.getViewTurns(), False)
		if szPeriod == u"":
			return
		szPeriod = localText.getText("TXT_KEY_WTP_BS_CARD_PERIOD", (szPeriod,))
		self.addLabel(u"<font=1>" + self.colorTag(self.getColor("COLOR_YELLOW", "COLOR_CITY_BLUE")) + szPeriod + u"</color></font>", iX + 12, iY + iH - 26, None, self.noteWidth(iW), 22)

	# the line under the figure of a tile: the gold per turn with the turns that the tile counts in front
	def perTurnText(self, iSum, iTurns, tTurns, bWindow):
		szPerTurn = self.groupDigits(self.perTurn(iSum, iTurns)) + self.gold()
		return self.withPeriod(self.periodText(tTurns, bWindow), localText.getText("TXT_KEY_WTP_BS_KPI_PER_TURN", (szPerTurn,)))

	# the gold per turn (Python rounds a negative division down: the average of a loss is rounded towards 0 like the one of a gain)
	def perTurn(self, iSum, iTurns):
		if iSum < 0:
			return -((-iSum) / max(1, iTurns))
		return iSum / max(1, iTurns)

	# --- the curve ---

	# the curve of the gold per turn: income and expenses of all sources (with the running costs and the treasury in a band of its own), of one source (a click on a row of the table) or of one
	# colony (the colony of the dropdown, or a click on a colony in the table of a source split up); the turn that runs now is left out
	def drawCurveCard(self, iX, iY, iW, iH):
		cGreen = self.greenColor()
		cRed = self.redColor()
		aColors = [cGreen, cRed]
		aNames = [localText.getText("TXT_KEY_WTP_BS_KPI_INCOME", ()), localText.getText("TXT_KEY_WTP_BS_KPI_EXPENSES", ())]
		bBack = False
		iCurveCity = self.iCurveCity
		if iCurveCity < 0:
			iCurveCity = self.iCity
		if self.iKind >= 0:
			# one source (of the whole player: the rows per turn have no colonies)
			szTitle = localText.getText("TXT_KEY_WTP_BS_CH_CURVE_OF", (self.kindName(self.iKind),))
			aRows = []
			for (iTurn, aValues) in self.aTurnRows:
				if 2 * self.iKind + 1 < len(aValues):
					aRows.append((iTurn, [aValues[2 * self.iKind], aValues[2 * self.iKind + 1]]))
			bBack = True
		elif iCurveCity >= 0:
			szTitle = localText.getText("TXT_KEY_WTP_BS_CH_CURVE_OF", (self.cityName(iCurveCity),))
			aRows = []
			for (iTurn, aValues) in self.getCityRows(iCurveCity):
				aRows.append((iTurn, aValues[:2]))
			bBack = (self.iCurveCity >= 0)
		else:
			szTitle = localText.getText("TXT_KEY_WTP_MS_CH_HISTORY", ())
			aRows = []
			for (iTurn, aValues) in self.aTurnRows:
				iIn = 0
				iOut = 0
				for iKind in range(len(aValues) / 2):
					iIn += aValues[2 * iKind]
					iOut += aValues[2 * iKind + 1]
				aRows.append((iTurn, [iIn, iOut]))
			# the running costs (part of the expenses) as curves of their own: the military upkeep and the administration costs, when there were any in the turns shown. Not at
			# 720p: the figures under the cursor would not fit into the line of the title (a click on the row of the table shows the curve there)
			if self.YResolution >= 1000:
				for (iCostKind, cCost) in ((KIND_UPKEEP, self.getUpkeepColor()), (KIND_ADMINISTRATION, self.getAdministrationColor())):
					dCosts = {}
					for (iTurn, aValues) in self.aTurnRows:
						if 2 * iCostKind + 1 < len(aValues) and aValues[2 * iCostKind + 1] > 0:
							dCosts[iTurn] = aValues[2 * iCostKind + 1]
					bShown = False
					for (iTurn, aValues) in self.cutChart(aRows[:-1]):
						if dCosts.has_key(iTurn):
							bShown = True
							break
					if bShown:
						for (iTurn, aValues) in aRows:
							aValues.append(dCosts.get(iTurn, 0))
						aColors.append(cCost)
						aNames.append(self.kindName(iCostKind))
		self.bGoodCurve = (self.iKind >= 0 or iCurveCity >= 0)
		self.addCard(szTitle, iX, iY, iW, iH)
		self.iHoverRight = -1
		if bBack:
			szHint = localText.getText("TXT_KEY_WTP_BS_HINT_CURVE_BACK", ())
			self.addLabel(u"<font=1>" + szHint + u"</font>", iX + iW - 12, iY + 12, CvUtil.FONT_RIGHT_JUSTIFY, 360, 24)
			# the text under the cursor lies in the same line: it ends left of the hint
			self.iHoverRight = iX + iW - 12 - 7 * len(re.sub(u"<[^>]*>", u"", szHint)) - 20
			self.getScreen().setButtonGFC(self.newName("MSCurveBack"), u"", "", iX, iY, iW, 34, WidgetTypes.WIDGET_GENERAL, BTN_CURVE_BACK, -1, ButtonStyles.BUTTON_STYLE_LABEL)
		aDone = self.cutChart(aRows[:-1])
		self.aChartColors = aColors
		self.aChartNames = aNames
		# the treasury (white, own scale at the right edge, in a band at the top): only in the curve of the whole treasury, when the DLL has it for two of the turns
		iGoldTurns = 0
		if not self.bGoodCurve:
			for (iTurn, aValues) in aDone:
				if self.dGold.has_key(iTurn):
					iGoldTurns += 1
		bGoldData = (iGoldTurns >= 2)
		bGold = (bGoldData and self.bShowTreasury)
		aLegendColors = aColors
		aLegendNames = aNames
		if bGold:
			aLegendColors = aColors + [self.getColor("COLOR_WHITE", "COLOR_WHITE")]
			aLegendNames = aNames + [localText.getText("TXT_KEY_WTP_MS_LEG_GOLD", ())]
		self.addLabel(u"<font=2>" + self.getLegend(aLegendColors, aLegendNames) + u"</font>", iX + 12, iY + 36)
		self.addLabel(u"<font=1>" + self.periodLabel() + u"</font>", iX + iW - 12, iY + 38, CvUtil.FONT_RIGHT_JUSTIFY, 620, 24)
		if len(aDone) < 2:
			self.addText(u"<font=2>" + localText.getText("TXT_KEY_WTP_MS_NO_HISTORY", (2,)) + u"</font>", iX + 12, iY + 70, iW - 24, 60)
			return
		iRightSpace = 0
		if bGold:
			iRightSpace = 90 # (the figures of the scale of the treasury)
		(iChartX, iChartW) = self.getChartBox(iX, iW, iRightSpace)
		self.drawLineChart(aDone, aColors, iChartX, iY + 70, iChartW, iH - 70 - 36, bGold)
		if bGoldData:
			# the caption of the treasury (top left in the chart) with a transparent button over it, made after the button of the curve so that it lies over it
			if bGold:
				szCaption = localText.getText("TXT_KEY_WTP_MS_TREASURY_HIDE", ())
			else:
				szCaption = localText.getText("TXT_KEY_WTP_MS_TREASURY_SHOW", ())
			self.addLabel(u"<font=1>" + self.colorTag(self.getColor("COLOR_PLAYER_ORANGE", "COLOR_YELLOW")) + szCaption + u"</color></font>", iChartX + 8, iY + 70 + 4, CvUtil.FONT_LEFT_JUSTIFY, 260, 24)
			self.getScreen().setButtonGFC(self.newName("MSTreasury"), u"", "", iChartX, iY + 70, 270, 28, WidgetTypes.WIDGET_GENERAL, BTN_TREASURY, -1, ButtonStyles.BUTTON_STYLE_LABEL)

	# --- the rankings (pages, rows with a click) ---

	# rows of bars: aRows (label, length of the bar, list of (amount, color), the figure as text[, True: the row has a scale of its own, its bar is full width]);
	# iMax: the length of the longest bar of all pages (without the rows with a scale of their own)
	def drawBarRows(self, aRows, iX, iY, iW, iMax):
		iMaxAll = max(1, iMax)
		iLabelW = iW * 2 / 5
		iNumberW = 130
		iBarH = 22
		for tRow in aRows:
			iMax = iMaxAll
			if len(tRow) > 4 and tRow[4]:
				iMax = max(1, tRow[1])
			self.addText(u"<font=2>" + tRow[0] + u"</font>", iX, iY, iLabelW, iBarH + 4)
			aFractions = []
			aColors = []
			for (iAmount, cColor) in tRow[2][:4]:
				aFractions.append(float(max(0, iAmount)) / iMax)
				aColors.append(cColor)
			self.addBar(iX + iLabelW, iY, iW - iLabelW - iNumberW, iBarH, aFractions, aColors)
			self.addText(u"<font=2>" + tRow[3] + u"</font>", iX + iW - iNumberW + 8, iY, iNumberW - 8, iBarH + 4, CvUtil.FONT_RIGHT_JUSTIFY) # (right-aligned: the digits and the coin stand below each other)
			iY += iBarH + 6
		return iY

	# the bars of a card on pages (the page of the card is kept); iTop: where the first row starts under the top of the card. Returns the rows of the page that is shown
	# (their place in aBars)
	def drawPagedRows(self, iCard, aBars, iX, iY, iW, iH, iTop):
		iMaxRows = self.cardRows(iH, iTop) # (the lowest 24 pixels are for the note of the period, see addPeriodNote)
		iPer = self.rowsPerPage(len(aBars), iMaxRows)
		iPages = max(1, (len(aBars) + iPer - 1) / iPer)
		self.aPages[iCard] = iPages
		self.aPage[iCard] = max(0, min(self.aPage[iCard], iPages - 1))
		iFrom = self.aPage[iCard] * iPer
		iMax = 1
		for tRow in aBars:
			if len(tRow) > 4 and tRow[4]:
				continue
			iMax = max(iMax, tRow[1])
		iRowY = self.drawBarRows(aBars[iFrom:iFrom + iPer], iX + 12, iY + iTop, iW - 24, iMax)
		if iPages > 1:
			screen = self.getScreen()
			if self.is1080():
				# 1080p: right-aligned in the line of the period note at the bottom of the card (the note is made narrower, see addPeriodNote)
				iRight = iX + iW
				for (iStep, szSign, iButtonX) in ((0, u"-1", iRight - 142), (1, u"+1", iRight - 52)):
					screen.setButtonGFC(self.newName("MSPage"), u"<font=3b>" + szSign + u"</font>", "", iButtonX, iY + iH - 28, 40, 26, WidgetTypes.WIDGET_GENERAL, BTN_PAGE + 2 * iCard + iStep, -1, ButtonStyles.BUTTON_STYLE_STANDARD)
				self.addText(u"<font=2>%d / %d</font>" % (self.aPage[iCard] + 1, iPages), iRight - 96, iY + iH - 26, 44, 24)
				return range(iFrom, min(len(aBars), iFrom + iPer))
			for (iStep, szSign, iButtonX) in ((0, u"-1", iX + 12), (1, u"+1", iX + 102)): # (not "<": the text of the game takes it for the start of a tag)
				screen.setButtonGFC(self.newName("MSPage"), u"<font=3b>" + szSign + u"</font>", "", iButtonX, iRowY, 40, 26, WidgetTypes.WIDGET_GENERAL, BTN_PAGE + 2 * iCard + iStep, -1, ButtonStyles.BUTTON_STYLE_STANDARD)
			self.addText(u"<font=2>%d / %d</font>" % (self.aPage[iCard] + 1, iPages), iX + 58, iRowY + 2, 44, 24)
		return range(iFrom, min(len(aBars), iFrom + iPer))

	# a transparent button over each row of the page that is shown (made after the bars: the texts of the rows would take the clicks of a button below them)
	def addRowButtons(self, iCard, aIds, aShown, iX, iY, iW, iTop):
		self.aRowIds[iCard] = []
		iRow = 0
		for iIndex in aShown:
			self.aRowIds[iCard].append(aIds[iIndex])
			self.getScreen().setButtonGFC(self.newName("MSRow"), u"", "", iX + 12, iY + iTop + 28 * iRow, iW - 24, 26, WidgetTypes.WIDGET_GENERAL, BTN_CARD_ROW + 100 * iCard + iRow, -1, ButtonStyles.BUTTON_STYLE_LABEL)
			iRow += 1

	# the button of a split view: a click on the rows (and on the title) goes back. Made after the bars, it covers the rows that are shown, not the buttons of the pages
	def addBackButton(self, iCard, iShown, iX, iY, iW, iH, iTop):
		screen = self.getScreen()
		iHeight = 28 * max(1, iShown)
		if iShown <= 0:
			iHeight = iH - iTop
		screen.setButtonGFC(self.newName("MSBack"), u"", "", iX, iY + iTop, iW, iHeight, WidgetTypes.WIDGET_GENERAL, BTN_CARD_BACK + iCard, -1, ButtonStyles.BUTTON_STYLE_LABEL)
		screen.setButtonGFC(self.newName("MSBack"), u"", "", iX, iY, iW, 34, WidgetTypes.WIDGET_GENERAL, BTN_CARD_BACK + iCard, -1, ButtonStyles.BUTTON_STYLE_LABEL)

	# the tabs of the ways a source is split up (the ones that have figures): the one that is shown is yellow; a click on another one shows it. iPlace: 0, 1 the cards, 2 the table
	def drawTabs(self, iPlace, aDims, iChosen, iX, iY):
		screen = self.getScreen()
		cYellow = self.getColor("COLOR_YELLOW", "COLOR_WHITE")
		cGrey = self.getColor("COLOR_GREY", "COLOR_WHITE")
		for iDim in aDims:
			szName = localText.getText(["TXT_KEY_WTP_BS_TAB_COLONY", "TXT_KEY_WTP_BS_TAB_GOOD", "TXT_KEY_WTP_BS_TAB_PARTNER"][iDim], ())
			cColor = cGrey
			szFont = u"<font=2>"
			if iDim == iChosen:
				cColor = cYellow
				szFont = u"<font=2b>"
			iTabW = 14 + 8 * len(szName)
			self.addText(szFont + self.colorTag(cColor) + szName + u"</color></font>", iX, iY, iTabW + 10, 26)
			if iDim != iChosen:
				screen.setButtonGFC(self.newName("MSTab"), u"", "", iX - 4, iY, iTabW, 26, WidgetTypes.WIDGET_GENERAL, BTN_TAB + 3 * iPlace + iDim, -1, ButtonStyles.BUTTON_STYLE_LABEL)
			iX += iTabW + 14

	# the ways the kind is split up that have figures in the view
	def getDims(self, iKind):
		aDims = []
		for iDim in range(NUM_DIMS):
			for (iSplitKind, iKey, iIn, iOut) in self.dSplit.get(iDim, []):
				if iSplitKind == iKind:
					aDims.append(iDim)
					break
		return aDims

	# the split of a kind: a list of (key, income, expenses) sorted by the gold (the most first), with a row for the rest (the gold of the kind without a key of this way)
	def getKindSplit(self, iKind, iDim):
		aRows = []
		iSumIn = 0
		iSumOut = 0
		for (iSplitKind, iKey, iIn, iOut) in self.dSplit.get(iDim, []):
			if iSplitKind == iKind:
				aRows.append((iIn + iOut, iKey, iIn, iOut))
				iSumIn += iIn
				iSumOut += iOut
		aRows.sort()
		aRows.reverse()
		aResult = []
		for (iSum, iKey, iIn, iOut) in aRows:
			aResult.append((iKey, iIn, iOut))
		aTotal = self.dKindsAll.get(iKind, [0, 0])
		iRestIn = max(0, aTotal[0] - iSumIn)
		iRestOut = max(0, aTotal[1] - iSumOut)
		if len(aResult) > 0 and (iRestIn > 0 or iRestOut > 0):
			aResult.append((KEY_REST, iRestIn, iRestOut))
		return aResult

	# the income (CARD_INCOME) or the expenses (CARD_EXPENSES) by source; a click on a source splits it up (by colony, good or partner)
	def drawSourcesCard(self, iCard, iX, iY, iW, iH):
		self.aRowIds[iCard] = []
		iSide = 0
		cColor = self.greenColor()
		szTitle = localText.getText("TXT_KEY_WTP_BS_CH_INCOME", ())
		if iCard == CARD_EXPENSES:
			iSide = 1
			cColor = self.redColor()
			szTitle = localText.getText("TXT_KEY_WTP_BS_CH_EXPENSES", ())
		if self.aCardSel[iCard] is not None:
			self.drawKindSplitCard(iCard, self.aCardSel[iCard], iSide, cColor, iX, iY, iW, iH)
			return
		self.addCard(szTitle, iX, iY, iW, iH)
		self.addPeriodNote(iX, iY, iW, iH)
		self.addLabel(u"<font=1>" + localText.getText("TXT_KEY_WTP_BS_HINT_ROWS", ()) + u"</font>", iX + iW - 12, iY + 12, CvUtil.FONT_RIGHT_JUSTIFY, 300, 24)
		aSorted = []
		iSum = 0
		for iKind in self.dKinds.keys():
			iValue = self.dKinds[iKind][iSide]
			if iValue > 0:
				aSorted.append((iValue, iKind))
				iSum += iValue
		aSorted.sort()
		aSorted.reverse()
		if len(aSorted) == 0:
			self.addText(u"<font=2>" + localText.getText("TXT_KEY_WTP_BS_NONE", ()) + u"</font>", iX + 12, iY + 50, iW - 24, 60)
			return
		aBars = []
		for (iValue, iKind) in aSorted:
			szFigure = self.groupDigits(iValue) + self.gold() + u" <font=1>(%d%%)</font>" % (100 * iValue / max(1, iSum))
			aBars.append((self.cut(self.kindName(iKind), 30), iValue, [(iValue, cColor)], szFigure))
		aShown = self.drawPagedRows(iCard, aBars, iX, iY, iW, iH, 44)
		self.addRowButtons(iCard, [tRow[1] for tRow in aSorted], aShown, iX, iY, iW, 44)

	# one source split up (by colony, good or partner: the tabs below the title), the income (iSide 0) or the expenses (1) as the card of the list; a click on the rows or
	# on the title goes back to the sources. The gold of the source without a key of this way (e.g. the units bought in Europe have no colony) is the last row
	def drawKindSplitCard(self, iCard, iKind, iSide, cColor, iX, iY, iW, iH):
		aDims = self.getDims(iKind)
		iDim = self.aCardDim[iCard]
		if len(aDims) > 0 and not iDim in aDims:
			iDim = aDims[0]
			self.aCardDim[iCard] = iDim
		self.addCard(self.dimTitle(iDim, self.kindName(iKind), iKind), iX, iY, iW, iH)
		self.addPeriodNote(iX, iY, iW, iH)
		self.addLabel(u"<font=1>" + localText.getText("TXT_KEY_WTP_BS_HINT_BACK", ()) + u"</font>", iX + iW - 12, iY + 12, CvUtil.FONT_RIGHT_JUSTIFY, 240, 24)
		aBars = []
		if len(aDims) > 0:
			for (iKey, iIn, iOut) in self.getKindSplit(iKind, iDim):
				iValue = [iIn, iOut][iSide]
				if iValue > 0:
					aBars.append((self.cut(self.keyName(iDim, iKey, iKind, iValue * (1 - iSide), iValue * iSide), 28), iValue, [(iValue, cColor)], self.groupDigits(iValue) + self.gold()))
		iShown = 0
		if len(aBars) == 0:
			self.addText(u"<font=2>" + localText.getText("TXT_KEY_WTP_BS_NO_SPLIT", ()) + u"</font>", iX + 12, iY + 72, iW - 24, 60)
		else:
			aShown = self.drawPagedRows(iCard, aBars, iX, iY, iW, iH, 68)
			iShown = len(aShown)
		self.addBackButton(iCard, iShown, iX, iY, iW, iH, 66)
		# the tabs after the button of the back (the button does not cover their line)
		self.drawTabs(iCard, aDims, iDim, iX + 14, iY + 36)

	# the gold by colony (CARD_COLONIES) or by partner (CARD_PARTNERS), all sources together: the income (green) and the expenses (red) in one bar, the figure is the balance;
	# a click on a row shows that colony or partner by source
	def drawPlacesCard(self, iCard, iX, iY, iW, iH):
		self.aRowIds[iCard] = []
		iDim = DIM_COLONY
		szTitle = localText.getText("TXT_KEY_WTP_BS_CH_COLONIES", ())
		if iCard == CARD_PARTNERS:
			iDim = DIM_PARTNER
			szTitle = localText.getText("TXT_KEY_WTP_BS_CH_PARTNERS", ())
		if self.aCardSel[iCard] is not None:
			self.drawPlaceBySourceCard(iCard, iDim, self.aCardSel[iCard], iX, iY, iW, iH)
			return
		self.addCard(szTitle, iX, iY, iW, iH)
		self.addPeriodNote(iX, iY, iW, iH)
		self.addLabel(u"<font=1>" + localText.getText("TXT_KEY_WTP_BS_HINT_ROWS_SOURCES", ()) + u"</font>", iX + iW - 12, iY + 12, CvUtil.FONT_RIGHT_JUSTIFY, 300, 24)
		cGreen = self.greenColor()
		cRed = self.redColor()
		self.addLabel(u"<font=2>" + self.getLegend([cGreen, cRed], [localText.getText("TXT_KEY_WTP_BS_KPI_INCOME", ()), localText.getText("TXT_KEY_WTP_BS_KPI_EXPENSES", ())]) + u"</font>", iX + 12, iY + 36)
		dSums = {}
		for (iKind, iKey, iIn, iOut) in self.dSplit.get(iDim, []):
			aOld = dSums.get(iKey, [0, 0])
			dSums[iKey] = [aOld[0] + iIn, aOld[1] + iOut]
		aSorted = []
		for iKey in dSums.keys():
			(iIn, iOut) = dSums[iKey]
			if iIn + iOut > 0:
				aSorted.append((iIn + iOut, iKey, iIn, iOut))
		aSorted.sort()
		aSorted.reverse()
		if len(aSorted) == 0:
			self.addText(u"<font=2>" + localText.getText("TXT_KEY_WTP_BS_NONE", ()) + u"</font>", iX + 12, iY + 72, iW - 24, 60)
			return
		cHighlight = self.getColor("COLOR_HIGHLIGHT_TEXT", "COLOR_YELLOW")
		aBars = []
		bOwnScale = False
		for (iSum, iKey, iIn, iOut) in aSorted:
			szLabel = self.cut(self.keyName(iDim, iKey), 26)
			if iDim == DIM_COLONY and iKey == self.iCity:
				szLabel = self.colorTag(cHighlight) + szLabel + u"</color>"
			szFigure = self.colorTag(self.netColor(iIn - iOut)) + self.signed(iIn - iOut) + u"</color>" + self.gold()
			# (user 2026-12-22) the king is the biggest partner by far: his bar has a scale of its own (full width), so that the bars of the others can be read
			bKing = False
			if iDim == DIM_PARTNER and iKey != PARTNER_PORT_ROYAL:
				try:
					bKing = gc.getPlayer(iKey).isEurope()
				except:
					bKing = False
			if bKing:
				bOwnScale = True
			aBars.append((szLabel, iSum, [(iIn, cGreen), (iOut, cRed)], szFigure, bKing))
		if bOwnScale:
			self.addLabel(u"<font=1>" + self.colorTag(self.getColor("COLOR_GREY", "COLOR_WHITE")) + localText.getText("TXT_KEY_WTP_BS_KING_SCALE", ()) + u"</color></font>", iX + 190, iY + 38, CvUtil.FONT_LEFT_JUSTIFY, iW - 200, 24)
		aShown = self.drawPagedRows(iCard, aBars, iX, iY, iW, iH, 68)
		self.addRowButtons(iCard, [tRow[1] for tRow in aSorted], aShown, iX, iY, iW, 68)

	# one colony or partner by source: the income and the expenses of each source in one bar, the figure is the balance; a click goes back
	def drawPlaceBySourceCard(self, iCard, iDim, iKey, iX, iY, iW, iH):
		self.addCard(localText.getText("TXT_KEY_WTP_BS_CH_BY_SOURCE", (self.cut(self.keyName(iDim, iKey), 24),)), iX, iY, iW, iH)
		self.addPeriodNote(iX, iY, iW, iH)
		self.addLabel(u"<font=1>" + localText.getText("TXT_KEY_WTP_BS_HINT_BACK", ()) + u"</font>", iX + iW - 12, iY + 12, CvUtil.FONT_RIGHT_JUSTIFY, 240, 24)
		cGreen = self.greenColor()
		cRed = self.redColor()
		self.addLabel(u"<font=2>" + self.getLegend([cGreen, cRed], [localText.getText("TXT_KEY_WTP_BS_KPI_INCOME", ()), localText.getText("TXT_KEY_WTP_BS_KPI_EXPENSES", ())]) + u"</font>", iX + 12, iY + 36)
		aSorted = []
		for (iKind, iSplitKey, iIn, iOut) in self.dSplit.get(iDim, []):
			if iSplitKey == iKey and iIn + iOut > 0:
				aSorted.append((iIn + iOut, iKind, iIn, iOut))
		aSorted.sort()
		aSorted.reverse()
		aBars = []
		for (iSum, iKind, iIn, iOut) in aSorted:
			szFigure = self.colorTag(self.netColor(iIn - iOut)) + self.signed(iIn - iOut) + u"</color>" + self.gold()
			aBars.append((self.cut(self.kindName(iKind), 30), iSum, [(iIn, cGreen), (iOut, cRed)], szFigure))
		iShown = 0
		if len(aBars) == 0:
			self.addText(u"<font=2>" + localText.getText("TXT_KEY_WTP_BS_NONE", ()) + u"</font>", iX + 12, iY + 72, iW - 24, 60)
		else:
			iShown = len(self.drawPagedRows(iCard, aBars, iX, iY, iW, iH, 68))
		self.addBackButton(iCard, iShown, iX, iY, iW, iH, 66)

	# --- the table ---

	def getTableColumns(self, szFirst):
		return [szFirst, "TXT_KEY_WTP_BS_COL_INCOME", "TXT_KEY_WTP_BS_COL_EXPENSES", "TXT_KEY_WTP_BS_COL_NET", "TXT_KEY_WTP_BS_COL_SHARE_IN", "TXT_KEY_WTP_BS_COL_SHARE_OUT", "TXT_KEY_WTP_BS_COL_PER_TURN"]

	# one row of a table: the name, income, expenses, the balance, the shares of all income and expenses, the balance per turn
	def addLedgerRow(self, szTable, szName, iIn, iOut, iAllIn, iAllOut, iTurns):
		screen = self.getScreen()
		iRow = screen.appendTableRow(szTable)
		screen.setTableText(szTable, 0, iRow, u"<font=2>" + szName + u"</font>", "", WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_LEFT_JUSTIFY)
		aCells = []
		aCells.append((iIn, self.greenColor(), self.groupDigits(iIn)))
		aCells.append((iOut, self.redColor(), self.groupDigits(iOut)))
		aCells.append((iIn - iOut, self.netColor(iIn - iOut), self.signed(iIn - iOut)))
		aCells.append((iIn, None, u"%d%%" % (100 * iIn / max(1, iAllIn))))
		aCells.append((iOut, None, u"%d%%" % (100 * iOut / max(1, iAllOut))))
		aCells.append((iIn - iOut, self.netColor(iIn - iOut), self.signed(self.perTurn(iIn - iOut, iTurns))))
		for i in range(len(aCells)):
			(iValue, cColor, szText) = aCells[i]
			szCell = u""
			if iValue != 0:
				szCell = szText
				if cColor is not None:
					szCell = self.colorTag(cColor) + szText + u"</color>"
			screen.setTableText(szTable, 1 + i, iRow, u"<font=2>" + szCell + u"</font>", "", WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_RIGHT_JUSTIFY)

	# the table of all sources (sorted by the gold, income and expenses together, until a click on a header sorts it by that column); a click on a row shows its curve, a
	# double click (or Shift + click) splits it up (drawSplitTable)
	def drawTableCard(self, iX, iY, iW, iH):
		if self.iTableKind >= 0:
			self.drawSplitTable(iX, iY, iW, iH)
			return
		self.addCard(localText.getText("TXT_KEY_WTP_BS_CH_TABLE", ()), iX, iY, iW, iH)
		self.addLabel(u"<font=1>" + localText.getText("TXT_KEY_WTP_BS_HINT_TABLE", ()) + u"</font>", iX + iW - 12, iY + 12, CvUtil.FONT_RIGHT_JUSTIFY, 520, 24)
		screen = self.getScreen()
		szTable = self.newName("MSTable")
		aColumns = self.getTableColumns("TXT_KEY_WTP_BS_COL_KIND")
		iTableW = iW - 24
		self.addPeriodNote(iX, iY, iW, iH) # (below the table: the period; the table itself is made by addTableColumns)
		self.addTableColumns(szTable, aColumns, iX, iY, iTableW, iH - 76, True)
		(iAllIn, iAllOut) = self.sumInOut(self.dKinds)
		iTurns = self.countTurns(self.getViewTurns())
		aRows = []
		for iKind in self.dKinds.keys():
			(iIn, iOut) = self.dKinds[iKind]
			if iIn == 0 and iOut == 0:
				continue
			aKeys = [iIn + iOut, self.kindName(iKind), iIn, iOut, iIn - iOut, iIn, iOut, iIn - iOut]
			# (the balance: the plus first and then the minus, each the biggest amount first; the other direction turns that round)
			aKeys[1 + SORT_COL_BALANCE] = (iIn - iOut >= 0, abs(iIn - iOut))
			if self.iSortCol < 0:
				aKey = aKeys[0]
			else:
				aKey = aKeys[1 + self.iSortCol]
			aRows.append((aKey, iIn + iOut, iKind))
		aRows.sort()
		if self.bSortDesc:
			aRows.reverse()
		self.aTableRows = []
		for (aKey, iSum, iKind) in aRows:
			self.aTableRows.append(iKind)
			(iIn, iOut) = self.dKinds[iKind]
			szName = self.kindName(iKind)
			if iKind == self.iKind:
				szName = self.colorTag(self.getColor("COLOR_HIGHLIGHT_TEXT", "COLOR_YELLOW")) + szName + u"</color>"
			self.addLedgerRow(szTable, szName, iIn, iOut, iAllIn, iAllOut, iTurns)
		if len(aRows) == 0:
			self.addText(u"<font=2>" + localText.getText("TXT_KEY_WTP_BS_NONE", ()) + u"</font>", iX + 24, iY + 80, iW - 48, 60)

	# one source split up in the table (by colony, good or partner: the tabs in the line of the title), all colonies (the one of the dropdown is highlighted); a click on a
	# colony shows the curve of that colony, a double click (or Shift + click) or a click on the title goes back to the table of the sources
	def drawSplitTable(self, iX, iY, iW, iH):
		aDims = self.getDims(self.iTableKind)
		if len(aDims) > 0 and not self.iTableDim in aDims:
			self.iTableDim = aDims[0]
		iDim = self.iTableDim
		szTitle = self.dimTitle(iDim, self.kindName(self.iTableKind), self.iTableKind)
		self.addCard(szTitle, iX, iY, iW, iH)
		self.addLabel(u"<font=1>" + localText.getText("TXT_KEY_WTP_BS_HINT_TABLE_BACK", ()) + u"</font>", iX + iW - 12, iY + 12, CvUtil.FONT_RIGHT_JUSTIFY, 460, 24)
		screen = self.getScreen()
		# the title: back (only over the title, the tabs lie right of it)
		iTitleW = 40 + 9 * len(re.sub(u"<[^>]*>", u"", szTitle))
		screen.setButtonGFC(self.newName("MSTableBack"), u"", "", iX, iY, iTitleW, 34, WidgetTypes.WIDGET_GENERAL, BTN_TABLE_BACK, -1, ButtonStyles.BUTTON_STYLE_LABEL)
		self.drawTabs(2, aDims, iDim, iX + iTitleW + 20, iY + 10)
		szTable = self.newName("MSTable")
		aColumns = self.getTableColumns(self.dimColumn(iDim))
		iTableW = iW - 24
		self.addPeriodNote(iX, iY, iW, iH) # (below the table: the period; the table itself is made by addTableColumns)
		self.addTableColumns(szTable, aColumns, iX, iY, iTableW, iH - 76, False)
		aTotal = self.dKindsAll.get(self.iTableKind, [0, 0])
		iTurns = self.countTurns(self.getViewTurns())
		cHighlight = self.getColor("COLOR_HIGHLIGHT_TEXT", "COLOR_YELLOW")
		self.aTableRows = []
		aSplit = []
		if len(aDims) > 0:
			aSplit = self.getKindSplit(self.iTableKind, iDim)
		for (iKey, iIn, iOut) in aSplit:
			self.aTableRows.append(iKey)
			szName = self.keyName(iDim, iKey, self.iTableKind, iIn, iOut)
			if (iDim == DIM_COLONY and iKey >= 0 and (iKey == self.iCity or iKey == self.iCurveCity)):
				szName = self.colorTag(cHighlight) + szName + u"</color>"
			self.addLedgerRow(szTable, szName, iIn, iOut, aTotal[0], aTotal[1], iTurns)
		if len(aSplit) == 0:
			self.addText(u"<font=2>" + localText.getText("TXT_KEY_WTP_BS_NO_SPLIT", ()) + u"</font>", iX + 24, iY + 80, iW - 48, 60)

	# --- input ---

	def handleInput(self, inputClass):
		if inputClass.getNotifyCode() == NotifyCode.NOTIFY_CHARACTER:
			if inputClass.getData() == int(InputTypes.KB_ESCAPE):
				self.getScreen().hideScreen()
				return 1
			return 0
		if inputClass.getNotifyCode() == NotifyCode.NOTIFY_LISTBOX_ITEM_SELECTED:
			if inputClass.getFunctionName() == "MSCity":
				screen = self.getScreen()
				self.iCity = screen.getPullDownData("MSCity", screen.getSelectedPullDownID("MSCity"))
				self.iCurveCity = -1
				self.readData()
				self.drawDashboard()
				return 1
			if inputClass.getFunctionName()[:7] == "MSTable":
				# a click on a row of the table (the game cuts the digits off the end of the name of a widget in its events; the row is reported in the mouse Y)
				iRow = inputClass.getMouseY()
				bShift = (inputClass.getFlags() & MouseFlags.MOUSE_RBUTTONUP) or CyInterface().shiftKey() # (the game reports no right click of a table)
				fNow = time.clock() # (not time.time(): it does not advance between the frames of the game)
				if iRow < 0 or iRow >= len(self.aTableRows):
					return 1
				iId = self.aTableRows[iRow]
				bDouble = (iId == self.tLastTableClick[0] and fNow - self.tLastTableClick[1] < 0.5)
				if self.iTableKind >= 0:
					# the source split up: Shift + click or a double click goes back to the sources, a click on a colony shows its curve (the first click of a double click
					# already shows it, the second one goes back and shows the curve of the source again)
					if bShift or bDouble:
						self.tLastTableClick = (None, 0.0)
						if bDouble:
							self.iCurveCity = -1
						self.iTableKind = -1
					else:
						self.tLastTableClick = (iId, fNow)
						if self.iTableDim == DIM_COLONY and iId >= 0:
							self.iCurveCity = iId
							self.iKind = -1
					self.drawDashboard()
					return 1
				if bShift or bDouble:
					# Shift + click or a double click (two clicks on the same row within half a second): this source split up
					self.tLastTableClick = (None, 0.0)
					self.iTableKind = iId
					self.drawDashboard()
					return 1
				self.tLastTableClick = (iId, fNow)
				self.iKind = iId
				self.iCurveCity = -1
				self.keepPeriod() # (the chosen period stays; the whole game becomes the last 20 turns: the view and the tiles follow, as in the window of the markets)
				self.drawDashboard()
				return 1
		elif inputClass.getNotifyCode() == NotifyCode.NOTIFY_CLICKED:
			if inputClass.getButtonType() != WidgetTypes.WIDGET_GENERAL:
				return 0
			iData = inputClass.getData1()
			if iData == BTN_EXIT:
				self.getScreen().hideScreen()
				return 1
			elif iData >= BTN_KPI and iData < BTN_KPI + NUM_KPI:
				iTile = iData - BTN_KPI
				if inputClass.getFlags() & MouseFlags.MOUSE_RBUTTONUP:
					self.aKpiWindow[iTile] = 0 # (right click: back to the view)
				else:
					self.aKpiWindow[iTile] = (self.aKpiWindow[iTile] + 1) % len(KPI_WINDOWS)
				self.drawDashboard()
				return 1
			elif iData >= BTN_CARD_ROW and iData < BTN_CARD_ROW + 100 * NUM_CARDS:
				iCard = (iData - BTN_CARD_ROW) / 100
				iRow = (iData - BTN_CARD_ROW) % 100
				if iRow < len(self.aRowIds[iCard]):
					self.aCardSel[iCard] = self.aRowIds[iCard][iRow]
					self.aPage[iCard] = 0
					self.drawDashboard()
				return 1
			elif iData >= BTN_CARD_BACK and iData < BTN_CARD_BACK + NUM_CARDS:
				iCard = iData - BTN_CARD_BACK
				self.aCardSel[iCard] = None
				self.aPage[iCard] = 0
				self.drawDashboard()
				return 1
			elif iData >= BTN_TAB and iData < BTN_TAB + 9:
				iPlace = (iData - BTN_TAB) / 3
				iDim = (iData - BTN_TAB) % 3
				if iPlace < 2:
					self.aCardDim[iPlace] = iDim
					self.aPage[iPlace] = 0
				else:
					self.iTableDim = iDim
				self.drawDashboard()
				return 1
			elif iData >= BTN_PAGE and iData < BTN_PAGE + 2 * NUM_CARDS:
				iCard = (iData - BTN_PAGE) / 2
				iStep = (iData - BTN_PAGE) % 2
				self.aPage[iCard] = (self.aPage[iCard] + 2 * iStep - 1) % max(1, self.aPages[iCard])
				self.drawDashboard()
				return 1
			elif iData >= BTN_SORT and iData < BTN_SORT + 20:
				# a click on the header of a column (right click: the standard sorting): the same column turns the direction, another one starts with the biggest first (the
				# names with A first)
				iCol = iData - BTN_SORT
				if inputClass.getFlags() & MouseFlags.MOUSE_RBUTTONUP:
					self.iSortCol = SORT_COL_BALANCE
					self.bSortDesc = True
				elif iCol == self.iSortCol:
					self.bSortDesc = not self.bSortDesc
				else:
					self.iSortCol = iCol
					self.bSortDesc = (iCol != 0)
				self.drawDashboard()
				return 1
			elif iData == BTN_TABLE_BACK:
				self.iTableKind = -1
				self.drawDashboard()
				return 1
			elif iData == BTN_CURVE_BACK:
				self.iKind = -1
				self.iCurveCity = -1
				self.drawDashboard()
				return 1
			elif iData == BTN_TREASURY:
				self.bShowTreasury = not self.bShowTreasury
				self.drawDashboard()
				return 1
			elif iData == BTN_CHART and CyInterface().shiftKey():
				# Shift + click: the start, then the end of a range of turns; the figures and all tiles that were not stepped follow it
				self.rangeShiftClick()
				self.drawDashboard()
				return 1
			elif iData == BTN_CHART:
				# a click on the curve steps the period like the button of the view (right click: the whole game): the view, its text and all tiles follow
				self.setView(CvTroLook.nextPeriod(self.iChartWin, inputClass.getFlags() & MouseFlags.MOUSE_RBUTTONUP))
				self.drawDashboard()
				return 1
			elif iData == CvMarketStatsScreen.BTN_EXPORT:
				self.exportXlsx()
				return 1
			elif iData == BTN_VIEW:
				self.setView(CvTroLook.nextPeriod(self.iView, inputClass.getFlags() & MouseFlags.MOUSE_RBUTTONUP))
				self.drawDashboard()
				return 1
		return 0

	# sets the period of the view (see CvMarketStatsScreen.setView): the curve, the button of the view, the figures and all tiles take it
	def setView(self, iView):
		self.clearRange()
		self.iView = iView
		self.iChartWin = iView
		self.aKpiWindow = [0] * NUM_KPI
		self.drawViewButton()
		self.readData()

	# closing: back to the Large Logistics Manager when it opened this screen (it opens again with the state it had, see CvTransportRoutesOverview.g_Restore)
	def onClose(self):
		global g_FromTRM
		self.aWidgets = []
		self.tLineChart = None
		if g_FromTRM:
			g_FromTRM = False
			try:
				popupInfo = CyPopupInfo()
				popupInfo.setButtonPopupType(ButtonPopupTypes.BUTTONPOPUP_PYTHON_SCREEN)
				popupInfo.setText(u"showTransportRoutesOverview")
				popupInfo.addPopup(gc.getGame().getActivePlayer())
			except:
				pass
		return 0
