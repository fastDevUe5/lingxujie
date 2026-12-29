#include "LXJPhysiqueHairList.h"

#include "Engine/DataTable.h"
#include "LXJPhysiqueHairListTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/Client/PhysiqueHairList.bin (LXJ-648).
	const TCHAR* const GPhysiqueHairListTablePath =
		TEXT("/Game/Data/DT_PhysiqueHairList.DT_PhysiqueHairList");

	UDataTable* GetPhysiqueHairListTable()
	{
		// Same shape as GetModListTable in LXJModList.cpp: a weak cache only avoids repeating
		// the object lookup; a collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GPhysiqueHairListTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] PhysiqueHairListTable: %s is missing; the physique hair list catalog stays empty until the table is imported"),
						GPhysiqueHairListTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJPhysiqueHairListDef MakePhysiqueHairListDef(const FLXJPhysiqueHairListRow& Row)
	{
		FLXJPhysiqueHairListDef Def;
		Def.EntryIndex = Row.EntryIndex;
		Def.Gender = Row.Gender;
		Def.ItemId = Row.ItemId;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJPhysiqueHairListDef> BuildPhysiqueHairListCatalog()
	{
		TArray<FLXJPhysiqueHairListDef> Rows;
		UDataTable* Table = GetPhysiqueHairListTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJPhysiqueHairListRow>. The row map order is not stable, so the catalog is
		// sorted by EntryIndex to give All() the deterministic ascending source order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJPhysiqueHairListRow* Row = Table->FindRow<FLXJPhysiqueHairListRow>(
				Pair.Key, TEXT("LXJPhysiqueHairLists.All"), false);
			if (Row)
			{
				Rows.Add(MakePhysiqueHairListDef(*Row));
			}
		}
		Rows.Sort([](const FLXJPhysiqueHairListDef& A, const FLXJPhysiqueHairListDef& B)
		{
			return A.EntryIndex < B.EntryIndex;
		});
		return Rows;
	}

	const TArray<FLXJPhysiqueHairListDef>& GetPhysiqueHairListCatalog()
	{
		static const TArray<FLXJPhysiqueHairListDef> Catalog = BuildPhysiqueHairListCatalog();
		return Catalog;
	}
}

const TArray<FLXJPhysiqueHairListDef>& LXJPhysiqueHairLists::All()
{
	return GetPhysiqueHairListCatalog();
}

const FLXJPhysiqueHairListDef* LXJPhysiqueHairLists::FindByIndex(int32 EntryIndex)
{
	for (const FLXJPhysiqueHairListDef& Def : GetPhysiqueHairListCatalog())
	{
		if (Def.EntryIndex == EntryIndex)
		{
			return &Def;
		}
	}
	return nullptr;
}
