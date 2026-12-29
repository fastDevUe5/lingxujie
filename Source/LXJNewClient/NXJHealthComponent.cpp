#include "NXJHealthComponent.h"

UNXJHealthComponent::UNXJHealthComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}

void UNXJHealthComponent::InitializeHealth(float InMaxHealth)
{
	MaxHealth = FMath::Max(1.0f, InMaxHealth);
	CurrentHealth = MaxHealth;
}

void UNXJHealthComponent::ResetHealth()
{
	CurrentHealth = MaxHealth;
}

float UNXJHealthComponent::ApplyDamage(float Amount)
{
	if (Amount <= 0.0f || CurrentHealth <= 0.0f)
	{
		return 0.0f;
	}

	const float Applied = FMath::Min(Amount, CurrentHealth);
	CurrentHealth -= Applied;
	UE_LOG(LogTemp, Verbose, TEXT("[NewClient] HEALTH %s %.1f -> %.1f"),
		*GetOwner()->GetName(), CurrentHealth + Applied, CurrentHealth);

	if (CurrentHealth <= 0.0f)
	{
		CurrentHealth = 0.0f;
		OnDied.Broadcast();
	}
	return Applied;
}

void UNXJHealthComponent::SetCurrentHealth(float Value)
{
	CurrentHealth = FMath::Clamp(Value, 0.0f, MaxHealth);
}
