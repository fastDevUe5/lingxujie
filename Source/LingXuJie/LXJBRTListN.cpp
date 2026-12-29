#include "LXJBRTListN.h"

#include "Engine/DataTable.h"
#include "LXJBRTListNTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/Client/BRTList_N.bin (LXJ-653).
	const TCHAR* const GLXJBRTListNTablePath =
		TEXT("/Game/Data/DT_BRTList_N.DT_BRTList_N");

	UDataTable* LXJGetBRTListNTable()
	{
		// Same shape as LXJModList.cpp: a weak cache only avoids repeating the object lookup; a
		// collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GLXJBRTListNTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] BRTListNTable: %s is missing; the BRTList_N catalog stays empty until the table is imported"),
						GLXJBRTListNTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJBRTListNDef LXJMakeBRTListNDef(const FLXJBRTListNRow& Row)
	{
		FLXJBRTListNDef Def;
		Def.EntryIndex = Row.EntryIndex;
		Def.Label = Row.Label;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJBRTListNDef> LXJBuildBRTListNCatalog()
	{
		TArray<FLXJBRTListNDef> Rows;
		UDataTable* Table = LXJGetBRTListNTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJBRTListNRow>. The row map order is not stable, so the catalog
		// is sorted by EntryIndex to give All() the deterministic ascending source order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJBRTListNRow* Row = Table->FindRow<FLXJBRTListNRow>(
				Pair.Key, TEXT("LXJBRTListN.All"), false);
			if (Row)
			{
				Rows.Add(LXJMakeBRTListNDef(*Row));
			}
		}
		Rows.Sort([](const FLXJBRTListNDef& A, const FLXJBRTListNDef& B)
		{
			return A.EntryIndex < B.EntryIndex;
		});
		return Rows;
	}
}

const TArray<FLXJBRTListNDef>& LXJBRTListN::All()
{
	static const TArray<FLXJBRTListNDef> Catalog = LXJBuildBRTListNCatalog();
	return Catalog;
}

const FLXJBRTListNDef* LXJBRTListN::FindByEntryIndex(int32 EntryIndex)
{
	for (const FLXJBRTListNDef& Def : All())
	{
		if (Def.EntryIndex == EntryIndex)
		{
			return &Def;
		}
	}
	return nullptr;
}
