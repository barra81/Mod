#include "CvGameCoreDLL.h"

#include "BetterBTSAI.h"
#include <set>
#include <errno.h>
#include <string.h>

// AI decision making logging

void logBBAI(char const* format, ... )
{
#ifdef LOG_AI
	static char buf[2048];
	va_list args;
	va_start(args, format);
	_vsnprintf(buf, 2048-4, format, args);
	va_end(args); // kmodx
	gDLL->logMsg("BBAI.log", buf);
#endif
}
		std::set<std::string> setOpenFailed; // the files that could not be opened (reported once each, see write)
				// (a file that could not be opened stays in the map as NULL: fclose(NULL) reads the flags of the file structure and crashes the game at its end)
				if (it->second != NULL)
				{
					fclose(it->second);
				}
					const std::string szPath = szDir + "\\" + szFile.c_str();
					pFile = fopen(szPath.c_str(), "a");
					if (pFile == NULL && setOpenFailed.insert(szPath).second)
					{
						// reported once per file in the crash log (CrashLog.txt): which file could not be opened and why (it stays NULL in the map, the next write tries again)
						char szFailed[600];
						_snprintf(szFailed, sizeof(szFailed) - 1, "fopen failed (errno %d: %s): %s", errno, strerror(errno), szPath.c_str());
						szFailed[sizeof(szFailed) - 1] = 0;
						wtpCrashLogNote("log file not opened", szFailed, false);
					}
