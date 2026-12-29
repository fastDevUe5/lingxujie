#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "NXJGameSubsystem.generated.h"

DECLARE_MULTICAST_DELEGATE(FNXJStateChanged);

/**
 * Owns all session-persistent state and local save I/O for the new client.
 * Lives on UGameInstance so counts survive level travel and are available before the pawn spawns.
 */
UCLASS()
class LXJNEWCLIENT_API UNXJGameSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;

	UFUNCTION(BlueprintPure, Category = "NXJ|Save", meta = (WorldContext = "WorldContextObject"))
	static UNXJGameSubsystem* Get(const UObject* WorldContextObject);

	UFUNCTION(BlueprintCallable, Category = "NXJ|Save")
	bool SavePlayerState(float Health, FVector Location, FRotator Rotation);

	UFUNCTION(BlueprintCallable, Category = "NXJ|Save")
	bool LoadSavedGame();

	UFUNCTION(BlueprintCallable, Category = "NXJ|Save")
	void ResetProgress(bool bDeleteSaveFile);

	bool HasSavedState() const { return bHasSavedState; }
	FString GetSaveSlotName() const { return SaveSlot; }
	FString GetLastStatus() const { return LastStatus; }
	int32 GetDefeatCount() const { return DefeatCount; }
	int32 GetPlayerDeathCount() const { return PlayerDeathCount; }
	float GetSavedHealth() const { return SavedHealth; }
	FVector GetSavedLocation() const { return SavedLocation; }
	FRotator GetSavedRotation() const { return SavedRotation; }

	UFUNCTION(BlueprintCallable, Category = "NXJ|Save")
	void NotifyTargetDefeated();

	UFUNCTION(BlueprintCallable, Category = "NXJ|Save")
	void NotifyPlayerDied();

	/** Broadcast whenever counts, saved state or the status line changes; HUD polls values each tick. */
	FNXJStateChanged OnStateChanged;

private:
	void ReloadFromDisk();

	FString SaveSlot = TEXT("NXJ_Prototype_Save");
	FString LastStatus = TEXT("NEW GAME");
	bool bHasSavedState = false;
	int32 DefeatCount = 0;
	int32 PlayerDeathCount = 0;
	float SavedHealth = 100.0f;
	FVector SavedLocation = FVector(0.0f, 0.0f, 100.0f);
	FRotator SavedRotation = FRotator::ZeroRotator;
};
