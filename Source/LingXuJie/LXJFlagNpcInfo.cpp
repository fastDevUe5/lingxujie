#include "LXJFlagNpcInfo.h"

#include "Engine/DataTable.h"
#include "LXJFlagNpcInfoTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/FlagNpcInfo.bin (LXJ-645). Rows are keyed by the Key without '#'.
	const TCHAR* const GFlagNpcInfoTablePath =
		TEXT("/Game/Data/DT_FlagNpcInfo.DT_FlagNpcInfo");

	UDataTable* GetFlagNpcInfoTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetFullMoonRateTable in LXJFullMoonRate.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GFlagNpcInfoTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] FlagNpcInfoTable: %s is missing; the flag npc info catalog stays empty until the table is imported"),
						GFlagNpcInfoTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJFlagNpcInfoDef MakeFlagNpcInfoDef(const FLXJFlagNpcInfoRow& Row)
	{
		FLXJFlagNpcInfoDef Def;
		Def.Key = Row.Key;
		Def.Value1 = Row.Value1;
		Def.Value2 = Row.Value2;
		Def.Value3 = Row.Value3;
		Def.Value4 = Row.Value4;
		Def.Value5 = Row.Value5;
		Def.Value6 = Row.Value6;
		Def.Value7 = Row.Value7;
		return Def;
	}

	// Source file order of FlagNpcInfo.bin: block 1 #GTDAY_FLG, block 2 #SGDAY_FLG.
	int32 FlagNpcInfoSourceRank(const FString& Key)
	{
		if (Key == TEXT("GTDAY_FLG"))
		{
			return 0;
		}
		if (Key == TEXT("SGDAY_FLG"))
		{
			return 1;
		}
		return 2;
	}

	// Unique names: the unity build puts this file in the same translation unit as LXJItems.cpp /
	// LXJMonsters.cpp / LXJMonsterInMap.cpp / LXJSkills.cpp / LXJPreLoad.cpp /
	// LXJJobSkillList.cpp / LXJTitanRule.cpp / LXJTitanUpgrades.cpp / LXJTitanPartsKind.cpp /
	// LXJSkillOptions.cpp / LXJItemBreaks.cpp / LXJItemReinforces.cpp / LXJPetBuffList.cpp /
	// LXJGuildPointPlusTimeList.cpp / LXJJobSkill.cpp / LXJUniqueItemMix.cpp /
	// LXJUniqueItemOption.cpp / LXJSkillAreaList.cpp / LXJGuildLevel.cpp / LXJQuestRegen.cpp /
	// LXJInsDGRankStandard.cpp / LXJFullMoonRate.cpp / LXJSiegeWarMapInfo.cpp /
	// LXJSuryunMonster.cpp / LXJSuryunLevelChange.cpp / LXJPetMergeList.cpp / LXJPetList.cpp /
	// LXJAvatarEquip.cpp / LXJTacticStartInfo.cpp / LXJTitanList.cpp / LXJAutoHuntingInfo.cpp /
	// LXJTowerOfHonorInfo.cpp / LXJTitanMixList.cpp / LXJItemMixList.cpp, whose
	// anonymous-namespace helpers would collide.
	TArray<FLXJFlagNpcInfoDef> BuildFlagNpcInfoCatalog()
	{
		TArray<FLXJFlagNpcInfoDef> Rows;
		UDataTable* Table = GetFlagNpcInfoTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJFlagNpcInfoRow> so the row struct is checked by
		// the engine. The row map order is not stable, so the catalog is sorted by the source
		// block order (GTDAY_FLG before SGDAY_FLG) to give All() a deterministic order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJFlagNpcInfoRow* Row = Table->FindRow<FLXJFlagNpcInfoRow>(
				Pair.Key, TEXT("LXJFlagNpcInfos.All"), false);
			if (Row)
			{
				Rows.Add(MakeFlagNpcInfoDef(*Row));
			}
		}
		Rows.Sort([](const FLXJFlagNpcInfoDef& A, const FLXJFlagNpcInfoDef& B)
		{
			const int32 RankA = FlagNpcInfoSourceRank(A.Key);
			const int32 RankB = FlagNpcInfoSourceRank(B.Key);
			if (RankA != RankB)
			{
				return RankA < RankB;
			}
			return A.Key < B.Key;
		});
		return Rows;
	}

	/** All 2 client rows in source order. Built once, on first use, from DT_FlagNpcInfo. */
	const TArray<FLXJFlagNpcInfoDef>& FlagNpcInfoCatalog()
	{
		static const TArray<FLXJFlagNpcInfoDef> Rows = BuildFlagNpcInfoCatalog();
		return Rows;
	}
}

const TArray<FLXJFlagNpcInfoDef>& LXJFlagNpcInfos::All()
{
	return FlagNpcInfoCatalog();
}

const FLXJFlagNpcInfoDef* LXJFlagNpcInfos::FindByKey(const FString& Key)
{
	for (const FLXJFlagNpcInfoDef& Def : FlagNpcInfoCatalog())
	{
		// FString's operator== ignores case by default; the lookup is deliberately exact-case so
		// only the bare keys written in the source (GTDAY_FLG/SGDAY_FLG) match.
		if (Def.Key.Equals(Key, ESearchCase::CaseSensitive))
		{
			return &Def;
		}
	}
	return nullptr;
}
