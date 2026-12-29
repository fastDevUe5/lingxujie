#include "NXJCombatComponent.h"
#include "NXJTarget.h"
#include "NXJHealthComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"

UNXJCombatComponent::UNXJCombatComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}

void UNXJCombatComponent::Configure(float InDamage, float InInterval, float InRange)
{
	Damage = FMath::Max(0.0f, InDamage);
	AttackInterval = FMath::Max(0.0f, InInterval);
	AttackRange = FMath::Max(0.0f, InRange);
}

void UNXJCombatComponent::ResetCooldown()
{
	LastAttackTime = -1000.0f;
	bLastAttackHit = false;
}

bool UNXJCombatComponent::TryAttack()
{
	UWorld* World = GetWorld();
	APawn* OwnerPawn = Cast<APawn>(GetOwner());
	if (!World || !OwnerPawn)
	{
		return false;
	}

	const float Now = World->GetTimeSeconds();
	if (Now - LastAttackTime < AttackInterval)
	{
		return false;
	}
	LastAttackTime = Now;
	bLastAttackHit = false;

	const FVector Origin = OwnerPawn->GetActorLocation();
	const FVector Forward = OwnerPawn->GetActorForwardVector();

	ANXJTarget* Best = nullptr;
	float BestDistance = TNumericLimits<float>::Max();
	for (TActorIterator<ANXJTarget> It(World); It; ++It)
	{
		ANXJTarget* Target = *It;
		if (!Target || !Target->IsAlive())
		{
			continue;
		}
		const FVector Delta = Target->GetActorLocation() - Origin;
		const float Distance = Delta.Size();
		if (Distance > AttackRange || Distance >= BestDistance)
		{
			continue;
		}
		if (Distance > KINDA_SMALL_NUMBER && FVector::DotProduct(Forward, Delta / Distance) < 0.0f)
		{
			continue;
		}
		Best = Target;
		BestDistance = Distance;
	}

	if (Best)
	{
		Best->ReceiveHit(Damage);
		bLastAttackHit = true;
		UE_LOG(LogTemp, Display, TEXT("[NewClient] ATTACK hit=%s damage=%.0f target_hp=%.0f"),
			*Best->GetName(), Damage, Best->GetHealth() ? Best->GetHealth()->GetCurrentHealth() : 0.0f);
	}
	else
	{
		UE_LOG(LogTemp, Display, TEXT("[NewClient] ATTACK miss origin=%s"), *Origin.ToCompactString());
	}
	return true;
}
