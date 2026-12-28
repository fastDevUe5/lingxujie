#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJMonster.h"
#include "LXJMonsterTable.h"
#include "LXJMonsters.h"
#include "Engine/DataTable.h"

// LXJ-609: the imported DataTable asset is the contract: all 659 client MonsterList rows, with the
// literal client values on the anchor rows (8 columns that have evidence in the source).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJMonsterTableTest, "LingXuJie.Monsters.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJMonsterTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr, TEXT("/Game/Data/DT_Monster.DT_Monster"));
	if (!TestNotNull(TEXT("monster table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 659 client MonsterList rows are present"), Table->GetRowMap().Num(), 659);

	struct FAnchor
	{
		int32 MonsterId;
		const TCHAR* Name;
		const TCHAR* ChxName;
		int32 Skill1;
		int32 Skill2;
		const TCHAR* HitEffect;
		const TCHAR* Die2Effect;
		const TCHAR* DieEffect;
	};
	const FAnchor Anchors[] = {
		{ 1, TEXT("小呆呆"), TEXT("L001.chx"), 1300, 1301, TEXT("M001_hit.beff"), TEXT("M001_die2.beff"), TEXT("M001_die.beff") },
		{ 6, TEXT("干尸"), TEXT("L006.chx"), 1310, 1311, TEXT("M006_hit.beff"), TEXT("M006_die2.beff"), TEXT("M006_die.beff") },
		{ 7, TEXT("巨双"), TEXT("L007.chx"), 1312, 1313, TEXT("M007_hit.beff"), TEXT("M007_die2.beff"), TEXT("M007_die.beff") },
		{ 21, TEXT("烛龙"), TEXT("L021.chx"), 1340, 1341, TEXT("M021_hit.beff"), TEXT("M021_die2.beff"), TEXT("M021_die.beff") },
		{ 100, TEXT("剑僵"), TEXT("L100.chx"), 1498, 1499, TEXT("M100_hit.beff"), TEXT("M100_die2.beff"), TEXT("M100_die.beff") },
		{ 500, TEXT("后门"), TEXT("L484.chx"), 0, 0, TEXT("M484_hit.beff"), TEXT("M484_die.beff"), TEXT("M484_die.beff") },
		{ 836, TEXT("百毒蜘蛛"), TEXT("L836.chx"), 2862, 2863, TEXT("M222_hit.beff"), TEXT("M222_die2.beff"), TEXT("M222_die.beff") },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FString RowName = FString::FromInt(Anchor.MonsterId);
		const FLXJMonsterRow* Row = Table->FindRow<FLXJMonsterRow>(FName(*RowName), TEXT("MonsterTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %d exists"), Anchor.MonsterId), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %d"), Anchor.MonsterId);
		TestEqual(*FString::Printf(TEXT("%s MonsterId"), *Tag), Row->MonsterId, Anchor.MonsterId);
		TestEqual(*FString::Printf(TEXT("%s DisplayName"), *Tag), Row->DisplayName, FString(Anchor.Name));
		TestEqual(*FString::Printf(TEXT("%s ChxName"), *Tag), Row->ChxName, FString(Anchor.ChxName));
		TestEqual(*FString::Printf(TEXT("%s Skill1"), *Tag), Row->Skill1, Anchor.Skill1);
		TestEqual(*FString::Printf(TEXT("%s Skill2"), *Tag), Row->Skill2, Anchor.Skill2);
		TestEqual(*FString::Printf(TEXT("%s HitEffect"), *Tag), Row->HitEffect, FString(Anchor.HitEffect));
		TestEqual(*FString::Printf(TEXT("%s Die2Effect"), *Tag), Row->Die2Effect, FString(Anchor.Die2Effect));
		TestEqual(*FString::Printf(TEXT("%s DieEffect"), *Tag), Row->DieEffect, FString(Anchor.DieEffect));
	}
	return true;
}

// LXJ-609: the C++ reader is filled from DT_Monster and returns null for unknown ids.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJMonsterReaderTest, "LingXuJie.Monsters.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJMonsterReaderTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("reader exposes all 659 rows"), LXJMonsters::All().Num(), 659);

	const FLXJMonsterDef* Small = LXJMonsters::FindMonster(1);
	if (TestNotNull(TEXT("monster 1 exists"), Small))
	{
		TestEqual(TEXT("monster 1 DisplayName"), Small->DisplayName, FString(TEXT("小呆呆")));
		TestEqual(TEXT("monster 1 ChxName"), Small->ChxName, FString(TEXT("L001.chx")));
		TestEqual(TEXT("monster 1 Skill1"), Small->Skill1, 1300);
		TestEqual(TEXT("monster 1 Skill2"), Small->Skill2, 1301);
		TestEqual(TEXT("monster 1 HitEffect"), Small->HitEffect, FString(TEXT("M001_hit.beff")));
	}

	const FLXJMonsterDef* NoSkills = LXJMonsters::FindMonster(500);
	if (TestNotNull(TEXT("monster 500 exists"), NoSkills))
	{
		TestEqual(TEXT("monster 500 name"), NoSkills->DisplayName, FString(TEXT("后门")));
		TestEqual(TEXT("monster 500 has no Skill1"), NoSkills->Skill1, 0);
		TestEqual(TEXT("monster 500 has no Skill2"), NoSkills->Skill2, 0);
	}

	TestNull(TEXT("monster id 0 is not a client row"), LXJMonsters::FindMonster(0));
	TestNull(TEXT("unknown monster ids return null"), LXJMonsters::FindMonster(99999));
	return true;
}

// LXJ-609: a bound monster shows its client name; an unbound one keeps the prototype placeholder.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJMonsterDisplayNameTest, "LingXuJie.Monsters.DisplayName",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJMonsterDisplayNameTest::RunTest(const FString& Parameters)
{
	ALXJMonster* Monster = NewObject<ALXJMonster>(GetTransientPackage());
	if (!TestNotNull(TEXT("monster constructs"), Monster))
	{
		return false;
	}
	Monster->MonsterId = 0;
	TestEqual(TEXT("unbound monster keeps the placeholder name"), Monster->GetMonsterDisplayName(), FString(TEXT("MONSTER")));
	Monster->MonsterId = 1;
	TestEqual(TEXT("bound monster uses the client name"), Monster->GetMonsterDisplayName(), FString(TEXT("小呆呆")));
	Monster->MonsterId = 99999;
	TestEqual(TEXT("unknown id falls back to the placeholder name"), Monster->GetMonsterDisplayName(), FString(TEXT("MONSTER")));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
