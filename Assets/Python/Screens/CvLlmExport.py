## WTP: the export of the windows of the Large Logistics Manager (Balance, Growth and production, Markets and custom houses) to Excel files (.xlsx): the button "Export" of a
## window calls exportMarket / exportGrowth / exportBalance with the window. The files go into the folder LLM-Export in the main folder of the mod (next to WTP_Settings.txt),
## named after the window, the turn and the time. They hold the figures of the window as tables (a sheet each, with filter and frozen header row) and curves as charts of
## Excel, so they can be used for own evaluations: the overview sheet follows the period and the colony that the window shows, the sheets per turn hold every turn that
## the game recorded. The writer of the files is CvXlsx.

from CvPythonExtensions import *
import time
import CvXlsx

gc = CyGlobalContext()
localText = CyTranslator()

KEY_REST = -1 # (the "rest" of a split of the balance, CvBalanceStatsScreen)


def T(szKey, aArgs = ()):
	return localText.getText(szKey, aArgs)


def clean(szText):
	"The text of the game without its color tags and symbols (the characters of the game font that stand for a good or gold are in a private area of Unicode)"
	szResult = u""
	for c in szText:
		if ord(c) < 0xE000 or ord(c) > 0xF8FF:
			szResult += c
	return szResult.strip()


def goodName(iYield):
	return clean(gc.getYieldInfo(iYield).getDescription())


def periodText(kScreen, bGrowth = False):
	"What period the figures of the overview cover"
	try:
		if kScreen.tRange is not None:
			return T("TXT_KEY_WTP_XL_PERIOD_RANGE", (kScreen.tRange[0], kScreen.tRange[1]))
	except:
		pass
	try:
		if bGrowth:
			import CvGrowthStatsScreen
			iTurns = CvGrowthStatsScreen.CHART_WINDOWS[kScreen.iChartWin]
		else:
			import CvMarketStatsScreen
			iTurns = CvMarketStatsScreen.VIEW_WINDOWS[kScreen.iView]
			if kScreen.iView > 0:
				return T("TXT_KEY_WTP_XL_PERIOD_FROM", (kScreen.getViewStart(),))
		if iTurns == 1 and bGrowth:
			return T("TXT_KEY_WTP_XL_PERIOD_NOW")
		if iTurns > 0:
			return T("TXT_KEY_WTP_XL_PERIOD_LAST", (iTurns,))
	except:
		pass
	return T("TXT_KEY_WTP_XL_PERIOD_ALL")


def colonyText(kScreen):
	try:
		if kScreen.iCity >= 0:
			pCity = kScreen.player.getCity(kScreen.iCity)
			if pCity is not None and not pCity.isNone():
				return pCity.getName()
	except:
		pass
	return T("TXT_KEY_WTP_MS_ALL_COLONIES")


def playerText(kScreen):
	szName = u""
	try:
		szName = kScreen.player.getName()
	except:
		pass
	try:
		szCiv = clean(kScreen.player.getCivilizationShortDescription(0))
		if len(szCiv) > 0:
			szName = szName + u" (" + szCiv + u")"
	except:
		pass
	return szName


def newBook(kScreen, szWindowKey, bGrowth = False):
	"A workbook with the first sheet (overview) started: title, who and when, the period and the colony; returns (book, sheet)"
	kBook = CvXlsx.Workbook()
	kSheet = kBook.addSheet(T("TXT_KEY_WTP_XL_SHEET_OVERVIEW"))
	kSheet.addRow([T(szWindowKey)], "title")
	kSheet.addRow([T("TXT_KEY_WTP_XL_META_PLAYER"), playerText(kScreen)], "bold")
	kSheet.addRow([T("TXT_KEY_WTP_XL_META_TURN"), (gc.getGame().getGameTurn(), "plain")], "bold")
	kSheet.addRow([T("TXT_KEY_WTP_XL_META_EXPORTED"), time.strftime("%Y-%m-%d %H:%M")], "bold")
	kSheet.addRow([T("TXT_KEY_WTP_XL_META_PERIOD"), periodText(kScreen, bGrowth)], "bold")
	kSheet.addRow([T("TXT_KEY_WTP_XL_META_COLONIES"), colonyText(kScreen)], "bold")
	kSheet.addEmptyRow()
	return (kBook, kSheet)


def finish(kScreen, kBook, szFileKey):
	"Saves the book in the folder LLM-Export; shows the file name in the window. Returns the path, or None when it failed"
	try:
		szName = CvXlsx.cleanFileName(T(szFileKey)) + u"_T%d_" % gc.getGame().getGameTurn() + time.strftime("%Y-%m-%d_%H-%M") + u".xlsx"
		szPath = CvXlsx.os.path.join(CvXlsx.getExportFolder(), szName)
		kBook.save(szPath)
		kScreen.showExportNote(T("TXT_KEY_WTP_XL_DONE", (szPath,)), False)
		return szPath
	except:
		# (no traceback: the game would show it as a popup; the red note right of the button names the error)
		szError = u"?"
		try:
			import sys
			szError = unicode(str(sys.exc_info()[1]), "utf-8", "replace")
		except:
			pass
		kScreen.showExportNote(T("TXT_KEY_WTP_XL_FAIL", (szError,)), True)
		return None


