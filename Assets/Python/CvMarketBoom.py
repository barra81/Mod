## Market boom: at the start of the game three random cash crops from at least two climate zones (and the
## goods made from them) become fashionable in Europe and Port Royal. The raw good is lifted to a fixed price
## for every European colony, the goods made from it rise as well (capped); all of them slowly drift back
## to equilibrium through the normal price correction.

from CvPythonExtensions import *
import sdToolKit

gc = CyGlobalContext()
localText = CyTranslator()

# the boom of a player is kept in the savegame (sdToolKit) for the quest list of the message panel: the turn, the three raw goods and their prices in Europe before the boom
SD_MOD_ID = 'WTPMarketBoom'
# (the first text of the entry in the quest list begins with this marker: the list draws its title in the magenta of the message of the boom)
QUEST_MAGENTA = u"[[WTPMAGENTA]]"

TROPICAL, TEMPERATE, ARID, COLD = range(4)

DYE_GOODS = ("YIELD_COLOURED_CLOTH", "YIELD_COLOURED_WOOL_CLOTH", "YIELD_FESTIVE_CLOTHES", "YIELD_EVERYDAY_CLOTHES")

# price the raw good is lifted to; PLUS_2 raises it by 2 instead (cochineal already starts high)
STAPLE, COMMON, HILL, RARE, PLUS_2 = 6, 7, 8, 9, -2

# the goods made from it rise by as much as the raw good, but by no more than this
MAX_PRODUCT_RISE = 3

# (raw yield, price, climate zone, goods made from it that rise as well)
BOOM_GOODS = (
    ("YIELD_SUGAR", COMMON, TROPICAL, ("YIELD_RUM", "YIELD_CHOCOLATE")),
    ("YIELD_COFFEE_BERRIES", COMMON, TROPICAL, ("YIELD_COFFEE",)),
    ("YIELD_COCOA_FRUITS", COMMON, TROPICAL, ("YIELD_COCOA", "YIELD_CHOCOLATE")),
    ("YIELD_KAUTSCHUK", RARE, TROPICAL, ()),
    ("YIELD_LOGWOOD", COMMON, TROPICAL, DYE_GOODS),
    ("YIELD_RICE", STAPLE, TROPICAL, ("YIELD_BAKERY_GOODS",)),
    ("YIELD_COCA_LEAVES", HILL, TROPICAL, ()),
    ("YIELD_YERBA_LEAVES", HILL, TROPICAL, ("YIELD_YERBA_TEA",)),
    ("YIELD_FRUITS", STAPLE, TROPICAL, ("YIELD_HOOCH",)),
    ("YIELD_TOBACCO", COMMON, TEMPERATE, ("YIELD_CIGARS",)),
    ("YIELD_COTTON", COMMON, TEMPERATE, ("YIELD_CLOTH", "YIELD_COLOURED_CLOTH", "YIELD_FESTIVE_CLOTHES")),
    ("YIELD_INDIGO", COMMON, TEMPERATE, DYE_GOODS),
    ("YIELD_PEANUTS", COMMON, TEMPERATE, ("YIELD_ROASTED_PEANUTS",)),
    ("YIELD_BARLEY", STAPLE, TEMPERATE, ("YIELD_BEER", "YIELD_BAKERY_GOODS")),
    ("YIELD_GRAPES", COMMON, TEMPERATE, ("YIELD_WINE",)),
    ("YIELD_OLIVES", COMMON, TEMPERATE, ("YIELD_OLIVE_OIL",)),
    ("YIELD_RED_PEPPER", HILL, TEMPERATE, ("YIELD_SPICES",)),
    ("YIELD_WILD_FEATHERS", COMMON, TEMPERATE, ("YIELD_GOAT_HIDE_BOOTS", "YIELD_PADDED_LEATHER_COATS", "YIELD_PADDED_FURNITURE")),
    ("YIELD_RAW_SALT", COMMON, ARID, ("YIELD_SALT",)),
    ("YIELD_COCHINEAL", PLUS_2, ARID, DYE_GOODS),
    ("YIELD_CASSAVA", STAPLE, ARID, ("YIELD_BAKERY_GOODS",)),
    ("YIELD_VANILLA_PODS", HILL, ARID, ("YIELD_VANILLA",)),
    ("YIELD_FUR", STAPLE, COLD, ("YIELD_COATS",)),
    ("YIELD_PREMIUM_FUR", RARE, COLD, ("YIELD_PREMIUM_COATS",)),
    ("YIELD_MAPLE_SIRUP", HILL, COLD, ()),
    ("YIELD_RAPE", STAPLE, COLD, ("YIELD_RAPE_OIL",)),
    ("YIELD_VALUABLE_WOOD", HILL, COLD, ("YIELD_FURNITURE", "YIELD_PADDED_FURNITURE", "YIELD_HOUSEHOLD_GOODS")),
    ("YIELD_HARDWOOD", COMMON, COLD, ()),
    ("YIELD_PEAT", STAPLE, COLD, ("YIELD_POTTERY",)),
)


