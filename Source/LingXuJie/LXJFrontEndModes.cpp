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
#include "GameFramework/PlayerInput.h"
#include "GameFramework/HUD.h"
#include "Animation/SkeletalMeshActor.h"
#include "LXJCharacter.h"
#include "LXJCharMakeController.h"
#include "LXJCharMakePawn.h"
#include "LXJCreationPreviewActor.h"
#include "LXJCharMakeTable.h"
#include "LXJCharacterDef.h"
#include "LXJFlowSubsystem.h"
#include "LXJLoginWidget.h"
#include "LXJSelectWidget.h"
#include "TimerManager.h"
#include "InputCoreTypes.h"
#include "HAL/IConsoleManager.h"
#include "Misc/FileHelper.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

namespace
{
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
	// LXJ-597: the seated people in the hall are the committed roster itself, one actor assembly per
	// occupied character slot. The five seats below are fixed stage furniture positions; they no
	// longer carry fake character definitions, hair/face ids or clips. An empty roster leaves the
	// seats empty. The old single standing SelectChar actor was the pre-LXJ-596 placeholder and is
	// now only cleaned up, never spawned.
	const TCHAR* SELECT_GUEST_TAG = TEXT("SelectGuest");          // any seated character actor
	const TCHAR* SELECT_GUEST_BASE_TAG = TEXT("SelectGuestBase"); // only the body of a seated character
	const TCHAR* SELECT_SEAT_CLIP_PREFIX = TEXT("SelectSeat");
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
		return Actor && (Actor->ActorHasTag(FName(SELECT_CHAR_TAG))
			|| Actor->ActorHasTag(FName(SELECT_GUEST_TAG)));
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

	struct FSelectSeatSpec
	{
		FVector Seat;       // fixed stage position in the 103 inn hall (floor x/y)
		FVector LookAt;     // table centre, ignored when bFaceCamera is true
		float SeatTopZ;     // 50.85 for the blue-cloth stools; 0 for the centre floor seat
		bool bFaceCamera;   // centre blue-clad guest faces the selection camera
		bool bStanding;     // LXJ-603: the fifth standpoint is a standing place (m302/w302)
		// LXJ-770: the client's SelN family for this standpoint, as man.chx / woman.chx slot numbers
		// (slot i -> mNNN.anm / wNNN.anm; slot 121 is null.anm in the fixed pak).  The same-engine
		// reference client (luna-plus CharSelect.cpp + old Motion.h) defines per standpoint:
		// Before = idle loop on arrival, After = one-shot when this character is selected,
		// AfterStop = selected base loop (a standing pose), Back = one-shot when deselected.
		// Numbers: standpoints 1..4 = 290/294/298/302, standpoint 5 = 37/42/2/40.
		const TCHAR* BeforeMotion;
		const TCHAR* AfterMotion;
		const TCHAR* AfterStopMotion;
		const TCHAR* BackMotion;
		float MaleYawOffset;   // per-clip forward correction measured on the posed skeleton
		float FemaleYawOffset;
	};

	/** LXJ-770: asset path of one Sel motion clip on the sex's creation skeleton (SeatedMalem290 ...). */
	FString SelectSeatClipPath(int32 Sex, const TCHAR* Motion)
	{
		const TCHAR* Prefix = Sex == SEX_FEMALE ? TEXT("SeatedFemalew") : TEXT("SeatedMalem");
		return FString::Printf(TEXT("/Game/Moxiang/Skeletal/Seated/AnimCN/%s%s.%s%s"),
			Prefix, Motion, Prefix, Motion);
	}

