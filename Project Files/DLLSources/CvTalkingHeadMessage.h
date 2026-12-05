#pragma once

#ifndef TALKINGHEADMESSAGE_H
#define TALKINGHEADMESSAGE_H
class CvSavegameReader;
class CvSavegameWriter;

// WTP: a message for the message panel is given to the game as MESSAGE_TYPE_LOG_ONLY (the game's own message area does not show it)
// with the length WTP_HUD_MESSAGE_LENGTH_BASE + the type it would have had, so that it expires like that type (see getExpireTurn)
static const int WTP_HUD_MESSAGE_LENGTH_BASE = 1000;
// WTP: a message of the panel can carry a tooltip: text + this marker + tooltip text (the panel cuts it off, the tooltip is shown in the
// help window beside the panel). Used for the quest messages (title = text, the quest text with the race standings = tooltip).
#define WTP_HUD_TIP_MARKER L"[[WTPTIP]]"
// the report of a native trade ship in the message panel: after the marker the ID of the ship (python: a right click on the line jumps to the ship)
#define WTP_HUD_SHIP_MARKER L"[[WTPSHIP]]"
// a message about a unit of the player that goes somewhere (an expert of the expert queue on his way): after the marker the ID of the unit (python: a right
// click on the line goes to the unit, where it is now)
#define WTP_HUD_UNIT_MARKER L"[[WTPUNIT]]"

class CvTalkingHeadMessage
{
public:
	DllExport CvTalkingHeadMessage(int iMessageTurn = 0, int iLen = 0, LPCWSTR pszDesc = NULL, LPCTSTR pszSound = NULL, InterfaceMessageTypes eType = MESSAGE_TYPE_INFO, LPCTSTR icon = NULL, ColorTypes eColor = NO_COLOR, int iX = -1, int iY = -1, bool bShowOffScreenArrows = false, bool bShowOnScreenArrows = false);
	DllExport virtual ~CvTalkingHeadMessage(void);

	void read(CvSavegameReader reader);
	void write(CvSavegameWriter writer);

	void resetSavedData();

	// Accessors
	DllExport const wchar* getDescription() const;
	void setDescription(CvWString pszDescription);
	DllExport const CvString& getSound() const;
	void setSound(LPCTSTR pszSound);
	DllExport const CvString& getIcon() const;
	void setIcon(LPCTSTR pszIcon);
	DllExport int getLength() const;
	DllExport void setLength(int iLength);
	DllExport ColorTypes getFlashColor() const;
	void setFlashColor(ColorTypes eColor);
	DllExport int getX() const;
	void setX(int i);
	DllExport int getY() const;
	void setY(int i);
	DllExport bool getOffScreenArrows() const;
	void setOffScreenArrows(bool bArrows);
	DllExport bool getOnScreenArrows() const;
	void setOnScreenArrows(bool bArrows);
	DllExport int getTurn() const;
	void setTurn(int iTurn);
	DllExport InterfaceMessageTypes getMessageType() const;
	void setMessageType(InterfaceMessageTypes eType);
	DllExport ChatTargetTypes getTarget() const;
	DllExport void setTarget(ChatTargetTypes eType);
	DllExport PlayerTypes getFromPlayer() const;
	DllExport void setFromPlayer(PlayerTypes eFromPlayer);
	DllExport bool getShown() const;
	DllExport void setShown(bool bShown);

	int getExpireTurn();


protected:
	CvWString m_szDescription;
	CvString m_szSound;
	CvString m_szIcon;
	int m_iLength;
	ColorTypes m_eFlashColor;
	int m_iFlashX;
	int m_iFlashY;
	bool m_bOffScreenArrows;
	bool m_bOnScreenArrows;
	int m_iTurn;
	InterfaceMessageTypes m_eMessageType;
	PlayerTypes m_eFromPlayer;
	ChatTargetTypes m_eTarget;
	bool m_bShown;

};

#endif
