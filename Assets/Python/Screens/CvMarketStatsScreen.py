## WTP: Markets and custom houses: what the colonies of the player sold on their markets (to the colonists), by their custom houses, the surplus of the warehouse
## that was sold without a custom house and the surplus that was lost. A dashboard: tiles with the key figures, a curve of the gold over the turns, rankings of the
## colonies and the goods, a table of all goods and the shares. Opened from the Large Logistics Manager (button on its left side) over it: closing it (exit or Esc)
## shows the manager again, which stayed open below.
## The figures come from the DLL (CvCity::getMarketStat, CyCity.getMarketStatsData / getMarketHistoryData); they are counted since the version that brought them.

from CvPythonExtensions import *
import CvUtil
import CvScreenEnums
import CvTroLook
import re
import time

gc = CyGlobalContext()
localText = CyTranslator()
ArtFileMgr = CyArtFileMgr()

BTN_EXIT = 40001
BTN_VIEW = 40002
BTN_EXPORT = 40007 # the button "Export" (Excel file): the window of the markets, of the growth and of the balance
BTN_GOOD_BACK = 40004 # the title of the curve of one good: the click goes back to the curve of all goods
BTN_TABLE_BACK = 40005 # the title of the table of one good by colony: the click goes back to the table of the goods
BTN_TREASURY = 40006 # the caption of the treasury in the curve of the gold: a click shows or hides the treasury
BTN_CHART = 40003 # the curve: a click steps the period (the market window: the same as the button of the view; the growth window: the period of its own curve)
BTN_KPI = 40050 # + the number of the tile
BTN_SORT = 40100 # + the column of the table of the goods
BTN_GOODS = 40200 # the title of the card of the best goods: switches between the gold and the amount
BTN_LOST_BACK = 40299 # the card of the lost goods in the view of one good: a click goes back to the goods
BTN_LOST = 40300 # + the row of the card of the lost goods: a click shows that good by colony
BTN_COLONIES = 40201 # the same for the card of the best colonies
BTN_GOODS_BACK = 40298 # the card of the best goods in the view of one good: a click below the title goes back to the goods
BTN_GOODS_ROW = 40400 # + the row of the card of the best goods: a click shows that good by colony
BTN_COLONIES_BACK = 40297 # the card of the best colonies in the view of one colony: a click below the title goes back to the colonies
BTN_COLONIES_ROW = 40500 # + the row of the card of the best colonies: a click shows that colony by good
BTN_PAGE = 40600 # + 2 * the list (PAGE_...) + 0 (the page before) or 1 (the next page)
# the lists with pages (self.aPage)
PAGE_COLONIES = 0
PAGE_GOODS = 1
PAGE_LOST = 2
NUM_PAGES = 3

# the numbers per good of CyCity.getMarketStatsData (CvCity::MarketStats)
MS_MARKET_AMOUNT = 0
MS_MARKET_GOLD = 1
MS_CUSTOM_AMOUNT = 2
MS_CUSTOM_GOLD = 3
MS_CUSTOM_AFRICA_GOLD = 4
MS_SURPLUS_AMOUNT = 5
MS_SURPLUS_GOLD = 6
MS_LOST_AMOUNT = 7
MS_LOST_VALUE = 8
NUM_MS = 9
# the numbers of a block of the history (CvCity::MSH_...): gold of the market, of the custom house, of the overflow sold, value lost
NUM_MSH = 4
NUM_MSA = 4 # the same for the amounts of goods (CvCity::MSA_...): market, custom house, overflow sold, lost
KPI_WINDOWS = (0, 20, 40, 60, 100) # the turns that a click on a tile steps through (0: the view as it is chosen above)
KIND_ADMINISTRATION = 20 # the administration costs of the colonies in the ledger of the treasury (WTP_LEDGER_ADMINISTRATION of the DLL)
VIEW_WINDOWS = CvTroLook.PERIODS # the periods of the view (the button above): the whole game, or the last turns (the DLL counts them in blocks of VIEW_BLOCK turns: the period starts at a block)
VIEW_BLOCK = 10 # WTP_STATS_RECENT_BLOCK of the DLL
HISTORY_BLOCK = 1 # turns per block of the history (WTP_STATS_HISTORY_BLOCK of the DLL: one entry per turn, up to 300 turns)
THICK_LINE_MAX = 100 # up to this number of points a curve is drawn three times (thicker), beyond that once (up to 300 points x 3 lines per curve would be too many widgets)

# set by the Large Logistics Manager when it had to close for this screen (see CvTransportRoutesOverview.openMarkets): closing this screen opens the manager again
g_FromTRM = False

