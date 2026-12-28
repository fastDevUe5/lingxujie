#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJTitanRule.h"
#include "LXJTitanRuleTable.h"
#include "Engine/DataTable.h"

// LXJ-614: the imported DataTable asset is the contract: the 14 client TitanRule.bin lines
// (#NAME<TAB>integer, values 5..600000), stored literally with the leading '#'.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJTitanRuleTableTest, "LingXuJie.TitanRule.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJTitanRuleTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr, TEXT("/Game/Data/DT_TitanRule.DT_TitanRule"));
	if (!TestNotNull(TEXT("titan rule table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 14 client TitanRule.bin rows are present"), Table->GetRowMap().Num(), 14);

	struct FAnchor
	{
		const TCHAR* RowName;
		const TCHAR* RuleName;
		int32 Value;
	};
	const FAnchor Anchors[] = {
		{ TEXT("TITAN_RECALL_VALID_TIME_ZEROFUEL"), TEXT("#TITAN_RECALL_VALID_TIME_ZEROFUEL"), 300000 },
		{ TEXT("TITAN_RECALL_VALID_TIME_SEAL"), TEXT("#TITAN_RECALL_VALID_TIME_SEAL"), 30000 },
		{ TEXT("TITAN_RECALL_VALID_TIME_GENERAL"), TEXT("#TITAN_RECALL_VALID_TIME_GENERAL"), 600000 },
		{ TEXT("TITAN_VAMP_VALID_TIME"), TEXT("#TITAN_VAMP_VALID_TIME"), 30000 },
		{ TEXT("TITAN_FUELRATE_FOR_VAMP"), TEXT("#TITAN_FUELRATE_FOR_VAMP"), 5 },
		{ TEXT("MASTER_LIFERATE_FROM_TITANVAMP"), TEXT("#MASTER_LIFERATE_FROM_TITANVAMP"), 50 },
		{ TEXT("FUEL_CONVERTRATE_FROM_TITANVAMP"), TEXT("#FUEL_CONVERTRATE_FROM_TITANVAMP"), 50 },
		{ TEXT("MASTER_LIFERATE_ALLOWFOR_TITANVAMP"), TEXT("#MASTER_LIFERATE_ALLOWFOR_TITANVAMP"), 80 },
		{ TEXT("MASTER_LIFERATE_FOR_TITANCALL"), TEXT("#MASTER_LIFERATE_FOR_TITANCALL"), 10 },
		{ TEXT("TITAN_DAMAGE_SHARERATE"), TEXT("#TITAN_DAMAGE_SHARERATE"), 90 },
		{ TEXT("PROB_DECREASE_ENDURANCE"), TEXT("#PROB_DECREASE_ENDURANCE"), 10 },
		{ TEXT("PROB_DECREASE_ARMOR_ENDURANCE_ATK"), TEXT("#PROB_DECREASE_ARMOR_ENDURANCE_ATK"), 20 },
		{ TEXT("PROB_DECREASE_ARMOR_ENDURANCE_DEF"), TEXT("#PROB_DECREASE_ARMOR_ENDURANCE_DEF"), 60 },
		{ TEXT("TITAN_MAINTAIN_TIME"), TEXT("#TITAN_MAINTAIN_TIME"), 45000 },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJTitanRuleRow* Row = Table->FindRow<FLXJTitanRuleRow>(FName(Anchor.RowName), TEXT("TitanRuleTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %s"), Anchor.RowName);
		TestEqual(*FString::Printf(TEXT("%s RuleName"), *Tag), Row->RuleName, FString(Anchor.RuleName));
		TestEqual(*FString::Printf(TEXT("%s Value"), *Tag), Row->Value, Anchor.Value);
	}
	TSet<FString> Names;
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJTitanRuleRow* Row = Table->FindRow<FLXJTitanRuleRow>(Pair.Key, TEXT("TitanRuleTableTest"), false);
		if (Row)
		{
			TestEqual(*FString::Printf(TEXT("row %s name is the rule name without '#'"), *Pair.Key.ToString()),
				Pair.Key.ToString(), Row->RuleName.RightChop(1));
			Names.Add(Row->RuleName);
		}
	}
	TestEqual(TEXT("all 14 rule names are distinct"), Names.Num(), 14);
	return true;
}

// LXJ-614: the C++ reader is filled from DT_TitanRule, sorts rules by name, accepts names with
// or without '#' and falls back to the supplied default.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJTitanRuleReaderTest, "LingXuJie.TitanRule.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJTitanRuleReaderTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("reader exposes all 14 rows"), LXJTitanRule::All().Num(), 14);
	if (LXJTitanRule::All().Num() == 14)
	{
		TestEqual(TEXT("row 0 is sorted first by rule name"), LXJTitanRule::All()[0].RuleName, FString(TEXT("#FUEL_CONVERTRATE_FROM_TITANVAMP")));
		TestEqual(TEXT("row 0 value"), LXJTitanRule::All()[0].Value, 50);
		TestEqual(TEXT("last row is sorted last by rule name"), LXJTitanRule::All()[13].RuleName, FString(TEXT("#TITAN_VAMP_VALID_TIME")));
		TestEqual(TEXT("last row value"), LXJTitanRule::All()[13].Value, 30000);
	}

	const FLXJTitanRuleDef* ByHash = LXJTitanRule::FindRule(TEXT("#TITAN_MAINTAIN_TIME"));
	const FLXJTitanRuleDef* WithoutHash = LXJTitanRule::FindRule(TEXT("TITAN_MAINTAIN_TIME"));
	const FLXJTitanRuleDef* Lower = LXJTitanRule::FindRule(TEXT("titan_maintain_time"));
	if (TestNotNull(TEXT("#TITAN_MAINTAIN_TIME exists"), ByHash))
	{
		TestEqual(TEXT("TITAN_MAINTAIN_TIME value"), ByHash->Value, 45000);
		TestTrue(TEXT("rule lookup ignores a missing '#'"), WithoutHash == ByHash);
		TestTrue(TEXT("rule lookup ignores case"), Lower == ByHash);
	}

	const FLXJTitanRuleDef* EnduranceAtk = LXJTitanRule::FindRule(TEXT("#PROB_DECREASE_ARMOR_ENDURANCE_ATK"));
	if (TestNotNull(TEXT("#PROB_DECREASE_ARMOR_ENDURANCE_ATK exists"), EnduranceAtk))
	{
		TestEqual(TEXT("PROB_DECREASE_ARMOR_ENDURANCE_ATK value"), EnduranceAtk->Value, 20);
	}
	TestEqual(TEXT("GetValue returns the literal value"), LXJTitanRule::GetValue(TEXT("TITAN_DAMAGE_SHARERATE"), 0), 90);
	TestEqual(TEXT("GetValue returns the default for an unknown rule"), LXJTitanRule::GetValue(TEXT("NO_SUCH_RULE"), -7), -7);
	TestNull(TEXT("unknown rule is not found"), LXJTitanRule::FindRule(TEXT("#NOPE")));
	TestNull(TEXT("empty rule is not found"), LXJTitanRule::FindRule(TEXT("")));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
