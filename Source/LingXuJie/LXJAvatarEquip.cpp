#include "LXJAvatarEquip.h"

#include "Engine/DataTable.h"
#include "LXJAvatarEquipTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/AvatarEquip.bin (LXJ-638). Rows are keyed by the decimal ItemId.
	const TCHAR* const GAvatarEquipTablePath =
		TEXT("/Game/Data/DT_AvatarEquip.DT_AvatarEquip");

	UDataTable* GetAvatarEquipTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetTitanRuleTable in LXJTitanRule.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GAvatarEquipTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] AvatarEquipTable: %s is missing; the avatar equip catalog stays empty until the table is imported"),
						GAvatarEquipTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJAvatarEquipDef MakeAvatarEquipDef(const FLXJAvatarEquipRow& Row)
	{
		FLXJAvatarEquipDef Def;
		Def.ItemId = Row.ItemId;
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
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers (LXJItems.cpp, LXJMonsters.cpp, LXJTitanRule.cpp, LXJSiegeWarMapInfo.cpp,
	// LXJFullMoonRate.cpp, ...), whose anonymous-namespace helpers would collide.
	TArray<FLXJAvatarEquipDef> BuildAvatarEquipCatalog()
	{
		TArray<FLXJAvatarEquipDef> Rows;
		UDataTable* Table = GetAvatarEquipTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJAvatarEquipRow> so the row struct is checked by the
		// engine. The row map order is not stable, so the catalog is sorted by ascending ItemId
		// (source order) to give All() a deterministic order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJAvatarEquipRow* Row = Table->FindRow<FLXJAvatarEquipRow>(
				Pair.Key, TEXT("LXJAvatarEquips.All"), false);
			if (Row)
			{
				Rows.Add(MakeAvatarEquipDef(*Row));
			}
		}
		Rows.Sort([](const FLXJAvatarEquipDef& A, const FLXJAvatarEquipDef& B)
		{
			return A.ItemId < B.ItemId;
		});
		return Rows;
	}

	/** All 1745 client rows in ascending ItemId order. Built once, on first use, from DT_AvatarEquip. */
	const TArray<FLXJAvatarEquipDef>& AvatarEquipCatalog()
	{
		static const TArray<FLXJAvatarEquipDef> Rows = BuildAvatarEquipCatalog();
		return Rows;
	}
}

const TArray<FLXJAvatarEquipDef>& LXJAvatarEquips::All()
{
	return AvatarEquipCatalog();
}

const FLXJAvatarEquipDef* LXJAvatarEquips::FindByItemId(int32 ItemId)
{
	for (const FLXJAvatarEquipDef& Def : AvatarEquipCatalog())
	{
		if (Def.ItemId == ItemId)
		{
			return &Def;
		}
	}
	return nullptr;
}
