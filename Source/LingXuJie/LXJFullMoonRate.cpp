#include "LXJFullMoonRate.h"

#include "Engine/DataTable.h"
#include "LXJFullMoonRateTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/FullMoonRate.bin (LXJ-632). Rows are keyed by the Key without '#'.
	const TCHAR* const GFullMoonRateTablePath = TEXT("/Game/Data/DT_FullMoonRate.DT_FullMoonRate");

	UDataTable* GetFullMoonRateTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetTitanRuleTable in LXJTitanRule.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GFullMoonRateTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] FullMoonRateTable: %s is missing; the full moon rate catalog stays empty until the table is imported"),
						GFullMoonRateTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJFullMoonRateDef MakeFullMoonRateDef(const FLXJFullMoonRateRow& Row)
	{
		FLXJFullMoonRateDef Def;
		Def.Key = Row.Key;
		Def.Value = Row.Value;
		return Def;
	}

	// Source file order of FullMoonRate.bin: row 1 #DUN, row 2 #CHINESECAKE, row 3 #NOTHING.
	int32 FullMoonRateSourceRank(const FString& Key)
	{
		if (Key == TEXT("DUN"))
		{
			return 0;
		}
		if (Key == TEXT("CHINESECAKE"))
		{
			return 1;
		}
		if (Key == TEXT("NOTHING"))
		{
			return 2;
		}
		return 3;
	}

	// Unique names: the unity build puts this file in the same translation unit as LXJItems.cpp /
	// LXJMonsters.cpp / LXJMonsterInMap.cpp / LXJSkills.cpp / LXJPreLoad.cpp /
	// LXJJobSkillList.cpp / LXJTitanRule.cpp / LXJTitanUpgrades.cpp / LXJTitanPartsKind.cpp /
	// LXJSkillOptions.cpp / LXJItemBreaks.cpp / LXJItemReinforces.cpp / LXJPetBuffList.cpp /
	// LXJGuildPointPlusTimeList.cpp / LXJJobSkill.cpp / LXJUniqueItemMix.cpp /
	// LXJUniqueItemOption.cpp / LXJSkillAreaList.cpp / LXJGuildLevel.cpp / LXJQuestRegen.cpp /
	// LXJInsDGRankStandard.cpp, whose anonymous-namespace helpers would collide.
	TArray<FLXJFullMoonRateDef> BuildFullMoonRateCatalog()
	{
		TArray<FLXJFullMoonRateDef> Rows;
		UDataTable* Table = GetFullMoonRateTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJFullMoonRateRow> so the row struct is checked by
		// the engine. The row map order is not stable, so the catalog is sorted by the source
		// line order (DUN before CHINESECAKE before NOTHING) to give All() a deterministic order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJFullMoonRateRow* Row = Table->FindRow<FLXJFullMoonRateRow>(
				Pair.Key, TEXT("LXJFullMoonRates.All"), false);
			if (Row)
			{
				Rows.Add(MakeFullMoonRateDef(*Row));
			}
		}
		Rows.Sort([](const FLXJFullMoonRateDef& A, const FLXJFullMoonRateDef& B)
		{
			const int32 RankA = FullMoonRateSourceRank(A.Key);
			const int32 RankB = FullMoonRateSourceRank(B.Key);
			if (RankA != RankB)
			{
				return RankA < RankB;
			}
			return A.Key < B.Key;
		});
		return Rows;
	}

	/** All 3 client rows in source order. Built once, on first use, from DT_FullMoonRate. */
	const TArray<FLXJFullMoonRateDef>& FullMoonRateCatalog()
	{
		static const TArray<FLXJFullMoonRateDef> Rows = BuildFullMoonRateCatalog();
		return Rows;
	}
}

const TArray<FLXJFullMoonRateDef>& LXJFullMoonRates::All()
{
	return FullMoonRateCatalog();
}

const FLXJFullMoonRateDef* LXJFullMoonRates::FindByKey(const FString& Key)
{
	for (const FLXJFullMoonRateDef& Def : FullMoonRateCatalog())
	{
		// FString's operator== ignores case by default; the lookup is deliberately exact-case so
		// only the bare keys written in the source (DUN/CHINESECAKE/NOTHING) match.
		if (Def.Key.Equals(Key, ESearchCase::CaseSensitive))
		{
			return &Def;
		}
	}
	return nullptr;
}
