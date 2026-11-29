#include "LXJCharMakePawn.h"

#include "Camera/CameraComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"

ALXJCharMakePawn::ALXJCharMakePawn()
{
	PrimaryActorTick.bCanEverTick = true;

	OrbitRoot = CreateDefaultSubobject<USceneComponent>(TEXT("OrbitRoot"));
	SetRootComponent(OrbitRoot);

	Boom = CreateDefaultSubobject<USpringArmComponent>(TEXT("Boom"));
	Boom->SetupAttachment(OrbitRoot);
	Boom->bDoCollisionTest = false;      // the room is small; a colliding boom would jitter against walls
	Boom->bUsePawnControlRotation = false;

	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(Boom);
	Camera->SetFieldOfView(50.f);
}

void ALXJCharMakePawn::BeginPlay()
{
	Super::BeginPlay();

	if (!PreviewTarget.IsValid())
	{
		TArray<AActor*> Found;
		UGameplayStatics::GetAllActorsWithTag(GetWorld(), PreviewTargetTag, Found);
		if (Found.Num() > 0)
		{
			PreviewTarget = Found[0];
		}
	}

	ApplyCamera();
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: pawn ready, target %s (tag %s)"),
		PreviewTarget.IsValid() ? *PreviewTarget->GetActorLabel() : TEXT("none"), *PreviewTargetTag.ToString());
}

void ALXJCharMakePawn::ApplyCamera()
{
	// One place decides the geometry: the world-space target (the middle of the character's mesh) and the orbit
	// angles. Setting the camera's world transform directly avoids the spring arm's relative-transform
	// conventions, which is where the earlier framing attempts kept going wrong.
	FVector Target = GetActorLocation() + FVector(0.f, 0.f, TargetHeight);
	if (PreviewTarget.IsValid())
	{
		Target = PreviewTarget->GetActorLocation() + FVector(0.f, 0.f, TargetHeight);
		if (const ACharacter* AsCharacter = Cast<ACharacter>(PreviewTarget))
		{
			if (const USkeletalMeshComponent* MeshComponent = AsCharacter->GetMesh())
			{
				Target = MeshComponent->Bounds.Origin;
			}
		}
		PreviewTarget->SetActorRotation(FRotator(0.f, CharacterYaw, 0.f));
	}

	SetActorLocation(Target);

	if (Boom)
	{
		Boom->TargetArmLength = 0.f;
		Boom->SetRelativeRotation(FRotator::ZeroRotator);
		Boom->SetRelativeLocation(FVector::ZeroVector);
	}
	if (Camera)
	{
		const FRotator Orbit(OrbitPitch, OrbitYaw, 0.f);
		const FVector Offset = Orbit.Vector() * Distance;      // where the camera sits relative to the target
		Camera->SetWorldLocation(Target - Offset);
		Camera->SetWorldRotation((Target - Camera->GetComponentLocation()).Rotation());
	}
}

void ALXJCharMakePawn::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	// The scene spawns the character it is making in the GameMode's StartPlay, which runs *after* this pawn's
	// BeginPlay, so the tag lookup there finds nothing. Keep looking until it appears.
	if (!PreviewTarget.IsValid())
	{
		TArray<AActor*> Found;
		UGameplayStatics::GetAllActorsWithTag(GetWorld(), PreviewTargetTag, Found);
		if (Found.Num() > 0)
		{
			PreviewTarget = Found[0];
			ApplyCamera();
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: camera target acquired (%s)"),
				*PreviewTarget->GetActorLabel());
		}
	}

	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC)
	{
		return;
	}

	const bool bRightDown = PC->IsInputKeyDown(EKeys::RightMouseButton);
	if (bRightDown)
	{
		float DeltaX = 0.f;
		float DeltaY = 0.f;
		PC->GetInputMouseDelta(DeltaX, DeltaY);

		if (!FMath::IsNearlyZero(DeltaX) || !FMath::IsNearlyZero(DeltaY))
		{
			// The client splits the drag: the bigger axis wins, vertical turns the camera and horizontal
			// turns the character (CCharMake::Process). Same rule here, otherwise a diagonal drag does both.
			if (FMath::Abs(DeltaY) >= FMath::Abs(DeltaX))
			{
				OrbitPitch = FMath::Clamp(OrbitPitch - DeltaY * RotateSpeedPitch, -60.f, 45.f);
				UE_LOG(LogTemp, Verbose, TEXT("[LingXuJie] CHARMAKE: camera pitch %.1f"), OrbitPitch);
			}
			else
			{
				CharacterYaw -= DeltaX * RotateSpeedYaw * 30.f / 10.f;
				CharacterYaw = FMath::Fmod(CharacterYaw + 360.f, 360.f);
				UE_LOG(LogTemp, Verbose, TEXT("[LingXuJie] CHARMAKE: character yaw %.1f"), CharacterYaw);
			}
			ApplyCamera();
		}
	}
	bRightButtonWasDown = bRightDown;

	const float Wheel = PC->GetInputAnalogKeyState(EKeys::MouseWheelAxis);
	if (!FMath::IsNearlyZero(Wheel))
	{
		Distance = FMath::Clamp(Distance - Wheel * 60.f, MinDistance, MaxDistance);
		ApplyCamera();
		UE_LOG(LogTemp, Verbose, TEXT("[LingXuJie] CHARMAKE: zoom %.0f cm"), Distance);
	}
}
