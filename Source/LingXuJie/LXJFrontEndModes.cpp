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
#include "LXJCreationPreviewActor.h"
#include "LXJCharMakeTable.h"
#include "LXJCharacterDef.h"
#include "LXJFlowSubsystem.h"
#include "LXJLoginHUD.h"
#include "TimerManager.h"
#include "HAL/IConsoleManager.h"

namespace
{
	// Edge detection for the select scene's Enter. File-statics rather than members: adding a member to a
	// UCLASS is a class-layout change, which needs a full rebuild instead of Live Coding.
	bool GSelectEnterHeld = false;

	// Tag the creation scene uses to find the preview it swaps without holding pointers.
	const TCHAR* PREVIEW_TAG = TEXT("CreationPreview");

	// One merged character per male hairstyle, built by Tools/export_creation_previews.py and
	// Tools/build_creation_previews.py. Choosing by visibility is the official mechanism that does not
	// need a shared USkeleton: every imported part has its own skeleton on this engine build, and
	// SetLeaderPoseComponent requires the same one (NEXT-SESSION 445).
	const TCHAR* PREVIEW_HAIR_MESHES[8] = {
		TEXT("/Game/Characters/CreationPreview/m_hair01/m_hair01/SkeletalMeshes/SK_CreationPreview01.SK_CreationPreview01"),
		TEXT("/Game/Characters/CreationPreview/m_hair02/m_hair02/SkeletalMeshes/SK_CreationPreview02.SK_CreationPreview02"),
		TEXT("/Game/Characters/CreationPreview/m_hair03/m_hair03/SkeletalMeshes/SK_CreationPreview03.SK_CreationPreview03"),
		TEXT("/Game/Characters/CreationPreview/m_hair04/m_hair04/SkeletalMeshes/SK_CreationPreview04.SK_CreationPreview04"),
		TEXT("/Game/Characters/CreationPreview/m_hair05/m_hair05/SkeletalMeshes/SK_CreationPreview05.SK_CreationPreview05"),
		TEXT("/Game/Characters/CreationPreview/m_hair06/m_hair06/SkeletalMeshes/SK_CreationPreview06.SK_CreationPreview06"),
		TEXT("/Game/Characters/CreationPreview/m_hair07/m_hair07/SkeletalMeshes/SK_CreationPreview07.SK_CreationPreview07"),
		TEXT("/Game/Characters/CreationPreview/m_hair08/m_hair08/SkeletalMeshes/SK_CreationPreview08.SK_CreationPreview08"),
	};
	const TCHAR* PREVIEW_HAIR_CLIPS[8] = {
		TEXT("/Game/Characters/CreationPreview/m_hair01/m_hair01/SkeletalMeshes/SK_CreationPreview01_Anim.SK_CreationPreview01_Anim"),
		TEXT("/Game/Characters/CreationPreview/m_hair02/m_hair02/SkeletalMeshes/SK_CreationPreview02_Anim.SK_CreationPreview02_Anim"),
		TEXT("/Game/Characters/CreationPreview/m_hair03/m_hair03/SkeletalMeshes/SK_CreationPreview03_Anim.SK_CreationPreview03_Anim"),
		TEXT("/Game/Characters/CreationPreview/m_hair04/m_hair04/SkeletalMeshes/SK_CreationPreview04_Anim.SK_CreationPreview04_Anim"),
		TEXT("/Game/Characters/CreationPreview/m_hair05/m_hair05/SkeletalMeshes/SK_CreationPreview05_Anim.SK_CreationPreview05_Anim"),
		TEXT("/Game/Characters/CreationPreview/m_hair06/m_hair06/SkeletalMeshes/SK_CreationPreview06_Anim.SK_CreationPreview06_Anim"),
		TEXT("/Game/Characters/CreationPreview/m_hair07/m_hair07/SkeletalMeshes/SK_CreationPreview07_Anim.SK_CreationPreview07_Anim"),
		TEXT("/Game/Characters/CreationPreview/m_hair08/m_hair08/SkeletalMeshes/SK_CreationPreview08_Anim.SK_CreationPreview08_Anim"),
	};
	constexpr int32 HAIR_STYLE_COUNT = 8;
	// Tag prefix + the panel's zero-based hairstyle index, e.g. "CreationPreviewHair03".
	const TCHAR* PREVIEW_HAIR_INDEX_TAG = TEXT("CreationPreviewHair");

