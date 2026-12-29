#include "NXJGameMode.h"
#include "NXJCharacter.h"
#include "NXJPlayerController.h"
#include "NXJTarget.h"
#include "NXJHealthComponent.h"
#include "NXJCombatComponent.h"
#include "NXJGameSubsystem.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/StaticMesh.h"
#include "Engine/DirectionalLight.h"
#include "Engine/PointLight.h"
#include "Engine/SkyLight.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerStart.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Controller.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "TimerManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/App.h"

ANXJGameMode::ANXJGameMode()
{
	DefaultPawnClass = ANXJCharacter::StaticClass();
	PlayerControllerClass = ANXJPlayerController::StaticClass();
}

void ANXJGameMode::InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage)
{
	Super::InitGame(MapName, Options, ErrorMessage);
	BuildArena();
}

void ANXJGameMode::StartPlay()
{
	Super::StartPlay();

	if (FParse::Param(FCommandLine::Get(), TEXT("NXJSelfTest")))
	{
		FTimerHandle StartTimer;
		GetWorldTimerManager().SetTimer(StartTimer, this, &ANXJGameMode::SelfTestBegin, 2.0f, false);
	}
}

AStaticMeshActor* ANXJGameMode::SpawnMesh(UStaticMesh* Mesh, const FVector& Location, const FRotator& Rotation, const FVector& Scale, bool bCollide)
{
	if (!Mesh)
	{
		return nullptr;
	}
	AStaticMeshActor* Actor = GetWorld()->SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(), Location, Rotation);
	if (!Actor)
	{
		return nullptr;
	}
	UStaticMeshComponent* MeshComp = Actor->GetStaticMeshComponent();
	MeshComp->SetMobility(EComponentMobility::Movable);
	MeshComp->SetStaticMesh(Mesh);
	MeshComp->SetWorldScale3D(Scale);
	MeshComp->SetCollisionProfileName(bCollide ? TEXT("BlockAll") : TEXT("NoCollision"));
	MeshComp->SetGenerateOverlapEvents(false);
	return Actor;
}

