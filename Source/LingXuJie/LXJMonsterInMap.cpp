#include "LXJMonsterInMap.h"

#include "Engine/DataTable.h"
#include "LXJMonsterInMapTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Client/MonsterInfoInMap.bin (LXJ-610).  Rows are keyed by the decimal map id.
	const TCHAR* const GMonsterInMapTablePath = TEXT("/Game/Data/DT_MonsterInMap.DT_MonsterInMap");

	UDataTable* GetMonsterInMapTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetMonsterTable in LXJMonsters.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GMonsterInMapTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] MonsterInMapTable: %s is missing; per-map monster info stays empty until the table is imported"),
						GMonsterInMapTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJMonsterInMapDef MakeMonsterInMapDef(const FLXJMonsterInMapRow& Row)
	{
		FLXJMonsterInMapDef Def;
		Def.MapId = Row.MapId;
		Def.MapName = Row.MapName;
		Def.RangeMin = Row.RangeMin;
		Def.RangeMax = Row.RangeMax;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as LXJMonsters.cpp /
	// LXJItems.cpp, whose anonymous-namespace BuildCatalog/Catalog would collide with these.
	TArray<FLXJMonsterInMapDef> BuildMonsterInMapCatalog()
	{
		TArray<FLXJMonsterInMapDef> Maps;
		UDataTable* Table = GetMonsterInMapTable();
		if (!Table)
		{
			return Maps;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJMonsterInMapRow> so the row struct is checked by the engine.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJMonsterInMapRow* Row = Table->FindRow<FLXJMonsterInMapRow>(Pair.Key, TEXT("LXJMonsterInMap.All"), false);
			if (Row)
			{
				Maps.Add(MakeMonsterInMapDef(*Row));
			}
		}
		Maps.Sort([](const FLXJMonsterInMapDef& A, const FLXJMonsterInMapDef& B)
		{
			return A.MapId < B.MapId;
		});
		return Maps;
	}

	/** The whole catalog. Built once, on first use, from DT_MonsterInMap. */
	const TArray<FLXJMonsterInMapDef>& MonsterInMapCatalog()
	{
		static const TArray<FLXJMonsterInMapDef> Maps = BuildMonsterInMapCatalog();
		return Maps;
	}
}

const TArray<FLXJMonsterInMapDef>& LXJMonsterInMap::All()
{
	return MonsterInMapCatalog();
}

const FLXJMonsterInMapDef* LXJMonsterInMap::FindMap(int32 MapId)
{
	for (const FLXJMonsterInMapDef& Map : MonsterInMapCatalog())
	{
		if (Map.MapId == MapId)
		{
			return &Map;
		}
	}
	return nullptr;
}
