// LXJ-666: pure, deterministic physical-hit resolution transcribed from the reference server's
// CAttackManager::PhysicAttack (luna-plus-master [Server]Map/AttackManager.cpp:159-437).  Keeping it
// free of UObject state lets the automation tests exercise every branch without a world.

#pragma once

#include "CoreMinimal.h"

/** Attacker-side inputs (reference AttackManager.cpp:170-243). */
struct FLXJCombatAttacker
{
	/** Final attack power: player = ScaleDamage(base), monster = rolled AttackPhysicalMin..Max. */
	float Attack = 0.f;
	/** Reference default 0; player GetAccuracy / monster row Accuracy are not wired (card LXJ-666). */
	float Accuracy = 0.f;
	float CriticalRate = 0.f;
	float CriticalDamagePlus = 0.f;
	float CriticalDamageRate = 0.f;
	/** Only read by AddType 1 (reference :384). */
	float Strength = 0.f;
	/** Only read by AddType 2 (reference :389). */
	float Weapon = 0.f;
	float RateAddValue = 0.f;
	float PlusAddValue = 0.f;
	float Level = 1.f;
};

/** Target-side inputs (reference AttackManager.cpp:292-332). */
struct FLXJCombatTarget
{
	float Defense = 0.f;
	float Avoid = 0.f;
	float Shield = 0.f;
	float Block = 0.f;
	float Vitality = 0.f;
	float Level = 1.f;
	/** Reference GetAggroNum(); the prototype has no aggro count, callers leave it 0. */
	int32 AggroNum = 0;
};

/** Deterministic stand-ins for the reference's three rand()%100 draws (0..99). */
struct FLXJCombatRolls
{
	int32 DodgeRoll = 0;
	int32 BlockRoll = 0;
	int32 CriticalRoll = 0;
};

/** Result of one physical hit attempt (reference RESULTINFO fields). */
struct FLXJCombatResult
{
	bool bDodge = false;
	bool bBlock = false;
	bool bCritical = false;
	/** Reference (DWORD)damage after the "damage < 1 -> 1" clamp; 0 when dodged. */
	int32 RealDamage = 0;
};

namespace LXJCombatFormula
{
	/**
	 * Transcribes CAttackManager::PhysicAttack for the player/monster pair:
	 *   - aggro avoidance penalty  (:356-362)
	 *   - hit check ACC = 85 + Accuracy - Avoid vs roll+1   (:364-371)
	 *   - aggro defense penalty    (:373-378)
	 *   - damage = (Attack - Defense) * AddType factor, then RateAddValue/PlusAddValue (:380-392)
	 *   - level penalty when attacker level < target level (:394-401)
	 *   - block (Shield > 0 && Block > roll) else critical (:403-416)
	 *   - clamp to >= 1 and truncate (:432-437)
	 * The PvP / siege damage ratios (:418-430) are omitted: the prototype has neither.
	 */
	FLXJCombatResult ResolvePhysicalHit(
		const FLXJCombatAttacker& Attacker,
		const FLXJCombatTarget& Target,
		float AddDamage,
		int32 AddType,
		const FLXJCombatRolls& Rolls);

	/** Fills the attacker inputs for an actor.  Player = components on ALXJCharacter; monster = ALXJMonster. */
	FLXJCombatAttacker MakeAttacker(const AActor* Actor, float Attack);

	/** Fills the target inputs for an actor (player equipment defense / DT_Monster PhysicalDefense and level). */
	FLXJCombatTarget MakeTarget(const AActor* Actor);

	/** Three fresh 0..99 rolls.  Drawn up front (the reference draws lazily inside the branches). */
	FLXJCombatRolls RollDice();
}
