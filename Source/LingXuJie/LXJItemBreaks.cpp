#include "LXJItemBreaks.h"

#include "Engine/DataTable.h"
#include "LXJItemBreakTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/itembreak.bin (LXJ-621).  Rows are keyed by the decimal ItemId.
	const TCHAR* const GItemBreakTablePath = TEXT("/Game/Data/DT_ItemBreak.DT_ItemBreak");

	UDataTable* GetItemBreakTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetTitanRuleTable in LXJTitanRule.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GItemBreakTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] ItemBreakTable: %s is missing; the item break list stays empty until the table is imported"),
						GItemBreakTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJItemBreakDef MakeItemBreakDef(const FLXJItemBreakRow& Row)
	{
		FLXJItemBreakDef Def;
		Def.ItemId = Row.ItemId;
		Def.Kind = Row.Kind;
		Def.Amount = Row.Amount;
		Def.TargetItemId = Row.TargetItemId;
		Def.TargetAmount = Row.TargetAmount;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as LXJItems.cpp /
	// LXJMonsters.cpp / LXJMonsterInMap.cpp / LXJSkills.cpp / LXJPreLoad.cpp /
	// LXJJobSkillList.cpp / LXJTitanRule.cpp / LXJTitanUpgrades.cpp / LXJTitanPartsKind.cpp /
	// LXJSkillOptions.cpp, whose anonymous-namespace helpers would collide.
	TArray<FLXJItemBreakDef> BuildItemBreakCatalog()
	{
		TArray<FLXJItemBreakDef> Breaks;
		UDataTable* Table = GetItemBreakTable();
		if (!Table)
		{
			return Breaks;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJItemBreakRow> so the row struct is checked by the
		// engine.  The row map order is not stable, so the catalog is sorted by ItemId to give
		// All() a deterministic order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJItemBreakRow* Row = Table->FindRow<FLXJItemBreakRow>(Pair.Key, TEXT("LXJItemBreaks.All"), false);
			if (Row)
			{
				Breaks.Add(MakeItemBreakDef(*Row));
			}
		}
		Breaks.Sort([](const FLXJItemBreakDef& A, const FLXJItemBreakDef& B)
		{
			return A.ItemId < B.ItemId;
		});
		return Breaks;
	}

	/** All 204 client rows, sorted by ItemId. Built once, on first use, from DT_ItemBreak. */
	const TArray<FLXJItemBreakDef>& ItemBreakCatalog()
	{
		static const TArray<FLXJItemBreakDef> Breaks = BuildItemBreakCatalog();
		return Breaks;
	}
}

const TArray<FLXJItemBreakDef>& LXJItemBreaks::All()
{
	return ItemBreakCatalog();
}

const FLXJItemBreakDef* LXJItemBreaks::FindByItemId(int32 ItemId)
{
	for (const FLXJItemBreakDef& Def : ItemBreakCatalog())
	{
		if (Def.ItemId == ItemId)
		{
			return &Def;
		}
	}
	return nullptr;
}

TArray<FLXJItemBreakDef> LXJItemBreaks::FindByTargetItemId(int32 TargetItemId)
{
	TArray<FLXJItemBreakDef> Breaks;
	for (const FLXJItemBreakDef& Def : ItemBreakCatalog())
	{
		if (Def.TargetItemId == TargetItemId)
		{
			Breaks.Add(Def);
		}
	}
	return Breaks;
}
