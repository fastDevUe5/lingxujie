#include "LXJDealCashItems.h"

#include "Engine/DataTable.h"
#include "LXJDealCashItemTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/DealCashItem_N.bin (LXJ-617).  Rows are keyed by the decimal CashID.
	const TCHAR* const GDealCashItemTablePath = TEXT("/Game/Data/DT_DealCashItem.DT_DealCashItem");

	UDataTable* GetDealCashItemTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetPreLoadTable in LXJPreLoad.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GDealCashItemTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] DealCashItemTable: %s is missing; the cash shop entries stay empty until the table is imported"),
						GDealCashItemTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJDealCashItemDef MakeDealCashItemDef(const FLXJDealCashItemRow& Row)
	{
		FLXJDealCashItemDef Def;
		Def.CashId = Row.CashId;
		Def.TabIndex = Row.TabIndex;
		Def.TabName = Row.TabName;
		Def.Pos = Row.Pos;
		Def.ItemIdx = Row.ItemIdx;
		Def.Count = Row.Count;
		Def.NameLine1 = Row.NameLine1;
		Def.NameLine2 = Row.NameLine2;
		Def.CashPrice = Row.CashPrice;
		Def.CouponPrice = Row.CouponPrice;
		Def.OriginalPrice = Row.OriginalPrice;
		Def.BuyRight = Row.BuyRight;
		Def.LimitKind = Row.LimitKind;
		Def.LimitCount = Row.LimitCount;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as LXJItems.cpp /
	// LXJMonsters.cpp / LXJMonsterInMap.cpp / LXJSkills.cpp / LXJPreLoad.cpp /
	// LXJJobSkillList.cpp / LXJTitanRule.cpp / LXJItemRareOptionInfo.cpp / LXJSkillTree.cpp,
	// whose anonymous-namespace helpers would collide.
	TArray<FLXJDealCashItemDef> BuildDealCashItemCatalog()
	{
		TArray<FLXJDealCashItemDef> Entries;
		UDataTable* Table = GetDealCashItemTable();
		if (!Table)
		{
			return Entries;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJDealCashItemRow> so the row struct is checked by the
		// engine.  The row map order is not stable, so the catalog is sorted by (TabIndex, Pos)
		// (with CashId as the final tie-breaker) to give All() a deterministic tab layout order
		// that matches the source file's block order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJDealCashItemRow* Row = Table->FindRow<FLXJDealCashItemRow>(Pair.Key, TEXT("LXJDealCashItems.All"), false);
			if (Row)
			{
				Entries.Add(MakeDealCashItemDef(*Row));
			}
		}
		Entries.Sort([](const FLXJDealCashItemDef& A, const FLXJDealCashItemDef& B)
		{
			if (A.TabIndex != B.TabIndex)
			{
				return A.TabIndex < B.TabIndex;
			}
			if (A.Pos != B.Pos)
			{
				return A.Pos < B.Pos;
			}
			return A.CashId < B.CashId;
		});
		return Entries;
	}

	/** All 368 client rows, sorted by (TabIndex, Pos). Built once, on first use, from DT_DealCashItem. */
	const TArray<FLXJDealCashItemDef>& DealCashItemCatalog()
	{
		static const TArray<FLXJDealCashItemDef> Entries = BuildDealCashItemCatalog();
		return Entries;
	}
}

const TArray<FLXJDealCashItemDef>& LXJDealCashItems::All()
{
	return DealCashItemCatalog();
}

const FLXJDealCashItemDef* LXJDealCashItems::FindByCashId(int32 CashId)
{
	for (const FLXJDealCashItemDef& Entry : DealCashItemCatalog())
	{
		if (Entry.CashId == CashId)
		{
			return &Entry;
		}
	}
	return nullptr;
}

const FLXJDealCashItemDef* LXJDealCashItems::FindByTabAndPos(int32 TabIndex, int32 Pos)
{
	for (const FLXJDealCashItemDef& Entry : DealCashItemCatalog())
	{
		if (Entry.TabIndex == TabIndex && Entry.Pos == Pos)
		{
			return &Entry;
		}
	}
	return nullptr;
}
