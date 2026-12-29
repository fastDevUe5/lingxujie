#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "NXJTargetData.generated.h"

class USkeletalMesh;

/**
 * Tunables for the new-client target dummy (new-client minimal prototype).
 * Values are the new client's own defaults; not original-server behaviour.
 */
UCLASS(BlueprintType)
class LXJNEWCLIENT_API UNXJTargetData : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	/** Maximum health of the target. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NXJ|Target|Stats", meta = (ClampMin = "1.0"))
	float MaxHealth = 100.0f;

	/** Seconds between defeat and respawn. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NXJ|Target|Stats", meta = (ClampMin = "0.0"))
	float RespawnDelay = 2.0f;

	/** Visual mesh (optional in M1 placeholder). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NXJ|Target|Visual")
	TSoftObjectPtr<USkeletalMesh> Mesh;
};
