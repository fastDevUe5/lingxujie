#include "LXJCharMakePawn.h"

#include "Camera/CameraComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "Components/SkeletalMeshComponent.h"
#include "Animation/SkeletalMeshActor.h"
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
		else if (const ASkeletalMeshActor* AsMeshActor = Cast<ASkeletalMeshActor>(PreviewTarget))
		{
			if (const USkeletalMeshComponent* MeshComponent = AsMeshActor->GetSkeletalMeshComponent())
			{
				Target = MeshComponent->Bounds.Origin;
			}
		}
		// Keep the authored roll for a map-placed SkeletalMeshActor: the model is Y-up and the actor carries
		// roll 90 to stand it up. Replacing the whole rotation with yaw 0 lays the character on its side
		// (measured 2026-11-30); only the yaw is ours to drive.
		FRotator Desired(0.f, CharacterYaw, 0.f);
		if (const ASkeletalMeshActor* AsMeshActor = Cast<ASkeletalMeshActor>(PreviewTarget))
		{
			Desired.Roll = AsMeshActor->GetActorRotation().Roll;
		}
		PreviewTarget->SetActorRotation(Desired);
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
		// The creation panel is pinned to the right edge of the screen, so the character is composed
		// slightly left of centre. Screen-right for a camera looking along yaw is (-sin yaw, cos yaw, 0).
		const float CharacterScreenOffset = 30.f;
		const FVector ScreenRight(-FMath::Sin(FMath::DegreesToRadians(OrbitYaw)),
		                          FMath::Cos(FMath::DegreesToRadians(OrbitYaw)), 0.f);
		const FVector LookAt = Target + ScreenRight * CharacterScreenOffset;

		const FRotator Orbit(OrbitPitch, OrbitYaw, 0.f);
		const FVector Offset = Orbit.Vector() * Distance;      // where the camera sits relative to the target
		Camera->SetWorldLocation(LookAt - Offset);
		Camera->SetWorldRotation((LookAt - Camera->GetComponentLocation()).Rotation());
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
	else
	{
		// Mesh bounds are only valid after the mesh has ticked, and the character turns with input, so the
		// framing is refreshed every tick instead of once.
		ApplyCamera();
	}
}

void ALXJCharMakePawn::AddOrbitInput(const FVector2D& Delta)
{
	if (FMath::IsNearlyZero(Delta.X) && FMath::IsNearlyZero(Delta.Y))
	{
		return;
	}

	// Fixed camera (owner, 2026-12-01): the shot does not move. The only thing the player controls is the
	// character's yaw, which is the mainstream creation-screen behaviour - a free orbit exposes unfinished
	// backs, hems and soles, and makes every framing comparison invalid. Vertical drag is deliberately
	// ignored; the client's own CCharMakeCamera had a limited pitch (-0.80..0 rad), which we can re-enable
	// here if the fixed shot ever needs it.
	if (FMath::IsNearlyZero(Delta.X))
	{
		static bool bLoggedPitch = false;
		if (!bLoggedPitch)
		{
			bLoggedPitch = true;
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] INPUT: fixed camera, vertical drag ignored"));
		}
		return;
	}

	CharacterYaw -= Delta.X * RotateSpeedYaw * 3.f;
	CharacterYaw = FMath::Fmod(CharacterYaw + 360.f, 360.f);
	ApplyCamera();
}

void ALXJCharMakePawn::AddZoom(float Amount)
{
	if (FMath::IsNearlyZero(Amount))
	{
		return;
	}
	// Fixed camera: distance is authored, not driven. The client had seven discrete zoom steps (-2..4);
	// that can come back when the framing is signed off, rather than while the character is still changing.
	static bool bLoggedZoom = false;
	if (!bLoggedZoom)
	{
		bLoggedZoom = true;
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] INPUT: fixed camera, zoom ignored (%.0f cm)"), Distance);
	}
}
