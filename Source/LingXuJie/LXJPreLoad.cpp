#include "LXJPreLoad.h"

#include "Engine/DataTable.h"
#include "LXJPreLoadTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Client/PreLoadData.bin #MAPNUM lines (LXJ-612).  Rows are keyed by the decimal map id.
	const TCHAR* const GPreLoadTablePath = TEXT("/Game/Data/DT_PreLoad.DT_PreLoad");

	UDataTable* GetPreLoadTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetSkillTable in LXJSkills.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GPreLoadTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] PreLoadTable: %s is missing; the preload list stays empty until the table is imported"),
						GPreLoadTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJPreLoadDef MakePreLoadDef(const FLXJPreLoadRow& Row)
	{
		FLXJPreLoadDef Def;
		Def.MapId = Row.MapId;
		Def.MonsterCount = Row.MonsterCount;
		TArray<FString> Parts;
		Row.MonsterIds.ParseIntoArray(Parts, TEXT(" "), true);
		Def.MonsterIds.Reserve(Parts.Num());
		for (const FString& Part : Parts)
		{
			Def.MonsterIds.Add(FCString::Atoi(*Part));
		}
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as LXJItems.cpp /
	// LXJMonsters.cpp / LXJMonsterInMap.cpp / LXJSkills.cpp, whose anonymous-namespace helpers
	// would collide.
	TArray<FLXJPreLoadDef> BuildPreLoadCatalog()
	{
		TArray<FLXJPreLoadDef> Maps;
		UDataTable* Table = GetPreLoadTable();
		if (!Table)
		{
			return Maps;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJPreLoadRow> so the row struct is checked by the engine.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJPreLoadRow* Row = Table->FindRow<FLXJPreLoadRow>(Pair.Key, TEXT("LXJPreLoad.All"), false);
			if (Row)
			{
				Maps.Add(MakePreLoadDef(*Row));
			}
		}
		Maps.Sort([](const FLXJPreLoadDef& A, const FLXJPreLoadDef& B)
		{
			return A.MapId < B.MapId;
		});
		return Maps;
	}

	/** All 15 #MAPNUM rows. Built once, on first use, from DT_PreLoad. */
	const TArray<FLXJPreLoadDef>& PreLoadCatalog()
	{
		static const TArray<FLXJPreLoadDef> Maps = BuildPreLoadCatalog();
		return Maps;
	}
}

const TArray<FLXJPreLoadDef>& LXJPreLoad::All()
{
	return PreLoadCatalog();
}

const FLXJPreLoadDef* LXJPreLoad::FindMap(int32 MapId)
{
	for (const FLXJPreLoadDef& Map : PreLoadCatalog())
	{
		if (Map.MapId == MapId)
		{
			return &Map;
		}
	}
	return nullptr;
}
