#include "LXJFrontEndModes.h"

#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "LXJCharMakeHUD.h"
#include "LXJCharMakePawn.h"
#include "LXJFlowSubsystem.h"

namespace
{
	// Edge detection for the select scene's Enter. A file-static rather than a member: adding a member to
	// a UCLASS is a class-layout change, which needs a full rebuild instead of Live Coding.
	bool GSelectEnterHeld = false;
}

// A scene with no player pawn. bStartPlayersAsSpectators is protected, so each derived constructor sets
// its own - a free helper cannot reach it.
ALXJLoginGameMode::ALXJLoginGameMode()
{
	DefaultPawnClass = nullptr;
	bStartPlayersAsSpectators = true;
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
