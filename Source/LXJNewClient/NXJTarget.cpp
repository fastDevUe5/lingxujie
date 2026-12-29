#include "NXJTarget.h"
#include "NXJTargetData.h"
#include "NXJHealthComponent.h"
#include "NXJCharacter.h"
#include "NXJGameSubsystem.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "TimerManager.h"

ANXJTarget::ANXJTarget()
{
	PrimaryActorTick.bCanEverTick = true;

	MeshComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	RootComponent = MeshComponent;
	MeshComponent->SetMobility(EComponentMobility::Movable);
	MeshComponent->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	MeshComponent->SetGenerateOverlapEvents(false);

	Health = CreateDefaultSubobject<UNXJHealthComponent>(TEXT("Health"));
}

void ANXJTarget::BeginPlay()
{
	Super::BeginPlay();

	TargetData = LoadObject<UNXJTargetData>(nullptr, TEXT("/Game/NewClient/Data/DA_NXJ_Target.DA_NXJ_Target"));
	if (!TargetData)
	{
		UE_LOG(LogTemp, Warning, TEXT("[NewClient] TARGET data missing, using class defaults"));
	}
	else if (!TargetData->Mesh.IsNull())
	{
		if (UStaticMesh* LoadedMesh = TargetData->Mesh.LoadSynchronous())
		{
			MeshComponent->SetStaticMesh(LoadedMesh);
		}
	}
	if (!MeshComponent->GetStaticMesh())
	{
		if (UStaticMesh* Sphere = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")))
		{
			MeshComponent->SetStaticMesh(Sphere);
			MeshComponent->SetRelativeLocation(FVector(0.0f, 0.0f, 90.0f));
			MeshComponent->SetRelativeScale3D(FVector(0.7f, 0.7f, 1.0f));
		}
	}

	const float MaxHealth = TargetData ? TargetData->MaxHealth : 100.0f;
	Health->InitializeHealth(MaxHealth);
	Health->OnDied.AddUObject(this, &ANXJTarget::HandleDied);
	UE_LOG(LogTemp, Display, TEXT("[NewClient] TARGET ready hp=%.0f mesh=%s"),
		MaxHealth, *GetNameSafe(MeshComponent->GetStaticMesh()));
}

void ANXJTarget::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bDead || !Health || !Health->IsAlive())
	{
		return;
	}

	ANXJCharacter* Player = Cast<ANXJCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!Player || !Player->IsAlive())
	{
		CounterClock = 0.0f;
		return;
	}

	const float Range = TargetData ? TargetData->CounterattackRange : 190.0f;
	const float Interval = TargetData ? TargetData->CounterattackInterval : 1.2f;
	const float Damage = TargetData ? TargetData->CounterattackDamage : 8.0f;

	if (FVector::Dist(GetActorLocation(), Player->GetActorLocation()) <= Range)
	{
		CounterClock += DeltaSeconds;
		if (CounterClock >= FMath::Max(0.05f, Interval))
		{
			CounterClock = 0.0f;
			const float Applied = Player->GetHealth()->ApplyDamage(Damage);
			UE_LOG(LogTemp, Display, TEXT("[NewClient] COUNTER damage=%.0f player_hp=%.0f"),
				Applied, Player->GetHealth()->GetCurrentHealth());
		}
	}
	else
	{
		CounterClock = FMath::Max(0.0f, CounterClock - DeltaSeconds);
	}
}

void ANXJTarget::ReceiveHit(float Amount)
{
	if (bDead || !Health)
	{
		return;
	}
	Health->ApplyDamage(Amount);
}

bool ANXJTarget::IsAlive() const
{
	return !bDead && Health && Health->IsAlive();
}

void ANXJTarget::HandleDied()
{
	if (bDead)
	{
		return;
	}
	bDead = true;
	CounterClock = 0.0f;
	SetActorHiddenInGame(true);
	SetActorEnableCollision(false);

	if (UNXJGameSubsystem* Subsystem = UNXJGameSubsystem::Get(this))
	{
		Subsystem->NotifyTargetDefeated();
	}

	if (ANXJCharacter* Player = Cast<ANXJCharacter>(UGameplayStatics::GetPlayerPawn(this, 0)))
	{
		Player->SaveCurrentState();
	}

	const float Delay = TargetData ? FMath::Max(0.1f, TargetData->RespawnDelay) : 2.0f;
	GetWorldTimerManager().SetTimer(RespawnTimerHandle, this, &ANXJTarget::Respawn, Delay, false);
	UE_LOG(LogTemp, Display, TEXT("[NewClient] TARGET defeated respawn=%.1fs"), Delay);
}

void ANXJTarget::Respawn()
{
	bDead = false;
	CounterClock = 0.0f;
	Health->ResetHealth();
	SetActorHiddenInGame(false);
	SetActorEnableCollision(true);
	UE_LOG(LogTemp, Display, TEXT("[NewClient] TARGET respawn hp=%.0f"), Health->GetCurrentHealth());
}
