#include "NXJCharacter.h"
#include "NXJPlayerData.h"
#include "NXJHealthComponent.h"
#include "NXJCombatComponent.h"
#include "NXJGameSubsystem.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "EnhancedInputComponent.h"
#include "InputAction.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "TimerManager.h"

ANXJCharacter::ANXJCharacter()
{
	PrimaryActorTick.bCanEverTick = true;

	GetCapsuleComponent()->InitCapsuleSize(34.0f, 88.0f);
	bUseControllerRotationYaw = false;
	bUseControllerRotationPitch = false;
	bUseControllerRotationRoll = false;

	UCharacterMovementComponent* Movement = GetCharacterMovement();
	Movement->bOrientRotationToMovement = false;
	Movement->MaxWalkSpeed = 420.0f;
	Movement->BrakingDecelerationWalking = 1800.0f;
	Movement->MaxAcceleration = 1800.0f;

	CameraBoom = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraBoom"));
	CameraBoom->SetupAttachment(RootComponent);
	CameraBoom->TargetArmLength = 620.0f;
	CameraBoom->SocketOffset = FVector(0.0f, 0.0f, 70.0f);
	CameraBoom->SetRelativeRotation(FRotator(-22.0f, 0.0f, 0.0f));
	CameraBoom->bUsePawnControlRotation = false;
	CameraBoom->bDoCollisionTest = false;

	FollowCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("FollowCamera"));
	FollowCamera->SetupAttachment(CameraBoom, USpringArmComponent::SocketName);
	FollowCamera->bUsePawnControlRotation = false;

	BodyMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BodyMesh"));
	BodyMesh->SetupAttachment(RootComponent);
	BodyMesh->SetRelativeLocation(FVector(0.0f, 0.0f, -88.0f));
	BodyMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	BodyMesh->SetGenerateOverlapEvents(false);

	Health = CreateDefaultSubobject<UNXJHealthComponent>(TEXT("Health"));
	Combat = CreateDefaultSubobject<UNXJCombatComponent>(TEXT("Combat"));
}

void ANXJCharacter::BeginPlay()
{
	Super::BeginPlay();

	InitialSpawnLocation = GetActorLocation();
	RespawnLocation = InitialSpawnLocation;

	PlayerData = LoadObject<UNXJPlayerData>(nullptr, TEXT("/Game/NewClient/Data/DA_NXJ_Player.DA_NXJ_Player"));
	if (!PlayerData)
	{
		UE_LOG(LogTemp, Warning, TEXT("[NewClient] PLAYER data missing, using class defaults"));
	}

	const float MaxHealth = PlayerData ? PlayerData->MaxHealth : 100.0f;
	const float MoveSpeed = PlayerData ? PlayerData->MoveSpeed : 420.0f;
	const float Damage = PlayerData ? PlayerData->AttackDamage : 25.0f;
	const float Interval = PlayerData ? PlayerData->AttackInterval : 0.6f;
	const float Range = PlayerData ? PlayerData->AttackRange : 200.0f;

	Health->InitializeHealth(MaxHealth);
	Health->OnDied.AddUObject(this, &ANXJCharacter::HandleDeath);
	GetCharacterMovement()->MaxWalkSpeed = MoveSpeed;
	Combat->Configure(Damage, Interval, Range);

	if (PlayerData && !PlayerData->Mesh.IsNull())
	{
		if (UStaticMesh* LoadedMesh = PlayerData->Mesh.LoadSynchronous())
		{
			BodyMesh->SetStaticMesh(LoadedMesh);
		}
	}

	if (UNXJGameSubsystem* Subsystem = UNXJGameSubsystem::Get(this))
	{
		if (Subsystem->HasSavedState())
		{
			ApplyLoadedState();
		}
	}

	UE_LOG(LogTemp, Display, TEXT("[NewClient] PLAYER ready hp=%.0f pos=%s mesh=%s"),
		Health->GetCurrentHealth(), *GetActorLocation().ToCompactString(), *GetNameSafe(BodyMesh->GetStaticMesh()));
}

void ANXJCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);
	UEnhancedInputComponent* Enhanced = Cast<UEnhancedInputComponent>(PlayerInputComponent);
	if (!Enhanced)
	{
		UE_LOG(LogTemp, Error, TEXT("[NewClient] INPUT component is not UEnhancedInputComponent"));
		return;
	}

	auto LoadInputAction = [this](const TCHAR* Name) -> UInputAction*
	{
		const FString Path = FString::Printf(TEXT("/Game/NewClient/Input/%s.%s"), Name, Name);
		return LoadObject<UInputAction>(this, *Path);
	};

	MoveAction = LoadInputAction(TEXT("IA_NXJ_Move"));
	AttackAction = LoadInputAction(TEXT("IA_NXJ_Attack"));
	SaveAction = LoadInputAction(TEXT("IA_NXJ_Save"));
	LoadAction = LoadInputAction(TEXT("IA_NXJ_Load"));
	ResetAction = LoadInputAction(TEXT("IA_NXJ_Reset"));

	if (MoveAction)
	{
		Enhanced->BindAction(MoveAction, ETriggerEvent::Triggered, this, &ANXJCharacter::HandleMove);
	}
	if (AttackAction)
	{
		Enhanced->BindAction(AttackAction, ETriggerEvent::Started, this, &ANXJCharacter::HandleAttack);
	}
	if (SaveAction)
	{
		Enhanced->BindAction(SaveAction, ETriggerEvent::Started, this, &ANXJCharacter::HandleSave);
	}
	if (LoadAction)
	{
		Enhanced->BindAction(LoadAction, ETriggerEvent::Started, this, &ANXJCharacter::HandleLoad);
	}
	if (ResetAction)
	{
		Enhanced->BindAction(ResetAction, ETriggerEvent::Started, this, &ANXJCharacter::HandleReset);
	}

	UE_LOG(LogTemp, Display, TEXT("[NewClient] INPUT bound move=%d attack=%d save=%d load=%d reset=%d"),
		MoveAction ? 1 : 0, AttackAction ? 1 : 0, SaveAction ? 1 : 0, LoadAction ? 1 : 0, ResetAction ? 1 : 0);
}

