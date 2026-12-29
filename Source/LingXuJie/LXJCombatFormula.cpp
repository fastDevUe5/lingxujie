#include "LXJCombatFormula.h"

#include "GameFramework/Actor.h"
#include "LXJInventoryComponent.h"
#include "LXJMonster.h"
#include "LXJMonsters.h"
#include "LXJProgressComponent.h"

FLXJCombatResult LXJCombatFormula::ResolvePhysicalHit(
	const FLXJCombatAttacker& Attacker,
	const FLXJCombatTarget& Target,
	float AddDamage,
	int32 AddType,
	const FLXJCombatRolls& Rolls)
{
	FLXJCombatResult Result;

	// Reference defaults (AttackManager.cpp:170-185).  Defense starts at 1 in the reference but every
	// real target branch overwrites it (:297 / :331), so the value comes from the target inputs.
	float Avoid = Target.Avoid;
	float Defense = Target.Defense;
	const float Shield = Target.Shield;
	const float Block = Target.Block;
	const float CriticalRate = Attacker.CriticalRate;
	const float CriticalDamagePlus = Attacker.CriticalDamagePlus;
	const float CriticalDamageRate = Attacker.CriticalDamageRate;
	const float Vitality = Target.Vitality;

	// Aggro avoidance penalty (:356-362).
	if (Target.AggroNum >= 3)
	{
		const float AggroPenalty = static_cast<float>(FMath::Pow(static_cast<double>(Target.AggroNum - 2), 2.0));
		Avoid = FMath::Max(Avoid * (1.f - AggroPenalty * 0.01f), 0.f);
	}

	// Hit chance = 85 + accuracy - avoidance (:364-371).  The reference compares against (rand()%100)+1.
	const float ACC = 85.f + Attacker.Accuracy - Avoid;
	if (ACC < static_cast<float>(Rolls.DodgeRoll + 1))
	{
		Result.bDodge = true;
		Result.RealDamage = 0;
		return Result;
	}

	// Aggro defense penalty (:373-378).
	if (Target.AggroNum >= 6)
	{
		const float AggroPenalty = static_cast<float>(FMath::Pow(static_cast<double>(Target.AggroNum - 5), 1.5));
		Defense = FMath::Max(Defense * (1.f - AggroPenalty * 0.01f), 0.f);
	}

	// Damage (:380-392).  AddType must be 1 or 2 for a real hit; anything else keeps the base 1.f.
	// The prototype call sites pass 1 with AddDamage/Strength/Weapon at 0, so the factor is 1.0.
	float Damage = 1.f;
	if (AddType == 1)
	{
		Damage = (Attacker.Attack - Defense) * ((1000.f + AddDamage + Attacker.Strength) / 1000.f);
	}
	else if (AddType == 2)
	{
		Damage = (Attacker.Attack - Defense) * ((1000.f + AddDamage + Attacker.Weapon) / 1000.f);
	}

	Damage = (Damage * (1.f + Attacker.RateAddValue / 100.f)) + Attacker.PlusAddValue;

	// Level penalty: each level the attacker is below the target cuts damage by 1.5% (:394-401).
	// The reference sets a bLevelPenalty flag for players but never tests it here, so it applies to all.
	if (Attacker.Level < Target.Level)
	{
		Damage = (Damage < 1.f ? 1.f : Damage);
		Damage = Damage * (1.f + (Attacker.Level - Target.Level) * 0.015f);
	}

	// Block (:403-408), else critical (:409-416).  A blocked hit can never crit.
	if (0.f < Shield && Block > static_cast<float>(Rolls.BlockRoll))
	{
		Result.bBlock = true;
		Damage = (Damage * (0.6f - (Vitality / 4000.f))) - Shield;
	}
	else if (CriticalRate >= 100.f || CriticalRate >= static_cast<float>(Rolls.CriticalRoll + 1))
	{
		Damage = (Damage * 1.5f) * (1.f + (CriticalDamageRate / 100.f)) + CriticalDamagePlus;
		Result.bCritical = true;
	}

	// PvP / siege damage ratios (:418-430) are intentionally omitted (no PvP, no siege maps).

	// Final clamp and DWORD truncation (:432-437).
	if (Damage < 1.f)
	{
		Damage = 1.f;
	}
	Result.RealDamage = static_cast<int32>(Damage);
	return Result;
}

FLXJCombatAttacker LXJCombatFormula::MakeAttacker(const AActor* Actor, float Attack)
{
	FLXJCombatAttacker Out;
	Out.Attack = Attack;
	if (!Actor)
	{
		return Out;
	}

	if (const ALXJMonster* Monster = Cast<ALXJMonster>(Actor))
	{
		// Reference :221-242: monster accuracy / critical rate come from the MonsterList row plus buffs.
		// Our aligned DT_Monster row carries CriticalPercent and Level; it has no Accuracy column.
		if (const FLXJMonsterDef* Def = LXJMonsters::FindMonster(Monster->MonsterId))
		{
			Out.CriticalRate = static_cast<float>(Def->CriticalPercent);
			Out.Level = static_cast<float>(Def->Level);
		}
		return Out;
	}

	// Player attacker (reference :187-215).  Accuracy / CriticalRate / CriticalDamage* depend on
	// BASE_STATUS + dexterity formulas that the prototype data does not carry (card LXJ-666), so they
	// stay at the reference defaults 0; only the level is authoritative here.
	if (const ULXJProgressComponent* Progress = Actor->FindComponentByClass<ULXJProgressComponent>())
	{
		Out.Level = static_cast<float>(Progress->GetLevel());
	}
	return Out;
}

FLXJCombatTarget LXJCombatFormula::MakeTarget(const AActor* Actor)
{
	FLXJCombatTarget Out;
	if (!Actor)
	{
		return Out;
	}

	if (const ALXJMonster* Monster = Cast<ALXJMonster>(Actor))
	{
		// Reference :323-332: monster avoidance / defense come from the MonsterList row plus buffs.
		// DT_Monster has PhysicalDefense aligned, but no Avoid column.
		if (const FLXJMonsterDef* Def = LXJMonsters::FindMonster(Monster->MonsterId))
		{
			Out.Defense = static_cast<float>(FMath::Max(Def->PhysicalDefense, 0));
			Out.Level = static_cast<float>(Def->Level);
		}
		return Out;
	}

	// Player target (reference :292-302).  GetPhysicDefense() is wired since LXJ-664 as the two
	// equipment slots' DT_Item PhyDef sum (LXJInventoryComponent::GetDefenseBonus).
	if (const ULXJInventoryComponent* Inventory = Actor->FindComponentByClass<ULXJInventoryComponent>())
	{
		Out.Defense = Inventory->GetDefenseBonus();
	}
	if (const ULXJProgressComponent* Progress = Actor->FindComponentByClass<ULXJProgressComponent>())
	{
		Out.Level = static_cast<float>(Progress->GetLevel());
	}
	// Avoid / Block / Shield / Vitality have no prototype data source yet (card LXJ-666): they stay 0,
	// so the player's block branch never triggers.
	return Out;
}

FLXJCombatRolls LXJCombatFormula::RollDice()
{
	FLXJCombatRolls Rolls;
	Rolls.DodgeRoll = FMath::RandRange(0, 99);
	Rolls.BlockRoll = FMath::RandRange(0, 99);
	Rolls.CriticalRoll = FMath::RandRange(0, 99);
	return Rolls;
}
