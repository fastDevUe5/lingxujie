#include "LXJGuildLevel.h"

#include "Engine/DataTable.h"
#include "LXJGuildLevelTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/GuildLevel.bin (LXJ-629).  Rows are keyed by the decimal EntryId.
	const TCHAR* const GGuildLevelTablePath =
		TEXT("/Game/Data/DT_GuildLevel.DT_GuildLevel");

	UDataTable* GetGuildLevelTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetSkillAreaListTable in LXJSkillAreaList.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GGuildLevelTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] GuildLevelTable: %s is missing; the guild level catalog stays empty until the table is imported"),
						GGuildLevelTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJGuildLevelDef MakeGuildLevelDef(const FLXJGuildLevelRow& Row)
	{
		FLXJGuildLevelDef Def;
		Def.EntryId = Row.EntryId;
		Def.Value = Row.Value;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as LXJItems.cpp /
	// LXJMonsters.cpp / LXJMonsterInMap.cpp / LXJSkills.cpp / LXJPreLoad.cpp /
	// LXJJobSkillList.cpp / LXJTitanRule.cpp / LXJTitanUpgrades.cpp / LXJTitanPartsKind.cpp /
	// LXJSkillOptions.cpp / LXJItemBreaks.cpp / LXJItemReinforces.cpp / LXJPetBuffList.cpp /
	// LXJGuildPointPlusTimeList.cpp / LXJJobSkill.cpp / LXJUniqueItemMix.cpp /
	// LXJUniqueItemOption.cpp / LXJSkillAreaList.cpp, whose anonymous-namespace helpers would
	// collide.
	TArray<FLXJGuildLevelDef> BuildGuildLevelCatalog()
	{
		TArray<FLXJGuildLevelDef> Rows;
		UDataTable* Table = GetGuildLevelTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJGuildLevelRow> so the row struct is checked
		// by the engine.  The row map order is not stable, so the catalog is sorted by
		// EntryId to give All() a deterministic order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJGuildLevelRow* Row = Table->FindRow<FLXJGuildLevelRow>(
				Pair.Key, TEXT("LXJGuildLevels.All"), false);
			if (Row)
			{
				Rows.Add(MakeGuildLevelDef(*Row));
			}
		}
		Rows.Sort([](const FLXJGuildLevelDef& A, const FLXJGuildLevelDef& B)
		{
			return A.EntryId < B.EntryId;
		});
		return Rows;
	}

	/** All 4 client rows, sorted by EntryId. Built once, on first use, from DT_GuildLevel. */
	const TArray<FLXJGuildLevelDef>& GuildLevelCatalog()
	{
		static const TArray<FLXJGuildLevelDef> Rows = BuildGuildLevelCatalog();
		return Rows;
	}
}

const TArray<FLXJGuildLevelDef>& LXJGuildLevels::All()
{
	return GuildLevelCatalog();
}

const FLXJGuildLevelDef* LXJGuildLevels::FindByEntryId(int32 EntryId)
{
	for (const FLXJGuildLevelDef& Def : GuildLevelCatalog())
	{
		if (Def.EntryId == EntryId)
		{
			return &Def;
		}
	}
	return nullptr;
}
