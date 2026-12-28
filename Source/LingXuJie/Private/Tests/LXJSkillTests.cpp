#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJSkills.h"
#include "LXJSkillTable.h"
#include "Engine/DataTable.h"

// LXJ-611: the imported DataTable asset is the contract: all 1907 client SkillList rows, with the
// literal client values on the anchor rows (SkillId/DisplayName decoded, EffectScript1-3 = the
// .beff names of source columns 24/25/28, "0" when the client stores 0).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJSkillTableTest, "LingXuJie.Skill.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJSkillTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr, TEXT("/Game/Data/DT_Skill.DT_Skill"));
	if (!TestNotNull(TEXT("skill table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 1907 client SkillList rows are present"), Table->GetRowMap().Num(), 1907);

	struct FAnchor
	{
		int32 SkillId;
		const TCHAR* DisplayName;
		const TCHAR* EffectScript1;
		const TCHAR* EffectScript2;
		const TCHAR* EffectScript3;
	};
	const FAnchor Anchors[] = {
		{ 1, TEXT("剑术连击1"), TEXT("0"), TEXT("m_combo_gum01.beff"), TEXT("0") },
		{ 1001, TEXT("风雷破"), TEXT("m_mu00_010.beff"), TEXT("m_mu10_003.beff"), TEXT("0") },
		{ 1204, TEXT("罗汉伏魔功_1层"), TEXT("0"), TEXT("m_mu13_001_h.beff"), TEXT("0") },
		{ 1300, TEXT("L001_1.MOD"), TEXT("0"), TEXT("M001_attack1.beff"), TEXT("0") },
		{ 1301, TEXT("L001_2.MOD"), TEXT("0"), TEXT("M001_attack2.beff"), TEXT("0") },
		{ 5000, TEXT("罗汉伏魔功_5层"), TEXT("0"), TEXT("m_mu13_001_h.beff"), TEXT("0") },
		{ 10800, TEXT("?????"), TEXT("t_mu00_008.beff"), TEXT("t_mu08_002.beff"), TEXT("maintain_slow_s.beff") },
		{ 16005, TEXT("???"), TEXT("0"), TEXT("t_co_012.beff"), TEXT("0") },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FString RowName = FString::FromInt(Anchor.SkillId);
		const FLXJSkillRow* Row = Table->FindRow<FLXJSkillRow>(FName(*RowName), TEXT("SkillTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %d exists"), Anchor.SkillId), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %d"), Anchor.SkillId);
		TestEqual(*FString::Printf(TEXT("%s SkillId"), *Tag), Row->SkillId, Anchor.SkillId);
		TestEqual(*FString::Printf(TEXT("%s DisplayName"), *Tag), Row->DisplayName, FString(Anchor.DisplayName));
		TestEqual(*FString::Printf(TEXT("%s EffectScript1"), *Tag), Row->EffectScript1, FString(Anchor.EffectScript1));
		TestEqual(*FString::Printf(TEXT("%s EffectScript2"), *Tag), Row->EffectScript2, FString(Anchor.EffectScript2));
		TestEqual(*FString::Printf(TEXT("%s EffectScript3"), *Tag), Row->EffectScript3, FString(Anchor.EffectScript3));
	}
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJSkillRow* Row = Table->FindRow<FLXJSkillRow>(Pair.Key, TEXT("SkillTableTest"), false);
		if (Row)
		{
			TestEqual(*FString::Printf(TEXT("row %s name is the decimal SkillId"), *Pair.Key.ToString()),
				Pair.Key.ToString(), FString::FromInt(Row->SkillId));
		}
	}
	return true;
}

// LXJ-611: the C++ reader is filled from DT_Skill and returns null for unknown ids.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJSkillReaderTest, "LingXuJie.Skill.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJSkillReaderTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("reader exposes all 1907 rows"), LXJSkills::All().Num(), 1907);

	const FLXJSkillDef* FengLei = LXJSkills::FindSkill(1001);
	if (TestNotNull(TEXT("skill 1001 exists"), FengLei))
	{
		TestEqual(TEXT("skill 1001 DisplayName"), FengLei->DisplayName, FString(TEXT("风雷破")));
		TestEqual(TEXT("skill 1001 EffectScript1"), FengLei->EffectScript1, FString(TEXT("m_mu00_010.beff")));
		TestEqual(TEXT("skill 1001 EffectScript2"), FengLei->EffectScript2, FString(TEXT("m_mu10_003.beff")));
		TestEqual(TEXT("skill 1001 EffectScript3"), FengLei->EffectScript3, FString(TEXT("0")));
	}

	const FLXJSkillDef* First = LXJSkills::FindSkill(1);
	if (TestNotNull(TEXT("skill 1 exists"), First))
	{
		TestEqual(TEXT("skill 1 DisplayName"), First->DisplayName, FString(TEXT("剑术连击1")));
		TestEqual(TEXT("skill 1 EffectScript2"), First->EffectScript2, FString(TEXT("m_combo_gum01.beff")));
	}

	const FLXJSkillDef* Slow = LXJSkills::FindSkill(10800);
	if (TestNotNull(TEXT("skill 10800 exists"), Slow))
	{
		TestEqual(TEXT("skill 10800 EffectScript3"), Slow->EffectScript3, FString(TEXT("maintain_slow_s.beff")));
	}

	TestNull(TEXT("skill id 999999 is not in the client table"), LXJSkills::FindSkill(999999));
	TestNull(TEXT("skill id 0 is not a client row"), LXJSkills::FindSkill(0));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
