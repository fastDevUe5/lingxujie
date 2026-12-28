#include "LXJItemReinforces.h"

#include "Engine/DataTable.h"
#include "LXJItemReinforceListTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/itemReinforceList.bin (LXJ-622).  Rows are keyed by the decimal ItemId.
	const TCHAR* const GItemReinforceListTablePath = TEXT("/Game/Data/DT_ItemReinforceList.DT_ItemReinforceList");

	UDataTable* GetItemReinforceListTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetItemBreakTable in LXJItemBreaks.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GItemReinforceListTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] ItemReinforceListTable: %s is missing; the item reinforce list stays empty until the table is imported"),
						GItemReinforceListTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJItemReinforceListDef MakeItemReinforceListDef(const FLXJItemReinforceListRow& Row)
	{
		FLXJItemReinforceListDef Def;
		Def.ItemId = Row.ItemId;
		Def.Code = Row.Code;
		Def.Value1 = Row.Value1;
		Def.Value2 = Row.Value2;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as LXJItems.cpp /
	// LXJMonsters.cpp / LXJMonsterInMap.cpp / LXJSkills.cpp / LXJPreLoad.cpp /
	// LXJJobSkillList.cpp / LXJTitanRule.cpp / LXJTitanUpgrades.cpp / LXJTitanPartsKind.cpp /
	// LXJSkillOptions.cpp / LXJItemBreaks.cpp, whose anonymous-namespace helpers would collide.
	TArray<FLXJItemReinforceListDef> BuildItemReinforceListCatalog()
	{
		TArray<FLXJItemReinforceListDef> Rows;
		UDataTable* Table = GetItemReinforceListTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJItemReinforceListRow> so the row struct is checked
		// by the engine.  The row map order is not stable, so the catalog is sorted by ItemId to
		// give All() a deterministic order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJItemReinforceListRow* Row = Table->FindRow<FLXJItemReinforceListRow>(Pair.Key, TEXT("LXJItemReinforces.All"), false);
			if (Row)
			{
				Rows.Add(MakeItemReinforceListDef(*Row));
			}
		}
		Rows.Sort([](const FLXJItemReinforceListDef& A, const FLXJItemReinforceListDef& B)
		{
			return A.ItemId < B.ItemId;
		});
		return Rows;
	}

	/** All 40 client rows, sorted by ItemId. Built once, on first use, from DT_ItemReinforceList. */
	const TArray<FLXJItemReinforceListDef>& ItemReinforceListCatalog()
	{
		static const TArray<FLXJItemReinforceListDef> Rows = BuildItemReinforceListCatalog();
		return Rows;
	}
}

const TArray<FLXJItemReinforceListDef>& LXJItemReinforces::All()
{
	return ItemReinforceListCatalog();
}

const FLXJItemReinforceListDef* LXJItemReinforces::FindByItemId(int32 ItemId)
{
	for (const FLXJItemReinforceListDef& Def : ItemReinforceListCatalog())
	{
		if (Def.ItemId == ItemId)
		{
			return &Def;
		}
	}
	return nullptr;
}
