#include "LXJFrontEndModes.h"

#include "Animation/AnimSequence.h"
#include "Blueprint/UserWidget.h"
#include "Components/WidgetComponent.h"
#include "LXJCreationWidget.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/DataTable.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/HUD.h"
#include "Animation/SkeletalMeshActor.h"
#include "LXJCharacter.h"
#include "LXJCharMakeController.h"
#include "LXJCharMakePawn.h"
#include "LXJCharMakeTable.h"
#include "LXJCharacterDef.h"
#include "LXJFlowSubsystem.h"
#include "LXJLoginHUD.h"
#include "TimerManager.h"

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
	// Creation part library (same rig for all three, which leader pose requires).
	const TCHAR* PART_BASE_BODY =
		TEXT("/Game/Moxiang/Skeletal/Creation/creation_base/creation_base/SkeletalMeshes/"
		     "SK_CreationBase.SK_CreationBase");
	const TCHAR* PART_BASE_ANIM =
		TEXT("/Game/Moxiang/Skeletal/Creation/creation_base/creation_base/SkeletalMeshes/"
		     "SK_CreationBase_Anim.SK_CreationBase_Anim");
	const TCHAR* PART_HAIR01 =
		TEXT("/Game/Moxiang/Skeletal/Creation/m_hair01/m_hair01/SkeletalMeshes/"
		     "SK_CreationMHair01.SK_CreationMHair01");
	const TCHAR* PART_FACE01 =
		TEXT("/Game/Moxiang/Skeletal/Creation/m_face01/m_face01/SkeletalMeshes/"
		     "SK_CreationMFace01.SK_CreationMFace01");
	const TCHAR* PREVIEW_TAG = TEXT("CreationPreview");
	const TCHAR* PREVIEW_HAIR_TAG = TEXT("CreationPreviewHair");
	const TCHAR* PREVIEW_FACE_TAG = TEXT("CreationPreviewFace");
	// The player character plays this clip; without it a spawned mesh renders the bind pose, and this
	// skeleton's bind pose is broken (every bone transform reads 0), which explodes the mesh.
	const TCHAR* PREVIEW_CLIP_PATH =
		TEXT("/Game/Moxiang/Skeletal/Characters/m_character_stand/SkeletalMeshes/SK_ManImport/"
		     "m_character_stand/SkeletalMeshes/SK_Manstand_default.SK_Manstand_default");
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
	// Enhanced Input lives on the player controller (UEnhancedInputComponent + mapping context), so this
	// scene gets its own controller rather than the default one (CREATION-PLAN P2).
	PlayerControllerClass = ALXJCharMakeController::StaticClass();
	// The panel is UMG (ULXJCreationWidget on a UWidgetComponent), not a Canvas HUD. Keep the engine's empty
	// AHUD rather than nullptr: a null HUDClass makes the player controller warn
	// "SpawnActor failed because no class was specified" on every PIE start (measured 2026-11-30).
	HUDClass = AHUD::StaticClass();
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

	// Reuse the preview actor that is placed in the map (visible in the editor without PIE). Its mesh and
	// animation were set in the editor, which is the path that renders this rig correctly; a runtime
	// SetSkeletalMeshAsset on a fresh actor stays in the broken bind pose (measured 2026-11-30).
	USkeletalMesh* BaseMesh = LoadObject<USkeletalMesh>(nullptr, PREVIEW_MESH_PATH);
	USkeletalMesh* HairMesh = LoadObject<USkeletalMesh>(nullptr, PART_HAIR01);
	USkeletalMesh* FaceMesh = LoadObject<USkeletalMesh>(nullptr, PART_FACE01);

	ASkeletalMeshActor* Base = nullptr;
	for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
	{
		if (It->ActorHasTag(FName(PREVIEW_TAG)))
		{
			Base = *It;
			if (USkeletalMeshComponent* PreplacedComponent = Base->GetSkeletalMeshComponent())
			{
				if (USkeletalMesh* PreplacedMesh = PreplacedComponent->GetSkeletalMeshAsset())
				{
					BaseMesh = PreplacedMesh;
				}
			}
			break;
		}
	}
	const bool bReused = Base != nullptr;
	if (!BaseMesh)
	{
		UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] CHARMAKE: base body missing (%s)"), PREVIEW_MESH_PATH);
		return;
	}

	const FVector At(0.f, 0.f, 0.f);
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

	auto SpawnPart = [World, &At, &Params](USkeletalMesh* Mesh, const TCHAR* Tag) -> ASkeletalMeshActor*
	{
		if (!Mesh)
		{
			return nullptr;
		}
		ASkeletalMeshActor* Actor = World->SpawnActor<ASkeletalMeshActor>(
			ASkeletalMeshActor::StaticClass(), At, FRotator(0.f, 0.f, MODEL_ROLL), Params);
		if (!Actor)
		{
			return nullptr;
		}
		if (USkeletalMeshComponent* Component = Actor->GetSkeletalMeshComponent())
		{
			Component->SetSkeletalMeshAsset(Mesh);
			Component->SetRelativeScale3D(FVector(MODEL_SCALE));
			Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
		if (Tag)
		{
			Actor->Tags.Add(FName(Tag));
		}
		return Actor;
	};

	if (!Base)
	{
		Base = SpawnPart(BaseMesh, PREVIEW_TAG);
	}
	if (!Base)
	{
		return;
	}
	USkeletalMeshComponent* BaseComponent = Base->GetSkeletalMeshComponent();

	// The player's own idle clip. SetAnimation (not PlayAnimation) is what the player character uses.
	// When the actor came from the map, its animation was already set in the editor; re-applying it at runtime
	// resets the component to the broken bind pose, so leave the serialized state alone.
	if (BaseComponent && !bReused)
	{
		if (UAnimSequence* Clip = LoadObject<UAnimSequence>(nullptr, PREVIEW_CLIP_PATH))
		{
			BaseComponent->SetAnimationMode(EAnimationMode::AnimationSingleNode);
			BaseComponent->SetAnimation(Clip);
			BaseComponent->Play(true);
		}
	}

	int32 followers = 0;
	for (const TTuple<USkeletalMesh*, const TCHAR*>& Part :
		{ TTuple<USkeletalMesh*, const TCHAR*>(HairMesh, PREVIEW_HAIR_TAG),
		  TTuple<USkeletalMesh*, const TCHAR*>(FaceMesh, PREVIEW_FACE_TAG) })
	{
		// The followers are placed in the map next to the body (same CDO/map path that renders correctly);
		// the GameMode only re-establishes the leader link. Creating a follower at runtime would put its mesh
		// through SetSkeletalMeshAsset before the anim system is ready, which is the path that shattered the
		// body earlier (2026-11-30).
		ASkeletalMeshActor* Follower = nullptr;
		for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
		{
			if (It->ActorHasTag(FName(Part.Value)))
			{
				Follower = *It;
				break;
			}
		}
		if (!Follower)
		{
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: pre-placed %s missing in the map"), Part.Value);
			continue;
		}
		if (USkeletalMeshComponent* Component = Follower->GetSkeletalMeshComponent())
		{
			// The whole point: followers reuse the leader's pose, so hair and face sit on the body without
			// any bone-space arithmetic.
			Component->SetLeaderPoseComponent(BaseComponent);
			++followers;
		}
	}

	UE_LOG(LogTemp, Log,
		TEXT("[LingXuJie] CHARMAKE: %s the character being made (%s + %d follower part(s), leader pose)"),
		bReused ? TEXT("reusing the pre-placed") : TEXT("spawned"), *BaseMesh->GetName(), followers);

	SpawnCreationPanel(Base);
}

