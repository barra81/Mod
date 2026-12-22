## WTP: a small writer of Excel files (.xlsx, Office Open XML) for the export of the windows of the Large Logistics Manager. No library: an .xlsx is a zip file with a few XML files,
## python 2.4 has zipfile. What it can do: several sheets, text and number cells, a few styles (title, header row, numbers with thousands separators, signed numbers with red
## minus, percent, notes, totals), column widths, a frozen header row, a filter on the header row, and line charts over columns of a sheet. The strings are written inline, so
## the file needs no table of strings. Excel, LibreOffice and Google Sheets open the files.
##
## Use: book = CvXlsx.Workbook(); sheet = book.addSheet(u"Name"); sheet.addRow([u"Title"], "title"); sheet.addRow([...], "header"); sheet.addRow([u"Text", 5, 2.5]);
## sheet.setWidths([30, 12]); sheet.freeze(2); sheet.addChart(...); book.save(szPath)
## A cell is a number (int, float), a text (unicode or str), None (empty), or a tuple (value, style). A row has a style for all of its cells that have none of their own.

import os
import time
import zipfile

try:
	unicode
except NameError:
	unicode = str # (only for tests with a newer python)

# the styles: name -> number of the cell format in styles.xml (see STYLE_XML)
STYLES = {"default": 0, "header": 1, "title": 2, "note": 3, "int": 4, "signed": 5, "percent": 6, "decimal": 7, "bold": 8, "total_int": 9, "total_text": 10, "wrap": 11,
	"total_signed": 12, "subtitle": 13, "total_decimal": 14, "total_percent": 15, "plain": 16}

