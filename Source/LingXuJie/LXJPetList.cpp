#include "LXJPetList.h"

#include "Engine/DataTable.h"
#include "LXJPetListTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/PetList.bin (LXJ-637). Rows are keyed by the decimal EntryId.
	const TCHAR* const GPetListTablePath =
		TEXT("/Game/Data/DT_PetList.DT_PetList");

	UDataTable* GetPetListTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetTitanRuleTable in LXJTitanRule.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GPetListTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] PetListTable: %s is missing; the pet list catalog stays empty until the table is imported"),
						GPetListTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJPetListDef MakePetListDef(const FLXJPetListRow& Row)
	{
		FLXJPetListDef Def;
		Def.EntryId = Row.EntryId;
		Def.DisplayName = Row.DisplayName;
		Def.Grade = Row.Grade;
		Def.ChxName1 = Row.ChxName1;
		Def.ChxName2 = Row.ChxName2;
		Def.ChxName3 = Row.ChxName3;
		Def.DieEffect1 = Row.DieEffect1;
		Def.DieEffect2 = Row.DieEffect2;
		Def.DieEffect3 = Row.DieEffect3;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers (LXJItems.cpp, LXJMonsters.cpp, LXJTitanRule.cpp, LXJSiegeWarMapInfo.cpp,
	// LXJFullMoonRate.cpp, ...), whose anonymous-namespace helpers would collide.
	TArray<FLXJPetListDef> BuildPetListCatalog()
	{
		TArray<FLXJPetListDef> Rows;
		UDataTable* Table = GetPetListTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJPetListRow> so the row struct is checked by the
		// engine. The row map order is not stable, so the catalog is sorted by ascending
		// EntryId (source order 1..138) to give All() a deterministic order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJPetListRow* Row = Table->FindRow<FLXJPetListRow>(
				Pair.Key, TEXT("LXJPetLists.All"), false);
			if (Row)
			{
				Rows.Add(MakePetListDef(*Row));
			}
		}
		Rows.Sort([](const FLXJPetListDef& A, const FLXJPetListDef& B)
		{
			return A.EntryId < B.EntryId;
		});
		return Rows;
	}

	/** All 138 client rows in ascending EntryId order. Built once, on first use, from DT_PetList. */
	const TArray<FLXJPetListDef>& PetListCatalog()
	{
		static const TArray<FLXJPetListDef> Rows = BuildPetListCatalog();
		return Rows;
	}
}

const TArray<FLXJPetListDef>& LXJPetLists::All()
{
	return PetListCatalog();
}

const FLXJPetListDef* LXJPetLists::FindByEntryId(int32 EntryId)
{
	for (const FLXJPetListDef& Def : PetListCatalog())
	{
		if (Def.EntryId == EntryId)
		{
			return &Def;
		}
	}
	return nullptr;
}
