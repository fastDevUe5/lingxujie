#include "LXJQuestRegen.h"

#include "Engine/DataTable.h"
#include "LXJQuestRegenTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/QuestScript/QuestRegen.bin (LXJ-630).  Rows are keyed by the decimal
	// Regentype.
	const TCHAR* const GQuestRegenTablePath =
		TEXT("/Game/Data/DT_QuestRegen.DT_QuestRegen");

	UDataTable* GetQuestRegenTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetGuildLevelTable in LXJGuildLevel.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GQuestRegenTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] QuestRegenTable: %s is missing; the quest regen catalog stays empty until the table is imported"),
						GQuestRegenTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJQuestRegenDef MakeQuestRegenDef(const FLXJQuestRegenRow& Row)
	{
		FLXJQuestRegenDef Def;
		Def.Regentype = Row.Regentype;
		Def.Condition = Row.Condition;
		Def.MonsterArg = Row.MonsterArg;
		Def.MonsterId = Row.MonsterId;
		Def.Radius = Row.Radius;
		Def.OnePosX = Row.OnePosX;
		Def.OnePosY = Row.OnePosY;
		Def.PosType = Row.PosType;
		Def.PosX = Row.PosX;
		Def.PosY = Row.PosY;
		Def.PosTail = Row.PosTail;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as LXJItems.cpp /
	// LXJMonsters.cpp / LXJMonsterInMap.cpp / LXJSkills.cpp / LXJPreLoad.cpp /
	// LXJJobSkillList.cpp / LXJTitanRule.cpp / LXJTitanUpgrades.cpp / LXJTitanPartsKind.cpp /
	// LXJSkillOptions.cpp / LXJItemBreaks.cpp / LXJItemReinforces.cpp / LXJPetBuffList.cpp /
	// LXJGuildPointPlusTimeList.cpp / LXJJobSkill.cpp / LXJUniqueItemMix.cpp /
	// LXJUniqueItemOption.cpp / LXJSkillAreaList.cpp / LXJGuildLevel.cpp, whose
	// anonymous-namespace helpers would collide.
	TArray<FLXJQuestRegenDef> BuildQuestRegenCatalog()
	{
		TArray<FLXJQuestRegenDef> Rows;
		UDataTable* Table = GetQuestRegenTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJQuestRegenRow> so the row struct is checked
		// by the engine.  The row map order is not stable, so the catalog is sorted by
		// Regentype to give All() a deterministic order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJQuestRegenRow* Row = Table->FindRow<FLXJQuestRegenRow>(
				Pair.Key, TEXT("LXJQuestRegens.All"), false);
			if (Row)
			{
				Rows.Add(MakeQuestRegenDef(*Row));
			}
		}
		Rows.Sort([](const FLXJQuestRegenDef& A, const FLXJQuestRegenDef& B)
		{
			return A.Regentype < B.Regentype;
		});
		return Rows;
	}

	/** All 16 client rows, sorted by Regentype. Built once, on first use, from DT_QuestRegen. */
	const TArray<FLXJQuestRegenDef>& QuestRegenCatalog()
	{
		static const TArray<FLXJQuestRegenDef> Rows = BuildQuestRegenCatalog();
		return Rows;
	}
}

const TArray<FLXJQuestRegenDef>& LXJQuestRegens::All()
{
	return QuestRegenCatalog();
}

const FLXJQuestRegenDef* LXJQuestRegens::FindByRegentype(int32 Regentype)
{
	for (const FLXJQuestRegenDef& Def : QuestRegenCatalog())
	{
		if (Def.Regentype == Regentype)
		{
			return &Def;
		}
	}
	return nullptr;
}
