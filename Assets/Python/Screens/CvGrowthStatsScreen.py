## WTP: Growth and production: how the colonies of the player grow and what they produce. A dashboard like the one of the markets (it uses its helpers): tiles with the
## key figures (a click steps their time window), a curve that a click on its title switches (colonies, citizens, working and idle colonists, value of the production),
## rankings of the goods and the colonies (a click on the title switches between gold and amount, pages for what does not fit), a table of the goods (production, consumption,
## surplus, stock) and the citizens of the colonies. A click on a good of the table chooses it for the curves (amounts of that good instead of the value in gold). The button of the
## view (or a click on the curve) sets the period of the whole window: the curve, the tiles, the rankings and the tables follow it (the period is named at the bottom left of
## the cards). Opened from the Large Logistics Manager (button on its left side) over it: closing it (exit or Esc) shows the
## manager again, which stayed open below.
## The figures come from the DLL (CyPlayer.getGrowthHistoryData, CyCity.getGrowthHistoryData: one row per turn, the last 300 turns, only for the human player,
## also during the autoplay); they are counted since the version that brought them. The value in gold is the amount at the price that Europe pays now.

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
BTN_KPI = 40050 # + the number of the tile
BTN_VIEW = 40002 # the button of the view (right of the dropdown of the colonies): steps the period like a click on the curve
BTN_CHART = 40003 # the curve itself (BTN_CHART of CvMarketStatsScreen): the click steps the period of the curve
CHART_WINDOWS = CvTroLook.TURN_PERIODS # the periods of the curve: the whole game, the current turn, or the last turns (the first click of the view: the current turn)
BTN_CURVE = 40300 # the title of the curve: the next diagram
BTN_GOODS = 40301 # the title of the ranking of the goods: gold / amount
BTN_COLONIES = 40302 # the title of the ranking of the colonies: gold / amount
BTN_TABLE = 40303 # the title of the table: the goods or the production chains (raw material -> product)
BTN_SORT = 40100 # + 20 * (0: table of the goods, 1: table of the chains) + the column: the click on a header sorts the table
BTN_CHAIN_BACK = 40328 # the title of the card of one chain by colony: a click goes back to the table of the chains
BTN_STOCK_BACK = 40329 # the card of the stock in the view of one good: a click goes back to the goods
BTN_STOCK = 40330 # + the row of the card of the stock: a click shows that good by colony
BTN_PGOOD_BACK = 40327 # the card of the production by good in the view of one good: a click below the title goes back to the goods
BTN_PCITY_BACK = 40326 # the card of the production by colony in the view of one colony: a click below the title goes back to the colonies
BTN_TABLE_GOOD_BACK = 40325 # the title of the table of one good by colony: a click goes back to the table of the goods
BTN_PGOOD_ROW = 40400 # + the row of the card of the production by good: a click shows that good by colony
BTN_PCITY_ROW = 40500 # + the row of the card of the production by colony: a click shows that colony by good
BTN_PAGE = 40310 # + 2 * (the number of the card) + 0 (the page before) or 1 (the next page)

KPI_WINDOWS = CvMarketStatsScreen.KPI_WINDOWS
NUM_KPI = 8
KPI_ORDER = [0, 1, 2, 7, 6, 3, 4, 5] # the order of the tiles on the screen (7, the food surplus, and 6, the hammers, stand left of the goods made; the numbers of the tiles stay
# those of their text keys)
CURVE_COLONIES = 0
CURVE_CITIZENS = 1
CURVE_WORK = 2
CURVE_PRODUCTION = 3 # produced and consumed per turn
CURVE_SURPLUS = 4 # produced minus consumed
CURVE_STOCK = 5
CURVE_CHAIN = 6 # produced and consumed raw material and made product of the chain chosen in the table (only after a click on a row of the chains table)
CURVE_FOOD = 7 # the food: made, consumed (citizens and buildings) and the surplus, amounts per turn
NUM_CURVES = 8

# the numbers of a row of the player (CvPlayer::GSP_...) and of a city (CvCity::GS_...) in front of the numbers per good
GSP_COLONIES = 0
GSP_POP = 1
GSP_FIELD = 2
GSP_BUILDING = 3
GSP_IDLE = 4
GSP_UNITS = 5
GSP_SIZE = 6
GS_POP = 0
GS_FIELD = 1
GS_BUILDING = 2
GS_IDLE = 3
GS_SIZE = 4

# the cards with pages
PAGE_GOODS = 0
PAGE_COLONIES = 1
PAGE_STOCK = 2
PAGE_CITIZENS = 3
NUM_PAGES = 4

# set by the Large Logistics Manager when it had to close for this screen: closing this screen opens the manager again
g_FromTRM = False
# the button of a colony in the city screen opens this screen for that colony: the colony that is chosen when it opens (None: all), and the ID of the colony whose city screen
# lies below (-1: not so). Closing the screen brings that city screen back if it was closed meanwhile
g_PresetCity = None
g_FromCity = -1

# the button of a colony in the city screen (CvMainInterface): growth and production of this colony. The screen is shown at once (a popup waits while the city screen is up)
def openForCity(pCity):
	global g_PresetCity, g_FromCity
	try:
		if pCity is None or pCity.isNone():
			return
		g_PresetCity = pCity.getID()
		g_FromCity = pCity.getID()
		import CvScreensInterface
		CvScreensInterface.growthStatsScreen.interfaceScreen()
	except:
		g_PresetCity = None
		g_FromCity = -1
		import traceback
		traceback.print_exc()

