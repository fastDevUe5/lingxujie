#include "LXJJobSkill.h"

#include "Engine/DataTable.h"
#include "LXJJobSkillTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/Jobskill.bin (LXJ-625).  Rows are keyed by the decimal EntryId.
	const TCHAR* const GJobSkillTablePath =
		TEXT("/Game/Data/DT_JobSkill.DT_JobSkill");

	UDataTable* GetJobSkillTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetGuildPointPlusTimeListTable in
		// LXJGuildPointPlusTimeList.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GJobSkillTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] JobSkillTable: %s is missing; the job skill list stays empty until the table is imported"),
						GJobSkillTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJJobSkillDef MakeJobSkillDef(const FLXJJobSkillRow& Row)
	{
		FLXJJobSkillDef Def;
		Def.EntryId = Row.EntryId;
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
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as LXJItems.cpp /
	// LXJMonsters.cpp / LXJMonsterInMap.cpp / LXJSkills.cpp / LXJPreLoad.cpp /
	// LXJJobSkillList.cpp / LXJTitanRule.cpp / LXJTitanUpgrades.cpp / LXJTitanPartsKind.cpp /
	// LXJSkillOptions.cpp / LXJItemBreaks.cpp / LXJItemReinforces.cpp / LXJPetBuffList.cpp /
	// LXJGuildPointPlusTimeList.cpp, whose anonymous-namespace helpers would collide.
	TArray<FLXJJobSkillDef> BuildJobSkillCatalog()
	{
		TArray<FLXJJobSkillDef> Rows;
		UDataTable* Table = GetJobSkillTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJJobSkillRow> so the row struct is checked by the
		// engine.  The row map order is not stable, so the catalog is sorted by EntryId to give
		// All() a deterministic order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJJobSkillRow* Row = Table->FindRow<FLXJJobSkillRow>(
				Pair.Key, TEXT("LXJJobSkill.All"), false);
			if (Row)
			{
				Rows.Add(MakeJobSkillDef(*Row));
			}
		}
		Rows.Sort([](const FLXJJobSkillDef& A, const FLXJJobSkillDef& B)
		{
			return A.EntryId < B.EntryId;
		});
		return Rows;
	}

	/** All 13 client rows, sorted by EntryId. Built once, on first use, from DT_JobSkill. */
	const TArray<FLXJJobSkillDef>& JobSkillCatalog()
	{
		static const TArray<FLXJJobSkillDef> Rows = BuildJobSkillCatalog();
		return Rows;
	}
}

const TArray<FLXJJobSkillDef>& LXJJobSkill::All()
{
	return JobSkillCatalog();
}

const FLXJJobSkillDef* LXJJobSkill::FindByEntryId(int32 EntryId)
{
	for (const FLXJJobSkillDef& Def : JobSkillCatalog())
	{
		if (Def.EntryId == EntryId)
		{
			return &Def;
		}
	}
	return nullptr;
}
