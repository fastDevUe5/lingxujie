#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJEvilCultivator.h"
#include "LXJHealthComponent.h"
#include "LXJMonster.h"
#include "LXJSpiritBeast.h"

// LXJ-659: MonsterId != 0 binds a prototype monster to its DT_Monster row for health and the attack
// damage range; MonsterId == 0 / unknown id / missing row keep the prototype numbers untouched.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJMonsterAuthoritativeStatsTest, "LingXuJie.Monsters.AuthoritativeStats",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJMonsterAuthoritativeStatsTest::RunTest(const FString& Parameters)
{
	// Unbound base monster: prototype values stay.
	ALXJMonster* Base = NewObject<ALXJMonster>(GetTransientPackage());
	if (TestNotNull(TEXT("base monster constructs"), Base))
	{
		Base->MonsterId = 0;
		Base->ApplyAuthoritativeStats();
		TestFalse(TEXT("unbound monster has no authoritative stats"), Base->HasAuthoritativeStats());
		TestEqual(TEXT("unbound base MaxHealth stays 240"), Base->GetHealthComponent()->GetMaxHealth(), 240.f, 0.001f);
		TestEqual(TEXT("unbound base attack min stays 18"), Base->GetAttackDamageMin(), 18.f, 0.001f);
		TestEqual(TEXT("unbound base attack max stays 18"), Base->GetAttackDamageMax(), 18.f, 0.001f);
	}

	// SpiritBeast bound to MonsterList row 12 (毒蜘蛛): Life 254, AttackPhysicalMin/Max 52/62.
	ALXJSpiritBeast* Beast = NewObject<ALXJSpiritBeast>(GetTransientPackage());
	if (TestNotNull(TEXT("spirit beast constructs"), Beast))
	{
		TestEqual(TEXT("unbound spirit beast prototype MaxHealth is 240"), Beast->GetHealthComponent()->GetMaxHealth(), 240.f, 0.001f);
		TestEqual(TEXT("unbound spirit beast prototype attack min is 22"), Beast->GetAttackDamageMin(), 22.f, 0.001f);
		TestEqual(TEXT("unbound spirit beast prototype attack max is 22"), Beast->GetAttackDamageMax(), 22.f, 0.001f);

		Beast->MonsterId = 12;
		Beast->ApplyAuthoritativeStats();
		TestTrue(TEXT("spirit beast 12 binds to its MonsterList row"), Beast->HasAuthoritativeStats());
		TestEqual(TEXT("spirit beast 12 MaxHealth comes from Life 254"), Beast->GetHealthComponent()->GetMaxHealth(), 254.f, 0.001f);
		TestEqual(TEXT("spirit beast 12 current health is reset to MaxHealth"), Beast->GetHealthComponent()->GetHealth(), 254.f, 0.001f);
		TestEqual(TEXT("spirit beast 12 attack min comes from AttackPhysicalMin 52"), Beast->GetAttackDamageMin(), 52.f, 0.001f);
		TestEqual(TEXT("spirit beast 12 attack max comes from AttackPhysicalMax 62"), Beast->GetAttackDamageMax(), 62.f, 0.001f);
		TestEqual(TEXT("spirit beast 12 shows its client name"), Beast->GetMonsterDisplayName(), FString(TEXT("毒蜘蛛")));

		// The per-attack roll stays inside the authoritative range and is not a single constant.
		bool bSawLowerHalf = false;
		bool bSawUpperHalf = false;
		bool bAllInRange = true;
		for (int32 i = 0; i < 256; ++i)
		{
			const float Roll = Beast->RollAttackDamage();
			bAllInRange = bAllInRange && Roll >= 52.f && Roll <= 62.f;
			bSawLowerHalf = bSawLowerHalf || Roll < 57.f;
			bSawUpperHalf = bSawUpperHalf || Roll > 57.f;
		}
		TestTrue(TEXT("every attack roll lies inside [AttackPhysicalMin, AttackPhysicalMax]"), bAllInRange);
		TestTrue(TEXT("attack rolls cover both halves of the range"), bSawLowerHalf && bSawUpperHalf);

		// Unknown id falls back to the prototype numbers.
		ALXJSpiritBeast* Unknown = NewObject<ALXJSpiritBeast>(GetTransientPackage());
		if (TestNotNull(TEXT("unknown-id spirit beast constructs"), Unknown))
		{
			Unknown->MonsterId = 99999;
			Unknown->ApplyAuthoritativeStats();
			TestFalse(TEXT("unknown id does not bind"), Unknown->HasAuthoritativeStats());
			TestEqual(TEXT("unknown id keeps prototype MaxHealth 240"), Unknown->GetHealthComponent()->GetMaxHealth(), 240.f, 0.001f);
			TestEqual(TEXT("unknown id keeps prototype attack 22"), Unknown->GetAttackDamageMin(), 22.f, 0.001f);
		}
	}

	// EvilCultivator bound to MonsterList row 14 (投石捣蛋鬼): Life 300, AttackPhysicalMin/Max 54/65.
	ALXJEvilCultivator* Cultivator = NewObject<ALXJEvilCultivator>(GetTransientPackage());
	if (TestNotNull(TEXT("evil cultivator constructs"), Cultivator))
	{
		TestEqual(TEXT("unbound evil cultivator prototype MaxHealth is 190"), Cultivator->GetHealthComponent()->GetMaxHealth(), 190.f, 0.001f);
		TestEqual(TEXT("unbound evil cultivator prototype attack min is 16"), Cultivator->GetAttackDamageMin(), 16.f, 0.001f);
		TestEqual(TEXT("unbound evil cultivator prototype attack max is 16"), Cultivator->GetAttackDamageMax(), 16.f, 0.001f);

		Cultivator->MonsterId = 14;
		Cultivator->ApplyAuthoritativeStats();
		TestTrue(TEXT("evil cultivator 14 binds to its MonsterList row"), Cultivator->HasAuthoritativeStats());
		TestEqual(TEXT("evil cultivator 14 MaxHealth comes from Life 300"), Cultivator->GetHealthComponent()->GetMaxHealth(), 300.f, 0.001f);
		TestEqual(TEXT("evil cultivator 14 current health is reset to MaxHealth"), Cultivator->GetHealthComponent()->GetHealth(), 300.f, 0.001f);
		TestEqual(TEXT("evil cultivator 14 attack min comes from AttackPhysicalMin 54"), Cultivator->GetAttackDamageMin(), 54.f, 0.001f);
		TestEqual(TEXT("evil cultivator 14 attack max comes from AttackPhysicalMax 65"), Cultivator->GetAttackDamageMax(), 65.f, 0.001f);
		TestEqual(TEXT("evil cultivator 14 shows its client name"), Cultivator->GetMonsterDisplayName(), FString(TEXT("投石捣蛋鬼")));
	}

	// Re-applying with MonsterId reset to 0 restores the prototype numbers.
	if (Beast)
	{
		Beast->MonsterId = 0;
		Beast->ApplyAuthoritativeStats();
		TestFalse(TEXT("resetting MonsterId to 0 clears the binding"), Beast->HasAuthoritativeStats());
		TestEqual(TEXT("after unbinding the attack range is the prototype 22 again"), Beast->GetAttackDamageMin(), 22.f, 0.001f);
	}

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
