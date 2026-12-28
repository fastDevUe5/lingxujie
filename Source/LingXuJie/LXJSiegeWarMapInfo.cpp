#include "LXJSiegeWarMapInfo.h"

#include "Engine/DataTable.h"
#include "LXJSiegeWarMapInfoTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/SiegeWarMapInfo.bin (LXJ-633). Rows are keyed by the decimal MapId.
	const TCHAR* const GSiegeWarMapInfoTablePath =
		TEXT("/Game/Data/DT_SiegeWarMapInfo.DT_SiegeWarMapInfo");

	UDataTable* GetSiegeWarMapInfoTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetTitanRuleTable in LXJTitanRule.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GSiegeWarMapInfoTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] SiegeWarMapInfoTable: %s is missing; the siege war map info catalog stays empty until the table is imported"),
						GSiegeWarMapInfoTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJSiegeWarMapInfoDef MakeSiegeWarMapInfoDef(const FLXJSiegeWarMapInfoRow& Row)
	{
		FLXJSiegeWarMapInfoDef Def;
		Def.Directive = Row.Directive;
		Def.Kind = Row.Kind;
		Def.MapId = Row.MapId;
		Def.Value = Row.Value;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as LXJItems.cpp /
	// LXJMonsters.cpp / LXJMonsterInMap.cpp / LXJSkills.cpp / LXJPreLoad.cpp /
	// LXJJobSkillList.cpp / LXJTitanRule.cpp / LXJTitanUpgrades.cpp / LXJTitanPartsKind.cpp /
	// LXJSkillOptions.cpp / LXJItemBreaks.cpp / LXJItemReinforces.cpp / LXJPetBuffList.cpp /
	// LXJGuildPointPlusTimeList.cpp / LXJJobSkill.cpp / LXJUniqueItemMix.cpp /
	// LXJUniqueItemOption.cpp / LXJSkillAreaList.cpp / LXJGuildLevel.cpp / LXJQuestRegen.cpp /
	// LXJInsDGRankStandard.cpp / LXJFullMoonRate.cpp, whose anonymous-namespace helpers would
	// collide.
	TArray<FLXJSiegeWarMapInfoDef> BuildSiegeWarMapInfoCatalog()
	{
		TArray<FLXJSiegeWarMapInfoDef> Rows;
		UDataTable* Table = GetSiegeWarMapInfoTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJSiegeWarMapInfoRow> so the row struct is checked
		// by the engine. The row map order is not stable, so the catalog is sorted by ascending
		// MapId (source order 1, 6, 7, 12, 17) to give All() a deterministic order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJSiegeWarMapInfoRow* Row = Table->FindRow<FLXJSiegeWarMapInfoRow>(
				Pair.Key, TEXT("LXJSiegeWarMapInfos.All"), false);
			if (Row)
			{
				Rows.Add(MakeSiegeWarMapInfoDef(*Row));
			}
		}
		Rows.Sort([](const FLXJSiegeWarMapInfoDef& A, const FLXJSiegeWarMapInfoDef& B)
		{
			if (A.MapId != B.MapId)
			{
				return A.MapId < B.MapId;
			}
			return A.Directive < B.Directive;
		});
		return Rows;
	}

	/** All 5 client rows in ascending MapId order. Built once, on first use, from DT_SiegeWarMapInfo. */
	const TArray<FLXJSiegeWarMapInfoDef>& SiegeWarMapInfoCatalog()
	{
		static const TArray<FLXJSiegeWarMapInfoDef> Rows = BuildSiegeWarMapInfoCatalog();
		return Rows;
	}
}

const TArray<FLXJSiegeWarMapInfoDef>& LXJSiegeWarMapInfos::All()
{
	return SiegeWarMapInfoCatalog();
}

const FLXJSiegeWarMapInfoDef* LXJSiegeWarMapInfos::FindByMapId(int32 MapId)
{
	for (const FLXJSiegeWarMapInfoDef& Def : SiegeWarMapInfoCatalog())
	{
		if (Def.MapId == MapId)
		{
			return &Def;
		}
	}
	return nullptr;
}
