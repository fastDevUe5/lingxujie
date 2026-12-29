#include "LXJTCImgList.h"

#include "Engine/DataTable.h"
#include "LXJTCImgListTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/Client/TCImgList.bin (LXJ-655).
	const TCHAR* const GLXJTCImgListTablePath =
		TEXT("/Game/Data/DT_TCImgList.DT_TCImgList");

	UDataTable* LXJGetTCImgListTable()
	{
		// Same shape as LXJModList.cpp: a weak cache only avoids repeating the object lookup; a
		// collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GLXJTCImgListTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] TCImgListTable: %s is missing; the TCImgList catalog stays empty until the table is imported"),
						GLXJTCImgListTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJTCImgListDef LXJMakeTCImgListDef(const FLXJTCImgListRow& Row)
	{
		FLXJTCImgListDef Def;
		Def.EntryIndex = Row.EntryIndex;
		Def.IdCount = Row.IdCount;
		Def.Id1 = Row.Id1;
		Def.Id2 = Row.Id2;
		Def.Id3 = Row.Id3;
		Def.Id4 = Row.Id4;
		Def.Id5 = Row.Id5;
		Def.Id6 = Row.Id6;
		Def.Id7 = Row.Id7;
		Def.Id8 = Row.Id8;
		Def.Id9 = Row.Id9;
		Def.Id10 = Row.Id10;
		Def.Id11 = Row.Id11;
		Def.Id12 = Row.Id12;
		Def.Id13 = Row.Id13;
		Def.Id14 = Row.Id14;
		Def.Id15 = Row.Id15;
		Def.Id16 = Row.Id16;
		Def.Id17 = Row.Id17;
		Def.Id18 = Row.Id18;
		Def.Id19 = Row.Id19;
		Def.Id20 = Row.Id20;
		Def.Id21 = Row.Id21;
		Def.Id22 = Row.Id22;
		Def.Id23 = Row.Id23;
		Def.Id24 = Row.Id24;
		Def.Id25 = Row.Id25;
		Def.Value1 = Row.Value1;
		Def.Value2 = Row.Value2;
		Def.Value3 = Row.Value3;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJTCImgListDef> LXJBuildTCImgListCatalog()
	{
		TArray<FLXJTCImgListDef> Rows;
		UDataTable* Table = LXJGetTCImgListTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJTCImgListRow>. The row map order is not stable, so the catalog is sorted by
		// EntryIndex to give All() the deterministic ascending source order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJTCImgListRow* Row = Table->FindRow<FLXJTCImgListRow>(
				Pair.Key, TEXT("LXJTCImgLists.All"), false);
			if (Row)
			{
				Rows.Add(LXJMakeTCImgListDef(*Row));
			}
		}
		Rows.Sort([](const FLXJTCImgListDef& A, const FLXJTCImgListDef& B)
		{
			return A.EntryIndex < B.EntryIndex;
		});
		return Rows;
	}
}

const TArray<FLXJTCImgListDef>& LXJTCImgLists::All()
{
	static const TArray<FLXJTCImgListDef> Catalog = LXJBuildTCImgListCatalog();
	return Catalog;
}

const FLXJTCImgListDef* LXJTCImgLists::FindByEntryIndex(int32 EntryIndex)
{
	for (const FLXJTCImgListDef& Def : All())
	{
		if (Def.EntryIndex == EntryIndex)
		{
			return &Def;
		}
	}
	return nullptr;
}
