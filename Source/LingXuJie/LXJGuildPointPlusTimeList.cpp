#include "LXJGuildPointPlusTimeList.h"

#include "Engine/DataTable.h"
#include "LXJGuildPointPlusTimeListTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/GuildPointPlustimeList.bin (LXJ-624).  Rows are keyed by the decimal
	// EntryId.
	const TCHAR* const GGuildPointPlusTimeListTablePath =
		TEXT("/Game/Data/DT_GuildPointPlusTimeList.DT_GuildPointPlusTimeList");

	UDataTable* GetGuildPointPlusTimeListTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetItemReinforceListTable in LXJItemReinforces.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GGuildPointPlusTimeListTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] GuildPointPlusTimeListTable: %s is missing; the guild point plus time list stays empty until the table is imported"),
						GGuildPointPlusTimeListTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJGuildPointPlusTimeListDef MakeGuildPointPlusTimeListDef(
		const FLXJGuildPointPlusTimeListRow& Row)
	{
		FLXJGuildPointPlusTimeListDef Def;
		Def.EntryId = Row.EntryId;
		Def.Kind = Row.Kind;
		Def.DisplayName = Row.DisplayName;
		Def.Value1 = Row.Value1;
		Def.Value2 = Row.Value2;
		Def.Value3 = Row.Value3;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as LXJItems.cpp /
	// LXJMonsters.cpp / LXJMonsterInMap.cpp / LXJSkills.cpp / LXJPreLoad.cpp /
	// LXJJobSkillList.cpp / LXJTitanRule.cpp / LXJTitanUpgrades.cpp / LXJTitanPartsKind.cpp /
	// LXJSkillOptions.cpp / LXJItemBreaks.cpp / LXJItemReinforces.cpp / LXJPetBuffList.cpp, whose
	// anonymous-namespace helpers would collide.
	TArray<FLXJGuildPointPlusTimeListDef> BuildGuildPointPlusTimeListCatalog()
	{
		TArray<FLXJGuildPointPlusTimeListDef> Rows;
		UDataTable* Table = GetGuildPointPlusTimeListTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJGuildPointPlusTimeListRow> so the row struct is
		// checked by the engine.  The row map order is not stable, so the catalog is sorted by
		// EntryId to give All() a deterministic order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJGuildPointPlusTimeListRow* Row = Table->FindRow<FLXJGuildPointPlusTimeListRow>(
				Pair.Key, TEXT("LXJGuildPointPlusTimeList.All"), false);
			if (Row)
			{
				Rows.Add(MakeGuildPointPlusTimeListDef(*Row));
			}
		}
		Rows.Sort([](const FLXJGuildPointPlusTimeListDef& A,
			const FLXJGuildPointPlusTimeListDef& B)
		{
			return A.EntryId < B.EntryId;
		});
		return Rows;
	}

	/** All 4 client rows, sorted by EntryId. Built once, on first use, from DT_GuildPointPlusTimeList. */
	const TArray<FLXJGuildPointPlusTimeListDef>& GuildPointPlusTimeListCatalog()
	{
		static const TArray<FLXJGuildPointPlusTimeListDef> Rows = BuildGuildPointPlusTimeListCatalog();
		return Rows;
	}
}

const TArray<FLXJGuildPointPlusTimeListDef>& LXJGuildPointPlusTimeList::All()
{
	return GuildPointPlusTimeListCatalog();
}

const FLXJGuildPointPlusTimeListDef* LXJGuildPointPlusTimeList::FindByEntryId(int32 EntryId)
{
	for (const FLXJGuildPointPlusTimeListDef& Def : GuildPointPlusTimeListCatalog())
	{
		if (Def.EntryId == EntryId)
		{
			return &Def;
		}
	}
	return nullptr;
}
