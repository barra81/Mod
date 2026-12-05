## Production choice window (WTP)
##
## Replaces the popup "What would you like to build in this settlement?" (CvDLLButtonPopup::launchProductionPopup calls
## CvScreensInterface.showProductionChooser; the popup is only used when this window does not take the colony).
## The background of our tooltips; the name of the colony with its health, happiness and law stays at the top, below it the text of the
## popup (what was finished / what cannot go on), then the list of what the colony can build, which scrolls on its own.
## Colonies that finish at the same time wait in a queue and come one after the other. The window is as wide as its longest text
## (at most 3/8 of the screen) and as high as its list (at most 72% of the screen). The camera goes to the colony of the window.
##
## OOS safety: the units, buildings and father points of the list carry the same widgets as the buttons of the popup
## (WIDGET_TRAIN / WIDGET_CONSTRUCT / WIDGET_CONVINCE with the city ID): a click does exactly what a click in the popup did,
## and the window closes in the next frame. "Examine settlement" and "buy the missing goods" do what the popup did.
##
## Python 2.4: no conditional expressions (a if b else c).

from CvPythonExtensions import *
import CvUtil
import CvScreenEnums
import CvGameInterface

gc = CyGlobalContext()
ArtFileMgr = CyArtFileMgr()
localText = CyTranslator()

# kinds of rows of the list
ROW_EXAMINE = 1
ROW_BUY = 2
ROW_BUILD = 3

