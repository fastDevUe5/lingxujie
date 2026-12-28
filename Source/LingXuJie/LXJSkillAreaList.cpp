#include "LXJSkillAreaList.h"

#include "Engine/DataTable.h"
#include "LXJSkillAreaListTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/SkillAreaList.bin (LXJ-628).  Rows are keyed by the decimal SkillAreaId.
	const TCHAR* const GSkillAreaListTablePath =
		TEXT("/Game/Data/DT_SkillAreaList.DT_SkillAreaList");

	UDataTable* GetSkillAreaListTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetUniqueItemOptionTable in LXJUniqueItemOption.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GSkillAreaListTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] SkillAreaListTable: %s is missing; the skill area list stays empty until the table is imported"),
						GSkillAreaListTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJSkillAreaDef MakeSkillAreaDef(const FLXJSkillAreaListRow& Row)
	{
		FLXJSkillAreaDef Def;
		Def.SkillAreaId = Row.SkillAreaId;
		Def.FilePath = Row.FilePath;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as LXJItems.cpp /
	// LXJMonsters.cpp / LXJMonsterInMap.cpp / LXJSkills.cpp / LXJPreLoad.cpp /
	// LXJJobSkillList.cpp / LXJTitanRule.cpp / LXJTitanUpgrades.cpp / LXJTitanPartsKind.cpp /
	// LXJSkillOptions.cpp / LXJItemBreaks.cpp / LXJItemReinforces.cpp / LXJPetBuffList.cpp /
	// LXJGuildPointPlusTimeList.cpp / LXJJobSkill.cpp / LXJUniqueItemMix.cpp /
	// LXJUniqueItemOption.cpp, whose anonymous-namespace helpers would collide.
	TArray<FLXJSkillAreaDef> BuildSkillAreaCatalog()
	{
		TArray<FLXJSkillAreaDef> Rows;
		UDataTable* Table = GetSkillAreaListTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJSkillAreaListRow> so the row struct is checked
		// by the engine.  The row map order is not stable, so the catalog is sorted by
		// SkillAreaId to give All() a deterministic order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJSkillAreaListRow* Row = Table->FindRow<FLXJSkillAreaListRow>(
				Pair.Key, TEXT("LXJSkillAreas.All"), false);
			if (Row)
			{
				Rows.Add(MakeSkillAreaDef(*Row));
			}
		}
		Rows.Sort([](const FLXJSkillAreaDef& A, const FLXJSkillAreaDef& B)
		{
			return A.SkillAreaId < B.SkillAreaId;
		});
		return Rows;
	}

	/** All 3 client rows, sorted by SkillAreaId. Built once, on first use, from
	 *  DT_SkillAreaList. */
	const TArray<FLXJSkillAreaDef>& SkillAreaCatalog()
	{
		static const TArray<FLXJSkillAreaDef> Rows = BuildSkillAreaCatalog();
		return Rows;
	}
}

const TArray<FLXJSkillAreaDef>& LXJSkillAreas::All()
{
	return SkillAreaCatalog();
}

const FLXJSkillAreaDef* LXJSkillAreas::FindBySkillAreaId(int32 SkillAreaId)
{
	for (const FLXJSkillAreaDef& Def : SkillAreaCatalog())
	{
		if (Def.SkillAreaId == SkillAreaId)
		{
			return &Def;
		}
	}
	return nullptr;
}
