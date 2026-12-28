#include "LXJTitanPartsKind.h"

#include "Engine/DataTable.h"
#include "LXJTitanPartsKindTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/TitanPartsKind.bin (LXJ-619).  Rows are keyed by the decimal ItemId.
	const TCHAR* const GTitanPartsKindTablePath = TEXT("/Game/Data/DT_TitanPartsKind.DT_TitanPartsKind");

	UDataTable* GetTitanPartsKindTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetTitanRuleTable in LXJTitanRule.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GTitanPartsKindTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] TitanPartsKindTable: %s is missing; the titan part kind list stays empty until the table is imported"),
						GTitanPartsKindTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJTitanPartsKindDef MakeTitanPartsKindDef(const FLXJTitanPartsKindRow& Row)
	{
		FLXJTitanPartsKindDef Def;
		Def.ItemId = Row.ItemId;
		Def.Kind = Row.Kind;
		Def.UpgradeRootId = Row.UpgradeRootId;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as LXJItems.cpp /
	// LXJMonsters.cpp / LXJMonsterInMap.cpp / LXJSkills.cpp / LXJPreLoad.cpp /
	// LXJJobSkillList.cpp / LXJTitanRule.cpp / LXJTitanUpgrades.cpp, whose anonymous-namespace
	// helpers would collide.
	TArray<FLXJTitanPartsKindDef> BuildTitanPartsKindCatalog()
	{
		TArray<FLXJTitanPartsKindDef> Parts;
		UDataTable* Table = GetTitanPartsKindTable();
		if (!Table)
		{
			return Parts;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJTitanPartsKindRow> so the row struct is checked by
		// the engine.  The row map order is not stable, so the catalog is sorted by ItemId to
		// give All() a deterministic order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJTitanPartsKindRow* Row = Table->FindRow<FLXJTitanPartsKindRow>(Pair.Key, TEXT("LXJTitanPartsKind.All"), false);
			if (Row)
			{
				Parts.Add(MakeTitanPartsKindDef(*Row));
			}
		}
		Parts.Sort([](const FLXJTitanPartsKindDef& A, const FLXJTitanPartsKindDef& B)
		{
			return A.ItemId < B.ItemId;
		});
		return Parts;
	}

	/** All 92 client rows, sorted by ItemId. Built once, on first use, from DT_TitanPartsKind. */
	const TArray<FLXJTitanPartsKindDef>& TitanPartsKindCatalog()
	{
		static const TArray<FLXJTitanPartsKindDef> Parts = BuildTitanPartsKindCatalog();
		return Parts;
	}
}

const TArray<FLXJTitanPartsKindDef>& LXJTitanPartsKind::All()
{
	return TitanPartsKindCatalog();
}

const FLXJTitanPartsKindDef* LXJTitanPartsKind::FindByItemId(int32 ItemId)
{
	for (const FLXJTitanPartsKindDef& Part : TitanPartsKindCatalog())
	{
		if (Part.ItemId == ItemId)
		{
			return &Part;
		}
	}
	return nullptr;
}

TArray<FLXJTitanPartsKindDef> LXJTitanPartsKind::FindByUpgradeRootId(int32 UpgradeRootId)
{
	TArray<FLXJTitanPartsKindDef> Parts;
	for (const FLXJTitanPartsKindDef& Part : TitanPartsKindCatalog())
	{
		if (Part.UpgradeRootId == UpgradeRootId)
		{
			Parts.Add(Part);
		}
	}
	return Parts;
}
