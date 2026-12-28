#include "LXJTitanList.h"

#include "Engine/DataTable.h"
#include "LXJTitanListTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/TitanList.bin (LXJ-640). Rows are keyed by the decimal EntryId.
	const TCHAR* const GTitanListTablePath =
		TEXT("/Game/Data/DT_TitanList.DT_TitanList");

	UDataTable* GetTitanListTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetAvatarEquipTable in LXJAvatarEquip.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GTitanListTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] TitanListTable: %s is missing; the titan list catalog stays empty until the table is imported"),
						GTitanListTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJTitanListDef MakeTitanListDef(const FLXJTitanListRow& Row)
	{
		FLXJTitanListDef Def;
		Def.EntryId = Row.EntryId;
		Def.DisplayName = Row.DisplayName;
		Def.ChxName = Row.ChxName;
		Def.ModName = Row.ModName;
		Def.Value1 = Row.Value1;
		Def.Value2 = Row.Value2;
		Def.Value3 = Row.Value3;
		Def.Value4 = Row.Value4;
		Def.Value5 = Row.Value5;
		Def.Value6 = Row.Value6;
		Def.Value7 = Row.Value7;
		Def.Value8 = Row.Value8;
		Def.Value9 = Row.Value9;
		Def.Value10 = Row.Value10;
		Def.Value11 = Row.Value11;
		Def.Value12 = Row.Value12;
		Def.Value13 = Row.Value13;
		Def.Value14 = Row.Value14;
		Def.Value15 = Row.Value15;
		Def.Value16 = Row.Value16;
		Def.Value17 = Row.Value17;
		Def.Value18 = Row.Value18;
		Def.Value19 = Row.Value19;
		Def.Value20 = Row.Value20;
		Def.Value21 = Row.Value21;
		Def.Value22 = Row.Value22;
		Def.Value23 = Row.Value23;
		Def.Value24 = Row.Value24;
		Def.Value25 = Row.Value25;
		Def.Value26 = Row.Value26;
		Def.Value27 = Row.Value27;
		Def.Value28 = Row.Value28;
		Def.Value29 = Row.Value29;
		Def.Value30 = Row.Value30;
		Def.Value31 = Row.Value31;
		Def.Value32 = Row.Value32;
		Def.Value33 = Row.Value33;
		Def.Value34 = Row.Value34;
		Def.Value35 = Row.Value35;
		Def.Value36 = Row.Value36;
		Def.Value37 = Row.Value37;
		Def.Value38 = Row.Value38;
		Def.Value39 = Row.Value39;
		Def.Value40 = Row.Value40;
		Def.Value41 = Row.Value41;
		Def.Value42 = Row.Value42;
		Def.Value43 = Row.Value43;
		Def.Value44 = Row.Value44;
		Def.Value45 = Row.Value45;
		Def.Value46 = Row.Value46;
		Def.Value47 = Row.Value47;
		Def.Value48 = Row.Value48;
		Def.Value49 = Row.Value49;
		Def.Value50 = Row.Value50;
		Def.Value51 = Row.Value51;
		Def.Value52 = Row.Value52;
		Def.Value53 = Row.Value53;
		Def.Value54 = Row.Value54;
		Def.Value55 = Row.Value55;
		Def.Value56 = Row.Value56;
		Def.Value57 = Row.Value57;
		Def.Value58 = Row.Value58;
		Def.Value59 = Row.Value59;
		Def.Value60 = Row.Value60;
		Def.Value61 = Row.Value61;
		Def.Value62 = Row.Value62;
		Def.Value63 = Row.Value63;
		Def.Value64 = Row.Value64;
		Def.Value65 = Row.Value65;
		Def.Value66 = Row.Value66;
		Def.Value67 = Row.Value67;
		Def.Value68 = Row.Value68;
		Def.Value69 = Row.Value69;
		Def.Value70 = Row.Value70;
		Def.Value71 = Row.Value71;
		Def.Value72 = Row.Value72;
		Def.Value73 = Row.Value73;
		Def.Value74 = Row.Value74;
		Def.Value75 = Row.Value75;
		Def.Value76 = Row.Value76;
		Def.Value77 = Row.Value77;
		Def.Value78 = Row.Value78;
		Def.Value79 = Row.Value79;
		Def.Value80 = Row.Value80;
		Def.Value81 = Row.Value81;
		Def.Value82 = Row.Value82;
		Def.Value83 = Row.Value83;
		Def.Value84 = Row.Value84;
		Def.Value85 = Row.Value85;
		Def.Value86 = Row.Value86;
		Def.Value87 = Row.Value87;
		Def.Value88 = Row.Value88;
		Def.Value89 = Row.Value89;
		Def.Value90 = Row.Value90;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers (LXJItems.cpp, LXJMonsters.cpp, LXJTitanRule.cpp, LXJAvatarEquip.cpp,
	// ...), whose anonymous-namespace helpers would collide.
	TArray<FLXJTitanListDef> BuildTitanListCatalog()
	{
		TArray<FLXJTitanListDef> Rows;
		UDataTable* Table = GetTitanListTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJTitanListRow> so the row struct is checked by the
		// engine. The row map order is not stable, so the catalog is sorted by ascending EntryId
		// (source order) to give All() a deterministic order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJTitanListRow* Row = Table->FindRow<FLXJTitanListRow>(
				Pair.Key, TEXT("LXJTitanLists.All"), false);
			if (Row)
			{
				Rows.Add(MakeTitanListDef(*Row));
			}
		}
		Rows.Sort([](const FLXJTitanListDef& A, const FLXJTitanListDef& B)
		{
			return A.EntryId < B.EntryId;
		});
		return Rows;
	}

	/** All 20 client rows in ascending EntryId order. Built once, on first use, from DT_TitanList. */
	const TArray<FLXJTitanListDef>& TitanListCatalog()
	{
		static const TArray<FLXJTitanListDef> Rows = BuildTitanListCatalog();
		return Rows;
	}
}

const TArray<FLXJTitanListDef>& LXJTitanLists::All()
{
	return TitanListCatalog();
}

const FLXJTitanListDef* LXJTitanLists::FindByEntryId(int32 EntryId)
{
	for (const FLXJTitanListDef& Def : TitanListCatalog())
	{
		if (Def.EntryId == EntryId)
		{
			return &Def;
		}
	}
	return nullptr;
}
