#include "LXJFrontEndModes.h"

#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Blueprint/UserWidget.h"
#include "Camera/CameraActor.h"
#include "Components/WidgetComponent.h"
#include "LXJCreationWidget.h"
#include "Components/MeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/DataTable.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInterface.h"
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
#include "LXJLoginWidget.h"
#include "LXJSelectWidget.h"
#include "TimerManager.h"
#include "HAL/IConsoleManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

namespace
{
	// Edge detection for the select scene's Enter. File-statics rather than members: adding a member to a
	// UCLASS is a class-layout change, which needs a full rebuild instead of Live Coding.
	bool GSelectEnterHeld = false;
	bool GSelectEscapeHeld = false;
	// Edge detection for the login scene's Enter (LXJ-523; preserves the old HUD's keyboard route).
	bool GLoginEnterHeld = false;

	// LXJ-564: the login and select screens are UMG panels too. Their game modes use the engine's default
	// APlayerController (the creation scene has ALXJCharMakeController); without this the cursor is hidden
	// and the mouse never reaches the buttons in a packaged client (PIE Slate tests bypassed that).
	// Same official setup the creation controller uses: FInputModeGameAndUI + SetShowMouseCursor(true).
	void EnsureFrontEndUiInput(APlayerController* PC)
	{
		if (!PC || PC->bShowMouseCursor)
		{
			return;
		}
		FInputModeGameAndUI InputMode;
		InputMode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
		InputMode.SetHideCursorDuringCapture(false);
		PC->SetInputMode(InputMode);
		PC->SetShowMouseCursor(true);
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] INPUT: front-end GameAndUI input mode, mouse cursor shown"));
	}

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
	// ShowWeapon, WEAPON_ATTACH_BONENAME_R).
	// LXJ-517: the client draws an attached static object as raw * inv(object node_matrix) * bone
	// result matrix (CBaseObject::SetFrame + CMeshObject::ResetTransform/CommitDevice; GXObject::
	// PostAttach), and 11210's node_matrix is the Bip01 R Hand bind matrix. The creation base rig is
	// the X-mirrored export, so the male sword is the bone-local mirrored mesh SM_CreationWeaponSwordM
	// (Tools/export_creation_weapons.py, bone_local=True). LXJ-520: female row 0 is its own female
	// source w11210 (190v/310tri, gum2 x2, z 115 cm vs 11210's 157 cm) exported by the same rule as
	// SM_CreationWeaponSwordW (its node_matrix is applied verbatim, not replaced by a bone bind).
	// Its component is named CreationWeapon (row 0 of PREVIEW_WEAPON_COMPONENTS below).
	// LXJ-519: the two paths are inline literals in row 0 (like rows 1-5).  They used to be namespace
	// pointer variables; after a Live Coding patch those pointers read null inside the static table
	// ("weapon mesh missing ((null))" in PIE), so no indirection through mutable globals here.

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

	// LXJ-513: weapon rows 1-5 (拳/刀/枪/弓/暗器) from the client's AppearanceManager::ShowWeapon
	// (Part3DType 1): 刀/枪 attach to Bone_R, 弓 to Bone_L, 暗器 _r/_l to the forearm bones (client
	// "Bip01 R/L Forearm"; Interchange sanitised the skeleton bone names to "Bip01-R-Forearm" /
	// "Bip01-L-Forearm" - measured on SK_CreationBase). The models live under
	// /Game/Moxiang/Skeletal/CharMakeWeapons (Tools/build_creation_weapons.py, X-mirrored like the
	// creation parts). 拳 13210 / w13210 is a skinned pair on the character rig weighted 100% to
	// Bip01 R/L Forearm, so it rides the base pose as a Leader Pose follower (see SpawnPart) rather
	// than a rigid component; its row is the tag suffix.
	struct FPreviewWeaponComponent
	{
		const TCHAR* Name;
		int32 Row;
		const TCHAR* Bone;
		const TCHAR* Mesh[SEX_COUNT];
	};
	const FPreviewWeaponComponent PREVIEW_WEAPON_COMPONENTS[] = {
		{TEXT("CreationWeapon"), 0, TEXT("Bone_R"),
			{TEXT("/Game/Moxiang/Skeletal/CharMakeWeapons/11210/SM_CreationWeaponSwordM.SM_CreationWeaponSwordM"),
			 TEXT("/Game/Moxiang/Skeletal/CharMakeWeapons/w11210/SM_CreationWeaponSwordW.SM_CreationWeaponSwordW")}},
		{TEXT("CreationWeaponDo"), 2, TEXT("Bone_R"),
			{TEXT("/Game/Moxiang/Skeletal/CharMakeWeapons/15210/SM_CreationWeaponDoM.SM_CreationWeaponDoM"),
			 TEXT("/Game/Moxiang/Skeletal/CharMakeWeapons/w15210/SM_CreationWeaponDoW.SM_CreationWeaponDoW")}},
		{TEXT("CreationWeaponChang"), 3, TEXT("Bone_R"),
			{TEXT("/Game/Moxiang/Skeletal/CharMakeWeapons/17250/SM_CreationWeaponChangM.SM_CreationWeaponChangM"),
			 TEXT("/Game/Moxiang/Skeletal/CharMakeWeapons/w_17250/SM_CreationWeaponChangW.SM_CreationWeaponChangW")}},
		{TEXT("CreationWeaponGung"), 4, TEXT("Bone_L"),
			{TEXT("/Game/Moxiang/Skeletal/CharMakeWeapons/19210/SM_CreationWeaponGungM.SM_CreationWeaponGungM"),
			 TEXT("/Game/Moxiang/Skeletal/CharMakeWeapons/w19210/SM_CreationWeaponGungW.SM_CreationWeaponGungW")}},
		{TEXT("CreationWeaponAmkiR"), 5, TEXT("Bip01-R-Forearm"),
			{TEXT("/Game/Moxiang/Skeletal/CharMakeWeapons/21210_r/SM_CreationWeaponAmkiRM.SM_CreationWeaponAmkiRM"),
			 TEXT("/Game/Moxiang/Skeletal/CharMakeWeapons/w21210_r/SM_CreationWeaponAmkiRW.SM_CreationWeaponAmkiRW")}},
		{TEXT("CreationWeaponAmkiL"), 5, TEXT("Bip01-L-Forearm"),
			{TEXT("/Game/Moxiang/Skeletal/CharMakeWeapons/21210_l/SM_CreationWeaponAmkiLM.SM_CreationWeaponAmkiLM"),
			 TEXT("/Game/Moxiang/Skeletal/CharMakeWeapons/w21210_l/SM_CreationWeaponAmkiLW.SM_CreationWeaponAmkiLW")}},
	};
	const TCHAR* PREVIEW_WEAPON_KWON_MESHES[SEX_COUNT] = {
		TEXT("/Game/Moxiang/Skeletal/CharMakeWeapons/13210/SK_CreationWeaponKwonM.SK_CreationWeaponKwonM"),
		TEXT("/Game/Moxiang/Skeletal/CharMakeWeapons/w13210/SK_CreationWeaponKwonW.SK_CreationWeaponKwonW"),
	};
	const TCHAR* PREVIEW_WEAPON_TAG = TEXT("CreationPreviewWeapon");   // + weapon row (1 = 拳 follower)
	constexpr int32 PREVIEW_WEAPON_KWON_ROW = 1;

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
			PartIndexFromTag(Actor, PREVIEW_FACE_INDEX_TAG) != INDEX_NONE ||
			PartIndexFromTag(Actor, PREVIEW_WEAPON_TAG) != INDEX_NONE;
	}

	/** Body bounds of a preview base: its skeletal mesh only, attached weapon components excluded.
	 *  LXJ-513: every weapon row is now a registered component on the base actor, and the spear,
	 *  bow and the stray 15210 fragment would otherwise dominate AActor::GetActorBounds and break
	 *  the camera framing, the feet lift and the scale compensation. */
	void PreviewBaseBounds(ASkeletalMeshActor* Base, FVector& OutOrigin, FVector& OutExtent)
	{
		USkeletalMeshComponent* Component = Base ? Base->GetSkeletalMeshComponent() : nullptr;
		if (!Component)
		{
			OutOrigin = FVector::ZeroVector;
			OutExtent = FVector::ZeroVector;
			return;
		}
		const FBoxSphereBounds Bounds = Component->CalcBounds(Component->GetComponentTransform());
		OutOrigin = Bounds.Origin;
		OutExtent = Bounds.BoxExtent;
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

	// LXJ-509/LXJ-513: weapon row visibility. Static weapons are named components on each sex base
	// (row 0 sword, 2 刀, 3 枪, 4 弓, 5 暗器 _r/_l); 拳 (row 1) is a Leader Pose follower actor tagged
	// CreationPreviewWeapon1. Only the active sex and the selected row are visible.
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
				if (!Component)
				{
					continue;
				}
				for (const FPreviewWeaponComponent& Entry : PREVIEW_WEAPON_COMPONENTS)
				{
					if (Component->GetFName() == FName(Entry.Name))
					{
						Component->SetVisibility(Side == Sex && Weapon == Entry.Row, true);
						break;
					}
				}
			}
		}
		for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
		{
			const int32 Row = PartIndexFromTag(*It, PREVIEW_WEAPON_TAG);
			if (Row != INDEX_NONE)
			{
				It->SetActorHiddenInGame(PreviewSexOf(*It) != Sex || Row != Weapon);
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
			PreviewBaseBounds(Base, OldOrigin, OldExtent);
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
			PreviewBaseBounds(Base, NewOrigin, NewExtent);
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

	// ---- LXJ-539 / LXJ-540: character select (L_CharSelect, fixed map 103 inn scene) -------------
	// The select dialog has five character slots; only slot 0 holds the committed FLXJCharacterDef
	// (there is no persistence yet, slots 1-4 stay disabled). When a definition exists the created
	// character stands in the map-103 inn hall at the select spot (2200, -1950, 0) facing the
	// select camera; without one the inn stays empty.
	//
	// LXJ-540: L_CharSelect is the fixed CN2025 map-103 indoor inn scene (the same scene as
	// L_CharMake), not the 97 Titan cave used since LXJ-527. The owner's original client screenshots
	// 4 (creation) and 5 (selection) are both the indoor inn (wood floor, long tables/stools, wine
	// jars, pillars, lanterns, stairs = the 103 A-cluster hall); "select = 97" came only from the
	// TW-source CharSelect.cpp, which the owner ruled out as evidence, and fixed CN2025 data does
	// not link map 97 to character select. Spot and framing come from Tools/build_creation_scene.py
	// (CHAR_SPOT / CAMERA_EYE / CAMERA_TARGET / SelectSceneCamera FOV 50). The character keeps its
	// normal lit M_Char_* materials because this scene carries the project daylight like L_CharMake
	// (the 97-scene baked ambient MID override is retired with the 97 scene).
	const TCHAR* SELECT_CHAR_TAG = TEXT("SelectChar");
	const TCHAR* SELECT_CHAR_BASE_TAG = TEXT("SelectCharBase");
	const TCHAR* SELECT_CHAR_HAIR_TAG = TEXT("SelectCharHair");
	const TCHAR* SELECT_CHAR_FACE_TAG = TEXT("SelectCharFace");
	const TCHAR* SELECT_CHAR_WEAPON_TAG = TEXT("SelectCharWeapon");
	// LXJ-596: the inn's seated patrons are ambient scene actors, independent of the five roster
	// slots. They carry their own tag so the slot-switch cleanup and the roster check (which own the
	// SelectChar* tags) do not treat them as the selected player character.
	const TCHAR* SELECT_GUEST_TAG = TEXT("SelectGuest");
	const TCHAR* SELECT_GUEST_BASE_TAG = TEXT("SelectGuestBase");
	// Idle clip of the character's own motion list (man.chx / woman.chx slot 1, m001/w001). The
	// creation screen's weapon stances are specific to CCharMake (LXJ-515) and not used here.
	const TCHAR* PART_BASE_DEFAULT_CLIPS[SEX_COUNT] = {
		TEXT("/Game/Moxiang/Skeletal/CreationParts/creation_base/creation_base/SkeletalMeshes/SK_CreationBasestand_default.SK_CreationBasestand_default"),
		TEXT("/Game/Moxiang/Skeletal/CreationPartsW/creation_base_w/creation_base_w/SkeletalMeshes/SK_CreationBaseWstand_default.SK_CreationBaseWstand_default"),
	};

	/** The creation-scene character spot (Tools/build_creation_scene.py CHAR_SPOT): inside the 103
	 *  A-cluster inn hall, flat ground z=0. */
	FVector SelectCharSpot()
	{
		return FVector(2200.f, -1950.f, 0.f);
	}

	bool IsSelectCharActor(const AActor* Actor)
	{
		return Actor && Actor->ActorHasTag(FName(SELECT_CHAR_TAG));
	}

	ASkeletalMeshActor* FindSelectCharBase(UWorld* World)
	{
		if (!World)
		{
			return nullptr;
		}
		for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
		{
			if (It->ActorHasTag(FName(SELECT_CHAR_BASE_TAG)))
			{
				return *It;
			}
		}
		return nullptr;
	}

	float FacingYawToward(const FVector& From, const FVector& Target);

	struct FSelectGuestSpec
	{
		FVector Seat;        // top-centre of the stool cushion in the 103 left inn room
		FVector LookAt;      // table centre the guest sits at
		int32 Sex;
		int32 Hair;
		int32 Face;
		float ActorZ;        // roots the seated pose with the pelvis on the 39-51 cm stool
		float HeightScale;
		const TCHAR* ClipPath;
	};

	// LXJ-596: the 103.stm left room contains six blue-cloth stools (Box66676/77/80/84/85/86,
	// top z=51). Four of them are used here; the front-left Box66684 stays empty as in reference 05.
	// Each guest faces the centre of its own table (table24 / table00), so their backs/fronts follow
	// the room instead of all facing the camera. Clips are the measured seated motions from the
	// player's man.chx/woman.chx set (m290/m294/m298/w290): torso upright, thighs horizontal,
	// pelvis about 42 cm above the feet. They were exported on the CN2025 creation rig (m_body01 /
	// w_hair01, 96 joints) and imported onto SK_CreationBase_Skeleton / SK_CreationBaseW_Skeleton.
	// The directory /Game/Moxiang/Skeletal/Seated/AnimCN is always cooked (DefaultGame.ini).
	const FSelectGuestSpec SELECT_GUEST_SPECS[] = {
		// 左桌：女性，面向桌心（参考05 左桌黄衣女）
		{ FVector(1956.f, -1859.f, 0.f), FVector(2018.f, -1775.f, 0.f), SEX_FEMALE, 1, 0, 80.f, 0.97f,
		TEXT("/Game/Moxiang/Skeletal/Seated/AnimCN/SeatedFemalew290.SeatedFemalew290") },
		// 前桌：男性，面向桌心（参考05 前桌男）
		{ FVector(2079.f, -1707.f, 0.f), FVector(2018.f, -1775.f, 0.f), SEX_MALE, 1, 2, 73.2f, 1.00f,
		TEXT("/Game/Moxiang/Skeletal/Seated/AnimCN/SeatedMalem290.SeatedMalem290") },
		// 右桌：男性，背向镜头坐在桌边（参考05 右桌男）
		{ FVector(2274.f, -1699.f, 0.f), FVector(2323.f, -1813.f, 0.f), SEX_MALE, 2, 4, 73.2f, 1.02f,
		TEXT("/Game/Moxiang/Skeletal/Seated/AnimCN/SeatedMalem298.SeatedMalem298") },
		// 右后桌：男性，面向镜头一侧（参考05 中后蓝袍男）
		{ FVector(2391.f, -1912.f, 0.f), FVector(2323.f, -1813.f, 0.f), SEX_MALE, 0, 0, 80.3f, 0.99f,
		TEXT("/Game/Moxiang/Skeletal/Seated/AnimCN/SeatedMalem294.SeatedMalem294") },
	};

	/** LXJ-596: ambient seated patrons in the inn's left room. Always present, with or without a
	 *  committed roster slot, because the original select screen shows the four created characters
	 *  sitting in the room behind the five-slot dialog. */
	void SpawnSelectGuests(UWorld* World)
	{
		if (!World)
		{
			return;
		}
		for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
		{
			if (It->ActorHasTag(FName(SELECT_GUEST_TAG)))
			{
				return;
			}
		}
		for (const FSelectGuestSpec& Spec : SELECT_GUEST_SPECS)
		{
			const float Yaw = FacingYawToward(Spec.Seat, Spec.LookAt);
			const FRotator SpawnRotation(0.f, Yaw, MODEL_ROLL);
			const FVector Location(Spec.Seat.X, Spec.Seat.Y, Spec.ActorZ);
			ASkeletalMeshActor* Base = SpawnPart(World, PART_BASE_MESHES[Spec.Sex], Location,
				SpawnRotation, nullptr, Spec.ClipPath);
			if (!Base || !Base->GetSkeletalMeshComponent())
			{
				UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] SELECT: guest base missing (sex=%d clip=%s)"),
					Spec.Sex, Spec.ClipPath);
				continue;
			}
			Base->Tags.Add(FName(SELECT_GUEST_TAG));
			Base->Tags.Add(FName(SELECT_GUEST_BASE_TAG));
			USkeletalMeshComponent* BasePose = Base->GetSkeletalMeshComponent();
			const FVector PartScale(1.f, Spec.HeightScale, 1.f);
			BasePose->SetRelativeScale3D(PartScale);

			ASkeletalMeshActor* HairActor = SpawnPart(World, PART_HAIR_MESHES[Spec.Sex][Spec.Hair],
				Location, SpawnRotation, BasePose, nullptr);
			if (HairActor)
			{
				HairActor->Tags.Add(FName(SELECT_GUEST_TAG));
				if (HairActor->GetSkeletalMeshComponent())
				{
					HairActor->GetSkeletalMeshComponent()->SetRelativeScale3D(PartScale);
				}
			}
			ASkeletalMeshActor* FaceActor = SpawnPart(World, PART_FACE_MESHES[Spec.Sex][Spec.Face],
				Location, SpawnRotation, BasePose, nullptr);
			if (FaceActor)
			{
				FaceActor->Tags.Add(FName(SELECT_GUEST_TAG));
				if (FaceActor->GetSkeletalMeshComponent())
				{
					FaceActor->GetSkeletalMeshComponent()->SetRelativeScale3D(PartScale);
				}
			}
			UE_LOG(LogTemp, Log,
				TEXT("[LingXuJie] SELECT: guest spawn sex=%d hair=%d face=%d at (%.2f,%.2f,%.2f) yaw=%.1f clip=%s"),
				Spec.Sex, Spec.Hair, Spec.Face, Location.X, Location.Y, Location.Z, Yaw, Spec.ClipPath);
		}
	}

	/** The select scene's camera actor (SelectSceneCamera), or false when none is placed. */
	bool FindSelectCameraLocation(UWorld* World, FVector& OutLocation)
	{
		if (!World)
		{
			return false;
		}
		for (TActorIterator<ACameraActor> It(World); It; ++It)
		{
			OutLocation = It->GetActorLocation();
			return true;
		}
		return false;
	}

	/** Facing yaw for the character model: at actor yaw 0 it faces local -Y (the creation preview
	 *  faces its camera on -X at yaw -90, LXJ-508), so facing direction D needs
	 *  sin(yaw) = D.x, -cos(yaw) = D.y. */
	float FacingYawToward(const FVector& From, const FVector& Target)
	{
		const FVector Direction(Target.X - From.X, Target.Y - From.Y, 0.f);
		if (Direction.IsNearlyZero(1.f))
		{
			return 180.f;
		}
		return FMath::RadiansToDegrees(FMath::Atan2(Direction.X, -Direction.Y));
	}

	/** LXJ-566: remove the currently shown selected character before re-spawning another slot. */
	void DestroySelectCharacter(UWorld* World)
	{
		if (!World)
		{
			return;
		}
		TArray<AActor*> Stale;
		for (TActorIterator<AActor> It(World); It; ++It)
		{
			if (IsSelectCharActor(*It))
			{
				Stale.Add(*It);
			}
		}
		for (AActor* Actor : Stale)
		{
			if (IsValid(Actor))
			{
				Actor->Destroy();
			}
		}
		if (Stale.Num() > 0)
		{
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: cleared %d select character actor(s)"), Stale.Num());
		}
	}

	/** LXJ-539 / LXJ-540: spawn the selected character at the 103 inn spot.
	 *  LXJ-566: called whenever the roster revision changes (first tick, slot switch, delete). */
	void SpawnSelectCharacter(UWorld* World)
	{
		if (!World)
		{
			return;
		}
		// LXJ-596: the inn's four seated patrons are ambient and exist even when the roster is empty;
		// the selected slot's standing character is an additional, independent actor.
		SpawnSelectGuests(World);
		if (FindSelectCharBase(World))
		{
			return;
		}
		ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(World);
		if (!Flow || !Flow->HasCharacterDef())
		{
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: stage empty (no committed character)"));
			return;
		}
		const FLXJCharacterDef& Definition = Flow->GetCharacterDef();
		const int32 Sex = static_cast<int32>(Definition.Sex) == 1 ? SEX_FEMALE : SEX_MALE;
		const int32 Hair = FMath::Clamp<int32>(Definition.Hair, 0, HAIR_STYLE_COUNT - 1);
		const int32 Face = FMath::Clamp<int32>(Definition.Face, 0, FACE_STYLE_COUNT - 1);
		const int32 Weapon = FMath::Clamp<int32>(Definition.Weapon, 0, 5);
		const FVector Spot = SelectCharSpot();

		FVector CameraLocation = FVector::ZeroVector;
		const bool bCameraFound = FindSelectCameraLocation(World, CameraLocation);
		const float FacingYaw = bCameraFound
			? FacingYawToward(Spot, CameraLocation)
			: FacingYawToward(Spot, FVector(1920.f, -1013.f, 420.f));
		const FRotator SpawnRotation(0.f, FacingYaw, MODEL_ROLL);

		ASkeletalMeshActor* Base = SpawnPart(World, PART_BASE_MESHES[Sex], Spot, SpawnRotation,
			nullptr, PART_BASE_DEFAULT_CLIPS[Sex]);
		if (!Base || !Base->GetSkeletalMeshComponent())
		{
			UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] SELECT: base body missing (%s)"),
				PART_BASE_MESHES[Sex]);
			return;
		}
		Base->Tags.Add(FName(SELECT_CHAR_TAG));
		Base->Tags.Add(FName(SELECT_CHAR_BASE_TAG));
		USkeletalMeshComponent* BasePose = Base->GetSkeletalMeshComponent();

		ASkeletalMeshActor* HairActor = SpawnPart(World, PART_HAIR_MESHES[Sex][Hair], Spot,
			SpawnRotation, BasePose, nullptr);
		if (HairActor)
		{
			HairActor->Tags.Add(FName(SELECT_CHAR_TAG));
			HairActor->Tags.Add(FName(SELECT_CHAR_HAIR_TAG));
		}
		ASkeletalMeshActor* FaceActor = SpawnPart(World, PART_FACE_MESHES[Sex][Face], Spot,
			SpawnRotation, BasePose, nullptr);
		if (FaceActor)
		{
			FaceActor->Tags.Add(FName(SELECT_CHAR_TAG));
			FaceActor->Tags.Add(FName(SELECT_CHAR_FACE_TAG));
		}

		// Weapon: static rows attach to the client's ShowWeapon bone with identity relative transform
		// (same table and rule as the creation preview, LXJ-509/LXJ-513); 拳 (row 1) is a Leader
		// Pose follower weighted to the forearms.
		int32 StaticWeapons = 0;
		for (const FPreviewWeaponComponent& Entry : PREVIEW_WEAPON_COMPONENTS)
		{
			if (Entry.Row != Weapon)
			{
				continue;
			}
			UStaticMesh* WeaponMesh = LoadObject<UStaticMesh>(nullptr, Entry.Mesh[Sex]);
			if (!WeaponMesh)
			{
				UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] SELECT: weapon mesh missing (%s)"),
					Entry.Mesh[Sex]);
				continue;
			}
			UStaticMeshComponent* WeaponComponent = NewObject<UStaticMeshComponent>(Base, FName(Entry.Name));
			WeaponComponent->SetStaticMesh(WeaponMesh);
			WeaponComponent->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			WeaponComponent->SetGenerateOverlapEvents(false);
			WeaponComponent->SetCanEverAffectNavigation(false);
			Base->AddInstanceComponent(WeaponComponent);
			WeaponComponent->RegisterComponent();
			WeaponComponent->AttachToComponent(BasePose, FAttachmentTransformRules::KeepRelativeTransform, Entry.Bone);
			++StaticWeapons;
		}
		ASkeletalMeshActor* KwonActor = nullptr;
		if (Weapon == PREVIEW_WEAPON_KWON_ROW)
		{
			KwonActor = SpawnPart(World, PREVIEW_WEAPON_KWON_MESHES[Sex], Spot, SpawnRotation, BasePose, nullptr);
			if (KwonActor)
			{
				KwonActor->Tags.Add(FName(SELECT_CHAR_TAG));
				KwonActor->Tags.Add(FName(SELECT_CHAR_WEAPON_TAG));
			}
			else
			{
				UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] SELECT: weapon mesh missing (%s)"),
					PREVIEW_WEAPON_KWON_MESHES[Sex]);
			}
		}

		// Height/build: local Y = height, local X/Z = build (same axes as the creation preview).
		const float HeightScale = Definition.HeightScale();
		const float BuildScale = Definition.BuildScale();
		const FVector PartScale(BuildScale, HeightScale, BuildScale);
		BasePose->SetRelativeScale3D(PartScale);
		if (HairActor && HairActor->GetSkeletalMeshComponent())
		{
			HairActor->GetSkeletalMeshComponent()->SetRelativeScale3D(PartScale);
		}
		if (FaceActor && FaceActor->GetSkeletalMeshComponent())
		{
			FaceActor->GetSkeletalMeshComponent()->SetRelativeScale3D(PartScale);
		}
		if (KwonActor && KwonActor->GetSkeletalMeshComponent())
		{
			KwonActor->GetSkeletalMeshComponent()->SetRelativeScale3D(PartScale);
		}

		UE_LOG(LogTemp, Log,
			TEXT("[LingXuJie] SELECT: char spawn name=%s sex=%d hair=%d face=%d weapon=%d at (%.2f,%.2f,%.2f) yaw=%.1f camera=%s scale=(%.3f,%.3f,%.3f) weapons=%d follower=%d"),
			*Definition.Name, Sex, Hair, Face, Weapon, Spot.X, Spot.Y, Spot.Z, FacingYaw,
			bCameraFound ? TEXT("facing") : TEXT("fallback"), BuildScale, HeightScale, BuildScale,
			StaticWeapons, KwonActor ? 1 : 0);

		// Feet on the floor: skeletal bounds are only valid after the first pose tick, so lift
		// the whole assembly on a 0.3 s timer (the same mechanism as the creation preview).
		TWeakObjectPtr<UWorld> WeakWorld(World);
		const float FloorZ = Spot.Z;
		FTimerHandle LiftHandle;
		World->GetTimerManager().SetTimer(LiftHandle, FTimerDelegate::CreateLambda(
			[WeakWorld, FloorZ]()
			{
				UWorld* LiveWorld = WeakWorld.Get();
				if (!LiveWorld)
				{
					return;
				}
				ASkeletalMeshActor* BaseBody = FindSelectCharBase(LiveWorld);
				if (!BaseBody)
				{
					return;
				}
				FVector Origin, Extent;
				PreviewBaseBounds(BaseBody, Origin, Extent);
				const float FeetZ = Origin.Z - Extent.Z;
				const float Lift = FloorZ - FeetZ;
				if (FMath::Abs(Lift) > 0.1f)
				{
					for (TActorIterator<AActor> It(LiveWorld); It; ++It)
					{
						if (IsSelectCharActor(*It))
						{
							It->AddActorWorldOffset(FVector(0.f, 0.f, Lift), false, nullptr,
								ETeleportType::TeleportPhysics);
						}
					}
				}
				UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: char feet z=%.2f lift=%+.2f"),
					FeetZ + Lift, Lift);
			}), 0.3f, false);
	}
}

