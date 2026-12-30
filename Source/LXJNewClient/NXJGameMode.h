#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "NXJGameMode.generated.h"

class UStaticMesh;
class AStaticMeshActor;

/**
 * Game mode for L_NewClient_Arena. Builds the arena from engine primitives plus optional
 * /Game/NewClient placeholder meshes, spawns the target and hosts the automated self-test.
 */
UCLASS()
class LXJNEWCLIENT_API ANXJGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	ANXJGameMode();

	virtual void InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage) override;
	virtual void StartPlay() override;

private:
	void BuildArena();
	AStaticMeshActor* SpawnMesh(UStaticMesh* Mesh, const FVector& Location, const FRotator& Rotation, const FVector& Scale, bool bCollide);
	void SelfTestBegin();
	void SelfTestMoveTick();
	void SelfTestAttack();
	void SelfTestVerify();
	void SelfTestReset();
	void SelfTestFinish(bool bPass, const FString& Message);

	FTimerHandle SelfTestMoveTimer;
	FTimerHandle SelfTestAttackTimer;
	FTimerHandle SelfTestVerifyTimer;
	int32 SelfTestAttackCount = 0;
	double SelfTestMoveStart = 0.0;
	FVector SelfTestInitialLocation = FVector::ZeroVector;
};
