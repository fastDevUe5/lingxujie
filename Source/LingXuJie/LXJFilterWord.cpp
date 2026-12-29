#include "LXJFilterWord.h"

#include "Engine/DataTable.h"
#include "LXJFilterWordTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/FilterWord.bin (LXJ-656).
	const TCHAR* const GLXJFilterWordTablePath =
		TEXT("/Game/Data/DT_FilterWord.DT_FilterWord");

	UDataTable* LXJGetLXJFilterWordTable()
	{
		// Same shape as LXJModList.cpp: a weak cache only avoids repeating the object lookup; a
		// collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GLXJFilterWordTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] FilterWordTable: %s is missing; the FilterWord catalog stays empty until the table is imported"),
						GLXJFilterWordTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJFilterWordDef LXJMakeLXJFilterWordDef(const FLXJFilterWordRow& Row)
	{
		FLXJFilterWordDef Def;
		Def.EntryIndex = Row.EntryIndex;
		Def.Word = Row.Word;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJFilterWordDef> LXJBuildLXJFilterWordCatalog()
	{
		TArray<FLXJFilterWordDef> Rows;
		UDataTable* Table = LXJGetLXJFilterWordTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJFilterWordRow>. The row map order is not stable, so the catalog is sorted by
		// EntryIndex to give All() the deterministic ascending source order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJFilterWordRow* Row = Table->FindRow<FLXJFilterWordRow>(
				Pair.Key, TEXT("LXJFilterWords.All"), false);
			if (Row)
			{
				Rows.Add(LXJMakeLXJFilterWordDef(*Row));
			}
		}
		Rows.Sort([](const FLXJFilterWordDef& A, const FLXJFilterWordDef& B)
		{
			return A.EntryIndex < B.EntryIndex;
		});
		return Rows;
	}
}

const TArray<FLXJFilterWordDef>& LXJFilterWords::All()
{
	static const TArray<FLXJFilterWordDef> Catalog = LXJBuildLXJFilterWordCatalog();
	return Catalog;
}

const FLXJFilterWordDef* LXJFilterWords::FindByEntryIndex(int32 EntryIndex)
{
	for (const FLXJFilterWordDef& Def : All())
	{
		if (Def.EntryIndex == EntryIndex)
		{
			return &Def;
		}
	}
	return nullptr;
}
