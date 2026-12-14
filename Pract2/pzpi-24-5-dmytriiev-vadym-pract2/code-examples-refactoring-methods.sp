// ============================================================================
// ПЗ2. Методи рефакторингу коду програмного забезпечення (Доповідь 2)
//
// Метод: Replace Method with Method Object
//        (Заміна методу об'єктом методів)
//
// Вихідний проєкт: openfrags (SourceMod-плагін для Open Fortress)
// Вихідний файл: scripting/openfrags.sp
//
//   "До"    - функція Callback_PrintPlayerStats_Finish, рядки 1341-1436
//             у версії до рефакторингу (гілка main, коміт 6c74661).
//             96 рядків, 41 локальна змінна.
//   "Після" - той самий код після перетворення: enum struct CStatsPrinter
//             (рядки 1341-1473) і коротка вхідна функція (1474-1490).
//             Це чинна версія файлу на гілці refactor/pz2.
//
// Перевірка: spcomp 1.12.0.7265, повний плагін компілюється без помилок
// і попереджень; розмір стека не змінився.
//
// Походження: код узято з репозиторію без змін, тому номери рядків
// відповідають файлу, а не цьому фрагменту.
// ============================================================================


// ---------------------------------------------------------------------------
// До: гілка main, scripting/openfrags.sp, рядки 1341-1436
// ---------------------------------------------------------------------------