# fonts: 0 normal, 1 bold white (header), 2 bold big (title), 3 grey italic (note), 4 bold, 5 bold medium (subtitle)
# fills: 0 none, 1 gray125 (required), 2 dark brown (header), 3 light sand (totals)
# borders: 0 none, 1 thin line below (header), 2 thin line above (totals)
# number formats: 164 #,##0 / 165 signed / 166 0.0% / 167 0.0
STYLE_XML = u"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
<numFmts count="4"><numFmt numFmtId="164" formatCode="#,##0"/><numFmt numFmtId="165" formatCode="+#,##0;[Red]\\-#,##0;0"/><numFmt numFmtId="166" formatCode="0.0%"/><numFmt numFmtId="167" formatCode="#,##0.0"/></numFmts>
<fonts count="6">
<font><sz val="11"/><name val="Calibri"/><family val="2"/></font>
<font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/><family val="2"/></font>
<font><b/><sz val="16"/><color rgb="FF5A3A1A"/><name val="Calibri"/><family val="2"/></font>
<font><i/><sz val="10"/><color rgb="FF777777"/><name val="Calibri"/><family val="2"/></font>
<font><b/><sz val="11"/><name val="Calibri"/><family val="2"/></font>
<font><b/><sz val="12"/><color rgb="FF5A3A1A"/><name val="Calibri"/><family val="2"/></font>
</fonts>
<fills count="4">
<fill><patternFill patternType="none"/></fill>
<fill><patternFill patternType="gray125"/></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FF6B4423"/><bgColor indexed="64"/></patternFill></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FFF3E7D3"/><bgColor indexed="64"/></patternFill></fill>
</fills>
<borders count="3">
<border><left/><right/><top/><bottom/><diagonal/></border>
<border><left/><right/><top/><bottom style="thin"><color rgb="FF3A2410"/></bottom><diagonal/></border>
<border><left/><right/><top style="thin"><color rgb="FF8A6A44"/></top><bottom/><diagonal/></border>
</borders>
<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
<cellXfs count="17">
<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
<xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center" wrapText="1"/></xf>
<xf numFmtId="0" fontId="2" fillId="0" borderId="0" xfId="0" applyFont="1"/>
<xf numFmtId="0" fontId="3" fillId="0" borderId="0" xfId="0" applyFont="1"/>
<xf numFmtId="164" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>
<xf numFmtId="165" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>
<xf numFmtId="166" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>
<xf numFmtId="167" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>
<xf numFmtId="0" fontId="4" fillId="0" borderId="0" xfId="0" applyFont="1"/>
<xf numFmtId="164" fontId="4" fillId="3" borderId="2" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1"/>
<xf numFmtId="0" fontId="4" fillId="3" borderId="2" xfId="0" applyFont="1" applyFill="1" applyBorder="1"/>
<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>
<xf numFmtId="165" fontId="4" fillId="3" borderId="2" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1"/>
<xf numFmtId="0" fontId="5" fillId="0" borderId="0" xfId="0" applyFont="1"/>
<xf numFmtId="167" fontId="4" fillId="3" borderId="2" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1"/>
<xf numFmtId="166" fontId="4" fillId="3" borderId="2" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1"/>
<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
</cellXfs>
<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
</styleSheet>"""

# the colors of the curves of a chart (series by series)
CHART_COLORS = ("2E7D32", "C62828", "1565C0", "EF6C00", "6A1B9A", "00838F", "AD1457", "558B2F", "4E342E", "546E7A")


def escape(szText):
	"The text for an XML element or attribute; characters that XML does not allow are dropped"
	if not isinstance(szText, unicode):
		try:
			szText = szText.decode("utf-8")
		except:
			szText = unicode(szText)
	szText = szText.replace(u"&", u"&amp;").replace(u"<", u"&lt;").replace(u">", u"&gt;").replace(u'"', u"&quot;")
	aClean = []
	for c in szText:
		iCode = ord(c)
		if iCode >= 32 or iCode == 9 or iCode == 10 or iCode == 13:
			if iCode != 0xFFFE and iCode != 0xFFFF:
				aClean.append(c)
	return u"".join(aClean)


def columnName(iColumn):
	"0 -> A, 25 -> Z, 26 -> AA"
	szName = u""
	iColumn += 1
	while iColumn > 0:
		iRest = (iColumn - 1) % 26
		iColumn = int((iColumn - 1) / 26)
		szName = unichr_(65 + iRest) + szName
	return szName


def unichr_(iCode):
	try:
		return unichr(iCode)
	except NameError:
		return chr(iCode)


def sheetNameOk(szName):
	"A name of a sheet: at most 31 characters, none of []:*?/\\ "
	for c in u"[]:*?/\\":
		szName = szName.replace(c, u" ")
	szName = szName.strip()
	if len(szName) == 0:
		szName = u"Sheet"
	return szName[:31]


class Chart:
	"A line chart (or columns) over columns of a sheet: the categories (e.g. the turns) in one column, one series per column; the first row of the range is the header row"

	def __init__(self, szTitle, iCategoryCol, aSeriesCols, iFirstRow, iLastRow, iHeaderRow, iAnchorCol, iAnchorRow, iWidthCols = 10, iHeightRows = 20, bColumns = False, szYTitle = u""):
		self.szTitle = szTitle
		self.iCategoryCol = iCategoryCol
		self.aSeriesCols = aSeriesCols
		self.iFirstRow = iFirstRow # first data row (0-based)
		self.iLastRow = iLastRow # last data row (0-based)
		self.iHeaderRow = iHeaderRow # row with the names of the series
		self.iAnchorCol = iAnchorCol
		self.iAnchorRow = iAnchorRow
		self.iWidthCols = iWidthCols
		self.iHeightRows = iHeightRows
		self.bColumns = bColumns
		self.szYTitle = szYTitle


class Sheet:
	def __init__(self, szName):
		self.szName = sheetNameOk(szName)
		self.aRows = [] # (cells, style of the row)
		self.aWidths = []
		self.iFreezeRows = 0
		self.iFreezeCols = 0
		self.aFilter = None # (first row, last row, first column, last column), 0-based
		self.aCharts = []
		self.aMerges = []
		self.szTabColor = None

	def addRow(self, aCells, szStyle = None):
		"Adds a row; returns its number (0-based)"
		self.aRows.append((aCells, szStyle))
		return len(self.aRows) - 1

	def addEmptyRow(self):
		return self.addRow([])

	def setWidths(self, aWidths):
		self.aWidths = aWidths

	def freeze(self, iRows, iCols = 0):
		self.iFreezeRows = iRows
		self.iFreezeCols = iCols

	def setFilter(self, iHeaderRow, iLastRow, iFirstCol, iLastCol):
		self.aFilter = (iHeaderRow, iLastRow, iFirstCol, iLastCol)

	def addChart(self, kChart):
		self.aCharts.append(kChart)

	def merge(self, iRow, iFirstCol, iLastCol):
		self.aMerges.append((iRow, iFirstCol, iLastCol))

	def setTabColor(self, szRgb):
		self.szTabColor = szRgb

	def cellXml(self, iRow, iCol, kCell, szRowStyle):
		szStyle = szRowStyle
		kValue = kCell
		if isinstance(kCell, tuple):
			kValue = kCell[0]
			szStyle = kCell[1]
		if kValue is None:
			if szStyle is None or not (szStyle in STYLES) or szStyle == "default":
				return u""
			return u'<c r="%s%d" s="%d"/>' % (columnName(iCol), iRow + 1, STYLES[szStyle])
		szRef = u"%s%d" % (columnName(iCol), iRow + 1)
		iStyle = 0
		if szStyle is not None and (szStyle in STYLES):
			iStyle = STYLES[szStyle]
		if isinstance(kValue, bool):
			kValue = int(kValue)
		if not isinstance(kValue, (unicode, str)):
			if isinstance(kValue, float):
				szNumber = repr(kValue)
				if iStyle == 0:
					iStyle = STYLES["decimal"]
			else:
				szNumber = unicode(int(kValue))
				if iStyle == 0:
					iStyle = STYLES["int"]
			return u'<c r="%s" s="%d"><v>%s</v></c>' % (szRef, iStyle, szNumber)
		return u'<c r="%s" s="%d" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>' % (szRef, iStyle, escape(kValue))

	def toXml(self, bDrawing):
		aXml = [u'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">']
		if self.szTabColor is not None:
			aXml.append(u'<sheetPr><tabColor rgb="FF%s"/></sheetPr>' % self.szTabColor)
		iMaxCol = 0
		for (aCells, szStyle) in self.aRows:
			iMaxCol = max(iMaxCol, len(aCells))
		aXml.append(u'<dimension ref="A1:%s%d"/>' % (columnName(max(0, iMaxCol - 1)), max(1, len(self.aRows))))
		aXml.append(u'<sheetViews><sheetView workbookViewId="0" showGridLines="0">')
		if self.iFreezeRows > 0 or self.iFreezeCols > 0:
			szAttr = u""
			if self.iFreezeCols > 0:
				szAttr += u' xSplit="%d"' % self.iFreezeCols
			if self.iFreezeRows > 0:
				szAttr += u' ySplit="%d"' % self.iFreezeRows
			szPane = u"bottomRight"
			if self.iFreezeCols == 0:
				szPane = u"bottomLeft"
			elif self.iFreezeRows == 0:
				szPane = u"topRight"
			aXml.append(u'<pane%s topLeftCell="%s%d" activePane="%s" state="frozen"/>' % (szAttr, columnName(self.iFreezeCols), self.iFreezeRows + 1, szPane))
		aXml.append(u'</sheetView></sheetViews>')
		aXml.append(u'<sheetFormatPr defaultRowHeight="15"/>')
		if len(self.aWidths) > 0:
			aXml.append(u"<cols>")
			for i in range(len(self.aWidths)):
				aXml.append(u'<col min="%d" max="%d" width="%s" customWidth="1"/>' % (i + 1, i + 1, repr(float(self.aWidths[i]))))
			aXml.append(u"</cols>")
		aXml.append(u"<sheetData>")
		for iRow in range(len(self.aRows)):
			(aCells, szRowStyle) = self.aRows[iRow]
			szHeight = u""
			if szRowStyle == "header":
				szHeight = u' ht="32" customHeight="1"'
			elif szRowStyle == "title":
				szHeight = u' ht="26" customHeight="1"'
			aXml.append(u'<row r="%d"%s>' % (iRow + 1, szHeight))
			for iCol in range(len(aCells)):
				aXml.append(self.cellXml(iRow, iCol, aCells[iCol], szRowStyle))
			aXml.append(u"</row>")
		aXml.append(u"</sheetData>")
		if self.aFilter is not None:
			(iHeader, iLast, iFirstCol, iLastCol) = self.aFilter
			aXml.append(u'<autoFilter ref="%s%d:%s%d"/>' % (columnName(iFirstCol), iHeader + 1, columnName(iLastCol), max(iHeader + 1, iLast + 1)))
		if len(self.aMerges) > 0:
			aXml.append(u'<mergeCells count="%d">' % len(self.aMerges))
			for (iRow, iFirstCol, iLastCol) in self.aMerges:
				aXml.append(u'<mergeCell ref="%s%d:%s%d"/>' % (columnName(iFirstCol), iRow + 1, columnName(iLastCol), iRow + 1))
			aXml.append(u"</mergeCells>")
		aXml.append(u'<pageMargins left="0.5" right="0.5" top="0.75" bottom="0.75" header="0.3" footer="0.3"/>')
		aXml.append(u'<pageSetup orientation="landscape" fitToHeight="0"/>')
		if bDrawingAvailable(self):
			aXml.append(u'<drawing r:id="rId1"/>')
		aXml.append(u"</worksheet>")
		return u"".join(aXml)


def bDrawingAvailable(kSheet):
	return len(kSheet.aCharts) > 0


class Workbook:
	def __init__(self):
		self.aSheets = []

	def addSheet(self, szName):
		kSheet = Sheet(szName)
		# (the names of the sheets are unique, whatever the case)
		aUsed = [s.szName.lower() for s in self.aSheets]
		szBase = kSheet.szName
		iCount = 2
		while kSheet.szName.lower() in aUsed:
			kSheet.szName = szBase[:28] + u" " + unicode(iCount)
			iCount += 1
		self.aSheets.append(kSheet)
		return kSheet

	def chartXml(self, kSheet, kChart):
		szSheet = u"'" + kSheet.szName.replace(u"'", u"''") + u"'"
		iFirst = kChart.iFirstRow + 1
		iLast = kChart.iLastRow + 1
		szCat = u"%s!$%s$%d:$%s$%d" % (szSheet, columnName(kChart.iCategoryCol), iFirst, columnName(kChart.iCategoryCol), iLast)
		aSeries = []
		for i in range(len(kChart.aSeriesCols)):
			iCol = kChart.aSeriesCols[i]
			szColor = CHART_COLORS[i % len(CHART_COLORS)]
			szName = u"%s!$%s$%d" % (szSheet, columnName(iCol), kChart.iHeaderRow + 1)
			szVal = u"%s!$%s$%d:$%s$%d" % (szSheet, columnName(iCol), iFirst, columnName(iCol), iLast)
			szSmooth = u'<c:smooth val="0"/>'
			if kChart.bColumns:
				szSmooth = u""
				szShape = u'<c:spPr><a:solidFill><a:srgbClr val="%s"/></a:solidFill></c:spPr><c:invertIfNegative val="0"/>' % szColor
			else:
				szShape = u'<c:spPr><a:ln w="25400" cap="rnd"><a:solidFill><a:srgbClr val="%s"/></a:solidFill><a:round/></a:ln></c:spPr><c:marker><c:symbol val="none"/></c:marker>' % szColor
			aSeries.append(u'<c:ser><c:idx val="%d"/><c:order val="%d"/><c:tx><c:strRef><c:f>%s</c:f></c:strRef></c:tx>%s<c:cat><c:numRef><c:f>%s</c:f></c:numRef></c:cat><c:val><c:numRef><c:f>%s</c:f></c:numRef></c:val>%s</c:ser>'
				% (i, i, escape(szName), szShape, escape(szCat), escape(szVal), szSmooth))
		if kChart.bColumns:
			szPlot = u'<c:barChart><c:barDir val="col"/><c:grouping val="clustered"/><c:varyColors val="0"/>%s<c:gapWidth val="80"/><c:axId val="111111111"/><c:axId val="222222222"/></c:barChart>' % u"".join(aSeries)
		else:
			szPlot = u'<c:lineChart><c:grouping val="standard"/><c:varyColors val="0"/>%s<c:marker val="1"/><c:axId val="111111111"/><c:axId val="222222222"/></c:lineChart>' % u"".join(aSeries)
		szYTitle = u""
		if len(kChart.szYTitle) > 0:
			szYTitle = u'<c:title><c:tx><c:rich><a:bodyPr rot="-5400000" vert="horz"/><a:p><a:pPr><a:defRPr sz="1000" b="0"/></a:pPr><a:r><a:rPr lang="en-US" sz="1000" b="0"/><a:t>%s</a:t></a:r></a:p></c:rich></c:tx><c:overlay val="0"/></c:title>' % escape(kChart.szYTitle)
		return (u'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<c:chartSpace xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
			u'<c:roundedCorners val="0"/><c:chart><c:title><c:tx><c:rich><a:bodyPr/><a:p><a:pPr><a:defRPr sz="1400" b="1"/></a:pPr><a:r><a:rPr lang="en-US" sz="1400" b="1"/><a:t>%s</a:t></a:r></a:p></c:rich></c:tx><c:overlay val="0"/></c:title>'
			u'<c:autoTitleDeleted val="0"/><c:plotArea><c:layout/>%s'
			u'<c:catAx><c:axId val="111111111"/><c:scaling><c:orientation val="minMax"/></c:scaling><c:delete val="0"/><c:axPos val="b"/><c:numFmt formatCode="General" sourceLinked="1"/><c:majorTickMark val="out"/><c:minorTickMark val="none"/><c:tickLblPos val="low"/><c:crossAx val="222222222"/><c:crosses val="autoZero"/><c:auto val="1"/><c:lblAlgn val="ctr"/><c:lblOffset val="100"/><c:tickLblSkip val="%d"/><c:noMultiLvlLbl val="0"/></c:catAx>'
			u'<c:valAx><c:axId val="222222222"/><c:scaling><c:orientation val="minMax"/></c:scaling><c:delete val="0"/><c:axPos val="l"/><c:majorGridlines><c:spPr><a:ln w="6350"><a:solidFill><a:srgbClr val="D9D9D9"/></a:solidFill></a:ln></c:spPr></c:majorGridlines>%s<c:numFmt formatCode="#,##0" sourceLinked="0"/><c:majorTickMark val="out"/><c:minorTickMark val="none"/><c:tickLblPos val="nextTo"/><c:crossAx val="111111111"/><c:crosses val="autoZero"/><c:crossBetween val="between"/></c:valAx>'
			u'</c:plotArea><c:legend><c:legendPos val="b"/><c:overlay val="0"/></c:legend><c:plotVisOnly val="1"/><c:dispBlanksAs val="gap"/></c:chart></c:chartSpace>') % (escape(kChart.szTitle), szPlot,
			max(1, int((kChart.iLastRow - kChart.iFirstRow + 1) / 20)), szYTitle)

	def drawingXml(self, kSheet, iFirstChart):
		aXml = [u'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<xdr:wsDr xmlns:xdr="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart">']
		for i in range(len(kSheet.aCharts)):
			kChart = kSheet.aCharts[i]
			aXml.append(u'<xdr:twoCellAnchor><xdr:from><xdr:col>%d</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>%d</xdr:row><xdr:rowOff>0</xdr:rowOff></xdr:from><xdr:to><xdr:col>%d</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>%d</xdr:row><xdr:rowOff>0</xdr:rowOff></xdr:to>'
				u'<xdr:graphicFrame macro=""><xdr:nvGraphicFramePr><xdr:cNvPr id="%d" name="Chart %d"/><xdr:cNvGraphicFramePr/></xdr:nvGraphicFramePr><xdr:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/></xdr:xfrm>'
				u'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/chart"><c:chart r:id="rId%d"/></a:graphicData></a:graphic></xdr:graphicFrame><xdr:clientData/></xdr:twoCellAnchor>'
				% (kChart.iAnchorCol, kChart.iAnchorRow, kChart.iAnchorCol + kChart.iWidthCols, kChart.iAnchorRow + kChart.iHeightRows, i + 2, iFirstChart + i, i + 1))
		aXml.append(u"</xdr:wsDr>")
		return u"".join(aXml)

	def save(self, szPath):
		"Writes the file; raises an error when it cannot"
		aFiles = []
		aTypes = [u'<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>', u'<Default Extension="xml" ContentType="application/xml"/>',
			u'<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
			u'<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>']
		aBookRels = []
		aSheetEntries = []
		iChart = 0
		iDrawing = 0
		for i in range(len(self.aSheets)):
			kSheet = self.aSheets[i]
			iNum = i + 1
			aTypes.append(u'<Override PartName="/xl/worksheets/sheet%d.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' % iNum)
			aBookRels.append(u'<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet%d.xml"/>' % (iNum, iNum))
			aSheetEntries.append(u'<sheet name="%s" sheetId="%d" r:id="rId%d"/>' % (escape(kSheet.szName), iNum, iNum))
			aFiles.append((u"xl/worksheets/sheet%d.xml" % iNum, kSheet.toXml(True)))
			if len(kSheet.aCharts) > 0:
				iDrawing += 1
				aFiles.append((u"xl/worksheets/_rels/sheet%d.xml.rels" % iNum, u'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/drawing" Target="../drawings/drawing%d.xml"/></Relationships>' % iDrawing))
				aTypes.append(u'<Override PartName="/xl/drawings/drawing%d.xml" ContentType="application/vnd.openxmlformats-officedocument.drawing+xml"/>' % iDrawing)
				aFiles.append((u"xl/drawings/drawing%d.xml" % iDrawing, self.drawingXml(kSheet, 1)))
				aDrawingRels = []
				for j in range(len(kSheet.aCharts)):
					iChart += 1
					aTypes.append(u'<Override PartName="/xl/charts/chart%d.xml" ContentType="application/vnd.openxmlformats-officedocument.drawingml.chart+xml"/>' % iChart)
					aDrawingRels.append(u'<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/chart" Target="../charts/chart%d.xml"/>' % (j + 1, iChart))
					aFiles.append((u"xl/charts/chart%d.xml" % iChart, self.chartXml(kSheet, kSheet.aCharts[j])))
				aFiles.append((u"xl/drawings/_rels/drawing%d.xml.rels" % iDrawing, u'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">%s</Relationships>' % u"".join(aDrawingRels)))
		iStyleRel = len(self.aSheets) + 1
		aBookRels.append(u'<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>' % iStyleRel)
		aFiles.append((u"[Content_Types].xml", u'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">%s</Types>' % u"".join(aTypes)))
		aFiles.append((u"_rels/.rels", u'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>'))
		aFiles.append((u"xl/workbook.xml", u'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><bookViews><workbookView activeTab="0"/></bookViews><sheets>%s</sheets></workbook>' % u"".join(aSheetEntries)))
		aFiles.append((u"xl/_rels/workbook.xml.rels", u'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">%s</Relationships>' % u"".join(aBookRels)))
		aFiles.append((u"xl/styles.xml", STYLE_XML))
		# the python of the game has no zlib: then the parts are stored without compression (a valid xlsx too, only bigger)
		iCompress = zipfile.ZIP_STORED
		try:
			import zlib
			iCompress = zipfile.ZIP_DEFLATED
		except ImportError:
			pass
		kZip = zipfile.ZipFile(szPath, "w", iCompress)
		try:
			for (szName, szContent) in aFiles:
				kInfo = zipfile.ZipInfo(str(szName), time.localtime()[:6]) # (python 2.4 stores a plain writestr without compression)
				kInfo.compress_type = iCompress
				kInfo.external_attr = 384 << 16
				kZip.writestr(kInfo, szContent.encode("utf-8"))
		finally:
			kZip.close()


# --- where the files go ---

EXPORT_FOLDER = "LLM-Export"

def isModFolder(szFolder):
	"The main folder of the mod: it has the folder Assets and WTP_Settings.txt (the DLL writes it there) or changelog.txt"
	return os.path.isdir(os.path.join(szFolder, "Assets")) and (os.path.isfile(os.path.join(szFolder, "WTP_Settings.txt")) or os.path.isfile(os.path.join(szFolder, "changelog.txt")))


def getModFolder():
	"The main folder of the mod (the one with WTP_Settings.txt, changelog.txt and the folder Assets). In the game the place of this file is not reliable (it can lie in the base game), so: the place of this file and the folders above, the folder of the game, and the folders Mods/<name> of the game; of several the one whose WTP_Settings.txt was written last (the mod that runs)"
	aStarts = []
	try:
		aStarts.append(os.path.abspath(os.path.dirname(__file__)))
	except:
		pass
	try:
		aStarts.append(os.path.abspath(os.getcwd()))
	except:
		pass
	aCandidates = []
	for szStart in aStarts:
		szFolder = szStart
		for i in range(6):
			aCandidates.append(szFolder)
			szMods = os.path.join(szFolder, "Mods")
			try:
				if os.path.isdir(szMods):
					for szName in os.listdir(szMods):
						aCandidates.append(os.path.join(szMods, szName))
			except:
				pass
			szParent = os.path.dirname(szFolder)
			if szParent == szFolder:
				break
			szFolder = szParent
	aFound = []
	for szCandidate in aCandidates:
		try:
			if isModFolder(szCandidate) and szCandidate not in [t[1] for t in aFound]:
				iTime = 0
				if os.path.isfile(os.path.join(szCandidate, "WTP_Settings.txt")):
					iTime = os.path.getmtime(os.path.join(szCandidate, "WTP_Settings.txt"))
				aFound.append((iTime, szCandidate))
		except:
			pass
	if len(aFound) > 0:
		aFound.sort()
		return aFound[-1][1]
	try:
		return os.getcwd()
	except:
		return u"."


def getExportFolder():
	"The folder LLM-Export in the main folder of the mod; it is made when it is missing"
	szFolder = os.path.join(getModFolder(), EXPORT_FOLDER)
	if not os.path.isdir(szFolder):
		os.makedirs(szFolder)
	return szFolder


LOG_FOLDER = "WTP-Logs"
g_szLogFolder = None # (looked for once per start of the game)

def appendLog(szFile, szText):
	"A line for a log file of the mod: folder WTP-Logs in the main folder of the mod (the logs of the DLL go there too); it is made when it is missing"
	global g_szLogFolder
	try:
		if g_szLogFolder is None:
			szFolder = os.path.join(getModFolder(), LOG_FOLDER)
			if not os.path.isdir(szFolder):
				os.makedirs(szFolder)
			g_szLogFolder = szFolder
		f = open(os.path.join(g_szLogFolder, szFile), "a")
		f.write(szText + "\n")
		f.close()
	except:
		pass


def cleanFileName(szName):
	"Only letters, digits and - _ in a name of a file"
	aClean = []
	for c in szName:
		if c.isalnum() or c in u"-_":
			aClean.append(c)
		elif c == u" ":
			aClean.append(u"_")
	return u"".join(aClean)
