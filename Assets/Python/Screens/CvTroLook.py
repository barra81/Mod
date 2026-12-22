## Look and steps that the curves and tables of the Large Logistics Manager share (the windows of the transports, the markets and the growth),
## so that a change of the look is made in one place. Python 2.4 (no conditional expressions, no "with").

from CvPythonExtensions import *

# the periods that a click on a curve (and on a tile) steps through: 0 is the whole game, the others the last turns
# (the first step from the whole game is 1: the current turn where the window has a figure for every turn (growth, transport), else the block of turns that runs now
# (the DLL counts in blocks of 10 turns, see CvCity::getMarketSnapStat: the figures since the start of the block))
PERIODS = (0, 1, 20, 40, 60, 100)
TURN_PERIODS = PERIODS

# the height of a row of the fine shading behind the curves (the rows of the tables are 24 high)
BAND_ROW_H = 16

# the main heading of a page of the logistics manager: the title in capitals and the turn of the game (the same on every page)
def titleWithTurn(localText, szTitleKey, iTurn):
	return (localText.getText(szTitleKey, ()) + u"  -  " + localText.getText("TXT_KEY_WTP_TRO_TITLE_TURN", (iTurn,))).upper()

# the next period after a click (iIndex: the number in PERIODS); a right click goes back to the whole game
def nextPeriod(iIndex, bRightClick, aPeriods = PERIODS):
	if bRightClick:
		return 0
	return (iIndex + 1) % len(aPeriods)

# the line that tells the period of a curve (the legend line of the card, right edge)
def periodText(localText, iIndex, aPeriods = PERIODS, szNowKey = "TXT_KEY_WTP_MS_CURVE_PERIOD_BLOCK"):
	if aPeriods[iIndex] == 1:
		return localText.getText(szNowKey, ())
	if aPeriods[iIndex] > 0:
		return localText.getText("TXT_KEY_WTP_MS_CURVE_PERIOD", (aPeriods[iIndex],))
	return localText.getText("TXT_KEY_WTP_MS_CURVE_PERIOD_ALL", ())

# the last turns of the rows of a curve (one row per turn) for a period of PERIODS
def cutRows(aRows, iIndex, aPeriods = PERIODS):
	if aPeriods[iIndex] == 1:
		return aRows[-2:] # (the current turn or block: a curve needs two points)
	if aPeriods[iIndex] > 0:
		return aRows[-aPeriods[iIndex]:]
	return aRows

# the rows (the turn is the first number of a row) of a chosen range of turns (tRange: first and last turn, both included; chosen with Shift + click on the curve)
def cutRange(aRows, tRange):
	aResult = []
	for tRow in aRows:
		if tRow[0] >= tRange[0] and tRow[0] <= tRange[1]:
			aResult.append(tRow)
	return aResult

# the line of the curve for a chosen range (tRange) or for the first click of a range (iPick: the turn of it, -1: none); else the line of the period of the curve
def rangeText(localText, tRange, iPick, iIndex, aPeriods = PERIODS, szNowKey = "TXT_KEY_WTP_MS_CURVE_PERIOD_BLOCK"):
	if iPick >= 0:
		return localText.getText("TXT_KEY_WTP_MS_CURVE_RANGE_PICK", (iPick,))
	if tRange is not None:
		return localText.getText("TXT_KEY_WTP_MS_CURVE_RANGE", (tRange[0], tRange[1]))
	return periodText(localText, iIndex, aPeriods, szNowKey)

# the fine shading rows behind a curve, like the rows of the tables: a table without header and selection with empty rows (its style shades every second row lightly).
# The canvas of the curve is made after it and lies over it. The caller keeps the name of the table (szName) to delete it with the other widgets of the curve
def drawBands(screen, szName, iX, iY, iW, iH):
	screen.addTableControlGFC(szName, 1, iX, iY, iW, iH, False, False, 24, 24, TableStyles.TABLE_STYLE_STANDARD)
	screen.setStyle(szName, "Table_StandardCiv_Style")
	screen.enableSelect(szName, False)
	screen.setTableColumnHeader(szName, 0, u"", iW)
	for iBandRow in range(max(1, (iH - 6) / BAND_ROW_H)):
		iRow = screen.appendTableRow(szName)
		screen.setTableRowHeight(szName, iRow, BAND_ROW_H)

# lines of a curve that meet or run side by side must not hide each other: aaY holds per series the pixel heights of its points (None: no point); where the points of
# several series lie at (nearly) the same height the series are shifted a little against each other, in the order of the series, so that all of them stay visible
# (parallel lines run close together, lines that meet part at the point). Returns the shifted heights in the same shape. iStep: the distance of the lines in pixels
def spreadLines(aaY, iStep = 3):
	aaResult = []
	for aY in aaY:
		aaResult.append(list(aY))
	if len(aaY) < 2:
		return aaResult
	iPoints = len(aaY[0])
	for iIndex in range(iPoints):
		aPoints = []
		for iSeries in range(len(aaY)):
			if aaY[iSeries][iIndex] is not None:
				aPoints.append((aaY[iSeries][iIndex], iSeries))
		aPoints.sort()
		# groups of points within 2 pixels of the one before
		iStart = 0
		while iStart < len(aPoints):
			iEnd = iStart + 1
			while iEnd < len(aPoints) and aPoints[iEnd][0] - aPoints[iEnd - 1][0] <= 2:
				iEnd += 1
			iCount = iEnd - iStart
			if iCount > 1:
				aGroup = []
				for iK in range(iStart, iEnd):
					aGroup.append(aPoints[iK][1])
				aGroup.sort() # the order of the series (the same at every point, so the lines do not swap places)
				for iRank in range(iCount):
					aaResult[aGroup[iRank]][iIndex] = aaResult[aGroup[iRank]][iIndex] + (2 * iRank - (iCount - 1)) * iStep / 2
			iStart = iEnd
	return aaResult