	// The .mod model is Y-up and scaled to 161 cm, same conventions as the player character.
	constexpr float MODEL_ROLL = 90.f;
	constexpr float MODEL_SCALE = 1.743f;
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

	// Fixed shot (owner, 2026-12-01). The camera does not orbit; only the character turns. Distance and the
	// look-at height are authored here rather than in the pawn defaults so the composition of the scene can
	// be tuned in one place without touching the class layout.
	if (APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr)
	{
		if (ALXJCharMakePawn* Pawn = Cast<ALXJCharMakePawn>(PC->GetPawn()))
		{
			Pawn->OrbitYaw = 90.f;
			Pawn->OrbitPitch = -6.f;
			Pawn->Distance = 260.f;
			Pawn->TargetHeight = 88.f;
			UE_LOG(LogTemp, Log,
				TEXT("[LingXuJie] CHARMAKE: fixed shot yaw %.0f pitch %.0f distance %.0f target-z %.0f"),
				Pawn->OrbitYaw, Pawn->OrbitPitch, Pawn->Distance, Pawn->TargetHeight);
		}
	}

	// The client creates the character here (CCharMake::Init -> CHARMAKEMGR->CreateNewCharacter), so the map
	// ships with the preview actor placed and the scene reuses it.
	SpawnPreviewCharacter();
}

