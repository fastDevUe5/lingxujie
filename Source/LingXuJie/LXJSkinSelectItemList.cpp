#include "LXJSkinSelectItemList.h"

#include "Engine/DataTable.h"
#include "LXJSkinSelectItemListTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/SkinSelectItemList.bin (LXJ-651).
	const TCHAR* const GLXJSkinSelectItemListTablePath =
		TEXT("/Game/Data/DT_SkinSelectItemList.DT_SkinSelectItemList");

	UDataTable* LXJGetSkinSelectItemListTable()
	{
		// Same shape as LXJModList.cpp: a weak cache only avoids repeating the object lookup; a
		// collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GLXJSkinSelectItemListTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] SkinSelectItemListTable: %s is missing; the skin select item list catalog stays empty until the table is imported"),
						GLXJSkinSelectItemListTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJSkinSelectItemListDef LXJMakeSkinSelectItemListDef(const FLXJSkinSelectItemListRow& Row)
	{
		FLXJSkinSelectItemListDef Def;
		Def.Index = Row.Index;
		Def.SkinName = Row.SkinName;
		Def.LimitLevel = Row.LimitLevel;
		Def.EquipItem1 = Row.EquipItem1;
		Def.EquipItem2 = Row.EquipItem2;
		Def.EquipItem3 = Row.EquipItem3;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJSkinSelectItemListDef> LXJBuildSkinSelectItemListCatalog()
	{
		TArray<FLXJSkinSelectItemListDef> Rows;
		UDataTable* Table = LXJGetSkinSelectItemListTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJSkinSelectItemListRow>. The row map order is not stable, so the catalog
		// is sorted by Index to give All() the deterministic ascending source order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJSkinSelectItemListRow* Row = Table->FindRow<FLXJSkinSelectItemListRow>(
				Pair.Key, TEXT("LXJSkinSelectItemLists.All"), false);
			if (Row)
			{
				Rows.Add(LXJMakeSkinSelectItemListDef(*Row));
			}
		}
		Rows.Sort([](const FLXJSkinSelectItemListDef& A, const FLXJSkinSelectItemListDef& B)
		{
			return A.Index < B.Index;
		});
		return Rows;
	}
}

const TArray<FLXJSkinSelectItemListDef>& LXJSkinSelectItemLists::All()
{
	static const TArray<FLXJSkinSelectItemListDef> Catalog = LXJBuildSkinSelectItemListCatalog();
	return Catalog;
}

const FLXJSkinSelectItemListDef* LXJSkinSelectItemLists::FindByIndex(int32 Index)
{
	for (const FLXJSkinSelectItemListDef& Def : All())
	{
		if (Def.Index == Index)
		{
			return &Def;
		}
	}
	return nullptr;
}
