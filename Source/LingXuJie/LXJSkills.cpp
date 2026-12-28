#include "LXJSkills.h"

#include "Engine/DataTable.h"
#include "LXJSkillTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/SkillList.bin (LXJ-611).  Rows are keyed by the decimal skill id.
	const TCHAR* const GSkillTablePath = TEXT("/Game/Data/DT_Skill.DT_Skill");

	UDataTable* GetSkillTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetMonsterInMapTable in LXJMonsterInMap.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GSkillTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] SkillTable: %s is missing; the skill catalog stays empty until the table is imported"),
						GSkillTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJSkillDef MakeSkillDef(const FLXJSkillRow& Row)
	{
		FLXJSkillDef Def;
		Def.SkillId = Row.SkillId;
		Def.DisplayName = Row.DisplayName;
		Def.EffectScript1 = Row.EffectScript1;
		Def.EffectScript2 = Row.EffectScript2;
		Def.EffectScript3 = Row.EffectScript3;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as LXJItems.cpp /
	// LXJMonsters.cpp / LXJMonsterInMap.cpp, whose anonymous-namespace helpers would collide.
	TArray<FLXJSkillDef> BuildSkillCatalog()
	{
		TArray<FLXJSkillDef> Skills;
		UDataTable* Table = GetSkillTable();
		if (!Table)
		{
			return Skills;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJSkillRow> so the row struct is checked by the engine.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJSkillRow* Row = Table->FindRow<FLXJSkillRow>(Pair.Key, TEXT("LXJSkills.All"), false);
			if (Row)
			{
				Skills.Add(MakeSkillDef(*Row));
			}
		}
		Skills.Sort([](const FLXJSkillDef& A, const FLXJSkillDef& B)
		{
			return A.SkillId < B.SkillId;
		});
		return Skills;
	}

	/** The whole catalog. Built once, on first use, from DT_Skill. */
	const TArray<FLXJSkillDef>& SkillCatalog()
	{
		static const TArray<FLXJSkillDef> Skills = BuildSkillCatalog();
		return Skills;
	}
}

const TArray<FLXJSkillDef>& LXJSkills::All()
{
	return SkillCatalog();
}

const FLXJSkillDef* LXJSkills::FindSkill(int32 SkillId)
{
	for (const FLXJSkillDef& Skill : SkillCatalog())
	{
		if (Skill.SkillId == SkillId)
		{
			return &Skill;
		}
	}
	return nullptr;
}
