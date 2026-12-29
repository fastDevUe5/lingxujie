#include "LXJSMonsterList.h"

#include "Engine/DataTable.h"
#include "LXJSMonsterListTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/SMonsterList.bin (LXJ-650).
	const TCHAR* const GLXJSMonsterListTablePath =
		TEXT("/Game/Data/DT_SMonsterList.DT_SMonsterList");

	UDataTable* LXJGetSMonsterListTable()
	{
		// Same shape as LXJModList.cpp: a weak cache only avoids repeating the object lookup; a
		// collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GLXJSMonsterListTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] SMonsterListTable: %s is missing; the smonster list catalog stays empty until the table is imported"),
						GLXJSMonsterListTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJSMonsterListDef LXJMakeSMonsterListDef(const FLXJSMonsterListRow& Row)
	{
		FLXJSMonsterListDef Def;
		Def.EntryIndex = Row.EntryIndex;
		Def.LeadingValue = Row.LeadingValue;
		Def.FileName = Row.FileName;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJSMonsterListDef> LXJBuildSMonsterListCatalog()
	{
		TArray<FLXJSMonsterListDef> Rows;
		UDataTable* Table = LXJGetSMonsterListTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJSMonsterListRow>. The row map order is not stable, so the catalog is
		// sorted by EntryIndex to give All() the deterministic ascending source order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJSMonsterListRow* Row = Table->FindRow<FLXJSMonsterListRow>(
				Pair.Key, TEXT("LXJSMonsterLists.All"), false);
			if (Row)
			{
				Rows.Add(LXJMakeSMonsterListDef(*Row));
			}
		}
		Rows.Sort([](const FLXJSMonsterListDef& A, const FLXJSMonsterListDef& B)
		{
			return A.EntryIndex < B.EntryIndex;
		});
		return Rows;
	}
}

const TArray<FLXJSMonsterListDef>& LXJSMonsterLists::All()
{
	static const TArray<FLXJSMonsterListDef> Catalog = LXJBuildSMonsterListCatalog();
	return Catalog;
}

const FLXJSMonsterListDef* LXJSMonsterLists::FindByEntryIndex(int32 EntryIndex)
{
	for (const FLXJSMonsterListDef& Def : All())
	{
		if (Def.EntryIndex == EntryIndex)
		{
			return &Def;
		}
	}
	return nullptr;
}
