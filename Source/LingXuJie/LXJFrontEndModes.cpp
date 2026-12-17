#include "LXJFrontEndModes.h"

#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Blueprint/UserWidget.h"
#include "Components/WidgetComponent.h"
#include "LXJCreationWidget.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/DataTable.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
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
#include "LXJSelectWidget.h"
#include "TimerManager.h"
#include "HAL/IConsoleManager.h"
#include "Misc/Paths.h"

namespace
{
	// Edge detection for the select scene's Enter. File-statics rather than members: adding a member to a
	// UCLASS is a class-layout change, which needs a full rebuild instead of Live Coding.
	bool GSelectEnterHeld = false;
	bool GSelectEscapeHeld = false;

	// Part-based creation character (LXJ-452): one base mesh plays the stand clip; every hair/face
	// follower reuses its evaluated pose through SetLeaderPoseComponent. Switching a row is visibility,
	// not a re-import, an independent clip, or a merged whole-body mesh.
	const TCHAR* PREVIEW_TAG = TEXT("CreationPreview");            // camera target (visible base body)
	const TCHAR* PREVIEW_BODY_TAG = TEXT("CreationPreviewBody");    // distinguishes the spawned base
	const TCHAR* PREVIEW_HAIR_INDEX_TAG = TEXT("CreationPreviewHair");
	const TCHAR* PREVIEW_FACE_INDEX_TAG = TEXT("CreationPreviewFace");
	// LXJ-491: both sex libraries are spawned at one transform; the sex tag decides which 17 parts show.
	const TCHAR* PREVIEW_SEX_TAGS[2] = {
		TEXT("CreationPreviewSexM"),
		TEXT("CreationPreviewSexW"),
	};
	constexpr int32 SEX_COUNT = 2;
	constexpr int32 SEX_MALE = 0;
	constexpr int32 SEX_FEMALE = 1;
	constexpr int32 HAIR_STYLE_COUNT = 8;
	constexpr int32 FACE_STYLE_COUNT = 8;

	const TCHAR* PART_BASE_MESHES[SEX_COUNT] = {
		TEXT("/Game/Moxiang/Skeletal/CreationParts/creation_base/creation_base/SkeletalMeshes/SK_CreationBase.SK_CreationBase"),
		TEXT("/Game/Moxiang/Skeletal/CreationPartsW/creation_base_w/creation_base_w/SkeletalMeshes/SK_CreationBaseW.SK_CreationBaseW"),
	};
	// LXJ-509: default weapon 剑 (creation option 0, item 12050 -> 11210.mod). The client attaches the
	// weapon model rigidly to the right-hand bone "Bone_R" with no extra offset (AppearanceManager.cpp
	// ShowWeapon, WEAPON_ATTACH_BONENAME_R); same asset and attachment as the player character (LXJ-487).
	const TCHAR* CREATION_SWORD_PATH =
		TEXT("/Game/Moxiang/Skeletal/Characters/m_character_stand/Meshes/SM_PlayerSword.SM_PlayerSword");
	const TCHAR* CREATION_WEAPON_COMPONENT = TEXT("CreationWeapon");

