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
	// The creation scene needs the character it is making, and the default appearance is the client's own:
	// 侠士 / 啡色短发 / 鹰眼 / 轻罗衣 / 土布鞋. That is exactly the merge Tools/build_character.py makes for the
	// player (body01 + hair01 + face01 + garment 23250 + shoes 27250 -> SK_Man), so the preview spawns that
	// mesh. The separate part glTFs are NOT used yet: measured 2026-11-29, each one is authored around its own
	// origin (hair01 centre (0,0,0), face01 (0,-0.9,1.2)), so hanging them on Bip01-Head cannot put them on
	// the head - that is the open alignment problem in NEXT-SESSION 331, and per-variant merged meshes are the
	// way out. Swapping hair/face waits for that; the default look must be right first.
	const TCHAR* PREVIEW_TAG = TEXT("CreationPreview");
	const TCHAR* PREVIEW_MESH_PATH =
		TEXT("/Game/Moxiang/Skeletal/Characters/m_character_stand/SkeletalMeshes/SK_ManImport/"
		     "m_character_stand/SkeletalMeshes/SK_Man.SK_Man");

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

	USkeletalMesh* Mesh = LoadObject<USkeletalMesh>(nullptr, PREVIEW_MESH_PATH);
	if (!Mesh)
	{
		UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] CHARMAKE: preview mesh missing (%s)"), PREVIEW_MESH_PATH);
		return;
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ASkeletalMeshActor* Actor = World->SpawnActor<ASkeletalMeshActor>(
		ASkeletalMeshActor::StaticClass(), FVector::ZeroVector, FRotator(0.f, 0.f, MODEL_ROLL), Params);
	if (!Actor)
	{
		return;
	}

	USkeletalMeshComponent* Component = Actor->GetSkeletalMeshComponent();
	if (Component)
	{
		Component->SetSkeletalMeshAsset(Mesh);
		Component->SetRelativeScale3D(FVector(MODEL_SCALE));
	}
	Actor->Tags.Add(FName(PREVIEW_TAG));

	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: spawned the character being made (%s, default look)"),
		*Mesh->GetName());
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
