#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "InputActionValue.h"
#include "NXJCharacter.generated.h"

class UCameraComponent;
class USpringArmComponent;
class UStaticMeshComponent;
class UInputAction;
class UNXJHealthComponent;
class UNXJCombatComponent;
class UNXJPlayerData;

/** Third-person player: Enhanced Input, melee attack, health, save/load/reset and respawn. */
UCLASS()
class LXJNEWCLIENT_API ANXJCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	ANXJCharacter();

	virtual void BeginPlay() override;
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;

	void MoveInput(const FVector2D& Axis);
	void PerformAttack();
	void SaveCurrentState();
	void LoadSavedState();
	void ResetPrototype();
	void RespawnPlayer();

	bool IsAlive() const;
	UNXJHealthComponent* GetHealth() const { return Health; }
	UNXJCombatComponent* GetCombat() const { return Combat; }
	UNXJPlayerData* GetPlayerData() const { return PlayerData; }
	FVector GetRespawnLocation() const { return RespawnLocation; }

private:
	void HandleMove(const FInputActionValue& Value);
	void HandleAttack(const FInputActionValue& Value);
	void HandleSave(const FInputActionValue& Value);
	void HandleLoad(const FInputActionValue& Value);
	void HandleReset(const FInputActionValue& Value);
	void HandleDeath();
	void ApplyLoadedState();

	UPROPERTY(VisibleAnywhere, Category = "NXJ|Player")
	TObjectPtr<USpringArmComponent> CameraBoom;

	UPROPERTY(VisibleAnywhere, Category = "NXJ|Player")
	TObjectPtr<UCameraComponent> FollowCamera;

	UPROPERTY(VisibleAnywhere, Category = "NXJ|Player")
	TObjectPtr<UStaticMeshComponent> BodyMesh;

	UPROPERTY(VisibleAnywhere, Category = "NXJ|Player")
	TObjectPtr<UNXJHealthComponent> Health;

	UPROPERTY(VisibleAnywhere, Category = "NXJ|Player")
	TObjectPtr<UNXJCombatComponent> Combat;

	UPROPERTY()
	TObjectPtr<UNXJPlayerData> PlayerData;

	UPROPERTY()
	TObjectPtr<UInputAction> MoveAction;

	UPROPERTY()
	TObjectPtr<UInputAction> AttackAction;

	UPROPERTY()
	TObjectPtr<UInputAction> SaveAction;

	UPROPERTY()
	TObjectPtr<UInputAction> LoadAction;

	UPROPERTY()
	TObjectPtr<UInputAction> ResetAction;

	bool bDead = false;
	FVector InitialSpawnLocation = FVector(0.0f, 0.0f, 100.0f);
	FVector RespawnLocation = FVector(0.0f, 0.0f, 100.0f);
	FTimerHandle RespawnTimerHandle;
};