	// LXJ-597/602/603/604: the 103.stm left room contains six blue-cloth stools. Box66685/66680/66677
	// are the three occupied stools in reference 05, the blue robed man sits in the aisle between
	// the tables, and Box66684/66686 stay empty. LXJ-604: owner's original 5-character screenshot
	// ("原作的5个角色时是这样的") + the old client's Sel1..Sel5 Before/After/Afterstop/Back
	// families in the research copy of Motion.h (290/294/298/302 and 37/42/2/40) show that the
	// five standpoints are, in compact roster order (matching the five reference list rows):
	//   seat0 row1 left-far stool   -> m290/w290 (+98.9) upright sit, one arm reaching to the table (LXJ-606 fit 183.5deg)
	//   seat1 row2 left-near stool  -> m294/w294 (-7.9) elbows out, hands hanging, facing camera turned screen-right (LXJ-606 fit -175.0deg)
	//   seat2 row3 right-near stool -> m298/w298 (+168.7) sit with one hand on the table (owner confirmed; LXJ-606 fit 192.0deg)
	//   seat3 row4 far-right pillar -> m302/w302 standing, arms folded at the chest, NO stool, turned ~25deg screen-left (LXJ-605; LXJ-606 fit 132.0deg, delta within noise)
	//                                 (owner: "最右边的...都没凳子他是怎么能坐的"; original 5-man
	//                                 shot has him standing in front of the big pillar)
	//   seat4 row5 centre aisle     -> m257/w257 (0) cross-legged floor sit, upright with hands on the knees
	//                                  (LXJ-784: the family is the fixed source's only complete Sel-like
	//                                  4-clip chain for the floor sit: Before m257/w257 (loop, 65/60
	//                                  frames) -> After m258/w258 (sit -> stand) -> AfterStop m001/w001
	//                                  (default standing idle loop, 60 frames) -> Back m256/w256 (stand ->
	//                                  sit).  Pose-continuity measured on all_male/all_female.gltf:
	//                                  w257->w258 0.00 deg, w258->w001 0.02 deg (0.00 cm), w001->w256
	//                                  0.02 deg, w256->w257 0.00 deg; male 0.02 / 0.29 / 0.29 / 0.02 deg
	//                                  (0.12 cm root offset).  Earlier picks m037/w037 (37/38/39 family:
	//                                  bowed head, hands together in the lap) and m041/w041 (40/41/42
	//                                  family: one knee raised, one hand on the floor) are other sits;
	//                                  the LUNA Motion.h numbers 37/42/2/40 are LUNA's own and do not
	//                                  chain in CN2025 data (m258->m002 27.5 deg, w258->w002 41.7 deg).
	//                                  Pose match against reference 05/orig5 seat4 landmarks (true
	//                                  camera, LXJ-784): m257 rms 9.4 px vs m037 10.7, m041 12.2; hands
	//                                  63 cm apart on the knees (m037 25 cm folded, m041 81 cm).)
	// With fewer than five characters the standing standpoint is not used, matching reference 05/06
	// where the fourth list row is blank and the centre floor sitter is present.
	// LXJ-770: the Before motion is only the unselected idle loop.  Selecting a list row plays the
	// standpoint's After transition (m291/m295/m299/m303/m258) once and then loops the AfterStop
	// standing pose (m292/m296/m300/m304/m001), deselecting plays Back (m293/m297/m301/m305/m256)
	// once and returns to Before; reference 06 (row 5 selected) shows the centre floor sitter
	// standing compared with 05.  Verified on the fixed pak with the native ANM decoder (LXJ-770):
	// Before = 150-frame 30 fps loops (seat4 65 frames / 2.17 s male, 60 frames / 2.0 s female),
	// After = m258/w258 (2.17 s / 2.0 s), AfterStop = m001/w001 (default standing idle, 60 frames
	// 2.0 s, 0.01 deg self-loop), Back = m256/w256 (2.17 s / 2.0 s).
	// LXJ-784: seat4's Before is m257/w257 (m041/m037 were wrong picks, see above); the After and
	// Back clips are m258/w258 and m256/w256 (not m042/m040, not m002 as AfterStop).
	// LXJ-606 fitted the seat yaws with a projection model that assumed C=(1920,-1013,420), HFOV 50
	// deg and a 1440x900 frame; LXJ-784 solved the real select camera from orig5_1440x900.png against
	// the fixed-source 103 geometry (PnP, 315/512 inliers, median reprojection ~0.4-1 px): eye
	// (1857.5,-935.3,359.9), yaw -68.33, pitch -15.00, vertical FOV 28.92 deg (HFOV 44.95 at the
	// 1434x894 client, 44.84 at 16:10).  With that true camera the LXJ-606 2D-similarity fit was
	// re-run (same landmarks, x-3 / y-30 from LXJ604_orig5_full to the orig5 content): absolute yaws
	// seat0 186.7, seat1 186.2 (= -173.8), seat2 194.0, seat3 138.5, seat4 195.3 (seat4 clip m257);
	// the offsets below are those fits minus the code's base yaw at the new camera location
	// (FacingYawToward to SelectSceneCamera: seat1 -163.99, seat3 -143.10, seat4 -161.00; stools
	// seat0 84.64 / seat2 23.26 to their LookAt).  A single still cannot identify the loop phase
	// (leave-one-out frame spans cover most of the cycle), so no phase offset is hard-coded.
	// seat4 world spot: the free 3D fit of m257 under the true camera gives (2240,-1960) (the old
	// (2200,-1930) sat ~44 px off the reference landmarks at RMS; (2240,-1960) gives RMS 9.5 px).
	// LXJ-785 (contact-constrained refit, Tools/fit_select_seats.py): the five seats were checked
	// against the fixed-source 103 furniture (Tools/audit_stage_contacts.py, preflight gate 6) and
	// re-fitted with objective = direct orig5 landmark residual (body scale 0.85-1.15 free; NOT
	// similarity-aligned - a 2D shift-invariant residual cancels position moves, which is why the
	// LXJ-784 yaw-only fits left seat0/seat2 ~15-25 px off) + rigid penetration penalty + butt-on-
	// stool anchor, closed on all frames (cutting-plane scan).  Stool seats are anchored by the
	// cushion contact patch (R4: >= 20 slab verts over the stool hull, centroid >= 1 cm inside),
	// not by the actor root (the pose offsets the pelvis up to 14 cm from the root):
	//  - seat0: (1956,-1859) -> (1969.4,-1877.2), yaws male 186.74 (off 97.5) / female 185.03
	//    (off 95.8); direct RMS 27.68 -> 12.23 px.  The old stool-centre spot drew the sitter ~20 px
	//    left-down of orig5 with the right hand hanging off the tabletop corner.
	//  - seat1: (2079,-1707) -> (2079.5,-1696.3), yaws male -174.19 (off -10.5) / female -173.79
	//    (off -10.0): the stool centre put the m294 right hand 8.5 cm inside the table apron (the
	//    LXJ-784 issue) and the w297 sit-down sweep 8.6 cm through it; direct RMS 16.49 -> 15.11 px;
	//    the right hand now rests on the 87 cm tabletop edge (1.8 cm settle, REST_TOL 3.5).
	//  - seat2: (2274,-1699) -> (2270,-1700.4), yaws male 196.3 (off 171.1) / female 194.0
	//    (off 168.8); direct RMS 21.73 -> 20.17 px (the back-to-camera sitter sat ~10 px right;
	//    y -1700.4 gives 1 cm margin to the m301 Back sweep peak).
	//  - seat3: old (2322,-1554) yaw 138.5 put the male knee 6.1 cm and the female (old unfitted
	//    offset 35.6 = abs yaw -107.5, an LXJ-605/606 leftover) 14.2 cm into the 103 column; new
	//    (2306.5,-1548.6) yaws male/female 162.0 (off 305.8) - facing 161.4 deg, square to the
	//    column west face (outward normal 160.1 deg, back toward the pillar; the orig5 foot-to-toe
	//    direction points further screen-left than the old 141 deg yaw); all frames clean.
	//  - seat4: unchanged (2240,-1960), direct RMS 9.66 px; the floor-sit hands rest on the knees.
	// Root offsets from the skinned mesh bounds (measured on the exported seated_*.gltf): the stool
	// sits m290/m294/m298 bottom out at 0.939-0.941 m below the actor root (w290/w294/w298 at
	// 0.962/0.953/0.967 m) and the standing m302/w302 soles at 0.941 / 0.963 m -> the same actor Z,
	// (Sex == SEX_FEMALE ? 95.9 : 94.1) * HeightScale, puts the sitting feet on the floor plane
	// (0.046 cm) and stands m302/w302 on it (LXJ-785; the old 50.85+8+34.2H = 93.05 sank the
	// sitting feet 1.0-3.7 cm below the floor).  The AfterStop standing-on-stool clips m292/m300
	// (soles 0.425/0.434 m below the root) and w292/w300 (0.453/0.459 m) land on the 103 blue
	// stool cloth top (50.85, board 50.48) at 50.0-51.6 cm, i.e. resting on the cushion.  The
	// floor sit m257/w257 bottoms are 1.013 m (male) / 1.115 m (female) -> ActorZ 101.3 / 111.5.
	// The standing AfterStop m001/w001 bottoms are 1.001 m (male) / 1.022 m (female): the male
	// stands 1.2-1.5 cm above the floor, the female 9.3 cm — that root difference is in the
	// fixed-source clips themselves (w258 end and w001 share the same root), not a placement
	// choice.  Tools/audit_stage_contacts.py checks all of this against the 103 geometry.
	const FSelectSeatSpec SELECT_SEAT_SPECS[] = {
		{ FVector(1969.4f, -1877.2f, 0.f), FVector(2180.f, -1880.f, 0.f), 50.85f, false, false,
		TEXT("290"), TEXT("291"), TEXT("292"), TEXT("293"), 97.5f, 95.8f },
		{ FVector(2079.5f, -1696.3f, 0.f), FVector(1857.5f, -935.3f, 359.9f), 50.85f, true, false,
		TEXT("294"), TEXT("295"), TEXT("296"), TEXT("297"), -10.5f, -10.0f },
		{ FVector(2270.f, -1700.4f, 0.f), FVector(2323.f, -1813.f, 0.f), 50.85f, false, false,
		TEXT("298"), TEXT("299"), TEXT("300"), TEXT("301"), 171.1f, 168.8f },
		{ FVector(2306.5f, -1548.6f, 0.f), FVector(1857.5f, -935.3f, 359.9f), 0.f, true, true,
		TEXT("302"), TEXT("303"), TEXT("304"), TEXT("305"), 305.8f, 305.8f },
		{ FVector(2240.f, -1960.f, 0.f), FVector(1857.5f, -935.3f, 359.9f), 0.f, true, false,
		TEXT("257"), TEXT("258"), TEXT("001"), TEXT("256"), -3.4f, -3.4f },
	};

