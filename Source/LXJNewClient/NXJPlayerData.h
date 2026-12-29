#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "NXJPlayerData.generated.h"

class UAnimSequence;
class UStaticMesh;
class USoundBase;

/**
 * Tunables for the new-client player character (new-client minimal prototype).
 * Values here are the new client's own defaults (see Docs/NEW-CLIENT-MINIMAL-PROTOTYPE.md);
 * they are NOT a claim about any original-client behaviour.
 */
UCLASS(BlueprintType)
class LXJNEWCLIENT_API UNXJPlayerData : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NXJ|Player|Stats", meta = (ClampMin = "1.0"))
	float MaxHealth = 100.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NXJ|Player|Stats", meta = (ClampMin = "0.0"))
	float MoveSpeed = 420.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NXJ|Player|Combat", meta = (ClampMin = "0.0"))
	float AttackDamage = 25.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NXJ|Player|Combat", meta = (ClampMin = "0.0"))
	float AttackInterval = 0.6f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NXJ|Player|Combat", meta = (ClampMin = "0.0"))
	float AttackRange = 200.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NXJ|Player|Visual")
	TSoftObjectPtr<UStaticMesh> Mesh;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NXJ|Player|Visual")
	TSoftObjectPtr<UAnimSequence> IdleAnimation;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NXJ|Player|Visual")
	TSoftObjectPtr<UAnimSequence> AttackAnimation;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NXJ|Player|Visual")
	TSoftObjectPtr<USoundBase> AttackSound;
};
