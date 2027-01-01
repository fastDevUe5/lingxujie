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
	// LXJ-787: reference 07/08 are 16:10 (1440x900) captures; the shot was re-solved from SIFT
	// matches against the fixed 103.stm geometry (ref07 and ref08 agree within 0.1 cm / 0.03 deg):
	//   eye (3426.65,-1475.14,150.73), yaw -66.117, pitch -5.912, horizontal FOV 44.953 deg.
	// FieldOfView is pinned as a HORIZONTAL FOV (MaintainXFOV) like the login/select cameras
	// (LXJ-771/773/784): with the LocalPlayer default (BaseEngine.ini MaintainYFOV) and the
	// camera's 16:9 AspectRatio, FieldOfView 44.39 became an effective 40.33 deg horizontal FOV
	// at 1440x900 (CameraStackTypes.cpp CalculateProjectionMatrixGivenViewRectangle, 5.8:
	// HalfYFOV = atan(tan(HalfXFOV)/ViewInfo.AspectRatio)), which zoomed the room ~10%.
	Camera->SetFieldOfView(44.953f);
	Camera->bOverrideAspectRatioAxisConstraint = true;
	Camera->SetAspectRatioAxisConstraint(EAspectRatioAxisConstraint::AspectRatio_MaintainXFOV);

	// LXJ-776: identity post-process for the Unlit 103 inn (same six switches the login camera
	// carries in Tools/build_creation_scene.py UNLIT_VIEW_PP_IDENTITY, LXJ-775 D45): the fixed
	// D3D8 client displays the fixed-source tex*vcl bytes directly, with no filmic tone curve,
	// no default +1 stop AutoExposureBias, no bloom and no vignette.  Scene.h documents
	// ToneCurveAmount=0 + ExpandGamut=0 as fully disabling the tone curve.
	FPostProcessSettings& PP = Camera->PostProcessSettings;
	PP.bOverride_ToneCurveAmount = true;   PP.ToneCurveAmount = 0.f;
	PP.bOverride_ExpandGamut = true;       PP.ExpandGamut = 0.f;
	PP.bOverride_BlueCorrection = true;    PP.BlueCorrection = 0.f;
	PP.bOverride_AutoExposureBias = true;  PP.AutoExposureBias = 0.f;
	PP.bOverride_BloomIntensity = true;    PP.BloomIntensity = 0.f;
	PP.bOverride_VignetteIntensity = true; PP.VignetteIntensity = 0.f;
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
		// LXJ-593: reference 07 puts the screen centre at about 0.674 of the body height (roughly
		// z=100 cm for the 148 cm preview), which raises the eye to about 167 cm and lifts the
		// near tables/stools out of the foreground. Original 07's bottom-right orange rail is a
		// 2D foreground overlay, not the 3D boundary fence; still a separate gap.
		Target = FVector(Origin.X, Origin.Y, FeetZ + BodyHeight * 0.674f);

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
		// LXJ-787: reference 07's camera is a fixed shot re-solved from SIFT matches against the
		// fixed 103.stm geometry (Saved/scratch/lxj787/solve_cam.py; ref07 eye (3426.68,-1475.14,
		// 150.78) yaw -66.120 pitch -5.896 hfov 44.947, ref08 (3426.62,-1475.14,150.69) yaw
		// -66.114 pitch -5.928 hfov 44.959; 162/169 inliers at 0.4 px). The LXJ-595 values
		// (3432.67,-1376.95,188.33 / -69.04 / -8.724, FOV 44.39 under MaintainYFOV = 40.33)
		// predicted ref07 at a 17.0 px median vs 2.8 px for the solved values. Used verbatim in
		// both PIE and Shipping, so character height/build changes cannot move the camera.
		Camera->SetWorldLocation(FVector(3426.65f, -1475.14f, 150.73f));
		Camera->SetWorldRotation(FRotator(-5.912f, -66.117f, 0.f));
		Camera->SetFieldOfView(44.953f);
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
