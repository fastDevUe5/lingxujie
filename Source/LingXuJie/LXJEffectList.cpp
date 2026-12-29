#include "LXJEffectList.h"

#include "Engine/DataTable.h"
#include "LXJEffectListTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/Client/EffectList.bin (LXJ-654).
	const TCHAR* const GLXJEffectListTablePath =
		TEXT("/Game/Data/DT_EffectList.DT_EffectList");

	UDataTable* LXJGetEffectListTable()
	{
		// Same shape as LXJModList.cpp: a weak cache only avoids repeating the object lookup; a
		// collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GLXJEffectListTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] EffectListTable: %s is missing; the EffectList catalog stays empty until the table is imported"),
						GLXJEffectListTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJEffectListDef LXJMakeEffectListDef(const FLXJEffectListRow& Row)
	{
		FLXJEffectListDef Def;
		Def.EntryIndex = Row.EntryIndex;
		Def.EffectFile = Row.EffectFile;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJEffectListDef> LXJBuildEffectListCatalog()
	{
		TArray<FLXJEffectListDef> Rows;
		UDataTable* Table = LXJGetEffectListTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJEffectListRow>. The row map order is not stable, so the catalog is sorted by
		// EntryIndex to give All() the deterministic ascending source order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJEffectListRow* Row = Table->FindRow<FLXJEffectListRow>(
				Pair.Key, TEXT("LXJEffectLists.All"), false);
			if (Row)
			{
				Rows.Add(LXJMakeEffectListDef(*Row));
			}
		}
		Rows.Sort([](const FLXJEffectListDef& A, const FLXJEffectListDef& B)
		{
			return A.EntryIndex < B.EntryIndex;
		});
		return Rows;
	}
}

const TArray<FLXJEffectListDef>& LXJEffectLists::All()
{
	static const TArray<FLXJEffectListDef> Catalog = LXJBuildEffectListCatalog();
	return Catalog;
}

const FLXJEffectListDef* LXJEffectLists::FindByEntryIndex(int32 EntryIndex)
{
	for (const FLXJEffectListDef& Def : All())
	{
		if (Def.EntryIndex == EntryIndex)
		{
			return &Def;
		}
	}
	return nullptr;
}