def checkMarketBoom():
    "Called from onGameStart, so the boom is announced in the first turn"
    if CyGame().getElapsedGameTurns() != 0:
        return

    game = CyGame()
    first = BOOM_GOODS[game.getSorenRandNum(len(BOOM_GOODS), "Market boom 1")]
    others = [g for g in BOOM_GOODS if g[2] != first[2]]
    second = others[game.getSorenRandNum(len(others), "Market boom 2")]
    rest = [g for g in BOOM_GOODS if g != first and g != second]
    third = rest[game.getSorenRandNum(len(rest), "Market boom 3")]
    booms = (first, second, third)

    kings = []
    dBefore = {} # king -> the prices of the three raw goods in Europe before the boom (the boom is over for the quest list when they are back)
    for iPlayer in range(gc.getMAX_PLAYERS()):
        player = gc.getPlayer(iPlayer)
        if not player.isAlive() or player.isNative() or player.isEurope():
            continue
        eKing = player.getParent()
        if eKing < 0 or eKing in kings or not gc.getPlayer(eKing).isEurope():
            continue
        kings.append(eKing)
        king = gc.getPlayer(eKing)
        dBefore[eKing] = [king.getYieldBuyPrice(gc.getInfoTypeForString(boom[0])) for boom in booms]
        # Europe prices are capped at the xml maximum; only newer DLLs offer a setter that may exceed it
        if hasattr(king, "setYieldBuyPriceAboveMax"):
            _raise(booms, king.getYieldBuyPrice, king.setYieldBuyPriceAboveMax)
        else:
            _raise(booms, king.getYieldBuyPrice, king.setYieldBuyPrice)
        _raise(booms, king.getYieldPortRoyalBuyPriceNoModifier, king.setYieldPortRoyalBuyPrice)

    for iPlayer in range(gc.getMAX_PLAYERS()):
        player = gc.getPlayer(iPlayer)
        if player.isAlive() and player.isHuman() and player.getParent() in kings:
            _showBoom(iPlayer, gc.getPlayer(player.getParent()), booms, dBefore.get(player.getParent(), []))


def _raise(booms, getPrice, setPrice):
    "Lift the raw goods of one market; each product rises once, by the larger amount if both booms share it"
    changes = {}
    for szRaw, iPrice, iZone, products in booms:
        eRaw = gc.getInfoTypeForString(szRaw)
        if iPrice == PLUS_2:
            iChange = 2
        else:
            iChange = max(0, iPrice - getPrice(eRaw))
        for szYield in (szRaw,) + products:
            eYield = gc.getInfoTypeForString(szYield)
            if eYield >= 0:
                if szYield != szRaw:
                    iChange = min(iChange, MAX_PRODUCT_RISE)
                changes[eYield] = max(changes.get(eYield, 0), iChange)
    for eYield, iChange in changes.items():
        if iChange > 0:
            setPrice(eYield, getPrice(eYield) + iChange, False)


def _showBoom(iPlayer, king, booms, before):
    saveBoom(iPlayer, booms, before)
    szText = localText.getText("TXT_KEY_MARKET_BOOM_TITLE", ())
    szNames = []
    for szRaw, iPrice, iZone, products in booms:
        info = gc.getYieldInfo(gc.getInfoTypeForString(szRaw))
        szNames.append(info.getDescription())
        szText += "\n\n" + localText.getText("TXT_KEY_MARKET_BOOM_" + szRaw[len("YIELD_"):], ())
        for szYield in (szRaw,) + products:
            eYield = gc.getInfoTypeForString(szYield)
            kYield = gc.getYieldInfo(eYield)
            szText += "\n" + localText.getText("TXT_KEY_MARKET_BOOM_PRICE", (kYield.getDescription(), kYield.getChar(),
                king.getYieldBuyPrice(eYield), king.getYieldPortRoyalBuyPriceNoModifier(eYield)))
    szText += "\n\n" + localText.getText("TXT_KEY_MARKET_BOOM_FOOTER", ())

    popupInfo = CyPopupInfo()
    popupInfo.setButtonPopupType(ButtonPopupTypes.BUTTONPOPUP_TEXT)
    popupInfo.setText(szText)
    popupInfo.addPopup(iPlayer)

    # the message is not sent now: onGameStart comes before the options of the players (e.g. "New message panel") are known to the DLL,
    # so the message would go to the game's own message area (and overlap the panel). The main interface sends it as soon as the option is known
    # (CvMainInterface.updatePendingGameMessages, active player), for the other players (hotseat) it is sent when their turn begins. The text of the
    # popup is the tooltip of the line in the message panel
    g_pendingMessages[iPlayer] = (localText.getText("TXT_KEY_MARKET_BOOM_MESSAGE", (szNames[0], szNames[1], szNames[2])), szText)


# the messages of the market boom that wait for the first frames of the game / the turn of their player (player id -> (message, text of the popup))
g_pendingMessages = {}