void ALXJCharMakeGameMode::SpawnCreationPanel(AActor* CharacterActor)
{
	(void)CharacterActor;
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}
	APlayerController* PC = World->GetFirstPlayerController();
	if (!PC)
	{
		return;
	}

	// Fixed screen-space UMG, not a widget in the world: a character-creation dialog is a HUD, it must not
	// tilt with the 3D camera. Only the character is 3D (owner, 2026-11-30).
	ULXJCreationWidget* Widget = CreateWidget<ULXJCreationWidget>(PC, ULXJCreationWidget::StaticClass());
	if (!Widget)
	{
		UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] CHARMAKE: could not create the panel widget"));
		return;
	}

	// The labels come from the official UDataTable asset (built by Tools/build_charmake_table.py).
	Widget->SetOptionTable(LoadObject<UDataTable>(nullptr,
		TEXT("/Game/UI/DT_CharMakeOptions.DT_CharMakeOptions")));

	// Add after the first tick: during StartPlay the game viewport slot is not laid out yet, and the widget
	// lands at a 0x0 slot. The controller is already alive by then, so bind it in the same callback.
	TWeakObjectPtr<ULXJCreationWidget> WeakWidget = Widget;
	TWeakObjectPtr<APlayerController> WeakPC = PC;
	FTimerHandle AddHandle;
	World->GetTimerManager().SetTimer(AddHandle, FTimerDelegate::CreateLambda([WeakWidget, WeakPC]()
	{
		if (!WeakWidget.IsValid() || !WeakPC.IsValid())
		{
			return;
		}
		ULXJCreationWidget* Panel = WeakWidget.Get();
		Panel->TakeWidget();
		// AddToPlayerScreen pins it to the local player's viewport layer, which is the one PIE actually draws.
		Panel->AddToPlayerScreen(10);

		if (ALXJCharMakeController* Controller = Cast<ALXJCharMakeController>(WeakPC.Get()))
		{
			Controller->SetPanelWidget(Panel);
		}
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: screen-space panel added to the viewport"));
	}), 0.3f, false);
}

