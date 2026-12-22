# col_dragger: the popups that the game opens at the top right of the screen are moved to the middle, and the mouse cursor goes to their first line that can
# be clicked. The work is done in the DLL (wtpPopupCenterTick in CvDLLButtonPopup.cpp); here is only the option (options screen, Game tab; off by default).
# It is no player option of the game: it is kept in a file in the game folder, so it stays after a restart.
from CvPythonExtensions import *

SETTINGS_FILE = "WTP_ColDragger.ini"

def load():
	bValue = False
	try:
		f = open(SETTINGS_FILE, "r")
		for szLine in f.readlines():
			aszPart = szLine.strip().split("=")
			if len(aszPart) == 2 and aszPart[0] == "centerpopups":
				bValue = (aszPart[1] == "1")
		f.close()
	except:
		pass
	return bValue

bOn = load()

# the DLL gets the setting (an older DLL does not know it)
def apply():
	try:
		CyGlobalContext().getGame().setPopupCenter(bOn)
	except:
		pass

def setOn(bValue):
	global bOn
	bOn = bool(bValue)
	apply()
	try:
		f = open(SETTINGS_FILE, "w")
		f.write("centerpopups=%d\n" % int(bOn))
		f.close()
	except:
		pass

# called in every frame
def update():
	if bOn:
		try:
			CyGlobalContext().getGame().updatePopupCenter()
		except:
			pass