	/** LXJ-597/602/785: actor Z so the clip's soles (or floor-sit body) rest on the real surface.
	 *  - standing m302/w302 and the stool sits m290/m294/m298 (w 同号) both put their soles
	 *    94.1 cm (male) / 95.9 cm (female) below the actor root (LXJ-604/785) -> ActorZ =
	 *    (Female ? 95.9 : 94.1) * HeightScale: sitting feet rest on the floor plane, standing
	 *    feet rest on it, and the AfterStop standing-on-stool clips m292/m300 (w292/w300, soles
	 *    0.425-0.459 m) land on the 50.85 cm stool cushion.  No per-seat formula is needed.
	 *  - the centre floor sit m257/w257 (LXJ-784) is cross-legged: mesh bottom 1.013 m (male) /
	 *    1.115 m (female) below the root -> 101.3 / 111.5.
	 *  Height scaling is limited to 0.9..1.1. */
	float SelectSeatActorZ(const FSelectSeatSpec& Spec, float HeightScale, int32 Sex)
	{
		if (Spec.SeatTopZ <= 1.f && !Spec.bStanding)
		{
			// LXJ-784: floor sit m257/w257 mesh bottom below the actor root (1.013 / 1.115 m).
			return (Sex == SEX_FEMALE ? 111.5f : 101.3f) * HeightScale;
		}
		// LXJ-785: standing on the floor (m302/w302) and sitting on a stool share the sole root.
		return (Sex == SEX_FEMALE ? 95.9f : 94.1f) * HeightScale;
	}

	FName SelectSeatTag(int32 SeatIndex, const TCHAR* Part)
	{
		return FName(*FString::Printf(TEXT("%s_%d_%s"), SELECT_SEAT_CLIP_PREFIX, SeatIndex, Part));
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

	/** LXJ-770: play one Sel clip on a seat base actor with the single-node animation the rest of this
	 *  file uses.  bLoop=false plays the one-shot transition once and holds its last pose until the
	 *  state machine switches to the base loop (the reference client's ChangeBaseMotion). */
	bool PlaySelectSeatClip(ASkeletalMeshActor* Base, const FString& ClipPath, bool bLoop, float& OutLength)
	{
		OutLength = 0.f;
		USkeletalMeshComponent* Component = Base ? Base->GetSkeletalMeshComponent() : nullptr;
		if (!Component)
		{
			return false;
		}
		UAnimSequence* Clip = LoadObject<UAnimSequence>(nullptr, *ClipPath);
		if (!Clip)
		{
			UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] SELECT: seat clip missing (%s)"), *ClipPath);
			return false;
		}
		Component->SetAnimationMode(EAnimationMode::AnimationSingleNode);
		Component->SetAnimation(Clip);
		Component->Play(bLoop);
		OutLength = Clip->GetPlayLength();
		return true;
	}

	/** LXJ-770: roster content signature (everything except the selected index).  The stage actors are
	 *  rebuilt only when this changes (create / delete / commit / load); a selection-only change drives
	 *  the SelN transitions on the existing actors instead. */
	FString SelectRosterSignature(const ULXJFlowSubsystem* Flow)
	{
		if (!Flow)
		{
			return FString();
		}
		FString Signature = FString::Printf(TEXT("%d"), Flow->GetCharacterCount());
		for (int32 Index = 0; Index < Flow->GetCharacterCount(); ++Index)
		{
			if (const FLXJCharacterDef* Definition = Flow->GetCharacterAt(Index))
			{
				Signature += FString::Printf(TEXT("|%s,%d,%d,%d,%d,%.3f,%.3f,%d@%d"), *Definition->Name,
					static_cast<int32>(Definition->Sex), static_cast<int32>(Definition->Hair),
					static_cast<int32>(Definition->Face), static_cast<int32>(Definition->Weapon),
					Definition->Height, Definition->Build, Definition->Level,
					static_cast<int32>(Definition->Standpoint));
			}
		}
		return Signature;
	}

