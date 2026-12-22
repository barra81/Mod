## The choices are saved in WTP_GameOptions.ini (like the tooltip settings). They are applied to the defines of the game
from CvPythonExtensions import *

gc = CyGlobalContext()

OPTIONS_FILE = "WTP_GameOptions.ini"

# storage of warehouse, expansions, custom house / office in percent (100 = as in the game speed alone)
STORAGE_PERCENTS = (50, 75, 100, 125, 150, 175, 200)
STORAGE_DEFAULT = 2

# what was put into the defines in this session
dApplied = {}

def setDefine(szDefine, iValue):
	if dApplied.get(szDefine) != iValue:
		gc.setDefineINT(szDefine, iValue)
		dApplied[szDefine] = iValue

def load():
	try:
		f = open(OPTIONS_FILE, "r")
		for szLine in f.readlines():
			if "=" in szLine:
				aszPart = szLine.strip().split("=")
				try:
					if aszPart[0] == "storage":
						aiValues[0] = max(0, min(len(STORAGE_PERCENTS) - 1, int(aszPart[1])))
				except:
					pass
		f.close()
	except:
		pass
	return aiValues

def save(aiValues):
	try:
		f = open(OPTIONS_FILE, "w")
		f.write("storage=%d\n" % aiValues[0])
		f.close()
	except:
		pass

def setStorage(iIndex):
	aiValues = load()
	aiValues[0] = max(0, min(len(STORAGE_PERCENTS) - 1, iIndex))
	save(aiValues)