void ANXJGameMode::BuildArena()
{
	UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	UStaticMesh* Cylinder = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	UStaticMesh* Sphere = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (!Cube || !Cylinder || !Sphere)
	{
		UE_LOG(LogTemp, Error, TEXT("[NewClient] ARENA engine basic shapes missing cube=%d cylinder=%d sphere=%d"), Cube != nullptr, Cylinder != nullptr, Sphere != nullptr);
		return;
	}

	// Hidden collision floor: top surface at Z=0.
	AStaticMeshActor* CollisionFloor = SpawnMesh(Cube, FVector(0.0f, 0.0f, -10.0f), FRotator::ZeroRotator, FVector(20.0f, 20.0f, 0.2f), true);
	if (CollisionFloor)
	{
		CollisionFloor->SetActorHiddenInGame(true);
	}

	// Visible placeholder floor (imported asset when present, basic cube otherwise).
	UStaticMesh* FloorMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/NewClient/Environment/SM_NXJ_ArenaFloor.SM_NXJ_ArenaFloor"));
	if (FloorMesh)
	{
		SpawnMesh(FloorMesh, FVector::ZeroVector, FRotator::ZeroRotator, FVector::OneVector, false);
	}
	else
	{
		SpawnMesh(Cube, FVector(0.0f, 0.0f, -10.0f), FRotator::ZeroRotator, FVector(20.0f, 20.0f, 0.2f), false);
	}

	UStaticMesh* PillarMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/NewClient/Environment/SM_NXJ_Pillar.SM_NXJ_Pillar"));
	const FVector PillarLocations[] = { FVector(-450.0f, -450.0f, 0.0f), FVector(-450.0f, 450.0f, 0.0f), FVector(800.0f, -450.0f, 0.0f), FVector(800.0f, 450.0f, 0.0f) };
	for (const FVector& PillarLocation : PillarLocations)
	{
		if (PillarMesh)
		{
			SpawnMesh(PillarMesh, PillarLocation, FRotator::ZeroRotator, FVector::OneVector, true);
		}
		else
		{
			SpawnMesh(Cylinder, PillarLocation + FVector(0.0f, 0.0f, 150.0f), FRotator::ZeroRotator, FVector(0.55f, 0.55f, 3.0f), true);
		}
	}

	// Warm directional key light plus a low cool fill and a captured skylight.
	ADirectionalLight* Sun = GetWorld()->SpawnActor<ADirectionalLight>(ADirectionalLight::StaticClass(), FVector(0.0f, 0.0f, 600.0f), FRotator(-35.0f, -40.0f, 0.0f));
	if (Sun)
	{
		UDirectionalLightComponent* SunComp = Cast<UDirectionalLightComponent>(Sun->GetLightComponent());
		if (SunComp)
		{
			SunComp->SetMobility(EComponentMobility::Movable);
			SunComp->SetIntensity(7.0f);
			SunComp->SetLightColor(FLinearColor(1.0f, 0.88f, 0.72f));
		}
	}
	ADirectionalLight* Fill = GetWorld()->SpawnActor<ADirectionalLight>(ADirectionalLight::StaticClass(), FVector(0.0f, 0.0f, 600.0f), FRotator(-25.0f, 140.0f, 0.0f));
	if (Fill)
	{
		UDirectionalLightComponent* FillComp = Cast<UDirectionalLightComponent>(Fill->GetLightComponent());
		if (FillComp)
		{
			FillComp->SetMobility(EComponentMobility::Movable);
			FillComp->SetIntensity(1.6f);
			FillComp->SetLightColor(FLinearColor(0.55f, 0.72f, 1.0f));
		}
	}

	for (const FVector& PillarLocation : PillarLocations)
	{
		APointLight* Lantern = GetWorld()->SpawnActor<APointLight>(APointLight::StaticClass(), PillarLocation + FVector(0.0f, 0.0f, 280.0f), FRotator::ZeroRotator);
		if (Lantern)
		{
			UPointLightComponent* PointComp = Cast<UPointLightComponent>(Lantern->GetLightComponent());
			if (PointComp)
			{
				PointComp->SetMobility(EComponentMobility::Movable);
				PointComp->SetIntensity(1800.0f);
				PointComp->SetAttenuationRadius(1200.0f);
				PointComp->SetLightColor(FLinearColor(1.0f, 0.48f, 0.18f));
			}
		}
	}

	ASkyLight* Sky = GetWorld()->SpawnActor<ASkyLight>(ASkyLight::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator);
	if (Sky)
	{
		USkyLightComponent* SkyComp = Sky->GetLightComponent();
		if (SkyComp)
		{
			SkyComp->SetMobility(EComponentMobility::Movable);
			SkyComp->bRealTimeCapture = true;
			SkyComp->SetIntensity(1.0f);
		}
	}

	bool bHasPlayerStart = false;
	for (TActorIterator<APlayerStart> It(GetWorld()); It; ++It)
	{
		bHasPlayerStart = true;
		break;
	}
	if (!bHasPlayerStart)
	{
		GetWorld()->SpawnActor<APlayerStart>(APlayerStart::StaticClass(), FVector(0.0f, 0.0f, 100.0f), FRotator::ZeroRotator);
	}

	ANXJTarget* Target = GetWorld()->SpawnActor<ANXJTarget>(ANXJTarget::StaticClass(), FVector(320.0f, 0.0f, 0.0f), FRotator(0.0f, 180.0f, 0.0f));
	UE_LOG(LogTemp, Display, TEXT("[NewClient] ARENA built floor=%s pillar=%s target=%s"),
		FloorMesh ? TEXT("imported") : TEXT("fallback"), PillarMesh ? TEXT("imported") : TEXT("fallback"), Target ? TEXT("spawned") : TEXT("missing"));
}

void ANXJGameMode::SelfTestFinish(bool bPass, const FString& Message)
{
	if (bPass)
	{
		UE_LOG(LogTemp, Display, TEXT("[NewClient] SELFTEST PASS %s"), *Message);
	}
	else
	{
		UE_LOG(LogTemp, Error, TEXT("[NewClient] SELFTEST FAIL %s"), *Message);
	}
	FPlatformMisc::RequestExit(false);
}