	// The six creation stances, in the order of the weapon options (剑 拳 刀 枪 弓 暗器). The client's
	// CCharMake uses ChangeMotion(eMotion_Battle_Gum_Standard + weapon); the clips' own names carry the
	// weapon semantics (gum/kwon/do/chang/gung/amki). Each sex's base carries its own six clips.
	const TCHAR* PART_BASE_STANCE_CLIPS[SEX_COUNT][6] = {
		{
			TEXT("/Game/Moxiang/Skeletal/CreationParts/creation_base/creation_base/SkeletalMeshes/SK_CreationBasestand_gum.SK_CreationBasestand_gum"),
			TEXT("/Game/Moxiang/Skeletal/CreationParts/creation_base/creation_base/SkeletalMeshes/SK_CreationBasestand_kwon.SK_CreationBasestand_kwon"),
			TEXT("/Game/Moxiang/Skeletal/CreationParts/creation_base/creation_base/SkeletalMeshes/SK_CreationBasestand_do.SK_CreationBasestand_do"),
			TEXT("/Game/Moxiang/Skeletal/CreationParts/creation_base/creation_base/SkeletalMeshes/SK_CreationBasestand_chang.SK_CreationBasestand_chang"),
			TEXT("/Game/Moxiang/Skeletal/CreationParts/creation_base/creation_base/SkeletalMeshes/SK_CreationBasestand_gung.SK_CreationBasestand_gung"),
			TEXT("/Game/Moxiang/Skeletal/CreationParts/creation_base/creation_base/SkeletalMeshes/SK_CreationBasestand_amki.SK_CreationBasestand_amki"),
		},
		{
			TEXT("/Game/Moxiang/Skeletal/CreationPartsW/creation_base_w/creation_base_w/SkeletalMeshes/SK_CreationBaseWstand_gum.SK_CreationBaseWstand_gum"),
			TEXT("/Game/Moxiang/Skeletal/CreationPartsW/creation_base_w/creation_base_w/SkeletalMeshes/SK_CreationBaseWstand_kwon.SK_CreationBaseWstand_kwon"),
			TEXT("/Game/Moxiang/Skeletal/CreationPartsW/creation_base_w/creation_base_w/SkeletalMeshes/SK_CreationBaseWstand_do.SK_CreationBaseWstand_do"),
			TEXT("/Game/Moxiang/Skeletal/CreationPartsW/creation_base_w/creation_base_w/SkeletalMeshes/SK_CreationBaseWstand_chang.SK_CreationBaseWstand_chang"),
			TEXT("/Game/Moxiang/Skeletal/CreationPartsW/creation_base_w/creation_base_w/SkeletalMeshes/SK_CreationBaseWstand_gung.SK_CreationBaseWstand_gung"),
			TEXT("/Game/Moxiang/Skeletal/CreationPartsW/creation_base_w/creation_base_w/SkeletalMeshes/SK_CreationBaseWstand_amki.SK_CreationBaseWstand_amki"),
		},
	};