	/** LXJ-770: same-engine reference client CharSelect.cpp PlaySelectedMotion / PlayDeselectedMotion:
	 *  the newly selected character plays SelNAfter once and then settles into the SelNAfterstop base
	 *  loop; the previously selected one plays SelNBack once and returns to the SelNBefore loop. */
	void ApplySelectSeatTransition(TArray<FLXJSelectSeatRuntime>& Seats, int32 OldIndex, int32 NewIndex)
	{
		const int32 SeatCount = UE_ARRAY_COUNT(SELECT_SEAT_SPECS);
		for (int32 Index = 0; Index < Seats.Num() && Index < SeatCount; ++Index)
		{
			FLXJSelectSeatRuntime& Seat = Seats[Index];
			ASkeletalMeshActor* Base = Cast<ASkeletalMeshActor>(Seat.Base.Get());
			if (!Base)
			{
				continue;
			}
			const FSelectSeatSpec& Spec = SELECT_SEAT_SPECS[Index];
			if (Index == NewIndex && Index != OldIndex)
			{
				const FString Path = SelectSeatClipPath(Seat.Sex, Spec.AfterMotion);
				float Length = 0.f;
				if (PlaySelectSeatClip(Base, Path, false, Length))
				{
					Seat.State = ELXJSelectSeatAnim::After;
					Seat.TransitionRemaining = Length;
					UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: seat %d selected -> After %s (%.2fs)"),
						Index, *Path, Length);
				}
			}
			else if (Index == OldIndex && Index != NewIndex)
			{
				const FString Path = SelectSeatClipPath(Seat.Sex, Spec.BackMotion);
				float Length = 0.f;
				if (PlaySelectSeatClip(Base, Path, false, Length))
				{
					Seat.State = ELXJSelectSeatAnim::Back;
					Seat.TransitionRemaining = Length;
					UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: seat %d deselected -> Back %s (%.2fs)"),
						Index, *Path, Length);
				}
			}
		}
	}

	/** LXJ-770: finish the one-shot SelNAfter / SelNBack clips and enter their base loop. */
	void AdvanceSelectSeatTransitions(TArray<FLXJSelectSeatRuntime>& Seats, float DeltaSeconds)
	{
		const int32 SeatCount = UE_ARRAY_COUNT(SELECT_SEAT_SPECS);
		for (int32 Index = 0; Index < Seats.Num() && Index < SeatCount; ++Index)
		{
			FLXJSelectSeatRuntime& Seat = Seats[Index];
			if (Seat.State != ELXJSelectSeatAnim::After && Seat.State != ELXJSelectSeatAnim::Back)
			{
				continue;
			}
			Seat.TransitionRemaining -= DeltaSeconds;
			if (Seat.TransitionRemaining > 0.f)
			{
				continue;
			}
			const bool bWasAfter = Seat.State == ELXJSelectSeatAnim::After;
			const FSelectSeatSpec& Spec = SELECT_SEAT_SPECS[Index];
			const FString Path = SelectSeatClipPath(Seat.Sex,
				bWasAfter ? Spec.AfterStopMotion : Spec.BeforeMotion);
			float Length = 0.f;
			if (PlaySelectSeatClip(Cast<ASkeletalMeshActor>(Seat.Base.Get()), Path, true, Length))
			{
				Seat.State = bWasAfter ? ELXJSelectSeatAnim::AfterStop : ELXJSelectSeatAnim::Before;
				UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: seat %d -> base loop %s %s"),
					Index, bWasAfter ? TEXT("AfterStop") : TEXT("Before"), *Path);
			}
			else
			{
				Seat.State = bWasAfter ? ELXJSelectSeatAnim::AfterStop : ELXJSelectSeatAnim::Before;
			}
		}
	}

	// LXJ-782: reference Process() -> GetSelectedObjectBoneCheck (PICK_TYPE_PER_BONE_OBJECT): the
	// character under the mouse is the one whose projected bones come closest to the cursor.
	constexpr float SELECT_PICK_RADIUS_PX = 34.f;

	bool PickSelectSeat(APlayerController* PC, const TArray<FLXJSelectSeatRuntime>& Seats,
		float MouseX, float MouseY, int32& OutSeat)
	{
		OutSeat = INDEX_NONE;
		if (!PC)
		{
			return false;
		}
		float BestDistanceSq = SELECT_PICK_RADIUS_PX * SELECT_PICK_RADIUS_PX;
		for (int32 SeatIndex = 0; SeatIndex < Seats.Num() && SeatIndex < static_cast<int32>(UE_ARRAY_COUNT(SELECT_SEAT_SPECS)); ++SeatIndex)
		{
			ASkeletalMeshActor* Base = Cast<ASkeletalMeshActor>(Seats[SeatIndex].Base.Get());
			USkeletalMeshComponent* Component = Base ? Base->GetSkeletalMeshComponent() : nullptr;
			if (!Component)
			{
				continue;
			}
			const int32 BoneCount = Component->GetNumBones();
			for (int32 BoneIndex = 0; BoneIndex < BoneCount; ++BoneIndex)
			{
				const FVector BoneLocation = Component->GetBoneLocation(Component->GetBoneName(BoneIndex));
				FVector2D Screen;
				if (!PC->ProjectWorldLocationToScreen(BoneLocation, Screen, false))
				{
					continue;
				}
				const float Dx = Screen.X - MouseX;
				const float Dy = Screen.Y - MouseY;
				const float DistanceSq = Dx * Dx + Dy * Dy;
				if (DistanceSq < BestDistanceSq)
				{
					BestDistanceSq = DistanceSq;
					OutSeat = SeatIndex;
				}
			}
		}
		return OutSeat != INDEX_NONE;
	}

	/** LXJ-597/770/781: spawn every occupied roster slot as a seated person in the 103 inn hall.
	 *  Called when the roster content changes (first tick, create, delete, commit, load).  Every seat
	 *  starts in the SelNBefore loop: the reference client resets m_CurSelectedPlayer = UINT_MAX and
	 *  calls ChangeBaseMotion(Motion_SelBefore) for every player on UserConn_CharacterList_Ack, so the
	 *  arrival screen has no standing/AfterStop seat (reference 05 row 1 focused and 5-character orig
	 *  shot row 5 highlighted both show every seat in its Before pose; 06 stands only after a click). */
	void SpawnSelectCharacter(UWorld* World, TArray<FLXJSelectSeatRuntime>& OutSeats)
	{
		if (!World)
		{
			return;
		}
		ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(World);
		if (!Flow || Flow->GetCharacterCount() <= 0)
		{
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: stage empty (no committed character)"));
			return;
		}
		FVector CameraLocation = FVector::ZeroVector;
		const bool bCameraFound = FindSelectCameraLocation(World, CameraLocation);
		const int32 SeatCount = UE_ARRAY_COUNT(SELECT_SEAT_SPECS);
		const int32 CharacterCount = FMath::Min(Flow->GetCharacterCount(), SeatCount);
		// LXJ-782: the runtime array is indexed by standpoint slot 0..4; a vacant standpoint keeps a
		// null Base entry so the SelN transitions skip it (reference m_pPlayer[standpoint] = NULL).
		OutSeats.Reset();
		OutSeats.SetNum(SeatCount);
		int32 SpawnedCount = 0;
		for (int32 RosterIndex = 0; RosterIndex < Flow->GetCharacterCount(); ++RosterIndex)
		{
			const FLXJCharacterDef* Definition = Flow->GetCharacterAt(RosterIndex);
			if (!Definition)
			{
				continue;
			}
			const int32 Index = FMath::Clamp<int32>(static_cast<int32>(Definition->Standpoint), 0, SeatCount - 1);
			if (OutSeats[Index].Base.IsValid())
			{
				UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] SELECT: duplicate standpoint %d for %s ignored"), Index, *Definition->Name);
				continue;
			}
			const FSelectSeatSpec& Spec = SELECT_SEAT_SPECS[Index];
			const int32 Sex = static_cast<int32>(Definition->Sex) == 1 ? SEX_FEMALE : SEX_MALE;
			const int32 Hair = FMath::Clamp<int32>(Definition->Hair, 0, HAIR_STYLE_COUNT - 1);
			const int32 Face = FMath::Clamp<int32>(Definition->Face, 0, FACE_STYLE_COUNT - 1);
			const float HeightScale = Definition->HeightScale();
			const float BuildScale = Definition->BuildScale();
			const FString ClipPath = SelectSeatClipPath(Sex, Spec.BeforeMotion);
			const float BaseYaw = Spec.bFaceCamera ? FacingYawToward(Spec.Seat,
				bCameraFound ? CameraLocation : Spec.LookAt) : FacingYawToward(Spec.Seat, Spec.LookAt);
			const float Yaw = BaseYaw + (Sex == SEX_FEMALE ? Spec.FemaleYawOffset : Spec.MaleYawOffset);
			const FRotator SpawnRotation(0.f, Yaw, MODEL_ROLL);
			const FVector Location(Spec.Seat.X, Spec.Seat.Y,
				SelectSeatActorZ(Spec, HeightScale, Sex));
			ASkeletalMeshActor* Base = SpawnPart(World, PART_BASE_MESHES[Sex], Location,
				SpawnRotation, nullptr, *ClipPath);
			if (!Base || !Base->GetSkeletalMeshComponent())
			{
				UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] SELECT: seat %d base missing (sex=%d clip=%s)"),
					Index, Sex, *ClipPath);
				continue;
			}
			Base->Tags.Add(FName(SELECT_GUEST_TAG));
			Base->Tags.Add(FName(SELECT_GUEST_BASE_TAG));
			Base->Tags.Add(SelectSeatTag(Index, TEXT("Base")));
			USkeletalMeshComponent* BasePose = Base->GetSkeletalMeshComponent();
			const FVector PartScale(BuildScale, HeightScale, BuildScale);
			BasePose->SetRelativeScale3D(PartScale);

			FLXJSelectSeatRuntime& Runtime = OutSeats[Index];
			Runtime.Base = Base;
			Runtime.Sex = Sex;
			Runtime.State = ELXJSelectSeatAnim::Before;
			Runtime.TransitionRemaining = 0.f;
			++SpawnedCount;

			ASkeletalMeshActor* HairActor = SpawnPart(World, PART_HAIR_MESHES[Sex][Hair],
				Location, SpawnRotation, BasePose, nullptr);
			if (HairActor)
			{
				HairActor->Tags.Add(FName(SELECT_GUEST_TAG));
				HairActor->Tags.Add(SelectSeatTag(Index, TEXT("Hair")));
				if (HairActor->GetSkeletalMeshComponent())
				{
					HairActor->GetSkeletalMeshComponent()->SetRelativeScale3D(PartScale);
				}
			}
			ASkeletalMeshActor* FaceActor = SpawnPart(World, PART_FACE_MESHES[Sex][Face],
				Location, SpawnRotation, BasePose, nullptr);
			if (FaceActor)
			{
				FaceActor->Tags.Add(FName(SELECT_GUEST_TAG));
				FaceActor->Tags.Add(SelectSeatTag(Index, TEXT("Face")));
				if (FaceActor->GetSkeletalMeshComponent())
				{
					FaceActor->GetSkeletalMeshComponent()->SetRelativeScale3D(PartScale);
				}
			}
			UE_LOG(LogTemp, Log,
				TEXT("[LingXuJie] SELECT: seat %d name=%s sex=%d hair=%d face=%d at (%.2f,%.2f,%.2f) yaw=%.1f scale=(%.3f,%.3f,%.3f) clip=%s state=%s"),
				Index, *Definition->Name, Sex, Hair, Face, Location.X, Location.Y, Location.Z,
				Yaw, BuildScale, HeightScale, BuildScale, *ClipPath, TEXT("Before"));
		}
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: roster seats=%d characters=%d spawned=%d camera=%s motion_selected=none"),
			SeatCount, CharacterCount, SpawnedCount, bCameraFound ? TEXT("facing") : TEXT("fallback"));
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

	// Shipping has no ExecCmds console. A dormant command-line hook lets packaging
	// verification capture the real login viewport without relying on desktop screen grabs.
	static bool bAutoShotScheduled = false;
	FString AutoShotPath;
	if (LoginPrompt && !bAutoShotScheduled &&
		FParse::Value(FCommandLine::Get(), TEXT("LXJAutoShot="), AutoShotPath))
	{
		bAutoShotScheduled = true;
		FTimerHandle AutoShotTimer;
		World->GetTimerManager().SetTimer(AutoShotTimer, FTimerDelegate::CreateLambda([AutoShotPath]()
		{
			FScreenshotRequest::RequestScreenshot(AutoShotPath, true, false);
			UE_LOG(LogTemp, Display, TEXT("[LingXuJie] AUTOSHOT requested %s"), *AutoShotPath);
		}), 2.5f, false);
	}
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

	// LXJ-770/781: the stage follows the roster content.
	//  * roster content changes (create / delete / commit / load, first tick) rebuild the actors; every
	//    seat spawns in its SelNBefore loop and nothing is motion-selected (reference
	//    CharSelect.cpp UserConn_CharacterList_Ack resets m_CurSelectedPlayer = UINT_MAX and calls
	//    ChangeBaseMotion(Motion_SelBefore) for every player);
	//  * row clicks arrive through NotifySelectRowClicked (the persisted UI selection in the flow
	//    subsystem does not drive motions on its own) and run the reference client's SelN
	//    transitions: newly selected plays SelNAfter once then SelNAfterstop; the previous one plays
	//    SelNBack once then SelNBefore (luna-plus CharSelect.cpp PlaySelectedMotion /
	//    PlayDeselectedMotion, called only from SelectPlayer on a row click).
	ULXJFlowSubsystem* RosterFlow = ULXJFlowSubsystem::Get(World);
	const FString RosterSignature = SelectRosterSignature(RosterFlow);
	if (!bSelectStageSpawned || RosterSignature != ShownRosterSignature)
	{
		DestroySelectCharacter(World);
		SeatRuntimes.Reset();
		SpawnSelectCharacter(World, SeatRuntimes);
		ShownRosterSignature = RosterSignature;
		ShownSelectedIndex = INDEX_NONE;
		PendingEnterSeat = INDEX_NONE;
		bSelectStageSpawned = true;
	}
	AdvanceSelectSeatTransitions(SeatRuntimes, DeltaSeconds);

	// LXJ-782: reference CCharSelect::Process top: the latched double-clicked character enters the
	// world as soon as its motion reaches Motion_SelAfterstop (SendMsgGetChannelInfo -> EnterWorld).
	if (PendingEnterSeat != INDEX_NONE && SeatRuntimes.IsValidIndex(PendingEnterSeat) &&
		SeatRuntimes[PendingEnterSeat].Base.IsValid() &&
		SeatRuntimes[PendingEnterSeat].State == ELXJSelectSeatAnim::AfterStop)
	{
		const int32 SeatIndex = PendingEnterSeat;
		PendingEnterSeat = INDEX_NONE;
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: double-clicked seat %d reached AfterStop -> enter world"), SeatIndex);
		if (ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(World))
		{
			Flow->EnterWorld();
		}
	}

	if (PC->WasInputKeyJustPressed(EKeys::LeftMouseButton))
	{
		HandleSelectStageClick();
	}
}

