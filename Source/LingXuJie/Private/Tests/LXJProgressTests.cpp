#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJCombatComponent.h"
#include "LXJHealthComponent.h"
#include "LXJProgressComponent.h"
#include "LXJLevelExpTable.h"
#include "Engine/DataTable.h"

namespace
{
	/** A bare progress component with no owner: the stat rewards are then no-ops. */
	ULXJProgressComponent* MakeProgress()
	{
		return NewObject<ULXJProgressComponent>(GetTransientPackage());
	}
}

// The curve itself: every level must cost more than the one before, and stay finite.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJProgressCurveTest, "LingXuJie.Progress.ExperienceCurve",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJProgressCurveTest::RunTest(const FString& Parameters)
{
	// LXJ-607: the anchors are the fixed client's characterExpPoint values (Assets/Data/LevelExp.csv).
	TestEqual(TEXT("level 1 -> 2 costs the client's 12"),
		ULXJProgressComponent::ExperienceRequiredForLevelExact(1), int64(12));
	TestEqual(TEXT("level 2 -> 3 costs the client's 33"),
		ULXJProgressComponent::ExperienceRequiredForLevelExact(2), int64(33));
	TestEqual(TEXT("level 3 -> 4 costs the client's 80"),
		ULXJProgressComponent::ExperienceRequiredForLevelExact(3), int64(80));
	TestEqual(TEXT("level 4 -> 5 costs the client's 147"),
		ULXJProgressComponent::ExperienceRequiredForLevelExact(4), int64(147));
	TestEqual(TEXT("level 5 -> 6 costs the client's 236"),
		ULXJProgressComponent::ExperienceRequiredForLevelExact(5), int64(236));
	TestEqual(TEXT("level 10 -> 11 costs the client's 1662"),
		ULXJProgressComponent::ExperienceRequiredForLevelExact(10), int64(1662));
	TestEqual(TEXT("level 30 -> 31 costs the client's 115342"),
		ULXJProgressComponent::ExperienceRequiredForLevelExact(30), int64(115342));
	TestEqual(TEXT("level 59 -> 60 costs the client's 30564588"),
		ULXJProgressComponent::ExperienceRequiredForLevelExact(59), int64(30564588));
	TestEqual(TEXT("level 60 row is the client's 36618471"),
		ULXJProgressComponent::ExperienceRequiredForLevelExact(60), int64(36618471));

	for (int32 Level = 1; Level < ULXJProgressComponent::LevelCap; ++Level)
	{
		const int64 Current = ULXJProgressComponent::ExperienceRequiredForLevelExact(Level);
		const int64 Next = ULXJProgressComponent::ExperienceRequiredForLevelExact(Level + 1);
		if (!TestTrue(FString::Printf(TEXT("level %d cost grows (%d -> %d)"),
			Level, static_cast<int32>(Current), static_cast<int32>(Next)), Next > Current))
		{
			break;
		}
	}

	// Out-of-range levels are clamped instead of reading garbage.
	TestEqual(TEXT("level 0 clamps to level 1 cost"),
		ULXJProgressComponent::ExperienceRequiredForLevelExact(0), ULXJProgressComponent::ExperienceRequiredForLevelExact(1));
	TestEqual(TEXT("above cap clamps to cap cost"),
		ULXJProgressComponent::ExperienceRequiredForLevelExact(999), ULXJProgressComponent::ExperienceRequiredForLevelExact(ULXJProgressComponent::LevelCap));

	return true;
}