// A scene with no player pawn. bStartPlayersAsSpectators is protected, so each derived constructor sets
// its own - a free helper cannot reach it.
ALXJLoginGameMode::ALXJLoginGameMode()
{
	DefaultPawnClass = nullptr;
	bStartPlayersAsSpectators = true;
	PrimaryActorTick.bCanEverTick = true;
	// LXJ-523: the original login panel is UMG (ULXJLoginWidget), not the old Canvas HUD. Keep the
	// engine's empty AHUD rather than nullptr (see ALXJCharMakeGameMode for the spawn warning).
	HUDClass = AHUD::StaticClass();
}

void ALXJLoginGameMode::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	UWorld* World = GetWorld();
	APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
	if (!PC)
	{
		return;
	}

	EnsureFrontEndUiInput(PC);

	if (!LoginPrompt)
	{
		LoginPrompt = CreateWidget<ULXJLoginWidget>(PC, ULXJLoginWidget::StaticClass());
		if (LoginPrompt)
		{
			LoginPrompt->AddToPlayerScreen(10);
		}
	}

	// Preserve the old HUD's Enter route (LXJ-494/497): Enter on the login screen opens character creation.
	const bool bDown = PC->IsInputKeyDown(EKeys::Enter);
	if (bDown && !GLoginEnterHeld)
	{
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: enter -> character creation"));
		if (ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(World))
		{
			Flow->StartCharMake();
		}
	}
	GLoginEnterHeld = bDown;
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
	// LXJ-595: the preview stands at (3625,-1895,0) in the open aisle of the RIGHT inn room (floor01),
	// clear of the stool/table cluster, and the camera pitch was deepened to bring the foreground
	// Fence27 railing up into the bottom of the frame. The shot was
	// solved in the 16:10 projection of reference 07 from five scene landmarks: pillar base seam
	// (3518.9,-2025.3,40)->(275,560), table21 barrel base->(1012,372), table20 teapot base->
	// (1338,530), table21 far/near-left top corners->(856,377)/(1016,427), RMS 9.24 px. The solved
	// camera is (3429.81,-1474.86,167.02), yaw -66.37, pitch -7.34, FOV 44.39. CharacterYaw
	// -156.35 keeps the same facing relative to the camera as LXJ-589's -152.5 with yaw -62.5.
	if (APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr)
	{
		if (ALXJCharMakePawn* Pawn = Cast<ALXJCharMakePawn>(PC->GetPawn()))
		{
			Pawn->OrbitYaw = -69.04f;
			Pawn->OrbitPitch = -8.724f;
			Pawn->Distance = 260.f;
			Pawn->TargetHeight = 88.f;
			Pawn->SetCharacterYaw(-156.35f);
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

		// LXJ-509/LXJ-513: one static mesh component per static weapon row on each sex base, attached to
		// the client's ShowWeapon bone with relative identity (no extra offset). ApplyAppearance's
		// SetPreviewWeaponVisible shows only the active sex's selected row.
		for (const FPreviewWeaponComponent& Entry : PREVIEW_WEAPON_COMPONENTS)
		{
			const TCHAR* MeshPath = Entry.Mesh[Sex];
			UStaticMesh* WeaponMesh = LoadObject<UStaticMesh>(nullptr, MeshPath);
			if (!WeaponMesh)
			{
				UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] CHARMAKE: weapon mesh missing (%s)"), MeshPath);
				continue;
			}
			UStaticMeshComponent* Weapon = NewObject<UStaticMeshComponent>(Base, FName(Entry.Name));
			Weapon->SetStaticMesh(WeaponMesh);
			Weapon->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Weapon->SetGenerateOverlapEvents(false);
			Weapon->SetCanEverAffectNavigation(false);
			Base->AddInstanceComponent(Weapon);
			Weapon->RegisterComponent();
			Weapon->AttachToComponent(BasePose, FAttachmentTransformRules::KeepRelativeTransform, Entry.Bone);
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: weapon sex %d row %d %s attached to %s"),
				Sex, Entry.Row, *WeaponMesh->GetName(), Entry.Bone);
		}

		// 拳 (row 1): skinned pair weighted to Bip01 R/L Forearm on the character rig -> Leader Pose follower.
		if (ASkeletalMeshActor* Kwon = SpawnPart(World, PREVIEW_WEAPON_KWON_MESHES[Sex], SpawnLocation, SpawnRotation,
			BasePose, nullptr))
		{
			Kwon->Tags.Add(FName(*FString::Printf(TEXT("%s%d"), PREVIEW_WEAPON_TAG, PREVIEW_WEAPON_KWON_ROW)));
			Kwon->Tags.Add(FName(PREVIEW_SEX_TAGS[Sex]));
			Kwon->SetActorHiddenInGame(true);
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: weapon sex %d row %d %s leader pose follower on base"),
				Sex, PREVIEW_WEAPON_KWON_ROW, *FPaths::GetBaseFilename(PREVIEW_WEAPON_KWON_MESHES[Sex]));
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] CHARMAKE: weapon mesh missing (%s)"), PREVIEW_WEAPON_KWON_MESHES[Sex]);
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
				PreviewBaseBounds(BaseBody, Origin, Extent);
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
static void FrontEndRunCharMakeHair(const TArray<FString>& Args, UWorld* World)
{
	if (!World || Args.Num() < 1)
	{
		return;
	}
	const int32 Index = FMath::Clamp(FCString::Atoi(*Args[0]), 0, HAIR_STYLE_COUNT - 1);
	SetHairVisible(World, VisiblePreviewSex(World), Index);
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: hair %d requested"), Index);
}