class CvMarketStatsScreen:
	# a range of turns chosen with two Shift + clicks on the curve (first and last turn, None: the period of the view / curve) and the turn of the first click while the
	# range is chosen (-1: none). The range replaces the period for the curve and all tiles that follow the view (the growth window uses the same); the DLL counts the
	# figures per good of the market in blocks of VIEW_BLOCK turns, so these follow the range in blocks
	tRange = None
	iRangePick = -1

	"Markets and custom houses of the colonies (dashboard)"

	def __init__(self):
		self.SCREEN_NAME = "MarketStatsScreen"
		self.MARGIN = 16
		self.EXPORT_W = 200 # (the narrow button "Export to Excel" at the right edge of the filter row, 1440p)
		self.GAP = 12
		self.aWidgets = []
		self.iWidget = 0
		self.tLineChart = None

	def getScreen(self):
		return CyGInterfaceScreen(self.SCREEN_NAME, CvScreenEnums.MARKET_STATS_SCREEN)

	def interfaceScreen(self):
		screen = self.getScreen()
		if screen.isActive():
			return
		self.player = gc.getPlayer(gc.getGame().getActivePlayer())
		self.iHoverRight = -1 # right edge of the text under the cursor over the curve: -1 the right edge of the curve; the card of a curve with a hint at its right edge (growth window) sets it left of the hint
		self.iView = 0 # the period of the view: the number in VIEW_WINDOWS
		self.iGood = -1 # the good of the curve (a click on a row of the table chooses it), -1: the curve of the gold of all sources
		self.iGoodCity = -1 # the curve of the good is the one of this colony (a click on a colony of the table by colony), -1: of the chosen colonies
		self.iTableGood = -1 # the table of the goods: the good that is shown by colony (Shift + click, right click or double click on its row), -1: the table of the goods
		self.tLastTableClick = (None, 0.0) # the last click on a row of the table of the goods: (good, time), for the double click
		self.bGoodCurve = False # the curve that is shown now is the one of a good (no treasury in the text under the cursor)
		self.aTableRows = [] # the goods of the rows of the table of the goods (the click on a row)
		self.iLostGood = -1 # the card of the lost goods: the good that is shown by colony (a click on its row), -1: the list of the goods
		self.aLostRows = [] # the goods of the rows of the card of the lost goods
		self.iBestGood = -1 # the card of the best goods: the good that is shown by colony (a click on its row), -1: the list of the goods
		self.aBestRows = [] # the goods of the rows of the card of the best goods
		self.iBestCity = -1 # the card of the best colonies: the colony that is shown by good (a click on its row), -1: the list of the colonies
		self.aBestCityRows = [] # the colonies of the rows of the card of the best colonies
		self.bShowTreasury = True # the treasury is drawn in a band of its own above the curves of the gold (BTN_TREASURY hides it)
		self.iChartWin = 0 # the period of the curve: the number in CvTroLook.PERIODS (always the same as the view: the button of the view and a click on the curve set both, see setView)
		self.aChartColors = self.getSourceColors()
		self.aChartNames = self.getSourceNames()
		self.dUpkeep = {}
		self.dAdministration = {}
		self.aKpiWindow = [0] * 7 # per tile: the index in KPI_WINDOWS
		self.iSortCol = -1 # sorting of the table of the goods: column (-1: by the gold of the sales) and direction
		self.bSortDesc = True
		self.bGoodsAmount = False # card of the best goods: False: ranked by the gold, True: by the amount of goods
		self.bColoniesAmount = False # the same for the card of the best colonies
		self.iCity = -1 # -1: all colonies
		self.aPage = [0] * NUM_PAGES # the page of each list (PAGE_...) and the number of its pages
		self.aPages = [1] * NUM_PAGES
		self.iPageButton = BTN_PAGE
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
		# the cards: two rows of four units; the wide cards (the curve, the table) take two units
		self.iInnerW = self.XResolution - 2 * self.MARGIN
		self.iUnitW = (self.iInnerW - 3 * self.GAP) / 4
		self.iCardH = (self.EXIT_Y - 8 - self.CARDS_Y - self.GAP) / 2

		screen.setRenderInterfaceOnly(True)
		screen.setCloseOnEscape(False) # (Esc: handleInput, as the exit button)
		screen.showScreen(PopupStates.POPUPSTATE_IMMEDIATE, False)
		screen.setDimensions(0, 0, self.XResolution, self.YResolution)
		screen.showWindowBackground(False)
		screen.addPanel("MSBackground", u"", u"", True, False, 0, 0, self.XResolution, self.YResolution, PanelStyles.PANEL_STYLE_MAIN, WidgetTypes.WIDGET_GENERAL, -1, -1)
		screen.setLabelAt("MSTitle", "MSBackground", u"<font=4b>" + CvTroLook.titleWithTurn(localText, "TXT_KEY_WTP_MS_TITLE", gc.getGame().getGameTurn()) + u"</font>", CvUtil.FONT_CENTER_JUSTIFY, self.XResolution / 2, 26, 0, FontTypes.TITLE_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)
		szExit = u"<font=3b>" + localText.getText("TXT_KEY_PEDIA_SCREEN_EXIT", ()).upper() + u"</font>"
		screen.setButtonGFC("MSExit", szExit, "", self.MARGIN, self.EXIT_Y, self.XResolution - 2 * self.MARGIN, 30, WidgetTypes.WIDGET_GENERAL, BTN_EXIT, -1, ButtonStyles.BUTTON_STYLE_STANDARD)

		self.readCities()
		self.drawFilters()
		self.readData()
		self.drawDashboard()
		return 0

	# --- the data ---

	# the colonies of the player by name (the dropdowns of all windows of the manager). Also the text of the dropdown: the name and the buildings that matter here (the best
	# market, the best custom house; the names of the buildings come from the game, so they are translated already)
	def readCities(self):
		self.aCities = []
		self.dCityLabel = {}
		aSorted = []
		aMarkets = self.getBuildingIds(("BUILDING_MARKET", "BUILDING_TOWN_MARKET", "BUILDING_CENTRAL_CITY_MARKET"))
		aCustoms = self.getBuildingIds(("BUILDING_CUSTOM_HOUSE", "BUILDING_CUSTOM_OFFICE"))
		(pCity, iter) = self.player.firstCity(False)
		while pCity:
			aBuildings = []
			for aIds in (aMarkets, aCustoms):
				iBest = -1
				for iBuilding in aIds: # the list runs from the smallest to the biggest building
					if pCity.isHasBuilding(iBuilding):
						iBest = iBuilding
				if iBest >= 0:
					aBuildings.append(gc.getBuildingInfo(iBest).getDescription())
			szLabel = pCity.getName()
			if len(aBuildings) > 0:
				szLabel += u" (" + u", ".join(aBuildings) + u")"
			self.dCityLabel[pCity.getID()] = szLabel
			aSorted.append((pCity.getName(), pCity.getID()))
			(pCity, iter) = self.player.nextCity(iter, False)
		aSorted.sort()
		for (szName, iCity) in aSorted:
			self.aCities.append((szName, iCity))

	# the ids of the buildings of the list (the ones that this game does not know are left out)
	def getBuildingIds(self, aNames):
		aIds = []
		for szName in aNames:
			iBuilding = gc.getInfoTypeForString(szName)
			if iBuilding >= 0:
				aIds.append(iBuilding)
		return aIds

	# the numbers per good of a colony for the last iWindow turns (0: the whole game): good -> the NUM_MS numbers
	def readStatsWindow(self, pCity, iWindow):
		dYields = {}
		for szLine in pCity.getMarketStatsData(iWindow).split(u"\n"):
			aParts = szLine.split(u"\t")
			if len(aParts) < 1 + NUM_MS:
				continue
			try:
				dYields[int(aParts[0])] = [int(x) for x in aParts[1:1 + NUM_MS]]
			except:
				pass
		return dYields

	# the numbers per good of a colony in the chosen range of turns: what the DLL counts since the start of the range minus what it counts since its end (both in the
	# blocks of the DLL, so the range is rounded to them)
	def readStatsRange(self, pCity):
		iNow = gc.getGame().getGameTurn()
		dFrom = self.readStatsWindow(pCity, max(1, iNow - self.tRange[0]))
		dTo = {}
		if iNow - self.tRange[1] > 0:
			dTo = self.readStatsWindow(pCity, iNow - self.tRange[1])
		dYields = {}
		for iYield in dFrom.keys():
			aTo = dTo.get(iYield, [0] * NUM_MS)
			dYields[iYield] = [max(0, dFrom[iYield][i] - aTo[i]) for i in range(NUM_MS)]
		return dYields

	def readData(self):
		# per colony: good -> the NUM_MS numbers (in the view that is chosen), and the history: start turn of the block -> the NUM_MSH numbers
		self.dStats = {}
		self.dHistory = {}
		self.dAmtHistory = {}
		for (szName, iCity) in self.aCities:
			pCity = self.player.getCity(iCity)
			if pCity == None or pCity.isNone():
				continue
			if self.tRange is not None:
				dYields = self.readStatsRange(pCity)
			else:
				dYields = self.readStatsWindow(pCity, VIEW_WINDOWS[self.iView])
			self.dStats[iCity] = dYields
			dBlocks = {}
			for szLine in pCity.getMarketHistoryData().split(u"\n"):
				aParts = szLine.split(u"\t")
				if len(aParts) < 1 + NUM_MSH:
					continue
				try:
					dBlocks[int(aParts[0])] = [int(x) for x in aParts[1:1 + NUM_MSH]]
				except:
					pass
			self.dHistory[iCity] = dBlocks
			# the amounts of goods per block (own history of the DLL: older saves have it from the version on that brought it)
			dAmounts = {}
			try:
				for szLine in pCity.getMarketAmountHistoryData().split(u"\n"):
					aParts = szLine.split(u"\t")
					if len(aParts) < 1 + NUM_MSA:
						continue
					try:
						dAmounts[int(aParts[0])] = [int(x) for x in aParts[1:1 + NUM_MSA]]
					except:
						pass
			except:
				pass
			self.dAmtHistory[iCity] = dAmounts
		self.readGoldHistory()
		self.readUpkeepHistory()

	# the treasury of the player at the end of the blocks of 5 turns (start turn of the block -> gold; the DLL records it from the version with the history on;
	# older blocks are missing). It belongs to the player, so the dropdown of the colonies does not change it
	def readGoldHistory(self):
		self.dGold = {}
		# the treasury turn by turn (the curve): turn -> gold; empty with a DLL or a save without it (then the curve follows the blocks)
		self.dGoldTurn = {}
		try:
			for szLine in self.player.getGoldTurnData().split(u"\n"):
				aParts = szLine.split(u"\t")
				if len(aParts) < 2:
					continue
				try:
					iGold = int(aParts[1])
					if iGold > 0:
						self.dGoldTurn[int(aParts[0])] = iGold
				except:
					pass
		except:
			self.dGoldTurn = {}
		try:
			for szLine in self.player.getGoldHistoryData().split(u"\n"):
				aParts = szLine.split(u"\t")
				if len(aParts) < 2:
					continue
				try:
					iGold = int(aParts[1])
					if iGold > 0:
						self.dGold[int(aParts[0])] = iGold
				except:
					pass
		except:
			self.dGold = {}

	# the military upkeep that the player paid per block: start turn -> [gold, units (summed over the turns), turns]; belongs to the player like the treasury
	def readUpkeepHistory(self):
		self.dUpkeep = {}
		try:
			for szLine in self.player.getUpkeepHistoryData().split(u"\n"):
				aParts = szLine.split(u"\t")
				if len(aParts) < 4:
					continue
				try:
					if int(aParts[3]) > 0:
						self.dUpkeep[int(aParts[0])] = [int(aParts[1]), int(aParts[2]), int(aParts[3])]
				except:
					pass
		except:
			self.dUpkeep = {}
		# the administration costs of the colonies per turn (turn -> gold), from the ledger of the treasury (as the window of the balance)
		self.dAdministration = {}
		try:
			for szLine in self.player.getLedgerTurnData(-1).split(u"\n"):
				aParts = szLine.split(u"\t")
				if len(aParts) < 3 + 2 * KIND_ADMINISTRATION:
					continue
				try:
					if int(aParts[2 + 2 * KIND_ADMINISTRATION]) > 0:
						self.dAdministration[int(aParts[0])] = int(aParts[2 + 2 * KIND_ADMINISTRATION])
				except:
					pass
		except:
			self.dAdministration = {}

	# the colonies that the figures are about (the dropdown)
	def getChosenCities(self):
		if self.iCity >= 0:
			return [self.iCity]
		aIds = []
		for (szName, iCity) in self.aCities:
			aIds.append(iCity)
		return aIds

	# good -> the stock now in the warehouses of the chosen colonies (live: the history keeps the sales, not the stock)
	def getStockOfChosen(self):
		dStock = {}
		for iCity in self.getChosenCities():
			pCity = self.player.getCity(iCity)
			if pCity == None or pCity.isNone():
				continue
			for iYield in range(YieldTypes.NUM_YIELD_TYPES):
				iAmount = pCity.getYieldStored(iYield)
				if iAmount > 0:
					dStock[iYield] = dStock.get(iYield, 0) + iAmount
		return dStock

	# good -> the numbers added up over the chosen colonies
	def getYieldSums(self):
		dSums = {}
		for iCity in self.getChosenCities():
			dYields = self.dStats.get(iCity, {})
			for iYield in dYields.keys():
				if not dSums.has_key(iYield):
					dSums[iYield] = [0] * NUM_MS
				aValues = dYields[iYield]
				for i in range(NUM_MS):
					dSums[iYield][i] += aValues[i]
		return dSums

	# the history of the chosen colonies added up: a list of (start turn, numbers), oldest first; the last block is the one that runs now (left out by the curve)
	def getHistorySums(self):
		dSums = {}
		for iCity in self.getChosenCities():
			dBlocks = self.dHistory.get(iCity, {})
			for iTurn in dBlocks.keys():
				if not dSums.has_key(iTurn):
					dSums[iTurn] = [0] * NUM_MSH
				for i in range(NUM_MSH):
					dSums[iTurn][i] += dBlocks[iTurn][i]
		aTurns = dSums.keys()
		aTurns.sort()
		aResult = []
		for iTurn in aTurns:
			aResult.append((iTurn, dSums[iTurn]))
		return aResult

	# the amounts of goods per block for the chosen colonies: start turn -> [market, custom house, overflow sold, lost]; a block is only in the result when every chosen
	# colony that has gold for it has its amounts too (older saves lack them for the first blocks)
	def getAmountSums(self):
		dSums = {}
		dMissing = {}
		for iCity in self.getChosenCities():
			dAmounts = self.dAmtHistory.get(iCity, {})
			for iTurn in self.dHistory.get(iCity, {}).keys():
				if not dAmounts.has_key(iTurn):
					dMissing[iTurn] = True
					continue
				if not dSums.has_key(iTurn):
					dSums[iTurn] = [0] * NUM_MSA
				for i in range(NUM_MSA):
					dSums[iTurn][i] += dAmounts[iTurn][i]
		for iTurn in dMissing.keys():
			if dSums.has_key(iTurn):
				del dSums[iTurn]
		return dSums

	# --- helpers of the drawing ---

	def newName(self, szPrefix):
		self.iWidget += 1
		szName = szPrefix + str(self.iWidget)
		self.aWidgets.append(szName)
		return szName

	# the name of a line of a canvas (not a widget: it goes with its canvas)
	def newLineName(self, szPrefix):
		self.iWidget += 1
		return szPrefix + str(self.iWidget)

	def clearWidgets(self):
		screen = self.getScreen()
		for szName in self.aWidgets:
			try:
				screen.deleteWidget(szName)
			except:
				try:
					screen.hide(szName)
				except:
					pass
		self.aWidgets = []
		self.tLineChart = None
		self.iHoverBlock = -2

	def addText(self, szText, iX, iY, iW, iH, iJustify = None):
		if iJustify == None:
			iJustify = CvUtil.FONT_LEFT_JUSTIFY
		screen = self.getScreen()
		szName = self.newName("MSText")
		screen.addMultilineText(szName, szText, iX, iY, iW, iH, WidgetTypes.WIDGET_GENERAL, -1, -1, iJustify)
		screen.show(szName)
		return szName

	# a line of text at iX (left edge, right edge or center, by iJustify); a text box (not a label of the background) so that it lies above the cards that were
	# made before it. The box is high enough for one line of the font, a text that does not fit would get scroll arrows
	def addLabel(self, szText, iX, iY, iJustify = None, iW = 600, iH = 32):
		if iJustify == None:
			iJustify = CvUtil.FONT_LEFT_JUSTIFY
		iBoxX = iX
		if iJustify == CvUtil.FONT_RIGHT_JUSTIFY:
			iBoxX = iX - iW
		elif iJustify == CvUtil.FONT_CENTER_JUSTIFY:
			iBoxX = iX - iW / 2
		return self.addText(szText, iBoxX, iY, iW, iH, iJustify)

	def addCard(self, szTitle, iX, iY, iW, iH):
		screen = self.getScreen()
		szName = self.newName("MSCard")
		screen.addPanel(szName, u"", u"", False, False, iX, iY, iW, iH, PanelStyles.PANEL_STYLE_IN, WidgetTypes.WIDGET_GENERAL, -1, -1)
		screen.show(szName)
		if szTitle:
			self.addLabel(u"<font=3b>" + szTitle + u"</font>", iX + 12, iY + 8)

	# a bar of up to four pieces (shares of the whole width, in the order of the colors). The stacked bar of the game takes each piece from the space that is still
	# free, so the shares are converted
	def addBar(self, iX, iY, iW, iH, aFractions, aColors):
		screen = self.getScreen()
		szName = self.newName("MSBar")
		screen.addStackedBarGFC(szName, iX, iY, iW, iH, InfoBarTypes.NUM_INFOBAR_TYPES, WidgetTypes.WIDGET_GENERAL, -1, -1)
		aTypes = (InfoBarTypes.INFOBAR_STORED, InfoBarTypes.INFOBAR_RATE, InfoBarTypes.INFOBAR_RATE_EXTRA, InfoBarTypes.INFOBAR_EMPTY)
		cEmpty = self.getColor("COLOR_EMPTY", "COLOR_EMPTY")
		fUsed = 0.0
		for i in range(4):
			cColor = cEmpty
			fFraction = 0.0
			if i < len(aFractions):
				fFraction = max(0.0, min(1.0, aFractions[i]))
				cColor = aColors[i]
			screen.setStackedBarColors(szName, aTypes[i], cColor)
			fFree = 1.0 - fUsed
			fPercent = 0.0
			if fFree > 0.0001:
				fPercent = min(1.0, fFraction / fFree)
			screen.setBarPercentage(szName, aTypes[i], fPercent)
			fUsed += fFraction
		screen.show(szName)

	def getColor(self, szName, szFallback):
		iColor = getattr(ColorTypes, szName, None)
		if iColor is None:
			iColor = getattr(ColorTypes, szFallback)
		return iColor

	# the color tag of a text in the color of a ColorTypes (for the legends)
	def colorTag(self, iColor):
		try:
			kColor = gc.getColorInfo(int(iColor)).getColor()
			return u"<color=%d,%d,%d>" % (int(kColor.r * 255), int(kColor.g * 255), int(kColor.b * 255))
		except:
			return u"<color=255,255,255>"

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

	def gold(self):
		return u"%c" % gc.getSymbolID(FontSymbols.GOLD_CHAR)

	# the icon in the brackets of the title of a ranking: the coin (by the gold) or the small box of the trade goods (by the amount)
	def rankingIcon(self, bAmount):
		if bAmount:
			return u"%c" % gc.getYieldInfo(YieldTypes.YIELD_TRADE_GOODS).getChar()
		return self.gold()

	def yieldLabel(self, iYield):
		kYield = gc.getYieldInfo(iYield)
		return u"%c %s" % (kYield.getChar(), kYield.getDescription())

	# the colors of the four sources: market, custom house, overflow sold (warehouse overflow of colonies without a custom house), overflow lost
	def getSourceColors(self):
		return [self.getColor("COLOR_POSITIVE_TEXT", "COLOR_CITY_BLUE"), self.getColor("COLOR_WATER_TEXT", "COLOR_CITY_BLUE"), self.getColor("COLOR_YELLOW", "COLOR_CITY_BLUE"), self.getColor("COLOR_NEGATIVE_TEXT", "COLOR_EMPTY")]

	# the color of the curve and the tile of the running costs (military upkeep and administration costs)
	def getUpkeepColor(self):
		return self.getColor("COLOR_PLAYER_ORANGE", "COLOR_CYAN")

	def getSourceNames(self):
		return [localText.getText("TXT_KEY_WTP_MS_LEG_MARKET", ()), localText.getText("TXT_KEY_WTP_MS_LEG_CUSTOM", ()), localText.getText("TXT_KEY_WTP_MS_LEG_SURPLUS", ()), localText.getText("TXT_KEY_WTP_MS_LEG_LOST", ())]

	# a line of the legend: the names in their colors
	def getLegend(self, aColors, aNames):
		szText = u""
		for i in range(len(aNames)):
			if i > 0:
				szText += u"    "
			szText += self.colorTag(aColors[i]) + aNames[i] + u"</color>"
		return szText

	# --- the filters ---

	def drawFilters(self):
		screen = self.getScreen()
		iX = self.MARGIN
		iW = self.iUnitW
		screen.addDropDownBoxGFC("MSCity", iX, self.FILTER_Y, iW, WidgetTypes.WIDGET_GENERAL, -1, -1, FontTypes.GAME_FONT)
		screen.addPullDownString("MSCity", localText.getText("TXT_KEY_WTP_MS_ALL_COLONIES", ()), -1, -1, self.iCity == -1)
		for (szName, iCity) in self.aCities:
			screen.addPullDownString("MSCity", self.dCityLabel.get(iCity, szName), iCity, iCity, self.iCity == iCity)
		self.drawViewButton()
		self.drawExportButton()

	# the button "Export" right of the button of the view: the figures of the window as an Excel file (CvLlmExport); the file name appears right of it
	def drawExportButton(self):
		screen = self.getScreen()
		screen.setButtonGFC("MSExport", u"<font=2>" + localText.getText("TXT_KEY_WTP_XL_BUTTON", ()) + u"</font>", "", self.MARGIN + self.iInnerW - self.EXPORT_W, self.FILTER_Y - 2, self.EXPORT_W, 34,
			WidgetTypes.WIDGET_GENERAL, BTN_EXPORT, -1, ButtonStyles.BUTTON_STYLE_STANDARD)

	# the name of the file that was written (or the error) right of the button "Export", yellow (red for an error); it replaces the text of the balance window that stood there
	def showExportNote(self, szText, bError):
		screen = self.getScreen()
		for szName in ("MSExportNote", "MSSince"):
			try:
				screen.deleteWidget(szName)
			except:
				pass
		szColor = u"<color=255,255,0,255>"
		if bError:
			szColor = u"<color=255,90,90,255>"
		screen.addMultilineText("MSExportNote", u"<font=2>" + szColor + szText + u"</color></font>", self.MARGIN + 3 * (self.iUnitW + self.GAP), self.FILTER_Y - 4, self.iUnitW - self.EXPORT_W - self.GAP, 40, WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_LEFT_JUSTIFY)

	# the export of the window to an Excel file (each window has its own, see CvLlmExport)
	def exportXlsx(self):
		import CvLlmExport
		CvLlmExport.exportMarket(self)

	# the period of the cards with the lists and of the table (yellow, small, at the bottom left of the card): the figures are the sums of the turns of the view (since the turn
	# that the button of the view names: the DLL counts in blocks of VIEW_BLOCK turns; the whole game) or of a range chosen on the curve
	def addPeriodNote(self, iX, iY, iW, iH):
		if self.tRange is not None:
			szPeriod = localText.getText("TXT_KEY_WTP_MS_CARD_RANGE", (self.tRange[0], self.tRange[1]))
		elif self.iView > 0:
			szPeriod = localText.getText("TXT_KEY_WTP_MS_CARD_SINCE", (self.getViewStart(),))
		else:
			szPeriod = localText.getText("TXT_KEY_WTP_MS_CARD_ALL", ())
		self.addLabel(u"<font=1>" + self.colorTag(self.getColor("COLOR_YELLOW", "COLOR_CITY_BLUE")) + szPeriod + u"</color></font>", iX + 12, iY + iH - 26, None, self.noteWidth(iW), 22)

	# the width of the period note of a card: at 1080p the buttons of the pages stand right of it, the box of a text lies over a button and would take its clicks
	def noteWidth(self, iW):
		if self.is1080():
			return iW - 24 - 150
		return iW - 24

	# the turn from which the view of the last turns counts: the start of the block that lies the turns of the period before the block of now (as the DLL counts, see CvCity::getMarketSnapStat),
	# so the period covers its turns plus the part of the block that has passed
	def getViewStart(self):
		if self.iView <= 0:
			return 0
		return max(0, (gc.getGame().getGameTurn() / VIEW_BLOCK - VIEW_WINDOWS[self.iView] / VIEW_BLOCK) * VIEW_BLOCK)

	# sets the period of the view (the number in VIEW_WINDOWS): the curve, the text of the button of the view, the data and all tiles take it (the curve and the button of the
	# view are the higher level; the tiles can be stepped one by one afterwards)
	def setView(self, iView):
		self.clearRange()
		self.iView = iView
		self.iChartWin = iView
		self.aKpiWindow = [0] * 7
		self.drawViewButton()
		self.readData()

	# --- the range of turns (Shift + click twice on a curve) ---

	def clearRange(self):
		self.tRange = None
		self.iRangePick = -1

	# the line of the curve: the period, the chosen range, or the hint after the first click of a range
	def periodLabel(self):
		return CvTroLook.rangeText(localText, self.tRange, self.iRangePick, self.iChartWin)

	# the rows of a curve for the chosen range or the period of the curve
	def cutChart(self, aRows):
		if self.tRange is not None:
			return CvTroLook.cutRange(aRows, self.tRange)
		return CvTroLook.cutRows(aRows, self.iChartWin)

	# the turn under the cursor on the curve (the one that is drawn), -1 if there is no curve
	def getChartTurnAtCursor(self):
		if self.tLineChart == None:
			return -1
		(szCanvas, iX, iY, iW, iH, aBlocks) = self.tLineChart
		iBlocks = len(aBlocks)
		if iBlocks < 1:
			return -1
		iBlock = max(0, min(iBlocks - 1, ((gc.getGame().getCursorClientX() - iX) * (iBlocks - 1) + iW / 2) / max(1, iW)))
		return aBlocks[iBlock][0]

	# Shift + click on the curve: the first click marks the start, the second the end of the range (the same turn twice, or the click on the start again: no range); all
	# tiles that follow the view and the curve then take the range. The caller draws the window again
	def rangeShiftClick(self):
		iTurn = self.getChartTurnAtCursor()
		if iTurn < 0:
			return
		if self.iRangePick < 0:
			self.iRangePick = iTurn
			return
		iFirst = min(self.iRangePick, iTurn)
		iLast = max(self.iRangePick, iTurn)
		self.iRangePick = -1
		if iLast > iFirst:
			self.tRange = (iFirst, iLast)
		else:
			self.tRange = None
		self.aKpiWindow = [0] * len(self.aKpiWindow)
		self.readData()
		self.drawViewButton() # (its text names the range)

	# a click on a row of a table shows a curve of that row: the chosen period (or range) stays, the whole game becomes the last 20 turns (the view and the tiles follow)
	def keepPeriod(self):
		if self.tRange is None and self.iView == 0:
			self.setView(list(VIEW_WINDOWS).index(20))

	def drawViewButton(self):
		screen = self.getScreen()
		if self.tRange is not None:
			szText = localText.getText("TXT_KEY_WTP_MS_VIEW_RANGE", (self.tRange[0], self.tRange[1]))
		elif self.iView > 0:
			szText = localText.getText("TXT_KEY_WTP_MS_VIEW_RECENT", (self.getViewStart(),))
		else:
			szText = localText.getText("TXT_KEY_WTP_MS_VIEW_TOTAL", ())
		screen.setButtonGFC("MSView", u"<font=2>" + szText + u"</font>", "", self.MARGIN + self.iUnitW + self.GAP, self.FILTER_Y - 2, self.iUnitW, 34, WidgetTypes.WIDGET_GENERAL, BTN_VIEW, -1, ButtonStyles.BUTTON_STYLE_STANDARD)

	# --- the dashboard ---

	def drawDashboard(self):
		self.clearWidgets()
		dYields = self.getYieldSums()
		aHistory = self.getHistorySums()
		self.drawKpis(dYields, aHistory)
		iX1 = self.MARGIN
		iX3 = iX1 + 2 * (self.iUnitW + self.GAP)
		iX4 = iX3 + self.iUnitW + self.GAP
		iWide = 2 * self.iUnitW + self.GAP
		iY1 = self.CARDS_Y
		iY2 = iY1 + self.iCardH + self.GAP
		# the curve has a period of its own (the history has a block per turn; the last block is the one that runs now, the curve leaves it out)
		aChart = aHistory
		if self.tRange is not None:
			# (one block more than the range: the card leaves out the last block, the one that runs now)
			aChart = CvTroLook.cutRange(aHistory, (self.tRange[0], self.tRange[1] + HISTORY_BLOCK))
		elif CvTroLook.PERIODS[self.iChartWin] > 0:
			aChart = aHistory[-(CvTroLook.PERIODS[self.iChartWin] + 1):]
		self.bGoodCurve = (self.iGood >= 0)
		if self.bGoodCurve:
			self.drawGoodCurveCard(iX1, iY1, iWide, self.iCardH)
		else:
			self.drawHistoryCard(aChart, iX1, iY1, iWide, self.iCardH)
		self.drawColonyCard(iX3, iY1, self.iUnitW, self.iCardH)
		self.drawGoodsCard(dYields, iX4, iY1, self.iUnitW, self.iCardH)
		self.drawTableCard(dYields, iX1, iY2, iWide, self.iCardH)
		self.drawLostCard(dYields, iX3, iY2, self.iUnitW, self.iCardH)
		self.drawSharesCard(dYields, iX4, iY2, self.iUnitW, self.iCardH)

	# the tiles with the key figures
	def drawKpis(self, dYields, aHistory):
		aTotals = [0] * NUM_MS
		for iYield in dYields.keys():
			for i in range(NUM_MS):
				aTotals[i] += dYields[iYield][i]
		iGold = aTotals[MS_MARKET_GOLD] + aTotals[MS_CUSTOM_GOLD] + aTotals[MS_SURPLUS_GOLD]
		iAmount = aTotals[MS_MARKET_AMOUNT] + aTotals[MS_CUSTOM_AMOUNT] + aTotals[MS_SURPLUS_AMOUNT]
		iAfrica = 0
		if aTotals[MS_CUSTOM_GOLD] > 0:
			iAfrica = 100 * aTotals[MS_CUSTOM_AFRICA_GOLD] / aTotals[MS_CUSTOM_GOLD]
		# the gold per turn, as the view: whole game: the average of all blocks of the history that are over (the history keeps the last WTP_STATS_HISTORY_BLOCKS turns); view since
		# a turn: the gold since that turn divided by the turns that have passed
		iPerTurn = 0
		if self.tRange is not None:
			iPerTurn = iGold / max(1, self.tRange[1] - self.tRange[0])
			szPerTurnNote = localText.getText("TXT_KEY_WTP_MS_KPI_PER_TURN_SINCE", (self.tRange[0], max(1, self.tRange[1] - self.tRange[0])))
		elif self.iView > 0:
			iStart = self.getViewStart()
			iTurns = max(1, gc.getGame().getGameTurn() - iStart)
			iPerTurn = iGold / iTurns
			szPerTurnNote = localText.getText("TXT_KEY_WTP_MS_KPI_PER_TURN_SINCE", (iStart, iTurns))
		else:
			aDone = aHistory[:-1]
			if len(aDone) > 0:
				iSum = 0
				for (iTurn, aValues) in aDone:
					iSum += aValues[0] + aValues[1] + aValues[2]
				iPerTurn = iSum / (len(aDone) * HISTORY_BLOCK)
			szPerTurnNote = localText.getText("TXT_KEY_WTP_MS_KPI_PER_TURN_NOTE", (len(aDone) * HISTORY_BLOCK,))
		aColors = self.getSourceColors()
		cWhite = self.getColor("COLOR_WHITE", "COLOR_WHITE")
		szAmountKey = "TXT_KEY_WTP_MS_KPI_AMOUNT"
		szBox = u" %c" % gc.getYieldInfo(YieldTypes.YIELD_TRADE_GOODS).getChar() # the small box: the icon of the trade goods behind the word "goods"
		iUpkeepNow = self.player.getMilitaryUpkeep()
		iAdministrationNow = self.player.getColonyAdministrationCosts()
		szShortRunning = localText.getText("TXT_KEY_WTP_MS_KPI_RUNNING_SHORT", (self.groupDigits(iUpkeepNow), self.groupDigits(iAdministrationNow)))
		aTiles = [
			(localText.getText("TXT_KEY_WTP_MS_KPI_TOTAL", ()), self.groupDigits(iGold) + self.gold(), localText.getText(szAmountKey, (self.groupDigits(iAmount),)) + szBox, cWhite),
			(localText.getText("TXT_KEY_WTP_MS_KPI_MARKET", ()), self.groupDigits(aTotals[MS_MARKET_GOLD]) + self.gold(), localText.getText(szAmountKey, (self.groupDigits(aTotals[MS_MARKET_AMOUNT]),)) + szBox, aColors[0]),
			(localText.getText("TXT_KEY_WTP_MS_KPI_CUSTOM", ()), self.groupDigits(aTotals[MS_CUSTOM_GOLD]) + self.gold(), localText.getText(szAmountKey, (self.groupDigits(aTotals[MS_CUSTOM_AMOUNT]),)) + szBox + u", " + localText.getText("TXT_KEY_WTP_MS_KPI_AFRICA", (iAfrica,)), aColors[1]),
			(localText.getText("TXT_KEY_WTP_MS_KPI_SURPLUS", ()), self.groupDigits(aTotals[MS_SURPLUS_GOLD]) + self.gold(), localText.getText(szAmountKey, (self.groupDigits(aTotals[MS_SURPLUS_AMOUNT]),)) + szBox + u", " + localText.getText("TXT_KEY_WTP_MS_KPI_NO_CUSTOM", ()), aColors[2]),
			(localText.getText("TXT_KEY_WTP_MS_KPI_LOST", ()), self.groupDigits(aTotals[MS_LOST_VALUE]) + self.gold(), localText.getText(szAmountKey, (self.groupDigits(aTotals[MS_LOST_AMOUNT]),)) + szBox, aColors[3]),
			(localText.getText("TXT_KEY_WTP_MS_KPI_PER_TURN", ()), self.groupDigits(iPerTurn) + self.gold(), szPerTurnNote, cWhite),
			(localText.getText("TXT_KEY_WTP_MS_KPI_RUNNING", ()), self.groupDigits(iUpkeepNow + iAdministrationNow) + self.gold(), localText.getText("TXT_KEY_WTP_MS_KPI_RUNNING_NOW", (self.groupDigits(iUpkeepNow), self.player.getMilitaryUpkeepUnitCount(), self.groupDigits(iAdministrationNow))), self.getUpkeepColor())]
		# a click on a tile steps its time window (KPI_WINDOWS): the gold of the last N turns from the blocks of the history (they hold the gold only, so the line
		# under the figure shows the average per turn instead of the amount of goods); the tile of the gold per turn shows the average of the window
		aDone = aHistory[:-1]
		dAmounts = self.getAmountSums()
		for iTile in range(len(aTiles)):
			# the window of the tile; a tile that was not stepped follows the view above (the period of the view is the higher one: its click resets the tiles)
			iWindow = KPI_WINDOWS[self.aKpiWindow[iTile]]
			if iWindow <= 0:
				iWindow = VIEW_WINDOWS[self.iView]
			if iWindow <= 0 and self.tRange is None:
				continue
			if self.tRange is not None and self.aKpiWindow[iTile] == 0:
				# (a tile that was not stepped: the chosen range)
				aLast = CvTroLook.cutRange(aDone, self.tRange)
			else:
				aLast = aDone[-(iWindow / HISTORY_BLOCK):]
			if iTile == 6:
				# the running costs: the averages per turn of the window (the turns that the DLL has recorded): the military upkeep and the administration costs
				iPaidSum = 0
				iAdministrationSum = 0
				iTurnSum = 0
				for (iTurn, aValues) in aLast:
					if self.dUpkeep.has_key(iTurn):
						iPaidSum += self.dUpkeep[iTurn][0]
						iTurnSum += self.dUpkeep[iTurn][2]
						iAdministrationSum += self.dAdministration.get(iTurn, 0)
				(szLabel, szValue, szSub, cColor) = aTiles[iTile]
				if iTurnSum > 0:
					szShortRunning = localText.getText("TXT_KEY_WTP_MS_KPI_RUNNING_SHORT", (self.groupDigits(iPaidSum / iTurnSum), self.groupDigits(iAdministrationSum / iTurnSum)))
					aTiles[iTile] = (szLabel, self.groupDigits((iPaidSum + iAdministrationSum) / iTurnSum) + self.gold(), localText.getText("TXT_KEY_WTP_MS_KPI_RUNNING_AVG", (self.groupDigits(iPaidSum / iTurnSum), self.groupDigits(iAdministrationSum / iTurnSum), iTurnSum)), cColor)
				else:
					szShortRunning = localText.getText("TXT_KEY_WTP_MS_KPI_RUNNING_NONE", ())
					aTiles[iTile] = (szLabel, u"-", localText.getText("TXT_KEY_WTP_MS_KPI_RUNNING_NONE", ()), cColor)
				continue
			iTurns = max(1, len(aLast) * HISTORY_BLOCK)
			iSum = 0
			for (iTurn, aValues) in aLast:
				if iTile == 0:
					iSum += aValues[0] + aValues[1] + aValues[2]
				elif iTile == 5:
					iSum += aValues[0] + aValues[1] + aValues[2]
				else:
					iSum += aValues[iTile - 1]
			(szLabel, szValue, szSub, cColor) = aTiles[iTile]
			# the amount of goods of the window, when the history has it for every block of it
			iGoods = -1
			if iTile != 5:
				iGoods = 0
				for (iTurn, aValues) in aLast:
					if not dAmounts.has_key(iTurn):
						iGoods = -1
						break
					if iTile == 0:
						iGoods += dAmounts[iTurn][0] + dAmounts[iTurn][1] + dAmounts[iTurn][2]
					else:
						iGoods += dAmounts[iTurn][iTile - 1]
			if iTile == 5:
				aTiles[iTile] = (szLabel, self.groupDigits(iSum / iTurns) + self.gold(), localText.getText("TXT_KEY_WTP_MS_KPI_PER_TURN_NOTE", (len(aLast) * HISTORY_BLOCK,)), cColor)
			else:
				szSub = localText.getText("TXT_KEY_WTP_MS_KPI_WINDOW", (len(aLast) * HISTORY_BLOCK, self.groupDigits(iSum / iTurns) + self.gold())) # the gold per turn with the coin symbol behind the amount
				if iGoods >= 0:
					szSub = localText.getText(szAmountKey, (self.groupDigits(iGoods),)) + szBox + u", " + szSub
				aTiles[iTile] = (szLabel, self.groupDigits(iSum) + self.gold(), szSub, cColor)
		iTiles = len(aTiles)
		iTileW = (self.iInnerW - (iTiles - 1) * self.GAP) / iTiles
		iX = self.MARGIN
		iTile = 0
		for (szLabel, szValue, szSub, cColor) in aTiles:
			self.addCard(None, iX, self.KPI_Y, iTileW, self.KPI_H)
			self.addLabel(u"<font=2>" + szLabel + u"</font>", iX + 14, self.KPI_Y + 4, None, iTileW - 28, 28)
			self.addLabel(u"<font=4b>" + self.colorTag(cColor) + szValue + u"</color></font>", iX + 14, self.KPI_Y + 26, None, iTileW - 28, 44)
			if iTile == 6 and self.YResolution < 1000:
				# (720p: only the two figures, the longer line would not fit into two lines)
				szSub = szShortRunning
			if iTile == 6 and 6.5 * len(szSub) > iTileW - 28:
				# (a narrow tile: the line of the running costs with its two figures takes two lines, so it is read completely)
				self.addLabel(u"<font=1>" + szSub + u"</font>", iX + 14, self.KPI_Y + 62, None, iTileW - 28, 32)
			else:
				self.addLabel(u"<font=1>" + szSub + u"</font>", iX + 14, self.KPI_Y + 68, None, iTileW - 28, 26)
			# a transparent button over the tile: the click steps the time window of the tile
			szButton = self.newName("MSKpi")
			self.getScreen().setButtonGFC(szButton, u"", "", iX, self.KPI_Y, iTileW, self.KPI_H, WidgetTypes.WIDGET_GENERAL, BTN_KPI + iTile, -1, ButtonStyles.BUTTON_STYLE_LABEL)
			iTile += 1
			iX += iTileW + self.GAP

	# the history of the sales of a good of the chosen colonies, added up: a list of (turn, [gold of the sales, value lost]) with a row for every turn from the first one the
	# colonies recorded to the last (turns without a sale: zeros); the DLL records it per colony (CvCity::recordMarketGoodHistory)
	def getGoodRows(self, iYield, iOnlyCity = -1):
		dTurns = {}
		aCities = self.getChosenCities()
		if iOnlyCity >= 0:
			aCities = [iOnlyCity] # (the curve of one colony)
		for iCity in aCities:
			pCity = self.player.getCity(iCity)
			if pCity == None or pCity.isNone():
				continue
			try:
				szText = pCity.getMarketGoodHistoryData()
			except:
				continue
			aLines = szText.split(u"\n")
			aIds = []
			for szLine in aLines:
				aParts = szLine.split(u"\t")
				if len(aParts) < 2:
					continue
				if aParts[0] == u"Y":
					aIds = [int(x) for x in aParts[1:]]
					continue
				try:
					iIndex = aIds.index(iYield)
				except:
					continue
				iPos = 1 + 3 * iIndex
				if iPos + 2 >= len(aParts):
					continue
				iTurn = int(aParts[0])
				tOld = dTurns.get(iTurn, (0, 0))
				dTurns[iTurn] = (tOld[0] + int(aParts[iPos]), tOld[1] + int(aParts[iPos + 2]))
		aRows = []
		if len(dTurns) > 0:
			aTurns = dTurns.keys()
			aTurns.sort()
			for iTurn in range(aTurns[0], aTurns[-1] + 1):
				tValues = dTurns.get(iTurn, (0, 0))
				aRows.append((iTurn, [tValues[0], tValues[1]]))
		return aRows

	# the curve of the sales of one good (a click on a row of the table of the goods): the gold of the sales (market, custom house and sold surplus) and the value lost per turn,
	# of the chosen colonies; a click on the title goes back to the curve of all goods
	def drawGoodCurveCard(self, iX, iY, iW, iH):
		szGood = gc.getYieldInfo(self.iGood).getDescription()
		for (szName, iCity) in self.aCities:
			if iCity == self.iGoodCity:
				szGood += u" - " + szName # (the curve of one colony: its name behind the good)
		self.addCard(localText.getText("TXT_KEY_WTP_MS_CH_GOOD_CURVE", (szGood,)), iX, iY, iW, iH)
		szHint = localText.getText("TXT_KEY_WTP_MS_HINT_GOOD_BACK", ())
		self.addLabel(u"<font=1>" + szHint + u"</font>", iX + iW - 12, iY + 12, CvUtil.FONT_RIGHT_JUSTIFY, 360, 24)
		# the text under the cursor lies in the same line: it ends left of the hint
		self.iHoverRight = iX + iW - 12 - 7 * len(re.sub(u"<[^>]*>", u"", szHint)) - 20
		self.getScreen().setButtonGFC(self.newName("MSGoodBack"), u"", "", iX, iY, iW, 34, WidgetTypes.WIDGET_GENERAL, BTN_GOOD_BACK, -1, ButtonStyles.BUTTON_STYLE_LABEL)
		aSource = self.getSourceColors()
		aColors = [aSource[0], aSource[3]]
		aNames = [localText.getText("TXT_KEY_WTP_MS_LEG_SALES_GOLD", ()), localText.getText("TXT_KEY_WTP_MS_LEG_LOST", ())]
		self.aChartColors = aColors
		self.aChartNames = aNames
		self.addLabel(u"<font=2>" + self.getLegend(aColors, aNames) + u"</font>", iX + 12, iY + 36)
		self.addLabel(u"<font=1>" + self.periodLabel() + u"</font>", iX + iW - 12, iY + 38, CvUtil.FONT_RIGHT_JUSTIFY, 620, 24)
		aRows = self.cutChart(self.getGoodRows(self.iGood, self.iGoodCity))
		if len(aRows) < 2:
			self.addText(u"<font=2>" + localText.getText("TXT_KEY_WTP_MS_NO_HISTORY", (2 * HISTORY_BLOCK,)) + u"</font>", iX + 12, iY + 70, iW - 24, 60)
			return
		(iChartX, iChartW) = self.getChartBox(iX, iW, 0)
		self.drawLineChart(aRows, aColors, iChartX, iY + 70, iChartW, iH - 70 - 36, False)

	# the curve of the gold per turn (market, custom house, overflow sold, overflow lost); the block that runs now is left out
	def drawHistoryCard(self, aHistory, iX, iY, iW, iH):
		self.addCard(localText.getText("TXT_KEY_WTP_MS_CH_HISTORY", ()), iX, iY, iW, iH)
		self.iHoverRight = -1 # (no hint in the title line: the text under the cursor ends at the right edge of the curve)
		aColors = self.getSourceColors()
		aDone = aHistory[:-1]
		aNames = self.getSourceNames()
		# the running costs (military upkeep and administration costs together) as a fifth curve (gold per turn), when the DLL has recorded them; the window of the
		# balance shows them as two curves
		bUpkeep = False
		for (iTurn, aValues) in aDone:
			if (self.dUpkeep.has_key(iTurn) and self.dUpkeep[iTurn][0] > 0) or self.dAdministration.has_key(iTurn):
				bUpkeep = True
		if bUpkeep:
			aColors = aColors + [self.getUpkeepColor()]
			aNames = aNames + [localText.getText("TXT_KEY_WTP_MS_KPI_RUNNING", ())]
			aExtended = []
			for (iTurn, aValues) in aDone:
				iPaid = self.dAdministration.get(iTurn, 0)
				if self.dUpkeep.has_key(iTurn):
					iPaid += self.dUpkeep[iTurn][0]
				aExtended.append((iTurn, aValues + [iPaid]))
			aDone = aExtended
		self.aChartColors = aColors
		self.aChartNames = aNames
		# the treasury (white, own scale at the right edge): only when the DLL has recorded it for at least two of the blocks that are shown
		iGoldBlocks = 0
		for (iTurn, aValues) in aDone:
			if self.dGold.has_key(iTurn):
				iGoldBlocks += 1
		bGoldData = (iGoldBlocks >= 2)
		bGold = (bGoldData and self.bShowTreasury)
		aLegendColors = aColors
		aLegendNames = aNames
		if bGold:
			aLegendColors = aColors + [self.getColor("COLOR_WHITE", "COLOR_WHITE")]
			aLegendNames = aLegendNames + [localText.getText("TXT_KEY_WTP_MS_LEG_GOLD", ())]
		self.addLabel(u"<font=2>" + self.getLegend(aLegendColors, aLegendNames) + u"</font>", iX + 12, iY + 36)
		# the period of the curve (the one of the view above) right in the line of the legend, as in the other curves of the manager
		szPeriod = self.periodLabel()
		self.addLabel(u"<font=1>" + szPeriod + u"</font>", iX + iW - 12, iY + 38, CvUtil.FONT_RIGHT_JUSTIFY, 620, 24)
		if len(aDone) < 2:
			self.addText(u"<font=2>" + localText.getText("TXT_KEY_WTP_MS_NO_HISTORY", (2 * HISTORY_BLOCK,)) + u"</font>", iX + 12, iY + 70, iW - 24, 60)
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
			self.addLabel(u"<font=1>" + self.colorTag(self.getUpkeepColor()) + szCaption + u"</color></font>", iChartX + 8, iY + 70 + 4, CvUtil.FONT_LEFT_JUSTIFY, 260, 24)
			self.getScreen().setButtonGFC(self.newName("MSTreasury"), u"", "", iChartX, iY + 70, 270, 28, WidgetTypes.WIDGET_GENERAL, BTN_TREASURY, -1, ButtonStyles.BUTTON_STYLE_LABEL)

	# a curve per number of the blocks (aBlocks: (start turn, numbers)), with lines of the grid, the figures of the axes and a line under the cursor (update)
	# bGold: the treasury of each block (self.dGold) as a white curve on a linear scale of its own (figures at the right edge) in a band at the top of the chart (30 % of
	# its height; the curves of the sources and the scale at the left use the rest): the treasury is far bigger than the gold of the sources, so a common scale would
	# press the four curves to the bottom, and in the full height it would run through them and hide them
	# iSide: the last iSide series of aColors / the numbers of the blocks are drawn on a scale of their own from 0 (figures at the right edge, the caller leaves 90 pixels
	# there), as the stock and the storage limit in the curve of the production: they are far bigger than the amounts per turn
	# bLastBehind: the last series is drawn first, so the other curves lie over it (the storage limit: a fixed mark that the others may cover)
	def drawLineChart(self, aBlocks, aColors, iX, iY, iW, iH, bGold = False, iSide = 0, bLastBehind = False):
		screen = self.getScreen()
		iSeries = len(aColors) - iSide
		iMax = 1
		for (iTurn, aValues) in aBlocks:
			for i in range(iSeries):
				iMax = max(iMax, aValues[i])
		iTop = self.roundTop(iMax)
		iBandH = 0
		if bGold:
			iBandH = iH * 30 / 100
		iSrcH = iH - iBandH # (the height of the curves of the sources: below the band of the treasury)
		iSideTop = 1
		if iSide > 0:
			iSideMax = 1
			for (iTurn, aValues) in aBlocks:
				for i in range(iSeries, iSeries + iSide):
					iSideMax = max(iSideMax, aValues[i])
			iSideTop = self.roundTop(iSideMax)
		# fine rows behind the curves like the rows of the tables (CvTroLook): the steps of the scale are easier to read. Drawn first, the canvas with the lines lies over it
		CvTroLook.drawBands(screen, self.newName("MSBands"), iX, iY, iW, iH)
		szCanvas = self.newName("MSCanvas")
		screen.addDrawControl(szCanvas, None, iX, iY, iW, iH, WidgetTypes.WIDGET_GENERAL, -1, -1)
		cGrid = self.getColor("COLOR_GREY", "COLOR_WHITE")
		# the lines of the grid and the figures of the scale (4 steps)
		for iLine in range(5):
			iLineY = iH - iSrcH * iLine / 4
			screen.addLineGFC(szCanvas, self.newLineName("MSGrid"), 0, iLineY, iW, iLineY, cGrid)
			self.addLabel(u"<font=1>" + self.groupDigits(iTop * iLine / 4) + u"</font>", iX - 8, iY + iLineY - 10, CvUtil.FONT_RIGHT_JUSTIFY, 84, 26)
		iBlocks = len(aBlocks)
		iLabels = min(iBlocks, 8)
		for iLabel in range(iLabels):
			iIndex = 0
			if iLabels > 1:
				iIndex = iLabel * (iBlocks - 1) / (iLabels - 1)
			iPX = iW * iIndex / max(1, iBlocks - 1)
			self.addLabel(u"<font=1>" + localText.getText("TXT_KEY_WTP_MS_TURN", (aBlocks[iIndex][0],)) + u"</font>", iX + iPX, iY + iH + 4, CvUtil.FONT_CENTER_JUSTIFY, 120, 26)
		if iSide > 0:
			# the figures of the scale of the side series (0, the middle, the top) at the right edge
			for iLine in range(3):
				self.addLabel(u"<font=1>" + self.groupDigits(iSideTop * iLine / 2) + u"</font>", iX + iW + 8, iY + iH - iSrcH * iLine / 2 - 10, CvUtil.FONT_LEFT_JUSTIFY, 84, 26)
		# the curves (each line drawn three times, one pixel apart, so that it is thicker; as the info screen F9 does; with many points only once)
		bThick = (iBlocks <= THICK_LINE_MAX)
		aOrder = range(len(aColors))
		if bLastBehind and len(aOrder) > 1:
			aOrder = [aOrder[-1]] + aOrder[:-1]
		# the heights of all points first: lines that meet or run side by side are shifted against each other (CvTroLook.spreadLines), so that none hides another
		aaY = []
		for i in range(len(aColors)):
			iScaleTop = iTop
			if i >= iSeries:
				iScaleTop = iSideTop
			aY = []
			for iIndex in range(iBlocks):
				aY.append(iH - iSrcH * min(aBlocks[iIndex][1][i], iScaleTop) / iScaleTop)
			aaY.append(aY)
		aaY = CvTroLook.spreadLines(aaY)
		for i in aOrder:
			iOldX = -1
			iOldY = -1
			for iIndex in range(iBlocks):
				iPX = iW * iIndex / max(1, iBlocks - 1)
				iPY = aaY[i][iIndex]
				if iOldX >= 0:
					screen.addLineGFC(szCanvas, self.newLineName("MSLine"), iOldX, iOldY, iPX, iPY, aColors[i])
					if bThick:
						screen.addLineGFC(szCanvas, self.newLineName("MSLine"), iOldX, iOldY + 1, iPX, iPY + 1, aColors[i])
						screen.addLineGFC(szCanvas, self.newLineName("MSLine"), iOldX + 1, iOldY, iPX + 1, iPY, aColors[i])
				iOldX = iPX
				iOldY = iPY
		if bGold:
			self.drawGoldCurve(szCanvas, aBlocks, iX, iY, iW, iBandH)
		if self.iRangePick >= 0:
			# the first click of a range: a yellow line at its turn
			for iIndex in range(iBlocks):
				if aBlocks[iIndex][0] == self.iRangePick:
					iPX = iW * iIndex / max(1, iBlocks - 1)
					screen.addLineGFC(szCanvas, self.newLineName("MSPick"), iPX, 0, iPX, iH, self.getColor("COLOR_YELLOW", "COLOR_WHITE"))
					screen.addLineGFC(szCanvas, self.newLineName("MSPick"), iPX + 1, 0, iPX + 1, iH, self.getColor("COLOR_YELLOW", "COLOR_WHITE"))
		self.tLineChart = (szCanvas, iX, iY, iW, iH, aBlocks)
		# a transparent button over the curve (after the canvas, so it lies over it): the click steps the period, right click: back (see handleInput)
		screen.setButtonGFC(self.newName("MSChart"), u"", "", iX, iY, iW, iH, WidgetTypes.WIDGET_GENERAL, BTN_CHART, -1, ButtonStyles.BUTTON_STYLE_LABEL)
		self.szHoverLine = self.newLineName("MSHover")
		self.szHoverText = None

	# the top of a scale with 4 equal steps that lies just above iMax (about 5 % more): the step is a round figure (1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 7.5, 8 times a power of
	# ten, whole numbers), so the highest point that is shown reaches nearly the top of the chart
	def roundTop(self, iMax):
		iNeed = max(4, iMax + iMax / 20 + 1)
		iPower = 1
		while True:
			for iBase in (10, 12, 15, 20, 25, 30, 40, 50, 60, 75, 80):
				iStep = iBase * iPower
				if iStep % 10 != 0:
					continue
				iStep = iStep / 10
				if iStep * 4 >= iNeed:
					return iStep * 4
			iPower *= 10

	# the treasury as a white curve with a scale of its own at the right edge (one point per turn), in the band at the top of the chart (iH: the height of the band). The scale is zoomed to the range of the shown points (from a round figure below the
	# lowest to a round figure above the highest treasury, figures at the bottom, the middle and the top), not from 0: otherwise a treasury that changes by a few
	# percent would be a flat line and the peaks and lows could not be seen
	def drawGoldCurve(self, szCanvas, aBlocks, iX, iY, iW, iH):
		screen = self.getScreen()
		iBlocks = len(aBlocks)
		iFirstTurn = aBlocks[0][0]
		iLastStart = aBlocks[iBlocks - 1][0]
		# the points: (x, treasury). Turn by turn from the first block to the start of the last one (a turn is at the place of its turn on the axis of the blocks);
		# the last point is the treasury of the last block (now). Without the history of the turns: one point per block.
		aPoints = []
		iSpan = max(1, iLastStart - iFirstTurn)
		if len(self.dGoldTurn) > 0:
			for iTurn in range(iFirstTurn, iLastStart):
				if self.dGoldTurn.has_key(iTurn):
					aPoints.append((iW * (iTurn - iFirstTurn) / iSpan, self.dGoldTurn[iTurn]))
				else:
					aPoints.append((iW * (iTurn - iFirstTurn) / iSpan, 0))
			aPoints.append((iW, self.dGold.get(iLastStart, 0)))
		else:
			for iIndex in range(iBlocks):
				aPoints.append((iW * iIndex / max(1, iBlocks - 1), self.dGold.get(aBlocks[iIndex][0], 0)))
		iMaxGold = -1
		iMinGold = -1
		for (iPX, iGold) in aPoints:
			if iGold <= 0:
				continue
			iMaxGold = max(iMaxGold, iGold)
			if iMinGold < 0 or iGold < iMinGold:
				iMinGold = iGold
		if iMaxGold <= 0:
			return
		# the round unit (1, 2 or 5 times a power of 10) of the two halves of the scale: the smallest one where bottom + 2 * unit reaches the highest value
		iUnit = 1
		iBottom = iMinGold
		bFound = False
		iPower = 1
		while not bFound:
			for iFactor in (1, 2, 5):
				iTry = iPower * iFactor
				iTryBottom = (iMinGold / iTry) * iTry
				if iTryBottom + 2 * iTry >= iMaxGold:
					iUnit = iTry
					iBottom = iTryBottom
					bFound = True
					break
			iPower *= 10
		iTop = iBottom + 2 * iUnit
		cWhite = self.getColor("COLOR_WHITE", "COLOR_WHITE")
		for (iFigure, iLabelY) in [(iBottom, iH), (iBottom + iUnit, iH / 2), (iTop, 0)]:
			self.addLabel(u"<font=1>" + self.groupDigits(iFigure) + u"</font>", iX + iW + 8, iY + iLabelY - 10, CvUtil.FONT_LEFT_JUSTIFY, 84, 26)
		iOldX = -1
		iOldY = -1
		for (iPX, iGold) in aPoints:
			if iGold <= 0:
				iOldX = -1
				continue
			iPY = iH - int(iH * (iGold - iBottom) / (iTop - iBottom))
			if iOldX >= 0:
				screen.addLineGFC(szCanvas, self.newLineName("MSLine"), iOldX, iOldY, iPX, iPY, cWhite)
				if len(aPoints) <= THICK_LINE_MAX:
					screen.addLineGFC(szCanvas, self.newLineName("MSLine"), iOldX, iOldY + 1, iPX, iPY + 1, cWhite)
			iOldX = iPX
			iOldY = iPY

	# the line under the cursor in the curve and the figures of that block
	def updateHover(self):
		if self.tLineChart == None:
			return
		(szCanvas, iX, iY, iW, iH, aBlocks) = self.tLineChart
		iCX = gc.getGame().getCursorClientX()
		iCY = gc.getGame().getCursorClientY()
		iBlock = -1
		if iCX >= iX - 4 and iCX <= iX + iW + 4 and iCY >= iY and iCY <= iY + iH:
			iBlocks = len(aBlocks)
			iBlock = max(0, min(iBlocks - 1, ((iCX - iX) * (iBlocks - 1) + iW / 2) / max(1, iW)))
		if iBlock == self.iHoverBlock:
			return
		self.iHoverBlock = iBlock
		screen = self.getScreen()
		cLine = self.getColor("COLOR_WHITE", "COLOR_WHITE")
		if self.szHoverText != None:
			try:
				screen.deleteWidget(self.szHoverText)
			except:
				pass
			self.szHoverText = None
		if iBlock < 0:
			screen.addLineGFC(szCanvas, self.szHoverLine, -1, -1, -1, -1, cLine)
			return
		iPX = iW * iBlock / max(1, len(aBlocks) - 1)
		screen.addLineGFC(szCanvas, self.szHoverLine, iPX, 0, iPX, iH, cLine)
		(iTurn, aValues) = aBlocks[iBlock]
		aColors = self.aChartColors
		aNames = self.aChartNames
		szText = localText.getText("TXT_KEY_WTP_MS_HOVER", (iTurn,))
		for i in range(len(aNames)):
			szText += u"   " + self.colorTag(aColors[i]) + aNames[i] + u": " + self.groupDigits(aValues[i]) + u"</color>"
		iGold = self.dGold.get(iTurn, 0)
		if self.bGoodCurve:
			iGold = 0
		if iGold > 0:
			szText += u"   " + self.colorTag(self.getColor("COLOR_WHITE", "COLOR_WHITE")) + localText.getText("TXT_KEY_WTP_MS_GOLD_STOCK", ()) + u": " + self.groupDigits(iGold) + u"</color>"
		# (right in the line of the title of the card)
		iRight = iX + iW
		if self.iHoverRight >= 0:
			iRight = self.iHoverRight
		# (the box ends at iRight and must not start left of the screen: a box at a negative place is not made)
		self.szHoverText = self.addLabel(u"<font=2>" + szText + u"</font>", iRight, iY - 62, CvUtil.FONT_RIGHT_JUSTIFY, max(200, min(iW, iRight - 16)), 30)

	# --- the lists of bars on pages (the windows of the markets and of the growth; the balance has its own with the same look) ---

	# the rows of a card that fit below iTop (the first row under the top of the card); the lowest 24 pixels stay free for the note of the period (addPeriodNote)
	# 1080p (user 2026-12-19): the layout is tuned for this resolution only; 720p and 1440p stay as they were
	def is1080(self):
		return (1000 <= self.YResolution < 1400)

	# the place of a curve inside its card: x and width (iX, iW: the card; iRightSpace: the room for the scale at the right edge, 0 = none). At 1080p the curve
	# comes closer to the frame of the card on both sides (the figures of the scale need about 50 pixels)
	def getChartBox(self, iX, iW, iRightSpace):
		if self.is1080():
			iRight = 8
			if iRightSpace > 0:
				iRight = 8 + 50
			return (iX + 62, iW - 62 - iRight)
		return (iX + 90, iW - 90 - 20 - iRightSpace)

	def cardRows(self, iH, iTop):
		return (iH - iTop - 24) / 28

	# the rows of a page: all that fit, or one less when there are more (the row of the buttons of the pages)
	def rowsPerPage(self, iCount, iMaxRows):
		if self.is1080():
			return max(1, iMaxRows) # (1080p: the buttons of the pages stand right in the line of the period note, no row is kept free for them)
		if iCount > max(1, iMaxRows):
			return max(1, iMaxRows - 1)
		return max(1, iMaxRows)

	# rows of bars with pages (iPage: the number of the list in self.aPage; the buttons are self.iPageButton + 2 * iPage + 0 / 1): buttons -1 / +1 under the rows when more
	# rows than fit, the longest bar of all rows is the scale (a row with a fifth part: the group of its scale, the longest bar of the rows of the same group)
	def drawPagedBars(self, aBars, iX, iY, iW, iMaxRows, iPage, iCardBottom = -1):
		iPer = self.rowsPerPage(len(aBars), iMaxRows)
		iPages = max(1, (len(aBars) + iPer - 1) / iPer)
		self.aPages[iPage] = iPages
		self.aPage[iPage] = max(0, min(self.aPage[iPage], iPages - 1))
		iFrom = self.aPage[iPage] * iPer
		iMax = 1
		dMax = {}
		for tRow in aBars:
			iMax = max(iMax, tRow[1])
			if len(tRow) > 4:
				dMax[tRow[4]] = max(dMax.get(tRow[4], 1), tRow[1])
		if len(dMax) > 0:
			iMax = dMax
		iY = self.drawBarList(aBars[iFrom:iFrom + iPer], iX, iY, iW, iPer, iMax)
		if iPages > 1:
			screen = self.getScreen()
			if self.is1080() and iCardBottom >= 0:
				# 1080p: right-aligned in the line of the period note at the bottom of the card (-1, the page, +1); the note is made narrower (addPeriodNote)
				iRight = iX + iW + 12
				for (iStep, szSign, iButtonX) in ((0, u"-1", iRight - 142), (1, u"+1", iRight - 52)):
					screen.setButtonGFC(self.newName("MSPage"), u"<font=3b>" + szSign + u"</font>", "", iButtonX, iCardBottom - 28, 40, 26, WidgetTypes.WIDGET_GENERAL, self.iPageButton + 2 * iPage + iStep, -1, ButtonStyles.BUTTON_STYLE_STANDARD)
				self.addText(u"<font=2>%d / %d</font>" % (self.aPage[iPage] + 1, iPages), iRight - 96, iCardBottom - 26, 44, 24)
				return
			for (iStep, szSign, iButtonX) in ((0, u"-1", iX), (1, u"+1", iX + 90)): # (not "<": the text of the game takes it for the start of a tag)
				screen.setButtonGFC(self.newName("MSPage"), u"<font=3b>" + szSign + u"</font>", "", iButtonX, iY, 40, 26, WidgetTypes.WIDGET_GENERAL, self.iPageButton + 2 * iPage + iStep, -1, ButtonStyles.BUTTON_STYLE_STANDARD)
			self.addText(u"<font=2>%d / %d</font>" % (self.aPage[iPage] + 1, iPages), iX + 46, iY + 2, 44, 24)

	# a click on a button of the pages (iData: the number of the button): the page before or the next one (after the last one the first again, as in all lists of the
	# manager). True if it was one
	def stepPage(self, iData):
		iPage = (iData - self.iPageButton) / 2
		if iData < self.iPageButton or iPage >= len(self.aPage):
			return False
		iStep = (iData - self.iPageButton) % 2
		self.aPage[iPage] = (self.aPage[iPage] + 2 * iStep - 1) % max(1, self.aPages[iPage])
		return True

	# rows of bars with a label and the figure: aRows (label, figure, list of (amount, color), the text behind the figure (the coin, the box), the group of the scale); iMax:
	# the scale (all rows of the pages; a dictionary: the scale per group), None: the longest bar of aRows. The pieces of a bar add up to its figure
	def drawBarList(self, aRows, iX, iY, iW, iMaxRows, iMax = None):
		if iMax is None:
			iMax = 1
			for tRow in aRows:
				iMax = max(iMax, tRow[1])
		iLabelW = iW * 2 / 5
		iNumberW = 110
		iBarH = 22
		for tRow in aRows[:iMaxRows]:
			self.addText(u"<font=2>" + tRow[0] + u"</font>", iX, iY, iLabelW, iBarH + 4)
			aFractions = []
			aColors = []
			iScale = iMax
			if type(iMax) == type({}):
				iScale = 1
				if len(tRow) > 4:
					iScale = iMax.get(tRow[4], 1)
			for (iAmount, cColor) in tRow[2][:4]:
				aFractions.append(float(max(0, iAmount)) / iScale)
				aColors.append(cColor)
			self.addBar(iX + iLabelW, iY, iW - iLabelW - iNumberW, iBarH, aFractions, aColors)
			szSuffix = u""
			if len(tRow) > 3:
				szSuffix = tRow[3]
			self.addText(u"<font=2>" + self.groupDigits(tRow[1]) + szSuffix + u"</font>", iX + iW - iNumberW + 8, iY, iNumberW - 8, iBarH + 4, CvUtil.FONT_RIGHT_JUSTIFY) # (right-aligned: the digits and the coin or box stand below each other)
			iY += iBarH + 6
		return iY

	# the text behind the figure of a ranking: the coin (gold) or the small box (amount)
	def productionSuffix(self, bAmount):
		if bAmount:
			return u" %c" % gc.getYieldInfo(YieldTypes.YIELD_TRADE_GOODS).getChar()
		return self.gold()

	# a transparent button over each row of the page that drawPagedBars has drawn (call it after drawPagedBars, which sets the page; iTop: the first row under the top of the
	# card); the click shows what the row stands for in the other view (iButton + the row of the page); returns the ids of the rows of the page in the order of the buttons
	def addPagedRowButtons(self, aIds, iPage, iX, iY, iW, iH, szName, iButton, iTop = 44):
		iPer = self.rowsPerPage(len(aIds), self.cardRows(iH, iTop))
		iFrom = self.aPage[iPage] * iPer
		aShown = []
		for iRow in range(max(0, min(iPer, len(aIds) - iFrom))):
			aShown.append(aIds[iFrom + iRow])
			self.getScreen().setButtonGFC(self.newName(szName), u"", "", iX + 12, iY + iTop + 28 * iRow, iW - 24, 26, WidgetTypes.WIDGET_GENERAL, iButton + iRow, -1, ButtonStyles.BUTTON_STYLE_LABEL)
		return aShown

	# the transparent button of a detail view (one good by colony, one colony by good): a click on it goes back. It is made AFTER the bars (drawPagedBars): the texts of the
	# rows lie over a button that was made before them and take its clicks. It covers the rows that are shown, not the buttons of the pages under them (iBars = 0: the whole
	# card below iTop, there is only a text; iTop: where the button starts under the top of the card, 0 = the title too; iRowsTop: the first row under the top of the card)
	def addPagedBackButton(self, iBars, iPage, iX, iY, iW, iH, szName, iButton, iTop = 34, iRowsTop = 44):
		iHeight = iH - iTop
		if iBars > 0:
			iPer = self.rowsPerPage(iBars, self.cardRows(iH, iRowsTop))
			iFrom = self.aPage[iPage] * iPer
			iHeight = (iRowsTop - iTop) + 28 * max(1, min(iPer, iBars - iFrom))
		self.getScreen().setButtonGFC(self.newName(szName), u"", "", iX, iY + iTop, iW, iHeight, WidgetTypes.WIDGET_GENERAL, iButton, -1, ButtonStyles.BUTTON_STYLE_LABEL)

	# the label of a ranking, cut so that it fits into one line (a longer one would get scroll arrows)
	def cut(self, szText, iMax):
		if len(szText) > iMax:
			return szText[:iMax - 3] + u"..."
		return szText

	def drawColonyCard(self, iX, iY, iW, iH):
		# gold (standard) or amount of goods, a click on the title switches; a click on a colony shows it by good (drawColonyByGood)
		self.aBestCityRows = []
		if self.iBestCity >= 0:
			self.drawColonyByGood(iX, iY, iW, iH)
			return
		self.addCard(localText.getText("TXT_KEY_WTP_MS_CH_COLONIES", (self.rankingIcon(self.bColoniesAmount),)), iX, iY, iW, iH)
		self.addPeriodNote(iX, iY, iW, iH)
		self.addLabel(u"<font=1>" + localText.getText("TXT_KEY_WTP_MS_CH_COLONIES_HINT_ROWS", ()) + u"</font>", iX + iW - 12, iY + 12, CvUtil.FONT_RIGHT_JUSTIFY, 340, 24)
		self.getScreen().setButtonGFC(self.newName("MSColonies"), u"", "", iX, iY, iW, 34, WidgetTypes.WIDGET_GENERAL, BTN_COLONIES, -1, ButtonStyles.BUTTON_STYLE_LABEL)
		aColors = self.getSourceColors()
		self.addLabel(u"<font=2>" + self.getLegend(aColors[:3], self.getSourceNames()[:3]) + u"</font>", iX + 12, iY + 36)
		aRows = []
		cHighlight = self.getColor("COLOR_HIGHLIGHT_TEXT", "COLOR_YELLOW")
		for (szName, iCity) in self.aCities:
			dYields = self.dStats.get(iCity, {})
			aSums = [0, 0, 0]
			for iYield in dYields.keys():
				aValues = dYields[iYield]
				if self.bColoniesAmount:
					aSums[0] += aValues[MS_MARKET_AMOUNT]
					aSums[1] += aValues[MS_CUSTOM_AMOUNT]
					aSums[2] += aValues[MS_SURPLUS_AMOUNT]
				else:
					aSums[0] += aValues[MS_MARKET_GOLD]
					aSums[1] += aValues[MS_CUSTOM_GOLD]
					aSums[2] += aValues[MS_SURPLUS_GOLD]
			iSum = aSums[0] + aSums[1] + aSums[2]
			if iSum <= 0:
				continue
			szLabel = self.cut(szName, 24)
			if iCity == self.iCity:
				szLabel = self.colorTag(cHighlight) + szLabel + u"</color>"
			aRows.append((iSum, szLabel, aSums, iCity))
		aRows.sort()
		aRows.reverse()
		if len(aRows) == 0:
			self.addText(u"<font=2>" + localText.getText("TXT_KEY_WTP_MS_NO_DATA", ()) + u"</font>", iX + 12, iY + 70, iW - 24, 60)
			return
		aBars = []
		szSuffix = self.productionSuffix(self.bColoniesAmount)
		for (iSum, szLabel, aSums, iCity) in aRows:
			aBars.append((szLabel, iSum, [(aSums[0], aColors[0]), (aSums[1], aColors[1]), (aSums[2], aColors[2])], szSuffix))
		self.drawPagedBars(aBars, iX + 12, iY + 68, iW - 24, self.cardRows(iH, 68), PAGE_COLONIES, iY + iH)
		# a transparent button over each row of the page: the click shows the colony by good
		self.aBestCityRows = self.addPagedRowButtons([tRow[3] for tRow in aRows], PAGE_COLONIES, iX, iY, iW, iH, "MSBestCity", BTN_COLONIES_ROW, 68)

	# the colony of one row of the best colonies, by good: market, custom house and overflow sold, by the gold or the amount as the list of the colonies (independent
	# of the colony of the dropdown); a click on the title still switches gold / amount, a click below it goes back to the list of the colonies
	def drawColonyByGood(self, iX, iY, iW, iH):
		szCity = u""
		for (szName, iCity) in self.aCities:
			if iCity == self.iBestCity:
				szCity = szName
		self.addCard(localText.getText("TXT_KEY_WTP_MS_CH_COLONY_BY_GOOD", (szCity, self.rankingIcon(self.bColoniesAmount))), iX, iY, iW, iH)
		self.addPeriodNote(iX, iY, iW, iH)
		if self.bColoniesAmount:
			aIndex = [MS_MARKET_AMOUNT, MS_CUSTOM_AMOUNT, MS_SURPLUS_AMOUNT]
		else:
			aIndex = [MS_MARKET_GOLD, MS_CUSTOM_GOLD, MS_SURPLUS_GOLD]
		self.addLabel(u"<font=1>" + localText.getText("TXT_KEY_WTP_MS_COLONIES_HINT_BACK", ()) + u"</font>", iX + iW - 12, iY + 12, CvUtil.FONT_RIGHT_JUSTIFY, 340, 24)
		aColors = self.getSourceColors()
		self.addLabel(u"<font=2>" + self.getLegend(aColors[:3], self.getSourceNames()[:3]) + u"</font>", iX + 12, iY + 36)
		dYields = self.dStats.get(self.iBestCity, {})
		aRows = []
		for iYield in dYields.keys():
			aValues = dYields[iYield]
			aSums = [aValues[aIndex[0]], aValues[aIndex[1]], aValues[aIndex[2]]]
			iSum = aSums[0] + aSums[1] + aSums[2]
			if iSum > 0:
				aRows.append((iSum, iYield, aSums))
		aRows.sort()
		aRows.reverse()
		aBars = []
		if len(aRows) == 0:
			self.addText(u"<font=2>" + localText.getText("TXT_KEY_WTP_MS_NO_DATA", ()) + u"</font>", iX + 12, iY + 70, iW - 24, 60)
		else:
			szSuffix = self.productionSuffix(self.bColoniesAmount)
			for (iSum, iYield, aSums) in aRows:
				aBars.append((self.cut(self.yieldLabel(iYield), 26), iSum, [(aSums[0], aColors[0]), (aSums[1], aColors[1]), (aSums[2], aColors[2])], szSuffix))
			self.drawPagedBars(aBars, iX + 12, iY + 68, iW - 24, self.cardRows(iH, 68), PAGE_COLONIES, iY + iH)
		# below the title: back to the list of the colonies (the rows, not the buttons of the pages); the title: gold / amount (as in the list)
		self.addPagedBackButton(len(aBars), PAGE_COLONIES, iX, iY, iW, iH, "MSBestCityBack", BTN_COLONIES_BACK, 34, 68)
		self.getScreen().setButtonGFC(self.newName("MSColonies"), u"", "", iX, iY, iW, 34, WidgetTypes.WIDGET_GENERAL, BTN_COLONIES, -1, ButtonStyles.BUTTON_STYLE_LABEL)

	# the best goods: by the gold (standard) or by the amount of goods, a click on the title switches; a click on a good shows it by colony (drawGoodByColony)
	def drawGoodsCard(self, dYields, iX, iY, iW, iH):
		self.aBestRows = []
		if self.iBestGood >= 0:
			self.drawGoodByColony(iX, iY, iW, iH)
			return
		self.addCard(localText.getText("TXT_KEY_WTP_MS_CH_GOODS", (self.rankingIcon(self.bGoodsAmount),)), iX, iY, iW, iH)
		self.addPeriodNote(iX, iY, iW, iH)
		self.addLabel(u"<font=1>" + localText.getText("TXT_KEY_WTP_MS_CH_GOODS_HINT_ROWS", ()) + u"</font>", iX + iW - 12, iY + 12, CvUtil.FONT_RIGHT_JUSTIFY, 340, 24)
		# a transparent button over the title: the click switches between the gold and the amount
		self.getScreen().setButtonGFC(self.newName("MSGoods"), u"", "", iX, iY, iW, 34, WidgetTypes.WIDGET_GENERAL, BTN_GOODS, -1, ButtonStyles.BUTTON_STYLE_LABEL)
		aColors = self.getSourceColors()
		self.addLabel(u"<font=2>" + self.getLegend(aColors[:3], self.getSourceNames()[:3]) + u"</font>", iX + 12, iY + 36)
		aRows = []
		for iYield in dYields.keys():
			aValues = dYields[iYield]
			if self.bGoodsAmount:
				iSum = aValues[MS_MARKET_AMOUNT] + aValues[MS_CUSTOM_AMOUNT] + aValues[MS_SURPLUS_AMOUNT]
			else:
				iSum = aValues[MS_MARKET_GOLD] + aValues[MS_CUSTOM_GOLD] + aValues[MS_SURPLUS_GOLD]
			if iSum > 0:
				aRows.append((iSum, iYield))
		aRows.sort()
		aRows.reverse()
		if len(aRows) == 0:
			self.addText(u"<font=2>" + localText.getText("TXT_KEY_WTP_MS_NO_DATA", ()) + u"</font>", iX + 12, iY + 70, iW - 24, 60)
			return
		aBars = []
		szSuffix = self.productionSuffix(self.bGoodsAmount)
		for (iSum, iYield) in aRows:
			aValues = dYields[iYield]
			if self.bGoodsAmount:
				aPieces = [(aValues[MS_MARKET_AMOUNT], aColors[0]), (aValues[MS_CUSTOM_AMOUNT], aColors[1]), (aValues[MS_SURPLUS_AMOUNT], aColors[2])]
			else:
				aPieces = [(aValues[MS_MARKET_GOLD], aColors[0]), (aValues[MS_CUSTOM_GOLD], aColors[1]), (aValues[MS_SURPLUS_GOLD], aColors[2])]
			aBars.append((self.cut(self.yieldLabel(iYield), 26), iSum, aPieces, szSuffix))
		self.drawPagedBars(aBars, iX + 12, iY + 68, iW - 24, self.cardRows(iH, 68), PAGE_GOODS, iY + iH)
		# a transparent button over each row of the page: the click shows the good by colony
		self.aBestRows = self.addPagedRowButtons([tRow[1] for tRow in aRows], PAGE_GOODS, iX, iY, iW, iH, "MSBest", BTN_GOODS_ROW, 68)

	# the good of one row of the best goods, by colony (all colonies, not only the one of the dropdown; that one is highlighted): market, custom house and overflow sold,
	# by the gold or the amount as the list of the goods; a click on the title still switches gold / amount, a click below it goes back to the list of the goods
	def drawGoodByColony(self, iX, iY, iW, iH):
		szGood = gc.getYieldInfo(self.iBestGood).getDescription()
		self.addCard(localText.getText("TXT_KEY_WTP_MS_CH_GOOD_BY_COLONY", (szGood, self.rankingIcon(self.bGoodsAmount))), iX, iY, iW, iH)
		self.addPeriodNote(iX, iY, iW, iH)
		if self.bGoodsAmount:
			aIndex = [MS_MARKET_AMOUNT, MS_CUSTOM_AMOUNT, MS_SURPLUS_AMOUNT]
		else:
			aIndex = [MS_MARKET_GOLD, MS_CUSTOM_GOLD, MS_SURPLUS_GOLD]
		self.addLabel(u"<font=1>" + localText.getText("TXT_KEY_WTP_MS_GOODS_HINT_BACK", ()) + u"</font>", iX + iW - 12, iY + 12, CvUtil.FONT_RIGHT_JUSTIFY, 340, 24)
		aColors = self.getSourceColors()
		self.addLabel(u"<font=2>" + self.getLegend(aColors[:3], self.getSourceNames()[:3]) + u"</font>", iX + 12, iY + 36)
		cHighlight = self.getColor("COLOR_HIGHLIGHT_TEXT", "COLOR_YELLOW")
		aRows = []
		for (szName, iCity) in self.aCities:
			aValues = self.dStats.get(iCity, {}).get(self.iBestGood)
			if aValues is None:
				continue
			aSums = [aValues[aIndex[0]], aValues[aIndex[1]], aValues[aIndex[2]]]
			iSum = aSums[0] + aSums[1] + aSums[2]
			if iSum <= 0:
				continue
			szLabel = self.cut(szName, 24)
			if iCity == self.iCity:
				szLabel = self.colorTag(cHighlight) + szLabel + u"</color>"
			aRows.append((iSum, szLabel, aSums))
		aRows.sort()
		aRows.reverse()
		aBars = []
		if len(aRows) == 0:
			self.addText(u"<font=2>" + localText.getText("TXT_KEY_WTP_MS_NO_DATA", ()) + u"</font>", iX + 12, iY + 70, iW - 24, 60)
		else:
			szSuffix = self.productionSuffix(self.bGoodsAmount)
			for (iSum, szLabel, aSums) in aRows:
				aBars.append((szLabel, iSum, [(aSums[0], aColors[0]), (aSums[1], aColors[1]), (aSums[2], aColors[2])], szSuffix))
			self.drawPagedBars(aBars, iX + 12, iY + 68, iW - 24, self.cardRows(iH, 68), PAGE_GOODS, iY + iH)
		# below the title: back to the list of the goods (the rows, not the buttons of the pages); the title: gold / amount (as in the list)
		self.addPagedBackButton(len(aBars), PAGE_GOODS, iX, iY, iW, iH, "MSBestBack", BTN_GOODS_BACK, 34, 68)
		self.getScreen().setButtonGFC(self.newName("MSGoods"), u"", "", iX, iY, iW, 34, WidgetTypes.WIDGET_GENERAL, BTN_GOODS, -1, ButtonStyles.BUTTON_STYLE_LABEL)

	def drawLostCard(self, dYields, iX, iY, iW, iH):
		cRed = self.getSourceColors()[3]
		self.aLostRows = []
		if self.iLostGood >= 0:
			self.drawLostByColony(iX, iY, iW, iH, cRed)
			return
		self.addCard(localText.getText("TXT_KEY_WTP_MS_CH_LOST", ()), iX, iY, iW, iH)
		self.addPeriodNote(iX, iY, iW, iH)
		self.addLabel(u"<font=1>" + localText.getText("TXT_KEY_WTP_MS_LOST_HINT", ()) + u"</font>", iX + iW - 12, iY + 12, CvUtil.FONT_RIGHT_JUSTIFY, 260, 24)
		aRows = []
		for iYield in dYields.keys():
			if dYields[iYield][MS_LOST_VALUE] > 0:
				aRows.append((dYields[iYield][MS_LOST_VALUE], iYield))
		aRows.sort()
		aRows.reverse()
		if len(aRows) == 0:
			self.addText(u"<font=2>" + localText.getText("TXT_KEY_WTP_MS_NO_LOSS", ()) + u"</font>", iX + 12, iY + 44, iW - 24, 60)
			return
		aBars = []
		for (iValue, iYield) in aRows:
			szLabel = self.cut(self.yieldLabel(iYield), 18) + u" (" + self.groupDigits(dYields[iYield][MS_LOST_AMOUNT]) + u" %c)" % gc.getYieldInfo(YieldTypes.YIELD_TRADE_GOODS).getChar() # behind the amount: the small box (as in the tiles)
			aBars.append((szLabel, iValue, [(iValue, cRed)], self.gold()))
		self.addLabel(u"<font=2>" + localText.getText("TXT_KEY_WTP_MS_LOST_NOTE", ()) + u"</font>", iX + 12, iY + 36)
		self.drawPagedBars(aBars, iX + 12, iY + 68, iW - 24, self.cardRows(iH, 68), PAGE_LOST, iY + iH)
		# a transparent button over each row of the page: the click shows the good by colony
		self.aLostRows = self.addPagedRowButtons([tRow[1] for tRow in aRows], PAGE_LOST, iX, iY, iW, iH, "MSLost", BTN_LOST, 68)

	# the lost good of one row, by colony (all colonies, not only the one of the dropdown; that one is highlighted): the value lost and, in brackets, the amount; a click
	# anywhere on the card goes back to the list of the goods
	def drawLostByColony(self, iX, iY, iW, iH, cRed):
		self.addCard(localText.getText("TXT_KEY_WTP_MS_CH_LOST_BY_COLONY", (gc.getYieldInfo(self.iLostGood).getDescription(),)), iX, iY, iW, iH)
		self.addPeriodNote(iX, iY, iW, iH)
		self.addLabel(u"<font=1>" + localText.getText("TXT_KEY_WTP_MS_LOST_HINT_BACK", ()) + u"</font>", iX + iW - 12, iY + 12, CvUtil.FONT_RIGHT_JUSTIFY, 260, 24)
		cHighlight = self.getColor("COLOR_HIGHLIGHT_TEXT", "COLOR_YELLOW")
		aRows = []
		for (szName, iCity) in self.aCities:
			aValues = self.dStats.get(iCity, {}).get(self.iLostGood)
			if aValues is None or aValues[MS_LOST_VALUE] <= 0:
				continue
			szLabel = self.cut(szName, 18)
			if iCity == self.iCity:
				szLabel = self.colorTag(cHighlight) + szLabel + u"</color>"
			aRows.append((aValues[MS_LOST_VALUE], szLabel + u" (" + self.groupDigits(aValues[MS_LOST_AMOUNT]) + u" %c)" % gc.getYieldInfo(YieldTypes.YIELD_TRADE_GOODS).getChar()))
		aRows.sort()
		aRows.reverse()
		if len(aRows) == 0:
			self.addText(u"<font=2>" + localText.getText("TXT_KEY_WTP_MS_NO_LOSS", ()) + u"</font>", iX + 12, iY + 44, iW - 24, 60)
		else:
			self.addLabel(u"<font=2>" + localText.getText("TXT_KEY_WTP_MS_LOST_NOTE", ()) + u"</font>", iX + 12, iY + 36)
			aBars = []
			for (iValue, szLabel) in aRows:
				aBars.append((szLabel, iValue, [(iValue, cRed)], self.gold()))
			self.drawPagedBars(aBars, iX + 12, iY + 68, iW - 24, self.cardRows(iH, 68), PAGE_LOST, iY + iH)
		# a click on the card (the title and the rows, not the buttons of the pages) goes back to the goods
		self.addPagedBackButton(len(aRows), PAGE_LOST, iX, iY, iW, iH, "MSLostBack", BTN_LOST_BACK, 0, 68)

	# the shares: gold by source, the custom house by port, the overflow sold against lost (amount)
	def drawSharesCard(self, dYields, iX, iY, iW, iH):
		self.addCard(localText.getText("TXT_KEY_WTP_MS_CH_SHARES", ()), iX, iY, iW, iH)
		self.addPeriodNote(iX, iY, iW, iH)
		aTotals = [0] * NUM_MS
		for iYield in dYields.keys():
			for i in range(NUM_MS):
				aTotals[i] += dYields[iYield][i]
		aColors = self.getSourceColors()
		cEurope = self.getColor("COLOR_WATER_TEXT", "COLOR_CITY_BLUE")
		cAfrica = self.getColor("COLOR_YELLOW", "COLOR_CITY_BLUE")
		iSold = aTotals[MS_MARKET_AMOUNT] + aTotals[MS_CUSTOM_AMOUNT] + aTotals[MS_SURPLUS_AMOUNT]
		aShares = [
			("TXT_KEY_WTP_MS_SHARE_SOURCES", [aTotals[MS_MARKET_GOLD], aTotals[MS_CUSTOM_GOLD], aTotals[MS_SURPLUS_GOLD]], aColors[:3], self.getSourceNames()[:3]),
			("TXT_KEY_WTP_MS_SHARE_PORT", [aTotals[MS_CUSTOM_GOLD] - aTotals[MS_CUSTOM_AFRICA_GOLD], aTotals[MS_CUSTOM_AFRICA_GOLD]], [cEurope, cAfrica], [localText.getText("TXT_KEY_WTP_HARBOR_EUROPE", ()), localText.getText("TXT_KEY_WTP_HARBOR_AFRICA", ())]),
			("TXT_KEY_WTP_MS_SHARE_SOLD_LOST", [iSold, aTotals[MS_LOST_AMOUNT]], [aColors[0], aColors[3]], [localText.getText("TXT_KEY_WTP_MS_SOLD", ()), localText.getText("TXT_KEY_WTP_MS_LEG_LOST", ())])]
		iRowY = iY + 44
		for (szKey, aValues, aShareColors, aNames) in aShares:
			iSum = 0
			for iValue in aValues:
				iSum += max(0, iValue)
			self.addLabel(u"<font=2b>" + localText.getText(szKey, ()) + u"</font>", iX + 12, iRowY)
			iRowY += 26
			aFractions = []
			for iValue in aValues:
				if iSum > 0:
					aFractions.append(float(max(0, iValue)) / iSum)
				else:
					aFractions.append(0.0)
			self.addBar(iX + 12, iRowY, iW - 24, 22, aFractions, aShareColors)
			iRowY += 28
			# the legend with the percentages
			aLegendNames = []
			for i in range(len(aNames)):
				iPercent = 0
				if iSum > 0:
					iPercent = 100 * max(0, aValues[i]) / iSum
				aLegendNames.append(u"%s %d%%" % (aNames[i], iPercent))
			self.addLabel(u"<font=2>" + self.getLegend(aShareColors, aLegendNames) + u"</font>", iX + 12, iRowY)
			iRowY += 40

	# the headers of a table of the goods (the goods and the colonies): the names, the widths (the first column and the one of the average price are narrower than the others,
	# the stock needed a column too) and, with bSort, the sorting mark and a transparent button over each header (the header of the game reports no clicks)
	# (it makes the table too, so that a heading of two lines has its room: see addHeadedTable; iH: the height of the table with its headings)
	def addTableColumns(self, szTable, aColumns, iX, iY, iTableW, iH, bSort):
		iFirstW = 190
		iPriceW = 90
		iOtherW = (iTableW - iFirstW - iPriceW - 20) / (len(aColumns) - 2)
		aWidths = [iOtherW] * len(aColumns)
		aWidths[0] = iFirstW
		aWidths[len(aColumns) - 1] = iPriceW
		iSortCol = -1
		if bSort:
			iSortCol = self.iSortCol
		self.addHeadedTable(szTable, aColumns, aWidths, iX + 12, iY + 40, iTableW, iH, iSortCol, self.bSortDesc, BTN_SORT, bSort)

	# a table with the headings of the texts aColumns in the widths aWidths; the column iSortCol is the one it is sorted by: highlighted, with the direction (v: biggest first,
	# ^: smallest first); with bSort a transparent button over each header (the header of the game reports no clicks; its data is iButtonBase + the column). A heading that does
	# not fit its column gets two lines (CvTroLook.addHeadedTable); the result is the height of the extra band of the first lines
	def addHeadedTable(self, szTable, aColumns, aWidths, iX, iY, iW, iH, iSortCol, bSortDesc, iButtonBase, bSort):
		screen = self.getScreen()
		aTexts = []
		aMarks = []
		aOpens = []
		for i in range(len(aColumns)):
			aTexts.append(localText.getText(aColumns[i], ()))
			if i == iSortCol:
				if bSortDesc:
					aMarks.append(u" v")
				else:
					aMarks.append(u" ^")
				aOpens.append(self.colorTag(self.getColor("COLOR_HIGHLIGHT_TEXT", "COLOR_YELLOW")))
			else:
				aMarks.append(u"")
				aOpens.append(u"")
		iBand = CvTroLook.addHeadedTable(screen, szTable, self.newName("MSHead"), aTexts, aWidths, aMarks, aOpens, iX, iY, iW, iH)
		if bSort:
			iColX = iX
			for i in range(len(aColumns)):
				screen.setButtonGFC(self.newName("MSSort"), u"", "", iColX, iY, aWidths[i], iBand + CvTroLook.HEAD_H, WidgetTypes.WIDGET_GENERAL, iButtonBase + i, -1, ButtonStyles.BUTTON_STYLE_LABEL)
				iColX += aWidths[i]
		return iBand

	# one row of a table of the goods: the name (a good or a colony), the sales and the losses, the stock and the average price of a piece that was sold (all ways together)
	def addTableRow(self, szTable, szName, aValues, iStock, nColumns):
		screen = self.getScreen()
		cRed = self.getSourceColors()[3]
		iRow = screen.appendTableRow(szTable)
		screen.setTableText(szTable, 0, iRow, u"<font=2>" + szName + u"</font>", "", WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_LEFT_JUSTIFY)
		aCells = [aValues[MS_MARKET_AMOUNT], aValues[MS_MARKET_GOLD], aValues[MS_CUSTOM_AMOUNT], aValues[MS_CUSTOM_GOLD], aValues[MS_SURPLUS_AMOUNT], aValues[MS_SURPLUS_GOLD], aValues[MS_LOST_AMOUNT], aValues[MS_LOST_VALUE]]
		for i in range(len(aCells)):
			szCell = u""
			if aCells[i] != 0:
				szCell = self.groupDigits(aCells[i])
				if i >= 6:
					szCell = self.colorTag(cRed) + szCell + u"</color>"
			screen.setTableText(szTable, 1 + i, iRow, u"<font=2>" + szCell + u"</font>", "", WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_RIGHT_JUSTIFY)
		# the stock now (empty: none)
		szStock = u""
		if iStock != 0:
			szStock = self.groupDigits(iStock)
		screen.setTableText(szTable, nColumns - 2, iRow, u"<font=2>" + szStock + u"</font>", "", WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_RIGHT_JUSTIFY)
		iGold = aValues[MS_MARKET_GOLD] + aValues[MS_CUSTOM_GOLD] + aValues[MS_SURPLUS_GOLD]
		iSoldAmount = aValues[MS_MARKET_AMOUNT] + aValues[MS_CUSTOM_AMOUNT] + aValues[MS_SURPLUS_AMOUNT]
		szPrice = u""
		if iSoldAmount > 0:
			iPrice10 = (10 * iGold + iSoldAmount / 2) / iSoldAmount
			szPrice = u"%d,%d" % (iPrice10 / 10, iPrice10 % 10)
		screen.setTableText(szTable, nColumns - 1, iRow, u"<font=2>" + szPrice + u"</font>", "", WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_RIGHT_JUSTIFY)

	# the columns of the tables of the goods: the first one is the good or the colony, the last two are the stock and the average price
	def getTableColumns(self, szFirst):
		return [szFirst, "TXT_KEY_WTP_MS_COL_MARKET_AMOUNT", "TXT_KEY_WTP_MS_COL_MARKET_GOLD", "TXT_KEY_WTP_MS_COL_CUSTOM_AMOUNT", "TXT_KEY_WTP_MS_COL_CUSTOM_GOLD", "TXT_KEY_WTP_MS_COL_SURPLUS_AMOUNT", "TXT_KEY_WTP_MS_COL_SURPLUS_GOLD", "TXT_KEY_WTP_MS_COL_LOST_AMOUNT", "TXT_KEY_WTP_MS_COL_LOST_VALUE", "TXT_KEY_WTP_MS_COL_STOCK", "TXT_KEY_WTP_MS_COL_PRICE"]

	# the table of all goods (sorted by the gold, the most first, until a click on a header sorts it by that column); Shift + click (or right click, or a double click) on a row
	# shows that good by colony (drawTableByColony)
	def drawTableCard(self, dYields, iX, iY, iW, iH):
		if self.iTableGood >= 0:
			self.drawTableByColony(iX, iY, iW, iH)
			return
		self.addCard(localText.getText("TXT_KEY_WTP_MS_CH_TABLE", ()), iX, iY, iW, iH)
		self.addLabel(u"<font=1>" + localText.getText("TXT_KEY_WTP_MS_HINT_ROW", ()) + u"</font>", iX + iW - 12, iY + 12, CvUtil.FONT_RIGHT_JUSTIFY, 520, 24)
		screen = self.getScreen()
		szTable = self.newName("MSTable")
		aColumns = self.getTableColumns("TXT_KEY_WTP_MS_COL_GOOD")
		dStock = self.getStockOfChosen()
		iTableW = iW - 24
		self.addPeriodNote(iX, iY, iW, iH)
		self.addTableColumns(szTable, aColumns, iX, iY, iTableW, iH - 76, True) # (below the table: the period, addPeriodNote)
		aRows = []
		iSortCol = self.iSortCol
		for iYield in dYields.keys():
			aValues = dYields[iYield]
			iGoldSum = aValues[MS_MARKET_GOLD] + aValues[MS_CUSTOM_GOLD] + aValues[MS_SURPLUS_GOLD]
			iSoldSum = aValues[MS_MARKET_AMOUNT] + aValues[MS_CUSTOM_AMOUNT] + aValues[MS_SURPLUS_AMOUNT]
			if iSortCol < 0:
				aKey = iGoldSum
			elif iSortCol == 0:
				aKey = gc.getYieldInfo(iYield).getDescription()
			elif iSortCol == len(aColumns) - 1:
				# the average price (as it is shown: tenths)
				aKey = 0
				if iSoldSum > 0:
					aKey = (10 * iGoldSum + iSoldSum / 2) / iSoldSum
			elif iSortCol == len(aColumns) - 2:
				aKey = dStock.get(iYield, 0)
			else:
				aKey = [aValues[MS_MARKET_AMOUNT], aValues[MS_MARKET_GOLD], aValues[MS_CUSTOM_AMOUNT], aValues[MS_CUSTOM_GOLD], aValues[MS_SURPLUS_AMOUNT], aValues[MS_SURPLUS_GOLD], aValues[MS_LOST_AMOUNT], aValues[MS_LOST_VALUE]][iSortCol - 1]
			# (ties: by the gold of the sales, then by the lost value, so the order stays the same from click to click)
			aRows.append((aKey, iGoldSum, aValues[MS_LOST_VALUE], iYield))
		aRows.sort()
		if self.bSortDesc:
			aRows.reverse()
		self.aTableRows = []
		for tRow in aRows:
			iYield = tRow[3]
			self.aTableRows.append(iYield)
			self.addTableRow(szTable, self.yieldLabel(iYield), dYields[iYield], dStock.get(iYield, 0), len(aColumns))
		if len(aRows) == 0:
			self.addText(u"<font=2>" + localText.getText("TXT_KEY_WTP_MS_NO_DATA", ()) + u"</font>", iX + 24, iY + 80, iW - 48, 60)

	# the good of the table by colony: all colonies (not only the one of the dropdown; that one is highlighted), the same columns as the table of the goods, the most gold of the
	# sales first; a click on a colony shows the curve of the good for that colony, a click on the title (or Shift + click on a row) goes back to the table of the goods
	def drawTableByColony(self, iX, iY, iW, iH):
		self.addCard(localText.getText("TXT_KEY_WTP_MS_CH_TABLE_BY_COLONY", (gc.getYieldInfo(self.iTableGood).getDescription(),)), iX, iY, iW, iH)
		self.addLabel(u"<font=1>" + localText.getText("TXT_KEY_WTP_MS_HINT_TABLE_BACK", ()) + u"</font>", iX + iW - 12, iY + 12, CvUtil.FONT_RIGHT_JUSTIFY, 520, 24)
		screen = self.getScreen()
		screen.setButtonGFC(self.newName("MSTableBack"), u"", "", iX, iY, iW, 34, WidgetTypes.WIDGET_GENERAL, BTN_TABLE_BACK, -1, ButtonStyles.BUTTON_STYLE_LABEL)
		szTable = self.newName("MSTable")
		aColumns = self.getTableColumns("TXT_KEY_WTP_MS_COL_COLONY")
		iTableW = iW - 24
		self.addPeriodNote(iX, iY, iW, iH)
		self.addTableColumns(szTable, aColumns, iX, iY, iTableW, iH - 76, False) # (below the table: the period, addPeriodNote)
		cHighlight = self.getColor("COLOR_HIGHLIGHT_TEXT", "COLOR_YELLOW")
		aRows = []
		for (szName, iCity) in self.aCities:
			aValues = self.dStats.get(iCity, {}).get(self.iTableGood)
			iStock = 0
			pCity = self.player.getCity(iCity)
			if pCity != None and not pCity.isNone():
				iStock = pCity.getYieldStored(self.iTableGood)
			if aValues is None:
				aValues = [0] * NUM_MS
			if iStock == 0 and aValues == [0] * NUM_MS:
				continue
			iGoldSum = aValues[MS_MARKET_GOLD] + aValues[MS_CUSTOM_GOLD] + aValues[MS_SURPLUS_GOLD]
			aRows.append((iGoldSum, aValues[MS_LOST_VALUE], szName, iCity, aValues, iStock))
		aRows.sort()
		aRows.reverse()
		self.aTableRows = []
		for (iGoldSum, iLost, szName, iCity, aValues, iStock) in aRows:
			self.aTableRows.append(iCity) # (a click on the row: the curve of the good for this colony)
			szLabel = szName
			if iCity == self.iCity:
				szLabel = self.colorTag(cHighlight) + szName + u"</color>"
			self.addTableRow(szTable, szLabel, aValues, iStock, len(aColumns))
		if len(aRows) == 0:
			self.addText(u"<font=2>" + localText.getText("TXT_KEY_WTP_MS_NO_DATA", ()) + u"</font>", iX + 24, iY + 80, iW - 48, 60)

	# --- input ---

	def handleInput(self, inputClass):
		if inputClass.getNotifyCode() == NotifyCode.NOTIFY_CHARACTER:
			if inputClass.getData() == int(InputTypes.KB_ESCAPE):
				self.getScreen().hideScreen()
				return 1
			return 0
		if inputClass.getNotifyCode() == NotifyCode.NOTIFY_LISTBOX_ITEM_SELECTED:
			if inputClass.getFunctionName()[:7] == "MSTable":
				# a click on a row of the table of the goods (the game cuts the digits off the end of the name of a widget in its events; the row is reported in the mouse Y):
				# the curve of that good, with the last 20 turns first
				iRow = inputClass.getMouseY()
				bShift = (inputClass.getFlags() & MouseFlags.MOUSE_RBUTTONUP) or CyInterface().shiftKey() # (the game reports no right click of a table: Shift + click and the double click do the same)
				if self.iTableGood >= 0:
					# the table of one good by colony: Shift + click (or right click) or a double click goes back to the goods, a click on a colony shows the curve of the good for that colony
					# (the first click of a double click already shows that curve; the second one goes back and shows the good of all colonies)
					fNowBack = time.clock() # (not time.time(): it does not advance between the frames of the game)
					bBack = iRow >= 0 and iRow < len(self.aTableRows) and self.aTableRows[iRow] == self.tLastTableClick[0] and fNowBack - self.tLastTableClick[1] < 0.5
					if bShift or bBack:
						self.tLastTableClick = (None, 0.0)
						if bBack:
							self.iGoodCity = -1
						self.iTableGood = -1
						self.drawDashboard()
					elif iRow >= 0 and iRow < len(self.aTableRows):
						self.tLastTableClick = (self.aTableRows[iRow], fNowBack)
						self.iGood = self.iTableGood
						self.iGoodCity = self.aTableRows[iRow]
						self.keepPeriod()
						self.drawDashboard()
					return 1
				if iRow >= 0 and iRow < len(self.aTableRows):
					iYield = self.aTableRows[iRow]
					fNow = time.clock() # (not time.time(): it does not advance between the frames of the game)
					if bShift or (iYield == self.tLastTableClick[0] and fNow - self.tLastTableClick[1] < 0.5):
						# Shift + click, right click or a double click (two clicks on the same row within half a second): this good by colony
						self.tLastTableClick = (None, 0.0)
						self.iTableGood = iYield
						self.drawDashboard()
						return 1
					self.tLastTableClick = (iYield, fNow)
					self.iGood = iYield
					self.iGoodCity = -1
					self.keepPeriod() # (the chosen period stays; the whole game becomes the last 20 turns: the view and the tiles follow)
					self.drawDashboard()
				return 1
			if inputClass.getFunctionName() == "MSCity":
				screen = self.getScreen()
				self.iCity = screen.getPullDownData("MSCity", screen.getSelectedPullDownID("MSCity"))
				self.aPage = [0] * NUM_PAGES
				self.drawDashboard()
				return 1
		elif inputClass.getNotifyCode() == NotifyCode.NOTIFY_CLICKED:
			if inputClass.getButtonType() == WidgetTypes.WIDGET_GENERAL:
				iData = inputClass.getData1()
				if iData == BTN_EXIT:
					self.getScreen().hideScreen()
					return 1
				elif iData >= BTN_KPI and iData < BTN_KPI + 7:
					iTile = iData - BTN_KPI
					if inputClass.getFlags() & MouseFlags.MOUSE_RBUTTONUP:
						# right click: back to the view as it is chosen above
						self.aKpiWindow[iTile] = 0
					else:
						self.aKpiWindow[iTile] = (self.aKpiWindow[iTile] + 1) % len(KPI_WINDOWS)
					self.drawDashboard()
					return 1
				elif iData >= BTN_PAGE and iData < BTN_PAGE + 2 * NUM_PAGES:
					self.stepPage(iData)
					self.drawDashboard()
					return 1
				elif iData == BTN_LOST_BACK:
					self.iLostGood = -1
					self.aPage[PAGE_LOST] = 0
					self.drawDashboard()
					return 1
				elif iData == BTN_COLONIES_BACK:
					self.iBestCity = -1
					self.aPage[PAGE_COLONIES] = 0
					self.drawDashboard()
					return 1
				elif iData >= BTN_COLONIES_ROW and iData < BTN_COLONIES_ROW + 40:
					iRow = iData - BTN_COLONIES_ROW
					if iRow < len(self.aBestCityRows):
						self.iBestCity = self.aBestCityRows[iRow]
						self.aPage[PAGE_COLONIES] = 0
						self.drawDashboard()
					return 1
				elif iData == BTN_GOODS_BACK:
					self.iBestGood = -1
					self.aPage[PAGE_GOODS] = 0
					self.drawDashboard()
					return 1
				elif iData >= BTN_GOODS_ROW and iData < BTN_GOODS_ROW + 40:
					iRow = iData - BTN_GOODS_ROW
					if iRow < len(self.aBestRows):
						self.iBestGood = self.aBestRows[iRow]
						self.aPage[PAGE_GOODS] = 0
						self.drawDashboard()
					return 1
				elif iData >= BTN_LOST and iData < BTN_LOST + 40:
					iRow = iData - BTN_LOST
					if iRow < len(self.aLostRows):
						self.iLostGood = self.aLostRows[iRow]
						self.aPage[PAGE_LOST] = 0
						self.drawDashboard()
					return 1
				elif iData >= BTN_SORT and iData < BTN_SORT + 20:
					# a click on the header of a column of the table of the goods (right click: standard sorting): the same column turns the direction, another one starts with the biggest first
					# (the names with A first)
					iCol = iData - BTN_SORT
					if inputClass.getFlags() & MouseFlags.MOUSE_RBUTTONUP:
						# right click: back to the standard sorting (by the gold of the sales)
						self.iSortCol = -1
						self.bSortDesc = True
					elif iCol == self.iSortCol:
						self.bSortDesc = not self.bSortDesc
					else:
						self.iSortCol = iCol
						self.bSortDesc = (iCol != 0)
					self.drawDashboard()
					return 1
				elif iData == BTN_COLONIES:
					self.bColoniesAmount = not self.bColoniesAmount
					self.drawDashboard()
					return 1
				elif iData == BTN_GOODS:
					self.bGoodsAmount = not self.bGoodsAmount
					self.drawDashboard()
					return 1
				elif iData == BTN_TABLE_BACK:
					self.iTableGood = -1
					self.drawDashboard()
					return 1
				elif iData == BTN_GOOD_BACK:
					self.iGood = -1
					self.iGoodCity = -1
					self.drawDashboard()
					return 1
				elif iData == BTN_CHART and CyInterface().shiftKey():
					# Shift + click: the start, then the end of a range of turns (the right click goes back to the periods)
					self.rangeShiftClick()
					self.drawDashboard()
					return 1
				elif iData == BTN_TREASURY:
					self.bShowTreasury = not self.bShowTreasury
					self.drawDashboard()
					return 1
				elif iData == BTN_CHART:
					# a click on the curve steps the period like the button of the view (right click: the whole game): the view, its text and all tiles follow
					self.setView(CvTroLook.nextPeriod(self.iChartWin, inputClass.getFlags() & MouseFlags.MOUSE_RBUTTONUP))
					self.drawDashboard()
					return 1
				elif iData == BTN_EXPORT:
					self.exportXlsx()
					return 1
				elif iData == BTN_VIEW:
					# a click steps the period of the view (the whole game, the last 20, 40, 60, 100 turns, again the whole game), right click: the whole game; the curve takes the period too
					self.setView(CvTroLook.nextPeriod(self.iView, inputClass.getFlags() & MouseFlags.MOUSE_RBUTTONUP))
					self.drawDashboard()
					return 1
		return 0

	def update(self, fDelta):
		try:
			self.updateHover()
		except:
			# (an error in the text under the cursor goes to PythonErr.log, once: update runs every frame)
			if not getattr(self, "bHoverError", False):
				self.bHoverError = True
				import traceback
				traceback.print_exc()
		return 0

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
