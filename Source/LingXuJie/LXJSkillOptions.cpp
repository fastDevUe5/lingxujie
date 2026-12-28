#include "LXJSkillOptions.h"

#include "Engine/DataTable.h"
#include "LXJSkillOptionTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/SkillOptionList.bin (LXJ-620).  Rows are keyed by the decimal OptionId.
	const TCHAR* const GSkillOptionTablePath = TEXT("/Game/Data/DT_SkillOptionList.DT_SkillOptionList");

	UDataTable* GetSkillOptionTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetDealCashItemTable in LXJDealCashItems.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GSkillOptionTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] SkillOptionTable: %s is missing; the skill option entries stay empty until the table is imported"),
						GSkillOptionTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJSkillOptionDef MakeSkillOptionDef(const FLXJSkillOptionRow& Row)
	{
		FLXJSkillOptionDef Def;
		Def.OptionId = Row.OptionId;
		Def.Tier = Row.Tier;
		Def.GroupId = Row.GroupId;
		Def.Level = Row.Level;
		Def.OptionSkillId = Row.OptionSkillId;
		Def.Attr1 = Row.Attr1;
		Def.Value1 = Row.Value1;
		Def.Attr2 = Row.Attr2;
		Def.Value2 = Row.Value2;
		Def.Attr3 = Row.Attr3;
		Def.Value3 = Row.Value3;
		Def.Attr4 = Row.Attr4;
		Def.Value4 = Row.Value4;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as LXJItems.cpp /
	// LXJMonsters.cpp / LXJMonsterInMap.cpp / LXJSkills.cpp / LXJPreLoad.cpp /
	// LXJJobSkillList.cpp / LXJTitanRule.cpp / LXJItemRareOptionInfo.cpp / LXJSkillTree.cpp /
	// LXJDealCashItems.cpp / LXJTitanUpgrades.cpp / LXJTitanPartsKind.cpp, whose
	// anonymous-namespace helpers would collide.
	TArray<FLXJSkillOptionDef> BuildSkillOptionCatalog()
	{
		TArray<FLXJSkillOptionDef> Entries;
		UDataTable* Table = GetSkillOptionTable();
		if (!Table)
		{
			return Entries;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJSkillOptionRow> so the row struct is checked by the
		// engine.  The row map order is not stable, so the catalog is sorted by OptionId to give
		// All() the source file's ascending order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJSkillOptionRow* Row = Table->FindRow<FLXJSkillOptionRow>(Pair.Key, TEXT("LXJSkillOptions.All"), false);
			if (Row)
			{
				Entries.Add(MakeSkillOptionDef(*Row));
			}
		}
		Entries.Sort([](const FLXJSkillOptionDef& A, const FLXJSkillOptionDef& B)
		{
			return A.OptionId < B.OptionId;
		});
		return Entries;
	}

	/** All 27 client rows, sorted by OptionId. Built once, on first use, from DT_SkillOptionList. */
	const TArray<FLXJSkillOptionDef>& SkillOptionCatalog()
	{
		static const TArray<FLXJSkillOptionDef> Entries = BuildSkillOptionCatalog();
		return Entries;
	}
}

const TArray<FLXJSkillOptionDef>& LXJSkillOptions::All()
{
	return SkillOptionCatalog();
}

const FLXJSkillOptionDef* LXJSkillOptions::FindByOptionId(int32 OptionId)
{
	for (const FLXJSkillOptionDef& Entry : SkillOptionCatalog())
	{
		if (Entry.OptionId == OptionId)
		{
			return &Entry;
		}
	}
	return nullptr;
}

const FLXJSkillOptionDef* LXJSkillOptions::FindByOptionSkillId(int32 OptionSkillId)
{
	for (const FLXJSkillOptionDef& Entry : SkillOptionCatalog())
	{
		if (Entry.OptionSkillId == OptionSkillId)
		{
			return &Entry;
		}
	}
	return nullptr;
}
