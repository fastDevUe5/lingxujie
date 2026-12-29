#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "NXJTargetData.generated.h"

class UStaticMesh;

/**
 * Tunables for the new-client target dummy (new-client minimal prototype).
 * Values are the new client's own defaults; not original-client behaviour.
 */
UCLASS(BlueprintType)
class LXJNEWCLIENT_API UNXJTargetData : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NXJ|Target|Stats", meta = (ClampMin = "1.0"))
	float MaxHealth = 100.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NXJ|Target|Stats", meta = (ClampMin = "0.0"))
	float RespawnDelay = 2.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NXJ|Target|Stats", meta = (ClampMin = "0.0"))
	float CounterattackDamage = 8.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NXJ|Target|Stats", meta = (ClampMin = "0.0"))
	float CounterattackInterval = 1.2f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NXJ|Target|Stats", meta = (ClampMin = "0.0"))
	float CounterattackRange = 190.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NXJ|Target|Visual")
	TSoftObjectPtr<UStaticMesh> Mesh;
};
