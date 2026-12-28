#include "LXJSuryunLevelChange.h"

#include "Engine/DataTable.h"
#include "LXJSuryunLevelChangeTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/SuryunLevelChange.bin (LXJ-635). Rows are keyed by the decimal EntryId.
	const TCHAR* const GSuryunLevelChangeTablePath =
		TEXT("/Game/Data/DT_SuryunLevelChange.DT_SuryunLevelChange");

	UDataTable* GetSuryunLevelChangeTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetTitanRuleTable in LXJTitanRule.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GSuryunLevelChangeTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] SuryunLevelChangeTable: %s is missing; the suryun level change catalog stays empty until the table is imported"),
						GSuryunLevelChangeTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJSuryunLevelChangeDef MakeSuryunLevelChangeDef(const FLXJSuryunLevelChangeRow& Row)
	{
		FLXJSuryunLevelChangeDef Def;
		Def.EntryId = Row.EntryId;
		Def.Value1 = Row.Value1;
		Def.Value2 = Row.Value2;
		Def.Value3 = Row.Value3;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers (LXJItems.cpp, LXJMonsters.cpp, LXJTitanRule.cpp, LXJSiegeWarMapInfo.cpp,
	// LXJFullMoonRate.cpp, ...), whose anonymous-namespace helpers would collide.
	TArray<FLXJSuryunLevelChangeDef> BuildSuryunLevelChangeCatalog()
	{
		TArray<FLXJSuryunLevelChangeDef> Rows;
		UDataTable* Table = GetSuryunLevelChangeTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJSuryunLevelChangeRow> so the row struct is checked
		// by the engine. The row map order is not stable, so the catalog is sorted by ascending
		// EntryId (source order 5..100) to give All() a deterministic order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJSuryunLevelChangeRow* Row = Table->FindRow<FLXJSuryunLevelChangeRow>(
				Pair.Key, TEXT("LXJSuryunLevelChanges.All"), false);
			if (Row)
			{
				Rows.Add(MakeSuryunLevelChangeDef(*Row));
			}
		}
		Rows.Sort([](const FLXJSuryunLevelChangeDef& A, const FLXJSuryunLevelChangeDef& B)
		{
			return A.EntryId < B.EntryId;
		});
		return Rows;
	}

	/** All 96 client rows in ascending EntryId order. Built once, on first use, from DT_SuryunLevelChange. */
	const TArray<FLXJSuryunLevelChangeDef>& SuryunLevelChangeCatalog()
	{
		static const TArray<FLXJSuryunLevelChangeDef> Rows = BuildSuryunLevelChangeCatalog();
		return Rows;
	}
}

const TArray<FLXJSuryunLevelChangeDef>& LXJSuryunLevelChanges::All()
{
	return SuryunLevelChangeCatalog();
}

const FLXJSuryunLevelChangeDef* LXJSuryunLevelChanges::FindByEntryId(int32 EntryId)
{
	for (const FLXJSuryunLevelChangeDef& Def : SuryunLevelChangeCatalog())
	{
		if (Def.EntryId == EntryId)
		{
			return &Def;
		}
	}
	return nullptr;
}
