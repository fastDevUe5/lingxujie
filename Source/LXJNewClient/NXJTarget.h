#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "NXJTarget.generated.h"

class UStaticMeshComponent;
class UNXJHealthComponent;
class UNXJTargetData;

/** Data-driven training target: takes player hits, counters in range, dies, respawns and records a defeat. */
UCLASS()
class LXJNEWCLIENT_API ANXJTarget : public AActor
{
	GENERATED_BODY()

public:
	ANXJTarget();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	void ReceiveHit(float Amount);
	void Respawn();
	bool IsAlive() const;

	UNXJHealthComponent* GetHealth() const { return Health; }
	UNXJTargetData* GetTargetData() const { return TargetData; }
	float GetCounterProgress() const { return CounterClock; }

private:
	void HandleDied();

	UPROPERTY(VisibleAnywhere, Category = "NXJ|Target")
	TObjectPtr<UStaticMeshComponent> MeshComponent;

	UPROPERTY(VisibleAnywhere, Category = "NXJ|Target")
	TObjectPtr<UNXJHealthComponent> Health;

	UPROPERTY()
	TObjectPtr<UNXJTargetData> TargetData;

	bool bDead = false;
	float CounterClock = 0.0f;
	FTimerHandle RespawnTimerHandle;
};
