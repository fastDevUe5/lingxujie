#include "LXJSFList.h"

#include "Engine/DataTable.h"
#include "LXJSFListTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/Client/SFList.bin (LXJ-655).
	const TCHAR* const GLXJSFListTablePath =
		TEXT("/Game/Data/DT_SFList.DT_SFList");

	UDataTable* LXJGetSFListTable()
	{
		// Same shape as LXJModList.cpp: a weak cache only avoids repeating the object lookup; a
		// collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GLXJSFListTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] SFListTable: %s is missing; the SFList catalog stays empty until the table is imported"),
						GLXJSFListTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJSFListDef LXJMakeSFListDef(const FLXJSFListRow& Row)
	{
		FLXJSFListDef Def;
		Def.EntryIndex = Row.EntryIndex;
		Def.Value1 = Row.Value1;
		Def.Value2 = Row.Value2;
		Def.Value3 = Row.Value3;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJSFListDef> LXJBuildSFListCatalog()
	{
		TArray<FLXJSFListDef> Rows;
		UDataTable* Table = LXJGetSFListTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJSFListRow>. The row map order is not stable, so the catalog is sorted by
		// EntryIndex to give All() the deterministic ascending source order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJSFListRow* Row = Table->FindRow<FLXJSFListRow>(
				Pair.Key, TEXT("LXJSFLists.All"), false);
			if (Row)
			{
				Rows.Add(LXJMakeSFListDef(*Row));
			}
		}
		Rows.Sort([](const FLXJSFListDef& A, const FLXJSFListDef& B)
		{
			return A.EntryIndex < B.EntryIndex;
		});
		return Rows;
	}
}

const TArray<FLXJSFListDef>& LXJSFLists::All()
{
	static const TArray<FLXJSFListDef> Catalog = LXJBuildSFListCatalog();
	return Catalog;
}

const FLXJSFListDef* LXJSFLists::FindByEntryIndex(int32 EntryIndex)
{
	for (const FLXJSFListDef& Def : All())
	{
		if (Def.EntryIndex == EntryIndex)
		{
			return &Def;
		}
	}
	return nullptr;
}
