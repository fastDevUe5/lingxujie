#include "LXJPetMergeList.h"

#include "Engine/DataTable.h"
#include "LXJPetMergeListTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/PetMergeList.bin (LXJ-636). Rows are keyed by the decimal EntryId.
	const TCHAR* const GPetMergeListTablePath =
		TEXT("/Game/Data/DT_PetMergeList.DT_PetMergeList");

	UDataTable* GetPetMergeListTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetTitanRuleTable in LXJTitanRule.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GPetMergeListTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] PetMergeListTable: %s is missing; the pet merge list catalog stays empty until the table is imported"),
						GPetMergeListTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJPetMergeListDef MakePetMergeListDef(const FLXJPetMergeListRow& Row)
	{
		FLXJPetMergeListDef Def;
		Def.EntryId = Row.EntryId;
		Def.SourceName = Row.SourceName;
		Def.TargetItemId = Row.TargetItemId;
		Def.TargetName = Row.TargetName;
		Def.Value = Row.Value;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers (LXJItems.cpp, LXJMonsters.cpp, LXJTitanRule.cpp, LXJSiegeWarMapInfo.cpp,
	// LXJFullMoonRate.cpp, ...), whose anonymous-namespace helpers would collide.
	TArray<FLXJPetMergeListDef> BuildPetMergeListCatalog()
	{
		TArray<FLXJPetMergeListDef> Rows;
		UDataTable* Table = GetPetMergeListTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJPetMergeListRow> so the row struct is checked by
		// the engine. The row map order is not stable, so the catalog is sorted by ascending
		// EntryId (source order 3..137) to give All() a deterministic order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJPetMergeListRow* Row = Table->FindRow<FLXJPetMergeListRow>(
				Pair.Key, TEXT("LXJPetMergeLists.All"), false);
			if (Row)
			{
				Rows.Add(MakePetMergeListDef(*Row));
			}
		}
		Rows.Sort([](const FLXJPetMergeListDef& A, const FLXJPetMergeListDef& B)
		{
			return A.EntryId < B.EntryId;
		});
		return Rows;
	}

	/** All 114 client rows in ascending EntryId order. Built once, on first use, from DT_PetMergeList. */
	const TArray<FLXJPetMergeListDef>& PetMergeListCatalog()
	{
		static const TArray<FLXJPetMergeListDef> Rows = BuildPetMergeListCatalog();
		return Rows;
	}
}

const TArray<FLXJPetMergeListDef>& LXJPetMergeLists::All()
{
	return PetMergeListCatalog();
}

const FLXJPetMergeListDef* LXJPetMergeLists::FindByEntryId(int32 EntryId)
{
	for (const FLXJPetMergeListDef& Def : PetMergeListCatalog())
	{
		if (Def.EntryId == EntryId)
		{
			return &Def;
		}
	}
	return nullptr;
}
