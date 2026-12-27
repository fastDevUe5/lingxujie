// LingXuJie - cultivation (xiuxian) 3D MMO prototype.
// Phase 0 is a single-player vertical slice; module is kept engine-light on purpose.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "LXJGameMode.generated.h"

/**
 * Sandbox game mode: lets us fly around a generated level and validate the build/cook/run loop
 * before any gameplay systems exist.
 *
 * It also hands the creation screen's result to the spawned character. Without a committed definition it
 * behaves exactly as before - the flow subsystem simply has nothing to apply.
 */
UCLASS()
class LINGXUJIE_API ALXJGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	ALXJGameMode();

	virtual void StartPlay() override;

private:
	void ApplyCreationDefToPlayer();
	void HandlePlayerLevelUp(int32 NewLevel, AActor* LeveledActor);
};
