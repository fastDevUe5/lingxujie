#include "LXJFrontEndModes.h"

#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "LXJCharMakeHUD.h"
#include "LXJCharMakePawn.h"
#include "LXJFlowSubsystem.h"

namespace
{
	// Edge detection for the front-end scenes' single key. File-statics rather than members: adding a member
	// to a UCLASS is a class-layout change, which needs a full rebuild instead of Live Coding.
	bool GLoginEnterHeld = false;
	bool GSelectEnterHeld = false;
}

// A scene with no player pawn. bStartPlayersAsSpectators is protected, so each derived constructor sets
// its own - a free helper cannot reach it.
ALXJLoginGameMode::ALXJLoginGameMode()
{
	DefaultPawnClass = nullptr;
	bStartPlayersAsSpectators = true;
	PrimaryActorTick.bCanEverTick = true;
}

void ALXJLoginGameMode::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	UWorld* World = GetWorld();
	APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
	if (!PC)
	{
		return;
	}

	const bool bDown = PC->IsInputKeyDown(EKeys::Enter);
	if (bDown && !GLoginEnterHeld)
	{
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: enter -> character creation"));
		if (ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(World))
		{
			Flow->StartCharMake();
		}
	}
	GLoginEnterHeld = bDown;
}

ALXJCharMakeGameMode::ALXJCharMakeGameMode()
{
	DefaultPawnClass = ALXJCharMakePawn::StaticClass();
	HUDClass = ALXJCharMakeHUD::StaticClass();
}

ALXJSelectGameMode::ALXJSelectGameMode()
{
	DefaultPawnClass = nullptr;
	bStartPlayersAsSpectators = true;
	PrimaryActorTick.bCanEverTick = true;
}

void ALXJSelectGameMode::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	UWorld* World = GetWorld();
	APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
	if (!PC)
	{
		return;
	}

	const bool bDown = PC->IsInputKeyDown(EKeys::Enter);
	if (bDown && !GSelectEnterHeld)
	{
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: enter -> world"));
		if (ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(World))
		{
			Flow->EnterWorld();
		}
	}
	GSelectEnterHeld = bDown;
}
