#include "LXJSuryunMonster.h"

#include "Engine/DataTable.h"
#include "LXJSuryunMonsterTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/SuryunMonster.bin (LXJ-634). Rows are keyed by the decimal EntryId.
	const TCHAR* const GSuryunMonsterTablePath =
		TEXT("/Game/Data/DT_SuryunMonster.DT_SuryunMonster");

	UDataTable* GetSuryunMonsterTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetTitanRuleTable in LXJTitanRule.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GSuryunMonsterTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] SuryunMonsterTable: %s is missing; the suryun monster catalog stays empty until the table is imported"),
						GSuryunMonsterTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJSuryunMonsterDef MakeSuryunMonsterDef(const FLXJSuryunMonsterRow& Row)
	{
		FLXJSuryunMonsterDef Def;
		Def.EntryId = Row.EntryId;
		Def.Slot1MonsterId = Row.Slot1MonsterId;
		Def.Slot1AuxA = Row.Slot1AuxA;
		Def.Slot1AuxB = Row.Slot1AuxB;
		Def.Slot2MonsterId = Row.Slot2MonsterId;
		Def.Slot2AuxA = Row.Slot2AuxA;
		Def.Slot2AuxB = Row.Slot2AuxB;
		Def.Slot3MonsterId = Row.Slot3MonsterId;
		Def.Slot3AuxA = Row.Slot3AuxA;
		Def.Slot3AuxB = Row.Slot3AuxB;
		Def.Slot4MonsterId = Row.Slot4MonsterId;
		Def.Slot4AuxA = Row.Slot4AuxA;
		Def.Slot4AuxB = Row.Slot4AuxB;
		Def.Slot5MonsterId = Row.Slot5MonsterId;
		Def.Slot5AuxA = Row.Slot5AuxA;
		Def.Slot5AuxB = Row.Slot5AuxB;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers (LXJItems.cpp, LXJMonsters.cpp, LXJTitanRule.cpp, LXJSiegeWarMapInfo.cpp,
	// LXJFullMoonRate.cpp, ...), whose anonymous-namespace helpers would collide.
	TArray<FLXJSuryunMonsterDef> BuildSuryunMonsterCatalog()
	{
		TArray<FLXJSuryunMonsterDef> Rows;
		UDataTable* Table = GetSuryunMonsterTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJSuryunMonsterRow> so the row struct is checked
		// by the engine. The row map order is not stable, so the catalog is sorted by ascending
		// EntryId (source order 1..100) to give All() a deterministic order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJSuryunMonsterRow* Row = Table->FindRow<FLXJSuryunMonsterRow>(
				Pair.Key, TEXT("LXJSuryunMonsters.All"), false);
			if (Row)
			{
				Rows.Add(MakeSuryunMonsterDef(*Row));
			}
		}
		Rows.Sort([](const FLXJSuryunMonsterDef& A, const FLXJSuryunMonsterDef& B)
		{
			return A.EntryId < B.EntryId;
		});
		return Rows;
	}

	/** All 100 client rows in ascending EntryId order. Built once, on first use, from DT_SuryunMonster. */
	const TArray<FLXJSuryunMonsterDef>& SuryunMonsterCatalog()
	{
		static const TArray<FLXJSuryunMonsterDef> Rows = BuildSuryunMonsterCatalog();
		return Rows;
	}
}

const TArray<FLXJSuryunMonsterDef>& LXJSuryunMonsters::All()
{
	return SuryunMonsterCatalog();
}

const FLXJSuryunMonsterDef* LXJSuryunMonsters::FindByEntryId(int32 EntryId)
{
	for (const FLXJSuryunMonsterDef& Def : SuryunMonsterCatalog())
	{
		if (Def.EntryId == EntryId)
		{
			return &Def;
		}
	}
	return nullptr;
}
