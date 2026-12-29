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

// LXJ-657: the 58 reader-aligned columns are filled on the anchor rows (evidence reader_order).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJMonsterAlignedColumnsTest, "LingXuJie.Monsters.AlignedColumns",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJMonsterAlignedColumnsTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr, TEXT("/Game/Data/DT_Monster.DT_Monster"));
	if (!TestNotNull(TEXT("monster table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("Monster.csv/DT_Monster exposes 67 columns (Name + 66 fields)"), Table->GetColumnTitles().Num(), 67);
	{
		const FLXJMonsterRow* Row = Table->FindRow<FLXJMonsterRow>(FName(TEXT("1")), TEXT("MonsterAlignedColumns"), false);
		if (TestNotNull(TEXT("row 1 exists"), Row))
		{
			TestEqual(TEXT("row 1 EngName"), Row->EngName, 0);
			TestEqual(TEXT("row 1 Level"), Row->Level, 1);
			TestEqual(TEXT("row 1 MoveDramaNum"), Row->MoveDramaNum, -1);
			TestEqual(TEXT("row 1 MotionId"), Row->MotionId, 0);
			TestEqual(TEXT("row 1 Scale"), Row->Scale, 1.0f, 0.0001f);
			TestEqual(TEXT("row 1 Gravity"), Row->Gravity, 20);
			TestEqual(TEXT("row 1 Weight"), Row->Weight, 1.0f, 0.0001f);
			TestEqual(TEXT("row 1 MonsterRadius"), Row->MonsterRadius, 60);
			TestEqual(TEXT("row 1 Life"), Row->Life, 62);
			TestEqual(TEXT("row 1 Shield"), Row->Shield, 31);
			TestEqual(TEXT("row 1 ExpPoint"), Row->ExpPoint, 1);
			TestEqual(TEXT("row 1 Tall"), Row->Tall, 165);
			TestEqual(TEXT("row 1 AttackPhysicalMin"), Row->AttackPhysicalMin, 35);
			TestEqual(TEXT("row 1 AttackPhysicalMax"), Row->AttackPhysicalMax, 42);
			TestEqual(TEXT("row 1 CriticalPercent"), Row->CriticalPercent, 0);
			TestEqual(TEXT("row 1 PhysicalDefense"), Row->PhysicalDefense, 26);
			TestEqual(TEXT("row 1 AttribResistFire"), Row->AttribResistFire, 2.6f, 0.0001f);
			TestEqual(TEXT("row 1 AttribResistWater"), Row->AttribResistWater, 2.6f, 0.0001f);
			TestEqual(TEXT("row 1 AttribResistTree"), Row->AttribResistTree, 2.6f, 0.0001f);
			TestEqual(TEXT("row 1 AttribResistIron"), Row->AttribResistIron, 2.6f, 0.0001f);
			TestEqual(TEXT("row 1 AttribResistEarth"), Row->AttribResistEarth, 2.6f, 0.0001f);
			TestEqual(TEXT("row 1 WalkMove"), Row->WalkMove, 200);
			TestEqual(TEXT("row 1 RunMove"), Row->RunMove, 360);
			TestEqual(TEXT("row 1 RunawayMove"), Row->RunawayMove, 400);
			TestEqual(TEXT("row 1 StandTime"), Row->StandTime, 1000);
			TestEqual(TEXT("row 1 StandRate"), Row->StandRate, 20);
			TestEqual(TEXT("row 1 WalkRate"), Row->WalkRate, 20);
			TestEqual(TEXT("row 1 RunRate"), Row->RunRate, 60);
			TestEqual(TEXT("row 1 DomainRange"), Row->DomainRange, 1700);
			TestEqual(TEXT("row 1 PursuitForgiveTime"), Row->PursuitForgiveTime, 14000);
			TestEqual(TEXT("row 1 PursuitForgiveDistance"), Row->PursuitForgiveDistance, 2000);
			TestEqual(TEXT("row 1 ForeAttack"), Row->ForeAttack, 0);
			TestEqual(TEXT("row 1 SearchPeriodicTime"), Row->SearchPeriodicTime, 500);
			TestEqual(TEXT("row 1 TargetSelect"), Row->TargetSelect, 0);
			TestEqual(TEXT("row 1 SearchRange"), Row->SearchRange, 1700);
			TestEqual(TEXT("row 1 SearchAngle"), Row->SearchAngle, 0);
			TestEqual(TEXT("row 1 TargetChange"), Row->TargetChange, 1);
			TestEqual(TEXT("row 1 AttackNum"), Row->AttackNum, 2);
			TestEqual(TEXT("row 1 AttackRate1"), Row->AttackRate1, 50);
			TestEqual(TEXT("row 1 AttackRate2"), Row->AttackRate2, 50);
			TestEqual(TEXT("row 1 MaxDropItemNum"), Row->MaxDropItemNum, 1);
			TestEqual(TEXT("row 1 RunawayLifeRate"), Row->RunawayLifeRate, 0.0f, 0.0001f);
			TestEqual(TEXT("row 1 RunawayRate"), Row->RunawayRate, 0);
			TestEqual(TEXT("row 1 RunawayHelpRate"), Row->RunawayHelpRate, 0);
			TestEqual(TEXT("row 1 RunawayDistance"), Row->RunawayDistance, 0);
			TestEqual(TEXT("row 1 Talk1"), Row->Talk1, 0);
			TestEqual(TEXT("row 1 Talk2"), Row->Talk2, 0);
			TestEqual(TEXT("row 1 Talk3"), Row->Talk3, 0);
			TestEqual(TEXT("row 1 HelpRequestCondition"), Row->HelpRequestCondition, 0);
			TestEqual(TEXT("row 1 HelpRequestDistance"), Row->HelpRequestDistance, 0);
			TestEqual(TEXT("row 1 HelpRequestTargetNum"), Row->HelpRequestTargetNum, 0);
			TestEqual(TEXT("row 1 RecallCondition"), Row->RecallCondition, 0);
			TestEqual(TEXT("row 1 RecallObjectID"), Row->RecallObjectID, 0);
			TestEqual(TEXT("row 1 RecallObjectNum"), Row->RecallObjectNum, 0);
			TestEqual(TEXT("row 1 InitHelpType"), Row->InitHelpType, 0);
			TestEqual(TEXT("row 1 Hearing"), Row->Hearing, 0);
			TestEqual(TEXT("row 1 HearingDistance"), Row->HearingDistance, 1870);
			TestEqual(TEXT("row 1 ObjectKind"), Row->ObjectKind, 32);
		}
	}
	{
		const FLXJMonsterRow* Row = Table->FindRow<FLXJMonsterRow>(FName(TEXT("500")), TEXT("MonsterAlignedColumns"), false);
		if (TestNotNull(TEXT("row 500 exists"), Row))
		{
			TestEqual(TEXT("row 500 EngName"), Row->EngName, 0);
			TestEqual(TEXT("row 500 Level"), Row->Level, 50);
			TestEqual(TEXT("row 500 MoveDramaNum"), Row->MoveDramaNum, -1);
			TestEqual(TEXT("row 500 MotionId"), Row->MotionId, 0);
			TestEqual(TEXT("row 500 Scale"), Row->Scale, 1.0f, 0.0001f);
			TestEqual(TEXT("row 500 Gravity"), Row->Gravity, 20);
			TestEqual(TEXT("row 500 Weight"), Row->Weight, 99.0f, 0.0001f);
			TestEqual(TEXT("row 500 MonsterRadius"), Row->MonsterRadius, 300);
			TestEqual(TEXT("row 500 Life"), Row->Life, 6060);
			TestEqual(TEXT("row 500 Shield"), Row->Shield, 3030);
			TestEqual(TEXT("row 500 ExpPoint"), Row->ExpPoint, 1);
			TestEqual(TEXT("row 500 Tall"), Row->Tall, 500);
			TestEqual(TEXT("row 500 AttackPhysicalMin"), Row->AttackPhysicalMin, 408);
			TestEqual(TEXT("row 500 AttackPhysicalMax"), Row->AttackPhysicalMax, 490);
			TestEqual(TEXT("row 500 CriticalPercent"), Row->CriticalPercent, 0);
			TestEqual(TEXT("row 500 PhysicalDefense"), Row->PhysicalDefense, 2525);
			TestEqual(TEXT("row 500 AttribResistFire"), Row->AttribResistFire, 252.5f, 0.0001f);
			TestEqual(TEXT("row 500 AttribResistWater"), Row->AttribResistWater, 252.5f, 0.0001f);
			TestEqual(TEXT("row 500 AttribResistTree"), Row->AttribResistTree, 252.5f, 0.0001f);
			TestEqual(TEXT("row 500 AttribResistIron"), Row->AttribResistIron, 252.5f, 0.0001f);
			TestEqual(TEXT("row 500 AttribResistEarth"), Row->AttribResistEarth, 252.5f, 0.0001f);
			TestEqual(TEXT("row 500 WalkMove"), Row->WalkMove, 0);
			TestEqual(TEXT("row 500 RunMove"), Row->RunMove, 0);
			TestEqual(TEXT("row 500 RunawayMove"), Row->RunawayMove, 0);
			TestEqual(TEXT("row 500 StandTime"), Row->StandTime, 10000);
			TestEqual(TEXT("row 500 StandRate"), Row->StandRate, 100);
			TestEqual(TEXT("row 500 WalkRate"), Row->WalkRate, 0);
			TestEqual(TEXT("row 500 RunRate"), Row->RunRate, 0);
			TestEqual(TEXT("row 500 DomainRange"), Row->DomainRange, 0);
			TestEqual(TEXT("row 500 PursuitForgiveTime"), Row->PursuitForgiveTime, 14000);
			TestEqual(TEXT("row 500 PursuitForgiveDistance"), Row->PursuitForgiveDistance, 2000);
			TestEqual(TEXT("row 500 ForeAttack"), Row->ForeAttack, 0);
			TestEqual(TEXT("row 500 SearchPeriodicTime"), Row->SearchPeriodicTime, 1500);
			TestEqual(TEXT("row 500 TargetSelect"), Row->TargetSelect, 1);
			TestEqual(TEXT("row 500 SearchRange"), Row->SearchRange, 186);
			TestEqual(TEXT("row 500 SearchAngle"), Row->SearchAngle, 0);
			TestEqual(TEXT("row 500 TargetChange"), Row->TargetChange, 1);
			TestEqual(TEXT("row 500 AttackNum"), Row->AttackNum, 0);
			TestEqual(TEXT("row 500 AttackRate1"), Row->AttackRate1, 0);
			TestEqual(TEXT("row 500 AttackRate2"), Row->AttackRate2, 0);
			TestEqual(TEXT("row 500 MaxDropItemNum"), Row->MaxDropItemNum, 1);
			TestEqual(TEXT("row 500 RunawayLifeRate"), Row->RunawayLifeRate, 0.0f, 0.0001f);
			TestEqual(TEXT("row 500 RunawayRate"), Row->RunawayRate, 0);
			TestEqual(TEXT("row 500 RunawayHelpRate"), Row->RunawayHelpRate, 0);
			TestEqual(TEXT("row 500 RunawayDistance"), Row->RunawayDistance, 0);
			TestEqual(TEXT("row 500 Talk1"), Row->Talk1, 0);
			TestEqual(TEXT("row 500 Talk2"), Row->Talk2, 0);
			TestEqual(TEXT("row 500 Talk3"), Row->Talk3, 0);
			TestEqual(TEXT("row 500 HelpRequestCondition"), Row->HelpRequestCondition, 0);
			TestEqual(TEXT("row 500 HelpRequestDistance"), Row->HelpRequestDistance, 0);
			TestEqual(TEXT("row 500 HelpRequestTargetNum"), Row->HelpRequestTargetNum, 0);
			TestEqual(TEXT("row 500 RecallCondition"), Row->RecallCondition, 0);
			TestEqual(TEXT("row 500 RecallObjectID"), Row->RecallObjectID, 0);
			TestEqual(TEXT("row 500 RecallObjectNum"), Row->RecallObjectNum, 0);
			TestEqual(TEXT("row 500 InitHelpType"), Row->InitHelpType, 0);
			TestEqual(TEXT("row 500 Hearing"), Row->Hearing, 0);
			TestEqual(TEXT("row 500 HearingDistance"), Row->HearingDistance, 0);
			TestEqual(TEXT("row 500 ObjectKind"), Row->ObjectKind, 32);
		}
	}
	{
		const FLXJMonsterRow* Row = Table->FindRow<FLXJMonsterRow>(FName(TEXT("836")), TEXT("MonsterAlignedColumns"), false);
		if (TestNotNull(TEXT("row 836 exists"), Row))
		{
			TestEqual(TEXT("row 836 EngName"), Row->EngName, 0);
			TestEqual(TEXT("row 836 Level"), Row->Level, 105);
			TestEqual(TEXT("row 836 MoveDramaNum"), Row->MoveDramaNum, -1);
			TestEqual(TEXT("row 836 MotionId"), Row->MotionId, 0);
			TestEqual(TEXT("row 836 Scale"), Row->Scale, 1.5f, 0.0001f);
			TestEqual(TEXT("row 836 Gravity"), Row->Gravity, 20);
			TestEqual(TEXT("row 836 Weight"), Row->Weight, 1.0f, 0.0001f);
			TestEqual(TEXT("row 836 MonsterRadius"), Row->MonsterRadius, 200);
			TestEqual(TEXT("row 836 Life"), Row->Life, 518736);
			TestEqual(TEXT("row 836 Shield"), Row->Shield, 259368);
			TestEqual(TEXT("row 836 ExpPoint"), Row->ExpPoint, 1);
			TestEqual(TEXT("row 836 Tall"), Row->Tall, 200);
			TestEqual(TEXT("row 836 AttackPhysicalMin"), Row->AttackPhysicalMin, 20159);
			TestEqual(TEXT("row 836 AttackPhysicalMax"), Row->AttackPhysicalMax, 24191);
			TestEqual(TEXT("row 836 CriticalPercent"), Row->CriticalPercent, 150);
			TestEqual(TEXT("row 836 PhysicalDefense"), Row->PhysicalDefense, 216140);
			TestEqual(TEXT("row 836 AttribResistFire"), Row->AttribResistFire, 21614.0f, 0.0001f);
			TestEqual(TEXT("row 836 AttribResistWater"), Row->AttribResistWater, 21614.0f, 0.0001f);
			TestEqual(TEXT("row 836 AttribResistTree"), Row->AttribResistTree, 21614.0f, 0.0001f);
			TestEqual(TEXT("row 836 AttribResistIron"), Row->AttribResistIron, 21614.0f, 0.0001f);
			TestEqual(TEXT("row 836 AttribResistEarth"), Row->AttribResistEarth, 21614.0f, 0.0001f);
			TestEqual(TEXT("row 836 WalkMove"), Row->WalkMove, 250);
			TestEqual(TEXT("row 836 RunMove"), Row->RunMove, 380);
			TestEqual(TEXT("row 836 RunawayMove"), Row->RunawayMove, 450);
			TestEqual(TEXT("row 836 StandTime"), Row->StandTime, 1000);
			TestEqual(TEXT("row 836 StandRate"), Row->StandRate, 0);
			TestEqual(TEXT("row 836 WalkRate"), Row->WalkRate, 0);
			TestEqual(TEXT("row 836 RunRate"), Row->RunRate, 100);
			TestEqual(TEXT("row 836 DomainRange"), Row->DomainRange, 10);
			TestEqual(TEXT("row 836 PursuitForgiveTime"), Row->PursuitForgiveTime, 15000);
			TestEqual(TEXT("row 836 PursuitForgiveDistance"), Row->PursuitForgiveDistance, 5500);
			TestEqual(TEXT("row 836 ForeAttack"), Row->ForeAttack, 1);
			TestEqual(TEXT("row 836 SearchPeriodicTime"), Row->SearchPeriodicTime, 1000);
			TestEqual(TEXT("row 836 TargetSelect"), Row->TargetSelect, 0);
			TestEqual(TEXT("row 836 SearchRange"), Row->SearchRange, 1000);
			TestEqual(TEXT("row 836 SearchAngle"), Row->SearchAngle, 0);
			TestEqual(TEXT("row 836 TargetChange"), Row->TargetChange, 1);
			TestEqual(TEXT("row 836 AttackNum"), Row->AttackNum, 2);
			TestEqual(TEXT("row 836 AttackRate1"), Row->AttackRate1, 50);
			TestEqual(TEXT("row 836 AttackRate2"), Row->AttackRate2, 50);
			TestEqual(TEXT("row 836 MaxDropItemNum"), Row->MaxDropItemNum, 1);
			TestEqual(TEXT("row 836 RunawayLifeRate"), Row->RunawayLifeRate, 0.0f, 0.0001f);
			TestEqual(TEXT("row 836 RunawayRate"), Row->RunawayRate, 0);
			TestEqual(TEXT("row 836 RunawayHelpRate"), Row->RunawayHelpRate, 0);
			TestEqual(TEXT("row 836 RunawayDistance"), Row->RunawayDistance, 0);
			TestEqual(TEXT("row 836 Talk1"), Row->Talk1, 0);
			TestEqual(TEXT("row 836 Talk2"), Row->Talk2, 0);
			TestEqual(TEXT("row 836 Talk3"), Row->Talk3, 0);
			TestEqual(TEXT("row 836 HelpRequestCondition"), Row->HelpRequestCondition, 0);
			TestEqual(TEXT("row 836 HelpRequestDistance"), Row->HelpRequestDistance, 0);
			TestEqual(TEXT("row 836 HelpRequestTargetNum"), Row->HelpRequestTargetNum, 0);
			TestEqual(TEXT("row 836 RecallCondition"), Row->RecallCondition, 0);
			TestEqual(TEXT("row 836 RecallObjectID"), Row->RecallObjectID, 0);
			TestEqual(TEXT("row 836 RecallObjectNum"), Row->RecallObjectNum, 0);
			TestEqual(TEXT("row 836 InitHelpType"), Row->InitHelpType, 4);
			TestEqual(TEXT("row 836 Hearing"), Row->Hearing, 1);
			TestEqual(TEXT("row 836 HearingDistance"), Row->HearingDistance, 1000);
			TestEqual(TEXT("row 836 ObjectKind"), Row->ObjectKind, 36);
		}
	}
	{
		const FLXJMonsterDef* Def = LXJMonsters::FindMonster(836);
		if (TestNotNull(TEXT("reader monster 836 exists"), Def))
		{
			TestEqual(TEXT("reader 836 ObjectKind"), Def->ObjectKind, 36);
			TestEqual(TEXT("reader 836 HearingDistance"), Def->HearingDistance, 1000);
			TestEqual(TEXT("reader 836 Scale"), Def->Scale, 1.5f, 0.0001f);
			TestEqual(TEXT("reader 836 AttackPhysicalMax"), Def->AttackPhysicalMax, 24191);
			TestEqual(TEXT("reader 836 MaxDropItemNum"), Def->MaxDropItemNum, 1);
		}
	}
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