def showPendingMessage(iPlayer):
    "Sends the message of the market boom to the player (once): the active player gets it as a message of the mod (message panel, magenta, with the popup text as tooltip), the others as a game message"
    tMessage = g_pendingMessages.pop(iPlayer, None)
    if tMessage is None:
        return
    szMessage, szPopup = tMessage
    if iPlayer == gc.getGame().getActivePlayer():
        try:
            import CvScreensInterface
            # (the popup text has the line breaks of a popup: "\n")
            CvScreensInterface.mainInterface.showModMessage(szMessage, None, None, szPopup, u"<color=255,0,255,255>")
            return
        except:
            pass
    # (CyGame().addMessage of the message panel goes through the DLL, so the panel gets the message; CyInterface goes to the exe directly)
    addMessage = getattr(CyGame(), "addMessage", None) or CyInterface().addMessage
    addMessage(iPlayer, True, 10, szMessage, "", 0, "", ColorTypes(8), -1, -1, False, False)


# ---- the boom as an entry of the quest list of the message panel (CvMainInterface.getQuestData) ----

# the boom of a player as read from the savegame: player id -> (game turn of the read, (turn of the boom, raw goods, prices before) or None). The script data
# of the game is unpacked at every read and the quest list asks again and again, so it is read once per turn (resetCache at every load)
g_cache = {}


def resetCache():
    g_cache.clear()


def saveBoom(iPlayer, booms, before):
    "Keeps the boom of a player in the savegame (the quest list shows it as long as it lasts)"
    try:
        sdToolKit.sdEntityInit(SD_MOD_ID, iPlayer, {'Turn': CyGame().getGameTurn(), 'Raws': [boom[0] for boom in booms], 'Before': list(before)})
        g_cache.pop(iPlayer, None)
    except:
        pass


def _loadBoom(iPlayer):
    iTurn = CyGame().getGameTurn()
    tCache = g_cache.get(iPlayer)
    if tCache is not None and tCache[0] == iTurn:
        return tCache[1]
    tData = None
    try:
        if sdToolKit.sdEntityExists(SD_MOD_ID, iPlayer):
            tData = (sdToolKit.sdGetVal(SD_MOD_ID, iPlayer, 'Turn'), tuple(sdToolKit.sdGetVal(SD_MOD_ID, iPlayer, 'Raws')), tuple(sdToolKit.sdGetVal(SD_MOD_ID, iPlayer, 'Before')))
    except:
        tData = None
    g_cache[iPlayer] = (iTurn, tData)
    return tData


def getQuestLine(iPlayer):
    """The market boom as a line of the quest list (like CvPlayer::getQuestListData makes them: id, start turn, turn of the last change, the text with its lines
    separated by the character 0x1f); empty if the player has no boom (any more). The boom lasts while one of its three raw goods is dearer in Europe than
    before; the prices in the text are the ones of now. The first text begins with QUEST_MAGENTA (the title of the entry is magenta like the message of the boom)"""
    try:
        tData = _loadBoom(iPlayer)
        if tData is None:
            return u""
        iStart, aRaws, aBefore = tData
        eKing = gc.getPlayer(iPlayer).getParent()
        if eKing < 0 or not gc.getPlayer(eKing).isEurope():
            return u"" # (no king any more: the market of Europe is gone)
        king = gc.getPlayer(eKing)
        bOver = CyGame().getGameTurn() > iStart
        szNames = []
        aLines = []
        aShown = []
        for iBoom in range(len(aRaws)):
            tBoom = None
            for tGood in BOOM_GOODS:
                if tGood[0] == aRaws[iBoom]:
                    tBoom = tGood
            eRaw = gc.getInfoTypeForString(aRaws[iBoom])
            if tBoom is None or eRaw < 0 or iBoom >= len(aBefore):
                continue
            szNames.append(gc.getYieldInfo(eRaw).getDescription())
            if king.getYieldBuyPrice(eRaw) > aBefore[iBoom]:
                bOver = False
            for szYield in (tBoom[0],) + tBoom[3]:
                eYield = gc.getInfoTypeForString(szYield)
                if eYield < 0 or eYield in aShown:
                    continue
                aShown.append(eYield)
                kYield = gc.getYieldInfo(eYield)
                aLines.append(localText.getText("TXT_KEY_MARKET_BOOM_PRICE", (kYield.getDescription(), kYield.getChar(),
                    king.getYieldBuyPrice(eYield), king.getYieldPortRoyalBuyPriceNoModifier(eYield))))
        if bOver or len(szNames) < 3:
            return u""
        aTexts = [QUEST_MAGENTA + localText.getText("TXT_KEY_MARKET_BOOM_MESSAGE", (szNames[0], szNames[1], szNames[2]))] + aLines
        aTexts.append(localText.getText("TXT_KEY_MARKET_BOOM_FOOTER", ()))
        return u"-1\t%d\t%d\t" % (iStart, iStart) + u"\x1f".join(aTexts)
    except:
        return u""