# the page of the statistics window that the Large Logistics Manager opens with when it is opened by hand (hotkey or HUD button): 0 the
# normal opening, 1 overview, 2 details, 3 table (the checkbox next to the X of the window); kept in a small file next to the game
DEFAULT_PAGE_FILE = "WTP_LlmSettings.ini"

def loadDefaultPage():
	iPage = 0
	try:
		f = open(DEFAULT_PAGE_FILE, "r")
		for szLine in f.readlines():
			if "=" in szLine:
				aszPart = szLine.strip().split("=")
				if aszPart[0] == "defaultpage":
					iPage = max(0, min(3, int(aszPart[1])))
		f.close()
	except:
		pass
	return iPage

# (user 2026-12-22) the step of the button on the left (0 the shown transports, 1 all of the group, 2 all types) belongs to the default page: it is saved with it
def loadDefaultMode():
	iMode = 1
	try:
		f = open(DEFAULT_PAGE_FILE, "r")
		for szLine in f.readlines():
			if "=" in szLine:
				aszPart = szLine.strip().split("=")
				if aszPart[0] == "defaultmode":
					iMode = max(0, min(2, int(aszPart[1])))
		f.close()
	except:
		pass
	return iMode

def saveDefaultPage(iPage, iMode = 1):
	try:
		f = open(DEFAULT_PAGE_FILE, "w")
		f.write("defaultpage=" + str(iPage) + "\n")
		f.write("defaultmode=" + str(iMode) + "\n")
		f.close()
	except:
		pass


# --- tables with headings of up to two lines (user 2026-12-19) ---
# The header band of a table of the game has the height of one line and cannot be made higher. A heading that does not fit its column in one line is split in two
# lines instead: the first lines stand in a table of its own that has nothing but its header band, right above the real table, the second lines (and the short headings)
# in the header of the real table. Both bands are made by the game, so they look alike

HEAD_H = 24 # the height of a header band (the transparent buttons over a header are as high)
HEAD_CHAR_W = 6.4 # the average width of a letter of a heading (font 2) in pixels, a little generous: a heading is split rather too early than cut off

# the two lines of a heading (line 1 may be empty): a heading that fits stays whole in line 2 (next to the rows), a longer one is split at the space nearest to its middle;
# iExtra: more letters that go behind it (the mark of the sorting)
def splitHead(szText, iWidth, iExtra = 0):
	szText = szText.strip()
	if (len(szText) + iExtra) * HEAD_CHAR_W <= iWidth - 14:
		return (u"", szText)
	iBest = -1
	iMid = len(szText) / 2
	for i in range(len(szText)):
		if szText[i] == u" " and (iBest < 0 or abs(i - iMid) < abs(iBest - iMid)):
			iBest = i
	if iBest < 0:
		return (u"", szText)
	return (szText[:iBest], szText[iBest + 1:])

# a table with the headings aTexts (plain texts) in the columns of the widths aWidths, at iX, iY in the width iW and the height iH (with its headings); aMarks: the text behind a
# heading (the mark of the sorting, "" for none), aOpens: a color tag for a heading (u"" for none; the heading is closed with </color>). Where a heading needs two lines the
# table of the first lines (szBand) is made above it and the real table gets lower. Returns the height of that extra band (0: none), so that the caller can put the
# transparent buttons over both header lines (HEAD_H + the result high)
def addHeadedTable(screen, szTable, szBand, aTexts, aWidths, aMarks, aOpens, iX, iY, iW, iH, bAllowSplit = True):
	aLine1 = []
	aLine2 = []
	bTall = False
	# (user 2026-12-19: the two lines only at 1080p; 1440p and 720p keep their headings in one line as before)
	bSplit = bAllowSplit and 1000 <= screen.getYResolution() < 1400
	for i in range(len(aTexts)):
		if bSplit:
			(szLine1, szLine2) = splitHead(aTexts[i], aWidths[i], len(aMarks[i]))
		else:
			(szLine1, szLine2) = (u"", aTexts[i])
		aLine1.append(szLine1)
		aLine2.append(szLine2)
		if szLine1 != u"":
			bTall = True
	iBand = 0
	if bTall:
		iBand = HEAD_H
		screen.addTableControlGFC(szBand, len(aTexts), iX, iY, iW, HEAD_H + 2, True, False, 24, 24, TableStyles.TABLE_STYLE_STANDARD)
		screen.setStyle(szBand, "Table_StandardCiv_Style")
		screen.enableSelect(szBand, False)
	screen.addTableControlGFC(szTable, len(aTexts), iX, iY + iBand, iW, iH - iBand, True, False, 24, 24, TableStyles.TABLE_STYLE_STANDARD)
	screen.setStyle(szTable, "Table_StandardCiv_Style")
	for i in range(len(aTexts)):
		szOpen = aOpens[i]
		szClose = u""
		if szOpen != u"":
			szClose = u"</color>"
		if bTall:
			screen.setTableColumnHeader(szBand, i, u"<font=2>" + szOpen + aLine1[i] + szClose + u"</font>", aWidths[i])
		screen.setTableColumnHeader(szTable, i, u"<font=2>" + szOpen + aLine2[i] + aMarks[i] + szClose + u"</font>", aWidths[i])
	return iBand
