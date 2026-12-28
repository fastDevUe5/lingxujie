#include "LXJPetBuffList.h"

#include "Engine/DataTable.h"
#include "LXJPetBuffListTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/PetBuffList.bin (LXJ-623).  Rows are keyed by the decimal EntryId.
	const TCHAR* const GPetBuffListTablePath = TEXT("/Game/Data/DT_PetBuffList.DT_PetBuffList");

	UDataTable* GetPetBuffListTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetItemReinforceListTable in LXJItemReinforces.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GPetBuffListTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] PetBuffListTable: %s is missing; the pet buff list stays empty until the table is imported"),
						GPetBuffListTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJPetBuffListDef MakePetBuffListDef(const FLXJPetBuffListRow& Row)
	{
		FLXJPetBuffListDef Def;
		Def.EntryId = Row.EntryId;
		Def.EntryIdCopy = Row.EntryIdCopy;
		Def.GroupId = Row.GroupId;
		Def.Value1 = Row.Value1;
		Def.Value2 = Row.Value2;
		Def.Flag = Row.Flag;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as LXJItems.cpp /
	// LXJMonsters.cpp / LXJMonsterInMap.cpp / LXJSkills.cpp / LXJPreLoad.cpp /
	// LXJJobSkillList.cpp / LXJTitanRule.cpp / LXJTitanUpgrades.cpp / LXJTitanPartsKind.cpp /
	// LXJSkillOptions.cpp / LXJItemBreaks.cpp / LXJItemReinforces.cpp, whose anonymous-namespace
	// helpers would collide.
	TArray<FLXJPetBuffListDef> BuildPetBuffListCatalog()
	{
		TArray<FLXJPetBuffListDef> Rows;
		UDataTable* Table = GetPetBuffListTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJPetBuffListRow> so the row struct is checked by
		// the engine.  The row map order is not stable, so the catalog is sorted by EntryId to
		// give All() a deterministic order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJPetBuffListRow* Row = Table->FindRow<FLXJPetBuffListRow>(Pair.Key, TEXT("LXJPetBuffList.All"), false);
			if (Row)
			{
				Rows.Add(MakePetBuffListDef(*Row));
			}
		}
		Rows.Sort([](const FLXJPetBuffListDef& A, const FLXJPetBuffListDef& B)
		{
			return A.EntryId < B.EntryId;
		});
		return Rows;
	}

	/** All 564 client rows, sorted by EntryId. Built once, on first use, from DT_PetBuffList. */
	const TArray<FLXJPetBuffListDef>& PetBuffListCatalog()
	{
		static const TArray<FLXJPetBuffListDef> Rows = BuildPetBuffListCatalog();
		return Rows;
	}
}

const TArray<FLXJPetBuffListDef>& LXJPetBuffList::All()
{
	return PetBuffListCatalog();
}

const FLXJPetBuffListDef* LXJPetBuffList::FindByEntryId(int32 EntryId)
{
	for (const FLXJPetBuffListDef& Def : PetBuffListCatalog())
	{
		if (Def.EntryId == EntryId)
		{
			return &Def;
		}
	}
	return nullptr;
}
