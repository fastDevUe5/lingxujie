#include "LXJGameMode.h"

#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "LXJCharacter.h"
#include "LXJCombatComponent.h"
#include "LXJFlowSubsystem.h"
#include "LXJHealthComponent.h"
#include "LXJHUD.h"
#include "LXJProgressComponent.h"

ALXJGameMode::ALXJGameMode()
{
	// Cultivation prototype uses the third-person player character (sprint / dash / glide).
	DefaultPawnClass = ALXJCharacter::StaticClass();
	HUDClass = ALXJHUD::StaticClass();
}

void ALXJGameMode::StartPlay()
{
	Super::StartPlay();
	// LXJ-718: the world scene is up; the offline front-end machine enters or stays in World.
	if (ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(GetWorld()))
	{
		Flow->NotifyOfflineFrontend(ELXJOfflineFrontendEvent::WorldSceneReady, TEXT("ALXJGameMode::StartPlay"));
	}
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
	const FLXJCharacterDef& Definition = Flow->GetCharacterDef();
	Character->ApplyCreationDef(Definition);

	ULXJProgressComponent* Progress = Character->GetProgressComponent();
	if (!Progress)
	{
		UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] SYNC: character has no progress component; roster level not applied"));
		return;
	}
	// LXJ-600: the roster level is the source of truth across scenes. Initialize the run progress
	// from it before any experience is earned, then mirror play level ups back into the roster.
	Progress->InitializeLevel(Definition.Level);
	Progress->OnLevelUp.AddUObject(this, &ALXJGameMode::HandlePlayerLevelUp);
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SYNC: entry name=%s roster_level=%d progress_level=%d exp=%.1f"),
		*Definition.Name, Definition.Level, Progress->GetLevel(), Progress->GetExperience());
	if (const ULXJHealthComponent* Health = Character->GetHealthComponent())
	{
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SYNC: entry stats max_health=%.1f health=%.1f attack=%.2f"),
			Health->GetMaxHealth(), Health->GetHealth(),
			Character->GetCombatComponent() ? Character->GetCombatComponent()->GetAttackPercent() : 0.f);
	}
}

void ALXJGameMode::HandlePlayerLevelUp(int32 NewLevel, AActor* LeveledActor)
{
	ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(this);
	if (!Flow)
	{
		UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] SYNC: level up had no flow subsystem; roster not updated"));
		return;
	}
	const bool bSaved = Flow->SetSelectedCharacterLevel(NewLevel);
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SYNC: level up %s level=%d -> roster slot=%d roster_level=%d save=%s"),
		*GetNameSafe(LeveledActor), NewLevel, Flow->GetSelectedCharacterIndex(),
		Flow->GetCharacterDef().Level, bSaved ? TEXT("ok") : TEXT("FAILED"));
}
