#include "LXJProgressComponent.h"

#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/Actor.h"
#include "HAL/IConsoleManager.h"
#include "LXJCombatComponent.h"
#include "LXJHealthComponent.h"

ULXJProgressComponent::ULXJProgressComponent()
{
	// Ticks only to fade the level-up banner; cheap enough to leave on.
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
}

float ULXJProgressComponent::ExperienceRequiredForLevel(int32 InLevel)
{
	// Gentle linear ramp: 100 exp for level 1 -> 2, then +50 per level.
	// Tuned so one training dummy (45 exp) is a meaningful bite at level 1.
	const int32 SafeLevel = FMath::Clamp(InLevel, 1, LevelCap);
	return 50.f + 50.f * static_cast<float>(SafeLevel);
}

float ULXJProgressComponent::GetExperiencePercent() const
{
	if (IsMaxLevel())
	{
		return 1.f;
	}
	const float Required = ExperienceRequiredForLevel(Level);
	return Required > 0.f ? FMath::Clamp(Experience / Required, 0.f, 1.f) : 0.f;
}

int32 ULXJProgressComponent::AddExperience(float Amount)
{
	if (Amount <= 0.f || IsMaxLevel())
	{
		return 0;
	}

	Experience += Amount;

	int32 LevelsGained = 0;
	while (Level < LevelCap && Experience >= ExperienceRequiredForLevel(Level))
	{
		Experience -= ExperienceRequiredForLevel(Level);
		++Level;
		++LevelsGained;
		ApplyLevelUp(Level);
	}

	if (IsMaxLevel())
	{
		Experience = 0.f;
	}

	return LevelsGained;
}

void ULXJProgressComponent::InitializeLevel(int32 InLevel)
{
	const int32 Target = FMath::Clamp(InLevel, 1, LevelCap);
	if (Target < Level)
	{
		// A one-way entry initializer: never take away stats already earned in play.
		return;
	}
	const int32 LevelsToGrant = Target - Level;
	Level = Target;
	Experience = 0.f;
	// Grant the per-level stats the roster level already represents, without firing level-up
	// feedback: nothing just happened, the character simply entered the world at this level.
	for (int32 LevelIndex = 0; LevelIndex < LevelsToGrant; ++LevelIndex)
	{
		ApplyStatReward();
	}
}

void ULXJProgressComponent::GrantKillReward(AActor* Killer, float Amount)
{
	if (!Killer || Amount <= 0.f)
	{
		return;
	}

	// No cast to the player class on purpose: anything carrying a progress component
	// (player now, pets/parties later) earns the reward.
	if (ULXJProgressComponent* Target = Killer->FindComponentByClass<ULXJProgressComponent>())
	{
		Target->AddExperience(Amount);
	}
}

void ULXJProgressComponent::SetStatTargets(ULXJHealthComponent* InHealth, ULXJCombatComponent* InCombat)
{
	HealthTarget = InHealth;
	CombatTarget = InCombat;
}

void ULXJProgressComponent::ApplyStatReward()
{
	AActor* Owner = GetOwner();

	ULXJHealthComponent* Health = HealthTarget
		? HealthTarget.Get()
		: (Owner ? Owner->FindComponentByClass<ULXJHealthComponent>() : nullptr);
	if (Health)
	{
		// Level ups grow the bar and heal by the same amount: no free full heal every level.
		Health->AddMaxHealth(MaxHealthPerLevel, MaxHealthPerLevel);
	}

	ULXJCombatComponent* Combat = CombatTarget
		? CombatTarget.Get()
		: (Owner ? Owner->FindComponentByClass<ULXJCombatComponent>() : nullptr);
	if (Combat)
	{
		Combat->AddAttackPercent(AttackPercentPerLevel);
	}
}

void ULXJProgressComponent::ApplyLevelUp(int32 NewLevel)
{
	AActor* Owner = GetOwner();
	ApplyStatReward();

	LevelUpFlash = LevelUpFlashDuration;
	PrimaryComponentTick.SetTickFunctionEnable(true);

	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] %s reached level %d"), *GetNameSafe(Owner), NewLevel);
	OnLevelUp.Broadcast(NewLevel, Owner);
}

void ULXJProgressComponent::AdvanceLevelUpFlash(float DeltaSeconds)
{
	if (LevelUpFlash <= 0.f)
	{
		return;
	}

	LevelUpFlash = FMath::Max(0.f, LevelUpFlash - DeltaSeconds);
	if (LevelUpFlash <= 0.f)
	{
		// Nothing left to animate: stop ticking until the next level up.
		PrimaryComponentTick.SetTickFunctionEnable(false);
	}
}

void ULXJProgressComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	AdvanceLevelUpFlash(DeltaTime);
}

namespace
{
	// Verification hook for the LXJ-600 level sync check (and later PIE probes): grants experience
	// to the PIE player through the same AddExperience path kills use.
	void LXJGrantExperience(const TArray<FString>& Args, UWorld* World)
	{
		if (!World)
		{
			return;
		}
		APlayerController* PC = World->GetFirstPlayerController();
		APawn* Pawn = PC ? PC->GetPawn() : nullptr;
		ULXJProgressComponent* Progress = Pawn ? Pawn->FindComponentByClass<ULXJProgressComponent>() : nullptr;
		if (!Progress)
		{
			UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] PROGRESS: GrantExp found no player progress component"));
			return;
		}
		const float Amount = Args.Num() > 0 ? FCString::Atof(*Args[0]) : 0.f;
		const int32 Gained = Progress->AddExperience(Amount);
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] PROGRESS: GrantExp %.1f -> gained=%d level=%d exp=%.1f"),
			Amount, Gained, Progress->GetLevel(), Progress->GetExperience());
	}

	FAutoConsoleCommandWithWorldAndArgs GLXJGrantExperienceCommand(
		TEXT("LingXuJie.GrantExp"),
		TEXT("LXJ-600 verification: LingXuJie.GrantExp <amount> grants experience to the PIE player."),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&LXJGrantExperience));
}
