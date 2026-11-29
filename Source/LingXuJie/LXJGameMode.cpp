#include "LXJGameMode.h"

#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "LXJCharacter.h"
#include "LXJFlowSubsystem.h"
#include "LXJHUD.h"

ALXJGameMode::ALXJGameMode()
{
	// Cultivation prototype uses the third-person player character (sprint / dash / glide).
	DefaultPawnClass = ALXJCharacter::StaticClass();
	HUDClass = ALXJHUD::StaticClass();
}

void ALXJGameMode::StartPlay()
{
	Super::StartPlay();
	ApplyCreationDefToPlayer();
}

void ALXJGameMode::ApplyCreationDefToPlayer()
{
	UWorld* World = GetWorld();
	ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(World);
	if (!Flow)
	{
		UE_LOG(LogTemp, Verbose, TEXT("[LingXuJie] CHAR: no flow subsystem; keeping the default character"));
		return;
	}
	if (!Flow->HasCharacterDef())
	{
		// Entering the world directly (PIE on this map, or a future "quick start") must not change anything.
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHAR: no committed character; keeping the default one"));
		return;
	}

	APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
	ALXJCharacter* Character = PC ? Cast<ALXJCharacter>(PC->GetPawn()) : nullptr;
	if (!Character)
	{
		UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] CHAR: committed character exists but no pawn to apply it to"));
		return;
	}
	Character->ApplyCreationDef(Flow->GetCharacterDef());
}
