#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJCombatFormula.h"

// LXJ-666: pure physical-hit resolution transcribed from the reference server's
// CAttackManager::PhysicAttack.  Each test pins one branch so a regression in the formula shows up
// without needing a world or a PIE session.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJCombatFormulaTest, "LingXuJie.Combat.Formula",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

namespace
{
	FLXJCombatAttacker MakeBasicAttacker(float Attack)
	{
		FLXJCombatAttacker A;
		A.Attack = Attack;
		return A;
	}

	FLXJCombatRolls MakeRolls(int32 Dodge, int32 Block, int32 Critical)
	{
		FLXJCombatRolls R;
		R.DodgeRoll = Dodge;
		R.BlockRoll = Block;
		R.CriticalRoll = Critical;
		return R;
	}
}

bool FLXJCombatFormulaTest::RunTest(const FString& Parameters)
{
	// --- Base hit: 85% chance, AddType 1 with AddDamage/Strength 0, 0% crit ---
	{
		FLXJCombatTarget T;
		T.Defense = 40.f;
		const FLXJCombatResult R = LXJCombatFormula::ResolvePhysicalHit(
			MakeBasicAttacker(100.f), T, 0.f, 1, MakeRolls(84, 0, 0));
		TestFalse(TEXT("roll 84 hits (ACC 85)"), R.bDodge);
		TestFalse(TEXT("0% crit never crits on roll 0"), R.bCritical);
		TestEqual(TEXT("AddType 1 subtracts defense"), R.RealDamage, 60);
	}

	// --- Dodge boundary: roll 85 -> dodge, damage 0 ---
	{
		FLXJCombatTarget T;
		T.Defense = 40.f;
		const FLXJCombatResult R = LXJCombatFormula::ResolvePhysicalHit(
			MakeBasicAttacker(100.f), T, 0.f, 1, MakeRolls(85, 0, 0));
		TestTrue(TEXT("roll 85 is dodged"), R.bDodge);
		TestEqual(TEXT("dodged hit deals 0"), R.RealDamage, 0);
	}

	// --- Accuracy raises the threshold, Avoid lowers it ---
	{
		FLXJCombatTarget T;
		FLXJCombatAttacker A = MakeBasicAttacker(100.f);
		A.Accuracy = 5.f;
		TestFalse(TEXT("ACC 90 hits on roll 89"),
			LXJCombatFormula::ResolvePhysicalHit(A, T, 0.f, 1, MakeRolls(89, 0, 0)).bDodge);
		TestTrue(TEXT("ACC 90 dodges on roll 90"),
			LXJCombatFormula::ResolvePhysicalHit(A, T, 0.f, 1, MakeRolls(90, 0, 0)).bDodge);

		FLXJCombatTarget T2;
		T2.Avoid = 30.f;
		TestFalse(TEXT("ACC 55 hits on roll 54"),
			LXJCombatFormula::ResolvePhysicalHit(MakeBasicAttacker(100.f), T2, 0.f, 1, MakeRolls(54, 0, 0)).bDodge);
		TestTrue(TEXT("ACC 55 dodges on roll 55"),
			LXJCombatFormula::ResolvePhysicalHit(MakeBasicAttacker(100.f), T2, 0.f, 1, MakeRolls(55, 0, 0)).bDodge);
	}

	// --- Aggro avoidance penalty: AggroNum >= 3 -> Avoid * (1 - (aggro-2)^2 / 100) ---
	{
		FLXJCombatTarget T;
		T.Avoid = 20.f;
		T.AggroNum = 3;
		// Avoid 20 * (1 - 0.01) = 19.8 -> ACC 65.2 -> roll 64 hits, roll 65 dodges.
		TestFalse(TEXT("aggro 3 avoidance penalty hits on roll 64"),
			LXJCombatFormula::ResolvePhysicalHit(MakeBasicAttacker(100.f), T, 0.f, 1, MakeRolls(64, 0, 0)).bDodge);
		TestTrue(TEXT("aggro 3 avoidance penalty dodges on roll 65"),
			LXJCombatFormula::ResolvePhysicalHit(MakeBasicAttacker(100.f), T, 0.f, 1, MakeRolls(65, 0, 0)).bDodge);

		// Aggro 20 -> penalty 324% -> Avoid clamps to 0.
		FLXJCombatTarget T2;
		T2.Avoid = 10.f;
		T2.AggroNum = 20;
		TestFalse(TEXT("huge aggro avoidance penalty clamps to 0 avoidance"),
			LXJCombatFormula::ResolvePhysicalHit(MakeBasicAttacker(100.f), T2, 0.f, 1, MakeRolls(84, 0, 0)).bDodge);
		TestTrue(TEXT("clamped avoidance still dodges on roll 85"),
			LXJCombatFormula::ResolvePhysicalHit(MakeBasicAttacker(100.f), T2, 0.f, 1, MakeRolls(85, 0, 0)).bDodge);
	}

	// --- Aggro defense penalty: AggroNum >= 6 -> Defense * (1 - (aggro-5)^1.5 / 100) ---
	{
		FLXJCombatTarget T;
		T.Defense = 100.f;
		T.AggroNum = 6;
		// (6-5)^1.5 = 1 -> Defense 99 -> 200 - 99 = 101.
		TestEqual(TEXT("aggro 6 defense penalty"),
			LXJCombatFormula::ResolvePhysicalHit(MakeBasicAttacker(200.f), T, 0.f, 1, MakeRolls(0, 0, 0)).RealDamage, 101);

		T.AggroNum = 9;
		// (9-5)^1.5 = 8 -> Defense 92 -> 200 - 92 = 108.
		TestEqual(TEXT("aggro 9 defense penalty"),
			LXJCombatFormula::ResolvePhysicalHit(MakeBasicAttacker(200.f), T, 0.f, 1, MakeRolls(0, 0, 0)).RealDamage, 108);

		T.AggroNum = 20;
		// (20-5)^1.5 = 58.09475 -> Defense 41.90525 -> 100 - 41.90525 = 58.09475 -> 58.
		TestEqual(TEXT("aggro 20 defense penalty"),
			LXJCombatFormula::ResolvePhysicalHit(MakeBasicAttacker(100.f), T, 0.f, 1, MakeRolls(0, 0, 0)).RealDamage, 58);
	}

	// --- AddType factors ---
	{
		FLXJCombatTarget T;
		FLXJCombatAttacker A = MakeBasicAttacker(100.f);
		A.Strength = 500.f;
		// (1000 + 1000 + 500) / 1000 = 2.5 -> 250.
		TestEqual(TEXT("AddType 1 uses AddDamage + Strength"),
			LXJCombatFormula::ResolvePhysicalHit(A, T, 1000.f, 1, MakeRolls(0, 0, 0)).RealDamage, 250);

		A.Strength = 0.f;
		A.Weapon = 200.f;
		// (1000 + 0 + 200) / 1000 = 1.2 -> 120.
		TestEqual(TEXT("AddType 2 uses AddDamage + Weapon"),
			LXJCombatFormula::ResolvePhysicalHit(A, T, 0.f, 2, MakeRolls(0, 0, 0)).RealDamage, 120);

		// Any other AddType keeps the base damage of 1 (reference :380).
		TestEqual(TEXT("AddType 0 keeps base damage 1"),
			LXJCombatFormula::ResolvePhysicalHit(MakeBasicAttacker(999.f), T, 0.f, 0, MakeRolls(0, 0, 0)).RealDamage, 1);
		TestEqual(TEXT("AddType 3 keeps base damage 1"),
			LXJCombatFormula::ResolvePhysicalHit(MakeBasicAttacker(999.f), T, 0.f, 3, MakeRolls(0, 0, 0)).RealDamage, 1);
	}

	// --- RateAddValue / PlusAddValue ---
	{
		FLXJCombatTarget T;
		FLXJCombatAttacker A = MakeBasicAttacker(100.f);
		A.RateAddValue = 50.f;
		A.PlusAddValue = 10.f;
		// 100 * 1.5 + 10 = 160.
		TestEqual(TEXT("rate then flat bonus"),
			LXJCombatFormula::ResolvePhysicalHit(A, T, 0.f, 1, MakeRolls(0, 0, 0)).RealDamage, 160);
	}

	// --- Damage below 1 clamps to 1 (prototype: bare-handed 24 vs monster defense 106) ---
	{
		FLXJCombatTarget T;
		T.Defense = 106.f;
		TestEqual(TEXT("attack below defense clamps to 1"),
			LXJCombatFormula::ResolvePhysicalHit(MakeBasicAttacker(24.f), T, 0.f, 1, MakeRolls(0, 0, 0)).RealDamage, 1);
	}

	// --- Level penalty: pre-clamped to 1 before the multiplier, final clamp again at the end ---
	{
		FLXJCombatTarget T;
		T.Defense = 0.f;
		T.Level = 10.f;
		FLXJCombatAttacker A = MakeBasicAttacker(200.f);
		A.Level = 9.f;
		// 200 * (1 + (9-10)*0.015) = 197.
		TestEqual(TEXT("level penalty scales damage"),
			LXJCombatFormula::ResolvePhysicalHit(A, T, 0.f, 1, MakeRolls(0, 0, 0)).RealDamage, 197);

		FLXJCombatAttacker Low = MakeBasicAttacker(1.f);
		Low.Level = 1.f;
		// Pre-clamped to 1, * 0.865 = 0.865 -> final clamp 1.
		TestEqual(TEXT("level penalty below 1 clamps back to 1"),
			LXJCombatFormula::ResolvePhysicalHit(Low, T, 0.f, 1, MakeRolls(0, 0, 0)).RealDamage, 1);

		FLXJCombatAttacker High = MakeBasicAttacker(200.f);
		High.Level = 10.f;
		TestEqual(TEXT("no penalty when attacker level equals target"),
			LXJCombatFormula::ResolvePhysicalHit(High, T, 0.f, 1, MakeRolls(0, 0, 0)).RealDamage, 200);
		High.Level = 12.f;
		TestEqual(TEXT("no bonus when attacker is above target"),
			LXJCombatFormula::ResolvePhysicalHit(High, T, 0.f, 1, MakeRolls(0, 0, 0)).RealDamage, 200);
	}

	// --- Block: Shield > 0 and Block > roll; blocked hit never crits ---
	{
		FLXJCombatTarget T;
		T.Shield = 10.f;
		T.Block = 30.f;
		T.Vitality = 400.f;
		FLXJCombatAttacker A = MakeBasicAttacker(100.f);
		A.CriticalRate = 100.f;
		// roll 29 blocks; (100 * (0.6 - 400/4000)) - 10 = 50 - 10 = 40.
		FLXJCombatResult R = LXJCombatFormula::ResolvePhysicalHit(A, T, 0.f, 1, MakeRolls(0, 29, 0));
		TestTrue(TEXT("roll 29 blocks with Block 30"), R.bBlock);
		TestFalse(TEXT("blocked hit cannot crit"), R.bCritical);
		TestEqual(TEXT("block reduction"), R.RealDamage, 40);

		// roll 30 does not block (Block > roll) -> crit path applies.
		R = LXJCombatFormula::ResolvePhysicalHit(A, T, 0.f, 1, MakeRolls(0, 30, 0));
		TestFalse(TEXT("roll 30 does not block"), R.bBlock);
		TestTrue(TEXT("unblocked 100% crit is critical"), R.bCritical);
		TestEqual(TEXT("crit damage = 100 * 1.5"), R.RealDamage, 150);

		// Shield 0 means the block branch is skipped even with Block 100.
		FLXJCombatTarget T2;
		T2.Block = 100.f;
		R = LXJCombatFormula::ResolvePhysicalHit(MakeBasicAttacker(100.f), T2, 0.f, 1, MakeRolls(0, 0, 0));
		TestFalse(TEXT("no shield means no block"), R.bBlock);
		TestEqual(TEXT("no block, no crit -> plain damage"), R.RealDamage, 100);
	}

	// --- Critical ---
	{
		FLXJCombatTarget T;
		FLXJCombatAttacker A = MakeBasicAttacker(100.f);
		A.CriticalRate = 30.f;
		TestTrue(TEXT("crit on roll 29 with rate 30"),
			LXJCombatFormula::ResolvePhysicalHit(A, T, 0.f, 1, MakeRolls(0, 0, 29)).bCritical);
		TestFalse(TEXT("no crit on roll 30 with rate 30"),
			LXJCombatFormula::ResolvePhysicalHit(A, T, 0.f, 1, MakeRolls(0, 0, 30)).bCritical);
		TestFalse(TEXT("no crit on roll 0 with rate 0"),
			LXJCombatFormula::ResolvePhysicalHit(MakeBasicAttacker(100.f), T, 0.f, 1, MakeRolls(0, 0, 0)).bCritical);

		FLXJCombatAttacker B = MakeBasicAttacker(100.f);
		B.CriticalRate = 100.f;
		// 100 * 1.5 * (1 + 50/100) + 20 = 245.
		B.CriticalDamageRate = 50.f;
		B.CriticalDamagePlus = 20.f;
		const FLXJCombatResult R = LXJCombatFormula::ResolvePhysicalHit(B, T, 0.f, 1, MakeRolls(0, 0, 99));
		TestTrue(TEXT("rate 100 crits on roll 99"), R.bCritical);
		TestEqual(TEXT("crit damage + rate + flat"), R.RealDamage, 245);
	}

	// --- Final clamp after block can still land on 1; truncation toward zero ---
	{
		FLXJCombatTarget T;
		T.Shield = 10.f;
		T.Block = 100.f;
		// (5 * 0.6) - 10 = -7 -> 1.
		TestEqual(TEXT("negative blocked damage clamps to 1"),
			LXJCombatFormula::ResolvePhysicalHit(MakeBasicAttacker(5.f), T, 0.f, 1, MakeRolls(0, 0, 0)).RealDamage, 1);

		FLXJCombatTarget T2;
		TestEqual(TEXT("fractional damage truncates toward zero"),
			LXJCombatFormula::ResolvePhysicalHit(MakeBasicAttacker(60.9f), T2, 0.f, 1, MakeRolls(0, 0, 0)).RealDamage, 60);
	}

	// --- RollDice stays inside the reference's 0..99 range ---
	{
		for (int32 i = 0; i < 64; ++i)
		{
			const FLXJCombatRolls R = LXJCombatFormula::RollDice();
			TestTrue(TEXT("dodge roll in 0..99"), R.DodgeRoll >= 0 && R.DodgeRoll <= 99);
			TestTrue(TEXT("block roll in 0..99"), R.BlockRoll >= 0 && R.BlockRoll <= 99);
			TestTrue(TEXT("crit roll in 0..99"), R.CriticalRoll >= 0 && R.CriticalRoll <= 99);
		}
	}

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
