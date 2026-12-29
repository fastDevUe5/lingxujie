#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "NXJPlayerData.generated.h"

class UAnimSequence;
class USkeletalMesh;
class USoundBase;

/**
 * Tunables for the new-client player character (new-client minimal prototype).
 * Values here are the new client's own defaults (see Docs/NEW-CLIENT-MINIMAL-PROTOTYPE.md §4);
 * they are NOT a claim about any original-server behaviour.
 */
UCLASS(BlueprintType)
class LXJNEWCLIENT_API UNXJPlayerData : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	/** Starting and maximum health of the player. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NXJ|Player|Stats", meta = (ClampMin = "1.0"))
	float MaxHealth = 100.0f;

	/** Max walk speed in cm/s. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NXJ|Player|Stats", meta = (ClampMin = "0.0"))
	float MoveSpeed = 400.0f;

	/** Damage applied per attack hit. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NXJ|Player|Combat", meta = (ClampMin = "0.0"))
	float AttackDamage = 25.0f;

	/** Minimum seconds between two attacks. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NXJ|Player|Combat", meta = (ClampMin = "0.0"))
	float AttackInterval = 0.6f;

	/** Max hit distance in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NXJ|Player|Combat", meta = (ClampMin = "0.0"))
	float AttackRange = 200.0f;

	/** Visual mesh; soft reference so the data asset loads without pulling the mesh in. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NXJ|Player|Visual")
	TSoftObjectPtr<USkeletalMesh> Mesh;

	/** Idle animation (optional in M1 placeholder). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NXJ|Player|Visual")
	TSoftObjectPtr<UAnimSequence> IdleAnimation;

	/** Attack animation (optional in M1 placeholder). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NXJ|Player|Visual")
	TSoftObjectPtr<UAnimSequence> AttackAnimation;

	/** Hit feedback sound (optional). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NXJ|Player|Visual")
	TSoftObjectPtr<USoundBase> AttackSound;
};
