#include "LXJUniqueItemMix.h"

#include "Engine/DataTable.h"
#include "LXJUniqueItemMixTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/UniqueItemMixList.bin (LXJ-626).  Rows are keyed by the decimal
	// ResultItemId.
	const TCHAR* const GUniqueItemMixTablePath =
		TEXT("/Game/Data/DT_UniqueItemMixList.DT_UniqueItemMixList");

	UDataTable* GetUniqueItemMixTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetJobSkillTable in LXJJobSkill.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GUniqueItemMixTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] UniqueItemMixTable: %s is missing; the unique item mix list stays empty until the table is imported"),
						GUniqueItemMixTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJUniqueItemMixDef MakeUniqueItemMixDef(const FLXJUniqueItemMixRow& Row)
	{
		FLXJUniqueItemMixDef Def;
		Def.ResultItemId = Row.ResultItemId;
		Def.ResultCount = Row.ResultCount;
		Def.BaseItemId = Row.BaseItemId;
		Def.BaseCount = Row.BaseCount;
		Def.Item1Id = Row.Item1Id;
		Def.Item1Count = Row.Item1Count;
		Def.Item2Id = Row.Item2Id;
		Def.Item2Count = Row.Item2Count;
		Def.Item3Id = Row.Item3Id;
		Def.Item3Count = Row.Item3Count;
		Def.Item4Id = Row.Item4Id;
		Def.Item4Count = Row.Item4Count;
		Def.Item5Id = Row.Item5Id;
		Def.Item5Count = Row.Item5Count;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as LXJItems.cpp /
	// LXJMonsters.cpp / LXJMonsterInMap.cpp / LXJSkills.cpp / LXJPreLoad.cpp /
	// LXJJobSkillList.cpp / LXJTitanRule.cpp / LXJTitanUpgrades.cpp / LXJTitanPartsKind.cpp /
	// LXJSkillOptions.cpp / LXJItemBreaks.cpp / LXJItemReinforces.cpp / LXJPetBuffList.cpp /
	// LXJGuildPointPlusTimeList.cpp / LXJJobSkill.cpp, whose anonymous-namespace helpers would
	// collide.
	TArray<FLXJUniqueItemMixDef> BuildUniqueItemMixCatalog()
	{
		TArray<FLXJUniqueItemMixDef> Rows;
		UDataTable* Table = GetUniqueItemMixTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJUniqueItemMixRow> so the row struct is checked by
		// the engine.  The row map order is not stable, so the catalog is sorted by ResultItemId
		// to give All() a deterministic order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJUniqueItemMixRow* Row = Table->FindRow<FLXJUniqueItemMixRow>(
				Pair.Key, TEXT("LXJUniqueItemMixes.All"), false);
			if (Row)
			{
				Rows.Add(MakeUniqueItemMixDef(*Row));
			}
		}
		Rows.Sort([](const FLXJUniqueItemMixDef& A, const FLXJUniqueItemMixDef& B)
		{
			return A.ResultItemId < B.ResultItemId;
		});
		return Rows;
	}

	/** All 126 client rows, sorted by ResultItemId. Built once, on first use, from
	 *  DT_UniqueItemMixList. */
	const TArray<FLXJUniqueItemMixDef>& UniqueItemMixCatalog()
	{
		static const TArray<FLXJUniqueItemMixDef> Rows = BuildUniqueItemMixCatalog();
		return Rows;
	}
}

const TArray<FLXJUniqueItemMixDef>& LXJUniqueItemMixes::All()
{
	return UniqueItemMixCatalog();
}

const FLXJUniqueItemMixDef* LXJUniqueItemMixes::FindByResultItemId(int32 ResultItemId)
{
	for (const FLXJUniqueItemMixDef& Def : UniqueItemMixCatalog())
	{
		if (Def.ResultItemId == ResultItemId)
		{
			return &Def;
		}
	}
	return nullptr;
}