void Callback_PrintPlayerStats_Finish(Database hSQL, DBResultSet hResultsScorePlace, const char[] szErr, any hDatapackUncasted) {
	DataPack hDatapack = view_as<DataPack>(hDatapackUncasted);
	hDatapack.Reset();
	int iClient = hDatapack.ReadCell();
	char szQueriedAuth[32];
	hDatapack.ReadString(szQueriedAuth, 32);
	DBResultSet hResults = hDatapack.ReadCell();
	CloseHandle(hDatapack);
	
	char szAuth[32];
	char szStatOwnerAuth[32];
	hResults.FetchString(0, szStatOwnerAuth, 32);
	GetClientAuthId(iClient, AuthId_Steam2, szAuth, 32);
	bool bSelfRequest = strcmp(szAuth, szStatOwnerAuth) == 0;
	
	char szName[128];
	hResults.FetchString(1, szName, 128);
	int iColor = hResults.FetchInt(2);
	int iFrags = hResults.FetchInt(3);
	int iDeaths = hResults.FetchInt(4);
	float flKDR = float(iFrags) / float(iDeaths > 0 ? iDeaths : 1);
	int iPowerupKills = hResults.FetchInt(5);
	int iMeleeKills = hResults.FetchInt(6);
	int iRGHeadshots = hResults.FetchInt(7);
	int iRGBodyshots = hResults.FetchInt(8);
	int iRGMisses = hResults.FetchInt(9);
	int iRGTotalShots = iRGHeadshots + iRGBodyshots + iRGMisses;
	float flRGHeadshotRate = float(iRGHeadshots) / (iRGTotalShots > 0 ? float(iRGTotalShots) : 1.0);
	// i dont like how sourcemod outputs floats to chat so there's that
	int iRGHeadshotPercentageHigh = RoundFloat(flRGHeadshotRate * 1000) / 10;
	int iRGHeadshotPercentageLow = RoundFloat(flRGHeadshotRate * 1000) % 10;
	
	int iRLAirshots = hResults.FetchInt(10);
	int iGLAirshots = hResults.FetchInt(11);
	int iSSGMeatshots = hResults.FetchInt(12);
	int iSSGNormalShots = hResults.FetchInt(13);
	int iSSGMisses = hResults.FetchInt(14);
	int iMatches = hResults.FetchInt(15);
	int iWins = hResults.FetchInt(16);
	int iPlaytime = hResults.FetchInt(17);
	float flPlaytimeHours = iPlaytime / 60.0 / 60.0;
	int iPlaytimeHoursHigh = RoundFloat(flPlaytimeHours * 10) / 10;
	int iPlaytimeHoursLow = RoundFloat(flPlaytimeHours * 10) % 10;
	int iHighestKS = hResults.FetchInt(18);
	char szHighestKSMap[64];
	hResults.FetchString(19, szHighestKSMap, 64);
	int iDamageDealt = hResults.FetchInt(20);
	int iDamageTaken = hResults.FetchInt(21);
	int iElo = hResults.FetchInt(22);
	int iTop3Wins = -1;
	if(!g_bDuels)
		iTop3Wins = hResults.FetchInt(23);
	CloseHandle(hResults);
	
	char szColor[12];
	ColorIntToHex(iColor, szColor, 12);
	
	int iEloPlace = 0;
	char szEloPlaceColor[32];
	if(IsValidHandle(hResultsScorePlace)) {
		hResultsScorePlace.FetchRow();
		iElo = hResultsScorePlace.FetchInt(3);
		iEloPlace = hResultsScorePlace.FetchInt(4);
	}
	if(iEloPlace == 1)
		strcopy(szEloPlaceColor, 32, RATING_COLOR_TOP1);
	else if(iEloPlace < 1)
		strcopy(szEloPlaceColor, 32, RATING_COLOR_UNRANKED);
	else if(iEloPlace <= 5)
		strcopy(szEloPlaceColor, 32, RATING_COLOR_TOP5);
	else if(iEloPlace <= 10)
		strcopy(szEloPlaceColor, 32, RATING_COLOR_TOP10);
	else if(iEloPlace <= 100)
		strcopy(szEloPlaceColor, 32, RATING_COLOR_TOP100);
	else
		strcopy(szEloPlaceColor, 32, RATING_COLOR_UNRANKED);
	
	if(bSelfRequest)
		CPrintToChat(iClient, "%t %t", "OpenFrags ChatPrefix", "OpenFrags YourStats", szStatOwnerAuth);
	else
		CPrintToChat(iClient, "%t %t", "OpenFrags ChatPrefix", "OpenFrags PlayerStats", szName, szColor, szStatOwnerAuth);

	CPrintToChat(iClient, "%t", "OpenFrags StatsRating", iElo, iEloPlace, szEloPlaceColor);
	if(!g_bDuels)
		CPrintToChat(iClient, "%t", "OpenFrags StatsMatches", iWins, iTop3Wins, iMatches);
	else
		CPrintToChat(iClient, "%t", "OpenFrags-Duels StatsMatches", iWins, iMatches);
	CPrintToChat(iClient, "%t", "OpenFrags StatsPlaytime", iPlaytimeHoursHigh, iPlaytimeHoursLow);
	CPrintToChat(iClient, "%t", "OpenFrags StatsKD", iFrags, iDeaths, flKDR);
	CPrintToChat(iClient, "%t", "OpenFrags StatsMeleeAndPowerupKills", iMeleeKills, iPowerupKills);
	CPrintToChat(iClient, "%t", "OpenFrags StatsSSG", iSSGMeatshots, iSSGNormalShots, iSSGMisses);
	CPrintToChat(iClient, "%t", "OpenFrags StatsRGHeadshots", iRGHeadshots, iRGHeadshotPercentageHigh, iRGHeadshotPercentageLow);
	CPrintToChat(iClient, "%t", "OpenFrags StatsAirshots", iRLAirshots, iGLAirshots);
	CPrintToChat(iClient, "%t", "OpenFrags StatsHighestKillstreak", iHighestKS, szHighestKSMap);
	CPrintToChat(iClient, "%t", "OpenFrags StatsDamage", iDamageDealt, iDamageTaken);
}

// ---------------------------------------------------------------------------
// Після: гілка refactor/pz2, scripting/openfrags.sp, рядки 1341-1490
// ---------------------------------------------------------------------------

