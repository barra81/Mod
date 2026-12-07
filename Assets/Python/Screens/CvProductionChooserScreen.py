## Production choice window (WTP)
##
## Replaces the popup "What would you like to build in this settlement?" (CvDLLButtonPopup::launchProductionPopup calls
## CvScreensInterface.showProductionChooser; the popup is only used when this window does not take the colony).
## The background of our tooltips; at the top, fixed: the name of the colony with health, happiness, law, production, bells, crosses,
## education and culture, a line with the storage (stock, net per turn,
## maximum, coloured as in the city screen), harbour and barracks places and the defense bonus, below it the text of the
## popup (what was finished / what cannot go on), then the list of what the colony can build, which scrolls on its own. After the
## buildings, greyed: the next stage of a building of the colony that the list leaves out because a precondition is missing (another
## building, colonies, ...), with what is missing (CyCity.wtpLockedUpgradeText).
## Colonies that finish at the same time wait in a queue and come one after the other. The window is as wide as its longest text
## (at most 3/8 of the screen) and as high as its list (at most 72% of the screen). The camera goes to the colony of the window.
##
## The window is drawn on the main interface (as the import / export window), not on a screen of its own: so our tooltips (with
## freezing, X) work for the units and buildings of the list; the redraw of the city screen waits while it is open there.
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

# rows of the list that the window handles itself (WIDGET_GENERAL, data1 = ROW_DATA_BASE + kind)
ROW_DATA_BASE = 7700
ROW_EXAMINE = 1
ROW_BUY = 2
ROW_EXIT = 3
ROW_HURRY = 4 # the hurry button of a row (data2 = index of the row)
HURRY_BUTTON_H = 26
ROW_FILTER = 5 # an icon of the filter bar (data2 = category)
# a greyed row: the next stage of a building of the colony that cannot be built yet (WIDGET_GENERAL, data1 = LOCKED_DATA_BASE + building class;
# the class is in data1, as data2 is -1 in the rows opened from the city screen); a click does nothing, the tooltip is our own
LOCKED_DATA_BASE = 7800
LOCKED_COLOR = u"<color=140,140,140>"
# the categories of the filter bar above the list: land units, ships, production buildings (their workers make goods), city buildings
# (town hall, doctor, judge, tavern, market, storage, defense ...)
FILTER_LAND = 0
FILTER_SEA = 1
FILTER_PRODUCTION = 2
FILTER_CITY = 3
FILTER_KEYS = ("TXT_KEY_WTP_PCHOOSER_FILTER_LAND", "TXT_KEY_WTP_PCHOOSER_FILTER_SEA", "TXT_KEY_WTP_PCHOOSER_FILTER_PRODUCTION", "TXT_KEY_WTP_PCHOOSER_FILTER_CITY")
FILTER_BAR_H = 40
FILTER_ICON = 32
CITY_MODE_TOP = 71 # place of the window opened from the city screen (as the import / export window)
CITY_MODE_BOTTOM = 230
QUEUE_ROW_H = 28 # a row of the order queue at the top (opened from the city screen)
# 1440p: room between the colony (the middle of its plot) and the left edge of the window when the camera goes to the colony: the
# banner stands right of the middle of the plot, so this is more than half of its width
CAMERA_BANNER_MARGIN = 260
# 720p: the same, closer to the banner (the banner is about half as wide there)
CAMERA_BANNER_MARGIN_720 = 110
# 1080p: in between
CAMERA_BANNER_MARGIN_1080 = 185
# frames the shift waits at most for the camera to stand still at the colony
CAMERA_SHIFT_MAX_FRAMES = 60
# ... and at least (the camera may begin its glide a few frames after the jump)
CAMERA_SHIFT_MIN_FRAMES = 4
# shifts per jump at most (one more each time the camera stood still with the colony still under the window) and pixels that are close enough
CAMERA_SHIFT_TRIES = 4
CAMERA_SHIFT_TOLERANCE = 10
# the light layer behind the row under the cursor (as in the import / export window)
ROW_HOVER_ART = "Art/Interface/Screens/TradeRoutes/WTPRowHover.dds"
# an (almost) invisible image over the whole window: the panels let the mouse through, so without it the map under the
# window (above the list) showed its tooltips
BLOCKER_ART = "Art/Interface/Screens/TradeRoutes/WTPBlocker.dds"

