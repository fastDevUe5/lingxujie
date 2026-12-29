#include "LXJTitanMixList.h"

#include "Engine/DataTable.h"
#include "LXJTitanMixListTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/TitanMixList.bin (LXJ-643).
	const TCHAR* const GTitanMixListTablePath =
		TEXT("/Game/Data/DT_TitanMixList.DT_TitanMixList");

	UDataTable* GetTitanMixListTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetTowerOfHonorInfoTable in LXJTowerOfHonorInfo.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GTitanMixListTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] TitanMixListTable: %s is missing; the titan mix list catalog stays empty until the table is imported"),
						GTitanMixListTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJTitanMixListDef MakeTitanMixListDef(const FName RowName,
		const FLXJTitanMixListRow& Row)
	{
		FLXJTitanMixListDef Def;
		Def.RowName = RowName.ToString();
		Def.EntryId = Row.EntryId;
		Def.BaseItemId = Row.BaseItemId;
		Def.BaseItemName = Row.BaseItemName;
		Def.BaseCount = Row.BaseCount;
		Def.ResultItemId = Row.ResultItemId;
		Def.ResultItemName = Row.ResultItemName;
		Def.ResultCount = Row.ResultCount;
		Def.Value6 = Row.Value6;
		Def.Value7 = Row.Value7;
		Def.MaterialCount = Row.MaterialCount;
		Def.Material1Id = Row.Material1Id;
		Def.Material1Name = Row.Material1Name;
		Def.Material1Qty = Row.Material1Qty;
		Def.Material2Id = Row.Material2Id;
		Def.Material2Name = Row.Material2Name;
		Def.Material2Qty = Row.Material2Qty;
		Def.Material3Id = Row.Material3Id;
		Def.Material3Name = Row.Material3Name;
		Def.Material3Qty = Row.Material3Qty;
		Def.Material4Id = Row.Material4Id;
		Def.Material4Name = Row.Material4Name;
		Def.Material4Qty = Row.Material4Qty;
		return Def;
	}

	TArray<FLXJTitanMixListDef> BuildTitanMixListCatalog()
	{
		TArray<FLXJTitanMixListDef> Rows;
		UDataTable* Table = GetTitanMixListTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h);
		// each row is read through FindRow<FLXJTitanMixListRow> so the row struct is checked by
		// the engine. The row map order is not stable, so the catalog is sorted by EntryId to
		// give All() the deterministic source order 1..1404.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJTitanMixListRow* Row = Table->FindRow<FLXJTitanMixListRow>(
				Pair.Key, TEXT("LXJTitanMixLists.All"), false);
			if (Row)
			{
				Rows.Add(MakeTitanMixListDef(Pair.Key, *Row));
			}
		}
		Rows.Sort([](const FLXJTitanMixListDef& A, const FLXJTitanMixListDef& B)
		{
			if (A.EntryId != B.EntryId)
			{
				return A.EntryId < B.EntryId;
			}
			return A.RowName.Compare(B.RowName, ESearchCase::CaseSensitive) < 0;
		});
		return Rows;
	}

	/** All 1404 client rows in EntryId order. */
	const TArray<FLXJTitanMixListDef>& TitanMixListCatalog()
	{
		static const TArray<FLXJTitanMixListDef> Rows = BuildTitanMixListCatalog();
		return Rows;
	}
}

const TArray<FLXJTitanMixListDef>& LXJTitanMixLists::All()
{
	return TitanMixListCatalog();
}

const FLXJTitanMixListDef* LXJTitanMixLists::FindByEntryId(int32 EntryId)
{
	for (const FLXJTitanMixListDef& Def : TitanMixListCatalog())
	{
		if (Def.EntryId == EntryId)
		{
			return &Def;
		}
	}
	return nullptr;
}
