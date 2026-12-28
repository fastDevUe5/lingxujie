#include "LXJTitanUpgrades.h"

#include "Engine/DataTable.h"
#include "LXJTitanUpgradeTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/TitanUpgradeInfo.bin (LXJ-618).  Rows are keyed by the decimal UpgradeId.
	const TCHAR* const GTitanUpgradeTablePath = TEXT("/Game/Data/DT_TitanUpgradeInfo.DT_TitanUpgradeInfo");

	UDataTable* GetTitanUpgradeTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetTitanRuleTable in LXJTitanRule.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GTitanUpgradeTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] TitanUpgradeTable: %s is missing; the titan upgrade chains stay empty until the table is imported"),
						GTitanUpgradeTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJTitanUpgradeDef MakeTitanUpgradeDef(const FLXJTitanUpgradeRow& Row)
	{
		FLXJTitanUpgradeDef Def;
		Def.UpgradeId = Row.UpgradeId;
		Def.NextItemId = Row.NextItemId;
		Def.UpgradeCost = Row.UpgradeCost;
		Def.MaterialCount = Row.MaterialCount;
		Def.Material1Id = Row.Material1Id;
		Def.Material1Qty = Row.Material1Qty;
		Def.Material2Id = Row.Material2Id;
		Def.Material2Qty = Row.Material2Qty;
		Def.Material3Id = Row.Material3Id;
		Def.Material3Qty = Row.Material3Qty;
		Def.Material4Id = Row.Material4Id;
		Def.Material4Qty = Row.Material4Qty;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as LXJItems.cpp /
	// LXJMonsters.cpp / LXJMonsterInMap.cpp / LXJSkills.cpp / LXJPreLoad.cpp /
	// LXJJobSkillList.cpp / LXJTitanRule.cpp, whose anonymous-namespace helpers would collide.
	TArray<FLXJTitanUpgradeDef> BuildTitanUpgradeCatalog()
	{
		TArray<FLXJTitanUpgradeDef> Upgrades;
		UDataTable* Table = GetTitanUpgradeTable();
		if (!Table)
		{
			return Upgrades;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJTitanUpgradeRow> so the row struct is checked by
		// the engine.  The row map order is not stable, so the catalog is sorted by UpgradeId to
		// give All() a deterministic order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJTitanUpgradeRow* Row = Table->FindRow<FLXJTitanUpgradeRow>(Pair.Key, TEXT("LXJTitanUpgrades.All"), false);
			if (Row)
			{
				Upgrades.Add(MakeTitanUpgradeDef(*Row));
			}
		}
		Upgrades.Sort([](const FLXJTitanUpgradeDef& A, const FLXJTitanUpgradeDef& B)
		{
			return A.UpgradeId < B.UpgradeId;
		});
		return Upgrades;
	}

	/** All 55 client rows, sorted by UpgradeId. Built once, on first use, from DT_TitanUpgradeInfo. */
	const TArray<FLXJTitanUpgradeDef>& TitanUpgradeCatalog()
	{
		static const TArray<FLXJTitanUpgradeDef> Upgrades = BuildTitanUpgradeCatalog();
		return Upgrades;
	}
}

const TArray<FLXJTitanUpgradeDef>& LXJTitanUpgrades::All()
{
	return TitanUpgradeCatalog();
}

const FLXJTitanUpgradeDef* LXJTitanUpgrades::FindByUpgradeId(int32 UpgradeId)
{
	for (const FLXJTitanUpgradeDef& Upgrade : TitanUpgradeCatalog())
	{
		if (Upgrade.UpgradeId == UpgradeId)
		{
			return &Upgrade;
		}
	}
	return nullptr;
}

const FLXJTitanUpgradeDef* LXJTitanUpgrades::FindByNextItemId(int32 NextItemId)
{
	if (NextItemId == 0)
	{
		// 0 means "no next step" on the 20 terminal rows, not a lookup key.
		return nullptr;
	}
	for (const FLXJTitanUpgradeDef& Upgrade : TitanUpgradeCatalog())
	{
		if (Upgrade.NextItemId == NextItemId)
		{
			return &Upgrade;
		}
	}
	return nullptr;
}
