#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "NXJHealthComponent.generated.h"

DECLARE_MULTICAST_DELEGATE(FNXJHealthDied);

/** Small reusable authoritative health component for the player and target. */
UCLASS(ClassGroup = (NXJ), meta = (BlueprintSpawnableComponent))
class LXJNEWCLIENT_API UNXJHealthComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UNXJHealthComponent();

	void InitializeHealth(float InMaxHealth);
	void ResetHealth();
	float ApplyDamage(float Amount);
	void SetCurrentHealth(float Value);

	float GetCurrentHealth() const { return CurrentHealth; }
	float GetMaxHealth() const { return MaxHealth; }
	bool IsAlive() const { return CurrentHealth > 0.0f; }

	FNXJHealthDied OnDied;

private:
	UPROPERTY(VisibleAnywhere, Category = "NXJ|Health")
	float MaxHealth = 100.0f;

	UPROPERTY(VisibleAnywhere, Category = "NXJ|Health")
	float CurrentHealth = 100.0f;
};