void ANXJGameMode::SelfTestBegin()
{
	ANXJCharacter* Character = Cast<ANXJCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	ANXJTarget* Target = nullptr;
	for (TActorIterator<ANXJTarget> It(GetWorld()); It; ++It)
	{
		Target = *It;
		break;
	}
	UNXJGameSubsystem* Subsystem = UNXJGameSubsystem::Get(this);
	if (!Character || !Target || !Subsystem)
	{
		SelfTestFinish(false, FString::Printf(TEXT("missing actors character=%d target=%d subsystem=%d"), Character != nullptr, Target != nullptr, Subsystem != nullptr));
		return;
	}
	SelfTestInitialLocation = Character->GetActorLocation();
	SelfTestMoveStart = GetWorld()->GetTimeSeconds();
	SelfTestAttackCount = 0;
	UE_LOG(LogTemp, Display, TEXT("[NewClient] SELFTEST begin hp=%.0f pos=%s targetHp=%.0f defeats=%d deaths=%d"),
		Character->GetHealth()->GetCurrentHealth(), *Character->GetActorLocation().ToCompactString(),
		Target->GetHealth()->GetCurrentHealth(), Subsystem->GetDefeatCount(), Subsystem->GetPlayerDeathCount());
	GetWorldTimerManager().SetTimerForNextTick(this, &ANXJGameMode::SelfTestMoveTick);
}

void ANXJGameMode::SelfTestMoveTick()
{
	ANXJCharacter* Character = Cast<ANXJCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!Character)
	{
		GetWorldTimerManager().ClearTimer(SelfTestMoveTimer);
		SelfTestFinish(false, TEXT("player lost during move"));
		return;
	}
	const double Elapsed = GetWorld()->GetTimeSeconds() - SelfTestMoveStart;
	const float MovedDistance = FVector::Dist2D(SelfTestInitialLocation, Character->GetActorLocation());
	// Hold the movement input every frame, exactly like Enhanced Input's Triggered event. Injecting
	// once per 0.05 s timer leaves ~99 blank frames at high frame rates and barely moves the pawn.
	if (Elapsed < 8.0 && MovedDistance < 140.0f)
	{
		Character->MoveInput(FVector2D(0.0f, 1.0f));
		GetWorldTimerManager().SetTimerForNextTick(this, &ANXJGameMode::SelfTestMoveTick);
		return;
	}
	GetWorldTimerManager().ClearTimer(SelfTestMoveTimer);
	UE_LOG(LogTemp, Display, TEXT("[NewClient] SELFTEST move dist=%.1f elapsed=%.2f pos=%s"), MovedDistance, Elapsed, *Character->GetActorLocation().ToCompactString());
	if (MovedDistance < 50.0f)
	{
		SelfTestFinish(false, TEXT("player did not move"));
		return;
	}

	// A headless frame hitch can overshoot the target during the movement probe. Put the player
	// on a known attack lane so the following stage exercises combat, not frame timing.
	ANXJTarget* Target = nullptr;
	for (TActorIterator<ANXJTarget> It(GetWorld()); It; ++It)
	{
		Target = *It;
		break;
	}
	if (!Target)
	{
		SelfTestFinish(false, TEXT("target lost after move"));
		return;
	}
	const FVector AttackLane = Target->GetActorLocation() + FVector(-150.0f, 0.0f, SelfTestInitialLocation.Z);
	Character->SetActorLocationAndRotation(AttackLane, FRotator::ZeroRotator, false, nullptr, ETeleportType::TeleportPhysics);
	GetWorldTimerManager().SetTimer(SelfTestAttackTimer, this, &ANXJGameMode::SelfTestAttack, 0.4f, false);
}

void ANXJGameMode::SelfTestAttack()
{
	ANXJCharacter* Character = Cast<ANXJCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!Character)
	{
		SelfTestFinish(false, TEXT("player lost during attack"));
		return;
	}
	Character->PerformAttack();
	++SelfTestAttackCount;
	UE_LOG(LogTemp, Display, TEXT("[NewClient] SELFTEST attack n=%d pos=%s"), SelfTestAttackCount, *Character->GetActorLocation().ToCompactString());
	if (SelfTestAttackCount < 6)
	{
		// 0.8 s leaves margin over the 0.7 s weapon interval despite timer granularity.
		GetWorldTimerManager().SetTimer(SelfTestAttackTimer, this, &ANXJGameMode::SelfTestAttack, 0.8f, false);
	}
	else
	{
		GetWorldTimerManager().SetTimer(SelfTestVerifyTimer, this, &ANXJGameMode::SelfTestVerify, 0.6f, false);
	}
}

