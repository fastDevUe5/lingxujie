#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "NXJSaveGame.generated.h"

/** Local-only save payload for the new-client prototype. No network state is involved. */
UCLASS()
class LXJNEWCLIENT_API UNXJSaveGame : public USaveGame
{
	GENERATED_BODY()

public:
	UPROPERTY()
	int32 SaveVersion = 1;

	UPROPERTY()
	FString ProfileName = TEXT("NXJ_Prototype");

	UPROPERTY()
	float PlayerHealth = 100.0f;

	UPROPERTY()
	FVector PlayerLocation = FVector(0.0f, 0.0f, 100.0f);

	UPROPERTY()
	FRotator PlayerRotation = FRotator::ZeroRotator;

	UPROPERTY()
	int32 DefeatCount = 0;

	UPROPERTY()
	int32 PlayerDeathCount = 0;
};
