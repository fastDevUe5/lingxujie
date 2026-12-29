// Base monster: patrol / chase / attack / return state machine driven by LXJMonsterBrain.
// Subclasses only change the attack payload and the kiting distance (beast vs cultivator).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "LXJMonsterBrain.h"
#include "LXJMonster.generated.h"

class ULXJHealthComponent;
class UStaticMeshComponent;

UCLASS()
class LINGXUJIE_API ALXJMonster : public ACharacter
{
	GENERATED_BODY()

public:
	ALXJMonster();

	virtual void Tick(float DeltaSeconds) override;

	/** Plain C++ accessor: the brain enum is not reflected, so no UFUNCTION here. */
	LXJMonsterBrain::EState GetBrainState() const { return State; }

	UFUNCTION(BlueprintPure, Category = "LingXuJie|Monster")
	bool HasAggro() const { return bAggro; }

	ULXJHealthComponent* GetHealthComponent() const { return Health; }

	/**
	 * The display name of this monster (LXJ-609).  MonsterId binds the monster to its client
	 * MonsterList row in /Game/Data/DT_Monster; when MonsterId is 0 or the row/table is missing the
	 * prototype placeholder name "MONSTER" is returned.
	 */
	FString GetMonsterDisplayName() const;

	/**
	 * LXJ-659: apply the bound DT_Monster row's authoritative stats (Life -> MaxHealth, resetting the
	 * current health; AttackPhysicalMin/Max -> the per-attack damage roll).  Called from BeginPlay.
	 * MonsterId == 0, an unknown id or a missing table leaves the prototype numbers untouched.
	 */
	void ApplyAuthoritativeStats();

	/** True once a DT_Monster row supplied the stats (see ApplyAuthoritativeStats). */
	bool HasAuthoritativeStats() const { return bBoundToMonsterRow; }

	/** Attack damage range actually used (authoritative range when bound, else prototype AttackDamage). */
	float GetAttackDamageMin() const { return bAttackFromTable ? BoundAttackDamageMin : AttackDamage; }
	float GetAttackDamageMax() const { return bAttackFromTable ? BoundAttackDamageMax : AttackDamage; }

	/** One attack's damage: a fresh roll inside [GetAttackDamageMin(), GetAttackDamageMax()]. */
	float RollAttackDamage() const;

	/** Client MonsterList id (row name in /Game/Data/DT_Monster); 0 = prototype monster, unbound. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "LingXuJie|Monster")
	int32 MonsterId = 0;

protected:
	virtual void BeginPlay() override;

	/** One swing / cast at the target. The base implementation is a melee hit. */
	virtual void PerformAttack(AActor* Target);

	/** Distance the monster tries to keep: small = charges in, large = kites. */
	virtual float GetPreferredRange() const { return AttackRange * 0.6f; }

	/** Casters drop the richer loot table. */
	virtual bool IsRangedCaster() const { return false; }

	virtual void HandleDeath(AActor* DeadActor, AActor* Killer);
	virtual void HandleDamaged(AActor* DamagedActor, float Amount, float RemainingHealth, AActor* Source);

	void Respawn();

	/** Moves along a flat direction to a world point (no controller needed). */
	void MoveTowards(const FVector& WorldTarget, float Speed);

	AActor* FindTarget() const;

	UPROPERTY(VisibleAnywhere, Category = "LingXuJie|Monster")
	TObjectPtr<UStaticMeshComponent> BodyMesh;

	UPROPERTY(VisibleAnywhere, Category = "LingXuJie|Monster")
	TObjectPtr<UStaticMeshComponent> HeadMesh;

	UPROPERTY(VisibleAnywhere, Category = "LingXuJie|Monster")
	TObjectPtr<ULXJHealthComponent> Health;

	UPROPERTY(EditAnywhere, Category = "LingXuJie|Monster")
	FString BodyMaterialPath = TEXT("/Game/Materials/M_Moss.M_Moss");

	UPROPERTY(EditAnywhere, Category = "LingXuJie|Monster")
	FString HeadMaterialPath = TEXT("/Game/Materials/M_Stone.M_Stone");

	UPROPERTY(EditAnywhere, Category = "LingXuJie|Monster")
	float AggroRadius = 1200.f;

	UPROPERTY(EditAnywhere, Category = "LingXuJie|Monster")
	float LeashRadius = 2400.f;

	UPROPERTY(EditAnywhere, Category = "LingXuJie|Monster")
	float AttackRange = 200.f;

	UPROPERTY(EditAnywhere, Category = "LingXuJie|Monster")
	float AttackInterval = 1.8f;

	UPROPERTY(EditAnywhere, Category = "LingXuJie|Monster")
	float AttackDamage = 18.f;

	UPROPERTY(EditAnywhere, Category = "LingXuJie|Monster")
	float PatrolSpeed = 200.f;

	UPROPERTY(EditAnywhere, Category = "LingXuJie|Monster")
	float ChaseSpeed = 480.f;

	UPROPERTY(EditAnywhere, Category = "LingXuJie|Monster")
	float PatrolRadius = 700.f;

	UPROPERTY(EditAnywhere, Category = "LingXuJie|Monster")
	float ExperienceReward = 55.f;

	UPROPERTY(EditAnywhere, Category = "LingXuJie|Monster")
	float RespawnDelay = 14.f;

private:
	void UpdatePatrol(float DeltaSeconds);
	void UpdateChase(AActor* Target, float DistanceToTarget);
	void UpdateReturn();
	void PickPatrolTarget();

	LXJMonsterBrain::EState State = LXJMonsterBrain::EState::Patrol;

	FVector HomeLocation = FVector::ZeroVector;
	FVector PatrolTarget = FVector::ZeroVector;

	float AttackCooldownLeft = 0.f;
	float PatrolWaitLeft = 0.f;
	float StrafeSign = 1.f;

	/** Seeded in BeginPlay; drives the drop table. */
	FRandomStream LootStream;

	bool bAggro = false;
	FTimerHandle RespawnTimer;

	/** LXJ-659: authoritative values applied from DT_Monster (see ApplyAuthoritativeStats). */
	bool bBoundToMonsterRow = false;
	bool bAttackFromTable = false;
	float BoundAttackDamageMin = 0.f;
	float BoundAttackDamageMax = 0.f;
};
