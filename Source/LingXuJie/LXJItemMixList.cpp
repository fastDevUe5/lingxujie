#include "LXJItemMixList.h"

#include "Engine/DataTable.h"
#include "LXJItemMixListTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/ItemMixList.bin (LXJ-644).
	const TCHAR* const GItemMixListTablePath =
		TEXT("/Game/Data/DT_ItemMixList.DT_ItemMixList");

	UDataTable* GetItemMixListTable()
	{
		// Same shape as GetTitanMixListTable in LXJTitanMixList.cpp: a weak cache only avoids
		// repeating the object lookup; a collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GItemMixListTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] ItemMixListTable: %s is missing; the item mix list catalog stays empty until the table is imported"),
						GItemMixListTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJItemMixListDef MakeItemMixListDef(const FName RowName,
		const FLXJItemMixListRow& Row)
	{
		FLXJItemMixListDef Def;
		Def.RowName = RowName.ToString();
		Def.EntryId = Row.EntryId;
		Def.BaseItemId = Row.BaseItemId;
		Def.Flag1 = Row.Flag1;
		Def.BaseItemName = Row.BaseItemName;
		Def.BaseCount = Row.BaseCount;
		Def.ResultItemId = Row.ResultItemId;
		Def.ResultItemName = Row.ResultItemName;
		Def.ResultCount = Row.ResultCount;
		Def.Value7 = Row.Value7;
		Def.Value8 = Row.Value8;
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
		Def.Material5Id = Row.Material5Id;
		Def.Material5Name = Row.Material5Name;
		Def.Material5Qty = Row.Material5Qty;
		Def.Material6Id = Row.Material6Id;
		Def.Material6Name = Row.Material6Name;
		Def.Material6Qty = Row.Material6Qty;
		return Def;
	}

	TArray<FLXJItemMixListDef> BuildItemMixListCatalog()
	{
		TArray<FLXJItemMixListDef> Rows;
		UDataTable* Table = GetItemMixListTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h);
		// each row is read through FindRow<FLXJItemMixListRow> so the row struct is checked by
		// the engine. The row map order is not stable, so the catalog is sorted by EntryId to
		// give All() the deterministic source order 1..65312.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJItemMixListRow* Row = Table->FindRow<FLXJItemMixListRow>(
				Pair.Key, TEXT("LXJItemMixLists.All"), false);
			if (Row)
			{
				Rows.Add(MakeItemMixListDef(Pair.Key, *Row));
			}
		}
		Rows.Sort([](const FLXJItemMixListDef& A, const FLXJItemMixListDef& B)
		{
			if (A.EntryId != B.EntryId)
			{
				return A.EntryId < B.EntryId;
			}
			return A.RowName.Compare(B.RowName, ESearchCase::CaseSensitive) < 0;
		});
		return Rows;
	}

	/** All 65312 client rows in EntryId order. */
	const TArray<FLXJItemMixListDef>& ItemMixListCatalog()
	{
		static const TArray<FLXJItemMixListDef> Rows = BuildItemMixListCatalog();
		return Rows;
	}
}

const TArray<FLXJItemMixListDef>& LXJItemMixLists::All()
{
	return ItemMixListCatalog();
}

const FLXJItemMixListDef* LXJItemMixLists::FindByEntryId(int32 EntryId)
{
	for (const FLXJItemMixListDef& Def : ItemMixListCatalog())
	{
		if (Def.EntryId == EntryId)
		{
			return &Def;
		}
	}
	return nullptr;
}
