#include "LXJTitanBreakList.h"

#include "Engine/DataTable.h"
#include "LXJTitanBreakListTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/TitanBreakList.bin (LXJ-649).
	const TCHAR* const GLXJTitanBreakListTablePath =
		TEXT("/Game/Data/DT_TitanBreakList.DT_TitanBreakList");

	UDataTable* LXJGetTitanBreakListTable()
	{
		// Same shape as LXJModList.cpp: a weak cache only avoids repeating the object lookup; a
		// collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GLXJTitanBreakListTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] TitanBreakListTable: %s is missing; the titan break list catalog stays empty until the table is imported"),
						GLXJTitanBreakListTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJTitanBreakListDef LXJMakeTitanBreakListDef(const FLXJTitanBreakListRow& Row)
	{
		FLXJTitanBreakListDef Def;
		Def.EntryIndex = Row.EntryIndex;
		Def.Value = Row.Value;
		return Def;
	}

	// Unique name: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJTitanBreakListDef> LXJBuildTitanBreakListCatalog()
	{
		TArray<FLXJTitanBreakListDef> Rows;
		UDataTable* Table = LXJGetTitanBreakListTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJTitanBreakListRow>. The row map order is not stable, so the catalog is
		// sorted by EntryIndex to give All() the deterministic ascending source order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJTitanBreakListRow* Row = Table->FindRow<FLXJTitanBreakListRow>(
				Pair.Key, TEXT("LXJTitanBreakLists.All"), false);
			if (Row)
			{
				Rows.Add(LXJMakeTitanBreakListDef(*Row));
			}
		}
		Rows.Sort([](const FLXJTitanBreakListDef& A, const FLXJTitanBreakListDef& B)
		{
			return A.EntryIndex < B.EntryIndex;
		});
		return Rows;
	}
}

const TArray<FLXJTitanBreakListDef>& LXJTitanBreakLists::All()
{
	static const TArray<FLXJTitanBreakListDef> Catalog = LXJBuildTitanBreakListCatalog();
	return Catalog;
}

const FLXJTitanBreakListDef* LXJTitanBreakLists::FindByIndex(int32 EntryIndex)
{
	for (const FLXJTitanBreakListDef& Def : All())
	{
		if (Def.EntryIndex == EntryIndex)
		{
			return &Def;
		}
	}
	return nullptr;
}