class CvProductionChooserScreen:
	"Production choice"

	def __init__(self):
		self.SCREEN_NAME = "ProductionChooserScreen"
		self.ROW_HEIGHT = 34 # height of a row of the list (the icons are 32)
		self.lPending = [] # (player, city ID, order, data, finish) of the colonies that wait
		self.aRows = [] # the rows of the list: (text, button, widget, data1, data2)
		self.aHurry = [] # the price of the hurry button of each row (-1: none)
		# the filter bar: the active categories in the order they were clicked (the list shows only their rows, in that order); it stays
		# for the next windows
		self.aFilter = []
		self.aFixedRows = []
		self.aBuildRows = [] # (row, category, hurry price)
		self.aFilterIcons = [] # (category, x, y) of the icons drawn
		self.iFilterHover = -1
		self.bRowTip = False
		self.dProductionSpecial = None
		self.tReopen = None # the window taken away by Alt+Tab (drawn again a few frames later)
		self.iReopenWait = 0
		# opened from the city screen (button left of the production automation): the order queue at the top, a click works as in the
		# city screen (plain: replaces the current project, Shift: at the end of the queue, Ctrl: in front), the window stays open
		self.bCityMode = False
		self.iRefreshWait = 0
		self.iReopenTries = 0
		self.iDrawnSlots = 0
		self.bWheel = False
		self.iPlayer = -1
		self.iCity = -1
		self.iOrder = -1
		self.iData = -1
		self.bFinish = False
		self.bClosePending = False
		self.bNextQueued = False
		self.bOpen = False
		self.iLookAgain = 0
		self.iExamineWait = 0 # frames the next colony waits for the city screen that "examine" opens (it waits as long as the city screen is up)
		self.iShiftCamera = 0
		self.iStillFrames = 0
		self.tLastLook = None
		self.iShiftTries = 0
		self.aWidgets = [] # the names of the widgets of the window (they are removed again when it closes)
		self.OX = 0
		self.OY = 0

	# the window is drawn on the main interface
	def getScreen(self):
		return CyGInterfaceScreen("MainInterface", CvScreenEnums.MAIN_INTERFACE)

	def isOpen(self):
		return self.bOpen

	# open, or more colonies wait for the window (also between two windows): no automatic jump to the next unit meanwhile
	def isBusy(self):
		return self.bOpen or len(self.lPending) > 0 or self.tReopen is not None

	# the place of the window on the screen (x, y, width, height): the tooltips dock beside it (CvMainInterface.getTipAvoidRect)
	def getScreenRect(self):
		return (self.OX, self.OY, self.W, self.H)

	def addWidget(self, szName):
		if szName not in self.aWidgets:
			self.aWidgets.append(szName)
		return szName

	# the widgets of the window are removed (closing it)
	def close(self):
		if not self.bOpen:
			return
		self.bOpen = False
		self.hideFilterTip()
		self.hideRowTip()
		self.aFilterIcons = []
		self.releaseWheel()
		screen = self.getScreen()
		for szName in self.aWidgets:
			screen.deleteWidget(szName)
		self.aWidgets = []
		self.iDrawnSlots = 0
		self.iHoverSlot = -1
		# (the message panel was not drawn again while the window lay over it: what came meanwhile is shown now)
		try:
			import CvScreensInterface
			CvScreensInterface.mainInterface.updateMessagePanel()
		except:
			pass
		# (the redraw of the interface waited while the window was open: the parts of the city screen are drawn now)
		for szBit in ("MiscButtons_DIRTY_BIT", "GameData_DIRTY_BIT", "ResourceTable_DIRTY_BIT", "Minimap_Section_DIRTY_BIT", "Help_DIRTY_BIT", "InfoPane_DIRTY_BIT", "SelectionButtons_DIRTY_BIT", "CityScreen_DIRTY_BIT"):
			try:
				CyInterface().setDirty(getattr(InterfaceDirtyBits, szBit), True)
			except:
				pass

	# the game window was activated again (Alt+Tab): the widgets of the main interface are gone, the window is drawn again
	# (a few frames later, as the import / export window: the interface is drawn again after the activation and would take it away)
	def windowActivated(self):
		if not self.bOpen and self.tReopen is None:
			return
		if self.bOpen:
			self.tReopen = (self.iPlayer, self.iCity, self.iOrder, self.iData, self.bFinish)
			self.close()
		self.iReopenWait = 4

	# the window taken away by the activation comes back (from update)
	def checkReopen(self):
		if self.tReopen is None:
			return False
		if self.iReopenWait > 0:
			self.iReopenWait -= 1
			return True
		if self.bCityMode and not CyInterface().isCityScreenUp():
			# (opened from the city screen: it comes back when the city screen is there again, not on the map; not waited for ever)
			self.iReopenTries += 1
			if self.iReopenTries > 240:
				self.tReopen = None
				self.iReopenTries = 0
				self.bCityMode = False
			return True
		self.iReopenTries = 0
		tState = self.tReopen
		self.tReopen = None
		if not self.showSafe(tState[0], tState[1], tState[2], tState[3], tState[4], True):
			self.queueNext()
		return True

	# called by the DLL instead of the popup: 1 = the window takes it (shown now or queued), 0 = the popup is used
	def request(self, iCity, iOrder, iData, bFinish):
		iPlayer = gc.getGame().getActivePlayer()
		if iPlayer < 0:
			return 0
		# (a window is open, or another popup / a diplomacy screen is up or waits: the colony waits, update shows it afterwards; the old
		# popup of the production was modal and came after them as well)
		if self.bOpen or len(self.lPending) > 0 or self.isOtherPopupPending():
			self.lPending.append((iPlayer, iCity, iOrder, iData, bFinish))
			return 1
		self.bCityMode = False
		if self.showSafe(iPlayer, iCity, iOrder, iData, bFinish):
			return 1
		return 0

	# the window opened from the city screen for its colony (a window that is open is replaced)
	def openFromCity(self):
		pCity = CyInterface().getHeadSelectedCity()
		if pCity is None or pCity.isNone():
			return False
		iPlayer = gc.getGame().getActivePlayer()
		if pCity.getOwner() != iPlayer:
			return False
		if self.bOpen:
			if not self.bCityMode:
				# (a window of the start of the turn waits again behind)
				self.lPending.insert(0, (self.iPlayer, self.iCity, self.iOrder, self.iData, self.bFinish))
			self.close()
		self.bCityMode = True
		if self.showSafe(iPlayer, pCity.getID(), -1, -1, False, True):
			return True
		self.bCityMode = False
		return False

	# another popup or a diplomacy screen is up or waits for the active player (events, questions of the AI at the start of the turn)
	def isOtherPopupPending(self):
		try:
			return CyGame().wtpIsOtherPopupPending()
		except:
			# (an older DLL)
			try:
				return CyGame().isDiplomacyUp()
			except:
				return False

	# show, but an error while drawing leaves no half window behind: its widgets are removed and the DLL shows the old popup instead
	# (the error still goes to PythonErr.log)
	def showSafe(self, iPlayer, iCity, iOrder, iData, bFinish, bRefresh = False):
		try:
			return self.show(iPlayer, iCity, iOrder, iData, bFinish, bRefresh)
		except:
			self.bOpen = True
			self.close()
			import traceback
			traceback.print_exc()
			return False

	# the next colony of the queue (after the window was closed)
	def showNext(self):
		if len(self.lPending) == 0:
			return
		# (the window of the colony before is still there: it is replaced)
		self.close()
		iActive = gc.getGame().getActivePlayer()
		while len(self.lPending) > 0:
			(iPlayer, iCity, iOrder, iData, bFinish) = self.lPending.pop(0)
			if iPlayer != iActive:
				continue
			self.bCityMode = False
			if self.showSafe(iPlayer, iCity, iOrder, iData, bFinish):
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

		# greyed: the next stage of a building of the colony that cannot be built yet, with what is missing (a DLL without the function: none)
		if hasattr(pCity, "wtpLockedUpgradeText"):
			for iClass in range(gc.getNumBuildingClassInfos()):
				eBuilding = kCiv.getCivilizationBuildings(iClass)
				if eBuilding < 0:
					continue
				szMissing = pCity.wtpLockedUpgradeText(eBuilding)
				if len(szMissing) == 0:
					continue
				szText = localText.getText("TXT_KEY_WTP_PCHOOSER_LOCKED", (gc.getBuildingInfo(eBuilding).getDescription(), szMissing))
				lRows.append((LOCKED_COLOR + szText + u"</color>", gc.getBuildingInfo(eBuilding).getButton(), WidgetTypes.WIDGET_GENERAL, LOCKED_DATA_BASE + iClass, iCity))

		for i in range(gc.getNumFatherPointInfos()):
			if pCity.canConvince(i, False, False):
				kPoint = gc.getFatherPointInfo(i)
				lRows.append((kPoint.getDescription(), kPoint.getButton(), WidgetTypes.WIDGET_CONVINCE, i, iCity))
		return lRows

	# a value with its icon: green positive, red negative, yellow zero
	def getValueText(self, iValue, iShown, iChar):
		szColour = u"255,255,0"
		if iValue > 0:
			szColour = u"0,255,0"
		elif iValue < 0:
			szColour = u"255,0,0"
		return u"   <color=%s>%d</color>%c" % (szColour, iShown, iChar)

	# the line next to the name: health, happiness and law (happiness and law as the balance with unhappiness and crime, with the icon
	# of the side that wins), then production, bells, crosses, education and culture per turn, as in the title bar of the city screen
	# (the values the city has stored)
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
		szText = self.getValueText(iHealth, iHealth, gc.getYieldInfo(YieldTypes.YIELD_HEALTH).getChar())
		szText += self.getValueText(iHappy, abs(iHappy), gc.getYieldInfo(eHappyIcon).getChar())
		szText += self.getValueText(iLaw, abs(iLaw), gc.getYieldInfo(eLawIcon).getChar())
		szText += u"  "
		iHammers = pCity.getCurrentProductionDifference(True)
		szText += self.getValueText(iHammers, iHammers, gc.getYieldInfo(YieldTypes.YIELD_HAMMERS).getChar())
		netYields = list(pCity.calculateNetYieldList())
		for eYield in (YieldTypes.YIELD_BELLS, YieldTypes.YIELD_CROSSES, YieldTypes.YIELD_EDUCATION):
			iValue = netYields[int(eYield)]
			szText += self.getValueText(iValue, iValue, gc.getYieldInfo(eYield).getChar())
		iCulture = pCity.getCultureRate()
		szText += self.getValueText(iCulture, iCulture, gc.getYieldInfo(YieldTypes.YIELD_CULTURE).getChar())
		return szText

	# used / available places: green up to half full, yellow above it, red when full (as the icons of the city screen)
	def getSpaceText(self, iUsed, iMax, iChar):
		szColour = u"255,255,0"
		if iUsed <= iMax / 2:
			szColour = u"0,255,0"
		elif iUsed >= iMax:
			szColour = u"255,0,0"
		return u"<color=%s>%d/%d</color>%c   " % (szColour, iUsed, iMax, iChar)

	# the storage of the colony as in the title bar of the city screen: "(stock+net per turn/maximum)" with the trade goods icon; red when
	# the next turn change goes beyond the maximum, yellow when the turn after it does, green otherwise (goods that are no cargo or are
	# ignored for the storage capacity do not count)
	def getStorageText(self, pCity):
		# (the net yields of all goods in one call: calculateNetYield works out all yields of the colony for every single good)
		netYields = list(pCity.calculateNetYieldList())
		iNet = 0
		for iYield in range(YieldTypes.NUM_YIELD_TYPES):
			kYield = gc.getYieldInfo(iYield)
			if kYield.isCargo() and not kYield.isIgnoredForStorageCapacity():
				iNet += netYields[iYield]
		iMax = pCity.getMaxYieldCapacity()
		iTotal = pCity.getTotalYieldStored()
		szColour = u"0,255,0"
		if iTotal + iNet > iMax:
			szColour = u"255,0,0"
		elif iTotal + 2 * iNet > iMax:
			szColour = u"255,255,0"
		szNet = u""
		if iNet > 0:
			szNet = u"+%d" % iNet
		elif iNet < 0:
			szNet = u"%d" % iNet
		return u"<color=%s>%d%s/%d</color>%c   " % (szColour, iTotal, szNet, iMax, gc.getYieldInfo(YieldTypes.YIELD_TRADE_GOODS).getChar())

	# the second line: the storage, harbour places, barracks places (when the city screen shows them), the defense bonus (with the rest
	# of the defense after a bombardment)
	def getMilitaryText(self, pCity):
		szText = self.getStorageText(pCity)
		if pCity.bShouldShowCityHarbourSystem():
			iMax = pCity.getCityHarbourSpace()
			iUsed = pCity.getCityHarbourSpaceUsed()
			iChar = CyGame().getSymbolID(FontSymbols.ANCHOR_CHAR)
			if iUsed >= iMax:
				iChar = CyGame().getSymbolID(FontSymbols.NO_ANCHOR_CHAR)
			szText += self.getSpaceText(iUsed, iMax, iChar)
		if pCity.bShouldShowCityBarracksSystem():
			iMax = pCity.getCityBarracksSpace()
			iUsed = pCity.getCityBarracksSpaceUsed()
			iChar = CyGame().getSymbolID(FontSymbols.BARRACKS_CHAR)
			if iUsed >= iMax:
				iChar = CyGame().getSymbolID(FontSymbols.NO_BARRACKS_CHAR)
			szText += self.getSpaceText(iUsed, iMax, iChar)
		iDefense = pCity.getDefenseModifier()
		szDefense = u"<color=0,255,0>+%d%%</color>%c" % (iDefense, CyGame().getSymbolID(FontSymbols.DEFENSE_CHAR))
		if iDefense <= 0:
			szDefense = u"<color=255,255,0>+%d%%</color>%c" % (iDefense, CyGame().getSymbolID(FontSymbols.DEFENSE_CHAR))
		if pCity.getDefenseDamage() > 0:
			szDefense += u" (%d%%)" % (((gc.getMAX_CITY_DEFENSE_DAMAGE() - pCity.getDefenseDamage()) * 100) / gc.getMAX_CITY_DEFENSE_DAMAGE())
		szText += szDefense
		return szText

	# 1440p, 1080p and 720p: the camera moves so far that the colony and its banner stand left of the window (lookAtCityOffset puts the colony only a bit
	# left of the middle of the screen, under the window). The place of the colony on the screen and the pixels per world unit come from the
	# engine (worldPointToScreenPoint), the camera is moved by its look-at point. 1080p and 720p keep less room to the banner. Other resolutions as before.
	# the look-at point of the camera (GetLookAt fills a point that is handed over)
	def getCameraLookAt(self):
		kLook = NiPoint3(0.0, 0.0, 0.0)
		CyCamera().GetLookAt(kLook)
		return kLook

	def startCameraShift(self):
		self.iShiftTries = 1
		self.iShiftCamera = CAMERA_SHIFT_MAX_FRAMES
		self.iStillFrames = 0
		self.tLastLook = None

	def shiftCameraLeftOfWindow(self):
		try:
			if not self.bOpen or self.bCityMode:
				return False
			# (1440p, 1080p and 720p; the other resolutions keep the plain jump of lookAtCityOffset)
			iScreenH = self.getScreen().getYResolution()
			iMargin = -1
			if iScreenH >= 1400 and iScreenH < 1600:
				iMargin = CAMERA_BANNER_MARGIN
			elif iScreenH >= 700 and iScreenH < 800:
				iMargin = CAMERA_BANNER_MARGIN_720
			elif iScreenH >= 1000 and iScreenH < 1200:
				iMargin = CAMERA_BANNER_MARGIN_1080
			if iMargin < 0:
				return False
			pCity = gc.getPlayer(self.iPlayer).getCity(self.iCity)
			if pCity.isNone():
				return False
			kPoint = pCity.plot().getPoint()
			kScreen = CyEngine().worldPointToScreenPoint(kPoint)
			kRight = CyEngine().worldPointToScreenPoint(NiPoint3(kPoint.x + 100.0, kPoint.y, kPoint.z))
			fPixelsPerUnit = (kRight.x - kScreen.x) / 100.0
			if fPixelsPerUnit <= 0.01:
				return False
			# (the banner of the colony is about as wide as twice this margin, centred on the colony)
			iTargetX = self.OX - iMargin
			# (close enough: no move, the shift is done)
			if kScreen.x <= iTargetX + CAMERA_SHIFT_TOLERANCE:
				return False
			kLook = self.getCameraLookAt()
			CyCamera().JustLookAt(NiPoint3(kLook.x + (kScreen.x - iTargetX) / fPixelsPerUnit, kLook.y, kLook.z))
			return True
		except:
			pass
		return False

	# bRefresh: the same colony drawn again (a filter was switched): no camera jump, the top edge stays where it was
	def show(self, iPlayer, iCity, iOrder, iData, bFinish, bRefresh = False):
		pPlayer = gc.getPlayer(iPlayer)
		pCity = pPlayer.getCity(iCity)
		if pCity.isNone() or pCity.isProductionAutomated():
			return False
		lBuildRows = self.getBuildRows(pCity, iOrder, iData, bFinish)
		if self.bCityMode:
			# (data2 = -1: the DLL gives the order to the city of the city screen with the keys held: plain replaces the current project,
			# Shift puts it at the end of the queue, Ctrl in front; CvDLLWidgetData::doTrain / doConstruct)
			lCityRows = []
			for (szText, szButton, eWidget, iData1, iData2) in lBuildRows:
				lCityRows.append((szText, szButton, eWidget, iData1, -1))
			lBuildRows = lCityRows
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
		if not bRefresh and not self.bCityMode:
			CyInterface().lookAtCityOffset(iCity)
			# (once more a few frames later: a popup / diplomacy screen just closed or a unit that just moved can still take the camera away)
			self.iLookAgain = 6
			# (the colony to the left of the window once the camera stands still at it: shiftCameraLeftOfWindow)
			self.startCameraShift()
		# no automatic jump to the next unit while the window is open (at once, not only from the next frame on: CvMainInterface.update
		# keeps it so until the window is closed)
		try:
			CyGame().setMapClickMode(True)
		except:
			pass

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
		if self.bCityMode:
			szName = pCity.getName()
			szRest = localText.getText("TXT_KEY_WTP_PCHOOSER_CITY_HEADER", ())
		szTitle = u"<font=4b>" + szName + u"</font><font=3>" + self.getStatsText(pCity) + u"</font>"
		szMilitary = u"<font=3>" + self.getMilitaryText(pCity) + u"</font>"

		# the width: as wide as the longest text at the top (title or the text of the popup) or of the list, not wider than half the screen
		iMargin = 16
		iIconW = 40 # icon of a row and the scroll bar of the list
		iTextW = max(CyInterface().determineWidth(szTitle), CyInterface().determineWidth(szMilitary))
		for szLine in szRest.split(u"\n"):
			iTextW = max(iTextW, CyInterface().determineWidth(u"<font=3>" + szLine + u"</font>"))
		# (the hurry button of a row stands at its right end, in the room the window has anyway: it does not make it wider)
		for (szText, szButton, eWidget, iData1, iData2) in lBuildRows:
			iTextW = max(iTextW, CyInterface().determineWidth(u"<font=3>" + szText + u"</font>") + iIconW)
		self.W = min(iScreenW * 3 / 8, max(320, iTextW + 2 * iMargin + 8))

		# the height: as much as the list needs, not more than 72% of the screen
		iRowH = self.ROW_HEIGHT
		iTitleH = 70
		iRestH = 0
		if len(szRest) > 0:
			iRestH = (szRest.count(u"\n") + 1) * 24 + 10
		iFooterH = 44
		# the order queue (opened from the city screen): at the top, before the list, in every filter
		lQueue = []
		if self.bCityMode:
			lQueue = self.getQueueRows(pCity)
		iQueueH = 0
		if self.bCityMode:
			iQueueH = 30 + max(1, len(lQueue)) * QUEUE_ROW_H + 10
		for (szText, szButton) in lQueue:
			iTextW = max(iTextW, CyInterface().determineWidth(u"<font=3>" + szText + u"</font>") + iIconW)
		self.W = min(iScreenW * 3 / 8, max(320, iTextW + 2 * iMargin + 8))
		# (as many rows as the active filter shows: the window shrinks with it)
		iRows = self.countFilteredRows(pCity, lBuildRows) + 2
		self.H = min(iScreenH * 72 / 100, iTitleH + iRestH + iQueueH + FILTER_BAR_H + iRows * iRowH + 12 + iFooterH)
		# (the height of the whole list of this colony, without the filter: the top of the window stays where the unfiltered window
		# would begin, so a filter that keeps only a few rows does not put the window far down in the next colony)
		iFullH = min(iScreenH * 72 / 100, iTitleH + iRestH + iQueueH + FILTER_BAR_H + (len(lBuildRows) + 2) * iRowH + 12 + iFooterH)

		# (the place on the screen: all widgets get it added, the main interface has absolute coordinates)
		iOldY = self.OY
		self.OX = (iScreenW - self.W) / 2
		self.OY = (iScreenH - iFullH) / 2
		if bRefresh:
			self.OY = max(0, min(iOldY, iScreenH - self.H))
		if self.bCityMode:
			# (in the city screen as the import / export window: at the right edge, just below the top bar, ending above the three rows of
			# the goods bar; the list scrolls when it does not fit)
			self.H = min(self.H, iScreenH - CITY_MODE_TOP - CITY_MODE_BOTTOM)
			self.OX = iScreenW - self.W
			self.OY = CITY_MODE_TOP
		OX = self.OX
		OY = self.OY
		self.bOpen = True
		self.aWidgets = []
		# the background of our tooltips, darker (five layers of the semi-transparent HUD help panel; the tooltips have three, see
		# CvMainInterface.drawTipWindow): the list stays readable over the city screen and the map
		for i in range(5):
			screen.addPanel(self.addWidget("ProductionChooserBack%d" % i), u"", u"", True, False, OX, OY, self.W, self.H, PanelStyles.PANEL_STYLE_HUD_HELP, WidgetTypes.WIDGET_GENERAL, -1, -1)
		screen.setImageButton(self.addWidget("ProductionChooserBlocker"), BLOCKER_ART, OX, OY, self.W, self.H, WidgetTypes.WIDGET_GENERAL, -1, -1)

		screen.setText(self.addWidget("ProductionChooserTitle"), "Background", szTitle, CvUtil.FONT_LEFT_JUSTIFY, OX + iMargin, OY + 6, 0, FontTypes.TITLE_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)
		# (the storage and the military values in a line of their own: storage, harbour, barracks, defense)
		screen.setText(self.addWidget("ProductionChooserMilitary"), "Background", szMilitary, CvUtil.FONT_LEFT_JUSTIFY, OX + iMargin, OY + 38, 0, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)

		iY = iTitleH
		if iRestH > 0:
			screen.addMultilineText(self.addWidget("ProductionChooserText"), u"<font=3>" + szRest + u"</font>", OX + iMargin, OY + iY, self.W - 2 * iMargin, iRestH, WidgetTypes.WIDGET_GENERAL, -1, -1, CvUtil.FONT_LEFT_JUSTIFY)
			iY += iRestH

		# (the line "Cannot build: ..." of the popup is left out: it named the projects of the order queue that lack goods, which was confusing
		# here; the greyed rows show what cannot be built yet)
		iListBottom = self.H - iFooterH

		# (not WIDGET_CLOSE_SCREEN: on the main interface that one deselects the cities)
		screen.setText(self.addWidget("ProductionChooserExit"), "Background", u"<font=3>" + localText.getText("TXT_KEY_PEDIA_SCREEN_EXIT", ()).upper() + u"</font>", CvUtil.FONT_RIGHT_JUSTIFY, OX + self.W - iMargin, OY + self.H - iFooterH + 12, 0, FontTypes.TITLE_FONT, WidgetTypes.WIDGET_GENERAL, ROW_DATA_BASE + ROW_EXIT, -1)

		# the list: own rows (icon and text) with the light layer behind the row under the cursor, as in the import / export window
		# (ROW_HOVER_ART); the mouse wheel scrolls it while the cursor is in the window. The rows of the popup in its order.
		self.LIST_X = iMargin
		if iQueueH > 0:
			self.drawQueue(lQueue, OX + iMargin, OY + iY, self.W - 2 * iMargin, iQueueH)
			iY += iQueueH
		# the filter bar above the list (above "examine the colony")
		self.FILTER_Y = iY
		iY += FILTER_BAR_H
		self.LIST_Y = iY
		self.LIST_W = self.W - 2 * iMargin
		self.iVisible = max(1, (iListBottom - iY) / self.ROW_HEIGHT)
		self.iFirst = 0
		self.iHoverSlot = -1
		self.iDrawnSlots = 0
		self.aFixedRows = []
		self.aRows = self.aFixedRows
		if not self.bCityMode and CvGameInterface.showExamineCityButton((pCity,)):
			szArt = ArtFileMgr.getInterfaceArtInfo("INTERFACE_BUTTONS_CITYSELECTION").getPath()
			self.aRows.append((localText.getText("TXT_KEY_POPUP_EXAMINE_CITY", ()), szArt, WidgetTypes.WIDGET_GENERAL, ROW_DATA_BASE + ROW_EXAMINE, -1))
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
					self.aRows.append((localText.getText("TXT_KEY_POPUP_BUY_MISSING_YIELDS", (iPrice,)), szArt, WidgetTypes.WIDGET_GENERAL, ROW_DATA_BASE + ROW_BUY, -1))
		# the rows to build with their category and the price of their hurry button (all buttons as wide as the widest one: the column
		# looks tidy)
		self.iHurryW = 0
		self.aBuildRows = []
		for tRow in lBuildRows:
			(szText, szButton, eWidget, iData1, iData2) = tRow
			iPrice = self.getHurryPrice(pCity, eWidget, iData1)
			if iPrice >= 0:
				self.iHurryW = max(self.iHurryW, self.getHurryButtonWidth(iPrice))
			self.aBuildRows.append((tRow, self.getRowCategory(pCity, eWidget, iData1), iPrice))
		# (a category without rows in this colony is not active here)
		self.drawFilterBar()
		self.applyFilter()
		self.bWheel = False
		return True

	# the category of a row of the list (-1: none, e.g. the points of the congress)
	def getRowCategory(self, pCity, eWidget, iData1):
		(eUnit, eBuilding) = self.getRowProject(pCity, eWidget, iData1)
		if eUnit >= 0:
			if gc.getUnitInfo(eUnit).getDomainType() == DomainTypes.DOMAIN_SEA:
				return FILTER_SEA
			return FILTER_LAND
		if eBuilding >= 0:
			if self.isProductionBuilding(eBuilding):
				return FILTER_PRODUCTION
			return FILTER_CITY
		return -1

	# a production building: the professions that work in it make goods that can be carried (the town hall makes bells, the doctor
	# health: city buildings)
	def isProductionBuilding(self, eBuilding):
		if self.dProductionSpecial is None:
			self.dProductionSpecial = {}
			for iProf in range(gc.getNumProfessionInfos()):
				kProf = gc.getProfessionInfo(iProf)
				iSpecial = kProf.getSpecialBuilding()
				if iSpecial < 0:
					continue
				for i in range(kProf.getNumYieldsProduced()):
					iYield = kProf.getYieldsProduced(i)
					if iYield >= 0 and gc.getYieldInfo(iYield).isCargo():
						self.dProductionSpecial[iSpecial] = True
		return self.dProductionSpecial.has_key(gc.getBuildingInfo(eBuilding).getSpecialBuildingType())

	# the order queue of the colony: [(text, button)], the current project first (yellow) with its turns
	def getQueueRows(self, pCity):
		pPlayer = gc.getPlayer(pCity.getOwner())
		lRows = []
		for i in range(pCity.getOrderQueueLength()):
			kOrder = pCity.getOrderFromQueue(i)
			if kOrder is None:
				continue
			eType = kOrder.eOrderType
			iData1 = kOrder.iData1
			szText = None
			szButton = None
			if eType == OrderTypes.ORDER_TRAIN:
				szText = u"%s (%d)" % (gc.getUnitInfo(iData1).getDescription(), pCity.getUnitProductionTurnsLeft(iData1, i))
				szButton = pPlayer.getUnitButton(iData1)
			elif eType == OrderTypes.ORDER_CONSTRUCT:
				szText = u"%s (%d)" % (gc.getBuildingInfo(iData1).getDescription(), pCity.getBuildingProductionTurnsLeft(iData1, i))
				szButton = gc.getBuildingInfo(iData1).getButton()
			elif eType == OrderTypes.ORDER_CONVINCE:
				szText = gc.getFatherPointInfo(iData1).getDescription()
				szButton = gc.getFatherPointInfo(iData1).getButton()
			if szText is None:
				continue
			if len(lRows) == 0:
				szText = localText.changeTextColor(szText, ColorTypes.COLOR_YELLOW)
			else:
				szText = u"%d. %s" % (len(lRows) + 1, szText)
			lRows.append((szText, szButton))
		return lRows

	# the order queue at the top: on a light band of its own (clearly apart from the list), a heading and one row per project
	def drawQueue(self, lQueue, iX, iY, iW, iH):
		screen = self.getScreen()
		screen.addDDSGFC(self.addWidget("PCQueueBand"), ROW_HOVER_ART, iX, iY, iW, iH - 6, WidgetTypes.WIDGET_GENERAL, -1, -1)
		screen.setText(self.addWidget("PCQueueHead"), "Background", u"<font=3b>" + localText.getText("TXT_KEY_WTP_PCHOOSER_QUEUE", ()) + u"</font>", CvUtil.FONT_LEFT_JUSTIFY, iX + 6, iY + 4, 0, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)
		iRowY = iY + 30
		if len(lQueue) == 0:
			screen.setText(self.addWidget("PCQueueT0"), "Background", u"<font=3>" + localText.getText("TXT_KEY_WTP_PCHOOSER_QUEUE_EMPTY", ()) + u"</font>", CvUtil.FONT_LEFT_JUSTIFY, iX + 10, iRowY + 2, 0, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)
			return
		i = 0
		for (szText, szButton) in lQueue:
			screen.addDDSGFC(self.addWidget("PCQueueI%d" % i), szButton, iX + 8, iRowY + (QUEUE_ROW_H - 24) / 2, 24, 24, WidgetTypes.WIDGET_GENERAL, -1, -1)
			screen.setText(self.addWidget("PCQueueT%d" % i), "Background", u"<font=3>" + szText + u"</font>", CvUtil.FONT_LEFT_JUSTIFY, iX + 40, iRowY + (QUEUE_ROW_H - 22) / 2, 0, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)
			iRowY += QUEUE_ROW_H
			i += 1

	# the rows of the list: the fixed rows (examine, buy) and the rows to build; with active categories only theirs, in the order the
	# categories were clicked (within a category in the order of the popup)
	def applyFilter(self):
		aActive = []
		for iCat in self.aFilter:
			for (tRow, iRowCat, iPrice) in self.aBuildRows:
				if iRowCat == iCat:
					aActive.append(iCat)
					break
		self.aRows = list(self.aFixedRows)
		self.aHurry = [-1] * len(self.aFixedRows)
		if len(aActive) == 0:
			for (tRow, iRowCat, iPrice) in self.aBuildRows:
				self.aRows.append(tRow)
				self.aHurry.append(iPrice)
		else:
			for iCat in aActive:
				for (tRow, iRowCat, iPrice) in self.aBuildRows:
					if iRowCat == iCat:
						self.aRows.append(tRow)
						self.aHurry.append(iPrice)
		self.iFirst = 0
		self.drawRows()

	# the filter bar: one icon per category the colony has rows of (the picture of its first row), an active one on the light frame of
	# a highlighted button with its place in the order
	def drawFilterBar(self):
		screen = self.getScreen()
		for (iCat, iX, iY) in self.aFilterIcons:
			for szPart in ("H", "G", "I", "F", "N"):
				screen.deleteWidget("PCFilt%s%d" % (szPart, iCat))
		self.aFilterIcons = []
		szHighlight = ArtFileMgr.getInterfaceArtInfo("INTERFACE_HIGHLIGHTED_BUTTON").getPath()
		szFrame = ArtFileMgr.getInterfaceArtInfo("BUTTON_HILITE_SQUARE").getPath()
		iX = self.OX + self.LIST_X + 2
		iY = self.OY + self.FILTER_Y + (FILTER_BAR_H - FILTER_ICON) / 2
		for iCat in (FILTER_LAND, FILTER_SEA, FILTER_PRODUCTION, FILTER_CITY):
			szButton = None
			for (tRow, iRowCat, iPrice) in self.aBuildRows:
				if iRowCat == iCat:
					szButton = tRow[1]
					break
			if szButton is None:
				continue
			if iCat in self.aFilter:
				# (twice, the glow is stronger)
				iPad = 6
				for szPart in ("H", "G"):
					screen.setImageButton(self.addWidget("PCFilt%s%d" % (szPart, iCat)), szHighlight, iX - iPad, iY - iPad, FILTER_ICON + 2 * iPad, FILTER_ICON + 2 * iPad, WidgetTypes.WIDGET_GENERAL, ROW_DATA_BASE + ROW_FILTER, iCat)
			screen.setImageButton(self.addWidget("PCFiltI%d" % iCat), szButton, iX, iY, FILTER_ICON, FILTER_ICON, WidgetTypes.WIDGET_GENERAL, ROW_DATA_BASE + ROW_FILTER, iCat)
			if iCat in self.aFilter:
				# (and the yellow frame of a selected button over the icon)
				screen.setImageButton(self.addWidget("PCFiltF%d" % iCat), szFrame, iX - 2, iY - 2, FILTER_ICON + 4, FILTER_ICON + 4, WidgetTypes.WIDGET_GENERAL, ROW_DATA_BASE + ROW_FILTER, iCat)
			if iCat in self.aFilter and len(self.aFilter) > 1:
				# (the place in the order of the list)
				szNumber = localText.changeTextColor(u"%d" % (self.aFilter.index(iCat) + 1), ColorTypes.COLOR_YELLOW)
				screen.setText(self.addWidget("PCFiltN%d" % iCat), "Background", u"<font=2>" + szNumber + u"</font>", CvUtil.FONT_RIGHT_JUSTIFY, iX + FILTER_ICON + 2, iY + FILTER_ICON - 14, 0, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, ROW_DATA_BASE + ROW_FILTER, iCat)
			self.aFilterIcons.append((iCat, iX, iY))
			iX += FILTER_ICON + 16

	# a click on an icon of the filter bar: the category on / off (a further one is added behind the ones before); the window is drawn
	# again, as high as the rows shown
	def toggleFilter(self, iCat):
		if iCat in self.aFilter:
			self.aFilter.remove(iCat)
		else:
			self.aFilter.append(iCat)
		self.redrawForFilter()

	# a right click on an icon of the filter bar: all categories off (the whole list again)
	def clearFilter(self):
		if len(self.aFilter) == 0:
			return
		self.aFilter = []
		self.redrawForFilter()

	def redrawForFilter(self):
		self.hideFilterTip()
		tState = (self.iPlayer, self.iCity, self.iOrder, self.iData, self.bFinish)
		self.close()
		try:
			if self.show(tState[0], tState[1], tState[2], tState[3], tState[4], True):
				return
		except:
			import traceback
			traceback.print_exc()
		self.bOpen = True
		self.close()
		self.queueNext()

	# the number of rows to build the active filter shows (all without a filter)
	def countFilteredRows(self, pCity, lBuildRows):
		aCats = []
		for (szText, szButton, eWidget, iData1, iData2) in lBuildRows:
			aCats.append(self.getRowCategory(pCity, eWidget, iData1))
		bAny = False
		for iCat in self.aFilter:
			if iCat in aCats:
				bAny = True
				break
		if not bAny:
			return len(lBuildRows)
		iCount = 0
		for iCat in aCats:
			if iCat in self.aFilter:
				iCount += 1
		return iCount

	# the name of the category under the cursor as our tooltip
	def updateFilterHover(self):
		iCursorX = CyGame().getCursorClientX()
		iCursorY = CyGame().getCursorClientY()
		iHover = -1
		for (iCat, iX, iY) in self.aFilterIcons:
			if iCursorX >= iX and iCursorX < iX + FILTER_ICON and iCursorY >= iY and iCursorY < iY + FILTER_ICON:
				iHover = iCat
				break
		if iHover == self.iFilterHover:
			return
		self.hideFilterTip()
		self.iFilterHover = iHover
		if iHover >= 0:
			try:
				import CvScreensInterface
				szText = localText.getText(FILTER_KEYS[iHover], ()) + u"\n" + localText.getText("TXT_KEY_WTP_PCHOOSER_FILTER_HELP", ())
				CvScreensInterface.mainInterface.showProductionChooserTip(szText)
			except:
				pass

	def hideFilterTip(self):
		if self.iFilterHover >= 0:
			self.iFilterHover = -1
			try:
				import CvScreensInterface
				CvScreensInterface.mainInterface.hideCursorTooltip(self.getScreen())
			except:
				pass

	# the visible rows (from iFirst on): for each slot the light layer first (hidden), then the icon and the text, all with the widget of
	# the row (a click anywhere on the row gives its order, the tooltip of the unit / building appears); drawn again when the list scrolls
	# the price of the gold hurry of a project of the list (as the dollar button of the city screen, as if the project were the current one);
	# -1: no button (cannot be hurried, nothing missing, or not a unit / building)
	def getHurryPrice(self, pCity, eWidget, iData1):
		# (a DLL without wtpHurryGoldFor: no buttons; a greyed row cannot be built)
		if not hasattr(pCity, "wtpHurryGoldFor") or self.isLockedRow(eWidget, iData1):
			return -1
		(eUnit, eBuilding) = self.getRowProject(pCity, eWidget, iData1)
		if eUnit < 0 and eBuilding < 0:
			return -1
		return pCity.wtpHurryGoldFor(eUnit, eBuilding)

	# the unit / building of a row: data1 of WIDGET_TRAIN / WIDGET_CONSTRUCT is the unit CLASS / building CLASS (as the DLL reads it in
	# CvDLLWidgetData::doTrain / doConstruct), the unit / building comes from the civilization
	def getRowProject(self, pCity, eWidget, iData1):
		if iData1 < 0:
			return (-1, -1)
		kCiv = gc.getCivilizationInfo(pCity.getCivilizationType())
		if eWidget == WidgetTypes.WIDGET_TRAIN:
			return (kCiv.getCivilizationUnits(iData1), -1)
		if eWidget == WidgetTypes.WIDGET_CONSTRUCT:
			return (-1, kCiv.getCivilizationBuildings(iData1))
		if self.isLockedRow(eWidget, iData1):
			return (-1, kCiv.getCivilizationBuildings(iData1 - LOCKED_DATA_BASE))
		return (-1, -1)

	# a greyed row (the next stage of a building that cannot be built yet)
	def isLockedRow(self, eWidget, iData1):
		return eWidget == WidgetTypes.WIDGET_GENERAL and iData1 >= LOCKED_DATA_BASE and iData1 < LOCKED_DATA_BASE + gc.getNumBuildingClassInfos()

	def getHurryButtonText(self, iPrice):
		szText = u"%d%c" % (iPrice, CyGame().getSymbolID(FontSymbols.GOLD_CHAR))
		if gc.getPlayer(self.iPlayer).getGold() < iPrice:
			# (too expensive: red, the button does nothing)
			szText = localText.changeTextColor(szText, ColorTypes.COLOR_RED)
		return u"<font=3>" + szText + u"</font>"

	def getHurryButtonWidth(self, iPrice):
		return CyInterface().determineWidth(u"<font=3>%d%c</font>" % (iPrice, CyGame().getSymbolID(FontSymbols.GOLD_CHAR))) + 24

	def drawRows(self):
		screen = self.getScreen()
		for iSlot in range(self.iDrawnSlots):
			for szPart in ("L", "I", "T", "H"):
				screen.deleteWidget("PCRow%s%d" % (szPart, iSlot))
				# (the widgets of the row are kept in aWidgets anyway: removed on close)
		screen.deleteWidget("PCRowPos")
		self.iDrawnSlots = 0
		self.iHoverSlot = -1
		for iSlot in range(self.iVisible):
			iIndex = self.iFirst + iSlot
			if iIndex >= len(self.aRows):
				break
			(szText, szButton, eWidget, iData1, iData2) = self.aRows[iIndex]
			iX = self.OX + self.LIST_X
			iY = self.OY + self.LIST_Y + iSlot * self.ROW_HEIGHT
			szLayer = self.addWidget("PCRowL%d" % iSlot)
			screen.setImageButton(szLayer, ROW_HOVER_ART, iX, iY, self.LIST_W, self.ROW_HEIGHT, eWidget, iData1, iData2)
			screen.hide(szLayer)
			screen.setImageButton(self.addWidget("PCRowI%d" % iSlot), szButton, iX + 2, iY + (self.ROW_HEIGHT - 32) / 2, 32, 32, eWidget, iData1, iData2)
			if self.isLockedRow(eWidget, iData1):
				# (greyed as a button that cannot be clicked)
				screen.enable("PCRowI%d" % iSlot, False)
			screen.setText(self.addWidget("PCRowT%d" % iSlot), "Background", u"<font=3>" + szText + u"</font>", CvUtil.FONT_LEFT_JUSTIFY, iX + 40, iY + (self.ROW_HEIGHT - 22) / 2, 0, FontTypes.GAME_FONT, eWidget, iData1, iData2)
			# the hurry button: the project goes to the front of the queue and is hurried with gold at once (as the dollar button of the city screen)
			iPrice = self.aHurry[iIndex]
			if iPrice >= 0:
				iButtonW = self.iHurryW
				iHurryData = iIndex
				if gc.getPlayer(self.iPlayer).getGold() < iPrice:
					iHurryData = -1
				screen.setButtonGFC(self.addWidget("PCRowH%d" % iSlot), self.getHurryButtonText(iPrice), "", iX + self.LIST_W - iButtonW - 4, iY + (self.ROW_HEIGHT - HURRY_BUTTON_H) / 2, iButtonW, HURRY_BUTTON_H, WidgetTypes.WIDGET_GENERAL, ROW_DATA_BASE + ROW_HURRY, iHurryData, ButtonStyles.BUTTON_STYLE_STANDARD)
			self.iDrawnSlots += 1
		# (where in the list: only when it does not fit)
		if len(self.aRows) > self.iVisible:
			iLast = min(len(self.aRows), self.iFirst + self.iVisible)
			szPos = u"<font=2>%d-%d / %d</font>" % (self.iFirst + 1, iLast, len(self.aRows))
			screen.setText(self.addWidget("PCRowPos"), "Background", szPos, CvUtil.FONT_LEFT_JUSTIFY, self.OX + self.LIST_X, self.OY + self.H - 32, 0, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)

	def scrollRows(self, iDelta):
		iMaxFirst = max(0, len(self.aRows) - self.iVisible)
		iNew = max(0, min(iMaxFirst, self.iFirst + iDelta))
		if iNew != self.iFirst:
			self.iFirst = iNew
			self.drawRows()

	def isCursorInside(self):
		iX = CyGame().getCursorClientX() - self.OX
		iY = CyGame().getCursorClientY() - self.OY
		return iX >= 0 and iX < self.W and iY >= 0 and iY < self.H

	# the light layer behind the row under the cursor (every frame)
	def updateRowHover(self):
		iSlot = -1
		iX = CyGame().getCursorClientX() - self.OX - self.LIST_X
		iY = CyGame().getCursorClientY() - self.OY - self.LIST_Y
		if iX >= 0 and iX < self.LIST_W and iY >= 0:
			iRow = iY / self.ROW_HEIGHT
			if iRow < self.iDrawnSlots:
				iSlot = iRow
		if iSlot == self.iHoverSlot:
			return
		screen = self.getScreen()
		if self.iHoverSlot >= 0 and self.iHoverSlot < self.iDrawnSlots:
			screen.hide("PCRowL%d" % self.iHoverSlot)
		self.iHoverSlot = iSlot
		if iSlot >= 0:
			screen.show("PCRowL%d" % iSlot)
		# the rows of the window itself (examine, buy) have no help of the game: our own text (otherwise the help of the row before stayed)
		self.hideRowTip()
		if iSlot >= 0:
			iIndex = self.iFirst + iSlot
			if iIndex < len(self.aRows):
				(szText, szButton, eWidget, iData1, iData2) = self.aRows[iIndex]
				szKey = None
				if eWidget == WidgetTypes.WIDGET_GENERAL and iData1 == ROW_DATA_BASE + ROW_EXAMINE:
					szKey = "TXT_KEY_WTP_PCHOOSER_EXAMINE_HELP"
				elif eWidget == WidgetTypes.WIDGET_GENERAL and iData1 == ROW_DATA_BASE + ROW_BUY:
					szKey = "TXT_KEY_WTP_PCHOOSER_BUY_HELP"
				szTip = None
				if szKey is not None:
					szTip = localText.getText(szKey, ())
				elif self.isLockedRow(eWidget, iData1):
					# the greyed row: what it is and the help of the building (with its requirements, red what the colony lacks)
					szTip = localText.getText("TXT_KEY_WTP_PCHOOSER_LOCKED_HELP", ())
					try:
						pCity = gc.getPlayer(self.iPlayer).getCity(self.iCity)
						(eUnit, eBuilding) = self.getRowProject(pCity, eWidget, iData1)
						if eBuilding >= 0:
							szTip += u"\n\n" + CyGameTextMgr().getBuildingHelp(eBuilding, False, False, pCity)
					except:
						pass
				if szTip is not None:
					try:
						import CvScreensInterface
						CvScreensInterface.mainInterface.showProductionChooserTip(szTip)
						self.bRowTip = True
					except:
						pass

	def hideRowTip(self):
		if self.bRowTip:
			self.bRowTip = False
			try:
				import CvScreensInterface
				CvScreensInterface.mainInterface.hideCursorTooltip(self.getScreen())
			except:
				pass

	def releaseWheel(self):
		if self.bWheel:
			self.bWheel = False
			try:
				CyGame().setWheelCapture(False)
			except:
				pass

	# the hurry button of a row: the project goes to the front of the order queue, then the gold hurry of the city screen (TASK_HURRY; the DLL
	# checks again whether it is possible and takes the price)
	def doHurry(self, iIndex):
		if iIndex < 0 or iIndex >= len(self.aRows):
			return
		(szText, szButton, eWidget, iData1, iData2) = self.aRows[iIndex]
		pCity = gc.getPlayer(self.iPlayer).getCity(self.iCity)
		if pCity.isNone():
			return
		(eUnit, eBuilding) = self.getRowProject(pCity, eWidget, iData1)
		if eUnit >= 0:
			CyMessageControl().sendDoTask(self.iCity, TaskTypes.TASK_PUSH_TRAIN_UNIT, eUnit, -1, False, False, False, False)
		elif eBuilding >= 0:
			CyMessageControl().sendDoTask(self.iCity, TaskTypes.TASK_PUSH_CONSTRUCT_BUILDING, eBuilding, -1, False, False, False, False)
		else:
			return
		CyMessageControl().sendDoTask(self.iCity, TaskTypes.TASK_HURRY, int(HurryTypes.HURRY_GOLD), 0, False, False, False, False)
		self.finishClick()

	def doRow(self, iKind):
		pCity = gc.getPlayer(self.iPlayer).getCity(self.iCity)
		if iKind == ROW_EXAMINE:
			if not pCity.isNone():
				CyInterface().selectCity(pCity, True)
				# (the next colony waits until the city screen is closed again: it took the screen away before it was drawn)
				self.iExamineWait = 60
		elif iKind == ROW_BUY:
			# as the popup: the project goes back on the order queue, then only its missing goods are bought
			eHurry = int(HurryTypes.HURRY_GOLD)
			if self.iOrder == int(OrderTypes.ORDER_TRAIN):
				CyMessageControl().sendDoTask(self.iCity, TaskTypes.TASK_PUSH_TRAIN_UNIT, self.iData, -1, False, False, False, False)
			else:
				CyMessageControl().sendDoTask(self.iCity, TaskTypes.TASK_PUSH_CONSTRUCT_BUILDING, self.iData, -1, False, False, False, False)
			CyMessageControl().sendDoTask(self.iCity, TaskTypes.TASK_HURRY, eHurry, 1, False, False, False, False)
		self.bClosePending = True

	# the clicks on the main interface while the window is open (CvScreensInterface.handleInput gives them here first);
	# returns 1 if the event was for the window and is done
	def handleInput(self, inputClass):
		if not self.bOpen or self.bClosePending:
			return 0
		if inputClass.getNotifyCode() == NotifyCode.NOTIFY_CLICKED:
			eWidget = inputClass.getButtonType()
			if eWidget in (WidgetTypes.WIDGET_TRAIN, WidgetTypes.WIDGET_CONSTRUCT, WidgetTypes.WIDGET_CONVINCE):
				# (the widget gives the order, as the button of the popup; the window closes in the next frame, from the city screen it
				# stays and shows the new queue)
				self.finishClick()
			elif eWidget == WidgetTypes.WIDGET_GENERAL and inputClass.getData1() == ROW_DATA_BASE + ROW_EXIT:
				self.bClosePending = True
				return 1
			elif self.isLockedRow(eWidget, inputClass.getData1()):
				# (a greyed row: cannot be built, nothing happens)
				return 1
			elif eWidget == WidgetTypes.WIDGET_GENERAL and inputClass.getData1() == ROW_DATA_BASE + ROW_FILTER:
				if inputClass.getFlags() & MouseFlags.MOUSE_RBUTTONUP:
					self.clearFilter()
				else:
					self.toggleFilter(inputClass.getData2())
				return 1
			elif eWidget == WidgetTypes.WIDGET_GENERAL and inputClass.getData1() == ROW_DATA_BASE + ROW_HURRY:
				if inputClass.getData2() >= 0:
					self.doHurry(inputClass.getData2())
				return 1
			elif eWidget == WidgetTypes.WIDGET_GENERAL and inputClass.getData1() > ROW_DATA_BASE and inputClass.getData1() <= ROW_DATA_BASE + ROW_BUY:
				self.doRow(inputClass.getData1() - ROW_DATA_BASE)
				return 1
		return 0

	# after an order: the window closes (start of the turn), or, opened from the city screen, it is drawn again with the new order queue
	# a few frames later (the order goes through the network message of the game first)
	def finishClick(self):
		if self.bCityMode:
			self.iRefreshWait = 4
		else:
			self.bClosePending = True

	# every frame (CvMainInterface.update)
	def update(self, fDelta):
		if self.checkReopen():
			return 0
		# (opened from the city screen: it goes when the city screen is left)
		if self.bOpen and self.bCityMode and not CyInterface().isCityScreenUp():
			self.close()
			self.bCityMode = False
			return 0
		if self.bOpen and self.iRefreshWait > 0:
			self.iRefreshWait -= 1
			if self.iRefreshWait == 0:
				tState = (self.iPlayer, self.iCity, self.iOrder, self.iData, self.bFinish)
				self.close()
				if not self.showSafe(tState[0], tState[1], tState[2], tState[3], tState[4], True):
					self.bCityMode = False
			return 0
		if not self.bOpen:
			# the next colony that waits: when nothing else (popup, diplomacy) is up or waiting, and not while the city screen opened
			# with "examine" is up (or still coming: iExamineWait frames)
			if self.iExamineWait > 0:
				if CyInterface().isCityScreenUp():
					# (a few frames more once it is closed again)
					self.iExamineWait = 3
					return 0
				self.iExamineWait -= 1
				return 0
			if len(self.lPending) > 0 and not self.isOtherPopupPending():
				self.showNext()
			return 0
		# the camera to the colony once more (see show)
		if self.iLookAgain > 0:
			self.iLookAgain -= 1
			if self.iLookAgain == 0:
				try:
					pCity = gc.getPlayer(self.iPlayer).getCity(self.iCity)
					if not pCity.isNone():
						CyCamera().JustLookAtPlot(pCity.plot())
						CyInterface().lookAtCityOffset(self.iCity)
						self.startCameraShift()
				except:
					pass
		# the colony to the left of the window (see shiftCameraLeftOfWindow): the camera glides to the colony over several frames, the shift
		# waits until its look-at point stands still for two frames (at most CAMERA_SHIFT_MAX_FRAMES frames)
		if self.iShiftCamera > 0:
			self.iShiftCamera -= 1
			try:
				kLook = self.getCameraLookAt()
				tLook = (int(kLook.x), int(kLook.y))
			except:
				tLook = None
			if tLook is not None and tLook == self.tLastLook:
				self.iStillFrames += 1
			else:
				self.iStillFrames = 0
			self.tLastLook = tLook
			# (not in the first CAMERA_SHIFT_MIN_FRAMES frames: the glide of the camera may not have begun yet)
			bWaited = CAMERA_SHIFT_MAX_FRAMES - self.iShiftCamera >= CAMERA_SHIFT_MIN_FRAMES
			if (self.iStillFrames >= 2 and bWaited) or self.iShiftCamera == 0:
				self.iShiftCamera = 0
				# the camera moved: check once more when it stands still again (a glide that was still going on takes the shift away;
				# at most CAMERA_SHIFT_TRIES shifts per jump)
				if self.shiftCameraLeftOfWindow() and self.iShiftTries < CAMERA_SHIFT_TRIES:
					self.iShiftTries += 1
					self.iShiftCamera = CAMERA_SHIFT_MAX_FRAMES
					self.iStillFrames = 0
					self.tLastLook = None
		# another popup or a diplomacy screen comes up while the window is open (it would stand over the window or the window over it): the
		# window goes away and comes back afterwards, with the same colony first
		if not self.bClosePending and not self.bCityMode and self.isOtherPopupPending():
			tState = (self.iPlayer, self.iCity, self.iOrder, self.iData, self.bFinish)
			self.close()
			self.lPending.insert(0, tState)
			return 0
		# closed one frame after the click, so the widget of the row still gives its order
		if self.bClosePending:
			self.bClosePending = False
			self.close()
			self.queueNext()
			return 0
		self.updateRowHover()
		self.updateFilterHover()
		# the mouse wheel scrolls the list while the cursor is in the window (the map zooms otherwise); a tooltip that takes the wheel
		# itself (Shift) has priority
		bInside = self.isCursorInside() and not self.isTipWheel()
		if bInside != self.bWheel:
			self.bWheel = bInside
			try:
				CyGame().setWheelCapture(bInside)
			except:
				pass
		if bInside:
			iNotches = CyGame().takeWheelNotches()
			if iNotches != 0:
				# (one notch: 3 rows; wheel up = towards the top)
				self.scrollRows(-iNotches * 3)
		return 0

	def isTipWheel(self):
		try:
			import CvScreensInterface
			return CvScreensInterface.mainInterface.isTipWheelActive()
		except:
			return False

	# the import / export window or the amount dialog is open (they take Esc themselves); absent windows count as closed
	def isOtherWindowOpen(self):
		import CvScreensInterface
		for szName in ("tradeRouteScreen", "yieldAmountScreen"):
			t = getattr(CvScreensInterface, szName, None)
			try:
				if t is not None and t.isOpen():
					return True
			except:
				pass
		return False

	# Esc: the window closes (the next colony of the queue follows)
	def closeByKey(self):
		if self.bOpen and not self.bClosePending:
			self.bClosePending = True

	# the next colony of the queue: through the popup queue of the game, after this window is gone (once per window)
	# (the next colony of the queue is shown by update as soon as no other popup / diplomacy screen is up or waiting)
	def queueNext(self):
		return
