#include "LXJCharMakePawn.h"

#include "Camera/CameraComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "Components/SkeletalMeshComponent.h"
#include "Animation/SkeletalMeshActor.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "SceneView.h"

namespace
{
	// The preview is a per-sex assembly: a visible base body carries CreationPreview (the camera target),
	// hair and face followers carry the same sex tag, and only the selected sex's parts are visible. The
	// map's own pre-placed actor also carries CreationPreview until the game mode hides it and removes the
	// tag, so a plain lookup can return an invisible actor (measured 2026-12-08: the camera framed the
	// hidden level actor, not the character on screen). Always pick a visible one.
	AActor* FindVisibleCreationPreview(UWorld* World, FName Tag)
	{
		if (!World)
		{
			return nullptr;
		}
		TArray<AActor*> Found;
		UGameplayStatics::GetAllActorsWithTag(World, Tag, Found);
		AActor* Fallback = nullptr;
		for (AActor* Candidate : Found)
		{
			if (!Candidate || Candidate->IsHidden())
			{
				continue;
			}
			for (const FName& CandidateTag : Candidate->Tags)
			{
				if (CandidateTag.ToString().StartsWith(TEXT("CreationPreviewHair")))
				{
					return Candidate;
				}
			}
			if (!Fallback)
			{
				Fallback = Candidate;
			}
		}
		return Fallback;
	}

	// LXJ-513: the preview base actor now carries every static weapon row as a component
	// (CreationWeapon, CreationWeaponDo/Chang/Gung/AmkiR/AmkiL). Frame the body, not those attachments:
	// the spear, the bow and the stray 15210 fragment would dominate AActor::GetActorBounds and break
	// the framing distance. Use the base's skeletal mesh bounds only.
	void PreviewBodyBounds(AActor* Actor, FVector& OutOrigin, FVector& OutExtent)
	{
		if (const ASkeletalMeshActor* Skel = Cast<ASkeletalMeshActor>(Actor))
		{
			if (const USkeletalMeshComponent* Component = Skel->GetSkeletalMeshComponent())
			{
				const FBoxSphereBounds Bounds = Component->CalcBounds(Component->GetComponentTransform());
				OutOrigin = Bounds.Origin;
				OutExtent = Bounds.BoxExtent;
				return;
			}
		}
		if (Actor)
		{
			Actor->GetActorBounds(false, OutOrigin, OutExtent);
			return;
		}
		OutOrigin = FVector::ZeroVector;
		OutExtent = FVector::ZeroVector;
	}

	// AActor::GetActorLabel is editor-only (Engine/Classes/GameFramework/Actor.h, inside WITH_EDITOR), so a
	// Shipping build has no such member - the 2026-12-12 package run failed on exactly that. Log the label in
	// the editor and the object name elsewhere; both identify the actor for a human reading the log.
	FString ActorLabelForLog(const AActor* Actor)
	{
#if WITH_EDITOR
		return Actor ? Actor->GetActorLabel() : FString(TEXT("none"));
#else
		return Actor ? Actor->GetName() : FString(TEXT("none"));
#endif
	}
}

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

	if (!PreviewTarget.IsValid() || PreviewTarget->IsHidden())
	{
		PreviewTarget = FindVisibleCreationPreview(GetWorld(), PreviewTargetTag);
	}

	ApplyCamera();
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: pawn ready, target %s (tag %s)"),
		*ActorLabelForLog(PreviewTarget.Get()), *PreviewTargetTag.ToString());
}

