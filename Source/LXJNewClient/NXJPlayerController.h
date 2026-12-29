#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "NXJPlayerController.generated.h"

/** Sets up the Enhanced Input mapping context and creates the UMG HUD on the local player. */
UCLASS()
class LXJNEWCLIENT_API ANXJPlayerController : public APlayerController
{
	GENERATED_BODY()

public:
	ANXJPlayerController();

	virtual void BeginPlay() override;
};
