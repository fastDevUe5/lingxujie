#include "LXJSkillTree.h"

#include "Engine/DataTable.h"
#include "LXJSkillTreeTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/skillTree.bin (LXJ-616).  Rows are keyed by the decimal base skill id.
	const TCHAR* const GSkillTreeTablePath = TEXT("/Game/Data/DT_SkillTree.DT_SkillTree");

	UDataTable* GetSkillTreeTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetPreLoadTable in LXJPreLoad.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GSkillTreeTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] SkillTreeTable: %s is missing; the skill tree pairs stay empty until the table is imported"),
						GSkillTreeTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJSkillTreeDef MakeSkillTreeDef(const FLXJSkillTreeRow& Row)
	{
		FLXJSkillTreeDef Def;
		Def.TreeName = Row.TreeName;
		Def.SkillId = Row.SkillId;
		Def.TrueSkillId = Row.TrueSkillId;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as LXJItems.cpp /
	// LXJMonsters.cpp / LXJMonsterInMap.cpp / LXJSkills.cpp / LXJPreLoad.cpp /
	// LXJJobSkillList.cpp, whose anonymous-namespace helpers would collide.
	TArray<FLXJSkillTreeDef> BuildSkillTreeCatalog()
	{
		TArray<FLXJSkillTreeDef> Pairs;
		UDataTable* Table = GetSkillTreeTable();
		if (!Table)
		{
			return Pairs;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJSkillTreeRow> so the row struct is checked by the
		// engine.  The row map order is not stable, so the catalog is sorted by the base skill id
		// (100, 101 ... 604) to give All() a deterministic order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJSkillTreeRow* Row = Table->FindRow<FLXJSkillTreeRow>(Pair.Key, TEXT("LXJSkillTree.All"), false);
			if (Row)
			{
				Pairs.Add(MakeSkillTreeDef(*Row));
			}
		}
		Pairs.Sort([](const FLXJSkillTreeDef& A, const FLXJSkillTreeDef& B)
		{
			return A.SkillId < B.SkillId;
		});
		return Pairs;
	}

	/** All 30 client rows, sorted by the base skill id. Built once, on first use, from DT_SkillTree. */
	const TArray<FLXJSkillTreeDef>& SkillTreeCatalog()
	{
		static const TArray<FLXJSkillTreeDef> Pairs = BuildSkillTreeCatalog();
		return Pairs;
	}
}

const TArray<FLXJSkillTreeDef>& LXJSkillTree::All()
{
	return SkillTreeCatalog();
}

const FLXJSkillTreeDef* LXJSkillTree::FindBySkillId(int32 SkillId)
{
	for (const FLXJSkillTreeDef& Pair : SkillTreeCatalog())
	{
		if (Pair.SkillId == SkillId)
		{
			return &Pair;
		}
	}
	return nullptr;
}

const FLXJSkillTreeDef* LXJSkillTree::FindByTrueSkillId(int32 TrueSkillId)
{
	for (const FLXJSkillTreeDef& Pair : SkillTreeCatalog())
	{
		if (Pair.TrueSkillId == TrueSkillId)
		{
			return &Pair;
		}
	}
	return nullptr;
}