	// Hair options follow the fixed client's HairList_M/W (LXJ-490): options 6-8 are the _11/_12/_13 files.
	const TCHAR* PART_HAIR_MESHES[SEX_COUNT][HAIR_STYLE_COUNT] = {
		{
			TEXT("/Game/Moxiang/Skeletal/CreationParts/m_hair01/m_hair01/SkeletalMeshes/SK_CreationMHair01.SK_CreationMHair01"),
			TEXT("/Game/Moxiang/Skeletal/CreationParts/m_hair02/m_hair02/SkeletalMeshes/SK_CreationMHair02.SK_CreationMHair02"),
			TEXT("/Game/Moxiang/Skeletal/CreationParts/m_hair03/m_hair03/SkeletalMeshes/SK_CreationMHair03.SK_CreationMHair03"),
			TEXT("/Game/Moxiang/Skeletal/CreationParts/m_hair04/m_hair04/SkeletalMeshes/SK_CreationMHair04.SK_CreationMHair04"),
			TEXT("/Game/Moxiang/Skeletal/CreationParts/m_hair05/m_hair05/SkeletalMeshes/SK_CreationMHair05.SK_CreationMHair05"),
			TEXT("/Game/Moxiang/Skeletal/CreationParts/m_hair_11/m_hair_11/SkeletalMeshes/SK_CreationMHair11.SK_CreationMHair11"),
			TEXT("/Game/Moxiang/Skeletal/CreationParts/m_hair_12/m_hair_12/SkeletalMeshes/SK_CreationMHair12.SK_CreationMHair12"),
			TEXT("/Game/Moxiang/Skeletal/CreationParts/m_hair_13/m_hair_13/SkeletalMeshes/SK_CreationMHair13.SK_CreationMHair13"),
		},
		{
			TEXT("/Game/Moxiang/Skeletal/CreationPartsW/w_hair01/w_hair01/SkeletalMeshes/SK_CreationWHair01.SK_CreationWHair01"),
			TEXT("/Game/Moxiang/Skeletal/CreationPartsW/w_hair02/w_hair02/SkeletalMeshes/SK_CreationWHair02.SK_CreationWHair02"),
			TEXT("/Game/Moxiang/Skeletal/CreationPartsW/w_hair03/w_hair03/SkeletalMeshes/SK_CreationWHair03.SK_CreationWHair03"),
			TEXT("/Game/Moxiang/Skeletal/CreationPartsW/w_hair04/w_hair04/SkeletalMeshes/SK_CreationWHair04.SK_CreationWHair04"),
			TEXT("/Game/Moxiang/Skeletal/CreationPartsW/w_hair05/w_hair05/SkeletalMeshes/SK_CreationWHair05.SK_CreationWHair05"),
			TEXT("/Game/Moxiang/Skeletal/CreationPartsW/w_hair_11/w_hair_11/SkeletalMeshes/SK_CreationWHair11.SK_CreationWHair11"),
			TEXT("/Game/Moxiang/Skeletal/CreationPartsW/w_hair_12/w_hair_12/SkeletalMeshes/SK_CreationWHair12.SK_CreationWHair12"),
			TEXT("/Game/Moxiang/Skeletal/CreationPartsW/w_hair_13/w_hair_13/SkeletalMeshes/SK_CreationWHair13.SK_CreationWHair13"),
		},
	};
	const TCHAR* PART_FACE_MESHES[SEX_COUNT][FACE_STYLE_COUNT] = {
		{
			TEXT("/Game/Moxiang/Skeletal/CreationParts/m_face01/m_face01/SkeletalMeshes/SK_CreationMFace01.SK_CreationMFace01"),
			TEXT("/Game/Moxiang/Skeletal/CreationParts/m_face02/m_face02/SkeletalMeshes/SK_CreationMFace02.SK_CreationMFace02"),
			TEXT("/Game/Moxiang/Skeletal/CreationParts/m_face03/m_face03/SkeletalMeshes/SK_CreationMFace03.SK_CreationMFace03"),
			TEXT("/Game/Moxiang/Skeletal/CreationParts/m_face04/m_face04/SkeletalMeshes/SK_CreationMFace04.SK_CreationMFace04"),
			TEXT("/Game/Moxiang/Skeletal/CreationParts/m_face05/m_face05/SkeletalMeshes/SK_CreationMFace05.SK_CreationMFace05"),
			TEXT("/Game/Moxiang/Skeletal/CreationParts/m_face06/m_face06/SkeletalMeshes/SK_CreationMFace06.SK_CreationMFace06"),
			TEXT("/Game/Moxiang/Skeletal/CreationParts/m_face07/m_face07/SkeletalMeshes/SK_CreationMFace07.SK_CreationMFace07"),
			TEXT("/Game/Moxiang/Skeletal/CreationParts/m_face08/m_face08/SkeletalMeshes/SK_CreationMFace08.SK_CreationMFace08"),
		},
		{
			TEXT("/Game/Moxiang/Skeletal/CreationPartsW/w_face01/w_face01/SkeletalMeshes/SK_CreationWFace01.SK_CreationWFace01"),
			TEXT("/Game/Moxiang/Skeletal/CreationPartsW/w_face02/w_face02/SkeletalMeshes/SK_CreationWFace02.SK_CreationWFace02"),
			TEXT("/Game/Moxiang/Skeletal/CreationPartsW/w_face03/w_face03/SkeletalMeshes/SK_CreationWFace03.SK_CreationWFace03"),
			TEXT("/Game/Moxiang/Skeletal/CreationPartsW/w_face04/w_face04/SkeletalMeshes/SK_CreationWFace04.SK_CreationWFace04"),
			TEXT("/Game/Moxiang/Skeletal/CreationPartsW/w_face05/w_face05/SkeletalMeshes/SK_CreationWFace05.SK_CreationWFace05"),
			TEXT("/Game/Moxiang/Skeletal/CreationPartsW/w_face06/w_face06/SkeletalMeshes/SK_CreationWFace06.SK_CreationWFace06"),
			TEXT("/Game/Moxiang/Skeletal/CreationPartsW/w_face07/w_face07/SkeletalMeshes/SK_CreationWFace07.SK_CreationWFace07"),
			TEXT("/Game/Moxiang/Skeletal/CreationPartsW/w_face08/w_face08/SkeletalMeshes/SK_CreationWFace08.SK_CreationWFace08"),
		},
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

	int32 PreviewSexOf(const AActor* Actor)
	{
		for (int32 Sex = 0; Sex < SEX_COUNT; ++Sex)
		{
			if (Actor->ActorHasTag(FName(PREVIEW_SEX_TAGS[Sex])))
			{
				return Sex;
			}
		}
		return INDEX_NONE;
	}

	bool IsPreviewPart(const AActor* Actor)
	{
		return Actor->ActorHasTag(FName(PREVIEW_TAG)) ||
			PartIndexFromTag(Actor, PREVIEW_HAIR_INDEX_TAG) != INDEX_NONE ||
			PartIndexFromTag(Actor, PREVIEW_FACE_INDEX_TAG) != INDEX_NONE;
	}

	ASkeletalMeshActor* FindPreviewBase(UWorld* World, int32 Sex)
	{
		if (!World)
		{
			return nullptr;
		}
		for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
		{
			if (It->ActorHasTag(FName(PREVIEW_BODY_TAG)) && PreviewSexOf(*It) == Sex)
			{
				return *It;
			}
		}
		return nullptr;
	}

	/** The sex whose base is currently visible; debug commands still use the live sex. */
	int32 VisiblePreviewSex(UWorld* World)
	{
		for (int32 Sex = 0; Sex < SEX_COUNT; ++Sex)
		{
			ASkeletalMeshActor* Base = FindPreviewBase(World, Sex);
			if (Base && !Base->IsHidden())
			{
				return Sex;
			}
		}
		return SEX_MALE;
	}

	/** Show the active sex's base and hide the other sex's. Followers are handled per row below. */
	void SetPreviewSexVisible(UWorld* World, int32 Sex)
	{
		if (!World)
		{
			return;
		}
		for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
		{
			if (It->ActorHasTag(FName(PREVIEW_BODY_TAG)))
			{
				It->SetActorHiddenInGame(PreviewSexOf(*It) != Sex);
			}
		}
	}

	void SetHairVisible(UWorld* World, int32 Sex, int32 Hair)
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
				It->SetActorHiddenInGame(PreviewSexOf(*It) != Sex || Index != Hair);
			}
		}
	}

	void SetFaceVisible(UWorld* World, int32 Sex, int32 Face)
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
				It->SetActorHiddenInGame(PreviewSexOf(*It) != Sex || Index != Face);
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
		for (int32 Sex = 0; Sex < SEX_COUNT; ++Sex)
		{
			ASkeletalMeshActor* Base = FindPreviewBase(World, Sex);
			if (!Base)
			{
				continue;
			}
			USkeletalMeshComponent* Component = Base->GetSkeletalMeshComponent();
			if (!Component)
			{
				continue;
			}
			const TCHAR* ClipPath = PART_BASE_STANCE_CLIPS[Sex][Index];
			UAnimSequence* Stance = LoadObject<UAnimSequence>(nullptr, ClipPath);
			if (!Stance)
			{
				UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] CHARMAKE: stance clip missing (%s)"), ClipPath);
				continue;
			}
			// Followers ride the base pose; do not restart the stance on every unrelated panel change.
			if (UAnimSingleNodeInstance* Node = Component->GetSingleNodeInstance())
			{
				if (Node->GetAnimationAsset() == Stance)
				{
					continue;
				}
			}
			Component->SetAnimationMode(EAnimationMode::AnimationSingleNode);
			Component->SetAnimation(Stance);
			Component->Play(true);
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: stance sex %d weapon %d -> %s"),
				Sex, Index, *Stance->GetName());
		}
	}

	// LXJ-509: the sword model exists for weapon row 0 only; rows 1-5 (拳/刀/枪/弓/暗器) have no imported
	// model yet, so the sword hides there rather than showing a sword in a fist/bow stance.
	void SetPreviewWeaponVisible(UWorld* World, int32 Sex, int32 Weapon)
	{
		if (!World)
		{
			return;
		}
		for (int32 Side = 0; Side < SEX_COUNT; ++Side)
		{
			ASkeletalMeshActor* Base = FindPreviewBase(World, Side);
			if (!Base)
			{
				continue;
			}
			TArray<UStaticMeshComponent*> Components;
			Base->GetComponents<UStaticMeshComponent>(Components);
			for (UStaticMeshComponent* Component : Components)
			{
				if (!Component || Component->GetFName() != FName(CREATION_WEAPON_COMPONENT))
				{
					continue;
				}
				Component->SetVisibility(Side == Sex && Weapon == 0, true);
			}
		}
	}

	/** Panel height/build: local Y = height, local X/Z = build (same axes as the player character). */
	void ApplyPreviewScale(UWorld* World, const FLXJCharacterDef& Definition)
	{
		if (!World)
		{
			return;
		}
		const float HeightScale = Definition.HeightScale();
		const float BuildScale = Definition.BuildScale();
		float Shifts[SEX_COUNT] = { 0.f, 0.f };
		for (int32 Sex = 0; Sex < SEX_COUNT; ++Sex)
		{
			ASkeletalMeshActor* Base = FindPreviewBase(World, Sex);
			if (!Base)
			{
				continue;
			}
			FVector OldOrigin, OldExtent;
			Base->GetActorBounds(false, OldOrigin, OldExtent);
			const float OldFeetZ = OldOrigin.Z - OldExtent.Z;
			for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
			{
				if (PreviewSexOf(*It) != Sex || !IsPreviewPart(*It))
				{
					continue;
				}
				if (USkeletalMeshComponent* Component = It->GetSkeletalMeshComponent())
				{
					Component->SetRelativeScale3D(FVector(BuildScale, HeightScale, BuildScale));
				}
			}
			// Scaling happens around each component origin; move that sex's parts back so the feet stay put.
			FVector NewOrigin, NewExtent;
			Base->GetActorBounds(false, NewOrigin, NewExtent);
			const float NewFeetZ = NewOrigin.Z - NewExtent.Z;
			const float Shift = OldFeetZ - NewFeetZ;
			Shifts[Sex] = Shift;
			if (!FMath::IsNearlyZero(Shift, 0.01f))
			{
				for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
				{
					if (PreviewSexOf(*It) != Sex || !IsPreviewPart(*It))
					{
						continue;
					}
					It->AddActorWorldOffset(FVector(0.f, 0.f, Shift), false, nullptr,
						ETeleportType::TeleportPhysics);
				}
			}
		}
		UE_LOG(LogTemp, Log,
			TEXT("[LingXuJie] CHARMAKE: scale height %.2f build %.2f -> (%.3f, %.3f, %.3f), feet shift M %+.2f W %+.2f"),
			HeightScale, BuildScale, BuildScale, HeightScale, BuildScale, Shifts[SEX_MALE], Shifts[SEX_FEMALE]);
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
	                              const FRotator& Rotation, USkeletalMeshComponent* LeaderPoseComponent,
	                              const TCHAR* DefaultStancePath)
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
				// The base carries its sex's weapon-stance clips; default weapon 0 is the sword stance (stand_gum).
				UAnimSequence* Clip = DefaultStancePath ?
					LoadObject<UAnimSequence>(nullptr, DefaultStancePath) : nullptr;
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
					const FString MissingPath = DefaultStancePath ? FString(DefaultStancePath) : AnimPathFor(MeshPath);
					UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] CHARMAKE: base clip missing (%s)"), *MissingPath);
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
	// LXJ-508: the preview now stands inside the 103 A-cluster inn hall (CHAR_SPOT (3160,-1880,0) in
	// Tools/build_creation_scene.py); the shot looks east (+X, OrbitYaw 0) across the tables, wine jars,
	// pillar lanterns and stairs, and the character starts facing the camera (CharacterYaw -90).
	if (APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr)
	{
		if (ALXJCharMakePawn* Pawn = Cast<ALXJCharMakePawn>(PC->GetPawn()))
		{
			Pawn->OrbitYaw = 0.f;
			Pawn->OrbitPitch = -6.f;
			Pawn->Distance = 260.f;
			Pawn->TargetHeight = 88.f;
			Pawn->SetCharacterYaw(-90.f);
			UE_LOG(LogTemp, Log,
				TEXT("[LingXuJie] CHARMAKE: fixed shot yaw %.0f pitch %.0f distance %.0f target-z %.0f character-yaw %.0f"),
				Pawn->OrbitYaw, Pawn->OrbitPitch, Pawn->Distance, Pawn->TargetHeight, Pawn->GetCharacterYaw());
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
			// LXJ-510: the creation ground (103 terrain) is flat z=0. The editor stand-in carries the
			// default stance and is lowered by its feet offset so it stands on the floor in the
			// viewport; the PIE assembly always starts from the ground.
			SpawnLocation.Z = 0.f;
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

	// LXJ-510: editor-only preview extras (the stand-in's sword actor) are hidden in PIE; the PIE
	// preview carries its own sword components on the spawned bases (LXJ-509).
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		if (It->ActorHasTag(FName(TEXT("CreationEditorPreview"))))
		{
			It->SetActorHiddenInGame(true);
		}
	}

	// Both sex libraries are spawned at the common transform; each follower reuses its own base's pose.
	// A sex tag plus ApplyAppearance's visibility switch decides which 17 parts show (LXJ-491).
	for (int32 Sex = 0; Sex < SEX_COUNT; ++Sex)
	{
		ASkeletalMeshActor* Base = SpawnPart(World, PART_BASE_MESHES[Sex], SpawnLocation, SpawnRotation,
			nullptr, PART_BASE_STANCE_CLIPS[Sex][0]);
		if (!Base || !Base->GetSkeletalMeshComponent())
		{
			UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] CHARMAKE: base body missing (%s)"), PART_BASE_MESHES[Sex]);
			continue;
		}
		Base->Tags.Add(FName(PREVIEW_TAG));
		Base->Tags.Add(FName(PREVIEW_BODY_TAG));
		Base->Tags.Add(FName(PREVIEW_SEX_TAGS[Sex]));
		USkeletalMeshComponent* BasePose = Base->GetSkeletalMeshComponent();

		// LXJ-509: default sword on Bone_R (relative identity), one component per sex base so the
		// visibility switch follows ApplyAppearance (weapon row 0 + active sex only).
		if (UStaticMesh* SwordMesh = LoadObject<UStaticMesh>(nullptr, CREATION_SWORD_PATH))
		{
			UStaticMeshComponent* Weapon = NewObject<UStaticMeshComponent>(Base, FName(CREATION_WEAPON_COMPONENT));
			Weapon->SetStaticMesh(SwordMesh);
			Weapon->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Weapon->SetGenerateOverlapEvents(false);
			Weapon->SetCanEverAffectNavigation(false);
			Base->AddInstanceComponent(Weapon);
			Weapon->RegisterComponent();
			Weapon->AttachToComponent(BasePose, FAttachmentTransformRules::KeepRelativeTransform, TEXT("Bone_R"));
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: weapon sex %d %s attached to Bone_R"),
				Sex, *SwordMesh->GetName());
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] CHARMAKE: weapon mesh missing (%s)"), CREATION_SWORD_PATH);
		}

		int32 HairSpawned = 0;
		for (int32 Index = 0; Index < HAIR_STYLE_COUNT; ++Index)
		{
			ASkeletalMeshActor* Actor = SpawnPart(World, PART_HAIR_MESHES[Sex][Index], SpawnLocation, SpawnRotation,
				BasePose, nullptr);
			if (!Actor)
			{
				continue;
			}
			Actor->Tags.Add(FName(*FString::Printf(TEXT("%s%d"), PREVIEW_HAIR_INDEX_TAG, Index)));
			Actor->Tags.Add(FName(PREVIEW_SEX_TAGS[Sex]));
			Actor->SetActorHiddenInGame(true);
			++HairSpawned;
		}

		int32 FaceSpawned = 0;
		for (int32 Index = 0; Index < FACE_STYLE_COUNT; ++Index)
		{
			ASkeletalMeshActor* Actor = SpawnPart(World, PART_FACE_MESHES[Sex][Index], SpawnLocation, SpawnRotation,
				BasePose, nullptr);
			if (!Actor)
			{
				continue;
			}
			Actor->Tags.Add(FName(*FString::Printf(TEXT("%s%d"), PREVIEW_FACE_INDEX_TAG, Index)));
			Actor->Tags.Add(FName(PREVIEW_SEX_TAGS[Sex]));
			Actor->SetActorHiddenInGame(true);
			++FaceSpawned;
		}

		UE_LOG(LogTemp, Log,
			TEXT("[LingXuJie] CHARMAKE: sex %d parts spawned - 1 base, %d hair, %d face"),
			Sex, HairSpawned, FaceSpawned);
	}

	// Default definition (male, option 0, sword stance, scale 1): show the male set and hide the female set.
	ApplyAppearance(FLXJCharacterDef());

	// Drop each sex's assembly onto the floor by its own base's feet. All parts of a sex share the common
	// centre (Tools/export_creation_parts.py --centre), so one offset per sex keeps hair/face attached.
	{
		const float FloorZ = SpawnLocation.Z;
		FTimerHandle LiftHandle;
		World->GetTimerManager().SetTimer(LiftHandle, FTimerDelegate::CreateLambda([World, FloorZ]()
		{
			for (int32 Sex = 0; Sex < SEX_COUNT; ++Sex)
			{
				ASkeletalMeshActor* BaseBody = FindPreviewBase(World, Sex);
				if (!BaseBody)
				{
					continue;
				}
				FVector Origin, Extent;
				BaseBody->GetActorBounds(false, Origin, Extent);
				const float Lift = FloorZ - (Origin.Z - Extent.Z);
				if (FMath::Abs(Lift) <= 0.5f)
				{
					continue;
				}
				for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
				{
					if (PreviewSexOf(*It) == Sex && IsPreviewPart(*It))
					{
						It->AddActorWorldOffset(FVector(0.f, 0.f, Lift), false, nullptr,
							ETeleportType::TeleportPhysics);
					}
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
	// LXJ-491: the same visibility switch is per sex; both sex assemblies exist at once.
	const int32 Sex = static_cast<int32>(Definition.Sex);
	SetPreviewSexVisible(World, Sex);
	SetHairVisible(World, Sex, static_cast<int32>(Definition.Hair));
	SetFaceVisible(World, Sex, static_cast<int32>(Definition.Face));
	SetPreviewStance(World, static_cast<int32>(Definition.Weapon));
	SetPreviewWeaponVisible(World, Sex, static_cast<int32>(Definition.Weapon));
	ApplyPreviewScale(World, Definition);

	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: parts -> sex %d, hair %d, face %d visible"),
		Sex, static_cast<int32>(Definition.Hair), static_cast<int32>(Definition.Face));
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
			SetHairVisible(World, VisiblePreviewSex(World), Index);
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
			SetFaceVisible(World, VisiblePreviewSex(World), Index);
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

	if (!SelectPrompt)
	{
		SelectPrompt = CreateWidget<ULXJSelectWidget>(PC, ULXJSelectWidget::StaticClass());
		if (SelectPrompt)
		{
			SelectPrompt->AddToPlayerScreen(10);
		}
	}

	const bool bDown = PC->IsInputKeyDown(EKeys::Enter);
	if (bDown && !GSelectEnterHeld)
	{
		ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(World);
		if (!Flow)
		{
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: enter ignored (no flow subsystem)"));
		}
		else if (!Flow->HasCharacterDef())
		{
			// A direct PIE on the select map has no committed character. Do not enter the world with
			// the defaults: stay on the select scene so the failure is visible/retryable (CREATE-005).
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: enter ignored (no committed character)"));
		}
		else
		{
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: enter -> world"));
			Flow->EnterWorld();
		}
	}
	GSelectEnterHeld = bDown;

	// LXJ-497: the bare select scene gets a visible placeholder and a keyboard route back to login.
	// This is not the original slot list; the real select UI is still an open CREATE-005 item.
	const bool bEscapeDown = PC->IsInputKeyDown(EKeys::Escape);
	if (bEscapeDown && !GSelectEscapeHeld)
	{
		ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(World);
		if (Flow)
		{
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: escape -> login"));
			Flow->BeginLogin();
		}
		else
		{
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: escape ignored (no flow subsystem)"));
		}
	}
	GSelectEscapeHeld = bEscapeDown;
}
