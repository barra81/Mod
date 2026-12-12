## Look and steps that the curves and tables of the Large Logistics Manager share (the windows of the transports, the markets and the growth),
## so that a change of the look is made in one place. Python 2.4 (no conditional expressions, no "with").

from CvPythonExtensions import *

# the periods that a click on a curve (and on a tile) steps through: 0 is the whole game, the others the last turns
PERIODS = (0, 20, 40, 60, 100)

# the height of a row of the fine shading behind the curves (the rows of the tables are 24 high)
BAND_ROW_H = 16

# the next period after a click (iIndex: the number in PERIODS); a right click goes back to the whole game
def nextPeriod(iIndex, bRightClick):
	if bRightClick:
		return 0
	return (iIndex + 1) % len(PERIODS)

# the line that tells the period of a curve (the legend line of the card, right edge)
def periodText(localText, iIndex):
	if PERIODS[iIndex] > 0:
		return localText.getText("TXT_KEY_WTP_MS_CURVE_PERIOD", (PERIODS[iIndex],))
	return localText.getText("TXT_KEY_WTP_MS_CURVE_PERIOD_ALL", ())

# the last turns of the rows of a curve (one row per turn) for a period of PERIODS
def cutRows(aRows, iIndex):
	if PERIODS[iIndex] > 0:
		return aRows[-PERIODS[iIndex]:]
	return aRows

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