enum struct CStatsPrinter {
	int iClient;
	bool bSelfRequest;
	char szQueriedAuth[32];
	char szStatOwnerAuth[32];
	char szName[128];
	char szColor[12];
	int iColor;
	int iFrags;
	int iDeaths;
	float flKDR;
	int iPowerupKills;
	int iMeleeKills;
	int iRGHeadshots;
	int iRGBodyshots;
	int iRGMisses;
	int iRGHeadshotPercentageHigh;
	int iRGHeadshotPercentageLow;
	int iRLAirshots;
	int iGLAirshots;
	int iSSGMeatshots;
	int iSSGNormalShots;
	int iSSGMisses;
	int iMatches;
	int iWins;
	int iPlaytime;
	int iPlaytimeHoursHigh;
	int iPlaytimeHoursLow;
	int iHighestKS;
	char szHighestKSMap[64];
	int iDamageDealt;
	int iDamageTaken;
	int iElo;
	int iTop3Wins;
	int iEloPlace;
	char szEloPlaceColor[32];
	
	void ReadScore(int iClient, const char[] szQueriedAuth, DBResultSet hResults) {
		this.iClient = iClient;
		strcopy(this.szQueriedAuth, 32, szQueriedAuth);
		
		char szAuth[32];
		hResults.FetchString(0, this.szStatOwnerAuth, 32);
		GetClientAuthId(iClient, AuthId_Steam2, szAuth, 32);
		this.bSelfRequest = strcmp(szAuth, this.szStatOwnerAuth) == 0;
		
		hResults.FetchString(1, this.szName, 128);
		this.iColor = hResults.FetchInt(2);
		this.iFrags = hResults.FetchInt(3);
		this.iDeaths = hResults.FetchInt(4);
		this.iPowerupKills = hResults.FetchInt(5);
		this.iMeleeKills = hResults.FetchInt(6);
		this.iRGHeadshots = hResults.FetchInt(7);
		this.iRGBodyshots = hResults.FetchInt(8);
		this.iRGMisses = hResults.FetchInt(9);
		this.iRLAirshots = hResults.FetchInt(10);
		this.iGLAirshots = hResults.FetchInt(11);
		this.iSSGMeatshots = hResults.FetchInt(12);
		this.iSSGNormalShots = hResults.FetchInt(13);
		this.iSSGMisses = hResults.FetchInt(14);
		this.iMatches = hResults.FetchInt(15);
		this.iWins = hResults.FetchInt(16);
		this.iPlaytime = hResults.FetchInt(17);
		this.iHighestKS = hResults.FetchInt(18);
		hResults.FetchString(19, this.szHighestKSMap, 64);
		this.iDamageDealt = hResults.FetchInt(20);
		this.iDamageTaken = hResults.FetchInt(21);
		this.iElo = hResults.FetchInt(22);
		this.iTop3Wins = -1;
		if(!g_bDuels)
			this.iTop3Wins = hResults.FetchInt(23);
	}
	
	void ReadPlace(DBResultSet hResultsScorePlace) {
		this.iEloPlace = 0;
		if(IsValidHandle(hResultsScorePlace)) {
			hResultsScorePlace.FetchRow();
			this.iElo = hResultsScorePlace.FetchInt(3);
			this.iEloPlace = hResultsScorePlace.FetchInt(4);
		}
	}
	
