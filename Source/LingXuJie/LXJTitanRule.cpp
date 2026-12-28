#include "LXJTitanRule.h"

#include "Engine/DataTable.h"
#include "LXJTitanRuleTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/TitanRule.bin (LXJ-614).  Rows are keyed by the rule name without '#'.
	const TCHAR* const GTitanRuleTablePath = TEXT("/Game/Data/DT_TitanRule.DT_TitanRule");

	UDataTable* GetTitanRuleTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetJobSkillListTable in LXJJobSkillList.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GTitanRuleTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] TitanRuleTable: %s is missing; the titan rules stay empty until the table is imported"),
						GTitanRuleTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJTitanRuleDef MakeTitanRuleDef(const FLXJTitanRuleRow& Row)
	{
		FLXJTitanRuleDef Def;
		Def.RuleName = Row.RuleName;
		Def.Value = Row.Value;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as LXJItems.cpp /
	// LXJMonsters.cpp / LXJMonsterInMap.cpp / LXJSkills.cpp / LXJPreLoad.cpp /
	// LXJJobSkillList.cpp, whose anonymous-namespace helpers would collide.
	TArray<FLXJTitanRuleDef> BuildTitanRuleCatalog()
	{
		TArray<FLXJTitanRuleDef> Rules;
		UDataTable* Table = GetTitanRuleTable();
		if (!Table)
		{
			return Rules;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJTitanRuleRow> so the row struct is checked by the
		// engine.  The row map order is not stable, so the catalog is sorted by the literal rule
		// name (FUEL_CONVERTRATE_FROM_TITANVAMP before TITAN_VAMP_VALID_TIME) to give All() a
		// deterministic order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJTitanRuleRow* Row = Table->FindRow<FLXJTitanRuleRow>(Pair.Key, TEXT("LXJTitanRule.All"), false);
			if (Row)
			{
				Rules.Add(MakeTitanRuleDef(*Row));
			}
		}
		Rules.Sort([](const FLXJTitanRuleDef& A, const FLXJTitanRuleDef& B)
		{
			return A.RuleName < B.RuleName;
		});
		return Rules;
	}

	/** All 14 client rules, sorted by rule name. Built once, on first use, from DT_TitanRule. */
	const TArray<FLXJTitanRuleDef>& TitanRuleCatalog()
	{
		static const TArray<FLXJTitanRuleDef> Rules = BuildTitanRuleCatalog();
		return Rules;
	}

	FString NormalizeTitanRuleName(const FString& RuleName)
	{
		FString Normalized = RuleName;
		Normalized.TrimStartAndEndInline();
		while (Normalized.StartsWith(TEXT("#")))
		{
			Normalized.RightChopInline(1);
		}
		return Normalized;
	}
}

const TArray<FLXJTitanRuleDef>& LXJTitanRule::All()
{
	return TitanRuleCatalog();
}

const FLXJTitanRuleDef* LXJTitanRule::FindRule(const FString& RuleName)
{
	const FString Wanted = NormalizeTitanRuleName(RuleName);
	for (const FLXJTitanRuleDef& Rule : TitanRuleCatalog())
	{
		if (NormalizeTitanRuleName(Rule.RuleName).Equals(Wanted, ESearchCase::IgnoreCase))
		{
			return &Rule;
		}
	}
	return nullptr;
}

int32 LXJTitanRule::GetValue(const FString& RuleName, int32 DefaultValue)
{
	const FLXJTitanRuleDef* Rule = FindRule(RuleName);
	return Rule ? Rule->Value : DefaultValue;
}
