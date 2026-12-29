#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "NXJCombatComponent.generated.h"

/** Player melee attack: cooldown, cone/range check against ANXJTarget, one hit per swing. */
UCLASS(ClassGroup = (NXJ), meta = (BlueprintSpawnableComponent))
class LXJNEWCLIENT_API UNXJCombatComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UNXJCombatComponent();

	void Configure(float InDamage, float InInterval, float InRange);
	void ResetCooldown();

	/** Returns true when an attack was actually started (cooldown elapsed and owner alive). */
	bool TryAttack();

	float GetDamage() const { return Damage; }
	float GetAttackInterval() const { return AttackInterval; }
	float GetAttackRange() const { return AttackRange; }
	bool DidLastAttackConnect() const { return bLastAttackHit; }

private:
	float Damage = 25.0f;
	float AttackInterval = 0.6f;
	float AttackRange = 200.0f;
	float LastAttackTime = -1000.0f;
	bool bLastAttackHit = false;
};
