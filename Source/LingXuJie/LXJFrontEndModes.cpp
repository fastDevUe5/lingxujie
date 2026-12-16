#include "LXJFrontEndModes.h"

#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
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
#include "Misc/Paths.h"

namespace
{
	// Edge detection for the select scene's Enter. File-statics rather than members: adding a member to a
	// UCLASS is a class-layout change, which needs a full rebuild instead of Live Coding.
	bool GSelectEnterHeld = false;

	// Part-based creation character (LXJ-452): one base mesh plays the stand clip; every hair/face
	// follower reuses its evaluated pose through SetLeaderPoseComponent. Switching a row is visibility,
	// not a re-import, an independent clip, or a merged whole-body mesh.
	const TCHAR* PREVIEW_TAG = TEXT("CreationPreview");            // camera target (visible base body)
	const TCHAR* PREVIEW_BODY_TAG = TEXT("CreationPreviewBody");    // distinguishes the spawned base
	const TCHAR* PREVIEW_HAIR_INDEX_TAG = TEXT("CreationPreviewHair");
	const TCHAR* PREVIEW_FACE_INDEX_TAG = TEXT("CreationPreviewFace");
	constexpr int32 HAIR_STYLE_COUNT = 8;
	constexpr int32 FACE_STYLE_COUNT = 8;

	const TCHAR* PART_BASE_MESH =
		TEXT("/Game/Moxiang/Skeletal/CreationParts/creation_base/creation_base/SkeletalMeshes/SK_CreationBase.SK_CreationBase");

	// The six creation stances, in the order of the weapon options (剑 拳 刀 枪 弓 暗器). The client's
	// CCharMake uses ChangeMotion(eMotion_Battle_Gum_Standard + weapon); the clips' own names carry the
	// weapon semantics (gum/kwon/do/chang/gung/amki). The base glTF is exported with all six (LXJ-489).
	const TCHAR* PART_BASE_STANCE_CLIPS[6] = {
		TEXT("/Game/Moxiang/Skeletal/CreationParts/creation_base/creation_base/SkeletalMeshes/SK_CreationBasestand_gum.SK_CreationBasestand_gum"),
		TEXT("/Game/Moxiang/Skeletal/CreationParts/creation_base/creation_base/SkeletalMeshes/SK_CreationBasestand_kwon.SK_CreationBasestand_kwon"),
		TEXT("/Game/Moxiang/Skeletal/CreationParts/creation_base/creation_base/SkeletalMeshes/SK_CreationBasestand_do.SK_CreationBasestand_do"),
		TEXT("/Game/Moxiang/Skeletal/CreationParts/creation_base/creation_base/SkeletalMeshes/SK_CreationBasestand_chang.SK_CreationBasestand_chang"),
		TEXT("/Game/Moxiang/Skeletal/CreationParts/creation_base/creation_base/SkeletalMeshes/SK_CreationBasestand_gung.SK_CreationBasestand_gung"),
		TEXT("/Game/Moxiang/Skeletal/CreationParts/creation_base/creation_base/SkeletalMeshes/SK_CreationBasestand_amki.SK_CreationBasestand_amki"),
	};