void ANXJCharacter::HandleMove(const FInputActionValue& Value)
{
	MoveInput(Value.Get<FVector2D>());
}

void ANXJCharacter::MoveInput(const FVector2D& Axis)
{
	if (bDead)
	{
		return;
	}
	AddMovementInput(GetActorForwardVector(), Axis.Y);
	AddMovementInput(GetActorRightVector(), Axis.X);
}

void ANXJCharacter::HandleAttack(const FInputActionValue& Value)
{
	PerformAttack();
}

void ANXJCharacter::PerformAttack()
{
	if (bDead || !Combat)
	{
		return;
	}
	if (Combat->TryAttack() && Combat->DidLastAttackConnect() && PlayerData && !PlayerData->AttackSound.IsNull())
	{
		if (USoundBase* Sound = PlayerData->AttackSound.LoadSynchronous())
		{
			UGameplayStatics::PlaySoundAtLocation(this, Sound, GetActorLocation());
		}
	}
}

void ANXJCharacter::HandleSave(const FInputActionValue& Value)
{
	SaveCurrentState();
}

void ANXJCharacter::HandleLoad(const FInputActionValue& Value)
{
	LoadSavedState();
}

void ANXJCharacter::HandleReset(const FInputActionValue& Value)
{
	ResetPrototype();
}

void ANXJCharacter::SaveCurrentState()
{
	UNXJGameSubsystem* Subsystem = UNXJGameSubsystem::Get(this);
	if (!Subsystem || !Health)
	{
		return;
	}

	const bool bAlive = IsAlive();
	const float HealthValue = bAlive ? Health->GetCurrentHealth() : Health->GetMaxHealth();
	const FVector Location = bAlive ? GetActorLocation() : RespawnLocation;
	const FRotator Rotation = bAlive ? GetActorRotation() : FRotator::ZeroRotator;
	Subsystem->SavePlayerState(HealthValue, Location, Rotation);
}

void ANXJCharacter::ApplyLoadedState()
{
	UNXJGameSubsystem* Subsystem = UNXJGameSubsystem::Get(this);
	if (!Subsystem || !Subsystem->HasSavedState())
	{
		return;
	}

	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(RespawnTimerHandle);
	}
	bDead = false;
	Health->SetCurrentHealth(Subsystem->GetSavedHealth());
	if (Health->GetCurrentHealth() <= 0.0f)
	{
		Health->ResetHealth();
	}
	SetActorLocationAndRotation(Subsystem->GetSavedLocation(), Subsystem->GetSavedRotation(), false, nullptr, ETeleportType::TeleportPhysics);
	RespawnLocation = Subsystem->GetSavedLocation();
	GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	UE_LOG(LogTemp, Display, TEXT("[NewClient] LOAD applied hp=%.0f pos=%s defeats=%d deaths=%d"),
		Health->GetCurrentHealth(), *GetActorLocation().ToCompactString(),
		Subsystem->GetDefeatCount(), Subsystem->GetPlayerDeathCount());
}

void ANXJCharacter::LoadSavedState()
{
	UNXJGameSubsystem* Subsystem = UNXJGameSubsystem::Get(this);
	if (Subsystem && Subsystem->LoadSavedGame())
	{
		ApplyLoadedState();
	}
}

void ANXJCharacter::ResetPrototype()
{
	if (UNXJGameSubsystem* Subsystem = UNXJGameSubsystem::Get(this))
	{
		Subsystem->ResetProgress(true);
	}
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(RespawnTimerHandle);
	}
	bDead = false;
	Health->ResetHealth();
	Combat->ResetCooldown();
	RespawnLocation = InitialSpawnLocation;
	SetActorLocationAndRotation(InitialSpawnLocation, FRotator::ZeroRotator, false, nullptr, ETeleportType::TeleportPhysics);
	GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	UE_LOG(LogTemp, Display, TEXT("[NewClient] RESET done pos=%s"), *GetActorLocation().ToCompactString());
}

bool ANXJCharacter::IsAlive() const
{
	return !bDead && Health && Health->IsAlive();
}

void ANXJCharacter::HandleDeath()
{
	if (bDead)
	{
		return;
	}
	bDead = true;
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->DisableMovement();
	UE_LOG(LogTemp, Display, TEXT("[NewClient] PLAYER died pos=%s"), *GetActorLocation().ToCompactString());

	if (UNXJGameSubsystem* Subsystem = UNXJGameSubsystem::Get(this))
	{
		Subsystem->NotifyPlayerDied();
	}
	GetWorldTimerManager().SetTimer(RespawnTimerHandle, this, &ANXJCharacter::RespawnPlayer, 1.5f, false);
}

void ANXJCharacter::RespawnPlayer()
{
	bDead = false;
	Health->ResetHealth();
	Combat->ResetCooldown();
	SetActorLocationAndRotation(RespawnLocation, FRotator::ZeroRotator, false, nullptr, ETeleportType::TeleportPhysics);
	GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	UE_LOG(LogTemp, Display, TEXT("[NewClient] PLAYER respawn hp=%.0f pos=%s"),
		Health->GetCurrentHealth(), *GetActorLocation().ToCompactString());
	SaveCurrentState();
}