void ALXJSelectGameMode::HandleSelectStageClick()
{
	UWorld* World = GetWorld();
	APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
	if (!PC)
	{
		return;
	}
	// LXJ-782: the reference reads the OS double-click message (MOUSE->LButtonDoubleClick(), i.e.
	// WM_LBUTTONDBLCLK) and else a plain button-down. The engine equivalent is the input event pair
	// UPlayerInput accumulates for the key: the SceneViewport's OnMouseButtonDoubleClick forwards
	// WM_LBUTTONDBLCLK as IE_DoubleClick (SceneViewport.cpp:996) and UPlayerInput records it in the
	// key's EventCounts[IE_DoubleClick] (PlayerInput.cpp:461-464; a second press within
	// UInputSettings::DoubleClickTime is treated the same, PlayerInput.cpp:445-452). IE_DoubleClick
	// also counts as an IE_Pressed for WasInputKeyJustPressed, so this handler sees both.
	bool bDoubleClick = false;
	if (const UPlayerInput* PlayerInput = PC->PlayerInput)
	{
		if (const FKeyState* KeyState = PlayerInput->GetKeyState(EKeys::LeftMouseButton))
		{
			bDoubleClick = KeyState->EventCounts[IE_DoubleClick].Num() > 0;
		}
	}
	if (PendingEnterSeat != INDEX_NONE)
	{
		// reference Process(): while m_pDoublcClickedPlayer is latched every pick is ignored.
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: bone pick ignored (enter pending on seat %d)"), PendingEnterSeat);
		return;
	}
	float MouseX = 0.f;
	float MouseY = 0.f;
	if (!PC->GetMousePosition(MouseX, MouseY))
	{
		return;
	}
	int32 SeatIndex = INDEX_NONE;
	if (!PickSelectSeat(PC, SeatRuntimes, MouseX, MouseY, SeatIndex))
	{
		return;
	}
	if (bDoubleClick)
	{
		// reference Process(): LButtonDoubleClick -> GetSelectedObjectBoneCheck(x,y); only the currently
		// selected player latches m_pDoublcClickedPlayer (+ SetDisablePick(TRUE)); the entry itself
		// happens at the top of a later frame once that player's motion is Motion_SelAfterstop (see
		// Tick). A double click on any other seat does nothing.
		if (SeatIndex == ShownSelectedIndex && SeatRuntimes.IsValidIndex(SeatIndex))
		{
			PendingEnterSeat = SeatIndex;
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: bone pick double click seat %d -> pending enter (state=%d)"),
				SeatIndex, static_cast<int32>(SeatRuntimes[SeatIndex].State));
		}
		else
		{
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: bone pick double click seat %d ignored (motion-selected=%d)"),
				SeatIndex, ShownSelectedIndex);
		}
		return;
	}
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: bone pick single click seat %d"), SeatIndex);
	// single click selects the standpoint through the same path as the list row (reference SelectPlayer(i)).
	ULXJSelectWidget* Panel = GetSelectPrompt();
	if (Panel)
	{
		Panel->SelectStandpointFromScene(SeatIndex);
	}
	else
	{
		if (ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(World))
		{
			const int32 RosterIndex = Flow->FindRosterIndexAtStandpoint(SeatIndex);
			if (RosterIndex != INDEX_NONE)
			{
				Flow->SelectCharacter(RosterIndex);
			}
		}
		NotifySelectRowClicked(SeatIndex);
	}
}