class CvGrowthStatsScreen(CvMarketStatsScreen.CvMarketStatsScreen):
	"Growth and production of the colonies (dashboard)"

	def __init__(self):
		CvMarketStatsScreen.CvMarketStatsScreen.__init__(self)
		self.SCREEN_NAME = "GrowthStatsScreen"

	def getScreen(self):
		return CyGInterfaceScreen(self.SCREEN_NAME, CvScreenEnums.GROWTH_STATS_SCREEN)

	def interfaceScreen(self):
		global g_PresetCity
		screen = self.getScreen()
		if screen.isActive():
			return
		self.player = gc.getPlayer(gc.getGame().getActivePlayer())
		self.dGold = {} # (the base class shows the treasury in the hover of the curve)
		self.bGoodCurve = False # (the base class: the curve of one good of the markets window, no treasury in the text under the cursor; here the treasury is never shown)
		self.iHoverRight = -1 # (the card of the curve sets it left of its hint)
		self.aKpiWindow = [0] * NUM_KPI
		self.iCurve = CURVE_CITIZENS
		self.bGoodsAmount = False # ranking of the goods: gold (standard) or amount
		self.bColoniesAmount = False # the same for the ranking of the colonies
		self.aPage = [0] * NUM_PAGES
		self.aPages = [1] * NUM_PAGES
		self.iPageButton = BTN_PAGE # (the buttons of the pages, see drawPagedBars)
		self.tChainCity = None # the table of the chains: the chain (raw material, product) that is shown by colony (right click on its row), None: all chains
		self.iStockGood = -1 # the card of the stock: the good that is shown by colony (a click on its row), -1: the list of the goods
		self.aStockRows = [] # the goods of the rows of the card of the stock (the page that is shown)
		self.iProdGood = -1 # the card of the production by good: the good that is shown by colony (a click on its row), -1: the list of the goods
		self.aProdRows = [] # the goods of the rows of the card of the production by good (the page that is shown)
		self.iProdCity = -1 # the card of the production by colony: the colony that is shown by good (a click on its row), -1: the list of the colonies
		self.aProdCityRows = [] # the colonies of the rows of the card of the production by colony (the page that is shown)
		self.iCity = -1 # -1: all colonies
		if g_PresetCity is not None:
			self.iCity = g_PresetCity
			g_PresetCity = None
		self.iYield = -1 # the good of the curves: -1: all goods (value in gold)
		self.bChains = True # the table shows the goods (False) or the production chains (True, standard)
		self.iChartWin = 0 # the period of the window (the curve, the tiles, the cards and the tables): the number in CHART_WINDOWS (a click on a row of a table turns the whole game into the last 20 turns)
		self.tChain = None # the chain of the curve CURVE_CHAIN: (raw material, product)
		self.tLastChainClick = (None, 0.0) # the last click on a row of the table of the chains: (chain, time), for the double click
		self.iChainCurveCity = -1 # the colony of the curve CURVE_CHAIN (click on a colony of the table "chain by colony"), -1: the chosen scope
		self.iTableGood = -1 # the table of the goods: the good that is shown by colony (Shift + click, right click or double click on its row), -1: the table of the goods
		self.iGoodCurveCity = -1 # the curves of the good (production, surplus, stock) are the ones of this colony (click on a colony of the table of the good by colony), -1: the chosen scope
		self.tLastGoodClick = (None, 0.0) # the last click on a row of the table of the goods: (good, time), for the double click
		self.aTableRows = [] # what the rows of the table stand for: the good (goods table) or the pair (raw material, product) (chains table); a click on a row shows its curve
		self.aSortCol = [-1, -1] # sorting of the two tables (goods, chains): the column (-1: standard, see drawGoodsTable / drawChainTable) and the direction
		self.aSortDesc = [True, True]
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
		screen.setLabelAt("MSTitle", "MSBackground", u"<font=4b>" + CvTroLook.titleWithTurn(localText, "TXT_KEY_WTP_GS_TITLE", gc.getGame().getGameTurn()) + u"</font>", CvUtil.FONT_CENTER_JUSTIFY, self.XResolution / 2, 26, 0, FontTypes.TITLE_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)
		szExit = u"<font=3b>" + localText.getText("TXT_KEY_PEDIA_SCREEN_EXIT", ()).upper() + u"</font>"
		screen.setButtonGFC("MSExit", szExit, "", self.MARGIN, self.EXIT_Y, self.XResolution - 2 * self.MARGIN, 30, WidgetTypes.WIDGET_GENERAL, BTN_EXIT, -1, ButtonStyles.BUTTON_STYLE_STANDARD)

		self.readPrices()
		self.readRecipes()
		self.readCities()
		self.readHistories()
		self.drawFilters()
		self.drawDashboard()
		return 0

	# --- the data ---

	# the price that Europe pays for a good now (the value of the production in gold)
	# (the yields that are no goods, see isGood, have no price: the game gives them at least 1 gold, that would count bells, culture etc. as gold)
	def readPrices(self):
		self.dPrice = {}
		for iYield in range(YieldTypes.NUM_YIELD_TYPES):
			iPrice = 0
			if self.isGood(iYield):
				try:
					iPrice = self.player.getYieldSellPrice(iYield)
				except:
					iPrice = 0
			self.dPrice[iYield] = iPrice

	# a good that can be loaded and stored (food too); False for bells, culture, education, health, law, happiness, crosses, hammers and the like: they have no price and
	# do not lie in the warehouses, so the sums of the goods (amount made, value in gold, stock) leave them out. The lists by good still show them (in amounts)
	def isGood(self, iYield):
		return gc.getYieldInfo(iYield).isCargo()

	# the production chains: (raw material, product) of every profession that consumes one good and makes another (the game's own list of the professions, so a mod
	# that changes them is followed), sorted by the names
	def readRecipes(self):
		dEdges = {}
		iFood = int(YieldTypes.YIELD_FOOD)
		for iProfession in range(gc.getNumProfessionInfos()):
			kProfession = gc.getProfessionInfo(iProfession)
			aIn = []
			for i in range(kProfession.getNumYieldsConsumed()):
				if kProfession.getYieldsConsumed(i) >= 0:
					aIn.append(kProfession.getYieldsConsumed(i))
			aOut = []
			for i in range(kProfession.getNumYieldsProduced()):
				if kProfession.getYieldsProduced(i) >= 0:
					aOut.append(kProfession.getYieldsProduced(i))
			for iIn in aIn:
				for iOut in aOut:
					# (food is no chain: barley, rice, cassava and the livestock are only ingredients, they make no food by themselves; the butchers stay in the chains of the
					# goods they make besides food: hides, wool, down)
					if iIn != iOut and iOut != iFood:
						dEdges[(iIn, iOut)] = True
		self.aRecipes = dEdges.keys()
		self.aRecipes.sort()

	# the colonies by name (the dropdowns of all windows of the manager); the text of the dropdown is the name and the citizens
	def readCities(self):
		self.aCities = []
		self.dCityLabel = {}
		aSorted = []
		(pCity, iter) = self.player.firstCity(False)
		while pCity:
			self.dCityLabel[pCity.getID()] = pCity.getName() + u" (" + unicode(pCity.getPopulation()) + u")"
			aSorted.append((pCity.getName(), pCity.getID()))
			(pCity, iter) = self.player.nextCity(iter, False)
		aSorted.sort()
		for (szName, iCity) in aSorted:
			self.aCities.append((szName, iCity))

	# the text of the DLL: first line "Y<tab>ids", then "turn<tab>fixed numbers<tab>numbers per good (iGroups each)". The result: list of (turn, fixed numbers, [dict good ->
	# number per group])
	def parseHistory(self, szText, iFixed, iGroups):
		aRows = []
		aIds = []
		for szLine in szText.split(u"\n"):
			aParts = szLine.split(u"\t")
			if len(aParts) < 2:
				continue
			if aParts[0] == u"Y":
				aIds = [int(x) for x in aParts[1:]]
				continue
			try:
				aNumbers = [int(x) for x in aParts]
			except:
				continue
			if len(aNumbers) < 1 + iFixed + iGroups * len(aIds):
				continue
			aGroups = []
			for iGroup in range(iGroups):
				dGroup = {}
				for k in range(len(aIds)):
					iValue = aNumbers[1 + iFixed + k * iGroups + iGroup]
					if iValue != 0:
						dGroup[aIds[k]] = iValue
				aGroups.append(dGroup)
			aRows.append((aNumbers[0], aNumbers[1:1 + iFixed], aGroups))
		return aRows

	def readHistories(self):
		self.aPlayerRows = []
		self.dCityRows = {}
		self.dFoodRaw = {}
		try:
			self.aPlayerRows = self.parseHistory(self.player.getGrowthHistoryData(), GSP_SIZE, 3)
		except:
			self.aPlayerRows = []
		self.foodAsSurplus(self.aPlayerRows, -1)
		(pCity, iter) = self.player.firstCity(False)
		while pCity:
			try:
				self.dCityRows[pCity.getID()] = self.parseHistory(pCity.getGrowthHistoryData(), GS_SIZE, 3)
			except:
				self.dCityRows[pCity.getID()] = []
			self.foodAsSurplus(self.dCityRows[pCity.getID()], pCity.getID())
			(pCity, iter) = self.player.nextCity(iter, False)

	# the food is hardly sold or traded, it feeds the colonists: this window counts it everywhere as its surplus. The food made becomes the surplus (made minus what the
	# citizens and the buildings consume), the food consumed becomes the deficit (0 with a surplus), so made minus consumed stays the same. The real amounts are kept for
	# the diagram of the food (CURVE_FOOD): self.dFoodRaw[(colony or -1 for all, turn)] = (made, consumed)
	def foodAsSurplus(self, aRows, iScope):
		iFood = int(YieldTypes.YIELD_FOOD)
		for (iTurn, aFixed, aGroups) in aRows:
			iMade = aGroups[0].get(iFood, 0)
			iUsed = aGroups[1].get(iFood, 0)
			self.dFoodRaw[(iScope, iTurn)] = (iMade, iUsed)
			for (dGroup, iValue) in ((aGroups[0], max(0, iMade - iUsed)), (aGroups[1], max(0, iUsed - iMade))):
				if iValue != 0:
					dGroup[iFood] = iValue
				elif dGroup.has_key(iFood):
					del dGroup[iFood]

	# the name of a yield; the food is its surplus in this window (see foodAsSurplus)
	def yieldLabel(self, iYield):
		if iYield == int(YieldTypes.YIELD_FOOD):
			return u"%c " % gc.getYieldInfo(iYield).getChar() + localText.getText("TXT_KEY_WTP_GS_FOOD_SURPLUS", ())
		return CvMarketStatsScreen.CvMarketStatsScreen.yieldLabel(self, iYield)

	# the gows of the chosen scope as (turn, colonies, citizens, on plots, in buildings, without work, {good: produced}, {good: consumed}, {good: stored}, units outside the
	# colonies without goods in cargo slots); of all colonies from the history of the player (it keeps the colonies that were lost), of one colony from its own history (units: 0,
	# the units do not belong to a colony)
	def getRows(self):
		aResult = []
		if self.iCity < 0:
			for (iTurn, aFixed, aGroups) in self.aPlayerRows:
				aResult.append((iTurn, aFixed[GSP_COLONIES], aFixed[GSP_POP], aFixed[GSP_FIELD], aFixed[GSP_BUILDING], aFixed[GSP_IDLE], aGroups[0], aGroups[1], aGroups[2], aFixed[GSP_UNITS]))
		else:
			for (iTurn, aFixed, aGroups) in self.dCityRows.get(self.iCity, []):
				aResult.append((iTurn, 1, aFixed[GS_POP], aFixed[GS_FIELD], aFixed[GS_BUILDING], aFixed[GS_IDLE], aGroups[0], aGroups[1], aGroups[2], 0))
		if self.tRange is not None:
			# a chosen range of turns (Shift + click on the curve): the figures "of now" are the ones of its last turn, the tiles that follow the curve count the turns of the range
			aResult = [tRow for tRow in aResult if tRow[0] <= self.tRange[1]]
		return aResult

	# the figure of the curves for the goods of a turn (produced, consumed or stored): the amount of the chosen good, or the value in gold of all goods
	def getCurveValue(self, dGoods, bStock = False):
		if self.iYield >= 0:
			return dGoods.get(self.iYield, 0)
		if bStock:
			iSum = 0
			for iYield in dGoods.keys():
				if self.isGood(iYield):
					iSum += dGoods[iYield]
			return iSum
		return self.getProductionValue(dGoods)

	# the value in gold of the production of a turn
	def getProductionValue(self, dProduced):
		iValue = 0
		for iYield in dProduced.keys():
			iValue += dProduced[iYield] * self.dPrice.get(iYield, 0)
		return iValue

	# the amount of all goods of the production of a turn (the pieces, not their value in gold; without the yields that are no goods, see isGood)
	def getProductionAmount(self, dProduced):
		iAmount = 0
		for iYield in dProduced.keys():
			if self.isGood(iYield):
				iAmount += dProduced[iYield]
		return iAmount

	# the stock of the chosen colonies now (live: the game knows it, the history keeps only the production)
	def getStock(self):
		dStock = {}
		(pCity, iter) = self.player.firstCity(False)
		while pCity:
			if self.iCity < 0 or pCity.getID() == self.iCity:
				for iYield in range(YieldTypes.NUM_YIELD_TYPES):
					iAmount = pCity.getYieldStored(iYield)
					if iAmount > 0:
						dStock[iYield] = dStock.get(iYield, 0) + iAmount
			(pCity, iter) = self.player.nextCity(iter, False)
		return dStock

	# --- the filter ---

	def drawFilters(self):
		screen = self.getScreen()
		screen.addDropDownBoxGFC("MSCity", self.MARGIN, self.FILTER_Y, self.iUnitW, WidgetTypes.WIDGET_GENERAL, -1, -1, FontTypes.GAME_FONT)
		screen.addPullDownString("MSCity", localText.getText("TXT_KEY_WTP_MS_ALL_COLONIES", ()), -1, -1, self.iCity == -1)
		for (szName, iCity) in self.aCities:
			screen.addPullDownString("MSCity", self.dCityLabel.get(iCity, szName), iCity, iCity, self.iCity == iCity)
		self.drawViewButton()
		self.drawExportButton()

	# the button of the view (as in the windows of the markets and of the balance): the period of the window; a click steps it, a right click: the whole game
	def drawViewButton(self):
		screen = self.getScreen()
		if self.tRange is not None:
			szText = localText.getText("TXT_KEY_WTP_MS_VIEW_RANGE", (self.tRange[0], self.tRange[1]))
		elif CHART_WINDOWS[self.iChartWin] == 1:
			szText = localText.getText("TXT_KEY_WTP_GS_VIEW_NOW", ())
		elif CHART_WINDOWS[self.iChartWin] > 0:
			szText = localText.getText("TXT_KEY_WTP_GS_VIEW_LAST", (CHART_WINDOWS[self.iChartWin],))
		else:
			szText = localText.getText("TXT_KEY_WTP_MS_VIEW_TOTAL", ())
		try:
			screen.deleteWidget("MSView")
		except:
			pass
		screen.setButtonGFC("MSView", u"<font=2>" + szText + u"</font>", "", self.MARGIN + self.iUnitW + self.GAP, self.FILTER_Y - 2, self.iUnitW, 34, WidgetTypes.WIDGET_GENERAL, BTN_VIEW, -1, ButtonStyles.BUTTON_STYLE_STANDARD)

	# the rows of the chosen period (the periods of this window: CHART_WINDOWS) and the line that tells it
	def cutChart(self, aRows):
		if self.tRange is not None:
			return CvTroLook.cutRange(aRows, self.tRange)
		if CHART_WINDOWS[self.iChartWin] > 0:
			return aRows[-CHART_WINDOWS[self.iChartWin]:] # (the current turn: one row, the tiles and tables count that one; the curve takes two, see drawCurveCard)
		return aRows

	def periodLabel(self):
		return CvTroLook.rangeText(localText, self.tRange, self.iRangePick, self.iChartWin, CHART_WINDOWS, "TXT_KEY_WTP_MS_CURVE_PERIOD_NOW")

	# a click on a row of a table: the chosen period (or range) stays, the whole game becomes the last 20 turns (the curve of one good or chain is easier to read)
	def keepPeriod(self):
		if self.tRange is None and self.iChartWin == 0:
			self.iChartWin = list(CHART_WINDOWS).index(20)
			self.aKpiWindow = [0] * NUM_KPI

	def exportXlsx(self):
		import CvLlmExport
		CvLlmExport.exportGrowth(self)

	# the data are read once when the window opens (the range of turns needs nothing new); the base class would read the figures of the markets here
	def readData(self):
		pass

	# --- the dashboard ---

	def drawDashboard(self):
		self.clearWidgets()
		self.drawViewButton() # (its text names the period)
		aRows = self.getRows()
		dStock = self.getStock()
		self.drawKpis(aRows, dStock)
		iX1 = self.MARGIN
		iX3 = iX1 + 2 * (self.iUnitW + self.GAP)
		iX4 = iX3 + self.iUnitW + self.GAP
		iWide = 2 * self.iUnitW + self.GAP
		iY1 = self.CARDS_Y
		iY2 = iY1 + self.iCardH + self.GAP
		self.drawCurveCard(aRows, iX1, iY1, iWide, self.iCardH)
		self.drawColoniesCard(iX3, iY1, self.iUnitW, self.iCardH)
		self.drawGoodsCard(aRows, iX4, iY1, self.iUnitW, self.iCardH)
		self.drawTableCard(aRows, dStock, iX1, iY2, iWide, self.iCardH)
		self.drawStockCard(self.getPeriodStock(aRows, dStock), iX3, iY2, self.iUnitW, self.iCardH)
		self.drawCitizensCard(iX4, iY2, self.iUnitW, self.iCardH)

	def signed(self, iNumber):
		if iNumber > 0:
			return u"+" + self.groupDigits(iNumber)
		return self.groupDigits(iNumber)

	# the tiles with the key figures: 0 colonies, 1 colonists at work, 2 citizens and the units outside the colonies, 3 amount of the goods made per turn, 4 their value in gold,
	# 5 goods in stock, 6 hammers per turn, 7 food surplus per turn. A tile counts the turns of the period of the curve (a chosen range, the last turns, the whole game) like
	# the tiles of the markets and of the balance; a click steps a time window of its own (KPI_WINDOWS), a right click (or a new period of the curve) gives it back to the
	# period. The tiles 0 to 2 show the figure of the last turn and its change in the turns counted, 3, 4, 6 and 7 the average per turn, 5 the stock
	def drawKpis(self, aRows, dStock):
		cWhite = self.getColor("COLOR_WHITE", "COLOR_WHITE")
		cGreen = self.getColor("COLOR_POSITIVE_TEXT", "COLOR_CITY_BLUE")
		cRed = self.getColor("COLOR_NEGATIVE_TEXT", "COLOR_CITY_BLUE")
		szNone = localText.getText("TXT_KEY_WTP_GS_NO_DATA_SHORT", ())
		szBox = u" %c" % gc.getYieldInfo(YieldTypes.YIELD_TRADE_GOODS).getChar()
		szHammer = u" %c" % gc.getYieldInfo(YieldTypes.YIELD_HAMMERS).getChar()
		szFood = u" %c" % gc.getYieldInfo(YieldTypes.YIELD_FOOD).getChar()
		tLast = None
		if len(aRows) > 0:
			tLast = aRows[-1]
		aTiles = []
		for iTile in range(NUM_KPI):
			szLabel = localText.getText("TXT_KEY_WTP_GS_TILE_%d" % iTile, ())
			szValue = u"-"
			szSub = szNone
			cColor = cWhite
			if tLast is None:
				aTiles.append((szLabel, szValue, szSub, cColor))
				continue
			# the turns that the tile counts: its own window, or the period of the curve
			bRange = False
			if self.aKpiWindow[iTile] > 0:
				aWin = aRows[-KPI_WINDOWS[self.aKpiWindow[iTile]]:]
			else:
				aWin = self.cutChart(aRows)
				bRange = (self.tRange is not None)
			if len(aWin) == 0:
				aWin = [tLast]
			(iTurn, iColonies, iPop, iField, iBuilding, iIdle, dProduced, dConsumed, dStored, iUnits) = tLast
			if iTile < 3:
				# the figure of the last turn and its change against the first turn counted
				aNow = [iColonies, iField + iBuilding, iPop + iUnits] # (tile 2: the citizens and the units outside the colonies; the goods in cargo slots are no units here)
				tFirst = aWin[0]
				iBefore = [tFirst[1], tFirst[3] + tFirst[4], tFirst[2] + tFirst[9]][iTile]
				iNow = aNow[iTile]
				szValue = self.groupDigits(iNow)
				if tFirst[0] < iTurn:
					iChange = iNow - iBefore
					szSub = localText.getText("TXT_KEY_WTP_GS_SUB_CHANGE", (iTurn - tFirst[0], self.signed(iChange)))
					if iChange > 0:
						cColor = cGreen
					elif iChange < 0:
						cColor = cRed
				elif iTile == 1 and iPop > 0:
					# (no turn before: what the figure is)
					if self.iCity < 0:
						szSub = localText.getText("TXT_KEY_WTP_GS_SUB_SHARE_UNITS", (100 * (iField + iBuilding) / (iPop + iUnits), iPop + iUnits))
					else:
						szSub = localText.getText("TXT_KEY_WTP_GS_SUB_SHARE", (100 * (iField + iBuilding) / iPop, iPop))
				elif iTile == 2 and self.iCity < 0:
					szSub = localText.getText("TXT_KEY_WTP_GS_SUB_CITIZENS_UNITS", (iPop, iUnits))
				else:
					szSub = localText.getText("TXT_KEY_WTP_GS_SUB_NOW", (iTurn,))
			elif iTile == 5:
				# the goods in stock (only the goods, see isGood): now, or at the end of a chosen range (the history keeps the stock of every turn)
				iNow = 0
				if bRange:
					for iYield in dStored.keys():
						if self.isGood(iYield):
							iNow += dStored[iYield]
					szSub = localText.getText("TXT_KEY_WTP_GS_SUB_NOW", (iTurn,))
				else:
					for iYield in dStock.keys():
						if self.isGood(iYield):
							iNow += dStock[iYield]
					szSub = localText.getText("TXT_KEY_WTP_GS_SUB_STOCK", ())
				szValue = self.groupDigits(iNow) + szBox
			else:
				# the average per turn of the turns counted
				iSum = 0
				for tRow in aWin:
					if iTile == 3:
						iSum += self.getProductionAmount(tRow[6])
					elif iTile == 4:
						iSum += self.getProductionValue(tRow[6])
					elif iTile == 6:
						iSum += tRow[6].get(int(YieldTypes.YIELD_HAMMERS), 0)
					else:
						iSum += self.getFoodSurplus(tRow)
				iAverage = self.averageRounded(iSum, len(aWin))
				if iTile == 3:
					szValue = self.groupDigits(iAverage) + szBox
				elif iTile == 4:
					szValue = self.groupDigits(iAverage) + self.gold()
				elif iTile == 6:
					szValue = self.groupDigits(iAverage) + szHammer
				else:
					szValue = self.signed(iAverage) + szFood
					if iAverage < 0:
						cColor = cRed
				if len(aWin) <= 1:
					# (no turn before: what the figure is)
					szSub = localText.getText(["TXT_KEY_WTP_GS_SUB_AMOUNT", "TXT_KEY_WTP_GS_SUB_PRODUCTION", "", "TXT_KEY_WTP_GS_SUB_HAMMERS", "TXT_KEY_WTP_GS_SUB_FOOD"][iTile - 3], ())
				elif bRange:
					szSub = localText.getText("TXT_KEY_WTP_GS_SUB_AVERAGE_RANGE", (aWin[0][0], iTurn))
				else:
					szSub = localText.getText("TXT_KEY_WTP_GS_SUB_AVERAGE", (len(aWin),))
			aTiles.append((szLabel, szValue, szSub, cColor))
		iTileW = (self.iInnerW - (NUM_KPI - 1) * self.GAP) / NUM_KPI
		iX = self.MARGIN
		for iTile in KPI_ORDER:
			(szLabel, szValue, szSub, cColor) = aTiles[iTile]
			self.addCard(None, iX, self.KPI_Y, iTileW, self.KPI_H)
			self.addLabel(u"<font=2>" + szLabel + u"</font>", iX + 14, self.KPI_Y + 4, None, iTileW - 28, 28)
			self.addLabel(u"<font=4b>" + self.colorTag(cColor) + szValue + u"</color></font>", iX + 14, self.KPI_Y + 26, None, iTileW - 28, 44)
			self.addLabel(u"<font=1>" + szSub + u"</font>", iX + 14, self.KPI_Y + 68, None, iTileW - 28, 26)
			# a transparent button over the tile: the click steps the time window of the tile (right click: back to the period of the curve)
			szButton = self.newName("MSKpi")
			self.getScreen().setButtonGFC(szButton, u"", "", iX, self.KPI_Y, iTileW, self.KPI_H, WidgetTypes.WIDGET_GENERAL, BTN_KPI + iTile, -1, ButtonStyles.BUTTON_STYLE_LABEL)
			iX += iTileW + self.GAP

	# an average per turn, rounded (a negative sum towards 0 like a positive one: Python rounds a division down)
	def averageRounded(self, iSum, iTurns):
		iTurns = max(1, iTurns)
		if iSum < 0:
			return -((-iSum + iTurns / 2) / iTurns)
		return (iSum + iTurns / 2) / iTurns

	# the curve: a click on the title switches the diagram
	def drawCurveCard(self, aRows, iX, iY, iW, iH):
		iCurve = self.getCurve()
		iOneCity = -1 # a colony whose rows replace the ones of the chosen scope: the chain of a colony or a good of a colony (a click on its row in a table by colony)
		if iCurve == CURVE_CHAIN and self.tChain != None and self.iChainCurveCity >= 0:
			iOneCity = self.iChainCurveCity
		elif self.iYield >= 0 and self.iGoodCurveCity >= 0 and (iCurve == CURVE_PRODUCTION or iCurve == CURVE_SURPLUS or iCurve == CURVE_STOCK):
			iOneCity = self.iGoodCurveCity
		if iOneCity >= 0:
			aRows = []
			for (iTurn, aFixed, aGroups) in self.dCityRows.get(iOneCity, []):
				if self.tRange is None or iTurn <= self.tRange[1]:
					aRows.append((iTurn, 1, aFixed[GS_POP], aFixed[GS_FIELD], aFixed[GS_BUILDING], aFixed[GS_IDLE], aGroups[0], aGroups[1], aGroups[2], 0))
		aKeys = ["TXT_KEY_WTP_GS_CH_COLONIES", "TXT_KEY_WTP_GS_CH_CITIZENS", "TXT_KEY_WTP_GS_CH_WORK", "TXT_KEY_WTP_GS_CH_PRODUCTION", "TXT_KEY_WTP_GS_CH_SURPLUS", "TXT_KEY_WTP_GS_CH_STOCK_CURVE", "TXT_KEY_WTP_GS_CH_CHAIN_CURVE", "TXT_KEY_WTP_GS_CH_FOOD_CURVE"]
		szTitle = localText.getText(aKeys[iCurve], ())
		if self.iYield >= 0 and (iCurve == CURVE_PRODUCTION or iCurve == CURVE_SURPLUS or iCurve == CURVE_STOCK):
			# one good chosen (the diagrams of the goods): its name in yellow behind the title (the dropdown cannot show colours)
			szTitle += u" - " + self.colorTag(self.getColor("COLOR_YELLOW", "COLOR_CITY_BLUE")) + self.yieldLabel(self.iYield) + u"</color>"
		if iOneCity >= 0:
			szTitle += u" - " + self.colorTag(self.getColor("COLOR_YELLOW", "COLOR_CITY_BLUE")) + self.dCityLabel.get(iOneCity, u"") + u"</color>"
		self.addCard(szTitle, iX, iY, iW, iH)
		# the period of the curve: the last turns (one row per turn), with a note at the right edge of the line of the legend
		aAllRows = aRows
		aRows = self.cutChart(aRows)
		if self.tRange is None and CHART_WINDOWS[self.iChartWin] == 1:
			aRows = aAllRows[-2:] # (the current turn: a curve needs two points, the figures of the tables and tiles are those of the last turn)
		szPeriod = self.periodLabel()
		self.addLabel(u"<font=1>" + szPeriod + u"</font>", iX + iW - 12, iY + 38, CvUtil.FONT_RIGHT_JUSTIFY, 620, 24)
		cGreen = self.getColor("COLOR_POSITIVE_TEXT", "COLOR_CITY_BLUE")
		cBlue = self.getColor("COLOR_WATER_TEXT", "COLOR_CITY_BLUE")
		cYellow = self.getColor("COLOR_YELLOW", "COLOR_CITY_BLUE")
		cRed = self.getColor("COLOR_NEGATIVE_TEXT", "COLOR_CITY_BLUE")
		cWhite = self.getColor("COLOR_WHITE", "COLOR_WHITE")
		iSide = 0 # the last series on the scale of their own at the right edge
		bLimit = False # the last series is the storage limit: drawn first, the other lines lie over it
		aBlocks = []
		if iCurve == CURVE_COLONIES:
			aColors = [cGreen]
			aNames = [localText.getText("TXT_KEY_WTP_GS_LEG_COLONIES", ())]
			for tRow in aRows:
				aBlocks.append((tRow[0], [tRow[1]]))
		elif iCurve == CURVE_CITIZENS:
			aColors = [cGreen]
			aNames = [localText.getText("TXT_KEY_WTP_GS_LEG_CITIZENS", ())]
			for tRow in aRows:
				aBlocks.append((tRow[0], [tRow[2]]))
		elif iCurve == CURVE_WORK:
			aColors = [cGreen, cBlue]
			aNames = [localText.getText("TXT_KEY_WTP_GS_LEG_FIELD", ()), localText.getText("TXT_KEY_WTP_GS_LEG_BUILDING", ())]
			for tRow in aRows:
				aBlocks.append((tRow[0], [tRow[3], tRow[4]]))
		elif iCurve == CURVE_FOOD:
			# the food of the chosen colonies, in pieces per turn: made, consumed (the real amounts, see foodAsSurplus) and the surplus (a deficit: 0, the red line is then
			# above the green one)
			iFood = int(YieldTypes.YIELD_FOOD)
			iScope = -1
			if self.iCity >= 0:
				iScope = self.iCity
			szUnit = u" %c" % gc.getYieldInfo(iFood).getChar()
			aColors = [cGreen, cRed, cYellow]
			aNames = [localText.getText("TXT_KEY_WTP_GS_LEG_PRODUCED", ()) + szUnit, localText.getText("TXT_KEY_WTP_GS_LEG_CONSUMED", ()) + szUnit, localText.getText("TXT_KEY_WTP_GS_LEG_SURPLUS", ()) + szUnit]
			for tRow in aRows:
				(iMade, iUsed) = self.dFoodRaw.get((iScope, tRow[0]), (0, 0))
				aBlocks.append((tRow[0], [iMade, iUsed, max(0, iMade - iUsed)]))
		elif iCurve == CURVE_CHAIN and self.tChain != None:
			# the chain: the raw material made and consumed (all uses) and the product made, in pieces per turn
			(iRaw, iProduct) = self.tChain
			szUnit = u" %c" % gc.getYieldInfo(YieldTypes.YIELD_TRADE_GOODS).getChar()
			szRaw = gc.getYieldInfo(iRaw).getDescription()
			szProduct = gc.getYieldInfo(iProduct).getDescription()
			aColors = [cBlue, cRed, cGreen] # (the raw material made: blue, consumed: red, the product made: green)
			aNames = [szRaw + u": " + localText.getText("TXT_KEY_WTP_GS_LEG_PRODUCED", ()) + szUnit, szRaw + u": " + localText.getText("TXT_KEY_WTP_GS_LEG_CONSUMED", ()) + szUnit, szProduct + u": " + localText.getText("TXT_KEY_WTP_GS_LEG_PRODUCED", ()) + szUnit]
			for tRow in aRows:
				aBlocks.append((tRow[0], [tRow[6].get(iRaw, 0), tRow[7].get(iRaw, 0), tRow[6].get(iProduct, 0)]))
		else:
			# the goods: the value in gold of all goods, or the amount of the chosen good (the unit symbol behind the names)
			szUnit = self.gold()
			if self.iYield >= 0 or iCurve == CURVE_STOCK:
				szUnit = u" %c" % gc.getYieldInfo(YieldTypes.YIELD_TRADE_GOODS).getChar()
			if iCurve == CURVE_PRODUCTION:
				aColors = [cGreen, cRed]
				aNames = [localText.getText("TXT_KEY_WTP_GS_LEG_PRODUCED", ()) + szUnit, localText.getText("TXT_KEY_WTP_GS_LEG_CONSUMED", ()) + szUnit]
				for tRow in aRows:
					aBlocks.append((tRow[0], [self.getCurveValue(tRow[6]), self.getCurveValue(tRow[7])]))
				if self.iYield >= 0 and len(aBlocks) > 0:
					# one good: its stock and the storage limit of the colonies as well, on a scale of their own at the right edge (they are far bigger than the amounts per turn);
					# a yield that is no good (getSpecialYields): the stock only, it does not fill the warehouses
					bStorable = not (int(self.iYield) in self.getSpecialYields())
					aColors = aColors + [cYellow]
					aNames = aNames + [localText.getText("TXT_KEY_WTP_GS_LEG_STOCK", ()) + szUnit]
					if bStorable:
						iLimit = self.getCapacity(iOneCity)
						aColors = aColors + [cWhite]
						aNames = aNames + [localText.getText("TXT_KEY_WTP_GS_LEG_LIMIT", ()) + szUnit]
					for i in range(len(aBlocks)):
						aExtra = [self.getCurveValue(aRows[i][8], True)]
						if bStorable:
							aExtra.append(iLimit)
						aBlocks[i] = (aBlocks[i][0], aBlocks[i][1] + aExtra)
					iSide = len(aColors) - 2
					bLimit = bStorable
			elif iCurve == CURVE_SURPLUS:
				aColors = [cGreen, cRed]
				aNames = [localText.getText("TXT_KEY_WTP_GS_LEG_SURPLUS", ()) + szUnit, localText.getText("TXT_KEY_WTP_GS_LEG_DEFICIT", ()) + szUnit]
				for tRow in aRows:
					iNet = self.getCurveValue(tRow[6]) - self.getCurveValue(tRow[7])
					aBlocks.append((tRow[0], [max(0, iNet), max(0, -iNet)]))
			else:
				aColors = [cYellow]
				aNames = [localText.getText("TXT_KEY_WTP_GS_LEG_STOCK", ()) + szUnit]
				for tRow in aRows:
					aBlocks.append((tRow[0], [self.getCurveValue(tRow[8], True)]))
				if self.iYield >= 0 and not (int(self.iYield) in self.getSpecialYields()):
					# one good: the storage limit of the colonies as a second line (the same scale; not for a yield that is no good, see getSpecialYields)
					iLimit = self.getCapacity(iOneCity)
					aColors = aColors + [cWhite]
					aNames = aNames + [localText.getText("TXT_KEY_WTP_GS_LEG_LIMIT", ()) + szUnit]
					for i in range(len(aBlocks)):
						aBlocks[i] = (aBlocks[i][0], aBlocks[i][1] + [iLimit])
					bLimit = True
		self.aChartColors = aColors
		self.aChartNames = aNames
		self.addLabel(u"<font=2>" + self.getLegend(aColors, aNames) + u"</font>", iX + 12, iY + 36)
		szHint = localText.getText("TXT_KEY_WTP_GS_HINT_CURVE", ())
		self.addLabel(u"<font=1>" + szHint + u"</font>", iX + iW - 12, iY + 12, CvUtil.FONT_RIGHT_JUSTIFY, 260, 24)
		# the text under the cursor (turn and figures) ends left of the hint (about 7 pixels a letter, with a gap), so the two never overlap
		# (the colour marks of the text do not count: about 7 pixels a letter of the shown text)
		self.iHoverRight = iX + iW - 12 - 7 * len(re.sub(u"<[^>]*>", u"", szHint)) - 20
		self.getScreen().setButtonGFC(self.newName("MSCurve"), u"", "", iX, iY, iW, 34, WidgetTypes.WIDGET_GENERAL, BTN_CURVE, -1, ButtonStyles.BUTTON_STYLE_LABEL)
		if len(aBlocks) < 2:
			self.addText(u"<font=2>" + localText.getText("TXT_KEY_WTP_GS_NO_HISTORY", ()) + u"</font>", iX + 12, iY + 70, iW - 24, 60)
			return
		iRightSpace = 0
		if iSide > 0:
			iRightSpace = 90 # (the figures of the scale of the side series)
		self.drawLineChart(aBlocks, aColors, iX + 90, iY + 70, iW - 90 - 20 - iRightSpace, iH - 70 - 36, False, iSide, bLimit)

	# the storage limit of the chosen colonies (for one good): the capacity of their warehouses now, added up. The history does not keep it, so the line is straight
	def getCapacity(self, iOneCity = -1):
		iSum = 0
		(pCity, iter) = self.player.firstCity(False)
		while pCity:
			if (iOneCity >= 0 and pCity.getID() == iOneCity) or (iOneCity < 0 and (self.iCity < 0 or pCity.getID() == self.iCity)):
				iSum += pCity.getMaxYieldCapacity()
			(pCity, iter) = self.player.nextCity(iter, False)
		return iSum

	# the diagram that is shown (the curve of the colonies needs all colonies: with one colony chosen it is skipped)
	def getCurve(self):
		if self.iCity >= 0 and self.iCurve == CURVE_COLONIES:
			self.iCurve = CURVE_CITIZENS
		if self.tChain == None and self.iCurve == CURVE_CHAIN:
			self.iCurve = CURVE_COLONIES # (the cycle of the diagrams skips the chain until a chain is chosen)
			return self.getCurve()
		return self.iCurve

	# --- the rankings ---

	# the lists of the production and of the stock by good: first the yields that are no goods (bells, food, culture, education, health, law, happiness, crosses, production), then the goods,
	# each part the biggest first (aSorted: (figure, yield), biggest first); returns that list and the group of each yield (0 those yields, 1 the goods) for the scales of the bars
	def sortSpecialsFirst(self, aSorted):
		aSpecial = self.getSpecialYields()
		aFirst = []
		aRest = []
		for tRow in aSorted:
			if int(tRow[1]) in aSpecial:
				aFirst.append(tRow)
			else:
				aRest.append(tRow)
		dGroup = {}
		for tRow in aFirst:
			dGroup[tRow[1]] = 0
		for tRow in aRest:
			dGroup[tRow[1]] = 1
		return (aFirst + aRest, dGroup)

	# the surplus of the food of a row (made minus consumed; negative: a deficit, see foodAsSurplus)
	def getFoodSurplus(self, tRow):
		iFood = int(YieldTypes.YIELD_FOOD)
		return tRow[6].get(iFood, 0) - tRow[7].get(iFood, 0)

	# the yields that are no goods: bells, food, culture, education, health, law, happiness, crosses, production (hammers). None of them fills the warehouses (the food does
	# not count for the storage limit either), so the diagrams of one of them have no line of the storage limit
	def getSpecialYields(self):
		aSpecial = []
		for szName in ("YIELD_BELLS", "YIELD_FOOD", "YIELD_CULTURE", "YIELD_EDUCATION", "YIELD_HEALTH", "YIELD_LAW", "YIELD_HAPPINESS", "YIELD_CROSSES", "YIELD_HAMMERS"):
			if hasattr(YieldTypes, szName):
				aSpecial.append(int(getattr(YieldTypes, szName)))
		return aSpecial

	# the production per turn of the colony in the period of the curve (the average of its turns per good), {} without data
	def getCityProduced(self, iCity):
		return self.averageGroup([tRow[2][0] for tRow in self.cutChart(self.dCityRows.get(iCity, []))])

	# the average per good of the turns of a period: aDicts is one {good: amount} of each turn (rounded; {} without turns)
	def averageGroup(self, aDicts):
		if len(aDicts) == 0:
			return {}
		dSum = {}
		for dTurn in aDicts:
			for iYield in dTurn.keys():
				dSum[iYield] = dSum.get(iYield, 0) + dTurn[iYield]
		iTurns = len(aDicts)
		dResult = {}
		for iYield in dSum.keys():
			dResult[iYield] = (dSum[iYield] + iTurns / 2) / iTurns
		return dResult

	# the average of the stock per good in the period of the curve (the history of the chosen colonies: aRows as getRows); the stock of now without history
	def getPeriodStock(self, aRows, dNow):
		aCut = self.cutChart(aRows)
		if len(aCut) == 0:
			return dNow
		return self.averageGroup([tRow[8] for tRow in aCut])

	# the average of the stock of one good in one colony in the period of the curve (the stock of now without history)
	def getCityPeriodStock(self, iCity, iYield, iNow):
		aCut = self.cutChart(self.dCityRows.get(iCity, []))
		if len(aCut) == 0:
			return iNow
		return self.averageGroup([tRow[2][2] for tRow in aCut]).get(iYield, 0)

	# the average of the fixed figures (citizens, on plots, in buildings) of one colony in the period of the curve: (citizens, on plots, in buildings), None without history
	def getCityPeriodCitizens(self, iCity):
		aCut = self.cutChart(self.dCityRows.get(iCity, []))
		if len(aCut) == 0:
			return None
		iTurns = len(aCut)
		iPop = 0
		iField = 0
		iBuilding = 0
		for tRow in aCut:
			iPop += tRow[1][GS_POP]
			iField += tRow[1][GS_FIELD]
			iBuilding += tRow[1][GS_BUILDING]
		return ((iPop + iTurns / 2) / iTurns, (iField + iTurns / 2) / iTurns, (iBuilding + iTurns / 2) / iTurns)

	# the period of the right cards (yellow, small, at the bottom left of the card, below the buttons of the pages): they show the average of the turns of the curve
	# (a chosen range, the last turns or the whole game)
	def addCardPeriod(self, iX, iY, iW, iH):
		self.addLabel(u"<font=1>" + self.cardPeriod() + u"</font>", iX + 12, iY + iH - 26, None, iW - 24, 22)

	# the text of the period (yellow)
	def cardPeriod(self):
		if self.tRange is not None:
			szPeriod = localText.getText("TXT_KEY_WTP_GS_CARD_RANGE", (self.tRange[0], self.tRange[1]))
		elif CHART_WINDOWS[self.iChartWin] == 1:
			szPeriod = localText.getText("TXT_KEY_WTP_GS_CARD_NOW", ())
		elif CHART_WINDOWS[self.iChartWin] > 0:
			szPeriod = localText.getText("TXT_KEY_WTP_GS_CARD_LAST", (CHART_WINDOWS[self.iChartWin],))
		else:
			szPeriod = localText.getText("TXT_KEY_WTP_GS_CARD_ALL", ())
		return self.colorTag(self.getColor("COLOR_YELLOW", "COLOR_CITY_BLUE")) + szPeriod + u"</color>"

	# the figure of a ranking: the amount per turn or its value in gold (the price of Europe)
	def productionFigure(self, iYield, iAmount, bAmount):
		if bAmount:
			return iAmount
		return iAmount * self.dPrice.get(iYield, 0)

	# the production by good: gold (standard) or amount per turn, a click on the title switches, a click on a good shows it by colony (drawProductionGoodByColony)
	def drawGoodsCard(self, aRows, iX, iY, iW, iH):
		self.aProdRows = []
		if self.iProdGood >= 0:
			self.drawProductionGoodByColony(iX, iY, iW, iH)
			return
		self.addCard(localText.getText("TXT_KEY_WTP_GS_CH_GOODS_PER_TURN", (self.rankingIcon(self.bGoodsAmount),)), iX, iY, iW, iH) # in the brackets: the coin or the box (rankingIcon)
		self.addCardPeriod(iX, iY, iW, iH)
		self.addLabel(u"<font=1>" + localText.getText("TXT_KEY_WTP_MS_CH_GOODS_HINT_ROWS", ()) + u"</font>", iX + iW - 12, iY + 12, CvUtil.FONT_RIGHT_JUSTIFY, 340, 24)
		self.getScreen().setButtonGFC(self.newName("MSGoods"), u"", "", iX, iY, iW, 34, WidgetTypes.WIDGET_GENERAL, BTN_GOODS, -1, ButtonStyles.BUTTON_STYLE_LABEL)
		dProduced = self.averageGroup([tRow[6] for tRow in self.cutChart(aRows)]) # (the average per turn in the period of the curve)
		cGreen = self.getColor("COLOR_POSITIVE_TEXT", "COLOR_CITY_BLUE")
		aSorted = []
		for iYield in dProduced.keys():
			if self.bGoodsAmount:
				iFigure = dProduced[iYield]
			else:
				iFigure = dProduced[iYield] * self.dPrice.get(iYield, 0)
			if iFigure != 0:
				aSorted.append((iFigure, iYield))
		aSorted.sort()
		aSorted.reverse()
		if len(aSorted) == 0:
			self.addText(u"<font=2>" + localText.getText("TXT_KEY_WTP_GS_NO_DATA", ()) + u"</font>", iX + 12, iY + 50, iW - 24, 60)
			return
		szSuffix = self.gold()
		if self.bGoodsAmount:
			szSuffix = u" %c" % gc.getYieldInfo(YieldTypes.YIELD_TRADE_GOODS).getChar()
		(aSorted, dGroup) = self.sortSpecialsFirst(aSorted)
		aBars = []
		for (iFigure, iYield) in aSorted:
			aBars.append((self.cut(self.yieldLabel(iYield), 22), iFigure, [(iFigure, cGreen)], szSuffix, dGroup[iYield]))
		self.drawPagedBars(aBars, iX + 12, iY + 44, iW - 24, self.cardRows(iH, 44), PAGE_GOODS)
		self.aProdRows = self.addPagedRowButtons([tRow[1] for tRow in aSorted], PAGE_GOODS, iX, iY, iW, iH, "MSProdGood", BTN_PGOOD_ROW)

	# the good of one row, by colony (all colonies, not only the one of the dropdown; that one is highlighted), gold or amount per turn as the list of the goods; the title
	# still switches gold / amount, a click below it goes back to the goods
	def drawProductionGoodByColony(self, iX, iY, iW, iH):
		self.addCard(localText.getText("TXT_KEY_WTP_GS_CH_GOOD_BY_COLONY", (gc.getYieldInfo(self.iProdGood).getDescription(), self.rankingIcon(self.bGoodsAmount))), iX, iY, iW, iH)
		self.addCardPeriod(iX, iY, iW, iH)
		self.addLabel(u"<font=1>" + localText.getText("TXT_KEY_WTP_MS_GOODS_HINT_BACK", ()) + u"</font>", iX + iW - 12, iY + 12, CvUtil.FONT_RIGHT_JUSTIFY, 340, 24)
		self.getScreen().setButtonGFC(self.newName("MSGoods"), u"", "", iX, iY, iW, 34, WidgetTypes.WIDGET_GENERAL, BTN_GOODS, -1, ButtonStyles.BUTTON_STYLE_LABEL)
		cGreen = self.getColor("COLOR_POSITIVE_TEXT", "COLOR_CITY_BLUE")
		cHighlight = self.getColor("COLOR_HIGHLIGHT_TEXT", "COLOR_YELLOW")
		aSorted = []
		for (szName, iCity) in self.aCities:
			iFigure = self.productionFigure(self.iProdGood, self.getCityProduced(iCity).get(self.iProdGood, 0), self.bGoodsAmount)
			if iFigure != 0:
				aSorted.append((iFigure, szName, iCity))
		aSorted.sort()
		aSorted.reverse()
		if len(aSorted) == 0:
			self.addText(u"<font=2>" + localText.getText("TXT_KEY_WTP_GS_NO_DATA", ()) + u"</font>", iX + 12, iY + 50, iW - 24, 60)
			self.addPagedBackButton(0, PAGE_GOODS, iX, iY, iW, iH, "MSProdGoodBack", BTN_PGOOD_BACK)
			return
		szSuffix = self.productionSuffix(self.bGoodsAmount)
		aBars = []
		for (iFigure, szName, iCity) in aSorted:
			szLabel = self.cut(szName, 24)
			if iCity == self.iCity:
				szLabel = self.colorTag(cHighlight) + szLabel + u"</color>"
			aBars.append((szLabel, iFigure, [(iFigure, cGreen)], szSuffix))
		self.drawPagedBars(aBars, iX + 12, iY + 44, iW - 24, self.cardRows(iH, 44), PAGE_GOODS)
		self.addPagedBackButton(len(aBars), PAGE_GOODS, iX, iY, iW, iH, "MSProdGoodBack", BTN_PGOOD_BACK)

	# the production by colony: gold or amount per turn, a click on the title switches, a click on a colony shows it by good (drawProductionColonyByGood)
	def drawColoniesCard(self, iX, iY, iW, iH):
		self.aProdCityRows = []
		if self.iProdCity >= 0:
			self.drawProductionColonyByGood(iX, iY, iW, iH)
			return
		self.addCard(localText.getText("TXT_KEY_WTP_GS_CH_COLONIES_PER_TURN", (self.rankingIcon(self.bColoniesAmount),)), iX, iY, iW, iH) # in the brackets: the coin or the box (rankingIcon)
		self.addCardPeriod(iX, iY, iW, iH)
		self.addLabel(u"<font=1>" + localText.getText("TXT_KEY_WTP_MS_CH_COLONIES_HINT_ROWS", ()) + u"</font>", iX + iW - 12, iY + 12, CvUtil.FONT_RIGHT_JUSTIFY, 340, 24)
		self.getScreen().setButtonGFC(self.newName("MSColonies"), u"", "", iX, iY, iW, 34, WidgetTypes.WIDGET_GENERAL, BTN_COLONIES, -1, ButtonStyles.BUTTON_STYLE_LABEL)
		cGreen = self.getColor("COLOR_POSITIVE_TEXT", "COLOR_CITY_BLUE")
		cHighlight = self.getColor("COLOR_HIGHLIGHT_TEXT", "COLOR_YELLOW")
		aSorted = []
		for (szName, iCity) in self.aCities:
			dProduced = self.getCityProduced(iCity) # (the average per turn in the period of the curve)
			iFigure = 0
			if self.bColoniesAmount:
				iFigure = self.getProductionAmount(dProduced) # (the goods only, see isGood)
			else:
				iFigure = self.getProductionValue(dProduced)
			if iFigure > 0:
				aSorted.append((iFigure, szName, iCity))
		aSorted.sort()
		aSorted.reverse()
		if len(aSorted) == 0:
			self.addText(u"<font=2>" + localText.getText("TXT_KEY_WTP_GS_NO_DATA", ()) + u"</font>", iX + 12, iY + 50, iW - 24, 60)
			return
		szSuffix = self.gold()
		if self.bColoniesAmount:
			szSuffix = u" %c" % gc.getYieldInfo(YieldTypes.YIELD_TRADE_GOODS).getChar()
		aBars = []
		for (iFigure, szName, iCity) in aSorted:
			szLabel = self.cut(szName, 24)
			if iCity == self.iCity:
				szLabel = self.colorTag(cHighlight) + szLabel + u"</color>"
			aBars.append((szLabel, iFigure, [(iFigure, cGreen)], szSuffix))
		self.drawPagedBars(aBars, iX + 12, iY + 44, iW - 24, self.cardRows(iH, 44), PAGE_COLONIES)
		self.aProdCityRows = self.addPagedRowButtons([tRow[2] for tRow in aSorted], PAGE_COLONIES, iX, iY, iW, iH, "MSProdCity", BTN_PCITY_ROW)

	# the colony of one row, by good (the production of its last turn), gold or amount per turn as the list of the colonies; the title still switches gold / amount, a click
	# below it goes back to the colonies
	def drawProductionColonyByGood(self, iX, iY, iW, iH):
		szCity = u""
		for (szName, iCity) in self.aCities:
			if iCity == self.iProdCity:
				szCity = szName
		self.addCard(localText.getText("TXT_KEY_WTP_GS_CH_COLONY_BY_GOOD", (szCity, self.rankingIcon(self.bColoniesAmount))), iX, iY, iW, iH)
		self.addCardPeriod(iX, iY, iW, iH)
		self.addLabel(u"<font=1>" + localText.getText("TXT_KEY_WTP_MS_COLONIES_HINT_BACK", ()) + u"</font>", iX + iW - 12, iY + 12, CvUtil.FONT_RIGHT_JUSTIFY, 340, 24)
		self.getScreen().setButtonGFC(self.newName("MSColonies"), u"", "", iX, iY, iW, 34, WidgetTypes.WIDGET_GENERAL, BTN_COLONIES, -1, ButtonStyles.BUTTON_STYLE_LABEL)
		cGreen = self.getColor("COLOR_POSITIVE_TEXT", "COLOR_CITY_BLUE")
		dProduced = self.getCityProduced(self.iProdCity)
		aSorted = []
		for iYield in dProduced.keys():
			iFigure = self.productionFigure(iYield, dProduced[iYield], self.bColoniesAmount)
			if iFigure != 0:
				aSorted.append((iFigure, iYield))
		aSorted.sort()
		aSorted.reverse()
		if len(aSorted) == 0:
			self.addText(u"<font=2>" + localText.getText("TXT_KEY_WTP_GS_NO_DATA", ()) + u"</font>", iX + 12, iY + 50, iW - 24, 60)
			self.addPagedBackButton(0, PAGE_COLONIES, iX, iY, iW, iH, "MSProdCityBack", BTN_PCITY_BACK)
			return
		szSuffix = self.productionSuffix(self.bColoniesAmount)
		(aSorted, dGroup) = self.sortSpecialsFirst(aSorted)
		aBars = []
		for (iFigure, iYield) in aSorted:
			aBars.append((self.cut(self.yieldLabel(iYield), 22), iFigure, [(iFigure, cGreen)], szSuffix, dGroup[iYield]))
		self.drawPagedBars(aBars, iX + 12, iY + 44, iW - 24, self.cardRows(iH, 44), PAGE_COLONIES)
		self.addPagedBackButton(len(aBars), PAGE_COLONIES, iX, iY, iW, iH, "MSProdCityBack", BTN_PCITY_BACK)

	# the stock by good now (the chosen colonies)
	def drawStockCard(self, dStock, iX, iY, iW, iH):
		cBlue = self.getColor("COLOR_WATER_TEXT", "COLOR_CITY_BLUE")
		self.aStockRows = []
		if self.iStockGood >= 0:
			self.drawStockByColony(iX, iY, iW, iH, cBlue)
			return
		self.addCard(localText.getText("TXT_KEY_WTP_GS_CH_STOCK", ()), iX, iY, iW, iH)
		self.addCardPeriod(iX, iY, iW, iH)
		self.addLabel(u"<font=1>" + localText.getText("TXT_KEY_WTP_GS_STOCK_HINT", ()) + u"</font>", iX + iW - 12, iY + 12, CvUtil.FONT_RIGHT_JUSTIFY, 260, 24)
		aSorted = []
		for iYield in dStock.keys():
			if dStock[iYield] > 0:
				aSorted.append((dStock[iYield], iYield))
		aSorted.sort()
		aSorted.reverse()
		if len(aSorted) == 0:
			self.addText(u"<font=2>" + localText.getText("TXT_KEY_WTP_GS_NO_DATA", ()) + u"</font>", iX + 12, iY + 50, iW - 24, 60)
			return
		szBox = u" %c" % gc.getYieldInfo(YieldTypes.YIELD_TRADE_GOODS).getChar()
		(aSorted, dGroup) = self.sortSpecialsFirst(aSorted) # (as the production by good: those yields first, then the goods, each with its own scale)
		aBars = []
		for (iAmount, iYield) in aSorted:
			aBars.append((self.cut(CvMarketStatsScreen.CvMarketStatsScreen.yieldLabel(self, iYield), 22), iAmount, [(iAmount, cBlue)], szBox, dGroup[iYield])) # (the stock: the food itself, not its surplus)
		self.drawPagedBars(aBars, iX + 12, iY + 44, iW - 24, self.cardRows(iH, 44), PAGE_STOCK)
		# a transparent button over each row of the page: the click shows the good by colony (the rows of the page as drawPagedBars has them)
		iPer = self.rowsPerPage(len(aBars), self.cardRows(iH, 44))
		iFrom = self.aPage[PAGE_STOCK] * iPer
		for iRow in range(min(iPer, len(aSorted) - iFrom)):
			self.aStockRows.append(aSorted[iFrom + iRow][1])
			self.getScreen().setButtonGFC(self.newName("MSStock"), u"", "", iX + 12, iY + 44 + 28 * iRow, iW - 24, 26, WidgetTypes.WIDGET_GENERAL, BTN_STOCK + iRow, -1, ButtonStyles.BUTTON_STYLE_LABEL)

	# the stock of one good by colony (all colonies; the one of the dropdown is highlighted); a click on the card (not on the buttons of the pages) goes back to the goods
	def drawStockByColony(self, iX, iY, iW, iH, cBlue):
		self.addCard(localText.getText("TXT_KEY_WTP_GS_CH_STOCK_BY_COLONY", (gc.getYieldInfo(self.iStockGood).getDescription(),)), iX, iY, iW, iH)
		self.addCardPeriod(iX, iY, iW, iH)
		self.addLabel(u"<font=1>" + localText.getText("TXT_KEY_WTP_GS_STOCK_HINT_BACK", ()) + u"</font>", iX + iW - 12, iY + 12, CvUtil.FONT_RIGHT_JUSTIFY, 260, 24)
		cHighlight = self.getColor("COLOR_HIGHLIGHT_TEXT", "COLOR_YELLOW")
		szBox = u" %c" % gc.getYieldInfo(YieldTypes.YIELD_TRADE_GOODS).getChar()
		aSorted = []
		for (szName, iCity) in self.aCities:
			pCity = self.player.getCity(iCity)
			if pCity == None or pCity.isNone():
				continue
			iAmount = self.getCityPeriodStock(iCity, self.iStockGood, pCity.getYieldStored(self.iStockGood)) # (the average in the period of the curve)
			if iAmount > 0:
				aSorted.append((iAmount, szName, iCity))
		aSorted.sort()
		aSorted.reverse()
		if len(aSorted) == 0:
			self.addText(u"<font=2>" + localText.getText("TXT_KEY_WTP_GS_NO_DATA", ()) + u"</font>", iX + 12, iY + 50, iW - 24, 60)
			self.addPagedBackButton(0, PAGE_STOCK, iX, iY, iW, iH, "MSStockBack", BTN_STOCK_BACK, 0)
			return
		aBars = []
		for (iAmount, szName, iCity) in aSorted:
			szLabel = self.cut(szName, 24)
			if iCity == self.iCity:
				szLabel = self.colorTag(cHighlight) + szLabel + u"</color>"
			aBars.append((szLabel, iAmount, [(iAmount, cBlue)], szBox))
		self.drawPagedBars(aBars, iX + 12, iY + 44, iW - 24, self.cardRows(iH, 44), PAGE_STOCK)
		self.addPagedBackButton(len(aBars), PAGE_STOCK, iX, iY, iW, iH, "MSStockBack", BTN_STOCK_BACK, 0)

	# the citizens of the colonies: working on plots, in buildings, without work (the latest row of each colony)
	def drawCitizensCard(self, iX, iY, iW, iH):
		self.addCard(localText.getText("TXT_KEY_WTP_GS_CH_CITIZENS_BY", ()), iX, iY, iW, iH)
		self.addCardPeriod(iX, iY, iW, iH)
		cGreen = self.getColor("COLOR_POSITIVE_TEXT", "COLOR_CITY_BLUE")
		cBlue = self.getColor("COLOR_WATER_TEXT", "COLOR_CITY_BLUE")
		cHighlight = self.getColor("COLOR_HIGHLIGHT_TEXT", "COLOR_YELLOW")
		# (no part for the citizens without work: they cannot be recorded, so none is shown)
		aColors = [cGreen, cBlue]
		aNames = [localText.getText("TXT_KEY_WTP_GS_LEG_FIELD", ()), localText.getText("TXT_KEY_WTP_GS_LEG_BUILDING", ())]
		self.addLabel(u"<font=1>" + self.getLegend(aColors, aNames) + u"</font>", iX + 12, iY + 36)
		aSorted = []
		for (szName, iCity) in self.aCities:
			tCitizens = self.getCityPeriodCitizens(iCity) # (the average in the period of the curve)
			if tCitizens is not None and tCitizens[0] > 0:
				aSorted.append((tCitizens[0], szName, iCity, tCitizens))
		aSorted.sort()
		aSorted.reverse()
		if len(aSorted) == 0:
			self.addText(u"<font=2>" + localText.getText("TXT_KEY_WTP_GS_NO_DATA", ()) + u"</font>", iX + 12, iY + 70, iW - 24, 60)
			return
		aBars = []
		for (iPop, szName, iCity, tCitizens) in aSorted:
			szLabel = self.cut(szName, 24)
			if iCity == self.iCity:
				szLabel = self.colorTag(cHighlight) + szLabel + u"</color>"
			aBars.append((szLabel, iPop, [(tCitizens[1], cGreen), (tCitizens[2], cBlue)]))
		self.drawPagedBars(aBars, iX + 12, iY + 62, iW - 24, self.cardRows(iH, 62), PAGE_CITIZENS)

	# the table of the goods or of the production chains (the title switches): the averages per turn of the period of the window, the stock; the period below the table
	def drawTableCard(self, aRows, dStock, iX, iY, iW, iH):
		if self.bChains and self.tChainCity is not None:
			# (one chain by colony: the card has its own title and hint, nothing of the table of the chains is drawn under it)
			self.drawChainByColony(iX, iY, iW, iH)
			return
		if not self.bChains and self.iTableGood >= 0:
			# (one good by colony: the card has its own title and hint, nothing of the table of the goods is drawn under it)
			self.drawGoodByColonyTable(aRows, iX, iY, iW, iH)
			return
		if self.bChains:
			self.addCard(localText.getText("TXT_KEY_WTP_GS_CH_CHAINS", ()), iX, iY, iW, iH)
		else:
			self.addCard(localText.getText("TXT_KEY_WTP_GS_CH_TABLE", ()), iX, iY, iW, iH)
		if self.bChains:
			# (the chains: the title switches to the goods, a right click on a row shows that chain by colony)
			self.addLabel(u"<font=1>" + localText.getText("TXT_KEY_WTP_GS_HINT_TABLE_CHAINS", ()) + u"</font>", iX + iW - 12, iY + 12, CvUtil.FONT_RIGHT_JUSTIFY, 460, 24)
		else:
			self.addLabel(u"<font=1>" + localText.getText("TXT_KEY_WTP_GS_HINT_TABLE", ()) + u"</font>", iX + iW - 12, iY + 12, CvUtil.FONT_RIGHT_JUSTIFY, 460, 24)
		self.aTableRows = []
		self.getScreen().setButtonGFC(self.newName("MSTableSwitch"), u"", "", iX, iY, iW, 34, WidgetTypes.WIDGET_GENERAL, BTN_TABLE, -1, ButtonStyles.BUTTON_STYLE_LABEL)
		self.addCardPeriod(iX, iY, iW, iH)
		if self.tRange is not None and len(aRows) > 0:
			dStock = aRows[-1][8] # (a range: the stock at its end; the history keeps it)
		if self.bChains:
			self.drawChainTable(aRows, dStock, iX, iY, iW, iH)
		else:
			self.drawGoodsTable(aRows, dStock, iX, iY, iW, iH)

	# the rows of the history of one colony in the period of the window (up to the end of a chosen range, see getRows)
	def getCityPeriodRows(self, iCity):
		aCityRows = []
		for tCityRow in self.dCityRows.get(iCity, []):
			if self.tRange is None or tCityRow[0] <= self.tRange[1]:
				aCityRows.append(tCityRow)
		return self.cutChart(aCityRows)

	# the sums per good of one group (0 made, 1 consumed) of rows of the history in the shape of the DLL ((turn, fixed numbers, [dicts])), as a dict good -> sum
	def sumGroup(self, aRows, iGroup):
		dSum = {}
		for tRow in aRows:
			dGroup = tRow[2][iGroup]
			for iYield in dGroup.keys():
				dSum[iYield] = dSum.get(iYield, 0) + dGroup[iYield]
		return dSum

	# the good of one row of the table of the goods, by colony (all colonies, not only the one of the dropdown; that one is highlighted): the same figures as the table of the
	# goods (the average per turn of the period, the stock now), the most gold per turn first; a click on a colony shows the diagrams of the good for that colony, a click on
	# the title (or Shift + click on a row) goes back to the goods
	def drawGoodByColonyTable(self, aRows, iX, iY, iW, iH):
		screen = self.getScreen()
		iYield = self.iTableGood
		self.addCard(localText.getText("TXT_KEY_WTP_GS_CH_TABLE_BY_COLONY", (self.yieldLabel(iYield),)), iX, iY, iW, iH)
		self.addCardPeriod(iX, iY, iW, iH)
		self.addLabel(u"<font=1>" + localText.getText("TXT_KEY_WTP_GS_HINT_TABLE_GOOD_BACK", ()) + u"</font>", iX + iW - 12, iY + 12, CvUtil.FONT_RIGHT_JUSTIFY, 560, 24)
		screen.setButtonGFC(self.newName("MSTableGoodBack"), u"", "", iX, iY, iW, 34, WidgetTypes.WIDGET_GENERAL, BTN_TABLE_GOOD_BACK, -1, ButtonStyles.BUTTON_STYLE_LABEL)
		szTable = self.newName("MSTable")
		aColumns = ["TXT_KEY_WTP_GS_CHAIN_COL_COLONY", "TXT_KEY_WTP_GS_COL_MADE", "TXT_KEY_WTP_GS_COL_CONSUMED", "TXT_KEY_WTP_GS_COL_SURPLUS", "TXT_KEY_WTP_GS_COL_STOCK", "TXT_KEY_WTP_GS_COL_VALUE"]
		iTableW = iW - 24
		screen.addTableControlGFC(szTable, len(aColumns), iX + 12, iY + 40, iTableW, iH - 76, True, False, 24, 24, TableStyles.TABLE_STYLE_STANDARD) # (below it: the period, addCardPeriod)
		screen.setStyle(szTable, "Table_StandardCiv_Style")
		iFirstW = 230
		iOtherW = (iTableW - iFirstW - 20) / (len(aColumns) - 1)
		for i in range(len(aColumns)):
			iColW = iOtherW
			if i == 0:
				iColW = iFirstW
			screen.setTableColumnHeader(szTable, i, u"<font=2>" + localText.getText(aColumns[i], ()) + u"</font>", iColW)
		cRed = self.getColor("COLOR_NEGATIVE_TEXT", "COLOR_CITY_BLUE")
		cHighlight = self.getColor("COLOR_HIGHLIGHT_TEXT", "COLOR_YELLOW")
		aSorted = []
		for (szName, iCity) in self.aCities:
			aCityRows = self.getCityPeriodRows(iCity)
			iTurns = len(aCityRows)
			iMadeSum = 0
			iUsedSum = 0
			for tCityRow in aCityRows:
				iMadeSum += tCityRow[2][0].get(iYield, 0)
				iUsedSum += tCityRow[2][1].get(iYield, 0)
			iStock = 0
			pCity = self.player.getCity(iCity)
			if self.tRange is not None and len(aCityRows) > 0:
				iStock = aCityRows[-1][2][2].get(iYield, 0) # (a range: the stock at its end)
			elif pCity is not None and not pCity.isNone():
				iStock = pCity.getYieldStored(iYield)
			if iMadeSum == 0 and iUsedSum == 0 and iStock == 0:
				continue
			iValue = self.averageRounded(iMadeSum * self.dPrice.get(iYield, 0), iTurns)
			aFigures = [self.averageRounded(iMadeSum, iTurns), self.averageRounded(iUsedSum, iTurns), self.averageRounded(iMadeSum - iUsedSum, iTurns), iStock, iValue]
			aSorted.append((iValue, aFigures[0], szName, iCity, aFigures))
		aSorted.sort()
		aSorted.reverse()
		self.aTableRows = []
		for (iValue, iMade, szName, iCity, aFigures) in aSorted:
			self.aTableRows.append(iCity) # (a click on the row: the diagrams of the good for this colony)
			iRow = screen.appendTableRow(szTable)
			szLabel = szName
			if iCity == self.iCity:
				szLabel = self.colorTag(cHighlight) + szName + u"</color>"
			screen.setTableText(szTable, 0, iRow, u"<font=2>" + szLabel + u"</font>", "", WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_LEFT_JUSTIFY)
			szSurplus = self.cellSigned(aFigures[2])
			if aFigures[2] < 0:
				szSurplus = self.colorTag(cRed) + szSurplus + u"</color>"
			szStock = self.cellNumber(aFigures[3])
			if iYield in (int(YieldTypes.YIELD_HAMMERS), int(YieldTypes.YIELD_EDUCATION), int(YieldTypes.YIELD_CROSSES)):
				# (hammers, education and crosses are used up in the turn: the amount in the colony says nothing, only the surplus counts)
				szStock = u"-"
			aCells = [self.cellNumber(aFigures[0]), self.cellNumber(aFigures[1]), szSurplus, szStock, self.cellNumber(aFigures[4])]
			for i in range(len(aCells)):
				screen.setTableText(szTable, 1 + i, iRow, u"<font=2>" + aCells[i] + u"</font>", "", WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_RIGHT_JUSTIFY)
		if len(aSorted) == 0:
			self.addText(u"<font=2>" + localText.getText("TXT_KEY_WTP_GS_NO_DATA", ()) + u"</font>", iX + 24, iY + 80, iW - 48, 60)

	# the chains in the period of the window, of the chosen scope (iCity -2) or of one colony: {(raw material, product): (consumed by the chain, made by the chain)}, the
	# average per turn (the DLL counts per turn what the citizens with a profession that consumes the raw material and makes the product take and make)
	def getChainPeriod(self, iCity = -2):
		dChains = {}
		if iCity == -2:
			iCity = self.iCity
		try:
			if iCity < 0:
				szText = self.player.getChainHistoryData()
			else:
				szText = self.player.getCity(iCity).getChainHistoryData()
		except:
			return dChains
		aIds = []
		aTurnRows = []
		for szLine in szText.split(u"\n"):
			aParts = szLine.split(u"\t")
			if len(aParts) < 2:
				continue
			if aParts[0] == u"Y":
				aIds = [int(x) for x in aParts[1:]]
				continue
			try:
				aNumbers = [int(x) for x in aParts]
			except:
				continue
			if self.tRange is None or aNumbers[0] <= self.tRange[1]:
				aTurnRows.append((aNumbers[0], aNumbers[1:]))
		aTurnRows = self.cutChart(aTurnRows)
		iTurns = len(aTurnRows)
		if iTurns == 0:
			return dChains
		iGoods = YieldTypes.NUM_YIELD_TYPES
		for k in range(len(aIds)):
			iUsed = 0
			iMade = 0
			for (iTurn, aNumbers) in aTurnRows:
				if 2 * k + 1 < len(aNumbers):
					iUsed += aNumbers[2 * k]
					iMade += aNumbers[2 * k + 1]
			if iUsed != 0 or iMade != 0:
				dChains[(aIds[k] / iGoods, aIds[k] % iGoods)] = (self.averageRounded(iUsed, iTurns), self.averageRounded(iMade, iTurns))
		return dChains

	# the figures of a chain from the sums of the period (made and consumed per good, iTurns turns), its own figures (dChains) and the stock: raw material made, consumed (all
	# uses), used by this chain, surplus, stock; product made, made by this chain, stock (the averages per turn, the stocks as they are)
	def chainFigures(self, iRaw, iProduct, dMade, dUsed, iTurns, dChains, dStock):
		(iChainUsed, iChainMade) = dChains.get((iRaw, iProduct), (0, 0))
		return [self.averageRounded(dMade.get(iRaw, 0), iTurns), self.averageRounded(dUsed.get(iRaw, 0), iTurns), iChainUsed, self.averageRounded(dMade.get(iRaw, 0) - dUsed.get(iRaw, 0), iTurns), dStock.get(iRaw, 0), self.averageRounded(dMade.get(iProduct, 0), iTurns), iChainMade, dStock.get(iProduct, 0)]

	# the cells of a row of the tables of the chains (the surplus with its sign, red below zero)
	def chainCells(self, aFigures):
		cRed = self.getColor("COLOR_NEGATIVE_TEXT", "COLOR_CITY_BLUE")
		szSurplus = self.cellSigned(aFigures[3])
		if aFigures[3] < 0:
			szSurplus = self.colorTag(cRed) + szSurplus + u"</color>"
		return [self.cellNumber(aFigures[0]), self.cellNumber(aFigures[1]), self.cellNumber(aFigures[2]), szSurplus, self.cellNumber(aFigures[4]), self.cellNumber(aFigures[5]), self.cellNumber(aFigures[6]), self.cellNumber(aFigures[7])]

	# the production chains side by side: the raw material (made, consumed in all uses, consumed by this chain, surplus, stock) and the product (made, made by this chain
	# too), the columns "this chain" only what the citizens of this chain take and make. The average per turn of the period of the window, the stocks now (a range: at its end)
	def drawChainTable(self, aRows, dStock, iX, iY, iW, iH):
		screen = self.getScreen()
		szTable = self.newName("MSTable")
		aColumns = ["TXT_KEY_WTP_GS_CHAIN_COL_CHAIN", "TXT_KEY_WTP_GS_CHAIN_COL_RAW_MADE", "TXT_KEY_WTP_GS_CHAIN_COL_RAW_USED", "TXT_KEY_WTP_GS_CHAIN_COL_CHAIN_USED", "TXT_KEY_WTP_GS_CHAIN_COL_RAW_SURPLUS", "TXT_KEY_WTP_GS_CHAIN_COL_RAW_STOCK", "TXT_KEY_WTP_GS_CHAIN_COL_MADE", "TXT_KEY_WTP_GS_CHAIN_COL_CHAIN_MADE", "TXT_KEY_WTP_GS_CHAIN_COL_STOCK"]
		iTableW = iW - 24
		screen.addTableControlGFC(szTable, len(aColumns), iX + 12, iY + 40, iTableW, iH - 76, True, False, 24, 24, TableStyles.TABLE_STYLE_STANDARD) # (below it: the period, addCardPeriod)
		screen.setStyle(szTable, "Table_StandardCiv_Style")
		iChainW = 300
		iOtherW = (iTableW - iChainW - 20) / (len(aColumns) - 1)
		aWidths = [iOtherW] * len(aColumns)
		aWidths[0] = iChainW
		self.drawSortHeader(szTable, aColumns, aWidths, 1, iX + 12, iY + 40)
		aPeriod = self.cutChart(aRows)
		iTurns = len(aPeriod)
		dMade = self.sumGroupRows(aPeriod, 6)
		dUsed = self.sumGroupRows(aPeriod, 7)
		dChains = self.getChainPeriod()
		aSorted = []
		for (iRaw, iProduct) in self.aRecipes:
			aFigures = self.chainFigures(iRaw, iProduct, dMade, dUsed, iTurns, dChains, dStock)
			if aFigures[0] == 0 and aFigures[1] == 0 and aFigures[2] == 0 and aFigures[4] == 0 and aFigures[5] == 0 and aFigures[7] == 0:
				continue
			# the key of a column is its figure (the name: the names of the raw material and the product); the standard: what the citizens of the chain take (the chains that
			# really run first), the most first
			if self.aSortCol[1] < 0:
				aKey = aFigures[2]
			elif self.aSortCol[1] == 0:
				aKey = gc.getYieldInfo(iRaw).getDescription() + u" " + gc.getYieldInfo(iProduct).getDescription()
			else:
				aKey = aFigures[self.aSortCol[1] - 1]
			# (ties: by the product made by the chain, then by the names, so the order stays the same from click to click)
			aSorted.append((aKey, aFigures[6], gc.getYieldInfo(iProduct).getDescription(), iRaw, iProduct, aFigures))
		aSorted.sort()
		if self.aSortDesc[1]:
			aSorted.reverse()
		for (aKey, iMadeSort, szName, iRaw, iProduct, aFigures) in aSorted:
			iRow = screen.appendTableRow(szTable)
			self.aTableRows.append((iRaw, iProduct))
			screen.setTableText(szTable, 0, iRow, u"<font=2>" + self.yieldLabel(iRaw) + u"  ->  " + self.yieldLabel(iProduct) + u"</font>", "", WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_LEFT_JUSTIFY)
			aCells = self.chainCells(aFigures)
			for i in range(len(aCells)):
				screen.setTableText(szTable, 1 + i, iRow, u"<font=2>" + aCells[i] + u"</font>", "", WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_RIGHT_JUSTIFY)
		if len(aSorted) == 0:
			self.addText(u"<font=2>" + localText.getText("TXT_KEY_WTP_GS_NO_DATA", ()) + u"</font>", iX + 24, iY + 80, iW - 48, 60)

	# the sums per good of the rows of the scope (getRows: the dicts of the goods are the parts 6 made, 7 consumed, 8 stored)
	def sumGroupRows(self, aRows, iPart):
		dSum = {}
		for tRow in aRows:
			dGroup = tRow[iPart]
			for iYield in dGroup.keys():
				dSum[iYield] = dSum.get(iYield, 0) + dGroup[iYield]
		return dSum

	# one chain by colony (right click on its row in the table of the chains): the colonies that run it, with the columns of the table of the chains, the colony with the most
	# raw material used by the chain first. The title (or a right click on a row) goes back to all chains
	def drawChainByColony(self, iX, iY, iW, iH):
		screen = self.getScreen()
		(iRaw, iProduct) = self.tChainCity
		# (the card was drawn with the title of the chains: cover it with the title of this chain)
		self.addCard(localText.getText("TXT_KEY_WTP_GS_CH_CHAIN_BY_COLONY", (self.yieldLabel(iRaw) + u"  ->  " + self.yieldLabel(iProduct),)), iX, iY, iW, iH)
		self.addCardPeriod(iX, iY, iW, iH)
		self.addLabel(u"<font=1>" + localText.getText("TXT_KEY_WTP_GS_HINT_CHAIN_BACK", ()) + u"</font>", iX + iW - 12, iY + 12, CvUtil.FONT_RIGHT_JUSTIFY, 260, 24)
		screen.setButtonGFC(self.newName("MSChainBack"), u"", "", iX, iY, iW, 34, WidgetTypes.WIDGET_GENERAL, BTN_CHAIN_BACK, -1, ButtonStyles.BUTTON_STYLE_LABEL)
		szTable = self.newName("MSTable")
		aColumns = ["TXT_KEY_WTP_GS_CHAIN_COL_COLONY", "TXT_KEY_WTP_GS_CHAIN_COL_RAW_MADE", "TXT_KEY_WTP_GS_CHAIN_COL_RAW_USED", "TXT_KEY_WTP_GS_CHAIN_COL_CHAIN_USED", "TXT_KEY_WTP_GS_CHAIN_COL_RAW_SURPLUS", "TXT_KEY_WTP_GS_CHAIN_COL_RAW_STOCK", "TXT_KEY_WTP_GS_CHAIN_COL_MADE", "TXT_KEY_WTP_GS_CHAIN_COL_CHAIN_MADE", "TXT_KEY_WTP_GS_CHAIN_COL_STOCK"]
		iTableW = iW - 24
		screen.addTableControlGFC(szTable, len(aColumns), iX + 12, iY + 40, iTableW, iH - 76, True, False, 24, 24, TableStyles.TABLE_STYLE_STANDARD) # (below it: the period, addCardPeriod)
		screen.setStyle(szTable, "Table_StandardCiv_Style")
		iNameW = 300
		iOtherW = (iTableW - iNameW - 20) / (len(aColumns) - 1)
		for i in range(len(aColumns)):
			iColW = iOtherW
			if i == 0:
				iColW = iNameW
			screen.setTableColumnHeader(szTable, i, u"<font=2>" + localText.getText(aColumns[i], ()) + u"</font>", iColW)
		self.aTableRows = [] # (the rows of this table are colonies: a click on a row shows the chain of the colony in the diagram)
		cHighlight = self.getColor("COLOR_HIGHLIGHT_TEXT", "COLOR_YELLOW")
		aSorted = []
		for (szName, iCity) in self.aCities:
			pCity = self.player.getCity(iCity)
			aCityRows = self.getCityPeriodRows(iCity)
			if pCity is None or pCity.isNone() or len(aCityRows) == 0:
				continue
			dStock = {}
			if self.tRange is not None:
				dStock = aCityRows[-1][2][2] # (a range: the stock at its end)
			else:
				for iYield in (iRaw, iProduct):
					dStock[iYield] = pCity.getYieldStored(iYield)
			aFigures = self.chainFigures(iRaw, iProduct, self.sumGroup(aCityRows, 0), self.sumGroup(aCityRows, 1), len(aCityRows), self.getChainPeriod(iCity), dStock)
			if aFigures[0] == 0 and aFigures[2] == 0 and aFigures[4] == 0 and aFigures[5] == 0 and aFigures[6] == 0 and aFigures[7] == 0:
				continue
			aSorted.append((aFigures[2], aFigures[6], szName, iCity, aFigures))
		aSorted.sort()
		aSorted.reverse()
		for (iChainUsed, iChainMade, szName, iCity, aFigures) in aSorted:
			self.aTableRows.append(iCity) # (a click on the row shows the chain of this colony in the diagram)
			iRow = screen.appendTableRow(szTable)
			szLabel = szName
			if iCity == self.iCity:
				szLabel = self.colorTag(cHighlight) + szName + u"</color>"
			screen.setTableText(szTable, 0, iRow, u"<font=2>" + szLabel + u"</font>", "", WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_LEFT_JUSTIFY)
			aCells = self.chainCells(aFigures)
			for i in range(len(aCells)):
				screen.setTableText(szTable, 1 + i, iRow, u"<font=2>" + aCells[i] + u"</font>", "", WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_RIGHT_JUSTIFY)
		if len(aSorted) == 0:
			self.addText(u"<font=2>" + localText.getText("TXT_KEY_WTP_GS_NO_DATA", ()) + u"</font>", iX + 24, iY + 80, iW - 48, 60)

	# the table of the goods: made, consumed and the surplus (the average per turn of the period of the window), the stock (now; a range: at its end) and the value in gold of
	# what was made per turn (price of Europe; the yields that are no goods have none)
	def drawGoodsTable(self, aRows, dStock, iX, iY, iW, iH):
		screen = self.getScreen()
		szTable = self.newName("MSTable")
		aColumns = ["TXT_KEY_WTP_MS_COL_GOOD", "TXT_KEY_WTP_GS_COL_MADE", "TXT_KEY_WTP_GS_COL_CONSUMED", "TXT_KEY_WTP_GS_COL_SURPLUS", "TXT_KEY_WTP_GS_COL_STOCK", "TXT_KEY_WTP_GS_COL_VALUE"]
		iTableW = iW - 24
		screen.addTableControlGFC(szTable, len(aColumns), iX + 12, iY + 40, iTableW, iH - 76, True, False, 24, 24, TableStyles.TABLE_STYLE_STANDARD) # (below it: the period, addCardPeriod)
		screen.setStyle(szTable, "Table_StandardCiv_Style")
		iGoodW = 230
		iOtherW = (iTableW - iGoodW - 20) / (len(aColumns) - 1)
		aWidths = [iOtherW] * len(aColumns)
		aWidths[0] = iGoodW
		self.drawSortHeader(szTable, aColumns, aWidths, 0, iX + 12, iY + 40)
		aPeriod = self.cutChart(aRows)
		iTurns = len(aPeriod)
		dMade = self.sumGroupRows(aPeriod, 6)
		dUsed = self.sumGroupRows(aPeriod, 7)
		dGoods = {}
		for dSource in (dMade, dUsed, dStock):
			for iYield in dSource.keys():
				dGoods[iYield] = True
		aSorted = []
		for iYield in dGoods.keys():
			iMade = dMade.get(iYield, 0)
			iUsed = dUsed.get(iYield, 0)
			iValue = self.averageRounded(iMade * self.dPrice.get(iYield, 0), iTurns)
			# the figures of the columns after the name; the key of a column is its figure (the name: the name of the good), the standard: the value
			aFigures = [self.averageRounded(iMade, iTurns), self.averageRounded(iUsed, iTurns), self.averageRounded(iMade - iUsed, iTurns), dStock.get(iYield, 0), iValue]
			if self.aSortCol[0] < 0:
				aKey = iValue
			elif self.aSortCol[0] == 0:
				aKey = gc.getYieldInfo(iYield).getDescription()
			else:
				aKey = aFigures[self.aSortCol[0] - 1]
			# (ties: by the value, then by the amount made, so the order stays the same from click to click)
			aSorted.append((aKey, iValue, aFigures[0], iYield, aFigures))
		aSorted.sort()
		if self.aSortDesc[0]:
			aSorted.reverse()
		cRed = self.getColor("COLOR_NEGATIVE_TEXT", "COLOR_CITY_BLUE")
		for (aKey, iValue, iMade, iYield, aFigures) in aSorted:
			iRow = screen.appendTableRow(szTable)
			self.aTableRows.append(iYield)
			screen.setTableText(szTable, 0, iRow, u"<font=2>" + self.yieldLabel(iYield) + u"</font>", "", WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_LEFT_JUSTIFY)
			szSurplus = self.cellSigned(aFigures[2])
			if aFigures[2] < 0:
				szSurplus = self.colorTag(cRed) + szSurplus + u"</color>"
			szStock = self.cellNumber(aFigures[3])
			if iYield in (int(YieldTypes.YIELD_HAMMERS), int(YieldTypes.YIELD_EDUCATION), int(YieldTypes.YIELD_CROSSES)):
				# (hammers, education and crosses are used up in the turn: the amount in the colony says nothing, only the surplus counts)
				szStock = u"-"
			aCells = [self.cellNumber(aFigures[0]), self.cellNumber(aFigures[1]), szSurplus, szStock, self.cellNumber(aFigures[4])]
			for i in range(len(aCells)):
				screen.setTableText(szTable, 1 + i, iRow, u"<font=2>" + aCells[i] + u"</font>", "", WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_RIGHT_JUSTIFY)
		if len(aSorted) == 0:
			self.addText(u"<font=2>" + localText.getText("TXT_KEY_WTP_GS_NO_DATA", ()) + u"</font>", iX + 24, iY + 80, iW - 48, 60)

	# the surplus (production minus consumption): with a sign
	def cellSigned(self, iNumber):
		if iNumber == 0:
			return u""
		return self.signed(iNumber)

	def cellNumber(self, iNumber):
		if iNumber == 0:
			return u""
		return self.groupDigits(iNumber)

	# the headers of a table (iTable: 0 goods, 1 chains) with the column that it is sorted by highlighted (v: biggest first, ^: smallest first) and a transparent button over each header: the click
	# sorts the table (the header of the game reports no clicks), see handleInput; the buttons come after the table so they get the click
	def drawSortHeader(self, szTable, aColumns, aWidths, iTable, iX, iY):
		screen = self.getScreen()
		iColX = iX
		for i in range(len(aColumns)):
			szHead = localText.getText(aColumns[i], ())
			if i == self.aSortCol[iTable]:
				if self.aSortDesc[iTable]:
					szMark = u" v"
				else:
					szMark = u" ^"
				szHead = self.colorTag(self.getColor("COLOR_HIGHLIGHT_TEXT", "COLOR_YELLOW")) + szHead + szMark + u"</color>"
			screen.setTableColumnHeader(szTable, i, u"<font=2>" + szHead + u"</font>", aWidths[i])
			screen.setButtonGFC(self.newName("MSSort"), u"", "", iColX, iY, aWidths[i], 24, WidgetTypes.WIDGET_GENERAL, BTN_SORT + 20 * iTable + i, -1, ButtonStyles.BUTTON_STYLE_LABEL)
			iColX += aWidths[i]

	# --- input ---

	def handleInput(self, inputClass):
		if inputClass.getNotifyCode() == NotifyCode.NOTIFY_CHARACTER:
			if inputClass.getData() == int(InputTypes.KB_ESCAPE):
				self.getScreen().hideScreen()
				return 1
			return 0
		if inputClass.getNotifyCode() == NotifyCode.NOTIFY_LISTBOX_ITEM_SELECTED:
			szName = inputClass.getFunctionName()
			if szName[:7] == "MSTable":
				# a click on a row of the table (the game cuts the digits off the end of the name of a widget in its events, so the name is only "MSTable"; the game reports the row in the mouse Y): the diagram of that good (its production and consumption) or chain
				iRow = inputClass.getMouseY()
				if not self.bChains and self.iTableGood >= 0:
					# (the table of one good by colony: a Shift + click (or right click) or a double click on a row goes back to the goods, a click on a colony shows the diagrams of the
					# good for it; the first click of a double click already shows them, the second one goes back and shows the good of all colonies)
					fNowBack = time.clock() # (not time.time(): it does not advance between the frames of the game)
					bBack = iRow >= 0 and iRow < len(self.aTableRows) and self.aTableRows[iRow] == self.tLastGoodClick[0] and fNowBack - self.tLastGoodClick[1] < 0.5
					if (inputClass.getFlags() & MouseFlags.MOUSE_RBUTTONUP) or CyInterface().shiftKey() or bBack:
						self.tLastGoodClick = (None, 0.0)
						if bBack:
							self.iGoodCurveCity = -1
						self.iTableGood = -1
						self.drawDashboard()
					elif iRow >= 0 and iRow < len(self.aTableRows):
						self.tLastGoodClick = (self.aTableRows[iRow], fNowBack)
						self.iYield = self.iTableGood
						self.iGoodCurveCity = self.aTableRows[iRow]
						self.iCurve = CURVE_PRODUCTION
						self.keepPeriod()
						self.drawDashboard()
					return 1
				if not self.bChains and iRow >= 0 and iRow < len(self.aTableRows):
					# Shift + click, right click (if the game reports it) or a double click (two clicks on the same row within half a second) on a good: this good by colony
					iRowGood = self.aTableRows[iRow]
					fNowGood = time.clock() # (not time.time(): it does not advance between the frames of the game)
					if (inputClass.getFlags() & MouseFlags.MOUSE_RBUTTONUP) or CyInterface().shiftKey() or (iRowGood == self.tLastGoodClick[0] and fNowGood - self.tLastGoodClick[1] < 0.5):
						self.tLastGoodClick = (None, 0.0)
						self.iTableGood = iRowGood
						self.drawDashboard()
						return 1
					self.tLastGoodClick = (iRowGood, fNowGood)
				if self.bChains and self.tChainCity is not None:
					# (the table of one chain by colony: a Shift + click (or right click) or a double click on a row goes back; the first click of a double click already shows the
					# diagram of that colony, the second one goes back and shows the chain of all colonies)
					fNowBack = time.clock() # (not time.time(): it does not advance between the frames of the game)
					bBack = iRow >= 0 and iRow < len(self.aTableRows) and self.aTableRows[iRow] == self.tLastChainClick[0] and fNowBack - self.tLastChainClick[1] < 0.5
					if (inputClass.getFlags() & MouseFlags.MOUSE_RBUTTONUP) or CyInterface().shiftKey() or bBack:
						self.tLastChainClick = (None, 0.0)
						self.tChainCity = None
						self.iChainCurveCity = -1
						self.drawDashboard()
					elif iRow >= 0 and iRow < len(self.aTableRows):
						self.tLastChainClick = (self.aTableRows[iRow], fNowBack)
						# a click on a colony: the diagram shows the lines of this chain for this colony (the period stays)
						self.tChain = self.tChainCity
						self.iCurve = CURVE_CHAIN
						self.iChainCurveCity = self.aTableRows[iRow]
						self.drawDashboard()
					return 1
				if self.bChains and iRow >= 0 and iRow < len(self.aTableRows) and ((inputClass.getFlags() & MouseFlags.MOUSE_RBUTTONUP) or CyInterface().shiftKey()):
					# right click (or Shift + click, in case the game reports no right click of a table): this chain by colony
					self.tChainCity = self.aTableRows[iRow]
					self.drawDashboard()
					return 1
				if self.bChains and iRow >= 0 and iRow < len(self.aTableRows):
					# a double click on a chain (two clicks on the same row within half a second): this chain by colony, as with Shift + click
					fNow = time.clock() # (not time.time(): it does not advance between the frames of the game)
					if self.aTableRows[iRow] == self.tLastChainClick[0] and fNow - self.tLastChainClick[1] < 0.5:
						self.tLastChainClick = (None, 0.0)
						self.tChainCity = self.aTableRows[iRow]
						self.drawDashboard()
						return 1
					self.tLastChainClick = (self.aTableRows[iRow], fNow)
				if iRow >= 0 and iRow < len(self.aTableRows):
					self.keepPeriod() # (the chosen period stays; the whole game becomes the last 20 turns)
					if self.bChains:
						self.tChain = self.aTableRows[iRow]
						self.iChainCurveCity = -1
						self.iCurve = CURVE_CHAIN
					else:
						self.iYield = self.aTableRows[iRow]
						self.iGoodCurveCity = -1
						self.iCurve = CURVE_PRODUCTION
					self.drawDashboard()
				return 1
			if inputClass.getFunctionName() == "MSCity":
				screen = self.getScreen()
				self.iCity = screen.getPullDownData("MSCity", screen.getSelectedPullDownID("MSCity"))
				self.iChainCurveCity = -1 # (the colony of the chain curve follows the filter again)
				self.iGoodCurveCity = -1
				self.aPage = [0] * NUM_PAGES
				self.drawDashboard()
				return 1
		elif inputClass.getNotifyCode() == NotifyCode.NOTIFY_CLICKED:
			if inputClass.getButtonType() == WidgetTypes.WIDGET_GENERAL:
				iData = inputClass.getData1()
				if iData == BTN_EXIT:
					self.getScreen().hideScreen()
					return 1
				elif iData >= BTN_KPI and iData < BTN_KPI + NUM_KPI:
					iTile = iData - BTN_KPI
					if inputClass.getFlags() & MouseFlags.MOUSE_RBUTTONUP:
						self.aKpiWindow[iTile] = 0 # right click: back to the period of the curve
					else:
						self.aKpiWindow[iTile] = (self.aKpiWindow[iTile] + 1) % len(KPI_WINDOWS)
					self.drawDashboard()
					return 1
				elif iData == BTN_PGOOD_BACK:
					self.iProdGood = -1
					self.aPage[PAGE_GOODS] = 0
					self.drawDashboard()
					return 1
				elif iData >= BTN_PGOOD_ROW and iData < BTN_PGOOD_ROW + 40:
					iRow = iData - BTN_PGOOD_ROW
					if iRow < len(self.aProdRows):
						self.iProdGood = self.aProdRows[iRow]
						self.aPage[PAGE_GOODS] = 0
						self.drawDashboard()
					return 1
				elif iData == BTN_PCITY_BACK:
					self.iProdCity = -1
					self.aPage[PAGE_COLONIES] = 0
					self.drawDashboard()
					return 1
				elif iData >= BTN_PCITY_ROW and iData < BTN_PCITY_ROW + 40:
					iRow = iData - BTN_PCITY_ROW
					if iRow < len(self.aProdCityRows):
						self.iProdCity = self.aProdCityRows[iRow]
						self.aPage[PAGE_COLONIES] = 0
						self.drawDashboard()
					return 1
				elif iData == BTN_STOCK_BACK:
					self.iStockGood = -1
					self.aPage[PAGE_STOCK] = 0
					self.drawDashboard()
					return 1
				elif iData >= BTN_STOCK and iData < BTN_STOCK + 40:
					iRow = iData - BTN_STOCK
					if iRow < len(self.aStockRows):
						self.iStockGood = self.aStockRows[iRow]
						self.aPage[PAGE_STOCK] = 0
						self.drawDashboard()
					return 1
				elif iData == BTN_CURVE:
					if inputClass.getFlags() & MouseFlags.MOUSE_RBUTTONUP:
						self.iYield = -1 # right click on the title of the curve: the curves show the value of all goods again
						self.iGoodCurveCity = -1
					self.iCurve = (self.getCurve() + 1) % NUM_CURVES
					if self.iCity >= 0 and self.iCurve == CURVE_COLONIES:
						self.iCurve = CURVE_CITIZENS
					if self.tChain == None and self.iCurve == CURVE_CHAIN:
						self.iCurve = CURVE_FOOD # (the chain is skipped until a chain is chosen)
					self.drawDashboard()
					return 1
				elif iData == BTN_CHART and CyInterface().shiftKey():
					# Shift + click: the start, then the end of a range of turns; all tiles that were not stepped follow it
					self.rangeShiftClick()
					self.drawDashboard()
					return 1
				elif iData == CvMarketStatsScreen.BTN_EXPORT:
					self.exportXlsx()
					return 1
				elif iData == BTN_CHART or iData == BTN_VIEW:
					self.clearRange()
					# a click on the curve or on the button of the view steps the period (right click: the whole game)
					self.iChartWin = CvTroLook.nextPeriod(self.iChartWin, inputClass.getFlags() & MouseFlags.MOUSE_RBUTTONUP, CHART_WINDOWS)
					# the period is the higher one: all tiles follow it again (they can be stepped one by one afterwards)
					self.aKpiWindow = [0] * NUM_KPI
					self.drawDashboard()
					return 1
				elif iData == BTN_TABLE_GOOD_BACK:
					self.iTableGood = -1
					self.iYield = -1 # (the curves show the value of all goods again)
					self.iGoodCurveCity = -1
					self.drawDashboard()
					return 1
				elif iData == BTN_CHAIN_BACK:
					self.tChainCity = None
					self.iChainCurveCity = -1
					self.drawDashboard()
					return 1
				elif iData == BTN_TABLE:
					self.bChains = not self.bChains
					self.tChainCity = None
					self.iTableGood = -1
					self.iYield = -1 # (the curves show the value of all goods again)
					self.iGoodCurveCity = -1
					self.drawDashboard()
					return 1
				elif iData == BTN_GOODS:
					self.bGoodsAmount = not self.bGoodsAmount
					self.aPage[PAGE_GOODS] = 0
					self.drawDashboard()
					return 1
				elif iData == BTN_COLONIES:
					self.bColoniesAmount = not self.bColoniesAmount
					self.aPage[PAGE_COLONIES] = 0
					self.drawDashboard()
					return 1
				elif iData >= BTN_SORT and iData < BTN_SORT + 40:
					# a click on a header (right click: the standard sorting): the same column turns the direction, another one starts with the biggest first (the names: the first first)
					iTable = (iData - BTN_SORT) / 20
					iCol = (iData - BTN_SORT) % 20
					if inputClass.getFlags() & MouseFlags.MOUSE_RBUTTONUP:
						self.aSortCol[iTable] = -1
						self.aSortDesc[iTable] = True
					elif iCol == self.aSortCol[iTable]:
						self.aSortDesc[iTable] = not self.aSortDesc[iTable]
					else:
						self.aSortCol[iTable] = iCol
						self.aSortDesc[iTable] = (iCol != 0)
					self.drawDashboard()
					return 1
				elif iData >= BTN_PAGE and iData < BTN_PAGE + 2 * NUM_PAGES:
					self.stepPage(iData)
					self.drawDashboard()
					return 1
		return 0

	# opened from the city screen (button of a colony) and shown now
	def isOpenFromCity(self):
		try:
			return g_FromCity >= 0 and self.getScreen().isActive()
		except:
			return False

	# after Alt+Tab (CvMainInterface.windowActivatedTradeWindow): the screen closes for a moment, with the colony that is chosen (CvMainInterface.checkReopenLlm opens it
	# again, so that the city screen below it is drawn again)
	def closeForReopen(self):
		global g_PresetCity
		g_PresetCity = self.iCity
		self.bReopening = True
		self.getScreen().hideScreen()

	# closing: back to the city screen when the button of a colony opened this screen, back to the Large Logistics Manager when it opened this screen (it opens again with
	# the state it had, see CvTransportRoutesOverview.g_Restore)
	def onClose(self):
		global g_FromTRM, g_FromCity
		self.aWidgets = []
		self.tLineChart = None
		if getattr(self, "bReopening", False):
			self.bReopening = False
			return 0
		if g_FromCity >= 0:
			iCity = g_FromCity
			g_FromCity = -1
			try:
				if not CyInterface().isCityScreenUp():
					pCity = gc.getPlayer(gc.getGame().getActivePlayer()).getCity(iCity)
					if pCity is not None and not pCity.isNone():
						CyInterface().selectCity(pCity, False)
			except:
				pass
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