class CvProductionChooserScreen:
	"Production choice"

	def __init__(self):
		self.SCREEN_NAME = "ProductionChooserScreen"
		self.TABLE = "ProductionChooserTable"
		self.lPending = [] # (player, city ID, order, data, finish) of the colonies that wait
		self.lRows = [] # table row -> (kind of row, data)
		self.iPlayer = -1
		self.iCity = -1
		self.iOrder = -1
		self.iData = -1
		self.bFinish = False
		self.bClosePending = False
		self.bNextQueued = False

	def getScreen(self):
		return CyGInterfaceScreen(self.SCREEN_NAME, CvScreenEnums.PRODUCTION_CHOOSER_SCREEN)

	# called by the DLL instead of the popup: 1 = the window takes it (shown now or queued), 0 = the popup is used
	def request(self, iCity, iOrder, iData, bFinish):
		iPlayer = gc.getGame().getActivePlayer()
		if iPlayer < 0:
			return 0
		if self.getScreen().isActive():
			self.lPending.append((iPlayer, iCity, iOrder, iData, bFinish))
			return 1
		if self.show(iPlayer, iCity, iOrder, iData, bFinish):
			return 1
		return 0

	# the next colony of the queue (after the window was closed)
	def showNext(self):
		if len(self.lPending) == 0:
			return
		screen = self.getScreen()
		if screen.isActive():
			# (the window of the colony before is still there: it is replaced)
			screen.hideScreen()
		iActive = gc.getGame().getActivePlayer()
		while len(self.lPending) > 0:
			(iPlayer, iCity, iOrder, iData, bFinish) = self.lPending.pop(0)
			if iPlayer != iActive:
				continue
			if self.show(iPlayer, iCity, iOrder, iData, bFinish):
				return

	# the list of what the colony can build, as the popup has it: [(text, button, widget, data1, data2)]
	def getBuildRows(self, pCity, iOrder, iData, bFinish):
		pPlayer = gc.getPlayer(pCity.getOwner())
		kCiv = gc.getCivilizationInfo(pCity.getCivilizationType())
		iCity = pCity.getID()
		eTrainUnit = -1
		eConstructBuilding = -1
		if iOrder == int(OrderTypes.ORDER_TRAIN):
			eTrainUnit = iData
		elif iOrder == int(OrderTypes.ORDER_CONSTRUCT):
			eConstructBuilding = iData

		eRecUnit = CvGameInterface.getRecommendedUnit((pCity,))
		if eRecUnit < 0:
			eRecUnit = pCity.wtpRecommendedUnit()
		eRecBuilding = CvGameInterface.getRecommendedBuilding((pCity,))
		if eRecBuilding < 0:
			eRecBuilding = pCity.wtpRecommendedBuilding()

		lRows = []
		if eRecUnit >= 0 and (eRecUnit != eTrainUnit or bFinish):
			kUnit = gc.getUnitInfo(eRecUnit)
			szText = localText.getText("TXT_KEY_POPUP_RECOMMENDED", (kUnit.getTextKey(), pCity.getUnitProductionTurnsLeft(eRecUnit, 0)))
			lRows.append((szText, pPlayer.getUnitButton(eRecUnit), WidgetTypes.WIDGET_TRAIN, kUnit.getUnitClassType(), iCity))
		if eRecBuilding >= 0 and eRecBuilding != eConstructBuilding:
			kBuilding = gc.getBuildingInfo(eRecBuilding)
			szText = localText.getText("TXT_KEY_POPUP_RECOMMENDED", (kBuilding.getTextKey(), pCity.getBuildingProductionTurnsLeft(eRecBuilding, 0)))
			lRows.append((szText, kBuilding.getButton(), WidgetTypes.WIDGET_CONSTRUCT, kBuilding.getBuildingClassType(), iCity))

		for iClass in range(gc.getNumUnitClassInfos()):
			eUnit = kCiv.getCivilizationUnits(iClass)
			if eUnit < 0 or eUnit == eRecUnit:
				continue
			if not pCity.canTrain(eUnit, False, False):
				continue
			if eUnit == eTrainUnit and not bFinish:
				continue
			szText = u"%s (%d)" % (gc.getUnitInfo(eUnit).getDescription(), pCity.getUnitProductionTurnsLeft(eUnit, 0))
			lRows.append((szText, pPlayer.getUnitButton(eUnit), WidgetTypes.WIDGET_TRAIN, iClass, iCity))

		for iClass in range(gc.getNumBuildingClassInfos()):
			eBuilding = kCiv.getCivilizationBuildings(iClass)
			if eBuilding < 0 or eBuilding == eRecBuilding or eBuilding == eConstructBuilding:
				continue
			if not pCity.canConstruct(eBuilding, False, False, False):
				continue
			szText = u"%s (%d)" % (gc.getBuildingInfo(eBuilding).getDescription(), pCity.getBuildingProductionTurnsLeft(eBuilding, 0))
			lRows.append((szText, gc.getBuildingInfo(eBuilding).getButton(), WidgetTypes.WIDGET_CONSTRUCT, iClass, iCity))

		for i in range(gc.getNumFatherPointInfos()):
			if pCity.canConvince(i, False, False):
				kPoint = gc.getFatherPointInfo(i)
				lRows.append((kPoint.getDescription(), kPoint.getButton(), WidgetTypes.WIDGET_CONVINCE, i, iCity))
		return lRows

	# health, happiness and law of the colony with their icons, coloured like in the city screen (green / red / yellow); happiness and
	# law as the balance with unhappiness and crime, with the icon of the side that wins (the values the city has stored)
	def getStatsText(self, pCity):
		iHealth = pCity.getCityHealth()
		iHappy = pCity.getCityHappiness() - pCity.getCityUnHappiness()
		iLaw = pCity.getCityLaw() - pCity.getCityCrime()
		eHappyIcon = YieldTypes.YIELD_HAPPINESS
		if iHappy < 0:
			eHappyIcon = YieldTypes.YIELD_UNHAPPINESS
		eLawIcon = YieldTypes.YIELD_LAW
		if iLaw < 0:
			eLawIcon = YieldTypes.YIELD_CRIME
		szText = u""
		for (iValue, iShown, eIcon) in [(iHealth, iHealth, YieldTypes.YIELD_HEALTH), (iHappy, abs(iHappy), eHappyIcon), (iLaw, abs(iLaw), eLawIcon)]:
			szColour = u"255,255,0"
			if iValue > 0:
				szColour = u"0,255,0"
			elif iValue < 0:
				szColour = u"255,0,0"
			szText += u"   <color=%s>%d</color>%c" % (szColour, iShown, gc.getYieldInfo(eIcon).getChar())
		return szText

	def show(self, iPlayer, iCity, iOrder, iData, bFinish):
		pPlayer = gc.getPlayer(iPlayer)
		pCity = pPlayer.getCity(iCity)
		if pCity.isNone() or pCity.isProductionAutomated():
			return False
		lBuildRows = self.getBuildRows(pCity, iOrder, iData, bFinish)
		if len(lBuildRows) == 0:
			# the colony can build nothing: no window (as the popup)
			return False

		self.iPlayer = iPlayer
		self.iCity = iCity
		self.iOrder = iOrder
		self.iData = iData
		self.bFinish = bFinish
		self.bClosePending = False
		self.bNextQueued = False

		# the camera goes to the colony, as with the popup (offset, so that the window does not cover it)
		CyInterface().lookAtCityOffset(iCity)

		screen = self.getScreen()
		iScreenW = screen.getXResolution()
		iScreenH = screen.getYResolution()

		# the header of the popup: the first line is the name of the colony (the title, with the values), the rest goes below it
		szHeader = pCity.wtpProductionHeaderText(iOrder, iData, bFinish)
		lLines = szHeader.split(u"\n", 1)
		szName = lLines[0]
		szRest = u""
		if len(lLines) > 1:
			szRest = lLines[1].strip()
		szTitle = u"<font=4b>" + szName + u"</font><font=3>" + self.getStatsText(pCity) + u"</font>"
		szCannot = pCity.wtpProductionCannotBuildText()

		# the width: as wide as the longest text at the top (title or the text of the popup) or of the list, not wider than half the screen
		iMargin = 16
		iIconW = 40 # icon of a row and the scroll bar of the list
		iTextW = CyInterface().determineWidth(szTitle)
		for szLine in szRest.split(u"\n"):
			iTextW = max(iTextW, CyInterface().determineWidth(u"<font=3>" + szLine + u"</font>"))
		for (szText, szButton, eWidget, iData1, iData2) in lBuildRows:
			iTextW = max(iTextW, CyInterface().determineWidth(u"<font=3>" + szText + u"</font>") + iIconW)
		self.W = min(iScreenW * 3 / 8, max(320, iTextW + 2 * iMargin + 8))

		# the height: as much as the list needs, not more than 72% of the screen
		iRowH = 26
		iTitleH = 44
		iRestH = 0
		if len(szRest) > 0:
			iRestH = (szRest.count(u"\n") + 1) * 24 + 10
		iCannotH = 0
		if len(szCannot) > 0:
			iCannotH = 60
		iFooterH = 44
		iRows = len(lBuildRows) + 2
		self.H = min(iScreenH * 72 / 100, iTitleH + iRestH + iRows * iRowH + 12 + iCannotH + iFooterH)

		screen.setRenderInterfaceOnly(False)
		screen.showScreen(PopupStates.POPUPSTATE_IMMEDIATE, False)
		screen.setDimensions((iScreenW - self.W) / 2, (iScreenH - self.H) / 2, self.W, self.H)
		screen.showWindowBackground(False)
		# the background of our tooltips (the dark variant: three layers of the semi-transparent HUD help panel, see CvMainInterface.drawTipWindow)
		for i in range(3):
			screen.addPanel("ProductionChooserBack%d" % i, u"", u"", True, False, 0, 0, self.W, self.H, PanelStyles.PANEL_STYLE_HUD_HELP, WidgetTypes.WIDGET_GENERAL, -1, -1)

		screen.setText("ProductionChooserTitle", "Background", szTitle, CvUtil.FONT_LEFT_JUSTIFY, iMargin, 6, 0, FontTypes.TITLE_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)

		iY = iTitleH
		if iRestH > 0:
			screen.addMultilineText("ProductionChooserText", u"<font=3>" + szRest + u"</font>", iMargin, iY, self.W - 2 * iMargin, iRestH, WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_LEFT_JUSTIFY)
			iY += iRestH

		# what the colony lacks the goods for: above the bottom line
		iListBottom = self.H - iFooterH
		if iCannotH > 0:
			iListBottom -= iCannotH
			screen.addMultilineText("ProductionChooserCannot", u"<font=2>" + szCannot + u"</font>", iMargin, iListBottom + 4, self.W - 2 * iMargin, iCannotH - 4, WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_LEFT_JUSTIFY)

		screen.setText("ProductionChooserExit", "Background", u"<font=3>" + localText.getText("TXT_KEY_PEDIA_SCREEN_EXIT", ()).upper() + u"</font>", CvUtil.FONT_RIGHT_JUSTIFY, self.W - iMargin, self.H - iFooterH + 12, 0, FontTypes.TITLE_FONT, WidgetTypes.WIDGET_CLOSE_SCREEN, -1, -1)
		screen.setActivation("ProductionChooserExit", ActivationTypes.ACTIVATE_MIMICPARENTFOCUS)

		# the list (scrolls on its own; the rows of the popup in its order)
		# (the empty style: the background of the window shows through, as in the tooltips)
		screen.addTableControlGFC(self.TABLE, 1, iMargin, iY, self.W - 2 * iMargin, iListBottom - iY, False, False, 32, 32, TableStyles.TABLE_STYLE_EMPTY)
		screen.enableSelect(self.TABLE, True)
		screen.setTableColumnHeader(self.TABLE, 0, u"", self.W - 2 * iMargin - 20)
		self.lRows = []
		if CvGameInterface.showExamineCityButton((pCity,)):
			self.addRow(screen, localText.getText("TXT_KEY_POPUP_EXAMINE_CITY", ()), ArtFileMgr.getInterfaceArtInfo("INTERFACE_BUTTONS_CITYSELECTION").getPath(), WidgetTypes.WIDGET_GENERAL, -1, -1, (ROW_EXAMINE, -1))
			# buy the missing goods of the project that cannot go on (the prices of the hurry of the city screen)
			if not bFinish and (iOrder == int(OrderTypes.ORDER_TRAIN) or iOrder == int(OrderTypes.ORDER_CONSTRUCT)):
				eUnit = -1
				eBuilding = -1
				if iOrder == int(OrderTypes.ORDER_TRAIN):
					eUnit = iData
				else:
					eBuilding = iData
				iPrice = pCity.wtpBuyMissingYieldsPrice(eUnit, eBuilding)
				if iPrice > 0 and pPlayer.getGold() >= iPrice:
					self.addRow(screen, localText.getText("TXT_KEY_POPUP_BUY_MISSING_YIELDS", (iPrice,)), ArtFileMgr.getInterfaceArtInfo("INTERFACE_BUTTONS_CITYSELECTION").getPath(), WidgetTypes.WIDGET_GENERAL, -1, -1, (ROW_BUY, -1))
		for (szText, szButton, eWidget, iData1, iData2) in lBuildRows:
			self.addRow(screen, szText, szButton, eWidget, iData1, iData2, (ROW_BUILD, -1))
		return True

	def addRow(self, screen, szText, szButton, eWidget, iData1, iData2, tRow):
		iRow = len(self.lRows)
		screen.appendTableRow(self.TABLE)
		screen.setTableText(self.TABLE, 0, iRow, u"<font=3>" + szText + u"</font>", szButton, eWidget, iData1, iData2, CvUtil.FONT_LEFT_JUSTIFY)
		self.lRows.append(tRow)

	def doRow(self, iRow):
		if iRow < 0 or iRow >= len(self.lRows):
			return
		(iKind, iData) = self.lRows[iRow]
		pCity = gc.getPlayer(self.iPlayer).getCity(self.iCity)
		if iKind == ROW_EXAMINE:
			if not pCity.isNone():
				CyInterface().selectCity(pCity, True)
		elif iKind == ROW_BUY:
			# as the popup: the project goes back on the order queue, then only its missing goods are bought
			eHurry = int(HurryTypes.HURRY_GOLD)
			if eHurry >= 0:
				if self.iOrder == int(OrderTypes.ORDER_TRAIN):
					CyMessageControl().sendDoTask(self.iCity, TaskTypes.TASK_PUSH_TRAIN_UNIT, self.iData, -1, False, False, False, False)
				else:
					CyMessageControl().sendDoTask(self.iCity, TaskTypes.TASK_PUSH_CONSTRUCT_BUILDING, self.iData, -1, False, False, False, False)
				CyMessageControl().sendDoTask(self.iCity, TaskTypes.TASK_HURRY, eHurry, 1, False, False, False, False)
		# ROW_BUILD: the widget of the row gives the order (as the button of the popup)
		self.bClosePending = True

	def handleInput(self, inputClass):
		if self.bClosePending:
			return 0
		if inputClass.getNotifyCode() == NotifyCode.NOTIFY_LISTBOX_ITEM_SELECTED and inputClass.getFunctionName() == self.TABLE:
			# tables report the clicked row in getMouseY
			self.doRow(inputClass.getMouseY())
			return 0
		if inputClass.getNotifyCode() == NotifyCode.NOTIFY_CLICKED:
			if inputClass.getButtonType() in (WidgetTypes.WIDGET_TRAIN, WidgetTypes.WIDGET_CONSTRUCT, WidgetTypes.WIDGET_CONVINCE):
				self.bClosePending = True
		return 0

	def update(self, fDelta):
		# closed one frame after the click, so the widget of the row still gives its order
		if self.bClosePending:
			self.bClosePending = False
			screen = self.getScreen()
			if screen.isActive():
				screen.hideScreen()
			# (hiding the screen does not always call onClose)
			self.queueNext()
		return 0

	def onClose(self):
		self.queueNext()
		return 0

	# the next colony of the queue: through the popup queue of the game, after this window is gone (once per window)
	def queueNext(self):
		if self.bNextQueued or len(self.lPending) == 0:
			return
		self.bNextQueued = True
		popupInfo = CyPopupInfo()
		popupInfo.setButtonPopupType(ButtonPopupTypes.BUTTONPOPUP_PYTHON_SCREEN)
		popupInfo.setText(u"showProductionChooserNext")
		popupInfo.addPopup(gc.getGame().getActivePlayer())