void ALXJSelectGameMode::NotifySelectRowClicked(int32 Index)
{
	// LXJ-781: reference CCharSelect::SelectPlayer(num): return when the row is already the
	// motion-selected one; otherwise deselect the previous seat (SelNBack once -> SelNBefore loop) and
	// select this one (SelNAfter once -> SelNAfterstop loop).
	if (Index < 0 || Index >= SeatRuntimes.Num() || Index >= static_cast<int32>(UE_ARRAY_COUNT(SELECT_SEAT_SPECS)))
	{
		return;
	}
	if (!SeatRuntimes[Index].Base.IsValid())
	{
		return;
	}
	if (PendingEnterSeat != INDEX_NONE)
	{
		// LXJ-782: reference SetDisablePick(TRUE) disables the select dialog once the double click latched.
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: row click seat %d ignored (enter pending on seat %d)"), Index, PendingEnterSeat);
		return;
	}
	if (Index == ShownSelectedIndex)
	{
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: seat %d already motion-selected (click ignored)"), Index);
		return;
	}
	const int32 OldIndex = ShownSelectedIndex;
	ApplySelectSeatTransition(SeatRuntimes, OldIndex, Index);
	ShownSelectedIndex = Index;
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: row click seat %d (motion-selected %d -> %d)"), Index, OldIndex, Index);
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
		ALXJSelectGameMode* SelectMode = World ? Cast<ALXJSelectGameMode>(World->GetAuthGameMode()) : nullptr;
		const int32 RosterCount = Flow ? Flow->GetCharacterCount() : 0;
		const int32 SeatCount = UE_ARRAY_COUNT(SELECT_SEAT_SPECS);
		// LXJ-782: seats are standpoint slots 0..4; only occupied standpoints spawn an actor trio.
		int32 Expected = 0;
		for (int32 Slot = 0; Slot < SeatCount; ++Slot)
		{
			if (Flow && Flow->GetCharacterAtStandpoint(Slot) != nullptr)
			{
				++Expected;
			}
		}
		Check(Expected == RosterCount,
			FString::Printf(TEXT("occupied standpoints %d != roster entries %d"), Expected, RosterCount));
		const int32 MotionSeat = SelectMode ? SelectMode->GetMotionSelectedIndex() : INDEX_NONE;
		Check(SelectMode != nullptr, TEXT("select game mode missing"));
		Check(SelectMode == nullptr || MotionSeat == INDEX_NONE ||
			(MotionSeat >= 0 && MotionSeat < SeatCount && Flow && Flow->GetCharacterAtStandpoint(MotionSeat) != nullptr),
			FString::Printf(TEXT("motion-selected seat %d is not an occupied standpoint"), MotionSeat));
		TArray<ASkeletalMeshActor*> GuestActors;
		int32 LegacyActors = 0;
		if (World)
		{
			for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
			{
				if (It->ActorHasTag(FName(SELECT_CHAR_TAG)))
				{
					++LegacyActors;
				}
				if (It->ActorHasTag(FName(SELECT_GUEST_TAG)))
				{
					GuestActors.Add(*It);
				}
			}
		}
		Check(LegacyActors == 0,
			FString::Printf(TEXT("legacy standing SelectChar actors present: %d"), LegacyActors));
		Check(RosterCount <= SeatCount,
			FString::Printf(TEXT("roster has %d entries but only %d seats"), RosterCount, SeatCount));

		FVector CameraLocation = FVector::ZeroVector;
		const bool bCameraFound = FindSelectCameraLocation(World, CameraLocation);
		int32 MaterialSlots = 0;
		int32 MaterialOk = 0;
		FString Names;
		for (int32 Index = 0; Index < SeatCount; ++Index)
		{
			const FLXJCharacterDef* Def = Flow ? Flow->GetCharacterAtStandpoint(Index) : nullptr;
			if (!Def)
			{
				continue; // vacant standpoint: no actor trio expected
			}
			const FSelectSeatSpec& Spec = SELECT_SEAT_SPECS[Index];
			const int32 Sex = static_cast<int32>(Def->Sex) == 1 ? SEX_FEMALE : SEX_MALE;
			const int32 Hair = FMath::Clamp<int32>(Def->Hair, 0, HAIR_STYLE_COUNT - 1);
			const int32 Face = FMath::Clamp<int32>(Def->Face, 0, FACE_STYLE_COUNT - 1);
			const float HeightScale = Def->HeightScale();
			const float BuildScale = Def->BuildScale();
			const FVector ExpectedScale(BuildScale, HeightScale, BuildScale);
			// LXJ-770/781: the expected Sel clip depends on the motion selection state driven by row
			// clicks - the motion-selected seat is in SelNAfterstop (or its one-shot SelNAfter on the
			// way there), every other seat loops SelNBefore (or its one-shot SelNBack while returning).
			// On arrival nothing is motion-selected (reference m_CurSelectedPlayer = UINT_MAX), so
			// every seat must be in its SelNBefore loop.
			const int32 SelectedIndex = SelectMode ? SelectMode->GetMotionSelectedIndex() : INDEX_NONE;
			const bool bSeatSelected = Index == SelectedIndex;
			const FString IdleClipPath = SelectSeatClipPath(Sex,
				bSeatSelected ? Spec.AfterStopMotion : Spec.BeforeMotion);
			const FString TransitionClipPath = SelectSeatClipPath(Sex,
				bSeatSelected ? Spec.AfterMotion : Spec.BackMotion);
			const float ExpectedZ = SelectSeatActorZ(Spec, HeightScale, Sex);
			const float BaseYaw = Spec.bFaceCamera ? FacingYawToward(Spec.Seat,
				bCameraFound ? CameraLocation : Spec.LookAt) : FacingYawToward(Spec.Seat, Spec.LookAt);
			const float ExpectedYaw = BaseYaw + (Sex == SEX_FEMALE ? Spec.FemaleYawOffset : Spec.MaleYawOffset);
			if (!Names.IsEmpty())
			{
				Names += TEXT(",");
			}
			Names += Def->Name;

			ASkeletalMeshActor* Base = nullptr;
			ASkeletalMeshActor* HairActor = nullptr;
			ASkeletalMeshActor* FaceActor = nullptr;
			for (ASkeletalMeshActor* Actor : GuestActors)
			{
				if (Actor->ActorHasTag(SelectSeatTag(Index, TEXT("Base"))))
				{
					Base = Actor;
				}
				if (Actor->ActorHasTag(SelectSeatTag(Index, TEXT("Hair"))))
				{
					HairActor = Actor;
				}
				if (Actor->ActorHasTag(SelectSeatTag(Index, TEXT("Face"))))
				{
					FaceActor = Actor;
				}
			}
			Check(Base != nullptr, FString::Printf(TEXT("seat %d base actor missing"), Index));
			Check(HairActor != nullptr, FString::Printf(TEXT("seat %d hair actor missing"), Index));
			Check(FaceActor != nullptr, FString::Printf(TEXT("seat %d face actor missing"), Index));
			USkeletalMeshComponent* BasePose = Base ? Base->GetSkeletalMeshComponent() : nullptr;
			auto CheckScale = [&Check, &ExpectedScale, Index](const TCHAR* Label, const USkeletalMeshComponent* Component)
			{
				if (Component)
				{
					Check(Component->GetRelativeScale3D().Equals(ExpectedScale, 1e-3f),
						FString::Printf(TEXT("seat %d %s scale %s != %s"), Index, Label,
							*Component->GetRelativeScale3D().ToString(), *ExpectedScale.ToString()));
				}
			};
			auto CheckMaterials = [&Check, &MaterialSlots, &MaterialOk, Index](UMeshComponent* Component, const TCHAR* Label)
			{
				if (!Component)
				{
					return;
				}
				for (int32 Slot = 0; Slot < Component->GetNumMaterials(); ++Slot)
				{
					++MaterialSlots;
					UMaterialInterface* Material = Component->GetMaterial(Slot);
					Check(Material != nullptr, FString::Printf(TEXT("seat %d %s slot %d has no material"), Index, Label, Slot));
					if (Material)
					{
						Check(!Material->GetPathName().Contains(TEXT("M_LZ_97_OBJ_Baked")),
							FString::Printf(TEXT("seat %d %s slot %d uses retired 97 baked master"), Index, Label, Slot));
						++MaterialOk;
					}
				}
			};
			if (Base && BasePose)
			{
				const FVector Location = Base->GetActorLocation();
				Check(FMath::Abs(Location.X - Spec.Seat.X) <= 0.5f && FMath::Abs(Location.Y - Spec.Seat.Y) <= 0.5f,
					FString::Printf(TEXT("seat %d base location (%.2f,%.2f) != seat (%.2f,%.2f)"),
						Index, Location.X, Location.Y, Spec.Seat.X, Spec.Seat.Y));
				Check(FMath::Abs(Location.Z - ExpectedZ) <= 0.5f,
					FString::Printf(TEXT("seat %d base z %.2f != %.2f"), Index, Location.Z, ExpectedZ));
				const float YawDiff = FMath::Abs(FMath::FindDeltaAngleDegrees(Base->GetActorRotation().Yaw, ExpectedYaw));
				Check(YawDiff <= 0.5f, FString::Printf(TEXT("seat %d base yaw %.2f != %.2f"), Index, Base->GetActorRotation().Yaw, ExpectedYaw));
				USkeletalMesh* ExpectedBase = LoadObject<USkeletalMesh>(nullptr, PART_BASE_MESHES[Sex]);
				Check(BasePose->GetSkeletalMeshAsset() == ExpectedBase,
					FString::Printf(TEXT("seat %d base mesh %s != %s"), Index,
						*GetNameSafe(BasePose->GetSkeletalMeshAsset()), *GetNameSafe(ExpectedBase)));
				UAnimSequence* IdleClip = LoadObject<UAnimSequence>(nullptr, *IdleClipPath);
				UAnimSequence* TransitionClip = LoadObject<UAnimSequence>(nullptr, *TransitionClipPath);
				UAnimSingleNodeInstance* Node = BasePose->GetSingleNodeInstance();
				UAnimationAsset* Playing = Node ? Node->GetAnimationAsset() : nullptr;
				Check(IdleClip != nullptr && TransitionClip != nullptr && (Playing == IdleClip || Playing == TransitionClip),
					FString::Printf(TEXT("seat %d clip %s != %s (or %s)"), Index,
						*GetNameSafe(Playing), *IdleClipPath, *TransitionClipPath));
				Check(BasePose->IsPlaying(), FString::Printf(TEXT("seat %d clip is not playing"), Index));
				Check(!Base->IsHidden(), FString::Printf(TEXT("seat %d base actor hidden"), Index));
				CheckScale(TEXT("base"), BasePose);
				CheckMaterials(BasePose, TEXT("base"));
				if (HairActor && HairActor->GetSkeletalMeshComponent())
				{
					USkeletalMeshComponent* Component = HairActor->GetSkeletalMeshComponent();
					Check(Component->GetSkeletalMeshAsset() == LoadObject<USkeletalMesh>(nullptr, PART_HAIR_MESHES[Sex][Hair]),
						FString::Printf(TEXT("seat %d hair mesh mismatch"), Index));
					Check(Component->LeaderPoseComponent.Get() == BasePose,
						FString::Printf(TEXT("seat %d hair leader pose != base"), Index));
					CheckScale(TEXT("hair"), Component);
					Check(!HairActor->IsHidden(), FString::Printf(TEXT("seat %d hair actor hidden"), Index));
					CheckMaterials(Component, TEXT("hair"));
				}
				if (FaceActor && FaceActor->GetSkeletalMeshComponent())
				{
					USkeletalMeshComponent* Component = FaceActor->GetSkeletalMeshComponent();
					Check(Component->GetSkeletalMeshAsset() == LoadObject<USkeletalMesh>(nullptr, PART_FACE_MESHES[Sex][Face]),
						FString::Printf(TEXT("seat %d face mesh mismatch"), Index));
					Check(Component->LeaderPoseComponent.Get() == BasePose,
						FString::Printf(TEXT("seat %d face leader pose != base"), Index));
					CheckScale(TEXT("face"), Component);
					Check(!FaceActor->IsHidden(), FString::Printf(TEXT("seat %d face actor hidden"), Index));
					CheckMaterials(Component, TEXT("face"));
				}
				OutReport += FString::Printf(TEXT("INFO seat %d name=%s sex=%d hair=%d face=%d at (%.2f,%.2f,%.2f) yaw=%.1f clip=%s expected=%s\n"),
					Index, *Def->Name, Sex, Hair, Face, Location.X, Location.Y, Location.Z,
					Base->GetActorRotation().Yaw, *GetNameSafe(Playing), *IdleClipPath);
			}
		}
		Check(GuestActors.Num() == Expected * 3,
			FString::Printf(TEXT("seated guest actor count %d != %d (seats=%d)"), GuestActors.Num(), Expected * 3, Expected));
		OutSummary = Failures == 0
			? FString::Printf(TEXT("PASS seats=%d roster=%d actors=%d names=%s materials=%d/%d"),
				Expected, RosterCount, GuestActors.Num(), *Names, MaterialOk, MaterialSlots)
			: FString::Printf(TEXT("FAIL failures=%d seats=%d actors=%d"), Failures, Expected, GuestActors.Num());
		if (Failures == 0)
		{
			OutReport += TEXT("INFO roster-driven seated stage; no ambient fake guests, no standing duplicate\n");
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