static FAutoConsoleCommandWithWorldAndArgs GCharMakeHairCommand(
	TEXT("LingXuJie.CharMakeHair"),
	TEXT("Show the character-creation hair option 0..7 (debug)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&FrontEndRunCharMakeHair));

static void FrontEndRunCharMakeFace(const TArray<FString>& Args, UWorld* World)
{
	if (!World || Args.Num() < 1)
	{
		return;
	}
	const int32 Index = FMath::Clamp(FCString::Atoi(*Args[0]), 0, FACE_STYLE_COUNT - 1);
	SetFaceVisible(World, VisiblePreviewSex(World), Index);
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: face %d requested"), Index);
}

static FAutoConsoleCommandWithWorldAndArgs GCharMakeFaceCommand(
	TEXT("LingXuJie.CharMakeFace"),
	TEXT("Show the character-creation face option 0..7 (debug)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&FrontEndRunCharMakeFace));

	// LXJ-513: debug switch for the PIE weapon readback and screenshots (hair/face 0): selects a sex
	// and a weapon row through the same ApplyAppearance the panel calls, without driving UMG buttons.
	static void FrontEndRunCharMakeWeapon(const TArray<FString>& Args, UWorld* World)
	{
		if (!World || Args.Num() < 2)
		{
			return;
		}
		ALXJCharMakeGameMode* GameMode = Cast<ALXJCharMakeGameMode>(World->GetAuthGameMode());
		if (!GameMode)
		{
			return;
		}
		const int32 Sex = FMath::Clamp(FCString::Atoi(*Args[0]), 0, SEX_COUNT - 1);
		const int32 Row = FMath::Clamp(FCString::Atoi(*Args[1]), 0, 5);
		FLXJCharacterDef Def;
		Def.SetSex(static_cast<uint8>(Sex));
		Def.Weapon = static_cast<uint8>(Row);
		GameMode->ApplyAppearance(Def);
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: weapon debug -> sex %d row %d"), Sex, Row);
	}

	static FAutoConsoleCommandWithWorldAndArgs GCharMakeWeaponCommand(
		TEXT("LingXuJie.CharMakeWeapon"),
		TEXT("Show the character-creation preview for sex 0/1 with weapon row 0..5 (debug)."),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&FrontEndRunCharMakeWeapon));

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

	EnsureFrontEndUiInput(PC);

	if (!SelectPrompt)
	{
		SelectPrompt = CreateWidget<ULXJSelectWidget>(PC, ULXJSelectWidget::StaticClass());
		if (SelectPrompt)
		{
			SelectPrompt->AddToPlayerScreen(10);
		}
	}

	// LXJ-566: keep the stage on the selected roster slot. RosterRevision changes on every roster
	// command (select / delete / commit / load); the initial -1 also forces the first spawn. With an
	// empty roster SpawnSelectCharacter leaves the stage empty, exactly as before.
	ULXJFlowSubsystem* RosterFlow = ULXJFlowSubsystem::Get(World);
	const int32 RosterRevision = RosterFlow ? RosterFlow->GetRosterRevision() : 0;
	if (RosterRevision != ShownRosterRevision)
	{
		DestroySelectCharacter(World);
		SpawnSelectCharacter(World);
		ShownRosterRevision = RosterRevision;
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

// LXJ-539: PIE readback for the selected character standing on the L_CharSelect 103 inn floor
// (LXJ-540 moved the spot/camera to the inn). Writes Saved/scratch/select_char_check.txt
// (Tools/select_char_check.py executes it and prints the file).
namespace
{
	int32 RunSelectCharCheck(UWorld* World, FString& OutSummary, FString& OutReport)
	{
		int32 Failures = 0;
		auto Check = [&OutReport, &Failures](bool bCondition, const FString& Message)
		{
			if (!bCondition)
			{
				++Failures;
				OutReport += FString::Printf(TEXT("FAIL %s\n"), *Message);
			}
		};

		ULXJFlowSubsystem* Flow = World ? ULXJFlowSubsystem::Get(World) : nullptr;
		const bool bHasDef = Flow && Flow->HasCharacterDef();

		TArray<ASkeletalMeshActor*> SelectActors;
		ASkeletalMeshActor* Base = nullptr;
		ASkeletalMeshActor* HairActor = nullptr;
		ASkeletalMeshActor* FaceActor = nullptr;
		ASkeletalMeshActor* KwonActor = nullptr;
		if (World)
		{
			for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
			{
				if (!IsSelectCharActor(*It))
				{
					continue;
				}
				SelectActors.Add(*It);
				if (It->ActorHasTag(FName(SELECT_CHAR_BASE_TAG)))
				{
					Base = *It;
				}
				else if (It->ActorHasTag(FName(SELECT_CHAR_HAIR_TAG)))
				{
					HairActor = *It;
				}
				else if (It->ActorHasTag(FName(SELECT_CHAR_FACE_TAG)))
				{
					FaceActor = *It;
				}
				else if (It->ActorHasTag(FName(SELECT_CHAR_WEAPON_TAG)))
				{
					KwonActor = *It;
				}
			}
		}

		if (!bHasDef)
		{
			Check(SelectActors.Num() == 0,
				FString::Printf(TEXT("no def but %d SelectChar actor(s) exist"), SelectActors.Num()));
			OutSummary = Failures == 0
				? FString::Printf(TEXT("PASS no_def actors=%d"), SelectActors.Num())
				: FString::Printf(TEXT("FAIL failures=%d"), Failures);
			if (Failures == 0)
			{
				OutReport += TEXT("INFO no committed character; stage empty\n");
			}
			return Failures;
		}

		const FLXJCharacterDef& Def = Flow->GetCharacterDef();
		const int32 Sex = static_cast<int32>(Def.Sex) == 1 ? SEX_FEMALE : SEX_MALE;
		const int32 Hair = FMath::Clamp<int32>(Def.Hair, 0, HAIR_STYLE_COUNT - 1);
		const int32 Face = FMath::Clamp<int32>(Def.Face, 0, FACE_STYLE_COUNT - 1);
		const int32 Weapon = FMath::Clamp<int32>(Def.Weapon, 0, 5);
		const FVector Spot = SelectCharSpot();
		const float HeightScale = Def.HeightScale();
		const float BuildScale = Def.BuildScale();
		const FVector ExpectedScale(BuildScale, HeightScale, BuildScale);
		const int32 ExpectedActors = 3 + (Weapon == PREVIEW_WEAPON_KWON_ROW ? 1 : 0);
		Check(SelectActors.Num() == ExpectedActors,
			FString::Printf(TEXT("select actors %d != %d"), SelectActors.Num(), ExpectedActors));
		Check(Base != nullptr, TEXT("select base actor missing"));

		float FeetZ = 0.f;
		float Yaw = 0.f;
		int32 MaterialSlots = 0;
		int32 MaterialOk = 0;
		USkeletalMeshComponent* BasePose = Base ? Base->GetSkeletalMeshComponent() : nullptr;

		auto CheckScale = [&Check, &ExpectedScale](const TCHAR* Label, const USkeletalMeshComponent* Component)
		{
			if (!Component)
			{
				return;
			}
			const FVector Scale = Component->GetRelativeScale3D();
			Check(Scale.Equals(ExpectedScale, 1e-3f),
				FString::Printf(TEXT("%s scale %s != %s"), Label, *Scale.ToString(),
					*ExpectedScale.ToString()));
		};

		if (BasePose)
		{
			USkeletalMesh* ExpectedBase = LoadObject<USkeletalMesh>(nullptr, PART_BASE_MESHES[Sex]);
			Check(BasePose->GetSkeletalMeshAsset() == ExpectedBase,
				FString::Printf(TEXT("base mesh %s != %s"), *GetNameSafe(BasePose->GetSkeletalMeshAsset()),
					*GetNameSafe(ExpectedBase)));
			UAnimSequence* ExpectedClip = LoadObject<UAnimSequence>(nullptr, PART_BASE_DEFAULT_CLIPS[Sex]);
			UAnimSingleNodeInstance* Node = BasePose->GetSingleNodeInstance();
			UAnimationAsset* Playing = Node ? Node->GetAnimationAsset() : nullptr;
			Check(ExpectedClip != nullptr && Playing == ExpectedClip,
				FString::Printf(TEXT("base clip %s != %s"), *GetNameSafe(Playing),
					*GetNameSafe(ExpectedClip)));
			Check(BasePose->IsPlaying(), TEXT("base clip is not playing"));
			CheckScale(TEXT("base"), BasePose);
			const FVector Location = Base->GetActorLocation();
			Yaw = FMath::Fmod(Base->GetActorRotation().Yaw + 360.f, 360.f);
			Check(FMath::Abs(Location.X - Spot.X) <= 0.5f && FMath::Abs(Location.Y - Spot.Y) <= 0.5f,
				FString::Printf(TEXT("base location (%.2f,%.2f) != inn spot (%.2f,%.2f)"),
					Location.X, Location.Y, Spot.X, Spot.Y));
			FVector Origin, Extent;
			PreviewBaseBounds(Base, Origin, Extent);
			FeetZ = Origin.Z - Extent.Z;
			// The 0.3 s lift lands the feet on the floor (log "SELECT: char feet z=0.00"); the idle
			// clip's pose bounds sway about +/-0.9 cm afterwards (measured -0.57..+0.32 over two
			// seconds), so the live readback allows 1.5 cm.
			Check(FMath::Abs(FeetZ - Spot.Z) <= 1.5f,
				FString::Printf(TEXT("base feet z %.2f != inn floor %.2f (tol 1.5)"), FeetZ, Spot.Z));
			FVector CameraLocation = FVector::ZeroVector;
			if (FindSelectCameraLocation(World, CameraLocation))
			{
				const FVector ToCamera(CameraLocation.X - Location.X, CameraLocation.Y - Location.Y, 0.f);
				const float YawRad = FMath::DegreesToRadians(Yaw);
				const FVector VisualForward(FMath::Sin(YawRad), -FMath::Cos(YawRad), 0.f);
				const float Dot = ToCamera.IsNearlyZero(1.f)
					? 0.f : FVector::DotProduct(VisualForward, ToCamera.GetSafeNormal());
				Check(Dot > 0.99f,
					FString::Printf(TEXT("base facing dot %.4f <= 0.99 (yaw %.1f)"), Dot, Yaw));
			}
			else
			{
				Check(false, TEXT("select camera actor not found for the facing check"));
			}
		}

		if (HairActor && HairActor->GetSkeletalMeshComponent() && BasePose)
		{
			USkeletalMeshComponent* Component = HairActor->GetSkeletalMeshComponent();
			USkeletalMesh* Expected = LoadObject<USkeletalMesh>(nullptr, PART_HAIR_MESHES[Sex][Hair]);
			Check(Component->GetSkeletalMeshAsset() == Expected,
				FString::Printf(TEXT("hair mesh %s != %s"), *GetNameSafe(Component->GetSkeletalMeshAsset()),
					*GetNameSafe(Expected)));
			Check(Component->LeaderPoseComponent.Get() == BasePose, TEXT("hair leader pose != base"));
			CheckScale(TEXT("hair"), Component);
			Check(!HairActor->IsHidden(), TEXT("hair actor hidden"));
		}
		else
		{
			Check(false, TEXT("hair follower actor missing"));
		}

		if (FaceActor && FaceActor->GetSkeletalMeshComponent() && BasePose)
		{
			USkeletalMeshComponent* Component = FaceActor->GetSkeletalMeshComponent();
			USkeletalMesh* Expected = LoadObject<USkeletalMesh>(nullptr, PART_FACE_MESHES[Sex][Face]);
			Check(Component->GetSkeletalMeshAsset() == Expected,
				FString::Printf(TEXT("face mesh %s != %s"), *GetNameSafe(Component->GetSkeletalMeshAsset()),
					*GetNameSafe(Expected)));
			Check(Component->LeaderPoseComponent.Get() == BasePose, TEXT("face leader pose != base"));
			CheckScale(TEXT("face"), Component);
			Check(!FaceActor->IsHidden(), TEXT("face actor hidden"));
		}
		else
		{
			Check(false, TEXT("face follower actor missing"));
		}

		if (Weapon == PREVIEW_WEAPON_KWON_ROW)
		{
			if (KwonActor && KwonActor->GetSkeletalMeshComponent() && BasePose)
			{
				USkeletalMeshComponent* Component = KwonActor->GetSkeletalMeshComponent();
				USkeletalMesh* Expected = LoadObject<USkeletalMesh>(nullptr, PREVIEW_WEAPON_KWON_MESHES[Sex]);
				Check(Component->GetSkeletalMeshAsset() == Expected,
					FString::Printf(TEXT("kwon mesh %s != %s"),
						*GetNameSafe(Component->GetSkeletalMeshAsset()), *GetNameSafe(Expected)));
				Check(Component->LeaderPoseComponent.Get() == BasePose, TEXT("kwon leader pose != base"));
				CheckScale(TEXT("kwon"), Component);
				Check(!KwonActor->IsHidden(), TEXT("kwon actor hidden"));
			}
			else
			{
				Check(false, TEXT("kwon follower actor missing"));
			}
		}
		else
		{
			Check(KwonActor == nullptr, TEXT("kwon follower exists for a non-kwon weapon row"));
		}

		// Static weapon components on the base: exactly the entries of the selected row.
		int32 ExpectedStatic = 0;
		TArray<UStaticMeshComponent*> StaticComponents;
		if (Base)
		{
			Base->GetComponents<UStaticMeshComponent>(StaticComponents);
		}
		for (const FPreviewWeaponComponent& Entry : PREVIEW_WEAPON_COMPONENTS)
		{
			if (Entry.Row != Weapon)
			{
				continue;
			}
			++ExpectedStatic;
			UStaticMeshComponent* Match = nullptr;
			for (UStaticMeshComponent* Component : StaticComponents)
			{
				if (Component && Component->GetFName() == FName(Entry.Name))
				{
					Match = Component;
					break;
				}
			}
			if (!Match)
			{
				Check(false, FString::Printf(TEXT("weapon component %s missing"), Entry.Name));
				continue;
			}
			UStaticMesh* ExpectedMesh = LoadObject<UStaticMesh>(nullptr, Entry.Mesh[Sex]);
			Check(Match->GetStaticMesh() == ExpectedMesh,
				FString::Printf(TEXT("weapon %s mesh %s != %s"), Entry.Name,
					*GetNameSafe(Match->GetStaticMesh()), *GetNameSafe(ExpectedMesh)));
			Check(Match->IsVisible(), FString::Printf(TEXT("weapon component %s not visible"), Entry.Name));
			Check(Match->GetAttachParent() == BasePose && Match->GetAttachSocketName() == FName(Entry.Bone),
				FString::Printf(TEXT("weapon component %s not attached to base %s"), Entry.Name, Entry.Bone));
		}
		Check(StaticComponents.Num() == ExpectedStatic,
			FString::Printf(TEXT("static weapon components %d != %d"), StaticComponents.Num(), ExpectedStatic));

		// LXJ-540: the fixed map-103 inn is lit by the project daylight, so the character keeps its
		// normal lit M_Char_* materials (the LXJ-539 97-scene baked MID override is retired). Every
		// slot must resolve to a real material and none may be the retired 97 baked master.
		auto CheckLitMaterials = [&Check, &MaterialSlots, &MaterialOk](
			UMeshComponent* Component, const TCHAR* Label)
		{
			if (!Component)
			{
				Check(false, FString::Printf(TEXT("%s component missing for material check"), Label));
				return;
			}
			const int32 Slots = Component->GetNumMaterials();
			for (int32 Slot = 0; Slot < Slots; ++Slot)
			{
				++MaterialSlots;
				UMaterialInterface* Material = Component->GetMaterial(Slot);
				if (!Material)
				{
					Check(false, FString::Printf(TEXT("%s slot %d has no material"), Label, Slot));
					continue;
				}
				Check(!Material->GetPathName().Contains(TEXT("M_LZ_97_OBJ_Baked")),
					FString::Printf(TEXT("%s slot %d still uses the retired 97 baked master"), Label, Slot));
				++MaterialOk;
			}
		};
		CheckLitMaterials(BasePose, TEXT("base"));
		if (HairActor && HairActor->GetSkeletalMeshComponent())
		{
			CheckLitMaterials(HairActor->GetSkeletalMeshComponent(), TEXT("hair"));
		}
		if (FaceActor && FaceActor->GetSkeletalMeshComponent())
		{
			CheckLitMaterials(FaceActor->GetSkeletalMeshComponent(), TEXT("face"));
		}
		if (KwonActor && KwonActor->GetSkeletalMeshComponent())
		{
			CheckLitMaterials(KwonActor->GetSkeletalMeshComponent(), TEXT("kwon"));
		}
		for (UStaticMeshComponent* Component : StaticComponents)
		{
			CheckLitMaterials(Component, *FString::Printf(TEXT("weapon %s"), *Component->GetName()));
		}

		OutSummary = Failures == 0
			? FString::Printf(
				TEXT("PASS actors=%d name=%s sex=%d hair=%d face=%d weapon=%d clip=stand_default feet=%.2f yaw=%.1f scale=(%.3f,%.3f,%.3f) materials=%d/%d"),
				SelectActors.Num(), *Def.Name, Sex, Hair, Face, Weapon, FeetZ, Yaw,
				BuildScale, HeightScale, BuildScale, MaterialOk, MaterialSlots)
			: FString::Printf(TEXT("FAIL failures=%d actors=%d"), Failures, SelectActors.Num());
		if (Failures == 0)
		{
			OutReport += FString::Printf(
				TEXT("INFO def %s; inn spot (3160,-1880,0); %d select actor(s); base/hair/face/weapon meshes, LeaderPose, clip, scale, feet, facing, %d/%d lit material slot(s)\n"),
				*Def.ToLogString(), SelectActors.Num(), MaterialOk, MaterialSlots);
		}
		return Failures;
	}

	static void FrontEndRunSelectCharCheck(UWorld* World)
	{
		FString Summary;
		FString Report;
		const int32 Failures = RunSelectCharCheck(World, Summary, Report);
		const FString Text = FString::Printf(TEXT("SELECT_CHAR: %s\n%s"), *Summary, *Report);
		const FString Path = FPaths::ProjectSavedDir() / TEXT("scratch/select_char_check.txt");
		FFileHelper::SaveStringToFile(Text, *Path, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
		FString Flat = Text;
		Flat.ReplaceInline(TEXT("\n"), TEXT(" | "));
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] %s"), *Flat);
		(void)Failures;
	}

	static FAutoConsoleCommandWithWorld GSelectCharCheckCommand(
		TEXT("LingXuJie.SelectCharCheck"),
		TEXT("Verify the selected character on the L_CharSelect 103 inn floor in PIE (debug check)."),
		FConsoleCommandWithWorldDelegate::CreateStatic(&FrontEndRunSelectCharCheck));
}