void ALXJCharMakeGameMode::ApplyAppearance(const FLXJCharacterDef& Definition)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	auto FindTagged = [World](const TCHAR* Tag) -> ASkeletalMeshActor*
	{
		for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
		{
			if (It->ActorHasTag(FName(Tag)))
			{
				return *It;
			}
		}
		return nullptr;
	};

	ASkeletalMeshActor* Body = FindTagged(PREVIEW_TAG);
	USkeletalMeshComponent* Leader = Body ? Body->GetSkeletalMeshComponent() : nullptr;
	UDataTable* OptionTable = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/UI/DT_CharMakeOptions.DT_CharMakeOptions"));

	auto ApplyPart = [&](const TCHAR* ActorTag, const TCHAR* Group, int32 Index)
	{
		ASkeletalMeshActor* PartActor = FindTagged(ActorTag);
		if (!PartActor)
		{
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] P4: %s part actor missing"), Group);
			return;
		}
		USkeletalMeshComponent* PartComponent = PartActor->GetSkeletalMeshComponent();
		if (!PartComponent || !OptionTable)
		{
			return;
		}

		const FName RowName(*FString::Printf(TEXT("%s_%02d"), Group, Index));
		const FCharMakeOptionRow* Row = OptionTable->FindRow<FCharMakeOptionRow>(RowName,
			TEXT("ALXJCharMakeGameMode::ApplyAppearance"));
		if (!Row || Row->AssetPath.IsEmpty())
		{
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] P4: %s row %s has no asset path"), Group, *RowName.ToString());
			return;
		}

		USkeletalMesh* Mesh = LoadObject<USkeletalMesh>(nullptr, *Row->AssetPath);
		if (!Mesh)
		{
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] P4: %s mesh missing (%s)"), Group, *Row->AssetPath);
			return;
		}

		// Official part swap: the follower's mesh changes, the body stays its leader pose source.
		PartComponent->SetSkeletalMeshAsset(Mesh);
		if (Leader)
		{
			PartComponent->SetLeaderPoseComponent(Leader);
		}
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] P4: %s -> %s (%s)"), Group, *Row->Label, *Mesh->GetName());
	};

	ApplyPart(PREVIEW_HAIR_TAG, TEXT("hair"), Definition.Hair);
	ApplyPart(PREVIEW_FACE_TAG, TEXT("face"), Definition.Face);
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