// The imported DataTable asset is the contract: it must hold the client's full 100-row curve.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJLevelExpTableTest, "LingXuJie.Progress.LevelExpTable",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJLevelExpTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_LevelExp.DT_LevelExp"));
	if (!TestNotNull(TEXT("level exp table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 100 client rows are present"), Table->GetRowMap().Num(), 100);

	const FLXJLevelExpRow* First = Table->FindRow<FLXJLevelExpRow>(FName(TEXT("1")), TEXT("LevelExpTableTest"), false);
	if (TestNotNull(TEXT("row 1 exists"), First))
	{
		TestEqual(TEXT("row 1 keeps its level"), First->Level, 1);
		TestEqual(TEXT("row 1 requires the client's 12 exp"), First->ExpRequired, int64(12));
	}
	const FLXJLevelExpRow* Last = Table->FindRow<FLXJLevelExpRow>(FName(TEXT("100")), TEXT("LevelExpTableTest"), false);
	if (TestNotNull(TEXT("row 100 exists"), Last))
	{
		TestEqual(TEXT("row 100 keeps its level"), Last->Level, 100);
		TestEqual(TEXT("row 100 is the client's 5089088105 exp (beyond int32)"), Last->ExpRequired, int64(5089088105));
	}
	return true;
}

// Adding experience rolls level ups and keeps the remainder.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJProgressLevelUpTest, "LingXuJie.Progress.AddExperienceLevelsUp",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJProgressLevelUpTest::RunTest(const FString& Parameters)
{
	ULXJProgressComponent* Progress = MakeProgress();

	TestEqual(TEXT("starts at level 1"), Progress->GetLevel(), 1);
	TestEqual(TEXT("starts with 0 exp"), Progress->GetExperience(), 0.f);

	// The client's level 1 -> 2 cost is 12: 10 is below it.
	TestEqual(TEXT("10 exp is not a level"), Progress->AddExperience(10.f), 0);
	TestEqual(TEXT("level unchanged"), Progress->GetLevel(), 1);
	TestEqual(TEXT("exp banked"), Progress->GetExperience(), 10.f);

	// 10 + 2 = 12 reaches the exact client cost for level 2.
	TestEqual(TEXT("one level gained"), Progress->AddExperience(2.f), 1);
	TestEqual(TEXT("now level 2"), Progress->GetLevel(), 2);
	TestEqual(TEXT("exact cost leaves nothing banked"), Progress->GetExperience(), 0.f);
	TestEqual(TEXT("next level costs the client's 33"), Progress->GetExperienceToNextLevel(), 33.f);

	// One fat reward chains several level ups: 33 (L2->3) + 80 (L3->4) + 147 (L4->5) = 260.
	const int32 BigLevels = Progress->AddExperience(262.f);
	TestEqual(TEXT("three more levels in one grant"), BigLevels, 3);
	TestEqual(TEXT("now level 5"), Progress->GetLevel(), 5);
	TestEqual(TEXT("2 exp left over"), Progress->GetExperience(), 2.f);

	// Negative/zero rewards are ignored rather than eating bar progress.
	TestEqual(TEXT("zero exp gains nothing"), Progress->AddExperience(0.f), 0);
	TestEqual(TEXT("negative exp gains nothing"), Progress->AddExperience(-500.f), 0);
	TestEqual(TEXT("level survived bad input"), Progress->GetLevel(), 5);

	return true;
}

// The level cap is a hard stop: no overflow exp, no runaway levels.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJProgressCapTest, "LingXuJie.Progress.LevelCap",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJProgressCapTest::RunTest(const FString& Parameters)
{
	ULXJProgressComponent* Progress = MakeProgress();

	// 1..59 totals 181,048,074 exp in the client's table; 200,000,000 is enough to hit the cap.
	Progress->AddExperience(200000000.f);
	TestEqual(TEXT("stopped at the cap"), Progress->GetLevel(), ULXJProgressComponent::LevelCap);
	TestTrue(TEXT("reports max level"), Progress->IsMaxLevel());
	TestEqual(TEXT("no exp banked once capped"), Progress->GetExperience(), 0.f);
	TestEqual(TEXT("bar reads full"), Progress->GetExperiencePercent(), 1.f);
	TestEqual(TEXT("further exp is discarded"), Progress->AddExperience(500.f), 0);
	TestEqual(TEXT("level stays capped"), Progress->GetLevel(), ULXJProgressComponent::LevelCap);

	return true;
}