void ALXJCharMakeGameMode::SpawnPreviewCharacter()
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	// The map ships with one preview actor; the eight per-hairstyle characters replace it, so it is
	// hidden rather than destroyed (the level owns it and may want it back in the editor). The spawn
	// transform comes from that actor, which is where the level author put the character.
	FVector SpawnLocation(0.f, 0.f, 0.f);
	FRotator SpawnRotation(0.f, 0.f, MODEL_ROLL);
	for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
	{
		if (It->ActorHasTag(FName(PREVIEW_TAG)))
		{
			SpawnLocation = It->GetActorLocation();
			SpawnRotation = It->GetActorRotation();
			It->SetActorHiddenInGame(true);
			break;
		}
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

	int32 Spawned = 0;
	for (int32 Index = 0; Index < HAIR_STYLE_COUNT; ++Index)
	{
		USkeletalMesh* Mesh = LoadObject<USkeletalMesh>(nullptr, PREVIEW_HAIR_MESHES[Index]);
		if (!Mesh)
		{
			UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] CHARMAKE: hairstyle %d mesh missing (%s)"),
				Index, PREVIEW_HAIR_MESHES[Index]);
			continue;
		}
		ASkeletalMeshActor* Actor = World->SpawnActor<ASkeletalMeshActor>(
			ASkeletalMeshActor::StaticClass(), SpawnLocation, SpawnRotation, Params);
		if (!Actor)
		{
			continue;
		}
		USkeletalMeshComponent* Component = Actor->GetSkeletalMeshComponent();
		if (Component)
		{
			Component->SetSkeletalMeshAsset(Mesh);
			// Scale 1: these glTFs are exported at the client's own size (the replica measures ~181 cm at
			// scale 1). The pre-placed actor's 1.743 belonged to the old SK_Man import and made the
			// preview ~300 cm tall (measured 2026-12-08).
			Component->SetRelativeScale3D(FVector(1.f));
			Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			// Each preview is a self-contained import, so it plays the clip that came with it.
			if (UAnimSequence* Clip = LoadObject<UAnimSequence>(nullptr, PREVIEW_HAIR_CLIPS[Index]))
			{
				Component->SetAnimationMode(EAnimationMode::AnimationSingleNode);
				Component->SetAnimation(Clip);
				Component->Play(true);
			}
			else
			{
				UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] CHARMAKE: hairstyle %d clip missing (%s)"),
					Index, PREVIEW_HAIR_CLIPS[Index]);
			}
		}
		Actor->Tags.Add(FName(PREVIEW_TAG));
		Actor->Tags.Add(FName(*FString::Printf(TEXT("%s%d"), PREVIEW_HAIR_INDEX_TAG, Index)));
		Actor->SetActorHiddenInGame(Index != 0);
		++Spawned;
	}

	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: %d hairstyle preview(s) spawned, index 0 visible"),
		Spawned);

	// Drop the previews onto the floor. The imported mesh origin sits at the model origin, not at the
	// feet, so at the spawn transform the character hangs below the ground (measured 2026-12-08:
	// bottom -178 cm). Bounds are only valid after the mesh has ticked, so the lift runs on a short timer.
	{
		const float FloorZ = SpawnLocation.Z;
		FTimerHandle LiftHandle;
		World->GetTimerManager().SetTimer(LiftHandle, FTimerDelegate::CreateLambda([World, FloorZ]()
		{
			for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
			{
				bool bPreview = false;
				for (const FName& Tag : It->Tags)
				{
					if (Tag.ToString().StartsWith(TEXT("CreationPreviewHair")))
					{
						bPreview = true;
						break;
					}
				}
				if (!bPreview)
				{
					continue;
				}
				FVector Origin, Extent;
				It->GetActorBounds(false, Origin, Extent);
				const float Lift = FloorZ - (Origin.Z - Extent.Z);
				if (FMath::Abs(Lift) > 0.5f)
				{
					It->AddActorWorldOffset(FVector(0.f, 0.f, Lift), false, nullptr,
						ETeleportType::TeleportPhysics);
				}
			}
		}), 0.3f, false);
	}

	SpawnCreationPanel(nullptr);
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

	// One merged character per hairstyle: the panel's choice is the actor's visibility. The face is
	// fixed in this block (documented in NEXT-SESSION 446), so the face row still only changes labels.
	const FString Prefix(PREVIEW_HAIR_INDEX_TAG);
	int32 Shown = 0;
	for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
	{
		FString Tagged;
		for (const FName& Tag : It->Tags)
		{
			const FString Text = Tag.ToString();
			if (Text.StartsWith(Prefix))
			{
				Tagged = Text;
				break;
			}
		}
		if (Tagged.IsEmpty())
		{
			if (It->ActorHasTag(FName(PREVIEW_TAG)))
			{
				It->SetActorHiddenInGame(true);
			}
			continue;
		}
		const int32 Index = FCString::Atoi(*Tagged.Mid(Prefix.Len()));
		const bool bSelected = Index == static_cast<int32>(Definition.Hair);
		It->SetActorHiddenInGame(!bSelected);
		Shown += bSelected ? 1 : 0;
	}

	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: hairstyle %d -> %d preview(s) visible"),
		static_cast<int32>(Definition.Hair), Shown);
}

// Debug switch for the machine check in NEXT-SESSION 447: show one hairstyle preview by index without
// driving Enhanced Input from an editor script. It calls ApplyAppearance and nothing else.
static FAutoConsoleCommandWithWorldAndArgs GCharMakeHairCommand(
	TEXT("LingXuJie.CharMakeHair"),
	TEXT("Show the character-creation preview for hairstyle index 0..7 (debug)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda(
		[](const TArray<FString>& Args, UWorld* World)
		{
			if (!World || Args.Num() < 1)
			{
				return;
			}
			const int32 Index = FMath::Clamp(FCString::Atoi(*Args[0]), 0, HAIR_STYLE_COUNT - 1);
			if (ALXJCharMakeGameMode* Mode = World->GetAuthGameMode<ALXJCharMakeGameMode>())
			{
				FLXJCharacterDef Definition;
				Definition.Hair = static_cast<uint8>(Index);
				Mode->ApplyAppearance(Definition);
			}
		}));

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
