#include "LXJFrontEndModes.h"

#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Animation/SkeletalMeshActor.h"
#include "LXJCharMakeHUD.h"
#include "LXJCharMakePawn.h"
#include "LXJFlowSubsystem.h"
#include "LXJLoginHUD.h"

namespace
{
	// Edge detection for the select scene's Enter. File-statics rather than members: adding a member to a
	// UCLASS is a class-layout change, which needs a full rebuild instead of Live Coding.
	bool GSelectEnterHeld = false;

	// Tags the creation scene uses so the HUD can find the parts it swaps without holding pointers.
	const TCHAR* PREVIEW_TAG = TEXT("CreationPreview");
	const TCHAR* PREVIEW_HAIR_TAG = TEXT("CreationPreviewHair");
	const TCHAR* PREVIEW_FACE_TAG = TEXT("CreationPreviewFace");

	/** Bone the client hangs hair and face on (the .mod rig calls it "Bip01-Head" after the glTF import). */
	const TCHAR* HEAD_BONE = TEXT("Bip01-Head");

	/** Asset paths as Tools/build_creation_parts.py laid them out. */
	FString PartPath(const TCHAR* Folder, const TCHAR* Asset)
	{
		return FString::Printf(TEXT("/Game/Moxiang/Skeletal/Creation/%s/%s/SkeletalMeshes/%s.%s"),
			Folder, Folder, Asset, Asset);
	}

	const TCHAR* BASE_BODY_PATH =
		TEXT("/Game/Moxiang/Skeletal/Creation/creation_base/creation_base/SkeletalMeshes/"
		     "SK_CreationBase.SK_CreationBase");
	const TCHAR* HAIR01_PATH =
		TEXT("/Game/Moxiang/Skeletal/Creation/m_hair01/m_hair01/SkeletalMeshes/"
		     "SK_CreationMHair01.SK_CreationMHair01");
	const TCHAR* FACE01_PATH =
		TEXT("/Game/Moxiang/Skeletal/Creation/m_face01/m_face01/SkeletalMeshes/"
		     "SK_CreationMFace01.SK_CreationMFace01");

	// The .mod model is Y-up and scaled to 161 cm, same conventions as the player character.
	constexpr float MODEL_ROLL = 90.f;
	constexpr float MODEL_SCALE = 1.743f;

	ASkeletalMeshActor* SpawnPart(UWorld* World, USkeletalMesh* Mesh, const TCHAR* Tag, const FVector& At)
	{
		if (!Mesh)
		{
			return nullptr;
		}
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		ASkeletalMeshActor* Actor = World->SpawnActor<ASkeletalMeshActor>(
			ASkeletalMeshActor::StaticClass(), At, FRotator(0.f, 0.f, MODEL_ROLL), Params);
		if (!Actor)
		{
			return nullptr;
		}
		USkeletalMeshComponent* Component = Actor->GetSkeletalMeshComponent();
		if (Component)
		{
			Component->SetSkeletalMeshAsset(Mesh);
			Component->SetRelativeScale3D(FVector(MODEL_SCALE));
		}
		Actor->Tags.Add(FName(Tag));
		return Actor;
	}
}

// A scene with no player pawn. bStartPlayersAsSpectators is protected, so each derived constructor sets
// its own - a free helper cannot reach it.
ALXJLoginGameMode::ALXJLoginGameMode()
{
	DefaultPawnClass = nullptr;
	bStartPlayersAsSpectators = true;
	HUDClass = ALXJLoginHUD::StaticClass();
}

ALXJCharMakeGameMode::ALXJCharMakeGameMode()
{
	DefaultPawnClass = ALXJCharMakePawn::StaticClass();
	HUDClass = ALXJCharMakeHUD::StaticClass();
}

void ALXJCharMakeGameMode::StartPlay()
{
	Super::StartPlay();
	// The client creates the character here (CCharMake::Init -> CHARMAKEMGR->CreateNewCharacter), so the map
	// ships empty and the scene spawns what it is making. Nothing is pre-placed in the level.
	SpawnPreviewCharacter();
}

void ALXJCharMakeGameMode::SpawnPreviewCharacter()
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	const FVector At(0.f, 0.f, 0.f);
	USkeletalMesh* BaseMesh = LoadObject<USkeletalMesh>(nullptr, BASE_BODY_PATH);
	USkeletalMesh* HairMesh = LoadObject<USkeletalMesh>(nullptr, HAIR01_PATH);
	USkeletalMesh* FaceMesh = LoadObject<USkeletalMesh>(nullptr, FACE01_PATH);

	ASkeletalMeshActor* Base = SpawnPart(World, BaseMesh, PREVIEW_TAG, At);
	ASkeletalMeshActor* Hair = SpawnPart(World, HairMesh, PREVIEW_HAIR_TAG, At);
	ASkeletalMeshActor* Face = SpawnPart(World, FaceMesh, PREVIEW_FACE_TAG, At);
	if (!Base)
	{
		UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] CHARMAKE: could not spawn the base body (%s)"), BASE_BODY_PATH);
		return;
	}

	// Hair and face are authored around the head bone (the .mod files carry no skeleton of their own), so they
	// hang on Bip01-Head with an identity relative transform and ride the body's animation.
	USkeletalMeshComponent* BaseComponent = Base->GetSkeletalMeshComponent();
	for (ASkeletalMeshActor* Part : { Hair, Face })
	{
		if (!Part || !BaseComponent)
		{
			continue;
		}
		USkeletalMeshComponent* Component = Part->GetSkeletalMeshComponent();
		Component->AttachToComponent(BaseComponent,
			FAttachmentTransformRules::KeepRelativeTransform, FName(HEAD_BONE));
		Component->SetRelativeTransform(FTransform::Identity);
	}

	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: spawned the character being made (base %s, hair %s, face %s)"),
		BaseMesh ? TEXT("ok") : TEXT("MISSING"), Hair ? TEXT("ok") : TEXT("MISSING"),
		Face ? TEXT("ok") : TEXT("MISSING"));
}

ALXJSelectGameMode::ALXJSelectGameMode()
{
	DefaultPawnClass = nullptr;
	bStartPlayersAsSpectators = true;
	PrimaryActorTick.bCanEverTick = true;
}

void ALXJSelectGameMode::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	UWorld* World = GetWorld();
	APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
	if (!PC)
	{
		return;
	}

	const bool bDown = PC->IsInputKeyDown(EKeys::Enter);
	if (bDown && !GSelectEnterHeld)
	{
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: enter -> world"));
		if (ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(World))
		{
			Flow->EnterWorld();
		}
	}
	GSelectEnterHeld = bDown;
}
