#include "LXJMotionList.h"

#include "Engine/DataTable.h"
#include "LXJMotionListTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/Client/motionList.bin (LXJ-654).
	const TCHAR* const GLXJMotionListTablePath =
		TEXT("/Game/Data/DT_MotionList.DT_MotionList");

	UDataTable* LXJGetMotionListTable()
	{
		// Same shape as LXJModList.cpp: a weak cache only avoids repeating the object lookup; a
		// collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GLXJMotionListTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] MotionListTable: %s is missing; the MotionList catalog stays empty until the table is imported"),
						GLXJMotionListTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJMotionListDef LXJMakeMotionListDef(const FLXJMotionListRow& Row)
	{
		FLXJMotionListDef Def;
		Def.EntryIndex = Row.EntryIndex;
		Def.LeadingValue = Row.LeadingValue;
		Def.FileName = Row.FileName;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJMotionListDef> LXJBuildMotionListCatalog()
	{
		TArray<FLXJMotionListDef> Rows;
		UDataTable* Table = LXJGetMotionListTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJMotionListRow>. The row map order is not stable, so the catalog is sorted by
		// EntryIndex to give All() the deterministic ascending source order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJMotionListRow* Row = Table->FindRow<FLXJMotionListRow>(
				Pair.Key, TEXT("LXJMotionLists.All"), false);
			if (Row)
			{
				Rows.Add(LXJMakeMotionListDef(*Row));
			}
		}
		Rows.Sort([](const FLXJMotionListDef& A, const FLXJMotionListDef& B)
		{
			return A.EntryIndex < B.EntryIndex;
		});
		return Rows;
	}
}

const TArray<FLXJMotionListDef>& LXJMotionLists::All()
{
	static const TArray<FLXJMotionListDef> Catalog = LXJBuildMotionListCatalog();
	return Catalog;
}

const FLXJMotionListDef* LXJMotionLists::FindByEntryIndex(int32 EntryIndex)
{
	for (const FLXJMotionListDef& Def : All())
	{
		if (Def.EntryIndex == EntryIndex)
		{
			return &Def;
		}
	}
	return nullptr;
}
