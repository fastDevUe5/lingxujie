#include "LXJJobSkillList.h"

#include "Engine/DataTable.h"
#include "LXJJobSkillListTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/JobSkillList.bin (LXJ-613).  Rows are keyed by the keyword without '#'.
	const TCHAR* const GJobSkillListTablePath = TEXT("/Game/Data/DT_JobSkillList.DT_JobSkillList");

	UDataTable* GetJobSkillListTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetPreLoadTable in LXJPreLoad.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GJobSkillListTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] JobSkillListTable: %s is missing; the job skill keyword groups stay empty until the table is imported"),
						GJobSkillListTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJJobSkillListDef MakeJobSkillListDef(const FLXJJobSkillListRow& Row)
	{
		FLXJJobSkillListDef Def;
		Def.Keyword = Row.Keyword;
		Def.SkillCount = Row.SkillCount;
		TArray<FString> Parts;
		Row.SkillIds.ParseIntoArray(Parts, TEXT(" "), true);
		Def.SkillIds.Reserve(Parts.Num());
		for (const FString& Part : Parts)
		{
			Def.SkillIds.Add(FCString::Atoi(*Part));
		}
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as LXJItems.cpp /
	// LXJMonsters.cpp / LXJMonsterInMap.cpp / LXJSkills.cpp / LXJPreLoad.cpp, whose
	// anonymous-namespace helpers would collide.
	TArray<FLXJJobSkillListDef> BuildJobSkillListCatalog()
	{
		TArray<FLXJJobSkillListDef> Groups;
		UDataTable* Table = GetJobSkillListTable();
		if (!Table)
		{
			return Groups;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJJobSkillListRow> so the row struct is checked by
		// the engine.  The row map order is not stable, so the catalog is sorted by the literal
		// keyword (#GEUKMA before #HWAKUNG) to give All() a deterministic order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJJobSkillListRow* Row = Table->FindRow<FLXJJobSkillListRow>(Pair.Key, TEXT("LXJJobSkillList.All"), false);
			if (Row)
			{
				Groups.Add(MakeJobSkillListDef(*Row));
			}
		}
		Groups.Sort([](const FLXJJobSkillListDef& A, const FLXJJobSkillListDef& B)
		{
			return A.Keyword < B.Keyword;
		});
		return Groups;
	}

	/** Both client rows, sorted by keyword. Built once, on first use, from DT_JobSkillList. */
	const TArray<FLXJJobSkillListDef>& JobSkillListCatalog()
	{
		static const TArray<FLXJJobSkillListDef> Groups = BuildJobSkillListCatalog();
		return Groups;
	}

	FString NormalizeJobSkillKeyword(const FString& Keyword)
	{
		FString Normalized = Keyword;
		Normalized.TrimStartAndEndInline();
		while (Normalized.StartsWith(TEXT("#")))
		{
			Normalized.RightChopInline(1);
		}
		return Normalized;
	}
}

const TArray<FLXJJobSkillListDef>& LXJJobSkillList::All()
{
	return JobSkillListCatalog();
}

const FLXJJobSkillListDef* LXJJobSkillList::FindKeyword(const FString& Keyword)
{
	const FString Wanted = NormalizeJobSkillKeyword(Keyword);
	for (const FLXJJobSkillListDef& Group : JobSkillListCatalog())
	{
		if (NormalizeJobSkillKeyword(Group.Keyword).Equals(Wanted, ESearchCase::IgnoreCase))
		{
			return &Group;
		}
	}
	return nullptr;
}