// Level-up flash drives the HUD banner and must not stick around.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJProgressFlashTest, "LingXuJie.Progress.LevelUpFlash",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJProgressFlashTest::RunTest(const FString& Parameters)
{
	ULXJProgressComponent* Progress = MakeProgress();
	TestEqual(TEXT("no flash before a level up"), Progress->GetLevelUpFlashPercent(), 0.f);

	Progress->AddExperience(12.f);
	TestTrue(TEXT("flash starts after level up"), Progress->GetLevelUpFlashPercent() > 0.9f);

	Progress->AdvanceLevelUpFlash(0.8f);
	const float Halfway = Progress->GetLevelUpFlashPercent();
	TestTrue(TEXT("flash decays"), Halfway < 0.9f && Halfway > 0.f);

	Progress->AdvanceLevelUpFlash(5.f);
	TestEqual(TEXT("flash expires"), Progress->GetLevelUpFlashPercent(), 0.f);

	return true;
}

// A kill reward only lands when the killer can actually gain experience.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJProgressKillRewardTest, "LingXuJie.Progress.KillReward",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJProgressKillRewardTest::RunTest(const FString& Parameters)
{
	// No killer (environmental damage) and no reward must both be silent no-ops.
	ULXJProgressComponent::GrantKillReward(nullptr, 50.f);
	ULXJProgressComponent::GrantKillReward(nullptr, 0.f);

	TestTrue(TEXT("null killer did not crash"), true);
	return true;
}

// Level ups must move the real stats: health bar grows and damage multiplier rises.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJProgressStatRewardTest, "LingXuJie.Progress.StatRewards",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJProgressStatRewardTest::RunTest(const FString& Parameters)
{
	// Components are bound explicitly (like the player character does in its constructor),
	// so the test needs no world, no actor and no registered component.
	ULXJHealthComponent* Health = NewObject<ULXJHealthComponent>(GetTransientPackage());
	ULXJCombatComponent* Combat = NewObject<ULXJCombatComponent>(GetTransientPackage());
	ULXJProgressComponent* Progress = NewObject<ULXJProgressComponent>(GetTransientPackage());
	Progress->SetStatTargets(Health, Combat);

	Health->MaxHealth = 300.f;
	Health->ResetHealth();

	const float BaseMultiplier = Combat->GetDamageMultiplier();
	TestEqual(TEXT("starts at x1 damage"), BaseMultiplier, 1.f);
	TestEqual(TEXT("starts at full health"), Health->GetHealth(), 300.f);

	Progress->AddExperience(12.f);

	TestEqual(TEXT("level 2"), Progress->GetLevel(), 2);
	TestEqual(TEXT("max health grew by the per-level amount"), Health->GetMaxHealth(), 300.f + Progress->MaxHealthPerLevel);
	TestEqual(TEXT("current health healed by the same amount"), Health->GetHealth(), 300.f + Progress->MaxHealthPerLevel);
	TestTrue(TEXT("attack bonus applied"), Combat->GetAttackPercent() > 0.f);
	TestTrue(TEXT("damage multiplier above 1"), Combat->GetDamageMultiplier() > 1.f);

	// Two levels later the buffs must stack, not replace each other.
	Progress->AddExperience(33.f + 80.f);
	TestEqual(TEXT("level 4"), Progress->GetLevel(), 4);
	TestEqual(TEXT("max health stacks"), Health->GetMaxHealth(), 300.f + Progress->MaxHealthPerLevel * 3.f);
	TestEqual(TEXT("attack bonus stacks"), Combat->GetAttackPercent(), Progress->AttackPercentPerLevel * 3.f);

	return true;
}