	void Compute() {
		this.flKDR = float(this.iFrags) / float(this.iDeaths > 0 ? this.iDeaths : 1);
		
		int iRGTotalShots = this.iRGHeadshots + this.iRGBodyshots + this.iRGMisses;
		float flRGHeadshotRate = float(this.iRGHeadshots) / (iRGTotalShots > 0 ? float(iRGTotalShots) : 1.0);
		// i dont like how sourcemod outputs floats to chat so there's that
		this.iRGHeadshotPercentageHigh = RoundFloat(flRGHeadshotRate * 1000) / 10;
		this.iRGHeadshotPercentageLow = RoundFloat(flRGHeadshotRate * 1000) % 10;
		
		float flPlaytimeHours = this.iPlaytime / 60.0 / 60.0;
		this.iPlaytimeHoursHigh = RoundFloat(flPlaytimeHours * 10) / 10;
		this.iPlaytimeHoursLow = RoundFloat(flPlaytimeHours * 10) % 10;
		
		ColorIntToHex(this.iColor, this.szColor, 12);
		
		if(this.iEloPlace == 1)
			strcopy(this.szEloPlaceColor, 32, RATING_COLOR_TOP1);
		else if(this.iEloPlace < 1)
			strcopy(this.szEloPlaceColor, 32, RATING_COLOR_UNRANKED);
		else if(this.iEloPlace <= 5)
			strcopy(this.szEloPlaceColor, 32, RATING_COLOR_TOP5);
		else if(this.iEloPlace <= 10)
			strcopy(this.szEloPlaceColor, 32, RATING_COLOR_TOP10);
		else if(this.iEloPlace <= 100)
			strcopy(this.szEloPlaceColor, 32, RATING_COLOR_TOP100);
		else
			strcopy(this.szEloPlaceColor, 32, RATING_COLOR_UNRANKED);
	}
	
	void Print() {
		if(this.bSelfRequest)
			CPrintToChat(this.iClient, "%t %t", "OpenFrags ChatPrefix", "OpenFrags YourStats", this.szStatOwnerAuth);
		else
			CPrintToChat(this.iClient, "%t %t", "OpenFrags ChatPrefix", "OpenFrags PlayerStats", this.szName, this.szColor, this.szStatOwnerAuth);
		
		CPrintToChat(this.iClient, "%t", "OpenFrags StatsRating", this.iElo, this.iEloPlace, this.szEloPlaceColor);
		if(!g_bDuels)
			CPrintToChat(this.iClient, "%t", "OpenFrags StatsMatches", this.iWins, this.iTop3Wins, this.iMatches);
		else
			CPrintToChat(this.iClient, "%t", "OpenFrags-Duels StatsMatches", this.iWins, this.iMatches);
		CPrintToChat(this.iClient, "%t", "OpenFrags StatsPlaytime", this.iPlaytimeHoursHigh, this.iPlaytimeHoursLow);
		CPrintToChat(this.iClient, "%t", "OpenFrags StatsKD", this.iFrags, this.iDeaths, this.flKDR);
		CPrintToChat(this.iClient, "%t", "OpenFrags StatsMeleeAndPowerupKills", this.iMeleeKills, this.iPowerupKills);
		CPrintToChat(this.iClient, "%t", "OpenFrags StatsSSG", this.iSSGMeatshots, this.iSSGNormalShots, this.iSSGMisses);
		CPrintToChat(this.iClient, "%t", "OpenFrags StatsRGHeadshots", this.iRGHeadshots, this.iRGHeadshotPercentageHigh, this.iRGHeadshotPercentageLow);
		CPrintToChat(this.iClient, "%t", "OpenFrags StatsAirshots", this.iRLAirshots, this.iGLAirshots);
		CPrintToChat(this.iClient, "%t", "OpenFrags StatsHighestKillstreak", this.iHighestKS, this.szHighestKSMap);
		CPrintToChat(this.iClient, "%t", "OpenFrags StatsDamage", this.iDamageDealt, this.iDamageTaken);
	}
}

void Callback_PrintPlayerStats_Finish(Database hSQL, DBResultSet hResultsScorePlace, const char[] szErr, any hDatapackUncasted) {
	DataPack hDatapack = view_as<DataPack>(hDatapackUncasted);
	hDatapack.Reset();
	int iClient = hDatapack.ReadCell();
	char szQueriedAuth[32];
	hDatapack.ReadString(szQueriedAuth, 32);
	DBResultSet hResults = hDatapack.ReadCell();
	CloseHandle(hDatapack);
	
	CStatsPrinter stdStatsPrinter;
	stdStatsPrinter.ReadScore(iClient, szQueriedAuth, hResults);
	CloseHandle(hResults);
	
	stdStatsPrinter.ReadPlace(hResultsScorePlace);
	stdStatsPrinter.Compute();
	stdStatsPrinter.Print();
}