void ANXJGameMode::SelfTestVerify()
{
	ANXJCharacter* Character = Cast<ANXJCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	UNXJGameSubsystem* Subsystem = UNXJGameSubsystem::Get(this);
	if (!Character || !Subsystem)
	{
		SelfTestFinish(false, TEXT("missing context during verify"));
		return;
	}
	UE_LOG(LogTemp, Display, TEXT("[NewClient] SELFTEST combat defeats=%d deaths=%d hp=%.0f pos=%s"),
		Subsystem->GetDefeatCount(), Subsystem->GetPlayerDeathCount(), Character->GetHealth()->GetCurrentHealth(), *Character->GetActorLocation().ToCompactString());
	if (Subsystem->GetDefeatCount() != 1 || Subsystem->GetPlayerDeathCount() != 0)
	{
		SelfTestFinish(false, FString::Printf(TEXT("unexpected counts defeats=%d deaths=%d"), Subsystem->GetDefeatCount(), Subsystem->GetPlayerDeathCount()));
		return;
	}

	// Explicit save, then prove load restores both HP and position from disk.
	Character->SaveCurrentState();
	if (!Subsystem->HasSavedState())
	{
		SelfTestFinish(false, TEXT("save did not persist"));
		return;
	}
	const float SavedHealth = Subsystem->GetSavedHealth();
	const FVector SavedLocation = Subsystem->GetSavedLocation();
	Character->GetHealth()->SetCurrentHealth(37.0f);
	Character->SetActorLocation(FVector(50.0f, 50.0f, 120.0f), false, nullptr, ETeleportType::TeleportPhysics);
	Character->LoadSavedState();
	const float LoadedHealth = Character->GetHealth()->GetCurrentHealth();
	const float LoadedDistance = FVector::Dist(Character->GetActorLocation(), SavedLocation);
	UE_LOG(LogTemp, Display, TEXT("[NewClient] SELFTEST save-load savedHp=%.0f savedPos=%s loadedHp=%.0f loadedPos=%s dist=%.1f defeats=%d"),
		SavedHealth, *SavedLocation.ToCompactString(), LoadedHealth, *Character->GetActorLocation().ToCompactString(), LoadedDistance, Subsystem->GetDefeatCount());
	if (FMath::Abs(LoadedHealth - SavedHealth) > 0.1f || LoadedDistance > 5.0f || Subsystem->GetDefeatCount() != 1)
	{
		SelfTestFinish(false, TEXT("load mismatch"));
		return;
	}

	GetWorldTimerManager().SetTimer(SelfTestVerifyTimer, this, &ANXJGameMode::SelfTestReset, 0.4f, false);
}

void ANXJGameMode::SelfTestReset()
{
	ANXJCharacter* Character = Cast<ANXJCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	UNXJGameSubsystem* Subsystem = UNXJGameSubsystem::Get(this);
	if (!Character || !Subsystem)
	{
		SelfTestFinish(false, TEXT("missing context during reset"));
		return;
	}
	Character->ResetPrototype();
	const bool bSaveGone = !UGameplayStatics::DoesSaveGameExist(Subsystem->GetSaveSlotName(), 0);
	const float Distance = FVector::Dist2D(Character->GetActorLocation(), SelfTestInitialLocation);
	UE_LOG(LogTemp, Display, TEXT("[NewClient] SELFTEST reset defeats=%d deaths=%d hp=%.0f dist=%.1f saveGone=%d"),
		Subsystem->GetDefeatCount(), Subsystem->GetPlayerDeathCount(), Character->GetHealth()->GetCurrentHealth(), Distance, bSaveGone);
	const bool bPass = Subsystem->GetDefeatCount() == 0 && Subsystem->GetPlayerDeathCount() == 0
		&& FMath::Abs(Character->GetHealth()->GetCurrentHealth() - Character->GetHealth()->GetMaxHealth()) < 0.1f
		&& Distance < 50.0f && bSaveGone && !Subsystem->HasSavedState();
	SelfTestFinish(bPass, FString::Printf(TEXT("counts-and-save-loop defeats=%d deaths=%d"), Subsystem->GetDefeatCount(), Subsystem->GetPlayerDeathCount()));
}