def placeCharts(kSheet, aDefs, iCol, iHeaderRow, iLastRow):
	"The diagrams of a sheet in a grid of two next to each other and three rows (the diagrams of aDefs: (title key, category column, series columns, columns instead of lines, axis title)), from the column iCol on"
	for i in range(len(aDefs)):
		(szTitleKey, iCategory, aSeries, bColumns, szAxis) = aDefs[i]
		kSheet.addChart(CvXlsx.Chart(T(szTitleKey), iCategory, aSeries, iHeaderRow + 1, iLastRow, iHeaderRow, iCol + (i % 2) * 13, 1 + (i // 2) * 24, 12, 22, bColumns, szAxis))


def ratio(iPart, iAll):
	if iAll <= 0:
		return 0.0
	return float(iPart) / float(iAll)


def perTurn(iSum, iTurns):
	return float(iSum) / float(max(1, iTurns))


# the sheet "Explanation": what every figure of the file is and how it comes about. The lists hold ("sec", text key of a heading) or (text key of the name, text key of the explanation);
# for the names the column texts of the windows are used where there are some
EXPLAIN_COMMON = [("sec", "TXT_KEY_WTP_XL_EX_SEC_READ"), ("TXT_KEY_WTP_XL_SHEET_OVERVIEW", "TXT_KEY_WTP_XL_EX_READ_SHEETS"), ("TXT_KEY_WTP_XL_META_PERIOD", "TXT_KEY_WTP_XL_EX_READ_PERIOD"),
	("TXT_KEY_WTP_XL_META_EXPORTED", "TXT_KEY_WTP_XL_EX_READ_SINCE")]
EXPLAIN_MARKET = [("sec", "TXT_KEY_WTP_XL_EX_MS_SEC_SALES"), ("TXT_KEY_WTP_MS_COL_MARKET_GOLD", "TXT_KEY_WTP_XL_EX_MS_MARKET"), ("TXT_KEY_WTP_MS_COL_CUSTOM_GOLD", "TXT_KEY_WTP_XL_EX_MS_CUSTOM"),
	("TXT_KEY_WTP_XL_COL_AFRICA", "TXT_KEY_WTP_XL_EX_MS_AFRICA"), ("TXT_KEY_WTP_MS_COL_SURPLUS_GOLD", "TXT_KEY_WTP_XL_EX_MS_SURPLUS"), ("TXT_KEY_WTP_MS_COL_LOST_VALUE", "TXT_KEY_WTP_XL_EX_MS_LOST"),
	("TXT_KEY_WTP_MS_COL_STOCK", "TXT_KEY_WTP_XL_EX_MS_STOCK"), ("TXT_KEY_WTP_XL_SHEET_BY_COLONY", "TXT_KEY_WTP_XL_EX_MS_BYCOL"), ("sec", "TXT_KEY_WTP_XL_EX_MS_SEC_HIST"),
	("TXT_KEY_WTP_XL_COL_SALES_GOLD", "TXT_KEY_WTP_XL_EX_MS_HIST_TOTAL"), ("TXT_KEY_WTP_XL_COL_TREASURY", "TXT_KEY_WTP_XL_EX_MS_TREASURY"),
	("TXT_KEY_WTP_XL_COL_SALES_CUM", "TXT_KEY_WTP_XL_EX_MS_CUM")]
EXPLAIN_GROWTH = [("sec", "TXT_KEY_WTP_XL_EX_GS_SEC_GOODS"), ("TXT_KEY_WTP_GS_COL_MADE", "TXT_KEY_WTP_XL_EX_GS_MADE"), ("TXT_KEY_WTP_GS_COL_CONSUMED", "TXT_KEY_WTP_XL_EX_GS_USED"),
	("TXT_KEY_WTP_GS_COL_SURPLUS", "TXT_KEY_WTP_XL_EX_GS_SURPLUS"), ("TXT_KEY_WTP_GS_FOOD_SURPLUS", "TXT_KEY_WTP_XL_EX_GS_FOOD"), ("TXT_KEY_WTP_GS_COL_STOCK", "TXT_KEY_WTP_XL_EX_GS_STOCK"),
	("TXT_KEY_WTP_GS_COL_VALUE", "TXT_KEY_WTP_XL_EX_GS_VALUE"), ("sec", "TXT_KEY_WTP_XL_EX_GS_SEC_TURNS"), ("TXT_KEY_WTP_XL_COL_COLONIES", "TXT_KEY_WTP_XL_EX_GS_COLONIES"),
	("TXT_KEY_WTP_XL_COL_CITIZENS", "TXT_KEY_WTP_XL_EX_GS_CITIZENS"), ("TXT_KEY_WTP_XL_COL_ON_PLOTS", "TXT_KEY_WTP_XL_EX_GS_PLOTS"), ("TXT_KEY_WTP_XL_COL_IN_BUILDINGS", "TXT_KEY_WTP_XL_EX_GS_BUILDINGS"),
	("TXT_KEY_WTP_XL_COL_IDLE", "TXT_KEY_WTP_XL_EX_GS_IDLE"), ("TXT_KEY_WTP_XL_COL_UNITS", "TXT_KEY_WTP_XL_EX_GS_UNITS"), ("TXT_KEY_WTP_XL_COL_PRODUCTION_VALUE", "TXT_KEY_WTP_XL_EX_GS_PRODVAL"),
	("TXT_KEY_WTP_XL_COL_FOOD", "TXT_KEY_WTP_XL_EX_GS_FOODCOL"), ("TXT_KEY_WTP_XL_COL_GOODS_MADE", "TXT_KEY_WTP_XL_EX_GS_PIECES"), ("TXT_KEY_WTP_XL_COL_GOODS_STOCK", "TXT_KEY_WTP_XL_EX_GS_PIECES")]
EXPLAIN_BALANCE = [("sec", "TXT_KEY_WTP_XL_EX_BS_SEC_LEDGER"), ("TXT_KEY_WTP_BS_COL_INCOME", "TXT_KEY_WTP_XL_EX_BS_LEDGER"), ("TXT_KEY_WTP_BS_COL_NET", "TXT_KEY_WTP_XL_EX_BS_NET"),
	("TXT_KEY_WTP_BS_KIND_8", "TXT_KEY_WTP_XL_EX_BS_TAX"), ("TXT_KEY_WTP_XL_COL_TREASURY", "TXT_KEY_WTP_XL_EX_BS_TREASURY"), ("TXT_KEY_WTP_XL_SHEET_BY_COLONY", "TXT_KEY_WTP_XL_EX_BS_SPLIT"), ("TXT_KEY_WTP_XL_COL_RUNNING", "TXT_KEY_WTP_XL_EX_BS_RUNNING"),
	("sec", "TXT_KEY_WTP_XL_EX_BS_SEC_KINDS")] + [("TXT_KEY_WTP_BS_KIND_%d" % i, "TXT_KEY_WTP_XL_EX_KIND_%d" % i) for i in range(20)]


EXPLAIN_TRANSPORT = [("sec", "TXT_KEY_WTP_XL_EX_TR_SEC"), ("TXT_KEY_WTP_XL_TR_META_GROUP", "TXT_KEY_WTP_XL_EX_TR_GROUP"), ("TXT_KEY_WTP_XL_TR_F_EARN", "TXT_KEY_WTP_XL_EX_TR_EARN"),
	("TXT_KEY_WTP_XL_TR_F_UTIL", "TXT_KEY_WTP_XL_EX_TR_UTIL"), ("TXT_KEY_WTP_XL_TR_F_MARGIN", "TXT_KEY_WTP_XL_EX_TR_MARGIN"), ("TXT_KEY_WTP_XL_TR_F_EUROPE", "TXT_KEY_WTP_XL_EX_TR_SOURCES"),
	("TXT_KEY_WTP_XL_TR_F_NEAR", "TXT_KEY_WTP_XL_EX_TR_DANGER"), ("TXT_KEY_WTP_XL_SHEET_TRANSPORTS", "TXT_KEY_WTP_XL_EX_TR_TRANSPORTS"), ("TXT_KEY_WTP_XL_SHEET_GOODS", "TXT_KEY_WTP_XL_EX_TR_GOODS"),
	("TXT_KEY_WTP_XL_SHEET_DESTINATIONS", "TXT_KEY_WTP_XL_EX_TR_PLACES"), ("TXT_KEY_WTP_XL_SHEET_TURNS", "TXT_KEY_WTP_XL_EX_TR_TURNS")]


def addExplanation(kBook, aWindow):
	"The last sheet of the book: the figures of the file and how they come about (the common part, then the one of the window)"
	kSheet = kBook.addSheet(T("TXT_KEY_WTP_XL_EX_SHEET"))
	kSheet.addRow([T("TXT_KEY_WTP_XL_EX_HEAD_NAME"), T("TXT_KEY_WTP_XL_EX_HEAD_TEXT")], "header")
	for (szName, szText) in EXPLAIN_COMMON + aWindow:
		if szName == "sec":
			kSheet.addEmptyRow()
			kSheet.addRow([T(szText)], "subtitle")
		else:
			kSheet.addRow([(clean(T(szName)), "wrap"), (T(szText), "wrap")])
	kSheet.setWidths([34, 120])
	kSheet.freeze(1)
	kSheet.setTabColor("8A8A8A")


# ---------------------------------------------------------------- markets and custom houses

def exportMarket(kScreen):
	import CvMarketStatsScreen as M
	(kBook, kSheet) = newBook(kScreen, "TXT_KEY_WTP_MS_TITLE")
	aCities = kScreen.getChosenCities()
	dSums = kScreen.getYieldSums()
	dStock = kScreen.getStockOfChosen()
	# 1. the goods (sums over the colonies of the window)
	kSheet.addRow([T("TXT_KEY_WTP_XL_GOODS_TITLE")], "subtitle")
	aHeader = [T("TXT_KEY_WTP_MS_COL_GOOD"), T("TXT_KEY_WTP_MS_COL_MARKET_AMOUNT"), T("TXT_KEY_WTP_MS_COL_MARKET_GOLD"), T("TXT_KEY_WTP_MS_COL_CUSTOM_AMOUNT"), T("TXT_KEY_WTP_MS_COL_CUSTOM_GOLD"),
		T("TXT_KEY_WTP_XL_COL_AFRICA"), T("TXT_KEY_WTP_MS_COL_SURPLUS_AMOUNT"), T("TXT_KEY_WTP_MS_COL_SURPLUS_GOLD"), T("TXT_KEY_WTP_MS_COL_LOST_AMOUNT"), T("TXT_KEY_WTP_MS_COL_LOST_VALUE"),
		T("TXT_KEY_WTP_MS_COL_STOCK")]
	iHeader = kSheet.addRow(aHeader, "header")
	aGoods = []
	for iYield in dSums.keys():
		aGoods.append(iYield)
	for iYield in dStock.keys():
		if not (iYield in dSums):
			aGoods.append(iYield)
	aSorted = []
	for iYield in aGoods:
		aValues = dSums.get(iYield, [0] * M.NUM_MS)
		aSorted.append((-(aValues[M.MS_MARKET_GOLD] + aValues[M.MS_CUSTOM_GOLD] + aValues[M.MS_SURPLUS_GOLD]), goodName(iYield), iYield))
	aSorted.sort()
	aTotals = [0] * (M.NUM_MS + 1)
	for (iKey, szName, iYield) in aSorted:
		aValues = list(dSums.get(iYield, [0] * M.NUM_MS)) + [dStock.get(iYield, 0)]
		for i in range(len(aValues)):
			aTotals[i] += aValues[i]
		kSheet.addRow([szName] + aValues)
	if len(aSorted) > 0:
		kSheet.setFilter(iHeader, iHeader + len(aSorted), 0, len(aHeader) - 1)
	kSheet.addRow([T("TXT_KEY_WTP_XL_TOTAL")] + [(i, "total_int") for i in aTotals], "total_text")
	kSheet.addEmptyRow()
	kSheet.addRow([T("TXT_KEY_WTP_XL_NOTE_MARKET")], "note")
	kSheet.setWidths([28] + [15] * 10)
	kSheet.setTabColor("6B4423")
	# 2. every colony and good
	kColony = kBook.addSheet(T("TXT_KEY_WTP_XL_SHEET_BY_COLONY"))
	iColonyHeader = kColony.addRow([T("TXT_KEY_WTP_MS_COL_COLONY")] + aHeader[:10], "header")
	iRows = 0
	for (szName, iCity) in kScreen.aCities:
		if not (iCity in aCities):
			continue
		dYields = kScreen.dStats.get(iCity, {})
		aNames = []
		for iYield in dYields.keys():
			aNames.append((goodName(iYield), iYield))
		aNames.sort()
		for (szGood, iYield) in aNames:
			aValues = dYields[iYield]
			bAny = False
			for iValue in aValues:
				if iValue != 0:
					bAny = True
			if bAny:
				kColony.addRow([szName, szGood] + list(aValues))
				iRows += 1
	if iRows > 0:
		kColony.setFilter(iColonyHeader, iColonyHeader + iRows, 0, 10)
	kColony.freeze(iColonyHeader + 1)
	kColony.setWidths([24, 26] + [15] * 9)
	kColony.setTabColor("A67C52")
	# 3. the history: per turn (the sums of the colonies of the window), with the treasury
	kHistory = kBook.addSheet(T("TXT_KEY_WTP_XL_SHEET_HISTORY"))
	aHistory = kScreen.getHistorySums()
	dAmounts = kScreen.getAmountSums()
	aHistHeader = [T("TXT_KEY_WTP_XL_COL_TURN"), T("TXT_KEY_WTP_MS_COL_MARKET_GOLD"), T("TXT_KEY_WTP_MS_COL_CUSTOM_GOLD"), T("TXT_KEY_WTP_MS_COL_SURPLUS_GOLD"), T("TXT_KEY_WTP_MS_COL_LOST_VALUE"),
		T("TXT_KEY_WTP_XL_COL_SALES_GOLD"), T("TXT_KEY_WTP_MS_COL_MARKET_AMOUNT"), T("TXT_KEY_WTP_MS_COL_CUSTOM_AMOUNT"), T("TXT_KEY_WTP_MS_COL_SURPLUS_AMOUNT"), T("TXT_KEY_WTP_MS_COL_LOST_AMOUNT"),
		T("TXT_KEY_WTP_XL_COL_TREASURY"), T("TXT_KEY_WTP_XL_COL_SALES_CUM")]
	iHistHeader = kHistory.addRow(aHistHeader, "header")
	iCumulative = 0
	for (iTurn, aValues) in aHistory:
		aAmounts = dAmounts.get(iTurn, None)
		iTreasury = kScreen.dGoldTurn.get(iTurn, kScreen.dGold.get(iTurn, None))
		iCumulative += aValues[0] + aValues[1] + aValues[2]
		aRow = [(iTurn, "plain"), aValues[0], aValues[1], aValues[2], aValues[3], aValues[0] + aValues[1] + aValues[2]]
		if aAmounts is not None:
			aRow = aRow + [aAmounts[0], aAmounts[1], aAmounts[2], aAmounts[3]]
		else:
			aRow = aRow + [None, None, None, None]
		aRow.append(iTreasury)
		aRow.append(iCumulative)
		kHistory.addRow(aRow)
	iLast = iHistHeader + len(aHistory)
	kHistory.freeze(iHistHeader + 1)
	kHistory.setWidths([10] + [15] * 11)
	kHistory.setTabColor("C9A66B")
	if len(aHistory) > 1:
		kHistory.setFilter(iHistHeader, iLast, 0, 11)
		szGold = T("TXT_KEY_WTP_XL_COL_GOLD")
		placeCharts(kHistory, [("TXT_KEY_WTP_XL_CHART_SALES", 0, [1, 2, 3, 4], False, szGold), ("TXT_KEY_WTP_XL_CHART_TOTAL_SALES", 0, [5], False, szGold),
			("TXT_KEY_WTP_XL_CHART_AMOUNTS", 0, [6, 7, 8], False, u""), ("TXT_KEY_WTP_XL_CHART_LOST", 0, [9], True, u""),
			("TXT_KEY_WTP_XL_COL_TREASURY", 0, [10], False, szGold), ("TXT_KEY_WTP_XL_CHART_SALES_CUM", 0, [11], False, szGold)], 13, iHistHeader, iLast)
	addExplanation(kBook, EXPLAIN_MARKET)
	return finish(kScreen, kBook, "TXT_KEY_WTP_XL_FILE_MARKET")


# ---------------------------------------------------------------- growth and production

def exportGrowth(kScreen):
	(kBook, kSheet) = newBook(kScreen, "TXT_KEY_WTP_GS_TITLE", True)
	aRows = kScreen.getRows()
	aPeriod = kScreen.cutChart(aRows)
	iTurns = max(1, len(aPeriod))
	dMade = kScreen.sumGroupRows(aPeriod, 6)
	dUsed = kScreen.sumGroupRows(aPeriod, 7)
	dStock = kScreen.getStock()
	dPrice = kScreen.dPrice
	# 1. the goods: per turn on average in the period, the stock now
	kSheet.addRow([T("TXT_KEY_WTP_XL_GOODS_TITLE")], "subtitle")
	aHeader = [T("TXT_KEY_WTP_MS_COL_GOOD"), T("TXT_KEY_WTP_GS_COL_MADE"), T("TXT_KEY_WTP_GS_COL_CONSUMED"), T("TXT_KEY_WTP_GS_COL_SURPLUS"), T("TXT_KEY_WTP_GS_COL_STOCK"), T("TXT_KEY_WTP_GS_COL_VALUE"),
		T("TXT_KEY_WTP_XL_COL_PRICE")]
	iHeader = kSheet.addRow(aHeader, "header")
	dGoods = {}
	for dSource in (dMade, dUsed, dStock):
		for iYield in dSource.keys():
			dGoods[iYield] = True
	aSorted = []
	for iYield in dGoods.keys():
		aSorted.append((-dMade.get(iYield, 0) * dPrice.get(iYield, 0), goodName(iYield), iYield))
	aSorted.sort()
	fSumMade = 0.0
	fSumValue = 0.0
	iSumStock = 0
	for (iKey, szName, iYield) in aSorted:
		fMade = perTurn(dMade.get(iYield, 0), iTurns)
		fUsed = perTurn(dUsed.get(iYield, 0), iTurns)
		fValue = fMade * dPrice.get(iYield, 0)
		if kScreen.isGood(iYield):
			fSumMade += fMade
			fSumValue += fValue
			iSumStock += dStock.get(iYield, 0)
		kSheet.addRow([szName, (fMade, "decimal"), (fUsed, "decimal"), (fMade - fUsed, "decimal"), (dStock.get(iYield, 0), "int"), (fValue, "decimal"), (dPrice.get(iYield, 0), "int")])
	if len(aSorted) > 0:
		kSheet.setFilter(iHeader, iHeader + len(aSorted), 0, len(aHeader) - 1)
	kSheet.addRow([T("TXT_KEY_WTP_XL_TOTAL"), (fSumMade, "total_decimal"), None, None, (iSumStock, "total_int"), (fSumValue, "total_decimal"), None], "total_text")
	kSheet.addEmptyRow()
	kSheet.addRow([T("TXT_KEY_WTP_XL_NOTE_FOOD")], "note")
	kSheet.addRow([T("TXT_KEY_WTP_XL_NOTE_GROWTH")], "note")
	kSheet.setWidths([28, 15, 15, 15, 15, 16, 12])
	kSheet.setTabColor("6B4423")
	# 2. per turn: the colonies and the citizens, with the value of the production
	kTurns = kBook.addSheet(T("TXT_KEY_WTP_XL_SHEET_TURNS"))
	aTurnHeader = [T("TXT_KEY_WTP_XL_COL_TURN"), T("TXT_KEY_WTP_XL_COL_COLONIES"), T("TXT_KEY_WTP_XL_COL_CITIZENS"), T("TXT_KEY_WTP_XL_COL_ON_PLOTS"), T("TXT_KEY_WTP_XL_COL_IN_BUILDINGS"),
		T("TXT_KEY_WTP_XL_COL_IDLE"), T("TXT_KEY_WTP_XL_COL_UNITS"), T("TXT_KEY_WTP_XL_COL_PRODUCTION_VALUE"), T("TXT_KEY_WTP_XL_COL_CONSUMPTION_VALUE"),
		T("TXT_KEY_WTP_XL_COL_FOOD"), clean(gc.getYieldInfo(YieldTypes.YIELD_HAMMERS).getDescription()), T("TXT_KEY_WTP_XL_COL_GOODS_MADE"), T("TXT_KEY_WTP_XL_COL_GOODS_STOCK")]
	iTurnHeader = kTurns.addRow(aTurnHeader, "header")
	iHammers = int(YieldTypes.YIELD_HAMMERS)
	for tRow in aRows:
		(iTurn, iColonies, iPop, iField, iBuilding, iIdle, dTurnMade, dTurnUsed, dTurnStock, iUnits) = tRow
		iStockPieces = 0
		for iYield in dTurnStock.keys():
			if kScreen.isGood(iYield):
				iStockPieces += dTurnStock[iYield]
		kTurns.addRow([(iTurn, "plain"), iColonies, iPop, iField, iBuilding, iIdle, iUnits, kScreen.getProductionValue(dTurnMade), kScreen.getProductionValue(dTurnUsed),
			kScreen.getFoodSurplus(tRow), dTurnMade.get(iHammers, 0), kScreen.getProductionAmount(dTurnMade), iStockPieces])
	iLast = iTurnHeader + len(aRows)
	kTurns.freeze(iTurnHeader + 1)
	kTurns.setWidths([10, 12, 12, 14, 16, 14, 16, 18, 18, 14, 14, 16, 16])
	kTurns.setTabColor("A67C52")
	if len(aRows) > 1:
		kTurns.setFilter(iTurnHeader, iLast, 0, len(aTurnHeader) - 1)
		placeCharts(kTurns, [("TXT_KEY_WTP_XL_CHART_CITIZENS", 0, [2, 3, 4, 5], False, T("TXT_KEY_WTP_XL_COL_CITIZENS")), ("TXT_KEY_WTP_XL_CHART_VALUE", 0, [7, 8], False, T("TXT_KEY_WTP_XL_COL_GOLD")),
			("TXT_KEY_WTP_XL_CHART_FOOD", 0, [9], False, u""), ("TXT_KEY_WTP_XL_CHART_HAMMERS", 0, [10], False, u""),
			("TXT_KEY_WTP_XL_CHART_GOODS_MADE", 0, [11], False, u""), ("TXT_KEY_WTP_XL_CHART_GOODS_STOCK", 0, [12], False, u"")], 14, iTurnHeader, iLast)
	# 3. every good per turn (long table: made, consumed and stored in the colonies of the window)
	kGoods = kBook.addSheet(T("TXT_KEY_WTP_XL_SHEET_GOODS_TURN"))
	iGoodsHeader = kGoods.addRow([T("TXT_KEY_WTP_XL_COL_TURN"), T("TXT_KEY_WTP_MS_COL_GOOD"), T("TXT_KEY_WTP_GS_COL_MADE"), T("TXT_KEY_WTP_GS_COL_CONSUMED"), T("TXT_KEY_WTP_GS_COL_STOCK")], "header")
	iCount = 0
	for tRow in aRows:
		dTurnMade = tRow[6]
		dTurnUsed = tRow[7]
		dTurnStock = tRow[8]
		dYields = {}
		for dSource in (dTurnMade, dTurnUsed, dTurnStock):
			for iYield in dSource.keys():
				dYields[iYield] = True
		aNames = []
		for iYield in dYields.keys():
			aNames.append((goodName(iYield), iYield))
		aNames.sort()
		for (szName, iYield) in aNames:
			kGoods.addRow([(tRow[0], "plain"), szName, dTurnMade.get(iYield, 0), dTurnUsed.get(iYield, 0), dTurnStock.get(iYield, 0)])
			iCount += 1
	if iCount > 0:
		kGoods.setFilter(iGoodsHeader, iGoodsHeader + iCount, 0, 4)
	kGoods.freeze(iGoodsHeader + 1)
	kGoods.setWidths([10, 28, 14, 14, 14])
	kGoods.setTabColor("C9A66B")
	# 4. the colonies: in the period of the window, per turn on average, per good
	kColony = kBook.addSheet(T("TXT_KEY_WTP_XL_SHEET_BY_COLONY"))
	iColonyHeader = kColony.addRow([T("TXT_KEY_WTP_MS_COL_COLONY"), T("TXT_KEY_WTP_XL_COL_CITIZENS_NOW"), T("TXT_KEY_WTP_MS_COL_GOOD"), T("TXT_KEY_WTP_GS_COL_MADE"), T("TXT_KEY_WTP_GS_COL_CONSUMED"),
		T("TXT_KEY_WTP_GS_COL_SURPLUS"), T("TXT_KEY_WTP_GS_COL_STOCK"), T("TXT_KEY_WTP_GS_COL_VALUE")], "header")
	iCount = 0
	for (szCity, iCity) in kScreen.aCities:
		if kScreen.iCity >= 0 and kScreen.iCity != iCity:
			continue
		pCity = kScreen.player.getCity(iCity)
		iPopNow = 0
		if pCity is not None and not pCity.isNone():
			iPopNow = pCity.getPopulation()
		aCityPeriod = kScreen.getCityPeriodRows(iCity)
		iCityTurns = max(1, len(aCityPeriod))
		dCityMade = kScreen.sumGroup(aCityPeriod, 0)
		dCityUsed = kScreen.sumGroup(aCityPeriod, 1)
		dYields = {}
		for dSource in (dCityMade, dCityUsed):
			for iYield in dSource.keys():
				dYields[iYield] = True
		if pCity is not None and not pCity.isNone():
			for iYield in range(YieldTypes.NUM_YIELD_TYPES):
				if pCity.getYieldStored(iYield) > 0:
					dYields[iYield] = True
		aNames = []
		for iYield in dYields.keys():
			aNames.append((goodName(iYield), iYield))
		aNames.sort()
		for (szGood, iYield) in aNames:
			fMade = perTurn(dCityMade.get(iYield, 0), iCityTurns)
			fUsed = perTurn(dCityUsed.get(iYield, 0), iCityTurns)
			iStored = 0
			if pCity is not None and not pCity.isNone():
				iStored = pCity.getYieldStored(iYield)
			kColony.addRow([szCity, (iPopNow, "int"), szGood, (fMade, "decimal"), (fUsed, "decimal"), (fMade - fUsed, "decimal"), (iStored, "int"), (fMade * dPrice.get(iYield, 0), "decimal")])
			iCount += 1
	if iCount > 0:
		kColony.setFilter(iColonyHeader, iColonyHeader + iCount, 0, 7)
	kColony.freeze(iColonyHeader + 1)
	kColony.setWidths([24, 14, 26, 14, 14, 14, 14, 16])
	kColony.setTabColor("D9BF8C")
	addExplanation(kBook, EXPLAIN_GROWTH)
	return finish(kScreen, kBook, "TXT_KEY_WTP_XL_FILE_GROWTH")


# ---------------------------------------------------------------- transports (the window of the Large Logistics Manager)

def readGoodHistory(kScreen, szIds):
	"The gold received, the gold paid and the value unloaded in colonies per turn (all goods and transports of szIds added up): {turn: [received, paid, colony value]}"
	dTurns = {}
	try:
		szData = kScreen.player.getTransportGoodHistoryData(szIds)
	except:
		return dTurns
	for szLine in szData.split(u"\n"):
		aParts = szLine.split(u"\t")
		if len(aParts) < 5:
			continue
		try:
			iTurn = int(aParts[0])
			if not (iTurn in dTurns):
				dTurns[iTurn] = [0, 0, 0]
			for i in range(3):
				dTurns[iTurn][i] += int(aParts[2 + i])
		except:
			pass
	return dTurns


def transportMoney(aData):
	"The gold figures of the statistics of a transport (or of several added up): (value unloaded before taxes and fees, paid, taxes and fees, earnings, value unloaded in colonies)"
	iValue = aData[6] - aData[13]
	return (iValue + aData[8], aData[7], aData[8], iValue - aData[7], aData[13])


def exportTransports(kScreen):
	"The statistics of the transports of the group that the window shows (routes, manual, full automatic, native traders): overview, transports, goods, destinations, per turn"
	if kScreen.iTypeFilter == 4:
		kScreen.showExportNote(T("TXT_KEY_WTP_XL_FAIL", (T("TXT_KEY_WTP_XL_TR_NONE"),)), True)
		return None
	dTransports = {}
	for dTransport in kScreen.Transports:
		dTransports[dTransport["unit"]] = dTransport
	aList = [] # (earnings, name, kind, routes, unit data, transport)
	aIds = []
	aTurnLog = {}
	for iUnit in kScreen.getTotalUnits("ALL"):
		pUnit = kScreen.player.getUnit(iUnit)
		if pUnit is None or pUnit.isNone():
			continue
		aData = None
		try:
			aData = kScreen.readChartData(0, pUnit.getTransportChartData())
		except:
			pass
		if aData is None:
			continue
		dTransport = dTransports.get(iUnit, {})
		szName = dTransport.get("name", None)
		if szName is None:
			szName = pUnit.getName()
		szKind = T("TXT_KEY_WTP_TRANSPORT_OVERVIEW_SEA")
		if dTransport.get("land", False):
			szKind = T("TXT_KEY_WTP_TRANSPORT_OVERVIEW_LAND")
		iRoutes = None
		if kScreen.iTypeFilter == 0 and len(dTransport) > 0:
			iRoutes = kScreen.getAssignedCount(dTransport)
		aList.append((-transportMoney(aData)[3], clean(szName), szKind, iRoutes, aData))
		aIds.append(iUnit)
		# the log of the goods on board per turn (only for one transport: the data of one transport hold its log)
		for i in range(aData[15]):
			iBase = 16 + 3 * i
			if len(aData) > iBase + 2:
				tOld = aTurnLog.get(aData[iBase], (0, 0))
				aTurnLog[aData[iBase]] = (tOld[0] + aData[iBase + 1], tOld[1] + aData[iBase + 2])
	if len(aList) == 0:
		kScreen.showExportNote(T("TXT_KEY_WTP_XL_FAIL", (T("TXT_KEY_WTP_XL_TR_NONE"),)), True)
		return None
	aList.sort()
	szIds = u",".join([str(i) for i in aIds])
	aSum = None
	try:
		aSum = kScreen.readChartData(0, kScreen.player.getTransportChartDataSum(szIds))
	except:
		pass
	if aSum is None:
		kScreen.showExportNote(T("TXT_KEY_WTP_XL_FAIL", (T("TXT_KEY_WTP_XL_TR_NONE"),)), True)
		return None
	bRecent = kScreen.bStatsRecent
	kScreen.bStatsRecent = False # (the file holds everything since the transports are in service)
	try:
		dDetail = kScreen.readDetailData(aIds)
	finally:
		kScreen.bStatsRecent = bRecent
	# --- 1. overview
	kBook = CvXlsx.Workbook()
	kSheet = kBook.addSheet(T("TXT_KEY_WTP_XL_SHEET_OVERVIEW"))
	kSheet.addRow([T("TXT_KEY_WTP_XL_TR_TITLE", (kScreen.getGroupName(),))], "title")
	kSheet.addRow([T("TXT_KEY_WTP_XL_META_PLAYER"), playerText(kScreen)], "bold")
	kSheet.addRow([T("TXT_KEY_WTP_XL_META_TURN"), (gc.getGame().getGameTurn(), "plain")], "bold")
	kSheet.addRow([T("TXT_KEY_WTP_XL_META_EXPORTED"), time.strftime("%Y-%m-%d %H:%M")], "bold")
	kSheet.addRow([T("TXT_KEY_WTP_XL_META_PERIOD"), T("TXT_KEY_WTP_XL_TR_PERIOD")], "bold")
	kSheet.addRow([T("TXT_KEY_WTP_XL_TR_META_GROUP"), kScreen.getGroupName()], "bold")
	kSheet.addRow([T("TXT_KEY_WTP_XL_TR_META_COUNT"), (len(aList), "plain")], "bold")
	kSheet.addEmptyRow()
	iTurns = max(1, aSum[0])
	(iGross, iPaid, iTax, iEarn, iColony) = transportMoney(aSum)
	iIdle = 0
	iAmountSum = 0
	iIdleIndex = 16 + 3 * aSum[15]
	if len(aSum) > iIdleIndex:
		iIdle = aSum[iIdleIndex]
	if len(aSum) > iIdleIndex + 1:
		iAmountSum = aSum[iIdleIndex + 1]
	kSheet.addRow([T("TXT_KEY_WTP_XL_TR_F_HEAD"), T("TXT_KEY_WTP_XL_COL_GOLD")], "header")
	aFigures = [("TXT_KEY_WTP_XL_TR_F_TURNS", (aSum[0], "int")), ("TXT_KEY_WTP_XL_TR_F_EARN", (iEarn, "signed")), ("TXT_KEY_WTP_XL_TR_F_EARN_TURN", (perTurn(iEarn, iTurns), "decimal")),
		("TXT_KEY_WTP_XL_TR_F_VALUE", (iGross, "int")), ("TXT_KEY_WTP_XL_TR_F_PAID", (iPaid, "int")), ("TXT_KEY_WTP_XL_TR_F_TAX", (iTax, "int")),
		("TXT_KEY_WTP_XL_TR_F_EUROPE", (aSum[9], "int")), ("TXT_KEY_WTP_XL_TR_F_AFRICA", (aSum[10], "int")), ("TXT_KEY_WTP_XL_TR_F_ROYAL", (aSum[11], "int")), ("TXT_KEY_WTP_XL_TR_F_DEALS", (aSum[12], "int")),
		("TXT_KEY_WTP_XL_TR_F_COLONY", (iColony, "int")), ("TXT_KEY_WTP_XL_TR_F_UTIL", (ratio(aSum[4], aSum[5]), "percent")), ("TXT_KEY_WTP_XL_TR_F_EMPTY", (ratio(aSum[1], iTurns), "percent")),
		("TXT_KEY_WTP_XL_TR_F_HALF", (ratio(max(0, aSum[2] - aSum[1]), iTurns), "percent")), ("TXT_KEY_WTP_XL_TR_F_FULL", (ratio(aSum[3], iTurns), "percent")),
		("TXT_KEY_WTP_XL_TR_F_IDLE", (ratio(iIdle, iTurns), "percent")), ("TXT_KEY_WTP_XL_TR_F_GOODS", (perTurn(iAmountSum, iTurns), "decimal"))]
	tMargin = kScreen.computeMargin(dDetail)
	if tMargin is not None:
		aFigures.append(("TXT_KEY_WTP_XL_TR_F_MARGIN", (tMargin[0] / 100.0, "percent")))
	if dDetail is not None:
		aFigures.append(("TXT_KEY_WTP_XL_TR_F_NEAR", (dDetail["danger"][0], "int")))
		aFigures.append(("TXT_KEY_WTP_XL_TR_F_STOPS", (dDetail["danger"][1], "int")))
		aFigures.append(("TXT_KEY_WTP_XL_TR_F_ATTACKED", (dDetail["danger"][2], "int")))
	for (szKey, tValue) in aFigures:
		kSheet.addRow([T(szKey), tValue])
	kSheet.setWidths([52, 18])
	kSheet.setTabColor("6B4423")
	# --- 2. the transports
	kUnits = kBook.addSheet(T("TXT_KEY_WTP_XL_SHEET_TRANSPORTS"))
	aHeader = [T("TXT_KEY_WTP_XL_TR_COL_NAME"), T("TXT_KEY_WTP_XL_TR_COL_KIND"), T("TXT_KEY_WTP_XL_TR_COL_ROUTES"), T("TXT_KEY_WTP_XL_TR_COL_TURNS"), T("TXT_KEY_WTP_XL_TR_COL_EMPTY"),
		T("TXT_KEY_WTP_XL_TR_COL_UTIL"), T("TXT_KEY_WTP_XL_TR_COL_VALUE"), T("TXT_KEY_WTP_XL_TR_COL_PAID"), T("TXT_KEY_WTP_XL_TR_COL_TAX"), T("TXT_KEY_WTP_XL_TR_COL_EARN"),
		T("TXT_KEY_WTP_XL_TR_COL_EARN_TURN"), T("TXT_KEY_WTP_XL_TR_F_EUROPE"), T("TXT_KEY_WTP_XL_TR_F_AFRICA"), T("TXT_KEY_WTP_XL_TR_F_ROYAL"), T("TXT_KEY_WTP_XL_TR_F_DEALS"),
		T("TXT_KEY_WTP_XL_TR_F_COLONY"), T("TXT_KEY_WTP_XL_TR_COL_IDLE"), T("TXT_KEY_WTP_XL_TR_COL_GOODS_TURN")]
	iUnitHeader = kUnits.addRow(aHeader, "header")
	for (iKey, szName, szKind, iRoutes, aData) in aList:
		(iGrossU, iPaidU, iTaxU, iEarnU, iColonyU) = transportMoney(aData)
		iTurnsU = max(1, aData[0])
		iIdleU = 0
		iAmountU = 0
		iIndexU = 16 + 3 * aData[15]
		if len(aData) > iIndexU:
			iIdleU = aData[iIndexU]
		if len(aData) > iIndexU + 1:
			iAmountU = aData[iIndexU + 1]
		kUnits.addRow([szName, szKind, iRoutes, (aData[0], "int"), (aData[1], "int"), (ratio(aData[4], aData[5]), "percent"), (iGrossU, "int"), (iPaidU, "int"), (iTaxU, "int"), (iEarnU, "signed"),
			(perTurn(iEarnU, iTurnsU), "decimal"), (aData[9], "int"), (aData[10], "int"), (aData[11], "int"), (aData[12], "int"), (iColonyU, "int"), (iIdleU, "int"), (perTurn(iAmountU, iTurnsU), "decimal")])
	kUnits.setFilter(iUnitHeader, iUnitHeader + len(aList), 0, len(aHeader) - 1)
	kUnits.freeze(iUnitHeader + 1, 1)
	kUnits.setWidths([30, 12, 10, 12, 12, 14, 16, 14, 16, 14, 16, 14, 14, 14, 14, 18, 14, 16])
	kUnits.setTabColor("A67C52")
	iTop = min(15, len(aList))
	kUnits.addChart(CvXlsx.Chart(T("TXT_KEY_WTP_XL_CHART_TR_EARN"), 0, [9], iUnitHeader + 1, iUnitHeader + iTop, iUnitHeader, len(aHeader) + 1, 1, 12, 22, True, T("TXT_KEY_WTP_XL_COL_GOLD")))
	# --- 3. the goods
	if dDetail is not None and len(dDetail["yields"]) > 0:
		kGoods = kBook.addSheet(T("TXT_KEY_WTP_XL_SHEET_GOODS"))
		aGoodsHeader = [T("TXT_KEY_WTP_MS_COL_GOOD"), T("TXT_KEY_WTP_XL_TR_COL_SOLD"), T("TXT_KEY_WTP_XL_TR_COL_SOLD_GOLD"), T("TXT_KEY_WTP_XL_TR_COL_BOUGHT"), T("TXT_KEY_WTP_XL_TR_COL_BOUGHT_GOLD"),
			T("TXT_KEY_WTP_XL_TR_COL_TAX"), T("TXT_KEY_WTP_XL_TR_COL_COLONY_AMOUNT"), T("TXT_KEY_WTP_XL_TR_COL_COLONY_VALUE"), T("TXT_KEY_WTP_XL_TR_COL_DEAL_AMOUNT"),
			T("TXT_KEY_WTP_XL_TR_COL_SELL_PRICE"), T("TXT_KEY_WTP_XL_TR_COL_BUY_PRICE")]
		iGoodsHeader = kGoods.addRow(aGoodsHeader, "header")
		aGoodRows = []
		for iYield in dDetail["yields"].keys():
			aValues = dDetail["yields"][iYield]
			aGoodRows.append((-(aValues[1] + aValues[4] + aValues[6]), goodName(iYield), aValues))
		aGoodRows.sort()
		for (iKey, szGood, aValues) in aGoodRows:
			fSell = None
			if aValues[0] > 0:
				fSell = float(aValues[1]) / aValues[0]
			fBuy = None
			if aValues[3] > 0:
				fBuy = float(aValues[4]) / aValues[3]
			kGoods.addRow([szGood, (aValues[0], "int"), (aValues[1], "int"), (aValues[3], "int"), (aValues[4], "int"), (aValues[2], "int"), (aValues[5], "int"), (aValues[6], "int"), (aValues[7], "int"),
				(fSell, "decimal"), (fBuy, "decimal")])
		kGoods.setFilter(iGoodsHeader, iGoodsHeader + len(aGoodRows), 0, len(aGoodsHeader) - 1)
		kGoods.freeze(iGoodsHeader + 1, 1)
		kGoods.setWidths([26, 12, 12, 12, 12, 12, 18, 18, 12, 18, 18])
		kGoods.setTabColor("C9A66B")
		iTopGoods = min(12, len(aGoodRows))
		kGoods.addChart(CvXlsx.Chart(T("TXT_KEY_WTP_XL_CHART_TR_GOODS"), 0, [2, 4, 7], iGoodsHeader + 1, iGoodsHeader + iTopGoods, iGoodsHeader, len(aGoodsHeader) + 1, 1, 12, 22, True, T("TXT_KEY_WTP_XL_COL_GOLD")))
	# --- 4. the destinations
	if dDetail is not None and len(dDetail["places"]) > 0:
		kPlaces = kBook.addSheet(T("TXT_KEY_WTP_XL_SHEET_DESTINATIONS"))
		iPlaceHeader = kPlaces.addRow([T("TXT_KEY_WTP_XL_TR_COL_PLACE"), T("TXT_KEY_WTP_XL_TR_COL_PLACE_AMOUNT"), T("TXT_KEY_WTP_XL_TR_COL_PLACE_VALUE"), T("TXT_KEY_WTP_XL_TR_COL_PLACE_IDLE")], "header")
		aPlaces = []
		for (iKey, szPlace, iAmount, iValue, iStill) in dDetail["places"]:
			aPlaces.append((-iValue, clean(szPlace), iAmount, iValue, iStill))
		aPlaces.sort()
		for (iKey, szPlace, iAmount, iValue, iStill) in aPlaces:
			kPlaces.addRow([szPlace, (iAmount, "int"), (iValue, "int"), (iStill, "int")])
		kPlaces.setFilter(iPlaceHeader, iPlaceHeader + len(aPlaces), 0, 3)
		kPlaces.freeze(iPlaceHeader + 1)
		kPlaces.setWidths([34, 16, 16, 18])
		kPlaces.setTabColor("D9BF8C")
	# --- 5. per turn
	dTurnGold = readGoodHistory(kScreen, szIds)
	aTurnKeys = {}
	for iTurn in dTurnGold.keys():
		aTurnKeys[iTurn] = True
	for iTurn in aTurnLog.keys():
		aTurnKeys[iTurn] = True
	if len(aTurnKeys) > 0:
		aTurns = list(aTurnKeys.keys())
		aTurns.sort()
		kTurns = kBook.addSheet(T("TXT_KEY_WTP_XL_SHEET_TURNS"))
		aTurnHeader = [T("TXT_KEY_WTP_XL_COL_TURN"), T("TXT_KEY_WTP_XL_TR_COL_RECEIVED"), T("TXT_KEY_WTP_XL_TR_COL_PAID_TURN"), T("TXT_KEY_WTP_XL_TR_COL_EARN_NET"), T("TXT_KEY_WTP_XL_TR_COL_COLONY_TURN"),
			T("TXT_KEY_WTP_XL_TR_COL_ONBOARD"), T("TXT_KEY_WTP_XL_TR_COL_UNLOADED"), T("TXT_KEY_WTP_XL_TR_COL_RUNNING")]
		iTurnHeader = kTurns.addRow(aTurnHeader, "header")
		iRunning = 0
		for iTurn in range(aTurns[0], aTurns[-1] + 1):
			aGold = dTurnGold.get(iTurn, [0, 0, 0])
			tLog = aTurnLog.get(iTurn, None)
			iRunning += aGold[0] - aGold[1]
			aRow = [(iTurn, "plain"), aGold[0], aGold[1], (aGold[0] - aGold[1], "signed"), aGold[2]]
			if tLog is not None:
				aRow = aRow + [tLog[0], tLog[1]]
			else:
				aRow = aRow + [None, None]
			aRow.append((iRunning, "signed"))
			kTurns.addRow(aRow)
		iLast = iTurnHeader + (aTurns[-1] - aTurns[0] + 1)
		kTurns.freeze(iTurnHeader + 1)
		kTurns.setWidths([10, 14, 14, 14, 20, 18, 18, 20])
		kTurns.setTabColor("A67C52")
		if iLast > iTurnHeader + 1:
			kTurns.setFilter(iTurnHeader, iLast, 0, len(aTurnHeader) - 1)
			szGold = T("TXT_KEY_WTP_XL_COL_GOLD")
			placeCharts(kTurns, [("TXT_KEY_WTP_XL_CHART_TR_RECEIVED", 0, [1, 2], False, szGold), ("TXT_KEY_WTP_XL_CHART_TR_NET", 0, [3], True, szGold),
				("TXT_KEY_WTP_XL_CHART_TR_RUNNING", 0, [7], False, szGold), ("TXT_KEY_WTP_XL_CHART_TR_COLONY", 0, [4], False, szGold),
				("TXT_KEY_WTP_XL_CHART_TR_ONBOARD", 0, [5], False, u""), ("TXT_KEY_WTP_XL_CHART_TR_UNLOADED", 0, [6], False, u"")], 9, iTurnHeader, iLast)
	addExplanation(kBook, EXPLAIN_TRANSPORT)
	return finish(kScreen, kBook, "TXT_KEY_WTP_XL_FILE_TRANSPORTS")


# ---------------------------------------------------------------- balance

def exportBalance(kScreen):
	import CvBalanceStatsScreen as B
	(kBook, kSheet) = newBook(kScreen, "TXT_KEY_WTP_BS_TITLE")
	tTurns = kScreen.getViewTurns()
	iTurns = kScreen.countTurns(tTurns)
	dKinds = kScreen.dKinds
	# 1. the sources (income and expenses by kind) in the period of the window
	kSheet.addRow([T("TXT_KEY_WTP_XL_SOURCES_TITLE")], "subtitle")
	aHeader = [T("TXT_KEY_WTP_BS_COL_KIND"), T("TXT_KEY_WTP_BS_COL_INCOME"), T("TXT_KEY_WTP_BS_COL_EXPENSES"), T("TXT_KEY_WTP_BS_COL_NET"), T("TXT_KEY_WTP_BS_COL_SHARE_IN"),
		T("TXT_KEY_WTP_BS_COL_SHARE_OUT"), T("TXT_KEY_WTP_BS_COL_PER_TURN")]
	iHeader = kSheet.addRow(aHeader, "header")
	(iAllIn, iAllOut) = kScreen.sumInOut(dKinds)
	aSorted = []
	for iKind in dKinds.keys():
		aSorted.append((-(dKinds[iKind][0] + dKinds[iKind][1]), iKind))
	aSorted.sort()
	iFirst = iHeader + 1
	for (iKey, iKind) in aSorted:
		(iIn, iOut) = dKinds[iKind]
		kSheet.addRow([kScreen.kindName(iKind), (iIn, "int"), (iOut, "int"), (iIn - iOut, "signed"), (ratio(iIn, iAllIn), "percent"), (ratio(iOut, iAllOut), "percent"), (perTurn(iIn - iOut, iTurns), "decimal")])
	if len(aSorted) > 0:
		kSheet.setFilter(iHeader, iHeader + len(aSorted), 0, len(aHeader) - 1)
	kSheet.addRow([T("TXT_KEY_WTP_XL_TOTAL"), (iAllIn, "total_int"), (iAllOut, "total_int"), (iAllIn - iAllOut, "total_signed"), None, None, (perTurn(iAllIn - iAllOut, iTurns), "total_decimal")], "total_text")
	kSheet.addEmptyRow()
	kSheet.addRow([T("TXT_KEY_WTP_XL_NOTE_BALANCE")], "note")
	kSheet.setWidths([34, 15, 15, 15, 14, 14, 14])
	kSheet.setTabColor("6B4423")
	# 2. per turn (the whole player: every source; one colony: income and expenses), with the treasury
	kTurns = kBook.addSheet(T("TXT_KEY_WTP_XL_SHEET_TURNS"))
	aKindsUsed = []
	if kScreen.iCity < 0:
		aRows = kScreen.aTurnRows
		for iKind in range(B.NUM_KINDS):
			for (iTurn, aValues) in aRows:
				if len(aValues) > 2 * iKind + 1 and (aValues[2 * iKind] != 0 or aValues[2 * iKind + 1] != 0):
					aKindsUsed.append(iKind)
					break
	else:
		aRows = kScreen.getCityRows(kScreen.iCity)
	aTurnHeader = [T("TXT_KEY_WTP_XL_COL_TURN"), T("TXT_KEY_WTP_BS_COL_INCOME"), T("TXT_KEY_WTP_BS_COL_EXPENSES"), T("TXT_KEY_WTP_BS_COL_NET"), T("TXT_KEY_WTP_XL_COL_TREASURY")]
	for iKind in aKindsUsed:
		szKind = kScreen.kindName(iKind)
		aTurnHeader.append(szKind + u": " + T("TXT_KEY_WTP_BS_COL_INCOME"))
		aTurnHeader.append(szKind + u": " + T("TXT_KEY_WTP_BS_COL_EXPENSES"))
	aTurnHeader.append(T("TXT_KEY_WTP_XL_COL_RUNNING"))
	iRunningCol = len(aTurnHeader) - 1
	iTurnHeader = kTurns.addRow(aTurnHeader, "header")
	iRunning = 0
	aKindTotals = []
	for (iTurn, aValues) in aRows:
		if kScreen.iCity < 0:
			iIn = 0
			iOut = 0
			for iKind in range(min(B.NUM_KINDS, len(aValues) / 2)):
				iIn += aValues[2 * iKind]
				iOut += aValues[2 * iKind + 1]
		else:
			iIn = aValues[0]
			iOut = aValues[1]
		iRunning += iIn - iOut
		aRow = [(iTurn, "plain"), iIn, iOut, (iIn - iOut, "signed"), kScreen.dGoldTurn.get(iTurn, kScreen.dGold.get(iTurn, None))]
		for iKind in aKindsUsed:
			if len(aValues) > 2 * iKind + 1:
				aRow.append(aValues[2 * iKind])
				aRow.append(aValues[2 * iKind + 1])
			else:
				aRow.append(0)
				aRow.append(0)
		aRow.append(iRunning)
		kTurns.addRow(aRow)
	iLast = iTurnHeader + len(aRows)
	kTurns.freeze(iTurnHeader + 1, 1)
	kTurns.setWidths([10, 14, 14, 14, 14] + [16] * (2 * len(aKindsUsed)) + [18])
	kTurns.setTabColor("A67C52")
	if len(aRows) > 1:
		kTurns.setFilter(iTurnHeader, iLast, 0, len(aTurnHeader) - 1)
		szGold = T("TXT_KEY_WTP_XL_COL_GOLD")
		# the six largest sources of the income and of the expenses (by the sum over the turns of the sheet) for the two diagrams by source
		aInBy = []
		aOutBy = []
		for i in range(len(aKindsUsed)):
			iSumIn = 0
			iSumOut = 0
			for (iTurn, aValues) in aRows:
				iSumIn += aValues[2 * aKindsUsed[i]]
				iSumOut += aValues[2 * aKindsUsed[i] + 1]
			if iSumIn > 0:
				aInBy.append((-iSumIn, 5 + 2 * i))
			if iSumOut > 0:
				aOutBy.append((-iSumOut, 6 + 2 * i))
		aInBy.sort()
		aOutBy.sort()
		aDefs = [("TXT_KEY_WTP_XL_CHART_BALANCE", 0, [1, 2], False, szGold), ("TXT_KEY_WTP_XL_CHART_NET", 0, [3], True, szGold), ("TXT_KEY_WTP_XL_COL_TREASURY", 0, [4], False, szGold)]
		if len(aInBy) > 0:
			aDefs.append(("TXT_KEY_WTP_XL_CHART_INCOME_BY", 0, [t[1] for t in aInBy[:6]], False, szGold))
		if len(aOutBy) > 0:
			aDefs.append(("TXT_KEY_WTP_XL_CHART_EXPENSES_BY", 0, [t[1] for t in aOutBy[:6]], False, szGold))
		aDefs.append(("TXT_KEY_WTP_XL_CHART_RUNNING", 0, [iRunningCol], False, szGold))
		placeCharts(kTurns, aDefs, iRunningCol + 2, iTurnHeader, iLast)
	# 3. the splits (by colony, good, partner) in the period of the window
	for (iDim, szSheetKey, szColumnKey) in ((B.DIM_COLONY, "TXT_KEY_WTP_XL_SHEET_BY_COLONY", "TXT_KEY_WTP_BS_COL_COLONY"), (B.DIM_GOOD, "TXT_KEY_WTP_XL_SHEET_BY_GOOD", "TXT_KEY_WTP_BS_COL_GOOD"),
			(B.DIM_PARTNER, "TXT_KEY_WTP_XL_SHEET_BY_PARTNER", "TXT_KEY_WTP_BS_COL_PARTNER")):
		aSplit = kScreen.dSplit.get(iDim, [])
		kSplit = kBook.addSheet(T(szSheetKey))
		iSplitHeader = kSplit.addRow([T("TXT_KEY_WTP_BS_COL_KIND"), T(szColumnKey), T("TXT_KEY_WTP_BS_COL_INCOME"), T("TXT_KEY_WTP_BS_COL_EXPENSES"), T("TXT_KEY_WTP_BS_COL_NET")], "header")
		aNamed = []
		for (iKind, iKey, iIn, iOut) in aSplit:
			if iIn == 0 and iOut == 0:
				continue
			szKey = u""
			if iDim == B.DIM_GOOD and iKey >= 0 and iKey < YieldTypes.NUM_YIELD_TYPES:
				szKey = goodName(iKey)
			else:
				szKey = clean(kScreen.keyName(iDim, iKey, iKind, iIn, iOut))
			aNamed.append((kScreen.kindName(iKind), szKey, iIn, iOut))
		aNamed.sort()
		for (szKind, szKey, iIn, iOut) in aNamed:
			kSplit.addRow([szKind, szKey, (iIn, "int"), (iOut, "int"), (iIn - iOut, "signed")])
		if len(aNamed) > 0:
			kSplit.setFilter(iSplitHeader, iSplitHeader + len(aNamed), 0, 4)
		kSplit.freeze(iSplitHeader + 1)
		kSplit.setWidths([34, 30, 15, 15, 15])
		kSplit.setTabColor("C9A66B")
	addExplanation(kBook, EXPLAIN_BALANCE)
	return finish(kScreen, kBook, "TXT_KEY_WTP_XL_FILE_BALANCE")