	const TCHAR* PART_HAIR_MESHES[HAIR_STYLE_COUNT] = {
		TEXT("/Game/Moxiang/Skeletal/CreationParts/m_hair01/m_hair01/SkeletalMeshes/SK_CreationMHair01.SK_CreationMHair01"),
		TEXT("/Game/Moxiang/Skeletal/CreationParts/m_hair02/m_hair02/SkeletalMeshes/SK_CreationMHair02.SK_CreationMHair02"),
		TEXT("/Game/Moxiang/Skeletal/CreationParts/m_hair03/m_hair03/SkeletalMeshes/SK_CreationMHair03.SK_CreationMHair03"),
		TEXT("/Game/Moxiang/Skeletal/CreationParts/m_hair04/m_hair04/SkeletalMeshes/SK_CreationMHair04.SK_CreationMHair04"),
		TEXT("/Game/Moxiang/Skeletal/CreationParts/m_hair05/m_hair05/SkeletalMeshes/SK_CreationMHair05.SK_CreationMHair05"),
		TEXT("/Game/Moxiang/Skeletal/CreationParts/m_hair06/m_hair06/SkeletalMeshes/SK_CreationMHair06.SK_CreationMHair06"),
		TEXT("/Game/Moxiang/Skeletal/CreationParts/m_hair07/m_hair07/SkeletalMeshes/SK_CreationMHair07.SK_CreationMHair07"),
		TEXT("/Game/Moxiang/Skeletal/CreationParts/m_hair08/m_hair08/SkeletalMeshes/SK_CreationMHair08.SK_CreationMHair08"),
	};
	const TCHAR* PART_FACE_MESHES[FACE_STYLE_COUNT] = {
		TEXT("/Game/Moxiang/Skeletal/CreationParts/m_face01/m_face01/SkeletalMeshes/SK_CreationMFace01.SK_CreationMFace01"),
		TEXT("/Game/Moxiang/Skeletal/CreationParts/m_face02/m_face02/SkeletalMeshes/SK_CreationMFace02.SK_CreationMFace02"),
		TEXT("/Game/Moxiang/Skeletal/CreationParts/m_face03/m_face03/SkeletalMeshes/SK_CreationMFace03.SK_CreationMFace03"),
		TEXT("/Game/Moxiang/Skeletal/CreationParts/m_face04/m_face04/SkeletalMeshes/SK_CreationMFace04.SK_CreationMFace04"),
		TEXT("/Game/Moxiang/Skeletal/CreationParts/m_face05/m_face05/SkeletalMeshes/SK_CreationMFace05.SK_CreationMFace05"),
		TEXT("/Game/Moxiang/Skeletal/CreationParts/m_face06/m_face06/SkeletalMeshes/SK_CreationMFace06.SK_CreationMFace06"),
		TEXT("/Game/Moxiang/Skeletal/CreationParts/m_face07/m_face07/SkeletalMeshes/SK_CreationMFace07.SK_CreationMFace07"),
		TEXT("/Game/Moxiang/Skeletal/CreationParts/m_face08/m_face08/SkeletalMeshes/SK_CreationMFace08.SK_CreationMFace08"),
	};

	// The .mod model is Y-up, same convention as the player character.
	constexpr float MODEL_ROLL = 90.f;

	int32 PartIndexFromTag(const AActor* Actor, const TCHAR* Prefix)
	{
		for (const FName& Tag : Actor->Tags)
		{
			const FString Text = Tag.ToString();
			if (Text.StartsWith(Prefix))
			{
				return FCString::Atoi(*Text.Mid(FCString::Strlen(Prefix)));
			}
		}
		return INDEX_NONE;
	}

	void SetHairVisible(UWorld* World, int32 Hair)
	{
		if (!World)
		{
			return;
		}
		for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
		{
			const int32 Index = PartIndexFromTag(*It, PREVIEW_HAIR_INDEX_TAG);
			if (Index != INDEX_NONE)
			{
				It->SetActorHiddenInGame(Index != Hair);
			}
		}
	}

	void SetFaceVisible(UWorld* World, int32 Face)
	{
		if (!World)
		{
			return;
		}
		for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
		{
			const int32 Index = PartIndexFromTag(*It, PREVIEW_FACE_INDEX_TAG);
			if (Index != INDEX_NONE)
			{
				It->SetActorHiddenInGame(Index != Face);
			}
		}
	}