// LXJ-600: entering the world from a roster level initializes progress and stats without level-up feedback.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJProgressInitializeLevelTest, "LingXuJie.Progress.InitializeLevel",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJProgressInitializeLevelTest::RunTest(const FString& Parameters)
{
	ULXJHealthComponent* Health = NewObject<ULXJHealthComponent>(GetTransientPackage());
	ULXJCombatComponent* Combat = NewObject<ULXJCombatComponent>(GetTransientPackage());
	ULXJProgressComponent* Progress = NewObject<ULXJProgressComponent>(GetTransientPackage());
	Progress->SetStatTargets(Health, Combat);
	Health->MaxHealth = 300.f;
	Health->ResetHealth();

	int32 LevelUpEvents = 0;
	Progress->OnLevelUp.AddLambda([&LevelUpEvents](int32 /*NewLevel*/, AActor* /*Owner*/)
	{
		++LevelUpEvents;
	});

	// Level 4 = 3 gained levels worth of stats (300 + 3*18 max health, 3*4% attack).
	Progress->InitializeLevel(4);
	TestEqual(TEXT("initialized level"), Progress->GetLevel(), 4);
	TestEqual(TEXT("entering clears banked experience"), Progress->GetExperience(), 0.f);
	TestEqual(TEXT("stats granted for the 3 levels gained"), Health->GetMaxHealth(), 300.f + Progress->MaxHealthPerLevel * 3.f);
	TestEqual(TEXT("current health grew with the bar"), Health->GetHealth(), 300.f + Progress->MaxHealthPerLevel * 3.f);
	TestEqual(TEXT("attack bonus granted for the 3 levels gained"), Combat->GetAttackPercent(), Progress->AttackPercentPerLevel * 3.f);
	TestEqual(TEXT("initialization does not broadcast OnLevelUp"), LevelUpEvents, 0);
	TestEqual(TEXT("initialization does not flash the banner"), Progress->GetLevelUpFlashPercent(), 0.f);

	// Re-entering the same level must not stack the stats again.
	Progress->InitializeLevel(4);
	TestEqual(TEXT("repeated initialization keeps level"), Progress->GetLevel(), 4);
	TestEqual(TEXT("repeated initialization does not stack health"), Health->GetMaxHealth(), 300.f + Progress->MaxHealthPerLevel * 3.f);
	TestEqual(TEXT("repeated initialization does not stack attack"), Combat->GetAttackPercent(), Progress->AttackPercentPerLevel * 3.f);
	TestEqual(TEXT("repeated initialization does not broadcast"), LevelUpEvents, 0);

	// Normal progression continues from there: the client's level 4 -> 5 cost is 147 exp.
	TestEqual(TEXT("level 4 -> 5 costs 147 exp"), Progress->AddExperience(147.f), 1);
	TestEqual(TEXT("now level 5"), Progress->GetLevel(), 5);
	TestEqual(TEXT("one live level-up event"), LevelUpEvents, 1);
	TestEqual(TEXT("live level up grows health"), Health->GetMaxHealth(), 300.f + Progress->MaxHealthPerLevel * 4.f);
	TestEqual(TEXT("live level up grows attack"), Combat->GetAttackPercent(), Progress->AttackPercentPerLevel * 4.f);

	// Out-of-range saved levels clamp instead of reading garbage; a lower request never respecs down.
	ULXJProgressComponent* Low = MakeProgress();
	Low->InitializeLevel(0);
	TestEqual(TEXT("saved level 0 clamps to 1"), Low->GetLevel(), 1);
	ULXJProgressComponent* High = MakeProgress();
	High->InitializeLevel(999);
	TestEqual(TEXT("saved level 999 clamps to the cap"), High->GetLevel(), ULXJProgressComponent::LevelCap);
	TestTrue(TEXT("clamped high level reports max"), High->IsMaxLevel());
	Progress->InitializeLevel(2);
	TestEqual(TEXT("entry initializer never respecs downward"), Progress->GetLevel(), 5);
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