void ALXJCharMakePawn::ApplyCamera()
{
	// One place decides the geometry: the world-space target (the middle of the character's mesh) and the orbit
	// angles. Setting the camera's world transform directly avoids the spring arm's relative-transform
	// conventions, which is where the earlier framing attempts kept going wrong.
	FVector Target = GetActorLocation() + FVector(0.f, 0.f, TargetHeight);
	float FramingDistance = Distance;
	if (PreviewTarget.IsValid())
	{
		// Frame the body, not its bounding-box centre (owner, 2026-12-08): the imported meshes put the
		// origin near the pelvis, so aiming at Bounds.Origin cut the head off. Use the feet and the top of
		// the bounds, aim a little above mid-height, and pick the distance from the camera's real vertical
		// FOV so the body occupies ~60% of the viewport height whatever its animated pose.
		FVector Origin, Extent;
		PreviewBodyBounds(PreviewTarget.Get(), Origin, Extent);
		const float BodyHeight = FMath::Max(Extent.Z * 2.f, 50.f);
		const float FeetZ = Origin.Z - Extent.Z;
		// LXJ-592: aim above mid-height so the camera eye rises to about 147 cm and the preview sits
		// lower in the frame; this leaves headroom for the hanging lanterns and clears the near
		// boundary fence that otherwise crosses the character's legs. (Original 07's bottom-right
		// orange rail is a 2D foreground overlay, not this 3D fence; still a separate gap.)
		Target = FVector(Origin.X, Origin.Y, FeetZ + BodyHeight * 0.65f);

		if (Camera)
		{
			// Use the projection the renderer will actually use instead of deriving it from the window size:
			// PIE can constrain the game viewport to 16:9 inside a differently shaped editor viewport, and
			// that constraint is applied in FMinimalViewInfo::CalculateProjectionMatrixGivenView
			// (Engine/Source/Runtime/Engine/Private/Camera/CameraStackTypes.cpp:376), which is what
			// ULocalPlayer::GetProjectionData calls. For a perspective matrix M[1][1] is
			// 1 / tan(HalfFOVY) (PerspectiveMatrix.h:124), so the vertical half-angle comes straight out.
			float HalfFovVertical = FMath::DegreesToRadians(Camera->FieldOfView * 0.5f);
			if (const APlayerController* PC = Cast<APlayerController>(GetController()))
			{
				const ULocalPlayer* LocalPlayer = PC->GetLocalPlayer();
				if (LocalPlayer && LocalPlayer->ViewportClient)
				{
					FSceneViewProjectionData ProjectionData;
					if (LocalPlayer->GetProjectionData(LocalPlayer->ViewportClient->Viewport, ProjectionData))
					{
						const float Cotangent = FMath::Abs(ProjectionData.ProjectionMatrix.M[1][1]);
						if (Cotangent > KINDA_SMALL_NUMBER)
						{
							HalfFovVertical = FMath::Atan(1.f / Cotangent);
						}
					}
				}
			}
			constexpr float ScreenHeightFraction = 0.60f;
			FramingDistance = (BodyHeight * 0.5f) / FMath::Tan(ScreenHeightFraction * HalfFovVertical);
			FramingDistance = FMath::Clamp(FramingDistance, MinDistance, MaxDistance);
		}

		// Keep the authored roll for a map-placed SkeletalMeshActor: the model is Y-up and the actor carries
		// roll 90 to stand it up. Replacing the whole rotation with yaw 0 lays the character on its side
		// (measured 2026-11-30); only the yaw is ours to drive.
		FRotator Desired(0.f, CharacterYaw, 0.f);
		if (const ASkeletalMeshActor* AsMeshActor = Cast<ASkeletalMeshActor>(PreviewTarget))
		{
			Desired.Roll = AsMeshActor->GetActorRotation().Roll;
		}
		// LXJ-493: the preview is one actor per part. Rotating only the base left its 8 hair and 8 face
		// actors at yaw 0 (measured: base yaw 45, hair yaw 0). Rotate every actor carrying the base's sex
		// tag so the whole 17-part assembly turns together. Do not attach the followers to the base
		// instead: ASkeletalMeshActor's root is its SkeletalMeshComponent (engine SkeletalMeshActor.cpp:23),
		// and the base scales that component for height/build, so attachment would scale the followers twice.
		FName PreviewSexTag = NAME_None;
		for (const FName& Tag : PreviewTarget->Tags)
		{
			if (Tag.ToString().StartsWith(TEXT("CreationPreviewSex")))
			{
				PreviewSexTag = Tag;
				break;
			}
		}
		if (!PreviewSexTag.IsNone())
		{
			for (TActorIterator<ASkeletalMeshActor> It(GetWorld()); It; ++It)
			{
				if (It->ActorHasTag(PreviewSexTag))
				{
					It->SetActorRotation(Desired);
				}
			}
		}
		else
		{
			PreviewTarget->SetActorRotation(Desired);
		}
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
		// Screen-right for a camera looking along yaw is (-sin yaw, cos yaw, 0). LXJ-591 measured that
		// the original reference centres the character with the pillar left of centre; the old 30 cm
		// offset pushed both too far left, so the offset is 0.
		const float CharacterScreenOffset = 0.f;
		const FVector ScreenRight(-FMath::Sin(FMath::DegreesToRadians(OrbitYaw)),
		                          FMath::Cos(FMath::DegreesToRadians(OrbitYaw)), 0.f);
		const FVector LookAt = Target + ScreenRight * CharacterScreenOffset;

		const FRotator Orbit(OrbitPitch, OrbitYaw, 0.f);
		const FVector Offset = Orbit.Vector() * FramingDistance;  // where the camera sits relative to the target
		Camera->SetWorldLocation(LookAt - Offset);
		Camera->SetWorldRotation((LookAt - Camera->GetComponentLocation()).Rotation());
	}
}

void ALXJCharMakePawn::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	// The scene spawns the character it is making in the GameMode's StartPlay, which runs *after* this pawn's
	// BeginPlay, so the tag lookup there finds nothing. The browsed hairstyle is a visibility switch on the
	// eight previews, so the target is re-checked every tick: whatever is visible now is the character the
	// panel says is selected.
	AActor* Visible = FindVisibleCreationPreview(GetWorld(), PreviewTargetTag);
	if (Visible && Visible != PreviewTarget.Get())
	{
		PreviewTarget = Visible;
		FVector Origin, Extent;
		PreviewBodyBounds(Visible, Origin, Extent);
		UE_LOG(LogTemp, Log,
			TEXT("[LingXuJie] CHARMAKE: camera target %s (feet %.0f, head %.0f, height %.0f)"),
			*ActorLabelForLog(Visible), Origin.Z - Extent.Z, Origin.Z + Extent.Z, Extent.Z * 2.f);
	}

	if (PreviewTarget.IsValid())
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

void ALXJCharMakePawn::SetCharacterYaw(float InYaw)
{
	CharacterYaw = FMath::Fmod(InYaw + 360.f, 360.f);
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
