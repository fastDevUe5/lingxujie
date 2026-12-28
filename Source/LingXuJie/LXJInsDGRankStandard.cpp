#include "LXJInsDGRankStandard.h"

#include "Engine/DataTable.h"
#include "LXJInsDGRankStandardTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/InsDungeonScript/InsDGRankStandard.bin (LXJ-631). Rows are keyed by the
	// decimal EntryId.
	const TCHAR* const GInsDGRankStandardTablePath =
		TEXT("/Game/Data/DT_InsDGRankStandard.DT_InsDGRankStandard");

	UDataTable* GetInsDGRankStandardTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetGuildLevelTable in LXJGuildLevel.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GInsDGRankStandardTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] InsDGRankStandardTable: %s is missing; the instant dungeon rank standard catalog stays empty until the table is imported"),
						GInsDGRankStandardTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJInsDGRankStandardDef MakeInsDGRankStandardDef(const FLXJInsDGRankStandardRow& Row)
	{
		FLXJInsDGRankStandardDef Def;
		Def.EntryId = Row.EntryId;
		Def.Value1 = Row.Value1;
		Def.Value2 = Row.Value2;
		Def.Value3 = Row.Value3;
		Def.Value4 = Row.Value4;
		Def.Value5 = Row.Value5;
		Def.Value6 = Row.Value6;
		Def.Value7 = Row.Value7;
		Def.Value8 = Row.Value8;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as LXJItems.cpp /
	// LXJMonsters.cpp / LXJMonsterInMap.cpp / LXJSkills.cpp / LXJPreLoad.cpp /
	// LXJJobSkillList.cpp / LXJTitanRule.cpp / LXJTitanUpgrades.cpp / LXJTitanPartsKind.cpp /
	// LXJSkillOptions.cpp / LXJItemBreaks.cpp / LXJItemReinforces.cpp / LXJPetBuffList.cpp /
	// LXJGuildPointPlusTimeList.cpp / LXJJobSkill.cpp / LXJUniqueItemMix.cpp /
	// LXJUniqueItemOption.cpp / LXJSkillAreaList.cpp / LXJGuildLevel.cpp / LXJQuestRegen.cpp,
	// whose anonymous-namespace helpers would collide.
	TArray<FLXJInsDGRankStandardDef> BuildInsDGRankStandardCatalog()
	{
		TArray<FLXJInsDGRankStandardDef> Rows;
		UDataTable* Table = GetInsDGRankStandardTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJInsDGRankStandardRow> so the row struct is
		// checked by the engine. The row map order is not stable, so the catalog is sorted by
		// EntryId to give All() a deterministic order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJInsDGRankStandardRow* Row = Table->FindRow<FLXJInsDGRankStandardRow>(
				Pair.Key, TEXT("LXJInsDGRankStandards.All"), false);
			if (Row)
			{
				Rows.Add(MakeInsDGRankStandardDef(*Row));
			}
		}
		Rows.Sort([](const FLXJInsDGRankStandardDef& A, const FLXJInsDGRankStandardDef& B)
		{
			return A.EntryId < B.EntryId;
		});
		return Rows;
	}

	/** All 9 client rows, sorted by EntryId. Built once, on first use, from DT_InsDGRankStandard. */
	const TArray<FLXJInsDGRankStandardDef>& InsDGRankStandardCatalog()
	{
		static const TArray<FLXJInsDGRankStandardDef> Rows = BuildInsDGRankStandardCatalog();
		return Rows;
	}
}

const TArray<FLXJInsDGRankStandardDef>& LXJInsDGRankStandards::All()
{
	return InsDGRankStandardCatalog();
}

const FLXJInsDGRankStandardDef* LXJInsDGRankStandards::FindByEntryId(int32 EntryId)
{
	for (const FLXJInsDGRankStandardDef& Def : InsDGRankStandardCatalog())
	{
		if (Def.EntryId == EntryId)
		{
			return &Def;
		}
	}
	return nullptr;
}