	/** Switch the base body to the selected weapon's stance (weapon 0..5 = gum/kwon/do/chang/gung/amki). */
	void SetPreviewStance(UWorld* World, int32 Weapon)
	{
		if (!World)
		{
			return;
		}
		const int32 Index = FMath::Clamp(Weapon, 0, 5);
		UAnimSequence* Stance = LoadObject<UAnimSequence>(nullptr, PART_BASE_STANCE_CLIPS[Index]);
		if (!Stance)
		{
			UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] CHARMAKE: stance clip missing (%s)"),
				PART_BASE_STANCE_CLIPS[Index]);
			return;
		}
		for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
		{
			if (!It->ActorHasTag(FName(PREVIEW_BODY_TAG)))
			{
				continue;
			}
			USkeletalMeshComponent* Component = It->GetSkeletalMeshComponent();
			if (!Component)
			{
				return;
			}
			// Followers ride the base pose; do not restart the stance on every unrelated panel change.
			if (UAnimSingleNodeInstance* Node = Component->GetSingleNodeInstance())
			{
				if (Node->GetAnimationAsset() == Stance)
				{
					return;
				}
			}
			Component->SetAnimationMode(EAnimationMode::AnimationSingleNode);
			Component->SetAnimation(Stance);
			Component->Play(true);
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: stance weapon %d -> %s"), Index, *Stance->GetName());
			return;
		}
	}

	/** Panel height/build: local Y = height, local X/Z = build (same axes as the player character). */
	void ApplyPreviewScale(UWorld* World, const FLXJCharacterDef& Definition)
	{
		if (!World)
		{
			return;
		}
		TArray<ASkeletalMeshActor*> Parts;
		ASkeletalMeshActor* Base = nullptr;
		for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
		{
			const bool bPart = It->ActorHasTag(FName(PREVIEW_TAG)) ||
				PartIndexFromTag(*It, PREVIEW_HAIR_INDEX_TAG) != INDEX_NONE ||
				PartIndexFromTag(*It, PREVIEW_FACE_INDEX_TAG) != INDEX_NONE;
			if (!bPart)
			{
				continue;
			}
			Parts.Add(*It);
			if (It->ActorHasTag(FName(PREVIEW_BODY_TAG)))
			{
				Base = *It;
			}
		}
		if (!Base)
		{
			return;
		}

		FVector OldOrigin, OldExtent;
		Base->GetActorBounds(false, OldOrigin, OldExtent);
		const float OldFeetZ = OldOrigin.Z - OldExtent.Z;
		const float HeightScale = Definition.HeightScale();
		const float BuildScale = Definition.BuildScale();
		for (ASkeletalMeshActor* Part : Parts)
		{
			if (USkeletalMeshComponent* Component = Part->GetSkeletalMeshComponent())
			{
				Component->SetRelativeScale3D(FVector(BuildScale, HeightScale, BuildScale));
			}
		}
		// Scaling happens around each component origin; move every part back so the base's feet stay put.
		FVector NewOrigin, NewExtent;
		Base->GetActorBounds(false, NewOrigin, NewExtent);
		const float NewFeetZ = NewOrigin.Z - NewExtent.Z;
		const float Shift = OldFeetZ - NewFeetZ;
		if (!FMath::IsNearlyZero(Shift, 0.01f))
		{
			for (ASkeletalMeshActor* Part : Parts)
			{
				Part->AddActorWorldOffset(FVector(0.f, 0.f, Shift), false, nullptr,
					ETeleportType::TeleportPhysics);
			}
		}
		UE_LOG(LogTemp, Log,
			TEXT("[LingXuJie] CHARMAKE: scale height %.2f build %.2f -> (%.3f, %.3f, %.3f), feet shift %+.2f"),
			HeightScale, BuildScale, BuildScale, HeightScale, BuildScale, Shift);
	}

	FString AnimPathFor(const TCHAR* MeshPath)
	{
		// .../SkeletalMeshes/SK_X.SK_X -> .../SkeletalMeshes/SK_X_Anim.SK_X_Anim
		FString Path(MeshPath);
		int32 DotIndex = INDEX_NONE;
		if (Path.FindChar(TEXT('.'), DotIndex))
		{
			const FString ObjectPath = Path.Left(DotIndex);
			return ObjectPath + TEXT("_Anim.") + FPaths::GetCleanFilename(ObjectPath) + TEXT("_Anim");
		}
		return Path + TEXT("_Anim");
	}

	ASkeletalMeshActor* SpawnPart(UWorld* World, const TCHAR* MeshPath, const FVector& Location,
	                              const FRotator& Rotation, USkeletalMeshComponent* LeaderPoseComponent)
	{
		USkeletalMesh* Mesh = LoadObject<USkeletalMesh>(nullptr, MeshPath);
		if (!Mesh)
		{
			UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] CHARMAKE: part mesh missing (%s)"), MeshPath);
			return nullptr;
		}
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		ASkeletalMeshActor* Actor = World->SpawnActor<ASkeletalMeshActor>(
			ASkeletalMeshActor::StaticClass(), Location, Rotation, Params);
		if (!Actor)
		{
			return nullptr;
		}
		USkeletalMeshComponent* Component = Actor->GetSkeletalMeshComponent();
		if (Component)
		{
			Component->SetSkeletalMeshAsset(Mesh);
			Component->SetRelativeScale3D(FVector(1.f));
			Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			// Keep hidden followers registered so a newly selected part refreshes immediately.
			Component->VisibilityBasedAnimTickOption =
				EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
			if (LeaderPoseComponent)
			{
				// Official UE5 part mechanism: the base owns the pose and followers map bones by name.
				// Do not play an independent clip on a follower; that can desynchronise head attachment.
				Component->SetLeaderPoseComponent(LeaderPoseComponent, true);
			}
			else
			{
				// The base carries the weapon-stance clips; default weapon 0 is the sword stance (stand_gum).
				UAnimSequence* Clip = LoadObject<UAnimSequence>(nullptr, PART_BASE_STANCE_CLIPS[0]);
				if (!Clip)
				{
					const FString ClipPath = AnimPathFor(MeshPath);
					Clip = LoadObject<UAnimSequence>(nullptr, *ClipPath);
				}
				if (Clip)
				{
					Component->SetAnimationMode(EAnimationMode::AnimationSingleNode);
					Component->SetAnimation(Clip);
					Component->Play(true);
					UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: base stance clip %s"), *Clip->GetName());
				}
				else
				{
					UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] CHARMAKE: base clip missing (%s)"),
						PART_BASE_STANCE_CLIPS[0]);
				}
			}
		}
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
			// The parts are Y-up like the client .mod files, so the assembly always needs roll 90.
			// The map's stand-in may carry its own rotation; it belongs to the old merged preview.
			SpawnRotation = FRotator(0.f, 0.f, MODEL_ROLL);
			It->SetActorHiddenInGame(true);
			// The map's stand-in is not part of the part-based assembly: drop its tag so it is never a
			// camera target and never lifted with the spawned parts.
			It->Tags.Remove(FName(PREVIEW_TAG));
			break;
		}
	}

	// Base body + one actor per hair/face option at a common transform; followers reuse the base pose.
	ASkeletalMeshActor* Base = SpawnPart(World, PART_BASE_MESH, SpawnLocation, SpawnRotation, nullptr);
	if (!Base || !Base->GetSkeletalMeshComponent())
	{
		UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] CHARMAKE: base body missing (%s)"), PART_BASE_MESH);
		return;
	}
	Base->Tags.Add(FName(PREVIEW_TAG));
	Base->Tags.Add(FName(PREVIEW_BODY_TAG));
	USkeletalMeshComponent* BasePose = Base->GetSkeletalMeshComponent();

	int32 HairSpawned = 0;
	for (int32 Index = 0; Index < HAIR_STYLE_COUNT; ++Index)
	{
		ASkeletalMeshActor* Actor = SpawnPart(World, PART_HAIR_MESHES[Index], SpawnLocation, SpawnRotation, BasePose);
		if (!Actor)
		{
			continue;
		}
		Actor->Tags.Add(FName(*FString::Printf(TEXT("%s%d"), PREVIEW_HAIR_INDEX_TAG, Index)));
		Actor->SetActorHiddenInGame(Index != 0);
		++HairSpawned;
	}

	int32 FaceSpawned = 0;
	for (int32 Index = 0; Index < FACE_STYLE_COUNT; ++Index)
	{
		ASkeletalMeshActor* Actor = SpawnPart(World, PART_FACE_MESHES[Index], SpawnLocation, SpawnRotation, BasePose);
		if (!Actor)
		{
			continue;
		}
		Actor->Tags.Add(FName(*FString::Printf(TEXT("%s%d"), PREVIEW_FACE_INDEX_TAG, Index)));
		Actor->SetActorHiddenInGame(Index != 0);
		++FaceSpawned;
	}

	UE_LOG(LogTemp, Log,
		TEXT("[LingXuJie] CHARMAKE: parts spawned - 1 base, %d hair, %d face (index 0 visible)"),
		HairSpawned, FaceSpawned);

	// Drop the whole assembly onto the floor by the base body's feet. All parts share the common centre
	// (Tools/export_creation_parts.py --centre), so one offset keeps hair and face attached to the body.
	{
		const float FloorZ = SpawnLocation.Z;
		FTimerHandle LiftHandle;
		World->GetTimerManager().SetTimer(LiftHandle, FTimerDelegate::CreateLambda([World, FloorZ]()
		{
			ASkeletalMeshActor* BaseBody = nullptr;
			for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
			{
				if (It->ActorHasTag(FName(PREVIEW_BODY_TAG)))
				{
					BaseBody = *It;
					break;
				}
			}
			if (!BaseBody)
			{
				return;
			}
			FVector Origin, Extent;
			BaseBody->GetActorBounds(false, Origin, Extent);
			const float Lift = FloorZ - (Origin.Z - Extent.Z);
			if (FMath::Abs(Lift) <= 0.5f)
			{
				return;
			}
			for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
			{
				const bool bPart = It->ActorHasTag(FName(PREVIEW_TAG)) ||
					PartIndexFromTag(*It, PREVIEW_HAIR_INDEX_TAG) != INDEX_NONE ||
					PartIndexFromTag(*It, PREVIEW_FACE_INDEX_TAG) != INDEX_NONE;
				if (bPart)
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
	//
	// The widget is created inside the timer callback, not before it. A CreateWidget result that is not yet
	// in a viewport is only kept alive by the local raw pointer; a GC between StartPlay and the 0.3 s timer
	// collected it and the panel silently never appeared (measured 2026-12-16 after a Live Coding GC).
	// Creating it in the callback means nothing needs to survive the wait except the controller (weak).
	TWeakObjectPtr<APlayerController> WeakPC = PC;
	FTimerHandle AddHandle;
	World->GetTimerManager().SetTimer(AddHandle, FTimerDelegate::CreateLambda([WeakPC]()
	{
		if (!WeakPC.IsValid())
		{
			return;
		}
		APlayerController* LivePC = WeakPC.Get();
		ULXJCreationWidget* Panel = CreateWidget<ULXJCreationWidget>(LivePC, ULXJCreationWidget::StaticClass());
		if (!Panel)
		{
			UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] CHARMAKE: could not create the panel widget"));
			return;
		}
		// The labels come from the official UDataTable asset (built by Tools/build_charmake_table.py).
		Panel->SetOptionTable(LoadObject<UDataTable>(nullptr,
			TEXT("/Game/UI/DT_CharMakeOptions.DT_CharMakeOptions")));
		// Add after the first tick: during StartPlay the game viewport slot is not laid out yet, and the
		// widget lands at a 0x0 slot. The controller is already alive by then, so bind it here.
		Panel->TakeWidget();
		// AddToPlayerScreen pins it to the local player's viewport layer, which is the one PIE actually draws.
		Panel->AddToPlayerScreen(10);

		if (ALXJCharMakeController* Controller = Cast<ALXJCharMakeController>(LivePC))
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

	// Part-based composition (LXJ-452): one actor per hair/face option; both rows are visibility now.
	SetHairVisible(World, static_cast<int32>(Definition.Hair));
	SetFaceVisible(World, static_cast<int32>(Definition.Face));
	SetPreviewStance(World, static_cast<int32>(Definition.Weapon));
	ApplyPreviewScale(World, Definition);

	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: parts -> hair %d, face %d visible"),
		static_cast<int32>(Definition.Hair), static_cast<int32>(Definition.Face));
}

// Debug switches for the machine checks: show one hair/face option without driving Enhanced Input from
// an editor script. They only flip their own row, so a hair check never resets the face.
static FAutoConsoleCommandWithWorldAndArgs GCharMakeHairCommand(
	TEXT("LingXuJie.CharMakeHair"),
	TEXT("Show the character-creation hair option 0..7 (debug)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda(
		[](const TArray<FString>& Args, UWorld* World)
		{
			if (!World || Args.Num() < 1)
			{
				return;
			}
			const int32 Index = FMath::Clamp(FCString::Atoi(*Args[0]), 0, HAIR_STYLE_COUNT - 1);
			SetHairVisible(World, Index);
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: hair %d requested"), Index);
		}));

static FAutoConsoleCommandWithWorldAndArgs GCharMakeFaceCommand(
	TEXT("LingXuJie.CharMakeFace"),
	TEXT("Show the character-creation face option 0..7 (debug)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda(
		[](const TArray<FString>& Args, UWorld* World)
		{
			if (!World || Args.Num() < 1)
			{
				return;
			}
			const int32 Index = FMath::Clamp(FCString::Atoi(*Args[0]), 0, FACE_STYLE_COUNT - 1);
			SetFaceVisible(World, Index);
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: face %d requested"), Index);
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
