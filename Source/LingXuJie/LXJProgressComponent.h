// Cultivation progress: experience, level ups and the stat rewards they hand out.
// Kept free of world/HUD lookups so the whole curve is unit-testable.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "LXJProgressComponent.generated.h"

class ULXJCombatComponent;
class ULXJHealthComponent;

DECLARE_MULTICAST_DELEGATE_TwoParams(FOnLXJLevelUp, int32 /*NewLevel*/, AActor* /*Owner*/);

UCLASS(ClassGroup = (LingXuJie), meta = (BlueprintSpawnableComponent))
class LINGXUJIE_API ULXJProgressComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	ULXJProgressComponent();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** Adds experience and rolls any level ups it earns. Returns the number of levels gained. */
	int32 AddExperience(float Amount);

	/**
	 * LXJ-600: entry from the selected roster character. Sets the starting level (clamped to
	 * 1..LevelCap), clears banked experience and grants the stat rewards of the levels gained so
	 * far. It does not broadcast OnLevelUp or flash the banner: nothing "just happened" in play.
	 * Calling it again with the same level is a no-op on stats.
	 */
	void InitializeLevel(int32 InLevel);

	/** Gives kill experience to the actor that landed the killing blow. */
	static void GrantKillReward(AActor* Killer, float Amount);

	/**
	 * Binds the components that level ups buff. Owners that build their components in C++
	 * (the player character) call this once; the owner lookup below is just a safety net.
	 */
	void SetStatTargets(ULXJHealthComponent* InHealth, ULXJCombatComponent* InCombat);

	/** Advances the level-up banner flash. Public so tests can drive it without a world. */
	void AdvanceLevelUpFlash(float DeltaSeconds);

	/**
	 * Exact experience needed to go from Level to Level + 1, from the authoritative
	 * /Game/Data/DT_LevelExp row for the level (LXJ-607). Static so the curve is easy to test;
	 * returns 0 when the table or row is missing (never an invented value).
	 */
	static int64 ExperienceRequiredForLevelExact(int32 InLevel);

	/** Float display wrapper around ExperienceRequiredForLevelExact (HUD / legacy callers). */
	static float ExperienceRequiredForLevel(int32 InLevel);

	static constexpr int32 LevelCap = 60;

	UFUNCTION(BlueprintPure, Category = "LingXuJie|Progress")
	int32 GetLevel() const { return Level; }

	UFUNCTION(BlueprintPure, Category = "LingXuJie|Progress")
	float GetExperience() const { return static_cast<float>(Experience); }

	UFUNCTION(BlueprintPure, Category = "LingXuJie|Progress")
	float GetExperienceToNextLevel() const { return ExperienceRequiredForLevel(Level); }

	UFUNCTION(BlueprintPure, Category = "LingXuJie|Progress")
	float GetExperiencePercent() const;

	UFUNCTION(BlueprintPure, Category = "LingXuJie|Progress")
	bool IsMaxLevel() const { return Level >= LevelCap; }

	/** 1.0 right after a level up, fading to 0.0 - the HUD uses it for the level banner. */
	UFUNCTION(BlueprintPure, Category = "LingXuJie|Progress")
	float GetLevelUpFlashPercent() const { return LevelUpFlashDuration > 0.f ? LevelUpFlash / LevelUpFlashDuration : 0.f; }

	FOnLXJLevelUp OnLevelUp;

	UPROPERTY(EditAnywhere, Category = "LingXuJie|Progress")
	float MaxHealthPerLevel = 18.f;

	UPROPERTY(EditAnywhere, Category = "LingXuJie|Progress")
	float AttackPercentPerLevel = 0.04f;

private:
	/** Applies one level's stat rewards to the bound (or owner-found) health/combat components. */
	void ApplyStatReward();

	/** Stat reward + flash + log + OnLevelUp broadcast for a level gained during play. */
	void ApplyLevelUp(int32 NewLevel);

	UPROPERTY()
	TObjectPtr<ULXJHealthComponent> HealthTarget;

	UPROPERTY()
	TObjectPtr<ULXJCombatComponent> CombatTarget;

	UPROPERTY(EditAnywhere, Category = "LingXuJie|Progress")
	int32 Level = 1;

	/** double keeps whole-experience accumulation exact up to the client's int64 curve values. */
	UPROPERTY(EditAnywhere, Category = "LingXuJie|Progress")
	double Experience = 0.0;

	float LevelUpFlash = 0.f;
	float LevelUpFlashDuration = 1.6f;
};
