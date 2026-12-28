#include "LXJUniqueItemOption.h"

#include "Engine/DataTable.h"
#include "LXJUniqueItemOptionTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/UniqueItemOptionList.bin (LXJ-627).  Rows are keyed by the decimal
	// OptionId.
	const TCHAR* const GUniqueItemOptionTablePath =
		TEXT("/Game/Data/DT_UniqueItemOptionList.DT_UniqueItemOptionList");

	UDataTable* GetUniqueItemOptionTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetUniqueItemMixTable in LXJUniqueItemMix.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GUniqueItemOptionTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] UniqueItemOptionTable: %s is missing; the unique item option list stays empty until the table is imported"),
						GUniqueItemOptionTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJUniqueItemOptionDef MakeUniqueItemOptionDef(const FLXJUniqueItemOptionRow& Row)
	{
		FLXJUniqueItemOptionDef Def;
		Def.OptionId = Row.OptionId;
		Def.ModelFile = Row.ModelFile;
		Def.WorldModelFile = Row.WorldModelFile;
		Def.Flag1 = Row.Flag1;
		Def.Flag2 = Row.Flag2;
		Def.MixBaseId = Row.MixBaseId;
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
		Def.Value14 = Row.Value14;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as LXJItems.cpp /
	// LXJMonsters.cpp / LXJMonsterInMap.cpp / LXJSkills.cpp / LXJPreLoad.cpp /
	// LXJJobSkillList.cpp / LXJTitanRule.cpp / LXJTitanUpgrades.cpp / LXJTitanPartsKind.cpp /
	// LXJSkillOptions.cpp / LXJItemBreaks.cpp / LXJItemReinforces.cpp / LXJPetBuffList.cpp /
	// LXJGuildPointPlusTimeList.cpp / LXJJobSkill.cpp / LXJUniqueItemMix.cpp, whose
	// anonymous-namespace helpers would collide.
	TArray<FLXJUniqueItemOptionDef> BuildUniqueItemOptionCatalog()
	{
		TArray<FLXJUniqueItemOptionDef> Rows;
		UDataTable* Table = GetUniqueItemOptionTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJUniqueItemOptionRow> so the row struct is checked
		// by the engine.  The row map order is not stable, so the catalog is sorted by OptionId
		// to give All() a deterministic order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJUniqueItemOptionRow* Row = Table->FindRow<FLXJUniqueItemOptionRow>(
				Pair.Key, TEXT("LXJUniqueItemOptions.All"), false);
			if (Row)
			{
				Rows.Add(MakeUniqueItemOptionDef(*Row));
			}
		}
		Rows.Sort([](const FLXJUniqueItemOptionDef& A, const FLXJUniqueItemOptionDef& B)
		{
			return A.OptionId < B.OptionId;
		});
		return Rows;
	}

	/** All 411 client rows, sorted by OptionId. Built once, on first use, from
	 *  DT_UniqueItemOptionList. */
	const TArray<FLXJUniqueItemOptionDef>& UniqueItemOptionCatalog()
	{
		static const TArray<FLXJUniqueItemOptionDef> Rows = BuildUniqueItemOptionCatalog();
		return Rows;
	}
}

const TArray<FLXJUniqueItemOptionDef>& LXJUniqueItemOptions::All()
{
	return UniqueItemOptionCatalog();
}

const FLXJUniqueItemOptionDef* LXJUniqueItemOptions::FindByOptionId(int32 OptionId)
{
	for (const FLXJUniqueItemOptionDef& Def : UniqueItemOptionCatalog())
	{
		if (Def.OptionId == OptionId)
		{
			return &Def;
		}
	}
	return nullptr;
}
